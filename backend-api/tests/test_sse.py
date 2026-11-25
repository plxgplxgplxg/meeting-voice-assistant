import asyncio
from collections.abc import AsyncIterator

import pytest

from app.services.sse import KEEPALIVE_FRAME, with_keepalive


async def slow_source(delay: float, frames: list[str], closed: list[bool]) -> AsyncIterator[str]:
    try:
        for frame in frames:
            await asyncio.sleep(delay)
            yield frame
    finally:
        closed.append(True)


async def collect(stream: AsyncIterator[str]) -> list[str]:
    return [frame async for frame in stream]


@pytest.mark.asyncio
async def test_frames_pass_through_unchanged_when_the_source_is_fast() -> None:
    closed: list[bool] = []

    frames = await collect(with_keepalive(slow_source(0.0, ["a", "b", "c"], closed), 5.0))

    assert frames == ["a", "b", "c"]
    assert closed == [True]


@pytest.mark.asyncio
async def test_keepalive_frames_fill_the_silence_before_a_slow_frame() -> None:
    frames = await collect(with_keepalive(slow_source(0.25, ["answer"], []), 0.05))

    assert frames[-1] == "answer"
    assert frames.count(KEEPALIVE_FRAME) >= 3
    assert set(frames[:-1]) == {KEEPALIVE_FRAME}


def test_keepalive_is_a_comment_frame_that_clients_ignore() -> None:
    assert KEEPALIVE_FRAME.startswith(":") and KEEPALIVE_FRAME.endswith("\n\n")
    assert "event:" not in KEEPALIVE_FRAME and "data:" not in KEEPALIVE_FRAME


@pytest.mark.asyncio
async def test_abandoning_the_stream_stops_the_source() -> None:
    closed: list[bool] = []
    stream = with_keepalive(slow_source(0.05, ["a", "b", "c"], closed), 5.0)

    assert await stream.__anext__() == "a"
    await stream.aclose()

    assert closed == [True]


@pytest.mark.asyncio
async def test_a_failing_source_raises_to_the_consumer() -> None:
    async def failing() -> AsyncIterator[str]:
        yield "a"
        raise RuntimeError("model crashed")

    stream = with_keepalive(failing(), 5.0)
    assert await stream.__anext__() == "a"

    with pytest.raises(RuntimeError, match="model crashed"):
        await stream.__anext__()
