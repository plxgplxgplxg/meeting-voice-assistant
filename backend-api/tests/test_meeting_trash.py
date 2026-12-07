import uuid
from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.models.audio_file import AudioFileModel
from app.models.meeting import MeetingModel
from app.services.meeting_trash_service import TRASH_RETENTION, MeetingTrashService
from app.services.storage_service import StorageService
from tests.conftest import MakeMeeting, RegisterUser


def ids(*meetings: MeetingModel) -> dict[str, list[str]]:
    return {"meeting_ids": [str(meeting.id) for meeting in meetings]}


@pytest.mark.asyncio
async def test_trash_hides_meeting_and_restore_brings_it_back(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    """A trashed meeting leaves the list, shows in the trash and returns on restore."""
    owner = await register_user("trash-a@example.com")
    keep = await make_meeting(owner.id, title="Keep")
    gone = await make_meeting(owner.id, title="Gone")

    moved = await client.post("/api/v1/meetings/trash", headers=owner.headers, json=ids(gone))
    assert moved.json() == {"affected": 1}

    listing = await client.get("/api/v1/meetings", headers=owner.headers)
    assert [m["id"] for m in listing.json()] == [str(keep.id)]
    assert (await client.get(f"/api/v1/meetings/{gone.id}", headers=owner.headers)).status_code == 404

    trash = (await client.get("/api/v1/meetings/deleted", headers=owner.headers)).json()
    assert [t["id"] for t in trash] == [str(gone.id)]
    assert trash[0]["title"] == "Gone"
    assert trash[0]["purge_at"] > trash[0]["deleted_at"]

    restored = await client.post("/api/v1/meetings/restore", headers=owner.headers, json=ids(gone))
    assert restored.json() == {"affected": 1}
    assert (await client.get("/api/v1/meetings/deleted", headers=owner.headers)).json() == []
    assert (await client.get(f"/api/v1/meetings/{gone.id}", headers=owner.headers)).status_code == 200


@pytest.mark.asyncio
async def test_single_delete_endpoint_uses_the_trash(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    """DELETE on one meeting moves it to the trash instead of erasing it."""
    owner = await register_user("trash-b@example.com")
    meeting = await make_meeting(owner.id)

    response = await client.delete(f"/api/v1/meetings/{meeting.id}", headers=owner.headers)
    assert response.status_code in (200, 204)

    trash = (await client.get("/api/v1/meetings/deleted", headers=owner.headers)).json()
    assert [t["id"] for t in trash] == [str(meeting.id)]


@pytest.mark.asyncio
async def test_other_users_cannot_trash_restore_or_purge(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    """Only the creator manages a meeting's trash lifecycle."""
    owner = await register_user("trash-c@example.com")
    intruder = await register_user("trash-d@example.com")
    meeting = await make_meeting(owner.id)

    refused = await client.post("/api/v1/meetings/trash", headers=intruder.headers, json=ids(meeting))
    assert refused.json() == {"affected": 0}

    await client.post("/api/v1/meetings/trash", headers=owner.headers, json=ids(meeting))
    assert (await client.get("/api/v1/meetings/deleted", headers=intruder.headers)).json() == []
    for action in ("restore", "purge"):
        response = await client.post(
            f"/api/v1/meetings/{action}", headers=intruder.headers, json=ids(meeting)
        )
        assert response.json() == {"affected": 0}
    assert len((await client.get("/api/v1/meetings/deleted", headers=owner.headers)).json()) == 1


@pytest.mark.asyncio
async def test_purge_requires_trash_and_removes_files(
    client: AsyncClient,
    register_user: RegisterUser,
    make_meeting: MakeMeeting,
    db_session: AsyncSession,
    storage: StorageService,
) -> None:
    """Meetings must be trashed before a permanent delete, which also removes the recording."""
    owner = await register_user("trash-e@example.com")
    meeting = await make_meeting(owner.id)
    key = f"audio/{meeting.id}/rec.wav"
    await storage.save_bytes(key, b"audio")
    db_session.add(
        AudioFileModel(
            meeting_id=meeting.id,
            file_name="rec.wav",
            storage_key=key,
            file_size_bytes=5,
            mime_type="audio/wav",
        )
    )
    await db_session.flush()

    direct = await client.post("/api/v1/meetings/purge", headers=owner.headers, json=ids(meeting))
    assert direct.json() == {"affected": 0}

    await client.post("/api/v1/meetings/trash", headers=owner.headers, json=ids(meeting))
    purged = await client.post("/api/v1/meetings/purge", headers=owner.headers, json=ids(meeting))
    assert purged.json() == {"affected": 1}

    assert (await client.get("/api/v1/meetings/deleted", headers=owner.headers)).json() == []
    assert await db_session.get(MeetingModel, meeting.id) is None
    assert not await storage.exists(key)


@pytest.mark.asyncio
async def test_expired_trash_is_hidden_and_purged(
    client: AsyncClient,
    register_user: RegisterUser,
    make_meeting: MakeMeeting,
    db_session: AsyncSession,
    storage: StorageService,
) -> None:
    """After 30 days a trashed meeting can no longer be restored and the sweep deletes it."""
    owner = await register_user("trash-f@example.com")
    old = await make_meeting(owner.id, title="Old")
    fresh = await make_meeting(owner.id, title="Fresh")
    old.is_deleted = True
    old.deleted_at = utc_now() - TRASH_RETENTION - timedelta(days=1)
    fresh.is_deleted = True
    fresh.deleted_at = utc_now() - timedelta(days=2)
    await db_session.flush()

    trash = (await client.get("/api/v1/meetings/deleted", headers=owner.headers)).json()
    assert [t["id"] for t in trash] == [str(fresh.id)]

    removed = await MeetingTrashService(db_session, storage).purge_expired()
    assert removed == 1
    assert await db_session.get(MeetingModel, old.id) is None
    assert await db_session.get(MeetingModel, fresh.id) is not None


@pytest.mark.asyncio
async def test_batch_requests_are_validated(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """Empty id lists and unauthenticated calls are rejected."""
    owner = await register_user("trash-g@example.com")
    assert (
        await client.post("/api/v1/meetings/trash", headers=owner.headers, json={"meeting_ids": []})
    ).status_code == 422
    assert (
        await client.post("/api/v1/meetings/trash", json={"meeting_ids": [str(uuid.uuid4())]})
    ).status_code == 401
