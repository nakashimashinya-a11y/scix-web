/* 売上シミュレーション ①「試算する」の動き（2026-12-27）。/column-bess-earnings（日英中）と /research/earnings（日英）で同じ物を使う。
   絵の骨は scripts/sim_earn.py の tool() が最新の月で焼いてある。ここは data.json を後から読み、選んだ物で書き直すだけ。
   数の式は sim_earn.py の calc() と同じ（受け渡しの形は版3: c・cap・combos_ng0・net・net_ng0・cap_net。版2 の時はネガポジと手元の切り替えを出さない）。
   足した後に四捨五入する（先に丸めて足さない）。 */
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
    var $ = function (s) { return root.querySelector(s); }, $$ = function (s) { return Array.prototype.slice.call(root.querySelectorAll(s)); };
    var D = null, v3 = false, st = null, open = -1;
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
    function first() { return { ym: D.months[D.months.length - 1], m: '11111', ng: true, view: 0 }; }
    function isFirst() { var f = first(); return st.ym === f.ym && st.m === f.m && st.ng && !st.view; }
    function changed() { return st.m !== '11111' || (!st.ng && works(st.m)); }
    function nice(v) { var S = [50, 100, 200, 250, 500, 1000]; for (var i = 0; i < 6; i++) if (v / S[i] <= 5) return S[i] * Math.max(1, Math.ceil(v / S[i])); return 1000 * Math.ceil(v / 1000); }
    function press(name, i) { $$('[data-seg="' + name + '"] button').forEach(function (b, k) { b.setAttribute('aria-pressed', k === i ? 'true' : 'false'); }); }
    // 棒1本: 0より小さい切れは左へ伸ばす
    function bar(tr, x, lo, top, ref) {
      var P = function (v) { return (v - lo) / (top - lo) * 100; }, segs = tr.querySelectorAll('i.s'), list = x.s || [x.t, 0, 0, 0, 0], pos = 0, neg = 0;
      for (var k = 0; k < 5; k++) {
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
      gn.querySelector('.sim-why').textContent = w ? T.ng_ok : T.ng_why;
      $('.sim-reset').disabled = isFirst();
      root.classList.toggle('none', none);
      $('.ft-t').textContent = st.view ? T.cap_net : T.cap; $('.ft-s').textContent = st.view ? T.sub_net : T.sub;
      var aEl = $('.sim-ans .a'), bEl = $('.sim-ans .b');
      var hEl = $('.sim-ans .h'), best = $('.sim-best');
      if (none) { aEl.textContent = T.none; bEl.textContent = ''; hEl.hidden = true; best.hidden = true; det.hidden = true; dockText(); return; }
      var X = R.map(function (r) { return calc(r, st.m, st.ng, st.view); }), all = R.map(function (r) { return calc(r, '11111', true, st.view).t; });
      var v = X.map(function (x) { return x.t; }), hi = 0, lo = 0, df = 0, ch = changed();
      for (i = 1; i < 9; i++) { if (v[i] > v[hi]) hi = i; if (v[i] < v[lo]) lo = i; }
      for (i = 0; i < 9; i++) df += (v[i] - all[i]) / 9;
      aEl.innerHTML = fill(st.view ? T.ans_net : T.ans, { m: ymL(st.ym), a: names[hi], v: money(v[hi]) });
      bEl.textContent = !ch ? fill(T.low, { a: names[lo], v: money(v[lo]) }) : rnd(Math.abs(df)) === 0 ? T.same : fill(df < 0 ? T.less : T.more, { v: money(Math.abs(df)) });
      // 「やらない」方が多い月・市場を減らした方が多い月だけ、訳を1行
      var ngOn = st.ng || !w ? null : mean(R, st.m, true) , hint = ngOn !== null && rnd(mean(R, st.m, false) - ngOn) > 0 ? T.h_ng : ch && rnd(df) > 0 ? T.h_mkt : '';
      hEl.textContent = hint; hEl.hidden = !hint;
      showBest(R, best);
      dockText();
      // 目盛り: その月の「全部の市場」と今の選び方の、大きい方に合わせる（市場を切ると棒が縮んで見える）
      var top = nice(Math.max.apply(null, v.concat(all))), bot = Math.min.apply(null, v.concat(0)); bot = rnd(bot) < 0 ? -nice(-bot) : 0;
      rows.forEach(function (li, k) {
        bar(li.querySelector('.tr'), X[k], bot, top, ch ? all[k] : null);
        li.querySelector('.v').textContent = money(v[k]);
        var d = li.querySelector('.d'), g = rnd(v[k]) - rnd(all[k]);
        d.textContent = !ch ? '' : (g > 0 ? '＋' : g < 0 ? '−' : '±') + money(Math.abs(g));
        d.className = 'd' + (ch && g ? (g > 0 ? ' up' : ' dn') : '');
        li.querySelector('button').setAttribute('aria-expanded', k === open ? 'true' : 'false');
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
      $$('.sim-l').forEach(function (g) { g.querySelector('.v').textContent = money(v[+g.getAttribute('data-i')]); });
      $('.sim-sr').textContent = fill(T.aria.replace('{vals}', names.map(function (n, k) { return n + ' ' + money(v[k]); }).join(lang === 'en' ? '; ' : '、')), { m: ymL(st.ym) });
      detail();
    }
    function mean(R, m, ng) { var t = 0; for (var i = 0; i < 9; i++) t += calc(R[i], m, ng, st.view).t / 9; return t; }
    function pname(m, ng) {
      var on = T.mk.filter(function (_, k) { return m.charAt(k) === '1'; });
      return (m === '11111' ? T.p_all : on.length === 1 ? fill(T.p_only, { x: on[0] }) : on.join(T.p_sep)) + (!ng && works(m) ? T.p_ng : '');
    }
    // その月に、いちばん多かった選び方（市場32通り×ネガポジ。管区を開いている時はその管区・いない時は9管区の平均）
    function showBest(R, el) {
      var b = null, i, m, g, t;
      if (!v3) { el.hidden = true; return; }
      for (i = 1; i < 32; i++) {
        m = ('0000' + i.toString(2)).slice(-5);
        for (g = 0; g < (works(m) ? 2 : 1); g++) {
          t = open >= 0 ? calc(R[open], m, !g, st.view).t : mean(R, m, !g);
          if (!b || t > b.t + 1e-9) b = { m: m, ng: !g, t: t };
        }
      }
      var who = open >= 0 ? names[open] : T.best_w, same = b.m === st.m && (b.ng === st.ng || !works(b.m));
      el.innerHTML = '<p>' + (same ? fill(T.best_on, { w: who }) : fill(T.best, { w: who, p: pname(b.m, b.ng), v: money(b.t) })) + '<small>' + T.best_n + '</small></p>' +
        (same ? '' : '<button type="button" class="sim-btn" data-m="' + b.m + '" data-ng="' + (b.ng ? 1 : 0) + '">' + T.best_b + '</button>');
      el.hidden = false;
    }
    // 狭い画面: 操作盤が見えていて答えが画面の外の時だけ、画面の下の帯に答えを出す（「相談する」の丸いボタンは帯の上へ上げる）
    var dock = $('.sim-dock');
    function dockText() { dock.querySelector('.x').innerHTML = '<b>' + $('.sim-ans .a').textContent + '</b><i>' + $('.sim-ans .b').textContent + '</i>'; }
    function dockTick() {
      var p = $('.sim-panel').getBoundingClientRect(), a = $('.sim-ans').getBoundingClientRect(), H = innerHeight;
      var on = innerWidth <= 700 && p.top < H - 120 && p.bottom > 60 && a.top > H - 60;
      if (dock.hidden === !on) return;
      dock.hidden = !on; document.documentElement.classList.toggle('sim-docked', on);
    }
    // 管区を押した時: その管区の12か月（選んだ月が直近12か月の中なら直近12か月・前なら選んだ月までの12か月）
    function detail() {
      if (open < 0) { det.hidden = true; return; }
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
        var m = +ms[k].slice(5), y = ms[k].slice(0, 4), lab = lang === 'en' ? MN[m - 1].slice(0, 3) : m + '月';
        return '<li class="' + (ms[k] === st.ym ? 'on ' : '') + (show.indexOf(k) >= 0 ? 'k' : '') + '"><button type="button" data-ym="' + ms[k] + '" aria-label="' + ymL(ms[k]) + ' ' + money(x.t) + '"><b>' +
          (rnd(x.t) < 0 ? '−' : '') + (lang === 'en' ? (Math.abs(rnd(x.t)) / 100).toFixed(1) : comma(Math.abs(rnd(x.t)))) + '</b><span class="p">' + h + '</span><em>' + lab + '</em><small>' + (k === 0 || m === 1 ? y : '') + '</small></button></li>';
      }).join('');
      var big = Math.abs(rnd(sum)), oku = lang === 'en' ? money(sum) : (sum < 0 ? '−' : '') + (big >= 10000 ? Math.floor(big / 10000) + (lang === 'ja' ? '億' : '亿') : '') + comma(big % 10000) + (lang === 'ja' ? '万円' : '万日元');
      var q = '?area=' + window.SIM.AREAS[open] + '&ym=' + st.ym;
      det.innerHTML = '<div class="h"><p class="t">' + fill(st.view ? T.det_net : T.det, { a: names[open] }) + '<small>' + fill(T.det_s, { r: ymL(ms[0]) + (lang === 'en' ? ' to ' : '〜') + ymL(ms[ms.length - 1]) }) + '</small></p>' +
        '<p class="sum">' + (ms.length === 12 ? T.det_sum : fill(T.det_n, { n: ms.length })) + '<b>' + oku + '</b></p><button type="button" class="sim-btn sim-close">× ' + T.close_b + '</button></div>' +
        '<ol class="sim-cols" style="--z:' + z + '%">' + cols + '</ol><div class="go"><span>' + fill(T.go, { a: names[open] }) + '</span>' +
        LINKS.map(function (l, k) { return '<a class="sim-btn" target="_top" href="' + base + l + q + '">' + T.go_l[k] + ' →</a>'; }).join('') + '</div>';
      det.hidden = false;
    }
    function set(o, keep) { for (var k in o) st[k] = o[k]; if (o.ym && !keep) window.SIM.set({ ym: o.ym }); draw(); }
    function pick(i, scroll) {
      open = open === i && scroll !== 'keep' ? -1 : i;
      if (open >= 0) window.SIM.set({ area: open });
      draw();
      if (open >= 0 && scroll === true) {
        var r = det.getBoundingClientRect();
        if (r.top > innerHeight - 220) det.scrollIntoView({ block: 'center', behavior: window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' });
      }
    }
    function url() {
      var s = [];
      s.push('ym=' + st.ym);
      if (open >= 0) s.push('area=' + window.SIM.AREAS[open]);
      if (st.m !== '11111') s.push('m=' + st.m);
      if (!st.ng) s.push('ng=0');
      if (st.view) s.push('v=net');
      return location.origin + location.pathname + '?' + s.join('&') + '#' + root.id;
    }
    function bind() {
      sel.addEventListener('change', function () { set({ ym: sel.value }); });
      $('.sim-prev').addEventListener('click', function () { var i = D.months.indexOf(st.ym); if (i > 0) set({ ym: D.months[i - 1] }); });
      $('.sim-next').addEventListener('click', function () { var i = D.months.indexOf(st.ym); if (i < D.months.length - 1) set({ ym: D.months[i + 1] }); });
      sws.forEach(function (b, k) { b.addEventListener('click', function () { var m = st.m.split(''); m[k] = m[k] === '1' ? '0' : '1'; set({ m: m.join('') }); }); });
      root.querySelector('.sim-panel').addEventListener('click', function (e) {
        var b = e.target.closest('[data-seg] button');
        if (!b || b.disabled) return;
        var n = b.parentNode.getAttribute('data-seg'), i = +b.getAttribute('data-v');
        set(n === 'preset' ? { m: PRE[i] } : n === 'ng' ? { ng: i === 0 } : { view: i });
      });
      $('.sim-reset').addEventListener('click', function () { st = first(); open = -1; window.SIM.set({ ym: '', area: -1 }); draw(); $('.sim-prev').focus(); });
      $('.sim-copy').addEventListener('click', function () {
        var b = this, u = url(), done = function () { b.textContent = '✓ ' + T.copied; setTimeout(function () { b.textContent = T.copy; }, 2200); };
        var old = function () { var t = document.createElement('textarea'); t.value = u; t.setAttribute('readonly', ''); t.style.cssText = 'position:fixed;top:0;opacity:0'; document.body.appendChild(t); t.select(); try { if (document.execCommand('copy')) done(); } catch (e) { /* 写せない時は字を替えない */ } t.remove(); b.focus(); };
        b.setAttribute('data-url', u);
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(u).then(done, old); else old();
      });
      rows.forEach(function (li, k) { li.querySelector('button').addEventListener('click', function () { pick(k, true); }); });
      $('.sim-map').addEventListener('click', function (e) { var g = e.target.closest('[data-i]'); if (g) pick(+g.getAttribute('data-i'), true); });
      $('.sim-best').addEventListener('click', function (e) { var b = e.target.closest('button[data-m]'); if (!b) return; set({ m: b.getAttribute('data-m'), ng: b.getAttribute('data-ng') === '1' }); $('.sim-reset').focus({ preventScroll: true }); });
      dock.addEventListener('click', function () {
        var y = $('.sim-ans').getBoundingClientRect().top + scrollY - 130;
        window.scrollTo({ top: y, behavior: window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' });
      });
      window.addEventListener('scroll', dockTick, { passive: true }); window.addEventListener('resize', dockTick);
      det.addEventListener('click', function (e) {
        if (e.target.closest('.sim-close')) { var k = open; open = -1; draw(); rows[k].querySelector('button').focus(); return; }
        var b = e.target.closest('button[data-ym]');
        if (b) { var ym = b.getAttribute('data-ym'); set({ ym: ym }); var nb = det.querySelector('button[data-ym="' + ym + '"]'); if (nb) nb.focus(); }
      });
    }
    function param(n) { var m = String(location.search).match(new RegExp('[?&]' + n + '=([^&#]*)')); return m ? m[1] : ''; }
    function go(j) {
      D = j; v3 = (j.schema || 0) >= 3 && !!j.data[j.months[j.months.length - 1]][0].net;
      if (sel.options.length !== D.months.length) sel.innerHTML = D.months.map(function (m) { var l = ymL(m); return '<option value="' + m + '">' + (lang === 'en' ? l.slice(0, 3) + l.slice(l.indexOf(' ')) : l) + '</option>'; }).join('');
      st = first();
      var s = window.SIM.get();
      if (s.ym && D.months.indexOf(s.ym) >= 0) st.ym = s.ym;
      if (/^[01]{5}$/.test(param('m'))) st.m = param('m');
      if (v3 && param('ng') === '0') st.ng = false;
      if (v3 && param('v') === 'net') st.view = 1;
      if (param('area') && s.area >= 0) open = s.area;
      $('.sim-gn').hidden = $('.sim-gv').hidden = !v3; root.classList.toggle('v3', v3);
      bind(); draw(); dockTick();
      root.setAttribute('data-ready', '1');
      root.__sim = { state: function () { return { ym: st.ym, m: st.m, ng: st.ng, view: st.view, open: open, v3: v3 }; }, url: url };
    }
    root.classList.add('sim-js');
    fetch(root.getAttribute('data-src')).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(go)
      .catch(function (e) { root.classList.remove('sim-js'); if (window.console) console.warn('sim-earn: ' + T.err, e); });
  }
  document.querySelectorAll('[data-sim-tool]').forEach(start);
})();
