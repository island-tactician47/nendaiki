/* 戦歴ポイントで買う強化。M1は各項目に上限あり（上限なし化はM2）。 */
(function (g) {
  g.DATA_UPGRADES = [
    { id: 'gold', label: '豊かな国庫', desc: '開始時の国庫 +5 / Lv', max: 10, cost: (lv) => 8 + 6 * lv },
    { id: 'stab', label: '民の信頼', desc: '開始時の民心 +3 / Lv', max: 10, cost: (lv) => 8 + 6 * lv },
    { id: 'tech', label: '知の蓄え', desc: '開始時の技術 +2 / Lv', max: 10, cost: (lv) => 8 + 6 * lv },
    { id: 'prep', label: '危機への備え', desc: '危機ゲージの上昇 −5% / Lv', max: 10, cost: (lv) => 12 + 8 * lv },
    {
      id: 'foresight', label: '先見の明', desc: '予兆の精度が上がる（Lv1:分野を表示 Lv2:事件名を表示）', max: 2,
      cost: (lv) => [20, 50][lv],
    },
  ];
})(typeof window !== 'undefined' ? window : globalThis);
