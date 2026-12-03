/* シード付き乱数。同じシード＋同じ呼び出し回数なら同じ結果になる。 */
(function (g) {
  function xmur3(str) {
    let h = 1779033703 ^ str.length;
    for (let i = 0; i < str.length; i++) {
      h = Math.imul(h ^ str.charCodeAt(i), 3432918353);
      h = (h << 13) | (h >>> 19);
    }
    h = Math.imul(h ^ (h >>> 16), 2246822507);
    h = Math.imul(h ^ (h >>> 13), 3266489909);
    return (h ^= h >>> 16) >>> 0;
  }
  function mulberry32(a) {
    return function () {
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  // calls: 途中再開用。保存しておいた呼び出し回数ぶん進めて状態を復元する。
  function make(seed, calls) {
    const f = mulberry32(xmur3(String(seed)));
    let n = 0;
    const next = () => { n++; return f(); };
    for (let i = 0; i < (calls || 0); i++) next();
    return {
      next,
      calls: () => n,
      int: (a, b) => a + Math.floor(next() * (b - a + 1)),
      pick: (arr) => arr[Math.floor(next() * arr.length)],
      chance: (p) => next() < p,
      shuffle: (arr) => {
        const a = arr.slice();
        for (let i = a.length - 1; i > 0; i--) {
          const j = Math.floor(next() * (i + 1));
          [a[i], a[j]] = [a[j], a[i]];
        }
        return a;
      },
      weighted: (items, wf) => {
        let t = 0;
        for (const x of items) t += wf(x);
        let r = next() * t;
        for (const x of items) { r -= wf(x); if (r <= 0) return x; }
        return items[items.length - 1];
      },
    };
  }
  function randomSeed() {
    const c = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    let s = '';
    for (let i = 0; i < 6; i++) s += c[Math.floor(Math.random() * c.length)];
    return s;
  }
  g.RNG = { make, randomSeed };
})(typeof window !== 'undefined' ? window : globalThis);
