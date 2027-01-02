#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""売上ラボの道具の、日ごとの部品（段②の一覧・行の下に開く1日・自分の値段で申し込む）を焼く（2026-12-27・2026-12-31 に2段へ）。sim_earn.py の tool() が呼ぶ。

一覧は /sim-day.js の同じ関数を node で動かして焼く（焼いた絵＝動いた後の絵）。焼くのは /column-bess-earnings-day（はじめが段②の頁）だけで、昨日までの今月・その月にいちばん多い管区。
頁は毎朝 `sim_earn.py day` が焼き直し、開いた時に台本がいちばん新しい数で書き直す。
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

T = {
    "ja": dict(
        nb="買われなかった", free="無料・登録なし。毎朝、昨日の分まで更新",
        own="自分の値段で申し込む", dmix="{d}の中身", by_t="買われた割合で見る", sum_t="この月のまとめを見る", h_day="{m}月{d}日（{w}）の、30分ごと", wk=["月", "火", "水", "木", "金", "土", "日"], avg="平均", avg_l="1日の平均", next="{a}の分は、{b}の朝に足します", l_hint="コマを指すと、その30分の中身がここに出ます。行を押すと、その日が開きます", l_pay="灰色の棒＝電気を買って払った額", l_day="日", l_y="売上（万円）", l_ys="万円", d_p="前の日", d_n="次の日", d_x="閉じる", h_bid="日と値段ごとの、受け取る額", h_by="日と値段ごとの、買われた割合",
        foot_bid="2MW の蓄電池1基・待機の電気代を引いた後・税抜。当社の計算です（実際の結果ではありません）。", sep="・", colon="：", lp="（", rp="）", y_price="電気の値段", lg_p="電気の値段（JEPX）", lg_cut="枠からはみ出した30分（押すと額が出ます）", b_ask="{d}に{k}を {x}で申し込んだ時",
        b_zero="この日は、どの値段でも買われませんでした", b_lgy="受け取る額（濃いほど多い・灰色は0円以下）", b_lgp="買われた割合（濃いほど多い）", g_d="日", loss="この日は、電気を買った額が売った額より多くなりました。売り買いする時間は前の日の朝に決めるので、値段の動きがそれまでと違うと、こうなる日があります。",
        err="数を読めませんでした。もう一度押すか、ページを開き直してください。", price_hi="最高 {v}円", t_price="電気の値段", kwh="{v}円", g_kind="申し込む商品", g_price="自分の値段", g_price_s="（1kW・30分）", price="{v}円", p_minus="1円下げる", p_plus="1円上げる",
        b_p="{n}回のうち {p}%が買われた", b_best="後から見ていちばん多かった値段 {x}（{n}回買われた）", b_mon="{m}月の{n}日ぶんでは {v}", b_mbest="いちばん多かった値段は {x}で {v}（{n}回）", b_nomon="この月は、取引の多い日が無いので合計を出していません", b_firm="2MW では出せない大きな申し込みの値段が混ざるので、混ざりを除いて、固く見た数です。",
        b_few="この日は、取引が少ない日（{n}回より少ない）なので出していません", b_few1="取引が少ない日なので出していません", b_over="この日の値段の上限は{v}なので、この値段では申し込めません", b_coly="{x}の時の額", b_colp="{x}の時の割合", b_h="{x}で買われた割合（時刻ごと）", b_h2="{m}月の日のうち",
        b_noh="この月は、時刻ごとの割合を出せる日数（{n}日）がありません", b_m="値段ごとの、{m}月の合計", b_m2="いちばん多いのは {x}・押すと替わります", b_hint="1つ押すと、その日・その値段に替わります", b_aria="日と値段の色の表。矢印のキーで動かし、Enter でその日と値段を選ぶ", b_lgb="黒い点＝その日、後から見ていちばん多かった値段",
        b_lgx="白＝その日の値段の上限より上", rdate="{m}月{d}日（{w}）", md="{m}月{d}日", dopt="{d}日（{w}）", mopt="{y}年{m}月", gday="{d}日（{w}）", wd=["月", "火", "水", "木", "金", "土", "日"], 
        sv="{v}万円", unit="万円", yen="{n}円", hour="{h}時", tick="{v}万円", paid="（電気を買った代金を引いた後）", y_band="していた事", y_bar="稼ぎ（30分）",
        slot_aria="時刻を選ぶ（左右の矢印のキーで30分ずつ）", best="この日の最高", best_go="この日の最高 {t} を見る", pn=["一次調整力", "二次調整力②", "三次調整力①", "三次調整力②", "複合商品"], act_w="{p}の待機", act_n="充電しながら、{p}の待機", act_c="電気を買って充電", act_d="電気を売る（放電）", act_i="何もしない",
        k_wx="天気", k_temp="気温", k_sun="日照", k_rain="雨", k_pv="太陽光", wait="公表待ち", none="記録なし", temp="{a}℃", temp2p="（最高 {h}・最低 {l}）", sun="{s}時間", rain="{r}mm", pv="{v}MWh", lg_n="模様＝充電しながら待機も売る（ネガポジ）",
        how="数え方と出どころ",
        note=["その日の売上＝30分ごとの稼ぎ（1日に48回）の合計から、待機のための電気代を引き、容量市場の月の額を日数で割った額を足した額です。月の日を全部足すと、その月の売上になります。一覧の横の棒は、売った市場ごとの色で並べています。待機のための電気代と、電気の売り買いの赤字は、その日にいちばん大きい色から引いているので、棒の長さがその日の売上です。",
              "棒・地図・表の色の目盛りは、全部の市場に出した時の、その月の9つの管区ぜんぶから決めていて、日・管区・市場・値段を替えても動きません（月を替えると替わります）。飛び抜けて多い30分（100回に1回くらい）は、枠の端で切って▲▼を付けています。一覧の30分ごとの棒は、稼いだ30分の95%が収まる高さを上の端にして、はみ出した分は頭で切って印を付けています。灰色の棒は、電気を買って払った額です。",
              "全部の市場（一次調整力・二次調整力②・三次調整力①・三次調整力②・複合商品・卸電力市場）に出し、待機を売るだけで待機中は電気を出さなかった場合（卸電力市場の充電と放電は入っています）の額で、料金を引く前です（容量市場は、その月の年度の値段で落札した場合の額）。2026年3月13日までは待機の申し込みが3時間ごとでした。",
              "帯に色があっても、待機が買われなかった30分は稼ぎが0で、棒が出ません。一次調整力と複合商品には、買われる割合を掛けて数えた30分があります（申し込みの値段がその管区の最高より高く、買う量に足りないのがほかの管区だけの時など）。ネガポジは別の市場ではなく、充電している間も待機を売るやり方で、売った待機の市場の色に模様を重ねています。充電しながら待機も売った30分の棒は、待機の代金から、充電に買った電気の代金を引いた額です。",
              "毎朝、昨日の分を足します。天気の言葉は気象庁が昼すぎに出すので、朝は空のことがあります。北海道と九州の太陽光の発電量は、数日遅れて出ることがあります。気温は、その日を通した値と、その日の最高・最低です。天気・気温・日照は管区の代表の地点（札幌・仙台・東京・名古屋・富山・大阪・広島・高松・福岡）、太陽光の発電量は各送配電会社のエリア需給実績です。",
              "市場を切ると、残した市場だけで計算し直した額に替わります（同じ計算のしかた。容量市場を切ると、その1日ぶんだけが減ります）。出す市場の組み合わせは、選んだ市場の中で、その月の合計がいちばん多くなる物です（月の途中は、その日までの合計で選ぶので、日が進むと前の日の額が変わることがあります）。その中でその日にどれを使うかは、その日の値段を見ずに、前の日までの成績で決めています。電気を売り買いする時間も、前の日までの7日の平均の値段で先に決めます（ほかの市場も選んだ時に、卸電力市場だけで動かした日は、前の日の値段）。値段の動きがそれまでと違った日は、電気を買った額が売った額より多くなることがあります。組み合わせは月の合計で選ぶので、1日だけを見ると、出す市場を減らした方が多くなる日もあります。",
              "「自分の値段で申し込む」は、その商品だけに2MWを1日じゅう同じ値段で申し込んだ時の額です。1回の額＝値段×2,000kW×買われた割合で、30分を1回と数え、買われた回を足してから、待機のための電気代を引きます（1回も買われない日はマイナスになります）。電気の売り買いと容量市場の額は入れていません。取引のあった30分が6回より少ない日と、日数が10日に足りない時刻は出していません。需給調整市場の公表の速報値で数えました。後から見ていちばん多かった値段は、申し込む時には分かりません。"],
        src="出典：{eprx}。日本卸電力取引所（JEPX）「スポット市場 取引結果」・電力広域的運営推進機関「容量市場 約定結果（2025〜2027年度）」・気象庁「過去の気象データ」・各一般送配電事業者「エリア需給実績」"),
    "en": dict(
        nb="not bought", free="Free, no sign-up. Yesterday added daily",
        own="Name your own price", dmix="{d}", by_t="Show the share bought", sum_t="See this month in summary", h_day="{w} {d} {mm}, every 30 minutes", wk=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], avg="Avg.", avg_l="Average day,", next="{a} will be added on the morning of {b}", l_hint="Point at a block to see that half hour here. Tap a row to open the day", l_pay="Grey bars = paid for power bought", l_day="Day", l_y="Sales (¥k)", l_ys="¥k", d_p="Previous day", d_n="Next day", d_x="Close", 
        h_bid="Amount paid, by day and price", h_by="Share bought, by day and price", foot_bid="One 2MW battery, after electricity for standby, excluding tax. Our calculation, not actual results.", sep=" · ", colon=": ", lp=" (",
        rp=")", y_price="Power price", lg_p="Power price (JEPX)", lg_cut="Runs past the frame (tap for the amount)", b_ask="{k} offered at {x} on {d}", b_zero="Nothing was bought at any price on this day",
        b_lgy="Amount paid (darker = more, grey = zero or below)", b_lgp="Share bought (darker = more)", g_d="Day", 
        loss="On this day, power bought cost more than power sold earned. The hours are set the morning before, so this can happen when prices move differently from the days before.",
        err="The numbers could not be loaded. Tap again or reload the page.", price_hi="high ¥{v}", t_price="Power price", kwh="¥{v}/kWh", g_kind="Product to offer", g_price="Your price", g_price_s=" (kW, 30 min)",
        price="¥{v}", p_minus="Lower by ¥1", p_plus="Raise by ¥1", b_p="{p}% of {n} slots bought", b_best="Best price in hindsight: {x} ({n} slots bought)", b_mon="Over {n} days of {MM}: {v}",
        b_mbest="Best price: {x}, {v} ({n} slots bought)", b_nomon="No monthly total: too few days with enough trades",
        b_firm="Prices of bids too large for 2MW are mixed into the data; this is a conservative count with that mix removed.", b_few="Not shown: too few trades on this day (fewer than {n})",
        b_few1="Not shown: too few trades on this day", b_over="The price cap on this day was {v}, so this price could not be offered", b_coly="Paid at {x}", b_colp="Bought at {x}", b_h="Share bought at {x}, by time",
        b_h2="of the days in {MM}", b_noh="Not enough days this month (at least {n}) to show the share by time", b_m="{MM} total at each price", b_m2="Highest at {x} · tap to pick a price",
        b_hint="Tap a cell to switch to that day and price", b_aria="Colour table of days and prices. Move with the arrow keys, press Enter to pick the day and price", b_lgb="Black dot = best price that day in hindsight",
        b_lgx="White = above that day's price cap", rdate="{w} {d} {mm}", md="{d} {mm}", dopt="{w} {d}", mopt="{mm} {y}", gday="{w} {d}",
        wd=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], sv="¥{v}k", unit="", yen="¥{n}", hour="{h}:00", tick="", 
        paid=" (after the cost of the power bought)", y_band="Activity", y_bar="Per 30 min", slot_aria="Choose a time (left and right arrow keys move by 30 minutes)",
        best="Best of the day", best_go="See the day’s best, {t}", pn=["Primary Reserve", "Secondary Reserve 2", "Tertiary Reserve 1", "Tertiary Reserve 2", "Composite product"], act_w="Standby: {p}", act_n="Charging + standby: {p}",
        act_c="Buying power to charge", act_d="Selling power", act_i="Idle", k_wx="Weather", k_temp="Temperature", k_sun="Sunshine", k_rain="Rain", k_pv="Solar", wait="not yet out", none="no record", temp="{a}°C",
        temp2p=" (high {h}, low {l})", sun="{s} h", rain="{r} mm", pv="{v} MWh", lg_n="Pattern = standby sold while charging",
        how="How this is counted, and sources",
        note=["A day's revenue is the sum of its 48 half-hour slots, minus the electricity used for standby, plus the month's capacity market amount divided by the number of days. Adding up every day of a month gives that month's revenue. The bars across the list are coloured by the market sold in. The electricity for standby, and any loss on trading power, is taken from the largest colour of that day, so the length of the bar is the day's revenue.",
              "The scale of the bars, the map and the tables is set from all 9 areas in that month, selling in all markets. It does not move when you change the day, area, market or price, only when you change the month. The few slots far above the rest (about 1 in 100) are cut at the edge of the frame and marked ▲ or ▼. In the list, the half-hour bars are scaled so that 95% of the earning slots fit; taller ones are cut and marked. Grey bars are the amounts paid for power.",
              "The battery sells in every market (Primary, Secondary 2, Tertiary 1, Tertiary 2, composite products and the wholesale market), sells standby only and never delivers power while on standby (wholesale charging and discharging are included). Amounts are before charges, and the capacity market is counted as if won at the price for the fiscal year of that month. Until March 13, 2026, standby was offered in 3-hour blocks.",
              "A coloured slot with no bar means standby was offered but not bought, so it earned nothing. In some slots of primary reserve and composite products we multiply by the share likely to be bought (for example when our price is above the area's highest and only other areas are short). Selling standby while charging is not a separate market; it is drawn as a pattern over the colour of the market sold in. In those slots the bar is the standby pay minus the cost of the power bought to charge.",
              "Yesterday is added every morning. The Japan Meteorological Agency publishes the weather words in the early afternoon, so they can be blank in the morning. Solar output for Hokkaido and Kyushu can appear a few days late. Temperature is for the whole day, with that day's high and low. Weather is for one city per area (Sapporo, Sendai, Tokyo, Nagoya, Toyama, Osaka, Hiroshima, Takamatsu, Fukuoka); solar output is from each grid operator's area supply and demand results.",
              "Turning a market off recalculates the day with the remaining markets, using the same method (turning off the capacity market only removes its daily share). The combination of markets is the one, among those you choose, with the highest total for the month (for the month in progress, the total so far, so earlier days can change as the month goes on). Which of them to use each day is decided from results up to the day before, without seeing that day's prices. The hours to buy and sell power are also set in advance from the average prices of the 7 days up to the day before (the previous day's prices on a day run in the wholesale market alone when other markets are also chosen), so when prices move differently the power bought can cost more than the power sold earned. Because the combination is chosen on the monthly total, on some single days fewer markets earn more.",
              "“Name your price” offers 2MW of one product at one price all day. Each slot pays price × 2,000 kW × the share bought; one slot is 30 minutes. The slots bought are added up and the electricity used for standby is taken off, so a day with nothing bought is negative. Power trading and the capacity market are not included. Days with fewer than 6 traded slots, and times with fewer than 10 days, are not shown. Counted from the preliminary results published for the balancing market. The best price in hindsight is not known when offers are made."],
        src="Sources: {eprx} Also: Japan Electric Power Exchange (JEPX), spot market trading results; Organization for Cross-regional Coordination of Transmission Operators, capacity market auction results (fiscal 2025 to 2027); Japan Meteorological Agency, past weather data; each general transmission and distribution operator, area supply and demand results"),
    "zh": dict(
        nb="未成交", free="免费，无需注册。每天早上更新到前一天",
        own="用自己的价格申报", dmix="{d}的构成", by_t="按成交比例查看", sum_t="查看本月汇总", h_day="{m}月{d}日（{w}）每30分钟", wk=["一", "二", "三", "四", "五", "六", "日"], avg="平均", avg_l="每天平均", next="{a}的数据将在{b}早上加入", l_hint="指向一格，这里显示那30分钟的内容。点击一行，展开那一天", l_pay="灰色柱＝买电支付的金额", l_day="日", l_y="销售额（万日元）", l_ys="万日元", d_p="前一天", d_n="后一天", d_x="收起", h_bid="按日期和价格，收到的金额", h_by="按日期和价格，成交的比例", foot_bid="2MW 的储能电池1座・已扣除待命电费・不含税。本公司的计算（不是实际结果）。", sep="・",
        colon="：", lp="（", rp="）", y_price="电力价格", lg_p="电力价格（JEPX）", lg_cut="超出图框的30分钟（点击可看金额）", b_ask="{d}以{x}申报{k}", b_zero="这一天，任何价格都没有成交", b_lgy="收到的金额（颜色越深越多，灰色为0日元以下）", b_lgp="成交比例（颜色越深越高）", g_d="日期", 
        loss="这一天，买电的金额超过了卖电的金额。买卖的时段在前一天早上就已定好，所以当价格走势与之前不同时，就会出现这样的日子。", err="无法读取数据。请再点一次，或重新打开页面。", price_hi="{v}日元", t_price="电力价格", kwh="{v}日元/kWh", g_kind="申报的商品", g_price="自己的价格", g_price_s="（kW·30分钟）", price="{v}日元",
        p_minus="降低1日元", p_plus="提高1日元", b_p="{n}次中有{p}%成交", b_best="事后看收益最多的价格 {x}（成交{n}次）", b_mon="{m}月的{n}天合计 {v}", b_mbest="收益最多的价格是{x}，{v}（成交{n}次）", b_nomon="这个月没有成交足够多的日子，因此不显示合计",
        b_firm="数据中混有2MW无法申报的大宗价格，这里是剔除后保守计算的数字。", b_few="这一天交易较少（不足{n}次），因此不显示", b_few1="这一天交易较少，因此不显示", b_over="这一天的价格上限是{v}，无法用这个价格申报", b_coly="{x}时的金额", b_colp="{x}时的比例", b_h="以{x}成交的比例（按时刻）", b_h2="占{m}月的天数",
        b_noh="这个月可显示按时刻比例的天数不足（{n}天）", b_m="各价格下{m}月的合计", b_m2="最多的是{x}・点击可切换到该价格", b_hint="点击一格，切换到那一天那个价格", b_aria="日期和价格的颜色表。用方向键移动，按 Enter 选择那一天和价格", b_lgb="黑点＝当天事后看收益最多的价格", b_lgx="白色＝高于当天的价格上限", 
        rdate="{m}月{d}日（{w}）", md="{m}月{d}日", dopt="{d}日（{w}）", mopt="{y}年{m}月", gday="{d}日 {w}", wd=["周一", "周二", "周三", "周四", "周五", "周六", "周日"], sv="{v}万日元", unit="万日元", yen="{n}日元",
        hour="{h}时", tick="{v}万", paid="（已扣除买电费用）", y_band="动作", y_bar="收益(30分)", slot_aria="选择时刻（用左右方向键每次移动30分钟）", best="当天最多", best_go="看当天最高 {t}",
        pn=["一次调频", "二次调频②", "三次备用①", "三次备用②", "复合商品"], act_w="待命：{p}", act_n="充电的同时待命：{p}", act_c="买电充电", act_d="卖电（放电）", act_i="不运行", k_wx="天气", k_temp="气温", k_sun="日照", k_rain="降水", k_pv="光伏", wait="待公布", none="无记录",
        temp="{a}℃", temp2p="（最高 {h}・最低 {l}）", sun="{s}小时", rain="{r}mm", pv="{v}MWh", lg_n="花纹＝充电时也出售待命（负正调节）", how="计算方法和来源",
        note=["这一天的销售额＝每30分钟收益（1天48次）的合计，减去待命所需的电费，再加上容量市场的月金额除以天数的金额。把当月每一天相加，就是当月的销售额。列表中的横条按出售的市场用颜色排列。待命所需的电费和买卖电力的亏损，从当天金额最大的颜色中扣除，所以横条的长度就是当天的销售额。",
              "柱形、地图和表格颜色的刻度，按在全部市场出售时、当月全部9个分区的数值确定；更换日期、分区、市场或价格都不会变，只有更换月份才会变。特别突出的30分钟（约100次中有1次）在图框边缘截断，并标上▲▼。列表中每30分钟的柱形，以能容纳95%有收益的30分钟的高度为上限，超出的在顶端截断并做标记。灰色的柱形是买电支付的金额。",
              "在全部市场（一次调频・二次调频②・三次备用①・三次备用②・复合商品・批发电力市场）申报，只出售待命、待命期间没有送出电力的情形（批发电力市场的充电和放电计算在内），扣除费用之前（容量市场按该月所属年度的价格中标时的金额计入）。2026年3月13日之前，待命按每3小时申报。",
              "色带有颜色却没有柱的30分钟，表示申报了待命但没有被买入，收益为0。一次调频和复合商品中，有些30分钟是乘以会被买入的比例计算的（例如报价高于该分区的最高价格、而且只有其他分区的购买量不足时）。负正调节不是单独的市场，而是在充电的同时也出售待命的做法，用花纹叠在所出售市场的颜色上。充电的同时也出售待命的30分钟，柱形是待命费用减去充电买电费用后的金额。",
              "每天早上补上昨天的数据。天气的文字由日本气象厅在午后发布，所以早上可能是空白。北海道和九州的光伏发电量有时会晚几天发布。气温是这一天全天的数值，以及这一天的最高和最低。天气、气温和日照为各分区的代表地点（札幌・仙台・东京・名古屋・富山・大阪・广岛・高松・福冈），光伏发电量为各输配电公司的区域供需实绩。",
              "关闭某个市场后，会切换为只用其余市场重新计算的金额（计算方法相同；关闭容量市场时，只减去它一天的份额）。市场的组合，是在所选市场中当月合计最多的组合（月中则按到当天为止的合计来选，所以随着日期推进，前面日子的金额可能会变）。其中当天使用哪个市场，是根据前一天为止的成绩决定的，并不看当天的价格。买卖电力的时段，也是按截至前一天的7天平均价格事先定好的（同时选择了其他市场、但当天只在批发电力市场运行时，用前一天的价格）。如果当天的价格走势与之前不同，买电的金额有时会超过卖电的金额。组合是按月合计选出的，所以只看某一天时，有些日子减少市场反而更多。",
              "“用自己的价格申报”是只对这一种商品，以同一价格全天申报2MW时的金额。每次的金额＝价格×2,000kW×成交比例，以30分钟为1次，把成交的次数相加后，再扣除待命所需的电费（一次都没有成交的日子为负数）。不含电力买卖和容量市场的金额。有交易的30分钟不足6次的日子，以及不足10天的时刻不显示。根据需求调整市场公布的速报值计算。事后看收益最多的价格，在申报时是无法知道的。"],
        src="来源：{eprx}。日本批发电力交易所（JEPX）“现货市场交易结果”、电力广域运营推进机关“容量市场中标结果（2025〜2027年度）”、日本气象厅“过去的气象数据”、各一般输配电公司“区域供需实绩”"),
}

