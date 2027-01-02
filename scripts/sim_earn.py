#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""売上ラボ（/column-bess-earnings* の8頁・日英中）の画面の部品（2026-12-27）。

中島さん 2026-12-27「全体的に整理されてなくてわかりにくい。もっとシンプルにして」「ぐちゃぐちゃ。ユーザーが見たいことって決まってるよね」。
決まり: 見る人の問いは3つ（どこで、いくら？／1日の動き／これからどうなる？）。1つの頁に、答えは1つ・選ぶ所は左の1列・図は2つまで。同じ数を2度出さない。迷ったら、足さずに外す。

ここが持つ物（読むのは作業域の column56/台本/c56build.py・sim_ui.py・c56_research.py）:
  NAME                 見せる名前。元は scripts/lab_name.py
  rail(label, items, cur)  左の列の行き先のボタン（横768以上は左の縦の列・スマホは上）。どの頁でも使える形＝頁の名前は持たない
  tabs(lang, cur)      売上ラボの行き先7つ（元は GO）。check_link()＝数式の頁から「計算の確かめ」へ
  formula_cta(lang)    図の下の大きい入口（計算の数式へ）
  picks(inner)         左の列の、行き先の下に置く選ぶ所。choose()＝縦に並ぶ1つだけ選ぶ札・more()＝「細かく選ぶ ＋」・toggle()＝入/切
  tool(lang, d, step)  売上の道具（入口と「1日」の2頁で同じ物）。step＝はじめの段（1＝地図と毎月・2＝毎日の一覧）。JavaScript が動かない時は、焼いた絵がそのまま見える
  about(lang, d)       ①の数え方と但し書き（畳んだ説明の中に置く）
  day_about(lang)      日ごとの数え方（日ごとの部品は scripts/sim_day.py と /sim-day.js）
  plan(lang, day)      「これからどうなる？」の予定（元は scripts/data/sim_plan.json）
  board()・panel()・seg()・month_box()  市場リサーチの頁の条件の板と、読む頁の図の操作盤（build_flash.py・research_tool.py も使う）
