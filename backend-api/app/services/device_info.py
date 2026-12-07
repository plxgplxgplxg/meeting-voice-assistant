"""Readable device facts derived from a request, for the sign-in session list."""

import re
from dataclasses import dataclass

from fastapi import Request

MAX_USER_AGENT_LENGTH = 1024

_BROWSERS: tuple[tuple[str, str], ...] = (
    ("Edge", r"Edg(?:e|A|iOS)?/"),
    ("Opera", r"OPR/|Opera"),
    ("Firefox", r"Firefox/|FxiOS/"),
    ("Chrome", r"Chrome/|CriOS/"),
    ("Safari", r"Safari/"),
)
_SYSTEMS: tuple[tuple[str, str], ...] = (
    ("iOS", r"iPhone|iPad|iPod"),
    ("Android", r"Android"),
    ("Windows", r"Windows"),
    ("macOS", r"Mac OS X|Macintosh"),
    ("Linux", r"Linux|X11"),
)


@dataclass(frozen=True, slots=True)
class DeviceInfo:
    """Where a request came from.

    Attributes:
        device_name: Short label such as ``Chrome on macOS``.
        browser: Browser family, or None when unknown.
        os: Operating system, or None when unknown.
        ip_address: Client address as resolved by the trusted proxy.
        user_agent: Raw header, truncated.
    """

    device_name: str
    browser: str | None
    os: str | None
    ip_address: str | None
    user_agent: str | None


def parse_user_agent(user_agent: str | None, ip_address: str | None = None) -> DeviceInfo:
    """Describe a client from its ``User-Agent`` header.

    Args:
        user_agent: Raw header value, if any.
        ip_address: Client address.

    Returns:
        The device facts; unknown parts are None and the name falls back to ``Unknown device``.
    """
    agent = (user_agent or "")[:MAX_USER_AGENT_LENGTH]
    browser = next((name for name, pattern in _BROWSERS if re.search(pattern, agent)), None)
    system = next((name for name, pattern in _SYSTEMS if re.search(pattern, agent)), None)
    if browser and system:
        name = f"{browser} on {system}"
    else:
        name = browser or system or "Unknown device"
    return DeviceInfo(name, browser, system, ip_address, agent or None)


def device_from_request(request: Request) -> DeviceInfo:
    """Describe the client of an incoming request."""
    return parse_user_agent(
        request.headers.get("user-agent"), request.client.host if request.client else None
    )
