"""Ordering of speaker renames so that swaps and chains behave as the user meant."""

from collections.abc import Sequence

from app.agent.schemas import RenameSpeaker, TranscriptOperation

TEMP_LABEL_PREFIX = "__tmp_speaker_"


def order_speaker_renames(operations: Sequence[TranscriptOperation]) -> list[TranscriptOperation]:
    """Rewrite the renames of a proposal so applying them one after another gives the intended mapping.

    The backend applies operations in order, so "A to B" followed by "B to A" would merge both speakers
    instead of swapping them. Renames whose target is another rename's source are ordered so that each
    target is free when it is used, and a cycle (a swap) is broken with a temporary label.

    Args:
        operations: Operations of one proposal.

    Returns:
        The operations with all renames grouped at the position of the first one, in a safe order. The
        input is returned unchanged when no rename depends on another.
    """
    renames = [op for op in operations if isinstance(op, RenameSpeaker)]
    sources = {op.old_label for op in renames}
    if not any(op.new_label in sources and op.new_label != op.old_label for op in renames):
        return list(operations)

    pending = list(renames)
    ordered: list[RenameSpeaker] = []
    restore: list[RenameSpeaker] = []
    while pending:
        blocked = {op.old_label for op in pending}
        ready = next(
            (op for op in pending if op.new_label not in blocked or op.new_label == op.old_label), None
        )
        if ready is not None:
            ordered.append(ready)
            pending.remove(ready)
            continue
        first = pending.pop(0)
        temporary = f"{TEMP_LABEL_PREFIX}{len(restore)}__"
        ordered.append(first.model_copy(update={"new_label": temporary}))
        restore.append(first.model_copy(update={"old_label": temporary}))

    merged: list[TranscriptOperation] = []
    placed = False
    for op in operations:
        if not isinstance(op, RenameSpeaker):
            merged.append(op)
        elif not placed:
            merged.extend([*ordered, *restore])
            placed = True
    return merged
