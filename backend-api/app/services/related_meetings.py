import math
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.digest import MeetingDigestModel
from app.models.meeting import MeetingModel
from app.models.project import ProjectMeetingModel
from app.models.tag import MeetingTagModel
from app.services.access_policy import MeetingAccessPolicy

SIMILARITY_THRESHOLD = 0.75
MAX_RELATED = 5
SIMILAR_CANDIDATES = 300
WHY_SCORES = {"same_series": 3, "same_project": 2, "same_tag": 2, "similar": 1}
WHY_PRIORITY = ("same_series", "same_project", "same_tag", "similar")


@dataclass(frozen=True, slots=True)
class RelatedMeeting:
    """A meeting related to another one.

    Attributes:
        meeting: The related meeting.
        why: Strongest reason: same_series, same_project, same_tag or similar.
        score: Ranking score, higher first.
    """

    meeting: MeetingModel
    why: str
    score: float


def cosine(left: Sequence[float], right: Sequence[float]) -> float:
    """Cosine similarity of two vectors, 0.0 when either is empty or they differ in length."""
    if not left or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    norm = math.sqrt(sum(a * a for a in left)) * math.sqrt(sum(b * b for b in right))
    return dot / norm if norm else 0.0


def rank_related(
    reasons: Mapping[uuid.UUID, set[str]],
    similarity: Mapping[uuid.UUID, float],
    created_at: Mapping[uuid.UUID, datetime],
    limit: int = MAX_RELATED,
) -> list[tuple[uuid.UUID, str, float]]:
    """Order candidate meetings by how strongly they relate to the subject.

    A meeting with several reasons keeps the strongest as its label and gains the others'
    scores, so a meeting in the same project and sharing a tag outranks one with a single link.
    Similarity below the threshold is not a reason. Ties go to the more recent meeting.

    Args:
        reasons: Reasons per candidate, among same_series, same_project, same_tag.
        similarity: Digest cosine similarity per candidate.
        created_at: Creation time per candidate, for tie-breaking.
        limit: Maximum number of results.

    Returns:
        Tuples ``(meeting_id, why, score)``, best first.
    """
    merged: dict[uuid.UUID, set[str]] = {key: set(value) for key, value in reasons.items()}
    for meeting_id, value in similarity.items():
        if value >= SIMILARITY_THRESHOLD:
            merged.setdefault(meeting_id, set()).add("similar")
    scored = []
    for meeting_id, found in merged.items():
        score = sum(WHY_SCORES[reason] for reason in found) + similarity.get(meeting_id, 0.0)
        why = next(reason for reason in WHY_PRIORITY if reason in found)
        scored.append((meeting_id, why, round(score, 4)))
    scored.sort(key=lambda row: (row[2], created_at[row[0]]), reverse=True)
    return scored[:limit]


class RelatedMeetingsService:
    """Finds meetings related to one meeting that the viewer is allowed to see."""

    def __init__(self, session: AsyncSession, policy: MeetingAccessPolicy) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            policy: Access policy used to hide meetings the viewer cannot see.
        """
        self.session = session
        self.policy = policy

    async def related(self, meeting: MeetingModel, viewer_id: uuid.UUID) -> list[RelatedMeeting]:
        """Return up to five related meetings.

        Args:
            meeting: The meeting being viewed.
            viewer_id: User asking; only meetings they can see are returned.

        Returns:
            Related meetings, best first.
        """
        visible = MeetingModel.id != meeting.id
        scope = await self.session.scalars(
            select(MeetingModel).where(
                visible,
                MeetingModel.is_deleted.is_(False),
                self.policy.visible_meetings_clause(viewer_id),
            )
        )
        candidates = {m.id: m for m in scope}
        if not candidates:
            return []
        reasons = await self._structural_reasons(meeting, candidates)
        similarity = await self._similarity(meeting, candidates)
        ranked = rank_related(
            reasons, similarity, {key: value.created_at for key, value in candidates.items()}
        )
        return [RelatedMeeting(candidates[mid], why, score) for mid, why, score in ranked]

    async def _structural_reasons(
        self, meeting: MeetingModel, candidates: Mapping[uuid.UUID, MeetingModel]
    ) -> dict[uuid.UUID, set[str]]:
        reasons: dict[uuid.UUID, set[str]] = {}

        def add(meeting_id: uuid.UUID, reason: str) -> None:
            if meeting_id in candidates:
                reasons.setdefault(meeting_id, set()).add(reason)

        for candidate in candidates.values():
            linked = meeting.series_id is not None and candidate.series_id == meeting.series_id
            follows = candidate.follows_meeting_id == meeting.id or candidate.id == meeting.follows_meeting_id
            if linked or follows:
                add(candidate.id, "same_series")
        project_id = await self.session.scalar(
            select(ProjectMeetingModel.project_id).where(ProjectMeetingModel.meeting_id == meeting.id)
        )
        if project_id is not None:
            rows = await self.session.scalars(
                select(ProjectMeetingModel.meeting_id).where(ProjectMeetingModel.project_id == project_id)
            )
            for meeting_id in rows:
                add(meeting_id, "same_project")
        own_tags = select(MeetingTagModel.tag_id).where(MeetingTagModel.meeting_id == meeting.id)
        shared = await self.session.scalars(
            select(MeetingTagModel.meeting_id).where(MeetingTagModel.tag_id.in_(own_tags)).distinct()
        )
        for meeting_id in shared:
            add(meeting_id, "same_tag")
        return reasons

    async def _similarity(
        self, meeting: MeetingModel, candidates: Mapping[uuid.UUID, MeetingModel]
    ) -> dict[uuid.UUID, float]:
        own = await self.session.get(MeetingDigestModel, meeting.id)
        if own is None or not own.embedding:
            return {}
        recent = sorted(candidates.values(), key=lambda m: m.created_at, reverse=True)[:SIMILAR_CANDIDATES]
        digests = await self.session.scalars(
            select(MeetingDigestModel).where(MeetingDigestModel.meeting_id.in_([m.id for m in recent]))
        )
        return {d.meeting_id: cosine(own.embedding, d.embedding or []) for d in digests}
