#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""市場ノート 見通し（/research/flash・日英）の「ひと目で」の中の段「1日と今月の動きを、図で見る」（3枚の図）。build_flash.py の sec_easy から呼ぶ。

2026-12-25 中島「いま市場レポートはグラフが一つだけでつまらない。詳しくの方にグラフたくさんあるけど複雑。間ぐらいの感じが良いよね」。
図1＝その日の1日（電気の値段とふだん・待機の値段・使う量と太陽光を、同じ時間の目盛りで縦に3段）／図2＝今月の毎日の値段と先月の平均／図3＝日×時間の色の表。
上に在る管区・待機の種類・市場のボタンをそのまま使う（EZ_JS の redraw が window.flMid(cur) を呼ぶ）。題の1文は、数字から型で全部の組み合わせをここで作る（台本は選ぶだけ）。

元は市場データの棚（state/market_data.sqlite・読むだけ）。守る線:
  ・全国の値段は出さない（2027-01-02。蓄電所は1つの管区に建ち、受け取るのはその管区の値段）。管区を選んでいない時は、9つの管区を並べる（図1・図2＝9本の線・図3＝縦が管区）
  ・需給調整市場の30分ごとの値段は頁に渡さない。渡すのは1時間ごとの平均（図1の1日ぶん）・1日の平均（図2）・色の段（図3。値は渡さない）だけ（O01-21）
  ・棚が無い・古い・読めない時は、その図だけ抜けて頁は焼ける。黙らず1行出す
  ・日付は棚の日付を書く（頁の束 latest.json の日付と違う時も）
