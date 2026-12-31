"""Build a local review page for the Gemini pre-screen: v2 (title + thumbnail + transcript + dates,
data/prescreen_v2.csv), with the v1 verdict (title + thumbnail only) shown alongside.

    python src/prescreen_view.py
    python -m http.server 8767 --bind 127.0.0.1 --directory data/prescreen_view
then open http://localhost:8767
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.common import DATA  # noqa: E402

OUT = DATA / "prescreen_view"

PAGE = r"""<!doctype html><html lang="bn"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Gemini pre-screen v2</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Bengali:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--bg:#f6f5f2;--panel:#fff;--ink:#1d1d1f;--muted:#6b6b70;--line:#e3e1dc;--yes:#c2362b;--no:#2c7a4b;--chip:#f0efeb;--accent:#2f5bd3;
 font-family:"Noto Sans Bengali",system-ui,sans-serif}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--panel:#1d1d20;--ink:#ececee;--muted:#9a9aa2;--line:#2e2e33;--yes:#ff7b6f;--no:#6fd39a;--chip:#26262b;--accent:#7096ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-size:14px}
header{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 20px}
.bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;max-width:1400px;margin:0 auto}
h1{font-size:16px;margin:0 12px 0 0}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:9px;overflow:hidden}
.seg button{font:inherit;border:0;background:var(--chip);color:var(--ink);padding:6px 12px;cursor:pointer}
.seg button.on{background:var(--accent);color:#fff}
select,input{font:inherit;padding:6px 8px;border-radius:8px;border:1px solid var(--line);background:var(--panel);color:var(--ink)}
.count{color:var(--muted);margin-left:auto}
main{max-width:1400px;margin:0 auto;padding:18px 20px 60px;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;overflow:hidden;display:flex;flex-direction:column}
.card.cb{border-top:4px solid var(--yes)}.card.ok{border-top:4px solid var(--no)}
.th{aspect-ratio:16/9;background:#000}.th img{width:100%;height:100%;object-fit:cover;display:block}
.card.short .th{aspect-ratio:16/9}.card.short .th img{object-fit:contain}
.body{padding:10px 12px 12px;display:flex;flex-direction:column;gap:6px;flex:1}
.title{font-weight:600;font-size:15px;line-height:1.45}
.meta{color:var(--muted);font-size:12.5px}
.verdict{display:flex;gap:8px;align-items:center;font-weight:600}
.verdict .lab.cb{color:var(--yes)}.verdict .lab.ok{color:var(--no)}
.pbar{flex:1;height:6px;background:var(--chip);border-radius:9px;overflow:hidden}.pbar i{display:block;height:100%;background:var(--muted)}
.crit{display:flex;gap:5px;flex-wrap:wrap}.crit span{font-size:11.5px;padding:2px 7px;border-radius:99px;background:var(--chip)}
.crit .high{background:var(--yes);color:#fff}.crit .medium{outline:1px solid var(--yes)}
details{font-size:13px;color:var(--muted)}summary{cursor:pointer}
a{color:var(--accent);font-size:12.5px}
</style></head><body>
<header><div class="bar">
 <h1>Gemini pre-screen · with transcript + dates</h1>
 <div class="seg" id="lab"><button data-v="all" class="on">All</button><button data-v="1">Clickbait</button><button data-v="0">Not clickbait</button></div>
 <select id="cat"><option value="">All categories</option></select>
 <select id="ch"><option value="">All channels</option></select>
 <select id="chg"><option value="">All</option><option value="flip">v1 → v2 changed</option><option value="10">Was clickbait, now not</option><option value="01">Was not, now clickbait</option><option value="th">Thumbnail misleading</option></select>
 <select id="fmt"><option value="">Long + Shorts</option><option value="long">Long</option><option value="short">Shorts</option></select>
 <select id="sort"><option value="pd">Most clickbait first</option><option value="pa">Least clickbait first</option><option value="ch">By channel</option></select>
 <input id="q" placeholder="Search title" size="14">
 <span class="count" id="count"></span>
</div></header>
<main id="grid"></main>
<script>
const D = __DATA__;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
let lab = "all";
for (const c of [...new Set(D.map(d => d.category))].sort()) $("cat").add(new Option(c, c));
for (const c of [...new Set(D.map(d => d.channel))].sort((a,b)=>a.localeCompare(b))) $("ch").add(new Option(c, c));
const NAMES = {a:"A false", b:"B curiosity", c:"C exaggeration", d:"D bait-switch"};
function render() {
  const q = $("q").value.trim().toLowerCase();
  let r = D.filter(d => (lab === "all" || String(d.label) === lab) && (!$("cat").value || d.category === $("cat").value)
    && (!$("ch").value || d.channel === $("ch").value) && (!$("fmt").value || d.format === $("fmt").value)
    && (!q || d.title.toLowerCase().includes(q))
    && (!$("chg").value || ($("chg").value === "flip" ? d.v1 !== d.label : $("chg").value === "th" ? d.thumbnail_misleading === 1 : `${d.v1}${d.label}` === $("chg").value)));
  const s = $("sort").value;
  r.sort(s === "pd" ? (a,b) => b.p_clickbait - a.p_clickbait : s === "pa" ? (a,b) => a.p_clickbait - b.p_clickbait
    : (a,b) => a.channel.localeCompare(b.channel) || b.p_clickbait - a.p_clickbait);
  const cb = r.filter(d => d.label === 1).length;
  $("count").textContent = `${r.length} shown · ${cb} clickbait (${r.length ? Math.round(100*cb/r.length) : 0}%)`;
  $("grid").innerHTML = r.map(d => `<div class="card ${d.label ? "cb" : "ok"} ${d.format}">
    <div class="th"><img loading="lazy" src="thumbs/${encodeURIComponent(d.video_id)}.jpg" alt=""></div>
    <div class="body">
      <div class="verdict"><span class="lab ${d.label ? "cb" : "ok"}">${d.label ? "Clickbait" : "Not clickbait"}</span>
        <div class="pbar"><i style="width:${d.p_clickbait}%"></i></div><span>${d.p_clickbait}%</span></div>
      <div class="title">${esc(d.title)}</div>
      <div class="meta">${esc(d.channel)} · ${esc(d.category)} · ${d.format} · ${esc(d.release_date)}</div>
      <div class="meta">Title+thumbnail only (v1): <b>${d.v1 ? "clickbait" : "not"}</b>${d.thumbnail_misleading ? " · <b style='color:var(--yes)'>thumbnail misleading</b>" : ""}</div>
      <div class="crit">${"abcd".split("").map(k => `<span class="${d[k]}">${NAMES[k]}: ${d[k]}</span>`).join("")}</div>
      <details><summary>Gemini's reason</summary>${esc(d.reason)}</details>
      <a href="https://www.youtube.com/${d.format === "short" ? "shorts/" : "watch?v="}${d.video_id}" target="_blank" rel="noopener">Open on YouTube ↗</a>
    </div></div>`).join("");
}
$("lab").addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return;
  lab = b.dataset.v; for (const x of $("lab").children) x.classList.toggle("on", x === b); render(); });
for (const id of ["cat","ch","chg","fmt","sort"]) $(id).addEventListener("change", render);
$("q").addEventListener("input", render);
render();
</script></body></html>"""


def main():
    r = pd.read_csv(DATA / "prescreen_v2.csv").merge(
        pd.read_csv(DATA / "prescreen_v1.csv")[["video_id", "label"]].rename(columns={"label": "v1"}), on="video_id")
    cols = ["video_id", "title", "channel", "category", "format", "release_date", "label", "v1", "thumbnail_misleading",
            "p_clickbait", "a", "b", "c", "d", "reason"]
    data = json.dumps(r[cols].to_dict("records"), ensure_ascii=False).replace("</", "<\\/")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(PAGE.replace("__DATA__", data), encoding="utf-8")
    link = OUT / "thumbs"
    if not link.exists():
        link.symlink_to(DATA / "thumbnails", target_is_directory=True)
    print(f"wrote {OUT / 'index.html'} ({len(r)} videos)")


if __name__ == "__main__":
    main()
