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
OCSS = """
#outlook .rp-body,#drivers .rp-body,#accuracy .rp-body,#outlook .rp-table,#drivers .rp-table,#accuracy .rp-table{max-width:1120px}
#outlook h3,#drivers h3,#accuracy h3{font-size:1.05rem;color:var(--navy);margin:26px 0 8px}
.fl-obox{overflow-x:auto;-webkit-overflow-scrolling:touch;max-width:100%}
.fl-ohint{display:none;font-size:.78rem;color:var(--text-3);text-align:center;margin:0 0 4px}
@media(max-width:700px){.fl-ohint{display:block}.rp-fig .fl-obox img{width:var(--mw);max-width:none}}
"""   # 見通しの節がある日だけ足す（無い日は前と同じ頁）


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
AREA_ORDER = ["1-0", "1-1", "3-2", "2-1", "2-2", "3-1", "4-0"]          # エリアの表は一次調整力・一次調整力（オフライン枠）・三次②を先に
AREAS9 = AREAS[1:]
WD_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DISCLAIM = "この見通しは、公表データから機械で計算した参考の値です。将来の値段を約束するものではなく、投資や入札の判断の助言でもありません。1か所の蓄電所の収益を示すものでもありません。"
DISCLAIM_EN = ("This outlook is a reference value calculated automatically from published data. It is not a promise of future prices, "
               "nor advice on investment or bidding decisions. It does not show the revenue of any single battery storage site.")
BASE_EN = {"level1": "the previous day's value", "level3": "the average of the last 3 days", "level7": "the average of the last 7 days",
           "med7": "the median of the last 7 days", "mean14": "the average of the last 14 days", "med14": "the median of the last 14 days",
           "ew7": "a 7-day average weighted toward the latest days", "table": "the previous day's volume scaled by the change in the requirement table",
           "table_add": "the previous day's volume plus the step in the requirement table"}
BASE_JA = {"level1": "前の日の値", "level3": "直近3日の平均", "level7": "直近7日の平均", "med7": "直近7日の真ん中の値", "mean14": "直近14日の平均",
           "med14": "直近14日の真ん中の値", "ew7": "前の日を重く見た直近7日の平均", "table": "前の日の量に必要量の表の増減の割合を掛けた値",
           "table_add": "前の日の量に必要量の表の段を足した値"}
KEY_EN = {   # 試した材料の名前（英語）。ここに無い材料は日英とも頁に出さない（1対1を守る＝作る時に注を出す）
    "cal_off": "Holidays (weekends and public holidays)", "cal_dow": "Day of the week", "cal_long": "Long holidays (Golden Week, Obon, year end)",
    "wx_dd": "Heating and cooling need (distance of the national mean temperature from 18°C)", "wx_tmax": "Maximum temperature (national)",
    "lag_jepx": "Wholesale price trend (7-day average minus 28-day average)", "lag_req": "Recent change in requested volume (rises and falls separately)",
    "need_p": "Change in the requirement table (rises and falls separately)", "out_th": "Thermal plant outages (national)",
    "out_pump_p": "Pumped hydro outages (national)", "ev_cap": "Change in the price cap", "recent": "Carry-over from the previous day",
    "bias": "Recent drift (usual gap from the base)", "req_off": "Holidays (weekends and public holidays)", "req_pump": "Pumped hydro outages (national)",
    "lag_10": "Previous day's move in primary reserve", "wx_sky_p": "Type of weather (share of cloudy or sunny-with-clouds days and rainy days)",
    "wx_sun_p": "Hours of sunshine (national)", "req_sky": "Type of weather (share of cloudy or sunny-with-clouds days and rainy days)",
    "req_sun": "Hours of sunshine (national)", "req_reserve": "Share of slots with a wide-area reserve margin below 10% (known the morning before)",
    "req_reserve_week": "Weekly wide-area reserve margin (from 3 days ahead)", "req_dow": "Day of the week", "req_rain": "Share of rainy days (national)",
    "t2_off": "Spike days in tertiary reserve 2: holiday or not", "t2_prev": "Spike days in tertiary reserve 2: spiked the day before",
    "t2_off_prev": "Spike days in tertiary reserve 2: holiday plus spike the day before",
    "t2_sky_obs": "Spike days in tertiary reserve 2: actual type of weather"}
SRC_EN = {"eprx": "EPRX (Electric Power Reserve Exchange), “Trading results”, preliminary", "jepx": "JEPX (Japan Electric Power Exchange), “Spot market results”",
          "need": "EPRX, “Required reserve volumes”", "calendar": "Cabinet Office, “National holidays”", "wx_obs": "Japan Meteorological Agency (JMA), “Past weather data” (one station per area)",
          "wx_normal": "JMA, “Climate normals”", "wx_fcst": "JMA, “One-week weather forecast”", "outages": "JEPX power generation information system (HJKS), “Power plant outages”",
          "events": "Market calendar (dates published by the exchanges, OCCTO and the government)", "reserve": "OCCTO, “Wide-area reserve margin” (two-day-ahead plan)"}
FUEL_EN = {"火力": "Thermal", "揚水": "Pumped hydro", "原子力": "Nuclear", "その他": "Other"}
EVENT_EN = [("need-3-2-", "The tertiary reserve 2 requirement table (by forecast-error rank) switches to a new version"),
            ("need-main-", "The requirement table moves to a new month, changing the volumes to be procured"),
            ("ltda-register", "Long-Term Decarbonization Auction (FY2026 round): registration of expected capacity"),
            ("ltda-bid", "Long-Term Decarbonization Auction (FY2026 round): bidding window")]
EVENT_KIND_EN = {"rule": "Rule change", "need": "Requirement table change", "cap": "Price cap change", "auction": "Auction schedule", "other": "Scheduled item"}


def label_en(t, k=None):
    """材料の英語の名前: 見通しの計算が出す label_en → 無ければ辞書（KEY_EN）→ どちらにも無ければ None（日英とも出さない）。"""
    k = k or (t or {}).get("key")
    return ((t or {}).get("label_en") or KEY_EN.get(k)) if k else None


def _mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float)) and not (isinstance(x, float) and math.isnan(x))]
    return sum(xs) / len(xs) if xs else None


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


def outlook_csv(d, lang):
    """見通しの CSV（日付・商品・見通し・幅の下と上・募集量の見通し）。見通しが無い日は見出しと1行の注だけ（前の日の見通しを残さない）。"""
    J = lang == "ja"
    o = outlook_of(d)
    head = (["受渡日", "商品", "平均落札価格の見通し（円/kW・30分）", "80%の幅の下", "80%の幅の上", "50%の幅の下", "50%の幅の上", "募集量の見通し（MW・コマ平均）", "見通しを出した日"] if J else
            ["delivery_date", "product", "price_outlook_yen_per_kw_30min", "lo80", "hi80", "lo50", "hi50", "requirement_outlook_mw", "made_on"])
    out = [",".join(head)]
    if o:
        for c in OCODES:
            for x in ((o["daily"].get(c) or {}).get("fcst") or []):
                p, r = x.get("price") or {}, x.get("req") or {}
                vals = [x["date"], PROD_JA.get(c, c) if J else PROD_EN[c]] + ["" if p.get(k) is None else "%.2f" % p[k] for k in ("mid", "lo80", "hi80", "lo50", "hi50")] + \
                       ["" if r.get("mid") is None else "%d" % round(r["mid"]), o["made_on"]]
                out.append(",".join(vals))
        src = ("出典: 電力需給調整力取引所（EPRX）の取引結果（速報値）・調整力必要量、内閣府、気象庁 ほかから サイエンスエックス株式会社が機械で計算した参考の値（%s%s）" % (BASE, PATH)) if J else \
              ("Source: reference values calculated automatically by Science X Inc. from EPRX trading results and requirement tables, the Cabinet Office, JMA and others (%s%s)" % (BASE, PATH_EN))
    else:
        src = "今日は見通しを出していません（%s%s）" % (BASE, PATH) if J else "No outlook today (%s%s)" % (BASE, PATH_EN)
    out.append('"%s"' % src)
    return ("﻿" + "\r\n".join(out) + "\r\n").encode("utf-8")


def outlook_asof(o, lang):
    """頁の頭の「データの時点」に足す1行（見通しの材料の時点）。"""
    J = lang == "ja"
    c = o.get("context") or {}
    bits = []
    for label_ja, label_en, iso in (("気象庁の週間予報", "JMA one-week forecast", c.get("weather_made_at") if c.get("weather") else None),
                                    ("発電所の停止（HJKS）", "plant outages (HJKS)", (c.get("outages") or {}).get("made_at")),
                                    ("広域予備率", "wide-area reserve margin", (c.get("reserve") or {}).get("made_at"))):
        day, t = hm_of(iso)
        if day:
            bits.append(("%s %s %s取得" % (label_ja, md_ja(day), t)) if J else "%s fetched %s %s" % (label_en, md_en(day), t))
    day, t = hm_of(o.get("generated_at"))
    s = ("見通し: %sに計算（材料は %s）。" % ("%s %s" % (md_ja(day), t) if day else "今朝", "、".join(bits) or "取引所の数字だけ")) if J else \
        ("Outlook: calculated %s (inputs: %s)." % ("%s %s" % (md_en(day), t) if day else "this morning", "; ".join(bits) or "exchange figures only"))
    return "<span>%s</span>" % esc(s)


