"""Download a streaming ASR model from Hugging Face and verify every file's SHA-256.

The model files are untrusted data: they are written into their own directory, never executed,
and each file is checked against the digest Hugging Face publishes for it before it is kept.

Usage:
    python scripts/download_asr_model.py PRESET DEST_ROOT
    python scripts/download_asr_model.py --list
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

HF = "https://huggingface.co"
CHUNK_BYTES = 1024 * 1024


@dataclass(frozen=True)
class Preset:
    """One downloadable model variant.

    Attributes:
        repo: Hugging Face repository id.
        patterns: Glob patterns (relative to the repository root) of the files to fetch.
        description: Short human description.
    """

    repo: str
    patterns: tuple[str, ...]
    description: str


PRESETS: dict[str, Preset] = {
    "vietnote-int8": Preset(
        "Kaisye/VietNote-Zipformer-78M-Streaming",
        ("streaming/int8/*", "LICENSE", "NOTICE"),
        "78M Zipformer transducer, streaming, int8 (about 87 MB)",
    ),
    "vietnote-fp32": Preset(
        "Kaisye/VietNote-Zipformer-78M-Streaming",
        ("streaming/fp32/*", "LICENSE", "NOTICE"),
        "78M Zipformer transducer, streaming, fp32 (about 287 MB)",
    ),
    "hynt-30m": Preset(
        "hynt/Zipformer-30M-RNNT-Streaming-6000h",
        ("*chunk-32-left-128.fp16.onnx", "bpe.model", "config.json", "README.md"),
        "30M Zipformer RNNT, streaming chunk 32, fp16 (about 51 MB)",
    ),
}


def list_files(repo: str) -> list[dict]:
    """Return the repository file listing with LFS digests.

    Args:
        repo: Hugging Face repository id.

    Returns:
        One dict per file with ``path``, ``size`` and optional ``lfs.oid``.
    """
    with urllib.request.urlopen(f"{HF}/api/models/{repo}/tree/main?recursive=1", timeout=60) as response:
        entries = json.load(response)
    return [entry for entry in entries if entry["type"] == "file"]


def sha256_of(path: Path) -> str:
    """Compute the SHA-256 of a file.

    Args:
        path: File to hash.

    Returns:
        Lowercase hex digest.
    """
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(repo: str, entry: dict, target: Path) -> None:
    """Download one file and verify its digest when Hugging Face publishes one.

    Args:
        repo: Hugging Face repository id.
        entry: File entry from :func:`list_files`.
        target: Destination path.

    Raises:
        RuntimeError: If the downloaded file does not match the published SHA-256.
    """
    expected = (entry.get("lfs") or {}).get("oid")
    if target.exists() and expected and sha256_of(target) == expected:
        print(f"ok (cached) {entry['path']}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    url = f"{HF}/{repo}/resolve/main/{entry['path']}"
    with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as out:
        while chunk := response.read(CHUNK_BYTES):
            out.write(chunk)
    if expected and sha256_of(partial) != expected:
        partial.unlink()
        raise RuntimeError(f"SHA-256 mismatch for {entry['path']}")
    partial.replace(target)
    print(f"ok {entry['path']} ({target.stat().st_size / 1e6:.1f} MB)")


def main(argv: list[str]) -> int:
    """Entry point.

    Args:
        argv: Command-line arguments without the program name.

    Returns:
        Process exit code.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preset", nargs="?", choices=sorted(PRESETS))
    parser.add_argument("dest_root", nargs="?", type=Path)
    parser.add_argument("--list", action="store_true", help="show the presets and exit")
    args = parser.parse_args(argv)
    if args.list or not args.preset or not args.dest_root:
        for name, preset in PRESETS.items():
            print(f"{name}: {preset.repo} - {preset.description}")
        return 0 if args.list else 2
    preset = PRESETS[args.preset]
    dest = args.dest_root / args.preset
    entries = [
        entry
        for entry in list_files(preset.repo)
        if any(fnmatch.fnmatch(entry["path"], pattern) for pattern in preset.patterns)
    ]
    if not entries:
        print("no files matched", file=sys.stderr)
        return 1
    for entry in entries:
        fetch(preset.repo, entry, dest / entry["path"])
    print(f"model ready in {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
