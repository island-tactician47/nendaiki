"""年代記の事件データの構造検査＋自動プレイ。ヘッドレス Edge で実行する（Node 不要）。
使い方: python tools/verify_events.py [試合数] [old]   old を付けると事件を元の20種だけにして比較する。
検査: ID重複・能力値キー・{n}の使い方・無料の選択肢・フラグの立て先・chronの書式ほか。
注意: old は「元の20種のうち先頭20件」だが、フラグ条件つきの事件の weight は4倍に変更済みなので、M1当時そのままの挙動ではない。
自動プレイ: ランダム／簡易bot／フラグ優先bot で全事件が発生するか・NaN が出ないかを確認する。"""
import os, sys, json, re, subprocess, tempfile, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # tools/ の1つ上（年代記フォルダ）
GAMES = int(sys.argv[1]) if len(sys.argv) > 1 else 600
OLD = 'old' in sys.argv[2:]
PRESETS = {'none': {}, 'mid': {'gold': 5, 'stab': 5, 'tech': 5, 'prep': 5, 'foresight': 1}, 'max': {'gold': 10, 'stab': 10, 'tech': 10, 'prep': 10, 'foresight': 2}}
PRESET = next((a for a in sys.argv[2:] if a in PRESETS), 'none')
EDGE = next(c for c in ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
                        'C:/Program Files/Microsoft/Edge/Application/msedge.exe'] if os.path.exists(c))

def url(rel):
    p = os.path.join(ROOT, rel).replace('\\', '/')
    return 'file:///' + urllib.parse.quote(p, safe='/:')

ORIG = ['raid', 'revenge', 'trade_offer', 'famine', 'drought', 'harvest', 'genius', 'sect', 'heresy', 'revolt',
        'succession', 'plague_small', 'alliance_offer', 'alliance_call', 'guild', 'ironworks', 'fire', 'refugees',
        'civil_war', 'ruins']
scripts = ['core/rng.js', 'data/names.js', 'data/policies.js', 'data/upgrades.js', 'data/milestones.js',
           'data/events.js', 'data/crises.js']
after = ['story/worldgen.js', 'story/chronicle.js', 'story/engine.js']

