import json
import re
from typing import Any

import structlog
from pydantic import ValidationError

from app.core.config import ai_settings
from app.core.errors import ProviderError
from app.core.messages import (
    NOT_FOUND_ANSWER,
    READ_ONLY_ANSWER,
    is_not_found_answer,
    is_read_only_answer,
)
from app.rag.llm_client import OpenAICompatibleLLMClient
from app.rag.protocols import LLMClientProtocol
from app.rag.summary_schema import (
    MeetingSummaryPayload,
    drop_invalid_references,
    extract_line_orders,
)

logger = structlog.get_logger(__name__)

SYSTEM_PROMPT_SUMMARY = """Bạn là trợ lý phân tích và tóm tắt bản phiên âm tiếng Việt.
Nhiệm vụ của bạn là đọc toàn bộ nội dung bản ghi (transcript) và trích xuất thông tin có cấu trúc.
Bản ghi có thể là cuộc họp, phỏng vấn, podcast, trò chuyện cá nhân hoặc nội dung khác.
Chỉ gọi là cuộc họp nếu nội dung chứng minh điều đó. Không bịa mục tiêu, quyết định, kết quả hay việc cần làm;
nếu không có việc cần làm cụ thể, trả về action_items là danh sách rỗng.

YÊU CẦU ĐẦU RA BẮT BUỘC:
Mỗi dòng bản ghi có dạng "[số thứ tự] Người nói: nội dung". Mọi ý có trường segment_order phải trỏ tới số thứ tự có thật
trong bản ghi; nếu không chắc, để segment_order là null. Không bịa số thứ tự.
Chỉ trả về DUY NHẤT một đối tượng JSON hợp lệ (không kèm markdown ```json bọc ngoài), tuân thủ định dạng sau:
{
  "executive_summary": "Đoạn văn tóm tắt ngắn gọn nội dung cốt lõi của bản ghi (3-5 câu).",
  "key_points": [
    {"text": "Ý chính thứ nhất đã thảo luận hoặc thống nhất", "segment_order": 12}
  ],
  "decisions": [
    {"text": "Quyết định đã được chốt (chỉ khi có người nói rõ là chốt/thống nhất)", "segment_order": 20}
  ],
  "chapters": [
    {"title": "Tên phần thảo luận", "start": 0.0, "segment_order": 1}
  ],
  "action_items": [
    {
      "description": "Nhiệm vụ hoặc đầu việc cụ thể cần thực hiện",
      "assignee": "Tên người chịu trách nhiệm hoặc 'Chưa phân công'",
      "assignee_hint": "Tên hoặc email người nhận việc nếu bản ghi nói rõ, ngược lại null",
      "due_hint": "Cụm từ hạn chót đúng như đã nói, ví dụ 'thứ sáu tuần này', ngược lại null",
      "segment_order": 31,
      "status": "pending"
    }
  ],
  "topics": ["3-6 cụm từ ngắn (1-4 từ) nêu chủ đề, tên dự án, khách hàng hoặc đối tác chính"],
  "suggested_tags": ["tối đa 5 nhãn ngắn (1-2 từ) dùng để phân loại cuộc họp"],
  "category": "đúng MỘT giá trị trong: internal_ops, project_tech, sales_customer, hr_recruiting, training_education, finance, entertainment_personal, other"
}

Ý nghĩa category: internal_ops = họp nội bộ, quy trình, vận hành, hành chính công ty; project_tech = dự án, sản phẩm, kỹ thuật,
sprint; sales_customer = khách hàng, báo giá, hợp đồng, bán hàng; hr_recruiting = tuyển dụng, phỏng vấn, nhân sự;
training_education = đào tạo, học tập, hội thảo; finance = tài chính, kế toán, ngân sách; entertainment_personal = giải trí,
team building, trò chuyện riêng, podcast; other = không thuộc nhóm nào ở trên.
"""

