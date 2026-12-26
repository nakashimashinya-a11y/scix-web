/* 問い合わせ（日英中）と売却査定の頁で使う「売る方の欄」と「資料の箱」。欄の名（送る JSON の鍵）は受け口（/api/contact）と同じ。
   資料の箱の部品はコピーせず、受け口と同じ住所から読み込む（scix-uploader.js・mode web）。
   手元の試しだけ、?api_base=http://localhost:8788 で向き先を替えられる（localhost・127.0.0.1 で開いた時だけ）。 */
(function () {
  'use strict';

  var LOCAL = /^(localhost|127\.0\.0\.1)$/.test(window.location.hostname);
  var API_BASE = 'https://dealroom.scix.co.jp';
  if (LOCAL) {
    var m = /[?&]api_base=(http:\/\/(?:localhost|127\.0\.0\.1):\d+)(?:&|$)/.exec(decodeURIComponent(window.location.search));
    if (m) API_BASE = m[1];
  }

  var T = {
    ja: {
      req: '*', opt: '（任意）',
      price: '希望の価格', priceUnit: '万円', pricePh: '例）12000', taxEx: '税抜', taxIn: '税込',
      priceBad: '希望の価格は、数字（万円）で入れてください。',
      stage: '渡し方と時期',
      stages: { land: '土地と権利で売る（買い手が建てる）', build: '建てて渡す', built: '完工済み', running: '運転中' },
      ymLabel: { land: '連系の予定', build: '完工の予定', built: '連系の予定' },
      year: '年', month: '月', yearPh: '年', monthPh: '月',
      system: 'システム構成', systemPh: '蓄電池と PCS のメーカー・容量など', blank: '資料にあれば空で大丈夫です',
      location: '場所', locationPh: 'Google マップのリンク、または 緯度,経度',
      show: '蓄電所の名前に、会社の名前を付ける', nmRec: 'おすすめ',
      nmWhen: '査定のあと、当社のサイトに載せて買い手を探す時の名前です。',
      nmWhy: ['「御社の社名＋◯◯蓄電所」の名前で載ります', 'だれの蓄電所か分かるので、買い手が安心して検討できます'],
      nmFx: '社名のある蓄電所は、無い蓄電所の<b>約{r}倍</b> 見られています', nmFxNote: '{from}〜{to}・高圧の建てて渡す蓄電所どうし・1件あたりの平均',
      nmOn: '社名あり', nmOff: '社名なし', nmCo: '御社名', nmSite: '◯◯蓄電所', nmSpec: '◯◯県◯◯市　2MW・8MWh',
      nmSee: '社名が見えるのは、登録した買い手だけです。ほかの会社の蓄電所の時は、持ち主の了解を確かめてから付けます。',
      nmNo: '社名を付けずに載せる', nmNoNow: '社名を付けずに載せます', nmYes: '社名を付けて載せる（おすすめ）',
      addrNote: 'ログイン前の頁に出るのは、市区町村まで。番地と地番は、登録して誓約書に同意した買い手にだけ見せます。',
      showCompany: '社名を付ける', showAddress: '住所・地番',
      grid: '電力の手続き', gridPh: '選んでください', gridHint: 'いま済んでいる、いちばん先の段を選んでください。',
      grids: ['接続検討の回答はまだ', '接続検討の回答あり', '保証金 支払済', '本回答あり', '工事費負担金 支払済', '完工済み', '需給調整市場 参加済み'],
      files: '資料',
      filesLoading: '資料の箱を読み込んでいます…',
      filesDown: 'いま資料の箱を開けません。お手数ですが、資料は <a href="mailto:s@scix.co.jp">s@scix.co.jp</a> へお送りください。',
      waiting: '上げ終わったら送ります…',
      failed: '上がっていないファイルがあります。上の一覧を確かめてください。このまま送る時は、もう一度「送る」のボタンを押してください。',
      more: 'システム構成と場所（資料にあれば不要）', message: 'ひとこと', messagePh: ''
    },
    en: {
      req: '*', opt: ' (optional)',
      price: 'Asking price', priceUnit: '×10,000 yen', pricePh: 'e.g. 12000 (= 120 million yen)', taxEx: 'Excluding tax', taxIn: 'Including tax',
      priceBad: 'Please enter the asking price as a number (in units of 10,000 yen).',
      stage: 'What you hand over, and when',
      stages: { land: 'Land and rights (the buyer builds)', build: 'We build and hand over', built: 'Construction completed', running: 'In operation' },
      ymLabel: { land: 'Expected grid connection', build: 'Expected completion', built: 'Expected grid connection' },
      year: 'Year', month: 'Month', yearPh: 'Year', monthPh: 'Month',
      system: 'System', systemPh: 'Battery and PCS maker, capacity, etc.', blank: 'Leave blank if it is in your documents',
      location: 'Location', locationPh: 'Google Maps link, or latitude,longitude',
      show: 'Show your company name', nmRec: 'Recommended',
      nmWhen: 'This is the name we use after the valuation, when we list the project on our site to find a buyer.',
      nmWhy: ['It is listed as “Your company + site name”', 'Buyers know whose site it is, so they can consider it with confidence'],
      nmFx: 'Sites with a company name are viewed <b>about {r} times</b> as often as sites without one', nmFxNote: '{from} to {to}, high-voltage sites built and handed over, average per site',
      nmOn: 'With your name', nmOff: 'Without', nmCo: 'Your company', nmSite: 'XX Battery Storage', nmSpec: 'XX City, XX Prefecture · 2MW / 8MWh',
      nmSee: 'Only registered buyers see the name. If the site belongs to another company, we add the name after we check that the owner agrees.',
      nmNo: 'List without a company name', nmNoNow: 'Listed without a company name', nmYes: 'Add the company name (recommended)',
      addrNote: 'Pages open to everyone show the city or town only. The street address and lot number are shown only to buyers who have registered and accepted the confidentiality pledge.',
      showCompany: 'Company name on the listing', showAddress: 'Address and lot number',
      grid: 'Grid procedure', gridPh: 'Please choose', gridHint: 'Choose the furthest step already completed.',
      grids: ['No grid study reply yet', 'Grid study reply received', 'Deposit paid', 'Final reply received', 'Grid connection cost paid', 'Construction completed', 'In the balancing market'],
      files: 'Documents',
      filesLoading: 'Loading the upload box…',
      filesDown: 'The upload box is unavailable right now. Please email your documents to <a href="mailto:s@scix.co.jp">s@scix.co.jp</a>.',
      waiting: 'Will send when the upload finishes…',
      failed: 'Some files were not uploaded. Please check the list above. To send anyway, press the send button again.',
      more: 'System and location (skip if in your documents)', message: 'Note', messagePh: ''
    },
    zh: {
      req: '*', opt: '（选填）',
      price: '期望价格', priceUnit: '万日元', pricePh: '例：12000（即 1.2 亿日元）', taxEx: '不含税', taxIn: '含税',
      priceBad: '请用数字填写期望价格（单位：万日元）。',
      stage: '交付方式与时间',
      stages: { land: '出售土地与权利（由买方建设）', build: '建成后交付', built: '已完工', running: '运行中' },
      ymLabel: { land: '预计并网', build: '预计完工', built: '预计并网' },
      year: '年', month: '月', yearPh: '年', monthPh: '月',
      system: '系统构成', systemPh: '电池与 PCS 的厂家、容量等', blank: '资料中已有的，可以留空',
      location: '位置', locationPh: 'Google 地图链接，或 纬度,经度',
      show: '在储能电站的名称前加上公司名称', nmRec: '推荐',
      nmWhen: '这是估价之后，在本公司网站上刊登项目、寻找买方时使用的名称。',
      nmWhy: ['以“贵公司名称＋◯◯储能电站”的名称刊登', '买方知道是哪家公司的储能电站，可以放心考虑'],
      nmFx: '有公司名称的储能电站，浏览次数约为没有名称的<b>{r}倍</b>', nmFxNote: '{from}〜{to}・高压且建成后交付的储能电站之间・每个项目的平均值',
      nmOn: '有公司名称', nmOff: '无公司名称', nmCo: '贵公司名称', nmSite: '◯◯储能电站', nmSpec: '◯◯县◯◯市　2MW・8MWh',
      nmSee: '只有已注册的买方才能看到公司名称。如果是其他公司的储能电站，我们会先确认所有者同意，再加上名称。',
      nmNo: '不加公司名称刊登', nmNoNow: '不加公司名称刊登', nmYes: '加上公司名称（推荐）',
      addrNote: '登录前的页面只显示到市区町村。门牌号与地号，只向已注册并同意保密承诺书的买方展示。',
      showCompany: '加上公司名称', showAddress: '地址与地号',
      grid: '电力手续', gridPh: '请选择', gridHint: '请选择目前已完成的最后一步。',
      grids: ['尚未取得接入系统研究答复', '已取得接入系统研究答复', '保证金已支付', '已取得正式答复', '并网工程费分摊已支付', '已完工', '已参加辅助服务市场'],
      files: '资料',
      filesLoading: '正在载入上传框…',
      filesDown: '目前无法打开上传框。请将资料发送至 <a href="mailto:s@scix.co.jp">s@scix.co.jp</a>。',
      waiting: '上传完成后自动提交…',
      failed: '有文件未上传成功，请查看上方列表。如仍要提交，请再次点击提交按钮。',
      more: '系统构成与地点（资料中已有可不填）', message: '留言', messagePh: ''
    }
  };

  var CSS = [
    '.ik-block{border:0;margin:0 0 22px;padding:0;min-width:0}',
    '.ik-block[hidden]{display:none!important}',
    '.ik-label,.ik-block legend{display:block;font-size:14px;font-weight:600;color:var(--navy,#1F2A48);margin:0 0 8px;padding:0}',
    '.ik-label .required,.ik-block legend .required{color:#C0392B;margin-left:3px}',
    '.ik-label .optional,.ik-block legend .optional{font-weight:400;color:var(--text-secondary,#5B667A);font-size:12px;margin-left:4px}',
    '.ik-choices{display:flex;flex-wrap:wrap;gap:8px}',
    '.ik-block .ik-choice{display:inline-flex;align-items:center;gap:8px;margin:0;padding:10px 14px;border:1px solid #D5DAE5;border-radius:10px;background:#fff;font-size:14px;font-weight:400;line-height:1.5;cursor:pointer;max-width:100%}',
    '.ik-block .ik-choice input{width:auto;min-width:16px;height:16px;margin:0;padding:0;flex:0 0 auto;accent-color:var(--navy,#1F2A48)}',
    '.ik-row{display:flex;flex-wrap:wrap;gap:10px;align-items:center}',
    '.ik-block .ik-price{flex:1 1 140px;max-width:220px;width:auto}',
    '.ik-block .ik-ym{margin-top:12px}',
    '.ik-block .ik-ym select{width:auto;min-width:104px}',
    '.ik-hint{display:block;margin-top:6px;font-size:12px;line-height:1.7;color:var(--text-secondary,#5B667A)}',
    '.ik-more>summary{cursor:pointer;font-size:14px;font-weight:700;color:var(--navy,#1F2A48);padding:2px 0}',
    '.ik-more[open]>summary{margin-bottom:14px}',
    '.ik-nm-rec{display:inline-block;margin-left:8px;padding:1px 9px;border-radius:999px;background:#FFF1E3;color:#A8480A;font-size:12px;font-weight:800;vertical-align:1px}',
    '.ik-nm-when{margin:-4px 0 8px!important}',
    '.ik-nm{padding:14px 16px;border:2px solid #7EA2EE;border-radius:12px;background:#F6F9FF}',
    '.ik-nm[hidden]{display:none!important}',
    '.ik-nm-why{list-style:none;margin:0 0 12px;padding:0}',
    '.ik-nm-why li{position:relative;margin:0 0 4px;padding:0 0 0 24px;font-size:14.5px;line-height:1.65;color:#1F2A48}',
    '.ik-nm-why li::before{content:"✓";position:absolute;left:2px;top:0;color:#0F7A52;font-weight:900}',
    '.ik-nm-why li[hidden]{display:none}',
    '.ik-nm-why small{display:block;font-size:12px;color:var(--text-secondary,#5B667A)}',
    '.ik-nm-cards{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:12px;align-items:start;max-width:560px}',
    '.ik-nm-c{min-width:0;border:1px solid #D5DAE5;border-radius:10px;background:#fff;overflow:hidden;opacity:.75}',
    '.ik-nm-c.on{border:2px solid #1D4ED8;opacity:1;box-shadow:0 6px 16px rgba(29,78,216,.16)}',
    '.ik-nm-cap{display:block;padding:3px 10px;background:#EEF1F6;color:#3A4663;font-size:12px;font-weight:700}',
    '.ik-nm-c.on .ik-nm-cap{background:#1D4ED8;color:#fff}',
    '.ik-nm-c svg{display:block;width:100%;height:56px}',
    '.ik-nm-c b{display:block;padding:8px 10px 0;font-size:14.5px;line-height:1.45;color:#1F2A48;overflow-wrap:anywhere}',
    '.ik-nm-c em{font-style:normal;color:#1D4ED8}',
    '.ik-nm-spec{display:block;padding:2px 10px 10px;font-size:12px;line-height:1.5;color:#5B667A}',
    '.ik-nm-no{min-height:32px;margin:6px 0 0;padding:4px 0;border:0;background:none;color:#4A5568;font:inherit;font-size:12.5px;text-decoration:underline;text-underline-offset:3px;cursor:pointer}',
    '.ik-nm-off{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;border-color:#D5DAE5;background:#F7F8FA;font-size:14px}',
    '.ik-nm-yes{min-height:44px;padding:8px 16px;border:2px solid #1D4ED8;border-radius:10px;background:#1D4ED8;color:#fff;font:inherit;font-size:14px;font-weight:800;cursor:pointer}',
    '.ik-nm button:focus-visible{outline:3px solid #C2560A;outline-offset:2px}',
    '.ik-nm-addr{margin:10px 0 0;font-size:13px;line-height:1.75;color:#1F2A48}',
    '@media(max-width:480px){.ik-nm{padding:12px}.ik-nm-c b{font-size:13.5px;padding:7px 8px 0}.ik-nm-spec{padding:2px 8px 8px;font-size:11.5px}.ik-nm-cards{gap:8px}}',
    '.ik-sub-label{display:block;font-size:13px;color:var(--navy,#1F2A48);margin:0 0 6px}',
    '.ik-files-down{margin:0;padding:12px 16px;border:1px solid #E6E6E6;border-left:3px solid var(--gold,#C49A3C);border-radius:8px;background:#FFFBF3;font-size:13px;line-height:1.8}',
    '.ik-files-wait{margin:0;font-size:13px;color:var(--text-secondary,#5B667A)}',
    /* 資料の一覧（お持ちなら一緒に）は売る方にだけ出す */
    '.ik-files[data-seller="0"] .scxu-want{display:none!important}'
  ].join('');

  function addCss() {
    if (document.getElementById('ik-css')) return;
    var s = document.createElement('style');
    s.id = 'ik-css';
    s.textContent = CSS;
    document.head.appendChild(s);
  }
  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; });
  }
  function reqMark(t) { return '<span class="required">' + t.req + '</span>'; }
  function optMark(t) { return '<span class="optional">' + esc(t.opt) + '</span>'; }

  function radios(name, list, checked, required) {
    return '<div class="ik-choices">' + list.map(function (o) {
      return '<label class="ik-choice"><input type="radio" name="' + name + '" value="' + esc(o[0]) + '"' +
        (checked === o[0] ? ' checked' : '') + (required ? ' required' : '') + '><span>' + esc(o[1]) + '</span></label>';
    }).join('') + '</div>';
  }

  /* 載った時のカードの見本（on＝社名あり）。絵は飾り・大きさは例 */
  function sample(t, on) {
    return '<div class="ik-nm-c' + (on ? ' on' : '') + '"><span class="ik-nm-cap">' + esc(on ? t.nmOn : t.nmOff) + '</span>' +
      '<svg viewBox="0 0 160 56" preserveAspectRatio="xMidYMid slice" focusable="false"><rect width="160" height="56" fill="#DCEBFF"/><rect y="38" width="160" height="18" fill="#CFE6C8"/>' +
      '<g fill="#fff" stroke="#8AA0C6" stroke-width="1.2"><rect x="35" y="23" width="26" height="20" rx="2"/><rect x="67" y="23" width="26" height="20" rx="2"/><rect x="99" y="23" width="26" height="20" rx="2"/></g></svg>' +
      '<b>' + (on ? '<em data-ik="nmco">' + esc(t.nmCo) + '</em> ' : '') + esc(t.nmSite) + '</b><span class="ik-nm-spec">' + esc(t.nmSpec) + '</span></div>';
  }
  /* 会社名の欄の字 → 見本に出す社名（会社の形・使えない字を外す・20字まで）。名前として使えなければ '' */
  function shortCo(v) {
    var x = String(v || '');
    if (x.normalize) x = x.normalize('NFKC');
    x = x.replace(/株式会社|有限会社|合同会社|合資会社|一般社団法人|\((?:株|有|同)\)|股份有限公司|有限公司|(?:,?\s*(?:co\.?,?\s*ltd|inc|corp|corporation|limited|ltd|llc|k\.k)\b\.?)+\s*$/gi, ' ')
      .replace(/[|<>"`\\{}[\]]/g, ' ').replace(/\s+/g, ' ').replace(/^[\s,、。・.\-]+|[\s,、。・\-]+$/g, '');
    if (x.length > 20) x = x.slice(0, 20).replace(/([A-Za-z]) [A-Za-z]*$/, '$1');   // 長い英字の社名は、語の途中で切らない
    x = x.trim();
    return x.length < 2 || /^(?:個人|个人|individual|personal|none|なし|無し)$/i.test(x) || /@|https?:|www\./i.test(x) ? '' : x;
  }

  // 電力の手続きの段の値（蓄電所マーケットの登録の画面 /sell の GRID と同じ7つ・並びは T.*.grids と同じ）
  var GRID = ['接続検討の回答前', '接続検討結果あり', '保証金支払済', '本回答あり', '工事負担金支払済', '完工済み', '需給調整参加済み'];

  function sellerHtml(t) {
    var grids = '<option value="">' + esc(t.gridPh) + '</option>';
    for (var g = 0; g < GRID.length; g++) grids += '<option value="' + GRID[g] + '">' + esc(t.grids[g]) + '</option>';
    var now = new Date().getFullYear();
    var years = '<option value="">' + esc(t.yearPh) + '</option>';
    for (var y = now - 1; y <= now + 9; y++) years += '<option value="' + y + '">' + y + '</option>';
    var months = '<option value="">' + esc(t.monthPh) + '</option>';
    for (var mo = 1; mo <= 12; mo++) months += '<option value="' + (mo < 10 ? '0' : '') + mo + '">' + mo + '</option>';

    return '' +
      // ① 希望の価格
      '<fieldset class="ik-block form-group" data-ik="price"><legend>' + esc(t.price) + reqMark(t) + '</legend>' +
        '<div class="ik-row"><input class="ik-price" type="text" name="price_man" inputmode="decimal" autocomplete="off" required placeholder="' + esc(t.pricePh) + '" aria-label="' + esc(t.price) + '">' +
        '<span>' + esc(t.priceUnit) + '</span>' + radios('price_tax', [['税抜', t.taxEx], ['税込', t.taxIn]], '', true) + '</div>' +
      '</fieldset>' +
      // ② 渡し方と時期
      '<fieldset class="ik-block form-group" data-ik="stage"><legend>' + esc(t.stage) + reqMark(t) + '</legend>' +
        radios('stage', [['land', t.stages.land], ['build', t.stages.build], ['built', t.stages.built], ['running', t.stages.running]], '', true) +
        '<div class="ik-ym" data-ik="ym" hidden><span class="ik-sub-label"><span data-ik="ymlabel"></span>' + reqMark(t) + '</span>' +
          '<div class="ik-row"><select data-ik="yy" aria-label="' + esc(t.year) + '" disabled>' + years + '</select>' +
          '<select data-ik="mm" aria-label="' + esc(t.month) + '" disabled>' + months + '</select></div></div>' +
      '</fieldset>' +
      // ③ 電力の手続き（いまの段）
      '<div class="ik-block form-group"><label class="ik-label">' + esc(t.grid) + optMark(t) + '</label>' +
        '<div class="ik-row"><select name="grid_stage" aria-label="' + esc(t.grid) + '">' + grids + '</select></div>' +
        '<small class="ik-hint">' + esc(t.gridHint) + '</small></div>' +
      // システム構成・場所（資料に書いてあれば要らない＝畳む・2026-12-26）
      '<details class="ik-block ik-more form-group"><summary>' + esc(t.more) + '</summary>' +
      '<div class="ik-block form-group"><label class="ik-label">' + esc(t.system) + '</label>' +
        '<input type="text" name="system" maxlength="300" placeholder="' + esc(t.systemPh) + '" aria-label="' + esc(t.system) + '"></div>' +
      // ④ 場所
      '<div class="ik-block form-group"><label class="ik-label">' + esc(t.location) + '</label>' +
        '<input type="text" name="location" maxlength="500" placeholder="' + esc(t.locationPh) + '" aria-label="' + esc(t.location) + '">' +
        '<small class="ik-hint">' + esc(t.blank) + '</small></div>' +
      '</details>' +
      // ⑤ 載せる時の名前（2026-12-27）: 社名は「付ける」が初めの値。訳と見本を見せ、付けない道は小さく残す。住所・地番は選ばせない（いつも yes を送り、だれに見えるかを1行で言う）
      '<fieldset class="ik-block form-group" data-ik="show"><legend>' + esc(t.show) + '<span class="ik-nm-rec">' + esc(t.nmRec) + '</span></legend>' +
        '<input type="hidden" name="show_company" value="yes"><input type="hidden" name="show_address" value="yes">' +
        '<small class="ik-hint ik-nm-when">' + esc(t.nmWhen) + '</small>' +
        '<div class="ik-nm" data-ik="nmon"><ul class="ik-nm-why"><li>' + t.nmWhy.map(esc).join('</li><li>') + '</li><li data-ik="nmfx" hidden></li></ul>' +
          '<div class="ik-nm-cards" aria-hidden="true">' + sample(t, true) + sample(t, false) + '</div>' +
          '<small class="ik-hint">' + esc(t.nmSee) + '</small>' +
          '<button type="button" class="ik-nm-no" data-nm="no">' + esc(t.nmNo) + '</button></div>' +
        '<div class="ik-nm ik-nm-off" data-ik="nmoff" hidden><span>' + esc(t.nmNoNow) + '</span><button type="button" class="ik-nm-yes" data-nm="yes">' + esc(t.nmYes) + '</button></div>' +
        '<p class="ik-nm-addr">' + esc(t.addrNote) + '</p>' +
      '</fieldset>';
  }

  /* 「12,000」「１億2000万円」→ 万円の数（受け口の読み方と同じ）。読めなければ null */
  function priceMan(v) {
    var s = String(v || '');
    if (s.normalize) s = s.normalize('NFKC');
    var m = /^(?:(\d+(?:\.\d+)?)億)?(?:(\d+(?:\.\d+)?)万?)?$/.exec(s.replace(/[,\s、]/g, '').replace(/円$/, ''));
    if (!m || (m[1] == null && m[2] == null)) return null;
    var n = Math.round((Number(m[1] || 0) * 10000 + Number(m[2] || 0)) * 100) / 100;
    return n > 0 && n <= 100000000 ? n : null;
  }

  /* 売る方に渡す住所（?type=sell・#sell）で開いたか */
  function wantsSell() {
    return /[?&]type=sell(&|$)/.test(window.location.search) || window.location.hash === '#sell';
  }
  /* 売る方向けの見た目（header.js が <html data-scix-seller> を付ける）では、買う方向けの段を頁から外す */
  function sellerView() { return document.documentElement.hasAttribute('data-scix-seller'); }
  function dropForSellerView() {
    if (!sellerView()) return;
    var els = document.querySelectorAll('[data-not-seller], aside[data-cta="contact-market"]');
    for (var i = 0; i < els.length; i++) els[i].parentNode.removeChild(els[i]);
  }

  /* opts: { lang, seller: 欄を描く要素, files: 箱を描く要素 } */
  function mount(opts) {
    addCss();
    var lang = T[opts.lang] ? opts.lang : 'ja';
    var t = T[lang];
    var sellerEl = opts.seller;
    var filesEl = opts.files;
    var isSeller = false;
    var uploader = null;
    var stageNow = '';

    sellerEl.innerHTML = sellerHtml(t);
    sellerEl.hidden = true;

    var price = sellerEl.querySelector('input[name="price_man"]');
    var ymBox = sellerEl.querySelector('[data-ik="ym"]');
    var ymLabel = sellerEl.querySelector('[data-ik="ymlabel"]');
    var yy = sellerEl.querySelector('[data-ik="yy"]');
    var mm = sellerEl.querySelector('[data-ik="mm"]');

    function checkPrice() {
      price.setCustomValidity(!price.value || priceMan(price.value) != null ? '' : t.priceBad);
    }
    price.addEventListener('input', checkPrice);

    function syncYm() {
      var picked = sellerEl.querySelector('input[name="stage"]:checked');
      stageNow = picked ? picked.value : '';
      var need = !!t.ymLabel[stageNow];
      ymBox.hidden = !need;
      ymLabel.textContent = need ? t.ymLabel[stageNow] : '';
      yy.disabled = mm.disabled = !(need && isSeller);
      yy.required = mm.required = need && isSeller;
      if (uploader && uploader.setStage) uploader.setStage(stageNow);
    }
    sellerEl.addEventListener('change', function (e) {
      if (e.target && e.target.name === 'stage') syncYm();
    });

    // 載せる時の名前: 付ける・付けないの切り替え／会社名の欄に入れた字を、見本にその場で出す
    var showCo = sellerEl.querySelector('input[name="show_company"]');
    var nmOn = sellerEl.querySelector('[data-ik="nmon"]'), nmOff = sellerEl.querySelector('[data-ik="nmoff"]');
    sellerEl.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-nm]') : null;
      if (!b) return;
      var on = b.getAttribute('data-nm') === 'yes';
      showCo.value = on ? 'yes' : 'no';
      nmOn.hidden = !on; nmOff.hidden = on;
      var next = sellerEl.querySelector(on ? '[data-nm="no"]' : '[data-nm="yes"]');
      if (next) next.focus({ preventScroll: true });
    });
    var form = sellerEl.closest ? sellerEl.closest('form') : null;
    var coField = form && form.querySelector('input[name="company"]');
    function drawCo() { sellerEl.querySelector('[data-ik="nmco"]').textContent = shortCo(coField && coField.value) || t.nmCo; }
    if (coField) { coField.addEventListener('input', drawCo); coField.addEventListener('change', drawCo); }
    drawCo();
    // 社名のある蓄電所が何倍見られているか（毎日の実測）。売る方の欄を出した時に1回だけ読む。ratio が無い・読めない時は、数の行を出さない
    var fxAsked = false;
    function askFx() {
      if (fxAsked || typeof fetch !== 'function') return;
      fxAsked = true;
      fetch(API_BASE + '/api/name-effect', { credentials: 'omit' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
        var r = j && j.ratio, day = /^\d{4}-\d{2}-\d{2}$/;
        if (typeof r !== 'number' || !isFinite(r) || r <= 1 || !day.test(j.from || '') || !day.test(j.to || '')) return;
        var li = sellerEl.querySelector('[data-ik="nmfx"]');
        var d = function (x) { return lang === 'en' ? x : x.replace(/^(\d+)-0?(\d+)-0?(\d+)$/, '$1年$2月$3日'); };
        li.innerHTML = t.nmFx.replace('{r}', String(Math.round(r * 10) / 10)) + '<small>' + esc(t.nmFxNote.replace('{from}', d(j.from)).replace('{to}', lang !== 'en' && j.to.slice(0, 4) === j.from.slice(0, 4) ? d(j.to).slice(5) : d(j.to))) + '</small>';
        li.hidden = false;
      }).catch(function () { /* 数の行が無いだけ */ });
    }

    // 箱: 部品を受け口の住所から読み込む。読み込めない時はメールの案内を出す
    filesEl.classList.add('ik-block', 'form-group', 'ik-files');
    filesEl.setAttribute('data-seller', '0');
    filesEl.innerHTML = '<span class="ik-label">' + esc(t.files) + optMark(t) + '</span>' +
      '<div data-ik="box"><p class="ik-files-wait">' + esc(t.filesLoading) + '</p></div>';
    var box = filesEl.querySelector('[data-ik="box"]');

    function down() {
      uploader = null;
      box.innerHTML = '<p class="ik-files-down">' + t.filesDown + '</p>';
    }
    function start() {
      if (!window.ScixUploader || !window.ScixUploader.mount) { down(); return; }
      try {
        box.innerHTML = '';
        uploader = window.ScixUploader.mount(box, {
          mode: 'web', lang: lang, api_base: API_BASE, wanted: true, stage: stageNow || undefined
        });
        if (!uploader) down();
      } catch (e) { down(); }
    }
    var s = document.createElement('script');
    s.src = API_BASE + '/js/scix-uploader.js';
    s.async = true;
    s.onload = start;
    s.onerror = down;
    document.head.appendChild(s);

    function setSeller(on) {
      isSeller = !!on;
      sellerEl.hidden = !isSeller;
      filesEl.setAttribute('data-seller', isSeller ? '1' : '0');
      var els = sellerEl.querySelectorAll('input, select');
      for (var i = 0; i < els.length; i++) els[i].disabled = !isSeller;
      syncYm();
      if (isSeller) askFx();
    }
    function setStageValue(v) {
      var r = sellerEl.querySelector('input[name="stage"][value="' + v + '"]');
      if (r) { r.checked = true; syncYm(); }
    }

    /* 送る JSON に、売る方の欄と資料の束の番号を足す */
    function collect(data) {
      if (isSeller) {
        var man = priceMan(price.value);
        data.price_man = man == null ? price.value : String(man);
        if (t.ymLabel[stageNow] && yy.value && mm.value) data.stage_ym = yy.value + '-' + mm.value;
      }
      if (chosen && data.persona !== 'buyer') {
        for (var k in data) if (/^want_|^fiscal_month$/.test(k)) delete data[k];
      }
      var batch = uploader && uploader.batch ? uploader.batch() : null;
      if (batch) data.upload_batch = batch;
      return data;
    }

    /* 上げている途中なら、終わるのを待ってから cb を呼ぶ。onWait は待つ時。
       上がっていない物がある時は1回だけ cb を呼ばずに onStop（知らせ）を呼び、次に押された時はそのまま送る */
    var told = '';
    function whenUploaded(onWait, cb, onStop) {
      function finish() {
        var bad = uploader && uploader.files ? uploader.files().filter(function (f) { return f.state === 'error'; }) : [];
        var key = bad.map(function (f) { return f.relpath || f.name; }).join('|');
        var note = document.getElementById('ik-failed');
        if (note) note.parentNode.removeChild(note);
        if (bad.length && key !== told && onStop) {
          told = key;
          note = document.createElement('p');
          note.id = 'ik-failed';
          note.className = 'ik-files-down';
          note.setAttribute('role', 'alert');
          note.textContent = t.failed;
          filesEl.appendChild(note);
          if (note.scrollIntoView) note.scrollIntoView({ block: 'center' });
          onStop();
          return;
        }
        cb();
      }
      var n = uploader && uploader.pending ? uploader.pending() : 0;
      if (!n) { finish(); return; }
      onWait(t.waiting);
      uploader.whenDone().then(finish, finish);
    }

    var msgLabel = document.getElementById('messageLabel');
    var msgArea = document.querySelector('textarea[name="message"]');
    var msgLabelWas = msgLabel ? msgLabel.textContent : '';
    var msgPhWas = msgArea ? msgArea.getAttribute('placeholder') : '';
    var chosen = '';

    /* 問い合わせ頁の用件（seller / buyer / other）を切り替える */
    function choose(intent) {
      chosen = intent;
      var on = intent === 'seller';
      setSeller(on);
      var els = document.querySelectorAll('[data-not-seller]');
      for (var i = 0; i < els.length; i++) {
        if (on) { if (els[i].style.display !== 'none') { els[i].setAttribute('data-ik-was', els[i].style.display); els[i].style.display = 'none'; } }
        else if (els[i].hasAttribute('data-ik-was')) { els[i].style.display = els[i].getAttribute('data-ik-was'); els[i].removeAttribute('data-ik-was'); }
      }
      var persona = document.getElementById('personaField');
      if (persona) persona.value = on ? 'seller' : (intent === 'buyer' || intent === 'owner' || intent === 'dealroom' ? 'buyer' : 'other');
      if (msgLabel) msgLabel.textContent = on ? t.message + t.opt : msgLabelWas;
      if (msgArea) msgArea.setAttribute('placeholder', on ? t.messagePh : msgPhWas);
    }

    dropForSellerView();
    setSeller(false);
    return {
      choose: choose,
      setSeller: setSeller,
      setStage: setStageValue,
      collect: collect,
      whenUploaded: whenUploaded,
      stage: function () { return stageNow; },
      labels: {
        price_man: t.price + '（' + t.priceUnit + '）', price_tax: t.taxEx + '/' + t.taxIn, stage: t.stage, stage_ym: t.stage + ' ' + t.year + '-' + t.month,
        system: t.system, location: t.location, show_company: t.showCompany, show_address: t.showAddress, grid_stage: t.grid, upload_batch: t.files
      }
    };
  }

  window.ScixIntake = { mount: mount, wantsSell: wantsSell };
})();
