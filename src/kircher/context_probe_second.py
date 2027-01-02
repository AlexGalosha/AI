"""Second-glyph test: does previous-word context predict beyond word onset?"""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import math, random
from typing import Sequence
from voynich.ivtff import Locus, glyphs_of, words_of
from kircher.context_probe_cv import (
    DEFAULT_ALPHAS, EXCLUDED_FOLIOS, _five_fold_assignment,
    _inner_validation_pages,
)

@dataclass(frozen=True)
class CharEvent:
    page: str
    line: str
    index: int
    first: str
    target: str
    previous_final: str
    position: int
    illustration: str = "?"
    currier: str = "?"

def extract_second_glyph_events(loci: Sequence[Locus]) -> list[CharEvent]:
    pages: dict[str, list[Locus]] = defaultdict(list)
    for locus in loci:
        if locus.page not in EXCLUDED_FOLIOS:
            pages[locus.page].append(locus)
    events: list[CharEvent] = []
    for page, page_loci in pages.items():
        lines: dict[str, list[Locus]] = defaultdict(list)
        for locus in page_loci:
            lines[locus.line or locus.locus].append(locus)
        for line, line_loci in lines.items():
            words: list[tuple[list[str], str, str]] = []
            for locus in line_loci:
                for word in words_of(locus.text, "split"):
                    gs = glyphs_of(word)
                    if len(gs) >= 2:
                        words.append((gs, locus.illustration or "?", locus.currier or "?"))
                    elif gs:
                        words.append((gs, locus.illustration or "?", locus.currier or "?"))
            previous_final = "<BOS>"
            for index, (gs, illustration, currier) in enumerate(words):
                if index > 0 and len(gs) >= 2:
                    events.append(CharEvent(
                        page, line, index, gs[0], gs[1], previous_final,
                        min(index, 4), illustration, currier
                    ))
                if gs:
                    previous_final = gs[-1]
    return events

class SecondGlyphModel:
    def __init__(self, alpha: float):
        if alpha <= 0: raise ValueError("alpha must be positive")
        self.alpha = alpha
        self.vocab: set[str] = set()
        self.global_counts: Counter[str] = Counter()
        self.first_counts: Counter[tuple[str,str]] = Counter()
        self.first_totals: Counter[str] = Counter()
        self.pos_counts: Counter[tuple[str,int,str]] = Counter()
        self.pos_totals: Counter[tuple[str,int]] = Counter()
        self.ctx_counts: Counter[tuple[str,int,str,str]] = Counter()
        self.ctx_totals: Counter[tuple[str,int,str]] = Counter()

    def fit(self, events: Sequence[CharEvent]) -> "SecondGlyphModel":
        self.vocab = {e.target for e in events} | {"<UNK>"}
        for e in events:
            y = e.target if e.target in self.vocab else "<UNK>"
            self.global_counts[y] += 1
            self.first_counts[(e.first,y)] += 1
            self.first_totals[e.first] += 1
            self.pos_counts[(e.first,e.position,y)] += 1
            self.pos_totals[(e.first,e.position)] += 1
            key=(e.first,e.position,e.previous_final)
            self.ctx_counts[(key[0],key[1],key[2],y)] += 1
            self.ctx_totals[key] += 1
        return self

    def _y(self,y): return y if y in self.vocab else "<UNK>"
    def p_global(self,y):
        y=self._y(y)
        return (self.global_counts[y]+self.alpha)/(sum(self.global_counts.values())+self.alpha*len(self.vocab))
    def p_first(self,first,y):
        y=self._y(y); n=self.first_totals[first]
        return (self.first_counts[(first,y)]+self.alpha*self.p_global(y))/(n+self.alpha)
    def p_position(self,first,pos,y):
        y=self._y(y); key=(first,pos); n=self.pos_totals[key]
        return (self.pos_counts[(first,pos,y)]+self.alpha*self.p_first(first,y))/(n+self.alpha)
    def p_context(self,first,pos,prev,y):
        y=self._y(y); key=(first,pos,prev); n=self.ctx_totals[key]
        return (self.ctx_counts[(first,pos,prev,y)]+self.alpha*self.p_position(first,pos,y))/(n+self.alpha)

def _losses(model, events, context):
    return [
        -math.log2(max(
            model.p_context(e.first,e.position,e.previous_final,e.target)
            if context else model.p_position(e.first,e.position,e.target), 1e-15
        )) for e in events
    ]
def _mean(xs): return sum(xs)/len(xs) if xs else 0.0
def _tune(fit,val,context,alphas):
    best=(float(alphas[0]),float("inf"))
    for a in alphas:
        m=SecondGlyphModel(float(a)).fit(fit)
        loss=_mean(_losses(m,val,context))
        if loss<best[1]: best=(float(a),loss)
    return best[0],best[1]

def _permute(events,seed):
    groups=defaultdict(list)
    for i,e in enumerate(events): groups[(e.page,e.line)].append(i)
    out=list(events)
    for (page,line),idxs in groups.items():
        vals=[events[i].previous_final for i in idxs]
        s=int(sha256(f"{seed}|{page}|{line}".encode()).hexdigest()[:16],16)
        sh=vals[:]; random.Random(s).shuffle(sh)
        if len(sh)>1 and len(set(sh))>1 and sh==vals: sh=vals[1:]+vals[:1]
        for i,v in zip(idxs,sh):
            e=events[i]
            out[i]=CharEvent(e.page,e.line,e.index,e.first,e.target,v,e.position,e.illustration,e.currier)
    return out

