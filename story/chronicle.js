/* 周回の記録を「歴史書」にまとめる。 */
(function (g) {
  function epithet(S) {
    const v = { 農: S.farm / 12, 商: S.trade / 12, 武: S.army / 70, 学: S.tech / 40 };
    let k = '農';
    for (const x in v) if (v[x] > v[k]) k = x;
    return { 農: '豊穣の国', 商: '商いの国', 武: '武断の国', 学: '学びの国' }[k];
  }
  function verdict(S) {
    const t = S.result.type;
    if (t === 'revolt') return '革命により滅亡';
    if (t === 'crisis') return DATA_CRISES[S.crisis.id].name + 'に呑まれて滅亡';
    return S.result.gauge < 40 ? DATA_CRISES[S.crisis.id].name + 'を克服' : DATA_CRISES[S.crisis.id].name + 'を辛くも生き延びた';
  }
  function build(S) {
    return {
      title: S.nation + '年代記',
      sub: '「' + epithet(S) + '」／建国暦1年〜' + S.year + '年（' + S.turn + '期）／' + verdict(S) + '／シード ' + S.seed,
      lines: S.log.slice(),
      verdict: verdict(S),
    };
  }
  function toText(c) {
    return [c.title, c.sub, ''].concat(c.lines.map((l) => l.t)).join('\n');
  }
  g.Chronicle = { build, toText, verdict };
})(typeof window !== 'undefined' ? window : globalThis);
