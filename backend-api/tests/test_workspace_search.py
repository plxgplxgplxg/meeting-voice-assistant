import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import ValidationFailedError
from app.core.security import create_agent_token
from app.models.digest import MeetingDigestModel
from app.models.meeting import MeetingModel
from app.models.summary import ActionItemModel
from app.models.user import UserModel
from app.services.assistant.conversation_service import ConversationService
from app.services.retrieval_service import RetrievedChunk
from app.services.workspace_search.period import resolve_period
from app.services.workspace_search.ranking import bm25_rank, fold, reciprocal_rank_fusion, tokenize
from tests.conftest import Account, FakeRetriever, MakeMeeting, RegisterUser

BASE = "/internal/agent/v1/workspace"
NOW = datetime(2026, 12, 16, 9, 0, tzinfo=UTC) - timedelta(hours=7)


def local_day(value: datetime) -> date:
    return (value + timedelta(hours=7)).date()


@pytest.mark.parametrize(
    ("period", "first", "last"),
    [
        ("today", date(2026, 12, 16), date(2026, 12, 16)),
        ("yesterday", date(2026, 12, 15), date(2026, 12, 15)),
        ("this_week", date(2026, 12, 14), date(2026, 12, 20)),
        ("last_week", date(2026, 12, 7), date(2026, 12, 13)),
        ("this_month", date(2026, 12, 1), date(2026, 12, 31)),
        ("last_month", date(2026, 11, 1), date(2026, 11, 30)),
        ("last_7_days", date(2026, 12, 10), date(2026, 12, 16)),
        ("last_30_days", date(2026, 11, 17), date(2026, 12, 16)),
    ],
)
def test_period_resolves_in_the_vietnam_calendar(period: str, first: date, last: date) -> None:
    start, end = resolve_period(period, NOW)
    assert start.date() == first
    assert (end - timedelta(days=1)).date() == last
    assert start.utcoffset() == timedelta(hours=7)


def test_period_uses_local_midnight_not_utc() -> None:
    # 20:00 UTC on Sunday 13 Dec is already Monday 14 Dec in Vietnam, so the week has turned
    sunday_evening_utc = datetime(2026, 12, 13, 20, 0, tzinfo=UTC)
    assert resolve_period("this_week", sunday_evening_utc)[0].date() == date(2026, 12, 14)
    new_year_utc = datetime(2026, 12, 31, 20, 0, tzinfo=UTC)
    assert resolve_period("this_month", new_year_utc)[0].date() == date(2027, 1, 1)
    assert resolve_period("last_month", new_year_utc)[0].date() == date(2026, 12, 1)


def test_unknown_period_is_rejected() -> None:
    with pytest.raises(ValidationFailedError):
        resolve_period("next_week", NOW)


def test_fold_removes_vietnamese_diacritics() -> None:
    assert fold("Đà Lạt – Nguyễn Khoa") == "da lat – nguyen khoa"
    assert tokenize("Họp nội bộ về quy trình", drop_stopwords=True) == ["noi", "bo", "quy", "trinh"]


def test_bm25_prefers_the_document_that_mentions_the_rare_term() -> None:
    documents = {"a": "bao gia ACME 120 trieu", "b": "quy trinh nghi phep", "c": "ACME thanh toan"}
    assert bm25_rank("ACME báo giá", documents)[0] == "a"
    assert bm25_rank("không có gì liên quan", documents) == []
    assert bm25_rank("xyz", documents) == []


def test_rrf_rewards_agreement_between_rankings() -> None:
    fused = reciprocal_rank_fusion([["a", "b"], ["b"]])
    assert [doc for doc, _ in fused][:2] == ["b", "a"]


@pytest.fixture(autouse=True)
def pinned_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "agent_clock_override", NOW)


async def seed(
    db: AsyncSession,
    make_meeting: MakeMeeting,
    owner_id: uuid.UUID,
    title: str,
    created: datetime,
    *,
    category: str = "other",
    summary: str = "",
    topics: list[str] | None = None,
    speakers: list[str] | None = None,
    hours: float = 1.0,
    status: str = "ready",
    deleted: bool = False,
) -> MeetingModel:
    meeting = await make_meeting(owner_id, title=title, status=status)
    meeting.created_at = created
    meeting.duration_seconds = hours * 3600
    meeting.is_deleted = deleted
    if status == "ready":
        db.add(
            MeetingDigestModel(
                meeting_id=meeting.id,
                executive_summary=summary,
                topics=topics or [],
                category=category,
                speakers=speakers or [],
                duration_seconds=meeting.duration_seconds,
            )
        )
    await db.flush()
    return meeting


