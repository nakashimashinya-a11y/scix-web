#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「蓄電所の市場ノート 速報」（/research/flash・/en/research/flash・毎日更新）を焼く。

2026-11-23 中島（対話画面）「市場レポートの考え方整理。毎日最新データを落として速報。毎月１日に先月のデータを落として月報。
今色々あってわかりにくい。JEPXと需給調整のレポートを分ける必要ないよね。」「メニュー多いのは良くない。シンプルに。速報で毎日の最新データ。
毎月１日の前月最新データがいい。」＝市場の頁は2本だけ: 速報（この頁・毎日）と月の号（/research/<YYYY-MM>・毎月1日・build_reports.py）。

読むもの（リポジトリには置かない）: ~/.openclaw/workspace/state/market_flash/latest.json（bin/market_flash.py が毎朝、公表データを取り直して数える。
  数字と日付だけ。文はここで決まった型にはめる＝LLM を使わない）。SCIX_FLASH_JSON で替えられる。
2026-11-24 中島（対話画面）「グラフにしてくれないと読まない。先週じゃなくて、当月の動きを１日から全部出して。月報と同じく、需給調整が先頭だよね。
月報と全く違うフォーマットにして何が楽しい。」＝頁の型を月号と同じにする: 節の並びは 今月の動き3つ → ①需給調整市場（EPRX）→ ②卸電気（JEPX）→ 表、
図は月号と同じ描き方（作業域の bin/market_flash_figs.py が描く SVG・11枚）、中身は当月1日からの日ごとと今月ここまで。週ごとの表は頁に出さない。

生成するもの（全文を書き直す。手で直さない）:
  research/flash/index.html, en/research/flash/index.html   頁（頭に「何月何日のデータまで」・今月の動き3つ・図11枚・今月ここまで／最新の1日／前月〔全日〕の表・日ごとの表）
  research/flash/<名前>.svg, en/research/flash/<名前>.svg     図（速報の数字と同じ置き場の figs/{ja,en}/ から写す。数字と一緒に作られた物だけ＝入力の figs.ok）
  research/flash/latest.json                              速報の要点（データの日付・今月の動きの文・週の印）。bin/press_release.py の速報の本が読む
  research/flash/jepx-daily.csv, en/research/flash/jepx-daily.csv   卸電気の日ごとの平均と4時間の値差（今月と前月・10エリア）
  sitemap.xml                                           /research/flash と /en/research/flash の行（hreflang・lastmod＝データを取り直した日）
古いデータを新しく見せない: 入力の最新の受渡日が、いま焼いてある頁（research/flash/latest.json）より古ければ何も書かない（前の版のまま＝日付も前のまま）。
需給調整市場の数字は頁の表の集計だけ（日ごとの CSV は出さない＝build_report_data.py と同じ扱い）。

使い方:
    python3 scripts/build_flash.py            # 書き換えて差分を報告（入力が無い・読めない＝rc 2・何も書かない）
    python3 scripts/build_flash.py --check    # 書き換えずに、ずれているかだけ（ずれていれば 1）
毎朝の同期（scripts/sync_projects_json.sh）が月の号の後に呼ぶ。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import datetime
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_reports as brp  # noqa: E402  head・CSS・禁止の語・発行者を共用する
import build_market_data as bmd  # noqa: E402

