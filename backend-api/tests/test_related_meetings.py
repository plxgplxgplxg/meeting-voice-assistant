import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.digest import MeetingDigestModel
from app.services.related_meetings import SIMILARITY_THRESHOLD, cosine, rank_related
from tests.conftest import MakeMeeting, RegisterUser

A, B, C, D = (uuid.uuid4() for _ in range(4))
BASE = datetime(2026, 12, 1, tzinfo=UTC)
CREATED = {A: BASE, B: BASE + timedelta(days=1), C: BASE + timedelta(days=2), D: BASE + timedelta(days=3)}


def test_cosine_handles_empty_and_mismatched_vectors() -> None:
    assert cosine([], []) == 0.0
    assert cosine([1.0, 0.0], [1.0]) == 0.0
    assert cosine([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine([1.0, 0.0], [0.0, 1.0]) == 0.0


def test_series_beats_project_and_tag_beats_nothing() -> None:
    result = rank_related(
        {A: {"same_series"}, B: {"same_project"}, C: {"same_tag"}}, {}, CREATED
    )
    assert [(m, why) for m, why, _ in result][:1] == [(A, "same_series")]
    assert {m for m, _, _ in result} == {A, B, C}


def test_two_weak_reasons_outrank_one_equal_reason_and_label_is_the_strongest() -> None:
    result = rank_related({A: {"same_project", "same_tag"}, B: {"same_project"}}, {}, CREATED)
    assert [m for m, _, _ in result] == [A, B]
    assert result[0][1] == "same_project"


def test_similarity_counts_only_from_the_threshold() -> None:
    similarity = {A: SIMILARITY_THRESHOLD, B: SIMILARITY_THRESHOLD - 0.01}
    result = rank_related({}, similarity, CREATED)
    assert [(m, why) for m, why, _ in result] == [(A, "similar")]


def test_ties_go_to_the_more_recent_meeting_and_the_list_is_capped() -> None:
    assert [m for m, _, _ in rank_related({A: {"same_tag"}, B: {"same_tag"}}, {}, CREATED)] == [B, A]
    many = {uuid.uuid4(): {"same_tag"} for _ in range(9)}
    created = {key: BASE for key in many}
    assert len(rank_related(many, {}, created)) == 5


@pytest.mark.asyncio
async def test_endpoint_returns_project_and_similar_meetings_visible_to_the_viewer(
    client: AsyncClient,
    register_user: RegisterUser,
    make_meeting: MakeMeeting,
    db_session: AsyncSession,
) -> None:
    owner = await register_user("owner-rel@example.com")
    other = await register_user("other-rel@example.com")
    subject = await make_meeting(owner.id, status="ready", title="Giao ban 1")
    sibling = await make_meeting(owner.id, status="ready", title="Giao ban 2")
    unrelated = await make_meeting(owner.id, status="ready", title="Khác")
    hidden = await make_meeting(other.id, status="ready", title="Của người khác")
    vector = [1.0] + [0.0] * 383
    for meeting, embedding in ((subject, vector), (sibling, vector), (unrelated, [0.0, 1.0] + [0.0] * 382), (hidden, vector)):
        db_session.add(MeetingDigestModel(meeting_id=meeting.id, embedding=embedding))
    await db_session.flush()

    response = await client.get(f"/api/v1/meetings/{subject.id}/related", headers=owner.headers)

    assert response.status_code == 200
    assert [(r["title"], r["why"]) for r in response.json()] == [("Giao ban 2", "similar")]
    denied = await client.get(f"/api/v1/meetings/{subject.id}/related", headers=other.headers)
    assert denied.status_code in (403, 404)
