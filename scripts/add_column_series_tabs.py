#!/usr/bin/env python3
"""連載のコラム（複数の頁で1本を作っているナレッジ）の頁の上に、COLUMN 56 と同じ「頁を選ぶタブ」を置く（日本語・英語・中国語）。

2026-12-18 中島「ナレッジだけど複数のページで１つを構成しているときは２MWの蓄電所は・・と同じように、ページトップにタブを出して選べるようにして。」

  - 置く所は、ヘッダー（<script src="/header.js"></script>）のすぐ後ろ＝パンくずの上。画面を下へ送ってもヘッダーの下に貼り付いて残る
    （COLUMN 56 の nav.c56strip と同じ形・同じ大きさ。見た目は theme.css の nav.sxtabs）。
  - タブは、その言葉に在る頁だけで作る（英語・中国語に1頁しか無い連載には置かない）。いまの頁は塗りつぶしの札。
  - 前からあった頁の頭の連載の札（<nav class="c47series"> と <nav class="c50series">）は、タブと同じ役目なので外す。

2026-12-18 中島（著者の箱の後ろの札 c50series-foot を見て）「これもおんなじようにして。全部見直して。これなんか他のページにどうやっていくか埋もれてぜんぜんわからないよね」

  - 頁の終わりにも、同じ絵と色の札（nav.sxfoot）を置く。置く所は本文を読み終えた所＝「よくある質問」「出典」など
    締めの見出しの前（無ければ scix-cluster か著者の箱の前）。大きな「次に読む」の札（次の頁の題つき・最後の頁は入口へ戻る）と、
    全部の頁の札を並べる。連載の全部（9本）に置き、前の著者の箱の後ろの札 c50series-foot は外す（台本 add_column_series_foot.py は廃止）。
  - 印のコメント <!-- scix-series-tabs:begin/end --> と <!-- scix-series-foot:begin/end --> で囲み、何度走らせても同じ物になる。
    連載の頁が増えたら、下の SERIES に1行足して走らせ直す。
  - COLUMN 56（column-bess-earnings*）は、毎月の台本が自分のタブ（c56strip）を作るので、ここでは触らない。

    python3 scripts/add_column_series_tabs.py          # 書き換える
    python3 scripts/add_column_series_tabs.py --check  # 書き換えずに、ずれているかだけ見る（ずれていれば 1）
"""
import html as _html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEGIN = "<!-- scix-series-tabs:begin -->"
END = "<!-- scix-series-tabs:end -->"
ANCHOR = '<script src="/header.js"></script>'
BLOCK_RE = re.compile(r"\n?" + re.escape(BEGIN) + r".*?" + re.escape(END), re.S)
OLD_TOP_RE = re.compile(r'\n?<nav class="(?:c47series|c50series)"[^>]*>.*?</nav>', re.S)
FBEGIN = "<!-- scix-series-foot:begin -->"
FEND = "<!-- scix-series-foot:end -->"
FBLOCK_RE = re.compile(r"\n?" + re.escape(FBEGIN) + r".*?" + re.escape(FEND) + r"\n?", re.S)
OLD_FOOT_RE = re.compile(r'\n?<nav class="c50series c50series-foot"[^>]*>.*?</nav>', re.S)

# 本文の後ろに来る「締め」の見出し。頁の終わりの札は、最後に続くこれらの見出しの頭（＝本文を読み終えた所）に置く。
CLOSE_H2 = {
    "ja": {"よくある質問", "出典", "出どころ", "参考にした一次資料と、関連する記事", "あわせて読む", "参考表", "数字の扱い"},
    "en": {"Frequently asked questions", "Sources", "Primary sources and related articles", "Related reading", "Reference tables", "How the numbers are handled"},
    "zh": {"常见问题", "出处", "参考的一手资料与相关文章", "延伸阅读", "参考表", "数字的计算方法"},
}
# 締めの見出しの後ろにあっても本文に数えない見出し（宣伝の箱など）
TAIL_H2 = {"Investing in Japan's grid-scale storage?"}

# 色は COLUMN 56 のタブと同じ8色を順に使う（c: 線と塗り・cd: 濃い字・cl: 薄い地）
COLORS = [
    ("#2563EB", "#1D4ED8", "#E3EBFC"),
    ("#0891B2", "#0E7490", "#DFF1F5"),
    ("#F59E0B", "#B45309", "#FEF2DF"),
    ("#10B981", "#047857", "#E0F6EF"),
    ("#DC2626", "#B91C1C", "#FAE3E3"),
    ("#7C3AED", "#6D28D9", "#EEE5FD"),
    ("#EA580C", "#C2410C", "#FCE9DF"),
    ("#DB2777", "#BE185D", "#FAE3ED"),
]

