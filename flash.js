/* 市場ノート 見通し（/research/flash・日英）の最初の画面の動き（2026-12-27。2027-01-02 に作り直し: 市場のチェックと、大きい3種類の図）。
   絵は scripts/flash_top.py が、全部の市場・9管区ぜんぶ・あす で焼いてある。ここは、チェックと選んだ管区で、①地図の並び・なぜの文を書き直し（式は flash_top.py と同じ）、③管区ごとの推移と見通しを描く。
   ②の棒の図は、頁の中の台本（build_flash.py の AREA_JS の cmp()）。チェックと住所の印は EZ_JS が持ち、window.flTop({on, area}) を呼ぶ。図の管区を押した時は window.flPick(管区) を呼び返す。
   全国の値段は出さない（2027-01-02）。目盛りは、管区・種類・日を替えても動かない。 */
(function () {
  'use strict';
  var root = document.getElementById('fl-top'), D = null, JA = document.documentElement.lang !== 'en', cur = { on: [], area: 'all' };
  if (!root) return;
  var SL = ['hokkaido', 'tohoku', 'tokyo', 'chubu', 'hokuriku', 'kansai', 'chugoku', 'shikoku', 'kyushu'], NA = 14, NF = 7, NS = 21, NH = 28, OLD = '#E5E9F0', today = '';
  var MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WE = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  // 地図の字の置き場（flash_top.py の VB・LAB と同じ）
  var VB = [-11, 3, 311, 298], LAB = [[148, 34, 190, 47, 179, 47], [266, 120], [250, 188], [207, 246, 157, 214], [110, 106, 140, 166], [154, 279, 121, 224], [68, 152, 78, 200], [87, 279, 88, 238], [23, 189, 42, 238]];
  // ③の線の色: 同じ色の仲間（一次と蓄電池向けの枠・二次①と②）は、濃い・薄いで分ける（全体の市場の色は変えない）
  var TC = { '1-1': '#74b0f2', '2-2': '#fbb08a' };
  function $(s) { return root.querySelector(s); }
  function num(v) { return typeof v === 'number' && isFinite(v); }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;'); }
  function fill(t, o) { return t.replace(/\{(\w+)\}/g, function (_, k) { return o[k]; }); }
  function dn(s) { return Date.parse(s + 'T00:00:00Z') / 864e5; }
  function add(s, n) { return new Date((dn(s) + n) * 864e5).toISOString().slice(0, 10); }
  function md(s) { return JA ? +s.slice(5, 7) + '/' + +s.slice(8) : MN[+s.slice(5, 7) - 1] + ' ' + +s.slice(8); }
  function dw(s) { var k = new Date(s + 'T00:00:00Z').getUTCDay(); return JA ? +s.slice(5, 7) + '月' + +s.slice(8) + '日（' + '日月火水木金土'.charAt(k) + '）' : WE[k] + ', ' + md(s); }
  function f2(v) { return v.toFixed(2); }
  function cell(c, s) { var k = c === 'j' ? D.j : D.e[c] || {}; return { ld: k.ld, r: (k.a || {})[s] || [[], null, null, null] }; }
  function pick(c, s, day) {
    var q = cell(c, s), n, i;
    if (!q.ld) return [null, ''];
    n = dn(day) - dn(q.ld);
    if (n <= 0) { i = q.r[0].length - 1 + n; return i >= 0 && (c !== 'j' || num(q.r[0][i])) ? [q.r[0][i], 'set'] : [null, '']; }      // 卸電力の空きは、数が届いていないだけ（待機の「なし」とは違う）
    return n === 1 && q.r[1] ? [q.r[1][0], 'out'] : [null, ''];
  }
  // 地図の1つの管区に書く値と種類。見通しを出していない管区は、いちばん新しい決まった値段（'old'＝灰色のまま値だけ書く）
  function seen(c, s, day) { var v = pick(c, s, day), ld = cell(c, s).ld; if (v[1] || !ld) return v; v = pick(c, s, ld); return [v[0], v[1] ? 'old' : '']; }
  function dayOf(c) { var t = add(today, 1); return SL.some(function (s) { return pick(c, s, t)[1]; }) ? t : cell(c, SL[0]).ld; }
  function near1(day) { var n = dn(day) - dn(today); return n === 1 || n === 0; }
  function word(day) { var n = dn(day) - dn(today); return n === 1 ? D.w.w1 : n === 0 ? D.w.w0 : md(day); }
  function low(t) { return JA || (t !== D.w.w1 && t !== D.w.w0) ? t : t.charAt(0).toLowerCase() + t.slice(1); }
  function name(c, s) { return fill(D.w.n_e, { a: D.ar[s], c: D.n[c] }); }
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

  // ---- ①地図の並びと、なぜの文（flash_top.py の kind_word()・span()・head()・card()・why_html() と同じ式）
  function kindWord(c, s) {
    var day = dayOf(c), ks = (s === 'all' ? SL : [s]).map(function (k) { return seen(c, k, day)[1]; }), d = ks.some(function (k) { return k === 'out' || k === 'set'; }) ? day : cell(c, SL[0]).ld;
    return fill(ks.indexOf('out') >= 0 ? D.w.k_out : dn(d) - dn(today) === 1 ? D.w.k_set1 : D.w.k_day, { w: word(d) });
  }
  function span(c, day) {
    var a = null, b = null, z = SL.map(function (s) { var v = seen(c, s, day); return [v[0], s, v[1]]; }).filter(function (v) { return num(v[0]); }), y = z.filter(function (v) { return v[2] !== 'old'; });      // 頭の小さい字と同じ種類の数だけ。灰色の数は、ほかに数が無い時だけ
    (y.length ? y : z).forEach(function (v) { if (!a || v[0] < a[0]) a = [v[0], v[1]]; if (!b || v[0] > b[0]) b = [v[0], v[1]]; });
    return a ? [a, b] : null;
  }
  function spanText(c, s) {
    var day = dayOf(c), v, q, a, b;
    if (s !== 'all') { v = seen(c, s, day); return [num(v[0]) ? fill(D.w.yen, { v: f2(v[0]) }) : v[1] ? D.w.none_m : '—', D.ar[s]]; }
    q = span(c, day);
    if (!q) return ['—', ''];
    a = q[0][0].toFixed(1); b = q[1][0].toFixed(1);
    return [a === b ? fill(D.w.yen, { v: a }) : fill(D.w.yen2, { a: a, b: b }), fill(D.w.ab, { a: D.ar[q[0][1]], b: D.ar[q[1][1]] })];
  }
  function lastDay() { var d = ''; cur.on.forEach(function (c) { var x = dayOf(c); if (x && x > d) d = x; }); return d; }
  function head() {
    var day = lastDay(), p;
    if (!day) return [fill(D.w.h, { w: D.w.w1 }), ''];
    p = [dw(day), D.w.dark];
    cur.on.some(function (c) { var d = dayOf(c); if (!SL.some(function (s) { return seen(c, s, d)[1] === 'old'; })) return false; p.push(fill(D.w.gray, { w: low(word(cell(c, SL[0]).ld)) })); return true; });
    return [fill(D.w.h, { w: word(day) }), p.join(D.w.sep)];
  }
  function card(c, s, first) {
    var day = dayOf(c), x = spanText(c, s), on = SL.indexOf(s), V = SL.map(function (k) { return seen(c, k, day); }), T = V.map(function (v) { return num(v[0]) ? fill(D.w.yen, { v: f2(v[0]) }) : v[1] ? D.w.none_m : '—'; });
    var o = '<div class="fl-mc" data-c="' + c + '" style="--c:' + D.col[c][0] + ';--k:' + D.col[c][1] + '"><p><b>' + esc(D.n[c]) + '</b><strong>' + esc(x[0]) + '</strong><small>' + esc(kindWord(c, s)) + '</small><small>' + esc(x[1]) + '</small></p>' +
      '<svg class="fl-map" viewBox="' + VB.join(' ') + '" role="group" aria-label="' + esc(D.n[c] + ' ' + kindWord(c, 'all')) + '">';
    SL.forEach(function (k, i) {
      o += '<g class="sim-a' + (i === on ? ' on' : '') + '" data-i="' + i + '" fill="' + (V[i][1] === 'old' ? OLD : tint(c, V[i][0])) + '" role="button" tabindex="' + (first ? 0 : -1) + '" aria-pressed="' + (i === on ? 'true' : 'false') + '" aria-label="' + esc(D.ar[k]) + ' ' + esc(T[i]) + '"><use href="#fl-a' + i + '"/></g>';
    });
    if (on >= 0) o += '<use class="fl-o" href="#fl-a' + on + '"/>';
    LAB.forEach(function (l) { if (l[2]) o += '<path class="sim-ld" d="M' + (l[4] || l[0]) + ' ' + (l[5] || (l[3] < l[1] ? l[1] - 15 : l[1] + 21)) + 'L' + l[2] + ' ' + l[3] + '"/>'; });
    LAB.forEach(function (l, i) {
      var v = V[i];
      o += '<g class="fl-l' + (v[1] === 'old' || !num(v[0]) ? ' old' : '') + (i === on ? ' on' : '') + '" data-i="' + i + '"><text x="' + l[0] + '" y="' + l[1] + '">' + esc(D.ar[SL[i]]) + '</text><text class="v" x="' + l[0] + '" y="' + (l[1] + 19) + '">' + esc(num(v[0]) ? f2(v[0]) : T[i]) + '</text></g>';
    });
    return o + '</svg></div>';
  }
  function note() { var z = cur.on.some(function (c) { var d = dayOf(c); return SL.some(function (s) { var v = seen(c, s, d); return v[1] && !num(v[0]); }); }); return D.w.note + (z ? (JA ? '' : ' ') + D.w.note0 : ''); }
  function say() { var d = lastDay(); return d ? fill(D.w.say, { d: dw(d), x: cur.on.map(function (c) { var x = spanText(c, cur.area); return fill(D.w.say1, { c: D.n[c], r: x[0], a: x[1] || '—', k: kindWord(c, cur.area) }); }).join(JA ? '、' : '; ') }) : ''; }
  function why() {
    var w = D.w, g = [], es = cur.on.filter(function (c) { return c !== 'j'; }), all = cur.area === 'all', top;
    es.forEach(function (c) {
      var q = span(c, dayOf(c)), s = all ? (q ? q[1][1] : '') : cur.area, t = (D.why[c] || {})[s];
      if (t && !g.some(function (x) { if (x[1] !== s || x[2] !== t) return false; x[0].push(c); return true; })) g.push([[c], s, t]);
    });
    top = es.length ? '<b class="t">' + esc(w.why) + '</b><small>' + esc(g.length ? (all ? w.why_d : fill(w.why_a, { a: D.ar[cur.area] })) : '') + '</small>' : '<b class="t">' + esc(w.why_j) + '</b>';
    if (!g.length) return '<p class="fl-yh">' + top + '</p><p class="fl-y1">' + esc(es.length ? w.mech : w.mech_j) + '</p>';
    return '<p class="fl-yh">' + top + '</p><div class="fl-ys">' + g.map(function (x) {
      return '<div class="fl-y"><p class="n">' + x[0].map(function (c) { return '<span><i style="background:' + D.col[c][0] + '"></i>' + esc(D.n[c]) + '</span>'; }).join('') + (all ? '<em>' + esc(fill(w.hi, { a: D.ar[x[1]] })) + '</em>' : '') + '</p><p>' + esc(x[2]) + '</p></div>';
    }).join('') + '</div>';
  }

  // ---- 1つだけ残した時、地図の右に置く大きい折れ線。管区を選んでいれば、その1本（svg()）。いなければ9管区の線（いちばん高い所と安い所だけ色つき）
  function svg(c, s, w, h) {
    var q = cell(c, s), r = q.r, top = D.top[c][0], st = D.top[c][1], C = D.col[c][0], ink = D.col[c][1], t = D.w, jj = c === 'j', na = jj ? NS : NA, a = r[0].slice(-na), d0 = add(q.ld, 1 - na);
    while (a.length < na) a.unshift(null);
    var S = state(c, s);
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
    if (ti >= 0 && ti < NS && near1(add(d0, ti))) tx(Math.max(L + 12, Math.min(X(ti), w - R - 24)), h - B + 33, word(add(d0, ti)), 'dt on');
    var ax = [];
    if (last >= 0) ax.push(fill(t.ax_a, { d: dw(add(d0, last)), v: f2(a[last]) }));
    if (r[2]) ax.push(fill(t.ax_w, { v: f2(r[2][0]) }));
    return '<svg class="fl-line" viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="' + esc(fill(t.aria, { n: name(c, s), x: ax.join(t.sep) })) + '">' + o + '</svg>';
  }
  function nine(c, w, h) {
    var C = D.col[c][0], ink = D.col[c][1], top = D.top[c][0], st = D.top[c][1], jj = c === 'j', na = jj ? NS : NA, ld = cell(c, SL[0]).ld, d0 = add(ld, 1 - na), L = 34, R = JA ? 66 : 94, T = 26, B = 40, sw = (w - L - R) / NS, o = '', ti = dn(dayOf(c)) - dn(d0), day = dayOf(c), sp = span(c, day), i;
    function X(k) { return L + (k + 0.5) * sw; }
    function Y(v) { return T + (h - T - B) * (1 - Math.max(0, Math.min(v, top)) / top); }
    function N(v) { return v.toFixed(1); }
    function tx(x, y, z, cl, an, f) { o += '<text x="' + N(x) + '" y="' + N(y) + '"' + (cl ? ' class="' + cl + '"' : '') + (an ? ' text-anchor="' + an + '"' : '') + (f ? ' style="' + f + '"' : '') + '>' + esc(z) + '</text>'; }
    if (!jj) o += '<rect class="z" x="' + N(L + na * sw) + '" y="' + T + '" width="' + N(NF * sw) + '" height="' + N(h - T - B) + '"/>';
    if (ti >= 0 && ti < NS) o += '<rect class="d" x="' + N(L + ti * sw) + '" y="' + T + '" width="' + N(sw) + '" height="' + N(h - T - B) + '"/>';
    for (i = 0; i <= top; i += st) { o += '<line class="' + (i ? 'g' : 'g0') + '" x1="' + L + '" x2="' + N(w - R) + '" y1="' + N(Y(i)) + '" y2="' + N(Y(i)) + '"/>'; tx(L - 6, Y(i) + 4, i, 'ax', 'end'); }
    tx(L - 6, T - 11, D.w.unit, 'ax', 'end'); tx(L + na * sw / 2, T - 9, jj ? D.w.past_j : D.w.past, 'hd'); if (!jj) tx(L + (na + NF / 2) * sw, T - 9, D.w.fwd, 'hd');
    var ends = [];
    SL.map(function (s, k) { return { s: s, k: k, hot: !!sp && (s === sp[0][1] || s === sp[1][1]) }; }).sort(function (a, b) { return a.hot - b.hot; }).forEach(function (q) {
      var r = cell(c, q.s).r, a = r[0].slice(-na), p = '', pen = false, last = -1, col = q.hot ? C : '#A3AEC0', wd = q.hot ? 2.8 : 1.5, y;
      while (a.length < na) a.unshift(null);
      a.forEach(function (z, k) { if (num(z)) { p += (pen ? 'L' : 'M') + N(X(k)) + ' ' + N(Y(z)); last = k; } pen = num(z); });
      if (p) o += '<path d="' + p + '" fill="none" stroke="' + col + '" stroke-width="' + wd + '" stroke-linejoin="round"/>';
      if (r[1]) { if (last === na - 1) o += '<path d="M' + N(X(last)) + ' ' + N(Y(a[last])) + 'L' + N(X(na)) + ' ' + N(Y(r[1][0])) + '" stroke="' + col + '" stroke-width="' + wd + '" stroke-dasharray="4 3"/>'; o += '<circle cx="' + N(X(na)) + '" cy="' + N(Y(r[1][0])) + '" r="' + (q.hot ? 4.5 : 3) + '" fill="#fff" stroke="' + col + '" stroke-width="2"/>'; }
      if (r[2]) o += '<path d="M' + N(X(na)) + ' ' + N(Y(r[2][0])) + 'L' + N(w - R) + ' ' + N(Y(r[2][0])) + '" stroke="' + col + '" stroke-width="' + wd + '" stroke-dasharray="6 4"/>';
      y = r[2] ? Y(r[2][0]) : r[1] ? Y(r[1][0]) : last >= 0 ? Y(a[last]) : null;
      if (y !== null) ends.push({ q: q, y: y, x: r[2] ? w - R : r[1] ? X(na) + 5 : X(last) + 2 });
    });
    ends.sort(function (a, b) { return a.y - b.y; });      // 右の名前: 高い順に、重ならないように離す
    var gap = Math.min(18, (h - T - B) / Math.max(1, ends.length - 1)), y0 = T - 4;
    ends.forEach(function (e) { e.t = Math.max(e.y, y0); y0 = e.t + gap; });
    for (i = ends.length - 1, y0 = h - B; i >= 0; i--) { if (ends[i].t > y0) ends[i].t = y0; y0 = ends[i].t - gap; }
    ends.forEach(function (e) {
      o += '<path d="M' + N(e.x + 2) + ' ' + N(e.y) + 'L' + N(w - R + 3) + ' ' + N(e.y) + 'L' + N(w - R + 13) + ' ' + N(e.t) + '" fill="none" stroke="#C3CCDA" stroke-width=".8"/>';
      tx(w - R + 16, e.t + 4.5, D.ar[e.q.s], e.q.hot ? 'nm hot' : 'nm', 'start', e.q.hot ? 'fill:' + ink : '');
    });
    var stp = Math.max(1, Math.ceil((JA ? 44 : 52) / sw)), at = [];
    for (i = na - 1; i >= 0; i -= stp) at.push(i);
    if (ti >= 0 && ti < NS) { at = at.filter(function (k) { return Math.abs(k - ti) >= stp; }); at.push(ti); }
    at.forEach(function (k) { tx(Math.max(L + 12, X(k)), h - B + 17, md(add(d0, k)), k === ti ? 'dt on' : 'dt'); });
    if (ti >= 0 && ti < NS && near1(add(d0, ti))) tx(Math.max(L + 12, X(ti)), h - B + 33, word(add(d0, ti)), 'dt on');
    return '<svg class="fl-line" viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="' + esc(fill(D.w.ln9, { c: D.n[c] })) + '">' + o + '</svg>';
  }
  function keys(c, s) {
    var t = D.w, C = D.col[c][0], rs = (s === 'all' ? SL : [s]).map(function (k) { return cell(c, k).r; }), f = rs.some(function (r) { return r[1]; }), k = rs.some(function (r) { return r[2]; });
    return '<span><i class="ka" style="background:' + C + '"></i>' + esc(t.k_a) + '</span>' + (f ? '<span><i class="kt" style="border-color:' + C + '"></i>' + esc(t.k_t) + '</span>' : '') +
      (k ? '<span><i class="kk" style="border-color:' + C + '"></i>' + esc(t.k_w) + '</span>' : '') + (k && s !== 'all' ? '<span><i class="kw" style="background:' + C + '"></i>' + esc(t.k_b) + '</span>' : '');
  }
  function big() {
    var c = cur.on[0], s = cur.area, box = $('.fl-ln');
    if (!box || !c) return;      // 1つもチェックが無い時は描かない（箱が隠れた時の描き直しから呼ばれる）
    var w = Math.max(280, Math.round(box.clientWidth)), h = Math.max(230, Math.round(box.clientHeight || 0));
    big.w = w; big.h = Math.round(box.clientHeight); box.innerHTML = s === 'all' ? nine(c, w, h) : svg(c, s, w, h);
  }

  // ---- ③管区ごとの推移と見通し: 9枚。1枚の中に、チェックした市場の線を重ねる。上の段＝待機（0〜10円）、その下に 三次調整力②（0〜80円）・卸電力（0〜50円）
  function base() { var d = ''; D.codes.forEach(function (c) { if (D.e[c].ld > d) d = D.e[c].ld; }); return d || D.j.ld; }      // 「これから」の帯の左の端（どのチェックでも同じ所）
  function lanes() {
    var a = cur.on.filter(function (c) { return c !== '3-2' && c !== 'j'; }), o = a.length ? [{ cs: a, top: D.top[a[0]][0], st: D.top[a[0]][1], n: a.length === 1 ? D.n[a[0]] + D.w.lane.replace(/^[^（(]*/, JA ? '' : ' ') : D.w.lane }] : [];
    if (cur.on.indexOf('3-2') >= 0) o.push({ cs: ['3-2'], top: D.top['3-2'][0], st: D.top['3-2'][1], n: D.w.lane_32 });
    if (cur.on.indexOf('j') >= 0) o.push({ cs: ['j'], top: D.top.j[0], st: D.top.j[1], n: D.w.lane_j });
    return o;
  }
  var FR = { L: 28, R: 8 };
  function trend(s, W, H) {
    var La = lanes(), LD = base(), T = 24, B = 20, HH = 18, gap = 5, L = FR.L, R = FR.R, n = NH + NF, cw = (W - L - R) / n, av = H - T - B - La.length * (HH + gap) + gap, sm = La.length > 1 && La[0].cs[0] !== '3-2' && La[0].cs[0] !== 'j' ? Math.max(32, Math.round(av * 0.17)) : 0, y = T, o = '', one = cur.on.length === 1, ti = dn(add(today, 1)) - dn(LD) + NH - 1, drew = false;
    function X(k) { return L + (k + 0.5) * cw; }
    function N(v) { return v.toFixed(1); }
    function tx(x, yy, z, cl, an, st) { o += '<text x="' + N(x) + '" y="' + N(yy) + '"' + (cl ? ' class="' + cl + '"' : '') + (an ? ' text-anchor="' + an + '"' : '') + (st ? ' style="' + st + '"' : '') + '>' + esc(z) + '</text>'; }
    tx(8, 18, D.ar[s], 'nm');
    La.forEach(function (q, li) {
      var hh = sm ? (li ? sm : av - sm * (La.length - 1)) : av / La.length, y0 = y + HH, st = hh / q.top * q.st >= 15 ? q.st : q.top / 2, g, hi = [];
      function Y(v) { return y0 + hh * (1 - Math.max(0, Math.min(v, q.top)) / q.top); }
      tx(L + 2, y0 - 5, q.n, 'ln', '', q.cs.length === 1 ? 'fill:' + D.col[q.cs[0]][1] : '');
      o += '<rect class="z" x="' + N(L + NH * cw) + '" y="' + N(y0) + '" width="' + N(NF * cw) + '" height="' + N(hh) + '"/>';
      if (ti >= 0 && ti < n) o += '<rect class="d" x="' + N(L + ti * cw) + '" y="' + N(y0) + '" width="' + N(cw) + '" height="' + N(hh) + '"/>';
      for (g = 0; g <= q.top; g += st) { o += '<line class="' + (g ? 'g' : 'g0') + '" x1="' + L + '" x2="' + N(W - R) + '" y1="' + N(Y(g)) + '" y2="' + N(Y(g)) + '"/>'; tx(L - 4, Y(g) + 4, g, 'ax', 'end'); }
      q.cs.forEach(function (c) {
        var x = cell(c, s), r = x.r, C = TC[c] || D.col[c][0], off = dn(x.ld) - dn(LD) + NH - r[0].length, p = '', pen = false, k0 = dn(x.ld) - dn(LD) + NH, la = r[0][r[0].length - 1];
        if (one && r[2]) o += '<rect class="bd" x="' + N(L + k0 * cw) + '" y="' + N(Y(r[2][2])) + '" width="' + N(W - R - L - k0 * cw) + '" height="' + N(Math.max(0.5, Y(r[2][1]) - Y(r[2][2]))) + '" fill="' + C + '" fill-opacity=".18"/>';
        if (one && r[1]) o += '<line class="bd" x1="' + N(X(k0)) + '" x2="' + N(X(k0)) + '" y1="' + N(Y(r[1][2])) + '" y2="' + N(Y(r[1][1])) + '" stroke="' + C + '" stroke-width="5" stroke-opacity=".38"/>';
        r[0].forEach(function (v, i) { var k = off + i; if (k < 0 || k >= n || !num(v)) { pen = false; return; } p += (pen ? 'L' : 'M') + N(X(k)) + ' ' + N(Y(v)); pen = true; if (v > q.top) hi.push([k, v, c]); });
        // 前の後ろも空いた1日だけの値は、線にならないので点で
        r[0].forEach(function (v, i) { var k = off + i; if (k >= 0 && k < n && num(v) && !num(r[0][i - 1]) && !num(r[0][i + 1])) o += '<circle cx="' + N(X(k)) + '" cy="' + N(Y(v)) + '" r="1.8" fill="' + C + '"/>'; });
        if (p) { o += '<path class="h" d="' + p + '" fill="none" stroke="' + C + '" stroke-width="2" stroke-linejoin="round"/>'; drew = true; }
        if (r[2]) { o += '<path class="w" d="M' + N(X(k0)) + ' ' + N(Y(r[2][0])) + 'L' + N(W - R) + ' ' + N(Y(r[2][0])) + '" stroke="' + C + '" stroke-width="2" stroke-dasharray="5 3"/>'; drew = true; }
        if (r[1]) { if (num(la)) o += '<path d="M' + N(X(k0 - 1)) + ' ' + N(Y(la)) + 'L' + N(X(k0)) + ' ' + N(Y(r[1][0])) + '" stroke="' + C + '" stroke-width="1.5" stroke-dasharray="3 2"/>'; o += '<circle class="t" cx="' + N(X(k0)) + '" cy="' + N(Y(r[1][0])) + '" r="3.4" fill="#fff" stroke="' + C + '" stroke-width="1.9"/>'; drew = true; }
      });
      // 目盛りの上の端を越えた値は、枠の上に ▲ と数（近い日は、いちばん高い物だけ。段の名前の字の上には置かず、枠の中の上に）
      hi.sort(function (a, b) { return b[1] - a[1]; }).filter(function (v, i, A) { return !A.slice(0, i).some(function (u) { return Math.abs(u[0] - v[0]) * cw < 34; }); }).forEach(function (v) { var x = Math.min(Math.max(X(v[0]), L + 14), W - R - 14); tx(x, x < L + (JA ? 190 : 205) ? y0 + 12 : y0 - 4, '▲' + Math.round(v[1]), 'up', 'middle', 'fill:' + D.col[v[2]][1]); });
      y = y0 + hh + gap;
    });
    if (!drew) tx((L + W - R) / 2, (T + H - B) / 2, D.w.nodata, '', 'middle');
    var at = [0, 7, 14, 21, 28].filter(function (k) { return Math.abs(k - ti) * cw >= (JA ? 50 : 72); });
    at.forEach(function (k) { tx(k ? X(k) : L, H - 5, md(add(LD, k - NH + 1)), 'dt', k ? 'middle' : ''); });
    if (ti >= 0 && ti < n) tx(Math.min(X(ti), W - R - 30), H - 5, md(add(today, 1)) + ' ' + D.w.w1, 'dt on', 'middle');
    return '<svg class="fl-ts" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(D.ar[s] + ' ' + cur.on.map(function (c) { return D.n[c]; }).join(D.w.sep)) + '"><line class="cur" y1="' + T + '" y2="' + (H - B) + '" x1="-9" x2="-9"/>' + o + '</svg>';
  }
  function trendKeys() {
    var t = D.w, one = cur.on.length === 1, f = false, k = false, no = false;
    cur.on.forEach(function (c) { SL.forEach(function (s) { var r = cell(c, s).r; if (r[1]) f = true; if (r[2]) k = true; if (!r[1] && !r[2]) no = true; }); });
    return cur.on.map(function (c) { return '<span class="m"><i style="background:' + (TC[c] || D.col[c][0]) + '"></i>' + esc(D.n[c]) + '</span>'; }).join('') +
      (f ? '<span><i class="o"></i>' + esc(t.k_t) + '</span>' : '') + (k ? '<span><i class="l"></i>' + esc(t.k_w) + '</span>' : '') + (f || k ? (one ? '<span><i class="b" style="background:' + (TC[cur.on[0]] || D.col[cur.on[0]][0]) + '"></i>' + esc(t.k_b) + '</span>' : '<span class="q">' + esc(t.k_1) + '</span>') : '') + (no ? '<span class="q">' + esc(t.k_no) + '</span>' : '');
  }
  function trends() {
    var box = $('.fl-tr'), cs;
    if (!box || !trends.go || !cur.on.length) return;
    cs = box.children; var W = Math.max(280, Math.round(cs[0].clientWidth)), H = Math.round(cs[0].clientHeight);
    trends.w = W;
    SL.forEach(function (s, i) { var e = cs[i], on = cur.area === s; e.innerHTML = trend(s, W, H); e.classList.toggle('on', on); e.setAttribute('aria-pressed', on ? 'true' : 'false'); });
  }
  // 線の上にマウス・指: その日の、チェックした全部の市場の値段（高い順）
  var tip = null;
  function hide() { if (tip) tip.hidden = true; root.querySelectorAll('.fl-ts .cur').forEach(function (l) { l.setAttribute('x1', -9); l.setAttribute('x2', -9); }); }
  function rows(s, day) {
    var n = dn(day) - dn(today), wk = false, o = cur.on.map(function (c) {
      var x = cell(c, s), k = dn(day) - dn(x.ld), v = pick(c, s, day);
      if (num(v[0])) return [v[0], D.n[c] + ' ' + fill(D.w.yen, { v: f2(v[0]) }) + (v[1] === 'out' ? (JA ? '（見通し）' : ' (outlook)') : '')];
      if (k > 1 && k <= NF && x.r[2]) { wk = true; return [x.r[2][0], D.n[c] + ' ' + fill(D.w.wk, { v: f2(x.r[2][0]) })]; }
      return null;
    }).filter(Boolean).sort(function (a, b) { return b[0] - a[0]; }).map(function (x) { return x[1]; });
    return D.ar[s] + (JA ? '・' : ', ') + (wk ? D.w.k_w : dw(day) + (n === 1 ? ' ' + D.w.w1 : n === 0 ? ' ' + D.w.w0 : '')) + '\n' + (o.length ? o.join('\n') : D.w.nodata);
  }
  function hover(e) {
    var p = e.target.closest ? e.target.closest('.fl-tc') : null, g = p && p.querySelector('svg'), b, W, cw, k, x;
    if (!g) { hide(); return; }
    b = g.getBoundingClientRect(); W = g.viewBox.baseVal.width; cw = (W - FR.L - FR.R) / (NH + NF);
    k = Math.floor(((e.clientX - b.left) / b.width * W - FR.L) / cw);
    hide();
    if (k < 0 || k >= NH + NF) return;
    x = FR.L + (k + 0.5) * cw; g.querySelector('.cur').setAttribute('x1', x); g.querySelector('.cur').setAttribute('x2', x);
    if (!tip) { tip = document.createElement('div'); tip.className = 'fl-tip fl-tip2'; document.body.appendChild(tip); }
    tip.textContent = rows(SL[[].indexOf.call(p.parentNode.children, p)], add(base(), k - NH + 1)); tip.hidden = false;
    tip.style.left = Math.max(4, Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 6)) + 'px';
    tip.style.top = (e.clientY + 16 + tip.offsetHeight > innerHeight - 6 ? Math.max(4, e.clientY - 14 - tip.offsetHeight) : e.clientY + 16) + 'px';
  }

  function draw() {
    var h, mp = $('.fl-mp'), on = cur.on, s = cur.area, f = document.activeElement, at = f && mp.contains(f) ? f.getAttribute('data-i') : null, x = mp.scrollLeft;
    root.classList.toggle('zero', !on.length); root.classList.toggle('jonly', on.join() === 'j'); $('.fl-zero').hidden = !!on.length;
    root.setAttribute('data-area', s); root.setAttribute('data-ready', '1');      // data-area は、頁の終わりの帯（/earn-road.js）が読む
    if (!on.length) { $('#fl-say').textContent = D.w.zero; return; }
    h = head(); $('#maps h3').textContent = h[0]; $('#maps .fl-h small').textContent = h[1]; $('.fl-ez-area b').textContent = s === 'all' ? '' : D.ar[s];
    $('#fl-say').textContent = say(); $('#maps .fl-nt').textContent = note(); $('.fl-w').innerHTML = why();
    mp.setAttribute('data-n', on.length);
    mp.innerHTML = on.map(function (c, i) { return card(c, s, !i); }).join('') + (on.length === 1 ? '<div class="sim-card c2" style="border-top-color:' + D.col[on[0]][0] + '"><p class="h"><span class="t">' + esc(s === 'all' ? fill(D.w.ln9, { c: D.n[on[0]] }) : fill(D.w.ln, { n: name(on[0], s) })) + '</span><small>' + esc(on[0] === 'j' ? D.w.u_j : D.w.u_e) + '</small></p><div class="sim-keys">' + keys(on[0], s) + '</div><div class="fl-ln"></div></div>' : '');
    mp.scrollLeft = x;
    if (at !== null) { f = mp.querySelector('.sim-a[data-i="' + at + '"]'); if (f) f.focus({ preventScroll: true }); }
    if (on.length === 1) { big(); if (big.ro) { big.ro.disconnect(); big.ro.observe($('.fl-ln')); } }
    $('.fl-tk').innerHTML = trendKeys(); trends();
  }
  function start() {
    if (D) return true;
    try { D = JSON.parse(document.getElementById('fl-area-data').textContent).ez.v; } catch (e) { return false; }
    if (!D) return false;
    var n = new Date(Date.now() + 9 * 36e5).toISOString().slice(0, 10), m = String(location.search).match(/[?&]day=(20\d\d-\d\d-\d\d)/);      // 読む日（日本の時刻）。?day= は検査が使う
    today = m ? m[1] : n;
    var mp = $('.fl-mp'), tr = $('.fl-tr'), rt = 0;
    function hit(e) { var g = e.target.closest('[data-i]'); if (g && window.flPick) window.flPick(SL[+g.getAttribute('data-i')]); }
    mp.addEventListener('click', hit);
    mp.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); hit(e); } });
    SL.forEach(function (s, i) {      // 推移の9枚は、押すとその管区
      var e = document.createElement('button'); e.type = 'button'; e.className = 'fl-tc'; e.setAttribute('data-area', s); e.setAttribute('aria-pressed', 'false'); e.setAttribute('aria-label', D.ar[s]); tr.replaceChild(e, tr.children[i]);
      e.addEventListener('click', function () { (window.flKeep || function (_, f) { f(); })(e, function () { if (window.flPick) window.flPick(s); }); });
    });
    tr.addEventListener('pointermove', hover); tr.addEventListener('pointerdown', hover); tr.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') hide(); });
    window.addEventListener('scroll', function () { if (tip && !tip.hidden) hide(); }, { passive: true });
    function go() { trends.go = 1; trends(); }
    if (window.IntersectionObserver) { var io = new IntersectionObserver(function (x) { if (x.some(function (y) { return y.isIntersecting; })) { io.disconnect(); go(); } }, { rootMargin: '500px 0px' }); io.observe(tr); } else go();      // 近づいてから描く（高さは先に取ってある）
    window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(function () { if (trends.go && tr.children[0].clientWidth && Math.round(tr.children[0].clientWidth) !== trends.w) trends(); }, 120); });
    if (window.ResizeObserver) big.ro = new ResizeObserver(function () { var b = $('.fl-ln'); if (b && (Math.round(b.clientWidth) !== big.w || Math.round(b.clientHeight) !== big.h)) big(); });      // 字の読み込みで箱の高さが変わった時も、描き直す
    return true;
  }
  window.flTop = function (c) {
    if (!start()) return;
    cur = { on: c.on.filter(function (k) { return k === 'j' || D.e[k]; }), area: SL.indexOf(c.area) >= 0 ? c.area : 'all' };
    draw();
  };
  window.flTop.line = function (c, s, w, h) { return s === 'all' ? nine(c, w, h) : svg(c, s, w, h); };
  window.flTop.trend = function (s, w, h) { return trend(s, w, h); };
  window.flTop.rows = rows;
  window.flTop.day = function (d) { today = d; draw(); };
  window.flTop.state = function () { return { cur: cur, today: today, top: D && D.top }; };
})();
