"""preview.html: background + every sprite in place; click a sprite to cycle its states."""

import json
from pathlib import Path

_LABEL = {"running_1": "Kazan çalışıyor", "open": "Açık / çalışıyor", "transit": "Ara durum", "closed": "Kapalı / duruyor",
          "fault": "Arıza", "unknown": "Sinyal yok"}


def write(out_dir: Path, rows, sym_dir: str = "symbols/") -> None:
    data = [{"tag": r["tag"], "files": r["files"].split("|"), "x": r["x"], "y": r["y"], "w": r["w"], "h": r["h"]}
            for r in rows]
    btns = "".join(f'<button type="button" data-s="{k}">{v}</button>' for k, v in _LABEL.items())
    html = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><title>RMS-A önizleme</title>
<style>
body{{margin:0;background:#11161c;color:#e8edf1;font:14px/1.4 system-ui,sans-serif}}
header{{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:10px 16px}}
button{{height:34px;padding:0 12px;border-radius:6px;border:1px solid #3b4652;background:#1d242c;color:inherit;font:inherit;cursor:pointer}}
button:hover{{background:#27313b}}
#stage{{position:relative;width:1740px;height:900px}}
#stage img.s{{position:absolute;cursor:pointer}}
#tip{{position:fixed;pointer-events:none;background:#0d1217;border:1px solid #3b4652;padding:3px 7px;border-radius:4px;display:none}}
</style></head><body>
<header><strong>RMS-A önizleme</strong><span>Tümünü:</span>{btns}<span>· sembole tıklayınca sıradaki duruma geçer</span></header>
<div id="stage"><img src="background.png" width="1740" height="900" alt="RMS-A arka plan"></div>
<div id="tip"></div>
<script>
const rows = {json.dumps(data, ensure_ascii=False)};
const SYM = {json.dumps(sym_dir)};
const stage = document.getElementById('stage'), tip = document.getElementById('tip');
const imgs = rows.map(r => {{
  const im = document.createElement('img');
  im.className = 's'; im.style.left = r.x + 'px'; im.style.top = r.y + 'px';
  im.width = r.w; im.height = r.h; im.alt = r.tag; im.dataset.i = 0;
  im.src = SYM + r.files[0];
  im.onclick = () => {{ const i = (+im.dataset.i + 1) % r.files.length; im.dataset.i = i; im.src = SYM + r.files[i]; }};
  im.onmousemove = e => {{ tip.style.display = 'block'; tip.style.left = e.clientX + 12 + 'px'; tip.style.top = e.clientY + 12 + 'px';
    tip.textContent = r.tag + ' — ' + r.files[+im.dataset.i]; }};
  im.onmouseleave = () => tip.style.display = 'none';
  stage.appendChild(im); return [im, r];
}});
// running_1..3 are animation frames: step every image showing one of them
setInterval(() => imgs.forEach(([im, r]) => {{
  const f = r.files[+im.dataset.i], m = f.match(/__running_(\\d)\\.png$/);
  if (!m) return;
  const i = r.files.indexOf(f.replace(/_\\d\\.png$/, '_' + (m[1] % 3 + 1) + '.png'));
  if (i >= 0) {{ im.dataset.i = i; im.src = SYM + r.files[i]; }}
}}), 300);
document.querySelectorAll('button[data-s]').forEach(b => b.onclick = () => imgs.forEach(([im, r]) => {{
  const i = r.files.findIndex(f => f.endsWith('__' + b.dataset.s + '.png'));
  const j = i >= 0 ? i : r.files.findIndex(f => f.endsWith('__unknown.png'));
  im.dataset.i = j; im.src = SYM + r.files[j];
}}));
</script></body></html>
"""
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "preview.html").write_text(html, encoding="utf-8")
