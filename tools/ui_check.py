"""年代記のプレイ画面を、iPhone（390×844）の大きさの枠に入れて、はみ出し・文字の切れを調べる（ヘッドレス Edge）。
使い方:
    python tools/ui_check.py            全事件×各状態でレイアウトを検査（高さ 844 と 664=Safariの上下バーあり）
    python tools/ui_check.py shots 出力フォルダ   代表的な画面のスクリーンショットを出力
検査の中身: ページ全体がスクロールしないか／国の絵の高さが足りているか／ボタンの文字が切れていないか／
           隣国の名前や能力値の数字がはみ出していないか／帯どうしが重なっていないか。
ヘッドレス Edge は幅 500px 未満にできないため、390px の iframe に play.html を入れて測っている。"""
import os, sys, json, re, subprocess, tempfile, urllib.parse, html as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDGE = next(c for c in ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
                        'C:/Program Files/Microsoft/Edge/Application/msedge.exe'] if os.path.exists(c))
MODE = sys.argv[1] if len(sys.argv) > 1 else 'check'

def url(rel):
    return 'file:///' + urllib.parse.quote(os.path.join(ROOT, rel).replace('\\', '/'), safe='/:')

scripts = ['core/rng.js', 'core/save.js', 'data/names.js', 'data/policies.js', 'data/upgrades.js', 'data/milestones.js',
           'data/events.js', 'data/crises.js', 'story/worldgen.js', 'story/chronicle.js', 'story/engine.js']
PLAY = url('game/play.html')

COMMON = r"""
const KEY = 'chronicle_save_v1';
const FR = document.getElementById('f');
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
function loadFrame(f, src) { return new Promise(res => { f.onload = () => res(); f.src = src + '?' + Math.random(); }); }
function mk(seed, mut) {
  const S = Engine.begin(seed, {});
  mut && mut(S);
  return S;
}
function put(S) { Save.set({meta: {points: 12, totalPoints: 12, runs: 1, best: 80, up: {}}, run: S, history: []}); }
function nbFor(ev, S) {
  const w = ev.when || {};
  if (!w.nb) return null;
  for (let i = 0; i < S.neighbors.length; i++) {
    const n = S.neighbors[i];
    if (w.nb.trait && n.trait !== w.nb.trait) continue;
    return i;
  }
  return 0;
}
"""

CHECK = r"""
const SM = {}, IM = {};
function measure(f, tag, game) {
  if (game === undefined) game = true;
  const d = f.contentDocument, w = f.contentWindow, H = w.innerHeight;
  const out = {tag, H, bad: []};
  if (!d.getElementById('app') || !d.getElementById('app').children.length) out.bad.push('画面が空（スクリプトの例外の疑い）');
  if (game && !d.querySelector('.scene')) out.bad.push('国の絵の枠が無い（開始画面に戻された／描画失敗）');
  if (game && !d.querySelector('.acts .btn')) out.bad.push('選択肢が無い');
  const im = d.querySelector('.scene img');
  if (game && im && !(im.complete && im.naturalWidth > 0)) out.bad.push('国の絵が読み込めていない');
  const root = d.documentElement;
  if (root.scrollHeight > H + 1 || d.body.scrollHeight > H + 1) out.bad.push('ページが縦に' + Math.max(root.scrollHeight, d.body.scrollHeight) + 'pxでスクロールする');
  if (root.scrollWidth > w.innerWidth + 1) out.bad.push('横にはみ出す');
  const sc = d.querySelector('.scene');
  if (sc) {
    const h = sc.getBoundingClientRect().height; out.scene = Math.round(h);
    SM[w.innerWidth + 'x' + H] = Math.min(SM[w.innerWidth + 'x' + H] || 1e9, h);
    if (h < MINSCENE) out.bad.push('国の絵の高さが' + Math.round(h) + 'px しかない');
  }
  const info = d.querySelector('.info');
  if (game && !info) out.bad.push('文字の欄(.info)が無い');
  if (info) {
    const ir = info.getBoundingClientRect(); out.info = Math.round(ir.height);
    IM[w.innerWidth + 'x' + H] = Math.min(IM[w.innerWidth + 'x' + H] || 1e9, ir.height);
    // 主な文・危機・国の発展のインジケーターは、欄の中に全部入っていること（直近の年代記は、縦が足りなければ隠れてよい）
    info.querySelectorAll('.msg, .crisis-row, .axes').forEach(e => {
      const r = e.getBoundingClientRect();
      if (r.bottom > ir.bottom + 1 || r.top < ir.top - 1) out.bad.push('欄からはみ出す: ' + (e.className || e.tagName) + ' ' + e.textContent.trim().slice(0, 16));
    });
    info.querySelectorAll('.msg .body, .msg b').forEach(e => { if (e.scrollWidth > e.clientWidth + 1) out.bad.push('文が横にはみ出す: ' + e.textContent.trim().slice(0, 16)); });
  }
  const acts = d.querySelector('.acts');
  if (acts && acts.getBoundingClientRect().bottom > H + 1) out.bad.push('選択肢が画面の下にはみ出す');
  d.querySelectorAll('.acts .btn, .acts .btn small, .acts .btn .cost, .acts .btn .chk').forEach(e => {
    if (e.scrollHeight > e.clientHeight + 1) out.bad.push('文字が切れる: ' + e.textContent.trim().slice(0, 30));
    if (e.scrollWidth > e.clientWidth + 1 && !e.classList.contains('btn')) out.bad.push('文字が横にはみ出す: ' + e.textContent.trim().slice(0, 30));
  });
  d.querySelectorAll('.nbr .n, .nbr .s, .nbr .r, .chip .v, .chip .l').forEach(e => {
    if (e.scrollWidth > e.clientWidth + 1) out.bad.push('はみ出し: ' + e.textContent.trim().slice(0, 20));
  });
  return out;
}
"""

