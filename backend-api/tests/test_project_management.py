import re

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.summary import ActionItemModel
from tests.conftest import MakeMeeting, RecordingMailer, RegisterUser


async def new_project(client: AsyncClient, owner_headers: dict[str, str], name: str = "Dự án") -> str:
    response = await client.post("/api/v1/projects", headers=owner_headers, json={"name": name})
    assert response.status_code == 201
    return response.json()["id"]


@pytest.mark.asyncio
async def test_inviting_a_registered_person_adds_them_at_once(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """An address with an account becomes a member immediately and no invitation is created."""
    owner = await register_user("inv-owner@example.com")
    friend = await register_user("inv-friend@example.com")
    project_id = await new_project(client, owner.headers)

    response = await client.post(
        f"/api/v1/projects/{project_id}/invitations",
        headers=owner.headers,
        json={"email": friend.email, "role": "editor"},
    )
    body = response.json()
    assert (
        response.status_code == 201
        and body["invitation"] is None
        and body["added_member"]["role"] == "editor"
    )
    assert (await client.get(f"/api/v1/projects/{project_id}", headers=friend.headers)).status_code == 200


@pytest.mark.asyncio
async def test_email_invitation_is_accepted_only_by_the_invited_address(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer
) -> None:
    """An unregistered address gets an emailed token that works once, for that address only."""
    owner = await register_user("mail-owner@example.com")
    project_id = await new_project(client, owner.headers)
    created = await client.post(
        f"/api/v1/projects/{project_id}/invitations",
        headers=owner.headers,
        json={"email": "Newcomer@Example.com", "role": "viewer"},
    )
    assert created.json()["invitation"]["status"] == "pending"
    token = re.search(r"invitation=([\w-]+)", mailer.sent[0][2]).group(1)  # type: ignore[union-attr]
    assert mailer.sent[0][0] == "newcomer@example.com"

    intruder = await register_user("intruder@example.com")
    refused = await client.post("/api/v1/projects/join", headers=intruder.headers, json={"token": token})
    assert refused.status_code == 403 and refused.json()["error"]["code"] == "INVITATION_EMAIL_MISMATCH"

    newcomer = await register_user("newcomer@example.com")
    joined = await client.post("/api/v1/projects/join", headers=newcomer.headers, json={"token": token})
    assert joined.status_code == 200 and joined.json()["role"] == "viewer"
    again = await client.post("/api/v1/projects/join", headers=newcomer.headers, json={"token": token})
    assert again.status_code == 404
    assert (
        await client.get(f"/api/v1/projects/{project_id}/invitations", headers=owner.headers)
    ).json() == []


@pytest.mark.asyncio
async def test_pending_invitations_can_be_listed_and_revoked(
    client: AsyncClient, register_user: RegisterUser, mailer: RecordingMailer
) -> None:
    """Owners see pending invitations and a revoked one can no longer be accepted."""
    owner = await register_user("rv-owner@example.com")
    project_id = await new_project(client, owner.headers)
    await client.post(
        f"/api/v1/projects/{project_id}/invitations",
        headers=owner.headers,
        json={"email": "later@example.com"},
    )
    token = re.search(r"invitation=([\w-]+)", mailer.sent[0][2]).group(1)  # type: ignore[union-attr]
    pending = (await client.get(f"/api/v1/projects/{project_id}/invitations", headers=owner.headers)).json()
    assert [p["email"] for p in pending] == ["later@example.com"]

    revoked = await client.delete(
        f"/api/v1/projects/{project_id}/invitations/{pending[0]['id']}", headers=owner.headers
    )
    assert revoked.status_code == 204
    later = await register_user("later@example.com")
    assert (
        await client.post("/api/v1/projects/join", headers=later.headers, json={"token": token})
    ).status_code == 404


@pytest.mark.asyncio
async def test_viewers_cannot_invite(client: AsyncClient, register_user: RegisterUser) -> None:
    """Only owners and editors may invite."""
    owner = await register_user("v-owner@example.com")
    viewer = await register_user("v-viewer@example.com")
    project_id = await new_project(client, owner.headers)
    await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=owner.headers,
        json={"email": viewer.email, "role": "viewer"},
    )
    response = await client.post(
        f"/api/v1/projects/{project_id}/invitations", headers=viewer.headers, json={"email": "x@example.com"}
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_invite_link_lifecycle(client: AsyncClient, register_user: RegisterUser) -> None:
    """A link joins people with its role until switched off or replaced."""
    owner = await register_user("link-owner@example.com")
    guest = await register_user("link-guest@example.com")
    project_id = await new_project(client, owner.headers)
    url = f"/api/v1/projects/{project_id}/invite-link"

    assert (await client.get(url, headers=owner.headers)).json() == {
        "enabled": False,
        "role": "viewer",
        "token": None,
    }
    assert (await client.get(url, headers=guest.headers)).status_code == 403

    enabled = (
        await client.patch(url, headers=owner.headers, json={"enabled": True, "role": "editor"})
    ).json()
    token = enabled["token"]
    assert enabled["enabled"] is True and token
    joined = await client.post("/api/v1/projects/join-by-link", headers=guest.headers, json={"token": token})
    assert joined.json()["role"] == "editor"

    renewed = (await client.patch(url, headers=owner.headers, json={"regenerate": True})).json()["token"]
    assert renewed != token
    other = await register_user("link-other@example.com")
    assert (
        await client.post("/api/v1/projects/join-by-link", headers=other.headers, json={"token": token})
    ).status_code == 404

    await client.patch(url, headers=owner.headers, json={"enabled": False})
    assert (
        await client.post("/api/v1/projects/join-by-link", headers=other.headers, json={"token": renewed})
    ).status_code == 404


@pytest.mark.asyncio
async def test_activity_feed_records_changes_and_is_members_only(
    client: AsyncClient, register_user: RegisterUser
) -> None:
    """Members read the feed, newest first; outsiders cannot."""
    owner = await register_user("feed-owner@example.com")
    outsider = await register_user("feed-outsider@example.com")
    friend = await register_user("feed-friend@example.com")
    project_id = await new_project(client, owner.headers)
    await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=owner.headers,
        json={"email": friend.email, "role": "viewer"},
    )
    feed = (await client.get(f"/api/v1/projects/{project_id}/activities", headers=friend.headers)).json()
    assert [entry["action"] for entry in feed] == ["member_added", "project_created"]
    assert feed[0]["actor_name"] == "Test Person"
    assert (
        await client.get(f"/api/v1/projects/{project_id}/activities", headers=outsider.headers)
    ).status_code == 403


