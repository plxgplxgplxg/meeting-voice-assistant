import uuid
from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Annotated

import structlog
from fastapi import Depends, Header, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import HTTPConnection

from app.clients.ai_service_client import (
    AgentStreamClient,
    AIServiceClient,
    HttpAgentStreamClient,
    HttpAIServiceClient,
)
from app.clients.live_asr_client import LiveAsrConnector, WebsocketLiveAsrConnector
from app.core.config import settings
from app.core.database import async_session_factory, get_db_session
from app.core.ephemeral_store import EphemeralStore
from app.core.errors import AuthenticationError, PermissionDeniedError
from app.core.security import decode_jwt_token
from app.domain.actor import Actor
from app.domain.enums import Permission
from app.models.meeting import MeetingModel
from app.models.user import UserModel
from app.services.access_policy import MeetingAccessPolicy
from app.services.account.account_security_service import AccountSecurityService
from app.services.account.email_verification_service import EmailVerificationService
from app.services.agent_actions import AgentActionService
from app.services.agent_tools import AgentToolService
from app.services.artifact_service import ArtifactService
from app.services.assistant.conversation_service import ConversationService
from app.services.assistant_service import AssistantService
from app.services.audio_service import AudioService
from app.services.auth_service import AuthService
from app.services.billing.plan_service import PlanService
from app.services.billing.quota_service import QuotaService
from app.services.chat_service import ChatService
from app.services.delivery.task_delivery_service import TaskDeliveryService
from app.services.email_ledger import EmailLedger
from app.services.event_bus import EventBus, build_event_bus
from app.services.export.service import ExportService
from app.services.google_oauth_service import GoogleClient, HttpGoogleClient
from app.services.integrations.google_calendar_connect import GoogleCalendarConnector
from app.services.invitations.calendar_scheduler import CalendarScheduler
from app.services.invitations.invite_mailer import InviteMailer
from app.services.live.session_service import LiveSessionService, PcmEncoder
from app.services.live.turn_service import TurnService
from app.services.mailer import Mailer, build_mailer
from app.services.meeting_lifecycle_service import MeetingLifecycleService
from app.services.meeting_service import MeetingService
from app.services.meeting_trash_service import MeetingTrashService
from app.services.otp.otp_service import OtpService
from app.services.participant_service import ParticipantService
from app.services.password_reset_service import PasswordResetService
from app.services.processing.commands import ProcessingCommands
from app.services.processing.jobs import JobService
from app.services.processing.outbox import OutboxService
from app.services.project_invite_service import ProjectInviteService
from app.services.project_service import ProjectService
from app.services.recap_service import RecapService
from app.services.related_meetings import RelatedMeetingsService
from app.services.retrieval_service import RetrievalService, TranscriptRetriever
from app.services.room.room_events import RoomEvents
from app.services.room.room_service import RoomService
from app.services.session_service import SessionService
from app.services.share_link_service import ShareLinkService
from app.services.storage_service import StorageService
from app.services.summary_service import SummaryService
from app.services.tag_service import TagService
from app.services.task_service import TaskService
from app.services.transcript_editor import TranscriptEditor
from app.services.transcript_service import TranscriptService
from app.services.user_service import UserService
from app.services.workspace_search.workspace_retrieval_service import WorkspaceRetrievalService

http_bearer = HTTPBearer(auto_error=False)

DbSession = Annotated[AsyncSession, Depends(get_db_session)]


def get_ephemeral_store(connection: HTTPConnection) -> EphemeralStore:
    """Provide the shared short-lived key/value store created at startup."""
    store: EphemeralStore = connection.app.state.ephemeral_store
    return store


Ephemeral = Annotated[EphemeralStore, Depends(get_ephemeral_store)]
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(http_bearer)]


