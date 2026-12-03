/* セーブ（localStorage）。使えない環境ではメモリ上で動く。 */
(function (g) {
  const KEY = 'chronicle_save_v1';
  let mem = null;
  function blank() {
    return { meta: { points: 0, totalPoints: 0, runs: 0, best: 0, up: {} }, run: null, history: [] };
  }
  function load() {
    try {
      const s = localStorage.getItem(KEY);
      if (s) {
        const d = Object.assign(blank(), JSON.parse(s));
        d.meta = Object.assign(blank().meta, d.meta);
        return d;
      }
    } catch (e) { /* ignore */ }
    return mem || blank();
  }
  function write(d) {
    mem = d;
    try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { /* ignore */ }
  }
  g.Save = {
    get: load,
    set: write,
    update(fn) { const d = load(); fn(d); write(d); return d; },
    reset() { write(blank()); },
  };
})(typeof window !== 'undefined' ? window : globalThis);
