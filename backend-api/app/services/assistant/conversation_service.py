import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Select, and_, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import NotFoundError, ValidationFailedError
from app.models.agent import AgentConversationModel, AgentMessageModel
from app.models.meeting import MeetingModel
from app.models.project import ProjectModel
from app.services.assistant.project_scope import require_project, visible_project

TITLE_LIMIT = 60
MAX_PAGE_SIZE = 50
MAX_TITLE_LENGTH = 120


@dataclass(frozen=True, slots=True)
class ConversationSummary:
    """A conversation as shown in the history list.

    Attributes:
        conversation: The stored thread.
        meeting_title: Title of the meeting a meeting-scope thread belongs to.
        last_message_at: Time of the latest message, or creation time when empty.
        message_count: Number of stored messages.
        project_name: Live project name if the owner can still access it.
    """

    conversation: AgentConversationModel
    meeting_title: str | None
    last_message_at: datetime
    message_count: int
    project_name: str | None = None


def derive_title(message: str) -> str:
    """Build a thread title from its first user message.

    Args:
        message: First user message.

    Returns:
        The message collapsed to one line and cut to 60 characters.
    """
    one_line = " ".join(message.split())
    return one_line if len(one_line) <= TITLE_LIMIT else one_line[: TITLE_LIMIT - 1].rstrip() + "…"


