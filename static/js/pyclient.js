/* Main-thread client for the Pyodide worker. Restarts the worker if a run exceeds its time limit. */
(function () {
  "use strict";
  const me = document.querySelector('script[src*="pyclient.js"]');
  const STATIC = new URL("../", me.src).href;
  window.PT = window.PT || {};

  class Runtime {
    constructor() {
      this.onstatus = function () {};
      this.pending = new Map();
      this.seq = 0;
      this.failed = false;
      this.start();
    }
    start() {
      this.failed = false;
      this.ready = false;
      this.status("busy", "Python: loading…");
      this.worker = new Worker(STATIC + "js/worker.js");
      this.readyPromise = new Promise((res, rej) => { this._res = res; this._rej = rej; });
      this.readyPromise.catch(() => {});
      this.worker.onmessage = (e) => this.handle(e.data);
      this.worker.onerror = () => this.initFailed("worker error");
      this.worker.postMessage({ type: "init", base: STATIC });
    }
    status(kind, text) { this.onstatus(kind, text); }
    initFailed(msg) {
      this.failed = true;
      this.status("bad", "Python: failed to load");
      this._rej(new Error("The Python runtime could not be loaded (" + msg + "). Check your internet connection and reload."));
    }
    handle(m) {
      if (m.type === "ready") { this.ready = true; this.status("ready", "Python: ready"); this._res(); }
      else if (m.type === "initerror") this.initFailed(m.error);
      else if (m.type === "result") {
        const p = this.pending.get(m.id);
        if (!p) return;
        clearTimeout(p.timer);
        this.pending.delete(m.id);
        this.status("ready", "Python: ready");
        m.error ? p.rej(new Error(m.error)) : p.res(m.data);
      }
    }
    call(type, payload, timeoutMs) {
      if (this.failed) this.start();
      return this.readyPromise.then(() => new Promise((res, rej) => {
        const id = ++this.seq;
        this.status("busy", "Python: running…");
        const timer = setTimeout(() => {
          this.pending.delete(id);
          this.worker.terminate();
          this.start();
          rej(new Error("TIMEOUT"));
        }, timeoutMs || 10000);
        this.pending.set(id, { res, rej, timer });
        this.worker.postMessage(Object.assign({ type, id }, payload));
      }));
    }
    async trace(source, stdin, userLines) {
      return JSON.parse(await this.call("trace", { source, stdin, maxSteps: 3000, userLines }, 10000));
    }
    async tests(source, func, tests, mode, compare) {
      return JSON.parse(await this.call("tests", { source, func, tests: JSON.stringify(tests), mode, compare }, 15000));
    }
    async bench(source, sizes, budget) {
      return JSON.parse(await this.call("bench", { source, sizes: JSON.stringify(sizes), budget }, 20000));
    }
  }
  PT.Runtime = Runtime;
  PT.staticBase = STATIC;
})();
