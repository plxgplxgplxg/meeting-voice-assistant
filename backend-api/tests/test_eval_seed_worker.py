import asyncio
import json
import sys

import pytest


@pytest.mark.asyncio
async def test_seed_worker_can_read_a_large_command_without_exiting() -> None:
    process = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "scripts.eval_seed_worker",
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    assert process.stdin and process.stdout
    command = {"cmd": "unknown", "padding": "x" * 100_000}
    process.stdin.write((json.dumps(command) + "\n").encode())
    await process.stdin.drain()
    reply = json.loads(await asyncio.wait_for(process.stdout.readline(), 10))
    assert not reply["ok"] and "unknown command" in reply["error"]
    process.stdin.close()
    assert await asyncio.wait_for(process.wait(), 10) == 0
