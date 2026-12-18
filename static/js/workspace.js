/* Workspace: editor + step engine + memory / structure renderers + problem runner. */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const ws = $("#ws");
  if (!ws) return;
  const cfg = JSON.parse($("#ws-config").textContent);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const csrf = () => (document.querySelector('meta[name="csrf-token"]') || {}).content || "";
  const hue = (id) => (id * 67) % 360;
  const storeKey = "pt-code:" + location.pathname;

  const rt = new PT.Runtime();
  rt.onstatus = (kind, text) => { const c = $("#rt-status"); if (c) { c.className = "chip " + kind; c.textContent = text; } };

  /* ---------------- editor (Monaco with textarea fallback) ---------------- */
  const KEYWORDS = "False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield".split(" ");
  const BUILTINS = "abs all any bin bool chr dict divmod enumerate filter float format input int isinstance iter len list map max min next open ord pow print range repr reversed round set sorted str sum tuple type zip".split(" ");
  const Editor = {
    ed: null, mon: null, ta: null, decos: [], onchange: () => {},
    get() { return this.ed ? this.ed.getValue() : this.ta.value; },
    set(v) { this.ed ? this.ed.setValue(v) : (this.ta.value = v); },
    line(n) {
      if (!this.ed) return;
      this.decos = this.ed.deltaDecorations(this.decos, n ? [{ range: new this.mon.Range(n, 1, n, 1), options: { isWholeLine: true, className: "cur-line", glyphMarginClassName: "cur-glyph" } }] : []);
      if (n) this.ed.revealLineInCenterIfOutsideViewport(n);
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
        ta.addEventListener("keydown", (e) => {
          if (e.key === "Tab") { e.preventDefault(); const s = ta.selectionStart; ta.setRangeText("    ", s, ta.selectionEnd, "end"); }
        });
        ta.addEventListener("input", () => this.onchange());
        $("#editor").appendChild(ta); this.ta = ta;
        $("#editor-note").textContent = "· plain editor";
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
          automaticLayout: true, minimap: { enabled: false }, fontFamily: "JetBrains Mono, ui-monospace, monospace", fontSize: 14,
          glyphMargin: true, scrollBeyondLastLine: false, tabSize: 4, insertSpaces: true, lineNumbers: "on", renderLineHighlight: "none",
          quickSuggestions: true, wordBasedSuggestions: "currentDocument", padding: { top: 8 },
        });
        m.languages.registerCompletionItemProvider("python", {
          provideCompletionItems: (model, pos) => {
            const w = model.getWordUntilPosition(pos);
            const range = { startLineNumber: pos.lineNumber, endLineNumber: pos.lineNumber, startColumn: w.startColumn, endColumn: w.endColumn };
            const K = m.languages.CompletionItemKind;
            return { suggestions: KEYWORDS.map((k) => ({ label: k, kind: K.Keyword, insertText: k, range }))
              .concat(BUILTINS.map((b) => ({ label: b, kind: K.Function, insertText: b, range })))
              .concat([{ label: "for", kind: K.Snippet, insertText: "for ${1:item} in ${2:items}:\n    ${3:pass}", insertTextRules: 4, range },
                       { label: "def", kind: K.Snippet, insertText: "def ${1:name}(${2:args}):\n    ${3:pass}", insertTextRules: 4, range }]) };
          },
        });
        this.ed.onDidChangeModelContent(() => this.onchange());
        document.addEventListener("pt-theme", (e) => m.editor.setTheme(e.detail === "dark" ? "vs-dark" : "vs"));
        done();
      }, () => { if (!finished) { finished = true; clearTimeout(guard); fallback(); } });
    },
  };

  /* ---------------- state ---------------- */
  let trace = [], idx = 0, timer = null, result = null;

  const setCaption = (html) => { $("#caption").innerHTML = html; };
  function showTab(group, name) {
    $$("#" + group + " button").forEach((b) => b.classList.toggle("on", b.dataset.tab === name));
  }
  const conTab = (name) => {
    showTab("con-tabs", name);
    ["out", "err", "in", "tests"].forEach((n) => { const el = $("#con-" + n); if (el) el.hidden = n !== name; });
  };
  let vizTab = "memory";
  $$("#viz-tabs button").forEach((b) => b.addEventListener("click", () => { vizTab = b.dataset.tab; showTab("viz-tabs", vizTab); if (trace.length) render(); }));
  $$("#con-tabs button").forEach((b) => b.addEventListener("click", () => conTab(b.dataset.tab)));

  /* ---------------- value / object renderers ---------------- */
  const chip = (id) => '<span class="ref" data-id="' + id + '" style="--h:' + hue(id) + '" title="object #' + id + '">→ #' + id + "</span>";
  function val(e) {
    if (e.k === "r") return chip(e.id);
    return '<span class="v-' + esc(e.t) + '">' + esc(e.v) + '</span><span class="vt">' + esc(e.t) + "</span>";
  }
  const cellVal = (e) => (e.k === "r" ? chip(e.id) : '<span class="v-' + esc(e.t) + '">' + esc(e.v.length > 14 ? e.v.slice(0, 13) + "…" : e.v) + "</span>");
  const same = (a, ha, b, hb) => !!a && !!b && a.k === b.k && (a.k === "p" ? a.v === b.v && a.t === b.t : a.id === b.id && JSON.stringify(ha[a.id]) === JSON.stringify(hb[b.id]));

  function objHTML(id, o, po, ph, s) {
    let body = "", head = "#" + id + " " + esc(o.t);
    if (o.kind === "list" || o.kind === "tuple" || o.kind === "set") {
      body = '<div class="cells">' + o.items.map((e, i) => {
        const chg = po && po.items && (i >= po.items.length || !same(e, s.heap, po.items[i], ph));
        return '<div class="cell ' + (chg ? "chg" : "") + '"><i>' + (o.kind === "set" ? "•" : i) + "</i><span>" + cellVal(e) + "</span></div>";
      }).join("") + "</div>" + (o.cut ? '<div class="muted">… ' + (o.n - o.items.length) + " more</div>" : "") + (o.n === 0 ? '<span class="muted">empty</span>' : "");
      head += '<span>len ' + o.n + "</span>";
    } else if (o.kind === "dict") {
      const prevMap = {};
      if (po && po.pairs) po.pairs.forEach((p) => { prevMap[p[0].v || "r" + p[0].id] = p[1]; });
      body = '<table class="kv">' + o.pairs.map((p) => {
        const k = p[0].v || "r" + p[0].id;
        const chg = po && !(k in prevMap && same(p[1], s.heap, prevMap[k], ph));
        return '<tr class="' + (chg ? "chg" : "") + '"><td>' + cellVal(p[0]) + "</td><td>" + cellVal(p[1]) + "</td></tr>";
      }).join("") + "</table>" + (o.n === 0 ? '<span class="muted">empty</span>' : "");
      head += "<span>len " + o.n + "</span>";
    } else if (o.kind === "obj") {
      body = '<table class="kv">' + Object.entries(o.attrs).map(([k, e]) => {
        const chg = po && po.attrs && !same(e, s.heap, po.attrs[k], ph);
        return '<tr class="' + (chg ? "chg" : "") + '"><td>.' + esc(k) + "</td><td>" + cellVal(e) + "</td></tr>";
      }).join("") + "</table>";
    } else if (o.kind === "func") body = "<i>function</i> " + esc(o.name);
    else if (o.kind === "class") body = "<i>class</i> " + esc(o.name);
    else body = esc(o.repr || "");
    return '<div class="obj" data-id="' + id + '" style="--h:' + hue(id) + '"><h6>' + head + "</h6>" + body + "</div>";
  }

  function memoryHTML(s, p) {
    let h = '<div class="sec-title">Call stack · frames and variables</div>';
    const n = s.stack.length;
    s.stack.slice().reverse().forEach((f, k) => {
      const depth = n - 1 - k;
      const pf = p && p.stack[depth] && p.stack[depth].name === f.name ? p.stack[depth] : null;
      const rows = Object.entries(f.vars).map(([name, e]) => {
        const chg = pf ? !same(e, s.heap, pf.vars[name], p.heap) : !!p;
        return '<tr class="' + (chg ? "chg" : "") + '"><td class="n">' + esc(name) + "</td><td>" + val(e) + "</td></tr>";
      }).join("");
      h += '<div class="frame ' + (k === 0 ? "top" : "") + '"><h5><span>' + esc(f.name) + "</span><span>line " + f.line + "</span></h5>" +
        (rows ? "<table>" + rows + "</table>" : '<div class="muted" style="padding:6px 10px;font-size:.8rem">no variables yet</div>') + "</div>";
    });
    const ids = Object.keys(s.heap).sort((a, b) => a - b);
    h += '<div class="sec-title">Objects · the heap</div>';
    const objs = ids.filter((id) => s.heap[id].kind !== "func" && s.heap[id].kind !== "class");
    h += objs.length ? '<div class="heap">' + objs.map((id) => objHTML(id, s.heap[id], p && p.heap[id], p && p.heap, s)).join("") + "</div>" : '<div class="muted">No lists, dictionaries or objects yet. Small values live directly in their variable.</div>';
    const fns = ids.filter((id) => s.heap[id].kind === "func" || s.heap[id].kind === "class");
    if (fns.length) h += '<div class="sec-title">Functions and classes</div><div class="heap">' + fns.map((id) => objHTML(id, s.heap[id], null, null, s)).join("") + "</div>";
    return h;
  }

  /* ---------------- structure renderers ---------------- */
  const isNum = (e) => e.k === "p" && (e.t === "int" || e.t === "float");
  const target = (e, heap) => (e && e.k === "r" ? heap[e.id] : null);
  const NAMES = ["val", "data", "value", "key", "name"];
  const nodeLabel = (o) => { for (const k of NAMES) if (o.attrs[k] && o.attrs[k].k === "p") return o.attrs[k].v; const k = Object.keys(o.attrs).find((a) => !["next", "prev", "left", "right"].includes(a) && o.attrs[a].k === "p"); return k ? o.attrs[k].v : "·"; };

  function blocks(o, po, ph, heap) {
    return '<div class="cells">' + o.items.map((e, i) => {
      const chg = po && po.items && (i >= po.items.length || !same(e, heap, po.items[i], ph));
      return '<div class="cell ' + (chg ? "chg" : "") + '"><i>' + i + "</i><span>" + cellVal(e) + "</span></div>";
    }).join("") + "</div>";
  }
  function bars(o, po) {
    const vals = o.items.map((e) => parseFloat(e.v)), max = Math.max(...vals.map(Math.abs), 1);
    return '<div class="bars">' + vals.map((v, i) => {
      const chg = po && po.items && (i >= po.items.length || po.items[i].v !== o.items[i].v);
      return '<div class="' + (chg ? "chg" : "") + '" style="height:' + Math.max(4, Math.round((Math.abs(v) / max) * 100)) + '%"><span>' + esc(o.items[i].v) + "</span></div>";
    }).join("") + "</div>";
  }
  function grid(o, heap, po, ph) {
    const rows = o.items.map((e) => heap[e.id]);
    const cols = Math.max(...rows.map((r) => r.items.length));
    let h = '<table class="grid2d"><tr><th></th>' + Array.from({ length: cols }, (_, c) => "<th>" + c + "</th>").join("") + "</tr>";
    rows.forEach((r, i) => {
      const pr = po && ph && po.items[i] && po.items[i].k === "r" ? ph[po.items[i].id] : null;
      h += "<tr><th>" + i + "</th>" + r.items.map((e, c) => {
        const chg = pr && pr.items && (c >= pr.items.length || pr.items[c].v !== e.v);
        return '<td class="' + (chg ? "chg" : "") + '">' + esc(e.v || "") + "</td>";
      }).join("") + "</tr>";
    });
    return h + "</table>";
  }
  function chain(id, heap, po, ph) {
    const out = [], seen = new Set();
    let cur = id, back = false;
    while (cur != null && out.length < 14) {
      if (seen.has(cur)) { back = cur; break; }
      seen.add(cur);
      const o = heap[cur];
      const pv = ph && ph[cur] ? nodeLabel(ph[cur]) : null;
      out.push('<span class="node ' + (pv !== null && pv !== nodeLabel(o) ? "chg" : "") + '">' + esc(nodeLabel(o)) + "</span>");
      const nx = o.attrs.next;
      cur = nx && nx.k === "r" ? nx.id : null;
      if (cur == null) break;
    }
    return '<div class="chain">' + out.join('<span class="arrow">→</span>') + (back ? '<span class="arrow">↺ back to #' + back + "</span>" : '<span class="arrow">→ None</span>') + "</div>";
  }
  function tree(id, heap) {
    const nodes = [], edges = []; let counter = 0;
    (function walk(i, depth, parent) {
      if (nodes.length >= 31 || i == null) return;
      const o = heap[i]; if (!o || o.kind !== "obj") return;
      const l = o.attrs.left && o.attrs.left.k === "r" ? o.attrs.left.id : null;
      const r = o.attrs.right && o.attrs.right.k === "r" ? o.attrs.right.id : null;
      walk(l, depth + 1, i);
      const n = { id: i, x: counter++, y: depth, label: nodeLabel(o) };
      nodes.push(n);
      if (parent != null) edges.push([parent, i]);
      walk(r, depth + 1, i);
    })(id, 0, null);
    const by = {}; nodes.forEach((n) => (by[n.id] = n));
    const W = Math.max(nodes.length, 1) * 46 + 20, H = (Math.max(...nodes.map((n) => n.y)) + 1) * 54 + 10;
    const X = (n) => 28 + n.x * 46, Y = (n) => 24 + n.y * 54;
    return '<svg viewBox="0 0 ' + W + " " + H + '" width="' + W + '" role="img" aria-label="Binary tree">' +
      edges.map((e) => '<line x1="' + X(by[e[0]]) + '" y1="' + Y(by[e[0]]) + '" x2="' + X(by[e[1]]) + '" y2="' + Y(by[e[1]]) + '" stroke="currentColor" opacity=".45"/>').join("") +
      nodes.map((n) => '<g><circle cx="' + X(n) + '" cy="' + Y(n) + '" r="17" fill="var(--bg)" stroke="currentColor" stroke-width="1.5"/><text x="' + X(n) + '" y="' + (Y(n) + 4) + '" text-anchor="middle" font-size="12" fill="currentColor" font-family="monospace">' + esc(n.label.length > 4 ? n.label.slice(0, 3) + "…" : n.label) + "</text></g>").join("") + "</svg>";
  }
  function graph(o, heap, hot) {
    const keys = o.pairs.map((p) => p[0].v), N = keys.length, R = Math.min(120, 30 + N * 18), cx = R + 40, cy = R + 30;
    const pos = {}; keys.forEach((k, i) => { const a = (2 * Math.PI * i) / N - Math.PI / 2; pos[k] = [cx + R * Math.cos(a), cy + R * Math.sin(a)]; });
    let edges = "";
    o.pairs.forEach((p) => {
      const t = heap[p[1].id];
      t.items.forEach((e) => {
        if (!pos[e.v]) return;
        const [x1, y1] = pos[p[0].v], [x2, y2] = pos[e.v];
        const dx = x2 - x1, dy = y2 - y1, d = Math.hypot(dx, dy) || 1;
        edges += '<line x1="' + (x1 + (dx / d) * 16) + '" y1="' + (y1 + (dy / d) * 16) + '" x2="' + (x2 - (dx / d) * 18) + '" y2="' + (y2 - (dy / d) * 18) + '" stroke="currentColor" opacity=".5" marker-end="url(#ah)"/>';
      });
    });
    const W = 2 * cx, H = 2 * cy;
    return '<svg viewBox="0 0 ' + W + " " + H + '" width="' + Math.min(W, 420) + '" role="img" aria-label="Graph"><defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="currentColor" opacity=".6"/></marker></defs>' + edges +
      keys.map((k) => '<g><circle cx="' + pos[k][0] + '" cy="' + pos[k][1] + '" r="15" fill="' + (hot.has(k) ? "var(--chg)" : "var(--bg)") + '" stroke="currentColor" stroke-width="1.5"/><text x="' + pos[k][0] + '" y="' + (pos[k][1] + 4) + '" text-anchor="middle" font-size="12" fill="currentColor" font-family="monospace">' + esc(k.replace(/^'|'$/g, "")) + "</text></g>").join("") + "</svg>";
  }

  let barsOn = true;
  function structsHTML(s, p) {
    const heap = s.heap, ph = p && p.heap, seen = new Set(), out = [];
    const hot = new Set();
    const top = s.stack[s.stack.length - 1];
    ["node", "cur", "current", "u", "v", "n"].forEach((nm) => { if (top.vars[nm] && top.vars[nm].k === "p") hot.add(top.vars[nm].v); });
    for (let k = s.stack.length - 1; k >= 0; k--) {
      for (const [name, e] of Object.entries(s.stack[k].vars)) {
        if (e.k !== "r" || seen.has(e.id)) continue;
        const o = heap[e.id], po = ph && ph[e.id];
        if (!o) continue;
        let body = null, label = o.t;
        if ((o.kind === "list" || o.kind === "tuple" || o.kind === "set") && o.items.length) {
          const inner = o.items.map((x) => target(x, heap));
          if (o.kind === "list" && inner.every((x) => x && x.kind === "list" && x.items.length && x.items.every((c) => c.k === "p"))) body = grid(o, heap, po, ph);
          else if (/stack/i.test(name) && o.kind === "list") body = '<div class="vstack">' + o.items.map((x) => '<div class="cell"><span>' + cellVal(x) + "</span></div>").join("") + '</div><small class="muted">top ↑</small>';
          else if (/queue|deque/i.test(name) || o.t === "deque") body = '<div class="fifo"><small>front</small>' + blocks(o, po, ph, heap) + "<small>back</small></div>";
          else {
            body = blocks(o, po, ph, heap);
            if (barsOn && o.kind === "list" && o.items.length >= 3 && o.items.every(isNum)) body += '<div style="margin-top:10px">' + bars(o, po) + "</div>";
          }
        } else if (o.kind === "dict" && o.pairs.length) {
          const isGraph = o.pairs.every((pr) => pr[0].k === "p" && pr[1].k === "r" && heap[pr[1].id] && (heap[pr[1].id].kind === "list" || heap[pr[1].id].kind === "set") && heap[pr[1].id].items.every((x) => x.k === "p"));
          if (isGraph && o.pairs.length <= 14 && o.pairs.some((pr) => heap[pr[1].id].items.length)) { body = graph(o, heap, hot); label = "graph (adjacency dict)"; }
          else { body = '<div class="cells">' + o.pairs.map((pr) => '<div class="cell"><i>' + esc(pr[0].v.slice(0, 10)) + "</i><span>" + cellVal(pr[1]) + "</span></div>").join("") + "</div>"; label = "dict · key → value"; }
        } else if (o.kind === "obj" && o.attrs.next) { body = chain(e.id, heap, po, ph); label = "linked list"; }
        else if (o.kind === "obj" && (o.attrs.left || o.attrs.right)) { body = tree(e.id, heap); label = "binary tree"; }
        if (!body) continue;
        seen.add(e.id);
        out.push('<div class="struct"><h6>' + esc(name) + " · " + esc(label) + " · #" + e.id + "</h6>" + body + "</div>");
      }
    }
    return out.length ? out.join("") : '<div class="empty">No lists, dictionaries, linked lists or trees to draw yet.<br>They appear here as your code creates them.</div>';
  }

  /* ---------------- stepping ---------------- */
  function render() {
    if (!trace.length) return;
    const s = trace[idx], p = idx > 0 ? trace[idx - 1] : null;
    Editor.line(s.line);
    const evt = { call: "calling a function", return: "returning", exception: "exception raised", line: "about to run" }[s.ev];
    let extra = "";
    if (s.ev === "return" && s.ret) extra = " · value " + (s.ret.k === "p" ? esc(s.ret.v) : "#" + s.ret.id);
    if (s.ev === "exception") extra = " · " + esc(s.exc);
    setCaption("<b>Step " + (idx + 1) + " / " + trace.length + "</b> · line " + s.line + " · " + evt + extra);
    $("#step-range").max = trace.length - 1; $("#step-range").value = idx;
    $("#step-count").textContent = "Step " + (idx + 1) + " / " + trace.length;
    const body = $("#viz-body");
    const top = body.scrollTop;
    body.innerHTML = vizTab === "memory" ? memoryHTML(s, p) : structsHTML(s, p);
    body.scrollTop = top;
    $("#viz-note").innerHTML = vizTab === "structs" ? '<label style="margin:0;font-weight:400;text-transform:none"><input type="checkbox" id="bars-toggle" ' + (barsOn ? "checked" : "") + "> bars</label>" : "";
    const bt = $("#bars-toggle"); if (bt) bt.onchange = () => { barsOn = bt.checked; render(); };
    const o = $("#con-out");
    const last = idx === trace.length - 1;
    o.textContent = last && result ? result.stdout : s.out;
  }
  function go(i) { idx = Math.max(0, Math.min(trace.length - 1, i)); render(); }
  function stop() { clearTimeout(timer); timer = null; $("#btn-play").textContent = "▶"; }
  function tick() {
    if (idx >= trace.length - 1) return stop();
    go(idx + 1);
    timer = setTimeout(tick, +$("#speed").value || 1000);
  }
  function play() {
    if (!trace.length) return visualize();
    if (timer) return stop();
    if (+$("#speed").value === 0) return go(idx + 1);
    if (idx >= trace.length - 1) go(0);
    $("#btn-play").textContent = "❚❚";
    timer = setTimeout(tick, +$("#speed").value || 1000);
  }
  $("#btn-play").onclick = play;
  $("#btn-next").onclick = () => { stop(); go(idx + 1); };
  $("#btn-prev").onclick = () => { stop(); go(idx - 1); };
  $("#btn-first").onclick = () => { stop(); go(0); };
  $("#step-range").oninput = (e) => { stop(); go(+e.target.value); };
  $("#viz-body").addEventListener("mouseover", (e) => {
    const r = e.target.closest(".ref"); $$(".obj.hl").forEach((o) => o.classList.remove("hl"));
    if (r) { const o = $('.obj[data-id="' + r.dataset.id + '"]'); if (o) o.classList.add("hl"); }
  });
  document.addEventListener("keydown", (e) => {
    if (e.target.closest("input, textarea, select, .monaco-editor, [contenteditable]") || e.ctrlKey || e.metaKey) return;
    if (e.key === "ArrowRight") { stop(); go(idx + 1); e.preventDefault(); }
    else if (e.key === "ArrowLeft") { stop(); go(idx - 1); e.preventDefault(); }
    else if (e.key === " " && trace.length) { play(); e.preventDefault(); }
  });

  /* ---------------- running ---------------- */
  function clearOutputs() {
    Editor.error(0); $("#con-err").innerHTML = ""; $("#con-out").textContent = "";
  }
  function showError(err) {
    if (!err) return;
    Editor.error(err.line, err.type + ": " + err.msg);
    let h = '<div class="out-err"><b>' + esc(err.type) + "</b>: " + esc(err.msg) + (err.line ? "  (line " + err.line + ")" : "") + "</div>";
    if (err.tb && err.tb.length > 1) h += '<div class="muted">Call chain: ' + err.tb.map((f) => esc(f.fn) + ":" + f.line).join(" → ") + "</div>";
    if (err.help) h += '<div class="out-help">' + esc(err.help) + "</div>";
    $("#con-err").innerHTML = h;
    conTab("err");
  }
  const disableRun = (on) => ["btn-visualize", "btn-run-tests", "btn-submit"].forEach((id) => { const b = document.getElementById(id); if (b) b.disabled = on; });

  async function visualize() {
    stop(); clearOutputs(); conTab("out");
    let src = Editor.get(), userLines = null, note = "";
    if (cfg.mode === "problem") {
      const t = cfg.tests[0];
      userLines = src.split("\n").length;
      const json = JSON.stringify(JSON.stringify(t.args));
      src += "\nimport json as _pt_json\n_pt_args = _pt_json.loads(" + json + ")\n";
      if (cfg.problemMode === "linked_list") src += "_pt_args = [_pt_build_list(_pt_args[0])]\n";
      if (cfg.problemMode === "tree") src += "_pt_args = [_pt_build_tree(_pt_args[0])]\n";
      src += "_pt_result = " + cfg.func + "(*_pt_args)\n";
      if (cfg.problemMode === "plain") src += "print(_pt_result)\n";
      note = "Visualizing example 1: " + cfg.func + "(" + t.args.map((a) => JSON.stringify(a)).join(", ") + ")";
    }
    setCaption(note || "Tracing…"); disableRun(true);
    try {
      const r = await rt.trace(src, $("#stdin").value, userLines);
      result = r; trace = r.steps; idx = 0;
      if (!trace.length) {
        setCaption(r.error ? "The program stopped before running any line." : "Nothing to trace.");
        $("#viz-body").innerHTML = '<div class="empty">No execution steps.</div>';
        $("#step-range").max = 0; $("#step-count").textContent = "Step 0 / 0";
        $("#con-out").textContent = r.stdout || "";
      } else render();
      if (r.truncated) { $("#con-out").textContent += "\n[trace stopped: " + r.truncated + "]"; setCaption($("#caption").innerHTML + " · <b>trace stopped at " + esc(r.truncated) + "</b>"); }
      showError(r.error);
      if (note && trace.length) setCaption(note + " — " + $("#caption").textContent);
    } catch (e) {
      setCaption("Could not run."); $("#con-err").textContent = e.message === "TIMEOUT" ? "Execution stopped after 10 seconds (possible infinite loop). The Python runtime is restarting." : e.message; conTab("err");
    } finally { disableRun(false); }
  }
  $("#btn-visualize").onclick = visualize;

  async function runTests(submit) {
    stop(); conTab("tests"); const box = $("#con-tests");
    box.innerHTML = '<div class="muted">Running tests…</div>'; disableRun(true);
    try {
      const r = await rt.tests(Editor.get(), cfg.func, cfg.tests, cfg.problemMode, cfg.compare);
      if (r.fatal) { box.innerHTML = '<div class="out-err">' + esc(r.fatal) + "</div>"; if (submit) report(0, cfg.tests.length, true); return; }
      const passed = r.results.filter((x) => x.ok).length, total = r.results.length;
      let h = '<div class="sum ' + (passed === total ? "ok" : "") + '">' + (passed === total ? "✓ All tests passed" : passed + " / " + total + " tests passed") + "</div>" +
        '<div class="muted" style="margin-bottom:8px">Execution time: ' + r.ms + " ms · Memory (peak): " + (r.kb ? r.kb + " KB" : "n/a") + "</div>";
      h += r.results.map((x, i) => {
        const visible = i < cfg.examples;
        let line = '<div class="t ' + (x.ok ? "ok" : "bad") + '"><b>' + (visible ? "Example " : "Test ") + (i + 1) + "</b> " + (x.ok ? "passed" : "failed");
        if (!x.ok || visible) line += '<div class="muted">input: ' + esc(x.args) + "<br>expected: " + esc(x.expected) + "<br>" + (x.err ? '<span class="out-err">' + esc(x.err) + "</span>" : "got: " + esc(x.got)) + "</div>";
        return line + "</div>";
      }).join("");
      if (r.stdout) h += '<div class="muted" style="margin-top:8px">Your print output:<pre style="margin-top:4px">' + esc(r.stdout) + "</pre></div>";
      box.innerHTML = h;
      if (submit) report(passed, total, false, r);
    } catch (e) {
      box.innerHTML = '<div class="out-err">' + esc(e.message === "TIMEOUT" ? "Tests stopped after 15 seconds (possible infinite loop). The Python runtime is restarting." : e.message) + "</div>";
    } finally { disableRun(false); }
  }
  async function report(passed, total, error, r) {
    const res = await fetch("/api/submit/", { method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
      body: JSON.stringify({ problem: cfg.slug, source: Editor.get(), passed, total, error: !!error, runtime_ms: r && r.ms, memory_kb: r && r.kb }) });
    const note = document.createElement("div"); note.className = "muted"; note.style.marginTop = "8px";
    note.textContent = res.status === 401 ? "Log in to save submissions to your account." : res.ok ? "Submission saved." : "Could not save the submission.";
    $("#con-tests").prepend(note);
  }
  if ($("#btn-run-tests")) { $("#btn-run-tests").onclick = () => runTests(false); $("#btn-submit").onclick = () => runTests(true); }

  /* ---------------- toolbar ---------------- */
  $("#btn-reset").onclick = () => { stop(); Editor.set(cfg.starter || cfg.code); try { localStorage.removeItem(storeKey); } catch (e) {} trace = []; Editor.line(0); Editor.error(0); setCaption("Code reset."); $("#viz-body").innerHTML = '<div class="empty">Nothing traced yet.</div>'; };
  $("#btn-format").onclick = () => Editor.set(Editor.get().replace(/\t/g, "    ").replace(/[ \t]+$/gm, "").replace(/\n{3,}/g, "\n\n").replace(/\s*$/, "\n"));
  $("#btn-copy").onclick = async () => { try { await navigator.clipboard.writeText(Editor.get()); const b = $("#btn-copy"); b.textContent = "Copied"; setTimeout(() => (b.textContent = "Copy"), 1200); } catch (e) {} };
  const pick = $("#example-pick");
  if (pick) pick.onchange = async () => {
    if (!pick.value) return;
    const d = await (await fetch("/api/topic-code/" + pick.value + "/")).json();
    Editor.set(d.code); $("#stdin").value = d.stdin || ""; trace = []; stop(); Editor.line(0);
    setCaption("Loaded “" + esc(d.title) + "”. Press Run & visualize.");
  };

  /* splitters */
  function drag(el, onmove) {
    el.addEventListener("pointerdown", (e) => {
      el.setPointerCapture(e.pointerId);
      const mv = (ev) => onmove(ev);
      const up = () => { el.removeEventListener("pointermove", mv); el.removeEventListener("pointerup", up); };
      el.addEventListener("pointermove", mv); el.addEventListener("pointerup", up);
    });
  }
  drag($("#split-v"), (e) => { const r = $("#ws-main").getBoundingClientRect(); ws.style.setProperty("--split", Math.min(80, Math.max(20, ((e.clientX - r.left) / r.width) * 100)) + "%"); });
  drag($("#split-h"), (e) => { const r = ws.getBoundingClientRect(); $(".ws-console").style.height = Math.min(r.height - 220, Math.max(90, r.bottom - e.clientY)) + "px"; });

  /* init */
  $("#stdin").value = cfg.stdin || "";
  let saveTimer;
  Editor.onchange = () => { clearTimeout(saveTimer); saveTimer = setTimeout(() => { try { localStorage.setItem(storeKey, Editor.get()); } catch (e) {} }, 400); };
  try {
    const saved = localStorage.getItem(storeKey);
    if (saved && saved.trim()) cfg.code = saved;
  } catch (e) {}
  Editor.init(() => {});
})();
