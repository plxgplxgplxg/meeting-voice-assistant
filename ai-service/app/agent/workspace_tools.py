"""Read-only tools that look across all of the user's meetings.

Every result is registered as a labelled entity of the turn: ``[M1]`` meetings, ``[T1]`` action items and
``[S51]`` transcript passages. The model cites the labels it uses in the answer, and the stream adapter turns
exactly those into cards and citations, so nothing the model did not mention is shown.
"""

from datetime import date, datetime
from typing import Any, Literal

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool, tool

from app.agent.backend_client import BackendToolError
from app.agent.state import TurnContext
from app.agent.tools import (
    SOURCES_PER_TURN,
    mmss,
    tool_error,
    turn_context,
    wrap_transcript,
)

Period = Literal[
    "today", "yesterday", "this_week", "last_week", "this_month", "last_month", "last_7_days", "last_30_days"
]
Category = Literal[
    "internal_ops",
    "project_tech",
    "sales_customer",
    "hr_recruiting",
    "training_education",
    "finance",
    "entertainment_personal",
    "other",
]
MAX_CARDS_PER_KIND = 50


def format_date(value: str | None) -> str:
    """Show an ISO date or datetime as ``dd/mm/yyyy``, or a marker when it is missing."""
    if not value:
        return "chưa đặt"
    day = date.fromisoformat(value[:10])
    return f"{day:%d/%m/%Y}"


def _range_line(data: dict[str, Any], ctx: TurnContext) -> str:
    today = (ctx.now or datetime.now()).strftime("%d/%m/%Y")
    if data.get("period_start"):
        return (
            f"Khoảng ngày áp dụng: {format_date(data['period_start'])} đến {format_date(data['period_end'])} "
            f"(hôm nay {today})."
        )
    return f"Không giới hạn khoảng ngày (hôm nay {today})."


def _next_label(ctx: TurnContext, prefix: str) -> str | None:
    used = sum(1 for key in ctx.cards if key.startswith(prefix))
    if used >= MAX_CARDS_PER_KIND:
        return None
    return f"{prefix}{ctx.label_base + used + 1}"


def register_meeting_card(ctx: TurnContext, meeting: dict[str, Any]) -> str | None:
    """Register a meeting as a citable card.

    Args:
        ctx: Per-turn registry.
        meeting: One entry of the backend's meeting search result.

    Returns:
        The label to cite (``M3``), or None when the per-turn limit is reached.
    """
    label = _next_label(ctx, "M")
    if label is None:
        return None
    ctx.cards[label] = {
        "type": "meeting",
        "label": label,
        "meeting_id": meeting["meeting_id"],
        "title": meeting["title"],
        "meeting_date": meeting["meeting_date"],
        "category": meeting.get("category"),
        "category_label": meeting.get("category_label"),
        "summary_snippet": meeting.get("summary_snippet", ""),
        "project_names": meeting.get("project_names", []),
        "processing": bool(meeting.get("processing")),
        "is_deleted": bool(meeting.get("is_deleted")),
        "deleted_at": meeting.get("deleted_at"),
    }
    return label


def register_task_card(ctx: TurnContext, item: dict[str, Any]) -> str | None:
    """Register an action item as a citable card.

    Args:
        ctx: Per-turn registry.
        item: One entry of the backend's action item result.

    Returns:
        The label to cite (``T2``), or None when the per-turn limit is reached.
    """
    label = _next_label(ctx, "T")
    if label is None:
        return None
    ctx.cards[label] = {
        "type": "task",
        "label": label,
        "task_id": item["id"],
        "meeting_id": item["meeting_id"],
        "meeting_title": item["meeting_title"],
        "meeting_date": item["meeting_date"],
        "description": item["description"],
        "assignee": item["assignee"],
        "status": item["status"],
        "due_date": item.get("due_date"),
        "overdue": bool(item.get("overdue")),
    }
    return label


def _project_filter(ctx: TurnContext) -> dict[str, Any]:
    return {"project_id": ctx.project_id} if ctx.project_id else {}


