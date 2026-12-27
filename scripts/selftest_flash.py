#!/usr/bin/env python3
"""build_flash.py（市場ノート 見通しの頁＝毎朝の頁）の自己試験。合成の数字と空の図だけで焼く（本物の数字・リポジトリの頁・ネットは読まない）。
    python3 scripts/selftest_flash.py
見る事（2026-11-24 中島「グラフにしてくれないと読まない。先週じゃなくて、当月の動きを１日から全部出して。月報と同じく、需給調整が先頭だよね。」・
2026-11-29 中島「表は使わない。全部グラフ（形は任せる）にして」）:
  節の並びが きょうの要点 → 管区を並べて見る → 全国の流れ → 卸電気 →（見通しの段がある日）予定と材料 → 見通しの決め方 → コラム → データの時点／
  番号の札と目次が節と同じ順／表は0／頁に出す作ってある図は4枚（e4・e5・e6・j4。卸電気の毎日の動きは、頁の台本が10エリアの小さな図で描く）／報道発表の道具が「今月の動き3つ」を読める／
  台本に渡す数字（fl-area-data）が入力のまま・出していない見通しは入れない／月の初め・前月なし・一次オフラインなし・材料の欠けた日でも落ちない／
  図や日ごとの数字の無い入力は焼かない／「1日と今月の動き」の段（flash_mid・棚が無い日・管区の実績が遅れた日・月の初め）。"""
from __future__ import annotations  # launchd の python3 は 3.9

import contextlib
import copy
import datetime
import html as htmllib
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_flash as b  # noqa: E402
import flash_mid as fm  # noqa: E402

CODES = [("1-0", "一次調整力"), ("1-1", "一次調整力（オフライン枠）"), ("2-1", "二次調整力①"), ("2-2", "二次調整力②"),
         ("3-1", "三次調整力①"), ("3-2", "三次調整力②"), ("4-0", "複合商品")]
ORDER = ["today", "outlook", "national", "jepx", "columns", "asof"]                                  # 見通しの段の無い日
ORDER_S = ["today", "outlook", "national", "jepx", "schedule", "accuracy", "columns", "asof"]       # 見通しの段がある日
SHOWN_FIGS = ["e4", "e5", "e6", "j4"]                                   # 頁に <img> で出す作ってある図（ほかの7枚は数字の1文だけ使う）
TITLES = {  # 題・説明・h1（render の中の文字列と同じ＝変えたら試験も直す）
    ("ja", "old"): ("市場ノート 見通し｜需給調整市場・卸電気を毎朝更新｜サイエンスエックス",
                    "需給調整市場（EPRX）と卸電気（JEPX）の最新の数字を、公表データを毎朝取り直して出します。今月1日からの毎日の動きを月号と同じ図で、"
                    "7商品の応札倍率と平均落札価格、システムプライスと9エリアの平均価格と4時間の値差を、今月ここまで・最新の1日・前月（全日）の表で比べます。出典つき、CSV あり。"),
    ("ja", "v2"): ("需給調整市場の価格推移と応札倍率｜電力市場価格（JEPX）も毎日更新｜サイエンスエックス",
                   "需給調整市場（EPRX）の商品ごとの平均落札価格と応札倍率、卸電力市場（JEPX）のエリア価格と4時間の値差を、公表データから毎日取り直して出します。"
                   "今月1日からの価格推移を、今月ここまで・前月（全日）と図と表で比べます。速報値・出典つき、CSV あり。"),
    ("ja", "v2o"): ("需給調整市場の見通しと価格推移｜電力市場価格（JEPX）も毎日更新｜サイエンスエックス",
                    "需給調整市場（EPRX）の落札価格の見通し（あすと、これから1〜4週間）を、商品ごと・管区ごとに毎日出します。"
                    "平均落札価格・応札倍率の推移、電力市場価格（JEPX のエリア価格）と4時間の値差も、公表データから毎日更新。出典つき、CSV あり。"),
    ("en", "old"): ("Daily Outlook: Japan EPRX and JEPX figures | ScienceX",
                    "Japan's latest EPRX balancing and JEPX wholesale figures, re-fetched every morning: daily charts from the 1st of the month in the same format as the "
                    "monthly issue, plus tables for the month so far, the latest day and last month."),
    ("en", "v2o"): ("Japan Balancing Market Outlook by Area: EPRX, JEPX | ScienceX",
                    "Outlook for Japan's EPRX balancing market prices by product and area, for tomorrow and 1–4 weeks ahead, plus daily EPRX "
                    "and JEPX figures. Sources and CSV."),
}
H1 = {"ja": "<h1>蓄電所の市場ノート 見通し</h1>", "en": "<h1>Battery Storage Market Notes: Daily Outlook</h1>"}
SVG = b'<?xml version="1.0"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="100pt" height="50pt" viewBox="0 0 100 50"></svg>\n'


def days(ym, n):
    return ["%s-%02d" % (ym, i) for i in range(1, n + 1)]


def make(e_month="2026-11", e_days=23, j_month="2026-11", j_days=24, prev=True, offline=True):
    """合成の入力（bin/market_flash.py の latest.json と同じ形）。値は日と商品で変える（最大・最小が決まるように）。"""
    areas = lambda k: {a: {"avg": 20.0 + i + k, "s4": 10.0 + i - k, "s2": 12.0, "max": 60.0} for i, a in enumerate(b.AREAS)}  # noqa: E731
    pm = lambda ym: "%04d-%02d" % (int(ym[:4]) - (ym[5:] == "01"), 12 if ym[5:] == "01" else int(ym[5:]) - 1)  # noqa: E731

    def rows(k):
        return [{"code": c, "name": n, "ratio": None if (c == "1-1" and not offline) else 90.0 + 10 * i + k, "award": 70.0,
                 "price": None if (c == "1-1" and not offline) else 2.0 + i + k / 10.0, "komas": 48} for i, (c, n) in enumerate(CODES)]

    jd = [{"date": x, "areas": {a: {"avg": v["avg"], "s4": v["s4"]} for a, v in areas(n % 5).items()}}
          for n, x in enumerate((days(pm(j_month), 28) if prev else []) + days(j_month, j_days))]
    ed = [{"date": x, "rows": {r["code"]: {"ratio": r["ratio"], "award": r["award"], "price": r["price"]} for r in rows(n % 7)}} for n, x in enumerate(days(e_month, e_days))]
    j = {"ok": True, "latest_day": days(j_month, j_days)[-1], "month": j_month, "files": {},
         "mtd": {"from": j_month + "-01", "to": days(j_month, j_days)[-1], "days": j_days, "areas": areas(0), "curve": {a: [10.0 + (k % 24) for k in range(48)] for a in b.AREAS}},
         "day": {"date": days(j_month, j_days)[-1], "areas": areas(1)},
         "prev": {"month": pm(j_month), "days": 28, "days_in_month": 28, "areas": areas(2)} if prev else None, "daily": jd}
    e = {"ok": True, "basis": "速報値", "latest_day": days(e_month, e_days)[-1], "month": e_month, "fetched": "2026-11-24",
         "mtd": {"from": e_month + "-01", "to": days(e_month, e_days)[-1], "days": e_days, "rows": rows(0)},
         "day": {"date": days(e_month, e_days)[-1], "rows": rows(1)},
         "prev": {"month": pm(e_month), "days": 28, "days_in_month": 28, "rows": rows(2)} if prev else None, "daily": ed,
         "detail": {"hourly": {c: [1.0 + (h % 12) for h in range(24)] for c, _ in CODES},
                    "by_area": {c: {a: {"avg_price": 1.0 + i} for i, a in enumerate(b.AREAS[1:])} for c, _ in CODES},
                    "rate_slot_area": {c: {a: [50.0] * 48 for a in b.AREAS[1:]} for c, _ in CODES}, "slot_days": e_days}}
    return {"schema": 1, "made_on": "2026-11-24", "jepx": j, "eprx": e, "weeks": [],
            "figs": {"ok": True, "format": "svg", "names": list(b.FIG_NAMES), "langs": ["ja", "en"],
                     "for": {"jepx_day": j["latest_day"], "eprx_day": e["latest_day"]}}}


def figs(outlook=()):
    return {(lang, n): SVG for lang in ("ja", "en") for n in list(b.FIG_NAMES) + list(outlook)}


def make_outlook(made_on="2026-11-24", weather=True, outages=True):
    """合成の見通し（bin/market_flash.py の latest.json の outlook と同じ形）。"""
    D = datetime.date.fromisoformat(made_on)
    day = lambda k: (D + datetime.timedelta(days=k)).isoformat()  # noqa: E731
    names = dict(CODES)
    daily = {}
    for i, (c, _) in enumerate(CODES):
        lv = 2.0 + i * 0.5
        daily[c] = {"recent": [{"date": day(k - 27), "price": lv + (k % 3) * 0.1, "req": 1000.0 + i * 100} for k in range(28)],
                    "fcst": [{"date": day(h), "h": h, "dow": (D + datetime.timedelta(days=h)).weekday(), "holiday": (D + datetime.timedelta(days=h)).weekday() >= 5,
                              "price": {"mid": lv - (1.0 if (c == "3-2" and (D + datetime.timedelta(days=h)).weekday() >= 5) else 0.0), "lo80": lv * 0.8, "hi80": lv * 1.2,
                                        "lo50": lv * 0.9, "hi50": lv * 1.1, "base": lv},
                              "req": {"mid": 1010.0 + i * 100, "lo80": 900.0, "hi80": 1100.0, "basis": "table"}} for h in range(1, 8)],
                    "method": {"price": "level7", "base": "level7", "base_ja": "直近7日の平均", "adj": ["cal_off"] if c == "3-2" else [], "why": "…",
                               "adj_labels": [{"key": "cal_off", "label": "休日（土日・祝日）", "label_en": "Weekends and holidays"}] if c == "3-2" else [],
                               "req": "table", "req_adj": [], "req_why": "…"},
                    "skill": {"window": "2026-05-11..2026-11-23", "n": 190, "mae": [0.3 + h / 100 for h in range(7)], "mae_base": [0.3] * 7,
                              "mae_naive": [0.35 + h / 100 for h in range(7)], "cover80": [0.8] * 7, "cover50": [0.55] * 7, "level": lv}}
    ctx = {"calendar": [{"date": day(k), "dow": (D + datetime.timedelta(days=k)).weekday(), "holiday": (D + datetime.timedelta(days=k)).weekday() >= 5, "name": ""} for k in range(14)],
           "holidays": [], "need": {"1-0": {"now": 1500.0, "next7": 1480.0, "change": {"date": day(3), "from": 1500.0, "to": 1475.0, "diff_mw": -25.0, "pct": -1.7}}},
           "need_next_change": {"code": "3-2", "published": day(-2), "effective_from": day(3), "what": "…"},
           "events": [{"id": "need-main-x", "date": day(3), "title": "必要量の表の月替わりで買う量が変わる", "what": "9エリア合計のコマ平均が変わる", "kind": "need",
                       "source_title": "EPRX 調整力必要量", "source_url": "https://www.eprx.or.jp/information/requirements_table.php"},
                      {"id": "bad", "date": day(5), "title": "売主の都合で止まる", "what": "x", "kind": "other", "source_title": "x", "source_url": "https://example.org/"}],
           "seat": {a: {"q": 50.0, "full_share_mtd": 0.5, "p_mtd": 3.0, "r_mtd": 0.3, "cap": 10.0} for a in b.AREAS9}, "seat_window": {"from": made_on[:8] + "01", "to": made_on},
           "reserve": {"ahead2": [{"date": day(1), "areas": {a: {"n_lt10": 3, "min": 8.0, "n_slots": 48} for a in b.AREAS9}}], "made_at": made_on + "T11:00:00+09:00"}}
    miss = {}
    if weather:
        ctx["weather"] = {a: [{"date": day(h), "weather": "くもり", "pop": 30, "tmax": 10, "tmin": 2, "tmax_norm": 9.0, "tmin_norm": 1.0} for h in range(1, 8)] for a in b.AREAS9}
        ctx["weather_made_at"] = made_on + "T11:07:00+09:00"
    else:
        miss["weather"] = "古い"
    if outages:
        ctx["outages"] = {"daily": [{"date": day(k), "火力": 40000.0, "揚水": 6000.0, "原子力": 20000.0} for k in range(-7, 15)], "made_at": made_on + "T11:02:00+09:00",
                          "big": [{"plant": "ある揚水発電所", "unit": "1号機", "mw": 300.0, "area": "関西", "fuel": "揚水", "kind": "計画停止", "start": day(1), "end_planned": day(9), "change": "starting"},
                                  {"plant": "ある火力発電所", "unit": "2号機", "mw": 500.0, "area": "東京", "fuel": "火力", "kind": "計画停止", "start": day(-20), "end_planned": day(2), "change": "ending"}]}
    else:
        miss["outages"] = "古い"
    tested = [{"key": "cal_off", "label": "休日（土日・祝日）", "code": c, "y": "price", "result": "効いた" if c == "3-2" else "効かなかった", "detail": "…", "used": c == "3-2",
               "numbers": {"base_half": [0.4, 0.38], "cand_half": [0.41, 0.37], "base_avg": 0.39, "cand_avg": 0.39}} for c, _ in CODES] + \
             [{"key": "wx_tmax", "label": "最高気温（全国）", "code": "1-0", "y": "price", "result": "効かなかった", "detail": "…", "used": False,
               "numbers": {"base_half": [0.4, 0.38], "cand_half": [0.41, 0.37]}},
              {"key": "t2_off", "label": "三次②の跳ねる日: 休日かどうか", "code": "3-2", "y": "spike", "result": "効かなかった", "detail": "…", "used": False, "numbers": {"brier_half": [0.12, 0.2]}},
              {"key": "new_unknown", "label": "英語の名前がまだ無い材料", "code": "1-0", "y": "price", "result": "効かなかった", "detail": "…", "used": False, "numbers": {}}]
    o4 = {c: [{"date": day(k - 29), "kind": "test", "actual": 2.5, "mid": 2.4, "lo80": 2.0, "hi80": 2.9, "lo50": 2.2, "hi50": 2.6} for k in range(30)] for c in ("1-0", "3-2")}
    return {"ok": True, "made_on": made_on, "generated_at": made_on + "T11:17:44+09:00", "basis": {}, "codes": [c for c, _ in CODES], "names": names, "daily": daily,
            "area": {c: {a: {"recent7": 2.0, "fcst7": {"mid": 2.0, "lo80": 1.5, "hi80": 3.0}} for a in b.AREAS9} for c, _ in CODES},
            "area_skill": {c: {"cover80": 0.8, "mae": 0.7, "n": 1700} for c, _ in CODES}, "tert2": None, "tert2_tested": {"threshold": 5.0, "base_rate": 0.2, "base_brier_half": [0.11, 0.23]},
            "track": {"since": None, "n": 0, "summary": {}}, "tested": tested, "context": ctx, "missing": miss,
            "sources": [{"key": k, "name": "出典%s" % k, "url": "https://example.org/%s" % k} for k in ("eprx", "need", "calendar", "wx_fcst", "wx_normal", "wx_obs", "jepx", "outages", "reserve")],
            "news": [], "o4": {"codes": o4, "kinds": ["test"]}}


def with_outlook(d, **kw):
    x = copy.deepcopy(d)
    x["schema"] = 2
    x["outlook"] = make_outlook(x["made_on"], **kw)
    x["figs"]["outlook"] = list(b.OFIG_NAMES)
    return x


def sec(html, sid):
    """1つの節（<section class="md" id=…>）の中身。"""
    return html.split('<section class="md" id="%s">' % sid)[1].split('<section class="md" id="')[0].split('<script type="application/json"')[0]


def page_data(html):
    return json.loads(re.search(r'<script type="application/json" id="fl-area-data">(.*?)</script>', html, re.S).group(1))


def body_of(h):
    return h.split("<body")[1]


def no_none(h, why=""):
    bd = body_of(h)
    assert "None" not in bd and "nan" not in bd.lower().replace("finance", ""), why


def head_of(html):
    """頭（hero）と、「くわしく」の頭（時点の札・目次）。2026-12-08 から時点の札は「くわしく」の中。"""
    h = re.split(r'<section class="hero[^"]*"[^>]*>', html)[1].split("</section>")[0]
    if '<details class="fl-more" id="more">' in html:
        h += html.split('<details class="fl-more" id="more">')[1].split('<section class="md" id="')[0]
    return h


def check_page(html, lang, d, order=None):
    """どの日の頁にも言える事: 節の順・番号の札・目次・h1・表が0・頁に出す図・データの時点の並び・台本の数字の欄。"""
    order = order or ORDER
    J = lang == "ja"
    ids = re.findall(r'<section class="md" id="([^"]+)">', html)
    assert ids == order, ids
    labels = re.findall(r'<section class="md" id="[^"]+"><div class="container rp-body">\s*<div class="section-label">(\d\d)</div>', html)
    assert labels == ["%02d" % i for i in range(1, len(order) + 1)], labels
    hero = re.split(r'<section class="hero[^"]*"[^>]*>', html)[1].split("</div></section>")[0]
    # 2026-12-15 中島「ヘッダーが厚すぎでNotePCではいらない」: ひと目での段がある頁の頭は名前と更新の日時の1段だけ（1文の説明は置かない）
    assert len(re.findall(r'<section class="hero', html)) == 1 and ('class="fl-one"' not in hero if 'id="easy"' in html else 'class="fl-one"' in hero), "頭の形"
    assert 'id="easy"' not in html or '<section class="hero fl-hz" id="flhero">' in html, "ひと目での頁の頭は1段（fl-hz）"
    # 頭は「ひと目で」（あす・1週間・先月・管区の違い）、時点の札・目次・節は「くわしく」の中
    # （2026-12-08 中島「ほとんどは簡単にみて明日、１週間、先月の結果と数日先の予測、管区の違いを見たい。あとはマニアックな人」）
    assert html.count('id="easy"') == 1 and html.count('<details class="fl-more" id="more">') == 1, "ひと目でと、くわしくの畳み"
    assert html.index('<section class="hero') < html.index('id="easy"') < html.index('id="more"') < html.index('<section class="md" id="'), "頭→ひと目で→くわしく（節はその中）"
    for k in ('id="ez-tiles"', 'id="ez-chart"', 'id="ez-diff"'):
        assert html.count(k) == 1, k
    top = html.split('<details class="fl-more" id="more">')[1].split('<section class="md" id="')[0]
    assert '<ul class="fl-chips"' in top, "時点の札は、くわしくの頭"
    hero = hero + top
    toc = re.findall(r'<a class="fl-t" href="#([^"]+)"><b>(\d+)</b>', hero)
    assert [t for t, _ in toc] == order and [int(n) for _, n in toc] == list(range(1, len(order) + 1)), toc
    assert html.count("<h1") == 1 and H1[lang] in hero, "h1 は頭に1つ"
    assert "<table" not in html, "表は1つも置かない（2026-11-29 中島「表は使わない。全部グラフにして」）"
    srcs = re.findall(r'<img src="([^"?]+)\?v=\d+"', html)
    base = b.PATH if J else b.PATH_EN
    assert sorted(srcs) == sorted("%s/%s.svg" % (base, n) for n in SHOWN_FIGS) and html.count('<figure class="rp-fig">') == len(SHOWN_FIGS), srcs
    for n in set(b.FIG_NAMES) - set(SHOWN_FIGS):
        assert "/%s.svg" % n not in html, n
    assert not re.search(r"<figcaption>(図\d|Figure \d)", html), "図の番号は付けない"
    for bad in ("先週の動き", "Last week (", "週ごとの数字", "By week"):
        assert bad not in html, bad
    for gone in ('id="moves"', 'id="eprx"', 'id="daily"', 'id="e1"', 'id="j1"', 'id="kpi"'):
        assert gone not in html, gone
    chips = hero.split('class="fl-chips"')[1].split("</ul>")[0]
    assert chips.index("EPRX" if not J else "需給調整市場") < chips.index("JEPX" if not J else "卸電力市場"), "データの時点は需給調整市場が先"
    assert html.count('data-scix-newsletter') == (1 if J else 0) and ('data-scix-newsletter' in sec(html, "columns") if J else True), "メールの登録は日本語の #columns に1つ"
    assert 'id="outlook"' in html
    P = page_data(html)
    for k in ("lang", "today", "codes", "names", "sn", "slugs", "full", "short", "nat", "act"):
        assert k in P, k
    ez = P.get("ez") or {}
    assert set(ez) >= {"e", "j", "t", "short"} and len(ez["j"]) == 10 and "None" not in html.split('id="easy"')[1].split('id="more"')[0], "ひと目での数字（全国＋9管区）"
    assert P["lang"] == lang and [a["k"] for a in P["act"]] == ["eprx-price", "eprx-ratio", "jepx-avg", "jepx-s4"], [a.get("k") for a in P["act"]]
    for k in ("eprx-price", "eprx-ratio", "jepx-avg", "jepx-s4"):
        assert html.count('data-k="%s"' % k) == 1, k
    # 全国の流れの数字は入力の eprx.daily のまま
    for c, v in P["nat"].items():
        m0 = v.get("m0", 0)                                 # 月の初めは、前の月の終わりの日（見通しの直近の実際）が頭に付く。今月の分は入力の eprx.daily と同じ
        assert v["x"][m0:] == [x["date"] for x in d["eprx"]["daily"]] and v["p"][m0:] == [(x["rows"].get(c) or {}).get("price") for x in d["eprx"]["daily"]], c
        assert all(q is None for q in v["r"][:m0]) and len(v["x"]) == len(v["p"]) == len(v["r"]), c
        if m0:
            rec = {q["date"]: q["price"] for q in d["outlook"]["daily"][c]["recent"]}
            assert d["eprx"]["mtd"]["days"] < b.HIST_MIN and len(v["x"]) <= b.HIST_MIN and v["p"][:m0] == [rec[q] for q in v["x"][:m0]] and v["x"][:m0] == sorted(v["x"][:m0]) and v["x"][m0 - 1] < v["x"][m0], c
    has_o = "schedule" in order
    for k in ("hm", "cmpL", "areas", "sched"):                         # cmpL＝「9管区を並べる」図の札の字（前は色のます目の hmLabel・hmEmpty）
        assert (k in P) == has_o, (k, has_o)
    # 「9管区を並べる」図（押さなくても全部の商品が見える・2026-11-30 中島「クリック多すぎて面倒。みんな管区を比較したい」）: 色のます目と切り替えの札・「幅も見る」は無い
    for old in ("fl-heat", "fl-pm", "fl-rng", "fl-cmp1", "data-mode=", "hmLabel", "hmEmpty", "hmLeg", "heat(", "range1(", "setMode("):
        assert old not in html, old
    assert html.count('id="grid"') == (1 if has_o else 0), "印 grid は、並べる図の箱に（ナレッジの頁が結んでいる）"
    if has_o:
        assert html.count('<div class="fl-cmp" id="grid">') == 1 and html.count('class="fl-alg fl-cl"') == 1 and "function cmp()" in html
        assert html.count('class="md-note fl-abbr"') == (0 if J else 1), "英語の頁にだけ、管区の3字の一覧"
        assert ("qmax" in P) == ("wq" in P) and set(P.get("wq") or {}) <= set(b.SIMPLE_ORDER)
        assert set(P["cmpL"]) >= {"y", "a7", "t", "w", "none", "q", "z", "qh"} and all(isinstance(v, str) and v for v in P["cmpL"].values()), P["cmpL"]
        for c, row in (P.get("wq") or {}).items():           # 下の段（売りの札÷買う量）の数字: 管区は決まった順の中の物だけ・倍の字は数字と同じ
            assert c in b.SIMPLE_ORDER and set(row) <= set(b.AREA_SLUG.values()), (c, sorted(row))
            for k, v in row.items():
                assert v == {"z": 1} or (v["r"] >= 0 and v["s"] == b._wr(v["r"], lang) and v["l"] == v["s"] + ("倍" if J else "×")), (c, k, v)
    for i in ("outlook", "schedule", "drivers", "accuracy"):
        assert html.count('id="%s"' % i) == ((1 if has_o else 0) if i != "outlook" else 1), i
    if J:   # 「需給調整市場の見通し」は見通しの段がある日の頁の字にだけ（<head> の題は除く）
        assert ("需給調整市場の見通し" in visible_text(body_of(html))) == has_o, has_o
    no_none(html, (lang, order))
    check_jp(html, d)
    return P


def check_jp(html, d):
    """卸電気の小さな図（全国と9エリア・今月1日から）の数字が、入力の jepx.daily と同じ。作ってある絵 j1・j2 の代わり（頁の台本が描く）。"""
    D = page_data(html)
    cur = [x for x in d["jepx"]["daily"] if x["date"] >= d["jepx"]["mtd"]["from"]]
    assert len(cur) == d["jepx"]["mtd"]["days"]
    if len(cur) < b.HIST_MIN:                            # 月の初めは、前の月の終わりの日も（合わせて HIST_MIN 日まで）
        pre = [x for x in d["jepx"]["daily"] if x["date"] < d["jepx"]["mtd"]["from"]][-(b.HIST_MIN - len(cur)):]
        assert D["jp"]["m0"] == len(pre)
        cur = pre + cur
    else:
        assert D["jp"]["m0"] == 0
    assert D["jp"]["x"] == [x["date"] for x in cur], D["jp"]["x"][:3]
    for a in b.AREAS:
        slug = "all" if a == "システム" else b.AREA_SLUG[a]
        assert D["jp"]["a"][slug] == [x["areas"][a]["avg"] for x in cur] and D["jp"]["s"][slug] == [x["areas"][a]["s4"] for x in cur], a
    assert html.count('class="fl-sm fl-jsm"') == 1 and 'class="fl-sm fl-jsm"' in sec(html, "jepx")


def check_moves(html, moves):
    """報道発表の道具の読み方（見出し「今月の動き3つ」の下の <li> 3つ）で、render が返す今月の動きの文が取れる。"""
    assert html.count("今月の動き3つ") == 1, html.count("今月の動き3つ")
    m = re.search(r"(?s)<h2[^>]*>\s*今月の動き3つ(.*?)(?=<h2|</section>)", html)
    assert m, "今月の動き3つの見出し"
    li = re.findall(r"(?s)<li[^>]*>(.*?)</li>", m.group(1))
    assert len(li) == 3 and [htmllib.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in li] == list(moves), li
    assert sec(html, "today").count("今月の動き3つ") == 1, "きょうの要点の中"


