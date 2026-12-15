from datetime import datetime
from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages


class AgentState(TypedDict):
    """Graph state of one assistant conversation.

    The checkpointer persists it per ``thread_id`` so follow-up questions keep their context.

    Attributes:
        messages: Conversation so far, merged with LangGraph's ``add_messages`` reducer.
        meeting_id: Meeting the conversation is about, or None for a workspace conversation.
        conversation_id: Backend conversation id, for tracing.
        revision: Transcript revision the current turn started from.
        turn_no: One-based number of the current user turn in this conversation.
        ui_context: What the user was looking at when sending the current message.
    """

    messages: Annotated[list[BaseMessage], add_messages]
    meeting_id: str | None
    conversation_id: str
    revision: int
    turn_no: int
    ui_context: dict[str, Any] | None


class TurnContext:
    """Per-turn dependencies and outputs, passed to tools through ``config["configurable"]``.

    Holds the backend client bound to the delegated token (the token itself is never
    given to the model) and collects what the stream adapter needs: citation sources
    and proposals created during the turn.
    """

    def __init__(
        self,
        backend: Any,
        meeting_id: str | None,
        conversation_id: str,
        base_revision: int,
        ui_context: dict[str, Any] | None = None,
        label_base: int = 0,
        proofreader: Any = None,
        redaction_scanner: Any = None,
        user_message: str = "",
        turn_no: int = 1,
        has_prior_context: bool = False,
        scope: str = "meeting",
        project_id: str | None = None,
        now: datetime | None = None,
        user_name: str | None = None,
        recipe: str | None = None,
    ) -> None:
        """Initialize the context.

        Args:
            backend: ``BackendToolClient`` executing calls as the delegated user.
            meeting_id: The meeting the turn is scoped to; None in a workspace conversation.
            conversation_id: Backend conversation id.
            base_revision: Transcript revision the turn started from; proposals are based on it.
            ui_context: Resolved screen state of the user for this turn.
            label_base: Offset added to citation labels so they never repeat across turns.
            proofreader: Corrector used by ``propose_proofread``; None disables the tool.
            redaction_scanner: Scanner for redaction candidates, if configured.
            user_message: Original user request for the current turn.
            turn_no: One-based conversation turn number.
            has_prior_context: Whether earlier conversation turns remain available to the model.
            scope: ``meeting`` or ``workspace``.
            project_id: Project a workspace conversation is limited to, if any.
            now: The instant the assistant should treat as current; None means the real clock.
            user_name: Display name of the user, so "my tasks" can be matched to an assignee.
        """
        self.backend = backend
        self.meeting_id = meeting_id
        self.conversation_id = conversation_id
        self.base_revision = base_revision
        self.ui_context = ui_context
        self.label_base = label_base
        self.proofreader = proofreader
        self.redaction_scanner = redaction_scanner
        self.user_message = user_message
        self.turn_no = turn_no
        self.has_prior_context = has_prior_context
        self.scope = scope
        self.project_id = project_id
        self.now = now
        self.user_name = user_name
        self.recipe = recipe
        self.cards: dict[str, dict[str, Any]] = {}
        self.sources: dict[str, dict[str, Any]] = {}
        self.proposals: list[dict[str, Any]] = []
        self.tool_calls = 0
