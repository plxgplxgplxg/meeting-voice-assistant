import os
import re
import uuid
import zlib
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.pool import NullPool

import app.models  # noqa: F401
from app.api.deps import (
    get_agent_stream_client,
    get_ai_client,
    get_ephemeral_store,
    get_google_client,
    get_mailer,
    get_retriever,
    get_storage_service,
)
from app.api.rate_limit import (
    limit_assistant,
    limit_login,
    limit_password_reset,
    limit_refresh,
    limit_registration,
    limit_upload,
)
from app.clients.ai_service_client import RagAnswer, TranscriptionStatus
from app.core.clock import utc_now
from app.core.config import settings
from app.core.database import Base, get_db_session
from app.core.ephemeral_store import InMemoryEphemeralStore
from app.core.errors import AIUnavailableError, AuthenticationError, ValidationFailedError
from app.core.security import hash_share_token
from app.main import app as fastapi_app
from app.models.meeting import MeetingModel
from app.models.share_link import MeetingShareLinkModel
from app.models.user import UserModel
from app.services.audio_probe import AudioMetadata
from app.services.billing.plan_service import PlanService
from app.services.google_oauth_service import GoogleProfile
from app.services.mailer import OutgoingEmail
from app.services.retrieval_service import RetrievedChunk
from app.services.room.room_events import set_notifier
from app.services.storage_service import StorageService


@pytest.fixture(autouse=True)
def silence_room_wakeups() -> None:
    """Room events must not reach for Redis during tests."""

    async def no_wakeup(_meeting_id: uuid.UUID) -> None:
        return None

    set_notifier(no_wakeup)


@pytest.fixture(scope="session", autouse=True)
def fast_password_hashing() -> None:
    """Use the minimum bcrypt cost so tests that register accounts stay fast."""
    settings.bcrypt_rounds = 4
    settings.draft_asr_for_uploads = False


@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kw) -> str:
    """Compile JSONB column type as standard JSON for SQLite."""
    return "JSON"


def hashed_bag_of_words(text: str, dimensions: int = 384) -> list[float]:
    """Deterministic embedding: texts sharing words get similar normalized vectors."""
    vector = [0.0] * dimensions
    for word in text.lower().replace(":", " ").split():
        vector[zlib.crc32(word.encode()) % dimensions] += 1.0
    norm = sum(v * v for v in vector) ** 0.5 or 1.0
    return [v / norm for v in vector]


@dataclass
class FakeAIClient:
    """Scriptable AIServiceClient used by tests."""

    segments: list[dict[str, Any]] = field(default_factory=list)
    is_demo: bool = False
    summary: dict[str, Any] = field(default_factory=dict)
    answer: tuple[str, list[dict[str, Any]]] = ("", [])
    grounded: bool = True
    submit_error: AIUnavailableError | None = None
    poll_error: AIUnavailableError | None = None
    transcription_error: str | None = None
    pending_polls: int = 0
    summary_error: AIUnavailableError | None = None
    query_error: AIUnavailableError | None = None
    embed_error: AIUnavailableError | None = None
    provider_job_id: str = "prov-1"
    submissions: list[str] = field(default_factory=list)
    polls: int = 0
    queries: list[dict[str, Any]] = field(default_factory=list)
    embedded: list[tuple[str, list[str]]] = field(default_factory=list)

    async def submit_transcription(
        self, meeting_id: str, storage_key: str, language: str = "vi"
    ) -> str:
        if self.submit_error:
            raise self.submit_error
        self.submissions.append(storage_key)
        return self.provider_job_id

    async def get_transcription(self, provider_job_id: str) -> TranscriptionStatus:
        self.polls += 1
        if self.poll_error:
            raise self.poll_error
        if self.polls <= self.pending_polls:
            return TranscriptionStatus("processing")
        if self.transcription_error:
            return TranscriptionStatus("error", error=self.transcription_error)
        return TranscriptionStatus("done", self.segments, self.is_demo)

    async def summarize(self, meeting_id: str, transcript: str) -> dict[str, Any]:
        if self.summary_error:
            raise self.summary_error
        return self.summary

    async def brief(self, facts: dict[str, Any]) -> str:
        """Return a deterministic pre-meeting introduction."""
        return "Chuẩn bị cho cuộc họp."

    async def embed(self, texts: list[str], kind: str) -> list[list[float]]:
        if self.embed_error:
            raise self.embed_error
        self.embedded.append((kind, texts))
        return [hashed_bag_of_words(text) for text in texts]

    async def rag_answer(
        self,
        query: str,
        chunks: list[dict[str, Any]],
        chat_history: list[dict[str, str]],
    ) -> RagAnswer:
        self.queries.append({"query": query, "chunks": chunks})
        if self.query_error:
            raise self.query_error
        answer, citations = self.answer
        return RagAnswer(answer=answer, citations=citations, grounded=self.grounded)


