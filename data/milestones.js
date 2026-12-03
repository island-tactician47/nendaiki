/* 条件を満たした時に年代記へ自動で書かれる一文。 */
(function (g) {
  g.DATA_MILESTONES = [
    { id: 'tech30', stat: 'tech', min: 30, text: '{year}年、{nation}は学問の国として近隣に名を知られるようになった。' },
    { id: 'tech60', stat: 'tech', min: 60, text: '{year}年、{nation}の学者たちは、誰も見たことのない機械を世に送り出した。' },
    { id: 'army70', stat: 'army', min: 70, text: '{year}年、{nation}の軍は大陸屈指と謳われるまでになった。' },
    { id: 'army120', stat: 'army', min: 120, text: '{year}年、{nation}の軍旗が翻るだけで、隣国は国境から兵を引いた。' },
    { id: 'trade12', stat: 'trade', min: 12, text: '{year}年、{nation}の市場には、大陸中の品が集まるようになった。' },
    { id: 'farm12', stat: 'farm', min: 12, text: '{year}年、{nation}の穀倉は、飢えを忘れさせるほど満ちていた。' },
    { id: 'stab90', stat: 'stability', min: 90, text: '{year}年、{nation}の民は王を称え、のちに「黄金の時代」と呼ばれる日々が続いた。' },
    { id: 'gold150', stat: 'gold', min: 150, text: '{year}年、{nation}の国庫は溢れ、宮廷では贅を尽くした宴が催された。' },
  ];
})(typeof window !== 'undefined' ? window : globalThis);
