(() => {
  const token = new URLSearchParams(location.search).get("token") || "";
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const api = async (path, opts = {}) => {
    const r = await fetch(path, { ...opts, headers: { "X-Admin-Token": token, "Content-Type": "application/json" } });
    const b = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(r.status === 401 ? "This admin link is not valid." : typeof b.detail === "string" ? b.detail : r.statusText);
    return b;
  };
  const banner = (msg) => { $("err").hidden = !msg; $("err").textContent = msg || ""; };
  const run = (f) => async (...a) => { try { await f(...a); } catch (e) { banner(e.message); } };
  const n = (x) => Number(x || 0).toLocaleString();
  const pct = (x) => (x == null ? "–" : `${Math.round(100 * x)}%`);
  const link = (t) => `${location.origin}/?t=${t}`;
  const ago = (t) => {
    if (!t) return "–";
    const s = (Date.now() - new Date(t)) / 1000;
    return s < 90 ? "just now" : s < 3600 ? `${Math.round(s / 60)} min ago` : s < 86400 ? `${Math.round(s / 3600)} h ago` : new Date(t).toLocaleDateString();
  };
  const when = (t) => (t ? new Date(t).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "–");
  const grade = (x, n_) => (x == null || n_ < 10 ? "" : x >= 0.75 ? "good" : x < 0.55 ? "bad" : "");
  const fin = (a) => a.assigned > 0 && a.done >= a.assigned;
  const answer = (v) => (v == null ? "–" : v ? "Clickbait" : "Not clickbait");

  // boxed digits, like the roll-number boxes on an answer sheet
  const digits = (x) => Number(x || 0).toLocaleString("en-US").split("").map((c) => c === "," ? `<b class="sep">,</b>` : `<b>${c}</b>`).join("");

  // ---- test links: fixed, shared, never closed
  const linkRow = (l) => `<tr>
      <td class="c-name"><input type="text" class="name-in" data-id="${l.id}" value="${esc(l.name)}" placeholder="unnamed" aria-label="Link name"></td>
      <td class="r" data-label="Started">${n(l.attempts)}</td>
      <td class="r" data-label="Finished">${n(l.finished)}</td>
      <td class="c-acts"><div class="acts"><button class="btn sm quiet" data-copy="${esc(link(l.token))}">Copy link</button></div></td></tr>`;
  const linkHead = `<thead><tr><th>Name</th><th class="r">Started</th><th class="r">Finished</th><th></th></tr></thead>`;

  // ---- one row per person (one email, one attempt), with their answers underneath when opened
  const opened = new Set();          // attempt ids whose answers are showing
  const sheets = new Map();          // attempt id -> rendered answers
  const COLS = 12;
  const attemptRow = (a, names) => {
    const f = fin(a), fastFlag = a.done >= 10 && a.fast_items / a.done > 0.3, open = opened.has(a.id);
    return `<tr class="${open ? "is-open" : ""}"><td class="c-name" data-label="Email"><b>${esc(a.email)}</b></td>
      <td data-label="Link">${esc(names[a.link_id] || "unnamed")}</td>
      <td data-label="Labeled"><div class="prog"><div class="track"><i style="width:${100 * (a.assigned ? a.done / a.assigned : 0)}%"></i></div>${n(a.done)} / ${n(a.assigned)}</div></td>
      <td class="r" data-label="Score">${a.score_n
        ? `<span class="metric ${f ? grade(a.score_rate, a.score_n) : ""}">${n(a.score_ok)} / ${n(a.score_n)}</span>`
        : "–"}</td>
      <td class="r" data-label="Others">${pct(a.agree_rate)}</td>
      <td class="r" data-label="Clickbait">${pct(a.clickbait_rate)}</td>
      <td class="r" data-label="Avg time" title="Each video counts at most 2 min">${a.avg_seconds ? `${Math.round(a.avg_seconds)} s` : "–"}</td>
      <td class="r" data-label="Under 20 s">${a.done ? `<span class="metric ${fastFlag ? "bad" : ""}">${n(a.fast_items)}</span>` : "–"}</td>
      <td class="r" data-label="Left tab">${a.done ? n(a.items_with_focus_loss) : "–"}</td>
      <td class="muted" data-label="Started">${when(a.created_at)}</td>
      <td class="muted" data-label="Last label">${ago(a.last_submit)}</td>
      <td class="c-acts"><div class="acts"><button class="btn sm quiet" data-answers="${a.id}" aria-expanded="${open}">${open ? "Hide answers" : "Answers"}</button></div></td>
    </tr>${open ? `<tr class="sheet-row"><td class="c-sheet" colspan="${COLS}" id="sheet-${a.id}">${sheets.get(a.id) || ""}</td></tr>` : ""}`;
  };
  const attemptHead = `<thead><tr><th>Email</th><th>Link</th><th>Labeled</th><th class="r">Score</th><th class="r">Others</th>
    <th class="r">Clickbait</th><th class="r">Avg time</th><th class="r">Under 20 s</th><th class="r">Left tab</th>
    <th>Started</th><th>Last label</th><th></th></tr></thead>`;

  // ---- main-run links: each holds the videos reserved for one labeler
  const fullRow = (l) => {
    const open = l.status === "open", fastFlag = l.done >= 10 && l.fast_items / l.done > 0.3;
    return `<tr class="${open ? "" : "closed"}">
      <td class="c-name"><input type="text" class="name-in" data-id="${l.id}" value="${esc(l.name)}" placeholder="unnamed" aria-label="Labeler name"></td>
      <td data-label="Labeled"><div class="prog"><div class="track"><i style="width:${100 * (l.assigned ? l.done / l.assigned : 0)}%"></i></div>${n(l.done)} / ${n(l.assigned)}</div></td>
      <td class="r" data-label="Others"><span class="metric ${grade(l.agree_rate, l.agree_n)}">${pct(l.agree_rate)}</span></td>
      <td class="r" data-label="Test videos">${l.score_n
        ? `<span class="metric ${l.score_n >= 5 ? (l.score_ok >= 4 ? "good" : l.score_ok <= 2 ? "bad" : "") : ""}">${n(l.score_ok)} / ${n(l.score_n)}</span>` : "–"}</td>
      <td class="r" data-label="Clickbait">${pct(l.clickbait_rate)}</td>
      <td class="r" data-label="Avg time" title="Each video counts at most 2 min">${l.avg_seconds ? `${Math.round(l.avg_seconds)} s` : "–"}</td>
      <td class="r" data-label="Under 20 s">${l.done ? `<span class="metric ${fastFlag ? "bad" : ""}">${n(l.fast_items)}</span>` : "–"}</td>
      <td class="r" data-label="Left tab">${l.done ? n(l.items_with_focus_loss) : "–"}</td>
      <td class="muted" data-label="Last label">${ago(l.last_submit)}</td>
      <td class="c-acts"><div class="acts">${open
        ? `<button class="btn sm quiet" data-copy="${esc(link(l.token))}">Copy link</button>
           <button class="btn sm stop" data-done="${l.id}" data-left="${l.assigned - l.done}">Discard unlabeled</button>`
        : l.status === "discarded" ? `<span class="muted">Discarded ${ago(l.done_at)}${l.discarded_labels ? ` · ${n(l.discarded_labels)} labels set aside` : ""}</span>`
        : `<span class="muted">Closed ${ago(l.done_at)}</span>`}
        ${l.status !== "discarded" && (open || l.done > 0)
          ? `<button class="btn sm stop" data-discard="${l.id}" data-labeled="${l.done}" data-left="${l.assigned - l.done}">Discard all</button>` : ""}</div></td></tr>`;
  };
  const fullHead = `<thead><tr><th>Name</th><th>Labeled</th><th class="r">Others</th><th class="r" title="Correct out of the 5 test videos mixed into the link, so far">Test videos</th>
    <th class="r">Clickbait</th><th class="r">Avg time</th><th class="r">Under 20 s</th><th class="r">Left tab</th><th>Last label</th><th></th></tr></thead>`;

  function sheet(d) {
    const rows = d.submissions.map((s) => {
      const done = s.label != null, match = done && s.label === s.answer_label;
      return `<tr>
        <td class="r" data-label="#">${s.position}</td>
        <td class="c-name c-title" data-label="Video"><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a></td>
        <td data-label="Label"><span class="metric ${done ? (match ? "good" : "bad") : ""}">${answer(s.label)}</span></td>
        <td data-label="Answer">${answer(s.answer_label)}</td>
        <td class="r" data-label="Time">${done ? `${Math.round(s.seconds)} s` : "–"}</td>
        <td class="r" data-label="Video opened">${done ? (s.video_opened ? "Yes" : "No") : "–"}</td>
        <td class="r" data-label="Transcript opened">${done ? (s.transcript_opened ? "Yes" : "No") : "–"}</td>
        <td class="r" data-label="Left tab">${done ? n(s.blur_count) : "–"}</td>
        <td class="muted" data-label="Submitted">${when(s.submitted_at)}</td></tr>`;
    }).join("");
    return `<table class="t sub"><thead><tr><th class="r">#</th><th>Video</th><th>Label</th><th>Answer</th>
      <th class="r">Time</th><th class="r">Video opened</th><th class="r">Transcript opened</th><th class="r">Left tab</th>
      <th>Submitted</th></tr></thead><tbody>${rows}</tbody></table>`;
  }
  async function fillSheet(id) {
    try { sheets.set(id, sheet(await api(`/api/admin/attempts/${id}`))); }
    catch (e) { sheets.set(id, `<p class="muted">${esc(e.message)}</p>`); }
    const cell = $(`sheet-${id}`);
    if (cell) cell.innerHTML = sheets.get(id);
  }

  let last = null;
  const PAGE = 50;                   // results per page
  let page = 0, cpage = 0;
  const isCombined = (l) => l.set_size > 10;     // the combined test (all 100 test videos); its own leaderboard
  function results(at, names, ids, pg) {
    const pages = Math.max(1, Math.ceil(at.length / PAGE));
    pg = Math.min(pg, pages - 1);
    const shown = at.slice(pg * PAGE, (pg + 1) * PAGE);
    $(ids.pager).hidden = at.length <= PAGE;
    $(ids.text).textContent = `${n(pg * PAGE + 1)}–${n(pg * PAGE + shown.length)} of ${n(at.length)}`;
    $(ids.prev).disabled = pg === 0; $(ids.next).disabled = pg >= pages - 1;
    $(ids.table).innerHTML = at.length ? attemptHead + `<tbody>${shown.map((a) => attemptRow(a, names)).join("")}</tbody>`
      : `<tbody><tr><td class="empty">No results yet</td></tr></tbody>`;
    return pg;
  }
  function render() {
    const d = last, all = d.links.filter((l) => l.kind === "test");
    const tl = all.filter((l) => !isCombined(l)), cl = all.filter(isCombined);
    const names = Object.fromEntries(all.map((l) => [l.id, l.name]));
    const cids = new Set(cl.map((l) => l.id));
    // finished first, best score first; then in progress, most recent first
    const sorted = [...d.attempts].sort((x, y) => fin(y) - fin(x) ||
      (fin(x) ? (y.score_rate ?? -1) - (x.score_rate ?? -1) : 0) ||
      String(y.last_submit || y.created_at).localeCompare(String(x.last_submit || x.created_at)));
    let at = sorted.filter((a) => !cids.has(a.link_id));
    const ca = sorted.filter((a) => cids.has(a.link_id)), cdone = ca.filter(fin);
    $("c-started").innerHTML = digits(ca.length);
    $("c-finished").innerHTML = digits(cdone.length);
    $("c-score").textContent = cdone.length ? pct(cdone.reduce((s, a) => s + (a.score_rate || 0), 0) / cdone.length) : "–";
    $("c-size").textContent = cl.length ? n(cl[0].set_size) : "–";
    if (!(document.activeElement && document.activeElement.classList.contains("name-in"))) {
      $("links-combined").innerHTML = cl.length ? linkHead + `<tbody>${cl.map(linkRow).join("")}</tbody>`
        : `<tbody><tr><td class="empty">No combined test link yet</td></tr></tbody>`;
    }
    cpage = results(ca, names, { pager: "cpager", text: "cpg-text", prev: "cpg-prev", next: "cpg-next", table: "attempts-combined" }, cpage);
    const done = at.filter(fin);
    $("o-started").innerHTML = digits(at.length);
    $("o-finished").innerHTML = digits(done.length);
    const avg = done.length ? done.reduce((s, a) => s + (a.score_rate || 0), 0) / done.length : null;
    $("o-score").textContent = pct(avg);
    $("a-test").textContent = d.agreement.test.alpha ?? "–";

    if (!(document.activeElement && document.activeElement.classList.contains("name-in"))) {   // don't wipe typing
      $("links-test").innerHTML = linkHead + `<tbody>${tl.map(linkRow).join("")}</tbody>`;
    }
    const p = d.pool, fl = d.links.filter((l) => l.kind === "full");
    $("p-free").innerHTML = digits(p.unassigned);
    const [lab, res] = $("p-bar").children;
    lab.style.width = `${(100 * p.labeled) / p.slots}%`; res.style.width = `${(100 * p.reserved) / p.slots}%`;
    $("p-legend").innerHTML = `<span><i style="background:var(--ink);border-color:var(--ink)"></i>Labeled ${n(p.labeled)}</span>
      <span><i style="background:var(--rule)"></i>Reserved ${n(p.reserved)}</span>
      <span><i></i>Free ${n(p.unassigned)} / ${n(p.slots)}</span>`;
    $("p-items").innerHTML = digits(p.items_complete);
    $("a-full").textContent = d.agreement.full.alpha ?? "–";
    if (!(document.activeElement && document.activeElement.classList.contains("name-in"))) {
      $("people").innerHTML = (d.people || []).length ? `<thead><tr><th>Person</th><th class="r">Links</th>
        <th class="r">Dataset videos</th><th class="r" title="Correct out of the test videos they answered, across all their links">Test score</th><th class="r">Total</th>
        <th>Last label</th></tr></thead><tbody>${d.people.map((p) => `<tr>
        <td class="c-name" data-label="Person">${esc(p.key)}</td><td class="r" data-label="Links">${n(p.links)}</td>
        <td class="r" data-label="Dataset videos">${n(p.labels)}</td>        <td class="r" data-label="Test score">${p.checks ? `<span class="metric ${p.checks >= 10 ? (p.checks_ok / p.checks >= 0.8 ? "good" : p.checks_ok / p.checks < 0.6 ? "bad" : "") : ""}">${n(p.checks_ok)} / ${n(p.checks)} · ${pct(p.checks_ok / p.checks)}</span>` : "–"}</td>
        <td class="r" data-label="Total"><b>${n(p.total)}</b></td>
        <td class="muted" data-label="Last label">${ago(p.last)}</td></tr>`).join("")}</tbody>`
        : `<tbody><tr><td class="empty">No named links yet</td></tr></tbody>`;
      $("links-full").innerHTML = fl.length ? fullHead + `<tbody>${fl.map(fullRow).join("")}</tbody>`
        : `<tbody><tr><td class="empty">No links yet</td></tr></tbody>`;
    }
    const sel = $("r-link"), want = sel.value;
    sel.innerHTML = `<option value="">All test links</option>` +
      tl.map((l) => `<option value="${l.id}">${esc(l.name || "unnamed")}</option>`).join("");
    sel.value = tl.some((l) => String(l.id) === want) ? want : "";
    if (sel.value) at = at.filter((a) => String(a.link_id) === sel.value);
    page = results(at, names, { pager: "pager", text: "pg-text", prev: "pg-prev", next: "pg-next", table: "attempts" }, page);
  }

  async function load() {
    try { last = await api("/api/admin/overview"); banner(null); }
    catch (e) { return banner(e.message); }
    $("updated").textContent = `Updated ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
    render();
    for (const id of opened) fillSheet(id);      // people still labeling add answers; refresh them too
  }

  const saveName = run(async (inp) => {
    const r = await api(`/api/admin/links/${inp.dataset.id}`, { method: "POST", body: JSON.stringify({ name: inp.value }) });
    const dd = r && r.dedupe;
    if (dd && (dd.released || dd.moved_labels)) banner(`This person already had ${n(dd.released)} of these videos in another link; ` +
      `they were swapped for new ones${dd.moved_labels ? ` (${n(dd.moved_labels)} repeat labels set aside)` : ""}.`);
    if (dd && (dd.released || dd.moved_labels)) return load();
    inp.classList.add("saved"); setTimeout(() => inp.classList.remove("saved"), 900);
    const l = last && last.links.find((x) => String(x.id) === inp.dataset.id);
    if (l) { l.name = inp.value.trim(); render(); }
  });
  document.addEventListener("change", (e) => { if (e.target.classList.contains("name-in")) saveName(e.target); });
  document.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.classList.contains("name-in")) e.target.blur(); });
  document.addEventListener("click", async (e) => {
    const cp = e.target.closest("button[data-copy]");
    if (cp) {
      try { await navigator.clipboard.writeText(cp.dataset.copy); cp.textContent = "Copied"; }
      catch { window.prompt("Copy this link:", cp.dataset.copy); }
      setTimeout(() => (cp.textContent = "Copy link"), 1400); return;
    }
    const db = e.target.closest("button[data-done]");
    if (db) {
      const left = Number(db.dataset.left);
      if (!confirm(left > 0 ? `Close this link and keep its labels? Its ${n(left)} unlabeled videos go back to the pool.` : "Close this link and keep its labels?")) return;
      await run(async () => {
        await api(`/api/admin/links/${db.dataset.done}/done`, { method: "POST" });
        await load();
      })();
      return;
    }
    const xb = e.target.closest("button[data-discard]");
    if (xb) {
      const lab = Number(xb.dataset.labeled), left = Number(xb.dataset.left);
      if (!confirm(`Discard this whole link? It stops working, its ${n(lab)} labels are set aside (kept, but not used in the data), ` +
        `and all ${n(lab + left)} videos go back to the pool.`)) return;
      await run(async () => {
        await api(`/api/admin/links/${xb.dataset.discard}/discard`, { method: "POST" });
        await load();
      })();
      return;
    }
    const ab = e.target.closest("button[data-answers]");
    if (ab) {
      const id = Number(ab.dataset.answers);
      if (opened.has(id)) opened.delete(id); else opened.add(id);
      render();
      if (opened.has(id)) fillSheet(id);
    }
  });

  $("f-form").addEventListener("submit", run(async (e) => {
    e.preventDefault();
    const n_items = Number($("f-n").value);
    if (!n_items) return $("f-n").focus();
    if (!$("f-name").value.trim()) return $("f-name").focus();
    const r = await api("/api/admin/links", { method: "POST", body: JSON.stringify({ n_items, name: $("f-name").value }) });
    $("f-n").value = ""; $("f-name").value = "";
    await load();
    if (r.n_items < n_items) banner(`Only ${n(r.n_items)} videos were free; the link got ${n(r.n_items)}.`);
  }));

  const turn = (step) => () => { page += step; render(); $("attempts").closest("section").scrollIntoView({ block: "start" }); };
  $("pg-prev").addEventListener("click", turn(-1));
  $("r-link").addEventListener("change", () => { page = 0; render(); });
  const cturn = (step) => () => { cpage += step; render(); $("attempts-combined").closest("section").scrollIntoView({ block: "start" }); };
  $("cpg-prev").addEventListener("click", cturn(-1));
  $("cpg-next").addEventListener("click", cturn(1));
  $("pg-next").addEventListener("click", turn(1));

  load();
  setInterval(() => { if (!document.hidden) load(); }, 30000);
})();
