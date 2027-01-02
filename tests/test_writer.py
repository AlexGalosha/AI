from voynich.ivtff import Locus
from kircher.writer import (
    HypothesisLexicon, HypothesisWriter, VoynichWriter, WriterConfig,
)


def locus(page, line, text):
    return Locus(page=page, locus=f"{page}.{line}", line=str(line),
                 raw=text, text=text, vars={})


def training():
    return [
        locus("f1r", 1, "qokedy.qotedy.chdy"),
        locus("f1r", 2, "qokedy.chdy.qotedy"),
        locus("f2r", 1, "sokedy.sotedy.shdy"),
        locus("f2r", 2, "sokedy.shdy.sotedy"),
    ]


def test_structural_writer_generates_attested_words_deterministically():
    writer = VoynichWriter().fit(training())
    a = writer.generate_line(n_words=5, seed=17)
    b = writer.generate_line(n_words=5, seed=17)
    assert a == b
    assert len(a.words) == 5
    assert set(a.words).issubset(set(writer.vocabulary))
    assert a.mode == "structural"


def test_writer_requires_training_data():
    writer = VoynichWriter()
    try:
        writer.generate_line(seed=1)
    except RuntimeError:
        pass
    else:
        raise AssertionError("generation before fit must fail")


def test_writer_rejects_empty_training_corpus():
    try:
        VoynichWriter().fit([])
    except ValueError:
        pass
    else:
        raise AssertionError("empty corpus must fail")


def test_unigram_fallback_is_available():
    writer = VoynichWriter(WriterConfig(use_previous_word_context=False)).fit(training())
    line = writer.generate_line(n_words=4, seed=3)
    assert len(line.words) == 4


def test_hypothesis_writer_uses_only_explicit_mappings():
    lexicon = HypothesisLexicon(
        roots={"cook": ("q", "o", "k")},
        endings={"past": ("e", "d", "y")},
    )
    writer = HypothesisWriter(lexicon)
    assert writer.render_word("cook", "past") == "qokedy"
    assert writer.render_sequence([("cook", "past")]) == "qokedy"


def test_glyph_sequence_writer_generates_glyph_valid_words_deterministically():
    from kircher.writer import GlyphSequenceWriter
    writer = GlyphSequenceWriter().fit(training())
    a = writer.generate_line(n_words=7, seed=23)
    b = writer.generate_line(n_words=7, seed=23)
    assert a == b
    assert len(a.words) == 7
    from voynich.ivtff import glyphs_of
    inventory = set(writer.glyph_counts)
    assert all(set(glyphs_of(word)).issubset(inventory) for word in a.words)
    assert a.mode == "glyph-sequence"
    assert writer.manifest()["can_generate_unseen_word_forms"] is True


def test_glyph_sequence_writer_rejects_empty_training():
    from kircher.writer import GlyphSequenceWriter
    try:
        GlyphSequenceWriter().fit([])
    except ValueError:
        pass
    else:
        raise AssertionError("empty training data must fail")


def test_glyph_sequence_writer_rejects_zero_length():
    from kircher.writer import GlyphSequenceWriter
    writer = GlyphSequenceWriter().fit(training())
    try:
        writer.generate_word(length=0, seed=1)
    except ValueError:
        pass
    else:
        raise AssertionError("zero-length word must fail")
