from collections import Counter
from kircher.context_probe_word_line import _permute_previous_word_within_line
from kircher.context_probe_cv import Event


def test_within_line_permutation_preserves_each_line_context_multiset():
    events = [
        Event("f1r", "1", 1, "a", "x", "z"),
        Event("f1r", "1", 2, "b", "y", "z"),
        Event("f1r", "1", 3, "c", "q", "z"),
        Event("f1r", "2", 1, "d", "m", "x"),
        Event("f1r", "2", 2, "e", "n", "x"),
    ]
    shuffled = _permute_previous_word_within_line(events, 77)
    before = {}
    after = {}
    for e in events:
        before.setdefault((e.page, e.line), []).append(e.previous_word_final)
    for e in shuffled:
        after.setdefault((e.page, e.line), []).append(e.previous_word_final)
    assert {k: Counter(v) for k, v in before.items()} == {k: Counter(v) for k, v in after.items()}
    assert [e.target for e in shuffled] == [e.target for e in events]
    assert [e.line for e in shuffled] == [e.line for e in events]


def test_within_line_permutation_is_deterministic():
    events = [
        Event("f1r", "1", 1, "a", "x", "z"),
        Event("f1r", "1", 2, "b", "y", "z"),
        Event("f1r", "2", 1, "c", "q", "x"),
    ]
    assert _permute_previous_word_within_line(events, 5) == _permute_previous_word_within_line(events, 5)