BASE = bmd.BASE
SRC = os.environ.get("SCIX_FLASH_JSON", os.path.join(os.path.expanduser("~"), ".openclaw", "workspace", "state", "market_flash", "latest.json"))
FIG_SRC = os.path.join(os.path.dirname(SRC), "figs")     # <言葉>/<名前>.svg（数字と同じ回に bin/market_flash.py が描く）
FIG_NAMES = ["e1", "e2", "e3", "e4", "e5", "e6", "j1", "j2", "j3", "j4", "j5"]   # 頁に出す順＝図1〜図11（需給調整市場が先）
FOUR = ["北海道", "東京", "関西", "九州"]               # 図の線に出す4エリア（月号と同じ）
SPREAD_BIG = 10.0                                       # 4時間の値差がこの円/kWh 以上の日を数える（月号と同じ）
PATH, PATH_EN = "/research/flash", "/en/research/flash"
FIRST = "2026-11-23"      # 頁を作った日（JSON-LD の datePublished。dateModified はデータを取り直した日）
# 題・説明・頁の中のマーケットの入口の新しい版（日本語）を出し始める日。同じ頁を14日以内に2度変えない決まり（O16-37）のため、
# 住所を /research へ移した 2026-11-25 の14日後から＝その日以降の最初の取り直しで切り替わる（構造化データは頁を変えた日に数えないので、すぐ出す）。
HEAD_V2_FROM = "2026-12-09"
MARKET = "https://dealroom.scix.co.jp"
NAME, NAME_EN = "蓄電所の市場ノート 速報", "Battery Storage Market Notes: Daily Flash"
AREAS = ["システム", "北海道", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州"]
AREA_JA = {"システム": "システム（全国）"}
AREA_EN = {"システム": "System (Japan)", "北海道": "Hokkaido", "東北": "Tohoku", "東京": "Tokyo", "中部": "Chubu", "北陸": "Hokuriku", "関西": "Kansai",
           "中国": "Chugoku", "四国": "Shikoku", "九州": "Kyushu"}
# 一次の2つの商品（2026-11-29）: 取引所の CSV の商品区分は 1-0＝「一次調整力」・1-1＝「一次オフライン」で、1-1 の募集・応札・落札は 1-0 を上回らない
#   ＝1-0 はオフライン枠の分を含む一次の全体、1-1 はその内数（足すと二重に数える）。前は 1-0 を「オンライン」と呼んでいた（取り違え）
PROD_JA = {"1-0": "一次調整力", "1-1": "一次調整力（オフライン枠）", "2-1": "二次調整力①", "2-2": "二次調整力②",
           "3-1": "三次調整力①", "3-2": "三次調整力②", "4-0": "複合商品"}
PROD_EN = {"1-0": "Primary reserve", "1-1": "Primary reserve (offline category)", "2-1": "Secondary reserve 1", "2-2": "Secondary reserve 2",
           "3-1": "Tertiary reserve 1", "3-2": "Tertiary reserve 2", "4-0": "Composite product"}
PRIMARY_NOTE = {"ja": "「一次調整力」はオフライン枠の分を含む一次調整力の全体で、「一次調整力（オフライン枠）」はその内数です（2つを足すと二重に数えます）。",
                "en": "“Primary reserve” is the whole product, including the offline category; “Primary reserve (offline category)” is part of that total (adding the two counts it twice)."}
WD_JA = "月火水木金土日"
MONTHS_EN = brp.MONTHS_EN
JEPX_URL = "https://www.jepx.jp/electricpower/market-data/spot/"
EPRX_URL = "https://www.eprx.or.jp/information/results.php"

CSS = """
.fl-asof{display:inline-flex;flex-direction:column;gap:4px;margin:14px 0 6px;padding:14px 18px;border:2px solid #138A62;border-radius:14px;background:#fff;max-width:860px}
.fl-asof .h{font-size:.8rem;font-weight:800;color:#0F7A52;letter-spacing:.04em}
.fl-asof b{font-size:clamp(1.05rem,2.6vw,1.35rem);color:var(--navy);line-height:1.5}
.fl-asof span{font-size:.84rem;color:var(--text-2)}
.fl-kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:18px 0 6px;max-width:960px}
.fl-kpi div{background:#fff;border:1px solid var(--border);border-top:5px solid #138A62;border-radius:14px;padding:12px 14px}
.fl-kpi b{display:block;font-size:clamp(1.4rem,3vw,1.9rem);font-weight:900;color:var(--navy);line-height:1.2;font-variant-numeric:tabular-nums}
.fl-kpi b small{font-size:.78rem;font-weight:700;color:var(--text-2);margin-left:3px}
.fl-kpi span{display:block;font-size:.8rem;font-weight:700;color:var(--text-2);margin-top:6px;line-height:1.5}
.fl-kpi i{display:block;font-style:normal;font-size:.78rem;color:var(--text-3);margin-top:2px}
.fl-two{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 0}
.fl-two a{display:inline-block}
.rp-body p,.rp-body li{overflow-wrap:anywhere}
.fl-pair{font-size:1.02rem;line-height:1.8;color:var(--navy);margin:6px 0 4px}.fl-pair b{color:#0F7A52}
#eprx .rp-body,#jepx .rp-body,#daily .rp-body,#asof .rp-body{max-width:1120px}#eprx .rp-table,#jepx .rp-table,#daily .rp-table,#asof .rp-table{max-width:1120px}
.fl-scroll{display:none;font-size:.8rem;color:var(--text-3);margin:6px 0 -6px}
@media(max-width:900px){.fl-scroll{display:block}}
.fl-mk{max-width:1100px;margin:28px 0 0;padding:20px 24px;background:#F3F6FD;border:1.5px solid #D2DCF2;border-radius:18px;display:flex;flex-wrap:wrap;align-items:center;gap:12px 24px}
.fl-mk p{flex:1 1 320px;margin:0}
"""


# ------------------------------------------------------------------ 小道具
def esc(s):
    return brp.esc(str(s))


def f(x, nd=2, unit=""):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return "%.*f%s" % (nd, x, unit)


def d_ja(iso, wd=False):
    d = datetime.date.fromisoformat(iso)
    s = "%d年%d月%d日" % (d.year, d.month, d.day)
    return s + ("（%s）" % WD_JA[d.weekday()]) if wd else s


def md_ja(iso):
    d = datetime.date.fromisoformat(iso)
    return "%d月%d日" % (d.month, d.day)


def d_en(iso):
    d = datetime.date.fromisoformat(iso)
    return "%s %d, %d" % (MONTHS_EN[d.month - 1], d.day, d.year)


def md_en(iso):
    d = datetime.date.fromisoformat(iso)
    return "%s %d" % (MONTHS_EN[d.month - 1][:3], d.day)


def mon_ja(ym):
    return "%d年%d月" % (int(ym[:4]), int(ym[5:]))


def mon_en(ym):
    return "%s %d" % (MONTHS_EN[int(ym[5:]) - 1], int(ym[:4]))


def issue_data_month(key):
    """月号の号の名前 → 中身の月（2026年11月号から、号の名前は発行する月・中身は前月＝bin/monthly_report.py の NAMING_FROM）。"""
    if key >= "2026-11":
        y, m = int(key[:4]), int(key[5:])
        return "%04d-%02d" % (y - (m == 1), 12 if m == 1 else m - 1)
    return key


def week_ja(w):
    a, b = datetime.date.fromisoformat(w["start"]), datetime.date.fromisoformat(w["end"])
    return "%d月%d日（月）〜%s%d日（日）" % (a.month, a.day, "" if a.month == b.month else "%d月" % b.month, b.day)


def week_en(w):
    return "%s–%s" % (md_en(w["start"]), md_en(w["end"]))


def table(head, rows, num_from=1):
    numre = re.compile(r"^[-−—\d,.%]+$")
    return ('<div class="rp-table"><table><thead><tr>' + "".join('<th scope="col">%s</th>' % esc(c) for c in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join('<%s%s>%s</%s>' % ("th scope=\"row\"" if j == 0 else "td", ' class="rp-n"' if j >= num_from and numre.match(c) else "", esc(c), "th" if j == 0 else "td")
                              for j, c in enumerate(r)) + "</tr>" for r in rows)
            + "</tbody></table></div>")


# ------------------------------------------------------------------ 入力の検査
def load(path=SRC):
    try:
        d = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, "速報の数字（%s）を読めない: %s" % (path, e)
    if d.get("schema") not in (1, 2):                 # 2＝見通しの節（outlook）がある形（bin/market_flash.py の旗の後ろ）
        return None, "速報の数字の形（schema）が違う: %r" % d.get("schema")
    j, e = d.get("jepx") or {}, d.get("eprx") or {}
    if not (j.get("ok") and e.get("ok")):
        return None, "卸電気か需給調整市場の数字が欠けている"
    for k in (j.get("latest_day"), e.get("latest_day"), d.get("made_on")):
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", k or ""):
            return None, "日付の形が違う: %r" % k
    if [a for a in AREAS if a not in j["mtd"]["areas"]] or len(e["mtd"]["rows"]) != 7:
        return None, "エリアか商品の数が違う"
    for rows in (e["mtd"]["rows"], (e.get("day") or {}).get("rows") or []):
        if [r.get("code") for r in rows] != list(PROD_EN):
            return None, "需給調整市場の商品の並びが違う"
    if [a for a in AREAS if a not in ((j.get("day") or {}).get("areas") or {})]:
        return None, "卸電気の最新の1日のエリアが足りない"
    if not e.get("daily") or len(e["daily"]) != e["mtd"]["days"] or not e.get("detail"):
        return None, "需給調整市場の当月1日からの日ごとの数字が無い"
    g = d.get("figs") or {}
    if not (g.get("ok") and g.get("format") == "svg" and all(n in (g.get("names") or []) for n in FIG_NAMES)):
        return None, "図が数字と一緒に作られていない（figs）"
    if g.get("for") != {"jepx_day": j["latest_day"], "eprx_day": e["latest_day"]}:
        return None, "図の日付が数字の日付と違う（figs.for）"
    if "outlook" in d and not outlook_of(d):          # 見通しが ok でない・今日の物でない・形が欠けた＝見通しの節なしで焼く（頁ごと止めない）
        d["outlook"] = None
    return d, ""


def load_figs(d, src=None):
    """図の SVG（日本語・英語）。返り: ({(言葉, 名前): 中身}, 訳)。1枚でも無い・SVG でない・数字と別の日に描いた図＝訳つきで空。"""
    src = src or FIG_SRC
    out = {}
    try:
        made = json.load(open(os.path.join(src, "made_for.json"), encoding="utf-8"))
    except (OSError, ValueError) as ex:
        return {}, "図の日付の控えを読めない（%s）: %s" % (src, ex)
    if made != {"jepx_day": d["jepx"]["latest_day"], "eprx_day": d["eprx"]["latest_day"]}:
        return {}, "図（%s）が数字と別の日の物（図 %s・数字 %s／%s）" % (src, made, d["jepx"]["latest_day"], d["eprx"]["latest_day"])
    for lang in ("ja", "en"):
        for n in FIG_NAMES:
            p = os.path.join(src, lang, n + ".svg")
            try:
                b = open(p, "rb").read()
            except OSError as ex:
                return {}, "図を読めない（%s）: %s" % (p, ex)
            if b"<svg" not in b[:600] or b"</svg>" not in b[-200:]:
                return {}, "図が SVG でない（%s）" % p
            out[(lang, n)] = b
    if outlook_of(d):                                 # 見通しの図: 数字の側が両方の言葉で描けた物だけ（figs.outlook）。欠けた図はその段を出さない（頁ごと止めない）
        for n in ((d.get("figs") or {}).get("outlook") or []):
            got = {}
            for lang in ("ja", "en"):
                try:
                    b = open(os.path.join(src, lang, n + ".svg"), "rb").read()
                except OSError:
                    break
                if b"<svg" in b[:600] and b"</svg>" in b[-200:]:
                    got[(lang, n)] = b
            if len(got) == 2 and (n in OFIG_NAMES or n in LFIG_NAMES):
                out.update(got)
    return out, ""


def svg_dims(b):
    """SVG の viewBox → img の width・height（読み込みの前に場所を確保＝CLS を出さない）。読めなければ空。"""
    m = re.search(rb'viewBox="0 0 ([\d.]+) ([\d.]+)"', b[:800])
    return ' width="%d" height="%d"' % (round(float(m.group(1)) * 2), round(float(m.group(2)) * 2)) if m else ""


def lastmod_of(text, path, day):
    mt = re.search(r"<url><loc>" + re.escape(BASE + path) + r"</loc>.*?<lastmod>([0-9-]{10})</lastmod>", text)
    return max(day, mt.group(1)) if mt else day


# ------------------------------------------------------------------ 文（決まった型・数字は入力のまま）
def _span(m):
    return datetime.date.fromisoformat(m["from"]), datetime.date.fromisoformat(m["to"])


def per_ja(m, year=False):
    """期間（受渡日）: 11月1日〜23日。year=True は 2026年11月1日〜23日。"""
    a, b = _span(m)
    s = "%d月%d日" % (a.month, a.day) + ("" if a == b else "〜%s%d日" % ("" if a.month == b.month else "%d月" % b.month, b.day))
    return ("%d年" % a.year if year else "") + s


def per_en(m, year=False):
    """Nov 1–23。year=True は Nov 1–23, 2026。"""
    a, b = _span(m)
    s = md_en(m["from"]) if a == b else "%s–%s" % (md_en(m["from"]), b.day if a.month == b.month else md_en(m["to"]))
    return s + (", %d" % b.year if year else "")


def week_of(d):
    """最新の、7日そろった月曜〜日曜の週（bin/press_release.py が速報の本を出す週を決める印に使う）。頁には出さない。"""
    ws = d.get("weeks") or []
    return ws[0] if ws else None


def month_moves(d, lang):
    """今月の動き3つ（当月1日〜最新の受渡日・前月の全日との比べ）。需給調整市場が先。"""
    j, e = d["jepx"], d["eprx"]
    er = {r["code"]: r for r in e["mtd"]["rows"]}
    pr = {r["code"]: r for r in ((e.get("prev") or {}).get("rows") or [])}
    ja, pa = j["mtd"]["areas"], (j.get("prev") or {}).get("areas") or {}
    epm, jpm = (e.get("prev") or {}).get("month") or "", (j.get("prev") or {}).get("month") or ""
    full = lambda r: bool(r) and r.get("ratio") is not None and r.get("price") is not None  # noqa: E731  前月の値がそろっている時だけ前月の句を出す
    p10, p32 = full(pr.get("1-0")), (pr.get("3-2") or {}).get("price") is not None
    pok = all((pa.get(a) or {}).get(k) is not None for a, k in (("システム", "avg"), ("東京", "s4"), ("九州", "s4")))
    many = j["mtd"]["days"] > 1
    out = []
    if lang == "ja":
        s = "需給調整市場（EPRX）では、%sの一次調整力（オフライン枠の分を含む全体）の応札倍率は%s、平均落札価格は%s円/kW・30分でした（速報値）。" % (
            per_ja(e["mtd"]), f(er["1-0"]["ratio"], 1, "%"), f(er["1-0"]["price"]))
        if p10 and epm:
            s += "前月（%s・全日）は%s、%s円でした。" % (mon_ja(epm), f(pr["1-0"]["ratio"], 1, "%"), f(pr["1-0"]["price"]))
        out.append(s)
        out.append("三次調整力②の平均落札価格は%s円/kW・30分でした" % f(er["3-2"]["price"]) + ("（前月は%s円）。" % f(pr["3-2"]["price"]) if p32 else "。"))
        s = "卸電気（JEPX）では、%sのシステムプライス（全国）の平均は%s円/kWh、4時間の値差%sは東京で%s円、九州で%s円でした" % (
            per_ja(j["mtd"]), f(ja["システム"]["avg"]), "（日ごとの差の平均）" if many else "", f(ja["東京"]["s4"]), f(ja["九州"]["s4"]))
        out.append(s + ("（前月（%s・全日）は%s円、%s円、%s円）。" % (mon_ja(jpm), f(pa["システム"]["avg"]), f(pa["東京"]["s4"]), f(pa["九州"]["s4"])) if pok and jpm else "。"))
    else:
        s = "In the EPRX balancing market, primary reserve (the whole product, including the offline category) had a bid ratio of %s and an average winning price of %s yen/kW per 30 min for %s (preliminary)." % (
            f(er["1-0"]["ratio"], 1, "%"), f(er["1-0"]["price"]), per_en(e["mtd"]))
        if p10 and epm:
            s += " Last month (%s, all days): %s and %s yen." % (mon_en(epm), f(pr["1-0"]["ratio"], 1, "%"), f(pr["1-0"]["price"]))
        out.append(s)
        out.append("Tertiary reserve 2 had an average winning price of %s yen/kW per 30 min" % f(er["3-2"]["price"]) + (" (last month: %s yen)." % f(pr["3-2"]["price"]) if p32 else "."))
        s = "On JEPX, the system price averaged %s yen/kWh for %s; the 4-hour spread%s was %s yen in Tokyo and %s yen in Kyushu" % (
            f(ja["システム"]["avg"]), per_en(j["mtd"]), " (average of daily spreads)" if many else "", f(ja["東京"]["s4"]), f(ja["九州"]["s4"]))
        out.append(s + (" (last month, %s, all days: %s, %s and %s yen)." % (mon_en(jpm), f(pa["システム"]["avg"]), f(pa["東京"]["s4"]), f(pa["九州"]["s4"])) if pok and jpm else "."))
    return out


# ------------------------------------------------------------------ 頁
def kpis(d, lang):
    """頭の数字（需給調整市場が先）。"""
    j, e = d["jepx"], d["eprx"]
    er = {r["code"]: r for r in e["mtd"]["rows"]}
    pr = {r["code"]: r for r in ((e.get("prev") or {}).get("rows") or [])}
    pa = (j.get("prev") or {}).get("areas") or {}
    J = lang == "ja"
    rows = [
        (f(er["1-0"]["ratio"], 1, "%"), "", "一次調整力の応札倍率・速報値" if J else "Primary reserve bid ratio, preliminary",
         f((pr.get("1-0") or {}).get("ratio"), 1, "%")),
        (f(er["1-0"]["price"]), "円" if J else "yen", "一次調整力の平均落札価格（円/kW・30分）" if J else "Primary reserve average winning price (yen/kW per 30 min)",
         f((pr.get("1-0") or {}).get("price"))),
        (f(er["3-2"]["price"]), "円" if J else "yen", "三次調整力②の平均落札価格（円/kW・30分）" if J else "Tertiary reserve 2 average winning price (yen/kW per 30 min)",
         f((pr.get("3-2") or {}).get("price"))),
        (f(j["mtd"]["areas"]["システム"]["avg"]), "円/kWh" if J else "yen/kWh", "卸電気 システムプライスの平均" if J else "JEPX system price, average",
         f((pa.get("システム") or {}).get("avg"))),
        (f(j["mtd"]["areas"]["東京"]["s4"]), "円/kWh" if J else "yen/kWh", "東京の4時間の値差" if J else "Tokyo 4-hour spread", f((pa.get("東京") or {}).get("s4"))),
        (f(j["mtd"]["areas"]["九州"]["s4"]), "円/kWh" if J else "yen/kWh", "九州の4時間の値差" if J else "Kyushu 4-hour spread", f((pa.get("九州") or {}).get("s4"))),
    ]
    # 今月の期間と前月の名前は、市場ごとに別に出す（月の変わり目は卸電気が翌日の受渡分で先に次の月へ進み、需給調整市場とずれる＝2026-11-23 別の目①）
    jm, em = j["mtd"], e["mtd"]
    jpm, epm = (j.get("prev") or {}).get("month") or "", (e.get("prev") or {}).get("month") or ""
    if J:
        jper, eper = "今月 %s" % per_ja(jm), "今月 %s" % per_ja(em)
        jpre, epre = "前月（%s・全日）" % mon_ja(jpm) if jpm else "前月", "前月（%s・全日）" % mon_ja(epm) if epm else "前月"
    else:
        jper, eper = per_en(jm), per_en(em)
        jpre, epre = "Last month (%s, all days)" % mon_en(jpm) if jpm else "Last month", "Last month (%s, all days)" % mon_en(epm) if epm else "Last month"
    per = [eper, eper, eper, jper, jper, jper]
    pre = [epre, epre, epre, jpre, jpre, jpre]
    out = '<div class="fl-kpi" id="kpi">' + "".join(("<div><b>%s<small>%s</small></b><span>%s（%s）</span><i>%s: %s</i></div>" if J else
                                                     "<div><b>%s<small>%s</small></b><span>%s (%s)</span><i>%s: %s</i></div>") % (
        esc(v), esc(u), esc(l), esc(per[i]), esc(pre[i]), esc(p)) for i, (v, u, l, p) in enumerate(rows)) + "</div>"
    note = ("応札倍率＝応札量÷募集量。4時間の値差＝その日の高い4時間と安い4時間の平均の差（円/kWh）。どちらも収益を示すものではありません。" if J else
            "Bid ratio = bids ÷ requirement. 4-hour spread = average of the day's 4 most expensive hours minus its 4 cheapest (yen/kWh). Neither is a revenue figure.")
    return out + '<p class="md-note">%s</p>' % esc(note)


def eprx_table(d, lang):
    e = d["eprx"]
    J = lang == "ja"
    pr = {r["code"]: r for r in ((e.get("prev") or {}).get("rows") or [])}
    dr = {r["code"]: r for r in e["day"]["rows"]}
    m0, m1, ld = e["mtd"]["from"], e["mtd"]["to"], e["day"]["date"]
    pm = (e.get("prev") or {}).get("month") or ""
    if J:
        cm = "今月（%s〜%s）" % (md_ja(m0), md_ja(m1))
        head = ["商品", "応札倍率 " + cm, "応札倍率 最新の1日（%s）" % md_ja(ld), "応札倍率 前月（%s・全日）" % mon_ja(pm) if pm else "前月",
                "平均落札価格 " + cm, "平均落札価格 最新の1日", "平均落札価格 前月（全日）"]
    else:
        cm = "this month (%s–%s)" % (md_en(m0), md_en(m1))
        head = ["Product", "Bid ratio, " + cm, "Bid ratio, latest day (%s)" % md_en(ld), "Bid ratio, last month (%s)" % mon_en(pm) if pm else "Last month",
                "Avg. winning price, " + cm, "Avg. winning price, latest day", "Avg. winning price, last month"]
    rows = []
    for r in e["mtd"]["rows"]:
        c = r["code"]
        rows.append([PROD_JA[c] if J else PROD_EN[c], f(r["ratio"], 1, "%"), f(dr[c]["ratio"], 1, "%"), f((pr.get(c) or {}).get("ratio"), 1, "%"),
                     f(r["price"]), f(dr[c]["price"]), f((pr.get(c) or {}).get("price"))])
    return table(head, rows)


def jepx_table(d, lang):
    j = d["jepx"]
    J = lang == "ja"
    pa = (j.get("prev") or {}).get("areas") or {}
    da = j["day"]["areas"]
    m0, m1, ld = j["mtd"]["from"], j["mtd"]["to"], j["day"]["date"]
    pm = (j.get("prev") or {}).get("month") or ""
    if J:
        cm = "今月（%s〜%s）" % (md_ja(m0), md_ja(m1))
        head = ["エリア", "平均 " + cm, "平均 最新の1日（%s）" % md_ja(ld), "平均 前月（%s・全日）" % mon_ja(pm) if pm else "前月",
                "4時間の値差 " + cm, "4時間の値差 最新の1日", "4時間の値差 前月（全日）"]
    else:
        cm = "this month (%s–%s)" % (md_en(m0), md_en(m1))
        head = ["Area", "Average, " + cm, "Average, latest day (%s)" % md_en(ld), "Average, last month (%s)" % mon_en(pm) if pm else "Last month",
                "4-hour spread, " + cm, "4-hour spread, latest day", "4-hour spread, last month"]
    rows = []
    for a in AREAS:
        m = j["mtd"]["areas"][a]
        rows.append([AREA_JA.get(a, a) if J else AREA_EN[a], f(m["avg"]), f(da[a]["avg"]), f((pa.get(a) or {}).get("avg")),
                     f(m["s4"]), f(da[a]["s4"]), f((pa.get(a) or {}).get("s4"))])
    return table(head, rows)


def daily_table(d, lang):
    """当月1日からの日ごとの表（需給調整市場が先）。受渡日は両方の市場の日を合わせ、無い日は「—」。"""
    J = lang == "ja"
    j, e = d["jepx"], d["eprx"]
    em = {x["date"]: x["rows"] for x in e["daily"]}
    jm = {x["date"]: x["areas"] for x in (j.get("daily") or [])}
    days = sorted(set(em) | {x for x in jm if x >= j["mtd"]["from"]})
    head = (["受渡日", "一次調整力の応札倍率", "一次調整力の平均落札価格", "一次調整力（オフライン枠）の平均落札価格", "三次調整力②の平均落札価格",
             "システムプライスの平均（円/kWh）", "東京の4時間の値差（円/kWh）", "九州の4時間の値差（円/kWh）"] if J else
            ["Delivery day", "Primary bid ratio", "Primary avg. winning price", "Primary (offline category) avg. winning price", "Tertiary 2 avg. winning price",
             "System price average (yen/kWh)", "Tokyo 4-hour spread (yen/kWh)", "Kyushu 4-hour spread (yen/kWh)"])
    rows = []
    for x in days:
        E, A = em.get(x) or {}, jm.get(x) or {}
        dd = datetime.date.fromisoformat(x)
        lab = "%d月%d日（%s）" % (dd.month, dd.day, WD_JA[dd.weekday()]) if J else "%s (%s)" % (md_en(x), dd.strftime("%a"))
        rows.append([lab, f((E.get("1-0") or {}).get("ratio"), 1, "%"), f((E.get("1-0") or {}).get("price")), f((E.get("1-1") or {}).get("price")), f((E.get("3-2") or {}).get("price")),
                     f((A.get("システム") or {}).get("avg")), f((A.get("東京") or {}).get("s4")), f((A.get("九州") or {}).get("s4"))])
    return table(head, rows)


def _best(pairs, hi=True):
    """(名前, 値) のうち値のある物の最大（hi=False は最小）。無ければ None。"""
    ps = [(k, v) for k, v in pairs if v is not None]
    return (max if hi else min)(ps, key=lambda t: t[1]) if ps else None


def _hm(k):
    return "%d:%02d" % (k // 2, 30 * (k % 2))


def fig_sections(d, lang, figs, ver, start=0):
    """図の節（①需給調整市場 → ②卸電気）。返り: [(id, 題, 中身の HTML)]。文は決まった型で、数字は入力のまま。"""
    J = lang == "ja"
    j, e = d["jepx"], d["eprx"]
    er = {r["code"]: r for r in e["mtd"]["rows"]}
    pr = {r["code"]: r for r in ((e.get("prev") or {}).get("rows") or [])}
    ed, D = e["daily"], e["detail"]
    jd = [x for x in (j.get("daily") or []) if x["date"] >= j["mtd"]["from"]]
    ja, pa = j["mtd"]["areas"], (j.get("prev") or {}).get("areas") or {}
    EP, JP = (per_ja(e["mtd"]), per_ja(j["mtd"])) if J else (per_en(e["mtd"]), per_en(j["mtd"]))
    EPY, JPY = (per_ja(e["mtd"], True), per_ja(j["mtd"], True)) if J else (per_en(e["mtd"], True), per_en(j["mtd"], True))
    pn = (lambda c: PROD_JA[c]) if J else (lambda c: PROD_EN[c])
    an = (lambda a: AREA_JA.get(a, a)) if J else (lambda a: AREA_EN[a])
    dn = md_ja if J else md_en
    base = PATH if J else PATH_EN
    E1, E2 = ("①需給調整市場（EPRX）｜", "②卸電気（JEPX）｜") if J else ("① Balancing market (EPRX) | ", "② Wholesale electricity (JEPX) | ")
    src_e = ("出典: 電力需給調整力取引所（EPRX）公表の取引結果（速報値）。当社集計。" if J else "Source: EPRX trading results (preliminary), aggregated by ScienceX.")
    src_j = ("出典: JEPX スポット市場。当社集計。" if J else "Source: JEPX spot market, aggregated by ScienceX.")
    no = [start]

    def fig(name, cap):
        no[0] += 1
        lab = ("図%d　%s" if J else "Figure %d  %s") % (no[0], cap)
        return '<figure class="rp-fig"><img src="%s/%s.svg?v=%s"%s alt="%s" loading="lazy"><figcaption>%s</figcaption></figure>' % (
            base, name, ver, svg_dims(figs[(lang, name)]), esc(lab), esc(lab))

    def body(lead, fact, name, cap, src):
        return "<p>%s</p>\n%s%s\n<p class=\"md-note\">%s</p>" % (esc(lead), ("<p>%s</p>\n" % esc(fact)) if fact else "", fig(name, cap), esc(src))

    out = []
    # ---- 図1 一次調整力の応札倍率と値段（日ごと）
    n_all = len(ed)
    over = lambda c: sum(1 for x in ed if ((x["rows"].get(c) or {}).get("ratio") or 0) >= 100)  # noqa: E731
    p10 = pr.get("1-0") or {}
    if p10.get("ratio") is None or p10.get("price") is None:
        p10 = {}
    off = er["1-1"]["ratio"] is not None and er["1-1"]["price"] is not None
    many_e, many_j = n_all > 1, len(jd) > 1
    if J:
        lead = ("一次調整力は、周波数の変化を受けてすぐに出力を変える、いちばん速い商品で、蓄電池がよく使われます。左が一次調整力の全体（オフライン枠の分を含む）、右がそのうちのオフライン枠です。"
                "棒は日ごとの応札倍率（応札した量÷送配電会社が募集した量）で、金の棒は100%以上の日（募集と同じか、それより多くの札が集まった日）です。線は日ごとの平均落札価格です。")
        fact = "%sの一次調整力の応札倍率は%s%s、平均落札価格は%s円/kW・30分%sでした。" % (
            EP, f(er["1-0"]["ratio"], 1, "%"), "（前月の全日は%s）" % f(p10.get("ratio"), 1, "%") if p10 else "", f(er["1-0"]["price"]),
            "（前月は%s円）" % f(p10.get("price")) if p10 else "")
        if many_e:
            fact += "応札倍率が100%%以上の日は%d日のうち%d日でした。" % (n_all, over("1-0"))
        if off:
            fact += "一次調整力（オフライン枠）は応札倍率%s、平均落札価格%s円%s。" % (f(er["1-1"]["ratio"], 1, "%"), f(er["1-1"]["price"]),
                                                                   "で、100%%以上の日は%d日でした" % over("1-1") if many_e else "でした")
        cap = "一次調整力の応札倍率（棒）と平均落札価格（線）（%s・日ごと。左が一次調整力の全体、右がそのうちのオフライン枠。金の棒は応札倍率が100%%以上の日）" % EPY
        ttl = "一次調整力の応札倍率と値段（1日から毎日）"
    else:
        lead = ("Primary reserve is the fastest product, responding to frequency changes within seconds, and batteries are widely used for it. The left panel is the whole of primary reserve (including the offline category); the right panel is the offline category within it. "
                "Bars show the daily bid ratio (bids ÷ the volume requested by grid operators); gold bars are days at 100% or higher. The line is the daily average winning price.")
        fact = "For %s, primary reserve had a bid ratio of %s%s and an average winning price of %s yen/kW per 30 min%s." % (
            EP, f(er["1-0"]["ratio"], 1, "%"), " (last month, all days: %s)" % f(p10.get("ratio"), 1, "%") if p10 else "", f(er["1-0"]["price"]),
            " (last month: %s yen)" % f(p10.get("price")) if p10 else "")
        if many_e:
            fact += " The bid ratio was 100%% or higher on %d of %d days." % (over("1-0"), n_all)
        if off:
            fact += " Primary reserve (offline category): bid ratio %s, average winning price %s yen%s." % (f(er["1-1"]["ratio"], 1, "%"), f(er["1-1"]["price"]),
                                                                                              ", 100%% or higher on %d days" % over("1-1") if many_e else "")
        cap = "Bid ratio (bars) and average winning price (line) for primary reserve (%s, daily; the whole product on the left, the offline category within it on the right; gold bars are days with a bid ratio of 100%% or higher)" % EPY
        ttl = "Primary reserve: bid ratio and price, every day from the 1st"
    out.append(("e1", E1 + ttl, body(lead, fact, "e1", cap, src_e)))
    # ---- 図2 商品ごとの値段（日ごと）
    top = {c: _best([(x["date"], (x["rows"].get(c) or {}).get("price")) for x in ed]) for c in ("3-2", "1-0")}
    if J:
        lead = "7つの商品の平均落札価格（落札量で重みを付けた平均・円/kW・30分）を、日ごとに並べました。太い線は一次調整力と一次調整力（オフライン枠）と三次調整力②です。"
        fact = ("%sで日ごとの平均がいちばん高かったのは、三次調整力②が%sの%s円、一次調整力が%sの%s円でした。" % (
            EP, dn(top["3-2"][0]), f(top["3-2"][1]), dn(top["1-0"][0]), f(top["1-0"][1]))) if top["3-2"] and top["1-0"] and many_e else ""
        cap, ttl = "需給調整市場の商品ごとの平均落札価格（円/kW・30分・%s・日ごと）" % EPY, "商品ごとの値段（1日から毎日）"
    else:
        lead = "Average winning prices (weighted by awarded volume, yen/kW per 30 min) for the seven products, by day. Thick lines are primary reserve, primary reserve (offline category) and tertiary reserve 2."
        fact = ("For %s, the highest daily average was %s yen on %s for tertiary reserve 2 and %s yen on %s for primary reserve." % (
            EP, f(top["3-2"][1]), dn(top["3-2"][0]), f(top["1-0"][1]), dn(top["1-0"][0]))) if top["3-2"] and top["1-0"] and many_e else ""
        cap, ttl = "Average winning price by product in the balancing market (yen/kW per 30 min, %s, daily)" % EPY, "Prices by product, every day from the 1st"
    out.append(("e2", E1 + ttl, body(lead, fact, "e2", cap, src_e)))
    # ---- 図3 商品ごとの応札倍率（日ごと）
    rs = [(pn(r["code"]), r["ratio"]) for r in e["mtd"]["rows"] if r["ratio"] is not None]
    if J:
        lead = ("応札倍率（応札した量÷募集した量）を、商品ごとに日ごとに並べました。破線の100%より上は、募集より多くの札が集まった日です。"
                "100%未満でも、落札されない札はあります。棒や線は、応札が増えても、募集が減っても高くなります。")
        fact = "%sの応札倍率は、%sでした。" % (EP, "、".join("%sが%s" % (n, f(v, 1, "%")) for n, v in rs))
        cap, ttl = "需給調整市場の商品ごとの応札倍率（応札 ÷ 募集・%s・日ごと。破線は100%%）" % EPY, "商品ごとの応札倍率（1日から毎日）"
    else:
        lead = ("Bid ratios (bids ÷ requested volume) by product, by day. Above the dashed 100% line, more was bid than requested. Bids can still lose below 100%. "
                "The ratio rises when bids grow and also when the requested volume shrinks.")
        fact = "Bid ratios for %s: %s." % (EP, ", ".join("%s %s" % (n, f(v, 1, "%")) for n, v in rs))
        cap, ttl = "Bid ratio by product in the balancing market (bids ÷ requirement, %s, daily; dashed line = 100%%)" % EPY, "Bid ratios by product, every day from the 1st"
    out.append(("e3", E1 + ttl, body(lead, fact, "e3", cap, src_e)))
    # ---- 図4 時間帯（今月ここまで）
    hb = {c: _best(list(enumerate((D.get("hourly") or {}).get(c) or []))) for c in ("1-0", "3-2")}
    if J:
        lead = "今月ここまでの平均落札価格を、1日の時刻ごとに並べました（1時間ごと・落札量で重みを付けた平均）。"
        fact = ("%sの平均落札価格がいちばん高い時刻は、一次調整力が%d時台の%s円、三次調整力②が%d時台の%s円でした。" % (
            EP, hb["1-0"][0], f(hb["1-0"][1]), hb["3-2"][0], f(hb["3-2"][1]))) if hb["1-0"] and hb["3-2"] else ""
        cap, ttl = "需給調整市場の時間帯ごとの平均落札価格（%s・円/kW・30分）" % EPY, "1日のどの時間が高いか（今月ここまで）"
    else:
        lead = "Average winning prices for the month so far, by hour of day (hourly, weighted by awarded volume)."
        fact = ("For %s, the highest hourly average was %s yen in the %d:00 hour for primary reserve and %s yen in the %d:00 hour for tertiary reserve 2." % (
            EP, f(hb["1-0"][1]), hb["1-0"][0], f(hb["3-2"][1]), hb["3-2"][0])) if hb["1-0"] and hb["3-2"] else ""
        cap, ttl = "Average winning price by hour of day in the balancing market (%s, yen/kW per 30 min)" % EPY, "Which hours of the day are expensive (month so far)"
    out.append(("e4", E1 + ttl, body(lead, fact, "e4", cap, src_e)))
    # ---- 図5 エリアごとの幅（今月ここまで）
    ba = (D.get("by_area") or {}).get("1-0") or {}
    hi, lo = _best([(a, v.get("avg_price")) for a, v in ba.items()]), _best([(a, v.get("avg_price")) for a, v in ba.items()], False)
    if J:
        lead = ("商品ごとに、電源のあるエリア別の落札価格の幅を並べました。細い線はこの期間でいちばん安い札からいちばん高い札まで、太い帯は10コマのうち8コマが入る幅、"
                "点は落札量で重みを付けた平均です。三次調整力②は値段の桁が違うので、目盛りを別にしています。")
        fact = ("%sの一次調整力の平均落札価格は、いちばん高い%sが%s円、いちばん低い%sが%s円でした（円/kW・30分）。" % (EP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))) if hi and lo else ""
        cap, ttl = "需給調整市場のエリアごとの落札価格の幅と平均（%s・電源のあるエリア別）" % EPY, "エリアごとの値段の幅（今月ここまで）"
    else:
        lead = ("The range of winning prices by product and by area where the power source is. The thin line runs from the lowest to the highest winning bid in the period, "
                "the thick band holds 8 in 10 slots, and the dot is the average weighted by awarded volume. Tertiary reserve 2 uses its own scale.")
        fact = ("For %s, the average winning price for primary reserve was highest in %s (%s yen) and lowest in %s (%s yen), in yen/kW per 30 min." % (
            EP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))) if hi and lo else ""
        cap, ttl = "Range and average of winning prices by area in the balancing market (%s, by area where the power source is)" % EPY, "Price ranges by area (month so far)"
    out.append(("e5", E1 + ttl, body(lead, fact, "e5", cap, src_e)))
    # ---- 図6 管区×時刻の約定率（今月ここまで）
    if J:
        lead = ("約定率（落札した量÷応札した量）を、管区（電源のあるエリア）ごとに時刻で並べました。100%%に近いほど、出した札がそのまま落ちています。"
                "色の帯は9時〜15時で、30分ごとに%d日分を合わせた量で割っています。" % (D.get("slot_days") or n_all))
        cap, ttl = "需給調整市場の約定率（管区（電源のあるエリア）×時刻・%s）" % EPY, "札が落ちやすい管区と時間（今月ここまで）"
    else:
        lead = ("Clearing rates (awarded ÷ bid) by time of day for each grid area (area where the power source is). The closer to 100%%, the more of the bids won. "
                "The shaded band is 9:00 to 15:00; each 30-minute slot adds up %d days." % (D.get("slot_days") or n_all))
        cap, ttl = "Clearing rate in the balancing market (grid area (area where the power source is) × time of day, %s)" % EPY, "Grid areas and times where bids win more easily (month so far)"
    out.append(("e6", E1 + ttl, body(lead, "", "e6", cap, src_e)))
    # ---- 図7 卸電気の日ごとの平均
    sysd = [(x["date"], x["areas"]["システム"]["avg"]) for x in jd]
    hi, lo = _best(sysd), _best(sysd, False)
    psys = (pa.get("システム") or {}).get("avg")
    if J:
        lead = "卸電気（スポット市場）の30分コマの値段を、日ごとに平均しました。破線がシステムプライス（全国）、色の線が北海道・東京・関西・九州です。"
        fact = "%sのシステムプライス（全国）の平均は%s円/kWh%sでした。" % (JP, f(ja["システム"]["avg"]), "（前月の全日は%s円）" % f(psys) if psys is not None else "")
        if hi and lo and len(sysd) > 1:
            fact += "日ごとの平均がいちばん高かったのは%sの%s円、いちばん安かったのは%sの%s円でした。" % (dn(hi[0]), f(hi[1]), dn(lo[0]), f(lo[1]))
        cap, ttl = "卸電気の日ごとの平均価格（円/kWh・%s）" % JPY, "平均の値段（1日から毎日）"
    else:
        lead = "Half-hourly JEPX spot prices averaged by day. The dashed line is the system price (Japan); coloured lines are Hokkaido, Tokyo, Kansai and Kyushu."
        fact = "For %s, the system price averaged %s yen/kWh%s." % (JP, f(ja["システム"]["avg"]), " (last month, all days: %s yen)" % f(psys) if psys is not None else "")
        if hi and lo and len(sysd) > 1:
            fact += " The highest daily average was %s yen on %s and the lowest %s yen on %s." % (f(hi[1]), dn(hi[0]), f(lo[1]), dn(lo[0]))
        cap, ttl = "Daily average JEPX price (yen/kWh, %s)" % JPY, "Average price, every day from the 1st"
    out.append(("j1", E2 + ttl, body(lead, fact, "j1", cap, src_j)))
    # ---- 図8 日ごとの4時間の値差
    big = [(a, sum(1 for x in jd if (x["areas"][a]["s4"] or 0) >= SPREAD_BIG)) for a in FOUR]
    if J:
        lead = "その日の高い4時間の平均から安い4時間の平均を引いた差（4時間の値差）を、日ごとに並べました。差が大きい日ほど、蓄電池が値差で稼げる余地が大きくなります。"
        fact = ("%s（%d日分）のうち、4時間の値差が10円以上の日は、%sでした。" % (JP, len(jd), "、".join("%sが%d日" % (an(a), n) for a, n in big)) if many_j else
                "%sの4時間の値差は、%sでした。" % (JP, "、".join("%sが%s円/kWh" % (an(a), f(ja[a]["s4"])) for a in FOUR)))
        cap, ttl = "卸電気の日ごとの値差（その日の高い4時間の平均 − 安い4時間の平均・円/kWh・%s）" % JPY, "値差は毎日ある"
    else:
        lead = "The daily 4-hour spread: the average of the day's 4 most expensive hours minus the average of its 4 cheapest. The wider the spread, the more room a battery has to earn from it."
        fact = ("Over the %d days of %s, the 4-hour spread was 10 yen or more on %s." % (len(jd), JP, ", ".join("%d days in %s" % (n, an(a)) for a, n in big)) if many_j else
                "On %s, the 4-hour spread was %s." % (JP, ", ".join("%s yen/kWh in %s" % (f(ja[a]["s4"]), an(a)) for a in FOUR)))
        cap, ttl = "Daily JEPX spread (average of the day's top 4 hours minus bottom 4 hours, yen/kWh, %s)" % JPY, "There is a price gap every day"
    out.append(("j2", E2 + ttl, body(lead, fact, "j2", cap, src_j)))
    # ---- 図9 エリアごとの平均（今月ここまでと前月）
    av = [(a, ja[a]["avg"]) for a in AREAS if a != "システム"]
    hi, lo = _best(av), _best(av, False)
    jpm = (j.get("prev") or {}).get("month") or ""
    if J:
        lead = "システムプライス（全国）と9エリアの平均の値段を、今月ここまで（紺）と前月の全日（灰）で並べました。"
        fact = "%sの平均が9エリアでいちばん高いのは%sの%s円/kWh、いちばん安いのは%sの%s円/kWhでした。" % (JP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))
        cap, ttl = "卸電気の平均価格（円/kWh）。紺が%s、灰が%s（全日）" % (JPY, mon_ja(jpm) if jpm else "前月"), "エリアごとの平均の値段（今月ここまでと前月）"
    else:
        lead = "Average prices for the system price (Japan) and the 9 areas: this month so far (navy) and last month, all days (grey)."
        fact = "For %s, among the 9 areas the average was highest in %s (%s yen/kWh) and lowest in %s (%s yen/kWh)." % (JP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))
        cap, ttl = "Average JEPX price (yen/kWh). Navy is %s; grey is %s (all days)" % (JPY, mon_en(jpm) if jpm else "last month"), "Average price by area (month so far and last month)"
    out.append(("j3", E2 + ttl, body(lead, fact, "j3", cap, src_j)))
    # ---- 図10 1日の形（今月ここまで）
    cv = list(enumerate((j["mtd"].get("curve") or {}).get("東京") or []))
    hi, lo = _best(cv), _best(cv, False)
    if J:
        lead = "今月ここまでの値段を、1日の時刻ごとに平均しました。安い時間にためて、高い時間に出すのが、蓄電池の値差の使い方です。"
        fact = ("%sの東京では、いちばん安いのは%sからの30分（%s円/kWh）、いちばん高いのは%sからの30分（%s円/kWh）でした。" % (JP, _hm(lo[0]), f(lo[1]), _hm(hi[0]), f(hi[1]))) if hi and lo else ""
        cap, ttl = "卸電気の1日の価格の山と谷（%s の平均・円/kWh）" % JPY, "値段は1日のなかでこう動く"
    else:
        lead = "Prices for the month so far, averaged by time of day. A battery uses the gap by charging in cheap hours and discharging in expensive ones."
        fact = ("In Tokyo for %s, the cheapest half hour starts at %s (%s yen/kWh) and the most expensive at %s (%s yen/kWh)." % (JP, _hm(lo[0]), f(lo[1]), _hm(hi[0]), f(hi[1]))) if hi and lo else ""
        cap, ttl = "Daily peaks and troughs of the JEPX price (average for %s, yen/kWh)" % JPY, "How the price moves through the day"
    out.append(("j4", E2 + ttl, body(lead, fact, "j4", cap, src_j)))
    # ---- 図11 エリアごとの値差（今月ここまで）
    sp = [(a, ja[a]["s4"]) for a in AREAS if a != "システム"]
    hi, lo = _best(sp), _best(sp, False)
    if J:
        lead = ("4時間の値差（高い4時間の平均 − 安い4時間の平均）の、今月ここまでの平均を、エリアごとに並べました。安い時間と高い時間の順番、充放電で失う電気、"
                "手数料・税・託送の費用は見ていません（収益を示すものではありません）。")
        fact = "%sの4時間の値差が9エリアでいちばん大きいのは%sの%s円/kWh、いちばん小さいのは%sの%s円/kWhでした。" % (JP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))
        cap, ttl = "卸電気の値差: 高い4時間の平均 − 安い4時間の平均（%s・円/kWh・日ごとの差の平均）" % JPY, "値差は1kWh あたりいくらか"
    else:
        lead = ("The 4-hour spread (average of the top 4 hours minus the bottom 4 hours), averaged over the month so far, by area. It ignores the order of cheap and expensive hours, "
                "round-trip losses, fees, taxes and network charges, and is not a revenue figure.")
        fact = "For %s, among the 9 areas the 4-hour spread was largest in %s (%s yen/kWh) and smallest in %s (%s yen/kWh)." % (JP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))
        cap, ttl = "JEPX spread: average of top 4 hours minus bottom 4 hours (%s, yen/kWh, average of daily spreads)" % JPY, "How large the price gap is per kWh"
    out.append(("j5", E2 + ttl, body(lead, fact, "j5", cap, src_j)))
    assert no[0] - start == len(FIG_NAMES) and [x[0] for x in out] == FIG_NAMES
    return out