async def _load_user_from_token(token: str, db: AsyncSession, store: EphemeralStore) -> UserModel:
    """Resolve and validate the user referenced by an access token.

    Args:
        token: Encoded JWT access token.
        db: Active database session.
        store: Shared store holding revoked session ids.

    Returns:
        The active user the token belongs to.

    Raises:
        AuthenticationError: If the token is invalid, wrong type, stale, or the user is gone.
        PermissionDeniedError: If the account is deactivated.
    """
    payload = decode_jwt_token(token)
    if payload.get("type") != "access":
        raise AuthenticationError("Invalid or expired token.", code="INVALID_TOKEN")

    try:
        user_id = uuid.UUID(str(payload.get("sub")))
    except ValueError as exc:
        raise AuthenticationError("Invalid or expired token.", code="INVALID_TOKEN") from exc

    user = (await db.execute(select(UserModel).where(UserModel.id == user_id))).scalar_one_or_none()
    if user is None or payload.get("tv") != user.token_version:
        raise AuthenticationError("Invalid or expired token.", code="INVALID_TOKEN")
    session_id = payload.get("sid")
    if session_id and not await SessionService(db, store).is_active(str(session_id)):
        raise AuthenticationError("Session was signed out.", code="SESSION_REVOKED")
    if not user.is_active:
        raise PermissionDeniedError("User account is deactivated.", code="ACCOUNT_DISABLED")
    structlog.contextvars.bind_contextvars(user_id=str(user.id))
    return user


async def get_current_user(auth: BearerCredentials, db: DbSession, store: Ephemeral) -> UserModel:
    """Require an authenticated user.

    Args:
        auth: Parsed Authorization header.
        db: Active database session.
        store: Shared store holding revoked session ids.

    Returns:
        The authenticated user.

    Raises:
        AuthenticationError: If no valid access token is presented.
    """
    if not auth or not auth.credentials:
        raise AuthenticationError("Authentication required.")
    return await _load_user_from_token(auth.credentials, db, store)


async def get_current_user_optional(
    auth: BearerCredentials, db: DbSession, store: Ephemeral
) -> UserModel | None:
    """Resolve the user when a valid token is presented, otherwise None.

    Args:
        auth: Parsed Authorization header.
        db: Active database session.

    Returns:
        The authenticated user, or None for anonymous or invalid credentials.
    """
    if not auth or not auth.credentials:
        return None
    try:
        return await _load_user_from_token(auth.credentials, db, store)
    except (AuthenticationError, PermissionDeniedError):
        return None


CurrentUser = Annotated[UserModel, Depends(get_current_user)]
OptionalUser = Annotated[UserModel | None, Depends(get_current_user_optional)]


async def get_actor(
    user: OptionalUser,
    share: Annotated[str | None, Query(alias="share")] = None,
    share_header: Annotated[str | None, Header(alias="X-Meeting-Share")] = None,
) -> Actor:
    """Build the acting identity from the bearer token and optional share token.

    Args:
        user: User resolved from the Authorization header, if any.
        share: Share token from the ``share`` query parameter.
        share_header: Share token sent in a header to avoid API URL logging.

    Returns:
        Actor carrying the user id and share token.
    """
    token = share_header if share_header is not None else share
    if user is not None:
        return Actor(user_id=user.id, share_token=token, via="user")
    return Actor(user_id=None, share_token=token, via="share")


ActorDep = Annotated[Actor, Depends(get_actor)]


def get_access_policy(db: DbSession) -> MeetingAccessPolicy:
    """Provide the meeting access policy bound to the request session."""
    return MeetingAccessPolicy(db)


AccessPolicy = Annotated[MeetingAccessPolicy, Depends(get_access_policy)]


def meeting_for(permission: Permission) -> Callable[..., Awaitable[MeetingModel]]:
    """Create a dependency that loads the path meeting after an access check.

    Args:
        permission: Minimum permission the caller must hold.

    Returns:
        FastAPI dependency resolving ``meeting_id`` from the path.
    """

    async def dependency(meeting_id: uuid.UUID, actor: ActorDep, policy: AccessPolicy) -> MeetingModel:
        return await policy.require(actor, meeting_id, permission)

    return dependency


