"""PCM helpers shared by the live and draft endpoints."""

from __future__ import annotations

import numpy as np

BYTES_PER_SAMPLE = 2
MAX_FRAME_BYTES = 64 * 1024


def s16le_to_float32(data: bytes) -> np.ndarray:
    """Convert 16-bit little-endian PCM to float samples.

    Args:
        data: Raw PCM bytes; a trailing odd byte is dropped.

    Returns:
        Float32 samples in ``[-1, 1)``.
    """
    usable = len(data) - (len(data) % BYTES_PER_SAMPLE)
    return np.frombuffer(data[:usable], dtype="<i2").astype(np.float32) / 32768.0
