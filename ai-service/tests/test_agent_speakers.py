"""Ordering of speaker renames: a swap must not merge the two speakers."""

from app.agent.schemas import RenameSpeaker, ReplaceText
from app.agent.speakers import TEMP_LABEL_PREFIX, order_speaker_renames


def rename(old: str, new: str) -> RenameSpeaker:
    return RenameSpeaker(old_label=old, new_label=new, basis="label_given")


def apply(labels: list[str], operations: list) -> list[str]:
    """Apply renames one after another, as the backend does."""
    for op in operations:
        assert op.old_label in labels, f"{op.old_label} missing"
        labels = [op.new_label if label == op.old_label else label for label in labels]
    return labels


def test_independent_renames_keep_their_order() -> None:
    ops = [rename("SPEAKER_00", "Linh"), rename("SPEAKER_01", "Nam")]

    assert order_speaker_renames(ops) == ops


def test_swap_goes_through_a_temporary_label() -> None:
    ops = [rename("MCK", "Thùy Minh"), rename("Thùy Minh", "MCK")]

    ordered = order_speaker_renames(ops)

    assert any(op.new_label.startswith(TEMP_LABEL_PREFIX) for op in ordered)
    assert apply(["MCK", "Thùy Minh", "MCK"], ordered) == ["Thùy Minh", "MCK", "Thùy Minh"]


def test_chain_is_ordered_so_that_each_target_is_free() -> None:
    ops = [rename("A", "B"), rename("B", "C")]

    ordered = order_speaker_renames(ops)

    assert apply(["A", "B"], ordered) == ["B", "C"]
    assert not any(op.new_label.startswith(TEMP_LABEL_PREFIX) for op in ordered)


def test_other_operations_keep_their_position() -> None:
    other = ReplaceText(find="a", replace="b")
    ops = [rename("A", "B"), rename("B", "A")]

    ordered = order_speaker_renames([*ops, other])

    assert ordered[-1] is other and len(ordered) == 4