NODE = r"""
const q = JSON.parse(require('fs').readFileSync(0, 'utf8')), m = { exports: null };
new Function('module', require('fs').readFileSync(q.js, 'utf8'))(m);
const K = m.exports(q.C), M = q.M; if (q.S) M.bk = K.split(M, q.S, q.S.sets.indexOf('1111'));
console.log(JSON.stringify({ rows: K.rows(M, q.a, M), key: K.keyHTML(M, -1, q.a) }));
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


STATIC = ("free", "note", "src", "g_d", "g_kind", "g_price", "g_price_s", "own", "by_t", "sum_t", "p_minus", "p_plus", "b_lgb", "b_lgx", "how", "l_day", "l_y", "l_ys", "d_p", "d_n", "d_x")      # 頁に焼くだけの字（台本へは渡さない）


def config(S, lang):
    w = S.W[lang]
    t = {k: v for k, v in T[lang].items() if k not in STATIC}
    li = S.LI[lang]
    t.update(lang=lang, li=li - 1, N=[a[li] for a in S.AREAS], mk=w["mk"], mc=S.COL, nil=w["nil"], g_all=w["g_all"], NET=S.NET, MM=MM, pc=PC, cc=CC, cd=CD, ci=CI, WAIT=10)
    return t


def about(S, lang):
    """数え方と出どころ（「この計算の説明を読む」の中に置く）。"""
    w, esc = T[lang], S.esc
    return S.link_check(lang, '<h2 id="how">%s</h2>\n<ul class="c56notes">%s</ul>\n<p class="c56ft">%s</p>\n'
            % (esc(w["how"]), "".join("<li>%s</li>" % esc(x) for x in w["note"][:1] + [S.W[lang]["real"]] + w["note"][1:]), esc(w["src"].format(eprx=credit(lang)))))


def free(lang):
    """題の横の1行（幅が足りない画面では、頁の下の1行の終わりに出す）。"""
    return T[lang]["free"]


# 1日の図の模様（充電しながら待機）と、天気の小さい絵（晴れ・くもり・雨・雪）
DEFS = ('<svg class="pdef" aria-hidden="true" focusable="false" width="0" height="0"><defs><pattern id="dy-st" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)"><rect width="2.4" height="6" fill="#fff" fill-opacity=".85"/></pattern>'
        '<symbol id="wx-s" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5" fill="#F59E0B"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1" stroke="#F59E0B" stroke-width="2" stroke-linecap="round"/></symbol>'
        '<symbol id="wx-c" viewBox="0 0 24 24"><path d="M7 18.5a4.5 4.5 0 0 1-.4-9 6 6 0 0 1 11.5 1.3A3.9 3.9 0 0 1 17.6 18.5z" fill="#94A3B8"/></symbol>'
        '<symbol id="wx-r" viewBox="0 0 24 24"><path d="M12 2.5S5.5 10 5.5 14.6a6.5 6.5 0 0 0 13 0C18.5 10 12 2.5 12 2.5z" fill="#3B82F6"/></symbol>'
        '<symbol id="wx-n" viewBox="0 0 24 24"><path d="M12 3v18M4.2 7.5l15.6 9M19.8 7.5l-15.6 9" stroke="#38A3D1" stroke-width="2.4" stroke-linecap="round"/></symbol></defs></svg>')


def parts(S, lang, ym, a, base=None):
    """道具の中の、日ごとの部品（HTML）。S＝sim_earn の部品・ym＝一覧を焼く月（None なら空の器だけ）・a＝管区の番号。"""
    w, esc, attr = T[lang], S.esc, S.attr
    base = base or os.path.join(ROOT, "research/bess-day")
    rd = lambda f: json.load(open(os.path.join(base, f), encoding="utf-8")) if os.path.exists(os.path.join(base, f)) else None  # noqa: E731
    C, B = config(S, lang), {"rows": "", "key": ""}
    if ym:
        M, SM = rd(ym + ".json"), rd("sim/%s.json" % ym)
        if SM and [x["d"] for x in SM["days"]] != [x["d"] for x in M["days"]]:
            SM = None
        r = subprocess.run([node(), "-e", NODE], input=json.dumps(dict(js=os.path.join(ROOT, "sim-day.js"), C=C, M=M, S=SM, a=a)), capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise SystemExit("毎日の一覧を焼けない: " + r.stderr[-800:])
        B = json.loads(r.stdout)
    hide = lambda x: x.replace('<div class="pk', '<div hidden class="pk', 1)  # noqa: E731
    kinds = [w["pn"][i] for i in (0, 4, 1, 2, 3)]      # <月>-bid.json の kinds と同じ並び（一次・複合・二次②・三次①・三次②）
    hx = "".join('<i class="h%d" style="left:%s%%">%s</i>' % (h, round(h / 24 * 100, 2), esc(w["hour"].format(h=h)) if h % 6 == 0 else h) for h in range(0, 25, 3))
    btn = lambda c, t, x: '<button type="button" class="%s">%s</button>' % (c, x % esc(t))  # noqa: E731
    return {
        "C": C,
        "day": '<div hidden class="dy-d sim-month"><button type="button" class="sim-prev" aria-label="%s">◀</button><select aria-label="%s"></select><button type="button" class="sim-next" aria-label="%s">▶</button></div>' % (attr(w["d_p"]), attr(w["g_d"]), attr(w["d_n"])),
        "bid": hide(S.pk(w["g_kind"], '<div class="sim-gk" role="group" aria-label="%s">%s</div>' % (attr(w["g_kind"]), "".join('<button type="button" aria-pressed="%s">%s</button>' % ("false" if k else "true", esc(x)) for k, x in enumerate(kinds))), "dy-gk"))
        + '<div hidden class="pk dy-gx"><p class="sim-lb">%s<small>%s</small><b class="px-v"></b></p><div class="px-r"><button type="button" class="mi" aria-label="%s">−</button><input type="range" min="1" max="10" step="1" value="5" aria-label="%s"><button type="button" class="pu" aria-label="%s">＋</button></div></div>'
        % (esc(w["g_price"]), esc(w["g_price_s"]), attr(w["p_minus"]), attr(w["g_price"]), attr(w["p_plus"])),
        "by": S.toggle("by", w["by_t"], on=False, data="hidden"),
        "own": '<div class="pk dy-gv">%s</div>' % S.toggle("own", w["own"], on=False),
        "list": '<p class="sim-keys lg">%s</p><div class="dl"><div class="dl-h"><p class="dl-rd" aria-live="off"><span class="hint">%s</span></p><div class="dl-a" aria-hidden="true"><span class="d">%s</span><span class="wx"></span><span class="y"><b>%s</b><b class="s">%s</b></span><span class="dl-m"></span><span class="hx">%s</span></div></div><div class="dl-b"><ol class="dl-u">%s</ol><span class="dl-lc" aria-hidden="true"></span></div></div>'
        % (B["key"] + ('<span class="pay">%s</span>' % esc(w["l_pay"]) if B["key"] else ""), esc(w["l_hint"]), esc(w["l_day"]), esc(w["l_y"]), esc(w["l_ys"]), hx, B["rows"])
        + '<div hidden><div class="dy-one"><div class="ot"><b class="dt"></b>%s%s%s</div><p class="sim-keys mix"></p><p class="dy-loss" hidden></p><div class="dy-ch"></div><p class="dy-slot" aria-live="off"></p><div class="dy-ft"><p class="sim-keys"></p><p class="dy-wx"></p><button type="button" class="dy-best"></button></div></div></div>'
        % (btn("dp", w["d_p"], "<i>◀</i><span>%s</span>"), btn("dn", w["d_n"], "<span>%s</span><i>▶</i>"), btn("dx", w["d_x"], "<span>%s</span><i>×</i>")),
        "table": '<div class="sim-card c4"><p class="h"><span class="t">%s</span></p><div class="dy-bid"><p class="dy-gslot">%s</p><div class="bg"></div><p class="sim-keys bl"><span><i></i><span class="nm">%s</span></span><span>%s</span><span>%s</span></p></div></div>' % (esc(w["h_bid"]), esc(w["b_hint"]), esc(w["b_lgy"]), esc(w["b_lgb"]), esc(w["b_lgx"])),
        "sum": '<details class="sim-read dy-sum" hidden><summary>%s</summary><div class="bs"></div></details>' % esc(w["sum_t"]),
    }
