/* 過去の歴史書の一覧と閲覧（最新20件）。 */
(function () {
  const app = document.getElementById('app');
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  function list() {
    const h = Save.get().history;
    if (!h.length) { app.innerHTML = '<p class="muted">まだ歴史書がありません。国が滅びるか、100年を生き延びると、ここに記録されます。</p>'; return; }
    app.innerHTML = h.map((e, i) => {
      const dt = new Date(e.date);
      return '<button class="btn" data-i="' + i + '"><b>' + esc(e.nation) + '</b>　<span class="tag">' + e.score + '点</span><small>' + esc(e.sub) + '（' + (dt.getMonth() + 1) + '/' + dt.getDate() + '）</small></button>';
    }).join('');
    app.querySelectorAll('button[data-i]').forEach((b) => { b.onclick = () => view(+b.dataset.i); });
  }
  function view(i) {
    const e = Save.get().history[i];
    const text = [e.title, e.sub, ''].concat(e.lines.map((l) => l.t)).join('\n');
    app.innerHTML = '<button class="btn" id="back" style="text-align:center">← 一覧へ</button>' +
      '<h1>' + esc(e.title) + '</h1><p class="muted">' + esc(e.sub) + '</p>' +
      '<div class="card"><pre class="chron">' + esc(e.lines.map((l) => l.t).join('\n')) + '</pre></div>' +
      '<button class="btn main" id="copy">歴史書をコピー</button>';
    document.getElementById('back').onclick = list;
    document.getElementById('copy').onclick = () => {
      (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(
        () => { document.getElementById('copy').textContent = 'コピーしました'; },
        () => { document.getElementById('copy').textContent = 'コピーできませんでした'; });
    };
  }
  list();
})();
