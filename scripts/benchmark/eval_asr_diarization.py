"""Score Gladia on the scripted TTS meeting (WER, CER, DER) and on the FLEURS subset (WER).

Usage:
    PYTHONPATH=ai-service .venv/bin/python scripts/benchmark/eval_asr_diarization.py \
        --tts data/benchmark/tts_meeting --gladia-tts data/benchmark/gladia_tts \
        --fleurs data/benchmark/fleurs --gladia-fleurs data/benchmark/gladia_fleurs \
        --out docs/05-testing/benchmark/results-asr.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "ai-service"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.core.config import ai_settings  # noqa: E402
from app.pipelines.gladia import GladiaAudioPipeline  # noqa: E402
from app.pipelines.turns import merge_adjacent_turns  # noqa: E402

from metrics import (  # noqa: E402
    ErrorRate,
    bootstrap_interval,
    char_error,
    diarization_error,
    word_error,
)


def product_segments(raw: dict[str, Any]) -> list[dict[str, Any]]:
    """Segments exactly as the product stores them (Gladia utterances merged into turns)."""
    pipeline = GladiaAudioPipeline(api_key="unused", base_url="http://unused")
    return merge_adjacent_turns(
        pipeline.parse_utterances_to_segments(raw),
        ai_settings.transcript_merge_gap_seconds,
        ai_settings.transcript_merge_max_turn_seconds,
        ai_settings.transcript_merge_max_turn_chars,
        ai_settings.transcript_merge_soft_turn_seconds,
    )


def score_tts(truth_dir: Path, gladia_dir: Path) -> dict[str, Any]:
    """WER, CER and DER of the product transcript against the scripted meeting.

    Args:
        truth_dir: Directory with ``truth.json``.
        gladia_dir: Directory with the raw Gladia result ``meeting.json``.

    Returns:
        Metrics ready for serialization.
    """
    truth = json.loads((truth_dir / "truth.json").read_text(encoding="utf-8"))
    raw = json.loads((gladia_dir / "meeting.json").read_text(encoding="utf-8"))
    segments = product_segments(raw)
    reference_text = " ".join(u["text"] for u in sorted(truth["utterances"], key=lambda u: u["start"]))
    hypothesis_text = " ".join(s["text"] for s in sorted(segments, key=lambda s: s["start"]))
    wer = word_error(reference_text, hypothesis_text)
    cer = char_error(reference_text, hypothesis_text)

    reference = [(u["speaker"], u["start"], u["end"]) for u in truth["utterances"]]
    hypothesis = [(s["speaker"], s["start"], s["end"]) for s in segments]
    horizon = truth["duration"]
    strict = diarization_error(reference, hypothesis, collar=0.0, horizon=horizon)
    nist = diarization_error(reference, hypothesis, collar=0.25, horizon=horizon)
    overlap_seconds = _overlap_seconds(reference)
    speech_seconds = sum(e - s for _, s, e in reference)
    words = [w for u in raw["result"]["transcription"]["utterances"] for w in u["words"]]
    per_speaker: dict[str, ErrorRate] = {}
    for u in truth["utterances"]:
        hyp = " ".join(w["word"] for w in words if u["start"] - 0.15 <= w["start"] < u["end"] + 0.05)
        per_speaker[u["speaker"]] = per_speaker.get(u["speaker"], ErrorRate(0, 0, 0, 0)) + word_error(u["text"], hyp)
    return {
        "per_speaker_wer": {k: v.rate for k, v in sorted(per_speaker.items())},
        "duration_s": truth["duration"],
        "utterances": len(truth["utterances"]),
        "reference_words": wer.reference_length,
        "wer": wer.rate,
        "wer_substitutions": wer.substitutions,
        "wer_deletions": wer.deletions,
        "wer_insertions": wer.insertions,
        "cer": cer.rate,
        "speakers_true": len({s for s, _, _ in reference}),
        "speakers_detected": len({s for s, _, _ in hypothesis}),
        "segments_product": len(segments),
        "overlap_seconds": overlap_seconds,
        "speech_seconds": speech_seconds,
        "der_collar_0.25": nist.der,
        "der_collar_0.25_missed": nist.missed / nist.total,
        "der_collar_0.25_false_alarm": nist.false_alarm / nist.total,
        "der_collar_0.25_confusion": nist.confusion / nist.total,
        "der_no_collar": strict.der,
        "speaker_mapping": nist.mapping,
    }


def _overlap_seconds(reference: list[tuple[str, float, float]]) -> float:
    total = 0.0
    ordered = sorted(reference, key=lambda r: r[1])
    for i, (_, _, end) in enumerate(ordered):
        for _, start_next, end_next in ordered[i + 1 :]:
            if start_next >= end:
                break
            total += min(end, end_next) - start_next
    return total


def score_fleurs(fleurs_dir: Path, gladia_dir: Path) -> dict[str, Any]:
    """Corpus WER of the product transcript on FLEURS utterances.

    Args:
        fleurs_dir: Directory with ``manifest.json`` (list of ``{id, text}``).
        gladia_dir: Directory with one raw Gladia result per utterance id.

    Returns:
        Metrics ready for serialization, including a bootstrap confidence interval.
    """
    manifest = json.loads((fleurs_dir / "manifest.json").read_text(encoding="utf-8"))
    total_wer = ErrorRate(0, 0, 0, 0)
    total_cer = ErrorRate(0, 0, 0, 0)
    per_utterance: list[dict[str, Any]] = []
    for item in manifest:
        path = gladia_dir / f"{item['id']}.json"
        if not path.exists():
            continue
        segments = product_segments(json.loads(path.read_text(encoding="utf-8")))
        hypothesis = " ".join(s["text"] for s in sorted(segments, key=lambda s: s["start"]))
        wer = word_error(item["text"], hypothesis)
        total_wer += wer
        total_cer += char_error(item["text"], hypothesis)
        per_utterance.append({"id": item["id"], "wer": wer.rate, "errors": wer.substitutions + wer.deletions + wer.insertions, "words": wer.reference_length, "hyp": hypothesis, "ref": item["text"]})
    # Bootstrap over utterances, weighting by length through the ratio of sums.
    import numpy as np

    rng = np.random.default_rng(0)
    errors = np.array([u["errors"] for u in per_utterance], dtype=float)
    words = np.array([u["words"] for u in per_utterance], dtype=float)
    ratios = []
    for _ in range(2000):
        pick = rng.integers(0, len(errors), len(errors))
        ratios.append(errors[pick].sum() / words[pick].sum())
    low, high = float(np.percentile(ratios, 2.5)), float(np.percentile(ratios, 97.5))
    return {
        "utterances": len(per_utterance),
        "reference_words": total_wer.reference_length,
        "wer": total_wer.rate,
        "wer_ci95": [low, high],
        "wer_substitutions": total_wer.substitutions,
        "wer_deletions": total_wer.deletions,
        "wer_insertions": total_wer.insertions,
        "cer": total_cer.rate,
        "worst": sorted(per_utterance, key=lambda u: -u["errors"])[:5],
        "median_utterance_wer": float(np.median([u["wer"] for u in per_utterance])),
    }


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tts", type=Path)
    parser.add_argument("--gladia-tts", type=Path, nargs="+", help="one directory per independent Gladia run")
    parser.add_argument("--fleurs", type=Path)
    parser.add_argument("--gladia-fleurs", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result: dict[str, Any] = {}
    if args.tts and args.gladia_tts:
        runs = [score_tts(args.tts, directory) for directory in args.gladia_tts]
        numeric = [k for k, v in runs[0].items() if isinstance(v, float)]
        result["tts_meeting"] = {
            "runs": runs,
            "mean": {k: sum(r[k] for r in runs) / len(runs) for k in numeric},
            "min": {k: min(r[k] for r in runs) for k in numeric},
            "max": {k: max(r[k] for r in runs) for k in numeric},
        }
    if args.fleurs and args.gladia_fleurs:
        result["fleurs"] = score_fleurs(args.fleurs, args.gladia_fleurs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str)[:3500])


if __name__ == "__main__":
    main()
