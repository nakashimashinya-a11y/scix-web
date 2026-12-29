/* 売上ラボ ①「どこで、いくら？」の動き（2026-12-27）。/column-bess-earnings（日英中）が使う。
   絵は scripts/sim_earn.py の tool() が、最新の月・いちばん多い管区・全部の市場で焼いてある。ここは data.json を後から読み、選んだ物で書き直すだけ。
   数の式と形は sim_earn.py と同じ（calc・lead・rank・cols・mix）。足した後に四捨五入する（先に丸めて足さない）。
   選ぶ物: 管区（地図）・月（棒か ◀ ▶）・市場（3つの札か、細かく選ぶ）・充電しながらの待機・料金を引いた後の額。 */
(function () {
  'use strict';
  var COL = ['#257de0', '#00b894', '#f47230', '#4a4a4a', '#0E7490'];
  var PRE = ['11111', '10010', '00010'];
  var A = { ja: ['北海道', '東北', '東京', '中部', '北陸', '関西', '中国', '四国', '九州'], zh: ['北海道', '东北', '东京', '中部', '北陆', '关西', '中国', '四国', '九州'],
    en: ['Hokkaido', 'Tohoku', 'Tokyo', 'Chubu', 'Hokuriku', 'Kansai', 'Chugoku', 'Shikoku', 'Kyushu'] };
  var MN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var ORD = ['1st', '2nd', '3rd', '4th', '5th', '6th', '7th', '8th', '9th'];
  function rnd(v) { return Math.floor(v + 0.5); }
  function comma(n) { return String(n).replace(/\B(?=(\d{3})+$)/g, ','); }
  function fill(t, o) { return t.replace(/\{(\w+)\}/g, function (_, k) { return o[k]; }); }
  function works(m) { return m.charAt(3) === '1' && m.slice(0, 3) !== '000'; }      // 充電しながらの待機が効くのは、卸と待機の両方がある時だけ

  function start(root) {
    var lang = root.getAttribute('data-lang'), T = JSON.parse(root.querySelector('.sim-text').textContent), names = A[lang];
    // 部品が1つ無いだけで道具ごと止まらないように、無い部品は頁に出ない空の札で受ける
    var $ = function (s) { return root.querySelector(s) || document.createElement('button'); }, $$ = function (s) { return Array.prototype.slice.call(root.querySelectorAll(s)); };
    var D = null, st = null, open = -1, top = 1, two = $('.sim-two');
    function money(v) { var n = rnd(v), s = n < 0 ? '−' : ''; n = Math.abs(n); return s + (lang === 'en' ? '¥' + (n / 100).toFixed(2) + 'M' : comma(n) + (lang === 'ja' ? '万円' : '万日元')); }
    function ymL(ym) { var y = ym.slice(0, 4), m = +ym.slice(5); return lang === 'en' ? MN[m - 1] + ' ' + y : y + '年' + m + '月'; }
    function calc(r) {
      var key = st.m.slice(0, 4), cap = st.m.charAt(4) === '1', no = !st.ng && works(st.m);
      if (st.view) return { s: null, t: (no ? r.net_ng0 : r.net)[key] + (cap ? r.cap_net : 0) };
      var s = (key === '0000' ? [0, 0, 0, 0] : (no ? r.combos_ng0 : r.c)[key]).concat(cap ? r.cap : 0);
      return { s: s, t: s[0] + s[1] + s[2] + s[3] + s[4] };
    }
    function full(r) { return r.c['1111'].reduce(function (a, b) { return a + b; }, 0) + r.cap; }      // 全部の市場・売上
    function part() { return st.m !== PRE[0] || (!st.ng && works(st.m)); }
    // 全部の市場でない時だけ: 全部の市場に出した時との差（見る額は同じ物どうし）
    function gap(v) {
      if (!part()) return '';
      var r = D.data[st.ym][open], g = rnd(st.view ? r.net['1111'] + r.cap_net : full(r)) - rnd(v);
      return '<b class="df' + (g > 0 ? '' : g ? ' up' : ' eq') + '">' + (g ? fill(g > 0 ? T.less : T.more_v, { v: money(Math.abs(g)) }) : T.same) + '</b> ';
    }
    function order(v) { return v.map(function (_, i) { return i; }).sort(function (a, b) { return v[b] - v[a] || a - b; }); }
    // 1位と2位の差が1%より小さい時は「ほぼ並ぶ」（sim_earn.py の lead() と同じ決まり）
    function lead(v) {
      var o = order(v), top = v[o[0]];
      if (rnd(top) < 10 || (top - v[o[1]]) / top >= 0.01) return null;
      var g = o.filter(function (i) { return v[i] >= top * 0.95; });
      return g.length > 5 ? o.filter(function (i) { return v[i] >= top * 0.99; }) : g;
    }
    function rank(v, i) {
      var g = lead(v), k = order(v).indexOf(i), t = k ? fill(T.r_n, { n: lang === 'en' ? ORD[k] : k + 1 }) : T.r_1, a;
      if (!g || g.indexOf(i) < 0) return t;
      a = g.filter(function (j) { return j !== i; }).map(function (j) { return names[j]; });      // ほぼ並ぶ時は、並ぶ相手を名前で添える
      return t + fill(T.r_tie, { a: a.slice(0, -1).join(T.sep) + (a.length > 1 ? T.sep2 : '') + a[a.length - 1] });
    }
    function vals() { return D.data[st.ym].map(function (r) { return calc(r).t; }); }
    function draw() {
      var none = st.m === '00000', w = works(st.m), p = PRE.indexOf(st.m);
      $$('[data-seg="preset"] button').forEach(function (b, k) { b.setAttribute('aria-pressed', k === p && (st.ng || !w) ? 'true' : 'false'); });
      $$('.sim-tg.mk').forEach(function (b, k) { b.setAttribute('aria-checked', st.m.charAt(k) === '1' ? 'true' : 'false'); });
      var ng = $('.sim-tg.ng'); ng.setAttribute('aria-checked', w && st.ng ? 'true' : 'false'); ng.disabled = !w; ng.title = w ? '' : T.ng_why;
      $('.sim-tg.net').setAttribute('aria-checked', st.view ? 'true' : 'false');
      two.hidden = none; $('.sim-foot .t').textContent = st.view ? T.foot_net : T.foot;
      if (none) { $('.sim-a1').textContent = T.none; $('.sim-sr').textContent = ''; return; }
      var v = vals(), hi = Math.max.apply(null, D.data[st.ym].map(full)), C0 = [249, 227, 240], C1 = [176, 36, 126];
      window.SIM.at = st.ym; window.SIM.links();      // 「毎日」「30分ごと」のリンクは、いま見えている月へ
      $('.sim-dayl span').textContent = fill(T.day, { m: +st.ym.slice(5), MM: MN[+st.ym.slice(5) - 1] });
      $('.sim-a1').innerHTML = '<b class="n">' + names[open] + '</b> <strong>' + fill(T.v, { v: money(v[open]) }) + '</strong> ' + gap(v[open]) + '<span class="w">' +
        fill(T.when, { m: ymL(st.ym), r: st.view ? fill(T.when, { m: T.net, r: rank(v, open) }) : rank(v, open) }) + '</span>';
      $('.sim-late').textContent = st.late ? fill(T.late, { m: ymL(st.late) }) : ''; $('.sim-late').hidden = !st.late;
      $$('.sim-a').forEach(function (g) {
        var k = +g.getAttribute('data-i'), t = Math.max(0, Math.min(1, v[k] / hi));      // 濃い端＝この月の「全部の市場・売上」のいちばん多い管区・薄い端＝0（市場を減らすと地図が薄くなる）
        g.setAttribute('fill', 'rgb(' + C0.map(function (c, j) { return rnd(c + (C1[j] - c) * t); }).join(',') + ')');
        g.classList.toggle('on', k === open); g.setAttribute('aria-pressed', k === open ? 'true' : 'false');
      });
      $$('.sim-l').forEach(function (g) { var x = g.querySelector('.v'); if (x) x.textContent = money(v[+g.getAttribute('data-i')]); });
      $('.sim-sr').textContent = fill(T.aria, { m: ymL(st.ym), vals: names.map(function (n, k) { return n + ' ' + money(v[k]); }).join(lang === 'en' ? '; ' : '、') });
      bars();
    }
    // 毎月の棒の目盛りの上の端（sim_earn.py の axis() と同じ）: 何を選んでも動かない
    function axis() {
      var big = 0, k = 0, S = [100, 200, 500, 1000, 2000, 5000, 10000, 20000], m;
      for (m in D.data) D.data[m].forEach(function (r) { big = Math.max(big, full(r)); });
      while (k < S.length - 1 && big / S[k] > 4) k++;
      return S[k] * Math.ceil(big / S[k]);
    }
    // 選んだ月の中身: 選んだ市場ごとの額（色の見本も兼ねる）。0の市場が在る時だけ、訳を1行（sim_earn.py の mix() と同じ）
    function mix(x) {
      if (!x.s) return '';
      var zero = false, one = st.m.replace(/0/g, '').length < 2, h = '<b>' + fill(T.mix, { m: ymL(st.ym) }) + '</b>';
      x.s.forEach(function (y, k) {
        if (st.m.charAt(k) !== '1') return;
        var z = !rnd(y); zero = zero || z;
        h += '<span' + (z ? ' class="z"' : '') + '><i style="background:' + COL[k] + '"></i>' + T.mk[k] + (one ? '' : ' <em>' + (z ? T.nil : money(y)) + '</em>') + '</span>';      // 1つだけの時は、上の額と同じなので書かない
      });
      return h + (zero && !one ? '<small>' + T.zero + '</small>' : '');
    }
    // 毎月の棒: いつも12か月（選んだ月が直近12か月の中なら直近12か月・前なら選んだ月までの12か月・数のある初めの月に近い時は初めの12か月）。焼いてある同じ棒の高さだけを替える（動いて見える）
    function bars() {
      var n = D.months.length, mi = D.months.indexOf(st.ym), from = mi >= n - 12 ? n - 12 : Math.max(0, mi - 11), ms = D.months.slice(from, from + 12), li = $$('.sim-cols li');
      var X = ms.map(function (m) { return calc(D.data[m][open]); }), V = X.map(function (x) { return x.t; }), z = top * 0.01, show = [], grey = part() || st.view;
      function pc(v) { return (v / (top * 1.01) * 100).toFixed(2) + '%'; }
      [ms.indexOf(st.ym), V.indexOf(Math.max.apply(null, V)), V.indexOf(Math.min.apply(null, V)), V.length - 1].forEach(function (k) {
        if (!show.some(function (q) { return Math.abs(q - k) < 2; })) show.push(k);      // 狭い画面で額の字を出す月
      });
      $('.sim-ym').value = st.ym; $('.sim-prev').disabled = mi <= 0; $('.sim-next').disabled = mi >= n - 1;
      $('.c2 .t').textContent = fill(st.view ? T.bars_net : T.bars_h, { a: names[open] });
      $('.sim-cols').classList.toggle('part', !!grey);
      X.forEach(function (x, k) {
        var pos = z, neg = z, e = li[k], b = e.firstElementChild, box = b.querySelectorAll('.p i'), m = +ms[k].slice(5), a = Math.abs(rnd(x.t)), on = ms[k] === st.ym, f = full(D.data[ms[k]][open]);
        e.querySelector('u').style.height = pc(f);
        (x.s ? x.s.concat(0) : [0, 0, 0, 0, 0, x.t]).forEach(function (y, j) {
          if (Math.abs(rnd(y)) < 1) y = 0;
          neg -= Math.max(0, -y); box[j].style.bottom = pc(y >= 0 ? pos : neg); box[j].style.height = pc(Math.abs(y)); pos += Math.max(0, y);
        });
        e.className = [on ? 'on' : '', show.indexOf(k) >= 0 ? 'k' : '', m === 1 ? 'j' : ''].filter(Boolean).join(' ');
        b.setAttribute('data-ym', ms[k]); b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.setAttribute('aria-label', ymL(ms[k]) + ' ' + money(x.t));
        f += z; b.querySelector('b').style.bottom = pc(grey && f > pos && f - pos < top * 0.1 ? f : pos);      // 額の字は棒のすぐ上。点線の枠との差が小さい時は、枠を隠さないように枠の上
        b.querySelector('b').textContent = (rnd(x.t) < 0 ? '−' : '') + (lang === 'en' ? (a / 100).toFixed(1) : comma(a));
        b.querySelector('em').innerHTML = lang === 'en' ? MN[m - 1].slice(0, 3) : m + '<span>月</span>';
        b.querySelector('small').textContent = k === 0 || m === 1 ? ms[k].slice(0, 4) : '';
      });
      $('.sim-keys').innerHTML = mix(X[ms.indexOf(st.ym)]) + (grey ? '<span><i class="gr"></i>' + (st.view ? T.g_net : T.g_all) + '</span>' : '');
    }
    function url() {      // m はいつも書く（受け取った人の、前の選び方と混ざらない）
      return location.origin + location.pathname + '?ym=' + st.ym + '&area=' + window.SIM.AREAS[open] + '&m=' + st.m + (st.ng ? '' : '&ng=0') + (st.view ? '&v=net' : '');
    }
    // 選んだ物は、この訪問の間 覚える（行き先を行き来しても同じ画面）。住所の字も同じにする（写せばそのまま渡せる）
    function keep() { window.SIM.keep({ m: st.m === '11111' ? '' : st.m, ng: st.ng ? '' : '0', v: st.view ? 'net' : '' }); }
    function set(o) {
      if ('open' in o) { open = o.open; window.SIM.set({ area: open }); }
      if (o.ym) { st.late = ''; st.ym = o.ym; window.SIM.set({ ym: o.ym }); }
      if (o.m) st.m = o.m;
      if ('ng' in o) st.ng = o.ng;
      if ('view' in o) st.view = o.view;
      keep(); draw();
      try { history.replaceState(null, '', url() + location.hash); } catch (e) { /* 住所を書けなくても画面はそのまま */ }
    }
    function bind() {
      $('.sim-prev').addEventListener('click', function () { var i = D.months.indexOf(st.ym); if (i > 0) set({ ym: D.months[i - 1] }); });
      $('.sim-next').addEventListener('click', function () { var i = D.months.indexOf(st.ym); if (i < D.months.length - 1) set({ ym: D.months[i + 1] }); });
      $('.sim-ym').addEventListener('change', function () { if (D.months.indexOf(this.value) >= 0) set({ ym: this.value }); });
      $('.sim-ch').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) set({ m: PRE[+b.getAttribute('data-v')], ng: true }); });
      $$('.sim-tg.mk').forEach(function (b, k) { b.addEventListener('click', function () { var m = st.m.split(''); m[k] = m[k] === '1' ? '0' : '1'; set({ m: m.join('') }); }); });
      $('.sim-tg.ng').addEventListener('click', function () { set({ ng: !st.ng }); });
      $('.sim-tg.net').addEventListener('click', function () { set({ view: st.view ? 0 : 1 }); });
      var map = $('.sim-map'), at = function (e) { var g = e.target.closest('[data-i]'); return g ? +g.getAttribute('data-i') : -1; };
      map.addEventListener('click', function (e) { var i = at(e); if (i >= 0) set({ open: i }); });
      map.addEventListener('keydown', function (e) { if (e.key !== 'Enter' && e.key !== ' ') return; var g = e.target.closest('.sim-a'); if (g) { e.preventDefault(); g.dispatchEvent(new MouseEvent('click', { bubbles: true })); } });
      $('.sim-cols').addEventListener('click', function (e) {
        var b = e.target.closest('button[data-ym]');
        if (!b) return;
        var ym = b.getAttribute('data-ym'); set({ ym: ym }); var nb = root.querySelector('button[data-ym="' + ym + '"]'); if (nb) nb.focus();
      });
    }
    function param(n) { var m = String(location.search).match(new RegExp('[?&]' + n + '=([^&#]*)')); return m ? m[1] : ''; }
    function go(j) {
      D = j; top = axis(); st = { ym: D.months[D.months.length - 1], m: '11111', ng: true, view: 0 };
      var s = window.SIM.get();
      if (s.ym && D.months.indexOf(s.ym) >= 0) st.ym = s.ym; else if (s.ym > st.ym) st.late = s.ym;      // まだ月の途中（毎日・30分ごとだけ在る月）から来た時は、いちばん新しい月を出して、訳を1句
      // 住所に印が在れば住所だけ・無ければ、この訪問で前に選んだ物
      var o = /^[01]{5}$/.test(param('m')) || param('ng') || param('v') ? { m: param('m'), ng: param('ng'), v: param('v') } : window.SIM.kept();
      if (/^[01]{5}$/.test(o.m)) st.m = o.m;
      if (o.ng === '0') st.ng = false;
      if (o.v === 'net') st.view = 1;
      open = s.area >= 0 ? s.area : order(vals())[0];      // 管区をまだ選んでいない時は、いまの選び方でいちばん多い管区
      keep(); bind(); draw();
      if (PRE.indexOf(st.m) < 0 || (!st.ng && works(st.m))) $('.pk-more').open = true;      // 3つの選び方と違う組で開いた時は、細かく選ぶ所を開いて見せる
      root.setAttribute('data-ready', '1');
      root.__sim = { state: function () { return { ym: st.ym, m: st.m, ng: st.ng, view: st.view, open: open, v3: true }; }, url: url };
    }
    fetch(root.getAttribute('data-src')).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(go)
      .catch(function (e) { root.classList.add('sim-off'); root.setAttribute('data-ready', '0'); if (window.console) console.warn('sim-earn: ' + T.err, e); });
  }
  document.querySelectorAll('[data-sim-tool]').forEach(start);
})();
