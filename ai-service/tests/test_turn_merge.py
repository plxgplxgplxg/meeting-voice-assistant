from typing import Any

from app.pipelines.turns import merge_adjacent_turns


def _seg(index: int, speaker: str, start: float, end: float, text: str) -> dict[str, Any]:
    return {
        "segment_id": index,
        "speaker": speaker,
        "start": start,
        "end": end,
        "start_ms": round(start * 1000),
        "end_ms": round(end * 1000),
        "text": text,
        "confidence": 1.0,
        "words": [{"w": text, "s": round(start * 1000), "e": round(end * 1000), "p": 1.0}],
    }


def test_merges_same_speaker_within_gap() -> None:
    segments = [
        _seg(0, "SPEAKER_00", 0.0, 1.4, "Xin chào,"),
        _seg(1, "SPEAKER_00", 1.6, 2.1, "uống gì không?"),
        _seg(2, "SPEAKER_00", 2.9, 5.2, "Một chương trình"),
    ]
    merged = merge_adjacent_turns(segments, 1.0, 30.0, 500, 15.0)
    assert len(merged) == 1
    assert merged[0]["text"] == "Xin chào, uống gì không? Một chương trình"
    assert (merged[0]["start"], merged[0]["end"], merged[0]["end_ms"]) == (0.0, 5.2, 5200)
    assert len(merged[0]["words"]) == 3


def test_keeps_turns_apart_when_speaker_or_gap_differs() -> None:
    segments = [
        _seg(0, "SPEAKER_00", 0.0, 1.0, "a"),
        _seg(1, "SPEAKER_01", 1.1, 2.0, "b"),
        _seg(2, "SPEAKER_01", 4.0, 5.0, "c"),
    ]
    merged = merge_adjacent_turns(segments, 1.0, 30.0, 500, 15.0)
    assert [s["text"] for s in merged] == ["a", "b", "c"]
    assert [s["segment_id"] for s in merged] == [0, 1, 2]


def test_respects_max_turn_duration_and_disable_flag() -> None:
    segments = [_seg(i, "SPEAKER_00", i * 10.0, i * 10.0 + 9.5, f"t{i}") for i in range(4)]
    assert len(merge_adjacent_turns(segments, 1.5, 25.0, 500, 15.0)) == 2
    assert len(merge_adjacent_turns(segments, 0, 25.0, 500, 15.0)) == 4


def test_does_not_mutate_input() -> None:
    segments = [_seg(0, "SPEAKER_00", 0.0, 1.0, "a"), _seg(1, "SPEAKER_00", 1.2, 2.0, "b")]
    merge_adjacent_turns(segments, 1.0, 30.0, 500, 15.0)
    assert segments[0]["text"] == "a" and len(segments[0]["words"]) == 1


def test_char_cap_and_soft_limit_split_at_sentence_end() -> None:
    long_text = "x" * 300
    chars = [_seg(0, "SPEAKER_00", 0.0, 2.0, long_text), _seg(1, "SPEAKER_00", 2.2, 4.0, long_text)]
    assert len(merge_adjacent_turns(chars, 1.0, 30.0, 500, 15.0)) == 2

    ended = [
        _seg(0, "SPEAKER_00", 0.0, 16.0, "Hết câu."),
        _seg(1, "SPEAKER_00", 16.3, 18.0, "Câu mới"),
    ]
    assert len(merge_adjacent_turns(ended, 1.0, 30.0, 500, 15.0)) == 2
    open_ended = [{**ended[0], "text": "Chưa hết"}, ended[1]]
    assert len(merge_adjacent_turns(open_ended, 1.0, 30.0, 500, 15.0)) == 1
