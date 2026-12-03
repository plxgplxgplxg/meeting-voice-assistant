"""Concurrency cap on live recognition sessions."""

from __future__ import annotations


class SessionRegistry:
    """Counts open sessions so one process never decodes more streams than it can keep real-time."""

    def __init__(self, limit: int) -> None:
        """Create the registry.

        Args:
            limit: Maximum concurrent sessions.
        """
        self.limit = limit
        self.active = 0

    def try_acquire(self) -> bool:
        """Reserve a slot.

        Returns:
            True when a slot was free and is now taken.
        """
        if self.active >= self.limit:
            return False
        self.active += 1
        return True

    def release(self) -> None:
        """Free a slot taken by :meth:`try_acquire`."""
        self.active = max(0, self.active - 1)
