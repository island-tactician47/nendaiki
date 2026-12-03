/* 国名の部品と、隣国の気質。ここを差し替えれば世界観を変えられる。 */
(function (g) {
  g.DATA_NAMES = {
    pre: ['アル', 'ベル', 'カラ', 'ドゥ', 'エル', 'フォ', 'グラ', 'ハル', 'イス', 'ラン', 'モル', 'ナル', 'オス', 'ヴェ', 'ザル', 'シル', 'ティア', 'ウル'],
    suf: ['ディア', 'ニア', 'ガルド', 'ラント', 'ベルク', 'ミル', 'ヴァ', 'タン', 'ネス', 'ロード', 'シア', 'ハイム'],
    traits: {
      warlike: { label: '好戦的' },
      merchant: { label: '商業国' },
      devout: { label: '信仰国家' },
      isolated: { label: '閉鎖国家' },
      empire: { label: '帝国' },
    },
    // 気質ごとの隣国の勢いの伸び（1期あたり）
    growth: { warlike: 0.8, merchant: 0.55, devout: 0.5, isolated: 0.45, empire: 1.0 },
  };
})(typeof window !== 'undefined' ? window : globalThis);
