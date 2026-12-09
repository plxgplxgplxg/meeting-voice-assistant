"""Export the segments the product would store for a raw Gladia result (turn-merged), as JSON.

Usage:
    PYTHONPATH=ai-service .venv/bin/python scripts/benchmark/export_segments.py RAW.json OUT.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval_asr_diarization import product_segments  # noqa: E402


def main() -> None:
    """Command-line entry point."""
    raw = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    segments = [
        {"index": i, "speaker": s["speaker"], "start": s["start"], "end": s["end"], "text": s["text"]}
        for i, s in enumerate(product_segments(raw))
    ]
    Path(sys.argv[2]).write_text(json.dumps(segments, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(segments)} segments")


if __name__ == "__main__":
    main()
