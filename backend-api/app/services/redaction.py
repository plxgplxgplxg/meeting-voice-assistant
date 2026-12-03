"""Masking of transcript text (BR-13).

A redaction is stored as character spans on the segment; the original text stays in ``content`` so a
revert restores it. Every read path that leaves the system boundary (API, index, summary, export,
share, agent tools) must go through :func:`visible_text`.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

MASK = "[đã ẩn]"
Span = tuple[int, int]


def normalize_spans(spans: Iterable[Sequence[int]], length: int) -> list[list[int]]:
    """Clamp spans to the text, drop empty ones and merge overlapping or touching ones.

    Args:
        spans: ``(start, end)`` pairs, end exclusive.
        length: Length of the text the spans refer to.

    Returns:
        Sorted, disjoint ``[start, end]`` pairs.
    """
    clamped = sorted(
        (max(0, int(s[0])), min(length, int(s[1]))) for s in spans if int(s[1]) > int(s[0])
    )
    merged: list[list[int]] = []
    for start, end in clamped:
        if start >= end:
            continue
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def visible_text(content: str, spans: Sequence[Sequence[int]] | None) -> str:
    """Return the text with every redacted span replaced by the mask.

    Args:
        content: Original segment text.
        spans: Redacted ``[start, end]`` pairs, or None.

    Returns:
        The text a reader without access to the original is allowed to see.
    """
    if not spans:
        return content
    normalized = normalize_spans(spans, len(content))
    if not normalized:
        return content
    parts: list[str] = []
    cursor = 0
    for start, end in normalized:
        parts.append(content[cursor:start])
        parts.append(MASK)
        cursor = end
    parts.append(content[cursor:])
    return "".join(parts).strip()


def find_spans(content: str, needle: str, case_sensitive: bool = False) -> list[list[int]]:
    """Locate every occurrence of a phrase.

    Args:
        content: Text to search.
        needle: Phrase to find; empty phrases match nothing.
        case_sensitive: Whether letter case must match.

    Returns:
        ``[start, end]`` pairs of the occurrences.
    """
    if not needle:
        return []
    haystack = content if case_sensitive else content.lower()
    target = needle if case_sensitive else needle.lower()
    spans: list[list[int]] = []
    position = haystack.find(target)
    while position != -1:
        spans.append([position, position + len(target)])
        position = haystack.find(target, position + len(target))
    return spans


def is_redacted(spans: Sequence[Sequence[int]] | None) -> bool:
    """True when the segment has at least one redacted span."""
    return bool(spans)


def mask_snapshot(snapshot: dict | None, extra_spans: Sequence[Sequence[int]] = ()) -> dict | None:
    """Hide redacted text in a history snapshot for readers without MANAGE access.

    Args:
        snapshot: Segment snapshot with ``content`` and ``redacted_spans``, or None.
        extra_spans: Spans known from the other side of the change (before or after).

    Returns:
        A copy whose content is the visible text, or the input when it has nothing to hide.
    """
    if snapshot is None:
        return None
    spans = [*snapshot.get("redacted_spans", []), *extra_spans]
    if not spans:
        return snapshot
    return {**snapshot, "content": visible_text(snapshot["content"], spans), "redacted_spans": []}
