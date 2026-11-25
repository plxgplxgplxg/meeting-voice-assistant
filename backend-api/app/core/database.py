from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings
from app.core.errors import DomainError

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """SQLAlchemy declarative base class with deterministic constraint names."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def engine_options(database_url: str) -> dict[str, Any]:
    """Build engine keyword arguments, sizing the pool only for server databases.

    Args:
        database_url: SQLAlchemy URL of the database.

    Returns:
        Keyword arguments for ``create_async_engine``. SQLite (used by tests) gets none
        of the pool arguments because its pool classes do not accept them.
    """
    options: dict[str, Any] = {"echo": settings.sql_echo, "pool_pre_ping": True}
    if not database_url.startswith("sqlite"):
        options.update(
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_timeout=settings.db_pool_timeout_seconds,
            pool_recycle=settings.db_pool_recycle_seconds,
        )
    return options


engine: AsyncEngine = create_async_engine(settings.database_url, **engine_options(settings.database_url))

async_session_factory = async_sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Yield an asynchronous database session with automatic commit or rollback.

    This dependency owns the request transaction: services only flush.

    Yields:
        AsyncSession: An active SQLAlchemy async session.
    """
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except DomainError as exc:
            if exc.commit_changes:
                await session.commit()
            else:
                await session.rollback()
            raise
        except Exception:
            await session.rollback()
            raise


async def release_connection(session: AsyncSession) -> None:
    """End the session's transaction so its pooled connection is free during a long wait.

    A session keeps its connection, with an open transaction, from the first statement until
    commit. Awaiting a language model or another service in that state ties up one of the few
    pooled connections for the whole wait. Call this before such a wait; the session starts a
    new transaction automatically on the next statement. Anything pending is committed.

    Args:
        session: Session whose transaction should end.
    """
    await session.commit()

