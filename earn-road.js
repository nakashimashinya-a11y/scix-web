/* ======================================================
   稼ぎを読んだ人を、その管区の売り案件と登録へ渡す帯（日本語・英語・中国語）— 2026-12-16
   コードだけ。案件のデータは持たない（O16-19）。HTML には何も焼かない＝帯は画面が描くだけ（O07-60）。
   COLUMN 56 の頁は毎月、台本（scripts/build_earnings.py）で作り直されるので、頁の HTML には書かない。

   なぜ: 稼ぎの頁を読み終えた人に、その管区でいま売っている案件を見せる。登録して得する事は1つに絞る＝無料の登録で価格と資料が見える。

   置き場と出す案件の決まり（2026-12-17 中島「こうゆう中途半端な材料が揃ってない（つまり価格がない、連係時期不明とか）は広告として逆にベスマの価値を下げる。
   あとこの宣伝の位置を下げて、グラフ選択（ほかグラフ）が上」「ナレッジの価値をなくしてまで広告しない」）:
     ・帯は、読み物の中身（図・ほかの頁の図・本文・数字の扱い・出典）を読み終えた後ろにだけ置く。頭と途中には置かない。
     ・カードに出すのは、口の ready が 1 の案件だけ＝価格・運転開始か連系の年月・出力と容量・電力の手続きの段・写真が全部ある案件
       （決めるのはマーケットの側 functions/_lib/open_cards.ts の adReady。口が ready を返さなければ何も出さない）。件数の字は、一覧に並ぶ全部の数のまま。

   出す頁（header.js の 7i だけが決め、当たる頁でだけ load の後にこの部品を読む）:
     ・COLUMN 56 の8頁（/column-bess-earnings と /column-bess-earnings-<名>・英語 /en/…・中国語 /zh-…）… 本文の箱（.article-body）が全部終わった後ろ。
       そこにある終わりの案内の箱（「いま売りに出ている…」・HTML に焼いてある）は、帯を差せた時だけ隠す（同じ案内を2つ並べない。帯を差せない時は箱が残る）。
     ・制度・税・工事のコラム10本と COLUMN 60（header.js の AREA_COL・2026-12-24・12-25）… COLUMN 56 と同じ帯・同じ置き場（本文の箱が全部終わった後ろ）。初めは全国、
       この訪問で前に選んだ管区があればその管区。/column-tax だけは、もう動いている蓄電所をカードに出さない（即時償却の対象外）。
     ・毎朝の頁 /research/flash（日・英。中国語の毎朝の頁は無い）… 「くわしく見る」（details#more）の後ろ＝頁の中身の終わり。
       そこにある文字の案内（.fl-mk・HTML に焼いてある）は、帯を差せた時だけ隠す。この頁には /market-strip.js の帯を出さない（同じ案件の帯が2つ並ぶため）。
     ・話題の帯（page=topic・2026-12-17）… よく読まれているのにマーケットへ進む人がほとんどいないコラム。置き場は COLUMN 56 と同じ（本文の箱の後ろ）。
       管区の札は出さず、読んだ話に合う段の売り案件だけを3枚（中身と合う案件の決め方は topicFit・言葉は T の topic）。合う案件が無ければ出さない。
       主のボタンは、見出しの N件の一覧へ（jcstar＝マーケットの一覧の ?stage=deposit〔2026-12-18〕・balancing＝/catalog/stage/market・tax＝/catalog/type/completed）。言葉の件数は見出しと同じ数。
       tax（2026-12-23・税の連載 COLUMN 57 の10頁）… 完成渡しの売り案件。運転開始の年月では切らない＝連載の本文の期限は「国の確認を2029年3月31日までに受け、確認から5年以内に使い始める」（57-5・45）で、
         近い年月の線は無い。カードの3枚は、本文の決まりに合う物だけ（まだ動いていない＝57-2 の5・国の確認を受けてから受け取る時間が残る＝topicCard）。
         「この案件で税制が使える」とは書かない（使えるかは、計画ごとに国が確かめる）。
       印は data-placement="topic-band"。どの頁に出すかは header.js の TOPIC_COL だけが決める。
   中身: 見出し・管区を選ぶ札（全国＋9管区・決まった順・件数）・写真つきのカード3枚（PC は3列・スマホは横に送る）・
         主のボタン1つ「◯◯の案件を見る（N件）→」（マーケットの管区の入口／全国はマーケットの入口）・
         そのすぐ横に小さく「価格と資料は、無料の登録で見られます。」＋「無料で登録」（ログイン中の人には出さない＝html[data-mkt-signed]）。
         カードの形・欄・言葉はトップ（/site-cards.js・theme.css の .sc）と同じ。価格は出さない（公開のカードの口は価格を返さない）。
   最初に選ぶ管区（上から順・2026-12-18 に 1・3 と、2 の -day を足した＝終わりの帯に着いた人に、読んだ管区の売り案件が最初から出ているように）:
     1. 住所の印 ?area=<管区>（COLUMN 56 の頁。hokkaido〜kyushu。毎朝の頁は図が同じ印を読むので 2 で届く）。
     2. 頁の図に出ている管区（図2〔-areas〕の管区の札・図〔-day＝蓄電所の1日〕の管区の札・毎朝の頁の「ひと目で」の管区の札）。
        ただし図の初めの管区（読み手が選んだ物ではない）に、カードに出せる案件が1件も無ければ使わず、3 → 4 へ進む（2026-12-29: 図2の初めは順の先頭の北海道で、
        北海道が0件の日は、帯が写真の1枚も無い「いまありません」で始まっていた）。読み手が自分で選んだ管区は、0件でもその管区のまま。
     3. COLUMN 56 のほかの頁で、読み手がこの訪問の間に自分で選んだ管区（地図・図の札・帯の札・1 の印。sessionStorage の scix-earn-area＝タブを閉じれば消える）。
        毎朝の頁は持ち越さない（頁の住所だけで決める＝2026-12-03 中島「誤解しないように」）。
     4. どれも無ければ「全国」の3枚（件数の一番多い管区は、地図で一番少ない額の管区と重なる事があり、読んだ直後に出すと話が食い違う。
        どの管区の読者にも当てはまる3枚にして、管区は札で選んでもらう。稼ぎの多い管区を先に出す事もしない＝収益で案件をすすめる言い方になる。IP などから地域を当てる事もしない）。
     ・全国の3枚（2026-12-29・mix3）: 1枚目＝完成した蓄電所の写真があり、もう建っている物（運転中・完工）を、マーケットの一覧の並び（おすすめが先）の先頭から。
       2枚目＝同じ条件で、別の管区から日替わり。3枚目＝また別の管区の、写真のある、いちばん新しく売りに出た物。足りない時は新しい順で埋める。
       前は「新しく売りに出た順」だけで、3枚とも同じ県の航空写真になる日があった。実物の写真で建っている案件の方が、よく開かれている。
     ・式の頁（/column-bess-earnings-skill・日英中・2026-12-24）だけは、全国の時の見出しと3枚を、読んだ話の続きにする＝その頁の計算と同じ大きさ
       （出力1.9〜2MW・容量7.5〜8.7MWh＝高圧の「2MW・8MWh」の案件のほとんどが入る幅）の案件を、もう動いている物から並べ、見出しの下に1段の説明を足す。
       説明は「式に入れる買う値段は案件ごとに違う」まで＝元が取れる年数や稼ぎで案件をすすめない。同じ大きさの出せる案件が3件に満たなければ、ほかの頁と同じ形。
       管区の札・管区を選んだ時の形・主のボタン・印（earn-area）は、ほかの頁と同じ。どの頁かは、式の箱（#f56-math）が在るかで見る。
     ・頁の図で管区を選び直すと、帯も替わる（地図の管区を押す・図2の札・-day の図の札・毎朝の頁の「ひと目で」の札と図の枠・「くわしく見る」の中の管区の札と図）。
       帯の札で選んでも図は替えない。
     ・見出しは「◯◯で、いま売りに出ている蓄電所（N件）」（N は札・主のボタンと同じ＝一覧に並ぶ全部の数。事実の言い方だけ・先の値段や収益はすすめない）。
   件数の無い管区: 「◯◯で売りに出ている案件は、いまありません。」と、近くの管区の札（件数のある物だけ）と、その管区の案件のカード3枚（2026-12-29）を出し、主のボタンは全国の一覧へ。
   件数はあるが、材料のそろった案件が無い管区: カードを出さず「◯◯の案件（N件）は、蓄電所マーケットの一覧で見られます。」と近くの管区の札・主のボタンは管区の入口。
     （「出たら知らせる」とは書かない＝マーケットに管区ごとの知らせの仕組みは無い。週1回の新着のお知らせは、見た案件に近い新着を先に並べるだけ）
   元: 蓄電所マーケットのログイン前のカードの口 /api/open/cards（site-cards.js と同じ口・件数を数えるので全件を1回だけ読む）。5秒で打ち切り。
       読めない・0枚・形が違う → 何も出さない（枠も見出しも出さない）。中国語の頁は英語の答え（マーケットに中国語は無い・トップと同じ）。
   遅れて読む: 頁の load の後に header.js がこの部品を読み、口を読み、読めた時だけ差し込む（頁の初めの描画を遅らせない）。
     差す所が画面より上にあり、ブラウザが位置を保たない時だけ、伸びた分を送って読んでいる所を動かさない（market-strip.js と同じ）。
   印: 帯の入れ物に data-placement="earn-area"。header.js が押す直前に ?src=<頁の印> を足し（7a）、GA4 の market_click は placement=earn-area（7b）。
       どのリンクかは market_click の link_path で分かる（/deal＝カード・/catalog/…＝管区の一覧・/register＝登録・/ と /en＝全国の一覧）。
   ====================================================== */
