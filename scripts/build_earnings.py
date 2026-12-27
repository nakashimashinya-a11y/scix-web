#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「管区ごとの、蓄電所の毎月の売上」の頁（/research/earnings・英語 /en/research/earnings）を焼く。

2026-12-13 中島「各管区で毎月の平均的な売上を確認・比較できるところを作って」「そこでは、グラフに、１次のみ、複合商品・容量市場・卸売市場と
チェックをいれて色付き棒グラフが伸び縮みして」。

数の元: research/earnings/data.json（公表データ〔EPRX・JEPX・OCCTO〕だけから作った、管区×月×出す市場の組み合わせの売上・万円/月）。
  作るのは ~/.openclaw/workspace/bin/area_earnings_combos.py（このリポジトリの外・道具 area_benchmark.py の「平均的」と同じ決め方）。
  data.json の形: {"months": [YYYY-MM…], "areas": [{"ja","en"}×9], "data": {YYYY-MM: [{"cap": 万円, "c": {"PCSW": [一次, 複合, 二次三次, 卸]}}×9]}}
  PCSW は 一次調整力・複合商品・二次三次調整力（二次②・三次①・三次②）・卸電力市場 の on(1)/off(0)（"0000" は持たない・15通り）。
  cap（容量市場）は、その月の年度の約定価格で落札した場合の額（「2MW の蓄電所は、どこで、いくら稼げるか」と同じ・版16〔2026-12-27〕から月ごとに違う）。
2026-12-27 中島「２MWの蓄電所は市場リサーチともコラムとも違う。この位置づけ（売上シミュレーション）」「全体的に地味な部品で全然わからない。いまは解析ツールになっているから、解析ツールのボタンとして配置してくれ」:
  この頁は「売上シミュレーション」の①「試算する」（/column-bess-earnings）と同じ道具を置き、数え方と出どころの文を全部残す頁。頭の札（道具5枚＋この計算について3枚・①が光る）と
  道具は scripts/sim_earn.py（8頁を組む column56/台本/c56build.py と同じ物）、動きは /sim.js・/sim-earn.js、見た目は theme.css の末尾の sim-。住所は変えない。
置く物（全文を書き直す・手で直さない）:
  research/earnings/index.html・en/research/earnings/index.html（最新の月・全部の市場の数を焼いておき、ほかの月と組み合わせは /sim-earn.js が data.json を後から読む）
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
import sim_earn as sim  # noqa: E402  売上シミュレーションの札と道具
import build_market_data as bmd  # noqa: E402  頭・下の帯・パンくず・JSON-LD の型は市場リサーチのほかの頁と同じ物
import eprx_credit  # noqa: E402  取引所（EPRX）の公表データの、決まった出典の字
import xdefault  # noqa: E402  hreflang の x-default（言葉の対がある頁だけ）
from inject_stats import _esc  # noqa: E402

