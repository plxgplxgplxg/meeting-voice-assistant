import re
import unicodedata
from typing import Any, Literal

import httpx
import structlog
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool, tool

from app.agent.backend_client import BackendToolError
from app.agent.prompts import TRANSCRIPT_NOTICE
from app.agent.proofread import plan_proofread
from app.agent.schemas import (
    MAX_BATCH_OPERATIONS,
    MAX_PROPOSAL_OPERATIONS,
    MAX_REDACTION_TARGETS,
    ActionItemOperation,
    Redact,
    RenameSpeaker,
    TranscriptOperation,
)
from app.agent.speakers import order_speaker_renames
from app.agent.state import TurnContext

MAX_TOOL_OUTPUT_CHARS = 12_000
SOURCES_PER_TURN = 50
BATCH_THRESHOLD = 100
SEGMENT_PAGE = 200
MAX_PROOFREAD_SEGMENTS = 5_000
logger = structlog.get_logger(__name__)
PROOFREAD_SAMPLES = 5
EXPORT_KINDS: dict[str, str] = {
    "docx": "minutes_docx",
    "txt": "minutes_txt",
    "srt": "srt",
    "vtt": "vtt",
    "json": "json_export",
}
EXPORT_TEMPLATES: dict[str, str] = {
    "docx": "minutes_docx",
    "xlsx": "action_items_xlsx",
    "md": "notes_markdown",
    "json": "data_json",
}
PLAN_FEATURE_CODE = "PLAN_FEATURE_REQUIRED"


def turn_context(config: RunnableConfig) -> TurnContext:
    """Return the per-turn context carried in the run configuration."""
    return config["configurable"]["turn"]


def _normalized_request(message: str) -> str:
    """Normalize common Vietnamese typing variants for conservative scope checks."""
    text = unicodedata.normalize("NFD", message.casefold().replace("đ", "d"))
    return "".join(char for char in text if not unicodedata.combining(char))


def _has_selected_context(ctx: TurnContext) -> bool:
    screen = ctx.ui_context or {}
    return bool(screen.get("playing_segment") or screen.get("selected_segments"))


def _ambiguous_segment_reference(ctx: TurnContext) -> bool:
    message = _normalized_request(ctx.user_message)
    return bool(message and not ctx.has_prior_context and not _has_selected_context(ctx)
                and re.search(r"\b(?:doan|phan|cau)\s+(?:nay|do|kia)\b", message))


def mmss(seconds: float) -> str:
    """Format seconds as MM:SS."""
    whole = int(seconds)
    return f"{whole // 60:02d}:{whole % 60:02d}"


def wrap_transcript(revision: int | None, lines: list[str]) -> str:
    """Wrap meeting text in ``<transcript>`` tags so the model treats it as untrusted data.

    Args:
        revision: Transcript revision the text reflects, when known.
        lines: Already formatted lines of meeting content.

    Returns:
        Text with a notice and the lines inside ``<transcript>`` tags, truncated to a safe length.
    """
    attr = f' revision="{revision}"' if revision is not None else ""
    body = "\n".join(lines)
    if len(body) > MAX_TOOL_OUTPUT_CHARS:
        body = body[:MAX_TOOL_OUTPUT_CHARS] + "\n[...truncated]"
    return f"{TRANSCRIPT_NOTICE}\n<transcript{attr}>\n{body}\n</transcript>"


def segment_line(segment: dict[str, Any]) -> str:
    """One segment as a line with its id, so edits can target exact ids."""
    hidden = " [có phần đã ẩn, không sửa được]" if segment.get("redacted") else ""
    return (
        f"id={segment['segment_id']} {segment['speaker_label']} "
        f"({mmss(segment['start_time'])}-{mmss(segment['end_time'])}): {segment['text']}{hidden}"
    )