# 絵（24×24・線だけ。COLUMN 56 のタブの絵と同じ描き方）
ICONS = {
    "home": '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-5h4v5"/>',
    "law": '<path d="M12 3v17M7 20h10M5 7h14"/><path d="M5 7l-3 6a3 3 0 0 0 6 0zM19 7l-3 6a3 3 0 0 0 6 0z"/>',
    "doc": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
    "calendar": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
    "brief": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5h6v2M3 13h18"/>',
    "bars": '<path d="M5 20V11M10.5 20V5M16 20v-7M3 20h18"/>',
    "calc": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8.5 11h.01M12 11h.01M15.5 11h.01M8.5 15h.01M12 15h.01M15.5 15h.01M8.5 18h.01M12 18h.01M15.5 18h.01"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    "list": '<path d="M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01"/>',
    "tag": '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="7.5" r="1.3"/>',
    "switch": '<path d="M4 8h15l-3-3M20 16H5l3 3"/>',
    "battery": '<rect x="2" y="7" width="17" height="10" rx="2"/><path d="M22 11v2M6 10v4M10 10v4M14 10v4"/>',
    "search": '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>',
    "book": '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M19 19v2H6M8 7h7"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-6"/>',
    "factory": '<path d="M3 21V10l6 4V10l6 4V6l6 3v12z"/><path d="M7 17h2M12 17h2M17 17h2"/>',
    "floor": '<path d="M12 4v11M8 11l4 4 4-4M4 20h16"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    "map": '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z"/><path d="M9 4v14M15 6v14"/>',
    "pulse": '<path d="M3 12h4l3-7 4 14 3-7h4"/>',
    "bolt": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "coil": '<circle cx="8.5" cy="12" r="5"/><circle cx="15.5" cy="12" r="5"/>',
    "truck": '<path d="M2 7h11v9H2zM13 10h4l4 4v2h-8"/><circle cx="6" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "wind": '<path d="M3 9h11a3 3 0 1 0-3-3M3 15h15a3 3 0 1 1-3 3M3 12h7"/>',
    "flame": '<path d="M12 3c3 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-5 3-7 1 2 2 3 3 3 0-3-1-5 0-7z"/>',
    "atom": '<circle cx="12" cy="12" r="1.5"/><ellipse cx="12" cy="12" rx="9.5" ry="3.6"/><ellipse cx="12" cy="12" rx="9.5" ry="3.6" transform="rotate(60 12 12)"/><ellipse cx="12" cy="12" rx="9.5" ry="3.6" transform="rotate(-60 12 12)"/>',
    "drop": '<path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/>',
    "server": '<rect x="4" y="4" width="16" height="6" rx="1.5"/><rect x="4" y="14" width="16" height="6" rx="1.5"/><path d="M8 7h.01M8 17h.01M12 7h4M12 17h4"/>',
    "spin": '<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v4h-4"/>',
    "timer": '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2M10 2h4"/>',
    "history": '<path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v4h4M12 8v4l3 2"/>',
    "gov": '<path d="M3 21h18M5 21V10M19 21V10M9.5 21V10M14.5 21V10M2 10l10-6 10 6z"/>',
    "up": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "down": '<path d="M3 7l6 6 4-4 8 8"/><path d="M15 17h6v-6"/>',
    "pin": '<path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "yen": '<circle cx="12" cy="12" r="9"/><path d="M8.5 7l3.5 5 3.5-5M12 12v6M9 13h6M9 16h6"/>',
    "bridge": '<path d="M2 18h20M4 18v-6M20 18v-6M2 12h20M4 12c4-6 12-6 16 0"/>',
}

