from kircher.context_probe_word import _internal, _permute_previous_word
from kircher.context_probe_cv import Event

def test_internal_word_filter_removes_first_words():
    events = [
        Event("f1r", "1", 0, "a", "<BOS>", "<BOS>"),
        Event("f1r", "1", 1, "b", "x", "<BOS>"),
        Event("f1r", "2", 0, "c", "y", "x"),
    ]
    assert [e.index for e in _internal(events)] == [1]

def test_previous_word_permutation_preserves_page_context_multiset():
    events = [
        Event("f1r", "1", 1, "a", "x", "z"),
        Event("f1r", "1", 2, "b", "y", "z"),
        Event("f1r", "2", 1, "c", "q", "x"),
    ]
    shuffled = _permute_previous_word(events, 77)
    assert sorted(e.previous_word_final for e in shuffled) == ["q", "x", "y"]
    assert [e.target for e in shuffled] == ["a", "b", "c"]
