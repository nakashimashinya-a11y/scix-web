/* 売上ラボの道具（2026-12-27・2026-12-31 に2段へ）。/column-bess-earnings（はじめは段①）と /column-bess-earnings-day（はじめは段②）が、同じ物を使う（日英中）。
   中島さん 2026-12-31「最初は 左：日本地図、右：選んだ管区の毎月。毎月を選ぶと 左：その管区の毎月グラフ 右 左で選んだ月の３０分ごとのグラフと１日の売上を１日〜３１日まで」「その月の途中まで毎日出してほしい」「いきなり地図のトップに戻るボタンも欲しい」。
   段①＝左に地図・右に毎月の棒。月の棒を押すと段②へ。段②＝左に同じ毎月の棒・右に、その月の1日〜末日の一覧（描くのは /sim-day.js）。3＝自分の値段で申し込む（左に地図・右に日×値段の表）。
   絵は scripts/sim_earn.py の tool() が焼いてある。ここは research/earnings/data.json と、終わっていない月の research/bess-day/now.json を後から読み、選んだ物で書き直すだけ（now.json が読めなければ、終わった月だけで動く）。
   数の式と形は sim_earn.py と同じ（calc・lead・rank・cols・mix）。足した後に四捨五入する（先に丸めて足さない）。
   選んだ物は1つの入れ物 S に持ち、住所とこの訪問の控えに書く。同じ選びなら、押した順が違っても同じ画面。 */
