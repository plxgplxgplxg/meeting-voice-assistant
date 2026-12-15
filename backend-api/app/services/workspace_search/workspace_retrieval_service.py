import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.ai_service_client import AIServiceClient
from app.core.clock import agent_now, utc_now
from app.core.errors import AIUnavailableError, PermissionDeniedError
from app.domain.actor import Actor
from app.domain.enums import MeetingStatus, Permission
from app.models.digest import MeetingDigestModel
from app.models.meeting import MeetingModel
from app.models.project import ProjectMeetingModel, ProjectMemberModel, ProjectModel
from app.models.summary import ActionItemModel
from app.models.transcript import TranscriptSegmentModel
from app.schemas.workspace_agent import (
    ActionItemHit,
    ActionItemQuery,
    ActionItemsResponse,
    CategoryStat,
    MeetingFilter,
    MeetingHit,
    MeetingSearchRequest,
    MeetingSearchResponse,
    MeetingStatsResponse,
    TranscriptHit,
    TranscriptSearchRequest,
    TranscriptSearchResponse,
    TrashMeetingHit,
    TrashSearchRequest,
    TrashSearchResponse,
    WorkspaceSummaryResponse,
)
from app.services.access_policy import MeetingAccessPolicy
from app.services.agent_tools import AgentToolService
from app.services.assistant.project_scope import visible_project
from app.services.meeting_trash_service import TRASH_RETENTION
from app.services.redaction import visible_text
from app.services.retrieval_service import TranscriptRetriever
from app.services.workspace_search.digest_indexer import digest_text
from app.services.workspace_search.period import resolve_period
from app.services.workspace_search.ranking import (
    bm25_rank,
    dense_rank,
    fold,
    reciprocal_rank_fusion,
    tokenize,
)
from app.services.workspace_search.taxonomy import CATEGORY_LABELS

MAX_CANDIDATES = 500
SNIPPET_CHARS = 280
TRANSCRIPT_MEETING_BUDGET = 8
READY_STATUSES = (MeetingStatus.READY.value,)
PROCESSING_STATUSES = (
    MeetingStatus.UPLOADED.value,
    MeetingStatus.TRANSCRIBING.value,
    MeetingStatus.SUMMARIZING.value,
    MeetingStatus.INDEXING.value,
)


@dataclass(frozen=True, slots=True)
class Candidate:
    """A visible meeting together with its digest, if one exists yet."""

    meeting: MeetingModel
    digest: MeetingDigestModel | None

    @property
    def category(self) -> str:
        """Taxonomy key, ``other`` while no digest exists."""
        return self.digest.category if self.digest else "other"

    @property
    def processing(self) -> bool:
        """Whether the meeting is still being transcribed, summarized or indexed."""
        return self.meeting.status in PROCESSING_STATUSES


@dataclass(frozen=True, slots=True)
class DateRange:
    """Half-open range of meeting dates a question was limited to."""

    start: datetime
    end: datetime

    @property
    def first_day(self) -> date:
        """First day included."""
        return self.start.date()

    @property
    def last_day(self) -> date:
        """Last day included."""
        return (self.end - timedelta(days=1)).date()