# 連載の表。頁ごとに (頁の名前〔column- の後ろ〕, 絵, 日本語, 英語, 中国語)。並びがタブの並び。
# 字は COLUMN 56 のタブと同じく、2〜5字ほどの短い呼び名（全部の題は頁の頭にある）。
SERIES = [
    ("COLUMN 22", [
        ("tax", "home", "全体", "Overview", "总览"),
        ("investment-tax", "check", "入口", "Entry", "入口"),
        ("investment-tax-law", "law", "条文", "The law", "条文"),
        ("investment-tax-schedule", "calendar", "手続き", "Steps", "手续"),
        ("investment-tax-practice", "clock", "見積もり", "Estimate", "报价"),
        ("tax-contract", "brief", "契約と売る時", "Contracts", "合同与出售"),
        ("tax-lease", "switch", "持ち方", "Holding", "持有方式"),
        ("subsidies", "gov", "補助金", "Subsidies", "补贴"),
        ("tax-application", "doc", "申し込み", "Applying", "申请"),
        ("tax-obligations", "timer", "受けた後", "After", "补贴之后"),
        ("four-labels", "tag", "4つの札", "4 labels", "四张标签"),
    ]),
    ("COLUMN 41", [
        ("price-cap", "home", "全体", "Overview", "总览"),
        ("price-cap-why", "pulse", "なぜ10円", "Why ¥10", "下调原因"),
        ("price-cap-after", "down", "その後", "After", "之后"),
        ("price-cap-next", "clock", "7.21円", "¥7.21", "7.21日元"),
        ("bidding-ceiling", "tag", "一定額", "Adder", "一定额"),
        ("bidding-ceiling-law", "law", "条文", "Rules", "条文"),
        ("bidding-ceiling-costs", "list", "費用", "Costs", "费用"),
        ("bidding-ceiling-calc", "calc", "試算", "Calculation", "试算"),
        ("bidding-ceiling-recovery", "yen", "回収後", "Recovered", "回收后"),
        ("bidding-ceiling-market", "map", "管区", "Areas", "分区"),
        ("bidding-ceiling-monitoring", "search", "監視", "Monitoring", "监视"),
        ("bidding-ceiling-review", "gov", "見直し", "Review", "修订"),
        ("balancing-saturation", "battery", "飽和", "Saturation", "饱和"),
        ("balancing-saturation-volume", "bars", "募集量", "Volume", "招标量"),
        ("balancing-saturation-pumped", "drop", "揚水", "Pumped", "抽蓄"),
        ("balancing-saturation-supply", "factory", "供給", "Supply", "供给"),
        ("balancing-saturation-grid", "link", "連系線", "Lines", "联络线"),
        ("balancing-saturation-floor", "floor", "値段の床", "Floor", "地板价"),
    ]),
    ("COLUMN 48", [
        ("somosomo", "home", "入口", "Overview", "导读"),
        ("somosomo-2", "history", "昔は", "The past", "过去"),
        ("somosomo-3", "spin", "スペイン", "Spain", "西班牙"),
        ("somosomo-4", "timer", "10秒", "10 sec", "10秒"),
        ("somosomo-5", "wind", "再エネ", "Renewables", "可再生"),
        ("somosomo-6", "flame", "火力", "Thermal", "火电"),
        ("somosomo-7", "atom", "原発", "Nuclear", "核电"),
        ("somosomo-nuclear", "map", "再稼働", "Restarts", "重启"),
        ("somosomo-8", "drop", "揚水", "Pumped", "抽蓄"),
        ("somosomo-9", "search", "出どころ", "Sources", "来源"),
        ("somosomo-10", "server", "DC需要", "Data centres", "数据中心"),
        ("somosomo-11", "sun", "太陽光", "Solar", "光伏"),
        ("somosomo-12", "pulse", "需給", "Supply/demand", "供需"),
        ("somosomo-13", "up", "つながり", "Connected", "接入量"),
        ("somosomo-14", "gov", "国", "Policy", "国家"),
        ("somosomo-15", "bridge", "似た投資", "Look-alikes", "类比"),
        ("somosomo-16", "down", "稼ぎ", "Earnings", "收益"),
        ("somosomo-17", "globe", "海外", "Overseas", "海外"),
        ("somosomo-18", "bars", "将来", "Future", "将来"),
        ("somosomo-19", "pin", "場所", "Location", "位置"),
        ("somosomo-20", "yen", "回収", "Payback", "回报"),
    ]),
    ("COLUMN 04", [
        ("grid", "home", "費用と年数", "Cost & time", "费用与工期"),
        ("grid-charging", "battery", "充電の制限", "Charging limit", "充电限制"),
        ("grid-space", "map", "空き容量", "Grid space", "空余容量"),
        ("grid-rules", "law", "決まり", "New rules", "新规则"),
        ("nonfirm", "pulse", "混む電線", "Non-firm", "非确定"),
        ("equipment", "switch", "機器の変更", "Equipment", "设备变更"),
        ("study-reply", "doc", "回答書", "Study reply", "答复书"),
        ("study-reply-2", "book", "読み方", "Reading", "读法"),
        ("study-reply-3", "check", "承諾", "Approval", "承诺"),
        ("study-reply-4", "bars", "数字", "Numbers", "数字"),
    ]),
    ("COLUMN 14", [
        ("jcstar", "home", "全体", "Overview", "总览"),
        ("jcstar-devices", "server", "対象機器", "Devices", "对象设备"),
        ("jcstar-auction", "gov", "入札と補助", "Auctions", "拍卖与补贴"),
        ("jcstar-label", "tag", "ラベルの中身", "The label", "标签内容"),
        ("jcstar-2027", "check", "取得状況", "Who holds", "取得情况"),
        ("jcstar-2027-list", "list", "一覧", "The list", "清单"),
        ("jcstar-2027-existing", "sun", "既設", "Existing", "既有电站"),
        ("jcstar-2027-nationality", "globe", "海外", "Overseas", "海外"),
    ]),
    ("COLUMN 53", [
        ("aggregators", "home", "全体", "Overview", "总览"),
        ("aggregators-roster", "list", "資格", "Licence", "资格"),
        ("aggregators-volume", "battery", "何MW", "MW figures", "多少MW"),
        ("aggregators-pricing", "tag", "値付け", "Pricing", "定价"),
        ("aggregators-overseas", "globe", "海外", "Overseas", "海外"),
        ("aggregator-fee", "calc", "手数料", "Fees", "手续费"),
        ("aggregators-models", "bars", "契約の形", "Contract types", "合同形式"),
        ("aggregators-contract", "doc", "委託契約", "Agreement", "委托合同"),
        ("aggregators-switching", "switch", "乗り換え", "Switching", "更换"),
        ("aggregators-self", "gov", "自分で", "Do it yourself", "自己做"),
    ]),
    ("COLUMN 54", [
        ("balancing-stats", "home", "全体", "Overview", "总览"),
        ("balancing-stats-quantity", "bars", "買う量", "Volume", "购买量"),
        ("balancing-stats-bids", "tag", "上限", "Caps", "上限"),
        ("balancing-stats-daily", "pulse", "日々", "Daily", "每日"),
        ("balancing-stats-abroad", "globe", "経験則", "Rules", "经验法则"),
        ("balancing-stats-connections", "atom", "原子力", "Nuclear", "核电"),
        ("balancing-stats-areas", "map", "管区", "Areas", "分区"),
        ("balancing-stats-offline", "battery", "枠の埋まり", "Slot fill", "名额"),
        ("balancing-stats-offline-price", "down", "枠の値段", "Slot price", "名额价格"),
        ("balancing-stats-tertiary2", "sun", "三次②", "Tertiary 2", "三次②"),
        ("balancing-stats-schedule", "calendar", "予定", "Schedule", "日程"),
        ("balancing-stats-areas-east", "pin", "東の管区", "East", "东部"),
        ("balancing-stats-areas-west", "pin", "西の管区", "West", "西部"),
        ("balancing-stats-abroad-cases", "history", "海外の例", "Cases", "海外案例"),
    ]),
    ("COLUMN 55", [
        ("cubicle-transformer", "home", "全体", "Overview", "总览"),
        ("cubicle-transformer-cubicle", "bolt", "箱の役目", "Cubicle", "受电柜"),
        ("cubicle-transformer-protection", "pulse", "単独運転", "Islanding", "单独运行"),
        ("cubicle-transformer-standards", "check", "JIS・認定", "Standards", "标准"),
        ("cubicle-transformer-ehv", "up", "特別高圧", "Extra-high", "特别高压"),
        ("cubicle-transformer-transformer", "coil", "損失", "Losses", "损耗"),
        ("cubicle-transformer-efficiency", "down", "省エネ基準", "Top Runner", "节能标准"),
        ("cubicle-transformer-life", "history", "寿命", "Lifespan", "寿命"),
        ("cubicle-transformer-inrush", "spin", "突入電流", "Inrush", "涌流"),
        ("cubicle-transformer-grounding", "pin", "接地", "Grounding", "接地"),
        ("cubicle-transformer-siting", "truck", "搬入", "Delivery", "运入"),
        ("cubicle-transformer-clearance", "map", "離隔", "Clearance", "间隔"),
        ("cubicle-transformer-disaster", "drop", "災害", "Hazards", "防灾"),
        ("cubicle-transformer-law", "law", "法律", "Laws", "法规"),
        ("cubicle-transformer-oil", "flame", "油とPCB", "Oil & PCB", "油与PCB"),
        ("cubicle-transformer-renewal", "calendar", "替え時", "Renewal", "更换期"),
        ("cubicle-transformer-supply", "clock", "納期", "Lead time", "交货期"),
        ("cubicle-transformer-world", "globe", "世界の不足", "Shortage", "全球短缺"),
        ("cubicle-transformer-import", "search", "海外製", "Imports", "海外制造"),
        ("cubicle-transformer-future", "factory", "一体型", "Skids", "一体型"),
        ("cubicle-transformer-monitoring", "server", "監視", "Monitoring", "监测"),
        ("cubicle-transformer-sst", "atom", "次の形", "What's next", "下一代"),
    ]),
    ("COLUMN 57", [
        ("bess-tax-basics", "home", "全体", "Overview", "总览"),
        ("bess-tax-basics-timing", "clock", "即時償却", "Timing", "即时折旧"),
        ("bess-tax-basics-threshold", "calc", "5億と15%", "Thresholds", "门槛"),
        ("bess-tax-basics-entity", "brief", "持ち方", "Entity", "持有主体"),
        ("bess-tax-basics-holding", "yen", "持つ間", "Holding", "持有期间"),
        ("bess-tax-basics-choice", "switch", "選び方", "Choice", "怎么选"),
        ("bess-tax-basics-subsidy", "gov", "補助金", "Subsidy", "补贴"),
        ("bess-tax-basics-prefecture", "map", "県と市", "Prefecture", "县和市"),
        ("bess-tax-basics-town", "pin", "市町村", "Town", "市町村"),
        ("bess-tax-basics-company", "doc", "会社", "Company", "公司"),
    ]),
    ("COLUMN 10", [
        ("noise", "home", "全体", "Overview", "总览"),
        ("noise-distance", "pulse", "距離と壁", "Distance", "距离与墙"),
        ("noise-local", "pin", "市と近所", "Neighbours", "市与邻居"),
        ("noise-measure", "check", "測り方", "Measuring", "测量方法"),
        ("noise-schedule", "calendar", "日数", "Lead times", "天数"),
    ]),
    ("COLUMN 15", [
        ("balancing-market", "home", "全体", "Overview", "总览"),
        ("balancing-market-primary", "bolt", "一次調整力", "Primary", "一次调频"),
        ("eprx", "gov", "取引所", "Exchange", "交易所"),
        ("balancing-market-penalty", "timer", "罰と精算", "Penalties", "罚款与结算"),
        ("day-ahead", "clock", "前日取引", "Day-ahead", "日前交易"),
        ("area-data", "map", "管区の値段", "Area prices", "各区价格"),
        ("balancing-market-future", "calendar", "これから", "What's next", "今后"),
    ]),
    ("COLUMN 32", [
        ("land-value", "home", "全体", "Overview", "总览"),
        ("land-size", "battery", "広さ", "Size", "面积"),
        ("land-distance", "link", "電線の距離", "Distance", "距离"),
        ("land-buyback", "yen", "相場", "Price", "价格"),
        ("land-lease", "switch", "賃料", "Rent", "租金"),
        ("land-tax", "calc", "税金", "Tax", "税金"),
        ("land-contract", "doc", "契約", "Lease", "合同"),
        ("land-zoning", "map", "調整区域", "Zoning", "调整区域"),
        ("land-permit", "law", "開発許可", "Permit", "开发许可"),
        ("land-farmland", "pin", "農地", "Farmland", "农地"),
    ]),
    ("COLUMN 44", [
        ("low-voltage", "home", "全体", "Overview", "总览"),
        ("low-voltage-safety", "check", "保安", "Safety", "安全"),
        ("low-voltage-apply", "doc", "申込み", "Apply", "申请"),
        ("low-voltage-utilities", "bolt", "電力会社", "Utilities", "电力公司"),
        ("low-voltage-cost", "timer", "工事費", "Cost", "工程费"),
        ("low-voltage-split", "map", "分割", "Splitting", "拆分"),
        ("low-voltage-market", "yen", "市場", "Market", "市场"),
    ]),
    ("COLUMN 28", [
        ("capacity-market", "home", "全体", "Overview", "总览"),
        ("capacity-market-battery", "yen", "受け取る額", "Payment", "收入"),
        ("capacity-market-rules", "timer", "守る約束", "Obligations", "约定"),
        ("lda", "calendar", "LDA", "LDA", "LDA"),
        ("lda-rounds", "check", "LDAの結果", "Results", "结果"),
        ("auction", "switch", "ちがい", "Compare", "区别"),
        ("merchant", "tag", "マーチャント", "Merchant", "市场化"),
    ]),
    ("COLUMN 19", [
        ("contracts", "home", "全体", "Overview", "总览"),
        ("development", "map", "開発", "Build", "开发"),
        ("contracts-study", "doc", "接続検討", "Study", "接入研究"),
        ("contract-flow", "calendar", "申込み", "Apply", "申请"),
        ("contracts-startup", "gov", "承諾の後", "After", "承诺之后"),
        ("contracts-tariff", "battery", "特措", "Tariff", "特措"),
        ("contracts-charge", "calc", "発電側課金", "Gen. fee", "发电侧计费"),
    ]),
    ("COLUMN 02", [
        ("revenue", "home", "全体", "Overview", "总览"),
        ("revenue-payment", "calendar", "入金", "Payments", "入账"),
        ("regional-revenue", "map", "管区", "By area", "分区"),
        ("biz", "bars", "大きさ", "By size", "规模"),
        ("cashflow", "calc", "20年", "20 years", "20年"),
        ("long-term-contract", "switch", "トーリング", "Tolling", "Tolling"),
        ("long-term-contract-japan", "list", "国内の例", "In Japan", "国内例子"),
        ("financing", "yen", "現金", "Cash", "现金"),
        ("financing-collateral", "law", "担保", "Collateral", "担保"),
        ("financing-cases", "doc", "借入の例", "Loans", "借款例子"),
        ("financing-review", "check", "審査", "Review", "审查"),
    ]),
    ("COLUMN 58", [
        ("bess-buyer-questions", "home", "全体", "Overview", "总览"),
        ("bess-buyer-questions-grid", "bolt", "系統", "Grid", "电网"),
        ("bess-buyer-questions-land", "map", "土地", "Land", "土地"),
        ("bess-buyer-questions-site", "truck", "現地", "Site", "现场"),
        ("bess-buyer-questions-equipment", "battery", "機器と名義", "Equipment", "设备与名义"),
        ("bess-buyer-questions-operating", "pulse", "稼働済み", "Operating", "已运行"),
        ("bess-buyer-questions-unasked", "search", "訊かない事", "Unasked", "少问的事"),
    ]),
    ("COLUMN 40", [
        ("construction-cost", "home", "建設費", "Build cost", "建设费"),
        ("construction-cost-yen", "globe", "円と世界", "Yen & world", "日元与全球"),
        ("construction-cost-extra", "bolt", "外の費用", "Extras", "额外费用"),
        ("construction-cost-quote", "doc", "見積もり", "Quotes", "报价"),
        ("project-price", "yen", "買う値段", "Buy price", "买价"),
        ("project-price-area", "map", "管内", "By area", "分区"),
        ("project-price-forms", "switch", "買い方", "How to buy", "买法"),
        ("project-price-seller", "check", "売る前", "Selling", "出售前"),
        ("pricing", "tag", "系統権", "Grid rights", "系统权"),
    ]),
    ("COLUMN 46", [
        ("trading", "home", "全体", "Overview", "总览"),
        ("transfer", "switch", "権利譲渡", "Transfer", "转让"),
        ("options", "list", "3つの道", "Options", "3条路"),
        ("buyer-structures", "tag", "買い方", "Ways to buy", "买法"),
        ("buyer-structures-payment", "yen", "払い方", "Payment", "付款"),
        ("buyer-structures-track", "bars", "実績", "Track record", "业绩"),
        ("buyer-structures-spc", "brief", "会社ごと", "Buy the SPC", "买公司"),
        ("buyer-check", "check", "系統の紙", "Grid papers", "电网文件"),
        ("buyer-check-site", "map", "土地と現地", "Site", "现场"),
        ("buyer-check-equipment", "battery", "電池と契約", "Equipment", "设备"),
        ("buyer-check-contract", "doc", "手付と解除", "Deposits", "定金"),
        ("foreign-investor", "globe", "外国の会社", "Foreign buyers", "外资"),
        ("foreign-investor-fefta", "law", "外為法", "FEFTA", "外汇法"),
        ("foreign-investor-tax", "calc", "土地と税", "Land & tax", "土地与税"),
    ]),
    ("COLUMN 23", [
        ("om", "home", "全体", "Overview", "总览"),
        ("om-engineer", "law", "主任技術者", "Engineer", "主任技术者"),
        ("om-workload", "clock", "受け持ち", "Coverage", "负责量"),
        ("om-downtime", "yen", "止まる損", "Downtime", "停运损失"),
        ("om-replace", "switch", "取り替え", "Replacing", "更换"),
        ("om-network", "link", "通信", "Comms", "通信"),
        ("om-fire", "flame", "火事", "Fire", "火灾"),
        ("bess-insurance", "doc", "保険", "Insurance", "保险"),
        ("bess-insurance-amount", "calc", "保険金額", "Sum insured", "保险金额"),
        ("bess-insurance-bi", "timer", "休業", "Lost revenue", "营业中断"),
        ("bess-insurance-claim", "list", "請求", "Claims", "理赔"),
        ("hazard-eal", "drop", "水害", "Flood", "水灾"),
        ("hazard-eal-calc", "bars", "円にする", "In yen", "换算"),
        ("hazard-eal-quake", "pulse", "地震", "Quakes", "地震"),
        ("hazard-eal-check", "map", "候補地", "Site check", "候选地"),
    ]),
]

