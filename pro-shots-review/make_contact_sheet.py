#!/usr/bin/env python3
"""Build a contact sheet (one HTML file) with keep checkboxes.

usage: python3 make_contact_sheet.py PHOTO_DIR [-o contact_sheet.html] [--size 320]

PHOTO_DIR is searched recursively for the JPGs listed in manifest.json.
Needs Pillow (pip install pillow). Thumbnails are embedded, so the HTML
is a single file you can open from anywhere. Ticks are saved in the
browser (localStorage), and "Copy keepers" gives you the filename list
to paste back to Claude.
"""
import argparse, base64, io, json, sys
from pathlib import Path
from PIL import Image, ImageOps

ap = argparse.ArgumentParser()
ap.add_argument("photo_dir")
ap.add_argument("-o", "--out", default="contact_sheet.html")
ap.add_argument("--size", type=int, default=320)
a = ap.parse_args()

here = Path(__file__).parent
manifest = json.load(open(here / "manifest.json"))
found = {}
for p in Path(a.photo_dir).rglob("*"):
    if p.suffix.lower() in (".jpg", ".jpeg"):
        found.setdefault(p.name.upper(), p)

cards, missing = [], []
for m in manifest:
    p = found.get(m["file"].upper())
    if not p:
        missing.append(m["file"]); continue
    im = ImageOps.exif_transpose(Image.open(p))
    im.thumbnail((a.size, a.size))
    buf = io.BytesIO(); im.convert("RGB").save(buf, "JPEG", quality=80)
    m["thumb"] = base64.b64encode(buf.getvalue()).decode()
    cards.append(m)

html = """<!doctype html><meta charset=utf-8><title>Pro Shots review</title>
<style>
body{font:14px system-ui;margin:0;background:#111;color:#ddd}
header{position:sticky;top:0;background:#000;padding:10px 16px;z-index:5;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
button,select{font:inherit;padding:4px 10px}
h2{margin:18px 16px 6px;font-weight:600}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(%dpx,1fr));gap:10px;padding:0 16px 16px}
label.c{display:block;background:#1c1c1c;border:2px solid #1c1c1c;border-radius:6px;overflow:hidden;cursor:pointer}
label.c img{width:100%%;display:block}
label.c div{padding:6px 8px;display:flex;justify-content:space-between;align-items:center}
label.c.on{border-color:#3ecf6e;background:#1d2e22}
input{width:20px;height:20px}
</style>
<header><b>Pro Shots review</b><span id=n></span>
<select id=f><option value=all>show all<option value=on>keepers only<option value=off>unticked only</select>
<button id=copy>Copy keepers</button><button id=clr>Clear all</button></header><div id=root></div>
<script>
const D=%s,K='proshots-keep';let S=new Set(JSON.parse(localStorage[K]||'[]'));
const root=document.getElementById('root');let cur='';
for(const m of D){if(m.shoot!==cur){cur=m.shoot;root.insertAdjacentHTML('beforeend','<h2>'+cur+'</h2><div class=grid data-s="'+cur+'"></div>')}
 const g=root.lastElementChild;const l=document.createElement('label');l.className='c';l.dataset.f=m.file;
 l.innerHTML='<img loading=lazy src="data:image/jpeg;base64,'+m.thumb+'"><div><span>'+m.file+' <small>'+m.mb+'MB</small></span><input type=checkbox></div>';
 l.querySelector('input').onchange=e=>{e.target.checked?S.add(m.file):S.delete(m.file);sync()};g.appendChild(l)}
function sync(){localStorage[K]=JSON.stringify([...S]);let f=document.getElementById('f').value;
 document.querySelectorAll('label.c').forEach(l=>{const on=S.has(l.dataset.f);l.classList.toggle('on',on);l.querySelector('input').checked=on;l.style.display=(f=='all'||(f=='on')==on)?'':'none'});
 document.getElementById('n').textContent=S.size+' kept of '+D.length}
document.getElementById('f').onchange=sync;
document.getElementById('clr').onclick=()=>{if(confirm('Clear all ticks?')){S.clear();sync()}};
document.getElementById('copy').onclick=()=>{const t=D.filter(m=>S.has(m.file)).map(m=>m.file).join('\\n');navigator.clipboard.writeText(t).then(()=>alert(S.size+' filenames copied'),()=>prompt('Copy these:',t))};
sync();
</script>""" % (a.size - 20, json.dumps([{k: m[k] for k in ("file", "shoot", "mb", "thumb")} for m in cards]))
Path(a.out).write_text(html)
print(f"{len(cards)} thumbnails -> {a.out}")
if missing:
    print(f"{len(missing)} not found in {a.photo_dir}: {', '.join(missing[:8])}{' ...' if len(missing)>8 else ''}", file=sys.stderr)
