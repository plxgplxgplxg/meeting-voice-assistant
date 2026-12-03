"""Benchmark a local streaming ASR model on a recording against a reference transcript.

Reports word error rate, real-time factor and the per-chunk processing time that adds to the
model's own chunk latency. The reference is a JSON file with ``segments[].content`` (or ``text``).

Usage:
    PYTHONPATH=ai-service .venv/bin/python scripts/asr_bench.py --audio a.mp3 \
        --reference data/fixtures/haveasip117/golden_raw.json \
        --encoder E --decoder D --joiner J --tokens T [--decoding greedy_search] [--threads 2]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np

CHUNK_SECONDS = 0.1
SAMPLE_RATE = 16000


def decode_audio(path: Path) -> np.ndarray:
    """Decode any audio file to mono float32 at 16 kHz with ffmpeg.

    Args:
        path: Audio file.

    Returns:
        Samples in ``[-1, 1]``.
    """
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def normalize(text: str) -> list[str]:
    """Lower-case, strip punctuation and split into syllable words.

    Args:
        text: Raw transcript text.

    Returns:
        Words in order.
    """
    text = unicodedata.normalize("NFC", text).lower()
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return text.split()


def word_error_rate(reference: list[str], hypothesis: list[str]) -> float:
    """Word error rate by Levenshtein distance.

    Args:
        reference: Reference words.
        hypothesis: Recognised words.

    Returns:
        ``(substitutions + deletions + insertions) / len(reference)``.
    """
    previous = list(range(len(hypothesis) + 1))
    for i, ref_word in enumerate(reference, start=1):
        current = [i] + [0] * len(hypothesis)
        for j, hyp_word in enumerate(hypothesis, start=1):
            cost = 0 if ref_word == hyp_word else 1
            current[j] = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
        previous = current
    return previous[-1] / max(len(reference), 1)


def load_reference(path: Path) -> str:
    """Join the reference transcript into one string.

    Args:
        path: JSON file with ``segments`` entries carrying ``content`` or ``text``.

    Returns:
        The reference text.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    return " ".join(s.get("content") or s.get("text") or "" for s in data["segments"])


def main() -> int:
    """Run the benchmark and print a JSON report.

    Returns:
        Process exit code.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    for name in ("encoder", "decoder", "joiner", "tokens"):
        parser.add_argument(f"--{name}", required=True)
    parser.add_argument("--decoding", default="greedy_search")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--label", default="model")
    parser.add_argument("--seconds", type=float, default=0, help="limit the audio length, 0 for all")
    args = parser.parse_args()

    from app.live_asr.sherpa import SherpaAsrEngine

    engine = SherpaAsrEngine(
        args.encoder, args.decoder, args.joiner, args.tokens, args.threads, args.decoding
    )
    audio = decode_audio(args.audio)
    if args.seconds:
        audio = audio[: int(args.seconds * SAMPLE_RATE)]
    stream = engine.new_stream()
    step = int(CHUNK_SECONDS * SAMPLE_RATE)
    chunk_times: list[float] = []
    finals: list[str] = []
    started = time.perf_counter()
    for offset in range(0, len(audio), step):
        tick = time.perf_counter()
        for update in stream.accept(audio[offset : offset + step]):
            if update.kind == "final":
                finals.append(update.text)
        chunk_times.append(time.perf_counter() - tick)
    finals.extend(update.text for update in stream.finish())
    elapsed = time.perf_counter() - started
    duration = len(audio) / SAMPLE_RATE
    reference = normalize(load_reference(args.reference))
    if args.seconds:
        reference = reference[: int(len(reference) * duration / max(duration, 1))]
    hypothesis = normalize(" ".join(finals))
    report = {
        "label": args.label,
        "audio_seconds": round(duration, 1),
        "decode_seconds": round(elapsed, 1),
        "rtf": round(elapsed / duration, 3),
        "chunk_ms": int(CHUNK_SECONDS * 1000),
        "chunk_proc_p50_ms": round(float(np.percentile(chunk_times, 50)) * 1000, 1),
        "chunk_proc_p95_ms": round(float(np.percentile(chunk_times, 95)) * 1000, 1),
        "chunk_proc_max_ms": round(max(chunk_times) * 1000, 1),
        "wer": round(word_error_rate(reference, hypothesis), 4),
        "reference_words": len(reference),
        "hypothesis_words": len(hypothesis),
        "sentences": len(finals),
        "sample": " ".join(finals)[:300],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