@dataclass
class FakeProbe:
    """AudioProbe returning scripted metadata."""

    duration: float = 90.0
    error: ValidationFailedError | None = None
    calls: int = 0

    async def probe(self, path) -> AudioMetadata:
        self.calls += 1
        if self.error:
            raise self.error
        return AudioMetadata(duration_seconds=self.duration, codec="pcm_s16le", container="wav")


@dataclass
class FakeNormalizer:
    """AudioNormalizer recording calls; rewrites nothing unless a size is scripted."""

    new_size: int | None = None
    calls: list[tuple[Path, str | None]] = field(default_factory=list)

    async def normalize(self, path: Path, container: str | None) -> int | None:
        self.calls.append((path, container))
        return self.new_size


@dataclass
class FakeIndexer:
    """TranscriptIndexer recording rebuilds."""

    error: AIUnavailableError | None = None
    rebuilt: list[tuple[uuid.UUID, int]] = field(default_factory=list)

    async def rebuild_index(self, meeting_id: uuid.UUID, revision: int) -> int:
        if self.error:
            raise self.error
        self.rebuilt.append((meeting_id, revision))
        return 1


@dataclass
class FakeRetriever:
    """TranscriptRetriever returning scripted chunks."""

    chunks: list[RetrievedChunk] = field(default_factory=list)
    searches: list[tuple[uuid.UUID, str, int]] = field(default_factory=list)
    many_searches: list[tuple[list[uuid.UUID], str, int, str | None]] = field(default_factory=list)

    async def search(self, meeting_id: uuid.UUID, query: str, k: int = 5) -> list[RetrievedChunk]:
        self.searches.append((meeting_id, query, k))
        return self.chunks[:k]

    async def search_many(
        self, meeting_ids: list[uuid.UUID], query: str, k: int = 6, speaker: str | None = None
    ) -> list[RetrievedChunk]:
        self.many_searches.append((list(meeting_ids), query, k, speaker))
        return [c for c in self.chunks if c.meeting_id in meeting_ids][:k]


@dataclass
class FakeAgentClient:
    """AgentStreamClient driven by a script, optionally calling back into the API like the real agent."""

    script: Callable[[dict[str, Any]], AsyncIterator[dict[str, Any]]] | None = None
    payloads: list[dict[str, Any]] = field(default_factory=list)
    error: AIUnavailableError | None = None

    async def stream_turn(self, payload: dict[str, Any]) -> AsyncIterator[dict[str, Any]]:
        self.payloads.append(payload)
        if self.error:
            raise self.error
        if self.script is None:
            yield {"type": "token", "data": {"text": "ok"}}
            yield {"type": "done", "data": {}}
            return
        async for item in self.script(payload):
            yield item


@dataclass
class RecordingSender:
    """TaskSender recording published tasks."""

    sent: list[tuple[str, list[Any]]] = field(default_factory=list)
    fail: bool = False

    def send(self, task_name: str, args: list[Any]) -> None:
        if self.fail:
            raise ConnectionError("broker down")
        self.sent.append((task_name, args))


@dataclass
class Account:
    """An authenticated test account."""

    id: uuid.UUID
    email: str
    headers: dict[str, str]
    refresh_token: str


TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

postgres_only = pytest.mark.skipif(
    not TEST_DATABASE_URL, reason="requires an isolated PostgreSQL test database"
)
postgres = pytest.mark.postgres

# Tables using pgvector, tsvector or array columns cannot be created on SQLite
POSTGRES_ONLY_TABLES = {"transcript_chunks"}


