#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""売上ラボ ③「1日」（/column-bess-earnings-day・日英中）の画面を焼く部品（2026-12-27）。sim_earn.py の day_tool() が呼ぶ。

絵は /sim-day.js の同じ関数を node で動かして焼く（焼いた絵＝動いた後の絵）。焼くのは、いちばん新しい日・その日いちばん売上が多かった管区。
頁の HTML は毎日組み直さない: 開いた時に /sim-day.js が /research/bess-day/index.json の last を読み、昨日の絵に替える。
数の元は research/bess-day/<YYYY-MM>.json だけ（公表データからの当社の計算・数はここで作らない）。
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MM = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
# 帯の色（作業域の column56/台本/iro.py と同じ。1つの色は1つの意味）
PC = ["#257de0", "#f47230", "#6a4ce2", "#f2a600", "#00b894"]
CC, CD, CI = "#9AA0AE", "#4a4a4a", "#E9EDF3"
MC = ["#1D4ED8", "#4a4a4a", "#0E7490", "#8A94A6"]      # 内訳の棒: 待機・売り買い・容量市場・電気代

T = {
    "ja": dict(
        mode=["1日", "1か月をならべる"], g_d="日", g_m="月", g_a="管区", last="最新の日へ", last_t="いちばん新しい日の、いちばん多い管区へ戻す", cp="リンクを写す", cp_t="この日と管区のリンクを写す", copied="写しました",
        cap="1日の売上と、30分ごとの動き", sub="当社の計算（実際の結果ではありません）・2MW・8MWh の蓄電所1基・全部の市場・料金を引く前・税抜",
        fdate="{y}年{m}月{d}日（{w}）", rdate="{m}月{d}日（{w}）", md="{m}月{d}日", mlabel="{y}年{m}月", dopt="{d}日（{w}）", dopt_y="昨日", mopt="{y}年{m}月", gday="{d}日（{w}）", wd=list("月火水木金土日"),
        tag_y="昨日", tag_l="最新の日", sv="{v}万円", unit="万円", yen="{n}円", hour="{h}時", tick="{v}万円",
        rank="9つの管区で{n}番目", rank_t="9つの管区で{n}番目（同じ額の管区あり）", avg="{m}月の平均は、1日 {v}",
        mx=["待機の代金", "充電しながらの待機", "電気の売り買い", "容量市場（1日ぶん）", "待機のための電気代"],
        upto="（{d}日まで）", mhi="いちばん多い日 {d} {v}", mlo="いちばん少ない日 {d} {v}",
        y_band="していた事", y_bar="稼ぎ（30分）", slot_aria="時刻を選ぶ（左右の矢印のキーで30分ずつ）", t_earn="この30分の稼ぎ", best="この日いちばん稼いだ30分",
        pn=["一次調整力", "二次調整力②", "三次調整力①", "三次調整力②", "複合商品"], act_w="{p}の待機", act_n="充電しながら、{p}の待機", act_c="電気を買って充電", act_d="電気を売る（放電）", act_i="何もしない",
        k_wx="天気", k_temp="気温", k_sun="日照", k_rain="雨", k_pv="太陽光の発電", pv_s="この管区の1日の合計", wait="公表待ち", none="記録なし", temp="{a}℃", temp2="最高 {h}・最低 {l}", temp2p="（最高 {h}・最低 {l}）", sun="{s}時間", rain="{r}mm", pv="{v}MWh",
        map_h="同じ日の9つの管区（押すと替わります）", bars_h="{a}の、{m}月の毎日の売上", bars_s="押すと、その日に替わります", lg_h="色＝していた事", lg_n="模様＝充電しながら待機も売る（ネガポジ）",
        g_day="1日の売上", g_aria="日と時刻の色の表。矢印のキーで動かし、Enter でその日を開く", g_hint="1つ押すと、その日・その時刻がくわしく開きます", g_share="時刻ごとの割合", g_share2="この月の日のうち",
        all="この月の{n}日ぶんを、全部並べて見る", all_s="帯＝30分ごとにしていた事、下の棒＝その30分の稼ぎ（充電は下向き）。棒の目盛りは、どの日も同じです。日付の青は土曜、赤は日曜と祝日です。", how="数え方と出どころ",
        note=["その日の売上＝30分ごとの稼ぎ（1日に48回）の合計から、待機のための電気代を引き、容量市場の月の額を日数で割った額を足した額です。月の日を全部足すと、その月の売上になります。",
              "全部の市場（一次調整力・二次調整力②・三次調整力①・三次調整力②・複合商品・卸電力市場）に出し、待機を売るだけで待機中は電気を出さなかった場合（卸電力市場の充電と放電は入っています）の額で、料金を引く前です（容量市場は、その月の年度の値段で落札した場合の額）。2026年3月13日までは待機の申し込みが3時間ごとでした。",
              "帯に色があっても、待機が買われなかった30分は稼ぎが0で、棒が出ません。ネガポジは別の市場ではなく、充電している間も待機を売るやり方で、売った待機の市場の色に模様を重ねています。「充電しながらの待機」の額は、待機の代金から、充電に買った電気の代金を引いた額です。",
              "毎朝、昨日の分を足します。天気の言葉は気象庁が昼すぎに出すので、朝は空のことがあります。北海道と九州の太陽光の発電量は、数日遅れて出ることがあります。気温は、その日を通した値と、その日の最高・最低です。天気・気温・日照は管区の代表の地点（札幌・仙台・東京・名古屋・富山・大阪・広島・高松・福岡）、太陽光の発電量は各送配電会社のエリア需給実績です。"],
        src="出典：{eprx}。日本卸電力取引所（JEPX）「スポット市場 取引結果」・電力広域的運営推進機関「容量市場 約定結果（2025〜2027年度）」・気象庁「過去の気象データ」・各一般送配電事業者「エリア需給実績」"),
    "en": dict(
        mode=["One day", "Whole month"], g_d="Day", g_m="Month", g_a="Area", last="Latest day", last_t="Back to the latest day and the area that earned the most", cp="Copy link", cp_t="Copy a link to this day and area", copied="Copied",
        cap="One day of revenue, every 30 minutes", sub="Our calculation, not actual results · one 2MW / 8MWh battery · all markets · before charges · excluding tax",
        fdate="{w}, {MM} {d}, {y}", rdate="{w} {d} {mm}", md="{d} {mm}", mlabel="{MM} {y}", dopt="{w} {d}", dopt_y=" (yesterday)", mopt="{mm} {y}", gday="{w} {d}", wd=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        tag_y="Yesterday", tag_l="Latest day", sv="¥{v}k", unit="", yen="¥{n}", hour="{h}:00", tick="",
        rank="{n} of the 9 areas", rank_t="{n} of the 9 areas (tied)", avg="{MM} average: {v} a day",
        mx=["Standby pay", "Standby while charging", "Buying and selling power", "Capacity market (per day)", "Electricity used for standby"],
        upto="(up to {d} {mm})", mhi="Best day: {d}, {v}", mlo="Lowest day: {d}, {v}",
        y_band="Activity", y_bar="Per 30 min", slot_aria="Choose a time (left and right arrow keys move by 30 minutes)", t_earn="Earned in these 30 minutes", best="Best 30 minutes of the day",
        pn=["Primary Reserve", "Secondary Reserve 2", "Tertiary Reserve 1", "Tertiary Reserve 2", "Composite product"], act_w="Standby: {p}", act_n="Charging + standby: {p}", act_c="Buying power to charge", act_d="Selling power", act_i="Idle",
        k_wx="Weather", k_temp="Temperature", k_sun="Sunshine", k_rain="Rain", k_pv="Solar output", pv_s="total for this area", wait="not yet out", none="no record", temp="{a}°C", temp2="high {h}, low {l}", temp2p="(high {h}, low {l})", sun="{s} h", rain="{r} mm", pv="{v} MWh",
        map_h="The 9 areas on the same day (tap to switch)", bars_h="{a}: every day of {MM}", bars_s="Tap a bar to open that day", lg_h="Colour = activity", lg_n="Pattern = standby sold while charging",
        g_day="Revenue", g_aria="Colour table of days and times. Move with the arrow keys, press Enter to open the day", g_hint="Tap a cell to open that day and time in detail", g_share="By time", g_share2="Share of days",
        all="See all {n} days of the month, one by one", all_s="Band: what the battery did in each 30 minutes. Bars: what it earned in that time (charging goes down). The scale is the same for every day. Blue dates are Saturdays; red dates are Sundays and public holidays.", how="How this is counted, and sources",
        note=["A day's revenue is the sum of its 48 half-hour slots, minus the electricity used for standby, plus the month's capacity market amount divided by the number of days. Adding up every day of a month gives that month's revenue.",
              "The battery sells in every market (Primary, Secondary 2, Tertiary 1, Tertiary 2, composite products and the wholesale market), sells standby only and never delivers power while on standby (wholesale charging and discharging are included). Amounts are before charges, and the capacity market is counted as if won at the price for the fiscal year of that month. Until March 13, 2026, standby was offered in 3-hour blocks.",
              "A coloured slot with no bar means standby was offered but not bought, so it earned nothing. Selling standby while charging is not a separate market; it is drawn as a pattern over the colour of the market sold in. The amount for “standby while charging” is the standby pay minus the cost of the power bought to charge.",
              "Yesterday is added every morning. The Japan Meteorological Agency publishes the weather words in the early afternoon, so they can be blank in the morning. Solar output for Hokkaido and Kyushu can appear a few days late. Temperature is for the whole day, with that day's high and low. Weather is for one city per area (Sapporo, Sendai, Tokyo, Nagoya, Toyama, Osaka, Hiroshima, Takamatsu, Fukuoka); solar output is from each grid operator's area supply and demand results."],
        src="Sources: {eprx} Also: Japan Electric Power Exchange (JEPX), spot market trading results; Organization for Cross-regional Coordination of Transmission Operators, capacity market auction results (fiscal 2025 to 2027); Japan Meteorological Agency, past weather data; each general transmission and distribution operator, area supply and demand results"),
    "zh": dict(
        mode=["一天", "整月排列"], g_d="日期", g_m="月份", g_a="分区", last="最新一天", last_t="回到最新一天销售额最多的分区", cp="复制链接", cp_t="复制这一天和分区的链接", copied="已复制",
        cap="一天的销售额和每30分钟的动作", sub="本公司的计算（不是实际结果）・2MW・8MWh 的储能电站1座・全部市场・扣除费用之前・不含税",
        fdate="{y}年{m}月{d}日（{w}）", rdate="{m}月{d}日（{w}）", md="{m}月{d}日", mlabel="{y}年{m}月", dopt="{d}日（{w}）", dopt_y="昨天", mopt="{y}年{m}月", gday="{d}日 {w}", wd=["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
        tag_y="昨天", tag_l="最新的一天", sv="{v}万日元", unit="万日元", yen="{n}日元", hour="{h}时", tick="{v}万",
        rank="9个分区中第{n}", rank_t="9个分区中第{n}（有金额相同的分区）", avg="{m}月平均每天 {v}",
        mx=["待命费用", "充电时的待命", "电力买卖", "容量市场（1天）", "待命所需的电费"],
        upto="（至{d}日）", mhi="最多的一天 {d} {v}", mlo="最少的一天 {d} {v}",
        y_band="动作", y_bar="收益(30分)", slot_aria="选择时刻（用左右方向键每次移动30分钟）", t_earn="这30分钟的收益", best="这一天收益最多的30分钟",
        pn=["一次调频", "二次调频②", "三次备用①", "三次备用②", "复合商品"], act_w="待命：{p}", act_n="充电的同时待命：{p}", act_c="买电充电", act_d="卖电（放电）", act_i="不运行",
        k_wx="天气", k_temp="气温", k_sun="日照", k_rain="降水", k_pv="光伏发电", pv_s="本分区一天的合计", wait="待公布", none="无记录", temp="{a}℃", temp2="最高 {h}・最低 {l}", temp2p="（最高 {h}・最低 {l}）", sun="{s}小时", rain="{r}mm", pv="{v}MWh",
        map_h="同一天的9个分区（点击切换）", bars_h="{a}{m}月每一天的销售额", bars_s="点击柱形，切换到那一天", lg_h="颜色＝动作", lg_n="花纹＝充电时也出售待命（负正调节）",
        g_day="一天的销售额", g_aria="日期和时刻的颜色表。用方向键移动，按 Enter 打开那一天", g_hint="点击一格，查看那一天那个时刻的详情", g_share="按时刻的比例", g_share2="占当月天数",
        all="把这个月的{n}天全部排列出来看", all_s="色带＝每30分钟的动作，下面的柱＝这30分钟的收益（充电向下）。柱的刻度每天相同。日期蓝色为周六，红色为周日和节假日。", how="计算方法和来源",
        note=["这一天的销售额＝每30分钟收益（1天48次）的合计，减去待命所需的电费，再加上容量市场的月金额除以天数的金额。把当月每一天相加，就是当月的销售额。",
              "在全部市场（一次调频・二次调频②・三次备用①・三次备用②・复合商品・批发电力市场）申报，只出售待命、待命期间没有送出电力的情形（批发电力市场的充电和放电计算在内），扣除费用之前（容量市场按该月所属年度的价格中标时的金额计入）。2026年3月13日之前，待命按每3小时申报。",
              "色带有颜色却没有柱的30分钟，表示申报了待命但没有被买入，收益为0。负正调节不是单独的市场，而是在充电的同时也出售待命的做法，用花纹叠在所出售市场的颜色上。“充电时的待命”的金额，是待命费用减去充电买电费用后的金额。",
              "每天早上补上昨天的数据。天气的文字由日本气象厅在午后发布，所以早上可能是空白。北海道和九州的光伏发电量有时会晚几天发布。气温是这一天全天的数值，以及这一天的最高和最低。天气、气温和日照为各分区的代表地点（札幌・仙台・东京・名古屋・富山・大阪・广岛・高松・福冈），光伏发电量为各输配电公司的区域供需实绩。"],
        src="来源：{eprx}。日本批发电力交易所（JEPX）“现货市场交易结果”、电力广域运营推进机关“容量市场中标结果（2025〜2027年度）”、日本气象厅“过去的气象数据”、各一般输配电公司“区域供需实绩”"),
}
ORD = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th"]

NODE = r"""
const fs = require('fs'), q = JSON.parse(fs.readFileSync(0, 'utf8')), src = fs.readFileSync(q.js, 'utf8'), m = { exports: null };
new Function('module', 'document', src.replace("typeof document === 'undefined'", 'true'))(m);
const K = m.exports(q.C), M = q.M, j = M.days.length - 1, a = K.top(M, j), b = K.best(M.days[j].a[a]);
console.log(JSON.stringify({ a, d: M.days[j].d, ans: K.ansHTML(M, j, a, q.last, false), ch: K.chart(M, j, a), slot: K.slotHTML(M, j, a, b, M.days[j].a[a][1][b] > 0), cur: b / 48 * 100, sky: K.skyHTML(M, j, a, q.last), bars: K.barsHTML(M, a, j),
  days: K.dayOpts(M, j, q.last, false), mons: K.monOpts(q.months, M.ym), vals: K.vals(M, j), txt: K.vals(M, j).map(K.dayVal), md: K.dt(M.days[j].d, q.C.md) }));
"""


def node():
    x = shutil.which("node") or next((p for p in ("/opt/homebrew/bin/node", "/usr/local/bin/node", os.path.expanduser("~/.local/bin/node")) if os.path.exists(p)), None)
    if not x:
        raise SystemExit("node が見つからない（「1日」の絵を焼けない）")
    return x


def credit(lang):
    sp = importlib.util.spec_from_file_location("eprx_credit", os.path.join(ROOT, "scripts/eprx_credit.py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m.credit(lang).rstrip("。.")


def config(S, lang):
    t = {k: v for k, v in T[lang].items() if k not in ("note", "src", "g_d", "g_m", "g_a", "last", "last_t", "cp_t", "cap", "sub", "map_h", "lg_h", "lg_n", "all_s", "how", "mode")}
    li = S.LI[lang]
    t.update(lang=lang, li=li - 1, N=[a[li] for a in S.AREAS], jn=[a[1] for a in S.AREAS], MM=MM, ord=ORD, pc=PC, cc=CC, cd=CD, ci=CI, mc=MC, WAIT=10)
    return t


def tool(S, lang, base=None):
    """③の figure。S＝sim_earn の部品・base＝数の置き場（無ければこのリポジトリの research/bess-day）。"""
    w, W, esc, attr = T[lang], S.W[lang], S.esc, S.attr
    base = base or os.path.join(ROOT, "research/bess-day")
    with open(os.path.join(base, "index.json"), encoding="utf-8") as fh:
        ix = json.load(fh)
    with open(os.path.join(base, ix["last"][:7] + ".json"), encoding="utf-8") as fh:
        M = json.load(fh)
    C = config(S, lang)
    r = subprocess.run([node(), "-e", NODE], input=json.dumps(dict(js=os.path.join(ROOT, "sim-day.js"), C=C, M=M, last=ix["last"], months=ix["months"])), capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit("「1日」の絵を焼けない: " + r.stderr[-800:])
    B = json.loads(r.stdout)
    pick = lambda cls, opts, lab, p, n: ('<div class="sim-month"><button type="button" class="sim-prev" aria-label="%s">◀</button><select class="%s" aria-label="%s">%s</select>'
                                         '<button type="button" class="sim-next" aria-label="%s">▶</button></div>' % (attr(p), cls, attr(lab), opts, attr(n)))
    pd = {"ja": ("前の日", "次の日"), "en": ("Previous day", "Next day"), "zh": ("前一天", "后一天")}[lang]
    areas = "".join('<button type="button" class="ab" data-i="%d" aria-pressed="%s">%s</button>' % (i, "true" if i == B["a"] else "false", esc(a[S.LI[lang]])) for i, a in enumerate(S.AREAS))
    inner = ('<div class="sim-g in dy-d">' + S.lb(w["g_d"]) + pick("sim-day", B["days"], w["g_d"], *pd) + "</div>"
             '<div class="sim-g in dy-m">' + S.lb(w["g_m"]) + pick("sim-ym", B["mons"], w["g_m"], W["prev"], W["next"]) + "</div>"
             '<div class="sim-g">' + S.lb(w["g_a"]) + '<div class="sim-seg sim-areas" role="group" aria-label="%s">%s</div></div>' % (attr(w["g_a"]), areas))
    q = lambda c, p=False: '<i class="q" style="background:%s%s"></i>' % (("repeating-linear-gradient(45deg,%s 0 3.6px,rgba(255,255,255,.85) 3.6px 6px)" % c) if p else c, ";border:1px solid #C5CCD8" if c == CI else "")
    lg = "".join("<span>%s%s</span>" % (q(c), esc(t)) for c, t in list(zip(PC, w["pn"])) + [(CC, w["act_c"]), (CD, w["act_d"]), (CI, w["act_i"])]) + "<span>%s%s</span>" % (q(PC[0], True), esc(w["lg_n"]))
    lg = '<p class="dy-lg"><b>%s</b>%s</p>' % (esc(w["lg_h"]), lg)
    ch = B["ch"].replace('<span class="cur" aria-hidden="true"></span>', '<span class="cur" aria-hidden="true" style="left:%.3f%%"></span>' % B["cur"])
    o = ['<figure class="c56fig sim-w sim-dy" id="f56-day" data-sim-day data-src="/research/bess-day/" data-baked="%s">' % B["d"],
         '<svg class="pdef" aria-hidden="true" focusable="false" width="0" height="0"><defs><pattern id="dy-st" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)"><rect width="2.4" height="6" fill="#fff" fill-opacity=".85"/></pattern></defs></svg>',
         S.board(lang, inner, [("sim-copy", w["cp"], w["cp_t"]), ("sim-reset", w["last"], w["last_t"])], "%s・%s" % (B["md"], S.AREAS[B["a"]][S.LI[lang]])),
         '<div class="sim-res">',
         '<div class="dy-top">%s<figcaption class="c56cap"><b>%s</b>　<span>%s</span></figcaption></div>' % (S.seg("mode", w["mode"], cls="dy-mode"), esc(w["cap"]), esc(w["sub"])),
         '<div class="sim-ans" role="status">%s</div>' % B["ans"],
         '<div class="dy-one"><div class="dy-l"><div class="dy-ch">%s</div><p class="dy-slot" aria-live="off">%s</p>%s<ul class="dy-sky">%s</ul></div>' % (ch, B["slot"], lg, B["sky"]),
         '<div class="dy-r"><p class="dh">%s</p>%s</div><div class="dy-bars">%s</div></div>' % (esc(w["map_h"]), S.map_svg(lang, B["vals"], lambda v: B["txt"][B["vals"].index(v)]).replace('class="sim-a" data-i="%d"' % B["a"], 'class="sim-a on" data-i="%d"' % B["a"]), B["bars"]),
         '<div class="dy-mon" hidden><p class="dy-gslot">%s</p><div class="dy-grid"></div>%s</div>' % (esc(w["g_hint"]), lg),
         '<details class="sim-open dy-all"><summary>%s</summary><p class="c56ft">%s</p><div class="drows"></div></details>' % (S.open_summary(esc(w["all"].format(n=len(M["days"]))), lang), esc(w["all_s"])),
         '<details class="sim-open sim-how"><summary>%s</summary>%s<p class="c56ft">%s</p></details>' % (S.open_summary(esc(w["how"]), lang), "".join('<p class="c56ft">%s</p>' % esc(x) for x in w["note"]), esc(w["src"].format(eprx=credit(lang)))),
         '<script type="application/json" class="sim-text">%s</script>' % json.dumps(C, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
         "</div>", "</figure>"]
    return "\n".join(o)
