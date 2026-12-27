#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「蓄電所の市場ノート 見通し」（/research/flash・/en/research/flash・毎朝更新。道具と社内の呼び名は「速報」のまま）を焼く。

頁の並び（2026-11-30 中島「予測と速報が２重になっていて、同じデータが２かいでてるよね。…毎日見るユーザーの立場から見直して。あと、コラムへを見てを強くしないとここだけではデータ不足だよね」
「みんな電力管区べつにみたいよりも、電力管区を並べて違いを見たいよね。全体的に作り直して」）: 毎日変わる数字が先・変わりにくい材料が後・実績と見通しは同じ図・同じ数字は1回・管区は並べて見せる。
  頭（名前・1行の説明・データの時点の札・目次）→ きょうの要点（#today・中に「今月の動き3つ」＝bin/press_release.py がこの見出しの下の3文を読む）→
  管区を並べて見る｜需給調整市場（#outlook＝蓄電所マーケットのエリアの頁が ?area=<slug>#outlook で結ぶ。商品ごとに9管区を並べる図〔印 #grid・押さなくても全部の商品〕・なぜ高い・なぜ安い〔#why〕・管区ごとの小さな図・選んだ管区の札・管区の違いのもと）→
  全国の流れ（#national）→ 卸電気（#jepx・先にエリアを並べる）→ これからの予定と、見通しの材料（#schedule・#drivers）→ 見通しの決め方と確かさ（#accuracy）→
  読み解くコラム（#columns・各段の終わりにもコラムへの札）→ データの時点と出典（#asof）。見通しの無い日は #schedule と #accuracy が無い（実績だけ）。頁に <table> は置かない。
  図は、頁の中の台本（AREA_JS）が頁の中の JSON（fl-area-data）から描く物と、作ってある SVG の絵（e4・e5・e6・j1・j2・j4 の6枚。ほかの5枚は頁に出さないが、住所は残す）。
以下は前からの経緯（2026-11-23〜29）。節の並びと表の話は、上の新しい並びで置き換えた。

2026-11-23 中島（対話画面）「市場レポートの考え方整理。毎日最新データを落として速報。毎月１日に先月のデータを落として月報。
今色々あってわかりにくい。JEPXと需給調整のレポートを分ける必要ないよね。」「メニュー多いのは良くない。シンプルに。速報で毎日の最新データ。
毎月１日の前月最新データがいい。」＝市場の頁は2本だけ: 速報（この頁・毎日）と月の号（/research/<YYYY-MM>・毎月1日・build_reports.py）。

読むもの（リポジトリには置かない）: ~/.openclaw/workspace/state/market_flash/latest.json（bin/market_flash.py が毎朝、公表データを取り直して数える。
  数字と日付だけ。文はここで決まった型にはめる＝LLM を使わない）。SCIX_FLASH_JSON で替えられる。
2026-11-24 中島（対話画面）「グラフにしてくれないと読まない。先週じゃなくて、当月の動きを１日から全部出して。月報と同じく、需給調整が先頭だよね。
月報と全く違うフォーマットにして何が楽しい。」＝頁の型を月号と同じにする: 節の並びは 今月の動き3つ → ①需給調整市場（EPRX）→ ②卸電気（JEPX）→ 表、
図は月号と同じ描き方（作業域の bin/market_flash_figs.py が描く SVG・11枚）、中身は当月1日からの日ごとと今月ここまで。週ごとの表は頁に出さない。

生成するもの（全文を書き直す。手で直さない）:
  research/flash/index.html, en/research/flash/index.html   頁（上の並び）
  research/flash/<名前>.svg, en/research/flash/<名前>.svg     図（速報の数字と同じ置き場の figs/{ja,en}/ から写す。数字と一緒に作られた物だけ＝入力の figs.ok）
  research/flash/latest.json                              速報の要点（データの日付・今月の動きの文・週の印）。bin/press_release.py の速報の本が読む
  research/flash/jepx-daily.csv, en/research/flash/jepx-daily.csv   卸電気の日ごとの平均と4時間の値差（今月と前月・10エリア）
  research/flash/balancing-*.csv（日英）                  見通し（全国のあす・全国と管区のあすと週・幅に入った割合）・必要量の表・発電所の停止（これから14日・200MW以上）
見通しの段がある日（入力に outlook.long.show がある日）の頁の頭: 見通し（管区ごとの札＝数字・理由・気をつける予定、図＝実際の線＋前の日の時点の見通し＋これからの幅）→
  これからの予定と、見通しの材料（年表・発電所の停止〔横棒・量・揚水のエリア〕・天気と気温・暦・広域予備率・オフライン枠の席・新しい発表）。材料の図は頁に書く SVG（表は置かない）。
  sitemap.xml                                           /research/flash と /en/research/flash の行（hreflang・lastmod＝データを取り直した日）
古いデータを新しく見せない: 入力の最新の受渡日が、いま焼いてある頁（research/flash/latest.json）より古ければ何も書かない（前の版のまま＝日付も前のまま）。
需給調整市場の数字は頁の表の集計だけ（日ごとの CSV は出さない＝build_report_data.py と同じ扱い）。

使い方:
    python3 scripts/build_flash.py            # 書き換えて差分を報告（入力が無い・読めない＝rc 2・何も書かない）
    python3 scripts/build_flash.py --check    # 書き換えずに、ずれているかだけ（ずれていれば 1）
毎朝の同期（scripts/sync_projects_json.sh）が月の号の後に呼ぶ。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import contextlib
import datetime
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_reports as brp  # noqa: E402  head・CSS・禁止の語・発行者を共用する
import build_market_data as bmd  # noqa: E402
import flash_mid  # noqa: E402  「ひと目で」の中の段「1日と今月の動きを、図で見る」（3枚の図・元は市場データの棚）
import eprx_credit  # noqa: E402  取引所（EPRX）の公表データの、決まった出典の字
import xdefault  # noqa: E402  hreflang の x-default（言葉の対がある頁だけ）

BASE = bmd.BASE
SRC = os.environ.get("SCIX_FLASH_JSON", os.path.join(os.path.expanduser("~"), ".openclaw", "workspace", "state", "market_flash", "latest.json"))
FIG_SRC = os.path.join(os.path.dirname(SRC), "figs")     # <言葉>/<名前>.svg（数字と同じ回に bin/market_flash.py が描く）
# COLUMN 56 の図1（管区ごとの1か月の売上の地図・2MW・8MWh の1基・全部の市場＋容量・当社の計算）を「ひと目で見る」の最後に出す
# （2026-12-14 中島「このコラムの図１を　https://www.scix.co.jp/research/flash　に最新を出したほうがいいよね」）。
# 地図の絵（静的な SVG・日英）と数は作業域の column56/台本/make_map_part.py が作る（毎朝、焼く前に作り直す＝出せるデータ.json の最後の月）。
# 頁に出す前に、地図の月と9管区の額が 出せるデータ.json（COLUMN 56 の頁と同じ元）の最後の月と同じかを確かめ、違えば段を落とす。
_WS = os.path.join(os.path.expanduser("~"), ".openclaw", "workspace")
C56MAP_DIR = os.environ.get("SCIX_FLASH_C56MAP") or os.path.join(_WS, "state", "c56_map", "flash")
C56_DATA = os.environ.get("SCIX_FLASH_C56DATA") or os.path.join(_WS, "column56", "読み手の問い", "出せるデータ.json")
C56_MAKER = os.path.join(_WS, "column56", "台本", "make_map_part.py")
C56_PY = os.path.join(os.path.expanduser("~"), ".openclaw", "bin", "python3")
C56_PATH = {"ja": "/column-bess-earnings", "en": "/en/column-bess-earnings"}
# 日ごとの売上（2026-12-18 中島「先月いくら売り上げたかだけじゃなく、昨日の売上を出して」）: 作業域の bin/market_day_earnings.py が毎朝
# state/market_day/earn/<月>.json に昨日の分まで足す。地図の作り手（make_map_part.py）が meta.json の days に写し、ここで元の数と1つずつ照らす。
C56_DAY_EARN = os.environ.get("SCIX_FLASH_C56DAY") or os.path.join(_WS, "state", "market_day", "earn")
FIG_NAMES = ["e1", "e2", "e3", "e4", "e5", "e6", "j1", "j2", "j3", "j4", "j5"]   # 頁に出す順＝図1〜図11（需給調整市場が先）
FOUR = ["北海道", "東京", "関西", "九州"]               # 図の線に出す4エリア（月号と同じ）
SPREAD_BIG = 10.0                                       # 4時間の値差がこの円/kWh 以上の日を数える（月号と同じ）
PATH, PATH_EN = "/research/flash", "/en/research/flash"
FIRST = "2026-11-23"      # 頁を作った日（JSON-LD の datePublished。dateModified はデータを取り直した日）
OUTLOOK_SINCE = "2026-11-29"   # 管区ごとの見通しを毎朝出し始めた日（頁の「この見通しは、◯◯から毎朝出しています」。報道発表の「始めた日」の根拠にもなる）
# 題・説明・頁の中のマーケットの入口の新しい版（日本語）を出し始める日。同じ頁を14日以内に2度変えない決まり（O16-37）のため、
# 住所を /research へ移した 2026-11-25 の14日後から＝その日以降の最初の取り直しで切り替わる（構造化データは頁を変えた日に数えないので、すぐ出す）。
HEAD_V2_FROM = "2026-11-29"   # 2026-11-29 中島「名前は、もう速報じゃないね」→「市場ノート 見通し」。名前を替える指示なので、見通し入りの題と説明を今日から（14日の線の例外）
MARKET = "https://dealroom.scix.co.jp"
NAME, NAME_EN = "蓄電所の市場ノート 見通し", "Battery Storage Market Notes: Daily Outlook"
AREAS = ["システム", "北海道", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州"]
AREA_JA = {"システム": "システム（全国）"}
AREA_EN = {"システム": "System (Japan)", "北海道": "Hokkaido", "東北": "Tohoku", "東京": "Tokyo", "中部": "Chubu", "北陸": "Hokuriku", "関西": "Kansai",
           "中国": "Chugoku", "四国": "Shikoku", "九州": "Kyushu"}
# 一次の2つの商品（2026-11-29）: 取引所の CSV の商品区分は 1-0＝「一次調整力」・1-1＝「一次オフライン」で、1-1 の募集・応札・落札は 1-0 を上回らない
#   ＝1-0 はオフライン枠の分を含む一次の全体、1-1 はその内数（足すと二重に数える）。前は 1-0 を「オンライン」と呼んでいた（取り違え）
PROD_JA = {"1-0": "一次調整力", "1-1": "蓄電池向けの枠", "2-1": "二次調整力①", "2-2": "二次調整力②",
           "3-1": "三次調整力①", "3-2": "三次調整力②", "4-0": "複合商品"}
PROD_EN = {"1-0": "Primary reserve", "1-1": "Battery category", "2-1": "Secondary reserve 1", "2-2": "Secondary reserve 2",
           "3-1": "Tertiary reserve 1", "3-2": "Tertiary reserve 2", "4-0": "Composite product"}
PRIMARY_NOTE = {"ja": "「一次調整力」は、蓄電池向けの枠の分も含む、一次調整力の全体です。「蓄電池向けの枠」は、その一部です。2つを足すと、二重に数えることになります。",
                "en": "“Primary reserve” is the whole of primary reserve, including the battery category. The “battery category” is part of that total, so adding the two counts it twice."}
WD_JA = "月火水木金土日"
MONTHS_EN = brp.MONTHS_EN
JEPX_URL = "https://www.jepx.jp/"
EPRX_URL = "https://www.eprx.or.jp/information/results.php"

CV_JS = """<script>/* 頁の中のリンク・戻る・読み直しの時は、飛び先がずれないように全部の段を先に並べる */(function(){var d=document.documentElement;function a(){d.classList.add('fl-all');}var n=null;try{n=performance.getEntriesByType('navigation')[0];}catch(e){}if(location.hash||(n&&n.type!=='navigate'))a();window.addEventListener('hashchange',a);document.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('a[href*="#"]'))a();},true);})();</script>
"""
CSS = """
/* 画面の外の段は、近づくまで配置を計算しない（スマホで開いた時に3秒止まる仕事を減らす・2026-12-26 実測）。字は HTML に在るまま＝検索と頁内の検索には出る */
@supports(content-visibility:auto){@media screen{html:not(.fl-all) section.md{content-visibility:auto;contain-intrinsic-size:auto 1400px}}}
.rp-body p,.rp-body li{overflow-wrap:anywhere}
.fl-pair{font-size:1.02rem;line-height:1.8;color:var(--navy);margin:6px 0 4px}.fl-pair b{color:#0F7A52}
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
        return None, "需給調整市場の当月1日からの日ごとの数字がない"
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
        # やさしい言葉（O16-71・やさしい言葉の決まり.md の「応札倍率◯% → 買う量100に対して、申し込みが◯」・% は付けない。月報の今月の動きと同じ言い方）。
        # bin/press_release.py の速報の本は、この1本目から期間と「申し込みが◯」を読む（FLASH_TITLE_RX は前の型も読む）。
        s = "需給調整市場（EPRX）では、%sの一次調整力（蓄電池向けの枠の分を含む全体）は、送配電会社が買う量100に対して、申し込みが%sでした。値段（平均）は%s円でした（速報値）。" % (
            per_ja(e["mtd"]), f(er["1-0"]["ratio"], 1, ""), f(er["1-0"]["price"]))
        if p10 and epm:
            s += "前月（%s・全日）は、買う量100に対して申し込みが%s、値段（平均）が%s円でした。" % (mon_ja(epm), f(pr["1-0"]["ratio"], 1, ""), f(pr["1-0"]["price"]))
        out.append(s)
        out.append("三次調整力②の値段（平均）は%s円でした" % f(er["3-2"]["price"]) + ("（前月は%s円）。" % f(pr["3-2"]["price"]) if p32 else "。"))
        s = "電気そのものを売り買いする卸電力市場（JEPX）では、%sの全国の値段（システムプライス）の平均は%s円/kWhでした。4時間の値差%sは、東京で%s円、九州で%s円でした" % (
            per_ja(j["mtd"]), f(ja["システム"]["avg"]), "（日ごとの差の平均）" if many else "", f(ja["東京"]["s4"]), f(ja["九州"]["s4"]))
        out.append(s + ("。前月（%s・全日）は、全国の値段が%s円でした。東京の値差は%s円、九州の値差は%s円でした。" % (mon_ja(jpm), f(pa["システム"]["avg"]), f(pa["東京"]["s4"]), f(pa["九州"]["s4"])) if pok and jpm else "。"))
    else:
        s = "In the EPRX balancing market, for %s, primary reserve (the whole of it, including the battery category) drew offers of %s for every 100 the grid operator buys, at an average price of %s yen (preliminary)." % (
            per_en(e["mtd"]), f(er["1-0"]["ratio"], 1, ""), f(er["1-0"]["price"]))
        if p10 and epm:
            s += " Last month (%s, all days): offers of %s for every 100 bought, at an average price of %s yen." % (mon_en(epm), f(pr["1-0"]["ratio"], 1, ""), f(pr["1-0"]["price"]))
        out.append(s)
        out.append("Tertiary reserve 2 had an average price of %s yen" % f(er["3-2"]["price"]) + (" (last month: %s yen)." % f(pr["3-2"]["price"]) if p32 else "."))
        s = "On JEPX, the wholesale electricity market (where electricity itself is bought and sold), the national price (system price) averaged %s yen/kWh for %s. The 4-hour spread%s was %s yen in Tokyo and %s yen in Kyushu" % (
            f(ja["システム"]["avg"]), per_en(j["mtd"]), " (average of daily spreads)" if many else "", f(ja["東京"]["s4"]), f(ja["九州"]["s4"]))
        out.append(s + (". Last month (%s, all days), the national price averaged %s yen. The spread was %s yen in Tokyo and %s yen in Kyushu." % (mon_en(jpm), f(pa["システム"]["avg"]), f(pa["東京"]["s4"]), f(pa["九州"]["s4"])) if pok and jpm else "."))
    return out


def _best(pairs, hi=True):
    """(名前, 値) のうち値のある物の最大（hi=False は最小）。無ければ None。"""
    ps = [(k, v) for k, v in pairs if v is not None]
    return (max if hi else min)(ps, key=lambda t: t[1]) if ps else None


def _hm(k):
    return "%d:%02d" % (k // 2, 30 * (k % 2))


def fig_sections(d, lang, figs, ver):
    """作ってある図（SVG の絵）ごとの、題・読み方（lead）・数字の1文（fact）・図（img）・出典（src）。返り: {名前: {...}}。文は決まった型で、数字は入力のまま。
    頁に出すのは一部（e4・e5・e6・j1・j2・j4）で、ほかの図の数字は頁の台本が描く図に在る（その図の「数字の1文」だけ使う）。"""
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
    E1 = E2 = ""
    src_e = ("出典: %s。使った数: 取引結果（速報値）。" % eprx_credit.credit("ja") if J else "Source: %s Figures used: trading results (preliminary)." % eprx_credit.credit("en"))
    src_j = ("出典: JEPX（卸電力市場）。当社集計。" if J else "Source: JEPX (wholesale electricity market), aggregated by ScienceX.")
    def body(lead, fact, name, cap, src):
        img = '<figure class="rp-fig"><img src="%s/%s.svg?v=%s"%s alt="%s" loading="lazy"><figcaption>%s</figcaption></figure>' % (
            base, name, ver, svg_dims(figs[(lang, name)]), esc(cap), esc(cap))
        return {"lead": lead, "fact": fact, "cap": cap, "src": src, "img": img}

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
        lead = ("一次調整力は、周波数の変化を受けてすぐに出力を変える、いちばん速い種類の待機で、蓄電池がよく使われます。左が一次調整力の全体（蓄電池向けの枠の分を含む）、右がそのうちの蓄電池向けの枠です。"
                "棒は日ごとの「申し込み ÷ 買う量」です。売り手の申し込みの量を、送配電会社が買う量で割った数です。濃い青の棒は100%以上の日で、申し込みが買う量と同じか、それより多かった日です。線は日ごとの値段（平均）です。")
        fact = "%sの一次調整力は、送配電会社が買う量100に対して、申し込みが%s%sでした。値段（平均）は%s円%sでした。" % (
            EP, f(er["1-0"]["ratio"], 1, "%"), "（前月の全日は%s）" % f(p10.get("ratio"), 1, "%") if p10 else "", f(er["1-0"]["price"]),
            "（前月は%s円）" % f(p10.get("price")) if p10 else "")
        if many_e:
            fact += "申し込みが買う量の100%%以上の日は、%d日のうち%d日でした。" % (n_all, over("1-0"))
        if off:
            fact += "一次調整力（蓄電池向けの枠）は、買う量100に対して、申し込みが%s、値段（平均）が%s円%s。" % (f(er["1-1"]["ratio"], 1, ""), f(er["1-1"]["price"]),
                                                                   "で、100%%以上の日は%d日でした" % over("1-1") if many_e else "でした")
        cap = "一次調整力の「申し込み ÷ 買う量」（棒）と値段（線）（%s・日ごと。左が一次調整力の全体、右がそのうちの蓄電池向けの枠。濃い青の棒は100%%以上の日）" % EPY
        ttl = "一次調整力の「申し込み ÷ 買う量」と値段（1日から毎日）"
    else:
        lead = ("Primary reserve is the fastest type of standby, responding to frequency changes within seconds, and batteries are widely used for it. The left panel is the whole of primary reserve (including the battery category); the right panel is the battery category within it. "
                "Bars show daily “offers ÷ volume sought”: offers divided by the volume the grid company sets out to buy. Dark blue bars are days at 100% or higher. The line is the daily average price.")
        fact = "For %s, primary reserve had %s offers for every 100 sought%s. The average price was %s yen%s." % (
            EP, f(er["1-0"]["ratio"], 1, "%"), " (last month, all days: %s)" % f(p10.get("ratio"), 1, "%") if p10 else "", f(er["1-0"]["price"]),
            " (last month: %s yen)" % f(p10.get("price")) if p10 else "")
        if many_e:
            fact += " Offers were 100%% or more of the volume sought on %d of %d days." % (over("1-0"), n_all)
        if off:
            fact += " Primary reserve (battery category): %s offers for every 100 sought, average price %s yen%s." % (f(er["1-1"]["ratio"], 1, ""), f(er["1-1"]["price"]),
                                                                                              ", 100%% or higher on %d days" % over("1-1") if many_e else "")
        cap = "Offers ÷ volume sought (bars) and average price (line) for primary reserve (%s, daily; the whole of it on the left, the battery category within it on the right; dark blue bars are days at 100%% or higher)" % EPY
        ttl = "Primary reserve: offers ÷ volume sought, and price, every day from the 1st"
    out.append(("e1", E1 + ttl, body(lead, fact, "e1", cap, src_e)))
    # ---- 図2 商品ごとの値段（日ごと）
    top = {c: _best([(x["date"], (x["rows"].get(c) or {}).get("price")) for x in ed]) for c in ("3-2", "1-0")}
    if J:
        lead = "7つの待機の種類の値段（平均）を、日ごとに並べました。買われた量が多いほど重く数えた平均で、単位は円（1kW・30分あたり）です。太い線は一次調整力と一次調整力（蓄電池向けの枠）と三次調整力②です。"
        fact = ("%sで日ごとの平均がいちばん高かったのは、三次調整力②が%sの%s円、一次調整力が%sの%s円でした。" % (
            EP, dn(top["3-2"][0]), f(top["3-2"][1]), dn(top["1-0"][0]), f(top["1-0"][1]))) if top["3-2"] and top["1-0"] and many_e else ""
        cap, ttl = "需給調整市場の待機の種類ごとの値段（平均・円（1kW・30分あたり）・%s・日ごと）" % EPY, "待機の種類ごとの値段（1日から毎日）"
    else:
        lead = "Average prices for the seven types of standby, by day. The average counts larger bought volumes more heavily; the unit is yen per 1 kW per 30 minutes. Thick lines are primary reserve, primary reserve (battery category) and tertiary reserve 2."
        fact = ("For %s, the highest daily average was %s yen on %s for tertiary reserve 2 and %s yen on %s for primary reserve." % (
            EP, f(top["3-2"][1]), dn(top["3-2"][0]), f(top["1-0"][1]), dn(top["1-0"][0]))) if top["3-2"] and top["1-0"] and many_e else ""
        cap, ttl = "Average price by type of standby in the balancing market (yen per 1 kW per 30 min, %s, daily)" % EPY, "Prices by type of standby, every day from the 1st"
    out.append(("e2", E1 + ttl, body(lead, fact, "e2", cap, src_e)))
    # ---- 図3 商品ごとの応札倍率（日ごと）
    rs = [(pn(r["code"]), r["ratio"]) for r in e["mtd"]["rows"] if r["ratio"] is not None]
    if J:
        lead = ("「申し込み ÷ 買う量」（売り手の申し込みの量を、送配電会社が買う量で割った数）を、待機の種類ごと・日ごとに並べました。破線の100%より上は、申し込みが買う量より多かった日です。"
                "100%未満でも、買われない申し込みはあります。棒や線は、申し込みが増えても、買う量が減っても高くなります。")
        fact = "%sの申し込みは、買う量100に対して、%sでした。" % (EP, "、".join("%sが%s" % (n, f(v, 1, "")) for n, v in rs))
        cap, ttl = "需給調整市場の待機の種類ごとの「申し込み ÷ 買う量」（%s・日ごと。破線は100%%）" % EPY, "待機の種類ごとの「申し込み ÷ 買う量」（1日から毎日）"
    else:
        lead = ("“Offers ÷ volume sought” (offers divided by the volume the grid company sets out to buy), by type of standby and by day. Above the dashed 100% line, more was offered than the grid company sought. Some offers are not bought even below 100%. "
                "The ratio rises when offers grow and also when the volume sought shrinks.")
        fact = "For %s, offers per 100 sought were: %s." % (EP, ", ".join("%s %s" % (n, f(v, 1, "")) for n, v in rs))
        cap, ttl = "Offers ÷ volume sought by type of standby in the balancing market (%s, daily; dashed line = 100%%)" % EPY, "Offers ÷ volume sought by type of standby, every day from the 1st"
    out.append(("e3", E1 + ttl, body(lead, fact, "e3", cap, src_e)))
    # ---- 図4 時間帯（今月ここまで）
    hb = {c: _best(list(enumerate((D.get("hourly") or {}).get(c) or []))) for c in ("1-0", "3-2")}
    if J:
        lead = "今月ここまでの値段（平均）を、1日の時刻ごとに並べました。1時間ごとで、買われた量が多いほど重く数えた平均です。"
        fact = ("%sの値段（平均）がいちばん高い時刻は、一次調整力が%d時台の%s円、三次調整力②が%d時台の%s円でした。" % (
            EP, hb["1-0"][0], f(hb["1-0"][1]), hb["3-2"][0], f(hb["3-2"][1]))) if hb["1-0"] and hb["3-2"] else ""
        cap, ttl = "需給調整市場の時間帯ごとの値段（平均・%s・円（1kW・30分あたり））" % EPY, "1日のどの時間が高いか（今月ここまで）"
    else:
        lead = "Average prices for the month so far, by hour of day. The average counts larger bought volumes more heavily."
        fact = ("For %s, the highest hourly average was %s yen in the %d:00 hour for primary reserve and %s yen in the %d:00 hour for tertiary reserve 2." % (
            EP, f(hb["1-0"][1]), hb["1-0"][0], f(hb["3-2"][1]), hb["3-2"][0])) if hb["1-0"] and hb["3-2"] else ""
        cap, ttl = "Average price by hour of day in the balancing market (%s, yen per 1 kW per 30 min)" % EPY, "Which hours of the day are expensive (month so far)"
    out.append(("e4", E1 + ttl, body(lead, fact, "e4", cap, src_e)))
    # ---- 図5 エリアごとの幅（今月ここまで）
    ba = (D.get("by_area") or {}).get("1-0") or {}
    hi, lo = _best([(a, v.get("avg_price")) for a, v in ba.items()]), _best([(a, v.get("avg_price")) for a, v in ba.items()], False)
    if J:
        lead = ("待機の種類ごとに、発電所や蓄電池のある管区ごとの値段の幅を並べました。細い線は、この期間でいちばん安い申し込みからいちばん高い申し込みまでです。太い帯は、30分ごとの区切り10回のうち8回が入る幅です。"
                "点は、買われた量が多いほど重く数えた平均です。三次調整力②は値段の桁が違うので、目盛りを別にしています。")
        fact = ("%sの一次調整力の値段（平均）を、発電所や蓄電池のある管区ごとに見ると、いちばん高い%sが%s円、いちばん低い%sが%s円でした。" % (EP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))) if hi and lo else ""
        cap, ttl = "需給調整市場の管区ごとの値段の幅と平均（%s・発電所や蓄電池のある管区ごと）" % EPY, "管区ごとの値段の幅（今月ここまで）"
    else:
        lead = ("The range of prices by type of standby and by area where the power plants or batteries are. The thin line runs from the lowest to the highest offer that was bought in the period, "
                "the thick band holds 8 of every 10 30-minute periods, and the dot is the average, which counts larger bought volumes more heavily. Tertiary reserve 2 uses its own scale.")
        fact = ("For %s, the average price for primary reserve was highest in %s (%s yen) and lowest in %s (%s yen)." % (
            EP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))) if hi and lo else ""
        cap, ttl = "Range and average of prices by area in the balancing market (%s, by area where the power plants or batteries are)" % EPY, "Price ranges by area (month so far)"
    out.append(("e5", E1 + ttl, body(lead, fact, "e5", cap, src_e)))
    # ---- 図6 管区×時刻の約定率（今月ここまで）
    if J:
        lead = ("「申し込んだうち、買われた割合」（買われた量 ÷ 申し込んだ量）を、発電所や蓄電池のある管区ごとに、時刻で並べました。100%%に近いほど、出した申し込みがそのまま買われています。"
                "色の帯は9時〜15時です。割合は、30分の区切りごとに、%d日分の量を足してから出しています。" % (D.get("slot_days") or n_all))
        cap, ttl = "需給調整市場の「申し込んだうち、買われた割合」（管区×時刻・%s）" % EPY, "申し込みが買われやすい管区と時間（今月ここまで）"
    else:
        lead = ("The share of offers that were bought (bought ÷ offered), by time of day, for each area where the power plants or batteries are. The closer to 100%%, the more of the offers were bought. "
                "The shaded band is 9:00 to 15:00. For each 30-minute period, the volumes over %d day(s) are added up before the share is worked out." % (D.get("slot_days") or n_all))
        cap, ttl = "Share of offers bought in the balancing market (area where the power plants or batteries are × time of day, %s)" % EPY, "Areas and times where offers are bought more easily (month so far)"
    out.append(("e6", E1 + ttl, body(lead, "", "e6", cap, src_e)))
    # ---- 図7 卸電気の日ごとの平均
    sysd = [(x["date"], x["areas"]["システム"]["avg"]) for x in jd]
    hi, lo = _best(sysd), _best(sysd, False)
    psys = (pa.get("システム") or {}).get("avg")
    if J:
        lead = "卸電力市場（電気そのものを売り買いする市場）の、30分ごとの値段を、日ごとに平均しました。破線が全国の値段（システムプライス）、色の線が北海道・東京・関西・九州です。"
        fact = "%sの全国の値段（システムプライス）の平均は%s円/kWh%sでした。" % (JP, f(ja["システム"]["avg"]), "（前月の全日は%s円）" % f(psys) if psys is not None else "")
        if hi and lo and len(sysd) > 1:
            fact += "日ごとの平均がいちばん高かったのは%sの%s円、いちばん安かったのは%sの%s円でした。" % (dn(hi[0]), f(hi[1]), dn(lo[0]), f(lo[1]))
        cap, ttl = "電気の値段（卸電力市場）の日ごとの平均（円/kWh・%s）" % JPY, "平均の値段（1日から毎日）"
    else:
        lead = "Half-hourly prices on JEPX, the wholesale electricity market (where electricity itself is bought and sold), averaged by day. The dashed line is the national price (system price); coloured lines are Hokkaido, Tokyo, Kansai and Kyushu."
        fact = "For %s, the national price (system price) averaged %s yen/kWh%s." % (JP, f(ja["システム"]["avg"]), " (last month, all days: %s yen)" % f(psys) if psys is not None else "")
        if hi and lo and len(sysd) > 1:
            fact += " The highest daily average was %s yen on %s and the lowest %s yen on %s." % (f(hi[1]), dn(hi[0]), f(lo[1]), dn(lo[0]))
        cap, ttl = "Daily average electricity price on JEPX (yen/kWh, %s)" % JPY, "Average price, every day from the 1st"
    out.append(("j1", E2 + ttl, body(lead, fact, "j1", cap, src_j)))
    # ---- 図8 日ごとの4時間の値差
    big = [(a, sum(1 for x in jd if (x["areas"][a]["s4"] or 0) >= SPREAD_BIG)) for a in FOUR]
    if J:
        lead = "その日の高い4時間の平均から安い4時間の平均を引いた差（4時間の値差）を、日ごとに並べました。差が大きい日ほど、蓄電池が値差で稼げる余地が大きくなります。"
        fact = ("%s（%d日分）のうち、4時間の値差が10円以上の日は、%sでした。" % (JP, len(jd), "、".join("%sが%d日" % (an(a), n) for a, n in big)) if many_j else
                "%sの4時間の値差は、%sでした。" % (JP, "、".join("%sが%s円/kWh" % (an(a), f(ja[a]["s4"])) for a in FOUR)))
        cap, ttl = "電気の日ごとの値差（卸電力市場・その日の高い4時間の平均 − 安い4時間の平均・円/kWh・%s）" % JPY, "値差は毎日ある"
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
        lead = "全国の値段（システムプライス）と9つの管区の平均の値段を、今月ここまで（濃い灰）と前月の全日（薄い灰）で並べました。"
        fact = "%sの平均が9つの管区でいちばん高いのは%sの%s円/kWh、いちばん安いのは%sの%s円/kWhでした。" % (JP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))
        cap, ttl = "電気の値段（卸電力市場）の平均（円/kWh）。濃い灰が%s、薄い灰が%s（全日）" % (JPY, mon_ja(jpm) if jpm else "前月"), "管区ごとの平均の値段（今月ここまでと前月）"
    else:
        lead = "Average prices for the national price (system price) and the 9 areas: this month so far (dark grey) and last month, all days (light grey)."
        fact = "For %s, among the 9 areas the average was highest in %s (%s yen/kWh) and lowest in %s (%s yen/kWh)." % (JP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))
        cap, ttl = "Average JEPX price (yen/kWh). Dark grey is %s; light grey is %s (all days)" % (JPY, mon_en(jpm) if jpm else "last month"), "Average price by area (month so far and last month)"
    out.append(("j3", E2 + ttl, body(lead, fact, "j3", cap, src_j)))
    # ---- 図10 1日の形（今月ここまで）
    cv = list(enumerate((j["mtd"].get("curve") or {}).get("東京") or []))
    hi, lo = _best(cv), _best(cv, False)
    if J:
        lead = "今月ここまでの値段を、1日の時刻ごとに平均しました。安い時間にためて、高い時間に出すのが、蓄電池の値差の使い方です。"
        fact = ("%sの東京では、いちばん安いのは%sからの30分（%s円/kWh）、いちばん高いのは%sからの30分（%s円/kWh）でした。" % (JP, _hm(lo[0]), f(lo[1]), _hm(hi[0]), f(hi[1]))) if hi and lo else ""
        cap, ttl = "電気の値段の1日の山と谷（卸電力市場・%s の平均・円/kWh）" % JPY, "値段は1日のなかでこう動く"
    else:
        lead = "Prices for the month so far, averaged by time of day. A battery uses the gap by charging in cheap hours and discharging in expensive ones."
        fact = ("In Tokyo for %s, the cheapest half hour starts at %s (%s yen/kWh) and the most expensive at %s (%s yen/kWh)." % (JP, _hm(lo[0]), f(lo[1]), _hm(hi[0]), f(hi[1]))) if hi and lo else ""
        cap, ttl = "Daily peaks and troughs of the JEPX price (average for %s, yen/kWh)" % JPY, "How the price moves through the day"
    out.append(("j4", E2 + ttl, body(lead, fact, "j4", cap, src_j)))
    # ---- 図11 エリアごとの値差（今月ここまで）
    sp = [(a, ja[a]["s4"]) for a in AREAS if a != "システム"]
    hi, lo = _best(sp), _best(sp, False)
    if J:
        lead = ("4時間の値差（高い4時間の平均 − 安い4時間の平均）の、今月ここまでの平均を、管区ごとに並べました。安い時間と高い時間の順番、充放電で失う電気、"
                "手数料・税・送電線の使用料（託送料金）は見ていません。収益を示すものではありません。")
        fact = "%sの4時間の値差が9つの管区でいちばん大きいのは%sの%s円/kWh、いちばん小さいのは%sの%s円/kWhでした。" % (JP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))
        cap, ttl = "電気の値差（卸電力市場）: 高い4時間の平均 − 安い4時間の平均（%s・円/kWh・日ごとの差の平均）" % JPY, "値差は1kWh あたりいくらか"
    else:
        lead = ("The 4-hour spread (average of the top 4 hours minus the bottom 4 hours), averaged over the month so far, by area. It ignores the order of cheap and expensive hours, "
                "round-trip losses, fees, taxes and network charges, and is not a revenue figure.")
        fact = "For %s, among the 9 areas the 4-hour spread was largest in %s (%s yen/kWh) and smallest in %s (%s yen/kWh)." % (JP, an(hi[0]), f(hi[1]), an(lo[0]), f(lo[1]))
        cap, ttl = "JEPX spread: average of top 4 hours minus bottom 4 hours (%s, yen/kWh, average of daily spreads)" % JPY, "How large the price gap is per kWh"
    out.append(("j5", E2 + ttl, body(lead, fact, "j5", cap, src_j)))
    assert [x[0] for x in out] == FIG_NAMES
    return {n: dict(x, ttl=ttl) for n, ttl, x in out}


def asof_rows(d, lang):
    """データの時点の行。種類ごとに届いた日が違う日は、先に届いた種類の行を足す。"""
    rows, up = _asof_rows(d, lang), upto(d, lang)
    if up:
        ef = d["eprx"].get("fetched") or d["made_on"]
        rows.insert(3, ["需給調整市場（EPRX）・先に届いた種類", up, "速報値", d_ja(ef)] if lang == "ja" else ["EPRX balancing market, types already in", up, "Preliminary", d_en(ef)])
    return rows


def _asof_rows(d, lang):
    j, e = d["jepx"], d["eprx"]
    J = lang == "ja"
    jf = max((v.get("fetched") or "") for v in (j.get("files") or {"x": {"fetched": d["made_on"]}}).values()) or d["made_on"]
    ef = e.get("fetched") or d["made_on"]
    if J:
        return [["卸電力市場（JEPX）・今月", "%s〜%s（%d日分・電気を届ける日）" % (d_ja(j["mtd"]["from"]), md_ja(j["mtd"]["to"]), j["mtd"]["days"]), "取引結果（確定した値段）", d_ja(jf)],
                ["卸電力市場（JEPX）・前月", "%s（%d日分）" % (mon_ja(j["prev"]["month"]), j["prev"]["days"]) if j.get("prev") else "—", "取引結果（確定した値段）", d_ja(jf)],
                ["需給調整市場（EPRX）・今月", "%s〜%s（%d日分・待機する日）" % (d_ja(e["mtd"]["from"]), md_ja(e["mtd"]["to"]), e["mtd"]["days"]), "速報値", d_ja(ef)],
                ["需給調整市場（EPRX）・前月", "%s（%d日分）" % (mon_ja(e["prev"]["month"]), e["prev"]["days"]) if e.get("prev") else "—", "速報値", d_ja(ef)]]
    return [["JEPX wholesale electricity, this month", "%s to %s (%d days, by the day the electricity is delivered)" % (d_en(j["mtd"]["from"]), md_en(j["mtd"]["to"]), j["mtd"]["days"]), "Trading results (settled)", d_en(jf)],
            ["JEPX wholesale electricity, last month", "%s (%d days)" % (mon_en(j["prev"]["month"]), j["prev"]["days"]) if j.get("prev") else "—", "Trading results (settled)", d_en(jf)],
            ["EPRX balancing market, this month", "%s to %s (%d days, by the day the standby is provided)" % (d_en(e["mtd"]["from"]), md_en(e["mtd"]["to"]), e["mtd"]["days"]), "Preliminary", d_en(ef)],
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
    cr = bmd.crumbs([("ホーム", BASE + "/"), ("市場ノート", BASE + "/research"), ("見通し", BASE + path)] if J else
                    [("Home", BASE + "/en"), ("Market Notes", BASE + "/en/research"), ("Daily Outlook", BASE + path)])
    return "\n".join(bmd.ld(x) for x in (page, ds, cr))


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


# 更新の日時と日の呼び方（2026-12-07 中島「午後でいいけど、何月ナン日のナン時更新とちゃんと分かるようにして」）
#   取得を午後（14:45）へ移すと、15時すぎの頁は「あすの値段（決まった値）」まで持ち、見通しはその次の日から始まる。
#   頁は次の日の朝も読まれるので、「あす」の語は見通しの最初の日が作った日の次の日の時だけ使い、そうでない時は日付で書く。
_TW = {"first": None, "made": None, "mix": False, "own": False}      # mix＝待機の種類ごとに、値段の届いた日が違う日・own＝1つの種類の札や図を作っている間（tw_kind）


def tw_set(d):
    """見通しの最初の日（first）と作った日（made）を、頁を焼く前に1回決める。"""
    first = None
    o = outlook_of(d) if "outlook" in d else None
    if o:
        for c in ("1-0", "4-0", "3-2", "1-1", "2-1", "2-2", "3-1"):
            fc = ((o.get("daily") or {}).get(c) or {}).get("fcst") or []
            if fc and is_day((fc[0] or {}).get("date")):
                first = fc[0]["date"]
                break
    _TW["mix"], _TW["own"] = bool(ahead_of(d)), False
    _TW["first"], _TW["made"] = first, (o or {}).get("made_on")   # 見通しの無い日は first が無い＝「あす」のまま（見通しの無い頁は今までと1文字も同じ）


def tw_is_tom():
    if _TW["mix"]:                                      # 種類ごとに日が違う日は「あす」と言わず、日付で書く（種類の決まらない所は「次の日」）
        return False
    f, m = _TW["first"], _TW["made"]
    return not (is_day(f) and is_day(m)) or f == (datetime.date.fromisoformat(m) + datetime.timedelta(days=1)).isoformat()


def tw_day(lang, cap=False):
    """文と札の中の「あす」: 見通しの最初の日が作った日の次の日なら「あす」、違えば日付（12月9日（水））。"""
    if tw_is_tom():
        return "あす" if lang == "ja" else ("Tomorrow" if cap else "tomorrow")
    if _TW["mix"] and not (_TW["own"] and is_day(_TW["first"])):
        return "次の日" if lang == "ja" else ("The next day" if cap else "the next day")
    return dw(_TW["first"], lang)


def tw_name(lang, cap=False):
    """凡例の名前の「あす」（期間の字＝日付を横に添える所）: 違う日は「1日先」。"""
    if tw_is_tom():
        return "あす" if lang == "ja" else ("Tomorrow" if cap else "tomorrow")
    return "1日先" if lang == "ja" else ("Next day" if cap else "next day")


def anchor_day(d):
    """図の「今日」の線を置く日: 値段の分かっている最後の日（午後の回のあとは、あす）。朝の版は作った日と同じ。"""
    made = (outlook_of(d) or {}).get("made_on") if "outlook" in d and outlook_of(d) else None
    made = made or d.get("_made_on") or d.get("made_on")
    ld = (d.get("eprx") or {}).get("latest_day")
    return max(made, ld) if (is_day(made) and is_day(ld)) else made


def anchor_word(lang):
    """図の破線の名前: 朝の版は「今日」、午後の版（値段があすの分まで在る）は「値段の決まった最後の日」。"""
    if tw_is_tom():
        return "破線＝今日" if lang == "ja" else "dashed line = today"
    return "破線＝値段の決まった最後の日" if lang == "ja" else "dashed line = last day with settled prices"


# 待機の種類ごとに、値段の届いた日が違う日（2026-12-25 中島「直して」＝届いた種類だけ先に翌日分まで出す）
#   束（latest.json）の eprx.latest_day は「7つの種類がそろう日」のまま（種類をまたいで比べる図・週と月の集計・図の版はこの日で動く）。
#   それより先に届いた種類があると、束に eprx.ahead（先の日の値段）と outlook.ahead（その次の日からの見通し）が付く。頁は、選んだ1つの種類の札と図だけを、
#   その種類の最後の日で作る（kview）。鍵の無い日（そろった日）は、ここの関数は渡された物をそのまま返す＝頁は1字も変わらない。
def ahead_of(d):
    """使ってよい eprx.ahead（形がそろい、そろう日より先の日が在る）か None。"""
    e = d.get("eprx") if isinstance(d.get("eprx"), dict) else {}
    A = e.get("ahead")
    if not isinstance(A, dict) or not isinstance(A.get("latest"), dict) or not isinstance(A.get("days"), list) or not is_day(e.get("latest_day")) or not is_day(A.get("to")):
        return None
    ok = all(is_day(A["latest"].get(c)) and e["latest_day"] <= A["latest"][c] <= A["to"] for c in OCODES) and all(isinstance(x, dict) and is_day(x.get("date")) for x in A["days"])
    return A if ok and A["to"] > e["latest_day"] else None


def drop_ahead(d):
    """先に届いた種類の分を外した写し（頁に入れられなかった時の逃げ道＝全部の種類がそろった日までの頁）。"""
    o = d.get("outlook")
    return dict(d, eprx={k: v for k, v in d["eprx"].items() if k != "ahead"}, outlook={k: v for k, v in o.items() if k != "ahead"} if isinstance(o, dict) else o) if "outlook" in d else \
        dict(d, eprx={k: v for k, v in d["eprx"].items() if k != "ahead"})


def code_day(d, c):
    """その待機の種類の、値段の届いている最後の日。"""
    return (ahead_of(d) or {}).get("latest", {}).get(c) or d["eprx"]["latest_day"]


def late_codes(d):
    """いちばん先の日まで届いていない種類（決まった順）。そろった日は []。"""
    A = ahead_of(d)
    return [c for c in SIMPLE_ORDER if A and A["latest"][c] < A["to"]]


def kview(d, L, c):
    """1つの待機の種類から見た (d, L): 先に届いた種類は、最後の日・日ごとの値段・見通しを、その種類の分に差し替えた浅い写し。そろった日と遅れた種類は、渡された物のまま。"""
    A = ahead_of(d)
    if not A or d.get("_kind") or A["latest"][c] <= d["eprx"]["latest_day"]:
        return d, L
    e, ld = d["eprx"], A["latest"][c]
    rows = [(x["date"], next((r for r in x.get("rows") or [] if isinstance(r, dict) and r.get("code") == c), None)) for x in A["days"]]
    rows = [(x, r) for x, r in rows if r and e["latest_day"] < x <= ld]
    e2 = dict(e, latest_day=ld, daily=list(e.get("daily") or []) + [{"date": x, "rows": {c: {k: r.get(k) for k in ("ratio", "award", "price")}}} for x, r in rows])
    if rows and rows[-1][0] == ld:
        e2["day"] = {"date": ld, "rows": [rows[-1][1]]}
    d2 = dict(d, eprx=e2, _kind=c, _base=d)              # _base＝元の束（値段の訳 why_of は、7つの種類がそろう日で書いてある物をそのまま使う＝文に日付が入っている）
    o = d.get("outlook")
    if not isinstance(o, dict) or not L:
        return d2, L
    x = (o.get("ahead") or {}).get(c) if isinstance(o.get("ahead"), dict) else None
    fc = dig(x, "daily", "fcst") if isinstance(x, dict) else None
    if isinstance(fc, list) and len(fc) == 7 and dig(x, "daily", "recent") and x.get("last") == ld and isinstance(fc[0], dict) and (fc[0].get("date") or "") > ld and isinstance(x.get("show"), dict):
        d2["outlook"] = dict(o, daily=dict(o.get("daily") or {}, **{c: x["daily"]}))
        L2 = dict(L, weeks=x.get("weeks") or [], national=dict(L.get("national") or {}, **{c: x.get("national") or {}}), area=dict(L.get("area") or {}, **{c: x.get("area") or {}}),
                  show=dict(L.get("show") or {}, **{c: x["show"]}), area_adj=dict(L.get("area_adj") or {}, **{c: x.get("area_adj") or {}}))
        return d2, L2
    # その次の日からの見通しが無い日: もう決まった日の見通しを出さない（実際の値段だけ）
    od = (o.get("daily") or {}).get(c) or {}
    d2["outlook"] = dict(o, daily=dict(o.get("daily") or {}, **{c: dict(od, recent=list(od.get("recent") or []) + [{"date": q, "price": r.get("price")} for q, r in rows])}))
    return d2, dict(L, show=dict(L.get("show") or {}, **{c: {}}), notyet=c)


@contextlib.contextmanager
def tw_kind(d, L, c):
    """この間だけ、「次の日」の日付を待機の種類 c の物にする（種類ごとに日が違う日だけ。そろった日は何もしない）。d・L は kview の返り。"""
    if not _TW["mix"]:
        yield
        return
    old = dict(_TW)
    try:
        f = dig(outlook_of(d) or {}, "daily", c, "fcst") if (L and L.get("notyet") != c) else None
        _TW["first"], _TW["own"] = (f[0].get("date") if isinstance(f, list) and f and isinstance(f[0], dict) and is_day(f[0].get("date")) else None), True
        yield
    finally:
        _TW.update(old)


def kinds_ja(cs):
    return "・".join(PROD_JA.get(c, c) for c in cs)


def kinds_en(cs, cap=False):
    t = [(PROD_EN.get(c, c)[:1].lower() + PROD_EN.get(c, c)[1:]) for c in cs]
    t = t[0] if len(t) == 1 else (", ".join(t[:-1]) + " and " + t[-1]) if t else ""
    return t[:1].upper() + t[1:] if cap else t


def late_groups(d):
    """遅れている種類を、届いている日ごとにまとめる: [(日, [種類])]（新しい日から）。"""
    g = {}
    for c in late_codes(d):
        g.setdefault(code_day(d, c), []).append(c)
    return sorted(g.items(), reverse=True)


def upto(d, lang):
    """「12月26日の分まで（複合商品は12月25日まで）」。そろった日は None（今までの字を使う）。"""
    A = ahead_of(d)
    if not A:
        return None
    lg = late_groups(d)
    if lang == "ja":
        return "%sの分まで%s" % (md_ja(A["to"]), ("（%s）" % "、".join("%sは%sまで" % (kinds_ja(cs), md_ja(x)) for x, cs in lg)) if lg else "")
    return "up to %s%s" % (md_en(A["to"]), (" (%s)" % "; ".join("%s up to %s" % (kinds_en(cs), md_en(x)) for x, cs in lg)) if lg else "")


def late_note(d, c, lang):
    """遅れている種類を選んだ時だけ出す1行。先に届いた種類と、そろった日は ""。"""
    A = ahead_of(d)
    if not A or c not in late_codes(d):
        return ""
    f = (datetime.date.fromisoformat(code_day(d, c)) + datetime.timedelta(days=1)).isoformat()
    if lang == "ja":
        return "%sの%sの分は、まだ取引所から届いていません。届きしだい（ふだんは翌朝）出します。" % (PROD_JA.get(c, c), md_ja(f) if f == A["to"] else "%s〜%s" % (md_ja(f), md_ja(A["to"])))
    return "The exchange has not yet sent the %s figures for %s. We will add them as soon as they arrive (usually the next morning)." % (kinds_en([c]), md_en(f) if f == A["to"] else "%s–%s" % (md_en(f), md_en(A["to"])))


def fetch_mode(d):
    return ((d.get("fetch") or {}).get("mode")) or "am"


def upd_html(d, lang, short=False):
    """頁の頭の「◯月◯日（◯）◯:◯◯ 更新」と、いつ新しくなるかの1文。作った時刻が読めなければ ""。"""
    J = lang == "ja"
    try:
        t = datetime.datetime.fromisoformat(d.get("generated_at"))
    except (TypeError, ValueError):
        return ""
    when = ("%s%d:%02d" if J else "%s, %d:%02d") % (dw(t.date().isoformat(), lang), t.hour, t.minute)
    if fetch_mode(d) == "pm":
        how = ("毎日15時すぎに、次の日の決まった値段を足します。朝7時ごろにも、天気や発電所の停止を取り直して見通しを作り直します。" if J else
               "Every day after 15:00 JST we add the next day's settled prices; around 7:00 JST we also re-fetch weather and plant outages and rebuild the outlook.")
    else:
        how = ("毎朝7時ごろに、公表データを取り直して作り直します。" if J else "Rebuilt every morning around 7:00 JST from re-fetched published data.")
    if short and fetch_mode(d) == "pm":                 # 頭を1段にする頁（ひと目で見る段がある頁）は短く
        how = ("毎日15時すぎに次の日の値段を足し、朝7時ごろに見通しを作り直します。" if J else
               "Next-day prices added after 15:00 JST; outlook rebuilt around 7:00 JST.")
    tm = '<time datetime="%s">%s</time>' % (esc(t.isoformat(timespec="minutes")), esc(when if J else when + " JST"))
    return '  <p class="fl-upd"><b>%s</b><span>%s</span></p>\n' % ((tm + " 更新") if J else "Updated " + tm, esc(how))


def fetch_chip(d, lang):
    """頭の札: 値段を取引所から取った日時（取得の記録が無ければ今までの「◯月◯日の朝」）。"""
    J = lang == "ja"
    at = (d.get("fetch") or {}).get("eprx_at")
    try:
        t = datetime.datetime.fromisoformat(at)
        w = "%s %d:%02d" % (md_ja(t.date().isoformat()) if J else md_en(t.date().isoformat()), t.hour, t.minute)
        return ("<small>値段の取得</small> %s" % esc(w)) if J else "<small>Prices fetched</small> %s JST" % esc(w)
    except (TypeError, ValueError):
        return ("<small>公表データの取り直し</small> %sの朝" % esc(md_ja(d["made_on"]))) if J else "<small>Data re-fetched</small> on the morning of %s" % esc(md_en(d["made_on"]))


def clean_ok(*texts):
    """1行の文字が公開してはいけない語に当たらないか（当たる行は出さない＝頁ごと止めない）。"""
    return not any(re.search(rx, t or "") for t in texts for rx, _ in brp.FORBIDDEN)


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
        if k in ("eprx", "need"):   # 取引所（EPRX）のデータは、取引所が示した決まった字で（scripts/eprx_credit.py）
            name = eprx_credit.credit(lang, "" if k == "eprx" else "調整力必要量") + (("（取引結果の速報値）" if lang == "ja" else " (trading results, preliminary)") if k == "eprx" else "")
        if name:
            items.append('<a href="%s" rel="noopener">%s</a>' % (esc(s["url"].replace("information/requirement.php", "information/requirements_table.php")), esc(name)))   # 束の出典の住所が古い時（404）の直し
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
             "1-1": ("一次調整力のうち、専用の通信線なしで出せる分（蓄電池向けの枠）", "the battery category: the part of primary reserve offered without a dedicated line"),
             "4-0": ("一次調整力から三次調整力①までを、まとめて1つの申し込みで出す種類", "one offer covering primary to tertiary reserve 1"),
             "2-1": ("5分以内に応える力（周波数に合わせて）", "responds within 5 minutes, following frequency"),
             "2-2": ("5分以内に応える力（指令に合わせて）", "responds within 5 minutes, following dispatch"),
             "3-1": ("15分以内に応える力", "responds within 15 minutes"),
             "3-2": ("60分以内に応える力（太陽光などの読み違いを埋める）", "responds within 60 minutes, covering solar and other forecast errors")}
# 選ぶボタンの2行目（PROD_HINT を短くした字）
PROD_TAG = {"1-0": ("10秒以内", "within 10 s"), "1-1": ("専用線なしの分", "no private line"), "4-0": ("まとめて1つ", "one joint offer"),
            "2-1": ("5分・周波数", "5 min, frequency"), "2-2": ("5分・指令", "5 min, dispatch"), "3-1": ("15分以内", "within 15 min"), "3-2": ("60分以内", "within 60 min")}
SCSS = """
#outlook,#schedule,#accuracy,#drivers{scroll-margin-top:96px}   /* 印（#outlook など）に着いた時に、上の帯が見出しを隠さない（蓄電所マーケットのエリアのページから ?area=<slug>#outlook で来る） */
#outlook h3,#schedule h3{font-size:1.05rem;color:var(--navy);margin:22px 0 8px}
.fl-lead{font-size:clamp(1.02rem,2.4vw,1.15rem);line-height:1.8;color:var(--navy);font-weight:600;margin:6px 0 12px}
.fl-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin:8px 0}
.fl-card{background:#fff;border:1px solid var(--border);border-top:4px solid #1F2A48;border-radius:12px;padding:10px 12px}
.fl-card .n{font-size:.86rem;font-weight:800;color:var(--navy);margin-bottom:4px}
.fl-card .r{font-size:.84rem;color:var(--text-2);line-height:1.6}
.fl-card .r b{font-size:1.12rem;color:var(--navy);font-variant-numeric:tabular-nums}
.fl-card .q{font-size:.78rem;color:var(--text-3);margin-top:2px}
.fl-card svg{display:block;width:100%;height:auto;margin-top:6px}
.fl-wide{margin:8px 0;overflow-x:auto}
.fl-wide svg{display:block;width:100%;min-width:520px;height:auto;background:#fff;border:1px solid var(--border);border-radius:8px}
.fl-act svg{width:100%;height:auto;background:#fff;border:1px solid var(--border);border-radius:8px}
.fl-sl{margin:6px 0 10px;padding-left:0;list-style:none;font-size:.9rem;line-height:1.7}
.fl-sl b{display:inline-block;min-width:1.4em;color:var(--navy)}
.fl-ten{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:14px 0 4px;font-size:.92rem;color:var(--navy);font-weight:700}
.fl-ten svg{width:224px;height:22px}
.fl-trk{margin:2px 0 10px;font-size:.92rem;color:var(--navy)}
.fl-tip{position:fixed;z-index:50;max-width:min(330px,calc(100vw - 16px));padding:6px 9px;border-radius:8px;background:#1B2A4A;color:#fff;font-size:.8rem;line-height:1.5;pointer-events:none;box-shadow:0 4px 14px rgba(0,0,0,.18);white-space:pre-line}
.fl-tl{list-style:none;margin:6px 0;padding:0;border-left:3px solid #D2DCF2}
.fl-tl li{position:relative;margin:0 0 8px;padding:2px 0 2px 16px;line-height:1.6}
.fl-tl li:before{content:"";position:absolute;left:-7px;top:9px;width:11px;height:11px;border-radius:6px;background:#5C6B8A}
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
.fl-js .fl-ad{border:0;padding:0;background:none}
.fl-js .fl-ad>summary{display:none}
"""   # 見通しの段がある日だけ足す（無い日は前と同じ頁）
AREA_JS = r"""
(function(){
  var box=document.getElementById('fl-area-data'); if(!box) return;
  var D; try{D=JSON.parse(box.textContent);}catch(e){return;}
  document.documentElement.classList.add('fl-js');
  var NS='http://www.w3.org/2000/svg', JA=D.lang==='ja';
  // 見せる管区と待機の種類は、頁の住所（?area=・?code=）だけで決め、ブラウザには覚えさせない。記事・メールのリンクから来た人が、
  // 前に押した別の種類の図を見て取り違えないように（2026-12-03 中島「誤解しないように」）。押した物は住所に書く＝読み直し・戻る・住所の共有では同じ図が出る
  try{localStorage.removeItem('scix-flash-area');localStorage.removeItem('scix-flash-code');}catch(e){}
  function qp(n){try{return new URLSearchParams(location.search).get(n);}catch(e){return null;}}
  function setq(n,v,def){try{var u=new URL(location.href);if(v===def)u.searchParams.delete(n);else u.searchParams.set(n,v);history.replaceState(null,'',u.toString());}catch(e){}}
  var DEFC=D.hm?(D.hm['1-0']?'1-0':D.codes.filter(function(c){return D.hm[c];})[0]):null;
  var cur={area:'all',code:null};
  // 色（1つの色は1つの意味・2026-12-25）: 待機の種類は市場の色（c＝線と塗り・m＝白い地に置く字と細い線）。実際＝塗り・見通し＝同じ色の薄い塗りと点線の縁と白抜きの点。
  // 全国・前の日に出した見通し＝灰。電気の値段（卸電力市場）＝濃い灰。申し込まれた量＝薄い青灰
  var PC={'1':['#257de0','#14599F'],'2':['#f47230','#A8430C'],'3-1':['#6a4ce2','#4A2FB5'],'3-2':['#f2a600','#6B4400'],'4':['#00b894','#00695A']},JC='#4a4a4a',URI='#B4BECF',KON='#1F2A48',OLD='#6E7683';
  function pc(c){var q=PC[c]||PC[String(c).charAt(0)]||[KON,KON];return {c:q[0],m:q[1]};}
  function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a){e.setAttribute(k,a[k]);}if(p)p.appendChild(e);return e;}
  function tx(p,x,y,s,o){var t=el('text',{x:x,y:y,'font-size':(o&&o.fs)||11,fill:(o&&o.fill)||'#222B3A','text-anchor':(o&&o.a)||'start','font-weight':(o&&o.fw)||400},p);t.textContent=s;return t;}
  function md(s){var m=+s.slice(5,7),d=+s.slice(8,10);return JA?(m+'/'+d):(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m-1]+' '+d);}
  function addDays(s,k){var t=new Date(s+'T00:00:00Z');t.setUTCDate(t.getUTCDate()+k);return t.toISOString().slice(0,10);}
  function dnum(s){return Date.parse(s+'T00:00:00Z')/864e5;}
  function f2(v){return (Math.round(v*100)/100).toFixed(2);}
  function yen(v){return JA?(f2(v)+'円'):(f2(v)+' yen');}
  function rng(v){return JA?('（'+f2(v[1])+'〜'+f2(v[2])+'）'):(' ('+f2(v[1])+'–'+f2(v[2])+')');}
  function svgBox(W,H,label){return el('svg',{viewBox:'0 0 '+W+' '+H,'class':'fl-svg',role:'img','aria-label':label},null);}
  function nice(top){var st=[0.1,0.2,0.25,0.5,1,2,2.5,5,10,20,25,50,100,200,250,500,1000,2000,2500,5000].filter(function(s){return top/s<=5;})[0]||10000;return [Math.ceil(top/st)*st,st];}
  function grid(svg,L,R,T,B,W,H,top,st,fmt,fs){for(var g=0;g<=top+1e-9;g+=st){var y=T+(H-T-B)*(1-g/top);el('line',{x1:L,x2:W-R,y1:y,y2:y,stroke:'#E6E8EC','stroke-width':0.7},svg);tx(svg,L-5,y+4,fmt?fmt(g):(Math.round(g*100)/100).toString(),{fs:fs||11,a:'end'});}}
  function tip(e,s){e.setAttribute('data-tip',s);var t=el('title',{},e);t.textContent=s;return e;}
  function all(sel,fn){Array.prototype.forEach.call(document.querySelectorAll(sel),fn);}
  // 小さな札（マウスを置いた時・押した時）
  var tipEl=document.createElement('div');tipEl.className='fl-tip';tipEl.hidden=true;document.body.appendChild(tipEl);
  function showTip(ev){var t=ev.target.closest&&ev.target.closest('[data-tip]');if(!t){tipEl.hidden=true;return;}var tt=t.querySelector('title');tipEl.textContent=t.getAttribute('data-tip')||(tt?tt.textContent:'');tipEl.hidden=false;
    var x=(ev.clientX||0)+12,y=(ev.clientY||0)+12,hh=tipEl.offsetHeight;if(y+hh>window.innerHeight-8)y=Math.max(4,(ev.clientY||0)-12-hh);   // 下にはみ出す時は、押した所の上に出す
    tipEl.style.left=Math.max(4,Math.min(x,window.innerWidth-tipEl.offsetWidth-8))+'px';tipEl.style.top=y+'px';}
  document.addEventListener('mouseover',showTip);document.addEventListener('click',showTip);window.addEventListener('scroll',function(){if(Date.now()-(showTip.keep||0)<600)return;tipEl.hidden=true;},{passive:true});
  // 押した物が、押した後も画面の同じ高さにあるようにする（管区・商品を替えると上の段の文の長さが替わるので、ページの位置だけ戻すと、押した所が指の下から動く）。
  // その間だけ、ブラウザ自身の位置合わせ（overflow-anchor）を止めて、台本だけで合わせる（両方が働くと打ち消し合うか二重に動く。自動の位置合わせがないブラウザでも同じに動く）
  // 合わせる時のページの送りは一瞬で（ページの見た目の決まりは html{scroll-behavior:smooth}。滑らせると、押した物がいったん動いてから戻って見える）
  function keepAt(a,fn){var de=document.documentElement,y=window.scrollY,r0=null;try{r0=a.getBoundingClientRect().top;}catch(e){}
    function jump(f){var sb=de.style.scrollBehavior;de.style.scrollBehavior='auto';try{f();}catch(e){}de.style.scrollBehavior=sb;}
    try{de.style.overflowAnchor='none';}catch(e){}fn();
    try{var r1=a.getBoundingClientRect().top;if(r0!=null&&isFinite(r1)&&(r1||a.getClientRects().length)){if(Math.abs(r1-r0)>0.5){showTip.keep=Date.now();jump(function(){window.scrollBy(0,r1-r0);});}}
      else jump(function(){window.scrollTo(0,y);});}catch(e){jump(function(){window.scrollTo(0,y);});}
    setTimeout(function(){try{de.style.overflowAnchor='';}catch(e){}},150);}
  // (a) 商品ごとに、9管区を並べる（押さなくても全部の商品が見える・2026-11-30 中島「クリック多すぎて面倒。みんな管区を比較したい」）: 1枚＝1商品。横に9管区（北海道→九州の決まった順）。
  //     上の段＝値段: 薄い棒＝直近7日の平均（実際）・紺の横線＝最新の1日・金の点と薄い帯＝これから1週間の見通しと幅・細い縦の線と小さい点＝あすの見通しと幅・点線＝全国（直近7日の平均）。
  //     下の段＝売りの札÷買う量（濃い＝通った分・点線＝1倍・0〜5倍）。縦の目盛りは商品ごと（0から・途中で切らない）。管区を押すと、その商品と管区が選ばれる（くわしい中身は下の段）
  function nice2(mx){var st=[0.1,0.2,0.25,0.5,1,2,2.5,5,10,20,25,50,100,200,250,500,1000,2000,2500,5000].filter(function(s){return mx/s<=7;})[0]||10000;return [Math.ceil(mx/st-1e-9)*st,st];}
  function cmpTip(c,k){var x=(D.hm[c]||{})[k]||{},w=((D.wq||{})[c]||{})[k],L=D.cmpL||{},b=[];   // 札の字は1項目1行（.fl-tip は改行をそのまま出す）
    if(x.a7!=null)b.push(L.a7+' '+yen(x.a7));if(x.y!=null)b.push(L.y+' '+yen(x.y));
    if(x.t)b.push(L.t+' '+yen(x.t[0])+rng(x.t));if(x.w)b.push(L.w+' '+yen(x.w[0])+rng(x.w));if(!x.t&&!x.w)b.push(L.none);
    if(w&&w.l)b.push(L.q+' '+w.l+(w.p?(JA?'（申し込みのうち、買われたのは'+w.p+'%）':' ('+w.p+'% of offers bought)'):''));else if(w&&w.z)b.push(L.z);
    return D.full[k]+' '+D.names[c]+'\n'+b.join('\n');}
  function cmp(){
    var host=document.querySelector('.fl-cmp');if(!host||!D.hm)return;var keep=host.querySelector('.fl-cpn');host.innerHTML='';var CL=D.cmpL||{};
    // 箱を全部置いてから幅を1回だけ読み、字の幅は画面の外で測る（1枚ごとに読むと、頁ぜんぶの配置を20回計算し直す＝スマホで3秒止まる・2026-12-26）
    var ps=D.codes.filter(function(c){return D.hm[c];}).map(function(c){var p=document.createElement('div');p.className='fl-cp'+(c===cur.code?' on':'');p.setAttribute('data-code',c);host.appendChild(p);return p;});
    var pw=ps.map(function(p){return p.clientWidth;}),mc=null;try{mc=document.createElement('canvas').getContext('2d');mc.fam=getComputedStyle(host).fontFamily;}catch(e){}
    function tlen(s,fs,fw){if(!mc)return s.length*fs;mc.font=fw+' '+fs+'px '+mc.fam;return mc.measureText(s).width;}
    ps.forEach(function(p,pi){var c=p.getAttribute('data-code');
      var K=pc(c),Q=(D.wq||{})[c],QM=D.qmax||5,W=Math.max(280,Math.min(640,Math.round(pw[pi]||340))),n=D.slugs.length,Lm=30,R=8,T=34,PH=150,RS=Q?60:0,y0=T+PH,yb=y0+62+RS,H=Q?yb+18:y0+44,cw=(W-Lm-R)/n,nar=cw<44;
      var vals=[],nat=D.hm[c].all||{},anyO=false,anyT=false;D.slugs.forEach(function(k){var x=D.hm[c][k]||{};if(x.a7!=null)vals.push(x.a7);if(x.y!=null)vals.push(x.y);if(x.t){vals.push(x.t[0],x.t[2]);anyO=anyT=true;}if(x.w){vals.push(x.w[0],x.w[2]);anyO=true;}});
      if(nat.a7!=null)vals.push(nat.a7);
      var svg=svgBox(W,H,D.names[c]+(JA?'・9管区の実際と見通し':': actual and outlook in 9 areas'));p.appendChild(svg);
      // 頭: 左に商品の名前、右に全国（点線の見本と、直近7日の平均）。名前が長い時は字を小さくして入れる
      var nw=0;if(nat.a7!=null){var nl=tx(svg,W-R,20,(JA?'全国 ':'Japan ')+yen(nat.a7),{fs:10.5,a:'end',fw:700,fill:'#3D4658'});nw=tlen(nl.textContent,10.5,700);
        el('line',{x1:W-R-nw-22,x2:W-R-nw-5,y1:16.5,y2:16.5,stroke:'#222B3A','stroke-dasharray':'4 3','stroke-width':1.2},svg);nw+=30;}
      var tt=tx(svg,8,20,D.names[c],{fs:14,fw:800,fill:KON}),room=W-R-8-nw;var tl=tlen(D.names[c],14,800);if(tl>room){if(14*room/tl>=11)tt.setAttribute('font-size',(14*room/tl).toFixed(1));else{tt.textContent=D.sn[c];tt.setAttribute('font-size',12.5);}}
      if(!vals.length){tx(svg,W/2,T+PH/2,JA?'数字がありません':'No data',{fs:11,a:'middle',fill:'#8A94A8'});return;}
      var nt=nice2(Math.max.apply(null,vals)||1),top=nt[0];
      function Y(v){return T+PH*(1-Math.min(v,top)/top);}
      grid(svg,Lm,R,T,H-y0,W,H,top,nt[1],null,10);
      if(!anyO)tx(svg,W-R-2,T+11,CL.nop,{fs:10,a:'end',fill:'#8A94A8'});
      tx(svg,Lm-4,y0+25,CL.r7,{fs:9,a:'end',fill:'#3D4658'});if(anyT)tx(svg,Lm-4,y0+37,CL.rt,{fs:9,a:'end',fill:K.m});
      if(Q){el('line',{x1:Lm,x2:W-R,y1:yb,y2:yb,stroke:'#C9CDD3','stroke-width':0.8},svg);tx(svg,Lm,y0+52,CL.qh,{fs:10.5,fw:600,fill:'#555E6E'});}
      D.slugs.forEach(function(k,i){var x=D.hm[c][k]||{},cx=Lm+cw*(i+0.5),g=el('g',{'class':'fl-ca'+(k===cur.area?' on':''),'data-area':k,'data-code':c,tabindex:0,role:'button'},svg);
        el('rect',{x:cx-cw/2+1,y:T-4,width:cw-2,height:H-T+2,rx:4,fill:KON,'fill-opacity':0,'class':'fl-cah'},g);
        // 左から、過ぎた7日（棒と、最新の1日の横線）→ あす（小さい点と細い線）→ これから1週間（点と帯）
        var bw=Math.min(18,cw*0.30),bx=cx-cw*0.44,ot=cx+cw*0.06,ow=cx+cw*0.30,hb=nar?3.5:4.5,hc=nar?2.5:3;
        if(x.a7!=null)el('rect',{x:bx,y:Y(x.a7),width:bw,height:Math.max(0.8,y0-Y(x.a7)),fill:K.c,'fill-opacity':0.62,rx:1.5,'class':'fl-cb'},g);
        if(x.y!=null){if(x.a7!=null&&x.y>x.a7)el('line',{x1:bx+bw/2,x2:bx+bw/2,y1:Y(x.a7),y2:Y(x.y),stroke:K.m,'stroke-width':1.1,'class':'fl-cyc'},g);
          el('line',{x1:bx-2,x2:bx+bw+2,y1:Y(x.y),y2:Y(x.y),stroke:K.m,'stroke-width':2.2,'class':'fl-cy'},g);}
        if(x.t){el('line',{x1:ot,x2:ot,y1:Y(x.t[2]),y2:Y(x.t[1]),stroke:K.m,'stroke-width':1.5,'class':'fl-ct'},g);
          [1,2].forEach(function(q){el('line',{x1:ot-hc,x2:ot+hc,y1:Y(x.t[q]),y2:Y(x.t[q]),stroke:K.m,'stroke-width':1.3},g);});
          el('circle',{cx:ot,cy:Y(x.t[0]),r:nar?2.4:2.8,fill:'#fff',stroke:K.m,'stroke-width':1.3,'class':'fl-ctm'},g);}
        if(x.w){el('rect',{x:ow-hb,y:Y(x.w[2]),width:hb*2,height:Math.max(1,Y(x.w[1])-Y(x.w[2])),fill:K.c,'fill-opacity':0.2,stroke:K.c,'stroke-width':0.8,'stroke-dasharray':'2 1.5',rx:2,'class':'fl-cwb'},g);
          el('circle',{cx:ow,cy:Y(x.w[0]),r:nar?3.2:3.8,fill:'#fff',stroke:K.c,'stroke-width':1.8,'class':'fl-cwm'},g);}
        tx(g,cx,y0+13,(JA||cw>=50)?D.full[k]:D.short[k],{fs:nar?10:(JA?11:10.5),a:'middle',fw:600,fill:'#3D4658'});
        if(x.a7!=null)tx(g,cx,y0+25,f2(x.a7),{fs:nar?9.5:10.5,a:'middle',fw:700,fill:'#222B3A'}).setAttribute('class','fl-cv7');
        if(x.t)tx(g,cx,y0+37,f2(x.t[0]),{fs:nar?9.5:10.5,a:'middle',fw:700,fill:K.m}).setAttribute('class','fl-cvt');
        var w=Q?Q[k]:null;
        if(w&&w.r!=null){var hh=RS*Math.min(w.r,QM)/QM,ya=hh*Math.max(0,Math.min(1,w.a||0)),rw=Math.min(18,cw*0.42);
          el('rect',{x:cx-rw/2,y:yb-hh,width:rw,height:Math.max(0.8,hh),fill:URI,'class':'fl-cq'},g);
          if(ya>0)el('rect',{x:cx-rw/2,y:yb-ya,width:rw,height:Math.max(0.8,ya),fill:K.c,'class':'fl-cqa'},g);
          if(w.r>QM)el('path',{d:'M'+(cx-4)+' '+(yb-RS)+'L'+cx+' '+(yb-RS-6)+'L'+(cx+4)+' '+(yb-RS)+'Z',fill:'#7D8596','class':'fl-cqo'},g);
          tx(g,cx,yb+12,nar?w.s:w.l,{fs:9.5,a:'middle',fw:600,fill:'#3D4658'}).setAttribute('class','fl-cvq');}
        else if(w&&w.z)tx(g,cx,yb+12,'—',{fs:10,a:'middle',fw:700,fill:'#8A94A8'}).setAttribute('class','fl-cvz');
        tip(g,cmpTip(c,k));});
      if(nat.a7!=null)el('line',{x1:Lm,x2:W-R,y1:Y(nat.a7),y2:Y(nat.a7),stroke:'#222B3A','stroke-dasharray':'4 3','stroke-width':1,'pointer-events':'none','class':'fl-cnl'},svg);
      if(Q){var y1=yb-RS/QM;el('line',{x1:Lm,x2:W-R,y1:y1,y2:y1,stroke:'#222B3A','stroke-dasharray':'3 3','stroke-width':0.8,'pointer-events':'none','class':'fl-cq1'},svg);tx(svg,Lm-4,y1+3.5,JA?'1倍':'1×',{fs:9.5,a:'end',fill:'#6B7280'});}
    });
    if(keep)host.appendChild(keep);cmp.w=host.clientWidth;
  }
  function cmpSel(){all('.fl-cmp .fl-ca',function(e){if(e.getAttribute('data-area')===cur.area)e.classList.add('on');else e.classList.remove('on');});
    all('.fl-cmp .fl-cp',function(e){if(e.getAttribute('data-code')===cur.code)e.classList.add('on');else e.classList.remove('on');});}
  function cmpPick(ev){var t=ev.target.closest&&ev.target.closest('.fl-ca');if(!t)return;if(ev.type==='keydown'){if(ev.key!=='Enter'&&ev.key!==' ')return;ev.preventDefault();}
    keepAt(t,function(){setCode(t.getAttribute('data-code'),true);setArea(t.getAttribute('data-area'),true);});}
  // (b) 選んだ商品の、管区ごとの推移と見通し: 9管区の小さな図（縦の目盛りは共通）。実際の線・全国の線（灰色＝比べる相手）・前の日の時点の見通し・破線＝今日・これからの幅
  //     全国そのものの図は「全国の流れ」に1回だけ（同じ図を2回出さない）。10枚目の箱は、そこへの案内
  function small(){
    var host=document.querySelector('.fl-sm:not(.fl-jsm)');if(!host||!D.areas)return;host.innerHTML='';var c=cur.code,K=pc(c),keys=D.slugs,N=(D.areas.all||{})[c]||{};
    var vals=[],his=[],mw=0;keys.forEach(function(k){var S=(D.areas[k]||{})[c];if(!S)return;(S.h||[]).forEach(function(v){if(v!=null)vals.push(v);});
      (S.w||[]).forEach(function(w){vals.push(w[0],w[1]);his.push(w[2]);});mw=Math.max(mw,(S.w||[]).length);if(S.t){vals.push(S.t[0],S.t[1]);his.push(S.t[2]);}});
    (N.h||[]).forEach(function(v){if(v!=null)vals.push(v);});
    if(!vals.length)return;var base=Math.max.apply(null,vals),hmax=his.length?Math.max.apply(null,his):0,nt=nice(Math.max(base*1.08,Math.min(hmax*1.03,base*1.25))||1),top=nt[0],F=mw?7*mw:4;
    var t1=dnum(D.anchor||D.today),t0=t1-27,n=28+F,W=200,H=150,L=30,R=6,T=24,B=20,cw=(W-L-R)/n,fo=28;
    function X(j){return L+(j+0.5)*cw;} function Y(v){return T+(H-T-B)*(1-Math.min(v,top)/top);}
    function line(arr,d0){var o=d0?dnum(d0)-t0:0,d='',pen=false;(arr||[]).forEach(function(v,i){var j=o+i;if(v==null||j<0||j>=fo){pen=false;return;}d+=(pen?'L':'M')+X(j).toFixed(1)+' '+Y(v).toFixed(1);pen=true;});return d;}
    keys.forEach(function(k){var S=(D.areas[k]||{})[c]||{},on=(k===cur.area),btn=document.createElement('button');btn.type='button';btn.className='fl-smp';btn.setAttribute('data-area',k);btn.setAttribute('aria-pressed',on?'true':'false');
      var svg=svgBox(W,H,D.full[k]+' '+D.names[c]);tx(svg,6,16,D.full[k],{fs:13,fw:800,fill:KON});
      grid(svg,L,R,T,B,W,H,top,nt[1],null,10);
      var hist=S.h||[],o=S.d0?dnum(S.d0)-t0:0,weeks=S.w||[],tom=S.t;
      var dn=line(N.h,N.d0);if(dn)el('path',{d:dn,fill:'none',stroke:'#A9B0BD','stroke-width':1.2,'class':'fl-nref'},svg);
      try{var dp=(S.p&&S.pk==='line')?line(S.p,S.d0):'';if(dp)el('path',{d:dp,fill:'none',stroke:OLD,'stroke-width':1.4,'stroke-dasharray':'3 2','class':'fl-pl'},svg);}catch(e){}
      weeks.forEach(function(w,q){var x0=X(fo+7*q)-cw/2,x1=X(fo+7*q+6)+cw/2;
        tip(el('rect',{x:x0,y:Y(w[2]),width:x1-x0,height:Math.max(0.5,Y(w[1])-Y(w[2])),fill:K.c,'fill-opacity':0.18,stroke:K.c,'stroke-width':0.7,'stroke-dasharray':'2 2','class':'fl-band'},svg),D.full[k]+(JA?' '+(q+1)+'週先 ':', week '+(q+1)+': ')+yen(w[0])+rng(w));
        el('line',{x1:x0,x2:x1,y1:Y(w[0]),y2:Y(w[0]),stroke:K.c,'stroke-width':2,'stroke-dasharray':'4 2','class':'fl-mid'},svg);});
      if(tom){var xt=X(fo);el('line',{x1:xt,x2:xt,y1:Y(tom[2]),y2:Y(tom[1]),stroke:K.m,'stroke-width':1.8,'class':'fl-tom'},svg);
        tip(el('circle',{cx:xt,cy:Y(tom[0]),r:3.4,fill:'#fff',stroke:K.m,'stroke-width':1.6},svg),D.full[k]+(JA?' '+D.tw+' ':', '+D.tw+': ')+yen(tom[0])+rng(tom));}
      var d=line(hist,S.d0),lasti=-1;hist.forEach(function(v,i){var j=o+i;if(v!=null&&j>=0&&j<fo)lasti=i;});
      if(d)el('path',{d:d,fill:'none',stroke:K.c,'stroke-width':1.7,'class':'fl-hist'},svg);
      hist.forEach(function(v,i){var j=o+i;if(v==null||j<0||j>=fo)return;var pv=(S.p&&S.pk==='line')?S.p[i]:null;
        tip(el('circle',{cx:X(j),cy:Y(v),r:i===lasti?2.6:4,fill:K.c,'fill-opacity':i===lasti?1:0,'class':'fl-hp'},svg),D.full[k]+' '+md(addDays(S.d0,i))+' '+yen(v)+(pv!=null?((JA?'（その前の日に出した見通し ':' (outlook published the day before: ')+yen(pv)+(JA?'）':')')):''));});
      var xb=X(fo)-cw/2;el('line',{x1:xb,x2:xb,y1:T,y2:H-B,stroke:'#222B3A','stroke-dasharray':'3 3','stroke-width':0.9},svg);
      tx(svg,L,H-6,md(addDays(D.anchor||D.today,-27)),{fs:10});tx(svg,xb,H-6,md(D.anchor||D.today),{fs:10,a:'middle'});
      if(!d)tx(svg,(L+W-R)/2,(T+H-B)/2,JA?'数字がありません':'No data',{fs:10.5,a:'middle',fill:'#8A94A8'});
      btn.appendChild(svg);host.appendChild(btn);});
    if(D.tx&&D.tx.nat){var a=document.createElement('a');a.className='fl-smn';a.href='#national';var b1=document.createElement('b');b1.textContent=D.full.all;var sp=document.createElement('span');sp.textContent=D.tx.nat;var go=document.createElement('i');go.textContent=D.tx.natgo;
      a.appendChild(b1);a.appendChild(sp);a.appendChild(go);host.appendChild(a);}
  }
  // 卸電気: 全国＋9エリアの小さな図（今月1日からの日ごとの平均の値段と4時間の値差・縦の目盛りは共通）
  function jsm(){
    var host=document.querySelector('.fl-jsm'),P=D.jp;if(!host||!P||!P.x||!P.x.length)return;host.innerHTML='';var keys=['all'].concat(D.slugs),mx=0;
    keys.forEach(function(k){((P.a||{})[k]||[]).concat((P.s||{})[k]||[]).forEach(function(v){if(v!=null)mx=Math.max(mx,v);});});if(!mx)return;
    var nt=nice(mx*1.06),top=nt[0],n=P.x.length,W=200,H=150,L=30,R=6,T=24,B=20,cw=(W-L-R)/n;
    function X(j){return L+(j+0.5)*cw;} function Y(v){return T+(H-T-B)*(1-Math.min(v,top)/top);}
    keys.forEach(function(k){var on=(k===cur.area),btn=document.createElement('button');btn.type='button';btn.className='fl-smp';btn.setAttribute('data-area',k);btn.setAttribute('aria-pressed',on?'true':'false');
      var svg=svgBox(W,H,D.full[k]+' JEPX');tx(svg,6,16,D.full[k],{fs:13,fw:800,fill:KON});grid(svg,L,R,T,B,W,H,top,nt[1],null,10);
      [['s','#8F8F8F',P.ns,'3 2'],['a',JC,P.na,'none']].forEach(function(q){var arr=((P[q[0]]||{})[k]||[]),d='',pen=false;arr.forEach(function(v,i){if(v==null){pen=false;return;}d+=(pen?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);pen=true;});
        if(d)el('path',{d:d,fill:'none',stroke:q[1],'stroke-width':1.6,'stroke-dasharray':q[3],'class':'fl-jl'},svg);
        arr.forEach(function(v,i){if(v==null)return;tip(el('circle',{cx:X(i),cy:Y(v),r:n<3?2.8:3.6,fill:q[1],'fill-opacity':n<3?1:0,'class':'fl-hp'},svg),D.full[k]+' '+md(P.x[i])+' '+q[2]+' '+f2(v));});});
      if(P.m0>0){var xm=X(P.m0)-cw/2;el('line',{x1:xm,x2:xm,y1:T,y2:H-B,stroke:'#B9BFCA','stroke-width':0.9,'class':'fl-m0'},svg);}
      tx(svg,L,H-6,md(P.x[0]),{fs:10});if(n>1)tx(svg,W-R,H-6,md(P.x[n-1]),{fs:10,a:'end'});
      btn.appendChild(svg);host.appendChild(btn);});
  }
  // 全国の流れ: 商品ごとに、今月1日からの値段の線＋右へ見通しの幅（あす・週）、下に応札倍率の棒（濃い＝100%以上）
  function natp(host,c,N){
    var K=pc(c),W=320,H=238,L=40,R=10,T=28,B=20,RB=44,GAP=20,x=N.x||[],p=N.p||[],r=N.r||[],weeks=N.w||[],tom=N.t;if(!x.length)return;
    var t0=dnum(x[0]),o=Math.max(x.length,dnum(D.anchor||D.today)-t0+1),F=weeks.length?7*weeks.length:(tom?4:0),n=o+F,PB=B+RB+GAP;
    var svg=svgBox(W,H,D.names[c]);tx(svg,8,18,D.names[c],{fs:13.5,fw:700});
    var vals=[],his=[];p.forEach(function(v){if(v!=null)vals.push(v);});weeks.forEach(function(w){vals.push(w[0],w[1]);his.push(w[2]);});if(tom){vals.push(tom[0],tom[1]);his.push(tom[2]);}
    var base=vals.length?Math.max.apply(null,vals):0,hmax=his.length?Math.max.apply(null,his):0,nt=nice(Math.max(base*1.12,Math.min(hmax*1.05,base*2.5))||1),top=nt[0],cw=(W-L-R)/n;
    function X(i){return L+(i+0.5)*cw;} function Y(v){return T+(H-T-PB)*(1-Math.min(v,top)/top);}
    grid(svg,L,R,T,PB,W,H,top,nt[1]);
    try{var A=((D.areas||{}).all||{})[c];if(A&&A.p&&A.pk==='band'&&A.d0){var ao=dnum(A.d0)-t0;A.p.forEach(function(v,i){var q=ao+i;if(!v||q<0||q>=x.length)return;var a=p[q];
        tip(el('rect',{x:X(q)-cw/2,y:Y(v[2]),width:cw,height:Math.max(0.5,Y(v[1])-Y(v[2])),fill:OLD,'fill-opacity':0.24,'shape-rendering':'crispEdges','class':'fl-pb'},svg),
          md(x[q])+(JA?' その前の日に出した見通し ':': outlook published the day before ')+yen(v[0])+rng(v)+(a!=null?((JA?'・実際 ':'; actual ')+yen(a)):''));});}}catch(e){}
    weeks.forEach(function(w,k){var x0=X(o+7*k)-cw/2,x1=X(o+7*k+6)+cw/2;
      tip(el('rect',{x:x0,y:Y(w[2]),width:x1-x0,height:Math.max(0.5,Y(w[1])-Y(w[2])),fill:K.c,'fill-opacity':0.18,stroke:K.c,'stroke-width':0.7,'stroke-dasharray':'2 2','class':'fl-band'},svg),(JA?(k+1)+'週先 ':'Week '+(k+1)+': ')+yen(w[0])+rng(w));
      el('line',{x1:x0,x2:x1,y1:Y(w[0]),y2:Y(w[0]),stroke:K.c,'stroke-width':2.2,'stroke-dasharray':'4 2','class':'fl-mid'},svg);});
    if(tom){var xt=X(o);el('line',{x1:xt,x2:xt,y1:Y(tom[2]),y2:Y(tom[1]),stroke:K.m,'stroke-width':2,'class':'fl-tom'},svg);tip(el('circle',{cx:xt,cy:Y(tom[0]),r:4,fill:'#fff',stroke:K.m,'stroke-width':1.8},svg),(JA?D.tw+' ':D.twc+': ')+yen(tom[0])+rng(tom));}
    var d='',pen=false;p.forEach(function(v,i){if(v==null){pen=false;return;}d+=(pen?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);pen=true;
      tip(el('circle',{cx:X(i),cy:Y(v),r:2.3,fill:K.c,'class':'fl-lp'},svg),md(x[i])+' '+yen(v));});
    if(d)el('path',{d:d,fill:'none',stroke:K.c,'stroke-width':1.7,'class':'fl-hist'},svg);
    if(F){var xb=X(o)-cw/2;el('line',{x1:xb,x2:xb,y1:T,y2:H-B,stroke:'#222B3A','stroke-dasharray':'3 3','stroke-width':1},svg);}
    // 応札倍率（棒）
    var rv=r.filter(function(v){return v!=null;});
    if(rv.length){var rt=Math.max(120,Math.max.apply(null,rv)*1.08),y0=H-B,yT=H-B-RB;function YR(v){return y0-(y0-yT)*Math.min(v,rt)/rt;}
      tx(svg,L-5,YR(100)+3.5,'100%',{fs:9.5,a:'end',fill:'#555E6E'});
      el('line',{x1:L,x2:W-R,y1:y0,y2:y0,stroke:'#C9CDD3','stroke-width':0.8},svg);
      r.forEach(function(v,i){if(v==null)return;tip(el('rect',{x:X(i)-cw*0.36,y:YR(v),width:cw*0.72,height:Math.max(0.6,y0-YR(v)),fill:K.c,'fill-opacity':v>=100?1:0.36,'class':'fl-rb'},svg),md(x[i])+(JA?' 買う量100に対して、申し込みは ':' offers per 100 sought: ')+(Math.round(v*10)/10)+'');});
      el('line',{x1:L,x2:X(o-1)+cw/2,y1:YR(100),y2:YR(100),stroke:'#222B3A','stroke-dasharray':'3 3','stroke-width':0.8},svg);}
    if(N.m0>0){var xm=X(N.m0)-cw/2;el('line',{x1:xm,x2:xm,y1:T,y2:H-B,stroke:'#B9BFCA','stroke-width':0.9,'class':'fl-m0'},svg);tx(svg,xm-2,T+9,md(x[N.m0]),{fs:9.5,fill:'#6B7280',a:'end'});}
    var xtd=F?X(o)-cw/2:0;if(!F||xtd-L>46)tx(svg,L,H-6,md(x[0]),{fs:11});if(F)tx(svg,Math.max(xtd,L+14),H-6,md(D.anchor||D.today),{fs:11,a:'middle'});if(weeks.length)tx(svg,W-R,H-6,md(addDays(D.anchor||D.today,F)),{fs:11,a:'end'});else if(!F)tx(svg,W-R,H-6,md(x[x.length-1]),{fs:11,a:'end'});
    host.appendChild(svg);
  }
  // これから決まっている事: 日付の軸の上の印（年表）＋大きい停止の横棒
  function timeline(host,S){
    var items=S.items||[],outs=S.out||[],W=640,L=12,R=12,T=22,lane=22,nl=Math.min(outs.length,10),H=T+52+(nl?nl*lane+14:0)+24;
    var svg=svgBox(W,H,JA?'これから決まっていることの年表':'Timeline of scheduled items');var t0=dnum(D.today),t1=t0+90;
    function X(s){return L+(W-L-R)*Math.max(0,Math.min(1,(dnum(s)-t0)/(t1-t0)));}
    var axisY=T+24;el('line',{x1:L,x2:W-R,y1:axisY,y2:axisY,stroke:'#9AA3B5','stroke-width':1.2},svg);
    for(var k=0;k<4;k++){var m=new Date((t0+1)*864e5);m.setUTCDate(1);m.setUTCMonth(m.getUTCMonth()+k+1);var s=m.toISOString().slice(0,10);if(dnum(s)>t1)break;
      el('line',{x1:X(s),x2:X(s),y1:T,y2:H-20,stroke:'#E6E8EC','stroke-width':1},svg);tx(svg,X(s)+3,T+8,JA?(+s.slice(5,7))+'月':md(s).split(' ')[0],{fs:11,fw:700,fill:'#6B7280'});}
    tx(svg,L,H-6,md(D.today),{fs:11});tx(svg,W-R,H-6,md(addDays(D.today,90)),{fs:11,a:'end'});
    var cols={need:'#1F2A48',rule:'#6F7C0D',cap:'#6F7C0D',holiday:'#DC2626',auction:'#7A1020'},prevX=-99,up=0;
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
    var svg=svgBox(W,H,JA?'必要量の月替わり':'Required volume switch');tx(svg,8,16,N.title,{fs:12.5,fw:700});
    var mx=0;N.rows.forEach(function(r){mx=Math.max(mx,r[1],r[2]);});var nt=nice(mx*1.18||1),top=nt[0];function Y(v){return T+(H-T-B)*(1-v/top);}
    grid(svg,L,R,T,B,W,H,top,nt[1],function(g){return Math.round(g).toLocaleString();});var gw=(W-L-R)/n,bw=Math.min(28,gw*0.32);
    N.rows.forEach(function(r,i){var cx=L+gw*(i+0.5);
      tip(el('rect',{x:cx-bw-2,y:Y(r[1]),width:bw,height:H-B-Y(r[1]),fill:'#B8BDC6','class':'fl-nb'},svg),r[0]+' '+N.from+' '+Math.round(r[1]).toLocaleString()+'MW');
      tip(el('rect',{x:cx+2,y:Y(r[2]),width:bw,height:H-B-Y(r[2]),fill:KON,'class':'fl-nb'},svg),r[0]+' '+N.to+' '+Math.round(r[2]).toLocaleString()+'MW');
      var dv=Math.round(r[2]-r[1]);tx(svg,cx+2+bw/2,Y(r[2])-4,(dv>0?'+':dv<0?'−':'±')+Math.abs(dv).toLocaleString(),{fs:10.5,a:'middle',fw:700,fill:dv>0?'#15803D':dv<0?'#DC2626':'#222B3A'});
      tx(svg,cx,H-B+14,r[3],{fs:10.5,a:'middle'});});
    var lg=el('g',{},svg);el('rect',{x:W-210,y:8,width:10,height:10,fill:'#B8BDC6'},lg);tx(lg,W-196,17,N.from,{fs:10.5});el('rect',{x:W-110,y:8,width:10,height:10,fill:KON},lg);tx(lg,W-96,17,N.to,{fs:10.5});
    host.appendChild(svg);
  }
  // 点の図: 横に項目（商品か、全国＋9エリア）、点＝期間ごとの値。項目に管区の印（keys）があれば、選んだ管区を濃く
  function dots(host,P){
    var W=640,H=236,L=44,R=8,T=34,B=52,n=P.cats.length;var svg=svgBox(W,H,P.title);tx(svg,8,16,P.title,{fs:12.5,fw:700});
    var mx=0;P.series.forEach(function(s){s.v.forEach(function(v){if(v!=null)mx=Math.max(mx,v);});});var nt=nice(mx*1.12||1),top=nt[0];function Y(v){return T+(H-T-B)*(1-v/top);}
    grid(svg,L,R,T,B,W,H,top,nt[1]);if(P.ref){el('line',{x1:L,x2:W-R,y1:Y(P.ref),y2:Y(P.ref),stroke:'#222B3A','stroke-dasharray':'4 3'},svg);}
    var gw=(W-L-R)/n;P.cats.forEach(function(c,i){var cx=L+gw*(i+0.5),k=P.keys?P.keys[i]:null,g=el('g',(k&&k!=='all')?{'data-area':k}:{},svg);
      el('line',{x1:cx,x2:cx,y1:T,y2:H-B,stroke:'#F0F1F4','stroke-width':1},g);tx(g,cx,H-B+15,c,{fs:11,a:'middle'});
      P.series.forEach(function(s,j){var v=s.v[i];if(v==null)return;var x=cx+(j-(P.series.length-1)/2)*Math.min(13,gw/4);
        tip(el('circle',{cx:x,cy:Y(v),r:j===0?5:4.2,fill:s.o?'#fff':(P.cc&&j===0)?pc(P.cc[i]).c:s.c,stroke:s.o?s.c:'#fff','stroke-width':s.o?2:0.8,'class':'fl-dp'},g),c+' '+s.n+' '+P.fmt.replace('{v}',(Math.round(v*100)/100).toString()));});});
    var lx=L;P.series.forEach(function(s){el('circle',s.o?{cx:lx+5,cy:H-12,r:4.5,fill:'#fff',stroke:s.c,'stroke-width':2}:{cx:lx+5,cy:H-12,r:4.5,fill:s.c},svg);tx(svg,lx+13,H-8,s.n,{fs:10.5});lx+=Math.max(90,s.n.length*(JA?11:6.2)+30);});
    host.appendChild(svg);
  }
  // なぜ高い・なぜ安い（#why）: 商品の切り替え（並べる図・小さな図と同じ選び口）と、選んだ管区の行の印
  function whyShow(c){if(!document.querySelector('.fl-wc[data-code="'+c+'"]'))return;all('.fl-wc',function(e){e.hidden=e.getAttribute('data-code')!==c;});
    all('.fl-wpc button',function(b){b.setAttribute('aria-pressed',b.getAttribute('data-code')===c?'true':'false');});}
  function whyArea(){all('.fl-wr',function(e){var o=e.getAttribute('data-area')===cur.area;e.classList.toggle('on',o);e.setAttribute('aria-pressed',o?'true':'false');});}
  var drawn={};
  function draw(slug){if(drawn[slug])return;drawn[slug]=1;
    var S=(D.sched||{})[slug];if(S){var h1=document.querySelector('.fl-tlc[data-area="'+slug+'"]');if(h1)timeline(h1,S);var h2=document.querySelector('.fl-nbc[data-area="'+slug+'"]');if(h2)needbars(h2,S.need);}}
  function setArea(slug,quiet){
    if(slug!=='all'&&D.slugs.indexOf(slug)<0)slug='all';cur.area=slug;
    all('.fl-pick button',function(b){b.setAttribute('aria-pressed',b.getAttribute('data-area')===slug?'true':'false');});
    all('.fl-nat',function(e){e.hidden=slug!=='all';});
    all('.fl-ad',function(e){var on=e.getAttribute('data-area')===slug;e.hidden=!on;if(on)e.open=true;});
    try{all('.fl-hl svg [data-area]',function(e){e.style.opacity=(slug==='all'||e.getAttribute('data-area')===slug)?'':'0.3';});
      all('.fl-ao',function(e){e.hidden=e.getAttribute('data-area')!==slug;});
      all('.fl-an',function(e){e.textContent=D.full[slug];});}catch(e){}
    draw(slug);cmpSel();small();jsm();try{whyArea();}catch(e){}
    if(quiet)setq('area',slug,'all');
  }
  function setCode(c,keep){
    if(!D.hm||!D.hm[c])return;cur.code=c;try{whyShow(c);}catch(e){}all('.fl-pc button',function(b){b.setAttribute('aria-pressed',b.getAttribute('data-code')===c?'true':'false');});
    all('.fl-cn',function(e){e.textContent=D.names[c];});cmpSel();small();if(keep)setq('code',c,DEFC);
  }
  (D.act||[]).forEach(function(P){var h=document.querySelector('.fl-act[data-k="'+P.k+'"]');if(!h)return;try{dots(h,P);}catch(e){}});
  try{var hn=document.querySelector('.fl-natp');if(hn&&D.nat)D.codes.forEach(function(c){if(D.nat[c])natp(hn,c,D.nat[c]);});}catch(e){}
  if(D.hm){var c0=qp('code');cur.code=(c0&&D.hm[c0])?c0:DEFC;
    all('.fl-pc button',function(b){b.setAttribute('aria-pressed',b.getAttribute('data-code')===cur.code?'true':'false');b.addEventListener('click',function(){keepAt(b,function(){setCode(b.getAttribute('data-code'),true);});});});
    all('.fl-cn',function(e){e.textContent=D.names[cur.code];});
    var hh=document.querySelector('.fl-cmp');if(hh){try{cmp();}catch(e){}hh.addEventListener('click',cmpPick);hh.addEventListener('keydown',cmpPick);
      var rt=0;window.addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){if(hh.clientWidth!==cmp.w){try{cmp();}catch(e){}}},200);});}}
  all('.fl-sm',function(hs){hs.addEventListener('click',function(ev){var t=ev.target.closest&&ev.target.closest('.fl-smp');if(!t)return;keepAt(hs,function(){setArea(t.getAttribute('data-area'),true);});});});
  all('.fl-wpc button',function(b){b.addEventListener('click',function(){var c=b.getAttribute('data-code');keepAt(b,function(){if(D.hm&&D.hm[c])setCode(c,true);else whyShow(c);});});});
  all('.fl-wl',function(w){function pick(ev){var t=ev.target.closest&&ev.target.closest('.fl-wr');if(!t)return;if(ev.type==='keydown'){if(ev.key!=='Enter'&&ev.key!==' ')return;ev.preventDefault();}
    keepAt(t,function(){setArea(t.getAttribute('data-area'),true);});}w.addEventListener('click',pick);w.addEventListener('keydown',pick);});
  if(cur.code)whyShow(cur.code);
  setArea(qp('area')||'all');
  all('.fl-pick button',function(b){b.addEventListener('click',function(){keepAt(b,function(){setArea(b.getAttribute('data-area'),true);});});});
  window.flSetArea=function(s){setArea(s,true);};window.flSetCode=function(c){if(D.hm&&D.hm[c])setCode(c,true);};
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
    """見通しの値と幅（mid・lo80・hi80）が3つとも数か（数でない物は出さない）。"""
    return isinstance(p, dict) and num_ok(p.get("mid")) and num_ok(p.get("lo80")) and num_ok(p.get("hi80"))


def series(d, L, c, a):
    """_series の、形の違う入力で落ちない版: その商品・その範囲の欄が読めない時は、空（実際も見通しも無し）を返す＝そのます・その札だけ抜ける（頁と、ほかの管区の見通しは出る）。"""
    try:
        return _series(*kview(d, L, c), c, a)
    except Exception as ex:  # noqa: BLE001
        print("注: 見通しの数字を読めなかった（%s %s）＝その分だけ抜く: %s" % (a, c, str(ex)[:100]))
        return {"tom": None, "days": [], "weeks": [], "hist": [], "d0": None, "r7": None, "past": None}


def _series(d, L, c, a):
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
    # 予実を図で（2026-11-29 中島「予実管理をして最新の予測データを提供し続けて」）: 前の日の朝の時点の「あす」の見通し（台帳・直近28日）を、実際の線と同じ日に並べる。
    # 全国は [真ん中, 幅の下, 幅の上]、管区は真ん中だけ。あすを出している商品だけ（幅が当たらない商品の過去の幅は出さない）。台帳に無い日は None（描かない）
    past, PA = None, o.get("past")
    src = dig(PA, "nat", c) if a == NAT else dig(PA, "area", c, a)
    if tom and hist and isinstance(src, list) and is_day(d0) and is_day(dig(PA, "from")):
        p0, h0 = datetime.date.fromisoformat(PA["from"]), datetime.date.fromisoformat(d0)
        pm = {(p0 + datetime.timedelta(days=i)).isoformat(): v for i, v in enumerate(src)}
        good = (lambda v: isinstance(v, list) and len(v) == 3 and all(num_ok(x) for x in v)) if a == NAT else num_ok
        past = [pm.get((h0 + datetime.timedelta(days=i)).isoformat()) for i in range(len(hist))]
        past = [v if good(v) else None for v in past]
        if not any(v is not None for v in past):
            past = None
    return {"tom": tom, "days": [x for x in days if _ok(x[1])] if tom else [], "weeks": weeks, "hist": hist, "d0": d0, "r7": (sum(r7) / len(r7)) if r7 else None, "past": past}


def _r(v, nd=2):
    return format(v, ",.%df" % nd)


def _rng(p, lang, nd=2):
    return ("%s〜%s円" if lang == "ja" else "%s–%s yen") % (_r(p["lo80"], nd), _r(p["hi80"], nd))


def hidden_why(L, c, a):
    """見通しを出していない商品の訳を、出す印の中身（long.show の今日の幅の比）から決める。出す印は「過去の試しで幅が当たっている」かつ「今日の幅が見通しの値の 1/X〜X 倍の中」
    の時だけ付く（X は show_rule の「1/3〜3倍」）＝出していない訳は2つ: 幅が広すぎる（wide）か、幅は広すぎないのに当たらなかった（miss）。
    あすと週（1週先）の両方が広すぎる＝wide・両方とも広すぎない＝miss・あすと週で違う・比が読めない＝both（どちらかと書く）。"""
    s = dig(L, "show", c, a)
    s = s if isinstance(s, dict) else {}
    m = re.search(r"1/(\d+(?:\.\d+)?)〜(\d+(?:\.\d+)?)倍", str(L.get("show_rule") or ""))
    X = float(m.group(2)) if (m and 1.0 < float(m.group(2)) < 100.0) else 3.0

    def wide(lo, hi):
        return (lo < 1.0 / X or hi > X) if (num_ok(lo) and num_ok(hi)) else None
    if L.get("notyet") == c:                             # 先に届いた種類で、その次の日からの見通しをまだ作り直せていない
        return "notyet"
    w1 = s.get("ratio_w")[0] if (isinstance(s.get("ratio_w"), list) and s.get("ratio_w")) else None
    ks = [wide(s.get("ratio_lo"), s.get("ratio_hi")), wide(*w1) if (isinstance(w1, list) and len(w1) == 2) else None]
    if all(k is True for k in ks):
        return "wide"
    if all(k is False for k in ks):
        return "miss"
    return "both"


def area_name(a, lang):
    return (a if a != NAT else "全国") if lang == "ja" else (AREA_EN.get(a) or "Japan (national)")


def _wk_days(w, lang):
    """1週間の区切りの日付（（12月27日〜1月2日）／ (Dec 27–Jan 2)）。読めなければ ""。"""
    if not (isinstance(w, dict) and is_day(w.get("from")) and is_day(w.get("to"))):
        return ""
    return "（%s〜%s）" % (md_ja(w["from"]), md_ja(w["to"])) if lang == "ja" else " (%s–%s)" % (md_en(w["from"]), md_en(w["to"]))


def simple_block(d, L, lang, a):
    """1つの範囲（全国か管区）のくわしい札: 商品ごとの、あす／これから1週間の数字と幅・理由・気をつける予定、出していない商品と訳、売り案件への結び。返り: HTML。
    ひとこと（文）は「きょうの要点」に、推移の図は「管区ごとの推移と見通し」に在る（同じ数字を2回出さない）。"""
    J = lang == "ja"
    pn = (lambda c: PROD_JA.get(c, c)) if J else (lambda c: PROD_EN[c])
    an = area_name(a, lang)
    codes = [c for c in SIMPLE_ORDER if c in (L.get("show") or {})]
    S = {c: series(d, L, c, a) for c in codes}
    shown = [c for c in codes if S[c]["tom"] or S[c]["weeks"]]
    hidden = [c for c in codes if c not in shown]
    out = []
    if not shown:
        out.append('<p class="fl-lead">%s</p>' % esc(("%sで、いま見通しを出している待機の種類はありません。" % an) if J else "No outlook is shown for %s at the moment." % an))
    # 札
    cards, kinds = [], set()
    for c in shown:
        s = S[c]
        rows = []
        (dk, Lk), tk = kview(d, L, c), ""
        with tw_kind(dk, Lk, c):
            tj, te = tw_day(lang), tw_day(lang, True)
        if s["weeks"] and _TW["mix"]:                    # 種類ごとに日が違う日は、1週間にも日付を添える
            tk = _wk_days(s["weeks"][0][0], lang)
        if s["tom"]:
            rows.append('<div class="r">%s <b>%s円</b>（%s）</div>' % (esc(tj), esc(_r(s["tom"]["mid"])), esc(_rng(s["tom"], lang))) if J else
                        '<div class="r">%s <b>%s yen</b> (%s)</div>' % (esc(te), esc(_r(s["tom"]["mid"])), esc(_rng(s["tom"], lang))))
        if s["weeks"]:
            p = s["weeks"][0][1]
            rows.append('<div class="r">%s <b>%s円</b>（%s）</div>' % (esc("これから1週間" + tk), esc(_r(p["mid"])), esc(_rng(p, lang))) if J else
                        '<div class="r">%s <b>%s yen</b> (%s)</div>' % (esc("Next 7 days" + tk), esc(_r(p["mid"])), esc(_rng(p, lang))))
        try:                                                # 理由（決まった型）。作れない札は理由だけ抜く（札と頁は出す）
            with tw_kind(dk, Lk, c):
                why, ks = why_card(dk, Lk, lang, c, a, s)
        except Exception as ex:  # noqa: BLE001
            print("注: 札の理由を作れなかった（%s %s）: %s" % (a, c, str(ex)[:120]))
            why, ks = "", set()
        kinds |= ks
        wt = why_text(why_of(d), c, a, lang, full=True) if (a != NAT and why_of(d) and not why_v2(why_of(d))) else ""
        if a != NAT and why_v2(why_of(d)):               # v2: 理由を側ごとにまとめた札（HTML）
            why += why_v2_full_html(why_of(d), c, a, lang)
        if wt:
            why += '<div class="fl-cw"><b>%s</b>%s</div>' % (esc("値段の理由（直近7日）: " if J else "Why this price (last 7 days): "), esc(wt))
        cards.append('<div class="fl-card"><div class="n">%s</div><div class="q">%s</div>%s%s</div>' % (esc(pn(c)), esc(PROD_HINT[c][0 if J else 1]), "".join(rows), why))
    if cards:
        out.append('<div class="fl-cards">%s</div>' % "".join(cards))
        try:
            out.append(watch_notes(d, L, lang, a, {c: S[c] for c in shown}, kinds))
        except Exception as ex:  # noqa: BLE001
            print("注: 気をつける予定を作れなかった（%s）: %s" % (a, str(ex)[:120]))
    if hidden:                                           # 出していない訳は、出す印の中身で分ける（幅が当たらなかった／当たっていても広すぎる）
        grp = {}
        for c in hidden:
            grp.setdefault(hidden_why(kview(d, L, c)[1], c, a), []).append(pn(c))
        wj = {"miss": "過去の試しで幅が当たらなかったため", "wide": "幅が広すぎて役に立たないため", "both": "過去の試しで幅が当たらなかったか、幅が広すぎて役に立たないため"}
        we = {"miss": "range did not hold in past tests", "wide": "range too wide to be useful", "both": "range did not hold in past tests or is too wide to be useful"}
        if "notyet" in grp:
            wj["notyet"], we["notyet"] = "先の見通しを、まだ作り直せていないため", "the outlook has not been rebuilt yet"
        ks = [k for k in ("miss", "wide", "both", "notyet") if k in grp]
        out.append('<p class="md-note">%s</p>' % esc(("%sで見通しを出していない待機の種類: %s" % (an, "、".join("%s（%s）" % ("・".join(grp[k]), wj[k]) for k in ks))) if J else
                                                     "Types of standby without an outlook for %s: %s." % (an, "; ".join("%s (%s)" % (", ".join(grp[k]), we[k]) for k in ks))))
        out.append(hidden_whys(d, lang, a, hidden))
    return "\n".join(x for x in out if x)


def hidden_whys(d, lang, a, hidden):
    """見通しを出していない商品の、最新の受渡日の「値段の理由」（閉じた札1つ・商品ごと）。見通しの幅が当たらない事と、値段の理由は別の話なので、その日に書いた理由は頁に出す（2026-12-24）。
    出すのは束の story.day（最新の受渡日の段）だけ＝前の日までの文と、しくみの文は出さない。無ければ ""。"""
    W = why_of(d)
    if a == NAT or not why_v2(W):
        return ""
    J = lang == "ja"
    sh = WHY_SIDE_JA if J else WHY_SIDE_EN
    b, seen = [], []
    for c in hidden:                                         # 同じ段が2つ以上の商品に付く時は、商品の名前をまとめて1回だけ出す
        nd = dig(_wx(W, c, a) or {}, "story", "day")
        nd = [n for n in nd if isinstance(n, dict) and isinstance(n.get(lang), str) and n[lang].strip()] if isinstance(nd, list) else []
        if not nd:
            continue
        h = "".join('<p class="fl-cws"><span class="h">%s</span>%s</p>' % (esc(sh.get(_wside(n), "")), esc(n[lang].strip())) for n in nd)
        k = next((i for i, x in enumerate(seen) if x[1] == h), None)
        if k is None:
            seen.append([[c], h])
        else:
            seen[k][0].append(c)
    for cs, h in seen:
        b.append('<p class="fl-sub"><b>%s</b></p><div class="fl-cw">%s</div>' % (esc(("・" if J else ", ").join(PROD_JA.get(c, c) if J else PROD_EN.get(c, c) for c in cs)), h))
    if not b:
        return ""
    ld = dig(d, "eprx", "latest_day")
    t = ("%sの、見通しを出していない待機の種類の「値段の理由」（%sの受渡ぶん）" % (a, md_ja(ld))) if J else "Why prices moved: types without an outlook in %s (delivery on %s)" % (AREA_EN[a], md_en(ld))
    return '<details class="fl-wu fl-hw"><summary><b>%s</b></summary><div class="b">%s</div></details>' % (esc(t), "".join(b))


def past_label(d, lang, a):
    """図に重ねる「前の日の時点の見通し」の色の見出し。実際に毎朝出した見通しが台帳に入るまでは、その日までのデータだけで計算し直した物（過去の試し）と書く。"""
    J = lang == "ja"
    PA = (outlook_of(d) or {}).get("past")
    lf, p0 = dig(PA, "live_from"), dig(PA, "from")
    lf, p0 = (lf if is_day(lf) else None), (p0 if is_day(p0) else None)
    what = ("その前の日に出した見通しの幅" if a == NAT else "その前の日に出した見通し（点線）") if J else ("range of the outlook published the day before" if a == NAT else "outlook published the day before (dotted)")
    if lf and p0 and lf <= p0:
        return what if J else what.capitalize()
    if lf:
        return ("%s（%sからは実際に出した見通し。それより前は、その日までのデータだけで計算し直した過去の試し）" % (what, md_ja(lf))) if J else \
            "%s (actually published from %s; before that, past tests recalculated from data up to each day)" % (what.capitalize(), md_en(lf))
    return ("%s（その日までのデータだけで計算し直した過去の試し）" % what) if J else "%s (past tests, recalculated from data up to each day)" % what.capitalize()


def track_line(d, L, lang):
    """「10回のうち約8回」の絵の下の1文: 実際に毎朝出した見通しの成績（過去のデータでの試しとは別）。数がそろうまで（行の数 track.n が TRACK_MIN に満たない・
    あすの見通しを実際と比べた受渡日が TRACK_MIN 日に満たない間）は出さない。数えるのは、全国の「あす」を、いま出している商品だけ（頁に出していない商品は数えない）。
    入力の track.n は 商品×何日先×出した日 の行の数なので「◯日分」には使わず、日数は track.h1.days（あすの見通しを比べた受渡日の数）を使う。"""
    J = lang == "ja"
    tr = (outlook_of(d) or {}).get("track")
    tr = tr if isinstance(tr, dict) else {}
    h1 = tr.get("h1") if isinstance(tr.get("h1"), dict) else {}
    by = h1.get("by_code") if isinstance(h1.get("by_code"), dict) else {}
    codes = [c for c in SIMPLE_ORDER if _sh(L, c, NAT)[0] and isinstance(by.get(c), list) and len(by[c]) == 2 and all(num_ok(x) for x in by[c])]
    n, k = sum(by[c][0] for c in codes), sum(by[c][1] for c in codes)
    days = h1.get("days")
    if not (num_ok(tr.get("n")) and tr["n"] >= TRACK_MIN and num_ok(days) and days >= TRACK_MIN and n > 0 and 0 <= k <= n):
        return ""
    return '<p class="fl-trk" id="track"><b>%s</b></p>' % esc(
        ("実際に出した見通しの成績: %d日分で、幅に入った割合は %d%%です。数えたのは、全国の「あす」の見通しのうち、いま出している待機の種類の分です。%d件のうち、幅に入ったのは%d件です" % (days, round(k * 100.0 / n), n, k)) if J else
        "Results of the outlooks actually published: %d days, and %d%% of actual values fell inside the range. Counted: the national “tomorrow” outlooks for the types of standby shown now. Inside the range: %d of %d" % (days, round(k * 100.0 / n), k, n))


def sched_data(d, L, lang, a):
    """これから決まっている事（事実だけ・3か月先まで）。年表の印（items）・大きい停止の横棒（out）・必要量の表の月替わりの棒（need）と、図の下の短い箇条。
    印は、その管区の必要量の表の月替わりと決まりの変わり目・祝日と年末年始・入札の日程（多くて8つ）。停止はその管区の物（全国は全部）。"""
    J = lang == "ja"
    pn = (lambda c: PROD_JA.get(c, c)) if J else (lambda c: PROD_EN[c])
    sn = {"1-0": "一次調整力", "1-1": "蓄電池向けの枠", "2-1": "二次調整力①", "2-2": "二次調整力②", "3-1": "三次調整力①", "3-2": "三次調整力②", "4-0": "複合商品"} if J else \
         {"1-0": "Primary", "1-1": "Battery", "2-1": "Secondary 1", "2-2": "Secondary 2", "3-1": "Tertiary 1", "3-2": "Tertiary 2", "4-0": "Composite"}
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
        items.append({"d": day, "k": "need", "t": ("%sの必要量が%sの値に替わる" % (an, mon_ja(months[i]))) if J else "%s required volume switches to %s" % (an, mon_en(months[i])),
                      "w": what, "u": "https://www.eprx.or.jp/information/requirements_table.php"})
        if need is None:
            need = {"title": ("%sの必要量: %s → %s（MW・30分ごとの平均）" % (an, mon_ja(months[i - 1]), mon_ja(months[i]))) if J else
                    "%s required volume: %s → %s (MW, 30-minute average)" % (an, mon_en(months[i - 1]), mon_en(months[i])),
                    "from": mon_ja(months[i - 1]) if J else mon_en(months[i - 1]), "to": mon_ja(months[i]) if J else mon_en(months[i]),
                    "rows": [[r[0], round(r[1], 1), round(r[2], 1), r[3]] for r in rows]}
    out = []
    for x in (L.get("scheduled") if isinstance(L.get("scheduled"), list) else []):
        if not isinstance(x, dict) or not isinstance(x.get("date") or "", str) or not isinstance(x.get("title") or "", str):
            continue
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
            out.append({"s": dt, "e": e.get("end_planned"), "mw": e["mw"], "t": (ttl if J else "Large power plant outage, " + lab), "l": lab, "a": ar, "f": e.get("fuel")})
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
                t2 = "Tertiary reserve 2: monthly required volumes and procurement reduction coefficients take effect" if "三次②" in ttl else "Rule change"
            items.append({"d": dt, "k": k, "t": t2, "w": "", "u": x.get("source_url") or ""})
    items = sorted(items, key=lambda x: (x["d"], x["k"] != "need"))[:8]
    out.sort(key=lambda x: (x["s"], -x["mw"]))
    return {"items": items, "out": out[:10], "need": need}


def sched_list(S, lang, outs=True):
    """図の下の短い箇条（印の番号と同じ順）。表にしない。outs=False＝大きい停止の行は出さない（下の「発電所の停止」の図に、号機の名前つきで出している日）。"""
    J = lang == "ja"
    li = []
    for i, x in enumerate(S["items"], 1):
        li.append('<li><b>%d</b> %s %s%s%s</li>' % (i, esc(md_ja(x["d"]) if J else md_en(x["d"])), esc(x["t"]), ("（%s）" % esc(x["w"])) if (x["w"] and J) else (" (%s)" % esc(x["w"])) if x["w"] else "",
                                                   (' <a href="%s" rel="noopener">%s</a>' % (esc(x["u"]), esc("出どころ" if J else "source (Japanese)"))) if x["u"] else ""))
    for x in (S["out"] if outs else []):
        li.append('<li>%s %s%s</li>' % (esc(("%s〜%s" % (md_ja(x["s"]), md_ja(x["e"]) if x.get("e") else "未定")) if J else "%s–%s" % (md_en(x["s"]), md_en(x["e"]) if x.get("e") else "open")),
                                        esc(("大きい発電所の停止の計画: " if J else "Planned outage: ") + x["l"]), ""))
    return '<ul class="fl-sl">%s</ul>' % "".join(li) if li else "<p>%s</p>" % esc("いま載せる予定はありません。" if J else "Nothing scheduled to list.")


def sched_block(S, lang, slug, outs=True):
    J = lang == "ja"
    return ('<div class="fl-alg"><span><i style="background:#1F2A48"></i>%s</span><span><i style="background:#6F7C0D"></i>%s</span><span><i style="background:#DC2626"></i>%s</span><span><i style="background:#7A1020"></i>%s</span><span><i style="background:#8A94A8"></i>%s</span></div>' %
            tuple(esc(x) for x in (("必要量", "決まり", "祝日・年末年始", "入札の日程", "大きい発電所の停止（始まり〜終わり）") if J else
                                   ("Required volumes", "Rules", "Holidays", "Auctions", "Large plant outages (start to end)")))
            + '<div class="fl-wide fl-tlc" data-area="%s"></div>' % slug + sched_list(S, lang, outs)
            + ('<div class="fl-wide fl-nbc" data-area="%s"></div>' % slug if S.get("need") else ""))


# ------------------------------------------------------------------ 見通しの理由（札ごと）と、これからの予定・見通しの材料の図
# 2026-11-29 中島「予想に理由も欲しいよね。その方が納得感がある。せっかくDLしているこれからの予定の関連イベントも出して」
# 「速報にこれからのイベント消えた。発電所の停止とかいろいろ、あれってここでしか取れない。揚水とか、あれ楽しいデータだったのに」
# 文は決まった型で、数字は入力（latest.json の outlook）のまま（LLM を使わない）。説明に書くのは、考え方の正本（Drive 9_システム/市場の理論/需給調整市場の値段の理論.md）に
# 「確か」とある事だけ: T3 買う量の変わり目はお知らせの日にそのまま入る／T4 揚水が止まると市場で買う量が増える（中部・関西）／T5 三次②の買う量は天気と予備率で動く／
# T9 席の量はエリアごとの上限として効く／T12 値段は前の日の近くに来やすく、上がるか下がるかはほとんど読めない／T15 休日は安い（三次②）／T16 天気は卸を通って火力と揚水の札に届く。
# これから先の値段の言い切り・上がる下がるの予想・助言・1か所の収益・会社の善し悪しは書かない。出していない商品の理由は書かない。
BASE_JA = {"level1": "前の日の値", "level3": "直近3日の平均", "level7": "直近7日の平均", "med7": "直近7日の真ん中の値", "mean14": "直近14日の平均",
           "med14": "直近14日の真ん中の値", "ew7": "前の日を重く見た直近7日の平均"}
BASE_EN = {"level1": "the previous day's value", "level3": "the average of the last 3 days", "level7": "the average of the last 7 days",
           "med7": "the median of the last 7 days", "mean14": "the average of the last 14 days", "med14": "the median of the last 14 days",
           "ew7": "a 7-day average weighted toward the latest days"}
OUTAGE_CSV = "balancing-outages.csv"
TRACK_MIN = 14                  # 実際に出した見通しの成績の1文を出し始める数（行の数 track.n と、あすの見通しを比べた受渡日の数の両方）
INK, MUTE = "#222B3A", "#555E6E"
PAST_COL = "#6E7683"            # 前の日の時点の見通し（図に重ねる色）
FUEL_COL = {"揚水": "#97A616", "火力": "#7A8AA8", "原子力": "#7A1020", "その他": "#C9CED8"}      # 市場の色を使わない（月報・速報の図の FUEL_COL と同じ）
KEY_COL = "#5F646D"             # 種類ごとに色が違う図の、共通の見出しの見本（形と濃さだけを言う）
KON = "#1F2A48"                 # 紺: 必要量・画面の操作
SAT_COL, SUN_COL = "#1D4ED8", "#C81E1E"      # 日付の字（土曜／日曜と祝日）
FUEL_LOW = {"揚水": "pumped hydro", "火力": "thermal", "原子力": "nuclear", "その他": "other"}
SHORT_JA = {"北海道": "北海道", "東北": "東北", "東京": "東京", "中部": "中部", "北陸": "北陸", "関西": "関西", "中国": "中国", "四国": "四国", "九州": "九州"}
SHORT_EN = {"北海道": "HKD", "東北": "THK", "東京": "TKY", "中部": "CBU", "北陸": "HKR", "関西": "KNS", "中国": "CGK", "四国": "SKK", "九州": "KYS"}
SKY_WORDS = (("sun", ("晴",)), ("cloud", ("くもり", "曇")), ("rain", ("雨",)), ("snow", ("雪",)))
SKY_JA = {"sun": "晴", "cloud": "曇", "rain": "雨", "snow": "雪"}
SKY_EN = {"sun": "Sun", "cloud": "Cloud", "rain": "Rain", "snow": "Snow"}
WSCSS = """
#schedule h3{margin-top:26px}
.fl-leadw{font-size:.92rem;line-height:1.75;color:var(--text-2);margin:-6px 0 12px}
.fl-why{margin-top:8px;padding-top:6px;border-top:1px dashed #D9DCE3;font-size:.8rem;line-height:1.55;color:var(--text-2)}
.fl-why .h{font-size:.76rem;font-weight:800;color:var(--navy);margin:5px 0 3px}
.fl-why .h small{font-weight:400;color:var(--text-3)}
.fl-why ul{list-style:none;margin:0;padding:0}
.fl-why li{margin:0 0 4px}
.fl-why i{font-style:normal;display:inline-block;font-size:.7rem;font-weight:700;color:#fff;background:#1F2A48;border-radius:4px;padding:0 5px;margin-right:5px;line-height:1.55;white-space:nowrap}
.fl-why ul.w i{background:#5C6B8A}
.fl-wn{margin:10px 0 6px;padding:10px 14px;border-left:4px solid #5C6B8A;background:#F6F7FA;border-radius:0 10px 10px 0;font-size:.9rem;line-height:1.7}
.fl-wn .h{font-weight:800;color:var(--navy);margin:0 0 4px;font-size:.88rem}
.fl-wn ul{margin:0;padding-left:1.1em}
.fl-wn li{margin:0 0 4px}
.fl-m{display:flex;flex-wrap:wrap;gap:10px 20px;align-items:flex-start;margin:8px 0 6px}
.fl-mg{flex:1 1 300px;max-width:470px;min-width:0}
.fl-mt{flex:1 1 240px;min-width:0;font-size:.92rem;line-height:1.75}
.fl-mt p{margin:0 0 8px}
.fl-mg svg,.fl-mt svg{display:block;width:100%;height:auto;background:#fff;border:1px solid var(--border);border-radius:8px}
.fl-mt svg{max-width:470px;margin:0 0 8px}
.fl-mg .fl-alg,.fl-mt .fl-alg{margin:4px 0 8px}
.fl-at{font-size:.78rem;color:var(--text-3);margin:2px 0 6px}
.fl-ao{font-size:.9rem;font-weight:700;color:var(--navy);margin:4px 0 8px}
.fl-hl [data-area]{transition:opacity .15s}
.fl-nw{margin:6px 0;padding-left:1.1em}
.fl-nw li{margin:0 0 10px;line-height:1.7}
.fl-nw .s{display:block;font-size:.88rem;color:var(--text-2)}
"""   # 理由の札と、材料の図の見た目（見通しの段がある日だけ足す）


def smd(iso, lang, ref=None):
    """図の中の短い日付: 11/29・Nov 29。ref（今日）と年が違う日は年を付ける（2027/9/20・Sep 20, 2027）。"""
    dt = datetime.date.fromisoformat(iso)
    yr = bool(ref) and str(ref)[:4] != iso[:4]
    if lang == "ja":
        return ("%d/" % dt.year if yr else "") + "%d/%d" % (dt.month, dt.day)
    return "%s %d" % (MONTHS_EN[dt.month - 1][:3], dt.day) + (", %d" % dt.year if yr else "")


def mdy(iso, lang, ref):
    """文の中の日付: 12月1日・Dec 1。ref（今日）と年が違う日は年を付ける（2027年9月20日・Sep 20, 2027）。"""
    yr = str(ref)[:4] != iso[:4]
    if lang == "ja":
        return ("%s年" % iso[:4] if yr else "") + md_ja(iso)
    return md_en(iso) + (", %s" % iso[:4] if yr else "")


def tw(s, fs):
    """字の幅の見積もり（全角＝fs・半角＝0.56×fs）。図の中で字がはみ出さないように使う。"""
    return sum(fs if ord(ch) > 0x2E7F else fs * 0.56 for ch in str(s))


def clip_w(s, fs, maxw):
    s = str(s)
    if tw(s, fs) <= maxw:
        return s
    while s and tw(s + "…", fs) > maxw:
        s = s[:-1]
    return s + "…"


def st(x, y, s, fs=10, fill=INK, a="", fw=""):
    return '<text x="%.1f" y="%.1f" font-size="%s" fill="%s"%s%s>%s</text>' % (
        x, y, fs, fill, ' text-anchor="%s"' % a if a else "", ' font-weight="%s"' % fw if fw else "", esc(s))


def tipped(shape, tip):
    """図形（閉じていないタグ「<rect …」）に、小さな札の字（<title>。data-tip は印だけ＝頁を軽く）を付けて閉じる。台本が動けば押した時にも出る。"""
    return '%s data-tip=""><title>%s</title></%s>' % (shape, esc(tip), shape.split(" ", 1)[0][1:])


def svg_wrap(w, h, label, inner):
    return '<svg viewBox="0 0 %d %d" class="fl-svg" role="img" aria-label="%s">%s</svg>' % (w, int(math.ceil(h)), esc(label), "".join(inner))


def nice_top(v):
    """目盛りの上と刻み（頁の台本の nice と同じ決め方）。"""
    for s in (0.1, 0.2, 0.25, 0.5, 1, 2, 2.5, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000, 20000, 25000, 50000):
        if v / s <= 5:
            return math.ceil(v / s - 1e-9) * s, s
    return math.ceil(v / 100000.0) * 100000, 100000


def num_ok(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and not (isinstance(v, float) and math.isnan(v))


def dig(x, *keys):
    """入れ子の辞書を順にたどる。途中が辞書でなければ None（形の違う入力で落ちない）。"""
    for k in keys:
        if not isinstance(x, dict):
            return None
        x = x.get(k)
    return x


def is_day(v):
    return isinstance(v, str) and bool(re.match(r"^\d{4}-\d{2}-\d{2}$", v))


def at_note(label_ja, label_en, iso, lang):
    """材料の時点（図の脇に小さく書く＝古い物を今の物として出さない）。読めなければ ""。"""
    day, t = hm_of(iso)
    if not day:
        return ""
    return '<p class="fl-at">%s</p>' % esc(("時点: %s %s %s 取得" % (label_ja, md_ja(day), t)) if lang == "ja" else "As of: %s fetched %s, %s" % (label_en, md_en(day), t))


# ---- 理由（札ごと）
def period_of(S, today):
    """その札が出している期間（あす〜出している最後の週の終わり）。何も出していなければ None。"""
    if not (S.get("tom") or S.get("weeks")):
        return None
    start = (datetime.date.fromisoformat(today) + datetime.timedelta(days=1)).isoformat()
    if _TW["mix"] and _TW["own"] and is_day(_TW["first"]):
        start = _TW["first"]
    return start, (S["weeks"][-1][0].get("to") or start) if S.get("weeks") else start


def res_delta(d, L, c, a):
    """あすの見通しが、いまの水準（足し引き前）から電気の余裕などの足し引きでどれだけ動いたか。返り: (水準, あす) か None。
    全国＝見通しの計算が出す base と あすの mid。管区＝足し引きは「あす」にだけ効く作りで、2日目の値＝水準（2日目が平日で、あすも平日のときだけ。休日の足し引きが混じる日は出さない）。"""
    o = outlook_of(d)
    dd = (o.get("daily") or {}).get(c) or {}
    fc = dd.get("fcst") or []
    if len(fc) < 2:
        return None
    if a == NAT:
        pr = (fc[0] or {}).get("price") or {}
        b, t = pr.get("base"), pr.get("mid")
    else:
        days = ((((L.get("area") or {}).get(c) or {}).get(a) or {}).get("days")) or []
        if len(days) < 2 or fc[0].get("holiday") or fc[1].get("holiday"):
            return None
        t = ((days[0] or {}).get("price") or {}).get("mid")
        b = ((days[1] or {}).get("price") or {}).get("mid")
    if not (num_ok(b) and num_ok(t)) or abs(t - b) < 0.05:
        return None
    return b, t


def holiday_gap(d, L, c, a):
    """休日の足し引きが採られている商品で、日ごとの見通しの数字で、土日・祝日が平日よりどれだけ低いか（円・正＝休日が低い）。無ければ None。"""
    o = outlook_of(d)
    dd = (o.get("daily") or {}).get(c) or {}
    if "cal_off" not in ((dd.get("method") or {}).get("adj") or []):
        return None
    hol = {f.get("date"): bool(f.get("holiday")) for f in (dd.get("fcst") or [])}
    if a == NAT:
        days = [(f.get("date"), (f.get("price") or {}).get("mid")) for f in (dd.get("fcst") or [])]
    else:
        days = [(x.get("date"), (x.get("price") or {}).get("mid")) for x in ((((L.get("area") or {}).get(c) or {}).get(a) or {}).get("days") or [])]
    wk = [v for dt, v in days if num_ok(v) and hol.get(dt) is False]
    ho = [v for dt, v in days if num_ok(v) and hol.get(dt) is True]
    if not wk or not ho:
        return None
    g = sum(wk) / len(wk) - sum(ho) / len(ho)
    return g if abs(g) >= 0.05 else None


def base_value(d, L, c, a):
    """いまの水準（式の土台）の値（円）。全国＝見通しの計算が出す値。管区＝足し引きが無い商品では「あす」の値と同じ（管区の土台に全国の足し引きの割合を掛ける作りのため）。
    足し引きがある商品の管区は、土台の値が入力に無いので None（数字を言わない）。"""
    o = outlook_of(d)
    dd = (o.get("daily") or {}).get(c) or {}
    if a == NAT:
        v = (((dd.get("fcst") or [{}])[0] or {}).get("price") or {}).get("base")
        return v if num_ok(v) else None
    if ((dd.get("method") or {}).get("adj") or []) or (((L.get("area_adj") or {}).get(c) or {}).get(a)):
        return None
    v = ((((((L.get("area") or {}).get(c) or {}).get(a) or {}).get("days") or [{}])[0] or {}).get("price") or {}).get("mid")
    return v if num_ok(v) else None


def table_switch(L, c, a, per):
    """出している期間に入る、必要量の表の月替わり（その商品・その管区）。返り: (日, 差 MW) か None。表の無い商品（オフライン枠・三次②）は None。"""
    rows = ((L.get("table") or {}).get(c) or {}).get(a) or []
    tv = {x.get("month"): x.get("mw") for x in rows if isinstance(x, dict) and re.match(r"^\d{4}-\d{2}$", x.get("month") or "")}
    months = sorted(tv)
    for i in range(1, len(months)):
        day = months[i] + "-01"
        if per[0] <= day <= per[1] and num_ok(tv[months[i]]) and num_ok(tv[months[i - 1]]):
            return day, tv[months[i]] - tv[months[i - 1]]
    return None


def why_card(d, L, lang, c, a, S):
    """1つの札の理由（決まった型）。返り: (HTML, {その札に出た「気をつける予定」の種類})。式に入っている物（決め方）と、式に入れていない予定を分けて書く。"""
    J = lang == "ja"
    o = outlook_of(d)
    today = o["made_on"]
    m = (((o.get("daily") or {}).get(c) or {}).get("method")) or {}
    sh = ((L.get("show") or {}).get(c) or {}).get(a) or {}
    ctx = o.get("context") if isinstance(o.get("context"), dict) else {}
    per = period_of(S, today)
    ins, outs, kinds = [], [], set()
    evs = why_events_ahead(d, c, a, S, lang)         # 束に出来事の理由が在れば、札の頭に出す
    need_said = any(r.get("type") == "need" for r in evs)
    # 決め方: いまの水準
    bn = (BASE_JA.get(m.get("base")) or m.get("base_ja") or "いまの値段") if J else (BASE_EN.get(m.get("base")) or "the recent level")
    bv = base_value(d, L, c, a)
    if bn:
        if J:
            ins.append(("もとの値段", "%s%sくらいが、これからも続くと見ています。" % (bn, "（%s円）" % _r(bv) if bv is not None else "")))
        else:
            ins.append(("Starting point", "We expect prices to stay around %s%s." % (bn, " (%s yen)" % _r(bv) if bv is not None else "")))
    stx = why_story(why_of(d), c, a, lang) if a != NAT else ""      # いまの水準の訳（管区ごとの訳が束に在る日だけ。直近7日の、売りの札の訳と値段の訳）
    if stx:
        ins.append(("いまの理由" if J else "Why now", stx))
    # 決め方: 採った足し引き
    labs = {x.get("key"): x for x in (m.get("adj_labels") or []) if isinstance(x, dict)}
    for k in (m.get("adj") or []):
        if k == "cal_off":
            g = holiday_gap(d, L, c, a)
            if g is None:
                ins.append(("休日", "土日・祝日の分を足し引きしています。") if J else ("Holidays", "Weekends and holidays are adjusted for."))
            elif J:
                ins.append(("休日", "土日・祝日は平日より約%s円%sく見ています。%s。" % (
                    _r(abs(g), 1), "低" if g > 0 else "高",
                    "三次調整力②は、休日に売り手の申し込みが多くなって安くなる動きが続いています" if (c == "3-2" and g > 0) else "過去の試しで、休日の分を入れると外れが小さくなったためです")))
            else:
                ins.append(("Holidays", "Weekends and holidays are set about %s yen %s than weekdays. %s." % (
                    _r(abs(g), 1), "lower" if g > 0 else "higher",
                    "For tertiary reserve 2, more has kept being offered on holidays, so prices have kept falling" if (c == "3-2" and g > 0) else
                    "Adding the holiday effect reduced errors in past tests")))
        elif k in ("res_p32", "res_p_multi"):
            rd = res_delta(d, L, c, a) if (S.get("tom") and (a == NAT or not (((L.get("area_adj") or {}).get(c) or {}).get(a)))) else None
            if J:
                tx = ("電気の余裕が小さい日（広域予備率が10%を切る時間が多い日）は、決まりで、送配電会社が買う量が減ります。その分を、見通しに入れています。" if k == "res_p32" else
                      "電気の余裕が小さい時間（広域予備率が10%を切る時間）がどれだけあるかと、ほかの待機の種類の値段の動きを見て、あすの値段を足し引きしています。")
                if rd:
                    tx += "あすは、もとの値段の%s円より%s円%s、%s円と見ています。" % (_r(rd[0]), _r(abs(rd[1] - rd[0])), "高い" if rd[1] > rd[0] else "安い", _r(rd[1]))
                ins.append(("電気の余裕", tx))
            else:
                tx = ("On days with many 30-minute periods where the spare electricity supply (the wide-area reserve margin) is below 10%, the rules cut the volume the grid company buys. That effect is included." if k == "res_p32" else
                      "Tomorrow's value is adjusted using how many 30-minute periods have spare electricity supply (the wide-area reserve margin) below 10%, and how prices of other types of standby are moving.")
                if rd:
                    tx += " For tomorrow we expect %s yen, %s yen %s than the starting point of %s yen." % (_r(rd[1]), _r(abs(rd[1] - rd[0])), "higher" if rd[1] > rd[0] else "lower", _r(rd[0]))
                ins.append(("Spare supply", tx))
        else:
            x = labs.get(k) or {}
            if x.get("label") and x.get("label_en"):          # 日英の名前がそろった材料だけ（1対1を守る）
                ins.append(("足し引き", "「%s」の分を足し引きしています。過去の試しで、入れると外れが小さくなったためです。" % x["label"]) if J else
                           ("Adj.", "Adjusted for “%s”. It reduced errors in past tests." % x["label_en"]))
    if a != NAT and (((L.get("area_adj") or {}).get(c) or {}).get(a)):
        aks = [k for k in ((L.get("area_adj") or {}).get(c) or {}).get(a) if isinstance(k, str)]
        rd = res_delta(d, L, c, a) if (S.get("tom") and any("res_p" in k for k in aks)) else None
        if J:
            bits_a = []
            if any("res_p" in k for k in aks):
                bits_a.append("この管区の電気の余裕（広域予備率）")
            if any("cal_off" in k for k in aks):
                bits_a.append("休日")
            tx = ("この管区だけの足し引きも入れています（見ているのは、%s）。" % "・".join(bits_a)) if bits_a else "この管区だけの足し引きも入れています。"
            if rd:
                tx += "あすは、もとの値段の%s円より%s円%s、%s円と見ています。" % (_r(rd[0]), _r(abs(rd[1] - rd[0])), "高い" if rd[1] > rd[0] else "安い", _r(rd[1]))
            tx += "過去の試しで外れが小さくなったものです。"
            ins.append(("足し引き", tx))
        else:
            bits_a = []
            if any("res_p" in k for k in aks):
                bits_a.append("this area's spare supply (reserve margin)")
            if any("cal_off" in k for k in aks):
                bits_a.append("holidays")
            tx = ("An adjustment specific to this area is also included, based on %s." % " and ".join(bits_a)) if bits_a else "An adjustment specific to this area is also included."
            if rd:
                tx += " For tomorrow we expect %s yen, %s yen %s than the starting point of %s yen." % (_r(rd[1]), _r(abs(rd[1] - rd[0])), "higher" if rd[1] > rd[0] else "lower", _r(rd[0]))
            tx += " It reduced errors in past tests."
            ins.append(("Adj.", tx))
    # 決め方: 幅（過去の試しで、同じ長さの見通しの何割が幅の中に入ったか。週の割合は重なる起点を全部数えた値なので「◯回のうち」とは言わない）
    bits = []
    n1, c1, nw, cw = sh.get("n_tomorrow"), sh.get("cover_tomorrow"), sh.get("n_indep_w1"), sh.get("cover_w1")
    if S.get("tom") and num_ok(n1) and num_ok(c1) and n1 > 0:
        bits.append(("%sの見通しは、%d回の試しのうち約%d割が幅の中に入りました" % (tw_name(lang), n1, round(c1 * 10))) if J else "For %s outlook, about %d in 10 of %d past tests fell inside the range" % ("tomorrow’s" if tw_is_tom() else "the next-day", round(c1 * 10), n1))
    if S.get("weeks") and num_ok(nw) and num_ok(cw) and nw > 0:
        bits.append(("1週間の見通しは、重ならない%d回分の試しのうち約%d割が幅の中に入りました" % (nw, round(cw * 10))) if J else "For the one-week outlook, about %d in 10 of %d non-overlapping 7-day periods fell inside the range" % (round(cw * 10), nw))
    if bits:
        ins.append(("幅", "幅は、過去の試しの外れ方から決めています。値段の上限を超える分は、上限で切っています。%s。" % "。".join(bits)) if J else
                   ("Range", "The range comes from the errors in past tests and is cut off at the upper price limit. %s." % ". ".join(bits)))
    # 気をつける予定（式に入れていない）
    if per:
        sw = table_switch(L, c, a, per)
        if sw:
            kinds.add("table")
            if not need_said:
                outs.append((smd(sw[0], lang), ("%sに必要量が替わります。%sのこの待機の種類の変わり幅は %s です。" % (md_ja(sw[0]), "全国" if a == NAT else "この管区", sgn(sw[1], 0, "MW"))) if J else
                             "The required volume changes on %s. For this type of standby in %s, the change is %s." % (md_en(sw[0]), "Japan" if a == NAT else "this area", sgn(sw[1], 0, " MW"))))
        nx = ctx.get("need_next_change") or {}
        if nx.get("code") == c and re.match(r"^\d{4}-\d{2}-\d{2}$", nx.get("effective_from") or "") and per[0] <= nx["effective_from"] <= per[1] and not sw:
            kinds.add("table")
            pub = nx.get("published") if re.match(r"^\d{4}-\d{2}-\d{2}$", nx.get("published") or "") else None
            if not need_said:
                outs.append((smd(nx["effective_from"], lang), ("%sに、必要量が新しい版に替わります%s。" % (md_ja(nx["effective_from"]), "（%s公表）" % md_ja(pub) if pub else "")) if J else
                             "On %s the required volume switches to a new version%s." % (md_en(nx["effective_from"]), " (published %s)" % md_en(pub) if pub else "")))
    if c == "1-1" and a != NAT:
        fs = ((ctx.get("seat") or {}).get(a) or {}).get("full_share_mtd")
        if num_ok(fs) and round(fs * 100) >= 1:
            kinds.add("seat")
            outs.append(("蓄電池向けの枠" if J else "Battery category", ("この管区の蓄電池向けの枠は、今月、30分ごとの区切りの%d%%で埋まっていました。" % round(fs * 100)) if J else
                         "In this area, the battery category was full in %d%% of 30-minute periods this month." % round(fs * 100)))
    if _TW["mix"] and _TW["own"]:                        # 種類ごとに日が違う日は「あす」と言わない
        sw = (("あすは、", "%sは、" % tw_day(lang)), ("あすの値段", "%sの値段" % tw_name(lang))) if J else \
            (("For tomorrow we expect", "For %s we expect" % tw_day(lang)), ("Tomorrow's value", "The next-day value"))
        for x, y in sw:
            ins = [(k, t.replace(x, y)) for k, t in ins]
    if not ins and not outs and not evs:
        return "", kinds
    li = lambda rows: "".join("<li><i>%s</i>%s</li>" % (esc(k), esc(t)) for k, t in rows)  # noqa: E731
    h = ['<div class="fl-why">']
    if evs:                                          # 決まっている予定（出来事）と、過去に確かめた大きさ。札の理由の頭に出す
        rows = [((smd(r["when"], lang, today) if is_day(r.get("when")) else ("予定" if J else "Event")), r[lang].strip()) for r in evs]
        h.append('<p class="h">%s <small>%s</small></p><ul>%s</ul>' % (esc("理由（決まっている予定）" if J else "Why (what is already scheduled)"),
                                                                      esc("（過去の日で確かめた大きさつき。先の値段は言い切れません）" if J else "(with what past data showed; not a price call)"), li(rows)))
    if ins:
        h.append('<p class="h">%s</p><ul>%s</ul>' % (esc("理由（見通しの決め方）" if J else "Why (how it is set)"), li(ins)))
    if outs:
        h.append('<p class="h">%s <small>%s</small></p><ul class="w">%s</ul>' % (esc("気をつける予定" if J else "Watch"), esc("（式には入れていません）" if J else "(not in the formula)"), li(outs)))
    h.append("</div>")
    return "".join(h), kinds


def pumped_in(ctx, a, per):
    """出している期間に掛かる、揚水の停止の計画（200MW 以上・その管区。全国は全部）。号機ごとに1つ。返り: [{plant, unit, area, mw, start, end}]（大きい順）。"""
    by = {}
    units = dig(ctx, "outages", "units")
    for b in (units if isinstance(units, list) else []):
        if not isinstance(b, dict) or b.get("fuel") != "揚水" or b.get("kind") != "計画停止" or not num_ok(b.get("mw")) or not is_day(b.get("start")):
            continue
        if not isinstance(b.get("area"), str) or b["area"] not in AREA_SLUG or not all(isinstance(b.get(k), str) for k in ("plant", "unit") if b.get(k) is not None):
            continue
        end = b.get("end_planned") if is_day(b.get("end_planned")) else None
        if (a != NAT and b["area"] != a) or b["start"] > per[1] or (end or "9999") < per[0]:
            continue
        k = (b.get("plant") or "", b.get("unit") or "", b["area"])
        x = by.get(k)
        if not x:
            by[k] = {"plant": k[0], "unit": k[1], "area": k[2], "mw": b["mw"], "start": b["start"], "end": end}
        else:                                           # 同じ号機の重なった登録は、いちばん早い始まり〜いちばん遅い終わり・大きい出力
            x["mw"] = max(x["mw"], b["mw"])
            x["start"] = min(x["start"], b["start"])
            x["end"] = None if (x["end"] is None or not end) else max(x["end"], end)
    return sorted(by.values(), key=lambda x: (-x["mw"], x["start"], x["plant"], x["unit"]))


def watch_notes(d, L, lang, a, S, kinds):
    """管区の札の下の「気をつける予定」の読み方（札に出た種類の説明を1回ずつ）と、その管区の揚水の停止の計画。式に入れていない物だけ。返り: HTML か ""。"""
    J = lang == "ja"
    o = outlook_of(d)
    ctx = o.get("context") if isinstance(o.get("context"), dict) else {}
    pers = [p for p in (period_of(s, o["made_on"]) for s in S.values()) if p]
    if not pers:
        return ""
    per = (min(p[0] for p in pers), max(p[1] for p in pers))
    li = []
    if "table" in kinds:
        li.append("必要量が替わる日: 必要量は、送配電会社が、これだけの待機が要ると決めた量です。この日から、送配電会社が買う量も替わります。見通しは、いまの値段が続くと考えて出しています。だから、この日の前後は外れやすくなります。" if J else
                  "Required volume change: the required volume is what the grid company says it needs in standby. The volume the grid company buys changes exactly on the announced date. "
                  "Around that date the outlook is more likely to miss, because it assumes the current level continues.")
    pm = pumped_in(ctx, a, per)
    if pm:
        x = pm[0]
        t0 = o["made_on"]
        rng = ("%s〜%s" % (mdy(x["start"], lang, t0), mdy(x["end"], lang, t0) if x.get("end") else "未定")) if J else "%s–%s" % (mdy(x["start"], lang, t0), mdy(x["end"], lang, t0) if x.get("end") else "open")
        tot = sum(p["mw"] for p in pm)
        if a == NAT:
            t = ("揚水発電所の停止の計画: この期間に掛かる物が、全国で%d基、合わせて%sあります（200MW以上）。揚水発電所が止まると、その管区で送配電会社が市場で買う量が増えることがあります。中部と関西で確かめた動きです。" % (len(pm), mw(tot))) if J else \
                ("Planned pumped hydro outages: %d units, %s in total across Japan overlap this period (200 MW or more). When pumped hydro stops, the volume the grid company buys in the market in that area can rise. We saw this in Chubu and Kansai." % (
                    len(pm), mw(tot).replace("MW", " MW")))
        else:
            nm = (x["plant"] + ("" if x["unit"] in ("", "単独") else " " + x["unit"])).strip()
            t = ("揚水発電所の停止の計画: %s（%s）が、%sに止まる計画です%s。揚水発電所が止まると、送配電会社が市場で買う量が増えることがあります。中部と関西で確かめた動きです。" % (
                nm, mw(x["mw"]), rng, "（ほかに%d基・合わせて%s）" % (len(pm) - 1, mw(tot)) if len(pm) > 1 else "")) if J else \
                ("Planned pumped hydro outage: a %s unit in this area (%s)%s. When pumped hydro stops, the volume the grid company buys in the market can rise. We saw this in Chubu and Kansai." % (
                    mw(x["mw"]).replace("MW", " MW"), rng, "; %d more units, %s in total" % (len(pm) - 1, mw(tot).replace("MW", " MW")) if len(pm) > 1 else ""))
        if clean_ok(t):
            li.append(t)
    if "seat" in kinds:
        li.append("蓄電池向けの枠（一次調整力）: 枠が埋まった管区では、同じ管区の申し込みどうしで、枠を取り合います。" if J else
                  "Battery category (primary reserve): where an area’s battery category is full, offers in the same area compete for it.")
    if not li:
        return ""
    return '<div class="fl-wn"><p class="h">%s</p><ul>%s</ul></div>' % (
        esc(("%sで気をつける予定（見通しの式には入れていません）" % area_name(a, lang)) if J else "What to watch in %s (not in the outlook formula)" % area_name(a, lang)),
        "".join("<li>%s</li>" % esc(x) for x in li))


# ---- 材料の図（頁に書く SVG・表にしない）
def outage_lanes(og, today, n_each=10, n_all=20):
    """停止の横棒に出す号機: 今日〜14日先に掛かる停止（入力は200MW以上）を号機ごとに1本にまとめ（重なる登録は1つの棒に）、揚水とそれ以外を大きい順に n_each 本ずつ
    （片方が少なければ他方を足して n_all 本まで）。揚水を分けるのは、大きい順だけだと火力で埋まって揚水が1本も出ないため。返り: (揚水, それ以外, 全部の号機, 窓の終わり)。"""
    win = og.get("window") if isinstance(og.get("window"), list) else []
    end = win[1] if (len(win) == 2 and is_day(win[1]) and today <= win[1] <= (datetime.date.fromisoformat(today) + datetime.timedelta(days=21)).isoformat()) else \
        (datetime.date.fromisoformat(today) + datetime.timedelta(days=14)).isoformat()
    far = "9999-12-31"
    by = {}
    for b in (og.get("units") if isinstance(og.get("units"), list) else []):
        if not isinstance(b, dict):
            continue
        s, e = b.get("start"), b.get("end_planned")
        e = e if is_day(e) else far                      # 復旧の予定が無い・読めない＝未定として端まで
        if not is_day(s) or s > end or e < today or not num_ok(b.get("mw")) or not isinstance(b.get("area"), str) or b["area"] not in AREA_SLUG:
            continue
        if not all(isinstance(b.get(k), str) for k in ("plant", "unit") if b.get(k) is not None):
            continue
        fuel = b.get("fuel") if (isinstance(b.get("fuel"), str) and b.get("fuel") in FUEL_COL) else "その他"
        k = (b.get("plant") or "", b.get("unit") or "", b["area"], fuel)
        ln = by.setdefault(k, {"plant": k[0], "unit": k[1], "area": k[2], "fuel": fuel, "mw": 0.0, "kinds": set(), "raw": []})
        ln["mw"] = max(ln["mw"], b["mw"])
        ln["kinds"].add(b.get("kind") or "")
        ln["raw"].append((s, e))
    lanes = []
    for ln in by.values():
        segs = []
        for s, e in sorted(ln["raw"]):
            if segs and s <= segs[-1][1]:
                segs[-1][1] = max(segs[-1][1], e)
            else:
                segs.append([s, e])
        ln["segs"] = [(s, None if e == far else e) for s, e in segs]
        ln["derate"] = bool(ln["kinds"]) and ln["kinds"] <= {"出力低下"}
        lanes.append(ln)
    big = lambda l: (-l["mw"], l["segs"][0][0], l["plant"], l["unit"])  # noqa: E731
    P = sorted([l for l in lanes if l["fuel"] == "揚水"], key=big)
    Q = sorted([l for l in lanes if l["fuel"] != "揚水"], key=big)
    np_, nq = min(len(P), n_each), min(len(Q), n_each)
    spare = n_all - np_ - nq
    if spare > 0:
        add = min(spare, len(P) - np_)
        np_, spare = np_ + add, spare - add
        nq += min(spare, len(Q) - nq)
    first = lambda l: (max(l["segs"][0][0], today), -l["mw"], l["plant"], l["unit"])  # noqa: E731
    return sorted(P[:np_], key=first), sorted(Q[:nq], key=first), sorted(lanes, key=first), end


def lane_text(ln, lang, today, end):
    """棒の脇の字と、小さな札の字。英語の頁には発電所の名前（日本語）を出さない。"""
    J = lang == "ja"
    per = ("・" if J else "; ").join(("%s〜%s" % (smd(s, lang, today), smd(e, lang, today) if e else "未定")) if J else "%s–%s" % (smd(s, lang, today), smd(e, lang, today) if e else "open") for s, e in ln["segs"])
    if J:
        nm = (ln["plant"] + ("" if ln["unit"] in ("", "単独") else " " + ln["unit"])).strip()
        tail = "・%s%s" % (mw(ln["mw"]), "（出力低下）" if ln["derate"] else "")
        lab = "%s・%s%s" % (ln["area"], clip_w(nm, 9.5, 322 - tw(ln["area"] + "・" + tail, 9.5)), tail)
        tip = "%s・%s・%s・%s・%s・%s" % (ln["area"], nm, ln["fuel"], mw(ln["mw"]), "出力低下" if ln["derate"] else "計画停止", per)
    else:
        mu = re.search(r"(\d+(?:-\d+)?)\s*号", ln["unit"] or "")
        lab = "%s · %s%s · %s%s" % (AREA_EN[ln["area"]], FUEL_LOW[ln["fuel"]], " · Unit %s" % mu.group(1) if mu else "", mw(ln["mw"]).replace("MW", " MW"), " (derated)" if ln["derate"] else "")
        tip = "%s, %s, %s" % (lab.replace(" · ", ", "), "derating" if ln["derate"] else "planned outage", per)
    return lab, tip


def svg_outages(og, cal, today, lang):
    """発電所の停止の横棒（日付の軸・1本＝1つの号機・色＝種別）。返り: (SVG, 図に出した号機, 全部の号機)。"""
    J = lang == "ja"
    P, Q, lanes, end = outage_lanes(og, today)
    P = [l for l in P if clean_ok(*lane_text(l, "ja", today, end))]
    Q = [l for l in Q if clean_ok(*lane_text(l, "ja", today, end))]
    if not P and not Q:
        return "", [], lanes
    W, L, R = 340, 8, 8
    d0, d1 = datetime.date.fromisoformat(today), datetime.date.fromisoformat(end)
    nd = max(1, (d1 - d0).days + 1)
    dw = (W - L - R) / nd
    X = lambda iso: L + (datetime.date.fromisoformat(iso) - d0).days * dw  # noqa: E731
    H = 32 + (bool(P) + bool(Q)) * 18 + (len(P) + len(Q)) * 25 + 6
    hol = {x.get("date"): x for x in (cal or []) if isinstance(x, dict)}
    out = []
    for i in range(nd):
        dt = d0 + datetime.timedelta(days=i)
        c = hol.get(dt.isoformat())
        off = bool(c.get("holiday")) if c else dt.weekday() >= 5
        if off:
            out.append('<rect x="%.1f" y="27" width="%.1f" height="%.1f" fill="#EEF0F4"/>' % (L + i * dw, dw, H - 31))
        out.append(st(L + (i + 0.5) * dw, 22, str(dt.day), 9, (SAT_COL if dt.weekday() == 5 and not (c or {}).get("name") else SUN_COL) if off else MUTE, "middle", 700 if i == 0 else ""))
        if i == 0 or dt.day == 1:
            out.append(st(L + i * dw + 1, 10, ("%d月" % dt.month) if J else MONTHS_EN[dt.month - 1][:3], 9.5, INK, "", 700))
    out.append('<line x1="%d" x2="%d" y1="27" y2="27" stroke="#9AA3B5" stroke-width="1"/>' % (L, W - R))
    out.append('<line x1="%.1f" x2="%.1f" y1="27" y2="%.1f" stroke="%s" stroke-dasharray="3 3" stroke-width="1"/>' % (L + 0.5, L + 0.5, H - 4, INK))
    y = 30
    for grp, ttl, col in ((P, "揚水" if J else "Pumped hydro", FUEL_COL["揚水"]), (Q, "火力・原子力ほか" if J else "Thermal, nuclear and other", FUEL_COL["火力"])):
        if not grp:
            continue
        out.append(st(L + 4, y + 13, ttl, 10.5, INK, "", 700))
        y += 18
        for ln in grp:
            lab, tip = lane_text(ln, lang, today, end)
            g, xs = ['<g data-area="%s">' % AREA_SLUG[ln["area"]]], []
            for s, e in ln["segs"]:
                a_, b_ = max(s, today), min(e or end, end)
                if a_ > end or b_ < today:
                    continue
                x0, x1 = X(a_), X(b_) + dw
                xs.append(x0)
                g.append(tipped('<rect x="%.1f" y="%.1f" width="%.1f" height="7" rx="2" fill="%s"%s class="fl-ob2"' % (
                    x0, y + 13, max(3.0, x1 - x0 - 1), FUEL_COL[ln["fuel"]], ' fill-opacity="0.5"' if ln["derate"] else ""), tip))
            lx = max(L + 4, min(xs[0] if xs else L + 4, W - R - tw(lab, 9.5)))
            g.append(st(lx, y + 9.5, lab, 9.5, INK))
            out.append("".join(g) + "</g>")
            y += 25
    return svg_wrap(W, H, "発電所の停止（これから14日）" if J else "Power plant outages over the next 14 days", out), P + Q, lanes


def svg_outage_volume(og, today, lang):
    """停止の量（全国・原子力／火力／揚水の積み上げ・7日前〜14日先・縦の破線＝今日・MW）。"""
    J = lang == "ja"
    kinds = ["原子力", "火力", "揚水"]                 # 下から積む（揚水をいちばん上に＝日ごとの動きが見える）
    days = [x for x in (og.get("daily") or []) if isinstance(x, dict) and re.match(r"^\d{4}-\d{2}-\d{2}$", str(x.get("date")))]
    if not days or not any(num_ok(x.get(k)) for x in days for k in kinds):
        return ""
    W, H, L, R, T, B = 340, 200, 46, 8, 36, 22
    top, stp = nice_top(max(sum(x.get(k) for k in kinds if num_ok(x.get(k))) for x in days) * 1.04 or 1)
    n = len(days)
    bw = (W - L - R) / n
    Y = lambda v: T + (H - T - B) * (1 - v / top)  # noqa: E731
    out = []
    g = 0.0
    while g <= top + 1e-9:
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#E6E8EC" stroke-width="0.7"/>' % (L, W - R, Y(g), Y(g)))
        out.append(st(L - 4, Y(g) + 3.5, format(int(round(g)), ","), 9, INK, "end"))
        g += stp
    out.append(st(4, 30, "MW", 9, MUTE))
    lx = L
    for k in reversed(kinds):
        nm = k if J else {"火力": "Thermal", "揚水": "Pumped hydro", "原子力": "Nuclear"}[k]
        out.append('<rect x="%.1f" y="7" width="10" height="10" fill="%s"/>' % (lx, FUEL_COL[k]) + st(lx + 13, 16, nm, 10))
        lx += 13 + tw(nm, 10) + 12
    ti = None
    for i, x in enumerate(days):
        base = 0.0
        for k in kinds:
            v = x.get(k)
            if not num_ok(v) or v <= 0:
                continue
            tip = ("%s %s %s" % (smd(x["date"], lang), k, mw(v))) if J else "%s: %s, %s" % (smd(x["date"], lang), FUEL_LOW[k], mw(v).replace("MW", " MW"))
            out.append(tipped('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"%s class="fl-ov"' % (
                L + i * bw + 0.8, Y(base + v), bw - 1.6, max(0.5, Y(base) - Y(base + v)), FUEL_COL[k], ' fill-opacity="0.6"' if x["date"] > today else ""), tip))
            base += v
        if x["date"] == today:
            ti = i
    if ti is not None:
        xt = L + (ti + 0.5) * bw
        out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-dasharray="3 3" stroke-width="1"/>' % (xt, xt, T - 8, H - B, INK))
        out.append(st(xt + 3, T - 2, "今日" if J else "Today", 9, INK, "", 700))
    out.append(st(L, H - 7, smd(days[0]["date"], lang), 9.5, INK))
    out.append(st(W - R, H - 7, smd(days[-1]["date"], lang), 9.5, INK, "end"))
    if ti is not None and 3 <= ti <= n - 4:
        out.append(st(L + (ti + 0.5) * bw, H - 7, smd(days[ti]["date"], lang), 9.5, INK, "middle"))
    return svg_wrap(W, H, "発電所の停止の量（全国）" if J else "Generating capacity on outage (Japan)", out)


def svg_pumped_area(og, lang):
    """揚水の停止の量（エリアごと・これから7日の平均・MW）。"""
    J = lang == "ja"
    by = og.get("by_area_next7") or {}
    vals = [(a, (by.get(a) or {}).get("揚水")) for a in AREAS9]
    if not any(num_ok(v) and v > 0 for _, v in vals):
        return ""
    W, H, L, R, T, B = 340, 150, 38, 8, 14, 22
    top, stp = nice_top(max(v for _, v in vals if num_ok(v)) * 1.18 or 1)
    Y = lambda v: T + (H - T - B) * (1 - v / top)  # noqa: E731
    out = []
    g = 0.0
    while g <= top + 1e-9:
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#E6E8EC" stroke-width="0.7"/>' % (L, W - R, Y(g), Y(g)))
        out.append(st(L - 4, Y(g) + 3.5, format(int(round(g)), ","), 9, INK, "end"))
        g += stp
    gw = (W - L - R) / len(vals)
    for i, (a, v) in enumerate(vals):
        cx = L + gw * (i + 0.5)
        gp = ['<g data-area="%s">' % AREA_SLUG[a]]
        if num_ok(v):
            tip = ("%s 揚水発電所の停止 %s（これから7日の平均）" % (a, mw(v))) if J else "%s: pumped hydro on outage, %s (average of the next 7 days)" % (AREA_EN[a], mw(v).replace("MW", " MW"))
            gp.append(tipped('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" class="fl-pa"' % (cx - gw * 0.31, Y(v), gw * 0.62, max(0.5, Y(0) - Y(v)), FUEL_COL["揚水"]), tip))
            gp.append(st(cx, Y(v) - 3, format(int(round(v)), ","), 8.5, INK, "middle", 700))
        gp.append(st(cx, H - 7, SHORT_JA[a] if J else SHORT_EN[a], 9.5, INK, "middle"))
        out.append("".join(gp) + "</g>")
    return svg_wrap(W, H, "揚水発電所の停止の量（管区ごと）" if J else "Pumped hydro on outage by area", out)


def sky_of(text):
    """気象庁の天気の文 → 出てくる順の空の語（晴・曇・雨・雪を2つまで）と、そのつなぎ（→＝のち・/＝時々や一時）。"""
    t = text or ""
    hits = sorted((t.find(w), k) for k, ws in SKY_WORDS for w in ws if t.find(w) >= 0)
    seq = []
    for i, k in hits:
        if not seq or seq[-1][1] != k:
            seq.append((i, k))
    if not seq:
        return [], ""
    join = ("→" if "のち" in t[seq[0][0]:seq[1][0]] else "/") if len(seq) > 1 else ""
    return [k for _, k in seq[:2]], join


def wx_color(diff):
    """最高気温の平年との差（℃・±6で頭打ち）→ ますの色と字の色（0＝白・低い＝青・高い＝赤）。"""
    stops = [(-6, (0x2C, 0x5F, 0x92)), (-3, (0x7F, 0xA6, 0xCC)), (0, (255, 255, 255)), (3, (0xE3, 0x9B, 0x8B)), (6, (0xB8, 0x41, 0x2A))]
    v = max(-6.0, min(6.0, float(diff)))
    rgb = stops[-1][1]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if a <= v <= b:
            t = (v - a) / (b - a)
            rgb = tuple(int(round(ca[i] + (cb[i] - ca[i]) * t)) for i in range(3))
            break
    lum = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) / 255.0
    return "#%02X%02X%02X" % rgb, ("#FFFFFF" if lum < 0.5 else INK)


def svg_weather(wx, lang):
    """天気と気温のます目（9エリア×7日・ます＝天気の言葉と最高気温・色＝最高気温の平年との差）。"""
    J = lang == "ja"
    areas = [a for a in AREAS9 if isinstance(wx.get(a), list) and wx.get(a)]
    dates = sorted({x.get("date") for a in areas for x in wx[a] if isinstance(x, dict) and re.match(r"^\d{4}-\d{2}-\d{2}$", str(x.get("date")))})[:7]
    if not areas or not dates:
        return ""
    W, LB, T, rh = 340, (38 if J else 48), 30, 27
    cw = (W - LB - 4) / len(dates)
    H = T + rh * len(areas) + 26
    out = []
    for j, dt in enumerate(dates):
        wd = datetime.date.fromisoformat(dt).weekday()
        out.append(st(LB + (j + 0.5) * cw, 12, smd(dt, lang), 9, INK, "middle", 700))
        out.append(st(LB + (j + 0.5) * cw, 23, WD_JA[wd] if J else WD_EN[wd], 8.5, SAT_COL if wd == 5 else SUN_COL if wd == 6 else MUTE, "middle"))
    for r, a in enumerate(areas):
        by = {x.get("date"): x for x in wx[a] if isinstance(x, dict)}
        y = T + r * rh
        g = ['<g data-area="%s">' % AREA_SLUG[a], st(LB - 4, y + rh / 2 + 3.5, a if J else AREA_EN[a], 9.5 if J else 8.5, INK, "end", 700)]
        for j, dt in enumerate(dates):
            x = by.get(dt)
            if not x:
                continue
            sky, join = sky_of(x.get("weather"))
            tmax, tn = x.get("tmax"), x.get("tmax_norm")
            fill, ink = wx_color(tmax - tn) if (num_ok(tmax) and num_ok(tn)) else ("#EEF0F3", INK)
            words = ((SKY_JA[sky[0]] + (join + SKY_JA[sky[1]] if len(sky) > 1 else "")) if J else SKY_EN[sky[0]]) if sky else "–"
            deg = ("%d℃" if J else "%d°C") % round(tmax) if num_ok(tmax) else ""
            if J:
                tip = "%s %s（%s）%s%s%s%s" % (a, smd(dt, lang), WD_JA[datetime.date.fromisoformat(dt).weekday()], x.get("weather") or "",
                                             "・最高%d℃" % round(tmax) if num_ok(tmax) else "", "（平年%s℃）" % _r(tn, 1) if num_ok(tn) else "",
                                             "・降水確率%d%%" % round(x["pop"]) if num_ok(x.get("pop")) else "")
            else:
                tip = "%s, %s (%s): %s%s%s%s" % (AREA_EN[a], smd(dt, lang), WD_EN[datetime.date.fromisoformat(dt).weekday()],
                                                 (" then " if join == "→" else " / ").join(SKY_EN[k].lower() for k in sky) if sky else "no forecast words",
                                                 ", high %d°C" % round(tmax) if num_ok(tmax) else "", " (normal %s°C)" % _r(tn, 1) if num_ok(tn) else "",
                                                 ", chance of rain %d%%" % round(x["pop"]) if num_ok(x.get("pop")) else "")
            g.append(tipped('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2" fill="%s" stroke="#fff" stroke-width="1" class="fl-wx"' % (
                LB + j * cw, y, cw, rh, fill), tip))
            g.append('<g pointer-events="none">%s%s</g>' % (st(LB + (j + 0.5) * cw, y + 11.5, words, 9.5 if J else 8.5, ink, "middle", 700),
                                                            st(LB + (j + 0.5) * cw, y + 22.5, deg, 9.5, ink, "middle")))
        out.append("".join(g) + "</g>")
    ly = H - 16
    cap = "色＝最高気温の平年との差" if J else "Colour = daily high vs. normal"
    out.append(st(4, ly + 8, cap, 9, MUTE))
    x0 = 4 + tw(cap, 9) + 12
    out.append(st(x0, ly + 8, "−6℃" if J else "−6°C", 9, MUTE))
    x0 += tw("−6℃", 9) + 8
    for k, v in enumerate((-6, -3, 0, 3, 6)):
        out.append('<rect x="%.1f" y="%.1f" width="16" height="9" fill="%s" stroke="#D9DCE3" stroke-width="0.5"/>' % (x0 + k * 16, ly, wx_color(v)[0]))
    out.append(st(x0 + 86, ly + 8, "+6℃" if J else "+6°C", 9, MUTE))
    return svg_wrap(W, H, "天気と気温（9管区・向こう7日）" if J else "Weather and temperature (9 areas, next 7 days)", out)


def svg_calendar(cal, lang):
    """暦の帯（今日から14日・平日／土日／祝日の色）。"""
    J = lang == "ja"
    days = [x for x in (cal or []) if isinstance(x, dict) and re.match(r"^\d{4}-\d{2}-\d{2}$", str(x.get("date")))][:14]
    if not days:
        return ""
    W, L, H = 340, 4, 60
    cw = (W - 2 * L) / len(days)
    out = []
    for i, x in enumerate(days):
        dt = datetime.date.fromisoformat(x["date"])
        wd = dt.weekday()
        cat = "hol" if (x.get("name") or (x.get("holiday") and wd < 5)) else "we" if wd >= 5 else "wd"
        fill, ink = {"wd": ("#F4F5F8", INK), "we": ("#E1E4EA", SAT_COL if wd == 5 else "#C81E1E"), "hol": ("#FBDCDC", "#C81E1E")}[cat]
        kind = {"wd": "平日" if J else "weekday", "we": "土日" if J else "weekend", "hol": (x.get("name") or "祝日") if J else HOLIDAY_EN.get(x.get("name") or "", "public holiday")}[cat]
        tip = "%s %s" % (dw(x["date"], lang), kind)
        if i == 0 or dt.day == 1:
            out.append(st(L + i * cw + 1, 10, ("%d月" % dt.month) if J else MONTHS_EN[dt.month - 1][:3], 9.5, INK, "", 700))
        out.append(tipped('<rect x="%.1f" y="14" width="%.1f" height="30" rx="3" fill="%s" class="fl-cd" data-k="%s"' % (L + i * cw + 1, cw - 2, fill, cat), tip))
        out.append('<g pointer-events="none">%s%s</g>' % (st(L + (i + 0.5) * cw, 25, WD_JA[wd] if J else WD_EN[wd], 8.5 if J else 7.5, ink, "middle"),
                                                        st(L + (i + 0.5) * cw, 38.5, str(dt.day), 10.5, ink, "middle", 700)))
    out.append(st(L + cw / 2, 55, "今日" if J else "Today", 8.5, MUTE, "middle"))
    return svg_wrap(W, H, "暦（今日から14日）" if J else "Calendar (next 14 days)", out)


def reserve_day(rs):
    """広域予備率が10%を切るコマの数が出ている、いちばん近い日。返り: {date, areas} か None。"""
    for x in (rs or {}).get("ahead2") or []:
        if isinstance(x, dict) and re.match(r"^\d{4}-\d{2}-\d{2}$", str(x.get("date"))) and any(num_ok(((x.get("areas") or {}).get(a) or {}).get("n_lt10")) for a in AREAS9):
            return x
    return None


def svg_reserve(rs, lang):
    """広域予備率が10%を切るコマの数（エリアごとの棒・48コマのうち）。"""
    J = lang == "ja"
    x = reserve_day(rs)
    if not x:
        return ""
    ar = x.get("areas") or {}
    ns = max([v.get("n_slots") for v in ar.values() if isinstance(v, dict) and num_ok(v.get("n_slots"))] or [48])
    W, H, L, R, T, B = 340, 160, 26, 8, 28, 22
    Y = lambda v: T + (H - T - B) * (1 - v / ns)  # noqa: E731
    out = [st(4, 15, ("%s・1日の%d区切り（30分ごと）のうち" % (dw(x["date"], "ja"), ns)) if J else "%s, out of %d half-hour periods" % (dw(x["date"], "en"), ns), 10.5, INK, "", 700)]
    for k in range(5):
        g = ns * k / 4.0
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#E6E8EC" stroke-width="0.7"/>' % (L, W - R, Y(g), Y(g)))
        out.append(st(L - 4, Y(g) + 3.5, "%d" % round(g), 9, INK, "end"))
    gw = (W - L - R) / len(AREAS9)
    for i, a in enumerate(AREAS9):
        v = (ar.get(a) or {}).get("n_lt10")
        cx = L + gw * (i + 0.5)
        gp = ['<g data-area="%s">' % AREA_SLUG[a]]
        if num_ok(v):
            tip = ("%s %s 電気の余裕が10%%を切る区切り %d（1日の%d区切りのうち）" % (a, smd(x["date"], lang), v, ns)) if J else "%s, %s: %d of %d half-hour periods below 10%%" % (AREA_EN[a], smd(x["date"], lang), v, ns)
            gp.append(tipped('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#5C6B8A" class="fl-rs"' % (cx - gw * 0.31, Y(v), gw * 0.62, max(0.5, Y(0) - Y(v))), tip))
            gp.append(st(cx, Y(v) - 3, "%d" % v, 9, INK, "middle", 700))
        gp.append(st(cx, H - 7, SHORT_JA[a] if J else SHORT_EN[a], 9.5, INK, "middle"))
        out.append("".join(gp) + "</g>")
    return svg_wrap(W, H, "電気の余裕（広域予備率）が10%を切る30分の区切りの数" if J else "30-minute periods with spare electricity supply (wide-area reserve margin) below 10%", out)


def svg_seat(seat, lang):
    """一次調整力（オフライン枠）の席（今月・エリアごと）: 棒＝席がいっぱいだったコマの割合、点＝平均落札価格÷上限、棒の上の字＝席の量（MW）。"""
    J = lang == "ja"
    rows = [(a, seat.get(a) or {}) for a in AREAS9]
    if not any(num_ok(v.get("full_share_mtd")) for _, v in rows):
        return ""
    W, H, L, R, T, B = 340, 186, 34, 8, 36, 22
    Y = lambda v: T + (H - T - B) * (1 - min(max(v, 0.0), 100.0) / 100.0)  # noqa: E731
    n1, n2 = ("枠が埋まっていた30分の区切りの割合", "値段（平均）÷値段の上限") if J else ("Share of periods with category full", "Average price ÷ cap")
    out = ['<rect x="6" y="7" width="10" height="10" fill="#257de0"/>', st(19, 16, n1, 9.5),
           '<circle cx="%.1f" cy="12" r="4.2" fill="#222B3A"/>' % (30 + tw(n1, 9.5)), st(37 + tw(n1, 9.5), 16, n2, 9.5)]
    for g in (0, 25, 50, 75, 100):
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#E6E8EC" stroke-width="0.7"/>' % (L, W - R, Y(g), Y(g)))
        out.append(st(L - 4, Y(g) + 3.5, "%d%%" % g, 9, INK, "end"))
    gw = (W - L - R) / len(rows)
    for i, (a, v) in enumerate(rows):
        cx = L + gw * (i + 0.5)
        fs, rr, q = v.get("full_share_mtd"), v.get("r_mtd"), v.get("q")
        gp = ['<g data-area="%s">' % AREA_SLUG[a]]
        if num_ok(fs):
            p1 = round(fs * 100)
            tip = (("%s 枠の大きさ %sMW・枠が埋まっていた30分の区切り %d%%" % (a, _r(q, 1) if num_ok(q) else "—", p1)) + ("・値段（平均）÷値段の上限 %d%%" % round(rr * 100) if num_ok(rr) else "")) if J else \
                  (("%s: battery category %s MW, full in %d%% of 30-minute periods" % (AREA_EN[a], _r(q, 1) if num_ok(q) else "—", p1)) + (", average price ÷ price cap %d%%" % round(rr * 100) if num_ok(rr) else ""))
            gp.append(tipped('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#257de0" class="fl-sb"' % (cx - gw * 0.31, Y(p1), gw * 0.62, max(0.8, Y(0) - Y(p1))), tip))
            if num_ok(rr):
                gp.append(tipped('<circle cx="%.1f" cy="%.1f" r="4.2" fill="#222B3A" stroke="#fff" stroke-width="1" class="fl-sd"' % (cx, Y(rr * 100)), tip))
            if num_ok(q):
                gp.append(st(cx, min(Y(p1), Y(rr * 100) if num_ok(rr) else 999) - 7, _r(q, 1), 8.5, MUTE, "middle"))
        gp.append(st(cx, H - 7, SHORT_JA[a] if J else SHORT_EN[a], 9.5, INK, "middle"))
        out.append("".join(gp) + "</g>")
    return svg_wrap(W, H, "一次調整力の、蓄電池向けの枠" if J else "Primary reserve, battery category", out)


def alg(items):
    """図の下の小さな色の見出し（[(色か "", 字)]）。"""
    return '<div class="fl-alg">%s</div>' % "".join(('<span><i style="background:%s"></i>%s</span>' % (c, esc(t))) if c else "<span>%s</span>" % esc(t) for c, t in items)


def area_outage_lines(lanes, lang, by7=None):
    """管区を選んだ時に出す1行（その管区の、これから14日に掛かる200MW以上の停止の数と出力の合計と、止まっている揚水の量＝これから7日の平均）。台本が選んだ管区の行だけ見せる。"""
    J = lang == "ja"
    out = []
    for a, slug in AREA_SLUG.items():
        P = [l for l in lanes if l["area"] == a and l["fuel"] == "揚水"]
        Q = [l for l in lanes if l["area"] == a and l["fuel"] != "揚水"]
        f = lambda xs: (("%d基・%s" % (len(xs), mw(sum(l["mw"] for l in xs)))) if J else "%d units, %s" % (len(xs), mw(sum(l["mw"] for l in xs)).replace("MW", " MW"))) if xs else ("なし" if J else "none")  # noqa: E731
        t = ("%sでこれから14日に掛かる停止（200MW以上）: 揚水発電所 %s／火力・原子力ほか %s" % (a, f(P), f(Q))) if J else \
            "Outages overlapping the next 14 days in %s (200 MW or more): pumped hydro %s; thermal, nuclear and other %s" % (AREA_EN[a], f(P), f(Q))
        v = ((by7 or {}).get(a) or {}).get("揚水")
        if num_ok(v) and v > 0:                         # 横棒に出ない、ずっと止まっている揚水も入った量（その管区のいまの水準）
            t += ("。止まっている揚水発電所の量は、これから7日の平均で%sです。この間ずっと止まっている号機も含みます。" % mw(v)) if J else \
                 ". Pumped hydro on outage averages %s over the next 7 days. This includes units out for the whole period." % mw(v).replace("MW", " MW")
        out.append('<p class="fl-ao" data-area="%s" hidden>%s</p>' % (slug, esc(t)))
    return "".join(out)


def materials(d, L, lang, seat=True):
    """節「これからの予定と、見通しの材料」の、材料の図（発電所の停止・天気と気温・暦・広域予備率・オフライン枠の席）。全部、図（頁に書いた SVG）で、表は置かない。
    材料の無い・古い日は、その図だけ抜ける（入力の outlook.context に無い物は出さない）。1つの図が作れなくても、ほかの図と頁は出る。返り: ([HTML], 図に出した停止の号機, 全部の号機)。"""
    J = lang == "ja"
    o = outlook_of(d)
    ctx = o.get("context") if isinstance(o.get("context"), dict) else {}
    today = o["made_on"]
    base = PATH if J else PATH_EN
    q, shown, lanes = [], [], []

    def block(title, fn):
        try:
            h = fn()
        except Exception as ex:  # noqa: BLE001  1つの図が作れない日は、その図だけ抜く
            print("注: 材料の図（%s）を作れなかった＝その図だけ抜く: %s" % (title, str(ex)[:120]))
            return
        if h:
            q.append("<h3>%s</h3>%s" % (esc(title), h))

    def f_out():
        og = ctx.get("outages") or {}
        if not og.get("units") and not og.get("daily"):
            return ""
        g1, sh, ln = svg_outages(og, ctx.get("calendar"), today, lang)
        shown.extend(sh)
        lanes.extend(ln)
        g2, g3 = svg_outage_volume(og, today, lang), svg_pumped_area(og, lang)
        if not (g1 or g2 or g3):
            return ""
        left = ""
        if g1:
            left = '<div class="fl-mg fl-hl">%s%s%s</div>' % (
                g1, alg([(FUEL_COL["揚水"], "揚水" if J else "Pumped hydro"), (FUEL_COL["火力"], "火力" if J else "Thermal"), (FUEL_COL["原子力"], "原子力" if J else "Nuclear"),
                         (FUEL_COL["その他"], "その他" if J else "Other"), ("#EEF0F4", "土日・祝日" if J else "Weekends and holidays"), ("", "左端の破線＝今日" if J else "dashed line at the left = today")]),
                area_outage_lines(ln, lang, og.get("by_area_next7")))
        t = ["<p>%s</p>" % esc(("これから14日に掛かる発電所の停止です。1本が1つの号機で、200MW以上の物だけです。揚水発電所と、火力・原子力ほかを、出力の大きい順に%d本まで出しています。"
                                 "棒は停止の始まりから復旧の予定までです。色の薄い棒は、出力を下げて運転すること（出力低下）です。" % len(sh)) if J else
                                ("Power plant outages overlapping the next 14 days. One bar is one unit, 200 MW or more. Up to %d bars are shown: the largest pumped hydro units and the largest thermal, nuclear and other units. "
                                 "Each bar runs from the start of the outage to the planned return. Lighter bars are units running at reduced output (deratings)." % len(sh))) if g1 else "",
             "<p>%s</p>" % esc("送配電会社は、必要な待機の一部を、市場で買わずに、契約している揚水発電所でまかなっています。その揚水発電所が止まると、まかなえなくなった分も市場で買うので、買う量が増えることがあります。中部と関西で確かめた動きです。" if J else
                               "The grid company covers part of the standby it needs with pumped hydro plants it has under contract, instead of buying it in the market. When those plants stop, it has to buy that part in the market too, so the volume bought can rise. We saw this in Chubu and Kansai.")]
        if g2:
            t.append("<p>%s</p>%s" % (esc("停止している発電設備の量（全国・MW）。棒が低い日ほど、動ける発電所が多い日です。色の薄い棒は、これからの予定です。上の横棒に出ない、この間ずっと止まっている号機も入った量です。" if J else
                                           "Generating capacity on outage (Japan, MW). The lower the bar, the more capacity is available that day. Lighter bars are scheduled days ahead. The total includes units that stay out for the whole period and so do not appear as bars."), g2))
        if g3:
            t.append('<p>%s</p><div class="fl-hl">%s</div>' % (esc("揚水発電所の停止の量（管区ごと・これから7日の平均・MW）。" if J else "Pumped hydro on outage by area (average of the next 7 days, MW)."), g3))
        t.append(at_note("HJKS の停止情報", "HJKS outage data", og.get("made_at"), lang))
        t.append('<p class="md-note">%s <a href="%s/%s" download>%s</a></p>' % (esc("数字の CSV:" if J else "CSV:"), base, OUTAGE_CSV,
                                                                               esc("発電所の停止（これから14日・200MW以上）" if J else "power plant outages (next 14 days, 200 MW or more)")))
        t.append(src_note(o, ["outages"], lang))
        return '<div class="fl-m">%s<div class="fl-mt">%s</div></div>' % (left, "".join(x for x in t if x))

    def f_wx():
        wx = ctx.get("weather") or {}
        g = svg_weather(wx, lang) if wx else ""
        if not g:
            return ""
        t = ["<p>%s</p>" % esc("三次調整力②で送配電会社が買う量は、天気で日ごとに動きます。昼（9〜15時）の1管区では、晴れの日に比べて、曇りの日は多く（+82〜+146MW）なりました。快晴の日（−86〜−103MW）と雨の日（−25〜−53MW）は、少なくなりました。"
                               "2026年秋は、この動きが見えていません。" if J else
                               "The volume the grid company buys for tertiary reserve 2 moves with the weather day by day. In one area around midday (9:00–15:00), compared with sunny days it was larger on cloudy days "
                               "(+82 to +146 MW). It was smaller on clear days (−86 to −103 MW) and rainy days (−25 to −53 MW). In autumn 2026 this pattern has not been visible."),
             "<p>%s</p>" % esc("天気と気温は、電気を使う量と太陽光の出方を通って、卸電力市場（電気そのものを売り買いする市場）の電気の値段を動かします。その値段が、火力と揚水発電所の申し込みに影響します。蓄電池の申し込みには、影響が見えていません。" if J else
                               "Weather and temperature affect the offers of thermal and pumped hydro plants through demand, solar output and prices in the wholesale electricity market (where electricity itself is bought and sold). No effect on battery offers has been seen."),
             at_note("気象庁の週間予報", "JMA one-week forecast", ctx.get("weather_made_at"), lang), src_note(o, ["wx_fcst", "wx_normal"], lang)]
        return '<div class="fl-m"><div class="fl-mg fl-hl">%s</div><div class="fl-mt">%s</div></div>' % (g, "".join(x for x in t if x))

    def f_cal():
        g = svg_calendar(ctx.get("calendar"), lang)
        if not g:
            return ""
        t = [alg([("#F4F5F8;border:1px solid #D9DCE3", "平日" if J else "Weekday"), ("#E1E4EA", "土日" if J else "Weekend"), ("#FBDCDC", "祝日" if J else "Public holiday")]),
             "<p>%s</p>" % esc("三次調整力②は、休日は平日より安くなる動きが続いています。送配電会社が買う量は同じで、売り手の申し込みが多くなるためです。" if J else
                               "Tertiary reserve 2 has kept being cheaper on holidays than on weekdays. The volume the grid company buys is the same, while more is offered."),
             src_note(o, ["calendar"], lang)]
        return '<div class="fl-m"><div class="fl-mg">%s</div><div class="fl-mt">%s</div></div>' % (g, "".join(x for x in t if x))

    def f_res():
        rs = ctx.get("reserve") or {}
        g = svg_reserve(rs, lang)
        if not g:
            return ""
        t = ["<p>%s</p>" % esc("翌々日の計画で電気の余裕（広域予備率）が10%を切る30分の区切りでは、決まりで、三次調整力②の送配電会社が買う量が約6割小さくなりました。2026年3月14日からの決まりです。図の数は、1日のうちの30分の区切りの数です。" if J else
                               "In 30-minute periods where the two-day-ahead plan puts the spare electricity supply (wide-area reserve margin) below 10%, the rules made the volume the grid company buys for tertiary reserve 2 about 60% smaller. The rule has been in force since March 14, 2026. Counts are 30-minute periods in the day."),
             at_note("電気の余裕（広域予備率）", "spare electricity supply (wide-area reserve margin)", rs.get("made_at"), lang), src_note(o, ["reserve"], lang)]
        return '<div class="fl-m"><div class="fl-mg fl-hl">%s</div><div class="fl-mt">%s</div></div>' % (g, "".join(x for x in t if x))

    def f_seat():
        sw = ctx.get("seat_window") or {}
        g = svg_seat(ctx.get("seat") or {}, lang) if (sw.get("from") and sw.get("to")) else ""
        if not g:
            return ""
        t = ["<p>%s</p>" % esc(("蓄電池向けの枠（一次調整力）は、管区ごとに大きさが決まっています。この枠で買われる量（その管区の発電所や蓄電池の分）は、その大きさをほぼ超えません。枠が埋まった管区では、同じ管区の申し込みどうしで、枠を取り合います。"
                                "棒の上の数字は枠の大きさ（MW・30分ごとの平均）です。%s〜%sの数字です。" % (md_ja(sw["from"]), md_ja(sw["to"]))) if J else
                               ("The battery category of primary reserve has a fixed size in each area. The volume bought from power plants and batteries in that area almost never exceeds it. Where an area’s battery category is full, offers in the same area compete for it. "
                                "The figure above each bar is the size of the battery category (MW, average over 30-minute periods). Figures for %s–%s." % (md_en(sw["from"]), md_en(sw["to"])))),
             src_note(o, ["eprx"], lang)]
        return '<div class="fl-m"><div class="fl-mg fl-hl">%s</div><div class="fl-mt">%s</div></div>' % (g, "".join(x for x in t if x))

    block("発電所の停止（火力・揚水発電所・原子力）" if J else "Power plant outages (thermal, pumped hydro, nuclear)", f_out)
    block("天気と気温（9管区・向こう7日）" if J else "Weather and temperature (9 areas, next 7 days)", f_wx)
    block("暦（今日から14日）" if J else "Calendar (next 14 days)", f_cal)
    rd = reserve_day(ctx.get("reserve"))
    block(("電気の余裕（広域予備率）が10%%を切る30分の区切りの数（%s・翌々日の計画）" % md_ja(rd["date"])) if (J and rd) else "電気の余裕（広域予備率）が10%を切る30分の区切りの数" if J else
          ("30-minute periods with spare electricity supply (wide-area reserve margin) below 10%% (%s, two-day-ahead plan)" % md_en(rd["date"])) if rd else "30-minute periods with spare electricity supply (wide-area reserve margin) below 10%", f_res)
    if seat:                                            # 新しい並びでは、席の図は「管区を並べて見る」（管区の違いのもと）に出す
        block("一次調整力のうち、蓄電池向けの枠（今月・管区ごと）" if J else "Primary reserve: battery category (this month, by area)", f_seat)
    return q, shown, lanes


def outage_csv(d, lang):
    """発電所の停止の一覧（これから14日に掛かる物・200MW以上・号機ごと）。図に出した号機に印。1行目は出典。見通しの無い日・停止の材料の無い日は出典と見出しと注だけ。"""
    J = lang == "ja"
    L = simple_of(d)
    o = outlook_of(d) if L else None
    og = dig(o, "context", "outages") or {}
    src = ('"出典: 発電情報公開システム（HJKS）「発電所の停止」（https://hjks.jepx.or.jp/hjks/）から サイエンスエックス株式会社が集計（%s%s）"' % (BASE, PATH)) if J else \
          ('"Source: power plant outage data from the JEPX power generation information system (HJKS, https://hjks.jepx.or.jp/hjks/), aggregated by Science X Inc. (%s%s)"' % (BASE, PATH_EN))
    out = [src, ",".join(["エリア", "種別", "発電所", "号機", "出力（MW）", "区分", "停止の始まり", "復旧の予定", "図に出した"] if J else
                         ["area", "type", "plant_name_ja", "unit_ja", "output_mw", "kind", "outage_start", "planned_return", "shown_in_chart"])]
    rows, body = 0, []
    try:
        if isinstance(og, dict) and og.get("units"):
            _, shown, lanes = svg_outages(og, dig(o, "context", "calendar"), o["made_on"], lang)
            keys = {(l["plant"], l["unit"], l["area"]) for l in shown}
            cell = lambda s: '"%s"' % str(s).replace('"', '""') if re.search(r'[",\r\n]', str(s)) else str(s)  # noqa: E731
            for ln in lanes:
                if not clean_ok(ln["plant"], ln["unit"]):
                    continue
                for s, e in ln["segs"]:
                    body.append(",".join(cell(x) for x in [
                        ln["area"] if J else AREA_EN[ln["area"]], ln["fuel"] if J else FUEL_LOW[ln["fuel"]], ln["plant"], ln["unit"], "%g" % ln["mw"],
                        ("出力低下" if ln["derate"] else "計画停止") if J else ("derating" if ln["derate"] else "planned outage"), s, e or "",
                        ("○" if J else "yes") if (ln["plant"], ln["unit"], ln["area"]) in keys else ""]))
            rows = len(body)
    except Exception as ex:  # noqa: BLE001  作れない日は一覧なし（焼きを止めない）
        print("注: 発電所の停止の CSV を作れなかった＝出典と注だけにする: %s" % str(ex)[:120])
        rows, body = 0, []
    out += body
    if not rows:
        out.append('"%s"' % ("今日は発電所の停止の一覧を出していません" if J else "No outage list today"))
    return ("﻿" + "\r\n".join(out) + "\r\n").encode("utf-8")


# ------------------------------------------------------------------ 新しい並び（毎日見る人の朝の順）
# 2026-11-30 中島「市場リサーチだけど、予測と速報が２重になっていて、同じデータが２かいでてるよね。これって全部まとめられるよね。発電所の停止とか変わらないデータの下に
# 昨日までの速報値とかなんか扱いが違うよね。なんか付け足しで整理されてない印象。毎日見るユーザーの立場から見直して。あと、コラムへを見てを強くしないとここだけではデータ不足だよね」
# 「みんな電力管区べつにみたいよりも、電力管区を並べて違いを見たいよね。全体的に作り直して」
# 並び: 頭 → きょうの要点（#today）→ 管区を並べて見る（#outlook）→ 全国の流れ（#national）→ 卸電気（#jepx）→ これからの予定と材料（#schedule・#drivers）→
#       見通しの決め方と確かさ（#accuracy）→ 読み解くコラム（#columns）→ データの時点と出典（#asof）。毎日変わる数字が先、変わりにくい材料が後。実績と見通しは同じ図に載せる。
SHORTP_JA = {"1-0": "一次調整力", "1-1": "蓄電池向けの枠", "4-0": "複合商品", "2-1": "二次調整力①", "2-2": "二次調整力②", "3-1": "三次調整力①", "3-2": "三次調整力②"}
SHORTP_EN = {"1-0": "Primary", "1-1": "Battery category", "4-0": "Composite", "2-1": "Secondary 1", "2-2": "Secondary 2", "3-1": "Tertiary 1", "3-2": "Tertiary 2"}
# 読み解くコラム（札）: 鍵 → (頁, 節の印, 題, 1行, 英語の題, 英語の1行)。1行は、その頁の説明と見出しに書いてある事だけ。行き先の頁（日本語は日本語・英語は英語）がリポジトリに在る時だけ出す
COLS = {
    "area": ("column-balancing-stats-areas", "answer", "管区で値段が違う理由", "同じ待機でも、管区で値段が違います。買う量・申し込み・ほかの管区から買えるかの3つで決まります。",
             "Why prices differ by area", "The same standby has a different price in each area. Three things decide it: the volume to buy, the offers, and whether other areas can be bought from."),
    "area0": ("column-balancing-stats-areas", "", "管区で値段が違う理由", "同じ待機でも、管区で値段が違います。買う量・申し込み・ほかの管区から買えるかの3つで決まります。",
              "Why prices differ by area", "The same standby has a different price in each area. Three things decide it: the volume to buy, the offers, and whether other areas can be bought from."),
    "bids": ("column-balancing-stats-bids", "", "上限価格と、申し込みの値段", "上限は一次調整力10円・三次調整力①7.21円・三次調整力②なし。上限の下で、2種類の売り手が値段を付けます。",
             "Price caps and offer prices", "Caps: ¥10 for Primary Reserve, ¥7.21 for Tertiary Reserve 1, none for Tertiary Reserve 2. Below the caps, two kinds of provider set the prices."),
    "daily": ("column-balancing-stats-daily", "", "前の日と曜日で、どう動くか", "値段の高さは前の日に近く、上がるか下がるかは読めません。休みの日は、火力の側の値段が下がります。",
              "How prices move with the previous day and weekday", "The level stays near the day before; whether it rises or falls cannot be read. On days off, prices on the thermal side fall."),
    "sched": ("column-balancing-stats-schedule", "", "値段が一度に動く日は、前もって分かるか", "決まりの変わり目は、始まる4日〜2か月前に、公開の資料に出ていました。",
              "Can the days when prices jump be known ahead?", "Rule changes appeared in public documents 4 days to 2 months before they started."),
    "outlook": ("column-balancing-stats-daily", "", "日々の値段は、どこまで読めるか", "値段の高さは前の日の近くに来やすく、上がるか下がるかは、ほとんど読めませんでした。",
                "How far daily prices can be read", "The level tends to stay near the day before; whether it rises or falls could hardly be read."),
    "abroad": ("column-balancing-stats-abroad", "", "海外の経験則は、日本に当てはまるか", "海外の研究と公表資料の11の経験則を、日本の公表データで確かめました。そのまま当てはまった物はありませんでした。",
               "Do rules of thumb from abroad apply to Japan?", "We tested 11 rules of thumb from overseas research and documents against Japan's published data. Not one of them held as it was."),
    "links": ("column-balancing-stats-connections", "", "原子力1基が止まると、どう動くか", "遠い出来事は、3つの道を通って響きます。柏崎刈羽6号機が止まった翌日、東北と東京の一次調整力の買う量は、合わせて144MW減りました。",
              "When one nuclear unit stops", "Distant events reach the market along three paths. The day after Kashiwazaki-Kariwa Unit 6 stopped, the Primary Reserve volume to buy in Tohoku and Tokyo fell by 144MW in total."),
    "areas": ("column-balancing-stats-areas-east", "", "北海道・東北・東京の値段の訳", "北海道は数件の大きな申し込みで値段が決まり、東京は安い申し込みで足ります。",
              "Prices in Hokkaido, Tohoku and Tokyo", "Hokkaido's price is set by a few large offers; in Tokyo, cheap offers are enough."),
    "areas_w": ("column-balancing-stats-areas-west", "", "中部から九州の値段の訳", "北陸と関西は申し込みが少なく、中部や四国の申し込みを買っています。",
                "Prices from Chubu to Kyushu", "Hokuriku and Kansai have few offers and buy offers from Chubu and Shikoku."),
    "offline": ("column-balancing-stats-offline", "", "蓄電池向けの枠は、どの管区で埋まっているか", "東京・中部・九州は埋まりがちで、ほかの6つの管区には空きがあります。",
                "In which areas is the battery slot full?", "Tokyo, Chubu and Kyushu tend to fill up; the other six areas have room."),
    "offline_price": ("column-balancing-stats-offline-price", "", "蓄電池向けの枠の値段は、なぜ下がったか", "申し込みが買う量を超えた後に下がりました。西は6月、東は10月からです。",
                      "Why did battery-slot prices fall?", "They fell once offers exceeded the volume to buy: the west from June, the east from October."),
    "tertiary2": ("column-balancing-stats-tertiary2", "", "三次調整力②は、なぜ別の動きをするか", "天気と電気の余裕で買う量が変わり、値段の上限もありません。",
                  "Why does Tertiary Reserve 2 move differently?", "Its volume to buy moves with the weather and the power supply margin, and it has no price cap."),
    "abroad_cases": ("column-balancing-stats-abroad-cases", "", "海外で蓄電池が増えた後の値段", "台湾は0、英国とテキサスは低いままで、ドイツは戻りました。",
                     "Prices abroad after batteries grew", "Taiwan fell to 0, Britain and Texas stayed low, and Germany came back."),
    "top": ("column-balancing-stats", "", "需給調整市場の値段は、何で決まるか", "買う量と申し込みの2つで動きます。払われるのは、売り手が付けた値段のままです（連載の入口）。",
            "What sets prices in Japan's balancing market", "Two things move them: the volume to buy and the offers. Each accepted offer is paid at its own price (series index)."),
    "quantity": ("column-balancing-stats-quantity", "", "募集量（買う量）の決まり方", "必要量から、市場の外でまかなう分を引いた残りです。決まりの変わる日に、階段のように動きます。",
                 "How the volume to buy is set", "It is the required volume minus the part covered outside the market. It moves in steps on the days the rules change."),
    "guide": ("guide-balancing-market", "", "需給調整市場のガイド", "5つの待機の種類と、管区ごとの結果の読み方、値段の上限を1ページで。",
              "A guide to the balancing market", "Five types of standby, results by area and the price cap, on one page."),
    "regional": ("column-regional-revenue", "", "管区ごとの違いを、3つの市場で見る", "9つの管区と3つの市場（卸電力市場・需給調整市場・容量市場）を並べたコラム。",
                 "Areas compared across three markets", "A column that sets nine areas against three markets (wholesale electricity, balancing, capacity)."),
}
NCSS = """
#today,#outlook,#national,#jepx,#schedule,#accuracy,#drivers,#columns,#asof{scroll-margin-top:96px}
#outlook .rp-body,#national .rp-body,#jepx .rp-body,#schedule .rp-body,#columns .rp-body{max-width:1120px}
#outlook .rp-fig,#national .rp-fig,#jepx .rp-fig{max-width:860px}
.rp-body h3{font-size:1.08rem;color:var(--navy);margin:28px 0 8px;padding-left:10px;border-left:4px solid #1F2A48;line-height:1.5}
.rp-body h3 small{font-weight:600;color:var(--text-2);font-size:.86rem}
.rp-body h3 .fl-cnh{color:#1B2A4A;background:#EEF1F7;border-radius:6px;padding:1px 8px;margin-left:2px}
.hero .fl-one{font-size:1rem;line-height:1.8;margin:8px 0 10px;max-width:860px}
.fl-upd{margin:6px 0 4px;display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 12px}
.fl-upd b{font-size:1.18rem;font-weight:800;color:var(--navy);background:#FFF4D6;border-radius:8px;padding:2px 10px}
.fl-upd span{font-size:.86rem;color:var(--text-2);line-height:1.55}
.fl-chips{display:flex;flex-wrap:wrap;gap:6px 8px;margin:10px 0 0;padding:0;list-style:none}
.fl-chips li{font-size:.84rem;line-height:1.5;padding:5px 11px;border-radius:999px;background:#fff;border:1.5px solid #138A62;color:var(--navy);font-weight:700}
.fl-chips li small{font-weight:500;color:var(--text-2)}
.fl-toc{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 0;padding:0;list-style:none}
.hero .fl-toc a.fl-t,.hero .fl-toc a.fl-t:visited{display:inline-block;font-size:.86rem;font-weight:700;padding:6px 12px;border-radius:999px;background:var(--navy);color:#fff!important;text-decoration:none!important;border:0!important}
.hero .fl-toc a.fl-t:hover{background:#2C4A7C}
.hero .fl-toc a.fl-t b{font-weight:800;color:#F3D48A!important;margin-right:5px}
.fl-today{list-style:none;margin:6px 0 4px;padding:0;max-width:980px}
.rp-body .fl-today{padding-left:0}
.fl-today li{position:relative;margin:0 0 10px;padding:12px 14px 12px 16px;background:#fff;border:1px solid var(--border);border-left:5px solid #138A62;border-radius:12px;line-height:1.8}
.fl-today .k{display:inline-block;font-size:.76rem;font-weight:800;color:#fff;background:#138A62;border-radius:5px;padding:1px 8px;margin-right:8px;vertical-align:1px}
.fl-today .go{display:inline-block;margin-left:6px;font-size:.84rem;font-weight:700;white-space:nowrap}
.fl-today .w{display:block;font-size:.86rem;color:var(--text-2);line-height:1.7;margin-top:2px}
.fl-key{font-size:.86rem;color:var(--text-2);line-height:1.7;margin:2px 0 8px;max-width:980px}
#today h2.fl-h2s{font-size:1.05rem!important;color:var(--navy);margin:24px 0 6px!important;padding:0 0 0 10px!important;border:0!important;border-left:4px solid #1F2A48!important;background:none!important;line-height:1.5!important}
#today h2.fl-h2s:before,#today h2.fl-h2s:after{display:none!important}
/* 並べる図・札は、冒頭の札と同じ幅（1024px）まで使う。文と1枚の図は、サイトの決まりどおり 860px（theme.css） */
html:has(.rp-fig) section.md .rp-body > :is(.fl-sm,.fl-colh,.fl-natp,.fl-cols,.fl-nat,.fl-ad,.fl-meth,.fl-pc,.fl-cmp,.fl-pick,.fl-alg,.fl-why){max-width:none!important}
#today .rp-three{max-width:980px;font-size:.94rem}
.fl-pc,.fl-wpc{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 8px}
/* 9管区を並べる図（1枚＝1商品）: 幅の広い画面は2列・狭い画面は1列。押さなくても全部の商品が見える */
.fl-cmp{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:8px 0 6px}
@media(max-width:760px){.fl-cmp{grid-template-columns:minmax(0,1fr)}}
.fl-cp{background:#fff;border:1.5px solid var(--border);border-radius:10px;min-width:0;overflow:hidden}
.fl-cp.on{border-color:#1F2A48}
.fl-cp svg{display:block;width:100%;height:auto}
.fl-ca{cursor:pointer}.fl-ca:focus{outline:none}
.fl-ca:hover .fl-cah{fill-opacity:.04}.fl-ca.on .fl-cah{fill-opacity:.09}
.fl-ca:focus-visible .fl-cah{stroke:#1F2A48;stroke-width:2}
.fl-alg.fl-cl{font-size:.82rem;gap:5px 16px;margin:6px 0 8px}
.fl-alg svg{display:inline-block;width:16px;height:14px;margin-right:4px;vertical-align:middle}
.fl-cl .nb{white-space:nowrap}
.fl-abbr{margin:-2px 0 8px}
.fl-sm{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px;margin:6px 0}
@media(max-width:980px){.fl-sm{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:620px){.fl-sm{grid-template-columns:repeat(2,minmax(0,1fr))}}
.fl-smp{display:flex;flex-direction:column;justify-content:flex-start;padding:0;margin:0;border:2px solid #7EA2EE;border-radius:12px;box-shadow:0 3px 0 rgba(29,78,216,.16);background:#fff;cursor:pointer;min-width:0;overflow:hidden}
.fl-smp svg{display:block;width:100%;height:auto}
.fl-smp:hover{background:#F5F8FF}
.fl-smp[aria-pressed="true"]{border-color:#1D4ED8;box-shadow:0 0 0 2px #1D4ED8}
.fl-natp{grid-template-columns:repeat(auto-fill,minmax(270px,1fr))}
.fl-sub{font-size:.92rem;color:var(--text-2);margin:2px 0 8px;line-height:1.75}
.fl-cols{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px;margin:18px 0 6px;max-width:1120px}
a.fl-col{display:flex;flex-direction:column;gap:5px;padding:16px 18px 14px;border-radius:16px;border:2px solid #7C5CC4;border-left-width:8px;background:#fff;text-decoration:none!important;color:var(--navy);box-shadow:0 3px 12px rgba(60,40,110,.10);transition:box-shadow .15s,transform .15s}
a.fl-col:hover{box-shadow:0 8px 22px rgba(60,40,110,.22);transform:translateY(-2px)}
a.fl-col .k{font-size:.74rem;font-weight:800;color:#6B4BA3;letter-spacing:.03em}
a.fl-col b{font-size:1.08rem;line-height:1.5;color:var(--navy)}
a.fl-col .d{font-size:.88rem;line-height:1.65;color:var(--text-2)}
a.fl-col .g{align-self:flex-start;margin-top:auto;padding:6px 14px;border-radius:999px;background:#6B4BA3;color:#fff;font-size:.86rem;font-weight:800}
a.fl-col:hover .g{background:#553A8C}
.fl-colh{font-size:1rem;font-weight:800;color:#553A8C;margin:28px 0 -8px}
a.fl-smn{display:flex;flex-direction:column;gap:6px;justify-content:center;padding:10px 12px;border:1.5px dashed #A9B0BD;border-radius:10px;background:#F7F8FA;text-decoration:none!important;color:var(--text-2);font-size:.84rem;line-height:1.6;min-width:0}
a.fl-smn b{color:var(--navy);font-size:.95rem}a.fl-smn i{font-style:normal;font-weight:800;color:var(--navy)}
.fl-cols.big a.fl-col{padding:18px 18px 14px}.fl-cols.big a.fl-col b{font-size:1.1rem}
.fl-how{margin:8px 0;padding-left:1.2em}.fl-how li{margin:0 0 6px;line-height:1.8}
.fl-meth{list-style:none;margin:8px 0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:6px 14px;font-size:.9rem}
.rp-body .fl-meth{padding-left:0}
.fl-meth li{margin:0;padding:6px 10px;border:1px solid var(--border);border-radius:8px;background:#fff;line-height:1.6}
.fl-meth b{color:var(--navy)}
.fl-end{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 8px}
#words{scroll-margin-top:96px;padding:0 0 8px}
.fl-words{max-width:1120px;border:1.5px solid var(--border);border-radius:12px;background:#fff;padding:16px 18px 10px}
.fl-words h2{font-size:1.1rem;color:var(--navy);margin:0 0 4px}
.fl-words .fl-wlead{font-size:.92rem;line-height:1.7;margin:0 0 10px;color:var(--text-2)}
.fl-words dl{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:8px 18px;margin:0}
.fl-words dl div{min-width:0}
.fl-words dt{font-weight:700;color:var(--navy);font-size:.95rem;margin:0}
.fl-words dd{margin:2px 0 0;font-size:.9rem;line-height:1.7;overflow-wrap:anywhere}
.fl-words .fl-wmore{font-size:.9rem;margin:10px 0 0}
"""   # 新しい並びの見た目（いつも足す）


def colcards(lang, keys, head=True, big=False):
    """読み解くコラムへの札（押しやすい箱）。行き先の頁がリポジトリに在る物だけ。1枚も無ければ ""。"""
    J = lang == "ja"
    out = []
    for k in keys:
        page, frag, tj, dj, te, de = COLS[k]
        rel = (page if J else "en/" + page) + ".html"
        if not os.path.isfile(os.path.join(KN_ROOT, rel)):
            continue
        href = ("/" if J else "/en/") + page + (("#" + frag) if frag else "")
        out.append('<a class="fl-col" href="%s"><span class="k">%s</span><b>%s</b><span class="d">%s</span><span class="g">%s</span></a>' % (
            href, esc("ナレッジ（コラム）" if J else "Column"), esc(tj if J else te), esc(dj if J else de), esc("コラムを読む →" if J else "Read the column →")))
    if not out:
        return ""
    h = head if isinstance(head, str) else ("この部分の「なぜ」を、コラムで読む" if J else "Read the why behind this section") if head else ""
    return ('<p class="fl-colh">%s</p>' % esc(h) if h else "") + '<div class="fl-cols%s">%s</div>' % (" big" if big else "", "".join(out))


def hm_data(d, L):
    """「9管区を並べる」図（商品 × 全国と9管区。前は色のます目）と、管区ごとの小さな図の数字。返り: (hm, areas)。
    hm[商品][範囲] = {y: 最新の受渡日の値段, a7: 直近7日の平均, t: あす [値, 幅の下, 幅の上], w: これから1週間 […]}（出す印 long.show の無い見通しは None）
    areas[範囲][商品] = {h: 直近28日の実際, d0: 始めの日, t: あす, w: [週ごと], p: 前の日の時点の見通し, pk: 帯か線}"""
    hm, areas = {}, {}
    for c in SIMPLE_ORDER:
        rd = datetime.date.fromisoformat(code_day(d, c))
        if c not in (L.get("show") or {}):
            continue
        row = {}
        for a in [NAT] + list(AREA_SLUG):
            slug = "all" if a == NAT else AREA_SLUG[a]
            s = series(d, L, c, a)
            hist, d0 = [v if num_ok(v) else None for v in (s["hist"] or [])], s["d0"]
            y = a7 = None
            try:
                i = (rd - datetime.date.fromisoformat(d0)).days if (hist and is_day(d0)) else -1
            except ValueError:                          # 形は日付でも、在り得ない日（13月など）
                i, d0 = -1, None
            if hist and d0:
                if 0 <= i < len(hist):
                    y = hist[i]
                    w7 = [v for v in hist[max(0, i - 6):i + 1] if v is not None]
                    a7 = round(sum(w7) / len(w7), 2) if w7 else None
            tom = [s["tom"]["mid"], s["tom"]["lo80"], s["tom"]["hi80"]] if s["tom"] else None
            wk = [[p["mid"], p["lo80"], p["hi80"]] for _, p in s["weeks"]]
            row[slug] = {"y": y, "a7": a7, "t": tom, "w": wk[0] if wk else None}
            x = {"h": hist, "d0": d0 if is_day(d0) else None, "t": tom, "w": wk}
            if s.get("past"):
                x["p"], x["pk"] = s["past"], ("band" if a == NAT else "line")
            areas.setdefault(slug, {})[c] = x
        hm[c] = row
    return hm, areas


HIST_MIN = 14          # 「今月1日から」の日ごとの図に、少なくともこの日数の実際を出す（月の初めは、前の月の終わりの日を足す）


def nat_data(d, L):
    """全国の流れの図の数字（商品ごと）: 今月1日からの日ごとの値段（p）と応札倍率（r）、出している見通し（t＝あす・w＝週ごと）。
    月の初め（今月の日が HIST_MIN 日に満たない間）は、前の月の終わりの日の値段を、見通しの直近の実際（outlook.daily.recent）から足す（m0＝今月1日が x の何番目か。応札倍率は今月の日だけ）。"""
    out = {}
    for c in SIMPLE_ORDER:
        dk, Lk = kview(d, L, c)
        e = dk["eprx"]
        days = [x["date"] for x in e["daily"]]
        o = outlook_of(dk) if L else None
        p = [(x["rows"].get(c) or {}).get("price") for x in e["daily"]]
        r = [(x["rows"].get(c) or {}).get("ratio") for x in e["daily"]]
        p, r = [v if num_ok(v) else None for v in p], [v if num_ok(v) else None for v in r]
        if not any(v is not None for v in p):
            continue
        x = {"x": list(days), "p": p, "r": r}
        try:
            rec = dig(o, "daily", c, "recent")
            if len(days) < HIST_MIN and isinstance(rec, list) and days and is_day(days[0]):
                pm = {q.get("date"): q.get("price") for q in rec if isinstance(q, dict) and is_day(q.get("date")) and num_ok(q.get("price"))}
                d0 = datetime.date.fromisoformat(days[0])
                pre = [(d0 - datetime.timedelta(days=k)).isoformat() for k in range(HIST_MIN - len(days), 0, -1)]
                while pre and pre[0] not in pm:          # 頭の、値の無い日は付けない
                    pre.pop(0)
                if pre:
                    x = {"x": pre + days, "p": [pm.get(q) for q in pre] + p, "r": [None] * len(pre) + r, "m0": len(pre)}
        except Exception as ex:  # noqa: BLE001
            print("注: 全国の図に前の月の日を足せなかった（%s）: %s" % (c, str(ex)[:100]))
        if L and c in (L.get("show") or {}):
            s = series(d, L, c, NAT)
            if s["tom"]:
                x["t"] = [s["tom"]["mid"], s["tom"]["lo80"], s["tom"]["hi80"]]
            if s["weeks"]:
                x["w"] = [[q["mid"], q["lo80"], q["hi80"]] for _, q in s["weeks"]]
        out[c] = x
    return out


def lead_text(d, L, lang, a):
    """1つの範囲（全国か管区）の見通しのひとこと（出している商品の先頭の1〜2つ）。返り: 文（出している商品が無ければ、無いと言う文）と、出しているか。"""
    J = lang == "ja"
    pn = (lambda c: PROD_JA.get(c, c)) if J else (lambda c: PROD_EN[c])
    an = area_name(a, lang)
    codes = [c for c in SIMPLE_ORDER if c in (L.get("show") or {})]
    S = {c: series(d, L, c, a) for c in codes}
    shown = [c for c in codes if S[c]["tom"] or S[c]["weeks"]]
    lead = []
    for i, c in enumerate(shown[:2]):
        s = S[c]
        w1 = s["weeks"][0][1] if s["weeks"] else None
        if J:
            head = ("%sの%sは、" % (an, pn(c))) if i == 0 else "%sは、" % pn(c)
            bits = []
            with tw_kind(*kview(d, L, c), c):
                tj = tw_day(lang)
            if s["tom"]:
                bits.append("%s %s円前後（%s）" % (tj, _r(s["tom"]["mid"], 1), _rng(s["tom"], lang, 1)))
            if w1:
                bits.append("これから1週間%s %s円前後（%s）" % ("も" if s["tom"] else "", _r(w1["mid"], 1), _rng(w1, lang, 1)))
            t = head + "の見通しです。".join(bits) + "の見通しです。"
        else:
            head = ("In %s, %s is expected " % (an, pn(c).lower() if c != "1-0" else "primary reserve")) if i == 0 else "%s is expected " % pn(c)
            bits = []
            with tw_kind(*kview(d, L, c), c):
                tj = tw_day(lang)
            if s["tom"]:
                bits.append("around %s yen %s (%s)" % (_r(s["tom"]["mid"], 1), tj if tw_is_tom() else "on " + tj, _rng(s["tom"], lang, 1)))
            if w1:
                bits.append("around %s yen over the next 7 days (%s)" % (_r(w1["mid"], 1), _rng(w1, lang, 1)))
            t = head + " and ".join(bits) + "."
        lead.append(t)
    if not lead:
        return (("%sは、いま見通しを出している待機の種類がありません。" % an) if J else "No outlook is shown for %s at the moment." % an), False
    return ("".join(lead) if J else " ".join(lead)), True


def prev_day_prices(d):
    """最新の受渡日の1つ前の日の、全国の商品ごとの値段。今月の日ごと（eprx.daily）に2日あればそこから、月の初めは見通しの直近の実際（outlook.daily.recent）から。無ければ {}。"""
    e = d["eprx"]
    day = e["day"]["date"]
    ed = e.get("daily") or []
    if len(ed) >= 2 and ed[-1].get("date") == day:
        return {c: (v or {}).get("price") for c, v in (ed[-2].get("rows") or {}).items()}
    o = outlook_of(d)
    out = {}
    for c in OCODES:
        rec = dig(o, "daily", c, "recent")
        if isinstance(rec, list) and len(rec) >= 2 and isinstance(rec[-1], dict) and isinstance(rec[-2], dict) and rec[-1].get("date") == day:
            out[c] = rec[-2].get("price")
    return out


def next7(d, L, lang):
    """これから7日のうちに決まっている事（必要量の表の替わり・決まりの変わり目・祝日・入札の日程と、この間に始まる大きい発電所の停止の計画の数）。返り: 文。"""
    J = lang == "ja"
    o = outlook_of(d)
    today = o["made_on"]
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=7)).isoformat()
    bits = []
    for it in sched_data(d, L, lang, NAT)["items"]:
        if today < it["d"] <= end:
            bits.append(("%s %s%s" % (md_ja(it["d"]), it["t"], "（%s）" % it["w"] if it["w"] else "")) if J else "%s: %s%s" % (md_en(it["d"]), it["t"], " (%s)" % it["w"] if it["w"] else ""))
    seen = {}
    units = dig(o, "context", "outages", "units")
    for u in (units if isinstance(units, list) else []):
        if not isinstance(u, dict) or u.get("kind") != "計画停止" or not num_ok(u.get("mw")) or not is_day(u.get("start")) or not (today < u["start"] <= end):
            continue
        k = (str(u.get("plant") or ""), str(u.get("unit") or ""), str(u.get("area") or ""))
        seen[k] = max(seen.get(k, 0), u["mw"])
    out = ""
    if bits:
        out = ("、".join(bits[:3]) + "。") if J else ("; ".join(bits[:3]) + ".")
    if seen:
        out += ("この間に始まる発電所の停止の計画は%d基・合わせて%sです（200MW以上）。" % (len(seen), mw(sum(seen.values())))) if J else \
            (" " if out else "") + "Planned plant outages starting in this period: %d units, %s in total (200 MW or more)." % (len(seen), mw(sum(seen.values())).replace("MW", " MW"))
    if not out:
        out = "これから7日のうちに、日付の決まっている変わり目（必要量・決まり・祝日）はありません。" if J else "No dated changes (required volume, rules, holidays) fall in the next 7 days."
    return out


# ------------------------------------------------------------------ きょうの要点の頭（eprx.movers・旗の後ろ）
# 2026-12-06 中島「毎日同じことしか書いてない。ドラスティックに変わらないから毎日見る意味ない。なんで。毎日昨日と同じ値段としかかいてなくないか？ちゃんと仕事して」:
# 全国の平均は前の日からほとんど動かない。頭には、管区×待機の種類で前の日から大きく動いた所とその訳、これから1週間で変わる事（日付つき）を出す。
# 入力は latest.json の eprx.movers（bin/market_movers.py が旗 market_flash_movers_enabled の後ろで入れる。形は market_movers.py の頭の説明）。
# 無い日は今までの頭のまま（頁は1文字も変わらない）。文は決まった型で、数字は入力のまま（LLM を使わない）。言葉は Drive 9_システム/市場の理論/やさしい言葉の決まり.md。
CERT_JA = {"sure": "確かです", "probably": "おそらく、です", "unknown": "まだ分かっていません"}
CERT_EN = {"sure": "Established", "probably": "Probably", "unknown": "Not yet known"}
AREA_SLUG_I = {a: i for i, a in enumerate(AREA_SLUG)}
NEWS_DIR_KIND = {"off_to_weekday": ("休みの日のあとの平日に戻る", "休みの日から平日に替わった日", "it returns to a weekday after non-working days", "days going from a non-working day to a weekday"),
                 "weekday_to_off": ("休みの日に入る", "平日から休みの日に替わった日", "it moves into non-working days", "days going from a weekday to a non-working day")}
NEWS_CSS = """
.fl-news .fl-nh{display:block;font-size:1.02rem;font-weight:800;color:var(--navy);line-height:1.6;margin:2px 0 4px}
.fl-news .fl-ni{display:block;font-size:.9rem;color:var(--text-2);line-height:1.7;margin:0 0 6px}
.fl-today ol.fl-mvs,.fl-today ul.fl-ahs{margin:4px 0 6px;padding:0;list-style:none}
.fl-today ol.fl-mvs>li,.fl-today ul.fl-ahs>li{margin:0;padding:8px 0 8px;background:none;border:0;border-top:1px solid #EEF0F4;border-radius:0;line-height:1.7}
.fl-today ol.fl-mvs>li:first-child,.fl-today ul.fl-ahs>li:first-child{border-top:0;padding-top:2px}
.fl-mvs .n{font-weight:800;color:var(--navy)}
.fl-mvs .p{display:inline-block;margin-left:6px;font-weight:800;white-space:nowrap}
.fl-mvs .p.up{color:#15803D}
.fl-mvs .p.dn{color:#DC2626}
.fl-mvs .t,.fl-ahs .t{display:block;font-size:.88rem;color:var(--text);line-height:1.7;margin-top:2px}
.fl-mvs .s,.fl-ahs .e{display:block;font-size:.84rem;color:var(--text-2);line-height:1.7;margin-top:2px}
.fl-cert{display:inline-block;font-size:.7rem;font-weight:800;color:#3B4556;background:#EEF0F5;border-radius:4px;padding:0 5px;margin-right:6px;vertical-align:1px}
.fl-cert.u{color:#5B6472;background:#EEF0F4;margin:0 0 0 8px}
.fl-news .fl-nat2{display:block;font-size:.9rem;margin-top:4px}
.fl-nd{margin:2px 0 4px;font-size:.84rem;color:var(--text-2)}
.fl-nd p{margin:4px 0 0;line-height:1.7}
@media (max-width:600px){.fl-news .fl-nh{font-size:.96rem}.fl-mvs .p{display:block;margin-left:0}}
"""


def _clean(lang, *texts):
    """1行の文字が公開してはいけない語に当たらないか（英語は英語の語も）。当たる行は出さない（頁ごと止めない）。"""
    rx = brp.FORBIDDEN if lang == "ja" else brp.FORBIDDEN + brp.FORBIDDEN_EN
    return not any(re.search(r, t or "") for t in texts for r, _ in rx)


def movers_of(d):
    """使ってよい「大きく動いた所」（ok・受渡日が頁の最新の1日と同じ・形がそろっている）か None。"""
    e = d.get("eprx") or {}
    mv = e.get("movers")
    if not isinstance(mv, dict) or not mv.get("ok") or not is_day(mv.get("day")) or mv.get("day") != (e.get("day") or {}).get("date"):
        return None
    if not isinstance(mv.get("moves"), list) or not isinstance((mv.get("ahead") or {}).get("items"), list):
        return None
    return mv


def _first_sentence(t, lang):
    if not t:
        return ""
    if lang == "ja":
        i = t.find("。")
        return t[:i + 1] if i >= 0 else t
    m = re.search(r"(?<=[.!?])\s", t)
    return t[:m.start()] if m else t


def news_title(mv, lang):
    """頭の見出し: あすの分まで在る日は「あす◯月◯日（◯）の値段が決まりました（速報値）」、きょうの分なら「きょう◯月◯日（◯）の値段（速報値）」。"""
    J = lang == "ja"
    day = mv["day"]
    if mv.get("is_tomorrow"):                         # 午後の回のあと: 「あす」は次の日の朝には「きょう」なので、日付で書く
        return ("%sの値段が決まりました（前の日の午後に公表・速報値）" % dw(day, lang)) if J else "Prices for %s are set (published the afternoon before, preliminary)" % dw(day, lang)
    if day == mv.get("made_on"):
        return ("きょう%sの値段（速報値）" % dw(day, lang)) if J else "Today's prices, %s (preliminary)" % dw(day, lang)
    return ("%sの値段（速報値）" % dw(day, lang)) if J else "Prices for %s (preliminary)" % dw(day, lang)


def news_move(m, lang):
    """大きく動いた所の1行: 管区と待機の種類・前の日→この日の値段・どちらの側が動いたか・そうなった出来事（確かさつき）。返り: (HTML, 訳が分からない出来事か) か None。"""
    J = lang == "ja"
    a, c = m.get("area"), m.get("lead")
    p0, p1 = dig(m, "prev", "price"), dig(m, "cur", "price")
    if a not in AREA_SLUG or c not in PROD_JA or not (num_ok(p0) and num_ok(p1)):
        return None
    up = m.get("dir") == "up"
    name = ("%sの%s：" % (a, PROD_JA[c])) if J else "%s, %s:" % (AREA_EN[a], PROD_EN[c].lower())
    word = ("上がりました" if up else "下がりました") if J else ("up" if up else "down")
    price = ("%s円 → %s円（%s）" % (f(p0), f(p1), word)) if J else "%s → %s yen (%s)" % (f(p0), f(p1), word)
    also = [y for y in (m.get("also") or []) if isinstance(y, dict) and y.get("code") in PROD_JA]
    t = ""
    if also:
        ns = [PROD_EN[y["code"]].lower() for y in also]
        t = ("同じ日に、%sも%s。" % ("・".join(PROD_JA[y["code"]] for y in also), word)) if J else \
            "%s also went %s the same day." % (((", ".join(ns[:-1]) + " and " + ns[-1]) if len(ns) > 1 else ns[0]).capitalize(), word)
    side = (m.get("side") or {}).get("ja" if J else "en") or ""
    rs = [r for r in (m.get("reasons") or []) if isinstance(r, dict) and r.get("cert") in CERT_JA]
    unknown = not rs or rs[0]["cert"] == "unknown"
    part = unknown and bool(rs) and rs[0].get("kind") == "partial"      # 出来事は分かっていないが、毎日の回が「分かった所まで」を書いた行（束の reasons[].kind = partial）
    why = (rs[0].get("ja" if J else "en") or "") if (part or not unknown) else ""
    if not _clean(lang, name, price, side, why, t):
        return None
    chip = ('<span class="fl-cert u">%s</span>' % esc("出来事はまだ分かっていません" if J else "Cause not yet identified")) if unknown else ""   # 分からない時は、値段の行の札だけ（同じ文を毎回くり返さない）
    h = '<li><span class="n">%s</span><span class="p %s">%s</span>%s%s<span class="t">%s</span>%s</li>' % (
        esc(name), "up" if up else "dn", esc(price), chip, ('<span class="s">%s</span>' % esc(t)) if t else "", esc(side),
        ('<span class="s">%s</span>' % esc(why)) if (why and part) else
        ('<span class="s"><span class="fl-cert">%s</span>%s</span>' % (esc(CERT_JA[rs[0]["cert"]] if J else CERT_EN[rs[0]["cert"]]), esc(why))) if why else "")
    return h, unknown


def news_ahead(it, lang):
    """これから1週間で変わる事の1行（日付つきの事実と、データで確かめた効き目だけ）。"""
    J = lang == "ja"
    t = it.get("ja" if J else "en") or ""
    ef = it.get("effect_ja" if J else "effect_en") or ""
    ec = it.get("effect_cert")
    if not t or not _clean(lang, t, ef):
        return ""
    h = '<li><span class="t">%s</span>' % esc(t)
    if ef and ec in CERT_JA:
        h += '<span class="e"><span class="fl-cert">%s</span>%s</span>' % (esc(CERT_JA[ec] if J else CERT_EN[ec]), esc(ef))
    return h + "</li>"


def news_dirs(d, mv):
    """見通しの式（仕事 A）が「日による上がり下がり」を言える所: [(商品, 管区, next_dir)]（当たりの多い順）。束の eprx.movers.outlook_area か outlook.area から。"""
    src = (mv or {}).get("outlook_area") or (outlook_of(d) or {}).get("area") or {}
    out = []
    for c in OCODES:
        for a in AREA_SLUG:
            nd = dig(src, c, a, "next_dir")
            if kview(d, None, c)[0] is not d:              # 先に届いた種類: もう決まった日の向きは出さず、その次の日の向きに
                nd = dig(outlook_of(d) or {}, "ahead", c, "next_dir", a)
            if isinstance(nd, dict) and nd.get("dir") in ("up", "down") and num_ok(nd.get("hit")) and num_ok(nd.get("n")) and is_day(nd.get("date")):
                out.append((c, a, nd))
    out.sort(key=lambda x: (-x[2]["hit"], -x[2]["n"], AREA_SLUG_I[x[1]], OCODES.index(x[0])))
    return out


def news_dir_text(c, a, nd, lang):
    """「九州の三次調整力②は、12月7日（月）は休みの日のあとの平日に戻るので、高くなりやすい見通しです（3月14日から、休みの日から平日に替わった日の37回のうち36回、上がりました）。」"""
    J = lang == "ja"
    up = nd["dir"] == "up"
    k = int(round(nd["hit"] * nd["n"]))
    kd = NEWS_DIR_KIND.get(nd.get("kind"))
    if not kd:
        return nd.get("why_ja" if J else "why_en") or ""
    if J:
        return "%sの%sは、%sは%sので、%sなりやすい見通しです（%sから、%sの%d回のうち%d回、%s）。" % (
            a, PROD_JA[c], dw(nd["date"], lang), kd[0], "高く" if up else "安く", nd_from(nd, lang), kd[1], int(nd["n"]), k, "上がりました" if up else "下がりました")
    return "%s in %s is likely to be %s on %s, as %s (since %s, it %s on %d of %d %s)." % (
        PROD_EN[c] if c != "1-0" else "Primary reserve", AREA_EN[a], "higher" if up else "lower", dw(nd["date"], lang), kd[2], nd_from(nd, lang), "rose" if up else "fell", k, int(nd["n"]), kd[3])


def nd_from(nd, lang):
    """数え始めの日（見通しの道具が数えた日＝next_dir.from）。無ければ今年度の初め。"""
    fr = nd.get("from") if is_day(nd.get("from")) else "2026-04-01"
    return md_ja(fr) if lang == "ja" else md_en(fr)


def news_dirs_text(dirs, lang):
    """向きが言える所を、向きと並びごとに1文にまとめる（同じ形の文をくり返さない）。
    「12月7日（月）は、休みの日のあとの平日に戻ります。次の所は、前の日より高くなりやすい見通しです（4月1日から、休みの日から平日に替わった日に上がった回数）: 中国の一次調整力（37回のうち33回）・…」"""
    J = lang == "ja"
    groups = {}
    for c, a, nd in dirs:
        groups.setdefault((nd["date"], nd.get("kind"), nd["dir"]), []).append((c, a, nd))
    out = []
    for (day, kind, dr), xs in sorted(groups.items()):
        kd = NEWS_DIR_KIND.get(kind)
        if not kd:
            out.extend(x[2].get("why_ja" if J else "why_en") or "" for x in xs[:2])
            continue
        up = dr == "up"
        fr = nd_from(xs[0][2], lang)
        show, more = xs[:4], len(xs) - 4
        if J:
            items = "・".join("%sの%s（%d回のうち%d回）" % (a, PROD_JA[c], int(nd["n"]), int(round(nd["hit"] * nd["n"]))) for c, a, nd in show)
            out.append("%sは、%s。次の所は、前の日より%sなりやすい見通しです（%sから、%sに%s回数）: %s%s。" % (
                dw(day, lang), kd[0].replace("戻る", "戻ります").replace("入る", "入ります"), "高く" if up else "安く", fr, kd[1], "上がった" if up else "下がった",
                items, ("、ほか%d" % more) if more > 0 else ""))
        else:
            items = "; ".join("%s in %s (%d of %d)" % (PROD_EN[c], AREA_EN[a], int(round(nd["hit"] * nd["n"])), int(nd["n"])) for c, a, nd in show)
            out.append("On %s, %s. These are likely to be %s than the day before (since %s, how often they %s on %s): %s%s." % (
                dw(day, lang), kd[2], "higher" if up else "lower", fr, "rose" if up else "fell", kd[3], items, ("; and %d more" % more) if more > 0 else ""))
    return ("" if J else " ").join(x for x in out if x)


def yen_g(x):
    """幅の数の桁: 10円未満は小数2桁・100円未満は1桁・それ以上は整数。"""
    return f(x, 2 if x < 10 else 1 if x < 100 else 0)


def news_daytype_text(d, mv, lang):
    """平日と休みの日を分けて見通している所（見通しの道具が、過去に試して分けた方が外れが小さかった所）のうち、
    いまの水準でも4月からの真ん中の値でも同じ向きに2倍以上ちがう所を、差の大きい順に2つまで。値段は幅（10回のうち8回ほど入った幅）つきで言う。"""
    J = lang == "ja"
    src = (mv or {}).get("outlook_area") or {}
    xs = []
    for c in OCODES:
        for a in AREA_SLUG:
            X = dig(src, c, a) or {}
            dt_, days = X.get("daytype"), X.get("days") or []
            if not (isinstance(dt_, dict) and dt_.get("adopted")):
                continue
            w, o, fy = dt_.get("weekday"), dt_.get("off"), dt_.get("fy") or {}
            fw, fo = fy.get("weekday_med"), fy.get("off_med")
            if not all(num_ok(v) and v > 0 for v in (w, o, fw, fo)) or (w > o) != (fw > fo):
                continue
            r, fr = max(w / o, o / w), max(fw / fo, fo / fw)
            dw_ = next((z for z in days if not z.get("off") and num_ok(z.get("lo80")) and num_ok(z.get("hi80"))), None)
            do_ = next((z for z in days if z.get("off") and num_ok(z.get("lo80")) and num_ok(z.get("hi80"))), None)
            if r >= 2 and fr >= 2 and dw_ and do_:
                xs.append((r, c, a, dw_, do_))
    xs.sort(key=lambda x: (-x[0], AREA_SLUG_I[x[2]], OCODES.index(x[1])))
    if not xs:
        return ""
    if J:
        one = lambda c, a, w, o: "%sの%sは、%sなど平日が%s円前後（%s〜%s円）、%sなど休みの日が%s円前後（%s〜%s円）" % (  # noqa: E731
            a, PROD_JA[c], dw(w["date"], lang), yen_g(w["mid"]), yen_g(w["lo80"]), yen_g(w["hi80"]), dw(o["date"], lang), yen_g(o["mid"]), yen_g(o["lo80"]), yen_g(o["hi80"]))
        return ("平日と休みの日で値段が大きく違う所は、見通しも分けています。過去に試して、分けた方が外れが小さかった所です。%s。かっこの中は、10回のうち8回ほど実際の値段が入った幅です。" %
                "。".join(one(c, a, w, o) for _, c, a, w, o in xs[:2]))
    one = lambda c, a, w, o: "%s in %s: around %s yen on weekdays such as %s (%s–%s yen) and around %s yen on non-working days such as %s (%s–%s yen)" % (  # noqa: E731
        PROD_EN[c], AREA_EN[a], yen_g(w["mid"]), dw(w["date"], lang), yen_g(w["lo80"]), yen_g(w["hi80"]), yen_g(o["mid"]), dw(o["date"], lang), yen_g(o["lo80"]), yen_g(o["hi80"]))
    return ("Where weekday and non-working-day prices differ a lot, the outlook is split too, as splitting gave smaller errors in past tests. %s. The brackets show the range actual prices fell in about 8 times out of 10." %
            ". ".join(one(c, a, w, o) for _, c, a, w, o in xs[:2]))


def news_block(d, lang, L, hm, mv):
    """きょうの要点の頭（eprx.movers の在る日）: ①この日の値段（大きく動いた所5つまでと訳・全国の平均は1行）②これから1週間で変わる事（日付つき）③見通し（日による上がり下がりが言える所だけ）④管区の違い（短く）。返り: [li の HTML]。"""
    J = lang == "ja"
    e = d["eprx"]
    go = lambda frag, t: '<a class="go" href="#%s">%s</a>' % (frag, esc(t))  # noqa: E731
    li = []
    # 1 この日の値段: 大きく動いた所
    rows, unk = [], False
    for m in mv["moves"][:5]:
        x = news_move(m, lang) if isinstance(m, dict) else None
        if x:
            rows.append(x[0])
            unk = unk or x[1]
    rate = int(round(100 * (dig(mv, "rule", "min_rate") or 0.3)))
    pd = mv.get("prev_day")
    ab = f(dig(mv, "rule", "min_abs") or 0.5, 1)
    if J:
        intro = "前の日の%sからの動きです。" % dw(pd, lang) + (("値段が%d%%以上、%s円以上動いた所を、動きの大きい順に出しています。" % (rate, ab)) if rows else
                                                         "値段が%d%%以上、%s円以上動いた所は、ありませんでした。" % (rate, ab))
    else:
        intro = "Moves from the previous day, %s. " % dw(pd, lang) + (("Below are the areas and products whose price moved %d%% or more and by %s yen or more, largest first." % (rate, ab)) if rows else
                                                                     "No area and product moved %d%% or more and by %s yen or more." % (rate, ab))
    sep = "" if J else " "
    # 「20日ぶん」の意味（取引は前の日: 需給調整市場は前日の11:30〜14:00に入札・15:00までに約定＝取引所の決まり。頁の「データの時点」も同じ）。訳の文に「◯日ぶん」が出る日だけ
    if rows and is_day(e.get("latest_day")) and is_day(pd):
        if J and "日ぶん" in "".join(rows):
            intro += "「%d日ぶん」は、%d日に使う待機を、前の日の%d日に売り買いした分です。" % (int(e["latest_day"][8:]), int(e["latest_day"][8:]), int(pd[8:]))
        elif not J and "For " in "".join(rows):
            intro += " “For %s” means the standby used on %s, which is bought and sold the day before (%s)." % (md_en(e["latest_day"]), md_en(e["latest_day"]), md_en(pd))
    if rows:                                          # 「上限の10円」の意味（2026-12-20 素人の目: 上限は払われる最高額、がここでは出てこなかった）
        if J and "上限" in "".join(rows):
            intro += "「上限」は、待機の値段で払われる最高額です。"
        elif not J and re.search(r"price cap|upper limit|\bcap\b", "".join(rows), re.I):
            intro += " The “price cap” is the highest price that is paid for standby."
    body = '<span class="fl-nh">%s</span><span class="fl-ni">%s</span>' % (esc(news_title(mv, lang)), esc(intro))
    if rows:
        body += '<ol class="fl-mvs">%s</ol>' % "".join(rows)
    if rows:                                          # 値段がなぜそう動くかの説明と、「まだ分かっていません」の意味は、頭に1回だけ（毎日読む人には同じ文なので、たたんでおく）
        body += '<details class="fl-nd"><summary>%s</summary><p>%s</p></details>' % (esc("読み方: 値段が動くしくみ" if J else "How to read this: why prices move"), esc(("送配電会社は、安い申し込みから順に買います。だから、買う量が増えるか申し込みが減ると、高い申し込みまで買われて、値段は上がります。逆の時は、下がります。" if J else
                                                   "The grid company buys the cheapest offers first. So when it buys more or fewer offers come in, pricier offers get bought and the price rises. The reverse makes it fall.")
                                                  ))                       # 「出来事はまだ分かっていません」の意味は、「きょうの要点」の頭の1行（fl-key）に移した（同じ文を2回出さない）
    dr = {r["code"]: r for r in (e.get("day") or {}).get("rows") or []}
    main3 = [c for c in ("1-0", "4-0", "3-2") if num_ok((dr.get(c) or {}).get("price"))]
    if main3:
        nat = ("全国の平均: %s" % "・".join("%s %s円" % (PROD_JA[c], f(dr[c]["price"])) for c in main3)) if J else \
            "National averages: %s" % " · ".join("%s %s yen" % (PROD_EN[c].lower(), f(dr[c]["price"])) for c in main3)
        body += '<span class="fl-nat2">%s%s</span>' % (esc(nat), go("national", "全国の図へ" if J else "National charts"))
    li.append('<li class="fl-news"><span class="k">%s</span>%s</li>' % (esc("大きく動いた所" if J else "Big moves"), body))
    # 2 これから1週間で変わる事
    ah = mv["ahead"]
    dirs = news_dirs(d, mv)
    dir_days = {(nd["date"], nd.get("kind")) for _, _, nd in dirs}   # 見通しの段で、管区と待機を名指しして言う日（ここでは日付だけにして、同じ話を2回しない）
    its = "".join(news_ahead(dict(it, effect_ja=None, effect_en=None, effect_cert=None) if (it.get("date"), {"weekday": "off_to_weekday", "off": "weekday_to_off"}.get(it.get("kind"))) in dir_days else it, lang)
                  for it in ah["items"] if isinstance(it, dict))
    if its:
        b2 = '<ul class="fl-ahs">%s</ul>' % its
        nt = ah.get("note_ja" if J else "note_en") or ""
        if nt and _clean(lang, nt):
            b2 += '<span class="w">%s</span>' % esc(nt)
    else:
        b2 = '<span class="t">%s</span>' % esc("これから1週間に、日付の決まっている変わり目は見つかりませんでした。" if J else "We found no dated changes in the next 7 days.")
    li.append('<li class="fl-news"><span class="k">%s</span>%s%s</li>' % (esc("これから1週間で変わる事" if J else "What changes in the next 7 days"), b2,
                                                                       go("schedule", "予定と材料へ" if J else "Schedule and inputs") if L else ""))
    # 3 見通し: 日による上がり下がりが言える所だけ。無ければ全国の水準と幅
    if L or dirs:
        rest = ("ほかの管区と待機は、日による上がり下がりを過去のデータでは読めません。そこで、いまの値段が続くとした見通しと幅を、図に出しています。" if J else
                "For other areas and products, past data cannot tell whether the next day will be higher or lower, so the charts show the current level and range.")
        nat_t = news_dirs_text(dirs, lang) if dirs else (lead_text(d, L, lang, NAT)[0] if L else "")
        dtt = news_daytype_text(d, mv, lang)
        if dtt:
            nat_t = (nat_t + sep + dtt) if nat_t else dtt
        v = ['<span class="fl-nat">%s</span>' % esc(nat_t)]
        for a, slug in AREA_SLUG.items():
            mine = [news_dir_text(c, a2, nd, lang) for c, a2, nd in dirs if a2 == a][:2]
            at = sep.join(mine) if mine else (lead_text(d, L, lang, a)[0] if L else "")
            v.append('<span class="fl-ao" data-area="%s" hidden>%s</span>' % (slug, esc(at)))
        li.append('<li class="fl-news"><span class="k">%s</span>%s<span class="w">%s</span>%s</li>' % (esc("見通し" if J else "Outlook"), "".join(v), esc(rest),
                                                                                                   go("outlook", "見通しの図へ" if J else "Outlook charts") if L else ""))
    # 4 管区の違い（一次調整力・短く。最新の1日の数が無い日は今月ここまでの平均＝今までの頭と同じ決め方）
    day = e["day"]["date"]
    ys = [(a, ((hm or {}).get("1-0") or {}).get(AREA_SLUG[a], {}).get("y")) for a in AREA_SLUG]
    hi, lo = _best(ys), _best(ys, False)
    t = ""
    if hi and lo and hi[0] != lo[0]:
        t = ("管区を並べると、%sの一次調整力は、いちばん高い%sが%s円、いちばん安い%sが%s円でした。" % (md_ja(day), hi[0], f(hi[1]), lo[0], f(lo[1]))) if J else \
            "Across areas, primary reserve on %s was highest in %s (%s yen) and lowest in %s (%s yen)." % (md_en(day), AREA_EN[hi[0]], f(hi[1]), AREA_EN[lo[0]], f(lo[1]))
    else:
        ba = ((e.get("detail") or {}).get("by_area") or {}).get("1-0") or {}
        hi, lo = _best([(a, (v or {}).get("avg_price")) for a, v in ba.items()]), _best([(a, (v or {}).get("avg_price")) for a, v in ba.items()], False)
        if hi and lo and hi[0] != lo[0] and hi[0] in AREA_SLUG and lo[0] in AREA_SLUG:
            per = per_ja(e["mtd"]) if J else per_en(e["mtd"])
            t = ("管区を並べると、%sの一次調整力の値段（平均）は、いちばん高い%sが%s円、いちばん安い%sが%s円でした。" % (per, hi[0], f(hi[1]), lo[0], f(lo[1]))) if J else \
                "Across areas, the average price for primary reserve for %s was highest in %s (%s yen) and lowest in %s (%s yen)." % (per, AREA_EN[hi[0]], f(hi[1]), AREA_EN[lo[0]], f(lo[1]))
    if t:
        W = why_of(d)
        if W:
            add = [x for x in (_first_sentence(why_today(W, hi[0], lang), lang), _first_sentence(why_today(W, lo[0], lang), lang)) if x]
            if add:
                t += ("" if J else " ") + ("" if J else " ").join(add)
        li.append('<li class="fl-news"><span class="k">%s</span>%s%s%s</li>' % (esc("管区の違い" if J else "By area"), esc(t), go("why", "高い・安いの理由へ" if J else "Why high or low") if W else "",
                                                                             go("outlook", "管区を並べた図へ" if J else "Areas side by side")))
    return li


def today_block(d, lang, L, hm, moves, m_h):
    """きょうの要点（決まった型の文・LLM を使わない）: 最新の受渡日の全国の値段と前の日からいちばん動いた商品／管区の違い／あすとこれから1週間の見通しと理由／これから7日のうちに決まっている事。
    その下に「今月の動き3つ」（今月ここまでの流れ。報道発表の道具が、この見出しの下の3つの文を読む＝見出しと文の型を変えない）。各行から下の図へ飛べる。"""
    J = lang == "ja"
    e = d["eprx"]
    if L and hm and ahead_of(d):                         # 要点の「管区の違い」は、7つの種類がそろった日どうしで比べる（日付も訳もその日の物）
        hm = hm_data(drop_ahead(d), L)[0]
    pn = (lambda c: PROD_JA[c]) if J else (lambda c: PROD_EN[c])
    day = e["day"]["date"]
    dr = {r["code"]: r for r in e["day"]["rows"]}
    go = lambda frag, t: '<a class="go" href="#%s">%s</a>' % (frag, esc(t))  # noqa: E731
    li = []
    mvr = movers_of(d)
    if mvr:                                          # 大きく動いた所の在る日は、新しい頭（news_block）。無い日は下の今までの頭のまま（1文字も変えない）
        li = news_block(d, lang, L, hm, mvr)
    if not mvr:
        # 1 最新の受渡日（全国）
        main3 = [c for c in ("1-0", "4-0", "3-2") if num_ok((dr.get(c) or {}).get("price"))]
        if main3:
            pv = prev_day_prices(d)
            mv = [(abs(dr[c]["price"] - pv[c]) / pv[c], c) for c in OCODES if num_ok((dr.get(c) or {}).get("price")) and num_ok(pv.get(c)) and pv[c] > 0]
            top = max(mv)[1] if mv else None
            if J:
                t = "%sの分の全国の値段（平均）は、%sでした（速報値）。" % (dw(day, lang), "、".join("%s %s円" % (pn(c), f(dr[c]["price"])) for c in main3))
                if top:
                    t += "前の日からいちばん動いたのは%s（%s円 → %s円）です。" % (pn(top), f(pv[top]), f(dr[top]["price"]))
            else:
                t = "For %s, the national average prices were %s (preliminary)." % (dw(day, lang), ", ".join("%s %s yen" % (pn(c), f(dr[c]["price"])) for c in main3))
                if top:
                    t += " The largest move from the previous day was %s (%s → %s yen)." % (pn(top), f(pv[top]), f(dr[top]["price"]))
            li.append('<li><span class="k">%s</span>%s%s</li>' % (esc("最新の1日" if J else "Latest day"), esc(t), go("national", "全国の図へ" if J else "National charts")))
        # 2 管区の違い（一次調整力）
        ys = [(a, ((hm or {}).get("1-0") or {}).get(AREA_SLUG[a], {}).get("y")) for a in AREA_SLUG]
        hi, lo = _best(ys), _best(ys, False)
        if hi and lo and hi[0] != lo[0]:
            t = ("管区を並べると、%sの一次調整力は、いちばん高い%sが%s円、いちばん安い%sが%s円でした。" % (md_ja(day), hi[0], f(hi[1]), lo[0], f(lo[1]))) if J else \
                "Across areas, primary reserve on %s was highest in %s (%s yen) and lowest in %s (%s yen)." % (md_en(day), AREA_EN[hi[0]], f(hi[1]), AREA_EN[lo[0]], f(lo[1]))
        else:
            ba = (e["detail"].get("by_area") or {}).get("1-0") or {}
            hi, lo = _best([(a, (v or {}).get("avg_price")) for a, v in ba.items()]), _best([(a, (v or {}).get("avg_price")) for a, v in ba.items()], False)
            t = ""
            if hi and lo and hi[0] != lo[0] and hi[0] in AREA_EN and lo[0] in AREA_EN:
                per = per_ja(e["mtd"]) if J else per_en(e["mtd"])
                t = ("管区を並べると、%sの一次調整力の値段（平均）は、いちばん高い%sが%s円、いちばん安い%sが%s円でした。" % (per, hi[0], f(hi[1]), lo[0], f(lo[1]))) if J else \
                    "Across areas, the average price for primary reserve for %s was highest in %s (%s yen) and lowest in %s (%s yen)." % (per, AREA_EN[hi[0]], f(hi[1]), AREA_EN[lo[0]], f(lo[1]))
        W = why_of(d)
        if t and W and hi and lo and hi[0] in AREA_SLUG and lo[0] in AREA_SLUG and hi[0] != lo[0]:
            add = [x for x in (why_today(W, hi[0], lang), why_today(W, lo[0], lang)) if x]
            if add:
                t += ("" if J else " ") + ("" if J else " ").join(add)
        if t:
            li.append('<li><span class="k">%s</span>%s%s%s</li>' % (esc("管区の違い" if J else "By area"), esc(t), go("why", "高い・安いの理由へ" if J else "Why high or low") if W else "",
                                                                 go("outlook", "管区を並べた図へ" if J else "Areas side by side")))
        # 3 あすとこれから1週間の見通し（選んだ管区の文に替わる）と理由
        if L:
            v = ['<span class="fl-nat">%s</span>' % esc(lead_text(d, L, lang, NAT)[0])]
            for a, slug in AREA_SLUG.items():
                v.append('<span class="fl-ao" data-area="%s" hidden>%s</span>' % (slug, esc(lead_text(d, L, lang, a)[0])))
            why = ("理由: 値段は、決まりが変わらない間は、前の日の近くになりやすいものです。上がるか下がるかは、過去のデータではほとんど読めません。そこで、いまの値段が続くと見ています。かっこの中は幅で、過去の試しで10回のうち約8回、実際の値が入った範囲です。" if J else
                   "Why: while the rules stay unchanged, prices tend to stay near the previous day's level. Whether they will rise or fall can hardly be predicted from past data, so the outlook assumes the current level continues. "
                   "The range in brackets is where the actual value fell about 8 times in 10 in past tests.")
            tmr = _TW["first"] or (datetime.date.fromisoformat(outlook_of(d)["made_on"]) + datetime.timedelta(days=1)).isoformat()
            k3 = (("あす %s・これから1週間" % dw(tmr, lang)) if J else "Tomorrow, %s, and next 7 days" % dw(tmr, lang)) if tw_is_tom() else \
                (("%s・これから1週間" % dw(tmr, lang)) if J else "%s and the next 7 days" % dw(tmr, lang))
            if _TW["mix"]:
                k3 = "次の日・これから1週間" if J else "Next day and next 7 days"
            li.append('<li><span class="k">%s</span>%s%s<span class="w">%s</span></li>' % (esc(k3),
                                                                                        "".join(v), go("outlook", "見通しの図へ" if J else "Outlook charts"), esc(why)))
            try:
                li.append('<li><span class="k">%s</span>%s%s</li>' % (esc("これから7日" if J else "Next 7 days"), esc(next7(d, L, lang)), go("schedule", "予定と材料へ" if J else "Schedule and inputs")))
            except Exception as ex:  # noqa: BLE001
                print("注: これから7日の予定の1行を作れなかった: %s" % str(ex)[:120])
    out = '<p class="fl-key">%s</p>' % esc(
        "「確かです」「おそらく、です」「まだ分かっていません」の印は、その理由がどれだけ確かかを示します。「出来事はまだ分かっていません」は、休みの日・必要量・揚水発電所・発電所の停止の、どれにも当たらなかった所です。" if J else
        "The labels “Established”, “Probably” and “Not yet known” show how sure each explanation is. “Cause not yet identified” means the move matched none of: non-working days, required volumes, pumped storage, plant outages.") if li else ""
    out += '<ul class="fl-today">%s</ul>' % "".join(li) if li else ""
    out += '\n<h2 class="fl-h2s">%s</h2>\n<ul class="rp-three">%s</ul>\n<p class="md-note">%s</p>' % (
        esc(m_h), "".join("<li>%s</li>" % esc(m) for m in moves),
        ('今月1日からの毎日の図は、<a href="#national">全国の流れ</a> と <a href="#jepx">卸電力市場</a> に。「申し込み ÷ 買う量」は、売り手の申し込みの量を、送配電会社が買う量で割った値で、「買う量100に対して、申し込みが◯」とも読めます（1倍なら100、2倍なら200）。100を超えると、売りたい人が買う量より多く集まったという意味です。円/kWh は、電気 1kWh あたりの値段です。4時間の値差は、その日のいちばん高い4時間と安い4時間の平均の差で、蓄電池が安い時にためて高い時に出して稼ぐ余地の目安です。どちらも収益を示すものではありません。' if J else
         'Daily charts from the 1st are under <a href="#national">National trend</a> and <a href="#jepx">Wholesale electricity market</a>. “Offers ÷ volume sought” is the volume of offers divided by the volume the grid company buys; it can also be read as “offers per 100 of volume sought” (1× is 100, 2× is 200). Above 100, more people want to sell than the grid company wants to buy. Yen/kWh is the price of 1 kWh of electricity. '
         'The 4-hour spread is the average of the day\'s 4 most expensive hours minus the average of its 4 cheapest, a rough guide to what a battery could gain by charging when cheap and discharging when dear. Neither is a revenue figure.'))
    return out + "\n" + colcards(lang, ["top"], head=("数字の「なぜ」は、コラムで" if J else "The why behind the numbers is in the columns"))


# ------------------------------------------------------------------ 管区ごとの値段の訳（eprx.why・#why）
# 2026-11-30 中島「なんで北陸高いの？なんで東京安いの？そういこと知りたい」: 「9管区を並べる」図のすぐ下に、管区ごとの
# 「売りの札 ÷ 買う量」「通った割合」「値段」を並べた図と、決まった型の短い文（束の型 kind ごと・因果は言い切らず、しくみと事実だけ）。
WHY_CSV = "balancing-area-why.csv"
WHY_AGO_DIFF = 0.30          # 3か月前の月の平均と、値段がこれ以上（割合）違う時だけ、比べの文を足す
WHY_DAY_BID = 2.0            # 7日の中で札の量が平均の何倍（か何分の1）違う日を「札が◯MWだった日」に出すか
WHY_BAR_MAX = 5.0            # 右の棒の目盛り（0〜5倍）
WHY_CAP_HI = 30              # 上限の近くの札が通ったコマの割合（%・四捨五入した値）がこれ以上＝「上限（◯円）の近くの札が、コマの◯%で通っています」・事実だけの行の札「上限近くも通る」
WHY_CAP_LO = 5               # これ以下＝「ほとんど通っていません」・事実だけの行の札「上限近くは通らない」（間は割合だけ・札なし）
WCSS = """
.fl-why{margin:8px 0 20px;max-width:1000px}
.fl-why .fl-wpc{margin:6px 0 10px}
.fl-wl{margin:0;padding:0;list-style:none}
.fl-wh{display:grid;grid-template-columns:4.6em 1fr 1.3fr;gap:2px 10px;font-size:.74rem;color:var(--text-2);padding:0 6px 4px;line-height:1.35}
.fl-wr{display:grid;grid-template-columns:5.8em 1fr 1.3fr;gap:3px 10px;align-items:center;padding:8px 6px 9px;border-top:1px solid #EEF0F4;cursor:pointer;border-left:3px solid transparent}
.fl-en .fl-wh,.fl-en .fl-wr{grid-template-columns:5.6em 1fr 1.3fr}
.fl-wr:hover{background:#F5F8FF}
.fl-wr.on{background:#EAF1FF;border-left-color:#1D4ED8}
.fl-wr .a{display:flex;align-items:center;justify-content:center;align-self:start;min-height:44px;box-sizing:border-box;padding:4px 6px;border:2px solid #7EA2EE;border-radius:11px;background:#fff;color:#1D4ED8;font-weight:800;font-size:.92rem;line-height:1.3;white-space:nowrap;box-shadow:0 3px 0 rgba(29,78,216,.16)}
.fl-wr.on .a{background:#1D4ED8;border-color:#1D4ED8;color:#fff}
.fl-wr.on .a::before{content:"✓ ";white-space:pre}
.fl-wb{display:grid;grid-template-columns:1fr 4em;align-items:center;gap:6px;min-width:0}
.fl-en .fl-wb{grid-template-columns:1fr 4.6em}
.fl-wb .z{position:relative;height:14px;display:flex;min-width:0}
.fl-wb i{display:block;height:100%;border-radius:3px;flex:none}
.fl-wb b{font-size:.8rem;color:var(--navy);white-space:nowrap;font-weight:700}
.fl-wb b.g{color:var(--text-2);font-weight:500;grid-column:1/-1}
.fl-wp i{background:var(--tc,#1F2A48)}
.fl-wq .z{background:#F4F5F8;border-radius:3px}
.fl-wq .z::after{content:"";position:absolute;left:20%;top:-3px;bottom:-3px;width:2px;background:#222B3A}
.fl-wq i.y{background:var(--tc,#1F2A48);border-radius:3px 0 0 3px}
.fl-wq i.n{background:#B4BECF;border-radius:0 3px 3px 0}
.fl-wq i.y:last-child{border-radius:3px}
.fl-wr .t{grid-column:1/-1;font-size:.84rem;line-height:1.65;color:var(--text);margin:0}
.fl-wr .t .g{color:var(--text-2)}
.fl-wk{display:inline-block;font-size:.7rem;font-weight:800;color:#3B4556;background:#EEF0F5;border-radius:4px;padding:0 5px;margin-right:6px;vertical-align:1px}
.fl-cw{margin-top:6px;padding-top:6px;border-top:1px dashed var(--border);font-size:.8rem;line-height:1.6;color:var(--text-2)}
.fl-cw b{color:var(--navy)}
@media (max-width:600px){.fl-wh,.fl-wr,.fl-en .fl-wh,.fl-en .fl-wr{grid-template-columns:1fr 1fr;gap:4px 12px}.fl-wh span:first-child{display:none}.fl-wr .a{grid-column:1/-1;justify-self:start;min-width:8em}.fl-wb b{font-size:.76rem}}
.fl-wl.fl-wt .fl-wr,.fl-en .fl-wl.fl-wt .fl-wr{grid-template-columns:5.8em 1fr;align-items:start;gap:2px 14px;padding:7px 6px 8px}
.fl-en .fl-wl.fl-wt .fl-wr{grid-template-columns:6.8em 1fr}
.fl-wl.fl-wt .fl-wr .t{grid-column:auto}
@media (max-width:600px){.fl-wl.fl-wt .fl-wr,.fl-en .fl-wl.fl-wt .fl-wr{grid-template-columns:minmax(0,1fr)}}
"""
# v2（束の eprx.why.events.v2 が true の日だけ）: 理由が先・倍率は後ろ。「こうなると、こう動く」の札（fl-wu）・数字の小さな行（fl-wnum）・しくみの説明（fl-wd）・くわしい札の側ごとの段（fl-cws）
WHY_CSS_V2 = """
.fl-wuh{font-size:.95rem;color:var(--navy);margin:14px 0 6px;font-weight:800}
.fl-wus{margin:0 0 12px;max-width:980px}
.fl-wu{margin:0 0 9px}
.fl-wu>summary b{color:#1D4ED8;font-weight:800}
.fl-wu>summary .ar{margin-left:4px}
.fl-wu>summary .fl-wun{margin-left:8px;font-size:.76rem;font-weight:700;color:#3B4556;overflow-wrap:anywhere}
.fl-wu>summary .fl-wun.z{color:var(--text-2);font-weight:500}
.fl-wu .b{padding:9px 14px 6px;font-size:.86rem;line-height:1.7}
.fl-wu .b p{margin:0 0 5px}
.fl-wu .b .sz{font-size:.8rem;color:var(--text-2)}
.fl-wu .b .h{font-weight:800;color:var(--navy);margin-right:6px}
.fl-wd{margin:8px 0 10px}
.fl-wd p{font-size:.88rem;line-height:1.75;color:var(--text-2);margin:4px 0 6px}
.fl-wr .t .fl-wnum{display:block;font-size:.76rem;line-height:1.55;color:var(--text-2);margin-top:2px}
.fl-cws{margin:4px 0 0}
.fl-cws .h{display:block;font-size:.74rem;font-weight:800;color:var(--navy)}
.fl-cws.r{font-size:.76rem}
@media (max-width:600px){.fl-wu>summary .fl-wun{font-size:.72rem;margin-left:6px}}
"""
WHY_KIND_JA = {"tiny": "申し込みがごく少ない", "pick": "安い申し込みから買われる", "cheap": "申し込みが多く、ほぼ買われる", "short": "申し込みが足りない", "plain": "", "noreq": "買う量がほぼ0", "none": "買われた申し込みなし"}
WHY_KIND_EN = {"tiny": "Very few offers", "pick": "Cheapest offers are bought", "cheap": "Many offers, nearly all bought", "short": "Offers fall short", "plain": "",
               "noreq": "Almost no volume sought", "none": "Nothing bought"}
WHY_CAPK_JA = {"hi": "上限近くも買われる", "lo": "上限近くは買われない"}          # 事実だけ（plain）の行にだけ付ける札
WHY_CAPK_EN = {"hi": "Near-cap offers are bought too", "lo": "Near-cap offers are not bought"}


def _wcapv(v):
    """上限の円（10 → "10"・7.21 → "7.21"）。"""
    return ("%d" % round(v)) if abs(v - round(v)) < 1e-9 else ("%.2f" % v)


def why_cap(W, c, a):
    """(上限の円, 上限の近くの札が通ったコマの割合 0〜1, 落札のあったコマの数) か None（上限の無い商品・数えられない日・束が古い形）。"""
    caps = (W.get("basis") or {}).get("caps")
    x = _wx(W, c, a)
    if not isinstance(caps, dict) or not num_ok(caps.get(c)) or not x:
        return None
    ch, n = x["w7"].get("cap_hit"), x["w7"].get("cap_n")
    if not num_ok(ch) or not num_ok(n) or n <= 0 or not 0 <= ch <= 1:
        return None
    return caps[c], ch, int(n)


def why_cap_level(ch):
    """割合（0〜1）→ "hi"（30%以上）・"lo"（5%以下）・""（間）。四捨五入した % で決める（文の数字と札が食い違わない）。"""
    pc = round(ch * 100)
    return "hi" if pc >= WHY_CAP_HI else ("lo" if pc <= WHY_CAP_LO else "")


def _wcpct(ch, lang):
    if 0 < ch < 0.005:
        return "1%未満" if lang == "ja" else "under 1%"
    return _wpct(ch) + "%"


def why_cap_text(W, c, a, lang):
    """上限のある商品の、どの型の文にも後ろに足す1文（事実だけ）。出せない時は ""。"""
    cp = why_cap(W, c, a)
    if not cp:
        return ""
    cap, ch, _ = cp
    J, lv, pc = lang == "ja", why_cap_level(ch), _wcpct(ch, lang)
    if lv == "hi":
        return ("値段の上限（%s円）の近くの申し込みが、30分ごとの区切りの%sで買われています。" % (_wcapv(cap), pc)) if J else " Offers near the price cap (%s yen) were bought in %s of 30-minute periods." % (_wcapv(cap), pc)
    if lv == "lo" and ch == 0:
        return "値段の上限の近くの申し込みは、買われていません（30分ごとの区切りの0%）。" if J else " Offers near the price cap were not bought (0% of 30-minute periods)."
    if lv == "lo":
        return ("値段の上限の近くの申し込みは、ほとんど買われていません（30分ごとの区切りの%s）。" % pc) if J else " Offers near the price cap were almost never bought (%s of 30-minute periods)." % pc
    return ("値段の上限の近くの申し込みが買われたのは、30分ごとの区切りの%sです。" % pc) if J else " Offers near the price cap were bought in %s of 30-minute periods." % pc


def why_slot(W, c, lang):
    """札の本数の単位（束の basis.slot_min＝直近7日のその商品の取引の単位）。"""
    m = ((W.get("basis") or {}).get("slot_min") or {}).get(c)
    if m == 30:
        return "30分ごとに" if lang == "ja" else "per 30-minute period"
    if m == 180:
        return "3時間ごとに" if lang == "ja" else "per 3-hour block"
    return "取引の時間ごとに" if lang == "ja" else "per time block"


def why_cap_note(W, lang):
    """数え方の注に足す、上限の近くの札の数え方と、使った上限（束の basis.caps）。出せない日は ""。"""
    caps = (W.get("basis") or {}).get("caps")
    if not isinstance(caps, dict) or not caps:
        return ""
    J = lang == "ja"
    grp = {}
    for c in SIMPLE_ORDER:
        if num_ok(caps.get(c)):
            grp.setdefault(caps[c], []).append(PROD_JA[c] if J else PROD_EN[c])
    if not grp:
        return ""
    off = [PROD_JA[c] if J else PROD_EN[c] for c in SIMPLE_ORDER if c != "3-2" and not num_ok(caps.get(c)) and (W.get("by_code") or {}).get(c)]
    if J:
        t = "値段の上限の近くの申し込みが買われた割合とは、次の数え方です。買われた申し込みがあった30分ごとの区切りのうち、その管区でいちばん高く買われた値段が、値段の上限の99%以上だった区切りの割合です。値段の上限は" + "、".join(
            "%sが%s円" % ("・".join(v), _wcapv(k)) for k, v in sorted(grp.items(), key=lambda kv: -kv[0])) + "で、三次調整力②には値段の上限がありません。"
        if num_ok(caps.get("2-2")) or num_ok(caps.get("3-1")):      # 7.21円の上限より高い値段が出る訳（二次②・三次①の数字には複合商品の申し込みも入る）
            t += "二次調整力②と三次調整力①の数字には、上限が10円の複合商品の申し込みも入るので、7.21円より高い値段も出ます。"
        if off:
            t += "%sは、この割合を出していません。" % "・".join(off)
        return t
    t = ("Share of 30-minute periods in which offers near the price cap were bought: among the periods in which something was bought, the share in which the highest price paid in the area was at least 99% of the cap. The cap is " +
         "; ".join("%s yen for %s" % (_wcapv(k), ", ".join(v)) for k, v in sorted(grp.items(), key=lambda kv: -kv[0])) + "; tertiary reserve 2 has no cap.")
    if num_ok(caps.get("2-2")) or num_ok(caps.get("3-1")):
        t += " Figures for secondary reserve 2 and tertiary reserve 1 also include composite-product offers, which are capped at 10 yen, so prices above 7.21 yen can appear."
    if off:
        t += " This share is not shown for %s." % ", ".join(off)
    return t


def why_of(d):
    """使ってよい eprx.why か None（形がそろい、最新の日が需給調整市場の実績の最新の日と同じ）。"""
    e = (d.get("_base") or d).get("eprx") or {}
    W = e.get("why")
    if not isinstance(W, dict) or not isinstance(W.get("by_code"), dict) or not isinstance(W.get("basis"), dict):
        return None
    if W["basis"].get("latest") != e.get("latest_day") or not is_day(W["basis"].get("from")):
        return None
    return W if any(isinstance(v, dict) and v for v in W["by_code"].values()) else None


def _wx(W, c, a):
    x = ((W or {}).get("by_code") or {}).get(c) or {}
    x = x.get(a)
    return x if isinstance(x, dict) and isinstance(x.get("w7"), dict) else None


def _wr(r, lang):
    """倍の数（1倍以上は小数1桁・1倍未満は2桁）。"""
    return ("%.1f" % r) if r >= 1 else ("%.2f" % r)


def _wpct(v):
    """割合（0〜1）→ 「◯」%（整数）。"""
    return "%d" % round(v * 100)


def _wmw(v, lang):
    if v < 0.5:
        return "1MW未満" if lang == "ja" else "under 1 MW"
    return ("%dMW" % round(v)) if lang == "ja" else "%d MW" % round(v)


def why_cheapish(W, c, a):
    """その管区の直近7日の値段が、9管区の値段の真ん中以下か（「安い値付け」と言ってよいか）。"""
    ps = sorted(x["w7"]["price"] for x in ((W["by_code"].get(c) or {}).values()) if isinstance(x, dict) and num_ok((x.get("w7") or {}).get("price")))
    me = _wx(W, c, a)
    if not ps or not me or not num_ok(me["w7"].get("price")):
        return False
    return me["w7"]["price"] <= ps[(len(ps) - 1) // 2]


def why_ago_ok(x):
    """3か月前の月の比べを出すか（その月の平均が在り、値段が WHY_AGO_DIFF 以上違う）。"""
    ag, w = x.get("ago"), x.get("w7") or {}
    return bool(isinstance(ag, dict) and num_ok(ag.get("price")) and ag["price"] > 0 and num_ok(w.get("price")) and abs(w["price"] / ag["price"] - 1) >= WHY_AGO_DIFF
                and re.match(r"^\d{4}-\d\d$", ag.get("month") or ""))


# ---- 出来事の理由（束の eprx.why.by_code.<商品>.<管区>.reasons と outlook.why_events。束に無ければ、頁は今までどおりの文）
# 2026-11-30 中島「揚水が契約してとか火力がとまってとか曇が続く予定だから、休日があるからとかもっと理由をつけてわかりやすくして。札が多いか、需要が多い少ないとかじゃなくて。
# 納得感を持ってほしい」。文は作業域の bin/market_why_events.py が作る（過去の日で向きを確かめた型だけ・旗 market_why_events_enabled の後ろ）。頁は出す場所だけを決める:
# 出来事の文を頭に出し、比の説明（◯倍・通った割合）は後ろに「数字で見ると」として残す。同じ事（上限の近くの札・3か月前の月との比べ）は2度言わない。
def why_events(x, lang):
    """1つの管区×商品の出来事の理由。返り: {text: 全部の理由をつないだ文, cap・rule: その中で上限の近くの札・決まりの替わりをもう言った,
    top: いちばんの訳の1文（短い版が在ればそれ。9管区を並べる段に出す）, top_cap・top_rule: その1文が同じ事をもう言った,
    lead: きょうの要点に出す1文（いちばんの訳が、出来事か取引の結果の時だけ）}。"""
    out = {"text": "", "lead": "", "cap": False, "rule": False, "top": "", "top_cap": False, "top_rule": False}
    rs = x.get("reasons") if isinstance(x, dict) else None
    if not isinstance(rs, list):
        return out
    ok = [r for r in rs if isinstance(r, dict) and isinstance(r.get(lang), str) and r[lang].strip()]
    out["text"] = ("" if lang == "ja" else " ").join(r[lang].strip() for r in ok)
    ld = next((r for r in ok if r.get("lead")), None)
    if ld:
        sh = ld.get("short_" + lang)                       # 短い1文（束に在れば。無ければ、いちばんの訳の文そのもの）
        short = isinstance(sh, str) and bool(sh.strip())
        out["top"] = sh.strip() if short else ld[lang].strip()
        out["top_cap"] = bool(ld.get("says_cap")) and not short      # 短い版は、上限の近くの札の添えを省いている
        out["top_rule"] = ld.get("type") == "rule"
        if ld.get("cls") in ("event", "outcome"):          # いつもの形の説明（表どおり買う など）は、きょうの要点には使わない
            out["lead"] = out["top"]
    out["cap"] = any(r.get("says_cap") for r in ok)
    out["rule"] = any(r.get("type") == "rule" for r in ok)
    return out


def _after(r, ld):
    """予定の理由 r のうち、ld より後の日が書いてある物だけ（when は、その最初の日に替える）。when が無いか ld より後なら、そのまま。無ければ None。"""
    if not isinstance(r, dict) or not is_day(r.get("when")) or r["when"] > ld:
        return r
    y, out = int(ld[:4]), []
    for m, q in re.findall(r"(\d{1,2})月(\d{1,2})日", r.get("ja") or ""):
        for yy in (y, y + 1):
            x = "%04d-%02d-%02d" % (yy, int(m), int(q))
            if is_day(x) and 0 < (datetime.date.fromisoformat(x) - datetime.date.fromisoformat(ld)).days <= 14:
                out.append(x)
    return dict(r, when=min(out)) if out else None


def why_events_ahead(d, c, a, S, lang):
    """1つの札（商品×範囲）の、あす・これから1週間の出来事の理由（束の outlook.why_events）。返り: [理由]。
    1週間を出している札は1週間の理由を先に取り、あすの理由は同じ種類が無い物だけ足す（同じ出来事を2度言わない）。全国共通の理由は全国の札にだけ出す。"""
    o = outlook_of(d) or {}
    we = o.get("why_events")
    if not isinstance(we, dict) or we.get("made_on") != o.get("made_on"):
        return []
    x = dig(we, "by_code", c, a)
    if not isinstance(x, dict):
        return []
    ld = code_day(d, c) if d.get("_kind") == c else ""      # 先に届いた種類: もう値段の決まった日だけの予定は出さない（後の日も書いてある理由は、その日の札を付けて残す）
    if ld:
        x = {k: [r for r in (_after(r, ld) for r in x.get(k) or []) if r] for k in ("week", "tomorrow")}
    good = lambda r: isinstance(r, dict) and isinstance(r.get(lang), str) and r[lang].strip() and not (r.get("common") and a != NAT)  # noqa: E731
    wk = [r for r in (x.get("week") or []) if good(r)] if S.get("weeks") else []
    tm = [r for r in (x.get("tomorrow") or []) if good(r)] if S.get("tom") else []
    kinds = {r.get("type") for r in wk}
    return wk + [r for r in tm if r.get("type") not in kinds]


def why_text(W, c, a, lang, full=False):
    """管区の訳の文（直近7日）。束に出来事の理由が在れば、それを頭に出し、比の説明は後ろに「数字で見ると」として残す。作れない時は ""。
    full=False＝9管区を並べる段（#why）: いちばんの訳の短い1文と数字だけ（並べて比べられる長さに）。full=True＝選んだ管区のくわしい札: 全部の理由と数字。"""
    x = _wx(W, c, a)
    if not x:
        return ""
    ev = why_events(x, lang)
    if not ev["text"]:
        return why_text_ratio(W, c, a, lang)
    head = ev["text"] if (full or not ev["top"]) else ev["top"]
    cap, rule = (ev["cap"], ev["rule"]) if (full or not ev["top"]) else (ev["top_cap"], ev["top_rule"])
    t = why_numbers(W, c, a, lang, cap=not cap, ago=not rule)
    return head + ((("数字で見ると、" if lang == "ja" else " In numbers: ") + t) if t else "")


def why_day_note(x, lang):
    """札がごく少ない管区の「札が◯MWだった◯日は◯円でした。」（7日の中で札の量が平均の WHY_DAY_BID 倍か何分の1か違う日が在る時だけ）。"""
    w = x["w7"]
    bid = w.get("bid")
    dd = [y for y in (w.get("day_hi"), w.get("day_lo")) if isinstance(y, dict) and num_ok(y.get("bid")) and num_ok(y.get("price")) and is_day(y.get("date"))]
    dd = [y for y in dd if num_ok(bid) and bid > 0 and y["bid"] > 0 and max(y["bid"] / bid, bid / y["bid"]) >= WHY_DAY_BID]
    if not dd:
        return ""
    y = max(dd, key=lambda y: max(y["bid"] / bid, bid / y["bid"]))
    return ("申し込みが%sだった%sは、値段が%s円でした。" % (_wmw(y["bid"], lang), md_ja(y["date"]), f(y["price"]))) if lang == "ja" else \
        " On %s, with %s of offers, the price was %s yen." % (md_en(y["date"]), _wmw(y["bid"], lang), f(y["price"]))


def why_ago_note(x, lang):
    """3か月前の月の比べの1文（値段が WHY_AGO_DIFF 以上違う時だけ）。"""
    if not why_ago_ok(x):
        return ""
    ag = x["ago"]
    m = int(ag["month"][5:7])
    rr = ag.get("ratio")
    return ("%d月の値段は%s円%sでした。" % (m, f(ag["price"]), ("（申し込みは買う量の%s倍）" % _wr(rr, lang)) if num_ok(rr) else "")) if lang == "ja" else \
        " In %s the price was %s yen%s." % (MONTHS_EN[m - 1], f(ag["price"]), (" (offers %s times the volume sought)" % _wr(rr, lang)) if num_ok(rr) else "")


def why_numbers(W, c, a, lang, cap=True, ago=True):
    """出来事の文の後ろに残す、数字だけの短い文（売りの札 ÷ 買う量・通った割合。まだ言っていなければ、上限の近くの札と3か月前の月）。
    型の説明は付けない（出来事の文で言っている）。買う量がほぼ0・落札なしの管区は ""。"""
    J = lang == "ja"
    x = _wx(W, c, a)
    if not x:
        return ""
    w, k = x["w7"], x.get("kind")
    r, aw, bid = w.get("ratio"), w.get("award"), w.get("bid")
    if k in ("none", "noreq") or not (num_ok(r) and num_ok(aw)):
        return ""
    if k == "tiny" and num_ok(bid):
        pct = ("1%未満" if r < 0.005 else _wpct(r) + "%") if J else ("under 1%" if r < 0.005 else _wpct(r) + "%")
        t = ("売り手の申し込みは%sです（買う量の%s）。申し込んだうち、買われたのは%s%%です。" % (_wmw(bid, lang), pct, _wpct(aw))) if J else \
            "offers total %s (%s of the volume sought). Of the offers made, %s%% were bought." % (_wmw(bid, lang), pct, _wpct(aw))
        t += why_day_note(x, lang)
    else:
        t = ("売り手の申し込みは、買う量の%s倍です。申し込んだうち、買われたのは%s%%です。" % (_wr(r, lang), _wpct(aw))) if J else \
            "offers are %s times the volume sought. Of the offers made, %s%% were bought." % (_wr(r, lang), _wpct(aw))
        b = w.get("band") if isinstance(w.get("band"), dict) else {}
        if k == "cheap" and num_ok(b.get("p10")) and num_ok(b.get("p90")):
            t += ("買われた申し込みは、30分ごとの区切りの多くで、%s〜%s円の値段です。" % (f(b["p10"]), f(b["p90"]))) if J else \
                 " In most 30-minute periods, the offers that were bought were priced at %s–%s yen." % (f(b["p10"]), f(b["p90"]))
    if cap:
        t += why_cap_text(W, c, a, lang)
    if ago:
        t += why_ago_note(x, lang)
    return t


def why_text_ratio(W, c, a, lang):
    """管区の訳の文のうち、比の説明（売りの札 ÷ 買う量・通った割合。直近7日・型ごと）。束に出来事の理由が無い時の文＝今までの文。作れない時は ""。"""
    J = lang == "ja"
    x = _wx(W, c, a)
    if not x:
        return ""
    w, k = x["w7"], x.get("kind")
    r, aw, bid = w.get("ratio"), w.get("award"), w.get("bid")
    nb = x.get("n_bid")
    nbt = ""
    if num_ok(nb) and nb >= 1:
        nbt = ("・%s申し込み%d件ほど" % (why_slot(W, c, lang), round(nb))) if J else "; about %d offers %s" % (round(nb), why_slot(W, c, lang))
    t = ""
    if k == "none":
        t = "この7日、この管区にある発電所や蓄電池の申し込みは、買われていません。" if J else "In the last 7 days, no offers from power plants or batteries in this area were bought."
    elif k == "noreq":
        t = "この管区の買う量はほぼ0です。買われた分は、ほかの管区の送配電会社が買った分です。" if J else \
            "The volume sought in this area is almost zero. What was bought here was bought by grid companies in other areas."
    elif not (num_ok(r) and num_ok(aw)):
        return ""
    elif k == "tiny":
        pct = ("1%未満" if r < 0.005 else _wpct(r) + "%") if J else ("under 1%" if r < 0.005 else _wpct(r) + "%")
        t = ("売り手の申し込みが%s（買う量の%s%s）しかありません。申し込んだうち%s%%が買われ、値段は、その少ない申し込みの値段で決まります。" % (_wmw(bid, lang), pct, nbt, _wpct(aw))) if J else \
            ("Offers total only %s (%s of the volume sought%s). Of the offers made, %s%% were bought, so the price is set by the prices on those few offers." % (_wmw(bid, lang), pct, nbt, _wpct(aw)))
        t += why_day_note(x, lang)
    elif k == "pick":
        t = ("売り手の申し込みが、買う量の%s倍%sあります。安い申し込みから買われ、申し込んだうち%s%%が買われました。" % (_wr(r, lang), ("（%s）" % nbt[1:]) if nbt else "", _wpct(aw))) if J else \
            ("Offers are %s times the volume sought%s. The cheapest are bought first; %s%% of the offers were bought." % (_wr(r, lang), (" (%s)" % nbt[2:]) if nbt else "", _wpct(aw)))
    elif k == "cheap":
        t = ("売り手の申し込みは、買う量の%s倍あります。そのうち%s%%が買われています。" % (_wr(r, lang), _wpct(aw))) if J else \
            "Offers are %s times the volume sought, and %s%% of them are bought." % (_wr(r, lang), _wpct(aw))
        b = w.get("band") if isinstance(w.get("band"), dict) else {}
        if num_ok(b.get("p10")) and num_ok(b.get("p90")):
            low = why_cheapish(W, c, a)
            t += ("買われた申し込みは、30分ごとの区切りの多くで、%s〜%s円の%s値段です。" % (f(b["p10"]), f(b["p90"]), "安い" if low else "")) if J else \
                 " In most 30-minute periods, the offers that were bought were priced at %s–%s yen%s." % (f(b["p10"]), f(b["p90"]), ", a low level" if low else "")
    elif k == "short":
        t = ("売り手の申し込みは、買う量の%s倍で、買う量より少ない状態です。申し込んだうち%s%%が買われ、値段には、売り手が付けた値段がそのまま表れやすくなります。" % (_wr(r, lang), _wpct(aw))) if J else \
            ("Offers are %s times the volume sought, so they fall short of it. Of the offers made, %s%% were bought, so the price tends to reflect the prices offered." % (_wr(r, lang), _wpct(aw)))
    else:
        t = ("売り手の申し込みは、買う量の%s倍です。申し込んだうち、買われたのは%s%%です。" % (_wr(r, lang), _wpct(aw))) if J else \
            "Offers are %s times the volume sought. Of the offers made, %s%% were bought." % (_wr(r, lang), _wpct(aw))
    t += why_cap_text(W, c, a, lang)                 # 上限の近くの札が通ったコマの割合（型の文の後ろ・3か月前の比べの前）
    return t + why_ago_note(x, lang)


def why_today(W, a, lang):
    """きょうの要点の「管区の違い」に足す1文（一次調整力・最新の1日の数字・型は直近7日）。決められない管区は ""。"""
    J = lang == "ja"
    x = _wx(W, "1-0", a)
    st = why_story(W, "1-0", a, lang)                # 管区ごとの訳（束に在る日だけ）: 売りの札の訳と値段の訳をつないだ文
    if st:
        return st
    ev = why_events(x, lang)["lead"]                 # 出来事の理由が束に在れば、そのいちばんの訳（直近7日）
    if ev:
        return ev
    if not x or not isinstance(x.get("latest"), dict):
        return ""
    la, k = x["latest"], x.get("kind")
    r, aw, bid = la.get("ratio"), la.get("award"), la.get("bid")
    if not (num_ok(r) and num_ok(aw) and num_ok(bid)):
        return ""
    an = a if J else AREA_EN[a]
    if k == "tiny":
        pct = ("1%未満" if r < 0.005 else _wpct(r) + "%") if J else ("under 1%" if r < 0.005 else _wpct(r) + "%")
        if J:
            return "この日、%sは、売り手の申し込みが、買う量の%s（%s）しかありませんでした。%s" % (an, pct, _wmw(bid, lang), "申し込まれた分が、ほぼそのまま買われた値段です。" if aw >= 0.8 else "値段は、買われた分（申し込んだうちの%s%%）の平均です。" % _wpct(aw))
        return "In %s, offers were only %s of the volume sought (%s). %s" % (an, pct, _wmw(bid, lang), "Almost all of them were bought at the prices offered." if aw >= 0.8 else
                                                                                "The price (average) reflects the few offers that were bought (%s%% of those made)." % _wpct(aw))
    if k == "pick":
        return ("%sは、売り手の申し込みが買う量の%s倍あります。安い申し込みから買われ、申し込んだうち%s%%が買われました。" % (an, _wr(r, lang), _wpct(aw))) if J else \
               "In %s, offers were %s times the volume sought. The cheapest were bought first, and %s%% of the offers were bought." % (an, _wr(r, lang), _wpct(aw))
    if k == "cheap":
        low = why_cheapish(W, "1-0", a)
        return ("%sは、売り手の申し込みが買う量の%s倍あり、そのうち%s%%が買われました%s。" % (an, _wr(r, lang), _wpct(aw), "（多くの申し込みが安い値段）" if low else "")) if J else \
               "In %s, offers were %s times the volume sought and %s%% of them were bought%s." % (an, _wr(r, lang), _wpct(aw), "; most of the offers were priced low" if low else "")
    if k == "short":
        return ("%sは、売り手の申し込みが買う量の%s倍で、買う量より少ない状態です。値段は、申し込んだうち買われた%s%%の平均です。" % (an, _wr(r, lang), _wpct(aw))) if J else \
               "In %s, offers were %s times the volume sought, so they fell short of it. The price is that of the %s%% of offers that were bought." % (an, _wr(r, lang), _wpct(aw))
    cp = why_cap(W, "1-0", a)                        # 事実だけの型の管区は、上限の近くの札の割合が決め手になる時だけ（30%以上か5%以下・直近7日）
    if k == "plain" and cp and why_cap_level(cp[1]):
        if why_cap_level(cp[1]) == "hi":
            return ("%sは、直近7日に、値段の上限（%s円）の近くの申し込みが、30分ごとの区切りの%sで買われました。" % (an, _wcapv(cp[0]), _wcpct(cp[1], lang))) if J else \
                   "In %s, offers near the price cap (%s yen) were bought in %s of 30-minute periods over the last 7 days." % (an, _wcapv(cp[0]), _wcpct(cp[1], lang))
        return ("%sは、直近7日に、値段の上限の近くの申し込みがほとんど買われていません（30分ごとの区切りの%s）。" % (an, _wcpct(cp[1], lang))) if J else \
               "In %s, offers near the price cap were almost never bought over the last 7 days (%s of 30-minute periods)." % (an, _wcpct(cp[1], lang))
    return ""


# ---- v2（束の eprx.why.events.v2 が true の日だけ）: 理由が先・倍率は後ろ
# 2026-11-30 中島「倍率は結果。理由を知りたい。ちゃんと仕事をやれ」「揚水止まったらとか火力止まったら、曇り続いたらとか理由書いて」。
# 束の側（作業域の bin/market_why_events.py）が足す欄: why.rules（「こうなると、こう動く」の札）・管区の tag（訳の札）・reasons[].side（買う量／売りの札／値段／取引の結果）・
# reasons[].row（9管区を並べる段に出す文）。印の無い束では、頁は前と1バイトも変わらない（ここの関数は v2 の時だけ呼ぶ）。
WHY_SIDES = ("req", "bid", "price", "result")
WHY_SIDE_JA = {"req": "送配電会社が買う量", "bid": "売り手の申し込み", "price": "値段", "result": "取引の結果（数字）"}
WHY_SIDE_EN = {"req": "Volume sought", "bid": "Offers", "price": "Price", "result": "Auction outcome (figures)"}
WHY_UNKNOWN_JA = "この7日の理由は、まだ分かっていません。"
WHY_UNKNOWN_EN = "The reason for these 7 days is not yet understood."
# 「こうなると、こう動く」の札の行き先（出来事の種類＝束の why.rules.items[].key ごと。その話がある COLUMN 54 の組の頁・段の印は付けない）: 頁・日本語の短い題・英語の短い題
WHY_RULE_PAGES = {
    "pumped": ("column-balancing-stats-quantity", "募集量（買う量）の決まり方", "How the volume to buy is set"),
    "need": ("column-balancing-stats-quantity", "募集量（買う量）の決まり方", "How the volume to buy is set"),
    "outage": ("column-balancing-stats-connections", "原子力1基が止まった時の動き", "When one nuclear unit stops"),
    "weather": ("column-balancing-stats-tertiary2", "三次調整力②の別の動き", "Why Tertiary Reserve 2 moves differently"),
    "reserve": ("column-balancing-stats-tertiary2", "三次調整力②の別の動き", "Why Tertiary Reserve 2 moves differently"),
    "holiday": ("column-balancing-stats-daily", "前の日と曜日で、どう動くか", "How prices move with the previous day and weekday"),
}


def why_story(W, c, a, lang):
    """管区ごとの訳（束の eprx.why.by_code.<商品>.<管区>.story。作業域の bin/market_area_reasons.py が旗の後ろで足す）の、きょうの要点・見通しの札に出す文。
    束に無ければ ""（頁は今までどおり）。2026-11-30 中島「北陸、四国含め全国ですべてちゃんと理由を書いて」。"""
    x = _wx(W, c, a) if W else None
    st = x.get("story") if isinstance(x, dict) else None
    t = st.get("today_" + lang) if isinstance(st, dict) else None
    return t.strip() if isinstance(t, str) else ""


def why_areas(W):
    """束に、管区ごとの訳（買う量の訳・売りの札の訳・値段の訳）が在るか（欄 eprx.why.area_reasons）。"""
    return bool(W) and isinstance(W.get("area_reasons"), dict) and why_v2(W)


def why_v2(W):
    """束が v2（理由が先・倍率は後ろ）の見せ方を求めているか（印 eprx.why.events.v2 が true の時だけ）。"""
    return bool(W) and dig(W, "events", "v2") is True


def _wt(o, lang):
    """{"ja": …, "en": …} の、その言葉の字（無い・字でない時は ""）。"""
    v = o.get(lang) if isinstance(o, dict) else None
    return v.strip() if isinstance(v, str) else ""


def _wreasons(x, lang):
    """その言葉の文が在る理由だけ（並びは束のまま）。"""
    rs = x.get("reasons") if isinstance(x, dict) else None
    return [r for r in rs if isinstance(r, dict) and isinstance(r.get(lang), str) and r[lang].strip()] if isinstance(rs, list) else []


def _wside(r):
    s = r.get("side")
    return s if s in WHY_SIDES else "price"


def why_tag(x, lang):
    """管区の名前の横の札（束の tag＝訳の言葉）。無ければ ""。"""
    return _wt(x.get("tag"), lang) if isinstance(x, dict) else ""


def why_v2_row(W, c, a, lang):
    """9管区を並べる段の1行（v2）: (訳の文, 数字の文)。訳＝reasons の row の文（短い版が在ればそれ・束の側で最大2つ）を、そのままつなぐ。row が無ければ、いちばんの訳の短い1文。
    理由が無い管区は「まだ分かっていません」（落札なし・買う量ほぼ0の管区は今の文のまま）。数字は短い1行（why_numbers_short）を後ろに小さく出す（倍率が理由の顔をして出ない）。
    理由の種類（type）の名前には依らない（side・row・lead・cls・short_* だけを見る）。"""
    x = _wx(W, c, a)
    if not x:
        return "", ""
    J = lang == "ja"
    ok = _wreasons(x, lang)
    if not ok:
        if x.get("kind") in ("none", "noreq"):
            return why_text_ratio(W, c, a, lang), ""
        return (WHY_UNKNOWN_JA if J else WHY_UNKNOWN_EN), why_numbers_short(W, c, a, lang)
    rows = [r for r in ok if r.get("row")]
    if rows:
        parts = []
        for r in rows:
            sh = r.get("short_" + lang)
            parts.append(sh.strip() if (isinstance(sh, str) and sh.strip()) else r[lang].strip())
        head = ("" if J else " ").join(parts)
    else:
        ev = why_events(x, lang)
        head = ev["top"] or ev["text"]
    return head, why_numbers_short(W, c, a, lang)


def why_numbers_short(W, c, a, lang):
    """並べる段の行の、数字の短い1行（売りの札 ÷ 買う量 と 通った割合だけ）。札がごく少ない管区は MW と割合。買う量ほぼ0・落札なしの管区は ""。
    上限の近くの札・3か月前の月・値付けの幅は、行には出さず、選んだ管区のくわしい札の「取引の結果（数字）」にだけ出す。"""
    J = lang == "ja"
    x = _wx(W, c, a)
    if not x:
        return ""
    w, k = x["w7"], x.get("kind")
    r, aw, bid = w.get("ratio"), w.get("award"), w.get("bid")
    if k in ("none", "noreq") or not (num_ok(r) and num_ok(aw)):
        return ""
    if k == "tiny" and num_ok(bid):
        pct = ("1%未満" if r < 0.005 else _wpct(r) + "%") if J else ("under 1%" if r < 0.005 else _wpct(r) + "%")
        return ("数字: 申し込みは%s（買う量の%s）。申し込んだうち、買われたのは%s%%" % (_wmw(bid, lang), pct, _wpct(aw))) if J else \
            "Figures: offers total %s (%s of the volume sought). Of the offers, %s%% were bought" % (_wmw(bid, lang), pct, _wpct(aw))
    return ("数字: 申し込みは買う量の%s倍。申し込んだうち、買われたのは%s%%" % (_wr(r, lang), _wpct(aw))) if J else \
        "Figures: offers are %s× the volume sought. Of the offers, %s%% were bought" % (_wr(r, lang), _wpct(aw))


def why_v2_row_html(W, c, a, lang):
    """v2 の行の <p class="t"> の中身（札・訳の文・数字の小さな行）。作れない時は ""。"""
    head, nums = why_v2_row(W, c, a, lang)
    if not head:
        return ""
    tag = why_tag(_wx(W, c, a), lang)
    return '%s%s%s' % (('<span class="fl-wk">%s</span>' % esc(tag)) if tag else "", esc(head),
                       ('<span class="fl-wnum">%s</span>' % esc(nums)) if nums else "")


def why_v2_full_html(W, c, a, lang):
    """選んだ管区のくわしい札の「値段の訳（直近7日）」（v2・HTML）: 理由を側ごと（買う量／売りの札／値段）にまとめ、取引の結果と数字は最後に小さく。作れない時は ""。"""
    x = _wx(W, c, a)
    if not x:
        return ""
    J = lang == "ja"
    sep = "" if J else " "
    ok = _wreasons(x, lang)
    grp = {s: [r[lang].strip() for r in ok if _wside(r) == s] for s in WHY_SIDES}
    ev = why_events(x, lang)
    nums = why_numbers(W, c, a, lang, cap=not ev["cap"], ago=not ev["rule"]).strip()
    out = []
    if not ok:
        if x.get("kind") in ("none", "noreq"):
            grp["result"] = [why_text_ratio(W, c, a, lang)]
        else:
            out.append('<p class="fl-cws">%s</p>' % esc(WHY_UNKNOWN_JA if J else WHY_UNKNOWN_EN))
    if nums:
        grp["result"] = grp["result"] + [("数字で見ると、" if J else "In numbers: ") + nums]
    sh = WHY_SIDE_JA if J else WHY_SIDE_EN
    for s in WHY_SIDES:
        t = sep.join(y for y in grp[s] if y)
        if t:
            out.append('<p class="fl-cws%s"><span class="h">%s</span>%s</p>' % (" r" if s == "result" else "", esc(sh[s]), esc(t)))
    if not out:
        return ""
    tag = why_tag(x, lang)
    return '<div class="fl-cw"><b>%s</b>%s%s</div>' % (esc("値段の理由（直近7日）" if J else "Why this price (last 7 days)"),
                                                       (' <span class="fl-wk">%s</span>' % esc(tag)) if tag else "", "".join(out))


def why_rules_html(W, lang):
    """「こうなると、こう動く」の段（v2・束の why.rules.items）。1枚ずつ閉じた <details class="fl-wu">。表は使わない。欄の欠けた札は出さない。1枚も無ければ ""。"""
    J = lang == "ja"
    its = dig(W, "rules", "items")
    if not isinstance(its, list):
        return ""
    cards = []
    for it in its:
        if not isinstance(it, dict):
            continue
        title, arrow, move, now = (_wt(it.get(k), lang) for k in ("title", "arrow", "move", "now"))
        if not (title and arrow and move and now):
            continue
        size, ahead, nsh = (_wt(it.get(k), lang) for k in ("size", "ahead", "now_short"))
        nn = it.get("now_n")
        zero = isinstance(nn, (int, float)) and not isinstance(nn, bool) and nn == 0
        pg = WHY_RULE_PAGES.get(it.get("key"))
        has_page = bool(pg) and os.path.isfile(os.path.join(KN_ROOT, (pg[0] if J else "en/" + pg[0]) + ".html"))
        href = (("/" if J else "/en/") + pg[0]) if has_page else ""
        b = ['<p>%s</p>' % esc(move)]
        if size:
            b.append('<p class="sz">%s</p>' % esc(size))
        b.append('<p><span class="h">%s</span>%s</p>' % (esc("いま（直近7日）" if J else "Now (last 7 days)"), esc(now)))
        if ahead:
            b.append('<p><span class="h">%s</span>%s</p>' % (esc("これから1週間" if J else "Next 7 days"), esc(ahead)))
        if href:
            b.append('<p><a href="%s">%s</a></p>' % (href, esc(("くわしくは → " + pg[1]) if J else ("More → " + pg[2]))))
        cards.append('<details class="fl-wu"><summary><b>%s</b><span class="ar">%s</span>%s</summary><div class="b">%s</div></details>' % (
            esc(title), esc("→ " + arrow), ('<span class="fl-wun%s">%s</span>' % (" z" if zero else "", esc(nsh))) if nsh else "", "".join(b)))
    if not cards:
        return ""
    return '<div class="fl-wus"><h4 class="fl-wuh">%s</h4>%s</div>' % (esc("こうなると、こう動く" if J else "When this happens, this moves"), "".join(cards))


def why_rows_html(W, c, lang, sel="all", bars=True):
    """1つの商品の、9管区を決まった順（北海道→九州。値段で並べ替えない＝2026-11-30 中島「管区の並びが値段で変わると嫌だ。北海道が最初で最後が九州の並びで固定して。全部」）に
    並べた横棒の組（左＝値段、右＝売りの札÷買う量〔濃い＝通った分〕）と訳の文。bars=False（上に「9管区を並べる」図がある日）は、棒を出さずに管区の名前と訳の文だけ
    （値段と、売りの札÷買う量の棒は、その図に全部の商品ぶん並んでいる＝同じ棒を2回出さない）。"""
    J = lang == "ja"
    v2 = why_v2(W)
    by = W["by_code"].get(c) or {}
    xs = [(a, _wx(W, c, a)) for a in AREA_SLUG if _wx(W, c, a)]
    if not xs:
        return ""
    pmax = max([t[1]["w7"]["price"] for t in xs if num_ok(t[1]["w7"].get("price"))] or [0])
    li = []
    for a, x in xs:
        w = x["w7"]
        p, r, aw = w.get("price"), w.get("ratio"), w.get("award")
        if num_ok(p) and pmax > 0:
            pb = '<span class="z"><i style="width:%.1f%%"></i></span><b>%s</b>' % (max(1.5, 100.0 * p / pmax), esc(("%s円" % f(p)) if J else "%s yen" % f(p)))
        else:
            pb = '<b class="g">%s</b>' % esc("買われた申し込みなし" if J else "nothing bought")
        if num_ok(r):
            tot = 100.0 * min(r, WHY_BAR_MAX) / WHY_BAR_MAX
            yes = tot * (aw if num_ok(aw) else 0)
            over = r > WHY_BAR_MAX
            qb = '<span class="z">%s%s</span>' % (('<i class="y" style="width:%.1f%%"></i>' % max(0.8, yes)) if yes > 0 else "", ('<i class="n" style="width:%.1f%%"></i>' % (tot - yes)) if tot - yes > 0.4 else "")
            qb += '<b>%s%s</b>' % (esc(("%s倍" % _wr(r, lang)) if J else "%s×" % _wr(r, lang)), esc(" →" if over else ""))
            tip = ("売り手の申し込みは買う量の%s倍。申し込んだうち、買われたのは%s%%" % (_wr(r, lang), _wpct(aw) if num_ok(aw) else "—")) if J else "Offers %s× the volume sought; %s%% of the offers were bought" % (_wr(r, lang), _wpct(aw) if num_ok(aw) else "—")
        else:
            qb, tip = '<b class="g">%s</b>' % esc("買う量がほぼ0" if J else "almost no volume sought"), ""
        kn_ = (WHY_KIND_JA if J else WHY_KIND_EN).get(x.get("kind")) or ""
        cp = why_cap(W, c, a)
        if x.get("kind") == "plain" and cp and why_cap_level(cp[1]):
            kn_ = (WHY_CAPK_JA if J else WHY_CAPK_EN)[why_cap_level(cp[1])]
        slug = AREA_SLUG[a]
        if v2:                                       # 理由が先・倍率は後ろ（札は束の訳の言葉・数字は小さく後ろ）
            th = why_v2_row_html(W, c, a, lang)
        else:
            t = why_text(W, c, a, lang)
            th = ('%s%s' % (('<span class="fl-wk">%s</span>' % esc(kn_)) if kn_ else "", esc(t))) if t else ""
        if not bars:
            if th:
                li.append('<li class="fl-wr%s" data-area="%s" role="button" tabindex="0"><span class="a">%s</span><p class="t">%s</p></li>' % (
                    " on" if sel == slug else "", slug, esc(a if J else AREA_EN[a]), th))
            continue
        li.append('<li class="fl-wr%s" data-area="%s" role="button" tabindex="0"%s><span class="a">%s</span><span class="fl-wb fl-wp">%s</span><span class="fl-wb fl-wq">%s</span>%s</li>' % (
            " on" if sel == slug else "", slug, (' title="%s"' % esc(tip)) if tip else "", esc(a if J else AREA_EN[a]), pb, qb,
            ('<p class="t">%s</p>' % th) if th else ""))
    if not bars:
        return ('<ol class="fl-wl fl-wt" aria-label="%s">%s</ol>' % (esc(("%s・管区ごとの値段の理由" % PROD_JA.get(c, c)) if J else "%s: why the price is what it is, by area" % PROD_EN.get(c, c)), "".join(li))) if li else ""
    head = '<div class="fl-wh" aria-hidden="true"><span></span><span>%s</span><span>%s</span></div>' % (
        esc("値段：円（1kW・30分あたり）" if J else "Price (yen per kW, per 30 minutes)"),
        esc("申し込み ÷ 買う量（濃い＝買われた分・縦の線＝1倍・0〜5倍）" if J else "Offers ÷ volume sought (dark = bought; line = 1×; 0–5×)"))
    return '%s<ol class="fl-wl" style="--tc:%s" aria-label="%s">%s</ol>' % (head, flash_mid.TYPE_COL.get(c, KON), esc(("%s・管区ごとの値段と、申し込み÷買う量" % (PROD_JA.get(c, c))) if J else "%s: price and offers ÷ volume sought by area" % PROD_EN.get(c, c)), "".join(li))


def why_block(d, lang, bars=True):
    """「なぜ高い・なぜ安い｜売りの札と買う量（直近7日）」の段（#why）。束に eprx.why が無い・古い日は ""。
    bars=False＝すぐ上に「9管区を並べる」図がある日: 値段と「売りの札÷買う量」の棒はその図に全部の商品ぶん並んでいるので、ここは管区ごとの訳の文と型の札だけ。"""
    W = why_of(d)
    if not W:
        return ""
    J = lang == "ja"
    b = W["basis"]
    rows = {c: why_rows_html(W, c, lang, bars=bars) for c in SIMPLE_ORDER if W["by_code"].get(c)}
    codes = [c for c in SIMPLE_ORDER if rows.get(c)]
    if not codes:
        return ""
    per = ("%s〜%s（%d日）" % (md_ja(b["from"]), md_ja(b["to"]), b.get("days") or 0)) if J else "%s–%s (%d days)" % (md_en(b["from"]), md_en(b["to"]), b.get("days") or 0)
    v2 = why_v2(W)
    if v2:
        ttl = "なぜ高い・なぜ安い｜管区ごとの理由（直近7日）" if J else "Why high, why low | reasons by area (last 7 days)"
    else:
        ttl = "なぜ高い・なぜ安い｜申し込みと買う量（直近7日）" if J else "Why high, why low | offers and volume sought (last 7 days)"
    p = ['<h3 id="why">%s <small>%s</small></h3>' % (esc(ttl), esc(per))]
    intro = ("同じ待機の種類でも、管区で値段が違います。売り手の申し込みは、発電所や蓄電池を持つ人が「この量を、この値段で待機します」と出すものです。買う量は、その管区の送配電会社が買う量です。ここの値段は、その管区にある発電所や蓄電池の申し込みのうち、買われたものの平均です。"
             "申し込みが買う量より少ない管区では、申し込みのほとんどが買われるので、値段は、売り手が付けた値段しだいです。申し込みが買う量より多く、一部しか買われない管区では、安い申し込みから先に買われます。" if J else
             "The same type of standby can carry very different prices by area. An offer is what the owner of a power plant or battery puts forward: a volume of standby at a price. The volume sought is what the grid company of that area buys. "
             "The price here is the average of the offers that were bought, from power plants and batteries in that area. "
             "Where offers fall short of the volume sought, almost every offer is bought, so the price depends on the prices offered. "
             "Where offers exceed the volume sought and only some are bought, the cheapest are bought first.")
    if (b.get("caps") or {}) and any(why_cap(W, c, a) for c in codes for a in AREA_SLUG):     # 上限の近くの札の割合を出せる日だけ
        intro += "同じ管区でも、値段の上限の近くの高い申し込みが、どれだけ買われているかで、平均が変わります。" if J else \
                 " Even within one area, the average shifts with how often high offers (near the price cap) are bought."
    if v2 and why_areas(W):                          # 管区ごとの訳が在る日: 3つの問いの順に書いてある事を、頭で言う
        p.append("<p>%s</p>" % esc("同じ待機の種類でも、管区で値段が違います。管区ごとに、次の順に書きます。①なぜ送配電会社が買う量が、その大きさか。②なぜ申し込みの量と値段が、そうなのか。③だから、なぜその値段か。値段は、その管区にある発電所や蓄電池の申し込みのうち、買われた分の平均です。倍率などの数字は結果なので、後ろに小さく添えます。"
                                   "分かっていない所は、分かっている所までと、決め手になるデータを書いています。" if J else
                                   "The same type of standby can carry very different prices by area. For each area the notes run in this order: (1) why the volume sought is the size it is, (2) why the offers are the size and price they are, "
                                   "and (3) why the price follows. The price is the average of the offers that were bought from power plants and batteries in that area. Ratios and other figures are results, so they follow in small type. Where something is not known, we say how far the data go and what would settle it."))
        p.append(why_rules_html(W, lang))
        if not bars:
            p.append('<p class="fl-sub">%s</p>' % esc("値段と「申し込み ÷ 買う量」の棒（結果）は、すぐ上の図にあります。下は、管区ごとの理由です（待機の種類を選ぶと替わります）。" if J else
                                                      "Prices and the offers ÷ volume sought bars (the results) are in the panels just above. Below are the reasons for each area (choose a type of standby to switch)."))
    elif v2:                                         # 理由が先: 頭の説明は2文だけ。しくみの長い説明は後ろの開く箱に
        p.append("<p>%s</p>" % esc("同じ待機の種類でも、管区で値段が違います。その理由を、送配電会社が買う量を動かした出来事と、売り手の申し込みを動かした出来事に分けて書きます。倍率などの数字は結果なので、後ろに小さく添えます。" if J else
                                   "The same type of standby can carry very different prices by area. The notes below give the reasons, split into events that moved the volume sought "
                                   "(what the grid company buys in the market) and events that moved the offers; ratios and other figures are results, so they follow in small type."))
        p.append(why_rules_html(W, lang))
        if not bars:
            p.append('<p class="fl-sub">%s</p>' % esc("値段と「申し込み ÷ 買う量」の棒（結果）は、すぐ上の図にあります。下は、管区ごとの理由です（待機の種類を選ぶと替わります）。" if J else
                                                      "Prices and the offers ÷ volume sought bars (the results) are in the panels just above. Below are the reasons for each area (choose a type of standby to switch)."))
    else:
        p.append("<p>%s</p>" % esc(intro))
    if not bars and not v2:
        p.append('<p class="fl-sub">%s</p>' % esc("値段と「申し込み ÷ 買う量」の棒は、すぐ上の図に、全部の待機の種類を並べています。ここは、管区ごとの理由の文です（待機の種類を選ぶと替わります。上の図の管区を押しても替わります）。" if J else
                                                  "Prices and the offers ÷ volume sought bars are in the panels just above, for every type of standby. Below are the notes for each area "
                                                  "(choose a type of standby to switch; tapping an area in the panels above switches too)."))
    first = "1-0" if "1-0" in codes else codes[0]
    p.append('<div class="fl-why%s">' % ("" if J else " fl-en"))
    p.append(panel("待機の種類を選ぶ" if J else "Choose a type of standby", "押すと、下の管区ごとの理由がその場で替わります" if J else "Tap to change the reasons below",
                   '<div class="fl-pc fl-wpc" role="group" aria-label="%s">%s</div>' % (esc("待機の種類" if J else "Type of standby"), "".join(
                       '<button type="button" data-code="%s" aria-pressed="%s">%s</button>' % (c, "true" if c == first else "false", esc(SHORTP_JA[c] if J else SHORTP_EN[c])) for c in codes))))
    for c in codes:
        pr = dig(W, "area_reasons", "product", c, lang) if why_areas(W) else None       # この商品の決まり（買う量の決め方・通っている電源の種類・ほかの管区から買えるか）
        prh = ('<details class="fl-wd"><summary>%s</summary><p>%s</p></details>' % (
            esc("この待機の種類の決まり：買う量の決め方・買われている発電所や蓄電池・ほかの管区から買えるか" if J else "Rules for this type of standby: how the volume is set, which power plants and batteries are bought, buying across areas"), esc(pr.strip()))) if (isinstance(pr, str) and pr.strip()) else ""
        p.append('<div class="fl-wc" data-code="%s"%s><p class="fl-sub"><b>%s</b></p>%s%s</div>' % (c, "" if c == first else " hidden", esc(PROD_JA.get(c, c) if J else PROD_EN.get(c, c)), prh, rows[c]))
    p.append("</div>")
    p.append('<p class="fl-sub">%s</p>' % esc("行を押すと、その管区が選ばれます（上の図と下の図の印も替わります）。" if J else "Tap a row to choose that area (the marks in the charts above and below switch too)."))
    if v2:
        p.append('<details class="fl-wd"><summary>%s</summary><p>%s</p></details>' % (esc("申し込み・買う量・値段のしくみ" if J else "How offers, the volume sought and the price work"), esc(intro.strip())))
    base = PATH if J else PATH_EN
    p.append('<p class="md-note">%s <a href="%s/%s" download>%s</a></p>' % (esc(
        "数え方: 申し込み＝その管区にある発電所や蓄電池の申し込みの量（30分ごとの平均）／買う量＝その管区の送配電会社が買う量／買われた割合＝買われた量÷申し込みの量／値段＝買われた申し込みの平均（買われた量で重みを付けます）／"
        "幅＝買われた申し込みがあった30分ごとの区切りで、値段（平均）を小さい順に並べた時の、10%の位置〜90%の位置。一次調整力・二次調整力①・二次調整力②・三次調整力①の申し込みと買われた分には、複合商品の申し込みが入ります。そのため、買われた分が買う量を超えることがあります。"
        "需給調整市場は、管区をまたいで買います。そのため、申し込みが足りない管区の不足分は、管区どうしをつなぐ送電線（連系線）の空きの範囲で、ほかの管区の申し込みから入ることがあります。"
        "{fig}{cap}出典: {eprx}。使った数: 取引結果（速報値）。" if J else
        "How it is counted: offers = the volume offered by power plants and batteries in the area (average per 30-minute period); volume sought = the volume the grid company of the area sets out to buy; "
        "share bought = volume bought ÷ volume offered; price = average of the offers that were bought (weighted by volume bought); range = 10th–90th percentile of the average price in 30-minute periods with purchases. "
        "Offers and volumes bought for primary reserve, secondary reserve 1 and 2 and tertiary reserve 1 include offers for the composite product (so the volume bought can exceed the volume sought). "
        "The balancing market buys across areas, so a shortfall in one area can be met by offers from other areas, within the spare room on the lines linking areas (interconnectors). "
        "{fig}{cap}Source: {eprx} Figures used: trading results (preliminary).").replace("{eprx}", eprx_credit.credit("ja" if J else "en")).replace("{cap}", esc(why_cap_note(W, lang) + ("" if J else " ")) if why_cap_note(W, lang) else "").replace(
            "{fig}", "" if bars else esc("上の図の棒（直近7日の平均）は、日ごとの値段（平均）を、どの日も同じ重みで平均した値です。ここの数え方（買われた量で重みを付けます。文の中の月の値段はこちら）とは違うので、同じ7日でも数字が違うことがあります。" if J else
                                          "The bars in the panels above (last 7 days, average) average the daily average prices with equal weight per day. That differs from the method here "
                                          "(weighted by volume bought; the monthly prices quoted in the notes use it), so the figures can differ even for the same 7 days. ")),
        base, WHY_CSV, esc("数字の CSV" if J else "CSV")))
    p.append(colcards(lang, ["area", "areas", "areas_w"], head=("管区で値段が違う理由を、コラムで" if J else "Why prices differ by area, in the column")))
    sn = dig(W, "events", "source_note", lang)        # 出来事の理由の出どころの一覧（束に在る時だけ。文は束の側＝事実の表が持つ）
    if isinstance(sn, str) and sn.strip():
        p.append('<p class="md-note">%s</p>' % esc(sn.strip()))
    sa = dig(W, "area_reasons", "source_note", lang) if why_areas(W) else None      # 管区ごとの訳の出どころ（束に在る時だけ）
    if isinstance(sa, str) and sa.strip():
        p.append('<p class="md-note">%s</p>' % esc(sa.strip()))
    return "\n".join(p)


def why_csv(d, lang):
    """管区ごとの値段の訳の数字（7商品×9管区・直近7日と最新の1日）。無い日は見出しと注だけ。"""
    J = lang == "ja"
    head = (["商品", "管区", "期間の始め", "期間の終わり", "日数", "平均落札価格（円/kW・30分）", "応札量（MW・1コマ平均）", "募集量（MW・1コマ平均）", "落札量（MW・1コマ平均）",
             "応札量÷募集量（倍）", "落札量÷応札量", "コマの平均落札価格の10%点", "90%点", "1コマの応札件数", "最新の日", "最新の日の平均落札価格", "最新の日の応札量÷募集量", "型",
             "上限（円/kW・30分）", "上限の近くの札が通ったコマの割合", "落札のあったコマの数"] if J else
            ["product", "area", "from", "to", "days", "avg_price_yen_per_kw_30min", "bid_mw_per_slot", "procurement_mw_per_slot", "awarded_mw_per_slot",
             "bid_to_procurement", "awarded_to_bid", "slot_avg_price_p10", "slot_avg_price_p90", "bids_per_slot", "latest_day", "latest_avg_price", "latest_bid_to_procurement", "kind",
             "price_cap", "share_of_slots_near_cap", "slots_with_awards"])
    out = [",".join(head)]
    W = why_of(d)
    if W:
        b = W["basis"]
        for c in SIMPLE_ORDER:
            for a in AREA_SLUG:
                x = _wx(W, c, a)
                if not x:
                    continue
                w, la = x["w7"], x.get("latest") or {}
                cp = why_cap(W, c, a)
                bd = w.get("band") if isinstance(w.get("band"), dict) else {}
                g = lambda v, nd=2: (f(v, nd) if num_ok(v) else "").replace(",", "").replace("—", "")  # noqa: E731
                out.append(",".join([PROD_JA.get(c, c) if J else PROD_EN.get(c, c), a if J else AREA_EN[a], b["from"], b["to"], str(w.get("days") or ""),
                                     g(w.get("price")), g(w.get("bid"), 1), g(w.get("req"), 1), g(w.get("won"), 1), g(w.get("ratio")), g(w.get("award"), 3),
                                     g(bd.get("p10")), g(bd.get("p90")), g(x.get("n_bid"), 1), la.get("date") or "", g(la.get("price")), g(la.get("ratio")), x.get("kind") or "",
                                     g(cp[0]) if cp else "", g(cp[1], 3) if cp else "", str(cp[2]) if cp else ""]))
    src = ("出典: %s（取引結果の速報値・%s%s#why）。複合商品の申し込みを含む待機の種類があります" % (eprx_credit.credit("ja"), BASE, PATH)) if J else \
          ("Source: %s Trading results, preliminary (%s%s#why). Some types of standby include offers for the composite product" % (eprx_credit.credit("en"), BASE, PATH_EN))
    out.append('"%s"' % src)
    return ("﻿" + "\r\n".join(out) + "\r\n").encode("utf-8")


def cmp_why(d, lang):
    """「9管区を並べる」図の下の段の数字（商品 → 管区 → {r: 売りの札÷買う量, a: 通った割合, s: 倍の数の字, l: 単位つきの字, p: 通った割合の % の字}。
    買う量がほぼ0で倍を出せない管区は {z: 1}）。数字は eprx.why の直近7日（w7）のまま＝「なぜ高い・なぜ安い」の文と同じ。束に eprx.why が無い・古い日は {}。"""
    W = why_of(d)
    if not W:
        return {}
    J = lang == "ja"
    out = {}
    for c in SIMPLE_ORDER:
        row = {}
        for a, slug in AREA_SLUG.items():
            x = _wx(W, c, a)
            if not x:
                continue
            r, aw = x["w7"].get("ratio"), x["w7"].get("award")
            if num_ok(r) and r >= 0:
                sr = _wr(r, lang)
                row[slug] = {"r": r, "a": aw if num_ok(aw) else None, "s": sr, "l": (sr + "倍") if J else (sr + "×"), "p": _wpct(aw) if num_ok(aw) else None}
            else:
                row[slug] = {"z": 1}
        if row:
            out[c] = row
    return out


CMP_SAME_TOL = 0.05     # 「7日」と「あす」が、この差（円）以内なら「ほぼ同じ」と書く


def cmp_same_note(d, lang, hm, L=None):
    """「9管区を並べる」図で、棒の下の2行（7日・あす）がほぼ同じ数字になる商品がある日の、訳の文（HTML。無ければ ""）。
    見通しの真ん中の値は「いまの水準」を置いた物で、水準の取り方が「直近7日の平均」（束の outlook.daily[商品].method.base＝level7）の商品は、あす＝直近7日の平均になる。
    2行が同じに見えるのを誤りと読まれないように、訳を図のすぐ下に書く（取り方が level7 で、数字が実際に全部の管区でほぼ同じ日だけ。言い方は #accuracy と札の「理由」に合わせる）。"""
    J = lang == "ja"
    same = []
    for c in SIMPLE_ORDER:
        daily = (kview(d, L, c)[0].get("outlook") or {}).get("daily") or {}
        if c not in hm or ((daily.get(c) or {}).get("method") or {}).get("base") != "level7":
            continue
        df = [abs(x["t"][0] - x["a7"]) for k, x in hm[c].items() if k != "all" and x and x.get("t") and num_ok(x.get("a7"))]
        if df and max(df) <= CMP_SAME_TOL:
            same.append(PROD_JA.get(c, c) if J else PROD_EN.get(c, c))
    if not same:
        return ""
    if J:
        return ('%sは、棒の下の「7日」と「__TW__」がほぼ同じ数字です。見通しの真ん中の値を、直近7日の平均をもとに決めているためです'
                '（何をもとに決めるかと、足し引きは、待機の種類ごとに違います。「<a href="#accuracy">見通しの決め方と確かさ</a>」に並べています）。見通しで加わるのは、幅（過去の試しで実際の値が入った範囲）です。').replace("__TW__", "見通し" if _TW["mix"] else "あす") % esc("・".join(same))
    names = same[0] if len(same) == 1 else (", ".join(same[:-1]) + " and " + same[-1])
    return ('For %s, the 7d and D+1 figures under each area are almost the same. That is because the outlook\'s central value is set from the average of the last 7 days '
            '(how the level is taken, and any adjustments, differ by type of standby; see <a href="#accuracy">How the outlook is made, and how often it holds</a>). '
            'What the outlook adds is the range (where actual values fell in past tests).') % esc(names)


def cmp_labs(d, lang, L):
    """「9管区を並べる」図の印の名前と期間の字（頁の図の凡例・札と、埋め込みの図が同じ字を使う）。返り: (labs, L4)。"""
    J = lang == "ja"
    day, today = d["eprx"]["latest_day"], outlook_of(d)["made_on"]
    d7 = (datetime.date.fromisoformat(day) - datetime.timedelta(days=6)).isoformat()
    tom = _TW["first"] or (datetime.date.fromisoformat(today) + datetime.timedelta(days=1)).isoformat()
    w1 = (L.get("weeks") or [{}])[0]
    sm = (lambda x: smd(x, lang, today))
    labs = {"y": (("最新の1日" if J else "Latest day"), sm(day)), "a7": (("直近7日の平均" if J else "Last 7 days, average"), "%s%s%s" % (sm(d7), "〜" if J else "–", sm(day))),
            "t": (("%sの見通し" % tw_name(lang)) if J else "%s's outlook" % tw_name(lang, True), sm(tom)),
            "w": (("これから1週間の見通し" if J else "Outlook, next 7 days"), ("%s%s%s" % (sm(w1["from"]), "〜" if J else "–", sm(w1["to"]))) if (is_day(w1.get("from")) and is_day(w1.get("to"))) else "")}
    L4 = {m: ("%s（%s）" % labs[m] if J else "%s (%s)" % labs[m]) if labs[m][1] else labs[m][0] for m in ("y", "a7", "t", "w")}
    return labs, L4


def cmp_kind(d, lang, L, c):
    """種類ごとに日が違う日の、待機の種類 c の (labs, L4, 図の台本に渡す字 {anchor, tw, twc, cmpL})。"""
    dk, Lk = kview(d, L, c)
    with tw_kind(dk, Lk, c):
        if Lk.get("notyet") == c:                        # 見通しの無い種類: 日付の無い札の字だけ
            Lk = dict(Lk, weeks=[])
        labs, L4 = cmp_labs(dk, lang, Lk)
        if Lk.get("notyet") == c:
            labs["t"] = (labs["t"][0], "")
            L4["t"] = labs["t"][0]
        T = cmp_texts(lang, L4)
        W = why_of(d)                                    # 下の段（申し込み ÷ 買う量）は、全部の種類がそろった日までの7日＝上の段と日が違うので、日付を書く
        if W:
            per = "%s%s%s" % (smd(W["basis"]["from"], lang), "〜" if lang == "ja" else "–", smd(W["basis"]["latest"], lang))
            T["qh"] = "売り手の申し込み ÷ 買う量（%s）" % per if lang == "ja" else "Offers ÷ volume sought (%s)" % per
            T["q"] = "申し込み÷買う量（%s）" % per if lang == "ja" else "offers ÷ volume sought (%s)" % per
        return labs, L4, {"anchor": code_day(d, c), "tw": tw_day(lang), "twc": tw_day(lang, True), "cmpL": T}


def cmp_labs_mix(d, lang, L, codes):
    """種類ごとに日が違う日の、凡例の (名前, 期間の字)。先に届いた種類の日付を書き、遅れた種類はかっこで添える（1枚の凡例に、違う日を日付なしで並べない）。"""
    J = lang == "ja"
    K = {c: cmp_kind(d, lang, L, c)[0] for c in codes}
    lead = [c for c in codes if c not in late_codes(d)] or list(codes)
    out = {}
    for m in ("y", "a7", "t", "w"):
        base = next((K[c][m][1] for c in lead if K[c][m][1]), "")
        g = {}
        for c in codes:
            if K[c][m][1] and K[c][m][1] != base:
                g.setdefault(K[c][m][1], []).append(c)
        out[m] = (K[lead[0]][m][0], base + ("・" if J and base and g else "; " if base and g else "") + ("、" if J else "; ").join(("%sは%s" % (kinds_ja(cs), x)) if J else "%s: %s" % (kinds_en(cs), x) for x, cs in g.items()))
    return out


def cmp_texts(lang, L4):
    """「9管区を並べる」図の札の字（頁の中の台本が、管区にマウスを置いた時・押した時の札と図の中の字に使う。埋め込みの図も同じ）。"""
    J = lang == "ja"
    return {"y": L4["y"], "a7": L4["a7"], "t": L4["t"], "w": L4["w"],
            "none": "見通しは出していません" if J else "no outlook shown", "q": "申し込み÷買う量" if J else "offers ÷ volume sought",
            "z": "この管区の買う量はほぼ0" if J else "this area's grid company seeks almost no volume",
            "qh": "売り手の申し込み ÷ 買う量（直近7日）" if J else "Offers ÷ volume sought (last 7 days)",
            "r7": "7日" if J else "7d", "rt": ("あす" if tw_is_tom() else smd(_TW["first"], lang) if is_day(_TW["first"]) else "次の日") if J else "D+1",
            "nop": "この待機の種類は、管区の見通しを出していません" if J else "No area outlook is shown for this type of standby"}


def cmp_legend(lang, labs, ratio, has_t=True, has_w=True, compact=False):
    """「9管区を並べる」図の印の読み方（図の上に1回）。labs＝{y・a7・t・w: (名前, 期間の字)}。期間の字は途中で折らない。
    compact＝埋め込みの図用（期間の字と、印の無い文だけの項目を省く。幅の狭い所で縦に伸びすぎないように）。"""
    J = lang == "ja"
    sv = lambda inner: '<svg viewBox="0 0 16 14" aria-hidden="true">%s</svg>' % inner  # noqa: E731

    def per(m, pre=""):
        if compact:
            return ""
        t = (pre + labs[m][1]) if labs[m][1] else pre.rstrip("・; ")
        if _TW["mix"] and t:                             # 種類ごとの日付で長くなる日は、途中で折ってよい（幅の狭い画面からはみ出さない）
            return "<span>%s</span>" % esc(("（%s）" if J else " (%s)") % t)
        return ('<span class="nb">%s</span>' % esc(("（%s）" if J else " (%s)") % t)) if t else ""
    it = [(sv('<rect x="4" y="3" width="8" height="11" rx="1.5" fill="#5F646D" fill-opacity=".62"/>'), esc("棒＝直近7日の平均" if J else "Bar = last 7 days, average") + per("a7", "実際・" if J else "actual; ")),
          (sv('<rect x="5" y="8" width="6" height="6" rx="1" fill="#5F646D" fill-opacity=".62"/><line x1="8" x2="8" y1="3" y2="8" stroke="#222B3A" stroke-width="1.1"/><line x1="2" x2="14" y1="3" y2="3" stroke="#222B3A" stroke-width="2.2"/>'),
           esc("横線＝最新の1日" if J else "Line = latest day") + per("y", "実際・" if J else "actual; "))]
    if has_t:
        it.append((sv('<line x1="8" x2="8" y1="1.5" y2="12.5" stroke="#222B3A" stroke-width="1.5"/><line x1="5" x2="11" y1="1.5" y2="1.5" stroke="#222B3A" stroke-width="1.3"/>'
                      '<line x1="5" x2="11" y1="12.5" y2="12.5" stroke="#222B3A" stroke-width="1.3"/><circle cx="8" cy="7" r="2.6" fill="#fff" stroke="#222B3A" stroke-width="1.3"/>'),
                   esc(("小さい点と細い線＝%sの見通しと幅" % tw_name(lang)) if J else "Small dot and thin line = %s outlook and range" % ("tomorrow's" if tw_is_tom() else "next day's")) + per("t")))
    if has_w:
        it.append((sv('<rect x="3.5" y="1" width="9" height="12" rx="2" fill="#5F646D" fill-opacity=".2" stroke="#5F646D" stroke-width=".8" stroke-dasharray="2 1.5"/><circle cx="8" cy="7" r="3.6" fill="#fff" stroke="#5F646D" stroke-width="1.8"/>'),
                   esc("点と帯＝これから1週間の見通しと幅" if J else "Dot and band = outlook and range, next 7 days") + per("w")))
    it.append((sv('<line x1="0" x2="16" y1="7" y2="7" stroke="#222B3A" stroke-width="1.4" stroke-dasharray="4 3"/>'), esc("点線＝全国（直近7日の平均）" if J else "Dotted line = Japan as a whole (last 7 days, average)")))
    if not compact:
        it.append(("", esc(("棒の下の数字＝上は直近7日の平均、下は%sの見通し" % tw_day(lang) if has_t else "棒の下の数字＝直近7日の平均") if J else
                           ("Figures under each area: 7d = last 7 days, average; D+1 = %s outlook" % ("tomorrow's" if tw_is_tom() else "the next day's" if _TW["mix"] else "the next day's (%s)" % tw_day(lang)) if has_t else "Figures under each area = last 7 days, average"))))
        if has_t or has_w:
            it.append(("", esc("見通しの印のない管区＝見通しを出していない所" if J else "No outlook mark = no outlook shown for that area")))
    if ratio:
        it.append((sv('<rect x="4" y="2" width="8" height="12" fill="#B4BECF"/><rect x="4" y="7" width="8" height="7" fill="#5F646D"/>'),
                   esc(("下の段＝申し込み ÷ 買う量（濃い＝買われた分・点線＝1倍・▲＝%g倍を超える・—＝買う量がほぼ0）" % WHY_BAR_MAX) if J else
                       "Lower part = offers ÷ volume sought (dark = bought; dotted line = 1×; ▲ = above %g×; — = the grid company in that area seeks almost no volume)" % WHY_BAR_MAX)))
    out = '<div class="fl-alg fl-cl">%s</div>' % "".join("<span>%s%s</span>" % (chip, t) for chip, t in it)
    if not J:                                           # 英語: 幅の狭い図では管区を3字で書くので、その一覧
        out += '<p class="md-note fl-abbr">%s</p>' % esc("Area codes used on narrow screens: " + " · ".join("%s %s" % (SHORT_EN[a], AREA_EN[a]) for a in AREA_SLUG))
    return out


def panel(title, hint, body):
    """操作盤の箱（濃紺の頭・白い中身）。見た目は theme.css の sim-panel（売上シミュレーションと同じ部品）＋ EZ_CSS の .fl-pn。台本が動かない時は出さない。
    2026-12-27 中島「全体的に地味な部品で全然わからない…解析ツールのボタンとして配置してくれ」。"""
    return '<div class="sim-panel fl-pn"><div class="sim-panel-h"><b>%s</b><span>%s</span></div><div class="sim-panel-b">%s</div></div>' % (esc(title), esc(hint), body)


def area_buttons(lang):
    J = lang == "ja"
    btn = ['<button type="button" data-area="all" aria-pressed="true">%s</button>' % esc("全国" if J else "Japan")]
    btn += ['<button type="button" data-area="%s" aria-pressed="false">%s</button>' % (slug, esc(a if J else AREA_EN[a])) for a, slug in AREA_SLUG.items()]
    return panel("管区を選ぶ" if J else "Choose an area", "押すと、下の数字と理由がその場で替わります" if J else "Tap to change the figures and reasons below",
                 '<div class="fl-pick" role="group" aria-label="%s">%s</div>' % (esc("管区" if J else "Area"), "".join(btn)))


def seat_block(d, lang):
    """一次調整力（オフライン枠）の席の図と説明（管区の違いのもと）。材料が無い・読めない日は ""。"""
    J = lang == "ja"
    o = outlook_of(d)
    ctx = o.get("context") if isinstance(o.get("context"), dict) else {}
    sw = ctx.get("seat_window") if isinstance(ctx.get("seat_window"), dict) else {}
    g = svg_seat(ctx.get("seat") or {}, lang) if (is_day(sw.get("from")) and is_day(sw.get("to")) and isinstance(ctx.get("seat"), dict)) else ""
    if not g:
        return ""
    t = ["<p>%s</p>" % esc(("一次調整力のうち、蓄電池向けの枠は、管区ごとに大きさが決まっています。この枠で買われる量（その管区の発電所や蓄電池の分）は、その大きさをほぼ超えません。枠が埋まっている管区では、同じ管区の申し込みどうしの取り合いになります。"
                            "棒の上の数字は、枠の大きさ（MW。30分ごとの平均）です。%s〜%sの数字。" % (md_ja(sw["from"]), md_ja(sw["to"]))) if J else
                           ("The battery category of primary reserve has a fixed size in each area, and the volume bought from power plants and batteries in that area almost never exceeds it. Where the category is full in an area, offers in the same area compete with each other. "
                            "The figure above each bar is the size of the category (MW, average per 30-minute period). Figures for %s–%s." % (md_en(sw["from"]), md_en(sw["to"])))),
         src_note(o, ["eprx"], lang)]
    return '<div class="fl-m"><div class="fl-mg fl-hl">%s</div><div class="fl-mt">%s</div></div>' % (g, "".join(x for x in t if x))


def figblock(F, name, lead=True):
    """作ってある図（SVG の絵）の段: 小見出し・読み方・数字の1文・図・出典。"""
    x = F[name]
    return "<h3>%s</h3>\n%s%s%s\n<p class=\"md-note\">%s</p>" % (esc(x["ttl"]), ("<p>%s</p>\n" % esc(x["lead"])) if lead else "", ("<p>%s</p>\n" % esc(x["fact"])) if x["fact"] else "", x["img"], esc(x["src"]))


def sec_outlook(d, lang, L, F, data):
    """管区を並べて見る｜需給調整市場（#outlook）。見通しの段がある日（L）: 商品ごとに9管区を並べる図（印 #grid。1枚＝1商品・押さなくても全部の商品で、実際・見通し・幅・売りの札÷買う量が見える
    ＝2026-11-30 中島「クリック多すぎて面倒。みんな管区を比較したい」。前は、色のます目＋切り替えの札4つ＋「幅も見る」）・なぜ高い・なぜ安い（訳の文）・管区ごとの小さな図（実績と見通しを1つに）・選んだ管区のくわしい札・管区の違いのもと。
    無い日: 管区の違いのもと（作ってある図）だけ。data に、頁の台本が描く数字を足す。"""
    J = lang == "ja"
    e = d["eprx"]
    p = []
    if L:
        o = outlook_of(d)
        day, today = e["latest_day"], o["made_on"]
        hm, areas = hm_data(d, L)
        data["hm"], data["areas"] = hm, areas
        labs, L4 = cmp_labs(d, lang, L)
        if _TW["mix"]:                                   # 種類ごとに日が違う日: 図の札・破線・「次の日」の日付を、種類ごとに渡す
            labs = cmp_labs_mix(d, lang, L, list(hm))
            data["k"] = {c: cmp_kind(d, lang, L, c)[2] for c in hm}
        wq = cmp_why(d, lang)
        if wq:
            data["wq"], data["qmax"] = wq, WHY_BAR_MAX
        # 図の札の字（頁の中の台本が、管区にマウスを置いた時・押した時の札に使う）
        data["cmpL"] = cmp_texts(lang, L4)
        data["tx"] = {"nat": ("灰色の細い線が全国です。全国の待機の種類ごとの図（値段・見通し・申し込み ÷ 買う量）は「全国の流れ」に。" if J else
                              "The thin grey line is Japan as a whole. Charts for Japan by type of standby (price, outlook, offers ÷ volume sought) are under “National trend”."),
                      "natgo": "全国の流れへ →" if J else "National trend →"}
        # 書き出しの「需給調整市場の見通し」は変えない（報道発表の道具 press_release.py の flash_page_shape と、メールの道具 blastmail_issue.py の OUTLOOK_MARK が、見通しの段がある印として読む）
        p.append('<p>%s</p>' % esc("需給調整市場の見通しと実績を、待機の種類ごとに、9つの管区を横に並べました。押さなくても、全部の待機の種類が見えます。値段は、取引所で決まった1日の平均の値段です。発電所や蓄電池のある管区ごとに出しています。" if J else
                                   "The balancing market outlook and actual results, with the nine areas side by side for every type of standby, all visible without tapping. Prices are the day's average price on the exchange. "
                                   "They are shown by area where the power plant or battery is."))
        p.append("<h3>%s <small>%s</small></h3>" % (esc("9つの管区を並べる（待機の種類ごと・実際と見通し）" if J else "Nine areas side by side (by type of standby; actual and outlook)"),
                                                    esc("（1枚＝待機の種類1つ・縦の目盛りは待機の種類ごと・単位は円（1kW・30分あたり））" if J else "(one panel per type of standby; each has its own vertical scale; unit: yen per 1 kW per 30 min)")))
        has = {m: any((hm[c][k] or {}).get(m) for c in hm for k in hm[c] if k != "all") for m in ("t", "w")}
        p.append(cmp_legend(lang, labs, bool(wq), has["t"], has["w"]))
        if _TW["mix"]:
            p.extend('<p class="fl-sub fl-late">%s</p>' % esc(late_note(d, c, lang)) for c in late_codes(d) if c in hm)
        p.append('<div class="fl-cmp" id="grid"><a class="fl-smn fl-cpn" href="#national"><b>%s</b><span>%s</span><i>%s</i></a></div>' % (
            esc("全国" if J else "Japan as a whole"),
            esc("点線が全国（直近7日の平均）です。全国の待機の種類ごとの毎日の図（値段・見通し・申し込み ÷ 買う量）は「全国の流れ」に。" if J else
                "The dotted line is Japan as a whole (last 7 days, average). Daily charts for Japan by type of standby (price, outlook, offers ÷ volume sought) are under “National trend”."),
            esc("全国の流れへ →" if J else "National trend →")))
        base = PATH if J else PATH_EN
        p.append('<p class="fl-sub">%s</p><noscript><p class="md-note">%s</p></noscript>' % (
            esc("管区にマウスを置くか押すと、数字が出ます。押した管区と待機の種類は、下の「なぜ高い・なぜ安い」「管区ごとの推移と見通し」「選んだ管区をくわしく」にも出ます。" if J else
                "Hover over or tap an area to see its figures. The area and type of standby you tap also show under “Why high, why low”, “Trend and outlook by area” and “The chosen area in detail” below."),
            esc("この部分の図は、ページの中のプログラム（JavaScript）が描きます。数字は下の CSV にあります。" if J else "The charts in this section are drawn by a small program in the page (JavaScript). The figures are in the CSV files below.")))
        # 読み方のこつは図の下（毎日見る人が、見出しと凡例のすぐ後で図に着けるように。初めての人は、図を見てから読む）
        p.append('<p class="fl-sub">%s</p>' % esc(
            ("管区は、どの図も北海道から九州の同じ順です。棒は直近7日の平均、横線は最新の1日です。この2つが離れている管区は、7日のあいだに値段が動いています。" +
             ("下の段の棒は、申し込み ÷ 買う量です。点線（1倍）より低い管区は、申し込みが買う量より少ない管区です。" if wq else "")) if J else
            ("Areas run in the same order, Hokkaido to Kyushu, in every panel. The bar is the 7-day average and the line is the latest day. Where the two are far apart, prices moved within those 7 days." +
             (" In the lower part, the bars are offers ÷ volume sought. A bar below the dotted 1× line means offers are smaller than the volume sought." if wq else ""))))
        if wq and why_v2(why_of(d)):                 # v2: 図の「売りの札 ÷ 買う量」は結果で、その訳は下の段に
            p.append('<p class="fl-sub">%s<a href="#why">%s</a>%s</p>' % (
                esc("「申し込み ÷ 買う量」は結果です。その理由（揚水発電所・発電所の停止・天気・休みの日・必要量の変更）は、下の「" if J else
                    "Offers ÷ volume sought is a result. The reasons behind it (pumped storage hydro, power plant outages, weather, non-working days, changes to the required volume) are in “"),
                esc("なぜ高い・なぜ安い" if J else "Why high, why low"), esc("」に書いています。" if J else "” below.")))
        same_note = cmp_same_note(d, lang, hm, L)        # 「7日」と「あす」が同じ数字に見える商品がある日だけ、その訳を別の段で
        if same_note:
            p.append('<p class="fl-sub">%s</p>' % same_note)
        p.append('<p class="md-note">%s <a href="%s/%s" download>%s</a>%s</p>' % (
            esc("見通しを出していないのは、過去の試し（昔のデータで同じ方法の見通しを出し、あとで実際の値と比べたもの）で幅が当たらなかったか、幅が広すぎる所です。直近7日の平均＝日ごとの平均の値段の、7日の平均（買われなかった日は除く）。真ん中の値＝日ごとの値段を小さい順に並べた、ちょうど真ん中の値（外れた日に引っぱられません）。幅＝過去の試しで10回のうち約8回、実際の値が入った範囲。"
                "縦の目盛りは0から始め、途中で切っていません（待機の種類ごとに違います）。" + (("下の段の棒の目盛りは、どの待機の種類も0〜%g倍です。" % WHY_BAR_MAX) if wq else "") + "数字の CSV:" if J else
                "No outlook is shown where its range did not hold in past tests, or is too wide. Last 7 days, average = the 7-day average of daily average prices (days when nothing was bought are left out). "
                "Range = where the actual value fell about 8 times in 10 in past tests. Each vertical scale starts at zero and is not broken (it differs by type of standby). " +
                (("The lower part runs from 0 to %g× in every panel. " % WHY_BAR_MAX) if wq else "") + "CSV:"),
            base, LONG_CSV, esc("見通し（全国と管区ごと・あすと週）" if J else "outlook (national and by area, tomorrow and weeks)"),
            (' ・ <a href="%s/%s" download>%s</a>' % (base, WHY_CSV, esc("売り手の申し込みと買う量（管区ごと・直近7日）" if J else "offers and volume sought (by area, last 7 days)"))) if wq else ""))
        p.append(why_block(d, lang, bars=not wq))
        # どの種類の図かを見出しの本体に出す（小さな注の中だけだと、記事の種類と取り違える＝2026-12-03 中島「誤解しないように」）
        p.append('<h3>%s<span class="fl-cn fl-cnh">%s</span> <small>%s</small></h3>' % (esc("管区ごとの推移と見通し：" if J else "Trend and outlook by area: "),
                                                    esc(PROD_JA["1-0"] if J else PROD_EN["1-0"]),
                                                    esc("（9管区・縦の目盛りは9枚とも同じ・すぐ下のボタンで種類を替えられます）" if J else "(9 areas; all panels share one vertical scale; switch the type with the buttons just below)")))
        p.append(panel("待機の種類を選ぶ" if J else "Choose a type of standby", "押すと、下の9枚の図がその場で替わります" if J else "Tap to change the nine charts below",
                       '<div class="fl-pc" role="group" aria-label="%s">%s</div>' % (esc("待機の種類" if J else "Type of standby"), "".join(
                           '<button type="button" data-code="%s" aria-pressed="%s">%s</button>' % (c, "true" if c == "1-0" else "false", esc(SHORTP_JA[c] if J else SHORTP_EN[c])) for c in SIMPLE_ORDER if c in hm))))
        pl = ""
        if any(x.get("p") for k, a in areas.items() if k != "all" for x in a.values()):   # 前の日の時点の「あす」の見通し（予実）を重ねている時だけ、色の見出しに足す
            pl = '<span><i style="background:none;border-top:2px dotted %s;height:0"></i>%s</span>' % (PAST_COL, esc("その前の日に出した見通し（点線）" if J else "Outlook published the day before (dotted)"))
        p.append('<div class="fl-alg"><span><i style="background:#5F646D;height:3px"></i>%s</span><span><i style="background:#A9B0BD;height:2px"></i>%s</span>%s<span><i style="background:rgba(95,100,109,.18);border:1px dashed #5F646D"></i>%s</span><span><i style="background:#fff;border:2px solid #5F646D;width:8px;height:8px;border-radius:8px"></i>%s</span><span>%s</span></div>' %
                 ((esc("その管区の実際（直近4週）" if J else "Actual in the area (last 4 weeks)"), esc("全国（比べる相手）" if J else "Japan as a whole (for comparison)"), pl) + tuple(esc(x) for x in (("この先の見通しと幅（帯1つが1週ぶん）", "%sの見通しと幅" % tw_name(lang), anchor_word(lang)) if J else
                                                                                                     ("Outlook and range ahead (each band is one week)", "%s's outlook and range" % tw_name(lang, True), anchor_word(lang))))))
        p.append('<div class="fl-sm"></div>')
        p.append('<p class="fl-sub">%s</p>' % esc("図を押すと、その管区が選ばれます。線の上にマウスを置くか押すと、その日の数字が出ます。" if J else "Tap a panel to choose that area. Hover or tap the line to see each day's figure."))
        # 選んだ管区のくわしい札（数字と幅・理由・気をつける予定・出していない商品と訳・売り案件への結び）
        p.append('<h3 id="area-pick">%s <small>%s</small></h3>' % (esc("選んだ管区をくわしく" if J else "The chosen area in detail"),
                                                                   ('（<span class="fl-an">%s</span>・' + esc(tw_day(lang)) + '／これから1週間の数字と幅、理由）' if J else '(<span class="fl-an">%s</span>: ' + esc(tw_day(lang)) + ' and next 7 days, ranges and reasons)') % esc("全国" if J else "Japan")))
        p.append(area_buttons(lang))
        p.append('<noscript><p class="md-note">%s</p></noscript>' % esc("管区ごとの内容は、下の「◯◯の見通し」を開くと見られます。" if J else "Open “… outlook” below to see each area."))
        p.append('<div class="fl-nat">%s</div>' % simple_block(d, L, lang, NAT))
        for a, slug in AREA_SLUG.items():
            p.append('<details class="fl-ad" data-area="%s"><summary>%s</summary>%s</details>' % (slug, esc(("%sの見通し" % a) if J else "%s outlook" % AREA_EN[a]), simple_block(d, L, lang, a)))
    else:
        p.append('<p>%s</p>' % esc("需給調整市場の実績を、発電所や蓄電池のある管区ごとに並べました。" if J else "Balancing market results, set out by area (where the power plants and batteries are)."))
        p.append(why_block(d, lang))
    # 管区の違いのもと
    p.append("<h3>%s</h3>" % esc("管区の違いのもと（今月ここまで: 申し込みの買われやすさ・蓄電池向けの枠・30分ごとの値段の幅）" if J else "What lies behind the differences (month so far: share of offers bought, battery category, price range per 30-minute period)"))
    if why_of(d):
        p.append('<p class="fl-sub">%s<a href="#why">%s</a>%s</p>' % (esc("管区ごとの「なぜ高い・なぜ安い」は、" if J else "For why each area is high or low, see "),
                                                                    esc("売り手の申し込みと買う量の段" if J else "offers and volume sought"), esc("に。ここは、今月ここまでの、申し込みの買われやすさ・蓄電池向けの枠・30分ごとの値段の幅です。" if J else
                                                                                                                           " above. This part shows the share of offers bought, the battery category and the price range per 30-minute period, for the month so far.")))
    x = F["e6"]
    p.append('<p>%s</p>\n%s' % (esc(x["lead"]), x["img"]))
    if L:
        try:
            sb = seat_block(d, lang)
            if sb:
                p.append('<p class="fl-sub"><b>%s</b></p>%s' % (esc("一次調整力のうち、蓄電池向けの枠の大きさ（今月・管区ごと）" if J else "Size of the battery category within primary reserve (this month, by area)"), sb))
        except Exception as ex:  # noqa: BLE001
            print("注: 席の図を作れなかった＝その図だけ抜く: %s" % str(ex)[:120])
    x = F["e5"]
    p.append('<p>%s</p>\n%s' % (esc(x["lead"]), x["img"]))
    sn_ = src_note(outlook_of(d), ["eprx", "need", "calendar"], lang) if L else ""
    p.append(sn_ or '<p class="md-note">%s</p>' % esc(x["src"]))
    if L:
        p.append('<p class="md-note">%s</p>' % esc(DISCLAIM if J else DISCLAIM_EN))
    p.append(colcards(lang, ["bids"] if why_of(d) else ["area", "bids"]))   # 「エリアで値段が違う訳」の札は、訳の段の終わりに出す（同じ札を2回出さない）
    return "\n".join(x for x in p if x)


def sec_national(d, lang, L, F, data, e_note):
    """全国の流れ（今月1日から）（#national）: 商品ごとの値段の線＋右へ見通しの幅（あす・週）＋応札倍率の棒を1枚に／1日のどの時間が高いか／今月ここまでと前月（商品ごとの点）。"""
    J = lang == "ja"
    e = d["eprx"]
    data["nat"] = nat_data(d, L)
    per = per_ja(e["mtd"], True) if J else per_en(e["mtd"], True)
    p = ['<p>%s</p>' % esc(("全国の合計の数字です（%s・速報値）。" % per) if J else "National totals (%s, preliminary)." % per)]
    if ahead_of(d):
        p.append('<p class="fl-sub fl-late">%s</p>' % esc(("すぐ下の、待機の種類ごとの毎日の図だけは、先に届いた種類を%sにしています。ほかの図と数字は、全部の種類がそろった%sまでです。" % (upto(d, lang), md_ja(e["latest_day"]))) if J else
                                                         "Only the daily charts just below run %s. The other charts and figures stop at %s, the last day for which all seven types are in." % (upto(d, lang), md_en(e["latest_day"]))))
    p.append("<h3>%s</h3>" % esc(("待機の種類ごとの値段と、申し込み ÷ 買う量（今月1日から毎日）" + ("と、これからの見通し" if L else "")) if J else
                                 ("Price and offers ÷ volume sought, by type of standby, every day from the 1st" + (", with the outlook ahead" if L else ""))))
    leg = [(KEY_COL + ";height:3px", "値段（平均・日ごと・円（1kW・30分あたり））" if J else "Price (average, daily; yen per 1 kW per 30 min)")]
    if L:
        leg += [("rgba(95,100,109,.18);border:1px dashed #5F646D", "この先の見通しと幅（帯1つが1週ぶん）" if J else "Outlook and range ahead (each band is one week)"), ("#fff;border:2px solid #5F646D;width:8px;height:8px;border-radius:8px", ("%sの見通しと幅" % tw_name(lang)) if J else "%s's outlook and range" % tw_name(lang, True)), ("", anchor_word(lang))]
        if any(isinstance(x, dict) and x.get("p") for x in ((data.get("areas") or {}).get("all") or {}).values()):   # 予実（前の日の時点の「あす」の見通しの幅）を重ねている時
            leg.insert(1, (PAST_COL + "59", "その前の日に出した見通しの幅" if J else "Range of the outlook published the day before"))
    leg += [(KEY_COL + "5C", "申し込み ÷ 買う量（下の棒）" if J else "Offers ÷ volume sought (bars below)"), (KEY_COL, "申し込み ÷ 買う量が100%以上の日" if J else "days when offers ÷ volume sought was 100% or higher")]
    p.append(alg(leg))
    p.append('<div class="fl-ach fl-natp"></div>')
    # 数字の1文: 「今月の動き3つ」に在る数字（今月ここまでの応札倍率と平均落札価格・前月）は繰り返さない。ここは、日ごとの図から読む事だけ
    ed = e["daily"]
    over = lambda c: sum(1 for x in ed if ((x["rows"].get(c) or {}).get("ratio") or 0) >= 100)  # noqa: E731
    facts = [F["e2"]["fact"]] if F["e2"]["fact"] else []
    if len(ed) > 1:
        off = any(num_ok((x["rows"].get("1-1") or {}).get("ratio")) for x in ed)
        facts.append(("一次調整力で、申し込みが買う量の100%%以上だった日は、%d日のうち%d日でした%s。" % (len(ed), over("1-0"), "（蓄電池向けの枠は%d日）" % over("1-1") if off else "")) if J else
                     "For primary reserve, offers were 100%% or more of the volume sought on %d of %d days%s." % (over("1-0"), len(ed), " (battery category: %d days)" % over("1-1") if off else ""))
    if facts:
        p.append("<p>%s</p>" % esc(("" if J else " ").join(facts)))
    p.append('<p class="md-note">%s</p>' % esc((("見通しの長さは、待機の種類ごとに違います。過去の試しで幅が当たっている長さまで出しています。当たらなかった物は、実績の線だけです。" if L else "") + ("月の初めは、前の月の終わりの日の値段も線に入れています。細い縦の線が、今月1日です。申し込み ÷ 買う量の棒は、今月の日だけです。" if any(v.get("m0") for v in data["nat"].values()) else "") + "点や棒にマウスを置くか押すと数字が出ます。" if J else
                                                ("The outlook runs to a different length for each type of standby. It goes as far as its range held in past tests; where it did not, only the actual line is shown. " if L else "") + ("Early in the month, the line also includes the last days of the previous month. The thin vertical line marks the 1st. The bars of offers ÷ volume sought cover this month only. " if any(v.get("m0") for v in data["nat"].values()) else "") + "Hover or tap a point or bar to see the figure. ") + e_note))
    p.append(figblock(F, "e4"))
    p.append("<h3>%s</h3>" % esc("今月ここまでと前月（待機の種類ごと）" if J else "Month so far and last month (by type of standby)"))
    p.append('<div class="fl-wide fl-act" data-k="eprx-price"></div><div class="fl-wide fl-act" data-k="eprx-ratio"></div>')
    p.append(colcards(lang, ["daily", "top"]))
    return "\n".join(x for x in p if x)


def sec_jepx(d, lang, F, data, j_note, csvl):
    """卸電気（JEPX）（#jepx）: 先にエリアを並べる（最新の1日・今月ここまで・前月の平均の値段と4時間の値差）→ 全国と9エリアの毎日の動き（小さな図）→ 1日の中の動き。"""
    J = lang == "ja"
    j = d["jepx"]
    jall = [x for x in (j.get("daily") or []) if isinstance(x, dict) and is_day(x.get("date"))]
    jd = [x for x in jall if x["date"] >= j["mtd"]["from"]]
    jm0 = 0
    if len(jd) < HIST_MIN:                              # 月の初めは、前の月の終わりの日も（いつも HIST_MIN 日ぶんの流れが見えるように）
        pre = [x for x in jall if x["date"] < j["mtd"]["from"]][-(HIST_MIN - len(jd)):]
        jm0, jd_all = len(pre), pre + jd
    else:
        jd_all = jd
    keys = [("all", "システム")] + [(AREA_SLUG[a], a) for a in AREAS9]
    val = lambda x, a, k: (lambda v: v if num_ok(v) else None)(dig(x, "areas", a, k))  # noqa: E731
    data["jp"] = {"x": [x["date"] for x in jd_all], "a": {slug: [val(x, a, "avg") for x in jd_all] for slug, a in keys}, "s": {slug: [val(x, a, "s4") for x in jd_all] for slug, a in keys}, "m0": jm0,
                  "na": "平均（円/kWh）" if J else "average (yen/kWh)", "ns": "4時間の値差（円/kWh）" if J else "4-hour spread (yen/kWh)"}
    p = ["<h3>%s</h3>" % esc("管区を並べる（最新の1日・今月ここまで・前月）" if J else "Areas side by side (latest day, month so far, last month)")]
    p.append('<p>%s</p>' % esc((F["j3"]["fact"] + F["j5"]["fact"]) if J else (F["j3"]["fact"] + " " + F["j5"]["fact"])))
    p.append('<div class="fl-wide fl-act fl-hl" data-k="jepx-avg"></div><div class="fl-wide fl-act fl-hl" data-k="jepx-s4"></div>')
    p.append('<p class="md-note">%s</p>' % esc(j_note))
    # 毎日の動き: 全国と9エリアを並べる（前は4エリアだけの線の図が2枚）
    p.append('<h3>%s <small>%s</small></h3>' % (esc("管区ごとの毎日の動き（今月1日から）" if J else "Day by day, by area (from the 1st)"), esc("（縦の目盛りは10枚とも同じ・円/kWh）" if J else "(all 10 panels share one vertical scale; yen/kWh)")))
    p.append(alg([("#4a4a4a;height:3px", "日ごとの平均の値段" if J else "Daily average price"), ("none;border-top:2px dashed #8F8F8F;height:0;border-radius:0", "4時間の値差（その日の高い4時間の平均 − 安い4時間の平均）" if J else "4-hour spread (average of the day's top 4 hours minus bottom 4 hours)")]))
    p.append('<div class="fl-sm fl-jsm"></div>')
    sysd = [(x["date"], val(x, "システム", "avg")) for x in jd]
    hi, lo = _best(sysd), _best(sysd, False)
    facts = []
    if hi and lo and len(sysd) > 1:
        facts.append(("全国の値段（システムプライス）の日ごとの平均は、%sの%s円がいちばん高く、%sの%s円がいちばん安い日でした。" % (md_ja(hi[0]), f(hi[1]), md_ja(lo[0]), f(lo[1]))) if J else
                     "The national price (system price) had its highest daily average on %s (%s yen) and its lowest on %s (%s yen)." % (md_en(hi[0]), f(hi[1]), md_en(lo[0]), f(lo[1])))
    if F["j2"]["fact"]:
        facts.append(F["j2"]["fact"])
    if facts:
        p.append("<p>%s</p>" % esc(("" if J else " ").join(facts)))
    p.append('<p class="fl-sub">%s</p>\n%s' % (esc(("月の初めは、前の月の終わりの日も線に入れています（細い縦の線が今月1日）。" if jm0 else "") + "図を押すと、その管区が選ばれます。線の上にマウスを置くか押すと、その日の数字が出ます。" if J else
                                                     ("Early in the month, the lines also include the last days of the previous month (the thin vertical line marks the 1st). " if jm0 else "") + "Tap a panel to choose that area. Hover or tap a line to see each day's figure."), csvl))
    p.append(figblock(F, "j4"))
    p.append(colcards(lang, ["regional"]))
    return "\n".join(x for x in p if x)


# ---- 足りない時の電気の値段（不足インバランス）と、融通の指示（データ側の設定で入る段。入力に鍵が無ければ頁は前と同じ）
IMB_BINS = [(30, "#F0F1F4", INK, "〜30", "under 30"), (50, "#DDE1E8", INK, "30〜50", "30–50"), (80, "#B9C2D1", INK, "50〜80", "50–80"),
            (150, "#5C6B8A", "#FFFFFF", "80〜150", "80–150"), (1e9, "#7A1020", "#FFFFFF", "150以上", "150 or more")]   # (上の境・色・字の色・日本語・英語)  円/kWh
IC_REASON_EN = {"供給力不足": "shortage of supply capacity", "電源トラブル": "power plant trouble", "風力発電の出力減少": "lower wind output", "太陽光発電の出力減少": "lower solar output",
                "需要増加": "higher demand"}


def imb_bin(v):
    for b in IMB_BINS:
        if v < b[0]:
            return b
    return IMB_BINS[-1]


def ic_reason(r, lang):
    """要因は広域機関の公表の言葉のまま。英語の頁には、よく出る言い回しだけ英語を添える（訳せない物は日本語のまま）。"""
    r = r if isinstance(r, str) else ""
    if lang == "ja" or not r:
        return r or "（記載なし）"
    if r in IC_REASON_EN:
        return IC_REASON_EN[r]
    if r.startswith("天候状況変化に伴う"):
        parts = re.split(r"、|および", r[len("天候状況変化に伴う"):])
        got = [IC_REASON_EN.get(x) or IC_REASON_EN.get(x + "の出力減少") for x in parts if x]
        if got and all(got):
            return "weather change: " + " and ".join(got)
    return r + " (as published, in Japanese)"


def month_days(ym):
    y, m = int(ym[:4]), int(ym[5:])
    return (datetime.date(y + (m == 12), m % 12 + 1, 1) - datetime.date(y, m, 1)).days


def svg_imbalance(im, lang):
    """管区ごと・日ごとの、不足インバランス料金の最高値（円/kWh）。横＝当月の1日〜月末（固定）・縦＝北海道〜九州の決まった順・色の濃さ＝値段。"""
    J = lang == "ja"
    ym = im["ym"]
    dim = month_days(ym)
    W, L, R, T, RH, B = 470, 40, 4, 8, 16, 26
    cw = (W - L - R) / float(dim)
    H = T + RH * len(AREAS9) + B
    got = {}
    for a in AREAS9:
        for x in (im.get("daily_max") or {}).get(a) or []:
            if is_day(x.get("date")) and num_ok(x.get("max")) and x["date"][:7] == ym:
                got[(a, int(x["date"][8:]))] = x
    if not got:
        return ""
    out = []
    for i, a in enumerate(AREAS9):
        y = T + RH * i
        gp = ['<g data-area="%s">' % AREA_SLUG[a], st(L - 4, y + RH * 0.5 + 3.3, SHORT_JA[a] if J else SHORT_EN[a], 9, INK, "end"),
              '<g stroke="#fff" stroke-width="0.8" font-size="6.4" fill="%s" text-anchor="middle" pointer-events="none">' % INK]    # 枠線と字の決まりは行の組に1回（頁を軽く）
        for dd in range(1, dim + 1):
            x0 = L + cw * (dd - 1)
            g = got.get((a, dd))
            if not g:
                gp.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#F7F8FA" stroke="none"/>' % (x0, y, cw, RH))
                continue
            b = imb_bin(g["max"])
            iso = "%s-%02d" % (ym, dd)
            tip = ("%s %s %s円（%s）" % (a, smd(iso, lang), _r(g["max"], 2), g.get("slot_time") or "—")) if J else "%s %s: %s yen (%s)" % (SHORT_EN[a], smd(iso, lang), _r(g["max"], 2), g.get("slot_time") or "—")
            gp.append(tipped('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="#fff" pointer-events="all"' % (x0, y, cw, RH, b[1]), tip))
            gp.append('<text x="%.1f" y="%.1f"%s stroke="none">%d</text>' % (x0 + cw / 2, y + RH * 0.5 + 2.3, ' fill="%s"' % b[2] if b[2] != INK else "", round(g["max"])))
        out.append("".join(gp) + "</g></g>")
    base = T + RH * len(AREAS9)
    for t in [1, 5, 10, 15, 20, 25] + ([dim] if dim >= 28 else []):
        out.append(st(L + cw * (t - 0.5), base + 11, ("%d日" % t) if J else "%d" % t, 8.2, INK, "middle"))
    out.append(st(L + (W - L - R) / 2.0, base + 22, ("%d年%d月の日" % (int(ym[:4]), int(ym[5:]))) if J else "Day of %s %s" % (MONTHS_EN[int(ym[5:]) - 1], ym[:4]), 8, MUTE, "middle"))
    return svg_wrap(W, H, "不足インバランス料金の、日ごとの最高値（管区ごと）" if J else "Shortfall imbalance price: daily high by area", out)


def _n100_groups(sm):
    """100円/kWh以上になった日の数を、管区ごとに（多い順・同じ日数の管区は決まった順でまとめる）。0の管区は出さない。"""
    by = {}
    for a in AREAS9:
        v = sm.get(a)
        n = v.get("days_ge_100", 0) if isinstance(v, dict) else 0
        if isinstance(n, (int, float)) and n > 0:
            by.setdefault(int(n), []).append(a)
    return sorted(by.items(), key=lambda kv: -kv[0])


def _n100_ja(sm):
    g = _n100_groups(sm)
    if not g:
        return "ありませんでした"
    return "、".join(("%s %d日間" % ("・".join(a), n)) if len(a) == 1 else ("%s 各%d日間" % ("・".join(a), n)) for n, a in g)


def _n100_en(sm):
    g = _n100_groups(sm)
    if not g:
        return "none"
    return "; ".join(("%s %d day%s" % (", ".join(AREA_EN[x] for x in a), n, "" if n == 1 else "s")) + ("" if len(a) == 1 else " each") for n, a in g)


def imbalance_block(d, lang):
    """節の1つ: 足りない時の電気の値段（不足インバランス）。取れなかった日は、その旨の1文だけ（頁は止めない）。入力に鍵が無ければ ""（頁は前と同じ）。"""
    J = lang == "ja"
    im = d.get("imbalance")
    if not isinstance(im, dict):
        return ""
    title = "足りない時の電気の値段（不足インバランス料金・今月1日からの日ごとの最高値）" if J else "Price when electricity falls short (shortfall imbalance price): daily high since the 1st"
    if not (im.get("ok") and is_day(str(im.get("days", [""])[-1] if im.get("days") else ""))):
        return "<h3>%s</h3><p class=\"md-note\">%s</p>" % (esc(title), esc("きょうは取れませんでした。取れた日に、この段を出します。" if J else "Could not be fetched today. This section appears again on the next day it is fetched."))
    fig = svg_imbalance(im, lang)
    if not fig:
        return "<h3>%s</h3><p class=\"md-note\">%s</p>" % (esc(title), esc("きょうは取れませんでした。取れた日に、この段を出します。" if J else "Could not be fetched today. This section appears again on the next day it is fetched."))
    sm = im.get("summary") or {}
    top = max([(v["month_max"], a, v["month_max_at"]) for a, v in sm.items() if isinstance(v, dict) and num_ok(v.get("month_max"))] or [(None, None, None)])
    days = im["days"]
    t = ["<p>%s</p>" % esc(("インバランス料金は、事前に届けた電気の量と、実際の量がずれた分を、送配電会社が精算する時の値段です。電気が足りなかった側が払う値段が「不足インバランス料金」で、管区ごとに30分ごとに決まります。"
                           "図は、その日の30分ごとの値段のうち、いちばん高かった値（円/kWh）です。" if J else
                           "Imbalance prices are what the grid company charges to settle the gap between the amount of electricity a company reported in advance and the amount actually used or supplied. The price paid by the side that fell short is the shortfall imbalance price, set for each area every 30 minutes. "
                           "Each cell is the highest of the day's 30-minute prices (yen/kWh)."))]
    if top[0] is not None:
        a, at = top[1], top[2]
        ad, tm = (at.split(" ") + [""])[:2]
        t.append("<p>%s</p>" % esc(("%sから%sまでの中で、いちばん高かったのは%sの%s円/kWh（%s %sからの30分）です。日ごとの最高値が100円/kWh以上になった日は、%sです。" %
                                   (md_ja(days[0]), md_ja(days[-1]), a, _r(top[0], 1), md_ja(ad), tm, _n100_ja(sm))) if J else
                                  ("From %s to %s, the highest price was %s yen/kWh in %s (the 30 minutes from %s on %s). Days when the daily high reached 100 yen/kWh or more: %s." %
                                   (md_en(days[0]), md_en(days[-1]), _r(top[0], 1), AREA_EN[a], tm, md_en(ad), _n100_en(sm)))))
    leg = alg([(b[1], (("%s円以上" % b[3][:-2]) if b[3].endswith("以上") else "%s円" % b[3]) if J else "%s yen" % b[4]) for b in IMB_BINS])
    pub = im.get("published_at")
    note = ""
    if isinstance(pub, str) and re.match(r"^\d{4}-\d{2}-\d{2}", pub):
        note = at_note("インバランス料金情報公表ウェブサイト", "Imbalance price publication site", pub.replace(" ", "T"), lang)
    srcn = '<p class="md-note">%s<a href="%s" rel="noopener">%s</a>%s</p>' % (
        "出典: " if J else "Source: ", esc(im.get("source_url") or "https://www.imbalanceprices-cs.jp/"),
        esc("インバランス料金情報公表ウェブサイト（一般送配電事業者）" if J else "Imbalance price information site (general transmission and distribution operators)"),
        "。当社集計。きょうの分は外しています。" if J else ". Aggregated by ScienceX. Today's partial day is left out.")
    return '<h3>%s</h3><div class="fl-mg fl-hl">%s%s</div>%s%s%s' % (esc(title), fig, leg, "".join(t), note, srcn)


def svg_interchange(ic, lang):
    """融通の指示の記録: 横＝当月の1日〜月末・縦＝受けた管区（北海道〜九州の決まった順）・円の大きさ＝その日その管区で最大の量・金色＝「供給力不足」。"""
    J = lang == "ja"
    ym = ic["ym"]
    dim = month_days(ym)
    W, L, R, T, RH, B = 470, 40, 6, 8, 18, 26
    cw = (W - L - R) / float(dim)
    H = T + RH * len(AREAS9) + B
    cells = {}
    for e in ic.get("events") or []:
        if e.get("to_area") in AREA_SLUG and is_day(e.get("date")) and e["date"][:7] == ym and num_ok(e.get("max_kw")):
            c = cells.setdefault((e["to_area"], int(e["date"][8:])), {"n": 0, "kw": 0, "short": False})
            c["n"] += 1
            c["kw"] = max(c["kw"], e["max_kw"])
            c["short"] = c["short"] or e.get("reason") == "供給力不足"
    if not cells:
        return ""
    out = []
    for i, a in enumerate(AREAS9):
        y = T + RH * i
        out.append('<g data-area="%s"><line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#E6E8EC" stroke-width="0.7"/>%s' % (
            AREA_SLUG[a], L, W - R, y + RH / 2.0, y + RH / 2.0, st(L - 4, y + RH * 0.5 + 3.3, SHORT_JA[a] if J else SHORT_EN[a], 9, INK, "end")))
        for dd in range(1, dim + 1):
            c = cells.get((a, dd))
            if not c:
                continue
            iso = "%s-%02d" % (ym, dd)
            r = min(8.0, 3.0 + math.sqrt(c["kw"] / 10000.0) * 1.7)
            tip = ("%s %s 融通の指示 %d件・最大 %sMW" % (a, smd(iso, lang), c["n"], "%g" % round(c["kw"] / 1000.0, 1))) if J else "%s, %s: %d instruction(s), up to %s MW" % (AREA_EN[a], smd(iso, lang), c["n"], "%g" % round(c["kw"] / 1000.0, 1))
            out.append(tipped('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity="0.85" stroke="#fff" stroke-width="1"' % (L + cw * (dd - 0.5), y + RH / 2.0, r, "#7A1020" if c["short"] else "#5C6B8A"), tip))
        out.append("</g>")
    base = T + RH * len(AREAS9)
    for t in [1, 5, 10, 15, 20, 25] + ([dim] if dim >= 28 else []):
        out.append(st(L + cw * (t - 0.5), base + 11, ("%d日" % t) if J else "%d" % t, 8.2, INK, "middle"))
    out.append(st(L + (W - L - R) / 2.0, base + 22, ("%d年%d月の日（受けた管区の行に、指示のあった日を丸で示す）" % (int(ym[:4]), int(ym[5:]))) if J else
                  "Day of %s %s (a circle marks a day with an instruction to the area in that row)" % (MONTHS_EN[int(ym[5:]) - 1], ym[:4]), 8, MUTE, "middle"))
    return svg_wrap(W, H, "融通の指示のあった日（受けた管区ごと）" if J else "Days with interchange instructions, by receiving area", out)


def interchange_block(d, lang):
    """節の1つ: 電気が足りなくなりかけた時（融通の指示）。取れなかった日は、その旨の1文だけ。入力に鍵が無ければ ""。"""
    J = lang == "ja"
    ic = d.get("interchange")
    if not isinstance(ic, dict):
        return ""
    title = "電気が足りなくなりかけた時（融通の指示・今月1日から）" if J else "When electricity ran close to short (interchange instructions since the 1st)"
    if not ic.get("ok"):
        return "<h3>%s</h3><p class=\"md-note\">%s</p>" % (esc(title), esc("きょうは取れませんでした。取れた日に、この段を出します。" if J else "Could not be fetched today. This section appears again on the next day it is fetched."))
    ev = [e for e in ic.get("events") or [] if is_day(e.get("date")) and e.get("to_area") in AREA_SLUG and num_ok(e.get("max_kw"))]
    t = ["<p>%s</p>" % esc("融通の指示は、電気が足りなくなりそうな管区へ、ほかの管区から電気を送るよう、電力広域的運営推進機関が送配電会社に出す指示です。要因は、広域機関が公表した言葉のままです。" if J else
                           "An interchange instruction is issued by the Organization for Cross-regional Coordination of Transmission Operators (OCCTO) to the grid companies: send electricity from other areas to an area that is about to run short. Causes are as OCCTO published them.")]
    fig = ""
    if not ev:
        t.append("<p>%s</p>" % esc("今月は、きのうまでに、融通の指示の記録はありません。" if J else "No interchange instruction has been recorded this month through yesterday."))
    else:
        fig = svg_interchange(ic, lang)
        shown = ev[-12:]
        li = []
        for e in shown:
            fr = ("・" if J else ", ").join((x if J else AREA_EN.get(x, x)) for x in (e.get("from_area") or [])) or ("（記載なし）" if J else "n/a")
            span = "%s〜%s" % (e.get("start") or "", e.get("end") or "") if J else "%s–%s" % (e.get("start") or "", e.get("end") or "")
            mw_ = ("%g" % round(e["max_kw"] / 1000.0, 1))
            if J:
                li.append("<li>%s %s　%sが、%sから受けた（最大%sMW）。要因: %s</li>" % (esc(md_ja(e["date"])), esc(span), esc(e["to_area"]), esc(fr), esc(mw_), esc(ic_reason(e.get("reason"), lang))))
            else:
                li.append("<li>%s %s: %s received from %s (up to %s MW). Cause: %s</li>" % (esc(md_en(e["date"])), esc(span), esc(AREA_EN[e["to_area"]]), esc(fr), esc(mw_), esc(ic_reason(e.get("reason"), lang))))
        by = {}
        for e in ev:
            by[e.get("reason") or "（記載なし）"] = by.get(e.get("reason") or "（記載なし）", 0) + 1
        t.append("<p>%s</p>" % esc((("今月は、きのうまでに%d件（%d日ぶん・%s）です。" % (len(ev), len({e["date"] for e in ev}), md_ja(sorted({e["date"] for e in ev})[0]))) if len({e["date"] for e in ev}) == 1 else ("今月は、きのうまでに%d件（%d日ぶん）です。" % (len(ev), len({e["date"] for e in ev})))) if J else ("So far this month, through yesterday: %d instruction(s) on %d day(s)%s." % (len(ev), len({e["date"] for e in ev}), (" (" + md_en(sorted({e["date"] for e in ev})[0]) + ")") if len({e["date"] for e in ev}) == 1 else ""))))
        t.append('<ul class="fl-nw">%s</ul>' % "".join(li))
        if len(ev) > len(shown):
            t.append("<p class=\"md-note\">%s</p>" % esc(("新しい%d件だけ並べています。全部は図にあります。" % len(shown)) if J else "Only the latest %d are listed; the chart shows all." % len(shown)))
    ft = ic.get("fetched_at")
    note = at_note("広域機関のお知らせ情報", "OCCTO notices", ft, lang) if isinstance(ft, str) else ""
    srcn = '<p class="md-note">%s<a href="%s" rel="noopener">%s</a>%s</p>' % (
        "出典: " if J else "Source: ", esc(ic.get("source_url") or "https://www.occto.or.jp/institution/shiji/index.html"),
        esc("電力広域的運営推進機関（系統情報サービスのお知らせ情報）" if J else "OCCTO (grid information service notices)"), "。当社集計。" if J else ". Aggregated by ScienceX.")
    if fig:
        leg = alg([("#7A1020", "要因が「供給力不足」" if J else "Cause: shortage of supply capacity"), ("#5C6B8A", "ほかの要因" if J else "Other causes"), ("", "円が大きいほど量が多い" if J else "Larger circle = larger volume")])
        return '<h3>%s</h3><div class="fl-mg fl-hl">%s%s</div>%s%s%s' % (esc(title), fig, leg, "".join(x for x in t if x), note, srcn)
    return "<h3>%s</h3>%s%s%s" % (esc(title), "".join(t), note, srcn)


def sec_schedule(d, lang, L, data):
    """これからの予定と、見通しの材料（#schedule・中に #drivers）: 年表・必要量の表の替わり・発電所の停止・天気と気温・暦・広域予備率・新しい発表と論文。"""
    J = lang == "ja"
    o = outlook_of(d)
    base = PATH if J else PATH_EN
    q = ['<div id="drivers"><p>%s</p></div>' % esc("これから3か月のうちに決まっている予定と、見通しを読む時の材料です。材料は、発電所の停止、天気と気温、暦、電気の余裕（広域予備率）、新しい発表です。毎日は大きく変わらない物なので、数字の段の後に置いています。管区を選ぶと、その管区を濃く出します。" if J else
                                                   "What is already scheduled over the next 3 months, and the inputs for reading the outlook (plant outages, weather and temperature, calendar, spare capacity (reserve margin), new announcements). "
                                                   "These change little from day to day, so they come after the figures. Choosing an area highlights it."),
         area_buttons(lang),
         "<h3>%s</h3>" % esc("決まっている予定（これから3か月）" if J else "Scheduled items (next 3 months)")]
    data["sched"] = {}
    shown = set()                                       # 下の「発電所の停止」の図（これから14日）に出す号機。年表の横棒には重ねない（同じ号機を2回出さない）
    try:
        og = dig(o, "context", "outages")
        if isinstance(og, dict) and og.get("units"):
            P_, Q_, _all, _end = outage_lanes(og, o["made_on"])
            shown = {(ln["area"], ln["fuel"], round(ln["mw"]), s0) for ln in P_ + Q_ for s0, _e in ln["segs"]}
    except Exception as ex:  # noqa: BLE001
        print("注: 停止の図に出す号機を読めなかった＝年表の横棒はそのまま: %s" % str(ex)[:100])

    def trim(S):
        fu = lambda x: x.get("f") if (isinstance(x.get("f"), str) and x.get("f") in FUEL_COL) else "その他"  # noqa: E731
        S["out"] = [x for x in S["out"] if (x.get("a"), fu(x), round(x["mw"]), x["s"]) not in shown]
        return S
    S = trim(sched_data(d, L, lang, NAT))
    data["sched"]["all"] = S
    lst = not dig(o, "context", "outages", "units")     # 停止の一覧を字でも並べるのは、下の停止の図が無い日だけ
    q.append('<div class="fl-nat">%s</div>' % sched_block(S, lang, "all", lst))
    for a, slug in AREA_SLUG.items():
        S = trim(sched_data(d, L, lang, a))
        data["sched"][slug] = S
        q.append('<details class="fl-ad" data-area="%s"><summary>%s</summary>%s</details>' % (slug, esc(("%sに関わる、決まっていること" % a) if J else "Scheduled items for %s" % AREA_EN[a]), sched_block(S, lang, slug, lst)))
    if shown:
        q.append('<p class="md-note">%s</p>' % esc("年表の灰色の横棒は、下の「発電所の停止」の図（これから14日）に出していない、大きい停止の計画です。同じ発電設備は、重ねて出していません。" if J else
                                                   "Grey bars on the timeline are large planned outages not shown in the “Power plant outages” chart below (next 14 days); the same unit is not shown twice."))
    q.append('<p class="md-note">%s <a href="%s/%s" download>%s</a></p>' % (
        esc("数字の CSV:" if J else "CSV:"), base, NEED_CSV, esc("必要量（管区ごと・月ごと）" if J else "required volume (by area and month)")))
    q.append(src_note(o, ["need", "calendar", "outages", "events"], lang))
    try:                                                # 見通しの材料の図（発電所の停止・天気と気温・暦・広域予備率）。作れない日は材料の段だけ抜く（予定の年表と頁は出す）
        q += materials(d, L, lang, seat=False)[0]
    except Exception as ex:  # noqa: BLE001
        print("注: 見通しの材料の段を作れなかった＝年表だけで焼く: %s" % str(ex)[:150])
    for blk in (imbalance_block, interchange_block):    # 足りない時の電気の値段・融通の指示（入力に鍵がある日だけ＝データ側の設定で入る段。1つ作れなくても、ほかと頁は出る）
        try:
            h = blk(d, lang)
            if h and clean_ok(h):
                q.append(h)
        except Exception as ex:  # noqa: BLE001
            print("注: %s を作れなかった＝その段だけ抜く: %s" % (blk.__name__, str(ex)[:150]))
    news = [n for n in (o.get("news") or []) if isinstance(n, dict) and n.get("url") and clean_ok(n.get("title_ja"), n.get("title"), n.get("url"), n.get("summary_ja"), n.get("summary_en"))]
    news = [n for n in news if (n.get("title_ja") if J else (n.get("title_en") or n.get("title")))][:4]
    if news:                                            # 新しい発表・論文（直近14日・題と1〜2文の要点・箇条＝表にしない）
        li = []
        for n in news:
            day = n.get("date") if re.match(r"^\d{4}-\d{2}-\d{2}$", n.get("date") or "") else None
            summ = (n.get("summary_ja") if J else n.get("summary_en")) or ""
            li.append('<li>%s<a href="%s" rel="noopener">%s</a>%s</li>' % (
                esc(((md_ja(day) + "　") if J else (md_en(day) + " ")) if day else ""), esc(n["url"]), esc(n.get("title_ja") if J else (n.get("title_en") or n.get("title"))),
                '<span class="s">%s</span>' % esc(summ) if summ else ""))
        q.append('<h3>%s</h3><ul class="fl-nw">%s</ul>' % (esc("新しい発表・論文（直近14日）" if J else "New announcements and papers (last 14 days)"), "".join(li)))
    q.append(colcards(lang, ["sched", "tertiary2", "links"]))
    return "\n".join(x for x in q if x)


def sec_accuracy(d, lang, L, hm):
    """見通しの決め方と確かさ（#accuracy）: 決め方（水準・足し引き・幅）・商品ごとの取り方・予実の見方・10回のうち約8回・実際に出した見通しの成績・出している数・始めた日・CSV・注意書き。"""
    J = lang == "ja"
    o = outlook_of(d)
    base = PATH if J else PATH_EN
    pn = (lambda c: PROD_JA.get(c, c)) if J else (lambda c: PROD_EN[c])
    p = ['<ul class="fl-how">%s</ul>' % "".join("<li><b>%s</b>%s</li>" % (esc(k), esc(t)) for k, t in ((
        ("もとの値段: ", "値段は、決まりが変わらない間は前の日の近くに来やすく、上がるか下がるかは過去のデータではほとんど読めません。そこで見通しは、その管区のいまの値段が続くと考えて出しています。"),
        ("足し引き: ", "休日や、電気の余裕（広域予備率）のように、過去の試しで入れると外れが小さくなった物だけを足し引きしています。"),
        ("幅: ", "文ではかっこの中の数字、図では薄い色の帯と縦の線が幅です。過去の試しで10回のうち約8回、実際の値が入った範囲です。"),
        ("出す・出さない: ", "過去の試しで幅が当たっている物だけを出しています。幅が当たらなかった物と、幅が広すぎる物は出していません。")) if J else (
        ("Level: ", "While the rules stay unchanged, prices tend to stay near the previous day's level, and whether they will rise or fall can hardly be predicted from past data. The outlook therefore assumes each area's current level continues."),
        ("Adjustments: ", "Only factors that reduced errors in past tests, such as holidays and spare capacity (the wide-area reserve margin), are added or subtracted."),
        ("Range: ", "Figures in brackets in the text, and the light band and vertical line in the charts, are the range: where the actual value fell about 8 times in 10 in past tests."),
        ("Shown or not: ", "Only outlooks whose ranges held in past tests are shown. Those whose ranges did not hold, or are too wide, are left out."))))]
    # 商品ごとの取り方（いまの水準に何を使うか・採っている足し引き）
    li = []
    for c in SIMPLE_ORDER:
        m = dig(o, "daily", c, "method")
        if not isinstance(m, dict):
            continue
        mb = m.get("base") if isinstance(m.get("base"), str) else None
        bn = (BASE_JA.get(mb) or m.get("base_ja")) if J else BASE_EN.get(mb)
        if not bn or not isinstance(bn, str):
            continue
        labs = {x.get("key"): x for x in (m.get("adj_labels") if isinstance(m.get("adj_labels"), list) else []) if isinstance(x, dict) and isinstance(x.get("key"), str)}
        adj = []
        for k in (m.get("adj") if isinstance(m.get("adj"), list) else []):
            if not isinstance(k, str):
                continue
            if k == "cal_off":
                adj.append("休日" if J else "holidays")
            elif k in ("res_p32", "res_p_multi"):
                adj.append("電気の余裕（広域予備率）" if J else "spare capacity (reserve margin)")
            elif (labs.get(k) or {}).get("label") and (labs.get(k) or {}).get("label_en"):
                adj.append(labs[k]["label"] if J else labs[k]["label_en"])
        t = ("%s%s" % (bn, "＋" + "・".join(adj) + "の足し引き" if adj else "")) if J else "%s%s" % (bn, "; adjusted for " + ", ".join(adj) if adj else "")
        rd = res_delta(d, L, c, NAT) if adj else None
        if rd:
            t += ("（あす: %s円→%s円）" % (_r(rd[0]), _r(rd[1]))) if J else (" (tomorrow: %s yen → %s yen)" % (_r(rd[0]), _r(rd[1])))
        if clean_ok(t):
            li.append("<li><b>%s</b><br>%s</li>" % (esc(pn(c)), esc(t)))
    if li:
        p.append("<h3>%s</h3><ul class=\"fl-meth\">%s</ul>" % (esc("待機の種類ごとの、もとの値段（「いまの値段」に使う値）" if J else "By type of standby (the value used as the current level)"), "".join(li)))
    p.append("<h3>%s</h3>" % esc("どれだけ当たっているか" if J else "How often it holds"))
    dots10 = "".join('<circle cx="%d" cy="11" r="8" fill="%s"/>' % (12 + 22 * i, "#5C6B8A" if i < 8 else "#DDE0E6") for i in range(10))
    p.append('<div class="fl-ten"><svg viewBox="0 0 224 22" role="img" aria-label="%s">%s</svg><span>%s</span></div>' % (
        esc("10回のうち約8回" if J else "about 8 times in 10"), dots10, esc("10回のうち約8回、実際の値が幅の中に入りました（過去の試し）" if J else "About 8 times in 10, the actual value fell inside the range (past tests)")))
    try:
        p.append(track_line(d, L, lang))
    except Exception as ex:  # noqa: BLE001
        print("注: 実際に出した見通しの成績の1文を作れなかった: %s" % str(ex)[:120])
    nt = sum(1 for c in hm for k in hm[c] if hm[c][k].get("t"))
    nw = sum(1 for c in hm for k in hm[c] if hm[c][k].get("w"))
    n_all = sum(len(hm[c]) for c in hm)
    p.append("<p>%s</p>" % esc((
        "見通しと実際の比べ方: 「全国の流れ」の図の灰色の帯と、「管区ごとの推移と見通し」の図の灰色の点線は、%sです。色の付いた実際の線と比べると、外れ方が見えます。"
        "待機の種類と範囲（全国と9管区）の組み合わせは、いま%d通りです。そのうち、「%s」の見通しを出しているのは%d、「これから1週間」は%dです。" % (past_label(d, lang, NAT).replace("の幅", ""), n_all, tw_name(lang), nt, nw)) if J else (
        "Outlook versus actual: the grey band under “National trend” and the grey dotted line under “Trend and outlook by area” show the %s. Compare them with the coloured actual line to see the misses. "
        "There are %d combinations of type of standby × area (Japan and 9 areas). Of these, a “%s” outlook is shown for %d and a “next 7 days” outlook for %d." % (
            past_label(d, lang, NAT).replace("Range of the ", "").replace("range of the ", ""), n_all, tw_name(lang), nt, nw))))
    p.append('<p class="md-note">%s</p>' % esc(("この見通しは、%sから毎朝出しています。考え方は、日本の市場の決まりと国内の公表データの数え直しから作り、海外の先行研究は日本のデータに当てて確かめています。毎月、出した見通しと実際の差で見直しています。" % d_ja(OUTLOOK_SINCE)) if J else
                                               ("This outlook has been published every morning since %s. The approach is built from Japan's market rules and a re-count of Japanese public data; overseas research was tested against the Japanese data. It is reviewed every month against what actually happened." % d_en(OUTLOOK_SINCE))))
    p.append('<p class="md-note">%s <a href="%s/%s" download>%s</a> ・ <a href="%s/%s" download>%s</a> ・ <a href="%s/%s" download>%s</a></p>' % (
        esc("数字の CSV:" if J else "CSV:"), base, OUTLOOK_CSV, esc("見通し（全国・あす）" if J else "outlook (national, tomorrow)"), base, LONG_CSV, esc("見通し（全国と管区ごと・あすと週）" if J else "outlook (national and by area, tomorrow and weeks)"),
        base, LONG_ACC_CSV, esc("見通しの幅に入った割合（過去の試し）" if J else "share of actual values inside the outlook range (past tests)")))
    p.append(src_note(o, ["eprx", "need", "calendar"], lang))
    p.append('<p class="md-note">%s</p>' % esc(DISCLAIM if J else DISCLAIM_EN))
    p.append(colcards(lang, ["outlook", "abroad"]))
    return "\n".join(x for x in p if x)


def sec_columns(lang, latest_issue):
    """読み解くコラム（#columns）: 連載「需給調整市場の値段が動く理由」の14本・ガイド・卸電気の側のコラムへの大きい札と、月号・メールの登録。"""
    J = lang == "ja"
    p = ['<p>%s</p>' % esc("このページの数字は、毎朝の「いま」だけです。値段がなぜそう動くのかは、コラムで読めます。" if J else
                           "This page shows only each morning's snapshot. The columns explain why prices move the way they do.")]
    p.append("<h3>%s</h3>" % esc("連載「需給調整市場を統計で読む」" if J else "Series: reading the balancing market through statistics"))
    p.append(colcards(lang, ["top", "quantity", "bids", "daily", "abroad", "links", "area0", "offline", "offline_price", "tertiary2", "sched", "areas", "areas_w", "abroad_cases"], head=False, big=True))
    p.append("<h3>%s</h3>" % esc("あわせて読む" if J else "Also read"))
    p.append(colcards(lang, ["guide", "regional"], head=False, big=True))
    p.append("<h3>%s</h3>" % esc("月号（毎月1日）" if J else "Monthly issue (1st of each month)"))
    if J:
        p.append('<p class="fl-pair"><b>見通し</b>＝毎朝の数字と見通し（このページ）。<b>月号</b>＝毎月1日に出す、前月まるごとのまとめ。</p>')
        issue = ('<a class="btn-primary" href="/research/%s">最新の月号を読む（%s号＝%sの数字）</a>' % (latest_issue, mon_ja(latest_issue), mon_ja(issue_data_month(latest_issue)))) if latest_issue else ""
        p.append('<p class="fl-end">%s<a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="/research">月号の一覧</a><a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="/knowledge">ナレッジの一覧</a></p>' % issue)
        p.append('<div data-scix-newsletter="report_flash"></div>')
    else:
        p.append('<p class="fl-pair"><b>Daily Outlook</b> = each morning\'s figures and outlook (this page). <b>Monthly issue</b> = the whole previous month, out on the 1st.</p>')
        issue = ('<a class="btn-primary" href="/en/research/%s">Read the latest monthly issue (%s issue, %s data)</a>' % (latest_issue, mon_en(latest_issue), mon_en(issue_data_month(latest_issue)))) if latest_issue else ""
        p.append('<p class="fl-end">%s<a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="/en/research">All monthly issues</a><a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="/en/knowledge">All knowledge columns</a></p>' % issue)
    return "\n".join(x for x in p if x)


def _finite(x):
    """JSON にできない数（NaN・無限大）を None に替える（頁の台本が JSON を読めなくならないように）。"""
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    if isinstance(x, dict):
        return {k: _finite(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_finite(v) for v in x]
    return x


# 種類ごとに日が違う日（束に eprx.ahead の在る日）だけ、頁の台本に差し込む字。そろった日の頁は1字も変えない。差し込む所の字が台本に無ければ例外（render が、先に届いた分なしの頁で焼き直す）
KIND_JS = (("function cmpTip(c,k){", "function KD(c){return (D.k&&D.k[c])||D;}\n  function cmpTip(c,k){"),
           ("L=D.cmpL||{},b=[];", "L=KD(c).cmpL||{},b=[];"),
           ("    ps.forEach(function(p,pi){var c=p.getAttribute('data-code');\n", "    ps.forEach(function(p,pi){var c=p.getAttribute('data-code');CL=KD(c).cmpL||{};\n"),
    ("var t1=dnum(D.anchor||D.today),t0=t1-27,", "var AN=KD(c).anchor||D.today,t1=dnum(AN),t0=t1-27,"),
    ("(JA?' '+D.tw+' ':', '+D.tw+': ')", "(JA?' '+KD(c).tw+' ':', '+KD(c).tw+': ')"),
    ("tx(svg,L,H-6,md(addDays(D.anchor||D.today,-27)),{fs:10});tx(svg,xb,H-6,md(D.anchor||D.today),{fs:10,a:'middle'});", "tx(svg,L,H-6,md(addDays(AN,-27)),{fs:10});tx(svg,xb,H-6,md(AN),{fs:10,a:'middle'});"),
    ("var t0=dnum(x[0]),o=Math.max(x.length,dnum(D.anchor||D.today)-t0+1)", "var AN=KD(c).anchor||D.today,t0=dnum(x[0]),o=Math.max(x.length,dnum(AN)-t0+1)"),
    ("(JA?D.tw+' ':D.twc+': ')", "(JA?KD(c).tw+' ':KD(c).twc+': ')"),
    ("md(D.anchor||D.today),{fs:11,a:'middle'});if(weeks.length)tx(svg,W-R,H-6,md(addDays(D.anchor||D.today,F))", "md(AN),{fs:11,a:'middle'});if(weeks.length)tx(svg,W-R,H-6,md(addDays(AN,F))"))
KIND_JS_EZ = (
    ("function redraw(){press();", "var T0=Z.t;function kset(){var K=(Z.k||{})[cur.code],k;T={};for(k in T0)T[k]=T0[k];for(k in (K||{}))T[k]=K[k];"
                                   "var q=document.getElementById('ez-late');if(q){q.textContent=(cur.mk==='e'&&T.note)||'';q.hidden=!q.textContent;}}\n  function redraw(){kset();press();"),
    ("NW=T.nof?", "NW=T.nw?T.nw:T.nof?"),
    ("h+=tile(JA?('先月（'+T.pmon+'）→ 今月ここまで'):('Last month ('+T.pmon+') → this month so far'),", "h+=tile(JA?('先月（'+T.pmon+'）→ 今月ここまで'+(T.mto||'')):('Last month ('+T.pmon+') → this month so far'+(T.mto||'')),"),
    ("(JA?['先月の平均','直近7日の平均','最新の1日','次の日の見通し','1週間の見通し']:['last month','last 7 days','latest day','next-day outlook','7-day outlook'])",
     "(JA?['先月の平均','直近7日の平均','最新の1日（'+T.ed+'）','次の日の見通し','1週間の見通し']:['last month','last 7 days','latest day ('+T.ed+')','next-day outlook','7-day outlook'])"))


def js_put(js, pairs):
    for a, b in pairs:
        if js.count(a) != 1:
            raise ValueError("台本に差し込む所が見つからない（%s）" % a[:50])
        js = js.replace(a, b)
    return js


def page_script(data):
    """頁の中の台本（図を描く）と、図の元の数字（JSON）。"""
    aj, ej = AREA_JS, EZ_JS
    if isinstance(data, dict) and data.get("k"):
        aj = js_put(aj, KIND_JS)
    if isinstance(data, dict) and (data.get("ez") or {}).get("k"):
        ej = js_put(ej, KIND_JS_EZ)
    return '<script type="application/json" id="fl-area-data">%s</script><script>%s</script>%s' % (
        json.dumps(_finite(data), ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", "<\\/"), aj.strip(),
        ("<script>%s</script>" % ej.strip()) if isinstance(data, dict) and data.get("ez") else "")


def act_data(d, lang):
    """点の図の数字: 需給調整市場＝商品ごとの今月ここまでと前月（平均落札価格・応札倍率）／卸電気＝全国と9エリアの最新の1日・今月ここまで・前月（平均の値段・4時間の値差）。値は入力のまま。
    需給調整市場の最新の1日は、日ごとの線（全国の流れ）の最後の点に在るので、ここには出さない（同じ数字を2回出さない）。"""
    J = lang == "ja"
    j, e = d["jepx"], d["eprx"]
    sn = ["一次調整力", "蓄電池向けの枠", "二次調整力①", "二次調整力②", "三次調整力①", "三次調整力②", "複合商品"] if J else ["Primary", "Battery", "Secondary 1", "Secondary 2", "Tertiary 1", "Tertiary 2", "Composite"]
    er = {r["code"]: r for r in e["mtd"]["rows"]}
    pr = {r["code"]: r for r in ((e.get("prev") or {}).get("rows") or [])}
    epm, jpm = (e.get("prev") or {}).get("month") or "", (j.get("prev") or {}).get("month") or ""
    S3 = lambda m0, ld, pm: [("今月ここまで（%s〜%s）" % (md_ja(m0), md_ja(ld))) if J else "Month so far (%s–%s)" % (md_en(m0), md_en(ld)),  # noqa: E731
                            ("最新の1日（%s）" % md_ja(ld)) if J else "Latest day (%s)" % md_en(ld), ("前月（%s・全日）" % mon_ja(pm)) if J and pm else "前月" if J else ("Last month (%s)" % mon_en(pm)) if pm else "Last month"]
    en = S3(e["mtd"]["from"], e["day"]["date"], epm)
    out = []
    for k, key, ttl, fmt, ref in (("eprx-price", "price", "待機の種類ごとの値段（平均・円（1kW・30分あたり））" if J else "Average price by type of standby (yen per 1 kW per 30 min)", "{v}円" if J else "{v} yen", None),
                                  ("eprx-ratio", "ratio", "待機の種類ごとの、申し込み ÷ 買う量（%）" if J else "Offers ÷ volume sought, by type of standby (%)", "{v}%", 100)):
        ser = [{"n": en[0], "c": KEY_COL, "v": [er[c][key] for c in OCODES]}]
        if pr:
            ser.append({"n": en[2], "c": "#B8BDC6", "v": [(pr.get(c) or {}).get(key) for c in OCODES]})
        out.append({"k": k, "kind": "dots", "title": ttl, "fmt": fmt, "ref": ref, "cats": sn, "cc": list(OCODES), "series": ser})
    jn = S3(j["mtd"]["from"], j["day"]["date"], jpm)
    ja, da, pa = j["mtd"]["areas"], j["day"]["areas"], (j.get("prev") or {}).get("areas") or {}
    an = [("全国" if a == "システム" else a) if J else ("Japan" if a == "システム" else AREA_EN[a]) for a in AREAS]
    keys = ["all"] + [AREA_SLUG[a] for a in AREAS9]
    for k, key, ttl in (("jepx-avg", "avg", "管区ごとの平均の値段（円/kWh）" if J else "Average price by area (yen/kWh)"),
                        ("jepx-s4", "s4", "管区ごとの4時間の値差（円/kWh）" if J else "4-hour spread by area (yen/kWh)")):
        ser = [{"n": jn[1], "c": "#4a4a4a", "o": 1, "v": [(da.get(a) or {}).get(key) for a in AREAS]}, {"n": jn[0], "c": "#4a4a4a", "v": [ja[a][key] for a in AREAS]}]
        if pa:
            ser.append({"n": jn[2], "c": "#B8BDC6", "v": [(pa.get(a) or {}).get(key) for a in AREAS]})
        out.append({"k": k, "kind": "dots", "title": ttl, "fmt": "{v}円" if J else "{v} yen", "ref": None, "cats": an, "keys": keys, "series": ser})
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
            out.append('"%s"' % (("出典: %s（取引結果の速報値・調整力必要量）。内閣府ほかの公表も使い、機械で計算した参考の値。過去の試しで幅が当たっている物だけ（%s%s）" % (eprx_credit.credit("ja"), BASE, PATH)) if J else
                                 "Source: %s Reference values calculated automatically from trading results (preliminary) and requirement tables, the Cabinet Office and others; only outlooks whose ranges held in past tests (%s%s)" % (eprx_credit.credit("en"), BASE, PATH_EN)))
        else:
            out.append('"%s"' % ("今日は見通しを出していません（%s%s）" % (BASE, PATH) if J else "No outlook today (%s%s)" % (BASE, PATH_EN)))
        return ("﻿" + "\r\n".join(out) + "\r\n").encode("utf-8")
    src = ('"出典: ' + eprx_credit.credit("ja") + '（取引結果の速報値 https://www.eprx.or.jp/information/results.php ・調整力必要量 https://www.eprx.or.jp/information/requirements_table.php ）、'
           '内閣府「国民の祝日について」（https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html）から サイエンスエックス株式会社が機械で計算した参考の値。過去の試しで幅が当たっている物だけ（%s%s）"' % (BASE, PATH)) if J else \
          ('"Source: ' + eprx_credit.credit("en") + ' Reference values calculated automatically by Science X Inc. from EPRX trading results (https://www.eprx.or.jp/information/results.php) and requirement tables '
           '(https://www.eprx.or.jp/information/requirements_table.php) and the Cabinet Office holiday list (https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html); only outlooks whose ranges held in past tests (%s%s)"' % (BASE, PATH_EN))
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


# ページの頭の「このページの言葉」（2026-12-01 中島「表ってなに？札って？…席って？」「相手は素人。電気も統計も数学も知らない」）。
# 言葉と1文は、ナレッジの COLUMN 54 の組（値段が動く理由）の言葉にそろえる。8つまで・各1〜2文。
WORDS_JA = [
    ("待機", "発電所や蓄電池が、頼まれたらすぐ出力を変えられる状態で待っていることです。待っているだけで、お金を受け取れます。"),
    ("送配電会社", "電線を持ち、電気の流れを保つ会社です（東京なら東京電力パワーグリッド）。待機の買い手は、この会社です。"),
    ("管区", "電力会社ごとの地域です。北海道・東北・東京・中部・北陸・関西・中国・四国・九州の、9つあります。"),
    ("必要量", "送配電会社が「これだけ待機が要る」と、前もって決めている量です。月と時間帯ごとに決まっていて、取引所が公表しています。"),
    ("買う量", "送配電会社が、その時間に市場で買うと、前もって決めた待機の量です。"),
    ("申し込み", "待機を売りたい発電所や蓄電池は、「この値段で、これだけ待機します」と申し込みます（入札です）。送配電会社は、安い申し込みから順に買います。"),
    ("蓄電池向けの枠", "いちばん速い待機（一次調整力）のうち、専用の通信線を引かなくても参加できる枠です。蓄電池の多くは、ここに申し込みます。正式には「オフライン枠」と言います。"),
    ("値段", "待機は、30分ごとに売り買いします。値段は、1kW の設備を30分待機させた時に受け取る額で、このページでは単位を「円」と書きます（1kW・30分あたり）。"),
]
WORDS_EN = [
    ("Standby", "Power plants and batteries waiting in a state where they can change their output as soon as they are asked. They are paid just for waiting."),
    ("Grid company", "The company that owns an area’s power lines and keeps electricity flowing (in Tokyo, TEPCO Power Grid). It is the buyer of standby."),
    ("Area", "The region of each power company. There are nine: Hokkaido, Tohoku, Tokyo, Chubu, Hokuriku, Kansai, Chugoku, Shikoku and Kyushu."),
    ("Required volume", "The amount of standby the grid company decides in advance that it needs. It is set by month and time of day, and the exchange publishes it."),
    ("Volume sought", "The amount of standby the grid company decides in advance to buy in the market for each time period."),
    ("Offer", "Power plants and batteries that want to sell standby offer “this much standby, at this price” (a bid). The grid company buys the cheapest offers first."),
    ("Battery category", "The part of the fastest standby (primary reserve) that can be joined without laying a dedicated communication line. Most batteries offer here. Its formal name is the “offline category”."),
    ("Price", "Standby is bought and sold for every 30 minutes. The price is what 1 kW of equipment earns for 30 minutes on standby; this page writes it in yen (per kW, per 30 minutes)."),
]

WORDS_NOTE_JA = ("1MW は 1,000kW です。家庭およそ300軒が同時に使う電気の大きさです（目安）。"
                 "kW は出せる電気の大きさの単位で、電気の量を表す kWh とは別です。"
                 "揚水発電所は、水をくみ上げておき、要る時に落として発電する発電所です。"
                 "EPRX は電力需給調整力取引所、JEPX は日本卸電力取引所です。"
                 "「速報値」は、取引のすぐ後に出る値で、あとで少し直ることがあります。")
WORDS_NOTE_EN = ("1 MW is 1,000 kW, roughly the electricity about 300 homes use at the same moment (a rough guide). "
                 "kW is a unit of how much electricity can be put out. It is different from kWh, which shows an amount of electricity. "
                 "A pumped hydro plant pumps water uphill and lets it fall to generate when power is needed. "
                 "EPRX is the exchange for the balancing market; JEPX is the Japan Electric Power Exchange. "
                 "“Preliminary” figures come out just after trading and may be corrected slightly later.")


def words_block(lang):
    """ページの頭のまとめのすぐ下（最初の数字の図の前）に置く「このページの言葉」。値段が動く理由は、連載の入口へ（行き先がある時だけ）。"""
    J = lang == "ja"
    rows = "".join('<div><dt>%s</dt><dd>%s</dd></div>' % (esc(t), esc(x)) for t, x in (WORDS_JA if J else WORDS_EN))
    more = kl(lang, "", "", "連載「需給調整市場の値段が動く理由」" if J else "the series “Why balancing market prices move”")
    more = ('<p class="fl-wmore">%s</p>' % (("値段が動く理由は、%sにあります。" % more) if J else "Why the prices move is explained in %s." % more)) if more else ""
    note = ('<p class="fl-wmore">%s</p>' % esc(WORDS_NOTE_JA if J else WORDS_NOTE_EN))
    return ('<section id="words"><div class="container"><div class="fl-words">\n<h2>%s</h2>\n<p class="fl-wlead">%s</p>\n<dl>%s</dl>\n%s%s</div></div></section>') % (
        esc("このページの言葉" if J else "Words used on this page"),
        esc("このページで使う言葉です。数字の図を読む前に、ここだけ見てください。" if J else "The words this page uses. Please glance at them before reading the charts."),
        rows, note, more)


def area_data_base(lang, today):
    """図を描く台本に渡す数字のうち、管区と待機の種類の名前（頁の台本も、埋め込みの図も同じ物を使う）。キーの並びは頁の JSON のまま。"""
    J = lang == "ja"
    return {"lang": lang, "today": today, "tw": tw_day(lang), "twc": tw_day(lang, True), "codes": SIMPLE_ORDER,
            "names": {c: (PROD_JA.get(c, c) if J else PROD_EN[c]) for c in SIMPLE_ORDER}, "sn": dict(SHORTP_JA if J else SHORTP_EN),
            "slugs": list(AREA_SLUG.values()),
            "full": dict(zip(["all"] + list(AREA_SLUG.values()), [area_name(a, lang) for a in [NAT] + list(AREA_SLUG)])),
            "short": dict(zip(["all"] + list(AREA_SLUG.values()), ["全国", "北海道", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州"] if J else
                              ["JP", "HKD", "THK", "TKY", "CBU", "HKR", "KNS", "CGK", "SKK", "KYS"]))}



# ------------------------------------------------------------------ ひと目で見る段（#easy）と「くわしく」（#more）
# 2026-12-08 中島「マニアックな部分。簡単に見る部分が混ざっていて全部マニアックになっている。ほとんどは簡単にみて明日、１週間、先月の結果と数日先の予測、
# 管区の違いを見たい。あとはマニアックな人。どう整理する？」→ 案（ひと目で／くわしく）に「この形で作る」。
# 頁の頭には、選んだ管区の数字4つ（決まった最新の値段・次の日の見通し・これから1週間・先月→今月ここまで）と、9管区を並べた図1枚
# （先月→直近7日→最新の1日→次の日→1週間）、前の日から大きく動いた所と、これから1週間の予定（3つまで）だけを置く。今までの段は全部「くわしく」（<details id="more">）に畳み、
# 何も消さない（2026-11-29 中島「取ってある材料を頁から落とさない」）。数字は入力のまま（新しく作る数は無い）。言葉は Drive 9_システム/市場の理論/やさしい言葉の決まり.md。
# 最後に、管区ごとの1か月の売上の地図（COLUMN 56 の図1 と同じ絵・最新の月だけ・月に1回変わる物なので毎日変わる段の後。c56map_html・2026-12-14 中島
# 「このコラムの図１を　https://www.scix.co.jp/research/flash　に最新を出したほうがいいよね」）。額は COLUMN 56 と同じ元（出せるデータ.json）で、合わなければ段を落とす。
EZ_AHEAD_KINDS = ("off", "outage", "weather_month", "weather", "pumped", "reserve", "weekday")     # 1週間の予定に出す種類の順（入札・登録の受付のような細かい予定は「くわしく」だけ）
EZ_SRC_JA = re.compile(r"（[^（）]*(?:お知らせ|発表|システム|見通し|予報|機関|公開|届け出)[^（）]*）")
EZ_SRC_EN = re.compile(r"\s*\([^()]*(?:notice|issued|forecast|filing|OCCTO|JMA|HJKS|outlook|announcement)[^()]*\)", re.I)
EZ_LEAD_JA = re.compile(r"^\d+月\d+日（.）(?:〜\d+月\d+日（.）)?(?:は、|、)")
EZ_LEAD_EN = re.compile(r"^On [A-Z][a-z]{2} \d+ \([A-Z][a-z]{2}\), ")


def _ez(v, nd=2):
    return round(v, nd) if num_ok(v) else None


def _ez3(p):
    return [_ez(x) for x in p] if isinstance(p, list) and len(p) == 3 and all(num_ok(x) for x in p) else None


def ez_short_date(it, lang):
    """予定の日付の札（12月12日（土）〜13日（日）／Dec 12 (Sat)–13 (Sun)）。"""
    a, b = it.get("date"), it.get("date_end")
    if not is_day(a):
        return ""
    s = dw(a, lang)
    if is_day(b) and b != a:
        db = datetime.date.fromisoformat(b)
        tail = ("%d日（%s）" % (db.day, WD_JA[db.weekday()])) if lang == "ja" else "%d (%s)" % (db.day, WD_EN[db.weekday()])
        if b[:7] != a[:7]:
            tail = dw(b, lang)
        s += ("〜" if lang == "ja" else "–") + tail
    return s


def ez_ahead(d, lang, n=3):
    """これから1週間の予定（3つまで・種類ごとに1つ・日付の順）: [(日付の札, 文, 向きの一言)]。入力は eprx.movers.ahead（くわしくの「これから1週間で変わる事」と同じ物）。"""
    J = lang == "ja"
    items = [it for it in (dig(movers_of(d), "ahead", "items") or []) if isinstance(it, dict)]
    pick = []
    for k in EZ_AHEAD_KINDS:
        for it in items:
            t = it.get("ja" if J else "en") or ""
            if it.get("kind") == k and t and _clean(lang, t, it.get("effect_ja" if J else "effect_en") or ""):
                pick.append(it)
                break
        if len(pick) >= n:
            break
    pick.sort(key=lambda it: it.get("date") or "")
    out = []
    for it in pick:
        t = it.get("ja" if J else "en") or ""
        t = (EZ_SRC_JA if J else EZ_SRC_EN).sub("", t)
        t = _first_sentence(t, lang)
        t2 = (EZ_LEAD_JA if J else EZ_LEAD_EN).sub("", t)
        if t2 != t and not J:
            t2 = t2[:1].upper() + t2[1:]
        ef = it.get("effect_ja" if J else "effect_en") or ""
        dirw = ""
        if ef and it.get("effect_cert") in ("sure", "probably"):
            if J:
                if it.get("kind") == "outage":                     # 確かめてあるのは申し込みの量まで（値段の向きは、過去のデータではそろっていない＝bin/market_movers.outage_price_rate）
                    dirw = {"up": "売り手の申し込みが増えやすい（値段の向きは読めません）", "down": "売り手の申し込みが減りやすい（値段の向きは読めません）"}.get(it.get("avail"), "")
                    if dirw and it.get("price_known"):
                        dirw = "申し込みが増えやすく、値段は下がりやすい（これまでの例）" if it["avail"] == "up" else "申し込みが減りやすく、値段は上がりやすい（これまでの例）"
                elif it.get("kind") == "pumped":                   # 言えるのは市場で買う量まで
                    dirw = "市場で買う量が増える見込み" if "増える見込み" in ef else ("市場で買う量が減る見込み" if "減る見込み" in ef else "")
                else:
                    dirw = "値段は下がりやすい（これまでの例）" if "下がり" in ef else ("値段は上がりやすい（これまでの例）" if "上がり" in ef else "")
            else:
                low = ef.lower()
                if it.get("kind") == "outage":
                    dirw = {"up": "Offers tend to rise (price direction cannot be read)", "down": "Offers tend to fall (price direction cannot be read)"}.get(it.get("avail"), "")
                    if dirw and it.get("price_known"):
                        dirw = "Offers tend to rise and prices to fall (past cases)" if it["avail"] == "up" else "Offers tend to fall and prices to rise (past cases)"
                elif it.get("kind") == "pumped":
                    dirw = "More is expected to be bought in the market" if "expected to rise" in low else ("Less is expected to be bought in the market" if "expected to fall" in low else "")
                else:
                    dirw = "Prices have tended to fall (past cases)" if (" fell" in low or " fall" in low or "lower" in low) else (
                        "Prices have tended to rise (past cases)" if (" rose" in low or " rise" in low or "higher" in low) else "")
        sd = ez_short_date(it, lang)
        if sd and is_day(it.get("date")) and dw(it["date"], lang) in t2:      # 文がもう日付で始まる・日付を含む時は、前に日付を付けない（二重にしない）
            sd = ""
        out.append((sd, t2, dirw))
    return out


def ez_moves(d, n=3):
    """前の日から大きく動いた所（3つまで）: ([(管区, 商品, 前の日の値段, その日の値段, 向き)], その日, 前の日, 全部の数)。入力は eprx.movers.moves。"""
    m = movers_of(d)
    if not m:
        return [], None, None, 0
    out = []
    for x in m.get("moves") or []:
        a, c, p, q = x.get("area"), x.get("lead"), dig(x, "prev", "price"), dig(x, "cur", "price")
        if a in AREA_SLUG and c in SIMPLE_ORDER and num_ok(p) and num_ok(q):
            out.append((a, c, p, q, "up" if q > p else "dn"))
    return out[:n], m.get("day"), m.get("prev_day"), len(out)


def ez_data(d, L, lang, hm):
    """ひと目で見る段の数字（頁の台本が、管区・待機の種類・市場を替えた時に描き直す）。
    e[商品][範囲] = [先月の平均, 今月ここまで, 直近7日の平均, 最新の1日, 次の日の見通し[値,下,上], 1週間の見通し[値,下,上]]（無い物は null）
    j[範囲] = [先月の平均, 今月ここまで, 直近7日の平均, 最新の1日, 最新の1日の4時間の値差]（卸電力・円/kWh）"""
    J = lang == "ja"
    e, jx = d["eprx"], d["jepx"]
    pba = e.get("prev_by_area") or {}
    mba = dig(e, "detail", "by_area") or {}
    prow = {r.get("code"): r.get("price") for r in (dig(e, "prev", "rows") or []) if isinstance(r, dict)}
    mrow = {r.get("code"): r.get("price") for r in (dig(e, "mtd", "rows") or []) if isinstance(r, dict)}
    E = {}
    for c in SIMPLE_ORDER:
        ek = kview(d, L, c)[0]["eprx"]
        drow = {r.get("code"): r.get("price") for r in (dig(ek, "day", "rows") or []) if isinstance(r, dict)}
        dl = [x for x in (ek.get("daily") or []) if isinstance(x, dict)]
        row = {}
        for a in [NAT] + list(AREA_SLUG):
            slug = "all" if a == NAT else AREA_SLUG[a]
            h = ((hm or {}).get(c) or {}).get(slug) or {}
            pm = prow.get(c) if a == NAT else (pba.get(c) or {}).get(a)
            mt = mrow.get(c) if a == NAT else ((mba.get(c) or {}).get(a) or {}).get("avg_price")
            y, a7 = h.get("y"), h.get("a7")
            if a == NAT and y is None:
                y = drow.get(c)
            if a == NAT and a7 is None:
                vs = [dig(x, "rows", c, "price") for x in dl[-7:]]
                vs = [v for v in vs if num_ok(v)]
                a7 = sum(vs) / len(vs) if vs else None
            row[slug] = [_ez(pm), _ez(mt), _ez(a7), _ez(y), _ez3(h.get("t")), _ez3(h.get("w"))]
        if any(any(v is not None for v in r[:4]) for r in row.values()):
            E[c] = row
    jl = jx.get("latest_day") or ""
    last7 = [x for x in (jx.get("daily") or []) if isinstance(x, dict) and (x.get("date") or "") <= jl][-7:]
    JP = {}
    for a in ["システム"] + list(AREA_SLUG):
        slug = "all" if a == "システム" else AREA_SLUG[a]
        vs = [dig(x, "areas", a, "avg") for x in last7]
        vs = [v for v in vs if num_ok(v)]
        JP[slug] = [_ez(dig(jx, "prev", "areas", a, "avg")), _ez(dig(jx, "mtd", "areas", a, "avg")), _ez(sum(vs) / len(vs)) if vs else None,
                    _ez(dig(jx, "day", "areas", a, "avg")), _ez(dig(jx, "day", "areas", a, "s4"))]
    first = _TW.get("first")
    wk = (L or {}).get("weeks") or []
    w1 = wk[0] if wk and isinstance(wk[0], dict) and is_day(wk[0].get("from")) and is_day(wk[0].get("to")) else None
    pmon = dig(e, "prev", "month") or ""
    jpm = dig(jx, "prev", "month") or ""
    nof = not any((r or [None] * 6)[4] or (r or [None] * 6)[5] for A in E.values() for r in A.values())   # 見通しを1つも出していない日（「当たらなかった所」と言わない）
    t = {
        "eday": dw(e["latest_day"], lang) if is_day(e.get("latest_day")) else "",
        "tday": dw(first, lang) if (is_day(first) and not nof) else "",   # 見通しを出していない日は日付を付けない（「次の日の見通し」）
        "nof": nof,
        "wk": (("%s〜%s" % (md_ja(w1["from"]), md_ja(w1["to"]))) if J else "%s–%s" % (md_en(w1["from"]), md_en(w1["to"]))) if w1 else "",
        "pmon": (mon_ja(pmon) if J else mon_en(pmon)) if pmon else "",
        "jday": dw(jx["latest_day"], lang) if is_day(jx.get("latest_day")) else "",
        "jpmon": (mon_ja(jpm) if J else mon_en(jpm)) if jpm else "",
        "hint": {c: PROD_HINT[c][0 if J else 1] for c in SIMPLE_ORDER if c in PROD_HINT},
    }
    out = {"e": E, "j": JP, "t": t, "short": {c: (SHORTP_JA if J else SHORTP_EN)[c] for c in SIMPLE_ORDER}}
    if ahead_of(d):                                     # 種類ごとに日が違う日: 札の日付と、遅れた種類の1行を、種類ごとに渡す（台本が、選んだ種類の物に替える）
        out["k"] = {}
        for c in E:
            dk, Lk = kview(d, L, c)
            ny = bool(L) and Lk.get("notyet") == c
            has = any((r or [None] * 6)[4] or (r or [None] * 6)[5] for r in E[c].values())
            f = dig(outlook_of(dk) or {}, "daily", c, "fcst") if (L and not ny) else None
            f = f[0].get("date") if isinstance(f, list) and f and isinstance(f[0], dict) else None
            ld = code_day(d, c)
            out["k"][c] = {"eday": dw(ld, lang), "ed": smd(ld, lang), "tday": dw(f, lang) if (is_day(f) and not nof) else "",
                           "wk": _wk_days((Lk.get("weeks") or [{}])[0], lang).strip(" （）()") if (L and not ny) else "",
                           "mto": ("（%sまで）" % md_ja(e["mtd"]["to"])) if J else " (to %s)" % md_en(e["mtd"]["to"]),
                           "nw": ("先の見通しを、まだ作り直せていません" if J else "The outlook has not been rebuilt yet") if (ny and not has) else "", "note": late_note(d, c, lang)}
    return out


def ez_tile(k, v, s, kind="a", badge=""):
    return '<div class="fl-ez-tile %s"><div class="k">%s%s</div><div class="v">%s</div><div class="s">%s</div></div>' % (
        kind, esc(k), ('<span class="b">%s</span>' % esc(badge)) if badge else "", v, esc(s))


def ez_tiles_html(ez, lang, slug="all", code="1-0"):
    """頁を焼いた時の数字4つ（全国・一次調整力）。台本が動く時は、選んだ管区と種類で描き直す（同じ文の型）。"""
    J = lang == "ja"
    r = dig(ez, "e", code, slug)
    T = dict(ez["t"], **(dig(ez, "k", code) or {}))
    if not r:
        return ""
    yen = (lambda v: "%s<small>円/kW・30分</small>" % format(v, ".2f")) if J else (lambda v: "%s<small> yen/kW·30 min</small>" % format(v, ".2f"))
    rng = (lambda p: "幅 %s〜%s円（10回のうち8回が入る範囲）" % (format(p[1], ".2f"), format(p[2], ".2f"))) if J else (lambda p: "range %s–%s yen (holds 8 times in 10)" % (format(p[1], ".2f"), format(p[2], ".2f")))
    pm, mt, a7, y, tt, ww = r
    nw = T.get("nw") or (("きょうは見通しを作れていません" if J else "No outlook today") if T.get("nof") else
          ("過去に試して、幅が当たらなかった所です" if J else "Past tests did not hold for this one"))
    out = []
    out.append(ez_tile(("%sの値段" % T["eday"]) if J else "Price on %s" % T["eday"], yen(y) if y is not None else "—",
                       (("直近7日の平均 %s円" % format(a7, ".2f")) if J else "Last 7 days, average: %s yen" % format(a7, ".2f")) if a7 is not None else "",
                       "a", "決まった値段（速報値）" if J else "settled (preliminary)"))
    out.append(ez_tile((("%sの見通し" % T["tday"]) if J else "Outlook for %s" % T["tday"]) if T["tday"] else ("次の日の見通し" if J else "Next-day outlook"), yen(tt[0]) if tt else ("出していません" if J else "Not shown"),
                       rng(tt) if tt else nw, "f", "見通し" if J else "outlook"))
    out.append(ez_tile((("これから1週間（%s）" % T["wk"]) if J else "Next 7 days (%s)" % T["wk"]) if T["wk"] else ("これから1週間" if J else "Next 7 days"), (("約" if J else "") + yen(ww[0])) if ww else ("出していません" if J else "Not shown"),
                       rng(ww) if ww else nw, "f", "見通し" if J else "outlook"))
    if pm is not None and mt is not None:
        v = ("%s → %s<small>円/kW・30分</small>" % (format(pm, ".2f"), format(mt, ".2f"))) if J else "%s → %s<small> yen/kW·30 min</small>" % (format(pm, ".2f"), format(mt, ".2f"))
        ch = (mt - pm) / pm if pm else 0
        s = ("上がっています" if ch > 0.05 else "下がっています" if ch < -0.05 else "ほぼ同じです") if J else ("up" if ch > 0.05 else "down" if ch < -0.05 else "about the same")
    else:
        v, s = "—", ""
    out.append(ez_tile(("先月（%s）→ 今月ここまで%s" % (T["pmon"], T.get("mto") or "")) if J else "Last month (%s) → this month so far%s" % (T["pmon"], T.get("mto") or ""), v, s, "a"))
    return "".join(out)


def first_words_html(lang):
    """先頭の図（2MW の蓄電所1基の売上の地図）の前に置く2行。図に出る言葉（待機・MW・管区・速報値）と、3つの市場の違い。くわしくは下の「このページの言葉」へ。"""
    J = lang == "ja"
    a = ("言葉: 待機＝頼まれたらすぐ出力を変えられる状態で待つこと（待つだけでお金を受け取れます）／MW＝電気の大きさ（1MW は家庭およそ300軒ぶん）／管区＝電力会社ごとの地域（9つ）／速報値＝取引のすぐ後に出る値（あとで少し直ることがあります）。くわしくは、下の「<a href=\"#words\">このページの言葉</a>」に。" if J else
         "Terms: standby = being ready to change output the moment you are asked (you are paid just for waiting); MW = size of electricity (1 MW is about 300 homes); area = the region of each power company (nine in all); preliminary = the figure published right after trading (it may be corrected slightly later). More in <a href=\"#words\">Words used on this page</a>.")
    b = ("3つの市場: <a href=\"/column-balancing-market\" target=\"_top\">需給調整市場</a>（EPRX）は待機を売り買いする市場、卸電力市場（JEPX）は電気そのものを売り買いする市場、容量市場は4年先の電気の供給力を前もって買う市場です。" if J else
         "The three markets: the <a href=\"/en/column-balancing-market\" target=\"_top\">balancing market</a> (EPRX) trades standby, the wholesale market (JEPX) trades electricity itself, and the capacity market buys electricity supply capacity four years ahead.")
    return '<p class="fl-key fl-first">%s<br>%s</p>' % (a, b)


def sec_easy(d, lang, L, latest_issue, data, hm):
    """ひと目で見る段（#easy）の中身。data に ez（台本が描く数字）を足す。"""
    J = lang == "ja"
    ez = ez_data(d, L, lang, hm)
    data["ez"] = ez
    codes = [c for c in SIMPLE_ORDER if c in ez["e"]]
    p = []
    p.append(first_words_html(lang))                    # 先頭の図の前に、図に出る言葉を3行まで（2026-12-20 素人の目: 言葉の説明が図より後ろにあった）
    c56 = c56map_html(d, lang)                          # 管区ごとの1か月の売上の小さな地図（月を選べる）を頭に（2026-12-15 中島「日本地図の（先月）をTOPにここにも月の切り替えボタン入れて」
    if c56:                                             # 「この日本地図と月の稼ぎがないとナンのための今日や明日の数字カ理解できない」）
        p.append(c56)
    f = lambda lab, row: '<div class="sim-f"><p class="sim-lb">%s</p>%s</div>' % (esc(lab), row)
    p.append('<div class="fl-ez-ctl">%s</div>' % panel(
        "市場と管区を選ぶ" if J else "Choose a market and an area", "押すと、下の数字と図がその場で替わります" if J else "Tap to change the numbers and charts below",
        f("市場" if J else "Market",
          '<div class="fl-ez-row fl-ez-mk" role="group" aria-label="%s"><button type="button" data-mk="e" aria-pressed="true">%s</button><button type="button" data-mk="j" aria-pressed="false">%s</button></div>' % (
              esc("市場" if J else "Market"), esc("需給調整市場" if J else "Balancing market"), esc("卸電力市場" if J else "Wholesale market")))
        + f("待機の種類" if J else "Type of standby",
            '<div class="fl-ez-row fl-ez-code" role="group" aria-label="%s">%s</div>' % (
                esc("待機の種類" if J else "Type of standby"),
                "".join('<button type="button" data-code="%s" aria-pressed="%s"><span>%s</span><small>%s</small></button>' % (
                    c, "true" if c == "1-0" else "false", esc(ez["short"][c]), esc(PROD_TAG[c][0 if J else 1])) for c in codes)))
        + f("管区" if J else "Area",
            '<div class="fl-ez-row fl-ez-area" role="group" aria-label="%s">%s</div>' % (
                esc("管区" if J else "Area"),
                '<button type="button" data-area="all" aria-pressed="true">%s</button>' % esc("全国" if J else "Japan") +
                "".join('<button type="button" data-area="%s" aria-pressed="false">%s</button>' % (s, esc(a if J else AREA_EN[a])) for a, s in AREA_SLUG.items())))))
    p.append('<p class="fl-ez-sel" id="ez-sel">%s</p>' % esc("全国・一次調整力" if J else "Japan · Primary reserve"))
    p.append('<div class="fl-ez-tiles" id="ez-tiles">%s</div>' % ez_tiles_html(ez, lang))
    if ez.get("k"):                                     # 遅れた種類を選んだ時だけ出る1行（台本が替える）
        nt = (ez["k"].get("1-0") or {}).get("note") or ""
        p.append('<p class="fl-ez-late" id="ez-late" style="margin:8px 0 0;font-size:.92rem;font-weight:700;line-height:1.7;color:#7A4A00"%s>%s</p>' % ("" if nt else " hidden", esc(nt)))
    p.append('<p class="fl-ez-unit" id="ez-unit">%s</p>' % esc(
        "値段の単位 円/kW・30分 ＝ 1kW を30分待機させた時の額です。" if J else "Unit: yen per kW per 30 minutes = what 1 kW of standby earns for 30 minutes."))
    # 言葉の説明は、選ぶ所と結果の間に挟まず、結果のすぐ下に置く（スマホで、押した所と替わる数字が同じ画面に入るように＝2026-12-27）
    p.append('<p class="fl-ez-hint" id="ez-hint">%s</p>' % esc(
        ("需給調整市場は、送配電会社が発電所や蓄電池の「待機」を買う市場です。値段は、1kW の設備を30分待機させた時の額です（円/kW・30分）。いま選んでいる種類: 一次調整力＝%s。" % PROD_HINT["1-0"][0]) if J else
        "In the balancing market, grid companies buy “standby” from power plants and batteries. Price = what 1 kW of standby earns for 30 minutes (yen per kW per 30 minutes). Selected: primary reserve = %s." % PROD_HINT["1-0"][1]))
    # 7つの種類の早見（今は選んだ1つだけが上の1行に出ていた＝2026-12-20 素人の目）。速さは PROD_HINT（「くわしく」の各札と同じ字）をそのまま使う
    p.append('<details class="fl-c56d"><summary>%s</summary><ul class="fl-ez-kinds" aria-label="%s">%s</ul></details>' % (
        esc("7つの待機の種類は、何が違うか" if J else "How the seven types of standby differ"),
        esc("7つの種類の早見" if J else "The seven kinds at a glance"),
        "".join('<li><b>%s</b>＝%s</li>' % (esc(ez["short"][c]), esc(PROD_HINT[c][0].replace("（蓄電池向けの枠）", ""))) for c in codes) if J else      # 蓄電池向けの枠だけは、名前が頭に出るので説明の中の名前を落とす
        "".join('<li><b>%s</b> = %s</li>' % (esc(ez["short"][c]), esc(PROD_HINT[c][1].replace("the battery category: ", ""))) for c in codes)))
    p.append('<h3>%s</h3>' % esc("9つの管区を並べる" if J else "Nine areas side by side"))
    p.append('<p class="fl-ez-diff" id="ez-diff"></p>')
    p.append('<div class="fl-ez-chart" id="ez-chart"><p class="md-note">%s</p></div>' % esc(
        "この図は、ページの中のプログラム（JavaScript）が描きます。" if J else "This chart is drawn by a script on the page."))
    p.append('<div class="fl-ez-lg" id="ez-lg"></div>')
    try:                                                # 「ひと目で」と「くわしく」の間の段（2026-12-25 中島「間ぐらいの感じが良いよね」）。作れない日は、この段だけ抜く
        mid = flash_mid.section(d, lang, codes, ez["short"])
    except Exception as ex:  # noqa: BLE001
        print("注: 「1日と今月の動き」の段を作れなかった＝この段だけ抜く: %s" % str(ex)[:150])
        mid = ""
    if mid:
        p.append(mid)
    mv, mday, mprev, mn = ez_moves(d)
    if mv:
        p.append('<h3>%s</h3>' % esc(("%sの値段で、前の日から大きく動いた所" % dw(mday, lang)) if J else "Biggest moves on %s from the day before" % dw(mday, lang)))
        lis = []
        for a, c, pv, cv, dr in mv:
            if J:
                lis.append('<li><b>%sの%s</b> <span class="%s">%s円 → %s円（%s）</span></li>' % (
                    esc(a), esc(SHORTP_JA[c]), dr, format(pv, ".2f"), format(cv, ".2f"), "上がりました" if dr == "up" else "下がりました"))
            else:
                lis.append('<li><b>%s, %s</b> <span class="%s">%s → %s yen (%s)</span></li>' % (
                    esc(AREA_EN[a]), esc(SHORTP_EN[c]), dr, format(pv, ".2f"), format(cv, ".2f"), "up" if dr == "up" else "down"))
        rest = mn - len(mv)
        if J:
            mt_ = ("動いた訳と、ほかの%dつは「くわしく」に →" % rest) if rest > 0 else "動いた訳は「くわしく」に →"
        else:
            mt_ = ("Why they moved, and %d more, under “More detail” →" % rest) if rest > 0 else "Why they moved, under “More detail” →"
        more = '<li class="m"><a href="#today">%s</a></li>' % esc(mt_)
        p.append('<ul class="fl-ez-mv">%s%s</ul>' % ("".join(lis), more))
    ah = ez_ahead(d, lang)
    if ah:
        p.append('<h3>%s</h3>' % esc("これから1週間の予定" if J else "Coming up this week"))
        p.append('<ul class="fl-ez-ah">%s<li class="m"><a href="#schedule">%s</a></li></ul>' % (
            "".join('<li>%s<span class="t">%s</span>%s</li>' % (('<span class="d">%s</span>' % esc(dd)) if dd else "", esc(t), ('<span class="e">%s</span>' % esc(w)) if w else "") for dd, t, w in ah),
            esc("ほかの予定と、発電所の停止・天気・暦は「くわしく」に →" if J else "More dates, plant outages, weather and calendar under “More detail” →")))
    links = []
    if latest_issue:
        links.append('<a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="%s/research/%s">%s</a>' % (
            "" if J else "/en", latest_issue, esc(("先月のまとめを読む（月号・%s号）" % mon_ja(latest_issue)) if J else "Last month in full (monthly issue, %s)" % mon_en(latest_issue))))
    links.append('<a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="#columns">%s</a>' % esc("値段が動く訳を読む（コラム）" if J else "Why prices move (columns)"))
    p.append('<p class="fl-ez-go">%s</p>' % "".join(links))
    return "\n".join(p)


_C56 = {}


def c56map_refresh():
    """毎朝、焼く前に地図を作り直す（作業域の column56/台本/make_map_part.py・出せるデータ.json の最後の月）。
    試し（SCIX_FLASH_C56MAP を替えた時）と、作り手の無い所では作り直さない。作れなくても頁は止めない（下の c56map_read が月と額を確かめて、合わなければ段を落とす）。"""
    _C56.clear()
    if os.environ.get("SCIX_FLASH_C56MAP") or not (os.path.isfile(C56_MAKER) and os.path.isfile(C56_PY)):
        return
    try:
        r = subprocess.run([C56_PY, C56_MAKER, "--out", C56MAP_DIR, "--lang", "ja,en"], capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            print("注: 管区ごとの売上の地図を作り直せなかった（rc=%s）: %s" % (r.returncode, (r.stderr or r.stdout).strip()[-200:]))
    except Exception as ex:  # noqa: BLE001
        print("注: 管区ごとの売上の地図を作り直せなかった: %s" % str(ex)[:200])


def c56_money(v, lang):
    return ("¥%.2fM" % (v / 100.0)) if lang == "en" else "{:,}万円".format(int(v))


def c56map_read():
    """地図（meta.json と日英の SVG）を読み、出せるデータ.json の最後の月と9管区の売上が同じかを確かめる。返り: (中身, 落とした訳)。"""
    try:
        meta = json.load(open(os.path.join(C56MAP_DIR, "meta.json"), encoding="utf-8"))
        rd = json.load(open(C56_DATA, encoding="utf-8"))
    except (OSError, ValueError) as ex:
        return None, "地図か元の数が読めない（%s）" % str(ex)[:120]
    try:
        ym = rd["月"][-1]
        want = {a: rd["1_売上_20か月"][ym][a] for a in AREAS[1:]}
    except (KeyError, IndexError, TypeError):
        return None, "出せるデータ.json の形が違う"
    if meta.get("month") != ym:
        return None, "地図の月 %s が、出せるデータ.json の最後の月 %s と違う" % (meta.get("month"), ym)
    rev = meta.get("rev") or {}
    if any(rev.get(a) != want[a] for a in want):
        return None, "地図の額が、出せるデータ.json の %s の額と違う" % ym
    svg = {}
    for lang in ("ja", "en"):
        for k in ("wide", "narrow"):
            try:
                t = open(os.path.join(C56MAP_DIR, lang, k + ".svg"), encoding="utf-8").read()
            except OSError:
                return None, "地図の絵（%s/%s.svg）が無い" % (lang, k)
            if not t.startswith("<svg") or "<script" in t:
                return None, "地図の絵（%s/%s.svg）の形が違う" % (lang, k)
            miss = [a for a in want if htmlesc(c56_money(want[a], lang)) not in t]
            if miss:
                return None, "地図の絵（%s/%s.svg）に %s の額が無い" % (lang, k, "・".join(miss))
            svg[(lang, k)] = t
    mini = {}
    months = meta.get("months") or []
    mt = meta.get("months_text") or {}
    ok_m = bool(months) and months[-1].get("ym") == ym and [m.get("ym") for m in months] == [x for x in rd["月"] if x <= ym][-len(months):]
    if ok_m:
        for m in months:                                # 月ごとの額が 出せるデータ.json と同じか（1つでも違えば小さな地図は使わない）
            if any(m["rev"].get(a) != rd["1_売上_20か月"][m["ym"]][a] for a in AREAS[1:]):
                ok_m = False
                break
    if ok_m:
        for lang in ("ja", "en"):
            try:
                t = open(os.path.join(C56MAP_DIR, lang, "mini.svg"), encoding="utf-8").read()
            except OSError:
                ok_m = False
                break
            rows = mt.get(lang) or []
            if not t.startswith("<svg") or "<script" in t or t.count('class="pg"') < 9 or [r.get("ym") for r in rows] != [m["ym"] for m in months]:
                ok_m = False
                break
            if any(rows[-1]["amt"][i] != c56_money(want[a], lang) for i, a in enumerate(AREAS[1:])):
                ok_m = False
                break
            mini[lang] = t
    if not ok_m:
        print("注: 管区ごとの売上の小さな地図（月を選べる形）を使えない＝前の大きな地図で出す")
        mini = {}
    days_ok = bool(mini) and c56days_ok(meta)
    return dict(meta, svg=svg, want=want, mini=mini, days_ok=days_ok), ""


def c56days_ok(meta):
    """meta.json の日ごとの売上が、元（state/market_day/earn/<月>.json）の数と1つずつ同じか・日が続いているか・字の数が合うか。
    合わなければ「1日」の段を出さない（1か月の地図だけ・前の形）。"""
    days = meta.get("days") or []
    dt_ = meta.get("days_text") or {}
    if not days:
        return False
    src = {}
    try:
        for x in days:
            ym = x["d"][:7]
            if ym not in src:
                src[ym] = json.load(open(os.path.join(C56_DAY_EARN, ym + ".json"), encoding="utf-8"))
            for a in AREAS[1:]:
                r = src[ym]["areas"][a].get(x["d"])
                if r is None or r["sales"] != x["rev"][a]:
                    print("注: 日ごとの売上が元と違う（%s %s）＝「1日」の段を出さない" % (x["d"], a))
                    return False
    except (OSError, ValueError, KeyError, TypeError) as ex:
        print("注: 日ごとの売上の元が読めない（%s）＝「1日」の段を出さない" % str(ex)[:120])
        return False
    ds = [x["d"] for x in days]
    if ds != sorted(ds) or len(set(ds)) != len(ds):
        print("注: 日ごとの売上の日の並びがおかしい＝「1日」の段を出さない")
        return False
    for lang in ("ja", "en"):
        rows = dt_.get(lang) or []
        if [r.get("d") for r in rows] != ds or any(len(r.get("amt") or []) != 9 for r in rows):
            print("注: 日ごとの売上の字（%s）が数と合わない＝「1日」の段を出さない" % lang)
            return False
    last = datetime.date.fromisoformat(ds[-1])
    if (datetime.date.today() - last).days > 3:
        print("注: 日ごとの売上の最後の日が %s（3日より古い）。毎朝の market_day_earnings.py を見る" % ds[-1])
    return True


def htmlesc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def c56map_html(d, lang):
    """「ひと目で見る」の最後の段: 管区ごとの1か月の売上の地図（COLUMN 56 の図1 と同じ絵・最新の月だけ）。地図が無い・月や額が合わない日は空（段を落とす）。"""
    if "v" not in _C56:
        _C56["v"] = c56map_read()
        if not _C56["v"][0]:
            print("注: 管区ごとの売上の地図の段を落とした: %s" % _C56["v"][1])
    m = _C56["v"][0]
    if not m:
        return ""
    J = lang == "ja"
    ym = m["month"]
    tx = (m.get("text") or {}).get(lang) or {}
    made = str(d.get("_made_on") or d.get("made_on") or "")[:7]
    prev = ""
    if len(made) == 7:
        y, mo = int(made[:4]), int(made[5:7])
        prev = "%04d-%02d" % (y - (mo == 1), 12 if mo == 1 else mo - 1)
    lab = (m.get("label") or {}).get(lang) or ym
    if J:
        h = ("先月（%s）、2MW の蓄電所1基は管区でいくら売り上げたか" % lab) if ym == prev else "%s、2MW の蓄電所1基は管区でいくら売り上げたか" % lab
    else:
        h = ("Last month (%s): revenue of one 2MW battery, by area" % lab) if ym == prev else "%s: revenue of one 2MW battery, by area" % lab
    w = m["want"]
    lo_ = min(w.values())                                                # いちばん多い側は c56_top（同じ額・ほぼ並ぶ管区は全部並べる）
    bots = [a for a in w if w[a] == lo_]
    nm = (lambda xs: "と".join(xs)) if J else (lambda xs: " and ".join(AREA_EN[a] for a in xs))
    if J:
        lead = ("2MW・8MWh の蓄電所1基が、1か月に売り上げる額を、公表データから当社が計算しました（料金を引く前・税抜）。"
                "いちばん多いのは%s、いちばん少ないのは%s（%s）です。" % (c56_top(w, lang), nm(bots), c56_money(lo_, lang)))
        more = "売上シミュレーションで試算する（月と市場を選ぶ・手元に残る額も）→"
    else:
        lead = ("What one 2MW / 8MWh battery takes in over a month, calculated by ScienceX from published data (before charges, excluding tax). "
                "Highest: %s. Lowest: %s (%s)." % (c56_top(w, lang), nm(bots), c56_money(lo_, lang)))
        more = "Try the Revenue Simulator (choose a month and the markets, and see what is left in hand) →"
    # 数え方の断り（2026-12-16 中島「30分残す形に直す」「市場レポートも更新して」）: 売り切った電池はほとんどの待機を売れない（継続時間30分の決まり）
    keep = ("電池には、いつも30分ぶんの電気を残す数え方です（電気を売り切ると、次に充電するまで、ほとんどの種類の待機を売れないため）。" if J else
            "The battery always keeps 30 minutes of electricity in this count, because once it is empty it cannot sell most kinds of standby until it charges again.")
    foot = ("" if J else " ").join(x for x in (c56note_plain(tx.get("note"), lang), keep) if x) + (("　" + tx["src"]) if tx.get("src") else "")   # 「卸＝…」の言葉の行は、内訳の札の無いこの地図には要らない
    if m.get("mini"):
        return c56mini_html(m, lang, prev, foot)
    return "\n".join([
        '<h3 id="c56map">%s</h3>' % esc(h),
        '<p class="fl-ez-hint">%s</p>' % esc(lead),
        '<figure class="fl-c56"><div class="w">%s</div><div class="n">%s</div><figcaption>%s</figcaption></figure>' % (
            m["svg"][(lang, "wide")], m["svg"][(lang, "narrow")], esc(foot)),
        '<ul class="fl-ez-ah"><li class="m"><a href="%s">%s</a></li></ul>' % (C56_PATH[lang], esc(more))])


def c56note_plain(note, lang):
    """地図の「数の出し方」の注（作業域 make_map_part.py の meta の note＝COLUMN 56 と共用）を、頁の言葉にほどいて置き直す。
    月の額（月113〜147万円）が読めなければ元の注のまま。「落札」「追加の値段」は、買われた・追加オークションの値段に。"""
    if not note:
        return note
    J = lang == "ja"
    m = re.search(r"月([\d,.]+〜[\d,.]+万円)" if J else r"¥([\d.,]+[–-][\d.,]+M) a month", note)
    if not m:
        return note
    if J:
        return ("需給調整市場（一次調整力・二次調整力②・三次調整力①・三次調整力②・複合商品）と卸電力市場の全部に出し、待機を売るだけで、実際には電気を出さなかった場合の額です。"
                "容量市場（4年先の電気の供給力を買う市場）は、どの月も、2027年度向けの追加オークションの値段で買われた場合の額（月%s）を足しています。" % m.group(1))
    return ("The balancing market (Primary, Secondary 2, Tertiary 1, Tertiary 2 and composite products) and the wholesale market are all used, selling standby only and never actually delivering power. "
            "The capacity market (which buys supply capacity four years ahead) is included at the amount you would receive if bought at the price of the additional auction for fiscal 2027 (¥%s a month), the same in every month." % m.group(1))


def c56_lead(rev):
    """1位と2位の差が1%より小さい月だけ、ほぼ並ぶ管区（いちばん多い額の5%以内・多い順）と、平均を上から2けたにまるめた額（作業域 column56/c56_text.py の lead() と同じ決まり・2026-12-27）。ほかは None。"""
    o = sorted(rev, key=lambda a: (-rev[a], AREAS.index(a)))
    top = rev[o[0]]
    if top < 10 or rev[o[1]] == top or (top - rev[o[1]]) / top >= 0.01:
        return None
    g = [a for a in o if rev[a] >= top * 0.95]
    if len(g) > 5:
        g = [a for a in o if rev[a] >= top * 0.99]
    m = sum(rev[a] for a in g) / len(g)
    u = 10 ** (len(str(int(m + 0.5))) - 2)
    return g, int(m / u + 0.5) * u


def c56_top(rev, lang):
    """月の売上の「いちばん多い管区（額）」の字。ほぼ並ぶ月は、並ぶ管区と「◯万円前後」。"""
    J, t = lang == "ja", c56_lead(rev)
    if t:
        xs = t[0] if J else [AREA_EN[a] for a in t[0]]
        return ("ほぼ並ぶ%s（%s前後）" % ("・".join(xs), c56_money(t[1], lang))) if J else "%s, almost level (around ¥%gM)" % (", ".join(xs[:-1]) + " and " + xs[-1], t[1] / 100)
    hi_ = max(rev.values())
    xs = [a if J else AREA_EN[a] for a in AREAS[1:] if rev.get(a) == hi_]
    return ("%s（%s）" if J else "%s (%s)") % (("と" if J else " and ").join(xs), c56_money(hi_, lang))


def c56mini_lead(row, months_ja_en, lang, prev):
    """月ごとの1文（いちばん多い・少ない管区。同じ額は全部）。"""
    J = lang == "ja"
    rev = row["rev"]
    lo_ = min(rev.values())
    bots = [a for a in AREAS[1:] if rev[a] == lo_]
    lab = months_ja_en["label"] + (("（先月）" if J else " (last month)") if row["ym"] == prev else "")
    if J:
        return "%sは、いちばん多いのが%s、いちばん少ないのが%s（%s）でした。" % (lab, c56_top(rev, lang), "と".join(bots), c56_money(lo_, lang))
    return "%s: highest %s, lowest %s (%s)." % (lab, c56_top(rev, lang), " and ".join(AREA_EN[a] for a in bots), c56_money(lo_, lang))


def c56day_lead(row, lang, yest):
    """日ごとの1文（いちばん多い・少ない管区。同じ額は全部）。"""
    J = lang == "ja"
    rev = row["rev"]
    hi_, lo_ = max(rev.values()), min(rev.values())
    tops = [a for a in AREAS[1:] if rev[a] == hi_]
    bots = [a for a in AREAS[1:] if rev[a] == lo_]
    i_hi, i_lo = AREAS[1:].index(tops[0]), AREAS[1:].index(bots[0])
    amt = row["_amt"]
    if row["d"] == yest:
        lab = "昨日" if J else ("Yesterday (%s)" % row["_label"])
    else:
        lab = row["_label"]
    if J:
        return "%sは、いちばん多いのが%s（%s）、いちばん少ないのが%s（%s）でした。" % (lab, "と".join(tops), amt[i_hi], "と".join(bots), amt[i_lo])
    return "%s: highest %s (%s), lowest %s (%s)." % (lab, " and ".join(AREA_EN[a] for a in tops), amt[i_hi], " and ".join(AREA_EN[a] for a in bots), amt[i_lo])


# ---- 売上の頁への入口（2026-12-25 中島「目立たなくておせない」「過去の売上や計算の式、30分ごとの結果とか全部公開している。もっとみせて」） ----
# 帯＝その日・その管区の30分ごとの動きと稼ぎの実物。絵の寸法・色・棒の目盛りは /column-bess-earnings-day の帯（bandSvg・mscale）と同じにする。
# 昨日の分は頁に焼き（元は state/market_day/earn＝06:20 にできる。/research/bess-day は 06:52 なので焼きに間に合わない）、ほかの日は画面が /research/bess-day/<月>.json を読む。
BAND_KEYS = ["hokkaido", "tohoku", "tokyo", "chubu", "hokuriku", "kansai", "chugoku", "shikoku", "kyushu"]
BAND_PC = {"1": "#257de0", "2": "#f47230", "3": "#6a4ce2", "4": "#f2a600", "5": "#00b894"}
BAND_C, BAND_D, BAND_I, BAND_G = "#9AA0AE", "#4a4a4a", "#E9EDF3", "#7D8694"


def band_col(c):
    if c in BAND_PC:
        return BAND_PC[c]
    if c in "abcde":
        return BAND_PC["12345"["abcde".index(c)]]
    return {"C": BAND_C, "D": BAND_D}.get(c, BAND_I)


def band_fx(v):
    n = int(math.floor(v * 10 + 0.5))
    return "%d%s" % (n // 10, (".%d" % (n % 10)) if n % 10 else "")


def band_scale(mp, mn):
    s = 46.0 / mp
    return min(s, 18.0 / mn) if mn > 0 else s


def band_svg(codes, earn, sc):
    """1日の頁の bandSvg と同じ線（幅576・高さ96・上が48の色・下が48の稼ぎの棒）。"""
    cell = "h8v19h-8z"
    path = lambda ks: "M%s 3.5%s" % (band_fx(ks[0] * 12 + 2), cell) + "".join("m%s 0%s" % (band_fx((b - a) * 12), cell) for a, b in zip(ks, ks[1:]))
    o = ['<path class="g" d="%s"/>' % "".join("M%d 0v96" % (h * 24) for h in range(0, 25, 6))]
    seg, pat = {}, []
    for k, c in enumerate(codes):
        seg.setdefault(band_col(c), []).append(k)
        if c in "abcde":
            pat.append(k)
    o += ['<path class="c" color="%s" d="%s"/>' % (col, path(ks)) for col, ks in seg.items()]
    if pat:
        o.append('<path class="c p" d="%s"/>' % path(pat))
    o.append('<path class="z0" d="M0 76h576"/>')
    bars = {}
    for k, e in enumerate(earn):
        if e:
            hh = max(abs(e) * sc, 0.8)
            bars.setdefault(BAND_G if codes[k] == "-" else band_col(codes[k]), []).append("M%s 76V%s" % (band_fx(k * 12 + 6), band_fx(76 - hh if e > 0 else 76 + hh)))
    o += ['<path class="b" color="%s" d="%s"/>' % (col, "".join(ps)) for col, ps in bars.items()]
    return "".join(o)


def band_money(yen, lang):
    """日の額の字（地図の額＝make_map_part.py の day_money と同じ書き方）。"""
    v, neg = abs(yen), "−" if yen < 0 else ""
    return neg + ("¥{:,}k".format(int(math.floor(v / 1000.0 + 0.5))) if lang == "en" else "%.1f万円" % (int(math.floor(v / 1000.0 + 0.5)) / 10.0))


def band_data(day, amt, lang):
    """day（YYYY-MM-DD）の9管区の動きと稼ぎ。元が読めない・48個でない・地図の額と合わない時は None（帯を出さず、入口だけ残す）。"""
    try:
        src = json.load(open(os.path.join(C56_DAY_EARN, day[:7] + ".json"), encoding="utf-8"))["areas"]
        out = {"d": day, "c": [], "y": [], "m": [], "s": []}
        for i, a in enumerate(AREAS[1:]):
            r = src[a][day]
            if len(r["c"]) != 48 or len(r["y"]) != 48 or band_money(r["sales"], lang) != amt[i]:
                print("注: 30分ごとの帯の元が地図の額と合わない（%s %s）＝帯を出さない" % (day, a))
                return None
            ys = [y for q in src[a].values() for y in q["y"]]
            out["c"].append(r["c"])
            out["y"].append(r["y"])
            out["s"].append(r["sales"])
            out["m"].append([max(1, max(ys)), max(0, -min(ys))])       # 棒の目盛り＝その管区のその月の毎日で同じ（1日の頁と同じ）
        return out
    except (OSError, ValueError, KeyError, TypeError) as ex:
        print("注: 30分ごとの帯の元が読めない（%s）＝帯を出さない" % str(ex)[:120])
        return None


def c56_counts():
    """札に書く数を、出している物から数える（字で焼かない）。読めない数は 0＝札にその数を書かない。"""
    n = {"days": 0, "first": "", "eq": 0, "mk": 0}
    try:
        for f in sorted(os.listdir(C56_DAY_EARN)):
            if re.fullmatch(r"\d{4}-\d{2}\.json", f):
                ds = sorted(json.load(open(os.path.join(C56_DAY_EARN, f), encoding="utf-8"))["areas"][AREAS[1]])
                n["days"] += len(ds)
                n["first"] = n["first"] or (ds[0] if ds else "")
    except (OSError, ValueError, KeyError, TypeError):
        n["days"], n["first"] = 0, ""
    try:
        q = {int(x) for x in re.findall(r">\s*\((\d{1,2})\)\s*<", open(os.path.join(ROOT, "column-bess-earnings-skill.html"), encoding="utf-8").read())}
        n["eq"] = len(q) if q and q == set(range(1, len(q) + 1)) else 0
        m = re.search(r"<h1[^>]*>[^<]*?(\d+)つの市場", open(os.path.join(ROOT, "column-bess-earnings-markets.html"), encoding="utf-8").read())
        n["mk"] = int(m.group(1)) if m else 0
    except OSError:
        pass
    return n


def band_title(iso, area, top, lang, yest):
    y, mo, dd = int(iso[:4]), int(iso[5:7]), int(iso[8:])
    if lang == "ja":
        return "%s、%s%sの蓄電所は、30分ごとに何をして、いくら稼いだか" % (("昨日（%d月%d日）" if yest else "%d月%d日") % (mo, dd), "いちばん多かった" if top else "", area)
    return "%s: what a battery in %s%s did every 30 minutes, and what it earned" % (("Yesterday (%d %s)" if yest else "%d %s") % (dd, MON_EN3[mo - 1]), area, " (the top area)" if top else "")


MON_EN3 = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
BAND_T = {
    "ja": {"sum": "30分ごとの稼ぎを足すと{y}です。これに、容量市場（4年先の電気の供給力を買う市場）の1日ぶんを足し、動かすための電気代を引いた{s}が、上の地図の額です。", "calc": "公表データからの当社の計算で、実際の運用の記録ではありません。",
           "see": "この日をくわしく見る", "go": "{a}のこの日の、30分ごとの動きと稼ぎを見る", "hint": "上の管区の名前を押すと、その管区の1日に替わります",
           "lg": ("頼まれるのを待つ＝待機（待つだけでお金を受け取れます。色は待機の種類）", "電気を買ってためる", "ためた電気を売る", "電気をためながら、待機もする", "何もしない"),
           "bar": "色の下の棒＝その30分の稼ぎ（下向きは、電気を買うのに払ったお金）", "hr": "{h}時"},
    "en": {"sum": "The 30-minute earnings add up to {y}. Adding one day of the capacity market (which buys supply four years ahead) and subtracting the cost of power to run gives {s}, the amount on the map.", "calc": "Our calculation from published data, not a record of an actual plant.",
           "see": "See this day in full", "go": "See every 30 minutes of this day in {a}", "hint": "Choose an area above to change this strip",
           "lg": ("On standby (paid just to wait; colour = type of standby)", "Buying power to charge", "Selling stored power", "Charging while on standby", "Idle"),
           "bar": "Bars below = earnings in that half hour (downward = paid to buy power)", "hr": "{h}:00"}}


def band_html(b, i, top, lang, yest):
    """帯の箱。b＝band_data（None なら絵なしの入口だけ・画面の台本が読めた日だけ絵を足す）。"""
    T, J = BAND_T[lang], lang == "ja"
    nm = AREAS[1:][i] if J else AREA_EN[AREAS[1:][i]]
    sw = lambda st: '<i style="%s"></i>' % st
    lg = [sw("background:" + c) for c in BAND_PC.values()]
    items = ["".join(lg) + esc(T["lg"][0]), sw("background:" + BAND_C) + esc(T["lg"][1]), sw("background:" + BAND_D) + esc(T["lg"][2]),
             sw("background:repeating-linear-gradient(45deg,#257de0 0 3.6px,rgba(255,255,255,.85) 3.6px 6px)") + esc(T["lg"][3]), sw("background:%s;border:1px solid #C5CCD8" % BAND_I) + esc(T["lg"][4])]
    return "".join([
        '<div class="bd" id="fl-band"><p class="bh">%s</p>' % esc(band_title(b["d"], nm, top, lang, yest)),
        '<a class="bl" data-cta="flash-earn-band" data-cta-target="earn-day" href="%s-day?d=%s&amp;a=%s" aria-label="%s">' % (C56_PATH[lang], b["d"], BAND_KEYS[i], esc(T["go"].replace("{a}", nm))),
        '<span class="bp"><svg class="bs" viewBox="0 0 576 96" aria-hidden="true" focusable="false"><defs><pattern id="flb-st" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)"><rect width="2.4" height="6" fill="#FFFFFF" fill-opacity=".85"/></pattern></defs><g class="bg">%s</g></svg>' % band_svg(b["c"][i], b["y"][i], band_scale(*b["m"][i])),
        '<span class="bx" aria-hidden="true">%s</span></span>' % "".join("<i>%s</i>" % T["hr"].replace("{h}", str(h)) for h in range(0, 25, 6)),
        '<span class="br"><span class="ba">%s</span><b class="bv">%s</b><span class="bb">%s →</span></span></a>' % (esc(nm), esc(band_money(b["s"][i], lang)), esc(T["see"])),
        '<p class="bk">%s</p>' % "".join("<span>%s</span>" % x for x in items),
        '<p class="bn"><span>%s</span> <span class="bt">%s</span> <span>%s</span><span class="bi"> %s</span></p></div>' % (
            esc(T["bar"] + ("。" if J else ".")), esc(T["sum"].replace("{y}", band_money(sum(b["y"][i]), lang)).replace("{s}", band_money(b["s"][i], lang))), esc(T["calc"]), esc(T["hint"] + ("。" if J else ".")))])


def earn_cards(lang, n_months, day_q, last_yest, last):
    """「売上シミュレーション」への行き先4つの札と、市場ノート（市場の値段）との役割の違いを1回で言う1行（2026-12-27）。（4つ目は 2026-12-25 中島「実際の蓄電所との比べより、仕組みのほうがいい」で -markets）。数は c56_counts と地図の月の数（字で焼かない）。"""
    J, n, base = lang == "ja", c56_counts(), C56_PATH[lang]
    y0, m0 = (int(n["first"][:4]), int(n["first"][5:7])) if n["first"] else (0, 0)
    if J:
        span = ("%d年%d月から%sまで毎日・9つの管区ぜんぶ" % (y0, m0, "昨日" if last_yest else "%d月%d日" % (int(last[5:7]), int(last[8:])))) if y0 and last else "毎日・9つの管区ぜんぶ"
        cs = [("day", day_q, "1日の、30分ごとの動きと稼ぎ", "%d日ぶん" % n["days"] if n["days"] else "毎日ぶん", span),
              ("month", "", "試算する（月と市場を選ぶ）", "%dか月ぶん" % n_months, "9つの管区の売上と、送電の料金などを引いた後に手元に残る額"),
              ("skill", "", "売上を出した計算の式", "%dの式を全部" % n["eq"] if n["eq"] else "式を全部", "市場で売る値段の決め方から、元が取れる年数まで"),
              ("markets", "", "蓄電池が稼ぐ仕組み", "%dつの市場" % n["mk"] if n["mk"] else "図で説明", "どの市場で、何を売って、お金を受け取るか")]
        head, see = "売上シミュレーション（全部、無料・登録なし）", "見る →"
        role = "市場の値段は、この頁で。その値段で 2MW の蓄電所がいくら稼ぐかは、売上シミュレーションで。"
    else:
        span = ("Every day from %s %d to %s, all 9 areas" % (MON_EN3[m0 - 1], y0, "yesterday" if last_yest else "%d %s" % (int(last[8:]), MON_EN3[int(last[5:7]) - 1]))) if y0 and last else "Every day, all 9 areas"
        cs = [("day", day_q, "What it did and earned every 30 minutes", "%d days" % n["days"] if n["days"] else "Every day", span),
              ("month", "", "Try it: choose a month and the markets", "%d months" % n_months, "Revenue in all 9 areas, and what is left after charges"),
              ("skill", "", "The formulas behind the revenue", "All %d formulas" % n["eq"] if n["eq"] else "Every formula", "From how bids are priced to years to pay back"),
              ("markets", "", "How a battery earns money", "%d markets" % n["mk"] if n["mk"] else "In pictures", "What it sells in each market, and how it is paid")]
        head, see = "Revenue Simulator (all free, with no sign-up)", "View →"
        role = "Market prices: on this page. What a 2MW battery earns at those prices: the Revenue Simulator."
    return '<div class="go"><p class="gh">%s</p><p class="gr">%s</p><div class="gs">%s</div></div>' % (esc(head), esc(role), "".join(
        '<a data-cta="flash-earn-%s" data-cta-target="earn-%s" href="%s%s%s"><b>%s</b><strong>%s</strong><span>%s</span><em>%s</em></a>' % (
            k, k, base, "" if k == "month" else "-" + k, esc(q), esc(t_), esc(num), esc(s), esc(see)) for k, q, t_, num, s in cs))


# 画面の台本（地図の台本の中に入る。D・R・id・G は外の物）: 管区を選ぶ（一覧と地図）・日か管区が替われば帯と入口を替える。読めない日は絵を消して入口だけ残す
BAND_JS = r"""
var B=D.b,X=document.getElementById('fl-band'),ar=B?B.i:0,mc={},tk=0,LS=R.querySelectorAll('li[data-i]'),PG=R.querySelectorAll('svg .pg');
function pickA(k){if(k===ar)return;ar=k;bd();}
function bfx(v){var n=Math.floor(v*10+0.5);return Math.floor(n/10)+(n%10?'.'+(n%10):'');}
function bcol(c){var j='abcde'.indexOf(c);if(j>=0)c=String(j+1);return B.p[c]||B.p['-'];}
function bamt(y){var v=Math.floor(Math.abs(y)/1000+0.5),s=y<0?'−':'';return B.en?s+'¥'+String(v).replace(/\B(?=(\d{3})+$)/g,',')+'k':s+Math.floor(v/10)+'.'+(v%10)+'万円';}
function bsvg(c,y,m){var o='<path class="g" d="M0 0v96M144 0v96M288 0v96M432 0v96M576 0v96"/>',S={},Q=[],W=[],k,e,h,col,q=m[1]>0?Math.min(46/m[0],18/m[1]):46/m[0];
function pa(a){var s='M'+bfx(a[0]*12+2)+' 3.5h8v19h-8z',n;for(n=1;n!==a.length;n++)s+='m'+bfx((a[n]-a[n-1])*12)+' 0h8v19h-8z';return s;}
for(k=0;k!==48;k++){col=bcol(c.charAt(k));if(!S[col]){S[col]=[];Q.push(col);}S[col].push(k);if('abcde'.indexOf(c.charAt(k))>=0)W.push(k);}
for(k=0;k!==Q.length;k++)o+='<path class="c" color="'+Q[k]+'" d="'+pa(S[Q[k]])+'"/>';if(W.length)o+='<path class="c p" d="'+pa(W)+'"/>';o+='<path class="z0" d="M0 76h576"/>';S={};Q=[];
for(k=0;k!==48;k++){e=y[k];if(!e)continue;h=Math.max(Math.abs(e)*q,0.8);col=c.charAt(k)==='-'?B.g:bcol(c.charAt(k));if(!S[col]){S[col]='';Q.push(col);}S[col]+='M'+bfx(k*12+6)+' 76V'+bfx(e>0?76-h:76+h);}
for(k=0;k!==Q.length;k++)o+='<path class="b" color="'+Q[k]+'" d="'+S[Q[k]]+'"/>';return o;}
function bput(c,y,m,s){var t=0,k;if(!c||c.length!==48||!y||y.length!==48||bamt(s)!==D.d[id].a[ar])return bno();for(k=0;k!==48;k++)t+=y[k];
X.querySelector('.bg').innerHTML=bsvg(c,y,m);X.querySelector('.bt').textContent=B.t.sum.replace('{y}',bamt(t)).replace('{s}',bamt(s));X.className='bd';}
function bno(){X.className='bd no';}
function bmon(ym){if(!mc[ym])mc[ym]=fetch('/research/bess-day/'+ym+'.json').then(function(r){if(!r.ok)throw 0;return r.json();});mc[ym].catch(function(){delete mc[ym];});return mc[ym];}
function bd(){var k,x=D.d[id],q,n,my=++tk,a,g;if(!B||!X)return;
for(k=0;k!==LS.length;k++)LS[k].setAttribute('aria-pressed',k===ar?'true':'false');
a='-day?d='+x.d+'&a='+B.k[ar];q=X.querySelector('.bl');q.setAttribute('href',B.u+a);q.setAttribute('aria-label',B.t.go.replace('{a}',B.n[ar]));g=R.querySelector('.gs a');if(g)g.setAttribute('href',B.u+a);
X.querySelector('.bh').textContent=x.b[x.t.indexOf(ar)>=0?0:1].replace('{a}',B.n[ar]);X.querySelector('.ba').textContent=B.n[ar];X.querySelector('.bv').textContent=x.a[ar];
if(x.d===B.d)return bput(B.c[ar],B.y[ar],B.m[ar],B.s[ar]);
X.className='bd wt';if(!window.fetch||!window.Promise)return bno();
n=ar;bmon(x.d.slice(0,7)).then(function(M){var mp=1,mn=0,r=null,j,i,e;if(my!==tk)return;
for(j=0;j!==M.days.length;j++){if(M.days[j].d===x.d)r=M.days[j].a[n];if(M.days[j].a[n])for(i=0;i!==48;i++){e=M.days[j].a[n][1][i];if(e>mp)mp=e;if(-e>mn)mn=-e;}}
if(r)bput(r[0],r[1],[mp,mn],r[2]);else bno();}).catch(function(){if(my===tk)bno();});}
if(B){[].forEach.call(LS,function(l){var k=+l.getAttribute('data-i');l.setAttribute('role','button');l.setAttribute('tabindex','0');l.addEventListener('click',function(){pickA(k);});
l.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();pickA(k);}});});
[].forEach.call(PG,function(l){l.addEventListener('click',function(){pickA(+l.getAttribute('data-i'));});});R.className+=' ap';}
"""


def c56mini_html(m, lang, prev, foot):
    """頁の頭の小さな地図（2026-12-15 中島「日本地図の（先月）をTOPにここにも月の切り替えボタン入れて」「この日本地図のは小さくするかな？」）。
    左に小さな地図（色だけ）、右に9管区の額、上に ◀ 月 ▶。JS が無い時は最新の月だけ（ボタンは出さない）。数は make_map_part.py の meta.json（出せるデータ.json と同じかを c56map_read が確かめた物）。
    2026-12-18 中島「先月いくら売り上げたかだけじゃなく、昨日の売上を出して」: 「1日｜1か月」の切り替えを足し、初めは「1日」の昨日（日ごとの売上＝
    bin/market_day_earnings.py・c56days_ok が元と照らした物）。1日は ◀ 日 ▶ で前の月の1日まで戻れる。日ごとの数が使えない日は前の形（1か月だけ）。"""
    J = lang == "ja"
    months = m["months"]
    texts = m["months_text"][lang]
    last = len(months) - 1
    rows = []
    for k, (row, tt) in enumerate(zip(months, texts)):
        rows.append({"l": tt["label"] + ((("（先月）" if J else " (last month)")) if row["ym"] == prev else ""),
                     "a": tt["amt"], "f": [row["fill"][a] for a in AREAS[1:]], "lo": tt["lo"], "hi": tt["hi"], "h": c56mini_lead(row, tt, lang, prev)})
    yest = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    drows = []
    if m.get("days_ok"):
        for row, tt in zip(m["days"], m["days_text"][lang]):
            r2 = dict(row, _amt=tt["amt"], _label=tt["label"])
            drows.append({"d": row["d"], "l": tt["label"] + ((("・昨日" if J else " · yesterday")) if row["d"] == yest else ""),
                          "a": tt["amt"], "f": [row["fill"][a] for a in AREAS[1:]], "lo": tt["lo"], "hi": tt["hi"], "h": c56day_lead(r2, lang, yest),
                          "t": [i for i, a in enumerate(AREAS[1:]) if row["rev"][a] == max(row["rev"].values())], "b": [band_title(row["d"], "{a}", top, lang, row["d"] == yest) for top in (True, False)]})
    mode = "d" if drows else "m"
    cur = drows[-1] if drows else rows[last]
    svg = m["mini"][lang]
    svg = re.sub(r'aria-label="[^"]*"', 'aria-label="%s"' % esc("管区ごとの売上を、色の濃さで示した日本地図（額は横の一覧）" if J else
                                                                   "Map of Japan shaded by each area's revenue (amounts in the list beside it)"), svg, count=1)
    opts_m = "".join('<option value="%d"%s>%s</option>' % (k, " selected" if k == last else "", esc(r["l"])) for k, r in enumerate(rows))
    opts_d = "".join('<option value="%d"%s>%s</option>' % (k, " selected" if k == len(drows) - 1 else "", esc(r["l"])) for k, r in enumerate(drows))
    names = [(a if J else AREA_EN[a]) for a in AREAS[1:]]
    lis = "".join('<li data-i="%d"><i style="background:%s"></i><b>%s</b><span>%s</span></li>' % (i, cur["f"][i], esc(names[i]), esc(cur["a"][i])) for i in range(9))
    if drows:
        h = "2MW の蓄電所1基は、管区でいくら売り上げたか（1日・1か月）" if J else "How much one 2MW battery takes in, by area (per day and per month)"
    else:
        h = "2MW の蓄電所1基は、管区で1か月にいくら売り上げたか" if J else "How much one 2MW battery takes in per month, by area"
    # 頭の1行は短く（縦の狭い画面で、下の帯まで見えるように）。長い前提は「数の出し方と出典」へ
    sub_m = sub_d = ("2MW・8MWh の蓄電所1基を、3つの市場の全部に出した場合・公表データからの当社の計算・料金を引く前・税抜" if J else
                     "One 2 MW / 8 MWh battery selling into all three markets · our calculation from published data · before charges, excl. tax")
    sub_long = ("2MW は家庭およそ600軒ぶんの電気の大きさ、8MWh はためられる電気の量です。3つの市場は、需給調整市場・卸電力市場・容量市場です。" if J else
                "2 MW is about the power used by 600 homes; 8 MWh is the energy it can store. The three markets are balancing, wholesale and capacity.")
    names = [(a if J else AREA_EN[a]) for a in AREAS[1:]]
    band = band_data(drows[-1]["d"], drows[-1]["a"], lang) if drows else None
    i0 = drows[-1]["t"][0] if drows else 0
    pack = {"m": rows, "d": drows, "sm": sub_m, "sd": sub_d}
    if band:
        pack["b"] = dict(band, i=i0, k=BAND_KEYS, n=names, u=C56_PATH[lang], g=BAND_G, p=dict(BAND_PC, **{"C": BAND_C, "D": BAND_D, "-": BAND_I}),
                         t={k: BAND_T[lang][k] for k in ("sum", "go")}, en=0 if J else 1)
    data = json.dumps(pack, ensure_ascii=False, separators=(",", ":"))
    assert "</" not in data
    js = ("(function(){var R=document.getElementById('fl-c56m');if(!R||!R.querySelector)return;var D=%s,mo='%s',im=D.m.length-1,id=D.d.length-1,"
          "G={m:R.querySelector('.g[data-g=\"m\"]'),d:R.querySelector('.g[data-g=\"d\"]')},T=R.querySelectorAll('.tb button');"
          "if(!G.m)return;"
          "function draw(){var L=mo==='d'?D.d:D.m,i=mo==='d'?id:im,m=L[i],g=G[mo],k,j,ps=R.querySelectorAll('svg .pg'),li=R.querySelectorAll('li[data-i]');"
          "for(k=0;k!==ps.length;k++){ps[k].setAttribute('fill',m.f[+ps[k].getAttribute('data-i')]);}"
          "for(k=0;k!==li.length;k++){j=+li[k].getAttribute('data-i');li[k].querySelector('i').style.background=m.f[j];li[k].querySelector('span').textContent=m.a[j];}"
          "R.querySelector('.ld').textContent=m.h;R.querySelector('.lo').textContent=m.lo;R.querySelector('.hi').textContent=m.hi;R.querySelector('.sb').textContent=mo==='d'?D.sd:D.sm;"
          "for(k=0;k!==T.length;k++){T[k].setAttribute('aria-selected',T[k].getAttribute('data-t')===mo?'true':'false');}"
          "G.m.hidden=mo!=='m';if(G.d)G.d.hidden=mo!=='d';"
          "g.querySelector('select').value=String(i);g.querySelector('button[data-d=\"-1\"]').disabled=i===0;g.querySelector('button[data-d=\"1\"]').disabled=i===L.length-1;/*BAND1*/}"
          "function wire(k){var g=G[k];if(!g)return;var sel=g.querySelector('select');"
          "sel.addEventListener('change',function(){if(k==='d'){id=+sel.value;}else{im=+sel.value;}draw();});"
          "g.querySelector('button[data-d=\"-1\"]').addEventListener('click',function(){if(k==='d'){if(id>0)id--;}else{if(im>0)im--;}draw();});"
          "g.querySelector('button[data-d=\"1\"]').addEventListener('click',function(){var n=(k==='d'?D.d:D.m).length-1;if(k==='d'){if(id<n)id++;}else{if(im<n)im++;}draw();});}"
          "wire('m');wire('d');for(var t=0;t!==T.length;t++){T[t].addEventListener('click',function(){mo=this.getAttribute('data-t');draw();});}"
          "R.className+=' on';/*BAND2*/draw();})();") % (data, mode)
    js = js.replace("/*BAND1*/", "bd();" if band else "").replace("/*BAND2*/", BAND_JS.strip() if band else "")
    nav = lambda key, opts, lab, pv, nx: ('<span class="g" data-g="%s"%s><button type="button" data-d="-1" aria-label="%s">◀</button><select aria-label="%s">%s</select>'
                                          '<button type="button" data-d="1" aria-label="%s">▶</button></span>') % (
        key, "" if key == mode else " hidden", esc(pv), esc(lab), opts, esc(nx))
    ctrl = []
    if drows:
        ctrl.append('<span class="tb" role="group" aria-label="%s"><button type="button" data-t="d" aria-selected="%s">%s</button><button type="button" data-t="m" aria-selected="%s">%s</button></span>' % (
            esc("1日か1か月か" if J else "Per day or per month"), "true" if mode == "d" else "false", esc("1日" if J else "Per day"),
            "true" if mode == "m" else "false", esc("1か月" if J else "Per month")))
        ctrl.append(nav("d", opts_d, "日" if J else "Day", "前の日" if J else "Previous day", "次の日" if J else "Next day"))
    ctrl.append(nav("m", opts_m, "月" if J else "Month", "前の月" if J else "Previous month", "次の月" if J else "Next month"))
    ky = []                                             # 色の見方と前提は、選ぶ所の箱の外（地図のすぐ上）
    ky.append('<span class="lg">%s <span class="bar" aria-hidden="true"></span> <span class="lo">%s</span>〜<span class="hi">%s</span></span>' % (
        esc("色が濃いほど多い" if J else "Darker = more"), esc(cur["lo"]), esc(cur["hi"])))
    ky.append('<span class="sb">%s</span>' % esc(sub_d if mode == "d" else sub_m))
    day_q = ("?d=%s&a=%s" % (drows[-1]["d"], BAND_KEYS[i0])) if drows else ""
    go = earn_cards(lang, len(months), day_q, bool(drows) and drows[-1]["d"] == yest, drows[-1]["d"] if drows else "")
    day_note = ""
    if drows:
        day_note = (" 1日の売上＝その日の30分ごとの稼ぎの合計から、一次調整力で動かすための電気代を引き、容量市場の月の額を日数で割って足した額です。月の日を全部足すと1か月の売上になります。" if J else
                    " Revenue per day = the 48 half-hour earnings of that day, minus the power bought to run Primary Reserve, plus the monthly capacity-market amount divided by the days in the month. Adding up all the days of a month gives the monthly revenue.")
    return "\n".join([
        '<h3 id="c56map">%s</h3>' % esc(h),
        '<div class="fl-c56m" id="fl-c56m">',
        '<div class="mc" role="group" aria-label="%s"><p class="mh"><b>%s</b><span>%s</span></p>%s</div>' % (
            esc("選ぶ" if J else "Choose"), esc(("日と月を選ぶ" if drows else "月を選ぶ") if J else ("Choose a day or a month" if drows else "Choose a month")),
            esc("押すと、下の地図と額がその場で替わります" if J else "Tap to change the map and amounts below"), "".join(ctrl)),
        '<div class="ky">%s</div>' % "".join(ky),
        '<div class="mp">%s</div>' % svg,
        '<div class="sd"><p class="ml">%s</p><ul>%s</ul></div>' % (esc(cur["l"]), lis),
        '<p class="ld">%s</p>' % esc(cur["h"]),
        band_html(band, i0, True, lang, drows[-1]["d"] == yest) if band else "",
        go,
        '</div>',
        '<details class="fl-c56d"><summary>%s</summary><p>%s</p></details>' % (esc("数の出し方と出典" if J else "How the numbers are made, and sources"), esc((sub_long + ("" if J else " ") + foot + day_note).strip())),
        '<script>//<![CDATA[\n%s\n//]]></script>' % js])


EZ_CSS = """
#flhero.hero{padding-top:12px!important;padding-bottom:12px!important;min-height:0!important}
#flhero .container{display:flex;flex-wrap:wrap;align-items:center;gap:4px 16px}
#flhero .section-label{display:none!important}
#flhero h1{margin:0!important;font-size:1.5rem!important;line-height:1.35!important}
#flhero .fl-upd{margin:0!important}
#flhero .fl-upd b{font-size:1rem!important}
@media (max-width:1099px){#flhero.hero::before{content:none!important;display:none!important}}
#easy.fl-easy{padding-top:12px!important}
#easy .md-h{margin-top:6px!important}
#easy,#more,#today,#outlook,#national,#jepx,#columns,#asof{scroll-margin-top:96px}
.fl-easy .md-h{margin-bottom:6px}
.fl-ez-ctl{margin:14px 0 8px}
/* 操作盤（sim-panel）の中の選ぶ所: つながった切り替え（広い画面）／枚の札（狭い画面） */
.fl-pn{margin:6px 0 12px}
html:has(.rp-fig) section.md .rp-body > .fl-pn{max-width:none!important}
.fl-js .fl-pn{display:block}
.fl-ez-ctl .fl-pn{margin:0}
.fl-pn .sim-panel-b{display:flex;flex-flow:column;align-items:stretch;gap:11px}
.fl-pn .sim-lb{margin:0 0 5px}
.fl-pn :is(.fl-ez-row,.fl-pc,.fl-pick){display:flex;margin:0;gap:0;border-radius:12px;box-shadow:0 3px 0 rgba(29,78,216,.16)}
.fl-pn :is(.fl-ez-row,.fl-pc,.fl-pick) button{position:relative;flex:1 1 auto;display:flex;flex-direction:column;align-items:center;justify-content:center;min-width:0;min-height:46px;margin:0 0 0 -2px;padding:5px 9px;border:2px solid #7EA2EE;border-radius:0;background:#fff;color:#1D4ED8;font:800 .92rem/1.3 var(--m-cjk);text-align:center;cursor:pointer;transition:background-color .15s}
.fl-pn :is(.fl-ez-row,.fl-pc,.fl-pick) button:first-child{margin-left:0;border-radius:12px 0 0 12px}
.fl-pn :is(.fl-ez-row,.fl-pc,.fl-pick) button:last-child{border-radius:0 12px 12px 0}
.fl-pn button small{display:block;font-size:.72rem;line-height:1.35;font-weight:600;color:#4A5568}
.fl-pn button:hover{background:#EAF1FF!important}
.fl-pn button[aria-pressed="true"]{z-index:1;background:#1D4ED8!important;border-color:#1D4ED8!important;color:#fff!important}
.fl-pn button[aria-pressed="true"] small{color:#DCE7FD}
.fl-pn button[aria-pressed="true"]:not(:has(span))::before,.fl-pn button[aria-pressed="true"] span::before{content:"✓ "}
.fl-pn button[aria-pressed="true"]:not(:has(span)){flex-direction:row;gap:.3em}
.fl-pn button:focus-visible{z-index:2;outline:3px solid #C2560A;outline-offset:2px}
.fl-ez-mk{max-width:460px}
@media (max-width:820px){.fl-pn :is(.fl-ez-code,.fl-pc,.fl-pick,.fl-ez-area){display:grid;gap:6px;box-shadow:none}.fl-pn :is(.fl-ez-code,.fl-pc){grid-template-columns:repeat(3,minmax(0,1fr))}.fl-pn :is(.fl-pick,.fl-ez-area){grid-template-columns:repeat(5,minmax(0,1fr))}.fl-pn :is(.fl-ez-code,.fl-pc,.fl-pick,.fl-ez-area) button{margin:0!important;padding:3px 2px;border-radius:10px!important;box-shadow:0 3px 0 rgba(29,78,216,.16);font-size:.86rem}.fl-pn :is(.fl-pick,.fl-ez-area) button::before{content:none!important}:lang(en) .fl-pn :is(.fl-pick,.fl-ez-area){grid-template-columns:repeat(4,minmax(0,1fr))}.fl-pn .sim-panel-b{gap:8px}.fl-pn .sim-lb{margin-bottom:3px}.fl-ez-mk{max-width:none}}
@media (max-width:600px){:lang(en) .fl-pn button{font-size:.78rem!important}}
.fl-ez-hint{font-size:.85rem;color:var(--text-2);margin:0 0 6px;line-height:1.6}
.fl-easy ul.fl-ez-kinds,.rp-body ul.fl-ez-kinds{list-style:none;margin:6px 4px 0;padding:0;font-size:.82rem;color:var(--text-2);line-height:1.55;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:1px 18px}
.fl-ez-kinds li{margin:0;padding:0}
.fl-ez-kinds b{color:var(--navy)}
.fl-ez-unit{font-size:.8rem;color:var(--text-2);margin:2px 0 6px;line-height:1.5}
.fl-ez-sel{font-size:1.05rem;font-weight:800;color:var(--navy);margin:10px 0 2px}
.fl-ez-tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:6px 0 4px}
@media (max-width:760px){.fl-ez-tiles{grid-template-columns:repeat(2,minmax(0,1fr))}}
.fl-ez-tile{background:#fff;border:1px solid var(--border);border-top:4px solid var(--navy);border-radius:12px;padding:10px 12px}
.fl-ez-tile.f{border-top-style:dashed}
.fl-ez-tile .k{font-size:.8rem;font-weight:700;color:var(--text-2);line-height:1.45}
.fl-ez-tile .b{display:inline-block;font-size:.68rem;font-weight:800;border-radius:4px;padding:0 5px;margin-left:5px;vertical-align:1px;background:#EEF0F4;color:#3B4556}
.fl-ez-tile.f .b{background:#fff;color:#3B4556;box-shadow:inset 0 0 0 1px #9AA3B5}
.fl-ez-tile .v{font-size:clamp(1.25rem,3.6vw,1.6rem);font-weight:800;color:var(--navy);font-variant-numeric:tabular-nums;line-height:1.3;margin-top:3px}
.fl-ez-tile .v small{font-size:.78rem;font-weight:700}
.fl-ez-tile .s{font-size:.78rem;color:var(--text-2);line-height:1.5;margin-top:2px}
.fl-ez-diff{font-size:.95rem;font-weight:700;color:var(--navy);margin:2px 0 6px;line-height:1.7}
.fl-ez-chart svg{display:block;width:100%;height:auto;background:#fff;border:1px solid var(--border);border-radius:10px}
.fl-ez-chart [data-area]{cursor:pointer}
.fl-ez-lg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:.78rem;color:var(--text-2);margin:6px 0 2px;line-height:1.6}
.fl-ez-lg i{display:inline-block;vertical-align:middle;margin-right:5px}
.fl-ez-mv,.fl-ez-ah{list-style:none;margin:4px 0 8px;padding:0}
.fl-ez-mv li,.fl-ez-ah li{margin:0;padding:7px 0;border-top:1px solid #EEF0F4;font-size:.92rem;line-height:1.65;background:none}
.fl-ez-mv li:first-child,.fl-ez-ah li:first-child{border-top:0}
.fl-ez-mv b{color:var(--navy)}
.fl-ez-mv .up{color:#15803D;font-weight:800}
.fl-ez-mv .dn{color:#DC2626;font-weight:800}
.fl-ez-ah .d{display:inline-block;min-width:9.5em;font-weight:800;color:var(--navy)}
.fl-ez-ah .e{display:block;font-size:.84rem;color:var(--text-2)}
.fl-ez-mv li.m,.fl-ez-ah li.m{font-size:.86rem;font-weight:700}
.fl-c56{margin:6px 0 4px;background:#F5F8FC;border:1px solid var(--border);border-radius:12px;padding:10px}
.fl-c56 svg{display:block;width:100%;height:auto;background:#fff;border-radius:8px}
.fl-c56 svg text{font-family:'Noto Sans JP','Hiragino Sans',sans-serif}
.fl-c56 .n{display:none}
.fl-c56 .n svg{max-width:400px;margin:0 auto}
.fl-c56 figcaption{font-size:.78rem;color:var(--text-2);line-height:1.65;margin:8px 2px 0}
@media (max-width:600px){.fl-c56 .w{display:none}.fl-c56 .n{display:block}.fl-c56{padding:6px}}
.fl-c56m{display:grid;grid-template-columns:132px minmax(0,1fr);grid-template-areas:"mc mc" "ky ky" "mp sd" "mp ld" "bd bd" "go go";grid-template-rows:auto auto auto 1fr auto auto;gap:4px 18px;align-items:start;background:#F5F8FC;border:1px solid var(--border);border-radius:12px;padding:10px 14px;margin:4px 0 4px}
.fl-c56m .mc{grid-area:mc;display:none;flex-wrap:wrap;gap:9px 14px;align-items:center;margin:0 0 4px;padding:0 12px 12px;border:2px solid #1F2A48;border-radius:14px;background:#fff;box-shadow:0 6px 18px rgba(31,42,72,.11);overflow:hidden}
.fl-c56m.on .mc{display:flex}
.fl-c56m .mh{flex:1 0 100%;display:flex;flex-wrap:wrap;align-items:center;gap:0 12px;box-sizing:content-box;margin:0 -12px;padding:6px 12px;background:#1F2A48;color:#fff;line-height:1.5}
.fl-c56m .mh b{font-size:.95rem;font-weight:800;color:#fff}
.fl-c56m .mh b::before{content:"";display:inline-block;width:13px;height:13px;margin-right:8px;border-radius:50%;border:3px solid #7FB0FF;box-sizing:border-box;background:#fff;vertical-align:-1px}
.fl-c56m .mh span{font-size:.82rem;color:#DCE7FD}
.fl-c56m .mc button{min-height:48px;margin:0;padding:0 12px;border:2px solid #7EA2EE;background:#fff;color:#1D4ED8;font:800 1rem/1.2 var(--m-cjk);cursor:pointer;transition:background-color .15s}
.fl-c56m .mc button:hover{background:#EAF1FF}
.fl-c56m .mc button:disabled{background:#F1F4F9;border-color:#D3DAE6;color:#94A0B3;cursor:default}
.fl-c56m .mc .tb{display:flex;flex:0 1 auto;border-radius:12px;box-shadow:0 3px 0 rgba(29,78,216,.16)}
.fl-c56m .mc .tb button{flex:1 1 auto;min-width:96px;border-radius:12px 0 0 12px}
.fl-c56m .mc .tb button+button{margin-left:-2px;border-radius:0 12px 12px 0}
.fl-c56m .mc .tb button[aria-selected="true"]{background:#1D4ED8;border-color:#1D4ED8;color:#fff}
.fl-c56m .mc .tb button[aria-selected="true"]::before{content:"✓ "}
.fl-c56m .mc .g{display:flex;flex:0 1 380px;min-width:0;align-items:stretch;border-radius:12px;box-shadow:0 3px 0 rgba(29,78,216,.16)}
.fl-c56m .mc .g[hidden],.fl-c56m .go a[hidden]{display:none}
.fl-c56m .mc .g button{flex:0 0 52px;padding:0;border-radius:12px 0 0 12px}
.fl-c56m .mc .g button:last-child{border-radius:0 12px 12px 0}
.fl-c56m .mc .g button:hover:not(:disabled){background:#1D4ED8;border-color:#1D4ED8;color:#fff}
.fl-c56m .mc select{appearance:none;-webkit-appearance:none;flex:1 1 0;width:0;min-width:0;min-height:48px;margin:0 -2px;padding:0 26px 0 8px;border:2px solid #7EA2EE!important;border-radius:0!important;color:#1F2A48;font:800 1rem/1.2 var(--m-cjk);text-align:center;text-align-last:center;cursor:pointer;background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='9'%3E%3Cpath d='M1 1l6 6 6-6' fill='none' stroke='%231D4ED8' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") no-repeat right 9px center!important}
@media (min-width:601px){:lang(en) .fl-c56m .mc select{font-size:.94rem;letter-spacing:-.01em}}
.fl-c56m .mc select:hover{background-color:#EAF1FF!important}
.fl-c56m .mc button:focus-visible,.fl-c56m .mc select:focus-visible{position:relative;z-index:2;outline:3px solid #C2560A;outline-offset:-3px}
.fl-c56m .ky{grid-area:ky;display:flex;flex-wrap:wrap;align-items:center;gap:2px 16px;margin:0 0 4px}
.fl-c56m .ky .sb{font-size:.78rem;color:var(--text-2);line-height:1.5}
.fl-c56m .mp{grid-area:mp}
.fl-c56m .sd{grid-area:sd}
.fl-c56m .mp svg{display:block;width:100%;height:auto}
.fl-c56m .mp svg text{font-family:'Noto Sans JP','Hiragino Sans',sans-serif}
.fl-c56m .mp svg .pg{transition:fill .3s ease}
@media(prefers-reduced-motion:reduce){.fl-c56m .mp svg .pg{transition:none}}
.fl-c56m .ml{margin:0 0 4px;font-weight:800;color:var(--navy)}
.fl-c56m.on .ml{display:none}
.fl-c56m ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px 9px}
.fl-c56m li{display:flex;align-items:center;gap:6px;margin:0;padding:5px 11px;min-height:44px;box-sizing:border-box;border:1px solid #D5DEEE;border-radius:11px;background:#fff;font-size:.92rem;line-height:1.3}
.fl-c56m li i{width:12px;height:12px;border-radius:2px;border:1px solid #9AA4B2;flex:none}
.fl-c56m li b{font-weight:800;color:var(--text)}
.fl-c56m li span{margin-left:auto;font-weight:800;color:var(--navy);font-variant-numeric:tabular-nums;white-space:nowrap}
.fl-c56m .lg{display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px;margin:0;font-size:.78rem;color:var(--text-2)}
.fl-c56m .lg .bar{display:inline-block;width:80px;height:9px;border-radius:3px;border:1px solid #9AA4B2;background:linear-gradient(90deg,#F9E3F0,#B0247E)}
.fl-c56m .ld{grid-area:ld;margin:6px 0 0;font-size:.9rem;font-weight:700;color:var(--text);line-height:1.6}
.fl-c56m .bd{grid-area:bd;min-width:0;margin:0;padding:5px 0 0;border-top:1px solid #C9D6EC}
.fl-c56m .bh{margin:0 0 4px;font-size:1rem;font-weight:800;color:var(--navy);line-height:1.45}
.fl-c56m .bl{display:grid;grid-template-columns:minmax(0,1fr) 190px;gap:0 18px;align-items:center;padding:8px 12px 6px;border:2px solid #1D4ED8;border-radius:12px;background:#fff;color:var(--navy)!important;text-decoration:none!important}
.fl-c56m .bl:hover{background:#EAF0FE}
.fl-c56m .bl:hover .bb{background:#1E3FAE}
.fl-c56m .bp{display:block;min-width:0}
.fl-c56m .bs{display:block;width:100%;height:auto}
.fl-c56m .bs .g{fill:none;stroke:#E6E9EF;stroke-width:1px}
.fl-c56m .bs .c{fill:currentColor;stroke:currentColor;stroke-width:3px;stroke-linejoin:round}
.fl-c56m .bs .p{fill:url(#flb-st);stroke:url(#flb-st)}
.fl-c56m .bs .z0{fill:none;stroke:#7D8694;stroke-width:.8px}
.fl-c56m .bs .b{fill:none;stroke:currentColor;stroke-width:7.7px}
.fl-c56m .bx{display:flex;justify-content:space-between;font-size:.74rem;font-weight:600;color:#4A5568;line-height:1.3}
.fl-c56m .bx i{font-style:normal}
.fl-c56m .br{display:grid;justify-items:center;text-align:center;line-height:1.3}
.fl-c56m .ba{font-size:.9rem;font-weight:700}
.fl-c56m .bv{font-size:1.5rem;font-weight:800;font-variant-numeric:tabular-nums}
.fl-c56m .bb{margin-top:5px;padding:9px 12px;border-radius:9px;background:#1D4ED8;color:#fff;font-size:.86rem;font-weight:800;white-space:nowrap}
.fl-c56m .bd.wt .bp{visibility:hidden}
.fl-c56m .bd.no .bp,.fl-c56m .bd.no .bk,.fl-c56m .bd.no .bn,.fl-c56m .bd.wt .bt{display:none}
.fl-c56m .bd.no .bl{grid-template-columns:minmax(0,1fr)}
.fl-c56m .bk{display:flex;flex-wrap:wrap;gap:3px 14px;font-weight:500;margin:7px 0 0;font-size:.78rem;color:#3B4556;line-height:1.5}
.fl-c56m .bk span{display:inline-flex;align-items:center}
.fl-c56m .bk i{flex:none;width:12px;height:12px;border-radius:2px;margin-right:2px}
.fl-c56m .bk i:last-of-type{margin-right:6px}
.fl-c56m .bn{font-weight:500;margin:3px 0 0;font-size:.78rem;color:#4A5568;line-height:1.6}
.fl-c56m .bi{display:none}
.fl-c56m.ap .bi{display:inline}
.fl-c56m.ap li{cursor:pointer;border:2px solid #7EA2EE;box-shadow:0 3px 0 rgba(29,78,216,.16)}
.fl-c56m.ap li b{color:#1D4ED8}
.fl-c56m.ap li:hover{background:#EAF1FF}
.fl-c56m.ap li[aria-pressed="true"]{background:#1D4ED8;border-color:#1D4ED8}
.fl-c56m.ap li[aria-pressed="true"] :is(b,span){color:#fff}
.fl-c56m.ap li[aria-pressed="true"] b::before{content:"✓ "}
.fl-c56m.ap li[aria-pressed="true"] i{border-color:#fff}
.fl-c56m.ap li:focus-visible{outline:3px solid #C2560A;outline-offset:-2px}
.fl-c56m.ap svg .pg{cursor:pointer}
.fl-c56m .go{grid-area:go;margin:10px 0 2px;min-width:0}
.fl-c56m .gh{margin:0 0 2px;font-size:1.08rem;font-weight:800;color:var(--navy);line-height:1.45}
.fl-c56m .gr{margin:0 0 8px;font-size:.92rem;line-height:1.6;color:var(--navy)}
.fl-c56m .gs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.fl-c56m .gs a{display:flex;flex-direction:column;gap:3px;padding:12px;border:2px solid #1D4ED8;border-radius:12px;background:#fff;color:var(--navy)!important;text-decoration:none!important;line-height:1.4}
.fl-c56m .gs a:hover{background:#EAF0FE}
.fl-c56m .gs b{font-size:.92rem;font-weight:800}
.fl-c56m .gs strong{font-size:1.24rem;font-weight:800;color:#1D4ED8;line-height:1.35}
.fl-c56m .gs span{font-size:.8rem;color:#3B4556;line-height:1.5}
.fl-c56m .gs em{margin-top:auto;padding:7px 0;border-radius:8px;background:#1D4ED8;color:#fff;font-size:.88rem;font-weight:800;font-style:normal;text-align:center}
.fl-c56m .gs a:hover em{background:#1E3FAE}
.fl-c56m .bl:focus-visible,.fl-c56m .go a:focus-visible{outline:3px solid #C2560A;outline-offset:2px}
.fl-c56d{margin:0 0 10px}
:is(.fl-c56d,.fl-wd,.fl-wu,.fl-nd,.fl-ad)>summary{position:relative;display:block;min-height:48px;box-sizing:border-box;margin:0;padding:11px 104px 10px 14px;border:2px solid #7EA2EE;border-radius:12px;background:#fff;color:#1D4ED8;font-size:.92rem;font-weight:800;line-height:1.55;cursor:pointer;list-style:none;box-shadow:0 3px 0 rgba(29,78,216,.16)}
:is(.fl-c56d,.fl-wd,.fl-wu,.fl-nd,.fl-ad)>summary::-webkit-details-marker{display:none}
:is(.fl-c56d,.fl-wd,.fl-wu,.fl-nd,.fl-ad)>summary::after{content:"＋ 開く";position:absolute;right:9px;top:50%;transform:translateY(-50%);padding:4px 10px;border-radius:9px;background:#1D4ED8;color:#fff;font-size:.8rem;font-weight:800;line-height:1.5;white-space:nowrap}
:is(.fl-c56d,.fl-wd,.fl-wu,.fl-nd,.fl-ad)[open]>summary::after{content:"− 閉じる"}
:lang(en) :is(.fl-c56d,.fl-wd,.fl-wu,.fl-nd,.fl-ad)>summary::after{content:"+ Open"}
:lang(en) :is(.fl-c56d,.fl-wd,.fl-wu,.fl-nd,.fl-ad)[open]>summary::after{content:"− Close"}
:is(.fl-c56d,.fl-wd,.fl-wu,.fl-nd,.fl-ad)>summary:hover,:is(.fl-c56d,.fl-wd,.fl-wu,.fl-nd,.fl-ad)[open]>summary{background:#EAF1FF}
:is(.fl-c56d,.fl-wd,.fl-wu,.fl-nd,.fl-ad)>summary:focus-visible{outline:3px solid #C2560A;outline-offset:2px}
.fl-c56d p{font-size:.78rem;color:var(--text-2);line-height:1.65;margin:4px 2px 0}
@media (max-width:600px){.fl-c56m{grid-template-columns:40% minmax(0,1fr);grid-template-areas:"mc mc" "ky ky" "mp ld" "sd sd" "bd bd" "go go";grid-template-rows:auto;gap:4px 10px;padding:8px 8px}.fl-c56m .ld{align-self:center}.fl-c56m ul{gap:6px}.fl-c56m li{flex-wrap:wrap;gap:0 4px;padding:3px 6px 4px;font-size:.84rem;min-height:50px;align-content:center}.fl-c56m li i{width:10px;height:10px}.fl-c56m li span{flex:1 0 100%;margin:0;font-size:.92rem}.fl-c56m .mh{padding:5px 12px}.fl-c56m .mc{gap:8px;padding:0 9px 10px}.fl-c56m .mh{margin:0 -9px}.fl-c56m .mc .tb,.fl-c56m .mc .g{flex:1 1 100%}.fl-c56m .mc .g button{flex-basis:46px}.fl-c56m .mc select{font-size:13px;font-feature-settings:"palt";padding:0 19px 0 3px;background-position:right 6px center!important}.fl-c56m .bl{grid-template-columns:minmax(0,1fr);gap:6px;padding:8px}.fl-c56m .br{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 8px}.fl-c56m .bv{font-size:1.2rem;margin-right:auto}.fl-c56m .bb{margin:0}.fl-c56m .gs{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.fl-c56m .gs a{padding:10px}.fl-c56m .gs strong{font-size:1.1rem}}
.fl-ez-go{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 4px}
.fl-more{margin:0}
.fl-more>summary{list-style:none;cursor:pointer;padding:6px 0 22px}
.fl-more>summary::-webkit-details-marker{display:none}
.fl-more>summary .fl-mb{display:flex;align-items:center;justify-content:space-between;gap:12px;border:2px solid #7EA2EE;border-radius:12px;padding:14px 18px;background:#EAF1FF;color:#1F2A48;box-shadow:0 3px 0 rgba(29,78,216,.16)}
.fl-more>summary .fl-mb b{font-size:1.05rem}
.fl-more>summary .fl-mb span{font-size:.84rem;color:var(--text-2);font-weight:600}
.fl-more>summary .fl-mb i{flex:none;padding:8px 14px;border-radius:9px;background:#1D4ED8;color:#fff;font-style:normal;font-size:.92rem;font-weight:800;line-height:1.4;white-space:nowrap}
.fl-more>summary .fl-mb i em{font-style:normal}
.fl-more>summary .fl-mb i .c,.fl-more[open]>summary .fl-mb i .o{display:none}
.fl-more[open]>summary .fl-mb i .c{display:inline}
.fl-more>summary:focus-visible .fl-mb{outline:3px solid #C2560A;outline-offset:2px}
.fl-more>summary:hover .fl-mb{background:#F4F6FA}
.fl-more-top{padding-top:4px}
@media (max-width:600px){.fl-ez-ah .d{display:block;min-width:0}.fl-more>summary .fl-mb span{display:none}}
"""

EZ_JS = r"""
(function(){
  var box=document.getElementById('fl-area-data');if(!box)return;var D;try{D=JSON.parse(box.textContent);}catch(e){return;}
  var Z=D.ez;if(!Z)return;document.documentElement.classList.add('fl-js');
  var JA=D.lang==='ja',NS='http://www.w3.org/2000/svg',T=Z.t;
  function qp(n){try{return new URLSearchParams(location.search).get(n);}catch(e){return null;}}
  function setq(n,v,def){try{var u=new URL(location.href);if(v===def)u.searchParams.delete(n);else u.searchParams.set(n,v);history.replaceState(null,'',u.toString());}catch(e){}}
  function all(s,fn){Array.prototype.forEach.call(document.querySelectorAll(s),fn);}
  function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
  function tx(p,x,y,s,o){o=o||{};var t=el('text',{x:x,y:y,'font-size':o.fs||11,fill:o.fill||'#222B3A','text-anchor':o.a||'middle','font-weight':o.fw||400},p);t.textContent=s;return t;}
  function f2(v){return (Math.round(v*100)/100).toFixed(2);}
  function nn(v){return typeof v==='number'&&isFinite(v);}
  var codes=D.codes.filter(function(c){return Z.e[c];});
  var cur={mk:qp('mk')==='j'?'j':'e',code:(qp('code')&&Z.e[qp('code')])?qp('code'):(Z.e['1-0']?'1-0':codes[0]),area:(qp('area')&&(qp('area')==='all'||D.slugs.indexOf(qp('area'))>=0))?qp('area'):'all'};
  var UNIT=function(){return cur.mk==='e'?(JA?'円/kW・30分':' yen/kW·30 min'):(JA?'円/kWh':' yen/kWh');};
  // 色: 待機の種類は市場の色（c＝線・m＝白い地に置く字）・卸電力市場は濃い灰。実際＝塗り・見通し＝同じ色の点線と白抜き
  var PC={'1':['#257de0','#14599F'],'2':['#f47230','#A8430C'],'3-1':['#6a4ce2','#4A2FB5'],'3-2':['#f2a600','#6B4400'],'4':['#00b894','#00695A']};
  function pc(){return cur.mk!=='e'?['#4a4a4a','#4a4a4a']:PC[cur.code]||PC[cur.code.charAt(0)]||['#1F2A48','#1F2A48'];}
  function name(s){return D.full[s];}
  function row(s){return cur.mk==='e'?((Z.e[cur.code]||{})[s]||null):(Z.j[s]||null);}
  // 点の並び: 需給調整市場＝先月・直近7日・最新の1日・次の日・1週間／卸電力市場＝先月・今月ここまで・直近7日・最新の1日
  function pts(r){if(!r)return [];return cur.mk==='e'?[{v:r[0],k:'a'},{v:r[2],k:'a'},{v:r[3],k:'a'},{v:r[4]?r[4][0]:null,b:r[4],k:'f'},{v:r[5]?r[5][0]:null,b:r[5],k:'f'}]
    :[{v:r[0],k:'a'},{v:r[1],k:'a'},{v:r[2],k:'a'},{v:r[3],k:'a'}];}
  var XL=function(){return cur.mk==='e'?(JA?['先月の平均','直近7日の平均','最新の1日','次の日の見通し','1週間の見通し']:['last month','last 7 days','latest day','next-day outlook','7-day outlook']):(JA?['先月の平均','今月ここまで','直近7日の平均','最新の1日']:['last month','this month so far','last 7 days','latest day']);};
  function tile(k,v,s,kind,badge){return '<div class="fl-ez-tile '+kind+'"><div class="k">'+k+(badge?'<span class="b">'+badge+'</span>':'')+'</div><div class="v">'+v+'</div><div class="s">'+s+'</div></div>';}
  function yen(v){return nn(v)?(f2(v)+'<small>'+UNIT()+'</small>'):'—';}
  function rng(p){return JA?('幅 '+f2(p[1])+'〜'+f2(p[2])+'円（10回のうち8回が入る範囲）'):('range '+f2(p[1])+'–'+f2(p[2])+' yen (holds 8 times in 10)');}
  function trend(a,b){if(!nn(a)||!nn(b)||!a)return '';var c=(b-a)/a;return JA?(c>0.05?'上がっています':c<-0.05?'下がっています':'ほぼ同じです'):(c>0.05?'up':c<-0.05?'down':'about the same');}
  function tiles(){var r=row(cur.area),h='';var NS_=JA?'出していません':'Not shown',NW=T.nof?(JA?'きょうは見通しを作れていません':'No outlook today'):(JA?'過去に試して、幅が当たらなかった所です':'Past tests did not hold for this one');
    if(cur.mk==='e'){if(!r){h='';}else{
      h+=tile(JA?(T.eday+'の値段'):('Price on '+T.eday),yen(r[3]),nn(r[2])?(JA?('直近7日の平均 '+f2(r[2])+'円'):('Last 7 days, average: '+f2(r[2])+' yen')):'','a',JA?'決まった値段（速報値）':'settled (preliminary)');
      h+=tile(T.tday?(JA?(T.tday+'の見通し'):('Outlook for '+T.tday)):(JA?'次の日の見通し':'Next-day outlook'),r[4]?yen(r[4][0]):NS_,r[4]?rng(r[4]):NW,'f',JA?'見通し':'outlook');
      h+=tile(T.wk?(JA?('これから1週間（'+T.wk+'）'):('Next 7 days ('+T.wk+')')):(JA?'これから1週間':'Next 7 days'),r[5]?((JA?'約':'')+yen(r[5][0])):NS_,r[5]?rng(r[5]):NW,'f',JA?'見通し':'outlook');
      h+=tile(JA?('先月（'+T.pmon+'）→ 今月ここまで'):('Last month ('+T.pmon+') → this month so far'),(nn(r[0])&&nn(r[1]))?(f2(r[0])+' → '+f2(r[1])+'<small>'+UNIT()+'</small>'):'—',trend(r[0],r[1]),'a');}}
    else if(r){
      h+=tile(JA?(T.jday+'の値段（1日の平均）'):('Price on '+T.jday+' (daily average)'),yen(r[3]),nn(r[2])?(JA?('直近7日の平均 '+f2(r[2])+'円/kWh'):('Last 7 days, average: '+f2(r[2])+' yen/kWh')):'','a',JA?'決まった値段':'settled');
      h+=tile(JA?(T.jday+'の4時間の値差'):('4-hour spread on '+T.jday),yen(r[4]),JA?'高い4時間と安い4時間の平均の差。収益を示すものではありません':'Average of the 4 dearest hours minus the 4 cheapest. Not a revenue figure','a');
      h+=tile(JA?'今月ここまでの平均':'This month so far, average',yen(r[1]),'','a');
      h+=tile(JA?('先月（'+T.jpmon+'）→ 今月ここまで'):('Last month ('+T.jpmon+') → this month so far'),(nn(r[0])&&nn(r[1]))?(f2(r[0])+' → '+f2(r[1])+'<small>'+UNIT()+'</small>'):'—',trend(r[0],r[1]),'a');}
    document.getElementById('ez-tiles').innerHTML=h;
    var sel=document.getElementById('ez-sel');if(sel)sel.textContent=name(cur.area)+(JA?'・':' · ')+(cur.mk==='e'?Z.short[cur.code]:(JA?'卸電力市場':'Wholesale market'));
    var hn=document.getElementById('ez-hint');if(hn)hn.textContent=cur.mk==='e'?(JA?('需給調整市場は、送配電会社が発電所や蓄電池の「待機」を買う市場です。値段は、1kW の設備を30分待機させた時の額です（円/kW・30分）。いま選んでいる種類: '+Z.short[cur.code]+'＝'+(T.hint[cur.code]||'')+'。')
        :('In the balancing market, grid companies buy “standby” from power plants and batteries. Price = what 1 kW of standby earns for 30 minutes (yen per kW per 30 minutes). Selected: '+Z.short[cur.code]+' = '+(T.hint[cur.code]||'')+'.'))
      :(JA?'卸電力市場は、電気そのものを売り買いする市場です。値段は 1kWh あたり（円）。4時間の値差は、蓄電池が安い時にためて高い時に出す時の、値段の差の目安です。':'The wholesale market is where electricity itself is traded. Price per kWh (yen). The 4-hour spread is a rough guide to the price gap a battery could work between cheap and dear hours.');
    var un=document.getElementById('ez-unit');if(un)un.textContent=cur.mk==='e'?(JA?'値段の単位 円/kW・30分 ＝ 1kW を30分待機させた時の額です。':'Unit: yen per kW per 30 minutes = what 1 kW of standby earns for 30 minutes.')
      :(JA?'値段の単位 円/kWh ＝ 電気 1kWh を、市場で売り買いする時の値段です。':'Unit: yen per kWh = the price of 1 kWh of electricity traded in the market.');}
  function diff(){var k=cur.mk==='e'?2:2,best=null,low=null;D.slugs.forEach(function(s){var r=row(s);if(!r||!nn(r[k]))return;if(!best||r[k]>row(best)[k])best=s;if(!low||r[k]<row(low)[k])low=s;});
    var p=document.getElementById('ez-diff');if(!p)return;if(!best||!low||best===low){p.textContent='';return;}
    p.textContent=JA?('直近7日の平均で、いちばん高いのは'+name(best)+'（'+f2(row(best)[k])+UNIT()+'）、いちばん安いのは'+name(low)+'（'+f2(row(low)[k])+UNIT()+'）です。管区を押すと、上の数字がその管区に替わります。')
      :('Over the last 7 days, the highest average is '+name(best)+' ('+f2(row(best)[k])+UNIT()+') and the lowest is '+name(low)+' ('+f2(row(low)[k])+UNIT()+'). Tap an area to see its figures above.');}
  function nice(v){if(!(v>0))return 1;var e=Math.pow(10,Math.floor(Math.log10(v))),m=v/e;return (m<=1?1:m<=2?2:m<=2.5?2.5:m<=5?5:10)*e;}
  function chart(){var host=document.getElementById('ez-chart');if(!host)return;host.innerHTML='';
    var W=Math.max(300,Math.min(1100,Math.round(host.clientWidth||640))),cols=W<640?3:9,rows=Math.ceil(9/cols),LM=34,RM=8,gap=cols===3?10:6,pw=(W-LM-RM)/cols,ph=cols===3?120:170,RH=ph+28,H=rows*RH+6;
    var mx=0;D.slugs.concat(['all']).forEach(function(s){pts(row(s)).forEach(function(q){if(nn(q.v)&&q.v>mx)mx=q.v;});});var top=nice(mx*1.15);
    var svg=el('svg',{viewBox:'0 0 '+W+' '+H,role:'img','aria-label':(JA?'9つの管区の値段（先月から見通しまで）':'Prices in the nine areas, from last month to the outlook')},host);
    var nat=row('all'),natv=nat?(cur.mk==='e'?nat[2]:nat[2]):null,xl=XL();
    D.slugs.forEach(function(s,i){var cx=i%cols,ry=Math.floor(i/cols),x0=LM+cx*pw,y0=ry*RH+12,yb=y0+ph,on=(s===cur.area);
      function Y(v){return yb-Math.min(v,top)/top*(ph-8);}
      var g=el('g',{'data-area':s,tabindex:'0',role:'button','aria-label':name(s)},svg);
      el('rect',{x:x0+1,y:y0-10,width:pw-2,height:RH-4,rx:8,fill:on?'#EEF0F5':'#fff'},g);
      if(cx===0){[0,top/2,top].forEach(function(v){tx(svg,LM-5,Y(v)+4,(top<10?f2(v).replace(/\.?0+$/,''):Math.round(v)+''),{a:'end',fs:10,fill:'#6B7280'});});}
      [0,top/2,top].forEach(function(v){el('line',{x1:x0+gap/2,x2:x0+pw-gap/2,y1:Y(v),y2:Y(v),stroke:'#EEF0F4','stroke-width':1},g);});
      if(nn(natv))el('line',{x1:x0+gap/2,x2:x0+pw-gap/2,y1:Y(natv),y2:Y(natv),stroke:'#8A93A3','stroke-width':1,'stroke-dasharray':'3 3'},g);
      var P=pts(row(s)),n=xl.length,dx=(pw-gap-16)/(n-1),xs=P.map(function(_,k){return x0+gap/2+8+k*dx;});
      var K=pc(),col=K[0],fc=K[0];
      P.forEach(function(q,k){if(q.b){var lo=Math.max(0,q.b[1]),hi=q.b[2];el('rect',{x:xs[k]-4,y:Y(hi),width:8,height:Math.max(2,Y(lo)-Y(hi)),rx:3,fill:fc,'fill-opacity':on?0.26:0.16},g);if(hi>top)tx(g,xs[k],Y(top)-2,'▲',{fs:8,fill:K[1]});}});
      var a=[],f=[];P.forEach(function(q,k){if(!nn(q.v))return;(q.k==='a'?a:f).push([xs[k],Y(q.v)]);});
      if(a.length>1)el('polyline',{points:a.map(function(p){return p.join(',');}).join(' '),fill:'none',stroke:col,'stroke-width':on?2.5:1.8},g);
      if(a.length&&f.length)el('polyline',{points:[a[a.length-1]].concat(f).map(function(p){return p.join(',');}).join(' '),fill:'none',stroke:fc,'stroke-width':on?2.5:1.8,'stroke-dasharray':'4 3'},g);
      P.forEach(function(q,k){if(!nn(q.v))return;if(q.k==='a')el('circle',{cx:xs[k],cy:Y(q.v),r:on?4.5:3.5,fill:col},g);else el('rect',{x:xs[k]-4,y:Y(q.v)-4,width:8,height:8,transform:'rotate(45 '+xs[k]+' '+Y(q.v)+')',fill:'#fff',stroke:fc,'stroke-width':1.8},g);});
      var li=cur.mk==='e'?2:3,placed=[];
      function put(k,o){var q=P[k];if(!q||!nn(q.v))return;var s=f2(q.v),w=s.length*o.fs*0.6,x=xs[k],ys=[Y(q.v)-8,Y(q.v)+15];
        for(var i=0;i<ys.length;i++){var y=ys[i];if(y>yb-2)continue;var hit=placed.some(function(p){return Math.abs(p[0]-x)<(p[2]+w)/2+2&&Math.abs(p[1]-y)<o.fs+1;});if(!hit){placed.push([x,y,w]);tx(g,x,y,s,o);return;}}}
      put(li,{fs:on?11:10,fw:on?700:400,fill:on?'#1F2A48':'#4B5563'});
      if(on)[li+1,li-1,li+2,li-2,li+3,li-3].forEach(function(k){if(k>=0&&k<P.length)put(k,{fs:10,fill:P[k].k==='f'?K[1]:'#1F2A48'});});
      tx(g,x0+pw/2,yb+15,name(s),{fs:12,fw:on?800:600,fill:on?'#1F2A48':'#374151'});
      });
    var lg=document.getElementById('ez-lg');if(lg)lg.innerHTML='<span>'+(JA?'管区ごとの点は、左から ':'Dots in each area, left to right: ')+xl.join(JA?'・':', ')+'</span>'+(cur.mk==='e'?
      (JA?'<span><i style="width:9px;height:9px;border-radius:5px;background:'+pc()[0]+'"></i>実際（先月の平均・直近7日の平均・最新の1日）</span><span><i style="width:7px;height:7px;background:#fff;border:2px solid '+pc()[0]+';box-sizing:border-box;transform:rotate(45deg)"></i>見通し（次の日・これから1週間）と、10回のうち8回ほど入った幅</span><span><i style="width:16px;border-top:1px dashed #8A93A3"></i>全国（直近7日の平均）</span><span>単位: 円（1kW・30分あたり）・▲は幅が図の上を超える所</span>'
        :'<span><i style="width:9px;height:9px;border-radius:5px;background:'+pc()[0]+'"></i>Actual (last month, last 7 days, latest day)</span><span><i style="width:7px;height:7px;background:#fff;border:2px solid '+pc()[0]+';box-sizing:border-box;transform:rotate(45deg)"></i>Outlook (next day, next 7 days) with the range actual prices fell in about 8 times in 10</span><span><i style="width:16px;border-top:1px dashed #8A93A3"></i>Japan (last 7 days, average)</span><span>Unit: yen per 1 kW per 30 min; ▲ = range runs above the chart</span>')
      :(JA?'<span><i style="width:9px;height:9px;border-radius:5px;background:'+pc()[0]+'"></i>実際（先月の平均・今月ここまで・直近7日の平均・最新の1日）</span><span><i style="width:16px;border-top:1px dashed #8A93A3"></i>全国（システムプライス・直近7日の平均）</span><span>単位: 円/kWh</span>'
        :'<span><i style="width:9px;height:9px;border-radius:5px;background:'+pc()[0]+'"></i>Actual (last month, this month so far, last 7 days, latest day)</span><span><i style="width:16px;border-top:1px dashed #8A93A3"></i>Japan (system price, last 7 days)</span><span>Unit: yen/kWh</span>'));
    chart.w=host.clientWidth;}
  function press(){all('.fl-ez-mk button',function(b){b.setAttribute('aria-pressed',b.getAttribute('data-mk')===cur.mk?'true':'false');});
    all('.fl-ez-code button',function(b){b.setAttribute('aria-pressed',b.getAttribute('data-code')===cur.code?'true':'false');});
    all('.fl-ez-area button',function(b){b.setAttribute('aria-pressed',b.getAttribute('data-area')===cur.area?'true':'false');});
    var cr=document.querySelector('.fl-ez-code');cr=cr&&(cr.closest('.sim-f')||cr);if(cr)cr.style.display=cur.mk==='e'?'':'none';}
  function redraw(){press();try{tiles();}catch(e){}try{diff();}catch(e){}try{chart();}catch(e){}try{if(window.flMid)window.flMid(cur);}catch(e){}}
  function pickArea(s){cur.area=s;setq('area',s,'all');try{if(window.flSetArea)window.flSetArea(s);}catch(e){}redraw();}
  all('.fl-ez-mk button',function(b){b.addEventListener('click',function(){cur.mk=b.getAttribute('data-mk');setq('mk',cur.mk,'e');redraw();});});
  all('.fl-ez-code button',function(b){b.addEventListener('click',function(){cur.code=b.getAttribute('data-code');setq('code',cur.code,'1-0');try{if(window.flSetCode)window.flSetCode(cur.code);}catch(e){}redraw();});});
  all('.fl-ez-area button',function(b){b.addEventListener('click',function(){pickArea(b.getAttribute('data-area'));});});
  var host=document.getElementById('ez-chart');if(host){function hit(ev){var g=ev.target.closest&&ev.target.closest('[data-area]');if(!g)return;if(ev.type==='keydown'){if(ev.key!=='Enter'&&ev.key!==' ')return;ev.preventDefault();}var s=g.getAttribute('data-area');pickArea(s===cur.area?'all':s);}
    host.addEventListener('click',hit);host.addEventListener('keydown',hit);var rt=0;window.addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){if(host.clientWidth!==chart.w)chart();},200);});}
  redraw();
  // くわしく（#more）: 印（#outlook など）で来た時・目次を押した時は開いてからその段へ。開いた時は、畳まれていた間に描いた図の幅を描き直させる
  var more=document.getElementById('more');
  function openTo(h){if(!more||!h||h==='#')return;var t=null;try{t=document.querySelector(h);}catch(e){}if(!t||!more.contains(t))return;if(!more.open)more.open=true;setTimeout(function(){t.scrollIntoView();},30);}
  if(more){more.addEventListener('toggle',function(){if(more.open){try{window.dispatchEvent(new Event('resize'));}catch(e){}}});
    if(location.hash)openTo(location.hash);window.addEventListener('hashchange',function(){openTo(location.hash);});
    document.addEventListener('click',function(ev){var a=ev.target.closest&&ev.target.closest('a[href^="#"]');if(!a)return;var h=a.getAttribute('href');var t=null;try{t=document.querySelector(h);}catch(e){}if(t&&more.contains(t)&&!more.open){ev.preventDefault();history.pushState(null,'',h);openTo(h);}});}
})();
"""


def render(d, lang, modified, latest_issue, figs, outlook=True):
    J = lang == "ja"
    v2 = J and (modified or "") >= HEAD_V2_FROM          # 新しい版は日本語の頁だけ・切り替えの日から
    j, e = d["jepx"], d["eprx"]
    moves = month_moves(d, lang)
    ver = j["latest_day"].replace("-", "") + e["latest_day"][8:]        # 図の住所に付ける版（データの日付が変わると変わる＝古い図を読ませない）
    ol = outlook_of(d) if outlook else None
    sv = simple_of(d) if ol else None                   # 見通しの段（出す印 show の付いた物だけ）。無い日は実績だけの頁
    gday, gtime = hm_of((ol or {}).get("generated_at"))
    tw_set(d)
    pmode = fetch_mode(d) == "pm"
    if J:
        title = "市場ノート 見通し｜需給調整市場・卸電気を毎朝更新｜サイエンスエックス"
        desc = ("需給調整市場（EPRX）と卸電気（JEPX）の最新の数字を、公表データを毎朝取り直して出します。今月1日からの毎日の動きを月号と同じ図で、"
                "7商品の応札倍率と平均落札価格、システムプライスと9エリアの平均価格と4時間の値差を、今月ここまで・最新の1日・前月（全日）の表で比べます。出典つき、CSV あり。")   # 日付は頁の頭と dateModified に（説明は毎日変えない＝llms.txt を日ごとに古くしない）
        if v2:   # 検索で多い言葉（需給調整市場の価格の推移・取引実績・落札＝約定の価格、卸電気のエリアの価格）を題と説明の頭に置く。h1 と本文は同じ
            title = "需給調整市場の価格推移と応札倍率｜電力市場価格（JEPX）も毎日更新｜サイエンスエックス"
            desc = ("需給調整市場（EPRX）の商品ごとの平均落札価格と応札倍率、卸電力市場（JEPX）のエリア価格と4時間の値差を、公表データから毎日取り直して出します。"
                    "今月1日からの価格推移を、今月ここまで・前月（全日）と図と表で比べます。速報値・出典つき、CSV あり。")
        if v2 and sv:   # 見通しの段がある日は、題と説明にも「見通し」（切り替えの日は今の新しい版と同じ＝同じ頁を14日以内に2度変えない）
            title = "需給調整市場の見通しと価格推移｜電力市場価格（JEPX）も毎日更新｜サイエンスエックス"
            desc = ("需給調整市場（EPRX）の落札価格の見通し（あすと、これから1〜4週間）を、商品ごと・管区ごとに毎日出します。"
                    "平均落札価格・応札倍率の推移、電力市場価格（JEPX のエリア価格）と4時間の値差も、公表データから毎日更新。出典つき、CSV あり。")
        crumbs = bmd.nav_crumbs([("ホーム", "/"), ("市場ノート", "/research"), ("見通し", PATH)])
        label, name = ("毎日更新（見通し）" if pmode else "毎朝更新（見通し）"), NAME
        one = ("需給調整市場（管区ごと）と卸電力市場の最新の数字と、あす・これから1週間の見通しを、公表データから毎日作り直して出します。需給調整市場は、送配電会社が発電所や蓄電池の「待機」を買う市場です。卸電力市場は、電気そのものを売り買いする市場です。" if sv else
               "需給調整市場と卸電力市場の最新の数字を、公表データから毎日作り直して出します。需給調整市場は、送配電会社が発電所や蓄電池の「待機」を買う市場です。卸電力市場は、電気そのものを売り買いする市場です。")
        chips = ["需給調整市場 %s<small>（速報値）</small>" % esc(upto(d, lang) or "%sの分まで" % dw(e["latest_day"], lang)), "卸電力市場 %sの分まで" % esc(dw(j["latest_day"], lang))]
        if sv and gday:
            chips.append("見通し %s %s 計算" % (esc(md_ja(gday)), esc(gtime)))
        chips.append(fetch_chip(d, lang))
        same = e["month"] == j["month"]
        m_h = "今月の動き3つ（%s）" % (mon_ja(e["month"]) if same else "需給調整市場は%s・卸電力市場は%s" % (mon_ja(e["month"]), mon_ja(j["month"])))
        heads = {"today": ("きょうの要点", "きょうの要点"), "outlook": ("管区を並べて見る｜需給調整市場", "管区を並べて見る"), "national": ("全国の流れ（今月1日から）｜需給調整市場", "全国の流れ"),
                 "jepx": ("卸電力市場（JEPX）", "卸電力市場"), "schedule": ("これからの予定と、見通しの材料", "予定と材料"), "accuracy": ("見通しの決め方と確かさ", "見通しの決め方"),
                 "columns": ("読み解くコラム", "コラム"), "asof": ("データの時点と出典", "出典")}
        e_note = ("申し込み ÷ 買う量＝売り手の申し込みの量 ÷ 送配電会社が買う量。値段は、買われた量で重みを付けた平均です（単位は円）。全国の値です（公表ファイルの合計の列）。今月の数字は月の途中の速報値で、"
                  "月が終わると変わります。月が終わってから公表される確報値とは少し違うことがあります。" + PRIMARY_NOTE["ja"] + "出典: %s。使った数: 取引結果（速報値）。" % eprx_credit.credit("ja"))
        j_note = ("平均は、30分の区切りごとの値段の単純な平均です。4時間の値差は、その日の高い区切り8つ（4時間ぶん）の平均から、安い区切り8つの平均を引いた差を、日ごとに出した物です。安い時間と高い時間の順番、"
                  "充放電で失う電気、手数料・税・送電線の使用料（託送料金）は見ていません。収益を示すものではありません。点にマウスを置くか押すと数字が出ます。出典: 日本卸電力取引所（JEPX）公表の卸電力市場の取引結果。当社集計。")
        csvl = '<p class="md-note">卸電力市場の日ごとの数字（今月と前月・全国と管区の10区分）: <a href="/research/flash/jepx-daily.csv" download>CSV（日ごとの平均と4時間の値差）</a></p>'
        notes = [("数字は出典の公表値から当社が機械で集計したもので、図も数字も毎日作り直します（値段は毎日15時すぎ、天気や発電所の停止は朝7時ごろ）。取り直せなかった日は、前の版のまま（ページの頭の更新の日時も前のまま）です。" if pmode else
                  "数字は出典の公表値から当社が機械で集計したもので、図も数字も毎朝作り直します。取り直せなかった日は、前の日の版のまま（ページの頭の日付も前のまま）です。"),
                 "「速報値」は、取引が成立した直後に公表される値です。「確報値」は、月が終わってから公表される値で、成立のあとの追加の調達や訂正を反映します。このページの需給調整市場の数字は全部速報値です。",
                 ("日付は、待機する日や電気を届ける日（受渡日）です。需給調整市場も卸電力市場も、前の日に取引します。そのため、15時すぎの更新のあとは、次の日の分まで出ます。" if pmode else
                  "日付は、待機する日や電気を届ける日（受渡日）です。需給調整市場も卸電力市場も、前の日に取引します。そのため、ページを作り直した朝の日付の分まで（卸電力市場は翌日の分まで）出ることがあります。"),
                 "「全国の流れ」と「卸電力市場」の日ごとの図は、月の1日から始めます。月が替わると、次の月の1日から始め直します（前月まるごとのまとめは月号にあります）。",
                 "取引所の資料の言葉との対応: このページの「待機」は、資料の「調整力」です。「送配電会社が買う量」は「募集量」、「申し込み」は「応札」、「買われる」は「落札・約定」です。「申し込み ÷ 買う量」は「応札倍率」です。「必要量」は「調整力必要量」です。「蓄電池向けの枠」は「一次調整力（オフライン枠）」です。「管区」は「エリア」、「30分ごとの区切り」は「コマ」です。「値段」は「平均落札価格」、「値段の上限」は「上限価格」です。"]
        more = ('<ul class="rp-list" style="margin-top:14px">'
                '<li><a class="t" href="/research">蓄電所の市場ノート（月号・毎月1日）</a><p>前月の全日の数字を、需給調整市場・卸電力市場・容量市場の順に図でまとめた号。PDF あり。</p></li>'
                '<li><a class="t" href="/research/data">市場データ（号をまたいだ推移・CSV）</a><p>卸電力市場の管区ごとの月ごとの推移と、容量市場のエリアプライス（管区ごとの価格）。</p></li>'
                '<li><a class="t" href="/market-data">系統用蓄電池の売り案件 市場データ</a><p>当社の蓄電所マーケットに載る売り案件の、管内別・電圧別などの集計（毎朝更新）。</p></li>'
                '</ul><p class="md-note" style="margin-top:12px">図や数値は、出典を明記すればそのままお使いいただけます（<a href="/press">引用・転載ガイド</a>）。</p>')
        footer = bmd.FOOTER
    else:
        title = "Daily Outlook: Japan EPRX and JEPX figures | ScienceX"
        desc = ("Japan's latest EPRX balancing and JEPX wholesale figures, re-fetched every morning: daily charts from the 1st of the month in the same format as the "
                "monthly issue, plus tables for the month so far, the latest day and last month.")
        if sv and (modified or "") >= HEAD_V2_FROM:
            title = "Japan Balancing Market Outlook by Area: EPRX, JEPX | ScienceX"
            desc = ("Outlook for Japan's EPRX balancing market prices by product and area, for tomorrow and 1–4 weeks ahead, plus daily EPRX "
                    "and JEPX figures. Sources and CSV.")
        crumbs = bmd.nav_crumbs([("Home", "/en"), ("Market Notes", "/en/research"), ("Daily Outlook", PATH_EN)])
        label, name = ("Updated daily (outlook)" if pmode else "Updated every morning (outlook)"), NAME_EN
        one = ("The latest figures for Japan's balancing market (by area) and wholesale electricity market, with the outlook for tomorrow and the next 7 days, rebuilt from published data every morning. The balancing market is where grid companies buy “standby” from power plants and batteries; the wholesale electricity market is where electricity itself is bought and sold." if sv else
               "The latest figures for Japan's balancing market and wholesale electricity market, rebuilt from published data every morning. The balancing market is where grid companies buy “standby” from power plants and batteries; the wholesale electricity market is where electricity itself is bought and sold.")
        chips = ["EPRX balancing market: %s <small>(preliminary)</small>" % esc(upto(d, lang) or "up to %s" % dw(e["latest_day"], lang)), "JEPX wholesale electricity market: up to %s" % esc(dw(j["latest_day"], lang))]
        if sv and gday:
            chips.append("Outlook calculated %s, %s" % (esc(md_en(gday)), esc(gtime)))
        chips.append(fetch_chip(d, lang))
        same = e["month"] == j["month"]
        m_h = "Three things this month (%s)" % (mon_en(e["month"]) if same else "balancing market: %s; wholesale: %s" % (mon_en(e["month"]), mon_en(j["month"])))
        heads = {"today": ("Today's key points", "Key points"), "outlook": ("Areas side by side | Balancing market", "Areas side by side"),
                 "national": ("National trend (from the 1st) | Balancing market", "National trend"), "jepx": ("Wholesale electricity market (JEPX)", "Wholesale"),
                 "schedule": ("Upcoming schedule and inputs to the outlook", "Schedule and inputs"), "accuracy": ("How the outlook is made, and how often it holds", "How it is made"),
                 "columns": ("Columns that explain the numbers", "Columns"), "asof": ("Data dates and sources", "Sources")}
        e_note = ("Offers ÷ volume sought = offers ÷ the volume the grid company sets out to buy. Price (average) is weighted by the volume bought (unit: yen). National totals. This month's figures are preliminary "
                  "and change after the month ends; final values published later can differ slightly. " + PRIMARY_NOTE["en"] + " Source: %s Figures used: trading results (preliminary)." % eprx_credit.credit("en"))
        j_note = ("Averages are simple averages over half-hour periods. The 4-hour spread is the average of the 8 most expensive periods minus the average of the 8 cheapest, worked out for each day. "
                  "It ignores the order of the periods, losses, fees, taxes and network charges, and is not a revenue figure. Hover or tap a dot to see the figure. Source: JEPX wholesale electricity market results, aggregated by ScienceX.")
        csvl = '<p class="md-note">JEPX daily figures (this month and last month, 10 areas): <a href="/en/research/flash/jepx-daily.csv" download>CSV (daily averages and 4-hour spreads)</a></p>'
        notes = [("Figures are aggregated automatically by ScienceX from published data; charts and figures are rebuilt every day (prices after 15:00 JST, weather and plant outages around 7:00 JST). If a fetch fails, the previous version stays (and so does the update time at the top)." if pmode else
                  "Figures are aggregated automatically by ScienceX from published data; charts and figures are rebuilt every morning. If a fetch fails, the previous day's version stays (and so do the dates at the top)."),
                 "Preliminary values are published right after the auction; final values are published after the month ends (with later additional procurement and corrections). All balancing market figures here are preliminary.",
                 ("Dates are the day the standby is held or the electricity is delivered. Both the balancing market and the JEPX wholesale electricity market trade the day before. So after the update after 15:00 JST, figures run up to the next day." if pmode else
                  "Dates are the day the standby is held or the electricity is delivered. Both the balancing market and the JEPX wholesale electricity market trade the day before. So figures can run up to the date of the morning the page is rebuilt (wholesale electricity market: the next day)."),
                 "The daily charts under “National trend” and “Wholesale electricity market” start from the 1st of the month. When the month changes, they start again from the 1st (the whole previous month is in the monthly issue).",
                 "How our words match the exchange’s terms: “standby” is “balancing capacity (reserve)”. The “volume sought” is the “procurement volume”, an “offer” is a “bid”, and “bought” means “awarded” or “cleared”. “Offers ÷ volume sought” is the “bid ratio”. The “required volume” is the “balancing capacity requirement”. The “battery category” is “primary reserve (offline category)”. A “30-minute period” is a “slot”. The “price” is the “average winning price”, and the “price cap” is the “upper price limit”."]
        more = ('<ul class="rp-list" style="margin-top:14px">'
                '<li><a class="t" href="/en/research">Battery Storage Market Notes (monthly issue, 1st of each month)</a><p>The whole previous month in charts: balancing, wholesale and capacity markets. PDF available.</p></li>'
                '<li><a class="t" href="/en/research/data">Market Data (across issues, CSV)</a><p>Monthly JEPX figures by area and capacity market area prices.</p></li>'
                '<li><a class="t" href="/en/market-data">Japan BESS Projects for Sale: Market Data</a><p>Counts of projects listed on our marketplace by area and voltage (updated daily).</p></li>'
                '</ul><p class="md-note" style="margin-top:12px">Charts and figures may be reused with the source stated (<a href="/en/press">citation guide</a>).</p>')
        footer = bmd.EN_FOOTER
    # 宣伝はこの1つだけ・頁の中身が全部終わった後ろ（2026-12-17 中島「ナレッジの価値をなくしてまで広告しない」）。写真つきの帯（/earn-road.js）が差された時は、台本がこの段を隠す
    mk = ('<section class="md fl-end"><div class="container rp-body"><div class="fl-mk"><p>%s</p><a class="btn-primary" href="%s" data-cta="body" data-cta-target="market">%s</a></div></div></section>' % (
        ("いま売りに出ている蓄電所の案件は、蓄電所マーケットで登録なしで一覧できます（価格と資料は無料の登録のあと）。", "https://dealroom.scix.co.jp/", "蓄電所マーケットで案件を見る") if J else
        ("Battery storage projects for sale in Japan are listed on our marketplace; browse without signing up (prices and documents after free registration).", "https://dealroom.scix.co.jp/en", "See projects for sale")))
    F = fig_sections(d, lang, figs, ver)
    # 図を描く台本に渡す数字（見通しの無い日も、実績の図は台本が描く）
    data = area_data_base(lang, (ol or {}).get("made_on") or d.get("_made_on") or d["made_on"])
    if anchor_day(d) and anchor_day(d) != data["today"]:   # 午後の版: 図の「今日」の線は、値段の決まった最後の日（あす）に置く（実際の線を手前で切らない）
        data["anchor"] = anchor_day(d)

    def build(L):
        """頁の段（新しい並び）。L＝見通しの段を出す日の long（無い日は None＝実績だけ）。返り: ([(印, 見出し, 目次の短い名前, 中身)], 台本の数字)。"""
        dat = dict(data)
        o_html = sec_outlook(d, lang, L, F, dat)
        try:                                            # ひと目で見る段（#easy）。作れなければ段だけ抜く（くわしくの段は今まで通り）
            ez_html = sec_easy(d, lang, L, latest_issue, dat, dat.get("hm"))
        except Exception as ex:  # noqa: BLE001
            if ahead_of(d):                             # 先に届いた種類の分が元かもしれない＝段を抜かず、その分なしで焼き直す（main）
                raise
            print("注: ひと目で見る段を作れなかった＝くわしくの段だけで焼く: %s" % str(ex)[:150])
            ez_html = ""
            dat.pop("ez", None)
        parts = [("today", today_block(d, lang, L, dat.get("hm"), moves, m_h)), ("outlook", o_html),
                 ("national", sec_national(d, lang, L, F, dat, e_note)), ("jepx", sec_jepx(d, lang, F, dat, j_note, csvl))]
        if L:
            parts.append(("schedule", sec_schedule(d, lang, L, dat)))
            parts.append(("accuracy", sec_accuracy(d, lang, L, dat["hm"])))
        parts.append(("columns", sec_columns(lang, latest_issue)))
        parts.append(("asof", "<ul>%s</ul>\n<ul>%s</ul>\n%s" % ("".join("<li>%s</li>" % esc("：".join(r) if J else ": ".join(r)) for r in asof_rows(d, lang)),
                                                                   "".join("<li>%s</li>" % esc(n) for n in notes), more)))
        dat["act"] = act_data(d, lang)
        return parts, dat, ez_html

    parts = None
    if sv:                                              # 見通しの段のある頁。作れなければ実績だけの頁
        try:
            parts, pdata, ez_html = build(sv)
        except Exception as ex:  # noqa: BLE001
            if ahead_of(d):
                raise
            print("注: 見通しの段を作れなかった＝実績だけのページで焼く: %s" % str(ex)[:150])
            parts, sv = None, None
    if parts is None:
        parts, pdata, ez_html = build(None)
        if J:
            one = "需給調整市場と卸電力市場の最新の数字を、公表データから毎日作り直して出します。需給調整市場は、送配電会社が発電所や蓄電池の「待機」を買う市場です。卸電力市場は、電気そのものを売り買いする市場です。"
        else:
            one = "The latest figures for Japan's balancing market and wholesale electricity market, rebuilt from published data every morning. The balancing market is where grid companies buy “standby” from power plants and batteries; the wholesale electricity market is where electricity itself is bought and sold."
        chips = [c for c in chips if not (c.startswith("見通し ") or c.startswith("Outlook calculated"))]
    if pmode:                                           # 午後の版: 値段は毎日15時すぎ（朝は材料と見通し）＝「毎朝」と書かない
        one = one.replace("毎朝作り直して", "毎日作り直して").replace("rebuilt from published data every morning", "rebuilt from published data every day")
        if not tw_is_tom():                             # 15時すぎの版: あすは「決まった値段」、見通しはその次の日から
            one = one.replace("最新の数字と、あす・これから1週間の見通しを", "最新の数字（15時すぎからは、次の日の決まった値段まで）と、これから1週間の見通しを").replace(
                "market, with the outlook for tomorrow and the next 7 days,", "market (after 15:00 JST, up to the next day's settled prices), with the outlook for the next 7 days,")
    toc = "".join('<li><a class="fl-t" href="#%s"><b>%d</b>%s</a></li>' % (sid, i, esc(heads[sid][1])) for i, (sid, _h) in enumerate(parts, 1))
    chips_html = '  <ul class="fl-chips" id="asof-top">%s</ul>\n  <ul class="fl-toc" aria-label="%s">%s</ul>\n' % (
        "".join("<li>%s</li>" % c for c in chips), esc("このページの段" if J else "Sections on this page"), toc)
    if ez_html:     # ひと目で見る段がある頁: 頭は名前・更新の日時・1文だけ。時点の札と段の目次は「くわしく」の頭へ（2026-12-08 中島「簡単に見る部分が混ざっていて全部マニアックになっている」）
        # 2026-12-15 中島「ヘッダーが厚すぎでNotePCではいらない」: 頭は名前と更新の日時の1段だけ（1文の説明は「ひと目で」の言葉と同じなので頭には置かない）
        hero = CV_JS + ('<section class="hero fl-hz" id="flhero"><div class="container">\n  <div class="section-label">%s</div>\n  <h1>%s</h1>\n%s</div></section>') % (
            esc(label), esc(name), upd_html(d, lang, short=True))
    else:
        hero = ('<section class="hero"><div class="container">\n  <div class="section-label">%s</div>\n  <h1>%s</h1>\n%s  <p class="fl-one">%s</p>\n%s</div></section>') % (
            esc(label), esc(name), upd_html(d, lang), esc(one), chips_html)
    sections = "\n".join('<section class="md" id="%s"><div class="container rp-body">\n<div class="section-label">%02d</div>\n<h2 class="md-h">%s</h2>\n%s\n</div></section>' % (
        sid, i, esc(heads[sid][0]), inner) for i, (sid, inner) in enumerate(parts, 1))
    sections += "\n" + page_script(pdata)              # 図を描く小さな台本（数字は入力のまま）
    words = words_block(lang)
    if ez_html:
        script = page_script(pdata)
        sections = sections.replace("\n" + script, "")
        easy = '<section class="md fl-easy" id="easy"><div class="container rp-body">\n<h2 class="md-h">%s</h2>\n%s\n</div></section>' % (
            esc("ひと目で見る｜あす・1週間・昨日と先月・管区の違い" if J else "At a glance | next day, next 7 days, yesterday and last month, areas"), ez_html)
        more_btn = ('<summary><div class="container"><div class="fl-mb"><div><b>%s</b><br><span>%s</span></div><i aria-hidden="true"><em class="o">%s</em><em class="c">%s</em></i></div></div></summary>' % (
            esc("くわしく見る" if J else "More detail"),
            esc("値段が動いた訳・管区ごとの理由と決まり・全国の流れ・卸電力の時間帯・発電所の停止や天気などの材料・見通しの確かさ・言葉の説明・CSV" if J else
                "Why prices moved, area reasons and rules, national trend, wholesale by hour, plant outages and weather, how well the outlook holds, word list, CSV"),
            "＋ 開く" if J else "+ Open", "− 閉じる" if J else "− Close"))
        body = f"""{crumbs}
{hero}
{easy}
<details class="fl-more" id="more">{more_btn}
<div class="fl-more-top"><div class="container">
{chips_html}</div></div>
{words}
{sections}
</details>
{mk}
{script}
{footer}
</body>
</html>
"""
    else:
        body = f"""{crumbs}
{hero}
{words}
{sections}
{mk}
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
    return h.replace("</style>", CSS + SCSS + WSCSS + NCSS + WCSS + (WHY_CSS_V2 if why_v2(why_of(d)) else "") + (NEWS_CSS if movers_of(d) else "") + (EZ_CSS if ez_html else "") + (flash_mid.CSS if 'id="fl-mid"' in ez_html else "") + "</style>", 1) + body, moves, week_of(d), core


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
    def ent(path, other, lang, pr, day=None):
        lm = lastmod_of(text, path, day or modified)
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
    for path, other, lang, pr in ((HOW, HOW_EN, "ja", "0.5"), (HOW_EN, HOW, "en", "0.4")):      # 貼り方の頁（lastmod は頁の文を変えた日＝HOW_DAY。毎朝は進めない）
        new = ent(path, other, lang, pr, HOW_DAY)
        pat = re.compile(r"  <url><loc>" + re.escape(BASE + path) + r"</loc>.*?</url>\n")
        if pat.search(text):
            text = pat.sub(lambda _m: new, text, count=1)
        else:
            add += new
    return xdefault.sitemap(text.replace("</urlset>", add + "</urlset>", 1) if add else text)


def safety(texts, rules=None):
    hits = []
    for t in texts:
        for rx, why in (rules or brp.FORBIDDEN):
            m = re.search(rx, t)
            if m:
                hits.append("%s「%s」" % (why, m.group(0)[:30]))
    return hits


# ------------------------------------------------------------------ 図の埋め込み（2026-12-04）
# 他の会社・媒体・ブログが、自分のサイトに iframe で貼れる小さな頁。相手の得＝毎朝自動で新しくなる図を、無料で載せられる。
# 当社の得＝貼られるたびに出どころのリンク（被リンク）と、見通しの頁への来訪。
#   図ごとの頁: /embed/flash/<名前>（日本語）・/en/embed/flash/<名前>（英語）。検索には出さない（noindex）・ヘッダとフッタなし・幅に合わせて伸び縮み。
#   貼り方の頁: /research/embed・/en/research/embed（検索に出す）。毎朝の焼き直し（main）が、頁と同じ回に全部作り直す＝古い図が残らない。
#   iframe を許すのは /embed/ と /en/embed/ の下だけ（vercel.json。ほかの頁は今のまま SAMEORIGIN）。
#   頁の中の台本（AREA_JS）の「9管区を並べる」の部分と同じ物を切り出して使う（図の描き方を2つに分けない）。
EMBED_PATH = "/embed/flash"
EMBED_PATH_EN = "/en/embed/flash"
HOW, HOW_EN = "/research/embed", "/en/research/embed"
HOW_DAY = "2026-12-04"         # 貼り方の頁を作った日＝sitemap の lastmod（頁の文を変えたら、この日付も直す）
# 名前 → 待機の種類。住所に使う名前は、貼った後に変えない（貼られた先の図が消えるため）
EMBED_AREAS = [("areas-primary", "1-0"), ("areas-battery", "1-1"), ("areas-composite", "4-0"), ("areas-secondary-1", "2-1"),
               ("areas-secondary-2", "2-2"), ("areas-tertiary-1", "3-1"), ("areas-tertiary-2", "3-2")]
# 名前 → 作ってある図（頁の e4・e5・e6・j1・j2・j4）。頁と同じ SVG を使う
EMBED_STATIC = [("balancing-hours", "e4"), ("balancing-area-range", "e5"), ("balancing-area-bought", "e6"),
                ("jepx-daily-average", "j1"), ("jepx-daily-spread", "j2"), ("jepx-day-curve", "j4")]
EMBED_AREA_H = {"ja": 780, "en": 930}   # 9管区の図の、貼るコードの高さ（px・貼る場所の幅が500px以上なら切れない値＝ヘッドレス Chrome の実測。狭い画面は、高さを自動で合わせる台本で）
EMBED_CSS = """
*{box-sizing:border-box}
html,body{margin:0;background:#fff}
body{font-family:"Noto Sans JP","Hiragino Sans","Hiragino Kaku Gothic ProN",Meiryo,system-ui,-apple-system,"Segoe UI",sans-serif;color:#222B3A;line-height:1.6;-webkit-text-size-adjust:100%}
main.e{max-width:720px;margin:0 auto;padding:12px 12px 14px}
.e-h{font-size:1rem;margin:0 0 2px;color:#1B2A4A;line-height:1.5}
.e-d{font-size:.8rem;margin:0 0 6px;color:#4A5568;line-height:1.6}
.e-n{font-size:.74rem;color:#5A6577;margin:8px 0 0;line-height:1.7}
.e-c{font-size:.8rem;margin:10px 0 0;padding-top:8px;border-top:1px solid #E3E8F2;line-height:1.7}
.e-c a{color:#1B4DB1;font-weight:700}
.e-c .e-how{font-weight:400;margin-left:10px;white-space:nowrap}
.e-fig img{display:block;width:100%;height:auto;border:1px solid #E3E8F2;border-radius:8px;background:#fff}
.fl-cmp{display:block;margin:6px 0 0}
.fl-cp{background:#fff;border:1.5px solid #E3E8F2;border-radius:10px;min-width:0;overflow:hidden}
.fl-cp svg{display:block;width:100%;height:auto}
.fl-ca{cursor:default}.fl-ca:focus{outline:none}
.fl-ca:hover .fl-cah{fill-opacity:.04}
.fl-ca:focus-visible .fl-cah{stroke:#1F2A48;stroke-width:2}
.fl-alg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.78rem;color:#4A5568;margin:4px 0 6px}
.fl-alg svg{display:inline-block;width:16px;height:14px;margin-right:4px;vertical-align:middle}
.fl-cl .nb{white-space:nowrap}
.fl-abbr{font-size:.74rem;color:#5A6577;margin:0 0 6px}
.fl-tip{position:fixed;z-index:50;max-width:min(330px,calc(100vw - 16px));padding:6px 9px;border-radius:8px;background:#1B2A4A;color:#fff;font-size:.8rem;line-height:1.5;pointer-events:none;box-shadow:0 4px 14px rgba(0,0,0,.18);white-space:pre-line}
"""
EMBED_HEIGHT_JS = """
  function post(){try{var m=document.querySelector('main');var h=Math.ceil(m.getBoundingClientRect().bottom+(window.pageYOffset||0));
    parent.postMessage({scixEmbed:1,name:%s,height:h},'*');}catch(e){}}
  window.addEventListener('load',post);window.addEventListener('resize',post);
  try{if(window.ResizeObserver)new ResizeObserver(post).observe(document.querySelector('main'));}catch(e){}
"""


def embed_url(lang, name, full=True):
    return (BASE if full else "") + (EMBED_PATH if lang == "ja" else EMBED_PATH_EN) + "/" + name


def embed_rel(lang, name):
    return embed_url(lang, name, False).lstrip("/") + ".html"


def strip_js_comments(js):
    """台本から `//` の注釈（行ごと・行末の）を落とす。文字列の中の `//`（http:// など）は残す。埋め込みの頁は他のサイトに貼る物なので、頁の台本にある経緯の注釈を写さない。"""
    out = []
    for line in js.split("\n"):
        q, i, cut = None, 0, None
        while i < len(line):
            ch = line[i]
            if q:
                if ch == "\\":
                    i += 1
                elif ch == q:
                    q = None
            elif ch in "'\"":
                q = ch
            elif ch == "/" and line.startswith("//", i):
                cut = i
                break
            i += 1
        if cut is not None:
            line = line[:cut].rstrip()
            if not line:
                continue
        out.append(line)
    return "\n".join(out)


def embed_area_js(name):
    """頁の台本（AREA_JS）から、図の頭の部品・札・「9管区を並べる」の描き方だけを切り出し、1枚の図を描く台本にする（切り出せなければ例外＝焼かない）。"""
    js = AREA_JS.strip()
    i_tip, i_keep = js.index("  // 小さな札"), js.index("  // 押した物が、押した後も")
    i_n2, i_sel = js.index("  function nice2("), js.index("  function cmpSel(")
    assert 0 < i_tip < i_keep < i_n2 < i_sel and js.startswith("(function(){") and js.endswith("})();")
    tail = ("  var host=document.querySelector('.fl-cmp');\n"
            "  if(host&&D.hm){try{cmp();}catch(e){}\n"
            "    var rt=0;window.addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){if(host.clientWidth!==cmp.w){try{cmp();}catch(e){}}},200);});}\n")
    return strip_js_comments(js[:i_tip] + js[i_tip:i_keep] + js[i_n2:i_sel] + tail) + (EMBED_HEIGHT_JS % json.dumps(name)) + "\n})();"


def embed_page(lang, name, title, lead, inner, note, src_line, script=""):
    """埋め込みの頁1枚（ヘッダ・フッタなし）。出どころのリンクは普通のリンク（nofollow なし・新しい窓）。noindex。"""
    J = lang == "ja"
    path = HOW if J else HOW_EN
    utm = "utm_source=embed&amp;utm_medium=iframe&amp;utm_content=%s" % name
    link = '<a href="%s%s?%s" target="_blank">%s</a>' % (BASE, PATH if J else PATH_EN, utm, esc("出典: サイエンスエックス 市場ノート 見通し" if J else "Source: ScienceX, Battery Storage Market Notes: Daily Outlook"))
    how = '<a class="e-how" href="%s%s?%s" target="_blank">%s</a>' % (BASE, path, utm, esc("この図を自分のサイトに貼る" if J else "Put this chart on your site"))
    return ('<!DOCTYPE html>\n<html lang="%s">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            '<title>%s</title>\n<meta name="robots" content="noindex,follow">\n<link rel="icon" type="image/svg+xml" href="/img/favicon.svg">\n<style>%s</style>\n</head>\n'
            '<body>\n<main class="e">\n<h1 class="e-h">%s</h1>\n<p class="e-d">%s</p>\n%s\n<p class="e-n">%s</p>\n<p class="e-c">%s<span>%s</span>%s</p>\n</main>\n%s</body>\n</html>\n') % (
        lang, esc(title + (" | ScienceX" if not J else "｜サイエンスエックス")), EMBED_CSS, esc(title), lead, inner, esc(note), link, esc(src_line), how, script)


EMBED_FIG_DESC = {   # 作ってある図の1行の説明（日付や数字を入れない＝貼り方の頁を毎日変えない）
    "balancing-hours": ("需給調整市場の値段を、1日の時刻ごとに平均した図です（今月ここまで）。", "Average balancing market prices by hour of day, for the month so far."),
    "balancing-area-range": ("待機の種類ごとに、管区ごとの値段の幅と平均を並べた図です（今月ここまで）。", "Price ranges and averages by area, for each type of standby, for the month so far."),
    "balancing-area-bought": ("出した申し込みのうち、買われた割合を、管区と時刻で見る図です（今月ここまで）。", "The share of offers that were bought, by area and time of day, for the month so far."),
    "jepx-daily-average": ("卸電力市場（JEPX）の日ごとの平均の値段です。全国と、北海道・東京・関西・九州。", "Daily average JEPX prices: Japan as a whole, and Hokkaido, Tokyo, Kansai and Kyushu."),
    "jepx-daily-spread": ("1日のうち高い4時間と安い4時間の値段の差（4時間の値差）を、日ごとに並べた図です。", "The daily 4-hour spread: the day's 4 most expensive hours minus its 4 cheapest."),
    "jepx-day-curve": ("卸電力市場の値段が、1日のなかでどう動くかを見る図です（今月ここまでの、時刻ごとの平均）。", "How JEPX prices move through the day (average by time of day, for the month so far)."),
}


def embed_texts(lang, d, F):
    """図ごとの題と1行の説明。返り: [(名前, 種類 area|fig, 題, 説明, 待機の種類か図の名前)]。"""
    J = lang == "ja"
    out = []
    for name, c in EMBED_AREAS:
        pn = PROD_JA[c] if J else PROD_EN[c]
        hint = PROD_HINT[c][0 if J else 1]
        if J:
            out.append((name, "area", "需給調整市場｜%s｜9つの管区を並べた図" % pn, "%s。棒は直近7日の平均、横線は最新の1日、点と帯はあすとこれから1週間の見通しと幅です。" % hint, c))
        else:
            out.append((name, "area", "Balancing market | %s | Nine areas side by side" % pn,
                        "%s: %s. Bar = last 7 days, average; line = latest day; dot and band = outlook and range for tomorrow and the next 7 days." % (pn, hint), c))
    for name, fig in EMBED_STATIC:
        mk = ("需給調整市場" if fig[0] == "e" else "卸電力市場（JEPX）") if J else ("Balancing market" if fig[0] == "e" else "Wholesale electricity (JEPX)")
        out.append((name, "fig", ("%s｜%s" if J else "%s | %s") % (mk, F[fig]["ttl"]), EMBED_FIG_DESC[name][0 if J else 1], fig))
    return out


def embed_height(kind, ref, figs, lang):
    """貼るコードの高さ（px）。作ってある図は、図の縦横の比から（幅696px＝頁の最大幅720pxの中身のときの高さ＋題と出典の分）。"""
    if kind == "area":
        return EMBED_AREA_H[lang]
    m = re.search(rb'viewBox="0 0 ([\d.]+) ([\d.]+)"', figs[(lang, ref)][:800])
    return int(math.ceil((696 * float(m.group(2)) / float(m.group(1)) + 190) / 10.0) * 10) if m else 520


# 午後の版（値段は毎日15時すぎ・天気や発電所の停止は朝7時ごろ）の時だけ、頁と貼り方の頁に残る「毎朝」の字を替える（題・説明・注）。
# 2026-12-08 中島「これ更新ってごごにしたよね？」「直して PR で出す」。発電所の停止の届け出を朝に控えている話（データの集め方）は替えない。
PM_REPLACE = [
    ("需給調整市場・卸電気を毎朝更新", "需給調整市場・卸電気を毎日更新"),
    ("公表データを毎朝取り直して", "公表データを毎日取り直して"),
    ("公表データから毎朝更新。", "公表データから毎日更新（値段は15時すぎ）。"),
    ("から毎朝出しています。", "から毎日出しています。"),
    ("毎朝の「いま」だけです", "毎日の「いま」だけです"),
    ("＝毎朝の数字と見通し", "＝毎日の数字と見通し"),
    ("無料・毎朝自動更新", "無料・毎日自動更新"),
    ("無料・毎朝自動で新しくなる", "無料・毎日自動で新しくなる"),
    ("毎朝、公表データから自動で新しくなります。", "毎日、公表データから自動で新しくなります（値段は15時すぎ）。"),
    ("図は毎朝、公表データから自動で新しくなるので", "図は毎日、公表データから自動で新しくなるので"),
    ("毎朝、自動で新しくなります", "毎日、自動で新しくなります"),
    ("公表データを毎朝取り", "公表データを毎日取り"),
    ("re-fetched every morning", "re-fetched every day"),
    ("has been published every morning since", "has been published every day since"),
    ("each morning's snapshot", "each day's snapshot"),
    ("each morning&#x27;s snapshot", "each day&#x27;s snapshot"),
    ("each morning's figures and outlook", "each day's figures and outlook"),
    ("each morning&#x27;s figures and outlook", "each day&#x27;s figures and outlook"),
    ("Updated each morning.", "Updated every day (prices after 15:00 JST)."),
    ("updated automatically every morning", "updated automatically every day"),
    ("Updated automatically every morning", "Updated automatically every day"),
    ("The charts rebuild themselves every morning from published data", "The charts rebuild themselves every day from published data"),
    ("We re-fetch published data every morning and rebuild the charts", "We re-fetch published data every day and rebuild the charts"),
]


def pm_page(d, rel, data):
    """午後の版の時だけ、HTML の「毎朝」の字を PM_REPLACE で替える（ほかの版・ほかのファイルはそのまま）。"""
    if fetch_mode(d) != "pm" or not rel.endswith(".html"):
        return data
    t = data.decode("utf-8")
    for a, b in PM_REPLACE:
        t = t.replace(a, b)
    return t.encode("utf-8")


def pm_words(d, t):
    """午後の版（値段は毎日15時すぎ）の時だけ、「毎朝、自動で新しくなります」を「毎日」にする。"""
    if fetch_mode(d) != "pm":
        return t
    return t.replace("毎朝、自動で新しくなります。", "毎日、自動で新しくなります（値段は15時すぎ）。").replace(
        "Updated automatically every morning.", "Updated automatically every day (prices after 15:00 JST).")


def embed_pages(d, figs):
    """全部の埋め込みの頁（日本語・英語）。返り: {相対パス: bytes}。見通しの無い日の図は、「きょうは出せない」と書いた頁にする（貼られた先を 404 にしない）。"""
    ver = d["jepx"]["latest_day"].replace("-", "") + d["eprx"]["latest_day"][8:]
    o = outlook_of(d)
    tw_set(d)
    L = simple_of(d) if o else None
    hm = areas = None
    if L:
        hm, areas = hm_data(d, L)
    gday, gtime = hm_of((o or {}).get("generated_at"))
    files = {}
    for lang in ("ja", "en"):
        J = lang == "ja"
        F = fig_sections(d, lang, figs, ver)
        base = PATH if J else PATH_EN
        e, j = d["eprx"], d["jepx"]
        wq = cmp_why(d, lang) if L else None
        for name, kind, title, desc, ref in embed_texts(lang, d, F):
            if kind == "area":
                c = ref
                src_line = ("（%s〔取引結果の速報値〕）" % eprx_credit.credit("ja") if J else " (%s Trading results, preliminary.)" % eprx_credit.credit("en"))
                note = (("縦の目盛りは0から始め、途中で切っていません。単位は円（1kW・30分あたり）。幅＝過去の試しで10回のうち約8回、実際の値が入った範囲です。見通しを出していないのは、過去の試しで幅が当たらなかったか、幅が広すぎる所です。管区は、北海道から九州の同じ順です。" +
                         ("下の段の棒は、売り手の申し込み ÷ 買う量です（点線＝1倍・目盛りは0〜%g倍）。" % WHY_BAR_MAX if (wq or {}).get(c) else "")) if J else
                        ("Each vertical scale starts at zero and is not broken. Unit: yen per 1 kW per 30 minutes. Range = where the actual value fell about 8 times in 10 in past tests. No outlook is shown where its range did not hold in past tests, or is too wide. Areas run in the same order, Hokkaido to Kyushu." +
                         (" The lower bars are offers ÷ volume sought (dotted line = 1×; scale 0 to %g×)." % WHY_BAR_MAX if (wq or {}).get(c) else "")))
                asof = ("データ: 需給調整市場は%sの分まで（速報値）。見通しは%s %sの計算。毎朝、自動で新しくなります。" % (dw(e["latest_day"], lang), md_ja(gday), gtime) if (L and gday) else
                        "データ: 需給調整市場は%sの分まで（速報値）。毎朝、自動で新しくなります。" % dw(e["latest_day"], lang)) if J else \
                       ("Data: balancing market up to %s (preliminary). Outlook calculated %s, %s. Updated automatically every morning." % (dw(e["latest_day"], lang), md_en(gday), gtime) if (L and gday) else
                        "Data: balancing market up to %s (preliminary). Updated automatically every morning." % dw(e["latest_day"], lang))
                if ahead_of(d):                          # 種類ごとに日が違う日: この1枚の種類の日付を書く
                    x1 = dw(code_day(d, c), lang)
                    asof = asof.replace(dw(e["latest_day"], lang), x1, 1) + ((" " if not J else "") + late_note(d, c, lang) if late_note(d, c, lang) else "")
                if L and hm and c in hm:
                    labs, L4 = cmp_kind(d, lang, L, c)[:2] if ahead_of(d) else cmp_labs(d, lang, L)
                    row = hm[c]
                    has = {m: any((row[k] or {}).get(m) for k in row if k != "all") for m in ("t", "w")}
                    data = dict(area_data_base(lang, o["made_on"]), codes=[c], hm={c: row}, qmax=WHY_BAR_MAX, cmpL=cmp_kind(d, lang, L, c)[2]["cmpL"] if ahead_of(d) else cmp_texts(lang, L4))
                    if wq and c in wq:
                        data["wq"] = {c: wq[c]}
                    inner = ('<div class="fl-cmp"></div>' + cmp_legend(lang, labs, bool(data.get("wq")), has["t"], has["w"], compact=True) +
                             '<noscript><p class="e-n">%s</p></noscript>' % esc("この図は、ページの中のプログラム（JavaScript）が描きます。" if J else "This chart is drawn by a small program in the page (JavaScript)."))
                    script = '<script type="application/json" id="fl-area-data">%s</script>\n<script>%s</script>\n' % (
                        json.dumps(_finite(data), ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", "<\\/"), embed_area_js(name))
                else:
                    inner = '<p class="e-n" style="font-size:.9rem">%s</p>' % esc(
                        "きょうは、この待機の種類の管区ごとの見通しを出していません（過去の試しで幅が当たらなかった、または、きょうの見通しがまだ出ていない日です）。最新の図は、下の「出典」のリンク先にあります。" if J else
                        "No area-by-area outlook is shown today for this type of standby (its range did not hold in past tests, or today's outlook is not out yet). The latest charts are on the page linked under “Source”.")
                    script = ""
                    note = ""
                files[embed_rel(lang, name)] = embed_page(lang, name, title, esc(PROD_HINT[c][0 if J else 1][:1].upper() + PROD_HINT[c][0 if J else 1][1:] + ("。" if J else ".")) + "<br>" + esc(pm_words(d, asof)), inner, note, src_line, script).encode("utf-8")
            else:
                x = F[ref]
                src_line = (" （%s〔取引結果の速報値〕）" % eprx_credit.credit("ja") if J else " (%s Trading results, preliminary.)" % eprx_credit.credit("en")) if ref[0] == "e" else \
                           (" （日本卸電力取引所（JEPX）公表の取引結果を、当社が集計）" if J else " (JEPX trading results, aggregated by ScienceX)")
                asof = ("データ: %s %sの分まで。毎朝、自動で新しくなります。" % (("需給調整市場" if ref[0] == "e" else "卸電力市場"), dw((e if ref[0] == "e" else j)["latest_day"], lang)) if J else
                        "Data: %s up to %s. Updated automatically every morning." % (("balancing market" if ref[0] == "e" else "wholesale electricity market"), dw((e if ref[0] == "e" else j)["latest_day"], lang)))
                img = '<div class="e-fig"><img src="%s/%s.svg?v=%s"%s alt="%s"></div>' % (base, ref, ver, svg_dims(figs[(lang, ref)]), esc(x["cap"]))
                files[embed_rel(lang, name)] = embed_page(lang, name, title, esc(desc) + "<br>" + esc(pm_words(d, asof)), img, "", src_line,
                                                          "<script>(function(){%s})();</script>\n" % (EMBED_HEIGHT_JS % json.dumps(name))).encode("utf-8")
    return files


HOW_CSS = """
.em-gain{list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px;margin:10px 0 0;padding:0;max-width:1024px}
.em-gain li{background:#fff;border:1px solid var(--border);border-top:4px solid #138A62;border-radius:12px;padding:12px 14px;line-height:1.7}
.em-gain b{display:block;color:var(--navy);margin-bottom:2px}
.em-ask{max-width:1024px;margin:14px 0 0;padding:12px 16px;background:#FFF7E6;border:1.5px solid #E7C98A;border-radius:12px;line-height:1.8}
.em-steps{max-width:860px;line-height:1.9;padding-left:1.4em}
.em-fig{margin:30px 0 0;padding-top:4px;border-top:1px solid var(--border);max-width:1024px}
.em-fig h3{margin-top:18px!important}
.em-prev{max-width:720px;border:1px dashed #C9CDD3;border-radius:10px;padding:6px;background:#fff}
.em-prev iframe{display:block;width:100%;border:0}
.em-code{max-width:720px}
.em-code pre{background:#0F1A33;color:#E8EEFB;border-radius:10px;padding:12px 14px;overflow-x:auto;font-size:.8rem;line-height:1.7;margin:8px 0 0;white-space:pre-wrap;word-break:break-all}
.em-code button{margin-top:8px}   /* ボタンの形は theme.css の「押すボタン」 */
"""
# 貼る側の頁に置く、高さを自動で合わせる台本（図の頁が送る {scixEmbed:1, height} だけを受け取り、送った iframe の高さだけを変える）
HOW_RESIZE = ("<script>window.addEventListener('message',function(e){var d=e.data;if(!d||d.scixEmbed!==1)return;var h=Number(d.height);if(!(h>0&&h<5000))return;"
              "var f=document.getElementsByTagName('iframe');for(var i=0;i<f.length;i++){if(f[i].contentWindow===e.source){f[i].style.height=Math.ceil(h)+'px';}}});</script>")
HOW_COPY = """<script>(function(){var bs=document.querySelectorAll('[data-copy]');Array.prototype.forEach.call(bs,function(b){b.addEventListener('click',function(){
  var el=document.getElementById(b.getAttribute('data-copy'));if(!el)return;var t=el.textContent,ok=b.getAttribute('data-ok'),was=b.textContent;
  function done(){b.textContent=ok;setTimeout(function(){b.textContent=was;},2000);}
  function sel(){try{var r=document.createRange();r.selectNodeContents(el);var s=window.getSelection();s.removeAllRanges();s.addRange(r);document.execCommand('copy');done();}catch(x){}}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(done,sel);}else{sel();}});});})();</script>"""


def embed_iframe_code(lang, name, title, h):
    return '<iframe src="%s" title="%s" width="100%%" height="%d" style="border:0;max-width:720px" loading="lazy"></iframe>' % (
        embed_url(lang, name), title + ("（サイエンスエックス 市場ノート 見通し）" if lang == "ja" else " (ScienceX Market Notes: Daily Outlook)"), h)


def embed_howto(d, figs, lang):
    """貼り方の頁（検索に出す・日本語と英語）。相手の得を先に書き、図ごとに見本（生の埋め込み頁）と貼るコードを置く。"""
    J = lang == "ja"
    ver = d["jepx"]["latest_day"].replace("-", "") + d["eprx"]["latest_day"][8:]
    F = fig_sections(d, lang, figs, ver)
    path, other = (HOW, HOW_EN) if J else (HOW_EN, HOW)
    if J:
        title = "市場ノートの図を自分のサイトに貼る｜無料・毎朝自動更新｜サイエンスエックス"
        desc = ("サイエンスエックスの市場ノート「見通し」の図（需給調整市場の管区ごとの図・卸電力市場 JEPX の図）を、無料で自分のサイト・ブログ・社内の頁に貼れます。"
                "毎朝、公表データから自動で新しくなります。貼るコードと見本つき。")
        name, label, h1 = "図を自分のサイトに貼る", "無料・毎朝自動で新しくなる", "市場ノートの図を、自分のサイトに貼れます"
        one = ("需給調整市場の管区ごとの図と、卸電力市場（JEPX）の図を、コードを1行貼るだけで、自分のサイト・ブログ・社内の頁に載せられます。登録も申し込みも要りません。"
               "図は毎朝、公表データから自動で新しくなるので、貼ったあとの更新の手間はありません。")
        crumbs = bmd.nav_crumbs([("ホーム", "/"), ("市場ノート", "/research"), ("見通し", PATH), (name, path)])
        heads = ["貼ると、こうなります", "貼り方（3ステップ）", "貼れる図の一覧（見本とコード）", "高さを自動で合わせる（任意）", "ご利用にあたって"]
        gains = [("無料です", "登録も申し込みも要りません。コードを貼るだけです。"),
                 ("毎朝、自動で新しくなります", "公表データを毎朝取り直して図を作り直します。貼ったあとの更新作業は要りません。"),
                 ("幅に合わせて伸び縮みします", "スマートフォンから大きな画面まで、貼った場所の幅に合わせて表示します。"),
                 ("数字の出どころと日付つきです", "図の下に、データの出どころ（電力需給調整力取引所・日本卸電力取引所）と、データが何日の分までかを載せています。")]
        ask = "お願いは1つだけです。図の下の「出典: サイエンスエックス 市場ノート 見通し」のリンクを、消さずに残してください。"
        steps = ["下の一覧から、載せたい図を選びます。見本は、そのままの動きです（管区に触れると数字が出ます）。",
                 "図の下の「コードをコピー」を押して、貼るコード（iframe）をコピーします。",
                 "自分のサイトの頁の HTML に貼ります。WordPress なら「カスタム HTML」のブロックに、ほかのサービスでも「HTML を埋め込む」欄に貼れます。"]
        step_note = "iframe を使えないサービスには、貼れません。その場合は、図の元の頁へのリンクを載せてください。"
        autoh = ("貼るコードの高さは、最も狭い画面でも切れない値にしてあります。ぴったり合わせたい場合は、貼る頁に次の短いコードを1回だけ足してください。"
                 "図の頁が送ってくる高さを受け取って、iframe の高さを合わせます（高さ以外は何も変えません）。")
        terms = ["図の中身は、変えずにお使いください。出典のリンクは消さないでください。",
                 "需給調整市場の数字は、%sした物です。卸電力市場の数字は、日本卸電力取引所（JEPX）が公表したデータを、サイエンスエックスが集計した物です。需給調整市場の数字は" % eprx_credit.credit("ja") + "速報値で、月が終わると変わることがあります。",
                 "見通しは、過去の試しで幅が当たっている物だけを出す参考の値で、将来を約束する物ではありません。投資や取引の判断は、ご自身でお願いします。",
                 "貼った先の頁のレイアウトが崩れる、図が出ないなどの場合は、お問い合わせください。貼ったことを教えていただけると、とても助かります。"]
        ctrl = ("コードをコピー", "コピーしました")
        contact = ("お問い合わせ", "/contact")
        seeflash = "図の元の頁（見通し）を見る"
        mkp = ("いま売りに出ている蓄電所の案件は、蓄電所マーケットで登録なしで一覧できます（価格と資料は無料の登録のあと）。", "https://dealroom.scix.co.jp/", "蓄電所マーケットで案件を見る")
        footer = bmd.FOOTER
        sect_lab = "図の埋め込み"
    else:
        title = "Embed Japan Power Market Charts Free: EPRX, JEPX | ScienceX"
        desc = ("Put charts of Japan's balancing market by area and JEPX wholesale prices on your site for free. "
                "Updated each morning.")
        name, label, h1 = "Put the charts on your site", "Free, and updated automatically every morning", "Put our market charts on your own site"
        one = ("Put charts of Japan's balancing market by area and the JEPX wholesale electricity market on your own site, blog or intranet page with one line of code. "
               "No sign-up and no application. The charts rebuild themselves every morning from published data, so there is nothing to maintain after you paste them.")
        crumbs = bmd.nav_crumbs([("Home", "/en"), ("Market Notes", "/en/research"), ("Daily Outlook", PATH_EN), (name, path)])
        heads = ["What you get", "How to add a chart (3 steps)", "Charts you can embed (live samples and code)", "Fit the height automatically (optional)", "Terms of use"]
        gains = [("Free", "No sign-up and no application. Just paste the code."),
                 ("Updated automatically every morning", "We re-fetch published data every morning and rebuild the charts. You do not need to update anything."),
                 ("Fits the width", "From a phone to a wide screen, the chart fills the width of the place where you paste it."),
                 ("Sources and dates on every chart", "Under each chart: where the data comes from (EPRX and JEPX) and the date it runs up to.")]
        ask = "We ask for one thing only: please leave the link under each chart, “Source: ScienceX, Battery Storage Market Notes: Daily Outlook”, in place."
        steps = ["Pick a chart from the list below. The samples behave exactly as they will on your site (hover or tap an area to see its figures).",
                 "Press “Copy code” under the chart to copy the embed code (an iframe).",
                 "Paste it into the HTML of your page. In WordPress, use a “Custom HTML” block; other services have an “embed HTML” field."]
        step_note = "If your service does not allow iframes, the chart cannot be embedded; please link to the Daily Outlook page instead."
        autoh = ("The height in the code is set so that nothing is cut off even on the narrowest screens. To make it fit exactly, add this short snippet once to your page. "
                 "It receives the height that the chart page sends and sets the iframe's height (it changes nothing else).")
        terms = ["Please use the charts as they are, and keep the source link.",
                 "Balancing market figures: " + eprx_credit.credit("en") + " Wholesale electricity figures are ScienceX's aggregation of data published by JEPX. Balancing market figures are preliminary and can change after the month ends.",
                 "The outlook shows only ranges that held in past tests. It is reference information, not a promise about the future, and not advice for investment or trading.",
                 "If the layout breaks or a chart does not appear on your page, please contact us. We would also be glad to hear that you have put a chart on your site."]
        ctrl = ("Copy code", "Copied")
        contact = ("Contact", "/en/contact")
        seeflash = "See the Daily Outlook page the charts come from"
        mkp = ("Battery storage projects for sale in Japan are listed on our marketplace; browse without signing up (prices and documents after free registration).", "https://dealroom.scix.co.jp/en", "See projects for sale")
        footer = bmd.EN_FOOTER
        sect_lab = "Embedding charts"
    # 図ごとの札（見本＋コード）
    cards = []
    for nm, kind, ttl, dsc, ref in embed_texts(lang, d, F):
        h = embed_height(kind, ref, figs, lang)
        code = embed_iframe_code(lang, nm, ttl, h)
        cards.append(('<div class="em-fig" id="%s"><h3>%s</h3><p>%s</p><div class="em-prev"><iframe src="%s" title="%s" width="100%%" height="%d" loading="lazy" style="height:%dpx"></iframe></div>'
                      '<div class="em-code"><pre id="code-%s"><code>%s</code></pre><button type="button" data-copy="code-%s" data-ok="%s">%s</button></div></div>') % (
            nm, esc(ttl), esc(dsc), embed_url(lang, nm, False), esc(ttl), h, h, nm, esc(code), nm, esc(ctrl[1]), esc(ctrl[0])))
    snippet = ("<script>\nwindow.addEventListener('message', function (e) {\n  var d = e.data;\n  if (!d || d.scixEmbed !== 1) return;\n  var h = Number(d.height);\n  if (!(h > 0 && h < 5000)) return;\n"
               "  var f = document.getElementsByTagName('iframe');\n  for (var i = 0; i < f.length; i++) {\n    if (f[i].contentWindow === e.source) f[i].style.height = Math.ceil(h) + 'px';\n  }\n});\n</script>")
    bodies = [
        '<ul class="em-gain">%s</ul>\n<p class="em-ask">%s</p>' % ("".join("<li><b>%s</b>%s</li>" % (esc(a), esc(b)) for a, b in gains), esc(ask)),
        '<ol class="em-steps">%s</ol>\n<p class="md-note">%s <a href="%s">%s</a></p>' % ("".join("<li>%s</li>" % esc(s) for s in steps), esc(step_note),
                                                                                    PATH if J else PATH_EN, esc(seeflash)),
        "\n".join(cards),
        '<p>%s</p>\n<div class="em-code"><pre id="code-resize"><code>%s</code></pre><button type="button" data-copy="code-resize" data-ok="%s">%s</button></div>' % (esc(autoh), esc(snippet), esc(ctrl[1]), esc(ctrl[0])),
        '<ul>%s</ul>\n<p class="md-note"><a href="%s">%s</a></p>' % ("".join("<li>%s</li>" % esc(t) for t in terms), contact[1], esc(contact[0])),
    ]
    toc = "".join('<li><a class="fl-t" href="#s%d"><b>%d</b>%s</a></li>' % (i, i, esc(h)) for i, h in enumerate(heads, 1))
    hero = ('<section class="hero"><div class="container">\n  <div class="section-label">%s</div>\n  <h1>%s</h1>\n  <p class="fl-one">%s</p>\n  <ul class="fl-toc" aria-label="%s">%s</ul>\n</div></section>') % (
        esc(label), esc(h1), esc(one), esc("このページの段" if J else "Sections on this page"), toc)
    sections = "\n".join('<section class="md" id="s%d"><div class="container rp-body">\n<div class="section-label">%02d</div>\n<h2 class="md-h">%s</h2>\n%s\n</div></section>' % (
        i, i, esc(h), b) for i, (h, b) in enumerate(zip(heads, bodies), 1))
    mk = '<div class="fl-mk"><p>%s</p><a class="btn-primary" href="%s" data-cta="body" data-cta-target="market">%s</a></div>' % (esc(mkp[0]), mkp[1], esc(mkp[2]))
    body = "%s\n%s\n%s\n<section class=\"md\"><div class=\"container rp-body\">%s</div></section>\n%s\n%s\n%s\n</body>\n</html>\n" % (crumbs, hero, sections, mk, HOW_RESIZE, HOW_COPY, footer)
    cr = bmd.crumbs([("ホーム", BASE + "/"), ("市場ノート", BASE + "/research"), ("見通し", BASE + PATH), (name, BASE + path)] if J else
                    [("Home", BASE + "/en"), ("Market Notes", BASE + "/en/research"), ("Daily Outlook", BASE + PATH_EN), (name, BASE + path)])
    org, pub = (bmd.ORG, brp.PUBLISHER) if J else (brp.EN_ORG, brp.EN_PUBLISHER)
    page = {"@context": "https://schema.org", "@type": "WebPage", "@id": BASE + path + "#webpage", "url": BASE + path, "name": title, "description": desc,
            "inLanguage": lang, "publisher": pub, "datePublished": HOW_DAY, "dateModified": HOW_DAY,
            "isPartOf": {"@type": "WebPage", "url": BASE + (PATH if J else PATH_EN)}}
    js = "\n".join(bmd.ld(x) for x in (page, cr))
    if J:
        h = brp.page_head(title, desc, path, js, other)
    else:
        h = brp.page_head_en(title, desc, path, js, other)
    h = h.replace("</style>", CSS + SCSS + NCSS + HOW_CSS + "</style>", 1)
    core = body.split(footer)[0]
    return h + body, core


# 毎朝の束（作業域の bin/market_why_events.py ほか）が書く文のうち、素人が止まる所を、頁を組む時に言い換える（2026-12-20 素人の目・第2便）。
# 数字・日付・管区・確かさの印は変えない。束の元の文はそのまま（束は毎朝の回が書く）。一致しない日は何もしない。
_APO = r"(?:'|&#x27;|&#39;)"
FLASH_PLAIN_JA = [
    (re.compile(r"が、また動ける予定です"), "が、止まっていた期間を終えて、また動ける予定です"),
    (re.compile(r"の電気が(\d+(?:\.\d+)?円)を超え"), r"の電気の値段（1kWh あたり）が\1を超え"),
    (re.compile(r"余裕（広域予備率）が10%を切る30分が、1日48回のうち(\d+)回から(\d+)回に増えます"), r"余裕（広域予備率＝使う電気に対する発電の余りの割合）が10%を切る30分が、1日48個のうち\1個から\2個に増えます"),
    (re.compile(r"の必要量に、小さい方の数字を使う決まりです"), "の必要量が、小さい方の版に替わる決まりです"),
    (re.compile(r"確かめた大きさ: "), "過去のデータでの大きさ: "),
    (re.compile(r"偶然でも出る大きさでした"), "たまたま出た差と見分けられない大きさでした"),
    (re.compile(r"足し引き（あす: ([\d.]+円)→([\d.]+円)）"), r"足し引き（あす: 足す前 \1 → 足した後 \2）"),
    (re.compile(r"この値段は、[^。<>]{1,10}にある発電所や蓄電池の申し込みのうち、買われた分の平均です。"), ""),     # 頭の説明に1回だけ書いた（管区ごとの箱では繰り返さない）
]
FLASH_PLAIN_EN = [
    (re.compile(r"([A-Z][a-z]+)" + _APO + r"s power was above ([\d.]+) yen"), r"\1's electricity price was above \2 yen per kWh"),
    (re.compile(r"Measured size: "), "Size seen in past data: "),
    (re.compile(r"within the range of chance"), "too small to tell apart from chance"),
    (re.compile(r" It is the average price of the offers bought from power plants and batteries located there\."), ""),   # 頭の説明に1回だけ書いた
    (re.compile(r"the rules switch the required volume for tertiary reserve 2 to the smaller figure"), "the rules switch the required volume for tertiary reserve 2 to the smaller of its two versions"),
]
# 同じ注は最初の1回だけ（停止の予定の1行ごとに繰り返さない）
FLASH_ONCE_JA = ["（発電情報公開システム＝発電所の停止の届け出の公開）"]


def flash_plain(html, lang):
    """頁の字を言い換える（上の表）。FLASH_ONCE は最初の1回だけ残す。"""
    for pat, new in (FLASH_PLAIN_JA if lang == "ja" else FLASH_PLAIN_EN):
        html = pat.sub(new, html)
    if lang == "ja":
        for note in FLASH_ONCE_JA:
            i = html.find(note)
            if i >= 0:
                html = html[:i + len(note)] + html[i + len(note):].replace(note, "")
    return html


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
            print("NG 入力の%sの最新の受渡日 %s が、焼いてあるページ（%s）より古い＝書かない" % (k_in, d[k_in]["latest_day"], cur[k_cur]))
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
    c56map_refresh()                                  # 管区ごとの売上の地図（COLUMN 56 の図1）を、出せるデータ.json の最後の月で作り直す
    figs, ferr = load_figs(d)
    if not figs:
        print("NG " + ferr + "（何も書かない）")
        return 2
    dd = dict(d, made_on=modified, _made_on=d["made_on"])
    try:
        ja, mv_ja, w, core_ja = render(dd, "ja", modified, latest_issue, figs)
        en, mv_en, _, core_en = render(dd, "en", modified, latest_issue_en, figs)
    except Exception as ex:  # noqa: BLE001
        if not ahead_of(dd):
            raise
        print("注: 先に届いた種類の分を頁に入れられなかった＝全部の種類がそろった日までで焼く: %s" % str(ex)[:200])
        d, dd = drop_ahead(d), drop_ahead(dd)
        ja, mv_ja, w, core_ja = render(dd, "ja", modified, latest_issue, figs)
        en, mv_en, _, core_en = render(dd, "en", modified, latest_issue_en, figs)
    ja, en = flash_plain(ja, "ja"), flash_plain(en, "en")
    base_json = json.dumps({k: v for k, v in d.items() if k != "outlook"}, ensure_ascii=False)   # 見通しの節は頁に出す物だけを下の core で見る
    hits = safety([core_ja, base_json]) + safety([core_en], brp.FORBIDDEN_EN)
    if hits and simple_of(dd):                       # 見通しの節に当たったら、見通しなしの頁で焼き直す（速報そのものは止めない）
        ja2, _, _, cj2 = render(dd, "ja", modified, latest_issue, figs, outlook=False)
        en2, _, _, ce2 = render(dd, "en", modified, latest_issue_en, figs, outlook=False)
        ja2, en2 = flash_plain(ja2, "ja"), flash_plain(en2, "en")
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
        rel = "%sresearch/flash/%s" % ("" if lang == "ja" else "en/", WHY_CSV)                 # 管区ごとの値段の訳の数字（無い日は見出しと注だけ）
        if why_of(dd) or os.path.isfile(os.path.join(ROOT, rel)):
            files[rel] = why_csv(dd, lang)
        rel = "%sresearch/flash/%s" % ("" if lang == "ja" else "en/", OUTAGE_CSV)             # 発電所の停止の一覧（図に出した号機に印・無い日は出典と注だけ）
        if simple_of(dd) or os.path.isfile(os.path.join(ROOT, rel)):
            files[rel] = outage_csv(dd, lang)
    try:                                              # 図の埋め込みの頁と貼り方の頁（速報の頁そのものは、ここで失敗しても止めない）
        try:
            emb, cores = embed_pages(dd, figs), {}
        except Exception as ex:  # noqa: BLE001
            if not ahead_of(dd):
                raise
            print("注: 先に届いた種類の分を埋め込みの頁に入れられなかった＝全部の種類がそろった日までで焼く: %s" % str(ex)[:200])
            emb, cores = embed_pages(drop_ahead(dd), figs), {}
        for lang in ("ja", "en"):
            how, how_core = embed_howto(dd, figs, lang)
            emb["%sresearch/embed.html" % ("" if lang == "ja" else "en/")] = how.encode("utf-8")
            cores["%sresearch/embed.html" % ("" if lang == "ja" else "en/")] = how_core        # 下の帯（会社の住所）は検査の相手にしない
        bad = [(rel, safety([cores.get(rel) or b.decode("utf-8")], brp.FORBIDDEN if not rel.startswith("en/") else brp.FORBIDDEN_EN)) for rel, b in sorted(emb.items())]
        bad = [(rel, h) for rel, h in bad if h]
        if bad:
            print("NG 埋め込みの頁に公開してはいけない語がある。埋め込みは書かない: " + "／".join("%s %s" % (rel, "・".join(h)) for rel, h in bad))
        else:
            files.update(emb)
    except Exception as ex:  # noqa: BLE001
        print("NG 埋め込みの頁を作れなかった（前の版のまま・速報の頁は書く）: %s" % str(ex)[:200])
    sm2 = sitemap_rows(sm, modified)
    if sm2 != sm:
        files["sitemap.xml"] = sm2.encode("utf-8")
    changed = []
    for rel, data in sorted(files.items()):
        data = pm_page(dd, rel, data)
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
