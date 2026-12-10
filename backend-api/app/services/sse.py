import asyncio
import contextlib
import json
from collections.abc import AsyncGenerator, AsyncIterator

import anyio

KEEPALIVE_FRAME = ": keep-alive\n\n"


def format_event(event_type: str, data: object, event_id: str | None = None) -> str:
    """Format one Server-Sent Event frame.

    Args:
        event_type: Event name.
        data: JSON-serializable payload.
        event_id: Optional ``id`` the client sends back as ``Last-Event-ID`` when it reconnects.

    Returns:
        The frame text, ending with a blank line.
    """
    head = f"id: {event_id}\n" if event_id else ""
    return f"{head}event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def with_keepalive(frames: AsyncIterator[str], interval_seconds: float) -> AsyncGenerator[str, None]:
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
        with anyio.CancelScope(shield=True):
            if not pending.done():
                pending.cancel()
            with contextlib.suppress(asyncio.CancelledError, StopAsyncIteration):
                await pending
            aclose = getattr(iterator, "aclose", None)
            if aclose is not None:
                await aclose()
