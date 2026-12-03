"""Contracts of the local streaming ASR engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

import numpy as np

SAMPLE_RATE = 16000


@dataclass(frozen=True)
class AsrUpdate:
    """One recognition result produced while audio is fed.

    Attributes:
        kind: ``partial`` for the sentence still being spoken, ``final`` once it is closed.
        text: Recognised text of the sentence so far.
        start: Stream time in seconds at which the sentence began.
        end: Stream time in seconds of the latest audio the text covers.
    """

    kind: Literal["partial", "final"]
    text: str
    start: float
    end: float

    def as_dict(self) -> dict[str, object]:
        """Serialise for the wire.

        Returns:
            JSON-ready mapping with the ``type`` discriminator the clients expect.
        """
        return {
            "type": self.kind,
            "text": self.text,
            "start": round(self.start, 2),
            "end": round(self.end, 2),
        }


class AsrStream(Protocol):
    """One independent recognition session; not safe for concurrent use."""

    def accept(self, pcm: np.ndarray) -> list[AsrUpdate]:
        """Feed audio and return the updates it produced.

        Args:
            pcm: Mono float32 samples in ``[-1, 1]`` at :data:`SAMPLE_RATE`.

        Returns:
            Zero or more updates in order.
        """
        ...

    def finish(self) -> list[AsrUpdate]:
        """Flush the remaining text after the last audio.

        Returns:
            Zero or one ``final`` update.
        """
        ...


class AsrEngine(Protocol):
    """Factory of recognition sessions sharing one loaded model."""

    name: str

    def new_stream(self) -> AsrStream:
        """Open an independent session.

        Returns:
            A fresh stream at time zero.
        """
        ...
