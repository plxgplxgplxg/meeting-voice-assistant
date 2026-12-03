import pytest
from httpx import AsyncClient

from app.api.deps import get_live_encoder
from app.main import app as fastapi_app
from tests.conftest import RegisterUser
from tests.test_live_recording import FakeEncoder


@pytest.fixture(autouse=True)
def fake_encoder() -> FakeEncoder:
    encoder = FakeEncoder()
    fastapi_app.dependency_overrides[get_live_encoder] = lambda: encoder
    return encoder


@pytest.mark.asyncio
async def test_start_list_and_finish_an_empty_recording(client: AsyncClient, register_user: RegisterUser) -> None:
    owner = await register_user("rec@example.com")
    started = await client.post("/api/v1/live/sessions", json={"title": "Họp"}, headers=owner.headers)
    assert started.status_code == 201
    meeting_id = started.json()["meeting_id"]
    assert started.json()["status"] == "active"

    listed = await client.get("/api/v1/live/sessions", headers=owner.headers)
    assert [s["meeting_id"] for s in listed.json()] == [meeting_id]
    assert (await client.get(f"/api/v1/meetings/{meeting_id}", headers=owner.headers)).json()["status"] == "recording"

    finished = await client.post(f"/api/v1/meetings/{meeting_id}/live:finalize", headers=owner.headers)
    assert finished.status_code == 200 and finished.json()["discarded"] is True
    assert (await client.get("/api/v1/live/sessions", headers=owner.headers)).json() == []


@pytest.mark.asyncio
async def test_other_users_cannot_finish_or_see_a_recording(client: AsyncClient, register_user: RegisterUser) -> None:
    owner = await register_user("a@example.com")
    stranger = await register_user("b@example.com")
    meeting_id = (await client.post("/api/v1/live/sessions", json={}, headers=owner.headers)).json()["meeting_id"]
    recording = await client.get(f"/api/v1/meetings/{meeting_id}", headers=owner.headers)
    assert recording.json()["title"] == "Bản ghi âm trực tiếp"

    assert (await client.post(f"/api/v1/meetings/{meeting_id}/live:finalize", headers=stranger.headers)).status_code in (403, 404)
    assert (await client.get("/api/v1/live/sessions", headers=stranger.headers)).json() == []
    assert (await client.post("/api/v1/live/sessions", json={})).status_code == 401


@pytest.mark.asyncio
async def test_draft_transcript_endpoint_requires_view_access(client: AsyncClient, register_user: RegisterUser) -> None:
    owner = await register_user("c@example.com")
    stranger = await register_user("d@example.com")
    meeting_id = (await client.post("/api/v1/live/sessions", json={}, headers=owner.headers)).json()["meeting_id"]
    assert (await client.get(f"/api/v1/meetings/{meeting_id}/draft-transcript", headers=owner.headers)).json() == []
    assert (await client.get(f"/api/v1/meetings/{meeting_id}/draft-transcript", headers=stranger.headers)).status_code in (403, 404)
