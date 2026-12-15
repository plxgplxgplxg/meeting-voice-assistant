"""Seed and benchmark the meeting search service on a dedicated local database."""

import argparse
import asyncio
import hashlib
import json
import math
import statistics
import sys
import uuid
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

TOPICS = [
    "Thiết kế đăng nhập", "Giao ban vận hành", "Điều chỉnh ngân sách",
    "Kế hoạch bán hàng", "Bàn giao phát hành", "Báo cáo kiểm thử",
    "Đánh giá trải nghiệm", "Hạ tầng tìm kiếm", "Xác nhận lịch họp", "Khảo sát khách hàng",
]
QUERIES = [
    "thiết kế đăng nhập", "giao ban van hanh", "dieu chinh ngan sach", "ke hoach bna hang",
    "ban giao phat hanh", "báo cáo kiểm thư", "danh gia trai nghiem",
    "ha tang tim kiem tuan truoc", "xac nhan lich hop", "khao sat khach hang tháng này",
]
ROOT = Path(__file__).resolve().parents[2]
BENCH_USER = uuid.uuid5(uuid.NAMESPACE_URL, "voiceassistant/mva_bench")
BENCH_MARKER = "mva-search-benchmark@example.com"


class FakeEmbeddingClient:
    """Bounded deterministic embeddings for database latency measurements."""

    async def embed(self, texts: list[str], kind: Literal["passage", "query"]) -> list[list[float]]:
        """Map each string to one populated vector coordinate."""
        vectors = []
        for value in texts:
            vector = [0.0] * 384
            digest = hashlib.blake2b(value.encode(), digest_size=4).digest()
            vector[int.from_bytes(digest, "big") % len(vector)] = 1.0
            vectors.append(vector)
        return vectors


async def seed(engine: object, count: int, lines: int) -> None:
    """Create or reuse only this benchmark's synthetic corpus."""
    from sqlalchemy import text

    async with engine.begin() as conn:
        await conn.execute(text("""
            INSERT INTO users (id, email, full_name, role, is_active, token_version)
            VALUES (:owner, :email, 'Search Benchmark', 'user', true, 0)
            ON CONFLICT (id) DO NOTHING
        """), {"owner": BENCH_USER, "email": BENCH_MARKER})
        existing = await conn.scalar(text("SELECT count(*) FROM meetings WHERE created_by = :owner"), {"owner": BENCH_USER})
        if existing:
            segments = await conn.scalar(text("""
                SELECT count(*) FROM transcript_segments AS s JOIN meetings AS m ON m.id=s.meeting_id
                WHERE m.created_by = :owner
            """), {"owner": BENCH_USER})
            if existing != count or segments != count * lines:
                raise ValueError("Existing benchmark corpus has a different size")
            return
        for topic_index, topic in enumerate(TOPICS):
            await conn.execute(text("""
                WITH meetings_seeded AS (
                    INSERT INTO meetings (
                        id, title, status, duration_seconds, created_by, host_id, is_deleted, summary_status,
                        index_status, transcript_revision, is_demo, created_at
                    )
                    SELECT gen_random_uuid(), :topic || ' ' || CAST(i AS text), 'ready', :duration, :owner, :owner,
                           false, 'ready', 'ready', 1, false, now() - (i % 55) * interval '1 day'
                    FROM generate_series(1, :count) AS i WHERE (i - 1) % 10 = :topic_index
                    RETURNING id
                ), segments_seeded AS (
                    INSERT INTO transcript_segments (
                        id, meeting_id, speaker_label, speaker_id, start_time, end_time, content, sequence_order, version
                    )
                    SELECT gen_random_uuid(), m.id, 'Minh', 'minh', i * 4, i * 4 + 3,
                           :topic || '. Cập nhật tiến độ và chốt việc ' || CAST(i AS text), i, 1
                    FROM meetings_seeded AS m CROSS JOIN generate_series(1, :lines) AS i
                    RETURNING id, meeting_id, sequence_order, content, start_time, end_time
                )
                INSERT INTO transcript_chunks (
                    id, meeting_id, chunk_index, speaker_label, start_time, end_time,
                    text, segment_ids, embedding, transcript_revision
                )
                SELECT gen_random_uuid(), meeting_id, (sequence_order - 1) / 10, 'Minh',
                       min(start_time), max(end_time), string_agg(content, ' ' ORDER BY sequence_order),
                       array_agg(id ORDER BY sequence_order), CAST(:vector AS vector), 1
                FROM segments_seeded GROUP BY meeting_id, (sequence_order - 1) / 10
            """), {"topic": topic, "count": count, "lines": lines, "duration": lines * 4,
                   "owner": BENCH_USER, "topic_index": topic_index, "vector": "[" + ",".join(
                       "1" if n == topic_index else "0" for n in range(384)
                   ) + "]"})
        for table in ("meetings", "transcript_segments", "transcript_chunks"):
            await conn.execute(text(f"ANALYZE {table}"))


def stats(samples: list[float]) -> dict[str, float]:
    """Report median and nearest-rank 95th percentile in milliseconds."""
    ordered = sorted(samples)
    return {"p50_ms": round(statistics.median(ordered), 2),
            "p95_ms": round(ordered[math.ceil(len(ordered) * .95) - 1], 2)}


async def benchmark(args: argparse.Namespace) -> int:
    """Measure lexical and hybrid requests and enforce the plan's thresholds."""
    db = urlsplit(args.database_url)
    if db.hostname not in {"localhost", "127.0.0.1", "::1"} or db.path != "/mva_bench":
        raise ValueError("Benchmark is restricted to the mva_bench database on localhost")
    sys.path.insert(0, str(ROOT / "backend-api"))
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    import app.models  # noqa: F401
    from app.core.ephemeral_store import InMemoryEphemeralStore
    from app.services.access_policy import MeetingAccessPolicy
    from app.services.search.service import SearchService

    engine = create_async_engine(args.database_url)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        await seed(engine, args.meetings, args.segments_per_meeting)
        store = InMemoryEphemeralStore()
        modes = {}
        for mode in ("lexical", "hybrid"):
            durations = []
            for index in range(args.queries):
                async with sessions() as session:
                    service = SearchService(session, MeetingAccessPolicy(session), FakeEmbeddingClient(), store)
                    result = await service.search(BENCH_USER, QUERIES[index % len(QUERIES)], "all", mode, 10)
                    durations.append(result.took_ms["total"])
            modes[mode] = stats(durations)
        report = {"meetings": args.meetings, "segments": args.meetings * args.segments_per_meeting,
                  "queries_per_mode": args.queries, **modes}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False))
        return int(modes["lexical"]["p95_ms"] > 300 or modes["hybrid"]["p95_ms"] > 800)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", required=True)
    parser.add_argument("--meetings", type=int, default=1000)
    parser.add_argument("--segments-per-meeting", type=int, default=200)
    parser.add_argument("--queries", type=int, default=200)
    parser.add_argument("--output", type=Path, default=Path(".local-run/meeting-centric/search-benchmark.json"))
    raise SystemExit(asyncio.run(benchmark(parser.parse_args())))