LANGS = {
    # 言葉: (頁のファイル, 頁の住所, タブの名札の字)
    "ja": (lambda s: f"column-{s}.html", lambda s: f"/column-{s}", lambda n: f"{n} のページ"),
    "en": (lambda s: f"en/column-{s}.html", lambda s: f"/en/column-{s}", lambda n: f"{n} pages"),
    "zh": (lambda s: f"zh-column-{s}.html", lambda s: f"/zh-column-{s}", lambda n: f"{n} 各页"),
}
COL = {"ja": 2, "en": 3, "zh": 4}

# 頁の幅を超えたとき（COLUMN 48 は20頁）、いまの頁を真ん中へ送り、左右の送りの札を出す。
SCRIPT = (
    "<script>(function(){var n=document.currentScript.previousElementSibling,u=n&&n.querySelector('ul');if(!u)return;"
    "var a=u.querySelector('[aria-current]'),li=a?a.parentNode:null,me=0;"
    "function ed(){var o=u.scrollWidth>u.clientWidth+1;n.classList.toggle('sxov',o);"
    "n.classList.toggle('sxl',o&&u.scrollLeft>2);n.classList.toggle('sxr',o&&u.scrollLeft+u.clientWidth<u.scrollWidth-2);}"
    "function f(){if(!me&&li&&u.scrollWidth>u.clientWidth+1){u.scrollLeft=Math.max(0,li.offsetLeft-(u.clientWidth-li.offsetWidth)/2);}ed();}"
    "['touchstart','wheel','pointerdown'].forEach(function(e){u.addEventListener(e,function(){me=1;},{passive:true});});"
    "u.addEventListener('scroll',ed,{passive:true});"
    "n.querySelectorAll('button.sxgo').forEach(function(b){b.addEventListener('click',function(){me=1;"
    "u.scrollBy({left:(b.dataset.d==='l'?-1:1)*u.clientWidth*0.7,behavior:'smooth'});});});"
    "f();window.addEventListener('load',f);if(document.fonts&&document.fonts.ready)document.fonts.ready.then(f);"
    "if(window.ResizeObserver){var ro=new ResizeObserver(f);ro.observe(u);setTimeout(function(){ro.disconnect();},4000);}"
    "var w0=window.innerWidth;window.addEventListener('resize',function(){if(window.innerWidth!==w0){w0=window.innerWidth;me=0;f();}});})();</script>"
)