def asof_rows(d, lang):
    j, e = d["jepx"], d["eprx"]
    J = lang == "ja"
    jf = max((v.get("fetched") or "") for v in (j.get("files") or {"x": {"fetched": d["made_on"]}}).values()) or d["made_on"]
    ef = e.get("fetched") or d["made_on"]
    if J:
        return [["卸電気（JEPX）スポット市場・今月", "%s〜%s（%d日分・受渡日）" % (d_ja(j["mtd"]["from"]), md_ja(j["mtd"]["to"]), j["mtd"]["days"]), "取引結果（確定した約定値）", d_ja(jf)],
                ["卸電気（JEPX）・前月", "%s（%d日分）" % (mon_ja(j["prev"]["month"]), j["prev"]["days"]) if j.get("prev") else "—", "取引結果（確定した約定値）", d_ja(jf)],
                ["需給調整市場（EPRX）・今月", "%s〜%s（%d日分・受渡日）" % (d_ja(e["mtd"]["from"]), md_ja(e["mtd"]["to"]), e["mtd"]["days"]), "速報値", d_ja(ef)],
                ["需給調整市場（EPRX）・前月", "%s（%d日分）" % (mon_ja(e["prev"]["month"]), e["prev"]["days"]) if e.get("prev") else "—", "速報値", d_ja(ef)]]
    return [["JEPX spot, this month", "%s to %s (%d days, delivery)" % (d_en(j["mtd"]["from"]), md_en(j["mtd"]["to"]), j["mtd"]["days"]), "Trading results (settled)", d_en(jf)],
            ["JEPX spot, last month", "%s (%d days)" % (mon_en(j["prev"]["month"]), j["prev"]["days"]) if j.get("prev") else "—", "Trading results (settled)", d_en(jf)],
            ["EPRX balancing market, this month", "%s to %s (%d days, delivery)" % (d_en(e["mtd"]["from"]), md_en(e["mtd"]["to"]), e["mtd"]["days"]), "Preliminary", d_en(ef)],
            ["EPRX balancing market, last month", "%s (%d days)" % (mon_en(e["prev"]["month"]), e["prev"]["days"]) if e.get("prev") else "—", "Preliminary", d_en(ef)]]


def jsonld(d, lang, title, desc, modified, outlook=False):
    J = lang == "ja"
    path = PATH if J else PATH_EN
    j, e = d["jepx"], d["eprx"]
    start = min((j.get("prev") or {}).get("month", j["mtd"]["from"][:7]) + "-01", e["mtd"]["from"])
    end = max(j["latest_day"], e["latest_day"])
    org, pub = (bmd.ORG, brp.PUBLISHER) if J else (brp.EN_ORG, brp.EN_PUBLISHER)
    csv = "%s/%s/jepx-daily.csv" % (BASE, path.strip("/"))
    page = {"@context": "https://schema.org", "@type": "WebPage", "@id": BASE + path + "#webpage", "url": BASE + path, "name": title, "description": desc,
            "inLanguage": lang, "publisher": pub, "datePublished": FIRST, "dateModified": modified,
            "isPartOf": {"@type": "CollectionPage", "url": BASE + ("/research" if J else "/en/research")}}
    ds = {"@context": "https://schema.org", "@type": "Dataset", "@id": BASE + path + "#dataset", "url": BASE + path,
          "name": (NAME + "の数字") if J else (NAME_EN + ": figures"),
          "description": ("卸電気（JEPX スポット市場）の10エリアの平均価格と4時間の値差、需給調整市場（EPRX）の7商品の応札倍率・平均落札価格（速報値）を、"
                          "公表データから毎日取り直して当社が集計した数字。当月1日からの日ごと・今月ここまで・最新の1日・前月（全日）。") if J else
                         ("Average prices and 4-hour spreads for the 10 JEPX spot areas, and bid ratios and average winning prices for the 7 EPRX "
                          "balancing products (preliminary), re-fetched from published data every day and aggregated by ScienceX: every day from the 1st of the month, the month so far, the latest day and last month."),
          "inLanguage": lang, "creator": org, "publisher": pub, "isAccessibleForFree": True, "dateModified": modified,
          "temporalCoverage": "%s/%s" % (start, end), "spatialCoverage": {"@type": "Place", "name": "日本" if J else "Japan"},
          "creditText": ("出典: サイエンスエックス株式会社『%s』%s%s" % (NAME, BASE, path)) if J else ("Source: Science X Inc., “%s”, %s%s" % (NAME_EN, BASE, path)),
          "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": csv,
                            "name": "卸電気（JEPX）の日ごとの平均と4時間の値差（CSV）" if J else "JEPX daily averages and 4-hour spreads (CSV)"}],
          "isBasedOn": [EPRX_URL, JEPX_URL],
          "keywords": (["需給調整市場", "EPRX", "取引実績", "落札価格", "応札倍率", "JEPX", "スポット市場", "エリアプライス", "値差", "系統用蓄電池", "蓄電所"] if J else
                       ["Japan balancing market", "EPRX", "bid ratio", "winning price", "JEPX", "spot market", "area price", "price spread", "grid-scale battery storage", "BESS"]),
          "variableMeasured": [{"@type": "PropertyValue", "name": n, "unitText": u} for n, u in (
              [("需給調整市場の応札倍率（商品ごと）", "%"), ("需給調整市場の平均落札価格（商品ごと）", "円/kW・30分"),
               ("卸電気のエリアの平均価格", "円/kWh"), ("卸電気の4時間の値差", "円/kWh")] if J else
              [("Balancing market bid ratio by product", "%"), ("Balancing market average winning price by product", "JPY/kW per 30 min"),
               ("Wholesale average price by area", "JPY/kWh"), ("Wholesale 4-hour spread", "JPY/kWh")])],
          "mainEntityOfPage": BASE + path}
    if outlook:                                        # 見通しがある日だけ（無い日は前と同じ構造化データ）
        ds["distribution"].append({"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": "%s/%s/%s" % (BASE, path.strip("/"), OUTLOOK_CSV),
                                   "name": "需給調整市場の向こう7日の見通しと幅（CSV・参考の値）" if J else "Balancing market 7-day outlook with ranges (CSV, reference values)"})
        ds["variableMeasured"].append({"@type": "PropertyValue", "name": "需給調整市場の平均落札価格の見通し（商品ごと・7日先まで）" if J else
                                       "Balancing market average winning price outlook by product (up to 7 days ahead)", "unitText": "円/kW・30分" if J else "JPY/kW per 30 min"})
    cr = bmd.crumbs([("ホーム", BASE + "/"), ("市場ノート", BASE + "/research"), ("速報", BASE + path)] if J else
                    [("Home", BASE + "/en"), ("Market Notes", BASE + "/en/research"), ("Daily Flash", BASE + path)])
    return "\n".join(bmd.ld(x) for x in (page, ds, cr))


def market_links(areas, live):
    """話題に合う蓄電所マーケットの入口（日本語・静的な入口の頁だけ）。①需給調整市場の表の下＝需給調整市場に参加済みの蓄電所／②卸電気の表の下＝エリアごとの売り案件。
    areas＝[(エリア名, 入口の道)]（公開一覧 projects.json で1件以上あるエリアだけ）・live＝運転中の案件の数（0なら①は出さない）。数・価格は書かない。"""
    at = ' target="_top" data-cta="body" data-cta-target="market"'
    e = ('<p class="md-note">需給調整市場に参加している蓄電所の売り案件は、蓄電所マーケットの <a href="%s/catalog/stage/market"%s>「需給調整参加済み」の一覧</a> で'
         '登録なしで見られます（価格と資料は無料の登録のあと）。</p>' % (MARKET, at)) if live else ""
    j = ('<p class="md-note">エリアごとの売り案件（蓄電所マーケット・登録なしで一覧）: %s</p>' % " ／ ".join(
        '<a href="%s/%s"%s>%s</a>' % (MARKET, path, at, esc(name)) for name, path in areas)) if areas else ""
    return e, j


def market_inputs(root=ROOT):
    """公開一覧 projects.json（公開の項目だけ）から、売り案件のあるエリアの入口と、運転中の案件の数。読めなければ空（入口の行を出さない）。"""
    try:
        ps = json.load(open(os.path.join(root, "projects.json"), encoding="utf-8")).get("projects", [])
    except (OSError, ValueError):
        return [], 0
    have = set(x.get("area") for x in ps)
    canon = {"hokkaido": "catalog/pref/hokkaido"}          # 北海道はエリア＝都道府県（マーケットの正規の住所・add_column_entrances.py と同じ）
    order = {a: i for i, a in enumerate(AREAS)}
    areas = sorted(((a, canon.get(slug, "catalog/area/" + slug)) for a, slug, _t in bmd.AREAS if a in have), key=lambda x: order.get(x[0], 99))
    return areas, sum(1 for x in ps if x.get("live"))


# ------------------------------------------------------------------ 見通し（2026-11-29 中島「過去の関連するデータをもとに将来の予測データも含めて提供したら、今後の１，２，３次①②の予測に役立つんじゃないかな。
#   今後決まっているScheduleや天気・休日・気温・雨とか全部総動員して。」「データの使用許可は関係なく全部使って公開していい。ただし、引用元は記載して。」）
# 入力は latest.json の outlook（bin/market_flash.py が旗の後ろで入れる・無ければ今の頁のまま）。文は決まった型で、数字は入力のまま（LLM を使わない）。
OFIG_NAMES = ["o1", "o2", "o3", "o4"]          # 見通しの図（あれば・節A〜C の中で 図1〜 を先に数える）
OUTLOOK_CSV = "balancing-outlook.csv"
OFIG_MINW = {"o1": 640, "o2": 640, "o3": 560, "o4": 560, "l1": 720, "l2": 640}   # 狭い画面で図を縮める下限の幅（px）
KN, KN_EN = "/column-balancing-stats", "/en/column-balancing-stats"    # ナレッジ「需給調整市場を統計で読む」（入口）
OCODES = ["1-0", "1-1", "2-1", "2-2", "3-1", "3-2", "4-0"]
AREAS9 = AREAS[1:]
WD_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DISCLAIM = "この見通しは、公表データから機械で計算した参考の値です。将来の値段を約束するものではなく、投資や入札の判断の助言でもありません。1か所の蓄電所の収益を示すものでもありません。"
DISCLAIM_EN = ("This outlook is a reference value calculated automatically from published data. It is not a promise of future prices, "
               "nor advice on investment or bidding decisions. It does not show the revenue of any single battery storage site.")
SRC_EN = {"eprx": "EPRX (Electric Power Reserve Exchange), “Trading results”, preliminary", "jepx": "JEPX (Japan Electric Power Exchange), “Spot market results”",
          "need": "EPRX, “Required reserve volumes”", "calendar": "Cabinet Office, “National holidays”", "wx_obs": "Japan Meteorological Agency (JMA), “Past weather data” (one station per area)",
          "wx_normal": "JMA, “Climate normals”", "wx_fcst": "JMA, “One-week weather forecast”", "outages": "JEPX power generation information system (HJKS), “Power plant outages”",
          "events": "Market calendar (dates published by the exchanges, OCCTO and the government)", "reserve": "OCCTO, “Wide-area reserve margin” (two-day-ahead plan)"}
FUEL_EN = {"火力": "Thermal", "揚水": "Pumped hydro", "原子力": "Nuclear", "その他": "Other"}


