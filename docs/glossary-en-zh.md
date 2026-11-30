# 英語・中国語の頁の用語の対応表（docs/glossary-en-zh.md）

英語（`en/`）と中国語（`zh-*.html`・`zh.html`）の頁を訳す・直すときの正。日本語の頁が原文で、訳はその今の版に合わせる。
英語の呼び方は、公的な機関（OCCTO・EPRX・JEPX・経済産業省／資源エネルギー庁・一般送配電事業者の英語の頁）で確かめた物を先にし、確かめられなかった物は「公的な英語名は未確認」と書いた。

## 訳の決まり

1. **日本語に無い主張・助言・会社名・利回り・実績・日付・数を足さない。** 段を足すのは、日本語にあって訳に無い段だけ。
2. **警告を安心の言い方に変えない。** 日本語が「つまずく」「未確定」「座礁資産になりうる」と言う所は、訳でも同じ向きで言う。
3. **数は日本語の表示どおり。** 桁（5,000万円＝¥50 million、数億〜数十億円＝several hundred million to several billion yen、兆＝trillion／万亿）、「未満」と「以下」、「超」と「以上」を取り違えない。
   - 未満 → EN: below / less than ／ ZH: 不足・低于
   - 以下 → EN: or less / or below / up to ／ ZH: 以下
   - 超 → EN: more than / over / exceeding ／ ZH: 超过
   - 以上 → EN: or more / at least ／ ZH: 以上
4. **会社の説明は日本語と同じにする。** 当社は系統用蓄電池の案件の売買を行う会社（売り手からは買い取るか買い手に紹介し、買い手には販売する）で、建設は請け負わず、運用（operate）もしない。買い手に出すのは接続検討の回答が出た案件。言い方は読む人の側から（CLAUDE.md の O16-10）: 買い手には EN: for sale / sell ／ ZH: 在售・销售、売り手には EN: buy / acquire ／ ZH: 收购、会社そのものは EN: buys and sells ／ ZH: 买卖。EN の resell・buy and resell、ZH の 买断后转售・采购并出售 は使わない。
5. 英語・中国語の頁に証券化（GK-TK）の話を新しく足さない（今ある文は日本語に合わせる）。
6. 中国語は簡体字・中国大陆の業界の言い方で書き、日本の制度名は頁の本文の初出に「中文（日本語の原語）」の形で原語を添える（title・description には添えない）。日本語の漢字をそのまま流用しない（下の「使わない語」）。

## 対応表

