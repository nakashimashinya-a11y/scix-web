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
      show: '買い手への出し方',
      showCompany: '社名', showAddress: '住所・地番',
      companyYes: '出す', companyNo: '出さない',
      addressYes: '出す', addressNo: '出さない（買い手には市区町村まで）',
      showNote: '「出さない」物は、面談の日時が決まった買い手にだけお見せします。',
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
      show: 'What buyers can see',
      showCompany: 'Company name', showAddress: 'Address and lot number',
      companyYes: 'Show', companyNo: 'Hide',
      addressYes: 'Show', addressNo: 'Hide (buyers see the city or town only)',
      showNote: 'Hidden items are shown only to a buyer once a meeting with you is set.',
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
      show: '向买方展示的内容',
      showCompany: '公司名称', showAddress: '地址与地号',
      companyYes: '显示', companyNo: '不显示',
      addressYes: '显示', addressNo: '不显示（买方只看到市区町村）',
      showNote: '选择“不显示”的内容，仅在与买方的面谈时间确定后才提供给该买方。',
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
    '.ik-sub{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin:0 0 10px}',
    '.ik-sub>.ik-sub-label{margin:0;min-width:5.5em}',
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
      // ⑤ 買い手への出し方
      '<fieldset class="ik-block form-group" data-ik="show"><legend>' + esc(t.show) + '</legend>' +
        '<div class="ik-sub"><span class="ik-sub-label">' + esc(t.showCompany) + '</span>' + radios('show_company', [['yes', t.companyYes], ['no', t.companyNo]], 'yes', false) + '</div>' +
        '<div class="ik-sub"><span class="ik-sub-label">' + esc(t.showAddress) + '</span>' + radios('show_address', [['yes', t.addressYes], ['no', t.addressNo]], 'yes', false) + '</div>' +
        '<small class="ik-hint">' + esc(t.showNote) + '</small>' +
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