def _filters(
    period: str | None, category: str | None, speaker: str | None, ctx: TurnContext
) -> dict[str, Any]:
    body: dict[str, Any] = {**_project_filter(ctx)}
    if period:
        body["period"] = period
    if category:
        body["category"] = category
    if speaker:
        body["speaker"] = speaker
    return body


@tool
async def search_meetings(
    config: RunnableConfig,
    query: str = "",
    period: Period | None = None,
    category: Category | None = None,
    speaker: str | None = None,
    limit: int = 8,
) -> str:
    """Find the user's recordings (meetings) by topic, category, speaker and/or time, newest first when no query.

    This reads summaries only, which is the cheapest way to answer "which recordings are about X",
    "what was the latest meeting", "what did we do last week". Each result has a label like [M1]: cite it
    in the answer only for recordings the answer is actually about. Recordings that are still processing
    have no summary yet.

    Args:
        query: Short topic keywords in the user's language; leave empty to list by recency.
        period: Calendar period of the recording date. Use it for "hôm nay", "tuần trước", "tháng này"...
        category: internal_ops (nội bộ, vận hành), project_tech (dự án, kỹ thuật), sales_customer (khách hàng,
            báo giá), hr_recruiting (tuyển dụng, phỏng vấn), training_education (đào tạo), finance (tài chính),
            entertainment_personal (giải trí, team building, cá nhân), other.
        speaker: Part of a speaker's name.
        limit: Maximum recordings to return (1-20).
    """
    ctx = turn_context(config)
    body = {**_filters(period, category, speaker, ctx), "query": query, "limit": max(1, min(limit, 20))}
    try:
        data = await ctx.backend.workspace_search_meetings(body)
    except BackendToolError as exc:
        return tool_error(exc)
    header = _range_line(data, ctx)
    meetings = data["meetings"]
    if not meetings:
        return f"{header}\nKhông tìm thấy bản ghi nào phù hợp."
    lines = [f"{header} Tìm thấy {data['total_matched']} bản ghi, hiển thị {len(meetings)}."]
    for meeting in meetings:
        label = register_meeting_card(ctx, meeting)
        tag = f"[{label}] " if label else ""
        extra = []
        if meeting["project_names"]:
            extra.append("dự án: " + ", ".join(meeting["project_names"]))
        if meeting["speakers"]:
            extra.append("người nói: " + ", ".join(meeting["speakers"]))
        if meeting["topics"]:
            extra.append("chủ đề: " + ", ".join(meeting["topics"]))
        lines.append(
            f'{tag}"{meeting["title"]}" | {format_date(meeting["meeting_date"])} | {meeting["category_label"]} | '
            f"{round(meeting['duration_seconds'] / 60)} phút | id={meeting['meeting_id']}"
        )
        if meeting["processing"]:
            lines.append("   (đang xử lý, chưa có tóm tắt)")
        else:
            if extra:
                lines.append("   " + "; ".join(extra))
            if meeting["summary_snippet"]:
                lines.append(f"   Tóm tắt: {meeting['summary_snippet']}")
    return wrap_transcript(None, lines)


