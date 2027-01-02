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


class MorphGen3:
    """H57: морфослой + дискурс: жанровая стратификация, class-bigram,
    recent-reuse, стыковой буст β_q (prev ye -> q-root)."""

    def __init__(self, pages, alpha=0.01, rho=0.034, beta_q=2.0, drift=0.06, rng=None):
        # pages: list of (genre, [line(words)])
        import random as _r
        from collections import Counter, defaultdict
        self.rng = rng or _r.Random()
        self.alpha = alpha
        self.rho = rho
        self.beta_q = beta_q
        self.drift = drift
        G = defaultdict(lambda: {
            "rootw": Counter(), "tails": defaultdict(Counter),
            "bigram": Counter(), "start": Counter(), "nonm": Counter(),
            "n": 0, "nm": 0, "lines": [], "pages": []})
        for genre, lines in pages:
            g = G[genre]
            g["pages"].append([len(ln) for ln in lines if ln])
            for ln in lines:
                if ln: g["lines"].append(len(ln))
            for ln in lines:
                prev = None
                for w in ln:
                    r = root_of(w)
                    cls = r or "NONM"
                    g["n"] += 1
                    if prev: g["bigram"][(prev, cls)] += 1
                    else: g["start"][cls] += 1
                    if r:
                        g["rootw"][r] += 1
                        g["tails"][r][w[len(r):]] += 1
                    else:
                        g["nonm"][w] += 1
                        g["nm"] += 1
        self.G = dict(G)
        gt = Counter()
        for genre, g in self.G.items(): gt[genre] = g["n"]
        self.genres = list(gt)
        self.gw = [gt[x] for x in self.genres]
        self.global_tail = Counter()
        for g in self.G.values():
            for r in g["tails"]: self.global_tail.update(g["tails"][r])
        tot_g = sum(self.global_tail.values())
        self.gtail_share = {t: c / tot_g for t, c in self.global_tail.items()}
        self.all_roots = ROOTS
        self._cache = {}
        mk = defaultdict(Counter); start = Counter()
        for genre, lines in pages:
            for ln in lines:
                for w in ln:
                    if not w: continue
                    start[w[0]] += 1
                    for a, b in zip(w, w[1:]): mk[a][b] += 1
        self.mk, self.start = mk, start

    def _novel(self, g):
        n = self.rng.choices([4,5,6,7],[1,4,4,2])[0]
        ch = self.rng.choices(list(self.start), list(self.start.values()))[0]
        s = ch
        for _ in range(n-1):
            nxt = self.mk.get(s[-1])
            if not nxt: break
            s += self.rng.choices(list(nxt), list(nxt.values()))[0]
        return s

    def _word(self, g, prev):
        genre = self.G[g]
        # root by class-bigram given prev class
        pcl = root_of(prev) if prev else None
        if pcl is None and prev is not None: pcl = "NONM"
        morph_share = 1 - genre["nm"] / max(1, genre["n"])
        if self.rng.random() < morph_share:
            if pcl:
                dist = {r: genre["bigram"][(pcl, r)] for r in self.all_roots}
            else:
                dist = {r: genre["start"].get(r, 0) + 1 for r in self.all_roots}
            if not any(dist.values()):
                dist = dict(genre["rootw"])
            if prev and prev[-1] in "ye":
                for r in ("qok", "qot"): dist[r] = dist.get(r, 0) * self.beta_q + 1e-9
            rs = list(dist); ws = [max(0.0, v) for v in dist.values()]
            r = self.rng.choices(rs, ws)[0]
            tails = genre["tails"][r]
            if tails:
                ts = list(tails)
                wts = [tails[t] + self.alpha * sum(tails.values()) * self.gtail_share.get(t, 1e-9) for t in ts]
                w = r + self.rng.choices(ts, wts)[0]
            else:
                t = self.rng.choices(list(self.gtail_share), list(self.gtail_share.values()))[0]
                w = r + t
        else:
            if self.rng.random() < self.drift or not genre["nonm"]:
                w = self._novel(g)
            else:
                nw = list(genre["nonm"])
                w = self.rng.choices(nw, [genre["nonm"][x] for x in nw])[0]
        return w

    def gen(self, total_words):
        out, made = [], 0
        while made < total_words:
            genre = self.rng.choices(self.genres, self.gw)[0]
            g = self.G[genre]
            pl = self.rng.choice(g["pages"]) if g["pages"] else [7]*20
            lines = []
            for L in pl:
                ln, prev = [], None
                recent = []
                for _ in range(L):
                    if recent and self.rng.random() < self.rho:
                        w = self.rng.choice(recent[-8:])
                    else:
                        w = self._word(genre, prev)
                    ln.append(w); recent.append(w); prev = w
                lines.append(ln)
            out.extend(lines)
            made += sum(len(x) for x in lines)
        return out


