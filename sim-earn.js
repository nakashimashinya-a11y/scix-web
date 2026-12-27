/* 売上ラボ ①「試算する」の動き（2026-12-27）。/column-bess-earnings（日英中）が使う。
   絵の骨は scripts/sim_earn.py の tool() が最新の月で焼いてある。ここは data.json を後から読み、選んだ物で書き直すだけ。
   数の式は sim_earn.py の calc() と同じ（受け渡しの形は版3: c・cap・combos_ng0・net・net_ng0・cap_net。版2 の時はネガポジと手元の切り替えを出さない）。
   足した後に四捨五入する（先に丸めて足さない）。引き出し（スマホ）の開け閉めは /sim.js。 */
(function () {
  'use strict';
  var COL = ['#257de0', '#00b894', '#f47230', '#4a4a4a', '#0E7490'], NET = '#B0247E';
  var PRE = ['11111', '10010', '00010'];
  var A = { ja: ['北海道', '東北', '東京', '中部', '北陸', '関西', '中国', '四国', '九州'], zh: ['北海道', '东北', '东京', '中部', '北陆', '关西', '中国', '四国', '九州'],
    en: ['Hokkaido', 'Tohoku', 'Tokyo', 'Chubu', 'Hokuriku', 'Kansai', 'Chugoku', 'Shikoku', 'Kyushu'] };
  var MN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var LINKS = ['-areas', '-day', '-sources'];
  function rnd(v) { return Math.floor(v + 0.5); }
  function comma(n) { return String(n).replace(/\B(?=(\d{3})+$)/g, ','); }

  function start(root) {
    var lang = root.getAttribute('data-lang'), T = JSON.parse(root.querySelector('.sim-text').textContent), names = A[lang], base = root.getAttribute('data-base');
    // 部品が1つ無いだけで操作盤ごと消えないように、無い部品は頁に出ない空の札で受ける（部品だけ新しく頁が古い時も動く）
    var q1 = function (el, s) { return el.querySelector(s) || document.createElement('button'); };
    var $ = function (s) { return q1(root, s); }, $$ = function (s) { return Array.prototype.slice.call(root.querySelectorAll(s)); };
    var D = null, v3 = false, st = null, open = -1, prev = null;
    var sel = $('.sim-ym'), sws = $$('.sim-sw'), rows = $$('.sim-row'), det = $('.sim-detail');
    function money(v) { var n = rnd(v), s = n < 0 ? '−' : ''; n = Math.abs(n); return s + (lang === 'en' ? '¥' + (n / 100).toFixed(2) + 'M' : comma(n) + (lang === 'ja' ? '万円' : '万日元')); }
    function ymL(ym) { var y = ym.slice(0, 4), m = +ym.slice(5); return lang === 'en' ? MN[m - 1] + ' ' + y : y + '年' + m + '月'; }
    function fill(t, o) { return t.replace(/\{(\w)\}/g, function (_, k) { return o[k]; }); }
    function works(m) { return m.charAt(3) === '1' && m.slice(0, 3) !== '000'; }
    // m＝5桁（一次・複合・二次三次・卸・容量）
    function calc(r, m, ng, view) {
      var key = m.slice(0, 4), cap = m.charAt(4) === '1', no = !ng && works(m);
      if (view) return { s: null, t: (no ? r.net_ng0 : r.net)[key] + (cap ? r.cap_net : 0) };
      var s = key === '0000' ? [0, 0, 0, 0] : (no ? r.combos_ng0 : r.c)[key];
      s = s.concat(cap ? r.cap : 0);
      return { s: s, t: s[0] + s[1] + s[2] + s[3] + s[4] };
    }
    // 1位と2位の差が1%より小さい時は「ほぼ並ぶ」（sim_earn.py の lead() と同じ決まり）
    function lead(v) {
      var o = v.map(function (_, i) { return i; }).sort(function (a, b) { return v[b] - v[a] || a - b; }), top = v[o[0]];
      if (rnd(top) < 10 || (top - v[o[1]]) / top >= 0.01) return null;
      var g = o.filter(function (i) { return v[i] >= top * 0.95; });
      if (g.length > 5) g = o.filter(function (i) { return v[i] >= top * 0.99; });
      var a = g.reduce(function (s, i) { return s + v[i]; }, 0) / g.length, u = Math.pow(10, String(rnd(a)).length - 2);
      return { g: g, v: rnd(a / u) * u };
    }
    function joinN(n) { return n.length > 1 ? n.slice(0, -1).join(T.sep[0]) + T.sep[1] + n[n.length - 1] : n[0]; }
    function first() { return { ym: D.months[D.months.length - 1], m: '11111', ng: true, view: 0 }; }
    function isFirst() { var f = first(); return st.ym === f.ym && st.m === f.m && st.ng && !st.view; }
    function changed() { return st.m !== '11111' || (!st.ng && works(st.m)); }
    function nice(v) { var S = [50, 100, 200, 250, 500, 1000]; for (var i = 0; i < 6; i++) if (v / S[i] <= 5) return S[i] * Math.max(1, Math.ceil(v / S[i])); return 1000 * Math.ceil(v / 1000); }
    function press(name, i) { $$('[data-seg="' + name + '"] button').forEach(function (b, k) { b.setAttribute('aria-pressed', k === i ? 'true' : 'false'); }); }
    // 棒1本: 0より小さい切れは左へ伸ばす
    function bar(tr, x, lo, top, ref) {
      var P = function (v) { return (v - lo) / (top - lo) * 100; }, segs = tr.querySelectorAll('i.s'), list = x.s || [x.t, 0, 0, 0, 0], pos = 0, neg = 0;
      for (var k = 0; k < 5 && segs[k]; k++) {
        var v = list[k];
        if (lo === 0 && v < 0) v = 0;
        var a = v >= 0 ? pos : neg + v, b = v >= 0 ? pos + v : neg;
        if (v >= 0) pos = b; else neg = a;
        segs[k].style.left = P(a) + '%'; segs[k].style.width = Math.max(0, P(b) - P(a)) + '%'; segs[k].style.background = x.s ? COL[k] : NET;
      }
      var r = tr.querySelector('i.ref');
      if (r) { r.hidden = ref == null; if (ref != null) r.style.left = P(ref) + '%'; }
      tr.style.setProperty('--z', P(0) + '%');
      tr.classList.toggle('neg', lo < 0);
    }
    function draw() {
      var R = D.data[st.ym], none = st.m === '00000', i;
      sel.value = st.ym;
      var mi = D.months.indexOf(st.ym);
      $('.sim-prev').disabled = mi <= 0; $('.sim-next').disabled = mi >= D.months.length - 1;
      sws.forEach(function (b, k) { b.setAttribute('aria-checked', st.m.charAt(k) === '1' ? 'true' : 'false'); });
      press('preset', PRE.indexOf(st.m)); press('ng', st.ng ? 0 : 1); press('view', st.view);
      var w = works(st.m), gn = $('.sim-gn');
      gn.classList.toggle('dis', !w);
      gn.querySelectorAll('button').forEach(function (b) { b.disabled = !w; });
      q1(gn, '.sim-why').textContent = w ? T.ng_ok : T.ng_why;
      $('.sim-reset').disabled = isFirst();
      $('.sim-ws').hidden = st.m !== '00010';
      root.classList.toggle('none', none);
      $('.ft-t').textContent = st.view ? T.cap_net : T.cap; $('.ft-s').textContent = st.view ? T.sub_net : T.sub;
      var aEl = $('.sim-ans .a'), bEl = $('.sim-ans .b');
      if (none) { aEl.textContent = T.none; bEl.textContent = ''; $('.sim-ans .c').hidden = true; det.hidden = true; dockText(); return; }
      var X = R.map(function (r) { return calc(r, st.m, st.ng, st.view); }), all = R.map(function (r) { return calc(r, '11111', true, st.view).t; });
      var v = X.map(function (x) { return x.t; }), hi = 0, lo = 0, df = 0, ch = changed();
      for (i = 1; i < 9; i++) { if (v[i] > v[hi]) hi = i; if (v[i] < v[lo]) lo = i; }
      for (i = 0; i < 9; i++) df += (v[i] - all[i]) / 9;
      var g = lead(v);
      aEl.innerHTML = g ? fill(st.view ? T.ans_net_tie : T.ans_tie, { m: ymL(st.ym), a: joinN(g.g.map(function (k) { return names[k]; })), v: lang === 'en' ? '¥' + g.v / 100 + 'M' : money(g.v) })
        : fill(st.view ? T.ans_net : T.ans, { m: ymL(st.ym), a: names[hi], v: money(v[hi]) });
      bEl.textContent = !ch ? fill(T.low, { a: names[lo], v: money(v[lo]) }) : rnd(Math.abs(df)) === 0 ? T.same : fill(df < 0 ? T.less : T.more, { v: money(Math.abs(df)) });
      // 月だけを替えた時は、さっきの月との差も1行に（同じ選び方どうしの時だけ）
      var key = st.m + st.ng + st.view, av = v.reduce(function (a, b) { return a + b; }, 0) / 9;
      if (prev && prev.key === key && prev.ym !== st.ym && T.pv_up && rnd(Math.abs(av - prev.av))) {
        var e = document.createElement('em');
        e.textContent = (lang === 'en' ? ' ' : '') + fill(av > prev.av ? T.pv_up : T.pv_dn, { m: ymL(prev.ym), v: money(Math.abs(av - prev.av)) });
        bEl.appendChild(e);
      }
      if (prev && (prev.key !== key || prev.ym !== st.ym)) flash();
      if (!prev || prev.key !== key || prev.ym !== st.ym) prev = { key: key, ym: st.ym, av: av };
      // 市場を減らした形で「全部」より多い管区が在る時だけ、訳の1行を出す（次の日の値段は前もって分からない）。棒の右の「＋」と同じ数え方
      var up = st.m === '11111' ? [] : names.filter(function (_, k) { return rnd(v[k]) > rnd(all[k]); }), cEl = $('.sim-ans .c');
      cEl.hidden = !up.length || !T.few;
      if (!cEl.hidden) cEl.innerHTML = fill(T.few, { a: joinN(up) }) + ' <a target="_top" href="' + base + '-skill#s5">' + T.few_l + ' →</a>';
      dockText();
      // 目盛り: その月の「全部の市場」と今の選び方の、大きい方に合わせる（市場を切ると棒が縮んで見える）
      var top = nice(Math.max.apply(null, v.concat(all))), bot = Math.min.apply(null, v.concat(0)); bot = rnd(bot) < 0 ? -nice(-bot) : 0;
      rows.forEach(function (li, k) {
        bar(q1(li, '.tr'), X[k], bot, top, ch ? all[k] : null);
        q1(li, '.v').textContent = money(v[k]);
        var d = q1(li, '.d'), g = rnd(v[k]) - rnd(all[k]);
        d.textContent = !ch ? '' : (g > 0 ? '＋' : g < 0 ? '−' : '±') + money(Math.abs(g));
        d.className = 'd' + (ch && g ? (g > 0 ? ' up' : ' dn') : '');
        q1(li, 'button').setAttribute('aria-pressed', k === open ? 'true' : 'false');
        li.classList.toggle('on', k === open);
      });
      root.classList.toggle('diff', ch); $('.sim-ref').hidden = !ch;
      root.classList.toggle('net', !!st.view);
      $$('.sim-keys span').forEach(function (s, k) { s.classList.toggle('off', st.m.charAt(k) !== '1'); });
      var C0 = [249, 227, 240], C1 = [176, 36, 126];
      $$('.sim-a').forEach(function (g) {
        var k = +g.getAttribute('data-i'), t = v[hi] > v[lo] ? (v[k] - v[lo]) / (v[hi] - v[lo]) : 0;
        g.setAttribute('fill', 'rgb(' + C0.map(function (c, j) { return rnd(c + (C1[j] - c) * t); }).join(',') + ')');
        g.classList.toggle('on', k === open);
      });
      $$('.sim-l').forEach(function (g) { q1(g, '.v').textContent = money(v[+g.getAttribute('data-i')]); });
      $('.sim-sr').textContent = fill(T.aria.replace('{vals}', names.map(function (n, k) { return n + ' ' + money(v[k]); }).join(lang === 'en' ? '; ' : '、')), { m: ymL(st.ym) });
      detail();
    }
    // 替わった事が分かるように、答えの札を一瞬だけ濃くする（動きを減らす設定の時は動かない＝sim.css）
    function flash() { var a = $('.sim-ans'); a.classList.remove('chg'); void a.offsetWidth; a.classList.add('chg'); }
    // スマホの下の帯に出す、今の条件の1行
    function dockText() {
      var p = PRE.indexOf(st.m), on = T.mk.filter(function (_, k) { return st.m.charAt(k) === '1'; });
      var s = [ymL(st.ym), p >= 0 ? T.presets[p] : on.length ? on.join(lang === 'en' ? ' + ' : '＋') : T.none];
      if (!st.ng && works(st.m)) s.push(T.g_ng + (lang === 'en' ? ': ' : '：') + T.ng[1]);
      if (st.view) s.push(T.view[1]);
      if (window.SIM.dock) window.SIM.dock(s.join(lang === 'en' ? ' · ' : '・'));
    }
    // 毎月の棒グラフ（いつも出す）: 選んでいる管区の12か月（選んだ月が直近12か月の中なら直近12か月・前なら選んだ月までの12か月）
    function detail() {
      var n = D.months.length, mi = D.months.indexOf(st.ym), end = mi >= n - 12 ? n - 1 : mi, from = Math.max(0, end - 11), ms = D.months.slice(from, end + 1);
      var X = ms.map(function (m) { return calc(D.data[m][open], st.m, st.ng, st.view); }), sum = 0, top = 0, bot = 0;
      X.forEach(function (x) { sum += x.t; top = Math.max(top, x.t); bot = Math.min(bot, x.t); });
      top = nice(top || 1); bot = rnd(bot) < 0 ? -nice(-bot) : 0;
      var H = function (v) { return Math.max(0, v) / (top - bot) * 100; }, z = -bot / (top - bot) * 100;
      // 狭い画面で額の字を出す月（選んだ月・いちばん多い月・少ない月・直近の月。隣どうしは先の物だけ）
      var V = X.map(function (x) { return x.t; }), show = [];
      [ms.indexOf(st.ym), V.indexOf(Math.max.apply(null, V)), V.indexOf(Math.min.apply(null, V)), V.length - 1].forEach(function (k) {
        if (k >= 0 && !show.some(function (q) { return Math.abs(q - k) === 1; })) show.push(k);
      });
      var cols = X.map(function (x, k) {
        var L = x.s || [x.t, 0, 0, 0, 0], p = z, ng = z, h = '';
        for (var j = 0; j < 5; j++) {
          if (rnd(L[j]) >= 0) { h += '<i style="bottom:' + p + '%;height:' + H(L[j]) + '%;background:' + (x.s ? COL[j] : NET) + '"></i>'; p += H(L[j]); }
          else if (bot < 0) { ng -= H(-L[j]); h += '<i style="bottom:' + ng + '%;height:' + H(-L[j]) + '%;background:' + (x.s ? COL[j] : NET) + '"></i>'; }
        }
        var m = +ms[k].slice(5), y = ms[k].slice(0, 4), lab = lang === 'en' ? MN[m - 1].slice(0, 3) : m + '<span>月</span>';
        return '<li class="' + (ms[k] === st.ym ? 'on ' : '') + (show.indexOf(k) >= 0 ? 'k' : '') + '"><button type="button" data-ym="' + ms[k] + '" aria-label="' + ymL(ms[k]) + ' ' + money(x.t) + '"><b>' +
          (rnd(x.t) < 0 ? '−' : '') + (lang === 'en' ? (Math.abs(rnd(x.t)) / 100).toFixed(1) : comma(Math.abs(rnd(x.t)))) + '</b><span class="p">' + h + '</span><em>' + lab + '</em><small>' + (k === 0 || m === 1 ? y : '') + '</small></button></li>';
      }).join('');
      var big = Math.abs(rnd(sum)), oku = lang === 'en' ? money(sum) : (sum < 0 ? '−' : '') + (big >= 10000 ? Math.floor(big / 10000) + (lang === 'ja' ? '億' : '亿') : '') + comma(big % 10000) + (lang === 'ja' ? '万円' : '万日元');
      var q = '?area=' + window.SIM.AREAS[open] + '&ym=' + st.ym;
      det.innerHTML = '<div class="h"><p class="t">' + fill(st.view ? T.det_net : T.det, { a: names[open] }) + '<small>' + fill(T.det_s, { r: ymL(ms[0]) + (lang === 'en' ? ' to ' : '〜') + ymL(ms[ms.length - 1]) }) + '</small></p>' +
        '<p class="sum">' + (ms.length === 12 ? T.det_sum : fill(T.det_n, { n: ms.length })) + '<b>' + oku + '</b></p></div>' +
        '<ol class="sim-cols" style="--z:' + z + '%">' + cols + '</ol>' +
        (open === 7 && (st.m.charAt(1) === '1' || st.m.charAt(2) === '1') ? '<p class="sim-why">' + T.shikoku + '</p>' : '') + '<div class="go"><span>' + fill(T.go, { a: names[open] }) + '</span>' +
        LINKS.map(function (l, k) { return '<a class="sim-btn" target="_top" href="' + base + l + q + '">' + T.go_l[k] + ' →</a>'; }).join('') + '</div>';
      det.hidden = false;
    }
    // 選んだ物は、この訪問の間 覚える（札を行き来しても、どの入口から来ても、同じ画面になる）
    function keep() { window.SIM.keep({ m: st.m === '11111' ? '' : st.m, ng: st.ng ? '' : '0', v: st.view ? 'net' : '' }); }
    function set(o) { for (var k in o) st[k] = o[k]; if (o.ym) window.SIM.set({ ym: o.ym }); keep(); draw(); }
    // 管区をまだ選んでいない時の棒グラフ: いまの選び方で、いちばん多い管区
    function most() {
      var b = 0, v = D.data[st.ym].map(function (a) { return calc(a, st.m, st.ng, st.view).t; });
      v.forEach(function (x, k) { if (x > v[b]) b = k; });
      return b;
    }
    function pick(i, scroll) {
      open = i;
      window.SIM.set({ area: open });
      draw();
      if (scroll === true) {
        var r = det.getBoundingClientRect();
        if (r.top > innerHeight - 220) det.scrollIntoView({ block: 'nearest', behavior: window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' });
      }
    }
    function url() {
      var s = [];
      s.push('ym=' + st.ym);
      s.push('area=' + window.SIM.AREAS[open], 'm=' + st.m);      // m はいつも書く（受け取った人の覚えている選び方と混ざらない）
      if (!st.ng) s.push('ng=0');
      if (st.view) s.push('v=net');
      return location.origin + location.pathname + '?' + s.join('&') + '#' + root.id;
    }
    function bind() {
      sel.addEventListener('change', function () { set({ ym: sel.value }); });
      $('.sim-prev').addEventListener('click', function () { var i = D.months.indexOf(st.ym); if (i > 0) set({ ym: D.months[i - 1] }); });
      $('.sim-next').addEventListener('click', function () { var i = D.months.indexOf(st.ym); if (i < D.months.length - 1) set({ ym: D.months[i + 1] }); });
      sws.forEach(function (b, k) { b.addEventListener('click', function () { var m = st.m.split(''); m[k] = m[k] === '1' ? '0' : '1'; set({ m: m.join('') }); }); });
      $('.sim-bd').addEventListener('click', function (e) {
        var b = e.target.closest('[data-seg] button');
        if (!b || b.disabled) return;
        var n = b.parentNode.getAttribute('data-seg'), i = +b.getAttribute('data-v');
        set(n === 'preset' ? { m: PRE[i] } : n === 'ng' ? { ng: i === 0 } : { view: i });
      });
      $('.sim-reset').addEventListener('click', function () { st = first(); open = most(); prev = null; window.SIM.set({ ym: '', area: -1 }); keep(); draw(); flash(); $('.sim-prev').focus(); });
      // 市場の説明は、触れた（か、キーで選んだ）時に板の中の決まった1か所に出す
      var tip = $('.sim-tipl'), say = function (b) { var n = b && q1(b, '.n').textContent, t = b && q1(b, '.s').textContent; tip.textContent = b ? n + (lang === 'en' ? ': ' : '＝') + t : T.wait; };
      sws.forEach(function (b) {
        b.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') say(b); }); b.addEventListener('pointerleave', function () { say(null); });
        b.addEventListener('focus', function () { if (b.matches(':focus-visible')) say(b); }); b.addEventListener('blur', function () { say(null); });
      });
      $('.sim-copy').addEventListener('click', function () {
        var b = this, u = url(), done = function () { b.textContent = '✓ ' + T.copied; setTimeout(function () { b.textContent = T.cp || T.copy; }, 2200); };
        var old = function () { var t = document.createElement('textarea'); t.value = u; t.setAttribute('readonly', ''); t.style.cssText = 'position:fixed;top:0;opacity:0'; document.body.appendChild(t); t.select(); try { if (document.execCommand('copy')) done(); } catch (e) { /* 写せない時は字を替えない */ } t.remove(); b.focus(); };
        b.setAttribute('data-url', u);
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(u).then(done, old); else old();
      });
      rows.forEach(function (li, k) { q1(li, 'button').addEventListener('click', function () { pick(k, true); }); });
      $('.sim-map').addEventListener('click', function (e) { var g = e.target.closest('[data-i]'); if (g) pick(+g.getAttribute('data-i'), true); });
      det.addEventListener('click', function (e) {
        var b = e.target.closest('button[data-ym]');
        if (b) { var ym = b.getAttribute('data-ym'); set({ ym: ym }); var nb = det.querySelector('button[data-ym="' + ym + '"]'); if (nb) nb.focus(); }
      });
    }
    function param(n) { var m = String(location.search).match(new RegExp('[?&]' + n + '=([^&#]*)')); return m ? m[1] : ''; }
    function go(j) {
      D = j; v3 = (j.schema || 0) >= 3 && !!j.data[j.months[j.months.length - 1]][0].net;
      if (sel.options && sel.options.length !== D.months.length) sel.innerHTML = D.months.map(function (m) { var l = ymL(m); return '<option value="' + m + '">' + (lang === 'en' ? l.slice(0, 3) + l.slice(l.indexOf(' ')) : l) + '</option>'; }).join('');
      st = first();
      var s = window.SIM.get();
      if (s.ym && D.months.indexOf(s.ym) >= 0) st.ym = s.ym;
      // 住所に m が在れば住所だけ・無ければ、この訪問で前に選んだ物
      var o = /^[01]{5}$/.test(param('m')) || param('ng') || param('v') ? { m: param('m'), ng: param('ng'), v: param('v') } : window.SIM.kept();
      if (/^[01]{5}$/.test(o.m)) st.m = o.m;
      if (v3 && o.ng === '0') st.ng = false;
      if (v3 && o.v === 'net') st.view = 1;
      open = s.area >= 0 ? s.area : most(); keep();
      $('.sim-gn').hidden = $('.sim-gv').hidden = !v3; root.classList.toggle('v3', v3);
      bind(); draw();
      root.setAttribute('data-ready', '1');
      root.__sim = { state: function () { return { ym: st.ym, m: st.m, ng: st.ng, view: st.view, open: open, v3: v3 }; }, url: url };
    }
    root.classList.add('sim-js');
    fetch(root.getAttribute('data-src')).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(go)
      .catch(function (e) { root.classList.remove('sim-js'); root.classList.add('sim-off'); root.setAttribute('data-ready', '0'); if (window.console) console.warn('sim-earn: ' + T.err, e); });
  }
  document.querySelectorAll('[data-sim-tool]').forEach(start);
})();