MeetingForView = Annotated[MeetingModel, Depends(meeting_for(Permission.VIEW))]
MeetingForEdit = Annotated[MeetingModel, Depends(meeting_for(Permission.EDIT))]
MeetingForManage = Annotated[MeetingModel, Depends(meeting_for(Permission.MANAGE))]


def get_ai_client(request: Request) -> AIServiceClient:
    """Provide the AI service client backed by the lifespan HTTP client."""
    return HttpAIServiceClient(settings.ai_service_url, settings.ai_service_token, request.state.http_client)


def get_storage_service() -> StorageService:
    """Provide the object storage service."""
    return StorageService()


AIClient = Annotated[AIServiceClient, Depends(get_ai_client)]
Storage = Annotated[StorageService, Depends(get_storage_service)]


def get_meeting_service(db: DbSession, policy: AccessPolicy) -> MeetingService:
    """Provide the meeting service."""
    return MeetingService(db, policy, QuotaService(db))


def get_meeting_trash_service(db: DbSession, storage: Storage) -> MeetingTrashService:
    """Provide the meeting trash service."""
    return MeetingTrashService(db, storage)


def get_share_link_service(db: DbSession) -> ShareLinkService:
    """Provide the share link service."""
    return ShareLinkService(db)


def get_transcript_service(db: DbSession) -> TranscriptService:
    """Provide the transcript service."""
    return TranscriptService(db)


def get_summary_service(db: DbSession) -> SummaryService:
    """Provide the summary service."""
    return SummaryService(db)


def get_quota_service(db: DbSession) -> QuotaService:
    """Provide the quota service."""
    return QuotaService(db)


def get_plan_service(db: DbSession) -> PlanService:
    """Provide the plan service."""
    return PlanService(db)


def get_job_service(db: DbSession) -> JobService:
    """Provide the processing job service."""
    return JobService(db)


def get_retriever(db: DbSession, ai_client: AIClient) -> TranscriptRetriever:
    """Provide hybrid transcript retrieval."""
    return RetrievalService(db, ai_client)


Retriever = Annotated[TranscriptRetriever, Depends(get_retriever)]


def get_processing_commands(
    db: DbSession, jobs: Annotated[JobService, Depends(get_job_service)]
) -> ProcessingCommands:
    """Provide the user-triggered processing commands."""
    return ProcessingCommands(db, jobs)


def get_chat_service(db: DbSession, ai_client: AIClient, retriever: Retriever) -> ChatService:
    """Provide the chat service."""
    return ChatService(db, ai_client, retriever)


def get_export_service(db: DbSession) -> ExportService:
    """Provide the export service."""
    return ExportService(db)


def get_audio_service(
    db: DbSession,
    storage: Storage,
    quota: Annotated[QuotaService, Depends(get_quota_service)],
    jobs: Annotated[JobService, Depends(get_job_service)],
) -> AudioService:
    """Provide the audio ingestion service."""
    return AudioService(db, storage, quota, jobs)


MeetingServiceDep = Annotated[MeetingService, Depends(get_meeting_service)]
MeetingTrashServiceDep = Annotated[MeetingTrashService, Depends(get_meeting_trash_service)]
ShareLinkServiceDep = Annotated[ShareLinkService, Depends(get_share_link_service)]
TranscriptServiceDep = Annotated[TranscriptService, Depends(get_transcript_service)]
SummaryServiceDep = Annotated[SummaryService, Depends(get_summary_service)]
QuotaServiceDep = Annotated[QuotaService, Depends(get_quota_service)]
PlanServiceDep = Annotated[PlanService, Depends(get_plan_service)]
ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
ExportServiceDep = Annotated[ExportService, Depends(get_export_service)]
AudioServiceDep = Annotated[AudioService, Depends(get_audio_service)]
ProcessingCommandsDep = Annotated[ProcessingCommands, Depends(get_processing_commands)]


def get_event_bus(db: DbSession) -> EventBus:
    """Provide the in-process event bus bound to the request transaction."""
    return build_event_bus(db)


