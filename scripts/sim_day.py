#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""売上ラボ ③「1日」（/column-bess-earnings-day・日英中）の画面を焼く部品（2026-12-27）。sim_earn.py の day_tool() が呼ぶ。

絵は /sim-day.js の同じ関数を node で動かして焼く（焼いた絵＝動いた後の絵）。焼くのは、いちばん新しい日・その日いちばん売上が多かった管区。
頁の HTML は毎日組み直さない: 開いた時に /sim-day.js が /research/bess-day/index.json の last を読み、昨日の絵に替える。
数の元は research/bess-day/<YYYY-MM>.json と、その下の sim/（市場の選び方ごとの1日・自分の値段・電気の値段）だけ（公表データからの当社の計算・数はここで作らない）。
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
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
        mode=["1日", "1か月をならべる", "自分の値段で申し込む"], g_d="日", g_m="月", g_a="管区", last="戻す", last_t="いちばん新しい日・いちばん多い管区・全部の市場に戻す", pa="前の管区", na="次の管区", cp="リンクを写す", cp_t="この日と管区のリンクを写す", copied="写しました",
        cap="1日の売上と、30分ごとの動き", sub="当社の計算（実際の結果ではありません）・2MW・8MWh の蓄電所1基・{k}・料金を引く前・税抜", k_all="全部の市場", k_some="選んだ市場だけ",
        loss="この日は、電気を買った額が売った額より多くなりました。売り買いする時間は前の日の朝に決めるので、値段の動きが前の日と違うと、こうなる日があります。",
        mcap="1か月の、毎日の売上と30分ごとの動き",
        bcap="1つの商品だけに、自分の値段で1日じゅう申し込んだら", bsub="当社の計算（実際の結果ではありません）・2MW・待機の電気代を引いた後・税抜",
        less="全部の市場に出した時より {v} 少ない", more="全部の市場に出した時より {v} 多い", same="全部の市場に出した時と同じ", few="（次の日の値段は前もって分からないので、出す市場が少ない方が多くなることもあります）", nomk="市場を1つ以上入れてください。", err="数を読めませんでした。もう一度押すか、頁を開き直してください。",
        y_price="電気の値段", price_hi="最高 {v}円", t_price="電気の値段", kwh="{v}円", lg_p="線＝電気の値段（JEPX・1kWh）",
        g_kind="申し込む商品", g_price="自分の値段", g_price_s="（1kW・30分あたり）", g_by="色で見る物", by=["受け取る額", "買われた割合"], price="{v}円", p_minus="1円下げる", p_plus="1円上げる",
        b_ask="{k}を {x}で申し込むと", b_get="受け取る額", b_p="{n}回のうち {p}%が買われた", b_best="後から見ていちばん多かった値段 {x}（{n}回買われた）",
        b_mon="{m}月の{n}日ぶんでは {v}", b_mbest="いちばん多かった値段は {x}で {v}（{n}回）", b_nomon="この月は、取引の多い日が無いので合計を出していません", b_firm="2MW では出せない大きな申し込みの値段が混ざるので、混ざりを除いて、固く見た数です。",
        b_few="この日は、取引が少ない日（{n}回より少ない）なので出していません", b_few1="取引が少ない日なので出していません", b_over="この日の値段の上限は{v}なので、この値段では申し込めません",
        b_coly="{x}の時の額", b_colp="{x}の時の割合", b_h="{x}で買われた割合（時刻ごと）", b_h2="{m}月の日のうち", b_noh="この月は、時刻ごとの割合を出せる日数（{n}日）がありません", b_m="値段ごとの、{m}月の合計", b_m2="いちばん多いのは {x}・押すと替わります",
        b_hint="1つ押すと、その日・その値段に替わります", b_aria="日と値段の色の表。矢印のキーで動かし、Enter でその日と値段を選ぶ", b_lgy="受け取る額（濃いほど多い・灰色は0円以下）", b_lgp="買われた割合（濃いほど多い）", b_lgb="黒い点＝その日、後から見ていちばん多かった値段", b_lgx="白＝その日の値段の上限より上",
        fdate="{y}年{m}月{d}日（{w}）", rdate="{m}月{d}日（{w}）", md="{m}月{d}日", mlabel="{y}年{m}月", dopt="{d}日（{w}）", dopt_y="昨日", mopt="{y}年{m}月", gday="{d}日（{w}）", wd=list("月火水木金土日"),
        tag_y="昨日", tag_l="最新の日", sv="{v}万円", unit="万円", yen="{n}円", hour="{h}時", tick="{v}万円",
        rank="9つの管区で{n}番目", rank_t="9つの管区で{n}番目（同じ額の管区あり）", avg="{m}月の平均は、1日 {v}",
        paid="（電気を買った代金を引いた後）", mx=["待機の代金", "充電しながらの待機（電気を買う代金を引いた後）", "電気の売り買い（売った額−買った額）", "容量市場（1日ぶん）", "待機のための電気代"],
        upto="（{d}日まで）", mhi="いちばん多い日 {d} {v}", mlo="いちばん少ない日 {d} {v}",
        y_band="していた事", y_bar="稼ぎ（30分）", slot_aria="時刻を選ぶ（左右の矢印のキーで30分ずつ）", t_earn="この30分の稼ぎ", best="この日でいちばん",
        pn=["一次調整力", "二次調整力②", "三次調整力①", "三次調整力②", "複合商品"], act_w="{p}の待機", act_n="充電しながら、{p}の待機", act_c="電気を買って充電", act_d="電気を売る（放電）", act_i="何もしない",
        k_wx="天気", k_temp="気温", k_sun="日照", k_rain="雨", k_pv="太陽光の発電", pv_s="この管区の1日の合計", wait="公表待ち", none="記録なし", temp="{a}℃", temp2="最高 {h}・最低 {l}", temp2p="（最高 {h}・最低 {l}）", sun="{s}時間", rain="{r}mm", pv="{v}MWh",
        map_h="同じ日の9つの管区（押すと替わります）", bars_h="{a}の、{m}月の毎日の売上", bars_s="押すと、その日に替わります", lg_h="色＝していた事", lg_n="模様＝充電しながら待機も売る（ネガポジ）",
        g_day="1日の売上", g_aria="日と時刻の色の表。矢印のキーで動かし、Enter でその日を開く", g_hint="1つ押すと、その日・その時刻がくわしく開きます", g_share="時刻ごとの割合", g_share2="この月の日のうち",
        all="この月の{n}日ぶんを、全部並べて見る", all_s="帯＝30分ごとにしていた事、下の棒＝その30分の稼ぎ（充電は下向き）。棒の目盛りは、どの日も同じです。日付の青は土曜、赤は日曜と祝日です。", how="数え方と出どころ",
        note=["その日の売上＝30分ごとの稼ぎ（1日に48回）の合計から、待機のための電気代を引き、容量市場の月の額を日数で割った額を足した額です。月の日を全部足すと、その月の売上になります。",
              "全部の市場（一次調整力・二次調整力②・三次調整力①・三次調整力②・複合商品・卸電力市場）に出し、待機を売るだけで待機中は電気を出さなかった場合（卸電力市場の充電と放電は入っています）の額で、料金を引く前です（容量市場は、その月の年度の値段で落札した場合の額）。2026年3月13日までは待機の申し込みが3時間ごとでした。",
              "帯に色があっても、待機が買われなかった30分は稼ぎが0で、棒が出ません。ネガポジは別の市場ではなく、充電している間も待機を売るやり方で、売った待機の市場の色に模様を重ねています。充電しながら待機も売った30分の棒は、待機の代金から、充電に買った電気の代金を引いた額です（上の内訳では、この2つを分けています）。",
              "毎朝、昨日の分を足します。天気の言葉は気象庁が昼すぎに出すので、朝は空のことがあります。北海道と九州の太陽光の発電量は、数日遅れて出ることがあります。気温は、その日を通した値と、その日の最高・最低です。天気・気温・日照は管区の代表の地点（札幌・仙台・東京・名古屋・富山・大阪・広島・高松・福岡）、太陽光の発電量は各送配電会社のエリア需給実績です。",
              "市場を切ると、残した市場だけで計算し直した額に替わります（同じ計算のしかた。容量市場を切ると、その1日ぶんだけが減ります）。使う市場はその日の値段を見ずに、前の日までの成績で決めています。電気を売り買いする時間も、前の日の値段を見て先に決めます。値段の動きが前の日と違った日は、電気を買った額が売った額より多くなることがあります。",
              "「自分の値段で申し込む」は、その商品だけに2MWを1日じゅう同じ値段で申し込んだ時の額です。1回の額＝値段×2,000kW×買われた割合で、30分を1回と数え、買われた回を足してから、待機のための電気代を引きます（1回も買われない日はマイナスになります）。電気の売り買いと容量市場の額は入れていません。取引のあった30分が6回より少ない日と、日数が10日に足りない時刻は出していません。需給調整市場の公表の速報値で数えました。後から見ていちばん多かった値段は、申し込む時には分かりません。"],
        src="出典：{eprx}。日本卸電力取引所（JEPX）「スポット市場 取引結果」・電力広域的運営推進機関「容量市場 約定結果（2025〜2027年度）」・気象庁「過去の気象データ」・各一般送配電事業者「エリア需給実績」"),
    "en": dict(
        mode=["One day", "Whole month", "Name your price"], g_d="Day", g_m="Month", g_a="Area", last="Reset", last_t="Back to the latest day, the area that earned the most, and all markets", pa="Previous area", na="Next area", cp="Copy link", cp_t="Copy a link to this day and area", copied="Copied",
        cap="One day of revenue, every 30 minutes", sub="Our calculation, not actual results · 2MW / 8MWh · {k} · before charges · excluding tax", k_all="all markets", k_some="selected markets",
        loss="On this day, the power bought cost more than the power sold earned. The hours to buy and sell are set the morning before, so this can happen when prices move differently from the day before.",
        mcap="Every day, every 30 minutes",
        bcap="One product, offered all day at your price", bsub="Our calculation, not actual results · 2MW · after electricity for standby · excluding tax",
        less="{v} less than selling in all markets", more="{v} more than selling in all markets", same="Same as selling in all markets", few=" (tomorrow's prices are not known in advance, so fewer markets can sometimes earn more)", nomk="Turn on at least one market.", err="The numbers could not be loaded. Tap again or reload the page.",
        y_price="Price", price_hi="high ¥{v}", t_price="Power price", kwh="¥{v}/kWh", lg_p="Line = power price (JEPX, per kWh)",
        g_kind="Product to offer", g_price="Your price", g_price_s="(per kW, 30 min)", g_by="Colour shows", by=["Amount paid", "Share bought"], price="¥{v}", p_minus="Lower by ¥1", p_plus="Raise by ¥1",
        b_ask="{k} offered at {x}", b_get="Amount paid", b_p="{p}% of {n} slots bought", b_best="Best price in hindsight: {x} ({n} slots bought)",
        b_mon="Over {n} days of {MM}: {v}", b_mbest="Best price: {x}, {v} ({n} slots bought)", b_nomon="No monthly total: too few days with enough trades", b_firm="Prices of bids too large for 2MW are mixed into the data; this is a conservative count with that mix removed.",
        b_few="Not shown: too few trades on this day (fewer than {n})", b_few1="Not shown: too few trades on this day", b_over="The price cap on this day was {v}, so this price could not be offered",
        b_coly="Paid at {x}", b_colp="Bought at {x}", b_h="Share bought at {x}, by time", b_h2="of the days in {MM}", b_noh="Not enough days this month (at least {n}) to show the share by time", b_m="{MM} total at each price", b_m2="Highest at {x} · tap to pick a price",
        b_hint="Tap a cell to switch to that day and price", b_aria="Colour table of days and prices. Move with the arrow keys, press Enter to pick the day and price", b_lgy="Amount paid (darker = more, grey = zero or below)", b_lgp="Share bought (darker = more)", b_lgb="Black dot = best price that day in hindsight", b_lgx="White = above that day's price cap",
        fdate="{w}, {MM} {d}, {y}", rdate="{w} {d} {mm}", md="{d} {mm}", mlabel="{MM} {y}", dopt="{w} {d}", dopt_y="", mopt="{mm} {y}", gday="{w} {d}", wd=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        tag_y="Yesterday", tag_l="Latest day", sv="¥{v}k", unit="", yen="¥{n}", hour="{h}:00", tick="",
        rank="{n} of the 9 areas", rank_t="{n} of the 9 areas (tied)", avg="{MM} average: {v} a day",
        paid=" (after the cost of the power bought)", mx=["Standby pay", "Standby while charging (after the cost of power bought)", "Power sold minus power bought", "Capacity market (per day)", "Electricity used for standby"],
        upto="(up to {d} {mm})", mhi="Best day: {d}, {v}", mlo="Lowest day: {d}, {v}",
        y_band="Activity", y_bar="Per 30 min", slot_aria="Choose a time (left and right arrow keys move by 30 minutes)", t_earn="Earned in these 30 minutes", best="Best of the day",
        pn=["Primary Reserve", "Secondary Reserve 2", "Tertiary Reserve 1", "Tertiary Reserve 2", "Composite product"], act_w="Standby: {p}", act_n="Charging + standby: {p}", act_c="Buying power to charge", act_d="Selling power", act_i="Idle",
        k_wx="Weather", k_temp="Temperature", k_sun="Sunshine", k_rain="Rain", k_pv="Solar output", pv_s="total for this area", wait="not yet out", none="no record", temp="{a}°C", temp2="high {h}, low {l}", temp2p="(high {h}, low {l})", sun="{s} h", rain="{r} mm", pv="{v} MWh",
        map_h="The 9 areas on the same day (tap to switch)", bars_h="{a}: every day of {MM}", bars_s="Tap a bar to open that day", lg_h="Colour = activity", lg_n="Pattern = standby sold while charging",
        g_day="Revenue", g_aria="Colour table of days and times. Move with the arrow keys, press Enter to open the day", g_hint="Tap a cell to open that day and time in detail", g_share="By time", g_share2="Share of days",
        all="See all {n} days of the month, one by one", all_s="Band: what the battery did in each 30 minutes. Bars: what it earned in that time (charging goes down). The scale is the same for every day. Blue dates are Saturdays; red dates are Sundays and public holidays.", how="How this is counted, and sources",
        note=["A day's revenue is the sum of its 48 half-hour slots, minus the electricity used for standby, plus the month's capacity market amount divided by the number of days. Adding up every day of a month gives that month's revenue.",
              "The battery sells in every market (Primary, Secondary 2, Tertiary 1, Tertiary 2, composite products and the wholesale market), sells standby only and never delivers power while on standby (wholesale charging and discharging are included). Amounts are before charges, and the capacity market is counted as if won at the price for the fiscal year of that month. Until March 13, 2026, standby was offered in 3-hour blocks.",
              "A coloured slot with no bar means standby was offered but not bought, so it earned nothing. Selling standby while charging is not a separate market; it is drawn as a pattern over the colour of the market sold in. In those slots the bar is the standby pay minus the cost of the power bought to charge (the breakdown at the top keeps the two apart).",
              "Yesterday is added every morning. The Japan Meteorological Agency publishes the weather words in the early afternoon, so they can be blank in the morning. Solar output for Hokkaido and Kyushu can appear a few days late. Temperature is for the whole day, with that day's high and low. Weather is for one city per area (Sapporo, Sendai, Tokyo, Nagoya, Toyama, Osaka, Hiroshima, Takamatsu, Fukuoka); solar output is from each grid operator's area supply and demand results.",
              "Turning a market off recalculates the day with the remaining markets, using the same method (turning off the capacity market only removes its daily share). Markets are chosen from results up to the day before, without seeing that day's prices. The hours to buy and sell power are also set in advance, from the day before's prices, so when prices move differently the power bought can cost more than the power sold earned.",
              "“Name your price” offers 2MW of one product at one price all day. Each slot pays price × 2,000 kW × the share bought; one slot is 30 minutes. The slots bought are added up and the electricity used for standby is taken off, so a day with nothing bought is negative. Power trading and the capacity market are not included. Days with fewer than 6 traded slots, and times with fewer than 10 days, are not shown. Counted from the preliminary results published for the balancing market. The best price in hindsight is not known when offers are made."],
        src="Sources: {eprx} Also: Japan Electric Power Exchange (JEPX), spot market trading results; Organization for Cross-regional Coordination of Transmission Operators, capacity market auction results (fiscal 2025 to 2027); Japan Meteorological Agency, past weather data; each general transmission and distribution operator, area supply and demand results"),
    "zh": dict(
        mode=["一天", "整月排列", "用自己的价格申报"], g_d="日期", g_m="月份", g_a="分区", last="恢复", last_t="恢复到最新一天、销售额最多的分区和全部市场", pa="上一个分区", na="下一个分区", cp="复制链接", cp_t="复制这一天和分区的链接", copied="已复制",
        cap="一天的销售额和每30分钟的动作", sub="本公司的计算（不是实际结果）・2MW・8MWh 的储能电站1座・{k}・扣除费用之前・不含税", k_all="全部市场", k_some="仅所选市场",
        loss="这一天，买电的金额超过了卖电的金额。买卖的时段在前一天早上就已定好，所以当价格走势与前一天不同时，就会出现这样的日子。",
        mcap="一个月里，每天的销售额和每30分钟的动作",
        bcap="只对一种商品，用自己的价格全天申报", bsub="本公司的计算（不是实际结果）・2MW・已扣除待命电费・不含税",
        less="比在全部市场申报时少 {v}", more="比在全部市场申报时多 {v}", same="与在全部市场申报时相同", few="（第二天的价格无法事先知道，所以申报的市场较少时，有时反而更多）", nomk="请至少打开一个市场。", err="无法读取数据。请再点一次，或重新打开页面。",
        y_price="电力价格", price_hi="{v}日元", t_price="电力价格", kwh="{v}日元/kWh", lg_p="线＝电力价格（JEPX・每kWh）",
        g_kind="申报的商品", g_price="自己的价格", g_price_s="（每kW・30分钟）", g_by="颜色表示", by=["收到的金额", "成交比例"], price="{v}日元", p_minus="降低1日元", p_plus="提高1日元",
        b_ask="{k}以{x}申报", b_get="收到的金额", b_p="{n}次中有{p}%成交", b_best="事后看收益最多的价格 {x}（成交{n}次）",
        b_mon="{m}月的{n}天合计 {v}", b_mbest="收益最多的价格是{x}，{v}（成交{n}次）", b_nomon="这个月没有成交足够多的日子，因此不显示合计", b_firm="数据中混有2MW无法申报的大宗价格，这里是剔除后保守计算的数字。",
        b_few="这一天交易较少（不足{n}次），因此不显示", b_few1="这一天交易较少，因此不显示", b_over="这一天的价格上限是{v}，无法用这个价格申报",
        b_coly="{x}时的金额", b_colp="{x}时的比例", b_h="以{x}成交的比例（按时刻）", b_h2="占{m}月的天数", b_noh="这个月可显示按时刻比例的天数不足（{n}天）", b_m="各价格下{m}月的合计", b_m2="最多的是{x}・点击可切换到该价格",
        b_hint="点击一格，切换到那一天那个价格", b_aria="日期和价格的颜色表。用方向键移动，按 Enter 选择那一天和价格", b_lgy="收到的金额（颜色越深越多，灰色为0日元以下）", b_lgp="成交比例（颜色越深越高）", b_lgb="黑点＝当天事后看收益最多的价格", b_lgx="白色＝高于当天的价格上限",
        fdate="{y}年{m}月{d}日（{w}）", rdate="{m}月{d}日（{w}）", md="{m}月{d}日", mlabel="{y}年{m}月", dopt="{d}日（{w}）", dopt_y="昨天", mopt="{y}年{m}月", gday="{d}日 {w}", wd=["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
        tag_y="昨天", tag_l="最新的一天", sv="{v}万日元", unit="万日元", yen="{n}日元", hour="{h}时", tick="{v}万",
        rank="9个分区中第{n}", rank_t="9个分区中第{n}（有金额相同的分区）", avg="{m}月平均每天 {v}",
        paid="（已扣除买电费用）", mx=["待命费用", "充电时的待命（已扣除买电费用）", "电力买卖（卖出−买入）", "容量市场（1天）", "待命所需的电费"],
        upto="（至{d}日）", mhi="最多的一天 {d} {v}", mlo="最少的一天 {d} {v}",
        y_band="动作", y_bar="收益(30分)", slot_aria="选择时刻（用左右方向键每次移动30分钟）", t_earn="这30分钟的收益", best="当天最多",
        pn=["一次调频", "二次调频②", "三次备用①", "三次备用②", "复合商品"], act_w="待命：{p}", act_n="充电的同时待命：{p}", act_c="买电充电", act_d="卖电（放电）", act_i="不运行",
        k_wx="天气", k_temp="气温", k_sun="日照", k_rain="降水", k_pv="光伏发电", pv_s="本分区一天的合计", wait="待公布", none="无记录", temp="{a}℃", temp2="最高 {h}・最低 {l}", temp2p="（最高 {h}・最低 {l}）", sun="{s}小时", rain="{r}mm", pv="{v}MWh",
        map_h="同一天的9个分区（点击切换）", bars_h="{a}{m}月每一天的销售额", bars_s="点击柱形，切换到那一天", lg_h="颜色＝动作", lg_n="花纹＝充电时也出售待命（负正调节）",
        g_day="一天的销售额", g_aria="日期和时刻的颜色表。用方向键移动，按 Enter 打开那一天", g_hint="点击一格，查看那一天那个时刻的详情", g_share="按时刻的比例", g_share2="占当月天数",
        all="把这个月的{n}天全部排列出来看", all_s="色带＝每30分钟的动作，下面的柱＝这30分钟的收益（充电向下）。柱的刻度每天相同。日期蓝色为周六，红色为周日和节假日。", how="计算方法和来源",
        note=["这一天的销售额＝每30分钟收益（1天48次）的合计，减去待命所需的电费，再加上容量市场的月金额除以天数的金额。把当月每一天相加，就是当月的销售额。",
              "在全部市场（一次调频・二次调频②・三次备用①・三次备用②・复合商品・批发电力市场）申报，只出售待命、待命期间没有送出电力的情形（批发电力市场的充电和放电计算在内），扣除费用之前（容量市场按该月所属年度的价格中标时的金额计入）。2026年3月13日之前，待命按每3小时申报。",
              "色带有颜色却没有柱的30分钟，表示申报了待命但没有被买入，收益为0。负正调节不是单独的市场，而是在充电的同时也出售待命的做法，用花纹叠在所出售市场的颜色上。充电的同时也出售待命的30分钟，柱形是待命费用减去充电买电费用后的金额（上面的明细把两者分开列出）。",
              "每天早上补上昨天的数据。天气的文字由日本气象厅在午后发布，所以早上可能是空白。北海道和九州的光伏发电量有时会晚几天发布。气温是这一天全天的数值，以及这一天的最高和最低。天气、气温和日照为各分区的代表地点（札幌・仙台・东京・名古屋・富山・大阪・广岛・高松・福冈），光伏发电量为各输配电公司的区域供需实绩。",
              "关闭某个市场后，会切换为只用其余市场重新计算的金额（计算方法相同；关闭容量市场时，只减去它一天的份额）。使用哪个市场，是根据前一天为止的成绩决定的，并不看当天的价格。买卖电力的时段，也是看前一天的价格事先定好的。如果当天的价格走势与前一天不同，买电的金额有时会超过卖电的金额。",
              "“用自己的价格申报”是只对这一种商品，以同一价格全天申报2MW时的金额。每次的金额＝价格×2,000kW×成交比例，以30分钟为1次，把成交的次数相加后，再扣除待命所需的电费（一次都没有成交的日子为负数）。不含电力买卖和容量市场的金额。有交易的30分钟不足6次的日子，以及不足10天的时刻不显示。根据需求调整市场公布的速报值计算。事后看收益最多的价格，在申报时是无法知道的。"],
        src="来源：{eprx}。日本批发电力交易所（JEPX）“现货市场交易结果”、电力广域运营推进机关“容量市场中标结果（2025〜2027年度）”、日本气象厅“过去的气象数据”、各一般输配电公司“区域供需实绩”"),
}
ORD = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th"]

