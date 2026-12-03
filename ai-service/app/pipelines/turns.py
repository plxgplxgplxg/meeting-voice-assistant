from typing import Any


SENTENCE_END = (".", "?", "!", "\u2026")


def merge_adjacent_turns(
    segments: list[dict[str, Any]],
    max_gap_seconds: float,
    max_turn_seconds: float,
    max_turn_chars: int,
    soft_turn_seconds: float,
) -> list[dict[str, Any]]:
    """Join consecutive segments of the same speaker that are separated by a short pause.

    ASR engines split one spoken turn into several utterances at every breath. A transcript read
    by people (and the timeline UI) is clearer when such fragments form one turn. Segments are
    merged only when the speaker is identical and the silence between them is at most
    ``max_gap_seconds``. Two limits keep continuous speech readable and seekable: a hard cap on
    duration and characters, and a soft duration after which merging continues only while the
    turn has not yet ended a sentence.

    Args:
        segments: Normalized segments ordered by start time, as produced by the ASR adapters.
        max_gap_seconds: Largest silence between two fragments that still counts as one turn.
            Zero or negative disables merging.
        max_turn_seconds: Hard cap on the duration of a merged turn.
        max_turn_chars: Hard cap on the text length of a merged turn.
        soft_turn_seconds: Duration after which a turn that ends a sentence is closed.

    Returns:
        New segment list with renumbered ``segment_id``; input dictionaries are not mutated.
    """
    if max_gap_seconds <= 0:
        return [dict(segment) for segment in segments]
    merged: list[dict[str, Any]] = []
    for segment in segments:
        current = merged[-1] if merged else None
        if current is not None and _can_join(
            current, segment, max_gap_seconds, max_turn_seconds, max_turn_chars, soft_turn_seconds
        ):
            _absorb(current, segment)
        else:
            merged.append({**segment, "words": list(segment.get("words", []))})
    for index, segment in enumerate(merged):
        segment["segment_id"] = index
    return merged


def _can_join(
    current: dict[str, Any],
    nxt: dict[str, Any],
    max_gap: float,
    max_turn: float,
    max_chars: int,
    soft_turn: float,
) -> bool:
    if current["speaker"] != nxt["speaker"] or not current["text"] or not nxt["text"]:
        return False
    if nxt["start"] - current["end"] > max_gap:
        return False
    if nxt["end"] - current["start"] > max_turn:
        return False
    if len(current["text"]) + 1 + len(nxt["text"]) > max_chars:
        return False
    closed_sentence = current["text"].rstrip().endswith(SENTENCE_END)
    return not (current["end"] - current["start"] >= soft_turn and closed_sentence)


def _absorb(current: dict[str, Any], nxt: dict[str, Any]) -> None:
    current_len = max(current["end"] - current["start"], 1e-6)
    next_len = max(nxt["end"] - nxt["start"], 1e-6)
    current["confidence"] = (
        current["confidence"] * current_len + nxt["confidence"] * next_len
    ) / (current_len + next_len)
    current["text"] = f"{current['text']} {nxt['text']}"
    current["end"] = nxt["end"]
    current["end_ms"] = nxt["end_ms"]
    current["words"] = [*current["words"], *nxt.get("words", [])]
