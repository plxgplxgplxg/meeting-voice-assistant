"""Remove previous meeting-centric fixtures from the isolated local E2E database."""

import argparse
import asyncio
from urllib.parse import urlsplit

import asyncpg

DATABASE = "mva_meeting_centric_e2e"
LOOPBACK = {"localhost", "127.0.0.1", "::1"}
SEED_EMAILS = r"^mc-(ha|minh|linh|tuan)-[0-9a-f]{8}@example[.]com$"


async def reset(url: str) -> None:
    """Delete rows owned by the harness and verify the connected database before writing."""
    parsed = urlsplit(url)
    if parsed.hostname not in LOOPBACK or parsed.path != f"/{DATABASE}":
        raise ValueError(f"Use the {DATABASE} database on localhost")
    connection = await asyncpg.connect(parsed._replace(scheme="postgresql").geturl())
    try:
        if await connection.fetchval("SELECT current_database()") != DATABASE:
            raise ValueError("Connected to a different database")
        async with connection.transaction():
            await connection.execute(
                "DELETE FROM meetings WHERE created_by IN (SELECT id FROM users WHERE email ~ $1)",
                SEED_EMAILS,
            )
            result = await connection.execute("DELETE FROM users WHERE email ~ $1", SEED_EMAILS)
        print(f"Previous E2E accounts: {result}")
    finally:
        await connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", required=True)
    parser.add_argument("--reset", action="store_true", required=True)
    options = parser.parse_args()
    asyncio.run(reset(options.database_url))