SYSTEM_PROMPT_RAG = f"""Bạn là trợ lý giải đáp câu hỏi về nội dung bản phiên âm tiếng Việt.
Bản ghi có thể là cuộc họp, phỏng vấn, podcast hoặc trò chuyện riêng; không mặc định gọi đó là cuộc họp.
Bạn được cung cấp danh sách các đoạn trích trong thẻ <excerpts>.
Hiểu cách viết tắt, không dấu và teencode của người dùng nhưng không bắt chước chúng. Mặc định trả lời rõ ràng,
trung tính và chuyên nghiệp; điều chỉnh nhẹ nhàng với nội dung riêng tư hoặc cảm xúc, chỉ vui vẻ khi bối cảnh phù hợp.

QUY TẮC BẮT BUỘC:
1. Chỉ sử dụng thông tin có trong thẻ <excerpts> để trả lời.
2. Mỗi luận điểm hoặc thông tin quan trọng BẮT BUỘC phải kèm thẻ trích dẫn dạng [S01], [S02] tương ứng với đoạn trích chứng minh ngay sau câu nói.
3. Tuyệt đối không tự suy diễn, không bịa đặt mốc thời gian hay nội dung không có trong đoạn trích.
4. Nếu trong đoạn trích không có thông tin để trả lời câu hỏi, hãy trả lời chính xác: "{NOT_FOUND_ANSWER}"
5. Bạn chỉ có quyền đọc. Bạn không có công cụ để sửa transcript, đổi tên người nói, xóa hay che đoạn, tạo lại tóm tắt, soạn email, tạo hay xuất tài liệu. Khi người dùng yêu cầu bất kỳ thao tác nào như vậy, TUYỆT ĐỐI không nói hoặc ngụ ý rằng đã thực hiện; hãy trả lời chính xác: "{READ_ONLY_ANSWER}"
"""


SYSTEM_PROMPT_MERGE = SYSTEM_PROMPT_SUMMARY + """
Lần này bạn nhận được nhiều bản tóm tắt từng phần của CÙNG MỘT bản ghi, xếp theo thứ tự thời gian.
Hãy gộp thành MỘT bản tóm tắt duy nhất theo đúng định dạng trên: loại bỏ nội dung trùng lặp, giữ lại mọi việc cần làm
khác nhau và đừng thêm thông tin không có trong các bản tóm tắt phần.
"""

JSON_OBJECT_FORMAT = {"type": "json_object"}


def split_transcript(transcript: str, max_chars: int) -> list[str]:
    """Split a transcript into parts of at most ``max_chars``, preferring line boundaries.

    Args:
        transcript: Full transcript, one speaker turn per line.
        max_chars: Maximum size of each part.

    Returns:
        Non-empty parts in their original order. A single line longer than ``max_chars``
        is cut into several parts.
    """
    parts: list[str] = []
    current: list[str] = []
    size = 0
    for line in transcript.splitlines():
        for piece in (line[i : i + max_chars] for i in range(0, max(len(line), 1), max_chars)):
            if current and size + 1 + len(piece) > max_chars:
                parts.append("\n".join(current))
                current, size = [], 0
            size = size + 1 + len(piece) if current else len(piece)
            current.append(piece)
    if current:
        parts.append("\n".join(current))
    return parts


