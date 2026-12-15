import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

import anyio
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.ai_service_client import AgentStreamClient
from app.core.clock import agent_now
from app.core.config import settings
from app.core.database import release_connection
from app.core.errors import AIUnavailableError, DomainError, NotFoundError
from app.core.security import create_agent_token
from app.models.agent import AgentConversationModel, AgentMessageModel
from app.models.meeting import MeetingModel
from app.models.project import ProjectMeetingModel
from app.models.transcript import TranscriptSegmentModel
from app.models.user import UserModel
from app.schemas.agent import AgentActionResponse, UiContext
from app.services.access_policy import MeetingAccessPolicy
from app.services.agent_actions import AgentActionService
from app.services.assistant.conversation_service import ConversationService
from app.services.assistant.project_scope import get_visible_project, project_scope_stamp
from app.services.assistant.turn_recovery import claim_turn, find_turn, finish_turn
from app.services.billing.quota_service import QuotaService
from app.services.chat_service import AI_ERROR_MESSAGE, ChatService
from app.services.redaction import visible_text
from app.services.sse import with_keepalive

logger = structlog.get_logger(__name__)
# The AI service answers its propose call before the backend request commits, so the proposal can be
# invisible for a few milliseconds when the stream relays it.
PROPOSAL_LOOKUP_ATTEMPTS = 8
PROPOSAL_LOOKUP_DELAY_SECONDS = 0.1

ACTION_TOOLS = frozenset(
    {
        "propose_transcript_edits",
        "propose_action_item_changes",
        "request_summary_regeneration",
        "create_artifact",
        "propose_redaction",
        "propose_proofread",
        "export_minutes",
        "propose_tasks",
        "propose_send_tasks",
        "propose_follow_up_email",
        "propose_follow_up_meeting",
        "propose_tags",
        "propose_agenda",
        "propose_remind",
    }
)


def sse(event_type: str, data: dict[str, Any]) -> str:
    """Format one Server-Sent Event.

    Args:
        event_type: Event name (``token``, ``tool_start``, ``tool_end``, ``proposal``,
            ``citation``, ``done``, ``error``).
        data: JSON-serializable payload.

    Returns:
        The event as an SSE text frame.
    """
    return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@dataclass(frozen=True, slots=True)
class PreparedTurn:
    """A turn that passed every pre-check and is ready to stream.

    Attributes:
        message: The user's message.
        use_agent: True when the plan includes the assistant's tools, False for plain Q&A.
        user_id: Asking user, or None for share-link guests.
        conversation_id: Persisted conversation (agent path only).
        thread_id: LangGraph thread id for multi-turn state (agent path only).
        base_revision: Transcript revision the turn starts from.
        ui_context: What the user was looking at, with ids checked against the meeting.
        scope: ``meeting`` or ``workspace``.
        project_id: Project filter of a workspace thread.
        turn_id: Stable user message ID used to reconcile a retry.
        attempt: Claimed execution attempt, or None when replaying a saved outcome.
        project_stamp: Visibility of project recordings at the start of this turn.
    """

    message: str
    use_agent: bool
    user_id: uuid.UUID | None
    conversation_id: uuid.UUID | None
    thread_id: str | None
    base_revision: int
    ui_context: dict[str, Any] | None = None
    scope: str = "meeting"
    project_id: uuid.UUID | None = None
    turn_id: uuid.UUID | None = None
    attempt: uuid.UUID | None = None
    project_stamp: str | None = None
    recipe: str | None = None