async def workspace_headers(db: AsyncSession, user: Account) -> dict[str, str]:
    row = await db.get(UserModel, user.id)
    conversation = await ConversationService(db).create(user.id, "workspace")
    token = create_agent_token(user.id, None, conversation.id, row.token_version)
    return {"Authorization": f"Bearer {token}", "X-Service-Token": settings.ai_service_token}


@pytest_asyncio.fixture
async def world(
    db_session: AsyncSession, register_user: RegisterUser, make_meeting: MakeMeeting
) -> dict[str, object]:
    owner = await register_user("owner@example.com")
    other = await register_user("other@example.com")
    day = lambda d, h=3: datetime(2026, 12, d, h, tzinfo=UTC)  # noqa: E731
    meetings = {
        "sprint46": await seed(db_session, make_meeting, owner.id, "Sprint 46", datetime(2026, 11, 24, 3, tzinfo=UTC),
                               category="project_tech", summary="Sprint 46 hạn release 15/12", topics=["sprint", "release"]),
        "acme_old": await seed(db_session, make_meeting, owner.id, "ACME báo giá", day(9),
                               category="sales_customer", summary="ACME báo giá 120 triệu", topics=["ACME", "báo giá"], hours=0.5),
        "leave": await seed(db_session, make_meeting, owner.id, "Quy trình nghỉ phép", day(11),
                            category="internal_ops", summary="Họp nội bộ quy trình nghỉ phép", topics=["nghỉ phép"],
                            speakers=["Hùng", "Lan"]),
        "acme_new": await seed(db_session, make_meeting, owner.id, "ACME chốt giá", day(14),
                               category="sales_customer", summary="ACME chốt 105 triệu hai đợt", topics=["ACME"]),
        "team": await seed(db_session, make_meeting, owner.id, "Team building Đà Lạt", day(15),
                           category="entertainment_personal", summary="Chuyến đi Đà Lạt", topics=["team building"]),
        "processing": await seed(db_session, make_meeting, owner.id, "Phỏng vấn Khoa", day(16), status="summarizing"),
        "foreign": await seed(db_session, make_meeting, other.id, "Zeta 450 tỷ", day(10), category="finance",
                              summary="Zeta 450 tỷ"),
        "trash": await seed(db_session, make_meeting, owner.id, "Họp rác 200 triệu", day(10), category="internal_ops",
                            summary="200 triệu", deleted=True),
    }
    for key, desc, assignee, due, status in [
        ("leave", "Soạn quy trình nghỉ phép", "Hùng", datetime(2026, 12, 12, 3, tzinfo=UTC), "pending"),
        ("leave", "Gửi thông báo", "Lan", None, "completed"),
        ("acme_new", "Gửi hợp đồng ACME", "Hùng", datetime(2026, 12, 18, 3, tzinfo=UTC), "pending"),
        ("acme_old", "Chuẩn bị báo giá", "Lan", datetime(2026, 12, 10, 3, tzinfo=UTC), "pending"),
        ("foreign", "Chuyển tiền Zeta", "Hùng", None, "pending"),
        ("trash", "Việc rác", "Hùng", None, "pending"),
    ]:
        db_session.add(
            ActionItemModel(meeting_id=meetings[key].id, description=desc, assignee=assignee, due_date=due, status=status)
        )
    await db_session.flush()
    return {"owner": owner, "other": other, "meetings": meetings}


async def call(client: AsyncClient, db: AsyncSession, user: Account, path: str, body: dict) -> dict:
    response = await client.post(f"{BASE}{path}", headers=await workspace_headers(db, user), json=body)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.asyncio
async def test_search_returns_only_visible_live_meetings_and_marks_processing(
    client: AsyncClient, db_session: AsyncSession, world: dict
) -> None:
    result = await call(client, db_session, world["owner"], "/meetings/search", {"limit": 20})
    titles = [m["title"] for m in result["meetings"]]
    assert titles[0] == "Phỏng vấn Khoa"
    assert "Zeta 450 tỷ" not in titles and "Họp rác 200 triệu" not in titles
    assert [m["processing"] for m in result["meetings"] if m["title"] == "Phỏng vấn Khoa"] == [True]
    assert result["total_matched"] == 6


