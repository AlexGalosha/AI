from voynich.ivtff import _strip_markup, glyphs_of, words_of, load_ivtff
from pathlib import Path
import tempfile


def test_strip_markup_variants_and_comments():
    assert _strip_markup("<!@254;>fachys.[cth:oto]res") == "fachys.cthres"
    assert _strip_markup("<%>odar.{c'y}.shol") == "odar.c'y.shol"
    assert _strip_markup("da<->@192;chy") == "da.@192;chy"


def test_words_split_on_certain_and_uncertain_spaces():
    assert words_of("ab.cd,ef") == ["ab", "cd", "ef"]
    assert words_of("ab.cd,ef", uncertain_spaces="join") == ["ab", "cd,ef"]


def test_glyphs_compound_units():
    assert glyphs_of("chedy") == ["ch", "e", "d", "y"]
    assert glyphs_of("cthols") == ["cth", "o", "l", "s"]
    assert glyphs_of("@192;chy") == ["@192;", "ch", "y"]


def test_load_ivtff_tracks_page_vars_and_tags():
    sample = """#=IVTFF Eva- 2.0 M 5
<f1r>      <! $Q=A $L=A $H=1 $I=T>
<f1r.1,@P0>       fachys.ykal
<f1r.2,+P0>       <@L=B>sory.ckhar
<f2r>      <! $L=B $H=2 $I=H>
<f2r.1,@P0>       chedy.qokeedy
"""
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(sample)
    loci = load_ivtff(Path(f.name))
    assert [l.locus for l in loci] == ["f1r.1", "f1r.2", "f2r.1"]
    assert loci[0].currier == "A" and loci[0].hand == "1"
    assert loci[1].currier == "B"          # тег <@L=B> действует со своей строки
    assert loci[2].page == "f2r" and loci[2].currier == "B"


def test_word_of_only_unreadable_is_not_a_word():
    assert words_of("ab.?.cd") == ["ab", "cd"]
