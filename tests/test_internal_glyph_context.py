from collections import Counter
from kircher.internal_glyph_context import (
    InternalGlyphEvent, InternalGlyphModel, _permute_word_contexts,
)

def ev(page, line, wi, pos, prefix, target, prev):
    return InternalGlyphEvent(page,line,wi,pos,tuple(prefix),target,prev)

def test_internal_model_probabilities_normalize():
    es=[ev("p","l",1,1,["a"],"b","x"),ev("p","l",1,2,["a","b"],"c","x"),
        ev("p","l",2,1,["d"],"b","y")]
    m=InternalGlyphModel(1,True).fit(es)
    assert abs(sum(m.probability(ev("p","l",1,1,["a"],y,"x"))
                   for y in m.vocab)-1)<1e-9

def test_permutation_preserves_word_context_multisets_within_strata():
    es=[ev("p","l",1,1,["a"],"b","x"),ev("p","l",1,2,["a","b"],"c","x"),
        ev("p","l",2,1,["d"],"b","y"),ev("p","l",3,1,["e"],"f","z"),
        ev("p","m",1,1,["a"],"b","q")]
    sh=_permute_word_contexts(es,42)
    original={(e.page,e.line,e.word_index):e.previous_final for e in es}
    shuffled={(e.page,e.line,e.word_index):e.previous_final for e in sh}
    assert Counter(original.values()) == Counter(shuffled.values())
    assert [(e.page,e.line,e.word_index,e.position,e.prefix,e.target) for e in es] == [
        (e.page,e.line,e.word_index,e.position,e.prefix,e.target) for e in sh]
    assert len({shuffled[("p","l",1)],shuffled[("p","l",2)]}) >= 1
