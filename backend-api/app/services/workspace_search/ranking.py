import math
import re
import unicodedata
from collections import Counter
from collections.abc import Sequence

K1 = 1.5
B = 0.75
RRF_K = 60
STOPWORDS = frozenset(
    """
    la va cua cho cac nhung nao gi nhu the ma o trong ve voi toi minh em anh chi co khong da dang se
    ban ghi cuoc hop buoi lien quan den hoi khi nao tuan truoc nay thang nam mot nhieu may
    the a an of to in on for and or is are was were what which who when where how about meeting meetings
    """.split()
)
_TOKEN = re.compile(r"[a-z0-9]+")


def fold(text: str) -> str:
    """Lower-case text and drop Vietnamese diacritics, so unaccented typing still matches.

    Args:
        text: Any text.

    Returns:
        Folded text (``đ`` becomes ``d``).
    """
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def tokenize(text: str, *, drop_stopwords: bool = False) -> list[str]:
    """Split text into folded word tokens.

    Args:
        text: Any text.
        drop_stopwords: Remove common question words that carry no topic.

    Returns:
        Tokens in order.
    """
    tokens = _TOKEN.findall(fold(text))
    return [t for t in tokens if t not in STOPWORDS] if drop_stopwords else tokens


def bm25_rank(query: str, documents: dict[str, str]) -> list[str]:
    """Rank documents against a query with BM25 over the given corpus.

    Args:
        query: User query.
        documents: Document id to text.

    Returns:
        Ids of documents that share at least one query token, best first.
    """
    query_tokens = set(tokenize(query, drop_stopwords=True))
    if not query_tokens or not documents:
        return []
    counts = {doc_id: Counter(tokenize(text)) for doc_id, text in documents.items()}
    lengths = {doc_id: sum(c.values()) or 1 for doc_id, c in counts.items()}
    average = sum(lengths.values()) / len(lengths)
    total = len(documents)
    scores: dict[str, float] = {}
    for token in query_tokens:
        containing = sum(1 for c in counts.values() if token in c)
        if not containing:
            continue
        idf = math.log(1 + (total - containing + 0.5) / (containing + 0.5))
        for doc_id, counter in counts.items():
            frequency = counter.get(token, 0)
            if frequency:
                norm = frequency * (K1 + 1) / (frequency + K1 * (1 - B + B * lengths[doc_id] / average))
                scores[doc_id] = scores.get(doc_id, 0.0) + idf * norm
    return sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """Cosine similarity of two vectors; 0 when either is empty or lengths differ."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def dense_rank(
    query_vector: Sequence[float], vectors: dict[str, Sequence[float]], minimum: float = 0.3
) -> list[str]:
    """Rank documents by embedding similarity, dropping those below ``minimum``.

    Args:
        query_vector: Embedded query.
        vectors: Document id to embedding.
        minimum: Smallest cosine similarity kept.

    Returns:
        Document ids, most similar first.
    """
    scored = {doc_id: cosine(query_vector, vector) for doc_id, vector in vectors.items()}
    return sorted((d for d, s in scored.items() if s >= minimum), key=lambda d: (-scored[d], d))


def reciprocal_rank_fusion(rankings: Sequence[Sequence[str]]) -> list[tuple[str, float]]:
    """Fuse several rankings into one with reciprocal rank fusion.

    Args:
        rankings: Id lists, each best first.

    Returns:
        Pairs of id and fused score, best first.
    """
    scores: dict[str, float] = {}
    for ranking in rankings:
        for position, doc_id in enumerate(ranking, 1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (RRF_K + position)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))