js = r"""
const OUT = {errors: [], warn: []};
const ORIG = %(ORIG)s, OLD = %(OLD)s, GAMES = %(GAMES)d, UP = %(UP)s;
const STAT = ['gold','food','army','stability','tech','farm','trade'];
const CATS = ['軍事','外交','災害','内政','奇跡','試練','禁忌'];
function err(id, m) { OUT.errors.push(id + ': ' + m); }
(function check() {
  const E = DATA_EVENTS;
  OUT.total = E.length;
  const ids = new Set();
  const setFlags = new Set();
  E.forEach(ev => ev.choices.forEach(ch => [ch, ch.win, ch.lose].forEach(r => r && (r.flags || []).forEach(f => setFlags.add(f)))));
  const evKeys = ['id','title','cat','omen','when','weight','cd','once','text','choices','boost'];
  const chKeys = ['label','cost','fx','rel','nbStr','flags','clear','chron','check','win','lose'];
  const resKeys = ['fx','rel','nbStr','flags','clear','chron'];
  E.forEach(ev => {
    const id = ev.id;
    if (ids.has(id)) err(id, '重複ID'); ids.add(id);
    Object.keys(ev).forEach(k => { if (!evKeys.includes(k)) err(id, '未知のキー ' + k); });
    if (!CATS.includes(ev.cat)) err(id, 'cat不正 ' + ev.cat);
    if (!ev.once && !ev.cd) err(id, 'onceもcdも無い（連続発生する）');
    if (!(ev.weight > 0)) err(id, 'weight不正');
    const w = ev.when || {};
    ['min','max'].forEach(k => Object.keys(w[k] || {}).forEach(s => { if (!STAT.includes(s)) err(id, 'when.' + k + ' 能力値不正 ' + s); }));
    (w.flags || []).forEach(f => { if (!setFlags.has(f)) err(id, 'when.flags ' + f + ' を立てる選択が無い'); });
    if (ev.boost) { (ev.boost.flags || []).forEach(f => { if (!setFlags.has(f)) err(id, 'boost.flags ' + f + ' を立てる選択が無い'); }); if (!(ev.boost.mult > 1)) err(id, 'boost.mult が1以下'); }
    (w.notFlags || []).forEach(f => { if (!setFlags.has(f)) OUT.warn.push(id + ': notFlags ' + f + ' を立てる選択が無い'); });
    const hasNb = !!w.nb;
    const txts = [ev.omen, ev.text];
    if (!ev.choices.some(ch => !ch.cost || !Object.keys(ch.cost).length)) err(id, '無料の選択肢が無い（詰む）');
    ev.choices.forEach((ch, i) => {
      const tag = id + '#' + i;
      Object.keys(ch).forEach(k => { if (!chKeys.includes(k)) err(tag, '未知のキー ' + k); });
      if (ch.label.indexOf('{') >= 0) err(tag, 'ラベルに{}（置換されない）');
      Object.keys(ch.cost || {}).forEach(s => { if (!STAT.includes(s)) err(tag, 'cost不正 ' + s); });
      const rs = ch.check ? [ch.win, ch.lose] : [ch];
      if (ch.check) {
        if (!ch.win || !ch.lose) err(tag, 'checkにwin/loseが無い');
        if (!STAT.includes(ch.check.stat)) err(tag, 'check.stat不正');
        if (ch.check.vs === 'n' && !hasNb) err(tag, 'vs:n なのにwhen.nbが無い');
        if (ch.check.vs !== 'n' && !(ch.check.dc > 0)) err(tag, 'dcが無い');
        if (ch.fx || ch.rel || ch.chron) err(tag, 'checkと同階層にfx等がある（無視される）');
      }
      rs.forEach(r => {
        if (!r) return;
        Object.keys(r).forEach(k => { if (!resKeys.includes(k) && !(r === ch && chKeys.includes(k))) err(tag, '結果に未知のキー ' + k); });
        Object.keys(r.fx || {}).forEach(s => { if (!STAT.includes(s) || typeof r.fx[s] !== 'number') err(tag, 'fx不正 ' + s); });
        if ((r.rel || r.nbStr) && !hasNb) err(tag, 'rel/nbStrがあるのにwhen.nbが無い');
        if (r.chron && r.chron.indexOf('{year}年、') !== 0) err(tag, 'chronが「{year}年、」で始まらない');
        if (r.chron) txts.push(r.chron);
        (r.clear || []).forEach(f => { if (!setFlags.has(f)) OUT.warn.push(tag + ': clear ' + f + ' は誰も立てない'); });
      });
    });
    txts.forEach(t => { if (t && t.indexOf('{n}') >= 0 && !hasNb) err(id, '{n}を使うがwhen.nbが無い'); });
  });
  ORIG.forEach(i => { if (!ids.has(i)) err(i, '元の事件IDが消えている'); });
  const cat = {}; E.forEach(e => { cat[e.cat] = (cat[e.cat] || 0) + 1; }); OUT.cat = cat;
})();

/* ---- 自動プレイ ---- */
let sd = 12345;
const rnd = () => { sd = (sd * 1664525 + 1013904223) %% 4294967296; return sd / 4294967296; };
const pick = a => a[Math.floor(rnd() * a.length)];
const fires = {}; DATA_EVENTS.forEach(e => { fires[e.id] = 0; });
let gFired = new Set(), gFlags = new Set();
const flagGames = {}, firedGames = {}, endStat = {gold:0,food:0,army:0,stability:0,tech:0,farm:0,trade:0,score:0,gauge:0,n:0};
const EVm = {}; DATA_EVENTS.forEach(e => { EVm[e.id] = e; });
const tierAt = {random: {}, smart: {}, chain: {}};
const statAt = {};
let curMode = 'random', seenT = new Set();
function bot(S, smart, chain) {
  let guard = 0;
  while (S.phase !== 'ended' && guard++ < 400) {
    if (S.phase === 'policy') {
      if ([1, 10, 20, 30, 40, 50].includes(S.turn) && !seenT.has(S.turn)) { seenT.add(S.turn); const o = (tierAt[curMode][S.turn] = tierAt[curMode][S.turn] || {t:[0,0,0,0],f:[0,0,0,0],w:[0,0,0,0],c:[0,0,0,0]}); const a = Engine.axes(S); for (const k of ['t','f','w','c']) o[k][a[k]]++; if (curMode !== 'random') { const q = (statAt[S.turn] = statAt[S.turn] || {trade: [], farm: [], army: []}); q.trade.push(S.trade); q.farm.push(S.farm); q.army.push(S.army); } }
      const L = Engine.policies(S).filter(p => p.ok);
      let id;
      if (!smart) id = pick(L).id;
      else {
        const has = x => L.find(p => p.id === x);
        if (S.crisis.active && has('counter') && S.crisis.gauge > 15) id = 'counter';
        else if (S.food < 28 && has('farm')) id = 'farm';
        else if (S.stability < 45 && has('welfare')) id = 'welfare';
        else if (S.farm < 12 && S.gold >= 30 && has('farm')) id = 'farm';
        else if (S.trade < 14 && S.gold >= 30 && has('trade')) id = 'trade';
        else if (S.tech < 40 && S.gold >= 30 && has('study')) id = 'study';
        else if (S.army < 60 && S.gold >= 30 && has('army')) id = 'army';
        else id = 'rest';
      }
      if (!Engine.doPolicy(S, id)) throw new Error('doPolicy失敗 ' + id);
    } else if (S.phase === 'event') {
      const cur = Engine.currentEvent(S);
      fires[cur.id]++; gFired.add(cur.id);
      const ok = cur.choices.filter(c => c.ok);
      if (!ok.length) throw new Error('選べる選択肢が無い ' + cur.id);
      let c;
      if (!smart) c = pick(ok);
      else {
        const w = {gold:1, food:0.5, army:0.7, stability:1.5, tech:1.2, farm:6, trade:6};
        const val = fx => { let v = 0; for (const k in (fx||{})) v += (w[k]||0) * fx[k]; return v; };
        const pw = {'確実に勝てる':1, '有利':0.75, '互角':0.5, '不利':0.25, '勝ち目はない':0.05};
        let best = -1e9;
        ok.forEach(ch => {
          let s;
          if (ch.check) { const p = pw[ch.check.label]; s = p * val(ch.win) + (1 - p) * val(ch.lose); }
          else s = val(ch.fx);
          s -= (ch.cost.gold || 0) * 0.9; s += (ch.rel || 0) * 0.15;
          if (chain) { const raw = EVm[cur.id].choices[ch.i]; if ([raw, raw.win, raw.lose].some(r => r && (r.flags || []).length)) s += 60; }
          if (s > best) { best = s; c = ch; }
        });
      }
      if (!Engine.doChoice(S, c.i)) throw new Error('doChoice失敗 ' + cur.id);
    } else Engine.ack(S);
    for (const k in S.flags) gFlags.add(k);
    for (const k of Engine.STATS) if (!isFinite(S[k])) throw new Error('NaN: ' + k);
  }
  return S;
}
const res = {random: {survive: 0, crisis: 0, revolt: 0, n: 0}, smart: {survive: 0, crisis: 0, revolt: 0, n: 0}, chain: {survive: 0, crisis: 0, revolt: 0, n: 0}};
const chainM = {};
const hs = {};
const fire0 = {};
try {
  for (const mode of ['random', 'smart', 'chain']) {
    if (mode !== 'random') { for (const k in flagGames) delete flagGames[k]; for (const k in firedGames) delete firedGames[k]; }
    for (let g = 0; g < GAMES; g++) {
      const S = Engine.begin('v' + mode + g, {up: UP});
      gFired = new Set(); gFlags = new Set(); seenT = new Set(); curMode = mode;
      bot(S, mode !== 'random', mode === 'chain');
      if (mode !== 'random') {
        gFired.forEach(i => { const o = (hs[i] = hs[i] || {n: 0, s: 0}); o.n++; if (S.result.type === 'survive') o.s++; });
        gFlags.forEach(f => { flagGames[f] = (flagGames[f] || 0) + 1; });
        gFired.forEach(i => { firedGames[i] = (firedGames[i] || 0) + 1; });
        Engine.STATS.forEach(k => { endStat[k] += S[k]; }); endStat.score += S.result.score; endStat.gauge += S.result.gauge; endStat.n++;
      }
      const r = res[mode]; r.n++; r[S.result.type]++;
    }
    if (mode !== 'random') chainM[mode] = DATA_EVENTS.filter(e => (e.when || {}).flags).map(e => ({id: e.id, flag: e.when.flags[0], fg: flagGames[e.when.flags[0]] || 0, fired: firedGames[e.id] || 0, w: e.weight}));
  }
} catch (e) { OUT.errors.push('実行エラー: ' + e.message + ' @' + (e.stack || '').split('\n')[1]); }
OUT.statAt = statAt; OUT.hs = hs; OUT.res = res; OUT.fires = fires; OUT.endStat = endStat; OUT.tierAt = tierAt;
OUT.chainM = chainM;
document.body.innerHTML = '<pre id="o">' + JSON.stringify(OUT) + '</pre>';
""" % {'ORIG': json.dumps(ORIG), 'OLD': 'true' if OLD else 'false', 'GAMES': GAMES, 'UP': json.dumps(PRESETS[PRESET])}