| 日本語 | 英語 | 英語の根拠 | 中国語 |
|---|---|---|---|
| 長期脱炭素電源オークション | Long-Term Decarbonized Power Source Auction (LDA) | 経済産業省の英語資料は "long-term decarbonized power source auction"（OCCTO の英語の頁は "long-term decarbonized capacity auction"）。略称 LDA はこのサイトの呼び方（公的な略称は未確認） | 长期脱碳电源拍卖（長期脱炭素電源オークション，LDA） |
| 容量市場 | capacity market | OCCTO の英語の頁 | 容量市场 |
| 需給調整市場 | balancing market（初出は supply and demand balancing market） | EPRX の英語の頁 "supply and demand balancing market" | 辅助服务市场（需給調整市場） |
| 電力需給調整力取引所（EPRX） | Electric Power Reserve Exchange (EPRX) | EPRX の英語の頁（about） | 电力供需调整力交易所（EPRX） |
| 一次調整力 | Primary Reserve (FCR) | EPRX の英語名は "Primary balancing capacity"（FCR）。このサイトは Reserve の呼び方にそろえ、初出に略号を添える | 一次调频（一次調整力，FCR） |
| 二次調整力① | Secondary Reserve 1 (S-FRR) | EPRX "Secondary balancing capacity (1)" | 二次调频①（二次調整力①） |
| 二次調整力② | Secondary Reserve 2 (FRR) | EPRX "Secondary balancing capacity (2)" | 二次调频②（二次調整力②） |
| 三次調整力① | Tertiary Reserve 1 (RR) | EPRX "Tertiary balancing capacity (1)" | 三次备用①（三次調整力①） |
| 三次調整力② | Tertiary Reserve 2 (RR-FIT) | EPRX "Tertiary balancing capacity (2)" | 三次备用②（三次調整力②） |
| 複合商品 | combined product | 公的な英語名は未確認 | 复合产品 |
| オフライン枠 | offline category (a category inside Primary Reserve; its volume is part of the Primary Reserve total) | 公的な英語名は未確認 | 离线类别（オフライン枠。一次调频总量的一部分） |
| 調達（需給調整市場で調整力を買うこと） | procurement | — | 采购（「调度」は給電指令の意味なので使わない） |
| 落札率 | award rate | — | 中标率 |
| 第N回（入札・会合） | Round N（会合は the Nth meeting） | — | 第N次 |
| 日本卸電力取引所（JEPX） | Japan Electric Power Exchange (JEPX) | JEPX | 日本电力交易所（JEPX） |
| 電力広域的運営推進機関（OCCTO） | Organization for Cross-regional Coordination of Transmission Operators, Japan (OCCTO) | OCCTO の英語の事業計画 | 电力广域运营推进机构（OCCTO） |
| 資源エネルギー庁 | Agency for Natural Resources and Energy (ANRE) | — | 资源能源厅 |
| 一般送配電事業者 | general transmission and distribution company（略して T&D company。TSO は略号として可） | OCCTO "general transmission and distribution companies" | 一般输配电企业（一般送配電事業者） |
| 事業者・申込者（接続を申し込む側） | developer / applicant（送配電と同じ operator を使わない） | — | 开发企业／申请人 |
| 接続検討 | connection study（OCCTO の規程では interconnection study） | OCCTO Operational Rules "interconnection study" | 接入系统研究（接続検討） |
| 接続検討の回答（回答書） | connection study response | — | 接入系统研究答复 |
| 系統連系・連系 | grid connection / interconnection | — | 并网 |
| 系統（電力系統） | grid | — | 电网 |
| 系統用蓄電池 | grid-scale battery storage (grid-scale BESS) | 公的な英語名は未確認 | 电网侧储能（系統用蓄電池） |
| 工事費負担金 | construction cost contribution | 公的な英語名は未確認 | 并网工程费分摊（工事費負担金） |
| 特別高圧 | extra-high voltage (EHV) | 一般送配電事業者（東京電力）の英語の頁 "extra-high-voltage (EHV)" | 特别高压（日本的电压分类，非中国 800kV 级的 UHV） |
| 高圧 | high voltage (HV) | 同上 | 高压（日本的电压分类） |
| 低圧 | low voltage (LV) | 同上 | 低压 |
| 名義変更（申込者の地位を買主へ移す） | transfer of applicant status (assignment of contractual status) | — | 申请人地位转让（名義変更） |
| 権利渡し／完成渡し | sale of development rights / sale on completion | — | 权利转让／竣工后转让 |
| 蓄電所マーケット | Chikudensho Market（初出は our marketplace for grid-scale BESS projects を添える） | 当社のサービス名 | 蓄电所市场（Chikudensho Market） |
| 管区・エリア「中国」 | Chugoku | — | 中国地区（日本本州西部） |
| 1兆8,506億円 | ¥1.8506 trillion（表示どおり。丸めない） | — | 1.8506万亿日元 |
| 待機（調整力＝ΔkW を控えておくこと） | standby | — | 待命 |
| 買う量（募集量） | volume sought（初出に procurement volume） | — | 采购量（正式名称为募集量） |
| 札／通る（入札／落札・約定の言い換え） | bid／accepted（初出に awarded or cleared） | — | 报价／中标 |
| 通った割合（落札率の言い換え） | share accepted（award rate） | — | 中标比例 |
| 買い切れなかったコマ／買い切れたコマ | slot not fully bought（"short slot"）／fully bought slot | — | 未买足的时段／已买足的时段 |
| 札が買う量より少ない | bids below the volume sought | — | 报价少于采购量 |
| 応札倍率（札 ÷ 買う量） | bids ÷ volume sought（bid ratio） | — | 投标倍率 |
| 席（一次調整力のオフライン枠） | seats（the offline category within Primary Reserve。上の「オフライン枠」の行に合わせる） | — | 座位（一次调频内的离线类别） |
| 席の数（枠の大きさ） | number of seats | — | 座位数（额度的大小） |
| 席がいっぱい | seats full | — | 座位已满 |
| 要る量（調整力必要量） | required volume | — | 所需量 |
| ふだんのゆれに備える分（1σ） | cover against ordinary fluctuations, up to one width of the fluctuation (1σ) | — | 应对日常波动的部分（1个波动幅度，1σ） |
| 随意契約 | negotiated contract | — | 随意合同 |
| 余力（市場の外で確保する電源の余力） | spare capacity | — | 余力 |
| 連系線 | interconnector | — | 联络线 |
| 範囲（調達の範囲：東・西） | region（East = Tohoku, Tokyo; West = Chubu to Kyushu） | — | 采购范围 |
| エリア | area | — | 分区 |
| 揚水 | pumped hydro | — | 抽水蓄能 |
| 火力 | thermal | — | 火电 |
| 売り手（需給調整市場で札を入れる側） | bidders | — | 卖方 |
| 広域予備率 | cross-regional reserve margin（毎朝の頁の図の名前を名指しする所だけ、その頁の字の wide-area reserve margin） | — | 广域备用率 |
| 速報・月報（当社の市場レポート） | Daily Flash・monthly report (Battery Storage Market Notes) | このサイトの呼び方（`/en/research`） | 速报・月报（蓄电所市场笔记） |
| 速報の節「見通し・材料・当たり具合」 | Outlook・Inputs・How accurate | 速報の頁の節の名前 | 展望・影响因素・命中情况 |
| 需給調整市場検討小委員会 | Balancing Market Subcommittee | 公的な英語名は未確認 | 辅助服务市场研讨小委员会 |
| 制度検討作業部会 | System Review Working Group | 公的な英語名は未確認 | 制度研讨工作部会 |
| 電力安定供給ワーキンググループ（電力安定供給WG） | Stable Power Supply Working Group | 公的な英語名は未確認 | 电力稳定供应工作组 |
| 需給調整市場ガイドライン | Balancing Market Guideline | 公的な英語名は未確認 | 辅助服务市场指南（需給調整市場ガイドライン） |
| 型（海外の研究や公表資料から取り出した「こういう時は、こうなる」） | pattern | — | 模式（型） |
| 当てて確かめる（海外の研究を日本のデータに） | test against（tested against Japan's data）。「使っている」と読める訳にしない | — | 拿来对照、验证 |
| 判定: 当たり（日本側の予想）／半分／当たらない／試せない | Held (Japan-side prediction)／Partly／Did not hold／Could not be tested | — | 命中（日本侧的预测）／部分命中／未命中／无法检验 |
| 海外で分かっていた事／日本で試した結果 | what was found abroad／result of testing in Japan | — | 海外已知的情况／在日本检验的结果 |
| 残りの需要（使う量 − 風力・太陽光） | residual demand | — | 剩余需求 |
| いちばん高い落札 | highest accepted bid | — | 最高中标价格 |
| 学術誌の論文／大学・研究機関の作業論文／国際会議の論文／未公刊の論文 | journal article／university・research institute working paper／international conference paper／unpublished paper | — | 学术期刊论文／大学・研究机构的工作论文／国际会议论文／未正式发表的论文 |
| 要旨の文 | the wording of the paper's abstract | — | 论文摘要的原句 |
| 政府の答弁 | government answer | — | 政府的答复 |
| 市場監視人 | market monitor | — | 市场监测机构 |
| 運用者（系統運用者）／規制機関 | system operator／regulator | — | 运营者／监管机构 |
| 需要曲線（量が増えるほど払う値段を下げる買い方） | demand curve | — | 需求曲线 |
| 当社の読み（推定） | our reading (an estimate) | — | 本公司的解读（推测） |
| 概数（図から読んだおよその値） | approximate value (read from a chart) | — | 概数（从图中读取的大致数值） |
| 過去の試し（速報の見通しの幅の決め方） | past tests | 速報の頁の言い方 | 过去的检验 |
| 速報の節「これからの予定と、見通しの材料」 | Upcoming schedule and inputs to the outlook | 速報の頁の節の名前 | 今后的日程与展望的材料 |
| 遠い物（待機の市場の外にある物。COLUMN 54-6） | distant things（初出に things outside the market） | — | 远处的事物 |
| 「えっ」と思う結びつき／結びつき① | surprising connections／Connection ① | — | 意想不到的关联／关联① |
| 判定（54-6）: 決まりで届く／届いた／半分／届かない／推定を含む | By rule／Reached／Partly／Not detected（no effect とは訳さない＝偶然と見分けられない、の意味）／Includes an estimate | — | 按规则传到／传到了／一半／未传到（「没有影响」とは訳さない）／含推定 |
| 買えた割合（買えた量 ÷ 買う量。「通った割合」とは別の物） | share bought（volume bought ÷ volume sought） | — | 买到的比例 |
| 売りの量／売り手の出せる量 | volume of bids／the volume bidders can offer | — | 报价量／卖方能提供的量 |
| 電気の余裕が小さいコマ（広域予備率が10%未満） | slots where the power supply margin is small | — | 电力余裕小的时段 |
| 見分けられる最小の大きさ／偶然と見分けられない | the smallest effect that could be told apart／cannot be told apart from chance | — | 能够分辨的最小幅度／无法与偶然区分开 |
| ばらつき1つ分（1標準偏差） | per one standard deviation | — | 每1个标准差 |
| 発電所の出入り | plant outages and returns | — | 电厂的停运与恢复 |
| 空模様 | the sky | — | 天空状况 |
| 休みの日／休みの夜 | days off（初出に weekends and public holidays）／holiday nights | — | 休息日／节假日的夜晚 |
| 関係ないはずの物（月の満ち欠け・六曜・乱数・金の値段） | things that should have no link | — | 本应无关的东西 |
| 卸の写し | a copy of wholesale | — | 批发电价的翻版 |
| 表（必要量の表） | the required-volume table（毎朝の頁の字は requirement table） | — | 所需量的表 |
| 発電情報公開システム（HJKS） | JEPX power generation information system (HJKS) | 毎朝の頁の出典の書き方 | 发电信息公开系统（HJKS） |
| 天気の種類: 快晴／晴れ時々曇り／曇り時々晴れ／曇り後雨 | Clear／Mostly sunny／Mostly cloudy／Cloudy, then rain | — | 大晴天（快晴）／晴间阴／阴间晴／阴转雨 |
| 管区（送配電の会社ごとの区域。エリアと同じ物。COLUMN 54-7） | area | — | 分区 |
| 管区ごとの値段の訳／3つの段（買う量・売りの札・値段の決まり方） | why prices differ by area／three stages（the volume sought, the bids, how the price is set） | — | 各分区价格的原因／3个环节 |
| 確かさ（54-7）: 確か／おそらく／分からない | Confirmed／Likely／Unknown（「とみられます」＝appears to・it appears that。言い切らない） | — | 确定／很可能／不清楚（「とみられます」＝据推测） |
| 送配電（一般送配電事業者。待機の買い手） | grid company（初出に general transmission and distribution company） | — | 输配电企业 |
| 値付け（札に値段を付ける事） | pricing（how bids are priced） | — | 定价 |
| 契約の揚水（送配電が、市場を通さずに契約で押さえている揚水） | pumped storage under contract | — | 签约抽水蓄能 |
| 差し引き（表から、契約の揚水の分を引く事） | subtraction | — | 扣除 |
| 表どおりに買う（表の量を全部、市場で買う） | buys as the table says | — | 按表购买 |
| 席に出る札／席でない札（一次の札のうち、席に出ない札） | seat bids／non-seat bids | — | 进入座位的报价／非座位报价 |
| 小口の札／大きな札 | small bids／large bids | — | 小额报价／大额报价 |
| 削減係数（三次②の買う量を決める時に、表に掛ける係数） | reduction factor | 取引所の表の列の名前（ReductionFactor） | 削减系数 |
| 北本（北海道と本州の連系線） | Hokkaido–Honshu link | 公的な英語名は未確認 | 北本联络线 |
| 管区の値段＝その管区に在る電源の札が通った値段（送配電が払った値段ではない） | the price at which bids from power sources in that area were accepted（not the price paid by that area's grid company） | — | 位于该分区的电源的报价中标的价格（并不是该分区的输配电企业支付的价格） |
| 買う側の平均（送配電が買った札の平均） | buying-side average | — | 买方一侧的平均 |
| 跳ねた日（値段が跳ねた日） | spike days | — | 价格跳涨的日子 |
| 持ち主にとっては（入口の頁の、要点ごとの読み方の手引き。助言にしない） | For owners | — | 对业主而言 |
| 出来事（買う量や売りの札を動かす、日付の在る事。揚水の停止・表の替わり・天気・休みの日など） | events | — | 事件 |
| 式で説明できた割合（同じ月の中の日々の上がり下がりのうち。動きの大きさで数える。当たった回数ではない） | the share … that the formula could explain | — | 公式能够解释的比例 |
| 当たり2（どちらも、日本の決まりと資料から立てた予想） | 2 held (both were predictions made from Japan's rules and documents) | 54-5 の「日本側の予想」と同じ物（54-5:「当たり」の2つは、日本の決まりと資料から立てた予想の当たり） | 命中2（都是根据日本的规则与资料提出的预测） |
| 全面的に書き直しました（頁の頭の注） | This page was fully rewritten on … | — | 本页已于…全面改写 |

## 中国語で使わない語（日本語の漢字の流用・誤訳）

| 使わない | 使う |
|---|---|
| 接续（接続） | 接入 |
| 接续研讨・接续检讨・接続検讨・接入检讨 | 接入系统研究 |
| 接续供给（接続供給） | 输配电服务 |
| 业者・事业者 | 企业（発電事業者＝发电企业、小売電気事業者＝售电企业） |
| 特高压（中国では 800kV 以上の UHV） | 特别高压 |
| 未满 | 不足・低于 |
| 检讨 | 研究・评估 |
| 调度（調達の意味で） | 采购 |
| 实绩 | 实际数据・结果・业绩 |
| 工程费负担金・工程负担金・并网分摊金 | 并网工程费分摊 |
| 需给调整市场・供需调节市场 | 辅助服务市场 |
| 电力辅助服务交易所 | 电力供需调整力交易所 |
| 第N回 | 第N次 |

## 英語で使わない語

| 使わない | 使う |
|---|---|
| Long-Duration (Decarbonized) Auction・Long-term Decarbonization Auction などの揺れ | Long-Term Decarbonized Power Source Auction (LDA) |
| connection review | connection study |
| special-high voltage | extra-high voltage (EHV) |
| Electric Power Reserve eXchange | Electric Power Reserve Exchange |
| operators（申込者を指すとき） | developers / applicants |
| connection charges（工事費負担金を指すとき） | construction cost contribution |
| Name Change Application | transfer of applicant status |
