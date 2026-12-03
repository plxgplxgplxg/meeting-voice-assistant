import re
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class FakeAgentChatModel(BaseChatModel):
    """Deterministic mock chat model with a limited, source-backed deadline query.

    Only used with ``ENVIRONMENT=development`` and ``AUDIO_PIPELINE_ENGINE=mock``.
    """

    @property
    def _llm_type(self) -> str:
        return "fake-agent"

    def bind_tools(self, tools: Any, **kwargs: Any) -> "FakeAgentChatModel":
        """Accept tools and ignore them, so the graph can be built unchanged."""
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        last = messages[-1] if messages else None
        if isinstance(last, HumanMessage) and "hạn chót" in str(last.content).lower():
            message = AIMessage(content="", tool_calls=[{
                "name": "search_transcript",
                "args": {"query": str(last.content)},
                "id": "mock-deadline-search",
                "type": "tool_call",
            }])
            return ChatResult(generations=[ChatGeneration(message=message)])
        if isinstance(last, ToolMessage) and last.name == "search_transcript":
            for line in str(last.content).splitlines():
                label = re.search(r"\[(S\d+)\]", line)
                deadline = re.search(r"Hạn chót là ([^,.]+)", line, re.IGNORECASE)
                if label and deadline:
                    text = f"Hạn chót là {deadline.group(1)}. [{label.group(1)}]"
                    return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])
            text = "Tôi không tìm thấy thông tin này trong bản phiên âm."
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])
        text = "Dữ liệu mẫu: trợ lý đang chạy ở chế độ mock nên không gọi công cụ nào."
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])
