"""Transcribe audio files with the product's Gladia pipeline and keep the raw responses.

Usage:
    .venv/bin/python scripts/benchmark/run_gladia.py --env .env.development --out data/benchmark/gladia a.wav b.mp3

Each input produces ``<out>/<stem>.json`` holding the raw Gladia result. Files with an existing result are
skipped, so an interrupted run resumes without paying for the same audio twice.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "ai-service"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.pipelines.gladia import GladiaAudioPipeline  # noqa: E402

from make_tts_meeting import read_env_value  # noqa: E402

POLL_SECONDS = 4.0
TIMEOUT_SECONDS = 900.0


async def transcribe(pipeline: GladiaAudioPipeline, path: Path, out: Path, language: str, max_speakers: int) -> None:
    """Transcribe one file and write the raw result.

    Args:
        pipeline: Product Gladia adapter (same request parameters as production).
        path: Audio file.
        out: Output directory.
        language: Spoken language code.
        max_speakers: Upper bound of the speaker count hint.

    Raises:
        TimeoutError: If Gladia does not finish within ``TIMEOUT_SECONDS``.
        RuntimeError: If Gladia reports an error.
    """
    target = out / f"{path.stem}.json"
    if target.exists():
        return
    job_id = await pipeline.submit(str(path), language=language, min_speakers=1, max_speakers=max_speakers)
    url = f"{pipeline.base_url}/v2/pre-recorded/{job_id}"
    waited = 0.0
    async with httpx.AsyncClient(timeout=60) as client:
        while waited < TIMEOUT_SECONDS:
            response = await client.get(url, headers=pipeline.headers)
            response.raise_for_status()
            data = response.json()
            if data.get("status") == "done":
                target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                return
            if data.get("status") == "error":
                raise RuntimeError(f"{path.name}: {data.get('error')}")
            await asyncio.sleep(POLL_SECONDS)
            waited += POLL_SECONDS
    raise TimeoutError(path.name)


async def main_async(args: argparse.Namespace) -> None:
    """Run all files with bounded concurrency."""
    args.out.mkdir(parents=True, exist_ok=True)
    pipeline = GladiaAudioPipeline(
        api_key=read_env_value(args.env, "GLADIA_API_KEY"),
        base_url=read_env_value(args.env, "GLADIA_BASE_URL"),
    )
    semaphore = asyncio.Semaphore(args.concurrency)
    failures: list[str] = []

    async def one(path: Path) -> None:
        async with semaphore:
            for attempt in range(3):
                try:
                    await transcribe(pipeline, path, args.out, args.language, args.max_speakers)
                    print(f"done {path.name}", flush=True)
                    return
                except Exception as exc:  # noqa: BLE001 - report and retry the file
                    print(f"retry {path.name} ({attempt + 1}): {type(exc).__name__} {exc}", flush=True)
                    await asyncio.sleep(5 * (attempt + 1))
            failures.append(path.name)

    await asyncio.gather(*(one(path) for path in args.files))
    if failures:
        print("failed:", ", ".join(failures))
        raise SystemExit(1)


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--env", type=Path, default=Path(".env.development"))
    parser.add_argument("--out", type=Path, default=Path("data/benchmark/gladia"))
    parser.add_argument("--language", default="vi")
    parser.add_argument("--max-speakers", type=int, default=6)
    parser.add_argument("--concurrency", type=int, default=3)
    asyncio.run(main_async(parser.parse_args()))


if __name__ == "__main__":
    main()