@tool
async def search_transcripts(
    query: str,
    config: RunnableConfig,
    period: Period | None = None,
    category: Category | None = None,
    speaker: str | None = None,
    meeting_ids: list[str] | None = None,
    k: int = 6,
) -> str:
    """Search the transcripts of several recordings for specific passages, after choosing the best recordings.

    Use it when summaries are not enough: exact figures, who said what, when something was said. Results carry
    labels such as [S51]; cite them exactly. Pass meeting_ids (from search_meetings) to look inside particular
    recordings; otherwise the most relevant recordings are chosen from their summaries first.

    Args:
        query: Short, specific keywords (names, figures, terms).
        period: Calendar period of the recording date.
        category: Same categories as search_meetings.
        speaker: Part of a speaker's name; keeps only that person's words.
        meeting_ids: Recording ids to search in (at most 10).
        k: Number of passages (1-10).
    """
    ctx = turn_context(config)
    body: dict[str, Any] = {**_filters(period, category, speaker, ctx), "query": query, "k": max(1, min(k, 10))}
    if meeting_ids:
        body["meeting_ids"] = meeting_ids[:10]
    try:
        data = await ctx.backend.workspace_search_transcripts(body)
    except BackendToolError as exc:
        return tool_error(exc)
    header = _range_line(data, ctx)
    hits = data["hits"]
    if not hits:
        return f"{header}\nKhông tìm thấy đoạn nào phù hợp trong {len(data['searched_meeting_ids'])} bản ghi đã xét."
    lines = [f"{header} Đã xét {len(data['searched_meeting_ids'])} bản ghi."]
    for hit in hits:
        if len(ctx.sources) >= SOURCES_PER_TURN:
            break
        offset = 1_000_000_000 if ctx.scope == "live_meeting" else ctx.label_base
        label = f"S{offset + len(ctx.sources) + 1}"
        ctx.sources[label] = {
            "label": label,
            "segment_id": hit.get("segment_id") or hit["chunk_id"],
            "speaker_label": hit["speaker_label"],
            "start_time": hit["start_time"],
            "end_time": hit["end_time"],
            "quote": hit["text"][:120],
            "meeting_id": hit["meeting_id"],
            "meeting_title": hit["meeting_title"],
        }
        lines.append(
            f'[{label}] bản ghi "{hit["meeting_title"]}" ({format_date(hit["meeting_date"])}), id={hit["meeting_id"]} | '
            f"{hit['speaker_label']} ({mmss(hit['start_time'])}-{mmss(hit['end_time'])}): {hit['text']}"
        )
    return wrap_transcript(None, lines)


@tool
async def list_action_items(
    config: RunnableConfig,
    period: Period | None = None,
    assignee: str | None = None,
    status: Literal["pending", "completed", "any"] = "any",
    overdue: bool = False,
    category: Category | None = None,
    created_by_me: bool = False,
) -> str:
    """List action items (việc cần làm) across all recordings, with the recording each belongs to.

    "Việc của tuần trước" means items from recordings made in that period. When an assignee is named, their
    items that fall due in the period are included too. overdue=true means pending items past their due date.
    Each item has a label like [T1]: cite it only for items you actually mention.

    Args:
        period: Calendar period; leave empty for all time.
        assignee: Part of the assignee's name.
        status: pending (cần làm), completed (đã xong) or any.
        overdue: Only pending items whose due date has passed.
        category: Only recordings of this category.
        created_by_me: Only tasks the caller created.
    """
    ctx = turn_context(config)
    body = {**_filters(period, category, None, ctx), "status": status, "overdue": overdue}
    if created_by_me:
        body["created_by_me"] = True
    if assignee:
        body["assignee"] = assignee
    try:
        data = await ctx.backend.workspace_action_items(body)
    except BackendToolError as exc:
        return tool_error(exc)
    header = _range_line(data, ctx)
    items = data["items"]
    if not items:
        return f"{header}\nKhông có việc nào phù hợp."
    lines = [f"{header} Có {data['total']} việc, hiển thị {len(items)}."]
    for item in items:
        label = register_task_card(ctx, item)
        tag = f"[{label}] " if label else ""
        flag = " QUÁ HẠN" if item["overdue"] else ""
        lines.append(
            f"{tag}[{item['status']}] {item['description']} (id={item['id']}; phụ trách: {item['assignee']}; "
            f"hạn: {format_date(item['due_date'])}{flag}) - bản ghi \"{item['meeting_title']}\" "
            f"({format_date(item['meeting_date'])})"
        )
    return wrap_transcript(None, lines)


