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

  // landing page demo (pre-computed example, same look as the Playground)
  const demo = $("#demo");
  if (demo) {
    const lines = ["numbers = [10, 20, 30]", "total = 0", "", "for n in numbers:", "    total += n", "    print(n)"];
    const L = [10, 20, 30];
    const S = (did, say, vars, out) => ({ did, say, vars, out });
    const steps = [
      S(0, "Ready! Nothing has run yet. Press <b>Next</b> and the first line will run.", {}, ""),
      S(1, "Creates a new list <code>[10, 20, 30]</code> and gives it the name <code>numbers</code>.", { numbers: L }, ""),
      S(2, "Creates a variable <code>total</code> and puts 0 in it.", { numbers: L, total: 0 }, ""),
      S(4, "Starts the loop over <code>numbers</code>. The first item goes into <code>n</code>: <code>n</code> = 10.", { numbers: L, total: 0, n: 10 }, ""),
      S(5, "Updates <code>total</code>: it was 0 and is now 10.", { numbers: L, total: 10, n: 10 }, ""),
      S(6, "Prints <code>10</code> to the Output box.", { numbers: L, total: 10, n: 10 }, "10"),
      S(4, "Next round of the loop: <code>n</code> = 20.", { numbers: L, total: 10, n: 20 }, "10"),
      S(5, "Updates <code>total</code>: it was 10 and is now 30.", { numbers: L, total: 30, n: 20 }, "10"),
      S(6, "Prints <code>20</code> to the Output box.", { numbers: L, total: 30, n: 20 }, "10\n20"),
    ];
    let i = 0, timer = null;
    const code = $("#demo-code");
    code.innerHTML = lines.map((t, k) => '<div data-l="' + (k + 1) + '"><b>' + (k + 1) + "</b>" + esc(t) + "</div>").join("");
    function pic(v) {
      const rows = Object.entries(v).map(([k, x]) => {
        if (Array.isArray(x)) return '<div class="var"><span class="tag">' + k + '</span><span class="val ptr" style="--h:210"><span class="dot" style="--h:210"></span></span><i>points to a list</i></div>';
        return '<div class="var"><span class="tag">' + k + '</span><span class="val t-int">' + x + "</span><i>number</i></div>";
      }).join("");
      const list = v.numbers ? '<div class="obj" style="--h:210;margin-top:10px;display:inline-block"><div class="obj-title"><span>List</span><span class="names">numbers</span></div><div class="cells">' + L.map((x, k) => '<div class="cellwrap"><div class="cell"><i>' + k + "</i><b>" + x + "</b></div></div>").join("") + "</div></div>" : "";
      return '<div class="frame" style="margin:0"><div class="frame-title"><span>Main program</span></div>' + (rows || '<div class="empty-frame">no variables yet</div>') + "</div>" + list;
    }
    function draw() {
      const s = steps[i];
      code.querySelectorAll("div").forEach((d) => d.classList.toggle("cur", +d.dataset.l === s.did));
      $("#demo-say").innerHTML = '<div class="say-head"><span class="pill">' + (i ? "Step " + i + " of " + (steps.length - 1) : "Start") + "</span></div>" + '<p class="say-text" style="font-size:1rem">' + s.say + "</p>";
      $("#demo-pic").innerHTML = pic(s.vars);
      $("#demo-out").textContent = s.out;
      $("#demo-count").textContent = i ? "Step " + i + " / " + (steps.length - 1) : "Start";
    }
    const go = (d) => { i = Math.max(0, Math.min(steps.length - 1, i + d)); draw(); };
    const stop = () => { clearInterval(timer); timer = null; $("#demo-play").textContent = "⏵ Auto-play"; };
    $("#demo-next").onclick = () => { stop(); go(1); };
    $("#demo-prev").onclick = () => { stop(); go(-1); };
    $("#demo-play").onclick = () => {
      if (timer) return stop();
      if (i === steps.length - 1) i = 0;
      $("#demo-play").textContent = "⏸ Pause"; draw();
      timer = setInterval(() => { if (i >= steps.length - 1) return stop(); go(1); }, 1600);
    };
    draw();
  }
})();
