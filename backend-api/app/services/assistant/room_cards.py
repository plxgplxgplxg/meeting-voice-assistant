"""Generate deterministic cards from closed turns and shared project history."""

import re
import uuid
from datetime import timedelta
from itertools import pairwise

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.config import settings
from app.domain.enums import MeetingStatus
from app.models.agent import AgentCardDismissalModel, AgentRoomCardModel
from app.models.live import DraftSegmentModel
from app.models.meeting import MeetingModel
from app.models.project import ProjectMeetingModel
from app.models.summary import ActionItemModel, SummaryModel
from app.models.turn import RecordingTurnModel
from app.services.access_policy import MeetingAccessPolicy
from app.services.room.room_events import RoomEvents
from app.services.workspace_search.ranking import tokenize

COMMITMENT = re.compile(r"\b(se|gui|fix|test|xac nhan|deploy|chuan bi|i will|i ll|please)\b")


def _phrases(text: str) -> set[tuple[str, ...]]:
    words = tokenize(text, drop_stopwords=True)
    return (
        {(word,) for word in words}
        | set(pairwise(words))
        | set(zip(words, words[1:], words[2:], strict=False))
    )


class RoomCardService:
    """Build and display proactive room cards with per-viewer privacy."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def tick(self, meeting_id: uuid.UUID) -> AgentRoomCardModel | None:
        """Generate at most one card per room and enforce the configured cooldown."""
        meeting = await self.db.get(MeetingModel, meeting_id, with_for_update=True)
        if (
            not meeting
            or meeting.status != MeetingStatus.RECORDING
            or not meeting.ai_enabled
            or meeting.is_deleted
        ):
            return None
        cards = list(
            await self.db.scalars(
                select(AgentRoomCardModel)
                .where(
                    AgentRoomCardModel.meeting_id == meeting.id,
                )
                .order_by(AgentRoomCardModel.created_at.desc())
            )
        )
        if cards and utc_now() - cards[0].created_at < timedelta(
            seconds=settings.room_card_min_interval_seconds
        ):
            return None
        prior = {card.turn_id for card in cards if card.kind == "turn_recap" and card.turn_id}
        turn = await self.db.scalar(
            select(RecordingTurnModel)
            .where(
                RecordingTurnModel.meeting_id == meeting.id,
                RecordingTurnModel.ended_at.is_not(None),
                RecordingTurnModel.id.not_in(prior),
            )
            .order_by(RecordingTurnModel.ended_at.desc())
            .limit(1)
        )
        card = await self._recap(turn) if turn else None
        if card is None:
            card = await self._memory(meeting, cards)
        if card is None:
            return None
        self.db.add(card)
        await self.db.flush()
        await RoomEvents(self.db).append(meeting.id, "ai.card", payload={"card_id": str(card.id)})
        return card

    async def _recap(self, turn: RecordingTurnModel) -> AgentRoomCardModel | None:
        rows = list(
            await self.db.scalars(
                select(DraftSegmentModel)
                .where(
                    DraftSegmentModel.meeting_id == turn.meeting_id,
                    DraftSegmentModel.start_time >= turn.audio_offset_start,
                    DraftSegmentModel.start_time < (turn.audio_offset_end or turn.audio_offset_start),
                )
                .order_by(DraftSegmentModel.sequence_order)
                .limit(300)
            )
        )
        if not rows:
            return None
        commitments = [line for line in rows if COMMITMENT.search(" ".join(tokenize(line.content)))]
        questions = [
            line
            for index, line in enumerate(rows)
            if line.content.rstrip().endswith("?")
            and not any(
                answer.content.strip() and not answer.content.rstrip().endswith("?")
                for answer in rows[index + 1 : index + 3]
            )
        ]

        def excerpt(line: DraftSegmentModel) -> dict[str, object]:
            return {"text": line.content[:600], "segment_order": line.sequence_order}

        return AgentRoomCardModel(
            meeting_id=turn.meeting_id,
            kind="turn_recap",
            turn_id=turn.id,
            payload={
                "label": turn.label,
                "first": excerpt(rows[0]),
                "commitments": [excerpt(line) for line in commitments[:5]],
                "questions": [excerpt(line) for line in questions[:5]],
            },
        )

    async def _memory(
        self, meeting: MeetingModel, cards: list[AgentRoomCardModel]
    ) -> AgentRoomCardModel | None:
        project = await self.db.scalar(
            select(ProjectMeetingModel.project_id).where(
                ProjectMeetingModel.meeting_id == meeting.id,
            )
        )
        if project is None:
            return None
        lines = list(
            await self.db.scalars(
                select(DraftSegmentModel)
                .where(
                    DraftSegmentModel.meeting_id == meeting.id,
                )
                .order_by(DraftSegmentModel.sequence_order.desc())
                .limit(40)
            )
        )
        if not lines:
            return None
        context = _phrases(
            " ".join(line.content for line in lines if line.end_time >= lines[0].end_time - 60)
        )
        prior = {(card.payload.get("source_meeting_id"), card.payload.get("text")) for card in cards}
        source_ids = (
            select(MeetingModel.id)
            .join(ProjectMeetingModel)
            .where(
                ProjectMeetingModel.project_id == project,
                MeetingModel.status == MeetingStatus.READY,
                MeetingModel.is_deleted.is_(False),
                MeetingModel.created_at >= utc_now() - timedelta(days=90),
            )
            .order_by(MeetingModel.created_at.desc())
            .limit(30)
        )
        summaries = list(
            await self.db.scalars(select(SummaryModel).where(SummaryModel.meeting_id.in_(source_ids)))
        )
        options = [
            (summary.meeting_id, decision.get("text"), decision.get("segment_order"))
            for summary in summaries
            for decision in summary.decisions
            if isinstance(decision, dict)
        ]
        tasks = await self.db.scalars(
            select(ActionItemModel)
            .where(
                ActionItemModel.meeting_id.in_(source_ids),
                ActionItemModel.review_state == "approved",
            )
            .limit(200)
        )
        options.extend((task.meeting_id, task.description, task.source_segment_order) for task in tasks)
        best = None
        best_score = settings.memory_card_threshold
        for source, value, order in options:
            if not value or (str(source), value) in prior:
                continue
            words = _phrases(value)
            score = len(context & words) / max(1, len(context | words))
            if score >= best_score and (best is None or score > best_score):
                best_score = score
                best = {"source_meeting_id": str(source), "text": value, "segment_order": order}
        return AgentRoomCardModel(meeting_id=meeting.id, kind="memory", payload=best) if best else None

    async def visible(self, meeting_id: uuid.UUID, user_id: uuid.UUID) -> list[AgentRoomCardModel]:
        """Return cards that the viewer has not dismissed and whose sources they can see."""
        cards = list(
            await self.db.scalars(
                select(AgentRoomCardModel)
                .where(
                    AgentRoomCardModel.meeting_id == meeting_id,
                )
                .order_by(AgentRoomCardModel.created_at)
                .limit(100)
            )
        )
        ids = [card.id for card in cards]
        dismissals = {
            row.card_id: row.muted_kind
            for row in await self.db.scalars(
                select(AgentCardDismissalModel).where(
                    AgentCardDismissalModel.user_id == user_id,
                    AgentCardDismissalModel.card_id.in_(ids),
                )
            )
        }
        muted = {card.kind for card in cards if dismissals.get(card.id)}
        source_ids = {
            uuid.UUID(card.payload["source_meeting_id"])
            for card in cards
            if card.payload.get("source_meeting_id")
        }
        allowed = {
            str(mid)
            for mid in await self.db.scalars(
                select(MeetingModel.id).where(
                    MeetingModel.id.in_(source_ids),
                    MeetingModel.is_deleted.is_(False),
                    MeetingAccessPolicy(self.db).visible_meetings_clause(user_id),
                )
            )
        }
        return [
            card
            for card in cards
            if card.id not in dismissals
            and card.kind not in muted
            and (not card.payload.get("source_meeting_id") or card.payload["source_meeting_id"] in allowed)
        ]
