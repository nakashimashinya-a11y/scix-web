#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""市場ノート 見通し（/research/flash・日英）の最初の画面（2026-12-27。2027-01-02 に作り直し）。build_flash.py の sec_easy から呼ぶ。

2027-01-02 から: 左の列のチェック8つ（はじめは全部付き）で出す市場を選び、
右に大きく3種類＝①あすの値段（市場の数だけ日本地図を並べる）②9つの管区を並べる（棒。build_flash.py の cmp()）③管区ごとの推移と見通し（9枚。/flash.js の trend()）。
ほかは全部「くわしく見る」の中。この頁だけの見た目は /research.css、動きは /flash.js（①はここの maps_html()・why_html() と同じ式。selftest_research_tools.mjs が、焼いた絵と台本の絵が同じかを見る）。

決まり:
  ・全国の値段は出さない（2027-01-02 に直した。蓄電所は1つの管区に建ち、受け取るのはその管区の値段）。頁は「9管区ぜんぶ」から始まり、管区を押すと全部の図でその管区が選ばれる。
  ・目盛りは動かさない（中島さん 2026-12-27「自動スケールだと比較できない」）: 待機の値段は、種類と管区を替えても 0〜10円（値段の上限が10円）。三次調整力②だけは上限が無く、
    1日の平均が20円を超える日が11%（最高70円・2026年10〜12月）なので 0〜80円。卸電力は 0〜50円（1日の平均の最高 40.2円・2026年4〜12月）。地図の色も同じ端。越えた値は枠の上に ▲ と数。
  ・「あす」は、読む日（日本の時刻）の次の日。決まった値段が在ればそれ、無ければ見通し。どちらも無い所は、いちばん新しい決まった値段（灰色）と、いつの値段か（作らない）。
  ・見通しは、過去の試しで当たっている物だけ（出す印 long.show）。出すのは次の日の値と、1週間の平均。2日先より後の「日ごと」の値は、試しで確かめていないので描かない。
  ・なぜの文は、束に在る管区ごとの文（reasons の値段の側 short_ja・short_en）の頭の2文だけ。ここで文を作らない。"""
from __future__ import annotations  # launchd の python3 は 3.9

import datetime
import html
import decimal
import json
import os
import re

import sim_earn

SLUGS = [a[0] for a in sim_earn.AREAS]
TOP = {"e": (10, 2), "3-2": (80, 20), "j": (50, 10)}          # (目盛りの上の端, 刻み)
NHIS = 28                                                       # 台本に渡す実際の日数（推移の図＝28日・1つだけ残した時の折れ線＝後ろの14日〔卸電力は21日〕）
COL = {"1-0": ("#257de0", "#14599F"), "1-1": ("#257de0", "#14599F"), "2-1": ("#f47230", "#A8430C"), "2-2": ("#f47230", "#A8430C"), "3-1": ("#6a4ce2", "#4A2FB5"),
       "3-2": ("#f2a600", "#6B4400"), "4-0": ("#00b894", "#00695A"), "j": ("#4a4a4a", "#4a4a4a")}      # (線, 字)。1つの色は1つの意味
OLD = "#E5E9F0"                                                # 見通しを出していない所・値の無い所
# 地図の字の置き場（名前の x, y〔値は19下〕, 引き出し線の先か None）。形は scripts/data/sim_map.json。形の外に置き、どの字も重ならない（小さい図で12px以上）
VB = (-11, 3, 311, 298)
LAB = [(148, 34, (190, 47, 179, 47)), (266, 120, None), (250, 188, None), (207, 246, (157, 214)), (110, 106, (140, 166)), (154, 279, (121, 224)), (68, 152, (78, 200)), (87, 279, (88, 238)), (23, 189, (42, 238))]
W = {
    "ja": dict(
        rail="市場リサーチ", go=("あすの値段", "月ごとのまとめ", "過去の月を選んで見る"), g="出す市場", g2="要らない物は外す", every="全部", j="卸電力",
        w1="あす", w0="きょう", yen="{v}円", yen2="{a}〜{b}円", ab="{a} 〜 {b}", set_="{d}の決まった値段", out="{d}の見通し", none_m="なし", sep="・",
        k_out="{w}の見通し", k_set1="{w}（決まった値段）", k_day="{w}の値段", h="{w}の値段", dark="色が濃いほど高い", gray="灰色は見通しを出していない所（{w}の値段）", areas="9管区ぜんぶ", all="9つの管区",
        note="色の濃さの目盛りは、待機が0〜10円、三次調整力②だけ0〜80円、卸電力が0〜50円です。値段は、待機が 1kW を30分待機した時の円、卸電力が 1kWh あたりの円です。", note0="「なし」は、買われた待機が無かった所です。",
        zero="左で、見たい市場にチェックを入れてください", zero_m="上で、見たい市場にチェックを入れてください", zero_b="全部出す", n_e="{a}の{c}", ln="{n}の値段", ln9="{c}の9つの管区の値段", u_e="1kW を30分待機した時の円", u_j="1kWh あたりの円",
        k_a="決まった値段", k_t="次の日の見通し", k_w="これから1週間の平均の見通し", k_b="10回のうち8回が入る幅", k_1="幅は、1つだけ残すと出ます", k_no="○ と点線が無い所は、見通しを出していません", past="これまで2週間", past_j="これまで3週間", fwd="これから1週間", unit="円", wk="平均 {v}円", wk_no=("見通しは", "出していません"),
        why="なぜこの値段？", why_d="種類ごとに、いちばん高い管区の訳", why_a="{a}の訳", hi="いちばん高い {a}", why_j="この値段は？", aria="{n}の1日ごとの値段。{x}", ax_a="いちばん新しい{d}は{v}円", ax_w="これから1週間の平均の見通しは{v}円",
        mech="送配電会社は、安い申し込みから順に買います。だから、買う量が増えるか申し込みが減ると、高い申し込みまで買われて、値段は上がります。",
        mech_j="卸電力市場は、電気そのものを売り買いする市場です。値段は、30分ごとの値段の1日の平均です。", say="{d}までの値段と見通し。{x}", say1="{c}は{r}（{k}・{a}）",
        h2="9つの管区を並べる", h2s="これまでの値段と、これからの見通し", h3="管区ごとの推移と見通し", h3s="これまで4週間と、これから1週間・目盛りはどの管区も同じ", lane="待機（円・1kW を30分）", lane_32="三次調整力②（円・1kW を30分）", lane_j="卸電力（円・1kWh）", nodata="数字がありません",
        nojs="この図は、ページの中のプログラム（JavaScript）が描きます。", tip="図を押すと、その管区が選ばれます。線の上にマウスを置くか指で触ると、その日の全部の値段が出ます。",
        foot="速報値。出典: {e}／日本卸電力取引所（JEPX）、当社集計。", foot_upd="更新 {t}"),
    "en": dict(
        rail="Market Research", go=("Tomorrow’s price", "Monthly issues", "Choose a past month"), g="Markets shown", g2="untick to hide", every="All", j="Wholesale",
        w1="Tomorrow", w0="Today", yen="{v} yen", yen2="{a}–{b} yen", ab="{a}–{b}", set_="settled, {d}", out="outlook, {d}", none_m="none", sep=" · ",
        k_out="{w}’s outlook", k_set1="{w}, settled", k_day="{w}’s price", h="{w}’s price", dark="darker = higher", gray="grey = no outlook shown ({w}’s price)", areas="All 9 areas", all="nine areas",
        note="Colour scale: standby 0–10 yen, Tertiary 2 alone 0–80 yen, wholesale 0–50 yen. Standby = yen for 1 kW on standby for 30 min; wholesale = yen per kWh.", note0="“none” = no standby was bought there.",
        zero="Tick the markets you want to see on the left", zero_m="Tick the markets you want to see above", zero_b="Show all", n_e="{a}: {c}", ln="{n}", ln9="{c}: nine areas", u_e="yen for 1 kW on standby for 30 min", u_j="yen per kWh",
        k_a="Settled price", k_t="Next-day outlook", k_w="Outlook, average of the next 7 days", k_b="Range that holds 8 times in 10", k_1="Leave one market ticked to see ranges", k_no="No circle or dashed line = no outlook shown", past="Last 2 weeks", past_j="Last 3 weeks", fwd="Next 7 days", unit="yen", wk="average {v}", wk_no=("No outlook", "shown"),
        why="Why this price?", why_d="the dearest area for each type", why_a="{a}", hi="dearest: {a}", why_j="What is this price?", aria="{n}: price by day. {x}", ax_a="latest, {d}: {v} yen", ax_w="outlook for the 7-day average: {v} yen",
        mech="Grid companies buy the cheapest offers first. So when they need more, or fewer offers come in, dearer offers are bought too and the price rises.",
        mech_j="The wholesale market is where electricity itself is bought and sold. The price is the day’s average of the 30-minute prices.", say="Prices and outlook up to {d}. {x}", say1="{c}: {r} ({k}; {a})",
        h2="Nine areas side by side", h2s="prices so far and the outlook", h3="Trend and outlook by area", h3s="last 4 weeks and next 7 days; every area uses the same scale", lane="Standby (yen per kW, 30 min)", lane_32="Tertiary 2 (yen per kW, 30 min)", lane_j="Wholesale (yen per kWh)", nodata="No data",
        nojs="This chart is drawn by a small program in the page (JavaScript).", tip="Tap a panel to choose that area. Hover or touch the lines to see every price for that day.",
        foot="Preliminary. Source: {e} / JEPX, aggregated by ScienceX.", foot_upd="Updated {t}"),
}


def esc(s):
    return html.escape(str(s), quote=True)


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float("inf")


def add(iso, n):
    return (datetime.date.fromisoformat(iso) + datetime.timedelta(days=n)).isoformat()


def gap(a, b):
    """b が a の何日後か。"""
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


def md(iso, lang):
    d = datetime.date.fromisoformat(iso)
    return "%d/%d" % (d.month, d.day) if lang == "ja" else "%s %d" % (sim_earn.MN[d.month - 1][:3], d.day)


def dw(iso, lang):
    d = datetime.date.fromisoformat(iso)
    return ("%d月%d日（%s）" % (d.month, d.day, "月火水木金土日"[d.weekday()])) if lang == "ja" else "%s, %s %d" % (("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[d.weekday()], sim_earn.MN[d.month - 1][:3], d.day)


def scale(code):
    return TOP["j"] if code == "j" else TOP.get(code, TOP["e"])


def tint(code, v):
    """地図の色: 0円＝薄い端、目盛りの上の端＝濃い端（どの管区・どの日でも同じ値段は同じ色）。値の無い所は灰。"""
    if not num(v):
        return OLD
    c = [int(COL[code][0][i:i + 2], 16) for i in (1, 3, 5)]
    t = max(0.0, min(1.0, float(v) / scale(code)[0]))
    return "#%02x%02x%02x" % tuple(sim_earn.rnd((x + (255 - x) * .9) * (1 - t) + x * .68 * t) for x in c)


def two(t, lang, more=""):
    """文の頭の2文（（ ）の中の「。」では切らない）。more＝くわしい文。英語で上限の話をする時は、上限より高い値段が図に出ている訳の1文を、くわしい文から添える。"""
    t = (t or "").strip()
    if lang == "ja":
        out, dep, n = "", 0, 0
        for ch in t:
            out += ch
            dep += (ch == "（") - (ch == "）")
            if ch == "。" and dep <= 0:
                n += 1
                if n == 2:
                    break
        return out
    p = re.split(r"(?<=[.])\s+(?=[A-Z])", t)
    out = p[:2]
    q = re.search(r"Prices above [\d.]+ yen are [^.]*\.", more or t)
    return " ".join(out + ([q.group(0)] if q and "upper price limit" in " ".join(out) else []))


# ---------------------------------------------------------------- 数
def data(lang, e, j, codes, names, areas, why):
    """台本に渡す形。
    e[種類] = {"ld": いちばん新しい決まった日, "a": {管区: [直近28日の値段, 次の日の見通し[値,下,上]か None, 1週間の平均の見通しか None, 直近7日の平均]}}
    j = {"ld": 日, "a": {管区: 同じ形（見通しは None）}}
    names[種類]＝見せる名前・areas[管区]＝見せる名前・why[種類][管区]＝なぜの文（無ければしくみの文）。全国は入れない（all＝「9管区ぜんぶ」の字だけ）"""
    return {"e": e, "j": j, "codes": codes, "n": names, "ar": areas, "why": why, "top": {c: list(scale(c)) for c in codes + ["j"]}, "col": {c: list(COL[c]) for c in codes + ["j"]}, "w": W[lang]}


def on_all(D):
    return list(D["codes"]) + ["j"]


def cell(D, code, slug):
    k = D["j"] if code == "j" else D["e"].get(code) or {}
    return k.get("ld"), (k.get("a") or {}).get(slug) or [[], None, None, None]


def pick(D, code, slug, day):
    """その管区の、day（日）の値 → (値か None, "set"＝決まった値段・"out"＝見通し・""＝無い)。"""
    ld, r = cell(D, code, slug)
    if not ld:
        return None, ""
    n = gap(ld, day)
    if n <= 0:
        i = len(r[0]) - 1 + n
        return (r[0][i], "set") if i >= 0 and (code != "j" or num(r[0][i])) else (None, "")      # 卸電力の空きは、数が届いていないだけ（待機の「なし」とは違う）
    return (r[1][0], "out") if n == 1 and r[1] else (None, "")


def day_of(D, code, today):
    """その市場の地図が出す日: あす。どの管区にもあすの値が無い時は、いちばん新しい決まった日。"""
    t = add(today, 1)
    return t if any(pick(D, code, s, t)[1] for s in SLUGS) else cell(D, code, SLUGS[0])[0]


def word(lang, day, today):
    """あす・きょう。どちらでもない日は、日付。"""
    return {1: W[lang]["w1"], 0: W[lang]["w0"]}.get(gap(today, day)) or md(day, lang)


def low(lang, t):
    return t if lang == "ja" else t[:1].lower() + t[1:] if t in (W["en"]["w1"], W["en"]["w0"]) else t


def shown(D, code, slug, day):
    """地図の1つの管区に書く値と種類。見通しを出していない管区は、いちばん新しい決まった値段（"old"＝灰色のまま値だけ書く。2026-12-31 中島「なんで値段ない管区あるの？」）。"""
    v, kind = pick(D, code, slug, day)
    ld = cell(D, code, slug)[0]
    if kind or not ld:
        return v, kind
    v, kind = pick(D, code, slug, ld)
    return v, "old" if kind else ""


# ---------------------------------------------------------------- 地図（/flash.js の head()・card()・why() と同じ式）
def kind_word(lang, D, code, slug, today):
    """地図の頭の小さい字: その数が、あすの見通しか・決まった値段か・きょうの値段か。"""
    w, day = D["w"], day_of(D, code, today)
    ks = [shown(D, code, s, day)[1] for s in ([slug] if slug in SLUGS else SLUGS)]
    d = day if any(k in ("out", "set") for k in ks) else cell(D, code, SLUGS[0])[0]
    return w["k_out" if "out" in ks else "k_set1" if gap(today, d) == 1 else "k_day"].format(w=word(lang, d, today))


def f1(v):
    """小数1桁の字。/flash.js の toFixed(1) と同じ丸め（ちょうど真ん中は上へ。"%.1f" は 1.25 を 1.2 にして、焼いた字と台本の字がずれる）。"""
    return str(decimal.Decimal(v).quantize(decimal.Decimal("0.1"), decimal.ROUND_HALF_UP))


def span(D, code, day):
    """いちばん安い所といちばん高い所: [(値, 管区), (値, 管区)] か []。頭の小さい字（あすの見通し など）と同じ種類の数だけで取る。灰色の数（きょうの値段）は、ほかに数が無い時だけ。"""
    z = [shown(D, code, s, day) for s in SLUGS]
    v = [(x[0], i) for i, x in enumerate(z) if num(x[0]) and x[1] != "old"] or [(x[0], i) for i, x in enumerate(z) if num(x[0])]
    return [(x[0], SLUGS[x[1]]) for x in (min(v, key=lambda x: (x[0], x[1])), min(v, key=lambda x: (-x[0], x[1])))] if v else []


def span_text(D, code, slug, day):
    """地図の頭の大きい数と、その下の小さい字。"""
    w = D["w"]
    if slug in SLUGS:
        v, kind = shown(D, code, slug, day)
        return (w["yen"].format(v="%.2f" % v) if num(v) else w["none_m"] if kind else "—"), D["ar"][slug]
    q = span(D, code, day)
    if not q:
        return "—", ""
    a, b = f1(q[0][0]), f1(q[1][0])
    return w["yen"].format(v=a) if a == b else w["yen2"].format(a=a, b=b), w["ab"].format(a=D["ar"][q[0][1]], b=D["ar"][q[1][1]])


def head(lang, D, on, today):
    """①の題と、その右の1行。"""
    w = D["w"]
    days = [x for x in (day_of(D, c, today) for c in on) if x]
    if not days:
        return w["h"].format(w=w["w1"]), ""
    day = max(days)
    p = [dw(day, lang), w["dark"]]
    for c in on:
        ks = [shown(D, c, s, day_of(D, c, today))[1] for s in SLUGS]
        if "old" in ks:
            p.append(w["gray"].format(w=low(lang, word(lang, cell(D, c, SLUGS[0])[0], today))))
            break
    return w["h"].format(w=word(lang, day, today)), w["sep"].join(p)


def card(lang, D, code, slug, today, first):
    day, w = day_of(D, code, today), D["w"]
    big, sub = span_text(D, code, slug, day)
    on = SLUGS.index(slug) if slug in SLUGS else -1
    o = ['<div class="fl-mc" data-c="%s" style="--c:%s;--k:%s"><p><b>%s</b><strong>%s</strong><small>%s</small><small>%s</small></p>' % (code, COL[code][0], COL[code][1], esc(D["n"][code]), esc(big), esc(kind_word(lang, D, code, slug, today)), esc(sub)),
         '<svg class="fl-map" viewBox="%d %d %d %d" role="group" aria-label="%s">' % (VB + (esc(D["n"][code] + " " + kind_word(lang, D, code, "", today)),))]
    vals = [shown(D, code, s, day) for s in SLUGS]
    txt = [w["yen"].format(v="%.2f" % v) if num(v) else w["none_m"] if k else "—" for v, k in vals]
    for i, s in enumerate(SLUGS):                       # キーで止まるのは1枚目の地図の管区だけ（1つ押せば、全部の図が替わる）
        o.append('<g class="sim-a%s" data-i="%d" fill="%s" role="button" tabindex="%d" aria-pressed="%s" aria-label="%s %s"><use href="#fl-a%d"/></g>' % (
            " on" if i == on else "", i, OLD if vals[i][1] == "old" else tint(code, vals[i][0]), 0 if first else -1, "true" if i == on else "false", esc(D["ar"][s]), esc(txt[i]), i))
    if on >= 0:
        o.append('<use class="fl-o" href="#fl-a%d"/>' % on)
    for x, y, to in LAB:
        if to:
            o.append('<path class="sim-ld" d="M%d %dL%d %d"/>' % (((to[2], to[3]) if len(to) > 2 else (x, y - 15 if to[1] < y else y + 21)) + to[:2]))
    for i, (x, y, _to) in enumerate(LAB):
        v, k = vals[i]
        o.append('<g class="fl-l%s%s" data-i="%d"><text x="%d" y="%d">%s</text><text class="v" x="%d" y="%d">%s</text></g>' % (
            " old" if k == "old" or not num(v) else "", " on" if i == on else "", i, x, y, esc(D["ar"][SLUGS[i]]), x, y + 19, esc("%.2f" % v if num(v) else txt[i])))
    return "".join(o) + "</svg></div>"


def maps_html(lang, D, on, slug, today):
    return "".join(card(lang, D, c, slug, today, i == 0) for i, c in enumerate(on))


def note(D, on, today):
    w = D["w"]
    none = any(k and not num(v) for c in on for v, k in (shown(D, c, s, day_of(D, c, today)) for s in SLUGS))
    return w["note"] + ((" " if D["ar"]["tokyo"] == "Tokyo" else "") + w["note0"] if none else "")


def say(lang, D, on, slug, today):
    """読み上げの人・検索の機械に渡す1文（いちばん安い管区と、いちばん高い管区）。"""
    w = D["w"]
    x = []
    for c in on:
        big, sub = span_text(D, c, slug, day_of(D, c, today))
        x.append(w["say1"].format(c=D["n"][c], r=big, a=sub or "—", k=kind_word(lang, D, c, slug, today)))
    days = [q for q in (day_of(D, c, today) for c in on) if q]
    return w["say"].format(d=dw(max(days), lang), x=("、" if lang == "ja" else "; ").join(x)) if days else ""


def why_html(lang, D, on, slug, today):
    """なぜこの値段？: 管区を選んでいない時は、種類ごとに、いちばん高い管区の文。選んだ時は、その管区の文。同じ管区の同じ文は1つにまとめる。文は束のまま。"""
    w, g = D["w"], []
    es = [c for c in on if c != "j"]
    for c in es:
        q = span(D, c, day_of(D, c, today))
        s = slug if slug in SLUGS else q[1][1] if q else ""
        t = (D["why"].get(c) or {}).get(s)
        if not t:
            continue
        for x in g:
            if x[1] == s and x[2] == t:
                x[0].append(c)
                break
        else:
            g.append(([c], s, t))
    if es:
        top = '<b class="t">%s</b><small>%s</small>' % (esc(w["why"]), esc((w["why_a"].format(a=D["ar"][slug]) if slug in SLUGS else w["why_d"]) if g else ""))
    else:
        top = '<b class="t">%s</b>' % esc(w["why_j"])
    if not g:
        return '<p class="fl-yh">%s</p><p class="fl-y1">%s</p>' % (top, esc(w["mech"] if es else w["mech_j"]))
    return '<p class="fl-yh">%s</p><div class="fl-ys">%s</div>' % (top, "".join('<div class="fl-y"><p class="n">%s%s</p><p>%s</p></div>' % (
        "".join('<span><i style="background:%s"></i>%s</span>' % (COL[c][0], esc(D["n"][c])) for c in cs), "" if slug in SLUGS else "<em>%s</em>" % esc(w["hi"].format(a=D["ar"][s])), esc(t)) for cs, s, t in g))


def shapes():
    """管区の形。頁に1回だけ置き、どの地図も <use> で使う。"""
    polys = json.load(open(os.path.join(sim_earn.ROOT, "scripts/data/sim_map.json"), encoding="utf-8"))
    return '<svg class="fl-df" width="0" height="0" aria-hidden="true"><defs>%s</defs></svg>' % "".join(
        '<g id="fl-a%d">%s</g>' % (i, "".join('<polygon points="%s"/>' % p for p in ps)) for i, ps in enumerate(polys))


# ---------------------------------------------------------------- 左の列と画面
def rail(lang, cur):
    """市場リサーチの行き先3つ（見通し・入口の両方が使う）。cur＝0〜2。管区は住所に付けない（#tool の後ろに ? が付いて壊れるため data-sim-link は外す）。"""
    p = "" if lang == "ja" else "/en"
    us = [p + "/research/flash", p + "/research", p + "/research#tool"]
    return sim_earn.rail(W[lang]["rail"], list(zip(us, W[lang]["go"])), us[cur]).replace(" data-sim-link", "").replace('class="sim-rail', 'class="sim-rail rs-rail', 1)