def cite_segment(ctx: TurnContext, segment: dict[str, Any]) -> str:
    """Attach a source label to a transcript segment when a slot is available.

    Args:
        ctx: Per-turn citation registry.
        segment: Visible transcript segment returned by the backend.

    Returns:
        The segment line, with a citation label when registered.
    """
    line = segment_line(segment)
    if len(ctx.sources) >= SOURCES_PER_TURN:
        return line
    order = segment.get("segment_order")
    label = f"S{order}" if ctx.scope == "live_meeting" and order is not None else f"S{ctx.label_base + len(ctx.sources) + 1}"
    ctx.sources[label] = {
        "label": label,
        "segment_id": segment["segment_id"],
        **({"segment_order": order} if order is not None else {}),
        "speaker_label": segment["speaker_label"],
        "start_time": segment["start_time"],
        "end_time": segment["end_time"],
        "quote": segment["text"][:120],
    }
    return f"[{label}] {line}"


def cited_segment_lines(ctx: TurnContext, segments: list[dict[str, Any]]) -> list[str]:
    """Label only segment lines actually included in the model's tool response.

    Args:
        ctx: Per-turn citation registry.
        segments: Visible transcript segments.

    Returns:
        Lines fitting the tool output limit, with a truncation marker when needed.
    """
    lines: list[str] = []
    length = 0
    for segment in segments:
        line = segment_line(segment)
        prefix = f"[S{ctx.label_base + len(ctx.sources) + 1}] " if len(ctx.sources) < SOURCES_PER_TURN else ""
        if length + len(line) + len(prefix) + 1 > MAX_TOOL_OUTPUT_CHARS - 20:
            lines.append("[...truncated]")
            break
        labelled = cite_segment(ctx, segment)
        lines.append(labelled)
        length += len(labelled) + 1
    return lines


def tool_error(exc: BackendToolError) -> str:
    """Render a backend refusal for the model."""
    return f"Error [{exc.code}] (HTTP {exc.status}): {exc.message}"


@tool
async def get_meeting_overview(config: RunnableConfig) -> str:
    """Get the meeting title, state, transcript revision, per-speaker talk time and sample lines.

    The sample lines show what each speaker talks about, so roles such as "the presenter" or
    "the person assigning tasks" can be matched to speaker labels.
    """
    ctx = turn_context(config)
    try:
        data = await ctx.backend.overview(ctx.meeting_id)
    except BackendToolError as exc:
        return tool_error(exc)
    speakers = ", ".join(
        f"{s['speaker_label']} ({s['segments']} đoạn, {round(s['talk_time_seconds'])}s)"
        for s in data["speakers"]
    )
    header = (
        f"Tiêu đề: {data['title']}\nTrạng thái: {data['status']}\n"
        f"Thời lượng: {round(data['duration_seconds'])}s, {data['segments_count']} đoạn\n"
        f"Revision transcript: {data['transcript_revision']}\n"
        f"Tóm tắt: {data['summary_status']}, chỉ mục: {data['index_status']}\n"
        f"Người nói: {speakers}"
    )
    labels = [speaker["speaker_label"] for speaker in data["speakers"]]
    if labels and all(re.fullmatch(r"SPEAKER_\d+", label) for label in labels):
        ordered = sorted(labels, key=lambda label: int(label.split("_")[1]))
        numbered = "; ".join(f"người nói {i} = {label}" for i, label in enumerate(ordered, 1))
        header += f"\nThứ tự theo mã, không theo thời lượng: {numbered}"
    samples = [
        f"{speaker['speaker_label']} ({mmss(sample['start_time'])}): {sample['text']}"
        for speaker in data["speakers"]
        for sample in speaker.get("samples", [])
    ]
    if not samples:
        return header
    return f"{header}\nMột số lời của từng người nói:\n{wrap_transcript(None, samples)}"


