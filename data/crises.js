/* 終盤の危機。毎回1つが抽選される（発生は30〜36期）。
 * growth : 1期あたりのゲージ上昇  resist : この能力値が高いほど上昇を抑える（per点ごとに-1）
 * flagResist : そのフラグを持っていれば上昇を抑える
 * drain  : 1期ごとに floor(ゲージ/値) だけその能力値が減る
 * 危機の呼称（{n}は覇王の国名）
 */
(function (g) {
  g.DATA_CRISES = {
    plague: {
      name: '大疫病',
      omen: [
        '遠い大陸の港が、次々に閉鎖されているという。',
        '交易船が、熱病を運んでくるという噂がある。',
        '各地の薬師が、薬草を買い占め始めた。',
      ],
      onset: '黒い斑点を伴う疫病が、各地で同時に発生した。大疫病の始まりである。',
      growth: 12, resist: { stat: 'tech', per: 20 }, flagResist: { hospital: 1 },
      drain: { stability: 10, food: 15 },
      counter: { label: '防疫と隔離', desc: '疫病を食い止める', cost: { gold: 12 }, reduce: 12 },
      chronOnset: '{year}年、大疫病が{nation}を襲った。',
      chronWin: '{nation}は大疫病を乗り越え、その経験は医術として後世に伝えられた。',
      chronSurvive: '{nation}は大疫病で多くを失いながらも、かろうじて生き延びた。',
      chronFall: '{year}年、大疫病は国のすべてを呑み込み、{nation}は滅びた。',
    },
    hegemon: {
      name: '覇王の台頭',
      omen: [
        '{n}の領主が、次々と周辺の小国を併呑している。',
        '{n}の軍が、国境付近で大規模な演習を始めた。',
      ],
      onset: '{n}が「帝国」を名乗り、すべての国に臣従を要求した。',
      growth: 12, resist: { stat: 'army', per: 20 }, flagResist: { alliance: 1, hero: 1 },
      drain: { gold: 10, army: 12, stability: 18 },
      counter: { label: '外交工作と防衛線', desc: '帝国の圧力をそらす', cost: { gold: 12 }, reduce: 12 },
      chronOnset: '{year}年、{n}が帝国を名乗り、{nation}に臣従を迫った。',
      chronWin: '{nation}は帝国の圧力を退け、大陸にその独立を示した。',
      chronSurvive: '{nation}は帝国に多くを譲りながら、かろうじて独立を保った。',
      chronFall: '{year}年、{nation}は帝国に併呑され、歴史から姿を消した。',
    },
    ashsea: {
      name: '灰の海',
      omen: [
        '北の山脈の向こうで、空が灰色に染まっているという。',
        '旅人が、枯れ果てた大地の話を持ち込んだ。',
      ],
      onset: '大地を灰色に変える侵食が、国境の向こうから静かに広がり始めた。',
      growth: 12, resist: { stat: 'farm', per: 5 }, flagResist: { hospital: 0 },
      drain: { food: 8, stability: 14 },
      counter: { label: '焼き払いと防壁', desc: '侵食の先端を断つ', cost: { gold: 12 }, reduce: 11 },
      chronOnset: '{year}年、灰色の侵食が{nation}の国境に達した。',
      chronWin: '{nation}は灰の海の侵食を食い止め、残された大地を守り抜いた。',
      chronSurvive: '{nation}は国土の多くを灰に奪われながらも、かろうじて生き延びた。',
      chronFall: '{year}年、灰の海は{nation}のすべてを覆い、静寂だけが残った。',
    },
  };
})(typeof window !== 'undefined' ? window : globalThis);
