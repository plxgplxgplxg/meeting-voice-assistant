import os
import tempfile
from pathlib import Path, PurePosixPath

import anyio.to_thread
from minio import Minio

from app.core.config import ai_settings
from app.core.errors import AudioNotFoundError, InvalidStorageKeyError


class MinioStorage:
    """Download MinIO objects into short-lived files for audio providers."""

    def __init__(self) -> None:
        """Create a MinIO client for this AI service process."""
        self.client = Minio(
            ai_settings.minio_endpoint,
            access_key=ai_settings.minio_access_key,
            secret_key=ai_settings.minio_secret_key,
            secure=ai_settings.minio_secure,
        )

    async def download(self, key: str) -> Path:
        """Download an object to a temporary file.

        Args:
            key: Relative MinIO object key.

        Returns:
            Local temporary path for immediate processing.

        Raises:
            InvalidStorageKeyError: If key is unsafe.
            AudioNotFoundError: If the object does not exist.
        """
        safe_key = self._validate_key(key)
        if ai_settings.use_mock_engine:
            path = (Path(ai_settings.storage_root).resolve() / safe_key).resolve()
            if not path.is_file():
                raise AudioNotFoundError("Audio file not found in storage.")
            return path
        descriptor, value = tempfile.mkstemp(dir=ai_settings.storage_root, suffix=Path(safe_key).suffix)
        os.close(descriptor)
        path = Path(value)
        try:
            await anyio.to_thread.run_sync(
                self.client.fget_object, ai_settings.minio_bucket, safe_key, str(path)
            )
            return path
        except Exception as exc:
            path.unlink(missing_ok=True)
            raise AudioNotFoundError("Audio file not found in MinIO.") from exc

    def delete_temp(self, path: Path) -> None:
        """Delete a MinIO download while preserving mock test files."""
        if not ai_settings.use_mock_engine:
            path.unlink(missing_ok=True)

    @staticmethod
    def _validate_key(key: str) -> str:
        path = PurePosixPath(key)
        if not key or path.is_absolute() or ".." in path.parts or str(path) in {".", ""}:
            raise InvalidStorageKeyError("Invalid storage key.")
        return path.as_posix()
