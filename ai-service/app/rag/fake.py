import hashlib
import json
import math
import re
import unicodedata

from app.rag.summary_schema import extract_line_orders

EMBEDDING_DIMENSIONS = 384
EMBEDDING_PREFIX = re.compile(r"^(passage|query): ")
WORD = re.compile(r"\w+")


class FakeLLMClient:
    """LLM client with canned outputs for development with ``AUDIO_PIPELINE_ENGINE=mock``."""

    async def generate_chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        response_format: dict[str, str] | None = None,
    ) -> str:
        """Return a canned summary JSON or a canned cited answer.

        Args:
            messages: Chat messages; the system prompt selects the response shape.
            temperature: Ignored.
            response_format: Ignored.

        Returns:
            Deterministic demo content.
        """
        system_prompt = messages[0]["content"] if messages else ""
        if "executive_summary" in system_prompt:
            return json.dumps(self._canned_summary(messages), ensure_ascii=False)
        return "Dữ liệu mẫu: nội dung được đề cập trong cuộc họp [S01]."


    @staticmethod
    def _canned_summary(messages: list[dict[str, str]]) -> dict[str, object]:
        """Build a summary whose citations point at lines that exist in the transcript."""
        transcript = messages[-1]["content"] if messages else ""
        orders = sorted(extract_line_orders(transcript))
        first = orders[0] if orders else None
        middle = orders[len(orders) // 2] if orders else None
        last = orders[-1] if orders else None
        return {
            "executive_summary": "Dữ liệu mẫu: cuộc họp rà soát tiến độ dự án.",
            "key_points": [{"text": "Dữ liệu mẫu: chuyển sang kiến trúc API-first.", "segment_order": first}],
            "decisions": [{"text": "Dữ liệu mẫu: chốt phạm vi phát hành đợt một.", "segment_order": middle}],
            "chapters": [
                {"title": "Mở đầu", "start": 0.0, "segment_order": first},
                {"title": "Chốt việc", "start": None, "segment_order": last},
            ],
            "action_items": [
                {
                    "description": "Dữ liệu mẫu: hoàn thiện tài liệu.",
                    "assignee": "Chưa phân công",
                    "assignee_hint": None,
                    "due_hint": "thứ sáu tuần này",
                    "segment_order": last,
                    "status": "pending",
                }
            ],
            "topics": ["dữ liệu mẫu", "tiến độ dự án"],
            "suggested_tags": ["tiến độ"],
            "category": "project_tech",
        }


class FakeEmbeddingProvider:
    """Deterministic hashed bag-of-words embeddings that need no model download.

    Texts sharing words get a high cosine similarity, which is enough for retrieval to
    behave sensibly in offline development and automated end-to-end tests. Accents are
    stripped so unaccented Vietnamese queries match accented transcripts.
    """

    model_name = "fake-hash-384"

    async def encode(self, texts: list[str]) -> list[list[float]]:
        """Embed texts as normalized hashed word counts.

        Args:
            texts: Strings to encode; a leading ``passage: `` or ``query: `` prefix is ignored.

        Returns:
            One unit-length vector of ``EMBEDDING_DIMENSIONS`` floats per text.
        """
        return [self._embed(text) for text in texts]

    @staticmethod
    def _fold(text: str) -> str:
        decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
        return "".join(char for char in decomposed if not unicodedata.combining(char))

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * EMBEDDING_DIMENSIONS
        for word in WORD.findall(self._fold(EMBEDDING_PREFIX.sub("", text))):
            digest = hashlib.md5(word.encode(), usedforsecurity=False).digest()
            bucket = int.from_bytes(digest[:4], "big") % EMBEDDING_DIMENSIONS
            vector[bucket] += 1.0 if digest[4] % 2 == 0 else -1.0
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0.0:
            vector[0] = 1.0
            return vector
        return [value / norm for value in vector]