def icon(name):
    return ('<svg class="sxic" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + ICONS[name] + "</svg>")


def build_nav(lang, name, pages, here):
    """pages: その言葉に在る頁の行。here: いまの頁の名前。"""
    _, href, label = LANGS[lang]
    prev_lb = {"ja": "前へ", "en": "Scroll left", "zh": "向左"}[lang]
    next_lb = {"ja": "次へ", "en": "Scroll right", "zh": "向右"}[lang]
    lis = []
    for i, row in enumerate(pages):
        slug, ic = row[0], row[1]
        text = row[COL[lang]]
        c, cd, cl = COLORS[i % len(COLORS)]
        cur = ' aria-current="page"' if slug == here else ""
        lis.append(f'<li><a class="sxa" target="_top" href="{href(slug)}" style="--c:{c};--cd:{cd};--cl:{cl}"{cur}>'
                   f'<span class="sxb">{icon(ic)}</span><span class="sxt">{_html.escape(text)}</span></a></li>')
    return (f'<nav class="sxtabs" aria-label="{_html.escape(label(name))}">'
            f'<button type="button" class="sxgo" data-d="l" aria-label="{prev_lb}" tabindex="-1">‹</button>'
            f'<ul>{"".join(lis)}</ul>'
            f'<button type="button" class="sxgo" data-d="r" aria-label="{next_lb}" tabindex="-1">›</button></nav>')


CJK = r"\u3000-\u30ff\u3400-\u9fff\uff00-\uffef"


def h1_title(html):
    """返す物: 頁の大見出しの字。「—」で始まる行（副題）から後ろは外す。<br> の折り返しは、句読点の後ろは詰め、
    日本語・中国語の字の境はほかは全角の空白、英語は半角の空白でつなぐ。"""
    m = re.search(r"<h1\b[^>]*>(.*?)</h1>", html, re.S)
    if not m:
        return ""
    keep = []
    for x in re.split(r"<br\s*/?>", m.group(1)):
        t = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", "", x))).strip()
        t = re.sub(r"(?<=[" + CJK + r"])\s+(?=[" + CJK + r"])", "", t)
        if t.startswith(("—", "─", "―", "–", "-")):
            break
        if t:
            keep.append(t)
    out = keep[0] if keep else ""
    for t in keep[1:]:
        if out[-1] in "。、，！？：；":
            out += t
        elif re.match(r"[" + CJK + r"]", out[-1]) or re.match(r"[" + CJK + r"]", t[0]):
            out += "　" + t
        else:
            out += " " + t
    return out


# 子の頁の番号の始まり（ふつうは入口の次が「-2」。COLUMN 57 は入口の次が「57-1」）
SUB_FROM = {"COLUMN 57": 1}


# 番号の札が「n-k」の並びにならない連載（古い頁を組み直した組）は、頁の並びのとおりの札を書く
NUM_AS = {
    "COLUMN 15": ["COLUMN 15", "15-2", "COLUMN 25", "15-4", "COLUMN 29", "COLUMN 16", "15-3"],
    "COLUMN 02": ["COLUMN 02", "02-2", "COLUMN 35", "COLUMN 05", "COLUMN 07", "COLUMN 30", "COLUMN 30-2", "COLUMN 38", "COLUMN 38-2", "COLUMN 38-3", "COLUMN 38-4"],
    "COLUMN 14": ["COLUMN 14", "14-2", "14-3", "14-4", "COLUMN 52", "COLUMN 52-2", "COLUMN 52-3", "COLUMN 52-4"],
    "COLUMN 22": ["COLUMN 22", "COLUMN 45", "COLUMN 45-2", "COLUMN 45-3", "COLUMN 45-4", "COLUMN 45-5", "22-2", "COLUMN 20", "COLUMN 20-2", "22-3", "COLUMN 31"],
    "COLUMN 28": ["COLUMN 28", "28-2", "28-4", "COLUMN 01", "28-3", "COLUMN 03", "COLUMN 12"],
    "COLUMN 40": ["COLUMN 40", "40-2", "40-3", "40-4", "COLUMN 49", "COLUMN 49-2", "COLUMN 49-3", "COLUMN 49-4", "COLUMN 08"],
    "COLUMN 23": ["COLUMN 23", "23-2", "23-7", "23-3", "23-4", "23-5", "23-6", "COLUMN 18", "COLUMN 18-2", "COLUMN 18-3", "COLUMN 18-4", "COLUMN 36", "COLUMN 36-2", "COLUMN 36-3", "COLUMN 36-4"],
    "COLUMN 53": ["COLUMN 53", "53-2", "53-3", "53-4", "53-5", "COLUMN 17", "53-7", "53-8", "53-6", "53-9"],
    "COLUMN 41": ["COLUMN 41", "41-2", "41-3", "41-4", "COLUMN 50", "COLUMN 50-2", "COLUMN 50-6", "COLUMN 50-3", "COLUMN 50-7", "COLUMN 50-4", "COLUMN 50-5", "COLUMN 50-8", "COLUMN 47", "COLUMN 47-2", "COLUMN 47-5", "COLUMN 47-3", "COLUMN 47-6", "COLUMN 47-4"],
    "COLUMN 48": ["COLUMN 48", "48-2", "48-3", "48-4", "48-5", "48-6", "48-7", "48-21", "48-8", "48-9", "48-10", "48-11", "48-12", "48-13", "48-14", "48-15", "48-16", "48-17", "48-18", "48-19", "48-20"],
    "COLUMN 55": ["COLUMN 55", "55-2", "55-8", "55-9", "55-10", "55-3", "55-13", "55-11", "55-12", "55-17", "55-4", "55-15", "55-14", "55-5", "55-16", "55-18", "55-6", "55-19", "55-20", "55-7", "55-21", "55-22"],
    "COLUMN 19": ["COLUMN 19", "COLUMN 13", "19-4", "COLUMN 21", "19-5", "19-2", "19-3"],
    "COLUMN 32": ["COLUMN 32", "32-6", "32-7", "COLUMN 26", "COLUMN 42", "32-5", "32-2", "COLUMN 43", "32-3", "32-4"],
    "COLUMN 44": ["COLUMN 44", "44-2", "44-3", "44-6", "44-7", "44-4", "44-5"],
    "COLUMN 46": ["COLUMN 46", "COLUMN 08", "COLUMN 07", "COLUMN 39", "COLUMN 39-2", "COLUMN 39-3", "COLUMN 39-4", "COLUMN 37", "COLUMN 37-2", "COLUMN 37-3", "COLUMN 37-4", "COLUMN 24", "COLUMN 24-2", "COLUMN 24-3"],
    "COLUMN 04": ["COLUMN 04", "04-2", "04-3", "COLUMN 09", "COLUMN 11", "COLUMN 06", "COLUMN 51", "COLUMN 51-2", "COLUMN 51-3", "COLUMN 51-4"],
}


def num_label(name, idx):
    """返す物: 頁の番号の札（入口は「COLUMN 54」、ほかは「54-3」）。idx は連載の表の中の位置（0 から）。"""
    if name in NUM_AS:
        return NUM_AS[name][idx]
    n = name.split()[-1]
    return name if idx == 0 else f"{n}-{idx + SUB_FROM.get(name, 2) - 1}"


FOOT_WORDS = {
    "ja": dict(lb="この連載は{n}本です。いま読んだのは{k}本目です。", nx="次に読む", back="連載の入口へ戻る", here="いまのページ"),
    "en": dict(lb="This series has {n} parts. You have just read part {k}.", nx="Read next", back="Back to the overview", here="You are here"),
    "zh": dict(lb="本系列共{n}篇，您刚读完第{k}篇。", nx="接着读", back="返回本系列导读", here="当前页"),
}


def build_foot(lang, name, rows, pages, here, titles):
    """頁の終わりの札。rows: 連載の表の全部の行（番号はこの並び）。pages: その言葉に在る頁の行。titles: 頁の名前→大見出し。"""
    _, href, label = LANGS[lang]
    w = FOOT_WORDS[lang]
    order = [r[0] for r in rows]
    slugs = [r[0] for r in pages]
    k = slugs.index(here)
    nxt = pages[k + 1] if k + 1 < len(pages) else pages[0]
    last = k + 1 >= len(pages)

    def style(slug):
        c, cd, cl = COLORS[order.index(slug) % len(COLORS)]
        return f"--c:{c};--cd:{cd};--cl:{cl}"

    ni = order.index(nxt[0])
    head = (f'<p class="sxf-lb"><b>{_html.escape(name)}</b>'
            f'{_html.escape(w["lb"].format(n=len(pages), k=k + 1))}</p>')
    nx = (f'<a class="sxf-next" target="_top" href="{href(nxt[0])}" style="{style(nxt[0])}">'
          f'<span class="sxb">{icon(nxt[1]).replace(chr(34) + "18" + chr(34), chr(34) + "24" + chr(34))}</span>'
          f'<span class="sxf-tx"><span class="sxf-k">'
          + (_html.escape(w["back"]) if last else f'{_html.escape(w["nx"])}　{_html.escape(num_label(name, ni))} {_html.escape(nxt[COL[lang]])}')
          + '</span>'
          f'<span class="sxf-t">{_html.escape(titles.get(nxt[0], ""))}</span></span>'
          f'<span class="sxf-ar" aria-hidden="true">→</span></a>')
    lis = []
    for r in pages:
        slug, ic = r[0], r[1]
        cur = slug == here
        tag = f'<span class="sxf-here">{_html.escape(w["here"])}</span>' if cur else ""
        lis.append(f'<li><a class="sxf-a" target="_top" href="{href(slug)}" style="{style(slug)}"'
                   f'{" aria-current=" + chr(34) + "page" + chr(34) if cur else ""}>'
                   f'<span class="sxb">{icon(ic)}</span><span class="sxf-tx">'
                   f'<span class="sxf-n">{_html.escape(num_label(name, order.index(slug)))} {_html.escape(r[COL[lang]])}{tag}</span>'
                   f'<span class="sxf-h">{_html.escape(titles.get(slug, ""))}</span></span></a></li>')
    return (f'<nav class="sxfoot" id="rensai" aria-label="{_html.escape(label(name))}">'
            f'{head}{nx}<ul>{"".join(lis)}</ul></nav>')


def _h2s(html):
    out = []
    for m in re.finditer(r"<h2\b[^>]*>(.*?)</h2>", html, re.S):
        t = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))).strip()
        out.append((m.start(), t))
    return out


