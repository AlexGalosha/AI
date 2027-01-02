from collections import Counter
from kircher.context_probe_cv import Event
from kircher.context_probe_position import _permute_within_line, _position


def test_stratified_permutation_preserves_line_position_context_multisets():
    events = [
        Event("p", "1", 1, "a", "x", "z"),
        Event("p", "1", 1, "b", "y", "z"),
        Event("p", "1", 2, "c", "q", "z"),
        Event("p", "1", 2, "x", "m", "z"),
        Event("p", "1", 3, "d", "n", "z"),
        Event("p", "1", 3, "e", "r", "z"),
        Event("p", "1", 4, "f", "s", "z"),
        Event("p", "1", 5, "g", "t", "z"),
    ]
    shuffled = _permute_within_line(events, 123, preserve_position=True)
    before, after = {}, {}
    for e in events:
        before.setdefault((e.page, e.line, _position(e)), []).append(e.previous_word_final)
    for e in shuffled:
        after.setdefault((e.page, e.line, _position(e)), []).append(e.previous_word_final)
    assert {k: Counter(v) for k, v in before.items()} == {k: Counter(v) for k, v in after.items()}
    assert [(e.target, e.index) for e in shuffled] == [(e.target, e.index) for e in events]


def test_stratified_permutation_does_not_move_context_between_positions():
    events = [
        Event("p", "1", 1, "a", "x", "z"),
        Event("p", "1", 2, "b", "y", "z"),
        Event("p", "1", 3, "c", "q", "z"),
        Event("p", "1", 4, "d", "m", "z"),
    ]
    shuffled = _permute_within_line(events, 77, preserve_position=True)
    assert [e.previous_word_final for e in shuffled] == [e.previous_word_final for e in events]
