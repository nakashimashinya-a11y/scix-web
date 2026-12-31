#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""市場ノート 見通し（/research/flash・日英）の最初の画面（2026-12-27）。build_flash.py の sec_easy から呼ぶ。

中島さん 2026-12-27「もっとシンプルにして」「ユーザーが見たいことって決まってるよね」: 見る人の問いは3つ（あすの値段は？／これから1週間は？／なぜ？）。
答え1行 → 左に地図（9つの管区のあすの値段）・右に折れ線（これまで2週間と、これから1週間）→ なぜの文（2文まで）→ 売上ラボへの道1本。ほかは全部「くわしく見る」の中。
左の列・地図・答えの1行・札の見た目は、売上ラボと同じ部品（scripts/sim_earn.py・sim.css）。この頁だけの見た目は /research.css、動きは /flash.js（絵の式はここの svg()・tint()・pick() と同じ。
selftest_research_tools.mjs が、焼いた絵と台本の絵が同じかを見る）。

決まり:
  ・目盛りは動かさない（中島さん 2026-12-27「自動スケールだと比較できない」）: 待機の値段は、種類と管区を替えても 0〜10円（値段の上限が10円）。三次調整力②だけは上限が無く、
    1日の平均が20円を超える日が11%（最高70円・2026年10〜12月）なので 0〜80円。卸電力は 0〜50円（1日の平均の最高 40.2円・2026年4〜12月）。地図の色も同じ端。越えた値は枠の上に ▲ と数。
  ・「あす」は、読む日（日本の時刻）の次の日。決まった値段が在ればそれ、無ければ見通し。どちらも無い所は、いちばん新しい決まった値段と日付（作らない）。
  ・見通しは、過去の試しで当たっている物だけ（出す印 long.show）。出すのは次の日の値と、1週間の平均。2日先より後の「日ごと」の値は、試しで確かめていないので描かない。
  ・なぜの文は、束に在る管区ごとの文（reasons の値段の側 short_ja・short_en）の頭の2文だけ。ここで文を作らない。"""
from __future__ import annotations  # launchd の python3 は 3.9

import datetime
import html
import re

import sim_earn

SLUGS = [a[0] for a in sim_earn.AREAS]
TOP = {"e": (10, 2), "3-2": (80, 20), "j": (50, 10)}          # (目盛りの上の端, 刻み)
NACT, NFWD, NSLOT = 14, 7, 21                                   # 待機: 実際14日＋先7日。卸電力（見通しなし）: 実際21日
COL = {"1-0": ("#257de0", "#14599F"), "1-1": ("#257de0", "#14599F"), "2-1": ("#f47230", "#A8430C"), "2-2": ("#f47230", "#A8430C"), "3-1": ("#6a4ce2", "#4A2FB5"),
       "3-2": ("#f2a600", "#6B4400"), "4-0": ("#00b894", "#00695A"), "j": ("#4a4a4a", "#4a4a4a")}      # (線, 字)。1つの色は1つの意味
SVG_W, SVG_H = 660, 372                                       # 焼いておく絵の大きさ（台本は、枠の大きさで描き直す）
W = {
    "ja": dict(
        rail="市場リサーチ", go=("あすの値段", "月ごとのまとめ", "過去の月を選んで見る"), g_mk="市場", mk=("需給調整市場", "卸電力市場"), g_code="待機の種類",
        w1="あす", w0="きょう", n_e="{a}の{c}", n_j="{a}の卸電力", yen="{v}円", v="{w} {y}", set_="{d}の決まった値段", out="{d}の見通し", none="買われた待機がありません", none_m="買いなし",
        nofc="値動きが読みにくく、次の日の見通しは出していません", gray="（灰色は{d}の値段）", up="直近7日の平均より{v}円高い", dn="直近7日の平均より{v}円安い", eq="直近7日の平均と同じ", sep="・",
        map="{w}の値段", map_d="{d}の値段", all="全国", ln="{n}の値段", u_e="1kW を30分待機した時の円", u_j="1kWh あたりの円",
        k_a="決まった値段", k_t="次の日の見通し", k_w="1週間の平均の見通し（10回のうち8回が入る幅）", k_32="この種類だけ目盛りが0〜80円（ほかは0〜10円）",
        past="これまで2週間", past_j="これまで3週間", fwd="これから1週間", unit="円", wk="平均 {v}円", wk_no=("見通しは", "出していません"),
        why="なぜこの値段？", why_j="この値段は？", err="数を読めませんでした", aria="{n}の1日ごとの値段。{x}", ax_a="いちばん新しい{d}は{v}円", ax_w="これから1週間の平均の見通しは{v}円",
        mech="送配電会社は、安い申し込みから順に買います。だから、買う量が増えるか申し込みが減ると、高い申し込みまで買われて、値段は上がります。",
        mech_j="卸電力市場は、電気そのものを売り買いする市場です。値段は、30分ごとの値段の1日の平均です。",
        foot="速報値。出典: {e}／日本卸電力取引所（JEPX）、当社集計。", foot_upd="更新 {t}"),
    "en": dict(
        rail="Market Research", go=("Tomorrow’s price", "Monthly issues", "Choose a past month"), g_mk="Market", mk=("Balancing", "Wholesale"), g_code="Type of standby",
        w1="Tomorrow", w0="Today", n_e="{a}: {c}", n_j="{a}: wholesale", yen="{v} yen", v="{w} {y}", set_="settled, {d}", out="outlook, {d}", none="no standby was bought", none_m="none bought",
        nofc="too hard to call, so no next-day outlook here", gray=" (grey: {d}’s price)", up="{v} yen above the 7-day average", dn="{v} yen below the 7-day average", eq="same as the 7-day average", sep=" · ",
        map="{w}’s price", map_d="Price on {d}", all="Japan", ln="{n}", u_e="yen for 1 kW on standby for 30 min", u_j="yen per kWh",
        k_a="Settled price", k_t="Next-day outlook", k_w="Outlook, 7-day average (range holds 8 times in 10)", k_32="This type alone uses a 0–80 yen scale (others 0–10)",
        past="Last 2 weeks", past_j="Last 3 weeks", fwd="Next 7 days", unit="yen", wk="average {v}", wk_no=("No outlook", "shown"),
        why="Why this price?", why_j="What is this price?", err="Could not read the figures", aria="{n}: price by day. {x}", ax_a="latest, {d}: {v} yen", ax_w="outlook for the 7-day average: {v} yen",
        mech="Grid companies buy the cheapest offers first. So when they need more, or fewer offers come in, dearer offers are bought too and the price rises.",
        mech_j="The wholesale market is where electricity itself is bought and sold. The price is the day’s average of the 30-minute prices.",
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
        return "#E5E9F0"
    c = [int(COL[code][0][i:i + 2], 16) for i in (1, 3, 5)]
    t = max(0.0, min(1.0, float(v) / scale(code)[0]))
    return "#%02x%02x%02x" % tuple(sim_earn.rnd((x + (255 - x) * .9) * (1 - t) + x * .68 * t) for x in c)


def two(t, lang):
    """文の頭の2文（（ ）の中の「。」では切らない）。"""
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
    return " ".join(p[:2])


# ---------------------------------------------------------------- 数
def data(lang, e, j, codes, names, areas, why):
    """台本に渡す形。
    e[種類] = {"ld": いちばん新しい決まった日, "a": {範囲: [直近14日の値段, 次の日の見通し[値,下,上]か None, 1週間の平均の見通しか None, 直近7日の平均]}}
    j = {"ld": 日, "a": {範囲: [直近21日の値段, None, None, 直近7日の平均]}}
    names[種類]＝見せる名前・areas[範囲]＝見せる名前・why[種類][範囲]＝なぜの文（無ければしくみの文）"""
    return {"e": e, "j": j, "codes": codes, "n": names, "ar": areas, "why": why, "top": {c: list(scale(c)) for c in codes + ["j"]}, "col": {c: list(COL[c]) for c in codes + ["j"]}, "w": W[lang]}


def cell(D, code, slug):
    k = D["j"] if code == "j" else D["e"].get(code) or {}
    return k.get("ld"), (k.get("a") or {}).get(slug) or [[], None, None, None]


def pick(D, code, slug, day):
    """その範囲の、day（日）の値 → (値か None, "set"＝決まった値段・"out"＝見通し・""＝無い)。"""
    ld, r = cell(D, code, slug)
    if not ld:
        return None, ""
    n = gap(ld, day)
    if n <= 0:
        i = len(r[0]) - 1 + n
        return (r[0][i], "set") if i >= 0 else (None, "")
    return (r[1][0], "out") if n == 1 and r[1] else (None, "")


def day_of(D, code, today):
    """頁が出す日: あす。どの管区にもあすの値が無い時は、いちばん新しい決まった日。"""
    t = add(today, 1)
    if any(pick(D, code, s, t)[1] for s in SLUGS + ["all"]):
        return t
    return cell(D, code, "all")[0]


def word(lang, day, today):
    return {1: W[lang]["w1"], 0: W[lang]["w0"]}.get(gap(today, day), "")


def name(D, code, slug):
    w = D["w"]
    return w["n_j"].format(a=D["ar"][slug]) if code == "j" else w["n_e"].format(a=D["ar"][slug], c=D["n"][code])


def shown(D, code, slug, day):
    """地図の1つの管区に書く値と種類。見通しを出していない管区は、いちばん新しい決まった値段（"old"＝灰色のまま値だけ書く。2026-12-31 中島「なんで値段ない管区あるの？」）。"""
    v, kind = pick(D, code, slug, day)
    ld = cell(D, code, slug)[0]
    return (v, kind) if kind or not ld else (pick(D, code, slug, ld)[0], "old")


def answer(lang, D, code, slug, today):
    w, day = D["w"], day_of(D, code, today)
    v, kind = pick(D, code, slug, day)
    ld, r = cell(D, code, slug)
    note = ""
    if not kind and ld != day:                      # この管区だけ見通しが無い: いちばん新しい決まった値段を、日付と一緒に
        day, note = ld, w["nofc"]
        v, kind = pick(D, code, slug, day)
    wd, y = word(lang, day, today), w["yen"].format(v="%.2f" % v) if num(v) else "—"
    p = [w["set_" if kind != "out" else "out"].format(d=dw(day, lang)) if num(v) else dw(day, lang) + w["sep"] + w["none"]]
    if num(v) and num(r[3]) and not note:
        x = round(round(v, 2) - round(r[3], 2), 2)
        p.append(w["up" if x > 0 else "dn" if x < 0 else "eq"].format(v="%.2f" % abs(x)))
    if note:
        p.append(note)
    return '<b class="n">%s</b> <strong>%s</strong> <span class="w">%s</span>' % (esc(name(D, code, slug)), esc(w["v"].format(w=wd, y=y).strip()), esc(w["sep"].join(p)))


def map_title(lang, D, code, today):
    day = day_of(D, code, today)
    wd = word(lang, day, today)
    ks, ld = [shown(D, code, s, day)[1] for s in SLUGS], cell(D, code, "all")[0]
    d = word(lang, ld, today) if ld else ""
    return (D["w"]["map"].format(w=wd) if wd else D["w"]["map_d"].format(d=dw(day, lang))) + (D["w"]["gray"].format(d=(d if lang == "ja" else d.lower()) or md(ld, lang)) if "out" in ks and "old" in ks else "")


class _V(float):
    lab = ""


def map_html(lang, D, code, slug, today):
    """売上ラボと同じ地図の形に、値段の字と固定の色を入れる。"""
    day, vals, raw = day_of(D, code, today), [], []
    for s in SLUGS:
        v, kind = shown(D, code, s, day)
        x = _V(v if num(v) else 0)
        x.lab = D["w"]["yen"].format(v="%.2f" % v) if num(v) else D["w"]["none_m"] if kind else "—"
        vals.append(x)
        raw.append(None if kind == "old" else v)
    h = sim_earn.map_svg(lang, vals, fmt=lambda x: x.lab, on=SLUGS.index(slug) if slug in SLUGS else -1)
    for i, v in enumerate(raw):
        h, n = re.subn(r'(<g class="sim-a[^"]*" data-i="%d" fill=")[^"]*' % i, lambda m, c=tint(code, v): m.group(1) + c, h)
        if n != 1:
            raise ValueError("地図の形が変わった（管区 %d の色の所が %d 個）" % (i, n))
    return re.sub(r'(<svg class="sim-map"[^>]*aria-label=")[^"]*', lambda m: m.group(1) + esc(map_title(lang, D, code, today)), h, count=1)


# ---------------------------------------------------------------- 折れ線（/flash.js の svg() と同じ式）
def svg(lang, D, code, slug, today, w=SVG_W, h=SVG_H):
    ld, r = cell(D, code, slug)
    top, st = scale(code)
    c, ink = COL[code]
    t = D["w"]
    jj = code == "j"
    na = NSLOT if jj else NACT
    a = ([None] * NSLOT + list(r[0]))[-na:]
    d0 = add(ld, 1 - na)
    L, R, T, B = 34, 10, 26, 40
    s = (w - L - R) / float(NSLOT)
    X = lambda i: L + (i + .5) * s  # noqa: E731
    Y = lambda v: T + (h - T - B) * (1 - max(0, min(v, top)) / float(top))  # noqa: E731
    N = lambda x: "%.1f" % x  # noqa: E731
    o = []
    tx = lambda x, y, s_, cl="", an="middle", f="": o.append('<text x="%s" y="%s"%s%s%s>%s</text>' % (N(x), N(y), ' class="%s"' % cl if cl else "", ' text-anchor="%s"' % an if an != "middle" else "", ' style="fill:%s"' % f if f else "", esc(s_)))  # noqa: E731
    ti = gap(d0, day_of(D, code, today))
    if not jj:
        o.append('<rect class="z" x="%s" y="%s" width="%s" height="%s"/>' % (N(L + na * s), N(T), N(NFWD * s), N(h - T - B)))
    if 0 <= ti < NSLOT:
        o.append('<rect class="d" x="%s" y="%s" width="%s" height="%s"/>' % (N(L + ti * s), N(T), N(s), N(h - T - B)))
    for g in range(0, top + 1, st):
        o.append('<line class="%s" x1="%s" x2="%s" y1="%s" y2="%s"/>' % ("g0" if g == 0 else "g", N(L), N(w - R), N(Y(g)), N(Y(g))))
        tx(L - 6, Y(g) + 4, g, "ax", "end")
    tx(L - 6, T - 11, t["unit"], "ax", "end")
    tx(L + na * s / 2, T - 9, t["past_j"] if jj else t["past"], "hd")
    if not jj:
        tx(L + (na + NFWD / 2.0) * s, T - 9, t["fwd"], "hd")
    f, wk = r[1], r[2]
    if wk:
        xa, xb = L + na * s, w - R
        o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" fill-opacity=".17"/>' % (N(xa), N(Y(wk[2])), N(xb - xa), N(Y(wk[1]) - Y(wk[2])), c))
        o.append('<line x1="%s" x2="%s" y1="%s" y2="%s" stroke="%s" stroke-width="2.2" stroke-dasharray="6 4"/>' % (N(xa), N(xb), N(Y(wk[0])), N(Y(wk[0])), c))
    if f:
        o.append('<line x1="%s" x2="%s" y1="%s" y2="%s" stroke="%s" stroke-width="7" stroke-opacity=".38"/>' % (N(X(na)), N(X(na)), N(Y(f[2])), N(Y(f[1])), c))
        if num(a[-1]):
            o.append('<line x1="%s" x2="%s" y1="%s" y2="%s" stroke="%s" stroke-width="2" stroke-dasharray="4 3"/>' % (N(X(na - 1)), N(X(na)), N(Y(a[-1])), N(Y(f[0])), c))
    p, pen = "", False
    for i, v in enumerate(a):
        if num(v):
            p += ("L" if pen else "M") + N(X(i)) + " " + N(Y(v))
        pen = num(v)
    if p:
        o.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.6" stroke-linejoin="round"/>' % (p, c))
    last = -1
    for i, v in enumerate(a):
        if not num(v):
            continue
        last = i
        o.append('<circle cx="%s" cy="%s" r="%s" fill="%s"><title>%s</title></circle>' % (N(X(i)), N(Y(v)), "4.6" if i == na - 1 else "3", c, esc("%s  %s" % (dw(add(d0, i), lang), t["yen"].format(v="%.2f" % v)))))
        if v > top:
            tx(X(i), T - 1, "▲%d" % round(v), "ax")
    if f:
        x, y = X(na), Y(f[0])
        o.append('<path d="M%s %sL%s %sL%s %sL%s %sZ" fill="#fff" stroke="%s" stroke-width="2.2"><title>%s</title></path>' % (
            N(x), N(y - 5.5), N(x + 5.5), N(y), N(x), N(y + 5.5), N(x - 5.5), N(y), c, esc("%s  %s" % (t["out"].format(d=dw(add(ld, 1), lang)), t["yen"].format(v="%.2f" % f[0])))))
    fut = bool(f) and ti == na                           # 答えの日が見通しの日か（決まった値段の日なら、いちばん新しい点）
    i = na if fut else (ti if 0 <= ti < na and num(a[ti]) else last)
    if i >= 0:                                           # 答えの値は、その点のすぐ上に青い札で（中島さん 2026-12-27「数字がないから、地図まで見に行かないといけない」）
        v, hi, lo = (f[0], f[2], f[1]) if fut else (a[i],) * 3
        z = "%.2f" % v
        bw = len(z) * 9.6 + 13
        x, y = max(L + 2, min(X(i) - bw / 2, w - R - bw)), Y(hi) - (8 if fut else 11) - 24
        y = y if y > T + 1 else Y(lo) + 10
        tag = '<rect class="tg" x="%s" y="%s" width="%s" height="24" rx="7"/><text class="tv" x="%s" y="%s">%s</text>' % (N(x), N(y), N(bw), N(x + bw / 2), N(y + 17.6), z)
    else:
        tag = ""
    if wk or f:
        q = wk or f
        y = Y(q[2]) - 9
        y = Y(q[1]) + 18 if y <= T + 12 or (s < 18 and Y(q[1]) + 18 < h - B - 4) else y      # 狭い画面では、青い札と並ばないように帯の下へ
        if wk or not fut:
            tx(L + (na + NFWD / 2.0 + .5) * s if wk else X(na) + 42, min(y, h - B - 6), t["wk"].format(v="%.2f" % q[0]) if wk else t["yen"].format(v="%.2f" % q[0]), "v", f=ink)
    elif not jj:
        for k, x in enumerate(t["wk_no"]):
            tx(L + (na + NFWD / 2.0) * s, T + (h - T - B) * .45 + k * 17, x, "no")
    o.append(tag)
    need = 44 if lang == "ja" else 52
    stp = max(1, int(-(-need // s)))
    at = [i for i in range(na - 1, -1, -stp)]
    if not jj:
        at += [i for i in range(NSLOT - 1, na - 2 + stp, -stp)]
    if 0 <= ti < NSLOT:
        at = [i for i in at if abs(i - ti) >= stp] + [ti]
    for i in sorted(at):
        tx(max(L + 12, min(X(i), w - R - 16)), h - B + 17, md(add(d0, i), lang), "dt on" if i == ti else "dt")
    if 0 <= ti < NSLOT and word(lang, add(d0, ti), today):
        tx(max(L + 12, min(X(ti), w - R - 24)), h - B + 33, word(lang, add(d0, ti), today), "dt on")
    ax = []
    if last >= 0:
        ax.append(t["ax_a"].format(d=dw(add(d0, last), lang), v="%.2f" % a[last]))
    if wk:
        ax.append(t["ax_w"].format(v="%.2f" % wk[0]))
    return '<svg class="fl-line" viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg>' % (w, h, esc(t["aria"].format(n=name(D, code, slug), x=t["sep"].join(ax))), "".join(o))


def keys(D, code, slug):
    t, c, r = D["w"], COL[code][0], cell(D, code, slug)[1]
    o = ['<span><i class="ka" style="background:%s"></i>%s</span>' % (c, esc(t["k_a"]))]
    if r[1]:
        o.append('<span><i class="kt" style="border-color:%s"></i>%s</span>' % (c, esc(t["k_t"])))
    if r[2]:
        o.append('<span><i class="kw" style="background:%s"></i>%s</span>' % (c, esc(t["k_w"])))
    if code == "3-2":
        o.append("<span>%s</span>" % esc(t["k_32"]))
    return "".join(o)


def why_html(D, code, slug):
    t = D["w"]
    x = t["mech_j"] if code == "j" else ((D["why"].get(code) or {}).get(slug) or t["mech"])
    return "<b>%s</b> <span>%s</span>" % (esc(t["why_j" if code == "j" else "why"]), esc(x))


# ---------------------------------------------------------------- 左の列と画面
def rail(lang, cur):
    """市場リサーチの行き先3つ（見通し・入口の両方が使う）。cur＝0〜2。管区は住所に付けない（#tool の後ろに ? が付いて壊れるため data-sim-link は外す）。"""
    p = "" if lang == "ja" else "/en"
    us = [p + "/research/flash", p + "/research", p + "/research#tool"]
    return sim_earn.rail(W[lang]["rail"], list(zip(us, W[lang]["go"])), us[cur]).replace(" data-sim-link", "").replace('class="sim-rail', 'class="sim-rail rs-rail', 1)