@tool
async def search_transcript(query: str, config: RunnableConfig, k: int = 8) -> str:
    """Search the meeting transcript for passages relevant to a question.

    Results carry labels such as [S1] or [S51]. Cite them with exactly the same labels in the answer.
    Labels from earlier turns are no longer valid: search again to cite.

    Args:
        query: What to look for, in natural language.
        k: Number of passages to return (1-10).
    """
    ctx = turn_context(config)
    try:
        hits = await ctx.backend.search(ctx.meeting_id, query, max(1, min(k, 10)))
    except BackendToolError as exc:
        return tool_error(exc)
    if not hits:
        return "Không tìm thấy đoạn nào phù hợp."
    lines = []
    length = 0
    for hit in hits:
        if len(ctx.sources) >= SOURCES_PER_TURN:
            break
        order = hit.get("segment_order")
        if ctx.scope == "live_meeting" and order is not None:
            label = f"S{order}"
        else:
            label = f"S{ctx.label_base + len(ctx.sources) + 1}"
        line = f"[{label}] {hit['speaker_label']} ({mmss(hit['start_time'])}-{mmss(hit['end_time'])}): {hit['text']}"
        if length + len(line) + 1 > MAX_TOOL_OUTPUT_CHARS - 20:
            lines.append("[...truncated]")
            break
        first_segment = hit["segment_ids"][0] if hit["segment_ids"] else hit["chunk_id"]
        ctx.sources[label] = {
            "label": label,
            "segment_id": first_segment,
            **({"segment_order": order} if order is not None else {}),
            "speaker_label": hit["speaker_label"],
            "start_time": hit["start_time"],
            "end_time": hit["end_time"],
            "quote": hit["text"][:120],
        }
        lines.append(line)
        length += len(line) + 1
    return wrap_transcript(None, lines)


