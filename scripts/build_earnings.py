#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「管区ごとの、蓄電所の毎月の売上」の頁（/research/earnings・英語 /en/research/earnings）を焼く。

2026-12-13 中島「各管区で毎月の平均的な売上を確認・比較できるところを作って」「そこでは、グラフに、１次のみ、複合商品・容量市場・卸売市場と
チェックをいれて色付き棒グラフが伸び縮みして」。

数の元: research/earnings/data.json（公表データ〔EPRX・JEPX・OCCTO〕だけから作った、管区×月×出す市場の組み合わせの売上・万円/月）。
  作るのは ~/.openclaw/workspace/bin/area_earnings_combos.py（このリポジトリの外・道具 area_benchmark.py の「平均的」と同じ決め方）。
  data.json の形: {"months": [YYYY-MM…], "areas": [{"ja","en"}×9], "data": {YYYY-MM: [{"cap": 万円, "c": {"PCSW": [一次, 複合, 二次三次, 卸]}}×9]}}
  PCSW は 一次調整力・複合商品・二次三次調整力（二次②・三次①・三次②）・卸電力市場 の on(1)/off(0)（"0000" は持たない・15通り）。
  cap（容量市場）はどの月も同じ額（「2MW の蓄電所は、どこで、いくら稼げるか」と同じ・2027年度向け追加オークションの約定価格で落札した場合）。
2026-12-20 中島「２MW蓄電池ってさ、コラムというより毎日更新しているから位置づけ違うよね。市場リサーチに近いよね」→「ぜんぶやって」:
  この頁は、市場リサーチの柱「2MW の蓄電所は、どこで、いくら稼げるか」（/column-bess-earnings の8頁）の1枚。頭に8頁と同じタブ（nav.sxtabs・見た目は
  theme.css）を出し、パンくずは ホーム › 市場リサーチ › 2MWの蓄電所は、いくら稼げるか › この頁。頭の札に「毎月更新」と更新日（data.json を作った日）。住所は変えない。
置く物（全文を書き直す・手で直さない）:
  research/earnings/index.html・en/research/earnings/index.html（数は頁に埋め込む・JS は頁の中だけ・外の部品を読まない）
  sitemap.xml の2行（日英の hreflang つき・無ければ足す・lastmod は data.json の新しい月が変わった日）
使い方:
    python3 scripts/build_earnings.py            # 焼く
    python3 scripts/build_earnings.py --check    # 書かずに、ずれているかだけ見る（ずれていれば 1）
