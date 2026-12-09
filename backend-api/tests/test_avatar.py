import io

import pytest
from httpx import AsyncClient
from PIL import Image

from app.services.storage_service import StorageService
from tests.conftest import RegisterUser


@pytest.mark.asyncio
async def test_avatar_upload_replace_and_delete(client: AsyncClient, register_user: RegisterUser, storage: StorageService) -> None:
    """Uploaded avatars are private, replaceable and removed from object storage."""
    account = await register_user("avatar@example.com")
    other = await register_user("other-avatar@example.com")
    image = io.BytesIO()
    Image.new("RGB", (16, 16), "red").save(image, "PNG")
    files = {"file": ("portrait.png", image.getvalue(), "image/png")}
    first = await client.post("/api/v1/users/me/avatar", headers=account.headers, files=files)
    assert first.status_code == 200, first.text
    ref = first.json()["avatar_url"]
    old_key = f"avatars/{account.id}/{ref.split('=')[1]}.png"
    assert await storage.exists(old_key)
    response = await client.get("/api/v1/users/me/avatar", headers=account.headers)
    assert response.status_code == 200 and response.headers["content-type"] == "image/png"
    assert (await client.get("/api/v1/users/me/avatar", headers=other.headers)).status_code == 404
    second = await client.post("/api/v1/users/me/avatar", headers=account.headers, files=files)
    assert second.status_code == 200
    assert not await storage.exists(old_key)
    assert (await client.delete("/api/v1/users/me/avatar", headers=account.headers)).json()["avatar_url"] is None
    assert (await client.get("/api/v1/users/me/avatar", headers=account.headers)).status_code == 404


@pytest.mark.asyncio
async def test_avatar_rejects_invalid_and_large_files(client: AsyncClient, register_user: RegisterUser) -> None:
    """Invalid image contents and oversized uploads never become profile images."""
    account = await register_user("bad-avatar@example.com")
    for data in (b"not an image", b"a" * (5 * 1024 * 1024 + 1)):
        response = await client.post("/api/v1/users/me/avatar", headers=account.headers, files={"file": ("a.png", data, "image/png")})
        assert response.status_code == 422