BASE = bmd.BASE
DATA = os.path.join(ROOT, "research", "earnings", "data.json")
PATH = {"ja": "/research/earnings", "en": "/en/research/earnings"}
AREA_ORDER = ["北海道", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州"]   # 決まった順（値で並べ替えない）
COMBOS = ["%d%d%d%d" % (p, c, s, w) for p in (1, 0) for c in (1, 0) for s in (1, 0) for w in (1, 0)][:-1]   # 一次・複合・二次三次・卸 の on/off（"0000" は持たない）
NG_KEYS = [k for k in COMBOS if k[3] == "1" and k[:3] != "000"]   # ネガポジ（充電しながら待機も売る）が効く組
SOURCES = [
    ("https://www.eprx.or.jp/information/results.php", eprx_credit.credit("ja") + "（EPRX 取引結果）", eprx_credit.credit("en") + " (EPRX trading results)"),
    ("https://www.jepx.jp/", "日本卸電力取引所（JEPX）スポット市場 取引結果", "JEPX day-ahead spot results"),
    ("https://www.occto.or.jp/market-board/market/", "電力広域的運営推進機関（OCCTO）容量市場 メインオークション約定結果", "OCCTO capacity market main auction results"),
]
COLUMN = {"ja": "/column-bess-earnings", "en": "/en/column-bess-earnings"}
T = {
    "ja": {
        "title": "管区ごとの、蓄電所の毎月の売上｜売上シミュレーション｜サイエンスエックス",
        "desc": ("2MW・8MWh の蓄電所1基が、9つの管区で毎月いくら売り上げるかを当社が計算しました（全部の市場に出した場合・料金を引く前）。"
                 "一次調整力・複合商品・二次・三次調整力・卸電力市場・容量市場のスイッチを入れたり切ったりすると、地図と棒がその場で変わります。EPRX・JEPX・OCCTO の公表データから毎月更新。"),
        "h1": "管区ごとの、蓄電所の毎月の売上",
        "label": "売上シミュレーション",
        "upd": "毎月更新",
        "upd_on": "更新日 ",
        "lead": ("2MW・8MWh の蓄電所1基が、毎月いくら売り上げるかを、管区ごとに当社が計算しました（全部の市場に出した場合・料金を引く前・税抜）。"
                 "出す市場を入れたり切ったりすると、地図と棒がその場で変わります。"),
        "crumb": [("ホーム", "/"), ("売上シミュレーション", "/column-bess-earnings"), ("管区ごとの、蓄電所の毎月の売上", "/research/earnings")],
        "notes_h": "数え方と出どころ",
        "notes": [
            "当社の計算です。毎日、札の締め切りの時に見えていた値段だけで決めて、札を出したとして数えています。市場は、足して良くなる物だけを使います（直近20日の成績で比べ、足した形が5%以上良い時だけ）。需給調整市場の札の値段は、前の7日の同じ時間帯の平均落札価格です。"
            "札の値段が、その管区で落札されたいちばん高い値段を超えた時は、ほかの管区とまとめて買う範囲で、まだ買う量が足りない時だけ落札されたとして数えます。"
            "卸電力市場で充電し放電する時間は、締め切りの時に見えていたいちばん新しい日の値段で決めます（1日に1回まで）。",
            "待機に出す間は、電池にいつも30分ぶん（1MWh）の電気を残します。待機の多くは、指示が来たら30分続けて電気を出せることが、売る時の決まりだからです。卸電力市場で充電し放電するのは、残りの3時間半ぶんです。",
            "最初の表示は、全部の市場（一次調整力・複合商品・二次・三次調整力・卸電力市場）に出し、容量市場でも落札できた場合です。「2MW の蓄電所は、どこで、いくら稼げるか」の「全部の市場」と同じ数です。市場を切ると、その市場に出さなかった場合の額に変わります。スイッチを入れた市場でも、足して良くならない日は使いません。",
            "一次調整力・複合商品・二次・三次調整力の分は、待機の代金です。待機を売るだけで、電気を出さなかった場合の額で、指示で電気を出し入れした分の代金は入れていません。待機中に電気を出すと、その分は少なくなります。",
            "卸電力市場で充電しながら、同じ時間に待機にも出す形（ネガポジ）で数えています。",
            "一次調整力は、専用線が無くても出せる一次調整力のオフライン枠です。複合商品は、一次調整力から三次調整力①までのいくつかを、まとめて1つの申し込みで出す商品です。この計算の蓄電池は、一次調整力・二次調整力②・三次調整力①の3つをまとめます（二次調整力①は入れていません）。1つの値段で3つにまとめて札を出し、どれか1つで落札されれば、2MW を1回だけ数えます。札の値段は、3つの商品の前の7日の平均のうち、いちばん高い値段です。"
            "二次・三次調整力は、二次調整力②・三次調整力①・三次調整力②を、それぞれ別に出した分の合計です。どれも、アグリゲーターの簡易指令の仕組みが要ります。",
            "卸電力市場を外した時は、毎日すべての時間を需給調整市場の待機に出したとして数えています。卸電力市場だけの時は、需給調整市場に出さず、"
            "毎日1回、安い時間に充電して高い時間に放電したとして数えています（待機を売らないので、4時間ぶんを使い切ります）。",
            "待機のための電気代（蓄電所のメーターで受ける量で、1kW あたり1日 0.366kWh。卸電力市場でも充電・放電した日は 0.276kWh。その日の卸電力市場の平均の値段で、送電の途中で消える分も買う）は、"
            "待機に出した日は毎日（どの市場の待機でも）、選んだ色のうち、その月にいちばん大きい色から引いています。卸電力市場だけで動かした日は引いていません。",
            "充電した電気のうち、放電で売れるのは83%としています（動いている蓄電所の実績と、外の資料の間の数）。送電の途中で消える電気（管区ごとに3.2〜5.2%）も、買う電気に足しています。",
            "一次調整力は、その管区に札が1本も無い時間もあります。その時も、見えていた値段で札を出し、一緒に買われる地域で通る時だけ、その札の値段で数えます。",
            "容量市場の額は、その月の年度（4月〜翌年3月）の値段で落札した場合の額です。2025年度は、追加の取引があった北海道・東京・九州ではその値段、ほかの6つの管区ではメインの取引の値段です。2026年度は、9つの管区とも追加の取引の値段です。電池は4時間しか電気を出せないので、決まりのとおり管区ごとに割り引いてあります（「2MW の蓄電所は、どこで、いくら稼げるか」と同じ数です）。",
            "待機に出した後、実際に呼ばれて出した電気の分は、数えていません。電気の小売の会社に払う基本料金（契約による）と、何もしない日に買う電気の代金は、引いていません。",
            "送電の料金・再エネ賦課金・取引所の手数料・止まる日（点検や故障）と、アグリゲーターへの手数料は引いていません。税抜です。",
            "毎月、前の月の公表データがそろったあとに、新しい月を足します。",
            "2026年12月16日に、計算を直しました。それまでは、卸電力市場で電気を売り切った後の電池の残りを見ずに、待機を売れる形で数えていました。電池にいつも30分ぶんの電気を残す形に替え、2025年4月からの全部の月を数え直しました。",
            "2026年12月20日に、計算を直しました。札の値段が、その管区で落札されたいちばん高い値段を超えた時に、ほかの管区とまとめて買う範囲で買う量が足りているかを見ずに、落札されたとして数えていた所がありました。"
            "2025年4月からの全部の月を数え直しました。直近12か月（2025年12月〜2026年11月）の合計で、北海道と北陸が約1%下がり、ほかの管区はほぼ同じです。",
            "2026年12月26日に、複合商品を二重に数えていた点を直し、2025年4月からの全部の月を数え直しました。"
            "直近12か月（2025年12月〜2026年11月）の合計は、北海道で約6%下がり、ほかの8つの管区の変わりは0.5%以内です。"
            "月ごとでは、北海道で最大約44%、ほかの管区で最大約9%動きました。",
            "2026年12月27日に、売上の計算を直しました。足して良くなる市場だけを使い、申し込みの締め切りに見えていた値段だけで決め、待機に出した日は毎日電気代を引きます。容量市場は、その月の年度の値段にしました。動いている蓄電所の実績などに合わせて、充電した電気のうち使える割合（85%→83%）などの数も替えました。2025年4月からの20か月を数え直し、全部の市場に出す時の売上の合計は、直近12か月で約1.4%、20か月で約2.5%減りました。手元に残る額の合計は、直近12か月で約1.0%増え、20か月で約0.4%減りました。替えた数の一覧は、「2MW の蓄電所は、どこで、いくら稼げるか」の「計算を直した記録」にあります。",
        ],
        "src_h": "出どころ",
        "more": "どの管区でどう稼ぐか、手元にいくら残るかは、",
        "more_link": "「2MW の蓄電所は、どこで、いくら稼げるか」",
        "more_end": " で詳しく書いています。",
        "bid": "申し込む値段を上げると、買われる回数がどれだけ減ったかは、",
        "bid_link": "「値段の上限」の図",
        "bid_end": " で、管区と月を選んで見られます。",
        "cite": "数字と図は、出典（サイエンスエックス「管区ごとの、蓄電所の毎月の売上」）を書けばそのままお使いいただけます（<a href=\"/press\">引用・転載ガイド</a>）。",
    },
    "en": {
        "title": "Japan BESS Revenue by Grid Area, Monthly (2MW/8MWh) | ScienceX",
        "desc": ("What one 2MW / 8MWh battery storage plant earns each month in each of Japan's nine grid areas, by market. "
                 "Our calculation, before charges, updated monthly."),
        "h1": "Monthly revenue of a battery storage plant, by grid area",
        "label": "Revenue simulator",
        "upd": "Updated monthly",
        "upd_on": "Updated ",
        "lead": ("Our calculation of what one 2MW / 8MWh battery storage plant earns each month in each grid area, selling into every market (before charges, excluding tax). "
                 "Turn markets on or off and the map and the bars change at once."),
        "crumb": [("Home", "/en"), ("Revenue simulator", "/en/column-bess-earnings"), ("Monthly revenue by grid area", "/en/research/earnings")],
        "notes_h": "How we count, and sources",
        "notes": [
            "This is our calculation. Each day we decide using only prices already published when bidding closed, and assume the bids are placed that way. We use a market only when adding it makes the result better (at least 5% better over the latest 20 days). The bid price in the balancing market is the "
            "average clearing price of the same time block over the previous 7 days. When a bid is above the top price cleared in that area, we count it as cleared only when the wider range bought together with other areas is still short of its volume. The hours to charge and discharge in the wholesale market are set from the prices of the newest day published when bidding closed (at most once a day).",
            "While standing by, the battery always keeps 30 minutes' worth of electricity (1MWh), because most kinds of standby must be able to keep delivering for 30 minutes once instructed. What it charges and discharges in the wholesale market is the remaining three and a half hours' worth.",
            "The first view is the plant selling into every market (primary reserve, composite product, secondary and tertiary reserve, wholesale power) and also winning in the capacity market. "
            "It is the same figure as “every market” in “Where, and how much, can a 2MW battery storage plant earn?”. Turning a market off shows what the plant earns without it. Even when a market is on, we do not use it on days when adding it does not help.",
            "Primary Reserve, Composite product and Secondary & tertiary reserve revenue is the payment for standing by. It assumes the plant only stands by and delivers no energy; "
            "payment for energy delivered on instruction is not included. Delivering energy while standing by would reduce these amounts.",
            "We count the battery as charging in the wholesale market while standing by in the balancing market at the same time (“nega-posi”).",
            "Primary Reserve is the offline slot of primary reserve, which needs no dedicated line. A composite product offers several kinds of reserve, from primary reserve to tertiary reserve 1, in one bid. The battery in this calculation combines three: primary reserve, secondary reserve 2 and tertiary reserve 1 (not secondary reserve 1). We place one bid at one price for all three, and if any one of them clears, we count the 2MW once. The bid price is the highest of the three products' averages over the previous 7 days. "
            "Secondary & tertiary reserve is the total of secondary reserve 2, tertiary reserve 1 and tertiary reserve 2, each sold separately. All of them need an aggregator's simplified dispatch system.",
            "With the wholesale market off, every hour of every day goes to standing by in the balancing market. With only the wholesale market on, the battery charges once in cheap hours and discharges in dear hours each day, with no balancing market (it uses the full 4 hours, as it sells no standby).",
            "The electricity cost for standby (0.366 kWh per kW per day at the plant's meter, or 0.276 kWh on days that also charge and discharge in the wholesale market; at that day's average wholesale price, including the electricity lost on the way through the grid) "
            "is deducted for every day the plant offers standby (in any market), from whichever chosen market is largest that month. It is not deducted on days that use only wholesale power.",
            "We assume 83% of the charged electricity can be sold on discharge (between the record of operating plants and outside sources). Electricity lost on the way through the grid (3.2–5.2% by area) is added to the electricity bought.",
            "In some hours an area has no Primary Reserve bids of its own. We still place our bid at prices already published, and count it at that bid only when it clears in the group of areas that buy together.",
            "The capacity market amount is what you would receive if the plant won at the price for the fiscal year of that month (April to March). For FY2025 we use the additional auction's price in Hokkaido, Tokyo and Kyushu, where one was held, and the main auction's price in the other six areas. For FY2026 we use the additional auction's price in all nine areas. "
            "Because a battery can deliver for only 4 hours, the amount is reduced by area as the rules require (the same figure as in “Where, and how much, can a 2MW battery storage plant earn?”).",
            "We do not count the electricity actually delivered when the plant is called while on standby. We do not deduct the basic charge paid to the electricity retailer (depends on the contract) or the cost of electricity bought on days when nothing is done.",
            "Network charges, the renewable energy surcharge, exchange fees, days out of service (inspection or faults) and aggregator fees are not deducted. Excluding tax.",
            "A new month is added each month once the previous month's published data are complete.",
            "We corrected the calculation on 16 December 2026. Until then, we counted standby as sold without checking how much electricity was left after the battery had sold out in the wholesale market. We changed it so that the battery always keeps 30 minutes' worth of electricity, and recounted every month from April 2025.",
            "We corrected the calculation on 20 December 2026. When a bid was above the top price cleared in its area, we had in some cases counted it as cleared without checking whether the wider range bought together with other areas was still short of its volume. "
            "We recounted every month from April 2025. Over the latest 12 months (December 2025 to November 2026), Hokkaido and Hokuriku fell by about 1% in total, and the other areas are almost unchanged.",
            "We corrected the calculation on 26 December 2026: composite-product awards had been counted twice. We recounted every month from April 2025. "
            "Over the latest 12 months (December 2025 to November 2026), the total fell by about 6% in Hokkaido and changed by no more than 0.5% in the other eight areas. "
            "In single months the change was up to about 44% in Hokkaido and about 9% elsewhere.",
            "We corrected the calculation on 27 December 2026. We use only markets that improve the result, decide using only prices already published when bidding closed, and deduct the electricity cost for standby on every day with standby. The capacity market now uses the price for the fiscal year of each month. We also updated figures such as the share of charged electricity that can be used (85% to 83%), based mainly on records from operating plants. We recounted all 20 months from April 2025. With all markets, total revenue fell by about 1.4% over the latest 12 months and about 2.5% over 20 months. Total money left in hand rose by about 1.0% over the latest 12 months and fell by about 0.4% over 20 months. The full list of changed figures is in the “Record of corrections to the calculation” in “Where, and how much, can a 2MW battery storage plant earn?”.",
        ],
        "src_h": "Sources",
        "more": "How each area earns, and what is left after charges: ",
        "more_link": "“Where, and how much, can a 2MW battery storage plant earn?”",
        "more_end": ".",
        "bid": "How much less often offers were bought at higher prices, by area and month: ",
        "bid_link": "the figure under “The price cap”",
        "bid_end": ".",
        "cite": "Figures may be used as they are with the source credited (ScienceX, “Monthly revenue of a battery storage plant, by grid area”; <a href=\"/en/press\">citation guide</a>).",
    },
}

# data.json が版3（ネガポジ・手元に残る額の欄がある）の時だけ足す文
NOTES_V3 = {
    "ja": ["「充電しながら待機も売る」を「やらない」にすると、充電している時間は待機に出さない形で数え直した額になります。卸電力市場と、待機の市場（一次・複合・二次・三次）を両方入れた時だけ変わります。",
           "「手元に残る額」は、売上から、送電の料金・再エネ賦課金・取引所の手数料・止まる日（点検や故障）の分・待機のための電気代を引いた額です。"
           "アグリゲーターへの手数料・保守・保険・土地代・税・建てるお金は引いていません。容量市場からは何も引いていません。送電の料金は市場に出さなくても毎月かかるので、選ぶ市場が少ないと、0より小さくなる月や管区があります。"],
    "en": ["Set “Sell standby while charging” to “No” to see the amount when the battery offers no standby during the hours it charges. It only changes the figure when the wholesale market and at least one standby market are both on.",
           "“Left in hand” is revenue minus grid charges, the renewable energy surcharge, exchange fees, days out of service (inspection or faults) and the electricity cost for standby. "
           "Aggregator fees, maintenance, insurance, land, taxes and the cost of building are not deducted, and nothing is deducted from the capacity market. Grid charges are due every month even with no sales, so with few markets chosen the figure can fall below zero in some months and areas."],
}

FIXED = {
    "ja": (re.compile(r"(20\d\d年\d+月\d+日)に、"), "計算を直した記録（%d回・いちばん新しいのは %s）"),
    "en": (re.compile(r"We corrected the calculation on (\d+ [A-Z][a-z]+ 20\d\d)"), "Record of corrections to the calculation (%d; latest %s)"),
}

CSS = """
.er-updrow{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:0 0 10px}
.er-updrow .er-upd{display:inline-block;font-size:12px;font-weight:700;line-height:1.6;color:#0F7A52;background:#E6F4EE;border-radius:999px;padding:0 9px;white-space:nowrap}
.er-updrow .er-upd-d{font-size:12px;font-weight:700;color:#4A5568;white-space:nowrap}
.er-notes{max-width:760px;padding-left:1.2em;margin:0;font-size:.86rem;line-height:1.9;color:#24304A}
.er-notes li{margin:4px 0}
.er-src{list-style:none;padding:0;margin:8px 0 0;font-size:.84rem;line-height:1.9}
.er-src a,.er-more a{color:#1F2A48;font-weight:600;text-decoration:none;border-bottom:1px solid #C49A3C}
.er-more{font-size:.9rem;line-height:1.9;margin:16px 0 0;max-width:760px}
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
            if (d.get("schema") or 0) >= 3:
                assert sorted(r["net"]) == sorted(COMBOS + ["0000"]) and sorted(r["net_ng0"]) == sorted(r["combos_ng0"]) == sorted(NG_KEYS), ym
                assert isinstance(r["cap_net"], (int, float)), ym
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
    return xdefault.head(h).replace("</style>", CSS + "</style>", 1)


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
    <p style="color:#555555;font-size:12.5px;line-height:1.85;margin:0">買う側の手順は <a target="_top" href="https://www.scix.co.jp/transfer" style="color:#1F2A48;font-weight:600;text-decoration:none;border-bottom:1px solid #C49A3C">案件を買う</a>（資料・QA・面談・書面・条件合意・契約の順と、確かめる項目）。接続検討の回答が出た案件をお持ちで売りたい方は <a target="_top" href="https://www.scix.co.jp/sourcing" style="color:#1F2A48;font-weight:600;text-decoration:none;border-bottom:1px solid #C49A3C">案件の無料査定を依頼する</a> へ。</p>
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
    # 計算を直した記録（日付で始まる行）は、開くボタンに畳む。新しい順・中身は全部残す（2026-12-27）
    fix = [n for n in t["notes"] if FIXED[lang][0].match(n)]
    notes = "".join(f"<li>{_esc(n)}</li>" for n in [n for n in t["notes"] if n not in fix] + (NOTES_V3[lang] if (d.get("schema") or 0) >= 3 else []))
    day = FIXED[lang][0].match(fix[-1]).group(1)
    fixed = (f'<details class="sim-open sim-fixed" id="fixed"><summary>{sim.open_summary(_esc(FIXED[lang][1] % (len(fix), day)), lang)}</summary>'
             + '<ul class="er-notes">' + "".join(f"<li>{_esc(n)}</li>" for n in fix[::-1]) + "</ul></details>")
    srcs = "".join(f'<li><a href="{u}" rel="noopener" target="_blank">{_esc(a if J else b)}</a></li>' for u, a, b in SOURCES)
    other = PATH["en" if J else "ja"]
    lm = modified(d)
    upd = (f'\n  <div class="er-updrow"><span class="er-upd">{_esc(t["upd"])}</span><time class="er-upd-d" datetime="{lm}">{_esc(t["upd_on"])}'
           f'{lm.replace("-", ".") if J else datetime.date.fromisoformat(lm).strftime("%b %-d, %Y")}</time></div>')
    body = f"""{sim.tabs(lang)}
{bmd.nav_crumbs(t["crumb"])}
<section class="sim-head"><div class="container">
  <div class="sim-headrow"><span class="sim-label">{_esc(t["label"])}</span>{upd}</div>
  <h1>{_esc(t["h1"])}</h1>
  <p>{_esc(t["lead"])}{' （<a href="' + other + '" hreflang="en">English</a>）' if J else ' (<a href="' + other + '" hreflang="ja">日本語</a>)'}</p>
</div></section>
<section class="sim-body">
{sim.tool(lang, d)}
</section>
<section class="md"><div class="container">
  <h2 class="md-h">{_esc(t["notes_h"])}</h2>
  <ul class="er-notes">{notes}</ul>
  {fixed}
  <p class="er-more">{_esc(t["more"])}<a href="{COLUMN[lang]}">{_esc(t["more_link"])}</a>{_esc(t["more_end"])}</p>
  <p class="er-more">{_esc(t["bid"])}<a href="{COLUMN[lang]}-markets#f56-bought">{_esc(t["bid_link"])}</a>{_esc(t["bid_end"])}</p>
  <h3 class="md-h" style="font-size:1rem;margin-top:22px">{_esc(t["src_h"])}</h3>
  <ul class="er-src">{srcs}</ul>
  <p class="md-note" style="margin-top:14px">{t["cite"]}</p>
</div></section>
{MARKET_BOX[lang]}
<div style="height:48px"></div>
{bmd.FOOTER if J else bmd.EN_FOOTER}
<script type="application/json" id="er-data">{{"months":{json.dumps(d["months"])},"src":"/research/earnings/data.json"}}</script>
{sim.SCRIPTS_TOOL}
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
    return xdefault.sitemap(text)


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