@pytest.mark.asyncio
async def test_trash_restore_and_purge(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    """Deleting hides a project and its meetings from members; restoring brings both back."""
    owner = await register_user("trash-owner@example.com")
    viewer = await register_user("trash-viewer@example.com")
    meeting = await make_meeting(owner.id, title="Họp tuần")
    project_id = await new_project(client, owner.headers)
    await client.post(f"/api/v1/projects/{project_id}/meetings/{meeting.id}", headers=owner.headers)
    await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=owner.headers,
        json={"email": viewer.email, "role": "viewer"},
    )
    assert (await client.get(f"/api/v1/meetings/{meeting.id}", headers=viewer.headers)).status_code == 200

    assert (await client.delete(f"/api/v1/projects/{project_id}", headers=owner.headers)).status_code == 204
    assert (await client.get("/api/v1/projects", headers=owner.headers)).json() == []
    assert (await client.get(f"/api/v1/projects/{project_id}", headers=owner.headers)).status_code == 404
    assert (await client.get(f"/api/v1/meetings/{meeting.id}", headers=viewer.headers)).status_code in (
        403,
        404,
    )
    trash = (await client.get("/api/v1/projects/deleted", headers=owner.headers)).json()
    assert [t["id"] for t in trash] == [project_id]

    assert (
        await client.post(f"/api/v1/projects/{project_id}/restore", headers=viewer.headers)
    ).status_code == 403
    assert (
        await client.post(f"/api/v1/projects/{project_id}/restore", headers=owner.headers)
    ).status_code == 200
    assert (await client.get(f"/api/v1/meetings/{meeting.id}", headers=viewer.headers)).status_code == 200

    assert (
        await client.delete(f"/api/v1/projects/{project_id}/permanent", headers=owner.headers)
    ).status_code == 404
    await client.delete(f"/api/v1/projects/{project_id}", headers=owner.headers)
    assert (
        await client.delete(f"/api/v1/projects/{project_id}/permanent", headers=owner.headers)
    ).status_code == 204
    assert (await client.get("/api/v1/projects/deleted", headers=owner.headers)).json() == []