class MorphGen4(MorphGen3):
    """H57+: прямой стык P(q|prev_y/e)=0.259, P(q|иначе)=0.067 (корпусное
    измерение) + сплющивание редких хвостов (count^gamma) для hapax-хоста."""

    def __init__(self, pages, alpha=0.01, rho=0.034, drift=0.05, gamma=0.7, rng=None):
        super().__init__(pages, alpha=alpha, rho=rho, beta_q=2.0, drift=drift, rng=rng)
        self.gamma = gamma
        self.py, self.p0 = 0.259, 0.067
        self._qsplit_cache = {}
        self._tcache4 = {}

    def _root_dist(self, g, prev, pcl):
        genre = self.G[g]
        # токены qok/qot по жанру
        qk, qt = genre["rootw"].get("qok", 0), genre["rootw"].get("qot", 0)
        qtot = qk + qt
        morph_share = 1 - genre["nm"] / max(1, genre["n"])
        pq = self.py if (prev and prev[-1] in "ye") else self.p0
        pq = min(pq, morph_share * 0.9)
        rest = max(0.0, morph_share - pq)
        if pcl:
            base = {r: genre["bigram"][(pcl, r)] for r in self.all_roots if r not in ("qok", "qot")}
        else:
            base = {r: genre["start"].get(r, 0) + genre["rootw"].get(r, 0) for r in self.all_roots if r not in ("qok", "qot")}
        if not any(base.values()):
            base = {r: genre["rootw"].get(r, 0) + 1 for r in self.all_roots if r not in ("qok", "qot")}
        tot = sum(base.values())
        dist = {r: rest * v / tot for r, v in base.items()}
        if qtot > 0:
            dist["qok"] = pq * qk / qtot
            dist["qot"] = pq * qt / qtot
        dist["NONM"] = 1 - morph_share
        return dist

    def _tail4(self, g, r):
        key = (g, r)
        if key not in self._tcache4:
            genre = self.G[g]
            tails = genre["tails"][r]
            ts = list(tails) if tails else list(self.gtail_share)
            ws = [(tails[t] ** self.gamma if tails else 1.0) + self.alpha for t in ts]
            self._tcache4[key] = (ts, ws)
        return self._tcache4[key]

    def gen(self, total_words):
        import random as _r
        out, made = [], 0
        while made < total_words:
            genre = self.rng.choices(self.genres, self.gw)[0]
            g = self.G[genre]
            pl = self.rng.choice(g["pages"])
            lines = []
            for L in pl:
                ln, prev, recent = [], None, []
                for _ in range(L):
                    if recent and self.rng.random() < self.rho:
                        w = self.rng.choice(recent[-8:])
                    else:
                        pcl = root_of(prev) if prev else None
                        if pcl is None and prev is not None: pcl = "NONM"
                        dist = self._root_dist(genre, prev, pcl)
                        cls = self.rng.choices(list(dist), [max(0.0, v) for v in dist.values()])[0]
                        if cls == "NONM":
                            if self.rng.random() < self.drift or not g["nonm"]:
                                w = self._novel(g)
                            else:
                                nw = list(g["nonm"])
                                ww = [g["nonm"][x] ** 0.8 for x in nw]
                                w = self.rng.choices(nw, ww)[0]
                        else:
                            ts, ws = self._tail4(genre, cls)
                            w = cls + self.rng.choices(ts, ws)[0]
                        ln.append(w); recent.append(w); prev = w
                if ln: lines.append(ln)
            out.extend(lines)
            made += sum(len(x) for x in lines)
        return out