run_check = r"""
const MINSCENE = 120;
const results = [];
async function go() {
  const H_LIST = [[390, 844], [390, 664], [375, 667]];
  let cases = 0;
  for (const [W, H] of H_LIST) {
    FR.style.height = H + 'px'; FR.style.width = W + 'px';
    // 事件（全部）。状態は「ふつう」と「ひどい状態（危機中・飢饉・不穏・大きな数字）」
    for (const ev of DATA_EVENTS) {
      for (const stress of [false, true]) {
        const S = mk('ui' + ev.id, s => {
          s.phase = 'event'; s.turn = 33; s.year = 65;
          if (stress) { s.food = 5; s.stability = 20; s.gold = 1234; s.army = 188; s.tech = 99; s.crisis.active = true; s.crisis.id = 'hegemon'; s.crisis.gauge = 88;
            s.neighbors.forEach((n, i) => { n.name = ['ティアディアガルド', 'ヴェルシアハイム', 'ザルモルタン'][i]; n.strength = 123; n.rel = i % 2 ? -88 : 99; }); }
          s.current = {id: ev.id, nb: nbFor(ev, s)};
        });
        put(S); await loadFrame(FR, %(PLAY)s); cases++;
        const m = measure(FR, ev.id + (stress ? '/stress' : '') + '@' + W + 'x' + H);
        if (m.bad.length) results.push(m);
      }
    }
    // 方針（通常・危機中=7ボタン）
    for (const crisis of [false, true]) {
      const S = mk('uipol' + crisis, s => { s.phase = 'policy'; s.turn = 34; if (crisis) { s.crisis.active = true; s.crisis.id = 'plague'; s.crisis.gauge = 40; } });
      put(S); await loadFrame(FR, %(PLAY)s); cases++;
      const m = measure(FR, 'policy' + (crisis ? '/crisis' : '') + '@' + W + 'x' + H); if (m.bad.length) results.push(m);
    }
    // 予兆つきの方針（事件の予兆と危機の予兆が同時）
    {
      const S = mk('uiomen', s => { s.phase = 'policy'; s.turn = 28; s.crisis.onset = 30; s.pending = {id: 'revenge', nb: 0}; s.flags.beat_raid = 1; });
      put(S); await loadFrame(FR, %(PLAY)s); cases++;
      const m = measure(FR, 'policy/omen@' + H); if (m.bad.length) results.push(m);
    }
    // 結果・知らせ
    for (const stress of [false, true]) {
      const S = mk('uires', s => { s.phase = 'result'; s.turn = 20; if (stress) { s.crisis.active = true; s.crisis.id = 'ashsea'; s.crisis.gauge = 60; }
        s.outcome = {title: '国境の略奪', choice: '迎え撃つ', success: false, text: '{year}年、{n}に国境を荒らされ、多くの村が焼かれた。多くの民が国を去り、田畑は荒れ果てた。'.replace('{year}', 41).replace('{n}', 'アルディア'),
          deltas: {gold: -18, food: -12, army: -14, stability: -12, tech: -3, farm: -1, trade: -2}}; });
      put(S); await loadFrame(FR, %(PLAY)s); cases++;
      const m = measure(FR, 'result' + (stress ? '/stress' : '') + '@' + W + 'x' + H); if (m.bad.length) results.push(m);
    }
    {
      const S = mk('uinot', s => { s.phase = 'notice'; s.crisis.active = true; s.crisis.id = 'hegemon'; s.crisis.gauge = 10;
        s.notice = {title: '覇王の台頭', text: 'アルディアが「帝国」を名乗り、すべての国に臣従を要求した。'}; });
      put(S); await loadFrame(FR, %(PLAY)s); cases++;
      const m = measure(FR, 'notice@' + H); if (m.bad.length) results.push(m);
    }
    // 開始画面（セーブなし）・終了画面・壊れた保存（知らない事件ID）
    { Save.set({meta: {points: 0, totalPoints: 0, runs: 0, best: 0, up: {}}, run: null, history: []});
      await loadFrame(FR, %(PLAY)s); cases++;
      const m = measure(FR, 'start@' + W + 'x' + H, false); if (!FR.contentDocument.getElementById('go')) m.bad.push('開始ボタンが無い'); if (m.bad.length) results.push(m); }
    { // 終了画面は保存から再開できない作りなので、最後の期まで進めて実際に開く
      const S = mk('uiend', s => { s.phase = 'policy'; s.turn = 50; s.year = 99; for (let i = 0; i < 30; i++) s.log.push({y: i * 3, t: (i * 3) + '年、とても長い記録の一文がここに入る。国境の村々は焼かれ、多くの民が国を去った。'}); });
      put(S); await loadFrame(FR, %(PLAY)s); cases++;
      const rest = FR.contentDocument.querySelector('button[data-id="rest"]'); if (rest) rest.click();
      const m = measure(FR, 'end@' + W + 'x' + H, false); if (!FR.contentDocument.getElementById('copy')) m.bad.push('終了画面が出ていない'); if (m.bad.length) results.push(m); }
    { const S = mk('uibroken', s => { s.phase = 'event'; s.current = {id: '__no_such_event__', nb: null}; });
      put(S); await loadFrame(FR, %(PLAY)s); cases++;
      const m = measure(FR, 'broken-save@' + W + 'x' + H, false); if (!FR.contentDocument.getElementById('go')) m.bad.push('壊れた保存から開始画面に戻れない'); if (m.bad.length) results.push(m); }
    // 国の絵：街(交易)×田畑(農業)×城壁(軍事)の全64通り。能力値から段階を作って、絵のファイル名と、絵が読めることを調べる（幅390×高さ844のときだけ全部。ほかは代表8通り）
    const STEP = (W === 390 && H === 844) ? 1 : 9;
    let k = 0;
    for (let t = 0; t < 4; t++) for (let f = 0; f < 4; f++) for (let w2 = 0; w2 < 4; w2++) {
      if ((k++) % STEP !== 0) continue;
      const S = mk('uiax' + t + f + w2, s => { s.phase = 'policy'; s.trade = Engine.AX_MIN.t[t] + 1; s.farm = Engine.AX_MIN.f[f] + 1; s.army = Engine.AX_MIN.w[w2] + 1; });
      put(S); await loadFrame(FR, %(PLAY)s); cases++;
      const img = FR.contentDocument.querySelector('.scene img');
      const m = measure(FR, 'axes t' + t + 'f' + f + 'w' + w2 + '@' + W + 'x' + H);
      const a = Engine.axes(S);
      if (a.t !== t || a.f !== f || a.w !== w2) m.bad.push('段階が期待と違う: ' + JSON.stringify(a));
      if (a.c !== Math.round((t + f + w2) / 3)) m.bad.push('城の段階が平均と違う');
      if (!img || img.getAttribute('src') !== 'img/nation_t' + t + 'f' + f + 'w' + w2 + '.webp') m.bad.push('絵のファイル名が違う');
      if (m.bad.length) results.push(m);
    }
  }
  return {cases, results, sceneMin: SM, infoMin: IM};
}
"""

