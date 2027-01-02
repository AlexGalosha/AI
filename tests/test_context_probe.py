from voynich.ivtff import Locus
from kircher.context_probe import (
    ContextOnsetModel, Event, extract_events, run_context_probe,
)


def test_extract_events_uses_previous_word_and_previous_line():
    loci = [
        Locus("f1r", "f1r.1", "1", "", "ab.cd", "A", "1", "T", {}),
        Locus("f1r", "f1r.2", "2", "", "ef.gh", "A", "1", "T", {}),
    ]
    events = extract_events(loci)
    assert [e.target for e in events] == ["a", "c", "e", "g"]
    assert events[0].previous_word_final == "<BOS>"
    assert events[2].previous_word_final == "d"
    assert events[2].previous_line_final == "d"


def test_model_fits_only_train_events_and_scores_holdout():
    train = [
        Event("f1r", "1", 0, "ab", "a", "<BOS>", "<BOS>"),
        Event("f1r", "1", 1, "bc", "b", "b", "<BOS>"),
        Event("f2r", "1", 0, "ac", "a", "<BOS>", "<BOS>"),
        Event("f2r", "1", 1, "cb", "c", "c", "<BOS>"),
    ]
    holdout = [Event("f9r", "1", 0, "zz", "z", "b", "c")]
    model = ContextOnsetModel().fit(train)
    assert "z" not in model.vocab
    metrics = run_context_probe(train, holdout)
    assert metrics["previous_word_plus_previous_line"]["events"] == 1
    assert "delta_bits_vs_markov" in metrics


def test_context_probe_reports_shuffled_null_control():
    train = [
        Event(f"f{i}r", "1", j, "ab", "a" if j % 2 == 0 else "b",
              "x" if j % 2 == 0 else "y", "m" if i % 2 == 0 else "n")
        for i in range(1, 8) for j in range(3)
    ]
    holdout = train[:5]
    result = run_context_probe(train, holdout)
    assert result["shuffled_previous_line_control"]["events"] == len(holdout)
    assert "interpretation_guardrail" in result
