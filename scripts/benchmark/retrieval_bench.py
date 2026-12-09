"""Retrieval benchmark: Recall@k, MRR and nDCG@5 of dense, lexical and hybrid (RRF) search.

The index is built exactly as the product builds it (speaker-turn chunks, ``text-embedding-3-small`` at 384
dimensions, ``passage:``/``query:`` prefixes, HNSW + GIN) in a throwaway database; the hybrid query is the
product's ``HYBRID_SEARCH_SQL``. Two corpora are used: the Gladia transcript of the scripted TTS meeting
(gold evidence from the known utterance times) and the real-speech podcast fixture (hand-labelled segments).

Usage:
    PYTHONPATH=backend-api .venv/bin/python scripts/benchmark/retrieval_bench.py \
        --env .env.development --out docs/05-testing/benchmark/results-retrieval.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import sys
import uuid
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.services.chunking import chunk_by_speaker_turn  # noqa: E402
from app.services.retrieval_service import HYBRID_SEARCH_SQL, vector_literal  # noqa: E402

from make_tts_meeting import read_env_value  # noqa: E402
from meeting_script import QUESTIONS  # noqa: E402
from metrics import bootstrap_interval, full_recall_at_k, mrr, ndcg_at_k, recall_at_k  # noqa: E402
from podcast_questions import PODCAST_QUESTIONS  # noqa: E402

DB_ENV_FILE = REPO / ".local-run" / "eval-iso.env"
BENCH_DB = "meeting_bench"
EMBED_URL = "https://api.openai.com/v1/embeddings"
EMBED_MODEL = "text-embedding-3-small"
DIMENSIONS = 384
TOP_K = 8
CANDIDATES = 30

DENSE_SQL = text(
    """
    SELECT id FROM transcript_chunks WHERE meeting_id = :meeting_id
    ORDER BY embedding <=> CAST(:qvec AS vector) LIMIT :k
    """
)
LEXICAL_SQL = text(
    """
    SELECT c.id FROM transcript_chunks c, websearch_to_tsquery('simple', :qtext) AS q(query)
    WHERE c.meeting_id = :meeting_id AND c.tsv @@ q.query
    ORDER BY ts_rank(c.tsv, q.query) DESC LIMIT :k
    """
)

DDL = [
    "CREATE EXTENSION IF NOT EXISTS vector",
    "DROP TABLE IF EXISTS transcript_chunks",
    f"""CREATE TABLE transcript_chunks (
        id uuid PRIMARY KEY, meeting_id uuid NOT NULL, chunk_index int NOT NULL, speaker_label text NOT NULL,
        start_time double precision NOT NULL, end_time double precision NOT NULL, text text NOT NULL,
        embedding vector({DIMENSIONS}) NOT NULL,
        tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple', text)) STORED)""",
    "CREATE INDEX ON transcript_chunks USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)",
    "CREATE INDEX ON transcript_chunks USING gin (tsv)",
]


def database_url(database: str) -> str:
    """URL of a database on the local Postgres container, with credentials taken from the local env file."""
    base = make_url(read_env_value(DB_ENV_FILE, "DATABASE_URL"))
    return base.set(database=database).render_as_string(hide_password=False)


def embed(api_key: str, kind: str, texts: list[str]) -> list[list[float]]:
    """Embed texts the way the AI service does (prefix, 384 dimensions, unit norm).

    Args:
        api_key: OpenAI key.
        kind: ``passage`` or ``query``.
        texts: Texts to embed.

    Returns:
        Unit-length vectors.
    """
    vectors: list[list[float]] = []
    for offset in range(0, len(texts), 64):
        batch = [f"{kind}: {t[:4000]}" for t in texts[offset : offset + 64]]
        response = httpx.post(
            EMBED_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={"model": EMBED_MODEL, "input": batch, "dimensions": DIMENSIONS, "encoding_format": "float"},
            timeout=60,
        )
        response.raise_for_status()
        for item in response.json()["data"]:
            norm = math.sqrt(sum(v * v for v in item["embedding"]))
            vectors.append([v / norm for v in item["embedding"]])
    return vectors


async def setup_database() -> None:
    """Create the throwaway database and schema."""
    admin = create_async_engine(database_url("postgres"), isolation_level="AUTOCOMMIT")
    async with admin.connect() as connection:
        exists = (await connection.execute(text("SELECT 1 FROM pg_database WHERE datname = 'meeting_bench'"))).scalar()
        if not exists:
            await connection.execute(text("CREATE DATABASE meeting_bench"))
    await admin.dispose()
    engine = create_async_engine(database_url(BENCH_DB))
    async with engine.begin() as connection:
        for statement in DDL:
            await connection.execute(text(statement))
    await engine.dispose()


