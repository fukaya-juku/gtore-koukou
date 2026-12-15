// Gトレ高校：data.json の内容を「区分 → 学校・科目 → 問題/解答/解説ボタン」で表示する
(function () {
  const view = document.getElementById('view');
  const nav = document.getElementById('navBar');
  const crumbs = document.getElementById('crumbs');
  document.getElementById('backBtn').onclick = () => {
    const p = location.hash.replace(/^#\/?/, '').split('/').filter(Boolean);
    p.pop();
    location.hash = '#/' + p.join('/');
  };
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let data;

  function card(href, t, s, color, off) {
    return `<${off ? 'div' : 'a'} class="card${off ? ' off' : ''}" ${off ? '' : `href="${href}"`} style="text-decoration:none;color:inherit;${color ? `--cc:${color}` : ''}">
      <span><span class="t">${esc(t)}</span>${s ? `<br><span class="s">${esc(s)}</span>` : ''}</span>
      <span class="arrow">${off ? '' : '›'}</span></${off ? 'div' : 'a'}>`;
  }
  function setColor(c) {
    document.documentElement.style.setProperty('--c', c || '#1f2a44');
    document.documentElement.style.setProperty('--c-soft', c ? c + '1f' : '#e8ebf3');
  }

  function render() {
    const p = location.hash.replace(/^#\/?/, '').split('/').filter(Boolean).map(decodeURIComponent);
    const sec = p[0] && data.sections.find(s => s.id === p[0]);
    const item = sec && p[1] && sec.items.find(i => i.id === p[1]);
    nav.hidden = !sec;
    crumbs.innerHTML = [sec && sec.title, item && item.title].filter(Boolean).map(t => `<li>${esc(t)}</li>`).join('');
    setColor(sec && sec.color);
    window.scrollTo(0, 0);

    if (p[0] === 'qr') { nav.hidden = false; crumbs.innerHTML = '<li>QRコード</li>'; showQR(); return; }
    if (!sec) {
      view.innerHTML = `<h1>メニュー</h1><p class="lead">大学入試の過去問（問題・解答・解説）</p><div class="cards">` +
        data.sections.map(s => card(`#/${s.id}`, s.title, s.sub, s.color)).join('') + `</div>` +
        `<div class="cards qr-link">${card('#/qr', 'QRコード', 'このアプリを友だち・生徒に教える', '#5b6475')}</div>`;
      return;
    }
    if (!item) {
      view.innerHTML = `<h1>${esc(sec.title)}</h1>${sec.sub ? `<p class="lead">${esc(sec.sub)}</p>` : ''}<div class="cards">` +
        sec.items.map(i => card(`#/${sec.id}/${i.id}`, i.title, i.groups && i.groups.length ? i.sub : '準備中', null, !(i.groups && i.groups.length))).join('') + `</div>`;
      return;
    }
    view.innerHTML = `<h1>${esc(item.title)}</h1>` +
      (item.memo ? `<div class="memo">${esc(item.memo)}</div>` : '') +
      item.groups.map(g => `<section class="box"><h2>${esc(g.title)}</h2>
        <div class="btns">${g.links.map((l, k) => `<a class="btn${k > 0 && l.sub ? ' sub' : ''}" href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.label)}</a>`).join('')}</div>
        ${g.note ? `<p class="note">${esc(g.note)}</p>` : ''}</section>`).join('') +
      (item.source ? `<p class="note">出典：${esc(item.source)}</p>` : '');
  }

  // QRコード画面：このアプリのURLを大きなQRで表示（スマホで読み取るとこのアプリが開く）
  const APP_URL = location.origin + location.pathname.replace(/index\.html$/, '');
  function showQR() {
    view.innerHTML = `<h1>QRコード</h1><p class="lead">スマホのカメラで読み取ると、Gトレ高校が開きます。</p>
      <div class="box qr-box"><div id="qr" class="qr"></div><p class="qr-url">${esc(APP_URL)}</p>
      <div class="btns" style="justify-content:center"><button type="button" class="btn" id="qrCopy">URLをコピー</button></div></div>`;
    try { const qr = qrcode(0, 'M'); qr.addData(APP_URL); qr.make();
      document.getElementById('qr').innerHTML = qr.createSvgTag({ cellSize: 8, margin: 2, scalable: true }); }
    catch (e) { document.getElementById('qr').textContent = 'QRコードを表示できませんでした。'; }
    document.getElementById('qrCopy').onclick = e => { navigator.clipboard && navigator.clipboard.writeText(APP_URL).then(() => { e.target.textContent = 'コピーしました'; }); };
  }

  fetch('data.json', { cache: 'no-cache' }).then(r => r.json()).then(d => { data = d; render(); window.onhashchange = render; })
    .catch(() => { view.innerHTML = '<p>読みこみに失敗しました。通信を確認してもう一度開いてください。</p>'; });
})();