@pytest_asyncio.fixture(loop_scope="function")
async def test_engine() -> AsyncIterator[AsyncEngine]:
    """Create the test engine.

    Uses PostgreSQL when ``TEST_DATABASE_URL`` is set (required to exercise row
    locks and real constraints), otherwise an in-memory SQLite database with
    working SAVEPOINT support.
    """
    if TEST_DATABASE_URL:
        engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            for extension in ("vector", "pg_trgm", "unaccent"):
                await conn.exec_driver_sql(f"CREATE EXTENSION IF NOT EXISTS {extension}")
            await conn.exec_driver_sql("""
                CREATE OR REPLACE FUNCTION f_fold(text) RETURNS text
                LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT AS
                $$ SELECT lower(public.unaccent('public.unaccent',
                    replace(replace($1, 'đ', 'd'), 'Đ', 'D'))) $$
            """)
            await conn.run_sync(Base.metadata.create_all)
    else:
        engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)

        @event.listens_for(engine.sync_engine, "connect")
        def _disable_pysqlite_autobegin(dbapi_connection, _record) -> None:
            dbapi_connection.isolation_level = None

        @event.listens_for(engine.sync_engine, "begin")
        def _emit_begin(conn) -> None:
            conn.exec_driver_sql("BEGIN")

        sqlite_tables = [
            table for name, table in Base.metadata.tables.items() if name not in POSTGRES_ONLY_TABLES
        ]
        async with engine.begin() as conn:
            await conn.run_sync(lambda sync_conn: Base.metadata.create_all(sync_conn, tables=sqlite_tables))

    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(loop_scope="function")