def mw(x):
    return "%sMW" % format(int(round(x)), ",") if x is not None else ""


def sgn(x, nd=0, unit=""):
    """差の見せ方: +39MW・−25MW（0 は ±0）。"""
    if x is None:
        return ""
    v = round(x, nd)
    s = format(abs(v), ",.%df" % nd)
    return ("+" if v > 0 else "−" if v < 0 else "±") + s + unit


def dw(iso, lang):
    d = datetime.date.fromisoformat(iso)
    return ("%d月%d日（%s）" % (d.month, d.day, WD_JA[d.weekday()])) if lang == "ja" else "%s (%s)" % (md_en(iso), WD_EN[d.weekday()])


def hm_of(iso):
    try:
        t = datetime.datetime.fromisoformat(iso)
        return t.date().isoformat(), "%d:%02d" % (t.hour, t.minute)
    except (TypeError, ValueError):
        return None, None


def clean_ok(*texts):
    """1行の文字が公開してはいけない語に当たらないか（当たる行は出さない＝頁ごと止めない）。"""
    return not any(re.search(rx, t or "") for t in texts for rx, _ in brp.FORBIDDEN)


def table_html(head, rows, num_from=1):
    """table() と同じ見た目で、マスに HTML（リンク）を入れられる版。文字は呼ぶ側で esc する。"""
    return ('<div class="rp-table"><table><thead><tr>' + "".join('<th scope="col">%s</th>' % c for c in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join('<%s>%s</%s>' % ("th scope=\"row\"" if j == 0 else "td", c, "th" if j == 0 else "td") for j, c in enumerate(r)) + "</tr>" for r in rows)
            + "</tbody></table></div>")


def outlook_of(d):
    """使ってよい見通し（ok・made_on が速報の日と同じ・形がそろっている）か None。"""
    o = d.get("outlook")
    if not isinstance(o, dict) or not o.get("ok") or o.get("made_on") != (d.get("_made_on") or d.get("made_on")):   # _made_on＝数字を作った日（頁の日付は前のままの日がある）
        return None
    dl = o.get("daily") or {}
    if not all(len((dl.get(c) or {}).get("fcst") or []) == 7 and (dl.get(c) or {}).get("recent") for c in OCODES if c in dl) or not any(c in dl for c in OCODES):
        return None
    return o


def src_note(o, keys, lang):
    by = {s.get("key"): s for s in (o.get("sources") or [])}
    items = []
    for k in keys:
        s = by.get(k)
        if not s or not s.get("url"):
            continue
        name = s.get("name") if lang == "ja" else SRC_EN.get(k)
        if name:
            items.append('<a href="%s" rel="noopener">%s</a>' % (esc(s["url"]), esc(name)))
    if not items:
        return ""
    return '<p class="md-note">%s%s%s</p>' % ("出典: " if lang == "ja" else "Sources: ", ("、" if lang == "ja" else "; ").join(items),
                                             "。当社集計。" if lang == "ja" else ". Aggregated by ScienceX.")


KN_ROOT = ROOT          # ナレッジの頁の有無を見る所（試験で替える）


def kl(lang, page, frag, text):
    """ナレッジへのリンク。行き先の頁（日本語は日本語・英語は英語の .html）がリポジトリにある時だけ <a>、無ければ ""（文ごと出さない）。
    ナレッジは別の PR で入るので、入った次の朝の焼きで自動でリンクが出る（月報の「この号の数字の読み方」と同じ考え）。"""
    path = kn(lang, page)
    if not os.path.isfile(os.path.join(KN_ROOT, path.lstrip("/") + ".html")):
        return ""
    return '<a href="%s">%s</a>' % (kn(lang, page, frag), esc(text))


def kn(lang, page="", frag=""):
    return "%s%s%s" % (KN if lang == "ja" else KN_EN, ("-" + page) if page else "", ("#" + frag) if frag else "")


# ------------------------------------------------------------------ 見通しの段の材料（outlook.long）と CSV の名前
LFIG_NAMES = ["l2"]   # 来週の管区×商品の格子（頁の見通しの段の下）
LONG_CSV, LONG_ACC_CSV, NEED_CSV = "balancing-outlook-long.csv", "balancing-outlook-long-accuracy.csv", "balancing-need-table.csv"
HOLIDAY_EN = {"元日": "New Year's Day", "成人の日": "Coming of Age Day", "建国記念の日": "National Foundation Day", "天皇誕生日": "Emperor's Birthday",
              "春分の日": "Vernal Equinox Day", "昭和の日": "Showa Day", "憲法記念日": "Constitution Memorial Day", "みどりの日": "Greenery Day", "こどもの日": "Children's Day",
              "海の日": "Marine Day", "山の日": "Mountain Day", "敬老の日": "Respect for the Aged Day", "秋分の日": "Autumnal Equinox Day", "スポーツの日": "Sports Day",
              "文化の日": "Culture Day", "勤労感謝の日": "Labour Thanksgiving Day", "振替休日": "Substitute holiday", "休日": "Holiday"}

def long_of(d):
    """使ってよい長い先（outlook.long・made_on が見通しと同じ日・形がそろっている）か None。"""
    o = outlook_of(d)
    L = (o or {}).get("long")
    if not isinstance(L, dict) or L.get("made_on") != o.get("made_on") or not L.get("weeks") or not L.get("national"):
        return None
    return L


def _wlab(w, lang):
    return ("%s〜%s" % (md_ja(w["from"]).replace("月", "/").replace("日", ""), md_ja(w["to"]).replace("月", "/").replace("日", ""))) if lang == "ja" else "%s–%s" % (md_en(w["from"]), md_en(w["to"]))


def _cell(p, mark=False, nd=2, lang="ja"):
    """真ん中と幅（小さい字）。値が無ければ「—」。mark＝幅が目安。"""
    if not isinstance(p, dict) or p.get("mid") is None:
        return "—"
    band = ""
    if p.get("lo80") is not None and p.get("hi80") is not None:
        band = "<small>%s%s%s</small>" % (esc(format(p["lo80"], ",.%df" % nd)), "〜" if lang == "ja" else "–", esc(format(p["hi80"], ",.%df" % nd)))
    return "%s%s%s" % (esc(format(p["mid"], ",.%df" % nd)), "※" if mark else "", band)


# ------------------------------------------------------------------ 見通し（管区ごと・当たる物だけ・ひと目で）
# 2026-11-29 中島「これ、速報じゃなくてもう見通しだよね。ただ、見通しは管区事にならないの？管区で全然予想違うよね。」
# 「もっとこの予想（速報）をわかりやすくする方法を考えて。当たらないことは出さなくていい。もっとスッとみんなが理解できて役立つように。」
# 入力は latest.json の outlook.long（show＝出す・出さないの印〔計算の側が決める〕・area・national・area_hist・table・scheduled）と outlook.daily（全国の日ごと）。
# 出すのは show の印の付いた物だけ（あす＝tomorrow・週＝weeks の数まで）。月ごと・5週より先・当たり具合の表は出さない。文は決まった型で、数字は入力のまま。
NAT = "全国"
AREA_SLUG = {"北海道": "hokkaido", "東北": "tohoku", "東京": "tokyo", "中部": "chubu", "北陸": "hokuriku", "関西": "kansai", "中国": "chugoku", "四国": "shikoku", "九州": "kyushu"}
SIMPLE_ORDER = ["1-0", "1-1", "4-0", "2-1", "2-2", "3-1", "3-2"]        # ひとこと・札の並び（一次調整力→オフライン枠→複合…）
# 札の頭の一言（専門の語を知らない人向け・2026-11-29 中島「PRTIME，ValuePressとか一般向けを多くすることにしたよね」）。応答の時間は取引所の商品の決まり
PROD_HINT = {"1-0": ("電気の乱れに10秒以内で応える力", "responds to grid swings within 10 seconds"),
             "1-1": ("一次調整力のうち、専用線なしで出す分", "the part of primary reserve offered without a dedicated line"),
             "4-0": ("一次〜三次①をまとめて1つの札で出す商品", "one bid covering primary to tertiary reserve 1"),
             "2-1": ("5分以内に応える力（周波数に合わせて）", "responds within 5 minutes, following frequency"),
             "2-2": ("5分以内に応える力（指令に合わせて）", "responds within 5 minutes, following dispatch"),
             "3-1": ("15分以内に応える力", "responds within 15 minutes"),
             "3-2": ("60分以内に応える力（太陽光などの読み違いを埋める）", "responds within 60 minutes, covering solar and other forecast errors")}
SCSS = """
#outlook .rp-body,#schedule .rp-body,#outlook .rp-table,#schedule .rp-table{max-width:1120px}
#outlook h3,#schedule h3{font-size:1.05rem;color:var(--navy);margin:22px 0 8px}
.fl-pickbox{margin:4px 0 14px;padding:12px 14px;border:1.5px solid #D2DCF2;border-radius:14px;background:#F7F9FE}
.fl-pickbox .h{font-size:.86rem;font-weight:800;color:var(--navy);margin:0 0 6px}
.fl-pick{display:none;flex-wrap:wrap;gap:6px}
.fl-js .fl-pick{display:flex}
.fl-pick button{font:inherit;font-size:.9rem;font-weight:700;padding:7px 13px;border-radius:999px;border:1.5px solid #C9CDD3;background:#fff;color:var(--navy);cursor:pointer}
.fl-pick button[aria-pressed="true"]{background:var(--navy);border-color:var(--navy);color:#fff}
.fl-lead{font-size:clamp(1.02rem,2.4vw,1.15rem);line-height:1.8;color:var(--navy);font-weight:600;margin:6px 0 12px}
.fl-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin:8px 0}
.fl-card{background:#fff;border:1px solid var(--border);border-top:4px solid #C49A3C;border-radius:12px;padding:10px 12px}
.fl-card .n{font-size:.86rem;font-weight:800;color:var(--navy);margin-bottom:4px}
.fl-card .r{font-size:.84rem;color:var(--text-2);line-height:1.6}
.fl-card .r b{font-size:1.12rem;color:var(--navy);font-variant-numeric:tabular-nums}
.fl-card .q{font-size:.78rem;color:var(--text-3);margin-top:2px}
.fl-card svg{display:block;width:100%;height:auto;margin-top:6px}
.fl-mkl{margin:6px 0 4px;font-size:.92rem;font-weight:700}
.fl-wide{margin:8px 0;overflow-x:auto}
.fl-wide svg{display:block;width:100%;min-width:520px;height:auto;background:#fff;border:1px solid var(--border);border-radius:8px}
.fl-act svg{width:100%;height:auto;background:#fff;border:1px solid var(--border);border-radius:8px}
.fl-sl{margin:6px 0 10px;padding-left:0;list-style:none;font-size:.9rem;line-height:1.7}
.fl-sl b{display:inline-block;min-width:1.4em;color:var(--navy)}
.fl-ten{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:14px 0 4px;font-size:.92rem;color:var(--navy);font-weight:700}
.fl-ten svg{width:224px;height:22px}
.fl-tip{position:fixed;z-index:50;max-width:280px;padding:6px 9px;border-radius:8px;background:#1B2A4A;color:#fff;font-size:.8rem;line-height:1.5;pointer-events:none;box-shadow:0 4px 14px rgba(0,0,0,.18)}
.fl-tl{list-style:none;margin:6px 0;padding:0;border-left:3px solid #D2DCF2}
.fl-tl li{position:relative;margin:0 0 8px;padding:2px 0 2px 16px;line-height:1.6}
.fl-tl li:before{content:"";position:absolute;left:-7px;top:9px;width:11px;height:11px;border-radius:6px;background:#C49A3C}
.fl-tl li.m{font-weight:800;color:var(--navy);padding-left:12px}
.fl-tl li.m:before{background:var(--navy);top:8px}
.fl-tl .d{display:inline-block;min-width:5.2em;font-weight:700;color:var(--navy);font-variant-numeric:tabular-nums}
.fl-tl .t{font-size:.92rem}
.fl-tl .w{display:block;font-size:.82rem;color:var(--text-2)}
.fl-ach{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;margin:8px 0 6px}
.fl-ach svg{width:100%;height:auto;background:#fff;border:1px solid var(--border);border-radius:8px}
.fl-alg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.78rem;color:var(--text-2);margin:4px 0}
.fl-alg i{display:inline-block;width:16px;height:9px;margin-right:4px;vertical-align:middle;border-radius:2px}
.fl-ad{margin:10px 0;border:1px solid var(--border);border-radius:10px;padding:6px 12px;background:#fff}
.fl-ad>summary,.fl-tb>summary{cursor:pointer;font-weight:800;color:var(--navy);padding:6px 0}
.fl-js .fl-ad{border:0;padding:0;background:none}
.fl-js .fl-ad>summary{display:none}
.fl-tb{margin:10px 0;border:1px solid var(--border);border-radius:10px;padding:4px 12px;background:#fff}
.fl-lt td small{display:block;font-size:.74rem;color:var(--text-3);white-space:nowrap}
.fl-lt th,.fl-lt td{vertical-align:top}
.fl-obox{overflow-x:auto;-webkit-overflow-scrolling:touch;max-width:100%}
.fl-ohint{display:none;font-size:.78rem;color:var(--text-3);text-align:center;margin:0 0 4px}
@media(max-width:700px){.fl-ohint{display:block}.rp-fig .fl-obox img{width:var(--mw);max-width:none}}
"""   # 見通しの段がある日だけ足す（無い日は前と同じ頁）
AREA_JS = r"""
(function(){
  var box=document.getElementById('fl-area-data'); if(!box) return;
  var D; try{D=JSON.parse(box.textContent);}catch(e){return;}
  document.documentElement.classList.add('fl-js');
  var KEY='scix-flash-area', NS='http://www.w3.org/2000/svg', JA=D.lang==='ja';
  function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a){e.setAttribute(k,a[k]);}if(p)p.appendChild(e);return e;}
  function tx(p,x,y,s,o){var t=el('text',{x:x,y:y,'font-size':(o&&o.fs)||11,fill:(o&&o.fill)||'#222B3A','text-anchor':(o&&o.a)||'start','font-weight':(o&&o.fw)||400},p);t.textContent=s;return t;}
  function md(s){var m=+s.slice(5,7),d=+s.slice(8,10);return JA?(m+'/'+d):(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m-1]+' '+d);}
  function addDays(s,k){var t=new Date(s+'T00:00:00Z');t.setUTCDate(t.getUTCDate()+k);return t.toISOString().slice(0,10);}
  function dnum(s){return Date.parse(s+'T00:00:00Z')/864e5;}
  function f2(v){return (Math.round(v*100)/100).toFixed(2);}
  function yen(v){return JA?(f2(v)+'円'):(f2(v)+' yen');}
  function svgBox(W,H,label){return el('svg',{viewBox:'0 0 '+W+' '+H,'class':'fl-svg',role:'img','aria-label':label},null);}
  function nice(top){var st=[0.1,0.2,0.25,0.5,1,2,2.5,5,10,20,25,50,100,200,250,500,1000,2000,2500,5000].filter(function(s){return top/s<=5;})[0]||10000;return [Math.ceil(top/st)*st,st];}
  function grid(svg,L,R,T,B,W,H,top,st,fmt){for(var g=0;g<=top+1e-9;g+=st){var y=T+(H-T-B)*(1-g/top);el('line',{x1:L,x2:W-R,y1:y,y2:y,stroke:'#E6E8EC','stroke-width':0.7},svg);tx(svg,L-5,y+4,fmt?fmt(g):(Math.round(g*100)/100).toString(),{fs:11,a:'end'});}}
  function tip(e,s){e.setAttribute('data-tip',s);var t=el('title',{},e);t.textContent=s;return e;}
  // 小さな札（マウスを置いた時・押した時）
  var tipEl=document.createElement('div');tipEl.className='fl-tip';tipEl.hidden=true;document.body.appendChild(tipEl);
  function showTip(ev){var t=ev.target.closest&&ev.target.closest('[data-tip]');if(!t){tipEl.hidden=true;return;}tipEl.textContent=t.getAttribute('data-tip');tipEl.hidden=false;
    var x=(ev.clientX||0)+12,y=(ev.clientY||0)+12;tipEl.style.left=Math.min(x,window.innerWidth-tipEl.offsetWidth-8)+'px';tipEl.style.top=y+'px';}
  document.addEventListener('mouseover',showTip);document.addEventListener('click',showTip);window.addEventListener('scroll',function(){tipEl.hidden=true;},{passive:true});
  // 管区の図: 直近4週の実際＋あすの幅（点とひげ）＋週ごとの幅（帯）と見通し（線）
  function chart(host,code,S){
    var W=320,H=210,L=40,R=10,T=28,B=26,hist=S.h||[],weeks=S.w||[],tom=S.t,F=weeks.length?7*weeks.length:(tom?4:0),n=hist.length+F;
    var svg=svgBox(W,H,D.names[code]+(JA?'の見通し':' outlook')); tx(svg,8,18,D.names[code],{fs:13.5,fw:700});
    var vals=[],his=[];hist.forEach(function(v){if(v!=null)vals.push(v);});weeks.forEach(function(w){vals.push(w[0],w[1]);his.push(w[2]);});if(tom){vals.push(tom[0],tom[1]);his.push(tom[2]);}
    var base=vals.length?Math.max.apply(null,vals):0,hmax=his.length?Math.max.apply(null,his):0;var nt=nice(Math.max(base*1.12,Math.min(hmax*1.05,base*2.5))||1),top=nt[0];
    function X(i){return L+(i+0.5)*(W-L-R)/n;} function Y(v){return T+(H-T-B)*(1-Math.min(v,top)/top);}
    grid(svg,L,R,T,B,W,H,top,nt[1]);
    var o=hist.length,cw=(W-L-R)/n;
    weeks.forEach(function(w,k){var x0=X(o+7*k)-cw/2,x1=X(o+7*k+6)+cw/2,lab=(JA?(k+1)+'週先 ':'Week '+(k+1)+': ')+yen(w[0])+'（'+f2(w[1])+'〜'+f2(w[2])+'）';
      tip(el('rect',{x:x0,y:Y(w[2]),width:x1-x0,height:Math.max(0.5,Y(w[1])-Y(w[2])),fill:'#C49A3C','fill-opacity':0.28,'class':'fl-band'},svg),lab);
      el('line',{x1:x0,x2:x1,y1:Y(w[0]),y2:Y(w[0]),stroke:'#B0832C','stroke-width':2.2,'class':'fl-mid'},svg);});
    if(tom){var xt=X(o),lt=(JA?'あす ':'Tomorrow: ')+yen(tom[0])+'（'+f2(tom[1])+'〜'+f2(tom[2])+'）';
      el('line',{x1:xt,x2:xt,y1:Y(tom[2]),y2:Y(tom[1]),stroke:'#8A6420','stroke-width':2,'class':'fl-tom'},svg);tip(el('circle',{cx:xt,cy:Y(tom[0]),r:4,fill:'#8A6420'},svg),lt);}
    var d='',pen=false;hist.forEach(function(v,i){if(v==null){pen=false;return;}d+=(pen?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);pen=true;});
    if(d) el('path',{d:d,fill:'none',stroke:'#1B2A4A','stroke-width':1.8,'class':'fl-hist'},svg);
    var xb=X(o)-cw/2;el('line',{x1:xb,x2:xb,y1:T,y2:H-B,stroke:'#222B3A','stroke-dasharray':'3 3','stroke-width':1},svg);
    var last=weeks.length?addDays(D.today,F):null;
    [[L,'start',S.d0],[xb,'middle',D.today],[W-R,'end',last]].forEach(function(q){if(q[2])tx(svg,q[0],H-8,md(q[2]),{fs:11.5,a:q[1]});});
    host.appendChild(svg);
  }
  // 管区どうしを比べる図: 横に全国＋9管区、点＝これから1週間の見通し、縦の線＝幅。選んだ管区を濃く
  function cmp(sel){
    var host=document.querySelector('.fl-cmp');if(!host||!D.cmp)return;host.innerHTML='';var keys=['all'].concat(D.slugs);
    D.codes.forEach(function(c){var C=D.cmp[c];if(!C)return;var W=320,H=200,L=36,R=6,T=26,B=30,n=keys.length;
      var svg=svgBox(W,H,D.names[c]+(JA?'：管区どうしの比べ':': by area'));tx(svg,8,18,D.names[c],{fs:13.5,fw:700});
      var vals=[],his=[];keys.forEach(function(k){var v=C[k];if(v){vals.push(v[0],v[1]);his.push(v[2]);}});if(!vals.length)return;
      var base=Math.max.apply(null,vals),nt=nice(Math.max(base*1.12,Math.min(Math.max.apply(null,his)*1.05,base*2.5))),top=nt[0];
      function X(i){return L+(i+0.5)*(W-L-R)/n;} function Y(v){return T+(H-T-B)*(1-Math.min(v,top)/top);}
      grid(svg,L,R,T,B,W,H,top,nt[1]);var nat=C.all;if(nat)el('line',{x1:L,x2:W-R,y1:Y(nat[0]),y2:Y(nat[0]),stroke:'#C49A3C','stroke-dasharray':'4 3','stroke-width':1.2},svg);
      keys.forEach(function(k,i){var v=C[k],on=(k===sel),col=k==='all'?'#B0832C':(on?'#1B2A4A':'#9AA3B5');
        tx(svg,X(i),H-12,D.short[k],{fs:on?11.5:10.5,fw:on?700:400,a:'middle',fill:on?'#1B2A4A':'#555E6E'});if(!v)return;
        el('line',{x1:X(i),x2:X(i),y1:Y(v[2]),y2:Y(v[1]),stroke:col,'stroke-width':on?3:2,'class':'fl-cr'},svg);
        tip(el('circle',{cx:X(i),cy:Y(v[0]),r:on?5:3.8,fill:col,'class':'fl-cp'},svg),D.full[k]+' '+yen(v[0])+'（'+f2(v[1])+'〜'+f2(v[2])+'）');});
      host.appendChild(svg);});
  }
  // これから決まっている事: 日付の軸の上の印（年表）＋大きい停止の横棒
  function timeline(host,S){
    var items=S.items||[],outs=S.out||[],W=640,L=12,R=12,T=22,lane=22,nl=Math.min(outs.length,10),H=T+52+(nl?nl*lane+14:0)+24;
    var svg=svgBox(W,H,JA?'これから決まっている事の年表':'Timeline of scheduled items');var t0=dnum(D.today),t1=t0+90;
    function X(s){return L+(W-L-R)*Math.max(0,Math.min(1,(dnum(s)-t0)/(t1-t0)));}
    var axisY=T+24;el('line',{x1:L,x2:W-R,y1:axisY,y2:axisY,stroke:'#9AA3B5','stroke-width':1.2},svg);
    for(var k=0;k<4;k++){var m=new Date((t0+1)*864e5);m.setUTCDate(1);m.setUTCMonth(m.getUTCMonth()+k+1);var s=m.toISOString().slice(0,10);if(dnum(s)>t1)break;
      el('line',{x1:X(s),x2:X(s),y1:T,y2:H-20,stroke:'#E6E8EC','stroke-width':1},svg);tx(svg,X(s)+3,T+8,JA?(+s.slice(5,7))+'月':md(s).split(' ')[0],{fs:11,fw:700,fill:'#6B7280'});}
    tx(svg,L,H-6,md(D.today),{fs:11});tx(svg,W-R,H-6,md(addDays(D.today,90)),{fs:11,a:'end'});
    var cols={need:'#1B2A4A',rule:'#7A5C9E',cap:'#7A5C9E',holiday:'#C49A3C',auction:'#2F9E8F'},prevX=-99,up=0;
    items.forEach(function(it,i){var x=X(it.d);up=(x-prevX<18)?(up+1)%2:0;prevX=x;var y=axisY+(up?18:0);
      var g=tip(el('g',{'class':'fl-tlm'},svg),md(it.d)+' '+it.t+(it.w?('：'+it.w):''));el('circle',{cx:x,cy:y,r:8,fill:cols[it.k]||'#555E6E'},g);
      var n=el('text',{x:x,y:y+3.5,'font-size':10,'text-anchor':'middle',fill:'#fff','font-weight':700},g);n.textContent=String(i+1);});
    outs.slice(0,10).forEach(function(o,j){var y=axisY+40+j*lane,x0=X(o.s),x1=Math.max(x0+3,X(o.e||addDays(D.today,90)));
      tip(el('rect',{x:x0,y:y-7,width:x1-x0,height:12,rx:3,fill:'#8A94A8','class':'fl-ob'},svg),o.t+'（'+md(o.s)+'〜'+(o.e?md(o.e):'')+'）');
      tx(svg,Math.min(x1+4,W-140),y+3.5,o.l,{fs:10.5,fill:'#222B3A'});});
    host.appendChild(svg);
  }
  // 必要量の表の月替わり: 前の月と次の月の棒（商品ごと）・差を棒の上に
  function needbars(host,N){
    if(!N||!N.rows||!N.rows.length)return;var W=640,H=230,L=46,R=8,T=34,B=40,n=N.rows.length;
    var svg=svgBox(W,H,JA?'必要量の表の月替わり':'Requirement table switch');tx(svg,8,16,N.title,{fs:12.5,fw:700});
    var mx=0;N.rows.forEach(function(r){mx=Math.max(mx,r[1],r[2]);});var nt=nice(mx*1.18||1),top=nt[0];function Y(v){return T+(H-T-B)*(1-v/top);}
    grid(svg,L,R,T,B,W,H,top,nt[1],function(g){return Math.round(g).toLocaleString();});var gw=(W-L-R)/n,bw=Math.min(28,gw*0.32);
    N.rows.forEach(function(r,i){var cx=L+gw*(i+0.5);
      tip(el('rect',{x:cx-bw-2,y:Y(r[1]),width:bw,height:H-B-Y(r[1]),fill:'#B8BDC6','class':'fl-nb'},svg),r[0]+' '+N.from+' '+Math.round(r[1]).toLocaleString()+'MW');
      tip(el('rect',{x:cx+2,y:Y(r[2]),width:bw,height:H-B-Y(r[2]),fill:'#1B2A4A','class':'fl-nb'},svg),r[0]+' '+N.to+' '+Math.round(r[2]).toLocaleString()+'MW');
      var dv=Math.round(r[2]-r[1]);tx(svg,cx+2+bw/2,Y(r[2])-4,(dv>0?'+':dv<0?'−':'±')+Math.abs(dv).toLocaleString(),{fs:10.5,a:'middle',fw:700,fill:dv>0?'#B0832C':'#3A6EA5'});
      tx(svg,cx,H-B+14,r[3],{fs:10.5,a:'middle'});});
    var lg=el('g',{},svg);el('rect',{x:W-210,y:8,width:10,height:10,fill:'#B8BDC6'},lg);tx(lg,W-196,17,N.from,{fs:10.5});el('rect',{x:W-110,y:8,width:10,height:10,fill:'#1B2A4A'},lg);tx(lg,W-96,17,N.to,{fs:10.5});
    host.appendChild(svg);
  }
  // 点の図（実績の段）: 横に項目、点＝期間ごとの値
  function dots(host,P){
    var W=640,H=230,L=44,R=8,T=34,B=46,n=P.cats.length;var svg=svgBox(W,H,P.title);tx(svg,8,16,P.title,{fs:12.5,fw:700});
    var mx=0;P.series.forEach(function(s){s.v.forEach(function(v){if(v!=null)mx=Math.max(mx,v);});});var nt=nice(mx*1.12||1),top=nt[0];function Y(v){return T+(H-T-B)*(1-v/top);}
    grid(svg,L,R,T,B,W,H,top,nt[1]);if(P.ref){el('line',{x1:L,x2:W-R,y1:Y(P.ref),y2:Y(P.ref),stroke:'#222B3A','stroke-dasharray':'4 3'},svg);}
    var gw=(W-L-R)/n;P.cats.forEach(function(c,i){var cx=L+gw*(i+0.5);tx(svg,cx,H-B+14,c,{fs:10,a:'middle'});
      P.series.forEach(function(s,j){var v=s.v[i];if(v==null)return;var x=cx+(j-(P.series.length-1)/2)*Math.min(12,gw/4);
        tip(el('circle',{cx:x,cy:Y(v),r:4.2,fill:s.c,'class':'fl-dp'},svg),c+' '+s.n+' '+P.fmt.replace('{v}',(Math.round(v*100)/100).toString()));});});
    var lx=L;P.series.forEach(function(s){el('circle',{cx:lx+5,cy:H-12,r:4.5,fill:s.c},svg);var t=tx(svg,lx+13,H-8,s.n,{fs:10.5});lx+=Math.max(90,s.n.length*(JA?11:6.2)+30);});
    host.appendChild(svg);
  }
  // 線の図（日ごとの数字）
  function lines(host,P){
    var W=320,H=190,L=40,R=8,T=26,B=24,n=P.x.length;var svg=svgBox(W,H,P.title);tx(svg,8,17,P.title,{fs:12.5,fw:700});
    var mx=0;P.series.forEach(function(s){s.v.forEach(function(v){if(v!=null)mx=Math.max(mx,v);});});var nt=nice(mx*1.12||1),top=nt[0];
    function X(i){return L+(i+0.5)*(W-L-R)/Math.max(n,1);} function Y(v){return T+(H-T-B)*(1-v/top);}
    grid(svg,L,R,T,B,W,H,top,nt[1]);
    P.series.forEach(function(s){var d='',pen=false;s.v.forEach(function(v,i){if(v==null){pen=false;return;}d+=(pen?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);pen=true;
        tip(el('circle',{cx:X(i),cy:Y(v),r:2.4,fill:s.c,'class':'fl-lp'},svg),md(P.x[i])+' '+s.n+' '+P.fmt.replace('{v}',(Math.round(v*100)/100).toString()));});
      if(d)el('path',{d:d,fill:'none',stroke:s.c,'stroke-width':1.7},svg);});
    if(n){tx(svg,L,H-8,md(P.x[0]),{fs:11});tx(svg,W-R,H-8,md(P.x[n-1]),{fs:11,a:'end'});}
    if(P.series.length>1){var lx=L+60;P.series.forEach(function(s){el('rect',{x:lx,y:H-17,width:10,height:3,fill:s.c},svg);tx(svg,lx+13,H-13,s.n,{fs:9.5});lx+=s.n.length*(JA?10:5.6)+24;});}
    host.appendChild(svg);
  }
  var drawn={};
  function draw(slug){if(drawn[slug])return;drawn[slug]=1;var A=D.areas[slug];if(A){var host=document.querySelector('.fl-ach[data-area="'+slug+'"]');if(host)D.codes.forEach(function(c){if(A[c])chart(host,c,A[c]);});}
    var S=(D.sched||{})[slug];if(S){var h1=document.querySelector('.fl-tlc[data-area="'+slug+'"]');if(h1)timeline(h1,S);var h2=document.querySelector('.fl-nbc[data-area="'+slug+'"]');if(h2)needbars(h2,S.need);}}
  function pick(slug){
    if(!D.areas[slug])slug='all';
    document.querySelectorAll('.fl-pick button').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-area')===slug?'true':'false');});
    document.querySelectorAll('.fl-nat').forEach(function(e){e.hidden=slug!=='all';});
    document.querySelectorAll('.fl-ad').forEach(function(e){var on=e.getAttribute('data-area')===slug;e.hidden=!on;if(on)e.open=true;});
    draw(slug);cmp(slug);
  }
  (D.act||[]).forEach(function(P){var h=document.querySelector('.fl-act[data-k="'+P.k+'"]');if(!h)return;(P.kind==='dots'?dots:lines)(h,P);});
  var q=null;try{q=new URLSearchParams(location.search).get('area');}catch(e){}
  var s=q;if(!s){try{s=localStorage.getItem(KEY);}catch(e){}}
  pick(s||'all');
  document.querySelectorAll('.fl-pick button').forEach(function(b){b.addEventListener('click',function(){
    var slug=b.getAttribute('data-area');var y=window.scrollY;pick(slug);
    try{localStorage.setItem(KEY,slug);}catch(e){}
    try{var u=new URL(location.href);if(slug==='all')u.searchParams.delete('area');else u.searchParams.set('area',slug);history.replaceState(null,'',u.toString());}catch(e){}
    window.scrollTo(0,y);});});
})();
"""