def outlook_sections(d, lang, figs, ver, no, sched_link=False):
    """節A（outlook）・節B（drivers）・節C（accuracy）。返り: [(id, 題, 中身)]。no は図の番号の数え（[int]・ここで先に進める）。"""
    J = lang == "ja"
    o = outlook_of(d)
    base = PATH if J else PATH_EN
    pn = (lambda c: PROD_JA.get(c, c)) if J else (lambda c: PROD_EN[c])
    an = (lambda a: a) if J else (lambda a: AREA_EN[a])
    dl, ctx = o["daily"], o.get("context") or {}
    have = [c for c in OCODES if c in dl]
    ofigs = [n for n in ((d.get("figs") or {}).get("outlook") or []) if (lang, n) in figs]
    U = "円/kW・30分" if J else "yen/kW per 30 min"

    def fig(name, cap):
        if name not in ofigs:
            return ""
        no[0] += 1
        return fig_html(lang, name, cap, ver, figs)      # 番号は render が頁の順に振る（長い先の節が間に入る日がある）

    tm = (have and dl[have[0]]["fcst"][0]["date"]) or None
    t7 = dl[have[0]]["fcst"][-1]["date"]
    # ======== 節A これから7日間の見通し
    if J:
        lead = ("%sから%sまでの7日間の、需給調整市場の商品ごとの平均落札価格と募集量（送配電会社が市場で買おうとする量）の見通しです。"
                "土台は直近の水準で、決まっている予定（休日・必要量の表の変わり目など）のうち、過去のデータで試して効いた物だけを足し引きしています。"
                "幅は、過去に同じやり方で出した時の外れから作った、10回のうち8回が入る幅です（図の濃い帯は、半分ほどが入る幅）。" % (dw(tm, "ja"), dw(t7, "ja")))
        a_, b_ = kl(lang, "", "", "ナレッジ「需給調整市場を統計で読む」"), kl(lang, "daily", "outlook", "見通しの作り方")
        more = ('<p class="md-note">見通しの読み方は %s%s にまとめています。</p>' % (a_, "（%s）" % b_ if b_ else "")) if a_ else \
               ('<p class="md-note">見通しの作り方は %s にまとめています。</p>' % b_) if b_ else ""
    else:
        lead = ("An outlook for the 7 days from %s to %s: the average winning price and the requested volume (the amount grid operators plan to buy in the market) for each balancing product. "
                "The base is the recent level; scheduled factors (holidays, changes in the requirement table and so on) are added only where they improved past tests. "
                "The range is built from past errors of the same method and holds 8 in 10 outcomes (the darker band in the chart holds about half)." % (dw(tm, "en"), dw(t7, "en")))
        a_, b_ = kl(lang, "", "", "Knowledge: reading the balancing market with statistics"), kl(lang, "daily", "outlook", "how the outlook is made")
        more = ('<p class="md-note">How to read it: %s%s.</p>' % (a_, " (%s)" % b_ if b_ else "")) if a_ else \
               ('<p class="md-note">How the outlook is made: %s.</p>' % b_) if b_ else ""
    parts_a = ["<p>%s</p>" % esc(lead), more]
    parts_a.append(fig("o1", ("需給調整市場の商品ごとの平均落札価格: 直近28日の実績と向こう7日の見通し（%s・薄い帯は80%%の幅、濃い帯は50%%の幅、縦の破線は今日、灰の帯は土日・祝日）" % U) if J else
                        "Average winning price by balancing product: last 28 days and the 7-day outlook (%s; light band = 80%% range, dark band = 50%% range, dashed line = today, grey = weekends and holidays)" % U))
    # 表: 商品ごと
    rows = []
    for c in have:
        x = dl[c]
        f0 = x["fcst"][0]["price"]
        rec = [r.get("price") for r in x["recent"][-7:]]
        r7 = _mean(rec)
        fm = _mean([z["price"].get("mid") for z in x["fcst"]])
        flo, fhi = _mean([z["price"].get("lo80") for z in x["fcst"]]), _mean([z["price"].get("hi80") for z in x["fcst"]])
        rq = _mean([(z.get("req") or {}).get("mid") for z in x["fcst"]])
        rnow = x["recent"][-1].get("req")
        if f0.get("mid") is None or fm is None:
            continue
        band = lambda lo, hi: ("%s〜%s" if J else "%s–%s") % (f(lo), f(hi)) if lo is not None and hi is not None else ""  # noqa: E731
        rows.append([esc(pn(c)), esc(f(r7)), esc(f(f0["mid"])), esc(band(f0.get("lo80"), f0.get("hi80"))), esc(f(fm)), esc(band(flo, fhi)),
                     esc(mw(rq)), esc((sgn(rq - rnow, 0, "MW") + "（%s）" % sgn((rq / rnow - 1) * 100, 1, "%") if J else sgn(rq - rnow, 0, " MW") + " (%s)" % sgn((rq / rnow - 1) * 100, 1, "%"))
                                     if rq is not None and rnow else "")])
    rd = dl[have[0]]["recent"][-1]["date"]
    head = (["商品", "直近7日の平均", "明日 %s の見通し" % dw(tm, "ja"), "明日の80%の幅", "向こう7日の平均の見通し", "80%の幅（日ごとの幅の平均）", "募集量の見通し（向こう7日の平均）",
             "今（%s）との差" % md_ja(rd)] if J else
            ["Product", "Last 7 days, average", "Tomorrow, %s" % dw(tm, "en"), "Tomorrow, 80% range", "Next 7 days, average outlook", "80% range (average of daily ranges)",
             "Requested volume outlook (7-day average)", "Change from now (%s)" % md_en(rd)])
    parts_a.append('<p class="fl-scroll">%s</p>' % ("表は横にずらして見られます →" if J else "Swipe the table sideways to see all columns →"))
    parts_a.append(table_html([esc(h) for h in head], rows))
    parts_a.append('<p class="md-note">%s</p>' % esc(
        "値段は%s（落札量で重みを付けた日の平均・全国）。募集量は1日のコマ平均・全国（MW）。見通しは、その日までに公表されたデータだけから作った値です。" % U if J else
        "Prices in %s (daily average weighted by awarded volume, national). Requested volume is the daily average over slots, national (MW). The outlook uses only data published up to today." % U))
    notes = []
    for c in have:                                     # 幅が当てになりにくい商品の注（見通しの計算の method.band_note）
        m = dl[c].get("method") or {}
        if m.get("band_note"):
            notes.append(("%s: %s" % (pn(c), m["band_note"])) if J else
                         "%s: %s" % (pn(c), m.get("band_note_en") or "in past tests, the range for this product has been less reliable than for the others."))
    if notes:
        parts_a.append('<ul class="md-note">%s</ul>' % "".join("<li>%s</li>" % esc(n) for n in notes))
    # この7日に効く材料
    used, known = [], []
    tested = o.get("tested") or []
    for c in have:
        m = dl[c].get("method") or {}
        for y, keys, unit in (("price", m.get("adj") or [], "円" if J else " yen"), ("req", m.get("req_adj") or [], "MW" if J else " MW")):
            for k in keys:
                t = next((t for t in tested if t.get("code") == c and t.get("y") == y and t.get("key") == k), None)
                if not t or not label_en(t, k):
                    continue
                nb = t.get("numbers") or {}
                num = ""
                if nb.get("base_avg") is not None and nb.get("cand_avg") is not None:
                    nd = 2 if y == "price" else 0
                    num = ("（過去のデータで試すと、外れが平均 %s%s → %s%s）" % (format(nb["base_avg"], ",.%df" % nd), unit, format(nb["cand_avg"], ",.%df" % nd), unit)) if J else \
                          (" (in past tests, the average error went from %s%s to %s%s)" % (format(nb["base_avg"], ",.%df" % nd), unit, format(nb["cand_avg"], ",.%df" % nd), unit))
                used.append(("%sの%s: 「%s」の分を足し引きしています%s。" % (pn(c), "値段" if y == "price" else "募集量", t["label"], num)) if J else
                            "%s, %s: adjusted for “%s”%s." % (pn(c), "price" if y == "price" else "requested volume", label_en(t, k), num))
    # 必要量の表の変わり目（7日以内）
    ch = []
    for c in have:
        cg = ((ctx.get("need") or {}).get(c) or {}).get("change") or {}
        if cg.get("date") and tm <= cg["date"] <= t7 and cg.get("diff_mw") is not None:
            ch.append((cg["date"], c, cg["diff_mw"], cg.get("pct")))
    if ch:
        dd0 = ch[0][0]
        tabc = [c for c in have if any(((z.get("req") or {}).get("basis") == "table") for z in dl[c]["fcst"])]   # 募集量の見通しが表を使う商品だけ名指し
        if J:
            known.append("%sに必要量の表（送配電会社が要るとした量の表）の月が替わり、表の上の量（9エリアの合計・コマ平均）は、%sと変わります。" % (
                dw(dd0, "ja"), "、".join("%sが%s（%s）" % (pn(c), sgn(v, 0, "MW"), sgn(p, 1, "%")) for _, c, v, p in ch if p is not None))
                         + ("見通しの募集量は、%sでこの表の変わりを入れています（表から募集量を読む商品）。" % "・".join(pn(c) for c in tabc) if tabc else ""))
        else:
            known.append("On %s the requirement table (the volumes grid operators say they need) moves to a new month, and the table volume (9-area total, slot average) changes: %s." % (
                dw(dd0, "en"), ", ".join("%s %s (%s)" % (pn(c), sgn(v, 0, " MW"), sgn(p, 1, "%")) for _, c, v, p in ch if p is not None))
                         + (" The volume outlook includes this table change for %s (products whose volume is read from the table)." % ", ".join(pn(c) for c in tabc) if tabc else ""))
    nx = ctx.get("need_next_change") or {}
    if nx.get("effective_from") and tm <= nx["effective_from"] <= t7 and nx.get("code") in PROD_EN:
        known.append(("%sから、%sの必要量のテーブル（予測誤差のランク別）が%s公表の新しい版に替わります。この日から%sの募集量の決まり方が変わりえます（見通しには、まだ入れていません）。" % (
            dw(nx["effective_from"], "ja"), pn(nx["code"]), md_ja(nx["published"]), pn(nx["code"]))) if J and nx.get("published") else
            ("From %s, the %s requirement table (by forecast-error rank) switches to the version published on %s, which can change how its volume is set (not yet in the outlook)." % (
                dw(nx["effective_from"], "en"), pn(nx["code"]), md_en(nx["published"]))) if nx.get("published") else "")
    cal = [x for x in (ctx.get("calendar") or []) if tm <= x.get("date", "") <= t7]
    offs = [x for x in cal if x.get("holiday")]
    if cal:
        names = [x for x in offs if x.get("name")]
        known.append(("向こう7日のうち土日・祝日は%d日です%s。" % (len(offs), "（祝日: %s）" % "、".join("%s %s" % (md_ja(x["date"]), x["name"]) for x in names) if names else "")) if J else
                     "%d of the next 7 days are weekends or public holidays%s." % (len(offs), " (holidays: %s)" % ", ".join(md_en(x["date"]) for x in names) if names else ""))
    big = list({(b.get("plant"), b.get("unit")): b for b in ((ctx.get("outages") or {}).get("big") or [])
                if b.get("fuel") == "揚水" and b.get("change") == "starting" and tm <= (b.get("start") or "") <= t7}.values())   # 同じ号機の重なった行は1つ
    if big:
        tot = sum(b.get("mw") or 0 for b in big)
        known.append(("向こう7日に始まる揚水発電所の停止は%d件・合わせて%sです（揚水が止まると、市場で買う量が増えやすくなります）。" % (len(big), mw(tot))) if J else
                     "%d pumped hydro outages start in the next 7 days, %s in total (when pumped hydro stops, the volume bought in the market tends to rise)." % (len(big), mw(tot).replace("MW", " MW")))
    wx = ctx.get("weather") or {}
    diffs = [z["tmax"] - z["tmax_norm"] for a in AREAS9 for z in (wx.get(a) or []) if z.get("tmax") is not None and z.get("tmax_norm") is not None]
    if diffs:
        av = _mean(diffs)
        known.append(("気象庁の週間予報では、9エリアの最高気温は平年より平均%s℃%sです（気温は、今の取引の形では値段の見通しに効きませんでした＝下の「当たり具合」）。" % (
            format(abs(av), ".1f"), "高い見込み" if av > 0 else "低い見込み" if av < 0 else "で平年並み")) if J else
            "The JMA one-week forecast puts maximum temperatures across the 9 areas %s°C %s normal on average (temperature did not improve the price outlook in tests under the current market design; see accuracy below)." % (
                format(abs(av), ".1f"), "above" if av > 0 else "below" if av < 0 else "at"))
    rv = (ctx.get("reserve") or {}).get("ahead2") or []
    if rv:
        x = rv[0]
        cnt = [(a, (x.get("areas") or {}).get(a, {}).get("n_lt10")) for a in AREAS9]
        cnt = [(a, n) for a, n in cnt if n]
        if cnt and x.get("date"):
            known.append(("%sは、広域予備率が10%%を切るコマが %s あります（決まりで三次調整力②の必要量の表が替わり、募集量は約6割小さくなりました＝2026年3月14日〜11月の実績の比べ）。" % (
                dw(x["date"], "ja"), "、".join("%s %dコマ" % (a, n) for a, n in cnt))) if J else
                "On %s, slots with a wide-area reserve margin below 10%%: %s (under the rules a different tertiary reserve 2 requirement table applies, and the requested volume was about 60%% smaller, comparing actual results from March 14 to November 2026)." % (
                dw(x["date"], "en"), ", ".join("%s %d" % (an(a), n) for a, n in cnt)))
    known = [k for k in known if k]
    if used or known:
        parts_a.append("<h3>%s</h3>" % esc("この7日に効く材料" if J else "What matters for these 7 days"))
        if used:
            parts_a.append("<p>%s</p><ul>%s</ul>" % (esc("見通しの式で使っている材料:" if J else "Used in the outlook:"), "".join("<li>%s</li>" % esc(u) for u in used)))
        if known:
            parts_a.append("<p>%s</p><ul>%s</ul>" % (esc("決まっている予定と、知っておく材料:" if J else "Scheduled items and other things to know:"), "".join("<li>%s</li>" % esc(k) for k in known)))
    # エリアごと
    ar = o.get("area") or {}
    arows = []
    for c in AREA_ORDER:
        if c not in ar:
            continue
        cells = []
        for a in AREAS9:
            v = (ar[c].get(a) or {}).get("fcst7") or {}
            cells.append(esc(("%s（%s〜%s）" if J else "%s (%s–%s)") % (f(v["mid"]), f(v.get("lo80")), f(v.get("hi80"))) if v.get("mid") is not None and v.get("lo80") is not None else
                             f(v["mid"]) if v.get("mid") is not None else ""))
        if any(cells):
            arows.append([esc(pn(c))] + cells)
    if arows:
        cv = [v.get("cover80") for v in (o.get("area_skill") or {}).values() if v.get("cover80") is not None]
        parts_a.append("<h3>%s</h3>" % esc("エリアごとの見通し（向こう7日の平均）" if J else "Outlook by area (7-day average)"))
        parts_a.append('<p class="fl-scroll">%s</p>' % ("表は横にずらして見られます →" if J else "Swipe the table sideways to see all columns →"))
        parts_a.append(table_html([esc("商品" if J else "Product")] + [esc(an(a)) for a in AREAS9], arows))
        parts_a.append('<p class="md-note">%s</p>' % esc(
            ("電源のあるエリア別の平均落札価格（%s）の、向こう7日の平均の見通し。かっこは80%%の幅。エリアの値段は振れが大きいので、幅も広くなります%s。" % (
                U, "（過去の試しで、実際が80%%の幅に入った割合は %d〜%d%%）" % (round(min(cv) * 100), round(max(cv) * 100)) if cv else "")) if J else
            ("7-day average outlook of the average winning price (%s) by area of the power source; 80%% range in brackets. Area prices swing more, so the ranges are wider%s." % (
                U, " (in past tests, %d–%d%% of outcomes fell inside the 80%% range)" % (round(min(cv) * 100), round(max(cv) * 100)) if cv else ""))))
    # 三次②の跳ねる日（あれば）
    t2 = o.get("tert2")
    if isinstance(t2, dict) and t2.get("p_spike"):
        rows = [[esc(dw(x["date"], lang)), esc("%d%%" % round(x["p"] * 100))] for x in t2["p_spike"] if x.get("p") is not None and x.get("date")]
        if rows:
            parts_a.append("<h3>%s</h3>" % esc("三次調整力②の跳ねる日の見込み" if J else "Tertiary reserve 2: chance of a spike day"))
            parts_a.append("<p>%s</p>" % esc(("その日の平均落札価格が%s円を超える日になる見込み（過去の割合は%d%%）。" % (f(t2.get("threshold")), round((t2.get("base_rate") or 0) * 100))) if J else
                                              "Chance that the day's average winning price exceeds %s yen (past share: %d%%)." % (f(t2.get("threshold")), round((t2.get("base_rate") or 0) * 100))))
            parts_a.append(table_html([esc("日" if J else "Day"), esc("見込み" if J else "Chance")], rows))
    parts_a.append(src_note(o, ["eprx", "need", "calendar", "wx_fcst", "outages", "reserve"], lang))
    parts_a.append('<p class="md-note">%s <a href="%s/%s" download>%s</a></p>' % (
        esc("見通しの数字（日付・商品・見通し・幅の下と上・募集量の見通し）:" if J else "Outlook figures (date, product, outlook, range low and high, requested volume):"), base, OUTLOOK_CSV,
        esc("CSV（見通し）" if J else "CSV (outlook)")))
    parts_a.append('<p class="md-note">%s</p>' % esc(DISCLAIM if J else DISCLAIM_EN))
    secs = [("outlook", "これから7日間の見通し（需給調整市場）" if J else "Outlook for the next 7 days (balancing market)", "\n".join(p for p in parts_a if p))]

    # ======== 節B 見通しの材料
    pb = []
    miss = o.get("missing") or {}
    gone = ("取得できなかったため、今日は載せていません。" if J else "Not shown today because the data could not be fetched.")
    cal = ctx.get("calendar") or []
    if cal:
        pb.append("<h3>%s</h3>" % esc("暦（今日から14日）" if J else "Calendar (next 14 days)"))
        hd = [esc("日" if J else "Day")] + [esc(md_ja(x["date"]) if J else md_en(x["date"])) for x in cal]
        r1 = [esc("曜日" if J else "Weekday")] + [esc(WD_JA[datetime.date.fromisoformat(x["date"]).weekday()] if J else WD_EN[datetime.date.fromisoformat(x["date"]).weekday()]) for x in cal]
        r2 = [esc("区分" if J else "Type")] + [esc((x.get("name") or ("土日" if datetime.date.fromisoformat(x["date"]).weekday() >= 5 else "祝日")) if J else
                                                ("Holiday" if x.get("name") else "Weekend" if datetime.date.fromisoformat(x["date"]).weekday() >= 5 else "Holiday")) if x.get("holiday") else
                                               esc("平日" if J else "Weekday") for x in cal]
        pb.append('<p class="fl-scroll">%s</p>' % ("表は横にずらして見られます →" if J else "Swipe the table sideways to see all columns →"))
        pb.append(table_html(hd, [r1, r2]))
        lk = kl(lang, "daily", "calendar", "ナレッジ（暦）" if J else "Knowledge (calendar)")
        pb.append(('<p class="md-note">%s %s</p>' % (esc("休日の効き方:" if J else "How holidays matter:"), lk) if lk else "") + src_note(o, ["calendar"], lang))
    pb.append("<h3>%s</h3>" % esc("天気と気温（9エリア・向こう7日）" if J else "Weather and temperature (9 areas, next 7 days)"))
    if ctx.get("weather") and "o2" in ofigs:
        pb.append("<p>%s</p>" % esc("三次調整力②の募集量は、予報が「曇り」「晴れ時々曇り」の日に多く、快晴と雨の日は少なくなりがちです（太陽光の出方の読みにくさで、要る量が変わるため）。"
                                    "気温は卸電気の値段を通して火力・揚水の札に届きますが、蓄電池の札には届きにくい材料です。" if J else
                                    "The tertiary reserve 2 volume tends to be larger on days forecast as cloudy or sunny with clouds, and smaller on clear and rainy days (solar output is harder to predict). "
                                    "Temperature reaches thermal and pumped hydro bids through wholesale prices, but reaches battery bids less."))
        pb.append(fig("o2", "気象庁の週間予報: エリアごとの天気と最高気温（色は平年との差・℃）" if J else "JMA one-week forecast: weather and maximum temperature by area (colour = difference from normal, °C)"))
        lk = kl(lang, "daily", "weather", "天気の読み方（ナレッジ）" if J else "How to read the weather (knowledge)")
        pb.append(('<p class="md-note">%s</p>' % lk if lk else "") + src_note(o, ["wx_fcst", "wx_normal"], lang))
    else:
        pb.append("<p>%s</p>" % esc(gone))
    ev = [x for x in (ctx.get("events") or []) if clean_ok(x.get("title"), x.get("what"), x.get("source_title"), x.get("source_url"))]
    ev.sort(key=lambda x: (0 if x.get("kind") in ("need", "cap") else 1, x.get("date") or ""))
    pb.append("<h3>%s</h3>" % esc("決まっている予定（今日から60日）" if J else "Scheduled items (next 60 days)"))
    if sched_link:                                     # 長い先の節がある日は「これから決まっている事」にまとめる（同じ事を2度書かない）
        pb.append('<p>%s <a href="#schedule">%s</a></p>' % (esc("決まっている予定は、上の" if J else "Scheduled items are listed above in"),
                                                            esc("「これから決まっている事（3か月先まで）」にまとめました。" if J else "“What is already scheduled (up to 3 months ahead)”.")))
    elif ev:
        rows = []
        for x in ev:
            dd = (md_ja(x["date"]) + ("〜" + md_ja(x["date_end"]) if x.get("date_end") else "")) if J else (md_en(x["date"]) + ("–" + md_en(x["date_end"]) if x.get("date_end") else ""))
            if J:
                ttl, what, srct = x.get("title") or "", x.get("what") or "", x.get("source_title") or "出どころ"
            else:
                ttl = next((t for p, t in EVENT_EN if (x.get("id") or "").startswith(p)), EVENT_KIND_EN.get(x.get("kind"), "Scheduled item"))
                what, srct = "", "Source (Japanese)"
            link = '<a href="%s" rel="noopener">%s</a>' % (esc(x["source_url"]), esc(srct)) if x.get("source_url") else ""
            rows.append([esc(dd), esc(ttl), esc(what), link] if J else [esc(dd), esc(ttl), link])
        pb.append(table_html([esc(h) for h in (["日付", "予定", "何が変わるか", "出どころ"] if J else ["Date", "Item", "Source"])], rows))
        pb.append('<p class="md-note">%s %s</p>' % (esc("出どころの頁で日付を確かめた予定だけを載せています。" if J else "Only items whose dates were confirmed on the source page."),
                                                 kl(lang, "daily", "schedule", "予定の読み方（ナレッジ）" if J else "Reading the schedule (knowledge)")))
    else:
        pb.append("<p>%s</p>" % esc("今日から60日に、確かめた予定はありません。" if J else "No confirmed scheduled items in the next 60 days."))
    pb.append("<h3>%s</h3>" % esc("発電所の停止（全国）" if J else "Power plant outages (national)"))
    og = ctx.get("outages") or {}
    if og.get("daily") and "o3" in ofigs:
        pb.append(fig("o3", "発電所の停止の量（全国・火力・揚水・原子力・万kW・7日前〜14日先・縦の破線は今日）" if J else
                      "Power plant outages (national; thermal, pumped hydro and nuclear; 10 MW units; 7 days back to 14 days ahead; dashed line = today)"))
        rows = []
        lim = (datetime.date.fromisoformat(o["made_on"]) + datetime.timedelta(days=14)).isoformat()
        pick = {}
        for b in og.get("big") or []:                  # 同じ号機・同じ向き（始まる／終わる）は1行（出力の大きい方）。200MW 以上の大きい物を、出力の大きい順に20行まで
            day = b.get("start") if b.get("change") == "starting" else b.get("end_planned")
            if not day or not (o["made_on"] <= day <= lim) or (b.get("mw") or 0) < 200 or not clean_ok(b.get("plant"), b.get("unit")):
                continue
            k = (b.get("plant"), b.get("unit"), b.get("change"))
            if k not in pick or (b.get("mw") or 0) > (pick[k].get("mw") or 0):
                pick[k] = b
        top = sorted(pick.values(), key=lambda b: -(b.get("mw") or 0))[:20]
        for b in sorted(top, key=lambda b: ((b.get("start") if b.get("change") == "starting" else b.get("end_planned")) or "", -(b.get("mw") or 0))):
            per = ("%s〜%s" % (md_ja(b["start"]), md_ja(b["end_planned"]) if b.get("end_planned") else "未定")) if J else \
                  ("%s–%s" % (md_en(b["start"]), md_en(b["end_planned"]) if b.get("end_planned") else "open"))
            fu = b.get("fuel") or ""
            rows.append([esc(an(b["area"]) if b.get("area") in AREA_EN else b.get("area") or ""), esc(fu if J else FUEL_EN.get(fu, "Other"))] +
                        ([esc("%s %s" % (b.get("plant") or "", b.get("unit") or ""))] if J else []) +
                        [esc(mw(b.get("mw")) if J else mw(b.get("mw")).replace("MW", " MW")), esc(per),
                         esc(("始まる" if b.get("change") == "starting" else "終わる") if J else ("starts" if b.get("change") == "starting" else "ends"))])
        if rows:
            pb.append("<p>%s</p>" % esc("これから14日に始まる・終わる大きい停止（200MW以上・出力の大きい順に20件まで）。揚水が止まると、市場で買う量が増えやすくなります。" if J else
                                        "Large outages (200 MW or more, up to the 20 largest) starting or ending in the next 14 days. When pumped hydro stops, the volume bought in the market tends to rise."))
            pb.append('<p class="fl-scroll">%s</p>' % ("表は横にずらして見られます →" if J else "Swipe the table sideways to see all columns →"))
            pb.append(table_html([esc(h) for h in (["エリア", "種別", "発電所（号機）", "出力", "期間（予定）", "この14日に"] if J else ["Area", "Type", "Output", "Period (planned)", "In the next 14 days"])], rows))
        pb.append(src_note(o, ["outages"], lang))
    else:
        pb.append("<p>%s</p>" % esc(gone))
    rv = (ctx.get("reserve") or {}).get("ahead2") or []
    rows = [[esc(dw(x["date"], lang))] + [esc("%d" % ((x.get("areas") or {}).get(a) or {}).get("n_lt10")) if ((x.get("areas") or {}).get(a) or {}).get("n_lt10") is not None else "" for a in AREAS9]
            for x in rv if x.get("date")]
    rows = [r for r in rows if any(r[1:])]               # 数の無い日（まだ公表されていない）は行を出さない
    if rows:
        pb.append("<h3>%s</h3>" % esc("広域予備率が10%を切るコマの数（翌々日の計画）" if J else "Slots with a wide-area reserve margin below 10% (two-day-ahead plan)"))
        pb.append("<p>%s %s</p>" % (esc("予備率が10%を切るコマでは、決まりで三次調整力②の必要量の表が替わり、募集量は約6割小さくなりました（2026年3月14日〜11月の実績の比べ）。数は48コマのうちのコマの数です。" if J else
                                                         "In slots below 10%, the rules switch the tertiary reserve 2 requirement table, and the requested volume was about 60% smaller (comparing actual results from March 14 to November 2026). Counts are out of 48 slots."),
                                                     kl(lang, "quantity", "need", "募集量の決まり（ナレッジ）" if J else "How volumes are set (knowledge)")))
        pb.append('<p class="fl-scroll">%s</p>' % ("表は横にずらして見られます →" if J else "Swipe the table sideways to see all columns →"))
        pb.append(table_html([esc("日" if J else "Day")] + [esc(an(a)) for a in AREAS9], rows))
        pb.append(src_note(o, ["reserve"], lang))
    elif "reserve" in miss:
        pb.append("<h3>%s</h3><p>%s</p>" % (esc("広域予備率が10%を切るコマの数" if J else "Slots with a wide-area reserve margin below 10%"), esc(gone)))
    st = ctx.get("seat") or {}
    sw = ctx.get("seat_window") or {}
    rows = []
    for a in AREAS9:
        v = st.get(a) or {}
        if v.get("q") is None or v.get("full_share_mtd") is None:
            continue
        rows.append([esc(an(a)), esc(f(v["q"], 1)), esc("%d%%" % round(v["full_share_mtd"] * 100)), esc("%d%%" % round(v["r_mtd"] * 100) if v.get("r_mtd") is not None else "")])
    if rows and sw.get("from") and sw.get("to"):
        pb.append("<h3>%s</h3>" % esc("一次調整力（オフライン枠）の席（%s〜%s）" % (md_ja(sw["from"]), md_ja(sw["to"])) if J else "Primary reserve (offline category) seats (%s–%s)" % (md_en(sw["from"]), md_en(sw["to"]))))
        pb.append("<p>%s %s</p>" % (esc("一次調整力のオフラインの枠（席）は、エリアごとに量が決まっていて、そのエリアにある電源が落札できるのは、その量までです。席がいっぱいだったコマの割合が高いエリアでは、それ以上は通らないので、同じエリアの札どうしの取り合いになります。値段の動きは下の表のとおりです。" if J else
                                                         "The offline primary reserve slot (seats) has a fixed amount in each area, and power sources in that area can win only up to that amount. In areas where a high share of slots had full seats, nothing more can get through, so bids within the same area compete with each other. Prices are shown in the table below."),
                                                     kl(lang, "quantity", "seat", "席の読み方（ナレッジ）" if J else "How seats work (knowledge)")))
        pb.append(table_html([esc(h) for h in (["エリア", "席の量（MW・コマ平均）", "席がいっぱいだったコマの割合", "平均落札価格÷上限"] if J else ["Area", "Seats (MW, slot average)", "Share of slots with full seats", "Average winning price ÷ cap"])], rows))
        pb.append(src_note(o, ["eprx"], lang))
    news = [n for n in (o.get("news") or []) if n.get("url") and clean_ok(n.get("title_ja"), n.get("summary_ja"), n.get("title"), n.get("summary_en"), n.get("url"))]
    news = [n for n in news if (n.get("title_ja") if J else (n.get("title_en") or n.get("title")))]
    if news:
        pb.append("<h3>%s</h3>" % esc("新しい発表・論文（直近14日）" if J else "New announcements and papers (last 14 days)"))
        li = []
        for n in news:
            ttl = n.get("title_ja") if J else (n.get("title_en") or n.get("title"))
            summ = (n.get("summary_ja") or "") if J else (n.get("summary_en") or "")
            why = (n.get("why_ja") or "") if J else (n.get("why_en") or "")
            day = (md_ja(n["date"]) if J else md_en(n["date"])) if re.match(r"^\d{4}-\d{2}-\d{2}$", n.get("date") or "") else ""
            li.append('<li>%s<a href="%s" rel="noopener">%s</a>%s%s%s</li>' % (esc(day + "　" if J and day else day + " " if day else ""), esc(n["url"]), esc(ttl),
                                                                       esc("（%s）" % n["org"] if J and n.get("org") else " (%s)" % n["org"] if n.get("org") and not re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", n["org"]) else ""),   # 英語の頁に日本語の機関名を出さない
                                                                       ("<br>" + esc(summ)) if summ else "", ("<br>" + esc(why)) if why else ""))
        pb.append('<ul>%s</ul>' % "".join(li))
    secs.append(("drivers", "見通しの材料（暦・天気・決まっている予定・発電所の停止）" if J else "Inputs to the outlook (calendar, weather, schedule, plant outages)", "\n".join(p for p in pb if p)))

    # ======== 節C 当たり具合
    pc = []
    tr = o.get("track") or {}
    pc.append("<h3>%s</h3>" % esc("①実際に出した見通しの成績" if J else "① Results of the outlooks actually published"))
    summ = tr.get("summary") or {}
    if tr.get("n") and summ:
        days = (datetime.date.fromisoformat(o["made_on"]) - datetime.date.fromisoformat(tr["since"])).days if tr.get("since") else 0
        rows = [[esc(pn(c)), esc("%d" % v["n"]), esc(f(v.get("mae"))), esc(f(v.get("mae_base"))), esc("%d%%" % round(v["cover80"] * 100) if v.get("cover80") is not None else "")]
                for c in OCODES for v in [summ.get(c)] if v and v.get("n")]
        pc.append("<p>%s</p>" % esc(("%sから毎日残している見通しを、あとで公表された実際と並べた成績です%s。" % (md_ja(tr["since"]), "（まだ%d日分です）" % days if days < 30 else "")) if J else
                                    "Outlooks saved every day since %s, compared with the outcomes published later%s." % (md_en(tr["since"]), " (only %d days so far)" % days if days < 30 else "")))
        pc.append(table_html([esc(h) for h in (["商品", "件数（1〜7日先）", "外れの平均（円）", "土台だけの外れ（円）", "80%の幅に入った割合"] if J else
                                                ["Product", "Count (1–7 days ahead)", "Average error (yen)", "Error of the base alone (yen)", "Share inside the 80% range"])], rows))
    else:
        pc.append("<p>%s</p>" % esc("実際に出した見通しの成績は、まだありません。見通しは毎日残していて、実際が公表されると並べ始めます（その間は、下の②の過去のデータで試した結果を見てください）。" if J else
                                    "No published outlook has been scored yet. Every outlook is saved, and comparisons start once the outcomes are published (until then, see ② past tests below)."))
    pc.append("<h3>%s</h3>" % esc("②過去のデータで試した結果" if J else "② Results of tests on past data"))
    rows = []
    win = None
    for c in have:
        sk = dl[c].get("skill") or {}
        mae, nv, cv = sk.get("mae") or [], sk.get("mae_naive") or [], sk.get("cover80") or []
        if len(mae) < 7 or mae[0] is None:
            continue
        win = win or sk.get("window")
        rows.append([esc(pn(c)), esc("%d" % sk["n"] if sk.get("n") is not None else ""), esc(f(mae[0])), esc(f(mae[6])), esc(f(nv[0]) if len(nv) > 6 else ""), esc(f(nv[6]) if len(nv) > 6 else ""),
                     esc("%d%%" % round(cv[0] * 100) if cv and cv[0] is not None else ""), esc(f(sk.get("level")))])
    if rows:
        w0, w1 = (win.split("..") + [""])[:2] if isinstance(win, str) else (list(win) + [""])[:2] if win else ("", "")
        rp = any((dl[c].get("skill") or {}).get("kind") == "replay" for c in have)     # 式の選びもその日の物（見通しの計算が replay と書く時）
        pc.append("<p>%s</p>" % esc(("%s〜%sの毎日を起点に、その日までのデータだけで%s1〜7日先を出し、あとの実際と比べました（値段・円/kW・30分）。「前の日の値のまま」は、何もしないで前の日の値を使った場合の外れです。" % (
            d_ja(w0), md_ja(w1), "（土台と足し引きの選びも、その日までのデータでやり直して）" if rp else "")) if J and w0 and w1 else
            ("Each day from %s to %s was used as a starting point: the 1–7 day outlook was made from data up to that day only%s and compared with what happened (price, yen/kW per 30 min). "
             "“Previous day as is” is the error of simply reusing the previous day's value." % (d_en(w0), d_en(w1), " (with the choice of base and adjustments also redone on that data)" if rp else "")) if w0 and w1 else ""))
        pc.append('<p class="fl-scroll">%s</p>' % ("表は横にずらして見られます →" if J else "Swipe the table sideways to see all columns →"))
        pc.append(table_html([esc(h) for h in (["商品", "起点の数", "外れ 1日先", "外れ 7日先", "前の日の値のまま 1日先", "前の日の値のまま 7日先", "80%の幅に入った割合（1日先）", "値段の平均の水準"] if J else
                                                ["Product", "Starting days", "Error, 1 day ahead", "Error, 7 days ahead", "Previous day as is, 1 day", "Previous day as is, 7 days",
                                                 "Share inside the 80% range (1 day)", "Average price level"])], rows))
        pc.append('<p class="md-note">%s</p>' % esc("外れ＝見通しの真ん中と実際の差の大きさの平均。値段の水準に比べて外れがどれだけかを見てください。" if J else
                                                     "Error = average size of the gap between the middle of the outlook and the outcome. Compare it with the price level."))
    o4c = (o.get("o4") or {}).get("codes") or {}
    if o4c and "o4" in ofigs:
        test = "test" in ((o.get("o4") or {}).get("kinds") or [])
        cap = ("見通しと実際（一次調整力と三次調整力②・直近30日・前の日に出した1日先の見通しと幅）%s" % ("。金の破線は過去のデータで試した値（その日までのデータだけで出し直した物）" if test else "")) if J else \
              ("Outlook versus outcome (primary reserve and tertiary reserve 2; last 30 days; 1-day-ahead outlook made the day before, with ranges)%s" % (
                  "; dashed gold = values from tests on past data (re-made using only data up to each day)" if test else ""))
        pc.append(fig("o4", cap))
    rows = []
    seen = []
    for t in tested:
        if (t.get("y"), t.get("key")) not in seen:
            seen.append((t.get("y"), t.get("key")))
    tb = (o.get("tert2_tested") or {}).get("base_brier_half")
    for y, k in seen:
        ts = [t for t in tested if t.get("y") == y and t.get("key") == k]
        if not ts or not label_en(ts[0], k):
            continue
        if not ts or any(t.get("used") for t in ts) and all(t.get("used") for t in ts):
            continue
        bad = [t for t in ts if not t.get("used")]
        ok_ = [t for t in ts if t.get("used")]
        ex = next((t for c in AREA_ORDER for t in bad if t.get("code") == c and ((t.get("numbers") or {}).get("cand_half") or (t.get("numbers") or {}).get("brier_half"))), None)
        num = ""
        if ex:
            nb = ex["numbers"]
            if y == "spike" and nb.get("brier_half") and tb:
                num = ("当たりの物差し（小さいほど良い・前半・後半）: 過去の割合だけ %s・%s → %s・%s" if J else "Score (lower is better; first and second half): past share only %s, %s → %s, %s") % (
                    format(tb[0], ".3f"), format(tb[1], ".3f"), format(nb["brier_half"][0], ".3f"), format(nb["brier_half"][1], ".3f"))
            elif nb.get("base_half") and nb.get("cand_half"):
                u, nd = ("円" if J else " yen", 2) if y == "price" else ("MW" if J else " MW", 0)
                num = ("%s: 外れ（前半・後半）土台 %s・%s%s → %s・%s%s" if J else "%s: error (first and second half) base %s, %s%s → %s, %s%s") % (
                    pn(ex["code"]), format(nb["base_half"][0], ",.%df" % nd), format(nb["base_half"][1], ",.%df" % nd), u, format(nb["cand_half"][0], ",.%df" % nd), format(nb["cand_half"][1], ",.%df" % nd), u)
        res = ("効かなかった" if all(t.get("result") == "効かなかった" for t in bad) else "試せなかった" if all(t.get("result") == "試せなかった" for t in bad) else "効かなかった・試せなかった") if J else \
              ("did not help" if all(t.get("result") == "効かなかった" for t in bad) else "could not be tested" if all(t.get("result") == "試せなかった" for t in bad) else "did not help / could not be tested")
        what = {"price": "値段" if J else "price", "req": "募集量" if J else "volume", "spike": "跳ねる日" if J else "spike days"}.get(y, y)
        rows.append([esc(t["label"] if J else label_en(t, k)) for t in ts[:1]] + [esc(what), esc("%d" % len(bad)), esc(res + ((("（%sでは効いた）" % "・".join(pn(t["code"]) for t in ok_)) if J else " (helped for %s)" % ", ".join(pn(t["code"]) for t in ok_)) if ok_ else "")), esc(num)])
    if rows:
        pc.append("<h3>%s</h3>" % esc("試して効かなかった材料" if J else "Factors that did not help in tests"))
        pc.append("<p>%s</p>" % esc("過去のデータで1つずつ足して試し、試した期間の前半でも後半でも外れが3%以上小さくならなかった物は使っていません。数字は例（いちばん上の商品）。" if J else
                                    "Each factor was added and tested on past data. Factors that did not cut the error by 3% or more in both halves of the test period are not used. Numbers are an example (first product listed)."))
        pc.append('<p class="fl-scroll">%s</p>' % ("表は横にずらして見られます →" if J else "Swipe the table sideways to see all columns →"))
        pc.append(table_html([esc(h) for h in (["材料", "何の見通しに", "効かなかった商品の数", "結果", "数字（例）"] if J else ["Factor", "Outlook for", "Products where it did not help", "Result", "Numbers (example)"])], rows))
    bl = sorted({m for c in have for m in [(dl[c].get("method") or {}).get("base") or (dl[c].get("method") or {}).get("price")] if m in BASE_JA})
    pc.append("<h3>%s</h3>" % esc("見通しの出し方" if J else "How the outlook is made"))
    steps = (["土台は直近の水準です（商品ごとに、過去の試しで外れのいちばん小さい取り方。今は%s）。" % "・".join(BASE_JA[b] for b in bl),
              "休日・曜日・必要量の表の変わり目・天気・気温・卸電気の値段・発電所の停止などを1つずつ足して試し、試した期間の前半でも後半でも外れが土台より3%以上小さくなった物だけを使います。",
              "先の日の天気は、試しでは平年値だけを知っている厳しい側で判断し、毎日の見通しには気象庁の週間予報を使います。",
              "幅は、その日より前の外れ（直近60件）の分布から作ります。",
              "出した見通しは毎日残し、あとで実際と並べます（上の①）。今の取引の形（2026年3月14日〜・30分ごとの前日取引）は、まだ冬を越していません。"] if J else
             ["The base is the recent level (for each product, the variant with the smallest error in past tests; currently %s)." % ", ".join(BASE_EN[b] for b in bl),
              "Holidays, weekdays, changes in the requirement table, weather, temperature, wholesale prices, plant outages and other factors are added one at a time and kept only if they cut the error by 3% or more in both halves of the test period.",
              "In tests, future weather is judged on the strict side (knowing only climate normals); the daily outlook uses the JMA one-week forecast.",
              "Ranges come from the distribution of past errors (the latest 60) before each day.",
              "Every outlook is saved and later compared with the outcome (① above). The current market design (since March 14, 2026, day-ahead in 30-minute slots) has not yet been through a winter."])
    pc.append("<ol>%s</ol>" % "".join("<li>%s</li>" % esc(s) for s in steps))
    lks = [x for x in (kl(lang, "daily", "persist", "値段は前の日を引きずる（ナレッジ）" if J else "Prices carry over from the previous day (knowledge)"),
                       kl(lang, "bids", "bidders", "誰が札を出しているか（ナレッジ）" if J else "Who is bidding (knowledge)")) if x]
    if lks:
        pc.append('<p class="md-note">%s %s</p>' % (esc("詳しくは" if J else "More in"), ("・" if J else " · ").join(lks)))
    pc.append(src_note(o, ["eprx", "need", "calendar", "wx_obs", "wx_normal", "wx_fcst", "jepx", "outages", "reserve"], lang))
    pc.append('<p class="md-note"><b>%s</b></p>' % esc(DISCLAIM if J else DISCLAIM_EN))
    secs.append(("accuracy", "見通しの当たり具合" if J else "How accurate the outlook is", "\n".join(p for p in pc if p)))
    return secs


# ------------------------------------------------------------------ 長い先・エリアごとの見通し（2026-11-29 中島「市場レポートの速報、月報の将来予測って、エリアごと、商品ごとにもっと長く出せるよね。」）
# 入力は latest.json の outlook.long（bin/market_flash.py が旗 market_outlook_long_in_flash_enabled の後ろで入れる・無ければ節を出さない）。
LFIG_NAMES = ["l1", "l2"]
LONG_CSV, LONG_ACC_CSV, NEED_CSV = "balancing-outlook-long.csv", "balancing-outlook-long-accuracy.csv", "balancing-need-table.csv"
LCSS = """
#outlook-long .rp-body,#outlook-area .rp-body,#accuracy-long .rp-body,#schedule .rp-body,#outlook-long .rp-table,#outlook-area .rp-table,#accuracy-long .rp-table,#schedule .rp-table{max-width:1120px}
#outlook-long h3,#outlook-area h3,#accuracy-long h3,#schedule h3{font-size:1.05rem;color:var(--navy);margin:26px 0 8px}
.fl-lt td small{display:block;font-size:.74rem;color:var(--text-3);white-space:nowrap}
.fl-det{margin:10px 0;border:1px solid var(--border);border-radius:10px;padding:6px 12px;background:#fff}
.fl-det summary{cursor:pointer;font-weight:800;color:var(--navy);padding:6px 0}
.fl-lt th,.fl-lt td{vertical-align:top}
"""   # 長い先の節がある日だけ足す
MONTH_LABEL_EN = {"当月の残り": "Rest of this month", "翌月": "Next month", "翌々月": "Month after next", "3か月先": "3 months ahead"}
SCHED_KIND = [("need", "必要量の表", "Requirement tables"), ("cap", "上限価格", "Price cap"), ("rule", "決まり", "Rules"), ("holiday", "祝日と年末年始", "Public holidays and year end"),
              ("outage", "大きい発電所の停止の計画", "Planned outages of large power plants"), ("auction", "入札の日程", "Auction schedule"), ("other", "そのほか", "Other")]
HOLIDAY_EN = {"元日": "New Year's Day", "成人の日": "Coming of Age Day", "建国記念の日": "National Foundation Day", "天皇誕生日": "Emperor's Birthday",
              "春分の日": "Vernal Equinox Day", "昭和の日": "Showa Day", "憲法記念日": "Constitution Memorial Day", "みどりの日": "Greenery Day", "こどもの日": "Children's Day",
              "海の日": "Marine Day", "山の日": "Mountain Day", "敬老の日": "Respect for the Aged Day", "秋分の日": "Autumnal Equinox Day", "スポーツの日": "Sports Day",
              "文化の日": "Culture Day", "勤労感謝の日": "Labour Thanksgiving Day", "振替休日": "Substitute holiday", "休日": "Holiday"}
LSHOW_WEEKS, LSHOW_MONTHS = (1, 2, 4, 8), ("当月の残り", "1か月先")


def long_of(d):
    """使ってよい長い先（outlook.long・made_on が見通しと同じ日・形がそろっている）か None。"""
    o = outlook_of(d)
    L = (o or {}).get("long")
    if not isinstance(L, dict) or L.get("made_on") != o.get("made_on") or len(L.get("weeks") or []) != 8 or not L.get("national"):
        return None
    return L


def _wlab(w, lang):
    return ("%s〜%s" % (md_ja(w["from"]).replace("月", "/").replace("日", ""), md_ja(w["to"]).replace("月", "/").replace("日", ""))) if lang == "ja" else "%s–%s" % (md_en(w["from"]), md_en(w["to"]))


def _mlab(m, lang):
    lab = m.get("label") or ""
    if lang == "ja":
        return "%s（%s）" % (lab, ("%s〜%s" % (md_ja(m["from"]), md_ja(m["to"])) if m["from"] != m["to"] else md_ja(m["from"])) if lab == "当月の残り" else mon_ja(m["key"]))
    return "%s (%s)" % (MONTH_LABEL_EN.get(lab, lab), mon_en(m["key"]))


def _cell(p, mark=False, nd=2, lang="ja"):
    """真ん中と幅（小さい字）。値が無ければ「—」。mark＝幅が目安。"""
    if not isinstance(p, dict) or p.get("mid") is None:
        return "—"
    band = ""
    if p.get("lo80") is not None and p.get("hi80") is not None:
        band = "<small>%s%s%s</small>" % (esc(format(p["lo80"], ",.%df" % nd)), "〜" if lang == "ja" else "–", esc(format(p["hi80"], ",.%df" % nd)))
    return "%s%s%s" % (esc(format(p["mid"], ",.%df" % nd)), "※" if mark else "", band)


def long_csv(d, lang, which):
    """長い先の CSV（1行目に出どころ）。which: long＝全国とエリア×商品×日・週・月／acc＝長さごとの当たり具合／need＝必要量の表の月ごとの値。無い日は出どころと注だけ。"""
    J = lang == "ja"
    L = long_of(d)
    src = ('"出典: 電力需給調整力取引所（EPRX）「取引結果」速報値（https://www.eprx.or.jp/information/results.php）・「調整力必要量」（https://www.eprx.or.jp/information/requirement.php）、'
           '気象庁（https://www.jma.go.jp/）、内閣府「国民の祝日について」（https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html）、発電情報公開システム HJKS（https://hjks.jepx.or.jp/）、'
           '電力広域的運営推進機関（https://www.occto.or.jp/）から サイエンスエックス株式会社が機械で計算した参考の値（%s%s）"' % (BASE, PATH)) if J else \
          ('"Source: reference values calculated automatically by Science X Inc. from EPRX trading results (https://www.eprx.or.jp/information/results.php) and requirement tables '
           '(https://www.eprx.or.jp/information/requirement.php), JMA (https://www.jma.go.jp/), the Cabinet Office holiday list (https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html), '
           'HJKS (https://hjks.jepx.or.jp/) and OCCTO (https://www.occto.or.jp/) (%s%s)"' % (BASE, PATH_EN))
    out = [src]
    f2 = lambda v, nd=2: "" if v is None else ("%.*f" % (nd, v))  # noqa: E731
    pn = (lambda c: PROD_JA.get(c, c)) if J else (lambda c: PROD_EN[c])
    an = (lambda a: a) if J else (lambda a: AREA_EN.get(a, a))
    if which == "long":
        out.append(",".join(["範囲", "エリア", "商品", "区切り", "始め", "終わり", "見通し（円/kW・30分）", "80%の幅の下", "80%の幅の上", "50%の幅の下", "50%の幅の上", "幅の呼び方", "募集量の見通し（MW）", "見通しを出した日"] if J else
                            ["scope", "area", "product", "span", "from", "to", "price_outlook_yen_per_kw_30min", "lo80", "hi80", "lo50", "hi50", "band_is", "requirement_outlook_mw", "made_on"]))
        if L:
            wk = {w["k"]: w for w in L["weeks"]}
            mk = {m["key"]: m for m in L["months"]}
            bi = lambda b: ("" if not b else b if J else ("80%" if b == "80%" else "rough guide"))  # noqa: E731
            for c in OCODES:
                n = (L["national"] or {}).get(c) or {}
                for x in n.get("weeks") or []:
                    w, p, r = wk.get(x.get("k")) or {}, x.get("price") or {}, x.get("req") or {}
                    out.append(",".join(["全国" if J else "national", "", pn(c), ("%d週先" % x["k"]) if J else "week %d" % x["k"], w.get("from", ""), w.get("to", "")] +
                                        [f2(p.get(k)) for k in ("mid", "lo80", "hi80", "lo50", "hi50")] + [bi(x.get("band_is")), f2(r.get("mid"), 0), L["made_on"]]))
                for x in n.get("months") or []:
                    m, p, r = mk.get(x.get("key")) or {}, x.get("price") or {}, x.get("req") or {}
                    out.append(",".join(["全国" if J else "national", "", pn(c), (m.get("label") or x["key"]) if J else MONTH_LABEL_EN.get(m.get("label"), x["key"]), m.get("from", ""), m.get("to", "")] +
                                        [f2(p.get(k)) for k in ("mid", "lo80", "hi80", "lo50", "hi50")] + [bi(x.get("band_is")), f2(r.get("mid"), 0), L["made_on"]]))
                for a in AREAS9:
                    A = ((L.get("area") or {}).get(c) or {}).get(a) or {}
                    rq = A.get("req") or {}
                    rw = {x.get("k"): x for x in rq.get("weeks") or []}
                    rm = {x.get("key"): x for x in rq.get("months") or []}
                    for x in A.get("days") or []:
                        p = x.get("price") or {}
                        out.append(",".join(["エリア" if J else "area", an(a), pn(c), "日" if J else "day", x.get("date", ""), x.get("date", "")] +
                                            [f2(p.get(k)) for k in ("mid", "lo80", "hi80")] + ["", "", "", "", L["made_on"]]))
                    for x in A.get("weeks") or []:
                        w, p = wk.get(x.get("k")) or {}, x.get("price") or {}
                        out.append(",".join(["エリア" if J else "area", an(a), pn(c), ("%d週先" % x["k"]) if J else "week %d" % x["k"], w.get("from", ""), w.get("to", "")] +
                                            [f2(p.get(k)) for k in ("mid", "lo80", "hi80")] + ["", "", "", f2((rw.get(x.get("k")) or {}).get("mid"), 0), L["made_on"]]))
                    for x in A.get("months") or []:
                        m, p = mk.get(x.get("key")) or {}, x.get("price") or {}
                        out.append(",".join(["エリア" if J else "area", an(a), pn(c), (m.get("label") or x["key"]) if J else MONTH_LABEL_EN.get(m.get("label"), x["key"]), m.get("from", ""), m.get("to", "")] +
                                            [f2(p.get(k)) for k in ("mid", "lo80", "hi80")] + ["", "", "", f2((rm.get(x.get("key")) or {}).get("mid"), 0), L["made_on"]]))
    elif which == "acc":
        out.append(",".join(["商品", "範囲", "長さ", "起点の数", "重ならない区切りの数", "外れ（円）", "いまの値が続くと見た時の外れ（円）", "80%の幅に入った割合", "幅の呼び方"] if J else
                            ["product", "scope", "horizon", "n", "n_independent", "mae_yen", "mae_if_current_level_continues_yen", "cover80", "band_is"]))
        if L:
            S = L.get("skill") or {}
            for c in OCODES:
                for scope, sk in (("全国" if J else "national", S.get(c) or {}), ("9エリアまとめ" if J else "9 areas pooled", (S.get("area") or {}).get(c) or {})):
                    for x in (sk.get("weeks") or []):
                        out.append(",".join([pn(c), scope, ("%d週先" % x["k"]) if J else "week %d" % x["k"], str(x.get("n") or ""), str(x.get("n_indep") or ""),
                                             f2(x.get("mae"), 4), f2(x.get("mae_naive"), 4), f2(x.get("cover80"), 3), (x.get("band_is") or "") if J else ("rough guide" if x.get("band_is") == "目安" else x.get("band_is") or "")]))
                    for x in (sk.get("months") or []):
                        out.append(",".join([pn(c), scope, x.get("h", "") if J else MONTH_LABEL_EN.get(x.get("h"), {"1か月先": "1 month ahead", "2か月先": "2 months ahead"}.get(x.get("h"), x.get("h", ""))),
                                             str(x.get("n") or ""), str(x.get("n_indep") or ""), f2(x.get("mae"), 4), f2(x.get("mae_naive"), 4), f2(x.get("cover80"), 3),
                                             (x.get("band_is") or "") if J else ("rough guide" if x.get("band_is") == "目安" else x.get("band_is") or "")]))
    else:
        out.append(",".join(["商品", "エリア", "月", "必要量の表の値（MW）"] if J else ["product", "area", "month", "requirement_table_mw"]))
        if L:
            for c in OCODES:
                for a, rows in ((L.get("table") or {}).get(c) or {}).items():
                    for x in rows:
                        out.append(",".join([pn(c), (a if J else ("national" if a == "全国" else AREA_EN.get(a, a))), x.get("month", ""), f2(x.get("mw"), 1)]))
    if not L:
        out.append('"%s"' % ("今日は長い先の見通しを出していません" if J else "No long-range outlook today"))
    return ("﻿" + "\r\n".join(out) + "\r\n").encode("utf-8")


def long_sections(d, lang, figs, ver, fig):
    """長い先の4節: outlook-long・outlook-area・schedule・accuracy-long。返り: {id: (id, 題, 中身)}。節ごとに try（落ちた節は出さず、訳を印字して残す）。"""
    J = lang == "ja"
    o = outlook_of(d)
    L = long_of(d)
    base = PATH if J else PATH_EN
    pn = (lambda c: PROD_JA.get(c, c)) if J else (lambda c: PROD_EN[c])
    an = (lambda a: a) if J else (lambda a: AREA_EN[a])
    U = "円/kW・30分" if J else "yen/kW per 30 min"
    nat = L.get("national") or {}
    have = [c for c in OCODES if c in nat]
    scroll = '<p class="fl-scroll">%s</p>' % ("表は横にずらして見られます →" if J else "Swipe the table sideways to see all columns →")
    disc = '<p class="md-note">%s</p>' % esc(DISCLAIM if J else DISCLAIM_EN)
    out = {}

    def sec_a():
        p = []
        p.append("<p>%s</p>" % esc(
            "7日より先の見通しは、いまの水準が続くと置いた真ん中（休日の多さなど暦の足し引きだけ）と、過去に同じ長さでどれだけ動いたかから作った幅です。先の動きを当てる物ではありません。"
            "過去の試しでは、1〜2週先は「いまの値が続く」と見るより少し良く当たりましたが、4週より先と月ごとは差がほとんど無く、幅も目安です。" if J else
            "Beyond 7 days, the middle value assumes the current level continues (adjusted only for the calendar, such as the number of holidays), and the range comes from how much prices moved over the same length in the past. "
            "It does not predict future moves. In past tests, 1–2 weeks ahead did slightly better than assuming today's value continues, but beyond 4 weeks and by month there was little difference and the ranges are only a rough guide."))
        lk = kl(lang, "daily", "outlook", "見通しの読み方（ナレッジ）" if J else "How to read the outlook (knowledge)")
        if lk:
            p.append('<p class="md-note">%s</p>' % lk)
        if "l1" in figs_l:
            p.append(fig("l1", ("8週先までの見通し（全国・商品ごと）: 左はこれまで8週の週の平均（実際）、右はこれから8週の真ん中と幅（%s・薄い帯は80%%、濃い帯は50%%。幅が目安の週は薄く）" % U) if J else
                         "Outlook up to 8 weeks ahead (national, by product): left, weekly averages over the past 8 weeks (actual); right, the middle and range for the next 8 weeks (%s; light = 80%%, dark = 50%%; paler where the range is only a rough guide)" % U))
        p.append("<h3>%s</h3>" % esc("週ごと（明日から7日ずつ・8週）" if J else "Weekly blocks (7 days each from tomorrow, 8 weeks)"))
        head = [esc("商品" if J else "Product")] + [esc(("%d週先 " % w["k"] if J else "Week %d, " % w["k"]) + _wlab(w, lang)) for w in L["weeks"]]
        rows = []
        for c in have:
            ws = {x.get("k"): x for x in nat[c].get("weeks") or []}
            rows.append([esc(pn(c))] + [_cell((ws.get(w["k"]) or {}).get("price"), (ws.get(w["k"]) or {}).get("band_is") == "目安", lang=lang) for w in L["weeks"]])
        p.append(scroll + '<div class="fl-lt">' + table_html(head, rows) + "</div>")
        p.append('<p class="md-note">%s</p>' % esc(("上の数字が真ん中、小さい字が80%%の幅（%s）。※は、過去の試しで幅の当たりが足りず、幅が目安の週です。" % U) if J else
                                                   "Large figure = middle; small figures = 80%% range (%s). ※ = weeks where the range fell short in past tests and is only a rough guide." % U))
        p.append("<h3>%s</h3>" % esc("月ごと（当月の残り・翌月・翌々月・3か月先）" if J else "By month (rest of this month, next month, the month after, 3 months ahead)"))
        head = [esc("商品" if J else "Product")] + [esc(_mlab(m, lang)) for m in L["months"]]
        rows = []
        for c in have:
            ms = {x.get("key"): x for x in nat[c].get("months") or []}
            cells = []
            for m in L["months"]:
                x = ms.get(m["key"]) or {}
                cl = _cell(x.get("price"), x.get("band_is") == "目安", lang=lang)
                if x.get("month_mid") is not None and m.get("label") == "当月の残り":
                    cl += "<small>%s %s</small>" % (esc("月全体の見込み" if J else "whole month"), esc(f(x["month_mid"])))
                cells.append(cl)
            rows.append([esc(pn(c))] + cells)
        p.append(scroll + '<div class="fl-lt">' + table_html(head, rows) + "</div>")
        p.append('<p class="md-note">%s</p>' % esc("月ごとの幅は、全部の商品で目安です（過去に重ならない区切りの数が少ないため）。「月全体の見込み」は、もう分かっている日の実際と残りの日の見通しを合わせた値です。" if J else
                                                   "Monthly ranges are only a rough guide for every product (few non-overlapping past periods). “Whole month” combines the days already known with the outlook for the remaining days."))
        # 買う量
        p.append("<h3>%s</h3>" % esc("買う量（募集量の見込みと、必要量の表の決まっている値）" if J else "Volumes (requested volume outlook and the fixed requirement-table values)"))
        rows = []
        idx = {1: 0, 4: 3, 8: 7}
        for c in have:
            ws = nat[c].get("weeks") or []
            ms = nat[c].get("months") or []
            cells = [esc(mw((ws[i].get("req") or {}).get("mid"))) if len(ws) > i and (ws[i].get("req") or {}).get("mid") is not None else "—" for i in idx.values()]
            cells += [esc(mw((x.get("req") or {}).get("mid"))) if (x.get("req") or {}).get("mid") is not None else "—" for x in ms]
            rows.append([esc(pn(c))] + cells)
        head = [esc("商品" if J else "Product")] + [esc(("%d週先" % k) if J else "Week %d" % k) for k in idx] + [esc(_mlab(m, lang)) for m in L["months"]]
        p.append(scroll + table_html(head, rows))
        lv = [c for c in have if (L.get("req_basis") or {}).get(c) == "level"]
        p.append('<p class="md-note">%s</p>' % esc(
            ("募集量（全国・1日のコマ平均）の見込み。%sは、いまの量が続くと置いた値です。" % ("全部の商品" if len(lv) == len(have) else "・".join(pn(c) for c in lv))) if J and lv else
            "募集量（全国・1日のコマ平均）の見込み。" if J else
            ("Requested volume outlook (national, daily slot average). For %s it assumes the current volume continues." % ("all products" if len(lv) == len(have) else ", ".join(pn(c) for c in lv))) if lv else
            "Requested volume outlook (national, daily slot average)."))
        T = L.get("table") or {}
        months = sorted({x.get("month") for c in T for x in (T[c].get("全国") or []) if x.get("month")})
        if months:
            rows = []
            for c in OCODES:
                tv = {x.get("month"): x.get("mw") for x in ((T.get(c) or {}).get("全国") or [])}
                if not tv:
                    continue
                cells, prev = [], None
                for mth in months:
                    v = tv.get(mth)
                    cells.append("—" if v is None else esc(mw(v)) + ("<small>%s</small>" % esc(("前の月から" if J else "vs prior month ") + sgn(v - prev, 0, "MW" if J else " MW")) if prev is not None else ""))
                    prev = v if v is not None else prev
                rows.append([esc(pn(c))] + cells)
            p.append("<p>%s</p>" % esc("必要量の表（送配電会社が要るとした量・9エリアの合計・コマ平均）の月ごとの値です。見通しではなく、公表された決まっている値です。市場で買う量（募集量）は、市場の外で確保する分などが引かれるので、この表より小さくなります。" if J else
                                       "Monthly values of the requirement table (the volume grid operators say they need; 9-area total, slot average). These are published, fixed values, not an outlook. The volume actually bought in the market (requested volume) is smaller, because amounts secured outside the market and others are deducted."))
            p.append(scroll + '<div class="fl-lt">' + table_html([esc("商品" if J else "Product")] + [esc(mon_ja(m) if J else mon_en(m)) for m in months], rows) + "</div>")
            p.append(src_note(o, ["need"], lang))
        notes = L.get("notes") or []
        if notes and J:
            p.append('<ul class="md-note">%s</ul>' % "".join("<li>%s</li>" % esc(n.replace("下の一覧（scheduled）", "下の「これから決まっている事」").replace("（scheduled）", ""))
                                                         for n in notes if clean_ok(n)))
        elif notes:
            p.append('<ul class="md-note"><li>%s</li><li>%s</li></ul>' % (esc("This assumes the rules stay as they are; ranges widen further ahead."),
                                                                          esc("Scheduled rule changes (monthly switch of the requirement table, price cap changes and so on) are listed under “What is already scheduled”. Monthly table switches are not built into the price outlook.")))
        p.append('<p class="md-note">%s <a href="%s/%s" download>%s</a> ・ <a href="%s/%s" download>%s</a></p>' % (
            esc("数字の CSV:" if J else "CSV:"), base, LONG_CSV, esc("長い先とエリアごとの見通し" if J else "long-range and area outlook"), base, NEED_CSV, esc("必要量の表の月ごとの値" if J else "requirement table by month")))
        p.append(src_note(o, ["eprx", "need", "calendar"], lang))
        p.append(disc)
        return ("outlook-long", "8週先・3か月先までの見通し（全国）" if J else "Outlook up to 8 weeks and 3 months ahead (national)", "\n".join(x for x in p if x))

    def sec_b():
        p = []
        A = L.get("area") if isinstance(L.get("area"), dict) else {}
        w1 = L["weeks"][0]
        p.append("<p>%s</p>" % esc(("電源のあるエリアごとの平均落札価格（%s）の見通しです。来週（%s）の真ん中を格子で並べ、商品ごとにエリアの表を付けました。エリア別は落札の量が少ない所があり、全国より外れが大きくなります。" % (U, _wlab(w1, "ja"))) if J else
                                   "Outlook of the average winning price (%s) by area where the power source is. The grid shows next week's middle (%s); each product has an area table below. Some areas clear little volume, so area outlooks miss by more than the national one." % (U, _wlab(w1, "en"))))
        if "l2" in figs_l:
            p.append(fig("l2", ("エリアごとの来週の見通し（%s・%s・色は商品ごとに濃いほど高い）" % (_wlab(w1, "ja"), U)) if J else "Next week's outlook by area (%s, %s; shading per product, darker = higher)" % (_wlab(w1, "en"), U)))
        cols = [("w", 1, "来週" if J else "Next week"), ("w", 2, "2週先" if J else "2 weeks"), ("w", 4, "4週先" if J else "4 weeks"), ("w", 8, "8週先" if J else "8 weeks")]
        cols += [("m", m["key"], (m.get("label") if J else MONTH_LABEL_EN.get(m.get("label"), m["key"])) + ("（%s）" % mon_ja(m["key"]) if J else " (%s)" % mon_en(m["key"]))) for m in L["months"][1:]]
        SA = (L.get("skill") or {}).get("area") or {}
        for c in AREA_ORDER:
            if c not in A:
                continue
            sw = {x.get("k"): x.get("band_is") for x in ((SA.get(c) or {}).get("weeks") or [])}
            rough = {(t, k): (t == "m" or sw.get(k) != "80%") for t, k, _ in cols}   # 幅が目安の長さ（9エリアまとめの当たりで決まる・月は全部）
            rows = []
            for a in AREAS9:
                X = A[c].get(a) or {}
                ws = {x.get("k"): x for x in X.get("weeks") or []}
                ms = {x.get("key"): x for x in X.get("months") or []}
                rows.append([esc(an(a))] + [_cell(((ws if t == "w" else ms).get(k) or {}).get("price"), rough[(t, k)], lang=lang) for t, k, _ in cols])
            p.append('<details class="fl-det"%s><summary>%s</summary>%s<div class="fl-lt">%s</div></details>' % (
                " open" if c in ("1-0", "1-1") else "", esc(pn(c)), scroll, table_html([esc("エリア" if J else "Area")] + [esc(t) for _, _, t in cols], rows)))
        if not any("<details" in x for x in p):        # エリアの表が1つも作れない日は節を出さない
            return None
        p.append('<p class="md-note">%s</p>' % esc("上の数字が真ん中、小さい字が幅。※は幅が目安の長さ。「—」は落札の無い所です。" if J else
                                                   "Large figure = middle; small figures = range. ※ = lengths where the range is only a rough guide. A dash means no awarded volume."))
        S = (L.get("skill") or {}).get("area") or {}
        rows = []
        for c in OCODES:
            s = S.get(c) or {}
            ws = {x.get("k"): x for x in s.get("weeks") or []}
            ms = {x.get("h"): x for x in s.get("months") or []}
            cells = []
            for x in (ws.get(1), ws.get(8), ms.get("1か月先")):
                if not x or x.get("mae") is None:
                    cells.append("—")
                    continue
                cells.append("%s<small>%s</small>" % (esc(f(x["mae"])), esc(("続くと見た時 %s" % f(x.get("mae_naive")) if J else "if level holds %s" % f(x.get("mae_naive"))) +
                                                                         (("・幅に %d%%" if J else ", in range %d%%") % round(x["cover80"] * 100) if x.get("cover80") is not None else ""))))
            if any(x != "—" for x in cells):
                rows.append([esc(pn(c))] + cells)
        if rows:
            p.append("<h3>%s</h3>" % esc("エリア別の当たり具合（9エリアまとめ）" if J else "Accuracy by area (9 areas pooled)"))
            p.append("<p>%s</p>" % esc("過去の試しで、エリア別の見通しの外れ（円）を9エリアまとめて数えました。エリア別は全国より外れが大きくなります。" if J else
                                       "Errors (yen) of the area outlooks in past tests, pooled over the 9 areas. Area outlooks miss by more than the national one."))
            p.append(scroll + '<div class="fl-lt">' + table_html([esc(h) for h in (["商品", "1週先の外れ", "8週先の外れ", "1か月先の外れ"] if J else ["Product", "Error, 1 week", "Error, 8 weeks", "Error, 1 month"])], rows) + "</div>")
        p.append('<p class="md-note">%s <a href="%s/%s" download>%s</a></p>' % (esc("エリア×商品×日・週・月の数字:" if J else "Figures by area × product × day, week and month:"), base, LONG_CSV, esc("CSV")))
        p.append(src_note(o, ["eprx"], lang))
        p.append(disc)
        return ("outlook-area", "エリアごとの見通し" if J else "Outlook by area", "\n".join(x for x in p if x))

    def sec_s():
        ev = {(x.get("date"), x.get("title")): x for x in ((o.get("context") or {}).get("events") or [])}
        rows_by = {}
        sched = [x for x in (L.get("scheduled") or []) if x.get("date") and x.get("title") and clean_ok(x.get("title"), x.get("source_url"))]
        merged = []
        for x in sorted(sched, key=lambda x: (x["date"], x.get("kind") or "")):
            if x.get("kind") == "need" and x["title"].startswith("必要量の表の月替わり"):      # 同じ日の表の月替わりの2行（値の変わりと出どころ）は1行にまとめる
                prev = next((m for m in merged if m["date"] == x["date"] and m.get("kind") == "need" and m["title"].startswith("必要量の表の月替わり")), None)
                if prev:
                    prev["effect"] = prev.get("effect") or x.get("effect")
                    prev["source_url"] = prev.get("source_url") or x.get("source_url")
                    continue
            merged.append(dict(x))
        for x in merged:
            k = x.get("kind") if x.get("kind") in [s[0] for s in SCHED_KIND] else "other"
            rows_by.setdefault(k, []).append(x)
        if not rows_by:
            return None
        p = ["<p>%s</p>" % esc("今日から3か月先までに決まっている事を、種類ごとに日付の順で並べました。見通しの数字は「決まりが今のまま」と置いているので、ここに載る変わり目の前後では外れやすくなります。" if J else
                               "Items already scheduled from today up to 3 months ahead, by type and date. The outlook assumes the rules stay as they are, so it tends to miss around the changes listed here.")]
        lk = kl(lang, "daily", "schedule", "予定の読み方（ナレッジ）" if J else "Reading the schedule (knowledge)")
        if lk:
            p.append('<p class="md-note">%s</p>' % lk)
        for k, ja, en in SCHED_KIND:
            if k not in rows_by:
                continue
            rows = []
            for x in rows_by[k]:
                e = x.get("effect") or {}
                if J:
                    ttl = x["title"]
                    w = (ev.get((x["date"], x["title"])) or {}).get("what") or ""
                    if k == "need" and any(c in e for c in PROD_JA):
                        w = "表の値の変わり（9エリアの合計・コマ平均）: " + "、".join("%s %s" % (PROD_JA[c], sgn(e[c], 0, "MW")) for c in OCODES if isinstance(e.get(c), (int, float)))
                    if k == "outage" and e.get("mw"):
                        w = "%s・%s%s" % (e.get("fuel") or "", mw(e["mw"]), "（%sまでの予定）" % md_ja(e["end_planned"]) if e.get("end_planned") else "")
                else:
                    am = re.search(r"（([^（）]+)）$", x["title"])
                    ar = AREA_EN.get(am.group(1)) if am else None
                    if k == "need":
                        ttl = "Monthly switch of the requirement table" if x["title"].startswith("必要量の表の月替わり") else "Tertiary reserve 2 requirement table switches to a new version" if "三次②" in x["title"] else "Requirement table change"
                    elif k == "rule":
                        ttl = "Tertiary reserve 2: monthly requirement table and procurement reduction coefficients take effect" if "三次②" in x["title"] else "Rule change"
                    elif k == "holiday":
                        ttl = "Year-end and New Year holidays" if "年末年始" in x["title"] else HOLIDAY_EN.get(x["title"], "Public holiday")
                    elif k == "outage":
                        ttl = "%s plant outage%s" % (FUEL_EN.get(e.get("fuel"), "Power"), (", " + ar) if ar else "")
                    elif k == "auction":
                        ttl = ("Long-Term Decarbonization Auction: " + ("registration of expected capacity" if "登録" in x["title"] else "bidding window" if "応札" in x["title"] else "schedule")) if "長期脱炭素" in x["title"] else "Auction schedule"
                    else:
                        ttl = "Subsidy programme (SII): completion deadline" if "SII" in x["title"] else "Scheduled item"
                    w = ""
                    if k == "need" and any(c in e for c in PROD_EN):
                        w = "Table change (9-area total, slot average): " + ", ".join("%s %s" % (PROD_EN[c], sgn(e[c], 0, " MW")) for c in OCODES if isinstance(e.get(c), (int, float)))
                    if k == "outage" and e.get("mw"):
                        w = "%s%s" % (mw(e["mw"]).replace("MW", " MW"), " (planned until %s)" % md_en(e["end_planned"]) if e.get("end_planned") else "")
                link = '<a href="%s" rel="noopener">%s</a>' % (esc(x["source_url"]), esc("出どころ" if J else "Source (Japanese)")) if x.get("source_url") else ""
                rows.append([esc(md_ja(x["date"]) if J else md_en(x["date"])), esc(ttl), esc(w), link])
            p.append("<h3>%s</h3>" % esc(ja if J else en))
            p.append(scroll + table_html([esc(h) for h in (["日付", "事柄", "何が変わるか", "出どころ"] if J else ["Date", "Item", "What changes", "Source"])], rows))
        p.append(src_note(o, ["need", "calendar", "outages", "events"], lang))
        return ("schedule", "これから決まっている事（3か月先まで）" if J else "What is already scheduled (up to 3 months ahead)", "\n".join(x for x in p if x))

    def sec_c():
        S = L.get("skill") or {}
        p = ["<p>%s</p>" % esc("これまで毎朝、その日までのデータだけで作った見通しを、同じ長さで実際と比べました（値段・円/kW・30分）。1〜2週先は「いまの値が続く」と見るより少し良く当たりましたが、4週より先と月ごとは差がほとんど無く、幅も当てになりません。" if J else
                               "Outlooks made every morning from data up to that day only were compared with what happened over the same length (price, yen/kW per 30 min). 1–2 weeks ahead did slightly better than assuming today's value continues; beyond 4 weeks and by month there was little difference and the ranges are not reliable.")]
        cols = [("w", k) for k in LSHOW_WEEKS] + [("m", h) for h in LSHOW_MONTHS]
        head = [esc("商品" if J else "Product")] + [esc((("%d週先" % k) if J else "%d week%s" % (k, "" if k == 1 else "s")) if t == "w" else (k if J else MONTH_LABEL_EN.get(k, "1 month ahead" if k == "1か月先" else k))) for t, k in cols]
        rows = []
        for c in OCODES:
            s = S.get(c) or {}
            ws = {x.get("k"): x for x in s.get("weeks") or []}
            ms = {x.get("h"): x for x in s.get("months") or []}
            cells = []
            for t, k in cols:
                x = (ws if t == "w" else ms).get(k)
                if not x or x.get("mae") is None:
                    cells.append("—")
                    continue
                sm = [("続くと見た時 %s" if J else "level holds %s") % f(x.get("mae_naive"))] if x.get("mae_naive") is not None else []
                if x.get("cover80") is not None:
                    sm.append(("幅に %d%%" if J else "in range %d%%") % round(x["cover80"] * 100))
                if x.get("n_indep"):
                    sm.append(("区切り %d" if J else "%d periods") % x["n_indep"])
                cells.append("%s%s%s" % (esc(f(x["mae"])), "※" if x.get("band_is") == "目安" else "", "".join("<small>%s</small>" % esc(y) for y in sm)))
            if any(x != "—" for x in cells):
                rows.append([esc(pn(c))] + cells)
        if not rows:                                   # 当たり具合の数字が無い日は節を出さない
            return None
        if rows:
            p.append(scroll + '<div class="fl-lt">' + table_html(head, rows) + "</div>")
            p.append('<p class="md-note">%s</p>' % esc("大きい数字＝外れ（見通しの真ん中と実際の差の平均・円）。小さい字＝いまの値が続くと見た時の外れ／80%の幅に入った割合／重ならない区切りの数。※＝幅が目安。" if J else
                                                       "Large figure = error (average gap between the middle and the outcome, yen). Small figures = error if today's value continues / share inside the 80% range / number of non-overlapping periods. ※ = range is only a rough guide."))
        few = [(x.get("h"), x.get("n_indep")) for x in ((S.get(have[0]) or {}).get("months") or []) if x.get("h") in ("2か月先", "3か月先")]
        if few:
            p.append("<p>%s</p>" % esc(("2か月先・3か月先は、重ならない区切りがまだ%sしか無く、数が足りないので出していません。" % "・".join("%dつ" % (n or 0) for _, n in few)) if J else
                                       "2 and 3 months ahead are not shown: there are only %s non-overlapping periods so far, which is not enough." % " and ".join(str(n or 0) for _, n in few)))
        rs = L.get("rule_share") or {}
        if rs.get("share_err") is not None and rs.get("share_rows") is not None and rs.get("days"):
            p.append("<p>%s</p>" % esc(("これまでの5〜8週先の見通しでは、外れの%d%%が、決まりの変わり目（%s）をまたいだ見通し（全体の%d%%）から出ました。決まりが変われば、長い先の見通しは大きく外れます。" % (
                round(rs["share_err"] * 100), "・".join(d_ja(x) for x in rs["days"]), round(rs["share_rows"] * 100))) if J else
                "In past 5–8 week outlooks, %d%% of the error came from outlooks that spanned a rule change (%s), which were %d%% of all outlooks. When the rules change, long-range outlooks miss by a lot." % (
                round(rs["share_err"] * 100), ", ".join(d_en(x) for x in rs["days"]), round(rs["share_rows"] * 100))))
        p.append('<p class="md-note">%s <a href="%s/%s" download>%s</a></p>' % (esc("数字の CSV:" if J else "CSV:"), base, LONG_ACC_CSV, esc("長さごとの当たり具合（全国と9エリアまとめ）" if J else "accuracy by horizon (national and 9 areas pooled)")))
        p.append(disc)
        return ("accuracy-long", "長い先はどこまで当たるか" if J else "How far ahead the outlook holds", "\n".join(x for x in p if x))

    figs_l = [n for n in ((d.get("figs") or {}).get("outlook") or []) if n in LFIG_NAMES and (lang, n) in figs]
    for fn in (sec_a, sec_b, sec_s, sec_c):
        try:
            r = fn()
        except Exception as ex:  # noqa: BLE001  落ちた節だけ出さない（速報そのものは出す）
            print("注: 長い先の節（%s）を作れなかった＝その節は出さない: %s" % (fn.__name__, str(ex)[:150]))
            continue
        if r:
            out[r[0]] = r
    return out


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
    ol = outlook_of(d) if outlook else None             # 見通し（あれば「今月の動き3つ」のすぐ後に節A〜C・無ければ今の頁のまま）
    ol_asof = outlook_asof(ol, lang) if ol else ""
    ol_hero = esc(("このすぐ下に、これから7日間の見通しと、その材料（天気・暦・決まっている予定・発電所の停止）も載せています。" if J else
                   " Just below, you will also find the outlook for the next 7 days and its inputs (weather, calendar, scheduled items and power plant outages).")) if ol else ""
    if J:
        title = "市場ノート 速報｜需給調整市場・卸電気を毎日更新｜サイエンスエックス"
        desc = ("需給調整市場（EPRX）と卸電気（JEPX）の最新の数字を、公表データを毎朝取り直して出す速報。今月1日からの毎日の動きを月号と同じ図で、"
                "7商品の応札倍率と平均落札価格、システムプライスと9エリアの平均価格と4時間の値差を、今月ここまで・最新の1日・前月（全日）の表で比べます。出典つき、CSV あり。")   # 日付は頁の頭と dateModified に（説明は毎日変えない＝llms.txt を日ごとに古くしない）
        if v2:   # 検索で多い言葉（需給調整市場の価格の推移・取引実績・落札＝約定の価格、卸電気のエリアの価格）を題と説明の頭に置く。h1 と本文は同じ
            title = "需給調整市場の価格推移と取引実績（落札価格・応札倍率）｜JEPXエリア価格も毎日更新｜サイエンスエックス"
            desc = ("需給調整市場（EPRX）の取引実績（速報値）から7商品の平均落札価格（約定価格の平均）と応札倍率を、卸電気（JEPX）からシステムプライスと9エリアの平均価格と4時間の値差を、"
                    "公表データを毎朝取り直して図と表で出す速報。今月1日からの毎日の推移を、今月ここまで・最新の1日・前月（全日）と比べます。出典つき、CSV あり。")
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
    scroll = '<p class="fl-scroll">%s</p>' % ("表は横にずらして見られます →" if J else "Swipe the table sideways to see all columns →")
    mk = ('<div class="fl-mk"><p>%s</p><a class="btn-primary" href="%s" data-cta="body" data-cta-target="market">%s</a></div>' % (
        ("いま売りに出ている蓄電所の案件は、蓄電所マーケットで登録なしで一覧できます（価格と資料は無料の登録のあと）。", "https://dealroom.scix.co.jp/", "蓄電所マーケットで案件を見る") if J else
        ("Battery storage projects for sale in Japan are listed on our marketplace; browse without signing up (prices and documents after free registration).", "https://dealroom.scix.co.jp/en", "See projects for sale")))
    no = [0]
    lg = long_of(d) if ol else None                     # 長い先・エリアごと（旗の後ろで latest.json に入る・無ければ今の頁のまま）
    osecs = outlook_sections(d, lang, figs, ver, no, sched_link=bool(lg)) if ol else []
    ls = long_sections(d, lang, figs, ver, lambda n, c: fig_html(lang, n, c, ver, figs)) if lg else {}
    if lg and "schedule" not in ls and osecs:          # まとめる先が作れなかった日は、#drivers の予定を今までどおり出す
        osecs = outlook_sections(d, lang, figs, ver, [0], sched_link=False)
    opart = osecs[:1] + [ls[k] for k in ("outlook-long", "outlook-area", "schedule") if k in ls] + osecs[1:] + [ls[k] for k in ("accuracy-long",) if k in ls]
    opart, nfig = renum(opart)
    fs = fig_sections(d, lang, figs, ver, nfig)
    parts = [("moves", m_h, "<p>%s</p>\n<ul class=\"rp-three\">%s</ul>\n%s" % (esc(m_lead), "".join("<li>%s</li>" % esc(m) for m in moves), kpis(d, lang)))]
    parts += opart
    parts += [x for x in fs if x[0].startswith("e")]
    mk_e, mk_j = market_links(areas, live) if v2 else ("", "")
    parts.append(("eprx", s2h, "%s\n%s\n<p class=\"md-note\">%s</p>%s" % (scroll, eprx_table(d, lang), esc(e_note), ("\n" + mk_e) if mk_e else "")))
    parts += [x for x in fs if x[0].startswith("j")]
    parts.append(("jepx", s3h, "%s\n%s\n<p class=\"md-note\">%s</p>\n%s%s" % (scroll, jepx_table(d, lang), esc(j_note), csvl, ("\n" + mk_j) if mk_j else "")))
    parts.append(("daily", s4h, "<p>%s</p>\n%s\n%s" % (esc(d_lead), scroll, daily_table(d, lang))))
    parts.append(("asof", s5h, "%s\n<ul>%s</ul>\n%s\n%s" % (table(asof_head, asof_rows(d, lang), 9), "".join("<li>%s</li>" % esc(n) for n in notes), more, mk)))
    sections = "\n".join('<section class="md" id="%s"><div class="container rp-body">\n<div class="section-label">%02d</div>\n<h2 class="md-h">%s</h2>\n%s\n</div></section>' % (
        sid, i, esc(h), inner) for i, (sid, h, inner) in enumerate(parts, 1))
    body = f"""{crumbs}
{hero}
{sections}
{footer}
</body>
</html>
"""
    js = jsonld(d, lang, title, desc, modified, bool(ol))
    if J:
        h = brp.page_head(title, desc, PATH, js, PATH_EN)
    else:
        h = brp.page_head_en(title, desc, PATH_EN, js, PATH)
    core = body.split(footer)[0]                    # 下の帯（会社の住所）を除いた中身＝禁止の語を見る相手
    return h.replace("</style>", CSS + (OCSS if ol else "") + (LCSS if lg else "") + "</style>", 1) + body, moves, week_of(d), core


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
    if hits and outlook_of(dd):                       # 見通しの節に当たったら、見通しなしの頁で焼き直す（速報そのものは止めない）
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
             "research/flash/latest.json": flash_json(dd, mv_ja, mv_en, w, bool(outlook_of(dd))),
             "research/flash/jepx-daily.csv": csv_daily(d, "ja"), "en/research/flash/jepx-daily.csv": csv_daily(d, "en")}
    for (lang, n), b in figs.items():
        if (n in OFIG_NAMES and not outlook_of(dd)) or (n in LFIG_NAMES and not long_of(dd)):
            continue
        files["%sresearch/flash/%s.svg" % ("" if lang == "ja" else "en/", n)] = b
    for lang in ("ja", "en"):                         # 見通しの CSV: 見通しのある日だけ作る。前に作った物があって今日は無い日は、見出しと注だけにする（前の日の見通しを残さない）
        rel = "%sresearch/flash/%s" % ("" if lang == "ja" else "en/", OUTLOOK_CSV)
        if outlook_of(dd) or os.path.isfile(os.path.join(ROOT, rel)):
            files[rel] = outlook_csv(dd, lang)
        for name, which in ((LONG_CSV, "long"), (LONG_ACC_CSV, "acc"), (NEED_CSV, "need")):   # 長い先の CSV: 同じ扱い（無い日は出どころと注だけ）
            rel = "%sresearch/flash/%s" % ("" if lang == "ja" else "en/", name)
            if long_of(dd) or os.path.isfile(os.path.join(ROOT, rel)):
                files[rel] = long_csv(dd, lang, which)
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
