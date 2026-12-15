"""Read a live transcript window as the authorized room assistant."""

import re
import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import ParticipantStatus
from app.models.live import DraftSegmentModel
from app.models.participant import MeetingParticipantModel
from app.models.room import AgendaItemModel, MeetingMessageModel
from app.models.transcript import TranscriptSegmentModel
from app.models.turn import RecordingTurnModel
from app.schemas.agent import AgentSegment, SearchHit
from app.services.redaction import visible_text
from app.services.workspace_search.ranking import fold


async def live_window(
    db: AsyncSession,
    meeting_id: uuid.UUID,
    *,
    since: float | None = None,
    until: float | None = None,
    turn_id: uuid.UUID | None = None,
    last_minutes: int | None = None,
    limit: int = 200,
    offset: int = 0,
) -> list[AgentSegment]:
    """Read a bounded draft window, optionally restricted to one recording turn."""
    final_exists = await db.scalar(
        select(TranscriptSegmentModel.id).where(TranscriptSegmentModel.meeting_id == meeting_id).limit(1)
    )
    columns = TranscriptSegmentModel if final_exists else DraftSegmentModel
    statement = select(columns).where(columns.meeting_id == meeting_id)
    if turn_id is not None:
        turn = await db.get(RecordingTurnModel, turn_id)
        if turn is None or turn.meeting_id != meeting_id:
            return []
        statement = statement.where(columns.start_time >= turn.audio_offset_start)
        if turn.audio_offset_end is not None:
            statement = statement.where(columns.start_time < turn.audio_offset_end)
    if last_minutes is not None:
        end = await db.scalar(
            select(columns.end_time)
            .where(columns.meeting_id == meeting_id)
            .order_by(columns.end_time.desc())
            .limit(1)
        )
        since = max(since or 0, (end or 0) - last_minutes * 60)
    if since is not None:
        statement = statement.where(columns.end_time >= since)
    if until is not None:
        statement = statement.where(columns.start_time <= until)
    rows = await db.scalars(statement.order_by(columns.sequence_order).limit(limit).offset(offset))
    return [
        AgentSegment(
            segment_id=row.id,
            speaker_label=row.speaker_label if isinstance(row, TranscriptSegmentModel) else "",
            start_time=row.start_time,
            end_time=row.end_time,
            text=(
                visible_text(row.content, row.redacted_spans)
                if isinstance(row, TranscriptSegmentModel)
                else row.content
            ),
            segment_order=row.sequence_order,
        )
        for row in rows
    ]


def search_live(segments: Sequence[AgentSegment], query: str, limit: int) -> list[SearchHit]:
    """Rank draft excerpts by exact folded terms."""
    words = set(fold(query).split())
    matches = [(len(words.intersection(fold(line.text).split())), line) for line in segments]
    return [
        SearchHit(
            chunk_id=line.segment_id,
            speaker_label=line.speaker_label,
            start_time=line.start_time,
            end_time=line.end_time,
            text=line.text,
            segment_ids=[line.segment_id],
            score=score / len(words),
            segment_order=line.segment_order,
        )
        for score, line in sorted(matches, key=lambda item: (-item[0], -item[1].start_time))[:limit]
        if score > 0
    ]


async def room_state(db: AsyncSession, meeting_id: uuid.UUID, user_id: uuid.UUID) -> dict[str, object]:
    """Collect room data and the caller's previous recording or presence boundary."""
    turns = list(
        await db.scalars(
            select(RecordingTurnModel)
            .where(RecordingTurnModel.meeting_id == meeting_id)
            .order_by(RecordingTurnModel.started_at.desc())
            .limit(40)
        )
    )
    all_joined = list(
        await db.scalars(
            select(MeetingParticipantModel).where(
                MeetingParticipantModel.meeting_id == meeting_id,
                MeetingParticipantModel.status == ParticipantStatus.JOINED,
            )
        )
    )
    membership = next((row for row in all_joined if row.user_id == user_id), None)
    closed = next(
        (turn for turn in turns if turn.recorder_user_id == user_id and turn.ended_at is not None),
        None,
    )
    seen = membership.last_seen_at if membership else None
    missed_since = closed.audio_offset_end if closed else None
    if closed is None and seen is not None:
        missed_since = await db.scalar(
            select(DraftSegmentModel.end_time)
            .where(
                DraftSegmentModel.meeting_id == meeting_id,
                DraftSegmentModel.created_at <= seen,
            )
            .order_by(DraftSegmentModel.sequence_order.desc())
            .limit(1)
        )
    agenda = await db.scalars(
        select(AgendaItemModel)
        .where(AgendaItemModel.meeting_id == meeting_id)
        .order_by(AgendaItemModel.position)
        .limit(40)
    )
    messages = await db.scalars(
        select(MeetingMessageModel)
        .where(MeetingMessageModel.meeting_id == meeting_id, MeetingMessageModel.deleted_at.is_(None))
        .order_by(MeetingMessageModel.created_at.desc())
        .limit(20)
    )
    return {
        "caller_user_id": str(user_id),
        "last_seen_at": seen,
        "missed_since": missed_since,
        "turns": [
            {
                "id": str(turn.id),
                "label": turn.label,
                "recorder_user_id": turn.recorder_user_id,
                "started_at": turn.started_at,
                "ended_at": turn.ended_at,
                "start": turn.audio_offset_start,
                "end": turn.audio_offset_end,
            }
            for turn in reversed(turns)
        ],
        "agenda": [{"title": row.title, "state": row.state} for row in agenda],
        "participants": [
            {"user_id": row.user_id, "display_name": row.display_name, "role": row.role}
            for row in all_joined
        ],
        "chat": [{"body": row.body, "author_id": row.author_id} for row in reversed(list(messages))],
    }


async def find_mentions(db: AsyncSession, meeting_id: uuid.UUID, user_id: uuid.UUID) -> list[AgentSegment]:
    """Find the joined participant's display name as a folded sequence of whole words."""
    name = await db.scalar(
        select(MeetingParticipantModel.display_name).where(
            MeetingParticipantModel.meeting_id == meeting_id,
            MeetingParticipantModel.user_id == user_id,
            MeetingParticipantModel.status == ParticipantStatus.JOINED,
        )
    )
    if not name or not fold(name).strip():
        return []
    patterns = {fold(name).strip(), fold(name).split()[-1]}
    match = re.compile(r"\b(?:" + "|".join(re.escape(word) for word in sorted(patterns)) + r")\b")
    hits = []
    for offset in range(0, 5000, 200):
        page = await live_window(db, meeting_id, limit=200, offset=offset)
        hits.extend(line for line in page if match.search(fold(line.text)))
        if len(page) < 200 or len(hits) >= 40:
            break
    return hits[:40]
