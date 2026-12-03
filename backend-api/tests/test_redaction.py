import uuid
from datetime import timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import ValidationFailedError
from app.models.agent import AgentConversationModel, AgentMessageModel
from app.models.processing_job import ProcessingJobModel
from app.models.project import ProjectMeetingModel, ProjectMemberModel, ProjectModel
from app.models.summary import ActionItemModel, SummaryModel
from app.models.transcript_chunk import TranscriptChunkModel
from app.schemas.transcript_ops import (
    DeleteSegments,
    Redact,
    RedactSpan,
    ReplaceText,
    SplitSegment,
    Unredact,
    UpdateText,
)
from app.services.chat_service import ChatService
from app.services.redaction import MASK, find_spans, mask_snapshot, normalize_spans, visible_text
from app.services.transcript_ops import SegmentState, TranscriptPlanner
from tests.agent_helpers import delegated_headers, propose, seed_meeting
from tests.conftest import TEST_DATABASE_URL, FakeAIClient
from tests.test_processing import SEGMENTS, SUMMARY, drain, make_pipeline

SHARE_TOKEN = "share-token-for-redaction-tests-01"
SECRET = "Gemany"
IDS = [uuid.UUID(int=i) for i in range(1, 5)]


def make_segments() -> list[SegmentState]:
    rows = [
        ("Speaker 1", 0, 10, "Mật khẩu kho là 1234, đừng ghi vào biên bản."),
        ("Speaker 1", 10, 20, "Tiếp tục họp về kế hoạch quý."),
        ("Speaker 2", 20, 30, "Mật khẩu kho vẫn là 1234."),
        ("Speaker 2", 30, 40, "Hẹn gặp lại."),
    ]
    return [SegmentState(IDS[i], sp, s, e, text, i + 1) for i, (sp, s, e, text) in enumerate(rows)]


def plan(*operations):
    return TranscriptPlanner(make_segments(), new_id=lambda: uuid.UUID(int=99)).plan(operations)


def test_normalize_spans_clamps_drops_empty_and_merges_touching_ranges() -> None:
    assert normalize_spans([[5, 8], [0, 2], [2, 4], [7, 12], [3, 3], [50, 60]], 10) == [[0, 4], [5, 10]]


def test_visible_text_replaces_each_span_with_one_mask_and_returns_plain_text_untouched() -> None:
    assert visible_text("abc secret def", None) == "abc secret def"
    assert visible_text("abc secret def", []) == "abc secret def"
    assert visible_text("abc secret def", [[4, 10]]) == f"abc {MASK} def"
    assert visible_text("abc secret", [[0, 10]]) == MASK
    assert visible_text("aXbXc", [[1, 2], [3, 4]]) == f"a{MASK}b{MASK}c"


def test_find_spans_is_case_insensitive_by_default_and_ignores_empty_needles() -> None:
    assert find_spans("Gemany gemany GEMANY", "gemany") == [[0, 6], [7, 13], [14, 20]]
    assert find_spans("Gemany gemany", "gemany", case_sensitive=True) == [[7, 13]]
    assert find_spans("anything", "") == []


def test_mask_snapshot_hides_text_using_spans_from_either_side_of_a_change() -> None:
    snapshot = {"content": "mật khẩu 1234", "redacted_spans": []}
    masked = mask_snapshot(snapshot, extra_spans=[[9, 13]])
    assert masked["content"] == f"mật khẩu {MASK}" and masked["redacted_spans"] == []
    assert mask_snapshot(None) is None
    assert mask_snapshot(snapshot) is snapshot


def test_redact_whole_segments_and_by_phrase_and_by_span() -> None:
    whole = plan(Redact(segment_ids=[IDS[0]]))
    assert [c.after["redacted_spans"] for c in whole] == [[[0, len(make_segments()[0].content)]]]

    by_phrase = plan(Redact(match_text="mật khẩu kho"))
    assert [c.segment_id for c in by_phrase] == [IDS[0], IDS[2]]
    assert by_phrase[0].after["redacted_spans"] == [[0, 12]]

    by_span = plan(Redact(spans=[RedactSpan(segment_id=IDS[0], start_char=17, end_char=21)]))
    assert by_span[0].after["redacted_spans"] == [[17, 21]]
    assert by_span[0].after["content"] == make_segments()[0].content


