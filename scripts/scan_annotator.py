"""Веб-инструмент для разметки границ слов на сканах (стандартная библиотека, без установки).

Запуск:  .venv/bin/python scripts/scan_annotator.py --port 8765
Открыть страницу в браузере. Слева скан страницы, справа строки транскрипции (ZL3b).

Как работать:
  1. Выберите страницу и строку справа.
  2. Кликайте на скане место пробела между словами по порядку: первый клик — граница между
     словом 1 и 2, второй — между 2 и 3 и т. д. Слоты показываются справа.
  3. Границы, помеченные в транскрипции как неопределённые (<->), сохраняются с типом 'u'.
     Их лучше не считать в анализе; кликать можно, но тип сохранён.
  4. Клавиши: n — сохранить строку и перейти к следующей; p — предыдущая; z — отменить последний клик;
     s — пропустить строку (слова не размечены, тип 'skip').
Результат: results/scans/annotations.jsonl (одна запись на строку; повторное сохранение заменяет).
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
ZL = ROOT / "data" / "raw" / "ZL3b-n.txt"
DOCS = ROOT / "docs"
OUT = ROOT / "results" / "scans" / "annotations.jsonl"
UNC = "\u0001"


def load_lines():
    """Строки транскрипции: {page: [{id, tokens, bounds}]}; bounds: 'c' — определённый, 'u' — <->."""
    pages: dict[str, list] = {}
    pat = re.compile(r"^<(f\d+[rv]\d*)\.(\d+)[^>]*>\s*(.*)$")
    for raw in ZL.read_text(encoding="utf-8", errors="replace").splitlines():
        m = pat.match(raw)
        if not m:
            continue
        page, num, text = m.group(1), m.group(2), m.group(3)
        t = re.sub(r"<!.*?>", "", text)
        t = re.sub(r"<@[^>]*>", "", t)
        t = t.replace("<%>", "").replace("<$>", "").replace("<->", UNC).replace("<~>", UNC)
        t = re.sub(r"\[([^\]]*)\]", lambda mm: mm.group(1).split(":")[0], t)
        t = re.sub(r"\{([^}]*)\}", r"\1", t)
        t = re.sub(r"\s+", "", t).replace("/", "")
        parts = re.split(r"(\u0001|[.,])", t)
        tokens, bounds = [], []
        pending_unc = False
        for piece in parts:
            if piece == UNC:
                pending_unc = True
            elif piece in (".", ","):
                pass
            elif piece == "":
                continue
            else:
                if tokens:
                    bounds.append("u" if pending_unc else "c")
                tokens.append(piece)
                pending_unc = False
        if tokens:
            pages.setdefault(page, []).append({"id": f"{page}.{num}", "tokens": tokens, "bounds": bounds})
    return pages


def scans():
    """Страницы со сканами в виде ключей транскрипции (f2r для docs/2r.jpg)."""
    return sorted("f" + Path(p).stem for p in glob.glob(str(DOCS / "*.jpg")))


def read_saved():
    recs = {}
    if OUT.exists():
        for line in OUT.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                recs[r["line"]] = r
    return recs


def save_record(rec: dict):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    recs = read_saved()
    recs[rec["line"]] = rec
    with OUT.open("w", encoding="utf-8") as f:
        for r in recs.values():
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


HTML = """<!doctype html><html lang="ru"><head><meta charset="utf-8">
<title>Разметка пробелов на скане</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;display:flex;height:100vh}
#left{flex:1;overflow:auto;background:#222;position:relative}
#imgwrap{position:relative;display:inline-block;cursor:crosshair}
#img{display:block;max-width:none}
.dot{position:absolute;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;background:#e00;pointer-events:none}
.dot.u{background:#fa0}
#right{width:460px;overflow:auto;padding:10px;border-left:1px solid #ccc}
.line{padding:4px 6px;border-radius:4px;cursor:pointer;font-family:monospace;font-size:13px}
.line.sel{background:#dde}
.line.done{color:#070}
.line.skip{color:#999}
.tok{display:inline-block;padding:2px 4px;border:1px solid #bbb;border-radius:3px;margin:2px}
.slot{display:inline-block;width:18px;height:18px;border-radius:9px;background:#eee;vertical-align:middle;text-align:center;font-size:11px;line-height:18px;margin:0 1px}
.slot.set{background:#e00;color:#fff}
.slot.u{border:2px dashed #fa0}
#status{margin:8px 0;font-size:13px;color:#333}
button{margin-right:4px}
</style></head><body>
<div id="left"><div id="imgwrap"><img id="img"></div></div>
<div id="right">
 <div>Страница: <select id="page"></select></div>
 <div id="status"></div>
 <div>
  <button id="prev">← p</button><button id="undo">отменить z</button>
  <button id="skip">пропустить s</button><button id="save">сохранить и далее n →</button>
 </div>
 <div id="cur" style="margin-top:10px"></div>
 <hr><div id="lines"></div>
</div>
<script>
let data = null, sel = 0, clicks = {}, saved = {}, imgW = 1, imgH = 1;
const $ = id => document.getElementById(id);
async function api(path, opt){ const r = await fetch(path, opt); return r.json(); }
async function loadPage(p){
  data = await api('/api/page?p=' + encodeURIComponent(p));
  saved = data.saved; clicks = {};
  for (const l of data.lines){ if (saved[l.id]) clicks[l.id] = saved[l.id].clicks || []; }
  $('img').src = data.img;
  sel = 0; renderAll();
}
function renderAll(){
  const box = $('lines'); box.innerHTML = '';
  data.lines.forEach((l,i) => {
    const d = document.createElement('div');
    const st = saved[l.id] ? saved[l.id].status : '';
    d.className = 'line ' + (i===sel?'sel ':'') + (st==='done'?'done':'') + (st==='skip'?'skip':'');
    d.textContent = l.id + '  ' + l.tokens.join(' ');
    d.onclick = () => { sel = i; renderAll(); };
    box.appendChild(d);
  });
  renderCur(); renderDots();
  $('status').textContent = 'Строка ' + (sel+1) + ' из ' + data.lines.length + '. Размечено: ' +
    Object.values(saved).filter(r=>r.status==='done').length + ', пропущено: ' + Object.values(saved).filter(r=>r.status==='skip').length;
}
function renderCur(){
  const l = data.lines[sel]; if(!l) return;
  const c = clicks[l.id] || [];
  let h = '<b>' + l.id + '</b><br>';
  l.tokens.forEach((t,i) => {
    h += '<span class="tok">' + t + '</span>';
    if (i < l.bounds.length){
      const set = i < c.length;
      h += '<span class="slot ' + (set?'set ':'') + (l.bounds[i]==='u'?'u':'') + '" title="граница ' + (i+1) + '">' + (set?'●':(i+1)) + '</span>';
    }
  });
  h += '<br><small>Слоты: ' + c.length + ' из ' + l.bounds.length + '. Кликайте на скане по порядку.</small>';
  $('cur').innerHTML = h;
}
function renderDots(){
  document.querySelectorAll('.dot').forEach(e=>e.remove());
  const l = data.lines[sel]; if(!l) return;
  (clicks[l.id]||[]).forEach(c => {
    const d = document.createElement('div');
    d.className = 'dot' + (c.type==='u'?' u':'');
    d.style.left = (c.x/imgW*100) + '%'; d.style.top = (c.y/imgH*100) + '%';
    $('imgwrap').appendChild(d);
  });
}
$('img').onload = () => { imgW = $('img').naturalWidth; imgH = $('img').naturalHeight;
  $('img').style.width = Math.min(imgW, 1300) + 'px'; renderDots(); };
$('img').onclick = (e) => {
  const l = data.lines[sel]; if(!l) return;
  const scale = imgW / $('img').clientWidth;
  const c = clicks[l.id] || []; clicks[l.id] = c;
  if (c.length >= l.bounds.length){ $('status').textContent = 'Все слоты заполнены: отмените (z) или сохраните (n).'; return; }
  const x = Math.round(e.offsetX * scale), y = Math.round(e.offsetY * scale);
  c.push({slot: c.length, x: x, y: y, type: l.bounds[c.length]});
  renderCur(); renderDots();
};
function undo(){ const l = data.lines[sel]; if(!l) return; const c = clicks[l.id]||[]; c.pop(); renderCur(); renderDots(); }
async function persist(status){
  const l = data.lines[sel];
  const body = {page: data.page, line: l.id, status: status, tokens: l.tokens, bounds: l.bounds,
                clicks: clicks[l.id]||[], ts: new Date().toISOString()};
  await api('/api/save', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body)});
  saved[l.id] = body;
}
async function saveNext(){
  const l = data.lines[sel];
  const c = clicks[l.id]||[];
  if (c.length < l.bounds.length && !confirm('Слоты не все заполнены. Сохранить как частичную разметку?')) return;
  await persist(c.length === l.bounds.length ? 'done' : 'partial');
  if (sel < data.lines.length-1) sel++; renderAll();
}
async function skipLine(){ await persist('skip'); if (sel < data.lines.length-1) sel++; renderAll(); }
function prevLine(){ if (sel>0) sel--; renderAll(); }
$('undo').onclick = undo; $('save').onclick = saveNext; $('skip').onclick = skipLine; $('prev').onclick = prevLine;
document.addEventListener('keydown', e => {
  if (e.target.tagName === 'SELECT') return;
  if (e.key==='n') saveNext(); else if (e.key==='p') prevLine(); else if (e.key==='z') undo(); else if (e.key==='s') skipLine();
});
async function init(){
  const pages = await api('/api/pages');
  const sel_ = $('page');
  pages.forEach(p => { const o = document.createElement('option'); o.value = p; o.textContent = p; sel_.appendChild(o); });
  sel_.onchange = () => loadPage(sel_.value);
  loadPage(pages[0]);
}
init();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    lines_cache = None

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            return self._send(200, HTML, "text/html; charset=utf-8")
        if u.path == "/api/pages":
            pages = [p for p in scans() if p in Handler.lines_cache]
            return self._send(200, json.dumps(pages))
        if u.path == "/api/page":
            p = parse_qs(u.query).get("p", [""])[0]
            if p not in Handler.lines_cache:
                return self._send(404, json.dumps({"error": "нет страницы"}))
            body = {"page": p, "img": f"/img/{p[1:]}.jpg", "lines": Handler.lines_cache[p],
                    "saved": {k: v for k, v in read_saved().items() if k.startswith(p + ".")}}
            return self._send(200, json.dumps(body, ensure_ascii=False))
        if u.path.startswith("/img/"):
            name = Path(u.path[5:]).name
            f = DOCS / name
            if f.exists() and f.suffix == ".jpg":
                return self._send(200, f.read_bytes(), "image/jpeg")
        self._send(404, json.dumps({"error": "нет"}))

    def do_POST(self):
        if urlparse(self.path).path == "/api/save":
            n = int(self.headers.get("Content-Length", "0"))
            rec = json.loads(self.rfile.read(n).decode("utf-8"))
            rec["saved_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            save_record(rec)
            return self._send(200, json.dumps({"ok": True}))
        self._send(404, json.dumps({"error": "нет"}))

    def log_message(self, fmt, *args):
        return


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    Handler.lines_cache = load_lines()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"serving on {args.host}:{args.port}; pages with lines: {len(Handler.lines_cache)}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