def get_transcript_editor(
    db: DbSession, policy: AccessPolicy, events: Annotated[EventBus, Depends(get_event_bus)]
) -> TranscriptEditor:
    """Provide the transcript command layer."""
    return TranscriptEditor(db, policy, events)


TranscriptEditorDep = Annotated[TranscriptEditor, Depends(get_transcript_editor)]


def get_agent_stream_client(request: Request) -> AgentStreamClient:
    """Provide the streaming client for assistant turns."""
    return HttpAgentStreamClient(
        settings.ai_service_url, settings.ai_service_token, request.state.http_client
    )


AgentStream = Annotated[AgentStreamClient, Depends(get_agent_stream_client)]


def get_agent_action_service(
    db: DbSession,
    policy: AccessPolicy,
    editor: TranscriptEditorDep,
    summaries: Annotated[SummaryService, Depends(get_summary_service)],
    commands: Annotated[ProcessingCommands, Depends(get_processing_commands)],
    quota: Annotated[QuotaService, Depends(get_quota_service)],
) -> AgentActionService:
    """Provide the proposal service."""
    return AgentActionService(db, policy, editor, summaries, commands, quota)


def get_agent_tool_service(
    db: DbSession,
    policy: AccessPolicy,
    retriever: Retriever,
    summaries: Annotated[SummaryService, Depends(get_summary_service)],
) -> AgentToolService:
    """Provide the assistant's read tools."""
    return AgentToolService(db, policy, retriever, summaries)


def get_workspace_retrieval_service(
    db: DbSession,
    policy: AccessPolicy,
    ai_client: AIClient,
    retriever: Retriever,
    tools: Annotated[AgentToolService, Depends(get_agent_tool_service)],
) -> WorkspaceRetrievalService:
    """Provide the assistant's cross-meeting read tools."""
    return WorkspaceRetrievalService(db, policy, ai_client, retriever, tools)


def get_artifact_service(db: DbSession, storage: Storage) -> ArtifactService:
    """Provide artifact generation and storage."""
    return ArtifactService(db, storage)


def get_assistant_service(
    db: DbSession,
    chat: Annotated[ChatService, Depends(get_chat_service)],
    agent_client: AgentStream,
    actions: Annotated[AgentActionService, Depends(get_agent_action_service)],
    quota: Annotated[QuotaService, Depends(get_quota_service)],
) -> AssistantService:
    """Provide the assistant turn orchestrator."""
    return AssistantService(db, chat, agent_client, actions, quota)


def get_conversation_service(db: DbSession) -> ConversationService:
    """Provide assistant conversation storage."""
    return ConversationService(db)


AgentActionServiceDep = Annotated[AgentActionService, Depends(get_agent_action_service)]
AgentToolServiceDep = Annotated[AgentToolService, Depends(get_agent_tool_service)]
ArtifactServiceDep = Annotated[ArtifactService, Depends(get_artifact_service)]
WorkspaceRetrievalServiceDep = Annotated[
    WorkspaceRetrievalService, Depends(get_workspace_retrieval_service)
]
AssistantServiceDep = Annotated[AssistantService, Depends(get_assistant_service)]
ConversationServiceDep = Annotated[ConversationService, Depends(get_conversation_service)]


async def authenticate_access_token(token: str, db: AsyncSession, store: EphemeralStore) -> UserModel:
    """Resolve the user of an access token sent outside the Authorization header (WebSocket).

    Args:
        token: Encoded JWT access token.
        db: Active database session.
        store: Shared store holding revoked session ids.

    Returns:
        The active user the token belongs to.

    Raises:
        AuthenticationError: If the token is invalid or stale.
        PermissionDeniedError: If the account is deactivated.
    """
    return await _load_user_from_token(token, db, store)


SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]


def get_session_factory() -> SessionFactory:
    """Provide the factory long-lived connections use to open short database sessions."""
    return async_session_factory


