(() => {
  let token = new URLSearchParams(location.search).get("t") || "";
  const $ = (id) => document.getElementById(id);

  let item = null, readyAt = 0, timer = null, busy = false;
  let blurCount = 0, copyAttempts = 0, videoOpened = 0, transcriptOpened = 0;

  // ---- light anti-copy / attention signals (logged, not proof of anything) ----
  const inContent = (e) => e.target.closest && e.target.closest(".noselect");
  // copy / cut / right-click on the item are blocked and counted; selection and drag are only blocked
  // (ordinary clicks fire selectstart too, so counting them would be noise).
  ["copy", "cut", "contextmenu"].forEach((ev) => document.addEventListener(ev, (e) => {
    if (ev !== "contextmenu" || inContent(e)) { e.preventDefault(); copyAttempts++; }
  }));
  ["selectstart", "dragstart"].forEach((ev) => document.addEventListener(ev, (e) => { if (inContent(e)) e.preventDefault(); }));
  document.addEventListener("visibilitychange", () => { if (document.hidden) blurCount++; });
  window.addEventListener("blur", () => blurCount++);

  const api = async (path, opts = {}) => {
    const r = await fetch(path, { ...opts, headers: { "X-Token": token, "Content-Type": "application/json", ...(opts.headers || {}) } });
    const body = await r.json().catch(() => ({}));
    if (!r.ok) throw Object.assign(new Error(body.detail || r.statusText), { status: r.status });
    return body;
  };

  const showState = (html) => {
    $("labeling").hidden = true; $("form").hidden = true;
    $("state").hidden = false; $("state").innerHTML = html;
  };
  let toastTimer;
  const toast = (msg) => {
    $("toast").textContent = msg; $("toast").classList.add("show");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => $("toast").classList.remove("show"), 1400);
  };

  // boxed digits (like the roll-number boxes on an answer sheet) and a 10-bubble progress strip
  const bn = (x) => String(x).replace(/\d/g, (c) => "০১২৩৪৫৬৭৮৯"[c]);      // Bengali numerals, as printed on the sheet
  const digits = (n, width) => bn(String(n).padStart(width, "0")).split("").map((c) => `<b>${c}</b>`).join("");
  function setProgress(d) {
    const cur = Math.min(d.done + (d.item ? 1 : 0), d.total);
    const w = Math.max(3, String(d.total).length);
    $("prog-digits").innerHTML = digits(d.item ? cur : d.done, w);
    $("prog-text").textContent = `/ ${bn(d.total)}`;
    // one bubble per video when there are 10 or fewer; otherwise each bubble is a tenth of the link
    const n = Math.min(d.total, 10);
    const on = d.total <= 10 ? d.done : Math.floor((10 * d.done) / d.total);
    $("prog-bubbles").innerHTML = Array.from({ length: n }, (_, i) => `<i class="${i < on ? "on" : ""}"></i>`).join("");
  }

  const chosen = () => { const v = new FormData($("form")).get("label"); return v === null ? null : Number(v); };

  function refreshSubmit() {
    const wait = Math.ceil((readyAt - Date.now()) / 1000);
    $("submit").disabled = busy || chosen() === null || wait > 0;
    $("submit-hint").textContent = wait > 0 && chosen() !== null ? `Please read the item first: available in ${wait}s.` : "";
  }

  // fade at the bottom of a scroll area only while there is more to scroll
  function watchFade(box) {
    const inner = box.firstElementChild;
    const upd = () => box.style.setProperty("--fade", inner.scrollHeight - inner.scrollTop - inner.clientHeight > 4 ? 1 : 0);
    inner.addEventListener("scroll", upd, { passive: true });
    new ResizeObserver(upd).observe(inner);
    return upd;
  }
  const fadeSum = watchFade(document.querySelector(".scrollbox.sum"));
  const fadeTx = watchFade($("transcript-box"));

  async function load() {
    clearInterval(timer);
    let d;
    try { d = await api("/api/current"); }
    catch (e) {
      return showState(e.status === 401
        ? `<h1>লিংকটি সঠিক নয়</h1><p class="en">This link is not valid.</p>`
        : `<h1>লোড করা যায়নি</h1><p class="en">Could not load. Reload the page.</p>`);
    }
    setProgress(d);
    if (d.need_email) {
      $("labeling").hidden = true; $("form").hidden = true; $("state").hidden = true;
      $("register").hidden = false; $("email").focus();
      return;
    }
    $("register").hidden = true;
    if (!d.item) {
      return showState(`<h1>সব শেষ, ধন্যবাদ!</h1><p class="en">All done, thank you.</p>`);
    }
    item = d.item;
    readyAt = Date.now() + Math.max(0, (d.min_seconds - d.elapsed) * 1000);
    blurCount = 0; copyAttempts = 0; videoOpened = 0; transcriptOpened = 0;
    $("video-link").href = item.url;
    $("form").reset();

    const thumb = $("thumb");
    thumb.className = "thumb" + (item.format === "short" ? " short" : "");
    thumb.innerHTML = (item.has_thumbnail
      ? `<img alt="Video thumbnail" draggable="false" src="/api/thumbnail?token=${encodeURIComponent(token)}&i=${item.id}">`
      : `<div class="none">No thumbnail</div>`) + (item.format === "short" ? `<span class="badge">Short</span>` : "");
    $("title").textContent = item.title;
    $("summary").textContent = item.summary || "";
    $("summary").parentElement.hidden = !item.summary;
    $("summary").scrollTop = 0;
    $("transcript").textContent = item.transcript;
    $("transcript").scrollTop = 0;
    setTranscriptOpen(false);
    $("tx-toggle").hidden = !item.transcript_available;
    $("transcript-missing").hidden = item.transcript_available;
    $("state").hidden = true; $("labeling").hidden = false; $("form").hidden = false;
    window.scrollTo(0, 0);
    fadeSum();
    refreshSubmit();
    timer = setInterval(refreshSubmit, 500);
  }

  function setTranscriptOpen(open) {
    $("transcript-box").hidden = !open;
    $("tx-toggle").setAttribute("aria-expanded", String(open));
    $("tx-toggle-text").textContent = open ? "প্রতিলিপি লুকান" : "পূর্ণ প্রতিলিপি দেখুন";
    document.querySelector(".answer").classList.toggle("tx-open", open);
    fadeSum(); fadeTx();
  }
  $("tx-toggle").addEventListener("click", () => {
    const open = $("transcript-box").hidden;
    setTranscriptOpen(open);
    if (open) { transcriptOpened = 1; $("transcript").scrollTop = 0; }
  });
  $("video-link").addEventListener("click", () => { videoOpened++; });
  $("video-link").addEventListener("auxclick", () => { videoOpened++; });
  $("form").addEventListener("change", refreshSubmit);
  $("form").addEventListener("submit", (e) => e.preventDefault());

  async function submit() {
    if ($("submit").disabled || !item) return;
    busy = true; refreshSubmit();
    try {
      await api("/api/submit", { method: "POST", body: JSON.stringify({
        item_id: item.id, label: chosen(),
        blur_count: blurCount, copy_attempts: copyAttempts, video_opened: videoOpened,
        transcript_opened: transcriptOpened }) });
      toast("জমা হয়েছে · Saved");
      await load();
    } catch (e) {
      $("submit-hint").textContent = e.message;
      if (e.status === 409) await load();
    } finally { busy = false; refreshSubmit(); }
  }
  $("submit").addEventListener("click", submit);

  $("register").addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = $("email").value.trim();
    $("reg-error").textContent = "";
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
      $("reg-error").textContent = "সঠিক ইমেইল দিন। Please enter a valid email address.";
      return;
    }
    $("reg-submit").disabled = true;
    try {
      const r = await api("/api/register", { method: "POST", body: JSON.stringify({ email }) });
      // the shared test link starts this person's own attempt, which has its own link; keep it in the
      // address bar so a reload continues the attempt
      token = r.token;
      history.replaceState(null, "", `?t=${encodeURIComponent(token)}`);
      await load();
    } catch (err) {
      $("reg-error").textContent = err.status === 409 && /already been used/.test(err.message)
        ? "এই ইমেইল দিয়ে আগেই পরীক্ষা দেওয়া হয়েছে। This email has already been used for a test."
        : err.message;
    } finally { $("reg-submit").disabled = false; }
  });

  // keyboard: 1 = clickbait, 0 = not clickbait, Enter = submit (ignored while typing or with modifiers)
  document.addEventListener("keydown", (e) => {
    if ($("form").hidden || e.ctrlKey || e.metaKey || e.altKey || e.target.matches("input[type=text], input[type=email], textarea")) return;
    if (e.key === "1" || e.key === "0") { $(e.key === "1" ? "lab1" : "lab0").checked = true; refreshSubmit(); e.preventDefault(); }
    else if (e.key === "Enter" && chosen() !== null) { e.preventDefault(); submit(); }
  });

  load();
})();