def checks(lang, D, short):
    """左の列: 「全部」と市場8つのチェック。はじめは全部付き。"""
    w = D["w"]
    b_ = lambda k, t, c: '<button type="button" role="checkbox" aria-checked="true" data-on="%s"%s><i aria-hidden="true"></i><span>%s</span></button>' % (k, ' style="--c:%s"' % c if c else "", esc(t))  # noqa: E731
    return '<div class="pk"><p class="sim-lb">%s<small>%s</small></p><div class="fl-ck" role="group" aria-label="%s">%s</div></div>' % (
        esc(w["g"]), esc(w["g2"]), esc(w["g"]), b_("all", w["every"], "") + "".join(b_(c, D["n"][c], COL[c][0]) for c in on_all(D)))


def sec_head(t, small, more=""):
    return '<div class="fl-h"><h3>%s</h3><small>%s</small>%s</div>' % (esc(t), esc(small), more)


def figure(lang, D, short, today, road, upd, how, credit, late=None, bars=""):
    """画面（全部の市場・9管区ぜんぶ・あす で焼く。台本が動く時は、チェックと選んだ管区で書き直す）。bars＝②の中身（印の読み方と、台本が描く箱）。"""
    w, on = W[lang], on_all(D)
    h, hs = head(lang, D, on, today)
    nojs = '<noscript><p class="fl-nt">%s</p></noscript>' % esc(w["nojs"])
    return "\n".join(x for x in [
        '<figure class="c56fig sim-v fl-v" id="fl-top">', sim_earn.picks(checks(lang, D, short)),
        '<p class="fl-ez-late" id="ez-late"%s>%s</p>' % ("" if late else " hidden", esc(late or "")) if late is not None else "",
        '<p class="sim-sr" role="status" id="fl-say">%s</p>' % esc(say(lang, D, on, "", today)),
        '<div class="fl-zero" hidden><p class="l">%s</p><p class="m">%s</p><button type="button" data-on="all">%s</button></div>' % (esc(w["zero"]), esc(w["zero_m"]), esc(w["zero_b"])),
        '<div class="fl-s" id="maps">%s%s<div class="fl-mp" data-n="%d">%s</div><p class="fl-nt">%s</p></div>' % (
            sec_head(h, hs, '<span class="fl-ez-area"><b></b><button type="button" data-area="all" aria-pressed="true">%s</button></span>' % esc(w["areas"])), shapes(), len(on), maps_html(lang, D, on, "", today), esc(note(D, on, today))),
        '<div class="fl-w">%s</div>' % why_html(lang, D, on, "", today),
        road,
        '<p class="sim-foot"><span class="sim-upd">%s</span> %s %s</p>' % (upd, esc(how), esc(w["foot"].format(e=credit))),
        '<div class="fl-s" id="bars">%s%s%s</div>' % (sec_head(w["h2"], w["h2s"]), bars, nojs),
        '<div class="fl-s" id="trend">%s<div class="fl-tk"></div><div class="fl-tr">%s</div>%s<p class="fl-nt">%s</p></div>' % (sec_head(w["h3"], w["h3s"]), '<div class="fl-tc"></div>' * 9, nojs, esc(w["tip"])),
        "</figure>"] if x)