def test_redact_phrase_can_be_limited_to_chosen_segments() -> None:
    changes = plan(Redact(match_text="1234", segment_ids=[IDS[2]]))
    assert [c.segment_id for c in changes] == [IDS[2]]


def test_redact_validation_errors() -> None:
    with pytest.raises(ValidationFailedError) as no_match:
        plan(Redact(match_text="không có cụm này"))
    assert no_match.value.code == "REDACTION_NO_MATCH"

    with pytest.raises(ValidationFailedError) as bad_span:
        plan(Redact(spans=[RedactSpan(segment_id=IDS[3], start_char=0, end_char=999)]))
    assert bad_span.value.code == "INVALID_SPAN"

    with pytest.raises(ValueError):
        Redact()


def test_redacted_segments_reject_text_edits_but_can_be_deleted_or_restored() -> None:
    with pytest.raises(ValidationFailedError) as update:
        plan(Redact(segment_ids=[IDS[0]]), UpdateText(segment_id=IDS[0], new_text="khác"))
    assert update.value.code == "SEGMENT_REDACTED"

    with pytest.raises(ValidationFailedError) as split:
        plan(Redact(segment_ids=[IDS[0]]), SplitSegment(segment_id=IDS[0], at_char=5, split_time=5))
    assert split.value.code == "SEGMENT_REDACTED"

    deleted = plan(Redact(segment_ids=[IDS[0]]), DeleteSegments(segment_ids=[IDS[0]]))
    assert [c.kind for c in deleted] == ["delete"]

    restored = plan(Redact(segment_ids=[IDS[0]]), Unredact(segment_ids=[IDS[0]]))
    assert restored == []


def test_replace_text_everywhere_skips_redacted_segments_but_explicit_scope_rejects_them() -> None:
    changes = plan(Redact(segment_ids=[IDS[0]]), ReplaceText(find="1234", replace="****"))
    edited = {c.segment_id for c in changes if c.after["content"] != c.before["content"]}
    assert edited == {IDS[2]}

    with pytest.raises(ValidationFailedError) as explicit:
        plan(
            Redact(segment_ids=[IDS[0]]),
            ReplaceText(find="1234", replace="****", scope="segments", segment_ids=[IDS[0]]),
        )
    assert explicit.value.code == "SEGMENT_REDACTED"


@pytest_asyncio.fixture(loop_scope="function")
async def world(client, register_user, make_meeting, db_session, upgrade_to_pro):
    owner = await register_user("owner@example.com")
    await upgrade_to_pro(owner.id)
    meeting, segments = await seed_meeting(
        db_session, make_meeting, owner.id, share_token=SHARE_TOKEN, share_permission="viewer"
    )
    db_session.add_all([
        SummaryModel(
            meeting_id=meeting.id,
            executive_summary=f"Họp về {SECRET} và demo.",
            key_points=[f"Dùng {SECRET}"],
        ),
        ActionItemModel(meeting_id=meeting.id, description=f"Thử {SECRET}", assignee="Linh", source="ai"),
        ActionItemModel(meeting_id=meeting.id, description="Đặt phòng họp", assignee="Nam", source="user"),
    ])
    await db_session.flush()
    return owner, meeting, segments


def ops_url(meeting) -> str:
    return f"/api/v1/meetings/{meeting.id}/transcript/operations"


async def redact_phrase(client: AsyncClient, owner, meeting, phrase: str = SECRET, revision: int = 0):
    return await client.post(
        ops_url(meeting), headers=owner.headers,
        json={"operations": [{"op": "redact", "match_text": phrase}], "expected_revision": revision},
    )


async def contents(client: AsyncClient, meeting, headers=None, query: str = "") -> list[str]:
    response = await client.get(f"/api/v1/meetings/{meeting.id}/transcript{query}", headers=headers or {})
    assert response.status_code == 200, response.text
    return [s["content"] for s in response.json()]