@tool
async def aggregate_meetings(
    config: RunnableConfig,
    period: Period | None = None,
    category: Category | None = None,
) -> str:
    """Count the user's finished recordings and add up their duration, in total and per category.

    Recordings in the trash or still processing are not counted. Use it for "bao nhiêu cuộc họp", "tổng bao nhiêu giờ".

    Args:
        period: Calendar period; leave empty for all time.
        category: Only this category.
    """
    ctx = turn_context(config)
    try:
        data = await ctx.backend.workspace_stats(_filters(period, category, None, ctx))
    except BackendToolError as exc:
        return tool_error(exc)
    lines = [
        _range_line(data, ctx),
        f"Tổng: {data['meetings']} bản ghi, {data['total_hours']} giờ.",
    ]
    lines.extend(f"- {row['label']}: {row['meetings']} bản ghi, {row['hours']} giờ" for row in data["by_category"])
    return "\n".join(lines)


@tool
async def get_meeting_summary(meeting_id: str, config: RunnableConfig) -> str:
    """Read the summary, key points and action items of one recording by its id (from search_meetings).

    Args:
        meeting_id: Recording id.
    """
    ctx = turn_context(config)
    try:
        data = await ctx.backend.workspace_summary(meeting_id)
    except BackendToolError as exc:
        return tool_error(exc)
    items = "\n".join(
        f"[{i['status']}] {i['description']} (phụ trách: {i['assignee']}; hạn: {format_date(i.get('due_date'))})"
        for i in data["action_items"]
    )
    points = "\n".join(f"- {p}" for p in data["key_points"])
    return wrap_transcript(
        None,
        [
            f"Bản ghi \"{data['title']}\" ({format_date(data['meeting_date'])}), id={data['meeting_id']}",
            f"Trạng thái tóm tắt: {data['summary_status']}",
            f"Tóm tắt: {data['executive_summary'] or '(chưa có)'}",
            f"Ý chính:\n{points}",
            f"Action items:\n{items}",
        ],
    )


@tool
async def search_deleted_recordings(
    config: RunnableConfig, query: str = "", period: Period | None = None, limit: int = 8
) -> str:
    """Find recoverable recordings in the user's trash, only when they ask about deleted recordings.

    Results are ordered by deletion date, and a period filters the deletion date. Each [M#] is
    a card linking to the trash, where the user can restore a recording. Permanently deleted
    recordings cannot be retrieved. Do not use this for ordinary questions about recordings.

    Args:
        query: Optional topic or title keywords, excluding words such as deleted or trash.
        period: Optional calendar period of deletion.
        limit: Maximum number of recordings, between 1 and 20.
    """
    ctx = turn_context(config)
    if ctx.scope != "workspace" or ctx.project_id is not None:
        return "Hãy mở cuộc trò chuyện trên toàn bộ bản ghi để tra cứu thùng rác."
    body: dict[str, Any] = {"query": query, "limit": max(1, min(limit, 20))}
    if period:
        body["period"] = period
    try:
        data = await ctx.backend.workspace_search_trash(body)
    except BackendToolError as exc:
        return tool_error(exc)
    lines = [_range_line(data, ctx)]
    if not data["meetings"]:
        return "\n".join([*lines, "Không tìm thấy bản ghi phù hợp trong thùng rác."])
    lines.append(f"Có {data['total_matched']} bản ghi trong thùng rác; chỉ gồm bản ghi còn khôi phục được.")
    for meeting in data["meetings"]:
        card = {**meeting, "is_deleted": True}
        label = register_meeting_card(ctx, card)
        lines.append(
            f"[{label}] {meeting['title']} | đã xóa {format_date(meeting['deleted_at'])} | "
            f"xóa vĩnh viễn sau {format_date(meeting['purge_at'])} | "
            f"{meeting['category_label']} | {meeting['summary_snippet'] or 'Chưa có tóm tắt.'}"
        )
    return wrap_transcript(None, lines)


WORKSPACE_TOOLS: list[BaseTool] = [
    search_meetings,
    search_transcripts,
    list_action_items,
    aggregate_meetings,
    get_meeting_summary,
    search_deleted_recordings,
]