def simple_of(d):
    """見通しの段を出してよいか（見通しが今日の物・long が今日の物・出す印 show がある）。返り: long か None。"""
    L = long_of(d)
    if not L or not isinstance(L.get("show"), dict) or not L["show"] or not isinstance(L.get("area"), dict):
        return None
    return L


def _sh(L, c, a):
    s = ((L.get("show") or {}).get(c) or {}).get(a) or {}
    try:
        w = max(0, min(4, int(s.get("weeks") or 0)))
    except (TypeError, ValueError):
        w = 0
    return bool(s.get("tomorrow")), w


def _ok(p):
    return isinstance(p, dict) and p.get("mid") is not None and p.get("lo80") is not None and p.get("hi80") is not None


def series(d, L, c, a):
    """商品 c・管区 a（全国は NAT）の出す物: tom（あす）・days（日ごと7日・あすを出す時だけ）・weeks（[(区切り, 値段)]・show の数まで）・hist（直近28日）・r7（直近1週間の実際）。"""
    tom_ok, nw = _sh(L, c, a)
    o = outlook_of(d)
    if a == NAT:
        dd = (o.get("daily") or {}).get(c) or {}
        hist = [r.get("price") for r in (dd.get("recent") or [])][-28:]
        d0 = ((dd.get("recent") or [{}])[-len(hist)] or {}).get("date") if hist else None
        days = [(x.get("date"), x.get("price") or {}) for x in dd.get("fcst") or []]
        wk = ((L.get("national") or {}).get(c) or {}).get("weeks") or []
    else:
        H = ((L.get("area_hist") or {}).get(c) or {}).get(a) or {}
        hist, d0 = list(H.get("prices") or []), H.get("from")
        X = ((L.get("area") or {}).get(c) or {}).get(a) or {}
        days = [(x.get("date"), x.get("price") or {}) for x in X.get("days") or []]
        wk = X.get("weeks") or []
    wmap = {w.get("k"): w for w in L.get("weeks") or []}
    weeks = []
    for x in sorted(wk, key=lambda x: x.get("k") or 99):
        k = x.get("k")
        if k is None or k > nw or k != len(weeks) + 1 or k not in wmap or not _ok(x.get("price")):
            break
        weeks.append((wmap[k], x["price"]))
    tom = days[0][1] if tom_ok and days and _ok(days[0][1]) else None
    r7 = [v for v in hist[-7:] if v is not None]
    return {"tom": tom, "days": [x for x in days if _ok(x[1])] if tom else [], "weeks": weeks, "hist": hist, "d0": d0, "r7": (sum(r7) / len(r7)) if r7 else None}


def _r(v, nd=2):
    return format(v, ",.%df" % nd)


def _rng(p, lang, nd=2):
    return ("%s〜%s円" if lang == "ja" else "%s–%s yen") % (_r(p["lo80"], nd), _r(p["hi80"], nd))


def holiday_gap(d, S):
    """三次②で休日の足し引きが採られている時、日ごとの見通しで、土日・祝日が平日よりどれだけ低いか（円・その日ごとの見通しの数字から）。無ければ None。"""
    o = outlook_of(d)
    if "cal_off" not in ((((o.get("daily") or {}).get("3-2") or {}).get("method") or {}).get("adj") or []):
        return None
    hol = {f.get("date"): bool(f.get("holiday")) for f in (((o.get("daily") or {}).get("3-2") or {}).get("fcst") or [])}
    a = [p["mid"] for dt, p in S["days"] if hol.get(dt) is False]
    b = [p["mid"] for dt, p in S["days"] if hol.get(dt) is True]
    if not a or not b:
        return None
    g = sum(a) / len(a) - sum(b) / len(b)
    return g if g >= 0.05 else None


def spark(S, w=200, h=44):
    """札の小さな線（直近4週の実際＋これからの幅）。台本が動かなくても見える（頁に書いた SVG）。"""
    hist, weeks, tom = S["hist"], S["weeks"], S["tom"]
    F = 7 * len(weeks) if weeks else (4 if tom else 0)     # あすだけの時も、右に少し場所を取る（点が端に寄らないように）
    n = len(hist) + F
    if not n:
        return ""
    vals = [v for v in hist if v is not None] + [p["mid"] for _, p in weeks] + [p["lo80"] for _, p in weeks] + ([tom["mid"], tom["lo80"]] if tom else [])
    his = [p["hi80"] for _, p in weeks] + ([tom["hi80"]] if tom else [])
    if not vals:
        return ""
    base = max(vals)
    top = max(base * 1.1, min(max(his or [0]) * 1.03, base * 2.5)) or 1.0
    X = lambda i: 2 + (i + 0.5) * (w - 4) / n  # noqa: E731
    Y = lambda v: 3 + (h - 6) * (1 - min(v, top) / top)  # noqa: E731
    out = ['<svg viewBox="0 0 %d %d" aria-hidden="true">' % (w, h)]
    o, cw = len(hist), (w - 4) / n
    for k, (_, p) in enumerate(weeks):
        x0, x1 = X(o + 7 * k) - cw / 2, X(o + 7 * k + 6) + cw / 2
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#C49A3C" fill-opacity="0.3"/>' % (x0, Y(p["hi80"]), x1 - x0, max(0.5, Y(p["lo80"]) - Y(p["hi80"]))))
        out.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" stroke="#B0832C" stroke-width="1.8"/>' % (x0, x1, Y(p["mid"]), Y(p["mid"])))
    if tom:
        out.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" stroke="#8A6420" stroke-width="1.6"/><circle cx="%.1f" cy="%.1f" r="2.4" fill="#8A6420"/>' % (
            X(o), X(o), Y(tom["hi80"]), Y(tom["lo80"]), X(o), Y(tom["mid"])))
    seg, pts = [], []
    for i, v in enumerate(hist):
        if v is None:
            if len(pts) > 1:
                seg.append(pts)
            pts = []
            continue
        pts.append("%.1f,%.1f" % (X(i), Y(v)))
    if len(pts) > 1:
        seg.append(pts)
    out += ['<polyline points="%s" fill="none" stroke="#1B2A4A" stroke-width="1.4"/>' % " ".join(p) for p in seg]
    out.append('<line x1="%.1f" x2="%.1f" y1="2" y2="%d" stroke="#6B7280" stroke-dasharray="2 2" stroke-width="0.8"/>' % (X(o) - cw / 2, X(o) - cw / 2, h - 2))
    out.append("</svg>")
    return "".join(out)


def area_name(a, lang):
    return (a if a != NAT else "全国") if lang == "ja" else (AREA_EN.get(a) or "Japan (national)")


def simple_block(d, L, lang, a):
    """1つの管区（全国を含む）の見通しの中身: ひとこと・札・図の置き場・折りたたみの表。返り: (HTML, 図の数字)。"""
    J = lang == "ja"
    pn = (lambda c: PROD_JA.get(c, c)) if J else (lambda c: PROD_EN[c])
    an = area_name(a, lang)
    codes = [c for c in SIMPLE_ORDER if c in (L.get("show") or {})]
    S = {c: series(d, L, c, a) for c in codes}
    shown = [c for c in codes if S[c]["tom"] or S[c]["weeks"]]
    hidden = [c for c in codes if c not in shown]
    out = []
    # ひとこと（出せる商品の先頭の1〜2つ）
    lead = []
    for i, c in enumerate(shown[:2]):
        s = S[c]
        w1 = s["weeks"][0][1] if s["weeks"] else None
        if J:
            head = ("%sの%sは、" % (an, pn(c))) if i == 0 else "%sは、" % pn(c)
            bits = []
            if s["tom"]:
                bits.append("あす %s円前後（%s）" % (_r(s["tom"]["mid"], 1), _rng(s["tom"], lang, 1)))
            if w1:
                bits.append("これから1週間%s %s円前後（%s）" % ("も" if s["tom"] else "", _r(w1["mid"], 1), _rng(w1, lang, 1)))
            t = head + "、".join(bits) + "の見通しです。"
            if s["r7"] is not None:
                t += "直近1週間の実際は %s円でした。" % _r(s["r7"])
        else:
            head = ("In %s, %s is expected " % (an, pn(c).lower() if c != "1-0" else "primary reserve")) if i == 0 else "%s is expected " % pn(c)
            bits = []
            if s["tom"]:
                bits.append("around %s yen tomorrow (%s)" % (_r(s["tom"]["mid"], 1), _rng(s["tom"], lang, 1)))
            if w1:
                bits.append("around %s yen over the next week (%s)" % (_r(w1["mid"], 1), _rng(w1, lang, 1)))
            t = head + " and ".join(bits) + "."
            if s["r7"] is not None:
                t += " The past week averaged %s yen." % _r(s["r7"])
        lead.append(t)
    if lead:
        out.append('<p class="fl-lead">%s</p>' % esc("".join(lead) if J else " ".join(lead)))
    else:
        out.append('<p class="fl-lead">%s</p>' % esc(("%sは、いま見通しを出している商品がありません。" % an) if J else "No outlook is shown for %s at the moment." % an))
    # 札
    cards = []
    for c in shown:
        s = S[c]
        rows = []
        if s["tom"]:
            rows.append('<div class="r">%s <b>%s円</b>（%s）</div>' % (esc("あす" if J else "Tomorrow"), esc(_r(s["tom"]["mid"])), esc(_rng(s["tom"], lang))) if J else
                        '<div class="r">%s <b>%s yen</b> (%s)</div>' % (esc("Tomorrow"), esc(_r(s["tom"]["mid"])), esc(_rng(s["tom"], lang))))
        if s["weeks"]:
            p = s["weeks"][0][1]
            rows.append('<div class="r">%s <b>%s円</b>（%s）</div>' % (esc("これから1週間"), esc(_r(p["mid"])), esc(_rng(p, lang))) if J else
                        '<div class="r">%s <b>%s yen</b> (%s)</div>' % (esc("Next week"), esc(_r(p["mid"])), esc(_rng(p, lang))))
        if s["r7"] is not None:
            rows.append('<div class="q">%s</div>' % esc(("直近1週間の実際 %s円" if J else "Past week, actual: %s yen") % _r(s["r7"])))
        if c == "3-2" and s["tom"]:
            g = holiday_gap(d, s)
            if g is not None:
                rows.append('<div class="q">%s</div>' % esc(("土日・祝日は平日より約%s円低い見込み" if J else "Weekends and holidays: about %s yen lower than weekdays") % _r(g, 1)))
        cards.append('<div class="fl-card"><div class="n">%s</div><div class="q">%s</div>%s%s</div>' % (esc(pn(c)), esc(PROD_HINT[c][0 if J else 1]), "".join(rows), spark(s)))
    if cards:
        out.append('<div class="fl-cards">%s</div>' % "".join(cards))
    out.append(market_link(a, lang))
    if hidden:
        out.append('<p class="md-note">%s</p>' % esc(("%sで見通しを出していない商品: %s（過去の試しで幅が当たらなかったため）" % (an, "・".join(pn(c) for c in hidden))) if J else
                                                     "Products without an outlook for %s: %s (their ranges did not hold in past tests)." % (an, ", ".join(pn(c) for c in hidden))))
    # 図の置き場（台本が描く）
    slug = "all" if a == NAT else AREA_SLUG[a]
    if shown:
        out.append('<div class="fl-alg"><span><i style="background:#1B2A4A"></i>%s</span><span><i style="background:rgba(196,154,60,.28)"></i>%s</span><span><i style="background:#8A6420;width:6px;border-radius:3px"></i>%s</span><span>%s</span></div>' %
                   tuple(esc(x) for x in (("実際（直近4週）", "これからの見通しと幅（1週ずつ）", "あすの見通しと幅", "破線＝今日") if J else
                                          ("Actual (last 4 weeks)", "Outlook and range (week by week)", "Tomorrow's outlook and range", "dashed line = today"))))
        out.append('<div class="fl-ach" data-area="%s"></div>' % slug)
    data = {}
    for c in shown:
        s = S[c]
        data[c] = {"h": s["hist"], "d0": s["d0"], "t": [s["tom"]["mid"], s["tom"]["lo80"], s["tom"]["hi80"]] if s["tom"] else None,
                   "w": [[p["mid"], p["lo80"], p["hi80"]] for _, p in s["weeks"]]}
    return "\n".join(out), data