def get_live_connector() -> LiveAsrConnector:
    """Provide the connector to the AI service's live speech recognition."""
    return WebsocketLiveAsrConnector()


def get_live_encoder() -> PcmEncoder | None:
    """Provide the PCM encoder for finishing live recordings; None selects ffmpeg."""
    return None


def get_live_session_service(
    db: DbSession,
    storage: Storage,
    quota: Annotated[QuotaService, Depends(get_quota_service)],
    jobs: Annotated[JobService, Depends(get_job_service)],
    encoder: Annotated[PcmEncoder | None, Depends(get_live_encoder)],
) -> LiveSessionService:
    """Provide the live recording service bound to the request session."""
    return LiveSessionService(db, storage, quota, jobs, encoder)


LiveSessionServiceDep = Annotated[LiveSessionService, Depends(get_live_session_service)]

SessionFactoryDep = Annotated[SessionFactory, Depends(get_session_factory)]


async def get_session_id(auth: BearerCredentials) -> str | None:
    """Session (token family) id carried by the caller's access token, if any."""
    if not auth or not auth.credentials:
        return None
    sid = decode_jwt_token(auth.credentials).get("sid")
    return str(sid) if sid else None


CurrentSessionId = Annotated[str | None, Depends(get_session_id)]


def get_session_service(db: DbSession, store: Ephemeral) -> SessionService:
    """Provide the session service bound to the request."""
    return SessionService(db, store)


SessionServiceDep = Annotated[SessionService, Depends(get_session_service)]


def get_auth_service(db: DbSession, sessions: SessionServiceDep) -> AuthService:
    """Provide the authentication service."""
    return AuthService(db, sessions)


def get_user_service(db: DbSession, sessions: SessionServiceDep) -> UserService:
    """Provide the user account service."""
    return UserService(db, sessions)


def get_google_client(request: Request) -> GoogleClient:
    """Provide the Google client backed by the lifespan HTTP client."""
    return HttpGoogleClient(request.state.http_client)


def get_mailer() -> Mailer:
    """Provide the outgoing mail sender."""
    return build_mailer()


def get_otp_service(
    store: Ephemeral, mailer: Annotated[Mailer, Depends(get_mailer)]
) -> OtpService:
    """Provide the one-time code service."""
    return OtpService(store, mailer)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
OtpServiceDep = Annotated[OtpService, Depends(get_otp_service)]


def get_password_reset_service(
    db: DbSession, otp: OtpServiceDep, users: UserServiceDep
) -> PasswordResetService:
    """Provide the password reset flow."""
    return PasswordResetService(db, otp, users)


def get_email_verification_service(otp: OtpServiceDep) -> EmailVerificationService:
    """Provide email verification."""
    return EmailVerificationService(otp)


def get_account_security_service(
    db: DbSession, otp: OtpServiceDep, users: UserServiceDep, mailer: Annotated[Mailer, Depends(get_mailer)]
) -> AccountSecurityService:
    """Provide the code-gated account actions."""
    return AccountSecurityService(db, otp, users, mailer)


PasswordResetServiceDep = Annotated[PasswordResetService, Depends(get_password_reset_service)]
EmailVerificationServiceDep = Annotated[EmailVerificationService, Depends(get_email_verification_service)]
AccountSecurityServiceDep = Annotated[AccountSecurityService, Depends(get_account_security_service)]


async def get_verified_user(user: CurrentUser) -> UserModel:
    """Require a user who confirmed their email.

    Raises:
        PermissionDeniedError: ``EMAIL_NOT_VERIFIED`` for accounts that have not verified.
    """
    if not user.email_verified:
        raise PermissionDeniedError("Verify your email to use this feature.", code="EMAIL_NOT_VERIFIED")
    return user


VerifiedUser = Annotated[UserModel, Depends(get_verified_user)]


def get_project_service(db: DbSession) -> ProjectService:
    """Provide the project service."""
    return ProjectService(db)


ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]