def main():
    _c56 = tempfile.mkdtemp()                                          # 地図の段（COLUMN 56 の図1）: 本物の地図を読まない＝試験の頭は空の置き場（地図の試験は c56map_tests）
    c56map_use(os.path.join(_c56, "none"))
    fm.SHELF = os.path.join(_c56, "none.sqlite")                       # 本物の棚を読まない（「1日と今月の動き」の段の試験は mid_tests）
    # 1) ふつうの月の途中
    d = make()
    for lang in ("ja", "en"):
        html, moves, w, core = b.render(d, lang, "2026-11-24", "2026-11", figs())
        check_page(html, lang, d)
        assert len(moves) == 3 and ("需給調整市場" in moves[0] if lang == "ja" else "EPRX" in moves[0]), moves
        assert w is None and not b.safety([core]), b.safety([core])
        if lang == "ja":
            check_moves(html, moves)
            assert '<h2 class="fl-h2s">今月の動き3つ（2026年11月）</h2>' in html
        else:
            assert "Three things this month (November 2026)" in html or "Three things this month (" in html
    ja = b.render(d, "ja", "2026-11-24", "2026-11", figs())[0]
    # 一次の2つの商品の呼び名（2026-11-29）: 1-0＝一次調整力（オフライン枠の分を含む全体）・1-1＝一次調整力（オフライン枠）＝内数。商品の名前に「オンライン」を使わない
    en = b.render(d, "en", "2026-11-24", "2026-11", figs())[0]
    for bad in ("一次調整力（オンライン）", "一次調整力（オフライン）", "左がオンライン", "一次オンライン"):
        assert bad not in ja, bad
    for bad in ("(online)", "(offline)", "Online is on the left", "online and offline"):
        assert bad not in visible_text(en), bad          # 台本の数字（JSON の短い名前 sn＝"Primary (offline)"）は見ない＝報告に書いた
    assert "一次調整力（蓄電池向けの枠の分を含む全体）は、送配電会社が買う量100に対して、申し込みが" in ja and b.PRIMARY_NOTE["ja"] in ja and b.PROD_JA["1-1"] in ja
    assert "応札倍率は" not in ja and "bid ratio of" not in en          # 今月の動きもやさしい言葉（2026-12-02 不具合点検）
    assert "including the battery category" in en and "“battery category” is part of that total" in en
    assert "申し込みが買う量の100%以上だった日は、23日のうち" in ja and "11月1日〜24日（24日分）のうち" in ja
    # 題・説明・h1（新しい版は切り替えの日 HEAD_V2_FROM から・日本語だけ。見通しの段がある日は見通し入りの題）
    def head_is(h, key):
        t, ds = TITLES[key]
        tt = re.search(r"<title>(.*?)</title>", h).group(1)
        dm = re.search(r'<meta name="description" content="([^"]*)"', h).group(1)
        assert htmllib.unescape(tt) == t and htmllib.unescape(dm) == ds and h.count("<h1") == 1 and H1[key[0]] in h, (key, tt, dm[:40])
    head_is(ja, ("ja", "old"))
    head_is(en, ("en", "old"))
    assert "catalog/stage/market" not in ja and "catalog/area/" not in ja
    head_is(b.render(d, "ja", "2026-11-28", "2026-11", figs())[0], ("ja", "old"))     # 切り替えの日の前
    v2 = b.render(d, "ja", b.HEAD_V2_FROM, "2026-11", figs())[0]
    check_page(v2, "ja", d)
    head_is(v2, ("ja", "v2"))
    assert "速報</b>" not in v2 and "（速報）" not in v2
    # 宣伝は1つだけ・頁の中身が全部終わった後ろ（2026-12-17 中島「ナレッジの価値をなくしてまで広告しない」）
    for h in (ja, en, v2):
        body = h[h.index('<section class="hero'):h.index("<footer")] if "<footer" in h else h[h.index('<section class="hero'):]
        assert len(re.findall(r'<a [^>]*href="%s' % re.escape(b.MARKET), body)) == 1 and h.count('class="md fl-end"') == 1, ("マーケットへの案内は終わりの1つだけ", re.findall(r'<a [^>]*href="%s[^>]*>' % re.escape(b.MARKET), body))
        assert h.rindex('<section class="md" id="') < h.index('class="md fl-end"') < h.index("<footer"), "終わりの段の後ろ"
    en2 = b.render(d, "en", b.HEAD_V2_FROM, "2026-11", figs())[0]
    head_is(en2, ("en", "old"))                                          # 英語は見通しの段が無い日は今のまま
    assert "Daily Flash" not in en2 and "catalog/stage" not in en2
    xo = with_simple(d)
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    head_is(b.render(xo, "ja", b.HEAD_V2_FROM, "2026-11", allf)[0], ("ja", "v2o"))
    head_is(b.render(xo, "en", b.HEAD_V2_FROM, "2026-11", allf)[0], ("en", "v2o"))
    head_is(b.render(xo, "ja", "2026-11-24", "2026-11", allf)[0], ("ja", "old"))
    assert '"isBasedOn"' in ja and '"variableMeasured"' in ja and '"keywords"' in ja, "Dataset の欄"
    assert not b.safety([v2.split("<footer")[0].split("</head>")[1]]), "新しい版に公開してはいけない語が無い"
    # 月の初め: 見出しと導入が2つの市場の月を分けて言う／1日分では「◯日のうち」と言わない／前月の値が欠けたら前月の句を出さない
    dd = make(e_month="2026-11", e_days=30, j_month="2026-12", j_days=1)
    t, mv = b.render(dd, "ja", "2026-12-01", "", figs())[:2]
    assert "今月の動き3つ（需給調整市場は2026年11月・卸電力市場は2026年12月）" in t and "（1日分）のうち" not in t, "月の初め"
    assert "11月1日〜30日" in mv[0] and "12月1日の" in mv[2], "今月の動きの文が市場ごとの期間を言う（導入の「月の変わり目のため」の1文は新しい並びで外れた）"
    check_moves(t, mv)
    dd = make()
    dd["eprx"]["prev"]["rows"][0]["price"] = None
    dd["jepx"]["prev"]["areas"]["九州"]["s4"] = None
    t, mv = b.render(dd, "ja", "2026-11-24", "", figs())[:2]
    F = b.fig_sections(dd, "ja", figs(), "1")
    assert "—" not in "".join(mv) and "—" not in sec(t, "today").split("今月の動き3つ")[1] and "前月の全日は" not in F["e1"]["fact"], "前月の値が欠けた時"
    check_moves(t, mv)
    # 2) 月の初め（卸電気は新しい月の1日だけ・需給調整市場の「今月」は前の月）／前月なし／一次オフラインなし／今月が1日だけ／年の初め
    for kw in ({"e_month": "2026-11", "e_days": 30, "j_month": "2026-12", "j_days": 1}, {"prev": False}, {"offline": False},
               {"e_days": 1, "j_days": 1}, {"e_month": "2027-01", "e_days": 5, "j_month": "2027-01", "j_days": 6}):
        dd = make(**kw)
        for lang in ("ja", "en"):
            html, mv = b.render(dd, lang, "2026-11-24", "", figs())[:2]
            check_page(html, lang, dd)
            if lang == "ja":
                check_moves(html, mv)
            xs = with_simple(dd)                                         # 見通しの段がある日も同じ形で落ちない
            check_page(b.render(xs, lang, "2026-11-24", "", allf)[0], lang, xs, ORDER_S)
    # 3) 入力の検査: 図・日ごとの数字が無ければ焼かない
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "latest.json")

        def load(x):
            json.dump(x, open(p, "w", encoding="utf-8"), ensure_ascii=False)
            return b.load(p)
        assert load(d)[0] is not None
        for cut in ("figs", ("eprx", "daily"), ("eprx", "detail"), ("eprx", "day"), ("jepx", "day")):
            x = copy.deepcopy(d)
            if isinstance(cut, tuple):
                x[cut[0]][cut[1]] = None
            else:
                x.pop(cut)
            got, why = load(x)
            assert got is None and why, cut
        x = copy.deepcopy(d)
        x["eprx"]["daily"] = x["eprx"]["daily"][:-1]
        assert load(x)[0] is None
        x = copy.deepcopy(d)
        x["figs"]["for"]["eprx_day"] = "2026-11-22"                     # 図が数字と別の日の物
        assert load(x)[0] is None
        # 図のファイル: 1枚でも無ければ空（頁に出さない5枚も、ファイルは11枚とも要る）
        for lang in ("ja", "en"):
            os.makedirs(os.path.join(t, "figs", lang))
            for n in b.FIG_NAMES:
                open(os.path.join(t, "figs", lang, n + ".svg"), "wb").write(SVG)
        got, why = b.load_figs(d, os.path.join(t, "figs"))
        assert got == {} and "控え" in why, why                           # 日付の控えが無い
        json.dump(d["figs"]["for"], open(os.path.join(t, "figs", "made_for.json"), "w"))
        got, why = b.load_figs(d, os.path.join(t, "figs"))
        assert len(got) == 22 and not why
        x = copy.deepcopy(d)
        x["eprx"]["latest_day"] = "2026-11-24"
        assert b.load_figs(x, os.path.join(t, "figs"))[0] == {}         # 数字だけ新しい
        os.remove(os.path.join(t, "figs", "en", "j5.svg"))
        got, why = b.load_figs(d, os.path.join(t, "figs"))
        assert got == {} and "j5" in why, why
    c56map_tests(d)
    column_tests(d)
    simple_tests(d)
    embed_tests(d)
    area_why_tests(d)
    area_why_cap_tests(d)
    cmp_same_tests()
    area_why_events_tests(d)
    area_why_v2_tests(d)
    area_reasons_tests(d)
    movers_tests(d)
    mid_tests()
    late_tests()
    print("ok")


def area_reasons_tests(d):
    """管区ごとの訳（束の eprx.why.area_reasons と、管区の欄の story。作業域の bin/market_area_reasons.py が旗の後ろで足す）の受け口。
    2026-11-30 中島「北陸、四国含め全国ですべてちゃんと理由を書いて」。欄の無い束（続き2まで）では、頁は1字も変わらない。欄が在れば:
    段の頭の文が「3つの問いの順」に替わる・商品ごとに「この商品の決まり」の開く箱・きょうの要点の「管区の違い」と見通しの札の「いまの訳」に story の文・出どころの注。"""
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    y = with_simple(d)
    W = make_why_cap(y["eprx"]["latest_day"])
    W.setdefault("events", {})["v2"] = True
    for a in W["by_code"]["1-0"]:
        W["by_code"]["1-0"][a]["reasons"] = [{"type": "area", "sub": "need", "side": "req", "row": True, "ja": a + "の買う量の訳の全文。", "short_ja": "買う量の訳。", "en": "Need in full.", "short_en": "Need."},
                                              {"type": "area", "sub": "price", "side": "price", "row": True, "lead": True, "cls": "outcome", "ja": a + "の値段の訳の全文。", "short_ja": a + "の値段の訳。",
                                               "en": "Price in full.", "short_en": "Price."}]
    y["eprx"]["why"] = W
    v2 = {lang: b.render(y, lang, "2026-11-24", "2026-11", allf)[0] for lang in ("ja", "en")}
    y2 = copy.deepcopy(y)
    W2 = y2["eprx"]["why"]
    W2["area_reasons"] = {"made_for": y["eprx"]["latest_day"], "source_note": {"ja": "管区ごとの訳の出どころの文。", "en": "Sources for the area notes sentence."},
                          "product": {"1-0": {"ja": "一次の決まりの文<b>。", "en": "Primary rules sentence<b>."}}}
    for a in W2["by_code"]["1-0"]:
        W2["by_code"]["1-0"][a]["story"] = {"today_ja": a + "では、札の訳。" + a + "の値段の訳。", "today_en": "In " + b.AREA_EN[a] + ": bid reason. Price reason."}
    v3 = {lang: b.render(y2, lang, "2026-11-24", "2026-11", allf)[0] for lang in ("ja", "en")}
    for lang in ("ja", "en"):
        h2, h3 = v2[lang], v3[lang]
        J = lang == "ja"
        assert ("①なぜ送配電会社が買う量が、その大きさか" if J else "(1) why the volume sought is the size it is") not in h2, lang          # 欄の無い束: 今までの頭の文のまま
        assert ("この待機の種類の決まり" if J else "Rules for this type of standby") not in h2, lang
        assert ("①なぜ送配電会社が買う量が、その大きさか" if J else "(1) why the volume sought is the size it is") in sec(h3, "outlook"), lang
        assert ("送配電会社が買う量を動かした出来事と" if J else "split into events that moved the volume sought") not in h3, lang     # 頭の文は入れ替え（2つは出ない）
        assert h3.count("この待機の種類の決まり：買う量の決め方・買われている発電所や蓄電池・ほかの管区から買えるか" if J else "Rules for this type of standby: how the volume is set, which power plants and batteries are bought, buying across areas") == 1, lang
        assert ("一次の決まりの文&lt;b&gt;。" if J else "Primary rules sentence&lt;b&gt;.") in h3 and "<b>。" not in h3, lang                      # 束の字はそのまま信じない
        assert ("管区ごとの訳の出どころの文。" if J else "Sources for the area notes sentence.") in h3, lang
        ts = [(a + "では、札の訳。" + a + "の値段の訳。") if J else ("In " + b.AREA_EN[a] + ": bid reason. Price reason.") for a in W2["by_code"]["1-0"]]
        assert any(t in sec(h3, "today") for t in ts), lang                                                                                   # きょうの要点の「管区の違い」（いちばん高い・安い管区の文）
        assert not any(t in h2 for t in ts), lang
        assert ("いまの理由" if J else "Why now") in h3 and ("いまの理由" if J else "Why now") not in h2, lang                                    # 見通しの札
        assert "<table" not in h3, lang
    y4 = copy.deepcopy(y2)                                                                                                                      # 続き2の印が無い束では、欄が在っても出さない（頁の作りが合わない）
    y4["eprx"]["why"]["events"].pop("v2")
    h4 = b.render(y4, "ja", "2026-11-24", "2026-11", allf)[0]
    assert "この待機の種類の決まり" not in h4 and "①なぜ送配電会社が買う量が、その大きさか" not in h4
    y5 = copy.deepcopy(y2)                                                                                                                      # 欄の形が変でも落ちない
    y5["eprx"]["why"]["area_reasons"] = {"product": "x", "source_note": None}
    for a in y5["eprx"]["why"]["by_code"]["1-0"]:
        y5["eprx"]["why"]["by_code"]["1-0"][a]["story"] = "x"
    b.render(y5, "ja", "2026-11-24", "2026-11", allf)
    b.render(y5, "en", "2026-11-24", "2026-11", allf)


C56_REV = {"北海道": 1181, "東北": 1578, "東京": 945, "中部": 864, "北陸": 778, "関西": 691, "中国": 845, "四国": 487, "九州": 1577}   # 合成の額（最多と最少が1つに決まる）


