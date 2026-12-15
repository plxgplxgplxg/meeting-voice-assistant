import os
import shutil
import subprocess

import pytest

from app.pipelines import audio_compress
from app.pipelines.audio_compress import compress_for_upload


@pytest.mark.asyncio
async def test_small_file_is_not_compressed(tmp_path):
    small = tmp_path / "small.mp3"
    small.write_bytes(b"x" * 1024)
    assert await compress_for_upload(str(small)) is None


@pytest.mark.asyncio
async def test_missing_ffmpeg_falls_back_to_original(tmp_path, monkeypatch):
    big = tmp_path / "big.mp3"
    big.write_bytes(b"x" * 1024)
    monkeypatch.setattr(audio_compress, "COMPRESS_THRESHOLD_BYTES", 1)
    monkeypatch.setattr(audio_compress.shutil, "which", lambda _: None)
    assert await compress_for_upload(str(big)) is None


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
@pytest.mark.asyncio
async def test_large_recording_is_shrunk(tmp_path, monkeypatch):
    source = tmp_path / "source.mp3"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=20",
         "-ac", "2", "-b:a", "320k", str(source)],
        check=True,
    )
    monkeypatch.setattr(audio_compress, "COMPRESS_THRESHOLD_BYTES", 1)
    output = await compress_for_upload(str(source))
    assert output is not None
    try:
        assert os.path.getsize(output) < os.path.getsize(source)
    finally:
        audio_compress.discard(output)


@pytest.mark.asyncio
async def test_corrupt_input_falls_back(tmp_path, monkeypatch):
    broken = tmp_path / "broken.mp3"
    broken.write_bytes(b"not audio" * 100)
    monkeypatch.setattr(audio_compress, "COMPRESS_THRESHOLD_BYTES", 1)
    assert await compress_for_upload(str(broken)) is None
