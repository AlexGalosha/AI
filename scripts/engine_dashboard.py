"""Живой дашборд статуса движка KIRCHER.

Читает results/kircher/{state.json,ledger.jsonl} (движок обновляет их по мере
работы), проверяет живость процесса по /proc (cmdline содержит kircher+evolve),
отдаёт автообновляемую страницу со статусом/прогрессом/последними испытаниями.

Запуск: .venv/bin/python scripts/engine_dashboard.py [--port 8080]
"""
from __future__ import annotations

import argparse
import json
import os
import time
from collections import defaultdict
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIR = ROOT / "results/kircher"
STATE = KIR / "state.json"
LEDGER = KIR / "ledger.jsonl"
# Диапазон текущего прогона определяется при старте дашборда: если движок
# работает/только что запущен — старт = текущее поколение, цель = старт + 100.
_TARGET_ENV = os.environ.get("KIRCHER_TARGET_GEN")
_START_ENV = os.environ.get("KIRCHER_START_GEN")
if _START_ENV and _TARGET_ENV:
    START_GEN, TARGET_GEN = int(_START_ENV), int(_TARGET_ENV)
else:
    try:
        _g = json.loads(STATE.read_text(encoding="utf-8")).get("generation")
    except Exception:
        _g = None
    START_GEN = int(_g) if isinstance(_g, int) else 426
    TARGET_GEN = START_GEN + 100


def engine_alive() -> bool:
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            cmd = Path(f"/proc/{pid}/cmdline").read_bytes()
        except OSError:
            continue
        if b"kircher" in cmd and b"evolve" in cmd:
            return True
    return False


def read_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def read_ledger() -> list[dict]:
    recs: list[dict] = []
    try:
        with LEDGER.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        recs.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    except OSError:
        pass
    return recs


def parse_ts(ts: str) -> datetime | None:
    try:
        return datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return None


def snapshot() -> dict:
    st = read_state()
    recs = read_ledger()
    gen = st.get("generation")
    alive = engine_alive()
    finished = (gen is not None and gen >= TARGET_GEN) or (not alive and bool(recs))
    per_gen_ts: dict[int, list[datetime]] = defaultdict(list)
    for r in recs[-400:]:
        d = parse_ts(r.get("ts", ""))
        if d is not None:
            per_gen_ts[r.get("generation")].append(d)
    recent_gens = sorted(g for g in per_gen_ts if g and g > START_GEN)[-12:]
    eta = None
    rate = None
    if len(recent_gens) >= 2:
        t0 = min(min(per_gen_ts[g]) for g in recent_gens)
        t1 = max(max(per_gen_ts[g]) for g in recent_gens)
        if (t1 - t0).total_seconds() > 0 and len(recent_gens) > 1:
            rate = (t1 - t0).total_seconds() / (len(recent_gens) - 1)
            if gen is not None and alive and rate > 0:
                remain = max(0, TARGET_GEN - gen)
                eta = round(remain * rate / 60, 1)
    last = []
    for r in recs[-14:]:
        last.append({
            "id": r.get("id"), "family": r.get("family"), "gen": r.get("generation"),
            "composite": r.get("composite"), "verdict": r.get("verdict"),
            "reasons": (r.get("reasons") or [])[:3],
            "profile": (r.get("metrics") or {}).get("junction_profile_dist"),
            "ts": r.get("ts"),
        })
    best: dict[str, dict] = {}
    for r in recs:
        fam = r.get("family")
        comp = r.get("composite")
        if fam and isinstance(comp, (int, float)) and (fam not in best or comp < best[fam]["composite"]):
            best[fam] = {"composite": round(comp, 3), "id": r.get("id"),
                         "params": r.get("params"),
                         "profile": (r.get("metrics") or {}).get("junction_profile_dist")}
    by_verdict: dict[str, int] = defaultdict(int)
    run3 = [r for r in recs if (r.get("generation") or 0) > START_GEN]
    for r in run3:
        by_verdict[r.get("verdict", "?")] += 1
    best3 = None
    if run3:
        ok = [r for r in run3 if isinstance(r.get("composite"), (int, float))]
        if ok:
            b = min(ok, key=lambda r: r["composite"])
            best3 = {"family": b["family"], "composite": round(b["composite"], 3),
                     "id": b["id"], "params": b.get("params"),
                     "profile": (b.get("metrics") or {}).get("junction_profile_dist")}
    return {
        "alive": alive, "finished": finished, "generation": gen,
        "target": TARGET_GEN, "start": START_GEN,
        "progress": None if gen is None else max(0, min(100, round(100 * (gen - START_GEN) / (TARGET_GEN - START_GEN)))),
        "trials_total": len(recs), "trials_run3": len(run3),
        "verdicts_run3": dict(by_verdict),
        "rate_sec_per_gen": round(rate, 1) if rate else None,
        "eta_min": eta,
        "best_run3": best3,
        "best_by_family": best,
        "last": last,
        "now": datetime.now().strftime("%H:%M:%S"),
    }


