#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""売上ラボ（/column-bess-earnings* の8頁・日英中）の画面の部品（2026-12-27）。

中島さん 2026-12-27「全体的に地味な部品で全然わからない。いまは解析ツールになっているから、解析ツールのボタンとして配置してくれ」
「２MWの蓄電所は市場リサーチともコラムとも違う」「ネガポジをやるやらないも選択肢に入れて」
「NotePC考えると、左にメニューがあったほうが良くない。縦だと狭いよね。…切り替えながら結果見るから重要」。

画面の形: 左の道（tabs）＋条件の板（board）＋結果（div.sim-res）。横767以下は、結果が上・条件は下からの引き出し（dock が開く）。
ここが持つ物（読むのは作業域の column56/台本/c56build.py・sim_ui.py・c56_research.py）:
  NAME                 見せる名前。元は scripts/lab_name.py
  tabs(lang, cur)      道（道具5枚＋「この計算について」3枚）。横1024以上は左の縦の帯・下は上の横の帯（見た目は sim.css だけで替わる）
  board(lang, inner)   条件の板と、スマホの下の帯
  tool(lang, d, ...)   ①「試算する」。最新の月・全部の市場の数で焼く（JavaScript が動かない時はこの絵がそのまま見える）
  day_tool(lang)       ③「1日」（中身は scripts/sim_day.py と /sim-day.js）
  panel(inner, lang)   「しくみ」の頁の図の操作盤の箱（図のすぐ上に置く前の形）
  open_summary(t, lang)  開く所（details）の見出し
  plan(lang, day)      ⑤これから の年表（元は scripts/data/sim_plan.json）
見た目は /sim.css。動きは /sim.js（管区と月の引き継ぎ・引き出し）・/sim-earn.js（①・data.json を後から読む）・/sim-day.js（③）。
頁からは、どれも中身の印（?v=…）を付けた住所で読む（ver()）。見た目か台本を直したら `python3 scripts/sim_earn.py stamp` で24頁と見通しの頁の印を打ち直す（selftest_sim_pages.mjs が、印と中身が同じかを見る）。
数の元は research/earnings/data.json だけ（形は版3: c・cap・combos_ng0・net・net_ng0・cap_net。版2 の時はネガポジと手元の切り替えを隠す）。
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
from eprx_credit import credit  # noqa: E402  取引所が示した決まりの出典の字
HOME = {"ja": ("ホーム", "/"), "en": ("Home", "/en"), "zh": ("首页", "/zh")}
MN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# ---------------------------------------------------------------- 上の札
# (住所の終わり, 名前 日英中, 色, 字の色, 絵)。前の5つが道具、後の3つが「この計算について」
TABS = [
    ("", ("試算する", "Simulate", "试算"), "#2563EB", "#1D4ED8",
     '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>'),
    ("-areas", ("毎月", "Monthly", "每月"), "#0891B2", "#0E7490", '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>'),
    ("-day", ("1日", "Day", "一天"), "#F59E0B", "#B45309",
     '<circle cx="8.5" cy="9" r="3.2"/><path d="M8.5 2.6v1.4M2.4 9h1.4M4.2 4.7l1 1M12.8 4.7l-1 1M4.2 13.3l1-1"/><path d="M21 17.2A5.6 5.6 0 1 1 15 10.1a4.4 4.4 0 0 0 6 7.1z"/>'),
    ("-sources", ("中身", "Mix", "构成"), "#10B981", "#047857", '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5V12h8.5M12 12l-6 6"/>'),
    ("-build", ("これから", "Outlook", "今后"), "#7C3AED", "#6D28D9", '<path d="M3 12h15M13 6l6 6-6 6"/><circle cx="5" cy="12" r="1.6"/><circle cx="10" cy="12" r="1.6"/>'),
    ("-markets", ("しくみ", "Basics", "原理"), "#64748B", "#475569", '<path d="M12 3l9 5-9 5-9-5zM3 13l9 5 9-5"/>'),
    ("-skill", ("数式", "Formulas", "公式"), "#64748B", "#475569", '<path d="M18 5H6.5l6 7-6 7H18"/>'),
    ("-actuals", ("計算の確かめ", "Accuracy check", "计算验证"), "#64748B", "#475569", '<path d="M4 12.5l5 5L20 6.5"/>'),
]
NTOOL = 5
ABOUT = {"ja": "この計算について", "en": "About the numbers", "zh": "关于本计算"}

