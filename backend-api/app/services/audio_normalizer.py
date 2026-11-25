import asyncio
import contextlib
import os
from pathlib import Path
from typing import Protocol

from app.core.errors import DomainError, ValidationFailedError

NORMALIZE_TIMEOUT_SECONDS = 120.0
MATROSKA_CONTAINER_MARKERS = ("matroska", "webm")


class AudioNormalizer(Protocol):
    """Seam for repairing recordings whose headers lack a duration."""

    async def normalize(self, path: Path, container: str | None) -> int | None:
        """Rewrite a recording in place so its headers carry a duration and seek index.

        Args:
            path: Absolute path of the recording; replaced atomically on success.
            container: ffprobe container name of the file.

        Returns:
            The new size in bytes when the file was rewritten, or None when this
            normalizer does not handle the container and left the file untouched.

        Raises:
            ValidationFailedError: If the file cannot be remuxed.
        """
        ...


class FfmpegAudioNormalizer:
    """Remuxes browser-recorded WebM with ``ffmpeg -c copy``.

    Chrome writes ``MediaRecorder`` output as a live stream: no duration and no cues, so
    ffprobe reports nothing and players cannot seek. A stream-copy remux fixes both
    without decoding or re-encoding, so there is no quality loss.
    """

    def __init__(
        self, executable: str = "ffmpeg", timeout_seconds: float = NORMALIZE_TIMEOUT_SECONDS
    ) -> None:
        """Initialize the adapter.

        Args:
            executable: ffmpeg binary name or path.
            timeout_seconds: Upper bound for one remux.
        """
        self.executable = executable
        self.timeout_seconds = timeout_seconds

    async def normalize(self, path: Path, container: str | None) -> int | None:
        if not container or not any(marker in container for marker in MATROSKA_CONTAINER_MARKERS):
            return None

        temporary = path.with_name(f".{path.name}.normalizing")
        command = [
            self.executable,
            "-nostdin", "-v", "error", "-y",
            "-i", str(path),
            "-c", "copy",
            "-cues_to_front", "1",
            "-f", "webm",
            str(temporary),
        ]
        try:
            await self._run(command)
            os.replace(temporary, path)
        finally:
            with contextlib.suppress(FileNotFoundError):
                temporary.unlink()
        return path.stat().st_size

    async def _run(self, command: list[str]) -> None:
        try:
            process = await asyncio.create_subprocess_exec(
                *command, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE
            )
        except FileNotFoundError as exc:
            raise DomainError(
                "ffmpeg is not installed.", code="PROBE_UNAVAILABLE", status_code=500
            ) from exc

        try:
            _, stderr = await asyncio.wait_for(process.communicate(), self.timeout_seconds)
        except TimeoutError as exc:
            process.kill()
            await process.wait()
            raise ValidationFailedError(
                "Repairing the recording timed out.", code="INVALID_AUDIO_CONTENT"
            ) from exc

        if process.returncode != 0:
            detail = stderr.decode(errors="replace").strip().splitlines()[-1:] or ["unknown error"]
            raise ValidationFailedError(
                f"The recording could not be repaired: {detail[0]}", code="INVALID_AUDIO_CONTENT"
            )
