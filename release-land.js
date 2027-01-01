/* ---------------------------------------------------------------
   リリースから来た人を、題の話の章へ着ける・コラムの終わりを短くする（2027-01-01）
   読む所: header.js の 7k（住所に utm_campaign=prtimes-… がある時と、コラムの頁の全部〔日・英・中〕）。
           頁の HTML は変えない＝この1本が無くても、頁は今までどおり読める。

   なぜ: PR TIMES から読み物に着いた人のうち、読み終わるのは4割・マーケットへ進むのは1割（2026-12-15〜31）。
         題の話は頁の 4〜45 画面下にあるのに、着くのは頁の頭だった。海外の頁は携帯で 78 画面あり、読み終わった所まで届かない。
   すること
     1. 着く所: 本の名前（utm_campaign）→ 章の id の表（LAND）を引き、その章へ寄せて、上に1行「プレスリリースの話は、この章にあります」を出す。
        住所に # が付いていれば # が先（これから予約する本は、リンクそのものに章の # が付く＝表に足さなくてよい）。
        表は、まだ出していない本の名前を公開の置き場に書かないよう、名前を短い番号（h32）にして持つ。章の id の後ろの + は「その後ろで畳んである説明を開いて、そこへ着く」。
     2. 章ごとに開く: 長い頁（CHAPTERED）は、章を「押すと開く」札にする（見た目は theme.css の details.tp-fold と同じ）。
        はじめに開いているのは、1章めと着いた章。目次と図への # は、当たる章を開いてから動く。「全部の章を開く」も置く。印刷では全部開く。
     3. 終わりを短く（コラムの全部）: 「数字の扱い」「出典」は頭だけを見せ、残りは押すと出る。
        携帯でコラムを読み終わる人は14%だけ（2026-12-03〜30）。本文の後ろに、数え方と出典が2〜20画面つづいていた。
        そこへの # と、中の物への # は、開いてから動く。中に畳みや番号（id）のある頁（COLUMN 56）の「数字の扱い」は、そのまま。
        取引所（EPRX）の出典の行（data-eprx-credit）と、免責の区画（eprx-terms）は、いつも見えるまま。
   宣伝は入れない（案内は今までどおり、中身を全部読み終えた後ろだけ）。
   GA4: release_land（placement=着いた章）・chapter_open（placement=開いた章・numbers・sources）
   試験: node scripts/selftest_release_land.mjs
   戻し方: header.js の 7k を外す（この1本は残っていてもよい）
   --------------------------------------------------------------- */
