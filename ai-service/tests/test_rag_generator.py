import pytest

from app.core.errors import ProviderError, ProviderNotConfiguredError
from app.core.messages import NOT_FOUND_ANSWER, READ_ONLY_ANSWER, is_read_only_answer
from app.rag.generator import SYSTEM_PROMPT_RAG, RAGAnswerGenerator


class ScriptedLLM:
    def __init__(self, answer: str = "", error: Exception | None = None) -> None:
        self.answer = answer
        self.error = error

    async def generate_chat_completion(
        self, messages, temperature: float = 0.2, response_format=None
    ) -> str:
        if self.error:
            raise self.error
        return self.answer


def test_format_excerpts() -> None:
    """Verify that context segments are formatted into XML excerpts with tags."""
    generator = RAGAnswerGenerator()
    segments = [
        {
            "segment_id": "seg-1",
            "speaker": "SPEAKER_00",
            "start": 10.0,
            "end": 25.0,
            "text": "Dự án cần hoàn thành trước ngày 15/11.",
        },
        {
            "segment_id": "seg-2",
            "speaker": "SPEAKER_01",
            "start": 26.0,
            "end": 40.0,
            "text": "Bên kiểm thử cần 3 ngày chạy test.",
        },
    ]

    excerpts = generator.format_excerpts(segments)
    assert "<excerpts>" in excerpts
    assert "</excerpts>" in excerpts
    assert "[S01]" in excerpts
    assert "[S02]" in excerpts
    assert "SPEAKER_00" in excerpts
    assert "15/11" in excerpts


SEGMENTS = [
    {
        "segment_id": "seg-1",
        "speaker": "SPEAKER_00",
        "start": 10.0,
        "end": 25.0,
        "text": "Thống nhất sử dụng Gladia API và Gemini 2.0 Flash.",
    }
]


@pytest.mark.asyncio
async def test_answer_query_builds_citations_from_cited_excerpts() -> None:
    """Citation tags in the answer are resolved to the matching segment."""
    generator = RAGAnswerGenerator(llm_client=ScriptedLLM("Dùng Gladia API [S01]."))
    result = await generator.answer_query("Dùng model gì?", SEGMENTS)

    assert len(result["citations"]) == 1
    assert result["citations"][0]["segment_id"] == "seg-1"
    assert result["citations"][0]["speaker_label"] == "SPEAKER_00"
    assert result["citations"][0]["start_time"] == 10.0


@pytest.mark.asyncio
async def test_citation_label_survives_rag_api_response() -> None:
    """The source label remains available to the client for inline navigation."""
    from app.routers.rag import CitationItem

    generator = RAGAnswerGenerator(llm_client=ScriptedLLM("Dùng Gladia API [S01]."))
    result = await generator.answer_query("Dùng model gì?", SEGMENTS)
    item = CitationItem(**result["citations"][0])
    assert item.model_dump()["label"] == "S01"
    assert item.segment_id == "seg-1"


@pytest.mark.asyncio
async def test_answer_query_without_llm_key_raises_instead_of_quoting_the_transcript() -> None:
    """No API key means a configuration error, not a quote presented as an answer."""
    generator = RAGAnswerGenerator(provider="gemini")
    generator.llm_client.api_key = ""
    with pytest.raises(ProviderNotConfiguredError):
        await generator.answer_query("Dùng model gì?", SEGMENTS)


@pytest.mark.asyncio
async def test_answer_query_propagates_provider_failures() -> None:
    generator = RAGAnswerGenerator(llm_client=ScriptedLLM(error=ProviderError("boom")))
    with pytest.raises(ProviderError):
        await generator.answer_query("Dùng model gì?", SEGMENTS)


@pytest.mark.asyncio
async def test_answer_query_without_context_says_nothing_was_found() -> None:
    generator = RAGAnswerGenerator(llm_client=ScriptedLLM("unused"))
    result = await generator.answer_query("Dùng model gì?", [])
    assert "không tìm thấy" in result["answer"]
    assert result["citations"] == []


