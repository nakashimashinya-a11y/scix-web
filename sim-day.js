/* 売上ラボの道具の、日ごとの部品（2026-12-27・2026-12-31 に「地図 → 月 → その月の全部の日」の2段へ）。段・管区・月・市場・地図・毎月の棒は /sim-earn.js が持つ。
   kit(C)＝描く所。字を返すだけの関数で、頁に焼く時も scripts/sim_day.py が node で同じ物を動かす（焼いた絵＝動いた後の絵）。C＝字と色の設定。
   view(…)＝動く所: 選んだ月の1日〜末日の一覧（rows()）・行のすぐ下に開く1日の図（chart()）・自分の値段の表（bidGrid()）。
   中島さん 2026-12-31「選んだ管区のその月の、毎日の売上と３０分ごとのコマをずーと並べて」。
   目盛りは動かさない（中島さん 2026-12-27「グラフのスケールが自動…だとなんか比較できない」「ぜんぶそう」）: 「全部の市場に出した時」の、その月・9つの管区ぜんぶから決める（sc()・一覧のコマは scC()）。
     市場・管区・日・値段を替えても動かず、月を替えた時だけ替わる。飛び抜けた30分に合わせると普段の棒が読めないので、枠の端で切って ▲ を付ける。
   数の元は /research/bess-day/<YYYY-MM>.json（毎朝、昨日の分が足される）。ここでは数を作らない: 額はその日の合計（a[2]）と30分ごとの稼ぎ（a[1]）をそのまま出し、足すだけ。
     days[].a[管区] = [48字（していた事: 1〜5 待機の商品・a〜e 充電しながら待機・C 充電・D 放電・- なし）, 30分ごとの稼ぎ（円）48個, その日の売上（円）, 天気の言葉, 天気の種類, [平均,最高,最低], 日照, 雨, 太陽光MWh, …]
   市場を切った時・ネガポジを「やらない」にした時の数と、売った市場ごとの色分けは /research/bess-day/sim/<YYYY-MM>.json（選び方ごとに計算ずみの1日）、自分の値段は <YYYY-MM>-bid.json（まとめた数だけ）、電気の値段は <YYYY-MM>-jepx.json。 */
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
      o.bk = split(M, S, q); o.solo = solo(S, q);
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
    // 売り買いする時間を、前の日までの7日の平均の値段で決めた管区か（卸だけを選んだ時と、選んだ市場の中で、その動かし方がその月にいちばん多くなった時）
    function solo(S, q) { var p = S.sets.indexOf('0001'), a = [], i; for (i = 0; i < 9; i++) a.push(q >= 0 && S.days.every(function (d) { return d.a[i].i.charAt(q) === d.a[i].i.charAt(p); })); return a; }
    // その日の売り買いの時間を、何日の平均の値段で決めたか（待機も売った日と、上の solo の管区は7日・ほかの市場も選んだ時の、卸だけで動かした日は1日）
    function stby(M, j, a) { return /[1-5a-e]/.test(M.days[j].a[a][0]); }
    function back(M, a, j) { return (M.solo && M.solo[a]) || stby(M, j, a) ? 7 : 1; }
    // その時に見えていた、いちばん新しい値段が何日前の物か。2026年3月13日までは1週間分（土曜〜金曜）の待機をまとめて前の週の火曜に申し込んだので、待機も売った日は3〜9日前
    function seen(M, j, a) { var d = M.days[j].d; return d < '2026-03-14' && stby(M, j, a) ? (new Date(Date.parse(d)).getUTCDay() + 1) % 7 + 3 : 1; }
    // 電気の売り買いがマイナスの日に、訳を1行。時間を決めた時に見ていた値段で同じ時間に売り買いしたら黒字だった日（＝当てが外れた日）だけに出す。ほかの訳の日・前の値段がそろわない日には出さない
    // Y＝時間を決めるのに見た30分ごとの値段（見えていた最後の日〔seen〕から back 日ぶんの平均）。1回の充電で買う電気は、1回に売れる電気の BUY 倍（充電と送電で減る分・送電で減る分は管区で違う。北海道→九州）
    var BUY = [1.264, 1.271, 1.251, 1.252, 1.247, 1.258, 1.26, 1.256, 1.245];
    function trade(M, j, a) { var x = M.days[j].a[a], s = 0, k; if (M.bk) return M.bk[j][a][3]; if (hasN(M, j, a)) return 0; for (k = 0; k < 48; k++) if ('CD'.indexOf(x[0].charAt(k)) >= 0) s += x[1][k]; return s; }
    function lossy(M, j, a) { var t = trade(M, j, a); return t < 0 && rnd(-t / 1000) > 0; }
    function lossHTML(M, j, a, Y) {
      var c = M.days[j].a[a][0], s = 0, k, q; if (!Y || !lossy(M, j, a)) return '';
      for (k = 0; k < 48; k++) { q = c.charAt(k); if (q === 'D') s += Y[k]; else if (q === 'C' || neg(q)) s -= Y[k] * BUY[a]; }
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
    // ---------------- 一覧: 選んだ月の1日〜末日を1行ずつ（日・天気・売上・売った市場の色の横の棒・48コマ）
    // コマの目盛り: その月・9つの管区の稼ぎの95%が入る額（5,000円きざみ）。管区・日・市場を替えても動かない。はみ出したコマは頭で切って印
    var CH = 26;
    function scC(F) { if (!F.cu) { var v = []; F.days.forEach(function (x) { x.a.forEach(function (y) { y[1].forEach(function (e) { if (e > 0) v.push(e); }); }); }); F.cu = Math.max(1e4, up(pq(v, 0.95), 5e3)); } return F.cu; }
    // 48コマ: 高さ＝その30分の額（稼ぎも払いも同じ物差し・払った額は灰色）・地の薄い色＝していた事。c＝48字（無ければ地の色なし・棒は1色）
    function cells(c, e, top) {
      var bg = {}, seg = {}, cut = '', o = '', k, n, q;
      if (c) for (k = 0; k < 48; k = n) { q = c.charAt(k); n = k + 1; while (n < 48 && c.charAt(n) === q) n++; q = col(q); bg[q] = (bg[q] || '') + 'M' + k * 10 + ' 0h' + (n - k) * 10 + 'v' + CH + 'H' + k * 10; }
      for (k = 0; k < 48; k++) { if (!rnd(e[k])) continue; q = e[k] < 0 ? C.cc : c ? col(c.charAt(k)) : C.NET; seg[q] = (seg[q] || '') + 'M' + (k * 10 + 5) + ' ' + CH + 'v-' + fx(Math.max(1.2, Math.min(Math.abs(e[k]) / top, 1) * CH)); if (Math.abs(e[k]) > top) cut += 'M' + (k * 10 + 2) + ' 7l3 -5l3 5z'; }
      for (q in bg) o += '<path class="b" fill="' + q + '" d="' + bg[q] + '"/>';
      for (q in seg) o += '<path class="s" stroke="' + q + '" d="' + seg[q] + '"/>';
      return '<span class="ce"><svg viewBox="0 0 480 ' + CH + '" preserveAspectRatio="none" aria-hidden="true">' + o + (cut ? '<path fill="#fff" d="' + cut + '"/>' : '') + '</svg></span>';
    }
    function hbar(p, t, top) { return '<span class="dl-m">' + stack(p, t).map(function (y, c) { return y > 0 ? '<i style="width:' + (y / top * 100).toFixed(2) + '%;background:' + (c < 5 ? C.mc[c] : C.NET) + '"></i>' : ''; }).join('') + '</span>'; }
    function row(M, i, a, F) {
      var x = M.days[i], y = x.a[a], h = holN(x), wx = y[3] ? y[3][C.li] : '';
      return '<li data-n="' + i + '"><button type="button" class="dr" data-n="' + i + '" aria-expanded="false" aria-label="' + esc(dt(x.d, C.rdate) + (h ? C.lp + h + C.rp : '') + ' ' + dayVal(y[2]) + (wx ? ' ' + wx : '')) + '"><span class="d' + wcls(x.d, x.hol) + '">' + (+x.d.slice(8)) + '<small>' + esc(C.wk[wd(x.d)]) + '</small></span>' +
        '<span class="wx"' + (wx ? ' title="' + esc(wx) + '"' : '') + '>' + (y[4] ? '<svg viewBox="0 0 24 24" aria-hidden="true"><use href="#wx-' + y[4] + '"/></svg>' : '') + '</span><span class="y' + (y[2] < 0 ? ' mi' : '') + '">' + tenth(y[2]) + '</span>' + hbar(parts(M, i, a), y[2], sc(F).day) + cells(y[0], y[1], scC(F)) + '</button></li>';
    }
    function mean(M, a) { var n = M.days.length, e = Z48.slice(), p = null; M.days.forEach(function (x, i) { x.a[a][1].forEach(function (v, k) { e[k] += v / n; }); var q = parts(M, i, a); if (q) p = (p || [0, 0, 0, 0, 0]).map(function (v, k) { return v + q[k] / n; }); }); return { t: sum(M, a) / n, p: p, e: e }; }
    // 終わりの2行: 1日の平均（何時に稼ぐ管区か）と、途中の月なら、次の日の分がいつ足されるか
    function rows(M, a, F) {
      var m = mean(M, a), d = +M.upto.slice(8), nx = function (n) { return new Date(Date.parse(M.upto) + n * 864e5).toISOString().slice(0, 10); };
      return M.days.map(function (x, i) { return row(M, i, a, F); }).join('') + '<li class="av"><span class="dr"><span class="d">' + esc(C.avg) + '</span><span class="wx"></span><span class="y">' + tenth(m.t) + '</span>' + hbar(m.p, m.t, sc(F).day) + cells('', m.e, scC(F)) + '</span></li>' +
        (d < nDays(M.ym) ? '<li class="nx">' + esc(fm(C.next, { d: d + 1, a: dt(nx(1), C.md), b: dt(nx(2), C.md) })) + '</li>' : '');
    }
    // 指したコマの中身（一覧の頭の1行）。i＝日の番号（-1＝1日の平均）
    function readHTML(M, i, a, k, P) {
      var t = hm(k) + '〜' + hm(k + 1), x, c;
      if (i < 0) return '<b class="t">' + esc(C.avg_l) + ' ' + t + '</b> <b>' + esc(yen(rnd(mean(M, a).e[k]))) + '</b>';
      x = M.days[i]; c = x.a[a][0].charAt(k);
      return '<b class="t">' + esc(dt(x.d, C.dopt)) + ' ' + t + '</b> <span>' + doing(c, x.a[a][1][k]) + '</span> <b>' + esc(yen(x.a[a][1][k])) + '</b>' + (P ? ' <span class="p">' + esc(C.t_price) + ' ' + esc(fm(C.kwh, { v: String(P[k]) })) + '</span>' : '');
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
    [['rnd', rnd], ['fm', fm], ['dt', dt], ['hm', hm], ['esc', esc], ['col', col], ['neg', neg], ['act', act], ['sw', sw], ['nb', nb], ['doing', doing], ['dayVal', dayVal], ['moneyMan', moneyMan], ['yen', yen], ['vals', vals], ['sum', sum], ['top', top], ['best', best], ['sc', sc], ['scP', scP], ['scB', scB], ['lossHTML', lossHTML], ['lossy', lossy], ['back', back], ['seen', seen], ['solo', solo], ['BUY', BUY], ['tag', tag], ['curHTML', curHTML], ['chart', chart], ['keyHTML', keyHTML], ['slotHTML', slotHTML], ['skyHTML', skyHTML],
      ['parts', parts], ['stack', stack], ['scC', scC], ['mean', mean], ['rows', rows], ['readHTML', readHTML], ['hours', hours], ['dmixHTML', dmixHTML], ['dayOpts', dayOpts], ['monOpts', monOpts], ['fills', fills], ['conv', conv], ['split', split], ['kn', kn], ['topOf', topOf], ['yn', yn], ['bidDay', bidDay], ['bidVals', bidVals], ['bidAns', bidAns], ['bidGrid', bidGrid], ['bidSum', bidSum], ['bidCell', bidCell]].forEach(function (x) { K[x[0]] = x[1]; });
    return K;
  }
  if (typeof document === 'undefined') { module.exports = kit; return; }      // node（焼く時・試験）

  // ================================================================ 動き: 一覧・開いた1日・自分の値段の表（段・管区・月・市場は sim-earn.js が持つ）
  // S＝いま選んでいる物（sim-earn.js と同じ1つ）: S.M＝描く月（選んだ市場）・S.raw＝全部の市場の月（目盛りの元）・S.J＝電気の値段の月・S.B＝自分の値段の月
  //   S.day＝開いている日（0＝閉じている）・S.k＝人が押した30分（-1＝まだ）・S.q S.x S.w S.by S.bd＝自分の値段の 商品・出す値段・人が選んだ値段・割合で見る・日
  // app＝ go(替える物)・step(前後の日)・get(ファイル)・months()
  function view(R, C, K, S, app) {
    var V = {}, $ = function (s) { return R.querySelector(s); }, ul = $('.dl-u'), rd = $('.dl-rd'), lc = $('.dl-lc'), one = $('.dy-one'), slot = $('.dy-slot'), go2 = $('.dy-best'), loss = $('.dy-loss'), own = $('.dy-bid'), all = $('.dy-sum'), cell = null, hov = -1, j = -1;
    function at(e, s) { return e.target.closest ? e.target.closest(s) : null; }
    function slotOf(x, el, n) { n = n || 48; var r = el.getBoundingClientRect(); return Math.max(0, Math.min(n - 1, Math.floor((x - r.left) / r.width * n))); }
    function price(i) { var J = S.J, p = J && J.ym === S.M.ym && i >= 0 && J.days.filter(function (x) { return x.d === S.M.days[i].d; })[0]; return p ? p.a[S.a] : null; }
    // ---- 一覧
    function point(i, k) {      // i＝日の番号（-1＝1日の平均・-2＝指していない）
      var o = R.querySelector('.dl-u .hv'); if (o) o.classList.remove('hv');
      lc.style.display = i < -1 ? 'none' : 'block';
      if (i < -1) { rd.innerHTML = '<span class="hint">' + K.esc(C.l_hint) + '</span>'; return; }
      o = i < 0 ? ul.querySelector('.av') : ul.querySelector('li[data-n="' + i + '"]'); if (o) o.classList.add('hv');
      lc.style.setProperty('--k', k); rd.innerHTML = K.readHTML(S.M, i, S.a, k, price(i));
    }
    V.list = function () {
      var f = document.activeElement, n = f && ul.contains(f) && !one.contains(f) ? f.getAttribute('data-n') : null, keep = one.contains(f) ? f : null;
      if (one.parentNode !== V.home) V.home.appendChild(one);
      ul.innerHTML = K.rows(S.M, S.a, S.raw); $('.c3 .lg').innerHTML = K.keyHTML(S.M, -1, S.a) + '<span class="pay">' + K.esc(C.l_pay) + '</span>';
      point(-2); V.open();
      if (keep) keep.focus({ preventScroll: true }); else if (n !== null && (n = ul.querySelector('button[data-n="' + n + '"]'))) n.focus({ preventScroll: true });
    };
    V.home = one.parentNode;
    // ---- 開いた1日（その日の行のすぐ下）
    V.open = function () {
      var o = ul.querySelector('.op'), li, h; j = -1;
      if (one.parentNode !== V.home) V.home.appendChild(one);
      if (o) o.remove();
      ul.querySelectorAll('.dr[aria-expanded="true"]').forEach(function (b) { b.setAttribute('aria-expanded', 'false'); });
      if (!S.day) return;
      S.M.days.forEach(function (x, i) { if (+x.d.slice(8) === S.day) j = i; });
      if (j < 0) return;
      li = ul.querySelector('li[data-n="' + j + '"]'); li.firstChild.setAttribute('aria-expanded', 'true');
      o = document.createElement('li'); o.className = 'op'; li.after(o); o.appendChild(one);
      h = S.M.days[j].hol; $('.dy-one .dt').textContent = K.dt(S.M.days[j].d, C.h_day) + (h ? C.lp + h[C.li] + C.rp : '');
      $('.dy-one .dn').disabled = S.M.days[j].d === app.last(); $('.dy-one .dp').disabled = !app.has(-1) && j === 0;
      $('.dy-one .mix').innerHTML = K.dmixHTML(S.M, j, S.a, S.m); loss.hidden = true; chart(); why();
    };
    // 枠（選んだ30分）は、人が動かすまで、その日のいちばん高い所。人が押した後は、日・管区・市場・月を替えても同じ時刻のまま
    function chart() {
      var P = price(j), b = K.best(S.M.days[j].a[S.a]);
      $('.dy-ch').innerHTML = K.chart(S.M, j, S.a, P, S.raw, P ? K.scP(S.J) : 0, S.k >= 0 ? S.k : b); $('.dy-ft .sim-keys').innerHTML = K.keyHTML(S.M, j, S.a, P, S.raw); $('.dy-wx').innerHTML = K.skyHTML(S.M, j, S.a, app.last()); setSlot(-1);
    }
    function setSlot(n, pin) {
      var y = S.M.days[j].a[S.a], b = K.best(y), pl = $('.dy-ch .pl');
      if (pin) { S.k = n; hov = -1; app.addr(); } else hov = n;
      n = hov >= 0 ? hov : S.k >= 0 ? S.k : b;
      $('.dy-ch .cu').innerHTML = K.curHTML(S.M, j, S.a, n, S.raw); slot.innerHTML = K.slotHTML(S.M, j, S.a, n, n === b && y[1][b] > 0, price(j));
      go2.textContent = K.fm(C.best_go, { t: K.hm(b) }); go2.style.visibility = (S.k >= 0 ? S.k : b) === b || !(y[1][b] > 0) ? 'hidden' : '';      // 場所は取ったまま（図の高さを動かさない）
      pl.setAttribute('aria-valuenow', n); pl.setAttribute('aria-valuetext', K.hm(n) + '–' + K.hm(n + 1) + ' ' + K.act(y[0].charAt(n)) + ' ' + (K.nb(y[0].charAt(n), y[1][n]) ? C.nb + ' ' : '') + K.yen(y[1][n]));
    }
    // 電気の値段が後から届いた時: 開いた日の線と、一覧の1行の値段だけ
    V.line = function () { if (j < 0 || !S.day) return; var f = document.activeElement === $('.dy-ch .pl'); chart(); if (f) $('.dy-ch .pl').focus({ preventScroll: true }); };
    // 売り買いがマイナスの日の訳（時間を決めるのに見た日の値段。月の初めは前の月のファイルからも読む。1日でも足りなければ出さない）
    function why() {
      var M0 = S.M, j0 = j, a0 = S.a, n = K.back(M0, a0, j), s0 = K.seen(M0, j, a0), D = [], F = [], i, d;
      if (!/[Ca-e]/.test(M0.days[j].a[a0][0]) || !K.lossy(M0, j0, a0)) return;
      for (i = s0; i < s0 + n; i++) { d = new Date(Date.parse(M0.days[j].d) - i * 864e5).toISOString().slice(0, 10); D.push(d); if (F.indexOf(d.slice(0, 7)) < 0) F.push(d.slice(0, 7)); }
      if (F.some(function (m) { return app.months().indexOf(m) < 0; })) return;
      Promise.all(F.map(function (m) { return app.get('sim/' + m + '-jepx'); })).then(function (Q) {
        if (S.M !== M0 || j !== j0 || S.a !== a0) return;
        var P = {}, t = ''; Q.forEach(function (q) { q.days.forEach(function (x) { P[x.d] = x.a[a0]; }); });
        if (D.every(function (d) { return P[d]; })) t = K.lossHTML(M0, j, a0, P[D[0]].map(function (_, k) { return D.reduce(function (s, d) { return s + P[d][k]; }, 0) / n; }));
        loss.innerHTML = t; loss.hidden = !t;
      }).catch(function () { /* 訳の1行だけ出ない */ });
    }
    V.day = function () { return j; };
    // ---- 自分の値段で申し込む
    function mark(r, c, rows, cols, html, sum) {
      cell = { r: r, c: c }; var g = own.querySelector('.gc'); if (!g) return;
      g.style.display = 'block'; g.nextElementSibling.innerHTML = sum ? K.tag(sum, c, cols, r ? 100 - r / rows * 100 : 100 - 1 / rows * 100) : '';      // 額の札はますのすぐ上（いちばん上の行だけ、すぐ下）
      g.style.width = 100 / cols + '%'; g.style.left = c / cols * 100 + '%'; g.style.top = r / rows * 100 + '%'; g.style.height = 100 / rows + '%'; own.querySelector('.dy-gslot').innerHTML = html;
    }
    // 指していない時は、いま選んでいる日と値段のます（つまみで来ても、ますを押して来ても、同じ画面）
    function setBid(r, c) { var on = r < 0, B = S.B, e; if (on) { r = V.bt(); c = S.x - 1; } e = K.bidDay(B, r, S.a, S.q, c + 1); mark(r, c, B.days.length, K.topOf(B, S.q), K.bidCell(B, r, S.a, S.q, c + 1) + (on ? '<small>' + K.esc(C.b_hint) + '</small>' : ''), !e.st ? K.dayVal(e.y) : ''); }
    V.bt = function () { var n = S.B.days.length - 1; S.B.days.forEach(function (x, q) { if (+x.d.slice(8) === S.bd) n = q; }); return n; };
    // 値段: 選んだ値段が、その月・その商品の上限より高ければ上限へ。開いた時と、商品を替えた時だけ、その月に後から見ていちばん多かった値段に置く
    V.price0 = function () { var T = K.topOf(S.B, S.q), m = S.B.a[S.a][S.q].m; if (!S.w) S.w = m ? m.b[0] : 5; S.x = Math.max(1, Math.min(T, S.w)); };
    V.bid = function () {
      $('.dy-bid .bg').innerHTML = K.bidGrid(S.B, V.bt(), S.a, S.q, S.x, S.by); $('.dy-sum .bs').innerHTML = K.bidSum(S.B, V.bt(), S.a, S.q, S.x);
      $('.dy-bid .bl i').style.background = S.by ? 'linear-gradient(90deg,#E3ECFD,#1D4ED8)' : ''; $('.dy-bid .bl .nm').textContent = S.by ? C.b_lgp : C.b_lgy; setBid(-1);
    };
    // ---- 指・マウス・キー
    // 行を押すと、その日が開く。画面の中の行の場所は動かさない（上で開いていた日が閉じても）。開いた図が下にはみ出す時だけ、見える所まで送る
    function still(el, f) { var t = el.getBoundingClientRect().top; f(); var n = el.isConnected ? el : one; window.scrollBy(0, n.getBoundingClientRect().top - t); }
    V.see = function () {
      var li = ul.querySelector('li[data-n="' + j + '"]'), r, t, top = $('.dl-h').offsetHeight + app.top(); if (!li) return;
      t = li.getBoundingClientRect().top; r = one.getBoundingClientRect().bottom + 12 - window.innerHeight;
      if (t < top) window.scrollBy(0, t - top - 4); else if (r > 0) window.scrollBy(0, Math.min(r, t - top - 4));
    };
    function cellOf(e) { var c = at(e, '.dl-u .ce'), li = c && c.closest('li'); return c && [li.className.indexOf('av') >= 0 ? -1 : +li.getAttribute('data-n'), slotOf(e.clientX, c)]; }
    ul.addEventListener('pointermove', function (e) { if (e.pointerType !== 'mouse') return; var c = cellOf(e); if (c) point(c[0], c[1]); else point(-2); });
    ul.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') point(-2); });
    ul.addEventListener('click', function (e) {
      var b = at(e, '.dl-u .dr'), c = cellOf(e), d, i; if (!b || !S.M) return;
      if (c) point(c[0], c[1]); if (!b.hasAttribute('data-n')) return;
      i = +b.getAttribute('data-n'); d = +S.M.days[i].d.slice(8);
      if (S.day === d) { still(b, function () { app.go({ day: 0 }); }); return; }      // もう1度押すと閉じる
      still(b, function () { app.go(c ? { day: d, k: c[1] } : { day: d }); }); V.see();
    });
    ul.addEventListener('keydown', function (e) { var d = { ArrowDown: 1, ArrowUp: -1 }[e.key], b = d && at(e, '.dr[data-n]'), n = b && ul.querySelector('button[data-n="' + (+b.getAttribute('data-n') + d) + '"]'); if (n) { e.preventDefault(); n.focus(); } });
    one.addEventListener('click', function (e) {
      var b = at(e, 'button'), p = at(e, '.pl'), t; if (p) { setSlot(slotOf(e.clientX, p), true); return; } if (!b) return;
      if (b === go2) { setSlot(K.best(S.M.days[j].a[S.a]), true); $('.dy-ch .pl').focus({ preventScroll: true }); }
      else if (b.matches('.dx')) { t = ul.querySelector('li[data-n="' + j + '"] button'); still(t, function () { app.go({ day: 0 }); }); V.vis(t); t.focus({ preventScroll: true }); }
      else { t = one.getBoundingClientRect().top; app.step(b.matches('.dn') ? 1 : -1).then(function () { window.scrollBy(0, one.getBoundingClientRect().top - t); }); }      // 前の日・次の日: 図は画面の同じ場所のまま
    });
    V.vis = function (el) { var t = el.getBoundingClientRect().top, top = $('.dl-h').offsetHeight + app.top(); if (t < top) window.scrollBy(0, t - top - 4); };
    one.addEventListener('pointermove', function (e) { var p = at(e, '.pl'); if (p && (e.pointerType === 'mouse' || e.buttons)) setSlot(slotOf(e.clientX, p)); });
    $('.dy-ch').addEventListener('pointerleave', function () { if (j >= 0 && S.day) setSlot(-1); });
    $('.dy-ch').addEventListener('keydown', function (e) { var d = { ArrowRight: 1, ArrowLeft: -1 }[e.key], n = +$('.dy-ch .pl').getAttribute('aria-valuenow'); if (e.key === 'Home') n = 0; else if (e.key === 'End') n = 47; else if (d) n = Math.max(0, Math.min(47, n + d)); else return; hov = -1; setSlot(n, true); e.preventDefault(); });
    var bg = $('.dy-bid .bg');
    function rowOf(e, el) { var r = el.getBoundingClientRect(), n = S.B.days.length; return Math.max(0, Math.min(n - 1, Math.floor((e.clientY - r.top) / r.height * n))); }
    function cols() { return K.topOf(S.B, S.q); }
    function pick(r, c) { S.w = c + 1; app.go({ bd: +S.B.days[r].d.slice(8) }); }
    bg.addEventListener('pointermove', function (e) { var p = at(e, '.gp'); if (e.pointerType === 'mouse' && p) setBid(rowOf(e, p), slotOf(e.clientX, p, cols())); });
    bg.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') setBid(-1); });
    bg.addEventListener('click', function (e) { var p = at(e, '.gp'), q = p || at(e, '.gl,.gb'); if (p) pick(rowOf(e, p), slotOf(e.clientX, p, cols())); else if (q) app.go({ bd: +S.B.days[rowOf(e, q)].d.slice(8) }); });
    bg.addEventListener('keydown', function (e) {
      if (!at(e, '.gp')) return; var c = cell || { r: V.bt(), c: S.x - 1 }, d = { ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[e.key];
      if (e.key === 'Enter') { e.preventDefault(); pick(c.r, c.c); $('.dy-bid .gp').focus({ preventScroll: true }); return; }
      if (!d) return; e.preventDefault(); setBid(Math.max(0, Math.min(S.B.days.length - 1, c.r + d[0])), Math.max(0, Math.min(cols() - 1, c.c + d[1])));
    });
    all.addEventListener('click', function (e) { var p = at(e, '.bm'); if (p) { S.w = slotOf(e.clientX, p, +p.getAttribute('data-t')) + 1; app.go({}); } });
    return V;
  }
  window.SIMDAY = { kit: kit, view: view };
})();