def market_counts(root=None):
    """公開一覧 projects.json（公開の項目だけ・market-data の頁と同じ物）の管区ごとの件数と合計。読めなければ ({}, None)。"""
    try:
        ps = json.load(open(os.path.join(root or ROOT, "projects.json"), encoding="utf-8")).get("projects", [])
    except (OSError, ValueError):
        return {}, None
    by = {}
    for x in ps:
        by[x.get("area")] = by.get(x.get("area"), 0) + 1
    return by, len(ps)


def market_link(a, lang):
    """管区の売り案件への結び（蓄電所マーケット・登録なしで一覧）。住所は market-data の頁の管区の入口と同じ形。件数は公開一覧から取れる時だけ。価格・案件名は書かない。"""
    J = lang == "ja"
    by, tot = market_counts()
    n = tot if a == NAT else by.get(a)
    if J:
        url = MARKET + "/" if a == NAT else "%s/catalog/area/%s" % (MARKET, AREA_SLUG[a])
        txt = ("売りに出ている蓄電所を見る" if a == NAT else "%sエリアで売りに出ている蓄電所を見る" % a) + "（%s蓄電所マーケット・登録なしで一覧）" % ("%d件・" % n if n else "")
    else:
        url = MARKET + "/en"
        txt = ("See battery storage projects for sale" if a == NAT else "See battery storage projects for sale in %s" % AREA_EN[a]) + " (%sChikudensho Market, no sign-up)" % ("%d listed, " % n if n else "")
    return '<p class="fl-mkl"><a href="%s" target="_top" data-cta="body" data-cta-target="market">%s</a></p>' % (esc(url), esc(txt))


def sched_data(d, L, lang, a):
    """これから決まっている事（事実だけ・3か月先まで）。年表の印（items）・大きい停止の横棒（out）・必要量の表の月替わりの棒（need）と、図の下の短い箇条。
    印は、その管区の必要量の表の月替わりと決まりの変わり目・祝日と年末年始・入札の日程（多くて8つ）。停止はその管区の物（全国は全部）。"""
    J = lang == "ja"
    pn = (lambda c: PROD_JA.get(c, c)) if J else (lambda c: PROD_EN[c])
    sn = {"1-0": "一次", "1-1": "オフライン枠", "2-1": "二次①", "2-2": "二次②", "3-1": "三次①", "3-2": "三次②", "4-0": "複合"} if J else \
         {"1-0": "Primary", "1-1": "Offline", "2-1": "Second. 1", "2-2": "Second. 2", "3-1": "Tert. 1", "3-2": "Tert. 2", "4-0": "Composite"}
    o = outlook_of(d)
    today = o["made_on"]
    lim = (datetime.date.fromisoformat(today) + datetime.timedelta(days=90)).isoformat()
    an = area_name(a, lang)
    T = L.get("table") or {}
    key = NAT if a == NAT else a
    months = sorted({x.get("month") for c in T for x in ((T.get(c) or {}).get(key) or []) if x.get("month")})
    items, need = [], None
    for i in range(1, len(months)):
        day = months[i] + "-01"
        if not (today < day <= lim):
            continue
        rows = []
        for c in OCODES:
            tv = {x.get("month"): x.get("mw") for x in ((T.get(c) or {}).get(key) or [])}
            if tv.get(months[i]) is not None and tv.get(months[i - 1]) is not None:
                rows.append([pn(c), tv[months[i - 1]], tv[months[i]], sn[c]])
        if not rows:
            continue
        what = ("、".join("%s %s" % (r[3], sgn(r[2] - r[1], 0, "MW")) for r in rows)) if J else ", ".join("%s %s" % (r[3], sgn(r[2] - r[1], 0, " MW")) for r in rows)
        items.append({"d": day, "k": "need", "t": ("%sの必要量の表が%sの値に替わる" % (an, mon_ja(months[i]))) if J else "%s requirement table switches to %s" % (an, mon_en(months[i])),
                      "w": what, "u": "https://www.eprx.or.jp/information/requirements_table.php"})
        if need is None:
            need = {"title": ("%sの必要量の表: %s → %s（MW・コマ平均）" % (an, mon_ja(months[i - 1]), mon_ja(months[i]))) if J else
                    "%s requirement table: %s → %s (MW, slot average)" % (an, mon_en(months[i - 1]), mon_en(months[i])),
                    "from": mon_ja(months[i - 1]) if J else mon_en(months[i - 1]), "to": mon_ja(months[i]) if J else mon_en(months[i]),
                    "rows": [[r[0], round(r[1], 1), round(r[2], 1), r[3]] for r in rows]}
    out = []
    for x in L.get("scheduled") or []:
        dt, k, ttl = x.get("date") or "", x.get("kind"), x.get("title") or ""
        if not (today <= dt <= lim) or not clean_ok(ttl, x.get("source_url")) or k == "need":
            continue
        e = x.get("effect") or {}
        if k == "outage":
            m = re.search(r"（([^（）]+)）$", ttl)
            ar = m.group(1) if m else None
            if (a != NAT and ar != a) or not e.get("mw"):
                continue
            lab = ("%s %s・%s" % (ar or "", e.get("fuel") or "", mw(e["mw"]))) if J else "%s %s, %s" % (AREA_EN.get(ar, ""), FUEL_EN.get(e.get("fuel"), "Power"), mw(e["mw"]).replace("MW", " MW"))
            out.append({"s": dt, "e": e.get("end_planned"), "mw": e["mw"], "t": (ttl if J else "Large power plant outage, " + lab), "l": lab})
        elif k in ("holiday", "rule", "cap", "auction"):
            if J:
                t2 = ttl
            elif k == "holiday":
                t2 = "Year-end and New Year holidays" if "年末年始" in ttl else HOLIDAY_EN.get(ttl, "Public holiday")
            elif k == "auction":
                t2 = ("Long-Term Decarbonization Auction: " + ("registration of expected capacity" if "登録" in ttl else "bidding window" if "応札" in ttl else "schedule")) if "長期脱炭素" in ttl else "Auction schedule"
            elif k == "cap":
                t2 = "Price cap change"
            else:
                t2 = "Tertiary reserve 2: monthly requirement table and procurement reduction coefficients take effect" if "三次②" in ttl else "Rule change"
            items.append({"d": dt, "k": k, "t": t2, "w": "", "u": x.get("source_url") or ""})
    items = sorted(items, key=lambda x: (x["d"], x["k"] != "need"))[:8]
    out.sort(key=lambda x: (x["s"], -x["mw"]))
    return {"items": items, "out": out[:10], "need": need}


def sched_list(S, lang):
    """図の下の短い箇条（印の番号と同じ順）。表にしない。"""
    J = lang == "ja"
    li = []
    for i, x in enumerate(S["items"], 1):
        li.append('<li><b>%d</b> %s %s%s%s</li>' % (i, esc(md_ja(x["d"]) if J else md_en(x["d"])), esc(x["t"]), ("（%s）" % esc(x["w"])) if (x["w"] and J) else (" (%s)" % esc(x["w"])) if x["w"] else "",
                                                   (' <a href="%s" rel="noopener">%s</a>' % (esc(x["u"]), esc("出どころ" if J else "source (Japanese)"))) if x["u"] else ""))
    for x in S["out"]:
        li.append('<li>%s %s%s</li>' % (esc(("%s〜%s" % (md_ja(x["s"]), md_ja(x["e"]) if x.get("e") else "未定")) if J else "%s–%s" % (md_en(x["s"]), md_en(x["e"]) if x.get("e") else "open")),
                                        esc(("大きい発電所の停止の計画: " if J else "Planned outage: ") + x["l"]), ""))
    return '<ul class="fl-sl">%s</ul>' % "".join(li) if li else "<p>%s</p>" % esc("いま載せる予定はありません。" if J else "Nothing scheduled to list.")


def sched_block(S, lang, slug):
    J = lang == "ja"
    return ('<div class="fl-alg"><span><i style="background:#1B2A4A"></i>%s</span><span><i style="background:#7A5C9E"></i>%s</span><span><i style="background:#C49A3C"></i>%s</span><span><i style="background:#2F9E8F"></i>%s</span><span><i style="background:#8A94A8"></i>%s</span></div>' %
            tuple(esc(x) for x in (("必要量の表", "決まり", "祝日・年末年始", "入札の日程", "大きい発電所の停止（始まり〜終わり）") if J else
                                   ("Requirement tables", "Rules", "Holidays", "Auctions", "Large plant outages (start to end)")))
            + '<div class="fl-wide fl-tlc" data-area="%s"></div>' % slug + sched_list(S, lang)
            + ('<div class="fl-wide fl-nbc" data-area="%s"></div>' % slug if S.get("need") else ""))