@pytest.mark.asyncio
async def test_answer_without_citation_tags_has_no_citations_and_is_flagged_ungrounded() -> None:
    """RAG-G07, TC-RAG-08: no [S#] label means no citation, never a default one."""
    generator = RAGAnswerGenerator(llm_client=ScriptedLLM("Họ dùng Gladia API."))
    result = await generator.answer_query("Dùng model gì?", SEGMENTS)

    assert result["citations"] == []
    assert result["grounded"] is False


@pytest.mark.asyncio
async def test_cited_answer_is_grounded() -> None:
    generator = RAGAnswerGenerator(llm_client=ScriptedLLM("Dùng Gladia API [S01]."))
    result = await generator.answer_query("Dùng model gì?", SEGMENTS)
    assert result["grounded"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "refusal",
    [
        NOT_FOUND_ANSWER,
        f"  {NOT_FOUND_ANSWER}  ",
        f'"{NOT_FOUND_ANSWER}"',
        NOT_FOUND_ANSWER.rstrip(".").upper(),
    ],
)
async def test_standard_refusal_is_grounded_without_citations(refusal: str) -> None:
    generator = RAGAnswerGenerator(llm_client=ScriptedLLM(refusal))
    result = await generator.answer_query("Hôm nay ăn gì?", SEGMENTS)

    assert result["citations"] == []
    assert result["grounded"] is True


@pytest.mark.asyncio
async def test_answer_that_only_mentions_the_refusal_phrase_is_still_ungrounded() -> None:
    """A substantive answer containing 'không tìm thấy' is not mistaken for a refusal."""
    generator = RAGAnswerGenerator(
        llm_client=ScriptedLLM("Nhóm không tìm thấy lỗi nào, hạn chót là thứ Sáu.")
    )
    result = await generator.answer_query("Hạn chót khi nào?", SEGMENTS)

    assert result["citations"] == []
    assert result["grounded"] is False


@pytest.mark.asyncio
async def test_answer_without_context_is_the_standard_refusal() -> None:
    generator = RAGAnswerGenerator(llm_client=ScriptedLLM("unused"))
    result = await generator.answer_query("Dùng model gì?", [])
    assert result["answer"] == NOT_FOUND_ANSWER
    assert result["grounded"] is True


def test_system_prompt_uses_the_shared_refusal_sentence() -> None:
    assert NOT_FOUND_ANSWER in SYSTEM_PROMPT_RAG


def test_system_prompt_forbids_claiming_edits_and_gives_the_standard_reply() -> None:
    """Free-plan Q&A has no write tools, so it must never say an edit was performed."""
    assert READ_ONLY_ANSWER in SYSTEM_PROMPT_RAG
    assert "không có công cụ" in SYSTEM_PROMPT_RAG


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reply",
    [READ_ONLY_ANSWER, f'"{READ_ONLY_ANSWER}"', READ_ONLY_ANSWER.rstrip(".").upper()],
)
async def test_read_only_reply_is_grounded_without_citations(reply: str) -> None:
    generator = RAGAnswerGenerator(llm_client=ScriptedLLM(reply))
    result = await generator.answer_query("Đổi tên SPEAKER_00 thành Nam", SEGMENTS)

    assert result["citations"] == []
    assert result["grounded"] is True


def test_claimed_edit_is_not_the_read_only_reply() -> None:
    assert is_read_only_answer("Tên SPEAKER_00 đã được đổi thành Anh Nam [S01].") is False
    assert is_read_only_answer(f"{READ_ONLY_ANSWER} Đã đổi tên giúp bạn.") is False


def test_summary_and_rag_prompts_allow_non_meeting_recordings() -> None:
    from app.rag.generator import SYSTEM_PROMPT_RAG, SYSTEM_PROMPT_SUMMARY

    for prompt in (SYSTEM_PROMPT_RAG, SYSTEM_PROMPT_SUMMARY):
        assert 'phỏng vấn' in prompt and 'podcast' in prompt
        assert 'cuộc họp' in prompt and ('không' in prompt.lower() or 'Chỉ gọi' in prompt)
    assert 'danh sách rỗng' in SYSTEM_PROMPT_SUMMARY
