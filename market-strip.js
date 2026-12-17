/* ======================================================
   読み物の頁の終わりの、写真つきの案件の帯（日本語の頁だけ）— 2026-11-25
   コードだけ。案件のデータは持たない（O16-19）。HTML には何も焼かない＝帯は画面が描くだけ（O07-60）。

   なぜ: GA4（日本からの来訪・2026-11-22〜25）で、写真つきの案件のカード（/site-cards.js）のあるトップは押される率が高く、
   文字のリンクだけの市場ノート・コラム・ナレッジの入口はほとんど押されなかった（中島「クリック数とかで戦略を変えていって」）。

   出す頁（header.js の 7g の stripWanted だけが決め、当たる頁でだけ load の後にこの部品を読む）:
     ・市場ノート /research・/research/<YYYY-MM>・/research/data … 常に（毎朝の頁 /research/flash は /earn-road.js の帯だけ）
     ・ナレッジの入口 /knowledge … 常に
     ・コラム（日・英・中）… 出さない（2026-12-02 まで日本語のコラムの半分に出して比べた＝式 sum(ord(ch) for ch in slug) % 2 == 0。
       帯のある側 594→10（1.7%）・無い側 664→14（2.1%）で差が無かったので外し、話に合う売り案件の頁への1行の入口を HTML に焼いた
       ＝scripts/add_column_market_entry.py。下の「コラムは本文の終わり」の差す所の決め方（spot）は、使わなくなったが残してある）
     ・中国語・トップ・入力のフォームの頁には出さない（英語の頁と /market-data は下の段）
   出す所: コラムは本文の終わり（関連の記事・よくある質問・近い話題・全体像・監修の欄のうち、h1 より後で一番先に来る物の前）。
           市場ノートは本文の終わり（引用のしかたの段か、下の案内の段の前・無ければ下の帯の前）。ナレッジは書き手の欄の段の前。
   中身: 見出し「いま売りに出ている蓄電所」・カード4枚（写真のある物を先に・口の並びの頭から）・「一覧を見る →」。
         カードの形・欄・言葉はトップ（/site-cards.js の日本語・theme.css の .sc）と同じ。価格は出さない（公開のカードの口は価格を返さない）。
   元: 蓄電所マーケットのログイン前のカードの口 /api/open/cards（site-cards.js と同じ口）。3秒で打ち切り。
       読めない・0枚・形が違う → 何も出さない（枠も見出しも出さない）。
   遅れて読む: 帯の場所が画面の 600px 手前まで来たら（下へ飛んで通り過ぎたときも）口を読み、読めたときだけ差し込む（頁の初めの描画を遅らせない・画面の外で差し込むので本文は跳ねない）。
   印: 帯の入れ物とリンクに data-placement="strip"。header.js が押す直前に ?src=<頁の印>（col-<slug>・report-YYYY-MM・knowledge・site-…）を足し、GA4 の market_click は placement=strip。

   2026-11-25（2）広げた（GA4・日本・直近7日: 表示が多いのにマーケットへ送れていない、帯の無い頁。コラムの半分の比べは変えない）:
     ・会社案内 /company … 「3つの入口」の段のすぐ後（代表メッセージの段の前）に案件の帯
     ・買い手向けの頁 /transfer・/investors・/for/major・/for/sme、読み物の残り /qa・/faq・/glossary … 終わり（下の案内の段の前・無ければ最後の段の前・無ければ下の帯の前）に案件の帯
     ・柱の頁 /guide-<slug> … 本文の終わり（「次にすること」の前・2026-12-17 まではこのテーマのコラムの段の前）に案件の帯
     ・売りたい方の頁 /sourcing … 「売り方は2つ」の段のすぐ後に、買主のリクエストの帯（header.js が window.SCIX_STRIP.kind='needs' を渡す）
       中身: 見出し「いま買主が探している蓄電所」・札3枚（口の並びの頭から）・「買主のリクエストをすべて見る →」。
             札は 買主の属性（資本・上場の区分・業種）と、決まった選択肢の行（エリア・電圧・買い方・運転開始・電力の手続き）だけ。価格・社名・自由に書いた文は出さない（口も返さない）。
             「この買主に提案する →」はマーケットの /needs?need=<番号>（ログイン中の売主はそのまま提案の窓・ログイン前は一覧）。
       元: 蓄電所マーケットのログイン前の買主のリクエストの口 /api/open/needs（マーケットの /needs の頁がログイン前に読む口と同じ）。
     ・出さない頁: /grid-storage・/fund・入力のフォームの頁・/partners・報道の頁・方針の頁・広告の着地の頁・中国語・トップ
   2026-11-25（2b）: 売り案件の市場データ /market-data にも案件の帯（置き場は下の 2026-12-17）。

   2026-11-25（3）英語の頁と、送信後の頁（header.js が window.SCIX_STRIP.lang='en'・kind を渡す）:
     ・英語の頁: /en/knowledge・/en/research とその下・/en/company・/en/qa・/en/faq・/en/glossary・/en/guide-<slug>・（英語のコラムは 2026-12-02 から出さない）
       /en/market-data・/en/market-entry-guide・/en/primer・/en/thanks に、英語の案件の帯。差す所は日本語の頁と同じ決め方（/en を外した道で見る）。
       元: カードの口 ?lang=en（英語の名前 name と場所 placeEn が返る）。英語で返らない欄は出さない（場所が無ければ空・名前に日本語の字が残る物は使わない・
       渡し方と電力の手続きの段は、決まった言葉の表に当たる物だけ英語で出す）。言葉はトップの英語のカード（/site-cards.js の T.en）と同じ、
       見出しはマーケットの英語の入口の見出し「Battery storage projects on sale now」、下のリンクは英語のトップと同じ「See all projects →」（マーケットの /en へ）。
       カードの行き先は英語のトップのカードと同じ /deal?id=…&lang=en。出所の印は英語の頁の印（末尾 -en）。
     ・送信後の頁 /thanks: 案件の帯（売却の相談の送信後は買主のリクエストの帯）。下の帯の前に差す。新しい計測は足さない。
     ・中国語の頁には出さない（カードの口に中国語が無い・英語の帯を中国語の頁に出さない）。買主のリクエストの口は英語を返さないので、英語の頁に買主のリクエストの帯は出さない。

   2026-12-17 宣伝は読み終えた後ろにだけ（中島「ナレッジの価値をなくしてまで広告しない」「こうゆう中途半端な材料が揃ってない（つまり価格がない、連係時期不明とか）は
   広告として逆にベスマの価値を下げる」）:
     ・早い位置の2つ目の帯（placement=strip-mid・市場ノートの毎朝の頁と月号の途中）をやめた。帯は頁に1つ、中身の終わりだけ。
     ・/market-data の帯も、冒頭の段のすぐ後から中身の終わり（下の案内の段の前）へ移した。
     ・カードは、口の ?ready=1（価格・運転開始か連系の年月・出力と容量・電力の手続きの段・写真が全部ある案件）だけを読み、ready の印の無い物は使わない。
     ・毎朝の頁 /research/flash には、この部品の帯を出さない（頁の終わりに管区ごとの帯 /earn-road.js がある。header.js の 7g）。
   ====================================================== */
