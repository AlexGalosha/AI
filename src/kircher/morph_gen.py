"""H56: морфологический генератор (сверху вниз из attested-морфологии H33–H54).

Модель: слово = [корень + хвост] (48% потока) с корневзвешенным
выбором хвоста (Dirichlet-сглаживание глобальным пулом — редкие
комбинации разрешены) ИЛИ слово из неморфологического пула
(keyless/меры/native/прочие, эмпирика). Строки — по эмпирическому
распределению длин строк корпуса.
"""
from __future__ import annotations
import random
from collections import Counter, defaultdict

ROOTS = ["qok", "qot", "lch", "ch", "sh", "ot", "ok"]
_ROOTS_BY_LEN = sorted(ROOTS, key=len, reverse=True)


def root_of(w: str) -> str | None:
    for r in _ROOTS_BY_LEN:
        if w.startswith(r) and len(w) > len(r):
            return r
    return None


class MorphGen:
    def __init__(self, words: list[str], lines_len: list[int], alpha: float = 0.01,
                 rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.alpha = alpha
        tails = defaultdict(Counter)
        root_w = Counter()
        nonmorph = Counter()
        for w in words:
            r = root_of(w)
            if r:
                tails[r][w[len(r):]] += 1
                root_w[r] += 1
            else:
                nonmorph[w] += 1
        self.morph_share = sum(root_w.values()) / len(words)
        self.tails = dict(tails)
        self.global_tail = Counter()
        for r in tails:
            self.global_tail.update(tails[r])
        tot_g = sum(self.global_tail.values())
        self.gtail_share = {t: c / tot_g for t, c in self.global_tail.items()}
        self.root_tot = {r: sum(tails[r].values()) for r in tails}
        self.roots = list(tails)
        self.root_wlist = [root_w[r] for r in self.roots]
        nw = list(nonmorph)
        self.nm_words = nw
        self.nm_w = [nonmorph[w] for w in nw]
        self.line_pool = lines_len[:]
        self._tail_cache = {}

    def _tail_dist(self, r):
        # лениво: кэш сглаженного распределения (детерминирован по seed не нужен —
        # сглаживание фиксировано, выборка стохастична)
        if r not in self._tail_cache:
            ts = list(self.tails[r])
            ws = [self.tails[r][t] + self.alpha * self.root_tot[r] * self.gtail_share.get(t, self._novel_w())
                  for t in ts]
            self._tail_cache[r] = (ts, ws)
        return self._tail_cache[r]

    def _novel_w(self):
        return 1e-6 / max(1, len(self.global_tail))

    def gen_word(self) -> str:
        if self.rng.random() < self.morph_share:
            r = self.rng.choices(self.roots, self.root_wlist)[0]
            ts, ws = self._tail_dist(r)
            return r + self.rng.choices(ts, ws)[0]
        return self.rng.choices(self.nm_words, self.nm_w)[0]

    def gen_lines(self, n_words: int) -> list[list[str]]:
        out, made = [], 0
        while made < n_words:
            L = self.rng.choice(self.line_pool)
            line = [self.gen_word() for _ in range(L)]
            out.append(line)
            made += len(line)
        return out


class MorphGen2(MorphGen):
    """H56+: морфология + морф-окончательные сцепления (y|q) + hapax-дрейф.

    1) tail_bias: сглаживание хвостов на морф-окне (y, e, d, ai..) с
       усилением, если следующее слово корня qok/qot (аттестованное
       склейка-поведение);
    2) drift: доля novel-слов = доля hapax корпуса (новое [корень+случайный
       хвост] либо случайная буквенная форма по глиф-марковому(1) скелету).
    """

    def __init__(self, words, lines_len, alpha=0.01, beta=1.5, drift=0.0,
                 rng=None):
        super().__init__(words, lines_len, alpha=alpha, rng=rng)
        self.beta = beta
        self.drift = drift
        self.qroots = {"qok", "qot"}
        # глиф-марков(1) для novel-скелетов
        self.mk = defaultdict(Counter)
        self.start = Counter()
        for w in words:
            if not w: continue
            self.start[w[0]] += 1
            for a, b in zip(w, w[1:]):
                self.mk[a][b] += 1

    def _tail_dist2(self, r, next_q):
        key = (r, next_q)
        if key not in self._tail_cache:
            ts = list(self.tails[r])
            ws = []
            for t in ts:
                w0 = self.tails[r][t] + self.alpha * self.root_tot[r] * self.gtail_share.get(t, 1e-9)
                if next_q and t[-1] in "ye":
                    w0 *= self.beta
                ws.append(w0)
            self._tail_cache[key] = (ts, ws)
        return self._tail_cache[key]

    def gen_word_after(self, next_root):
        # выбор слова, зная корень СЛЕДУЮЩЕГО (для аттестованного стыка)
        if self.rng.random() < self.morph_share:
            r = self.rng.choices(self.roots, self.root_wlist)[0]
            ts, ws = self._tail_dist2(r, next_root in self.qroots)
            w = r + self.rng.choices(ts, ws)[0]
        else:
            w = self.rng.choices(self.nm_words, self.nm_w)[0]
        if self.rng.random() < self.drift:
            if self.rng.random() < 0.6:
                r = self.rng.choices(self.roots, self.root_wlist)[0]
                t = self.rng.choices(list(self.global_tail))[0] if self.global_tail else "edy"
                return r + t
            n = self.rng.choices([5, 6, 7], [4, 4, 2])[0]
            ch = self.rng.choices(list(self.start), list(self.start.values()))[0]
            s = ch
            for _ in range(n - 1):
                nxt = self.mk.get(s[-1])
                if not nxt: break
                s += self.rng.choices(list(nxt), list(nxt.values()))[0]
            return s
        return w

    def gen_lines(self, n_words):
        out, made = [], 0
        while made < n_words:
            L = self.rng.choice(self.line_pool)
            line = []
            for i in range(L):
                line.append(self.gen_word_after(None))
            # второй проход не делаем; next-root учтём ниже
            out.append(line)
            made += L
        # усиление стыка: пост-замена хвостов на y/e перед q-start словами
        for ln in out:
            for i in range(len(ln) - 1):
                nxt = ln[i + 1]
                if nxt[:3] in ("qok", "qot") and self.rng.random() < (self.beta - 1):
                    if self.rng.random() < 0.5 and ln[i][-1] not in "ye":
                        r = root_of(ln[i])
                        if r:
                            ln[i] = r + self.rng.choice("edy" if r in self.qroots else "y")
        return out
