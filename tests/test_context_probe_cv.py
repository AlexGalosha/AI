from voynich.ivtff import Locus
from kircher.context_probe_cv import (
    Event, OnsetModel, _shuffle_line_context, _five_fold_assignment,
    extract_events, run_five_fold_probe,
)


def locus(page, line, text, illustration="A", currier="A"):
    return Locus(page, f"{page}.{line}", str(line), text, text, currier, "1",
                 illustration, {"I": illustration, "L": currier})


def test_extract_events_resets_context_per_folio_and_tracks_line_context():
    loci = [
        locus("f1r", 1, "ab.cd"),
        locus("f1r", 2, "ef.gh"),
        locus("f2r", 1, "xy.zw"),
    ]
    events = extract_events(loci)
    assert [e.target for e in events] == ["a", "c", "e", "g", "x", "z"]
    assert events[0].previous_word_final == "<BOS>"
    assert events[2].previous_word_final == "d"
    assert events[2].previous_line_final == "d"
    assert events[4].previous_word_final == "<BOS>"
    assert events[4].previous_line_final == "<BOS>"


def test_line_shuffle_preserves_same_context_for_words_on_a_line():
    events = [
        Event("f1r", "1", 0, "a", "x", "<BOS>", "p"),
        Event("f1r", "1", 1, "b", "y", "x", "p"),
        Event("f1r", "2", 0, "c", "z", "y", "q"),
    ]
    shuffled = _shuffle_line_context(events)
    assert shuffled[0].previous_line_final == shuffled[1].previous_line_final
    assert {e.previous_line_final for e in shuffled} == {"p", "q"}


def test_model_maps_unseen_holdout_glyph_to_unknown():
    train = [Event("f1r", "1", 0, "a", "a", "<BOS>", "<BOS>")]
    model = OnsetModel(1.0).fit(train)
    assert model.p_uni("z") > 0


def test_five_fold_assignment_is_deterministic_and_complete():
    loci = [locus(f"f{i}r", 1, "ab.cd") for i in range(1, 16)]
    first = _five_fold_assignment(loci, 5, "test")
    second = _five_fold_assignment(loci, 5, "test")
    assert first == second
    assert set(first) == {f"f{i}r" for i in range(1, 16)}
    assert set(first.values()) <= set(range(5))


def test_cv_probe_scores_all_events_out_of_fold():
    loci = [locus(f"f{i}r", 1, "ab.cd.ef.gh") for i in range(1, 16)]
    result = run_five_fold_probe(loci, n_folds=5, alphas=(0.1, 1.0),
                                 bootstrap_iterations=50)
    assert result["counts"]["out_of_fold_folios_scored"] == 15
    assert result["counts"]["out_of_fold_events_scored"] == 60
    assert len(result["folds"]) == 5
    assert "cluster_bootstrap_95ci" in result
