/* 市場ノート 見通し（/research/flash・日英）の最初の画面の動き（2026-12-27）。
   絵は scripts/flash_top.py が、全国・一次調整力・あす で焼いてある。ここは、選んだ物（市場・待機の種類・管区）で、答え・地図・折れ線・なぜの文を書き直すだけ（式は flash_top.py と同じ）。
   選ぶ所の押し下げと住所の印は、頁の中の台本（build_flash.py の EZ_JS）が持ち、window.flTop(選んだ物) を呼ぶ。地図を押した時は window.flPick(管区) を呼び返す。
   目盛りは、管区と種類を替えても動かない。線は0.3秒で動く（動きを減らす設定の人には、動かさない）。 */
(function () {
  'use strict';
  var root = document.getElementById('fl-top'), D = null, JA = document.documentElement.lang !== 'en', cur = { mk: 'e', code: '1-0', area: 'all' }, shown = null, raf = 0, width = 0;
  if (!root) return;
  var SL = ['hokkaido', 'tohoku', 'tokyo', 'chubu', 'hokuriku', 'kansai', 'chugoku', 'shikoku', 'kyushu'], NA = 14, NF = 7, NS = 21, today = '';
  var MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WE = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  function $(s) { return root.querySelector(s); }
  function num(v) { return typeof v === 'number' && isFinite(v); }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;'); }
  function fill(t, o) { return t.replace(/\{(\w+)\}/g, function (_, k) { return o[k]; }); }
  function dn(s) { return Date.parse(s + 'T00:00:00Z') / 864e5; }
  function add(s, n) { return new Date((dn(s) + n) * 864e5).toISOString().slice(0, 10); }
  function md(s) { return JA ? +s.slice(5, 7) + '/' + +s.slice(8) : MN[+s.slice(5, 7) - 1] + ' ' + +s.slice(8); }
  function dw(s) { var k = new Date(s + 'T00:00:00Z').getUTCDay(); return JA ? +s.slice(5, 7) + '月' + +s.slice(8) + '日（' + '日月火水木金土'.charAt(k) + '）' : WE[k] + ', ' + md(s); }
  function f2(v) { return v.toFixed(2); }
  function key() { return cur.mk === 'j' ? 'j' : cur.code; }
  function cell(c, s) { var k = c === 'j' ? D.j : D.e[c] || {}; return { ld: k.ld, r: (k.a || {})[s] || [[], null, null, null] }; }
  function pick(c, s, day) {
    var q = cell(c, s), n, i;
    if (!q.ld) return [null, ''];
    n = dn(day) - dn(q.ld);
    if (n <= 0) { i = q.r[0].length - 1 + n; return i >= 0 ? [q.r[0][i], 'set'] : [null, '']; }
    return n === 1 && q.r[1] ? [q.r[1][0], 'out'] : [null, ''];
  }
  // 地図の1つの管区に書く値と種類。見通しを出していない管区は、いちばん新しい決まった値段（'old'＝灰色のまま値だけ書く）
  function seen(c, s, day) { var v = pick(c, s, day), ld = cell(c, s).ld; return v[1] || !ld ? v : [pick(c, s, ld)[0], 'old']; }
  function dayOf(c) { var t = add(today, 1); return SL.concat('all').some(function (s) { return pick(c, s, t)[1]; }) ? t : cell(c, 'all').ld; }
  function word(day) { var n = dn(day) - dn(today); return n === 1 ? D.w.w1 : n === 0 ? D.w.w0 : ''; }
  function name(c, s) { return c === 'j' ? fill(D.w.n_j, { a: D.ar[s] }) : fill(D.w.n_e, { a: D.ar[s], c: D.n[c] }); }
  function answer(c, s) {
    var w = D.w, day = dayOf(c), v = pick(c, s, day), q = cell(c, s), note = '', p, x;
    if (!v[1] && q.ld !== day) { day = q.ld; note = w.nofc; v = pick(c, s, day); }
    p = [num(v[0]) ? fill(v[1] === 'out' ? w.out : w.set_, { d: dw(day) }) : dw(day) + w.sep + w.none];
    if (num(v[0]) && num(q.r[3]) && !note) { x = Math.round((v[0] - q.r[3]) * 100) / 100; p.push(fill(x > 0 ? w.up : x < 0 ? w.dn : w.eq, { v: f2(Math.abs(x)) })); }
    if (note) p.push(note);
    return '<b class="n">' + esc(name(c, s)) + '</b> <strong>' + esc(fill(w.v, { w: word(day), y: num(v[0]) ? fill(w.yen, { v: f2(v[0]) }) : '—' }).trim()) + '</strong> <span class="w">' + esc(p.join(w.sep)) + '</span>';
  }
  function tint(c, v) {
    if (!num(v)) return '#E5E9F0';
    var h = D.col[c][0], t = Math.max(0, Math.min(1, v / D.top[c][0]));
    return '#' + [1, 3, 5].map(function (i) { var x = parseInt(h.substr(i, 2), 16); return ('0' + Math.floor((x + (255 - x) * 0.9) * (1 - t) + x * 0.68 * t + 0.5).toString(16)).slice(-2); }).join('');
  }
  // いまの絵の数（目盛りの上の端を1とした割合。動かす時は、前の絵とこの絵の間を取る）
  function state(c, s) {
    var q = cell(c, s), jj = c === 'j', na = jj ? NS : NA, a = q.r[0].slice(-na), top = D.top[c][0], fr = function (v) { return num(v) ? Math.max(0, Math.min(v, top)) / top : null; };
    while (a.length < na) a.unshift(null);
    return { a: a.map(fr), t: q.r[1] ? q.r[1].map(fr) : null, w: q.r[2] ? q.r[2].map(fr) : null };
  }
  function mixA(p, q, k) { return !q ? q : q.map(function (v, i) { return v === null || !p || !num(p[i]) ? v : p[i] + (v - p[i]) * k; }); }
  function svg(c, s, w, h, S) {
    var q = cell(c, s), r = q.r, top = D.top[c][0], st = D.top[c][1], C = D.col[c][0], ink = D.col[c][1], t = D.w, jj = c === 'j', na = jj ? NS : NA, a = r[0].slice(-na), d0 = add(q.ld, 1 - na);
    while (a.length < na) a.unshift(null);
    S = S || state(c, s);
    var L = 34, R = 10, T = 26, B = 40, sw = (w - L - R) / NS, o = '', ti = dn(dayOf(c)) - dn(d0), i, x, y, last = -1;
    function X(k) { return L + (k + 0.5) * sw; }
    function Y(f) { return T + (h - T - B) * (1 - f); }
    function N(v) { return v.toFixed(1); }
    function tx(x_, y_, z, cl, an, f) { o += '<text x="' + N(x_) + '" y="' + N(y_) + '"' + (cl ? ' class="' + cl + '"' : '') + (an ? ' text-anchor="' + an + '"' : '') + (f ? ' style="fill:' + f + '"' : '') + '>' + esc(z) + '</text>'; }
    if (!jj) o += '<rect class="z" x="' + N(L + na * sw) + '" y="' + N(T) + '" width="' + N(NF * sw) + '" height="' + N(h - T - B) + '"/>';
    if (ti >= 0 && ti < NS) o += '<rect class="d" x="' + N(L + ti * sw) + '" y="' + N(T) + '" width="' + N(sw) + '" height="' + N(h - T - B) + '"/>';
    for (i = 0; i <= top; i += st) { o += '<line class="' + (i ? 'g' : 'g0') + '" x1="' + N(L) + '" x2="' + N(w - R) + '" y1="' + N(Y(i / top)) + '" y2="' + N(Y(i / top)) + '"/>'; tx(L - 6, Y(i / top) + 4, i, 'ax', 'end'); }
    tx(L - 6, T - 11, t.unit, 'ax', 'end');
    tx(L + na * sw / 2, T - 9, jj ? t.past_j : t.past, 'hd');
    if (!jj) tx(L + (na + NF / 2) * sw, T - 9, t.fwd, 'hd');
    if (S.w) {
      o += '<rect x="' + N(L + na * sw) + '" y="' + N(Y(S.w[2])) + '" width="' + N(w - R - L - na * sw) + '" height="' + N(Y(S.w[1]) - Y(S.w[2])) + '" fill="' + C + '" fill-opacity=".17"/>';
      o += '<line x1="' + N(L + na * sw) + '" x2="' + N(w - R) + '" y1="' + N(Y(S.w[0])) + '" y2="' + N(Y(S.w[0])) + '" stroke="' + C + '" stroke-width="2.2" stroke-dasharray="6 4"/>';
    }
    if (S.t) {
      o += '<line x1="' + N(X(na)) + '" x2="' + N(X(na)) + '" y1="' + N(Y(S.t[2])) + '" y2="' + N(Y(S.t[1])) + '" stroke="' + C + '" stroke-width="7" stroke-opacity=".38"/>';
      if (num(S.a[na - 1])) o += '<line x1="' + N(X(na - 1)) + '" x2="' + N(X(na)) + '" y1="' + N(Y(S.a[na - 1])) + '" y2="' + N(Y(S.t[0])) + '" stroke="' + C + '" stroke-width="2" stroke-dasharray="4 3"/>';
    }
    var p = '', pen = false;
    for (i = 0; i < na; i++) { if (num(S.a[i])) p += (pen ? 'L' : 'M') + N(X(i)) + ' ' + N(Y(S.a[i])); pen = num(S.a[i]); }
    if (p) o += '<path d="' + p + '" fill="none" stroke="' + C + '" stroke-width="2.6" stroke-linejoin="round"/>';
    for (i = 0; i < na; i++) {
      if (!num(a[i])) continue;
      last = i;
      o += '<circle cx="' + N(X(i)) + '" cy="' + N(Y(S.a[i])) + '" r="' + (i === na - 1 ? '4.6' : '3') + '" fill="' + C + '"><title>' + esc(dw(add(d0, i)) + '  ' + fill(t.yen, { v: f2(a[i]) })) + '</title></circle>';
      if (a[i] > top) tx(X(i), T - 1, '▲' + Math.round(a[i]), 'ax');
    }
    if (S.t) {
      x = X(na); y = Y(S.t[0]);
      o += '<path d="M' + N(x) + ' ' + N(y - 5.5) + 'L' + N(x + 5.5) + ' ' + N(y) + 'L' + N(x) + ' ' + N(y + 5.5) + 'L' + N(x - 5.5) + ' ' + N(y) + 'Z" fill="#fff" stroke="' + C + '" stroke-width="2.2"><title>' +
        esc(fill(t.out, { d: dw(add(q.ld, 1)) }) + '  ' + fill(t.yen, { v: f2(r[1][0]) })) + '</title></path>';
    }
    // 答えの値は、その点のすぐ上に青い札で（見通しの日なら次の日の見通し・決まった値段の日ならその点）
    var fut = !!S.t && ti === na, m = fut ? na : ti >= 0 && ti < na && num(a[ti]) ? ti : last, tag = '';
    if (m >= 0) {
      var z = f2(fut ? r[1][0] : a[m]), bw = z.length * 9.6 + 13, hi = fut ? S.t[2] : S.a[m], lo = fut ? S.t[1] : S.a[m];
      x = Math.max(L + 2, Math.min(X(m) - bw / 2, w - R - bw)); y = Y(hi) - (fut ? 8 : 11) - 24; if (y <= T + 1) y = Y(lo) + 10;
      tag = '<rect class="tg" x="' + N(x) + '" y="' + N(y) + '" width="' + N(bw) + '" height="24" rx="7"/><text class="tv" x="' + N(x + bw / 2) + '" y="' + N(y + 17.6) + '">' + z + '</text>';
    }
    var g = S.w || S.t, gv = S.w ? r[2] : r[1];
    if (g) {
      y = Y(g[2]) - 9; if (y <= T + 12 || (sw < 18 && Y(g[1]) + 18 < h - B - 4)) y = Y(g[1]) + 18;      // 狭い画面では、青い札と並ばないように帯の下へ
      if (S.w || !fut) tx(S.w ? L + (na + NF / 2 + 0.5) * sw : X(na) + 42, Math.min(y, h - B - 6), S.w ? fill(t.wk, { v: f2(gv[0]) }) : fill(t.yen, { v: f2(gv[0]) }), 'v', '', ink);
    } else if (!jj) t.wk_no.forEach(function (z, k) { tx(L + (na + NF / 2) * sw, T + (h - T - B) * 0.45 + k * 17, z, 'no'); });
    o += tag;
    var stp = Math.max(1, Math.ceil((JA ? 44 : 52) / sw)), at = [];
    for (i = na - 1; i >= 0; i -= stp) at.push(i);
    if (!jj) for (i = NS - 1; i > na - 2 + stp; i -= stp) at.push(i);
    if (ti >= 0 && ti < NS) { at = at.filter(function (k) { return Math.abs(k - ti) >= stp; }); at.push(ti); }
    at.sort(function (m, n) { return m - n; }).forEach(function (k) { tx(Math.max(L + 12, Math.min(X(k), w - R - 16)), h - B + 17, md(add(d0, k)), k === ti ? 'dt on' : 'dt'); });
    if (ti >= 0 && ti < NS && word(add(d0, ti))) tx(Math.max(L + 12, Math.min(X(ti), w - R - 24)), h - B + 33, word(add(d0, ti)), 'dt on');
    var ax = [];
    if (last >= 0) ax.push(fill(t.ax_a, { d: dw(add(d0, last)), v: f2(a[last]) }));
    if (r[2]) ax.push(fill(t.ax_w, { v: f2(r[2][0]) }));
    return '<svg class="fl-line" viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="' + esc(fill(t.aria, { n: name(c, s), x: ax.join(t.sep) })) + '">' + o + '</svg>';
  }
  function size() { var b = $('.fl-ln'); return [Math.max(280, Math.round(b.clientWidth)), Math.max(230, Math.round(b.clientHeight || 0))]; }
  function line(move) {
    var c = key(), z = size(), to = state(c, cur.area), from = shown, t0 = 0, box = $('.fl-ln');
    width = z[0]; cancelAnimationFrame(raf);
    if (!move || !from || matchMedia('(prefers-reduced-motion:reduce)').matches) { shown = to; box.innerHTML = svg(c, cur.area, z[0], z[1], to); return; }
    (function step(now) {
      if (!t0) t0 = now || performance.now();
      var k = Math.min(1, ((now || t0) - t0) / 300), e = 1 - Math.pow(1 - k, 3);
      shown = k < 1 ? { a: mixA(from.a, to.a, e), t: mixA(from.t, to.t, e), w: mixA(from.w, to.w, e) } : to;
      box.innerHTML = svg(c, cur.area, z[0], z[1], shown);
      if (k < 1) raf = requestAnimationFrame(step);
    })();
  }
  function keys(c, s) {
    var t = D.w, C = D.col[c][0], r = cell(c, s).r;
    return '<span><i class="ka" style="background:' + C + '"></i>' + esc(t.k_a) + '</span>' + (r[1] ? '<span><i class="kt" style="border-color:' + C + '"></i>' + esc(t.k_t) + '</span>' : '') +
      (r[2] ? '<span><i class="kw" style="background:' + C + '"></i>' + esc(t.k_w) + '</span>' : '') + (c === '3-2' ? '<span>' + esc(t.k_32) + '</span>' : '');
  }
  function draw(move) {
    var c = key(), s = cur.area, day = dayOf(c), wd = word(day), t = D.w, ks = SL.map(function (k) { return seen(c, k, day)[1]; }), ld = cell(c, 'all').ld, gd = ld ? word(ld) : '', h = (wd ? fill(t.map, { w: wd }) : fill(t.map_d, { d: dw(day) })) + (ks.indexOf('out') >= 0 && ks.indexOf('old') >= 0 ? fill(t.gray, { d: (JA ? gd : gd.toLowerCase()) || md(ld) }) : '');
    $('.sim-a1').innerHTML = answer(c, s);
    $('.c1 .t').textContent = h; $('.sim-map').setAttribute('aria-label', h);
    root.querySelectorAll('.sim-a').forEach(function (g) {
      var k = SL[+g.getAttribute('data-i')], on = k === s;
      g.setAttribute('fill', tint(c, pick(c, k, day)[0])); g.classList.toggle('on', on); g.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    root.querySelectorAll('.sim-l').forEach(function (g) { var v = seen(c, SL[+g.getAttribute('data-i')], day), x = g.querySelector('.v'); if (x) x.textContent = num(v[0]) ? fill(t.yen, { v: f2(v[0]) }) : v[1] ? t.none_m : '—'; });
    $('.c2 .t').textContent = fill(t.ln, { n: name(c, s) }); $('.c2 .h small').textContent = c === 'j' ? t.u_j : t.u_e;
    $('.sim-keys').innerHTML = keys(c, s);
    $('.fl-w').innerHTML = '<b>' + esc(c === 'j' ? t.why_j : t.why) + '</b> <span>' + esc(c === 'j' ? t.mech_j : (D.why[c] || {})[s] || t.mech) + '</span>';
    line(move);
    root.setAttribute('data-area', s); root.setAttribute('data-ready', '1');      // data-area は、頁の終わりの帯（/earn-road.js）が読む
  }
  function start() {
    if (D) return true;
    try { D = JSON.parse(document.getElementById('fl-area-data').textContent).ez.v; } catch (e) { return false; }
    if (!D) return false;
    var n = new Date(Date.now() + 9 * 36e5).toISOString().slice(0, 10), m = String(location.search).match(/[?&]day=(20\d\d-\d\d-\d\d)/);      // 読む日（日本の時刻）。?day= は検査が使う
    today = m ? m[1] : n;
    var map = $('.sim-map');
    function hit(e) { var g = e.target.closest('[data-i]'); if (!g || !window.flPick) return; var k = SL[+g.getAttribute('data-i')]; window.flPick(k); }
    map.addEventListener('click', hit);
    map.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); hit(e); } });
    var rt = 0;
    window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(function () { var z = size(); if (z[0] !== width) line(false); }, 120); });
    return true;
  }
  window.flTop = function (c) {
    if (!start()) return;
    var first = root.getAttribute('data-ready') !== '1';
    cur = { mk: c.mk, code: c.code, area: c.area };
    draw(!first);
  };
  window.flTop.svg = function (c, s, w, h) { return svg(c, s, w, h); };
  window.flTop.day = function (d) { today = d; draw(false); };
  window.flTop.state = function () { return { cur: cur, today: today, top: D && D.top }; };
})();
