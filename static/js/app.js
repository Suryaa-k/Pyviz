/* Site-wide behaviour: theme, nav, search suggestions, bookmarks, progress, landing demo. */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const csrf = () => (document.querySelector('meta[name="csrf-token"]') || {}).content || "";
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const post = (url, body) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() }, body: JSON.stringify(body) });

  // theme
  function toggleTheme() {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("pt-theme", next); } catch (e) {}
    document.dispatchEvent(new CustomEvent("pt-theme", { detail: next }));
  }
  ["theme-btn", "theme-btn-2"].forEach((id) => { const b = document.getElementById(id); if (b) b.addEventListener("click", toggleTheme); });

  // mobile menu
  const mb = $("#menu-btn"), nl = $("#nav-links");
  if (mb) mb.addEventListener("click", () => { const o = nl.classList.toggle("open"); mb.setAttribute("aria-expanded", o); });

  // search suggestions + recent searches
  const input = $("#search-input"), box = $("#suggest");
  const recents = () => { try { return JSON.parse(localStorage.getItem("pt-recent") || "[]"); } catch (e) { return []; } };
  function saveRecent(q) {
    q = q.trim(); if (!q) return;
    try { localStorage.setItem("pt-recent", JSON.stringify([q].concat(recents().filter((x) => x !== q)).slice(0, 6))); } catch (e) {}
  }
  if (input && box) {
    let timer, active = -1;
    const close = () => { box.classList.remove("open"); active = -1; };
    function showRecent() {
      const r = recents();
      if (!r.length) return close();
      box.innerHTML = '<div class="recent muted"><small>Recent searches</small></div>' + r.map((q) => '<a href="/search/?q=' + encodeURIComponent(q) + '">' + esc(q) + "</a>").join("");
      box.classList.add("open");
    }
    input.addEventListener("focus", () => { if (!input.value.trim()) showRecent(); });
    input.addEventListener("input", () => {
      clearTimeout(timer);
      const q = input.value.trim();
      if (q.length < 2) return q ? close() : showRecent();
      timer = setTimeout(async () => {
        try {
          const r = await (await fetch("/api/suggest/?q=" + encodeURIComponent(q))).json();
          if (!r.results.length) { box.innerHTML = '<div class="recent muted">No matches</div>'; box.classList.add("open"); return; }
          box.innerHTML = r.results.map((x) => '<a href="' + x.url + '"><strong>' + esc(x.title) + "</strong><small>" + esc(x.type) + " · " + esc(x.tag) + "</small></a>").join("");
          box.classList.add("open");
        } catch (e) { close(); }
      }, 160);
    });
    input.addEventListener("keydown", (e) => {
      const items = [...box.querySelectorAll("a")];
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault(); if (!items.length) return;
        active = (active + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
        items.forEach((a, i) => a.classList.toggle("act", i === active));
      } else if (e.key === "Enter" && active >= 0 && items[active]) { e.preventDefault(); location.href = items[active].href; }
      else if (e.key === "Escape") close();
    });
    input.form.addEventListener("submit", () => saveRecent(input.value));
    document.addEventListener("click", (e) => { if (!e.target.closest(".search")) close(); });
  }
  const rc = $("#recent");
  if (rc && recents().length) rc.innerHTML = "Recent: " + recents().map((q) => '<a href="/search/?q=' + encodeURIComponent(q) + '">' + esc(q) + "</a>").join(" · ");

  // bookmark + complete buttons
  const bm = $("#btn-bookmark");
  if (bm) bm.addEventListener("click", async () => {
    const r = await post("/api/bookmark/", { type: bm.dataset.type, slug: bm.dataset.slug });
    if (r.ok) { const d = await r.json(); bm.textContent = d.bookmarked ? (bm.dataset.type === "topic" ? "★ Bookmarked" : "★") : (bm.dataset.type === "topic" ? "☆ Bookmark" : "☆"); }
  });
  const cb = $("#btn-complete");
  if (cb) cb.addEventListener("click", async () => {
    const done = !cb.dataset.done;
    const r = await post("/api/progress/", { topic: cb.dataset.slug, status: done ? "completed" : "in_progress" });
    if (r.ok) { cb.dataset.done = done ? "1" : ""; cb.textContent = done ? "✓ Completed" : "Mark complete"; cb.classList.toggle("primary", !done); }
  });

  // landing page demo (pre-computed trace of the PRD example)
  const demo = $("#demo");
  if (demo) {
    const lines = ["numbers = [10, 20, 30]", "", "for number in numbers:", "    print(number)"];
    const N = "[10, 20, 30]";
    const steps = [
      { l: 1, v: { numbers: N }, it: "0 of 3", out: "" },
      { l: 3, v: { numbers: N, number: 10 }, it: "1 of 3", out: "" },
      { l: 4, v: { numbers: N, number: 10 }, it: "1 of 3", out: "10" },
      { l: 3, v: { numbers: N, number: 20 }, it: "2 of 3", out: "10" },
      { l: 4, v: { numbers: N, number: 20 }, it: "2 of 3", out: "10\n20" },
      { l: 3, v: { numbers: N, number: 30 }, it: "3 of 3", out: "10\n20" },
      { l: 4, v: { numbers: N, number: 30 }, it: "3 of 3", out: "10\n20\n30" },
    ];
    let i = 0, timer = null;
    const code = $("#demo-code");
    code.innerHTML = lines.map((t, k) => '<div data-l="' + (k + 1) + '"><b>' + (k + 1) + "</b>" + esc(t) + "</div>").join("");
    function draw() {
      const s = steps[i];
      code.querySelectorAll("div").forEach((d) => d.classList.toggle("cur", +d.dataset.l === s.l));
      $("#demo-vars").innerHTML = Object.entries(s.v).map(([k, v]) => esc(k) + " = " + esc(v)).join("<br>");
      $("#demo-iter").textContent = s.it;
      $("#demo-out").textContent = s.out;
      $("#demo-count").textContent = "Step " + (i + 1) + " / " + steps.length;
    }
    const go = (d) => { i = Math.max(0, Math.min(steps.length - 1, i + d)); draw(); };
    const stop = () => { clearInterval(timer); timer = null; $("#demo-play").textContent = "▶"; };
    $("#demo-next").onclick = () => { stop(); go(1); };
    $("#demo-prev").onclick = () => { stop(); go(-1); };
    $("#demo-play").onclick = () => {
      if (timer) return stop();
      if (i === steps.length - 1) i = 0;
      $("#demo-play").textContent = "❚❚"; draw();
      timer = setInterval(() => { if (i >= steps.length - 1) return stop(); go(1); }, 1100);
    };
    draw();
  }
})();
