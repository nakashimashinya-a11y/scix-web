#!/usr/bin/env python3
"""連載のコラム（複数の頁で1本を作っているナレッジ）の頁の上に、COLUMN 56 と同じ「頁を選ぶタブ」を置く（日本語・英語・中国語）。

2026-12-18 中島「ナレッジだけど複数のページで１つを構成しているときは２MWの蓄電所は・・と同じように、ページトップにタブを出して選べるようにして。」

  - 置く所は、ヘッダー（<script src="/header.js"></script>）のすぐ後ろ＝パンくずの上。画面を下へ送ってもヘッダーの下に貼り付いて残る
    （COLUMN 56 の nav.c56strip と同じ形・同じ大きさ。見た目は theme.css の nav.sxtabs）。
  - タブは、その言葉に在る頁だけで作る（英語・中国語に1頁しか無い連載には置かない）。いまの頁は塗りつぶしの札。
  - 前からあった頁の頭の連載の札（<nav class="c47series"> と <nav class="c50series">）は、タブと同じ役目なので外す
    （著者の箱の後ろの札 c50series-foot は、読み終えた人が次の頁へ行く口なので残す）。
  - 印のコメント <!-- scix-series-tabs:begin/end --> で囲み、何度走らせても同じ物になる。連載の頁が増えたら、下の SERIES に1行足して走らせ直す。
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
    ("COLUMN 45", [
        ("investment-tax", "home", "入口", "Overview", "导读"),
        ("investment-tax-law", "law", "条文", "Rules", "条文"),
        ("investment-tax-schedule", "calendar", "手続", "Steps", "手续"),
        ("investment-tax-practice", "brief", "実務", "Practice", "实务"),
    ]),
    ("COLUMN 47", [
        ("balancing-saturation", "home", "入口", "Overview", "导读"),
        ("balancing-saturation-volume", "battery", "募集量", "Volume", "募集量"),
        ("balancing-saturation-supply", "factory", "供給", "Supply", "供给"),
        ("balancing-saturation-floor", "floor", "床", "Floor", "地板价"),
    ]),
    ("COLUMN 48", [
        ("somosomo", "home", "入口", "Overview", "导读"),
        ("somosomo-2", "history", "昔は", "The past", "过去"),
        ("somosomo-3", "spin", "回る機械", "Spinning", "旋转机械"),
        ("somosomo-4", "timer", "10秒", "10 sec", "10秒"),
        ("somosomo-5", "wind", "再エネ", "Renewables", "可再生"),
        ("somosomo-6", "flame", "火力", "Thermal", "火电"),
        ("somosomo-7", "atom", "原発", "Nuclear", "核电"),
        ("somosomo-8", "drop", "揚水", "Pumped", "抽蓄"),
        ("somosomo-9", "search", "出どころ", "Sources", "来源"),
        ("somosomo-10", "server", "データセンター", "Data centres", "数据中心"),
        ("somosomo-11", "sun", "太陽光", "Solar", "光伏"),
        ("somosomo-12", "pulse", "需給", "Supply/demand", "供需"),
        ("somosomo-13", "up", "増え方", "Growth", "增量"),
        ("somosomo-14", "gov", "国", "Policy", "国家"),
        ("somosomo-15", "bridge", "似た投資", "Look-alikes", "类比"),
        ("somosomo-16", "down", "稼ぎ", "Earnings", "收益"),
        ("somosomo-17", "globe", "海外", "Overseas", "海外"),
        ("somosomo-18", "bars", "将来", "Future", "将来"),
        ("somosomo-19", "pin", "場所", "Location", "位置"),
        ("somosomo-20", "yen", "回収", "Payback", "回报"),
    ]),
    ("COLUMN 50", [
        ("bidding-ceiling", "home", "入口", "Overview", "导读"),
        ("bidding-ceiling-law", "law", "条文", "Rules", "条文"),
        ("bidding-ceiling-calc", "calc", "試算", "Calculation", "试算"),
        ("bidding-ceiling-market", "bars", "市場", "Market", "市场"),
        ("bidding-ceiling-monitoring", "search", "監視", "Monitoring", "监视"),
    ]),
    ("COLUMN 51", [
        ("study-reply", "home", "入口", "Overview", "导读"),
        ("study-reply-2", "book", "読み方", "Reading", "读法"),
        ("study-reply-3", "check", "承諾", "Approval", "承诺"),
        ("study-reply-4", "bars", "数字", "Numbers", "数字"),
    ]),
    ("COLUMN 52", [
        ("jcstar-2027", "home", "入口", "Overview", "入门"),
        ("jcstar-2027-list", "list", "一覧", "The list", "清单"),
        ("jcstar-2027-existing", "bolt", "既設", "Existing", "既有电站"),
        ("jcstar-2027-nationality", "globe", "国籍", "Nationality", "国籍"),
    ]),
    ("COLUMN 53", [
        ("aggregators", "home", "入口", "Overview", "总览"),
        ("aggregators-roster", "list", "名簿", "Roster", "名册"),
        ("aggregators-volume", "battery", "預かり量", "Volumes", "受托量"),
        ("aggregators-pricing", "tag", "値付け", "Pricing", "报价"),
        ("aggregators-overseas", "globe", "海外", "Overseas", "海外"),
        ("aggregators-switching", "switch", "乗り換え", "Switching", "更换"),
    ]),
    ("COLUMN 54", [
        ("balancing-stats", "home", "入口", "Overview", "导读"),
        ("balancing-stats-quantity", "battery", "買う量", "Volume", "购买量"),
        ("balancing-stats-bids", "tag", "値段", "Prices", "价格"),
        ("balancing-stats-daily", "pulse", "日々", "Daily", "每日"),
        ("balancing-stats-abroad", "globe", "海外", "Overseas", "海外"),
        ("balancing-stats-connections", "link", "結びつき", "Links", "关联"),
        ("balancing-stats-areas", "map", "管区", "Areas", "分区"),
    ]),
    ("COLUMN 55", [
        ("cubicle-transformer", "home", "全体", "Overview", "总览"),
        ("cubicle-transformer-cubicle", "bolt", "キュービクル", "Cubicle", "受电柜"),
        ("cubicle-transformer-transformer", "coil", "トランス", "Transformer", "变压器"),
        ("cubicle-transformer-siting", "truck", "搬入", "Delivery", "运输"),
        ("cubicle-transformer-law", "law", "法律", "Laws", "法规"),
        ("cubicle-transformer-supply", "factory", "不足", "Shortage", "短缺"),
        ("cubicle-transformer-future", "clock", "10年後", "10 years on", "10年后"),
    ]),
]

LANGS = {
    # 言葉: (頁のファイル, 頁の住所, タブの名札の字)
    "ja": (lambda s: f"column-{s}.html", lambda s: f"/column-{s}", lambda n: f"{n} の頁"),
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


def apply(html, nav):
    """返す物: 直した HTML（タブを入れ直し、頭の古い連載の札を外す）。ヘッダーが1つに決まらない頁は元のまま。"""
    base = BLOCK_RE.sub("", html)
    if base.count(ANCHOR) != 1:
        return html
    base = OLD_TOP_RE.sub("", base)
    i = base.index(ANCHOR) + len(ANCHOR)
    block = "\n" + BEGIN + "\n" + nav + SCRIPT + "\n" + END
    return base[:i] + block + base[i:]


def plan():
    """返す物: [(ファイル, 直した HTML, 元の HTML)]"""
    out = []
    for name, rows in SERIES:
        for lang, (fname, _, _) in LANGS.items():
            here = [r for r in rows if os.path.exists(os.path.join(ROOT, fname(r[0])))]
            if len(here) < 2:
                continue
            for r in here:
                path = os.path.join(ROOT, fname(r[0]))
                with open(path, encoding="utf-8") as fh:
                    old = fh.read()
                new = apply(old, build_nav(lang, name, here, r[0]))
                out.append((fname(r[0]), new, old))
    return out


def main():
    check = "--check" in sys.argv[1:]
    changed = []
    skipped = []
    for rel, new, old in plan():
        if BEGIN not in new:
            skipped.append(rel)
            continue
        if new != old:
            changed.append(rel)
            if not check:
                with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as fh:
                    fh.write(new)
    for rel in skipped:
        print("ヘッダーが1つに決まらず触らなかった:", rel)
    print(("ずれている頁" if check else "直した頁") + f": {len(changed)}")
    for rel in changed:
        print("  ", rel)
    if check and changed:
        sys.exit(1)


if __name__ == "__main__":
    main()
