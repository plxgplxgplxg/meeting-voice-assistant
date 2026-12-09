"""Render the scripted meeting with OpenAI text-to-speech and write audio plus exact ground truth.

Usage:
    .venv/bin/python scripts/benchmark/make_tts_meeting.py --env .env.development --out data/benchmark/tts_meeting

Outputs ``meeting.wav`` (24 kHz mono), ``meeting.mp3`` and ``truth.json`` with the start/end of every
utterance on the mixed timeline. Utterances flagged ``overlap`` start before the previous one ends.
"""

from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import httpx
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from meeting_script import MEETING, SPEAKER_VOICES  # noqa: E402

TTS_URL = "https://api.openai.com/v1/audio/speech"
TTS_MODEL = "tts-1-hd"
SAMPLE_RATE = 24_000
GAP_RANGE = (0.25, 0.8)
OVERLAP_SECONDS = 0.45


def read_env_value(path: Path, key: str) -> str:
    """Read one value from a dotenv file without exporting the file.

    Args:
        path: Dotenv file.
        key: Variable name.

    Returns:
        The value.

    Raises:
        KeyError: If the key is absent or empty.
    """
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(f"{key}="):
            value = line.split("=", 1)[1].strip().strip('"').strip("'")
            if value:
                return value
    raise KeyError(key)


def synthesize(client: httpx.Client, api_key: str, voice: str, text: str) -> np.ndarray:
    """Render one utterance.

    Args:
        client: HTTP client.
        api_key: OpenAI key.
        voice: Voice name.
        text: Utterance text.

    Returns:
        Float32 mono samples at ``SAMPLE_RATE``.

    Raises:
        httpx.HTTPStatusError: On a non-2xx response.
    """
    response = client.post(
        TTS_URL,
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": TTS_MODEL, "voice": voice, "input": text, "response_format": "pcm"},
    )
    response.raise_for_status()
    return np.frombuffer(response.content, dtype="<i2").astype(np.float32) / 32768.0


def trim_silence(samples: np.ndarray, margin: float = 0.04, frame: float = 0.01, relative: float = 0.03) -> np.ndarray:
    """Cut the leading and trailing silence that TTS adds, so the timeline holds only speech.

    Args:
        samples: Mono float samples at ``SAMPLE_RATE``.
        margin: Seconds kept around the voiced region.
        frame: Analysis frame length in seconds.
        relative: Frame RMS threshold as a fraction of the loudest frame.

    Returns:
        The trimmed samples.
    """
    size = int(frame * SAMPLE_RATE)
    count = len(samples) // size
    rms = np.sqrt((samples[: count * size].reshape(count, size) ** 2).mean(axis=1))
    voiced = np.where(rms > relative * rms.max())[0]
    if len(voiced) == 0:
        return samples
    lo = max(0, int((voiced[0] * frame - margin) * SAMPLE_RATE))
    hi = min(len(samples), int(((voiced[-1] + 1) * frame + margin) * SAMPLE_RATE))
    return samples[lo:hi]


def cached_synthesis(client: httpx.Client, api_key: str, voice: str, text: str, cache: Path) -> np.ndarray:
    """Return the cached utterance audio or render and cache it (re-runs do not re-bill the API)."""
    if cache.exists():
        return np.load(cache)
    samples = synthesize(client, api_key, voice, text)
    np.save(cache, samples)
    return samples


def build(env: Path, out: Path, seed: int) -> dict[str, Any]:
    """Synthesize every utterance and mix the timeline.

    Args:
        env: Dotenv file holding ``OPENAI_API_KEY``.
        out: Output directory.
        seed: Seed for the gap lengths.

    Returns:
        The truth document written to ``truth.json``.
    """
    api_key = read_env_value(env, "OPENAI_API_KEY")
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    (out / "utterances").mkdir(exist_ok=True)
    timeline = np.zeros(SAMPLE_RATE * 60 * 40, dtype=np.float32)
    cursor = 0.0
    previous_end = 0.0
    items: list[dict[str, Any]] = []
    with httpx.Client(timeout=120) as client:
        for utterance in MEETING:
            samples = trim_silence(
                cached_synthesis(
                    client, api_key, SPEAKER_VOICES[utterance.speaker], utterance.text, out / "utterances" / f"{utterance.tag}.npy"
                )
            )
            duration = len(samples) / SAMPLE_RATE
            if utterance.overlap:
                start = max(0.0, previous_end - OVERLAP_SECONDS)
            else:
                start = previous_end + rng.uniform(*GAP_RANGE)
            offset = int(start * SAMPLE_RATE)
            timeline[offset : offset + len(samples)] += samples
            previous_end = start + duration
            cursor = max(cursor, previous_end)
            items.append(
                {
                    "tag": utterance.tag,
                    "speaker": utterance.speaker,
                    "text": utterance.text,
                    "start": round(start, 3),
                    "end": round(previous_end, 3),
                    "overlap": utterance.overlap,
                }
            )
            print(f"{utterance.tag:8s} {start:7.1f}-{previous_end:7.1f}", flush=True)
    total = int((cursor + 1.0) * SAMPLE_RATE)
    mixed = np.clip(timeline[:total], -1.0, 1.0)
    pcm = (mixed * 32767).astype("<i2")
    wav_path = out / "meeting.wav"
    with wave.open(str(wav_path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(pcm.tobytes())
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", "96k", str(out / "meeting.mp3")],
        check=True,
    )
    truth = {"duration": round(total / SAMPLE_RATE, 3), "model": TTS_MODEL, "voices": SPEAKER_VOICES, "utterances": items}
    (out / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding="utf-8")
    return truth


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env", type=Path, default=Path(".env.development"))
    parser.add_argument("--out", type=Path, default=Path("data/benchmark/tts_meeting"))
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    truth = build(args.env, args.out, args.seed)
    chars = sum(len(u["text"]) for u in truth["utterances"])
    print(f"duration {truth['duration']:.1f}s, {len(truth['utterances'])} utterances, {chars} characters")


if __name__ == "__main__":
    main()