@pytest.mark.asyncio
async def test_redaction_masks_the_transcript_for_the_owner_and_for_guests(client: AsyncClient, world) -> None:
    owner, meeting, _ = world

    applied = await redact_phrase(client, owner, meeting)

    assert applied.status_code == 200, applied.text
    expected = [
        f"Xin chào, hôm nay họp về {MASK}.", f"{MASK} là nhà cung cấp mô hình.",
        f"Đồng ý, ta dùng {MASK} cho bản demo.", "Hẹn gặp lại.",
    ]
    assert await contents(client, meeting, owner.headers) == expected
    assert await contents(client, meeting, query=f"?share={SHARE_TOKEN}") == expected
    rows = (await client.get(f"/api/v1/meetings/{meeting.id}/transcript", headers=owner.headers)).json()
    assert [r["redacted"] for r in rows] == [True, True, True, False]


@pytest.mark.asyncio
async def test_editor_cannot_reveal_redaction_through_operations_or_revert(client: AsyncClient, world) -> None:
    """An edit share may edit labels but cannot recover or receive hidden text."""
    owner, meeting, segments = world
    link = await client.post(
        f"/api/v1/meetings/{meeting.id}/share?permission=editor", headers=owner.headers
    )
    assert link.status_code == 200, link.text
    editor_headers = {"X-Meeting-Share": link.json()["share_token"]}
    redaction = await redact_phrase(client, owner, meeting)
    assert redaction.status_code == 200, redaction.text
    reverted = await client.post(
        f"/api/v1/meetings/{meeting.id}/transcript/change-sets/{redaction.json()['change_set_id']}/revert",
        headers=editor_headers,
    )
    assert reverted.status_code == 403, reverted.text
    operation = {"op": "reassign_speaker", "segment_ids": [str(segments[0].id)], "new_label": "Linh"}
    preview = await client.post(f"{ops_url(meeting)}:preview", headers=editor_headers,
                                json={"operations": [operation]})
    assert preview.status_code == 200, preview.text
    assert SECRET not in preview.text
    renamed = await client.post(ops_url(meeting), headers=editor_headers,
                                json={"operations": [operation], "expected_revision": 1})
    assert renamed.status_code == 200, renamed.text
    assert SECRET not in renamed.text
    restore = await client.post(ops_url(meeting), headers=editor_headers,
                                json={"operations": [{"op": "unredact", "segment_ids": [str(segments[1].id)]}],
                                      "expected_revision": 2})
    assert restore.status_code == 403, restore.text


@pytest.mark.asyncio
async def test_editor_cannot_read_old_agent_proposal_after_redaction(
    client: AsyncClient, world, register_user, upgrade_to_pro, db_session: AsyncSession
) -> None:
    """Historical proposal payloads cannot bypass masking for a project editor."""
    owner, meeting, _ = world
    editor = await register_user("redaction-editor@example.com")
    await upgrade_to_pro(editor.id)
    project = ProjectModel(name="Redaction test", owner_id=owner.id)
    db_session.add(project)
    await db_session.flush()
    db_session.add_all([
        ProjectMemberModel(project_id=project.id, user_id=editor.id, role="editor"),
        ProjectMeetingModel(project_id=project.id, meeting_id=meeting.id, added_by=owner.id),
    ])
    await db_session.flush()
    delegated = await delegated_headers(db_session, editor, meeting)
    proposed = await propose(client, meeting.id, delegated, {
        "kind": "transcript_ops", "base_revision": 0,
        "operations": [{"op": "replace_text", "find": SECRET, "replace": "example"}],
    })
    assert proposed.status_code == 201, proposed.text
    assert (await redact_phrase(client, owner, meeting)).status_code == 200
    actions = await client.get(f"/api/v1/meetings/{meeting.id}/agent-actions", headers=editor.headers)
    assert actions.status_code == 200, actions.text
    assert SECRET not in actions.text