def foot_pos(html, lang):
    """返す物: 頁の終わりの札を置く位置（本文を読み終えた所）。決まらなければ None。
    最後に続く締めの見出し（出典・よくある質問など。宣伝の箱の見出しも含める）の頭と、本文の最後の見出しより後ろにある
    関連記事・参考資料・クラスタの札・著者の箱のうち、いちばん前。"""
    hs = _h2s(html)
    k = None
    for i in range(len(hs) - 1, -1, -1):
        t = hs[i][1]
        if t in TAIL_H2 or any(t.startswith(c) for c in CLOSE_H2[lang]):
            k = i
        else:
            break
    cands = []
    if k is not None:
        pos = hs[k][0]
        while True:  # 見出しを包む箱の頭へ下がる
            m = re.search(r"<(?:section|div)\b[^>]*>\s*$", html[:pos])
            if not m:
                break
            pos = m.start()
        cands.append(pos)
    last_body = hs[k - 1][0] if k else (hs[-1][0] if hs and k is None else 0)
    for mark in ('<div class="related"', '<div class="refs"', '<p class="scix-cluster"', '<div class="author-box"'):
        i = html.find(mark, last_body)
        if i >= 0:
            cands.append(i)
    if not cands:
        return None
    pos = min(cands)
    while True:  # ほかの台本の印（<!-- 何々:begin -->）の中に入らないよう、印の前へ下がる
        m = re.search(r"<!--[^>]*?:begin\s*-->\s*$", html[:pos])
        if not m:
            break
        pos = m.start()
    return pos


