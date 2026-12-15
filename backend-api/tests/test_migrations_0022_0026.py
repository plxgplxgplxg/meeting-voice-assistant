"""Upgrade/downgrade round trip and backfills of migrations 0022-0026 on PostgreSQL."""

import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from tests.conftest import TEST_DATABASE_URL, postgres, postgres_only

BACKEND_ROOT = Path(__file__).resolve().parents[1]
SCRATCH_DB = "mva_migration_scratch"

pytestmark = [postgres, postgres_only]


def alembic(url: str, *args: str) -> None:
    env = {**os.environ, "DATABASE_URL": url}
    subprocess.run(
        [sys.executable, "-m", "alembic", *args], cwd=BACKEND_ROOT, env=env, check=True,
        capture_output=True,
    )


@pytest.fixture
def scratch_url() -> str:
    assert TEST_DATABASE_URL
    base = make_url(TEST_DATABASE_URL)
    admin = create_engine(base.set(drivername="postgresql+psycopg", database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {SCRATCH_DB} WITH (FORCE)"))
        conn.execute(text(f"CREATE DATABASE {SCRATCH_DB}"))
    yield base.set(database=SCRATCH_DB).render_as_string(hide_password=False)
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {SCRATCH_DB} WITH (FORCE)"))
    admin.dispose()


def sync_url(url: str) -> str:
    return make_url(url).set(drivername="postgresql+psycopg").render_as_string(hide_password=False)


def test_round_trip_backfills_host_participant_and_dedupes_project_links(scratch_url: str) -> None:
    alembic(scratch_url, "upgrade", "0021")
    engine = create_engine(sync_url(scratch_url))
    user_id, meeting_id = uuid.uuid4(), uuid.uuid4()
    project_a, project_b = uuid.uuid4(), uuid.uuid4()
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO users (id, email, full_name, role, is_active, token_version) VALUES (:id, 'host@x.test', 'Ha', 'user', true, 0)"
            ),
            {"id": user_id},
        )
        conn.execute(
            text("INSERT INTO meetings (id, title, status, created_by, duration_seconds, is_deleted, summary_status, index_status, transcript_revision, is_demo) VALUES (:id, 'M', 'ready', :u, 0, false, 'none', 'none', 0, false)"),
            {"id": meeting_id, "u": user_id},
        )
        for pid, when in ((project_a, "2026-01-01"), (project_b, "2026-02-01")):
            conn.execute(
                text("INSERT INTO projects (id, name, owner_id) VALUES (:id, 'P', :u)"),
                {"id": pid, "u": user_id},
            )
            conn.execute(
                text(
                    "INSERT INTO project_meetings (id, project_id, meeting_id, added_by, added_at) "
                    "VALUES (:id, :p, :m, :u, :t)"
                ),
                {"id": uuid.uuid4(), "p": pid, "m": meeting_id, "u": user_id, "t": when},
            )

    alembic(scratch_url, "upgrade", "head")

    with engine.connect() as conn:
        participant = conn.execute(
            text("SELECT role, status FROM meeting_participants WHERE meeting_id = :m"),
            {"m": meeting_id},
        ).one()
        links = conn.execute(
            text("SELECT project_id FROM project_meetings WHERE meeting_id = :m"), {"m": meeting_id}
        ).all()
        host = conn.execute(text("SELECT host_id FROM meetings WHERE id = :m"), {"m": meeting_id}).scalar()
    assert tuple(participant) == ("host", "joined")
    assert [row[0] for row in links] == [project_a]
    assert host == user_id

    alembic(scratch_url, "downgrade", "0021")
    alembic(scratch_url, "upgrade", "head")
    engine.dispose()
