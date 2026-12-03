import uuid
from datetime import timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.models.agent import AgentActionModel
from app.models.transcript import TranscriptSegmentModel
from tests.agent_helpers import delegated_headers, propose, seed_meeting
from tests.conftest import RegisterUser

SEGMENT_COUNT = 260


@pytest_asyncio.fixture(loop_scope="function")
async def world(client, register_user, make_meeting, db_session, upgrade_to_pro):
    """A Pro owner with a long transcript, the size at which proposals must be batched."""
    owner = await register_user("owner@example.com")
    await upgrade_to_pro(owner.id)
    meeting, _ = await seed_meeting(db_session, make_meeting, owner.id)
    extra = [
        TranscriptSegmentModel(
            meeting_id=meeting.id, speaker_label="Speaker 1", start_time=100.0 + i,
            end_time=100.5 + i, content=f"đoạn số {i} co loi chinh ta", sequence_order=5 + i,
        )
        for i in range(SEGMENT_COUNT - 4)
    ]
    db_session.add_all(extra)
    await db_session.flush()
    rows = (
        await db_session.scalars(
            select(TranscriptSegmentModel)
            .where(TranscriptSegmentModel.meeting_id == meeting.id)
            .order_by(TranscriptSegmentModel.sequence_order)
        )
    ).all()
    headers = await delegated_headers(db_session, owner, meeting)
    return owner, meeting, list(rows), headers


def fixes(rows, count: int | None = None) -> list[dict]:
    return [
        {"op": "update_text", "segment_id": str(r.id), "new_text": f"Đoạn số {i} có lỗi chính tả."}
        for i, r in enumerate(rows[:count])
    ]


def verb_url(meeting, action_id: str, verb: str) -> str:
    return f"/api/v1/meetings/{meeting.id}/agent-actions/{action_id}:{verb}"


async def propose_batch(client, meeting, headers, rows, count: int | None = None):
    return await propose(client, meeting.id, headers, {
        "kind": "transcript_ops_batch", "base_revision": 0, "operations": fixes(rows, count),
    })


@pytest.mark.asyncio
async def test_a_batch_proposal_holds_more_operations_than_a_normal_one(client: AsyncClient, world) -> None:
    owner, meeting, rows, headers = world

    plain = await propose(client, meeting.id, headers, {
        "kind": "transcript_ops", "base_revision": 0, "operations": fixes(rows),
    })
    batch = await propose_batch(client, meeting, headers, rows)

    assert plain.status_code == 422 and plain.json()["error"]["code"] == "TOO_MANY_OPERATIONS"
    assert batch.status_code == 201, batch.text
    preview = batch.json()["preview"]
    assert preview["operations"] == SEGMENT_COUNT and preview["segments_changed"] == SEGMENT_COUNT
    assert preview["pages"] == 6 and preview["page_size"] == 50
    assert "changes" not in preview, "the full diff is paginated, not stored in the proposal"


@pytest.mark.asyncio
async def test_batch_size_is_capped_at_five_thousand_operations(client: AsyncClient, world) -> None:
    _, meeting, rows, headers = world
    operations = fixes(rows[:1]) * 5001

    response = await propose(client, meeting.id, headers, {
        "kind": "transcript_ops_batch", "base_revision": 0, "operations": operations,
    })

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_the_diff_is_served_page_by_page(client: AsyncClient, world) -> None:
    owner, meeting, rows, headers = world
    action_id = (await propose_batch(client, meeting, headers, rows)).json()["id"]
    base = f"/api/v1/meetings/{meeting.id}/agent-actions/{action_id}/preview"

    first = (await client.get(f"{base}?page=0", headers=owner.headers)).json()
    last = (await client.get(f"{base}?page=5", headers=owner.headers)).json()
    out_of_range = await client.get(f"{base}?page=6", headers=owner.headers)

    assert (first["page"], first["pages"], first["total"], len(first["changes"])) == (0, 6, SEGMENT_COUNT, 50)
    assert len(last["changes"]) == SEGMENT_COUNT - 250
    assert first["changes"][0]["after"]["content"] == "Đoạn số 0 có lỗi chính tả."
    assert out_of_range.status_code == 422


@pytest.mark.asyncio
async def test_only_the_user_the_assistant_worked_for_can_read_the_diff(
    client: AsyncClient, world, register_user: RegisterUser
) -> None:
    owner, meeting, rows, headers = world
    action_id = (await propose_batch(client, meeting, headers, rows, count=3)).json()["id"]
    stranger = await register_user("stranger@example.com")

    response = await client.get(
        f"/api/v1/meetings/{meeting.id}/agent-actions/{action_id}/preview?page=0", headers=stranger.headers
    )

    assert response.status_code in (403, 404)


