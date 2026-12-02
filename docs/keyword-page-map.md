# 言葉と受ける頁の表（1語1頁）

2026-11-23 新設。買う・売る・投資の意図の言葉を、どの頁が受けるかを束ごとに1つ決めた表。2026-12-02 に、表示の多い調べる語（情報の語）の束を25足した（下の「調べる」）。コラム末尾の入口・頁の題と説明・内部リンクを直すとき（凍結明けの 2026-12-07 以後）の向き先の正本で、毎週の週報（`scripts/seo/market_side.py` の 12f）がこの表に照らして束ごとの表示・順位・割れを出す。

- **この表は頁を変えない。** 決めるのは「どの言葉をどの頁に受けさせるか」だけ。頁の題・本文・導線を直すのは別の回（同じ頁を14日以内に2度変えない＝`CLAUDE.md` O16-37）
- 書くのは言葉と住所だけ。案件の ID・価格・住所・関係者名・DR2 の文は書かない（O16-19）。数字は Search Console の表示・クリック・順位だけ（`docs/seo-automation.md` の「数字の置き場」）
- 機械版は `scripts/seo/keyword_page_map.json`。表を変えるときは両方を同じ変更で直し、`python3 scripts/seo/selftest_keyword_map.py` を通す（正の頁が実在するか・表と機械版の束がそろっているかを見る）

## 読み方

- **束**: 同じ意図の言葉のまとまり。1つの検索語は、機械版の並びの順に最初に当たった1つの束だけに入る
- **正**: その束の言葉を受ける頁。1束に1つ（管区の束は管区ごとに1つ）
- **副**: 同じ言葉で出てよい頁（調べる記事・申込の頁など）。割れに数えない
- **決め待ち**: dealroom 側の同じ役目の頁。どちらを正にするかを 2026-12-20 に決めるので、それまで割れに数えない
- **割れ**: 正・副・決め待ちの外の頁が、同じ束の語に出ていること。直す対象
- **旧住所**: 301 で移した古い住所（`vercel.json`）。検索結果に古い題が残る間の表示を、割れと分けて数える
- 住所は `www:`（scix.co.jp）と `dealroom:`（dealroom.scix.co.jp）の2つ。`*` は前方一致

## 表（日本語）

実測は Search Console の 2026-08-23〜11-20（90日）。語は匿名の語を落とすので、見えているのは表示のうちの一部だけ（表示0は「語として見えていない」）。

### 買う