def build_chunks(segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Chunk segments as the product does."""
    return chunk_by_speaker_turn(
        [
            {"segment_id": s["index"], "speaker": s["speaker"], "start": s["start"], "end": s["end"], "text": s["text"]}
            for s in segments
        ]
    )


async def index_corpus(session: AsyncSession, meeting_id: uuid.UUID, chunks: list[dict[str, Any]], api_key: str) -> None:
    """Embed and insert a corpus."""
    vectors = embed(api_key, "passage", [f"{c['speaker']}: {c['text']}" for c in chunks])
    for chunk, vector in zip(chunks, vectors, strict=True):
        await session.execute(
            text(
                """INSERT INTO transcript_chunks (id, meeting_id, chunk_index, speaker_label, start_time, end_time, text, embedding)
                VALUES (:id, :m, :i, :s, :st, :en, :t, CAST(:v AS vector))"""
            ),
            {"id": uuid.uuid4(), "m": meeting_id, "i": chunk["seq"], "s": chunk["speaker"], "st": chunk["start"], "en": chunk["end"], "t": chunk["text"], "v": vector_literal(vector)},
        )
    await session.commit()


async def search_all(session: AsyncSession, meeting_id: uuid.UUID, questions: list[str], api_key: str) -> dict[str, list[list[int]]]:
    """Rank chunk indexes for every question under the three retrieval modes.

    Args:
        session: Database session.
        meeting_id: Corpus identifier.
        questions: Query texts.
        api_key: OpenAI key.

    Returns:
        Mode name to a list (per question) of chunk indexes, best first.
    """
    vectors = embed(api_key, "query", questions)
    index_of = {
        row.id: row.chunk_index
        for row in (await session.execute(text("SELECT id, chunk_index FROM transcript_chunks WHERE meeting_id = :m"), {"m": meeting_id})).all()
    }
    ranked: dict[str, list[list[int]]] = {"dense": [], "lexical": [], "hybrid": []}
    for question, vector in zip(questions, vectors, strict=True):
        qvec = vector_literal(vector)
        dense = (await session.execute(DENSE_SQL, {"meeting_id": meeting_id, "qvec": qvec, "k": TOP_K})).all()
        lexical = (await session.execute(LEXICAL_SQL, {"meeting_id": meeting_id, "qtext": question, "k": TOP_K})).all()
        hybrid = (
            await session.execute(
                HYBRID_SEARCH_SQL,
                {"qvec": qvec, "qtext": question, "meeting_id": meeting_id, "candidates": CANDIDATES, "rrf_k": 60, "k": TOP_K},
            )
        ).all()
        ranked["dense"].append([index_of[r.id] for r in dense])
        ranked["lexical"].append([index_of[r.id] for r in lexical])
        ranked["hybrid"].append([index_of[r.id] for r in hybrid])
    return ranked


def summarize(ranked: dict[str, list[list[int]]], gold: list[set[int]]) -> dict[str, Any]:
    """Metrics per retrieval mode."""
    result: dict[str, Any] = {}
    for mode, lists in ranked.items():
        per_query = [1.0 if truth & set(items[:5]) else 0.0 for items, truth in zip(lists, gold, strict=True)]
        low, high = bootstrap_interval(per_query)
        result[mode] = {
            "recall@1": recall_at_k(lists, gold, 1),
            "recall@3": recall_at_k(lists, gold, 3),
            "recall@5": recall_at_k(lists, gold, 5),
            "recall@8": recall_at_k(lists, gold, 8),
            "recall@5_ci95": [low, high],
            "full_recall@5": full_recall_at_k(lists, gold, 5),
            "mrr": mrr(lists, gold),
            "ndcg@5": ndcg_at_k(lists, gold, 5),
        }
    return result


def load_agent_queries() -> dict[str, list[str]]:
    """Search queries the assistant issued for each benchmark question (from the stored assistant run)."""
    run_file = REPO / "data" / "benchmark" / "assistant_run.jsonl"
    queries: dict[str, list[str]] = {}
    for line in run_file.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        queries[record["qid"]] = [
            c["args"]["query"] for c in record["tool_calls"] if c.get("name") == "search_transcript" and c.get("args", {}).get("query")
        ]
    return queries


def gold_by_time(chunks: list[dict[str, Any]], intervals: list[tuple[float, float]], minimum: float = 0.3) -> set[int]:
    """Chunks that overlap any gold interval by at least ``minimum`` seconds."""
    found = set()
    for chunk in chunks:
        for start, end in intervals:
            if min(chunk["end"], end) - max(chunk["start"], start) >= minimum:
                found.add(chunk["seq"])
    return found


async def run(env: Path, out: Path) -> None:
    """Run the benchmark on both corpora and write the results."""
    api_key = read_env_value(env, "OPENAI_API_KEY")
    await setup_database()
    engine = create_async_engine(database_url(BENCH_DB))
    results: dict[str, Any] = {"top_k": TOP_K, "embedding": f"{EMBED_MODEL}/{DIMENSIONS}", "rrf_k": 60}

    truth = json.loads((REPO / "data/benchmark/tts_meeting/truth.json").read_text(encoding="utf-8"))
    by_tag = {u["tag"]: (u["start"], u["end"]) for u in truth["utterances"]}
    segments = json.loads((REPO / "data/benchmark/tts_meeting/product_segments.json").read_text(encoding="utf-8"))
    chunks = build_chunks(segments)
    meeting = uuid.uuid4()
    async with AsyncSession(engine) as session:
        await index_corpus(session, meeting, chunks, api_key)
        questions = list(QUESTIONS)
        gold_sets = [gold_by_time(chunks, [by_tag[t] for t in q.gold]) for q in questions]
        keep = [i for i, g in enumerate(gold_sets) if g]
        ranked = await search_all(session, meeting, [questions[i].text for i in keep], api_key)
        agent_queries = load_agent_queries()
        flat = [(i, query) for i in keep for query in agent_queries.get(questions[i].qid, [])]
        agent_ranked = await search_all(session, meeting, [q for _, q in flat], api_key)
    agent_block: dict[str, Any] = {}
    for mode in ("dense", "lexical", "hybrid"):
        union: list[list[int]] = []
        first: list[list[int]] = []
        for i in keep:
            lists = [agent_ranked[mode][n] for n, (j, _) in enumerate(flat) if j == i]
            merged: list[int] = []
            for items in lists:
                merged.extend(x for x in items if x not in merged)
            union.append(merged)
            first.append(lists[0] if lists else [])
        gold_kept = [gold_sets[i] for i in keep]
        agent_block[mode] = {
            "first_query_hit@8": recall_at_k(first, gold_kept, 8),
            "first_query_hit@5": recall_at_k(first, gold_kept, 5),
            "all_queries_hit": recall_at_k(union, gold_kept, 100),
            "queries_per_question": len(flat) / len(keep),
        }
    results["tts_meeting_agent_queries"] = agent_block
    results["tts_meeting"] = {
        "chunks": len(chunks),
        "questions": len(questions),
        "scored": len(keep),
        "excluded_gold_not_transcribed": [questions[i].qid for i in range(len(questions)) if i not in keep],
        "random_recall@5": 5 / len(chunks),
        "modes": summarize(ranked, [gold_sets[i] for i in keep]),
        "per_question": {
            questions[i].qid: {"gold": sorted(gold_sets[i]), "hybrid": ranked["hybrid"][n], "dense": ranked["dense"][n], "lexical": ranked["lexical"][n]}
            for n, i in enumerate(keep)
        },
    }

    podcast = json.loads((REPO / "data/fixtures/haveasip117/golden.json").read_text(encoding="utf-8"))["segments"]
    pod_segments = [{"index": s["index"], "speaker": s["speaker"], "start": s["start"], "end": s["end"], "text": s["text"]} for s in podcast]
    pod_chunks = build_chunks(pod_segments)
    pod_meeting = uuid.uuid4()
    segment_to_chunk = {sid: c["seq"] for c in pod_chunks for sid in c["segment_ids"]}
    async with AsyncSession(engine) as session:
        await index_corpus(session, pod_meeting, pod_chunks, api_key)
        gold_pod = [{segment_to_chunk[i] for i in indexes} for _, indexes in PODCAST_QUESTIONS]
        ranked_pod = await search_all(session, pod_meeting, [q for q, _ in PODCAST_QUESTIONS], api_key)
    results["podcast"] = {
        "chunks": len(pod_chunks),
        "questions": len(PODCAST_QUESTIONS),
        "random_recall@5": 5 / len(pod_chunks),
        "modes": summarize(ranked_pod, gold_pod),
        "per_question": {
            q: {"gold": sorted(g), "hybrid": ranked_pod["hybrid"][n], "dense": ranked_pod["dense"][n], "lexical": ranked_pod["lexical"][n]}
            for n, ((q, _), g) in enumerate(zip(PODCAST_QUESTIONS, gold_pod, strict=True))
        },
    }
    await engine.dispose()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("agent queries", json.dumps(results["tts_meeting_agent_queries"], ensure_ascii=False))
    for name in ("tts_meeting", "podcast"):
        block = results[name]
        print(name, "chunks", block["chunks"], "questions", block.get("scored", block["questions"]))
        for mode, metrics in block["modes"].items():
            print(f"  {mode:8s}", {k: round(v, 3) for k, v in metrics.items() if not isinstance(v, list)})


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env", type=Path, default=Path(".env.development"))
    parser.add_argument("--out", type=Path, default=Path("docs/05-testing/benchmark/results-retrieval.json"))
    args = parser.parse_args()
    asyncio.run(run(args.env, args.out))


if __name__ == "__main__":
    main()