def simple_sections(d, lang, figs, ver):
    """見通しの段（#outlook・中に #accuracy）と、これから決まっている事（#schedule・中に #drivers）。返り: ([(id, 題, 中身)], 台本の HTML)。"""
    J = lang == "ja"
    L = simple_of(d)
    o = outlook_of(d)
    base = PATH if J else PATH_EN
    btn = ['<button type="button" data-area="all" aria-pressed="true">%s</button>' % esc("全国" if J else "Japan")]
    btn += ['<button type="button" data-area="%s" aria-pressed="false">%s</button>' % (slug, esc(a if J else AREA_EN[a])) for a, slug in AREA_SLUG.items()]
    p = ['<div class="fl-pickbox" id="area-pick"><p class="h">%s</p><div class="fl-pick" role="group" aria-label="%s">%s</div><noscript><p class="md-note">%s</p></noscript></div>' % (
        esc("管区（エリア）を選ぶ" if J else "Choose an area"), esc("管区" if J else "Area"), "".join(btn),
        esc("管区ごとの見通しは、下の「◯◯の見通し」を開くと見られます。" if J else "Open “… outlook” below to see each area."))]
    p.append('<p class="md-note">%s</p>' % esc("値段は、取引所で決まった1日の平均の落札価格です（1kWの力を30分のあいだ用意しておく対価・円/kW・30分）。" if J else
                                               "Prices are the day's average winning price on the exchange (payment for keeping 1 kW available for 30 minutes, yen/kW per 30 min)."))
    data = {"lang": lang, "today": o["made_on"], "names": {c: (PROD_JA.get(c, c) if J else PROD_EN[c]) for c in SIMPLE_ORDER}, "codes": SIMPLE_ORDER, "areas": {}}
    html_nat, data["areas"]["all"] = simple_block(d, L, lang, NAT)
    p.append('<div class="fl-nat">%s</div>' % html_nat)
    for a, slug in AREA_SLUG.items():
        h, data["areas"][slug] = simple_block(d, L, lang, a)
        p.append('<details class="fl-ad" data-area="%s"><summary>%s</summary>%s</details>' % (slug, esc(("%sの見通し" % a) if J else "%s outlook" % AREA_EN[a]), h))
    # 管区どうしを比べる図（2026-11-29 中島「これもグラフにして」）: これから1週間の見通しを、商品ごとに全国＋9管区で並べる。出さない管区は空ける
    keys = [NAT] + list(AREA_SLUG)
    cmpd, rows = {}, []
    for c in SIMPLE_ORDER:
        if c not in (L.get("show") or {}):
            continue
        cells, cm = [], {}
        for a in keys:
            s = series(d, L, c, a)
            pw = s["weeks"][0][1] if s["weeks"] else None
            cm["all" if a == NAT else AREA_SLUG[a]] = [pw["mid"], pw["lo80"], pw["hi80"]] if pw else None
            cells.append(_cell(pw, lang=lang) if pw else "")
        if any(cells):
            cmpd[c] = cm
            rows.append([esc(PROD_JA.get(c, c) if J else PROD_EN[c])] + cells)
    if cmpd:
        w1 = L["weeks"][0]
        p.append("<h3>%s</h3>" % esc(("管区どうしを比べる（これから1週間・%s）" % _wlab(w1, "ja")) if J else "Comparing areas (next week, %s)" % _wlab(w1, "en")))
        p.append('<div class="fl-alg"><span><i style="background:#9AA3B5"></i>%s</span><span><i style="background:#1B2A4A"></i>%s</span><span><i style="background:#B0832C"></i>%s</span><span>%s</span></div>' %
                 tuple(esc(x) for x in (("管区の見通しと幅", "選んだ管区", "全国（点線も）", "点や線の無い管区は、見通しを出していない所") if J else
                                        ("Area outlook and range", "Chosen area", "Japan (also the dotted line)", "no dot = no outlook shown for that area"))))
        p.append('<div class="fl-ach fl-cmp"></div>')
    data["cmp"] = cmpd
    data["slugs"] = list(AREA_SLUG.values())
    data["full"] = dict(zip(["all"] + list(AREA_SLUG.values()), [area_name(a, lang) for a in keys]))
    data["short"] = dict(zip(["all"] + list(AREA_SLUG.values()), ["全国", "北海", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州"] if J else
                             ["JP", "HKD", "THK", "TKY", "CBU", "HKR", "KNS", "CGK", "SKK", "KYS"]))
    lk = kl(lang, "daily", "outlook", "見通しの読み方（ナレッジ）" if J else "How to read the outlook (knowledge)")
    dots10 = "".join('<circle cx="%d" cy="11" r="8" fill="%s"/>' % (12 + 22 * i, "#C49A3C" if i < 8 else "#D6D9DF") for i in range(10))
    p.append('<div class="fl-ten"><svg viewBox="0 0 224 22" role="img" aria-label="%s">%s</svg><span>%s</span></div>' % (
        esc("10回のうち約8回" if J else "about 8 times in 10"), dots10, esc("10回のうち約8回、実際の値が幅の中に入りました（過去の試し）" if J else "About 8 times in 10, the actual value fell inside the range (past tests)")))
    p.append('<div id="accuracy"><p>%s</p>%s</div>' % (
        esc("見通しは、その管区のいまの水準と暦から機械で計算した値です。かっこの幅は、過去の試しで10回のうち約8回、実際の値が入った範囲です。" if J else
            "The outlook is calculated automatically from each area's current level and the calendar. The range in brackets is where the actual value fell about 8 times in 10 in past tests."),
        ('<p class="md-note">%s %s</p>' % (esc("考え方は、日本の市場の決まりと国内の公表データの数え直しから作り、海外の先行研究は日本のデータに当てて確かめています。毎月、出した見通しと実際の差で見直しています。" if J else
                                                "The approach is built from Japan's market rules and a re-count of Japanese public data; overseas research was tested against the Japanese data. It is reviewed every month against what actually happened."), lk))))
    p.append('<p class="md-note">%s <a href="%s/%s" download>%s</a> ・ <a href="%s/%s" download>%s</a> ・ <a href="%s/%s" download>%s</a></p>' % (
        esc("数字の CSV:" if J else "CSV:"), base, OUTLOOK_CSV, esc("見通し（全国・あす）" if J else "outlook (national, tomorrow)"), base, LONG_CSV, esc("見通し（全国と管区ごと・あすと週）" if J else "outlook (national and by area, tomorrow and weeks)"),
        base, LONG_ACC_CSV, esc("見通しの幅に入った割合（過去の試し）" if J else "share of actual values inside the outlook range (past tests)")))
    p.append(src_note(o, ["eprx", "need", "calendar"], lang))
    p.append('<p class="md-note">%s</p>' % esc(DISCLAIM if J else DISCLAIM_EN))
    sec_o = ("outlook", "需給調整市場の見通し（管区ごと・毎朝更新）" if J else "Balancing market outlook by area (updated every morning)", "\n".join(x for x in p if x))
    # これから決まっている事
    q = ['<div id="drivers"><p>%s</p></div>' % esc("これから3か月のうちに決まっている事です（選んだ管区に関わる物を先に）。" if J else "What is already scheduled over the next 3 months (items for the chosen area first).")]
    data["sched"] = {}
    S = sched_data(d, L, lang, NAT)
    data["sched"]["all"] = S
    q.append('<div class="fl-nat">%s</div>' % sched_block(S, lang, "all"))
    for a, slug in AREA_SLUG.items():
        S = sched_data(d, L, lang, a)
        data["sched"][slug] = S
        q.append('<details class="fl-ad" data-area="%s"><summary>%s</summary>%s</details>' % (slug, esc(("%sに関わる決まっている事" % a) if J else "Scheduled items for %s" % AREA_EN[a]), sched_block(S, lang, slug)))
    news = [n for n in (o.get("news") or []) if n.get("url") and clean_ok(n.get("title_ja"), n.get("title"), n.get("url"))]
    news = [n for n in news if (n.get("title_ja") if J else (n.get("title_en") or n.get("title")))][:4]
    if news:
        q.append("<h3>%s</h3><ul>%s</ul>" % (esc("新しい発表" if J else "New announcements"), "".join(
            '<li>%s<a href="%s" rel="noopener">%s</a></li>' % (esc((md_ja(n["date"]) + "　") if J and re.match(r"^\d{4}-\d{2}-\d{2}$", n.get("date") or "") else
                                                                 (md_en(n["date"]) + " ") if re.match(r"^\d{4}-\d{2}-\d{2}$", n.get("date") or "") else ""),
                                                             esc(n["url"]), esc(n.get("title_ja") if J else (n.get("title_en") or n.get("title")))) for n in news)))
    q.append('<p class="md-note">%s <a href="%s/%s" download>%s</a></p>' % (
        esc("数字の CSV:" if J else "CSV:"), base, NEED_CSV, esc("必要量の表（管区ごと・月ごと）" if J else "requirement table (by area and month)")))
    q.append(src_note(o, ["need", "calendar", "outages", "events"], lang))
    sec_s = ("schedule", "これから決まっている事" if J else "What is already scheduled", "\n".join(x for x in q if x))
    return [sec_o, sec_s], data


def page_script(data):
    """頁の中の台本（図を描く）と、図の元の数字（JSON）。"""
    return '<script type="application/json" id="fl-area-data">%s</script><script>%s</script>' % (
        json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"), AREA_JS.strip())


def act_data(d, lang):
    """きょうまでの実績の段の図の数字（表の代わり）: 商品ごと・エリアごとの点の図と、日ごとの線の図。値は頁の表と同じ物（入力のまま）。"""
    J = lang == "ja"
    j, e = d["jepx"], d["eprx"]
    sn = ["一次", "オフライン枠", "二次①", "二次②", "三次①", "三次②", "複合"] if J else ["Primary", "Offline", "Second. 1", "Second. 2", "Tert. 1", "Tert. 2", "Composite"]
    er = {r["code"]: r for r in e["mtd"]["rows"]}
    dr = {r["code"]: r for r in e["day"]["rows"]}
    pr = {r["code"]: r for r in ((e.get("prev") or {}).get("rows") or [])}
    epm, jpm = (e.get("prev") or {}).get("month") or "", (j.get("prev") or {}).get("month") or ""
    S3 = lambda m0, ld, pm: [("今月ここまで（%s〜%s）" % (md_ja(m0), md_ja(ld))) if J else "Month so far (%s–%s)" % (md_en(m0), md_en(ld)),  # noqa: E731
                            ("最新の1日（%s）" % md_ja(ld)) if J else "Latest day (%s)" % md_en(ld), ("前月（%s・全日）" % mon_ja(pm)) if J and pm else "前月" if J else ("Last month (%s)" % mon_en(pm)) if pm else "Last month"]
    en = S3(e["mtd"]["from"], e["day"]["date"], epm)
    out = []
    for k, key, ttl, fmt, ref in (("eprx-price", "price", "商品ごとの平均落札価格（円/kW・30分）" if J else "Average winning price by product (yen/kW per 30 min)", "{v}円" if J else "{v} yen", None),
                                  ("eprx-ratio", "ratio", "商品ごとの応札倍率（応札 ÷ 募集・%）" if J else "Bid ratio by product (bids ÷ requirement, %)", "{v}%", 100)):
        out.append({"k": k, "kind": "dots", "title": ttl, "fmt": fmt, "ref": ref, "cats": sn,
                    "series": [{"n": en[0], "c": "#1B2A4A", "v": [er[c][key] for c in OCODES]}, {"n": en[1], "c": "#C49A3C", "v": [(dr.get(c) or {}).get(key) for c in OCODES]},
                               {"n": en[2], "c": "#B8BDC6", "v": [(pr.get(c) or {}).get(key) for c in OCODES]}]})
    jn = S3(j["mtd"]["from"], j["day"]["date"], jpm)
    ja, da, pa = j["mtd"]["areas"], j["day"]["areas"], (j.get("prev") or {}).get("areas") or {}
    an = [("全国" if a == "システム" else a) if J else ("Japan" if a == "システム" else AREA_EN[a]) for a in AREAS]
    for k, key, ttl in (("jepx-avg", "avg", "エリアごとの平均価格（円/kWh）" if J else "Average price by area (yen/kWh)"),
                        ("jepx-s4", "s4", "エリアごとの4時間の値差（円/kWh）" if J else "4-hour spread by area (yen/kWh)")):
        out.append({"k": k, "kind": "dots", "title": ttl, "fmt": "{v}円" if J else "{v} yen", "ref": None, "cats": an,
                    "series": [{"n": jn[0], "c": "#1B2A4A", "v": [ja[a][key] for a in AREAS]}, {"n": jn[1], "c": "#C49A3C", "v": [(da.get(a) or {}).get(key) for a in AREAS]},
                               {"n": jn[2], "c": "#B8BDC6", "v": [(pa.get(a) or {}).get(key) for a in AREAS]}]})
    em = {x["date"]: x["rows"] for x in e["daily"]}
    jm = {x["date"]: x["areas"] for x in (j.get("daily") or [])}
    days = sorted(set(em) | {x for x in jm if x >= j["mtd"]["from"]})
    for k, ttl, fmt, ser in (("d-r10", "一次調整力の応札倍率（%）" if J else "Primary bid ratio (%)", "{v}%", [("1-0", "ratio", "#1B2A4A")]),
                             ("d-p10", "一次調整力の平均落札価格（円）" if J else "Primary avg. winning price (yen)", "{v}", [("1-0", "price", "#1B2A4A")]),
                             ("d-p11", "オフライン枠の平均落札価格（円）" if J else "Offline category avg. winning price (yen)", "{v}", [("1-1", "price", "#3A6EA5")]),
                             ("d-p32", "三次調整力②の平均落札価格（円）" if J else "Tertiary 2 avg. winning price (yen)", "{v}", [("3-2", "price", "#C49A3C")])):
        out.append({"k": k, "kind": "lines", "title": ttl, "fmt": fmt, "x": days,
                    "series": [{"n": ttl, "c": col, "v": [((em.get(x) or {}).get(c) or {}).get(key) for x in days]} for c, key, col in ser]})
    out.append({"k": "d-sys", "kind": "lines", "title": "システムプライスの平均（円/kWh）" if J else "System price average (yen/kWh)", "fmt": "{v}", "x": days,
                "series": [{"n": "全国" if J else "Japan", "c": "#222B3A", "v": [((jm.get(x) or {}).get("システム") or {}).get("avg") for x in days]}]})
    out.append({"k": "d-s4", "kind": "lines", "title": "4時間の値差（円/kWh）" if J else "4-hour spread (yen/kWh)", "fmt": "{v}", "x": days,
                "series": [{"n": "東京" if J else "Tokyo", "c": "#3A6EA5", "v": [((jm.get(x) or {}).get("東京") or {}).get("s4") for x in days]},
                           {"n": "九州" if J else "Kyushu", "c": "#C49A3C", "v": [((jm.get(x) or {}).get("九州") or {}).get("s4") for x in days]}]})
    return out


def simple_csv(d, lang, which):
    """出している物だけの CSV。which: outlook＝全国のあす（balancing-outlook.csv の形のまま・行はあすだけ）／long＝管区×商品×あす・週／acc＝出している物の件数と入った割合。"""
    J = lang == "ja"
    L = simple_of(d)
    pn = (lambda c: PROD_JA.get(c, c)) if J else (lambda c: PROD_EN[c])
    f2 = lambda v, nd=2: "" if v is None else ("%.*f" % (nd, v))  # noqa: E731
    if which == "outlook":
        head = (["受渡日", "商品", "平均落札価格の見通し（円/kW・30分）", "80%の幅の下", "80%の幅の上", "50%の幅の下", "50%の幅の上", "募集量の見通し（MW・コマ平均）", "見通しを出した日"] if J else
                ["delivery_date", "product", "price_outlook_yen_per_kw_30min", "lo80", "hi80", "lo50", "hi50", "requirement_outlook_mw", "made_on"])
        out = [",".join(head)]
        if L:
            for c in OCODES:
                s = series(d, L, c, NAT)
                for dt, p in s["days"][:1]:      # あすの行だけ（2〜7日先の日ごとの幅は、過去の試しで確かめた物に入っていない＝出さない）
                    out.append(",".join([dt, pn(c), f2(p.get("mid")), f2(p.get("lo80")), f2(p.get("hi80")), "", "", "", L["made_on"]]))
            out.append('"%s"' % (("出典: 電力需給調整力取引所（EPRX）の取引結果（速報値）・調整力必要量、内閣府 ほかから サイエンスエックス株式会社が機械で計算した参考の値。過去の試しで幅が当たっている物だけ（%s%s）" % (BASE, PATH)) if J else
                                 "Source: reference values calculated automatically by Science X Inc. from EPRX trading results and requirement tables, the Cabinet Office and others; only outlooks whose ranges held in past tests (%s%s)" % (BASE, PATH_EN)))
        else:
            out.append('"%s"' % ("今日は見通しを出していません（%s%s）" % (BASE, PATH) if J else "No outlook today (%s%s)" % (BASE, PATH_EN)))
        return ("﻿" + "\r\n".join(out) + "\r\n").encode("utf-8")
    src = ('"出典: 電力需給調整力取引所（EPRX）「取引結果」速報値（https://www.eprx.or.jp/information/results.php）・「調整力必要量」（https://www.eprx.or.jp/information/requirement.php）、'
           '内閣府「国民の祝日について」（https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html）から サイエンスエックス株式会社が機械で計算した参考の値。過去の試しで幅が当たっている物だけ（%s%s）"' % (BASE, PATH)) if J else \
          ('"Source: reference values calculated automatically by Science X Inc. from EPRX trading results (https://www.eprx.or.jp/information/results.php) and requirement tables '
           '(https://www.eprx.or.jp/information/requirement.php) and the Cabinet Office holiday list (https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html); only outlooks whose ranges held in past tests (%s%s)"' % (BASE, PATH_EN))
    out = [src]
    if which == "long":
        out.append(",".join(["範囲", "商品", "区切り", "始め", "終わり", "見通し（円/kW・30分）", "幅の下", "幅の上", "見通しを出した日"] if J else
                            ["area", "product", "span", "from", "to", "price_outlook_yen_per_kw_30min", "range_low", "range_high", "made_on"]))
        if L:
            for a in [NAT] + list(AREA_SLUG):
                for c in OCODES:
                    if c not in (L.get("show") or {}):
                        continue
                    s = series(d, L, c, a)
                    nm = area_name(a, lang)
                    for dt, p in s["days"][:1]:  # あすの行だけ（頁に出している物と同じ＝あすと週）
                        out.append(",".join([nm, pn(c), "あす" if J else "tomorrow", dt, dt, f2(p["mid"]), f2(p["lo80"]), f2(p["hi80"]), L["made_on"]]))
                    for w, p in s["weeks"]:
                        out.append(",".join([nm, pn(c), ("%d週先" % w["k"]) if J else "week %d" % w["k"], w["from"], w["to"], f2(p["mid"]), f2(p["lo80"]), f2(p["hi80"]), L["made_on"]]))
    elif which == "need":
        out.append(",".join(["商品", "エリア", "月", "必要量の表の値（MW）"] if J else ["product", "area", "month", "requirement_table_mw"]))
        if L:
            for c in OCODES:
                for a, rows in (((L.get("table") or {}).get(c)) or {}).items():
                    for x in rows:
                        out.append(",".join([pn(c), (a if J else ("national" if a == NAT else AREA_EN.get(a, a))), x.get("month", ""), f2(x.get("mw"), 1)]))
    elif which == "acc":
        out.append(",".join(["範囲", "商品", "あすの見通しの件数", "あすの幅に入った割合", "1週先の重ならない区切りの数", "1週先の幅に入った割合"] if J else
                            ["area", "product", "n_tomorrow", "cover_tomorrow", "n_independent_week1", "cover_week1"]))
        if L:
            for a in [NAT] + list(AREA_SLUG):
                for c in OCODES:
                    s = ((L.get("show") or {}).get(c) or {}).get(a) or {}
                    tom, nw = _sh(L, c, a)
                    if not tom and not nw:
                        continue
                    out.append(",".join([area_name(a, lang), pn(c), str(s.get("n_tomorrow") or "") if tom else "", f2(s.get("cover_tomorrow"), 3) if tom else "",
                                         str(s.get("n_indep_w1") or "") if nw else "", f2(s.get("cover_w1"), 3) if nw else ""]))
    if not L:
        out.append('"%s"' % ("今日は見通しを出していません" if J else "No outlook today"))
    return ("﻿" + "\r\n".join(out) + "\r\n").encode("utf-8")


def fig_html(lang, name, cap, ver, figs):
    """見通しの図（o・l）の型。番号はあとで頁の順に振る（\x00F名前\x00 の印）。狭い画面では図の入れ物の中で横にずらして見る。"""
    J = lang == "ja"
    lab = ("図%s　%s" if J else "Figure %s  %s") % ("\x00F%s\x00" % name, cap)
    return ('<figure class="rp-fig"><p class="fl-ohint">%s</p><div class="fl-obox" style="--mw:%dpx"><img src="%s/%s.svg?v=%s"%s alt="%s" loading="lazy"></div>'
            '<figcaption>%s</figcaption></figure>') % (esc("← 横にスクロールできます →" if J else "← Scroll sideways →"), OFIG_MINW.get(name, 560),
                                                     PATH if J else PATH_EN, name, ver, svg_dims(figs[(lang, name)]), esc(lab), esc(lab))


def renum(parts):
    """見通しの図の印（\x00F名前\x00）に、頁の順で 1 から番号を振る。返り: (直した parts, 図の数)。"""
    order = []
    for _, _, h in parts:
        for m in re.finditer("\x00F(\\w+)\x00", h):
            if m.group(1) not in order:
                order.append(m.group(1))
    num = {n: str(i + 1) for i, n in enumerate(order)}
    return [(a, b, re.sub("\x00F(\\w+)\x00", lambda m: num[m.group(1)], h)) for a, b, h in parts], len(order)


def render(d, lang, modified, latest_issue, figs, areas=(), live=0, outlook=True):
    J = lang == "ja"
    v2 = J and (modified or "") >= HEAD_V2_FROM          # 新しい版は日本語の頁だけ・切り替えの日から
    j, e = d["jepx"], d["eprx"]
    moves = month_moves(d, lang)
    ver = j["latest_day"].replace("-", "") + e["latest_day"][8:]        # 図の住所に付ける版（データの日付が変わると変わる＝古い図を読ませない）
    ol = outlook_of(d) if outlook else None
    sv = simple_of(d) if ol else None                   # 見通しの段（出す印 show の付いた物だけ）。無い日は実績だけの頁（旗なしの頁と同じ）
    gday, gtime = hm_of((ol or {}).get("generated_at"))
    ol_asof = ("<span>%s</span>" % esc(("見通し: %s %sに計算（取引所の公表データから）" % (md_ja(gday), gtime)) if J else
                                       "Outlook: calculated %s %s (from exchange data)" % (md_en(gday), gtime))) if sv and gday else ""
    ol_hero = ""
    if J:
        title = "市場ノート 速報｜需給調整市場・卸電気を毎日更新｜サイエンスエックス"
        desc = ("需給調整市場（EPRX）と卸電気（JEPX）の最新の数字を、公表データを毎朝取り直して出す速報。今月1日からの毎日の動きを月号と同じ図で、"
                "7商品の応札倍率と平均落札価格、システムプライスと9エリアの平均価格と4時間の値差を、今月ここまで・最新の1日・前月（全日）の表で比べます。出典つき、CSV あり。")   # 日付は頁の頭と dateModified に（説明は毎日変えない＝llms.txt を日ごとに古くしない）
        if v2:   # 検索で多い言葉（需給調整市場の価格の推移・取引実績・落札＝約定の価格、卸電気のエリアの価格）を題と説明の頭に置く。h1 と本文は同じ
            title = "需給調整市場の価格推移と取引実績（落札価格・応札倍率）｜JEPXエリア価格も毎日更新｜サイエンスエックス"
            desc = ("需給調整市場（EPRX）の取引実績（速報値）から7商品の平均落札価格（約定価格の平均）と応札倍率を、卸電気（JEPX）からシステムプライスと9エリアの平均価格と4時間の値差を、"
                    "公表データを毎朝取り直して図と表で出す速報。今月1日からの毎日の推移を、今月ここまで・最新の1日・前月（全日）と比べます。出典つき、CSV あり。")
        if v2 and sv:   # 見通しの段がある日は、題と説明にも「見通し」（切り替えの日は今の新しい版と同じ＝同じ頁を14日以内に2度変えない）
            title = "需給調整市場の見通しと価格推移（管区ごと・落札価格・応札倍率）｜JEPXエリア価格も毎日更新｜サイエンスエックス"
            desc = ("需給調整市場（EPRX）の商品ごと・管区ごとの、あすとこれから1〜4週間の落札価格の見通し（過去の試しで幅が当たっている物だけ）と、取引実績（速報値）の7商品の平均落札価格・応札倍率、"
                    "卸電気（JEPX）のエリア価格と4時間の値差を、公表データから毎朝更新。出典つき、CSV あり。")
        crumbs = bmd.nav_crumbs([("ホーム", "/"), ("市場ノート", "/research"), ("速報", PATH)])
        issue = ('<a class="btn-primary" href="/research/%s">最新の月号を読む（%s号＝%sの数字）</a>' % (latest_issue, mon_ja(latest_issue), mon_ja(issue_data_month(latest_issue)))) if latest_issue else ""
        hero = f"""<section class="hero"><div class="container">
  <div class="section-label">毎日更新（速報）</div>
  <h1>{esc(NAME)}</h1>
  <p class="fl-pair"><b>速報</b>＝今月1日からの毎日の動き（この頁・毎朝更新）。<b>月号</b>＝毎月1日に出す、前月まるごとの図と表。</p>
  <div class="fl-asof"><div class="h">データの時点（{esc(d_ja(d['made_on']))}の朝に公表データを取り直し）</div><b>需給調整市場（EPRX）: {esc(d_ja(e['latest_day'], True))}分まで（速報値）</b><b>卸電気（JEPX）: {esc(d_ja(j['latest_day'], True))}分まで</b><span>日付は電気を受け渡す日（受渡日）です。卸電気は前日に売買が決まるので、翌日分まで入ることがあります。</span>{ol_asof}</div>
  <p>需給調整市場（EPRX）と卸電気（JEPX）の、今月1日からの毎日の動きを、月号と同じ図と並びで出しています。数字は、公表された最新のデータから毎朝作り直します。{ol_hero}</p>
  <p class="fl-two">{issue}<a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="/research">月号の一覧</a></p>
</div></section>"""
        same = e["month"] == j["month"]
        m_h = "今月の動き3つ（%s）" % (mon_ja(e["month"]) if same else "需給調整市場は%s・卸電気は%s" % (mon_ja(e["month"]), mon_ja(j["month"])))
        m_lead = ("%sからの動きを、需給調整市場（EPRX）と卸電気（JEPX）の数字から3つにまとめました。" % d_ja(e["mtd"]["from"]) if same else
                  "月の変わり目のため、需給調整市場（EPRX）は%sから、卸電気（JEPX）は%sからの数字です。" % (d_ja(e["mtd"]["from"]), d_ja(j["mtd"]["from"]))) + \
            "図は、月号と同じ順（需給調整市場が先）で下に並べています。"
        s2h, s3h, s4h, s5h = ("①需給調整市場（EPRX）｜商品ごとの数字（今月ここまで・最新の1日・前月）", "②卸電気（JEPX）｜エリアごとの数字（今月ここまで・最新の1日・前月）",
                              "日ごとの数字（1日から・資料にそのまま使える表）", "データの時点と出典")
        d_lead = "図の元の数字を、受渡日ごとに並べました。需給調整市場は速報値です。「—」は、まだ公表されていない日です。"
        e_note = ("応札倍率＝応札量÷募集量、平均落札価格＝落札量で重みを付けた平均（円/kW・30分）。全国の値（公表ファイルの合計の列）。今月の数字は月の途中の速報値で、"
                  "月が終わると変わります。月が終わってから公表される確報値とは少し違うことがあります。" + PRIMARY_NOTE["ja"] + "出典: 電力需給調整力取引所（EPRX）公表の取引結果（速報値）。当社集計。")
        j_note = ("平均は30分コマの単純平均。4時間の値差は、その日の高い8コマ（4時間）の平均から安い8コマの平均を引いた差の、日ごとの平均です（安い時間と高い時間の順番、"
                  "充放電で失う電気、手数料・税・託送の費用は見ていません。収益を示すものではありません）。出典: 日本卸電力取引所（JEPX）公表のスポット市場の取引結果。当社集計。")
        csvl = '<p class="md-note">卸電気の日ごとの数字（今月と前月・10エリア）: <a href="/research/flash/jepx-daily.csv" download>CSV（日ごとの平均と4時間の値差）</a></p>'
        asof_head = ["出所", "対象の期間", "種類", "取り直した日"]
        notes = ["数字は出典の公表値から当社が機械で集計したもので、図も表も毎朝作り直します。取り直せなかった日は、前の日の版のまま（上の「データの時点」の日付も前のまま）です。",
                 "「速報値」は約定した直後に公表される値、「確報値」は月が終わってから公表される値です（約定のあとの追加調達や訂正を反映）。この頁の需給調整市場の数字は全部速報値です。",
                 "受渡日は電気を受け渡す日です。卸電気のスポット市場は前の日に取引するので、翌日の受渡分まで出ることがあります。",
                 "図の横軸は月の1日から月末までで、日が進むと右へ伸びます。月が替わると、次の月の1日から始め直します（前月まるごとの図と表は月号にあります）。"]
        more = ('<ul class="rp-list" style="margin-top:14px">'
                '<li><a class="t" href="/research">蓄電所の市場ノート（月号・毎月1日）</a><p>前月の全日の数字を、需給調整市場・卸電気・容量市場の順に図と表でまとめた号。PDF あり。</p></li>'
                '<li><a class="t" href="/research/data">市場データ（号をまたいだ推移・CSV）</a><p>卸電気のエリア別の月ごとの推移と容量市場のエリアプライス。</p></li>'
                '<li><a class="t" href="/market-data">系統用蓄電池の売り案件 市場データ</a><p>当社の蓄電所マーケットに載る売り案件の、管内別・電圧別などの集計（毎朝更新）。</p></li>'
                '</ul><p class="md-note" style="margin-top:12px">図表や数値は、出典を明記すればそのままお使いいただけます（<a href="/press">引用・転載ガイド</a>）。</p>')
        footer = bmd.FOOTER
    else:
        title = "Daily Flash: Japan EPRX and JEPX figures | ScienceX"
        desc = ("Japan's latest EPRX balancing and JEPX wholesale figures, re-fetched every morning: daily charts from the 1st of the month in the same format as the "
                "monthly issue, plus tables for the month so far, the latest day and last month.")
        if sv and (modified or "") >= HEAD_V2_FROM:
            title = "Japan Balancing Market Outlook by Area and Daily EPRX/JEPX Figures | ScienceX"
            desc = ("Outlook for Japan's EPRX balancing market prices by product and area, for tomorrow and the next 1–4 weeks (only where past ranges held), plus daily EPRX "
                    "and JEPX figures re-fetched every morning. Sources and CSV included.")
        crumbs = bmd.nav_crumbs([("Home", "/en"), ("Market Notes", "/en/research"), ("Daily Flash", PATH_EN)])
        issue = ('<a class="btn-primary" href="/en/research/%s">Read the latest monthly issue (%s issue, %s data)</a>' % (latest_issue, mon_en(latest_issue), mon_en(issue_data_month(latest_issue)))) if latest_issue else ""
        hero = f"""<section class="hero"><div class="container">
  <div class="section-label">Updated daily (flash)</div>
  <h1>{esc(NAME_EN)}</h1>
  <p class="fl-pair"><b>Daily Flash</b> = every day of this month from the 1st (this page, updated each morning). <b>Monthly issue</b> = the whole previous month in charts and tables, out on the 1st.</p>
  <div class="fl-asof"><div class="h">Data as of (re-fetched from published data on the morning of {esc(d_en(d['made_on']))})</div><b>EPRX balancing market: up to delivery on {esc(d_en(e['latest_day']))} (preliminary)</b><b>JEPX wholesale: up to delivery on {esc(d_en(j['latest_day']))}</b><span>Dates are delivery days (the day the power is delivered). JEPX trades the day before, so it can run one day ahead.</span>{ol_asof}</div>
  <p>Daily movements since the 1st of the month for two markets that pay battery storage sites in Japan, the EPRX balancing market and JEPX wholesale power, in the same charts and order as the monthly issue. Figures are rebuilt from the latest published data every morning.{ol_hero}</p>
  <p class="fl-two">{issue}<a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="/en/research">All monthly issues</a></p>
</div></section>"""
        same = e["month"] == j["month"]
        m_h = "Three things this month (%s)" % (mon_en(e["month"]) if same else "balancing market: %s; wholesale: %s" % (mon_en(e["month"]), mon_en(j["month"])))
        m_lead = ("Three points from the EPRX balancing market and JEPX wholesale figures since %s." % d_en(e["mtd"]["from"]) if same else
                  "At the turn of the month, EPRX balancing market figures run from %s and JEPX wholesale figures from %s." % (d_en(e["mtd"]["from"]), d_en(j["mtd"]["from"]))) + \
            " Charts follow below in the same order as the monthly issue (balancing market first)."
        s2h, s3h, s4h, s5h = ("① Balancing market (EPRX) | Figures by product (month so far, latest day, last month)", "② Wholesale electricity (JEPX) | Figures by area (month so far, latest day, last month)",
                              "Daily figures from the 1st (tables you can reuse)", "Data dates and sources")
        d_lead = "The numbers behind the charts, by delivery day. Balancing market figures are preliminary. A dash means the day has not been published yet."
        e_note = ("Bid ratio = bids / procurement; average winning price = weighted by awarded volume (yen/kW per 30 min). National totals. This month's figures are preliminary "
                  "and change after the month ends; final values published later can differ slightly. " + PRIMARY_NOTE["en"] + " Source: EPRX trading results (preliminary), aggregated by ScienceX.")
        j_note = ("Averages are simple averages of half-hour slots. The 4-hour spread is the average of the 8 most expensive slots minus the average of the 8 cheapest, averaged over days "
                  "(it ignores slot order, losses, fees, taxes and network charges, and is not a revenue figure). Source: JEPX spot market results, aggregated by ScienceX.")
        csvl = '<p class="md-note">JEPX daily figures (this month and last month, 10 areas): <a href="/en/research/flash/jepx-daily.csv" download>CSV (daily averages and 4-hour spreads)</a></p>'
        asof_head = ["Source", "Period", "Type", "Fetched on"]
        notes = ["Figures are aggregated automatically by ScienceX from published data; charts and tables are rebuilt every morning. If a fetch fails, the previous day's version stays (and so do the dates at the top).",
                 "Preliminary values are published right after the auction; final values are published after the month ends (with later additional procurement and corrections). All balancing market figures here are preliminary.",
                 "Delivery day is the day electricity is delivered. JEPX spot trades the day before, so figures can run to the next day's delivery.",
                 "The horizontal axis of the daily charts runs from the 1st to the end of the month and fills in as days pass. When the month changes, the charts start again from the 1st (the whole previous month is in the monthly issue)."]
        more = ('<ul class="rp-list" style="margin-top:14px">'
                '<li><a class="t" href="/en/research">Battery Storage Market Notes (monthly issue, 1st of each month)</a><p>The whole previous month in charts and tables: balancing, wholesale and capacity markets. PDF available.</p></li>'
                '<li><a class="t" href="/en/research/data">Market Data (across issues, CSV)</a><p>Monthly JEPX figures by area and capacity market area prices.</p></li>'
                '<li><a class="t" href="/en/market-data">Japan BESS Projects for Sale: Market Data</a><p>Counts of projects listed on our marketplace by area and voltage (updated daily).</p></li>'
                '</ul><p class="md-note" style="margin-top:12px">Charts and figures may be reused with the source stated (<a href="/en/press">citation guide</a>).</p>')
        footer = bmd.EN_FOOTER
    if sv:                                              # 頭の説明: 見通しが先（2026-11-29 中島「これ、速報じゃなくてもう見通しだよね」）
        hero = hero.replace("<p>需給調整市場（EPRX）と卸電気（JEPX）の、今月1日からの毎日の動きを、月号と同じ図と並びで出しています。数字は、公表された最新のデータから毎朝作り直します。</p>",
                            "<p>需給調整市場のこれから1〜2週間の見通し（管区ごと）と、きょうまでの実績（需給調整市場・卸電気）。毎朝、公表データから作り直します。</p>")
        hero = hero.replace("<p>Daily movements since the 1st of the month for two markets that pay battery storage sites in Japan, the EPRX balancing market and JEPX wholesale power, in the same charts and order as the monthly issue. Figures are rebuilt from the latest published data every morning.</p>",
                            "<p>The outlook for Japan's balancing market over the next 1–2 weeks (by area), and the figures up to today for the EPRX balancing market and JEPX wholesale power. Rebuilt from published data every morning.</p>")
    scroll = '<p class="fl-scroll">%s</p>' % ("表は横にずらして見られます →" if J else "Swipe the table sideways to see all columns →")
    mk = ('<div class="fl-mk"><p>%s</p><a class="btn-primary" href="%s" data-cta="body" data-cta-target="market">%s</a></div>' % (
        ("いま売りに出ている蓄電所の案件は、蓄電所マーケットで登録なしで一覧できます（価格と資料は無料の登録のあと）。", "https://dealroom.scix.co.jp/", "蓄電所マーケットで案件を見る") if J else
        ("Battery storage projects for sale in Japan are listed on our marketplace; browse without signing up (prices and documents after free registration).", "https://dealroom.scix.co.jp/en", "See projects for sale")))
    opart, script = [], ""
    if sv:                                              # 見通しの段（頁の頭）と、これから決まっている事。作れなければ実績だけの頁
        try:
            opart, pdata = simple_sections(d, lang, figs, ver)
            pdata["act"] = act_data(d, lang)
            script = page_script(pdata)
        except Exception as ex:  # noqa: BLE001
            print("注: 見通しの段を作れなかった＝実績だけの頁で焼く: %s" % str(ex)[:150])
            opart, script, sv, ol_asof = [], "", None, ""
    opart, nfig = renum(opart)
    fs = fig_sections(d, lang, figs, ver, nfig)
    parts = list(opart)
    parts.append(("moves", m_h, "<p>%s</p>\n<ul class=\"rp-three\">%s</ul>\n%s" % (esc(m_lead), "".join("<li>%s</li>" % esc(m) for m in moves), kpis(d, lang))))
    parts += [x for x in fs if x[0].startswith("e")]
    mk_e, mk_j = market_links(areas, live) if v2 else ("", "")
    if sv:                                              # 見通しの段がある日は、実績の段の表も図に（2026-11-29 中島「表は使わない。全部グラフにして」）
        parts.append(("eprx", s2h, '<div class="fl-wide fl-act" data-k="eprx-price"></div><div class="fl-wide fl-act" data-k="eprx-ratio"></div>\n<p class="md-note">%s</p>%s' % (
            esc(e_note + (" 点にマウスを置くか押すと数字が出ます。" if J else " Hover or tap a dot to see the figure.")), ("\n" + mk_e) if mk_e else "")))
    else:
        parts.append(("eprx", s2h, "%s\n%s\n<p class=\"md-note\">%s</p>%s" % (scroll, eprx_table(d, lang), esc(e_note), ("\n" + mk_e) if mk_e else "")))
    parts += [x for x in fs if x[0].startswith("j")]
    if sv:
        parts.append(("jepx", s3h, '<div class="fl-wide fl-act" data-k="jepx-avg"></div><div class="fl-wide fl-act" data-k="jepx-s4"></div>\n<p class="md-note">%s</p>\n%s%s' % (
            esc(j_note), csvl, ("\n" + mk_j) if mk_j else "")))
        parts.append(("daily", s4h, '<p>%s</p>\n<div class="fl-ach">%s</div>' % (
            esc("図の元の数字を、受渡日ごとに線で並べました（点にマウスを置くか押すと数字が出ます）。需給調整市場は速報値です。卸電気の日ごとの数字は上の CSV でも落とせます。" if J else
                "The numbers behind the charts, by delivery day (hover or tap a dot to see the figure). Balancing market figures are preliminary. JEPX daily figures are also in the CSV above."),
            "".join('<div class="fl-act" data-k="%s"></div>' % k for k in ("d-r10", "d-p10", "d-p11", "d-p32", "d-sys", "d-s4")))))
        parts.append(("asof", s5h, "<ul>%s</ul>\n<ul>%s</ul>\n%s\n%s" % ("".join("<li>%s</li>" % esc("：".join(r) if J else ": ".join(r)) for r in asof_rows(d, lang)),
                                                                          "".join("<li>%s</li>" % esc(n) for n in notes), more, mk)))
    else:
        parts.append(("jepx", s3h, "%s\n%s\n<p class=\"md-note\">%s</p>\n%s%s" % (scroll, jepx_table(d, lang), esc(j_note), csvl, ("\n" + mk_j) if mk_j else "")))
        parts.append(("daily", s4h, "<p>%s</p>\n%s\n%s" % (esc(d_lead), scroll, daily_table(d, lang))))
        parts.append(("asof", s5h, "%s\n<ul>%s</ul>\n%s\n%s" % (table(asof_head, asof_rows(d, lang), 9), "".join("<li>%s</li>" % esc(n) for n in notes), more, mk)))
    sections = "\n".join('<section class="md" id="%s"><div class="container rp-body">\n<div class="section-label">%02d</div>\n<h2 class="md-h">%s</h2>\n%s\n</div></section>' % (
        sid, i, esc(h), inner) for i, (sid, h, inner) in enumerate(parts, 1))
    if script:
        sections += "\n" + script                      # 管区の図を描く小さな台本（数字は頁の表と同じ物）
    body = f"""{crumbs}
{hero}
{sections}
{footer}
</body>
</html>
"""
    js = jsonld(d, lang, title, desc, modified, bool(sv))
    if J:
        h = brp.page_head(title, desc, PATH, js, PATH_EN)
    else:
        h = brp.page_head_en(title, desc, PATH_EN, js, PATH)
    core = body.split(footer)[0]                    # 下の帯（会社の住所）を除いた中身＝禁止の語を見る相手
    return h.replace("</style>", CSS + (SCSS if sv else "") + "</style>", 1) + body, moves, week_of(d), core


def csv_daily(d, lang):
    J = lang == "ja"
    head = ["受渡日", "エリア", "平均（円/kWh）", "4時間の値差（円/kWh）"] if J else ["delivery_date", "area", "average_yen_per_kwh", "spread_4h_yen_per_kwh"]
    out = [",".join(head)]
    for x in d["jepx"].get("daily") or []:
        for a in AREAS:
            v = x["areas"][a]
            out.append(",".join([x["date"], AREA_JA.get(a, a) if J else AREA_EN[a], f(v["avg"]), f(v["s4"])]).replace("—", ""))
    src = ("出典: 日本卸電力取引所（JEPX）スポット市場の取引結果から サイエンスエックス株式会社が集計（%s%s）" % (BASE, PATH)) if J else \
          ("Source: JEPX spot market results, aggregated by Science X Inc. (%s%s)" % (BASE, PATH_EN))
    out.append('"%s"' % src)
    return ("﻿" + "\r\n".join(out) + "\r\n").encode("utf-8")


def flash_json(d, moves_ja, moves_en, w, outlook=False):
    mo = lambda m: {"from": m["from"], "to": m["to"], "days": m["days"]}  # noqa: E731
    out = {"made_on": d["made_on"], "jepx_day": d["jepx"]["latest_day"], "eprx_day": d["eprx"]["latest_day"], "url": PATH, "title": NAME,
           "week": ({"start": w["start"], "end": w["end"], "key": w["end"], "eprx": bool(w.get("eprx"))} if w else None),   # 速報の本を出す週の印（頁には週の表を出さない）
           "month": {"eprx": mo(d["eprx"]["mtd"]), "jepx": mo(d["jepx"]["mtd"])},                                          # 今月の動きの期間（1日〜最新の受渡日）
           "moves": moves_ja, "figures": len(FIG_NAMES),
           "en": {"url": PATH_EN, "title": NAME_EN, "moves": moves_en}}
    if outlook:                                        # 見通しがある日だけ（無い日は前と同じ形）
        out["outlook"] = {"made_on": d["outlook"]["made_on"], "url": PATH + "#outlook", "en_url": PATH_EN + "#outlook"}
    return (json.dumps(out, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def sitemap_rows(text, modified):
    def ent(path, other, lang, pr):
        lm = lastmod_of(text, path, modified)
        me = '<xhtml:link rel="alternate" hreflang="%s" href="%s%s"/>' % (lang, BASE, path)
        ot = '<xhtml:link rel="alternate" hreflang="%s" href="%s%s"/>' % ("en" if lang == "ja" else "ja", BASE, other)
        return "  <url><loc>%s%s</loc>%s%s<priority>%s</priority><lastmod>%s</lastmod></url>\n" % (BASE, path, me if lang == "ja" else me, ot, pr, lm)
    add = ""
    for path, other, lang, pr in ((PATH, PATH_EN, "ja", "0.7"), (PATH_EN, PATH, "en", "0.6")):
        new = ent(path, other, lang, pr)
        pat = re.compile(r"  <url><loc>" + re.escape(BASE + path) + r"</loc>.*?</url>\n")
        if pat.search(text):
            text = pat.sub(lambda _m: new, text, count=1)
        else:
            add += new
    return text.replace("</urlset>", add + "</urlset>", 1) if add else text


def safety(texts, rules=None):
    hits = []
    for t in texts:
        for rx, why in (rules or brp.FORBIDDEN):
            m = re.search(rx, t)
            if m:
                hits.append("%s「%s」" % (why, m.group(0)[:30]))
    return hits


def main():
    check = "--check" in sys.argv
    d, err = load()
    if not d:
        print("NG " + err + "（何も書かない）")
        return 2
    cur = {}
    try:
        cur = json.load(open(os.path.join(ROOT, "research/flash/latest.json"), encoding="utf-8"))
    except (OSError, ValueError):
        pass
    for k_in, k_cur in (("jepx", "jepx_day"), ("eprx", "eprx_day")):
        if (cur.get(k_cur) or "") > d[k_in]["latest_day"]:
            print("NG 入力の%sの最新の受渡日 %s が、焼いてある頁（%s）より古い＝書かない" % (k_in, d[k_in]["latest_day"], cur[k_cur]))
            return 2
    sm_path = os.path.join(ROOT, "sitemap.xml")
    sm = open(sm_path, encoding="utf-8").read()
    same_data = cur.get("jepx_day") == d["jepx"]["latest_day"] and cur.get("eprx_day") == d["eprx"]["latest_day"] and cur.get("made_on")
    modified = cur.get("made_on") if same_data else d["made_on"]     # 数字が同じなら dateModified も前のまま（毎日焼き直しても日付だけ進めない）
    latest_issue = ""
    try:
        latest_issue = json.load(open(os.path.join(ROOT, "research/latest.json"), encoding="utf-8")).get("key") or ""
    except (OSError, ValueError):
        pass
    if not os.path.exists(os.path.join(ROOT, "en/research", latest_issue, "index.html")):
        latest_issue_en = ""
    else:
        latest_issue_en = latest_issue
    figs, ferr = load_figs(d)
    if not figs:
        print("NG " + ferr + "（何も書かない）")
        return 2
    dd = dict(d, made_on=modified, _made_on=d["made_on"])
    areas, live = market_inputs()
    ja, mv_ja, w, core_ja = render(dd, "ja", modified, latest_issue, figs, areas, live)
    en, mv_en, _, core_en = render(dd, "en", modified, latest_issue_en, figs)
    base_json = json.dumps({k: v for k, v in d.items() if k != "outlook"}, ensure_ascii=False)   # 見通しの節は頁に出す物だけを下の core で見る
    hits = safety([core_ja, base_json]) + safety([core_en], brp.FORBIDDEN_EN)
    if hits and simple_of(dd):                       # 見通しの節に当たったら、見通しなしの頁で焼き直す（速報そのものは止めない）
        ja2, _, _, cj2 = render(dd, "ja", modified, latest_issue, figs, areas, live, outlook=False)
        en2, _, _, ce2 = render(dd, "en", modified, latest_issue_en, figs, outlook=False)
        hits2 = safety([cj2, base_json]) + safety([ce2], brp.FORBIDDEN_EN)
        if not hits2:
            print("注: 見通しの節に公開してはいけない語があったので、見通しなしで焼く: " + "／".join(hits))
            ja, en, hits = ja2, en2, []
            dd["outlook"] = d["outlook"] = None
    if hits:
        print("NG 公開してはいけない語がある。何も書かない: " + "／".join(hits))
        return 2
    files = {"research/flash/index.html": ja.encode("utf-8"), "en/research/flash/index.html": en.encode("utf-8"),
             "research/flash/latest.json": flash_json(dd, mv_ja, mv_en, w, bool(simple_of(dd))),
             "research/flash/jepx-daily.csv": csv_daily(d, "ja"), "en/research/flash/jepx-daily.csv": csv_daily(d, "en")}
    for (lang, n), b in figs.items():
        if n in OFIG_NAMES or n in LFIG_NAMES:            # 見通しの図（o1〜o4・l2）は頁で使わない（見通しの段の図は頁の中の台本が描く）
            continue
        files["%sresearch/flash/%s.svg" % ("" if lang == "ja" else "en/", n)] = b
    for lang in ("ja", "en"):                         # 見通しの CSV: 見通しのある日だけ作る。前に作った物があって今日は無い日は、見出しと注だけにする（前の日の見通しを残さない）
        rel = "%sresearch/flash/%s" % ("" if lang == "ja" else "en/", OUTLOOK_CSV)
        if simple_of(dd) or os.path.isfile(os.path.join(ROOT, rel)):
            files[rel] = simple_csv(dd, lang, "outlook")
        for name, which in ((LONG_CSV, "long"), (LONG_ACC_CSV, "acc"), (NEED_CSV, "need")):   # 出している物だけの CSV（無い日は出どころと注だけ）
            rel = "%sresearch/flash/%s" % ("" if lang == "ja" else "en/", name)
            if simple_of(dd) or os.path.isfile(os.path.join(ROOT, rel)):
                files[rel] = simple_csv(dd, lang, which)
    sm2 = sitemap_rows(sm, modified)
    if sm2 != sm:
        files["sitemap.xml"] = sm2.encode("utf-8")
    changed = []
    for rel, data in sorted(files.items()):
        p = os.path.join(ROOT, rel)
        old = open(p, "rb").read() if os.path.isfile(p) else None
        if old != data:
            changed.append(rel)
            if not check:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "wb") as fh:
                    fh.write(data)
    print(("ずれ: " if check else "更新: ") + (", ".join(changed) if changed else "なし（最新）"))
    return 1 if (check and changed) else 0


if __name__ == "__main__":
    sys.exit(main())
