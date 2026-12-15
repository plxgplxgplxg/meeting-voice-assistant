import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import structlog
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, RemoveMessage, ToolMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph.state import CompiledStateGraph

from app.agent.backend_client import BackendToolClient
from app.agent.proofread import Proofreader
from app.agent.redaction_scan import RedactionScanner
from app.agent.state import TurnContext
from app.core.errors import ServiceError

logger = structlog.get_logger(__name__)

CITATION_PATTERN = re.compile(r"\[(S\d+)\]")
CARD_PATTERN = re.compile(r"\[([MT]\d+)\]")
STEP_SEPARATOR = "\n\n"
SUMMARY_LIMIT = 200
SOURCES_PER_TURN = 50
MAX_ANSWER_CHARS = 12000


@dataclass(frozen=True, slots=True)
class AgentTurnRequest:
    """One user message to run through the agent."""

    thread_id: str
    conversation_id: str
    meeting_id: str | None
    message: str
    base_revision: int
    ui_context: dict[str, Any] | None = None
    scope: str = "meeting"
    project_id: str | None = None
    now: datetime | None = None
    user_name: str | None = None
    recipe: str | None = None


def chunk_text(chunk: AIMessageChunk) -> str:
    """Extract plain text from a streamed model chunk (string or list of content parts)."""
    content = chunk.content
    if isinstance(content, str):
        return content
    return "".join(
        part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text"
    )