def get_project_invite_service(
    db: DbSession, projects: ProjectServiceDep, mailer: Annotated[Mailer, Depends(get_mailer)]
) -> ProjectInviteService:
    """Provide the project invitation service."""
    return ProjectInviteService(db, projects, projects.activities, mailer)


ProjectInviteServiceDep = Annotated[ProjectInviteService, Depends(get_project_invite_service)]


def get_room_events(db: DbSession) -> RoomEvents:
    """Provide the room event writer bound to the request transaction."""
    return RoomEvents(db)


RoomEventsDep = Annotated[RoomEvents, Depends(get_room_events)]


def get_participant_service(db: DbSession, store: Ephemeral, events: RoomEventsDep) -> ParticipantService:
    """Provide the participant service."""
    return ParticipantService(db, store, events)


def get_turn_service(db: DbSession, events: RoomEventsDep) -> TurnService:
    """Provide the recording turn service."""
    return TurnService(db, events)


def get_tag_service(db: DbSession) -> TagService:
    """Provide the tag service."""
    return TagService(db)


def get_email_ledger(db: DbSession, mailer: Annotated[Mailer, Depends(get_mailer)]) -> EmailLedger:
    """Provide the idempotent email sender."""
    return EmailLedger(db, mailer)


ParticipantServiceDep = Annotated[ParticipantService, Depends(get_participant_service)]
TurnServiceDep = Annotated[TurnService, Depends(get_turn_service)]
TagServiceDep = Annotated[TagService, Depends(get_tag_service)]
EmailLedgerDep = Annotated[EmailLedger, Depends(get_email_ledger)]


def get_lifecycle_service(
    db: DbSession,
    participants: ParticipantServiceDep,
    live: LiveSessionServiceDep,
    turns: TurnServiceDep,
    tags: TagServiceDep,
    ledger: EmailLedgerDep,
    events: RoomEventsDep,
) -> MeetingLifecycleService:
    """Provide the meeting lifecycle service."""
    return MeetingLifecycleService(
        db, participants, live, turns, tags, InviteMailer(ledger), events,
        CalendarScheduler(GoogleCalendarConnector(db)),
    )


LifecycleServiceDep = Annotated[MeetingLifecycleService, Depends(get_lifecycle_service)]


def get_room_service(db: DbSession, events: RoomEventsDep) -> RoomService:
    """Provide the room service (chat, note, agenda, highlights)."""
    return RoomService(db, events)


def get_calendar_connector(db: DbSession) -> GoogleCalendarConnector:
    """Provide the Google Calendar connection manager."""
    return GoogleCalendarConnector(db)


CalendarConnectorDep = Annotated[GoogleCalendarConnector, Depends(get_calendar_connector)]


def get_task_delivery_service(
    db: DbSession, connector: CalendarConnectorDep
) -> TaskDeliveryService:
    """Provide the service that schedules task deliveries."""
    return TaskDeliveryService(db, OutboxService(db), connector)


TaskDeliveryDep = Annotated[TaskDeliveryService, Depends(get_task_delivery_service)]


def get_task_service(
    db: DbSession, policy: AccessPolicy, events: RoomEventsDep, delivery: TaskDeliveryDep
) -> TaskService:
    """Provide the action item service, wired to keep deliveries in sync with edits."""
    return TaskService(db, policy, events, on_changed=delivery.on_item_changed)


def get_recap_service(db: DbSession, ledger: EmailLedgerDep) -> RecapService:
    """Provide the post-meeting recap service."""
    return RecapService(db, ledger, OutboxService(db))


RecapServiceDep = Annotated[RecapService, Depends(get_recap_service)]


def get_related_meetings_service(db: DbSession, policy: AccessPolicy) -> RelatedMeetingsService:
    """Provide the related-meetings finder."""
    return RelatedMeetingsService(db, policy)


RelatedMeetingsDep = Annotated[RelatedMeetingsService, Depends(get_related_meetings_service)]
RoomServiceDep = Annotated[RoomService, Depends(get_room_service)]
TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]