class MorphGen5(MorphGen4):
    """H57++: СТРАНИЧНАЯ связность — единица генерации = фолио (реальные
    составы строк), внутри страницы липкость словаря (Дирихле с концентрацией
    C по жанровой базе) = цепочки E1/E2; стыковое правило Gen4 сохраняется."""

    def __init__(self, pages_by_folio, alpha=0.01, rho=0.034, drift=0.03,
                 C=100.0, rng=None):
        # pages_by_folio: [(genre, [line(words), ...]), ...] настоящие фолио
        super().__init__([(g, [ln]) for g, lns in pages_by_folio for ln in lns if ln],
                         alpha=alpha, rho=rho, drift=drift, gamma=1.0, rng=rng)
        self.C = C
        self.folios = pages_by_folio
        self._dir_cache = {}

    def _page_dist(self, g):
        import math as _m
        if g not in self._dir_cache:
            genre = self.G[g]
            pd = {}
            C = self.C
            for r in self.all_roots:
                tails = genre["tails"][r]
                if not tails: continue
                tot = sum(tails.values())
                base = [ (tails[t] + C * self.gtail_share.get(t, 1e-6)) for t in tails ]
                # дирихле-выборка не нужна — детерминированно по странице:
                # тянем гамма-шум
                import random as _r
                gs = [x * (self.rng.random() ** 0 + 1) for x in base]  # placeholder
                pd[r] = (list(tails), base)
            # nonm page vocab: тяжёлый хвост — выбор типа с вероятностью
            # reuse внутри страницы
            nw = list(genre["nonm"])
            nwt = [genre["nonm"][x] for x in nw]
            pd["NONM"] = (nw, nwt)
            self._dir_cache[g] = pd
        return self._dir_cache[g]

    def gen(self, total_words):
        # порядок фолио как в корпусе (детерминированный список с shuffle по rng)
        order = self.folios[:]
        self.rng.shuffle(order)
        out, made, i = [], 0, 0
        while made < total_words:
            genre, lns = order[i % len(order)]; i += 1
            pd = self._page_dist(genre)
            g = self.G[genre]
            prev = None
            page_lines = []
            sticky = {}  # слово -> вес повтора в этой странице
            for ln0 in lns:
                ln = []
                for _ in range(len(ln0)):
                    if prev is not None and sticky and self.rng.random() < self.rho * 3:
                        ws = list(sticky); w = self.rng.choices(ws, [sticky[x] for x in ws])[0]
                    else:
                        pcl = root_of(prev) if prev else None
                        if pcl is None and prev is not None: pcl = "NONM"
                        dist = self._root_dist(genre, prev, pcl)
                        cls = self.rng.choices(list(dist), [max(0.0, v) for v in dist.values()])[0]
                        if cls == "NONM":
                            if self.rng.random() < self.drift or not g["nonm"]:
                                w = self._novel(g)
                            else:
                                ts, wts = pd["NONM"]
                                w = self.rng.choices(ts, [x ** 0.9 for x in wts])[0]
                        elif cls in pd:
                            ts, wts = pd[cls]
                            w = cls + self.rng.choices(ts, [x ** 0.85 for x in wts])[0]
                        else:
                            ts, wts = pd["NONM"]
                            w = self.rng.choices(ts, [x ** 0.9 for x in wts])[0]
                        sticky[w] = sticky.get(w, 1) + 1.6
                    ln.append(w)
                    prev = w
                if ln: page_lines.append(ln)
            out.extend(page_lines)
            made += sum(len(x) for x in page_lines)
        return out


