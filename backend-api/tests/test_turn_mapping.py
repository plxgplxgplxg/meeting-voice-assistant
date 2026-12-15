import uuid

from app.services.live.turn_mapping import TurnSpan, assign_turns

A, B, C = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


def test_lines_map_to_the_half_open_interval_that_contains_their_start() -> None:
    turns = [TurnSpan(A, 0.0, 10.0), TurnSpan(B, 10.0, 20.0), TurnSpan(C, 20.0, None)]
    starts = {1: 0.0, 2: 9.99, 3: 10.0, 4: 19.5, 5: 20.0, 6: 500.0}

    result = assign_turns(starts, turns)

    assert result == {1: A, 2: A, 3: B, 4: B, 5: C, 6: C}


def test_lines_before_the_first_turn_or_in_a_gap_have_no_turn() -> None:
    turns = [TurnSpan(A, 5.0, 8.0), TurnSpan(B, 12.0, 15.0)]

    result = assign_turns({1: 1.0, 2: 9.0, 3: 13.0, 4: 15.0}, turns)

    assert result == {1: None, 2: None, 3: B, 4: None}


def test_turn_order_in_the_input_does_not_matter() -> None:
    turns = [TurnSpan(B, 10.0, None), TurnSpan(A, 0.0, 10.0)]
    assert assign_turns({1: 3.0, 2: 11.0}, turns) == {1: A, 2: B}


def test_no_turns_means_no_assignment() -> None:
    assert assign_turns({1: 0.0}, []) == {1: None}
