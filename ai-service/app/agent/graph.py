from collections.abc import Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool, ToolException
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import RetryPolicy
from pydantic import ValidationError

from app.agent.backend_client import BackendToolError
from app.agent.context import format_current_date, format_current_user, format_ui_context, prepare_history
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.state import AgentState
from app.agent.tools import CONNECTION_ERRORS, cited_segment_lines, wrap_transcript
from app.agent.workspace_tools import search_meetings, search_transcripts

RECOVERABLE_TOOL_ERRORS = (ValidationError, ToolException)
TOOL_RETRY = RetryPolicy(max_attempts=2, initial_interval=0.2, retry_on=CONNECTION_ERRORS)


def build_graph(
    llm: BaseChatModel,
    tools: Sequence[BaseTool],
    checkpointer: BaseCheckpointSaver | None,
    system_prompt: str = SYSTEM_PROMPT,
) -> CompiledStateGraph:
    """Compile the assistant graph: ``agent -> tools -> agent`` until the model stops calling tools.

    Malformed tool arguments come back to the model as an error message so it can
    correct them. Connection errors that never reached the backend are retried once.
    Any other tool exception propagates and ends the turn with an error event, so a
    write is never retried when it might already have happened.

    Args:
        llm: Chat model supporting tool calling.
        tools: Tools the model may call.
        checkpointer: Persists conversation state per thread id; None disables persistence.
        system_prompt: Instructions for this profile (meeting or workspace).

    Returns:
        The compiled graph.
    """
    model = llm.bind_tools(list(tools))

    async def agent(state: AgentState, config: RunnableConfig) -> dict[str, list]:
        turn = config["configurable"].get("turn")
        project_scope = (
            "\nPHẠM VI: Hội thoại này chỉ tra cứu trong dự án đã chọn. Khi không tìm thấy, "
            "nêu rõ đã tìm trong dự án này. Muốn đổi phạm vi, người dùng cần mở hội thoại mới."
            if turn and turn.project_id
            else ""
        )
        room_context = ""
        set_context = ""
        if turn and turn.scope == "meeting_set":
            set_context = (
                "\nTẬP CUỘC HỌP: Người dùng đã chọn sẵn tập bản ghi. "
                "Khi họ nói 'hai cuộc họp' hay 'các cuộc họp đã chọn', "
                "hãy gọi search_meetings hoặc search_transcripts trong tập đó và đừng hỏi lại tên."
                " Với kết luận, hạn chót hoặc so sánh, hãy dùng [S#] từ search_transcripts."
            )
            if isinstance(state["messages"][-1], HumanMessage):
                catalog = await search_meetings.ainvoke({"query": ""}, config)
                evidence = await search_transcripts.ainvoke({"query": turn.user_message, "k": 6}, config)
                set_context += f"\nCÁC BẢN GHI TRONG TẬP:\n{catalog}\nĐOẠN TRÍCH PHÙ HỢP:\n{evidence}"
        if turn and turn.scope == "live_meeting" and isinstance(state["messages"][-1], HumanMessage):
            try:
                recipe = turn.recipe or ""
                if "find_mentions" in recipe:
                    lines = await turn.backend.mentions(turn.meeting_id, None)
                elif "missed_since" in recipe:
                    room = await turn.backend.room_state(turn.meeting_id)
                    since = room.get("missed_since")
                    params = {"since": since} if since is not None else {"last_minutes": 5}
                    lines = await turn.backend.live_window(turn.meeting_id, params)
                else:
                    lines = await turn.backend.live_window(
                        turn.meeting_id, {} if recipe else {"last_minutes": 10}
                    )
            except BackendToolError:
                lines = []
            if lines:
                room_context = "\nPHIÊN ÂM TRONG PHÒNG HIỆN TẠI:\n" + wrap_transcript(
                    turn.base_revision, cited_segment_lines(turn, lines)
                )
        system = SystemMessage(
            system_prompt
            + project_scope
            + room_context
            + set_context
            + (f"\nMẪU TRẢ LỜI: {turn.recipe}" if turn and getattr(turn, "recipe", None) else "")
            + format_current_date(turn.now if turn else None)
            + format_current_user(turn.user_name if turn else None)
            + format_ui_context(state.get("ui_context"))
        )
        reply = await model.ainvoke([system, *prepare_history(state["messages"])], config)
        return {"messages": [reply]}

    builder = StateGraph(AgentState)
    builder.add_node("agent", agent)
    builder.add_node(
        "tools",
        ToolNode(list(tools), handle_tool_errors=RECOVERABLE_TOOL_ERRORS),
        retry_policy=TOOL_RETRY,
    )
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=checkpointer)