@pytest.mark.asyncio
async def test_redacting_clears_the_old_summary_and_ai_tasks_and_queues_a_rebuild(
    client: AsyncClient, world, db_session: AsyncSession
) -> None:
    owner, meeting, _ = world

    await redact_phrase(client, owner, meeting)

    summary = (await client.get(f"/api/v1/meetings/{meeting.id}/summary", headers=owner.headers)).json()
    assert summary["executive_summary"] == "" and summary["key_points"] == []
    items = (await db_session.scalars(select(ActionItemModel.description))).all()
    assert items == ["Đặt phòng họp"]
    assert meeting.summary_status == "pending"
    kinds = {j.kind for j in (await db_session.scalars(select(ProcessingJobModel))).all()}
    assert kinds == {"summarize", "index"}


@pytest.mark.asyncio
@pytest.mark.skipif(not TEST_DATABASE_URL, reason="requires an isolated PostgreSQL test database")
async def test_redaction_removes_stale_search_chunks_in_the_same_transaction(
    client: AsyncClient, world, db_session: AsyncSession,
) -> None:
    owner, meeting, segments = world
    db_session.add(TranscriptChunkModel(
        meeting_id=meeting.id, chunk_index=0, speaker_label="Speaker 1", start_time=0, end_time=5,
        text=f"Thông tin {SECRET}", segment_ids=[segments[0].id], embedding=[0.1] * 384,
        transcript_revision=meeting.transcript_revision,
    ))
    await db_session.flush()
    assert (await redact_phrase(client, owner, meeting)).status_code == 200
    assert not (await db_session.scalars(
        select(TranscriptChunkModel).where(TranscriptChunkModel.meeting_id == meeting.id)
    )).all()
    assert meeting.index_status == "pending"


@pytest.mark.asyncio
async def test_the_rebuilt_summary_and_index_only_see_visible_text(
    client: AsyncClient, world, db_session: AsyncSession, fake_ai: FakeAIClient, fake_indexer,
    fake_probe, storage,
) -> None:
    owner, meeting, _ = world
    await redact_phrase(client, owner, meeting)
    seen: list[str] = []
    original = fake_ai.summarize

    async def spy(meeting_id: str, transcript: str):
        seen.append(transcript)
        return await original(meeting_id, transcript)

    fake_ai.summarize, fake_ai.summary, fake_ai.segments = spy, SUMMARY, SEGMENTS
    pipeline = make_pipeline(db_session, fake_ai, fake_probe, fake_indexer, storage)

    await drain(pipeline, db_session)

    assert seen and SECRET not in seen[-1] and MASK in seen[-1]
    assert meeting.summary_status == "ready"


@pytest.mark.asyncio
async def test_original_text_is_kept_for_manage_and_hidden_in_guest_history(
    client: AsyncClient, world
) -> None:
    owner, meeting, _ = world
    result = (await redact_phrase(client, owner, meeting)).json()
    base = f"/api/v1/meetings/{meeting.id}/transcript/change-sets/{result['change_set_id']}"

    owner_view = (await client.get(base, headers=owner.headers)).json()
    assert any(SECRET in (c["after"] or {}).get("content", "") for c in owner_view["changes"])
    assert owner_view["operations"][0]["match_text"] == SECRET

    guest_view = (await client.get(f"{base}?share={SHARE_TOKEN}")).json()
    assert SECRET not in str(guest_view)
    assert "match_text" not in guest_view["operations"][0]
    assert any(MASK in (c["after"] or {}).get("content", "") for c in guest_view["changes"])


@pytest.mark.asyncio
async def test_revert_restores_the_original_and_unredact_restores_visibility(
    client: AsyncClient, world
) -> None:
    owner, meeting, segments = world
    first = (await redact_phrase(client, owner, meeting)).json()

    reverted = await client.post(
        f"/api/v1/meetings/{meeting.id}/transcript/change-sets/{first['change_set_id']}/revert",
        headers=owner.headers,
    )
    assert reverted.status_code == 200, reverted.text
    assert SECRET in (await contents(client, meeting, owner.headers))[0]

    again = await redact_phrase(client, owner, meeting, revision=reverted.json()["revision"])
    restored = await client.post(
        ops_url(meeting), headers=owner.headers,
        json={
            "operations": [{"op": "unredact", "segment_ids": [str(segments[0].id)]}],
            "expected_revision": again.json()["revision"],
        },
    )
    assert restored.status_code == 200, restored.text
    texts = await contents(client, meeting, owner.headers)
    assert SECRET in texts[0] and MASK in texts[1]