@pytest.mark.asyncio
async def test_search_ranks_by_topic_and_filters_by_category_and_period(
    client: AsyncClient, db_session: AsyncSession, world: dict
) -> None:
    owner = world["owner"]
    topic = await call(client, db_session, owner, "/meetings/search", {"query": "ACME báo giá"})
    assert {m["title"] for m in topic["meetings"]} == {"ACME báo giá", "ACME chốt giá"}

    internal = await call(client, db_session, owner, "/meetings/search", {"category": "internal_ops"})
    assert [m["title"] for m in internal["meetings"]] == ["Quy trình nghỉ phép"]

    last_week = await call(client, db_session, owner, "/meetings/search", {"period": "last_week"})
    assert [m["title"] for m in last_week["meetings"]] == ["Quy trình nghỉ phép", "ACME báo giá"]
    assert last_week["period_start"] == "2026-12-07" and last_week["period_end"] == "2026-12-13"

    nothing = await call(client, db_session, owner, "/meetings/search", {"query": "blockchain tiền ảo"})
    assert nothing["meetings"] == []


@pytest.mark.asyncio
async def test_processing_meeting_without_digest_is_found_by_name_under_a_category_filter(
    client: AsyncClient, db_session: AsyncSession, world: dict
) -> None:
    owner = world["owner"]
    named = await call(
        client, db_session, owner, "/meetings/search", {"query": "Phỏng vấn Khoa", "category": "hr_recruiting"}
    )
    assert [(m["title"], m["processing"]) for m in named["meetings"]][:1] == [("Phỏng vấn Khoa", True)]

    category_only = await call(client, db_session, owner, "/meetings/search", {"category": "internal_ops"})
    assert "Phỏng vấn Khoa" not in [m["title"] for m in category_only["meetings"]]


@pytest.mark.asyncio
async def test_speaker_filter_uses_folded_names(
    client: AsyncClient, db_session: AsyncSession, world: dict
) -> None:
    result = await call(client, db_session, world["owner"], "/meetings/search", {"speaker": "hung"})
    assert [m["title"] for m in result["meetings"]] == ["Quy trình nghỉ phép"]


@pytest.mark.asyncio
async def test_action_items_by_period_assignee_and_overdue(
    client: AsyncClient, db_session: AsyncSession, world: dict
) -> None:
    owner = world["owner"]
    last_week = await call(client, db_session, owner, "/action-items/search", {"period": "last_week"})
    assert {i["description"] for i in last_week["items"]} == {"Soạn quy trình nghỉ phép", "Gửi thông báo", "Chuẩn bị báo giá"}

    pending = await call(client, db_session, owner, "/action-items/search", {"period": "last_week", "status": "pending"})
    assert {i["description"] for i in pending["items"]} == {"Soạn quy trình nghỉ phép", "Chuẩn bị báo giá"}

    overdue = await call(client, db_session, owner, "/action-items/search", {"overdue": True})
    assert {i["description"] for i in overdue["items"]} == {"Soạn quy trình nghỉ phép", "Chuẩn bị báo giá"}
    assert all(i["overdue"] for i in overdue["items"])

    hung_this_week = await call(
        client, db_session, owner, "/action-items/search", {"period": "this_week", "assignee": "hung"}
    )
    assert [i["description"] for i in hung_this_week["items"]] == ["Gửi hợp đồng ACME"]

    everything = await call(client, db_session, owner, "/action-items/search", {})
    descriptions = {i["description"] for i in everything["items"]}
    assert "Chuyển tiền Zeta" not in descriptions and "Việc rác" not in descriptions


@pytest.mark.asyncio
async def test_stats_exclude_trash_foreign_and_processing(
    client: AsyncClient, db_session: AsyncSession, world: dict
) -> None:
    result = await call(client, db_session, world["owner"], "/stats", {})
    assert result["meetings"] == 5
    assert result["total_hours"] == 4.5
    counts = {row["category"]: row["meetings"] for row in result["by_category"]}
    assert counts == {"sales_customer": 2, "project_tech": 1, "internal_ops": 1, "entertainment_personal": 1}
    december = await call(client, db_session, world["owner"], "/stats", {"period": "this_month"})
    assert december["meetings"] == 4


