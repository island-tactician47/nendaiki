/* シードから世界（自国・隣国3つ・終盤の危機）を生成する。 */
(function (g) {
  function generate(seed, meta) {
    const R = RNG.make(seed);
    const up = (meta && meta.up) || {};
    const N = DATA_NAMES;
    const used = new Set();
    function name() {
      for (;;) {
        const n = R.pick(N.pre) + R.pick(N.suf);
        if (!used.has(n)) { used.add(n); return n; }
      }
    }
    const nation = name() + '王国';
    const traits = R.shuffle(['warlike', 'merchant', 'devout', 'isolated']).slice(0, 3);
    const neighbors = traits.map((t) => ({
      name: name(), trait: t, strength: R.int(25, 45), rel: R.int(-15, 20),
    }));
    const crisisId = R.pick(Object.keys(DATA_CRISES));
    const onset = R.int(30, 36);
    const S = {
      seed: String(seed), turn: 1, year: 1, nation, neighbors,
      gold: 50 + 5 * (up.gold || 0), food: 50, army: 30,
      stability: Math.min(100, 60 + 3 * (up.stab || 0)), tech: 10 + 2 * (up.tech || 0),
      farm: 6, trade: 6,
      flags: {}, done: {}, cd: {}, noEv: 0, log: [], milestones: {},
      crisis: { id: crisisId, onset, active: false, gauge: 0, nb: null },
      up: { foresight: up.foresight || 0, prep: up.prep || 0 },
      pending: null, current: null, notice: null, outcome: null,
      phase: 'policy', result: null, rc: 0, prev: null,
    };
    return { S, R };
  }
  g.Worldgen = { generate };
})(typeof window !== 'undefined' ? window : globalThis);
