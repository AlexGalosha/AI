from collections import Counter
from kircher.context_probe_second import CharEvent, SecondGlyphModel, _permute

def test_second_glyph_model_probabilities_normalize():
    es=[CharEvent("p","l",1,"a","b","x",1),CharEvent("p","l",2,"a","c","y",2),
        CharEvent("p","l",3,"d","b","x",3)]
    m=SecondGlyphModel(1).fit(es)
    ys=sorted(m.vocab)
    assert abs(sum(m.p_position("a",1,y) for y in ys)-1)<1e-9
    assert abs(sum(m.p_context("a",1,"x",y) for y in ys)-1)<1e-9

def test_permutation_preserves_line_multisets_and_targets():
    es=[CharEvent("p","l",1,"a","b","x",1),CharEvent("p","l",2,"a","c","y",2),
        CharEvent("p","l",3,"d","b","z",3),CharEvent("p","m",1,"a","c","q",1)]
    sh=_permute(es,42)
    assert Counter(e.previous_final for e in es if e.line=="l")==Counter(e.previous_final for e in sh if e.line=="l")
    assert [(e.first,e.target,e.position) for e in es]==[(e.first,e.target,e.position) for e in sh]