class MeetingSummaryGenerator:
    """Generates structured summaries and action items using LLMClientProtocol."""

    def __init__(
        self,
        provider: str | None = None,
        llm_client: LLMClientProtocol | None = None,
        max_input_chars: int | None = None,
    ) -> None:
        """Initialize summary generator.

        Args:
            provider: LLM provider name (e.g. 'gemini' or 'openai').
            llm_client: Client implementing LLMClientProtocol. Defaults to OpenAICompatibleLLMClient.
            max_input_chars: Transcript size above which the summary is built in parts.
                Defaults to ``SUMMARY_MAX_INPUT_CHARS``.
        """
        self.provider = provider or ai_settings.llm_provider
        self.llm_client = llm_client or OpenAICompatibleLLMClient(provider=self.provider)
        self.max_input_chars = max_input_chars or ai_settings.summary_max_input_chars

    async def generate_summary(self, full_transcript: str) -> dict[str, Any]:
        """Generate executive summary and action items from meeting transcript.

        A transcript within ``max_input_chars`` is summarized in one call. A longer one is
        summarized part by part and the partial summaries are merged in a final call, so
        nothing is cut off.

        Args:
            full_transcript: Full meeting text transcript.

        Returns:
            Dictionary with executive_summary, key_points, decisions, chapters, action_items,
            topics, suggested_tags and category. Entries citing a missing line are dropped.

        Raises:
            ProviderNotConfiguredError: If the LLM provider has no credentials.
            ProviderError: If the LLM fails or keeps returning an invalid payload twice.
                No placeholder summary is ever produced.
        """
        if len(full_transcript) <= self.max_input_chars:
            summary = await self._summarize(full_transcript)
        else:
            parts = split_transcript(full_transcript, self.max_input_chars)
            logger.info("summary_map_reduce", parts=len(parts), chars=len(full_transcript))
            partials = [await self._summarize(part) for part in parts]
            summary = await self._merge(partials)
        cleaned, dropped = drop_invalid_references(summary, extract_line_orders(full_transcript))
        if dropped:
            logger.warning("summary_dropped_invalid_references", dropped=dropped)
        return cleaned.model_dump()

    async def _summarize(self, transcript: str) -> MeetingSummaryPayload:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT_SUMMARY},
            {
                "role": "user",
                "content": f"Dưới đây là nội dung bản phiên âm:\n\n{transcript}\n\nHãy phân tích và trả về JSON tóm tắt.",
            },
        ]
        return await self._complete_summary(messages)

    async def _merge(self, partials: list[MeetingSummaryPayload]) -> MeetingSummaryPayload:
        numbered = "\n\n".join(
            f"Phần {index}:\n{partial.model_dump_json()}" for index, partial in enumerate(partials, 1)
        )
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT_MERGE},
            {"role": "user", "content": f"{numbered}\n\nHãy gộp thành một JSON tóm tắt duy nhất."},
        ]
        return await self._complete_summary(messages)

    async def _complete_summary(self, messages: list[dict[str, str]]) -> MeetingSummaryPayload:
        """Ask for a summary in JSON mode and validate it, correcting the model once.

        Args:
            messages: Conversation to send.

        Returns:
            The validated summary.

        Raises:
            ProviderError: If the answer is not a valid summary after one corrective retry.
        """
        raw = await self._ask(messages)
        try:
            return self._parse(raw)
        except (json.JSONDecodeError, ValidationError) as first_error:
            logger.warning("summary_payload_invalid_retrying", error=_describe(first_error))
            retry = [
                *messages,
                {"role": "assistant", "content": raw},
                {
                    "role": "user",
                    "content": (
                        f"Phản hồi trước không hợp lệ ({_describe(first_error)}). "
                        "Chỉ trả về một đối tượng JSON đúng định dạng đã nêu, không thêm văn bản nào khác."
                    ),
                },
            ]
            raw = await self._ask(retry)
            try:
                return self._parse(raw)
            except (json.JSONDecodeError, ValidationError) as second_error:
                logger.error(
                    "summary_json_invalid", provider=self.provider, error=_describe(second_error)
                )
                raise ProviderError("LLM returned an invalid summary payload.") from second_error

    async def _ask(self, messages: list[dict[str, str]]) -> str:
        return await self.llm_client.generate_chat_completion(
            messages, temperature=0.2, response_format=JSON_OBJECT_FORMAT
        )

    @staticmethod
    def _parse(raw: str) -> MeetingSummaryPayload:
        content = raw.strip()
        if content.startswith("```"):
            content = content.removeprefix("```json").removeprefix("```").removesuffix("```")
        return MeetingSummaryPayload.model_validate(json.loads(content.strip()))


def _describe(error: Exception) -> str:
    """Summarize a parse or validation failure in one line for logs and for the model."""
    if isinstance(error, ValidationError):
        return "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}" for item in error.errors()
        )
    return str(error)


