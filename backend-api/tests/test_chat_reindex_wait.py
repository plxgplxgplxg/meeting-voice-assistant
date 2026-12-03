import uuid
from types import SimpleNamespace
from typing import Any

import pytest

from app.core.errors import ConflictError
from app.domain.enums import IndexStatus, MeetingStatus
from app.services import chat_service
from app.services.chat_service import ChatService


class FlippingSession:
    """Session stub whose refresh turns the pending index ready after a number of polls."""

    def __init__(self, meeting: Any, ready_after: int | None) -> None:
        self.meeting = meeting
        self.ready_after = ready_after
        self.refreshes = 0

    async def refresh(self, instance: Any, attribute_names: list[str] | None = None) -> None:
        self.refreshes += 1
        if self.ready_after is not None and self.refreshes >= self.ready_after:
            instance.index_status = IndexStatus.READY


class NoQuota:
    async def assert_question_allowed(self, user_id: uuid.UUID) -> None:
        return None


def build(meeting: Any, session: FlippingSession) -> ChatService:
    service = ChatService(session, None, None, quota=NoQuota())  # type: ignore[arg-type]
    return service


@pytest.fixture(autouse=True)
def fast_polling(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chat_service, "REINDEX_POLL_SECONDS", 0.001)
    monkeypatch.setattr(chat_service, "REINDEX_WAIT_SECONDS", 0.2)


def ready_meeting(index_status: IndexStatus) -> Any:
    return SimpleNamespace(status=MeetingStatus.READY, index_status=index_status)


@pytest.mark.asyncio
async def test_a_pending_reindex_is_awaited_and_the_question_is_allowed() -> None:
    meeting = ready_meeting(IndexStatus.PENDING)
    session = FlippingSession(meeting, ready_after=3)

    await build(meeting, session).check_can_ask(meeting, uuid.uuid4())

    assert meeting.index_status == IndexStatus.READY and session.refreshes == 3


@pytest.mark.asyncio
async def test_a_reindex_that_never_finishes_is_a_conflict_after_the_wait() -> None:
    meeting = ready_meeting(IndexStatus.PENDING)
    session = FlippingSession(meeting, ready_after=None)

    with pytest.raises(ConflictError) as excinfo:
        await build(meeting, session).check_can_ask(meeting, uuid.uuid4())

    assert excinfo.value.code == "INDEX_NOT_READY" and session.refreshes > 1


@pytest.mark.asyncio
async def test_a_meeting_still_being_processed_does_not_wait() -> None:
    meeting = SimpleNamespace(status=MeetingStatus.INDEXING, index_status=IndexStatus.PENDING)
    session = FlippingSession(meeting, ready_after=1)

    with pytest.raises(ConflictError):
        await build(meeting, session).check_can_ask(meeting, uuid.uuid4())

    assert session.refreshes == 0
