/* プレイ画面。ロジックは story/engine.js、ここは表示と入力だけ。
 * ゲーム中（方針・事件・結果・危機の知らせ）は、スクロールなしの1画面：
 *   能力値 → 国の絵（街・田畑・城壁・城が、交易・農業・軍事・総合で変わる）→ 文字とインジケーターの欄 → 隣国との関係 → 選択肢（2列）。
 * 予兆・危機ゲージ・事件の本文・結果・国の発展のインジケーターは、国の絵の下の欄に出す（絵の上には重ねない）。 */
(function () {
  const $ = (id) => document.getElementById(id);
  const app = $('app');
  let D = Save.get();
  let S = D.run;
  let seedText = '';
  const L = DATA_LABEL;
  const AB = { gold: '国', food: '食', army: '兵', stability: '民', tech: '技', farm: '農', trade: '交' };
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  // 能力値の変化の短い表記（例：兵-4 民+6）。2列のボタンに収めるため一文字にしている。
  const fxShort = (f) => Object.keys(f || {}).map((k) => AB[k] + (f[k] > 0 ? '+' : '') + f[k]).join(' ');
  const costShort = (c) => Object.keys(c || {}).map((k) => AB[k] + c[k]).join(' ');
  const relText = (r) => (r ? '関係' + (r > 0 ? '+' : '') + r : '');

  function persist() { Save.update((d) => { d.run = S && S.phase !== 'ended' ? S : null; }); }

  function commitEnd() {
    if (S.committed) return;
    S.committed = true;
    const r = S.result;
    Save.update((d) => {
      d.history.unshift({
        seed: S.seed, nation: S.nation, type: r.type, score: r.score, pts: r.pts, turn: S.turn, year: S.year,
        date: Date.now(), title: S.chronicle.title, sub: S.chronicle.sub, lines: S.chronicle.lines,
      });
      d.history = d.history.slice(0, 20);
      d.meta.points += r.pts; d.meta.totalPoints += r.pts; d.meta.runs += 1;
      d.meta.best = Math.max(d.meta.best, r.score);
      d.run = null;
    });
    D = Save.get();
  }

  /* ---- ヘッダー（国名・期・年代記・放棄） ---- */
  function header() {
    const live = S && S.phase !== 'ended';
    if (!S) { $('hTitle').textContent = '年代記'; $('hSub').textContent = ''; $('hBtns').innerHTML = ''; return; }
    $('hTitle').textContent = S.nation;
    $('hSub').textContent = S.phase === 'ended' ? '終焉' : (S.turn + '/' + Engine.MAX + '期 ' + S.year + '年');
    $('hBtns').innerHTML = live ? '<button class="hbtn" id="bLog">年代記</button><button class="hbtn" id="bGive">放棄</button>' : '';
    if (live) {
      $('bLog').onclick = showLog;
      $('bGive').onclick = () => {
        if (!confirm('この国を放棄します（歴史書にも戦歴ポイントにも残りません）。よろしいですか？')) return;
        S = null; persist(); render();
      };
    }
  }
  function showLog() {
    const sh = $('sheet');
    sh.hidden = false;
    sh.innerHTML = '<div class="sh-h"><b>年代記（これまで）</b><button class="hbtn" id="shClose">閉じる</button></div><div class="sh-b log">' +
      (S.log.length ? S.log.slice().reverse().map((l) => '<p>' + esc(l.t) + '</p>').join('') : '<p class="muted">まだ記録はない。</p>') + '</div>';
    $('shClose').onclick = () => { sh.hidden = true; };
  }

  /* ---- 部品 ---- */
  function chips() {
    const keys = ['gold', 'food', 'army', 'stability', 'tech', 'farm', 'trade'];
    const cell = (k) => {
      const d = S.prev ? S[k] - S.prev[k] : 0;
      const cls = d > 0 ? 'up' : d < 0 ? 'dn' : '';
      return '<div class="chip"><div class="l">' + L[k] + '</div><div class="v">' + Math.round(S[k]) + '</div><div class="d ' + cls + '">' + (d ? (d > 0 ? '+' : '') + Math.round(d) : '') + '</div></div>';
    };
    return '<div class="stats">' + keys.map(cell).join('') + '</div>';
  }

  // 国の絵：街（交易）・田畑（農業）・城壁（軍事）の組み合わせで画像が決まる。城は3つの平均。
  // 飢饉・不穏・危機は色味の重ね（CSS）で表す。
  function scene() {
    const cls = ['scene'];
    if (S.food < 15) cls.push('famine');
    if (S.stability < 35) cls.push('unrest');
    if (S.crisis.active) cls.push('cr-' + S.crisis.id);
    return '<div class="' + cls.join(' ') + '"><img alt="" src="img/' + Engine.nationImg(S) + '"><div class="tint"></div></div>';
  }

  // 国の発展のインジケーター：街（交易）・田畑（農業）・城壁（軍事）・城（総合）の段階と、次の段階までの進み具合。
  function axesHTML() {
    const a = Engine.axes(S);
    const cell = (k) => {
      const lv = a[k];
      const pips = [0, 1, 2, 3].map((i) => '<i class="' + (i <= lv ? 'on' : '') + '"></i>').join('');
      let sub, frac;
      if (k === 'c') {
        sub = '3軸の平均'; frac = lv >= 3 ? 1 : ((a.t + a.f + a.w) / 3 - lv + 0.5);
        frac = Math.max(0, Math.min(1, frac));
      } else {
        const stat = Engine.AX_STAT[k], th = Engine.AX_MIN[k], v = S[stat];
        if (lv >= 3) { sub = L[stat] + ' ' + Math.round(v) + ' 最高'; frac = 1; }
        else { sub = L[stat] + ' ' + Math.round(v) + '→' + th[lv + 1]; frac = Math.max(0, Math.min(1, (v - th[lv]) / (th[lv + 1] - th[lv]))); }
      }
      return '<div class="ax"><div class="t"><b>' + Engine.AX_NAMES[k] + '</b><span>Lv' + lv + '</span></div><div class="pips">' + pips + '</div>' +
        '<div class="bar2"><i style="width:' + Math.round(frac * 100) + '%"></i></div><div class="s">' + esc(sub) + '</div></div>';
    };
    return '<div class="axes">' + ['t', 'f', 'w', 'c'].map(cell).join('') + '</div>';
  }

  // 危機ゲージ（危機が進行中のとき）または、危機の予兆（遠くの不穏）
  function crisisHTML() {
    const o = Engine.omen(S);
    if (S.crisis.active) {
      const C = DATA_CRISES[S.crisis.id];
      const g = Math.round(S.crisis.gauge);
      return '<div class="crisis-row"><b>' + esc(C.name) + '</b><span>ゲージ ' + g + '/100</span><div class="bar"><i style="width:' + g + '%"></i></div></div>';
    }
    if (o.crisis) return '<div class="crisis-row"><b>遠くの不穏</b><div class="m">' + esc(o.crisis) + '</div></div>';
    return '';
  }
  function omenHTML() {
    const o = Engine.omen(S).event;
    if (!o) return '<div class="msg"><b>次の期の予兆</b>　<span class="m">目立った動きはない。</span></div>';
    return '<div class="msg"><b>次の期の予兆</b>' + (o.tag ? '　<span class="tag">' + esc(o.tag) + '</span>' : '') + (o.title ? '<b>' + esc(o.title) + '</b>' : '') + '<div class="body">' + esc(o.text) + '</div></div>';
  }
  // 毎期の収支の見込み（方針の前）。マイナスが続くと、食料・国庫が尽きて民心が下がる。
  function incomeHTML() {
    const i = Engine.incomeOf(S);
    const f = (v) => '<b class="' + (v > 0 ? 'up' : v < 0 ? 'dn' : '') + '">' + (v > 0 ? '+' : '') + v + '</b>';
    return '<div class="inc"><span class="m">毎期の収支</span><span>国庫 ' + f(i.gold) + '</span><span>食料 ' + f(i.food) + '</span></div>';
  }
  function logHTML(n) {
    const rows = S.log.slice(-n).reverse();
    if (!rows.length) return '';
    return '<div class="lastlog">' + rows.map((l) => '<p>' + esc(l.t) + '</p>').join('') + '</div>';
  }

  function neighbors() {
    const cur = S.current ? S.current.nb : null;
    return '<div class="nbs">' + S.neighbors.map((n, i) => {
      const rel = Math.round(n.rel);
      const rc = rel > 10 ? 'up' : rel < -10 ? 'dn' : '';
      return '<div class="nbr' + (cur === i ? ' cur' : '') + '"><span class="n">' + esc(n.name) + '<span class="tag">' + DATA_NAMES.traits[n.trait].label + '</span></span>' +
        '<span class="s">勢い ' + Math.round(n.strength) + '</span><span class="r ' + rc + '">関係 ' + (rel > 0 ? '+' : '') + rel + '</span></div>';
    }).join('') + '</div>';
  }

  // 文字とインジケーターの欄。上から：主な文（予兆・事件・結果）→ 危機 → 国の発展 → 直近の年代記。
  // 縦が足りないときは、下のほうから順に隠れる（主な文は必ず全部見える）。
  function gameFrame(main, acts, opts) {
    const o = opts || {};
    app.innerHTML = '<div class="game">' + chips() + scene() +
      '<div class="info">' + main + (o.noCrisis ? '' : crisisHTML()) + incomeHTML() + logHTML(4) + axesHTML() + '</div>' +
      neighbors() + '<div class="acts">' + acts + '</div></div>';
  }

  /* ---- 画面 ---- */
  function viewStart() {
    const m = D.meta;
    const resume = S && S.phase !== 'ended';
    app.innerHTML = '<div class="pscroll">' +
      '<h1>新しい国を興す</h1>' +
      '<p class="muted">戦歴ポイント ' + m.points + ' pt／これまで ' + m.runs + ' 周／最高 ' + m.best + '</p>' +
      (resume ? '<button class="btn main" id="resume">続きから（' + esc(S.nation) + ' ' + S.turn + '期）</button>' : '') +
      '<div class="card"><div class="muted">シード（空欄でランダム。同じシードなら同じ世界）</div>' +
      '<input type="text" id="seed" placeholder="例: ABC123" value="' + esc(seedText) + '" maxlength="20"></div>' +
      '<button class="btn main" id="go">' + (resume ? '破棄して新しく始める' : '建国する') + '</button>' +
      '<a class="btn" style="text-decoration:none;text-align:center" href="meta.html">戦歴ポイントで強化する</a></div>';
    if (resume) $('resume').onclick = () => { Engine.attach(S); render(); };
    $('go').onclick = () => {
      if (resume && !confirm('進行中の国を破棄します。よろしいですか？')) return;
      const v = $('seed').value.trim() || RNG.randomSeed();
      seedText = '';
      S = Engine.begin(v, D.meta);
      persist(); render();
    };
  }

  function viewPolicy() {
    const ps = Engine.policies(S);
    const acts = ps.map((p) => '<button class="btn' + (p.crisis ? ' crisis' : '') + '" data-id="' + p.id + '"' + (p.ok ? '' : ' disabled') + '>' +
      esc(p.label) + (costShort(p.cost) ? '<span class="cost">費用 ' + costShort(p.cost) + '</span>' : '') + '<small>' + esc(p.desc) + '</small></button>').join('');
    gameFrame(omenHTML(), acts);
    app.querySelectorAll('button[data-id]').forEach((b) => {
      b.onclick = () => { Engine.doPolicy(S, b.dataset.id); persist(); render(); };
    });
  }

  function viewEvent() {
    const ev = Engine.currentEvent(S);
    const main = '<div class="msg ev"><span class="tag">' + esc(ev.cat) + '</span><b>' + esc(ev.title) + '</b><div class="body">' + esc(ev.text) + '</div></div>';
    const acts = ev.choices.map((c) => {
      const cost = costShort(c.cost);
      let det = '';
      if (c.check) {
        det = '<span class="chk">判定 ' + AB[c.check.stat] + Math.round(c.check.have) + ' vs ' + c.check.need + '　<b class="' + (/確実|有利/.test(c.check.label) ? 'ok' : /互角/.test(c.check.label) ? '' : 'ng') + '">' + esc(c.check.label) + '</b></span>' +
          '<small>成 ' + (fxShort(c.win) || '―') + ' ／ 敗 ' + (fxShort(c.lose) || '―') + '</small>';
      } else {
        const t = [fxShort(c.fx), relText(c.rel)].filter(Boolean).join('　');
        if (t) det = '<small>' + esc(t) + '</small>';
      }
      return '<button class="btn" data-i="' + c.i + '"' + (c.ok ? '' : ' disabled') + '>' + esc(c.label) + (cost ? '<span class="cost">費用 ' + cost + '</span>' : '') + det + '</button>';
    }).join('');
    gameFrame(main, acts);
    app.querySelectorAll('button[data-i]').forEach((b) => {
      b.onclick = () => { Engine.doChoice(S, +b.dataset.i); persist(); render(); };
    });
  }

  function viewResult() {
    const o = S.outcome;
    const d = Object.keys(o.deltas || {}).map((k) => '<span class="' + (o.deltas[k] > 0 ? 'up' : 'dn') + '">' + L[k] + ' ' + (o.deltas[k] > 0 ? '+' : '') + Math.round(o.deltas[k]) + '</span>').join('　');
    const main = '<div class="msg res"><b>' + esc(o.title) + '</b>　<span class="m">選択：' + esc(o.choice) + '</span>' +
      (o.success === null ? '' : o.success ? '　<span class="ok">成功</span>' : '　<span class="ng">失敗</span>') +
      (o.text ? '<div class="body">' + esc(o.text) + '</div>' : '') +
      '<div class="dl">' + (d || '<span class="m">大きな変化はなかった。</span>') + '</div></div>';
    gameFrame(main, '<button class="btn main full" id="next">次の期へ</button>');
    $('next').onclick = () => { Engine.ack(S); persist(); render(); };
  }

  function viewNotice() {
    const main = '<div class="msg ev crisis-msg"><b>' + esc(S.notice.title) + '</b><div class="body">' + esc(S.notice.text) + '</div>' +
      '<div class="m sm">危機ゲージが100に達すると国は滅びます。対策の方針が選べます。効く能力値は危機ごとに違います。</div></div>';
    gameFrame(main, '<button class="btn main full" id="ok">受けて立つ</button>', { noCrisis: true });
    $('ok').onclick = () => { Engine.ack(S); persist(); render(); };
  }

  function viewEnd() {
    commitEnd();
    const r = S.result, c = S.chronicle;
    app.innerHTML = '<div class="pscroll">' +
      '<h1>' + esc(c.title) + '</h1><p class="muted">' + esc(c.sub) + '</p>' +
      '<div class="card"><b>' + esc(c.verdict) + '</b><div>評価 ' + r.score + ' → 戦歴ポイント <b class="up">+' + r.pts + '</b>（所持 ' + D.meta.points + ' pt）</div></div>' +
      '<h2>歴史書</h2><div class="card"><pre class="chron">' + esc(c.lines.map((l) => l.t).join('\n')) + '</pre></div>' +
      '<button class="btn main" id="copy">歴史書をコピー</button>' +
      '<button class="btn" id="again">もう一度、別の国を興す</button>' +
      '<a class="btn" style="text-decoration:none;text-align:center" href="meta.html">戦歴ポイントで強化する</a></div>';
    $('copy').onclick = () => {
      const t = Chronicle.toText(c);
      (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => { $('copy').textContent = 'コピーしました'; }, () => { $('copy').textContent = 'コピーできませんでした'; });
    };
    $('again').onclick = () => { S = null; render(); };
  }

  function renderView() {
    $('sheet').hidden = true;
    header();
    if (!S) return viewStart();
    switch (S.phase) {
      case 'policy': return viewPolicy();
      case 'event': return viewEvent();
      case 'result': return viewResult();
      case 'notice': return viewNotice();
      case 'ended': return viewEnd();
      default: S = null; return viewStart();
    }
  }

  // 保存データが壊れていて（知らない事件IDなど）表示で例外が出たら、その国を捨てて開始画面に戻す。
  function render() {
    try { renderView(); } catch (err) {
      if (window.console) console.error(err);
      S = null; persist();
      try { renderView(); } catch (err2) { app.innerHTML = '<p>表示に失敗しました。ページを読み込み直してください。</p>'; }
    }
  }

  if (S) { try { Engine.attach(S); } catch (e) { S = null; } }
  if (S && S.phase !== 'ended') render(); else { S = null; render(); }
})();