@pytest.mark.asyncio
async def test_redacted_segments_cannot_be_edited_through_the_api(client: AsyncClient, world) -> None:
    owner, meeting, segments = world
    await redact_phrase(client, owner, meeting)

    edit = await client.patch(
        f"/api/v1/meetings/{meeting.id}/transcript/segments/{segments[0].id}",
        headers=owner.headers, json={"content": "đã sửa"},
    )

    assert edit.status_code == 422 and edit.json()["error"]["code"] == "SEGMENT_REDACTED"


@pytest.mark.asyncio
async def test_exports_and_shared_downloads_never_contain_redacted_text(
    client: AsyncClient, world
) -> None:
    owner, meeting, _ = world
    await redact_phrase(client, owner, meeting)
    base = f"/api/v1/meetings/{meeting.id}/exports"

    for fmt in ("txt", "json", "srt", "vtt"):
        response = await client.get(f"{base}/{fmt}", headers=owner.headers)
        assert response.status_code == 200, (fmt, response.text)
        assert SECRET not in response.text and MASK in response.text, fmt
    guest = await client.get(f"{base}/txt?share={SHARE_TOKEN}")
    assert guest.status_code == 200 and SECRET not in guest.text

    artifact = await client.post(
        f"/api/v1/meetings/{meeting.id}/artifacts", headers=owner.headers,
        json={"kind": "minutes_txt", "title": "Biên bản"},
    )
    assert artifact.status_code == 201, artifact.text
    download = await client.get(
        f"/api/v1/meetings/{meeting.id}/artifacts/{artifact.json()['id']}/download", headers=owner.headers
    )
    assert SECRET not in download.text and MASK in download.text


@pytest.mark.asyncio
async def test_agent_read_tools_only_return_visible_text(
    client: AsyncClient, world, db_session: AsyncSession
) -> None:
    owner, meeting, _ = world
    await redact_phrase(client, owner, meeting)
    headers = await delegated_headers(db_session, owner, meeting)
    base = f"/internal/agent/v1/meetings/{meeting.id}"

    segments = (await client.get(f"{base}/segments", headers=headers)).json()
    assert SECRET not in str(segments)
    assert [s["redacted"] for s in segments] == [True, True, True, False]
    assert (await client.post(f"{base}/find", headers=headers, json={"pattern": SECRET})).json() == []
    masked = (await client.post(f"{base}/find", headers=headers, json={"pattern": MASK})).json()
    assert len(masked) == 3


@pytest.mark.asyncio
async def test_the_assistant_can_propose_a_redaction_and_nothing_changes_until_approved(
    client: AsyncClient, world, db_session: AsyncSession
) -> None:
    owner, meeting, _ = world
    headers = await delegated_headers(db_session, owner, meeting)

    proposal = await propose(client, meeting.id, headers, {
        "kind": "transcript_ops", "base_revision": 0,
        "operations": [{"op": "redact", "match_text": SECRET, "reason": "người nói yêu cầu không ghi biên bản"}],
    })
    assert proposal.status_code == 201, proposal.text
    assert SECRET in (await contents(client, meeting, owner.headers))[0]

    approved = await client.post(
        f"/api/v1/meetings/{meeting.id}/agent-actions/{proposal.json()['id']}:approve", headers=owner.headers
    )
    assert approved.status_code == 200, approved.text
    assert SECRET not in "".join(await contents(client, meeting, owner.headers))


@pytest.mark.asyncio
async def test_a_redaction_that_matches_nothing_is_rejected(client: AsyncClient, world) -> None:
    owner, meeting, _ = world

    response = await redact_phrase(client, owner, meeting, phrase="không có cụm này")

    assert response.status_code == 422 and response.json()["error"]["code"] == "REDACTION_NO_MATCH"