@pytest.mark.asyncio
async def test_approving_a_batch_applies_every_operation_as_one_revertible_change_set(
    client: AsyncClient, world
) -> None:
    owner, meeting, rows, headers = world
    action_id = (await propose_batch(client, meeting, headers, rows)).json()["id"]

    approved = await client.post(verb_url(meeting, action_id, "approve"), headers=owner.headers)

    assert approved.status_code == 200, approved.text
    body = approved.json()
    assert body["result"]["revision"] == 1 and len(body["result"]["affected_segment_ids"]) == SEGMENT_COUNT
    reverted = await client.post(
        f"/api/v1/meetings/{meeting.id}/transcript/change-sets/{body['change_set_id']}/revert",
        headers=owner.headers,
    )
    assert reverted.status_code == 200
    transcript = (await client.get(f"/api/v1/meetings/{meeting.id}/transcript", headers=owner.headers)).json()
    assert transcript[4]["content"] == "đoạn số 0 co loi chinh ta"


@pytest.mark.asyncio
async def test_partial_approval_applies_only_the_chosen_operations(client: AsyncClient, world) -> None:
    owner, meeting, rows, headers = world
    action_id = (await propose_batch(client, meeting, headers, rows)).json()["id"]

    approved = await client.post(
        verb_url(meeting, action_id, "approve"), headers=owner.headers,
        json={"operation_indexes": [1, 3, 200]},
    )

    assert approved.status_code == 200, approved.text
    assert sorted(approved.json()["result"]["affected_segment_ids"]) == sorted(
        str(rows[i].id) for i in (1, 3, 200)
    )
    transcript = (await client.get(f"/api/v1/meetings/{meeting.id}/transcript", headers=owner.headers)).json()
    assert transcript[1]["content"] == "Đoạn số 1 có lỗi chính tả."
    assert transcript[2]["content"] == rows[2].content


@pytest.mark.asyncio
@pytest.mark.parametrize("indexes", [[], [-1], [SEGMENT_COUNT]])
async def test_partial_approval_rejects_indexes_outside_the_proposal(
    client: AsyncClient, world, indexes: list[int]
) -> None:
    owner, meeting, rows, headers = world
    action_id = (await propose_batch(client, meeting, headers, rows)).json()["id"]

    response = await client.post(
        verb_url(meeting, action_id, "approve"), headers=owner.headers, json={"operation_indexes": indexes}
    )

    assert response.status_code == 422
    current = (await client.get(f"/api/v1/meetings/{meeting.id}/agent-actions", headers=owner.headers)).json()
    assert current[0]["status"] == "proposed"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("age_hours", "status", "code"), [(2, 200, None), (25, 409, "PROPOSAL_EXPIRED")]
)
async def test_batch_proposals_live_for_a_day_not_half_an_hour(
    client: AsyncClient, world, db_session: AsyncSession, age_hours: int, status: int, code: str | None
) -> None:
    owner, meeting, rows, headers = world
    action_id = (await propose_batch(client, meeting, headers, rows, count=2)).json()["id"]
    action = await db_session.get(AgentActionModel, uuid.UUID(action_id))
    action.created_at = utc_now() - timedelta(hours=age_hours)
    await db_session.flush()

    response = await client.post(verb_url(meeting, action_id, "approve"), headers=owner.headers)

    assert response.status_code == status, response.text
    if code:
        assert response.json()["error"]["code"] == code


@pytest.mark.asyncio
async def test_a_batch_goes_stale_when_the_transcript_changes_after_it_was_proposed(
    client: AsyncClient, world
) -> None:
    owner, meeting, rows, headers = world
    action_id = (await propose_batch(client, meeting, headers, rows)).json()["id"]
    manual = await client.patch(
        f"/api/v1/meetings/{meeting.id}/transcript/segments/{rows[3].id}",
        headers=owner.headers, json={"content": "Hẹn gặp lại sau."},
    )
    assert manual.status_code == 200

    response = await client.post(verb_url(meeting, action_id, "approve"), headers=owner.headers)

    assert response.status_code == 409 and response.json()["error"]["code"] == "PROPOSAL_STALE"


@pytest.mark.asyncio
async def test_only_transcript_proposals_have_a_diff_to_page_through(
    client: AsyncClient, world
) -> None:
    owner, meeting, _, headers = world
    created = await propose(client, meeting.id, headers, {
        "kind": "action_item_ops", "base_revision": 0,
        "action_item_operations": [{"op": "create", "description": "Gửi biên bản", "assignee": "Nam"}],
    })
    assert created.status_code == 201, created.text

    response = await client.get(
        f"/api/v1/meetings/{meeting.id}/agent-actions/{created.json()['id']}/preview?page=0", headers=owner.headers
    )

    assert response.status_code == 404 and response.json()["error"]["code"] == "PROPOSAL_NOT_FOUND"