@pytest.mark.asyncio
async def test_transfer_ownership_and_leave(client: AsyncClient, register_user: RegisterUser) -> None:
    """Ownership moves to a member, the old owner becomes an editor and may leave; owners cannot."""
    owner = await register_user("tr-owner@example.com")
    heir = await register_user("tr-heir@example.com")
    project_id = await new_project(client, owner.headers)
    await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=owner.headers,
        json={"email": heir.email, "role": "editor"},
    )
    assert (
        await client.post(f"/api/v1/projects/{project_id}/leave", headers=owner.headers)
    ).status_code == 409
    stranger = await register_user("tr-stranger@example.com")
    bad = await client.post(
        f"/api/v1/projects/{project_id}/transfer", headers=owner.headers, json={"user_id": str(stranger.id)}
    )
    assert bad.status_code == 404

    done = await client.post(
        f"/api/v1/projects/{project_id}/transfer", headers=owner.headers, json={"user_id": str(heir.id)}
    )
    assert done.status_code == 204
    detail = (await client.get(f"/api/v1/projects/{project_id}", headers=heir.headers)).json()
    assert detail["my_role"] == "owner" and detail["project"]["owner_id"] == str(heir.id)
    assert (
        await client.post(f"/api/v1/projects/{project_id}/leave", headers=owner.headers)
    ).status_code == 204
    assert (await client.get(f"/api/v1/projects/{project_id}", headers=owner.headers)).status_code == 403


@pytest.mark.asyncio
async def test_duplicate_copies_editable_meetings_but_not_members(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    """The copy belongs to the caller, carries their editable meetings and nobody else."""
    owner = await register_user("dup-owner@example.com")
    friend = await register_user("dup-friend@example.com")
    meeting = await make_meeting(owner.id)
    project_id = await new_project(client, owner.headers, "Gốc")
    await client.post(f"/api/v1/projects/{project_id}/meetings/{meeting.id}", headers=owner.headers)
    await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=owner.headers,
        json={"email": friend.email, "role": "editor"},
    )
    copied = await client.post(f"/api/v1/projects/{project_id}/duplicate", headers=owner.headers)
    assert copied.status_code == 201 and copied.json()["name"] == "Gốc (copy)"
    detail = (await client.get(f"/api/v1/projects/{copied.json()['id']}", headers=owner.headers)).json()
    assert len(detail["members"]) == 1 and [m["id"] for m in detail["meetings"]] == [str(meeting.id)]


@pytest.mark.asyncio
async def test_unlink_meeting_and_project_action_items(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting, db_session: AsyncSession
) -> None:
    """Action items of linked meetings roll up into the project; unlinking removes them."""
    owner = await register_user("ai-owner@example.com")
    meeting = await make_meeting(owner.id)
    db_session.add(
        ActionItemModel(meeting_id=meeting.id, description="Gửi báo cáo", assignee="Linh", source="user")
    )
    await db_session.flush()
    project_id = await new_project(client, owner.headers)
    await client.post(f"/api/v1/projects/{project_id}/meetings/{meeting.id}", headers=owner.headers)

    items = (await client.get(f"/api/v1/projects/{project_id}/action-items", headers=owner.headers)).json()
    assert [i["description"] for i in items] == ["Gửi báo cáo"]

    gone = await client.delete(f"/api/v1/projects/{project_id}/meetings/{meeting.id}", headers=owner.headers)
    assert gone.status_code == 204
    assert (
        await client.get(f"/api/v1/projects/{project_id}/action-items", headers=owner.headers)
    ).json() == []
    assert (
        await client.delete(f"/api/v1/projects/{project_id}/meetings/{meeting.id}", headers=owner.headers)
    ).status_code == 404
