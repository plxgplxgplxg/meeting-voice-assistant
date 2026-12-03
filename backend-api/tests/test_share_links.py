import uuid
from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.security import hash_share_token
from app.models.share_link import MeetingShareLinkModel
from tests.conftest import MakeMeeting, RegisterUser


async def issue(
    client: AsyncClient, meeting_id: uuid.UUID, headers: dict[str, str], permission: str, **params: int
) -> dict:
    query = "&".join([f"permission={permission}", *(f"{k}={v}" for k, v in params.items())])
    response = await client.post(f"/api/v1/meetings/{meeting_id}/share?{query}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


async def can_view(client: AsyncClient, meeting_id: uuid.UUID, token: str) -> bool:
    response = await client.get(f"/api/v1/meetings/{meeting_id}?share={token}")
    return response.status_code == 200


async def can_edit(client: AsyncClient, meeting_id: uuid.UUID, token: str) -> bool:
    response = await client.patch(
        f"/api/v1/meetings/{meeting_id}?share={token}", json={"title": "Renamed by guest"}
    )
    return response.status_code == 200


@pytest.mark.asyncio
async def test_creator_issues_a_link_with_token_and_url(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    """TC-SHR-01: the creator gets a token and a url for the requested permission."""
    owner = await register_user("owner@example.com")
    meeting = await make_meeting(owner.id)

    link = await issue(client, meeting.id, owner.headers, "viewer")

    assert link["share_permission"] == "viewer"
    assert link["share_url"] == f"/meetings/{meeting.id}?share={link['share_token']}"
    assert link["expires_at"] is None
    assert await can_view(client, meeting.id, link["share_token"])


@pytest.mark.asyncio
async def test_unknown_permission_is_rejected(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    """TC-SHR-03."""
    owner = await register_user("owner@example.com")
    meeting = await make_meeting(owner.id)

    response = await client.post(
        f"/api/v1/meetings/{meeting.id}/share?permission=owner", headers=owner.headers
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_issuing_an_editor_link_does_not_upgrade_existing_viewer_links(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    """TC-SHR-06, UAT-SHR-05: each link keeps the permission it was issued with."""
    owner = await register_user("owner@example.com")
    meeting = await make_meeting(owner.id)

    viewer_link = await issue(client, meeting.id, owner.headers, "viewer")
    editor_link = await issue(client, meeting.id, owner.headers, "editor")

    assert viewer_link["share_token"] != editor_link["share_token"]
    assert await can_view(client, meeting.id, viewer_link["share_token"])
    assert not await can_edit(client, meeting.id, viewer_link["share_token"])
    assert await can_edit(client, meeting.id, editor_link["share_token"])


@pytest.mark.asyncio
async def test_share_header_enforces_viewer_and_editor_permissions(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    """Header-based share access preserves the link's permissions without a URL token."""
    owner = await register_user("header-owner@example.com")
    meeting = await make_meeting(owner.id)
    viewer = await issue(client, meeting.id, owner.headers, "viewer")
    editor = await issue(client, meeting.id, owner.headers, "editor")
    url = f"/api/v1/meetings/{meeting.id}"
    view_headers = {"X-Meeting-Share": viewer["share_token"]}
    edit_headers = {"X-Meeting-Share": editor["share_token"]}
    assert (await client.get(url, headers=view_headers)).status_code == 200
    assert (await client.patch(url, headers=view_headers, json={"title": "Denied"})).status_code == 403
    assert (await client.patch(url, headers=edit_headers, json={"title": "Edited"})).status_code == 200


@pytest.mark.asyncio
async def test_only_the_token_hash_is_stored(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting, db_session: AsyncSession
) -> None:
    owner = await register_user("owner@example.com")
    meeting = await make_meeting(owner.id)

    link = await issue(client, meeting.id, owner.headers, "viewer")

    stored = (await db_session.scalars(select(MeetingShareLinkModel))).one()
    assert stored.token_hash == hash_share_token(link["share_token"])
    assert link["share_token"] not in stored.token_hash
    assert str(stored.id) == link["id"]


@pytest.mark.asyncio
async def test_a_token_only_opens_the_meeting_it_was_issued_for(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    owner = await register_user("owner@example.com")
    first = await make_meeting(owner.id)
    second = await make_meeting(owner.id)

    link = await issue(client, first.id, owner.headers, "viewer")

    assert await can_view(client, first.id, link["share_token"])
    assert not await can_view(client, second.id, link["share_token"])


@pytest.mark.asyncio
async def test_expired_links_stop_working(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting, db_session: AsyncSession
) -> None:
    owner = await register_user("owner@example.com")
    meeting = await make_meeting(owner.id)
    link = await issue(client, meeting.id, owner.headers, "viewer", expires_in_days=7)
    assert link["expires_at"] is not None
    assert await can_view(client, meeting.id, link["share_token"])

    stored = (await db_session.scalars(select(MeetingShareLinkModel))).one()
    stored.expires_at = utc_now() - timedelta(seconds=1)
    await db_session.flush()

    assert not await can_view(client, meeting.id, link["share_token"])


@pytest.mark.asyncio
@pytest.mark.parametrize("days", [0, 366])
async def test_expiry_outside_the_allowed_range_is_rejected(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting, days: int
) -> None:
    owner = await register_user("owner@example.com")
    meeting = await make_meeting(owner.id)
    response = await client.post(
        f"/api/v1/meetings/{meeting.id}/share?permission=viewer&expires_in_days={days}",
        headers=owner.headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_revoking_one_link_leaves_the_others_working(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    owner = await register_user("owner@example.com")
    meeting = await make_meeting(owner.id)
    revoked = await issue(client, meeting.id, owner.headers, "viewer")
    kept = await issue(client, meeting.id, owner.headers, "viewer")

    first = await client.delete(
        f"/api/v1/meetings/{meeting.id}/share-links/{revoked['id']}", headers=owner.headers
    )
    again = await client.delete(
        f"/api/v1/meetings/{meeting.id}/share-links/{revoked['id']}", headers=owner.headers
    )

    assert first.status_code == 204 and again.status_code == 204
    assert not await can_view(client, meeting.id, revoked["share_token"])
    assert await can_view(client, meeting.id, kept["share_token"])


@pytest.mark.asyncio
async def test_listing_shows_links_without_their_tokens(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    owner = await register_user("owner@example.com")
    meeting = await make_meeting(owner.id)
    viewer = await issue(client, meeting.id, owner.headers, "viewer")
    editor = await issue(client, meeting.id, owner.headers, "editor")
    await client.delete(
        f"/api/v1/meetings/{meeting.id}/share-links/{viewer['id']}", headers=owner.headers
    )

    response = await client.get(f"/api/v1/meetings/{meeting.id}/share-links", headers=owner.headers)

    assert response.status_code == 200
    links = {item["id"]: item for item in response.json()}
    assert set(links) == {viewer["id"], editor["id"]}
    assert links[viewer["id"]]["revoked_at"] is not None
    assert links[editor["id"]]["revoked_at"] is None
    assert all("share_token" not in item and "token_hash" not in item for item in links.values())


@pytest.mark.asyncio
async def test_only_the_creator_manages_links(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    owner = await register_user("owner@example.com")
    stranger = await register_user("stranger@example.com")
    meeting = await make_meeting(owner.id)
    link = await issue(client, meeting.id, owner.headers, "editor")

    listed = await client.get(f"/api/v1/meetings/{meeting.id}/share-links", headers=stranger.headers)
    revoked = await client.delete(
        f"/api/v1/meetings/{meeting.id}/share-links/{link['id']}", headers=stranger.headers
    )
    guest_issue = await client.post(
        f"/api/v1/meetings/{meeting.id}/share?permission=viewer&share={link['share_token']}"
    )

    assert listed.status_code == 403 and revoked.status_code == 403
    assert guest_issue.status_code in {401, 403}
    assert await can_edit(client, meeting.id, link["share_token"])


@pytest.mark.asyncio
async def test_revoking_an_unknown_or_foreign_link_is_not_found(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    owner = await register_user("owner@example.com")
    mine = await make_meeting(owner.id)
    other = await make_meeting(owner.id)
    foreign = await issue(client, other.id, owner.headers, "viewer")

    unknown = await client.delete(
        f"/api/v1/meetings/{mine.id}/share-links/{uuid.uuid4()}", headers=owner.headers
    )
    cross = await client.delete(
        f"/api/v1/meetings/{mine.id}/share-links/{foreign['id']}", headers=owner.headers
    )

    assert unknown.status_code == 404 and cross.status_code == 404
    assert unknown.json()["error"]["code"] == "SHARE_LINK_NOT_FOUND"
    assert await can_view(client, other.id, foreign["share_token"])


@pytest.mark.asyncio
async def test_meeting_payload_never_exposes_share_secrets(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting
) -> None:
    owner = await register_user("owner@example.com")
    meeting = await make_meeting(owner.id)
    link = await issue(client, meeting.id, owner.headers, "editor")

    response = await client.get(f"/api/v1/meetings/{meeting.id}", headers=owner.headers)

    assert "share_token" not in response.json() and "share_permission" not in response.json()
    assert link["share_token"] not in response.text
