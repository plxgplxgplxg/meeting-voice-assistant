import shutil
import subprocess
from pathlib import Path

import pytest

from app.core.errors import DomainError, ValidationFailedError
from app.services.audio_normalizer import FfmpegAudioNormalizer
from app.services.audio_probe import FfprobeAudioProbe, UnknownDurationError

needs_ffmpeg = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None,
    reason="ffmpeg is not installed",
)


@pytest.fixture(scope="module")
def chrome_like_webm(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """WebM written as a live stream, like Chrome's MediaRecorder: no duration, no cues."""
    path = tmp_path_factory.mktemp("webm") / "recording.webm"
    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
            "-c:a", "libopus", "-live", "1", "-f", "webm", str(path),
        ],
        check=True,
    )
    return path


@pytest.fixture
def recording(chrome_like_webm: Path, tmp_path: Path) -> Path:
    target = tmp_path / "upload.webm"
    shutil.copy(chrome_like_webm, target)
    return target


@needs_ffmpeg
@pytest.mark.asyncio
async def test_live_stream_webm_has_no_duration_until_it_is_remuxed(recording: Path) -> None:
    probe = FfprobeAudioProbe()

    with pytest.raises(UnknownDurationError) as unreadable:
        await probe.probe(recording)
    assert "webm" in unreadable.value.container

    new_size = await FfmpegAudioNormalizer().normalize(recording, unreadable.value.container)

    assert new_size == recording.stat().st_size
    assert (await probe.probe(recording)).duration_seconds == pytest.approx(3.0, abs=0.1)


@needs_ffmpeg
@pytest.mark.asyncio
async def test_remux_replaces_the_file_without_leaving_temporary_files(recording: Path) -> None:
    await FfmpegAudioNormalizer().normalize(recording, "matroska,webm")

    assert [path.name for path in recording.parent.iterdir()] == ["upload.webm"]


@pytest.mark.asyncio
async def test_other_containers_are_left_untouched(tmp_path: Path) -> None:
    file = tmp_path / "voice.m4a"
    file.write_bytes(b"unchanged")

    assert await FfmpegAudioNormalizer().normalize(file, "mov,mp4,m4a,3gp,3g2,mj2") is None
    assert await FfmpegAudioNormalizer().normalize(file, None) is None
    assert file.read_bytes() == b"unchanged"


@needs_ffmpeg
@pytest.mark.asyncio
async def test_unrepairable_file_is_rejected_and_the_original_is_kept(tmp_path: Path) -> None:
    file = tmp_path / "broken.webm"
    file.write_bytes(b"not a matroska file at all")

    with pytest.raises(ValidationFailedError) as failure:
        await FfmpegAudioNormalizer().normalize(file, "matroska,webm")

    assert failure.value.code == "INVALID_AUDIO_CONTENT"
    assert file.read_bytes() == b"not a matroska file at all"
    assert [path.name for path in tmp_path.iterdir()] == ["broken.webm"]


@pytest.mark.asyncio
async def test_missing_ffmpeg_binary_is_reported_as_a_server_problem(tmp_path: Path) -> None:
    file = tmp_path / "a.webm"
    file.write_bytes(b"x")

    with pytest.raises(DomainError) as failure:
        await FfmpegAudioNormalizer(executable="ffmpeg-does-not-exist").normalize(file, "webm")

    assert failure.value.code == "PROBE_UNAVAILABLE"
