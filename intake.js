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
      price: '御社の希望販売価格', priceUnit: '万円', pricePh: '例）12000', taxEx: '税抜', taxIn: '税込',
      priceBad: '希望販売価格は、数字（万円）で入れてください。',
      stage: '渡し方と時期',
      groups: ['これから建てる', 'もう建っている'],
      stages: { land: '土地と権利で売る', build: '建てて渡す', built: '完工済み', running: '需給調整市場 参加済み' },
      stageSubs: { land: '買い手が建てます', build: '御社が建てて、できた蓄電所を渡します', built: '卸電力市場に参加（需給調整市場は、これから）', running: '卸電力市場にも参加' },
      ymLabel: { land: '連系の予定', build: '完工の予定', built: '連系した年月', running: '市場に参加した年月' },
      year: '年', month: '月', yearPh: '年', monthPh: '月', when: '時期', unitY: '年', unitM: '月',
      system: 'システム構成', systemPh: '蓄電池と PCS のメーカー・容量など', blank: '資料にあれば空で大丈夫です',
      location: '場所', locationPh: 'Google マップのリンク、または 緯度,経度',
      show: '蓄電所の名前に、会社の名前を付ける', nmRec: 'おすすめ',
      nmWhen: '査定のあと、当社のサイトに載せて買い手を探す時の名前です。',
      nmWhy: ['「御社の社名＋◯◯蓄電所」の名前で載ります', 'だれの蓄電所か分かるので、買い手が安心して検討できます'],
      nmFx: '社名のある蓄電所は、無い蓄電所の<b>約{r}倍</b> 見られています', nmFxNote: '{from}〜{to}・高圧の「建てて渡す」蓄電所だけで比べた、{a}件と{b}件の1件あたりの平均。場所や時期の違いも入っています。',
      nmPick: '社名を付けるかを選んでください', nmOn: '社名を付ける', nmOff: '社名を付けない', nmCo: '御社名', nmSite: '◯◯蓄電所', nmSpec: '◯◯県◯◯市　2MW・8MWh',
      nmSee: '社名が見えるのは、登録した買い手だけです。ほかの会社の蓄電所の時は、持ち主の了解を確かめてから付けます。',
      nmNoNow: '買い手には「◯◯蓄電所」とだけ出ます。社名は出ません。',
      addrNote: '番地と地番が見えるのは、登録してログインした人だけです。ログイン前のページに出るのは、市区町村までです。',
      showCompany: '社名を付ける', showAddress: '住所・地番',
      grid: '電力の手続き', gridPh: '選んでください', gridHint: '済んでいる手続きのうち、いちばん進んだものを選んでください。', gridAuto: '電力の手続き: {g}（自動で入りました）',
      grids: ['接続検討の回答はまだ', '接続検討の回答あり', '保証金 支払済', '本回答あり', '工事費負担金 支払済', '完工済み', '需給調整市場 参加済み'],
      files: '資料',
      filesLoading: 'アップロード欄を読み込んでいます…',
      filesDown: 'いまアップロード欄を使えません。お手数ですが、資料は <a href="mailto:s@scix.co.jp">s@scix.co.jp</a> へお送りください。',
      waiting: 'アップロードが終わったら送ります…',
      failed: 'アップロードできていないファイルがあります。上の一覧をご確認ください。このまま送る時は、もう一度「送る」のボタンを押してください。',
      more: 'システム構成と場所（資料にあれば不要）', message: 'ひとこと', messagePh: ''
    },
    en: {
      req: '*', opt: ' (optional)',
      price: 'Asking price', priceUnit: '×10,000 yen', pricePh: '12000 = ¥120M', taxEx: 'Excluding tax', taxIn: 'Including tax',
      priceBad: 'Please enter the asking price as a number (in units of 10,000 yen).',
      stage: 'What you hand over, and when',
      groups: ['Not built yet', 'Already built'],
      stages: { land: 'Sell the land and rights', build: 'Build and hand over', built: 'Built', running: 'In the balancing market' },
      stageSubs: { land: 'The buyer builds', build: 'You build it and hand over the finished plant', built: 'Trading in the wholesale market (balancing market to follow)', running: 'Also trading wholesale' },
      ymLabel: { land: 'Expected grid connection', build: 'Expected completion', built: 'Month it was connected to the grid', running: 'Month it joined the balancing market' },
      year: 'Year', month: 'Month', yearPh: 'Year', monthPh: 'Month', when: 'When', unitY: ' /', unitM: '',
      system: 'System', systemPh: 'Battery and PCS maker, capacity, etc.', blank: 'Leave blank if it is in your documents',
      location: 'Location', locationPh: 'Google Maps link, or latitude,longitude',
      show: 'Show your company name', nmRec: 'Recommended',
      nmWhen: 'This is the name we use after the valuation, when we list the project on our site to find a buyer.',
      nmWhy: ['It is listed as “Your company + site name”', 'Buyers know whose site it is, so they can consider it with confidence'],
      nmFx: 'Sites with a company name are viewed <b>about {r} times</b> as often as sites without one', nmFxNote: '{from} to {to}. Average per site: {a} and {b} high-voltage sites sold as built plants. Differences in place and timing are included.',
      nmPick: 'Choose whether to add your company name', nmOn: 'Add the name', nmOff: 'Do not add it', nmCo: 'Your company', nmSite: 'XX Battery Storage', nmSpec: 'XX City, XX Prefecture · 2MW / 8MWh',
      nmSee: 'Only registered buyers see the name. If the site belongs to another company, we add the name after we check that the owner agrees.',
      nmNoNow: 'Buyers see “XX Battery Storage” only. Your company name is not shown.',
      addrNote: 'Only registered users who are logged in see the street and lot number. Public pages show only the city, town or village.',
      showCompany: 'Company name on the listing', showAddress: 'Address and lot number',
      grid: 'Grid procedure', gridPh: 'Please choose', gridHint: 'Choose the furthest step already completed.', gridAuto: 'Grid procedure: {g} (filled in for you)',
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
      groups: ['尚未建设', '已经建成'],
      stages: { land: '出售土地与权利', build: '建成后交付', built: '已完工', running: '已参加辅助服务市场' },
      stageSubs: { land: '由买方建设', build: '由贵公司建设，交付建成的储能电站', built: '已参加电力批发市场（辅助服务市场今后参加）', running: '也参加电力批发市场' },
      ymLabel: { land: '预计并网', build: '预计完工', built: '并网的年月', running: '参加市场的年月' },
      year: '年', month: '月', yearPh: '年', monthPh: '月', when: '时间', unitY: '年', unitM: '月',
      system: '系统构成', systemPh: '电池与 PCS 的厂家、容量等', blank: '资料中已有的，可以留空',
      location: '位置', locationPh: 'Google 地图链接，或 纬度,经度',
      show: '在储能电站的名称前加上公司名称', nmRec: '推荐',
      nmWhen: '这是估价之后，在本公司网站上刊登项目、寻找买方时使用的名称。',
      nmWhy: ['以“贵公司名称＋◯◯储能电站”的名称刊登', '买方知道是哪家公司的储能电站，可以放心考虑'],
      nmFx: '有公司名称的储能电站，浏览次数约为没有名称的<b>{r}倍</b>', nmFxNote: '{from}〜{to}・高压且建成后交付的储能电站之间（{a}个与{b}个）・每个项目的平均值。其中也包含地点和时期的差异。',
      nmPick: '请选择是否加上公司名称', nmOn: '加上公司名称', nmOff: '不加公司名称', nmCo: '贵公司名称', nmSite: '◯◯储能电站', nmSpec: '◯◯县◯◯市　2MW・8MWh',
      nmSee: '只有已注册的买方才能看到公司名称。如果是其他公司的储能电站，我们会先确认所有者同意，再加上名称。',
      nmNoNow: '买方只会看到“◯◯储能电站”，不显示公司名称。',
      addrNote: '只有注册并登录的人才能看到门牌号和地号。登录前的页面只显示到市区町村。',
      showCompany: '加上公司名称', showAddress: '地址与地号',
      grid: '电力手续', gridPh: '请选择', gridHint: '请选择目前已完成的最后一步。', gridAuto: '电力手续：{g}（已自动填写）',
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
    '.ik-block .ik-choice{display:inline-flex;align-items:center;gap:8px;margin:0;min-height:44px;box-sizing:border-box;padding:9px 14px;border:2px solid #7EA2EE;border-radius:12px;background:#fff;box-shadow:0 3px 0 rgba(29,78,216,.16);font-size:14px;font-weight:700;color:#1D4ED8;line-height:1.5;cursor:pointer;max-width:100%}',
    '.ik-block .ik-choice:hover{background:#EAF1FF}.ik-block .ik-choice:focus-within{outline:3px solid #C2560A;outline-offset:2px}',
    '.ik-block .ik-choice:has(input:checked){background:#1D4ED8;border-color:#1D4ED8;color:#fff}',
    '.ik-block .ik-choice input{width:auto;min-width:18px;height:18px;margin:0;padding:0;flex:0 0 auto;accent-color:#1D4ED8}',
    '.ik-row{display:flex;flex-wrap:wrap;gap:10px;align-items:center}',
    '.ik-block .ik-price{flex:1 1 140px;max-width:220px;width:auto}',
    '.ik-block .ik-ym{margin-top:12px}',
    '.ik-block .ik-ym select{width:auto;min-width:104px}',
    '.ik-hint{display:block;margin-top:6px;font-size:12px;line-height:1.7;color:var(--text-secondary,#5B667A)}',
    '.ik-hint[hidden]{display:none!important}',
    '.ik-more>summary{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:48px;padding:8px 12px 8px 16px;border:2px solid #7EA2EE;border-radius:12px;background:#fff;box-shadow:0 3px 0 rgba(29,78,216,.16);cursor:pointer;list-style:none;font-size:14px;font-weight:700;color:#1D4ED8;box-sizing:border-box}',
    '.ik-more>summary::-webkit-details-marker{display:none}.ik-more>summary::after{content:"＋ 開く";flex:none;padding:5px 11px;border-radius:9px;background:#1D4ED8;color:#fff;font-size:13px;line-height:1.4;font-weight:800;white-space:nowrap}.ik-more[open]>summary::after{content:"− 閉じる"}',
    'html:lang(en) .ik-more>summary::after{content:"+ Open"}html:lang(en) .ik-more[open]>summary::after{content:"− Close"}html:lang(zh) .ik-more>summary::after{content:"＋ 展开"}html:lang(zh) .ik-more[open]>summary::after{content:"− 收起"}',
    '.ik-more>summary:hover{border-color:#1D4ED8;background:#F6F9FF}.ik-more>summary:focus-visible{outline:3px solid #C2560A;outline-offset:2px}',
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
    '.ik-nm-cards{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px;align-items:stretch;max-width:560px}',
    '.ik-block .ik-nm-c{position:relative;display:block;min-width:0;margin:0;border:2px solid #7EA2EE;border-radius:12px;background:#fff;overflow:hidden;cursor:pointer;box-shadow:0 3px 8px rgba(29,78,216,.12);font-weight:400;letter-spacing:0;transition:border-color .15s,box-shadow .15s}',
    '.ik-block .ik-nm-c:hover{border-color:#1D4ED8;background:#F6F9FF}',
    '.ik-block .ik-nm-c input{position:absolute;left:0;top:0;width:100%;height:100%;margin:0;padding:0;opacity:0;cursor:pointer}',
    '.ik-nm-c.on{outline:2px solid #1D4ED8;border-color:#1D4ED8!important;box-shadow:0 6px 16px rgba(29,78,216,.22)}',
    '.ik-nm-c:focus-within{outline:3px solid #C2560A;outline-offset:2px}',
    '.ik-nm-cap{display:flex;align-items:center;gap:7px;min-height:44px;padding:6px 10px;background:#EEF3FF;color:#1D4ED8;font-size:14px;font-weight:700;line-height:1.35}',
    '.ik-nm-cap::before{content:"";flex:0 0 auto;width:18px;height:18px;border:2px solid currentColor;border-radius:50%;box-sizing:border-box;text-align:center;font-size:12px;line-height:15px;font-weight:900}',
    '.ik-nm-c.on .ik-nm-cap{background:#1D4ED8;color:#fff}',
    '.ik-nm-c.on .ik-nm-cap::before{content:"✓";background:#fff;color:#1D4ED8;border-color:#fff}',
    '.ik-nm-c svg{display:block;width:100%;height:56px}',
    '.ik-nm-c b{display:block;padding:8px 10px 0;font-size:14.5px;line-height:1.45;color:#1F2A48;overflow-wrap:anywhere}',
    '.ik-nm-c em{font-style:normal;color:#1D4ED8}',
    '.ik-nm-spec{display:block;padding:2px 10px 10px;font-size:12px;line-height:1.5;color:#5B667A}',
    '.ik-nm-pick{display:block;margin:0 0 8px;font-size:14px;font-weight:700;color:#1F2A48}',
    '.ik-nm-off{margin:10px 0 0;font-size:14px;line-height:1.7;color:#1F2A48}',
    '.ik-nm-off[hidden]{display:none!important}',
    /* 渡し方: 2つの組（これから建てる・もう建っている）。押せる所と分かる形＝青い枠・影・選ぶと塗り */
    '.ik-g{margin:0 0 18px}.ik-g:last-of-type{margin-bottom:0}',
    '.ik-g-h{display:block;margin:0 0 8px;padding-left:9px;border-left:4px solid #1D4ED8;font-size:14px;font-weight:700;line-height:1.4;color:#1F2A48}',
    '.ik-g .ik-choices{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}',
    '.ik-g .ik-choice{align-items:flex-start;min-height:44px;border:2px solid #7EA2EE;border-radius:12px;box-shadow:0 3px 8px rgba(29,78,216,.12);font-weight:700;color:#1F2A48}',
    '.ik-g .ik-choice:hover{border-color:#1D4ED8;background:#F6F9FF}',
    '.ik-g .ik-choice input{margin-top:3px}',
    '.ik-g .ik-choice small{display:block;margin-top:2px;font-size:12.5px;font-weight:400;line-height:1.55;color:#4A5468}',
    '.ik-g .ik-choice.on{border-color:#1D4ED8;background:#1D4ED8;color:#fff}.ik-g .ik-choice.on small{color:#fff}',
    '.ik-g .ik-choice:focus-within{outline:3px solid #C2560A;outline-offset:2px}',
    '.ik-auto{margin:0 0 22px;padding:10px 14px;border-radius:10px;background:#EAF6EF;color:#0B5B3D;font-size:14px;font-weight:700;line-height:1.6}',
    '@media(max-width:560px){.ik-g .ik-choices{grid-template-columns:minmax(0,1fr)}}',
    '[data-only][hidden]{display:none!important}',
    '.ik-nm-addr{margin:10px 0 0;font-size:13px;line-height:1.75;color:#1F2A48}',
    '@media(max-width:480px){.ik-nm{padding:12px}.ik-nm-c b{font-size:13.5px;padding:7px 8px 0}.ik-nm-spec{padding:2px 8px 8px;font-size:11.5px}.ik-nm-cards{gap:8px}.ik-nm-cap{padding:6px 8px;font-size:13px}}',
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

  /* 載った時のカードの見本そのものが、押して選ぶ札（on＝社名を付ける）。絵は飾り・大きさは例 */
  function sample(t, on) {
    return '<label class="ik-nm-c' + (on ? ' on' : '') + '"><input type="radio" name="show_company" value="' + (on ? 'yes' : 'no') + '"' + (on ? ' checked' : '') + ' data-copy="' + esc(on ? t.nmOn : t.nmOff) + '"><span class="ik-nm-cap">' + esc(on ? t.nmOn : t.nmOff) + '</span>' +
      '<svg viewBox="0 0 160 56" preserveAspectRatio="xMidYMid slice" focusable="false" aria-hidden="true"><rect width="160" height="56" fill="#DCEBFF"/><rect y="38" width="160" height="18" fill="#CFE6C8"/>' +
      '<g fill="#fff" stroke="#8AA0C6" stroke-width="1.2"><rect x="35" y="23" width="26" height="20" rx="2"/><rect x="67" y="23" width="26" height="20" rx="2"/><rect x="99" y="23" width="26" height="20" rx="2"/></g></svg>' +
      '<b>' + (on ? '<em data-ik="nmco">' + esc(t.nmCo) + '</em> ' : '') + esc(t.nmSite) + '</b><span class="ik-nm-spec">' + esc(t.nmSpec) + '</span></label>';
  }
  /* 渡し方の1組 */
  function stageGroup(t, g, keys) {
    return '<div class="ik-g" role="group" aria-label="' + esc(t.groups[g]) + '"><span class="ik-g-h">' + esc(t.groups[g]) + '</span><div class="ik-choices">' + keys.map(function (k) {
      return '<label class="ik-choice"><input type="radio" name="stage" value="' + k + '" required data-copy="' + esc(t.stages[k]) + '"><span>' + esc(t.stages[k]) + '<small>' + esc(t.stageSubs[k]) + '</small></span></label>';
    }).join('') + '</div></div>';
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
  // 選べるのは建てる前の5つ。もう建っている2つ（完工済み・需給調整市場 参加済み）は、渡し方から自動で入れる（蓄電所マーケットの /sell と同じ決まり・2026-12-27）
  var GRID_OPEN = 5, GRID_AUTO = { built: 5, running: 6 };
  var GRID = ['接続検討の回答前', '接続検討結果あり', '保証金支払済', '本回答あり', '工事負担金支払済', '完工済み', '需給調整参加済み'];

  function sellerHtml(t) {
    var grids = '<option value="">' + esc(t.gridPh) + '</option>';
    for (var g = 0; g < GRID_OPEN; g++) grids += '<option value="' + GRID[g] + '">' + esc(t.grids[g]) + '</option>';
    var now = new Date().getFullYear();
    var years = '<option value="">' + esc(t.yearPh) + '</option>';
    for (var y = now - 9; y <= now + 9; y++) years += '<option value="' + y + '">' + y + '</option>';
    var months = '<option value="">' + esc(t.monthPh) + '</option>';
    for (var mo = 1; mo <= 12; mo++) months += '<option value="' + (mo < 10 ? '0' : '') + mo + '">' + mo + '</option>';

    return '' +
      // ① 希望の価格
      '<fieldset class="ik-block form-group" data-ik="price"><legend>' + esc(t.price) + reqMark(t) + '</legend>' +
        '<div class="ik-row"><input class="ik-price" type="text" name="price_man" inputmode="decimal" autocomplete="off" required placeholder="' + esc(t.pricePh) + '" aria-label="' + esc(t.price) + '">' +
        '<span>' + esc(t.priceUnit) + '</span>' + radios('price_tax', [['税抜', t.taxEx], ['税込', t.taxIn]], '税抜', true) + '</div>' +
      '</fieldset>' +
      // ② 渡し方と時期
      '<fieldset class="ik-block form-group" data-ik="stage"><legend>' + esc(t.stage) + reqMark(t) + '</legend>' +
        stageGroup(t, 0, ['land', 'build']) + stageGroup(t, 1, ['built', 'running']) +
        '<div class="ik-ym" data-ik="ym" hidden><span class="ik-sub-label"><span data-ik="ymlabel"></span>' + reqMark(t) + '</span>' +
          '<div class="ik-row"><select data-ik="yy" data-l="' + esc(t.when) + '" data-unit="' + esc(t.unitY) + '" aria-label="' + esc(t.year) + '" disabled>' + years + '</select>' +
          '<select data-ik="mm" data-l="' + esc(t.when) + '" data-unit="' + esc(t.unitM) + '" aria-label="' + esc(t.month) + '" disabled>' + months + '</select></div></div>' +
      '</fieldset>' +
      // ③ 電力の手続き（いまの段）
      '<p class="ik-block ik-auto" data-ik="gridauto" role="status" hidden></p><input type="hidden" name="grid_stage" data-ik="gridset" value="" disabled>' +
      '<div class="ik-block form-group" data-ik="gridbox" hidden><label class="ik-label">' + esc(t.grid) + optMark(t) + '</label>' +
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
      // ⑤ 載せる時の名前（2026-12-27）: 見本の絵そのものを押して選ぶ2つの札。初めは「社名を付ける」。住所・地番は選ばせない（いつも yes を送り、だれに見えるかを1行で言う）
      '<fieldset class="ik-block form-group" data-ik="show"><legend>' + esc(t.show) + '<span class="ik-nm-rec">' + esc(t.nmRec) + '</span></legend>' +
        '<input type="hidden" name="show_address" value="yes">' +
        '<small class="ik-hint ik-nm-when">' + esc(t.nmWhen) + '</small>' +
        '<div class="ik-nm"><ul class="ik-nm-why"><li>' + t.nmWhy.map(esc).join('</li><li>') + '</li><li data-ik="nmfx" hidden></li></ul>' +
          '<span class="ik-nm-pick">' + esc(t.nmPick) + '</span>' +
          '<div class="ik-nm-cards" role="radiogroup" aria-label="' + esc(t.nmPick) + '">' + sample(t, true) + sample(t, false) + '</div>' +
          '<p class="ik-nm-off" data-ik="nmoff" role="status" hidden>' + esc(t.nmNoNow) + '</p>' +
          '<small class="ik-hint" data-ik="nmsee">' + esc(t.nmSee) + '</small></div>' +
        '<p class="ik-nm-addr">' + esc(t.addrNote) + '</p>' +
      '</fieldset>';
  }

  /* 「12,000」「１億2000万円」「1億2千万」「5百万円」「120,000,000円」→ 万円の数（受け口の読み方と同じ）。読めなければ null */
  function priceMan(v) {
    var s = String(v || '');
    if (s.normalize) s = s.normalize('NFKC');
    s = s.replace(/[,\s、]/g, '');
    if (/^\d{7,}円$/.test(s)) s = String(Number(s.slice(0, -1)) / 10000);   // 円で書いた額（100万円以上）。万円の欄の「12000円」は、これまでどおり12,000万円と読む
    var d = '(\\d+(?:\\.\\d+)?)';
    var m = new RegExp('^(?:' + d + '億)?(?:(?:' + d + '千)?(?:' + d + '百)?' + d + '?万|' + d + ')?$').exec(s.replace(/円$/, ''));
    if (!m || m.slice(1).every(function (x) { return x == null; }) || (/万$/.test(s.replace(/円$/, '')) && m.slice(2, 5).every(function (x) { return x == null; }))) return null;
    var n = Math.round((Number(m[1] || 0) * 10000 + Number(m[2] || 0) * 1000 + Number(m[3] || 0) * 100 + Number(m[4] || m[5] || 0)) * 100) / 100;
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
    var gridBox = sellerEl.querySelector('[data-ik="gridbox"]'), gridSet = sellerEl.querySelector('[data-ik="gridset"]'), gridAuto = sellerEl.querySelector('[data-ik="gridauto"]');
    function paint(name, box) {   // 選んだ札に印（:has の無いブラウザでも同じ見た目）
      var rs = sellerEl.querySelectorAll('input[name="' + name + '"]');
      for (var i = 0; i < rs.length; i++) rs[i].closest(box).classList.toggle('on', rs[i].checked);
    }

    function checkPrice() {
      price.setCustomValidity(!price.value || priceMan(price.value) != null ? '' : t.priceBad);
    }
    price.addEventListener('input', checkPrice);

    function syncYm() {
      var picked = sellerEl.querySelector('input[name="stage"]:checked');
      var was = stageNow;
      stageNow = picked ? picked.value : '';
      if (was && (was === 'running') !== (stageNow === 'running')) yy.value = mm.value = '';   // 市場に参加した月と、完工・連系の月は別の事＝持ち越さない
      var need = !!t.ymLabel[stageNow];
      ymBox.hidden = !need;
      // 過ぎた年は、もう建っている2つの時だけ選べる（これからの予定に、昔の年を並べない）
      var y0 = new Date().getFullYear();
      for (var o = 1; o < yy.options.length; o++) yy.options[o].hidden = yy.options[o].disabled = stageNow === 'built' || stageNow === 'running' ? Number(yy.options[o].value) > y0 + 1 : Number(yy.options[o].value) < y0 - 1;
      if (yy.selectedIndex > 0 && yy.options[yy.selectedIndex].disabled) yy.value = '';
      // 電力の手続き: 建てる前の2つだけ選ぶ。もう建っている2つは自動で入れて、1行で見せる
      var auto = GRID_AUTO[stageNow], gridSel = gridBox.querySelector('select');
      gridBox.hidden = !stageNow || auto != null;
      gridSel.disabled = !isSeller || gridBox.hidden;
      gridSet.disabled = !isSeller || auto == null;
      gridSet.value = auto == null ? '' : GRID[auto];
      gridAuto.hidden = auto == null;
      gridAuto.textContent = auto == null ? '' : t.gridAuto.replace('{g}', t.grids[auto]);
      paint('stage', '.ik-choice');
      ymLabel.textContent = need ? t.ymLabel[stageNow] : '';
      yy.disabled = mm.disabled = !(need && isSeller);
      yy.required = mm.required = need && isSeller;
      if (uploader && uploader.setStage) uploader.setStage(stageNow);
    }
    sellerEl.addEventListener('change', function (e) {
      if (e.target && e.target.name === 'stage') syncYm();
    });

    // 載せる時の名前: 見本の札を押して選ぶ／会社名の欄に入れた字を、見本にその場で出す
    var nmOff = sellerEl.querySelector('[data-ik="nmoff"]'), nmSee = sellerEl.querySelector('[data-ik="nmsee"]');
    function syncName() {
      var no = sellerEl.querySelector('input[name="show_company"][value="no"]').checked;
      nmOff.hidden = !no; nmSee.hidden = no;
      paint('show_company', '.ik-nm-c');
    }
    sellerEl.addEventListener('change', function (e) { if (e.target && e.target.name === 'show_company') syncName(); });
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
        if (typeof r !== 'number' || !isFinite(r) || r <= 1 || !day.test(j.from || '') || !day.test(j.to || '') || !(j.n_named > 0) || !(j.n_other > 0)) return;
        var li = sellerEl.querySelector('[data-ik="nmfx"]');
        var d = function (x) { return lang === 'en' ? x : x.replace(/^(\d+)-0?(\d+)-0?(\d+)$/, '$1年$2月$3日'); };
        li.innerHTML = t.nmFx.replace('{r}', String(Math.round(r * 10) / 10)) + '<small>' + esc(t.nmFxNote.replace('{a}', String(j.n_named)).replace('{b}', String(j.n_other)).replace('{from}', d(j.from)).replace('{to}', lang !== 'en' && j.to.slice(0, 4) === j.from.slice(0, 4) ? d(j.to).slice(5) : d(j.to))) + '</small>';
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
      data._lang = lang;   // 控えのメールの言葉
      if (window.ScixKeep) data['受付番号'] = window.ScixKeep.no();   // お礼の頁に出す番号と同じ。当社に届く通の本文に出る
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
      var only = document.querySelectorAll('[data-only]');   // その用件の時だけ出す行（data-only="seller"・"other"）
      for (var o = 0; o < only.length; o++) only[o].hidden = only[o].getAttribute('data-only') !== intent;
      var persona = document.getElementById('personaField');
      if (persona) persona.value = on ? 'seller' : (intent === 'buyer' || intent === 'owner' || intent === 'dealroom' ? 'buyer' : 'other');
      if (msgLabel) msgLabel.textContent = on ? t.message + t.opt : msgLabelWas;
      if (msgArea) msgArea.setAttribute('placeholder', on ? t.messagePh : msgPhWas);
    }

    var labels = {
      price_man: t.price + '（' + t.priceUnit + '）', price_tax: t.taxEx + '/' + t.taxIn, stage: t.stage, stage_ym: t.stage + ' ' + t.year + '-' + t.month,
      system: t.system, location: t.location, show_company: t.showCompany, show_address: t.showAddress, grid_stage: t.grid, upload_batch: t.files
    };
    /* 入力の控え（/form-keep.js）。頁の台本が、住所の印（?intent= など）を欄に入れた後に呼ぶ。skip＝戻さない欄 */
    var kept = null;
    function keep(skip) { if (window.ScixKeep && form) kept = window.ScixKeep.draft(form, { lang: lang, skip: skip }); }
    /* 送れた後: 控えを消し、お礼の頁へ番号・写し・お返事の宛先を渡す（このタブの中だけ） */
    function sent(result) {
      try { if (form && form.elements.email) sessionStorage.setItem('scix_reply_to', form.elements.email.value.trim()); } catch (e) { /* 宛先が出ないだけ */ }
      if (!window.ScixKeep || !form) return;
      var rows = window.ScixKeep.lines(form, labels);
      if (gridSet.value && !gridSet.disabled) rows.push([t.grid, t.grids[GRID.indexOf(gridSet.value)]]);
      window.ScixKeep.sent(rows, uploader && uploader.files ? uploader.files().filter(function (f) { return f.state !== 'error'; }).length : 0, !!(result && result.receipt === true));
      if (kept) kept.clear();
    }

    dropForSellerView();
    setSeller(false);
    return {
      choose: choose,
      keep: keep,
      sent: sent,
      setSeller: setSeller,
      setStage: setStageValue,
      collect: collect,
      whenUploaded: whenUploaded,
      stage: function () { return stageNow; },
      labels: labels
    };
  }

  window.ScixIntake = { mount: mount, wantsSell: wantsSell };
})();