流したあと: python3 scripts/build_reports.py（/research の入口の札）・python3 scripts/build_llms_txt.py・python3 scripts/selftest_earnings.py。
守る線（公開リポジトリ・O16-19）: 公表データの集計だけ。案件・売主・価格・社名は載せない。
"""
from __future__ import annotations  # launchd・CI の python3 は 3.9

import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_market_data as bmd  # noqa: E402  頭・下の帯・パンくず・JSON-LD の型は市場リサーチのほかの頁と同じ物
import eprx_credit  # noqa: E402  取引所（EPRX）の公表データの、決まった出典の字
from inject_stats import _esc  # noqa: E402

BASE = bmd.BASE
DATA = os.path.join(ROOT, "research", "earnings", "data.json")
PATH = {"ja": "/research/earnings", "en": "/en/research/earnings"}
AREA_ORDER = ["北海道", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州"]   # 決まった順（値で並べ替えない）
COMBOS = ["%d%d%d%d" % (p, c, s, w) for p in (1, 0) for c in (1, 0) for s in (1, 0) for w in (1, 0)][:-1]   # 一次・複合・二次三次・卸 の on/off（"0000" は持たない）
# 色は COLUMN 56 の円グラフと同じ（一次 #257de0・複合 #00b894・二次三次 #f47230〔二次②の色〕・卸 #4a4a4a・容量 #0E7490）。合計は紫紅 #B0247E・画面の操作は紺 #1F2A48（2026-12-25 1つの色は1つの意味）。
# dataviz の validate_palette.js で検査: 青・緑・橙は色の弱い型でも見分けられる（差 12.6 以上）・灰の卸は「灰に見える」のが狙い・容量は青緑で、棒の右端に並ぶ。
C_P, C_C, C_S, C_W, C_K, C_K2 = "#257de0", "#00b894", "#f47230", "#4a4a4a", "#0E7490", "#0E7490"
SOURCES = [
    ("https://www.eprx.or.jp/information/results.php", eprx_credit.credit("ja") + "（EPRX 取引結果）", eprx_credit.credit("en") + " (EPRX trading results)"),
    ("https://www.jepx.jp/", "日本卸電力取引所（JEPX）スポット市場 取引結果", "JEPX day-ahead spot results"),
    ("https://www.occto.or.jp/market-board/market/", "電力広域的運営推進機関（OCCTO）容量市場 メインオークション約定結果", "OCCTO capacity market main auction results"),
]
COLUMN = {"ja": "/column-bess-earnings", "en": "/en/column-bess-earnings"}
# 柱の8頁（並びと字・色・絵は column56 の c56build の STRIP・STRIP_COL・ICONS と同じ）＋この頁（9枚目・c56_research.EARN）
PILLAR_TABS = [
    ("", "地図", "Map", "#2563EB", "#1D4ED8", '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z"/><path d="M9 4v14M15 6v14"/>'),
    ("-areas", "毎月", "Monthly", "#0891B2", "#0E7490", '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>'),
    ("-day", "1日", "Day", "#F59E0B", "#B45309", '<circle cx="8.5" cy="9" r="3.2"/><path d="M8.5 2.6v1.4M2.4 9h1.4M4.2 4.7l1 1M12.8 4.7l-1 1M4.2 13.3l1-1"/>'
     '<path d="M21 17.2A5.6 5.6 0 1 1 15 10.1a4.4 4.4 0 0 0 6 7.1z"/>'),
    ("-sources", "中身", "Mix", "#10B981", "#047857", '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5V12h8.5M12 12l-6 6"/>'),
    ("-actuals", "実績", "Actuals", "#DC2626", "#B91C1C", '<path d="M5 20V11M10.5 20V5M16 20v-7M3 20h18"/>'),
    ("-build", "どこに", "Where", "#7C3AED", "#6D28D9", '<path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>'),
    ("-skill", "数式", "Formulas", "#EA580C", "#C2410C", '<path d="M18 5H6.5l6 7-6 7H18"/>'),
    ("-markets", "しくみ", "Basics", "#DB2777", "#BE185D", '<path d="M12 3l9 5-9 5-9-5zM3 13l9 5 9-5"/>'),
    (None, "選んで比べる", "Compare", "#0D9488", "#0F766E", '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/>'
     '<circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>'),
]
PILLAR = {"ja": ("2MWの蓄電所は、いくら稼げるか", "/column-bess-earnings"), "en": ("How much can a 2MW battery storage plant earn?", "/en/column-bess-earnings")}


def _tint(hx, a=0.13):
    r, g, b = (int(hx[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(round(255 - (255 - c) * a) for c in (r, g, b))


def pillar_tabs(lang):
    """柱の9枚のタブ（この頁が9枚目・aria-current）。形は add_column_series_tabs.py の nav.sxtabs と同じ（見た目は theme.css）。"""
    import add_column_series_tabs as _tabs   # noqa: E402  頁を横に送る小さな台本（SCRIPT）を同じ物にする
    J = lang == "ja"
    lis = []
    for suf, ja, en, c, cd, ic in PILLAR_TABS:
        href = PATH[lang] if suf is None else COLUMN[lang] + suf
        cur = ' aria-current="page"' if suf is None else ""
        lis.append(f'<li><a class="sxa" target="_top" href="{href}" style="--c:{c};--cd:{cd};--cl:{_tint(c)}"{cur}><span class="sxb">'
                   '<svg class="sxic" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" '
                   f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{ic}</svg></span>'
                   f'<span class="sxt">{_esc(ja if J else en)}</span></a></li>')
    label = f"「{PILLAR['ja'][0]}」の頁" if J else f"Pages of “{PILLAR['en'][0]}”"
    prev_lb, next_lb = ("前へ", "次へ") if J else ("Scroll left", "Scroll right")
    return (f'<nav class="sxtabs" aria-label="{_esc(label)}">'
            f'<button type="button" class="sxgo" data-d="l" aria-label="{prev_lb}" tabindex="-1">‹</button><ul>{"".join(lis)}</ul>'
            f'<button type="button" class="sxgo" data-d="r" aria-label="{next_lb}" tabindex="-1">›</button></nav>' + _tabs.SCRIPT)

T = {
    "ja": {
        "title": "管区ごとの、蓄電所の毎月の売上｜市場リサーチ｜サイエンスエックス",
        "desc": ("2MW・8MWh の蓄電所1基が、9つの管区で毎月いくら売り上げるかを当社が計算しました（全部の市場に出した場合・料金を引く前）。"
                 "一次調整力・複合商品・二次・三次調整力・卸電力市場・容量市場を選ぶと、色つきの棒が伸び縮みします。EPRX・JEPX・OCCTO の公表データから毎月更新。"),
        "h1": "管区ごとの、蓄電所の毎月の売上",
        "label": "市場リサーチ",
        "upd": "毎月更新",
        "upd_on": "更新日 ",
        "lead": ("2MW・8MWh の蓄電所1基が、毎月いくら売り上げるかを、管区ごとに当社が計算しました（全部の市場に出した場合・料金を引く前・税抜）。"
                 "出す市場のチェックを外したり入れたりすると、棒が伸び縮みします。"),
        "checks": ["一次調整力", "複合商品", "二次・三次調整力", "卸電力市場", "容量市場"],
        "checks_h": "出す市場",
        "view_month": "月を選んで、9管区を比べる",
        "view_area": "管区を選んで、月ごとに見る",
        "prev": "前の月", "next": "次の月", "month_sel": "月",
        "unit": "万円/月",
        "crumb": [("ホーム", "/"), ("市場リサーチ", "/research"), ("2MWの蓄電所は、いくら稼げるか", "/column-bess-earnings"), ("管区ごとの、蓄電所の毎月の売上", "/research/earnings")],
        "notes_h": "数え方と出どころ",
        "notes": [
            "当社の計算です。毎日、前の日までに分かっている値段で札を出したとして数えています。需給調整市場の札の値段は、前の7日の同じ時間帯の平均落札価格です。"
            "札の値段が、その管区で落札されたいちばん高い値段を超えた時は、ほかの管区とまとめて買う範囲で、まだ買う量が足りない時だけ落札されたとして数えます。"
            "卸電力市場で充電し放電する時間は、前の日の値段で決めます（1日に1回まで）。",
            "待機に出す間は、電池にいつも30分ぶん（1MWh）の電気を残します。待機の多くは、指示が来たら30分続けて電気を出せることが、売る時の決まりだからです。卸電力市場で充電し放電するのは、残りの3時間半ぶんです。",
            "最初の表示は、全部の市場（一次調整力・複合商品・二次・三次調整力・卸電力市場）に出し、容量市場でも落札できた場合です。「2MW の蓄電所は、どこで、いくら稼げるか」の「全部の市場」と同じ数です。チェックを外すと、その市場に出さなかった場合の額に変わります。市場を増やすと、かえって額が減る月や管区があります（前の日までに分かる値段だけで札を決める計算のため）。",
            "一次調整力・複合商品・二次・三次調整力の分は、待機の代金です。待機を売るだけで、電気を出さなかった場合の額で、指示で電気を出し入れした分の代金は入れていません。待機中に電気を出すと、その分は少なくなります。",
            "卸電力市場で充電しながら、同じ時間に待機にも出す形（ネガポジ）を入れています。",
            "一次調整力は、専用線が無くても出せる一次調整力のオフライン枠です。複合商品は、一次調整力・二次調整力②・三次調整力①をまとめて出す商品です。1つの値段で3つにまとめて札を出し、どれか1つで落札されれば、2MW を1回だけ数えます。札の値段は、3つの商品の前の7日の平均のうち、いちばん高い値段です。"
            "二次・三次調整力は、二次調整力②・三次調整力①・三次調整力②を、それぞれ別に出した分の合計です。どれも、アグリゲーターの簡易指令の仕組みが要ります。",
            "卸電力市場を外した時は、毎日すべての時間を需給調整市場の待機に出したとして数えています。卸電力市場だけの時は、需給調整市場に出さず、"
            "毎日1回、安い時間に充電して高い時間に放電したとして数えています（待機を売らないので、4時間ぶんを使い切ります）。",
            "電池を動かしておくために毎日卸電力市場から買う電気（1kW あたり1日 0.386kWh・その月の卸電力市場の平均の値段）は、"
            "一次調整力か複合商品を選んだ時に、選んだ色のうち、その月にいちばん大きい色から引いています。二次・三次調整力と卸電力市場だけの時は引いていません。",
            "容量市場は、2027年度向けの追加オークションの約定価格（管区ごとの値）で落札できた場合の額です。電池の期待容量（2,000kW・4時間の調整係数）で数え、どの月も同じ額です（「2MW の蓄電所は、どこで、いくら稼げるか」と同じ数です）。",
            "送電の料金・再エネ賦課金・取引所の手数料・止まる日（点検や故障）と、アグリゲーターへの手数料は引いていません。税抜です。",
            "毎月、前の月の公表データがそろったあとに、新しい月を足します。",
            "2026年12月16日に、計算を直しました。それまでは、卸電力市場で電気を売り切った後の電池の残りを見ずに、待機を売れる形で数えていました。電池にいつも30分ぶんの電気を残す形に替え、2025年4月からの全部の月を数え直しました。",
            "2026年12月20日に、計算を直しました。札の値段が、その管区で落札されたいちばん高い値段を超えた時に、ほかの管区とまとめて買う範囲で買う量が足りているかを見ずに、落札されたとして数えていた所がありました。"
            "2025年4月からの全部の月を数え直しました。直近12か月（2025年12月〜2026年11月）の合計で、北海道と北陸が約1%下がり、ほかの管区はほぼ同じです。",
            "2026年12月26日に、計算を直しました。取引所の「複合」の表は、一次調整力から三次調整力①までの落札をまとめた集計です。それまでは、これを別の商品として足し、二重に数えていました。"
            "いまは、2MW の蓄電所が1つの値段で3つの商品にまとめて札を出し、どれか1つで落札されれば、1回だけ数えます。2025年4月からの全部の月を数え直しました。"
            "直近12か月（2025年12月〜2026年11月）の合計は、北海道で約6%下がり、ほかの8つの管区の変わりは0.5%以内です。"
            "北海道は、2025年6〜8月は約25〜44%上がり、2025年11月〜2026年3月は約15〜33%下がりました。ほかの管区も、月によっては最大で約9%動きました（2026年11月は、北陸が約8%上がり、東北が約5%下がりました）。",
        ],
        "src_h": "出どころ",
        "more": "どの管区でどう稼ぐか、手元にいくら残るかは、",
        "more_link": "「2MW の蓄電所は、どこで、いくら稼げるか」",
        "more_end": " で詳しく書いています。",
        "bid": "申し込む値段を上げると、買われる回数がどれだけ減ったかは、",
        "bid_link": "「値段の上限」の図",
        "bid_end": " で、管区と月を選んで見られます。",
        "cite": "数字と図は、出典（サイエンスエックス「管区ごとの、蓄電所の毎月の売上」）を書けばそのままお使いいただけます（<a href=\"/press\">引用・転載ガイド</a>）。",
        "noscript": "この頁の棒の図は JavaScript で描いています。",
        "total": "合計",
        "hint": "棒に指を置くか押すと、内訳が出ます。",
        "minus": "マイナス",
    },
    "en": {
        "title": "Monthly Revenue of a Battery Storage Plant by Grid Area in Japan | ScienceX",
        "desc": ("What one 2MW / 8MWh battery storage plant earns each month in each of Japan's nine grid areas (our calculation, selling into every market, before charges). "
                 "Tick primary reserve, composite product, secondary and tertiary reserve, wholesale power and capacity market to grow or shrink the coloured bars. Updated monthly from EPRX, JEPX and OCCTO data."),
        "h1": "Monthly revenue of a battery storage plant, by grid area",
        "label": "Market Research",
        "upd": "Updated monthly",
        "upd_on": "Updated ",
        "lead": ("Our calculation of what one 2MW / 8MWh battery storage plant earns each month in each grid area, selling into every market (before charges, excluding tax). "
                 "Untick or tick the markets it sells into and the bars shrink or grow."),
        "checks": ["Primary Reserve", "Composite product", "Secondary & tertiary reserve", "Wholesale power market", "Capacity market"],
        "checks_h": "Markets",
        "view_month": "Pick a month, compare the 9 areas",
        "view_area": "Pick an area, see it month by month",
        "prev": "Previous month", "next": "Next month", "month_sel": "Month",
        "unit": "¥ million / month",
        "crumb": [("Home", "/en"), ("Market Research", "/en/research"), ("How much can a 2MW battery storage plant earn?", "/en/column-bess-earnings"), ("Monthly revenue by grid area", "/en/research/earnings")],
        "notes_h": "How we count, and sources",
        "notes": [
            "This is our calculation. Each day we assume bids are placed using only prices known by the day before. The bid price in the balancing market is the "
            "average clearing price of the same time block over the previous 7 days. When a bid is above the top price cleared in that area, we count it as cleared only when the wider range bought together with other areas is still short of its volume. The hours to charge and discharge in the wholesale market are set from the previous day's prices (at most once a day).",
            "While standing by, the battery always keeps 30 minutes' worth of electricity (1MWh), because most kinds of standby must be able to keep delivering for 30 minutes once instructed. What it charges and discharges in the wholesale market is the remaining three and a half hours' worth.",
            "The first view is the plant selling into every market (primary reserve, composite product, secondary and tertiary reserve, wholesale power) and also winning in the capacity market. "
            "It is the same figure as “every market” in “Where, and how much, can a 2MW battery storage plant earn?”. Unticking a market shows what the plant earns without it. Adding a market can lower the amount in some months and areas (the calculation sets bids using only prices known by the day before).",
            "Primary Reserve, Composite product and Secondary & tertiary reserve revenue is the payment for standing by. It assumes the plant only stands by and delivers no energy; "
            "payment for energy delivered on instruction is not included. Delivering energy while standing by would reduce these amounts.",
            "We include charging in the wholesale market while standing by in the balancing market at the same time (“nega-posi”).",
            "Primary Reserve is the offline slot of primary reserve, which needs no dedicated line. The Composite product bundles primary reserve, secondary reserve 2 and tertiary reserve 1. We place one bid at one price for all three, and if any one of them clears, we count the 2MW once. The bid price is the highest of the three products' averages over the previous 7 days. "
            "Secondary & tertiary reserve is the total of secondary reserve 2, tertiary reserve 1 and tertiary reserve 2, each sold separately. All of them need an aggregator's simplified dispatch system.",
            "With the wholesale market unticked, every hour of every day goes to standing by in the balancing market. With only the wholesale market ticked, the battery charges once in cheap hours and discharges in dear hours each day, with no balancing market (it uses the full 4 hours, as it sells no standby).",
            "The electricity bought every day from the wholesale market to keep the battery running (0.386 kWh per kW per day, at that month's average wholesale price) "
            "is deducted, when Primary Reserve or Composite product is ticked, from whichever ticked colour is largest that month. It is not deducted when only Secondary & tertiary reserve and wholesale power are ticked.",
            "Capacity market is the amount if the plant wins at the clearing price of the supplementary auction for fiscal 2027 (area price). It is counted on the battery's expected capacity (2,000 kW × the 4-hour adjustment factor) "
            "and is the same every month (the same figure as in “Where, and how much, can a 2MW battery storage plant earn?”).",
            "Network charges, the renewable energy surcharge, exchange fees, days out of service (inspection or faults) and aggregator fees are not deducted. Excluding tax.",
            "A new month is added each month once the previous month's published data are complete.",
            "We corrected the calculation on 16 December 2026. Until then, we counted standby as sold without checking how much electricity was left after the battery had sold out in the wholesale market. We changed it so that the battery always keeps 30 minutes' worth of electricity, and recounted every month from April 2025.",
            "We corrected the calculation on 20 December 2026. When a bid was above the top price cleared in its area, we had in some cases counted it as cleared without checking whether the wider range bought together with other areas was still short of its volume. "
            "We recounted every month from April 2025. Over the latest 12 months (December 2025 to November 2026), Hokkaido and Hokuriku fell by about 1% in total, and the other areas are almost unchanged.",
            "We corrected the calculation on 26 December 2026. The exchange's table of “composite” products is a total of all awards from primary reserve to tertiary reserve 1. Until then, we added it as a separate product, which counted the same awards twice. "
            "Now the 2MW plant places one bid at one price for three products together, and if any one of them clears, we count it once. We recounted every month from April 2025. "
            "Over the latest 12 months (December 2025 to November 2026), the total fell by about 6% in Hokkaido and changed by no more than 0.5% in the other eight areas. "
            "In Hokkaido, June to August 2025 rose by about 25–44% and November 2025 to March 2026 fell by about 15–33%. Other areas also moved by up to about 9% in some months (in November 2026, Hokuriku rose by about 8% and Tohoku fell by about 5%).",
        ],
        "src_h": "Sources",
        "more": "How each area earns, and what is left after charges: ",
        "more_link": "“Where, and how much, can a 2MW battery storage plant earn?”",
        "more_end": ".",
        "bid": "How much less often offers were bought at higher prices, by area and month: ",
        "bid_link": "the figure under “The price cap”",
        "bid_end": ".",
        "cite": "Figures may be used as they are with the source credited (ScienceX, “Monthly revenue of a battery storage plant, by grid area”; <a href=\"/en/press\">citation guide</a>).",
        "noscript": "The bar chart on this page is drawn with JavaScript.",
        "total": "Total",
        "hint": "Hover over or tap a bar for the breakdown.",
        "minus": "minus",
    },
}

CSS = """
.er-updrow{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:0 0 10px}
.er-updrow .er-upd{display:inline-block;font-size:12px;font-weight:700;line-height:1.6;color:#0F7A52;background:#E6F4EE;border-radius:999px;padding:0 9px;white-space:nowrap}
.er-updrow .er-upd-d{font-size:12px;font-weight:700;color:#4A5568;white-space:nowrap}
.er-wrap{max-width:1040px;--lw:3.6em;--tw:7.4em}
.er-wrap [hidden]{display:none!important}
html[lang="en"] .er-wrap{--tw:6.6em}
.er-ctl{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;margin:4px 0 14px}
.er-ctl-h{font-size:.82rem;color:var(--text-2);font-weight:700;margin-right:2px}
.er-chk{display:inline-flex;align-items:center;gap:8px;padding:8px 14px;border:1.5px solid #D2DCF2;border-radius:999px;background:#fff;cursor:pointer;font-size:.9rem;font-weight:700;color:#1F2A48;user-select:none;line-height:1.3}
.er-chk input{position:absolute;opacity:0;width:1px;height:1px}
.er-chk .sw{width:16px;height:16px;border-radius:4px;flex:none;border:1px solid rgba(0,0,0,.08)}
.er-chk .tick{width:16px;height:16px;border-radius:4px;border:1.5px solid #9AA6BF;flex:none;display:inline-flex;align-items:center;justify-content:center;font-size:12px;line-height:1;color:#fff;background:#fff}
.er-chk input:checked~.tick{background:#1F2A48;border-color:#1F2A48}
.er-chk input:checked~.tick::after{content:"\\2713"}
.er-chk input:not(:checked)~.sw{opacity:.35}
.er-chk:has(input:not(:checked)){color:#8C8C8C;border-color:#E3E8F2}
.er-chk input:focus-visible~.tick{outline:2px solid #1F2A48;outline-offset:2px}
.er-tabs{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 12px}
.er-tab{padding:9px 16px;border:1.5px solid #D2DCF2;border-radius:10px;background:#fff;font:inherit;font-size:.9rem;font-weight:700;color:#1F2A48;cursor:pointer}
.er-tab[aria-selected="true"]{background:#1F2A48;border-color:#1F2A48;color:#fff}
.er-tab:focus-visible,.er-nav button:focus-visible,.er-area:focus-visible,.er-nav select:focus-visible{outline:2px solid #1F2A48;outline-offset:2px}
.er-nav{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 12px}
.er-nav button{width:40px;height:40px;border:1.5px solid #D2DCF2;border-radius:10px;background:#fff;font-size:1rem;color:#1F2A48;cursor:pointer}
.er-nav button:disabled{opacity:.35;cursor:default}
.er-nav select{height:40px;padding:0 10px;border:1.5px solid #D2DCF2;border-radius:10px;background:#fff;font:inherit;font-size:.95rem;font-weight:700;color:#1F2A48}
.er-areas{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
.er-area{padding:7px 12px;border:1.5px solid #D2DCF2;border-radius:999px;background:#fff;font:inherit;font-size:.86rem;font-weight:700;color:#1F2A48;cursor:pointer}
.er-area[aria-pressed="true"]{background:#1F2A48;border-color:#1F2A48;color:#fff}
.er-card{background:#fff;border:1px solid #E3E8F2;border-radius:18px;box-shadow:0 8px 22px rgba(31,42,72,.06);padding:18px 18px 12px;position:relative}
.er-cap{font-size:.95rem;font-weight:700;color:#1F2A48;margin:0 0 2px}
.er-sub{font-size:.8rem;color:var(--text-3);margin:0 0 8px}
.er-axis{display:grid;grid-template-columns:var(--lw) 1fr var(--tw);gap:8px;font-size:.72rem;color:var(--text-3);height:18px}
.er-ticks{position:relative}
.er-ticks span{position:absolute;top:0;transform:translateX(-50%);white-space:nowrap;transition:left .4s ease}
.er-rows{list-style:none;padding:0;margin:0}
.er-row{display:grid;grid-template-columns:var(--lw) 1fr var(--tw);gap:8px;align-items:center;min-height:34px;padding:3px 0;border-radius:8px;cursor:default;outline:none}
.er-row:hover,.er-row:focus-visible,.er-row.on{background:#EEF0F5}
.er-row:focus-visible{box-shadow:0 0 0 2px #1F2A48}
.er-lab{font-size:.86rem;font-weight:700;color:#1F2A48;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding-left:4px}
.er-track{position:relative;height:22px}
.er-grid{position:absolute;top:-3px;bottom:-3px;width:1px;background:#EEF1F6;transition:left .4s ease}
.er-zero{position:absolute;top:-5px;bottom:-5px;width:1.5px;background:#9AA6BF;transition:left .4s ease}
.er-seg{position:absolute;top:0;height:100%;transition:left .4s ease,width .4s ease;border-right:1px solid #fff}
.er-seg.s0{background:#257de0}.er-seg.s1{background:#00b894}.er-seg.s2{background:#f47230}.er-seg.s3{background:#4a4a4a}
.er-seg.s4,.er-chk .sw.s4{background:#0E7490}
.er-chk .sw.s0{background:#257de0}.er-chk .sw.s1{background:#00b894}.er-chk .sw.s2{background:#f47230}.er-chk .sw.s3{background:#4a4a4a}
.er-tot{font-size:.86rem;font-weight:700;color:#B0247E;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.er-tip{position:absolute;z-index:5;pointer-events:none;background:#fff;border:1px solid #D2DCF2;border-radius:12px;box-shadow:0 12px 28px rgba(31,42,72,.16);padding:10px 14px;font-size:.82rem;line-height:1.7;min-width:200px;opacity:0;transition:opacity .12s}
.er-tip.show{opacity:1}
.er-tip .h{font-weight:700;color:#1F2A48;margin-bottom:2px}
.er-tip .r{display:flex;align-items:center;gap:8px}
.er-tip .r i{width:14px;height:3px;border-radius:2px;flex:none}
.er-tip .r b{margin-left:auto;font-variant-numeric:tabular-nums;color:#1F2A48}
.er-tip .r.off{color:#B0B6C0}
.er-tip .r.off b{color:#B0B6C0;font-weight:400}
.er-tip .t{border-top:1px solid #E3E8F2;margin-top:4px;padding-top:4px;font-weight:700;display:flex;color:#B0247E}
.er-tip .t b{margin-left:auto}
.er-hint{font-size:.78rem;color:var(--text-3);margin:8px 0 0}
.er-notes{max-width:760px;padding-left:1.2em;margin:0;font-size:.86rem;line-height:1.9;color:#24304A}
.er-notes li{margin:4px 0}
.er-src{list-style:none;padding:0;margin:8px 0 0;font-size:.84rem;line-height:1.9}
.er-src a,.er-more a{color:#1F2A48;font-weight:600;text-decoration:none;border-bottom:1px solid #C49A3C}
.er-more{font-size:.9rem;line-height:1.9;margin:16px 0 0;max-width:760px}
@media(max-width:640px){.er-wrap{--tw:6.4em}.er-card{padding:14px 10px 10px;border-radius:14px}.er-chk{padding:7px 11px;font-size:.84rem}.er-tab{font-size:.84rem;padding:8px 12px}.er-lab{font-size:.8rem}.er-tot{font-size:.8rem}}
@media(prefers-reduced-motion:reduce){.er-seg,.er-grid,.er-zero,.er-ticks span{transition:none}}
"""

JS = r"""
(function(){
var D=JSON.parse(document.getElementById('er-data').textContent);
var L=JSON.parse(document.getElementById('er-text').textContent);
var EN=document.documentElement.lang==='en';
var COL=['#257de0','#00b894','#f47230','#4a4a4a','#0E7490'];
var COMBOS=D.combos;
var NK=5;
var on=[true,true,true,true,true];
var view='month', mi=D.months.length-1, ai=0;
var root=document.getElementById('er');
var rowsEl=root.querySelector('.er-rows'), ticksEl=root.querySelector('.er-ticks'), tip=root.querySelector('.er-tip');
var capEl=root.querySelector('.er-cap'), subEl=root.querySelector('.er-sub');
var sel=root.querySelector('.er-nav select'), prevB=root.querySelector('.er-prev'), nextB=root.querySelector('.er-next');
function ymLabel(ym,short){var y=+ym.slice(0,4),m=+ym.slice(5,7);
  if(EN){var M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];return M[m-1]+' '+(short?String(y).slice(2):y);}
  return (short?String(y).slice(2):y)+'年'+m+'月';}
function fmt(v){ if(EN){return (v<0?'−':'')+'¥'+(Math.abs(v)/100).toFixed(1)+'m';}
  var r=Math.round(Math.abs(v));return (v<0?'−':'')+r.toLocaleString('ja-JP')+'万円';}
function vals(ym,a){var d=D.data[ym][a];var k=(on[0]?'1':'0')+(on[1]?'1':'0')+(on[2]?'1':'0')+(on[3]?'1':'0');
  var s=(k==='0000')?[0,0,0,0]:d.c[k];var cap=on[4]?d.cap:0;return [s[0],s[1],s[2],s[3],cap];}
function allVals(ym,a){var d=D.data[ym][a],out=[];COMBOS.forEach(function(k){var s=d.c[k];out.push([s[0],s[1],s[2],s[3],d.cap]);});return out;}
function items(){ if(view==='month'){return D.areas.map(function(x,i){return {ym:D.months[mi],a:i,label:EN?x.en:x.ja};});}
  return D.months.map(function(ym){return {ym:ym,a:ai,label:ymLabel(ym,true)};});}
var dom=null;
function domain(list){var lo=0,hi=0;list.forEach(function(it){allVals(it.ym,it.a).forEach(function(v){var p=0,n=0;v.forEach(function(x){if(x>0)p+=x;else n+=x;});if(p>hi)hi=p;if(n<lo)lo=n;});});
  if(lo>-0.03*(hi||1))lo=0; // 数万円ほどの丸めのマイナスで目盛りを左へ広げない（その分は0に寄せて描く）
  var span=hi-lo||1,raw=span/4,mag=Math.pow(10,Math.floor(Math.log10(raw))),st=[1,2,2.5,5,10].map(function(x){return x*mag;}).find(function(x){return x>=raw;})||10*mag;
  return {lo:Math.floor(lo/st)*st,hi:Math.ceil(hi/st)*st,st:st};}
function pct(v){return (v-dom.lo)/(dom.hi-dom.lo)*100;}
function scopeDomain(){ // 目盛りは、いま並べている棒の全部の組み合わせの最大（チェックの入れ外しでは目盛りを動かさず、棒だけが伸び縮みする）
  dom=domain(items());}
function drawTicks(){ticksEl.textContent='';var grids=[];for(var v=dom.lo;v<=dom.hi+1e-9;v+=dom.st){var s=document.createElement('span');s.style.left=pct(v)+'%';s.textContent=EN?(v/100).toFixed(v%100?1:0):Math.round(v).toLocaleString('ja-JP');ticksEl.appendChild(s);grids.push(pct(v));}
  return grids;}
var rowNodes=[];
function rescale(){var grids=drawTicks();rowNodes.forEach(function(r){var tr=r.segs[0].parentNode;r.grids.forEach(function(g){g.remove();});
  var gs=[];grids.forEach(function(g){var gl=document.createElement('i');gl.className='er-grid';gl.style.left=g+'%';tr.insertBefore(gl,tr.firstChild);gs.push(gl);});r.grids=gs;});}
function build(){rowsEl.textContent='';rowNodes=[];var list=items();var grids=drawTicks();
  root.style.setProperty('--lw',view==='month'?(EN?'5.6em':'3.6em'):(EN?'4.4em':'5em'));
  list.forEach(function(it,idx){var li=document.createElement('li');li.className='er-row';li.tabIndex=0;
    var lab=document.createElement('span');lab.className='er-lab';lab.textContent=it.label;
    var tr=document.createElement('span');tr.className='er-track';
    grids.forEach(function(g){var gl=document.createElement('i');gl.className='er-grid';gl.style.left=g+'%';tr.appendChild(gl);});
    var segs=[];for(var k=0;k<NK;k++){var sg=document.createElement('i');sg.className='er-seg s'+k;sg.style.left=pct(0)+'%';sg.style.width='0%';tr.appendChild(sg);segs.push(sg);}
    var z=document.createElement('i');z.className='er-zero';tr.appendChild(z);
    var tot=document.createElement('span');tot.className='er-tot';
    li.appendChild(lab);li.appendChild(tr);li.appendChild(tot);rowsEl.appendChild(li);
    li.addEventListener('pointerenter',function(){showTip(idx);});li.addEventListener('pointerleave',hideTip);
    li.addEventListener('focus',function(){showTip(idx);});li.addEventListener('blur',hideTip);
    li.addEventListener('click',function(){showTip(idx);});
    rowNodes.push({li:li,segs:segs,tot:tot,zero:z,it:it,grids:Array.prototype.slice.call(tr.querySelectorAll('.er-grid'))});});
  requestAnimationFrame(update);}
function update(){var list=items();
  rowNodes.forEach(function(r,i){r.it=list[i];var v=vals(r.it.ym,r.it.a);var pos=0,neg=0,z=pct(0);
    for(var k=0;k<NK;k++){var x=(dom.lo===0&&v[k]<0)?0:v[k],sg=r.segs[k];
      if(x>=0){sg.style.left=pct(pos)+'%';sg.style.width=(pct(pos+x)-pct(pos))+'%';pos+=x;}
      else{sg.style.left=pct(neg+x)+'%';sg.style.width=(pct(neg)-pct(neg+x))+'%';neg+=x;}}
    r.zero.style.left=z+'%';
    var t=v[0]+v[1]+v[2]+v[3]+v[4];r.tot.textContent=(EN?'':'月')+fmt(t)+(EN?'/mo':'');
    r.li.setAttribute('aria-label',describe(r.it,v,t));});
  capEl.textContent=view==='month'?(EN?ymLabel(D.months[mi])+': the 9 grid areas':ymLabel(D.months[mi])+'・9つの管区'):(EN?D.areas[ai].en+', month by month':D.areas[ai].ja+'・月ごと');
  subEl.textContent=L.unit_note;
  if(sel){sel.value=String(mi);}if(prevB){prevB.disabled=mi<=0;nextB.disabled=mi>=D.months.length-1;}
  if(tipIdx!=null)showTip(tipIdx);}
function describe(it,v,t){var who=view==='month'?(EN?D.areas[it.a].en:D.areas[it.a].ja):ymLabel(it.ym);var parts=[];
  for(var k=0;k<NK;k++){if(on[k])parts.push(L.checks[k]+' '+fmt(v[k]));}
  return who+' '+L.total+' '+fmt(t)+(parts.length?'（'.replace('（',EN?' (':'（')+parts.join(EN?', ':'・')+(EN?')':'）'):'');}
var tipIdx=null;
function showTip(idx){tipIdx=idx;var r=rowNodes[idx];if(!r)return;rowNodes.forEach(function(x,j){x.li.classList.toggle('on',j===idx);});
  var v=vals(r.it.ym,r.it.a),d=D.data[r.it.ym][r.it.a];tip.textContent='';
  var h=document.createElement('div');h.className='h';h.textContent=(view==='month'?(EN?D.areas[r.it.a].en:D.areas[r.it.a].ja)+'  '+ymLabel(r.it.ym):(EN?D.areas[r.it.a].en:D.areas[r.it.a].ja)+'  '+ymLabel(r.it.ym));tip.appendChild(h);
  for(var k=0;k<NK;k++){var row=document.createElement('div');row.className='r'+(on[k]?'':' off');var i=document.createElement('i');i.style.background=COL[k];var s=document.createElement('span');s.textContent=L.checks[k];var b=document.createElement('b');
    b.textContent=on[k]?fmt(v[k]):'—';
    row.appendChild(i);row.appendChild(s);row.appendChild(b);tip.appendChild(row);}
  var tt=document.createElement('div');tt.className='t';var ts=document.createElement('span');ts.textContent=L.total;var tb=document.createElement('b');tb.textContent=(EN?'':'月')+fmt(v[0]+v[1]+v[2]+v[3]+v[4])+(EN?'/mo':'');tt.appendChild(ts);tt.appendChild(tb);tip.appendChild(tt);
  var card=root.querySelector('.er-card').getBoundingClientRect(),rr=r.li.getBoundingClientRect();
  var top=rr.bottom-card.top+6;if(top+tip.offsetHeight>card.height&&rr.top-card.top-tip.offsetHeight-6>0)top=rr.top-card.top-tip.offsetHeight-6;
  var left=Math.min(Math.max(8,(rr.width-tip.offsetWidth)/2+ (rr.left-card.left)),card.width-tip.offsetWidth-8);
  tip.style.top=top+'px';tip.style.left=Math.max(8,left)+'px';tip.classList.add('show');}
function hideTip(){tipIdx=null;tip.classList.remove('show');rowNodes.forEach(function(x){x.li.classList.remove('on');});}
root.querySelectorAll('.er-chk input').forEach(function(inp,k){inp.checked=on[k];inp.addEventListener('change',function(){on[k]=inp.checked;update();});});
root.querySelectorAll('.er-tab').forEach(function(b){b.addEventListener('click',function(){view=b.getAttribute('data-view');
  root.querySelectorAll('.er-tab').forEach(function(x){x.setAttribute('aria-selected',x===b?'true':'false');});
  root.querySelector('.er-nav').hidden=view!=='month';root.querySelector('.er-areas').hidden=view!=='area';hideTip();scopeDomain();build();});});
D.months.forEach(function(ym,i){var o=document.createElement('option');o.value=String(i);o.textContent=ymLabel(ym);sel.appendChild(o);});
function goMonth(i){mi=i;scopeDomain();rescale();update();}
sel.addEventListener('change',function(){goMonth(+sel.value);});
prevB.addEventListener('click',function(){if(mi>0)goMonth(mi-1);});nextB.addEventListener('click',function(){if(mi<D.months.length-1)goMonth(mi+1);});
var ab=root.querySelector('.er-areas');D.areas.forEach(function(x,i){var b=document.createElement('button');b.type='button';b.className='er-area';b.textContent=EN?x.en:x.ja;b.setAttribute('aria-pressed',i===ai?'true':'false');
  b.addEventListener('click',function(){ai=i;ab.querySelectorAll('.er-area').forEach(function(y,j){y.setAttribute('aria-pressed',j===ai?'true':'false');});hideTip();scopeDomain();build();});ab.appendChild(b);});
document.addEventListener('keydown',function(e){if(e.key==='Escape')hideTip();});
document.addEventListener('pointerdown',function(e){if(!root.contains(e.target))hideTip();});
scopeDomain();build();
})();
"""


def load():
    with open(DATA, encoding="utf-8") as fh:
        d = json.load(fh)
    assert [a["ja"] for a in d["areas"]] == AREA_ORDER, "管区の並びが決まった順と違う"
    assert d["months"] == sorted(d["data"]), "months と data の月が合わない"
    for ym, rows in d["data"].items():
        assert re.match(r"^\d{4}-\d{2}$", ym)
        assert len(rows) == 9
        for r in rows:
            assert sorted(r["c"]) == sorted(COMBOS), ym
            assert all(len(v) == 4 for v in r["c"].values())
            assert isinstance(r["cap"], (int, float)), ym
    return d


def ym_ja(ym):
    return f"{int(ym[:4])}年{int(ym[5:])}月"


def ym_en(ym):
    m = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][int(ym[5:]) - 1]
    return f"{m} {ym[:4]}"


def modified(d):
    """lastmod＝data.json を作った日（built_at の日付）。"""
    return (d.get("built_at") or datetime.date.today().isoformat())[:10]


def jsonld(d, lang):
    J = lang == "ja"
    t = T[lang]
    url = BASE + PATH[lang]
    org = bmd.ORG if J else bmd.EN_ORG
    m0, m1 = d["months"][0], d["months"][-1]
    ds = {"@context": "https://schema.org", "@type": "Dataset", "@id": url + "#dataset", "name": t["h1"], "description": t["desc"], "url": url,
          "inLanguage": lang, "creator": org, "publisher": org, "isAccessibleForFree": True, "dateModified": modified(d),
          "temporalCoverage": f"{m0}/{m1}", "spatialCoverage": {"@type": "Place", "name": "日本（9つの管区）" if J else "Japan (9 grid areas)"},
          "measurementTechnique": ("EPRX・JEPX・OCCTO の公表データから当社が計算（2MW・8MWh の蓄電所1基・料金を引く前）" if J else
                                   "Calculated by ScienceX from EPRX, JEPX and OCCTO published data (one 2MW / 8MWh plant, before charges)"),
          "isBasedOn": [u for u, _a, _b in SOURCES],
          "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": BASE + "/research/earnings/data.json"}],
          "creditText": (f"出典: サイエンスエックス「{t['h1']}」{url}" if J else f"Source: ScienceX, “{t['h1']}”, {url}")}
    return "\n".join([bmd.ld(ds), bmd.ld(bmd.crumbs([(n, BASE + u) for n, u in t["crumb"]]))])


def page_head(lang, d):
    t = T[lang]
    path, alt = PATH[lang], PATH["en" if lang == "ja" else "ja"]
    url, alt_url = BASE + path, BASE + alt
    h = bmd.head(t["title"], t["desc"], path, jsonld(d, lang))
    me, other = ("ja", "en") if lang == "ja" else ("en", "ja")
    h = h.replace(f'<link rel="alternate" hreflang="ja" href="{url}">',
                  f'<link rel="alternate" hreflang="{me}" href="{url}">\n<link rel="alternate" hreflang="{other}" href="{alt_url}">', 1)
    if lang == "en":
        h = (h.replace('<html lang="ja">', '<html lang="en">', 1).replace('content="ja_JP"', 'content="en_US"', 1)
             .replace(f"{BASE}/img/ogp-m.png", f"{BASE}/img/ogp-m-en.png"))
    return h.replace("</style>", CSS + "</style>", 1)


MARKET_BOX = {
    "ja": """<!-- scix-column-cta : 主＝蓄電所マーケット -->
<div style="max-width:760px;margin:48px auto 0;padding:32px 28px;background:#F5F5F3;border:1px solid #E6E6E6;border-radius:8px;font-family:'Noto Sans JP',sans-serif">
  <h3 style="font-family:'Noto Sans JP',sans-serif;color:#1F2A48;font-size:1.12em;font-weight:600;margin:0 0 10px;line-height:1.55;text-align:center">いま売りに出ている系統用蓄電所の案件を、案件ごとに確かめられます</h3>
  <p style="color:#555555;font-size:14px;line-height:1.9;margin:0 0 22px;text-align:center">当社が扱うのは、接続検討の回答が出た案件です。案件名・県と市区町村・規模・電力の手続きの段・写真まで、登録なしで見られます。</p>
  <div style="text-align:center">
    <a target="_top" href="https://dealroom.scix.co.jp/" data-cta="body" data-cta-target="market" style="display:inline-block;background:#C49A3C;color:#1F2A48;font-weight:700;font-size:14px;padding:13px 30px;border-radius:4px;text-decoration:none">蓄電所マーケットで案件を見る →</a>
    <p style="color:#8C8C8C;font-size:12.5px;line-height:1.8;margin:10px 0 0">蓄電所マーケットの案件一覧が開きます。登録なしで見られます。価格と資料は無料登録のあとです。</p>
  </div>
  <div style="margin-top:24px;padding-top:20px;border-top:1px solid #E6E6E6">
    <p style="color:#555555;font-size:12.5px;line-height:1.85;margin:0">買う側の手順は <a target="_top" href="https://www.scix.co.jp/transfer" style="color:#1F2A48;font-weight:600;text-decoration:none;border-bottom:1px solid #C49A3C">案件を買う</a>（資料・QA・面談・書面・条件合意・契約の順と、確かめる項目）。接続検討の回答が出た案件をお持ちで売りたい方は <a target="_top" href="https://www.scix.co.jp/sell-form" style="color:#1F2A48;font-weight:600;text-decoration:none;border-bottom:1px solid #C49A3C">案件の無料査定を依頼する</a> へ。</p>
  </div>
</div>
""",
    "en": """<!-- scix-column-cta : primary = Chikudensho Market -->
<div style="max-width:760px;margin:48px auto 0;padding:32px 28px;background:#F5F5F3;border:1px solid #E6E6E6;border-radius:8px;font-family:'Noto Sans JP',sans-serif">
  <h3 style="font-family:'Noto Sans JP',sans-serif;color:#1F2A48;font-size:1.12em;font-weight:600;margin:0 0 10px;line-height:1.55;text-align:center">Grid-scale battery projects now for sale in Japan: check them one by one</h3>
  <p style="color:#555555;font-size:14px;line-height:1.9;margin:0 0 22px;text-align:center">We handle projects that already have a connection study reply. We publish the prefecture, size, expected grid connection and progress of each, without registration on Chikudensho Market.</p>
  <div style="text-align:center">
    <a target="_top" href="https://dealroom.scix.co.jp/en" data-cta="body" data-cta-target="market" style="display:inline-block;background:#C49A3C;color:#1F2A48;font-weight:700;font-size:14px;padding:13px 30px;border-radius:4px;text-decoration:none">Browse projects on Chikudensho Market &rarr;</a>
    <p style="color:#8C8C8C;font-size:12.5px;line-height:1.8;margin:10px 0 0">Browse without registering; prices and documents are available after free registration.</p>
  </div>
  <div style="margin-top:24px;padding-top:20px;border-top:1px solid #E6E6E6">
    <p style="color:#555555;font-size:12.5px;line-height:1.85;margin:0">Looking for something specific? <a target="_top" href="https://www.scix.co.jp/en/contact" style="color:#1F2A48;font-weight:600;text-decoration:none;border-bottom:1px solid #C49A3C">Tell us what you are looking for</a>.</p>
  </div>
</div>
""",
}


def render(d, lang):
    J = lang == "ja"
    t = T[lang]
    m0, m1 = d["months"][0], d["months"][-1]
    rng = f"{ym_ja(m0)}〜{ym_ja(m1)}" if J else f"{ym_en(m0)} to {ym_en(m1)}"
    text = {"checks": t["checks"], "total": t["total"],
            "unit_note": (f"万円/月・2MW・8MWh の蓄電所1基・料金を引く前・税抜（{rng}）" if J else
                          f"¥ million per month, one 2MW / 8MWh plant, before charges, excluding tax ({rng})")}
    checks = "".join(
        f'<label class="er-chk"><input type="checkbox" checked aria-label="{_esc(t["checks"][k])}">'
        f'<span class="tick" aria-hidden="true"></span><span class="sw s{k}" aria-hidden="true"></span>{_esc(t["checks"][k])}</label>' for k in range(5))
    notes = "".join(f"<li>{_esc(n)}</li>" for n in t["notes"])
    srcs = "".join(f'<li><a href="{u}" rel="noopener" target="_blank">{_esc(a if J else b)}</a></li>' for u, a, b in SOURCES)
    other = PATH["en" if J else "ja"]
    data_js = json.dumps({"months": d["months"], "areas": d["areas"], "combos": COMBOS, "data": d["data"]}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    text_js = json.dumps(text, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    lm = modified(d)
    upd = (f'\n  <div class="er-updrow"><span class="er-upd">{_esc(t["upd"])}</span><time class="er-upd-d" datetime="{lm}">{_esc(t["upd_on"])}'
           f'{lm.replace("-", ".") if J else datetime.date.fromisoformat(lm).strftime("%b %-d, %Y")}</time></div>')
    body = f"""{pillar_tabs(lang)}
{bmd.nav_crumbs(t["crumb"])}
<section class="hero"><div class="container">
  <div class="section-label">{_esc(t["label"])}</div>{upd}
  <h1>{_esc(t["h1"])}</h1>
  <p>{_esc(t["lead"])}{' （<a href="' + other + '" hreflang="en">English</a>）' if J else ' (<a href="' + other + '" hreflang="ja">日本語</a>)'}</p>
</div></section>
<section class="md"><div class="container er-wrap" id="er">
  <div class="er-ctl" role="group" aria-label="{_esc(t["checks_h"])}"><span class="er-ctl-h">{_esc(t["checks_h"])}</span>{checks}</div>
  <div class="er-tabs" role="tablist">
    <button type="button" class="er-tab" role="tab" data-view="month" aria-selected="true">{_esc(t["view_month"])}</button>
    <button type="button" class="er-tab" role="tab" data-view="area" aria-selected="false">{_esc(t["view_area"])}</button>
  </div>
  <div class="er-nav"><button type="button" class="er-prev" aria-label="{_esc(t["prev"])}">&#9664;</button><select aria-label="{_esc(t["month_sel"])}"></select><button type="button" class="er-next" aria-label="{_esc(t["next"])}">&#9654;</button></div>
  <div class="er-areas" hidden></div>
  <div class="er-card">
    <p class="er-cap"></p>
    <p class="er-sub"></p>
    <div class="er-axis" aria-hidden="true"><span></span><span class="er-ticks"></span><span></span></div>
    <ul class="er-rows"></ul>
    <div class="er-tip" role="status" aria-live="polite"></div>
  </div>
  <p class="er-hint">{_esc(t["hint"])}</p>
  <noscript><p class="md-note">{_esc(t["noscript"])}</p></noscript>
</div></section>
<section class="md"><div class="container">
  <h2 class="md-h">{_esc(t["notes_h"])}</h2>
  <ul class="er-notes">{notes}</ul>
  <p class="er-more">{_esc(t["more"])}<a href="{COLUMN[lang]}">{_esc(t["more_link"])}</a>{_esc(t["more_end"])}</p>
  <p class="er-more">{_esc(t["bid"])}<a href="{COLUMN[lang]}-markets#f56-bought">{_esc(t["bid_link"])}</a>{_esc(t["bid_end"])}</p>
  <h3 class="md-h" style="font-size:1rem;margin-top:22px">{_esc(t["src_h"])}</h3>
  <ul class="er-src">{srcs}</ul>
  <p class="md-note" style="margin-top:14px">{t["cite"]}</p>
</div></section>
{MARKET_BOX[lang]}
<div style="height:48px"></div>
{bmd.FOOTER if J else bmd.EN_FOOTER}
<script type="application/json" id="er-data">{data_js}</script>
<script type="application/json" id="er-text">{text_js}</script>
<script>{JS}</script>
</body>
</html>
"""
    return page_head(lang, d) + body


def sync_sitemap(text, d):
    lm = modified(d)

    def line(path, alt, lang, prio):
        u, a = BASE + path, BASE + alt
        other = "en" if lang == "ja" else "ja"
        return u, (f'  <url><loc>{u}</loc><xhtml:link rel="alternate" hreflang="{lang}" href="{u}"/><xhtml:link rel="alternate" hreflang="{other}" href="{a}"/>'
                   f'<priority>{prio}</priority><lastmod>{lm}</lastmod></url>\n')
    for u, ln in (line(PATH["ja"], PATH["en"], "ja", "0.8"), line(PATH["en"], PATH["ja"], "en", "0.7")):
        pat = re.compile(r"  <url><loc>" + re.escape(u) + r"</loc>.*?</url>\n")
        if pat.search(text):
            text = pat.sub(lambda _m, ln=ln: ln, text, count=1)
        else:
            text = text.replace("</urlset>", ln + "</urlset>", 1)
    return text


def outputs(d):
    pages = {"research/earnings/index.html": render(d, "ja"), "en/research/earnings/index.html": render(d, "en")}
    with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as fh:
        pages["sitemap.xml"] = sync_sitemap(fh.read(), d)
    return pages


def main():
    check = "--check" in sys.argv
    d = load()
    changed = []
    for name, text in outputs(d).items():
        path = os.path.join(ROOT, name)
        b = text.encode("utf-8")
        cur = open(path, "rb").read() if os.path.exists(path) else None
        if cur != b:
            changed.append(name)
            if not check:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as fh:
                    fh.write(b)
    if check:
        print(f"[check] 要更新 {len(changed)} ファイル" + (": " + " ".join(changed) if changed else ""))
        return 1 if changed else 0
    print(f"[ok] {len(changed)} ファイルを更新（{d['months'][0]}〜{d['months'][-1]}）" + (": " + " ".join(changed) if changed else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