NODE = r"""
const fs = require('fs'), q = JSON.parse(fs.readFileSync(0, 'utf8')), src = fs.readFileSync(q.js, 'utf8'), m = { exports: null };
new Function('module', 'document', src.replace("typeof document === 'undefined'", 'true'))(m);
const K = m.exports(q.C), M = q.M, j = M.days.length - 1, a = K.top(M, j), b = K.best(M.days[j].a[a]), PD = q.J && q.J.days.filter((x) => x.d === M.days[j].d)[0], P = PD ? PD.a[a] : null, YD = q.J && j ? q.J.days.filter((x) => x.d === M.days[j - 1].d)[0] : null; if (q.S) M.bk = K.split(M, q.S, q.S.sets.indexOf('1111'));
console.log(JSON.stringify({ a, d: M.days[j].d, ans: K.ansHTML(M, j, a, q.last, false) + K.lossHTML(M, j, a, YD ? YD.a[a] : null), ch: K.chart(M, j, a, P), slot: K.slotHTML(M, j, a, b, M.days[j].a[a][1][b] > 0, P), cur: b / 48 * 100, sky: K.skyHTML(M, j, a, q.last), bars: K.barsHTML(M, a, j),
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
    t = {k: v for k, v in T[lang].items() if k not in ("note", "src", "g_d", "g_m", "g_a", "last", "last_t", "pa", "na", "cp_t", "lg_p", "g_kind", "g_price", "g_price_s", "g_by", "by", "p_minus", "p_plus", "b_lgb", "b_lgx", "map_h", "lg_h", "lg_n", "all_s", "how", "mode")}
    li = S.LI[lang]
    t.update(lang=lang, li=li - 1, N=[a[li] for a in S.AREAS], jn=[a[1] for a in S.AREAS], ng_why=S.W[lang]["ng_why"], MM=MM, ord=ORD, pc=PC, cc=CC, cd=CD, ci=CI, mc=MC, WAIT=10)
    return t


def tool(S, lang, base=None):
    """③の figure。S＝sim_earn の部品・base＝数の置き場（無ければこのリポジトリの research/bess-day）。"""
    w, W, esc, attr = T[lang], S.W[lang], S.esc, S.attr
    base = base or os.path.join(ROOT, "research/bess-day")
    with open(os.path.join(base, "index.json"), encoding="utf-8") as fh:
        ix = json.load(fh)
    with open(os.path.join(base, ix["last"][:7] + ".json"), encoding="utf-8") as fh:
        M = json.load(fh)
    pj = os.path.join(base, "sim", ix["last"][:7] + "-jepx.json")      # 電気の値段の線（無ければ線だけ出ない）
    J = json.load(open(pj, encoding="utf-8")) if os.path.exists(pj) else None
    ps = os.path.join(base, "sim", ix["last"][:7] + ".json")      # 内訳（充電しながら待機した日も、待機の代金と電気の売り買いに分ける）
    SM = json.load(open(ps, encoding="utf-8")) if os.path.exists(ps) else None
    if SM and [x["d"] for x in SM["days"]] != [x["d"] for x in M["days"]]:
        SM = None
    C = config(S, lang)
    r = subprocess.run([node(), "-e", NODE], input=json.dumps(dict(js=os.path.join(ROOT, "sim-day.js"), C=C, M=M, J=J, S=SM, last=ix["last"], months=ix["months"])), capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit("「1日」の絵を焼けない: " + r.stderr[-800:])
    B = json.loads(r.stdout)
    pick = lambda cls, opts, lab, p, n: ('<div class="sim-month"><button type="button" class="sim-prev" aria-label="%s">◀</button><select class="%s" aria-label="%s">%s</select>'
                                         '<button type="button" class="sim-next" aria-label="%s">▶</button></div>' % (attr(p), cls, attr(lab), opts, attr(n)))
    pd = {"ja": ("前の日", "次の日"), "en": ("Previous day", "Next day"), "zh": ("前一天", "后一天")}[lang]
    areas = "".join('<option value="%d"%s>%s</option>' % (i, " selected" if i == B["a"] else "", esc(a[S.LI[lang]])) for i, a in enumerate(S.AREAS))
    g = lambda cls, body, hide=False: '<div class="sim-g %s"%s>%s</div>' % (cls, " hidden" if hide else "", body)
    kinds = [w["pn"][i] for i in (0, 4, 1, 2, 3)]      # <月>-bid.json の kinds と同じ並び（一次・複合・二次②・三次①・三次②）
    inner = (g("in dy-d", S.lb(w["g_d"]) + pick("sim-day", B["days"], w["g_d"], *pd))
             + g("in dy-m", S.lb(w["g_m"]) + pick("sim-ym", B["mons"], w["g_m"], W["prev"], W["next"]))
             + g("in dy-a", S.lb(w["g_a"]) + pick("sim-area", areas, w["g_a"], w["pa"], w["na"]))
             + g("dy-gm", S.lb(W["g_mkt"]) + S.seg("preset", W["presets"], cls="sim-preset") + '<div class="sim-sws">%s</div>' % "".join(S.switch(k, lang) for k in range(5)))
             + g("sim-gn", S.lb(W["s_ng"]) + S.seg("ng", {"ja": ["やる", "やらない"], "en": ["Yes", "No"], "zh": ["做", "不做"]}[lang]) + '<p class="sim-why"></p>')
             + g("dy-gk", S.lb(w["g_kind"]) + S.seg("kind", kinds, cls="two2"), True)
             + g("dy-gx", '<p class="sim-lb">%s<small>%s</small><b class="px-v"></b></p><div class="px-r"><button type="button" class="mi" aria-label="%s">−</button><input type="range" min="1" max="10" step="1" value="5" aria-label="%s"><button type="button" class="pu" aria-label="%s">＋</button></div>'
                 % (esc(w["g_price"]), esc(w["g_price_s"]), attr(w["p_minus"]), attr(w["g_price"]), attr(w["p_plus"])), True)
             + g("dy-gc", S.lb(w["g_by"]) + S.seg("by", w["by"]), True))
    q = lambda c, p=False: '<i class="q" style="background:%s%s"></i>' % (("repeating-linear-gradient(45deg,%s 0 3.6px,rgba(255,255,255,.85) 3.6px 6px)" % c) if p else c, ";border:1px solid #C5CCD8" if c == CI else "")
    lg = "".join("<span>%s%s</span>" % (q(c), esc(t)) for c, t in list(zip(PC, w["pn"])) + [(CC, w["act_c"]), (CD, w["act_d"]), (CI, w["act_i"])]) + "<span>%s%s</span>" % (q(PC[0], True), esc(w["lg_n"]))
    lg1 = '<p class="dy-lg"><b>%s</b>%s<span><i class="ln"></i>%s</span></p>' % (esc(w["lg_h"]), lg, esc(w["lg_p"]))
    lg = '<p class="dy-lg"><b>%s</b>%s</p>' % (esc(w["lg_h"]), lg)
    ch = B["ch"].replace('<span class="cur" aria-hidden="true"></span>', '<span class="cur" aria-hidden="true" style="left:%.3f%%"></span>' % B["cur"])
    o = ['<figure class="c56fig sim-w sim-dy" id="f56-day" data-sim-day data-src="/research/bess-day/" data-baked="%s" data-a="%d">' % (B["d"], B["a"]),
         '<svg class="pdef" aria-hidden="true" focusable="false" width="0" height="0"><defs><pattern id="dy-st" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)"><rect width="2.4" height="6" fill="#fff" fill-opacity=".85"/></pattern></defs></svg>',
         S.board(lang, inner, [("sim-copy", w["cp"], w["cp_t"]), ("sim-reset", w["last"], w["last_t"])], "%s・%s" % (B["md"], S.AREAS[B["a"]][S.LI[lang]])),
         '<div class="sim-res">',
         '<div class="dy-top">%s<figcaption class="c56cap"><b class="dy-cap">%s</b>　<span class="dy-sub">%s</span></figcaption></div>' % (S.seg("mode", w["mode"], cls="dy-mode"), esc(w["cap"]), "".join("<span>%s</span>" % esc(re.sub(r" · $", "\u00a0·\u00a0", x)) for x in re.split(r"(?<=・)|(?<= · )", w["sub"].format(k=w["k_all"])))),
         '<div class="sim-ans" role="status">%s</div>' % B["ans"],
         '<div class="dy-one"><div class="dy-l"><div class="dy-ch">%s</div><p class="dy-slot" aria-live="off">%s</p>%s<ul class="dy-sky">%s</ul></div>' % (ch, B["slot"], lg1, B["sky"]),
         '<div class="dy-r"><p class="dh">%s</p>%s</div><div class="dy-bars">%s</div></div>' % (esc(w["map_h"]), S.map_svg(lang, B["vals"], lambda v: B["txt"][B["vals"].index(v)]).replace('class="sim-a" data-i="%d"' % B["a"], 'class="sim-a on" data-i="%d"' % B["a"]), B["bars"]),
         '<div class="dy-mon" hidden><p class="dy-gslot">%s</p><div class="dy-grid"></div>%s</div>' % (esc(w["g_hint"]), lg),
         '<div class="dy-bid" hidden><div class="b1"><p class="dy-gslot">%s</p><div class="bg"></div><p class="dy-lg bl"><span><i></i><span class="nm">%s</span></span><span>%s</span><span>%s</span></p></div><div class="bs"></div></div>' % (esc(w["b_hint"]), esc(w["b_lgy"]), esc(w["b_lgb"]), esc(w["b_lgx"])),
         '<details class="sim-open dy-all"><summary>%s</summary><p class="c56ft">%s</p><div class="drows"></div></details>' % (S.open_summary(esc(w["all"].format(n=len(M["days"]))), lang), esc(w["all_s"])),
         '<details class="sim-open sim-how"><summary>%s</summary>%s<p class="c56ft">%s</p></details>' % (S.open_summary(esc(w["how"]), lang), "".join('<p class="c56ft">%s</p>' % esc(x) for x in w["note"]), esc(w["src"].format(eprx=credit(lang)))),
         '<script type="application/json" class="sim-text">%s</script>' % json.dumps(C, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
         "</div>", "</figure>"]
    return "\n".join(o)