SHOTS = r"""
const MINSCENE = 0;
async function go() {
  const mkS = [
    s => { s.phase = 'policy'; s.turn = 2; s.year = 3; s.pending = {id: 'famine', nb: null}; },                                                     // 最小構成（街0 田畑0 城壁0）
    s => { s.phase = 'event'; s.turn = 22; s.year = 43; s.trade = 15; s.farm = 10; s.army = 42; s.flags.beat_raid = 1;
      const ev = DATA_EVENTS.find(e => e.id === 'raid'); s.current = {id: 'raid', nb: nbFor(ev, s)}; s.neighbors[s.current.nb || 0].trait = 'warlike'; },
    s => { s.phase = 'result'; s.turn = 22; s.year = 43; s.trade = 15; s.farm = 10; s.army = 42;
      s.outcome = {title: '国境の略奪', choice: '迎え撃つ', success: true, text: '{year}年、{n}の侵攻を撃退し、国境の村々を守り抜いた。'.replace('{year}', 43).replace('{n}', s.neighbors[0].name), deltas: {army: -4, stability: 6}};
      s.log.push({y: 41, t: '41年、一人の天才を見出し、学問は飛躍した。'}, {y: 43, t: '43年、国境の略奪を撃退した。'}); },
    s => { s.phase = 'policy'; s.turn = 36; s.year = 71; s.trade = 21; s.farm = 10; s.army = 58; s.food = 9; s.stability = 30; s.crisis.active = true; s.crisis.id = 'plague'; s.crisis.gauge = 47; },
    s => { s.phase = 'policy'; s.turn = 44; s.year = 87; s.trade = 21; s.farm = 19; s.army = 78; s.log.push({y: 85, t: '85年、商人ギルドが評議会に席を得た。'}, {y: 87, t: '87年、記録的な豊作。王は収穫を民に分け与えた。'}); },  // 最大（3,3,3）
    s => { s.phase = 'event'; s.turn = 37; s.year = 73; s.trade = 16; s.farm = 14; s.army = 60; s.stability = 62; s.current = {id: 'abyss_tide', nb: null}; },
    s => { s.phase = 'event'; s.turn = 24; s.year = 47; s.trade = 10; s.farm = 20; s.army = 30; s.current = {id: 'trial_rebellion', nb: null}; },                 // 田畑だけ Lv3
  ];
  const wrap = document.getElementById('wrap'); wrap.innerHTML = '';
  for (let i = 0; i < mkS.length; i++) {
    const f = document.createElement('iframe'); f.style.cssText = 'width:390px;height:844px;border:1px solid #555;background:#000;margin:4px'; wrap.appendChild(f);
    const S = mk('shot' + i, mkS[i]); put(S); await loadFrame(f, %(PLAY)s);
  }
  return {cases: mkS.length, results: []};
}
"""