見た目は /sim.css。動きは /sim.js（管区と月の引き継ぎ）・/sim-earn.js（売上の道具の段・地図・毎月の棒）・/sim-day.js（同じ道具の、日ごとの所）。
頁からは、どれも中身の印（?v=…）を付けた住所で読む（ver()）。見た目か台本を直したら `python3 scripts/sim_earn.py stamp` で24頁と市場リサーチの頁の印を打ち直す（selftest_sim_pages.mjs が、印と中身が同じかを見る）。
数の元は research/earnings/data.json だけ（形は版3: c・cap・combos_ng0・net・net_ng0・cap_net）。
守る線（公開リポジトリ・O16-19）: 公表データの集計だけ。
"""
from __future__ import annotations  # launchd・CI の python3 は 3.9

import hashlib
import html
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AREAS = [("hokkaido", "北海道", "Hokkaido", "北海道"), ("tohoku", "東北", "Tohoku", "东北"), ("tokyo", "東京", "Tokyo", "东京"),
         ("chubu", "中部", "Chubu", "中部"), ("hokuriku", "北陸", "Hokuriku", "北陆"), ("kansai", "関西", "Kansai", "关西"),
         ("chugoku", "中国", "Chugoku", "中国"), ("shikoku", "四国", "Shikoku", "四国"), ("kyushu", "九州", "Kyushu", "九州")]
LI = {"ja": 1, "en": 2, "zh": 3}
# 市場の色は作業域の column56/台本/iro.py と同じ（1つの色は1つの意味）
COL = ["#257de0", "#00b894", "#f47230", "#4a4a4a", "#0E7490"]
C0, C1 = (0xF9, 0xE3, 0xF0), (0xB0, 0x24, 0x7E)     # 売上の合計の色の薄い端・濃い端（地図）
NET = "#B0247E"                                       # 手元に残る額の棒（市場に分けない額＝売上の合計の色）
BASE_PATH = {"ja": "/column-bess-earnings", "en": "/en/column-bess-earnings", "zh": "/zh-column-bess-earnings"}
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lab_name import NAME  # noqa: E402  見せる名前の元
from eprx_credit import credit, with_terms_file  # noqa: E402  取引所が示した決まりの出典の字
HOME = {"ja": ("ホーム", "/"), "en": ("Home", "/en"), "zh": ("首页", "/zh")}
MN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# ---------------------------------------------------------------- 行き先
# 左の列のボタン6つ: (住所の終わり, 絵, 名前 日英中, 小さい字 日英中, スマホの短い名前 日英中)
# 中島さん 2026-12-28「30分ごととか、需給調整とか卸とか仕組みとか、今まであったの全部亡くなってるけど。ちゃんと詳細も見られるのがめりっと。ボタンを配置して。シンプルに」「これが押せると気付けない」
# ＝どの頁からも全部が見える・押せる形（絵と枠）にする。畳んだ所や字だけの1段に隠さない。
GO = [
    ("", "jp", ("地図のトップ", "Map (top)", "地图首页"), ("どこで、いくら？", "Where, how much?", "在哪里赚多少？"), ("地図のトップ", "Map (top)", "地图首页")),
    ("-sources", "pie", ("市場ごとの内訳", "By market", "各市场的构成"), ("一次・複合・卸・容量", "Share of each market", "一次・批发・容量等"), ("市場ごと", "Markets", "各市场")),
    ("-areas", "bars", ("毎月の内訳", "Month by month", "每月的构成"), ("管区ごとに12か月", "12 months per area", "各分区12个月"), ("管区ごと", "By area", "各分区")),
    ("-build", "next", ("これからどうなる？", "What comes next?", "今后会怎样？"), ("制度の予定と建てる所", "Rule changes ahead", "制度变更和选址"), ("これから", "Next", "今后")),
    ("-markets", "book", ("市場のしくみ", "Market basics", "市场的原理"), ("卸電力・需給調整・容量", "What each market buys", "批发・辅助服务・容量"), ("しくみ", "Basics", "原理")),
    ("-skill", "fx", ("計算の数式", "The formulas", "计算公式"), ("4つの式を全部公開", "All four, in full", "4个公式全部公开"), ("数式", "Formulas", "公式")),
]
# 売上の画面の2つの段の切り替え（図の上・どの画面でも同じ場所）。中島さん 2026-12-31「最初は 左：日本地図、右：選んだ管区の毎月。毎月を選ぶと 左：その管区の毎月グラフ 右 左で選んだ月の３０分ごとのグラフと１日の売上を１日〜３１日まで」
# (住所の終わり, 絵, 名前 日英中)。台本が頁を移らずに切り替える。台本が無くても、ただのリンクとして動く
VIEWS = [
    ("", "jp", ("地図と毎月", "Map and months", "地图和每月")),
    ("-day", "cal", ("毎日と30分ごと", "Days and 30 min", "每天和每30分钟")),
]
VIEW_ARIA = ("売上の見方", "Time scale", "查看方式")
HOME_T = ("地図のトップへ", "Back to the map", "回到地图")      # 中島さん 2026-12-31「いきなり地図のトップに戻るボタンも欲しい」
CHECK = ("-actuals", ("計算の確かめ", "Accuracy check", "计算验证"))      # 左の列の外（中島さん 2026-12-27「実績は目立たない感じで」）。数式の頁と、説明の中から行ける
TABS = [("", ("売上を見る", "See the sales", "查看销售额")), ("-day", ("毎日・30分ごとの売上", "Daily and 30-min sales", "每天・每30分钟的销售额"))] + [(g[0], g[2]) for g in GO[1:]] + [CHECK]      # (住所の終わり, 名前 日英中)＝全部の頁（パンくずも使う）
ICON = {
    "jp": '<path d="M15.5 3.2l5 2-1.6 3.2-3.6.6-1.4-2.3zM14.6 10.6l1.9 1.9-1.2 4.6-3.4 1.7-5.6.5-1.2-1.7 4.4-1.6 2.5-1.6zM8 20.3l2.6-.4-.5 1.5-1.9.3zM3.4 18.3l2 .5-.2 2.6-1.6.4z"/>',      # 日本の形（北海道・本州・四国・九州）
    "cal": '<rect x="4" y="5.5" width="16" height="15" rx="2"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4M8 14h2.5M13.5 14H16M8 17.2h2.5"/>',
    "pie": '<path d="M12 3.5A8.5 8.5 0 1 0 20.5 12H12z"/><path d="M15.5 3.8a8.5 8.5 0 0 1 4.7 4.7h-4.7z"/>',
    "bars": '<path d="M4 20.5h16M6.5 17v-5M12 17V5M17.5 17V9"/>',
    "next": '<path d="M3.5 17l5.5-6 4 3.5 7-8"/><path d="M15.5 6.5H20V11"/>',
    "book": '<path d="M12 6.5C10 5 7 4.5 3.5 5v13c3.5-.5 6.5 0 8.5 1.5 2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5zM12 6.5v13"/>',
}


def icon(k):
    if k == "fx":
        return '<i class="ic fx" aria-hidden="true">ƒ<small>x</small></i>'
    return '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" focusable="false">%s</svg>' % ICON[k]


# 図の下の大きい入口（計算の数式へ）。中島さん 2026-12-28「式をもっと目立たせて。簡単にみんな押せるように。ここのページを表示させるかで信頼度が一気に上る。きたひとが押したくなる感じにして」
# 絵は、数式の頁の式 (13)（1日の売上）の1行をそのまま小さく見せる。式を直したら、ここも同じ字に（selftest_sim_pages.mjs が、数式の頁に同じ式が在るかを見る）
_S = lambda a, b="": "<msub><mi>%s</mi><mrow>%s</mrow></msub>" % (a, b)  # noqa: E731
_DT = "<mi>d</mi><mo>,</mo><mi>t</mi>"
_SUM = lambda x: "<munder><mo>∑</mo><mrow><mrow>%s</mrow></mrow></munder>" % x  # noqa: E731
_IN = lambda c: "<mi>t</mi><mo>∈</mo>" + _S(c, "<mi>d</mi>")  # noqa: E731
_R = "<msub><mi>r</mi><mrow><msub><msup><mi>p</mi><mo>∗</mo></msup><mrow>%s</mrow></msub><mo>,</mo>%s</mrow></msub>" % (_DT, _DT)
FORMULA = ('<math display="block" class="l1"><mrow><mrow><msub><mi>G</mi><mi>d</mi></msub><mo>=</mo><msub><mi>φ</mi><mi>d</mi></msub><mrow><mo>[</mo><mn>0.5</mn><mrow><mo>(</mo><mi>η</mi>'
           + _SUM(_IN("D")) + _S("λ", _DT) + "<mo>−</mo><mi>b</mi>" + _SUM(_IN("C")) + _S("λ", _DT) + "<mo>)</mo></mrow><mo>+</mo>"
           + _SUM("<mi>t</mi><mo>∉</mo>" + _S("C", "<mi>d</mi>") + "<mo>∪</mo>" + _S("D", "<mi>d</mi>")) + _R + "<mo>+</mo><msub><mi>ν</mi><mi>d</mi></msub>" + _SUM(_IN("C")) + _R
           + "<mo>]</mo></mrow></mrow></mrow></math>")
CTA = {"ja": ("この売上は、どうやって計算した？", "4つの数式と、使った公表データを全部のせています", "計算の数式を見る"),
       "en": ("How did we work out these sales?", "All four formulas and the public data behind them, on one page", "See the formulas"),
       "zh": ("这个销售额是怎么算出来的？", "4个公式和所用的公布数据，全部写在一页上", "查看计算公式")}


def formula_cta(lang):
    """図の下の大きい入口。全体が1つのリンク（どこを押しても数式の頁）。"""
    t = CTA[lang]
    return ('<a class="sim-fx" target="_top" href="%s-skill" data-sim-link><span class="m" aria-hidden="true">%s</span><span class="t"><b>%s</b><small>%s</small></span><span class="go">%s<i aria-hidden="true">→</i></span></a>'
            % (BASE_PATH[lang], FORMULA, esc(t[0]), esc(t[1]), esc(t[2])))


W = {
    "ja": dict(
        # 部品（市場リサーチの頁・読む頁の操作盤も使う）
        panel="操作盤", hint="押すと、下の図がその場で変わります", bd="条件", dk="条件を変える", cp="リンクを写す", rs="戻す", x="閉じる", month="月", area="管区", prev="前の月", next="次の月", on="入", off="切", open="開く", close="閉じる",
        reset="はじめに戻す", copy="この選び方のリンクを写す", copied="写しました", more="細かく選ぶ", go2="{m}の毎日を見る", bar_1="押すと、この月の額が出ます", bar_go="もう1度押すと、この月の毎日へ", upto="{m}・{d}日まで", pt="{d}日まで", list_h="{a}の、{m}の毎日", net_why="毎日の額は、料金を引く前だけです。", net_part="途中の月は、料金を引く前だけです。", ar="管区を替える", mix="{m}の中身", nil="0円", zero="0円の市場は、この月は入れても売上が増えないので、使わない計算です。", same="全部の市場に出した時と同じ額",
        # 選ぶ物
        g_mkt="電気を売る市場", presets=["全部", "一次＋卸だけ", "卸だけ"], mk=["一次調整力", "複合商品", "二次・三次調整力", "卸電力市場", "容量市場"],
        s_ng="充電しながら待機も売る（ネガポジ）", s_net="料金を引いた後の額で見る", ng_why="卸と待機の市場を両方入れた時だけ選べます",
        # 答えの1行・図の題・下の1行
        v="月 {v}", when="{m}・{r}", net="料金を引いた後", r_1="9つの管区で1番", r_n="9つの管区で{n}番目", r_tie="（{a}も、ほぼ同じ額）", r_ties="（ほか{n}つとほぼ並ぶ）", all_h="この図は、市場を全部入れた、料金を引く前の額です。",
        yv="年 {v}", yw="{d}までの1年・{r}", yc="{a}〜\n{b}の合計", ycn="{a}〜\n{b}の\n手元に残る額の合計", ymc="{m}の売上", ymn="{m}の手元に残る額", yt=("月の額", "年の額"), yg="地図に出す額",
        map_h="場所を選ぶ", bars_h="{a}の、毎月の売上（万円）", bars_net="{a}の、毎月の手元に残る額（万円）", less="全部の市場より {v} 少ない", more_v="全部の市場より {v} 多い", g_all="全部の市場に出した時", g_net="全部の市場に出した時の、料金を引く前の額", none="市場を1つ以上入れてください。",
        foot="2MW・8MWh の蓄電所1基が、毎日休まず動いた時の売上の計算です（税抜・送電の料金などを引く前）。", foot_net="2MW・8MWh の蓄電所1基の、送電の料金や止まる日の分を引いて、手元に残る額の計算です（税抜）。", read="この計算の説明を読む",
        aria="日本地図。{m}の1か月の額を管区ごとに示す。{vals}。", err="数を読めませんでした。ページを開き直してください。",
        # 畳んだ説明
        how="数え方（この額の決まりと出どころ）",
        ws="需給調整市場に参加するまでは、「卸だけ」の額が目安です。前もって申し込んであっても、電気が来た後に約3〜6か月かかります（審査だけが残る時で約3か月〔当社の目安〕、契約の話し合いも残る時は約6か月）。動き始めの1〜3週間は、ほとんど稼げません。",
        real="当社の計算は、毎日休まず動いた形で数えています。点検や故障で止まった日の分は、実際の売上の方が低くなります。動いている蓄電所とくらべた記録は「計算の確かめ」のページにあります。くらべたのは、一次調整力と卸電力市場だけに出している数か所です。全部の市場に出した計算が、実際とどれくらい合うかは、まだ確かめていません。",
        shikoku="四国では、二次調整力②と三次調整力①・②に蓄電池がすぐには参加できず、電力会社の準備が済むまで待つ事があります。その間は、この額より低くなります。",
        few="市場を足しても、額が変わらない月があります。その月は、足した市場を使わない方が多く稼げたためです（決め方は「計算の数式」のページ）。",
        note="市場は、一次調整力・二次調整力②・三次調整力①・三次調整力②・複合商品・卸電力市場・容量市場です。待機（電気が足りない時や余る時に備えて、すぐ動ける状態で待つこと）を売るだけで、待機中は電気を出さなかった場合の額です（卸電力市場の充電と放電は入っています）。"
             "容量市場は、その月の年度の値段で落札した場合の額（月{c0}〜{c1}万円）です。2026年3月13日までは待機の申し込みが3時間ごとでした。選んだ市場の中の組み合わせを月ごとに全部くらべ、その月にいちばん多く稼げた組み合わせの額を出しています。組み合わせは月が終わった後に選ぶので、前もって決める時より少し高めです。毎日の動かし方は、前の日までの値段だけで決めています。",
        src="出典: " + credit("ja") + "。日本卸電力取引所・電力広域的運営推進機関の公表データも合わせて集計",
    ),
    "en": dict(
        panel="Controls", hint="Tap to change the chart below", bd="Settings", dk="Change settings", cp="Copy link", rs="Reset", x="Close", month="Month", area="Area", prev="Previous month", next="Next month", on="On", off="Off", open="Open", close="Close",
        reset="Reset", copy="Copy a link to this view", copied="Copied", more="More options", go2="See the days of {m}", bar_1="Tap to see this month", bar_go="Tap again to see its days", upto="{m} (to day {d})", pt="to {d}", list_h="{a}: each day of {m}", net_why="Daily amounts are before charges only.", net_part="A month in progress is shown before charges only.", ar="Change area", mix="{m}", nil="¥0", zero="¥0 = adding that market would not raise sales that month, so the calculation leaves it out.", same="Same as selling in all markets",
        g_mkt="Markets to sell in", presets=["All", "Primary + wholesale", "Wholesale only"], mk=["Primary reserve", "Composite product", "Secondary / tertiary", "Wholesale market", "Capacity market"],
        s_ng="Sell standby while charging (nega-posi)", s_net="Show what is left after charges", ng_why="Needs wholesale + a standby market",
        v="Month {v}", when="{m} · {r}", net="after charges", r_1="1st of the 9 areas", r_n="{n} of the 9 areas", r_tie=" ({a} nearly equal)", r_ties=" ({n} others nearly equal)", all_h="This chart uses all markets, before charges.",
        yv="Year {v}", yw="Year to {d} · {r}", yc="Total, {a}\n– {b}", ycn="After charges,\n{a}\n– {b}", ymc="Sales in {m}", ymn="After charges,\n{m}", yt=("Month", "Year"), yg="Amount shown on the map",
        map_h="Pick a place", bars_h="{a}: revenue each month (¥ million)", bars_net="{a}: left after charges, each month (¥ million)", less="{v} less than all markets", more_v="{v} more than all markets", g_all="Selling in all markets", g_net="All markets, before charges", none="Turn on at least one market.",
        foot="Our calculation of sales for one 2MW / 8MWh battery running every day (excluding tax, before grid charges).", foot_net="Our calculation of what one 2MW / 8MWh battery keeps after grid charges and stopped days (excluding tax).", read="Read how this is calculated",
        aria="Map of Japan with the monthly amount by area for {m}. {vals}.", err="Could not load the figures. Please reload the page.",
        how="How this is counted, and sources",
        ws="Until a plant joins the balancing market, “Wholesale only” is the guide. Even if you applied in advance, this takes about 3–6 months after the plant is energized (about 3 months if only the screening remains, by our estimate; about 6 months if contract talks also remain). Plants earn very little in their first 1–3 weeks.",
        real="Our calculation assumes the battery runs every day, so actual sales are lower for days stopped by maintenance or faults. The “Accuracy check” page compares it with batteries in operation. Those are a few plants that offer only in primary reserve and the wholesale market; we have not yet checked how closely the all-market figure matches actual results.",
        shikoku="In Shikoku, batteries may not be able to join Secondary Reserve 2 and Tertiary Reserve 1 and 2 right away; they may have to wait until the power company has prepared its system. Until then, the amount is lower than this.",
        few="In some months, turning a market on does not change the amount. That month, the battery would have earned more without using it (see the Formulas page for how we decide).",
        note="Markets: Primary, Secondary 2, Tertiary 1, Tertiary 2 and composite reserve products, the wholesale market and the capacity market. Standby means being paid to stay ready in case the grid runs short of or has too much power. The figures assume the battery only sells standby and is not asked to deliver power while on standby (wholesale charging and discharging are included). "
             "The capacity market is added as the amount for a plant that won at the price for the fiscal year of that month (¥{e0}M–¥{e1}M a month). Until March 13, 2026, standby was offered in 3-hour blocks. For each month we compare every combination of the markets you choose and show the one that earned the most. The combination is picked after the month has ended, so the amount is slightly higher than a choice made in advance. Each day's operation is decided only from prices known by the day before.",
        src="Source: " + credit("en") + " Data published by the Japan Electric Power Exchange and the Organization for Cross-regional Coordination of Transmission Operators is also used",
    ),
    "zh": dict(
        panel="操作面板", hint="点一下，下面的图马上变化", bd="条件", dk="更改条件", cp="复制链接", rs="恢复", x="收起", month="月份", area="分区", prev="上个月", next="下个月", on="开", off="关", open="展开", close="收起",
        reset="恢复初始", copy="复制这个选择的链接", copied="已复制", more="详细选择", go2="查看{m}的每一天", bar_1="点击显示该月金额", bar_go="再点一次，查看该月的每一天", upto="{m}・至{d}日", pt="至{d}日", list_h="{a}{m}的每一天", net_why="每天的金额只有扣除费用之前的。", net_part="未结束的月份只有扣除费用之前的金额。", ar="切换分区", mix="{m}的构成", nil="0", zero="金额为0的市场，是因为当月即使加入也不会增加销售额，所以计算中没有使用。", same="与在全部市场出售时相同",
        g_mkt="卖电的市场", presets=["全部", "只有一次＋批发", "只有批发"], mk=["一次调频", "复合商品", "二次・三次备用", "批发电力市场", "容量市场"],
        s_ng="充电时也出售待命（负正交易）", s_net="查看扣除费用后的金额", ng_why="批发和待命的市场都打开时才能选择",
        v="当月 {v}", when="{m}・{r}", net="扣除费用后", r_1="9个分区中第1", r_n="9个分区中第{n}", r_tie="（{a}也几乎相同）", r_ties="（另有{n}个几乎相同）", all_h="此图为全部市场、扣除费用前的金额。",
        yv="一年 {v}", yw="截至{d}的一年・{r}", yc="{a}至\n{b}的合计", ycn="{a}至\n{b}的\n到手金额合计", ymc="{m}的销售额", ymn="{m}的到手金额", yt=("月金额", "年金额"), yg="地图上显示的金额",
        map_h="选择地点", bars_h="{a}每个月的销售额（万日元）", bars_net="{a}每个月的到手金额（万日元）", less="比全部市场少 {v}", more_v="比全部市场多 {v}", g_all="在全部市场出售时", g_net="在全部市场出售、扣除费用前", none="请至少打开一个市场。",
        foot="这是2MW・8MWh储能电站1座每天不停运行时的销售额计算值（不含税・扣除输电费用等之前）。", foot_net="这是2MW・8MWh储能电站1座扣除输电费用和停机日之后的到手金额计算值（不含税）。", read="阅读计算说明",
        aria="日本地图。按分区表示{m}1个月的金额。{vals}。", err="无法读取数字，请重新打开页面。",
        how="计算方法（金额的规则和来源）",
        ws="在参加辅助服务市场之前，请以“只有批发”的金额为参考。即使提前申请，通电后也需要约3〜6个月（只剩审查时约3个月〔本公司估计〕，还需协商合同时约6个月）。刚开始运行的1〜3周几乎赚不到钱。",
        real="本公司的计算以每天不停运行为前提。因检修或故障停运的日子，实际销售额会更低。与正在运行的储能电站对比的记录，见“计算验证”页面。对比的是只参加一次调频和批发市场的几座储能电站；参加全部市场的计算与实际相差多少，目前还没有验证。",
        shikoku="在四国，储能电池可能无法马上参加二次调频②和三次备用①・②，需要等到电力公司做好准备。在此期间，金额会低于这个数字。",
        few="有些月份即使增加市场，金额也不变。因为那个月不使用所增加的市场，反而赚得更多（决定方法见“计算公式”页）。",
        note="市场包括一次调频、二次调频②、三次备用①、三次备用②、复合商品、批发电力市场和容量市场。待命是指为电力不足或过剩做准备，保持随时可以动作的状态。金额按只出售待命、待命期间不送出电力计算（批发电力市场的充放电计算在内）。"
             "容量市场按该月所属年度的价格中标计算（每月{c0}〜{c1}万日元）。2026年3月13日之前，待命按每3小时申报。在所选的市场中，我们逐月比较所有组合，显示当月赚得最多的组合的金额。组合是在月份结束后选出的，所以比事先决定时略高。每天的运行只用前一天为止的价格来决定。",
        src="来源：" + credit("zh") + "。并使用日本批发电力交易所、电力广域运营推进机关的公布数据",
    ),
}


def esc(t):
    return html.escape(str(t), quote=False)


def attr(t):
    return html.escape(str(t), quote=True)


def rnd(v):
    return int(math.floor(v + 0.5))


def money(v, lang):
    """万円の数 → その言葉の書き方（sim-earn.js の money と同じ）。"""
    n = rnd(v)
    s = "−" if n < 0 else ""
    n = abs(n)
    if lang == "en":
        return "%s¥%.2fM" % (s, n / 100.0)
    return "%s%s%s" % (s, format(n, ","), "万円" if lang == "ja" else "万日元")


def big(v, lang, short=False):
    """1年の額（1億円を超える）の書き方。short＝地図の中の短い字。sim-earn.js の big と同じ。"""
    n = rnd(v)
    s, n = "−" if n < 0 else "", abs(n)
    if lang == "en":
        return "%s¥%.1fM" % (s, n / 100.0)
    if n < 10000:
        return money(v, lang)
    oku, yen = ("億", "円") if lang == "ja" else ("亿", "日元")
    if short:
        return "%s%.2f%s%s" % (s, n / 10000.0, oku, yen)
    return "%s%d%s%s%s" % (s, n // 10000, oku, format(n % 10000, ",") + "万" if n % 10000 else "", yen)


def day_label(d, lang):
    """2026-12-31 → その言葉の日付（sim-earn.js の dayL と同じ）。"""
    y, m, x = int(d[:4]), int(d[5:7]), int(d[8:10])
    return "%s %d, %d" % (MN[m - 1][:3], x, y) if lang == "en" else "%d年%d月%d日" % (y, m, x)


def ym_label(ym, lang, short=False):
    y, m = int(ym[:4]), int(ym[5:7])
    if lang == "en":
        return "%s %d" % (MN[m - 1][:3] if short else MN[m - 1], y)
    return "%d年%d月" % (y, m)


# ---------------------------------------------------------------- 部品
def rail(label, items, cur):
    """左の列の行き先。items＝[(住所, 字)] か [(住所, 字, 絵, 小さい字, 短い字)]・cur＝いまいる住所。横768以上は左の縦の列・スマホは上に並ぶ（見た目は sim.css）。
    押せる物だとひと目で分かるように、どれも枠のあるボタンにして、右に「›」を出す。"""
    li = ""
    for it in items:
        u, t, k, s, p = (tuple(it) + ("", "", ""))[:5]
        li += '<li%s><a target="_top" href="%s" data-sim-link%s>%s<span class="tx"><b>%s</b>%s%s</span></a></li>' % (
            ' class="fx"' if k == "fx" else "", attr(u), ' aria-current="page"' if u == cur else "", icon(k) if k else "", esc(t), "<small>%s</small>" % esc(s) if s else "", '<em>%s</em>' % esc(p) if p else "")
    return '<nav class="sim-rail%s" aria-label="%s"><ul>%s</ul></nav>' % (" n%d" % len(items) if len(items) > 3 else "", attr(label), li)


def tabs(lang, cur=""):
    """売上ラボの行き先（6つ）。cur＝いまの頁の住所の終わり。「計算の確かめ」の頁では数式を選んだ見え方。毎日の頁（段②）では、どれも選んでいない見え方（地図のトップは、押せるボタンのまま）。"""
    j = LI[lang] - 1
    return rail(NAME[lang], [(BASE_PATH[lang] + g[0], g[2][j], g[1], g[3][j], g[4][j]) for g in GO], BASE_PATH[lang] + {CHECK[0]: "-skill"}.get(cur, cur))


def views(lang, cur):
    """段の切り替え（cur＝1・2）。選んだ場所・月・市場は、台本が引き継ぐ。"""
    j = LI[lang] - 1
    return '<nav class="sim-vw" aria-label="%s">%s</nav>' % (attr(VIEW_ARIA[j]), "".join(
        '<a target="_top" href="%s%s" data-sim-link data-step="%d"%s><b class="no" aria-hidden="true">%d</b>%s<span>%s</span></a>'
        % (BASE_PATH[lang], u, n, ' aria-current="page"' if n == cur else "", n, icon(k), esc(t[j])) for n, (u, k, t) in enumerate(VIEWS, 1)))


def home_btn(lang):
    """「地図のトップへ」。段②・1日を開いた時・自分の値段の画面で出る。"""
    return '<a class="sim-home" target="_top" href="%s" data-sim-link data-step="1">%s<span>%s</span></a>' % (BASE_PATH[lang], icon("jp"), esc(HOME_T[LI[lang] - 1]))


def check_link(lang):
    """数式の頁の、題のすぐ下の1行: 計算の確かめの頁へ。"""
    return '<p class="sim-chk"><a target="_top" href="%s%s" data-sim-link>%s →</a></p>' % (
        BASE_PATH[lang], CHECK[0], {"ja": "動いている蓄電所と比べた記録（計算の確かめ）", "en": "How the figures compare with plants in operation (accuracy check)", "zh": "与正在运行的储能电站对比的记录（计算验证）"}[lang])


def picks(inner):
    """左の列の、行き先の下に置く選ぶ所（台本が動く時だけ出る）。スマホでは、中の物が図の間に並ぶ（display:contents）。"""
    return '<div class="sim-pk">%s</div>' % inner


def allnote(lang):
    """市場や見る額の選びを受け取れない図の頭の1行（ほかの頁で選んである時だけ sim.js が出す）。"""
    return '<p class="sim-all" hidden>%s</p>' % esc(W[lang]["all_h"])


def pk(label, inner, cls=""):
    return '<div class="pk%s"><p class="sim-lb">%s</p>%s</div>' % (" " + cls if cls else "", esc(label), inner)


def choose(name, labels, on=0):
    """1つだけ選ぶ札（左の列では縦に、スマホでは横に並ぶ）。"""
    return '<div class="sim-ch" data-seg="%s" role="group">%s</div>' % (name, "".join(
        '<button type="button" data-v="%d" aria-pressed="%s">%s</button>' % (i, "true" if i == on else "false", esc(x)) for i, x in enumerate(labels)))


def toggle(cls, label, color="", on=True, data=""):
    """入/切のスイッチ1行（色を渡すと、頭にその色の印）。"""
    return ('<button type="button" class="sim-tg %s" role="switch" aria-checked="%s"%s><i aria-hidden="true"%s></i><span>%s</span><em aria-hidden="true"></em></button>'
            % (cls, "true" if on else "false", " " + data if data else "", ' style="background:%s"' % color if color else ' class="no"', esc(label)))


def more(lang, inner):
    """「細かく選ぶ ＋」＝閉じて置く所。"""
    return '<details class="pk pk-more"><summary>%s</summary>%s</details>' % (esc(W[lang]["more"]), inner)


def board(lang, inner, acts=None, dock=""):
    """条件の板（中身は inner）と、スマホで板を開く下の帯。acts＝板の頭に置く小さいボタン [(class, 字, title)]。
    板は台本が動く時だけ出る（<html class="sim-on"> は頁の頭の1行 ON が付ける。数を読めなかった時は、台本が figure に sim-off を付けて板を消す）。"""
    w = W[lang]
    a = "".join('<button type="button" class="sim-mini %s" title="%s">%s</button>' % (c, attr(t or x), esc(x)) for c, x, t in (acts or []))
    return ('<div class="sim-bd" id="sim-bd" role="group" aria-label="%s"><div class="sim-bd-h"><b>%s</b>%s<button type="button" class="sim-x">%s</button></div><div class="sim-bd-b">%s</div></div>'
            '<button type="button" class="sim-dk" aria-expanded="false" aria-controls="sim-bd"><span class="go">%s</span><span class="x">%s</span></button>'
            % (attr(w["bd"]), esc(w["bd"]), a, esc(w["x"]), inner, esc(w["dk"]), esc(dock)))


def lb(t, s=""):
    return '<p class="sim-lb">%s%s</p>' % (esc(t), '<small>%s</small>' % esc(s) if s else "")


def panel(inner, lang, cls=""):
    """「しくみ」の頁の図の操作盤の箱（中身はその図の選ぶ所）。JavaScript が動かない時は出ない（図の c56js か、道具の sim-js が付いた時だけ見える）。"""
    w = W[lang]
    return ('<div class="sim-panel%s"><div class="sim-panel-h"><b>%s</b><span>%s</span></div><div class="sim-panel-b">%s</div></div>'
            % (" " + cls if cls else "", esc(w["panel"]), esc(w["hint"]), inner))


def open_summary(text_html, lang):
    w = W[lang]
    return ('<span class="sim-open-t">%s</span><span class="sim-open-i"><span class="o">＋ %s</span><span class="c">− %s</span></span>'
            % (text_html, esc(w["open"]), esc(w["close"])))


def seg(name, labels, on=0, subs=None, cls=""):      # subs: 小さい字（無い所は空の字）
    """つながった切り替え（1つだけ選ぶ）。"""
    b = "".join('<button type="button" data-v="%d" aria-pressed="%s"%s><span class="t">%s</span>%s</button>'
                % (i, "true" if i == on else "false", ' title="%s"' % attr(subs[i]) if subs and subs[i] else "", esc(x), '<small>%s</small>' % esc(subs[i]) if subs and subs[i] else "") for i, x in enumerate(labels))
    return '<div class="sim-seg%s" data-seg="%s" role="group">%s</div>' % (" " + cls if cls else "", name, b)


def month_box(lang, months, cur):
    w = W[lang]
    opts = "".join('<option value="%s"%s>%s</option>' % (m, " selected" if m == cur else "", esc(ym_label(m, lang, True))) for m in months)
    return ('<div class="sim-month">%s<select class="sim-ym" aria-label="%s">%s</select>%s</div>' % (step_btn(lang, -1), attr(w["month"]), opts, step_btn(lang, 1, cur == months[-1])))


def step_btn(lang, d, off=False):
    w = W[lang]
    return '<button type="button" class="%s m" aria-label="%s"%s>%s</button>' % ("sim-prev" if d < 0 else "sim-next", attr(w["prev"] if d < 0 else w["next"]), " disabled" if off else "", "◀" if d < 0 else "▶")


# ---------------------------------------------------------------- 数（sim-earn.js の calc と同じ式）
ALL = "1111"


def calc(r, key, cap, ng=True, view=0):
    """管区1つ分 → (5つの内訳か None, 合計)。view 0＝売上・1＝手元（合計だけ）。"""
    works = key[3] == "1" and key[:3] != "000"
    if view:
        net = (r["net_ng0"][key] if (not ng and works) else r["net"][key]) + (r["cap_net"] if cap else 0)
        return None, net
    s = [0, 0, 0, 0] if key == "0000" else ((r["combos_ng0"] if (not ng and works) else r["c"])[key])
    s = list(s) + [r["cap"] if cap else 0]
    return s, sum(s)


def merge(d, now):
    """終わった月（data.json）に、まだ入っていない月（research/bess-day/now.json）を足す → (足した物, 途中の月の {月: 中身})。同じ月が両方に在れば data.json。sim-earn.js の始めと同じ。"""
    add = {m: x for m, x in ((now or {}).get("months") or {}).items() if m not in d["data"] and x.get("days") and len(x.get("rows") or []) == 9}
    return dict(d, months=sorted(d["months"] + list(add)), data=dict(d["data"], **{m: x["rows"] for m, x in add.items()})), {m: x for m, x in add.items() if not x["complete"]}


def divmod_ym(m):
    """次の月（年, 月）。"""
    y, k = divmod(int(m[:4]) * 12 + int(m[5:]), 12)
    return y, k + 1


def year(d, part):
    """今日までの1年（中島さん 2027-01-01「今日までの年間売上も欲しい」）→ (始めの日, 終わりの日, 足す行の並び〔1つ＝9つの管区の行〕) か None。
    終わった月で終わる時は、続いた12か月。途中の月がある時は、途中の月＋間の11か月＋1年前の同じ月の残りの日（now.json の ago）。ago が読めない時は、終わった12か月。sim-earn.js の year() と同じ。"""
    ms, last = d["months"], d["months"][-1]
    ago = (part.get(last) or {}).get("ago")
    run12 = lambda u: len(u) == 12 and all(b == "%d-%02d" % divmod_ym(a) for a, b in zip(u, u[1:]))      # 12か月が続いていなければ、1年の額は出さない
    if last in part and ago and run12(ms[-12:]) and len(ago["rows"]) == (9 if ago["days"] else 0):
        use = ms[-12:]
        return ago["from"] or use[0] + "-01", part[last]["upto"], [d["data"][m] for m in use] + ([ago["rows"]] if ago["days"] else [])
    use = [m for m in ms if m not in part][-12:]
    return (use[0] + "-01", baked_to(dict(d, months=use), {}), [d["data"][m] for m in use]) if run12(use) else None


def year_vals(Y, key=None):
    """今日までの1年の、9つの管区の額（全部の市場・売上）。"""
    return [sum(calc(rows[i], key or ALL, True)[1] for rows in Y[2]) for i in range(9)]


def year_line(lang, Y, i):
    """答えの2つ目（1年の額）の HTML。"""
    w, v = W[lang], year_vals(Y)
    return '<strong>%s</strong> <span class="w">%s</span>' % (esc(w["yv"].format(v=big(v[i], lang))), esc(w["yw"].format(d=day_label(Y[1], lang), r=rank(lang, v, i))))


def baked_to(d, part):
    """焼いた数の、いちばん新しい日。"""
    import calendar
    m = d["months"][-1]
    return part[m]["upto"] if m in part else "%s-%02d" % (m, calendar.monthrange(int(m[:4]), int(m[5:]))[1])


def upto_label(ym, lang, part):
    return W[lang]["upto"].format(m=ym_label(ym, lang), d=int(part[ym]["upto"][8:])) if ym in part else ym_label(ym, lang)


def fill(v, lo, hi):
    t = 0.0 if hi <= lo else max(0.0, min(1.0, (v - lo) / (hi - lo)))
    return "#%02X%02X%02X" % tuple(rnd(a + (b - a) * t) for a, b in zip(C0, C1))


def axis(d):
    """毎月の棒の目盛り → (上の端, 刻み)。全部の月・9つの管区の「全部の市場・売上」のいちばん多い額を、切りのよい数に上げた物。
    市場・待機・見る額・管区・月を替えても動かさない（増えた・減ったが、棒の高さで分かるように・2026-12-27）。sim-earn.js の axis() と同じ。"""
    big = max(calc(r, ALL, True)[1] for rows in d["data"].values() for r in rows)
    step = next((x for x in (100, 200, 500, 1000, 2000, 5000, 10000) if big / x <= 4), 20000)
    return step * math.ceil(big / step), step


def lead(v):
    """1位と2位の差が1%より小さい時は「ほぼ並ぶ」と書く（1つの管区を1番と言い切らない・2026-12-27）。→ 並ぶ管区の番号〔多い順〕か None。
    並ぶ組＝いちばん多い額の5%以内。sim-earn.js の lead() と、作業域の column56/c56_text.py の lead() も同じ決まり。"""
    o = sorted(range(len(v)), key=lambda i: (-v[i], i))
    top = v[o[0]]
    if rnd(top) < 10 or (top - v[o[1]]) / top >= 0.01:
        return None
    g = [i for i in o if v[i] >= top * 0.95]
    return g if len(g) <= 5 else [i for i in o if v[i] >= top * 0.99]


def rank(lang, v, i):
    """「9つの管区で◯番」。ほぼ並ぶ組の中の管区は、並ぶ相手を添える（1つなら名前・2つからは数。1つの管区だけを言い切らない）。"""
    w, g = W[lang], lead(v)
    k = sorted(range(len(v)), key=lambda j: (-v[j], j)).index(i)
    t = w["r_n"].format(n=ORD[k] if lang == "en" else k + 1) if k else w["r_1"]
    if g and i in g:
        a = [AREAS[j][LI[lang]] for j in g if j != i]
        t += w["r_ties"].format(n=len(a)) if len(a) > 1 else w["r_tie"].format(a=a[0])
    return t


ORD = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th"]


def answer(lang, ym, v, i, part=()):
    """答えの1行（HTML）。v＝9つの管区の額・i＝選んでいる管区。途中の月は「月◯万円」と言い切らない。"""
    w = W[lang]
    return '<b class="n">%s</b> <strong>%s</strong> <span class="w">%s</span>' % (
        esc(AREAS[i][LI[lang]]), esc(money(v[i], lang) if ym in part else w["v"].format(v=money(v[i], lang))), esc(w["when"].format(m=upto_label(ym, lang, part), r=rank(lang, v, i))))


def note(lang, d):
    """数え方の注（容量市場の額の幅は data.json から）。"""
    c = [r["cap"] for rows in d["data"].values() for r in rows]
    return W[lang]["note"].format(c0=rnd(min(c)), c1=rnd(max(c)), e0="%.2f" % (min(c) / 100), e1="%.2f" % (max(c) / 100))


# 数え方の細かい所（「試算する」の「数え方」の中の箇条。2026-12-27 に /research/earnings の頁から移した文のうち、ほかの頁に無かった物）
HOW = {
    "ja": ["待機の代金は、待機を売るだけの額です。待機中に指示で電気を出すと、この額より少なくなります。",
           "一次調整力は、専用線が無くても出せる「オフライン」の枠です。複合商品は、一次調整力・二次調整力②・三次調整力①の3つに、1つの値段でまとめて申し込む形です。二次・三次調整力は、二次調整力②・三次調整力①・三次調整力②を別々に出した分の合計です。どれも、アグリゲーター（電池をまとめて動かす会社）の「簡易指令」というしくみが要ります。",
           "卸電力市場を外すと、毎日すべての時間を待機に出したとして数えます。卸電力市場だけにすると、毎日1回、安い時間に充電し、高い時間に放電したとして数えます（待機を売らないので、4時間ぶんを使い切ります）。充電と放電の時間は、待機にも出す日も、卸電力市場だけの時も、前の日までの7日の平均の値段で、前もって決めています。",
           "待機のための電気代は、待機に出した日は毎日引いています。棒の中では、選んだ市場のうち、その月にいちばん大きい色から引いています。量と単価は「数式」のページにあります。",
           "一次調整力は、その管区に申し込みが1つも無い時間もあります。その時も、前もって見えていた値段で申し込み、一緒に買われる地域で通る時だけ、その値段で数えます。申し込みの値段がその管区の最高より高い時も同じです。どちらも、買う量に足りないのがほかの管区だけなら、実際に買われた割合を掛けます（割合は「数式」のページ）。",
           "「充電しながら待機も売る」を「やらない」にすると、充電している時間は待機に出さない形で数え直した額になります。卸電力市場と、待機の市場を両方入れた時だけ変わります。",
           "「手元に残る額」は、売上から、送電の料金・再エネ賦課金・取引所の手数料・止まる日（点検や故障）の分・待機のための電気代を引いた額です。アグリゲーターへの手数料・保守・保険・土地代・税・建てるお金は引いていません。容量市場からは何も引いていません。送電の料金は、市場に出さなくても毎月かかるので、選ぶ市場が少ないと、0より小さくなる月や管区があります。"],
    "en": ["Standby revenue is the payment for standing by only. If the battery is told to deliver electricity while on standby, the amount would be lower than shown.",
           "Primary reserve here is the “offline” slot, which needs no dedicated line. The composite product is one bid at one price for three kinds of standby: primary reserve, secondary reserve 2 and tertiary reserve 1. Secondary / tertiary is the total of secondary reserve 2, tertiary reserve 1 and tertiary reserve 2, each sold separately. All of them need the simplified dispatch system of an aggregator (a company that runs batteries as a group).",
           "With the wholesale market off, every hour of every day goes to standby. With only the wholesale market on, the battery charges in cheap hours and discharges in expensive hours once a day (it uses the full 4 hours, as it sells no standby). On days with standby and with the wholesale market alone, the hours are chosen in advance from the average prices of the 7 days up to the day before.",
           "The electricity cost for standby is deducted for every day with standby. In the bars, it is taken from whichever chosen market is largest that month. The quantity and price are on the Formulas page.",
           "In some hours an area has no primary reserve bids of its own. We still bid at a price based on what was already published, and count it at that price only when it clears in the group of areas that buy together. The same applies when our price is above the highest price in the area. In both cases, if only other areas are short of what they need, we multiply by the share that was actually bought (see the Formulas page).",
           "Set “Sell standby while charging” to “No” to see the amount when the battery offers no standby during the hours it charges. It only changes the figure when the wholesale market and at least one standby market are both on.",
           "“Left in hand” is revenue minus grid charges, the renewable energy surcharge, exchange fees, days out of service (inspection or faults) and the electricity cost for standby. Aggregator fees, maintenance, insurance, land, taxes and the cost of building are not deducted, and nothing is deducted from the capacity market. Grid charges are due every month even with no sales, so with few markets chosen the figure can fall below zero in some months and areas."],
    "zh": ["待命的收入只是出售待命所得的金额。如果在待命期间按指令放电，金额会低于这里显示的数字。",
           "一次调频是不需要专用线路也能参加的“离线”名额。复合商品是用一个价格，同时申报一次调频、二次调频②、三次备用①这三种待命。二次・三次备用是二次调频②、三次备用①、三次备用②分别出售的合计。这些都需要聚合商（把多个电池一起运行的公司）的“简易指令”系统。",
           "关闭批发电力市场时，按每天所有时间都用于待命来计算。只打开批发电力市场时，按每天一次、在便宜的时间充电、在贵的时间放电来计算（因为不出售待命，所以用满4小时的电量）。充电和放电的时间，无论是同时出售待命的日子，还是只选批发电力市场时，都根据截至前一天的7天平均价格事先决定。",
           "待命所需的电费，在有待命的日子每天都扣除。在条形图中，从所选市场里当月金额最大的颜色中扣除。用量和单价见“计算公式”页。",
           "有些时间，某个分区连一份一次调频的申报都没有。这时也按事先能看到的价格申报，只有在一起采购的地区中能成交时，才按该价格计算。报价高于该分区最高价格时也一样。这两种情况下，如果只有其他分区的购买量不足，就乘以实际成交的比例（比例见“计算公式”页）。",
           "把“充电时也出售待命”设为“不做”，就会显示充电的时间不出售待命时重新计算的金额。只有同时打开批发电力市场和至少一个待命的市场时，数字才会改变。",
           "“到手金额”是从销售额中扣除输电费用、可再生能源附加费、交易所手续费、停运日（检修或故障）的部分以及待命所需电费后的金额。没有扣除付给聚合商的手续费、维护、保险、土地费用、税和建设费用。容量市场的收入没有扣除任何费用。输电费用即使不参加市场也每月都要支付，所以选择的市场较少时，有些月份或分区会低于0。"],
}
SOURCES = ["https://www.eprx.or.jp/information/results.php", "https://www.jepx.jp/", "https://www.occto.or.jp/market-board/market/"]


def dataset(lang, d):
    """「試算する」の頁の頭に入れる、数の元（data.json）の構造化データ（検索の機械が読む字）。"""
    base, w = "https://www.scix.co.jp", {
        "ja": ("管区ごとの、蓄電所の毎月の売上", "2MW・8MWh の蓄電所1基が、9つの管区で毎月いくら売り上げるかを当社が計算しました（全部の市場に出した場合・料金を引く前・税抜）。一次調整力・複合商品・二次・三次調整力・卸電力市場・容量市場の入り切りで変わる額も入っています。EPRX・JEPX・OCCTO の公表データから毎月更新。",
               "日本（9つの管区）", "EPRX・JEPX・OCCTO の公表データから当社が計算（2MW・8MWh の蓄電所1基・料金を引く前）", "サイエンスエックス", "出典: サイエンスエックス「%s」%s"),
        "en": ("Monthly revenue of a battery storage plant in Japan, by grid area", "What one 2MW / 8MWh battery storage plant earns each month in each of Japan's nine grid areas, by market. Our calculation, before charges, excluding tax, updated monthly.",
               "Japan (9 grid areas)", "Calculated by ScienceX from EPRX, JEPX and OCCTO published data (one 2MW / 8MWh plant, before charges)", "Science X Inc.", "Source: ScienceX, “%s”, %s"),
        "zh": ("日本各分区储能电站的每月销售额", "本公司计算的一座2MW・8MWh储能电站在日本9个分区每月的销售额（按市场分别列出，扣除费用之前，不含税）。根据EPRX、JEPX、OCCTO的公开数据每月更新。",
               "日本（9个分区）", "本公司根据EPRX、JEPX、OCCTO的公开数据计算（一座2MW・8MWh储能电站，扣除费用之前）", "Science X Inc.", "来源：ScienceX“%s”%s")}[lang]
    url, org = base + BASE_PATH[lang], {"@type": "Organization", "name": w[4], "url": base + "/"}
    o = {"@context": "https://schema.org", "@type": "Dataset", "@id": url + "#dataset", "name": w[0], "description": w[1], "url": url, "inLanguage": lang, "creator": org, "publisher": org,
         "isAccessibleForFree": True, "dateModified": (d.get("built_at") or d["months"][-1])[:10], "temporalCoverage": "%s/%s" % (d["months"][0], d["months"][-1]),
         "spatialCoverage": {"@type": "Place", "name": w[2]}, "measurementTechnique": w[3], "isBasedOn": SOURCES,
         "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": base + "/research/earnings/data.json"}],
         "license": base + ("/press#scope" if lang == "ja" else "/en/press#scope"), "creditText": w[5] % (w[0], url)}
    return '<script type="application/ld+json" data-sim-dataset>%s</script>' % json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


# ---------------------------------------------------------------- 地図
# 名前と額の字の置き場（x, y, 引き出し線の先か None）。形は scripts/data/sim_map.json（今までの図1 と同じ形）
LAB = [(262, 80, None), (255, 126, None), (238, 196, (200, 190)), (204, 240, (155, 200)), (96, 134, (137, 166)),
       (166, 270, (117, 208)), (34, 187, (68, 210)), (96, 277, (88, 232)), (30, 292, None)]


def map_svg(lang, vals, fmt=None, on=-1, top=None):
    """9つの管区の地図（色が濃いほど多い・薄い端は0・濃い端は top〔無ければ、いちばん多い管区〕）。on＝選んでいる管区。押す所は管区の形と名前・キーでは管区の形。"""
    fmt = fmt or (lambda v: money(v, lang))
    polys = json.load(open(os.path.join(ROOT, "scripts/data/sim_map.json"), encoding="utf-8"))
    lo, hi = 0, top or max(vals)
    o = ['<svg class="sim-map" viewBox="-6 0 306 312" role="group" aria-label="%s">' % attr(W[lang]["map_h"])]
    o.append('<g transform="translate(1.6 2.2)" fill="#1F2A48" opacity=".14">%s</g>' % "".join('<polygon points="%s"/>' % p for ps in polys for p in ps))
    for i, ps in enumerate(polys):
        o.append('<g class="sim-a%s" data-i="%d" fill="%s" role="button" tabindex="0" aria-pressed="%s" aria-label="%s">%s</g>'
                 % (" on" if i == on else "", i, fill(vals[i], lo, hi), "true" if i == on else "false", attr(AREAS[i][LI[lang]]), "".join('<polygon points="%s"/>' % p for p in ps)))
    for i, (x, y, to) in enumerate(LAB):
        if to:
            o.append('<path class="sim-ld" d="M%s %sL%s %s"/><circle class="sim-dt" cx="%s" cy="%s" r="1.9"/>' % (x, y - (4 if to[1] > y else 16), to[0], to[1], to[0], to[1]))
    for i, (x, y, to) in enumerate(LAB):
        o.append('<g class="sim-l" data-i="%d"><text x="%s" y="%s">%s</text><text class="v" x="%s" y="%s">%s</text></g>'
                 % (i, x, y - 8, esc(AREAS[i][LI[lang]]), x, y + 6, esc(fmt(vals[i]))))
    o.append("</svg>")
    return "".join(o)


def cols(lang, d, ym, i, part=()):
    """毎月の棒（続いた12か月と、途中の月・全部の市場）→ HTML。台本は、この同じ棒の高さだけを替える（sim-earn.js の bars()）。
    1つの月の中: u＝全部の市場に出した時の高さ（点線の枠・全部でない時だけ見える）・i が5つの市場と、手元に残る額の順。"""
    ms = d["months"]
    n, mi, wd = len(ms), ms.index(ym), min(len(ms), 12 + (ms[-1] in part))
    st = n - wd if mi >= n - wd else max(0, mi - wd + 1)      # いつも同じ本数（数のある初めの月に近い時は、初めの月から）
    ms = ms[st:st + wd]
    X = [calc(d["data"][m][i], ALL, True) for m in ms]
    T = [x[1] for x in X]
    top, step = axis(d)
    pc = lambda v: "%.2f" % (v / (top * 1.01) * 100)      # 下の1%は、0より少ない月のための場所（いつも同じ）  # noqa: E731
    z = top * 0.01
    show = []
    for k in (ms.index(ym), T.index(max(T)), T.index(min(T)), len(T) - 1):      # 狭い画面で額の字を出す月（隣どうしは先の物だけ）
        if not any(abs(q - k) < 2 for q in show):
            show.append(k)
    out = []
    for k, (segs, t) in enumerate(X):
        pos, neg, h = z, z, '<u style="height:%s%%"></u>' % pc(t)
        for j, x in enumerate(segs + [0]):
            x = 0 if abs(rnd(x)) < 1 else x
            neg -= max(0, -x)
            h += '<i style="bottom:%s%%;height:%s%%;background:%s"></i>' % (pc(pos if x >= 0 else neg), pc(abs(x)), (COL + [NET])[j])
            pos += max(0, x)
        m, y = int(ms[k][5:]), ms[k][:4]
        num = ("−" if rnd(t) < 0 else "") + ("%.1f" % (abs(rnd(t)) / 100.0) if lang == "en" else format(abs(rnd(t)), ","))
        on = ms[k] == ym
        out.append('<li class="%s"><button type="button" data-ym="%s" aria-pressed="%s" aria-label="%s %s"><span class="p"><b style="bottom:%s%%">%s</b>%s</span><em>%s</em><small>%s</small></button></li>'
                   % (" ".join(c for c, f in (("on", on), ("k", k in show), ("j", m == 1), ("pt", ms[k] in part)) if f), ms[k], "true" if on else "false", upto_label(ms[k], lang, part), money(t, lang),
                      pc(pos), num, h, MN[m - 1][0] + '<span class="x">%s</span>' % MN[m - 1][1:3] if lang == "en" else "%d<span>月</span>" % m, W[lang]["pt"].format(d=int(part[ms[k]]["upto"][8:])) if ms[k] in part else y if k == 0 or m == 1 else ""))
    ax = "".join('<i style="bottom:%s%%"><span>%s</span></i>' % (pc(z + v), "%d" % (v / 100) if lang == "en" else format(v, ",")) for v in range(0, top + 1, step))
    return '<div class="sim-bars"><div class="sim-ax" aria-hidden="true">%s</div><ol class="sim-cols">%s</ol></div>' % (ax, "".join(out))


def mix(lang, ym, segs, part=()):
    """選んだ月の中身: 選んだ市場ごとの額（色の見本も兼ねる）。0の市場が在る時だけ、訳を1行（中島さん 2026-12-28「1次＋卸だけなのに全市場だよね」＝全部を選んでも一次だけの月がある）。sim-earn.js の mix() と同じ。"""
    w = W[lang]
    v = [rnd(x) for x in segs]
    h = '<b>%s</b>' % esc(w["mix"].format(m=upto_label(ym, lang, part))) + "".join('<span%s><i style="background:%s"></i>%s <em>%s</em></span>' % ("" if x else ' class="z"', COL[k], esc(w["mk"][k]), esc(money(segs[k], lang) if x else W[lang]["nil"])) for k, x in enumerate(v))
    return h + ('<small>%s</small>' % esc(w["zero"]) if 0 in v else "")


def link_check(lang, h):
    """説明の中の「計算の確かめ」の字を、その頁へのリンクにする（初めの1つだけ）。"""
    q = CHECK[1][LI[lang] - 1]
    return h.replace(q, '<a target="_top" href="%s%s">%s</a>' % (BASE_PATH[lang], CHECK[0], q), 1)


def about(lang, d):
    """①の数え方と但し書き（「この計算の説明を読む」の中に置く）。"""
    w = W[lang]
    h = ('<h2 id="how">%s</h2>\n<ul class="c56notes">%s</ul>\n<p class="c56ft">%s</p>\n'
         % (esc(w["how"]), "".join("<li>%s</li>" % esc(x) for x in [note(lang, d), w["real"], w["ws"], w["shikoku"], w["few"]] + HOW[lang]), esc(w["src"])))
    return link_check(lang, h)


def now_data(base=None):
    f = os.path.join(base or os.path.join(ROOT, "research/bess-day"), "now.json")
    if not os.path.exists(f):
        return None
    with open(f, encoding="utf-8") as fh:
        return json.load(fh)


def tool(lang, d, step=1, base=None):
    """売上ラボの道具（2つの頁で同じ物）。step＝焼く段。①＝終わった月のいちばん新しい月の地図と毎月の棒／②＝昨日までの今月の、毎月の棒と一覧。いちばん多い管区・全部の市場・売上で焼く。
    d＝research/earnings/data.json・base＝日ごとの数の置き場。日ごとの部品（一覧・自分の値段）は scripts/sim_day.py。"""
    w, j, dy = W[lang], LI[lang], _day()
    d, part = merge(d, now_data(base))
    done = [m for m in d["months"] if m not in part]
    ym = d["months"][-1] if step == 2 else done[-1]
    vals = [calc(r, ALL, True)[1] for r in d["data"][ym]]
    a = max(range(9), key=lambda i: vals[i])
    Y = year(d, part)
    vals_t = ("; " if lang == "en" else "、").join("%s %s" % (AREAS[i][j], money(vals[i], lang)) for i in range(9))
    me = sys.modules.get(__name__) or _self()
    p = dy.parts(me, lang, ym if step == 2 else None, a, base)
    text = {"t": {k: w[k] for k in ("mk", "v", "when", "net", "r_1", "r_n", "r_tie", "r_ties", "less", "more_v", "g_all", "g_net", "bars_h", "bars_net", "mix", "nil", "zero", "same", "none", "foot", "foot_net", "ng_why", "aria", "err",
                                    "go2", "bar_1", "bar_go", "upto", "pt", "list_h", "net_why", "net_part", "yv", "yw", "yc", "ycn", "ymc", "ymn")}, "c": p["C"]}
    # 「料金を引いた後」は額が全部替わるので、畳む所の外でいつも見せる（12/28 中島さん「ボタンの押し方によって数字が変わる」＝閉じた所に隠れたまま効いていた）
    pick = picks(pk(w["month"], month_box(lang, d["months"], ym) + p["day"], "pk-m") + p["bid"] + pk(w["g_mkt"], choose("preset", w["presets"]), "dy-gm")
                 + '<div class="pk pk-net">%s<p class="net-n" hidden></p></div>' % toggle("net", w["s_net"], on=False)
                 + more(lang, "".join(toggle("mk", w["mk"][k], COL[k], data='data-k="%d"' % k) for k in range(5)) + toggle("ng", w["s_ng"]) + p["by"]) + p["own"])
    return "\n".join([
        '<figure class="c56fig sim-v sim-dy" id="%s" data-sim-tool data-lang="%s" data-step="%d" data-src="/research/earnings/data.json" data-day="/research/bess-day/" data-baked="%s" data-a="%d">'
        % ("f56-day" if step == 2 else "f56-map", lang, step, baked_to(d, part), a),
        dy.DEFS, pick,
        '<div class="sim-band" inert>%s<p><b class="n"></b> <span class="m"></span> <strong class="v"></strong></p>%s%s</div>' % (home_btn(lang), step_btn(lang, -1), step_btn(lang, 1)),
        '<div class="sim-hd">%s%s<div class="sim-an"><p class="sim-a1" role="status">%s</p><p class="sim-yr"%s>%s</p></div></div>'
        % (views(lang, step), home_btn(lang), answer(lang, ym, vals, a, part), "" if Y else " hidden", year_line(lang, Y, a) if Y else ""),
        '<div class="sim-ar" role="group" aria-label="%s">%s</div>' % (attr(w["ar"]), "".join('<button type="button" data-n="%d" aria-pressed="%s"><span>%s</span><em>%s</em></button>' % (i, "true" if i == a else "false", esc(AREAS[i][j]), esc(money(vals[i], lang))) for i in range(9))),
        '<div class="sim-two"><div class="sim-card c1"><p class="h"><span class="t">%s</span><span class="sim-mt" role="group" aria-label="%s"%s>%s</span></p><p class="sim-mc">%s</p>%s</div>'
        % (esc(w["map_h"]), attr(w["yg"]), "" if Y else " hidden", "".join('<button type="button" data-y="%d" aria-pressed="%s">%s</button>' % (k, "false" if k else "true", esc(t)) for k, t in enumerate(w["yt"])),
           esc(w["ymc"].format(m=upto_label(ym, lang, part))), map_svg(lang, vals, on=a)),
        '<div class="sim-card c2"><p class="h"><span class="t">%s</span><a class="sim-dayl" target="_top" href="%s-day" data-sim-link data-step="2"><span>%s</span><i aria-hidden="true">→</i></a></p><p class="sim-keys mix mm">%s</p>%s</div>'
        % (esc(w["bars_h"].format(a=AREAS[a][j])), BASE_PATH[lang], esc(w["go2"].format(m=ym_label(ym, lang))), mix(lang, ym, calc(d["data"][ym][a], ALL, True)[0], part), cols(lang, d, ym, a, part)),
        '<div class="sim-card c3"><p class="h"><span class="t">%s</span></p>%s</div>' % (esc(w["list_h"].format(a=AREAS[a][j], m=ym_label(ym, lang))), p["list"]),
        p["table"] + "</div>",
        '<p class="sim-foot"><span class="t">%s</span> <span class="sim-upd"></span>%s</p>' % (esc(w["foot"]), ' <span class="dy-free">%s</span>' % esc(dy.free(lang)) if step == 2 else ""),
        formula_cta(lang), p["sum"],
        '<p class="sim-sr">%s</p>' % esc(w["aria"].format(m=upto_label(ym, lang, part), vals=vals_t)),
        '<script type="application/json" class="sim-text">%s</script>' % json.dumps(text, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        "</figure>"])


# ---------------------------------------------------------------- ほかの頁への道
# 市場の値段の頁（市場リサーチの見通し）への1本の道（中国語の見通しの頁は無いので英語の頁へ）
CROSS = {"ja": ("市場の値段の見通しを見る（市場リサーチ）→", "/research/flash"), "en": ("See the market price outlook (Market Research) →", "/en/research/flash"),
         "zh": ("查看市场价格展望（市场研究・英文）→", "/en/research/flash")}

# ---------------------------------------------------------------- ⑤これから: 予定の表
# 元は scripts/data/sim_plan.json（1件1行・日英中・出どころ）。過ぎた予定は until（その日まで出す）で落とす: 組む時に落とし、読む時も /sim.js が data-until で隠す。
PLAN_EFF = {"up", "down", "both", "rule"}      # 稼ぎへの効き: 増える・減る・どちらもありうる・条件が変わる
PLAN_TOP = 5      # はじめの画面に出す数（近い順）
PW = {
    "ja": dict(h="これから、稼ぎが変わる予定", a_open="増えるか減るかは、まだ決まっていません", a_up="増えそうです", a_down="減りそうです", up="増えそうな物が{n}つ", up0="増えると決まった物は無し", down="減るかもしれない物が{n}つ", down0="減ると決まった物は無し",
               a_w="{x}。", c=("いつ（予定）", "何が変わる", "稼ぎはどうなる"), more="全部の予定を見る", src="もとの資料", eff="稼ぎは", sep="、",
               foot="公表された資料から当社がまとめました。効きは、2MW・8MWh の蓄電所で見た当社の見方です。", ut="待機の値段の上限", uw="次に変わる時期は未定",
               ud="待機の値段には上限があり、市場の様子で見直されます。2026年9月1日に下がりました（10円）。次に変わる時期は決まっていません。",
               note="予定は{d}に確かめました。過ぎた予定は自動で消えます。", d="%d年%d月%d日", flash="毎日・毎週の細かい予定と値段の見通しは、市場リサーチへ", where="どこに建てるかの説明を読む"),
    "en": dict(h="What is due to change earnings", a_open="Up or down is not yet decided", a_up="Likely to rise", a_down="Likely to fall", up="{n} change could raise earnings", up0="none is certain to raise them", down="{n} change could lower earnings", down0="none is certain to lower them",
               a_w="{x}.", c=("When (planned)", "What changes", "Effect on earnings"), more="See all the planned changes", src="Source (Japanese)", eff="Earnings:", sep="; ",
               foot="Compiled by ScienceX from published documents. The effect is our own view for a 2MW / 8MWh battery.", ut="Price cap on standby", uw="No date set",
               ud="Standby prices have a cap, which is reviewed as the market changes. It was lowered on September 1, 2026 (to ¥10). No date is set for the next change.",
               note="Checked {d}. Past items drop off automatically.", d="", flash="Day-to-day events and the price outlook are in Market Research", where="Read more on where to build"),
    "zh": dict(h="今后会改变收益的事项", a_open="会增加还是减少，尚未确定", a_up="可能增加", a_down="可能减少", up="可能增加收益的有{n}项", up0="没有确定会增加收益的", down="可能减少收益的有{n}项", down0="没有确定会减少收益的",
               a_w="{x}。", c=("时间（预定）", "什么会改变", "对收益的影响"), more="查看全部事项", src="原始资料（日文）", eff="对收益：", sep="，",
               foot="本公司根据公开资料整理。影响是本公司对2MW・8MWh储能电站的看法。", ut="待命价格的上限", uw="下一次变动时间未定",
               ud="待命价格设有上限，会根据市场情况调整。2026年9月1日已下调（10日元）。下一次变动的时间尚未确定。",
               note="事项于{d}确认。已过去的会自动消失。", d="%d年%d月%d日", flash="每天、每周的细节事项和价格展望，请看市场研究（英文）", where="阅读关于在哪里建的说明"),
}


def plan_items(day=None):
    import datetime
    day = str(day or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date())[:10]
    with open(os.path.join(ROOT, "scripts/data/sim_plan.json"), encoding="utf-8") as fh:
        rows = json.load(fh)
    bad = [x["id"] for x in rows if x["effect"] not in PLAN_EFF]
    if bad:
        raise SystemExit("sim_plan.json の effect が決まりの4つでない: %s" % bad)
    return sorted((x for x in rows if x["until"] >= day), key=lambda x: (x["date"], x["until"], x["id"]))


def plan_answer(lang, rows):
    """答えの1行: 予定の表の「効き」を数えて言う（数えた事のほかは言わない）。"""
    w, n = PW[lang], {k: sum(x["effect"] == k for x in rows) for k in PLAN_EFF}
    a = "a_open" if n["both"] or (n["up"] and n["down"]) or not (n["up"] or n["down"]) else "a_up" if n["up"] else "a_down"
    x = w["sep"].join(w[k].format(n=n[k]) if n[k] else w[k + "0"] for k in ("down", "up"))
    return '<strong class="tx">%s</strong> <span class="w">%s</span>' % (esc(w[a]), esc(w["a_w"].format(x=x)))


def plan(lang, day=None):
    """「これからどうなる？」のはじめの画面: 答え1行・近い順の5つ（いつ／何が変わる／稼ぎはどうなる）・残りとくわしい事は「全部の予定を見る」の中。過ぎた物（until が day より前）は出さない。
    when_*・short_*＝表の1行に入る短い言い方（無い行は、くわしい方の字を使う）。"""
    w, rows = PW[lang], plan_items(day)
    if not rows:
        return ""
    y, m, dd = (int(t) for t in max(x["checked"] for x in rows).split("-"))
    ds = "%s %d, %d" % (MN[m - 1], dd, y) if lang == "en" else w["d"] % (y, m, dd)
    o = ['<section class="sim-plan" id="plan">', '<p class="sim-a1">%s</p>' % plan_answer(lang, rows), '<div class="sim-card">', '<p class="pl-h" aria-hidden="true">%s</p>' % "".join("<span>%s</span>" % esc(x) for x in w["c"]), '<ol class="pl-t" data-n="%d">' % PLAN_TOP]
    # 6つ目から後ろは隠して置く: 過ぎた予定が落ちた日に、/sim.js が次の1つを出す（組み直しを待つ間に5つより減らない・2026-12-28）
    for k, x in enumerate(rows):
        o.append(('<li data-until="%s">' if k < PLAN_TOP else '<li data-until="%s" hidden>') % x["until"] + '<span class="w">%s</span><a href="#p-%s">%s</a><span class="e">%s</span></li>'
                 % (esc(x.get("when_" + lang) or x["date_text_" + lang]), x["id"], esc(x["title_" + lang]), esc(x.get("short_" + lang) or x["effect_" + lang])))
    o += ["</ol>", "</div>", '<details class="sim-read"><summary>%s</summary>' % esc(w["more"]), '<ol class="pl-l">']
    for x in rows:
        o.append('<li id="p-%s" data-until="%s"><p class="w">%s</p><div><h3>%s</h3><p>%s</p><p><b>%s</b> %s <a href="%s" target="_blank" rel="noopener" title="%s">%s ↗</a></p></div></li>'
                 % (x["id"], x["until"], esc(x["date_text_" + lang]), esc(x["title_" + lang]), esc(x["what_" + lang]), esc(w["eff"]), esc(x["effect_" + lang]), attr(x["source_url"]), attr(x["source_title"]), esc(w["src"])))
    o.append('<li><p class="w">%s</p><div><h3>%s</h3><p>%s</p></div></li>' % (esc(w["uw"]), esc(w["ut"]), esc(w["ud"])))
    o += ["</ol>", '<p class="pl-n">%s <a target="_top" href="%s">%s →</a></p>' % (esc(w["note"].format(d=ds)), CROSS[lang][1], esc(w["flash"])), "</details>",
          '<p class="sim-foot"><span class="t">%s</span> <span class="sim-upd"></span></p>' % esc(w["foot"]), "</section>"]
    return "\n".join(o)


# ---------------------------------------------------------------- 頁から読む物（中身の印つき）
# 前の見た目・前の台本が、来たことのある人のブラウザに残っていても、頁と必ずそろうように、住所に中身の印を付ける
FILES = ("sim.css", "sim.js", "sim-earn.js", "sim-day.js", "research-tool.js")


def ver(name):
    """/sim.js → /sim.js?v=<中身の印8字>"""
    with open(os.path.join(ROOT, name), "rb") as fh:
        return "/%s?v=%s" % (name, hashlib.md5(fh.read()).hexdigest()[:8])


def head():
    """頁の head の終わり（theme.css の後）に足す2行。"""
    return '<link rel="stylesheet" href="%s">\n<script>document.documentElement.classList.add("sim-on")</script>' % ver("sim.css")


def scripts(suf):
    """頁の終わりの台本。suf＝住所の終わり（""・"-day" の2頁は、同じ道具）。"""
    fs = ["sim.js"] + (["sim-day.js", "sim-earn.js"] if suf in ("", "-day") else [])
    return "\n".join('<script src="%s" defer></script>' % ver(f) for f in fs)


def pages():
    return ["%scolumn-bess-earnings%s.html" % (p, t[0]) for p in ("", "en/", "zh-") for t in TABS]


def shared():
    """同じ sim.css・sim.js を読むほかの頁（市場リサーチの入口・市場ノート 見通し）。見た目を直した回に、こちらの印も同じ回で打つ。"""
    return [p for p in ("research/index.html", "en/research/index.html", "research/flash/index.html", "en/research/flash/index.html") if os.path.exists(os.path.join(ROOT, p))]


def stamp(write=True):
    """24頁と、同じ部品を読む見通しの頁の印を、いまのファイルの中身に合わせる。→ 印が違っていた頁。"""
    bad = []
    for p in pages() + shared():
        f = os.path.join(ROOT, p)
        with open(f, encoding="utf-8") as fh:
            s = fh.read()
        t = re.sub(r'(?<=")/(%s)\?v=[0-9a-f]{8}(?=")' % "|".join(re.escape(x) for x in FILES), lambda m: ver(m.group(1)), s)
        t = with_terms_file(p, t)   # 取引所の免責事項（決まった出典の字がある頁だけ）
        if t != s:
            bad.append(p)
            if write:
                with open(f, "w", encoding="utf-8") as fh:
                    fh.write(t)
    return bad


def _day():
    import importlib.util
    sp = importlib.util.spec_from_file_location("sim_day", os.path.join(ROOT, "scripts/sim_day.py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def day_about(lang):
    """「1日の動き」の数え方と出どころ（「この計算の説明を読む」の中に置く）。"""
    return _day().about(sys.modules.get(__name__) or _self(), lang)


def day_free(lang):
    return _day().free(lang)


def _self():
    import types
    return types.SimpleNamespace(**globals())


def load():
    with open(os.path.join(ROOT, "research/earnings/data.json"), encoding="utf-8") as fh:
        return json.load(fh)


def day_pages(today=None):
    """売上ラボの2つの頁（日英中）に焼いてある絵を、いちばん新しい日で焼き直す（段①の今月の棒と、段②の一覧が毎日替わる）。絵が替わった頁だけ書き、更新の日と sitemap の日も同じ日にする。→ 書いた頁。
    前は焼いた日が手で直すまで残り、開いた瞬間だけ前の日の額が出て、台本が動くと新しい日に替わっていた（2026-12-30）。"""
    import datetime
    t0, out, sm = today or datetime.date.today(), [], os.path.join(ROOT, "sitemap.xml")
    iso, fig = t0.isoformat(), re.compile(r'<figure class="[^"]*" id="f56-(?:map|day)".*?</figure>', re.S)
    say = {"ja": "%d.%02d.%02d" % (t0.year, t0.month, t0.day), "zh": "%d.%02d.%02d" % (t0.year, t0.month, t0.day),
           "en": "%s %d, %d" % (["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][t0.month - 1], t0.day, t0.year)}
    baked = re.compile(r'data-baked="([^"]*)"')
    for step, lang, p in [(n, g, x % u) for n, u in ((1, ""), (2, "-day")) for g, x in (("ja", "column-bess-earnings%s.html"), ("en", "en/column-bess-earnings%s.html"), ("zh", "zh-column-bess-earnings%s.html"))]:
        f = os.path.join(ROOT, p)
        with open(f, encoding="utf-8") as fh:
            s = fh.read()
        old, new = fig.findall(s), tool(lang, load(), step=step).strip()
        if len(old) != 1 or not fig.fullmatch(new):
            raise SystemExit("NG %s: 絵の所が1つに決まらない（書かない）" % p)
        a, b = baked.search(old[0]).group(1), baked.search(new).group(1)
        upd = re.search(r'<span class="sim-upd">.*?</span>', old[0], re.S)   # 図の下の「更新」は、頁を組む時に入れた物を持ち越す（日は下で今日に替える）
        new = new.replace('<span class="sim-upd"></span>', upd.group(0)) if upd else new
        if b < a or new == old[0]:
            continue
        s = s.replace(old[0], new)
        s = re.sub(r'(?<="dateModified": ")\d{4}-\d\d-\d\d(?=")', iso, s)
        s = re.sub(r'<time datetime="[^"]*" data-c56-last>[^<]*</time>', '<time datetime="%s" data-c56-last>%s</time>' % (iso, say[lang]), s)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(s)
        out.append(p)
    if out:
        with open(sm, encoding="utf-8") as fh:
            x = fh.read()
        for p in out:
            loc = re.escape("<loc>https://www.scix.co.jp/%s</loc>" % p[:-5])
            x = re.sub(r"(%s(?:(?!</url>).)*?<lastmod>)[^<]*" % loc, lambda m: m.group(1) + iso, x, flags=re.S)
        with open(sm, "w", encoding="utf-8") as fh:
            fh.write(x)
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["day"]:
        x = day_pages()
        print("売上ラボの頁を焼き直した: %d %s" % (len(x), " ".join(x)))
        sys.exit(0)
    if sys.argv[1:2] == ["stamp"]:
        x = stamp("--check" not in sys.argv)
        print(("印が違う頁" if "--check" in sys.argv else "印を打ち直した頁") + ": %d %s" % (len(x), " ".join(x)))
        sys.exit(1 if x and "--check" in sys.argv else 0)
    print(__doc__)
