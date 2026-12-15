"""Search candidate queries constrained to visible meetings."""

import uuid

from sqlalchemy import Float, Select, cast, func, literal, literal_column, or_, select, union_all
from sqlalchemy.sql.elements import ColumnElement

from app.domain.enums import ReviewState
from app.models.meeting import MeetingModel
from app.models.participant import MeetingParticipantModel
from app.models.project import ProjectMeetingModel, ProjectModel
from app.models.summary import ActionItemModel
from app.models.tag import MeetingTagModel, TagModel
from app.models.transcript_chunk import TranscriptChunkModel
from app.services.access_policy import ACTIVE_PARTICIPANT_STATUSES, MeetingAccessPolicy
from app.services.search.query_parser import ParsedQuery


def candidates(
    policy: MeetingAccessPolicy,
    user_id: uuid.UUID,
    query: ParsedQuery,
    project_id: uuid.UUID | None,
    meeting_id: uuid.UUID | None,
) -> Select:
    """Build the meeting scope shared by lexical and semantic search."""
    stmt = (
        select(
            MeetingModel.id,
            MeetingModel.title,
            MeetingModel.created_at,
            MeetingModel.transcript_revision,
            MeetingModel.index_status,
            ProjectModel.id.label("project_id"),
            ProjectModel.name.label("project_name"),
            select(MeetingParticipantModel.id)
            .where(
                MeetingParticipantModel.meeting_id == MeetingModel.id,
                MeetingParticipantModel.user_id == user_id,
                MeetingParticipantModel.status.in_(ACTIVE_PARTICIPANT_STATUSES),
            )
            .exists()
            .label("participated"),
        )
        .outerjoin(ProjectMeetingModel, ProjectMeetingModel.meeting_id == MeetingModel.id)
        .outerjoin(
            ProjectModel,
            (ProjectModel.id == ProjectMeetingModel.project_id) & ProjectModel.deleted_at.is_(None),
        )
        .where(MeetingModel.is_deleted.is_(False), policy.visible_meetings_clause(user_id))
    )
    if meeting_id is not None:
        stmt = stmt.where(MeetingModel.id == meeting_id)
    if project_id is not None:
        stmt = stmt.where(ProjectModel.id == project_id)
    if query.project_ids:
        stmt = stmt.where(ProjectModel.id.in_(query.project_ids))
    if query.period:
        date = func.coalesce(MeetingModel.started_at, MeetingModel.scheduled_start, MeetingModel.created_at)
        stmt = stmt.where(date >= query.period[0], date < query.period[1])
    for tag in query.tags:
        stmt = stmt.where(
            select(MeetingTagModel.tag_id)
            .join(TagModel)
            .where(
                MeetingTagModel.meeting_id == MeetingModel.id,
                TagModel.name == tag,
            )
            .exists()
        )
    for person in query.people:
        stmt = stmt.where(
            select(MeetingParticipantModel.id)
            .where(
                MeetingParticipantModel.meeting_id == MeetingModel.id,
                MeetingParticipantModel.status.in_(ACTIVE_PARTICIPANT_STATUSES),
                or_(
                    func.concat(" ", func.f_fold(MeetingParticipantModel.display_name), " ").contains(
                        f" {person} ",
                        autoescape=True,
                    ),
                    func.split_part(func.lower(MeetingParticipantModel.email), "@", 1) == person,
                ),
            )
            .exists()
        )
    return stmt


def _score(column: ColumnElement, query: str) -> ColumnElement:
    value = func.f_fold(column)
    return func.greatest(func.similarity(value, query), func.word_similarity(query, value))


def _match(column: ColumnElement, query: str) -> ColumnElement:
    value = func.f_fold(column)
    return or_(
        value.bool_op("%")(query), value.bool_op("%>")(query), value.contains(query, autoescape=True)
    )


def lexical_query(scope: Select, query: str, limit: int) -> Select:
    """Build a single bounded SQL request for meetings, moments, and tasks."""
    visible = scope.cte("visible").prefix_with("NOT MATERIALIZED", dialect="postgresql")
    task = ActionItemModel
    meetings = select(
        literal("meetings").label("kind"),
        visible.c.id.label("result_id"),
        visible.c.id.label("meeting_id"),
        visible.c.title.label("text"),
        cast(literal(None), Float).label("start_time"),
        (_score(visible.c.title, query) if query else literal(0.0)).label("score"),
        visible.c.title.label("meeting_title"),
        visible.c.project_id,
        visible.c.project_name,
        visible.c.created_at,
        visible.c.participated,
    )
    moments = _moment_query(visible, query, limit)
    tasks = (
        select(
            literal("tasks"),
            task.id,
            visible.c.id,
            func.left(task.description, 600),
            cast(literal(None), Float),
            (_score(task.description, query) if query else literal(0.0)).label("score"),
            visible.c.title,
            visible.c.project_id,
            visible.c.project_name,
            visible.c.created_at,
            visible.c.participated,
        )
        .join(visible, task.meeting_id == visible.c.id)
        .where(task.review_state != ReviewState.DISMISSED)
    )
    if query:
        meetings = meetings.where(_match(visible.c.title, query))
        tasks = tasks.where(_match(task.description, query))
    groups = [
        stmt.order_by(stmt.selected_columns.score.desc(), visible.c.created_at.desc(), key).limit(limit)
        for stmt, key in ((meetings, visible.c.id), (tasks, task.id))
    ]
    return select(union_all(*groups, moments).subquery())


def _moment_query(visible: Select, query: str, limit: int) -> Select:
    chunk = TranscriptChunkModel
    columns = (
        literal("moments").label("kind"),
        chunk.id.label("result_id"),
        visible.c.id.label("meeting_id"),
        func.left(chunk.text, 600).label("text"),
        chunk.start_time,
    )
    context = (
        visible.c.title.label("meeting_title"),
        visible.c.project_id,
        visible.c.project_name,
        visible.c.created_at,
        visible.c.participated,
    )
    current = (
        chunk.transcript_revision == visible.c.transcript_revision,
        visible.c.index_status == "ready",
    )

    def rows(score: ColumnElement) -> Select:
        return (
            select(*columns, score.label("score"), *context)
            .join(visible, chunk.meeting_id == visible.c.id)
            .where(*current)
            .order_by(score.desc(), visible.c.created_at.desc(), chunk.id)
            .limit(limit)
        )

    if not query:
        return rows(literal(0.0))
    full_text = func.to_tsvector(literal_column("'simple'"), chunk.folded_text)
    needle = func.plainto_tsquery(literal_column("'simple'"), query)
    exact_match = full_text.bool_op("@@")(needle)
    exact = rows(func.ts_rank(full_text, needle)).where(exact_match).cte("exact_moments")
    fuzzy = rows(func.word_similarity(query, chunk.folded_text)).where(
        chunk.folded_text.bool_op("%>")(query), ~select(exact.c.result_id).exists()
    )
    return select(union_all(select(exact), fuzzy).subquery())
