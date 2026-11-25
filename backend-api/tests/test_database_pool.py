from app.core.config import settings
from app.core.database import engine_options


def test_server_databases_get_a_bounded_pool_from_settings() -> None:
    options = engine_options("postgresql+asyncpg://u@db/app")

    assert options["pool_size"] == settings.db_pool_size
    assert options["max_overflow"] == settings.db_max_overflow
    assert options["pool_timeout"] == settings.db_pool_timeout_seconds
    assert options["pool_recycle"] == settings.db_pool_recycle_seconds
    assert options["pool_pre_ping"] is True


def test_sqlite_receives_no_pool_arguments() -> None:
    options = engine_options("sqlite+aiosqlite:///:memory:")

    assert not {"pool_size", "max_overflow", "pool_timeout", "pool_recycle"} & options.keys()