def _bootstrap(page_losses,iterations=2000,seed=1701):
    pages=sorted(page_losses); rng=random.Random(seed); vals=[]
    for _ in range(iterations):
        sample=[rng.choice(pages) for _ in pages]
        n=0; gain=0.0
        for p in sample:
            b,c=page_losses[p]; n+=len(b); gain+=sum(b)-sum(c)
        if n: vals.append(gain/n)
    vals.sort()
    return [vals[int(.025*(len(vals)-1))],vals[int(.975*(len(vals)-1))]]

def run_second_glyph_probe(loci: Sequence[Locus],n_folds=5,permutations=500,
                           alphas=DEFAULT_ALPHAS,bootstrap_iterations=2000):
    if permutations<20: raise ValueError("Use at least 20 permutations")
    eligible=[x for x in loci if x.page not in EXCLUDED_FOLIOS]
    events=extract_second_glyph_events(eligible)
    assignment=_five_fold_assignment(eligible,n_folds,"voynich-word-context-v1")
    page_losses={}; folds=[]; total_b=total_c=0.0; total=0
    null_num=[0.0]*permutations; null_n=[0]*permutations
    out_pages=set()
    for fold in range(n_folds):
        train_pages={p for p,f in assignment.items() if f!=fold}
        test_pages={p for p,f in assignment.items() if f==fold}
        train=[e for e in events if e.page in train_pages]
        test=[e for e in events if e.page in test_pages]
        fit_pages,val_pages=_inner_validation_pages(train,.20,f"second-glyph-inner-{fold}")
        fit=[e for e in train if e.page in fit_pages]
        val=[e for e in train if e.page in val_pages]
        if not fit or not test: continue
        ab,vb=_tune(fit,val,False,alphas); ac,vc=_tune(fit,val,True,alphas)
        mb=SecondGlyphModel(ab).fit(train); mc=SecondGlyphModel(ac).fit(train)
        lb=_losses(mb,test,False); lc=_losses(mc,test,True)
        total_b+=sum(lb); total_c+=sum(lc); total+=len(test)
        out_pages.update(e.page for e in test)
        for e,b,c in zip(test,lb,lc):
            z=page_losses.setdefault(e.page,[[],[]]); z[0].append(b); z[1].append(c)
        fold_null=[]
        combined=train+test
        for rep in range(permutations):
            sh=_permute(combined,720000+fold*10000+rep)
            st=[e for e in sh if e.page in train_pages]
            sv=[e for e in st if e.page in val_pages]
            sf=[e for e in st if e.page in fit_pages]
            sx=[e for e in sh if e.page in test_pages]
            ap,_=_tune(sf,sv,True,alphas)
            mp=SecondGlyphModel(ap).fit(st)
            lp=_losses(mp,sx,True)
            gn=sum(lb)-sum(lp)
            null_num[rep]+=gn; null_n[rep]+=len(sx)
            fold_null.append(gn/len(sx))
        folds.append({"fold":fold,"train_events":len(train),"validation_events":len(val),
            "test_events":len(test),"alpha_baseline":ab,"alpha_context":ac,
            "test_log_loss_bits":{"first_glyph_plus_position":_mean(lb),
                                  "plus_previous_word_final":_mean(lc)},
            "observed_gain_bits":(sum(lb)-sum(lc))/len(test),
            "permutation_null_mean_gain_bits":_mean(fold_null)})
    observed=(total_b-total_c)/total if total else 0.0
    null=[null_num[i]/null_n[i] for i in range(permutations) if null_n[i]]
    null_sorted=sorted(null); mean_null=_mean(null)
    p=(sum(x>=observed for x in null)+1)/(len(null)+1) if null else None
    groups=defaultdict(list)
    for e in events: groups[(e.page,e.line)].append(e.previous_final)
    active=[v for v in groups.values() if len(v)>1 and len(set(v))>1]
    return {"experiment":"second-glyph-previous-word-v1",
      "method":"nested whole-page CV; predict second glyph conditional on first glyph and word position; compare with/without previous-word final; 500 within-line permutation controls",
      "permutations":permutations,
      "counts":{"eligible_pages":len(assignment),"events":len(events),
        "out_of_fold_pages":len(out_pages),"out_of_fold_events":total,
        "permutable_line_groups":len(active),"permutable_events":sum(map(len,active))},
      "observed_gain_bits_first_plus_position_vs_plus_previous_final":observed,
      "page_cluster_bootstrap_95ci_bits":{"iterations":bootstrap_iterations,
        "ci95_bits":_bootstrap(page_losses,bootstrap_iterations)},
      "permutation_null":{"replicates":len(null),"mean_bits":mean_null,
        "sd_bits":(sum((x-mean_null)**2 for x in null)/(len(null)-1))**.5 if len(null)>1 else 0,
        "q025_bits":null_sorted[int(.025*(len(null_sorted)-1))] if null else None,
        "median_bits":null_sorted[len(null_sorted)//2] if null else None,
        "q975_bits":null_sorted[int(.975*(len(null_sorted)-1))] if null else None,
        "empirical_one_sided_p":p},
      "folds":folds,
      "guardrails":["Only words with at least two glyphs are included.",
        "First word on each line is excluded.",
        "Both models condition on the next word's first glyph and coarse word position.",
        "The context model additionally conditions on the previous word's final glyph.",
        "Permutation preserves each line's multiset of previous-word-final glyphs.",
        "This is a predictive test, not a decipherment."]}
