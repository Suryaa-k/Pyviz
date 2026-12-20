/* Workspace: code editor + plain-English step explanations + a 2D picture of what the program is doing. */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const ws = $("#ws");
  if (!ws) return;
  const cfg = JSON.parse($("#ws-config").textContent);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const md = (t) => esc(t).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
  const csrf = () => (document.querySelector('meta[name="csrf-token"]') || {}).content || "";
  const hue = (id) => (id * 67 + 20) % 360;
  const clip = (s, n) => (s.length > n ? s.slice(0, n - 1) + "…" : s);
  const storeKey = "pt-code:" + location.pathname;
  let original = cfg.starter || cfg.code;
  const FT = { int: "number", float: "decimal", str: "text", bool: "true / false", NoneType: "nothing", complex: "complex", range: "range", bytes: "bytes" };
  const KIND = { list: "list", tuple: "tuple", set: "set", dict: "dictionary", obj: "object", func: "function", class: "class" };
  const PTR = /^(i|j|k|l|r|lo|hi|low|high|mid|left|right|start|end|idx|index|pos|slow|fast|front|rear|p|q)$/;
  const ROWN = /^(i|r|row|y)$/, COLN = /^(j|c|col|x)$/;

  const rt = new PT.Runtime();
  rt.onstatus = (kind, text) => {
    const c = $("#rt-status"); if (!c) return;
    c.className = "chip " + kind;
    c.textContent = kind === "ready" ? "Python is ready ✓" : kind === "bad" ? "Python could not load" : kind === "busy" && /running/.test(text) ? "Running…" : "Getting Python ready…";
  };

  /* ---------------- editor ---------------- */
  const KEYWORDS = "False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield".split(" ");
  const BUILTINS = "abs all any bin bool chr dict divmod enumerate filter float format input int isinstance iter len list map max min next open ord pow print range repr reversed round set sorted str sum tuple type zip".split(" ");
  const Editor = {
    ed: null, mon: null, ta: null, decos: [], onchange: () => {},
    get() { return this.ed ? this.ed.getValue() : this.ta.value; },
    set(v) { this.ed ? this.ed.setValue(v) : (this.ta.value = v); },
    marks(done, next) {
      if (!this.ed) return;
      const R = (n) => new this.mon.Range(n, 1, n, 1), d = [];
      if (done) d.push({ range: R(done), options: { isWholeLine: true, className: "done-line", glyphMarginClassName: "done-glyph" } });
      if (next && next !== done) d.push({ range: R(next), options: { isWholeLine: true, className: "next-line", glyphMarginClassName: "next-glyph" } });
      this.decos = this.ed.deltaDecorations(this.decos, d);
      const n = next || done; if (n) this.ed.revealLineInCenterIfOutsideViewport(n);
    },
    error(n, msg) {
      if (!this.ed) return;
      const model = this.ed.getModel();
      this.mon.editor.setModelMarkers(model, "pt", n ? [{ severity: 8, message: msg, startLineNumber: n, startColumn: 1, endLineNumber: n, endColumn: model.getLineMaxColumn(n) }] : []);
    },
    init(done) {
      const initial = cfg.code;
      const fallback = () => {
        const ta = document.createElement("textarea");
        ta.id = "editor-fallback"; ta.value = initial; ta.spellcheck = false; ta.setAttribute("aria-label", "Python code");
        ta.addEventListener("keydown", (e) => { if (e.key === "Tab") { e.preventDefault(); ta.setRangeText("    ", ta.selectionStart, ta.selectionEnd, "end"); } });
        ta.addEventListener("input", () => this.onchange());
        $("#editor").appendChild(ta); this.ta = ta;
        $("#editor-note").textContent = "(simple editor)";
        done();
      };
      if (!(window.require && window.require.config)) return fallback();
      const base = "https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min/";
      window.MonacoEnvironment = { getWorkerUrl: () => URL.createObjectURL(new Blob(["self.MonacoEnvironment={baseUrl:'" + base + "'};importScripts('" + base + "vs/base/worker/workerMain.js');"], { type: "text/javascript" })) };
      window.require.config({ paths: { vs: base + "vs" } });
      let finished = false;
      const guard = setTimeout(() => { if (!finished) { finished = true; fallback(); } }, 9000);
      window.require(["vs/editor/editor.main"], () => {
        if (finished) return; finished = true; clearTimeout(guard);
        const m = (this.mon = window.monaco);
        this.ed = m.editor.create($("#editor"), {
          value: initial, language: "python", theme: document.documentElement.dataset.theme === "dark" ? "vs-dark" : "vs",
          automaticLayout: true, minimap: { enabled: false }, fontFamily: "JetBrains Mono, ui-monospace, monospace", fontSize: 15,
          glyphMargin: true, scrollBeyondLastLine: false, tabSize: 4, insertSpaces: true, renderLineHighlight: "none", padding: { top: 10 },
          quickSuggestions: true, wordBasedSuggestions: "currentDocument",
        });
        m.languages.registerCompletionItemProvider("python", {
          provideCompletionItems: (model, pos) => {
            const w = model.getWordUntilPosition(pos);
            const range = { startLineNumber: pos.lineNumber, endLineNumber: pos.lineNumber, startColumn: w.startColumn, endColumn: w.endColumn };
            const K = m.languages.CompletionItemKind;
            return { suggestions: KEYWORDS.map((k) => ({ label: k, kind: K.Keyword, insertText: k, range })).concat(BUILTINS.map((b) => ({ label: b, kind: K.Function, insertText: b, range }))) };
          },
        });
        this.ed.onDidChangeModelContent(() => this.onchange());
        document.addEventListener("pt-theme", (e) => m.editor.setTheme(e.detail === "dark" ? "vs-dark" : "vs"));
        done();
      }, () => { if (!finished) { finished = true; clearTimeout(guard); fallback(); } });
    },
  };

  /* ---------------- state ---------------- */
  let trace = [], idx = 0, timer = null, result = null, barsOn = !!cfg.bars, prevOutLen = 0;
  const lines = () => Editor.get().split("\n");
  const lineText = (n) => { const l = lines()[n - 1]; return l == null ? "" : l.trim(); };

  /* ---------------- explanation card ---------------- */
  function sayHTML(html, cls) { const el = $("#say"); el.className = "say " + (cls || ""); el.innerHTML = html; }
  function welcome() {
    sayHTML('<div class="say-head"><span class="pill soft">Welcome</span></div><p class="say-text">Press <b>▶ Run</b> to watch this code run — one line at a time.</p><div class="say-next">I will explain every step here in plain English.</div>');
    $("#stage").innerHTML = '<div class="welcome"><h3>How this works</h3><ol><li>Read the code on the left.</li><li>Press <b>▶ Run</b>.</li><li>Press <b>Next ▶</b> to run one line. The picture below changes and I explain what happened.</li></ol><p class="muted" style="font-size:.9rem">Tip: you can change the code and run it again.</p></div>';
    $("#con-out").textContent = ""; $("#step-count").textContent = "Not started";
    $("#step-range").max = 0; $("#step-range").value = 0; setNav();
  }
  function errorCard(err, extra) {
    let h = '<div class="say-head"><span class="pill" style="background:var(--err)">Something went wrong</span>' + (err.line ? '<span class="pill soft">Line ' + err.line + "</span>" : "") + "</div>";
    if (err.line) h += '<div class="say-code">' + esc(lineText(err.line)) + "</div>";
    h += '<p class="say-text"><b>' + esc(err.type) + "</b>: " + esc(err.msg) + "</p>";
    if (err.help) h += '<div class="help">💡 ' + esc(err.help) + "</div>";
    if (extra) h += '<div class="say-next">' + extra + "</div>";
    return h;
  }
  function setNav() {
    const has = trace.length > 0;
    $("#btn-prev").disabled = !has || idx === 0;
    $("#btn-next").disabled = !has || idx >= trace.length - 1;
    $("#btn-play").disabled = !has;
    $("#step-range").disabled = !has;
  }

  /* ---------------- picture ---------------- */
  const same = (a, ha, b, hb) => !!a && !!b && a.k === b.k && (a.k === "p" ? a.v === b.v && a.t === b.t : a.id === b.id && JSON.stringify(ha[a.id]) === JSON.stringify(hb[b.id]));
  const lab = (o) => { for (const k of ["val", "data", "value", "key", "name"]) if (o.attrs[k] && o.attrs[k].k === "p") return o.attrs[k].v; const k = Object.keys(o.attrs).find((a) => !["next", "prev", "left", "right"].includes(a) && o.attrs[a].k === "p"); return k ? o.attrs[k].v : "•"; };
  const unq = (v) => v.replace(/^'|'$/g, "");
  const dotFor = (id) => '<span class="dot" data-target="' + id + '" style="--h:' + hue(id) + '"></span>';
  const cellInner = (e) => (e.k === "r" ? dotFor(e.id) : '<span class="t-' + esc(e.t) + '">' + esc(clip(e.v, 9)) + "</span>");

  function scene(s, p) {
    const heap = s.heap, ph = p ? p.heap : {}, nameMap = {}, consumed = new Set(), cards = [];
    s.stack.forEach((f) => Object.entries(f.vars).forEach(([n, e]) => { if (e.k === "r") (nameMap[e.id] = nameMap[e.id] || []).push(n); }));
    const ptrs = {};
    s.stack.forEach((f) => Object.entries(f.vars).forEach(([n, e]) => { if (e.k === "p" && e.t === "int" && PTR.test(n)) ptrs[n] = +e.v; }));
    const nameTags = (id) => (nameMap[id] || []).map((n) => '<span class="names">' + esc(n) + "</span>").join(" ");
    const isNew = (id) => !ph[id];
    const objChanged = (id) => ph[id] && JSON.stringify(ph[id]) !== JSON.stringify(heap[id]);
    const anim = (id) => (isNew(id) && p ? "new-anim" : objChanged(id) ? "chg-anim" : "");
    const shell = (id, title, body, cls) => '<div class="obj ' + (cls || "") + " " + anim(id) + '" data-obj="' + id + '" style="--h:' + hue(id) + '"><div class="obj-title">' + title + "</div>" + body + "</div>";
    const titleOf = (id, word, sub) => '<span>' + word + "</span>" + nameTags(id) + ((nameMap[id] || []).length > 1 ? '<span class="shared">shared by ' + nameMap[id].length + " names</span>" : "") + (sub ? "<small>" + sub + "</small>" : "");
    const ids = Object.keys(heap).map(Number).sort((a, b) => a - b);

    /* linked lists */
    const nodes = ids.filter((id) => heap[id].kind === "obj" && "next" in heap[id].attrs);
    if (nodes.length) {
      const set = new Set(nodes), indeg = {};
      nodes.forEach((id) => { const n = heap[id].attrs.next; if (n && n.k === "r" && set.has(n.id)) indeg[n.id] = (indeg[n.id] || 0) + 1; });
      const heads = nodes.filter((id) => !indeg[id]);
      if (!heads.length) heads.push(nodes[0]);
      heads.forEach((h) => {
        const seen = new Set(), parts = []; let cur = h, back = null;
        const dbl = nodes.some((id) => "prev" in heap[id].attrs);
        while (cur != null && !consumed.has(cur) && parts.length < 16) {
          if (seen.has(cur)) { back = cur; break; }
          seen.add(cur);
          const o = heap[cur], pv = ph[cur] ? lab(ph[cur]) : null;
          const tags = (nameMap[cur] || []).map((n) => "<span>" + esc(n) + "</span>").join("");
          parts.push('<div class="lwrap"><div class="nametags">' + tags + '</div><div class="lnode ' + (pv !== null && pv !== lab(o) ? "chg" : "") + '" data-obj="' + cur + '"><div class="lv">' + esc(clip(unq(lab(o)), 8)) + '</div><div class="ln">' + (dbl ? "⇄" : "→") + "</div></div></div>");
          const nx = o.attrs.next; cur = nx && nx.k === "r" && set.has(nx.id) ? nx.id : null;
        }
        seen.forEach((i) => consumed.add(i));
        const ending = back ? '<span class="lnone">↩ loops back to a node</span>' : '<span class="lnone">→ None</span>';
        const body = '<div class="chain">' + parts.join('<span class="larrow">→</span>') + ending + "</div>";
        const nm = (nameMap[h] || []).length ? nameTags(h) : "";
        cards.push({ id: h, html: '<div class="obj ' + (isNew(h) && p ? "new-anim" : "") + '" data-obj="grp' + h + '" style="--h:' + hue(h) + '"><div class="obj-title"><span>Linked list</span>' + nm + "<small>each box holds a value and points to the next box</small></div>" + body + "</div>" });
      });
    }
    /* binary trees */
    const tn = ids.filter((id) => heap[id].kind === "obj" && !consumed.has(id) && ("left" in heap[id].attrs || "right" in heap[id].attrs));
    if (tn.length) {
      const set = new Set(tn), child = new Set();
      tn.forEach((id) => ["left", "right"].forEach((k) => { const c = heap[id].attrs[k]; if (c && c.k === "r" && set.has(c.id)) child.add(c.id); }));
      const roots = tn.filter((id) => !child.has(id));
      if (!roots.length) roots.push(tn[0]);
      roots.forEach((root) => {
        const ns = [], es = []; let counter = 0;
        (function walk(i, d, par) {
          if (ns.length >= 31 || i == null || consumed.has(i) || !set.has(i)) return;
          const o = heap[i], g = (k) => (o.attrs[k] && o.attrs[k].k === "r" ? o.attrs[k].id : null);
          consumed.add(i);
          walk(g("left"), d + 1, i);
          ns.push({ id: i, x: counter++, y: d, label: lab(o) });
          if (par != null) es.push([par, i]);
          walk(g("right"), d + 1, i);
        })(root, 0, null);
        const by = {}; ns.forEach((n) => (by[n.id] = n));
        const W = ns.length * 52 + 20, H = (Math.max(...ns.map((n) => n.y)) + 1) * 62 + 24, X = (n) => 30 + n.x * 52, Y = (n) => 34 + n.y * 62;
        let svg = '<svg viewBox="0 0 ' + W + " " + H + '" width="' + W + '" role="img" aria-label="Binary tree">';
        es.forEach((e) => { svg += '<line x1="' + X(by[e[0]]) + '" y1="' + Y(by[e[0]]) + '" x2="' + X(by[e[1]]) + '" y2="' + Y(by[e[1]]) + '" stroke="currentColor" opacity=".4" stroke-width="2"/>'; });
        ns.forEach((n) => {
          const nm = (nameMap[n.id] || []).join(", ");
          svg += '<g class="tnode ' + (nm ? "cur" : "") + '" data-obj="' + n.id + '"><circle cx="' + X(n) + '" cy="' + Y(n) + '" r="19"/><text x="' + X(n) + '" y="' + (Y(n) + 4) + '">' + esc(clip(unq(n.label), 4)) + "</text>" + (nm ? '<text class="lab" x="' + X(n) + '" y="' + (Y(n) - 24) + '">' + esc(clip(nm, 12)) + "</text>" : "") + "</g>";
        });
        cards.push({ id: root, html: '<div class="obj treebox ' + (isNew(root) && p ? "new-anim" : "") + '" data-obj="grp' + root + '" style="--h:' + hue(root) + '"><div class="obj-title"><span>Binary tree</span><small>each circle is a node with a left and a right child</small></div>' + svg + "</svg></div>" });
      });
    }
    /* everything else */
    const isPrimList = (o) => o && o.kind === "list" && o.items.length && o.items.every((c) => c.k === "p");
    const gridOf = {}, graphOf = {};
    ids.forEach((id) => {
      const o = heap[id];
      if (consumed.has(id)) return;
      if (o.kind === "list" && o.items.length && o.items.every((e) => e.k === "r" && isPrimList(heap[e.id]))) { gridOf[id] = true; o.items.forEach((e) => consumed.add(e.id)); }
      if (o.kind === "dict" && o.pairs.length && o.pairs.length <= 12 && o.pairs.every((pr) => pr[0].k === "p" && pr[1].k === "r" && heap[pr[1].id] && (heap[pr[1].id].kind === "list" || heap[pr[1].id].kind === "set") && heap[pr[1].id].items.every((x) => x.k === "p")) && o.pairs.some((pr) => heap[pr[1].id].items.length)) { graphOf[id] = true; o.pairs.forEach((pr) => consumed.add(pr[1].id)); }
    });
    ids.forEach((id) => {
      const o = heap[id];
      if ((consumed.has(id) && !gridOf[id] && !graphOf[id]) || o.kind === "func" || o.kind === "class") return;
      const po = ph[id], names = nameMap[id] || [];
      const nm0 = names[0] || "";
      if (o.kind === "list" || o.kind === "tuple") {
        const rows = o.items.map((e) => (e.k === "r" ? heap[e.id] : null));
        if (gridOf[id]) {
          const cols = Math.max(...rows.map((r) => r.items.length));
          const ri = Object.entries(ptrs).filter(([n]) => ROWN.test(n)).map(([, v]) => v), ci = Object.entries(ptrs).filter(([n]) => COLN.test(n)).map(([, v]) => v);
          let t = '<table class="grid2d"><tr><th></th>' + Array.from({ length: cols }, (_, c) => '<th class="' + (ci.includes(c) ? "on" : "") + '">' + c + "</th>").join("") + "</tr>";
          rows.forEach((r, i) => {
            const pr = po && ph[o.items[i].id];
            t += '<tr data-obj="' + o.items[i].id + '"><th class="' + (ri.includes(i) ? "on" : "") + '">' + i + "</th>" + r.items.map((e, c) => '<td class="' + (pr && (c >= pr.items.length || pr.items[c].v !== e.v) ? "chg chg-anim" : "") + '">' + esc(e.v) + "</td>").join("") + "</tr>";
          });
          cards.push({ id, html: shell(id, titleOf(id, "Table (list of lists)", "rows go down, columns go across"), t + "</table>") });
          return;
        }
        const stack = /stack/i.test(nm0), queue = /queue|deque/i.test(nm0) || o.t === "deque";
        const at = {};
        if (!stack && !queue) Object.entries(ptrs).forEach(([n, v]) => { if (v >= 0 && v < o.items.length) (at[v] = at[v] || []).push(n); });
        const cell = (e, i) => {
          const chg = po && po.items && (i >= po.items.length || !same(e, heap, po.items[i], ph));
          return '<div class="cell ' + (chg ? "chg chg-anim" : "") + '"><i>' + i + "</i><b>" + cellInner(e) + "</b></div>";
        };
        let body;
        if (stack) body = '<div class="vstack">' + o.items.map((e, i) => cell(e, i)).join("") + '<div class="lbl">⬆ top is the newest</div></div>';
        else if (queue) body = '<div class="fifo"><small>front</small><div class="cells">' + o.items.map((e, i) => '<div class="cellwrap">' + cell(e, i) + "</div>").join("") + "</div><small>back</small></div>";
        else body = '<div class="cells">' + o.items.map((e, i) => '<div class="cellwrap">' + cell(e, i) + '<div class="mk">' + (at[i] ? "▲" + at[i].map((n) => "<span>" + esc(n) + "</span>").join("") : "") + "</div></div>").join("") + "</div>" + (o.items.length ? "" : '<div class="note">empty list</div>');
        if (barsOn && o.kind === "list" && !stack && !queue && o.items.length >= 3 && o.items.every((e) => e.k === "p" && (e.t === "int" || e.t === "float"))) {
          const vals = o.items.map((e) => parseFloat(e.v)), mx = Math.max(...vals.map(Math.abs), 1), pts = new Set(Object.keys(at).map(Number));
          body += '<div class="bars">' + vals.map((v, i) => '<div class="' + (po && po.items && po.items[i] && po.items[i].v !== o.items[i].v ? "chg" : pts.has(i) ? "pt" : "") + '" style="height:' + Math.max(5, Math.round((Math.abs(v) / mx) * 100)) + '%"><span>' + esc(o.items[i].v) + "</span></div>").join("") + "</div>";
        }
        const word = stack ? "Stack" : queue ? "Queue" : o.kind === "tuple" ? "Tuple" : "List";
        const sub = stack ? "last in, first out" : queue ? "first in, first out" : o.kind === "tuple" ? "cannot be changed" : "";
        cards.push({ id, html: shell(id, titleOf(id, word, sub), body) });
      } else if (o.kind === "set") {
        cards.push({ id, html: shell(id, titleOf(id, "Set", "no order, no duplicates"), '<div class="pills">' + o.items.map((e) => '<span class="' + (po && po.items && !po.items.some((x) => x.v === e.v) ? "chg chg-anim" : "") + '">' + esc(e.v || "") + "</span>").join("") + "</div>" + (o.items.length ? "" : '<div class="note">empty set</div>')) });
      } else if (o.kind === "dict") {
        if (graphOf[id]) {
          cards.push({ id, html: graphCard(id, o, heap, s, titleOf(id, "Graph", "circles are nodes, arrows are connections")) });
        } else {
          const pm = {}; if (po && po.pairs) po.pairs.forEach((pr) => (pm[pr[0].v || "#" + pr[0].id] = pr[1]));
          const rows = o.pairs.map((pr) => { const key = pr[0].v || "#" + pr[0].id, chg = po && !(key in pm && same(pr[1], heap, pm[key], ph)); return '<tr class="' + (chg ? "chg chg-anim" : "") + '"><td class="k">' + cellInner(pr[0]) + '</td><td class="v">' + cellInner(pr[1]) + "</td></tr>"; }).join("");
          cards.push({ id, html: shell(id, titleOf(id, "Dictionary", "each key points to a value"), '<table class="kv">' + rows + "</table>" + (o.pairs.length ? "" : '<div class="note">empty dictionary</div>')) });
        }
      } else if (o.kind === "obj") {
        const rows = Object.entries(o.attrs).map(([k, e]) => '<tr class="' + (po && po.attrs && !same(e, heap, po.attrs[k], ph) ? "chg chg-anim" : "") + '"><td>.' + esc(k) + '</td><td class="v">' + cellInner(e) + "</td></tr>").join("");
        cards.push({ id, html: shell(id, titleOf(id, o.t + " object", "a thing made from a class"), '<table class="kv attrs">' + rows + "</table>") });
      } else cards.push({ id, html: shell(id, titleOf(id, o.t, ""), '<div class="note">' + esc(o.repr || "") + "</div>") });
    });
    cards.sort((a, b) => a.id - b.id);

    /* variables / frames */
    const n = s.stack.length;
    let frames = "";
    s.stack.slice().reverse().forEach((f, k) => {
      const depth = n - 1 - k, pf = p && p.stack[depth] && p.stack[depth].name === f.name ? p.stack[depth] : null;
      const rows = Object.entries(f.vars).map(([name, e]) => {
        const changed = pf ? !same(e, heap, pf.vars[name], p.heap) : !!p, fresh = pf && !(name in pf.vars);
        const cls = (changed ? "chg " : "") + (fresh || (!pf && p) ? "new-anim" : changed ? "chg-anim" : "");
        const o = e.k === "r" ? heap[e.id] : null;
        let val, kind;
        if (e.k === "p") { val = '<span class="val t-' + esc(e.t) + '">' + esc(clip(e.v, 22)) + "</span>"; kind = FT[e.t] || e.t; }
        else if (o && (o.kind === "func" || o.kind === "class")) { val = '<span class="val fn">ƒ ' + esc(o.name) + "</span>"; kind = o.kind; }
        else { val = '<span class="val ptr" data-target="' + e.id + '" style="--h:' + hue(e.id) + '"><span class="dot" style="--h:' + hue(e.id) + '"></span></span>'; kind = "points to a " + (KIND[o && o.kind] || "object") + (o && o.kind === "obj" ? " (" + esc(o.t) + ")" : ""); }
        return '<div class="var ' + cls + '"><span class="tag">' + esc(name) + "</span>" + val + "<i>" + esc(kind) + "</i></div>";
      }).join("");
      const title = f.name === "Global frame" ? "Main program" : "Function <code>" + esc(f.name) + "</code>";
      frames += '<div class="frame ' + (k === 0 ? "top" : "") + '"><div class="frame-title"><span>' + title + "</span><small>" + (k === 0 && n > 1 ? "running now" : f.name === "Global frame" ? "variables live here" : "waiting") + "</small></div>" + (rows || '<div class="empty-frame">no variables yet</div>') + "</div>";
    });
    const hasNums = Object.values(heap).some((o) => o.kind === "list" && o.items.length >= 3 && o.items.every((e) => e.k === "p" && (e.t === "int" || e.t === "float")));
    return '<div class="legend-line">Left: your <b>variables</b> (labelled boxes). Right: the <b>things they point to</b>. An arrow means “this name points to that.” <span class="muted">' +
      (hasNums ? '<label class="togg" style="display:inline-flex;margin-left:8px"><input type="checkbox" id="bars-toggle" ' + (barsOn ? "checked" : "") + "> show as bars</label>" : "") + '</span></div><div class="scene"><div class="col-vars"><h4>' + (n > 1 ? "Call stack — newest call on top" : "Variables") + "</h4>" + frames + '</div><div class="col-objs"><h4>Objects</h4>' +
      (cards.length ? cards.map((c) => c.html).join("") : '<div class="none-yet">Nothing here yet. Lists, dictionaries and objects appear here when your code makes them.</div>') + '</div><svg class="arrows" id="arrows"></svg></div>';
  }

  function graphCard(id, o, heap, s, title) {
    const keys = o.pairs.map((pr) => pr[0].v), N = keys.length, R = Math.min(120, 34 + N * 18), cx = R + 44, cy = R + 34, pos = {};
    keys.forEach((k, i) => { const a = (2 * Math.PI * i) / N - Math.PI / 2; pos[k] = [cx + R * Math.cos(a), cy + R * Math.sin(a)]; });
    const role = {}, top = s.stack[s.stack.length - 1];
    s.stack.forEach((f) => Object.entries(f.vars).forEach(([nm, e]) => {
      if (e.k === "p" && /^(node|cur|current|u|v|n|start)$/.test(nm) && keys.includes(e.v)) role[e.v] = "cur";
      if (e.k === "r" && /^(visited|seen|order|result|path|done)$/.test(nm) && heap[e.id] && heap[e.id].items) heap[e.id].items.forEach((x) => { if (keys.includes(x.v) && !role[x.v]) role[x.v] = "vis"; });
    }));
    let edges = "";
    o.pairs.forEach((pr) => heap[pr[1].id].items.forEach((e) => {
      if (!pos[e.v]) return;
      const [x1, y1] = pos[pr[0].v], [x2, y2] = pos[e.v], dx = x2 - x1, dy = y2 - y1, d = Math.hypot(dx, dy) || 1;
      edges += '<line x1="' + (x1 + (dx / d) * 18) + '" y1="' + (y1 + (dy / d) * 18) + '" x2="' + (x2 - (dx / d) * 21) + '" y2="' + (y2 - (dy / d) * 21) + '" stroke="currentColor" opacity=".5" stroke-width="2" marker-end="url(#ah' + id + ')"/>';
    }));
    const W = 2 * cx, H = 2 * cy;
    let svg = '<svg viewBox="0 0 ' + W + " " + H + '" width="' + Math.min(W, 440) + '" role="img" aria-label="Graph"><defs><marker id="ah' + id + '" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="currentColor" opacity=".6"/></marker></defs>' + edges;
    keys.forEach((k) => { svg += '<g class="tnode ' + (role[k] || "") + '"><circle cx="' + pos[k][0] + '" cy="' + pos[k][1] + '" r="18"/><text x="' + pos[k][0] + '" y="' + (pos[k][1] + 4) + '">' + esc(unq(k)) + "</text></g>"; });
    const legend = '<div class="note">Yellow with a pink ring = the node being looked at now · green = already visited</div>';
    return '<div class="obj graphbox" data-obj="' + id + '" style="--h:' + hue(id) + '"><div class="obj-title">' + title + "</div>" + svg + "</svg>" + legend + "</div>";
  }

  function drawArrows() {
    const sc = $(".scene"), svg = $("#arrows");
    if (!sc || !svg) return;
    const sr = sc.getBoundingClientRect();
    svg.setAttribute("width", sc.scrollWidth); svg.setAttribute("height", sc.scrollHeight);
    let out = "";
    $$("[data-target]", sc).forEach((src) => {
      const id = src.dataset.target;
      const tgt = sc.querySelector('[data-obj="' + id + '"]') || sc.querySelector('[data-obj="grp' + id + '"]');
      if (!tgt) return;
      const a = src.getBoundingClientRect(), b = tgt.getBoundingClientRect();
      const x1 = a.left + a.width / 2 - sr.left, y1 = a.top + a.height / 2 - sr.top, col = "hsl(" + hue(+id) + ",62%,46%)";
      let x2, y2, d;
      if (b.left > a.right - 6) {
        x2 = b.left - sr.left - 3; y2 = b.top - sr.top + Math.min(b.height / 2, 26);
        const k = Math.max(40, (x2 - x1) / 2);
        d = "M" + x1 + "," + y1 + " C" + (x1 + k) + "," + y1 + " " + (x2 - k) + "," + y2 + " " + x2 + "," + y2;
      } else {
        const below = b.top > a.bottom;
        x2 = b.left + b.width / 2 - sr.left; y2 = (below ? b.top - 3 : b.bottom + 3) - sr.top;
        const k = Math.max(30, Math.abs(y2 - y1) / 2);
        d = "M" + x1 + "," + y1 + " C" + x1 + "," + (y1 + (below ? k : -k)) + " " + x2 + "," + (y2 + (below ? -k : k)) + " " + x2 + "," + y2;
      }
      const ah = x2 > x1 + 6 ? [[x2 - 9, y2 - 5], [x2 - 9, y2 + 5]] : [[x2 - 5, y2 + (y2 > y1 ? -9 : 9)], [x2 + 5, y2 + (y2 > y1 ? -9 : 9)]];
      out += '<g data-t="' + id + '"><path d="' + d + '" stroke="' + col + '"/><polygon points="' + x2 + "," + y2 + " " + ah[0].join(",") + " " + ah[1].join(",") + '" fill="' + col + '"/></g>';
    });
    svg.innerHTML = out;
  }

  /* ---------------- render a step ---------------- */
  function render() {
    if (!trace.length) return;
    const s = trace[idx], p = idx > 0 ? trace[idx - 1] : null, nx = trace[idx + 1] || null;
    const did = idx > 0 ? trace[idx - 1].line : null, next = nx ? nx.line : null, last = idx === trace.length - 1;
    Editor.marks(did, next);
    let h = '<div class="say-head"><span class="pill">' + (idx === 0 ? "Start" : "Step " + idx + " of " + (trace.length - 1)) + "</span>" + (did ? '<span class="pill soft">Line ' + did + " just ran</span>" : "") + "</div>";
    if (did) h += '<div class="say-code">' + esc(lineText(did) || "…") + "</div>";
    h += '<p class="say-text">' + md(s.say || "Runs line " + (did || s.line) + ".") + "</p>";
    if (next) h += '<div class="say-next">Next up → line ' + next + ": <code>" + esc(clip(lineText(next), 70)) + "</code></div>";
    else if (last) h += '<div class="say-next">' + (result && result.error ? "The program stopped here because of the error below." : "That is the end of the program. Press <b>Back</b> to review any step.") + "</div>";
    if (last && result && result.error) { sayHTML(errorCard(result.error, did ? "The error happened on the line shown above." : ""), "error"); }
    else sayHTML(h);
    if (last && result && result.truncated) $("#say").insertAdjacentHTML("beforeend", '<div class="help">This program ran for a very long time, so the picture stops after ' + esc(result.truncated) + ".</div>");
    $("#step-count").textContent = idx === 0 ? "Start" : "Step " + idx + " of " + (trace.length - 1);
    $("#step-range").max = trace.length - 1; $("#step-range").value = idx;
    const stage = $("#stage"), keep = stage.scrollTop;
    stage.innerHTML = scene(s, p);
    stage.scrollTop = keep;
    const bt = $("#bars-toggle"); if (bt) bt.onchange = () => { barsOn = bt.checked; render(); };
    requestAnimationFrame(drawArrows);
    const out = last && result ? result.stdout : s.out, o = $("#con-out");
    const was = Math.min(prevOutLen, out.length);
    o.innerHTML = idx > 0 && out.length > was && out.startsWith(trace[idx - 1].out || "") ? esc(out.slice(0, was)) + '<span class="newout">' + esc(out.slice(was)) + "</span>" : esc(out);
    prevOutLen = out.length;
    setNav();
  }
  window.addEventListener("resize", () => requestAnimationFrame(drawArrows));
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => requestAnimationFrame(drawArrows));
  $("#stage").addEventListener("mouseover", (e) => {
    $$(".obj.hl").forEach((o) => o.classList.remove("hl")); $$(".arrows path.hl").forEach((o) => o.classList.remove("hl"));
    const t = e.target.closest("[data-target]");
    if (t) { const o = $('[data-obj="' + t.dataset.target + '"]') || $('[data-obj="grp' + t.dataset.target + '"]'); if (o) o.classList.add("hl"); const g = $('g[data-t="' + t.dataset.target + '"] path'); if (g) g.classList.add("hl"); }
  });

  /* ---------------- stepping ---------------- */
  function go(i) { idx = Math.max(0, Math.min(trace.length - 1, i)); render(); }
  function stop() { clearTimeout(timer); timer = null; $("#btn-play").textContent = "⏵ Auto-play"; }
  function tick() { if (idx >= trace.length - 1) return stop(); go(idx + 1); timer = setTimeout(tick, +$("#speed").value || 1400); }
  function play() {
    if (!trace.length) return visualize();
    if (timer) return stop();
    if (idx >= trace.length - 1) go(0);
    $("#btn-play").textContent = "⏸ Pause";
    timer = setTimeout(tick, +$("#speed").value || 1400);
  }
  $("#btn-play").onclick = play;
  $("#btn-next").onclick = () => { stop(); go(idx + 1); };
  $("#btn-prev").onclick = () => { stop(); go(idx - 1); };
  $("#btn-first").onclick = () => { stop(); if (trace.length) go(0); };
  $("#step-range").oninput = (e) => { stop(); go(+e.target.value); };
  document.addEventListener("keydown", (e) => {
    if (e.target.closest("input, textarea, select, .monaco-editor, [contenteditable]") || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === "ArrowRight") { stop(); go(idx + 1); e.preventDefault(); }
    else if (e.key === "ArrowLeft") { stop(); go(idx - 1); e.preventDefault(); }
    else if (e.key === " " && trace.length) { play(); e.preventDefault(); }
  });

  /* ---------------- running ---------------- */
  const disableRun = (on) => ["btn-visualize", "btn-run-tests", "btn-submit"].forEach((id) => { const b = document.getElementById(id); if (b) b.disabled = on; });
  const updateInputBox = () => { $("#inputbox").hidden = !/\binput\s*\(/.test(Editor.get()); };

  async function visualize() {
    stop(); Editor.error(0); Editor.marks(0, 0); $("#con-out").textContent = ""; prevOutLen = 0;
    let src = Editor.get(), userLines = null, note = "";
    if (cfg.mode === "problem") {
      const t = cfg.tests[0];
      userLines = src.split("\n").length;
      src += "\nimport json as _pt_json\n_pt_args = _pt_json.loads(" + JSON.stringify(JSON.stringify(t.args)) + ")\n";
      if (cfg.problemMode === "linked_list") src += "_pt_args = [_pt_build_list(_pt_args[0])]\n";
      if (cfg.problemMode === "tree") src += "_pt_args = [_pt_build_tree(_pt_args[0])]\n";
      src += "_pt_result = " + cfg.func + "(*_pt_args)\n";
      if (cfg.problemMode === "plain") src += "print(_pt_result)\n";
      note = "Watching example 1: " + cfg.func + "(" + t.args.map((a) => JSON.stringify(a)).join(", ") + ")";
    }
    sayHTML('<div class="say-head"><span class="pill soft">' + (rt.ready ? "Running…" : "Getting Python ready") + '</span></div><p class="say-text">' + (rt.ready ? "Running your code…" : "Getting Python ready in your browser. This only takes a moment the first time.") + "</p>");
    disableRun(true);
    try {
      const r = await rt.trace(src, $("#stdin").value, userLines);
      result = r; trace = r.steps; idx = 0;
      if (!trace.length) {
        $("#stage").innerHTML = '<div class="welcome"><h3>Nothing ran</h3><p>' + (r.error ? "There is a mistake in the code, so the program could not start. Fix it and press Run again." : "There was no code to run.") + "</p></div>";
        sayHTML(r.error ? errorCard(r.error) : '<p class="say-text">There was nothing to run.</p>', r.error ? "error" : "");
        $("#con-out").textContent = r.stdout || ""; $("#step-count").textContent = "Not started";
        if (r.error) Editor.error(r.error.line, r.error.type + ": " + r.error.msg);
        setNav();
      } else {
        render();
        if (note) $("#say").insertAdjacentHTML("afterbegin", '<div class="note" style="margin:0 0 6px">' + esc(note) + "</div>");
        if (r.error) Editor.error(r.error.line, r.error.type + ": " + r.error.msg);
      }
    } catch (e) {
      sayHTML('<p class="say-text">' + esc(e.message === "TIMEOUT" ? "Your program ran for more than 10 seconds, so it was stopped. It may contain a loop that never ends. Python is restarting." : e.message) + "</p>", "error");
    } finally { disableRun(false); }
  }
  $("#btn-visualize").onclick = visualize;

  async function runTests(submit) {
    stop(); const wrap = $("#con-tests-wrap"), box = $("#con-tests");
    wrap.hidden = false; box.innerHTML = '<div class="muted">Running the tests…</div>'; disableRun(true);
    try {
      const r = await rt.tests(Editor.get(), cfg.func, cfg.tests, cfg.problemMode, cfg.compare);
      if (r.fatal) { box.innerHTML = '<div class="out-err">' + esc(r.fatal) + "</div>"; if (submit) report(0, cfg.tests.length, true); return; }
      const passed = r.results.filter((x) => x.ok).length, total = r.results.length;
      let h = '<div class="sum ' + (passed === total ? "ok" : "") + '">' + (passed === total ? "✓ All tests passed — nice work!" : passed + " of " + total + " tests passed") + '</div><div class="muted" style="margin-bottom:8px">Time: ' + r.ms + " ms · Memory (peak): " + (r.kb ? r.kb + " KB" : "n/a") + "</div>";
      h += r.results.map((x, i) => {
        const visible = i < cfg.examples;
        let line = '<div class="t ' + (x.ok ? "ok" : "bad") + '"><b>' + (visible ? "Example " : "Test ") + (i + 1) + "</b> " + (x.ok ? "passed" : "did not pass");
        if (!x.ok || visible) line += '<div class="muted">input: ' + esc(x.args) + "<br>expected: " + esc(x.expected) + "<br>" + (x.err ? '<span class="out-err">' + esc(x.err) + "</span>" : "your answer: " + esc(x.got)) + "</div>";
        return line + "</div>";
      }).join("");
      if (r.stdout) h += '<div class="muted" style="margin-top:8px">Your print output:<pre style="margin-top:4px">' + esc(r.stdout) + "</pre></div>";
      box.innerHTML = h;
      if (submit) report(passed, total, false, r);
    } catch (e) {
      box.innerHTML = '<div class="out-err">' + esc(e.message === "TIMEOUT" ? "The tests were stopped after 15 seconds (maybe a loop that never ends). Python is restarting." : e.message) + "</div>";
    } finally { disableRun(false); }
  }
  async function report(passed, total, error, r) {
    const res = await fetch("/api/submit/", { method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
      body: JSON.stringify({ problem: cfg.slug, source: Editor.get(), passed, total, error: !!error, runtime_ms: r && r.ms, memory_kb: r && r.kb }) });
    const note = document.createElement("div"); note.className = "muted"; note.style.marginBottom = "8px";
    note.textContent = res.status === 401 ? "Log in to save your submissions." : res.ok ? "Submission saved to your account." : "Could not save the submission.";
    $("#con-tests").prepend(note);
  }
  if ($("#btn-run-tests")) { $("#btn-run-tests").onclick = () => runTests(false); $("#btn-submit").onclick = () => runTests(true); $("#btn-close-tests").onclick = () => ($("#con-tests-wrap").hidden = true); }

  /* ---------------- toolbar extras ---------------- */
  const closeMore = () => { const d = $(".more"); if (d) d.open = false; };
  $("#btn-reset").onclick = () => { closeMore(); stop(); Editor.set(original); try { localStorage.removeItem(storeKey); } catch (e) {} trace = []; Editor.marks(0, 0); Editor.error(0); welcome(); };
  $("#btn-format").onclick = () => { closeMore(); Editor.set(Editor.get().replace(/\t/g, "    ").replace(/[ \t]+$/gm, "").replace(/\n{3,}/g, "\n\n").replace(/\s*$/, "\n")); };
  $("#btn-copy").onclick = async () => { closeMore(); try { await navigator.clipboard.writeText(Editor.get()); } catch (e) {} };
  const pick = $("#example-pick");
  if (pick) pick.onchange = async () => {
    if (!pick.value) return;
    const d = await (await fetch("/api/topic-code/" + pick.value + "/")).json();
    original = d.code; Editor.set(d.code); $("#stdin").value = d.stdin || ""; trace = []; stop(); Editor.marks(0, 0); welcome();
  };
  const sp = $("#split-v");
  sp.addEventListener("pointerdown", (e) => {
    sp.setPointerCapture(e.pointerId);
    const mv = (ev) => { const r = $("#ws-main").getBoundingClientRect(); ws.style.setProperty("--split", Math.min(75, Math.max(25, ((ev.clientX - r.left) / r.width) * 100)) + "%"); };
    const up = () => { sp.removeEventListener("pointermove", mv); sp.removeEventListener("pointerup", up); };
    sp.addEventListener("pointermove", mv); sp.addEventListener("pointerup", up);
  });

  /* ---------------- init ---------------- */
  $("#stdin").value = cfg.stdin || "";
  let saveTimer;
  Editor.onchange = () => { updateInputBox(); clearTimeout(saveTimer); saveTimer = setTimeout(() => { try { localStorage.setItem(storeKey, Editor.get()); } catch (e) {} }, 400); };
  try { const saved = localStorage.getItem(storeKey); if (saved && saved.trim()) cfg.code = saved; } catch (e) {}
  welcome();
  Editor.init(updateInputBox);
})();