tags = ''.join('<script src="%s"></script>' % url(s) for s in scripts)
if OLD:
    tags += '<script>DATA_EVENTS = DATA_EVENTS.slice(0, 20);</script>'
tags += ''.join('<script src="%s"></script>' % url(s) for s in after)
html = '<!doctype html><meta charset="utf-8"><body>' + tags + '<script>' + js + '</script></body>'
fd, tmp = tempfile.mkstemp(suffix='.html'); os.close(fd)
open(tmp, 'w', encoding='utf8').write(html)
prof = tempfile.mkdtemp()
try:
    r = subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--no-sandbox', '--user-data-dir=' + prof,
                        '--allow-file-access-from-files', '--virtual-time-budget=300000', '--dump-dom',
                        'file:///' + tmp.replace('\\', '/')], capture_output=True, timeout=280)
    out = r.stdout.decode('utf8', 'replace')
    m = re.search(r'<pre id="o">(.*?)</pre>', out, re.S)
    if not m:
        print('結果が取れない', out[:600], r.stderr.decode('utf8', 'replace')[:400]); sys.exit(1)
    import html as H
    d = json.loads(H.unescape(m.group(1)))
    print('強化の設定: %s %s' % (PRESET, PRESETS[PRESET]))
    print('事件の数:', d['total'], ' 種別:', d['cat'])
    print('エラー %d 件' % len(d['errors']))
    for e in d['errors'][:40]: print('  ', e)
    print('警告 %d 件' % len(d['warn']))
    for e in d['warn'][:20]: print('  ', e)
    for mode in ('random', 'smart', 'chain'):
        r_ = d['res'][mode]
        print('%s: %d 戦 生存 %d(%.0f%%) 危機で滅亡 %d 革命 %d' % (mode, r_['n'], r_['survive'], 100.0 * r_['survive'] / max(1, r_['n']), r_['crisis'], r_['revolt']))
    es = d['endStat']; n = max(1, es['n'])
    print('smart平均(終了時): ' + ' '.join('%s=%.1f' % (k, es[k] / n) for k in ('gold','food','army','stability','tech','farm','trade','score','gauge')))
    print('連鎖の事件（前提フラグが立った試合のうち発生した割合, chainモード=フラグを立てる選択を優先）:')
    for c in d['chainM']['chain']:
        print('   %-18s フラグ%-14s 立った試合%4d  発生%4d  %3.0f%%  weight=%s' % (c['id'], c['flag'], c['fg'], c['fired'], 100.0 * c['fired'] / max(1, c['fg']), c['w']))
    print('国の絵の段階（街=交易 / 田畑=農業 / 城壁=軍事 / 城=総合）の分布 ― 期ごと。各軸の Lv0/1/2/3 の試合数:')
    for mode in ('random', 'smart', 'chain'):
        row = d['tierAt'][mode]
        for t in sorted(row, key=int):
            o = row[t]
            print('  %-7s %2s期  街 %-16s 田畑 %-16s 城壁 %-16s 城 %-16s' % (mode, t, '/'.join(str(x) for x in o['t']), '/'.join(str(x) for x in o['f']), '/'.join(str(x) for x in o['w']), '/'.join(str(x) for x in o['c'])))
    print('能力値の分布（簡易bot2種の合計。10/25/50/75/90パーセンタイル）:')
    for t in sorted(d['statAt'], key=int):
        row = []
        for k in ('trade', 'farm', 'army'):
            v = sorted(d['statAt'][t][k]); n = len(v)
            row.append('%s %s' % (k, '/'.join(str(round(v[min(n - 1, int(n * q / 100))])) for q in (10, 25, 50, 75, 90))))
        print('  %2s期  ' % t + '   '.join(row))
    f = d['fires']
    ng = 3.0 * GAMES
    hard = [k for k in f if k.startswith('trial_') or k in ('abyss_tide', 'abyss_tide_warded', 'hollow_king', 'hollow_king_sleeps', 'strange_stone', 'old_tomb')]
    print('生存率（その事件が起きた試合のうち。簡易bot2種の合計）:', ' '.join('%s=%d/%d' % (k, d['hs'][k]['s'], d['hs'][k]['n']) for k in hard if k in d['hs']))
    print('試練・禁忌と仕込みの発生率（1試合あたり）:', ' '.join('%s=%.2f' % (k, f[k] / ng) for k in hard))
    dead = [k for k, v in f.items() if v == 0]
    print('一度も発生しなかった事件:', dead if dead else 'なし')
    tot = sum(f.values())
    print('総発生数', tot, '／ 事件ごとの最小・最大:', min(f.values()), max(f.values()))
    low = sorted(f.items(), key=lambda x: x[1])[:10]
    print('発生の少ない10件:', ' '.join('%s=%d' % x for x in low))
    for k in ('revenge', 'alliance_call', 'ironworks', 'guild', 'heresy', 'fortress_siege', 'inflation', 'debt_collector', 'academy', 'ash_harvest'):
        if k in f: print('  追従 %s = %d' % (k, f[k]))
finally:
    os.remove(tmp)