(function () {
  'use strict';
  if (window.__scixStrip) return;
  window.__scixStrip = true;
  if (typeof window.fetch !== 'function') return;

  var MARKET = 'https://dealroom.scix.co.jp';
  var SHOW = 4, ASK = 12, TIMEOUT_MS = 3000;
  var LANG = (window.SCIX_STRIP && window.SCIX_STRIP.lang) === 'en' ? 'en' : 'ja';              // 帯の言葉も header.js の 7g が決める（英語の頁だけ 'en'）
  var KIND = LANG === 'ja' && (window.SCIX_STRIP && window.SCIX_STRIP.kind) === 'needs' ? 'needs' : 'deals';   // 帯の種類は header.js の 7g が決める（買主のリクエストの帯は日本語だけ）
  var path = window.location.pathname.replace(/\.html$/, '').replace(/\/+$/, '').replace(/\/index$/, '') || '/';
  if (LANG === 'en') path = path.replace(/^\/en(?=\/|$)/, '') || '/';   // 差す所は、/en を外した道で日本語の頁と同じに決める

  // トップのカード（site-cards.js の T.ja・T.en）と同じ言葉
  var T = {
    ja: {
      pick: 'おすすめ', neu: '新着', photo: '完成時の写真', aerial: '航空写真',
      out: '出力', cap: '容量', run: '運転中', op: '運転', cod: '運転開始', completed: '完工', now: 'いま', procNone: '電力の手続き —',
      seen: function (n) { return '見た人 累計 ' + n + '人'; }, seenT: 'これまでにこの案件のページを開いた方の人数です',
      volt: { '低圧': '低圧', '高圧': '高圧', '特別高圧': '特別高圧' },
      sale: { '完成渡し': '完成渡し', '権利渡し': '権利渡し', '権利譲渡': '権利渡し' },
      steps: { study: '接続検討 回答あり', apply: '発電調整 申込済', deposit: '保証金 支払済', ms: 'MS番号あり', approval: '本回答あり', cost: '負担金 支払済', complete: '完工済み', market: '需給調整参加済み' },
      ym: function (y, m) { return y + '年' + m + '月'; },
      head: 'いま売りに出ている蓄電所', more: '一覧を見る →'
    },
    en: {
      pick: 'Our pick', neu: 'New', photo: 'Photo of the completed site', aerial: 'Aerial photo',
      out: 'Output', cap: 'Capacity', run: 'Operating', op: 'Operation', cod: 'COD', completed: 'Completed', now: 'Now', procNone: 'Grid procedure —',
      seen: function (n) { return n + ' viewers so far'; }, seenT: 'People who have opened this project page so far',
      volt: { '低圧': 'Low voltage', '高圧': 'High voltage', '特別高圧': 'Extra-high voltage' },
      sale: { '完成渡し': 'Sold on completion', '権利渡し': 'Rights transfer', '権利譲渡': 'Rights transfer' },
      steps: { study: 'Connection study answered', apply: 'Generation-adjustment application filed', deposit: 'Deposit paid', ms: 'Application number issued', approval: 'Formal reply received', cost: 'Construction cost paid', complete: 'Completed', market: 'In the balancing market' },
      ym: function (y, m) { return ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][m - 1] + ' ' + y; },
      head: 'Battery storage projects on sale now', more: 'See all projects →'
    }
  };
  var L = T[LANG];
  var JA_RX = /[\u3040-\u30ff\u3400-\u9fff]/;   // 日本語の字（英語の帯に、訳されていない字を出さないために見る）
  var ART = { hv: '/img/market/deals.svg', ehv: '/img/market/how.svg', lv: '/img/market/wants.svg' };
  var ID_RX = /^[A-Za-z]{1,6}-\d{1,6}$/;

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function voltKey(v) {
    v = String(v || '');
    return v.indexOf('特') >= 0 ? 'ehv' : v.indexOf('低') >= 0 ? 'lv' : v.indexOf('高') >= 0 ? 'hv' : '';
  }
  function voltJa(v) { var k = voltKey(v); return k === 'ehv' ? '特別高圧' : k === 'lv' ? '低圧' : k === 'hv' ? '高圧' : ''; }
  function isNew(since) {
    var s = String(since || '').slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
    var today = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
    var d = (Date.parse(today + 'T00:00:00Z') - Date.parse(s + 'T00:00:00Z')) / 86400e3;
    return d >= 0 && d <= 7;
  }
  function slash(v) {
    var m = String(v || '').match(/^(\d{4})-(\d{1,2})(?:-(\d{1,2}))?$/);
    return m ? m[1] + '/' + (+m[2]) + (m[3] ? '/' + (+m[3]) : '') : String(v || '');
  }
  function ymText(v) {
    var m = String(v || '').match(/^(20\d{2})-(\d{2})/);
    return m ? L.ym(m[1], +m[2]) : '';
  }
  function place(c) {
    if (LANG === 'en') { var pe = typeof c.placeEn === 'string' ? c.placeEn : ''; return JA_RX.test(pe) ? '' : pe; }   // 英語で返らなければ出さない
    return [c.pref, c.muni].filter(Boolean).join(' ');
  }
  function stepKey(c) { var g = c.gs; return g && g.level >= 0 && g.steps && g.steps[g.level] ? String(g.steps[g.level].key || '') : ''; }
  function hasPhoto(c) { return !c.locked && (c.img === 'cover' || c.img === 'sat'); }

  function gsHtml(c) {
    var g = c.gs, k = stepKey(c);
    if (!g || !g.steps || !g.steps.length || !(g.level >= 0)) return '<div class="sc-gs none"><div class="bar"><i style="width:0"></i></div><span class="now">' + esc(L.procNone) + '</span></div>';
    var pct = Math.round((g.level + 1) / g.steps.length * 100);
    var label = L.steps[k] || (LANG === 'ja' ? g.now : '') || '';
    if (!label) return '<div class="sc-gs"><div class="bar"><i style="width:' + pct + '%"></i></div></div>';   // 英語の言葉が無い段は、棒だけ
    return '<div class="sc-gs"><div class="bar"><i style="width:' + pct + '%"></i></div><span class="now">' + esc(L.now) + ': <b>' + esc(label) + '</b></span></div>';
  }
  /* 運転・運転開始の箱（3つめ）は、蓄電所マーケットのカードと同じ元＝口の codEst（{ kind, label, labelEn, sub, subEn }）から出す（2026-12-14・トップの /site-cards.js と同じ分け方）。
     手続きの段（gs）だけで「運転中」と決めると、完工して連系を待っている案件（kind 'received'）まで運転中と出る。
       market・running … 運転中（字と添えの字は前のまま）／received … 完工・受電済み（添え: 連系は◯年◯月の予定／連系の時期は確認中）／
       building … 施工中・設備完成（添え: ◯年◯月 運転開始予定）／date・est … ◯年◯月（添え: 以降の予定・年内の予定・見込み。日付の字はマーケットのカードと同じ年と月）／
       lead・apply（入金から約◯か月）と、この部品の知らない種類 … codEst からは出さない
     見出しの分け方はマーケットのカードと同じ（運転中・完工＝運転／日付・施工中＝運転開始）。字の形が思った物でなければ、codEst からは出さない（英語の帯には、英語で返らない字を出さない）。
     codEst から箱を作れなかった時は、口が運転開始の日付（op.cod）を返していれば前からの日付の箱（2027/9/30 の形）。段だけで「運転中」とは出さない。
     codEst の無いカード（前の形の答え）は、specHtml の前からの道（段と op）のまま */
  var EST_HEAD = { received: 'op', building: 'cod', date: 'cod', est: 'cod' };
  function estWord(v, max) { v = typeof v === 'string' ? v.trim() : ''; return v.length <= max && !(LANG === 'en' && JA_RX.test(v)) ? v : ''; }
  function estHtml(e, kind) {
    var head = Object.prototype.hasOwnProperty.call(EST_HEAD, kind) ? EST_HEAD[kind] : '';
    if (!head) return '';
    var en = LANG === 'en', lab = estWord(en ? e.labelEn : e.label, 40), sub = estWord(en ? e.subEn : e.sub, 48);
    if ((kind === 'date' || kind === 'est') && !(en ? /20\d{2}/ : /^20\d{2}年/).test(lab)) return '';
    if (!lab) return '';
    return '<div><small>' + esc(L[head]) + '</small><b>' + esc(lab) + '</b>' + (sub ? '<span class="sc-cm">' + esc(sub) + '</span>' : '') + '</div>';
  }
  function specHtml(c) {
    var k = stepKey(c), op = c.op || {};
    var e = c.codEst && typeof c.codEst === 'object' ? c.codEst : null, kind = e && typeof e.kind === 'string' ? e.kind : '';
    var running = e ? (kind === 'market' || kind === 'running') : (k === 'market' || k === 'complete' || op.running);
    var third = '';
    if (running) third = '<div><small>' + esc(L.op) + '</small><b>' + esc(L.run) + '</b>' + (op.ym && ymText(op.ym) ? '<span class="sc-cm">' + esc(LANG === 'en' ? L.completed + ' ' + ymText(op.ym) : ymText(op.ym) + ' ' + L.completed) + '</span>' : '') + '</div>';
    else {
      if (e) third = estHtml(e, kind);
      // codEst の無いカードと、codEst から箱を作れなかった時（入金から約◯か月・知らない種類・字の形が違う）: 口が運転開始の日付（op.cod）を返していれば、前からの日付の箱（出ていた日付を黙って消さない）
      if (!third && op.cod) third = '<div><small>' + esc(L.cod) + '</small><b>' + esc(slash(op.cod)) + '</b></div>';
    }
    var cells = [];
    if (c.mw) cells.push('<div><small>' + esc(L.out) + '</small><b>' + esc(c.mw) + '<i class="u"> MW</i></b></div>');
    if (c.capacityMwh) cells.push('<div><small>' + esc(L.cap) + '</small><b>' + esc(c.capacityMwh) + '<i class="u"> MWh</i></b></div>');
    if (third) cells.push(third);
    return cells.length ? '<div class="sc-spec" style="--n:' + cells.length + '">' + cells.join('') + '</div>' : '';
  }
  /* 完成写真の版の印（マーケットの口 /api/open/cards の pv・表紙を替えると印が替わり、ブラウザの控えに残った前の写真を出さない・2026-12-12）。
     航空写真には印が無い。形の合う印だけ足す */
  function photoVer(c) { return c.img === 'cover' && typeof c.pv === 'string' && /^[0-9a-z]{1,8}$/.test(c.pv) ? '&v=' + c.pv : ''; }
  function imgHtml(c) {
    var vk = voltKey(c.voltage) || 'hv', real = hasPhoto(c);
    var src = real ? MARKET + '/api/open/photo?id=' + encodeURIComponent(c.id) + photoVer(c) : ART[vk];
    var alt = real ? (c.img === 'cover' ? L.photo : L.aerial) : '';
    return '<img class="' + (real ? 'ph' : 'art') + '" src="' + esc(src) + '" width="640" height="360" alt="' + esc(alt) + '" loading="lazy" decoding="async"' + (real ? ' data-k="' + esc(c.img) + '"' : '') + ' data-art="' + esc(ART[vk]) + '">';
  }
  function cardHtml(c, where) {
    var vk = voltKey(c.voltage), vname = voltJa(c.voltage);
    var vtag = vk ? '<span class="vtag ' + vk + '">' + esc(L.volt[vname] || vname) + '</span>' : '';
    var saleT = L.sale[c.saleType] || (LANG === 'ja' ? c.saleType : '');
    var sale = saleT ? '<span class="atag">' + esc(saleT) + '</span>' : '';
    var tl = (c.recommend ? '<span class="sc-rec">' + esc(L.pick) + '</span>' : '') + (isNew(c.firstSeen) ? '<span class="sc-new">' + esc(L.neu) + '</span>' : '');
    var name = c.name || '';
    var href = MARKET + '/deal?id=' + encodeURIComponent(c.id) + (LANG === 'en' ? '&lang=en' : '');   // 行き先はトップのカード（site-cards.js）と同じ
    var seen = Number(c.viewersTotal) >= 3 ? '<div class="sc-ft"><span class="seen" title="' + esc(L.seenT) + '">' + esc(L.seen(c.viewersTotal)) + '</span></div>' : '';
    return '<article class="sc" data-id="' + esc(c.id) + '"><div class="sc-img" data-v="' + esc(vk) + '">' + imgHtml(c) + (tl ? '<div class="sc-tl">' + tl + '</div>' : '') + '</div>' +
      '<div class="sc-body"><div class="sc-name" role="heading" aria-level="3" title="' + esc(name) + '"><a class="sc-lk" target="_top" href="' + esc(href) + '" data-placement="' + where + '">' + esc(name) + '</a></div>' +
      '<div class="sc-loc">' + esc(place(c) || '—') + '</div><div class="sc-tags">' + vtag + sale + '</div>' +
      specHtml(c) + gsHtml(c) + seen + '</div></article>';
  }

  // 口の並びの頭から。限定・名前の無い物は使わず、写真のある物を先に（同じ組の中は口の並びのまま）
  function pick(j) {
    if (!j || !Array.isArray(j.cards)) return null;
    var out = [];
    for (var i = 0; i < j.cards.length; i++) {
      var c = j.cards[i];
      if (!c || typeof c !== 'object' || c.ready !== 1 || c.sold || c.locked || !ID_RX.test(String(c.id || '')) || !c.name) continue;
      if (LANG === 'en' && JA_RX.test(String(c.name))) continue;   // 英語の名前が返らない物は、英語の帯に使わない
      if (hasPhoto(c)) out.push(c);
    }
    return out.length ? out.slice(0, SHOW) : null;
  }
  // ---- 買主のリクエストの帯（kind=needs） ----
  // 言葉はマーケットの /needs の頁と同じ（「この買主に提案する」「相談できる」「会社の概要は確認中」）
  var N = { head: 'いま買主が探している蓄電所', more: '買主のリクエストをすべて見る →', go: 'この買主に提案する →', buyer: '買主', soft: '相談できる', unknown: '会社の概要は確認中' };
  var NEED_KEYS = ['grid_area', 'voltage', 'sale_type', 'cod', 'grid_stage'];   // 出す行＝決まった選択肢の行だけ（ほかの行は口にあっても出さない）
  var NEED_SHOW = 3;
  function whoText(p) {
    p = p && typeof p === 'object' ? p : {};
    var t = [p.capital, p.listed, p.industry].filter(function (v) { return typeof v === 'string' && v; });
    return t.length ? t.join('・').slice(0, 60) : N.unknown;
  }
  // 口の並びの頭から。番号の形が違う物・出せる行が2つ無い物は使わない
  function pickNeeds(j) {
    if (!j || !Array.isArray(j.needs)) return null;
    var out = [];
    for (var i = 0; i < j.needs.length && out.length < NEED_SHOW; i++) {
      var n = j.needs[i];
      if (!n || typeof n !== 'object' || !ID_RX.test(String(n.id || '')) || !Array.isArray(n.rows)) continue;
      var rows = [];
      for (var k = 0; k < NEED_KEYS.length; k++) {
        for (var r = 0; r < n.rows.length; r++) {
          var x = n.rows[r];
          if (x && x.k === NEED_KEYS[k] && typeof x.label === 'string' && x.label && typeof x.value === 'string' && x.value) { rows.push(x); break; }
        }
      }
      if (rows.length < 2) continue;
      out.push({ id: String(n.id), who: whoText(n.profile), rows: rows });
    }
    return out.length ? out : null;
  }
  function needHtml(n) {
    var rows = '';
    for (var i = 0; i < n.rows.length; i++) {
      var r = n.rows[i];
      rows += '<div><dt>' + esc(r.label.slice(0, 20)) + '</dt><dd>' + esc(r.value.slice(0, 80)) + (r.must === 'must' ? '' : ' <span class="mkn-soft">' + esc(N.soft) + '</span>') + '</dd></div>';
    }
    return '<article class="mkn-c" data-id="' + esc(n.id) + '"><div class="mkn-who"><span class="mkn-tag">' + esc(N.buyer) + '</span><b>' + esc(n.who) + '</b></div>' +
      '<dl class="mkn-rows">' + rows + '</dl>' +
      '<a class="mkn-go" target="_top" href="' + esc(MARKET + '/needs?need=' + encodeURIComponent(n.id)) + '" data-placement="strip">' + esc(N.go) + '</a></article>';
  }

  var STYLE = '.mks{container:mks/inline-size;margin:40px 0 32px;padding:0;border:0;background:none}' +
    '.md.mks-wrap .mks,.wrapper.mks-wrap .mks{margin:0}' +
    '.mks-h{margin:0 0 12px;font-size:1.15rem;font-weight:900;line-height:1.4;color:var(--m-ink,#1F2A48);letter-spacing:.01em}' +
    '.mks .mks-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}' +
    '@container mks (min-width:1000px){.mks .mks-grid{grid-template-columns:repeat(4,minmax(0,1fr))}.mks .sc-spec{grid-template-columns:repeat(2,minmax(0,1fr))}.mks .sc-spec>div:last-child:nth-child(odd){grid-column:1/-1}}' +
    '.mks a{border:0!important;box-shadow:none!important;background:none!important}' +
    '.mks .sc-img img{margin:0!important;border:0!important;border-radius:0!important;box-shadow:none!important;max-width:none!important}' +
    '.mks .sc-spec small{display:block;font-size:10.5px;font-weight:700;color:#7A8496!important}' +
    '.mks .sc-name{margin:0!important;padding:0!important;border:0!important}' +
    '.mks .sc-name::before,.mks .sc-name::after{content:none!important}' +
    '.mks .mks-more{margin:14px 0 0!important;padding:0!important;text-align:right;font-size:.95rem;line-height:1.7}' +
    '.mks .mks-area{margin:8px 0 0!important;padding:0!important;font-size:.92rem;line-height:2;overflow-wrap:anywhere}.mks .mks-area a{color:var(--m-ink,#1F2A48)!important;font-weight:700;white-space:nowrap}' +
    '.mks .mks-more a{color:var(--m-ink,#1F2A48)!important;font-weight:800;text-decoration:underline!important;text-decoration-color:#F59E0B!important;text-decoration-thickness:2px!important;text-underline-offset:3px}' +
    // 段として差す頁（会社案内・買い手向け・売りたい方の頁など）: 前後の段と同じ幅・同じ間
    ':where(.mks-in){max-width:1100px;margin-left:auto;margin-right:auto;padding-left:24px;padding-right:24px;box-sizing:border-box}' +
    'section.mks-sec{padding:28px 0 0!important;margin:0!important;background:none!important;border:0!important}' +
    '.mks-sec .mks{margin:0}' +
    'section.mks-sec.mks-end{padding-bottom:48px!important}' +   // すぐ後が下の帯のとき（下の案内の段が無い頁）
    'section.mks-sec.mks-gap{padding-bottom:32px!important}' +   // すぐ後が段でない箱のとき（英語のナレッジの入口）
    // 買主のリクエストの札
    '.mkn-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:0}' +
    '.mkn-c{position:relative;display:flex;flex-direction:column;gap:12px;min-width:0;background:#fff;border-radius:18px;border-top:5px solid #F97316;box-shadow:0 4px 16px rgba(31,42,72,.10);padding:16px 18px 18px;transition:box-shadow .15s,transform .15s}' +
    '.mkn-c:hover{box-shadow:0 10px 24px rgba(31,42,72,.16);transform:translateY(-2px)}' +
    '.mkn-who{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:15px;line-height:1.45;color:var(--m-ink,#0B1530)}' +
    '.mkn-who b{font-weight:800;color:var(--m-ink,#0B1530)}' +
    '.mkn-tag{flex:none;font-size:11.5px;font-weight:900;line-height:1.6;color:#B45309;background:#FFF1E3;border-radius:999px;padding:1px 10px}' +
    '.mks .mkn-rows{margin:0!important;padding:0!important;display:block;flex:1;border:0!important;background:none!important}' +
    '.mks .mkn-rows>div{display:grid;grid-template-columns:6.3em minmax(0,1fr);gap:10px;margin:0;padding:7px 0;border:0;border-top:1px solid #EEF1F6;font-size:13.5px;line-height:1.55;background:none}' +
    '.mks .mkn-rows dt{margin:0!important;padding:0!important;font-weight:700;color:#6B7486!important;background:none!important;border:0!important;float:none;width:auto}' +
    '.mks .mkn-rows dd{margin:0!important;padding:0!important;font-weight:700;color:var(--m-ink,#0B1530)!important;background:none!important;border:0!important}' +
    '.mkn-soft{display:inline-block;font-size:11px;font-weight:800;line-height:1.6;color:#8A5A00;background:#FFF4D6;border-radius:999px;padding:0 8px;white-space:nowrap}' +
    '.mks a.mkn-go{display:block;text-align:center;background:var(--m-go,#F97316)!important;color:#fff!important;font-weight:900;font-size:14.5px;line-height:1.4;padding:11px 14px;border-radius:999px;text-decoration:none!important}' +
    '.mks a.mkn-go::after{content:"";position:absolute;inset:0;border-radius:18px}' +
    '.mks a.mkn-go:focus-visible{outline:3px solid #1F2A48;outline-offset:2px}' +
    '@media (max-width:640px){' +
      '.mkn-grid{display:flex;overflow-x:auto;gap:12px;padding:2px 2px 10px;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch}' +
      '.mkn-c{flex:0 0 82%;scroll-snap-align:start}' +
      '.mks{margin:32px 0 24px}' +
      '.mks .mks-grid{display:flex;overflow-x:auto;gap:12px;padding:2px 2px 10px;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch}' +
      '.mks .sc{flex:0 0 76%;flex-direction:column;scroll-snap-align:start;border-radius:16px}' +
      '.mks .sc-img{flex:none;aspect-ratio:16/9;min-height:0;border-radius:16px 16px 0 0}' +
      '.mks .sc-name{white-space:nowrap;display:block}' +
      '.mks .mks-more{text-align:left}' +
    '}';
  function cssOnce() {
    if (document.getElementById('mks-css')) return;
    var st = document.createElement('style'); st.id = 'mks-css'; st.textContent = STYLE; document.head.appendChild(st);
  }

  // 帯を差す所: { before: 前に差す要素, wrap: 包み方 }。見つからなければ出さない
  function spot() {
    var h1 = document.querySelector('h1');
    function after(el) { return !h1 || !!(h1.compareDocumentPosition(el) & 4); }
    function outside(el) { return !el.closest('header, footer, nav'); }
    if (path.indexOf('/column-') === 0) {
      var cs = document.querySelectorAll('div.related, section[data-scix-faq], aside[data-scix-role], p[data-scix-cluster], div.author-box');
      for (var i = 0; i < cs.length; i++) if (after(cs[i]) && outside(cs[i])) return { before: cs[i], wrap: '' };
      return null;
    }
    function first(sel) { var xs = document.querySelectorAll(sel); for (var j = 0; j < xs.length; j++) if (after(xs[j]) && outside(xs[j])) return xs[j]; return null; }
    if (path === '/knowledge') {
      var ka = document.querySelector('.kh-author'), kw = ka && ka.closest('.wrapper');
      if (kw) return { before: kw, wrap: 'wrapper' };
      var kc = LANG === 'en' ? first('div.cta') : null;   // 英語のナレッジの入口は、終わりの問い合わせの箱の前（箱は頁の幅いっぱいの段なので、帯も段として差す）
      return kc ? { before: kc, wrap: 'sec' } : null;
    }
    if (path === '/market-entry-guide' || path === '/primer') {   // 海外の買い手向けの読み物（英語だけ）: 本文の終わり（関連の欄の前）
      var ge = first('div.related, div.related-box, h2#topics');
      return ge ? { before: ge, wrap: '' } : null;
    }
    // 2026-11-25（2）: 段として差す頁。目印の段が無ければ、下の案内の段 → 最後の段 → 下の帯 の前
    function sec(id) { var el = id && document.getElementById(id); el = el && (el.tagName === 'SECTION' ? el : el.closest('section')); return el && after(el) && outside(el) ? el : null; }
    function tail() {
      var fs = document.querySelectorAll('section.f-sec');
      return document.querySelector('section.cta') || (fs.length ? fs[fs.length - 1] : null) || document.querySelector('footer.scix-footer');
    }
    if (path === '/company' || path === '/sourcing') {
      var t0 = sec(path === '/company' ? 'message' : 'what') || tail();
      return t0 && t0.parentNode ? { before: t0, wrap: 'sec' } : null;
    }
    if (path.indexOf('/guide-') === 0) {
      // 章・このテーマのコラム・よくある質問を読み終えた後ろ（「次にすること」の前・2026-12-17）。前の形の頁は、この段の前
      var gc = document.querySelector('[data-scix-guide-cta="end"]') || sec('cols') || sec('faq');
      return gc ? { before: gc, wrap: '' } : null;
    }
    if (/^\/(?:transfer|investors|qa|faq|glossary|thanks|for\/[a-z0-9-]+)$/.test(path)) {
      var t1 = tail();
      return t1 && t1.parentNode ? { before: t1, wrap: 'sec' } : null;
    }
    var cite = path === '/market-data' ? null : document.getElementById('cite'), citeSec = cite && cite.closest('section');
    var t = citeSec || document.querySelector('section.cta') || document.querySelector('footer.scix-footer');
    return t && t.parentNode ? { before: t, wrap: 'md' } : null;
  }

  // 市場ノートの頁の帯だけ: 管区の入口の1行（北海道→九州の決まった順・北海道は都道府県の入口・件数は書かない）
  var AREA_LIST = [['hokkaido', '北海道', 'Hokkaido'], ['tohoku', '東北', 'Tohoku'], ['tokyo', '東京', 'Tokyo'], ['chubu', '中部', 'Chubu'], ['hokuriku', '北陸', 'Hokuriku'],
    ['kansai', '関西', 'Kansai'], ['chugoku', '中国', 'Chugoku'], ['shikoku', '四国', 'Shikoku'], ['kyushu', '九州', 'Kyushu']];
  function areaRow() {
    var en = LANG === 'en', out = [];
    for (var i = 0; i < AREA_LIST.length; i++) out.push('<a target="_top" href="' + MARKET + (en ? '/en' : '') + (i ? '/catalog/area/' : '/catalog/pref/') + AREA_LIST[i][0] + '" data-placement="area-row">' + AREA_LIST[i][en ? 2 : 1] + '</a>');
    return '<p class="mks-area" data-placement="area-row">' + (en ? 'By area: ' : '管区で見る: ') + out.join(en ? ' / ' : ' ／ ') + '</p>';
  }

  function build(cards, wrap) {
    var html = '', inner, where = 'strip';
    if (KIND === 'needs') {
      for (var k = 0; k < cards.length; k++) html += needHtml(cards[k]);
      inner = '<section class="mks mkn" data-placement="strip" data-nosnippet aria-label="' + esc(N.head) + '">' +
        '<div class="mks-h" role="heading" aria-level="2">' + esc(N.head) + '</div>' +
        '<div class="mkn-grid">' + html + '</div>' +
        '<p class="mks-more"><a target="_top" href="' + MARKET + '/needs" data-placement="strip">' + esc(N.more) + '</a></p></section>';
    } else {
      for (var i = 0; i < cards.length; i++) html += cardHtml(cards[i], where);
      inner = '<section class="mks" data-placement="' + where + '" data-nosnippet aria-label="' + esc(L.head) + '">' +
        '<div class="mks-h" role="heading" aria-level="2">' + esc(L.head) + '</div>' +
        '<div class="sc-grid mks-grid">' + html + '</div>' +
        '<p class="mks-more"><a target="_top" href="' + MARKET + (LANG === 'en' ? '/en' : '/') + '" data-placement="' + where + '">' + esc(L.more) + '</a></p>' + (path.indexOf('/research') === 0 ? areaRow() : '') + '</section>';
    }
    var box = document.createElement(wrap === 'md' || wrap === 'sec' ? 'section' : 'div');
    if (wrap === 'md') { box.className = 'md mks-wrap'; inner = '<div class="container rp-body">' + inner + '</div>'; }
    else if (wrap === 'sec') { box.className = 'mks-wrap mks-sec'; inner = '<div class="container mks-in">' + inner + '</div>'; }
    else if (wrap === 'wrapper') box.className = 'wrapper mks-wrap';
    else box.className = 'mks-wrap';
    box.setAttribute('data-nosnippet', '');
    box.innerHTML = inner;
    // 写真が読めない（404・限定・巡回の拒否など）ときは、壊れた絵にせず電圧ごとの絵に替える（site-cards.js と同じ）
    box.addEventListener('error', function (e) {
      var t = e.target;
      if (!t || t.tagName !== 'IMG' || !t.classList.contains('ph')) return;
      t.classList.remove('ph'); t.classList.add('art'); t.setAttribute('alt', '');
      t.src = t.getAttribute('data-art') || ART.hv;
    }, true);
    return box;
  }

  // カードの口は頁で1回だけ読む。読めない・遅い・0枚 → null（仮の枠を消して何も残さない）
  function ask() {
    var ctl = typeof AbortController === 'function' ? new AbortController() : null;
    var late = false;
    var timer = setTimeout(function () { late = true; if (ctl) ctl.abort(); }, TIMEOUT_MS);
    var opts = { mode: 'cors', credentials: 'omit', headers: { Accept: 'application/json' } };
    if (ctl) opts.signal = ctl.signal;
    return fetch(MARKET + (KIND === 'needs' ? '/api/open/needs?lang=ja' : '/api/open/cards?ready=1&limit=' + ASK + '&lang=' + LANG), opts)
      .then(function (r) { clearTimeout(timer); return r.ok ? r.json() : null; })
      .then(function (j) { var list = late ? null : (KIND === 'needs' ? pickNeeds(j) : pick(j)); return list; })
      .catch(function () { clearTimeout(timer); return null; /* 読めなければ何も出さない */ });
  }

  // 口の答え（list）で、仮の枠を帯に差し替える。読めない・0枚 → 仮の枠を消して何も出さない
  function fill(slot, wrap, cards) {
    try {
      if (!cards || !cards.length || !slot.parentNode) { if (slot.parentNode) slot.parentNode.removeChild(slot); return; }
      cssOnce();
      var box = build(cards, wrap);
      // 差す所が画面より上にあり、ブラウザが位置を保たない（overflow-anchor の無い）ときだけ、伸びた分を送って読んでいる所を動かさない
      var above = slot.getBoundingClientRect().top < 0;
      slot.parentNode.replaceChild(box, slot);
      var nx = wrap === 'sec' ? box.nextElementSibling : null;   // 段として差した帯の下の間: 次が下の帯なら広め・次が段でない箱（英語のナレッジの入口の問い合わせの箱）なら少し
      if (nx) box.classList.add(nx.tagName === 'FOOTER' ? 'mks-end' : (nx.tagName !== 'SECTION' ? 'mks-gap' : 'mks-sec'));
      var anchorOk = !!(window.CSS && window.CSS.supports && window.CSS.supports('overflow-anchor', 'auto'));
      if (above && !anchorOk) window.scrollBy(0, box.getBoundingClientRect().height);
      document.documentElement.setAttribute('data-mks', String(cards.length));
      var dup = document.querySelector('[data-mk-end]');   // 同じ所に焼いてある文字の案内（市場リサーチの入口）は、帯を差せた時だけ隠す
      if (dup) dup.style.display = 'none';
    } catch (e) { if (slot.parentNode) slot.parentNode.removeChild(slot); /* 差せなければ何も出さない */ }
  }

  // 仮の枠を置き、枠が画面の下 600px より上に来たら（通り過ぎた・下へ飛んだも含む）口を読んで差す。送りのたびに1回だけ位置を見る（rAF で間引く）
  function watch(s) {
    var slot = document.createElement('div');
    slot.className = 'mks-slot'; slot.setAttribute('aria-hidden', 'true'); slot.style.height = '1px';
    s.before.parentNode.insertBefore(slot, s.before);
    var busy = false, ticking = false;
    function near() {
      if (!slot.getClientRects().length) return false;   // 畳んだ中（閉じた details など）にある間は差さない（2026-12-08）
      return slot.getBoundingClientRect().top <= (window.innerHeight || 800) + 600;
    }
    function stop() { window.removeEventListener('scroll', onMove); window.removeEventListener('resize', onMove); }
    function check() {
      ticking = false;
      if (busy || !slot.parentNode || !near()) return;
      busy = true;
      ask().then(function (list) { stop(); fill(slot, s.wrap, list); });
    }
    function onMove() { if (!ticking) { ticking = true; (window.requestAnimationFrame || setTimeout)(check); } }
    window.addEventListener('scroll', onMove, { passive: true }); window.addEventListener('resize', onMove, { passive: true });
    check();
  }

  function start() {
    var s = spot();
    if (s) watch(s);
  }

  try { start(); } catch (e) { /* 帯が無くても頁はそのまま */ }
})();