@pytest.mark.asyncio
async def test_transcript_search_opens_only_meetings_chosen_from_digests(
    client: AsyncClient, db_session: AsyncSession, world: dict, fake_retriever: FakeRetriever
) -> None:
    meetings = world["meetings"]
    chunk_id = uuid.uuid4()
    fake_retriever.chunks = [
        RetrievedChunk(
            id=chunk_id, chunk_index=0, speaker_label="Hùng", start_time=1.0, end_time=9.0,
            text="ACME chốt 105 triệu", segment_ids=[], score=0.03, meeting_id=meetings["acme_new"].id,
        ),
        RetrievedChunk(
            id=uuid.uuid4(), chunk_index=0, speaker_label="Zed", start_time=0, end_time=1,
            text="Zeta 450 tỷ", segment_ids=[], score=0.02, meeting_id=meetings["foreign"].id,
        ),
    ]
    result = await call(client, db_session, world["owner"], "/transcripts/search", {"query": "ACME chốt giá bao nhiêu"})
    assert [h["chunk_id"] for h in result["hits"]] == [str(chunk_id)]
    searched = fake_retriever.many_searches[-1][0]
    assert meetings["foreign"].id not in searched and meetings["trash"].id not in searched
    assert meetings["processing"].id not in searched
    assert result["hits"][0]["meeting_title"] == "ACME chốt giá"


@pytest.mark.asyncio
async def test_explicit_meeting_ids_cannot_reach_foreign_meetings(
    client: AsyncClient, db_session: AsyncSession, world: dict, fake_retriever: FakeRetriever
) -> None:
    meetings = world["meetings"]
    await call(
        client, db_session, world["owner"], "/transcripts/search",
        {"query": "Zeta", "meeting_ids": [str(meetings["foreign"].id), str(meetings["leave"].id)]},
    )
    assert fake_retriever.many_searches[-1][0] == [meetings["leave"].id]


@pytest.mark.asyncio
async def test_workspace_summary_requires_view_permission(
    client: AsyncClient, db_session: AsyncSession, world: dict
) -> None:
    meetings = world["meetings"]
    headers = await workspace_headers(db_session, world["owner"])
    allowed = await client.get(f"{BASE}/meetings/{meetings['leave'].id}/summary", headers=headers)
    assert allowed.status_code == 200
    assert allowed.json()["category"] == "internal_ops"
    denied = await client.get(f"{BASE}/meetings/{meetings['foreign'].id}/summary", headers=headers)
    assert denied.status_code in (403, 404)


@pytest.mark.asyncio
async def test_workspace_tools_need_both_credentials(client: AsyncClient, world: dict) -> None:
    assert (await client.post(f"{BASE}/stats", json={})).status_code == 401
    owner = world["owner"]
    assert (await client.post(f"{BASE}/stats", json={}, headers=owner.headers)).status_code == 401


@pytest.mark.asyncio
async def test_trash_search_only_returns_owner_recoverable_items_and_filters_deletion_date(
    client: AsyncClient, db_session: AsyncSession, world: dict, make_meeting: MakeMeeting,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core.clock import utc_now

    owner, other, meetings = world["owner"], world["other"], world["meetings"]
    now = utc_now()
    meetings["trash"].deleted_at = now - timedelta(days=1)
    meetings["foreign"].is_deleted = True
    meetings["foreign"].deleted_at = now - timedelta(days=1)
    expired = await seed(db_session, make_meeting, owner.id, "Hết hạn", now, deleted=True)
    expired.deleted_at = now - timedelta(days=31)
    await db_session.flush()

    monkeypatch.setattr(settings, "agent_clock_override", now)
    result = await call(client, db_session, owner, "/trash/search", {"period": "yesterday"})
    assert [item["meeting_id"] for item in result["meetings"]] == [str(meetings["trash"].id)]
    assert result["meetings"][0]["summary_snippet"] == "200 triệu"
    ordinary = await call(client, db_session, owner, "/meetings/search", {"query": "200 triệu"})
    assert str(meetings["trash"].id) not in [item["meeting_id"] for item in ordinary["meetings"]]
    no_match = await call(client, db_session, owner, "/trash/search", {"query": "blockchain"})
    assert no_match["meetings"] == []

    await db_session.delete(meetings["trash"])
    await db_session.flush()
    assert (await call(client, db_session, owner, "/trash/search", {}))["meetings"] == []


@pytest.mark.asyncio
async def test_meeting_scoped_token_cannot_access_workspace_trash(
    client: AsyncClient, db_session: AsyncSession, world: dict
) -> None:
    from tests.agent_helpers import delegated_headers

    headers = await delegated_headers(db_session, world["owner"], world["meetings"]["leave"])
    response = await client.post(f"{BASE}/trash/search", headers=headers, json={})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "AGENT_SCOPE_MISMATCH"