class WorkspaceRetrievalService:
    """Read-only cross-meeting questions, answered summary-first and always inside the user's rights.

    Tier 1 ranks one small digest per meeting; tier 2 lists action items; tier 3 opens transcript
    chunks of only the few meetings tier 1 selected. Visibility is applied in SQL before any ranking,
    so a meeting the user cannot read can never influence a result.
    """

    def __init__(
        self,
        session: AsyncSession,
        policy: MeetingAccessPolicy,
        ai_client: AIServiceClient,
        retriever: TranscriptRetriever,
        tools: AgentToolService,
        clock: Callable[[], datetime] = agent_now,
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            policy: Authorization seam providing the visibility predicate.
            ai_client: Client used to embed queries for digest ranking.
            retriever: Hybrid transcript search.
            tools: Single-meeting reads, reused for summaries.
            clock: Source of the current time, injectable for tests.
        """
        self.session = session
        self.policy = policy
        self.ai_client = ai_client
        self.retriever = retriever
        self.tools = tools
        self.clock = clock

    async def search_meetings(self, actor: Actor, request: MeetingSearchRequest) -> MeetingSearchResponse:
        """Rank meetings against a query, or list the most recent when the query is empty.

        Args:
            actor: Delegated user.
            request: Query and filters.

        Returns:
            Meetings best first, with the resolved date range.
        """
        now = self.clock()
        window = self._window(request.period, now)
        candidates = await self._candidates(actor, request, window)
        if request.category and not request.query.strip():
            candidates = [c for c in candidates if c.digest is not None]
        ordered = await self._rank(candidates, request.query)
        chosen = ordered[: request.limit]
        projects = await self._project_names(actor, [c.meeting.id for c, _ in chosen], request.project_id)
        hits = [self._hit(c, score, projects.get(c.meeting.id, [])) for c, score in chosen]
        return MeetingSearchResponse(
            meetings=hits,
            total_matched=len(ordered),
            period_start=window.first_day if window else None,
            period_end=window.last_day if window else None,
            as_of=now,
        )

    async def search_trash(self, actor: Actor, request: TrashSearchRequest) -> TrashSearchResponse:
        """Search only the caller's recoverable trash, with periods applied to deletion time.

        Args:
            actor: Authenticated user on whose behalf the agent searches.
            request: Topic, deletion period, and maximum result count.

        Returns:
            Recoverable recordings, newest deletion first. Permanently deleted items cannot be returned.
        """
        assert actor.user_id is not None
        now = self.clock()
        window = self._window(request.period, now)
        statement = (
            select(MeetingModel, MeetingDigestModel)
            .outerjoin(MeetingDigestModel, MeetingDigestModel.meeting_id == MeetingModel.id)
            .where(
                MeetingModel.created_by == actor.user_id,
                MeetingModel.is_deleted.is_(True),
                MeetingModel.deleted_at > utc_now() - TRASH_RETENTION,
            )
            .order_by(MeetingModel.deleted_at.desc(), MeetingModel.id)
            .limit(MAX_CANDIDATES)
        )
        if window:
            statement = statement.where(
                MeetingModel.deleted_at >= window.start, MeetingModel.deleted_at < window.end
            )
        candidates = [
            Candidate(meeting, digest) for meeting, digest in (await self.session.execute(statement)).all()
        ]
        ranked = (
            await self._rank(candidates, request.query)
            if request.query.strip()
            else [(c, None) for c in candidates]
        )
        # Recent deletions remain first even when searching for a topic.
        matches = {candidate.meeting.id for candidate, _ in ranked}
        selected = [candidate for candidate in candidates if candidate.meeting.id in matches]
        hits = [
            TrashMeetingHit(
                meeting_id=c.meeting.id,
                title=c.meeting.title,
                meeting_date=c.meeting.created_at.date(),
                deleted_at=c.meeting.deleted_at,
                purge_at=c.meeting.deleted_at + TRASH_RETENTION,
                summary_snippet=(c.digest.executive_summary if c.digest else "")[:SNIPPET_CHARS],
                category_label=CATEGORY_LABELS.get(c.category, c.category),
            )
            for c in selected[: request.limit]
        ]
        return TrashSearchResponse(
            meetings=hits,
            total_matched=len(selected),
            period_start=window.first_day if window else None,
            period_end=window.last_day if window else None,
            as_of=now,
        )

    async def search_transcripts(
        self, actor: Actor, request: TranscriptSearchRequest
    ) -> TranscriptSearchResponse:
        """Find transcript passages, choosing the meetings to open from their digests first.

        Args:
            actor: Delegated user.
            request: Query, optional explicit meetings, and filters.

        Returns:
            Passages best first with their meetings.
        """
        now = self.clock()
        window = self._window(request.period, now)
        explicit = request.meeting_ids
        scope = request.model_copy(update={"period": None}) if explicit else request
        candidates = await self._candidates(actor, scope, None if explicit else window)
        by_id = {c.meeting.id: c for c in candidates}
        if explicit:
            selected = [by_id[i] for i in dict.fromkeys(explicit) if i in by_id]
        else:
            ranked = await self._rank(candidates, request.query)
            pool = [c for c, _ in ranked] or candidates
            selected = pool[:TRANSCRIPT_MEETING_BUDGET]
        selected = [c for c in selected if not c.processing]
        ids = [c.meeting.id for c in selected]
        chunks = await self.retriever.search_many(ids, request.query, request.k, request.speaker)
        hits = [
            TranscriptHit(
                meeting_id=chunk.meeting_id,
                meeting_title=by_id[chunk.meeting_id].meeting.title,
                meeting_date=by_id[chunk.meeting_id].meeting.created_at.date(),
                chunk_id=chunk.id,
                segment_id=chunk.segment_ids[0] if chunk.segment_ids else None,
                speaker_label=chunk.speaker_label,
                start_time=chunk.start_time,
                end_time=chunk.end_time,
                text=chunk.text,
                score=chunk.score,
            )
            for chunk in chunks
            if chunk.meeting_id in by_id
        ]
        if explicit and not hits and selected:
            hits = await self._selected_passages(selected, request)
        return TranscriptSearchResponse(
            hits=hits,
            searched_meeting_ids=ids,
            period_start=window.first_day if window else None,
            period_end=window.last_day if window else None,
            as_of=now,
        )

    async def _selected_passages(
        self, selected: list[Candidate], request: TranscriptSearchRequest
    ) -> list[TranscriptHit]:
        names = {candidate.meeting.id: candidate.meeting for candidate in selected}
        segment = TranscriptSegmentModel
        position = (
            func.row_number()
            .over(partition_by=segment.meeting_id, order_by=segment.sequence_order)
            .label("position")
        )
        rows = select(segment.id, position).where(segment.meeting_id.in_(names))
        if request.speaker:
            rows = rows.where(segment.speaker_label.ilike(f"%{request.speaker}%"))
        candidates = rows.subquery()
        excerpt = await self.session.scalars(
            select(segment)
            .join(candidates, candidates.c.id == segment.id)
            .where(candidates.c.position <= 30)
            .order_by(candidates.c.position, segment.meeting_id)
        )
        terms = set(tokenize(request.query, drop_stopwords=True))
        ranked = []
        for item in excerpt:
            text = visible_text(item.content, item.redacted_spans)
            score = len(terms & set(tokenize(text))) / max(1, len(terms))
            if text:
                ranked.append((score, item, text))
        ranked.sort(key=lambda item: -item[0])
        return [
            TranscriptHit(
                meeting_id=item.meeting_id,
                meeting_title=names[item.meeting_id].title,
                meeting_date=names[item.meeting_id].created_at.date(),
                chunk_id=item.id,
                segment_id=item.id,
                speaker_label=item.speaker_label,
                start_time=item.start_time,
                end_time=item.end_time,
                text=text[:800],
                score=score,
            )
            for score, item, text in ranked[: request.k]
        ]

    async def list_action_items(self, actor: Actor, query: ActionItemQuery) -> ActionItemsResponse:
        """List action items of visible meetings.

        An item belongs to a period through the date of its meeting. When an assignee is named,
        items of that person that fall due in the period are included too.
        "Overdue" means pending with a due date before now.

        Args:
            actor: Delegated user.
            query: Filters.

        Returns:
            Items in chronological order, with the resolved date range.
        """
        now = self.clock()
        window = self._window(query.period, now)
        candidates = await self._candidates(actor, query, window, widen_for_assignee=bool(query.assignee))
        by_id = {c.meeting.id: c for c in candidates}
        if not by_id:
            return ActionItemsResponse(
                items=[],
                total=0,
                as_of=now,
                period_start=window.first_day if window else None,
                period_end=window.last_day if window else None,
            )
        statement = (
            select(ActionItemModel)
            .where(ActionItemModel.meeting_id.in_(by_id), ActionItemModel.review_state != "dismissed")
            .order_by(ActionItemModel.created_at, ActionItemModel.id)
        )
        if query.created_by_me:
            statement = statement.where(ActionItemModel.created_by == actor.user_id)
        rows = (await self.session.scalars(statement)).all()
        assignee = fold(query.assignee) if query.assignee else None
        matched: list[ActionItemHit] = []
        for item in rows:
            meeting = by_id[item.meeting_id].meeting
            overdue = item.status == "pending" and item.due_date is not None and item.due_date < now
            if query.status != "any" and item.status != query.status:
                continue
            if query.overdue and not overdue:
                continue
            if assignee and assignee not in fold(item.assignee):
                continue
            if window and not self._item_in_window(item, meeting, window, bool(assignee)):
                continue
            matched.append(
                ActionItemHit(
                    id=item.id,
                    description=item.description,
                    assignee=item.assignee,
                    status=item.status,
                    due_date=item.due_date,
                    overdue=overdue,
                    meeting_id=meeting.id,
                    meeting_title=meeting.title,
                    meeting_date=meeting.created_at.date(),
                )
            )
        matched.sort(key=lambda h: (h.meeting_date, h.due_date or datetime.max.replace(tzinfo=now.tzinfo)))
        return ActionItemsResponse(
            items=matched[: query.limit],
            total=len(matched),
            period_start=window.first_day if window else None,
            period_end=window.last_day if window else None,
            as_of=now,
        )

    async def stats(self, actor: Actor, flt: MeetingFilter) -> MeetingStatsResponse:
        """Count finished meetings and sum their duration, in total and per category.

        Meetings in the trash, belonging to other users, or still processing are not counted.

        Args:
            actor: Delegated user.
            flt: Filters.

        Returns:
            Totals and a per-category breakdown, largest first.
        """
        now = self.clock()
        window = self._window(flt.period, now)
        candidates = [c for c in await self._candidates(actor, flt, window) if not c.processing]
        buckets: dict[str, list[float]] = {}
        for candidate in candidates:
            buckets.setdefault(candidate.category, []).append(candidate.meeting.duration_seconds)
        by_category = sorted(
            (
                CategoryStat(
                    category=key,
                    label=CATEGORY_LABELS.get(key, key),
                    meetings=len(values),
                    hours=round(sum(values) / 3600, 2),
                )
                for key, values in buckets.items()
            ),
            key=lambda stat: (-stat.meetings, stat.category),
        )
        return MeetingStatsResponse(
            meetings=len(candidates),
            total_hours=round(sum(s.hours for s in by_category), 2),
            by_category=by_category,
            period_start=window.first_day if window else None,
            period_end=window.last_day if window else None,
            as_of=now,
        )

    async def get_summary(
        self, actor: Actor, meeting_id: uuid.UUID, *, project_id: uuid.UUID | None = None
    ) -> WorkspaceSummaryResponse:
        """Summary, key points and action items of one meeting the user can view.

        Args:
            actor: Delegated user.
            meeting_id: Meeting to read.
            project_id: Project the meeting must belong to, when scoped.

        Returns:
            The summary with identifying fields.

        Raises:
            PermissionDeniedError: If the meeting is not visible to the user.
        """
        if project_id is not None:
            linked = await self.session.scalar(
                select(ProjectMeetingModel.id).where(
                    ProjectMeetingModel.project_id == project_id,
                    ProjectMeetingModel.meeting_id == meeting_id,
                )
            )
            if linked is None:
                raise PermissionDeniedError(
                    "This meeting is outside the selected project.", code="AGENT_SCOPE_MISMATCH"
                )
        meeting = await self.policy.require(actor, meeting_id, Permission.VIEW)
        base = await self.tools.get_summary(actor, meeting_id)
        digest = await self.session.get(MeetingDigestModel, meeting_id)
        return WorkspaceSummaryResponse(
            **base.model_dump(),
            meeting_id=meeting.id,
            title=meeting.title,
            meeting_date=meeting.created_at.date(),
            category=digest.category if digest else "other",
            topics=list(digest.topics) if digest else [],
        )

    @staticmethod
    def _window(period: str | None, now: datetime) -> DateRange | None:
        if period is None:
            return None
        start, end = resolve_period(period, now)
        return DateRange(start, end)

    @staticmethod
    def _item_in_window(
        item: ActionItemModel, meeting: MeetingModel, window: DateRange, include_due: bool
    ) -> bool:
        in_meeting = window.start <= meeting.created_at < window.end
        in_due = item.due_date is not None and window.start <= item.due_date < window.end
        return in_meeting or (include_due and in_due)

    async def _candidates(
        self,
        actor: Actor,
        flt: MeetingFilter,
        window: DateRange | None,
        widen_for_assignee: bool = False,
    ) -> list[Candidate]:
        """Visible, non-deleted, finished-or-processing meetings matching the filters, newest first."""
        assert actor.user_id is not None
        statement = (
            select(MeetingModel, MeetingDigestModel)
            .outerjoin(MeetingDigestModel, MeetingDigestModel.meeting_id == MeetingModel.id)
            .where(
                self.policy.visible_meetings_clause(actor.user_id),
                MeetingModel.is_deleted.is_(False),
                MeetingModel.status.in_((*READY_STATUSES, *PROCESSING_STATUSES)),
            )
            .order_by(MeetingModel.created_at.desc(), MeetingModel.id)
            .limit(MAX_CANDIDATES)
        )
        if window and not widen_for_assignee:
            statement = statement.where(
                MeetingModel.created_at >= window.start, MeetingModel.created_at < window.end
            )
        if flt.meeting_ids is not None:
            statement = statement.where(MeetingModel.id.in_(flt.meeting_ids))
        if flt.category:
            statement = statement.where(
                or_(MeetingDigestModel.category == flt.category, MeetingDigestModel.meeting_id.is_(None))
            )
        if flt.project_id:
            statement = statement.where(
                MeetingModel.id.in_(
                    select(ProjectMeetingModel.meeting_id)
                    .join(ProjectModel, ProjectModel.id == ProjectMeetingModel.project_id)
                    .where(ProjectMeetingModel.project_id == flt.project_id, visible_project(actor.user_id))
                )
            )
        rows = (await self.session.execute(statement)).all()
        speaker = fold(flt.speaker) if flt.speaker else None
        return [
            Candidate(meeting, digest)
            for meeting, digest in rows
            if not speaker
            or (digest is not None and any(speaker in fold(name) for name in digest.speakers))
        ]

    async def _rank(
        self, candidates: Sequence[Candidate], query: str
    ) -> list[tuple[Candidate, float | None]]:
        """Order candidates by relevance (BM25 and embedding fused), or keep recency when no query."""
        if not query.strip():
            return [(c, None) for c in candidates]
        by_id = {str(c.meeting.id): c for c in candidates}
        documents = {key: self._document(c) for key, c in by_id.items()}
        lexical = bm25_rank(query, documents)
        dense = await self._dense(query, by_id)
        fused = reciprocal_rank_fusion([lexical, dense])
        return [(by_id[key], round(score, 4)) for key, score in fused]

    async def _dense(self, query: str, by_id: dict[str, Candidate]) -> list[str]:
        vectors = {key: c.digest.embedding for key, c in by_id.items() if c.digest and c.digest.embedding}
        if not vectors:
            return []
        try:
            query_vector = (await self.ai_client.embed([query], "query"))[0]
        except AIUnavailableError:
            return []
        return dense_rank(query_vector, vectors)

    @staticmethod
    def _document(candidate: Candidate) -> str:
        digest = candidate.digest
        if digest is None:
            return candidate.meeting.title
        base = digest_text(
            candidate.meeting.title,
            digest.executive_summary,
            digest.key_points,
            digest.topics,
            digest.category,
        )
        return f"{base}\n{' '.join(digest.speakers)}"

    async def _project_names(
        self, actor: Actor, meeting_ids: Sequence[uuid.UUID], project_id: uuid.UUID | None = None
    ) -> dict[uuid.UUID, list[str]]:
        if not meeting_ids or actor.user_id is None:
            return {}
        statement = (
            select(ProjectMeetingModel.meeting_id, ProjectModel.name)
            .join(ProjectModel, ProjectModel.id == ProjectMeetingModel.project_id)
            .join(ProjectMemberModel, ProjectMemberModel.project_id == ProjectModel.id)
            .where(
                ProjectMeetingModel.meeting_id.in_(meeting_ids),
                ProjectMemberModel.user_id == actor.user_id,
                ProjectModel.deleted_at.is_(None),
            )
            .order_by(ProjectModel.name)
        )
        if project_id is not None:
            statement = statement.where(ProjectModel.id == project_id)
        rows = await self.session.execute(statement)
        names: dict[uuid.UUID, list[str]] = {}
        for meeting_id, name in rows.all():
            names.setdefault(meeting_id, []).append(name)
        return names

    @staticmethod
    def _hit(candidate: Candidate, score: float | None, projects: list[str]) -> MeetingHit:
        meeting, digest = candidate.meeting, candidate.digest
        summary = digest.executive_summary if digest else ""
        return MeetingHit(
            meeting_id=meeting.id,
            title=meeting.title,
            meeting_date=meeting.created_at.date(),
            created_at=meeting.created_at,
            duration_seconds=meeting.duration_seconds,
            status=meeting.status,
            processing=candidate.processing,
            category=candidate.category,
            category_label=CATEGORY_LABELS.get(candidate.category, candidate.category),
            topics=list(digest.topics) if digest else [],
            speakers=list(digest.speakers) if digest else [],
            summary_snippet=summary[:SNIPPET_CHARS],
            project_names=projects,
            score=score,
        )