class RAGAnswerGenerator:
    """Generates answers with precise citations using LLMClientProtocol."""

    def __init__(
        self,
        provider: str | None = None,
        llm_client: LLMClientProtocol | None = None,
    ) -> None:
        """Initialize RAG answer generator.

        Args:
            provider: LLM provider name (e.g. 'gemini' or 'openai').
            llm_client: Client implementing LLMClientProtocol. Defaults to OpenAICompatibleLLMClient.
        """
        self.provider = provider or ai_settings.llm_provider
        self.llm_client = llm_client or OpenAICompatibleLLMClient(provider=self.provider)

    def format_excerpts(self, segments: list[dict[str, Any]]) -> str:
        """Format contextualized segments into XML excerpts with identifier tags.

        Args:
            segments: List of scored transcript segments.

        Returns:
            XML string formatted excerpts block.
        """
        lines = ["<excerpts>"]
        for idx, seg in enumerate(segments, 1):
            tag = f"[S{idx:02d}]"
            speaker = seg.get("speaker", "Người nói")
            start = float(seg.get("start", seg.get("start_time", 0.0)))
            end = float(seg.get("end", seg.get("end_time", 0.0)))
            start_m, start_s = int(start // 60), int(start % 60)
            end_m, end_s = int(end // 60), int(end % 60)
            content = seg.get("text", seg.get("content", "")).strip()
            lines.append(f"{tag} ({start_m:02d}:{start_s:02d}-{end_m:02d}:{end_s:02d}) {speaker}: {content}")
        lines.append("</excerpts>")
        return "\n".join(lines)

    async def answer_query(
        self,
        query: str,
        context_segments: list[dict[str, Any]],
        chat_history: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """Generate answer with verified citations based on retrieved context segments.

        Args:
            query: User question about the meeting.
            context_segments: Top retrieved transcript chunks/segments.
            chat_history: Optional preceding conversational turns.

        Returns:
            Dictionary with 'answer', 'citations' and 'grounded'. ``grounded`` is
            False when the answer cites no excerpt and is not the standard
            refusal, so callers can flag it instead of showing an unsupported
            claim as verified.

        Raises:
            ProviderNotConfiguredError: If the LLM provider has no credentials.
            ProviderError: If the LLM request fails.
        """
        if not context_segments:
            return {"answer": NOT_FOUND_ANSWER, "citations": [], "grounded": True}

        excerpts_text = self.format_excerpts(context_segments)
        messages: list[dict[str, str]] = [
            {"role": "system", "content": SYSTEM_PROMPT_RAG},
        ]

        if chat_history:
            for turn in chat_history[-4:]:
                messages.append({"role": turn.get("role", "user"), "content": turn.get("content", "")})

        user_content = (
            f"Dưới đây là các đoạn trích từ bản phiên âm:\n\n{excerpts_text}\n\n"
            f"Câu hỏi: {query}\n\n"
            f"Hãy trả lời câu hỏi kèm mã trích dẫn [S...]."
        )
        messages.append({"role": "user", "content": user_content})

        raw_answer = (
            await self.llm_client.generate_chat_completion(messages, temperature=0.1)
        ).strip()

        citations: list[dict[str, Any]] = []
        seen_indices: set[int] = set()

        for match in re.finditer(r"\[S(\d+)\]", raw_answer):
            idx = int(match.group(1)) - 1
            if idx not in seen_indices and 0 <= idx < len(context_segments):
                seen_indices.add(idx)
                citations.append(self._build_citation(context_segments[idx], idx))

        grounded = (
            bool(citations) or is_not_found_answer(raw_answer) or is_read_only_answer(raw_answer)
        )
        return {"answer": raw_answer, "citations": citations, "grounded": grounded}

    @staticmethod
    def _build_citation(segment: dict[str, Any], index: int) -> dict[str, Any]:
        """Convert a retrieved segment into a citation payload."""
        return {
            "label": f"S{index + 1:02d}",
            "segment_id": str(segment.get("segment_id", segment.get("id", str(index)))),
            "speaker_label": segment.get("speaker", "Người nói"),
            "start_time": float(segment.get("start", segment.get("start_time", 0.0))),
            "end_time": float(segment.get("end", segment.get("end_time", 0.0))),
            "quote": (segment.get("text", segment.get("content", "")) or "")[:120],
        }
