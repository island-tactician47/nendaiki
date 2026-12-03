/* 強化画面。次に興す国から効果が出る。 */
(function () {
  const app = document.getElementById('app');
  function render() {
    const d = Save.get();
    const m = d.meta;
    document.getElementById('pts').textContent = m.points + ' pt';
    app.innerHTML = '<p class="muted">強化は次に建国する国から効きます。進行中の国には影響しません。</p>' +
      DATA_UPGRADES.map((u) => {
        const lv = m.up[u.id] || 0;
        const maxed = lv >= u.max;
        const cost = maxed ? 0 : u.cost(lv);
        const can = !maxed && m.points >= cost;
        return '<div class="card"><b>' + u.label + '</b>　<span class="tag">Lv ' + lv + ' / ' + u.max + '</span><div class="muted">' + u.desc + '</div>' +
          '<button class="btn" data-id="' + u.id + '"' + (can ? '' : ' disabled') + ' style="text-align:center;margin-bottom:0">' + (maxed ? '最大' : '強化する（' + cost + ' pt）') + '</button></div>';
      }).join('');
    app.querySelectorAll('button[data-id]').forEach((b) => {
      b.onclick = () => {
        Save.update((dd) => {
          const u = DATA_UPGRADES.find((x) => x.id === b.dataset.id);
          const lv = dd.meta.up[u.id] || 0;
          if (lv >= u.max) return;
          const c = u.cost(lv);
          if (dd.meta.points < c) return;
          dd.meta.points -= c;
          dd.meta.up[u.id] = lv + 1;
        });
        render();
      };
    });
  }
  render();
})();