(function () {
  'use strict';
  if (window.__scixEarn) return;
  window.__scixEarn = true;
  if (typeof window.fetch !== 'function' || !document.querySelector) return;

  var MARKET = 'https://dealroom.scix.co.jp';
  var CFG = window.SCIX_EARN || {};
  var UI = CFG.lang === 'en' || CFG.lang === 'zh' ? CFG.lang : 'ja';
  var DATA_LANG = UI === 'ja' ? 'ja' : 'en';   // マーケットは日本語と英語だけ。中国語の頁は英語の答えを、中国語の字の枠で出す（トップと同じ）
  var PAGE = CFG.page === 'flash' ? 'flash' : CFG.page === 'topic' ? 'topic' : 'col';
  var TOPIC = PAGE === 'topic' ? (CFG.topic === 'balancing' || CFG.topic === 'tax' ? CFG.topic : 'jcstar') : '';   // 話題の帯（読んだ話に合う段の売り案件だけ・頭の説明）
  var SHOW = 3, TIMEOUT_MS = 5000;
  var AHEAD = PAGE === 'col' && CFG.ahead === true;   // もう動いている蓄電所をカードに出さない頁（/column-tax・header.js の AREA_COL）
  var WHERE = PAGE === 'topic' ? 'topic-band' : 'earn-area';
  var SAME = PAGE === 'col' && !!document.getElementById('f56-math');   // 式の頁（/column-bess-earnings-skill）＝全国の時だけ、計算と同じ大きさの案件を出す（頭の説明）

  // 管区の決まった順（北海道→九州・値段や件数で並べ替えない＝2026-11-30 中島）。値は口の area（日本語の短い名前）
  var AREAS = [['hokkaido', '北海道'], ['tohoku', '東北'], ['tokyo', '東京'], ['chubu', '中部'], ['hokuriku', '北陸'],
    ['kansai', '関西'], ['chugoku', '中国'], ['shikoku', '四国'], ['kyushu', '九州']];
  var AREA_NAME = {
    ja: ['北海道', '東北', '東京', '中部', '北陸', '関西', '中国', '四国', '九州'],
    en: ['Hokkaido', 'Tohoku', 'Tokyo', 'Chubu', 'Hokuriku', 'Kansai', 'Chugoku', 'Shikoku', 'Kyushu'],
    zh: ['北海道', '东北', '东京', '中部', '北陆', '关西', '中国', '四国', '九州']   // COLUMN 56 の中国語の頁の地図と同じ字
  }[UI];
  // 件数の無い管区の時に出す、近くの管区（地図で隣り合う管区・決まった順）
  var NEAR = { 0: [1], 1: [0, 2], 2: [1, 3], 3: [2, 4, 5], 4: [3, 5], 5: [3, 4, 6], 6: [5, 7, 8], 7: [5, 6], 8: [6, 7] };

  var T = {
    ja: {
      pick: 'おすすめ', neu: '新着', photo: '完成時の写真', aerial: '航空写真',
      out: '出力', cap: '容量', run: '運転中', op: '運転', cod: '運転開始', completed: '完工', now: 'いま', procNone: '電力の手続き —',
      seen: function (n) { return '見た人 累計 ' + n + '人'; }, seenT: 'これまでにこの案件のページを開いた方の人数です',
      volt: { '低圧': '低圧', '高圧': '高圧', '特別高圧': '特別高圧' },
      sale: { '完成渡し': '完成渡し', '権利渡し': '権利渡し', '権利譲渡': '権利渡し' },
      steps: { study: '接続検討 回答あり', apply: '発電調整 申込済', deposit: '保証金 支払済', ms: 'MS番号あり', approval: '本回答あり', cost: '負担金 支払済', complete: '完工済み', market: '需給調整参加済み' },
      ym: function (y, m) { return y + '年' + m + '月'; },
      headAll: ['全国で、', 'いま売りに出ている蓄電所'],
      same: { head: ['この計算と同じ大きさの蓄電所が、', 'いま売りに出ています'],
        lead: function (run) { return '出力2MW・容量8MWh 前後の案件です。' + (run ? 'もう動いている蓄電所から並べています。' : '') + 'D の式に入れる「買う値段」は、案件ごとに違います。'; } },
      headArea: function (a) { return [a + 'で、', 'いま売りに出ている蓄電所']; }, headN: function (n) { return '（' + n + '件）'; },
      group: '管区を選ぶ', all: '全国',
      goArea: function (a, n) { return a + 'の案件を見る（' + n + '件）→'; },
      goAll: function (n) { return '全国の案件を見る（' + n + '件）→'; },
      reg: '価格と資料は、無料の登録で見られます。', regLink: '無料で登録',
      none: function (a) { return a + 'で売りに出ている案件は、いまありません。'; },
      list: function (a, n) { return a + 'の案件（' + n + '件）は、蓄電所マーケットの一覧で見られます。'; }, near: '近くの管区:', nearSale: '近くの管区で、いま売りに出ている蓄電所:',
      status: function (a, n) { return a + '・' + n + '件'; },
      topic: {
        jcstar: { head: function (n) { return '保証金まで支払済みの蓄電所、いま' + n + '件が売りに出ています'; },
          lead: '★1が要るかは、契約申込みを受け付けた日（書類がそろい、保証金の入金を確かめた日）で決まります。高圧・特別高圧の線は2027年4月1日です（改定案）。',
          go: function (n) { return ['保証金まで支払済みの', '案件を見る（' + n + '件）→']; } },
        balancing: { head: function (n) { return '需給調整市場に参加済みの蓄電所、いま' + n + '件が売りに出ています'; },
          lead: 'この記事の市場で、もう動いている蓄電所です（売主の資料による）。', go: function (n) { return '参加済みの案件を見る（' + n + '件）→'; } },
        tax: { head: function (n) { return ['完成してから受け取る蓄電所、', 'いま' + n + '件が売りに出ています']; },
          lead: '候補を1つ選ぶと、値段と動き出す時期を見せて、税理士さんに相談できます。即時償却を使うなら、受け取る前に国の確認が要ります。もう動いている蓄電所は、対象外です。',
          go: function (n) { return ['完成渡しの', '案件を見る（' + n + '件）→']; } }
      }
    },
    en: {
      pick: 'Our pick', neu: 'New', photo: 'Photo of the completed site', aerial: 'Aerial photo',
      out: 'Output', cap: 'Capacity', run: 'Operating', op: 'Operation', cod: 'COD', completed: 'Completed', now: 'Now', procNone: 'Grid procedure —',
      seen: function (n) { return n + ' viewers so far'; }, seenT: 'People who have opened this project page so far',
      volt: { '低圧': 'Low voltage', '高圧': 'High voltage', '特別高圧': 'Extra-high voltage' },
      sale: { '完成渡し': 'Sold on completion', '権利渡し': 'Rights transfer', '権利譲渡': 'Rights transfer' },
      steps: { study: 'Connection study answered', apply: 'Generation-adjustment application filed', deposit: 'Deposit paid', ms: 'Application number issued', approval: 'Formal reply received', cost: 'Construction cost paid', complete: 'Completed', market: 'In the balancing market' },
      ym: function (y, m) { return ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][m - 1] + ' ' + y; },
      headAll: ['Battery storage projects for sale in Japan'],
      same: { head: 'Battery storage projects for sale, the same size as in this calculation',
        lead: function (run) { return 'These projects are about 2MW and 8MWh. ' + (run ? 'Plants already operating come first. ' : '') + 'The purchase price in formula D differs from project to project.'; } },
      headArea: function (a) { return ['Battery storage projects for sale in ' + a]; }, headN: function (n) { return ' (' + n + ')'; },
      group: 'Choose an area', all: 'All Japan',
      goArea: function (a, n) { return 'See ' + n + ' project' + (n === 1 ? '' : 's') + ' in ' + a + ' →'; },
      goAll: function (n) { return 'See all ' + n + ' projects →'; },
      reg: 'Prices and documents are shown after free sign-up.', regLink: 'Sign up free',
      none: function (a) { return 'No projects are for sale in ' + a + ' right now.'; },
      list: function (a, n) { return (n === 1 ? 'The project in ' + a + ' is' : 'The ' + n + ' projects in ' + a + ' are') + ' listed on Chikudensho Market.'; }, near: 'Nearby areas:', nearSale: 'For sale in nearby areas:',
      status: function (a, n) { return a + ': ' + n + ' project' + (n === 1 ? '' : 's'); },
      topic: {
        jcstar: { head: function (n) { return n + ' battery storage project' + (n === 1 ? '' : 's') + ' for sale with the grid deposit already paid'; },
          lead: 'Whether ★1 is needed depends on the day the contract application is accepted (documents in order and the deposit confirmed). For high and extra-high voltage, the line is 1 April 2027 (draft revision).',
          go: function (n) { return ['See the ' + n + ' project' + (n === 1 ? '' : 's') + ' with the deposit paid →']; } },
        balancing: { head: function (n) { return n + ' battery storage plant' + (n === 1 ? '' : 's') + ' already in the balancing market, for sale now'; },
          lead: 'These plants already run in the market this article explains (according to the seller\u2019s documents).', go: function (n) { return 'See the plants in the market (' + n + ') →'; } },
        tax: { head: function (n) { return n + ' battery storage project' + (n === 1 ? '' : 's') + ' for sale, handed over once built'; },
          lead: 'Pick one candidate, and you can take its price and expected start date to your tax accountant. An immediate write-off needs government confirmation before you take delivery. Plants already operating do not qualify.',
          go: function (n) { return ['See the ' + n + ' project' + (n === 1 ? '' : 's') + ' sold on completion →']; } }
      }
    },
    zh: {
      pick: '推荐', neu: '新上架', photo: '竣工时的照片', aerial: '航拍照片',
      out: '输出功率', cap: '容量', run: '运行中', op: '运行', cod: '预计运行', completed: '竣工', now: '当前', procNone: '电力手续 —',
      seen: function (n) { return '累计 ' + n + ' 人浏览'; }, seenT: '至今打开过该项目页面的人数',
      volt: { '低圧': '低压', '高圧': '高压', '特別高圧': '特别高压' },
      sale: { '完成渡し': '完工交付', '権利渡し': '权利转让', '権利譲渡': '权利转让' },
      steps: { study: '已取得接入系统研究答复', apply: '已提交发电调整申请', deposit: '保证金已支付', ms: '已取得受理编号', approval: '已取得正式答复', cost: '并网工程费分摊已支付', complete: '已竣工', market: '已参与调整力市场' },
      ym: function (y, m) { return y + '年' + m + '月'; },
      headAll: ['日本全国', '正在出售的储能电站'],
      same: { head: ['与本页计算规模相同的储能电站，', '正在出售'],
        lead: function (run) { return '这些项目的功率约2MW、容量约8MWh。' + (run ? '已在运行的电站排在前面。' : '') + '公式 D 中的“购买价格”，每个项目都不同。'; } },
      headArea: function (a) { return [a + '区域', '正在出售的储能电站']; }, headN: function (n) { return '（' + n + '个）'; },
      group: '选择区域', all: '全国',
      goArea: function (a, n) { return '查看' + a + '区域的项目（' + n + '个）→'; },
      goAll: function (n) { return '查看全部项目（' + n + '个）→'; },
      reg: '免费注册后，即可查看价格和资料。', regLink: '免费注册',
      none: function (a) { return a + '区域目前没有在售项目。'; },
      list: function (a, n) { return a + '区域的' + n + '个项目，可在蓄电所市场的列表中查看。'; }, near: '邻近区域：', nearSale: '邻近区域正在出售的储能电站：',
      status: function (a, n) { return a + '：' + n + '个'; },
      topic: {
        jcstar: { head: function (n) { return '保证金已支付的储能电站，现有' + n + '个在售'; },
          lead: '是否需要★1，取决于合同申请的受理日（申请材料无误、保证金到账之日）。高压和特别高压以2027年4月1日为界（修订草案）。',
          go: function (n) { return ['查看保证金已支付的', '项目（' + n + '个）→']; } },
        balancing: { head: function (n) { return '已参与辅助服务市场的储能电站，现有' + n + '个在售'; },
          lead: '这些电站已在本文介绍的市场中运行（依据卖方资料）。', go: function (n) { return '查看已参与市场的项目（' + n + '个）→'; } },
        tax: { head: function (n) { return ['建成后再接收的储能电站，', '现有' + n + '个在售']; },
          lead: '先选一个候选项目，就能带着价格和预计开始运行的时间，去咨询税理士（日本的税务师）。若要使用即时全额折旧，须在接收设备之前获得国家的确认。已经在运行的储能电站，不属于对象。',
          go: function (n) { return ['查看完工交付的', '项目（' + n + '个）→']; } }
      }
    }
  };
  var L = T[UI];
  var JA_RX = /[\u3040-\u30ff\u3400-\u9fff]/;   // 日本語の字（英語の帯に、訳されていない字を出さないために見る）
  var KANA_RX = /[\u3040-\u30ff]/;              // 仮名（中国語の帯に、読めない字を出さないために見る）
  var ART = { hv: '/img/market/deals.svg', ehv: '/img/market/how.svg', lv: '/img/market/wants.svg' };
  var ID_RX = /^[A-Za-z]{1,6}-\d{1,6}$/;

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function own(o, k) { return Object.prototype.hasOwnProperty.call(o, k) ? o[k] : ''; }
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
    if (UI === 'en') { var pe = typeof c.placeEn === 'string' ? c.placeEn : ''; return JA_RX.test(pe) ? '' : pe; }   // 英語で返らなければ出さない
    return [c.pref, c.muni].filter(Boolean).join(' ') || (UI === 'zh' && typeof c.placeEn === 'string' ? c.placeEn : '');
  }
  function stepKey(c) { var g = c.gs; return g && g.level >= 0 && g.steps && g.steps[g.level] ? String(g.steps[g.level].key || '') : ''; }
  function hasPhoto(c) { return !c.locked && (c.img === 'cover' || c.img === 'sat'); }
  // もう動いている蓄電所か（カードの3つめの箱が「運転中」になる物と同じ）。口の codEst があればその種類・無ければ段と op.running
  function isRun(c) {
    var e = c.codEst && typeof c.codEst === 'object' ? c.codEst : null, k = stepKey(c);
    return e ? (e.kind === 'market' || e.kind === 'running') : !!(k === 'market' || k === 'complete' || (c.op && c.op.running));
  }
  // 式の頁の計算（出力2MW・容量8MWh）と同じ大きさか（1.9〜2MW・7.5〜8.7MWh＝マーケットの枝 size-2mw8mwh-20261223 の「2MW・8MWh級」と同じ線。変える時は両方そろえる）
  function sameSize(c) { var w = Number(c.mw), h = Number(c.capacityMwh); return w >= 1.9 && w <= 2 && h >= 7.5 && h <= 8.7; }
  // 運転開始の見込みの年月（'YYYY-MM'・分からなければ空）。口の op.cod、無ければ codEst の ym＝カードに出る月と同じ元
  function startYm(c) {
    var m = String((c.op && c.op.cod) || (c.codEst && c.codEst.ym) || '').match(/^20\d{2}-(?:0[1-9]|1[0-2])/);
    return m ? m[0] : '';
  }
  function ymAhead(n) {   // 今月（日本の時刻）の nか月先
    var d = new Date(Date.now() + 9 * 3600e3), t = d.getUTCFullYear() * 12 + d.getUTCMonth() + n;
    return Math.floor(t / 12) + '-' + ('0' + (t % 12 + 1)).slice(-2);
  }

  function gsHtml(c) {
    var g = c.gs, k = stepKey(c);
    if (!g || !g.steps || !g.steps.length || !(g.level >= 0)) return '<div class="sc-gs none"><div class="bar"><i style="width:0"></i></div><span class="now">' + esc(L.procNone) + '</span></div>';
    var pct = Math.round((g.level + 1) / g.steps.length * 100);
    var label = L.steps[k] || (UI === 'ja' ? g.now : '') || '';
    if (!label) return '<div class="sc-gs"><div class="bar"><i style="width:' + pct + '%"></i></div></div>';   // その言葉の無い段は、棒だけ
    return '<div class="sc-gs"><div class="bar"><i style="width:' + pct + '%"></i></div><span class="now">' + esc(L.now) + ': <b>' + esc(label) + '</b></span></div>';
  }
  /* 運転・運転開始の箱（3つめ）は、口の codEst から出す（トップの /site-cards.js・帯の /market-strip.js と同じ分け方・2026-12-14）。
     運転中と出すのは market・running だけ。received＝完工・受電済み／building＝施工中・設備完成／date・est＝年と月。
     lead・apply と知らない種類は codEst からは出さない（口が op.cod を返していれば前からの日付の箱）。中国語は決まった言葉だけ小さい表で替える */
  var EST_HEAD = { received: 'op', building: 'cod', date: 'cod', est: 'cod' };
  var ZH_LABEL = { '完工・受電済み': '已竣工并受电', '完工': '已竣工', '施工中': '施工中', '設備完成': '设备已建成' };
  var ZH_SUB = { '以降の予定': '及以后', '年内の予定': '年内', '年度内の予定': '年度内', '見込み': '估算', '連系の時期は確認中': '并网时间确认中' };
  function zhSub(s) {
    var m;
    if (own(ZH_SUB, s)) return own(ZH_SUB, s);
    if ((m = s.match(/^連系は(20\d{2}年\d{1,2}月)の予定$/))) return '预计' + m[1] + '并网';
    if ((m = s.match(/^(20\d{2}年\S{1,8}?)(以降)? 運転開始予定$/))) return '预计' + m[1] + (m[2] ? '及以后' : '') + '运行';
    return '';
  }
  function estWord(v, max) { v = typeof v === 'string' ? v.trim() : ''; return v.length <= max && !(UI === 'en' && JA_RX.test(v)) ? v : ''; }
  function estHtml(e, kind) {
    var head = own(EST_HEAD, kind);
    if (!head) return '';
    // 中国語の頁は英語の答えを使うが、codEst の label・sub は日本語の字（labelEn・subEn が英語）。中国語は日本語の字を決まった表で替える
    var en = UI === 'en', dated = kind === 'date' || kind === 'est';
    var lab = estWord(en ? e.labelEn : e.label, 40), sub = estWord(en ? e.subEn : e.sub, 48);
    if (dated && !(en ? /20\d{2}/ : /^20\d{2}年/).test(lab)) return '';
    if (UI === 'zh') { if (!dated) lab = own(ZH_LABEL, lab); sub = zhSub(sub); }
    if (!lab) return '';
    return '<div><small>' + esc(L[head]) + '</small><b>' + esc(lab) + '</b>' + (sub ? '<span class="sc-cm">' + esc(sub) + '</span>' : '') + '</div>';
  }
  function specHtml(c) {
    var op = c.op || {};
    var e = c.codEst && typeof c.codEst === 'object' ? c.codEst : null, kind = e && typeof e.kind === 'string' ? e.kind : '';
    var third = '';
    if (isRun(c)) third = '<div><small>' + esc(L.op) + '</small><b>' + esc(L.run) + '</b>' + (op.ym && ymText(op.ym) ? '<span class="sc-cm">' + esc(UI === 'en' ? L.completed + ' ' + ymText(op.ym) : ymText(op.ym) + ' ' + L.completed) + '</span>' : '') + '</div>';
    else {
      if (e) third = estHtml(e, kind);
      if (!third && op.cod) third = '<div><small>' + esc(L.cod) + '</small><b>' + esc(slash(op.cod)) + '</b></div>';
    }
    var cells = [];
    if (c.mw) cells.push('<div><small>' + esc(L.out) + '</small><b>' + esc(c.mw) + '<i class="u"> MW</i></b></div>');
    if (c.capacityMwh) cells.push('<div><small>' + esc(L.cap) + '</small><b>' + esc(c.capacityMwh) + '<i class="u"> MWh</i></b></div>');
    if (third) cells.push(third);
    return cells.length ? '<div class="sc-spec" style="--n:' + cells.length + '">' + cells.join('') + '</div>' : '';
  }
  function photoVer(c) { return c.img === 'cover' && typeof c.pv === 'string' && /^[0-9a-z]{1,8}$/.test(c.pv) ? '&v=' + c.pv : ''; }
  function imgHtml(c) {
    var vk = voltKey(c.voltage) || 'hv', real = hasPhoto(c);
    var src = real ? MARKET + '/api/open/photo?id=' + encodeURIComponent(c.id) + photoVer(c) : ART[vk];
    var alt = real ? (c.img === 'cover' ? L.photo : L.aerial) : '';
    return '<img class="' + (real ? 'ph' : 'art') + '" src="' + esc(src) + '" width="640" height="360" alt="' + esc(alt) + '" loading="lazy" decoding="async"' + (real ? ' data-k="' + esc(c.img) + '"' : '') + ' data-art="' + esc(ART[vk]) + '">';
  }
  function cardHtml(c) {
    var vk = voltKey(c.voltage), vname = voltJa(c.voltage);
    var vtag = vk ? '<span class="vtag ' + vk + '">' + esc(L.volt[vname] || vname) + '</span>' : '';
    var saleT = L.sale[c.saleType] || (UI === 'ja' ? c.saleType : '');
    var sale = saleT ? '<span class="atag">' + esc(saleT) + '</span>' : '';
    var tl = (c.recommend ? '<span class="sc-rec">' + esc(L.pick) + '</span>' : '') + (isNew(c.firstSeen) ? '<span class="sc-new">' + esc(L.neu) + '</span>' : '');
    var name = c.name || '';
    var href = MARKET + '/deal?id=' + encodeURIComponent(c.id) + (DATA_LANG === 'en' ? '&lang=en' : '');   // 行き先はトップのカードと同じ
    var seen = Number(c.viewersTotal) >= 3 ? '<div class="sc-ft"><span class="seen" title="' + esc(L.seenT) + '">' + esc(L.seen(c.viewersTotal)) + '</span></div>' : '';
    return '<article class="sc" data-id="' + esc(c.id) + '"><div class="sc-img" data-v="' + esc(vk) + '">' + imgHtml(c) + (tl ? '<div class="sc-tl">' + tl + '</div>' : '') + '</div>' +
      '<div class="sc-body"><div class="sc-name" role="heading" aria-level="3" title="' + esc(name) + '"><a class="sc-lk" target="_top" href="' + esc(href) + '">' + esc(name) + '</a></div>' +
      '<div class="sc-loc">' + esc(place(c) || '—') + '</div><div class="sc-tags">' + vtag + sale + '</div>' +
      specHtml(c) + gsHtml(c) + seen + '</div></article>';
  }

  // ---- 口の答え → 管区ごとの件数と、出せるカード ----
  // 件数 n は、マーケットの管区の入口の頁と同じ数（口の cards のうち、その管区の物の全部）。帯に出すのは、材料のそろった物（ready）で、名前があって限定でない物だけ
  function digest(j) {
    if (!j || !Array.isArray(j.cards)) return null;
    var byArea = [], i, total = 0;
    for (i = 0; i < AREAS.length; i++) byArea.push({ n: 0, list: [] });
    var all = [], topic = { n: 0, list: [] };
    for (i = 0; i < j.cards.length; i++) {
      var c = j.cards[i];
      if (!c || typeof c !== 'object' || c.sold || !ID_RX.test(String(c.id || ''))) continue;
      total++;
      var ai = -1;
      for (var k = 0; k < AREAS.length; k++) if (AREAS[k][1] === c.area) { ai = k; break; }
      if (ai >= 0) byArea[ai].n++;
      var fit = TOPIC && topicFit(c);
      if (fit) topic.n++;
      if (c.ready !== 1 || c.locked || !c.name) continue;
      if (UI === 'en' && JA_RX.test(String(c.name))) continue;   // 英語の名前が返らない物は、英語の帯に使わない
      if (UI === 'zh' && KANA_RX.test(String(c.name))) continue;  // 中国語の帯は英語の答えの名前を使う。仮名の残る名前（英語の名前が返らない物）は使わない
      if (AHEAD && isRun(c)) continue;   // 件数（一覧に並ぶ全部の数）には入れたまま
      var row = { c: c, i: i };
      all.push(row);
      if (ai >= 0) byArea[ai].list.push(row);
      if (fit && topicCard(c)) topic.list.push(row);
    }
    if (!total || !all.length || (TOPIC && !topic.list.length)) return null;   // 話題に合う案件が1件も無ければ、帯を出さない（頭の文字の案内が残る）
    return { total: total, all: all, byArea: byArea, topic: topic };
  }
  // 話題に合う案件か（件数＝見出し・主のボタン・行き先の一覧の件数）。段は口の gs（電力の手続き）だけで決める
  //   jcstar＝高圧・特別高圧で、保証金の支払いまで済んだ段から後ろ（契約申込みの受付は「書類がそろい、保証金の入金を確かめた時点」＝COLUMN 14 の本文）
  //   balancing＝需給調整市場に参加済み（マーケットの入口 /catalog/stage/market と同じ分け方）
  //   tax＝渡し方が完成渡し（マーケットの入口 /catalog/type/completed と同じ分け方＝「両方」は入れない）
  function topicFit(c) {
    if (TOPIC === 'balancing') return stepKey(c) === 'market';
    if (TOPIC === 'tax') return c.saleType === '完成渡し';
    var vk = voltKey(c.voltage), g = c.gs;
    if ((vk !== 'hv' && vk !== 'ehv') || !g || !g.steps || !(g.level >= 0)) return false;
    for (var i = 0; i < g.steps.length; i++) if (g.steps[i] && g.steps[i].key === 'deposit') return g.level >= i;
    return false;
  }
  // 合う案件のうち、カードに出す物。税の帯だけ狭める＝読んだ本文の決まりに合わない物を、3枚の中に出さない:
  //   ・もう動いている蓄電所は出さない（「動いている蓄電所を買う時は、対象外です」＝COLUMN 57-2 の5）
  //   ・運転開始の見込みが TAX_AHEAD か月より手前の物は出さない（受け取りは国の確認の後＝57-5 の2。社内で計画を決めてから確認書まで、COLUMN 45-3 の日程の例で3か月半ほど）
  var TAX_AHEAD = 4;
  function topicCard(c) {
    if (TOPIC !== 'tax') return true;
    var ym = startYm(c);
    return !isRun(c) && !!ym && ym >= ymAhead(TAX_AHEAD);
  }
  // 写真のある物を先に。newest＝新しく売りに出た順（firstSeen の新しい順・同じなら口の並び）、無ければ口の並び（マーケットの一覧の既定の並び）のまま。
  // runFirst（式の頁の全国）は、もう動いている物を先に・その中では実物の写真の物を先に・同じなら口の並び
  function runRank(c) { return (isRun(c) ? 0 : 2) + (c.img === 'cover' ? 0 : 1); }
  function order(rows, newest, runFirst) {
    return rows.slice().sort(function (a, b) {
      var pa = hasPhoto(a.c) ? 0 : 1, pb = hasPhoto(b.c) ? 0 : 1;
      if (pa !== pb) return pa - pb;
      if (newest) {
        var fa = String(a.c.firstSeen || '').slice(0, 10), fb = String(b.c.firstSeen || '').slice(0, 10);
        if (fa !== fb) return fa < fb ? 1 : -1;
      }
      if (runFirst) { var ra = runRank(a.c), rb = runRank(b.c); if (ra !== rb) return ra - rb; }
      return a.i - b.i;
    });
  }
  function top3(rows, newest, runFirst) { return order(rows, newest, runFirst).slice(0, SHOW).map(function (r) { return r.c; }); }
  // もう建っている蓄電所（運転中・完工して受電済み）
  function isBuilt(c) { return isRun(c) || !!(c.codEst && c.codEst.kind === 'received'); }
  // 全国の3枚（頭の説明）: 実物の写真で建っている物2枚（2枚目は日替わり）＋新しく売りに出た物1枚。3枚とも管区を分ける
  function mix3(rows) {
    var fresh = order(rows, true), out = [], ids = {}, areas = {};
    if (!AHEAD) {   // もう動いている物を出さない頁（/column-tax）は、新しい順だけ
      var built = order(rows.filter(function (r) { return r.c.img === 'cover' && isBuilt(r.c); }), false);
      if (built.length) add(built[0]);
      var rest = built.filter(function (r) { return !areas[r.c.area]; });
      if (rest.length) add(rest[Math.floor((Date.now() + 9 * 3600e3) / 86400e3) % rest.length]);   // 日替わり（日本の日付）
    }
    function add(r) { out.push(r.c); ids[r.c.id] = areas[r.c.area] = 1; }
    for (var pass = 0; pass < 2; pass++)   // 1回目＝管区の重ならない物・2回目＝足りない分を、重なりも許して
      for (var k = 0; k < fresh.length && out.length < SHOW; k++) if (!ids[fresh[k].c.id] && (pass || !areas[fresh[k].c.area])) add(fresh[k]);
    return out;
  }

  // ---- 行き先 ----
  function hubHref(ai) {
    var base = MARKET + (DATA_LANG === 'en' ? '/en' : '');
    if (ai < 0) return MARKET + (DATA_LANG === 'en' ? '/en' : '/');
    var slug = AREAS[ai][0];
    return base + (slug === 'hokkaido' ? '/catalog/pref/hokkaido' : '/catalog/area/' + slug);   // 北海道は都道府県の入口（header.js の 7h と同じ）
  }
  var REG_HREF = MARKET + (UI === 'ja' ? '/register' : '/en/register');

  // ---- 見た目（theme.css の .sc の上に、帯の形だけ足す。色の意味はコラムの図と同じ＝選んだ札は図の札と同じ青） ----
  var STYLE =
    '.ear{container:ear/inline-size;margin:40px auto 8px;padding:18px 18px 16px;background:#fff;border:1px solid #DDE3EC;border-radius:14px;box-sizing:border-box;font-family:var(--m-cjk,"Noto Sans JP","Noto Sans SC","Hiragino Sans",sans-serif);color:var(--m-ink,#1F2A48)}' +
    '.ear{width:min(1040px,calc(100% - 32px))}' +
    '.ear-t .ear-h,.ear-h.ear-hl{margin:0 0 6px}' +   // すぐ下に1段の説明（.ear-lead）が付く見出し
    '.ear-lead{margin:0 0 12px!important;font-size:14px;line-height:1.75;color:#4A5568}' +
    '.ear-h{margin:0 0 10px;font-size:1.15rem;font-weight:900;line-height:1.45;color:var(--m-ink,#1F2A48);letter-spacing:.01em}' +
    '.ear-hp{display:inline-block}' +   // 見出しの塊（狭い幅では塊の間で折れる＝言葉の途中で折れない）
    '.ear-hn{font-size:.86em;font-weight:700;color:#5B6676;white-space:nowrap}' +   // 件数の字（札の件数と同じ色）
    '.ear-chips{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 6px;padding:0}' +
    '.ear button.ear-c{min-height:44px;padding:5px 14px;border:2px solid #7EA2EE;border-radius:12px;background:#fff;color:#1D4ED8;box-shadow:0 3px 0 rgba(29,78,216,.16);font-weight:800;font-size:14px;line-height:1.3;font-family:inherit;cursor:pointer;white-space:nowrap}' +
    '.ear button.ear-c span{margin-left:5px;font-weight:600;color:#5B6676}' +
    '.ear button.ear-c[aria-pressed="true"]{background:#1D4ED8;border-color:#1D4ED8;color:#fff}' +
    '.ear button.ear-c[aria-pressed="true"]::before{content:"✓ "}' +
    '.ear button.ear-c[aria-pressed="true"] span{color:#DCE7FD}' +
    '.ear button.ear-c:focus-visible{outline:3px solid #C2560A;outline-offset:2px}' +
    '.ear-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:8px 0 0}' +
    '@container ear (max-width:700px){.ear .sc-spec{grid-template-columns:repeat(2,minmax(0,1fr))}.ear .sc-spec>div:last-child:nth-child(odd){grid-column:1/-1}}' +
    '.ear a{box-shadow:none!important;background:none!important}' +
    '.ear .sc a.sc-lk{border:0!important;text-decoration:none!important}' +
    '.ear .sc-img img{margin:0!important;border:0!important;border-radius:0!important;box-shadow:none!important;max-width:none!important}' +
    '.ear .sc-spec small{display:block;font-size:10.5px;font-weight:700;color:#7A8496!important}' +
    '.ear .sc-name{margin:0!important;padding:0!important;border:0!important}' +
    '.ear .sc-name::before,.ear .sc-name::after{content:none!important}' +
    '.ear-none{margin:6px 0 0!important;padding:14px 16px;border-radius:12px;background:#F4F7FB;font-size:15px;line-height:1.8;color:#1F2A48}' +
    '.ear-none b{font-weight:800}' +
    '.ear-none .ear-chips{margin:8px 0 0}' +
    '.ear-ft{display:flex;flex-wrap:wrap;align-items:center;gap:10px 16px;margin:16px 0 0}' +
    '.ear a.ear-go{display:inline-block;background:var(--m-go,#F97316)!important;color:#fff!important;font-weight:900;font-size:15.5px;line-height:1.4;padding:12px 22px;border-radius:999px;text-decoration:none!important;border:0!important}' +
    '.ear a.ear-go:hover{filter:brightness(.95)}' +
    '.ear a.ear-go:focus-visible{outline:3px solid #1F2A48;outline-offset:2px}' +
    '.ear-reg{margin:0!important;font-size:13.5px;line-height:1.7;color:#4A5568}' +
    '.ear-reg a{color:var(--m-ink,#1F2A48)!important;font-weight:800;text-decoration:underline!important;text-decoration-color:#F59E0B!important;text-decoration-thickness:2px!important;text-underline-offset:3px;border:0!important;white-space:nowrap}' +
    'html[data-mkt-signed] .ear-reg{display:none}' +   // ログイン中の人には「無料の登録で」を出さない
    '.ear-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}' +
    '@media (max-width:640px){' +
      '.ear{padding:14px 12px 14px;border-radius:12px}' +
      '.ear-h{font-size:1.05rem}' +
      '.ear-chips{flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch;padding-bottom:4px;margin-right:-12px;padding-right:12px}' +
      '.ear-none .ear-chips{flex-wrap:wrap;overflow:visible;margin-right:0;padding-right:0}' +
      '.ear-grid{display:flex;overflow-x:auto;gap:12px;padding:2px 2px 10px;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch}' +
      '.ear .sc{flex:0 0 80%;flex-direction:column;scroll-snap-align:start;border-radius:16px}' +
      '.ear .sc-img{flex:none;aspect-ratio:16/9;min-height:0;border-radius:16px 16px 0 0}' +
      '.ear .sc-name{white-space:nowrap;display:block}' +
      '.ear-ft{flex-direction:column;align-items:stretch;gap:8px}' +
      '.ear a.ear-go{display:block;text-align:center}' +
    '}';
  function cssOnce() {
    if (document.getElementById('ear-css')) return;
    var st = document.createElement('style'); st.id = 'ear-css'; st.textContent = STYLE; document.head.appendChild(st);
  }

  // ---- 差す所 ----
  // 読み物の中身が終わった所だけ（見つからなければ出さない＝中身の途中には差さない）
  function spot() {
    if (PAGE === 'flash') {
      var more = document.getElementById('more'), end = more && more.nextElementSibling;
      if (!more || more.tagName !== 'DETAILS') return null;
      return { parent: more.parentNode, before: more.nextSibling, hide: end && end.matches('section.fl-end') ? end : null };
    }
    var au = document.querySelectorAll('div.author-box'), box = au.length ? au[au.length - 1] : null;   // 監修の欄＝本文の箱の最後
    var art = box && box.closest('.article-body');
    if (!box) return null;
    if (!art) art = box;   // 本文の箱の無い頁（中国語の1本）は、監修の欄のすぐ後ろ
    // 本文の箱のすぐ後ろの、終わりの案内の箱（HTML の目印 scix-column-cta の付いた物だけ。「この話題に近い入口」の箱は隠さない）。
    // 隠すのは帯と同じ行き先（マーケットの一覧）の箱だけ＝お問い合わせだけの箱と、民家までの距離で絞る箱（?land=・/column-noise）は、帯に無い中身なので残す（2026-12-24）
    var cta = null, mark = false;
    for (var n = art.nextSibling; n; n = n.nextSibling) {
      if (n.nodeType === 8 && /scix-column-cta/.test(n.nodeValue)) mark = true;
      if (n.nodeType === 1) { if (mark && n.tagName === 'DIV' && n.querySelector('a[href^="' + MARKET + '"]:not([href*="land="])')) cta = n; break; }
    }
    return { parent: art.parentNode, before: art.nextSibling, hide: cta };
  }

  // ---- 最初に選ぶ管区（無ければ -1＝全国）: 住所の印 → 頁の図に出ている管区 → この訪問で前に選んだ管区 → 全国 ----
  function areaOfSlug(v) { for (var i = 0; i < AREAS.length; i++) if (AREAS[i][0] === v) return i; return -1; }
  function pressedOf(list) { for (var i = 0; i < list.length; i++) if (list[i].getAttribute('aria-pressed') === 'true') return i; return -1; }
  // 頁の図に出ている管区。図2（-areas）の管区の札・図（-day＝蓄電所の1日）の管区の札・毎朝の頁の最初の画面の印（data-area）
  function figureArea() {
    if (PAGE === 'col') {
      var ar = document.querySelectorAll('#f56-year button.ar'), dy = document.getElementById('f56-day');
      return ar.length === AREAS.length ? pressedOf(ar) : dy && dy.hasAttribute('data-a') ? parseInt(dy.getAttribute('data-a'), 10) : -1;
    }
    var on = document.querySelector('#fl-top[data-area]') || document.querySelector('.fl-pick button[aria-pressed="true"]');
    return on ? areaOfSlug(on.getAttribute('data-area')) : -1;
  }
  // COLUMN 56 の頁の間で、読み手が自分で選んだ管区（地図・図の札・帯の札・印つきのリンク）を持ち越す。この訪問の間だけ（sessionStorage＝タブを閉じれば消える・端末には残さない）。
  // 毎朝の頁は持ち越さない（頁の住所 ?area= だけで決める＝2026-12-03 中島「誤解しないように」。図がもう住所を読んでいる）
  var KEEP = 'scix-earn-area';
  function recall() { try { return areaOfSlug(window.sessionStorage.getItem(KEEP)); } catch (e) { return -1; } }
  function remember(ai) {
    if (PAGE !== 'col') return;
    try { if (ai >= 0) window.sessionStorage.setItem(KEEP, AREAS[ai][0]); else window.sessionStorage.removeItem(KEEP); } catch (e) { /* 覚えられなくても帯はそのまま */ }
  }
  // 読み手が選んだのでない管区（図の初めの管区・図が後から替わった時）に、カードに出せる案件が1件も無ければ使わない: この訪問で前に自分で選んだ管区 → 無ければ全国（-1）
  function settle(d, i) {
    if (!(i >= 0 && i < AREAS.length)) return -1;
    return d.byArea[i].list.length ? i : recall();
  }
  function initialArea(d) {
    var a = -1;
    if (PAGE === 'col') {   // 住所の印 ?area=<管区>（毎朝の頁の ?area= と同じ書き方。毎朝の頁は図が読むので、下の figureArea で届く）
      var m = String(window.location.search || '').match(/[?&]area=([a-z]{4,8})(?:&|$)/);
      a = m ? areaOfSlug(m[1]) : -1;
      if (a >= 0) remember(a);   // 印つきのリンクで来た管区も、次の頁へ持ち越す
    }
    if (a < 0) a = PAGE === 'col' ? settle(d, figureArea()) : figureArea();   // 毎朝の頁の図は、読み手が選ぶか住所の印がある時だけ管区が付く
    if (a < 0 && PAGE === 'col') a = recall();
    return a;
  }
  // 札の群れの「押されている札」が替わった時に呼ぶ（押下ではなく、図が実際に替わった事を見る＝図の中のどの押し方でも・遅れて替わっても届く）。
  // 同じ札を押されたままに書き直しただけ（月を替えた時など）は呼ばない＝帯の札で選んだ管区を、図の描き直しで戻さない
  function watch(group, fn) {
    if (!group || typeof window.MutationObserver !== 'function') return;
    try {
      new window.MutationObserver(function (ms) {
        for (var i = 0; i < ms.length; i++) {
          var t = ms[i].target;
          if (t && t.tagName === 'BUTTON' && ms[i].oldValue !== 'true' && t.getAttribute('aria-pressed') === 'true') fn(t);
        }
      }).observe(group, { attributes: true, attributeFilter: ['aria-pressed'], attributeOldValue: true, subtree: true });
    } catch (e) { /* 見られなくても帯はそのまま */ }
  }
  // 頁の図で管区を選び直したら、帯も替える（図の台本は替えない・横で聞くだけ）。set(管区, 読み手が自分で選んだか)
  function follow(set) {
    if (PAGE === 'col') {
      var map = document.getElementById('f56-map');
      if (map) {
        map.addEventListener('click', function (e) {
          var t = e.target, g = t && t.closest ? t.closest('svg [data-i]') : null;   // 地図
          // 狭い幅の地図の行（g.nr）は、名前と額の間の空いた所を押すと行に当たらない＝押した高さの行を拾う
          if (!g && t && t.closest && t.closest('svg.c56nsvg')) {
            var rs = map.querySelectorAll('svg.c56nsvg g.nr[data-i]');
            for (var q = 0; q < rs.length && !g; q++) { var rr = rs[q].getBoundingClientRect(); if (e.clientY >= rr.top - 6 && e.clientY <= rr.bottom + 6) g = rs[q]; }
          }
          if (!g || !map.contains(g)) return;
          var i = parseInt(g.getAttribute('data-i'), 10);
          if (i >= 0 && i < AREAS.length) set(i, true);
        });
      }
      var ar = document.querySelectorAll('#f56-year button.ar');
      if (ar.length === AREAS.length) {
        for (var k = 0; k < ar.length; k++) (function (i) { ar[i].addEventListener('click', function () { set(i, true); }); })(k);
      }
      // 図（-day）: 図は月のデータを読み終えてから替わる（?a=・前に選んだ管区で開いた時も、帯より後に替わる事がある）＝図に書いてある管区（data-a）の替わりを見る
      var day = document.getElementById('f56-day');
      if (day && typeof window.MutationObserver === 'function') {
        var was = day.getAttribute('data-a'), picked = false;   // 読み手が板か地図を触った後の替わりだけ、持ち越す管区として覚える
        ['click', 'change'].forEach(function (v) { day.addEventListener(v, function (e) { if (e.target && e.target.closest && e.target.closest('.sim-map [data-i]')) picked = true; }, true); });
        try {
          new window.MutationObserver(function () { var v = day.getAttribute('data-a'), i = parseInt(v, 10); if (v !== was) { was = v; if (i >= 0 && i < AREAS.length) set(i, picked); } }).observe(day, { attributes: true, attributeFilter: ['data-a'] });
        } catch (e) { /* 見られなくても帯はそのまま */ }
      }
      return;
    }
    var pick = function (b) { var v = b.getAttribute('data-area'); if (v === 'all' || areaOfSlug(v) >= 0) set(v === 'all' ? -1 : areaOfSlug(v), true); };
    // 毎朝の頁の最初の画面は、選んでいる管区を箱の印 data-area に書く（地図・「全国」・「くわしく見る」の中のどれで選んでも、ここが替わる）
    var top = document.getElementById('fl-top');
    if (top && typeof window.MutationObserver === 'function') {
      var had = top.getAttribute('data-area');
      try { new window.MutationObserver(function () { var v = top.getAttribute('data-area'); if (v !== had) { had = v; pick(top); } }).observe(top, { attributes: true, attributeFilter: ['data-area'] }); return; } catch (e) { /* 見られない時は、下の札で */ }
    }
    var more = document.querySelectorAll('.fl-pick');   // 最初の画面を作れなかった日の頁
    for (var w = 0; w < more.length; w++) watch(more[w], pick);
  }

  // ---- 帯 ----
  function chipHtml(ai, n, on) {
    var name = ai < 0 ? L.all : AREA_NAME[ai];
    return '<button type="button" class="ear-c" data-a="' + ai + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + esc(name) + '<span>' + n + '</span></button>';
  }
  // 言葉の塊（配列）は、狭い幅では塊の間で折れる（言葉の途中で折れない）。字だけ・塊が1つなら、そのまま
  function chunks(w) {
    if (typeof w === 'string') return esc(w);
    var h = '';
    for (var i = 0; i < w.length; i++) h += w.length > 1 ? '<span class="ear-hp">' + esc(w[i]) + '</span>' : esc(w[i]);
    return h;
  }
  function renderTopic(box, d) {
    var tx = L.topic[TOPIC], cards = top3(d.topic.list, false), mid = '';
    for (var k = 0; k < cards.length; k++) mid += cardHtml(cards[k]);
    // 主のボタンは、見出しの N件の一覧へ（言葉の件数は見出しと同じ数 d.topic.n をそのまま使う）。
    //   balancing＝マーケットの「需給調整市場に参加済み」の入口／jcstar＝マーケットの一覧を「保証金 支払済から後ろ」で絞った住所（?stage=deposit・2026-12-18。前は全国の一覧）
    //   tax＝マーケットの「完成渡し」の入口
    var enp = DATA_LANG === 'en' ? '/en' : '';
    var href = MARKET + (TOPIC === 'balancing' ? enp + '/catalog/stage/market' : TOPIC === 'tax' ? enp + '/catalog/type/completed' : (enp || '/') + '?stage=deposit');
    var go = '<a class="ear-go" target="_top" href="' + esc(href) + '">' + chunks(tx.go(d.topic.n)) + '</a>';
    box.innerHTML = '<div class="ear-h" role="heading" aria-level="2">' + chunks(tx.head(d.topic.n)) + '</div><p class="ear-lead">' + esc(tx.lead) + '</p>' +
      '<div class="sc-grid ear-grid">' + mid + '</div>' +
      '<div class="ear-ft">' + go + '<p class="ear-reg">' + esc(L.reg) + ' <a target="_top" href="' + esc(REG_HREF) + '">' + esc(L.regLink) + '</a></p></div>';
    box.setAttribute('data-topic', TOPIC);
    document.documentElement.setAttribute('data-ear', 'topic-' + TOPIC);   // 確かめ用（試験が読む）
  }
  function render(box, d, ai) {
    if (TOPIC) { renderTopic(box, d); return; }
    var n = ai < 0 ? d.total : d.byArea[ai].n;
    var rows = ai < 0 ? d.all : d.byArea[ai].list;
    var name = ai < 0 ? '' : AREA_NAME[ai];
    var chips = chipHtml(-1, d.total, ai < 0);
    for (var i = 0; i < AREAS.length; i++) chips += chipHtml(i, d.byArea[i].n, ai === i);
    var mid = '', go;
    var same = SAME && ai < 0 ? rows.filter(function (r) { return sameSize(r.c); }) : [];   // 式の頁の全国だけ。3件に満たなければ、ほかの頁と同じ形
    if (same.length < SHOW) same = null;
    var cards = same ? top3(same, false, true) : ai < 0 ? mix3(rows) : top3(rows, false);
    if (cards.length) {
      for (var k = 0; k < cards.length; k++) mid += cardHtml(cards[k]);
      mid = '<div class="sc-grid ear-grid">' + mid + '</div>';
      go = '<a class="ear-go" target="_top" href="' + esc(hubHref(n > 0 ? ai : -1)) + '">' + esc(n > 0 && ai >= 0 ? L.goArea(name, n) : L.goAll(d.total)) + '</a>';
    } else {
      // 件数の無い管区・材料のそろった案件の無い管区: 行き止まりにせず、近くの管区の札と一覧へ。1件も無い管区は、近くの管区の案件をその場でカードにして見せる（2026-12-29）
      var near = '', nrows = [], ncards = '';
      var nb = NEAR[ai] || [];
      for (var q = 0; q < nb.length; q++) if (d.byArea[nb[q]].list.length) { near += chipHtml(nb[q], d.byArea[nb[q]].n, false); if (n < 1) nrows = nrows.concat(d.byArea[nb[q]].list); }
      nrows = top3(nrows, false);
      for (var w = 0; w < nrows.length; w++) ncards += cardHtml(nrows[w]);
      mid = '<div class="ear-none"><b>' + esc(n > 0 ? L.list(name, n) : L.none(name)) + '</b>' + (near ? '<div>' + esc(ncards ? L.nearSale : L.near) + '</div><div class="ear-chips">' + near + '</div>' : '') + '</div>' +
        (ncards ? '<div class="sc-grid ear-grid">' + ncards + '</div>' : '');
      go = '<a class="ear-go" target="_top" href="' + esc(hubHref(n > 0 ? ai : -1)) + '">' + esc(n > 0 ? L.goArea(name, n) : L.goAll(d.total)) + '</a>';
    }
    // 見出し: 「◯◯で、いま売りに出ている蓄電所（N件）」（全国も同じ形・2026-12-29）。N は札・主のボタンと同じ数（一覧に並ぶ全部の数）。0件の管区は件数を書かない（下の文が言う）
    //   日本語・中国語は2つの塊（狭い幅では塊の間で折れる）、英語は1つの塊（空白で折れる）。件数の字は前の言葉から離れない
    var hp = same ? [] : ai < 0 ? L.headAll : L.headArea(name), head = same ? chunks(L.same.head) : '';
    for (var h = 0; h < hp.length; h++) head += '<span class="ear-hp">' + esc(hp[h]) + (h === hp.length - 1 && n > 0 ? '<span class="ear-hn">' + esc(L.headN(n)) + '</span>' : '') + '</span>';
    box.innerHTML = '<div class="ear-h' + (same ? ' ear-hl' : '') + '" role="heading" aria-level="2">' + head + '</div>' +
      (same ? '<p class="ear-lead">' + esc(L.same.lead(isRun(cards[0]))) + '</p>' : '') +
      '<div class="ear-chips" role="group" aria-label="' + esc(L.group) + '">' + chips + '</div>' + mid +
      '<div class="ear-ft">' + go + '<p class="ear-reg">' + esc(L.reg) + ' <a target="_top" href="' + esc(REG_HREF) + '">' + esc(L.regLink) + '</a></p></div>' +
      '<p class="ear-sr" role="status" aria-live="polite">' + esc(L.status(ai < 0 ? L.all : name, n)) + '</p>';
    box.setAttribute('data-area', ai < 0 ? 'all' : AREAS[ai][0]);
    document.documentElement.setAttribute('data-ear', ai < 0 ? 'all' : AREAS[ai][0]);   // 確かめ用（試験が読む）
  }

  function ask() {
    var ctl = typeof AbortController === 'function' ? new AbortController() : null;
    var late = false;
    var timer = setTimeout(function () { late = true; if (ctl) ctl.abort(); }, TIMEOUT_MS);
    var opts = { mode: 'cors', credentials: 'omit', headers: { Accept: 'application/json' } };
    if (ctl) opts.signal = ctl.signal;
    return fetch(MARKET + '/api/open/cards?lang=' + DATA_LANG, opts)
      .then(function (r) { clearTimeout(timer); return r.ok ? r.json() : null; })
      .then(function (j) { return late ? null : digest(j); })
      .catch(function () { clearTimeout(timer); return null; /* 読めなければ何も出さない */ });
  }

  function start() {
    var s = spot();
    if (!s) return;
    ask().then(function (d) {
      if (!d || !s.parent.isConnected) return;   // 読めない・0枚 → 何も出さない（枠も残さない）
      try {
        cssOnce();
        var box = document.createElement('section');
        box.className = TOPIC ? 'ear ear-t' : 'ear';
        box.setAttribute('data-placement', WHERE);
        box.setAttribute('data-nosnippet', '');
        var cur = TOPIC ? -1 : initialArea(d);
        render(box, d, cur);
        box.addEventListener('click', function (e) {
          var b = e.target && e.target.closest ? e.target.closest('button.ear-c') : null;
          if (!b || !box.contains(b)) return;
          var v = parseInt(b.getAttribute('data-a'), 10);
          if (v !== cur && v >= -1 && v < AREAS.length) { cur = v; remember(v); render(box, d, cur); var nb = box.querySelector('button.ear-c[aria-pressed="true"]'); if (nb) nb.focus(); }
        });
        // 写真が読めない（404・限定・巡回の拒否など）ときは、壊れた絵にせず電圧ごとの絵に替える（site-cards.js と同じ）
        box.addEventListener('error', function (e) {
          var t = e.target;
          if (!t || t.tagName !== 'IMG' || !t.classList.contains('ph')) return;
          t.classList.remove('ph'); t.classList.add('art'); t.setAttribute('alt', '');
          t.src = t.getAttribute('data-art') || ART.hv;
        }, true);
        // 差す所が画面より上にあり、ブラウザが位置を保たない（overflow-anchor の無い）ときだけ、伸びた分を送って読んでいる所を動かさない
        var ref = s.before && s.before.nodeType === 1 ? s.before : null;
        var above = false;
        try { above = (ref ? ref.getBoundingClientRect().top : s.parent.getBoundingClientRect().bottom) < 0; } catch (err) { above = false; }
        s.parent.insertBefore(box, s.before || null);
        if (s.hide) s.hide.style.display = 'none';   // 同じ所に焼いてある終わりの案内は、帯を差せた時だけ隠す（主のボタンを1つに）
        var anchorOk = !!(window.CSS && window.CSS.supports && window.CSS.supports('overflow-anchor', 'auto'));
        if (above && !anchorOk) window.scrollBy(0, box.getBoundingClientRect().height);
        if (!TOPIC) follow(function (i, chosen) {
          if (chosen) remember(i); else i = settle(d, i);
          if (i === cur) return;
          cur = i; render(box, d, cur);
        });
      } catch (e) { /* 差せなければ何も出さない */ }
    });
  }

  try { start(); } catch (e) { /* 帯が無くても頁はそのまま */ }
})();
