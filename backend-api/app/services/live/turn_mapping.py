"""Pure mapping of transcript lines to recording turns."""

import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class TurnSpan:
    """The audio interval a turn covered.

    Attributes:
        turn_id: Turn identifier.
        start: First audio second of the turn.
        end: End of the turn in audio seconds; None while the turn is still open.
    """

    turn_id: uuid.UUID
    start: float
    end: float | None


def assign_turns(
    segment_starts: Mapping[int, float], turns: Sequence[TurnSpan]
) -> dict[int, uuid.UUID | None]:
    """Find the turn each transcript line belongs to, at read time.

    A line belongs to the turn whose half-open interval ``[start, end)`` contains the line's
    start time. Open turns extend to infinity. Lines before the first turn, or in a gap, map to
    None. Nothing is stored, so edits of turn boundaries never need a data fix.

    Args:
        segment_starts: Start second of each line, keyed by its order.
        turns: Turn intervals, in any order.

    Returns:
        Turn id (or None) for every line order.
    """
    ordered = sorted(turns, key=lambda t: t.start)
    result: dict[int, uuid.UUID | None] = {}
    for order, start in segment_starts.items():
        result[order] = _find(start, ordered)
    return result


def _find(start: float, ordered: Iterable[TurnSpan]) -> uuid.UUID | None:
    match: uuid.UUID | None = None
    for turn in ordered:
        if turn.start > start:
            break
        if turn.end is None or start < turn.end:
            match = turn.turn_id
    return match
