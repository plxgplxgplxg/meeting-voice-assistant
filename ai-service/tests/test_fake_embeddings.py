import math
import sys

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import ai_settings
from app.deps import build_embedder
from app.main import app
from app.rag.embeddings import EmbeddingModelWrapper
from app.rag.fake import EMBEDDING_DIMENSIONS, FakeEmbeddingProvider

TOKEN = {"X-Service-Token": "test-service-token"}


def cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


def test_vectors_are_unit_length_with_the_model_dimensions() -> None:
    vectors = FakeEmbeddingProvider().encode(["Ngân sách tháng này", ""])

    assert [len(vector) for vector in vectors] == [EMBEDDING_DIMENSIONS] * 2
    for vector in vectors:
        assert math.isclose(math.sqrt(sum(value * value for value in vector)), 1.0)


def test_embedding_is_deterministic() -> None:
    provider = FakeEmbeddingProvider()

    assert provider.encode(["hạn chót nộp báo cáo"]) == provider.encode(["hạn chót nộp báo cáo"])


def test_texts_sharing_words_are_closer_than_unrelated_texts() -> None:
    provider = FakeEmbeddingProvider()
    query, related, unrelated = provider.encode(
        [
            "query: hạn chót nộp báo cáo là khi nào",
            "passage: Hạn chót là thứ Sáu tuần sau, nộp báo cáo cho giảng viên.",
            "passage: Backend đã chuyển sang kiến trúc API-first.",
        ]
    )

    assert cosine(query, related) > cosine(query, unrelated) + 0.2


def test_unaccented_queries_match_accented_text() -> None:
    provider = FakeEmbeddingProvider()
    accented, plain = provider.encode(["Ngân sách tháng này", "ngan sach thang nay"])

    assert cosine(accented, plain) == pytest.approx(1.0)


def test_role_prefix_does_not_change_the_vector() -> None:
    provider = FakeEmbeddingProvider()
    prefixed, bare = provider.encode(["query: ngân sách", "ngân sách"])

    assert prefixed == bare


def test_factory_follows_the_embedding_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    assert isinstance(build_embedder(), EmbeddingModelWrapper)

    monkeypatch.setattr(ai_settings, "audio_pipeline_engine", "mock")
    assert isinstance(build_embedder(), FakeEmbeddingProvider)

    monkeypatch.setattr(ai_settings, "embedding_engine", "local")
    assert isinstance(build_embedder(), EmbeddingModelWrapper)


@pytest.mark.asyncio
async def test_embeddings_endpoint_works_without_the_model_stack(monkeypatch: pytest.MonkeyPatch) -> None:
    """Offline mock mode must never import sentence-transformers or reach the network."""
    monkeypatch.setattr(ai_settings, "audio_pipeline_engine", "mock")
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    monkeypatch.setattr(app.state, "embedder", build_embedder(), raising=False)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/embeddings", json={"texts": ["Ngân sách tháng này"], "kind": "query"}, headers=TOKEN
        )

    body = response.json()
    assert response.status_code == 200
    assert body["model"] == "fake-hash-384" and body["dimensions"] == EMBEDDING_DIMENSIONS