(function () {
  'use strict';
  if (window.SCIX_LAND) return;
  var LAND = {
    '17ktmnt': 's2', 'vtw6ch': 's4', 'lrpjtv': 's6', '1fs2p5u': 's5', '1r0nk15': 's16-1', 'mz74d1': 's4', '1x2ot5q': 'start-2027',
    '33k37n': 's5', '1byrwu': 's3', '1f7fvr7': 's4', '1heh9yp': 'where+', '1iy8bfc': 's6', '10gz5m2': 's2', '1jzbcys': 's3',
    '1w7mov1': 's3', 'aese2': 's3', '144uebr': 's6', '8fet3i': 'grid-months-area', '8dioco': 's15-1', '1y4zz9w': 's6', 'ecxa2a': 's3',
    '1ns91eg': 's7', '1b452ea': 's3', '3gvmss': 's4', '4dcp6f': 's5', 'eytlr8': 's6', 'dslre0': 's4', '11vq3cy': 's4',
    'u8jch0': 's6'   // 試験の名前（prtimes-selftest）
  };
  var CHAPTERED = /^\/(?:en\/|zh-)?column-world-bess$/;
  var path = window.location.pathname.replace(/\/+$/, '').replace(/\.html$/, '') || '/';
  var lang = /^\/en(?:\/|$)/.test(path) ? 'en' : (/^\/zh(?:\/|-|$)/.test(path) ? 'zh' : 'ja');
  var T = {
    ja: { here: 'プレスリリースの話は、この章にあります。', top: 'ページのはじめから読む', all: '{n}の章を全部開く', src: '出典を全部見る（ほか{n}件）', num: '「数字の扱い」の続きを見る' },
    en: { here: 'This section covers the story in our press release.', top: 'Read from the top of the page', all: 'Open all {n} chapters', src: 'Show all sources ({n} more)', num: 'Show the rest of the notes on the figures' },
    zh: { here: '新闻稿的内容就在这一章。', top: '从页面开头阅读', all: '展开全部{n}章', src: '查看全部出处（另有{n}条）', num: '查看数字说明的其余部分' }
  }[lang];

  function h32(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); }
  function campaign() { var m = /[?&]utm_campaign=(prtimes-[a-z0-9_-]+)/i.exec(window.location.search); return m ? m[1].toLowerCase() : ''; }
  function hashId() { try { return decodeURIComponent(window.location.hash.slice(1)); } catch (err) { return ''; } }
  function ev(name, id) { if (typeof window.gtag === 'function') window.gtag('event', name, { page_path: path, placement: id }); }
  function el(tag, cls, text) { var x = document.createElement(tag); if (cls) x.className = cls; if (text) x.textContent = text; return x; }
  var more = [];   // 短くした所 [中身の箱, 見出し, 開く]
  // 当たる所をふさいでいる札と、短くした所を、外側まで全部開く
  function reveal(x) {
    for (var p = x; p; p = p.parentElement) if (p.tagName === 'DETAILS' && !p.open) p.open = true;
    more.forEach(function (m) { if (m[1] === x || m[0].contains(x)) m[2](); });
  }

  function css() {
    var s = el('style');
    s.textContent = [
      '.rl-here{scroll-margin-top:124px;display:flex;flex-wrap:wrap;align-items:center;gap:2px 18px;margin:28px 0 12px;padding:8px 14px;border-left:5px solid #C2560A;border-radius:0 10px 10px 0;background:#FFF4EC;color:#0B1530;font-size:15px;font-weight:700;line-height:1.6}',
      '.rl-here a{display:inline-flex;align-items:center;min-height:36px;color:#1D4ED8;font-weight:700;text-decoration:underline;text-underline-offset:3px}',
      'html body details.rl-ch{margin:0 0 12px;scroll-margin-top:112px}',
      'html body details.rl-ch[open]{margin-bottom:34px}',
      'html body details.rl-ch>summary{cursor:pointer;list-style:none}',
      'html body details.rl-ch[open]>summary{margin-bottom:20px}',
      'html body details.rl-ch>summary h2{margin:0!important;padding:0!important;border:0!important;background:none!important;color:#0B1530!important;font-size:18px!important;font-weight:800!important;line-height:1.5!important;text-align:left}',
      'html body details.rl-ch>summary h2::before,html body details.rl-ch>summary h2::after{display:none!important;content:none!important}',
      '@media(max-width:600px){html body details.rl-ch>summary h2{font-size:16px!important}}',
      'html:lang(zh) body details.rl-ch>summary::after{content:"＋ 展开"}',
      'html:lang(zh) body details.rl-ch[open]>summary::after{content:"− 收起"}',
      '.rl-btn{display:flex;align-items:center;justify-content:center;width:100%;min-height:48px;box-sizing:border-box;margin:0 0 22px;padding:8px 16px;border:2px solid #7EA2EE;border-radius:12px;background:#fff;color:#1D4ED8;font-family:inherit;font-size:15px;font-weight:700;line-height:1.5;cursor:pointer}',
      '.rl-btn:hover{background:#EAF1FF}.rl-btn:focus-visible{outline:3px solid #C2560A;outline-offset:2px}.rl-btn[hidden]{display:none}',
      '.rl-clip{max-height:290px;overflow:hidden;margin:0 0 12px;-webkit-mask-image:linear-gradient(#000 calc(100% - 60px),transparent);mask-image:linear-gradient(#000 calc(100% - 60px),transparent)}',
      'ul.rl-few>li.rl-rest{display:none}',
      '@media print{.rl-clip{max-height:none;-webkit-mask-image:none;mask-image:none}.rl-btn,.rl-here{display:none}ul.rl-few>li.rl-rest{display:list-item}}'
    ].join('\n');
    document.head.appendChild(s);
  }

  // ---- 2. 章ごとに開く ----
  function chapters(body) {
    var hs = Array.prototype.filter.call(body.children, function (x) { return x.tagName === 'H2' && /^s\d+$/.test(x.id); });
    if (hs.length < 6) return 0;
    var ds = hs.map(function (h, i) {
      var d = el('details', 'tp-fold rl-ch'), s = el('summary'), n = h.nextSibling, next;
      body.insertBefore(d, h); s.appendChild(h); d.appendChild(s);
      while (n && !(n.nodeType === 1 && n.tagName === 'H2')) { next = n.nextSibling; d.appendChild(n); n = next; }
      d.open = i === 0;
      s.addEventListener('click', function () { if (!d.open) ev('chapter_open', h.id); });
      return d;
    });
    var b = el('button', 'rl-btn rl-all', T.all.replace('{n}', ds.length)); b.type = 'button';
    b.addEventListener('click', function () { ds.forEach(function (d) { d.open = true; }); b.hidden = true; ev('chapter_open', 'all'); });
    body.insertBefore(b, ds[0]);
    window.addEventListener('beforeprint', function () { ds.forEach(function (d) { d.open = true; }); });
    return ds.length;
  }

  // ---- 3. 終わりを短く ----
  function shorten() {
    function put(box, head, name, label, open) {
      var b = el('button', 'rl-btn', label); b.type = 'button'; box.parentNode.insertBefore(b, box.nextSibling);
      function go() { open(); b.hidden = true; }
      b.addEventListener('click', function () { go(); ev('chapter_open', name); });
      more.push([box, head, go]);
    }
    var hn = document.getElementById('numbers'), n, next, box;
    if (hn && hn.tagName === 'H2') {
      box = el('div', 'rl-clip'); n = hn.nextSibling;
      hn.parentNode.insertBefore(box, n);
      while (n && !(n.nodeType === 1 && /^(H2|NAV|ASIDE|SECTION|FOOTER)$/.test(n.tagName))) { next = n.nextSibling; box.appendChild(n); n = next; }
      if (box.scrollHeight < 480 || box.querySelector('[data-eprx-credit],details,[id]')) box.className = '';
      else put(box, hn, 'numbers', T.num, function () { box.className = ''; });
    }
    Array.prototype.forEach.call(document.querySelectorAll('ul.source-list'), function (ul) {
      var rest = Array.prototype.filter.call(ul.children, function (li, i) { return li.tagName === 'LI' && i > 2 && !li.hasAttribute('data-eprx-credit'); });
      if (rest.length < 3) return;
      rest.forEach(function (li) { li.classList.add('rl-rest'); });
      ul.classList.add('rl-few');
      put(ul, document.getElementById('sources'), 'sources', T.src.replace('{n}', rest.length), function () { ul.classList.remove('rl-few'); });
    });
  }

  // ---- 1. 着く所 ----
  // 読む人が自分で動かし始めたか（頁の字が全部届く前から見る）
  var moved = false;
  ['wheel', 'touchstart', 'keydown', 'pointerdown'].forEach(function (k) { window.addEventListener(k, function () { moved = true; }, { passive: true, capture: true, once: true }); });
  function land(id, scroll) {
    var t = document.getElementById(id.replace(/\+$/, '')), f; if (!t) return;
    if (/\+$/.test(id)) {
      f = Array.prototype.filter.call(document.querySelectorAll('details'), function (d) { return !d.closest('figure') && (t.compareDocumentPosition(d) & Node.DOCUMENT_POSITION_FOLLOWING); })[0];   // 図の中の「数の出し方」の畳みは数えない
      if (f) t = f;
    }
    reveal(t);
    var s = t.closest('summary'), at = s ? s.parentElement : t, hd = /^(SECTION|DIV|ARTICLE)$/.test(t.tagName) && t.querySelector('h2,h3');
    if (hd) at = hd.parentElement.firstElementChild;   // 段ごとの箱（/market-data など）は、箱の中の見出しの並びの頭に入れる（画面の端まで広がらない）
    var line = el('p', 'rl-here'), a = el('a', '', T.top);
    a.href = '#'; line.appendChild(el('span', '', T.here)); line.appendChild(a);
    a.addEventListener('click', function (e) { e.preventDefault(); window.scrollTo(0, 0); });
    at.parentNode.insertBefore(line, at);
    ev('release_land', id);
    if (!scroll || moved) return;
    var last = -1;
    function go(force) {
      if (moved || (!force && Math.abs(window.scrollY - last) > 2)) return;   // 読む人が動かした後は、動かさない
      line.scrollIntoView({ block: 'start', behavior: 'instant' }); last = window.scrollY;
    }
    // 後から入る絵や字の分のずれと、ブラウザが自分で # へ寄せた分を直す
    function settle() { go(true); setTimeout(function () { go(true); }, 150); setTimeout(function () { go(false); }, 600); }
    go(true);
    if (document.readyState !== 'complete') window.addEventListener('load', settle); else settle();
  }

  function run() {
    var camp = campaign(), long = CHAPTERED.test(path), hash = hashId(), to = LAND[h32(camp)] || '', id = hash || to, body = document.querySelector('.article-body'), t;
    if (!camp && !/^\/(?:en\/|zh-)?column-/.test(path)) return;
    css();
    if (long && body) chapters(body);
    shorten();
    var nav = window.performance && performance.getEntriesByType ? performance.getEntriesByType('navigation')[0] : null, fresh = !nav || nav.type === 'navigate' || nav.type === 'prerender';
    function at(x) { reveal(x); if (long) x.scrollIntoView({ block: 'start', behavior: 'instant' }); }
    if (camp && id && (id === to || /^s\d/.test(id))) land(id, fresh);
    else if (hash && (t = document.getElementById(hash))) { if (fresh) at(t); else reveal(t); }
    // 目次と、図・出典への # は、当たる所を開いてから動く
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a[href^="#"]'), x = a && a.getAttribute('href').length > 1 && document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));
      if (x) reveal(x);
    }, true);
    window.addEventListener('hashchange', function () { var x = document.getElementById(hashId()); if (x) at(x); });
  }
  window.SCIX_LAND = { h32: h32, land: LAND };   // 確かめ用（試験が読む）
  function start() { try { run(); } catch (err) { /* 失敗しても頁はそのまま */ } }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