(function () {
  'use strict';
  var COL = ['#257de0', '#00b894', '#f47230', '#4a4a4a', '#0E7490'];
  var PRE = ['11111', '10010', '00010'], VIEW = { map: 1, month: 2, 30: 2, bid: 3 };
  var A = { ja: ['北海道', '東北', '東京', '中部', '北陸', '関西', '中国', '四国', '九州'], zh: ['北海道', '东北', '东京', '中部', '北陆', '关西', '中国', '四国', '九州'],
    en: ['Hokkaido', 'Tohoku', 'Tokyo', 'Chubu', 'Hokuriku', 'Kansai', 'Chugoku', 'Shikoku', 'Kyushu'] };
  var MN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var ORD = ['1st', '2nd', '3rd', '4th', '5th', '6th', '7th', '8th', '9th'];
  function rnd(v) { return Math.floor(v + 0.5); }
  function comma(n) { return String(n).replace(/\B(?=(\d{3})+$)/g, ','); }
  function fill(t, o) { return t.replace(/\{(\w+)\}/g, function (_, k) { return o[k]; }); }
  function works(m) { return m.charAt(3) === '1' && m.slice(0, 3) !== '000'; }      // 充電しながらの待機が効くのは、卸と待機の両方がある時だけ

  function start(root) {
    var lang = root.getAttribute('data-lang'), X = JSON.parse(root.querySelector('.sim-text').textContent), T = X.t, C = X.c, names = A[lang], home = +root.getAttribute('data-step'), DAY = root.getAttribute('data-day');
    // 部品が1つ無いだけで道具ごと止まらないように、無い部品は頁に出ない空の札で受ける
    var $ = function (s) { return root.querySelector(s) || document.createElement('button'); }, $$ = function (s) { return Array.prototype.slice.call(root.querySelectorAll(s)); };
    var K = window.SIMDAY.kit(C), S = { step: home, bid: 0, yr: 0, ym: '', a: -1, m: PRE[0], ng: true, net: 0, day: 0, k: -1, q: 0, x: 0, w: 0, by: 0, bd: 0, M: null, raw: null, J: null, B: null };
    var ROW = {}, NOW = {}, ML = [], done = '', top = 1, two = $('.sim-two'), busy = 0, cache = {}, V = null, YR = null, band = $('.sim-band'), still = window.matchMedia('(prefers-reduced-motion:reduce)').matches;
    function money(v) { var n = rnd(v), s = n < 0 ? '−' : ''; n = Math.abs(n); return s + (lang === 'en' ? '¥' + (n / 100).toFixed(2) + 'M' : comma(n) + (lang === 'ja' ? '万円' : '万日元')); }
    // 1年の額（1億円を超える）の書き方。short＝地図の中の短い字（sim_earn.py の big() と同じ）
    function big(v, short) {
      var n = Math.abs(rnd(v)), s = rnd(v) < 0 ? '−' : '', z = lang === 'ja' ? ['億', '円'] : ['亿', '日元'];
      if (lang === 'en') return s + '¥' + (n / 100).toFixed(1) + 'M';
      if (n < 10000) return money(v);
      return s + (short ? (n / 10000).toFixed(2) + z[0] : Math.floor(n / 10000) + z[0] + (n % 10000 ? comma(n % 10000) + '万' : '')) + z[1];
    }
    function dayL(d) { var y = d.slice(0, 4), m = +d.slice(5, 7), x = +d.slice(8); return lang === 'en' ? MN[m - 1].slice(0, 3) + ' ' + x + ', ' + y : y + '年' + m + '月' + x + '日'; }
    function end(ym) { return ym + '-' + new Date(Date.UTC(+ym.slice(0, 4), +ym.slice(5), 0)).getUTCDate(); }
    function ymL(ym) { var y = ym.slice(0, 4), m = +ym.slice(5); return lang === 'en' ? MN[m - 1] + ' ' + y : y + '年' + m + '月'; }
    function part(ym) { return NOW[ym] && !NOW[ym].complete ? NOW[ym] : null; }      // まだ終わっていない月
    function ymP(ym) { var p = part(ym); return p ? fill(T.upto, { m: ymL(ym), d: +p.upto.slice(8) }) : ymL(ym); }
    // 見る額: 料金を引いた後は、段①だけ（毎日の額には無い）。途中の月に無い時は、引く前の額
    function net(r) { return S.net && S.step === 1 && !S.bid && r.net && (S.ng || !works(S.m) || r.net_ng0); }
    function calc(r) {
      var key = S.m.slice(0, 4), cap = S.m.charAt(4) === '1', no = !S.ng && works(S.m);
      if (net(r)) return { s: null, t: (no ? r.net_ng0 : r.net)[key] + (cap ? r.cap_net : 0) };
      var s = (key === '0000' ? [0, 0, 0, 0] : (no ? r.combos_ng0 : r.c)[key]).concat(cap ? r.cap : 0);
      return { s: s, t: s[0] + s[1] + s[2] + s[3] + s[4] };
    }
    function full(r) { return r.c['1111'].reduce(function (a, b) { return a + b; }, 0) + r.cap; }      // 全部の市場・売上
    function some() { return S.m !== PRE[0] || (!S.ng && works(S.m)); }      // 全部の市場でない
    function plain() { return !some(); }
    // 全部の市場でない時だけ: 全部の市場に出した時との差（見る額は同じ物どうし）
    function gap(v) {
      if (!some()) return '';
      var r = ROW[S.ym][S.a], g = rnd(net(r) ? r.net['1111'] + r.cap_net : full(r)) - rnd(v);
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
      a = g.filter(function (j) { return j !== i; }).map(function (j) { return names[j]; });      // ほぼ並ぶ時は、並ぶ相手を添える（1つなら名前・2つからは数＝月と年の額を並べても字が重ならない長さ）
      return t + (a.length > 1 ? fill(T.r_ties, { n: a.length }) : fill(T.r_tie, { a: a[0] }));
    }
    function vals() { return ROW[S.ym].map(function (r) { return calc(r).t; }); }
    // 今日までの1年（中島さん 2027-01-01「今日までの年間売上も欲しい」）: 終わった月で終わる時は、続いた12か月。途中の月がある時は、途中の月＋間の11か月＋1年前の同じ月の残りの日（now.json の ago）。
    function nextYm(m) { var y = +m.slice(0, 4), k = +m.slice(5); return k === 12 ? (y + 1) + '-01' : y + '-' + (k < 9 ? '0' : '') + (k + 1); }
    // どの月を見ていても、いつも最新の日までの1年（sim_earn.py の year() と同じ）
    function year() {
      var L = ML[ML.length - 1], p = part(L), g = p && p.ago, use;
      function run12(u) { return u.length === 12 && u.every(function (m, k) { return !k || m === nextYm(u[k - 1]); }) ? u : null; }      // 12か月が続いていなければ、1年の額は出さない（抜けた月の分を二重に数えない）
      if (g && g.rows && run12(ML.slice(-12)) && g.rows.length === (g.days ? 9 : 0)) {
        use = ML.slice(-12); return { a: g.from || use[0] + '-01', b: p.upto, rows: use.map(function (m) { return ROW[m]; }).concat(g.days ? [g.rows] : []) };
      }
      use = ML.filter(function (m) { return !part(m); }).slice(-12);
      return !run12(use) ? null : { a: use[0] + '-01', b: end(use[11]), rows: use.map(function (m) { return ROW[m]; }) };
    }
    function yvals(f) { return names.map(function (_, i) { return YR.rows.reduce(function (s, r) { return s + f(r[i]); }, 0); }); }
    function check(b, on) { b.setAttribute('aria-checked', on ? 'true' : 'false'); }

    // 月の棒（中島さん 2027-01-01）: 1回目は、その月の額が出るだけ。はじめから選んである月でも、1回目では進まない。同じ棒をもう1度押すか「毎日を見る」で段②へ。tap＝段①で最後に押した棒の月
    var tap = '';
    // ================ 描く
    function draw() {
      var none = S.m === '00000' && !S.bid, w = works(S.m), p = PRE.indexOf(S.m), step = S.bid ? 3 : S.step, v = vals(), r = ROW[S.ym][S.a], mi = ML.indexOf(S.ym), t;
      if (step !== 1) tap = '';
      root.setAttribute('data-step', step); root.setAttribute('data-a', S.a);      // data-a は、下の案件の案内（/earn-road.js）が見る
      $$('.sim-vw a').forEach(function (x) { if (+x.getAttribute('data-step') === step) x.setAttribute('aria-current', 'page'); else x.removeAttribute('aria-current'); });
      if (rail) { if (step === 1) rail.setAttribute('aria-current', 'page'); else rail.removeAttribute('aria-current'); }
      $$('[data-seg="preset"] button').forEach(function (b, k) { b.setAttribute('aria-pressed', k === p && (S.ng || !w) ? 'true' : 'false'); });
      $$('.sim-tg.mk').forEach(function (b, k) { check(b, S.m.charAt(k) === '1'); b.hidden = !!S.bid; });
      t = $('.sim-tg.ng'); check(t, w && S.ng); t.disabled = !w; t.title = w ? '' : T.ng_why; t.hidden = !!S.bid;
      // 料金を引いた後: 毎日の額には無いので、段②では切った形で押せない（段①へ戻れば、元の選び）
      t = $('.sim-tg.net'); check(t, S.net && step === 1); t.disabled = step !== 1; t.title = step === 1 ? '' : T.net_why; $('.pk-net').hidden = !!S.bid;
      $('.net-n').textContent = step === 2 ? T.net_why : S.net && !net(r) ? T.net_part : ''; $('.net-n').hidden = !$('.net-n').textContent;
      $('.sim-tg.by').hidden = !S.bid; check($('.sim-tg.by'), S.by); check($('.sim-tg.own'), S.bid); $('.dy-gm').hidden = !!S.bid; ['.dy-gk', '.dy-gx', '.dy-d'].forEach(function (x) { $(x).hidden = !S.bid; });
      $('.sim-ym').value = S.ym; $$('.sim-prev.m').forEach(function (b) { b.disabled = mi <= 0; }); $$('.sim-next.m').forEach(function (b) { b.disabled = mi >= ML.length - 1; });
      two.hidden = none; $('.sim-ar').hidden = none; all.hidden = step !== 3; $('.sim-foot .t').textContent = step === 3 ? C.foot_bid : net(r) ? T.foot_net : T.foot;
      $('.sim-yr').hidden = none || step === 3 || !YR; $('.sim-mt').hidden = $('.sim-mc').hidden = step === 3 || !YR;
      if (none) { $('.sim-a1').textContent = T.none; $('.sim-sr').textContent = ''; $('.sim-band .v').textContent = ''; return; }
      if (step === 3) { bid(); return; }
      $('.sim-a1').innerHTML = '<b class="n">' + names[S.a] + '</b> <strong>' + (part(S.ym) ? money(v[S.a]) : fill(T.v, { v: money(v[S.a]) })) + '</strong> ' + gap(v[S.a]) + '<span class="w">' +
        fill(T.when, { m: ymP(S.ym), r: net(r) ? fill(T.when, { m: T.net, r: rank(v, S.a) }) : rank(v, S.a) }) + '</span>';
      strip(money(v[S.a]));
      var y = YR && yvals(function (x) { return calc(x).t; });      // 1年の額は、どの段でもいつも出す。地図の額だけ、月と年を選べる
      if (y) $('.sim-yr').innerHTML = '<strong>' + fill(T.yv, { v: big(y[S.a]) }) + '</strong> <span class="w">' + fill(T.yw, { d: dayL(YR.b), r: net(r) ? fill(T.when, { m: T.net, r: rank(y, S.a) }) : rank(y, S.a) }) + '</span>';
      $$('.sim-mt button').forEach(function (b, k) { b.setAttribute('aria-pressed', k === S.yr ? 'true' : 'false'); });
      if (y && S.yr) { map(y.map(function (x) { return big(x, true); }), y, Math.max.apply(null, yvals(full))); $('.sim-mc').textContent = fill(net(r) ? T.ycn : T.yc, { a: dayL(YR.a), b: dayL(YR.b) }); }
      else { map(v.map(money), v, Math.max.apply(null, ROW[S.ym].map(full))); $('.sim-mc').textContent = fill(net(r) ? T.ymn : T.ymc, { m: ymP(S.ym) }); }
      $$('.sim-ar button').forEach(function (b, k) { b.setAttribute('aria-pressed', k === S.a ? 'true' : 'false'); b.querySelector('em').textContent = money(v[k]); });
      $('.sim-sr').textContent = fill(T.aria, { m: ymP(S.ym), vals: names.map(function (n, k) { return n + ' ' + money(v[k]); }).join(lang === 'en' ? '; ' : '、') });
      bars();
      if (step === 2) $('.c3 .t').textContent = fill(T.list_h, { a: names[S.a], m: ymL(S.ym) });
    }
    // 長い一覧の途中でも見える細い帯
    function strip(v) { $('.sim-band .n').textContent = names[S.a]; $('.sim-band p .m').textContent = lang === 'en' ? ymP(S.ym).replace(/^([A-Z][a-z]{2})[a-z]*/, '$1') : ymP(S.ym); $('.sim-band .v').textContent = v; }
    // 地図: 濃い端＝hi・薄い端＝0（市場を減らすと地図が薄くなる）
    function map(txt, v, hi) {
      var f = K.fills(v, hi);
      $$('.sim-a').forEach(function (g) { var k = +g.getAttribute('data-i'); g.setAttribute('fill', f[k]); g.classList.toggle('on', k === S.a); g.setAttribute('aria-pressed', k === S.a ? 'true' : 'false'); });
      $$('.sim-l').forEach(function (g) { var x = g.querySelector('.v'); if (x) x.textContent = txt[+g.getAttribute('data-i')]; });
    }
    // 毎月の棒の目盛りの上の端（sim_earn.py の axis() と同じ）: 何を選んでも動かない
    function axis() {
      var big = 0, k = 0, S_ = [100, 200, 500, 1000, 2000, 5000, 10000, 20000];
      ML.forEach(function (m) { ROW[m].forEach(function (r) { big = Math.max(big, full(r)); }); });
      while (k < S_.length - 1 && big / S_[k] > 4) k++;
      return S_[k] * Math.ceil(big / S_[k]);
    }
    // 選んだ月の中身: 選んだ市場ごとの額（色の見本も兼ねる）。0の市場が在る時だけ、訳を1行（sim_earn.py の mix() と同じ）
    function mix(x) {
      if (!x.s) return '';
      var zero = false, one = S.m.replace(/0/g, '').length < 2, h = '<b>' + fill(T.mix, { m: ymP(S.ym) }) + '</b>';
      x.s.forEach(function (y, k) {
        if (S.m.charAt(k) !== '1') return;
        var z = !rnd(y); zero = zero || z;
        h += '<span' + (z ? ' class="z"' : '') + '><i style="background:' + COL[k] + '"></i>' + T.mk[k] + (one ? '' : ' <em>' + (z ? T.nil : money(y)) + '</em>') + '</span>';      // 1つだけの時は、上の額と同じなので書かない
      });
      return h + (zero && !one ? '<small>' + T.zero + '</small>' : '');
    }
    // 毎月の棒: 続いた12か月＋途中の月（sim_earn.py の span() と同じ）。焼いてある同じ棒の高さだけを替える（動いて見える）。段①と②で同じ部品・同じ目盛り
    function span() { var w = Math.min(ML.length, 12 + (part(ML[ML.length - 1]) ? 1 : 0)), n = ML.length, mi = ML.indexOf(S.ym), from = mi >= n - w ? n - w : Math.max(0, mi - w + 1); return ML.slice(from, from + w); }
    function bars() {
      var ms = span(), li = $$('.sim-cols li'), R = ms.map(function (m) { return ROW[m][S.a]; }), Y = R.map(calc), W = Y.map(function (x) { return x.t; }), z = top * 0.01, show = [], sn = net(ROW[S.ym][S.a]), grey = some() || (S.net && S.step === 1);
      function pc(v) { return (v / (top * 1.01) * 100).toFixed(2) + '%'; }
      [ms.indexOf(S.ym), W.indexOf(Math.max.apply(null, W)), W.indexOf(Math.min.apply(null, W)), W.length - 1].forEach(function (k) {
        if (!show.some(function (q) { return Math.abs(q - k) < 2; })) show.push(k);      // 狭い所で額の字を出す月
      });
      $('.c2 .t').textContent = fill(sn ? T.bars_net : T.bars_h, { a: names[S.a] });
      $('.sim-cols').classList.toggle('part', !!grey); $('.sim-dayl span').textContent = fill(T.go2, { m: ymL(S.ym) }); $('.sim-dayl').classList.toggle('tap', tap === S.ym);      // 棒を1回押したら、次に押す所を塗って見せる
      Y.forEach(function (x, k) {
        var pos = z, neg = z, e = li[k], b = e.firstElementChild, box = b.querySelectorAll('.p i'), m = +ms[k].slice(5), a = Math.abs(rnd(x.t)), on = ms[k] === S.ym, f = full(R[k]), pt = part(ms[k]);
        e.querySelector('u').style.height = pc(f);
        (x.s ? x.s.concat(0) : [0, 0, 0, 0, 0, x.t]).forEach(function (y, j) {
          if (Math.abs(rnd(y)) < 1) y = 0;
          neg -= Math.max(0, -y); box[j].style.bottom = pc(y >= 0 ? pos : neg); box[j].style.height = pc(Math.abs(y)); pos += Math.max(0, y);
        });
        e.className = [on ? 'on' : '', show.indexOf(k) >= 0 ? 'k' : '', m === 1 ? 'j' : '', pt ? 'pt' : ''].filter(Boolean).join(' ');
        b.setAttribute('data-ym', ms[k]); b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.setAttribute('aria-label', ymP(ms[k]) + ' ' + money(x.t)); b.title = on && (S.step !== 1 || tap === ms[k]) ? T.bar_go : T.bar_1;
        f += z; b.querySelector('b').style.bottom = pc(grey && f > pos && f - pos < top * 0.1 ? f : pos);      // 額の字は棒のすぐ上。点線の枠との差が小さい時は、枠を隠さないように枠の上
        b.querySelector('b').textContent = (rnd(x.t) < 0 ? '−' : '') + (lang === 'en' ? (a / 100).toFixed(1) : comma(a));
        b.querySelector('em').innerHTML = lang === 'en' ? MN[m - 1].charAt(0) + '<span class="x">' + MN[m - 1].slice(1, 3) + '</span>' : m + '<span>月</span>';
        b.querySelector('small').textContent = pt ? fill(T.pt, { d: +pt.upto.slice(8) }) : k === 0 || m === 1 ? ms[k].slice(0, 4) : '';
      });
      $('.sim-keys.mm').innerHTML = mix(Y[ms.indexOf(S.ym)]) + (grey ? '<span><i class="gr"></i>' + (sn ? T.g_net : T.g_all) + '</span>' : '');
    }
    // 自分の値段で申し込む（左に地図・右に日×値段の表）
    function bid() {
      var B = S.B, n, t, v; if (!B || B.ym !== S.ym) return;
      V.price0(); t = V.bt(); n = K.topOf(B, S.q); v = K.bidVals(B, t, S.q, S.x);
      $('.dy-d select').innerHTML = K.dayOpts(B, t); $('.dy-d .sim-prev').disabled = ML.indexOf(S.ym) <= 0 && !t; $('.dy-d .sim-next').disabled = B.days[t].d === last();
      $$('.dy-gk button').forEach(function (b, k) { b.setAttribute('aria-pressed', k === S.q ? 'true' : 'false'); }); rng.max = n; rng.value = S.x; rng.setAttribute('aria-valuetext', K.yn(S.x)); rng.style.setProperty('--p', (n > 1 ? (S.x - 1) / (n - 1) * 100 : 0) + '%'); $('.dy-gx .px-v').textContent = K.yn(S.x); $('.dy-gx .mi').disabled = S.x <= 1; $('.dy-gx .pu').disabled = S.x >= n;
      $('.sim-a1').innerHTML = K.bidAns(B, t, S.a, S.q, S.x); strip(v[S.a] === null ? '—' : K.dayVal(v[S.a])); $('.sim-band p .m').textContent = K.dt(B.days[t].d, C.md);
      map(v.map(function (x) { return x === null ? '—' : K.dayVal(x); }), v, K.scB(B).y); $('.c4 .t').textContent = S.by ? C.h_by : C.h_bid; V.bid();
    }

    // ================ 日ごとの数を読む
    function last() { var m = ML[ML.length - 1]; return NOW[m] ? NOW[m].upto : S.raw && S.raw.ym === m ? S.raw.upto : end(m); }
    function get(f) {      // f＝月（2026-12）か、sim/ の下の名前
      if (!cache[f]) {
        cache[f] = fetch(DAY + f + '.json', { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) { if (!d || !d.days || !d.days.length) throw new Error('bad'); return d; });
        cache[f].catch(function () { delete cache[f]; });
      }
      return cache[f];
    }
    function want(ym) { get(ym).catch(quiet); get('sim/' + ym).catch(quiet); get('sim/' + ym + '-jepx').catch(quiet); }      // 押した時に待たせないように、先に読む
    function quiet() { /* 先読みは、だめでもよい */ }
    function key() { return S.ym + S.m + S.ng; }
    // 段②の一覧（と自分の値段の表）を、いま選んでいる月・市場で描く。後から押した方だけを描く
    function load() {
      var me = ++busy, ym = S.ym, m = S.m, ng = S.ng, pl = plain(), k = key();
      if (S.m === '00000' && !S.bid) return Promise.resolve(false);
      if (S.bid) {
        if (S.B && S.B.ym === ym) return Promise.resolve(true);
        root.setAttribute('aria-busy', 'true');
        return get('sim/' + ym + '-bid').then(function (B) { if (me !== busy) return false; S.B = B; root.removeAttribute('aria-busy'); bid(); return true; }, fail(me));
      }
      root.setAttribute('aria-busy', 'true');
      return Promise.all([get(ym), pl ? get('sim/' + ym).catch(function () { return null; }) : get('sim/' + ym)]).then(function (x) {      // 全部の市場の時は、色分けが読めなくても1色で出す
        if (me !== busy) return false;
        var d = x[0], s = x[1]; if (!pl) d = K.conv(d, s, m, ng); else if (s && !d.bk) { d.bk = K.split(d, s, s.sets.indexOf('1111')); d.solo = K.solo(s, s.sets.indexOf('1111')); }
        S.raw = x[0]; S.M = d; S.key = k; root.removeAttribute('aria-busy'); fit(); V.list(); addr();
        get('sim/' + ym + '-jepx').then(function (J) { if (S.ym !== ym || S.J === J) return; J.ym = ym; S.J = J; if (S.M && S.M.ym === ym) V.line(); }).catch(quiet);      // 電気の値段は後から（読めなければ線だけ出ない）
        return true;
      }, fail(me));
    }
    function fail(me) { return function (e) { if (me === busy) { root.removeAttribute('aria-busy'); $('.sim-a1').textContent = T.err; } if (window.console) console.warn('sim-earn: ' + T.err, e); return false; }; }
    // 開いている日・自分の値段の日が、その月に無ければ、その月の最後の日
    function fit() { var n = S.M.days, d = +n[n.length - 1].d.slice(8); if (S.day && !n.some(function (x) { return +x.d.slice(8) === S.day; })) S.day = d; }

    // ================ 替える
    function url() {      // m はいつも書く（受け取った人の、前の選び方と混ざらない）
      var step = S.bid ? 3 : S.step, open = step === 2 && S.day, d = open ? S.day : step === 3 ? S.bd : 0, p = [];
      if (step === 3) p.push('view=bid'); else if (step !== home && !open) p.push(step === 1 ? 'view=map' : 'view=month');
      p.push(d ? 'd=' + S.ym + '-' + ('0' + d).slice(-2) : 'ym=' + S.ym, 'area=' + window.SIM.AREAS[S.a], 'm=' + S.m); if (!S.ng) p.push('ng=0'); if (S.net) p.push('v=net'); if (S.yr) p.push('y=1');
      if (step === 3 && S.B) p.push('k=' + S.B.kinds[S.q][0], 'x=' + S.x); if (step === 3 && S.by) p.push('c=p'); if (open && S.k >= 0) p.push('t=' + S.k);
      return location.origin + location.pathname + '?' + p.join('&');
    }
    // 選んだ物は、この訪問の間 覚える（行き先を行き来しても同じ画面）。住所の字も同じにする（写せばそのまま渡せる）
    // 住所は、読み手が何か押すまで書かない（自分で選んでいない管区が area= に入ると、下の案件の案内が「全国」で始まらない）
    var mine = false;
    function addr() {
      window.SIM.keep({ m: S.m === PRE[0] ? '' : S.m, ng: S.ng ? '' : '0', v: S.net ? 'net' : '', y: S.yr ? '1' : '', day: ['t=' + (S.k >= 0 ? S.k : ''), 'k=' + (S.B ? S.B.kinds[S.q][0] : ''), 'x=' + (S.w || ''), 'c=' + (S.by ? 'p' : '')].join('&') });
      if (!mine) return;
      try { history.replaceState(null, '', url() + location.hash); } catch (e) { /* 住所を書けなくても画面はそのまま */ }
    }
    // 1つの入口: o＝替える物。段が替わる時は、ブラウザの「戻る」で前の段に戻れるように、住所の控えを1つ足す
    function go(o) {
      mine = true;
      var s0 = S.bid ? 3 : S.step, k0 = key(), s1, x, list;
      s1 = 'bid' in o ? (o.bid ? 3 : S.step) : 'step' in o ? o.step : s0;
      if (s1 !== s0) { addr(); try { history.pushState(null, '', url() + location.hash); } catch (e) { /* 控えが無くても切り替えはできる */ } }
      if ('step' in o) S.bid = 0;
      if (o.bid && !S.bid) S.bd = S.day || 0;
      if (o.step === 1) S.day = 0;
      if (o.ym && o.ym !== S.ym && S.day && !('day' in o)) S.day = 0;      // 月を替えたら、開いていた日は閉じる
      if ('q' in o && o.q !== S.q) S.w = 0;
      for (x in o) S[x] = o[x];
      if ('a' in o) window.SIM.set({ area: S.a }); if (o.ym) window.SIM.set({ ym: S.ym });
      list = S.step === 2 && !S.bid; draw(); addr();
      if (s1 !== s0 && !still) { two.classList.remove('sw'); void two.offsetWidth; two.classList.add('sw'); }
      want1(); see();
      if (S.bid) return load().then(function (ok) { if (ok) addr(); return ok; });
      if (!list) return Promise.resolve(true);
      if (S.M && S.key === key() && k0 === key() && s0 === 2) { if ('a' in o) V.list(); else V.open(); addr(); return Promise.resolve(true); }
      return load();
    }
    var idle = 0; function want1() { clearTimeout(idle); if (S.step === 1 && !S.bid) idle = setTimeout(function () { want(S.ym); }, 150); }
    function has(d) { return !!ML[ML.indexOf(S.ym) + d]; }
    function month(d) { return has(d) ? go({ ym: ML[ML.indexOf(S.ym) + d] }) : Promise.resolve(false); }
    // 前の日・次の日（月をまたぐ）。段②では開いている日、自分の値段ではその日
    function step(d) {
      var n = S.bid ? S.B.days : S.M.days, i = S.bid ? V.bt() : V.day(), f = S.bid ? 'bd' : 'day', o = {}; i += d;
      if (n[i]) { o[f] = +n[i].d.slice(8); return go(o); }
      if (!has(d)) return Promise.resolve(false);
      o.ym = ML[ML.indexOf(S.ym) + d]; o[f] = d > 0 ? 1 : 31; return go(o);
    }
    // 段の頭へ: 見えている所より上に頭がある時だけ動かす
    function head(el) { var t = el.getBoundingClientRect().top - barH() - 8; window.scrollBy(0, t); }
    function barH() { var v = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--sim-top')) || 44; return v; }
    function toMap() { go({ step: 1 }); head($('.sim-hd')); }
    function toDays(ym) { var s = S.step === 2 && !S.bid; go(ym ? { step: 2, ym: ym } : { step: 2 }); if (window.innerWidth < 1024) head($('.c3')); else if (!s) up(); }
    function up() { if ($('.sim-hd').getBoundingClientRect().top < barH()) head($('.sim-hd')); }
    // 頭（切り替えと答え）が画面の上へ出たら、細い帯を出す（段②と自分の値段だけ）
    function see() { var on = (S.bid || S.step === 2) && $('.sim-hd').getBoundingClientRect().bottom < barH() + 4 && root.getBoundingClientRect().bottom > barH() + 120; band.classList.toggle('on', !!on); band.inert = !on; }

    // ================ 押す所
    var rail = document.querySelector('nav.sim-rail li:first-child a'), rng = $('.dy-gx input'), all = $('.dy-sum');
    function plainClick(e) { return !(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button); }
    function bind() {
      function on(s, ev, f) { $$(s).forEach(function (x, i) { x.addEventListener(ev, function (e) { f.call(x, e, i); }); }); }
      on('.sim-prev.m', 'click', function () { month(-1); }); on('.sim-next.m', 'click', function () { month(1); });
      on('.sim-ym', 'change', function () { if (ML.indexOf(this.value) >= 0) go({ ym: this.value }); });
      on('.sim-ch', 'click', function (e) { var b = e.target.closest('button'); if (b) go({ m: PRE[+b.getAttribute('data-v')], ng: true }); });
      on('.sim-tg.mk', 'click', function (e, k) { var m = S.m.split(''); m[k] = m[k] === '1' ? '0' : '1'; go({ m: m.join('') }); });
      on('.sim-tg.ng', 'click', function () { go({ ng: !S.ng }); });
      on('.sim-tg.net', 'click', function () { go({ net: S.net ? 0 : 1 }); });
      on('.sim-mt button', 'click', function (e, k) { go({ yr: k }); });
      on('.sim-tg.own', 'click', function () { go({ bid: S.bid ? 0 : 1 }); up(); });
      on('.sim-tg.by', 'click', function () { go({ by: S.by ? 0 : 1 }); });
      on('.dy-gk button', 'click', function (e, k) { go({ q: k }); });
      on('.dy-d select', 'change', function () { go({ bd: +S.B.days[+this.value].d.slice(8) }); });
      on('.dy-d .sim-prev', 'click', function () { step(-1); }); on('.dy-d .sim-next', 'click', function () { step(1); });
      rng.addEventListener('input', function () { S.w = +rng.value; bid(); }); rng.addEventListener('change', addr);
      on('.dy-gx .mi', 'click', function () { go({ w: S.x - 1 }); }); on('.dy-gx .pu', 'click', function () { go({ w: S.x + 1 }); });
      // 段の切り替え・地図のトップへ（左の列のいちばん上も）: 頁を移らずに替える
      on('a[data-step]', 'click', function (e) { if (!plainClick(e)) return; e.preventDefault(); if (this.getAttribute('data-step') === '1') toMap(); else toDays(); });
      if (rail) rail.addEventListener('click', function (e) { if (!plainClick(e)) return; e.preventDefault(); toMap(); });
      on('.sim-ar button', 'click', function (e, k) { $('.sim-a[data-i="' + k + '"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); });      // 地図のその管区を押したのと同じ（案件の案内も地図の押しを聞く）
      var mp = $('.sim-map');
      mp.addEventListener('click', function (e) { var g = e.target.closest('[data-i]'); if (g) go({ a: +g.getAttribute('data-i') }); });
      mp.addEventListener('keydown', function (e) { if (e.key !== 'Enter' && e.key !== ' ') return; var g = e.target.closest('.sim-a'); if (g) { e.preventDefault(); g.dispatchEvent(new MouseEvent('click', { bubbles: true })); } });
      // 月の棒: 段①の1回目は、その月の額に替わるだけ。選んである月をもう1度押すと段②へ（中島さん 2027-01-01）・段②では右の一覧がその月に替わる
      on('.sim-cols', 'click', function (e) { var b = e.target.closest('button[data-ym]'), ym = b && b.getAttribute('data-ym'); if (!b) return; if (S.step === 1 && !S.bid && (tap !== ym || S.ym !== ym)) { tap = ym; go({ ym: ym }); } else toDays(ym); b = root.querySelector('button[data-ym="' + ym + '"]'); if (b) b.focus({ preventScroll: true }); });
      on('.sim-cols', 'pointerover', function (e) { var b = e.target.closest('button[data-ym]'); if (b) want(b.getAttribute('data-ym')); });
      window.addEventListener('scroll', see, { passive: true }); window.addEventListener('resize', see);
      window.addEventListener('popstate', function () { if (url() === location.origin + location.pathname + location.search) return; read(); draw(); want1(); see(); if (S.bid || S.step === 2) load().then(function () { see(); }); });
    }

    // ================ はじめ: 住所（無ければ、この訪問の控え）から、見る画面を決める
    function q(n, memo) { var m = (String(location.search) + (memo || '')).match(new RegExp('[?&]' + n + '=([^&#]*)')); try { return m ? decodeURIComponent(m[1]) : ''; } catch (e) { return ''; } }
    function read() {
      var s = window.SIM.get(), o = window.SIM.kept(), memo = '&' + o.day, d = q('d'), v = VIEW[q('view')] || 0, ym, a = window.SIM.AREAS.indexOf(q('area') || q('a')), t;
      d = /^\d{4}-\d{2}-\d{2}$/.test(d) ? d : ''; S.step = v === 1 || v === 2 ? v : d && !v ? 2 : home; S.bid = v === 3 ? 1 : 0;
      ym = q('ym') || d.slice(0, 7) || (q('view') === '30' ? ML[ML.length - 1] : s.ym);      // view=30＝いちばん新しい日（この訪問で前に見た月があっても）
      if (ML.indexOf(ym) < 0) { ym = S.step === 1 && !S.bid ? done : ML[ML.length - 1]; if (d) d = ym + '-31'; }      // はじめの月: 段①は終わった月のいちばん新しい月（月の初めに1日ぶんの額を出さない）・段②は昨日までの今月
      S.ym = ym; S.day = S.step === 2 && !S.bid && q('view') !== 'month' && (d || q('view') === '30') ? +(d.slice(8) || 31) : 0; S.bd = S.bid && d ? +d.slice(8) : 0;
      if (/^[01]{5}$/.test(q('m')) || q('ng') || q('v')) o = { m: q('m'), ng: q('ng'), v: q('v') };      // 住所に印が在れば住所だけ・無ければ、この訪問で前に選んだ物
      S.yr = (q('y') || (location.search.length > 1 ? '' : o.y)) === '1' ? 1 : 0;
      S.m = /^[01]{5}$/.test(o.m) ? o.m : PRE[0]; S.ng = o.ng !== '0'; S.net = o.v === 'net' ? 1 : 0;
      t = q('t', memo); S.k = /^\d{1,2}$/.test(t) && +t < 48 ? +t : -1; S.q = Math.max(0, '15234'.indexOf(q('k', memo) || '1')); S.by = q('c', memo) === 'p' ? 1 : 0; t = q('x', memo); S.w = /^\d{1,2}$/.test(t) ? +t : 0;
      S.a = a >= 0 ? a : s.area >= 0 ? s.area : S.a >= 0 ? S.a : order(vals())[0];      // 管区をまだ選んでいない時は、いまの選び方でいちばん多い管区
    }
    function json(u, soft) { return fetch(u, soft ? { cache: 'no-cache' } : {}).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
    Promise.all([json(root.getAttribute('data-src')), json(DAY + 'now.json', true).catch(function () { return {}; })]).then(function (x) {
      var D = x[0], N = x[1].months || {}, m;
      ML = D.months.slice(); D.months.forEach(function (y) { ROW[y] = D.data[y]; });
      for (m in N) if (ML.indexOf(m) < 0 && N[m].rows && N[m].rows.length === 9 && N[m].days) { ML.push(m); ROW[m] = N[m].rows; NOW[m] = N[m]; }
      ML.sort(); done = ML.filter(function (y) { return !part(y); }).pop(); top = axis(); YR = year();
      $('.sim-ym').innerHTML = ML.map(function (y) { return '<option value="' + y + '">' + ymL(y).replace(/^([A-Z][a-z]{2})[a-z]*/, '$1') + '</option>'; }).join('');
      V = window.SIMDAY.view(root, C, K, S, { go: go, step: step, get: get, months: function () { return ML; }, last: last, has: has, addr: function () { mine = true; addr(); }, top: function () { return barH() + band.offsetHeight; } });
      read(); bind(); draw(); addr(); want1();
      if (PRE.indexOf(S.m) < 0 || (!S.ng && works(S.m)) || (S.bid && S.by)) $('.pk-more').open = true;      // 3つの選び方と違う組で開いた時は、細かく選ぶ所を開いて見せる
      return S.bid || S.step === 2 ? load().then(function () { if (S.day) { V.see(); } see(); }) : null;
    }).then(function () {
      root.setAttribute('data-ready', '1');
      root.__sim = { state: function () { return { step: S.bid ? 3 : S.step, ym: S.ym, a: S.a, m: S.m, ng: S.ng, view: S.net, yr: S.yr, day: S.day, slot: S.k, kind: S.B ? S.B.kinds[S.q][0] : '', x: S.x, by: S.by, bd: S.bd, last: last() }; }, url: url, go: go, kit: K, S: S, months: ML };
    }).catch(function (e) { root.classList.add('sim-off'); root.setAttribute('data-ready', '0'); if (window.console) console.warn('sim-earn: ' + T.err, e); });
  }
  document.querySelectorAll('[data-sim-tool]').forEach(start);
})();
