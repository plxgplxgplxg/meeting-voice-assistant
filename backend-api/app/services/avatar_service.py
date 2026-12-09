import io
import re
import uuid

import anyio.to_thread
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.errors import ValidationFailedError
from app.models.user import UserModel
from app.services.storage_service import StorageService

MAX_AVATAR_BYTES = 5 * 1024 * 1024
AVATAR_PATTERN = re.compile(r"^/users/me/avatar\?v=([0-9a-f]{32})$")


def avatar_key(user: UserModel) -> str | None:
    """Resolve the user's managed avatar reference to its private object key."""
    match = AVATAR_PATTERN.fullmatch(user.avatar_url or "")
    return f"avatars/{user.id}/{match.group(1)}.png" if match else None


def normalize_avatar(data: bytes) -> bytes:
    """Validate and normalize an uploaded image, discarding metadata and animation."""
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"} or image.width * image.height > 20_000_000:
                raise ValueError("Unsupported image")
            image = ImageOps.exif_transpose(image).convert("RGB")
            image.thumbnail((512, 512))
            output = io.BytesIO()
            image.save(output, format="PNG", optimize=True)
            return output.getvalue()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ValidationFailedError("Invalid image. Use JPEG, PNG or WebP.", code="INVALID_AVATAR") from exc


async def save_avatar(user: UserModel, storage: StorageService, data: bytes) -> str:
    """Validate and store a private avatar and return its versioned reference."""
    if not data or len(data) > MAX_AVATAR_BYTES:
        raise ValidationFailedError("Avatar must be at most 5 MB.", code="INVALID_AVATAR")
    normalized = await anyio.to_thread.run_sync(normalize_avatar, data)
    version = uuid.uuid4().hex
    await storage.save_bytes(f"avatars/{user.id}/{version}.png", normalized)
    return f"/users/me/avatar?v={version}"