page = '<!doctype html><meta charset="utf-8"><body style="margin:0;background:#111"><div id="wrap"><iframe id="f" style="width:390px;height:844px;border:0"></iframe></div>' + \
       ''.join('<script src="%s"></script>' % url(s) for s in scripts) + '<script>' + COMMON + CHECK + \
       (run_check if MODE == 'check' else SHOTS).replace('%(PLAY)s', json.dumps(PLAY)) + \
       r"""
go().then(r => { document.title = 'done'; const p = document.createElement('pre'); p.id = 'o'; p.textContent = JSON.stringify(r); document.body.appendChild(p); }).catch(e => { const p = document.createElement('pre'); p.id = 'o'; p.textContent = JSON.stringify({err: String(e && e.stack || e)}); document.body.appendChild(p); });
</script>"""

fd, tmp = tempfile.mkstemp(suffix='.html'); os.close(fd)
open(tmp, 'w', encoding='utf8').write(page)
prof = tempfile.mkdtemp()
common = [EDGE, '--headless=new', '--disable-gpu', '--no-sandbox', '--user-data-dir=' + prof, '--allow-file-access-from-files']
try:
    if MODE == 'check':
        r = subprocess.run(common + ['--virtual-time-budget=600000', '--dump-dom', 'file:///' + tmp.replace('\\', '/')], capture_output=True, timeout=590)
        out = r.stdout.decode('utf8', 'replace')
        m = re.search(r'<pre id="o">(.*?)</pre>', out, re.S)
        if not m: print('結果が取れない', out[:500]); sys.exit(1)
        d = json.loads(H.unescape(m.group(1)))
        if 'err' in d: print('実行エラー', d['err']); sys.exit(1)
        print('検査した画面: %d 通り／問題のあった画面: %d' % (d['cases'], len(d['results'])))
        print('国の絵の高さの最小（高さ別）:', {k: round(v) for k, v in d.get('sceneMin', {}).items()})
        print('文字の欄の高さの最小（高さ別）:', {k: round(v) for k, v in d.get('infoMin', {}).items()})
        seen = {}
        for x in d['results']:
            for b in x['bad']:
                key = re.sub(r'[0-9]+', 'N', b)
                seen.setdefault(key, []).append(x['tag'])
        for k, v in sorted(seen.items(), key=lambda kv: -len(kv[1])):
            print('  %3d件  %s   例: %s' % (len(v), k, ', '.join(v[:4])))
    else:
        outdir = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.getcwd()
        os.makedirs(outdir, exist_ok=True)
        png = os.path.join(outdir, 'ui_shots.png')
        subprocess.run(common + ['--virtual-time-budget=20000', '--window-size=2800,900', '--hide-scrollbars', '--screenshot=' + png, 'file:///' + tmp.replace('\\', '/')], capture_output=True, timeout=120)
        print(png, os.path.exists(png))
finally:
    os.remove(tmp)