class MorphGen6(MorphGen5):
    """H57+++: coinage-слой — аттестованные двойные орфографии как
    монетизация вариантов (H46/H48/H49): ain<->aiin, e<->ee, ol<->eol,
    or<->eor применяются к хвосту с вероятностью p_noise."""

    def __init__(self, pages_by_folio, p_noise=0.15, **kw):
        super().__init__(pages_by_folio, **kw)
        self.p_noise = p_noise

    def _noisify(self, w):
        import random as _r
        if self.rng.random() >= self.p_noise:
            return w
        subs = [("ain", "aiin"), ("aiin", "ain"), ("ol", "eol"), ("or", "eor"),
                ("eedy", "edy"), ("edy", "eedy"), ("ey", "eey"), ("eey", "ey")]
        _r_local = self.rng
        _r_local.shuffle(subs)
        for a, b in subs:
            if w.endswith(a) and not w.endswith(b):
                return w[: len(w) - len(a)] + b
        return w

    def gen(self, total_words):
        lines = super().gen(total_words)
        for ln in lines:
            for i, w in enumerate(ln):
                ln[i] = self._noisify(w)
        return lines


class MorphGen7(MorphGen5):
    """H58: страничный core (без возврата, hot-first) + глобальный coinage.

    Структура рукописи (измерено): 539 hot-типов держат 33k токенов;
    5862 hapax = монетизация; mid-слой мал (1959). Resampling пула даёт
    раздутый mid (типов ~12k) — механизм: неморф-слот страницы берётся
    из core страницы (48 типов, приоритет hot) или это НОВОЕ имя
    (глобально уникальное); морф-хвосты без плюрализации."""

    def __init__(self, pages_by_folio, k_core=48, d_coin=0.25, theta=0.8, rng=None, **kw):
        super().__init__(pages_by_folio, rng=rng, **kw)
        self.k_core = k_core
        self.d_coin = d_coin
        self.theta = theta
        self.used = set()

    def _novel_unique(self, g):
        for _ in range(12):
            w = self._novel(g)
            if w not in self.used:
                self.used.add(w)
                return w
        return w + "e"

    def gen(self, total_words):
        order = self.folios[:]
        self.rng.shuffle(order)
        out, made, i = [], 0, 0
        while made < total_words:
            genre, lns = order[i % len(order)]; i += 1
            g = self.G[genre]
            pool = list(g["nonm"])
            weights = [g["nonm"][x] ** self.theta for x in pool]
            core, chosen = [], set()
            for _ in range(min(self.k_core, len(pool))):
                cand = self.rng.choices(pool, weights)[0]
                tries = 0
                while cand in chosen and tries < 20:
                    cand = self.rng.choices(pool, weights)[0]; tries += 1
                if cand not in chosen:
                    chosen.add(cand); core.append(cand)
            core_w = [g["nonm"][x] ** self.theta for x in core]
            prev = None
            page_lines = []
            for ln0 in lns:
                ln = []
                for _ in range(len(ln0)):
                    pcl = root_of(prev) if prev else None
                    if pcl is None and prev is not None: pcl = "NONM"
                    dist = self._root_dist(genre, prev, pcl)
                    cls = self.rng.choices(list(dist), [max(0.0, v) for v in dist.values()])[0]
                    if cls == "NONM":
                        if self.rng.random() < self.d_coin or not core:
                            w = self._novel_unique(genre)
                        else:
                            w = self.rng.choices(core, core_w)[0]
                            self.used.add(w)
                        if self.rng.random() < self.drift:
                            w = self._novel_unique(genre)
                    else:
                        ts, wts = self._tail4(genre, cls)
                        w = cls + self.rng.choices(ts, [x ** 1.0 for x in wts])[0]
                    ln.append(w); prev = w
                if ln: page_lines.append(ln)
            out.extend(page_lines)
            made += sum(len(x) for x in page_lines)
        return out
