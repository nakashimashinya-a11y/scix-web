/* ======================================================
   トップの道具の入口（日本語・英語・中国語）— 2026-12-27
   「売上シミュレーション」の区画（#top-tools）に、最新の月の、管区ごとの売上の小さな棒を出す。
   数の元は /research/earnings/data.json（公表データからの当社の計算・万円/月）。全部の市場に出した時の額＝data[月][管区].c の全部「入」の組の合計 ＋ cap（容量市場）。
   区画が画面に近づいてから読む。読めない・形が違う・1つでも数でない時は、棒も注も出さない（見出しとボタンだけ残る）。
   ====================================================== */
(function () {
  'use strict';
  var box = document.querySelector('#top-tools [data-earn-bars]');
  if (!box || typeof fetch !== 'function') return;
  var hl = String(document.documentElement.getAttribute('lang') || 'ja').toLowerCase();
  var lg = hl.indexOf('zh') === 0 ? 'zh' : (hl.indexOf('en') === 0 ? 'en' : 'ja');
  var EN_MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var ZH = { '東北': '东北', '東京': '东京', '北陸': '北陆', '関西': '关西', '中国': '中国地区' };

  function amount(man) {   // 万円の数 → 頁の言葉の額
    if (lg === 'en') return '¥' + (man / 100).toFixed(2) + 'M';
    return String(man).replace(/\B(?=(\d{3})+$)/g, ',') + (lg === 'zh' ? '万日元' : '万円');
  }
  function read(j) {   // → { ym, rows: [[名前, 万円], …] }（北海道から九州の順＝data.json の並び）。少しでも形が違えば null
    var ym = j && Array.isArray(j.months) ? j.months.slice().sort().pop() : '';
    var cells = j && j.data && j.data[ym], areas = j && j.areas;
    if (!/^\d{4}-\d{2}$/.test(ym || '') || !Array.isArray(cells) || !Array.isArray(areas) || areas.length !== 9 || cells.length !== 9) return null;
    var rows = [];
    for (var i = 0; i < 9; i++) {
      var all = cells[i] && cells[i].c && cells[i].c['1111'], v = cells[i] && cells[i].cap;
      if (!Array.isArray(all) || !all.length || typeof v !== 'number') return null;
      for (var k = 0; k < all.length; k++) { if (typeof all[k] !== 'number') return null; v += all[k]; }
      v = Math.round(v);
      var ja = String(areas[i].ja || ''), nm = lg === 'en' ? String(areas[i].en || '') : (lg === 'zh' ? (ZH[ja] || ja) : ja);
      if (!(v > 0) || !nm) return null;
      rows.push([nm, v]);
    }
    return { ym: ym, rows: rows };
  }
  function draw(d) {
    var y = d.ym.slice(0, 4), m = Number(d.ym.slice(5)), max = Math.max.apply(null, d.rows.map(function (r) { return r[1]; }));
    var cap = document.createElement('p'); cap.className = 'tt-cap';
    cap.textContent = lg === 'en' ? EN_MON[m - 1] + ' ' + y + ': one month of revenue, by area'
      : lg === 'zh' ? y + '年' + m + '月 1个月的销售额（按分区）' : y + '年' + m + '月 1か月の売上（管区ごと）';
    var ol = document.createElement('ol'); ol.className = 'tt-bars';
    d.rows.forEach(function (r) {
      var li = document.createElement('li'), n = document.createElement('span'), t = document.createElement('span'), b = document.createElement('i'), a = document.createElement('b');
      n.className = 'tt-n'; n.textContent = r[0];
      t.className = 'tt-t'; t.setAttribute('aria-hidden', 'true'); b.style.width = (r[1] / max * 100).toFixed(1) + '%'; t.appendChild(b);
      a.textContent = amount(r[1]);
      if (r[1] === max) li.className = 'is-max';
      li.appendChild(n); li.appendChild(t); li.appendChild(a); ol.appendChild(li);
    });
    box.insertBefore(ol, box.firstChild); box.insertBefore(cap, ol);
    box.hidden = false;
  }
  var began = false;
  function go() {
    if (began) return; began = true;
    fetch('/research/earnings/data.json', { credentials: 'omit' }).then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) { var d = read(j); if (d) draw(d); }).catch(function () { /* 棒が無くても、入口はそのまま使える */ });
  }
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); go(); } }, { rootMargin: '700px 0px' });
    io.observe(document.getElementById('top-tools'));
  } else go();
})();