def ch(cls, attr_, items, on, lab):
    return '<div class="sim-ch %s" role="group" aria-label="%s">%s</div>' % (cls, esc(lab), "".join(
        '<button type="button" data-%s="%s" aria-pressed="%s">%s</button>' % (attr_, k, "true" if k == on else "false", esc(x)) for k, x in items))


def figure(lang, D, short, today, road, upd, how, credit, late=None):
    """画面1枚（全国・一次調整力・あす で焼く。台本が動く時は、選んだ物で書き直す）。"""
    w = W[lang]
    code = "1-0" if "1-0" in D["codes"] else D["codes"][0]
    pks = sim_earn.picks(sim_earn.pk(w["g_mk"], ch("fl-ez-mk", "mk", [("e", w["mk"][0]), ("j", w["mk"][1])], "e", w["g_mk"]))
                         + sim_earn.pk(w["g_code"], ch("fl-ez-code", "code", [(c, short[c]) for c in D["codes"]], code, w["g_code"])))
    return "\n".join([
        '<figure class="c56fig sim-v fl-v" id="fl-top">', pks,
        '<p class="sim-a1" role="status">%s</p>' % answer(lang, D, code, "all", today),
        '<p class="fl-ez-late" id="ez-late"%s>%s</p>' % ("" if late else " hidden", esc(late or "")) if late is not None else "",
        '<div class="sim-two"><div class="sim-card c1"><p class="h"><span class="t">%s</span><span class="fl-ez-area"><button type="button" data-area="all" aria-pressed="true">%s</button></span></p>%s</div>'
        % (esc(map_title(lang, D, code, today)), esc(w["all"]), map_html(lang, D, code, "all", today)),
        '<div class="sim-card c2"><p class="h"><span class="t">%s</span><small>%s</small></p><div class="sim-keys">%s</div><div class="fl-ln">%s</div></div></div>'
        % (esc(w["ln"].format(n=name(D, code, "all"))), esc(w["u_e"]), keys(D, code, "all"), svg(lang, D, code, "all", today)),
        '<p class="fl-w">%s</p>' % why_html(D, code, "all"),
        road,
        '<p class="sim-foot"><span class="sim-upd">%s</span> %s %s</p>' % (upd, esc(how), esc(w["foot"].format(e=credit))),
        "</figure>"])