def c56map_fixture(root, month="2026-10", reader_last=None, rev=None, drop=None, reader_rev=None):
    """合成の地図（meta.json と日英の SVG）と、合成の 出せるデータ.json（月の並びと 1_売上_20か月 だけ）。"""
    rev = dict(rev or C56_REV)
    last = reader_last or month
    rd = {"月": ["2025-04", last], "1_売上_20か月": {"2025-04": {a: 1 for a in C56_REV}, last: dict(reader_rev or C56_REV)}}
    json.dump(rd, open(os.path.join(root, "reader.json"), "w", encoding="utf-8"), ensure_ascii=False)
    meta = {"month": month, "label": {"ja": "%d年%d月" % (int(month[:4]), int(month[5:])), "en": "Oct 2026"}, "rev": rev,
            "text": {"ja": {"note": "注の字。", "words": "卸＝卸電力市場", "src": "出典: 合成"}, "en": {"note": "Note.", "words": "Words.", "src": "Source: test"}}}
    json.dump(meta, open(os.path.join(root, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
    for lang in ("ja", "en"):
        os.makedirs(os.path.join(root, lang), exist_ok=True)
        for k in ("wide", "narrow"):
            if drop == (lang, k):
                continue
            t = "".join("<text>%s</text>" % b.c56_money(v, lang) for v in rev.values())
            open(os.path.join(root, lang, k + ".svg"), "w", encoding="utf-8").write(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" class="c56svg c56%ssvg">%s</svg>' % (k[0], t))


def c56mini_fixture(root, mrev=None, nomini=None):
    """小さな地図の合成: 大きな地図の合成に、月ごとの数（2025-04 と 2026-10）と mini.svg を足す。mrev＝meta の月ごとの額を差し替える（合わない日の試し）。"""
    c56map_fixture(root)
    meta = json.load(open(os.path.join(root, "meta.json"), encoding="utf-8"))
    rd = json.load(open(os.path.join(root, "reader.json"), encoding="utf-8"))
    months = []
    for ym in rd["月"]:
        rv = dict((mrev or {}).get(ym) or rd["1_売上_20か月"][ym])
        months.append({"ym": ym, "rev": rv, "fill": {a: "#336699" for a in rv}, "lo": min(rv.values()), "hi": max(rv.values())})
    lab = {"ja": {"2025-04": "2025年4月", "2026-10": "2026年10月"}, "en": {"2025-04": "Apr 2025", "2026-10": "Oct 2026"}}
    meta["months"] = months
    meta["months_text"] = {lg: [{"ym": m["ym"], "label": lab[lg][m["ym"]], "amt": [b.c56_money(rd["1_売上_20か月"][m["ym"]][a], lg) for a in C56_REV],
                                 "lo": b.c56_money(m["lo"], lg), "hi": b.c56_money(m["hi"], lg)} for m in months] for lg in ("ja", "en")}
    json.dump(meta, open(os.path.join(root, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
    for lg in ("ja", "en"):
        if nomini == lg:
            continue
        pg = "".join('<polygon class="pg" data-i="%d" points="0,0 1,1 0,1" fill="#336699"/>' % i for i in range(9))
        open(os.path.join(root, lg, "mini.svg"), "w", encoding="utf-8").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" aria-label="x">%s</svg>' % pg)


def c56map_use(root):
    b.C56MAP_DIR, b.C56_DATA = root, os.path.join(root, "reader.json")
    b._C56.clear()


def band_fixture(root, spoil=None):
    """小さな地図の合成に、直近3日の日ごとの売上（30分ごとの動きと稼ぎつき）を足す。spoil＝最後の日の元を壊す（short＝47個・amt＝地図の額と違う）。返り: (元の置き場, 日の並び, 元の数)。"""
    c56mini_fixture(root)
    meta = json.load(open(os.path.join(root, "meta.json"), encoding="utf-8"))
    earn = os.path.join(root, "earn")
    os.makedirs(earn)
    ds = [(b.datetime.date.today() - b.datetime.timedelta(days=n)).isoformat() for n in (3, 2, 1)]
    src = {}
    for n, day in enumerate(ds):
        for i, a in enumerate(C56_REV):
            c = ("1a2b3c4d5eCD-" * 5)[i:i + 48]
            y = [(k * 137 + i * 911 + n * 53) % 9000 - (2500 if c[k] in "Cabcde" else 0) for k in range(48)]
            y[7] = 0
            src.setdefault(day[:7], {}).setdefault(a, {})[day] = {"c": c, "y": y, "sales": sum(y) + 24000 + (90000 if a == "九州" else 0)}
    meta["days"] = [{"d": day, "rev": {a: src[day[:7]][a][day]["sales"] for a in C56_REV}, "fill": {a: "#336699" for a in C56_REV}, "lo": 1, "hi": 2} for day in ds]
    meta["days_text"] = {lg: [{"d": x_["d"], "label": x_["d"], "amt": [b.band_money(x_["rev"][a], lg) for a in b.AREAS[1:]], "lo": "1", "hi": "2"} for x_ in meta["days"]] for lg in ("ja", "en")}
    if spoil == "short":
        src[ds[-1][:7]]["東京"][ds[-1]]["y"].pop()
    if spoil == "amt":
        for lg in ("ja", "en"):
            meta["days_text"][lg][-1]["amt"][2] = "1"
    for ym, ar in src.items():
        json.dump({"areas": ar}, open(os.path.join(earn, ym + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(meta, open(os.path.join(root, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return earn, ds, src


def band_tests(x, allf):
    """30分ごとの動きの帯（2026-12-25）: 48の色と稼ぎが元と1つずつ同じ・合計の文・入口の日と管区・元が壊れた日は帯を出さずに入口だけ残す。"""
    keep = b.C56_DAY_EARN
    try:
        for spoil in (None, "short", "amt"):
            with tempfile.TemporaryDirectory() as t:
                earn, ds, src = band_fixture(t, spoil)
                b.C56_DAY_EARN = earn
                c56map_use(t)
                for lang in ("ja", "en"):
                    J = lang == "ja"
                    h = b.render(x, lang, "2026-11-24", "2026-11", allf)[0]
                    ez = h.split('id="easy"')[1].split('<details class="fl-more"')[0]
                    tops = [i for i, a in enumerate(b.AREAS[1:]) if src[ds[-1][:7]][a][ds[-1]]["sales"] == max(r[ds[-1]]["sales"] for r in src[ds[-1][:7]].values())]
                    q = "%s-day?d=%s&amp;a=%s" % (b.C56_PATH[lang], ds[-1], b.BAND_KEYS[tops[0]])
                    assert 'data-cta="flash-earn-day"' in ez and 'href="%s"' % q in ez, "札の入口は、その日・いちばん多い管区へ"
                    assert ("3日ぶん" if J else "3 days") in ez, "日の数は元から数える"
                    if spoil:
                        assert 'id="fl-band"' not in ez and '"b":{"d"' not in ez, ("元が壊れた日は帯を出さない", spoil)
                        continue
                    bd = ez.split('id="fl-band"')[1].split('<div class="go">')[0]
                    assert 'data-cta="flash-earn-band"' in bd and 'href="%s"' % q in bd
                    r = src[ds[-1][:7]][b.AREAS[1:][tops[0]]][ds[-1]]
                    cells, bars = {}, {}
                    for cl, col, dd in re.findall(r'<path class="(c|b)" color="([^"]+)" d="([^"]+)"', bd):
                        if cl == "c":
                            pos = 0.0
                            for s in dd.split("z")[:-1]:
                                v = float(re.match(r"[Mm]([\d.]+) ", s).group(1))
                                pos = v if s[0] == "M" else pos + v
                                assert round((pos - 2) / 12) not in cells
                                cells[round((pos - 2) / 12)] = col
                        else:
                            for px, v in re.findall(r"M([\d.]+) 76V([\d.]+)", dd):
                                bars[round((float(px) - 6) / 12)] = 76 - float(v)
                    assert [cells[k] for k in range(48)] == [b.band_col(c) for c in r["c"]], "48の色が元と同じ"
                    ys = [y for q_ in src[ds[-1][:7]][b.AREAS[1:][tops[0]]].values() for y in q_["y"]]
                    sc = b.band_scale(max(1, max(ys)), max(0, -min(ys)))
                    for k, y in enumerate(r["y"]):
                        assert (k in bars) == bool(y) and (not y or abs(bars[k] - (1 if y > 0 else -1) * max(abs(y) * sc, 0.8)) < 0.06), ("48の稼ぎが元と同じ", k)
                    txt = visible_text(bd)
                    assert b.band_money(sum(r["y"]), lang) in txt and b.band_money(r["sales"], lang) in txt, "帯の合計と地図の額"
                    assert ("実際の運用の記録ではありません" if J else "not a record of an actual plant") in txt
                    assert not re.search("コマ|札|席|約定|応札|COLUMN 56", txt), "説明なしの業界の言葉が無い"
                    assert ("昨日" if J else "Yesterday") in txt and not b.safety([ez], None if J else b.brp.FORBIDDEN_EN)
    finally:
        b.C56_DAY_EARN = keep


def c56map_tests(d):
    """管区ごとの1か月の売上の地図（COLUMN 56 の図1・2026-12-14 中島「このコラムの図１を…flash に最新を出したほうがいいよね」）:
    「ひと目で見る」の最後（予定の後・リンクの前）に出る／額が 出せるデータ.json の最後の月と同じ／月や額が合わない・絵が無い日は段を落とす（頁は落ちない）。"""
    keep = (b.C56MAP_DIR, b.C56_DATA)
    try:
        x = with_simple(d)
        allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
        with tempfile.TemporaryDirectory() as t:
            c56map_fixture(t)
            c56map_use(t)
            for lang in ("ja", "en"):
                J = lang == "ja"
                h = b.render(x, lang, "2026-11-24", "2026-11", allf)[0]
                ez = h.split('id="easy"')[1].split('<details class="fl-more"')[0]
                assert ez.count('<h3 id="c56map">') == 1 and h.count('class="fl-c56"') == 1, "地図の段が1つ"
                assert ("先月（2026年10月）、2MW の蓄電所1基は管区でいくら売り上げたか" if J else "Last month (Oct 2026): revenue of one 2MW battery, by area") in ez
                fig = ez.split('class="fl-c56"')[1].split("</figure>")[0]
                assert fig.count("<svg") == 2 and 'class="w"' in fig and 'class="n"' in fig, "広い画面と狭い画面の絵"
                for a, v in C56_REV.items():
                    assert fig.count(htmllib.escape(b.c56_money(v, lang), quote=False)) == 2, (lang, a, v)     # 額は 出せるデータ.json の最後の月と同じ
                lead = htmllib.unescape(ez.split('<h3 id="c56map">')[1].split("</p>")[0])
                assert (("いちばん多いのは東北・九州（1,600万円前後でほぼ並ぶ）、いちばん少ないのは四国（487万円）です。" if J else "Highest: Tohoku and Kyushu (almost level at around ¥16M). Lowest: Shikoku (¥4.87M).") in lead), lead
                assert ('href="%s"' % b.C56_PATH[lang]) in ez, "COLUMN 56 へのリンク"
                i = ez.index('<h3 id="c56map">')
                # 2026-12-15 中島「日本地図の（先月）をTOPに」: 地図は「ひと目で」の頭（市場の切り替え・数字の札・図の前）
                assert i < ez.index('class="fl-ez-ctl"'), "地図は「ひと目で」の頭"
                for s_ in ("ez-chart", "ez-tiles"):
                    assert i < ez.index('id="%s"' % s_), s_
                assert not b.safety([ez], None if J else b.brp.FORBIDDEN_EN), "公開してはいけない語が無い"
            # 同じ額の管区は全部並べる（2026-10 の本当の数は 東北と九州が 1,578万円で同じ）
            c56map_fixture(t, rev=dict(C56_REV, 九州=1578), reader_rev=dict(C56_REV, 九州=1578))
            c56map_use(t)
            for lang in ("ja", "en"):
                h = b.render(x, lang, "2026-11-24", "2026-11", allf)[0]
                lead = htmllib.unescape(h.split('<h3 id="c56map">')[1].split("</p>")[0])
                assert (("いちばん多いのは東北と九州（1,578万円）、いちばん少ないのは四国（487万円）です。" if lang == "ja"
                         else "Highest: Tohoku and Kyushu (¥15.78M). Lowest: Shikoku (¥4.87M).") in lead), lead
            # 1位と2位の差が1%以上ある月は、いちばん多い管区を1つ書く（1%より小さい月は「ほぼ並ぶ」＝上の組・12/27）
            assert b.c56_top(dict(C56_REV, 九州=1500), "ja") == "東北（1,578万円）" and b.c56_top(dict(C56_REV, 九州=1500), "en") == "Tohoku (¥15.78M)"
            # 先月でない月（作るのが遅れた月）は月の名前で
            c56map_fixture(t, month="2026-09", reader_last="2026-09")
            c56map_use(t)
            h = b.render(x, "ja", "2026-11-24", "2026-11", allf)[0]
            assert '<h3 id="c56map">2026年9月、2MW の蓄電所1基は管区でいくら売り上げたか</h3>' in h
        # 月を選べる小さな地図（2026-12-15 中島「ここにも月の切り替えボタン入れて」「この日本地図のは小さくするかな？」）
        with tempfile.TemporaryDirectory() as t:
            c56mini_fixture(t)
            c56map_use(t)
            for lang in ("ja", "en"):
                J = lang == "ja"
                h = b.render(x, lang, "2026-11-24", "2026-11", allf)[0]
                ez = h.split('id="easy"')[1].split('<details class="fl-more"')[0]
                assert ez.count('id="fl-c56m"') == 1 and 'class="fl-c56"' not in ez, "小さな地図が1つ（大きな地図は出さない）"
                blk = ez.split('id="fl-c56m"')[1].split("</div>\n<details")[0]
                assert blk.count("<option") == 2 and re.search(r'<option value="1" selected>%s' % re.escape("2026年10月（先月）" if J else "Oct 2026 (last month)"), blk), "最新の月（先月）を選んだ形"
                assert blk.count('<li data-i=') == 9 and blk.count('class="pg"') >= 9
                for a, v in C56_REV.items():
                    assert htmllib.escape(b.c56_money(v, lang), quote=False) in blk, (lang, a)
                lead = htmllib.unescape(blk.split('<p class="ld">')[1].split("</p>")[0])
                assert lead == ("2026年10月（先月）は、いちばん多いのが東北・九州（1,600万円前後でほぼ並ぶ）、いちばん少ないのが四国（487万円）でした。" if J else
                                "Oct 2026 (last month): highest Tohoku and Kyushu (almost level at around ¥16M), lowest Shikoku (¥4.87M)."), lead
                js = ez.split('id="fl-c56m"')[1].split("<script>")[1].split("</script>")[0]
                assert '"m":[' in js and "2025年4月" in js if J else "Apr 2025" in js
                assert ez.index('id="fl-c56m"') < ez.index('class="fl-ez-ctl"'), "小さな地図は「ひと目で」の頭"
                # 2026-12-25 中島「目立たなくておせない…もっとみせて」: 売上の頁への入口は、中身が分かる札4つ（数は出している物から数える）
                gobox = ez.split('<div class="go">')[1].split("</div></div>")[0]
                assert gobox.count("<a ") == 4 and gobox.count("<em>") == 4 and "くわしくは" not in gobox and "-actuals" not in gobox, "売上の頁への入口は札4つ（比べの頁は札にしない）"
                for k, tail in (("day", "-day"), ("month", ""), ("skill", "-skill"), ("markets", "-markets")):
                    assert 'data-cta="flash-earn-%s"' % k in gobox and 'href="%s%s"' % (b.C56_PATH[lang], tail) in gobox, ("入口の行き先と数える印", k)
                assert ("2か月ぶん" if J else "2 months") in gobox and ("無料・登録なし" if J else "free") in gobox, "月の数は地図の月から数える"
                assert 'id="fl-band"' not in ez, "日ごとの数が無い日は、帯を出さない（嘘の帯を出さない）"
                assert not b.safety([ez], None if J else b.brp.FORBIDDEN_EN), "公開してはいけない語が無い"
        band_tests(x, allf)
        for kw in (dict(mrev={"2025-04": dict(C56_REV, 東京=2)}), dict(nomini="en")):        # 月ごとの額が合わない・小さな絵が無い日は大きな地図に戻す
            with tempfile.TemporaryDirectory() as t:
                c56mini_fixture(t, **kw)
                c56map_use(t)
                h = b.render(x, "en", "2026-11-24", "2026-11", allf)[0]
                assert 'id="fl-c56m"' not in h and 'class="fl-c56"' in h, ("小さな地図を使えない日は大きな地図", kw)
        bad = [dict(reader_last="2026-11"), dict(rev=dict(C56_REV, 東京=946)), dict(drop=("en", "narrow"))]
        for kw in bad:
            with tempfile.TemporaryDirectory() as t:
                c56map_fixture(t, **kw)
                c56map_use(t)
                for lang in ("ja", "en"):
                    h = b.render(x, lang, "2026-11-24", "2026-11", allf)[0]
                    assert 'id="c56map"' not in h and 'class="fl-c56"' not in h and 'id="easy"' in h, ("合わない日は段を落とす", kw)
        with tempfile.TemporaryDirectory() as t:
            c56map_use(os.path.join(t, "none"))
            h = b.render(x, "ja", "2026-11-24", "2026-11", allf)[0]
            assert 'id="c56map"' not in h and 'id="easy"' in h, "地図が無くても頁は焼ける"
    finally:
        b.C56MAP_DIR, b.C56_DATA = keep
        b._C56.clear()


def cmp_same_tests():
    """棒の下の2行（7日・あす）が同じに見える訳の文（b.cmp_same_note）: 取り方が「直近7日の平均」（method.base＝level7）の商品で、数字が実際に全部の管区でほぼ同じ日だけ出す。"""
    _dd = {"outlook": {"daily": {"2-1": {"method": {"base": "level7"}}, "2-2": {"method": {"base": "level7"}}, "1-0": {"method": {"base": "med7"}}}}}
    _hm = {"2-1": {"all": {"a7": 3.0, "t": [9.0, 2.0, 4.0]}, "hokkaido": {"a7": 4.72, "t": [4.72, 2.2, 8.2]}, "tokyo": {"a7": 1.81, "t": [1.80, 1.0, 3.0]}, "kansai": None, "kyushu": {"a7": 6.3, "t": None}},
           "2-2": {"hokkaido": {"a7": 4.04, "t": [4.50, 2.0, 7.0]}},          # 差が大きい＝書かない
           "1-0": {"hokkaido": {"a7": 4.67, "t": [4.67, 3.0, 8.0]}}}          # 取り方が違う＝書かない
    for _lang in ("ja", "en"):
        _t = b.cmp_same_note(_dd, _lang, _hm)
        assert '<a href="#accuracy">' in _t and "<script" not in _t, _t
        assert ("二次調整力①は" in _t and "二次調整力②" not in _t and "一次調整力" not in _t) if _lang == "ja" else ("For Secondary reserve 1, the 7d and D+1" in _t and "Secondary reserve 2" not in _t and "Primary" not in _t), _t
    assert "For Secondary reserve 1 and Secondary reserve 2, the 7d and D+1" in b.cmp_same_note(_dd, "en", dict(_hm, **{"2-2": {"hokkaido": {"a7": 4.04, "t": [4.05, 2.0, 7.0]}}}))
    assert b.cmp_same_note({"outlook": {"daily": {}}}, "ja", _hm) == "" and b.cmp_same_note(_dd, "ja", {"2-2": _hm["2-2"]}) == "" and b.cmp_same_note({}, "en", {}) == ""


def column_tests(d):
    """読み解くコラムの札: 行き先の頁（日本語は <頁>.html・英語は en/<頁>.html）が在る時だけ出す。無くても頁と #columns の節は出る。"""
    keep = b.KN_ROOT
    try:
        with tempfile.TemporaryDirectory() as t:
            b.KN_ROOT = t
            for x in (d, with_simple(d)):
                ff = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES)) if x is not d else figs()
                for lang in ("ja", "en"):
                    h = b.render(x, lang, "2026-11-24", "2026-11", ff)[0]
                    assert h.count('class="fl-col"') == 0 and '<section class="md" id="columns">' in h and '<p class="fl-colh">' not in h, "行き先が無ければ札は0枚"
            open(os.path.join(t, "guide-balancing-market.html"), "w").write("<html></html>")
            h = b.render(d, "ja", "2026-11-24", "2026-11", figs())[0]
            c = sec(h, "columns")
            assert h.count('class="fl-col"') == 1 and 'href="/guide-balancing-market"' in c, "日本語の頁だけ置いた＝日本語に1枚"
            assert b.render(d, "en", "2026-11-24", "2026-11", figs())[0].count('class="fl-col"') == 0, "英語の頁が無ければ英語は0枚"
            os.makedirs(os.path.join(t, "en"))
            open(os.path.join(t, "en", "guide-balancing-market.html"), "w").write("<html></html>")
            h = b.render(d, "en", "2026-11-24", "2026-11", figs())[0]
            assert h.count('class="fl-col"') == 1 and 'href="/en/guide-balancing-market"' in sec(h, "columns")
            for k, v in b.COLS.items():
                for rel in (v[0] + ".html", os.path.join("en", v[0] + ".html")):
                    open(os.path.join(t, rel), "w").write("<html></html>")
            for lang in ("ja", "en"):
                x = with_simple(d)
                h = b.render(x, lang, "2026-11-24", "2026-11", figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES)))[0]
                check_page(h, lang, x, ORDER_S)
                assert sec(h, "columns").count('class="fl-col"') == 16, "連載14本＋あわせて読む2本"
                for sid in ("outlook", "national", "jepx", "schedule", "accuracy"):
                    assert 'class="fl-col"' in sec(h, sid), sid
                hrefs = re.findall(r'<a class="fl-col" href="([^"]+)"', h)
                assert all(x.startswith("/" if lang == "ja" else "/en/") for x in hrefs), hrefs
    finally:
        b.KN_ROOT = keep


def make_long(made_on="2026-11-24"):
    """合成の長い先（outlook.json の long と同じ形）。"""
    D = datetime.date.fromisoformat(made_on)
    day = lambda k: (D + datetime.timedelta(days=k)).isoformat()  # noqa: E731
    weeks = [{"k": k, "from": day(7 * k - 6), "to": day(7 * k)} for k in range(1, 9)]
    months = [{"key": "2026-11", "label": "当月の残り", "from": day(1), "to": "2026-11-30"}, {"key": "2026-12", "label": "翌月", "from": "2026-12-01", "to": "2026-12-31"},
              {"key": "2027-01", "label": "翌々月", "from": "2027-01-01", "to": "2027-01-31"}, {"key": "2027-02", "label": "3か月先", "from": "2027-02-01", "to": "2027-02-28"}]
    pr = lambda v: {"mid": v, "lo80": v * 0.8, "hi80": v * 1.25, "lo50": v * 0.9, "hi50": v * 1.1}  # noqa: E731
    nat = {c: {"weeks": [{"k": k, "price": pr(2.0 + i), "req": {"mid": 1000.0 + i, "basis": "level"}, "band_is": "80%" if k <= 2 else "目安"} for k in range(1, 9)],
               "months": [dict({"key": m["key"], "price": pr(2.0 + i), "req": {"mid": 1000.0 + i, "basis": "level"}, "band_is": "目安", "known_days": 20 if j == 0 else 0},
                               **({"month_mid": 2.5 + i} if j == 0 else {})) for j, m in enumerate(months)]} for i, (c, _) in enumerate(CODES)}
    area = {c: {a: {"days": [{"date": day(h), "price": pr(1.5)} for h in range(1, 8)], "weeks": [{"k": k, "price": pr(1.5)} for k in range(1, 9)],
                    "months": [{"key": m["key"], "price": pr(1.5)} for m in months], "req": {"weeks": [], "months": []}} for a in b.AREAS9} for c, _ in CODES}
    area["1-1"]["四国"]["weeks"][0]["price"] = {"mid": None}                 # 落札の無い所＝「—」
    sk = lambda: {"weeks": [{"k": k, "n": 100, "n_indep": 20, "mae": 0.3 + k / 10, "mae_naive": 0.35 + k / 10, "cover80": 0.8, "band_is": "80%" if k <= 2 else "目安"} for k in range(1, 9)],  # noqa: E731
                  "months": [{"h": h, "n": 50, "n_indep": n, "mae": 0.5, "mae_naive": 0.6, "cover80": 0.4, "band_is": "目安"} for h, n in (("当月の残り", 5), ("1か月先", 4), ("2か月先", 3), ("3か月先", 2))]}
    skill = {c: sk() for c, _ in CODES}
    skill["area"] = {c: sk() for c, _ in CODES}
    return {"made_on": made_on, "weeks": weeks, "months": months, "national": nat, "area": area,
            "table": {"1-0": {"全国": [{"month": "2026-11", "mw": 1526.1}, {"month": "2026-12", "mw": 1500.7}]}}, "skill": skill,
            "scheduled": [{"date": "2026-12-01", "kind": "need", "title": "必要量の表の月替わり（表の値の変わり・MW）", "effect": {"1-0": -25.4}},
                          {"date": "2026-12-01", "kind": "need", "title": "必要量の表の月替わりで買う量が変わる", "effect": {}, "source_url": "https://www.eprx.or.jp/information/requirements_table.php"},
                          {"date": "2026-12-05", "kind": "outage", "title": "ある火力発電所 1号機 の停止（中部）", "effect": {"mw": 700.0, "end_planned": "2026-12-06", "fuel": "火力"}},
                          {"date": "2026-12-29", "kind": "holiday", "title": "年末年始（休日の多い時期）", "effect": {}},
                          {"date": "2027-01-05", "kind": "other", "title": "売主の都合", "effect": {}}],
            "notes": ["決まりが今のままなら、の見通しです。", "予定に載っている決まりの変わり目は、下の一覧（scheduled）です。"],
            "rule_share": {"share_err": 0.734, "share_rows": 0.616, "n": 3430, "days": ["2026-09-01", "2026-10-01"]},
            "req_basis": {c: "level" for c, _ in CODES}, "basis": {}, "past_weeks": {}}



def with_simple(d, show=None, **kw):
    """見通しの段の材料（long.show・area_hist〔始めの日と28日の値〕）つきの入力。kw は with_outlook へ（weather=False・outages=False＝その材料が無い日）。"""
    x = with_outlook(d, **kw)
    L = make_long(x["made_on"])
    D = datetime.date.fromisoformat(x["made_on"])
    L["area_hist"] = {c: {a: {"from": (D - datetime.timedelta(days=27)).isoformat(), "prices": [1.0 + i / 100 for i in range(28)]} for a in b.AREAS9} for c, _ in CODES}
    L["area_hist"]["1-1"]["四国"] = {"from": (D - datetime.timedelta(days=27)).isoformat(), "prices": [None] * 28}
    sh = {c: {a: {"tomorrow": True, "weeks": 2, "n_tomorrow": 50, "cover_tomorrow": 0.8, "n_indep_w1": 20, "cover_w1": 0.81} for a in ["全国"] + list(b.AREAS9)} for c, _ in CODES}
    sh["1-0"]["東京"] = {"tomorrow": True, "weeks": 0, "n_tomorrow": 50, "cover_tomorrow": 0.8}       # あすだけ
    sh["3-1"]["東京"] = {"tomorrow": False, "weeks": 1, "n_indep_w1": 20, "cover_w1": 0.8}            # 週だけ
    sh["1-1"]["四国"] = {"tomorrow": False, "weeks": 0}                                                # 出さない
    L["show"] = show or sh
    L["weeks"] = L["weeks"][:4]
    L["table"]["1-0"]["関西"] = [{"month": "2026-11", "mw": 100.0}, {"month": "2026-12", "mw": 112.0}]
    L["table"]["1-0"]["東京"] = [{"month": "2026-11", "mw": 389.0}, {"month": "2026-12", "mw": 368.7}]
    x["outlook"]["long"] = L
    x["figs"]["outlook"] = list(b.OFIG_NAMES) + list(b.LFIG_NAMES)
    # bin/market_flash.py の slim の束と同じ形の材料（context.outages.units＝200MW以上・同じ号機の同じ期間は1行）と、台帳（past）・成績（track）
    day = lambda k: (D + datetime.timedelta(days=k)).isoformat()  # noqa: E731
    cx = x["outlook"]["context"]
    if cx.get("outages"):
        big = cx["outages"].pop("big")
        cx["outages"]["units"] = [{k: v for k, v in u.items() if k != "change"} for u in big] + [
            {"plant": "ある揚水発電所", "unit": "1号機", "mw": 300.0, "area": "関西", "fuel": "揚水", "kind": "計画停止", "start": day(8), "end_planned": day(30)},      # 同じ号機の続きの登録＝1本にまとまる
            {"plant": "別の揚水発電所", "unit": "単独", "mw": 250.0, "area": "中部", "fuel": "揚水", "kind": "計画停止", "start": day(20), "end_planned": day(25)},    # 14日より先＝図に出ない
            {"plant": "ある火力発電所", "unit": "3号機", "mw": 700.0, "area": "東京", "fuel": "火力", "kind": "出力低下", "start": day(4), "end_planned": None}]
        cx["outages"]["window"] = [day(0), day(14)]
        cx["outages"]["min_mw"] = 200
        cx["outages"]["by_area_next7"] = {a: {"火力": 1000.0 + 10 * i, "揚水": 100.0 * i, "原子力": 500.0} for i, a in enumerate(b.AREAS9)}
    if cx.get("reserve"):
        cx["reserve"]["ahead2"][0]["source"] = "two_day"
    x["outlook"]["past"] = {"from": day(-27), "days": 28, "live_from": None,
                            "nat": {c: [[2.0 + i * 0.5, 1.6 + i * 0.5, 2.5 + i * 0.5]] * 27 + [None] for i, (c, _) in enumerate(CODES)},
                            "area": {c: {a: [1.4] * 28 for a in b.AREAS9} for c, _ in CODES}}
    x["outlook"]["track"] = {"since": None, "n": 0, "h1": {"days": 0, "from": None, "to": None, "by_code": {}}}
    return x


def visible_text(h):
    h = re.sub(r"<script.*?</script>", " ", h, flags=re.S)
    h = re.sub(r"<style.*?</style>", " ", h, flags=re.S)
    return re.sub(r"<[^>]+>", " ", h)


def embed_tests(d):
    """図の埋め込み（2026-12-04）: 他のサイトに貼る図の頁（日英13枚ずつ）と貼り方の頁。noindex・ヘッダ／計測なし・出どころの普通のリンク・1枚の図だけの数字・
    見通しの無い日も頁は在る（貼られた先を 404 にしない）・貼り方の頁に全部の図の貼るコード・iframe を許すのは /embed/ の下だけ。"""
    names = [n for n, _ in b.EMBED_AREAS] + [n for n, _ in b.EMBED_STATIC]
    x = with_simple(d)
    for day, dd in (("見通しのある日", x), ("見通しの無い日", d)):
        emb = b.embed_pages(dd, figs())
        assert len(emb) == 2 * len(names) and all(b.embed_rel(l, n) in emb for l in ("ja", "en") for n in names), (day, sorted(emb)[:3])
        for rel, raw in emb.items():
            h = raw.decode("utf-8")
            lang = "en" if rel.startswith("en/") else "ja"
            assert '<meta name="robots" content="noindex,follow">' in h and ('<html lang="%s">' % lang) in h, rel
            assert "header.js" not in h and "googletagmanager" not in h and "nofollow" not in h and "rel=" not in re.sub(r"<link[^>]*>", "", h), rel
            link = b.BASE + (b.PATH if lang == "ja" else b.PATH_EN) + "?utm_source=embed"
            m = re.search(r'<a href="%s[^"]*" target="_blank">(出典: サイエンスエックス 市場ノート 見通し|Source: ScienceX, Battery Storage Market Notes: Daily Outlook)</a>' % re.escape(link), h)
            assert m, (rel, "出どころのリンクが無い")
            assert b.BASE + (b.HOW if lang == "ja" else b.HOW_EN) in h, rel
            assert not b.safety([h], b.brp.FORBIDDEN if lang == "ja" else b.brp.FORBIDDEN_EN), (rel, b.safety([h]))
            assert "<table" not in h, rel
            if "areas-" in rel:
                if dd is x:
                    js = json.loads(htmllib.unescape(re.search(r'id="fl-area-data">(.*?)</script>', h, re.S).group(1)).replace("<\\/", "</"))
                    c = dict(b.EMBED_AREAS)[rel.split("/")[-1][:-5]]
                    assert js["codes"] == [c] and list(js["hm"]) == [c] and set(js.get("wq") or [c]) <= {c}, (rel, js["codes"], list(js["hm"]))
                    assert js["slugs"] == ["hokkaido", "tohoku", "tokyo", "chubu", "hokuriku", "kansai", "chugoku", "shikoku", "kyushu"], rel   # 管区の並びは固定
                    assert "function cmp(" in h and "function setArea" not in h and "scixEmbed" in h and 'class="fl-cmp"' in h, rel
                else:
                    assert "fl-area-data" not in h and "<script" not in h, rel
            else:
                assert ("%s/%s.svg" % (b.PATH if lang == "ja" else b.PATH_EN, dict(b.EMBED_STATIC)[rel.split("/")[-1][:-5]])) in h, rel
        for lang in ("ja", "en"):
            how, core = b.embed_howto(dd, figs(), lang)
            assert 'content="index,follow' in how and not b.safety([core], b.brp.FORBIDDEN if lang == "ja" else b.brp.FORBIDDEN_EN), lang
            for n in names:
                assert 'id="%s"' % n in how and htmllib.escape(b.embed_url(lang, n), quote=True) in how and 'src="%s"' % b.embed_url(lang, n, False) in how, (lang, n)
            assert how.count("<iframe") >= len(names) and "nofollow" not in how and "scixEmbed" in how, lang
    # 貼り方の頁は日付や数字で毎日変わらない（見通しのある日とない日で同じ）
    assert b.embed_howto(x, figs(), "ja")[0] == b.embed_howto(d, figs(), "ja")[0]
    # iframe を許すのは /embed/・/en/embed/ の下だけ
    vc = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vercel.json"), encoding="utf-8"))
    hd = {r["source"]: {h["key"]: h["value"] for h in r["headers"]} for r in vc["headers"] if any(h["key"] in ("X-Frame-Options", "Content-Security-Policy") for h in r["headers"])}
    allsrc = [s for s, v in hd.items() if "X-Frame-Options" in v]
    emb_src = [s for s, v in hd.items() if "frame-ancestors" in v.get("Content-Security-Policy", "")]
    assert len(allsrc) == 1 and "embed/" in allsrc[0] and "(?!" in allsrc[0] and hd[allsrc[0]]["X-Frame-Options"] == "SAMEORIGIN", hd
    assert len(emb_src) == 1 and "X-Frame-Options" not in hd[emb_src[0]] and hd[emb_src[0]]["Content-Security-Policy"] == "frame-ancestors *", hd


def make_movers(x, is_tomorrow=False, outlook_area=None):
    """合成の「大きく動いた所」（bin/market_movers.py の eprx.movers と同じ形）。管区の無い行と、公開してはいけない語の入った行を1つずつ混ぜる（頁はその行だけ落とす）。"""
    day = x["eprx"]["day"]["date"]
    pd = (datetime.date.fromisoformat(day) - datetime.timedelta(days=1)).isoformat()
    nx = lambda k: (datetime.date.fromisoformat(day) + datetime.timedelta(days=k)).isoformat()  # noqa: E731
    mv = {"ok": True, "v": 1, "made_on": day, "day": day, "prev_day": pd, "is_tomorrow": is_tomorrow,
          "rule": {"min_price": 1.0, "min_abs": 0.5, "min_rate": 0.3, "min_won": 5.0, "max": 5, "hit": 0.7, "hit_n": 15, "since": "2026-03-14"},
          "moves": [
              {"area": "東京", "dir": "up", "lead": "2-1", "prev": {"price": 0.87, "req": 87.0, "bid": 400.0}, "cur": {"price": 2.12, "req": 237.0, "bid": 330.0},
               "also": [{"code": "1-0", "prev": 1.0, "cur": 1.5}, {"code": "4-0", "prev": 1.0, "cur": 1.6}],
               "side": {"kind": "both", "ja": "送配電会社が買う量は、87MWから237MWに増えました。", "en": "The volume the grid company bought went from 87 MW to 237 MW."},
               "reasons": [{"kind": "pumped", "cert": "sure", "ja": "東京の送配電会社は、揚水発電所を契約で確保しています。", "en": "The Tokyo grid company has pumped storage under contract."}]},
              {"area": "九州", "dir": "down", "lead": "3-2", "prev": {"price": 3.84, "req": 211.0, "bid": 478.0}, "cur": {"price": 1.21, "req": 211.0, "bid": 603.0}, "also": [],
               "side": {"kind": "bid", "ja": "売り手の申し込みは、478MWから603MWに増えました。", "en": "Offers went from 478 MW to 603 MW."},
               "reasons": [{"kind": "unknown", "cert": "unknown", "ja": "そうなった出来事は、まだ分かっていません。", "en": "Not yet known."}]},
              {"area": "沖縄", "dir": "up", "lead": "1-0", "prev": {"price": 1.0, "req": 1.0, "bid": 1.0}, "cur": {"price": 2.0, "req": 1.0, "bid": 1.0}, "also": [],
               "side": {"kind": "price", "ja": "沖縄の行。", "en": "Okinawa row."}, "reasons": []},
              {"area": "北陸", "dir": "up", "lead": "1-0", "prev": {"price": 1.9, "req": 66.0, "bid": 52.0}, "cur": {"price": 2.49, "req": 66.0, "bid": 18.0}, "also": [],
               "side": {"kind": "bid", "ja": "売主の申し込みが減りました。", "en": "Sellers offered less."}, "reasons": []}],
          "ahead": {"from": nx(1), "to": nx(7), "items": [
              {"date": nx(1), "date_end": None, "kind": "weekday", "area": None, "cert": "sure", "ja": "あすの行。", "en": "Tomorrow row.",
               "effect_cert": "probably", "effect_ja": "これまで、37回のうち36回、上がりました。", "effect_en": "Rose 36 times out of 37."},
              {"date": nx(3), "date_end": None, "kind": "outage", "area": "東北", "cert": "sure", "ja": "東北の停止の行。", "en": "Tohoku outage row."},
              {"date": nx(4), "date_end": None, "kind": "event", "area": None, "cert": "sure", "ja": "地番 12-3 の行。", "en": "Lot row."}],
              "note_ja": "発電所の停止と揚水発電所の計画は、変わることがあります。", "note_en": "Plans for plant outages and pumped storage can change."},
          "sources": {"ja": "取引所", "en": "EPRX"}}
    if outlook_area:
        mv["outlook_area"] = outlook_area
    y = copy.deepcopy(x)
    y["eprx"]["movers"] = mv
    return y


def movers_tests(d):
    """きょうの要点の頭（2026-12-06 中島「毎日同じことしか書いてない。…ちゃんと仕事して」）: 大きく動いた所・これから1週間で変わる事・見通し（日による上がり下がりが言える所だけ）・管区の違い。
    eprx.movers が無い・ok でない・受渡日が違う日は、今までの頭のまま（1文字も変わらない）。「今月の動き3つ」は報道発表の道具が読める形のまま。"""
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    x = with_simple(d)
    base = {lang: b.render(x, lang, "2026-11-24", "2026-11", allf)[0] for lang in ("ja", "en")}
    for bad in ({"ok": False, "v": 1, "why": "x"}, dict(make_movers(x)["eprx"]["movers"], day="2026-11-01"), dict(make_movers(x)["eprx"]["movers"], moves=None)):
        y = copy.deepcopy(x)
        y["eprx"]["movers"] = bad
        for lang in ("ja", "en"):
            assert b.render(y, lang, "2026-11-24", "2026-11", allf)[0] == base[lang], "使えない movers の日は今の頁のまま"
    day = x["eprx"]["day"]["date"]
    for lang in ("ja", "en"):
        J = lang == "ja"
        y = make_movers(x)
        html, moves, _, core = b.render(y, lang, "2026-11-24", "2026-11", allf)
        check_page(html, lang, y, ORDER_S)
        no_none(html, "movers")
        if J:
            check_moves(html, moves)
            assert moves == b.render(x, lang, "2026-11-24", "2026-11", allf)[1], "今月の動き3つの文は前と同じ"
        assert not b.safety([core]) and not b.safety([core], b.brp.FORBIDDEN_EN if not J else None), "公開してはいけない語の行は落とす（頁は止めない）"
        td = sec(html, "today")
        vt = htmllib.unescape(visible_text(td))
        assert ("きょう%sの値段（速報値）" % b.dw(day, lang) if J else "Today's prices, %s (preliminary)" % b.dw(day, lang)) in vt
        assert td.count('<ol class="fl-mvs">') == 1 and len(re.findall(r"(?s)<ol class=\"fl-mvs\">(.*?)</ol>", td)[0].split("<li>")) - 1 == 2, "管区の無い行・語の当たる行は出さない"
        assert ("東京の二次調整力①：" if J else "Tokyo, secondary reserve 1:") in vt and ("0.87円 → 2.12円（上がりました）" if J else "0.87 → 2.12 yen (up)") in vt
        assert ("同じ日に、一次調整力・複合商品も上がりました。" if J else "Primary reserve and composite product also went up the same day.") in vt
        assert ("出来事はまだ分かっていません" if J else "Cause not yet identified") in vt and vt.count("出来事はまだ分かっていません" if J else "Cause not yet identified") == 2, "分からない行は札だけ（＋読み方の中で1回）"
        y4 = copy.deepcopy(y)                                              # 訳の文に「◯日ぶん」が出る日は、意味の1文を、その文より前に（出ない日は書かない）
        y4["eprx"]["movers"]["moves"][1]["reasons"] = [{"kind": "x", "cert": "probably", "ja": "24日ぶんは、ごく安い申し込みが買われました。", "en": "For Nov 24, very cheap offers were bought."}]
        vt4 = htmllib.unescape(visible_text(sec(b.render(y4, lang, "2026-11-24", "2026-11", allf)[0], "today")))
        if J:
            assert re.search(r"「\d+日ぶん」は、\d+日に使う待機を、前の日の\d+日に売り買いした分です。", vt4) and vt4.index("日に使う待機を、前の日の") < vt4.index("日ぶんは"), "◯日ぶんの意味を、初めて出る所の前に1文"
            assert "日に使う待機を、前の日の" not in vt, "◯日ぶんが出ない日は書かない"
        else:
            assert "means the standby used on" in vt4 and vt4.index("means the standby used on") < vt4.index("For Nov 24,") and "means the standby used on" not in vt
        y2 = copy.deepcopy(y)                                              # 毎日の回が「分かった所まで」を書いた行（kind = partial）: 札はそのまま・確かさの札は付けずに文を出す
        y2["eprx"]["movers"]["moves"][1]["reasons"] = [{"kind": "partial", "cert": "unknown", "ja": "分かった所までの文です。", "en": "Known so far."}]
        td2 = sec(b.render(y2, lang, "2026-11-24", "2026-11", allf)[0], "today")
        vt2 = htmllib.unescape(visible_text(td2))
        assert ("分かった所までの文です。" if J else "Known so far.") in vt2 and ("分かった所までの文です。" if J else "Known so far.") not in vt, "分かった所までの文が出る"
        assert vt2.count("出来事はまだ分かっていません" if J else "Cause not yet identified") == 2 and td2.count('<span class="fl-cert">') == td.count('<span class="fl-cert">'), "分かった所までの行は、分からないの札のまま"
        assert "沖縄" not in vt and "Okinawa" not in vt and "売主" not in html and "Sellers" not in vt and "地番" not in html
        assert '<details class="fl-nd">' in td, "値段が動くしくみの説明は、たたんで1回"
        assert ("全国の平均: 一次調整力" if J else "National averages: primary reserve") in vt and 'href="#national"' in td
        assert ("これから1週間で変わる事" if J else "What changes in the next 7 days") in vt and td.count('<ul class="fl-ahs">') == 1
        assert ("あすの行。" if J else "Tomorrow row.") in vt and ("おそらく、です" if J else "Probably") in vt and ("東北の停止の行。" if J else "Tohoku outage row.") in vt
        assert vt.count("変わることがあります" if J else "can change") == 1, "計画の注は1回"
        assert ("上がるか下がるかは、過去のデータではほとんど読めません" if J else "can hardly be predicted from past data") not in vt, "毎日同じ段落は出さない"
        assert ("ほかの管区と待機は、日による上がり下がりを過去のデータでは読めません。そこで、いまの値段が続くとした見通しと幅を、図に出しています。" if J else
                "For other areas and products, past data cannot tell whether the next day will be higher or lower") in vt
        assert td.count('<span class="fl-nat">') == 1 and len(re.findall(r'<span class="fl-ao" data-area="([a-z]+)" hidden>', td)) == 9
        assert htmllib.unescape(td.split('<span class="fl-nat">')[1].split("</span>")[0]) == b.lead_text(y, y["outlook"]["long"], lang, b.NAT)[0], "日による上がり下がりが無い日は、全国の水準と幅"
        assert ("これから7日" if J else "Next 7 days") not in vt and "#schedule" in td and "#outlook" in td
        assert ("管区を並べると" if J else "Across areas") in vt
        assert ".fl-mvs" in html and ".fl-mvs" not in base[lang], "新しい頭の飾りは、新しい頭の日だけ"
        y3 = make_movers(x)
        y3["eprx"]["movers"]["made_on"] = "2026-11-30"                               # 束を作った日より前の受渡日（古い日）は、日付だけの見出し
        assert ("%sの値段（速報値）" % b.dw(day, lang) if J else "Prices for %s (preliminary)" % b.dw(day, lang)) in htmllib.unescape(sec(b.render(y3, lang, "2026-11-24", "2026-11", allf)[0], "today"))
        # あすの分まで在る日の見出し
        h2 = b.render(make_movers(x, is_tomorrow=True), lang, "2026-11-24", "2026-11", allf)[0]
        assert ("%sの値段が決まりました（前の日の午後に公表・速報値）" % b.dw(day, lang) if J else "Prices for %s are set (published the afternoon before, preliminary)" % b.dw(day, lang)) in htmllib.unescape(sec(h2, "today"))
        assert ("あす%s" % b.dw(day, lang)) not in htmllib.unescape(sec(h2, "today")), "頁は次の日の朝も読まれる＝「あす」と書かず日付で"
        # 更新の日時（2026-12-07 中島「何月ナン日のナン時更新とちゃんと分かるようにして」）: 頭に「◯月◯日（◯）◯:◯◯ 更新」と値段を取った日時
        pmx = dict(make_movers(x, is_tomorrow=True), generated_at="2026-11-24T14:52:10+09:00",
                   fetch={"mode": "pm", "eprx_at": "2026-11-24T14:45:20+09:00", "jepx_at": "2026-11-24T14:47:01+09:00"})
        hp = b.render(pmx, lang, "2026-11-24", "2026-11", allf)[0]
        hero = htmllib.unescape(head_of(hp))
        assert ('<time datetime="2026-11-24T14:52+09:00">%s%s14:52%s</time>' % (b.dw("2026-11-24", lang), "" if J else ", ", "" if J else " JST")) in hero, "頭に更新の日時"
        assert ("毎日15時すぎに次の日の値段を足し、朝7時ごろに見通しを作り直します。" if J else "Next-day prices added after 15:00 JST; outlook rebuilt around 7:00 JST.") in hero   # 頭は1段（2026-12-15）
        assert ("値段の取得</small> 11月24日 14:45" if J else "Prices fetched</small> Nov 24 14:45 JST") in hero, "札に値段を取った日時"
        assert ("毎日更新（見通し）" if J else "Updated daily (outlook)") in hero and ("毎朝" not in hero if J else "every morning" not in hero)
        # 午後の版で見通しが「作った日の次の次の日」から始まる日: 札と図は「あす」と書かず日付（頁は次の日の朝も読まれる）
        pm2 = copy.deepcopy(pmx)
        for c, v in (pm2["outlook"].get("daily") or {}).items():
            for r in v.get("fcst") or []:
                r["date"] = (datetime.date.fromisoformat(r["date"]) + datetime.timedelta(days=1)).isoformat()
        first = pm2["outlook"]["daily"]["1-0"]["fcst"][0]["date"]
        hp2 = b.render(pm2, lang, "2026-11-24", "2026-11", allf)[0]
        dj = json.loads(hp2.split('id="fl-area-data">')[1].split("</script>")[0])
        assert dj["tw"] == b.dw(first, lang) and dj["twc"] == b.dw(first, lang), "図の札の日の呼び方が日付"
        vt2 = htmllib.unescape(sec(hp2, "today"))
        assert (b.dw(first, lang) + " ") in vt2 if J else ("on " + b.dw(first, lang)) in vt2, "要点の見通しの文が日付"
        assert ("あす " not in vt2) if J else ("tomorrow (" not in vt2), "午後の版の要点に「あす」の見通しを書かない"
        amx = dict(make_movers(x), generated_at="2026-11-24T06:31:00+09:00")          # 朝の版（取得の記録なし）: 更新の日時は出し、札は今までの「◯月◯日の朝」
        ha = htmllib.unescape(head_of(b.render(amx, lang, "2026-11-24", "2026-11", allf)[0]))
        assert (("%s6:31" if J else "%s, 6:31") % b.dw("2026-11-24", lang)) in ha and ("毎朝7時ごろに" if J else "Rebuilt every morning around 7:00 JST") in ha
        assert ("公表データの取り直し</small> 11月24日の朝" if J else "Data re-fetched</small> on the morning of Nov 24") in ha
        # 見通しの式（仕事 A）が日による上がり下がりを言える所: その文だけ（全国の行と、その管区の行）
        nd = {"date": "2026-11-24", "kind": "off_to_weekday", "dir": "up", "hit": 36 / 37, "n": 37, "why_ja": "あ", "why_en": "a"}
        for z in (make_movers(x, outlook_area={"3-2": {"九州": {"next_dir": nd}}}),
                  dict(make_movers(x), outlook=dict(x["outlook"], area={"3-2": {"九州": {"next_dir": nd}}}))):
            h3 = b.render(z, lang, "2026-11-24", "2026-11", allf)[0]
            t3 = sec(h3, "today")
            want_nat = ("%sは、休みの日のあとの平日に戻ります。次の所は、前の日より高くなりやすい見通しです（4月1日から、休みの日から平日に替わった日に上がった回数）: 九州の三次調整力②（37回のうち36回）。" % b.dw("2026-11-24", lang)) if J else \
                "On %s, it returns to a weekday after non-working days. These are likely to be higher than the day before (since Apr 1, how often they rose on days going from a non-working day to a weekday): Tertiary reserve 2 in Kyushu (36 of 37)." % b.dw("2026-11-24", lang)
            want = ("九州の三次調整力②は、%sは休みの日のあとの平日に戻るので、高くなりやすい見通しです（4月1日から、休みの日から平日に替わった日の37回のうち36回、上がりました）。" % b.dw("2026-11-24", lang)) if J else \
                "Tertiary reserve 2 in Kyushu is likely to be higher on %s, as it returns to a weekday after non-working days (since Apr 1, it rose on 36 of 37 days going from a non-working day to a weekday)." % b.dw("2026-11-24", lang)
            assert htmllib.unescape(t3.split('<span class="fl-nat">')[1].split("</span>")[0]) == want_nat, htmllib.unescape(t3.split('<span class="fl-nat">')[1].split("</span>")[0])
            assert want in htmllib.unescape(t3.split('<span class="fl-ao" data-area="kyushu" hidden>')[1].split("</span>")[0])
            ahd = htmllib.unescape(t3.split('<ul class="fl-ahs">')[1].split("</ul>")[0])
            assert ("あすの行。" if J else "Tomorrow row.") in ahd and ("37回のうち36回、上がりました" if J else "Rose 36 times") not in ahd, "見通しの段で名指しする日は、1週間の段では日付だけ（同じ話を2回しない）"
            assert htmllib.unescape(t3.split('<span class="fl-ao" data-area="tokyo" hidden>')[1].split("</span>")[0]) == b.lead_text(z, z["outlook"]["long"], lang, "東京")[0]
        # 平日と休みの日を分けた見通し（いまの水準と4月からの真ん中の値が同じ向きに2倍以上ちがう所だけ・幅つき）
        days = [{"date": "2026-11-24", "off": False, "mid": 4.1, "lo80": 0.44, "hi80": 39.23}, {"date": "2026-11-28", "off": True, "mid": 0.39, "lo80": 0.03, "hi80": 4.3}]
        same = {"adopted": True, "weekday": 4.1, "off": 0.39, "fy": {"from": "2026-04-01", "weekday_med": 3.5, "off_med": 0.38}}
        rev = dict(same, fy={"from": "2026-04-01", "weekday_med": 0.3, "off_med": 3.0})
        h4 = htmllib.unescape(sec(b.render(make_movers(x, outlook_area={"3-2": {"九州": {"daytype": same, "days": days}}}), lang, "2026-11-24", "2026-11", allf)[0], "today"))
        assert ("九州の三次調整力②は、%sなど平日が4.10円前後（0.44〜39.2円）、%sなど休みの日が0.39円前後（0.03〜4.30円）" % (b.dw("2026-11-24", lang), b.dw("2026-11-28", lang)) if J else
                "Tertiary reserve 2 in Kyushu: around 4.10 yen on weekdays such as %s (0.44–39.2 yen) and around 0.39 yen on non-working days such as %s (0.03–4.30 yen)" % (b.dw("2026-11-24", lang), b.dw("2026-11-28", lang))) in h4, h4
        h5 = htmllib.unescape(sec(b.render(make_movers(x, outlook_area={"3-2": {"九州": {"daytype": rev, "days": days}}}), lang, "2026-11-24", "2026-11", allf)[0], "today"))
        assert ("平日と休みの日で値段が大きく違う所" if J else "Where weekday and non-working-day prices differ") not in h5, "いまの水準と4月からの向きが逆の所は頭に出さない"


def simple_tests(d):
    """見通し（2026-11-29 中島「当たらないことは出さなくていい。もっとスッとみんなが理解できて役立つように」・「見通しは管区事にならないの？」）。"""
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    base = {lang: b.render(d, lang, "2026-11-24", "2026-11", figs())[0] for lang in ("ja", "en")}
    # 1) 見通しが ok でも、long・show が無い日は実績だけの頁（旗なしの頁と1文字も違わない）
    for x in (with_outlook(d), dict(with_simple(d), outlook=dict(with_simple(d)["outlook"], long=dict(with_simple(d)["outlook"]["long"], show={})))):
        for lang in ("ja", "en"):
            assert b.render(x, lang, "2026-11-24", "2026-11", allf)[0] == base[lang], "show が無い日は今の頁と同じ"
    # 見通しが古い（数字を作った日と違う）日は、見通しの段を出さない
    y = with_simple(d)
    y["outlook"]["made_on"] = "2026-11-20"
    for lang in ("ja", "en"):
        check_page(b.render(y, lang, "2026-11-24", "2026-11", allf)[0], lang, y, ORDER)
    y = with_simple(d)
    y["outlook"]["long"]["made_on"] = "2026-11-20"
    check_page(b.render(y, "ja", "2026-11-24", "2026-11", allf)[0], "ja", y, ORDER)
    # 2) 見通しの段
    x = with_simple(d)
    L = x["outlook"]["long"]
    rd = x["eprx"]["latest_day"]
    for lang in ("ja", "en"):
        J = lang == "ja"
        html, moves, _, core = b.render(x, lang, "2026-11-24", "2026-11", allf)
        P = check_page(html, lang, x, ORDER_S)
        if J:
            check_moves(html, moves)
        assert not b.safety([core]) and not b.safety([core], b.brp.FORBIDDEN_EN if lang == "en" else None), (b.safety([core]), lang)
        o, sc, ac, td = sec(html, "outlook"), sec(html, "schedule"), sec(html, "accuracy"), sec(html, "today")
        vt = visible_text(o + sc + ac)
        for bad in ("目安", "※", "80%の幅", "50%の幅", "80% range", "50% range", "見通しの真ん中", "土台", "翌月", "3か月先", "5週先", "rough guide", "Next month"):
            assert bad not in vt, bad                                              # 当たらない物・専門の語を出さない
        assert 'id="area-pick"' in o and 'id="drivers"' in sc and 'id="grid"' in o, "ナレッジから結んでいる印を残す"
        for s_ in (o, sc):
            assert s_.count('<details class="fl-ad"') == 9 and s_.count('<div class="fl-nat">') == 1, "全国＋9管区（見通しと決まっている事）"
        tk = o[o.index('<details class="fl-ad" data-area="tokyo"'):].split("</details>")[0]
        c10 = tk[tk.index('<div class="n">%s</div>' % b.esc(b.PROD_JA["1-0"] if J else b.PROD_EN["1-0"])):].split('<div class="fl-card">')[0]
        assert ("あす" if J else "Tomorrow") in c10 and ("これから1週間" if J else "Next 7 days") not in c10.split('class="fl-why"')[0], "東京の一次調整力はあすだけ"
        c31 = tk[tk.index('<div class="n">%s</div>' % b.esc(b.PROD_JA["3-1"] if J else b.PROD_EN["3-1"])):].split('<div class="fl-card">')[0]
        assert ("あす" if J else "Tomorrow") not in c31.split('class="fl-why"')[0] and ("これから1週間" if J else "Next 7 days") in c31, "東京の三次①は週だけ"
        cards = "".join(re.findall(r'(?s)<div class="fl-cards">.*?</details>', o)) + o.split('<div class="fl-nat">')[1].split("<details")[0]
        assert "Next week" not in visible_text(cards).replace("next week", ""), "札の英語は Next 7 days（来週と読めないように）"
        sk = o[o.index('<details class="fl-ad" data-area="shikoku"'):].split("</details>")[0]
        assert sk.count('<div class="fl-card">') == 6 and ("見通しを出していない待機の種類" if J else "Types of standby without an outlook") in sk, "出さない商品は札を出さず1行だけ"
        assert ('<div class="n">%s</div>' % b.esc(b.PROD_JA["1-1"] if J else b.PROD_EN["1-1"])) not in sk, "出さない商品の札は無い"
        assert "dealroom.scix.co.jp" not in o, "見通しの段（管区ごと）に宣伝を入れない（2026-12-17 中島「ナレッジの価値をなくしてまで広告しない」）"
        assert html.count("1kW の設備を30分待機させた時に受け取る額" if J else "1 kW of equipment earns for 30 minutes on standby") == 1 and o.count("円（1kW・30分あたり）" if J else "yen per kW, per 30 minutes") <= 4, "単位の説明は1回"
        assert html.count('<section id="words">') == 1 and html.index('<section id="words">') < html.index('id="today"'), "このページの言葉は、ページの頭のすぐ下に1回（2026-12-01）"
        # 2026-12-20 素人の目: 種類の早見7つ（速さは「くわしく」の札と同じ字）・値段の単位・確かさの印の意味・kW と kWh
        kinds = re.findall(r'(?s)<ul class="fl-ez-kinds".*?</ul>', html)
        n_btn = len(re.findall(r'<button type="button" data-code="', re.search(r'(?s)<div class="fl-ez-row fl-ez-code".*?</div>', html).group(0)))
        assert len(kinds) == 1 and kinds[0].count("<li>") == n_btn >= 5, "種類のボタンと同じ数の早見が1つ"
        for c_ in ("1-0", "2-1", "2-2", "3-1", "3-2"):
            if '<button type="button" data-code="%s"' % c_ in html:
                assert b.esc(b.PROD_HINT[c_][0 if J else 1]) in kinds[0], "速さの説明は、くわしくの札と同じ字: %s" % c_
        assert html.count('id="ez-unit"') == 1 and ("<small>円/kW・30分</small>" if J else "<small> yen/kW·30 min</small>") in html, "先頭の値段のカードに単位"
        assert htmllib.unescape(html).count("その理由がどれだけ確かかを示します" if J else "show how sure each explanation is") == 1, "確かさの印の意味は「きょうの要点」の頭に1回"
        assert ("kWh とは別です" if J else "different from kWh") in htmllib.unescape(html.split('<section id="words">')[1].split("</section>")[0]), "kW と kWh の違いは、このページの言葉に"
        assert "コマ" not in re.sub(r"(?s)<script.*?</script>", "", html).replace("「コマ」です", "") and "コマ" not in b.WORDS_NOTE_JA, "文の中に「コマ」を使わない（正式名の対応表の1回だけ）"
        # 2026-12-20 素人の目・第2便: 先頭の図の前の言葉と3つの市場・値段の幅の意味・図の説明の言葉をほどく・同じ注を繰り返さない
        fw = re.search(r'<p class="fl-key fl-first">(.*?)</p>', html)
        assert fw and ('id="c56map"' not in html or html.index('class="fl-key fl-first"') < html.index('id="c56map"')), "言葉と3つの市場の2行は、先頭の図より前に"
        assert ('href="#words"' in fw.group(1)) and ("待機＝頼まれたらすぐ出力を変えられる状態で待つこと" if J else "standby = being ready to change output") in htmllib.unescape(fw.group(1)), "待機・MW・管区・速報値と、くわしくの行き先"
        assert ("容量市場は4年先の電気の供給力を前もって買う市場" if J else "capacity market buys electricity supply capacity four years ahead") in htmllib.unescape(fw.group(1)), "3つの市場"
        vt_all = htmllib.unescape(visible_text(b.flash_plain(html, "ja" if J else "en")))
        assert ("10回のうち8回が入る範囲" if J else "holds 8 times in 10") in vt_all, "幅の意味を札に"
        if J:
            assert "過去の試し（昔のデータで同じ方法の見通しを出し、あとで実際の値と比べたもの）" in vt_all and "真ん中の値＝日ごとの値段を小さい順に並べた" in vt_all, "過去の試しと真ん中の値を初めて出る所で言う"
        assert not re.search(r"この値段は、[^。<>]{1,10}にある発電所や蓄電池の申し込みのうち、買われた分の平均です。" if J else r" It is the average price of the offers bought from power plants and batteries located there\.", vt_all), "管区の箱ごとに繰り返さない（頭の説明に1回）"
        ok_note = b.c56note_plain("全部の市場（一次調整力）に出し、待機を売るだけで。容量市場は、その月の年度の値段で落札した場合の額（月113〜147万円）を足しています。" if J else
                                   "All markets are used. The capacity market is included at the amount you would receive if won at the price for the fiscal year of that month (¥1.13–1.47M a month).", "ja" if J else "en")
        assert ("月113〜147万円" if J else "¥1.13–1.47M a month") in ok_note and ("落札" if J else "if won") not in ok_note and ("何年も先" if J else "years ahead") in ok_note and ("その月の年度" if J else "fiscal year of that month") in ok_note, "地図の注: 月の額はそのまま・落札を使わない"
        assert b.c56note_plain("月の額が読めない注", "ja") == "月の額が読めない注", "読めない時は元の注のまま"
        fp = b.flash_plain("北陸の電気が23円を超え、北海道では、余裕（広域予備率）が10%を切る30分が、1日48回のうち5回から42回に増えます。余裕が10%を切る時間は、三次調整力②の必要量に、小さい方の数字を使う決まりです。"
                           "確かめた大きさ: x。差は0.065円で、偶然でも出る大きさでした。中部で、X発電所が、また動ける予定です（発電情報公開システム＝発電所の停止の届け出の公開）。東京で、Y発電所が、また動ける予定です（発電情報公開システム＝発電所の停止の届け出の公開）。"
                           "の足し引き（あす: 2.17円→2.47円）", "ja") if J else None
        if J:
            assert "北陸の電気の値段（1kWh あたり）が23円を超え" in fp and "1日48個のうち5個から42個" in fp and "小さい方の版に替わる決まり" in fp, "電気の値段の単位・48個・小さい方の版"
            assert "過去のデータでの大きさ: x" in fp and "たまたま出た差と見分けられない大きさでした" in fp and "止まっていた期間を終えて、また動ける予定です" in fp, "見出し・偶然・また動ける"
            assert fp.count("発電情報公開システム＝発電所の停止の届け出の公開") == 1, "停止の注は最初の1回だけ"
            assert "足し引き（あす: 足す前 2.17円 → 足した後 2.47円）" in fp, "矢印の左右の意味"
        # きょうの要点: 全国の文と9管区の文（選んだ管区に替わる）・これから7日
        assert td.count('<span class="fl-nat">') == 1 and len(re.findall(r'<span class="fl-ao" data-area="([a-z]+)" hidden>', td)) == 9
        assert htmllib.unescape(td.split('<span class="fl-nat">')[1].split("</span>")[0]) == b.lead_text(x, L, lang, b.NAT)[0]
        assert ("これから7日" if J else "Next 7 days") in td and 'href="#schedule"' in td and 'href="#national"' in td and 'href="#outlook"' in td
        # 台本に渡す数字（test 6・7）
        assert sorted(P["areas"]) == sorted(["all"] + list(b.AREA_SLUG.values())) and sorted(P["hm"]) == sorted(b.SIMPLE_ORDER)
        n_t = n_none = 0
        for c in P["hm"]:
            assert sorted(P["hm"][c]) == sorted(["all"] + list(b.AREA_SLUG.values())), c
            for a in [b.NAT] + list(b.AREA_SLUG):
                slug = "all" if a == b.NAT else b.AREA_SLUG[a]
                v = P["hm"][c][slug]
                tom, nw = b._sh(L, c, a)
                for k, on in (("t", tom), ("w", nw > 0)):
                    if not on:
                        assert v[k] is None, (c, a, k)
                        n_none += 1
                    if v[k] is not None:
                        assert len(v[k]) == 3 and all(isinstance(z, (int, float)) for z in v[k]) and v[k][1] <= v[k][0] <= v[k][2], (c, a, k, v[k])
                        n_t += 1
                    assert (P["areas"][slug][c]["t"] is None) == (v["t"] is None) and (P["areas"][slug][c]["w"] == []) == (v["w"] is None), (c, a)
                if a == b.NAT:
                    want = [r["price"] for r in x["outlook"]["daily"][c]["recent"] if r["date"] == rd]
                    want = want[0] if want else None
                else:
                    H = L["area_hist"][c][a]
                    want = H["prices"][(datetime.date.fromisoformat(rd) - datetime.date.fromisoformat(H["from"])).days]
                assert v["y"] == want, (c, a, v["y"], want)
        assert n_t > 100 and n_none >= 4, (n_t, n_none)
        assert P["areas"]["tokyo"]["1-0"]["w"] == [] and P["areas"]["tokyo"]["1-0"]["t"][0] == L["area"]["1-0"]["東京"]["days"][0]["price"]["mid"]
        assert P["hm"]["1-1"]["shikoku"]["t"] is None and P["hm"]["1-1"]["shikoku"]["w"] is None and P["areas"]["shikoku"]["1-1"]["t"] is None \
            and P["areas"]["shikoku"]["1-1"]["w"] == [], "出さない商品は図の数字にも入れない"
        for c, v in P["nat"].items():
            tom, nw = b._sh(L, c, b.NAT)
            assert ("t" in v) == tom and ("w" in v) == (nw > 0), c
        # 見せる管区と種類は頁の住所だけで決める（ブラウザに覚えさせない＝記事のリンクから来た人が前に押した別の図を見ない・2026-12-03 中島「誤解しないように」）
        assert "URLSearchParams" in html and "replaceState" in html and "qp('code')" in html and "qp('area')" in html, "住所の ?area= と ?code= で決める"
        assert not re.search(r"localStorage\.(setItem|getItem)\(", b.AREA_JS) and "sessionStorage" not in b.AREA_JS, "管区と種類をブラウザに覚えさせない"
        assert "setq('code',c,DEFC)" in html and "setq('area',slug,'all')" in html, "押した物は住所に書く"
        assert 'class="fl-cn fl-cnh"' in html, "見出しの本体に種類の名前"
        assert o.index('id="grid"') < o.index('class="fl-sm"') < o.index('id="area-pick"'), "並べる図 → 管区ごとの推移 → 選んだ管区"
        assert [k for k in P["slugs"]] == list(b.AREA_SLUG.values()) == ["hokkaido", "tohoku", "tokyo", "chubu", "hokuriku", "kansai", "chugoku", "shikoku", "kyushu"], "管区は決まった順（北海道→九州）"
        assert "sort(" not in html[html.index("function cmp()"):html.index("function cmpSel()")], "並べる図は、値段で並べ替えない"
        # 押した物が、押した後も画面の同じ高さに在る: 選び口は全部 keepAt を通す（その間だけブラウザ自身の位置合わせ〔overflow-anchor〕を止めて、台本だけで合わせる。
        # 頁の位置を戻すだけの作り〔var y=window.scrollY … scrollTo(0,y)〕に戻すと、上の段の文の長さが替わった時に、押した所が指の下から動く）
        assert "function keepAt(a,fn)" in html and "overflowAnchor='none'" in html and html.count("keepAt(") >= 7 and "var y=window.scrollY;set" not in html, "押した物の位置合わせ"
        why_tests(x, lang, html, o, P)
        assert ac.count('class="fl-ten"') == 1 and ac.count("<circle") >= 10, "10回のうち8回の絵"
        assert "売主" not in sc and sc.count('fl-tlc') == 10 and 'fl-nbc' in sc, "決まっている事は年表と棒の図（表にしない）"
        assert set(P["sched"]) == set(["all"] + list(b.AREA_SLUG.values())) and P["sched"]["all"]["need"]["rows"], "決まっている事の図の数字"
        seat = 'aria-label="%s' % b.esc("一次調整力の、蓄電池向けの枠" if J else "Primary reserve, battery category")
        assert seat in o and seat not in sc, "席の図は #outlook の中（管区の違いのもと）"
    # 3) CSV は出している物だけ
    lc = b.simple_csv(x, "ja", "long").decode("utf-8").split("\r\n")
    want = 0
    for a in ["全国"] + list(b.AREA_SLUG):
        for c, _ in CODES:
            s = b.series(x, x["outlook"]["long"], c, a)
            want += len(s["days"][:1]) + len(s["weeks"])                           # 日ごとの行はあすだけ（2〜7日先の日ごとの幅は出さない）
    assert len(lc) == 2 + want + 1, (len(lc), want)
    assert ",日," not in "\n".join(lc) and ",あす," in "\n".join(lc), "CSV の日ごとの行は「あす」だけ"
    assert "3か月先" not in "\n".join(lc) and "翌月" not in "\n".join(lc)
    assert not any(r.startswith("四国,蓄電池向けの枠,") for r in lc), "出さない商品×管区は CSV にも出さない"
    assert not any(r.startswith("東京,一次調整力,1週先") for r in lc) and not any(r.startswith("東京,三次調整力①,あす") for r in lc)
    ac = b.simple_csv(x, "en", "acc").decode("utf-8").count("\r\n")
    assert ac == 2 + 10 * 7 - 1, ac                                                # 出さない1つ（四国のオフライン枠）を除く
    oc = b.simple_csv(x, "ja", "outlook").decode("utf-8")
    assert oc.count("\r\n") == 1 + 7 * 1 + 1, "全国の CSV もあすの行だけ（商品7つ×1日）"
    assert b.simple_csv(d, "ja", "long").decode("utf-8").count("\r\n") == 3, "見通しの無い日は出どころと見出しと注だけ"
    # 1つの商品を全部の範囲で出さない日: ます目・管区の図・全国の流れ・札・CSV・きょうの要点のどこにも、その商品の見通しの数字が無い
    sh = with_simple(d)["outlook"]["long"]["show"]
    y = with_simple(d, show=dict(sh, **{"1-1": {a: {"tomorrow": False, "weeks": 0} for a in ["全国"] + list(b.AREAS9)}}))
    for lang in ("ja", "en"):
        J = lang == "ja"
        h = b.render(y, lang, "2026-11-24", "2026-11", allf)[0]
        P = check_page(h, lang, y, ORDER_S)
        assert all(v["t"] is None and v["w"] is None for v in P["hm"]["1-1"].values()) and all(P["areas"][s]["1-1"]["t"] is None and P["areas"][s]["1-1"]["w"] == [] for s in P["areas"])
        assert "t" not in P["nat"]["1-1"] and "w" not in P["nat"]["1-1"]
        assert ('<div class="n">%s</div>' % b.esc(b.PROD_JA["1-1"] if J else b.PROD_EN["1-1"])) not in sec(h, "outlook")
        assert (b.PROD_JA["1-1"] + "は、あす") not in sec(h, "today") if J else "battery category is expected" not in sec(h, "today").lower()
    lc = b.simple_csv(y, "ja", "long").decode("utf-8")
    assert ",蓄電池向けの枠," not in lc and "蓄電池向けの枠" not in b.simple_csv(y, "ja", "outlook").decode("utf-8")
    material_tests(d)
    robust_tests(d)


def card_of(block, name):
    """管区の中身（HTML）から、1つの商品の札。"""
    i = block.index('<div class="n">%s</div>' % b.esc(name))
    return htmllib.unescape(block[i:].split('<div class="fl-card">')[0])


def why_tests(x, lang, html, o, J_):
    """見通しの理由（2026-11-29 中島「予想に理由も欲しいよね。その方が納得感がある」）と、予実の重ね（前の日の時点の見通し）。数字は入力のまま・式に入っている物と入れていない予定を分ける。"""
    J = lang == "ja"
    pn = (lambda c: b.PROD_JA[c]) if J else (lambda c: b.PROD_EN[c])
    nat = o.split('<div class="fl-nat">')[1].split('<details class="fl-ad"')[0]
    area = lambda slug: o[o.index('<details class="fl-ad" data-area="%s"' % slug):].split("</details>")[0]  # noqa: E731
    td, ac, sc = sec(html, "today"), sec(html, "accuracy"), sec(html, "schedule")
    assert nat.count('class="fl-why"') == 7 and "fl-leadw" not in o and "fl-spark" not in o, "札ごとに理由（ひとことはきょうの要点に）"
    c10 = card_of(nat, pn("1-0"))
    assert ("直近7日の平均（2.00円）くらいが、これからも続くと見ています。" if J else "We expect prices to stay around the average of the last 7 days (2.00 yen).") in c10, "いまの水準（全国は見通しの計算が出す値）"
    assert ("あすの見通しは、50回の試しのうち約8割が幅の中に入りました。1週間の見通しは、重ならない20回分の試しのうち約8割が幅の中に入りました。" if J else "For tomorrow’s outlook, about 8 in 10 of 50 past tests fell inside the range. For the one-week outlook, about 8 in 10 of 20 non-overlapping 7-day periods fell inside the range.") in c10, "幅の理由（件数と割合は入力のまま）"
    assert ("12月1日に必要量が替わります。全国のこの待機の種類の変わり幅は −25MW です。" if J else "The required volume changes on Dec 1. For this type of standby in Japan, the change is −25 MW.") in c10, "出している期間に入る表の月替わり"
    assert c10.index("fl-why") < c10.index('class="w"') and ("式には入れていません" if J else "not in the formula") in c10, "式に入っている物と入れていない予定を分ける"
    c32 = card_of(nat, pn("3-2"))
    assert ("土日・祝日は平日より約1.0円低く見ています。三次調整力②は、休日に売り手の申し込みが多くなって安くなる動きが続いています。" if J else
            "Weekends and holidays are set about 1.0 yen lower than weekdays. For tertiary reserve 2, more has kept being offered on holidays, so prices have kept falling.") in c32, "休日の足し引き（日ごとの見通しの数字から）"
    assert ("11月27日に、必要量が新しい版に替わります（11月22日公表）。" if J else "On Nov 27 the required volume switches to a new version (published Nov 22).") in c32, "三次②の表の新しい版"
    assert ("休日" if J else "Holidays") not in card_of(nat, pn("2-1")), "足し引きの無い商品に足し引きの理由を書かない"
    ks, tk, sk = area("kansai"), area("tokyo"), area("shikoku")
    assert ("この管区のこの待機の種類の変わり幅は +12MW です。" if J else "For this type of standby in this area, the change is +12 MW.") in card_of(ks, pn("1-0")), "管区の表の差"
    t10 = card_of(tk, pn("1-0"))
    assert ("直近7日の平均（1.50円）くらいが、これからも続くと見ています。" if J else "the average of the last 7 days (1.50 yen)") in t10, "管区の水準＝足し引きの無い商品は「あす」の値と同じ"
    assert 'class="w"' not in t10, "あすだけ出す札は、あすより先の表の月替わりを書かない"
    a32 = card_of(ks, pn("3-2"))
    assert ("直近7日の平均くらいが、これからも続くと見ています。" if J else "We expect prices to stay around the average of the last 7 days.") in a32, "足し引きのある商品の管区は、水準の数字を言わない（入力に無い）"
    assert ("土日・祝日の分を足し引きしています。" if J else "Weekends and holidays are adjusted for.") in a32
    assert ("この管区の蓄電池向けの枠は、今月、30分ごとの区切りの50%で埋まっていました。" if J else "In this area, the battery category was full in 50% of 30-minute periods this month.") in card_of(ks, pn("1-1")), "席"
    assert ("この管区の蓄電池向けの枠は" if J else "In this area, the battery category was full") not in card_of(nat, pn("1-1")).split('class="fl-why"')[1], "全国の札には蓄電池向けの枠の行を出さない"
    wn = htmllib.unescape(ks.split('class="fl-wn"')[1].split("</div>")[0])
    assert ("ある揚水発電所 1号機（300MW）が、11月25日〜12月24日に止まる計画です" if J else "a 300 MW unit in this area (Nov 25–Dec 24)") in wn, "その管区の揚水の停止（同じ号機の続きの登録は1つに）"
    assert ("中部と関西で確かめた動き" if J else "We saw this in Chubu and Kansai") in wn and ("蓄電池の値段" not in wn), "揚水は買う量までを書く（蓄電池の値段に届くとは書かない）"
    assert ("枠が埋まった管区では、同じ管区の申し込みどうしで、枠を取り合います。" if J else "offers in the same area compete for it") in wn
    assert ("この日から、送配電会社が買う量も替わります" if J else "changes exactly on the announced date") in wn
    nwn = htmllib.unescape(nat.split('class="fl-wn"')[1].split("</div>")[0])
    assert ("全国で1基、合わせて300MWあります" if J else "1 units, 300 MW in total across Japan") in nwn, "全国は数と合計（期間の外の停止は数えない）"
    assert "揚水" not in tk.split('class="fl-wn"')[1].split("</div>")[0] if J else "pumped" not in tk.split('class="fl-wn"')[1].split("</div>")[0], "揚水の停止の無い管区には書かない"
    assert sk.count('class="fl-why"') == 6, "出していない商品の理由は書かない"
    assert ("上がるか下がるかは、過去のデータではほとんど読めません" if J else "Whether they will rise or fall can hardly be predicted from past data") in htmllib.unescape(td), "考え方の正本（T12）の言い方（きょうの要点の理由）"
    assert ("上がるか下がるかは過去のデータではほとんど読めません" if J else "whether they will rise or fall can hardly be predicted from past data") in htmllib.unescape(ac), "決め方の段も同じ言い方"
    for s_ in (o, td, ac):
        assert ("過去のデータでは読めない" not in s_) and ("does not tell whether" not in s_)
    # 出していない商品の訳（出す印の中身で分ける）: 比が読めない＝どちらかと書く
    assert ("四国で見通しを出していない待機の種類: 蓄電池向けの枠（過去の試しで幅が当たらなかったか、幅が広すぎて役に立たないため）" if J else
            "Types of standby without an outlook for Shikoku: Battery category (range did not hold in past tests or is too wide to be useful).") in htmllib.unescape(sk)
    vt = htmllib.unescape(visible_text(o + td + ac + sc)).replace("whether they will rise or fall", "").replace("Whether they will rise or fall", "")   # 「上がるか下がるかは読めない」は言い切りでない
    for bad in ("上がる見込み", "下がる見込み", "値上がり", "値下がり", "精度が高い", "海外の理論", "おすすめ", "will rise", "will fall", "highly accurate", "we recommend"):
        assert bad not in vt, bad                                                  # 先の値段の言い切り・助言・精度の自慢を書かない
    assert "かっこの幅は" not in vt and "The range in brackets is" not in htmllib.unescape(visible_text(o + ac))
    assert ("文ではかっこの中の数字、図では薄い色の帯と縦の線が幅です。過去の試しで10回のうち約8回" if J else
            "the light band and vertical line in the charts, are the range: where the actual value fell about 8 times in 10") in htmllib.unescape(visible_text(ac)), "幅の読み方は決め方の段に1回"
    # 予実の重ね: 全国は幅（[真ん中, 下, 上]）、管区は真ん中の点線。あすを出していない商品には重ねない。台帳に無い日は null
    p = J_["areas"]["all"]["1-0"]
    assert p["pk"] == "band" and len(p["p"]) == 28 and p["p"][0] == [2.0, 1.6, 2.5] and p["p"][-1] is None, p.get("p")
    assert J_["areas"]["tokyo"]["1-0"]["pk"] == "line" and J_["areas"]["tokyo"]["1-0"]["p"][0] == 1.4
    assert "p" not in J_["areas"]["tokyo"]["3-1"], "あすを出していない商品（週だけ）には過去の「あす」を重ねない"
    assert ("その前の日に出した見通し（その日までのデータだけで計算し直した過去の試し）" if J else "outlook published the day before (past tests, recalculated from data up to each day)") in htmllib.unescape(ac)
    assert "fl-pb" in html and "fl-pl" in html and 'id="track"' not in html, "台本が帯と点線を描く・成績の1文は数がそろうまで出さない"


def material_tests(d):
    """これからの予定と見通しの材料（2026-11-29 中島「発電所の停止とかいろいろ、あれってここでしか取れない。揚水とか、あれ楽しいデータだったのに」）。全部、図で・表は0。"""
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    sched = lambda h: sec(h, "schedule")  # noqa: E731
    x = with_simple(d)
    pages = {lang: b.render(x, lang, "2026-11-24", "2026-11", allf)[0] for lang in ("ja", "en")}
    for lang in ("ja", "en"):
        J = lang == "ja"
        sc = sched(pages[lang])
        assert sc.count('class="fl-svg"') == 6 and "<table" not in sc, sc.count('class="fl-svg"')        # 停止の横棒・停止の量・揚水のエリア・天気・暦・予備率（席は #outlook へ）
        for t in (("発電所の停止（火力・揚水発電所・原子力）", "天気と気温（9管区・向こう7日）", "暦（今日から14日）", "電気の余裕（広域予備率）が10%を切る30分の区切りの数（11月25日・翌々日の計画）",
                   "決まっている予定（これから3か月）") if J else
                  ("Power plant outages (thermal, pumped hydro, nuclear)", "Weather and temperature (9 areas, next 7 days)", "Calendar (next 14 days)",
                   "30-minute periods with spare electricity supply (wide-area reserve margin) below 10% (Nov 25, two-day-ahead plan)", "Scheduled items (next 3 months)")):
            assert "<h3>%s</h3>" % b.esc(t) in sc, t
        st = "一次調整力のうち、蓄電池向けの枠の大きさ（今月・管区ごと）" if J else "Size of the battery category within primary reserve (this month, by area)"
        assert b.esc(st) in sec(pages[lang], "outlook") and b.esc(st) not in sc, "席の図の見出しは #outlook"
        assert sc.index('id="drivers"') < sc.index("fl-tlc") < sc.index('class="fl-svg"'), "節の住所 #drivers を残す・年表が先"
        assert ("%s/%s" % (b.PATH if J else b.PATH_EN, b.OUTAGE_CSV)) in sc and sc.count('class="fl-ao"') == 9 and sc.count('class="fl-at"') == 3, "CSV・管区ごとの1行・材料の時点（停止・天気・予備率）"
        g = sc.split('class="fl-svg"')[1]
        if J:
            assert g.count("関西・ある揚水発電所 1号機・300MW") == 1 and "東京・ある火力発電所 2号機・500MW" in g and "東京・ある火力発電所 3号機・700MW（出力低下）" in g and "別の揚水発電所" not in sc
            assert "大きい発電所の停止の計画" not in sc, "停止の図がある日は、年表の下に同じ停止を字で並べない"
            assert "その揚水発電所が止まると、まかなえなくなった分も市場で買うので、買う量が増えることがあります" in sc and "約6割小さく" in sc and "休日は平日より安くなる動き" in sc
        else:
            assert "Kansai · pumped hydro · Unit 1 · 300 MW" in g and "Tokyo · thermal · Unit 3 · 700 MW (derated)" in g
            assert not re.search(r"[぀-ヿ一-鿿]", visible_text(sc).replace("℃", "")), "英語の頁の材料の段に日本語（発電所の名前など）を出さない"
        assert g.count('data-area="kansai"') >= 1 and g.count('class="fl-ob2"') == 3, "号機ごとに1本（同じ号機の続きの登録は1つの棒）・管区の印"
        no_none(pages[lang])
        assert not b.safety([pages[lang].split("<footer")[0].split("</head>")[1]], b.brp.FORBIDDEN_EN if lang == "en" else None)
        nw = sched(b.render(dict(x, outlook=dict(x["outlook"], news=[{"date": "2026-11-22", "url": "https://example.org/n", "title_ja": "新しい発表の題", "title_en": "A new notice",
                                                                     "summary_ja": "要点の文。", "summary_en": "The key point."}])), lang, "2026-11-24", "2026-11", allf)[0])
        assert ('<span class="s">%s</span>' % ("要点の文。" if J else "The key point.")) in nw and "<table" not in nw, "新しい発表は題と要点の箇条"
    # CSV: 図に出した号機に印・1行目は出典・14日より先の停止は入れない
    cs = b.outage_csv(x, "ja").decode("utf-8").split("\r\n")
    assert cs[0].startswith("﻿\"出典: 発電情報公開システム（HJKS）") and len(cs) == 2 + 3 + 1 and sum(1 for r in cs if r.endswith(",○")) == 3, cs
    assert "関西,揚水,ある揚水発電所,1号機,300,計画停止,2026-11-25,2026-12-24,○" in cs and b.outage_csv(d, "en").decode("utf-8").count("\r\n") == 3
    # 材料の無い・古い日は、その図だけ抜けて頁は出る（黙って古い物を出さない）
    for kw, gone, n in (({"weather": False}, "<h3>天気と気温", 5), ({"outages": False}, "<h3>発電所の停止（火力", 3)):
        y = with_simple(d, **kw)
        h = b.render(y, "ja", "2026-11-24", "2026-11", allf)[0]
        sc = sched(h)
        check_page(h, "ja", y, ORDER_S)
        assert gone not in sc and sc.count('class="fl-svg"') == n and "暦（今日から14日）" in sc, (kw, sc.count('class="fl-svg"'))
    assert "大きい発電所の停止の計画" in sc, "停止の図が無い日は、年表の下の箇条に停止を残す"
    y = with_simple(d)
    y["outlook"]["context"] = {}
    h = b.render(y, "ja", "2026-11-24", "2026-11", allf)[0]
    sc = sched(h)
    check_page(h, "ja", y, ORDER_S)
    assert sc.count('class="fl-svg"') == 0 and "fl-tlc" in sc and "fl-svg" not in sec(h, "outlook").split("e5.svg")[0].split("e6.svg")[1], "材料が1つも無い日も、年表と頁は出る（席の図も抜く）"
    # 欠けた値・壊れた値で落ちない／1つの図が作れなくても、ほかの図と頁は出る
    y = with_simple(d)
    cx = y["outlook"]["context"]
    cx["weather"]["東京"][0].update(tmax=None, tmax_norm=None, weather=None)
    cx["weather"]["九州"] = []
    cx["outages"]["daily"][3]["揚水"] = None
    cx["outages"]["units"].append({"plant": "名前だけ", "unit": "", "area": "どこか", "fuel": "風力", "start": "x"})
    cx["seat"].pop("北陸")
    cx["seat"]["東北"] = {"q": None, "full_share_mtd": None}
    cx["reserve"]["ahead2"][0]["areas"].pop("四国")
    cx["calendar"][2]["name"] = "勤労感謝の日"
    y["outlook"]["past"]["nat"]["1-0"][5] = ["x", 1, 2]
    y["outlook"]["long"]["table"]["1-0"]["全国"].append({"month": "bad"})
    for lang in ("ja", "en"):
        h = b.render(y, lang, "2026-11-24", "2026-11", allf)[0]
        P = check_page(h, lang, y, ORDER_S)
        assert sched(h).count('class="fl-svg"') == 6, "欠けた値でも図は出る"
        assert P["areas"]["all"]["1-0"]["p"][5] is None
    keep = b.svg_weather
    b.svg_weather = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x"))
    try:
        sc = sched(b.render(x, "ja", "2026-11-24", "2026-11", allf)[0])
    finally:
        b.svg_weather = keep
    assert "<h3>天気と気温" not in sc and sc.count('class="fl-svg"') == 5, "1つの図が作れない日は、その図だけ抜く"
    keep = b.svg_seat
    b.svg_seat = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x"))
    try:
        h = b.render(x, "ja", "2026-11-24", "2026-11", allf)[0]
    finally:
        b.svg_seat = keep
    check_page(h, "ja", x, ORDER_S)
    assert "一次調整力のうち、蓄電池向けの枠の大きさ（今月" not in h and sched(h).count('class="fl-svg"') == 6, "席の図が作れない日は、席の図だけ抜く"
    # 実際に出した見通しの成績の1文（親の指図）: 行の数 track.n が 14 以上・あすの見通しを比べた受渡日が 14 日以上になってから。数えるのは、いま出している商品だけ
    for tr, want in (({"n": 98, "h1": {"days": 14, "by_code": {"1-0": [14, 12], "1-1": [14, 10]}}}, "実際に出した見通しの成績: 14日分で、幅に入った割合は 79%です。数えたのは、全国の「あす」の見通しのうち、いま出している待機の種類の分です。28件のうち、幅に入ったのは22件です"),
                     ({"n": 13, "h1": {"days": 14, "by_code": {"1-0": [14, 12]}}}, None), ({"n": 98, "h1": {"days": 13, "by_code": {"1-0": [13, 12]}}}, None),
                     ({"n": 98, "h1": {"days": 14, "by_code": {}}}, None), ({"n": 0}, None)):
        y = with_simple(d)
        y["outlook"]["track"] = tr
        h = b.render(y, "ja", "2026-11-24", "2026-11", allf)[0]
        ac = sec(h, "accuracy")
        assert (want in ac and ac.index('class="fl-ten"') < ac.index('id="track"')) if want else 'id="track"' not in h, tr
    y = with_simple(d, show=dict(with_simple(d)["outlook"]["long"]["show"], **{"1-1": {a: {"tomorrow": False, "weeks": 0} for a in ["全国"] + list(b.AREAS9)}}))
    y["outlook"]["track"] = {"n": 98, "h1": {"days": 14, "by_code": {"1-0": [14, 12], "1-1": [14, 10]}}}
    assert "14日分で、幅に入った割合は 86%です" in b.render(y, "ja", "2026-11-24", "2026-11", allf)[0], "頁に出していない商品は成績に数えない"
    assert "Results of the outlooks actually published: 14 days, and 86% of actual values fell inside the range" in b.render(y, "en", "2026-11-24", "2026-11", allf)[0]
    # 見通しを出していない商品の訳: 今日の幅の比（long.show）で分ける。あすも週も広すぎる＝広すぎる／どちらも広すぎない＝当たらなかった／違う＝どちらか
    sh0 = with_simple(d)["outlook"]["long"]["show"]
    off = lambda **kw: dict({"tomorrow": False, "weeks": 0, "n_tomorrow": 160, "cover_tomorrow": 0.8, "n_indep_w1": 23, "cover_w1": 0.8}, **kw)  # noqa: E731
    sh = dict(sh0, **{"3-2": dict(sh0["3-2"], 東京=off(ratio_lo=0.18, ratio_hi=7.8, ratio_w=[[0.44, 8.7]])),          # あすも週も広すぎる（幅は当たっている）
                      "1-1": dict(sh0["1-1"], 東京=off(cover_tomorrow=0.66, ratio_lo=0.84, ratio_hi=1.16, ratio_w=[[0.76, 1.45]])),   # 広すぎないのに出ない＝当たらなかった
                      "2-1": dict(sh0["2-1"], 東京=off(ratio_lo=0.5, ratio_hi=1.9, ratio_w=[[0.3, 3.4]]))})           # あすは当たらず・週は広すぎる
    y = with_simple(d, show=sh)
    for lang, want in (("ja", "東京で見通しを出していない待機の種類: 蓄電池向けの枠（過去の試しで幅が当たらなかったため）、三次調整力②（幅が広すぎて役に立たないため）、"
                              "二次調整力①（過去の試しで幅が当たらなかったか、幅が広すぎて役に立たないため）"),
                       ("en", "Types of standby without an outlook for Tokyo: Battery category (range did not hold in past tests); Tertiary reserve 2 (range too wide to be useful); "
                              "Secondary reserve 1 (range did not hold in past tests or is too wide to be useful).")):
        h = htmllib.unescape(b.render(y, lang, "2026-11-24", "2026-11", allf)[0])
        assert want in h, lang
    y["outlook"]["long"]["show_rule"] = "あす＝…今日の幅が見通しの値の1/10〜10倍の中／週＝…"                       # 幅の線が替わったら、束の決まり（show_rule）の数で読む
    assert "東京で見通しを出していない待機の種類: 蓄電池向けの枠・二次調整力①・三次調整力②（過去の試しで幅が当たらなかったため）" in htmllib.unescape(b.render(y, "ja", "2026-11-24", "2026-11", allf)[0])
    # 言い方: 表を前提にした古い言い方を本文に残さない（題と説明＝<head> は変えていない）
    base = b.render(d, "ja", "2026-11-24", "2026-11", figs())[0]
    for h in (pages["ja"], base):
        assert "資料にそのまま使える表" not in h and "図と表" not in body_of(h) and "図も表も" not in body_of(h) and "前月まるごとのまとめ" in h
    for h in (pages["en"], b.render(d, "en", "2026-11-24", "2026-11", figs())[0]):
        assert "tables you can reuse" not in h and "charts and tables" not in body_of(h)
    # 台本が動かない時だけ見える案内は noscript の中（台本が動いている時は見えない）
    assert re.search(r"<noscript><p class=\"md-note\">[^<]*開くと見られます。</p></noscript>", pages["ja"]), "管区の案内は noscript の中"


def robust_tests(d):
    """形の違う入力で落ちない（材料を1つずつ消す・台帳 past・成績 track が無い・管区の直近の実際 area_hist が空）。"""
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    cases = []
    for k in ("seat", "outages", "weather", "reserve", "calendar"):
        y = with_simple(d)
        y["outlook"]["context"].pop(k)
        cases.append(("context." + k, y))
    for k in ("past", "track"):
        y = with_simple(d)
        y["outlook"].pop(k)
        cases.append((k, y))
    y = with_simple(d)
    y["outlook"]["long"]["area_hist"] = {}
    cases.append(("area_hist", y))
    y = with_simple(d)
    y["outlook"]["long"]["scheduled"] = []
    y["outlook"]["context"]["events"] = []
    cases.append(("scheduled", y))
    for name, y in cases:
        for lang in ("ja", "en"):
            h = b.render(y, lang, "2026-11-24", "2026-11", allf)[0]
            P = check_page(h, lang, y, ORDER_S)
            if name == "context.seat":
                assert 'aria-label="%s' % b.esc("一次調整力の、蓄電池向けの枠" if lang == "ja" else "Primary reserve, battery category") not in h, name
            if name == "past":
                assert not any("p" in v for a in P["areas"].values() for v in a.values()), "台帳が無ければ予実を重ねない"
            if name == "area_hist":
                assert all(P["hm"][c][s]["y"] is None for c in P["hm"] for s in b.AREA_SLUG.values()), "管区の実際が無ければ空ける"
                assert all(P["hm"][c]["all"]["y"] is not None for c in P["hm"]), "全国は残る"
    # 予定の年表の横棒には、下の「発電所の停止」の図（これから14日）に出す号機を重ねない（同じ号機を2回出さない）。図に出ない停止は年表に残る
    y = with_simple(d)
    u = [x for x in y["outlook"]["context"]["outages"]["units"] if x["plant"] == "ある揚水発電所"][0]
    y["outlook"]["long"]["scheduled"].append({"date": u["start"], "kind": "outage", "title": "ある揚水発電所 1号機 の停止（関西）",
                                              "effect": {"mw": u["mw"], "end_planned": u["end_planned"], "fuel": "揚水"}})
    for lang in ("ja", "en"):
        P = page_data(b.render(y, lang, "2026-11-24", "2026-11", allf)[0])
        outs = P["sched"]["all"]["out"]
        assert not [o for o in outs if o["s"] == u["start"] and o["mw"] == u["mw"]], "停止の図に出す号機は、年表に重ねない"
        assert [o for o in outs if o["mw"] == 700.0], "停止の図に出ない停止は、年表に残る"
        assert [o for o in P["sched"]["kansai"]["out"] if o["mw"] == u["mw"]] == [], "管区の年表も同じ"
    y["outlook"]["context"].pop("outages")              # 停止の図が無い日は、年表に全部出す
    P = page_data(b.render(y, "ja", "2026-11-24", "2026-11", allf)[0])
    assert [o for o in P["sched"]["all"]["out"] if o["s"] == u["start"] and o["mw"] == u["mw"]], "停止の図が無い日は年表に出す"


def make_why(latest):
    """bin/market_flash.py の eprx.why と同じ形の合成（一次調整力は親が数えた 2026-11-24〜30 の見本の数字・ほかの商品は少しだけ）。"""
    d0 = (datetime.date.fromisoformat(latest) - datetime.timedelta(days=6)).isoformat()
    #       管区: (値段, 札, 買う量, 札÷買う量, 通った割合, 型)
    S = {"北海道": (4.37, 101.9, 51.0, 2.0, 0.844, "plain"), "東北": (3.81, 99.2, 105.1, 0.94, 0.599, "plain"), "東京": (1.38, 515.0, 181.3, 2.84, 0.51, "pick"),
         "中部": (2.66, 297.4, 140.6, 2.12, 0.762, "plain"), "北陸": (6.15, 6.7, 66.5, 0.1, 0.858, "tiny"), "関西": (4.59, 149.0, 267.2, 0.56, 0.845, "short"),
         "中国": (4.24, 99.2, 108.0, 0.92, 0.772, "plain"), "四国": (1.03, 175.4, 43.0, 4.08, 0.929, "cheap"), "九州": (4.29, 204.2, 172.3, 1.19, 0.794, "plain")}
    one = {}
    for a, (p, bid, req, r, aw, k) in S.items():
        w7 = {"price": p, "bid": bid, "req": req, "won": round(bid * aw, 1), "ratio": r, "award": aw, "days": 7,
              "day_hi": {"date": latest, "price": p + 1, "bid": bid}, "day_lo": {"date": d0, "price": p - 0.5, "bid": bid * (2.4 if a == "北陸" else 1.0)}}
        if a == "四国":
            w7["band"] = {"p10": 0.74, "p90": 1.41}
        one[a] = {"w7": w7, "latest": {"date": latest, "price": p + 1, "bid": bid / 2.5 if a == "北陸" else bid, "req": req, "won": bid * aw,
                                       "ratio": r / 2.5 if a == "北陸" else r, "award": 0.75 if a == "北陸" else aw},
                  "ago": {"month": "2026-08", "price": 4.15, "ratio": 0.93} if a == "東京" else None, "kind": k}
        if k in ("tiny", "pick"):
            one[a]["n_bid"] = 1.7 if a == "北陸" else 90.9
    other = {"東京": {"w7": {"price": 0.5, "bid": 3.0, "req": 0.2, "won": 1.0, "ratio": None, "award": 0.33, "days": 7}, "latest": None, "ago": None, "kind": "noreq"},
             "北陸": {"w7": {"price": None, "bid": 2.0, "req": 30.0, "won": 0.0, "ratio": 0.07, "award": 0.0, "days": 5}, "latest": None, "ago": None, "kind": "none"}}
    return {"basis": {"from": d0, "to": latest, "days": 7, "latest": latest, "band": "slots_7d"}, "by_code": {"1-0": one, "3-2": other}}


def area_why_tests(d):
    """管区ごとの値段の訳（#why・2026-11-30 中島「なんで北陸高いの？なんで東京安いの？そういこと知りたい」）。"""
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    for simple in (False, True):
        y = with_simple(d) if simple else copy.deepcopy(d)
        y["eprx"]["why"] = make_why(y["eprx"]["latest_day"])
        f_ = allf if simple else figs()
        for lang in ("ja", "en"):
            J = lang == "ja"
            h, _, _, core = b.render(y, lang, "2026-11-24", "2026-11", f_)
            check_page(h, lang, y, ORDER_S if simple else ORDER)
            assert not b.safety([core]) and not b.safety([core], b.brp.FORBIDDEN_EN), (b.safety([core]), b.safety([core], b.brp.FORBIDDEN_EN))
            o = sec(h, "outlook")
            assert o.count('<h3 id="why">') == 1 and h.count('id="why"') == 1
            Pw = page_data(h)
            if simple:                                   # 「9管区を並べる」図のすぐ下・9管区の小さな図の前
                assert o.index('id="grid"') < o.index('id="why"') < o.index('class="fl-sm"'), "段の置き場"
                # 並べる図がある日: 値段と「売りの札÷買う量」の棒は図の下の段（頁の中の数字 wq）に全部の商品ぶん。訳の段は文と型の札だけ（同じ棒を2回出さない）
                assert "fl-wb" not in o and 'class="fl-wh"' not in o and o.count('<ol class="fl-wl fl-wt"') == 2, "訳の段は文だけ"
                assert Pw["qmax"] == b.WHY_BAR_MAX and Pw["wq"]["1-0"]["hokuriku"] == {"r": 0.1, "a": 0.858, "s": "0.10", "l": "0.10倍" if J else "0.10×", "p": "86"}, Pw["wq"]["1-0"]["hokuriku"]
                assert list(Pw["wq"]["1-0"]) == list(b.AREA_SLUG.values()) and Pw["wq"]["3-2"] == {"tokyo": {"z": 1}, "hokuriku": {"r": 0.07, "a": 0.0, "s": "0.07", "l": "0.07倍" if J else "0.07×", "p": "0"}}, Pw["wq"]["3-2"]
                assert ("▲＝5倍を超える" if J else "▲ = above 5×") in o and ("—＝買う量がほぼ0" if J else "— = the grid company in that area seeks almost no volume") in htmllib.unescape(o), "下の段の印の読み方は凡例に"
                # 上の図の棒（日ごとの平均の7日平均）と、ここの数え方（落札量で重み）は違う、と注に1文（同じ「直近7日」で数字が違って見える訳）
                assert ("上の図の棒（直近7日の平均）は、日ごとの値段（平均）を" if J else "The bars in the panels above (last 7 days, average)") in o, "数え方の違いの注"
                ma = re.search(r'<a href="#accuracy">([^<]+)</a>', o)            # 図の下の文から「見通しの決め方」への結びの字は、その節の見出しと同じ
                if ma:
                    h2a = re.search(r"<h2[^>]*>(.*?)</h2>", sec(h, "accuracy"), re.S)
                    assert h2a and htmllib.unescape(ma.group(1)) in htmllib.unescape(re.sub(r"<[^>]+>", "", h2a.group(1))), (ma.group(1), h2a and h2a.group(1))
            else:                                        # 見通しの無い日（並べる図が無い）: 前のまま、値段と売りの札÷買う量の横棒つき
                assert "fl-wb" in o and 'class="fl-wh"' in o and 'class="fl-cmp"' not in h and 'id="grid"' not in h and "wq" not in Pw and "fl-wt" not in o, "見通しの無い日は棒つきの段"
                assert "上の図の棒" not in o and "The bars in the panels above" not in o, "並べる図の無い日は、数え方の違いの注を出さない"
            blk = o[o.index('class="fl-wc" data-code="1-0"'):]
            blk = blk[:blk.index("</ol>")]
            names = re.findall(r'<li class="fl-wr[^"]*" data-area="([a-z]+)"', blk)
            assert names == ["hokkaido", "tohoku", "tokyo", "chubu", "hokuriku", "kansai", "chugoku", "shikoku", "kyushu"], names   # 決まった順（北海道→九州・値段で並べ替えない）
            assert '<div class="fl-wc" data-code="3-2" hidden>' in o, "ほかの商品は隠して置き、選び口で替える"
            txt = htmllib.unescape(re.sub(r"<[^>]+>", " ", o))
            if J:
                for k in ("売り手の申し込みが7MW（買う量の10%・取引の時間ごとに申し込み2件ほど）しかありません。申し込んだうち86%が買われ、値段は、その少ない申し込みの値段で決まります。",
                          "申し込みが16MWだった", "売り手の申し込みが、買う量の2.8倍（取引の時間ごとに申し込み91件ほど）あります。安い申し込みから買われ、申し込んだうち51%が買われました。8月の値段は4.15円（申し込みは買う量の0.93倍）でした。",
                          "売り手の申し込みは、買う量の4.1倍あります。そのうち93%が買われています。買われた申し込みは、30分ごとの区切りの多くで、0.74〜1.41円の安い値段です。",
                          "売り手の申し込みは、買う量の0.56倍で、買う量より少ない状態です。申し込んだうち84%が買われ、値段には、売り手が付けた値段がそのまま表れやすくなります。",
                          "売り手の申し込みは、買う量の2.0倍です。申し込んだうち、買われたのは84%です。", "この管区の買う量はほぼ0です。", "この7日、この管区にある発電所や蓄電池の申し込みは、買われていません。",
                          "複合商品の申し込みが入ります", "連系線）の空きの範囲で"):
                    assert k in txt, k
                for bad in ("だから高い", "高く売れる", "蓄電池が", "火力が", "上がる見込み", "下がる見込み"):
                    assert bad not in txt, bad
            else:
                for k in ("Offers total only 7 MW (10% of the volume sought; about 2 offers per time block).", "The cheapest are bought first; 51% of the offers were bought.",
                          "In most 30-minute periods, the offers that were bought were priced at 0.74–1.41 yen, a low level.", "The volume sought in this area is almost zero.", "include offers for the composite product"):
                    assert k in txt, k
            # 東京の比べの月（値段が3割以上違う）は出し、四国（比べの月が無い）は出さない
            assert ("8月の値段は" in txt) if J else ("In August" in txt)
            # 要点の「管区の違い」の行: 最新の1日のいちばん高い管区と安い管区の訳と、段への結び
            t = sec(h, "today")
            if simple:
                assert 'href="#why"' in t
            # 数え方の注と CSV
            assert 'href="%s/balancing-area-why.csv"' % (b.PATH if J else b.PATH_EN) in o
            assert b.colcards(lang, ["area"], head=False) == "" or o.count('href="%scolumn-balancing-stats-areas#answer"' % ("/" if J else "/en/")) == 1, "訳の札は1回だけ"
            if simple:                                   # 選んだ管区の札に「値段の訳（直近7日）」
                assert o.count('class="fl-cw"') >= 9, o.count('class="fl-cw"')
        c = b.why_csv(y, "ja").decode("utf-8")
        assert c.startswith("\ufeff商品,管区,") and "一次調整力,北陸,%s" % make_why(y["eprx"]["latest_day"])["basis"]["from"] in c and c.count("\r\n") == 1 + 9 + 2 + 1, c.count("\r\n")
    # 古い束（最新の日がずれた）・形の崩れた束・無い束は段ごと出さない（落ちない）
    for bad in ("old", "broken", "none", "empty"):
        y = copy.deepcopy(d)
        if bad == "old":
            y["eprx"]["why"] = make_why("2026-11-20")
        elif bad == "broken":
            y["eprx"]["why"] = {"basis": None, "by_code": []}
        elif bad == "empty":
            y["eprx"]["why"] = {"basis": {"from": "2026-11-17", "latest": y["eprx"]["latest_day"]}, "by_code": {"1-0": {}}}
        for lang in ("ja", "en"):
            h = b.render(y, lang, "2026-11-24", "2026-11", figs())[0]
            check_page(h, lang, y)
            assert 'id="why"' not in h and 'class="fl-wr' not in h and 'href="#why"' not in h, bad
        c = b.why_csv(y, "en").decode("utf-8")
        assert c.count("\r\n") == 2 and c.startswith("\ufeffproduct,area,"), bad
    # 文の型: 一次調整力の見本の管区ごとに、要点の1文
    W = make_why("2026-11-24")
    assert b.why_today(W, "北陸", "ja") == "この日、北陸は、売り手の申し込みが、買う量の4%（3MW）しかありませんでした。値段は、買われた分（申し込んだうちの75%）の平均です。", b.why_today(W, "北陸", "ja")
    assert b.why_today(W, "四国", "ja") == "四国は、売り手の申し込みが買う量の4.1倍あり、そのうち93%が買われました（多くの申し込みが安い値段）。", b.why_today(W, "四国", "ja")
    assert b.why_today(W, "北海道", "ja") == "" and b.why_text(W, "1-0", "沖縄", "ja") == ""


def make_why_cap(latest):
    """make_why に、上限の近くの札が通ったコマの割合（cap_hit・2026-11-24〜30 に数えた値）と、使った上限・取引の単位を足した物（第2版の束の形）。"""
    W = make_why(latest)
    W["basis"]["caps"] = {"1-0": 10.0, "1-1": 10.0, "2-1": 10.0, "4-0": 10.0}
    W["basis"]["slot_min"] = {"1-0": 30, "3-2": 30}
    for a, ch in {"北海道": 0.22, "東北": 0.11, "東京": 0.003, "中部": 0.006, "北陸": 0.596, "関西": 0.354, "中国": 0.048, "四国": 0.054, "九州": 0.235}.items():
        W["by_code"]["1-0"][a]["w7"].update(cap_hit=ch, cap_n=336)
    W["by_code"]["3-2"]["東京"]["w7"].update(cap_hit=0.5, cap_n=10)     # 上限の無い商品に欄が在っても出さない
    return W


def area_why_cap_tests(d):
    """第2版: 上限の近くの札が通ったコマの割合の文・事実だけの行の札・30分のコマの言い方・前置きと注・CSV の列・要点の1文。"""
    y = with_simple(d)
    y["eprx"]["why"] = make_why_cap(y["eprx"]["latest_day"])
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    for lang in ("ja", "en"):
        J = lang == "ja"
        h, _, _, core = b.render(y, lang, "2026-11-24", "2026-11", allf)
        check_page(h, lang, y, ORDER_S)
        assert not b.safety([core]) and not b.safety([core], b.brp.FORBIDDEN_EN), (b.safety([core]), b.safety([core], b.brp.FORBIDDEN_EN))
        o = sec(h, "outlook")
        txt = htmllib.unescape(re.sub(r"<[^>]+>", " ", o))
        blk = o[o.index('class="fl-wc" data-code="1-0"'):]
        blk = blk[:blk.index("</ol>")]
        kinds = dict(re.findall(r'data-area="([a-z]+)".*?(?:<span class="fl-wk">([^<]*)</span>|<p class="t">(?!<span))', blk))
        if J:
            for k in ("値段の上限（10円）の近くの申し込みが、30分ごとの区切りの60%で買われています。", "値段の上限の近くの申し込みが買われたのは、30分ごとの区切りの24%です。", "値段の上限の近くの申し込みは、ほとんど買われていません（30分ごとの区切りの1%）。",
                      "値段の上限の近くの申し込みは、ほとんど買われていません（30分ごとの区切りの1%未満）。", "30分ごとに申し込み2件ほど", "30分ごとに申し込み91件ほど",
                      "同じ管区でも、値段の上限の近くの高い申し込みが、どれだけ買われているかで、平均が変わります。",
                      "値段の上限の近くの申し込みが買われた割合とは、次の数え方です。買われた申し込みがあった30分ごとの区切りのうち、その管区でいちばん高く買われた値段が、値段の上限の99%以上だった区切りの割合です。",
                      "値段の上限は一次調整力・蓄電池向けの枠・複合商品・二次調整力①が10円で、三次調整力②には値段の上限がありません。"):
                assert k in txt, k
            assert "取引の時間ごとに" not in blk and "申し込みが16MWだった" in blk         # 30分と分かる日は30分・北陸は比べの月が無いので日の文は残す
            assert "8月の値段は4.15円" in blk
            assert kinds.get("chubu") == "上限近くは買われない" and kinds.get("chugoku") == "上限近くは買われない", kinds
            assert kinds.get("hokuriku") == "申し込みがごく少ない" and kinds.get("tokyo") == "安い申し込みから買われる", kinds    # ほかの型の札は今のまま
            assert kinds.get("kyushu", "") == "" and kinds.get("hokkaido", "") == "", kinds                     # 間（5%超〜30%未満）は札なし
            # 文の順: 型の文 → 上限の文 → 3か月前の比べ
            tk = re.search(r'data-area="tokyo".*?<p class="t">(.*?)</p>', blk).group(1)
            assert tk.index("上限の近く") < tk.index("8月の値段は"), tk
            for bad in ("だから高い", "高く売れる", "蓄電池が", "火力が", "高い札が通るから"):
                assert bad not in txt, bad
        else:
            for k in ("Offers near the price cap (10 yen) were bought in 60% of 30-minute periods.", "Offers near the price cap were bought in 24% of 30-minute periods.",
                      "Offers near the price cap were almost never bought (1% of 30-minute periods).", "about 2 offers per 30-minute period", "Even within one area, the average shifts",
                      "tertiary reserve 2 has no cap."):
                assert k in txt, k
            assert "Near-cap offers are not bought" in blk
        b32 = o[o.index('class="fl-wc" data-code="3-2"'):]
        assert "上限" not in b32[:b32.index("</ol>")] and "price cap" not in b32[:b32.index("</ol>")], "上限の無い商品に上限の文"
    c = b.why_csv(y, "ja").decode("utf-8")
    head = c.splitlines()[0]
    assert head.endswith(",型,上限（円/kW・30分）,上限の近くの札が通ったコマの割合,落札のあったコマの数"), head
    assert "一次調整力,北陸," in c and ",tiny,10.00,0.596,336" in c, c
    ce = b.why_csv(y, "en").decode("utf-8").splitlines()[0]
    assert ce.endswith(",kind,price_cap,share_of_slots_near_cap,slots_with_awards"), ce
    # 要点の1文: 事実だけの型の管区は、決め手になる時（30%以上か5%以下）だけ
    W = y["eprx"]["why"]
    assert b.why_today(W, "中部", "ja") == "中部は、直近7日に、値段の上限の近くの申し込みがほとんど買われていません（30分ごとの区切りの1%）。", b.why_today(W, "中部", "ja")
    assert b.why_today(W, "九州", "ja") == "", b.why_today(W, "九州", "ja")
    W2 = copy.deepcopy(W)
    W2["by_code"]["1-0"]["九州"]["w7"]["cap_hit"] = 0.37
    assert b.why_today(W2, "九州", "ja") == "九州は、直近7日に、値段の上限（10円）の近くの申し込みが、30分ごとの区切りの37%で買われました。", b.why_today(W2, "九州", "ja")
    assert b.why_cap_level(0.048) == "lo" and b.why_cap_level(0.054) == "lo" and b.why_cap_level(0.06) == "" and b.why_cap_level(0.295) == "hi"
    # 札がごく少ない管区の「札が◯MWだった日」の文は、上限の文と3か月前の比べが両方ある日も残す（その管区の説明の芯。行が5行を超えてよい）
    W5 = copy.deepcopy(W)
    W5["by_code"]["1-0"]["北陸"]["ago"] = {"month": "2026-08", "price": 3.59, "ratio": 0.26}
    t5 = b.why_text(W5, "1-0", "北陸", "ja")
    assert "申し込みが16MWだった" in t5 and t5.index("申し込みが16MWだった") < t5.index("上限（10円）") and t5.endswith("値段の上限（10円）の近くの申し込みが、30分ごとの区切りの60%で買われています。8月の値段は3.59円（申し込みは買う量の0.26倍）でした。"), t5
    # 上限の欄が無い束（第1版の形）では上限の文も札も出さない
    W3 = make_why("2026-11-24")
    assert "上限" not in b.why_text(W3, "1-0", "九州", "ja") and b.why_cap(W3, "1-0", "九州") is None
    # 守りで外した商品（caps に無い）は、割合の欄が在っても出さない
    W4 = copy.deepcopy(W)
    del W4["basis"]["caps"]["1-0"]
    assert b.why_cap(W4, "1-0", "北陸") is None and "上限" not in b.why_text(W4, "1-0", "北陸", "ja")
    assert "一次調整力は、この割合を出していません。" in b.why_cap_note(W4, "ja")


def area_why_events_tests(d):
    """出来事の理由の受け口（束の eprx.why.by_code.<商品>.<管区>.reasons と outlook.why_events。作るのは作業域の bin/market_why_events.py）。
    2026-11-30 中島「揚水が契約してとか火力がとまってとか曇が続く予定だから、休日があるからとかもっと理由をつけてわかりやすくして。札が多いか、需要が多い少ないとかじゃなくて」:
    束に理由が在れば、出来事の文を頭に出し、比の説明は後ろに「数字で見ると」として残す。束に無ければ頁は1文字も変わらない。"""
    W = make_why_cap("2026-11-24")
    old = {(a, lang): b.why_text(W, "1-0", a, lang) for a in b.AREA_SLUG for lang in ("ja", "en")}
    old_today = {(a, lang): b.why_today(W, a, lang) for a in b.AREA_SLUG for lang in ("ja", "en")}
    assert all(b.why_text_ratio(W, "1-0", a, lang) == old[(a, lang)] for (a, lang) in old)                 # 理由の無い束は、今までの文そのまま
    W1 = copy.deepcopy(W)
    R = W1["by_code"]["1-0"]
    R["関西"]["reasons"] = [
        {"type": "pumped", "sub": "off", "cls": "event", "lead": True, "ja": "関西は、送配電が契約で押さえている揚水（47万kW）が止まる計画で、その分も市場で買っています。",
         "en": "In Kansai, the pumped storage the grid operator holds under contract (470 MW) is scheduled to be out, so that volume is also bought in the market."},
        {"type": "outcome", "sub": "short", "cls": "outcome", "says_cap": True, "ja": "関西から出た売りの札は、関西の送配電が買う量より少なく、出した札はほとんど通りました（上限の10円に近い値付けの札も、コマの35%で通っています）。",
         "en": "Sell bids from Kansai were smaller than the volume its grid operator sought, and almost every bid offered cleared (bids priced near the 10-yen price cap cleared in 35% of slots)."}]
    R["東京"]["reasons"] = [
        {"type": "pumped", "sub": "on", "cls": "struct", "lead": True, "ja": "東京は、契約の揚水の分を、買う量から差し引いています。", "en": "In Tokyo, the grid operator deducts the volume covered by contracted pumped storage."},
        {"type": "rule", "sub": "since_ago", "cls": "event", "ja": "8月（平均4.15円）のあと、上限価格の引き下げ（9月1日・15円→10円）がありました。", "en": "Since Aug. (average 4.15 yen), the price cap was lowered from 15 to 10 yen (Sept. 1)."}]
    R["北陸"]["reasons"] = "こわれた欄"                                                                    # 形の崩れた欄は読まない（今までの文）
    R["九州"]["reasons"] = [{"type": "outcome", "ja": "", "en": None}, 3]                                  # 文の無い理由は捨てる
    # 選んだ管区のくわしい札（full=True）: 全部の理由と、数字だけの文
    tj = b.why_text(W1, "1-0", "関西", "ja", full=True)
    assert tj.startswith("関西は、送配電が契約で押さえている揚水（47万kW）が止まる計画で") and tj.endswith("数字で見ると、売り手の申し込みは、買う量の0.56倍です。申し込んだうち、買われたのは84%です。"), tj
    assert tj.count("上限") == 1 and "買う量より少ない状態" not in tj and "表れやすく" not in tj, tj                  # 後ろに残すのは数字だけ（型の説明と、上限の近くの札の事は、出来事の文で言ったら繰り返さない）
    te = b.why_text(W1, "1-0", "関西", "en", full=True)
    assert te.startswith("In Kansai, the pumped storage") and te.endswith(" In numbers: offers are 0.56 times the volume sought. Of the offers made, 84% were bought.") and te.count("price cap") == 1, te
    tk = b.why_text(W1, "1-0", "東京", "ja", full=True)
    assert tk.startswith("東京は、契約の揚水の分を") and tk.count("8月") == 1 and "数字で見ると、売り手の申し込みは、買う量の2.8倍です。申し込んだうち、買われたのは51%です。" in tk, tk      # 3か月前の月の比べは、決まりの替わりの文で言ったら繰り返さない
    # 9管区を並べる段（既定）: いちばんの訳の1文と数字だけ。その1文が言っていない事（上限の近くの札・3か月前の月）は、数字の側に残る
    ts = b.why_text(W1, "1-0", "関西", "ja")
    assert ts == R["関西"]["reasons"][0]["ja"] + "数字で見ると、売り手の申し込みは、買う量の0.56倍です。申し込んだうち、買われたのは84%です。値段の上限（10円）の近くの申し込みが、30分ごとの区切りの35%で買われています。", ts
    assert "関西から出た売りの札" not in ts and len(ts) < len(tj), ts
    tks = b.why_text(W1, "1-0", "東京", "ja")
    assert tks == "東京は、契約の揚水の分を、買う量から差し引いています。数字で見ると、売り手の申し込みは、買う量の2.8倍です。申し込んだうち、買われたのは51%です。値段の上限の近くの申し込みは、ほとんど買われていません（30分ごとの区切りの1%未満）。8月の値段は4.15円（申し込みは買う量の0.93倍）でした。", tks
    # 数字だけの文: 札がごく少ない管区は MW と割合・「札が◯MWだった日」は残す。札が多くほぼ通る管区は通った札の値付けの幅。買う量がほぼ0・落札なしは空
    W6 = copy.deepcopy(W)
    assert b.why_numbers(W6, "1-0", "北陸", "ja") == "売り手の申し込みは7MWです（買う量の10%）。申し込んだうち、買われたのは86%です。申し込みが16MWだった11月18日は、値段が5.65円でした。値段の上限（10円）の近くの申し込みが、30分ごとの区切りの60%で買われています。", b.why_numbers(W6, "1-0", "北陸", "ja")
    assert b.why_numbers(W6, "1-0", "北陸", "ja", cap=False) == "売り手の申し込みは7MWです（買う量の10%）。申し込んだうち、買われたのは86%です。申し込みが16MWだった11月18日は、値段が5.65円でした。"
    assert "買われた申し込みは、30分ごとの区切りの多くで、0.74〜1.41円の値段です。" in b.why_numbers(W6, "1-0", "四国", "ja"), b.why_numbers(W6, "1-0", "四国", "ja")
    assert b.why_numbers(W6, "3-2", "東京", "ja") == "" and b.why_numbers(W6, "3-2", "北陸", "ja") == "" and b.why_numbers(W6, "1-0", "沖縄", "ja") == ""
    assert "8月の値段は4.15円" in old[("東京", "ja")]
    for a in ("北陸", "九州", "北海道"):
        assert b.why_text(W1, "1-0", a, "ja") == old[(a, "ja")] and b.why_text(W1, "1-0", a, "en") == old[(a, "en")], a
    # きょうの要点の1文: 出来事か取引の結果の「いちばんの訳」だけ。いつもの形の説明（struct）は使わず、今までの文
    assert b.why_today(W1, "関西", "ja") == R["関西"]["reasons"][0]["ja"] and b.why_today(W1, "関西", "en") == R["関西"]["reasons"][0]["en"]
    assert b.why_today(W1, "東京", "ja") == old_today[("東京", "ja")] and b.why_today(W1, "北陸", "ja") == old_today[("北陸", "ja")]
    W7 = copy.deepcopy(W1)                                                                                 # 短い版（short_ja・short_en）が束に在れば、要点にはそれを出す（管区の札の文は長い版のまま）
    W7["by_code"]["1-0"]["関西"]["reasons"][0].update(short_ja="関西は、契約の揚水（47万kW）が止まる計画の期間で、その分も市場で買っています。", short_en="  ")
    assert b.why_today(W7, "関西", "ja") == "関西は、契約の揚水（47万kW）が止まる計画の期間で、その分も市場で買っています。"
    assert b.why_today(W7, "関西", "en") == R["関西"]["reasons"][0]["en"]                                   # 空の短い版は使わない
    assert b.why_text(W7, "1-0", "関西", "ja", full=True) == b.why_text(W1, "1-0", "関西", "ja", full=True)     # くわしい札は長い版のまま
    assert b.why_text(W7, "1-0", "関西", "ja").startswith("関西は、契約の揚水（47万kW）が止まる計画の期間で、その分も市場で買っています。数字で見ると、")   # 並べる段は短い版
    # 頁: 段と選んだ管区の札に同じ文が出て、検査（禁止の語・形）を通る
    y = with_simple(d)
    y["eprx"]["why"] = copy.deepcopy(W1)
    y["eprx"]["why"]["basis"]["latest"] = y["eprx"]["latest_day"]
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    base = {lang: b.render(y, lang, "2026-11-24", "2026-11", allf)[0] for lang in ("ja", "en")}
    for lang in ("ja", "en"):
        check_page(base[lang], lang, y, ORDER_S)
        assert htmllib.escape(b.why_text(y["eprx"]["why"], "1-0", "関西", lang), quote=False)[:60] in base[lang], lang
        full = htmllib.escape(b.why_text(y["eprx"]["why"], "1-0", "関西", lang, full=True), quote=False)
        assert full in base[lang] and base[lang].count(full) == 1, lang              # 全部の理由は、選んだ管区のくわしい札に1回だけ
    assert "数字で見ると、" in base["ja"] and " In numbers: " in base["en"]
    # 理由の出どころの一覧（束の eprx.why.events.source_note）は、訳の段の注に出す。束に無ければ出さない
    assert "管区ごとの理由の出どころ" not in base["ja"]
    ys = copy.deepcopy(y)
    ys["eprx"]["why"]["events"] = {"source_note": {"ja": "管区ごとの理由の出どころ: 試験の出どころ。", "en": "Sources for the area notes: test sources."}}
    for lang, want in (("ja", "管区ごとの理由の出どころ: 試験の出どころ。"), ("en", "Sources for the area notes: test sources.")):
        hs = b.render(ys, lang, "2026-11-24", "2026-11", allf)[0]
        check_page(hs, lang, ys, ORDER_S)
        assert hs.count('<p class="md-note">%s</p>' % want) == 1, lang
    # 見通しの札: 束に あす・これから1週間 の理由が在れば、札の理由の頭に出す。全国共通の理由は全国の札だけ・同じ種類は1回・表の替わりは繰り返さない
    o = y["outlook"]
    wk = (datetime.date.fromisoformat(o["made_on"]) + datetime.timedelta(days=5)).isoformat()
    ev = lambda t, ja, **k: dict({"type": t, "cls": "event", "when": wk, "ja": ja, "en": "EN " + ja}, **k)      # noqa: E731
    o["why_events"] = {"made_on": o["made_on"], "by_code": {"1-0": {
        "全国": {"week": [ev("need", "全国共通の表の替わりの文です。", common=True), ev("holiday", "全国の休みの日の文です。")]},
        "東京": {"tomorrow": [ev("need", "あすの表の替わりの文です。"), ev("weather", "あすの天気の文です。")],
                 "week": [ev("need", "東京の表の替わりの文です。", common=True), ev("need", "東京だけの表の替わりの文です。"), ev("holiday", "東京の休みの日の文です。")]}}}}
    L = b.long_of(y)
    assert L, "見通しの合成の束が読めない"
    S = b.series(y, L, "1-0", "東京")
    S1 = dict(S, weeks=[])                                                                                           # あす だけを出している札
    S7 = dict(S, weeks=[({"from": o["made_on"], "to": wk}, {"mid": 1.0})])                                           # これから1週間 も出している札
    assert S["tom"], "合成の束の東京の一次調整力は、あすを出している"
    h1_, _ = b.why_card(y, L, "ja", "1-0", "東京", S1)
    assert "理由（決まっている予定）" in h1_ and h1_.index("理由（決まっている予定）") < h1_.index("理由（見通しの決め方）"), h1_
    assert "あすの表の替わりの文です。" in h1_ and "あすの天気の文です。" in h1_ and "東京の休みの日の文です。" not in h1_, h1_          # 1週間を出していない札に、1週間の理由は出さない
    h, kinds = b.why_card(y, L, "ja", "1-0", "東京", S7)
    assert "東京だけの表の替わりの文です。" in h and "東京の休みの日の文です。" in h and "あすの天気の文です。" in h, h
    assert "あすの表の替わりの文です。" not in h and "全国共通" not in h and "東京の表の替わりの文です。" not in h, h      # 同じ種類は1週間の文だけ・全国共通の物は管区の札に出さない
    assert "に必要量の表が替わります" not in h and "新しい版に替わります" not in h, h                                    # 出来事の文で言った表の替わりは、「気をつける予定」で繰り返さない
    SN = b.series(y, L, "1-0", b.NAT)
    hn, _ = b.why_card(y, L, "ja", "1-0", b.NAT, dict(SN, weeks=S7["weeks"]))
    assert "全国共通の表の替わりの文です。" in hn and "全国の休みの日の文です。" in hn, hn
    he, _ = b.why_card(y, L, "en", "1-0", "東京", S7)
    assert "Why (what is already scheduled)" in he and "EN 東京の休みの日の文です。" in he, he
    z = copy.deepcopy(y)
    z["outlook"]["why_events"]["made_on"] = "2026-11-20"                                                              # 古い理由（作った日が違う）は出さない
    h0, _ = b.why_card(z, b.long_of(z), "ja", "1-0", "東京", b.series(z, b.long_of(z), "1-0", "東京"))
    z2 = copy.deepcopy(y)
    del z2["outlook"]["why_events"]
    h1, _ = b.why_card(z2, b.long_of(z2), "ja", "1-0", "東京", b.series(z2, b.long_of(z2), "1-0", "東京"))
    assert h0 == h1 and "理由（決まっている予定）" not in h0, "古い理由の束は、理由の無い束と同じ札"
    for lang in ("ja", "en"):
        check_page(b.render(y, lang, "2026-11-24", "2026-11", allf)[0], lang, y, ORDER_S)
    # 理由の無い束の頁は、受け口を入れる前と1文字も変わらない（今までの試験の束＝理由なし、で焼いた頁を2通りの呼び方で比べる）
    y0 = with_simple(d)
    y0["eprx"]["why"] = make_why_cap(y0["eprx"]["latest_day"])
    y0b = copy.deepcopy(y0)
    for ar in y0b["eprx"]["why"]["by_code"].values():
        for x in ar.values():
            x["reasons"] = []                                                                                         # 空の理由は、無いのと同じ
    for lang in ("ja", "en"):
        assert b.render(y0, lang, "2026-11-24", "2026-11", allf)[0] == b.render(y0b, lang, "2026-11-24", "2026-11", allf)[0], lang



def area_why_v2_tests(d):
    """v2（束の eprx.why.events.v2 が true）: 理由が先・倍率は後ろ（2026-11-30 中島「倍率は結果。理由を知りたい。ちゃんと仕事をやれ」）。
    印の無い束では今の題と札の言葉のまま。印のある束では新しい題・「こうなると、こう動く」の札（fl-wu）・数字の小さな行（fl-wnum）・訳の札（tag）・しくみの箱（fl-wd）・図の下の1文。
    rules の欄が欠けても落ちない。"""
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    y = with_simple(d)
    W = make_why_cap(y["eprx"]["latest_day"])
    R = W["by_code"]["1-0"]
    R["関西"]["reasons"] = [
        {"type": "pumped", "cls": "event", "lead": True, "side": "req", "row": True, "ja": "関西は、契約の揚水が止まる計画で、その分も市場で買っています。",
         "short_ja": "関西は、契約の揚水が止まっています。", "en": "In Kansai, contracted pumped storage is scheduled out, so that volume is bought in the market.",
         "short_en": "In Kansai, contracted pumped storage is out."},
        {"type": "outage", "cls": "event", "side": "bid", "ja": "関西の火力の1基が止まり、売りの札が減りました。", "en": "A thermal unit in Kansai went offline, so sell bids fell."},
        {"type": "outcome", "cls": "outcome", "side": "result", "says_cap": True, "ja": "上限の10円に近い札も、コマの35%で通っています。", "en": "Bids near the 10-yen cap cleared in 35% of slots."},
        {"type": "weather", "cls": "event", "side": "なにか", "ja": "曇りの日が続きました。", "en": "Cloudy days continued."}]
    R["関西"]["tag"] = {"ja": "揚水が計画停止中", "en": "Contracted pumped storage out"}
    R["東京"]["reasons"] = [{"type": "pumped", "cls": "struct", "lead": True, "ja": "東京は、契約の揚水の分を、買う量から差し引いています。", "en": "In Tokyo, the grid operator deducts contracted pumped storage."}]
    R["九州"]["reasons"] = []
    y["eprx"]["why"] = W
    v1 = {lang: b.render(y, lang, "2026-11-24", "2026-11", allf)[0] for lang in ("ja", "en")}
    for lang in ("ja", "en"):                                                                                   # 印なし: 今の題と札の言葉のまま・新しい作りは出ない
        h = v1[lang]
        assert ("なぜ高い・なぜ安い｜申し込みと買う量（直近7日）" if lang == "ja" else "Why high, why low | offers and volume sought (last 7 days)") in h, lang
        assert not any(k in h for k in ('class="fl-wu"', "fl-wnum", 'class="fl-wd"', "fl-cws", "fl-wus", "揚水が計画停止中", "Contracted pumped storage out")), lang
    assert "安い申し込みから買われる" in sec(v1["ja"], "outlook") or "申し込みが足りない" in sec(v1["ja"], "outlook")
    y2 = copy.deepcopy(y)
    W2 = y2["eprx"]["why"]
    W2.setdefault("events", {})["v2"] = True
    W2["rules"] = {"made_for": "2026-11-24", "items": [
        {"key": "pumped", "title": {"ja": "揚水が止まると", "en": "When contracted pumped storage is out"}, "arrow": {"ja": "買う量が増える", "en": "the volume sought rises"},
         "now_short": {"ja": "いま: 関西", "en": "Now: Kansai"}, "now_n": 1, "move": {"ja": "動く事の1文。", "en": "What moves."},
         "size": {"ja": "大きさの1文。", "en": "Size."}, "now": {"ja": "いまの事実。", "en": "Now fact."}, "ahead": {"ja": "1週間の事。", "en": "Week."}, "link": "c5"},
        {"key": "cloud", "title": {"ja": "曇りが続くと", "en": "When cloudy days continue"}, "arrow": {"ja": "買う量が増える", "en": "the volume sought rises"},
         "now_short": {"ja": "いま: なし", "en": "Now: none"}, "now_n": 0, "move": {"ja": "曇りの1文。", "en": "Cloud."}, "size": {"ja": "曇りの大きさ。", "en": "Cloud size."},
         "now": {"ja": "直近7日はありません。", "en": "Nothing in the last 7 days."}, "link": "c2\"><script>"},
        {"key": "broken", "title": {"ja": "欄が欠けた札"}}, "こわれた札", None]}
    v2 = {lang: b.render(y2, lang, "2026-11-24", "2026-11", allf)[0] for lang in ("ja", "en")}
    for lang in ("ja", "en"):
        J = lang == "ja"
        h, o = v2[lang], sec(v2[lang], "outlook")
        check_page(h, lang, y2, ORDER_S)
        assert ("なぜ高い・なぜ安い｜管区ごとの理由（直近7日）" if J else "Why high, why low | reasons by area (last 7 days)") in o and o.count('<h3 id="why">') == 1, lang
        assert o.count('<details class="fl-wu">') == 2 and "欄が欠けた札" not in o and "<script>" not in o.split('id="why"')[1], lang       # 欠けた札は出さない・行き先の印は字を確かめる
        assert '<span class="fl-wun z">' in o and ("こうなると、こう動く" if J else "When this happens, this moves") in o and "<table" not in o.split('id="why"')[1].split("<h3")[0], lang
        assert o.count('class="fl-wd"') == 1 and o.index("fl-wus") < o.index('fl-wpc') < o.index('class="fl-wd"') < o.index('class="md-note"', o.index('class="fl-wd"')), lang
        assert ("揚水が計画停止中" if J else "Contracted pumped storage out") in o and ("安い申し込みから買われる" if J else "Cheapest offers are bought") not in o.split('id="why"')[1].split("<h3")[0], lang
        assert ("関西は、契約の揚水が止まっています。" if J else "In Kansai, contracted pumped storage is out.") in o and "fl-wnum" in o, lang
        assert ("この7日の理由は、まだ分かっていません。" if J else "The reason for these 7 days is not yet understood.") in o, lang
        assert ("「申し込み ÷ 買う量」は結果です。" if J else "Offers ÷ volume sought is a result.") in o and o.index("は結果です" if J else "is a result") < o.index('id="why"'), lang
        assert ('<span class="h">送配電会社が買う量</span>' if J else '<span class="h">Volume sought</span>') in h and ('<span class="h">売り手の申し込み</span>' if J else '<span class="h">Offers</span>') in h and ("取引の結果（数字）" if J else "Auction outcome (figures)") in h, lang
    # 見通しを出していない商品（四国の枠）も、最新の受渡日に書いた理由（束の story.day）は、閉じた札で出す（2026-12-24。前は1行だけで、書いた理由が頁に出ていなかった）
    for lang in ("ja", "en"):
        J = lang == "ja"
        yh = copy.deepcopy(y2)
        cell = copy.deepcopy(W2["by_code"]["1-0"]["四国"])
        cell["story"] = {"day": [{"side": "price", "ja": "四国の枠の、その日の理由です。", "en": "The reason for that day in Shikoku.", "cert": "確か"}, {"side": "bid", "ja": 3}, "こわれた"]}
        yh["eprx"]["why"]["by_code"]["1-1"] = {"四国": cell}
        o = sec(b.render(yh, lang, "2026-11-24", "2026-11", allf)[0], "outlook")
        assert "fl-hw" not in sec(v2[lang], "outlook") and "fl-hw" not in sec(v1[lang], "outlook"), "その日の段が無い束では、札を作らない"
        hw = o[o.index('<details class="fl-ad" data-area="shikoku"'):].split('<details class="fl-ad"')[1].split('<details class="fl-wu fl-hw">')
        assert o.count("fl-hw") == 1 and len(hw) == 2 and ("四国の、見通しを出していない待機の種類の「値段の理由」（" if J else "Why prices moved: types without an outlook in Shikoku (") in hw[1], lang
        body = hw[1].split("</details>")[0]
        assert body.count('class="fl-cws"') == 1 and ("その日の理由です。" if J else "for that day in Shikoku.") in body and b.esc(b.PROD_JA["1-1"] if J else b.PROD_EN["1-1"]) in body and "fl-card" not in body, lang
    # 行の作り: 訳が先・数字は小さく後ろ。理由の無い管区は「まだ分かっていません」と数字
    hd, nm = b.why_v2_row(W2, "1-0", "関西", "ja")
    assert hd == "関西は、契約の揚水が止まっています。" and nm == "数字: 申し込みは買う量の0.56倍。申し込んだうち、買われたのは84%", (hd, nm)          # 行の数字は、倍と通った割合だけの短い1行
    assert b.why_v2_row(W2, "1-0", "関西", "en")[1] == "Figures: offers are 0.56× the volume sought. Of the offers, 84% were bought", b.why_v2_row(W2, "1-0", "関西", "en")
    assert b.why_v2_row(W2, "1-0", "北陸", "ja")[1] == "数字: 申し込みは7MW（買う量の10%）。申し込んだうち、買われたのは86%", b.why_v2_row(W2, "1-0", "北陸", "ja")   # 札がごく少ない管区
    W2b = copy.deepcopy(W2)                                                                                   # row は束の側で最大2つ・2つ目の頭の言葉も束の側＝頁はそのままつなぐ（日本語は空きなし・英語は空き1つ）
    W2b["by_code"]["1-0"]["関西"]["reasons"][1].update(row=True, short_ja="売りの札の側では、火力の1基が止まりました。", short_en="Sell-bid side: a thermal unit went offline.")
    assert b.why_v2_row(W2b, "1-0", "関西", "ja")[0] == "関西は、契約の揚水が止まっています。売りの札の側では、火力の1基が止まりました。"
    assert b.why_v2_row(W2b, "1-0", "関西", "en")[0] == "In Kansai, contracted pumped storage is out. Sell-bid side: a thermal unit went offline."
    W2c = copy.deepcopy(W2)                                                                                   # 新しい type の名前（few・noreq・noevent）にも依らない
    W2c["by_code"]["1-0"]["九州"]["reasons"] = [{"type": "noevent", "side": "price", "row": True, "cls": "outcome", "lead": True, "ja": "出来事は見当たりません。", "en": "No event found."}]
    hd, nm = b.why_v2_row(W2c, "1-0", "九州", "ja")
    assert hd == "出来事は見当たりません。" and nm.startswith("数字: 申し込みは買う量の"), (hd, nm)
    assert "上限" not in "".join(b.why_v2_row(W2, "1-0", a, "ja")[1] for a in b.AREA_SLUG) and "8月" not in "".join(b.why_v2_row(W2, "1-0", a, "ja")[1] for a in b.AREA_SLUG)
    hd, nm = b.why_v2_row(W2, "1-0", "九州", "ja")
    assert hd == "この7日の理由は、まだ分かっていません。" and nm.startswith("数字: 申し込みは"), (hd, nm)
    hd, nm = b.why_v2_row(W2, "1-0", "東京", "ja")                                                             # row の無い管区は、いちばんの訳の短い1文
    assert hd == "東京は、契約の揚水の分を、買う量から差し引いています。" and nm, (hd, nm)
    assert b.why_v2_row(W2, "3-2", "東京", "ja")[1] == ""                                                       # 買う量ほぼ0・落札なしの管区は数字を付けない
    fh = b.why_v2_full_html(W2, "1-0", "関西", "ja")
    assert fh.index('<span class="h">送配電会社が買う量</span>') < fh.index('<span class="h">売り手の申し込み</span>') < fh.index('<span class="h">値段</span>') < fh.index("取引の結果（数字）") and "曇りの日が続きました。" in fh.split('<span class="h">値段</span>')[1], fh
    assert fh.count("上限") == 1, fh                                                                            # 理由で言った上限の事は、数字で繰り返さない
    # rules の欄が欠けても落ちない
    for bad in (None, [], {"items": None}, {"items": [{}]}, {"items": [{"title": "字", "arrow": 3, "move": [], "now": {}}]}, "こわれた"):
        W3 = copy.deepcopy(W2)
        W3["rules"] = bad
        assert b.why_rules_html(W3, "ja") == "", bad
        y3 = copy.deepcopy(y2)
        y3["eprx"]["why"] = W3
        h3 = b.render(y3, "ja", "2026-11-24", "2026-11", allf)[0]
        assert 'class="fl-wu"' not in h3 and "管区ごとの理由（直近7日）" in h3, bad
    y5 = copy.deepcopy(d)                                                                                      # 上に「9管区を並べる」図の無い日（棒の形）も、訳が先・数字は小さく後ろ
    y5["eprx"]["why"] = copy.deepcopy(W2)
    y5["eprx"]["why"]["basis"]["latest"] = y5["eprx"]["latest_day"]
    for lang in ("ja", "en"):
        h5 = b.render(y5, lang, "2026-11-24", "2026-11", figs())[0]
        o5 = h5.split('id="why"')[1].split("<h3")[0]
        assert 'class="fl-wb fl-wp"' in o5 and "fl-wnum" in o5 and 'class="fl-wu"' in o5 and ("揚水が計画停止中" if lang == "ja" else "Contracted pumped storage out") in o5, lang
        assert ("すぐ上の図にあります" if lang == "ja" else "in the panels just above") not in o5, lang
    W4 = copy.deepcopy(W2)                                                                                     # 印が true 以外（"true"・1）は v2 にしない
    for v in ("true", 1, False):
        W4["events"]["v2"] = v
        assert not b.why_v2(W4), v


def mid_shelf(path, last="2026-12-25", jk={}, short={}, el=None, jl=None, start="2026-11-01"):
    """小さな棚を作る。jk＝管区→需給実績の最後の日（それより後は無い）・short＝(管区, 日)→その日の届いた個数。値は (日, 時刻) から決まる式（下の want_* と同じ）。"""
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    con.execute("create table jepx_spot (date text, koma int, area text, price real)")
    con.execute("create table area_jukyu (date text, koma int, area text, demand real, solar real)")
    con.execute("create table eprx_block (date text, blk int, nblk int, code text, area text, status text, avg_price_res real, won_mw_res real)")
    J, U, E = [], [], []
    x = datetime.date.fromisoformat(start)
    while x.isoformat() <= last:
        iso = x.isoformat()
        for i, a in enumerate(["システム"] + fm.AREAS):
            if iso <= (jl or last):
                J += [(iso, k, a, mid_price(iso, k, i)) for k in range(1, 49)]
            if i and iso <= jk.get(a, _day(last, -2)):
                U += [(iso, k, a, 10000.0 * i, 500.0 * i if 16 <= k <= 32 else 0.0) for k in range(1, short.get((a, iso), 48) + 1)]
            if iso <= (el or last):
                for c in ("1-0", "3-2"):                                  # 棚に無い種類が在っても落ちない事も、ここで見る
                    if c == "3-2" and a == "四国":                     # 1回も買われない組
                        E += [(iso, k, 48, c, "四国", "prompt", 0.0, 0.0) for k in range(1, 49)]
                        continue
                    E += [(iso, k, 48, c, "全国" if not i else a, "prompt", (4.0 if 35 <= k <= 40 else 1.0) + (1.0 if k % 2 else 0.0), 30.0 if k % 2 else 10.0) for k in range(1, 49)]
        x += datetime.timedelta(days=1)
    con.executemany("insert into jepx_spot values (?,?,?,?)", J)
    con.executemany("insert into area_jukyu values (?,?,?,?,?)", U)
    con.executemany("insert into eprx_block values (?,?,?,?,?,?,?,?)", E)
    con.commit()
    con.close()


def _day(iso, n):
    return (datetime.date.fromisoformat(iso) + datetime.timedelta(days=n)).isoformat()


def mid_price(iso, k, i):
    """平日 10円＋管区の番号・休日 6円＋番号。12/23 の 17時30分（36個目）だけ 9円高い。"""
    return (6.0 if fm.is_off(iso) else 10.0) + i + (9.0 if (iso == "2026-12-23" and k == 36) else 0.0)


def mid_data(html):
    return json.loads(re.search(r'<script type="application/json" id="fl-mid-data">(.*?)</script>', html, re.S).group(1))


def mid_tests():
    """「1日と今月の動きを、図で見る」（flash_mid・2026-12-25）: ふつうの日／管区の実績が遅れた日／届きかけの日／月の初め／棚が無い・古い・壊れた日。"""
    # 祝日（決まりから計算）: 振替休日・祝日に挟まれた日・年をまたぐ
    H = {x.isoformat() for y in (2026, 2027, 2032) for x in fm.holidays(y)}
    assert {"2026-05-06", "2026-09-21", "2026-09-22", "2026-09-23", "2026-11-23", "2027-01-01", "2027-01-11", "2027-03-21", "2027-03-22", "2032-09-21"} <= H and "2026-12-23" not in H and "2026-12-25" not in H
    dd = make(e_month="2026-12", e_days=25, j_month="2026-12", j_days=25)
    dd["eprx"]["latest_day"] = dd["jepx"]["latest_day"] = "2026-12-25"
    with tempfile.TemporaryDirectory() as t:
        keep, fm.SHELF = fm.SHELF, os.path.join(t, "s.sqlite")

        def go(lang="ja", x=None, **kw):
            fm._CACHE.clear()
            if kw is not None and "skip" not in kw:
                mid_shelf(fm.SHELF, **kw)
            h = b.render(x or dd, lang, "2026-12-25", "2026-11", figs())[0]
            if 'id="mid"' in h:                                          # 検査はこの段だけを見る（頁の全部は、ほかの試験と焼く時の検査が見る）
                m = h[h.index('<h3 id="mid">'):h.index("</script>", h.index("window.flMid="))]
                assert "None" not in m and not re.search(r"(?i)\bnan\b|undefined", m), "mid"
                assert not b.safety([m], None if lang == "ja" else b.brp.FORBIDDEN_EN)
            return h
        # 1) 北海道の実績だけ遅れ・24日は途中まで届いた日 → 図1は 12/23 のまま（古い方へ落とさない）、北海道と全国は下の段だけ出さない
        part = {(a, "2026-12-24"): 30 for a in fm.AREAS}
        jk = dict({a: "2026-12-24" for a in fm.AREAS}, **{"北海道": "2026-12-20"})
        for lang in ("ja", "en"):
            J = lang == "ja"
            h = go(lang, jk=jk, short=part)
            ez = h.split('id="easy"')[1].split('<details class="fl-more"')[0]
            assert ez.count('<h3 id="mid">') == 1 and ez.index('id="ez-chart"') < ez.index('id="ez-lg"') < ez.index('id="mid"'), "置き場所は、9つの管区の図のすぐ後"
            if 'class="fl-ez-mv"' in ez:
                assert ez.index('id="mid"') < ez.index('class="fl-ez-mv"')
            assert ez.count('<figure class="mg ') == 3 and ez.count('class="mt"') == 3 and "<table" not in h and "fl-ez-row" not in ez.split('id="mid"')[1], "図は3枚・ボタンの列を足さない"
            assert "window.flMid(cur)" in h and h.count("fl-mid{") >= 1 and b.eprx_credit.credit(lang)[:20] in htmllib.unescape(ez.split('id="mid"')[1])
            assert 'id="more">' in h and '<details class="fl-more" id="more" open' not in h, "くわしくは畳んだまま"
            M = mid_data(h)
            F = M["f1"]
            assert F["iso"] == "2026-12-23" and set(F["a"]) == set(["all"] + fm.SLUGS) and F["un"] == 10 and not F["off"], (F["iso"], F["un"])
            assert F["a"]["tokyo"]["p"][35] == 22.0 and F["a"]["tokyo"]["u"] == [13.0] * 48 and F["a"]["tokyo"]["i"] == 35, "ふだん＝前の14日の平日の真ん中"
            assert F["a"]["tokyo"]["m"] == [3000] * 48 and F["a"]["tokyo"]["o"][20] == 150, "MW → 万kW"
            assert "m" not in F["a"]["hokkaido"] and F["a"]["hokkaido"]["n"]
            assert F["a"]["all"]["m"] == [sum(F["a"][s_]["m"][k] for s_ in fm.SLUGS if s_ != "hokkaido") for k in range(48)], "遅れた管区がある日の全国は、届いた管区だけの合計"
            assert ("北海道を除く8つの管区の合計" if J else "total of 8 areas, without Hokkaido") in F["a"]["all"]["n"]
            assert ("12月20日まで" if J else "up to Dec 20") in F["a"]["hokkaido"]["n"] and ("北海道" if J else "Hokkaido") in F["a"]["all"]["n"]
            assert F["s"]["1-0"]["tokyo"][3] == 1.75 and F["s"]["1-0"]["tokyo"][18] == 4.75, "1時間の平均は、買われた量で重みを付ける（30MW と 10MW）"
            tt = F["t"]["1-0"]["tokyo"]
            assert tt == ("12月23日（水）の東京は、17時30分の電気がふだんより9.0円高く、待機（一次調整力）は17時台がいちばん高くなりました。" if J else
                          "Dec 23 (Wed), Tokyo: electricity at 17:30 cost 9.0 yen/kWh more than usual, and standby (Primary) was dearest between 17:00 and 18:00."), tt
            assert ("買われませんでした" if J else "no standby") in F["t"]["3-2"]["shikoku"] and F["s"]["3-2"]["shikoku"] == [None] * 24
            E = M["e"]
            assert len(E["x"]) == 25 and E["m0"] == 0 and E["o"][4:6] == "11" and E["r"]["1-0"]["tokyo"] == E["v"]["1-0"]["tokyo"][0]
            assert ("ほぼ同じ" if J else "about the same") in E["t2"]["1-0"]["tokyo"] and E["v"]["3-2"]["shikoku"] == [None] * 25
            for F_ in (M["e"], M["j"]):                                       # 日×時間は段の字だけ（値を渡さない）・1日24字・段は7つまで
                for c, A in F_["c"].items():
                    assert 1 <= len(F_["g"][c]) <= 6 and F_["g"][c] == sorted(set(F_["g"][c]))
                    for s_, v in A.items():
                        assert re.fullmatch(r"[0-6.]{24}(\|[0-6.]{24}){%d}" % (len(F_["x"]) - 1), v), (c, s_)
            assert E["h"]["1-0"]["tokyo"] == 17 and E["h"]["3-2"]["shikoku"] == -1 and ("25日のうち25日" if J else "25 of 25") in E["t3"]["1-0"]["tokyo"], E["t3"]["1-0"]["tokyo"]
            w = M["j"]["v"]["j"]["tokyo"]
            assert w[0] == 13.0 and w[4] == 9.0 and ("電気の値段" if J else "electricity price") in M["j"]["t2"]["j"]["tokyo"]
            # 重さ（月の終わりの31日でも 200KB まで）と、30分ごとの待機の値段の列を渡していない事
            sect = ez[ez.index('<h3 id="mid">'):ez.index("</script>", ez.index("window.flMid=")) + 9]
            assert len(sect.encode("utf-8")) + 24 * 1024 < 200 * 1024, len(sect.encode("utf-8"))
            assert all(len(v) == 24 for A in F["s"].values() for v in A.values()), "待機は1時間ごとの平均だけ"
            for k in ("1", "2", "3"):
                assert re.search(r'id="mid-t%s">[^<]{12,}<' % k, ez) and re.search(r'id="mid-n%s">[^<]*%s' % (k, "12月2" if J else "Dec 2"), ez), ("題と日付が焼いてある", k)
        # 2) 全部の管区がそろった日: 全国は9つの合計
        M = mid_data(go())
        assert M["f1"]["iso"] == "2026-12-23" and M["f1"]["a"]["all"]["m"] == [45000] * 48 and "n" not in M["f1"]["a"]["all"]
        # 3) 実績が半分より多くの管区で遅れた時だけ、そろう日まで戻る。10日より前にしか無ければ、値段の最新の日で、下の段は出さない
        M = mid_data(go(jk=dict({a: "2026-12-23" for a in fm.AREAS}, **{a: "2026-12-21" for a in fm.AREAS[:5]})))
        assert M["f1"]["iso"] == "2026-12-21"
        M = mid_data(go(jk={a: "2026-12-01" for a in fm.AREAS}))
        assert M["f1"]["iso"] == "2026-12-25" and all("m" not in v and v["n"] for v in M["f1"]["a"].values())
        # 4) 月の初め: 前の月の終わりの日を足して14日。題は「ここまで2日の平均」・平均は今月の日だけ・見出しの注が月をまたいだと言う
        d2 = copy.deepcopy(dd)
        d2["eprx"]["latest_day"] = d2["jepx"]["latest_day"] = "2027-01-02"
        for lang in ("ja", "en"):
            h = go(lang, x=d2, last="2027-01-02")
            E = mid_data(h)["e"]
            assert E["x"][0] == "2026-12-20" and len(E["x"]) == 14 and E["m0"] == 12 and E["m"] == ("1月" if lang == "ja" else "Jan"), E["x"]
            assert ("ここまで2日の平均" if lang == "ja" else "(2 days)") in E["t2"]["1-0"]["tokyo"] and ("12月の終わりの12日" if lang == "ja" else "last 12 days of Dec") in h
        assert mid_data(go(x=d2, last="2027-01-02"))["f1"]["iso"] == "2026-12-31"
        # 5) 棚の日付が頁の束と違う: 新しい・少し古い時は棚の日付を書く／4日より古い市場はその図だけ抜く／両方古い・棚が無い・壊れた時は段ごと抜けて頁は焼ける
        M = mid_data(go(el="2026-12-24"))
        assert M["e"]["last"] == "12月24日（木）" and M["j"]["last"] == "12月25日（金）"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            M = mid_data(go(el="2026-12-18"))
            assert M["e"] is None and M["j"] and M["f1"]["s"] == {} and M["f1"]["t"]["1-0"]["tokyo"].endswith("9.0円高くなりました。"), M["f1"]["t"]["1-0"]["tokyo"]
            assert "その市場の図を出さない" in out.getvalue()
            M = mid_data(go(jl="2026-12-18"))
            assert M["f1"] is None and M["j"] is None and M["e"]
            for bad in ("old", "none", "broken", "empty"):
                if bad == "old":
                    h = go(el="2026-12-10", jl="2026-12-10", last="2026-12-10")
                else:
                    if os.path.exists(fm.SHELF):
                        os.remove(fm.SHELF)
                    if bad == "broken":
                        open(fm.SHELF, "wb").write(b"not a database" * 100)
                    if bad == "empty":
                        mid_shelf(fm.SHELF, last="2026-10-01")          # 1行も無い棚
                    n0 = len(out.getvalue())
                    h = go(skip=1)
                    assert len(out.getvalue()) > n0, ("黙らない", bad)
                assert 'id="mid"' not in h and 'id="ez-chart"' in h and ".fl-mid" not in h, bad
        fm.SHELF = keep
        fm._CACHE.clear()


def make_late(late, last="2026-11-24", to="2026-11-25", outlook=True):
    """速報値が種類ごとに違う日に届いた束（late の種類だけ last まで・ほかは to まで）。形は bin/market_flash.py の eprx.ahead・outlook.ahead と同じ。"""
    x = with_simple(make(e_days=24, j_days=25))
    codes = [c for c, _ in CODES]
    early = [c for c in codes if c not in late]
    x["eprx"]["ahead"] = {"latest": {c: (last if c in late else to) for c in codes}, "to": to, "late": list(late), "days": [
        {"date": to, "rows": [{"code": c, "name": n, "ratio": 120.0, "award": 60.0, "price": 7.77 + i, "komas": 48} for i, (c, n) in enumerate(CODES) if c in early],
         "by_area": {c: {a: 8.88 for a in b.AREAS9} for c in early}, "hourly": {c: [2.0] * 24 for c in early}}]}
    if outlook:
        o2, L2 = make_outlook(to), make_long(to)
        for i, (c, _) in enumerate(CODES):                               # 実績の列の最後の日は、取引所の分と同じ値
            o2["daily"][c]["recent"][-1]["price"] = 7.77 + i
        x["outlook"]["ahead"] = {c: {"last": to, "daily": {k: o2["daily"][c][k] for k in ("recent", "fcst", "method")}, "weeks": L2["weeks"][:4], "national": {"weeks": L2["national"][c]["weeks"][:4]},
                                     "area": {a: {"days": L2["area"][c][a]["days"], "weeks": L2["area"][c][a]["weeks"][:4]} for a in b.AREAS9}, "show": x["outlook"]["long"]["show"][c], "next_dir": {}} for c in early}
    return x


def late_tests():
    """取引所の速報値が種類ごとに違う日に届いた日（2026-12-25）: 届いた種類は翌日分まで・遅れた種類はそろう日のまま、その種類を選んだ時だけ1行。そろった日は1字も変わらない。"""
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    R = lambda x, lang: b.render(x, lang, "2026-11-24", "2026-11", allf)[0]  # noqa: E731
    even = with_simple(make(e_days=24, j_days=25))
    base = {lang: R(even, lang) for lang in ("ja", "en")}
    assert all("ez-late" not in h and "まだ取引所から" not in h and "has not yet sent" not in h for h in base.values()), "そろった日に、遅れの字が出ている"
    names = dict(ja=b.PROD_JA, en=b.PROD_EN)
    for late in (["4-0"], ["1-0"], ["1-0", "4-0", "3-2"]):
        x = make_late(late)
        keep = copy.deepcopy(x)
        for lang in ("ja", "en"):
            J, h, w = lang == "ja", R(x, lang), (lang, late)
            assert x == keep, "束を書き換えない"
            no_none(h, w)
            assert "<table" not in h, w
            # 頭の札: どこまで届いたかを、遅れた種類の名前と日付つきで
            v = visible_text(h)
            assert ("11月25日の分まで（%sは11月24日まで）" % "・".join(names["ja"][c] for c in b.SIMPLE_ORDER if c in late) if J else "up to Nov 25 (") in v, w
            # 1行の注は、初めに出る種類（一次調整力）が遅れた日だけ見える。ほかの種類の注は、選んだ時に台本が出す
            m = re.search(r'<p class="fl-ez-late" id="ez-late"[^>]*?( hidden)?>([^<]*)</p>', h)
            assert m and bool(m.group(1)) == ("1-0" not in late) and bool(m.group(2)) == ("1-0" in late), (w, m and m.groups())
            for c, _ in CODES:
                n = b.late_note(x, c, lang)
                assert bool(n) == (c in late) and (not n or ("11月25日の分は、まだ取引所から届いていません" if J else "for Nov 25") in n), (w, c, n)
                D, L = b.kview(x, x["outlook"]["long"], c)
                assert (D is x) == (c in late), (w, c)
                if c not in late:                                       # 先に届いた種類: 値段は 25日・見通しは26日から＝決まった日の見通しを残さない
                    assert D["eprx"]["latest_day"] == "2026-11-25" and D["eprx"]["day"]["rows"][0]["price"] == 7.77 + [q for q, _ in CODES].index(c), (w, c)
                    assert D["outlook"]["daily"][c]["fcst"][0]["date"] == "2026-11-26" and L["weeks"][0]["from"] == "2026-11-26", (w, c)
                    assert D["eprx"]["mtd"] == x["eprx"]["mtd"], "月の集計は、そろう日のまま"
            if "1-0" not in late:
                t = h.split('id="ez-tiles"')[1].split('id="ez-late"')[0]
                assert "7.77" in t and ("11月25日" if J else "Nov 25") in t and ("11月26日" if J else "Nov 26") in t, (w, visible_text(t)[:300])
            assert not b.safety([h.split("<footer")[0].split("</head>")[1]], None if J else b.brp.FORBIDDEN_EN), w
        emb = b.embed_pages(x, figs())
        for n, c in b.EMBED_AREAS:
            assert ("まだ取引所から届いていません" in emb[b.embed_rel("ja", n)].decode("utf-8")) == (c in late), (late, n)
    # 値段だけ先に届き、その次の日からの見通しがまだ無い: 決まった日の見通しは出さず、「まだ作り直せていません」
    x = make_late(["4-0"], outlook=False)
    for lang in ("ja", "en"):
        t = R(x, lang).split('id="ez-tiles"')[1].split('id="ez-late"')[0]
        assert "7.77" in t and ("先の見通しを、まだ作り直せていません" if lang == "ja" else "The outlook has not been rebuilt yet") in t, lang
    # 足した鍵の形がこわれた束: 鍵の無い時と1字も違わない頁
    for spoil in ({"latest": None}, {"days": "x"}, {"to": "x"}, {"to": "2026-11-24"}):
        y = make_late(["4-0"])
        y["eprx"]["ahead"].update(spoil)
        z = b.drop_ahead(y)
        assert "ahead" not in z["eprx"] and "ahead" not in z["outlook"] and R(y, "ja") == R(z, "ja") == base["ja"], spoil
    # 遅れた種類が届いた後（翌朝）: 鍵が無くなり、注も消える
    assert "ez-late" not in R(b.drop_ahead(make_late(["4-0"])), "ja")
    # 「1日と今月の動きを、図で見る」: 棚で種類ごとの最後の日が違う日だけ、組を分ける
    with tempfile.TemporaryDirectory() as t:
        keep, fm.SHELF = fm.SHELF, os.path.join(t, "s.sqlite")
        try:
            dd = make(e_month="2026-12", e_days=24, j_month="2026-12", j_days=25)
            for cut in ("3-2", "1-0", None):
                fm._CACHE.clear()
                mid_shelf(fm.SHELF)
                if cut:
                    con = sqlite3.connect(fm.SHELF)
                    con.execute("delete from eprx_block where code=? and date='2026-12-25'", (cut,))
                    con.commit()
                    con.close()
                h = b.render(dd, "ja", "2026-12-25", "2026-11", figs())[0]
                M = mid_data(h)["e"]
                if not cut:
                    assert "eg" not in M and "gs" not in M and "M.e.gs" not in h, "そろった日は、組を分けない"
                    continue
                own = M["gs"][M["eg"]["3-2"]]
                assert (M["last"], own["last"]) == (("12月25日（金）", "12月24日（木）") if cut == "3-2" else ("12月24日（木）", "12月25日（金）")), (cut, M["last"], own["last"])
                assert "M.e.gs" in h and own["n2"] and own["n3"], cut
        finally:
            fm.SHELF = keep
            fm._CACHE.clear()


def six_check():
    """足りない時の電気の値段（imbalance）と融通の指示（interchange）の段（作業域の旗 market_flash_six_enabled の後ろ＝入力に鍵が無ければ頁は前と同じ）。"""
    xo = with_simple(make())
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    base = {lang: b.render(xo, lang, "2026-11-24", "2026-11", allf)[0] for lang in ("ja", "en")}
    assert "不足インバランス" not in base["ja"] and "shortfall imbalance" not in base["en"] and "融通の指示" not in base["ja"], "鍵が無ければ頁は前と同じ"
    days = ["2026-11-%02d" % i for i in range(1, 25)]
    dm = {a: [{"date": x, "max": 30.0 + (i % 7) * 10 + (200.0 if (a == "関西" and i == 23) else 0), "slot_time": "15:00"} for i, x in enumerate(days)] for a in b.AREAS9}
    sm = {a: {"days": 24, "daily_max_mean": 50.0, "month_max": 230.0 if a == "関西" else 90.0, "month_max_at": "2026-11-24 15:00", "days_ge_100": 1, "slots_ge_150": 0} for a in b.AREAS9}
    ev = [{"date": "2026-11-20", "start": "16:00", "end": "19:30", "end_date": "2026-11-20", "to_area": "東北", "from_area": ["東京"], "max_kw": 400000, "reason": "供給力不足", "issued_at": "2026-11-20T15:00"},
          {"date": "2026-11-23", "start": "16:30", "end": "18:30", "end_date": "2026-11-23", "to_area": "北海道", "from_area": ["東北", "東京"], "max_kw": 33200, "reason": "天候状況変化に伴う需要増加および風力発電の出力減少", "issued_at": "2026-11-23T15:00"}]
    x = copy.deepcopy(xo)
    x["imbalance"] = {"ok": True, "ym": "2026-11", "days": days, "daily_max": dm, "summary": sm, "published_at": "2026-11-25 06:00", "source_url": "https://www.imbalanceprices-cs.jp/"}
    x["interchange"] = {"ok": True, "ym": "2026-11", "events": ev, "fetched_at": "2026-11-25T07:00:00+09:00", "source_url": "https://www.occto.or.jp/institution/shiji/index.html"}
    for lang in ("ja", "en"):
        h = b.render(x, lang, "2026-11-24", "2026-11", allf)[0]
        sc = h.split('id="schedule"')[1]
        assert ("不足インバランス料金" if lang == "ja" else "shortfall imbalance price") in sc and ("融通の指示" if lang == "ja" else "interchange instructions") in sc, lang
        assert 'data-area="hokkaido"' in sc and "230" in sc, lang
        assert ("400MW" in sc and "33.2MW" in sc) if lang == "ja" else ("400 MW" in sc and "33.2 MW" in sc), lang                 # 量と最高値は入力のまま（丸めない）
        assert ("東北が、東京から受けた" if lang == "ja" else "Tohoku received from Tokyo") in sc
        if lang == "en":
            assert "weather change: higher demand and lower wind output" in sc and "Hokkaido received from Tohoku, Tokyo" in sc
        assert not b.safety([h.split("<footer")[0].split("</head>")[1]])
    # 取れなかった日は、その旨だけ（頁は止めない）
    x["imbalance"] = {"ok": False, "ym": "2026-11", "why": "URLError: x"}
    x["interchange"] = {"ok": False, "ym": "2026-11", "why": "ValueError: y"}
    for lang in ("ja", "en"):
        h = b.render(x, lang, "2026-11-24", "2026-11", allf)[0]
        assert h.count("きょうは取れませんでした" if lang == "ja" else "Could not be fetched today") == 2 and "URLError" not in h, lang
    # 融通の指示が1件も無い月は、図なしで1文
    x["imbalance"] = {"ok": True, "ym": "2026-11", "days": days, "daily_max": dm, "summary": sm}
    x["interchange"] = {"ok": True, "ym": "2026-11", "events": []}
    h = b.render(x, "ja", "2026-11-24", "2026-11", allf)[0]
    assert "融通の指示の記録はありません" in h
    # 形のこわれた入力でも落ちない
    for bad in ({"ok": True, "ym": "2026-11", "days": days, "daily_max": None}, {"ok": True}, "x", 3):
        x["imbalance"] = bad
        x["interchange"] = bad
        b.render(x, "ja", "2026-11-24", "2026-11", allf)
        b.render(x, "en", "2026-11-24", "2026-11", allf)


if __name__ == "__main__":
    main()
    six_check()