W = {
    "ja": dict(
        panel="操作盤", hint="押すと、下の図がその場で変わります", bd="条件", dk="条件を変える", cp="リンクを写す", rs="戻す", x="閉じる", month="月", area="管区", prev="前の月", next="次の月", on="入", off="切", open="開く", close="閉じる",
        g_month="月", g_mkt="出す市場", g_ng="充電しながら待機も売る", g_ng_s="（ネガポジ）", g_view="見る額", g_view_b="見る額",
        presets=["全部", "一次＋卸だけ", "卸だけ"], ng=["やる", "やらない"], view=["売上", "手元に残る額"],
        view_s=["料金を引く前", "送電の料金などを引いた後"],
        mk=["一次調整力", "複合商品", "二次・三次調整力", "卸電力市場", "容量市場"],
        mk_s=["いちばん速く動く待機", "待機をまとめて売る", "少しゆっくり動く待機", "安く充電し、高く売る", "数年先に、出せる力"],
        wait="待機＝電気が足りない時や余る時に備えて、すぐ動ける状態で待つこと",
        ng_why="卸と待機の市場を両方入れた時だけ選べます",
        ng_ok="充電している間も、待機の代金を受け取る",
        reset="はじめに戻す", copy="この選び方のリンクを写す", copied="写しました",
        ans="{m}は、<b>{a}</b>がいちばん多く <strong>月{v}</strong>", ans_net="{m}に手元に残る額は、<b>{a}</b>がいちばん多く <strong>月{v}</strong>",
        ans_tie="{m}は、<b>{a}</b>が <strong>月{v}</strong>前後でほぼ並びます", ans_net_tie="{m}に手元に残る額は、<b>{a}</b>が <strong>月{v}</strong>前後でほぼ並びます", sep=["・", "・"],
        pre_s=["", "", "完工から約3か月の目安"],
        ws="需給調整市場に参加するまで（当社の目安で完工から約3か月・手続きの進み方で変わります）は、この形です。動き始めの1〜3週間はほとんど稼げず、最初の月はこの額の6割ほどの例があります。",
        real="実際の蓄電所の売上は、この計算より低めです（同じ市場に出した計算とくらべて、真ん中の月で約7割）。", real_s="「計算の確かめ」の図に出していない月（動き始めの月など）もふくめた数です。", real_l="計算の確かめを見る",
        shikoku="四国では、二次調整力②と三次調整力①・②に蓄電池がすぐには参加できず、電力会社の準備が済むまで待つ事があります。その間は、この額より低くなります。",
        low="いちばん少ないのは{a}で、月{v}です。", less="全部の市場に出した時より 月{v} 少ない（9管区の平均）", more="全部の市場に出した時より 月{v} 多い（9管区の平均）",
        same="全部の市場に出した時と、ほぼ同じです（9管区の平均）", pv_up="{m}より 月{v} 多い（9管区の平均）", pv_dn="{m}より 月{v} 少ない（9管区の平均）", few="<b>{a}</b>は、全部に出した時より多くなっています。次の日の値段は前もって分からないので、出す市場が少ない方が、たまたま多くなる月があります。", few_l="決め方を「数式」で見る", none="市場を1つ以上入れてください。",
        how="数え方（この額の決まりと出どころ）", see="結果を見る",
        cap="管区ごとの、1か月の売上", sub="当社の計算・2MW・8MWh の蓄電所1基・料金を引く前・税抜",
        cap_net="管区ごとの、1か月の手元に残る額", sub_net="当社の計算・2MW・8MWh の蓄電所1基・送電の料金、再エネ賦課金、取引所の手数料、止まる日の分を引いた後・税抜",
        lg="色が濃いほど多い", bars_h="管区を押すと、下の毎月の棒グラフがその管区に替わります", diff_h="全部の市場との差", ref="黒い線＝全部の市場に出した時の額",
        det="{a}の、毎月の売上", det_net="{a}の、毎月の手元に残る額", det_s="上で選んだ市場のまま・{r}・単位は万円", det_sum="12か月の合計", det_n="{n}か月の合計",
        go="{a}を、ほかの図で見る", go_l=["毎月", "1日", "中身"], minus="−",
        note="市場は、一次調整力・二次調整力②・三次調整力①・三次調整力②・複合商品・卸電力市場・容量市場です。待機を売るだけで、待機中は電気を出さなかった場合の額です（卸電力市場の充電と放電は入っています）。"
             "容量市場は、その月の年度の値段で落札した場合の額（月{c0}〜{c1}万円）です。2026年3月13日までは待機の申し込みが3時間ごとでした。選んだ市場は、足して良くなる日だけ使います。",
        src="出典: " + credit("ja") + "。日本卸電力取引所・電力広域的運営推進機関の公表データも合わせて集計",
        aria="日本地図と棒の図。{m}の1か月の額を管区ごとに示す。{vals}。", err="数を読めませんでした。頁を開き直してください。", noscript="",
    ),
    "en": dict(
        panel="Controls", hint="Tap to change the chart below", bd="Settings", dk="Change settings", cp="Copy link", rs="Reset", x="Close", month="Month", area="Area", prev="Previous month", next="Next month", on="On", off="Off", open="Open", close="Close",
        g_month="Month", g_mkt="Markets to sell in", g_ng="Sell standby while charging", g_ng_s="", g_view="Amount to show", g_view_b="Show",
        presets=["All", "Primary + wholesale", "Wholesale only"], ng=["Yes", "No"], view=["Revenue", "Left in hand"],
        view_s=["before charges", "after grid charges and other costs"],
        mk=["Primary reserve", "Composite product", "Secondary / tertiary", "Wholesale market", "Capacity market"],
        mk_s=["The fastest standby", "Several standbys as one", "Slower standby", "Charge cheap, sell high", "Capacity, years ahead"],
        wait="Standby = being paid to stay ready in case the grid runs short of or has too much power",
        ng_why="Needs wholesale and a standby market on",
        ng_ok="Paid for standby even while charging",
        reset="Reset", copy="Copy a link to this view", copied="Copied",
        ans="{m}: <b>{a}</b> earns the most, <strong>{v} a month</strong>", ans_net="{m}: <b>{a}</b> keeps the most, <strong>{v} a month</strong>",
        ans_tie="{m}: <b>{a}</b> lead, at about <strong>{v} a month</strong>", ans_net_tie="{m}: <b>{a}</b> keep the most, about <strong>{v} a month</strong>", sep=[", ", " and "],
        pre_s=["", "", "about the first 3 months"],
        ws="This is how a plant earns until it joins the balancing market (about 3 months after completion by our estimate; it depends on how the procedures go). Plants earn very little in their first 1–3 weeks, and in some cases the first month came to about 60% of this amount.",
        real="Operating plants have earned less than this calculation: in the middle month, about 70% of our figure for the same markets.", real_s="That includes months not shown in the accuracy-check chart, such as the first months of operation.", real_l="See the accuracy check",
        shikoku="In Shikoku, batteries may not be able to join Secondary Reserve 2 and Tertiary Reserve 1 and 2 right away; they may have to wait until the power company has prepared its system. Until then, the amount is lower than this.",
        low="The lowest is {a}, at {v} a month.", less="{v} a month less than selling in every market (average of the 9 areas)", more="{v} a month more than selling in every market (average of the 9 areas)",
        same="About the same as selling in every market (average of the 9 areas)", pv_up="{v} a month more than {m} (average of the 9 areas)", pv_dn="{v} a month less than {m} (average of the 9 areas)", few="<b>{a}</b> earned more than when selling in every market. Tomorrow's prices cannot be known in advance, so in some months fewer markets happen to earn more.", few_l="See how we decide, in Formulas", none="Turn on at least one market.",
        how="How this is counted, and sources", see="See the result",
        cap="Monthly revenue by area", sub="Our calculation · one 2MW / 8MWh battery · before charges · excluding tax",
        cap_net="Money left in hand per month, by area", sub_net="Our calculation · one 2MW / 8MWh battery · after grid charges, the renewable levy, exchange fees and days out of service · excluding tax",
        lg="Darker = more", bars_h="Tap an area to switch the monthly chart below", diff_h="vs all markets", ref="Black line = selling in every market",
        det="{a}: revenue month by month", det_net="{a}: money left in hand month by month", det_s="With the markets chosen above · {r} · ¥ million", det_sum="12-month total", det_n="{n}-month total",
        go="See {a} in other charts", go_l=["Monthly", "Day", "Mix"], minus="−",
        note="Markets: Primary, Secondary 2, Tertiary 1, Tertiary 2 and composite reserve products, the wholesale market and the capacity market. The figures assume the battery only sells standby and is not asked to deliver power while on standby (wholesale charging and discharging are included). "
             "The capacity market is added as the amount for a plant that won at the price for the fiscal year of that month (¥{e0}M–¥{e1}M a month). Until March 13, 2026, standby was offered in 3-hour blocks. A market you choose is used only on days when adding it helps.",
        src="Source: " + credit("en") + " Data published by the Japan Electric Power Exchange and the Organization for Cross-regional Coordination of Transmission Operators is also used",
        aria="Map of Japan and bar chart of the monthly amount by area for {m}. {vals}.", err="Could not load the figures. Please reload the page.", noscript="",
    ),
    "zh": dict(
        panel="操作面板", hint="点一下，下面的图马上变化", bd="条件", dk="更改条件", cp="复制链接", rs="恢复", x="收起", month="月份", area="分区", prev="上个月", next="下个月", on="开", off="关", open="展开", close="收起",
        g_month="月份", g_mkt="参加的市场", g_ng="充电时也出售待命", g_ng_s="（负正调节）", g_view="查看的金额", g_view_b="金额",
        presets=["全部", "只有一次＋批发", "只有批发"], ng=["做", "不做"], view=["销售额", "到手金额"],
        view_s=["扣除费用之前", "扣除输电费用等之后"],
        mk=["一次调频", "复合商品", "二次・三次备用", "批发电力市场", "容量市场"],
        mk_s=["动作最快的待命", "几种待命合在一起", "动作稍慢的待命", "便宜时充，贵时卖", "几年后的供电能力"],
        wait="待命＝为电力不足或过剩做准备，保持随时可以动作的状态",
        ng_why="批发和待命的市场都打开时才能选择",
        ng_ok="充电期间也收取待命费用",
        reset="恢复初始", copy="复制这个选择的链接", copied="已复制",
        ans="{m}，<b>{a}</b>最多，<strong>每月{v}</strong>", ans_net="{m}的到手金额，<b>{a}</b>最多，<strong>每月{v}</strong>",
        ans_tie="{m}，<b>{a}</b>大致相同，都在<strong>每月{v}</strong>左右", ans_net_tie="{m}的到手金额，<b>{a}</b>大致相同，都在<strong>每月{v}</strong>左右", sep=["、", "、"],
        pre_s=["", "", "完工后约3个月的参考"],
        ws="在参加辅助服务市场之前（按本公司估计，完工后约3个月，视手续进度而定），就是这种形式。刚开始运行的1〜3周几乎赚不到钱，有的电站第一个月只有这个金额的六成左右。",
        real="实际储能电站的销售额低于本计算（与参加相同市场的计算相比，居中的月份约为七成）。", real_s="其中也包括“计算验证”的图中没有列出的月份（例如刚开始运行的月份）。", real_l="查看计算验证",
        shikoku="在四国，储能电池可能无法马上参加二次调频②和三次备用①・②，需要等到电力公司做好准备。在此期间，金额会低于这个数字。",
        low="最少的是{a}，每月{v}。", less="比参加全部市场时 每月少{v}（9个分区的平均）", more="比参加全部市场时 每月多{v}（9个分区的平均）",
        same="与参加全部市场时大致相同（9个分区的平均）", pv_up="比{m}每月多{v}（9个分区的平均）", pv_dn="比{m}每月少{v}（9个分区的平均）", few="<b>{a}</b>比参加全部市场时更多。第二天的价格无法事先知道，所以有些月份参加的市场较少，反而碰巧更多。", few_l="在“公式”页查看决定方法", none="请至少打开一个市场。",
        how="计算方法（金额的规则和来源）", see="查看结果",
        cap="各分区每月的销售额", sub="本公司的计算・2MW・8MWh 的储能电站1座・扣除费用之前・不含税",
        cap_net="各分区每月的到手金额", sub_net="本公司的计算・2MW・8MWh 的储能电站1座・扣除输电费用、可再生能源附加费、交易所手续费和停机日之后・不含税",
        lg="颜色越深，金额越多", bars_h="点击分区，下面的每月柱状图会切换到该分区", diff_h="与全部市场的差", ref="黑线＝参加全部市场时的金额",
        det="{a}每个月的销售额", det_net="{a}每个月的到手金额", det_s="按上面选择的市场・{r}・单位：万日元", det_sum="12个月合计", det_n="{n}个月合计",
        go="用其他图查看{a}", go_l=["每月", "一天", "构成"], minus="−",
        note="市场包括一次调频、二次调频②、三次备用①、三次备用②、复合商品、批发电力市场和容量市场。金额按只出售待命、待命期间不送出电力计算（批发电力市场的充放电计算在内）。"
             "容量市场按该月所属年度的价格中标计算（每月{c0}〜{c1}万日元）。2026年3月13日之前，待命按每3小时申报。所选的市场，只在加进来以后成绩变好的日子使用。",
        src="来源：" + credit("zh") + "。并使用日本批发电力交易所、电力广域运营推进机关的公布数据",
        aria="日本地图和条形图。按分区表示{m}1个月的金额。{vals}。", err="无法读取数字，请重新打开页面。", noscript="",
    ),
}


