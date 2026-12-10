"""Coordinate retries and tool writes using the user message as the durable turn record."""

import uuid
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import ConflictError
from app.models.agent import AgentMessageModel

ATTEMPT_LEASE = timedelta(minutes=6)


async def find_turn(
    session: AsyncSession, conversation_id: uuid.UUID, turn_id: uuid.UUID, message: str
) -> AgentMessageModel | None:
    """Look up a previous attempt after authorizing the conversation.

    Args:
        session: Current database session.
        conversation_id: Authorized conversation.
        turn_id: Stable ID assigned to the question.
        message: Question text supplied by the caller.

    Returns:
        The existing turn, or None if it has not been accepted yet.

    Raises:
        ConflictError: The ID belongs to a different request.
    """
    turn = await session.get(AgentMessageModel, turn_id)
    if turn is not None and (
        turn.conversation_id != conversation_id or turn.role != "user" or turn.content != message
    ):
        raise ConflictError("The turn does not match this request.", code="TURN_MISMATCH")
    return turn


async def claim_turn(
    session: AsyncSession, conversation_id: uuid.UUID, turn_id: uuid.UUID, message: str
) -> uuid.UUID | None:
    """Claim a new attempt or return None when the turn already produced a result.

    Args:
        session: Transaction used to serialize claims for this turn.
        conversation_id: Authorized conversation containing the turn.
        turn_id: Stable user message ID supplied by the client.
        message: Original question, which must match on retries.

    Returns:
        The new attempt ID, or None if an answer or tool write was saved.

    Raises:
        ConflictError: The ID belongs to another request or is still running.
    """
    await session.execute(
        insert(AgentMessageModel)
        .values(id=turn_id, conversation_id=conversation_id, role="user", content=message)
        .on_conflict_do_nothing(index_elements=["id"])
    )
    turn = await session.scalar(
        select(AgentMessageModel)
        .where(AgentMessageModel.id == turn_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    assert turn is not None
    if turn.conversation_id != conversation_id or turn.role != "user" or turn.content != message:
        raise ConflictError("The turn does not match this request.", code="TURN_MISMATCH")
    if turn.turn_complete or turn.turn_wrote:
        return None
    now = utc_now()
    if turn.turn_started is not None and turn.turn_started + ATTEMPT_LEASE > now:
        raise ConflictError("The assistant is still processing this request.", code="TURN_IN_PROGRESS")
    attempt = uuid.uuid4()
    turn.turn_attempt = attempt
    turn.turn_started = now
    return attempt


async def finish_turn(
    session: AsyncSession, turn_id: uuid.UUID, attempt: uuid.UUID, *, complete: bool
) -> None:
    """Mark the matching attempt complete or release it for a retry.

    Args:
        session: Transaction that also persists the answer when available.
        turn_id: User message identifying the turn.
        attempt: Attempt being finished.
        complete: Whether the answer was saved successfully.
    """
    await session.execute(
        update(AgentMessageModel)
        .where(AgentMessageModel.id == turn_id, AgentMessageModel.turn_attempt == attempt)
        .values(turn_attempt=None, turn_started=None, turn_complete=complete)
    )


async def mark_tool_write(
    session: AsyncSession, conversation_id: uuid.UUID, turn_id: uuid.UUID, attempt: uuid.UUID
) -> None:
    """Record a tool write in the same transaction as its business result.

    Args:
        session: Transaction that writes the proposal or document.
        conversation_id: Delegated conversation.
        turn_id: User message identifying the turn.
        attempt: Attempt authorized to use this tool.

    Raises:
        ConflictError: The attempt ended or was superseded.
    """
    turn = await session.scalar(
        select(AgentMessageModel)
        .where(
            AgentMessageModel.id == turn_id,
            AgentMessageModel.conversation_id == conversation_id,
            AgentMessageModel.turn_attempt == attempt,
        )
        .with_for_update()
    )
    if turn is None:
        raise ConflictError("This assistant attempt has ended.", code="TURN_ATTEMPT_ENDED")
    turn.turn_wrote = True