class ConversationService:
    """Creates, lists, renames and deletes a user's assistant conversations.

    Every read and write is bound to the owning user; callers authorize meeting access
    before creating a meeting-scope thread.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
        """
        self.session = session

    async def create(
        self,
        user_id: uuid.UUID,
        scope: str,
        meeting_id: uuid.UUID | None = None,
        project_id: uuid.UUID | None = None,
        meeting_ids: list[uuid.UUID] | None = None,
    ) -> AgentConversationModel:
        """Open a new empty conversation.

        Args:
            user_id: Owner.
            scope: ``meeting`` or ``workspace``.
            meeting_id: Required for ``meeting`` scope, forbidden for ``workspace``.
            project_id: Optional project filter of a workspace thread.

        Returns:
            The new conversation.

        Raises:
            ValidationFailedError: If the recording and project do not agree with the scope.
            PermissionDeniedError: If the caller cannot access the selected project.
        """
        if scope in ("meeting", "live_meeting") and meeting_id is None:
            raise ValidationFailedError(
                "A meeting conversation needs a meeting.", code="CONVERSATION_SCOPE_INVALID"
            )
        if scope in ("workspace", "meeting_set") and meeting_id is not None:
            raise ValidationFailedError(
                "A workspace conversation cannot belong to one meeting.", code="CONVERSATION_SCOPE_INVALID"
            )
        if (scope == "meeting_set") != bool(meeting_ids):
            raise ValidationFailedError(
                "Meeting set scope requires an explicit list.", code="CONVERSATION_SCOPE_INVALID"
            )
        if project_id is not None:
            if scope != "workspace":
                raise ValidationFailedError(
                    "Only workspace conversations can be limited to a project.",
                    code="CONVERSATION_SCOPE_INVALID",
                )
            await require_project(self.session, user_id, project_id)
        conversation = AgentConversationModel(
            scope=scope,
            meeting_id=meeting_id,
            project_id=project_id,
            user_id=user_id,
            meeting_ids=[str(mid) for mid in dict.fromkeys(meeting_ids)] if meeting_ids else None,
        )
        self.session.add(conversation)
        # Commit before answering: the client sends the first turn right after "New chat", and the
        # request-scoped commit would otherwise land after that request has already looked it up.
        await self.session.commit()
        return conversation

    async def get_owned(self, conversation_id: uuid.UUID, user_id: uuid.UUID) -> AgentConversationModel:
        """Return a live conversation of the user.

        Args:
            conversation_id: Conversation id.
            user_id: Requesting user.

        Returns:
            The conversation.

        Raises:
            NotFoundError: If it does not exist, is deleted, or belongs to someone else.
        """
        conversation = await self.session.scalar(
            select(AgentConversationModel).where(
                AgentConversationModel.id == conversation_id,
                AgentConversationModel.user_id == user_id,
                AgentConversationModel.deleted_at.is_(None),
            )
        )
        if conversation is None:
            raise NotFoundError("Conversation not found.", code="CONVERSATION_NOT_FOUND")
        return conversation

    async def latest_for_meeting(
        self, meeting_id: uuid.UUID, user_id: uuid.UUID
    ) -> AgentConversationModel | None:
        """Return the most recently created live thread of a user on a meeting."""
        return await self.session.scalar(
            select(AgentConversationModel)
            .where(
                AgentConversationModel.meeting_id == meeting_id,
                AgentConversationModel.user_id == user_id,
                AgentConversationModel.deleted_at.is_(None),
            )
            .order_by(AgentConversationModel.created_at.desc())
            .limit(1)
        )

    async def list(
        self,
        user_id: uuid.UUID,
        scope: str | None = None,
        meeting_id: uuid.UUID | None = None,
        query: str | None = None,
        limit: int = 30,
        offset: int = 0,
    ) -> list[ConversationSummary]:
        """List conversations that hold messages, most recently active first.

        Threads of meetings in the trash are left out.

        Args:
            user_id: Owner.
            scope: Optional ``meeting`` or ``workspace`` filter.
            meeting_id: Optional meeting filter.
            query: Optional text matched against titles and message content.
            limit: Page size, at most 50.
            offset: Rows to skip.

        Returns:
            Summaries in descending activity order.
        """
        stats = (
            select(
                AgentMessageModel.conversation_id.label("conversation_id"),
                func.max(AgentMessageModel.created_at).label("last_at"),
                func.count(AgentMessageModel.id).label("total"),
            )
            .group_by(AgentMessageModel.conversation_id)
            .subquery()
        )
        statement: Select = (
            select(
                AgentConversationModel,
                MeetingModel.title,
                stats.c.last_at,
                stats.c.total,
                ProjectModel.name,
            )
            .join(stats, stats.c.conversation_id == AgentConversationModel.id)
            .outerjoin(MeetingModel, MeetingModel.id == AgentConversationModel.meeting_id)
            .outerjoin(
                ProjectModel,
                (ProjectModel.id == AgentConversationModel.project_id) & visible_project(user_id),
            )
            .where(
                AgentConversationModel.user_id == user_id,
                AgentConversationModel.deleted_at.is_(None),
                or_(MeetingModel.id.is_(None), MeetingModel.is_deleted.is_(False)),
            )
        )
        if scope:
            statement = statement.where(AgentConversationModel.scope == scope)
        if meeting_id:
            statement = statement.where(AgentConversationModel.meeting_id == meeting_id)
        if query and query.strip():
            statement = statement.where(
                or_(AgentConversationModel.project_id.is_(None), ProjectModel.id.is_not(None))
            )
            pattern = f"%{query.strip().lower()}%"
            statement = statement.where(
                or_(
                    func.lower(func.coalesce(AgentConversationModel.title, "")).like(pattern),
                    func.lower(func.coalesce(MeetingModel.title, "")).like(pattern),
                    exists().where(
                        and_(
                            AgentMessageModel.conversation_id == AgentConversationModel.id,
                            func.lower(AgentMessageModel.content).like(pattern),
                        )
                    ),
                )
            )
        rows = await self.session.execute(
            statement.order_by(stats.c.last_at.desc()).limit(min(limit, MAX_PAGE_SIZE)).offset(offset)
        )
        return [
            ConversationSummary(conv, title, last_at, total, project_name)
            for conv, title, last_at, total, project_name in rows
        ]

    async def rename(self, conversation: AgentConversationModel, title: str) -> AgentConversationModel:
        """Set a conversation title.

        Args:
            conversation: Conversation owned by the caller.
            title: New title; surrounding whitespace is trimmed.

        Raises:
            ValidationFailedError: If the title is empty or too long.
        """
        cleaned = " ".join(title.split())
        if not cleaned or len(cleaned) > MAX_TITLE_LENGTH:
            raise ValidationFailedError("Invalid conversation title.", code="CONVERSATION_TITLE_INVALID")
        conversation.title = cleaned
        await self.session.flush()
        return conversation

    async def soft_delete(self, conversation: AgentConversationModel) -> None:
        """Hide a conversation; its messages are kept."""
        conversation.deleted_at = utc_now()
        await self.session.flush()

    async def ensure_title(self, conversation: AgentConversationModel, first_message: str) -> None:
        """Give an untitled conversation a title from its first user message."""
        if not conversation.title:
            conversation.title = derive_title(first_message)
            await self.session.flush()