class AssistantService:
    """Runs one assistant turn: plain cited Q&A on the Free plan, the tool-using agent otherwise.

    Pre-checks run before streaming starts so failures are ordinary HTTP errors. The
    agent path commits the conversation and the user message before calling the AI
    service, because the agent calls back into this API (in other requests) and needs
    to see them.
    """

    def __init__(
        self,
        session: AsyncSession,
        chat: ChatService,
        agent_client: AgentStreamClient,
        actions: AgentActionService,
        quota: QuotaService,
        conversations: ConversationService | None = None,
    ) -> None:
        """Initialize the service.

        Args:
            session: Request session; also used while the response streams. It never holds a
                pooled connection across a wait on the AI service (see ``release_connection``).
            chat: Plain Q&A and conversation storage.
            agent_client: Streams turns from the AI service.
            actions: Reads proposals created by the agent's tools.
            quota: Plan gating and the monthly question limit.
            conversations: Thread storage; defaults to one on ``session``.
        """
        self.session = session
        self.chat = chat
        self.agent_client = agent_client
        self.actions = actions
        self.quota = quota
        self.conversations = conversations or ConversationService(session)

    async def prepare_turn(
        self,
        user: UserModel | None,
        meeting: MeetingModel,
        message: str,
        ui_context: UiContext | None = None,
        conversation_id: uuid.UUID | None = None,
        turn_id: uuid.UUID | None = None,
    ) -> PreparedTurn:
        """Check limits and persist the user's message when the agent will run.

        Args:
            user: Asking user, or None for share-link guests (plain Q&A only).
            meeting: Meeting already authorized for viewing.
            message: The user's message.
            ui_context: Segment ids and tab the user had open; unknown ids are dropped.
            conversation_id: Thread to continue; omitted means the latest thread of the meeting.
            turn_id: Client request ID reused on retry.

        Returns:
            A turn ready for :meth:`run_turn`.

        Raises:
            NotFoundError: ``CONVERSATION_NOT_FOUND`` for a thread that is not the caller's on this meeting.
            ConflictError: ``INDEX_NOT_READY`` when the meeting is not indexed.
            QuotaExceededError: ``RAG_QUESTION_LIMIT`` past the plan's monthly limit.
        """
        user_id = user.id if user else None
        conversation = None
        if user is not None and conversation_id is not None:
            conversation = await self.conversations.get_owned(conversation_id, user.id)
            if conversation.meeting_id != meeting.id:
                raise NotFoundError("Conversation not found.", code="CONVERSATION_NOT_FOUND")
        if conversation is None and turn_id:
            conversation = await self.session.scalar(
                select(AgentConversationModel)
                .join(AgentMessageModel, AgentMessageModel.conversation_id == AgentConversationModel.id)
                .where(
                    AgentMessageModel.id == turn_id,
                    AgentConversationModel.meeting_id == meeting.id,
                    AgentConversationModel.user_id == user_id,
                    AgentConversationModel.deleted_at.is_(None),
                )
            )
        previous = (
            await find_turn(self.session, conversation.id, turn_id, message)
            if conversation and turn_id
            else None
        )
        if previous is not None and (previous.turn_complete or previous.turn_wrote):
            await release_connection(self.session)
            assert conversation is not None
            return PreparedTurn(
                message, False, user_id, conversation.id, None, meeting.transcript_revision, turn_id=turn_id
            )
        await self.chat.check_can_ask(meeting, user_id, check_quota=previous is None)
        use_agent = user is not None and await self.quota.agent_tools_enabled(user.id)
        if not use_agent and turn_id is None:
            await release_connection(self.session)
            return PreparedTurn(
                message,
                False,
                user_id,
                conversation.id if conversation else None,
                None,
                meeting.transcript_revision,
            )

        resolved_context = await self._resolve_ui_context(meeting, ui_context) if use_agent else None
        if conversation is None:
            conversation = await self.chat.get_or_create_session(meeting.id, user_id)
        await self.conversations.ensure_title(conversation, message)
        attempt = await self._save_question(conversation.id, message, turn_id)
        return PreparedTurn(
            message,
            use_agent,
            user_id,
            conversation.id,
            conversation.langgraph_thread_id,
            meeting.transcript_revision,
            resolved_context,
            turn_id=turn_id,
            attempt=attempt,
        )

    async def prepare_workspace_turn(
        self,
        user: UserModel,
        conversation: AgentConversationModel,
        message: str,
        turn_id: uuid.UUID | None = None,
        *,
        project_stamp: str | None = None,
        recipe: str | None = None,
    ) -> PreparedTurn:
        """Check limits and persist the user's message of a workspace thread.

        Workspace threads are read-only, so they need no agent-tools plan; they count against
        the monthly question limit.

        Args:
            user: Asking user.
            conversation: Workspace thread owned by the user.
            message: The user's message.
            turn_id: Client request ID reused on retry.
            project_stamp: Visibility fingerprint for a project-scoped conversation.

        Returns:
            A turn ready for :meth:`run_turn` with ``meeting=None``.

        Raises:
            QuotaExceededError: ``RAG_QUESTION_LIMIT`` past the plan's monthly limit.
        """
        previous = await find_turn(self.session, conversation.id, turn_id, message) if turn_id else None
        if previous is None:
            await self.quota.assert_question_allowed(user.id)
        await self.conversations.ensure_title(conversation, message)
        attempt = await self._save_question(conversation.id, message, turn_id)
        thread_id = conversation.langgraph_thread_id
        if project_stamp is not None:
            thread_id = sha256(f"{thread_id}:{project_stamp}".encode()).hexdigest()
        return PreparedTurn(
            message,
            True,
            user.id,
            conversation.id,
            thread_id,
            0,
            scope=conversation.scope,
            project_id=conversation.project_id,
            turn_id=turn_id,
            attempt=attempt,
            project_stamp=project_stamp,
            recipe=recipe,
        )

    async def prepare_live_turn(
        self,
        user: UserModel,
        meeting: MeetingModel,
        conversation: AgentConversationModel,
        message: str,
        turn_id: uuid.UUID | None,
        recipe: str | None,
    ) -> PreparedTurn:
        """Prepare a private room assistant turn without requiring a final transcript index."""
        previous = await find_turn(self.session, conversation.id, turn_id, message) if turn_id else None
        if previous is None:
            await self.quota.assert_question_allowed(user.id)
        await self.conversations.ensure_title(conversation, message)
        attempt = await self._save_question(conversation.id, message, turn_id)
        project_id = await self.session.scalar(
            select(ProjectMeetingModel.project_id).where(ProjectMeetingModel.meeting_id == meeting.id)
        )
        if project_id is not None and not await get_visible_project(self.session, user.id, project_id):
            project_id = None
        stamp = "room-only"
        if project_id is not None:
            stamp = await project_scope_stamp(
                self.session, MeetingAccessPolicy(self.session), user.id, project_id
            )
        thread_id = sha256(f"{conversation.langgraph_thread_id}:{stamp}".encode()).hexdigest()
        return PreparedTurn(
            message,
            True,
            user.id,
            conversation.id,
            thread_id,
            meeting.transcript_revision,
            scope="live_meeting",
            project_id=project_id,
            project_stamp=stamp,
            turn_id=turn_id,
            attempt=attempt,
            recipe=recipe,
        )

    async def _save_question(
        self, conversation_id: uuid.UUID, message: str, turn_id: uuid.UUID | None
    ) -> uuid.UUID | None:
        attempt = None
        if turn_id is not None:
            attempt = await claim_turn(self.session, conversation_id, turn_id, message)
        else:
            self.session.add(
                AgentMessageModel(conversation_id=conversation_id, role="user", content=message)
            )
        await self.session.commit()
        return attempt

    async def _finish(self, prepared: PreparedTurn, *, complete: bool) -> None:
        if prepared.turn_id and prepared.attempt:
            await finish_turn(self.session, prepared.turn_id, prepared.attempt, complete=complete)
        await self.session.commit()

    async def run_turn(
        self, prepared: PreparedTurn, meeting: MeetingModel | None, user: UserModel | None
    ) -> AsyncIterator[str]:
        """Stream the turn's events as SSE frames.

        Args:
            prepared: Result of :meth:`prepare_turn`.
            meeting: The meeting being discussed; None for workspace threads.
            user: Asking user, or None for guests.

        Yields:
            SSE frames. Failures after streaming started arrive as an ``error`` event.
        """
        if prepared.turn_id and prepared.attempt is None:
            yield sse("done", {"message_id": str(prepared.turn_id), "grounded": None, "recovered": True})
            return
        if prepared.use_agent and user is not None:
            frames = self._run_agent(prepared, meeting, user)
        else:
            assert meeting is not None
            frames = self._run_qa(prepared, meeting)
        stream = with_keepalive(frames, settings.sse_keepalive_seconds)
        try:
            async for frame in stream:
                yield frame
        finally:
            with anyio.CancelScope(shield=True):
                await stream.aclose()
                if prepared.turn_id and prepared.attempt:
                    await self.session.rollback()
                    await self._finish(prepared, complete=False)

    async def _run_qa(self, prepared: PreparedTurn, meeting: MeetingModel) -> AsyncIterator[str]:
        try:
            answer = await self.chat.ask_question(
                meeting,
                prepared.user_id,
                prepared.message,
                prepared.conversation_id,
                question_saved=prepared.turn_id is not None,
            )
        except AIUnavailableError as exc:
            await self._finish(prepared, complete=False)
            yield sse("error", {"code": exc.code, "message": exc.message})
            return
        except DomainError as exc:
            yield sse("error", {"code": exc.code, "message": exc.message})
            return
        await self._finish(prepared, complete=True)
        yield sse("token", {"text": answer.content})
        for citation in answer.citations:
            yield sse("citation", citation)
        yield sse("done", {"message_id": str(answer.id), "grounded": answer.grounded})

    async def _run_agent(
        self, prepared: PreparedTurn, meeting: MeetingModel | None, user: UserModel
    ) -> AsyncIterator[str]:
        assert prepared.conversation_id is not None
        delegated_token = create_agent_token(
            user.id,
            meeting.id if meeting else None,
            prepared.conversation_id,
            user.token_version,
            prepared.turn_id,
            prepared.attempt,
        )
        payload = {
            "thread_id": prepared.thread_id,
            "conversation_id": str(prepared.conversation_id),
            "scope": prepared.scope,
            "meeting_id": str(meeting.id) if meeting else None,
            "project_id": str(prepared.project_id) if prepared.project_id else None,
            "now": agent_now().isoformat(),
            "user_name": user.full_name,
            "message": prepared.message,
            "recipe": prepared.recipe,
            "delegated_token": delegated_token,
            "base_revision": prepared.base_revision,
            "ui_context": prepared.ui_context,
        }

        text_parts: list[str] = []
        citations: list[dict[str, Any]] = []
        tool_calls: list[dict[str, Any]] = []
        cards: list[dict[str, Any]] = []
        failure: dict[str, str] | None = None
        upstream_done = False
        try:
            async for event in self.agent_client.stream_turn(payload):
                event_type, data = event["type"], event["data"]
                if event_type == "token":
                    text_parts.append(str(data.get("text", "")))
                    yield sse("token", data)
                elif event_type == "tool_start":
                    tool_calls.append({"name": data.get("name"), "args": data.get("args", {})})
                    yield sse("tool_start", data)
                elif event_type == "tool_end":
                    yield sse("tool_end", data)
                elif event_type == "proposal":
                    frame = await self._proposal_frame(data, prepared.conversation_id)
                    if frame:
                        yield frame
                elif event_type == "citation":
                    citations.append(data)
                    yield sse("citation", data)
                elif event_type == "card":
                    cards.append(data)
                    yield sse("card", data)
                elif event_type == "error":
                    failure = {
                        "code": str(data.get("code", "AGENT_ERROR")),
                        "message": str(data.get("message", "The assistant failed.")),
                    }
                    break
                elif event_type == "done":
                    upstream_done = True
                    break
        except AIUnavailableError as exc:
            failure = {"code": exc.code, "message": exc.message}
        except (asyncio.CancelledError, GeneratorExit):
            with anyio.CancelScope(shield=True):
                await self._save_cancelled(prepared, text_parts, citations, tool_calls, cards)
            raise

        if not upstream_done and failure is None:
            failure = {"code": "AI_UNAVAILABLE", "message": AI_ERROR_MESSAGE}
        is_action_response = any(call.get("name") in ACTION_TOOLS for call in tool_calls)
        grounded = None if failure or is_action_response else bool(citations)
        message = AgentMessageModel(
            conversation_id=prepared.conversation_id,
            role="assistant",
            content=AI_ERROR_MESSAGE if failure else "".join(text_parts),
            citations=citations,
            tool_calls=tool_calls,
            blocks=cards,
            project_scope_stamp=prepared.project_stamp,
            status="error" if failure else "ok",
            grounded=grounded,
        )
        self.session.add(message)
        await self._finish(prepared, complete=not failure)
        if failure:
            logger.warning("assistant_turn_failed", **failure)
            yield sse("error", failure)
        else:
            yield sse("done", {"message_id": str(message.id), "grounded": grounded})

    async def _proposal_frame(self, data: dict[str, Any], conversation_id: uuid.UUID) -> str | None:
        """Re-emit a proposal from the database so the client never sees unverified content."""
        try:
            action_id = uuid.UUID(str(data.get("action_id")))
        except ValueError:
            return None
        action = None
        for attempt in range(PROPOSAL_LOOKUP_ATTEMPTS):
            action = await self.actions.get_in_conversation(action_id, conversation_id)
            await release_connection(self.session)
            if action is not None:
                break
            if attempt + 1 < PROPOSAL_LOOKUP_ATTEMPTS:
                await asyncio.sleep(PROPOSAL_LOOKUP_DELAY_SECONDS)
        if action is None:
            return None
        return sse("proposal", AgentActionResponse.model_validate(action).model_dump(mode="json"))

    async def _save_cancelled(
        self,
        prepared: PreparedTurn,
        text_parts: list[str],
        citations: list[dict[str, Any]],
        tool_calls: list[dict[str, Any]],
        cards: list[dict[str, Any]],
    ) -> None:
        """Store what the user already received when they stopped the turn (FR-AGENT-21)."""
        assert prepared.conversation_id is not None
        self.session.add(
            AgentMessageModel(
                conversation_id=prepared.conversation_id,
                role="assistant",
                content="".join(text_parts),
                citations=citations,
                tool_calls=tool_calls,
                blocks=cards,
                project_scope_stamp=prepared.project_stamp,
                status="cancelled",
                grounded=None,
            )
        )
        await self.session.commit()

    async def _resolve_ui_context(
        self, meeting: MeetingModel, ui: UiContext | None
    ) -> dict[str, Any] | None:
        """Turn UI ids into segment descriptions, keeping only segments of this meeting."""
        if ui is None:
            return None
        wanted = [i for i in [ui.playing_segment_id, *ui.selected_segment_ids] if i is not None]
        found: dict[uuid.UUID, TranscriptSegmentModel] = {}
        if wanted:
            rows = await self.session.scalars(
                select(TranscriptSegmentModel).where(
                    TranscriptSegmentModel.meeting_id == meeting.id,
                    TranscriptSegmentModel.id.in_(wanted),
                )
            )
            found = {row.id: row for row in rows}

        def view(row: TranscriptSegmentModel) -> dict[str, Any]:
            return {
                "segment_id": str(row.id),
                "speaker_label": row.speaker_label,
                "start_time": row.start_time,
                "end_time": row.end_time,
                "text": visible_text(row.content, row.redacted_spans),
                "redacted": bool(row.redacted_spans),
            }

        playing = found.get(ui.playing_segment_id) if ui.playing_segment_id else None
        if playing is None and ui.playing_time is not None:
            playing = await self.session.scalar(
                select(TranscriptSegmentModel)
                .where(
                    TranscriptSegmentModel.meeting_id == meeting.id,
                    TranscriptSegmentModel.start_time <= ui.playing_time,
                )
                .order_by(TranscriptSegmentModel.start_time.desc())
                .limit(1)
            )
        return {
            "playing_segment": view(playing) if playing else None,
            "playing_time": ui.playing_time,
            "selected_segments": [view(found[i]) for i in ui.selected_segment_ids if i in found],
            "visible_range": list(ui.visible_range) if ui.visible_range else None,
            "active_tab": ui.active_tab,
        }
