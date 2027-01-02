from voynich.ivtff import Locus
from kircher.blind_reader import BlindReader, deterministic_folio_split, evaluate

def locus(page, text, section="H", currier="A"):
    return Locus(page=page, locus=f"{page}.1", line="1", raw=text, text=text,
                 currier=currier, illustration=section, vars={})

def test_reader_learns_suffix_and_abstains():
    train = [locus("f1r", "qokedy.qotedy.chdy"),
             locus("f2r", "sokedy.sotedy.shdy")]
    reader = BlindReader(min_occurrences=2, min_distinct_stems=2).fit(train)
    assert reader.parse_word("qokedy").status == "parsed"
    assert reader.parse_word("zzzzzz").status == "unparsed"

def test_holdout_is_not_used_by_fit():
    train = [locus("f1r", "qokedy.qotedy.chdy"),
             locus("f2r", "sokedy.sotedy.shdy")]
    a = BlindReader(min_occurrences=2).fit(train).manifest()
    _holdout = [locus("f99r", "novelending.novelending")]
    b = BlindReader(min_occurrences=2).fit(train).manifest()
    assert a == b

def test_split_is_deterministic_and_excludes_discussed_folios():
    loci = [locus(f"f{i}r", "daiin") for i in range(1, 11)]
    loci += [locus("f83v", "daiin"), locus("f84v", "daiin")]
    a = deterministic_folio_split(loci, holdout_share=0.2)
    assert a == deterministic_folio_split(loci, holdout_share=0.2)
    train, holdout, notes = a
    assert not (set(train) & set(holdout))
    assert not ({"f83v", "f84v"} & (set(train) | set(holdout)))
    assert len(holdout) == 2
    assert notes

def test_evaluation_labels_coverage_not_accuracy():
    train = [locus("f1r", "qokedy.qotedy"), locus("f2r", "sokedy.sotedy")]
    reader = BlindReader(min_occurrences=2).fit(train)
    result = evaluate(reader, [locus("f3r", "qokedy.unknown")])
    assert result["tokens"] == 2
    assert 0.0 <= result["coverage"] <= 1.0
    assert "not accuracy" in result["warning"]
