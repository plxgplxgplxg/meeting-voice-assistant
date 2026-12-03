from pathlib import Path

import pytest
from minio.error import S3Error

from app.core.config import ai_settings
from app.core.errors import AudioNotFoundError, StorageUnavailableError
from app.storage import MinioStorage


@pytest.mark.asyncio
async def test_mock_storage_falls_back_to_minio_and_cleans_temporary_download(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(ai_settings, "audio_pipeline_engine", "mock")
    monkeypatch.setattr(ai_settings, "storage_root", str(tmp_path))
    storage = MinioStorage()

    def download(bucket: str, key: str, target: str) -> None:
        assert key == "recordings/test.wav"
        Path(target).write_bytes(b"mock audio")

    monkeypatch.setattr(storage.client, "fget_object", download)
    result = await storage.download("recordings/test.wav")
    assert result.read_bytes() == b"mock audio"
    MinioStorage().delete_temp(result)
    assert not result.exists()


@pytest.mark.asyncio
async def test_mock_storage_preserves_existing_local_fixture(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(ai_settings, "audio_pipeline_engine", "mock")
    monkeypatch.setattr(ai_settings, "storage_root", str(tmp_path))
    fixture = tmp_path / "fixture.wav"
    fixture.write_bytes(b"fixture")
    result = await MinioStorage().download("fixture.wav")
    MinioStorage().delete_temp(result)
    assert result == fixture and fixture.exists()


def _s3_error(code: str) -> S3Error:
    return S3Error(code, code, "/meeting-files/key", "req", "host", None)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_missing_object_is_reported_as_audio_not_found(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(ai_settings, "storage_root", str(tmp_path))
    storage = MinioStorage()

    def missing(bucket: str, key: str, target: str) -> None:
        raise _s3_error("NoSuchKey")

    monkeypatch.setattr(storage.client, "fget_object", missing)
    with pytest.raises(AudioNotFoundError):
        await storage.download("recordings/gone.wav")


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [_s3_error("RequestTimeTooSkewed"), ConnectionError("refused")])
async def test_storage_failure_is_retryable_not_audio_not_found(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, failure: Exception
) -> None:
    monkeypatch.setattr(ai_settings, "storage_root", str(tmp_path))
    storage = MinioStorage()

    def broken(bucket: str, key: str, target: str) -> None:
        raise failure

    monkeypatch.setattr(storage.client, "fget_object", broken)
    with pytest.raises(StorageUnavailableError) as raised:
        await storage.download("recordings/present.wav")
    assert raised.value.status_code == 503
    assert not list((tmp_path / ".ai-downloads").iterdir())