def esc(t):
    return html.escape(str(t), quote=False)


def attr(t):
    return html.escape(str(t), quote=True)


def tint(hx, a=0.13):
    r, g, b = (int(hx[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(round(255 - (255 - c) * a) for c in (r, g, b))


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


def ym_label(ym, lang, short=False):
    y, m = int(ym[:4]), int(ym[5:7])
    if lang == "en":
        return "%s %d" % (MN[m - 1][:3] if short else MN[m - 1], y)
    return "%d年%d月" % (y, m)


# ---------------------------------------------------------------- 部品
def icon(paths, size=18):
    return ('<svg viewBox="0 0 24 24" width="%d" height="%d" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true" focusable="false">%s</svg>' % (size, size, paths))


def tabs(lang, cur="", cls="sim-tabs"):
    """道の札。cur＝いまの頁の住所の終わり。横1024以上は左の縦の帯・それより狭い画面は上の横の帯（同じ札・見た目は sim.css）。"""
    j = LI[lang] - 1
    li = []
    for k, (suf, names, c, cd, ic) in enumerate(TABS):
        if k == NTOOL:
            li.append('<li class="sim-tabs-sep"><span>%s</span></li>' % esc(ABOUT[lang]))
        here = ' aria-current="page"' if suf == cur else ""
        li.append('<li%s><a class="sim-tab" target="_top" href="%s%s" data-sim-link style="--c:%s;--cd:%s;--cl:%s"%s><span class="sim-tab-i">%s</span><span class="sim-tab-t">%s</span></a></li>'
                  % (' class="sim-tabs-sub"' if k >= NTOOL else "", BASE_PATH[lang], suf, c, cd, tint(c), here, icon(ic), esc(names[j]).replace("計算の確かめ", "計算の<wbr>確かめ")))
    return '<nav class="%s" aria-label="%s"><ul>%s</ul></nav>' % (cls, attr(NAME[lang]), "".join(li))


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
    return ('<div class="sim-month"><button type="button" class="sim-prev" aria-label="%s">◀</button><select class="sim-ym" aria-label="%s">%s</select>'
            '<button type="button" class="sim-next" aria-label="%s">▶</button></div>' % (attr(w["prev"]), attr(w["month"]), opts, attr(w["next"])))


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


def fill(v, lo, hi):
    t = 0.0 if hi <= lo else max(0.0, min(1.0, (v - lo) / (hi - lo)))
    return "#%02X%02X%02X" % tuple(rnd(a + (b - a) * t) for a, b in zip(C0, C1))


def nice_top(v):
    for s in (50, 100, 200, 250, 500, 1000):
        if v / s <= 5:
            return s * max(1, math.ceil(v / s)), s
    return 1000 * math.ceil(v / 1000), 1000


def lead(v):
    """1位と2位の差が1%より小さい時は「ほぼ並ぶ」と書く（1つの管区を1番と言い切らない・2026-12-27）。→ (並ぶ管区の番号〔多い順〕, まるめた額) か None。
    並ぶ組＝いちばん多い額の5%以内。額は平均を上から2けたにまるめる。sim-earn.js の lead() と、作業域の column56/c56_text.py の lead() も同じ決まり。"""
    o = sorted(range(len(v)), key=lambda i: (-v[i], i))
    top = v[o[0]]
    if rnd(top) < 10 or (top - v[o[1]]) / top >= 0.01:
        return None
    g = [i for i in o if v[i] >= top * 0.95]
    if len(g) > 5:
        g = [i for i in o if v[i] >= top * 0.99]
    a = sum(v[i] for i in g) / len(g)
    u = 10 ** (len(str(rnd(a))) - 2)
    return g, rnd(a / u) * u


def join(names, lang):
    a, b = W[lang]["sep"]
    return a.join(names[:-1]) + b + names[-1] if len(names) > 1 else names[0]


def about(n, lang):
    """まるめた額の字（1,400万円・¥14M）。"""
    return "¥%gM" % (n / 100.0) if lang == "en" else money(n, lang)


def answer(lang, ym, v, view=0):
    """答えの1行（HTML）。"""
    w, g = W[lang], lead(v)
    if g:
        return w["ans_net_tie" if view else "ans_tie"].format(m=ym_label(ym, lang), a=esc(join([AREAS[i][LI[lang]] for i in g[0]], lang)), v=esc(about(g[1], lang)))
    hi = max(range(len(v)), key=lambda i: v[i])
    return w["ans_net" if view else "ans"].format(m=ym_label(ym, lang), a=esc(AREAS[hi][LI[lang]]), v=esc(money(v[hi], lang)))


def note(lang, d):
    """数え方の注（容量市場の額の幅は data.json から）。"""
    c = [r["cap"] for rows in d["data"].values() for r in rows]
    return W[lang]["note"].format(c0=rnd(min(c)), c1=rnd(max(c)), e0="%.2f" % (min(c) / 100), e1="%.2f" % (max(c) / 100))


# 数え方の細かい所（「試算する」の「数え方」の中の箇条。2026-12-27 に /research/earnings の頁から移した文のうち、ほかの頁に無かった物）
HOW = {
    "ja": ["待機の代金は、待機を売るだけの額です。待機中に指示で電気を出すと、この額より少なくなります。",
           "一次調整力は、専用線が無くても出せる「オフライン」の枠です。複合商品は、一次調整力・二次調整力②・三次調整力①の3つに、1つの値段でまとめて申し込む形です。二次・三次調整力は、二次調整力②・三次調整力①・三次調整力②を別々に出した分の合計です。どれも、アグリゲーター（電池をまとめて動かす会社）の「簡易指令」というしくみが要ります。",
           "卸電力市場を外すと、毎日すべての時間を待機に出したとして数えます。卸電力市場だけにすると、毎日1回、安い時間に充電し、高い時間に放電したとして数えます（待機を売らないので、4時間ぶんを使い切ります）。",
           "待機のための電気代は、待機に出した日は毎日引いています。棒の中では、選んだ市場のうち、その月にいちばん大きい色から引いています。量と単価は「数式」の頁にあります。",
           "一次調整力は、その管区に申し込みが1つも無い時間もあります。その時も、前もって見えていた値段で申し込み、一緒に買われる地域で通る時だけ、その値段で数えます。",
           "「充電しながら待機も売る」を「やらない」にすると、充電している時間は待機に出さない形で数え直した額になります。卸電力市場と、待機の市場を両方入れた時だけ変わります。",
           "「手元に残る額」は、売上から、送電の料金・再エネ賦課金・取引所の手数料・止まる日（点検や故障）の分・待機のための電気代を引いた額です。アグリゲーターへの手数料・保守・保険・土地代・税・建てるお金は引いていません。容量市場からは何も引いていません。送電の料金は、市場に出さなくても毎月かかるので、選ぶ市場が少ないと、0より小さくなる月や管区があります。"],
    "en": ["Standby revenue is the payment for standing by only. If the battery is told to deliver electricity while on standby, the amount would be lower than shown.",
           "Primary reserve here is the “offline” slot, which needs no dedicated line. The composite product is one bid at one price for three kinds of standby: primary reserve, secondary reserve 2 and tertiary reserve 1. Secondary / tertiary is the total of secondary reserve 2, tertiary reserve 1 and tertiary reserve 2, each sold separately. All of them need the simplified dispatch system of an aggregator (a company that runs batteries as a group).",
           "With the wholesale market off, every hour of every day goes to standby. With only the wholesale market on, the battery charges once a day in cheap hours and discharges in dear hours (it uses the full 4 hours, as it sells no standby).",
           "The electricity cost for standby is deducted for every day with standby. In the bars, it is taken from whichever chosen market is largest that month. The quantity and price are on the Formulas page.",
           "In some hours an area has no primary reserve bids of its own. We still bid at a price based on what was already published, and count it at that price only when it clears in the group of areas that buy together.",
           "Set “Sell standby while charging” to “No” to see the amount when the battery offers no standby during the hours it charges. It only changes the figure when the wholesale market and at least one standby market are both on.",
           "“Left in hand” is revenue minus grid charges, the renewable energy surcharge, exchange fees, days out of service (inspection or faults) and the electricity cost for standby. Aggregator fees, maintenance, insurance, land, taxes and the cost of building are not deducted, and nothing is deducted from the capacity market. Grid charges are due every month even with no sales, so with few markets chosen the figure can fall below zero in some months and areas."],
    "zh": ["待命的收入只是出售待命所得的金额。如果在待命期间按指令放电，金额会低于这里显示的数字。",
           "一次调频是不需要专用线路也能参加的“离线”名额。复合商品是用一个价格，同时申报一次调频、二次调频②、三次备用①这三种待命。二次・三次备用是二次调频②、三次备用①、三次备用②分别出售的合计。这些都需要聚合商（把多个电池一起运行的公司）的“简易指令”系统。",
           "关闭批发电力市场时，按每天所有时间都用于待命来计算。只打开批发电力市场时，按每天一次、在便宜的时间充电、在贵的时间放电来计算（因为不出售待命，所以用满4小时的电量）。",
           "待命所需的电费，在有待命的日子每天都扣除。在条形图中，从所选市场里当月金额最大的颜色中扣除。用量和单价见“公式”页。",
           "有些时间，某个分区连一份一次调频的申报都没有。这时也按事先能看到的价格申报，只有在一起采购的地区中能成交时，才按该价格计算。",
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
         "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": base + "/research/earnings/data.json"}], "creditText": w[5] % (w[0], url)}
    return '<script type="application/ld+json" data-sim-dataset>%s</script>' % json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


# ---------------------------------------------------------------- 地図
# 名前と額の字の置き場（x, y, 引き出し線の先か None）。形は scripts/data/sim_map.json（今までの図1 と同じ形）
LAB = [(262, 80, None), (255, 126, None), (238, 196, (200, 190)), (204, 240, (155, 200)), (96, 134, (137, 166)),
       (166, 270, (117, 208)), (34, 187, (68, 210)), (96, 277, (88, 232)), (30, 292, None)]


def map_svg(lang, vals, fmt=None):
    fmt = fmt or (lambda v: money(v, lang))
    polys = json.load(open(os.path.join(ROOT, "scripts/data/sim_map.json"), encoding="utf-8"))
    lo, hi = min(vals), max(vals)
    o = ['<svg class="sim-map" viewBox="-6 0 306 312" role="img" aria-hidden="true">']
    o.append('<g transform="translate(1.6 2.2)" fill="#1F2A48" opacity=".14">%s</g>' % "".join('<polygon points="%s"/>' % p for ps in polys for p in ps))
    for i, ps in enumerate(polys):
        o.append('<g class="sim-a" data-i="%d" fill="%s">%s</g>' % (i, fill(vals[i], lo, hi), "".join('<polygon points="%s"/>' % p for p in ps)))
    for i, (x, y, to) in enumerate(LAB):
        if to:
            o.append('<path class="sim-ld" d="M%s %sL%s %s"/><circle class="sim-dt" cx="%s" cy="%s" r="1.9"/>' % (x, y - (4 if to[1] > y else 16), to[0], to[1], to[0], to[1]))
    for i, (x, y, to) in enumerate(LAB):
        o.append('<g class="sim-l" data-i="%d"><text x="%s" y="%s">%s</text><text class="v" x="%s" y="%s">%s</text></g>'
                 % (i, x, y - 8, esc(AREAS[i][LI[lang]]), x, y + 6, esc(fmt(vals[i]))))
    o.append("</svg>")
    return "".join(o)


def switch(k, lang):
    w = W[lang]
    return ('<button type="button" class="sim-sw" role="switch" aria-checked="true" data-k="%d" style="--c:%s"><span class="n"><i aria-hidden="true"></i>%s</span>'
            '<span class="s">%s</span><span class="tg" aria-hidden="true"><em class="on">%s</em><em class="off">%s</em></span></button>'
            % (k, COL[k], esc(w["mk"][k]).replace("・三次", "・三次<wbr>"), esc(w["mk_s"][k]), esc(w["on"]), esc(w["off"])))


def tool(lang, d, fig_id="f56-map", ym=None, cap_html=None):
    """①の道具。d＝data.json。最新の月（ym を渡せばその月）・全部の市場・売上で焼く。"""
    w = W[lang]
    ym = ym if ym in d["months"] else d["months"][-1]
    rows = d["data"][ym]
    segs = [calc(r, ALL, True)[0] for r in rows]
    vals = [sum(s) for s in segs]
    top, _ = nice_top(max(vals))
    lo = min(range(9), key=lambda i: vals[i])
    grid = ('<div class="sim-g sim-g1 in">' + lb(w["g_month"]) + month_box(lang, d["months"], ym) + "</div>"
            + '<div class="sim-g sim-g2">' + lb(w["g_mkt"]) + seg("preset", w["presets"], subs=w["pre_s"], cls="sim-preset")
            + '<div class="sim-sws">%s</div><p class="sim-tipl" aria-hidden="true">%s</p></div>' % ("".join(switch(k, lang) for k in range(5)), esc(w["wait"]))
            + '<div class="sim-g sim-gn" hidden>' + lb(w["g_ng"], w["g_ng_s"]) + seg("ng", w["ng"]) + '<p class="sim-why"></p></div>'
            + '<div class="sim-g sim-gv in" hidden>' + lb(w["g_view_b"]) + seg("view", w["view"], subs=w["view_s"]) + "</div>")
    li = []
    for i, s in enumerate(segs):
        pos, bars = 0.0, ""
        for k in range(5):
            wd = max(0.0, s[k]) / top * 100
            bars += '<i class="s" style="left:%.2f%%;width:%.2f%%;background:%s"></i>' % (pos, wd, COL[k])
            pos += wd
        li.append('<li class="sim-row" data-i="%d"><button type="button" aria-pressed="false"><span class="nm">%s</span><span class="tr">%s<i class="ref" hidden></i></span>'
                  '<b class="v">%s</b><span class="d"></span></button></li>' % (i, esc(AREAS[i][LI[lang]]), bars, esc(money(vals[i], lang))))
    vals_t = ("、" if lang != "en" else "; ").join("%s %s" % (AREAS[i][LI[lang]], money(vals[i], lang)) for i in range(9))
    lg = "".join('<span><i style="background:%s"></i>%s</span>' % (COL[k], esc(w["mk"][k])) for k in range(5))
    text = {k: w[k] for k in ("ans", "ans_net", "ans_tie", "ans_net_tie", "sep", "shikoku", "low", "less", "more", "same", "pv_up", "pv_dn", "wait", "presets", "ng", "view", "mk", "g_ng", "cp", "few", "few_l", "none", "cap", "sub", "cap_net", "sub_net", "ng_why", "ng_ok", "det", "det_net", "det_s",
                              "det_sum", "det_n", "go", "go_l", "copied", "copy", "err", "aria")}
    ans = answer(lang, ym, vals)
    low = w["low"].format(a=AREAS[lo][LI[lang]], v=money(vals[lo], lang))
    out = ['<figure class="c56fig sim-w sim-tool" id="%s" data-sim-tool data-lang="%s" data-src="/research/earnings/data.json" data-base="%s">' % (fig_id, lang, BASE_PATH[lang]),
           board(lang, grid, [("sim-copy", w["cp"], w["copy"]), ("sim-reset", w["rs"], w["reset"])], "%s・%s" % (ym_label(ym, lang, True), w["presets"][0])),
           '<div class="sim-res">',
           '<figcaption class="c56cap"><b class="ft-t">%s</b>　<span class="ft-s">%s</span></figcaption>' % (esc(w["cap"]), esc(w["sub"])),
           '<div class="sim-ans" role="status"><p class="a">%s</p><p class="b">%s</p><p class="c" hidden></p></div>' % (ans, esc(low)),
           '<p class="sim-ws" role="status" hidden>%s</p>' % esc(w["ws"]),
           '<div class="sim-out"><div class="sim-mapbox">%s<p class="sim-lg"><span>%s</span><i style="background:linear-gradient(90deg,#F9E3F0,#B0247E)"></i></p></div>' % (map_svg(lang, vals), esc(w["lg"])),
           '<div class="sim-bars"><p class="sim-bars-h">%s</p><p class="sim-keys">%s</p><ol class="sim-rows">%s</ol><p class="sim-ref" hidden><i></i>%s</p></div></div>'
           % (esc(w["bars_h"]), lg, "".join(li), esc(w["ref"])),
           '<div class="sim-detail"></div>',      # 毎月の棒はいつも出す（中身は /sim-earn.js・中島さん 2026-12-27「この毎月の棒グラフほしい」）
           '<p class="sim-real"><b>%s</b> %s <a target="_top" href="%s-actuals">%s →</a></p>' % (esc(w["real"]), esc(w["real_s"]), BASE_PATH[lang], esc(w["real_l"])),
           '<details class="sim-open sim-how"><summary>%s</summary><p class="c56ft">%s</p><p class="c56ft">%s</p><ul class="c56notes">%s</ul><p class="c56ft">%s</p></details>'
           % (open_summary(esc(w["how"]), lang), esc(note(lang, d)), esc(w["shikoku"]), "".join("<li>%s</li>" % esc(x) for x in HOW[lang]), esc(w["src"])),
           '<p class="sim-sr">%s</p>' % esc(w["aria"].format(m=ym_label(ym, lang), vals=vals_t)),
           '<script type="application/json" class="sim-text">%s</script>' % json.dumps(text, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
           "</div>", "</figure>"]
    return "\n".join(out)


# ---------------------------------------------------------------- ほかの頁への道と、ほかの頁の図の札の字
# 市場の値段の頁（市場リサーチの見通し）への1本の道（中国語の見通しの頁は無いので英語の頁へ）
CROSS = {"ja": ("市場の値段の見通しを見る（市場リサーチ）→", "/research/flash"), "en": ("See the market price outlook (Market Research) →", "/en/research/flash"),
         "zh": ("查看市场价格展望（市场研究・英文）→", "/en/research/flash")}
HUB_CAP = {"ja": "月と市場を選んで、9つの管区を比べる", "en": "Pick a month and markets, compare the 9 areas", "zh": "选择月份和市场，比较9个分区"}

# ---------------------------------------------------------------- ⑤これから: 予定の年表
# 元は scripts/data/sim_plan.json（1件1行・日英中・出どころ）。過ぎた予定は until（その日まで出す）で落とす: 組む時に落とし、読む時も /sim.js が data-until で隠す。
PLAN_KIND = {"需給調整": ("#257de0", "待機の市場", "Standby market", "待命的市场"), "卸": ("#4a4a4a", "卸電力市場", "Wholesale market", "批发电力市场"),
             "容量": ("#0E7490", "容量市場", "Capacity market", "容量市场"), "料金": ("#9A3412", "送電の料金", "Grid charges", "输电费用"),
             "条件": ("#6D28D9", "建てる条件", "Building rules", "建设条件")}
PLAN_EFF = {"up": ("▲", "上がる", "Up", "增加"), "down": ("▼", "下がる", "Down", "减少"), "both": ("▲▼", "どちらもありうる", "Could go either way", "两种可能都有"),
            "rule": ("■", "条件が変わる", "Rules change", "条件改变")}
PW = {
    "ja": dict(h="これから、稼ぎが変わる予定", lead="いつ、何が変わり、蓄電所の稼ぎにどう効くかを、日付の順に並べました。", eff="稼ぎへの効き", src="もとの資料", y="{y}年",
               aria="{y0}年から{y1}年までの線の上の、{w}の所", undated="時期が決まっていない物", ut="待機の値段の上限", uw="この先の見直しの時期は未定",
               ud="待機の値段には上限があり、市場の様子で見直されます。2026年9月1日に下がりました（10円）。次に変わる時期は決まっていません。",
               note="予定は公表資料から当社がまとめました（{d}に確認）。過ぎた予定は自動で消えます。効きは、2MW・8MWh の蓄電所の売上や費用に向けた当社の見方です。", d="%d年%d月%d日",
               flash="毎日・毎週の細かい予定と値段の見通しは、市場リサーチへ"),
    "en": dict(h="What is due to change earnings", lead="What changes, when, and what it means for a battery's earnings, in date order.", eff="Effect on earnings", src="Source (Japanese)", y="{y}",
               aria="Position of “{w}” on a line from {y0} to {y1}", undated="No date set", ut="Price cap on standby", uw="Timing of the next review not decided",
               ud="Standby prices have a cap, which is reviewed as the market changes. It was lowered on September 1, 2026 (to ¥10). No date is set for the next change.",
               note="Compiled by ScienceX from published documents (checked {d}). Past items drop off automatically. The effect is our own view for the revenue and costs of a 2MW / 8MWh battery.", d="",
               flash="Day-to-day events and the price outlook are in Market Research"),
    "zh": dict(h="今后会改变收益的事项", lead="按日期顺序列出什么时候、什么会改变，以及对储能电站收益的影响。", eff="对收益的影响", src="原始资料（日文）", y="{y}年",
               aria="在{y0}年到{y1}年的线上，{w}的位置", undated="时间未定的事项", ut="待命价格的上限", uw="下一次调整的时间未定",
               ud="待命价格设有上限，会根据市场情况调整。2026年9月1日已下调（10日元）。下一次变动的时间尚未确定。",
               note="本公司根据公开资料整理（{d}确认）。已过去的事项会自动消失。影响是本公司对2MW・8MWh储能电站的销售额和费用的看法。", d="%d年%d月%d日",
               flash="每天、每周的细节事项和价格展望，请看市场研究（英文）"),
}


def plan_items(day=None):
    import datetime
    day = str(day or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date())[:10]
    with open(os.path.join(ROOT, "scripts/data/sim_plan.json"), encoding="utf-8") as fh:
        rows = json.load(fh)
    return sorted((x for x in rows if x["until"] >= day), key=lambda x: (x["date"], x["until"], x["id"]))


def _pos(day, y0, n):
    y, m, d = (int(x) for x in day.split("-"))
    return max(0.0, min(100.0, (y - y0 + (m - 1 + (d - 1) / 31.0) / 12.0) / n * 100))


def plan(lang, day=None):
    """年表（図）。1件＝いつ・線の上の場所・何が・効き。過ぎた物（until が day より前）は出さない。"""
    w, j, rows = PW[lang], LI[lang], plan_items(day)
    if not rows:
        return ""
    y0, y1 = min(int(x["date"][:4]) for x in rows), max(int(x["until"][:4]) for x in rows)
    n = y1 - y0 + 1
    ys = "".join("<i>%s</i>" % esc(w["y"].format(y=y)) for y in range(y0, y1 + 1))
    o = ['<section class="sim-plan" id="plan" style="--n:%d">' % n, '<h2 class="sim-h2">%s</h2>' % esc(w["h"]), '<p class="sim-plan-lead">%s</p>' % esc(w["lead"])]
    used = [k for k in ("up", "down", "both", "rule") if any(x["effect"] == k for x in rows)]
    o.append('<p class="sim-plan-keys"><b>%s</b>%s</p>' % (esc(w["eff"]), "".join('<span class="sim-eff e-%s"><i aria-hidden="true">%s</i>%s</span>' % (k, PLAN_EFF[k][0], esc(PLAN_EFF[k][j])) for k in used)))
    o.append('<div class="sim-plan-ax" aria-hidden="true"><span></span><span class="yr">%s</span><span></span><span></span></div>' % ys)
    o.append('<ol class="sim-plan-l">')
    for x in rows:
        c, kind = PLAN_KIND[x["market"]][0], PLAN_KIND[x["market"]][j]
        a, b = _pos(x["date"], y0, n), _pos(x["until"], y0, n)
        mark = ('<i class="bar" style="left:%.2f%%;width:%.2f%%"></i>' % (a, b - a)) if x["until"] != x["date"] else '<i class="dot" style="left:%.2f%%"></i>' % a
        o.append('<li data-until="%s" style="--c:%s"><div class="w"><b>%s</b><span class="k">%s</span></div>'
                 '<div class="tk" role="img" aria-label="%s"><span class="ln">%s</span><span class="yr" aria-hidden="true">%s</span></div>'
                 '<div class="b"><h3>%s</h3><p>%s</p><a href="%s" target="_blank" rel="noopener" title="%s">%s ↗</a></div>'
                 '<div class="e e-%s"><span class="sim-eff e-%s"><i aria-hidden="true">%s</i>%s</span><p>%s</p></div></li>'
                 % (x["until"], c, esc(x["date_text_" + lang]), esc(kind), attr(w["aria"].format(y0=y0, y1=y1, w=x["date_text_" + lang])), mark, ys,
                    esc(x["title_" + lang]), esc(x["what_" + lang]), attr(x["source_url"]), attr(x["source_title"]), esc(w["src"]),
                    x["effect"], x["effect"], PLAN_EFF[x["effect"]][0], esc(PLAN_EFF[x["effect"]][j]), esc(x["effect_" + lang])))
    o.append("</ol>")
    c, kind = PLAN_KIND["需給調整"][0], PLAN_KIND["需給調整"][j]
    o.append('<div class="sim-plan-u" style="--c:%s"><p class="t"><b>%s</b><span class="k">%s</span></p><p><b>%s</b>（%s）<br>%s</p></div>'.replace("（%s）", " (%s)" if lang == "en" else "（%s）")
             % (c, esc(w["undated"]), esc(kind), esc(w["ut"]), esc(w["uw"]), esc(w["ud"])))
    y, m, dd = (int(t) for t in max(x["checked"] for x in rows).split("-"))
    ds = "%s %d, %d" % (MN[m - 1], dd, y) if lang == "en" else w["d"] % (y, m, dd)
    o.append('<p class="sim-plan-n">%s</p>' % esc(w["note"].format(d=ds)))
    o.append('<p class="sim-plan-go"><a class="sim-btn" target="_top" href="%s">%s →</a></p>' % (CROSS[lang][1], esc(w["flash"])))
    o.append("</section>")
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
    """頁の終わりの台本。suf＝住所の終わり（""＝試算する・"-day"＝1日）。"""
    fs = ["sim.js"] + {"": ["sim-earn.js"], "-day": ["sim-day.js"]}.get(suf, [])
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
        if t != s:
            bad.append(p)
            if write:
                with open(f, "w", encoding="utf-8") as fh:
                    fh.write(t)
    return bad


def day_tool(lang, base=None):
    """③「1日」（scripts/sim_day.py）。"""
    import importlib.util
    sp = importlib.util.spec_from_file_location("sim_day", os.path.join(ROOT, "scripts/sim_day.py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m.tool(sys.modules.get(__name__) or _self(), lang, base)


def _self():
    import types
    return types.SimpleNamespace(**globals())


def load():
    with open(os.path.join(ROOT, "research/earnings/data.json"), encoding="utf-8") as fh:
        return json.load(fh)


if __name__ == "__main__":
    if sys.argv[1:2] == ["stamp"]:
        x = stamp("--check" not in sys.argv)
        print(("印が違う頁" if "--check" in sys.argv else "印を打ち直した頁") + ": %d %s" % (len(x), " ".join(x)))
        sys.exit(1 if x and "--check" in sys.argv else 0)
    print(__doc__)
