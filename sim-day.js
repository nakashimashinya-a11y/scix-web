/* 売上ラボ「毎日・30分ごと」の道具（2026-12-27・切り替えは 12-28）。/column-bess-earnings-day（日英中）が使う。
   1つの画面に、切り替えと答え1行・左に地図・右に図1つ。見方: 「30分ごと」＝その日に何をしていくら稼いだか／「毎日」＝その月の日ごとの棒と、していた事の帯／「自分の値段で申し込む」＝日×値段の色の表（左の列の入/切）。
   「毎月」は別の頁（/column-bess-earnings・sim-earn.js）。3つの切り替え（.sim-vw）は、どの画面でも図の上の同じ場所。棒を押すと選べて、地図と答えがその額に替わるのは、毎月・毎日・30分ごとで同じ（中島さん 2026-12-28「3つの切り替えが本当だよね」）。
   目盛りは動かさない（中島さん 2026-12-27「グラフのスケールが自動…だとなんか比較できない」「ぜんぶそう」）: 棒・地図・表の色の目盛りは「全部の市場に出した時」の、その月・9つの管区ぜんぶから決める（sc()）。
     市場・管区・日・値段を替えても動かず、月を替えた時だけ替わる。30分の棒は、飛び抜けた30分（100回に1回くらい）に合わせると普段の棒が読めないので、99%が入る額を枠の端にして、はみ出した棒に ▲ を付ける。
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
    // 待機（充電しながらの物を除く）で稼ぎが0円の30分＝申し込んだが買われなかった。c＝していた事・e＝その30分の稼ぎ
    function nb(c, e) { return '12345'.indexOf(c) >= 0 && e === 0; }
    function doing(c, e) { return sw(col(c), neg(c)) + esc(act(c) + (neg(c) ? C.paid : '')) + (nb(c, e) ? ' <b class="nb">' + esc(C.nb) + '</b>' : ''); }
    function sw(c, pat) { return '<i class="q" style="background:' + (pat ? 'repeating-linear-gradient(45deg,' + c + ' 0 3.6px,rgba(255,255,255,.85) 3.6px 6px)' : c) + (c === C.ci ? ';border:1px solid #C5CCD8' : '') + '"></i>'; }
    function wcls(iso, hol) { var w = wd(iso); return w === 6 || hol ? ' su' : w === 5 ? ' sa' : ''; }
    function holN(x) { return x.hol ? x.hol[C.li] : ''; }
    function vals(M, j) { return M.days[j].a.map(function (x) { return x[2]; }); }
    function sum(M, a) { var s = 0; M.days.forEach(function (x) { s += x.a[a][2]; }); return s; }
    // 同じ字で出る額は同じ順位にする
    function rankOf(v, a, f) { v = v.map(function (x) { return rnd(x / f); }); var n = 1, t = v.filter(function (x) { return x === v[a]; }).length > 1; v.forEach(function (x) { if (x > v[a]) n++; }); return n === 1 && !t ? C.rank_1 : fm(t ? C.rank_t : C.rank, { n: C.lang === 'en' ? C.ord[n - 1] : n }); }
    // その月の目盛り。F＝全部の市場の月。u・d＝30分の棒の上と下の端（稼ぎの99%が入る額・払いの90%が入る額。払いの在る30分は少ないので、はみ出すのは合わせて100回に1回くらい）・day＝1日の額の最大（10万円きざみ）
    function pq(v, q) { v.sort(function (x, y) { return x - y; }); return v.length ? v[Math.floor((v.length - 1) * q)] : 0; }
    function up(v, st) { return Math.ceil(v / st - 1e-3) * st; }
    function sc(F) {
      if (F.sc) return F.sc;
      var u = [], d = [], day = 1;
      F.days.forEach(function (x) { x.a.forEach(function (y) { y[1].forEach(function (e) { if (e > 0) u.push(e); else if (e < 0) d.push(-e); }); if (y[2] > day) day = y[2]; }); });
      return (F.sc = { u: Math.max(1e4, up(pq(u, 0.99), 1e4)), d: up(pq(d, 0.9), 5e3), day: up(day, 1e5) });
    }
    function scP(J) { if (!J.sc) { var v = []; J.days.forEach(function (x) { x.a.forEach(function (y) { v.push.apply(v, y); }); }); J.sc = Math.max(10, up(pq(v, 0.99), 10)); } return J.sc; }      // 電気の値段（10円きざみ）
    function scB(B) {      // 自分の値段: y＝1日の額（9つの管区・5つの商品）・hi/lo＝月の合計
      if (!B.sc) { var v = [], hi = 1, lo = 0; B.a.forEach(function (A) { A.forEach(function (X) { X.y.forEach(function (y) { if (y) y.forEach(function (e) { if (e > 0) v.push(e); }); }); if (X.m) X.m.y.forEach(function (e) { hi = Math.max(hi, e); lo = Math.min(lo, e); }); }); }); B.sc = { y: Math.max(1e5, up(pq(v, 0.99), 1e5)), hi: hi, lo: lo }; }
      return B.sc;
    }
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
    // ---------------- 答え1行（管区・額・全部の市場とのちがい・いつの何番目か）
    function ans(a, val, df, w) { return '<b class="n">' + esc(C.N[a]) + '</b> <strong>' + esc(val) + '</strong> ' + df + '<span class="w">' + esc(w) + '</span>'; }
    function gap(g, f) { return rnd(Math.abs(g) / f) ? '<span class="df' + (g > 0 ? ' up' : '') + '">' + esc(fm(g < 0 ? C.less : C.more, { v: f > 1000 ? moneyMan(rnd(Math.abs(g) / 1e4)) : dayVal(Math.abs(g)) })) + '</span> ' : ''; }
    // mon＝毎日の画面: 終わりに、その月の合計を添える
    function ansHTML(M, j, a, last, isY, F, mon) {
      var x = M.days[j], h = holN(x), v = x.a[a][2], f = F && F !== M ? F.days.filter(function (y) { return y.d === x.d; })[0].a[a][2] : v;
      return ans(a, dayVal(v), gap(v - f, 1000), [dt(x.d, C.fdate) + (h ? C.lp + h + C.rp : ''), x.d === last ? isY ? C.tag_y : C.tag_l : '', rankOf(vals(M, j), a, 1000), mon ? fm(C.mon_t, mdo(M, { v: moneyMan(rnd(sum(M, a) / 1e4)) })) + (M.complete ? '' : fm(C.upto, mdo(M))) : ''].filter(Boolean).join(C.sep));
    }
    function mdo(M, o) { var m = +M.ym.slice(5); o = o || {}; o.m = m; o.MM = C.MM[m - 1]; o.mm = o.MM.slice(0, 3); o.d = +M.upto.slice(8); return o; }
    // 電気の売り買いがマイナスの日に、訳を1行。前の日の値段で同じ時間に売り買いしたら黒字だった日（＝当てが外れた日）だけに出す。ほかの訳の日・前の日の値段が無い日には出さない
    // Y＝前の日の30分ごとの値段。1回の充電で買う電気は、1回に売れる電気の 1.25〜1.27倍（充電と送電で減る分）なので、多い方で見る
    function trade(M, j, a) { var x = M.days[j].a[a], s = 0, k; if (M.bk) return M.bk[j][a][3]; if (hasN(M, j, a)) return 0; for (k = 0; k < 48; k++) if ('CD'.indexOf(x[0].charAt(k)) >= 0) s += x[1][k]; return s; }
    function lossy(M, j, a) { var t = trade(M, j, a); return t < 0 && rnd(-t / 1000) > 0; }
    function lossHTML(M, j, a, Y) {
      var c = M.days[j].a[a][0], s = 0, k, q; if (!Y || !lossy(M, j, a)) return '';
      for (k = 0; k < 48; k++) { q = c.charAt(k); if (q === 'D') s += Y[k]; else if (q === 'C' || neg(q)) s -= Y[k] * 1.271; }
      return s > 0 ? esc(C.loss) : '';
    }
    // ---------------- 1日の図（同じ時刻の目盛りで重ねる: していた事の帯・電気の値段・30分ごとの稼ぎの棒）。高さはどの日も同じ H・目盛りはその月の中で動かない
    var H = 300, BH = 26, PH = 50, GAP = 9, W0 = BH + GAP + PH, Y0 = W0 + GAP;      // Y0＝棒の枠の上の端
    function tickS(v) { return C.lang === 'en' ? '¥' + grp(v / 1000) + 'k' : fm(C.tick, { v: v / 1e4 }); }
    function paths(codes, box) {      // 色ごとに1本の path（軽くする）。box(k) が「M…z」を返す
      var seg = {}, o = '', pat = '', k, c, q;
      for (k = 0; k < 48; k++) { c = codes.charAt(k); q = col(c); seg[q] = (seg[q] || '') + box(k); if (neg(c)) pat += box(k); }
      for (q in seg) o += '<path fill="' + q + '" d="' + seg[q] + '"/>';
      return o + (pat ? '<path fill="url(#dy-st)" d="' + pat + '"/>' : '');
    }
    // 選んだ所の額の札（青地に白い字）。選んだ棒・ますのすぐ上に置き、端の近くでは枠の中へ寄せる。n＝左から何番目か・cols＝列の数
    function tag(t, n, cols, y) { var w = cols / 6, p = n < w ? (n + .5) / w * 50 : n > cols - 1 - w ? 100 - (cols - n - .5) / w * 50 : 50; return '<b class="tg" style="left:' + ((n + .5) / cols * 100).toFixed(2) + '%;bottom:' + y.toFixed(2) + '%;transform:translateX(-' + p.toFixed(1) + '%)">' + esc(t) + '</b>'; }
    // 選んだ30分の枠と、その棒のすぐ上の額（払った30分は、0の線のすぐ上）
    function curHTML(M, j, a, n, F) { var S = sc(F), e = M.days[j].a[a][1][n], y = (S.d + Math.max(0, Math.min(e, S.u))) / (S.u + S.d) * (H - Y0 - 1) + 1; return '<span class="cur" style="left:' + n / 48 * 100 + '%"></span>' + tag(yen(e), n, 48, y / H * 100); }
    // F＝全部の市場の月（目盛りの元・M と違う時は、その日の棒より足りない分を点線の枠で）・P＝その日の電気の値段・pt＝その月の値段の目盛り・n＝選んだ30分
    function chart(M, j, a, P, F, pt, n) {
      F = F || M; var x = M.days[j].a[a], S = sc(F), s = (H - Y0 - 1) / (S.u + S.d), z = Y0 + S.u * s, st = S.u > 4e4 ? 2e4 : 1e4, T = [], g = '', o, seg = {}, k, e, h, q, up_ = '', dn = '', l = '', y, pc = function (v) { return (v / H * 100).toFixed(2) + '%'; };
      function bar(e) { h = Math.max(Math.min(Math.abs(e), e > 0 ? S.u : S.d) * s, 1.5); return 'M' + (k * 10 + 1.2) + ' ' + fx(e > 0 ? z - h : z) + 'h7.6v' + fx(h) + 'h-7.6z'; }
      for (k = st; k <= S.u; k += st) T.push(k);
      for (k = 0; k <= 24; k += 3) g += 'M' + k * 20 + ' 0v' + H;
      T.forEach(function (t) { g += 'M0 ' + fx(z - t * s) + 'h480'; });
      o = '<svg viewBox="0 0 480 ' + H + '" preserveAspectRatio="none" aria-hidden="true"><path class="g" d="' + g + '"/>' + paths(x[0], function (i) { return 'M' + (i * 10 + 0.4) + ' 0h9.2v' + BH + 'h-9.2z'; });
      if (F !== M) { y = F.days.filter(function (q) { return q.d === M.days[j].d; })[0].a[a][1]; e = ''; for (k = 0; k < 48; k++) { q = Math.max(0, Math.min(x[1][k], S.u)) * s; h = Math.min(y[k], S.u) * s; if (h - q > 2) e += 'M' + (k * 10 + 1.2) + ' ' + fx(z - q) + 'V' + fx(z - h) + 'h7.6V' + fx(z - q); } o += '<path class="gh" d="' + e + '"/>'; }
      for (k = 0; k < 48; k++) { e = x[1][k]; if (!e) continue; q = col(x[0].charAt(k)); seg[q] = (seg[q] || '') + bar(e); if (e > S.u) up_ += 'M' + (k * 10 + 2) + ' ' + (Y0 + 8) + 'l3 -6l3 6z'; if (-e > S.d) dn += 'M' + (k * 10 + 2) + ' ' + (H - 9) + 'l3 6l3 -6z'; }
      for (q in seg) o += '<path fill="' + q + '" d="' + seg[q] + '"/>';
      if (up_ || dn) o += '<path fill="#fff" d="' + up_ + dn + '"/>';
      if (P) {
        for (k = 0; k < 48; k++) l += (k ? 'V' : 'M0 ') + fx(W0 - Math.min(P[k] / pt, 1) * (PH - 2)) + 'H' + (k + 1) * 10;
        o += '<path class="pa" d="' + l + 'V' + W0 + 'H0z"/><path class="pr" d="' + l + '"/>';
      }
      o += '<path class="g" d="M0 ' + W0 + 'h480"/><path class="z" d="M0 ' + fx(z) + 'h480"/></svg>';
      return '<div class="yx" aria-hidden="true"><b style="top:0">' + esc(C.y_band) + '</b><b style="top:' + pc(BH + GAP - 2) + '">' + esc(C.y_price) + '<small>' + (P ? esc(fm(C.price_hi, { v: fx(Math.max.apply(null, P)) })) : '') + '</small></b><b style="top:' + pc(Y0 - 2) + '">' + esc(C.y_bar) + '</b>' +
        T.map(function (t, n) { return '<i' + (n === T.length - 1 && t * s > S.u * s - 24 ? ' class="hi' + (t === S.u ? ' tp' : '') + '"' : '') + ' style="top:' + pc(z - t * s) + '">' + esc(tickS(t)) + '</i>'; }).join('') + '<i style="top:' + pc(z) + '">0</i></div>' +
        '<div class="pl" tabindex="0" role="slider" aria-label="' + esc(C.slot_aria) + '" aria-valuemin="0" aria-valuemax="47" aria-valuenow="0">' + o + '<div class="cu" aria-hidden="true">' + curHTML(M, j, a, n, F) + '</div></div><span></span>' + hours();
    }
    // 色の見本: その日（1か月の時は、その月）に出た色だけ
    function keyHTML(M, j, a, P, F) {
      var ds = j < 0 ? M.days : [M.days[j]], u = {}, ng = false, S = F ? sc(F) : null, cut = false, o = '';
      ds.forEach(function (x) { for (var k = 0; k < 48; k++) { var c = x.a[a][0].charAt(k), e = x.a[a][1][k]; u[col(c)] = c; ng = ng || neg(c); cut = cut || (S && (e > S.u || -e > S.d)); } });
      C.pc.concat([C.cc, C.cd, C.ci]).forEach(function (q, i) { if (u[q]) o += '<span>' + sw(q) + esc(i < 5 ? C.pn[i] : act('CD-'.charAt(i - 5))) + '</span>'; });
      if (ng) o += '<span>' + sw(C.pc[0], true) + esc(C.lg_n) + '</span>';
      if (j >= 0) o += (P ? '<span><i class="ln"></i>' + esc(C.lg_p) + '</span>' : '') + (F && F !== M ? '<span><i class="gr"></i>' + esc(C.g_all) + '</span>' : '') + (cut ? '<span>▲ ' + esc(C.lg_cut) + '</span>' : '');
      return o;
    }
    function hours() { var o = '', h; for (h = 0; h <= 24; h += 3) o += '<i class="h' + h + '" style="left:' + h / 24 * 100 + '%">' + esc(h % 6 ? String(h) : fm(C.hour, { h: h })) + '</i>'; return '<div class="hx" aria-hidden="true">' + o + '</div>'; }
    // 選んだ30分の中身（図の下の1行）。額は棒のすぐ上の札に出すので、ここには書かない
    function slotHTML(M, j, a, k, isBest, P) {
      var x = M.days[j].a[a], c = x[0].charAt(k);
      return '<span class="in"><b class="t">' + hm(k) + '〜' + hm(k + 1) + '</b> <span>' + doing(c, x[1][k]) + '</span> ' + (P ? '<span>' + esc(C.t_price) + ' <b>' + esc(fm(C.kwh, { v: String(P[k]) })) + '</b></span>' : '') + (isBest ? ' <small>' + esc(C.best) + '</small>' : '') + '</span>';
    }
    // ---------------- 天気の1行
    function skyHTML(M, j, a, last) {
      var x = M.days[j].a[a], t = x[5], no = days(M.days[j].d, last) <= C.WAIT ? C.wait : C.none;
      return [[C.k_wx, x[3] ? x[3][C.li] : no], [C.k_temp, t ? fm(C.temp, { a: f1(t[0]) }) + fm(C.temp2p, { h: f1(t[1]), l: f1(t[2]) }) : '—'], [C.k_sun, has(x[6]) ? fm(C.sun, { s: fx(x[6]) }) : '—'], [C.k_rain, has(x[7]) ? fm(C.rain, { r: fx(x[7]) }) : '—'], [C.k_pv, has(x[8]) ? fm(C.pv, { v: grp(rnd(x[8])) }) : no]].map(function (y) { return '<span>' + esc(y[0]) + ' <b>' + esc(y[1]) + '</b></span>'; }).join('');
    }
    // ---------------- 毎日: 日ごとの棒（形は「毎月」の棒と同じ部品 .sim-cols）と、していた事の帯（同じ列・0時が上）
    // その日の中身（円）[一次, 複合, 二次と三次, 卸, 容量]。内訳が読めない時は null
    function parts(M, i, a) { var b = M.bk && M.bk[i] && M.bk[i][a], t = M.days[i].a[a][2]; return b ? [b[0], b[1], b[2], b[3], t - b[0] - b[1] - b[2] - b[3] - b[4]] : null; }
    // 棒の色ごとの高さ: 待機の電気代と売り買いの赤字は、いちばん大きい色から引く（棒の高さ＝その日の売上）
    function stack(p, t) {
      if (!p) return [0, 0, 0, 0, 0, Math.max(t, 0)];
      var v = p.map(function (x) { return Math.max(0, x); }), over = v.reduce(function (x, y) { return x + y; }, 0) - Math.max(t, 0), k, c, n = 0;
      while (over > 0.5 && n++ < 5) { k = v.indexOf(Math.max.apply(null, v)); c = Math.min(v[k], over); v[k] -= c; over -= c; }
      return v.concat(0);
    }
    function short(v) { var x = Math.abs(v) / (C.lang === 'en' ? 1e3 : 1e4), s = v < 0 && x >= .05 ? '−' : ''; return s + (x > 0 && x < .95 ? x.toFixed(1) : grp(rnd(x))); }
    function dayTick(top) { var S = [5e4, 1e5, 2e5, 5e5, 1e6, 2e6], k = 0; while (k < S.length - 1 && top / S[k] > 4) k++; return S[k]; }
    function daysHTML(M, j, a, F) {
      F = F || M; var n = M.days.length, top = sc(F).day, st = dayTick(top), z = top * .01, v = M.days.map(function (x) { return x.a[a][2]; }), by = {}, show = [], ax = '', o = '', w = n / 6, k;
      function pc(x) { return (x / (top * 1.01) * 100).toFixed(2) + '%'; }
      F.days.forEach(function (x) { by[x.d] = x.a[a][2]; });
      [j, v.indexOf(Math.max.apply(null, v)), v.indexOf(Math.min.apply(null, v)), n - 1].forEach(function (x) { if (!show.some(function (y) { return Math.abs(y - x) < 4; })) show.push(x); });      // 狭い画面で額の字を出す日
      for (k = 0; k <= top; k += st) ax += '<i style="bottom:' + pc(z + k) + '"><span>' + grp(k / (C.lang === 'en' ? 1e3 : 1e4)) + '</span></i>';
      M.days.forEach(function (x, i) {
        var h = z, t = v[i], f = Math.max(0, by[x.d] || 0) + z, on = i === j, wk = C.wd[wd(x.d)], b = '', q = i < w ? (i + .5) / w * 50 : i > n - 1 - w ? 100 - (n - i - .5) / w * 50 : 50;
        stack(parts(M, i, a), t).forEach(function (y, c) { b += '<i style="bottom:' + pc(h) + ';height:' + pc(y) + ';background:' + (c < 5 ? C.mc[c] : C.NET) + '"></i>'; h += y; });
        o += '<li class="' + [on ? 'on' : '', show.indexOf(i) >= 0 ? 'k' : '', t < 0 ? 'mi' : ''].filter(Boolean).join(' ') + '"><button type="button" data-n="' + i + '" tabindex="' + (on ? 0 : -1) + '" aria-pressed="' + on + '" aria-label="' + esc(dt(x.d, C.fdate) + ' ' + dayVal(t)) + '"><span class="p"><b style="bottom:' + pc(F !== M && f > h && f - h < top * .1 ? f : h) + ';transform:translateX(-' + (on ? q.toFixed(1) : 50) + '%)">' + esc(on ? dayVal(t) : short(t)) + '</b><u style="height:' + pc(f - z) + '"></u>' + b + '</span><em class="' + wcls(x.d, x.hol).trim() + '">' + (+x.d.slice(8)) + '</em><small class="' + wcls(x.d, x.hol).trim() + '">' + esc(C.lang === 'en' ? wk.charAt(0) : wk.slice(-1)) + '</small></button></li>';
      });
      return '<div class="sim-bars"><div class="sim-ax" aria-hidden="true">' + ax + '</div><ol class="sim-cols' + (F !== M ? ' part' : '') + '">' + o + '</ol></div>';
    }
    // していた事の帯: 横＝日・縦＝0時から24時。同じ事が続く間は1つの四角にまとめる
    function bandHTML(M, j, a) {
      var n = M.days.length, seg = {}, pat = '', g = '', q;
      M.days.forEach(function (x, i) {
        for (var k = 0, e, c, b; k < 48; k = e) { c = x.a[a][0].charAt(k); e = k + 1; while (e < 48 && x.a[a][0].charAt(e) === c) e++; b = 'M' + (i * 10 + 1) + ' ' + k * 10 + 'h8v' + (e - k) * 10 + 'h-8z'; q = col(c); seg[q] = (seg[q] || '') + b; if (neg(c)) pat += b; }
      });
      for (q in seg) g += '<path fill="' + q + '" d="' + seg[q] + '"/>';
      return '<div class="by" aria-hidden="true"><i>' + esc(fm(C.hour, { h: 0 })) + '</i><i>' + esc(fm(C.hour, { h: 12 })) + '</i><i>' + esc(fm(C.hour, { h: 24 })) + '</i></div><div class="bd" role="img" aria-label="' + esc(C.g_aria) + '"><svg viewBox="0 0 ' + n * 10 + ' 480" preserveAspectRatio="none" aria-hidden="true">' + g + (pat ? '<path fill="url(#dy-st)" d="' + pat + '"/>' : '') + '</svg><span class="bc" aria-hidden="true" style="left:' + j / n * 100 + '%;width:' + 100 / n + '%"></span><span class="gc" aria-hidden="true"></span></div>';
    }
    // 選んだ日の中身: 選んだ市場ごとの額（色の見本も兼ねる）。m＝選んだ市場の5桁
    function dmixHTML(M, j, a, m) {
      var p = parts(M, j, a); if (!p) return '';
      return '<b>' + esc(fm(C.dmix, { d: dt(M.days[j].d, C.md) })) + '</b>' + p.map(function (y, k) { if (m.charAt(k) !== '1') return ''; var z = rnd(Math.abs(y) / 1000) < 1; return '<span' + (z ? ' class="z"' : '') + '><i style="background:' + C.mc[k] + '"></i>' + esc(C.mk[k]) + ' <em>' + esc(z ? C.nil : dayVal(y)) + '</em></span>'; }).join('');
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
      var r = bidDay(B, t, a, q, x), d = B.days[t].d, o = { d: dt(d, C.rdate), k: kn(B, q), x: yn(x) };
      return ans(a, r.st ? '—' : dayVal(r.y), '', fm(C.b_ask, o) + C.sep + (r.st ? bidWhy(B, r) : r.b[1] ? fm(C.b_p, { p: r.p, n: r.n }) : C.b_zero));
    }
    // この月のまとめ（畳んだ中）: その日にいちばん多かった値段・月の合計
    function bidSum(B, t, a, q, x) {
      var r = bidDay(B, t, a, q, x), m = B.a[a][q].m, mo = +B.ym.slice(5), L = [], s2 = 'x23'.indexOf(B.kinds[q][0]) > 0;
      if (!r.st) L.push(dt(B.days[t].d, C.rdate) + C.colon + (r.b[1] ? fm(C.b_best, { x: yn(r.b[0]), n: r.b[1] }) : C.b_zero));
      if (m) L.push(fm(C.b_mon, { m: mo, MM: C.MM[mo - 1], n: m.days, x: yn(x), v: moneyMan(rnd(m.y[Math.min(x, m.y.length) - 1] / 1e4)) }), fm(C.b_mbest, { x: yn(m.b[0]), n: grp(m.b[1]), v: moneyMan(rnd(m.y[m.b[0] - 1] / 1e4)) })); else L.push(C.b_nomon);
      if (s2) L.push(C.b_firm);
      return '<ul class="bl2">' + L.map(function (y) { return '<li>' + esc(y) + '</li>'; }).join('') + '</ul>' + bidSide(B, a, q, x);
    }
    function bidVals(B, t, q, x) { return C.N.map(function (n, i) { var r = bidDay(B, t, i, q, x); return r.st ? null : r.y; }); }
    function ramp(A, Z, t) { return '#' + A.map(function (c, k) { return ('0' + rnd(c + (Z[k] - c) * t).toString(16)).slice(-2); }).join(''); }
    function tint(v, mx, by) { return by ? ramp([227, 236, 253], [29, 78, 216], v / 100) : v <= 0 ? '#C9D0DC' : ramp([249, 227, 240], [176, 36, 126], Math.ceil(Math.min(v / mx, 1) * 16) / 16); }
    function prAx(T) {      // 値段の目盛り: 10円までは全部・それより多い時は5円か10円ごと
      var o = '', x, st = T <= 10 ? 1 : T <= 20 ? 5 : 10;
      for (x = 1; x <= T; x++) if (x === 1 || x % st === 0) o += '<i' + (x === T && T > 20 ? ' class="e"' : '') + ' style="left:' + ((x - .5) / T * 100).toFixed(2) + '%">' + (x === 1 || x === T || st > 1 ? esc(yn(x)) : x) + '</i>';
      return '<div class="hx px" aria-hidden="true">' + o + '</div>';
    }
    function bidGrid(B, t, a, q, x, by) {
      var X = B.a[a][q], T = topOf(B, q), n = B.days.length, seg = {}, g = '', lab = '', bar = '', ov = '', mx = scB(B).y, top1 = by ? 100 : mx, k, c;
      B.days.forEach(function (d, r) {
        var e = bidDay(B, r, a, q, x), P = X.p[r], v = e.st ? 0 : by ? e.p : e.y;
        if (few(P)) ov += '<em style="top:' + r / n * 100 + '%">' + esc(C.b_few1) + '</em>';
        else {
          for (k = 0; k < P.length; k++) { c = tint(by ? P[k] : X.y[r][k], mx, by); seg[c] = (seg[c] || '') + 'M' + (k * 10 + .3) + ' ' + (r * 10 + .5) + 'h9.4v9h-9.4z'; }
          ov += '<u style="left:' + ((X.b[r][0] - .5) / T * 100).toFixed(2) + '%;top:' + ((r + .5) / n * 100).toFixed(2) + '%"></u>';
        }
        lab += '<i class="' + (wcls(d.d, 0) + (r === t ? ' on' : '')).trim() + '">' + esc(dt(d.d, C.gday)) + '</i>';
        bar += '<i' + (r === t ? ' class="on"' : '') + '><s style="--w:' + Math.min(Math.max(v, 0) / top1, 1).toFixed(3) + '"></s><b' + (v < 0 ? ' class="mi"' : '') + '>' + esc(e.st ? '—' : by ? e.p + '%' : dayVal(e.y)) + '</b></i>';
      });
      for (c in seg) g += '<path fill="' + c + '" d="' + seg[c] + '"/>';
      return '<div class="gt bd' + (by ? ' sh' : '') + '" style="--n:' + n + '"><span></span>' + prAx(T) + '<span class="gh">' + esc(fm(by ? C.b_colp : C.b_coly, { x: yn(x) })) + '</span>' +
        '<div class="gl" aria-hidden="true">' + lab + '</div><div class="gp" tabindex="0" role="application" aria-label="' + esc(C.b_aria) + '"><svg viewBox="0 0 ' + T * 10 + ' ' + n * 10 + '" preserveAspectRatio="none" aria-hidden="true">' + g + '</svg><div class="ov" aria-hidden="true">' + ov + '</div>' +
        '<span class="gx" aria-hidden="true" style="left:' + (x - 1) / T * 100 + '%;width:' + 100 / T + '%"></span><span class="gc" aria-hidden="true"></span><div class="gn" aria-hidden="true"></div></div><div class="gb" aria-hidden="true">' + bar + '</div></div>';
    }
    // 畳んだ中の2つの図: その値段で買われた割合（時刻ごと・その月のまとめ）と、値段ごとのその月の合計
    function bidSide(B, a, q, x) {
      var X = B.a[a][q], T = topOf(B, q), m = X.m, h = X.h && X.h[x - 1], mo = +B.ym.slice(5), o = { m: mo, MM: C.MM[mo - 1], x: yn(x), n: m ? m.days : 0 }, g = '', k, s = '', y, hi, lo, z, v;
      if (h) for (k = 0; k < 48; k++) g += h[k] === null ? '<path fill="#E9EDF3" d="M' + (k * 10 + 1) + ' 0h8v100h-8z"/>' : h[k] ? '<path fill="#1D4ED8" d="M' + (k * 10 + 1) + ' ' + (100 - h[k]) + 'h8v' + h[k] + 'h-8z"/>' : '';
      s = '<div><p class="dh">' + esc(fm(C.b_h, o)) + '<small>' + esc(fm(C.b_h2, o)) + '</small></p>' + (h ? '<div class="bh"><div class="by" aria-hidden="true"><i style="top:0">100%</i><i style="top:50%">50</i><i style="top:100%">0</i></div><div class="bp"><svg viewBox="0 0 480 100" preserveAspectRatio="none" role="img" aria-label="' + esc(fm(C.b_h, o)) + '"><path class="g" d="M0 0h480M0 50h480"/>' + g + '<path class="z" d="M0 100h480"/></svg></div><span></span>' + hours() + '</div>' : '<p class="bn">' + esc(fm(C.b_noh, { n: B.min_days })) + '</p>');
      s += '</div>'; if (!m) return s;
      hi = scB(B).hi; lo = scB(B).lo; z = hi / (hi - lo) * 100; g = '';
      for (k = 1; k <= m.y.length; k++) { v = Math.abs(m.y[k - 1]) / (hi - lo) * 100; g += '<path fill="' + (k === x ? '#B0247E' : m.y[k - 1] < 0 ? '#C9D0DC' : '#DFA9CB') + '" d="M' + ((k - 1) * 10 + 1) + ' ' + (m.y[k - 1] >= 0 ? z - v : z).toFixed(2) + 'h8v' + Math.max(v, .6).toFixed(2) + 'h-8z"/>'; }
      return s + '<div><p class="dh">' + esc(fm(C.b_m, o)) + '<small>' + esc(fm(C.b_m2, { x: yn(m.b[0]) })) + '</small></p><div class="bm" data-t="' + T + '"><svg viewBox="0 0 ' + T * 10 + ' 100" preserveAspectRatio="none" role="img" aria-label="' + esc(fm(C.b_m, o)) + '">' + g + '<path class="z" d="M0 ' + z.toFixed(2) + 'h' + T * 10 + '"/></svg><div class="gn" aria-hidden="true">' + (x <= m.y.length ? tag(moneyMan(rnd(m.y[x - 1] / 1e4)), x - 1, T, 100 - z + Math.max(0, m.y[x - 1]) / (hi - lo) * 100) : '') + '</div>' + prAx(T) + '</div></div>';
    }
    function bidCell(B, r, a, q, x) { var e = bidDay(B, r, a, q, x); return '<b class="t">' + esc(dt(B.days[r].d, C.rdate)) + ' ' + esc(yn(x)) + '</b>' + (e.st ? '<span>' + esc(bidWhy(B, e)) + '</span>' : '<span>' + esc(fm(C.b_p, { p: e.p, n: e.n })) + '</span>'); }
    function dayOpts(M, j) { return M.days.map(function (x, k) { return '<option value="' + k + '"' + (k === j ? ' selected' : '') + '>' + esc(dt(x.d, C.dopt) ) + '</option>'; }).join(''); }
    function monOpts(ms, ym) { return ms.map(function (m) { return '<option value="' + m + '"' + (m === ym ? ' selected' : '') + '>' + esc(dt(m + '-01', C.mopt)) + '</option>'; }).join(''); }
    function fills(v, top) { return v.map(function (x) { var t = Math.max(0, Math.min(1, (x || 0) / top)); return '#' + [[249, 176], [227, 36], [240, 126]].map(function (c) { return ('0' + rnd(c[0] + (c[1] - c[0]) * t).toString(16)).slice(-2); }).join('').toUpperCase(); }); }
    [['rnd', rnd], ['fm', fm], ['dt', dt], ['hm', hm], ['esc', esc], ['col', col], ['neg', neg], ['act', act], ['sw', sw], ['nb', nb], ['doing', doing], ['dayVal', dayVal], ['moneyMan', moneyMan], ['yen', yen], ['vals', vals], ['sum', sum], ['top', top], ['best', best], ['sc', sc], ['scP', scP], ['scB', scB], ['ansHTML', ansHTML], ['lossHTML', lossHTML], ['lossy', lossy], ['tag', tag], ['curHTML', curHTML], ['chart', chart], ['keyHTML', keyHTML], ['slotHTML', slotHTML], ['skyHTML', skyHTML],
      ['parts', parts], ['stack', stack], ['daysHTML', daysHTML], ['bandHTML', bandHTML], ['dmixHTML', dmixHTML], ['dayOpts', dayOpts], ['monOpts', monOpts], ['fills', fills], ['conv', conv], ['split', split], ['kn', kn], ['topOf', topOf], ['yn', yn], ['bidDay', bidDay], ['bidVals', bidVals], ['bidAns', bidAns], ['bidGrid', bidGrid], ['bidSum', bidSum], ['bidCell', bidCell]].forEach(function (x) { K[x[0]] = x[1]; });
    return K;
  }
  if (typeof document === 'undefined') { module.exports = kit; return; }      // node（焼く時・試験）

  // ================================================================ 動き
  function start(R) {
    var C = JSON.parse(R.querySelector('.sim-text').textContent), K = kit(C), base = R.getAttribute('data-src'), base0 = { ja: '/column-bess-earnings', en: '/en/column-bess-earnings', zh: '/zh-column-bess-earnings' }[C.lang], $ = function (s) { return R.querySelector(s); }, $$ = function (s) { return Array.prototype.slice.call(R.querySelectorAll(s)); };
    var PRE = ['11111', '10010', '00010'], MODE = ['', 'month', 'bid'];      // mode 0＝30分ごと・1＝毎日・2＝自分の値段
    // raw＝全部の市場の月（目盛りの元）・M＝いま描く月（選んだ市場）・B＝自分の値段の月・J＝電気の値段の月
    var cache = {}, idx = null, raw = null, M = null, B = null, J = null, j = 0, a = 0, k = -1, hov = -1, mode = 0, busy = 0, wd = 0, prev = 0, cell = null, st = { m: PRE[0], ng: true }, bid = { q: 0, x: 0, by: 0, w: 0 };      // wd＝人が選んだ日の番号・prev＝自分の値段に入る前の見方・bid.w＝人が選んだ値段（その月に無い日・上限より高い値段は寄せて出すが、選んだ数は覚えておき、在る月に戻れば元の日・元の値段）
    var selM = $('.dy-m select'), selD = $('.dy-d select'), selK = $('.dy-gk select'), mP = $('.dy-m .sim-prev'), mN = $('.dy-m .sim-next'), dP = $('.dy-d .sim-prev'), dN = $('.dy-d .sim-next'), two = $('.sim-two'), one = $('.dy-one'), mon = $('.dy-mon'), own = $('.dy-bid'), all = $('details.dy-sum'), slot = $('.dy-slot'), go2 = $('.dy-best'), loss = $('.dy-loss'), more = $('.pk-more'), rng = $('.dy-gx input');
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
    function P() { var p = J && J.ym === M.ym && J.days.filter(function (x) { return x.d === M.days[j].d; })[0]; return p ? p.a[a] : null; }
    function url() { return location.origin + location.pathname + '?d=' + M.days[j].d + '&a=' + window.SIM.AREAS[a] + (mode ? '&view=' + MODE[mode] : '') + '&m=' + st.m + (st.ng ? '' : '&ng=0') + (mode === 2 && B ? '&k=' + B.kinds[bid.q][0] + '&x=' + bid.x + (bid.by ? '&c=p' : '') : !mode && k >= 0 ? '&t=' + k : ''); }
    function addr() { window.SIM.keep({ day: url().split('?')[1] }); try { history.replaceState(history.state, '', url() + location.hash); } catch (e) { /* 住所を替えられなくても図はそのまま */ } }
    function setSlot(n, pin) {
      var b = K.best(M.days[j].a[a]), pl = $('.dy-ch .pl'), cur = $('.dy-ch .cu');
      if (pin) { k = n; hov = -1; addr(); } else hov = n;
      n = hov >= 0 ? hov : k >= 0 ? k : b;
      cur.innerHTML = K.curHTML(M, j, a, n, raw); slot.innerHTML = K.slotHTML(M, j, a, n, n === b && M.days[j].a[a][1][b] > 0, P());
      go2.textContent = K.fm(C.best_go, { t: K.hm(b) }); go2.style.visibility = (k >= 0 ? k : b) === b || !(M.days[j].a[a][1][b] > 0) ? 'hidden' : '';      // 場所は取ったまま（図の高さを動かさない）
      pl.setAttribute('aria-valuenow', n); pl.setAttribute('aria-valuetext', K.hm(n) + '–' + K.hm(n + 1) + ' ' + K.act(M.days[j].a[a][0].charAt(n)) + ' ' + (K.nb(M.days[j].a[a][0].charAt(n), M.days[j].a[a][1][n]) ? C.nb + ' ' : '') + K.yen(M.days[j].a[a][1][n]));
    }
    // 自分の値段の表の1ます（日×値段。c＝値段−1）
    function mark(box, r, c, rows, cols, hint, html, sum) {
      cell = r < 0 ? null : { r: r, c: c };
      var g = box.querySelector('.gc'), s = box.querySelector('.dy-gslot'); if (!g) return;
      g.style.display = cell ? 'block' : 'none'; g.nextElementSibling.innerHTML = cell && sum ? K.tag(sum, c, cols, r ? 100 - r / rows * 100 : 100 - 1 / rows * 100) : '';      // 額の札はますのすぐ上（いちばん上の行だけ、すぐ下）
      if (!cell) { s.textContent = hint; return; }
      g.style.width = 100 / cols + '%'; g.style.left = c / cols * 100 + '%'; g.style.top = r / rows * 100 + '%'; g.style.height = 100 / rows + '%'; s.innerHTML = html();
    }
    // 毎日の帯の1ます（r＝日・c＝30分）。指していない時は、帯の読み方
    function setCell(r, c) {
      var g = $('.dy-band .gc'), t = $('.dy-gt'), x, q; if (!g) return; g.style.display = r < 0 ? 'none' : 'block';
      if (r < 0) { t.textContent = C.d_hint; return; }
      x = M.days[r]; q = x.a[a][0].charAt(c); g.style.width = 100 / M.days.length + '%'; g.style.left = r / M.days.length * 100 + '%'; g.style.top = c / 48 * 100 + '%'; g.style.height = 100 / 48 + '%';
      t.innerHTML = '<b>' + K.esc(K.dt(x.d, C.md)) + ' ' + K.hm(c) + '〜' + K.hm(c + 1) + '</b> ' + K.doing(q, x.a[a][1][c]) + ' <b>' + K.esc(K.yen(x.a[a][1][c])) + '</b>';
    }
    // 毎日の棒: 日の数が同じなら、今ある棒の高さと字だけを替える（動いて見える・押したボタンも替わらない）
    function daysDraw() {
      var box = $('.dy-grid'), tmp = document.createElement('div'), o = box.querySelectorAll('li'), n;
      tmp.innerHTML = K.daysHTML(M, j, a, raw); n = tmp.querySelectorAll('li');
      if (!o.length || o.length !== n.length) box.innerHTML = tmp.innerHTML;
      else {
        box.querySelector('.sim-ax').innerHTML = tmp.querySelector('.sim-ax').innerHTML; box.querySelector('ol').className = tmp.querySelector('ol').className;
        n.forEach(function (x, i) {
          var y = o[i], bx = x.firstChild, by = y.firstChild; y.className = x.className;
          ['tabindex', 'aria-pressed', 'aria-label'].forEach(function (t) { by.setAttribute(t, bx.getAttribute(t)); });
          x.querySelectorAll('.p>*').forEach(function (e, q) { var f = y.querySelectorAll('.p>*')[q]; f.style.cssText = e.style.cssText; if (e.tagName === 'B') f.textContent = e.textContent; });
          ['em', 'small'].forEach(function (t) { y.querySelector(t).className = x.querySelector(t).className; y.querySelector(t).textContent = x.querySelector(t).textContent; });
        });
      }
      $('.dy-mon .mix').innerHTML = K.dmixHTML(M, j, a, st.m) + (raw !== M ? '<span><i class="gr"></i>' + K.esc(C.g_all) + '</span>' : ''); $('.dy-band').innerHTML = K.bandHTML(M, j, a); $('.dy-mon .lg').innerHTML = K.keyHTML(M, -1, a); setCell(-1); fit();
    }
    // 額の字は、全部の日に入る幅がある時だけ全部に出す（入らない時は、選んだ日・いちばん多い日・少ない日）。選んだ日の青い札と重なる字は出さない
    function fit() {
      var o = $('.dy-grid ol'), w = 0, li, on, cw, H, y, x; if (!o || mon.hidden || !o.offsetWidth) return;
      li = [].slice.call(o.children); on = li[j].querySelector('b'); cw = li[0].getBoundingClientRect().width; H = li[0].querySelector('.p').offsetHeight;
      function up(b) { return parseFloat(b.style.bottom) / 100 * H; }
      li.forEach(function (e, i) { if (i !== j) w = Math.max(w, e.querySelector('b').offsetWidth); }); o.classList.toggle('few', cw < w + 1); o.classList.toggle('nar', cw < 17);
      x = (j + .5) * cw - parseFloat(on.style.transform.slice(12)) / 100 * on.offsetWidth; y = up(on);
      li.forEach(function (e, i) { e.classList.toggle('d5', (i === 0 || i % 5 === 4) && Math.abs(i - j) > 1); var b = e.querySelector('b'), h = b.offsetWidth / 2, c = (i + .5) * cw, v = up(b); e.classList.toggle('hid', i !== j && c + h > x && c - h < x + on.offsetWidth && v + 19 > y + 4 && v < y + 27); });
    }
    // 指していない時は、いま選んでいる日と値段のます（つまみで来ても、ますを押して来ても、同じ画面）
    function setBid(r, c) { var on = r < 0, e; if (on) { r = bt(); c = bid.x - 1; } e = K.bidDay(B, r, a, bid.q, c + 1); mark(own, r, c, B.days.length, K.topOf(B, bid.q), C.b_hint, function () { return K.bidCell(B, r, a, bid.q, c + 1) + (on ? '<small>' + K.esc(C.b_hint) + '</small>' : ''); }, !e.st ? K.dayVal(e.y) : ''); }
    function bt() { var d = M.days[j].d, n = B.days.length - 1; B.days.forEach(function (x, q) { if (x.d === d) n = q; }); return n; }
    function press(name, i) { $$('[data-seg="' + name + '"] button').forEach(function (b, n) { b.setAttribute('aria-pressed', n === i ? 'true' : 'false'); }); }
    function check(b, on) { b.setAttribute('aria-checked', on ? 'true' : 'false'); }
    function board() {
      var mi = idx.months.indexOf(M.ym), w = works(), own_ = mode === 2, T;
      selM.innerHTML = K.monOpts(idx.months, M.ym); selD.innerHTML = K.dayOpts(M, j);
      mP.disabled = mi <= 0; mN.disabled = mi >= idx.months.length - 1; dP.disabled = mi <= 0 && j === 0; dN.disabled = M.days[j].d === idx.last;
      $$('.sim-vw a').forEach(function (x, n) { if (n === [2, 1, -1][mode]) x.setAttribute('aria-current', 'page'); else x.removeAttribute('aria-current'); }); check($('.sim-tg.own'), own_);
      press('preset', st.ng || !w ? PRE.indexOf(st.m) : -1);
      $$('.sim-tg.mk').forEach(function (b, n) { check(b, st.m.charAt(n) === '1'); b.hidden = own_; });
      check($('.sim-tg.ng'), st.ng && w); $('.sim-tg.ng').disabled = !w; $('.sim-tg.ng').title = w ? '' : C.ng_why; $('.sim-tg.ng').hidden = own_; check($('.sim-tg.by'), !!bid.by); $('.sim-tg.by').hidden = !own_;
      $('.dy-gm').hidden = own_; $('.dy-gk').hidden = $('.dy-gx').hidden = !own_;
      if (own_ && B) { T = K.topOf(B, bid.q); selK.selectedIndex = bid.q; rng.max = T; rng.value = bid.x; rng.setAttribute('aria-valuetext', K.yn(bid.x)); rng.style.setProperty('--p', (T > 1 ? (bid.x - 1) / (T - 1) * 100 : 0) + '%'); $('.dy-gx .px-v').textContent = K.yn(bid.x); $('.dy-gx .mi').disabled = bid.x <= 1; $('.dy-gx .pu').disabled = bid.x >= T; }
    }
    // 地図: 毎日・30分ごと＝選んだ日の額・自分の値段＝その日のその値段の額。色の目盛りは、その月の中では動かない
    function map() {
      var v = mode === 2 ? K.bidVals(B, bt(), bid.q, bid.x) : K.vals(M, j), f = K.fills(v, mode === 2 ? K.scB(B).y : K.sc(raw).day);
      $$('.sim-a').forEach(function (g) { var n = +g.getAttribute('data-i'); g.setAttribute('fill', f[n]); g.classList.toggle('on', n === a); g.setAttribute('aria-pressed', n === a ? 'true' : 'false'); });
      $$('.sim-l').forEach(function (g) { var x = v[+g.getAttribute('data-i')]; g.querySelector('.v').textContent = x === null ? '—' : K.dayVal(x); });
    }
    // 枠（選んだ30分）は、人が動かすまで動かない: 初めだけその日のいちばん高い所に置き、日・管区・市場・月を替えても同じ時刻のまま（中島さん 2026-12-28「30分のどこが選ばれているかによって挙動違わない」＝前は、枠を押した後だけ残り、押す前は管区ごとに飛んでいた）
    function chart() { if (k < 0) k = K.best(M.days[j].a[a]); $('.dy-ch').innerHTML = K.chart(M, j, a, P(), raw, P() ? K.scP(J) : 0, k); $('.dy-one .sim-keys').innerHTML = K.keyHTML(M, j, a, P(), raw); $('.dy-wx').innerHTML = K.skyHTML(M, j, a, idx.last); setSlot(-1); }
    function draw() {
      var z = none(), D0 = M.days[j].d, o = { a: C.N[a], d: +D0.slice(8), m: +D0.slice(5, 7), MM: C.MM[+D0.slice(5, 7) - 1], mm: C.MM[+D0.slice(5, 7) - 1].slice(0, 3) }, bk = $('.sim-dayl.bk'), fw = $('.sim-dayl.fw');
      hov = -1; if (mode === 2 && B) price0();
      board(); loss.hidden = true;
      $('.sim-a1').innerHTML = z ? K.esc(C.nomk) : mode === 2 ? K.bidAns(B, bt(), a, bid.q, bid.x) : K.ansHTML(M, j, a, idx.last, isY(), raw, mode === 1);
      two.hidden = z; one.hidden = mode !== 0; mon.hidden = mode !== 1; own.hidden = all.hidden = mode !== 2; go2.hidden = mode !== 0; R.setAttribute('data-mode', mode);
      bk.setAttribute('data-view', mode === 1 ? '' : mode === 0 || prev ? 'month' : '30'); bk.setAttribute('href', base0 + (mode === 1 ? '' : '-day')); bk.querySelector('span').textContent = K.fm(C.back, { v: C.vw[mode === 1 ? 0 : mode === 0 || prev ? 1 : 2] });
      fw.hidden = mode !== 1; fw.querySelector('span').textContent = K.fm(C.to30, o); window.SIM.at = M.ym; window.SIM.links();
      $('.c2 .t').textContent = K.fm(mode === 2 ? bid.by ? C.h_by : C.h_bid : mode ? C.h_mon : C.h_day, o); $('.sim-foot .t').textContent = mode === 2 ? C.foot_bid : C.foot;
      if (!z) {
        map();
        if (mode === 2) {
          $('.dy-bid .bg').innerHTML = K.bidGrid(B, bt(), a, bid.q, bid.x, bid.by); $('.dy-sum .bs').innerHTML = K.bidSum(B, bt(), a, bid.q, bid.x);
          $('.dy-bid .bl i').style.background = bid.by ? 'linear-gradient(90deg,#E3ECFD,#1D4ED8)' : ''; $('.dy-bid .bl .nm').textContent = bid.by ? C.b_lgp : C.b_lgy; setBid(-1);
        } else if (mode) daysDraw();
        else chart();
      }
      R.setAttribute('data-d', M.days[j].d); R.setAttribute('data-a', a);
    }
    // 値段: 選んだ値段が、その月・その商品の上限より高ければ上限へ。開いた時と、待機の種類を替えた時だけ、その月に後から見ていちばん多かった値段に置く（管区・日・月を替えても、値段は動かない＝枠の30分と同じ決まり）
    function price0() { var T = K.topOf(B, bid.q), m = B.a[a][bid.q].m; if (!bid.w) bid.w = m ? m.b[0] : 5; bid.x = Math.max(1, Math.min(T, bid.w)); }
    // na＝管区・ym＝月・want＝日の番号（YYYY-MM-DD の日。無い日はその月の最後の日）。先に要るファイルを読み、全部そろってから替える
    function go(na, ym, want, quiet) {
      var me = ++busy, md = mode, m = st.m, ng = st.ng, pl = plain(); R.setAttribute('aria-busy', 'true');
      return get(ym).then(function (d) {
        return Promise.all([d, !pl ? get('sim/' + ym) : md === 1 ? get('sim/' + ym).catch(function () { return null; }) : null, md === 2 ? get('sim/' + ym + '-bid') : null]);
      }).then(function (x) {
        if (me !== busy) return false;      // 後から押した方だけを描く
        var n, d;
        if (!M || raw !== x[0] || M.key !== m + ng) { d = pl ? x[0] : K.conv(x[0], x[1], m, ng); d.key = pl ? m + true : m + ng; raw = x[0]; } else d = M;
        if (md === 1 && !d.bk && x[1]) d.bk = K.split(d, x[1], x[1].sets.indexOf('1111'));      // 毎日の棒の色分け（読めなければ1色）
        if (md === 2) B = x[2];
        n = d.days.length - 1; d.days.forEach(function (y, q) { if (+y.d.slice(8) === want) n = q; });
        M = d; j = n; a = na; if (want !== wd) wd = day(); R.removeAttribute('aria-busy'); draw();
        if (!quiet) window.SIM.set({ area: a, ym: M.ym }); if (!quiet) addr(); near(); line(); why(); return true;
      }, function (e) { if (me === busy) { R.removeAttribute('aria-busy'); if (M) $('.sim-a1').textContent = C.err; } if (!M) throw e; return false; });
    }
    // 電気の値段の線は、図を描いた後に読む（読めなければ線だけ出ない）
    function line() { if (J && J.ym === M.ym) return; var ym = M.ym; get('sim/' + ym + '-jepx').then(function (d) { if (M.ym !== ym) return; J = d; J.ym = ym; if (!mode && !none()) { var foc = document.activeElement === $('.dy-ch .pl'); chart(); if (foc) $('.dy-ch .pl').focus({ preventScroll: true }); } }, function () { /* 線だけ出ない */ }); }
    // 売り買いがマイナスの日の訳（前の日の値段は、月の1日だけ前の月のファイルから。充電しながら待機した日は、内訳を分けるために sim/ も読む）
    function why() {
      if (mode || none()) return;
      var M0 = M, j0 = j, a0 = a, c = M.days[j].a[a][0], d = new Date(Date.parse(M.days[j].d) - 864e5).toISOString().slice(0, 10), ym = d.slice(0, 7);
      if (idx.months.indexOf(ym) < 0 || !/[Ca-e]/.test(c)) return;
      (!M.bk && /[a-e]/.test(c) ? get('sim/' + M.ym).then(function (S) { M0.bk = K.split(M0, S, S.sets.indexOf('1111')); }) : Promise.resolve()).then(function () {
        if (!K.lossy(M0, j0, a0)) return; return get('sim/' + ym + '-jepx').then(function (Q) {
          if (M !== M0 || j !== j0 || a !== a0 || mode || none()) return;
          var y = Q.days.filter(function (x) { return x.d === d; })[0], t = y ? K.lossHTML(M, j, a, y.a[a]) : ''; loss.innerHTML = t; loss.hidden = !t;
        });
      }).catch(function () { /* 訳の1行だけ出ない */ });
    }
    function near() { [-1, 1].forEach(function (q) { var m = idx.months[idx.months.indexOf(M.ym) + q]; if (m && (q < 0 || j > M.days.length - 4)) get(m).catch(function () { /* 先読みは、だめでもよい */ }); }); }      // となりの月を先に読む
    function day() { return +M.days[j].d.slice(8); }
    function step(d) { var n = j + d; if (n >= 0 && n < M.days.length) return go(a, M.ym, +M.days[n].d.slice(8)); var m = idx.months[idx.months.indexOf(M.ym) + d]; return m ? go(a, m, d > 0 ? 1 : 99) : Promise.resolve(false); }
    function month(d) { var m = idx.months[idx.months.indexOf(M.ym) + d]; return m ? go(a, m, wd) : Promise.resolve(false); }
    function area(n) { return go(n, M.ym, wd); }
    // 選んだ市場は、「どこで、いくら？」と同じ控えに覚える（行き先を行き来しても同じ選びのまま）
    function keep() { window.SIM.keep({ m: st.m === PRE[0] ? '' : st.m, ng: st.ng ? '' : '0' }); }
    function set(o) { if (o.m) st.m = o.m; if ('ng' in o) st.ng = o.ng; keep(); return go(a, M.ym, wd); }
    function setBidTo(o) { for (var x in o) bid[x] = o[x]; draw(); addr(); }
    function at(e, s) { return e.target.closest ? e.target.closest(s) : null; }
    function slotOf(e, el, n) { n = n || 48; var r = el.getBoundingClientRect(); return Math.max(0, Math.min(n - 1, Math.floor((e.clientX - r.left) / r.width * n))); }
    function rowOf(e, el) { var r = el.getBoundingClientRect(); return Math.max(0, Math.min(M.days.length - 1, Math.floor((e.clientY - r.top) / r.height * M.days.length))); }
    // 見方を替える。ブラウザの「戻る」で前の見方に戻れるように、住所の控えを1つ足す
    function turn(n) { if (n === mode) return; addr(); try { history.pushState(null, '', url() + location.hash); } catch (e) { /* 控えが無くても切り替えはできる */ } if (n === 2) prev = mode; mode = n; return go(a, M.ym, wd); }
    function pickBid(r, c) { bid.w = c + 1; go(a, M.ym, +B.days[r].d.slice(8)).then(function () { setBid(r, c); }); }
    // 自分の値段の表の指・マウス・キーの動き: move(行, 列)・pick(行, 列)・day(行)・列の数
    function table(el, move, pick, open, cols, first) {
      el.addEventListener('pointermove', function (e) { var p = at(e, '.gp'); if (e.pointerType !== 'mouse') return; if (p) move(rowOf(e, p), slotOf(e, p, cols())); });
      el.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') move(-1); });
      el.addEventListener('click', function (e) { var p = at(e, '.gp'), q = p || at(e, '.gl,.gb'); if (p) pick(rowOf(e, p), slotOf(e, p, cols())); else if (q) open(rowOf(e, q)); });
      el.addEventListener('keydown', function (e) {
        if (!at(e, '.gp')) return;
        var c = cell || first(), d = { ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[e.key];
        if (e.key === 'Enter' && cell) { e.preventDefault(); pick(c.r, c.c); $('.dy-bid .gp').focus({ preventScroll: true }); return; }
        if (!d) return; e.preventDefault(); move(Math.max(0, Math.min(M.days.length - 1, c.r + d[0])), Math.max(0, Math.min(cols() - 1, c.c + d[1])));
      });
      el.addEventListener('focusin', function (e) { if (e.target.matches('.gp:focus-visible')) { var c = cell || first(); move(c.r, c.c); } });
    }
    function bind() {
      mP.addEventListener('click', function () { month(-1); }); mN.addEventListener('click', function () { month(1); }); dP.addEventListener('click', function () { step(-1); }); dN.addEventListener('click', function () { step(1); });
      selM.addEventListener('change', function () { go(a, selM.value, wd); }); selD.addEventListener('change', function () { go(a, M.ym, +M.days[+selD.value].d.slice(8)); });
      $('[data-seg="preset"]').addEventListener('click', function (e) { var b = at(e, 'button'); if (b) set({ m: PRE[+b.getAttribute('data-v')], ng: true }); });
      // 切り替えと、図の題の行の「戻る」「見る」: この頁の中の見方は、頁を移らずに替える（毎月は、ただのリンク）
      R.addEventListener('click', function (e) { var x = at(e, 'a[data-view]'), v = x && x.getAttribute('data-view'); if (!v || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button) return; e.preventDefault(); turn(v === 'month' ? 1 : 0); });
      $('.sim-tg.own').addEventListener('click', function () { turn(mode === 2 ? prev : 2); });
      window.addEventListener('popstate', function () { if (location.search.slice(1) === url().split('?')[1]) return; back = ''; var w = read(); go(w.a < 0 ? a : w.a, w.ym, w.d, true); });
      $$('.sim-tg.mk').forEach(function (b, n) { b.addEventListener('click', function () { var m = st.m.split(''); m[n] = m[n] === '1' ? '0' : '1'; set({ m: m.join('') }); }); });
      $('.sim-tg.ng').addEventListener('click', function () { set({ ng: !st.ng }); }); $('.sim-tg.by').addEventListener('click', function () { setBidTo({ by: bid.by ? 0 : 1 }); });
      selK.addEventListener('change', function () { setBidTo({ q: selK.selectedIndex, w: 0 }); });
      rng.addEventListener('input', function () { bid.w = +rng.value; draw(); }); rng.addEventListener('change', addr);
      [['.mi', -1], ['.pu', 1]].forEach(function (x) { $('.dy-gx ' + x[0]).addEventListener('click', function () { setBidTo({ w: bid.x + x[1] }); }); });
      var ch = $('.dy-ch'), mp = $('.sim-map');
      mp.addEventListener('click', function (e) { var g = at(e, '[data-i]'); if (g) area(+g.getAttribute('data-i')); });
      mp.addEventListener('keydown', function (e) { var g = e.key === 'Enter' || e.key === ' ' ? at(e, '.sim-a') : null; if (g) { e.preventDefault(); g.dispatchEvent(new MouseEvent('click', { bubbles: true })); } });
      ch.addEventListener('pointermove', function (e) { var p = at(e, '.pl'); if (p && (e.pointerType === 'mouse' || e.buttons)) setSlot(slotOf(e, p)); });
      ch.addEventListener('pointerleave', function () { setSlot(-1); });
      ch.addEventListener('click', function (e) { var p = at(e, '.pl'); if (p) setSlot(slotOf(e, p), true); });
      go2.addEventListener('click', function () { setSlot(K.best(M.days[j].a[a]), true); $('.dy-ch .pl').focus({ preventScroll: true }); });
      ch.addEventListener('keydown', function (e) { var d = { ArrowRight: 1, ArrowLeft: -1 }[e.key], n = +$('.dy-ch .pl').getAttribute('aria-valuenow'); if (e.key === 'Home') n = 0; else if (e.key === 'End') n = 47; else if (d) n = Math.max(0, Math.min(47, n + d)); else return; hov = -1; setSlot(n, true); e.preventDefault(); });
      var gr = $('.dy-grid'), ba = $('.dy-band');
      function pick(n) { return go(a, M.ym, +M.days[n].d.slice(8)); }
      function bcell(e) { var p = at(e, '.bd'), r = p && p.getBoundingClientRect(); return p && [slotOf(e, p, M.days.length), Math.max(0, Math.min(47, Math.floor((e.clientY - r.top) / r.height * 48)))]; }
      gr.addEventListener('click', function (e) { var b = at(e, 'button[data-n]'); if (b) pick(+b.getAttribute('data-n')); });
      gr.addEventListener('keydown', function (e) { var d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; e.preventDefault(); step(d).then(function () { var b = $('.dy-grid li.on button'); if (b) b.focus({ preventScroll: true }); }); });
      ba.addEventListener('pointermove', function (e) { var c = e.pointerType === 'mouse' && bcell(e); if (c) setCell(c[0], c[1]); });
      ba.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') setCell(-1); });
      ba.addEventListener('click', function (e) { var c = bcell(e); if (c) { k = c[1]; pick(c[0]).then(function () { setCell(c[0], c[1]); }); } });
      window.addEventListener('resize', fit);
      table($('.dy-bid .bg'), setBid, pickBid, function (r) { go(a, M.ym, +B.days[r].d.slice(8)); }, function () { return K.topOf(B, bid.q); }, function () { return { r: bt(), c: bid.x - 1 }; });
      all.addEventListener('click', function (e) { var p = at(e, '.bm'); if (p) setBidTo({ w: slotOf(e, p, +p.getAttribute('data-t')) + 1 }); });
    }
    var back = '';      // 住所に日も見方も無い時だけ: この訪問の間に見ていた画面（addr() が覚えた物）
    function q(n) { var m = String(location.search + back).match(new RegExp('[?&]' + n + '=([^&#]*)')); try { return m ? decodeURIComponent(m[1]) : ''; } catch (e) { return ''; } }
    // 住所（と、この訪問の控え）から、見る画面を決める → 管区・月・日。
    // 日: ?d=（無い日は見ない）→ ?ym= か、ほかの札で選んだ月（日の番号は、前に見ていた日のまま。無ければ最後の日）→ いちばん新しい日。管区: ?a= か ?area= → 控え → その日いちばん多い管区。市場: ?m=・?ng= → 控え（「毎月」と同じ）→ 全部
    function read() {
      var s = window.SIM.get(), ym = q('ym') || s.ym; if (!q('d')) back = '&' + window.SIM.kept().day.replace(/(^|&)(a|m|ng)=[^&]*/g, '');
      var d = q('d'), w = 99, o = /^[01]{5}$/.test(q('m')) || q('ng') ? { m: q('m'), ng: q('ng') } : window.SIM.kept(), na = window.SIM.AREAS.indexOf(q('a') || q('area'));
      if (/^\d{4}-\d{2}-\d{2}$/.test(d)) { w = +d.slice(8); if (!back || !ym) ym = d.slice(0, 7); if (ym + d.slice(7) > idx.last) w = 99; }
      if (idx.months.indexOf(ym) < 0) { ym = idx.last.slice(0, 7); w = 99; }
      mode = Math.max(0, MODE.indexOf(q('view'))); st.m = /^[01]{5}$/.test(o.m) ? o.m : PRE[0]; st.ng = o.ng !== '0';
      bid.q = Math.max(0, '15234'.indexOf(q('k') || '1')); bid.by = q('c') === 'p' ? 1 : 0; if (/^\d{1,2}$/.test(q('t')) && +q('t') < 48) k = +q('t'); if (/^\d{1,2}$/.test(q('x')) && +q('x') > 0) bid.w = +q('x');
      return { a: na < 0 ? s.area : na, ym: ym, d: w };
    }
    // 絵は頁に焼いてある。数を読めた時だけ板を動かす（読めない時は焼いた日の絵のまま、板を消す）
    fetch(base + 'index.json', { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (ix) {
      if (!ix || !ix.months || !ix.last) throw new Error('bad'); idx = ix;
      var w = read(), ym = w.ym, na = w.a; keep();
      return get(ym).then(function (m) { bind(); return go(na < 0 ? K.top(m, w.d > 31 ? m.days.length - 1 : Math.max(0, m.days.findIndex(function (x) { return +x.d.slice(8) === w.d; }))) : na, ym, w.d, true); });
    }).then(function (ok) { if (!ok) throw new Error('bad'); if (PRE.indexOf(st.m) < 0 || (!st.ng && works()) || (mode === 2 && bid.by)) more.open = true; R.setAttribute('data-ready', '1'); R.__sim = { go: go, step: step, url: url, kit: K, set: set, state: function () { return { a: a, ym: M.ym, d: M.days[j].d, mode: mode, slot: k, last: idx.last, m: st.m, ng: st.ng, kind: B ? B.kinds[bid.q][0] : '', x: bid.x, by: bid.by }; }, month: function () { return M; }, bid: function () { return B; } }; })
      .catch(function (e) { if (!M) { R.classList.add('sim-off'); R.setAttribute('data-ready', '0'); } if (window.console) console.warn('sim-day', e); });
  }
  document.querySelectorAll('[data-sim-day]').forEach(start);
})();
