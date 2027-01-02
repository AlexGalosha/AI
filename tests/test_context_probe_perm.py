from kircher.context_probe_perm import _internal, _line_mapping, _apply_mapping
from kircher.context_probe_cv import Event

def test_primary_events_exclude_first_word_of_each_line():
    events = [
        Event("f1r", "1", 0, "a", "x", "<BOS>", "<BOS>"),
        Event("f1r", "1", 1, "b", "y", "x", "<BOS>"),
        Event("f1r", "2", 0, "c", "z", "y", "y"),
    ]
    assert [e.index for e in _internal(events)] == [1]

def test_randomized_context_is_constant_within_line_and_preserves_page_multiset():
    events = [
        Event("f1r", "1", 0, "a", "x", "p"),
        Event("f1r", "1", 1, "b", "y", "p"),
        Event("f1r", "2", 0, "c", "z", "q"),
        Event("f1r", "2", 1, "d", "w", "q"),
        Event("f1r", "3", 0, "e", "v", "r"),
    ]
    mapping = _line_mapping(events, 42)
    shuffled = _apply_mapping(events, mapping)
    assert shuffled[0].previous_line_final == shuffled[1].previous_line_final
    assert sorted({mapping[("f1r", str(i))] for i in (1, 2, 3)}) == ["p", "q", "r"]