@tool
async def read_segments(
    config: RunnableConfig,
    from_time: float | None = None,
    to_time: float | None = None,
    speaker: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> str:
    """Read transcript segments, optionally limited to a time window (seconds) or one speaker.

    Each line includes the segment id needed for edit proposals and, where available, a source
    label for answers. Parts hidden by the user appear as [đã ẩn].

    Args:
        from_time: Start of the window in seconds.
        to_time: End of the window in seconds.
        speaker: Exact speaker label to filter by.
        limit: Maximum segments (1-200).
        offset: Number of matching segments to skip, to page through a long transcript.
    """
    ctx = turn_context(config)
    try:
        segments = await ctx.backend.read_segments(
            ctx.meeting_id, from_time, to_time, speaker, max(1, min(limit, 200)), max(0, offset)
        )
    except BackendToolError as exc:
        return tool_error(exc)
    if not segments:
        return "Không có đoạn nào trong phạm vi này."
    return wrap_transcript(ctx.base_revision, cited_segment_lines(ctx, segments))


@tool
async def find_text(pattern: str, config: RunnableConfig, case_sensitive: bool = False) -> str:
    """Find segments that contain an exact piece of text and return their ids.

    Use this before proposing a replace or delete so the ids are real.

    Args:
        pattern: Literal text to look for.
        case_sensitive: Whether letter case must match.
    """
    ctx = turn_context(config)
    try:
        matches = await ctx.backend.find_text(ctx.meeting_id, pattern, case_sensitive)
    except BackendToolError as exc:
        return tool_error(exc)
    if not matches:
        return (
            f"Không đoạn nào chứa '{pattern}'. find_text khớp đúng từng ký tự: nếu người dùng gõ không dấu, "
            "thử dạng có dấu hoặc dùng search_transcript để xem bản ghi viết thế nào."
        )
    return wrap_transcript(ctx.base_revision, cited_segment_lines(ctx, matches))


def _due_label(due: str | None) -> str:
    """Show an ISO due date as ``dd/mm/yyyy`` (how Vietnamese users read dates), or a marker when none is set."""
    if not due:
        return "chưa đặt"
    year, month, day = due[:10].split("-")
    return f"{day}/{month}/{year}"


@tool
async def get_summary(config: RunnableConfig) -> str:
    """Get the generated summary, key points and action items (with their ids)."""
    ctx = turn_context(config)
    try:
        data = await ctx.backend.get_summary(ctx.meeting_id)
    except BackendToolError as exc:
        return tool_error(exc)
    items = "\n".join(
        f"id={i['id']} [{i['status']}] {i['description']} (phụ trách: {i['assignee']}; hạn: {_due_label(i.get('due_date'))})"
        for i in data["action_items"]
    )
    points = "\n".join(f"- {p}" for p in data["key_points"])
    return wrap_transcript(
        None,
        [
            f"Trạng thái tóm tắt: {data['summary_status']}",
            f"Tóm tắt: {data['executive_summary'] or '(chưa có)'}",
            f"Ý chính:\n{points}",
            f"Action items:\n{items}",
        ],
    )


async def _propose(config: RunnableConfig, body: dict[str, Any], explanation: str) -> str:
    ctx = turn_context(config)
    earlier = None
    if body["kind"] == "transcript_ops":
        earlier = next((p for p in ctx.proposals if p["kind"] == "transcript_ops"), None)
    request = {**body, "base_revision": ctx.base_revision}
    if earlier is not None:
        request["merge_into"] = earlier["action_id"]
    try:
        action = await ctx.backend.propose(ctx.meeting_id, request)
    except BackendToolError as exc:
        return tool_error(exc)
    if earlier is not None and action["id"] == earlier["action_id"]:
        earlier["explanation"] = f"{earlier['explanation']} {explanation}".strip()
        return (
            f"Đã bổ sung thay đổi vào đề xuất {action['id']} ({action['kind']}) đã tạo trong lượt này; "
            "người dùng chỉ cần duyệt một thẻ. Đề xuất đang CHỜ duyệt, chưa có thay đổi nào được áp dụng."
        )
    ctx.proposals.append({"action_id": action["id"], "kind": action["kind"], "explanation": explanation})
    return (
        f"Đã tạo đề xuất {action['id']} ({action['kind']}). Đề xuất đang CHỜ người dùng duyệt, "
        "chưa có thay đổi nào được áp dụng."
    )


@tool
async def propose_transcript_edits(
    operations: list[TranscriptOperation], explanation: str, config: RunnableConfig
) -> str:
    """Propose edits to the transcript. Nothing is applied until the user approves.

    Operations: update_text, replace_text, rename_speaker, reassign_speaker,
    delete_segments, split_segment, merge_segments, redact, unredact. Use real segment ids from
    find_text or read_segments. For spelling correction use propose_proofread; for hiding text
    prefer propose_redaction.

    Args:
        operations: Up to 200 operations applied together as one change.
        explanation: One sentence telling the user what this change does.
    """
    if len(operations) > MAX_PROPOSAL_OPERATIONS:
        return f"Error: at most {MAX_PROPOSAL_OPERATIONS} operations per proposal."
    ctx = turn_context(config)
    if _ambiguous_segment_reference(ctx):
        return "Error: chưa rõ đoạn nào; hãy hỏi người dùng trước khi tạo đề xuất."
    if any(isinstance(op, RenameSpeaker) and op.basis == "unclear" for op in operations):
        return (
            "Error: chưa xác định được người nói cần đổi tên; hãy hỏi người dùng đúng một câu, "
            "nêu các nhãn người nói, trước khi tạo đề xuất."
        )
    return await _propose(
        config,
        {
            "kind": "transcript_ops",
            "operations": [
                op.model_dump(mode="json", exclude_none=True, exclude={"basis"})
                for op in order_speaker_renames(operations)
            ],
        },
        explanation,
    )


@tool
async def propose_action_item_changes(
    operations: list[ActionItemOperation], explanation: str, config: RunnableConfig
) -> str:
    """Propose creating, updating or deleting action items. Nothing is applied until the user approves.

    Args:
        operations: Up to 200 action item operations.
        explanation: One sentence telling the user what this change does.
    """
    if len(operations) > MAX_PROPOSAL_OPERATIONS:
        return f"Error: at most {MAX_PROPOSAL_OPERATIONS} operations per proposal."
    return await _propose(
        config,
        {
            "kind": "action_item_ops",
            "action_item_operations": [
                op.model_dump(mode="json", exclude_none=True) for op in operations
            ],
        },
        explanation,
    )


@tool
async def request_summary_regeneration(explanation: str, config: RunnableConfig) -> str:
    """Propose regenerating the summary and action items from the current transcript.

    Args:
        explanation: One sentence telling the user why.
    """
    return await _propose(config, {"kind": "summary_regenerate"}, explanation)


@tool
async def propose_redaction(
    redactions: list[Redact], explanation: str, config: RunnableConfig
) -> str:
    """Propose hiding transcript text from the summary, search, exports, sharing and the assistant.

    The text shows as [đã ẩn]; the original stays recoverable by people with manage access, and the
    user can undo it. Nothing is applied until the user approves.

    Args:
        redactions: Up to 50 redact operations, each with segment_ids (whole segments), spans
            (character ranges of one segment) or match_text (every occurrence of a phrase).
        explanation: One sentence saying what is hidden and why, without repeating the hidden text.
    """
    if _ambiguous_segment_reference(turn_context(config)):
        return "Error: chưa rõ đoạn cần che; hãy hỏi người dùng trước khi tạo đề xuất."
    if not redactions:
        return "Error: at least one redaction is required."
    if len(redactions) > MAX_REDACTION_TARGETS:
        return f"Error: at most {MAX_REDACTION_TARGETS} redactions per proposal."
    return await _propose(
        config,
        {
            "kind": "transcript_ops",
            "operations": [op.model_dump(mode="json", exclude_none=True) for op in redactions],
        },
        explanation,
    )


async def _segments_in_scope(
    ctx: TurnContext,
    scope: str,
    from_time: float | None,
    to_time: float | None,
    speaker: str | None,
) -> tuple[list[dict[str, Any]], str | None]:
    """Resolve a proofreading scope to segments, or explain why it cannot be resolved."""
    ui = ctx.ui_context or {}
    playing = [ui["playing_segment"]] if ui.get("playing_segment") else []
    selected = list(ui.get("selected_segments") or [])
    if scope == "current":
        chosen = playing or selected
        if not chosen:
            return [], (
                "Error: không biết người dùng đang ở đoạn nào (không có đoạn đang phát hoặc đang chọn). "
                "Hãy hỏi người dùng một câu ngắn để biết đoạn hoặc khoảng thời gian cần sửa."
            )
        return chosen, None
    if scope == "selection":
        chosen = selected or playing
        if not chosen:
            return [], (
                "Error: người dùng chưa chọn đoạn nào. Hãy hỏi người dùng đoạn hoặc khoảng thời gian cần sửa."
            )
        return chosen, None
    if scope == "range" and from_time is None and to_time is None and speaker is None:
        return [], "Error: scope 'range' cần from_time, to_time hoặc speaker."
    segments: list[dict[str, Any]] = []
    try:
        while len(segments) < MAX_PROOFREAD_SEGMENTS:
            page = await ctx.backend.read_segments(
                ctx.meeting_id,
                from_time if scope == "range" else None,
                to_time if scope == "range" else None,
                speaker if scope == "range" else None,
                SEGMENT_PAGE,
                len(segments),
            )
            segments.extend(page)
            if len(page) < SEGMENT_PAGE:
                break
    except BackendToolError as exc:
        return [], tool_error(exc)
    return segments, None


@tool
async def propose_redaction_scan(instruction: str, explanation: str, config: RunnableConfig) -> str:
    """Scan the entire transcript and propose redactions matching the user's request.

    Use this for requests to find all sensitive or off-record parts throughout the transcript.
    Every block is checked; no proposal is created if any block cannot be checked. Exact phrases
    are masked only within their source segments. Changes still require the user's approval.

    Args:
        instruction: User's redaction request in plain language.
        explanation: Short explanation that does not repeat sensitive content.
    """
    ctx = turn_context(config)
    if _ambiguous_segment_reference(ctx):
        return "Error: chưa rõ đoạn cần che; hãy hỏi người dùng trước khi tạo đề xuất."
    if ctx.redaction_scanner is None:
        return "Error: tính năng rà toàn bộ bản ghi để che nội dung chưa sẵn sàng."
    segments, problem = await _segments_in_scope(ctx, "all", None, None, None)
    if problem:
        return problem
    if not segments:
        return "Không có đoạn nào để rà soát."
    if len(segments) >= MAX_PROOFREAD_SEGMENTS:
        try:
            extra = await ctx.backend.read_segments(ctx.meeting_id, None, None, None, 1, len(segments))
        except BackendToolError as exc:
            return tool_error(exc)
        if extra:
            return "Error: bản ghi vượt 5.000 đoạn; hãy chia phạm vi trước khi yêu cầu che."
    try:
        request = f"Yêu cầu người dùng: {ctx.user_message}\nPhạm vi đã hiểu: {instruction}" if ctx.user_message else instruction
        candidates = await ctx.redaction_scanner.scan(request, segments)
    except Exception as exc:
        logger.warning("redaction_scan_failed", error_type=type(exc).__name__)
        return "Error: chưa rà được toàn bộ bản ghi; không tạo đề xuất che. Hãy thử lại."
    whole = {segments[index]["segment_id"] for index, quote in candidates if quote is None}
    spans: list[dict[str, Any]] = []
    for index, quote in candidates:
        segment = segments[index]
        if quote is None or segment["segment_id"] in whole:
            continue
        start = 0
        while (position := segment["text"].find(quote, start)) >= 0:
            spans.append({"segment_id": segment["segment_id"], "start_char": position,
                          "end_char": position + len(quote)})
            start = position + len(quote)
    operations: list[dict[str, Any]] = []
    if whole:
        operations.append({"op": "redact", "segment_ids": sorted(whole)})
    if spans:
        operations.append({"op": "redact", "spans": spans})
    if not operations:
        return (f"Đã rà {len(segments)} đoạn và chưa phát hiện nội dung phù hợp; không tạo đề xuất. "
                "Kết quả tự động có thể bỏ sót; hãy kiểm tra bản ghi trước khi chia sẻ.")
    # Do not persist a model-written explanation that could repeat the private text.
    outcome = await _propose(
        config, {"kind": "transcript_ops", "operations": operations}, "Che nội dung theo yêu cầu của bạn."
    )
    return (f"{outcome}\nĐã rà {len(segments)} đoạn; kết quả tự động có thể bỏ sót. "
            "Hãy kiểm tra đề xuất và các đoạn liên quan trước khi duyệt hoặc chia sẻ.")


@tool
async def propose_proofread(
    scope: Literal["current", "selection", "range", "all"],
    explanation: str,
    config: RunnableConfig,
    from_time: float | None = None,
    to_time: float | None = None,
    speaker: str | None = None,
    fix_punctuation_and_case: bool = False,
) -> str:
    """Fix spelling, and optionally punctuation and capitalisation, of transcript segments (never meaning).

    Reads the segments in scope, has them corrected in blocks, and stores ONE proposal with the
    segments that changed. Large scopes become a batch proposal the user reviews page by page.
    Nothing is applied until the user approves. Segments with hidden text are skipped.

    Args:
        scope: current = the segment being played; selection = the segments the user selected;
            range = a time window and/or one speaker (give from_time, to_time and/or speaker);
            all = the whole transcript.
        explanation: One sentence telling the user what was checked.
        from_time: Start of the window in seconds (scope range).
        to_time: End of the window in seconds (scope range).
        speaker: Exact speaker label (scope range).
        fix_punctuation_and_case: True when the user also asks for punctuation (dấu câu), capital
            letters (viết hoa) or general text normalisation (chuẩn hóa); False for spelling only.
    """
    ctx = turn_context(config)
    if ctx.proofreader is None:
        return "Error: tính năng soát chính tả chưa sẵn sàng."
    message = _normalized_request(ctx.user_message)
    explicit_full_scope = re.search(
        r"\b(?:toan bo|tat ca|het|ca ban|ban ghi|ban nay|transcript|phien am|script|tu dau den cuoi)\b", message
    )
    if (scope == "all" and message and not explicit_full_scope and not ctx.has_prior_context
            and not _has_selected_context(ctx)):
        return "Error: chưa rõ phạm vi cần sửa; hãy hỏi người dùng một câu trước khi tạo đề xuất."
    segments, problem = await _segments_in_scope(ctx, scope, from_time, to_time, speaker)
    if problem:
        return problem
    if not segments:
        return "Không có đoạn nào trong phạm vi này."
    target_ids = {segment["segment_id"] for segment in segments}
    context_segments = segments
    selected_span = max(float(s["end_time"]) for s in segments) - min(float(s["start_time"]) for s in segments)
    if scope in ("current", "selection") and len(segments) <= 20 and selected_span <= 30:
        start = max(0.0, min(float(s["start_time"]) for s in segments) - 8.0)
        end = max(float(s["end_time"]) for s in segments) + 8.0
        try:
            context_segments = await ctx.backend.read_segments(ctx.meeting_id, start, end, None, 200, 0)
        except BackendToolError as exc:
            return tool_error(exc)
        # Always retain the authoritative selection, even when the time window is truncated.
        context_by_id = {segment["segment_id"]: segment for segment in context_segments}
        context_by_id.update({segment["segment_id"]: segment for segment in segments})
        neighbours = [segment for segment in context_by_id.values() if segment["segment_id"] not in target_ids]
        neighbours.sort(key=lambda segment: min(
            abs(float(segment["start_time"]) - float(target["start_time"])) for target in segments
        ))
        context_segments = sorted(segments + neighbours[:40 - len(segments)], key=lambda segment: segment["start_time"])
    result = await plan_proofread(
        ctx.proofreader, context_segments, target_ids=target_ids, normalize_format=fix_punctuation_and_case
    )
    if result.blocks and result.failed_blocks == result.blocks:
        return "Error: không soát được chính tả lúc này, hãy thử lại sau."
    report = (
        f"Đã soát {result.checked} đoạn"
        + (" (chính tả, dấu câu, chữ hoa)" if fix_punctuation_and_case else "")
        + (f", bỏ qua {result.skipped_hidden} đoạn có phần đã ẩn" if result.skipped_hidden else "")
        + (f"; {result.failed_blocks} nhóm đoạn chưa soát được" if result.failed_blocks else "")
        + "."
    )
    unchecked = [
        {
            "from_time": start,
            "to_time": end,
            "segments": count,
            "normalize": fix_punctuation_and_case,
        }
        for start, end, count in result.unchecked
    ]
    if not result.edits:
        return f"{report} Không có lỗi cần sửa nên không tạo đề xuất."
    if len(result.edits) > MAX_BATCH_OPERATIONS:
        return f"Error: {len(result.edits)} chỗ cần sửa vượt quá {MAX_BATCH_OPERATIONS}; hãy thu hẹp phạm vi."
    kind = "transcript_ops_batch" if len(segments) > BATCH_THRESHOLD else "transcript_ops"
    operations = [
        {"op": "update_text", "segment_id": segment_id, "new_text": after}
        for segment_id, _before, after in result.edits
    ]
    body: dict[str, Any] = {"kind": kind, "operations": operations}
    if unchecked:
        body["unchecked_ranges"] = unchecked
    outcome = await _propose(config, body, explanation)
    if outcome.startswith("Error"):
        return outcome
    samples = [f"- {before} -> {after}" for _id, before, after in result.edits[:PROOFREAD_SAMPLES]]
    follow_up = (
        " Phần chưa soát đã hiện thành thẻ để người dùng bấm soát tiếp; không cần hỏi thêm."
        if unchecked
        else ""
    )
    return (
        f"{outcome}\n{report} Đề xuất sửa {len(result.edits)} đoạn.{follow_up}\n"
        f"{wrap_transcript(None, samples)}"
    )


@tool
async def export_minutes(
    config: RunnableConfig,
    format: Literal["docx", "xlsx", "md", "txt", "srt", "vtt", "json", "pdf"] = "docx",
    title: str = "Tài liệu bản ghi",
    content: Literal["minutes", "transcript"] = "minutes",
) -> str:
    """Export the recording as a downloadable document (no approval needed).

    Use docx (Word minutes) when the user does not name a format. Synonyms: word/doc/docx = docx;
    excel/bảng tính/xlsx = xlsx (action items table); markdown/md/notion = md; phụ đề/sub/srt = srt; vtt = vtt;
    văn bản/text/txt = txt; json = json. For docx pass content="transcript" when the user wants the full transcript
    instead of minutes. xlsx and md need a paid plan; when the tool reports that, tell the user. When the user asks
    for PDF pass pdf: nothing is created and the tool explains that PDF is not supported yet.

    Args:
        format: docx (default), xlsx, md, txt, srt, vtt, json, or pdf (unsupported, only to report it).
        title: Document title (used by txt, srt, vtt).
        content: For docx only: minutes (default) or the full transcript.
    """
    ctx = turn_context(config)
    if format == "pdf":
        return "Error: chưa hỗ trợ PDF. Hãy đề nghị DOCX hoặc TXT; không tạo tệp thay thế khi chưa được yêu cầu."
    template_id = EXPORT_TEMPLATES.get(format)
    if template_id == "minutes_docx" and content == "transcript":
        template_id = "transcript_docx"
    try:
        if template_id:
            try:
                artifact = await ctx.backend.create_artifact(ctx.meeting_id, {"template_id": template_id, "title": title})
            except BackendToolError as exc:
                legacy = EXPORT_KINDS.get(format)
                if exc.code != PLAN_FEATURE_CODE or legacy is None or content == "transcript":
                    raise
                artifact = await ctx.backend.create_artifact(ctx.meeting_id, {"kind": legacy, "title": title})
        else:
            artifact = await ctx.backend.create_artifact(
                ctx.meeting_id, {"kind": EXPORT_KINDS[format], "title": title}
            )
    except BackendToolError as exc:
        return tool_error(exc)
    return (
        f"Đã tạo tài liệu '{artifact['title']}' định dạng {format.upper()} (id {artifact['id']}). "
        "Người dùng tải xuống ở tab Tài liệu."
    )


@tool
async def create_artifact(
    kind: str, title: str, config: RunnableConfig, content_markdown: str | None = None
) -> str:
    """Generate a document stored with the meeting (no approval needed, nothing is overwritten).

    Args:
        kind: minutes_docx (Word minutes), minutes_txt, email_draft, srt, vtt, json_export or custom_md.
            Prefer export_minutes for minutes and transcript exports.
        title: Document title.
        content_markdown: Markdown body. Required for email_draft and custom_md; optional for
            minutes_docx, which otherwise uses the standard minutes layout.
    """
    ctx = turn_context(config)
    body: dict[str, Any] = {"kind": kind, "title": title}
    if content_markdown:
        body["content_markdown"] = content_markdown
    try:
        artifact = await ctx.backend.create_artifact(ctx.meeting_id, body)
    except BackendToolError as exc:
        return tool_error(exc)
    return f"Đã tạo tài liệu '{artifact['title']}' (id {artifact['id']}). Người dùng có thể tải xuống ở tab Tài liệu."


READ_TOOLS: list[BaseTool] = [
    get_meeting_overview,
    search_transcript,
    read_segments,
    find_text,
    get_summary,
]
WRITE_TOOLS: list[BaseTool] = [
    propose_transcript_edits,
    propose_redaction,
    propose_redaction_scan,
    propose_proofread,
    propose_action_item_changes,
    request_summary_regeneration,
    export_minutes,
    create_artifact,
]
ALL_TOOLS: list[BaseTool] = [*READ_TOOLS, *WRITE_TOOLS]
CONNECTION_ERRORS = (httpx.ConnectError, httpx.ConnectTimeout)