class AgentTurnRunner:
    """Runs a turn on the compiled graph and translates LangGraph output into SSE-ready events.

    Events: ``token``, ``tool_start``, ``tool_end``, ``proposal``, ``citation``, ``card``, ``done``, ``error``.
    The runner owns the per-turn context, so the delegated token only ever lives in the
    backend client and never enters model-visible state.
    """

    def __init__(
        self, graph: CompiledStateGraph, recursion_limit: int, proofreader: Proofreader | None = None,
        redaction_scanner: RedactionScanner | None = None,
        workspace_graph: CompiledStateGraph | None = None,
        live_graph: CompiledStateGraph | None = None,
    ) -> None:
        """Initialize the runner.

        Args:
            graph: Compiled assistant graph.
            recursion_limit: Maximum graph steps per turn.
            proofreader: Spelling corrector used by the ``propose_proofread`` tool.
            redaction_scanner: Scanner for redactions across the transcript.
            workspace_graph: Graph of workspace conversations (read-only tools); None disables them.
        """
        self.graph = graph
        self.workspace_graph = workspace_graph
        self.live_graph = live_graph
        self.recursion_limit = recursion_limit
        self.proofreader = proofreader
        self.redaction_scanner = redaction_scanner

    async def run(
        self, request: AgentTurnRequest, backend: BackendToolClient
    ) -> AsyncIterator[dict[str, Any]]:
        """Run one turn and yield events as they happen.

        Args:
            request: The user's message and conversation identifiers.
            backend: Backend client bound to the delegated token.

        Yields:
            Events ``{"type": ..., "data": {...}}``. Failures arrive as an ``error`` event.
        """
        graph = {
            "meeting": self.graph, "live_meeting": self.live_graph,
            "workspace": self.workspace_graph, "meeting_set": self.workspace_graph,
        }.get(request.scope)
        if graph is None:
            yield {"type": "error", "data": {"code": "AGENT_SCOPE_UNAVAILABLE", "message": "Workspace assistant is not available."}}
            return
        config: dict[str, Any] = {
            "configurable": {"thread_id": request.thread_id},
            "recursion_limit": self.recursion_limit,
        }
        try:
            snapshot = await graph.aget_state(config)
            previous = snapshot.values or {}
            turn_no = int(previous.get("turn_no", 0)) + 1
        except Exception:
            logger.exception("agent_state_unavailable", conversation_id=request.conversation_id)
            yield {"type": "error", "data": {"code": "AGENT_ERROR", "message": "StateUnavailable"}}
            return
        previous_revision = previous.get("revision")
        reset_history = previous_revision is not None and previous_revision != request.base_revision
        context = TurnContext(
            backend,
            request.meeting_id,
            request.conversation_id,
            request.base_revision,
            ui_context=request.ui_context,
            label_base=(turn_no - 1) * SOURCES_PER_TURN,
            proofreader=self.proofreader,
            redaction_scanner=self.redaction_scanner,
            user_message=request.message,
            turn_no=turn_no,
            has_prior_context=bool(previous.get("messages")) and not reset_history,
            scope=request.scope,
            project_id=request.project_id,
            now=request.now,
            user_name=request.user_name,
            recipe=request.recipe,
        )
        config["configurable"]["turn"] = context
        removals = [RemoveMessage(id=message.id) for message in previous.get("messages", []) if message.id] if reset_history else []
        graph_input = {
            "messages": [*removals, HumanMessage(request.message)],
            "meeting_id": request.meeting_id,
            "conversation_id": request.conversation_id,
            "revision": request.base_revision,
            "turn_no": turn_no,
            "ui_context": request.ui_context,
        }

        answer: list[str] = []
        streamed_since_update = False
        gap_pending = False
        announced: set[str] = set()
        emitted_proposals = 0
        try:
            async for mode, data in graph.astream(
                graph_input, config, stream_mode=["messages", "updates"]
            ):
                if mode == "messages":
                    chunk, metadata = data
                    if isinstance(chunk, AIMessageChunk) and metadata.get("langgraph_node") == "agent":
                        text = chunk_text(chunk)
                        if text:
                            if gap_pending and answer:
                                text = STEP_SEPARATOR + text
                            gap_pending = False
                            if sum(map(len, answer)) + len(text) > MAX_ANSWER_CHARS:
                                yield {"type": "error", "data": {"code": "AGENT_OUTPUT_LIMIT", "message": "Assistant output exceeded the limit."}}
                                return
                            answer.append(text)
                            streamed_since_update = True
                            yield {"type": "token", "data": {"text": text}}
                    continue

                for node, update in data.items():
                    for message in (update or {}).get("messages", []):
                        if node == "agent" and isinstance(message, AIMessage):
                            if not streamed_since_update and isinstance(message.content, str) and message.content:
                                if gap_pending and answer:
                                    message = message.model_copy(update={"content": STEP_SEPARATOR + message.content})
                                gap_pending = False
                                if sum(map(len, answer)) + len(message.content) > MAX_ANSWER_CHARS:
                                    yield {"type": "error", "data": {"code": "AGENT_OUTPUT_LIMIT", "message": "Assistant output exceeded the limit."}}
                                    return
                                answer.append(message.content)
                                yield {"type": "token", "data": {"text": message.content}}
                            gap_pending = bool(answer)
                            streamed_since_update = False
                            for call in message.tool_calls:
                                if call["id"] not in announced:
                                    announced.add(call["id"])
                                    context.tool_calls += 1
                                    yield {
                                        "type": "tool_start",
                                        "data": {"name": call["name"], "args": call["args"]},
                                    }
                        elif node == "tools" and isinstance(message, ToolMessage):
                            yield {
                                "type": "tool_end",
                                "data": {
                                    "name": message.name,
                                    "summary": str(message.content)[:SUMMARY_LIMIT],
                                },
                            }
                            while emitted_proposals < len(context.proposals):
                                yield {"type": "proposal", "data": context.proposals[emitted_proposals]}
                                emitted_proposals += 1
        except GraphRecursionError:
            yield {
                "type": "error",
                "data": {"code": "AGENT_RECURSION_LIMIT", "message": "The assistant took too many steps."},
            }
            return
        except ServiceError as exc:
            yield {"type": "error", "data": {"code": exc.code, "message": exc.message}}
            return
        except Exception as exc:
            logger.exception("agent_turn_failed", conversation_id=request.conversation_id)
            yield {"type": "error", "data": {"code": "AGENT_ERROR", "message": type(exc).__name__}}
            return

        text = "".join(answer)
        for label in dict.fromkeys(CITATION_PATTERN.findall(text)):
            source = context.sources.get(label)
            if source:
                yield {"type": "citation", "data": source}
        for label in dict.fromkeys(CARD_PATTERN.findall(text)):
            card = context.cards.get(label)
            if card:
                yield {"type": "card", "data": card}
        yield {"type": "done", "data": {}}
