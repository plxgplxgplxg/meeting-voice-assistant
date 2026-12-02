import json
import math

import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import ai_settings
from app.deps import build_embedder
from app.main import app
from app.rag.embeddings import OpenAIEmbeddingProvider
from app.rag.fake import EMBEDDING_DIMENSIONS, FakeEmbeddingProvider

TOKEN = {"X-Service-Token": "test-service-token"}


def cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


@pytest.mark.asyncio
async def test_vectors_are_unit_length_with_the_model_dimensions() -> None:
    vectors = await FakeEmbeddingProvider().encode(["Ngân sách tháng này", ""])

    assert [len(vector) for vector in vectors] == [EMBEDDING_DIMENSIONS] * 2
    for vector in vectors:
        assert math.isclose(math.sqrt(sum(value * value for value in vector)), 1.0)


@pytest.mark.asyncio
async def test_embedding_is_deterministic() -> None:
    provider = FakeEmbeddingProvider()

    assert await provider.encode(["hạn chót nộp báo cáo"]) == await provider.encode(
        ["hạn chót nộp báo cáo"]
    )


@pytest.mark.asyncio
async def test_texts_sharing_words_are_closer_than_unrelated_texts() -> None:
    provider = FakeEmbeddingProvider()
    query, related, unrelated = await provider.encode(
        [
            "query: hạn chót nộp báo cáo là khi nào",
            "passage: Hạn chót là thứ Sáu tuần sau, nộp báo cáo cho giảng viên.",
            "passage: Backend đã chuyển sang kiến trúc API-first.",
        ]
    )

    assert cosine(query, related) > cosine(query, unrelated) + 0.2


@pytest.mark.asyncio
async def test_unaccented_queries_match_accented_text() -> None:
    provider = FakeEmbeddingProvider()
    accented, plain = await provider.encode(["Ngân sách tháng này", "ngan sach thang nay"])

    assert cosine(accented, plain) == pytest.approx(1.0)


@pytest.mark.asyncio
async def test_role_prefix_does_not_change_the_vector() -> None:
    provider = FakeEmbeddingProvider()
    prefixed, bare = await provider.encode(["query: ngân sách", "ngân sách"])

    assert prefixed == bare


def test_factory_follows_the_embedding_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    assert isinstance(build_embedder(), OpenAIEmbeddingProvider)

    monkeypatch.setattr(ai_settings, "audio_pipeline_engine", "mock")
    assert isinstance(build_embedder(), FakeEmbeddingProvider)

    monkeypatch.setattr(ai_settings, "embedding_engine", "openai")
    assert isinstance(build_embedder(), OpenAIEmbeddingProvider)


@pytest.mark.asyncio
async def test_embeddings_endpoint_works_without_openai(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mock mode must never reach the OpenAI embedding API."""
    monkeypatch.setattr(ai_settings, "audio_pipeline_engine", "mock")
    monkeypatch.setattr(app.state, "embedder", build_embedder(), raising=False)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/embeddings", json={"texts": ["Ngân sách tháng này"], "kind": "query"}, headers=TOKEN
        )

    body = response.json()
    assert response.status_code == 200
    assert body["model"] == "fake-hash-384" and body["dimensions"] == EMBEDDING_DIMENSIONS


@pytest.mark.asyncio
async def test_openai_embedding_provider_uses_the_configured_model_and_dimensions() -> None:
    """The OpenAI adapter sends a compact 384-dimension embedding request."""
    request_payload: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        request_payload.update(json.loads(request.content))
        assert request.headers["authorization"] == "Bearer test-key"
        return httpx.Response(200, json={"data": [{"embedding": [3.0, 4.0, 0.0]}]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = OpenAIEmbeddingProvider(
            model_name="text-embedding-3-small",
            api_key="test-key",
            dimensions=3,
            client=client,
        )
        vector = (await provider.encode(["passage: ngân sách"]))[0]

    assert request_payload == {
        "model": "text-embedding-3-small",
        "input": ["passage: ngân sách"],
        "dimensions": 3,
        "encoding_format": "float",
    }
    assert vector == pytest.approx([0.6, 0.8, 0.0])
