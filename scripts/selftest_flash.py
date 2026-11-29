#!/usr/bin/env python3
"""build_flash.py（市場ノートの速報の頁）の自己試験。合成の数字と空の図だけで焼く（本物の数字・リポジトリの頁・ネットは読まない）。
    python3 scripts/selftest_flash.py
見る事（2026-11-24 中島「グラフにしてくれないと読まない。先週じゃなくて、当月の動きを１日から全部出して。月報と同じく、需給調整が先頭だよね。」）:
  節の並びが 今月の動き → ①需給調整市場（図6枚・表）→ ②卸電気（図5枚・表）→ 日ごとの表 → データの時点／図が11枚で図1〜図11の順／
  先週の節が無い／日ごとの表が1日から全部ある／月の初め・前月なし・一次オフラインなしでも落ちない／図や日ごとの数字の無い入力は焼かない。"""
from __future__ import annotations  # launchd の python3 は 3.9

import copy
import datetime
import json
import os
import re
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_flash as b  # noqa: E402

CODES = [("1-0", "一次調整力"), ("1-1", "一次調整力（オフライン枠）"), ("2-1", "二次調整力①"), ("2-2", "二次調整力②"),
         ("3-1", "三次調整力①"), ("3-2", "三次調整力②"), ("4-0", "複合商品")]
