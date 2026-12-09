"""Turn-level context for the model: what the user is looking at, and a bounded history."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage

from app.agent.prompts import TRANSCRIPT_NOTICE

MAX_HISTORY_MESSAGES = 24
OLD_TOOL_OUTPUT_CHARS = 400
TRUNCATION_MARK = " [...đã rút gọn]"


def _mmss(seconds: float) -> str:
    whole = int(seconds)
    return f"{whole // 60:02d}:{whole % 60:02d}"


def _segment_line(segment: dict[str, Any]) -> str:
    return (
        f"id={segment['segment_id']} {segment['speaker_label']} "
        f"({_mmss(segment['start_time'])}-{_mmss(segment['end_time'])}): {segment['text']}"
    )


LOCAL_TIMEZONE = ZoneInfo("Asia/Ho_Chi_Minh")
WEEKDAYS = ("thứ Hai", "thứ Ba", "thứ Tư", "thứ Năm", "thứ Sáu", "thứ Bảy", "Chủ nhật")


def format_current_date(now: datetime | None = None) -> str:
    """Describe today's date so relative and year-less dates resolve to the right year.

    Args:
        now: Instant to describe; defaults to the current time.

    Returns:
        A Vietnamese block appended to the system prompt, such as ``NGÀY HIỆN TẠI: thứ Sáu, 2026-12-04``.
    """
    moment = (now or datetime.now(LOCAL_TIMEZONE)).astimezone(LOCAL_TIMEZONE)
    return f"\n\nNGÀY HIỆN TẠI: {WEEKDAYS[moment.weekday()]}, {moment:%Y-%m-%d} (múi giờ Việt Nam)."


def format_current_user(name: str | None) -> str:
    """Name the user so "my tasks" can be matched to an assignee.

    Args:
        name: Display name of the user, if known.

    Returns:
        A Vietnamese block appended to the system prompt, or an empty string.
    """
    if not name or not name.strip():
        return ""
    return f"\n\nNGƯỜI DÙNG HIỆN TẠI: {name.strip()[:100]} (\"của mình\", \"của tôi\" nghĩa là việc có người phụ trách tên này)."


def format_ui_context(ui_context: dict[str, Any] | None) -> str:
    """Describe the user's screen state as a block appended to the system prompt.

    Args:
        ui_context: Resolved context from the backend (``playing_segment``, ``selected_segments``,
            ``playing_time``, ``visible_range``, ``active_tab``), or None.

    Returns:
        An empty string when there is no context; otherwise a Vietnamese block whose transcript
        lines sit inside ``<transcript>`` tags so they stay untrusted data.
    """
    if not ui_context:
        return ""
    header = [
        "",
        "NGỮ CẢNH GIAO DIỆN CỦA LƯỢT NÀY (chỉ đúng tại thời điểm người dùng gửi tin nhắn này):",
        "- \"đoạn này\", \"chỗ đang dừng\", \"đang nghe\" nghĩa là đoạn đang phát; "
        "\"mấy đoạn đang chọn\" nghĩa là các đoạn được chọn.",
    ]
    if ui_context.get("active_tab"):
        header.append(f"- Tab đang mở: {ui_context['active_tab']}")
    if ui_context.get("playing_time") is not None:
        header.append(f"- Vị trí phát: {_mmss(float(ui_context['playing_time']))}")
    if ui_context.get("visible_range"):
        start, end = ui_context["visible_range"]
        header.append(f"- Khoảng đang hiển thị: {_mmss(float(start))}-{_mmss(float(end))}")
    lines: list[str] = []
    playing = ui_context.get("playing_segment")
    if playing:
        lines.append(f"ĐANG PHÁT: {_segment_line(playing)}")
    for segment in ui_context.get("selected_segments") or []:
        lines.append(f"ĐANG CHỌN: {_segment_line(segment)}")
    if not playing and not ui_context.get("selected_segments"):
        header.append("- Không có đoạn nào đang phát hoặc đang chọn.")
    if lines:
        header.extend([TRANSCRIPT_NOTICE, "<transcript>", *lines, "</transcript>"])
    return "\n".join(header)


def _shorten(message: BaseMessage, limit: int) -> BaseMessage:
    if not isinstance(message, ToolMessage) or not isinstance(message.content, str):
        return message
    if len(message.content) <= limit:
        return message
    return message.model_copy(update={"content": message.content[:limit] + TRUNCATION_MARK})


def prepare_history(
    messages: Sequence[BaseMessage],
    max_messages: int = MAX_HISTORY_MESSAGES,
    old_tool_chars: int = OLD_TOOL_OUTPUT_CHARS,
) -> list[BaseMessage]:
    """Bound what the model sees so long conversations keep a stable cost (FR-AGENT-11).

    The current turn (from the last human message on) is always kept whole. Tool outputs of earlier
    turns are shortened, and the oldest turns are dropped until the window fits. The window always
    starts at a human message, so a tool call is never separated from its result.

    Args:
        messages: The full conversation from the checkpoint.
        max_messages: Upper bound on messages kept; the current turn may exceed it.
        old_tool_chars: Maximum length of tool outputs from earlier turns.

    Returns:
        The messages to send to the model.
    """
    items = list(messages)
    turn_start = next(
        (i for i in range(len(items) - 1, -1, -1) if isinstance(items[i], HumanMessage)), 0
    )
    history = [_shorten(m, old_tool_chars) for m in items[:turn_start]]
    current = items[turn_start:]
    budget = max(0, max_messages - len(current))
    if len(history) > budget:
        history = history[len(history) - budget :]
        first_human = next((i for i, m in enumerate(history) if isinstance(m, HumanMessage)), len(history))
        history = history[first_human:]
    return [*history, *current]
