/* Complexity analyzer: static growth curves + empirical timing of two implementations. */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const fact = (n) => { let r = 1; for (let i = 2; i <= n; i++) r *= i; return r; };
  const CLASSES = [
    { n: "O(1)", f: () => 1, c: "#16a34a" }, { n: "O(log n)", f: (n) => Math.log2(Math.max(n, 1)), c: "#0d9488" },
    { n: "O(n)", f: (n) => n, c: "#2563eb" }, { n: "O(n log n)", f: (n) => n * Math.log2(Math.max(n, 1)), c: "#7c3aed" },
    { n: "O(n²)", f: (n) => n * n, c: "#d97706" }, { n: "O(2ⁿ)", f: (n) => Math.pow(2, n), c: "#dc2626" }, { n: "O(n!)", f: (n) => fact(Math.round(n)), c: "#7f1d1d" },
  ];
  const fmt = (x) => (x > 1e12 ? x.toExponential(1) : Math.round(x * 100) / 100).toLocaleString("en-US");
  document.querySelectorAll("#cx-rows tr").forEach((tr) => {
    const c = CLASSES.find((k) => k.n === tr.dataset.c); if (!c) return;
    tr.querySelector(".n10").textContent = fmt(c.f(10));
    tr.querySelector(".n1k").textContent = c.n === "O(2ⁿ)" || c.n === "O(n!)" ? "astronomical" : fmt(c.f(1000));
  });
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

  function setup(canvas) {
    const dpr = window.devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
    canvas.width = w * dpr; canvas.height = h * dpr;
    const g = canvas.getContext("2d"); g.scale(dpr, dpr); g.clearRect(0, 0, w, h);
    g.font = "12px " + css("--mono"); return { g, w, h };
  }
  function axes(g, w, h, pad, xl, yl) {
    g.strokeStyle = css("--line"); g.fillStyle = css("--muted"); g.lineWidth = 1;
    g.beginPath(); g.moveTo(pad, 10); g.lineTo(pad, h - pad); g.lineTo(w - 10, h - pad); g.stroke();
    g.fillText(xl, w - 10 - g.measureText(xl).width, h - 8); g.save(); g.translate(14, pad + 60); g.rotate(-Math.PI / 2); g.fillText(yl, 0, 0); g.restore();
  }
  function growth() {
    const cv = $("#growth"); if (!cv) return;
    const { g, w, h } = setup(cv), pad = 44, maxN = 10, ymax = 100;
    axes(g, w, h, pad, "input size n", "operations");
    const X = (n) => pad + ((w - pad - 14) * n) / maxN, Y = (v) => h - pad - ((h - pad - 14) * Math.min(v, ymax)) / ymax;
    CLASSES.forEach((c) => {
      g.strokeStyle = c.c; g.lineWidth = 2; g.beginPath();
      for (let n = 0; n <= maxN; n += 0.1) { const x = X(n), y = Y(c.f(Math.max(n, n === 0 ? 0.01 : n))); n === 0 ? g.moveTo(x, y) : g.lineTo(x, y); }
      g.stroke();
    });
    $("#growth-legend").innerHTML = CLASSES.map((c) => '<span><i style="background:' + c.c + '"></i>' + c.n + "</span>").join("");
  }
  growth();
  document.addEventListener("pt-theme", () => { growth(); if (last) plot(last); });
  window.addEventListener("resize", () => { growth(); if (last) plot(last); });

  /* ---- empirical comparison ---- */
  let last = null;
  function slope(pts) {
    const p = pts.filter((q) => q[0] > 0 && q[1] > 0.001);
    if (p.length < 3) return null;
    const xs = p.map((q) => Math.log(q[0])), ys = p.map((q) => Math.log(q[1]));
    const mx = xs.reduce((a, b) => a + b) / xs.length, my = ys.reduce((a, b) => a + b) / ys.length;
    let num = 0, den = 0; xs.forEach((x, i) => { num += (x - mx) * (ys[i] - my); den += (x - mx) * (x - mx); });
    return den ? num / den : null;
  }
  function guess(k) {
    if (k === null) return "not enough measurable data";
    if (k < 0.3) return "≈ constant or logarithmic";
    if (k < 1.3) return "≈ linear, O(n)";
    if (k < 1.7) return "≈ O(n log n)";
    if (k < 2.5) return "≈ quadratic, O(n²)";
    return "worse than quadratic";
  }
  function plot(d) {
    const cv = $("#bench-chart"), { g, w, h } = setup(cv), pad = 52;
    axes(g, w, h, pad, "n", "time (ms)");
    const all = d.a.concat(d.b), maxN = Math.max(...all.map((p) => p[0]), 1), maxT = Math.max(...all.map((p) => p[1]), 0.01);
    const X = (n) => pad + ((w - pad - 14) * n) / maxN, Y = (t) => h - pad - ((h - pad - 14) * t) / maxT;
    g.fillStyle = css("--muted"); g.fillText(String(Math.round(maxN)), w - 40, h - pad + 16); g.fillText(maxT.toFixed(2), 4, 20);
    [[d.a, "#2563eb"], [d.b, "#d97706"]].forEach(([pts, col]) => {
      g.strokeStyle = col; g.fillStyle = col; g.lineWidth = 2; g.beginPath();
      pts.forEach((p, i) => (i ? g.lineTo(X(p[0]), Y(p[1])) : g.moveTo(X(p[0]), Y(p[1])))); g.stroke();
      pts.forEach((p) => { g.beginPath(); g.arc(X(p[0]), Y(p[1]), 3, 0, 7); g.fill(); });
    });
  }
  const rt = new PT.Runtime();
  rt.onstatus = (k, t) => { const c = $("#rt-status"); c.className = "chip " + k; c.textContent = t; };
  const run = $("#bench-run");
  run.onclick = async () => {
    const sizes = $("#sizes").value.split(/[ ,]+/).map(Number).filter((n) => n > 0 && n <= 1e7).slice(0, 12);
    if (sizes.length < 3) { $("#bench-msg").textContent = "Enter at least three sizes, e.g. 100, 200, 400."; return; }
    run.disabled = true; $("#bench-msg").textContent = "Measuring…";
    try {
      const [a, b] = [await rt.bench($("#code-a").value, sizes, 4000), await rt.bench($("#code-b").value, sizes, 4000)];
      for (const [r, name] of [[a, "A"], [b, "B"]]) if (r.fatal) { $("#bench-msg").textContent = "Implementation " + name + ": " + r.fatal; run.disabled = false; return; }
      last = { a: a.points, b: b.points }; plot(last);
      const ka = slope(a.points), kb = slope(b.points);
      $("#bench-legend").innerHTML = '<span><i style="background:#2563eb"></i>A</span><span><i style="background:#d97706"></i>B</span>';
      $("#bench-msg").innerHTML = "Growth exponent (slope on a log-log plot): <strong>A ≈ " + (ka === null ? "n/a" : ka.toFixed(2)) + "</strong> (" + guess(ka) + "), <strong>B ≈ " + (kb === null ? "n/a" : kb.toFixed(2)) + "</strong> (" + guess(kb) + ")." + (a.stopped || b.stopped ? " Stopped early to stay within the time budget." : "");
    } catch (e) { $("#bench-msg").textContent = e.message === "TIMEOUT" ? "Stopped after 20 seconds; try smaller sizes." : e.message; }
    run.disabled = false;
  };
})();