HTML = """<!doctype html><html lang="ru"><head><meta charset="utf-8">
<title>KIRCHER — статус прогона</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
 body{background:#101418;color:#d8e0e8;font-family:ui-monospace,Consolas,monospace;margin:24px}
 h1{font-size:20px;margin:0 0 4px} .sub{color:#7f8ea0;font-size:12px;margin-bottom:16px}
 .badge{display:inline-block;padding:3px 12px;border-radius:12px;font-weight:bold}
 .run{background:#1d4d2b;color:#7ee2a8}.done{background:#4d3a1d;color:#ffd479}.stop{background:#4d1d1d;color:#ff9c9c}
 .bar{height:18px;background:#1c2430;border-radius:9px;overflow:hidden;margin:10px 0 4px;max-width:720px}
 .bar>div{height:100%;background:linear-gradient(90deg,#2f6f4f,#57c48f)}
 table{border-collapse:collapse;font-size:12.5px;margin-top:10px;max-width:100%}
 td,th{padding:4px 9px;border-bottom:1px solid #222c38;text-align:left;white-space:nowrap}
 th{color:#8fa2b6;font-weight:600} td.num{text-align:right}
 .rej{color:#ff9c9c}.acc{color:#7ee2a8}.mut{color:#7f8ea0}
 .grid{display:flex;gap:28px;flex-wrap:wrap}.card{min-width:280px}
 h2{font-size:14px;color:#9fb3c8;margin:22px 0 4px}
 .kv{font-size:13px;line-height:1.7}
</style></head><body>
<h1>KIRCHER — прогон 3 (профильная цель junction_profile_dist)</h1>
<div class="sub">обновляется каждые 3 с · цель: поколение 526 (старт 426) · <span id="now"></span></div>
<div><span id="badge" class="badge">…</span> <span id="eta" class="mut"></span></div>
<div class="bar"><div id="fill" style="width:0%"></div></div>
<div class="sub" id="barlabel"></div>
<div class="grid">
 <div class="card"><h2>Сводка прогона 3</h2><div id="sum" class="kv"></div></div>
 <div class="card"><h2>Лучшее в прогоне 3</h2><div id="best3" class="kv"></div></div>
 <div class="card"><h2>Рекорды по классам (всего)</h2><div id="bestfam"></div></div>
</div>
<h2>Последние испытания</h2>
<table id="last"><tr><th>#</th><th>покол.</th><th>класс</th><th>composite</th><th>профиль</th><th>вердикт</th><th>причины</th><th>время</th></tr></table>
<script>
function fmt(x,d=3){return (x===null||x===undefined)?"—":(+x).toFixed(d)}
async function tick(){
 try{
  const s=await (await fetch('/api?'+Date.now())).json();
  now.textContent='сейчас '+s.now;
  const b=document.getElementById('badge');
  if(s.finished){b.textContent='ЗАВЕРШЁН';b.className='badge done';
    document.getElementById('eta').textContent='прогон 3 закончен: '+s.trials_run3+' испытаний, поколение '+s.generation;}
  else if(s.alive){b.textContent='РАБОТАЕТ';b.className='badge run';
    document.getElementById('eta').textContent=s.eta_min?('осталось ≈'+s.eta_min+' мин ('+s.rate_sec_per_gen+' с/поколение)'):'';}
  else{b.textContent='НЕ ЗАПУЩЕН';b.className='badge stop';document.getElementById('eta').textContent='';}
  fill.style.width=(s.progress||0)+'%';
  barlabel.textContent='поколение '+(s.generation??'—')+' из '+s.target+'  ·  '+s.trials_total+' испытаний всего';
  sum.innerHTML='испытаний в прогоне 3: <b>'+s.trials_run3+'</b><br>вердикты: '+
    Object.entries(s.verdicts_run3||{}).map(([k,v])=>k+': '+v).join(', ');
  const b3=s.best_run3;
  best3.innerHTML=b3?('composite <b>'+fmt(b3.composite)+'</b> — '+b3.family+' #'+b3.id+
     '<br>профиль: '+fmt(b3.profile)+' (цель 0.463)'+
     '<br><span class="mut">'+JSON.stringify(b3.params)+'</span>'):'—';
  let rows='';
  for(const [f,v] of Object.entries(s.best_by_family||{}))
    rows+='<tr><td>'+f+'</td><td class="num">'+fmt(v.composite)+'</td><td class="num">'+fmt(v.profile)+
          '</td><td>#'+v.id+'</td></tr>';
  bestfam.innerHTML='<table><tr><th>класс</th><th>composite</th><th>профиль</th><th>#</th></tr>'+rows+'</table>';
  const t=document.getElementById('last');
  while(t.rows.length>1)t.deleteRow(1);
  for(const r of (s.last||[]).reverse()){
    const tr=t.insertRow();
    tr.innerHTML='<td>'+(r.id??'')+'</td><td>'+(r.gen??'')+'</td><td>'+(r.family??'')+
      '</td><td class="num">'+fmt(r.composite)+'</td><td class="num">'+fmt(r.profile)+
      '</td><td class="'+(r.verdict==='accepted'?'acc':'rej')+'">'+(r.verdict??'')+
      '</td><td class="mut">'+(r.reasons||[]).join('; ')+'</td><td class="mut">'+(r.ts??'')+'</td>';
  }
 }catch(e){document.getElementById('eta').textContent='ошибка: '+e;}
 setTimeout(tick,3000);
}
tick();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/api"):
            body = json.dumps(snapshot(), ensure_ascii=False).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
        else:
            self._send(200, HTML.encode("utf-8"), "text/html; charset=utf-8")

    def log_message(self, *args) -> None:  # тишина в логе
        pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("0.0.0.0", a.port), Handler)
    print(f"дашборд: http://0.0.0.0:{a.port}  (state={STATE.exists()}, ledger={LEDGER.exists()})")
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
