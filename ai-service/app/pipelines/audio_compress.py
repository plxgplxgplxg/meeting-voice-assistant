import asyncio
import os
import shutil
import tempfile
from pathlib import Path

import structlog

logger = structlog.get_logger(__name__)

COMPRESS_THRESHOLD_BYTES = 20 * 1024 * 1024
TARGET_SAMPLE_RATE = 16000
TARGET_BITRATE = "32k"
TRANSCODE_TIMEOUT_SECONDS = 180.0


async def compress_for_upload(audio_path: str) -> str | None:
    """Transcode a large recording to a small mono MP3 suitable for speech recognition.

    Speech recognition does not benefit from high bitrates, while uploading a
    100+ MB file over a slow uplink exceeds the request time budget and fails the job.

    Args:
        audio_path: Local filesystem path of the original recording.

    Returns:
        Path of a temporary compressed file the caller must delete, or ``None`` when the
        original should be uploaded as is (small file, ffmpeg missing, or transcode failed
        or did not shrink the file).
    """
    if os.path.getsize(audio_path) < COMPRESS_THRESHOLD_BYTES:
        return None
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        logger.warning("audio_compress_skipped", reason="ffmpeg_not_found")
        return None

    handle, output_path = tempfile.mkstemp(suffix=".mp3", prefix="asr-upload-")
    os.close(handle)
    process = await asyncio.create_subprocess_exec(
        ffmpeg, "-y", "-v", "error", "-i", audio_path, "-vn", "-ac", "1",
        "-ar", str(TARGET_SAMPLE_RATE), "-b:a", TARGET_BITRATE, output_path,
        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
    )
    try:
        _, stderr = await asyncio.wait_for(process.communicate(), TRANSCODE_TIMEOUT_SECONDS)
    except TimeoutError:
        process.kill()
        await process.wait()
        discard(output_path)
        logger.warning("audio_compress_failed", reason="timeout")
        return None

    original_size = os.path.getsize(audio_path)
    compressed_size = os.path.getsize(output_path)
    if process.returncode != 0 or compressed_size == 0 or compressed_size >= original_size:
        discard(output_path)
        logger.warning(
            "audio_compress_failed", returncode=process.returncode,
            stderr=stderr.decode(errors="replace")[:300],
        )
        return None
    logger.info("audio_compressed", original_bytes=original_size, compressed_bytes=compressed_size)
    return output_path


def discard(path: str | Path) -> None:
    """Remove a temporary file, ignoring one that is already gone."""
    Path(path).unlink(missing_ok=True)
