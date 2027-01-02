from collections import Counter
from kircher.context_probe_cv import Event
from kircher.context_probe_position import (
    PositionOnsetModel, _permute_within_line, _position,
)


def test_position_bucket_caps_late_positions():
    assert [_position(Event("p", "1", i, "a", "x", "z")) for i in range(1, 7)] == [1, 2, 3, 4, 4, 4]


def test_permutation_preserves_line_multisets_and_targets():
    events = [
        Event("p", "1", 1, "a", "x", "z"),
        Event("p", "1", 2, "b", "y", "z"),
        Event("p", "1", 3, "c", "q", "z"),
        Event("p", "2", 1, "d", "m", "x"),
        Event("p", "2", 2, "e", "n", "x"),
    ]
    shuffled = _permute_within_line(events, 77)
    before, after = {}, {}
    for e in events:
        before.setdefault((e.page, e.line), []).append(e.previous_word_final)
    for e in shuffled:
        after.setdefault((e.page, e.line), []).append(e.previous_word_final)
    assert {k: Counter(v) for k, v in before.items()} == {k: Counter(v) for k, v in after.items()}
    assert [(e.target, e.index, e.line) for e in shuffled] == [(e.target, e.index, e.line) for e in events]


def test_position_and_context_position_probabilities_normalize():
    events = [
        Event("p", "1", 1, "a", "x", "z"),
        Event("p", "1", 2, "b", "y", "z"),
        Event("p", "1", 3, "a", "x", "z"),
        Event("p", "2", 1, "b", "y", "x"),
    ]
    model = PositionOnsetModel(1.0).fit(events)
    vocab = sorted(model.vocab)
    assert abs(sum(model.p_position(1, y) for y in vocab) - 1.0) < 1e-9
    assert abs(sum(model.p_context_position("x", 1, y) for y in vocab) - 1.0) < 1e-9
