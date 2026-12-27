/* 売上ラボ ③「1日」の道具（2026-12-27）。/column-bess-earnings-day（日英中）が使う。
   中島さん「１日の売上シュミレーションもほしいいね」。見せ方は3つ: 「1日」＝30分ごとに何をしていくら稼いだか／「1か月をならべる」＝日×時刻の色の表／「自分の値段で申し込む」＝日×値段の色の表。
   数の元は /research/bess-day/<YYYY-MM>.json（毎朝、昨日の分が足される）。ここでは数を作らない: 額はその日の合計（a[2]）と30分ごとの稼ぎ（a[1]）をそのまま出し、足すだけ。
     days[].a[管区] = [48字（していた事: 1〜5 待機の商品・a〜e 充電しながら待機・C 充電・D 放電・- なし）, 30分ごとの稼ぎ（円）48個, その日の売上（円）, 天気の言葉, 天気の種類, [平均,最高,最低], 日照, 雨, 太陽光MWh, …]
   市場を切った時・ネガポジを「やらない」にした時の数は /research/bess-day/sim/<YYYY-MM>.json（選び方ごとに計算ずみの1日）、自分の値段は <YYYY-MM>-bid.json（まとめた数だけ）、
   電気の値段の線は <YYYY-MM>-jepx.json。どれも触った時（線は描いた後）に読む。
   描く所（draw…）は字を返すだけの関数で、頁に焼く時も scripts/sim_day.py が node で同じ物を動かす（焼いた絵＝動いた後の絵）。C＝字と色の設定。 */
