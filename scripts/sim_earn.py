#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""売上ラボ（/column-bess-earnings* の8頁・日英中）の画面の部品（2026-12-27）。

中島さん 2026-12-27「全体的に整理されてなくてわかりにくい。もっとシンプルにして」「ぐちゃぐちゃ。ユーザーが見たいことって決まってるよね」。
決まり: 見る人の問いは3つ（どこで、いくら？／1日の動き／これからどうなる？）。1つの頁に、答えは1つ・選ぶ所は左の1列・図は2つまで。同じ数を2度出さない。迷ったら、足さずに外す。

ここが持つ物（読むのは作業域の column56/台本/c56build.py・sim_ui.py・c56_research.py）:
  NAME                 見せる名前。元は scripts/lab_name.py
  rail(label, items, cur)  左の列の行き先（横768以上は左の縦の列・スマホは上の1段）。どの頁でも使える形＝頁の名前は持たない
  tabs(lang, cur)      売上ラボの行き先3つ（読む5頁では、その下に「計算のしかた」）
  subs(lang, cur)      読む5頁を行き来する字だけの1段（題のすぐ下）
  picks(inner)         左の列の、行き先の下に置く選ぶ所。choose()＝縦に並ぶ1つだけ選ぶ札・more()＝「細かく選ぶ ＋」・toggle()＝入/切
  tool(lang, d, ...)   ①「どこで、いくら？」。最新の月・全部の市場の数で焼く（JavaScript が動かない時はこの絵がそのまま見える）
  about(lang, d)       ①の数え方と但し書き（畳んだ説明の中に置く）
  day_tool(lang)       ③「1日の動き」（中身は scripts/sim_day.py と /sim-day.js）
  plan(lang, day)      「これからどうなる？」の予定（元は scripts/data/sim_plan.json）
  board()・panel()・seg()・month_box()  市場リサーチの頁の条件の板と、読む頁の図の操作盤（build_flash.py・research_tool.py も使う）
見た目は /sim.css。動きは /sim.js（管区と月の引き継ぎ）・/sim-earn.js（①・data.json を後から読む）・/sim-day.js（③）。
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
from eprx_credit import credit  # noqa: E402  取引所が示した決まりの出典の字
HOME = {"ja": ("ホーム", "/"), "en": ("Home", "/en"), "zh": ("首页", "/zh")}
MN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# ---------------------------------------------------------------- 行き先
# (住所の終わり, 名前 日英中)。前の3つが行き先、後の5つが「計算のしかた」（読む頁）
TABS = [
    ("", ("どこで、いくら？", "Where, and how much?", "在哪里，赚多少？")),
    ("-day", ("1日の動き", "One day", "一天的动作")),
    ("-build", ("これからどうなる？", "What comes next?", "今后会怎样？")),
    ("-markets", ("しくみ", "Basics", "原理")),
    ("-skill", ("数式", "Formulas", "公式")),
    ("-actuals", ("計算の確かめ", "Accuracy check", "计算验证")),
    ("-areas", ("毎月の表", "Month by month", "每月的表")),
    ("-sources", ("市場ごとの円", "By market", "各市场的圆图")),
]
NTOOL = 3
ABOUT = {"ja": "計算のしかた", "en": "How we calculate", "zh": "计算方法"}