def apply(html, nav, foot, lang):
    """返す物: 直した HTML（頭のタブと頁の終わりの札を入れ直し、古い連載の札と「この連載の読み方」の段を外す）。
    ヘッダーが1つに決まらない頁は元のまま。終わりの札の置き場が決まらない頁は、頭のタブだけ入れる。"""
    base = BLOCK_RE.sub("", html)
    if base.count(ANCHOR) != 1:
        return html
    base = FBLOCK_RE.sub("\n", base)
    base = OLD_TOP_RE.sub("", base)
    base = OLD_FOOT_RE.sub("", base)
    m = re.search(r'<h2 id="rensai"[^>]*>', base)
    if m:  # 「この連載の読み方」の段（見出しから次の見出しの前まで）は、終わりの札と同じ役目なので外す
        j = base.find("<h2", m.end())
        if j > 0:
            base = base[:m.start()] + base[j:]
    if foot:
        pos = foot_pos(base, lang)
        if pos is not None:
            base = base[:pos].rstrip() + "\n\n" + FBEGIN + "\n" + foot + "\n" + FEND + "\n\n" + base[pos:].lstrip()
    i = base.index(ANCHOR) + len(ANCHOR)
    block = "\n" + BEGIN + "\n" + nav + SCRIPT + "\n" + END
    return base[:i] + block + base[i:]


