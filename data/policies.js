/* 毎期1つ選ぶ方針。 */
(function (g) {
  g.DATA_POLICIES = [
    { id: 'farm', label: '農地開拓', desc: '農業+1（恒久）', cost: { gold: 10 }, fx: { farm: 1 } },
    { id: 'trade', label: '市場整備', desc: '交易+1（恒久）', cost: { gold: 10 }, fx: { trade: 1 } },
    { id: 'army', label: '軍備増強', desc: '兵力+8', cost: { gold: 8 }, fx: { army: 8 } },
    { id: 'study', label: '学問奨励', desc: '技術+3', cost: { gold: 8 }, fx: { tech: 3 } },
    { id: 'welfare', label: '民生安定', desc: '民心+8', cost: { gold: 8 }, fx: { stability: 8 } },
    { id: 'rest', label: '静観', desc: '国庫+3、民心+1', cost: {}, fx: { gold: 3, stability: 1 } },
  ];
  g.DATA_LABEL = { gold: '国庫', food: '食料', army: '兵力', stability: '民心', tech: '技術', farm: '農業', trade: '交易' };
})(typeof window !== 'undefined' ? window : globalThis);
