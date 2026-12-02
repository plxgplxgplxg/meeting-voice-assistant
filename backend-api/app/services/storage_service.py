import io
import os
import shutil
import tempfile
import uuid
from pathlib import Path, PurePosixPath

import anyio.to_thread
from fastapi import UploadFile
from minio import Minio
from minio.error import S3Error

from app.core.config import settings
from app.core.errors import ValidationFailedError

CHUNK_SIZE = 1024 * 1024


class StorageService:
    """Persist recordings and artifacts in MinIO, with a local test backend."""

    def __init__(self, root_dir: str | None = None, max_upload_mb: int | None = None) -> None:
        """Initialize storage.

        Args:
            root_dir: Test-only local backend root. Omit to use MinIO.
            max_upload_mb: Upload size limit in MiB.
        """
        self.root = Path(root_dir).resolve() if root_dir else None
        if self.root is not None:
            self.root.mkdir(parents=True, exist_ok=True)
        self.temp_root = Path(settings.storage_root).resolve()
        self.temp_root.mkdir(parents=True, exist_ok=True)
        self.max_upload_bytes = (max_upload_mb or settings.max_upload_mb) * 1024 * 1024
        self.bucket = settings.minio_bucket
        self.client = (
            None
            if self.root is not None
            else Minio(
                settings.minio_endpoint,
                access_key=settings.minio_access_key,
                secret_key=settings.minio_secret_key,
                secure=settings.minio_secure,
            )
        )

    def validate_key(self, key: str) -> str:
        """Validate a relative object key.

        Args:
            key: Candidate object key.

        Returns:
            Normalized POSIX key.

        Raises:
            ValidationFailedError: If the key escapes object storage.
        """
        path = PurePosixPath(key)
        if not key or path.is_absolute() or ".." in path.parts or str(path) in {".", ""}:
            raise ValidationFailedError("Invalid storage key.", code="INVALID_STORAGE_KEY")
        return path.as_posix()

    def resolve(self, key: str) -> Path:
        """Resolve a key for filesystem-backed tests only.

        Args:
            key: Candidate object key.

        Returns:
            Local fixture path.

        Raises:
            ValidationFailedError: If the key is unsafe or MinIO storage is active.
        """
        if self.root is None:
            raise ValidationFailedError("Object storage keys cannot be resolved to permanent paths.")
        return self.root / self.validate_key(key)

    async def exists(self, key: str) -> bool:
        """Return whether an object exists."""
        key = self.validate_key(key)
        if self.root is not None:
            return (self.root / key).is_file()
        try:
            await anyio.to_thread.run_sync(self._stat, key)
            return True
        except S3Error as exc:
            if exc.code in {"NoSuchKey", "NoSuchObject", "NoSuchBucket"}:
                return False
            raise

    async def save_upload(
        self,
        meeting_id: uuid.UUID,
        audio_file_id: uuid.UUID,
        extension: str,
        file: UploadFile,
    ) -> tuple[str, int]:
        """Stream an upload to MinIO after enforcing its size limit."""
        key = self.validate_key(f"{meeting_id}/{audio_file_id}{extension}")
        path, total = await self._write_temp(file)
        try:
            await self.upload_file(key, path)
        finally:
            self.delete_temp(path)
        return key, total

    async def save_bytes(self, key: str, data: bytes) -> int:
        """Store generated artifact bytes."""
        key = self.validate_key(key)
        if self.root is not None:
            path = self.root / key
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        else:
            await anyio.to_thread.run_sync(self._put_bytes, key, data)
        return len(data)

    async def read_head(self, key: str, size: int = 64) -> bytes:
        """Read a small object prefix for file validation."""
        key = self.validate_key(key)
        if self.root is not None:
            with (self.root / key).open("rb") as handle:
                return handle.read(size)
        return await anyio.to_thread.run_sync(self._head, key, size)

    async def read_bytes(self, key: str) -> bytes:
        """Read a complete small artifact."""
        path = await self.download_to_temp(key)
        try:
            return path.read_bytes()
        finally:
            self.delete_temp(path)

    async def download_to_temp(self, key: str) -> Path:
        """Materialize an object locally; caller must later call ``delete_temp``."""
        key = self.validate_key(key)
        if self.root is not None:
            return self.root / key
        descriptor, value = tempfile.mkstemp(dir=self.temp_root, suffix=Path(key).suffix)
        os.close(descriptor)
        path = Path(value)
        try:
            await anyio.to_thread.run_sync(self._download, key, path)
            return path
        except BaseException:
            self.delete_temp(path)
            raise

    async def upload_file(self, key: str, path: Path) -> None:
        """Upload a local file to an object key."""
        key = self.validate_key(key)
        if self.root is not None:
            target = self.root / key
            target.parent.mkdir(parents=True, exist_ok=True)
            if path != target:
                shutil.copyfile(path, target)
            return
        await anyio.to_thread.run_sync(self._upload, key, path)

    async def delete(self, key: str) -> None:
        """Delete an object, ignoring objects that do not exist."""
        key = self.validate_key(key)
        if self.root is not None:
            (self.root / key).unlink(missing_ok=True)
            return
        try:
            await anyio.to_thread.run_sync(self.client.remove_object, self.bucket, key)
        except S3Error as exc:
            if exc.code not in {"NoSuchKey", "NoSuchObject", "NoSuchBucket"}:
                raise

    def delete_temp(self, path: Path) -> None:
        """Delete a transient file without deleting local test storage."""
        if self.root is None:
            path.unlink(missing_ok=True)

    async def _write_temp(self, file: UploadFile) -> tuple[Path, int]:
        descriptor, value = tempfile.mkstemp(dir=self.temp_root)
        path, total = Path(value), 0
        try:
            with os.fdopen(descriptor, "wb") as output:
                while chunk := await file.read(CHUNK_SIZE):
                    total += len(chunk)
                    if total > self.max_upload_bytes:
                        raise ValidationFailedError(
                            f"File exceeds the {self.max_upload_bytes // (1024 * 1024)} MB upload limit.",
                            code="UPLOAD_TOO_LARGE",
                            status_code=413,
                        )
                    output.write(chunk)
            return path, total
        except BaseException:
            path.unlink(missing_ok=True)
            raise

    def _ensure_bucket(self) -> None:
        assert self.client is not None
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    def _upload(self, key: str, path: Path) -> None:
        assert self.client is not None
        self._ensure_bucket()
        self.client.fput_object(self.bucket, key, str(path))

    def _put_bytes(self, key: str, data: bytes) -> None:
        assert self.client is not None
        self._ensure_bucket()
        self.client.put_object(self.bucket, key, io.BytesIO(data), len(data))

    def _stat(self, key: str) -> None:
        assert self.client is not None
        self.client.stat_object(self.bucket, key)

    def _download(self, key: str, path: Path) -> None:
        assert self.client is not None
        self.client.fget_object(self.bucket, key, str(path))

    def _head(self, key: str, size: int) -> bytes:
        assert self.client is not None
        response = self.client.get_object(self.bucket, key, offset=0, length=size)
        try:
            return response.read(size)
        finally:
            response.close()
            response.release_conn()
