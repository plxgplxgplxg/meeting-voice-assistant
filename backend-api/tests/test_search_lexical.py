import uuid

import pytest
from sqlalchemy import text

from app.models.transcript_chunk import TranscriptChunkModel
from tests.conftest import TEST_DATABASE_URL

pytestmark = [
    pytest.mark.postgres,
    pytest.mark.skipif(not TEST_DATABASE_URL, reason="PostgreSQL search operators are required"),
]


@pytest.mark.asyncio
async def test_search_folds_accents_matches_typos_and_keeps_all_groups_in_scope(
    client, db_session, register_user, make_meeting,
) -> None:
    await db_session.execute(text("""
        CREATE OR REPLACE FUNCTION f_fold(text) RETURNS text
        LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT AS
        $$ SELECT lower(public.unaccent('public.unaccent', translate($1, 'đĐ', 'dD'))) $$
    """))
    user = await register_user("search@example.com")
    other = await register_user("hidden-search@example.com")
    visible = await make_meeting(user.id, title="Thiết kế đăng nhập", status="ready")
    hidden = await make_meeting(other.id, title="Thiết kế đăng nhập bí mật", status="ready")
    for meeting in (visible, hidden):
        db_session.add(TranscriptChunkModel(
            id=uuid.uuid4(), meeting_id=meeting.id, chunk_index=0, speaker_label="Minh",
            start_time=2, end_time=4, text="Thiết kế đăng nhập Google", segment_ids=[],
            embedding=[1.0] + [0.0] * 383, transcript_revision=meeting.transcript_revision,
        ))
    await db_session.flush()

    response = await client.get("/api/v1/search", headers=user.headers, params={"q": "thiet ke", "mode": "lexical"})
    assert response.status_code == 200, response.text
    groups = response.json()["groups"]
    assert [hit["meeting_id"] for hit in groups["meetings"]] == [str(visible.id)]
    assert [hit["meeting_id"] for hit in groups["moments"]] == [str(visible.id)]
    typo = await client.get("/api/v1/search", headers=user.headers, params={"q": "thiet k", "mode": "lexical"})
    assert typo.status_code == 200, typo.text
    assert [hit["meeting_id"] for hit in typo.json()["groups"]["meetings"]] == [str(visible.id)]
    scoped = await client.get(
        "/api/v1/search", headers=user.headers, params={"q": "thiet ke", "scope": f"meeting:{hidden.id}"},
    )
    assert scoped.json()["groups"] == {"meetings": [], "moments": [], "tasks": []}
