/* 1期ごとの進行。流れ：方針を選ぶ → 収支 → 危機の進行 → 事件（あれば）→ 結果 → 期末。 */
(function (g) {
  const MAX = 50;
  const STATS = ['gold', 'food', 'army', 'stability', 'tech', 'farm', 'trade'];
  const EV = {};
  DATA_EVENTS.forEach((e) => { EV[e.id] = e; });
  let R = null;

  const snap = (S) => { const o = {}; STATS.forEach((k) => { o[k] = S[k]; }); return o; };

  /* 国の絵の段階。段階は3つの軸（0〜3）で別々に決まる：
   *   街（交易 trade）／田畑（農業 farm）／城壁・城門（軍事 army）
   * 城の大きさは、3つの軸の平均（総合）で決まる。能力値から毎回計算するので、保存データには何も足さない
   * （兵力が減れば城壁は小さく戻る）。境目は、自動プレイで各段階に届くことを確認して決めた。 */
  const AX_NAMES = { t: '街', f: '田畑', w: '城壁', c: '城' };
  const AX_MIN = { t: [0, 9, 14, 20], f: [0, 9, 13, 18], w: [0, 40, 55, 75] };
  const AX_STAT = { t: 'trade', f: 'farm', w: 'army' };
  function lvOf(v, th) { let l = 0; for (let i = 0; i < th.length; i++) if (v >= th[i]) l = i; return l; }
  function axes(S) {
    const t = lvOf(S.trade, AX_MIN.t), f = lvOf(S.farm, AX_MIN.f), w = lvOf(S.army, AX_MIN.w);
    return { t, f, w, c: Math.round((t + f + w) / 3) };
  }
  // 国の絵のファイル名（街・田畑・城壁の組み合わせ。城は3つから決まる）
  const nationImg = (S) => { const a = axes(S); return 'nation_t' + a.t + 'f' + a.f + 'w' + a.w + '.webp'; };
  function strongest(S) {
    let b = 0;
    S.neighbors.forEach((n, i) => { if (n.strength > S.neighbors[b].strength) b = i; });
    return b;
  }
  function fmt(S, t, nb) {
    if (!t) return '';
    const idx = nb != null ? nb : null;
    const n = idx != null && S.neighbors[idx] ? S.neighbors[idx].name : '';
    return t.replace(/\{year\}/g, S.year).replace(/\{nation\}/g, S.nation).replace(/\{n\}/g, n);
  }
  function fmtCrisis(S, t) {
    const nb = S.crisis.nb != null ? S.crisis.nb : strongest(S);
    return fmt(S, t, nb);
  }
  const log = (S, t) => { if (t) S.log.push({ y: S.year, t }); };
  const canPay = (S, cost) => { for (const k in (cost || {})) if (S[k] < cost[k]) return false; return true; };
  const pay = (S, cost) => { for (const k in (cost || {})) S[k] -= cost[k]; };
  function addFx(S, fx) { if (fx) for (const k in fx) S[k] += fx[k]; }
  function normalize(S) {
    S.stability = Math.min(100, S.stability);
    ['army', 'tech', 'farm', 'trade'].forEach((k) => { S[k] = Math.max(0, S[k]); });
  }

  /* ---- 事件の抽選（予兆は1期前に決まる） ---- */
  function cands(S, ev) {
    const w = ev.when || {};
    if (w.turnMin && S.turn < w.turnMin) return null;
    if (w.turnMax && S.turn > w.turnMax) return null;
    if (ev.once && S.done[ev.id]) return null;
    if (S.cd[ev.id] && S.turn < S.cd[ev.id]) return null;
    for (const k in (w.min || {})) if (S[k] < w.min[k]) return null;
    for (const k in (w.max || {})) if (S[k] > w.max[k]) return null;
    for (const f of (w.flags || [])) if (!S.flags[f]) return null;
    for (const f of (w.notFlags || [])) if (S.flags[f]) return null;
    if (w.nb) {
      const list = [];
      S.neighbors.forEach((n, i) => {
        if (w.nb.trait && n.trait !== w.nb.trait) return;
        if (w.nb.relMin != null && n.rel < w.nb.relMin) return;
        if (w.nb.relMax != null && n.rel > w.nb.relMax) return;
        list.push(i);
      });
      return list.length ? list : null;
    }
    return [];
  }
  // 試練などの「前提を踏んだら起きやすい」事件：ev.boost = { flags: [...], mult } のどれかのフラグがあれば、重みが mult 倍になる。
  function boostMul(S, ev) {
    const b = ev.boost;
    return b && b.flags.some((f) => S.flags[f]) ? (b.mult || 6) : 1;
  }
  function drawPending(S) {
    const chance = S.noEv >= 2 ? 1 : 0.55;
    if (!R.chance(chance)) { S.pending = null; S.noEv++; return; }
    const pool = [];
    DATA_EVENTS.forEach((ev) => { const c = cands(S, ev); if (c) pool.push({ ev, c }); });
    if (!pool.length) { S.pending = null; S.noEv++; return; }
    const pick = R.weighted(pool, (x) => (x.ev.weight || 1) * boostMul(S, x.ev));
    const nb = pick.c.length ? R.pick(pick.c) : null;
    S.pending = { id: pick.ev.id, nb };
    S.noEv = 0;
  }

  /* ---- 表示用の情報 ---- */
  function omen(S) {
    const out = { event: null, crisis: null };
    if (S.pending) {
      const ev = EV[S.pending.id];
      out.event = {
        text: fmt(S, ev.omen, S.pending.nb),
        tag: S.up.foresight >= 1 ? ev.cat : null,
        title: S.up.foresight >= 2 ? ev.title : null,
      };
    }
    const c = S.crisis;
    if (!c.active && S.turn >= c.onset - 6 && S.turn < c.onset) {
      const C = DATA_CRISES[c.id];
      const i = Math.min(C.omen.length - 1, Math.floor((S.turn - (c.onset - 6)) / (6 / C.omen.length)));
      out.crisis = fmtCrisis(S, C.omen[i]);
    }
    return out;
  }
  // 方針の金額は国が大きくなるほど上がる（1期:×1.0 → 50期:約×1.8）
  function polCost(S, cost) {
    const o = {};
    for (const k in (cost || {})) o[k] = Math.ceil(cost[k] * (1 + (S.turn - 1) / 60));
    return o;
  }
  function policies(S) {
    const list = DATA_POLICIES.map((p) => { const c = polCost(S, p.cost); return { id: p.id, label: p.label, desc: p.desc, cost: c, ok: canPay(S, c) }; });
    if (S.crisis.active) {
      const C = DATA_CRISES[S.crisis.id];
      list.unshift({
        id: 'counter', label: C.counter.label, desc: C.counter.desc + '（危機ゲージ −' + C.counter.reduce + '）',
        cost: C.counter.cost, ok: canPay(S, C.counter.cost), crisis: true,
      });
    }
    return list;
  }
  function checkTarget(S, ch, nb) {
    const c = ch.check;
    const base = c.vs === 'n' && nb != null ? Math.round(S.neighbors[nb].strength) : (c.dc || 0);
    return base + (c.mod || 0);
  }
  function checkInfo(S, ch, nb) {
    if (!ch.check) return null;
    const have = S[ch.check.stat];
    const need = checkTarget(S, ch, nb);
    const d = have - need;
    let label = '互角';
    if (d >= 10) label = '確実に勝てる';
    else if (d >= 3) label = '有利';
    else if (d >= -3) label = '互角';
    else if (d >= -10) label = '不利';
    else label = '勝ち目はない';
    return { have, need, label, stat: ch.check.stat };
  }
  function currentEvent(S) {
    if (!S.current) return null;
    const ev = EV[S.current.id];
    const nb = S.current.nb;
    return {
      id: ev.id, title: ev.title, cat: ev.cat, text: fmt(S, ev.text, nb),
      choices: ev.choices.map((ch, i) => ({
        i, label: ch.label, cost: ch.cost || {}, ok: canPay(S, ch.cost), check: checkInfo(S, ch, nb),
        fx: ch.fx || null, win: ch.win ? ch.win.fx || null : null, lose: ch.lose ? ch.lose.fx || null : null,
        rel: ch.rel || (ch.win && ch.win.rel) || 0,
      })),
    };
  }

  /* ---- 進行 ---- */
  function income(S) {
    S.gold += S.trade + Math.floor(S.tech / 15) - Math.floor(S.army / 15) - Math.floor(S.turn / 10);
    S.food += S.farm + Math.floor(S.tech / 25) - (5 + Math.floor(S.turn / 8));
    S.neighbors.forEach((n) => { n.strength += DATA_NAMES.growth[n.trait] || 0.5; });
    if (S.food < 15) S.stability -= 1;
  }
  // 毎期の収支の見込み（income() と同じ式。方針の効果は含まない）。画面のインジケーター用。
  function incomeOf(S) {
    return {
      gold: S.trade + Math.floor(S.tech / 15) - Math.floor(S.army / 15) - Math.floor(S.turn / 10),
      food: S.farm + Math.floor(S.tech / 25) - (5 + Math.floor(S.turn / 8)),
    };
  }
  function crisisStep(S) {
    const c = S.crisis;
    if (!c.active) return;
    const C = DATA_CRISES[c.id];
    let gr = C.growth * (1 - 0.05 * S.up.prep);
    gr -= Math.floor(S[C.resist.stat] / C.resist.per);
    for (const f in C.flagResist) if (S.flags[f]) gr -= C.flagResist[f];
    gr = Math.max(1, gr);
    c.gauge = Math.min(100, c.gauge + gr);
    for (const k in C.drain) S[k] -= Math.floor(c.gauge / C.drain[k]);
  }
  function doPolicy(S, id) {
    if (S.phase !== 'policy') return false;
    if (id === 'counter' && S.crisis.active) {
      const C = DATA_CRISES[S.crisis.id];
      if (!canPay(S, C.counter.cost)) return false;
      pay(S, C.counter.cost);
      S.crisis.gauge = Math.max(0, S.crisis.gauge - C.counter.reduce);
    } else {
      const p = DATA_POLICIES.find((x) => x.id === id);
      if (!p) return false;
      const c = polCost(S, p.cost);
      if (!canPay(S, c)) return false;
      pay(S, c);
      addFx(S, p.fx);
    }
    income(S);
    crisisStep(S);
    normalize(S);
    if (S.pending) {
      S.current = S.pending; S.pending = null; S.phase = 'event';
    } else {
      endTurn(S);
    }
    S.rc = R.calls();
    return true;
  }
  function doChoice(S, idx) {
    if (S.phase !== 'event' || !S.current) return false;
    const ev = EV[S.current.id];
    const nb = S.current.nb;
    const ch = ev.choices[idx];
    if (!ch || !canPay(S, ch.cost)) return false;
    const before = snap(S);
    pay(S, ch.cost);
    let res = ch;
    let success = null;
    if (ch.check) {
      const need = checkTarget(S, ch, nb);
      const roll = S[ch.check.stat] + R.int(-10, 10);
      success = roll >= need;
      res = success ? ch.win : ch.lose;
    }
    addFx(S, res.fx);
    if (res.rel && nb != null) S.neighbors[nb].rel = Math.max(-100, Math.min(100, S.neighbors[nb].rel + res.rel));
    if (res.nbStr && nb != null) S.neighbors[nb].strength = Math.max(5, S.neighbors[nb].strength + res.nbStr);
    (res.flags || []).forEach((f) => { S.flags[f] = 1; });
    (res.clear || []).forEach((f) => { delete S.flags[f]; });
    normalize(S);
    const text = fmt(S, res.chron, nb);
    log(S, text);
    S.done[ev.id] = 1;
    if (ev.cd) S.cd[ev.id] = S.turn + ev.cd;
    const after = snap(S);
    const deltas = {};
    STATS.forEach((k) => { if (after[k] !== before[k]) deltas[k] = after[k] - before[k]; });
    S.outcome = { title: ev.title, choice: ch.label, success, text, deltas };
    S.current = null;
    S.phase = 'result';
    S.rc = R.calls();
    return true;
  }
  function ack(S) {
    if (S.phase === 'result') { S.outcome = null; endTurn(S); }
    else if (S.phase === 'notice') { S.notice = null; S.phase = 'policy'; }
    S.rc = R.calls();
  }
  function endTurn(S) {
    if (S.gold < 0) { S.stability -= 5; S.gold = 0; }
    if (S.food < 0) { S.stability -= 10; S.food = 0; }
    normalize(S);
    DATA_MILESTONES.forEach((m) => {
      if (!S.milestones[m.id] && S[m.stat] >= m.min) { S.milestones[m.id] = 1; log(S, fmt(S, m.text)); }
    });
    if (S.stability <= 0) return finish(S, 'revolt');
    if (S.crisis.active && S.crisis.gauge >= 100) return finish(S, 'crisis');
    if (S.turn >= MAX) return finish(S, 'survive');
    S.turn++;
    S.year += 2;
    S.prev = snap(S);
    const c = S.crisis;
    if (!c.active && S.turn >= c.onset) {
      c.active = true; c.gauge = 10;
      if (c.id === 'hegemon') {
        c.nb = strongest(S);
        S.neighbors[c.nb].strength += 15;
        S.neighbors[c.nb].trait = 'empire';
      }
      const C = DATA_CRISES[c.id];
      S.notice = { title: C.name, text: fmtCrisis(S, C.onset) };
      log(S, fmtCrisis(S, C.chronOnset));
    }
    drawPending(S);
    S.phase = S.notice ? 'notice' : 'policy';
  }
  function finish(S, type) {
    const C = DATA_CRISES[S.crisis.id];
    const gauge = S.crisis.active ? S.crisis.gauge : 0;
    let score = S.turn * 2;
    let line;
    if (type === 'survive') {
      score += 30 + (gauge < 40 ? 30 : gauge < 70 ? 15 : 5);
      line = gauge < 40 ? C.chronWin : C.chronSurvive;
      line = fmtCrisis(S, line);
    } else if (type === 'crisis') {
      line = fmtCrisis(S, C.chronFall);
    } else {
      line = fmt(S, '{year}年、民の怒りは頂点に達し、革命が起きた。{nation}の歴史は、ここで幕を閉じる。');
    }
    score += Math.floor((Math.max(0, S.gold) + S.food + S.army + S.tech) / 20) + Math.floor(S.stability / 10);
    score += Object.keys(S.milestones).length * 2;
    const pts = Math.floor(score / 4);
    log(S, line);
    S.phase = 'ended';
    S.result = { type, score, pts, turn: S.turn, year: S.year, gauge: Math.round(gauge) };
    S.chronicle = Chronicle.build(S);
  }

  /* ---- 外部向けAPI ---- */
  function begin(seed, meta) {
    const w = Worldgen.generate(seed, meta);
    R = w.R;
    const S = w.S;
    S.prev = snap(S);
    drawPending(S);
    S.rc = R.calls();
    return S;
  }
  function attach(S) { R = RNG.make(S.seed, S.rc); return S; }

  g.Engine = { MAX, begin, attach, doPolicy, doChoice, ack, omen, policies, currentEvent, fmtCrisis, snap, STATS, axes, nationImg, AX_NAMES, AX_MIN, AX_STAT, incomeOf };
})(typeof window !== 'undefined' ? window : globalThis);
