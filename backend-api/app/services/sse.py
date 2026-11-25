import asyncio
import contextlib
from collections.abc import AsyncIterator

KEEPALIVE_FRAME = ": keep-alive\n\n"


async def with_keepalive(frames: AsyncIterator[str], interval_seconds: float) -> AsyncIterator[str]:
    """Pass SSE frames through, adding a comment frame whenever the source is quiet.

    Proxies close connections that carry no bytes for a while, and an assistant turn can
    wait on the model for longer than that. A comment frame (``: ...``) is ignored by SSE
    clients, so it keeps the connection open without producing an event.

    Args:
        frames: Source of SSE frames.
        interval_seconds: Silence after which a keep-alive frame is emitted.

    Yields:
        Every frame of ``frames`` in order, interleaved with keep-alive frames.
    """
    iterator = frames.__aiter__()
    pending: asyncio.Future[str] = asyncio.ensure_future(iterator.__anext__())
    try:
        while True:
            done, _ = await asyncio.wait({pending}, timeout=interval_seconds)
            if not done:
                yield KEEPALIVE_FRAME
                continue
            try:
                frame = pending.result()
            except StopAsyncIteration:
                return
            yield frame
            pending = asyncio.ensure_future(iterator.__anext__())
    finally:
        if not pending.done():
            pending.cancel()
        with contextlib.suppress(asyncio.CancelledError, StopAsyncIteration):
            await pending
        aclose = getattr(iterator, "aclose", None)
        if aclose is not None:
            await aclose()
