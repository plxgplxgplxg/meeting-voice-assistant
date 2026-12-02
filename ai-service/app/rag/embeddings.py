import math

import httpx
import structlog

from app.core.config import ai_settings
from app.core.errors import ProviderError, ProviderNotConfiguredError
from app.rag.protocols import EmbeddingProviderProtocol

logger = structlog.get_logger(__name__)


class OpenAIEmbeddingProvider(EmbeddingProviderProtocol):
    """Generate normalized vectors through OpenAI's embeddings API.

    The default 384 output dimensions preserve the existing pgvector schema while
    ``text-embedding-3-small`` keeps request cost and payload size low.
    """

    endpoint = "https://api.openai.com/v1/embeddings"

    def __init__(
        self,
        model_name: str | None = None,
        api_key: str | None = None,
        dimensions: int | None = None,
        timeout: float | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        """Initialize the OpenAI embeddings client.

        Args:
            model_name: OpenAI embedding model identifier.
            api_key: OpenAI API key. Defaults to ``OPENAI_API_KEY``.
            dimensions: Requested vector dimensions for text-embedding-3 models.
            timeout: HTTP timeout in seconds. Defaults to ``LLM_TIMEOUT_SECONDS``.
            client: Reusable injected asynchronous HTTP client.
        """
        self.model_name = model_name or ai_settings.embedding_model_name
        self.api_key = api_key if api_key is not None else ai_settings.openai_api_key
        self.dimensions = dimensions or ai_settings.embedding_dimensions
        self.timeout = timeout if timeout is not None else ai_settings.llm_timeout_seconds
        self._client = client

    @property
    def is_available(self) -> bool:
        """Whether an OpenAI API key is configured."""
        return bool(self.api_key and self.api_key.strip())

    async def encode(self, texts: list[str]) -> list[list[float]]:
        """Convert input texts into normalized OpenAI embedding vectors.

        Args:
            texts: Non-empty text strings to embed in one batch.

        Returns:
            One normalized vector of ``dimensions`` floats per input text.

        Raises:
            ProviderNotConfiguredError: If ``OPENAI_API_KEY`` is unavailable.
            ProviderError: If OpenAI rejects the request or returns invalid vectors.
        """
        if not texts:
            return []
        if not self.is_available:
            raise ProviderNotConfiguredError("OpenAI embedding provider not configured")

        payload = {
            "model": self.model_name,
            "input": texts,
            "dimensions": self.dimensions,
            "encoding_format": "float",
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        try:
            if self._client is not None:
                response = await self._client.post(
                    self.endpoint, headers=headers, json=payload, timeout=self.timeout
                )
            else:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.post(self.endpoint, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise ProviderError(f"OpenAI embedding request failed: {exc}") from exc

        if response.status_code != 200:
            logger.error("openai_embedding_request_failed", status_code=response.status_code)
            raise ProviderError(f"OpenAI embedding request failed with status {response.status_code}")

        raw_vectors = response.json().get("data", [])
        if len(raw_vectors) != len(texts):
            raise ProviderError("OpenAI embedding response count does not match request")
        try:
            vectors = [self._normalize(item["embedding"]) for item in raw_vectors]
        except (KeyError, TypeError, ValueError) as exc:
            raise ProviderError("OpenAI embedding response is invalid") from exc
        if any(len(vector) != self.dimensions for vector in vectors):
            raise ProviderError("OpenAI embedding response has unexpected dimensions")
        return vectors

    @staticmethod
    def _normalize(vector: list[float]) -> list[float]:
        """Return a unit-length copy of one embedding vector.

        Args:
            vector: Raw embedding values returned by OpenAI.

        Returns:
            Normalized vector values.

        Raises:
            ValueError: If the vector has zero magnitude.
        """
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            raise ValueError("Embedding vector has zero magnitude")
        return [value / norm for value in vector]