@pytest.mark.asyncio
async def test_guest_cannot_read_earlier_history_of_a_later_redacted_segment(client: AsyncClient, world) -> None:
    owner, meeting, segments = world
    earlier = await client.post(
        ops_url(meeting), headers=owner.headers,
        json={"operations": [{"op": "update_text", "segment_id": str(segments[0].id),
                               "new_text": f"Thông tin {SECRET}"}], "expected_revision": 0,
              "reason": f"Thay đổi {SECRET}"},
    )
    assert earlier.status_code == 200, earlier.text
    hidden = await redact_phrase(client, owner, meeting, revision=1)
    assert hidden.status_code == 200, hidden.text
    base = f"/api/v1/meetings/{meeting.id}/transcript/change-sets"
    guest_detail = await client.get(f"{base}/{earlier.json()['change_set_id']}?share={SHARE_TOKEN}")
    guest_list = await client.get(f"{base}?share={SHARE_TOKEN}")
    assert guest_detail.status_code == 200 and SECRET not in guest_detail.text
    assert guest_list.status_code == 200 and SECRET not in guest_list.text
    owner_detail = await client.get(f"{base}/{earlier.json()['change_set_id']}", headers=owner.headers)
    assert SECRET in owner_detail.text


@pytest.mark.asyncio
async def test_deleted_redacted_segment_remains_hidden_in_older_history(client: AsyncClient, world) -> None:
    owner, meeting, segments = world
    earlier = await client.post(
        ops_url(meeting), headers=owner.headers,
        json={"operations": [{"op": "update_text", "segment_id": str(segments[0].id),
                               "new_text": f"Thông tin {SECRET}"}], "expected_revision": 0,
              "reason": f"Thay đổi {SECRET}"},
    )
    assert earlier.status_code == 200, earlier.text
    hidden = await redact_phrase(client, owner, meeting, revision=1)
    assert hidden.status_code == 200, hidden.text
    deleted = await client.post(
        ops_url(meeting), headers=owner.headers,
        json={"operations": [{"op": "delete_segments", "segment_ids": [str(segments[0].id)]}],
              "expected_revision": 2},
    )
    assert deleted.status_code == 200, deleted.text
    base = f"/api/v1/meetings/{meeting.id}/transcript/change-sets"
    for path in (base, f"{base}/{earlier.json()['change_set_id']}",
                 f"{base}/{deleted.json()['change_set_id']}"):
        response = await client.get(f"{path}?share={SHARE_TOKEN}")
        assert response.status_code == 200 and SECRET not in response.text


@pytest.mark.asyncio
async def test_redaction_hides_old_chat_messages_and_excludes_them_from_model_history(
    client: AsyncClient, world, db_session: AsyncSession, fake_ai: FakeAIClient, fake_retriever,
) -> None:
    owner, meeting, _ = world
    conversation = AgentConversationModel(meeting_id=meeting.id, user_id=owner.id)
    db_session.add(conversation)
    await db_session.flush()
    db_session.add(AgentMessageModel(
        conversation_id=conversation.id, role="assistant", content=f"Thông tin {SECRET}",
        citations=[{"quote": SECRET}], created_at=utc_now() - timedelta(minutes=1),
    ))
    await db_session.flush()
    hidden = await redact_phrase(client, owner, meeting)
    assert hidden.status_code == 200, hidden.text
    db_session.add(AgentMessageModel(
        conversation_id=conversation.id, role="user", content="Câu hỏi sau khi che",
        citations=[], created_at=utc_now() + timedelta(seconds=1),
    ))
    await db_session.flush()
    history = await client.get(f"/api/v1/meetings/{meeting.id}/chat/messages", headers=owner.headers)
    assert history.status_code == 200 and SECRET not in history.text
    assert history.json()[0]["content"] == "[Nội dung trước khi che đã được ẩn]"
    assert history.json()[1]["content"] == "Câu hỏi sau khi che"
    service = ChatService(db_session, fake_ai, fake_retriever)
    cutoff = await service.redaction_cutoff(meeting.id)
    model_history = await service._fetch_recent_history(conversation.id, cutoff)
    assert model_history == [{"role": "user", "content": "Câu hỏi sau khi che"}]