"""
from __future__ import annotations  # launchd の python3 は 3.9

import datetime
import html
import json
import os
import sqlite3

import eprx_credit
import flash_top

SHELF = os.environ.get("SCIX_FLASH_SHELF") or os.path.join(os.path.expanduser("~"), ".openclaw", "workspace", "state", "market_data.sqlite")
AREAS = ["北海道", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州"]
SLUGS = ["hokkaido", "tohoku", "tokyo", "chubu", "hokuriku", "kansai", "chugoku", "shikoku", "kyushu"]
SLUG = dict(zip(["全国"] + AREAS, ["all"] + SLUGS))
NINE = list(zip(AREAS, SLUGS))
NAME_EN = dict(zip(["全国"] + AREAS, ["Japan", "Hokkaido", "Tohoku", "Tokyo", "Chubu", "Hokuriku", "Kansai", "Chugoku", "Shikoku", "Kyushu"]))
WD_JA, WD_EN = "月火水木金土日", ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MON_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
HIST_MIN = 14         # 月の初めは、前の月の終わりの日を足して、少なくともこの日数を出す（build_flash.HIST_MIN と同じ）
USUAL_DAYS = 14       # 「ふだん」を取る、その前の日数
USUAL_MIN = 3         # 同じ種類の日がこれより少なければ「ふだん」を出さない
STALE = 3             # 棚の最新の日が、頁の束の最新の日よりこの日数を超えて古ければ、その市場の図を出さない
LAG_MAX = 10          # 需給実績がそろう日を、電気の値段の最新の日からこの日数までさかのぼって探す
MAJOR = 5             # 需給実績がこの数の管区でそろった最新の日を、図1の日にする
WIN = 3               # 図3の「高い時間帯」の長さ（時間）
# 色（2026-12-25 1つの色は1つの意味）: 待機の種類は市場の色、電気の値段（卸電力市場）は濃い灰
TYPE_COL = {"1-0": "#257de0", "1-1": "#257de0", "2-1": "#f47230", "2-2": "#f47230", "3-1": "#6a4ce2", "3-2": "#f2a600", "4-0": "#00b894", "j": "#4a4a4a"}


def shades(col):
    """1つの色の濃さ7段（濃いほど高い・明るさの順がそのまま段の順）。5段目がその色のまま、後の2段は黒に寄せる。"""
    v = [int(col[i:i + 2], 16) for i in (1, 3, 5)]
    mix = lambda to, t: "#%02x%02x%02x" % tuple(round(x + (to - x) * t) for x in v)  # noqa: E731
    return [mix(255, 0.90), mix(255, 0.74), mix(255, 0.54), mix(255, 0.28), col, mix(0, 0.34), mix(0, 0.64)]


# 図1の縦の目盛り（動かさない・2026-12-27）: 電気の値段 0〜60円（30分ごと。2026年6〜12月の約10万回で、越えたのは14回）／使う量と太陽光 9つの管区は 0〜6,000万kW の同じ目盛り（いちばん大きい東京で約5,650）・全国は 0〜18,000万kW（約16,300）
FIX = {"p": 60, "m": 6000, "ma": 18000}
LV_COL = {c: shades(x) for c, x in TYPE_COL.items()}
_CACHE = {}


def esc(s):
    return html.escape(str(s), quote=True)


def _d(iso):
    return datetime.date.fromisoformat(iso)


def _iso(day, n):
    return (_d(day) + datetime.timedelta(days=n)).isoformat()


def holidays(y):
    """その年の日本の祝日（法律の決まりから計算。振替休日と、祝日に挟まれた日を含む）。"""
    D = datetime.date
    mon = lambda m, n: D(y, m, 1) + datetime.timedelta(days=(7 - D(y, m, 1).weekday()) % 7 + 7 * (n - 1))  # noqa: E731
    k = y - 1980
    hs = {D(y, 1, 1), D(y, 2, 11), D(y, 2, 23), D(y, 4, 29), D(y, 5, 3), D(y, 5, 4), D(y, 5, 5), D(y, 8, 11), D(y, 11, 3), D(y, 11, 23),
          mon(1, 2), mon(7, 3), mon(9, 3), mon(10, 2),
          D(y, 3, int(20.8431 + 0.242194 * k) - k // 4), D(y, 9, int(23.2488 + 0.242194 * k) - k // 4)}
    one = datetime.timedelta(days=1)
    for h in sorted(hs):
        if h.weekday() == 6:
            x = h + one
            while x in hs:
                x += one
            hs.add(x)
    for h in sorted(hs):
        if h + 2 * one in hs and h + one not in hs and (h + one).weekday() != 6:
            hs.add(h + one)
    return hs


def is_off(iso):
    x = _d(iso)
    return x.weekday() >= 5 or x in holidays(x.year)


def day_word(iso, lang, wd=True):
    x = _d(iso)
    if lang == "ja":
        return "%d月%d日" % (x.month, x.day) + ("（%s）" % WD_JA[x.weekday()] if wd else "")
    return "%s %d" % (MON_EN[x.month - 1], x.day) + (" (%s)" % WD_EN[x.weekday()] if wd else "")


def mon_word(ym, lang):
    return "%d月" % int(ym[5:7]) if lang == "ja" else MON_EN[int(ym[5:7]) - 1]


def _med(v):
    v = sorted(v)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2.0


def _full(v, n=48):
    return isinstance(v, list) and len(v) == n and all(x is not None for x in v)


# ------------------------------------------------------------------ 棚を読む
def read_shelf(path, codes):
    """棚から、前の月の1日より後の分を読む。返り: {jl, el, jp[管区][日]=48個, ju[管区][日]=(使う量48, 太陽光48), ep[種類][管区][日]=[24個の(平均の値段, 買われた量)], ed=1日の平均}。"""
    con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=10)
    try:
        q = "select max(date) from (select date from jepx_spot where date>=? and price is not null group by date having count(*)>=480)"
        top = con.execute("select max(date) from jepx_spot").fetchone()[0]
        jl = con.execute(q, (_iso(top, -40),)).fetchone()[0] if top else None
        el = con.execute("select max(date) from eprx_block where code=? and area='全国'", (codes[0],)).fetchone()[0]
        els = dict(con.execute("select code,max(date) from eprx_block where area='全国' and date>=? group by code", (_iso(el, -40),)).fetchall()) if el else {}   # 種類ごとの最新の日（届く日が違うことがある）
        have = [x for x in (jl, el) if x]
        if not have:
            raise ValueError("棚に値段が無い")
        first = _d(min(have)).replace(day=1)
        start = (first - datetime.timedelta(days=1)).replace(day=1).isoformat()
        out = {"jl": jl, "el": el, "els": els, "start": start, "jp": {}, "ju": {}, "ep": {}, "ed": {}}
        for a, dy, k, p in con.execute("select area,date,koma,price from jepx_spot where date>=? and price is not null", (start,)):
            a = "全国" if a == "システム" else a
            if a in SLUG and 1 <= k <= 48:
                out["jp"].setdefault(a, {}).setdefault(dy, [None] * 48)[k - 1] = p
        for a, dy, k, dm, so in con.execute("select area,date,koma,demand,solar from area_jukyu where date>=?", (start,)):
            if a in SLUG and 1 <= k <= 48:
                r = out["ju"].setdefault(a, {}).setdefault(dy, ([None] * 48, [None] * 48))
                r[0][k - 1], r[1][k - 1] = dm, so
        S = {}
        for c in codes:
            for a, dy, b, n, p, w in con.execute("select area,date,blk,nblk,avg_price_res,won_mw_res from eprx_block where code=? and date>=?", (c, start)):
                if a not in SLUG:
                    continue
                hs = S.setdefault(c, {}).setdefault(a, {}).setdefault(dy, [[0.0, 0.0] for _ in range(24)])
                if p is None or not w or w <= 0 or not n:
                    continue
                for h in range(int((b - 1) * 24 // n), max(int((b - 1) * 24 // n) + 1, int(-(-b * 24 // n)))):       # まとまりが1時間より長い時期の分は、入る時間の全部に
                    if h < 24:
                        hs[h][0] += p * w
                        hs[h][1] += w
        for c, A in S.items():
            for a, D in A.items():
                for dy, hs in D.items():
                    out["ep"].setdefault(c, {}).setdefault(a, {})[dy] = [(x[0] / x[1]) if x[1] > 0 else None for x in hs]
                    t, w = sum(x[0] for x in hs), sum(x[1] for x in hs)
                    out["ed"].setdefault(c, {}).setdefault(a, {})[dy] = (t, w)
        return out
    finally:
        con.close()


def shelf(d, codes):
    """棚の数（1回の焼きで1度だけ読む）。使えない市場は None にして1行出す。返り: S か None。"""
    key = (SHELF, d["jepx"]["latest_day"], d["eprx"]["latest_day"])
    if key in _CACHE:
        return _CACHE[key]
    try:
        S = read_shelf(SHELF, codes)
    except (sqlite3.Error, OSError, ValueError, TypeError) as ex:
        print("注: 市場データの棚を読めない＝「1日と今月の動き」の段を出さない: %s" % str(ex)[:120])
        S = None
    if S:
        for k, nm, b in (("jl", "卸電力", d["jepx"]["latest_day"]), ("el", "需給調整市場", d["eprx"]["latest_day"])):
            if not S[k] or S[k] < _iso(b, -STALE):
                print("注: 棚の%sの最新の日 %s が、頁の %s より%d日を超えて古い＝その市場の図を出さない" % (nm, S[k], b, STALE))
                S[k] = None
            elif S[k] != b:
                print("注: 棚の%sの最新の日は %s（頁の束は %s）＝図には棚の日付を書く" % (nm, S[k], b))
        if not S["jl"] and not S["el"]:
            S = None
    _CACHE.clear()
    _CACHE[key] = S
    return S


# ------------------------------------------------------------------ 図1: 1日
def pick_day(S):
    """電気の値段と需給実績の両方が（MAJOR 以上の管区で）そろう最新の日。無ければ、電気の値段の最新の日（下の段は出さない）。"""
    jl = S["jl"]
    for n in range(0, LAG_MAX + 1):
        dy = _iso(jl, -n)
        if all(_full(S["jp"].get(a, {}).get(dy)) for a in SLUG) and sum(1 for a in AREAS if _ju_ok(S, a, dy)) >= MAJOR:
            return dy
    return jl


def _ju_ok(S, a, dy):
    r = S["ju"].get(a, {}).get(dy)
    return bool(r) and _full(r[0]) and _full(r[1])


def _ju_last(S, a, dy):
    ds = [x for x in S["ju"].get(a, {}) if x < dy and _ju_ok(S, a, x)]
    return max(ds) if ds else None


def usual(S, a, dy):
    """ふだん＝その前の14日のうち、同じ種類の日（平日どうし・土日祝どうし）の、同じ時刻の真ん中の値。返り: (48個 か None, 使った日数)。"""
    off = is_off(dy)
    ds = [x for x in (_iso(dy, -n) for n in range(1, USUAL_DAYS + 1)) if is_off(x) == off and _full(S["jp"].get(a, {}).get(x))]
    if len(ds) < USUAL_MIN:
        return None, len(ds)
    return [round(_med([S["jp"][a][x][k] for x in ds]), 2) for k in range(48)], len(ds)


def hm(k, lang):
    if lang == "ja":
        return "%d時" % (k // 2) + ("30分" if k % 2 else "")
    return "%d:%s" % (k // 2, "30" if k % 2 else "00")


def title1(lang, area, dy, p, u, sb, short):
    """図1の題。sb＝その日の待機の24個（None＝その日の分が棚に無い）。返り: (文, 初めに選ぶ時刻)。"""
    J = lang == "ja"
    dif = [round(p[k] - u[k], 2) for k in range(48)] if u else None
    i = max(range(48), key=lambda k: abs(dif[k])) if dif else max(range(48), key=lambda k: p[k])
    if dif and abs(dif[i]) >= 1:
        up = dif[i] > 0
        a = ("%sの電気がふだんより%.1f円%s" % (hm(i, lang), abs(dif[i]), "高く" if up else "安く")) if J else "electricity at %s cost %.1f yen/kWh %s than usual" % (hm(i, lang), abs(dif[i]), "more" if up else "less")
    elif dif:
        a = "電気の値段が1日じゅうふだんに近く" if J else "electricity stayed close to its usual price all day"
    else:
        a = ("%sの電気が1日でいちばん高く" % hm(i, lang)) if J else "electricity was dearest at %s" % hm(i, lang)
    if sb is None:
        b = "なりました" if J else ""
    else:
        v = [(x, h) for h, x in enumerate(sb) if x is not None]
        if not v:
            b = ("、待機（%s）は買われませんでした" % short) if J else ", and no standby (%s) was bought" % short
        elif max(v)[0] - min(v)[0] < 0.05:
            b = ("、待機（%s）は%sほぼ同じ値段でした" % (short, "1日じゅう" if len(v) == 24 else "買われた時間のどれも")) if J else ", and standby (%s) stayed at nearly the same price%s" % (short, "" if len(v) == 24 else " whenever it was bought")
        else:
            h = max(v, key=lambda q: (q[0], -q[1]))[1]
            b = ("、待機（%s）は%d時台がいちばん高くなりました" % (short, h)) if J else ", and standby (%s) was dearest between %d:00 and %d:00" % (short, h, h + 1)
    if J:
        return "%sの%sは、%s%s。" % (day_word(dy, lang), area, a, b), i
    return "%s, %s: %s%s." % (day_word(dy, lang), NAME_EN[area], a, b), i


def ends(pairs):
    """[(管区, 値)] の、いちばん安い所と高い所: ((管区, 値), (管区, 値)) か None。"""
    v = [(a, x) for a, x in pairs if x is not None]
    return (min(v, key=lambda q: q[1]), max(v, key=lambda q: q[1])) if v else None


def title1_all(lang, S, dy, c, short):
    """図1の題（管区を選んでいない時）: 電気の値段の差がいちばん開いた時刻と、待機の1日の平均がいちばん高い管区・安い管区。返り: (文, 初めに選ぶ時刻)。"""
    J = lang == "ja"
    nm = lambda a: a if J else NAME_EN[a]  # noqa: E731
    P = [(a, S["jp"][a][dy]) for a in AREAS if _full(S["jp"].get(a, {}).get(dy))]
    gap = [max(p[k] for _a, p in P) - min(p[k] for _a, p in P) for k in range(48)] if P else [0] * 48
    i = max(range(48), key=lambda k: (round(gap[k], 6), -k))
    if gap[i] < 0.05:
        a = "電気の値段は、どの管区もほぼ同じ" if J else "electricity cost about the same in every area"
    else:
        lo, hi = ends([(x, p[i]) for x, p in P])
        a = ("電気の値段の差は%sがいちばん大きく、%sが%.1f円、%sが%.1f円" % (hm(i, lang), nm(hi[0]), hi[1], nm(lo[0]), lo[1])) if J else \
            "electricity prices were furthest apart at %s (%s %.1f yen/kWh, %s %.1f)" % (hm(i, lang), nm(hi[0]), hi[1], nm(lo[0]), lo[1])
    b = ""
    D = S["ed"].get(c, {}) if S["el"] else {}
    if any(dy in (D.get(x) or {}) for x in AREAS):
        q = ends([(x, (lambda z: z[0] / z[1] if z and z[1] > 0 else None)((D.get(x) or {}).get(dy))) for x in AREAS])
        if not q:
            b = "待機（%s）は買われませんでした" % short if J else "no standby (%s) was bought" % short
        elif q[1][1] - q[0][1] < 0.05:
            b = "待機（%s）の1日の平均は、どの管区もほぼ同じでした" % short if J else "the day's average for standby (%s) was about the same in every area" % short
        else:
            b = ("待機（%s）の1日の平均は%sがいちばん高く、%sがいちばん安くなりました" % (short, nm(q[1][0]), nm(q[0][0]))) if J else \
                "the day's average for standby (%s) was highest in %s and lowest in %s" % (short, nm(q[1][0]), nm(q[0][0]))
    if J:
        return "%s、%s%s。" % (day_word(dy, lang), a, "でした。" + b if b else "でした"), i
    return "%s: %s%s." % (day_word(dy, lang), a, "; " + b if b else ""), i


def title2_all(lang, what, n, q, m):
    """図2の題（管区を選んでいない時）。q＝今月ここまでの平均の ends()。"""
    J = lang == "ja"
    if not q:
        return ("%sの%sは、まだ買われた待機がありません。" % (m, what)) if J else "%s, %s: no standby has been bought so far." % (what, m)
    (a, x), (b, y) = q
    sofar = ("ここまで" if n > 5 else "ここまで%d日" % n) if J else ("" if n > 5 else " (%d day%s)" % (n, "" if n == 1 else "s"))
    if y - x < 0.05:
        return ("%sの%sは、%sの平均が、どの管区も%.2f円です。" % (m, what, sofar, x)) if J else "%s: the %s average so far%s is %.2f yen in every area." % (what, m, sofar, x)
    return ("%sの%sは、%sの平均が、%sの%.2f円から%sの%.2f円までです。" % (m, what, sofar, a, x, b, y)) if J else \
        "%s: the %s average so far%s runs from %.2f yen in %s to %.2f yen in %s." % (what, m, sofar, x, NAME_EN[a], y, NAME_EN[b])


def hour_rows(H, c, xs):
    """9つの管区 × 24時間の、並べた日の平均（買われなかった時間は None）。"""
    out = []
    for a in AREAS:
        rows = [(H.get(c, {}).get(a, {}) or {}).get(x) or [None] * 24 for x in xs]
        v = [[r[h] for r in rows if r[h] is not None] for h in range(24)]
        out.append([sum(z) / len(z) if z else None for z in v])
    return out


def peaks_text(lang, what, M9):
    """9つの管区の、平均でいちばん高い1時間: 「一次調整力がいちばん高い時間は、北海道・東北が17時台、…」。"""
    J = lang == "ja"
    g, flat = {}, []
    for a, r in zip(AREAS, M9):
        v = [(x, -h) for h, x in enumerate(r) if x is not None]
        if not v:
            continue
        if max(v)[0] < min(v)[0] * 1.08:
            flat.append(a)
        else:
            g.setdefault(-max(v)[1], []).append(a)
    if not g and not flat:
        return ("%sは、買われた待機がありません。" % what) if J else "%s: no standby was bought." % what
    jn = (lambda q: "・".join(q)) if J else (lambda q: ", ".join(NAME_EN[x] for x in q))
    p = [("%sが%d時台" % (jn(v), h)) if J else "%d:00–%d:00 in %s" % (h, h + 1, jn(v)) for h, v in sorted(g.items(), key=lambda q: (-len(q[1]), q[0]))]
    f = (("%sは、どの時間もあまり変わりません" % jn(flat)) if J else "little change by hour in %s" % jn(flat)) if flat else ""
    if not p:
        return ("%sは、どの管区も、どの時間も値段があまり変わりません。" % what) if J else "%s: the price differs little by hour in every area." % what
    return ("%sがいちばん高い時間は、%sです。%s" % (what, "、".join(p), f + "。" if f else "")) if J else "%s is dearest at %s.%s" % (what, "; ".join(p), " There is " + f + "." if f else "")


def fig1(S, lang, codes, shorts):
    J = lang == "ja"
    if not S["jl"]:
        return None
    dy = pick_day(S)
    miss = [a for a in AREAS if not _ju_ok(S, a, dy)]
    out = {"day": day_word(dy, lang), "iso": dy, "a": {}, "s": {}, "t": {}}
    un = 0
    for a, s in SLUG.items():
        if a == "全国":                                # 管区を選んでいない時: 値段は9つの管区の線（数は下の管区の物）。使う量と太陽光だけ、9つの管区の合計
            r = {}
        else:
            p = S["jp"].get(a, {}).get(dy)
            if not _full(p):
                continue
            p = [round(x, 2) for x in p]
            u, n = usual(S, a, dy)
            un = max(un, n if u else 0)
            r = {"p": p, "u": u}
        if a == "全国":
            have = [x for x in AREAS if x not in miss]
            if len(have) >= MAJOR:                    # 遅れている管区があっても、届いた管区の合計を出し、除いた管区の名前を注に書く
                r["m"] = [int(round(sum(S["ju"][x][dy][0][k] for x in have) / 10.0)) for k in range(48)]
                r["o"] = [int(round(sum(S["ju"][x][dy][1][k] for x in have) / 10.0)) for k in range(48)]
            if miss:
                nm = "・".join(miss) if J else ", ".join(NAME_EN[x] for x in miss)
                if "m" in r:
                    r["n"] = ("%sを除く%dつの管区の合計です。%sの%sの分は、まだ公表が届いていません。" % (nm, len(have), nm, day_word(dy, lang, False)) if J else
                              "This is the total of %d areas, without %s. The %s figures for %s have not been published yet." % (len(have), nm, day_word(dy, lang, False), nm))
                else:
                    r["n"] = ("%sの%sの分は、まだ公表が届いていません。" % (nm, day_word(dy, lang, False)) if J else
                              "The %s figures for %s have not been published yet." % (day_word(dy, lang, False), nm))
        elif a not in miss:
            r["m"] = [int(round(x / 10.0)) for x in S["ju"][a][dy][0]]
            r["o"] = [int(round(x / 10.0)) for x in S["ju"][a][dy][1]]
        else:
            la = _ju_last(S, a, dy)
            if J:
                r["n"] = "%sの%sの分は、まだ公表が届いていません%s。" % (a, day_word(dy, lang, False), "（届いているのは%sまで）" % day_word(la, lang, False) if la else "")
            else:
                r["n"] = "The %s figures for %s have not been published yet%s." % (day_word(dy, lang, False), NAME_EN[a], " (published up to %s)" % day_word(la, lang, False) if la else "")
        out["a"][s] = r
        if a == "全国":
            for c in codes:
                t, r["i"] = title1_all(lang, S, dy, c, shorts[c])
                out["t"].setdefault(c, {})[s] = t
            continue
        for c in codes:
            sb = (S["ep"].get(c, {}).get(a, {}).get(dy)) if S["el"] else None
            t, i = title1(lang, a, dy, p, u, sb, shorts[c])
            r["i"] = i
            out["t"].setdefault(c, {})[s] = t
            if sb is not None:
                out["s"].setdefault(c, {})[s] = [None if x is None else round(x, 2) for x in sb]
    if not out["a"]:
        return None
    out["un"], out["off"] = un, is_off(dy)
    return out


# ------------------------------------------------------------------ 図2・図3: 今月の毎日と、日×時間
def month_days(last, have):
    """今月（last の月）の1日から last まで。14日に足りなければ、前の月の終わりの日を頭に足す。have＝棚に在る日。返り: (日の並び, 今月の1日の位置)。"""
    ym = last[:7]
    cur = [x for x in sorted(have) if x[:7] == ym and x <= last]
    pre = []
    n = 1
    first = ym + "-01"
    while len(cur) + len(pre) < HIST_MIN and n <= HIST_MIN:
        x = _iso(first, -n)
        if x in have:
            pre.insert(0, x)
        n += 1
    return pre + cur, len(pre)


def edges(c):
    """色の段の境（決まった数）。管区・日を替えても、同じ値段は同じ段（2026-12-27 中島さん「自動スケールだと比較できない」）。c＝待機の種類か "j"（卸電力）。"""
    return {"j": [10, 15, 20, 25, 30, 40], "3-2": [1, 3, 5, 10, 20, 50]}.get(c, [1, 2, 3, 5, 7, 9])


def lv(x, es):
    return "." if x is None else str(sum(1 for e in es if x >= e))


def title2(lang, what, days, avg, ref, m, pm):
    """図2の題。先月の平均の数は、図の点線と凡例に在る（1文に数を詰めない）。"""
    J = lang == "ja"
    if avg is None:
        return ("%sの%sは、まだ買われた待機がありません。" % (m, what)) if J else "%s, %s: no standby has been bought so far." % (what, m)
    s = "%sの%sは、%sの平均が%.2f円" % (m, what, "ここまで" if days > 5 else "ここまで%d日" % days, avg) if J else (
        "%s: the %s average so far%s is %.2f yen" % (what, m, "" if days > 5 else " (%d day%s)" % (days, "" if days == 1 else "s"), avg))
    if ref is None or ref <= 0:
        return s + ("です。" if J else ".")
    r = (avg - ref) / ref
    if abs(r) < 0.05:
        return s + ("で、%sの平均とほぼ同じです。" % pm if J else ", about the same as in %s." % pm)
    if r >= 1:
        return s + ("で、%sの平均の%.1f倍です。" % (pm, 1 + r) if J else ", %.1f times the %s average." % (1 + r, pm))
    n = int(round(abs(r) * 100))
    return s + ("で、%sの平均より%d%%%sなっています。" % (pm, n, "高く" if r > 0 else "安く") if J else ", %d%% %s than in %s." % (n, "higher" if r > 0 else "lower", pm))


def window(rows):
    """rows＝日ごとの24個。平均がいちばん高い、続いた WIN 時間。返り: (始まりの時, その日のいちばん高い時間がここに入った日数, 値の在る日数, 平均との比) か None（値の在る時間が少ない）。"""
    days = [r for r in rows if any(x is not None for x in r)]
    if not days:
        return None
    m = []
    for h in range(24):
        v = [r[h] for r in days if r[h] is not None]
        m.append(sum(v) / len(v) if len(v) * 2 >= len(rows) else None)
    if any(x is None for x in m):
        return None
    h0 = max(range(0, 25 - WIN), key=lambda h: (round(sum(m[h:h + WIN]), 6), -h))
    hit = sum(1 for r in days if max((x, -h) for h, x in enumerate(r) if x is not None)[0] in [r[h] for h in range(h0, h0 + WIN) if r[h] is not None])
    al = sum(m) / 24.0
    return h0, hit, len(days), (sum(m[h0:h0 + WIN]) / WIN / al) if al else 1.0


def _flat(v):
    """買われた時間の値段が、どれもほぼ同じか（低い方から1割の所と高い方から1割の所の差が 5% より小さい）。"""
    v = sorted(v)
    return len(v) >= 24 and v[int(0.9 * (len(v) - 1))] <= v[int(0.1 * (len(v) - 1))] * 1.05


def title3(lang, what, w, flat=False):
    J = lang == "ja"
    if flat:
        return ("%sは、買われた時間の値段が、どれもほぼ同じです。" % what) if J else "%s: whenever it was bought, the price was nearly the same." % what
    if not w:
        return ("%sは、買われた時間が少なく、高い時間帯をまだ言えません。" % what) if J else "%s: bought in too few hours to name the dear hours." % what
    h0, hit, n, r = w
    span = "%d時から%d時" % (h0, h0 + WIN) if J else "%d:00–%d:00" % (h0, h0 + WIN)
    if r < 1.08:
        return ("%sは、どの時間も値段があまり変わりません（平均でいちばん高いのは%s）。" % (what, span)) if J else "%s: the price differs little by hour (highest on average: %s)." % (what, span)
    if hit * 2 >= n:
        return ("%sは、%sに高くなる日が多くなっています（%d日のうち%d日）。" % (what, span, n, hit)) if J else "%s: %s is the dear part of most days (%d of %d days)." % (what, span, hit, n)
    return ("%sは、高い時間が日によって違い、平均すると%sがいちばん高くなっています。" % (what, span)) if J else "%s: the dear hours vary from day to day; on average the highest are %s." % (what, span)


def late_groups(S, codes):
    """取引所の分が、初めの種類（codes[0]）と違う日まで届いている種類を、日ごとにまとめる: [(日, [種類])]。全部同じ日なら []。"""
    g = {}
    for c in codes[1:]:
        x = (S.get("els") or {}).get(c)
        if S["el"] and x and x != S["el"]:
            g.setdefault(x, []).append(c)
    return sorted(g.items())


def figs_e(S, lang, codes, shorts):
    """需給調整市場の図2と図3。種類ごとに届いた日が違う日は、日ごとに別の組にする（1枚の図の終わりの日と注の日付が、いつも選んだ種類の物になる）。
    返り: 初めの種類の組。違う日の種類が在る日だけ、組に "eg"（{種類: 何番目の組か}）と "gs"（ほかの組。注 n2・n3 つき）が付く。"""
    G = late_groups(S, codes)
    if not G:
        return figs23(S, "e", lang, codes, shorts)
    other = [c for _x, cs in G for c in cs]
    E = figs23(S, "e", lang, [c for c in codes if c not in other], shorts)
    if not E:
        return None
    E["eg"], E["gs"] = {}, []
    for x, cs in G:
        F = figs23(S, "e", lang, cs, shorts, last=x)
        if F:
            n = notes(lang, None, F, None)
            F["n2"], F["n3"], F["n3a"] = n["2e"], n["3e"], n["3ae"]
            E["eg"].update({c: len(E["gs"]) for c in cs})
            E["gs"].append(F)
        else:
            E["eg"].update({c: -1 for c in cs})
    return E


def figs23(S, mk, lang, codes, shorts, last=None):
    """市場 mk（e＝需給調整市場・j＝卸電力市場）の図2と図3の数。last＝その組の最後の日（渡さなければ、棚の最新の日）。"""
    J = lang == "ja"
    last = last or (S["el"] if mk == "e" else S["jl"])
    if not last:
        return None
    if mk == "e":
        H = S["ep"]
        dav = lambda c, a, x: (lambda q: (q[0] / q[1]) if q and q[1] > 0 else None)(S["ed"].get(c, {}).get(a, {}).get(x))  # noqa: E731
        have = set(S["ep"].get(codes[0], {}).get("全国", {}))
    else:
        codes = ["j"]
        H = {"j": {a: {x: [(v[2 * h] + v[2 * h + 1]) / 2.0 for h in range(24)] for x, v in D.items() if _full(v)} for a, D in S["jp"].items()}}
        dav = lambda c, a, x: (lambda q: sum(q) / 24.0 if q else None)(H["j"].get(a, {}).get(x))  # noqa: E731
        have = set(H["j"].get("全国", {}))
    xs, m0 = month_days(last, have)
    ym = last[:7]
    pym = _iso(ym + "-01", -1)[:7]
    pdays = [x for x in sorted(have) if x[:7] == pym]
    pfull = len(pdays) == _d(_iso(ym + "-01", -1)).day                     # 前の月は、全部の日がそろう時だけ平均を書く
    out = {"x": xs, "d": [int(x[8:]) for x in xs], "w": [_d(x).weekday() for x in xs], "o": "".join("1" if is_off(x) else "0" for x in xs), "hd": "".join("1" if is_off(x) and _d(x).weekday() < 5 else "0" for x in xs), "m0": m0,
           "m": mon_word(ym, lang), "pm": mon_word(pym, lang), "last": day_word(last, lang), "v": {}, "r": {}, "g": {}, "c": {}, "k": {}, "h": {}, "t2": {}, "t3": {}, "A": {}}

    def month_avg(c, a, ds):
        if mk == "e":
            q = [S["ed"].get(c, {}).get(a, {}).get(x) for x in ds]
            t, w = sum(z[0] for z in q if z), sum(z[1] for z in q if z)
            return t / w if w > 0 else None
        v = [dav(c, a, x) for x in ds]
        v = [z for z in v if z is not None]
        return sum(v) / len(v) if v else None
    for c in codes:
        rows = {a: [H.get(c, {}).get(a, {}).get(x) or [None] * 24 for x in xs] for a in AREAS}
        es = edges(c)
        if not any(z is not None for a in AREAS for r in rows[a] for z in r):
            continue
        out["g"][c] = es
        w0 = (shorts[c] if mk == "e" else "電気の値段") if J else (shorts[c] if mk == "e" else "Electricity price")
        M9 = hour_rows(H, c, xs)
        al9 = [(z, -i, -h) for i, q in enumerate(M9) for h, z in enumerate(q) if z is not None]
        out["A"][c] = {"t2": title2_all(lang, w0, len(xs) - m0, ends([(a, month_avg(c, a, xs[m0:])) for a in AREAS]), out["m"]), "t3": peaks_text(lang, w0, M9),
                       "s": "|".join("".join(lv(z, es) for z in q) for q in M9), "k": [-max(al9)[1], -max(al9)[2]] if al9 else None}        # 管区を選んでいない時: 縦が9つの管区（値は渡さない）
        for a, s in NINE:
            what = (("%sの%s" % (a, shorts[c] if mk == "e" else "電気の値段")) if J else ("%s, %s" % (NAME_EN[a], shorts[c] if mk == "e" else "electricity price")))
            vals = [dav(c, a, x) for x in xs]
            avg = month_avg(c, a, xs[m0:])
            ref = month_avg(c, a, pdays) if pfull else None
            put = lambda k, v: out[k].setdefault(c, {}).__setitem__(s, v)  # noqa: E731
            put("v", [None if z is None else round(z, 2) for z in vals])
            put("r", None if ref is None else round(ref, 2))
            put("t2", title2(lang, what, len(xs) - m0, avg, ref, out["m"], out["pm"]))
            put("c", "|".join("".join(lv(z, es) for z in r) for r in rows[a]))        # 日の順に24字ずつ（値は渡さない）。1日ごとに | で区切る＝長い字の並びは、頁を焼く時の禁止語の検査をひどく遅くする
            al_ = [z for r in rows[a] for z in r if z is not None]
            best = None if not al_ or lv(max(al_), es) == lv(min(al_), es) else max(((z, -i, -h) for i, r in enumerate(rows[a]) for h, z in enumerate(r) if z is not None), default=None)
            put("k", [-best[1], -best[2]] if best else None)
            w = window(rows[a])
            put("h", w[0] if w and w[3] >= 1.08 and not _flat(al_) else -1)
            put("t3", title3(lang, what, w, _flat(al_)))
    return out if out["v"] else None


# ------------------------------------------------------------------ 頁の部品
def words(lang, F1, E, Jx):
    J = lang == "ja"
    w = {
        "p": "電気の値段（円/kWh）" if J else "Electricity price (yen/kWh)", "u": "ふだん" if J else "Usual", "up": "ふだんより高い" if J else "Above usual", "dn": "ふだんより安い" if J else "Below usual",
        "s": "待機の値段・1時間ごとの平均（円/kW・30分）" if J else "Standby price, hourly average (yen/kW·30 min)", "m": "電気を使う量と、太陽光の発電（万kW）" if J else "Electricity use and solar output (GW)",
        "bp": "電気の値段" if J else "Electricity", "bd": "ふだんとの差" if J else "Against usual", "bs": "待機の値段" if J else "Standby", "bm": "電気を使う量" if J else "Electricity use", "bo": "太陽光の発電" if J else "Solar output",
        "hi": "高い" if J else "more", "lo": "安い" if J else "less", "eq": "同じ" if J else "same", "nb": "買われた待機なし" if J else "Not bought", "ny": "まだ公表なし" if J else "Not published yet",
        "nd": "この日の待機の値段は、まだありません" if J else "No standby prices for this day yet",
        "as": "時刻を選ぶ（左右の矢印キーで30分ずつ）" if J else "Choose a time (left and right arrow keys, 30 minutes each)",
        "a2": "日を選ぶ（左右の矢印キーで1日ずつ）" if J else "Choose a day (left and right arrow keys)", "a3": "日と時間を選ぶ（矢印キーで動かします）" if J else "Choose a day and hour (arrow keys)",
        "wk": "平日" if J else "Weekday", "of": "土日・祝日" if J else "Weekend or holiday", "av": "の平均" if J else " average", "no": "買われた待機のない時間" if J else "No standby bought",
        "w3": "平均でいちばん高い3時間" if J else "Highest 3 hours on average", "un": "未満" if J else "under ", "ov": "以上" if J else " or more", "wd": list(WD_JA) if J else WD_EN, "mo": [] if J else MON_EN, "na": "まだそろっていません" if J else "Not all areas are in yet",
        "h9": "高い管区" if J else "highest", "l9": "安い管区" if J else "lowest", "o9": "ほかの管区" if J else "Other areas", "s9": "9つの管区の合計" if J else "nine areas together", "a9": "管区と時間を選ぶ（矢印キーで動かします）" if J else "Choose an area and hour (arrow keys)",
        "k9": "いちばん高い管区と、いちばん安い管区" if J else "The highest and the lowest area",
    }
    return w


def notes(lang, F1, E, Jx):
    """図ごとの、短い読み方（日付を必ず書く）。"""
    J = lang == "ja"
    n = {}
    if F1:
        kind = ("土日・祝日" if F1["off"] else "平日") if J else ("weekends and holidays" if F1["off"] else "weekdays")
        if J:
            n["1"] = "%sの分です。値段と、電気を使う量の両方が公表された、いちばん新しい日を出しています。" % F1["day"] + (
                "「ふだん」は、その前の%d日のうち%sの%d日で、同じ時刻の値段の真ん中を取った値です。" % (USUAL_DAYS, kind, F1["un"]) if F1["un"] else "") + "1万kW は、平均的な家およそ2万2,000軒が、ならして使う電気の大きさです（環境省の統計から当社が計算）。"
        else:
            n["1"] = "%s: the latest day for which both prices and electricity use have been published. " % F1["day"] + (
                "“Usual” is the middle price at the same time of day on the %d %s in the 14 days before. " % (F1["un"], kind) if F1["un"] else "") + "1 GW is roughly the electricity 2.2 million average homes in Japan use, spread evenly over the year (our calculation from Ministry of the Environment statistics)."
        n["1a"] = ("%sの分です。値段と、電気を使う量の両方が公表された、いちばん新しい日を出しています。色の付いた2本が、1日の平均でいちばん高い管区と、いちばん安い管区です。管区を選ぶと、ふだんの値段との差も出ます。" % F1["day"]) if J else \
            "%s: the latest day for which both prices and electricity use have been published. The two coloured lines are the areas with the highest and lowest average for the day. Choose an area to see how it compares with its usual price." % F1["day"]
    for k, F in (("e", E), ("j", Jx)):
        if not F:
            continue
        pre = ""
        if F["m0"]:
            pre = ("月の初めなので、%sの終わりの%d日も並べています。" % (F["pm"], F["m0"])) if J else "It is early in the month, so the last %d days of %s are shown too. " % (F["m0"], F["pm"])
        if J:
            n["2" + k] = "%sの分まで%s。%s1日の平均です。" % (F["last"], "（速報値）" if k == "e" else "", pre)
            n["3" + k] = "%sの分まで%s。%s縦が日、横が時間で、色が濃いほど高い時間です。色の分け方は、どの管区も同じです。" % (F["last"], "（速報値）" if k == "e" else "", pre)
            n["3a" + k] = "%sまでの%d日の平均です%s。縦が管区、横が時間で、色が濃いほど高い時間です。管区を選ぶと、その管区の日ごとの表に替わります。" % (F["last"], len(F["x"]), "（速報値）" if k == "e" else "")
        else:
            n["2" + k] = "Up to %s%s. %sDaily averages." % (F["last"], " (preliminary)" if k == "e" else "", pre)
            n["3" + k] = "Up to %s%s. %sEach row is a day and each column an hour; darker means dearer. The colour steps are the same for every area." % (F["last"], " (preliminary)" if k == "e" else "", pre)
            n["3a" + k] = "Average of the %d days up to %s%s. Each row is an area and each column an hour; darker means dearer. Choose an area to see it day by day." % (len(F["x"]), F["last"], " (preliminary)" if k == "e" else "")
    return n


def how(lang):
    J = lang == "ja"
    if J:
        return ("待機の値段は、買われた量が多い時ほど重く数えた平均です。電気の値段は、30分ごとの値段の単純な平均です。管区を選んでいない時は、値段は9つの管区の線を並べ、使う量と太陽光は9つの管区の合計を出します（公表が遅れている管区がある日は、届いた管区だけの合計で、図の下に除いた管区を書きます）。"
                "日と時間の図の「高い3時間」は、並べた日の平均がいちばん高い、続いた3時間です。題のかっこの中は、その日のいちばん高い時間が、この3時間に入った日の数です。色の境は、全部の管区の値段から、きりのよい数で決めています。過去の値段で、先の値段を約束する物ではありません。"
                "出典: %s（速報値）・日本卸電力取引所（JEPX）「スポット市場 取引結果」・各一般送配電事業者「エリア需給実績」。当社集計。" % eprx_credit.credit("ja"))
    return ("Standby prices are averages weighted by the volume bought. Electricity prices are simple averages of the half-hourly prices. With no area chosen, prices are drawn as nine area lines, and use and solar are the sum of the nine areas (when an area is late, the sum of the areas that are in, with the missing area named under the chart). "
            "In the day-by-hour chart, the marked hours are the three consecutive hours with the highest average over the days shown; the count in the title is the number of days whose dearest hour fell in them. Colour steps are round numbers set from the prices of all areas. Past prices are not a promise of future prices. "
            "Sources: %s (preliminary); Japan Electric Power Exchange (JEPX), spot market trading results; each general transmission and distribution operator, area supply and demand results. Aggregated by ScienceX." % eprx_credit.credit("en"))


def build(d, lang, codes, shorts):
    """段の数字（JSON にする物）。1枚も作れなければ None。図ごとに分けて作り、1枚の失敗でほかを落とさない。"""
    S = shelf(d, codes)
    if not S:
        return None
    got = {}
    for k, fn in (("f1", lambda: fig1(S, lang, codes, shorts)), ("e", lambda: figs_e(S, lang, codes, shorts)), ("j", lambda: figs23(S, "j", lang, codes, shorts))):
        try:
            got[k] = fn()
        except Exception as ex:  # noqa: BLE001
            print("注: 「1日と今月の動き」の図（%s）を作れなかった＝その図だけ抜く: %s" % (k, str(ex)[:150]))
            got[k] = None
    if not any(got.values()):
        return None
    return dict(got, ar=[[s, a if lang == "ja" else NAME_EN[a]] for a, s in NINE], ja=1 if lang == "ja" else 0, short=shorts, w=words(lang, got["f1"], got["e"], got["j"]), n=notes(lang, got["f1"], got["e"], got["j"]), col=LV_COL, tc=TYPE_COL,
                fx={"e": {c: flash_top.TOP.get(c, flash_top.TOP["e"])[0] for c in codes}, "j": flash_top.TOP["j"][0], **FIX})


def section(d, lang, codes, shorts):
    """段の HTML（見出しから台本まで）。作れない日は空。題は、9つの管区・一次調整力（ボタンの初めの形）を焼いておき、台本が選んだ物に替える。"""
    M = build(d, lang, codes, shorts)
    if not M:
        return ""
    J = lang == "ja"
    c0 = "1-0" if "1-0" in codes else codes[0]
    f1, e = M["f1"], M["e"]
    t = {"1": ((f1 or {}).get("t", {}).get(c0) or {}).get("all", ""), "2": ((e or {}).get("A", {}).get(c0) or {}).get("t2", ""), "3": ((e or {}).get("A", {}).get(c0) or {}).get("t3", "")}
    nt = {"1": M["n"].get("1a", ""), "2": M["n"].get("2e", ""), "3": M["n"].get("3ae", "")}
    fig = lambda k, inner: '<figure class="mg mg%s" id="mid-f%s"%s><figcaption class="mt" id="mid-t%s">%s</figcaption>%s<div class="ml" id="mid-l%s"></div><p class="mn" id="mid-n%s">%s</p></figure>' % (  # noqa: E731
        k, k, "" if t[k] else " hidden", k, esc(t[k]), inner, k, k, esc(nt[k]))
    js = json.dumps(M, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    js = js.replace('],"', '],\n"').replace('},"', '},\n"')      # 空白の無い長い並びは、頁の検査（build_flash の safety）を何倍も遅くする
    return "\n".join([
        '<h3 id="mid">%s</h3>' % esc("1日と今月の動きを、図で見る" if J else "One day and this month, in charts"),
        '<div class="fl-mid" id="fl-mid">',
        '<p class="mh">%s</p>' % esc("市場・待機の種類・管区を替えると、ここの図も替わります。図に触れると、その時刻やその日の数字が出ます。" if J else
                                      "Change the market, type of standby or area and these charts change too. Point at a chart to read the figures for that time or day."),
        fig("1", '<div class="mw"><div class="mc" id="mid-c1" tabindex="0"></div><div class="mx" id="mid-x1"></div></div><p class="mq" id="mid-q1" hidden></p>'),
        '<div class="m2">',
        fig("2", '<div class="mc" id="mid-c2" tabindex="0"></div><p class="mo" id="mid-x2"></p>'),
        fig("3", '<div class="mc" id="mid-c3" tabindex="0"></div><p class="mo" id="mid-x3" aria-live="polite"></p>'),
        '</div>',
        '<noscript><p class="md-note">%s</p></noscript>' % esc("この図は、ページの中のプログラム（JavaScript）が描きます。" if J else "These charts are drawn by a script on the page."),
        '</div>',
        '<details class="fl-kd"><summary>%s</summary><p>%s</p></details>' % (esc("数の出し方と出典" if J else "How the numbers are made, and sources"), esc(how(lang))),
        '<script type="application/json" id="fl-mid-data">%s</script>' % js,
        '<script>%s</script>' % (js_groups(JS) if (e or {}).get("eg") else JS).strip()])


def hours(d, lang, codes, shorts):
    """「1日のどの時間が高いか」の図: 待機の種類ごとの小さな表（縦＝9つの管区・横＝24時間・色が濃いほど高い）と1文。棚が無ければ None。返り: {"html", "fact", "note"}。値は渡さず色の段だけ（O01-21）。"""
    S = shelf(d, codes)
    E = figs_e(S, lang, codes, shorts) if S and S["el"] else None
    if not E:
        return None
    J = lang == "ja"
    G = {c: (E if c not in (E.get("eg") or {}) else E["gs"][E["eg"][c]] if E["eg"][c] >= 0 else None) for c in codes}
    o, L, CW, RH, T, yl = [], (44 if J else 58), 9.6, 13, 4, {}
    for c in codes:
        F = G[c]
        if not F or c not in F["A"]:
            continue
        rows, es, cols, P = F["A"][c]["s"].split("|"), F["g"][c], LV_COL[c], {}
        t, dots = [], ""
        for i, q in enumerate(rows):
            t.append('<text x="%d" y="%.1f" text-anchor="end">%s</text>' % (L - 5, T + RH * i + 9.8, esc(AREAS[i] if J else NAME_EN[AREAS[i]])))
            for h, z in enumerate(q):
                if z == ".":
                    dots += '<circle cx="%.1f" cy="%.1f" r="1.1"/>' % (L + CW * (h + .5), T + RH * (i + .5))
                else:
                    P.setdefault(int(z), []).append("M%.1f %dh%.1fv%dh-%.1fz" % (L + CW * h, T + RH * i, CW - .8, RH - 1, CW - .8))
        yb = T + RH * 9
        for h in (0, 6, 12, 18, 24):
            t.append('<text x="%.1f" y="%d" text-anchor="%s">%s</text>' % (L + CW * h, yb + 12, "start" if h == 0 else "end" if h == 24 else "middle", ("%d時" % h) if J else "%d:00" % h))
        y2, sw = yb + 20, 24 * CW / 7
        for k in range(7):
            t.append('<rect x="%.1f" y="%d" width="%.1f" height="7" fill="%s" stroke="#C9CDD3" stroke-width=".5"/>' % (L + sw * k, y2, sw, cols[k]))
            if k:
                t.append('<text x="%.1f" y="%d" text-anchor="middle">%s</text>' % (L + sw * k, y2 + 18, ("%d円" % es[k - 1]) if J else "%d" % es[k - 1]))
        yl[c] = F["A"][c]["t3"]
        o.append('<div class="fl-hc" data-c="%s"><p style="color:%s">%s</p><svg viewBox="0 0 %d %d" role="img" aria-label="%s" font-size="10.5" fill="#3B4556">%s<g fill="#9AA4B2">%s</g>%s</svg></div>' % (
            c, flash_top.COL[c][1], esc(shorts[c]), L + int(24 * CW) + 4, y2 + 22, esc(F["A"][c]["t3"]), "".join('<path fill="%s" d="%s"/>' % (cols[k], "".join(v)) for k, v in sorted(P.items())), dots, "".join(t)))
    if not o:
        return None
    F = G[next(c for c in codes if c in yl)]
    return {"html": '<div class="fl-hrs">%s</div>' % "".join(o), "fact": ("" if J else " ").join(yl[c] for c in ("1-0", "3-2") if c in yl), "note":
            ("%sまでの%d日の平均です（速報値）。点は、買われた待機のない時間です。色の境の数は、図の下に書いています（円・1kW を30分）。" % (F["last"], len(F["x"]))) if J else
            "Average of the %d days up to %s (preliminary). A dot means no standby was bought in that hour. The colour steps are marked under each chart (yen per kW per 30 min)." % (len(F["x"]), F["last"])}


HOURS_CSS = """
.fl-hrs{display:grid;grid-template-columns:repeat(auto-fill,minmax(245px,1fr));gap:12px 18px;margin:8px 0 6px}
.fl-hrs p{margin:0 0 2px;font-size:.9rem;font-weight:800;line-height:1.4}
.fl-hrs svg{display:block;width:100%;height:auto}
.fl-hrs svg text{font-family:"Noto Sans JP","Hiragino Sans",sans-serif}
"""


def js_groups(js):
    """種類ごとに届いた日が違う日だけ、選んだ種類の組を描くように台本に差し込む（そろった日の台本は1字も変えない）。"""
    for a, b in (("var F=cur.mk==='e'?M.e:M.j,c=", "var F=cur.mk==='e'?(cur.code in M.e.eg?M.e.gs[M.e.eg[cur.code]]:M.e):M.j,c="),
                 ("id('mid-n2').textContent=M.n['2'+cur.mk]||'';", "id('mid-n2').textContent=q.F.n2||M.n['2'+cur.mk]||'';"),
                 ("id('mid-n3').textContent=M.n['3'+cur.mk]||'';", "id('mid-n3').textContent=q.F.n3||M.n['3'+cur.mk]||'';"),
                 ("var key=cur.mk;if(at.k2!==key)", "var key=cur.mk+q.F.last;if(at.k2!==key)"),
                 ("var key=cur.mk+q.c+cur.area;", "var key=cur.mk+q.c+cur.area+q.F.last;")):
        if js.count(a) != 1:
            raise ValueError("台本に差し込む所が見つからない（%s）" % a[:40])
        js = js.replace(a, b)
    return js


CSS = """
.fl-mid{margin:4px 0 4px}
.fl-mid .mg{margin:0 0 16px;padding:12px 14px 10px;background:#fff;border:1px solid var(--border);border-radius:12px;min-width:0}
.fl-mid .mg[hidden],.fl-mid .mq[hidden]{display:none}
.fl-mid .mt{font-size:1rem;font-weight:800;color:var(--navy);line-height:1.6;margin:0 0 8px;text-align:left}
.fl-mid .mw{display:grid;grid-template-columns:minmax(0,1fr) 204px;gap:14px;align-items:start}
.fl-mid .m2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px;align-items:stretch}
.fl-mid .mh{font-size:.88rem;color:var(--text-2);margin:0 0 8px;line-height:1.6}
.fl-mid .mc{min-width:0;touch-action:pan-y;cursor:crosshair;border-radius:6px;-webkit-user-select:none;user-select:none}
.fl-mid .mc:focus-visible{outline:3px solid #1F2A48;outline-offset:3px}
.fl-mid .mc svg{display:block;width:100%;height:auto}
.fl-mid .mc svg text{font-family:"Noto Sans JP","Hiragino Sans",sans-serif}
.fl-mid .mx{background:#F5F8FC;border:1px solid #D6DEEA;border-radius:10px;padding:9px 12px;font-size:.84rem;line-height:1.45;color:var(--text-2)}
.fl-mid .mx .h{font-size:1.05rem;font-weight:800;color:var(--navy);font-variant-numeric:tabular-nums;margin:0 0 4px}
.fl-mid .mx .r{padding:4px 0;border-top:1px solid #E1E7F0}
.fl-mid .mx .r span{display:block;font-size:.76rem}
.fl-mid .mx .r b{color:var(--navy);font-size:.95rem;font-variant-numeric:tabular-nums}
.fl-mid .mq{margin:6px 0 0;padding:10px 12px;border:1px dashed #9AA4B2;border-radius:8px;background:#F8F9FB;font-size:.84rem;line-height:1.6;color:#3B4556}
.fl-mid .mo{margin:6px 0 0;font-size:.88rem;font-weight:700;color:var(--navy);line-height:1.5;min-height:1.5em;font-variant-numeric:tabular-nums}
.fl-mid .ml{display:flex;flex-wrap:wrap;gap:3px 14px;margin:6px 0 0;font-size:.78rem;color:var(--text-2);line-height:1.5}
.fl-mid .ml span{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.fl-mid .ml i{flex:none;display:inline-block;width:14px;height:11px;border-radius:2px}
.fl-mid .ml .lv{gap:3px 0}
.fl-mid .mn{margin:4px 0 0;font-size:.78rem;color:var(--text-2);line-height:1.6}
@media (max-width:979px){.fl-mid .m2{grid-template-columns:minmax(0,1fr);gap:0}}
@media (max-width:700px){.fl-mid .mg{padding:10px 9px 9px}.fl-mid .mw{grid-template-columns:minmax(0,1fr);gap:6px}
.fl-mid .mx{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px 10px;padding:8px 10px}.fl-mid .mx .h{grid-column:1/-1;margin:0}.fl-mid .mx .r{border-top:0;padding:0}.fl-mid .mx .r b{font-size:.84rem}}
"""

JS = r"""
(function(){
  var box=document.getElementById('fl-mid-data'),R=document.getElementById('fl-mid');if(!box||!R)return;var M;try{M=JSON.parse(box.textContent);}catch(e){return;}
  var W=M.w,JA=!!M.ja,NS='http://www.w3.org/2000/svg',cur=null,at={},hd=[null,null];
  // 色: 電気の値段＝濃い灰・待機＝その種類の色（tc）・使う量＝青灰・太陽光＝茶・選んだ所の印＝紺
  var C={p:'#4a4a4a',n:'#1F2A48',u:'#7D8694',up:'#EBC9CC',dn:'#D9DEE6',m:'#7A8AA8',o:'#DCC5AF',ol:'#94602F',g:'#E6E9EF',t:'#4A5568'};
  function tc(k){return M.tc[k]||C.n;}
  function mix(c,to,t){return '#'+[1,3,5].map(function(i){var v=parseInt(c.substr(i,2),16);return ('0'+Math.round(v+(to-v)*t).toString(16)).slice(-2);}).join('');}
  function dcol(F,i){return F.o.charAt(i)!=='1'?C.t:(F.w[i]===5&&F.hd.charAt(i)!=='1')?'#1D4ED8':'#C81E1E';}      // 日付の字: 土曜＝青・日曜と祝日＝赤
  function id(s){return document.getElementById(s);}
  function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
  function tx(p,x,y,s,o){o=o||{};var t=el('text',{x:x,y:y,'font-size':o.fs||11,fill:o.fill||C.t,'text-anchor':o.a||'middle','font-weight':o.fw||400},p);t.textContent=s;return t;}
  function f2(v){return v.toFixed(2);}
  function ok(v){return typeof v==='number';}
  function cm(v){return String(v).replace(/\B(?=(\d{3})+$)/g,',');}
  function pw(v){return JA?cm(v)+'万kW':(v/100).toFixed(v<1000?2:1)+' GW';}
  function yn(v,u){return f2(v)+(JA?'円':' yen')+(u||'');}
  function hhmm(k){return Math.floor(k/2)+':'+(k%2?'30':'00');}
  function hr(h){return JA?h+'時台':h+':00–'+(h+1)+':00';}
  function tk(v){return v>=1000?cm(Math.round(v)):String(+v.toFixed(2));}
  function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');}
  function sw(st){return '<i style="'+st+'"></i>';}
  function svg(h,w,ht){h.innerHTML='';var s=el('svg',{viewBox:'0 0 '+w+' '+ht,'aria-hidden':'true',focusable:'false'},h);return s;}
  function wid(h){return Math.max(260,Math.round(h.clientWidth||320));}
  function line(P){return P.map(function(q,i){return (i?'L':'M')+q[0].toFixed(1)+' '+q[1].toFixed(1);}).join('');}
  function dayw(F,i){return (JA?(F.x[i].slice(5,7)*1)+'月'+F.d[i]+'日（'+W.wd[F.w[i]]+'）':W.mo[F.x[i].slice(5,7)-1]+' '+F.d[i]+' ('+W.wd[F.w[i]]+')');}

  // 図1: 1日を、同じ時間の目盛りで縦に3段
  var g1=null;
  function f1(){var F=M.f1,A=F&&F.a[cur.area],all9=cur.area==='all',fig=id('mid-f1'),h=id('mid-c1');fig.hidden=!A;if(!A)return;
    id('mid-t1').textContent=(F.t[cur.code]||{})[cur.area]||'';id('mid-n1').textContent=M.n[all9?'1a':'1']||'';
    var sb=(F.s[cur.code]||{})[cur.area]||null,S9=all9?nine(function(s){return (F.s[cur.code]||{})[s];}):null,P9=all9?nine(function(s){return (F.a[s]||{}).p;}):null,w=wid(h),n=w<520,LM=n?34:44,RM=8,pwid=w-LM-RM,P1=n?130:158,P2=n?74:88,P3=n?92:108,cap=20,gap=10,hasM=!!A.m,y1=cap,y2=y1+P1+gap+cap,y3=y2+P2+gap+cap,bot=hasM?y3+P3:y2+P2,H=bot+22,s=svg(h,w,H),k,i;
    function X(t){return LM+t/24*pwid;}
    function KX(k){return X(k/2+0.25);}
    function pan(y,ht,top,t){tx(s,2,y-7,t,{a:'start',fs:n?11:12,fw:700,fill:C.n});[0,0.5,1].forEach(function(r){var yy=y+ht-ht*r;el('line',{x1:LM,x2:w-RM,y1:yy,y2:yy,stroke:r?C.g:'#9AA4B2','stroke-width':1},s);tx(s,LM-5,yy+(r===1?8:r?4:0),tk(top*r),{a:'end',fs:10});});
      for(var q=3;q<24;q+=3)if(!n||q%6===0)el('line',{x1:X(q),x2:X(q),y1:y,y2:y+ht,stroke:C.g,'stroke-width':1},s);}
    // 上: 電気の値段と、ふだん
    var u=A.u,top=M.fx.p;function Y(v){return y1+P1-Math.min(v,top)/top*P1;}
    pan(y1,P1,top,W.p);
    if(u){var pts=[],a,b,r;for(k=0;k<48;k++){pts.push([KX(k),A.p[k],u[k]]);if(k<47){a=A.p[k]-u[k];b=A.p[k+1]-u[k+1];if(a*b<0){r=a/(a-b);pts.push([KX(k)+r*(KX(k+1)-KX(k)),u[k]+r*(u[k+1]-u[k]),u[k]+r*(u[k+1]-u[k])]);}}}
      [['dn',Math.min],['up',Math.max]].forEach(function(z){var fw=pts.map(function(q){return [q[0],Y(z[1](q[1],q[2]))];}),bk=pts.map(function(q){return [q[0],Y(q[2])];}).reverse();el('path',{d:line(fw)+'L'+line(bk).slice(1)+'Z',fill:C[z[0]]},s);});
      el('path',{d:line(u.map(function(v,k){return [KX(k),Y(v)];})),fill:'none',stroke:C.u,'stroke-width':1.5,'stroke-dasharray':'5 3'},s);}
    if(all9)nl(s,P9,KX,Y,C.p,y1,y1+P1);
    else el('path',{d:line(A.p.map(function(v,k){return [KX(k),Y(v)];})),fill:'none',stroke:C.p,'stroke-width':2.2,'stroke-linejoin':'round'},s);
    // 中: 待機の値段（1時間ごとの平均）
    var bars=[],t2=1;if(sb||(S9&&S9.a.length)){t2=M.fx.e[cur.code]||10;}
    pan(y2,P2,t2,(n?M.short[cur.code]+(JA?'（待機）の値段・円/kW・30分':' standby, yen/kW·30 min'):W.s+(JA?'｜':' | ')+M.short[cur.code]));
    if(S9&&S9.a.length)nl(s,S9,function(i){return X(i+0.5);},function(v){return y2+P2-Math.min(1,v/t2)*P2;},tc(cur.code),y2,y2+P2);
    else if(sb){for(i=0;i<24;i++){if(!ok(sb[i])){el('circle',{cx:X(i+0.5),cy:y2+P2-4,r:1.6,fill:'#9AA4B2'},s);bars.push(null);continue;}var bh=Math.max(1.5,Math.min(1,sb[i]/t2)*P2),bw=Math.min(24,pwid/24-2);bars.push(el('path',{d:rb(X(i+0.5)-bw/2,y2+P2-bh,bw,bh),fill:mix(tc(cur.code),255,.42)},s));}}
    else tx(s,LM+pwid/2,y2+P2/2+4,W.nd,{fs:12});
    // 下: 電気を使う量と、太陽光の発電
    var t3=1,q1=id('mid-q1');q1.hidden=!A.n;q1.textContent=!A.n?'':(JA?'電気を使う量と太陽光の発電: ':'Electricity use and solar output: ')+(A.n||'');
    if(hasM){t3=cur.area==='all'?M.fx.ma:M.fx.m;var Y3=function(v){return y3+P3-v/t3*P3;};
      tx(s,2,y3-7,W.m+(all9?(JA?'｜':' | ')+W.s9:''),{a:'start',fs:n?11:12,fw:700,fill:C.n});[0,0.5,1].forEach(function(r){var yy=y3+P3-P3*r;el('line',{x1:LM,x2:w-RM,y1:yy,y2:yy,stroke:r?C.g:'#9AA4B2','stroke-width':1},s);tx(s,LM-5,yy+(r===1?8:r?4:0),JA?tk(t3*r):String(+(t3*r/100).toFixed(1)),{a:'end',fs:10});});
      for(k=3;k<24;k+=3)if(!n||k%6===0)el('line',{x1:X(k),x2:X(k),y1:y3,y2:y3+P3,stroke:C.g,'stroke-width':1},s);
      var so=A.o.map(function(v,k){return [KX(k),Y3(v)];});el('path',{d:'M'+KX(0).toFixed(1)+' '+(y3+P3)+'L'+line(so).slice(1)+'L'+KX(47).toFixed(1)+' '+(y3+P3)+'Z',fill:C.o},s);
      el('path',{d:line(so),fill:'none',stroke:C.ol,'stroke-width':1.3},s);el('path',{d:line(A.m.map(function(v,k){return [KX(k),Y3(v)];})),fill:'none',stroke:C.m,'stroke-width':2.2,'stroke-linejoin':'round'},s);}
    for(k=0;k<=24;k+=n?6:3)tx(s,X(k),bot+15,JA?k+'時':k+':00',{fs:10.5,a:k===0?'start':k===24?'end':'middle'});
    var vl=el('path',{fill:'none',stroke:C.n,'stroke-width':1.5},s),c1=all9?null:el('circle',{r:4.5,fill:C.p,stroke:'#fff','stroke-width':2},s),c3=hasM?el('circle',{r:4.5,fill:C.m,stroke:'#fff','stroke-width':2},s):null;
    var key='1'+cur.area;if(at.k1!==key){at.k1=key;at.i1=A.i;}
    function show(){var i=at.i1,x=KX(i),hh=Math.floor(i/2),o=[],d;vl.setAttribute('d',[[y1,P1],[y2,P2]].concat(hasM?[[y3,P3]]:[]).map(function(q){return 'M'+x.toFixed(1)+' '+q[0]+'v'+q[1];}).join(''));if(c1){c1.setAttribute('cx',x);c1.setAttribute('cy',Y(A.p[i]));}if(c3){c3.setAttribute('cx',x);c3.setAttribute('cy',Y3(A.m[i]));}
      bars.forEach(function(b,k){if(b)b.setAttribute('fill',k===hh?tc(cur.code):mix(tc(cur.code),255,.42));});
      function row(a,b){o.push([a,b]);}
      function two(t,Q,k,un,no){var e=hl(Q,k);if(!e){row(t,no);return;}row(t+(JA?'・':', ')+W.h9,e[1][1]+' '+yn(e[1][0],un));if(e[0][0]!==e[1][0])row(t+(JA?'・':', ')+W.l9,e[0][1]+' '+yn(e[0][0],un));}
      if(all9)two(W.bp,P9,i,'/kWh',W.ny);else row(W.bp,yn(A.p[i],JA?'/kWh':'/kWh'));if(u){d=Math.round((A.p[i]-u[i])*100)/100;row(W.bd,Math.abs(d)<0.005?W.eq:yn(Math.abs(d))+(JA?' ':' ')+(d>0?W.hi:W.lo));}
      if(all9)two(W.bs+(JA?'（'+hh+'時台）':' ('+hr(hh)+')'),S9,hh,'',S9.a.length?W.nb:W.ny);else row(W.bs+(JA?'（'+hh+'時台）':' ('+hr(hh)+')'),sb?(ok(sb[hh])?yn(sb[hh]):W.nb):W.ny);var ny=cur.area==='all'?W.na:W.ny;row(W.bm,hasM?pw(A.m[i]):ny);row(W.bo,hasM?pw(A.o[i]):ny);
      var t=hhmm(i)+(JA?'〜':'–')+hhmm(i+1);id('mid-x1').innerHTML='<p class="h">'+t+'</p>'+o.map(function(q){return '<div class="r"><span>'+esc(q[0])+'</span><b>'+esc(q[1])+'</b></div>';}).join('');
      sl(h,W.as,0,47,i,t+' '+o.map(function(q){return q[0]+' '+q[1];}).join(JA?'、':', '));}
    g1={show:show,n:48,pick:function(x){return Math.max(0,Math.min(47,Math.floor((x*w-LM)/pwid*48)));}};show();
    id('mid-l1').innerHTML=(all9?'<span>'+sw('height:0;border-top:3px solid '+C.p)+W.bp+(JA?'・':' · ')+W.k9+'</span><span>'+sw('height:0;border-top:3px solid '+tc(cur.code))+W.bs+(JA?'・':' · ')+W.k9+'</span><span>'+sw('height:0;border-top:2px solid #A9B0BD')+W.o9+'</span>'+(hasM?'<span>'+sw('height:0;border-top:3px solid '+C.m)+W.bm+'</span><span>'+sw('background:'+C.o+';border-top:2px solid '+C.ol)+W.bo+'</span>':''):'')||'<span>'+sw('height:0;border-top:3px solid '+C.p)+W.bp+'</span>'+(u?'<span>'+sw('width:22px;height:0;border-radius:0;border-top:2px dashed '+C.u)+W.u+'</span><span>'+sw('background:'+C.up)+W.up+'</span><span>'+sw('background:'+C.dn)+W.dn+'</span>':'')+'<span>'+sw('background:'+mix(tc(cur.code),255,.42))+W.bs+'</span>'+(hasM?'<span>'+sw('height:0;border-top:3px solid '+C.m)+W.bm+'</span><span>'+sw('background:'+C.o+';border-top:2px solid '+C.ol)+W.bo+'</span>':'');}
  // 9つの管区（管区を選んでいない時）: いちばん高い管区と安い管区（並べた値の平均で決める。lastOnly＝最後の値で）だけ色を付け、ほかは灰色の細い線
  function nine(get,lastOnly){var a=M.ar.map(function(q){return [q[0],q[1],get(q[0])];}).filter(function(q){return q[2]&&q[2].some(ok);}),hi=null,lo=null;
    a.forEach(function(q){var v=q[2].filter(ok),m=lastOnly?q[2][q[2].length-1]:v.reduce(function(x,y){return x+y;},0)/v.length;if(!ok(m))return;q.m=m;if(!hi||m>hi.m)hi=q;if(!lo||m<lo.m)lo=q;});return {a:a,hi:hi,lo:lo};}
  function hl(Q,k){var a=null,b=null;Q.a.forEach(function(q){var v=q[2][k];if(!ok(v))return;if(!a||v<a[0])a=[v,q[1]];if(!b||v>b[0])b=[v,q[1]];});return a?[a,b]:null;}
  function nl(s,Q,X,Y,c,y0,y1){var two=Q.hi&&Q.lo&&Q.hi!==Q.lo,at_=function(q){return two&&(q===Q.hi||q===Q.lo);};
    Q.a.slice().sort(function(a,b){return (at_(a)?1:0)-(at_(b)?1:0);}).forEach(function(q){var d='',pen=false;q[2].forEach(function(v,i){if(!ok(v)){pen=false;return;}d+=(pen?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1)+(pen?'':'h.1');pen=true;});el('path',{d:d,fill:'none',stroke:at_(q)?c:'#A9B0BD','stroke-width':at_(q)?2.2:1.1,'stroke-linejoin':'round','stroke-linecap':'round','data-s':q[0]},s);});
    if(!two)return;var z=function(q){for(var i=q[2].length-1;i>=0;i--)if(ok(q[2][i]))return [X(i),Y(q[2][i])];},a=z(Q.hi),b=z(Q.lo),ya=Math.max(y0+10,a[1]-5),yb=Math.min(y1-3,b[1]+13);if(yb-ya<12){ya=Math.max(y0+10,ya-6);yb=ya+13;}
    [[a,ya,Q.hi[1]],[b,yb,Q.lo[1]]].forEach(function(q){var t=tx(s,q[0][0],q[1],q[2],{a:'end',fs:11,fw:800,fill:mix(c,0,.35)});t.setAttribute('stroke','#fff');t.setAttribute('stroke-width','3.5');t.setAttribute('paint-order','stroke');});}
  function rb(x,y,w,h){var r=Math.min(3,w/2,h);return 'M'+x.toFixed(1)+' '+(y+h).toFixed(1)+'v'+(-(h-r)).toFixed(1)+'q0 '+(-r)+' '+r+' '+(-r)+'h'+(w-2*r).toFixed(1)+'q'+r+' 0 '+r+' '+r+'v'+(h-r).toFixed(1)+'z';}
  function sl(h,lab,a,b,v,t){h.setAttribute('role','slider');h.setAttribute('aria-label',lab);h.setAttribute('aria-valuemin',a);h.setAttribute('aria-valuemax',b);h.setAttribute('aria-valuenow',v);h.setAttribute('aria-valuetext',t);}

  function src(){var F=cur.mk==='e'?M.e:M.j,c=cur.mk==='e'?cur.code:'j';if(cur.area==='all')return F&&F.A[c]?{F:F,c:c,all:1,v:F.x.map(function(){return null;}),r:null,t2:F.A[c].t2,t3:F.A[c].t3,s:F.A[c].s,g:F.g[c],k:F.A[c].k,h:-1}:null;return F&&F.v[c]&&F.v[c][cur.area]?{F:F,c:c,v:F.v[c][cur.area],r:F.r[c][cur.area],t2:F.t2[c][cur.area],t3:F.t3[c][cur.area],s:F.c[c][cur.area],g:F.g[c],k:F.k[c][cur.area],h:F.h[c][cur.area]}:null;}
  function unit(){return cur.mk==='e'?(JA?'円/kW・30分':'yen/kW·30 min'):(JA?'円/kWh':'yen/kWh');}
  function divide(s,F,x,y0,y1,L){if(!F.m0)return;el('line',{x1:x,x2:x,y1:y0,y2:y1,stroke:'#7D8694','stroke-width':1},s);}
  // 図2: 今月の毎日の値段と、先月の平均
  var g2=null;
  function f2_(){var q=src(),fig=id('mid-f2'),h=id('mid-c2');fig.hidden=!q;if(!q)return;id('mid-t2').textContent=q.t2;id('mid-n2').textContent=M.n['2'+cur.mk]||'';
    var F=q.F,v=q.v,N=v.length,w=wid(h),n=w<430,LM=n?30:38,RM=n?6:8,P=window.innerWidth>=980?Math.max(230,Math.min(390,N*14+30)):n?170:250,y0=22,H=y0+P+(F.m0?34:20),pwid=w-LM-RM,sl_=pwid/N,top=cur.mk==='e'?(M.fx.e[cur.code]||10):M.fx.j,s=svg(h,w,H),dc=tc(cur.mk==='e'?cur.code:'j'),of=mix(dc,255,.55),i;
    function Y(z){return y0+P-z/top*P;}function X(i){return LM+(i+0.5)*sl_;}
    tx(s,2,11,unit(),{a:'start',fs:10.5});
    [0,0.5,1].forEach(function(r){el('line',{x1:LM,x2:w-RM,y1:Y(top*r),y2:Y(top*r),stroke:r?C.g:'#9AA4B2','stroke-width':1},s);tx(s,LM-5,Y(top*r)+4,tk(top*r),{a:'end',fs:10});});
    var Q9=q.all?nine(function(k){return F.v[q.c][k];},true):null;if(Q9)nl(s,Q9,X,function(z){return Y(Math.min(z,top));},dc,y0,y0+P);
    var bw=Math.max(3,Math.min(24,sl_-2)),B=q.all?[]:v.map(function(z,i){if(!ok(z)){el('circle',{cx:X(i),cy:y0+P-4,r:1.6,fill:'#9AA4B2'},s);return null;}var bh=Math.max(1.5,z/top*P);return el('path',{d:rb(X(i)-bw/2,y0+P-bh,bw,bh),fill:F.o.charAt(i)==='1'?of:dc},s);});
    if(ok(q.r)){el('line',{x1:LM,x2:w-RM,y1:Y(q.r),y2:Y(q.r),stroke:'#fff','stroke-width':3,opacity:.6},s);el('line',{x1:LM,x2:w-RM,y1:Y(q.r),y2:Y(q.r),stroke:'#222B3A','stroke-width':1.8,'stroke-dasharray':'6 4'},s);}
    var st=sl_>=17?1:sl_>=9?2:5;for(i=0;i<N;i++)if((F.m0?i<F.m0?i%st===0:(F.d[i]-1)%st===0:(F.d[i]-1)%st===0))tx(s,X(i),y0+P+14,F.d[i],{fs:10,fill:dcol(F,i)});
    if(F.m0){var dx=LM+F.m0*sl_;divide(s,F,dx,y0-4,y0+P+30);tx(s,dx-5,y0+P+29,F.pm,{a:'end',fs:10.5,fw:700});tx(s,dx+5,y0+P+29,F.m,{a:'start',fs:10.5,fw:700});}
    var mk=el('path',{fill:'none',stroke:C.n,'stroke-width':2},s),lb=tx(s,0,0,'',{fs:11.5,fw:800,fill:C.n});lb.setAttribute('stroke','#fff');lb.setAttribute('stroke-width','4');lb.setAttribute('paint-order','stroke');
    var key=cur.mk;if(at.k2!==key){at.k2=key;at.i2=N-1;}
    function show(){var i=at.i2,z=v[i],e9,t9;if(q.all){e9=hl(Q9,i);mk.setAttribute('d','M'+X(i).toFixed(1)+' '+y0+'V'+(y0+P));t9=dayw(F,i)+' '+(e9?W.h9+' '+e9[1][1]+' '+yn(e9[1][0])+(JA?'・':' · ')+W.l9+' '+e9[0][1]+' '+yn(e9[0][0]):W.nb)+(F.o.charAt(i)==='1'?(JA?'・':' · ')+W.of:'');id('mid-x2').textContent=t9;sl(h,W.a2,0,N-1,i,t9);return;}
      var y=ok(z)?Y(z):y0+P-8;mk.setAttribute('d','M'+(X(i)-bw/2-1.5)+' '+(y0+P)+'V'+(y-1.5)+'H'+(X(i)+bw/2+1.5)+'V'+(y0+P)+'Z');lb.textContent=ok(z)?f2(z):'';var tw=17;lb.setAttribute('x',Math.max(LM+tw,Math.min(w-RM-tw,X(i))));lb.setAttribute('y',y-6);
      var t=dayw(F,i)+' '+(ok(z)?yn(z):W.nb)+(F.o.charAt(i)==='1'?(JA?'・':' · ')+W.of:'');id('mid-x2').textContent=t;sl(h,W.a2,0,N-1,i,t);}
    g2={show:show,n:N,pick:function(x){return Math.max(0,Math.min(N-1,Math.floor((x*w-LM)/sl_)));}};show();
    if(q.all)id('mid-l2').innerHTML='<span>'+sw('height:0;border-top:3px solid '+dc)+W.k9+'</span><span>'+sw('height:0;border-top:2px solid #A9B0BD')+W.o9+'</span>';
    else id('mid-l2').innerHTML='<span>'+sw('background:'+dc)+W.wk+'</span><span>'+sw('background:'+of)+W.of+'</span>'+(ok(q.r)?'<span>'+sw('width:22px;height:0;border-radius:0;border-top:2px dashed #222B3A')+F.pm+W.av+' '+yn(q.r)+'</span>':'');}

  // 図3: 日×時間の色の表（段だけを持つ）
  var g3=null;
  function rg(g,l){var a=l>0?g[l-1]:null,b=l<g.length?g[l]:null;return JA?(a===null?b+'円'+W.un:b===null?a+'円'+W.ov:a+'〜'+b+'円'):(a===null?W.un+b+' yen':b===null?a+' yen'+W.ov:a+'–'+b+' yen');}
  function f3(){var q=src(),fig=id('mid-f3'),h=id('mid-c3');fig.hidden=!q;if(!q)return;id('mid-t3').textContent=q.t3;id('mid-n3').textContent=M.n['3'+cur.mk]||'';if(q.all)id('mid-n3').textContent=q.F.n3a||M.n['3a'+cur.mk]||'';
    var F=q.F,N=q.all?M.ar.length:F.x.length,w=wid(h),n=w<430,LM=q.all?(JA?44:58):n?34:44,RM=4,ch=q.all?24:n?14:Math.max(13,Math.min(18,Math.floor(300/N))),y0=26,cw=(w-LM-RM)/24,H=y0+N*ch+20,s=svg(h,w,H),i,k,l,D={},L=q.g.length,c;
    for(i=0;i<N;i++){for(k=0;k<24;k++){c=q.s.charAt(i*25+k);if(c==='.'){el('circle',{cx:LM+(k+0.5)*cw,cy:y0+(i+0.5)*ch,r:1.3,fill:'#9AA4B2'},s);continue;}D[c]=(D[c]||'')+'M'+(LM+k*cw).toFixed(1)+' '+(y0+i*ch)+'h'+(cw-1).toFixed(1)+'v'+(ch-1)+'h'+(-(cw-1)).toFixed(1)+'z';}
      if(q.all)tx(s,LM-5,y0+(i+0.5)*ch+4,M.ar[i][1],{a:'end',fs:11});else tx(s,LM-5,y0+(i+0.5)*ch+3.8,F.d[i]+' '+W.wd[F.w[i]].slice(0,n?2:3),{a:'end',fs:n?9:9.5,fw:F.o.charAt(i)==='1'?800:400,fill:dcol(F,i)});}
    for(l=0;l<=L;l++)if(D[l])el('path',{d:D[l],fill:col(l,L)},s);
    if(F.m0&&!q.all)el('line',{x1:2,x2:w-RM,y1:y0+F.m0*ch-0.5,y2:y0+F.m0*ch-0.5,stroke:C.n,'stroke-width':1.5},s);
    if(q.h>=0){var xa=LM+q.h*cw,xb=LM+(q.h+3)*cw-1;el('path',{d:'M'+xa+' '+(y0-3)+'v-5H'+xb+'v5',fill:'none',stroke:C.n,'stroke-width':2},s);var tw=JA?66:78;tx(s,Math.max(LM+tw,Math.min(w-RM-tw,(xa+xb)/2)),y0-12,W.w3,{fs:10.5,fw:700,fill:C.n});}
    for(k=0;k<=24;k+=n?6:3)tx(s,LM+k*cw,H-5,JA?k+'時':k+':00',{fs:10.5,a:k===24?'end':k===0?'start':'middle'});
    var mk=el('rect',{width:cw+1,height:ch+1,fill:'none',style:'filter:drop-shadow(0 0 1px #fff) drop-shadow(0 0 1px #fff)',stroke:C.n,'stroke-width':2.2},s);
    var key=cur.mk+q.c+cur.area;if(at.k3!==key){at.k3=key;at.i3=q.k?q.k.slice():[N-1,17];}
    function show(){var a=at.i3,c=q.s.charAt(a[0]*25+a[1]);mk.setAttribute('x',LM+a[1]*cw-1);mk.setAttribute('y',y0+a[0]*ch-1);
      var top=q.k&&q.k[0]===a[0]&&q.k[1]===a[1];id('mid-x3').textContent=(q.all?M.ar[a[0]][1]:dayw(F,a[0]))+' '+hr(a[1])+(JA?'は ':': ')+(c==='.'?W.nb:rg(q.g,+c))+(top?(JA?'（いちばん高い時間）':' (the dearest hour)'):'');}
    g3={show:show,n:N,pick2:function(x,y){return [Math.max(0,Math.min(N-1,Math.floor((y*H-y0)/ch))),Math.max(0,Math.min(23,Math.floor((x*w-LM)/cw)))];}};
    h.setAttribute('role','group');h.setAttribute('aria-label',q.all?W.a9:W.a3);show();
    var lg='';for(l=0;l<=L;l++)lg+='<span>'+sw('background:'+col(l,L)+';border:1px solid #B7BDC7')+esc(rg(q.g,l))+'</span>';
    if(q.s.indexOf('.')>=0)lg+='<span>'+sw('width:5px;height:5px;border-radius:3px;background:#9AA4B2')+W.no+'</span>';id('mid-l3').innerHTML=lg;}
  function col(l,L){var K=M.col[cur.mk==='e'?cur.code:'j'];return K[L>=K.length-1?l:Math.round(l*(K.length-1)/L)];}

  function pos(h,ev){var r=h.querySelector('svg').getBoundingClientRect();return [(ev.clientX-r.left)/r.width,(ev.clientY-r.top)/r.height];}
  function wire(i,fn,key){var h=id('mid-c'+i),dn=false;function go(ev){if(!h.querySelector('svg'))return;try{fn(pos(h,ev));}catch(e){}}
    h.addEventListener('pointermove',function(ev){if(ev.pointerType==='mouse'||dn)go(ev);});h.addEventListener('pointerdown',function(ev){dn=true;go(ev);});['pointerup','pointercancel','pointerleave'].forEach(function(e){h.addEventListener(e,function(){dn=false;});});
    h.addEventListener('keydown',function(ev){if(key(ev.key))ev.preventDefault();});}
  function step(G,f,n,big){return function(k){var g=G();if(!g)return false;var v=at[f],m=g.n-1;if(k==='ArrowRight'||k==='ArrowUp')v++;else if(k==='ArrowLeft'||k==='ArrowDown')v--;else if(k==='PageUp')v+=big;else if(k==='PageDown')v-=big;else if(k==='Home')v=0;else if(k==='End')v=m;else return false;at[f]=Math.max(0,Math.min(m,v));g.show();return true;};}
  wire(1,function(p){if(g1){at.i1=g1.pick(p[0]);g1.show();}},step(function(){return g1;},'i1',48,4));
  wire(2,function(p){if(g2){at.i2=g2.pick(p[0]);g2.show();}},step(function(){return g2;},'i2',31,7));
  wire(3,function(p){if(g3){at.i3=g3.pick2(p[0],p[1]);g3.show();}},function(k){if(!g3)return false;var a=at.i3.slice();if(k==='ArrowRight')a[1]++;else if(k==='ArrowLeft')a[1]--;else if(k==='ArrowDown')a[0]++;else if(k==='ArrowUp')a[0]--;else return false;a[0]=Math.max(0,Math.min(g3.n-1,a[0]));a[1]=Math.max(0,Math.min(23,a[1]));at.i3=a;g3.show();return true;});
  function draw(){if(!cur)return;[f1,f2_,f3].forEach(function(f){try{f();}catch(e){if(window.console)console.error(e);}});draw.w=R.clientWidth;}
  window.flMid=function(c){cur={mk:c.mk,code:c.code,area:c.area};draw();};
  var rt=0;window.addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){if(R.clientWidth!==draw.w)draw();},200);});
})();
"""