ORDER = ["moves", "e1", "e2", "e3", "e4", "e5", "e6", "eprx", "j1", "j2", "j3", "j4", "j5", "jepx", "daily", "asof"]
ORDER_O = ORDER[:1] + ["outlook", "drivers", "accuracy"] + ORDER[1:]     # 見通しがある日（「今月の動き3つ」のすぐ後に節A〜C）
ORDER_L = ORDER[:1] + ["outlook", "outlook-long", "outlook-area", "schedule", "drivers", "accuracy", "accuracy-long"] + ORDER[1:]   # 長い先もある日
FIGS_L = ["o1", "l1", "l2", "o2", "o3", "o4"]                          # 長い先もある日の見通しの図の並び（頁の順）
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
                              "price": {"mid": lv, "lo80": lv * 0.8, "hi80": lv * 1.2, "lo50": lv * 0.9, "hi50": lv * 1.1, "base": lv},
                              "req": {"mid": 1010.0 + i * 100, "lo80": 900.0, "hi80": 1100.0, "basis": "table"}} for h in range(1, 8)],
                    "method": {"price": "level7", "base": "level7", "base_ja": "直近7日の平均", "adj": ["cal_off"] if c == "3-2" else [], "why": "…",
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


def check_page(html, lang, d, order=None, ofigs=()):
    order = order or ORDER
    ids = re.findall(r'<section class="md" id="([^"]+)">', html)
    assert ids == order, ids
    labels = re.findall(r'<div class="section-label">(\d\d)</div>', html)
    assert labels == ["%02d" % i for i in range(1, len(order) + 1)], labels
    caps = re.findall(r"<figcaption>(.*?)</figcaption>", html)
    nf = 11 + len(ofigs)
    assert len(caps) == nf and html.count('<figure class="rp-fig">') == nf, len(caps)
    for i, c in enumerate(caps, 1):
        assert c.startswith(("図%d　" if lang == "ja" else "Figure %d  ") % i), c[:20]
    srcs = re.findall(r'<img src="([^"?]+)\?v=\d+" width="200" height="100"', html)
    assert srcs == ["%s/%s.svg" % (b.PATH if lang == "ja" else b.PATH_EN, n) for n in list(ofigs) + list(b.FIG_NAMES)], srcs
    for bad in ("先週の動き", "Last week (", "週ごとの数字", "By week"):
        assert bad not in html, bad
    hero = html.split('class="fl-asof"')[1].split("</div></section>")[0]
    assert hero.index("EPRX") < hero.index("JEPX"), "データの時点は需給調整市場が先"
    daily = html.split('id="daily"')[1].split("</section>")[0]
    n_rows = daily.count("<tr>") - 1
    want = len(set(x["date"] for x in d["eprx"]["daily"]) | set(x["date"] for x in d["jepx"]["daily"] if x["date"] >= d["jepx"]["mtd"]["from"]))
    assert n_rows == want, (n_rows, want)
    first = re.search(r'<tbody><tr><th scope="row">(.*?)</th>', daily).group(1)
    a = datetime.date.fromisoformat(min(d["eprx"]["mtd"]["from"], d["jepx"]["mtd"]["from"]))
    assert first.startswith("%d月1日" % a.month if lang == "ja" else "%s 1 " % b.MONTHS_EN[a.month - 1][:3]), first


def main():
    # 1) ふつうの月の途中
    d = make()
    for lang in ("ja", "en"):
        html, moves, w, core = b.render(d, lang, "2026-11-24", "2026-11", figs())
        check_page(html, lang, d)
        assert len(moves) == 3 and ("需給調整市場" in moves[0] if lang == "ja" else "EPRX" in moves[0]), moves
        assert w is None and not b.safety([core]), b.safety([core])
    ja = b.render(d, "ja", "2026-11-24", "2026-11", figs())[0]
    assert "<h2 class=\"md-h\">今月の動き3つ（2026年11月）</h2>" in ja
    # 一次の2つの商品の呼び名（2026-11-29）: 1-0＝一次調整力（オフライン枠の分を含む全体）・1-1＝一次調整力（オフライン枠）＝内数。商品の名前に「オンライン」を使わない
    en = b.render(d, "en", "2026-11-24", "2026-11", figs())[0]
    for bad in ("一次調整力（オンライン）", "一次調整力（オフライン）", "左がオンライン", "一次オンライン"):
        assert bad not in ja, bad
    for bad in ("(online)", "(offline)", "Online is on the left", "online and offline"):
        assert bad not in en, bad
    assert "一次調整力（オフライン枠の分を含む全体）の応札倍率は" in ja and b.PRIMARY_NOTE["ja"] in ja and "一次調整力（オフライン枠）" in ja
    assert "including the offline category" in en and "Primary reserve (offline category)" in en
    assert "応札倍率が100%以上の日は23日のうち" in ja and "11月1日〜24日（24日分）のうち" in ja
    # 題・説明・マーケットの入口の新しい版は、切り替えの日（HEAD_V2_FROM）から・日本語だけ。前の日までは今の版のまま（同じ頁を14日以内に2度変えない）
    old_t = "<title>市場ノート 速報｜需給調整市場・卸電気を毎日更新｜サイエンスエックス</title>"
    ar = [("東京", "catalog/area/tokyo"), ("九州", "catalog/area/kyushu")]
    assert old_t in ja and "catalog/stage/market" not in ja and "catalog/area/" not in ja
    assert old_t in b.render(d, "ja", "2026-12-08", "2026-11", figs(), ar, 5)[0], "切り替えの日の前"
    v2 = b.render(d, "ja", b.HEAD_V2_FROM, "2026-11", figs(), ar, 5)[0]
    check_page(v2, "ja", d)
    assert "<title>需給調整市場の価格推移と取引実績" in v2 and old_t not in v2 and '<h1>蓄電所の市場ノート 速報</h1>' in v2
    assert v2.count(b.MARKET + "/catalog/stage/market") == 1 and v2.count(b.MARKET + "/catalog/area/") == 2
    assert v2.index("catalog/stage/market") < v2.index('id="j1"') < v2.index("catalog/area/tokyo") < v2.index('id="daily"'), "入口は話題の表の下"
    v2n = b.render(d, "ja", b.HEAD_V2_FROM, "2026-11", figs(), [], 0)[0]
    assert "catalog/stage/market" not in v2n and "catalog/area/" not in v2n, "案件が無ければ入口の行を出さない"
    en2 = b.render(d, "en", b.HEAD_V2_FROM, "2026-11", figs(), ar, 5)[0]
    assert "<title>Daily Flash: Japan EPRX and JEPX figures | ScienceX</title>" in en2 and "catalog/stage" not in en2, "英語は今のまま"
    assert '"isBasedOn"' in ja and '"variableMeasured"' in ja and '"keywords"' in ja, "Dataset の欄"
    assert not b.safety([v2.split("<footer")[0].split("</head>")[1]]), "新しい版に公開してはいけない語が無い"
    # 月の初め: 見出しと導入が2つの市場の月を分けて言う／1日分では「◯日のうち」と言わない／前月の値が欠けたら前月の句を出さない
    dd = make(e_month="2026-11", e_days=30, j_month="2026-12", j_days=1)
    t = b.render(dd, "ja", "2026-12-01", "", figs())[0]
    assert "今月の動き3つ（需給調整市場は2026年11月・卸電気は2026年12月）" in t and "月の変わり目のため" in t and "（1日分）のうち" not in t, "月の初め"
    dd = make()
    dd["eprx"]["prev"]["rows"][0]["price"] = None
    dd["jepx"]["prev"]["areas"]["九州"]["s4"] = None
    t = b.render(dd, "ja", "2026-11-24", "", figs())[0].split('id="eprx"')[0]
    assert "—" not in t.split('id="moves"')[1].split('id="kpi"')[0] and "前月の全日は" not in t.split('id="e1"')[1].split("<figure")[0], "前月の値が欠けた時"
    # 2) 月の初め（卸電気は新しい月の1日だけ・需給調整市場の「今月」は前の月）／前月なし／一次オフラインなし／今月が1日だけ
    for kw in ({"e_month": "2026-11", "e_days": 30, "j_month": "2026-12", "j_days": 1}, {"prev": False}, {"offline": False},
               {"e_days": 1, "j_days": 1}, {"e_month": "2027-01", "e_days": 5, "j_month": "2027-01", "j_days": 6}):
        dd = make(**kw)
        for lang in ("ja", "en"):
            html = b.render(dd, lang, "2026-11-24", "", figs())[0]
            check_page(html, lang, dd)
            assert "None" not in html.split("<body")[1] and "nan" not in html.split("<body")[1].lower().replace("finance", ""), kw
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
        # 図のファイル: 1枚でも無ければ空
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
    outlook_tests(d)
    long_tests(d)
    print("ok")


def outlook_tests(d):
    """見通しの節（2026-11-29 中島「過去の関連するデータをもとに将来の予測データも含めて提供したら」）。無い日は今までどおり（上の試験）、ある日は節A〜C と図4枚。"""
    body = lambda h: h.split("<body")[1]  # noqa: E731
    kroot = tempfile.mkdtemp()                         # ナレッジの頁がある場合（リンクを出す）。無い場合は下で試す
    for pg in ("", "-daily", "-quantity", "-bids"):
        for pre in ("", "en/"):
            os.makedirs(os.path.join(kroot, pre or "."), exist_ok=True)
            open(os.path.join(kroot, pre + "column-balancing-stats%s.html" % pg), "w").close()
    b.KN_ROOT = kroot
    x = with_outlook(d)
    for lang in ("ja", "en"):
        html, _, _, core = b.render(x, lang, "2026-11-24", "2026-11", figs(b.OFIG_NAMES))
        check_page(html, lang, x, ORDER_O, b.OFIG_NAMES)
        assert "None" not in body(html) and "nan" not in body(html).lower().replace("finance", ""), lang
        assert not b.safety([core]) and not b.safety([core], b.brp.FORBIDDEN_EN if lang == "en" else None), b.safety([core])
        assert (b.DISCLAIM if lang == "ja" else b.esc(b.DISCLAIM_EN)) in html, "断りの文"
        assert ("/research/flash/" if lang == "ja" else "/en/research/flash/") + b.OUTLOOK_CSV in html, "見通しの CSV"
        assert "売主" not in html, "禁止語に当たる予定の行は出さない"
        a = html.split('id="outlook"')[1].split("</section>")[0]
        assert a.count("<tr>") == 1 + 7 + 1 + 7, "商品ごとの表（7行）とエリアの表（7行）"
        assert ("/column-balancing-stats" if lang == "ja" else "/en/column-balancing-stats") in a, "ナレッジへのリンク"
        c = html.split('id="accuracy"')[1].split("</section>")[0]
        assert ("英語の名前がまだ無い材料" not in c) and ("最高気温（全国）" in c if lang == "ja" else "Maximum temperature (national)" in c), "試して効かなかった材料"
        assert html.index('id="moves"') < html.index('id="outlook"') < html.index('id="drivers"') < html.index('id="accuracy"') < html.index('id="e1"')
        assert ('見通し: ' if lang == "ja" else "Outlook: calculated") in html.split('class="fl-asof"')[1].split("</div></section>")[0], "データの時点に見通しの材料の時点"
    ja = b.render(x, "ja", "2026-11-24", "2026-11", figs(b.OFIG_NAMES))[0]
    assert "売主の都合" not in ja, "禁止語に当たる予定の行は出さない"
    assert "#bidders" in ja and "#sellers" not in ja and "/en/column-balancing-stats-bids#bidders" in b.render(x, "en", "2026-11-24", "2026-11", figs(b.OFIG_NAMES))[0]
    assert "このすぐ下に、これから7日間の見通し" in ja.split('class="hero"')[1].split("</section>")[0], "頭の文"
    assert "このすぐ下に" not in b.render(d, "ja", "2026-11-24", "2026-11", figs())[0]
    assert "席がいっぱいだったコマの割合" in ja and "押されがち" not in ja and "約3分の1" not in ja and "約6割小さく" in ja
    assert ja.count('class="fl-obox"') == 4 and "横にスクロールできます" in ja, "見通しの図だけ横にずらせる"
    assert "やり直して" not in ja.split('id="accuracy"')[1].split("</section>")[0]
    # ナレッジの頁が無い間はリンクを出さない（日本語と英語は別々に見る）
    os.remove(os.path.join(kroot, "en", "column-balancing-stats-bids.html"))
    en_ = b.render(x, "en", "2026-11-24", "2026-11", figs(b.OFIG_NAMES))[0]
    assert "column-balancing-stats-bids" not in en_ and "/en/column-balancing-stats-daily#persist" in en_ and "column-balancing-stats-bids#bidders" in b.render(x, "ja", "2026-11-24", "2026-11", figs(b.OFIG_NAMES))[0]
    b.KN_ROOT = os.path.join(kroot, "none")
    for lang in ("ja", "en"):
        h = b.render(x, lang, "2026-11-24", "2026-11", figs(b.OFIG_NAMES))[0]
        assert "column-balancing-stats" not in h and "ナレッジ" not in h.split('id="outlook"')[1].split('id="e1"')[0] and "(knowledge)" not in h, lang
        check_page(h, lang, x, ORDER_O, b.OFIG_NAMES)
    b.KN_ROOT = kroot
    # 見通しの計算が足す鍵: skill.kind＝replay・method.band_note・tested[].label_en
    y = copy.deepcopy(x)
    for c in y["outlook"]["daily"]:
        y["outlook"]["daily"][c]["skill"]["kind"] = "replay"
    y["outlook"]["daily"]["3-2"]["method"]["band_note"] = "跳ねる日が多く、幅に入らない日が多い"
    y["outlook"]["tested"][-1]["label_en"] = "A factor named by the outlook"
    for lang in ("ja", "en"):
        h = b.render(y, lang, "2026-11-24", "2026-11", figs(b.OFIG_NAMES))[0]
        c = h.split('id="accuracy"')[1].split("</section>")[0]
        assert ("やり直して" if lang == "ja" else "also redone") in c, "式の選びもその日の物"
        a_ = h.split('id="outlook"')[1].split("</section>")[0]
        assert ("跳ねる日が多く" if lang == "ja" else "less reliable") in a_, "幅の注"
        assert ("英語の名前がまだ無い材料" if lang == "ja" else "A factor named by the outlook") in c, "label_en があれば出す"
    assert "#outlook" not in b.render(d, "ja", "2026-11-24", "2026-11", figs())[0], "見通しの無い頁は今のまま（CSS も足さない）"
    # 図が欠けた・材料が古い日: 図の段・材料の段を出さず、1文だけ
    x2 = with_outlook(d, weather=False, outages=False)
    for lang in ("ja", "en"):
        html = b.render(x2, lang, "2026-11-24", "2026-11", figs(["o1", "o4"]))[0]
        check_page(html, lang, x2, ORDER_O, ["o1", "o4"])
        dr = html.split('id="drivers"')[1].split("</section>")[0]
        assert dr.count("取得できなかったため" if lang == "ja" else "could not be fetched") == 2, "天気と停止の段は1文だけ"
    # 今日の物でない・ok でない見通しは出さない（頁は今のまま）
    for bad in ({"made_on": "2026-11-23"}, {"ok": False}):
        y = with_outlook(d)
        y["outlook"].update(bad)
        for lang in ("ja", "en"):
            html = b.render(y, lang, "2026-11-24", "2026-11", figs(b.OFIG_NAMES))[0]
            check_page(html, lang, y)
    # 頁の日付が前のままの日（数字が同じ）でも、数字を作った日の見通しは出す
    z = dict(with_outlook(d), made_on="2026-11-23", _made_on="2026-11-24")
    check_page(b.render(z, "ja", "2026-11-23", "2026-11", figs(b.OFIG_NAMES))[0], "ja", z, ORDER_O, b.OFIG_NAMES)
    # CSV
    csv = b.outlook_csv(x, "ja").decode("utf-8")
    assert csv.count("\r\n") == 1 + 7 * 7 + 1 and ",一次調整力," in csv and ",一次調整力（オフライン枠）," in csv and "None" not in csv
    old = make_outlook(x["made_on"])                    # 前の日の outlook.json の古い呼び名（names）が来ても、CSV は新しい呼び名
    old["names"] = dict(old["names"], **{"1-0": "一次調整力（オンライン）", "1-1": "一次調整力（オフライン）"})
    assert "（オンライン）" not in b.outlook_csv(dict(x, outlook=old), "ja").decode("utf-8")
    assert b.outlook_csv(d, "en").decode("utf-8").count("\r\n") == 2, "見通しの無い日は見出しと注だけ"
    # 入力の検査: schema 2 を読む・見通しが古ければ外して焼く・見通しの図は両方の言葉がそろった物だけ
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "latest.json")
        json.dump(x, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        got, why = b.load(p)
        assert got and b.outlook_of(got), why
        y = copy.deepcopy(x)
        y["outlook"]["made_on"] = "2026-11-01"
        json.dump(y, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        got, why = b.load(p)
        assert got and got["outlook"] is None, why
        for lang in ("ja", "en"):
            os.makedirs(os.path.join(t, "figs", lang))
            for n in list(b.FIG_NAMES) + list(b.OFIG_NAMES):
                if not (lang == "en" and n == "o2"):
                    open(os.path.join(t, "figs", lang, n + ".svg"), "wb").write(SVG)
        json.dump(x["figs"]["for"], open(os.path.join(t, "figs", "made_for.json"), "w"))
        got, why = b.load_figs(x, os.path.join(t, "figs"))
        assert len(got) == 22 + 6 and ("ja", "o2") not in got and not why, (len(got), why)
        got, why = b.load_figs(d, os.path.join(t, "figs"))
        assert len(got) == 22, "見通しの無い日は今までの22枚だけ"
    shutil.rmtree(kroot, ignore_errors=True)
    b.KN_ROOT = b.ROOT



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


def long_tests(d):
    """長い先・エリアごと（2026-11-29 中島「エリアごと、商品ごとにもっと長く出せるよね」）。無い日は今のまま（上の試験）、ある日は4節と図2枚。"""
    body = lambda h: h.split("<body")[1]  # noqa: E731
    x = with_outlook(d)
    x["outlook"]["long"] = make_long(x["made_on"])
    x["figs"]["outlook"] = list(b.OFIG_NAMES) + list(b.LFIG_NAMES)
    allf = figs(list(b.OFIG_NAMES) + list(b.LFIG_NAMES))
    for lang in ("ja", "en"):
        html, _, _, core = b.render(x, lang, "2026-11-24", "2026-11", allf)
        check_page(html, lang, x, ORDER_L, FIGS_L)
        assert "None" not in body(html) and "nan" not in body(html).lower().replace("finance", "") and "\x00" not in html, lang
        assert not b.safety([core]) and not b.safety([core], b.brp.FORBIDDEN_EN if lang == "en" else None), lang
        a = html.split('id="outlook-long"')[1].split("</section>")[0]
        assert a.count("※") >= 6 * 7, "目安の印"
        assert (b.DISCLAIM if lang == "ja" else b.esc(b.DISCLAIM_EN)) in a
        ar = html.split('id="outlook-area"')[1].split("</section>")[0]
        assert ar.count("<details") == 7 and ar.count("<details class=\"fl-det\" open>") == 2 and "—" in ar, "折りたたみと欠け"
        row = re.search(r"<tr><th scope=\"row\">%s</th>(.*?)</tr>" % re.escape(b.AREA_EN["東京"] if lang == "en" else "東京"), ar).group(1)
        marks = [("※" in td) for td in re.findall(r"<td>(.*?)</td>", row)]
        assert marks == [False, False, True, True, True, True, True], marks     # 幅が目安の長さ（9エリアまとめの band_is・月は全部）に※
        c = html.split('id="accuracy-long"')[1].split("</section>")[0]
        assert ("まだ3つ・2つしか無く" if lang == "ja" else "only 3 and 2 non-overlapping") in c and "0.00" not in c, "月の数が足りない所"
        assert ("73%" in c) and ("62%" in c), "外れの出どころ"
        sc = html.split('id="schedule"')[1].split("</section>")[0]
        assert sc.count("<tr>") == 3 + 3, "表の月替わりの2行は1行に・禁止語の行は出さない・種類ごとの表"
        assert "売主" not in html and "（scheduled）" not in html and "下の一覧" not in html
        dr = html.split('id="drivers"')[1].split("</section>")[0]
        assert 'href="#schedule"' in dr, "#drivers の予定は #schedule へ"
        for n in (b.LONG_CSV, b.NEED_CSV):
            assert n in html
    # 今日の物でない long は出さない（見通しの頁は今のまま）
    y = copy.deepcopy(x)
    y["outlook"]["long"]["made_on"] = "2026-11-23"
    h = b.render(y, "ja", "2026-11-24", "2026-11", allf)[0]
    check_page(h, "ja", y, ORDER_O, b.OFIG_NAMES)
    assert "outlook-long" not in h and "#outlook-long" not in h
    # 節が1つ落ちても他は出る（壊れた材料）
    z = copy.deepcopy(x)
    z["outlook"]["long"]["skill"] = None
    h = b.render(z, "ja", "2026-11-24", "2026-11", allf)[0]
    assert 'id="accuracy-long"' not in h and 'id="outlook-long"' in h and 'id="outlook-area"' in h
    z["outlook"]["long"]["area"] = "壊れた形"                                  # 例外で落ちる節は、その節だけ出さない
    h = b.render(z, "en", "2026-11-24", "2026-11", allf)[0]
    assert 'id="outlook-area"' not in h and 'id="outlook-long"' in h and 'id="schedule"' in h
    # CSV
    lc = b.long_csv(x, "ja", "long").decode("utf-8").split("\r\n")
    assert lc[0].startswith('\ufeff"出典:') and len(lc) == 2 + 7 * (8 + 4 + 9 * (7 + 8 + 4)) + 1, len(lc)
    assert b.long_csv(x, "en", "acc").decode("utf-8").count("\r\n") == 2 + 7 * 2 * 12
    assert b.long_csv(x, "ja", "need").decode("utf-8").count("\r\n") == 2 + 2
    assert b.long_csv(d, "ja", "long").decode("utf-8").count("\r\n") == 2 + 1, "無い日は出どころと見出しと注だけ"


if __name__ == "__main__":
    main()