async def db_session(test_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Yield a test database session with default plans seeded."""
    session_factory = async_sessionmaker(
        bind=test_engine, autoflush=False, expire_on_commit=False
    )
    async with session_factory() as session:
        await PlanService(session).seed_default_plans()
        await session.commit()
        yield session


@pytest.fixture
def fake_ai() -> FakeAIClient:
    """Scriptable AI client shared by the app and pipeline tests."""
    return FakeAIClient()


@pytest.fixture
def fake_probe() -> FakeProbe:
    """Scriptable audio probe."""
    return FakeProbe()


@pytest.fixture
def fake_normalizer() -> FakeNormalizer:
    """Recording audio normalizer."""
    return FakeNormalizer()


@pytest.fixture
def fake_indexer() -> FakeIndexer:
    """Recording transcript indexer."""
    return FakeIndexer()


@pytest.fixture
def fake_retriever() -> FakeRetriever:
    """Scriptable transcript retriever."""
    return FakeRetriever()


@pytest.fixture
def fake_agent() -> FakeAgentClient:
    """Scriptable assistant stream client."""
    return FakeAgentClient()


@pytest.fixture
def sender() -> RecordingSender:
    """Recording broker publisher."""
    return RecordingSender()


@dataclass
class RecordingMailer:
    """Mailer that keeps what would have been sent."""

    sent: list[tuple[str, str, str]] = field(default_factory=list)
    messages: list[OutgoingEmail] = field(default_factory=list)

    async def send(self, to: str, subject: str, body: str) -> None:
        """Remember the message."""
        self.sent.append((to, subject, body))

    async def send_message(self, message: OutgoingEmail) -> None:
        """Remember a full message, including attachments."""
        self.messages.append(message)
        self.sent.append((message.to, message.subject, message.text))


@dataclass
class FakeGoogle:
    """Google client returning a scripted profile."""

    profile: GoogleProfile | None = None
    seen: list[tuple[str, str]] = field(default_factory=list)

    async def fetch_profile(self, code: str, code_verifier: str) -> GoogleProfile:
        """Return the scripted profile or fail like Google rejecting the code."""
        self.seen.append((code, code_verifier))
        if self.profile is None:
            raise AuthenticationError("Google sign-in failed.", code="GOOGLE_AUTH_FAILED")
        return self.profile


@pytest.fixture
def ephemeral() -> InMemoryEphemeralStore:
    """In-memory stand-in for the Redis backed store."""
    return InMemoryEphemeralStore()


@pytest.fixture
def mailer() -> RecordingMailer:
    """Recording outgoing mail."""
    return RecordingMailer()


@pytest.fixture
def google() -> FakeGoogle:
    """Scriptable Google client."""
    return FakeGoogle()


@pytest.fixture
def storage(tmp_path: Path) -> StorageService:
    """Storage rooted in a temporary directory with a small upload limit."""
    return StorageService(root_dir=str(tmp_path / "storage"), max_upload_mb=1)


@pytest_asyncio.fixture(loop_scope="function")
async def client(
    db_session: AsyncSession,
    fake_ai: FakeAIClient,
    fake_retriever: FakeRetriever,
    fake_agent: FakeAgentClient,
    storage: StorageService,
    ephemeral: InMemoryEphemeralStore,
    mailer: RecordingMailer,
    google: FakeGoogle,
) -> AsyncIterator[AsyncClient]:
    """Create an AsyncClient with the DB session, AI client, storage and dispatcher overridden."""

    async def override_get_db_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    fastapi_app.dependency_overrides[get_db_session] = override_get_db_session
    for limiter in (
        limit_login,
        limit_registration,
        limit_refresh,
        limit_assistant,
        limit_upload,
        limit_password_reset,
    ):
        fastapi_app.dependency_overrides[limiter] = lambda: None
    fastapi_app.dependency_overrides[get_ai_client] = lambda: fake_ai
    fastapi_app.dependency_overrides[get_storage_service] = lambda: storage
    fastapi_app.dependency_overrides[get_retriever] = lambda: fake_retriever
    fastapi_app.dependency_overrides[get_agent_stream_client] = lambda: fake_agent
    fastapi_app.dependency_overrides[get_ephemeral_store] = lambda: ephemeral
    fastapi_app.dependency_overrides[get_mailer] = lambda: mailer
    fastapi_app.dependency_overrides[get_google_client] = lambda: google
    fastapi_app.state.ephemeral_store = ephemeral

    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app), base_url="http://test"
    ) as async_client:
        yield async_client

    fastapi_app.dependency_overrides.clear()


RegisterUser = Callable[[str], Awaitable[Account]]


@pytest.fixture
def register_user(client: AsyncClient, db_session: AsyncSession, mailer: RecordingMailer) -> RegisterUser:
    """Factory registering an account (email already verified) and returning its credentials."""

    async def _register(email: str, verified: bool = True) -> Account:
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": email, "full_name": "Test Person", "password": "Password123!"},
        )
        assert response.status_code == 201, response.text
        body = response.json()
        refresh_token = response.cookies["refresh_token"]
        # One client plays several people, so no account may leave its cookie in the shared jar.
        client.cookies.clear()
        if verified:
            await db_session.execute(
                update(UserModel).where(UserModel.id == uuid.UUID(body["user"]["id"])).values(email_verified_at=utc_now())
            )
            await db_session.commit()
            mailer.sent.clear()
        return Account(
            id=uuid.UUID(body["user"]["id"]),
            email=email,
            headers={"Authorization": f"Bearer {body['tokens']['access_token']}"},
            refresh_token=refresh_token,
        )

    return _register


RequestOtp = Callable[[dict[str, str], str], Awaitable[str]]


@pytest.fixture
def request_otp(client: AsyncClient, mailer: RecordingMailer) -> RequestOtp:
    """Factory asking for a code of a sensitive action and returning the emailed digits."""

    async def _request(headers: dict[str, str], purpose: str) -> str:
        response = await client.post("/api/v1/users/me/otp/send", json={"purpose": purpose}, headers=headers)
        assert response.status_code == 200, response.text
        match = re.search(r"\b(\d{6})\b", mailer.sent[-1][2])
        assert match
        return match.group(1)

    return _request


MakeMeeting = Callable[..., Awaitable[MeetingModel]]


@pytest.fixture
def make_meeting(db_session: AsyncSession) -> MakeMeeting:
    """Factory inserting a meeting directly into the database."""

    async def _make(
        owner_id: uuid.UUID | None,
        title: str = "Weekly sync",
        status: str = "ready",
        share_token: str | None = None,
        share_permission: str = "viewer",
    ) -> MeetingModel:
        is_ready = status == "ready"
        meeting = MeetingModel(
            title=title,
            status=status,
            created_by=owner_id,
            summary_status="ready" if is_ready else "none",
            index_status="ready" if is_ready else "none",
        )
        db_session.add(meeting)
        await db_session.flush()
        if share_token:
            db_session.add(
                MeetingShareLinkModel(
                    meeting_id=meeting.id,
                    token_hash=hash_share_token(share_token),
                    permission=share_permission,
                    created_by=owner_id,
                )
            )
            await db_session.flush()
        return meeting

    return _make


UpgradeToPro = Callable[[uuid.UUID], Awaitable[None]]


@pytest.fixture
def upgrade_to_pro(db_session: AsyncSession) -> UpgradeToPro:
    """Factory moving a user onto the Pro plan, which includes the assistant's tools."""
    from sqlalchemy import select

    from app.core.clock import utc_now
    from app.models.billing import PlanConfigModel
    from app.services.billing.subscription_service import SubscriptionService

    async def _upgrade(user_id: uuid.UUID) -> None:
        pro = await db_session.scalar(select(PlanConfigModel).where(PlanConfigModel.slug == "pro"))
        await SubscriptionService(db_session).activate_paid_plan(user_id, pro, utc_now())

    return _upgrade