W = {
    "ja": dict(
        # 部品（市場リサーチの頁・読む頁の操作盤も使う）
        panel="操作盤", hint="押すと、下の図がその場で変わります", bd="条件", dk="条件を変える", cp="リンクを写す", rs="戻す", x="閉じる", month="月", area="管区", prev="前の月", next="次の月", on="入", off="切", open="開く", close="閉じる",
        reset="はじめに戻す", copy="この選び方のリンクを写す", copied="写しました", more="細かく選ぶ", sub="計算のしかたの頁",
        # 選ぶ物
        g_mkt="電気を売る市場", presets=["全部", "一次＋卸だけ", "卸だけ"], mk=["一次調整力", "複合商品", "二次・三次調整力", "卸電力市場", "容量市場"],
        s_ng="充電しながら待機も売る", s_net="料金を引いた後の額で見る", ng_why="卸と待機の市場を両方入れた時だけ選べます",
        # 答えの1行・図の題・下の1行
        v="月 {v}", when="{m}・{r}", net="料金を引いた後", r_1="9つの管区で1番", r_n="9つの管区で{n}番目", r_tie="（{a}も、ほぼ同じ額）", sep="・", sep2="・", all_h="この図は、市場を全部入れた、料金を引く前の額です。",
        map_h="場所を選ぶ", bars_h="{a}の、毎月の売上（万円）", bars_net="{a}の、毎月の手元に残る額（万円）", less="全部の市場より {v} 少ない", more_v="全部の市場より {v} 多い", g_all="全部の市場に出した時", g_net="全部の市場に出した時の、料金を引く前の額", none="市場を1つ以上入れてください。",
        foot="2MW・8MWh の蓄電所1基・料金を引く前・税抜。実際の蓄電所は、この計算の約7割です。", foot_net="2MW・8MWh の蓄電所1基・送電の料金などを引いた後・税抜。実際の売上は、この計算の約7割です。", read="この計算の説明を読む",
        aria="日本地図。{m}の1か月の額を管区ごとに示す。{vals}。", err="数を読めませんでした。頁を開き直してください。",
        # 畳んだ説明
        how="数え方（この額の決まりと出どころ）",
        ws="需給調整市場に参加するまで（当社の目安で完工から約3か月・手続きの進み方で変わります）は、「卸だけ」の額が目安です。動き始めの1〜3週間はほとんど稼げず、最初の月はこの額の6割ほどの例があります。",
        real="実際の蓄電所の売上は、この計算より低めです（同じ市場に出した計算とくらべて、真ん中の月で約7割）。「計算の確かめ」の図に出していない月（動き始めの月など）もふくめた数です。",
        shikoku="四国では、二次調整力②と三次調整力①・②に蓄電池がすぐには参加できず、電力会社の準備が済むまで待つ事があります。その間は、この額より低くなります。",
        few="出す市場を減らした方が、全部に出した時より多くなる月や管区もあります。次の日の値段は前もって分からないので、出す市場が少ない方が、たまたま多くなる月があります（決め方は「数式」の頁）。",
        note="市場は、一次調整力・二次調整力②・三次調整力①・三次調整力②・複合商品・卸電力市場・容量市場です。待機（電気が足りない時や余る時に備えて、すぐ動ける状態で待つこと）を売るだけで、待機中は電気を出さなかった場合の額です（卸電力市場の充電と放電は入っています）。"
             "容量市場は、その月の年度の値段で落札した場合の額（月{c0}〜{c1}万円）です。2026年3月13日までは待機の申し込みが3時間ごとでした。選んだ市場は、足して良くなる日だけ使います。",
        src="出典: " + credit("ja") + "。日本卸電力取引所・電力広域的運営推進機関の公表データも合わせて集計",
    ),
    "en": dict(
        panel="Controls", hint="Tap to change the chart below", bd="Settings", dk="Change settings", cp="Copy link", rs="Reset", x="Close", month="Month", area="Area", prev="Previous month", next="Next month", on="On", off="Off", open="Open", close="Close",
        reset="Reset", copy="Copy a link to this view", copied="Copied", more="More options", sub="Pages on how we calculate",
        g_mkt="Markets to sell in", presets=["All", "Primary + wholesale", "Wholesale only"], mk=["Primary reserve", "Composite product", "Secondary / tertiary", "Wholesale market", "Capacity market"],
        s_ng="Sell standby while charging", s_net="Show what is left after charges", ng_why="Needs wholesale + a standby market",
        v="{v} a month", when="{m} · {r}", net="after charges", r_1="1st of the 9 areas", r_n="{n} of the 9 areas", r_tie=" ({a} nearly equal)", sep=", ", sep2=" and ", all_h="This chart uses all markets, before charges.",
        map_h="Pick a place", bars_h="{a}: revenue each month (¥ million)", bars_net="{a}: left after charges, each month (¥ million)", less="{v} less than all markets", more_v="{v} more than all markets", g_all="Selling in all markets", g_net="All markets, before charges", none="Turn on at least one market.",
        foot="One 2MW / 8MWh battery, before charges, excluding tax. Real plants earn about 70% of this figure.", foot_net="One 2MW / 8MWh battery, after grid charges and other costs, excluding tax. Real revenue is about 70% of our calculation.", read="Read how this is calculated",
        aria="Map of Japan with the monthly amount by area for {m}. {vals}.", err="Could not load the figures. Please reload the page.",
        how="How this is counted, and sources",
        ws="Until a plant joins the balancing market (about 3 months after completion by our estimate; it depends on how the procedures go), “Wholesale only” is the guide. Plants earn very little in their first 1–3 weeks, and in some cases the first month came to about 60% of this amount.",
        real="Operating plants have earned less than this calculation: in the middle month, about 70% of our figure for the same markets. That includes months not shown in the accuracy-check chart, such as the first months of operation.",
        shikoku="In Shikoku, batteries may not be able to join Secondary Reserve 2 and Tertiary Reserve 1 and 2 right away; they may have to wait until the power company has prepared its system. Until then, the amount is lower than this.",
        few="In some months and areas, selling in fewer markets earns more than selling in every market. Tomorrow's prices cannot be known in advance, so fewer markets sometimes happen to earn more (see the Formulas page for how we decide).",
        note="Markets: Primary, Secondary 2, Tertiary 1, Tertiary 2 and composite reserve products, the wholesale market and the capacity market. Standby means being paid to stay ready in case the grid runs short of or has too much power. The figures assume the battery only sells standby and is not asked to deliver power while on standby (wholesale charging and discharging are included). "
             "The capacity market is added as the amount for a plant that won at the price for the fiscal year of that month (¥{e0}M–¥{e1}M a month). Until March 13, 2026, standby was offered in 3-hour blocks. A market you choose is used only on days when adding it helps.",
        src="Source: " + credit("en") + " Data published by the Japan Electric Power Exchange and the Organization for Cross-regional Coordination of Transmission Operators is also used",
    ),
    "zh": dict(
        panel="操作面板", hint="点一下，下面的图马上变化", bd="条件", dk="更改条件", cp="复制链接", rs="恢复", x="收起", month="月份", area="分区", prev="上个月", next="下个月", on="开", off="关", open="展开", close="收起",
        reset="恢复初始", copy="复制这个选择的链接", copied="已复制", more="详细选择", sub="计算方法的页面",
        g_mkt="卖电的市场", presets=["全部", "只有一次＋批发", "只有批发"], mk=["一次调频", "复合商品", "二次・三次备用", "批发电力市场", "容量市场"],
        s_ng="充电时也出售待命", s_net="查看扣除费用后的金额", ng_why="批发和待命的市场都打开时才能选择",
        v="每月 {v}", when="{m}・{r}", net="扣除费用后", r_1="9个分区中第1", r_n="9个分区中第{n}", r_tie="（{a}也几乎相同）", sep="、", sep2="、", all_h="此图为全部市场、扣除费用前的金额。",
        map_h="选择地点", bars_h="{a}每个月的销售额（万日元）", bars_net="{a}每个月的到手金额（万日元）", less="比全部市场少 {v}", more_v="比全部市场多 {v}", g_all="在全部市场出售时", g_net="在全部市场出售、扣除费用前", none="请至少打开一个市场。",
        foot="2MW・8MWh 的储能电站1座・扣除费用之前・不含税。实际的储能电站约为本计算的七成。", foot_net="2MW・8MWh 的储能电站1座・扣除输电费用等之后・不含税。实际的销售额约为本计算的七成。", read="阅读计算说明",
        aria="日本地图。按分区表示{m}1个月的金额。{vals}。", err="无法读取数字，请重新打开页面。",
        how="计算方法（金额的规则和来源）",
        ws="在参加辅助服务市场之前（按本公司估计，完工后约3个月，视手续进度而定），请以“只有批发”的金额为参考。刚开始运行的1〜3周几乎赚不到钱，有的电站第一个月只有这个金额的六成左右。",
        real="实际储能电站的销售额低于本计算（与参加相同市场的计算相比，居中的月份约为七成）。其中也包括“计算验证”的图中没有列出的月份（例如刚开始运行的月份）。",
        shikoku="在四国，储能电池可能无法马上参加二次调频②和三次备用①・②，需要等到电力公司做好准备。在此期间，金额会低于这个数字。",
        few="有些月份和分区，参加的市场较少时反而比参加全部市场时更多。第二天的价格无法事先知道，所以有些月份参加的市场较少，反而碰巧更多（决定方法见“公式”页）。",
        note="市场包括一次调频、二次调频②、三次备用①、三次备用②、复合商品、批发电力市场和容量市场。待命是指为电力不足或过剩做准备，保持随时可以动作的状态。金额按只出售待命、待命期间不送出电力计算（批发电力市场的充放电计算在内）。"
             "容量市场按该月所属年度的价格中标计算（每月{c0}〜{c1}万日元）。2026年3月13日之前，待命按每3小时申报。所选的市场，只在加进来以后成绩变好的日子使用。",
        src="来源：" + credit("zh") + "。并使用日本批发电力交易所、电力广域运营推进机关的公布数据",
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
def rail(label, items, cur, sub=None):
    """左の列の行き先。items＝[(住所, 字)]・cur＝いまいる住所・sub＝(字, 住所, いまいるか)＝下に1つだけ足す物。横768以上は左の縦の列・スマホは上の1段（見た目は sim.css）。"""
    li = "".join('<li><a target="_top" href="%s" data-sim-link%s>%s</a></li>' % (attr(u), ' aria-current="page"' if u == cur else "", esc(t)) for u, t in items)
    if sub:
        li += '<li class="sub"><a target="_top" href="%s" data-sim-link%s>%s</a></li>' % (attr(sub[1]), ' aria-current="true"' if sub[2] else "", esc(sub[0]))
    return '<nav class="sim-rail%s" aria-label="%s"><ul>%s</ul></nav>' % (" has-sub" if sub else "", attr(label), li)


def tabs(lang, cur=""):
    """売上ラボの行き先。cur＝いまの頁の住所の終わり。読む5頁では、3つの下に「計算のしかた」（選ばれている見え方）。"""
    j = LI[lang] - 1
    items = [(BASE_PATH[lang] + t[0], t[1][j]) for t in TABS]
    about_ = cur in [t[0] for t in TABS[NTOOL:]]
    return rail(NAME[lang], items[:NTOOL], BASE_PATH[lang] + cur, (ABOUT[lang], items[NTOOL][0], True) if about_ else None)


def subs(lang, cur):
    """読む5頁を行き来する、字だけの1段。"""
    j = LI[lang] - 1
    return '<nav class="sim-subs" aria-label="%s">%s</nav>' % (attr(W[lang]["sub"]), "".join(
        '<a target="_top" href="%s%s" data-sim-link%s>%s</a>' % (BASE_PATH[lang], t[0], ' aria-current="page"' if t[0] == cur else "", esc(t[1][j])) for t in TABS[NTOOL:]))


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
    """「9つの管区で◯番」。ほぼ並ぶ組の中の管区は、並ぶ相手を名前で添える（1つの管区だけを言い切らない）。"""
    w, g = W[lang], lead(v)
    k = sorted(range(len(v)), key=lambda j: (-v[j], j)).index(i)
    t = w["r_n"].format(n=ORD[k] if lang == "en" else k + 1) if k else w["r_1"]
    if g and i in g:
        a = [AREAS[j][LI[lang]] for j in g if j != i]
        t += w["r_tie"].format(a=w["sep"].join(a[:-1]) + (w["sep2"] if len(a) > 1 else "") + a[-1])
    return t


ORD = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th"]


def answer(lang, ym, v, i):
    """答えの1行（HTML）。v＝9つの管区の額・i＝選んでいる管区。"""
    w = W[lang]
    return '<b class="n">%s</b> <strong>%s</strong> <span class="w">%s</span>' % (
        esc(AREAS[i][LI[lang]]), esc(w["v"].format(v=money(v[i], lang))), esc(w["when"].format(m=ym_label(ym, lang), r=rank(lang, v, i))))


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


def switch(k, lang):
    """sim_day.py の板が使う、市場の入/切。"""
    w = W[lang]
    return ('<button type="button" class="sim-sw" role="switch" aria-checked="true" data-k="%d" style="--c:%s"><span class="n"><i aria-hidden="true"></i>%s</span>'
            '<span class="tg" aria-hidden="true"><em class="on">%s</em><em class="off">%s</em></span></button>' % (k, COL[k], esc(w["mk"][k]), esc(w["on"]), esc(w["off"])))


def cols(lang, d, ym, i):
    """毎月の棒（12か月・全部の市場）→ (HTML, 棒に出ている市場の番号)。台本は、この同じ棒の高さだけを替える（sim-earn.js の bars()）。
    1つの月の中: u＝全部の市場に出した時の高さ（灰色・全部でない時だけ見える）・i が5つの市場と、手元に残る額の順。"""
    ms = d["months"]
    n, mi = len(ms), ms.index(ym)
    end = n - 1 if mi >= n - 12 else mi
    ms = ms[max(0, end - 11):end + 1]
    X = [calc(d["data"][m][i], ALL, True) for m in ms]
    T = [x[1] for x in X]
    top, step = axis(d)
    pc = lambda v: "%.2f" % (v / (top * 1.01) * 100)      # 下の1%は、0より少ない月のための場所（いつも同じ）  # noqa: E731
    z = top * 0.01
    show = []
    for k in (ms.index(ym), T.index(max(T)), T.index(min(T)), len(T) - 1):      # 狭い画面で額の字を出す月（隣どうしは先の物だけ）
        if not any(abs(q - k) < 2 for q in show):
            show.append(k)
    out, used = [], set()
    for k, (segs, t) in enumerate(X):
        pos, neg, h = z, z, '<u style="height:%s%%"></u>' % pc(t)
        for j, x in enumerate(segs + [0]):
            x = 0 if abs(rnd(x)) < 1 else x
            if x:
                used.add(j)
            neg -= max(0, -x)
            h += '<i style="bottom:%s%%;height:%s%%;background:%s"></i>' % (pc(pos if x >= 0 else neg), pc(abs(x)), (COL + [NET])[j])
            pos += max(0, x)
        m, y = int(ms[k][5:]), ms[k][:4]
        num = ("−" if rnd(t) < 0 else "") + ("%.1f" % (abs(rnd(t)) / 100.0) if lang == "en" else format(abs(rnd(t)), ","))
        on = ms[k] == ym
        out.append('<li class="%s"><button type="button" data-ym="%s" aria-pressed="%s" aria-label="%s %s"><b>%s</b><span class="p">%s</span><em>%s</em><small>%s</small></button></li>'
                   % (" ".join(c for c, f in (("on", on), ("k", k in show), ("j", m == 1)) if f), ms[k], "true" if on else "false", ym_label(ms[k], lang), money(t, lang),
                      "▼" if on else num, h, MN[m - 1][:3] if lang == "en" else "%d<span>月</span>" % m, y if k == 0 or m == 1 else ""))
    ax = "".join('<i style="bottom:%s%%"><span>%s</span></i>' % (pc(z + v), "%d" % (v / 100) if lang == "en" else format(v, ",")) for v in range(0, top + 1, step))
    return '<div class="sim-bars"><div class="sim-ax" aria-hidden="true">%s</div><ol class="sim-cols">%s</ol></div>' % (ax, "".join(out)), sorted(used)


def keys(lang, used):
    """色の見本（棒に出ている色だけ）。"""
    return "".join('<span><i style="background:%s"></i>%s</span>' % (COL[k], esc(W[lang]["mk"][k])) for k in used if k >= 0)


def about(lang, d):
    """①の数え方と但し書き（「この計算の説明を読む」の中に置く）。"""
    w = W[lang]
    return ('<h2 id="how">%s</h2>\n<ul class="c56notes">%s</ul>\n<p class="c56ft">%s</p>\n'
            % (esc(w["how"]), "".join("<li>%s</li>" % esc(x) for x in [note(lang, d), w["real"], w["ws"], w["shikoku"], w["few"]] + HOW[lang]), esc(w["src"])))


def tool(lang, d, fig_id="f56-map", ym=None, cap_html=None):
    """①の道具。d＝data.json。最新の月（ym を渡せばその月）・いちばん多い管区・全部の市場・売上で焼く。"""
    w, j = W[lang], LI[lang]
    ym = ym if ym in d["months"] else d["months"][-1]
    vals = [calc(r, ALL, True)[1] for r in d["data"][ym]]
    a = max(range(9), key=lambda i: vals[i])
    bars, used = cols(lang, d, ym, a)
    vals_t = ("; " if lang == "en" else "、").join("%s %s" % (AREAS[i][j], money(vals[i], lang)) for i in range(9))
    text = {k: w[k] for k in ("mk", "v", "when", "net", "r_1", "r_n", "r_tie", "less", "more_v", "g_all", "g_net", "sep", "sep2", "bars_h", "bars_net", "none", "foot", "foot_net", "ng_why", "aria", "err")}
    pick = picks(pk(w["g_mkt"], choose("preset", w["presets"]))
                 + more(lang, "".join(toggle("mk", w["mk"][k], COL[k], data='data-k="%d"' % k) for k in range(5)) + toggle("ng", w["s_ng"]) + toggle("net", w["s_net"], on=False)))
    arrow = lambda c, t, x: '<button type="button" class="%s" aria-label="%s">%s</button>' % (c, attr(t), x)  # noqa: E731
    return "\n".join([
        '<figure class="c56fig sim-v" id="%s" data-sim-tool data-lang="%s" data-src="/research/earnings/data.json" data-base="%s">' % (fig_id, lang, BASE_PATH[lang]),
        pick,
        '<p class="sim-a1" role="status">%s</p>' % answer(lang, ym, vals, a),
        '<div class="sim-two"><div class="sim-card c1"><p class="h">%s</p>%s</div>' % (esc(w["map_h"]), map_svg(lang, vals, on=a)),
        '<div class="sim-card c2"><p class="h"><span class="t">%s</span>%s%s</p><p class="sim-keys">%s</p>%s</div></div>'
        % (esc(w["bars_h"].format(a=AREAS[a][j])), arrow("sim-prev", w["prev"], "◀"), arrow("sim-next", w["next"], "▶"), keys(lang, used), bars),
        '<p class="sim-foot"><span class="t">%s</span> <a target="_top" href="%s%s" data-sim-link>%s</a> <span class="sim-upd"></span></p>' % (esc(w["foot"]), BASE_PATH[lang], TABS[NTOOL][0], esc(ABOUT[lang])),
        '<p class="sim-sr">%s</p>' % esc(w["aria"].format(m=ym_label(ym, lang), vals=vals_t)),
        '<script type="application/json" class="sim-text">%s</script>' % json.dumps(text, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        "</figure>"])


# ---------------------------------------------------------------- ほかの頁への道
# 市場の値段の頁（市場リサーチの見通し）への1本の道（中国語の見通しの頁は無いので英語の頁へ）
CROSS = {"ja": ("市場の値段の見通しを見る（市場リサーチ）→", "/research/flash"), "en": ("See the market price outlook (Market Research) →", "/en/research/flash"),
         "zh": ("查看市场价格展望（市场研究・英文）→", "/en/research/flash")}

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