def plan():
    """返す物: [(ファイル, 直した HTML, 元の HTML, 言葉)]"""
    out = []
    for name, rows in SERIES:
        for lang, (fname, _, _) in LANGS.items():
            here = [r for r in rows if os.path.exists(os.path.join(ROOT, fname(r[0])))]
            if len(here) < 2:
                continue
            olds = {}
            for r in here:
                with open(os.path.join(ROOT, fname(r[0])), encoding="utf-8") as fh:
                    olds[r[0]] = fh.read()
            titles = {s: h1_title(h) for s, h in olds.items()}
            for r in here:
                old = olds[r[0]]
                new = apply(old, build_nav(lang, name, here, r[0]), build_foot(lang, name, rows, here, r[0], titles), lang)
                out.append((fname(r[0]), new, old, lang))
    return out


def main():
    check = "--check" in sys.argv[1:]
    changed = []
    skipped = []
    nofoot = []
    for rel, new, old, _ in plan():
        if BEGIN not in new:
            skipped.append(rel)
            continue
        if FBEGIN not in new:
            nofoot.append(rel)
        if new != old:
            changed.append(rel)
            if not check:
                with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as fh:
                    fh.write(new)
    for rel in skipped:
        print("ヘッダーが1つに決まらず触らなかった:", rel)
    for rel in nofoot:
        print("終わりの札の置き場が決まらなかった:", rel)
    print(("ずれている頁" if check else "直した頁") + f": {len(changed)}")
    for rel in changed:
        print("  ", rel)
    if check and changed:
        sys.exit(1)


if __name__ == "__main__":
    main()