(function () {
  'use strict';
  function kit(C) {
    var K = {};
    function rnd(v) { return Math.floor(v + 0.5 + 1e-9); }
    function fx(v) { var n = Math.floor(v * 10 + 0.5); return Math.floor(n / 10) + (n % 10 ? '.' + (n % 10) : ''); }
    function f1(v) { var n = Math.floor(Math.abs(v) * 10 + 0.5); return (v < 0 && n ? '−' : '') + Math.floor(n / 10) + '.' + (n % 10); }
    function grp(n) { return String(Math.round(Math.abs(n))).replace(/\B(?=(\d{3})+$)/g, ','); }
    function esc(t) { return String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
    function fm(s, o) { return s.replace(/\{(\w+)\}/g, function (m, k) { return Object.prototype.hasOwnProperty.call(o, k) ? o[k] : m; }); }
    // 0.1万円まで（英語は千円まで）
    function tenth(yen) { var t = rnd(Math.abs(yen) / 1000), neg = yen < 0 && t ? '−' : ''; return C.lang === 'en' ? neg + grp(t) : neg + grp(Math.floor(t / 10)) + '.' + (t % 10); }
    function dayVal(yen) { return fm(C.sv, { v: tenth(yen) }).replace('¥−', '−¥'); }
    function moneyMan(man) { var s = man < 0 ? '−' : ''; return C.lang === 'en' ? s + '¥' + (Math.abs(man) / 100).toFixed(2) + 'M' : s + grp(man) + C.unit; }
    function yen(e) { return (e < 0 ? '−' : '') + fm(C.yen, { n: grp(e) }); }
    function nb(t) { return (t.match(/.+?(?:・| · |$)/g) || []).map(function (x) { return '<span>' + esc(x.replace(/ · $/, '\u00a0·\u00a0')) + '</span>'; }).join(''); }      // 折れる所を、句の切れ目だけにする
    function pd(iso) { var q = iso.split('-'); return { y: +q[0], m: +q[1], d: +q[2] }; }
    function wd(iso) { var p = pd(iso); return (new Date(Date.UTC(p.y, p.m - 1, p.d)).getUTCDay() + 6) % 7; }
    function dt(iso, s) { var p = pd(iso); return fm(s, { y: p.y, m: p.m, d: p.d, w: C.wd[wd(iso)], MM: C.MM[p.m - 1], mm: C.MM[p.m - 1].slice(0, 3) }); }
    function nDays(ym) { return new Date(Date.UTC(+ym.slice(0, 4), +ym.slice(5, 7), 0)).getUTCDate(); }
    function hm(k) { return Math.floor(k / 2) + ':' + (k % 2 ? '30' : '00'); }
    function days(a, b) { return Math.round((Date.parse(b) - Date.parse(a)) / 864e5); }
    function has(v) { return v !== null && v !== undefined; }
    function pi(c) { var i = '12345'.indexOf(c); return i >= 0 ? i : 'abcde'.indexOf(c); }      // 待機の商品の番号
    function neg(c) { return 'abcde'.indexOf(c) >= 0; }
    function col(c) { var i = pi(c); return i >= 0 ? C.pc[i] : c === 'C' ? C.cc : c === 'D' ? C.cd : C.ci; }
    function act(c) { var i = pi(c); return i < 0 ? (c === 'C' ? C.act_c : c === 'D' ? C.act_d : C.act_i) : fm(neg(c) ? C.act_n : C.act_w, { p: C.pn[i] }); }
    function sw(c, pat) { return '<i class="q" style="background:' + (pat ? 'repeating-linear-gradient(45deg,' + c + ' 0 3.6px,rgba(255,255,255,.85) 3.6px 6px)' : c) + (c === C.ci ? ';border:1px solid #C5CCD8' : '') + '"></i>'; }
    function wcls(iso, hol) { var w = wd(iso); return w === 6 || hol ? ' su' : w === 5 ? ' sa' : ''; }
    function holN(x) { return x.hol ? x.hol[C.li] : ''; }
    function vals(M, j) { return M.days[j].a.map(function (x) { return x[2]; }); }
    function sum(M, a) { var s = 0; M.days.forEach(function (x) { s += x.a[a][2]; }); return s; }
    // 同じ字で出る額は同じ順位にする
    function rank(M, j, a) { var v = vals(M, j).map(function (x) { return rnd(x / 1000); }), n = 1; v.forEach(function (x) { if (x > v[a]) n++; }); return { n: n, tie: v.filter(function (x) { return x === v[a]; }).length > 1 }; }
    function top(M, j) { var v = vals(M, j); return v.indexOf(Math.max.apply(null, v)); }
    function best(a) { var b = 0, k; for (k = 1; k < 48; k++) if (a[1][k] > a[1][b]) b = k; return b; }

    // ---------------- 選んだ市場の月: 元の月 M と同じ形に、計算ずみの1日（S）を入れ替える。m＝5桁（一次・複合・二次と三次・卸・容量）の入1切0、ng＝ネガポジをやる
    var KS = '0123456789ABCDEFGHIJKL', Z48 = []; for (var z4 = 0; z4 < 48; z4++) Z48.push(0);
    // 内訳の元（円）[一次, 複合, 二次と三次, 卸, 待機の電気代]: 充電しながらの待機も、待機の代金と電気を買った代金に分かれている
    function split(M, S, q) { var by = {}; S.days.forEach(function (d) { by[d.d] = d; }); return M.days.filter(function (x) { return by[x.d]; }).map(function (x) { return by[x.d].a.map(function (t) { return q < 0 ? [0, 0, 0, 0, 0] : t.k[KS.indexOf(t.i.charAt(q))][4]; }); }); }
    function hasN(M, j, a) { return /[a-e]/.test(M.days[j].a[a][0]); }
    function conv(M, S, m, ng) {
      var key = m.slice(0, 4), cap = m.charAt(4) === '1', n0 = S.sets_ng0.indexOf(key), q = !ng && n0 >= 0 ? 15 + n0 : S.sets.indexOf(key), by = {}, o = {}, k;
      S.days.forEach(function (d) { by[d.d] = d; });
      for (k in M) o[k] = M[k];
      o.bk = split(M, S, q);
      if (!cap) o.cap_man = {};
      o.days = M.days.filter(function (x) { return by[x.d]; }).map(function (x) {
        return { d: x.d, hol: x.hol, a: x.a.map(function (y, i) {
          var t = by[x.d].a[i], e = q < 0 ? null : t.k[KS.indexOf(t.i.charAt(q))];
          return (e ? [e[0], e[1], cap ? e[2] : e[3]] : [new Array(49).join('-'), Z48, cap ? S.cap_day[i] : 0]).concat(y.slice(3));
        }) };
      });
      return o;
    }
    // 全部の市場に出した時とのちがい（v・w＝円）
    function cmp(v, w, f) { var g = v - w; return '<span class="sp cp">' + (rnd(Math.abs(g) / f) ? esc(fm(g < 0 ? C.less : C.more, { v: f > 1000 ? moneyMan(rnd(Math.abs(g) / 1e4)) : dayVal(Math.abs(g)) })) + (g > 0 ? '<small>' + esc(C.few) + '</small>' : '') : esc(C.same)) + '</span>'; }
    // ---------------- 答え（1日）と内訳の棒
    // 足すとその日の売上になる: 待機の代金・電気の売り買い（売った額−買った額）・容量市場の1日ぶん・待機のための電気代
    // 充電しながら待機した日は、内訳の元（M.bk）が要る。無い時だけ「充電しながらの待機」を1つの物として出す
    function mix(M, j, a) {
      var x = M.days[j].a[a], y = [0, 0, 0], tot = 0, cap = Math.round((M.cap_man[C.jn[a]] || 0) * 1e4 / nDays(M.ym)), k, c;
      if (M.bk) { k = M.bk[j][a]; return [{ t: C.mx[0], c: C.mc[0], y: k[0] + k[1] + k[2] }, { t: C.mx[2], c: C.mc[1], y: k[3] }, { t: C.mx[3], c: C.mc[2], y: x[2] - k[0] - k[1] - k[2] - k[3] - k[4] }, { t: C.mx[4], c: C.mc[3], y: k[4] }]; }
      for (k = 0; k < 48; k++) { c = x[0].charAt(k); y[neg(c) ? 1 : pi(c) >= 0 ? 0 : 2] += x[1][k]; tot += x[1][k]; }
      return [{ t: C.mx[0], c: C.mc[0], y: y[0] }, { t: C.mx[1], c: C.mc[0], p: 1, y: y[1] }, { t: C.mx[2], c: C.mc[1], y: y[2] }, { t: C.mx[3], c: C.mc[2], y: cap }, { t: C.mx[4], c: C.mc[3], y: x[2] - tot - cap }];
    }
    function mixHTML(M, j, a) {
      var L = mix(M, j, a).filter(function (x) { return rnd(Math.abs(x.y) / 100); }), up = 0;
      L.forEach(function (x) { if (x.y > 0) up += x.y; });
      return (up ? '<div class="mx" aria-hidden="true">' : '<div class="mx" hidden>') + L.filter(function (x) { return x.y > 0; }).map(function (x) { return '<i style="width:' + (x.y / up * 100).toFixed(2) + '%;background:' + (x.p ? 'repeating-linear-gradient(45deg,' + x.c + ' 0 3.6px,rgba(255,255,255,.7) 3.6px 6px)' : x.c) + '"></i>'; }).join('') + '</div>' +
        '<ul class="ml">' + L.map(function (x) { return '<li>' + sw(x.c, x.p) + esc(x.t) + ' <b>' + esc(dayVal(x.y)) + '</b></li>'; }).join('') + '</ul>';
    }
    // 電気の売り買いがマイナスの日に、訳を1行。前の日の値段で同じ時間に売り買いしたら黒字だった日（＝当てが外れた日）だけに出す。ほかの訳の日・前の日の値段が無い日には出さない
    // Y＝前の日の30分ごとの値段。1回の充電で買う電気は、1回に売れる電気の 1.25〜1.27倍（充電と送電で減る分）なので、多い方で見る
    function trade(M, j, a) { var x = M.days[j].a[a], s = 0, k; if (M.bk) return M.bk[j][a][3]; if (hasN(M, j, a)) return 0; for (k = 0; k < 48; k++) if ('CD'.indexOf(x[0].charAt(k)) >= 0) s += x[1][k]; return s; }
    function lossy(M, j, a) { var t = trade(M, j, a); return t < 0 && rnd(-t / 1000) > 0; }
    function lossHTML(M, j, a, Y) {
      var c = M.days[j].a[a][0], s = 0, k, q; if (!Y || !lossy(M, j, a)) return '';
      for (k = 0; k < 48; k++) { q = c.charAt(k); if (q === 'D') s += Y[k]; else if (q === 'C' || neg(q)) s -= Y[k] * 1.271; }
      return s > 0 ? '<p class="w">' + esc(C.loss) + '</p>' : '';
    }
    function ansHTML(M, j, a, last, isY, F) {
      var x = M.days[j], r = rank(M, j, a), h = holN(x), av = sum(M, a) / M.days.length;
      return '<p class="a"><span class="d">' + esc(dt(x.d, C.fdate)) + (h ? '<i class="hol">' + esc(h) + '</i>' : '') + (x.d === last ? '<i class="tg">' + esc(isY ? C.tag_y : C.tag_l) + '</i>' : '') + '</span> <span class="n"><b>' + esc(C.N[a]) + '</b> <strong>' + esc(dayVal(x.a[a][2])) + '</strong></span></p>' +
        '<p class="b">' + esc(fm(r.tie ? C.rank_t : C.rank, { n: C.lang === 'en' ? C.ord[r.n - 1] : r.n })) + '<span class="sp">' + esc(fm(C.avg, { m: +M.ym.slice(5), MM: C.MM[+M.ym.slice(5) - 1], v: dayVal(av) })) + '</span>' + (F ? cmp(x.a[a][2], F.days.filter(function (y) { return y.d === x.d; })[0].a[a][2], 1000) : '') + '</p>' + mixHTML(M, j, a);
    }
    // ---------------- 答え（1か月）
    function monHTML(M, a, F) {
      var v = M.days.map(function (x) { return x.a[a][2]; }), hi = v.indexOf(Math.max.apply(null, v)), lo = v.indexOf(Math.min.apply(null, v)), m = +M.ym.slice(5), o = { a: C.N[a], y: M.ym.slice(0, 4), m: m, MM: C.MM[m - 1] };
      return '<p class="a"><span class="d">' + esc(fm(C.mlabel, o)) + '</span> <span class="n"><b>' + esc(C.N[a]) + '</b> <strong>' + esc(moneyMan(rnd(sum(M, a) / 1e4))) + '</strong></span>' + (M.complete ? '' : ' <small>' + esc(fm(C.upto, { d: +M.upto.slice(8), mm: C.MM[m - 1].slice(0, 3) })) + '</small>') + '</p>' +
        '<p class="b">' + esc(fm(C.mhi, { d: dt(M.days[hi].d, C.md), v: dayVal(v[hi]) })) + '<span class="sp">' + esc(fm(C.mlo, { d: dt(M.days[lo].d, C.md), v: dayVal(v[lo]) })) + '</span>' + (F ? cmp(sum(M, a), sum(F, a), 1e4) : '') + '</p>';
    }
    // ---------------- 1日の図（同じ時刻の目盛りで重ねる: していた事の帯・30分ごとの稼ぎの棒）
    // 棒のいちばん上は、その管区のその月の最高で同じ（日を替えると、多い日と少ない日のちがいが棒の高さで分かる）
    function scale(M, a) { var mp = 1, mn = 0; M.days.forEach(function (x) { x.a[a][1].forEach(function (e) { if (e > mp) mp = e; if (-e > mn) mn = -e; }); }); return { mp: mp, mn: mn }; }
    // 上（稼ぎ・その月の最高まで）と下（その日に充電で払った分だけ）で TH を分け合う。払った分の無い日は、下を空けない
    var TH = 120, BH = 24, GAP = 7, PH = 30;      // PH＝電気の値段の線の高さ
    function ticks(mp, s) { var S = [5000, 10000, 20000, 50000, 100000, 200000, 500000, 1e6], i = 0, t = [], v; while (i < S.length - 1 && (mp / S[i] > 3.3 || S[i] * s < 17)) i++; for (v = S[i]; v <= mp; v += S[i]) t.push(v); return t; }
    function tickS(v) { return C.lang === 'en' ? '¥' + grp(v / 1000) + 'k' : fm(C.tick, { v: v / 1e4 }); }
    function paths(codes, box) {      // 色ごとに1本の path（軽くする）。box(k) が「M…z」を返す
      var seg = {}, o = '', pat = '', k, c, q;
      for (k = 0; k < 48; k++) { c = codes.charAt(k); q = col(c); seg[q] = (seg[q] || '') + box(k); if (neg(c)) pat += box(k); }
      for (q in seg) o += '<path fill="' + q + '" d="' + seg[q] + '"/>';
      return o + (pat ? '<path fill="url(#dy-st)" d="' + pat + '"/>' : '');
    }
    function chart(M, j, a, P) {
      var x = M.days[j].a[a], S = scale(M, a), low = Math.max(0, -Math.min.apply(null, x[1])), s = TH / (S.mp + low), T = ticks(S.mp, s), z = BH + GAP + PH + GAP + S.mp * s, H = z + Math.max(low * s, 4), g = '', o, seg = {}, k, e, h, c, q, pc = function (y) { return (y / H * 100).toFixed(2) + '%'; }, hi = P ? Math.max.apply(null, P.concat(0)) : 0, w = BH + GAP + PH, l = '';
      for (k = 0; k <= 24; k += 3) g += 'M' + k * 20 + ' 0v' + H;
      T.forEach(function (t) { g += 'M0 ' + fx(z - t * s) + 'h480'; });
      H = Math.round(H); z = +z.toFixed(1); o = '<svg viewBox="0 0 480 ' + H + '" height="' + H + '" preserveAspectRatio="none" aria-hidden="true"><path class="g" d="' + g + '"/>' + paths(x[0], function (i) { return 'M' + (i * 10 + 0.4) + ' 0h9.2v' + BH + 'h-9.2z'; });
      for (k = 0; k < 48; k++) { e = x[1][k]; if (!e) continue; h = Math.max(Math.abs(e) * s, 1.5); c = x[0].charAt(k); q = col(c); seg[q] = (seg[q] || '') + 'M' + (k * 10 + 1.2) + ' ' + fx(e > 0 ? z - h : z) + 'h7.6v' + fx(h) + 'h-7.6z'; }
      for (q in seg) o += '<path fill="' + q + '" d="' + seg[q] + '"/>';
      if (hi > 0) {      // 電気の値段（JEPX・その日のいちばん高い値段を上の端に）
        for (k = 0; k < 48; k++) l += (k ? 'V' : 'M0 ') + fx(w - P[k] / hi * (PH - 2)) + 'H' + (k + 1) * 10;
        o += '<path class="pa" d="' + l + 'V' + w + 'H0z"/><path class="pr" d="' + l + '"/>';
      }
      o += '<path class="g" d="M0 ' + w + 'h480"/><path class="z" d="M0 ' + z + 'h480"/></svg>';
      return '<div class="yx" aria-hidden="true"><b style="top:0">' + esc(C.y_band) + '</b><b class="yp" style="top:' + pc(BH + GAP - 1) + '">' + esc(C.y_price) + '<small>' + (hi > 0 ? esc(fm(C.price_hi, { v: fx(hi) })) : '') + '</small></b><b class="y2" style="top:' + pc(w + GAP) + '">' + esc(C.y_bar) + '</b>' + T.filter(function (t) { return t * s < S.mp * s - 15; }).map(function (t) { return '<i style="top:' + pc(z - t * s) + '">' + esc(tickS(t)) + '</i>'; }).join('') + '<i style="top:' + pc(z) + '">0</i></div>' +
        '<div class="pl" tabindex="0" role="slider" aria-label="' + esc(C.slot_aria) + '" aria-valuemin="0" aria-valuemax="47" aria-valuenow="0">' + o + '<span class="cur" aria-hidden="true"></span></div><span></span>' + hours();
    }
    function hours() { var o = '', h; for (h = 0; h <= 24; h += 3) o += '<i class="h' + h + '" style="left:' + h / 24 * 100 + '%">' + esc(h % 6 ? String(h) : fm(C.hour, { h: h })) + '</i>'; return '<div class="hx" aria-hidden="true">' + o + '</div>'; }
    // 触れた30分の中身（決まった1か所に出す）
    function slotHTML(M, j, a, k, isBest, P) {
      var x = M.days[j].a[a], c = x[0].charAt(k);
      return '<b class="t">' + hm(k) + '〜' + hm(k + 1) + '</b><span>' + sw(col(c), neg(c)) + esc(act(c)) + '</span><span class="e">' + esc(C.t_earn) + ' <b>' + esc(yen(x[1][k])) + '</b>' + (neg(c) ? esc(C.paid) : '') + '</span>' + (P ? '<span>' + esc(C.t_price) + ' <b>' + esc(fm(C.kwh, { v: String(P[k]) })) + '</b></span>' : '') + (isBest ? '<small>' + esc(C.best) + '</small>' : '');
    }
    // ---------------- 天気
    var WI = { s: '<circle cx="16" cy="16" r="6.5" fill="#F59E0B"/><path d="M16 3v4M16 25v4M3 16h4M25 16h4M6.8 6.8l2.8 2.8M22.4 22.4l2.8 2.8M6.8 25.2l2.8-2.8M22.4 9.6l2.8-2.8" stroke="#F59E0B" stroke-width="2.6" stroke-linecap="round"/>',
      c: '<path d="M9.5 25a6 6 0 0 1-.6-12 8 8 0 0 1 15.2 1.6A5.3 5.3 0 0 1 23.5 25z" fill="#94A3B8"/>',
      r: '<path d="M9.5 19.5a5.5 5.5 0 0 1-.6-11 8 8 0 0 1 15.2 1.5 4.8 4.8 0 0 1-.6 9.5z" fill="#7C8CA5"/><path d="M11 23l-1.5 5M17 23l-1.5 5M23 23l-1.5 5" stroke="#2563EB" stroke-width="2.6" stroke-linecap="round"/>',
      n: '<path d="M9.5 19.5a5.5 5.5 0 0 1-.6-11 8 8 0 0 1 15.2 1.5 4.8 4.8 0 0 1-.6 9.5z" fill="#94A3B8"/><g fill="#38A3E0"><circle cx="10" cy="25" r="2"/><circle cx="16.5" cy="28" r="2"/><circle cx="22.5" cy="24.5" r="2"/></g>',
      f: '<path d="M5 10h22M5 16h22M5 22h22" stroke="#94A3B8" stroke-width="3" stroke-linecap="round"/>' };
    function skyHTML(M, j, a, last) {
      var x = M.days[j].a[a], t = x[5], wait = days(M.days[j].d, last) <= C.WAIT;
      function tile(k, v, s, ic) { return '<li>' + (ic || '') + '<span><small>' + esc(C[k]) + '</small><b>' + esc(v) + '</b>' + (s ? '<em>' + esc(s) + '</em>' : '') + '</span></li>'; }
      return tile('k_wx', x[3] ? x[3][C.li] : wait ? C.wait : C.none, '', WI[x[4]] ? '<svg viewBox="0 0 32 32" width="28" height="28" fill="none" aria-hidden="true" focusable="false">' + WI[x[4]] + '</svg>' : '') +
        tile('k_temp', t ? fm(C.temp, { a: f1(t[0]) }) : '—', t ? fm(C.temp2, { h: f1(t[1]), l: f1(t[2]) }) : '') +
        tile('k_sun', has(x[6]) ? fm(C.sun, { s: fx(x[6]) }) : '—', C.k_rain + ' ' + (has(x[7]) ? fm(C.rain, { r: fx(x[7]) }) : '—')) +
        tile('k_pv', has(x[8]) ? fm(C.pv, { v: grp(rnd(x[8])) }) : wait ? C.wait : C.none, C.pv_s);
    }
    // ---------------- その月の毎日の棒
    function barsHTML(M, a, j) {
      var v = M.days.map(function (x) { return x.a[a][2]; }), mx = Math.max.apply(null, v.concat(1)), mn = Math.max(0, -Math.min.apply(null, v)), zb = mn ? Math.max(mn / (mx + mn) * 100, 3) : 0, n = nDays(M.ym), o = '', d, i = {}, iso, x, h, s, k;
      M.days.forEach(function (y, q) { i[+y.d.slice(8)] = q; });
      for (d = 1; d <= n; d++) {
        iso = M.ym + '-' + (d < 10 ? '0' : '') + d; k = i[d];
        if (k === undefined) { o += '<span class="cb na' + wcls(iso) + '"><span class="bw"></span><span class="dn">' + d + '</span></span>'; continue; }
        x = M.days[k]; s = v[k]; h = Math.max(s > 0 ? s / mx * (100 - zb) : mn ? -s / mn * zb : 0, 1.5);
        o += '<button type="button" class="cb' + wcls(iso, x.hol) + (k === j ? ' on' : '') + '" data-j="' + k + '" aria-pressed="' + (k === j) + '" aria-label="' + esc(dt(iso, C.rdate) + ' ' + dayVal(s)) + '" title="' + esc(dt(iso, C.rdate) + ' ' + dayVal(s)) + '"><span class="bw"><i class="br' + (s < 0 ? ' ng' : '') + '" style="bottom:' + fx(s < 0 ? Math.max(zb - h, 0) : zb) + '%;height:' + fx(h) + '%"></i></span><span class="dn">' + d + '</span></button>';
      }
      return '<p class="dh">' + esc(fm(C.bars_h, { a: C.N[a], m: +M.ym.slice(5), MM: C.MM[+M.ym.slice(5) - 1] })) + '<small>' + esc(C.bars_s) + '</small></p><div class="mcs" style="grid-template-columns:repeat(' + n + ',minmax(0,1fr))">' + o + '</div>';
    }
    // ---------------- 1か月をならべる（日×48の30分の色の表）
    function gridHTML(M, a, j) {
      var n = M.days.length, v = M.days.map(function (x) { return x.a[a][2]; }), mx = Math.max.apply(null, v.concat(1)), seg = {}, pat = '', lab = '', bar = '', k, c, q, cnt = [], g = '', sh = '', y, ord = [];
      M.days.forEach(function (x, r) {
        for (k = 0; k < 48; k++) {
          c = x.a[a][0].charAt(k); q = col(c); var b = 'M' + (k * 10 + 0.4) + ' ' + (r * 10 + 0.5) + 'h9.2v9h-9.2z'; seg[q] = (seg[q] || '') + b; if (neg(c)) pat += b;
          cnt[k] = cnt[k] || {}; cnt[k][q] = (cnt[k][q] || 0) + 1;
        }
        lab += '<i class="' + (wcls(x.d, x.hol) + (r === j ? ' on' : '')).trim() + '">' + esc(dt(x.d, C.gday)) + '</i>';
        bar += '<i' + (r === j ? ' class="on"' : '') + '><s style="--w:' + (Math.max(v[r], 0) / mx).toFixed(3) + '"></s><b' + (v[r] < 0 ? ' class="mi"' : '') + '>' + esc(dayVal(v[r])) + '</b></i>';
      });
      for (q in seg) g += '<path fill="' + q + '" d="' + seg[q] + '"/>';
      ord = C.pc.concat([C.cd, C.cc, C.ci]);
      for (k = 0; k < 48; k++) { y = 100; ord.forEach(function (w) { var h = (cnt[k][w] || 0) / n * 100; if (h) { y -= h; sh += '<path fill="' + w + '" d="M' + (k * 10 + 0.4) + ' ' + y.toFixed(2) + 'h9.2v' + h.toFixed(2) + 'h-9.2z"/>'; } }); }
      return '<div class="gt" style="--n:' + n + '"><span></span>' + hours() + '<span class="gh">' + esc(C.g_day) + '</span>' +
        '<div class="gl" aria-hidden="true">' + lab + '</div><div class="gp" tabindex="0" role="application" aria-label="' + esc(C.g_aria) + '"><svg viewBox="0 0 480 ' + n * 10 + '" preserveAspectRatio="none" aria-hidden="true">' + g + (pat ? '<path fill="url(#dy-st)" d="' + pat + '"/>' : '') + '</svg><span class="gc" aria-hidden="true"></span></div><div class="gb" aria-hidden="true">' + bar + '</div>' +
        '<span class="gs">' + esc(C.g_share) + '</span><div class="gq" aria-hidden="true"><svg viewBox="0 0 480 100" preserveAspectRatio="none">' + sh + '</svg></div><span class="gs2">' + esc(C.g_share2) + '</span></div>';
    }
    // ---------------- この月の全部の日の行（開いた時に描く）
    function rowsHTML(M, a, last, isY) {
      var S = scale(M, a), s = 62 / (S.mp + S.mn), z = +(30 + S.mp * s).toFixed(1), H = Math.round(z + Math.max(S.mn * s, 2));
      return M.days.map(function (x, j) {
        var y = x.a[a], h = holN(x), g = '', o, seg = {}, k, e, q, b, t = y[5], wait = days(x.d, last) <= C.WAIT;
        for (k = 0; k <= 24; k += 6) g += 'M' + k * 20 + ' 0v' + H;
        o = '<path class="g" d="' + g + '"/>' + paths(y[0], function (i) { return 'M' + (i * 10 + 0.4) + ' 0h9.2v22h-9.2z'; });
        for (k = 0; k < 48; k++) { e = y[1][k]; if (!e) continue; b = Math.max(Math.abs(e) * s, 0.8); q = col(y[0].charAt(k)); seg[q] = (seg[q] || '') + 'M' + (k * 10 + 1.4) + ' ' + fx(e > 0 ? z - b : z) + 'h7.2v' + fx(b) + 'h-7.2z'; }
        for (q in seg) o += '<path fill="' + q + '" d="' + seg[q] + '"/>';
        return '<div class="drow" data-j="' + j + '"><div class="nm"><span class="dt' + wcls(x.d, x.hol) + '">' + esc(dt(x.d, C.rdate)) + '</span>' + (h ? '<span class="hol">' + esc(h) + '</span>' : '') + (x.d === last ? '<span class="tg">' + esc(isY ? C.tag_y : C.tag_l) + '</span>' : '') + '</div><div class="sv">' + esc(dayVal(y[2])) + '</div><div class="wx">' +
          '<span><b>' + esc(C.k_wx) + '</b> ' + esc(y[3] ? y[3][C.li] : wait ? C.wait : C.none) + '</span><span><b>' + esc(C.k_temp) + '</b> ' + (t ? esc(fm(C.temp, { a: f1(t[0]) }) + ' ' + fm(C.temp2p, { h: f1(t[1]), l: f1(t[2]) })) : '—') + '</span>' +
          '<span><b>' + esc(C.k_sun) + '</b> ' + esc(has(y[6]) ? fm(C.sun, { s: fx(y[6]) }) : '—') + ' <b>' + esc(C.k_rain) + '</b> ' + esc(has(y[7]) ? fm(C.rain, { r: fx(y[7]) }) : '—') + '</span><span><b>' + esc(C.k_pv) + '</b> ' + esc(has(y[8]) ? fm(C.pv, { v: grp(rnd(y[8])) }) : wait ? C.wait : C.none) + '</span></div>' +
          '<div class="dm"><svg viewBox="0 0 480 ' + H + '" height="' + H + '" preserveAspectRatio="none" role="img" aria-label="' + esc(dt(x.d, C.rdate) + ' ' + dayVal(y[2])) + '">' + o + '<path class="z" d="M0 ' + z + 'h480"/></svg>' + (j === M.days.length - 1 || j % 7 === 6 ? hours() : '') + '</div></div>';
      }).join('');
    }
    // ---------------- 自分の値段で申し込む。B＝<月>-bid.json・t＝日の番号・q＝商品の番号・x＝値段（円）。数は全部 B の中の物を引くだけ
    function kn(B, q) { return C.pn['1234'.indexOf(B.kinds[q][0])] || C.pn[4]; }
    function topOf(B, q) { var t = 1; B.days.forEach(function (d) { t = Math.max(t, d.top[q]); }); return t; }
    function yn(x) { return fm(C.price, { v: x }); }
    function few(D) { return !D; }
    function bidDay(B, t, a, q, x) {      // その日・その値段: st＝0 出せる・1 取引が少ない・2 その日の上限より高い
      var K0 = B.a[a][q], p = K0.p[t];
      return few(p) ? { st: 1 } : x > p.length ? { st: 2, top: B.days[t].top[q] } : { st: 0, p: p[x - 1], y: K0.y[t][x - 1], n: K0.n[t], b: K0.b[t] };
    }
    function bidWhy(B, r) { return fm(r.st === 1 ? C.b_few : C.b_over, { n: B.min_trades, v: yn(r.top) }); }
    function bidAns(B, t, a, q, x) {
      var r = bidDay(B, t, a, q, x), m = B.a[a][q].m, d = B.days[t].d, mo = +B.ym.slice(5), o = { d: dt(d, C.rdate), k: kn(B, q), x: yn(x), m: mo, MM: C.MM[mo - 1] };
      return '<p class="a"><span class="d">' + esc(dt(d, C.fdate)) + '</span> <span class="n"><b>' + esc(C.N[a]) + '</b></span> <span class="w">' + esc(fm(C.b_ask, o)) + '</span> <span class="n"><strong>' + esc(r.st ? '—' : dayVal(r.y)) + '</strong></span></p>' +
        '<p class="b">' + (r.st ? '<span>' + esc(bidWhy(B, r)) + '</span>' : '<span>' + esc(fm(C.b_p, { p: r.p, n: r.n })) + '</span><span class="sp">' + esc(fm(C.b_best, { x: yn(r.b[0]), n: r.b[1] })) + '</span>') + '</p>' +
        '<p class="b">' + (m ? '<span>' + esc(fm(C.b_mon, { m: mo, MM: o.MM, n: m.days, x: o.x, v: moneyMan(rnd(m.y[Math.min(x, m.y.length) - 1] / 1e4)) })) + '</span><span class="sp">' + esc(fm(C.b_mbest, { x: yn(m.b[0]), n: grp(m.b[1]), v: moneyMan(rnd(m.y[m.b[0] - 1] / 1e4)) })) + '</span>' : '<span>' + esc(C.b_nomon) + '</span>') + '</p>' +
        (B.kinds[q][0] === '2' || B.kinds[q][0] === '3' ? '<p class="b k">' + esc(C.b_firm) + '</p>' : '');
    }
    function ramp(A, Z, t) { return '#' + A.map(function (c, k) { return ('0' + rnd(c + (Z[k] - c) * t).toString(16)).slice(-2); }).join(''); }
    function tint(v, mx, by) { return by ? ramp([227, 236, 253], [29, 78, 216], v / 100) : v <= 0 ? '#C9D0DC' : ramp([249, 227, 240], [176, 36, 126], Math.ceil(v / mx * 16) / 16); }
    function prAx(T) {      // 値段の目盛り: 10円までは全部・それより多い時は5円か10円ごと
      var o = '', x, st = T <= 10 ? 1 : T <= 20 ? 5 : 10;
      for (x = 1; x <= T; x++) if (x === 1 || x % st === 0) o += '<i' + (x === T && T > 20 ? ' class="e"' : '') + ' style="left:' + ((x - .5) / T * 100).toFixed(2) + '%">' + (x === 1 || x === T || st > 1 ? esc(yn(x)) : x) + '</i>';
      return '<div class="hx px" aria-hidden="true">' + o + '</div>';
    }
    function bidGrid(B, t, a, q, x, by) {
      var X = B.a[a][q], T = topOf(B, q), n = B.days.length, seg = {}, g = '', lab = '', bar = '', ov = '', mx = 1, top1 = 1, k, c;
      X.y.forEach(function (y) { if (y) mx = Math.max(mx, Math.max.apply(null, y)); });
      B.days.forEach(function (d, r) { var e = bidDay(B, r, a, q, x); if (!e.st) top1 = Math.max(top1, by ? 100 : e.y); });
      B.days.forEach(function (d, r) {
        var e = bidDay(B, r, a, q, x), P = X.p[r], v = e.st ? 0 : by ? e.p : e.y;
        if (few(P)) ov += '<em style="top:' + r / n * 100 + '%">' + esc(C.b_few1) + '</em>';
        else {
          for (k = 0; k < P.length; k++) { c = tint(by ? P[k] : X.y[r][k], mx, by); seg[c] = (seg[c] || '') + 'M' + (k * 10 + .3) + ' ' + (r * 10 + .5) + 'h9.4v9h-9.4z'; }
          ov += '<u style="left:' + ((X.b[r][0] - .5) / T * 100).toFixed(2) + '%;top:' + ((r + .5) / n * 100).toFixed(2) + '%"></u>';
        }
        lab += '<i class="' + (wcls(d.d, 0) + (r === t ? ' on' : '')).trim() + '">' + esc(dt(d.d, C.gday)) + '</i>';
        bar += '<i' + (r === t ? ' class="on"' : '') + '><s style="--w:' + (Math.max(v, 0) / top1).toFixed(3) + '"></s><b' + (v < 0 ? ' class="mi"' : '') + '>' + esc(e.st ? '—' : by ? e.p + '%' : dayVal(e.y)) + '</b></i>';
      });
      for (c in seg) g += '<path fill="' + c + '" d="' + seg[c] + '"/>';
      return '<div class="gt bd' + (by ? ' sh' : '') + '" style="--n:' + n + '"><span></span>' + prAx(T) + '<span class="gh">' + esc(fm(by ? C.b_colp : C.b_coly, { x: yn(x) })) + '</span>' +
        '<div class="gl" aria-hidden="true">' + lab + '</div><div class="gp" tabindex="0" role="application" aria-label="' + esc(C.b_aria) + '"><svg viewBox="0 0 ' + T * 10 + ' ' + n * 10 + '" preserveAspectRatio="none" aria-hidden="true">' + g + '</svg><div class="ov" aria-hidden="true">' + ov + '</div>' +
        '<span class="gx" aria-hidden="true" style="left:' + (x - 1) / T * 100 + '%;width:' + 100 / T + '%"></span><span class="gc" aria-hidden="true"></span></div><div class="gb" aria-hidden="true">' + bar + '</div></div>';
    }
    // 右の2つ: その値段で買われた割合（時刻ごと・その月のまとめ）と、値段ごとのその月の合計
    function bidSide(B, a, q, x) {
      var X = B.a[a][q], T = topOf(B, q), m = X.m, h = X.h && X.h[x - 1], mo = +B.ym.slice(5), o = { m: mo, MM: C.MM[mo - 1], x: yn(x), n: m ? m.days : 0 }, g = '', k, s = '', y, hi, lo, z, v;
      if (h) for (k = 0; k < 48; k++) g += h[k] === null ? '<path fill="#E9EDF3" d="M' + (k * 10 + 1) + ' 0h8v100h-8z"/>' : h[k] ? '<path fill="#1D4ED8" d="M' + (k * 10 + 1) + ' ' + (100 - h[k]) + 'h8v' + h[k] + 'h-8z"/>' : '';
      s = '<p class="dh">' + esc(fm(C.b_h, o)) + '<small>' + esc(fm(C.b_h2, o)) + '</small></p>' + (h ? '<div class="bh"><div class="by" aria-hidden="true"><i style="top:0">100%</i><i style="top:50%">50</i><i style="top:100%">0</i></div><div class="bp"><svg viewBox="0 0 480 100" preserveAspectRatio="none" role="img" aria-label="' + esc(fm(C.b_h, o)) + '"><path class="g" d="M0 0h480M0 50h480"/>' + g + '<path class="z" d="M0 100h480"/></svg></div><span></span>' + hours() + '</div>' : '<p class="bn">' + esc(fm(C.b_noh, { n: B.min_days })) + '</p>');
      if (!m) return s;
      hi = Math.max.apply(null, m.y.concat(1)); lo = Math.min.apply(null, m.y.concat(0)); z = hi / (hi - lo) * 100; g = '';
      for (k = 1; k <= m.y.length; k++) { v = Math.abs(m.y[k - 1]) / (hi - lo) * 100; g += '<path fill="' + (k === x ? '#B0247E' : m.y[k - 1] < 0 ? '#C9D0DC' : '#DFA9CB') + '" d="M' + ((k - 1) * 10 + 1) + ' ' + (m.y[k - 1] >= 0 ? z - v : z).toFixed(2) + 'h8v' + Math.max(v, .6).toFixed(2) + 'h-8z"/>'; }
      return s + '<p class="dh s2">' + esc(fm(C.b_m, o)) + '<small>' + esc(fm(C.b_m2, { x: yn(m.b[0]) })) + '</small></p><div class="bm" data-t="' + T + '"><svg viewBox="0 0 ' + T * 10 + ' 100" preserveAspectRatio="none" role="img" aria-label="' + esc(fm(C.b_m, o)) + '">' + g + '<path class="z" d="M0 ' + z.toFixed(2) + 'h' + T * 10 + '"/></svg>' + prAx(T) + '</div>';
    }
    function bidCell(B, r, a, q, x) { var e = bidDay(B, r, a, q, x); return '<b class="t">' + esc(dt(B.days[r].d, C.rdate)) + ' ' + esc(yn(x)) + '</b>' + (e.st ? '<span>' + esc(bidWhy(B, e)) + '</span>' : '<span>' + esc(fm(C.b_p, { p: e.p, n: e.n })) + '</span><span class="e">' + esc(C.b_get) + ' <b>' + esc(dayVal(e.y)) + '</b></span>'); }
    function dayOpts(M, j, last, isY) { return M.days.map(function (x, k) { return '<option value="' + k + '"' + (k === j ? ' selected' : '') + '>' + esc(dt(x.d, C.dopt) + (x.d === last ? isY ? C.dopt_y : '' : '')) + '</option>'; }).join(''); }
    function monOpts(ms, ym) { return ms.map(function (m) { return '<option value="' + m + '"' + (m === ym ? ' selected' : '') + '>' + esc(dt(m + '-01', C.mopt)) + '</option>'; }).join(''); }
    function fills(M, j) { var v = vals(M, j), hi = Math.max.apply(null, v), lo = Math.min.apply(null, v), A = [249, 227, 240], B = [176, 36, 126]; return v.map(function (x) { var t = hi > lo ? (x - lo) / (hi - lo) : 0; return '#' + A.map(function (c, k) { return ('0' + rnd(c + (B[k] - c) * t).toString(16)).slice(-2); }).join('').toUpperCase(); }); }
    [['rnd', rnd], ['fm', fm], ['dt', dt], ['hm', hm], ['esc', esc], ['col', col], ['neg', neg], ['act', act], ['sw', sw], ['dayVal', dayVal], ['yen', yen], ['vals', vals], ['sum', sum], ['mix', mix], ['top', top], ['best', best], ['rank', rank], ['ansHTML', ansHTML], ['lossHTML', lossHTML], ['lossy', lossy], ['monHTML', monHTML], ['chart', chart], ['slotHTML', slotHTML], ['skyHTML', skyHTML],
      ['barsHTML', barsHTML], ['gridHTML', gridHTML], ['rowsHTML', rowsHTML], ['dayOpts', dayOpts], ['monOpts', monOpts], ['fills', fills], ['scale', scale], ['conv', conv], ['split', split], ['hasN', hasN], ['nb', nb], ['kn', kn], ['topOf', topOf], ['yn', yn], ['bidDay', bidDay], ['bidAns', bidAns], ['bidGrid', bidGrid], ['bidSide', bidSide], ['bidCell', bidCell]].forEach(function (x) { K[x[0]] = x[1]; });
    return K;
  }
  if (typeof document === 'undefined') { module.exports = kit; return; }      // node（焼く時・試験）

  // ================================================================ 動き
  function start(R) {
    var C = JSON.parse(R.querySelector('.sim-text').textContent), K = kit(C), base = R.getAttribute('data-src'), $ = function (s) { return R.querySelector(s); }, $$ = function (s) { return Array.prototype.slice.call(R.querySelectorAll(s)); };
    var PRE = ['11111', '10010', '00010'], MODE = ['', 'month', 'bid'];
    // raw＝全部の市場の月・M＝いま描く月（選んだ市場）・B＝自分の値段の月・J＝電気の値段の月
    var cache = {}, idx = null, raw = null, M = null, B = null, J = null, j = 0, a = 0, k = -1, hov = -1, mode = 0, busy = 0, drawnRows = '', drawnGrid = '', cell = null, st = { m: PRE[0], ng: true }, bid = { q: 0, x: 0, by: 0, mine: false };
    var selM = $('.dy-m .sim-ym'), selD = $('.dy-d select'), selA = $('.dy-a select'), mP = $('.dy-m .sim-prev'), mN = $('.dy-m .sim-next'), dP = $('.dy-d .sim-prev'), dN = $('.dy-d .sim-next'), aP = $('.dy-a .sim-prev'), aN = $('.dy-a .sim-next'), one = $('.dy-one'), mon = $('.dy-mon'), own = $('.dy-bid'), all = $('details.dy-all'), slot = $('.dy-slot'), copy = $('.sim-copy'), last = $('.sim-reset'), sws = $$('.sim-sw'), rng = $('.dy-gx input');
    function yest() { return new Date(Date.now() + 9 * 3600e3 - 864e5).toISOString().slice(0, 10); }
    function isY() { return idx.last === yest(); }
    function get(f) {      // f＝月（2026-12）か、sim/ の下の名前
      if (!cache[f]) {
        cache[f] = fetch(base + f + '.json', { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) { if (!d || !d.days || !d.days.length) throw new Error('bad'); return d; });
        cache[f].catch(function () { delete cache[f]; });
      }
      return cache[f];
    }
    function works() { return st.m.charAt(3) === '1' && st.m.slice(0, 3) !== '000'; }
    function plain() { return st.m === PRE[0] && (st.ng || !works()); }      // 全部の市場・ネガポジをやる＝いちばん軽いファイルだけで描ける
    function none() { return st.m === '00000' && mode < 2; }
    function price() { return J && J.ym === M.ym && J.days.filter(function (x) { return x.d === M.days[j].d; })[0]; }
    function P() { var p = price(); return p ? p.a[a] : null; }
    function url() { return location.origin + location.pathname + '?d=' + M.days[j].d + '&a=' + window.SIM.AREAS[a] + (mode ? '&view=' + MODE[mode] : '') + '&m=' + st.m + (st.ng ? '' : '&ng=0') + (mode === 2 && B ? '&k=' + B.kinds[bid.q][0] + '&x=' + bid.x + (bid.by ? '&c=p' : '') : ''); }
    function addr() { try { history.replaceState(history.state, '', url() + location.hash); } catch (e) { /* 住所を替えられなくても図はそのまま */ } }
    function setSlot(n, pin) {
      var b = K.best(M.days[j].a[a]), pl = $('.dy-ch .pl'), cur = $('.dy-ch .cur');
      if (pin) k = n; else hov = n;
      n = hov >= 0 ? hov : k >= 0 ? k : b;
      cur.style.left = n / 48 * 100 + '%'; slot.innerHTML = K.slotHTML(M, j, a, n, n === b && M.days[j].a[a][1][b] > 0, P());
      pl.setAttribute('aria-valuenow', n); pl.setAttribute('aria-valuetext', K.hm(n) + '–' + K.hm(n + 1) + ' ' + K.act(M.days[j].a[a][0].charAt(n)) + ' ' + K.yen(M.days[j].a[a][1][n]));
    }
    function setCell(r, c) {
      cell = r < 0 ? null : { r: r, c: c };
      var g = $('.dy-mon .gc'), s = $('.dy-mon .dy-gslot'); if (!g) return;
      g.style.display = cell ? 'block' : 'none';
      if (!cell) { s.textContent = C.g_hint; return; }
      g.style.left = c / 48 * 100 + '%'; g.style.top = r / M.days.length * 100 + '%'; g.style.height = 100 / M.days.length + '%';
      var x = M.days[r], q = x.a[a][0].charAt(c);
      s.innerHTML = '<b class="t">' + K.esc(K.dt(x.d, C.md)) + ' ' + K.hm(c) + '〜' + K.hm(c + 1) + '</b><span>' + K.sw(K.col(q), K.neg(q)) + K.esc(K.act(q)) + '</span><span class="e">' + K.esc(C.t_earn) + ' <b>' + K.esc(K.yen(x.a[a][1][c])) + '</b></span>';
    }
    // 自分の値段の表の1ます（c＝値段−1）
    function setBid(r, c) {
      cell = r < 0 ? null : { r: r, c: c };
      var g = $('.dy-bid .gc'), s = $('.dy-bid .dy-gslot'); if (!g) return;
      g.style.display = cell ? 'block' : 'none';
      if (!cell) { s.textContent = C.b_hint; return; }
      var T = K.topOf(B, bid.q);
      g.style.width = 100 / T + '%'; g.style.left = c / T * 100 + '%'; g.style.top = r / B.days.length * 100 + '%'; g.style.height = 100 / B.days.length + '%';
      s.innerHTML = K.bidCell(B, r, a, bid.q, c + 1);
    }
    function bt() { var d = M.days[j].d, n = B.days.length - 1; B.days.forEach(function (x, q) { if (x.d === d) n = q; }); return n; }
    function rows() { if (!all.open || !M) return; var key = M.ym + a + M.days.length + st.m + st.ng; if (drawnRows !== key) { drawnRows = key; $('.drows').innerHTML = K.rowsHTML(M, a, idx.last, isY()); } $$('.drow').forEach(function (x, n) { x.classList.toggle('on', n === j); }); }
    function press(name, i) { $$('[data-seg="' + name + '"] button').forEach(function (b, n) { b.setAttribute('aria-pressed', n === i ? 'true' : 'false'); }); }
    function board(y) {
      var mi = idx.months.indexOf(M.ym), w = works(), T;
      selM.innerHTML = K.monOpts(idx.months, M.ym); selD.innerHTML = K.dayOpts(M, j, idx.last, y); selA.selectedIndex = a;
      mP.disabled = mi <= 0; mN.disabled = mi >= idx.months.length - 1; dP.disabled = mi <= 0 && j === 0; dN.disabled = M.days[j].d === idx.last; aP.disabled = a === 0; aN.disabled = a === 8;
      last.disabled = M.days[j].d === idx.last && a === K.top(raw, raw.days.length - 1) && plain() && st.ng && !bid.mine && !bid.by;
      press('mode', mode); press('preset', PRE.indexOf(st.m)); press('ng', st.ng ? 0 : 1); press('kind', bid.q); press('by', bid.by);
      sws.forEach(function (b, n) { b.setAttribute('aria-checked', st.m.charAt(n) === '1' ? 'true' : 'false'); });
      $('.sim-gn').classList.toggle('dis', !w); $$('.sim-gn button').forEach(function (b) { b.disabled = !w; }); $('.sim-gn .sim-why').textContent = w ? '' : C.ng_why;
      $('.dy-gm').hidden = $('.sim-gn').hidden = mode === 2; $$('.dy-gk,.dy-gx,.dy-gc').forEach(function (g) { g.hidden = mode !== 2; });
      if (mode === 2 && B) { T = K.topOf(B, bid.q); rng.max = T; rng.value = bid.x; rng.setAttribute('aria-valuetext', K.yn(bid.x)); rng.style.setProperty('--p', (T > 1 ? (bid.x - 1) / (T - 1) * 100 : 0) + '%'); $('.dy-gx .px-v').textContent = K.yn(bid.x); $('.dy-gx .mi').disabled = bid.x <= 1; $('.dy-gx .pu').disabled = bid.x >= T; }
    }
    function drawBid() {
      var t = bt();
      $('.dy-bid .bg').innerHTML = K.bidGrid(B, t, a, bid.q, bid.x, bid.by); $('.dy-bid .bs').innerHTML = K.bidSide(B, a, bid.q, bid.x); $('.dy-bid .bl i').style.background = bid.by ? 'linear-gradient(90deg,#E3ECFD,#1D4ED8)' : ''; $('.dy-bid .bl .nm').textContent = bid.by ? C.b_lgp : C.b_lgy;
      setBid(-1);
    }
    function draw() {
      var y = isY(), f = K.fills(M, j), foc = document.activeElement, fj = foc && foc.classList && foc.classList.contains('cb') ? foc.getAttribute('data-j') : null, F = plain() ? null : raw, z = none();
      hov = -1; if (mode === 2 && B) price0();
      board(y);
      $('.dy-cap').textContent = mode === 2 ? C.bcap : mode ? C.mcap : C.cap; $('.dy-sub').innerHTML = K.nb(mode === 2 ? C.bsub : K.fm(C.sub, { k: st.m === PRE[0] ? C.k_all : C.k_some }));
      $('.sim-ans').innerHTML = z ? '<p class="a">' + K.esc(C.nomk) + '</p>' : mode === 2 ? K.bidAns(B, bt(), a, bid.q, bid.x) : mode ? K.monHTML(M, a, F) : K.ansHTML(M, j, a, idx.last, y, F);
      R.classList.toggle('mon', mode === 1); one.hidden = !!mode || z; mon.hidden = mode !== 1 || z; own.hidden = mode !== 2; all.hidden = mode === 2 || z;
      if (mode === 2) drawBid();
      else if (mode) { var key = M.ym + a + j + st.m + st.ng; if (drawnGrid !== key) { drawnGrid = key; $('.dy-grid').innerHTML = K.gridHTML(M, a, j); } setCell(-1); }
      else {
        $('.dy-ch').innerHTML = K.chart(M, j, a, P()); setSlot(-1); $('.dy-sky').innerHTML = K.skyHTML(M, j, a, idx.last); $('.dy-bars').innerHTML = K.barsHTML(M, a, j);
        $$('.sim-a').forEach(function (g) { var n = +g.getAttribute('data-i'); g.setAttribute('fill', f[n]); g.classList.toggle('on', n === a); });
        $$('.sim-l').forEach(function (g) { g.querySelector('.v').textContent = K.dayVal(M.days[j].a[+g.getAttribute('data-i')][2]); });
      }
      all.querySelector('.sim-open-t').textContent = K.fm(C.all, { n: M.days.length });
      rows(); R.setAttribute('data-d', M.days[j].d); R.setAttribute('data-a', a);
      if (window.SIM.dock) window.SIM.dock([K.dt(mode === 1 ? M.ym + '-01' : M.days[j].d, mode === 1 ? C.mlabel : C.md), C.N[a]].concat(mode === 2 ? [K.kn(B, bid.q) + ' ' + K.yn(bid.x)] : plain() ? [] : [C.k_some]).join(C.lang === 'en' ? ' · ' : '・'));
      if (fj !== null) { var b = $('.cb[data-j="' + (j) + '"]'); if (b) b.focus({ preventScroll: true }); }
    }
    // 値段: 自分で決めた値段が、その月・その商品の上限より高ければ上限へ。まだ決めていない時は、その月に後から見ていちばん多かった値段から始める
    function price0() { var T = K.topOf(B, bid.q), m = B.a[a][bid.q].m; bid.x = bid.mine ? Math.max(1, Math.min(T, bid.x)) : m ? m.b[0] : Math.min(5, T); }
    // na＝管区・ym＝月・want＝日の番号（YYYY-MM-DD の日。無い日はその月の最後の日）。先に要るファイルを読み、全部そろってから替える
    function go(na, ym, want, quiet) {
      var me = ++busy, md = mode, m = st.m, ng = st.ng, pl = plain(); R.setAttribute('aria-busy', 'true');
      return get(ym).then(function (d) {      // 充電しながら待機した日が在る月は、内訳を分けるために sim/ も読む（読めなければ、分けずに出す）
        var ng1 = pl && md === 0 && d.days.some(function (x) { return /[a-e]/.test(x.a[na][0]) && (+x.d.slice(8) === want || want > 31); });
        return Promise.all([d, !pl ? get('sim/' + ym) : ng1 && !d.bk ? get('sim/' + ym).catch(function () { return null; }) : null, md === 2 ? get('sim/' + ym + '-bid') : null]);
      }).then(function (x) {
        if (me !== busy) return false;      // 後から押した方だけを描く
        var n, d;
        if (!M || raw !== x[0] || M.key !== m + ng) { d = pl ? x[0] : K.conv(x[0], x[1], m, ng); d.key = m + ng; if (pl) d.key = m + true; raw = x[0]; } else d = M;
        if (pl && x[1] && !x[0].bk && x[1].days.length === x[0].days.length) x[0].bk = K.split(x[0], x[1], x[1].sets.indexOf('1111'));
        if (md === 2) B = x[2];
        n = d.days.length - 1; d.days.forEach(function (y, q) { if (+y.d.slice(8) === want) n = q; });
        if (!M || M.ym !== d.ym || n !== j) k = -1;
        M = d; j = n; a = na; R.removeAttribute('aria-busy'); draw();
        window.SIM.set(quiet ? { ym: M.ym } : { area: a, ym: M.ym }); if (!quiet) { addr(); flash(); } near(); line(); why(); return true;
      }, function (e) { if (me === busy) { R.removeAttribute('aria-busy'); if (M) { $('.sim-ans').innerHTML = '<p class="a">' + K.esc(C.err) + '</p>'; } } if (!M) throw e; return false; });
    }
    // 電気の値段の線は、図を描いた後に読む（読めなければ線だけ出ない）
    function line() { if (J && J.ym === M.ym) return; var ym = M.ym; get('sim/' + ym + '-jepx').then(function (d) { if (M.ym !== ym) return; J = d; J.ym = ym; if (!mode && !none()) { var foc = document.activeElement === $('.dy-ch .pl'); $('.dy-ch').innerHTML = K.chart(M, j, a, P()); setSlot(-1); if (foc) $('.dy-ch .pl').focus({ preventScroll: true }); } }, function () { /* 線だけ出ない */ }); }
    // 売り買いがマイナスの日の訳（前の日の値段は、月の1日だけ前の月のファイルから）
    function why() {
      if (mode || none() || !K.lossy(M, j, a)) return;
      var d = new Date(Date.parse(M.days[j].d) - 864e5).toISOString().slice(0, 10), ym = d.slice(0, 7), M0 = M, j0 = j, a0 = a; if (idx.months.indexOf(ym) < 0) return;
      get('sim/' + ym + '-jepx').then(function (P) {
        if (M !== M0 || j !== j0 || a !== a0 || mode || none() || $('.sim-ans .w')) return;
        var y = P.days.filter(function (x) { return x.d === d; })[0]; if (y) $('.sim-ans').insertAdjacentHTML('beforeend', K.lossHTML(M, j, a, y.a[a]));
      }, function () { /* 訳の1行だけ出ない */ });
    }
    function flash() { var e = $('.sim-ans'); e.classList.remove('chg'); void e.offsetWidth; e.classList.add('chg'); }
    function near() { [-1, 1].forEach(function (q) { var m = idx.months[idx.months.indexOf(M.ym) + q]; if (m && (q < 0 || j > M.days.length - 4)) get(m).catch(function () { /* 先読みは、だめでもよい */ }); }); }      // となりの月を先に読む
    function day() { return +M.days[j].d.slice(8); }
    function step(d) { var n = j + d; if (n >= 0 && n < M.days.length) return go(a, M.ym, +M.days[n].d.slice(8)); var m = idx.months[idx.months.indexOf(M.ym) + d]; return m ? go(a, m, d > 0 ? 1 : 99) : Promise.resolve(false); }
    function month(d) { var m = idx.months[idx.months.indexOf(M.ym) + d]; return m ? go(a, m, day()) : Promise.resolve(false); }
    function area(n) { return go(n, M.ym, day()); }
    function setMode(n) { mode = n; return go(a, M.ym, day()); }
    // 選んだ市場は、「試算する」と同じ控えに覚える（札を行き来しても同じ選びのまま）
    function keep() { window.SIM.keep({ m: st.m === PRE[0] ? '' : st.m, ng: st.ng ? '' : '0' }); }
    function set(o) { if (o.m) st.m = o.m; if ('ng' in o) st.ng = o.ng; keep(); return go(a, M.ym, day()); }
    function setBidTo(o) { for (var x in o) bid[x] = o[x]; draw(); addr(); }
    function at(e, s) { return e.target.closest ? e.target.closest(s) : null; }
    function slotOf(e, el, n) { n = n || 48; var r = el.getBoundingClientRect(); return Math.max(0, Math.min(n - 1, Math.floor((e.clientX - r.left) / r.width * n))); }
    function rowOf(e, el) { var r = el.getBoundingClientRect(); return Math.max(0, Math.min(M.days.length - 1, Math.floor((e.clientY - r.top) / r.height * M.days.length))); }
    function openCell(r, c) { mode = 0; k = c; var keep = c; go(a, M.ym, +M.days[r].d.slice(8)).then(function () { setSlot(keep, true); $('.dy-ch .pl').focus({ preventScroll: true }); var t = $('.sim-res').getBoundingClientRect().top; if (t < 0) window.scrollBy(0, t - 60); }); }
    function pickBid(r, c) { bid.x = c + 1; bid.mine = true; go(a, M.ym, +B.days[r].d.slice(8)).then(function () { setBid(r, c); }); }
    // 色の表の指・マウス・キーの動き（2つの表で同じ）: move(行, 列)・pick(行, 列)・列の数
    function table(el, move, pick, cols, start) {
      el.addEventListener('pointermove', function (e) { var p = at(e, '.gp'); if (e.pointerType !== 'mouse') return; if (p) move(rowOf(e, p), slotOf(e, p, cols())); });
      el.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') move(-1); });
      el.addEventListener('keydown', function (e) {
        if (!at(e, '.gp')) return;
        var c = cell || start(), d = { ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[e.key];
        if (e.key === 'Enter' && cell) { e.preventDefault(); pick(c.r, c.c); if (mode) $('.dy-bid .gp').focus({ preventScroll: true }); return; }
        if (!d) return; e.preventDefault(); move(Math.max(0, Math.min(M.days.length - 1, c.r + d[0])), Math.max(0, Math.min(cols() - 1, c.c + d[1])));
      });
      el.addEventListener('focusin', function (e) { if (e.target.matches('.gp:focus-visible')) { var c = cell || start(); move(c.r, c.c); } });
    }
    function bind() {
      mP.addEventListener('click', function () { month(-1); }); mN.addEventListener('click', function () { month(1); }); dP.addEventListener('click', function () { step(-1); }); dN.addEventListener('click', function () { step(1); });
      aP.addEventListener('click', function () { if (a > 0) area(a - 1); }); aN.addEventListener('click', function () { if (a < 8) area(a + 1); }); selA.addEventListener('change', function () { area(selA.selectedIndex); });
      selM.addEventListener('change', function () { go(a, selM.value, day()); }); selD.addEventListener('change', function () { go(a, M.ym, +M.days[+selD.value].d.slice(8)); });
      last.addEventListener('click', function () { st = { m: PRE[0], ng: true }; bid = { q: bid.q, x: 0, by: 0, mine: false }; keep(); get(idx.last.slice(0, 7)).then(function (m) { go(K.top(m, m.days.length - 1), idx.last.slice(0, 7), 99); }); selA.focus({ preventScroll: true }); });
      sws.forEach(function (b, n) { b.addEventListener('click', function () { var m = st.m.split(''); m[n] = m[n] === '1' ? '0' : '1'; set({ m: m.join('') }); }); });
      $('.sim-bd').addEventListener('click', function (e) {
        var b = at(e, '[data-seg] button'); if (!b || b.disabled) return;
        var n = b.parentNode.getAttribute('data-seg'), i = +b.getAttribute('data-v');
        if (n === 'preset') set({ m: PRE[i] }); else if (n === 'ng') set({ ng: i === 0 }); else if (n === 'kind') setBidTo({ q: i, mine: false }); else if (n === 'by') setBidTo({ by: i });
      });
      rng.addEventListener('input', function () { bid.x = +rng.value; bid.mine = true; draw(); }); rng.addEventListener('change', addr);
      [['.mi', -1], ['.pu', 1]].forEach(function (x) { $('.dy-gx ' + x[0]).addEventListener('click', function () { setBidTo({ x: bid.x + x[1], mine: true }); }); });
      $('.sim-map').addEventListener('click', function (e) { var g = at(e, '[data-i]'); if (g) area(+g.getAttribute('data-i')); });
      $('[data-seg="mode"]').addEventListener('click', function (e) { var b = at(e, 'button'); if (b) setMode(+b.getAttribute('data-v')); });
      $('.dy-bars').addEventListener('click', function (e) { var b = at(e, 'button.cb'); if (b) go(a, M.ym, +M.days[+b.getAttribute('data-j')].d.slice(8)); });
      var ch = $('.dy-ch'), gr = $('.dy-grid'), bg = $('.dy-bid .bg');
      ch.addEventListener('pointermove', function (e) { var p = at(e, '.pl'); if (p && (e.pointerType === 'mouse' || e.buttons)) setSlot(slotOf(e, p)); });
      ch.addEventListener('pointerleave', function () { setSlot(-1); });
      ch.addEventListener('click', function (e) { var p = at(e, '.pl'); if (p) setSlot(slotOf(e, p), true); });
      ch.addEventListener('keydown', function (e) { var d = { ArrowRight: 1, ArrowLeft: -1 }[e.key], n = +$('.dy-ch .pl').getAttribute('aria-valuenow'); if (e.key === 'Home') n = 0; else if (e.key === 'End') n = 47; else if (d) n = Math.max(0, Math.min(47, n + d)); else return; hov = -1; setSlot(n, true); e.preventDefault(); });
      table(gr, setCell, openCell, function () { return 48; }, function () { return { r: j, c: 24 }; });
      gr.addEventListener('click', function (e) { var p = at(e, '.gp'), q = p || at(e, '.gl,.gb'); if (p) openCell(rowOf(e, p), slotOf(e, p)); else if (q) { mode = 0; go(a, M.ym, +M.days[rowOf(e, q)].d.slice(8)); } });
      table(bg, setBid, pickBid, function () { return K.topOf(B, bid.q); }, function () { return { r: bt(), c: bid.x - 1 }; });
      bg.addEventListener('click', function (e) { var p = at(e, '.gp'), q = p || at(e, '.gl,.gb'); if (p) pickBid(rowOf(e, p), slotOf(e, p, K.topOf(B, bid.q))); else if (q) go(a, M.ym, +B.days[rowOf(e, q)].d.slice(8)); });
      $('.dy-bid .bs').addEventListener('click', function (e) { var p = at(e, '.bm'); if (p) setBidTo({ x: slotOf(e, p, +p.getAttribute('data-t')) + 1, mine: true }); });
      all.addEventListener('toggle', rows);
      copy.addEventListener('click', function () {
        var u = url(), done = function () { copy.textContent = '✓ ' + C.copied; setTimeout(function () { copy.textContent = C.cp; }, 2200); };
        var old = function () { var t = document.createElement('textarea'); t.value = u; t.setAttribute('readonly', ''); t.style.cssText = 'position:fixed;top:0;opacity:0'; document.body.appendChild(t); t.select(); try { if (document.execCommand('copy')) done(); } catch (e) { /* 写せない時は字を替えない */ } t.remove(); copy.focus(); };
        copy.setAttribute('data-url', u);
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(u).then(done, old); else old();
      });
    }
    function q(n) { var m = String(location.search).match(new RegExp('[?&]' + n + '=([^&#]*)')); try { return m ? decodeURIComponent(m[1]) : ''; } catch (e) { return ''; } }
    // 絵は頁に焼いてある。数を読めた時だけ板を動かす（読めない時は焼いた日の絵のまま、板を消す）
    fetch(base + 'index.json', { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (ix) {
      if (!ix || !ix.months || !ix.last) throw new Error('bad'); idx = ix;
      // 日: ?d=（無い日は見ない）→ ?ym= の月の最後の日 → いちばん新しい日。管区: ?a= か ?area= → 控え → その日いちばん多い管区。市場: ?m=・?ng= → 控え（「試算する」と同じ）→ 全部
      var d = q('d'), s = window.SIM.get(), ym = q('ym'), w = 99, na = window.SIM.AREAS.indexOf(q('a') || q('area')), o = /^[01]{5}$/.test(q('m')) || q('ng') ? { m: q('m'), ng: q('ng') } : window.SIM.kept();
      if (/^\d{4}-\d{2}-\d{2}$/.test(d) && d <= ix.last && ix.months.indexOf(d.slice(0, 7)) >= 0) { ym = d.slice(0, 7); w = +d.slice(8); } else if (ix.months.indexOf(ym) < 0) ym = ix.last.slice(0, 7);
      if (na < 0) na = s.area;
      mode = Math.max(0, MODE.indexOf(q('view'))); if (/^[01]{5}$/.test(o.m)) st.m = o.m; if (o.ng === '0') st.ng = false; keep();
      bid.q = Math.max(0, '15234'.indexOf(q('k') || '1')); bid.by = q('c') === 'p' ? 1 : 0; if (/^\d{1,2}$/.test(q('x')) && +q('x') > 0) { bid.x = +q('x'); bid.mine = true; }
      return get(ym).then(function (m) { bind(); return go(na < 0 ? K.top(m, w > 31 ? m.days.length - 1 : Math.max(0, m.days.findIndex(function (x) { return +x.d.slice(8) === w; }))) : na, ym, w, true); });
    }).then(function (ok) { if (!ok) throw new Error('bad'); R.setAttribute('data-ready', '1'); R.__sim = { go: go, step: step, url: url, kit: K, set: set, state: function () { return { a: a, ym: M.ym, d: M.days[j].d, mode: mode, slot: k, last: idx.last, m: st.m, ng: st.ng, kind: B ? B.kinds[bid.q][0] : '', x: bid.x, by: bid.by }; }, month: function () { return M; }, bid: function () { return B; } }; })
      .catch(function (e) { if (!M) { R.classList.add('sim-off'); R.setAttribute('data-ready', '0'); } if (window.console) console.warn('sim-day', e); });
  }
  document.querySelectorAll('[data-sim-day]').forEach(start);
})();
