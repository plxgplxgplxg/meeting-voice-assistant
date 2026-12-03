"""Parsing of the env file a local stack was started with."""

from __future__ import annotations

import os
from pathlib import Path


def stack_env(env_file: Path) -> dict[str, str]:
    """Environment of the running stack: the current process environment overlaid with the env file.

    Args:
        env_file: ``KEY=value`` file such as ``.env.development``.

    Returns:
        A new dict; the process environment is not modified.
    """
    env = dict(os.environ)
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            env[key] = value.strip().strip('"').strip("'")
    return env