| 束（機械版の id） | 言葉の例 | 正 | 副（出てよい頁） | 90日の実際（束の表示・クリック・順位／出ている頁） | 割れと直す向き |
|---|---|---|---|---|---|
| 売り案件の一覧・物件（`buy-list`） | 系統用蓄電池 案件／売り案件／物件／販売中／一覧／買いたい | dealroom:/ | www:/column-buyer-structures | 40・1・37.0／/projects 17・/ 6・/fund 4・/knowledge 4（www /projects の時の数） | 2026-11-25 に www /projects をやめてマーケットの / へ 308（`vercel.json`）。マーケットの入口の題を「系統用蓄電池（蓄電所）の売り案件一覧｜買う・売る｜蓄電所ブリッジ」に（DR2 の枝 seo-20261125）。決め待ちは dealroom:/catalog/*・dealroom:/needs |
| <管区>の売り案件（`area-tokyo` ほか9） | 東京・中部・関西・九州・東北・中国・北海道・北陸・四国 ＋ 案件／売り案件 | dealroom:/catalog/area/<管区> | なし | 東京 15・中部 5・関西 10・九州 1（www /projects-<管区> の時の数） | 2026-11-25 に www /projects-<管区> 9本をやめてマーケットの /catalog/area/<管区> へ 308。マーケットのエリアの頁の説明に「〇〇電力…管内」を足す（DR2 の枝 seo-20261125）。英語の頁は決め待ち |
| 特別高圧の売り案件（`volt-ehv`） | 特別高圧／特高 ＋ 案件／売却／買い | dealroom:/catalog/voltage/extra-high-voltage | www:/transfer | 0（語として見えていない） | www に特別高圧だけの頁は無いので、マーケットの電圧の頁を受け口にする。dealroom の索引が進んでから表示を見る |
| 高圧の売り案件（`volt-hv`） | 高圧 ＋ 案件／売却／買い | dealroom:/catalog/voltage/high-voltage | www:/transfer | 0 | 同上 |
| 権利渡し・完成渡し・開発権（`buy-types`） | 権利渡し／完成渡し／開発権／権利 売買／権利 譲渡 | www:/transfer | www:/column-buyer-structures・www:/column-transfer・www:/column-four-labels・www:/guide-buy-sell | 0 | 取得の形を言う語は /transfer が受ける（題に「権利譲渡・完成渡し・特別高圧」） |
| 買い方・売り方・価格の相場（`price-howto`） | 蓄電所 価格 相場／いくら／買い方／売り方／売買 流れ | www:/guide-buy-sell | www:/column-project-price・www:/column-trading・www:/column-buyer-structures | 1・0・21.0／/column-construction-cost | 調べる語を、買う・売るの入口の頁（柱）で受ける。系統用の「価格 相場」は検索結果に専用の頁が出ない型で、空いている |

### 売る

| 束 | 言葉の例 | 正 | 副 | 90日の実際 | 割れと直す向き |
|---|---|---|---|---|---|
| 案件・権利の売却・売買・仲介（`sell-project`） | 系統用蓄電池 売買／売却／売りたい／買取／仲介／権利 譲渡（用地・土地だけの語は下の `land`） | www:/sourcing | www:/sell-form・www:/guide-buy-sell・www:/column-trading・www:/column-transfer | 277・3・14.0／/sourcing 152・/land 50（旧）・/column-land-buyback 49・/investors 12 | 「系統用蓄電池 買取」に記事（/column-land-buyback）が並んで出る。売る人は /sourcing へ渡す。売買・仲介の語が /sourcing に集まっているので、買う人には /sourcing から /projects へ渡す |
| 売却査定（`sell-form`） | 査定／売却査定 ＋ 蓄電 | www:/sell-form | www:/sourcing | 0 | 申込の口は /sell-form の1つだけ（O16-43）。解説の頁は主ボタンを /sell-form へ向ける |
| 用地・土地・蓄電池の買取（相場）（`land`） | 蓄電池用地 買取／土地 買取／買取相場（「系統用」「蓄電所」「案件」「権利」の付く語は `sell-project`） | www:/column-land-buyback | www:/column-land-lease・www:/column-land-value・www:/column-land-zoning・www:/sourcing | 1,257・83・6.7／/column-land-buyback 875・/land 159（旧）・/column-land-value 84・/column-land-zoning 75 | 当社は土地だけの買取・査定をしない（O16-5）。新しい頁は作らず、買取相場の解説の記事で受け、売る人へは記事の末尾から /sourcing（「回答が出た案件の売却」）へ渡す。旧住所 /land に表示が残っている |

### 投資

| 束 | 言葉の例 | 正 | 副 | 90日の実際 | 割れと直す向き |
|---|---|---|---|---|---|
| 蓄電池ファンド（`fund`） | ファンド／投資信託／出資／GK-TK ＋ 蓄電池 | www:/fund | なし | 631・32・8.6／/fund 571・/investors 60 | /fund（案内と取次ぎ＝O16-14）と /investors が同じ語を分け合っている。ファンドの語は /fund、投資の語は /investors に分ける |
| 蓄電池への投資（`invest`） | 投資／個人投資 ＋ 蓄電池（税制・利回りの語は除く） | www:/investors | www:/column-financing・www:/column-buyer-structures・www:/qa・www:/grid-storage | 251・3・28.0／/investors 115・/fund 86・/grid-storage 14・/knowledge 12 | /fund が「投資」の語に86出ている（割れ）。/fund は noindex にも sitemap 除外にもしない（O16-15） |

### 名前・マーケット

| 束 | 言葉の例 | 正 | 副 | 90日の実際 | 割れと直す向き |
|---|---|---|---|---|---|
| 社名（`brand`） | サイエンスエックス／ScienceX | www:/ | www:/company・www:/en・www:/en/company・www:/zh・www:/zh-company | 2,358・394・7.2／/ 532・/company 517・/partners 257・/grid-storage 244 | 社名に別の語が付いた検索が /partners・/grid-storage などに出る。社名の語はトップが受ける（トップの題は凍結中・中島さんの決め） |
| 蓄電所ブリッジ（`market-name`） | 蓄電所ブリッジ／蓄電所マーケット（2026-12-02 までの名前）／蓄電所市場 | dealroom:/ | dealroom:/how・dealroom:/needs・dealroom:/en | 0 | www の / は社名の頁なので、この語では出さない。マーケットの索引が進んでから表示を見る。2026-12-02 に名前を替えた（前の名前で調べる人も同じ束） |

### 調べる（情報の語）

2026-12-02 に足した。実測は Search Console の 2026-09-01〜11-29（90日）。機械版では買う・売る・投資・名前・管区の束の**後ろ**に並べた＝前からの束に入っていた語の振り分けは変わらない（前は どの束にも入らなかった語だけがここに入る）。正は、今いちばん表示とクリックを取っている頁を基本にした。**入口の頁（/guide-*）は副**（概要から各コラムへ渡す役＝コラムと同じ語で競わせない）。副に置いたので 12f の割れには数えない＝入口の頁が正を食っていないかは「正の表示」の割合で見る。英語・中国語の訳の頁（/en/column-*・/zh-column-*）は同じ記事なので副に置いた。

| 束（機械版の id） | 言葉の例 | 正 | 副（出てよい頁） | 90日の実際（束の表示・クリック・順位／出ている頁） | 割れと直す向き |
|---|---|---|---|---|---|
| JC-STAR（`info-jcstar`） | jcstar／jc-star／jcスター ＋ 義務化・いつから・対象製品・認証・一覧・メーカーの名前、蓄電池 認証 | www:/column-jcstar | /column-jcstar-2027・/column-jcstar-2027-list・/column-jcstar-2027-nationality・/column-jcstar-2027-existing（英中の訳） | 10,984・121・7.1／/column-jcstar-levels 5,866（旧住所）・/column-jcstar 4,864・/column-jcstar-2027-list 82 | 2026-10-30 に /column-jcstar-levels を /column-jcstar へ 301 し、11/15 からは1本に寄った。ただし旧住所が受けていた「jc-star 対象製品」（90日 1,748表示）「jcスター認証」（208表示）は、移した後の 11/16〜29 には /column-jcstar で 25表示と 0表示に減った＝題と説明で「対象製品・認証」を受け直す。取得製品の一覧の語（jcstar 一覧）は副の /column-jcstar-2027-list が受けている |
| 上限価格・一定額（`info-balancing-cap`） | 需給調整市場 上限価格／天井／需給調整市場ガイドライン／一定額 | www:/column-price-cap | 入札の上限の連載5本（/column-bidding-ceiling*）・/guide-balancing-market | 349・5・9.7／/column-bidding-ceiling-law 134・/column-price-cap 85・/column-area-data 64 | 「需給調整市場 上限価格」の半分が /column-area-data（数字の頁）に出ている（割れ）。上限の語は /column-price-cap、ガイドラインの語は副の /column-bidding-ceiling-law |
| 取引実績・約定価格（`info-balancing-results`） | 需給調整市場 取引実績／実績／価格／単価／約定結果／価格 推移、eprx 取引実績 | www:/column-area-data | /research/flash・/research・/research/*（市場ノート）・/guide-balancing-market | 2,210・42・6.0／/column-area-data 1,679・/column-eprx 431・/column-day-ahead 60 | /column-eprx（題に「需給調整市場の取引実績」がある）と /column-day-ahead が出ている（割れ）。/column-eprx の題から取引実績を外し、本文の「取引実績」の語から /column-area-data へ結ぶ |
| EPRX（`info-eprx`） | eprx／eprxとは／電力需給調整力取引所／eprx 需給調整市場／jepx eprx | www:/column-eprx | /guide-balancing-market（英中も）・/en/column-eprx・/zh-column-eprx | 7,028・62・3.4／/column-eprx 6,331・/column-area-data 281・/zh-column-eprx 218・/guide-balancing-market 101 | 「eprx」は公式（eprx.or.jp）を探す語で、検索結果の1位は公式（2026-12-02 に見た）。/column-area-data が「eprx 需給調整市場」などに出ている（割れ）。入口の頁は題の頭が「EPRX（電力需給調整力取引所）と…」で、11/2〜29 に「eprx」で67表示＝入口の頁の題から EPRX を外す |
| 募集量・応札・飽和（`info-balancing-volume`） | 需給調整市場 募集量／応札／飽和／不足率 | www:/column-balancing-saturation-volume | 飽和の連載・需給調整市場の数字の連載（/column-balancing-stats*）・/guide-balancing-market | 102・11・4.2／/column-balancing-saturation-volume 78・/column-area-data 13 | 小さい。割れは /column-area-data |
| 前日取引化（`info-day-ahead`） | 需給調整市場 前日取引化／週間商品／前日市場 | www:/column-day-ahead | /column-balancing-market・/guide-balancing-market | 27・3・3.7／/column-day-ahead 25 | 語として見える表示は少ない。/column-day-ahead は逆に「需給調整市場 取引実績」に60表示（`info-balancing-results` の割れ）＝題で前日取引化の頁と分かるようにする |
| JEPX・エリアプライス（`info-jepx`） | jepx／卸電力／卸電気／エリアプライス／スポット市場 | www:/research/flash | /research・/research/*・/column-revenue・/column-eprx・/guide-revenue-cost | 78・0・11.6／/report/area/tokyo 28・/column-eprx 15・/report/area/kyushu 10 | 正は市場ノートの毎朝の頁（案内の主の住所＝O16-71）。/report/* は /research/* へ移した旧住所だが、移し方が型（`/report/:path*`）なので 12f は割れに数える |
| 需給調整市場とは（`info-balancing-market`） | 需給調整市場／需給調整市場とは／商品／複合商品／一次調整力／一次オフライン／応動 | www:/column-balancing-market | /guide-balancing-market（英中も）・/grid-storage・/glossary・英中の訳 | 2,587・103・11.3／/column-balancing-market 1,940・/column-eprx 244・/column-area-data 97・/grid-storage 66 | 頭の語「需給調整市場」は 10位台で、/column-eprx にも割れている。/column-eprx・/column-area-data の本文の「需給調整市場」から /column-balancing-market へ結ぶ。「神経調節市場」は需給調整市場の機械の訳 |
| 容量市場（`info-capacity`） | 容量市場 約定価格／約定価格 推移／メインオークション／単価／上限価格 | www:/column-capacity-market | /column-auction・/guide-capacity-lda・/grid-storage・英中の訳 | 1,101・16・8.7／/column-capacity-market 948・/column-revenue 46・/column-auction 24 | 割れは /column-revenue（収益の頁）。「容量市場 約定価格」は 6位で 249表示・2クリック＝題の頭を約定価格と推移に |
| 長期脱炭素電源オークション（`info-lda`） | ldaとは／lda／ltda 長期脱炭素／長期脱炭素電源オークションとは | www:/column-lda | /column-auction・/guide-capacity-lda・英中の訳 | 612・3・12.8／/column-lda 586・/column-auction 10 | 割れはほぼ無い。「ldaとは」8位・「長期脱炭素電源オークションとは」20位で、クリックが無い＝題の頭を「LDAとは・長期脱炭素電源オークションとは」に。落札案件の売却の語は束にしない（O16-13） |
| トーリング（`info-tolling`） | トーリング／トーリング契約／トーリング契約とは／トーリングとは | www:/column-long-term-contract | /guide-capacity-lda・英中の訳 | 1,353・24・5.4／/column-long-term-contract 1,298・/guide-capacity-lda 52 | 入口の頁 /guide-capacity-lda の題に「トーリング契約とは」があり、11/23 の公開の後に出始めた（11/2〜29 に「トーリング契約とは」21表示）。入口の頁の題からトーリングを外す |
| マーチャント（`info-merchant`） | マーチャントとは／フルマーチャント／merchant 意味／マーチャントリスク | www:/column-merchant | /glossary・/guide-capacity-lda・英中の訳 | 1,476・38・2.1／/column-merchant 1,437・/glossary 35 | 割れは無い。「マーチャントとは」（629表示・2.6位・0クリック）「merchant 意味」（140表示・2.0位・0クリック）は辞書の意味（商人・加盟店）を探す語で、検索結果の上位は辞書の頁（2026-12-02 に見た）＝題を寄せない。フルマーチャントの語は1位で取れている |
| 騒音・トラブル（`info-noise`） | 系統用蓄電池 騒音／蓄電所 トラブル／蓄電池 音 うるさい | www:/column-noise | /guide-siting-risk | 1,944・193・3.1／/column-noise 1,926・/guide-siting-risk 17 | 割れは無い。入口の頁の題の頭（「系統用蓄電池の騒音・トラブルと…」）は同じ語＝入口の頁の題を「全体の入口」の言い方に |
| 低圧（`info-low-voltage`） | 低圧系統用蓄電池／低圧蓄電池／低圧蓄電所 | www:/column-low-voltage | なし | 1,033・39・7.6／/column-low-voltage 1,026 | 割れは無い |
| 税と補助金（`info-tax`） | 系統用蓄電池 即時償却／一括償却／減価償却／節税／投資促進税制／補助金 | www:/column-tax | /column-investment-tax（柱）・/column-investment-tax-law・-practice・-schedule・/column-subsidies | 1,538・152・6.2／/column-tax 1,346・/column-investment-tax-practice 66・/column-investment-tax 47 | 割れはほぼ無い（/knowledge・/qa が数表示） |
| 土地と法の規制（`info-zoning`） | 系統用蓄電池 市街化調整区域／用途地域／農地／開発許可／電気事業法／規制 | www:/column-land-zoning | /column-four-labels・/guide-siting-risk | 473・50・6.6／/column-land-zoning 363・/column-four-labels 83・/column-noise 12 | 用地・土地の語（蓄電池用地 市街化調整区域）は先に `land` に入る。電気事業法・規制の語は副の /column-four-labels |
| 系統連系の費用（`info-grid`） | 系統連系費用／工事費負担金 | www:/column-grid | /column-grid-rules・/column-construction-cost・/column-study-reply | 90・0・5.3／/column-grid 80 | 割れは無い。5位で0クリック |
| 接続検討・要否確認（`info-study`） | 要否確認とは／接続検討要否確認／接続検討回答書／ノンファーム型接続 | www:/column-equipment | /column-study-reply（柱）と続き3本・/column-grid-rules・/column-nonfirm | 564・0・7.6／/column-equipment 419・/column-nonfirm 102・/column-grid-rules 20 | 割れは無い。要否確認の語（5〜9位・0クリック）は /column-equipment の題の頭にある＝説明の直しは別の回 |
| 価格・建設費（`info-construction-cost`） | 系統用蓄電池 価格／建設費／費用／コスト（相場・買取・土地の語は除く） | www:/column-construction-cost | /guide-revenue-cost・/column-biz・/column-project-price | 121・0・16.2／/column-construction-cost 96・/qa 20 | 「価格 相場」は先に `price-howto` に入る。入口の頁 /guide-revenue-cost の題の頭（「系統用蓄電池の収益と価格」）は同じ語＝入口の頁の題を「全体の入口」の言い方に |
| 収益（`info-revenue`） | 蓄電池 収益／収入／レベニュースタッキング／アービトラージ | www:/column-revenue | /guide-revenue-cost・/column-regional-revenue・/column-cashflow・/column-biz・/grid-storage | 279・1・14.4／/column-revenue 173・/grid-storage 45・/guide-revenue-cost 17 | 割れは /qa。英語の語（revenue stack）は英語の頁が受ける＝この束（日本語）に入れない |
| 開発・置き換え（`info-development`） | 蓄電池 開発／蓄電所 置き換え／交換／改造 | www:/column-development | /column-om・/column-equipment | 403・2・8.7／/column-development 350・/column-om 46 | 割れは無い。「蓄電所 置き換え・交換・改造」は 9〜10位で0クリック |
| 保険・O&M（`info-insurance`） | 蓄電池 保険／蓄電所 保守 | www:/column-bess-insurance | /column-om・/guide-siting-risk | 94・1・5.4／/column-bess-insurance 94 | 割れは無い |
| アグリゲーター（`info-aggregator`） | アグリゲーター 手数料／アグリゲーター | www:/column-aggregator-fee | アグリゲーターの連載6本（/column-aggregators*） | 275・2・18.5／/column-aggregator-fee 221・/column-aggregators 34 | 割れはほぼ無い |
| 電力の契約（`info-contracts`） | 揚水特措／蓄電池特措／託送供給承諾待ち／発電量調整供給契約 | www:/column-contracts | /column-contract-flow | 212・3・9.7／/column-contracts 131・/column-contract-flow 74 | 割れはほぼ無い |
| 系統用蓄電池とは（`info-basics`） | 系統用蓄電池 仕組み／デメリット／メリット／市場規模／とは | www:/grid-storage | /qa・/knowledge・/column-somosomo*（そもそもの連載）・/column-biz | 304・2・22.7／/qa 97・/grid-storage 93・/column-noise 48・/knowledge 46 | 頭の語は 20位台で弱い。/column-noise が「デメリット」に出ている（割れ） |

## 表（英語・中国語）

| 束 | 言葉の例 | 正 | 副 | 90日の実際 | 割れと直す向き |
|---|---|---|---|---|---|
| 英語・売り案件・取得（`en-list`） | japan bess for sale／projects／marketplace／acquisition／development rights | dealroom:/en | www:/en・www:/en/column-buyer-structures | 0 | 2026-11-25 に www /en/projects をやめてマーケットの /en へ 308。決め待ちは dealroom:/en/* |
| 英語・買い方売り方（`en-howto`） | how to sell／buy a bess project | www:/en/guide-buy-sell | www:/en/column-trading・www:/en/column-transfer・www:/en/column-buyer-structures | 3・0・63.7／/en/market-entry-guide 3 | 売る・買うのやり方の語は /en/guide-buy-sell へ（今は /en/market-entry-guide に出ている） |
| 英語・日本の市場を調べる（`en-market`） | japan battery storage market／investment／entry | www:/en/market-entry-guide | www:/en/knowledge・www:/en/column-revenue・www:/en/primer・www:/en/market-data・www:/en/research/flash・www:/en/qa・www:/en/guide-japan-bess-market | 702・1・47.9／/en/column-revenue 586・/en/market-entry-guide 85 | 調べる語。買う・売るへは記事と市場データの末尾の入口で渡す（12/07 以後）。/en/guide-japan-bess-market（2026-11-23 新設・市場の全体像の入口）は副。正を入れ替えるかは週報 12f の表示で決める |
| 中国語（`zh-list`） | 储能 項目／买卖／出售／收购、电网侧 项目 | www:/zh | www:/zh-guide-buy-sell・www:/zh-qa・www:/zh-knowledge | 2 | 語として見える表示がほぼ無い。中国語の売買の頁は /zh と /zh-guide-buy-sell の2つ |

## 2026-12-20 に決めること

- **地域の一覧・売り案件の一覧の重なり**は、2026-11-25 に www の /projects・/projects-<管区>・/en/projects をやめてマーケットへ 308 にしたので無くなった（受ける頁はマーケット）。12/20 は、週報 12f で管区の束と `buy-list`・`en-list` の表示が dealroom に移ったか（www の旧住所の表示が減ったか）を見る
- 英語の入口の頁（dealroom:/en/catalog/area/*）を正に上げるかも同じ日に、表示の数で決める

## 旧住所

`vercel.json` で恒久の 301 にした旧住所（例: /land → /sourcing、/bss → /transfer、/sell → /sourcing）は、検索結果に古い題が残る間、表示が付く。週報 12f は「旧住所」の列に分けて数える。表示が続く旧住所は、移し先の頁の題と説明が旧い題の言葉を引き継いでいるかを確かめる（頁の直しは別の回）。

## 週報での見方（12f）

毎週のブリーフ（`weekly/<日付>/brief.md`）の 12f が、直近28日で束ごとに次を出す。

- 表示・クリック・順位（束の語に出た全部の頁の合計）
- 正の頁の表示の割合
- 割れた語／束の語の数・割れの頁（表示の多い順に3つ）・旧住所に残る表示・前28日の表示
- 表示0の束（束の名前だけ1行）
- **表に入らない買う・売るの語**（どの束にも当たらなかった語の上位8）。出たら、束の語（機械版の `any`）に足すか、束を足す

12/20 の決めと、12/07 以後のコラム末尾の入口の作り直し（柱1・選ぶ頁1・地域が分かれば市場リサーチ1）は、この表の「正」を向き先にする。記事 → 一覧への流れは `market_click` と `?src=col-<記事>`（11/21 から計測）が2週間たまってから見る。

## 直し方

1. 束・正・副を変えるときは `scripts/seo/keyword_page_map.json` とこの表を同じ変更で直す（束の `id` は表の見出しの括弧と同じ）
2. 住所は実在する頁だけ（`selftest_keyword_map.py` が www の頁の実在を見る）。dealroom の住所は実在を機械で見ないので、マーケットの公開の頁の一覧（sitemap）で確かめる
3. 調べる語の束（`info-*`）は機械版の最後に並べる（前からの束の語を取らない）。調べる語の束どうしでは、狭い束（上限価格・取引実績・EPRX など）を広い束（需給調整市場とは）より前に置く
4. 並びを変えると、同じ語が別の束に入る。変える前後で `python3 scripts/seo/selftest_keyword_map.py` を通し、週報の 12f の割れが急に動かないかを見る
