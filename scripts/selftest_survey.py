#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""毎月の定点「蓄電所マーケット調べ」（scripts/build_survey.py）の検査（2026-12-06 新設）。

見ること:
  1. 数え方（ネット無し・作り物のカードとリクエスト）: 条件を足すごとの数・「両方」の渡し方・段の表示なし・見込みなし・運転中・
     期限の月の比べ・小さい管区のまとめ・中央値と区切り・知らない言葉で止まること。
  2. 控え（scripts/data/survey/<号>.json）に、案件の番号・名前・市区町村・価格の欄が入っていないこと、数のつじつま（足して母数になる）。
  3. 頁と CSV が控えから焼いた物と同じこと（--check と同じ）と、頁に結論の数が出ていること、頁に出してはいけない字が無いこと。
  5. 年のまとめ（scripts/build_survey_annual.py・控え <YYYY>-annual.json）: 数え方（小さい区分を出さない・終わりの小さい半期をまとめる・管区の決まった順）、
     控えに番号・名前・価格の欄が無いこと、数のつじつま、頁に出してはいけない字が無いこと、【調査の概要】・CSV・出所の印・sitemap。
  4. --live の時だけ: 公開の口から今数え直した数が、いちばん新しい号の控えと合うか（号を出した日にだけ意味がある。日がたてば合わなくて当たり前）。
使い方: python3 scripts/selftest_survey.py [--live]   （合わなければ 1）
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_survey as S  # noqa: E402
import build_survey_annual as A  # noqa: E402

bad = []


def ok(cond, msg):
    if not cond:
        bad.append(msg)


def card(area, volt, sale, level, op=None, **kw):
    c = {"id": "ZZ-0001", "name": "X蓄電所", "muni": "Y町", "area": area, "voltage": volt, "saleType": sale, "gs": {"level": level}}
    if op:
        c["op"] = op
    c.update(kw)
    return c


def need(**rows):
    return {"id": "W-999", "rows": [{"k": k, "value": v, "must": "must"} for k, v in rows.items()], "profile": {"type": "Z社"}}


def rules():
    # 東京の高圧12件（完成渡し8・権利渡し3・両方1）と、九州の特別高圧2件、四国の高圧1件（小さい管区）
    cards = (
        [card("東京", "高圧", "完成渡し", 5, {"cod": "2027-03-10"}) for _ in range(3)]      # 支払済・近い
        + [card("東京", "高圧", "完成渡し", 7, {"running": True, "ym": "2026-05"})]         # 運転中
        + [card("東京", "高圧", "完成渡し", 5, {"cod": "2028-01"})]                         # 支払済・遠い
        + [card("東京", "高圧", "完成渡し", 4, {"cod": "2027-12"})]                         # 本回答まで・期限の月ちょうど
        + [card("東京", "高圧", "完成渡し", -1, {"cod": "2027-01-05"})]                     # 段の表示なし
        + [card("東京", "高圧", "完成渡し", 5)]                                             # 支払済・見込みなし
        + [card("東京", "高圧", "権利渡し", 0, {"cod": "2029-06"}) for _ in range(3)]
        + [card("東京", "高圧", "両方", 5, {"cod": "2026-10-01"})]                          # 両方・支払済・見込みが過去
        + [card("九州", "特別高圧", "権利渡し", 2) for _ in range(2)]
        + [card("四国", "高圧", "完成渡し", 6, {"cod": "2027-02"})]
    )
    n1 = need(grid_area="東京・中部", voltage="高圧", sale_type="完成渡し", grid_stage="工事負担金支払済（またはその先）", cod="2027年12月まで")
    ok(S.need_steps(n1, cards) == [15, 12, 12, 9, 7, 5], f"条件を足すごとの数が違う: {S.need_steps(n1, cards)}")
    n2 = need(voltage="高圧・特別高圧", sale_type="権利渡し")           # エリア・段・期限を書いていない＝絞らない
    ok(S.need_steps(n2, cards) == [15, 15, 15, 6, 6, 6], f"書いていない条件で絞っている: {S.need_steps(n2, cards)}")
    n3 = need(grid_area="東京", cod="2027年12月まで", grid_stage="本回答あり（またはその先）")
    ok(S.need_steps(n3, cards) == [15, 12, 12, 12, 8, 6], f"段と期限の数が違う: {S.need_steps(n3, cards)}")
    n4 = need(grid_stage="需給調整参加済み")
    ok(S.need_steps(n4, cards)[-1] == 1, "「需給調整参加済み」の段の数が違う")
    d = S.count(cards, [n1, n2, n3, n4], "2026-12-06", "2026-12-05T23:45:10.998Z")
    txt = S.issue_text(d)
    ok(not re.search(r"ZZ-0001|W-999|X蓄電所|Y町|Z社", txt), "控えに案件の番号・名前・市区町村・買主の属性が入っている")
    f = {s["key"]: s for s in d["funnel"]["steps"]}
    ok(f["cod"]["median"] == 5.5 and f["cod"]["min"] == 1 and f["cod"]["max"] == 6, f"中央値・最小・最大が違う: {f['cod']}")
    ok(d["funnel"]["buckets"] == {"lt5": 1, "5to9": 3, "10to49": 0, "ge50": 0} and d["funnel"]["lt10"] == 4, f"区切りの数が違う: {d['funnel']['buckets']}")
    sa = {r["area"]: r for r in d["stageByArea"]["rows"]}
    ok(list(sa) == ["東京", S.OTHER], f"小さい管区が「{S.OTHER}」にまとまらない: {list(sa)}")
    ok(sa["東京"] == {"area": "東京", "n": 12, "paid": 7, "before": 4, "none": 1}, f"東京の段の数が違う: {sa['東京']}")
    ok(sa[S.OTHER]["n"] == 3 and "四国" not in txt and "九州" not in txt, "まとめた管区の名前か数が控えに残っている")
    hv = d["hvCompleted"]
    ok(hv["codLimit"] == "2027-12", f"運転開始が近いの線が違う: {hv['codLimit']}")
    ok(hv["all"] == {"n": 9, "paid": 7, "soon": 7, "both": 5}, f"高圧の完成渡しの数が違う（「両方」は入れない）: {hv['all']}")
    ok(hv.get("excludesBoth") is True, "新しく数える号は「両方」を外した印 excludesBoth を持つ")
    ok(hv["bothRunning"] == 1 and hv["bothPastDue"] == 0, "運転中・見込みが過去の数が違う（見込みが過去の「両方」の1件は入らない）")
    for a in (sa["東京"], d["stageByArea"]["all"]):
        ok(a["paid"] + a["before"] + a["none"] == a["n"], "段の3つを足しても母数にならない")
    ok(S.ym_add("2026-12", 12) == "2027-12" and S.ym_add("2027-01", 12) == "2028-01" and S.ym_add("2026-11", 2) == "2027-01", "月の足し算が違う")
    for v, fn in (("知らない段", S.need_stage_level), ("来年まで", S.need_cod_limit)):
        try:
            fn(v)
            ok(False, f"知らない言葉で止まらない: {v}")
        except ValueError:
            pass
    # 頁: 作り物の号でも焼けること・まとめた管区の名前が頁に出ないこと・出所の印の形
    for lang in ("ja", "en"):
        html = S.render_issue(d, lang)
        ok("四国" not in html and "Shikoku" not in html, f"まとめた管区の名前が頁に出ている（{lang}）")
        ok(re.search(r"\?src=site-survey-2026-12(-en)?\"", html) is not None, f"マーケットへの入口に出所の印が無い（{lang}）")
        ok(not re.search(r"ZZ-0001|X蓄電所|Y町", html), f"頁に案件の番号・名前・市区町村が出ている（{lang}）")
    # 売り案件がいちばん多い管区は号ごとに替わる: 九州が最多の号では、図3の文と案内のリンクも九州になる（東京の固定の字に戻さない）
    d2 = S.count(cards + [card("九州", "特別高圧", "権利渡し", 5) for _ in range(12)], [n1, n2, n3, n4], "2026-12-06", "2026-12-05T23:45:10.998Z")
    for lang, want in (("ja", ("売り案件がいちばん多い九州の管区では、14件のうち12件（86%）", "/catalog/area/kyushu?src=", "九州エリアの売り案件を見る")),
                       ("en", ("In the Kyushu grid area, which has the most listings, 12 of 14 (86%)", "/catalog/area/kyushu?src=", "See listings in the Kyushu grid area"))):
        html = S.render_issue(d2, lang)
        ok(all(w in html for w in want) and "/catalog/area/tokyo?src=" not in html, f"いちばん多い管区の文かリンクが、数と合わない（{lang}）")
    ok(re.match(r"^(site)-[a-z0-9][a-z0-9-]{0,40}(-en)?$", S.src_mark("2026-12", "en")) is not None, "出所の印がマーケットの来訪の表の形に合わない")


FORBID_KEYS = re.compile(r'"(id|name|muni|pref|img|price|priceText|viewersTotal|profile|posted|mw|capacityMwh)"')
FORBID_PAGE = re.compile(r"万円|億円|円/kW|利回り|IRR|成約|取扱高|HV-\d|SHV-\d|W-\d{3}")


def saved():
    issues = S.load_issues()
    ok(bool(issues), "号の控えが1つも無い")
    for d in issues:
        i = d["issue"]
        raw = open(S.issue_path(i), encoding="utf-8").read()
        ok(raw == S.issue_text(d), f"{i}: 控えの字の並びが決まった形でない")
        ok(not FORBID_KEYS.search(raw), f"{i}: 控えに、持たないと決めた欄がある")
        ok(d["asOf"][:7] == i, f"{i}: 号と時点の月が合わない")
        nl, nreq = d["listings"]["n"], d["requests"]["n"]
        sa, hv, fn = d["stageByArea"], d["hvCompleted"], d["funnel"]
        ok(sum(r["n"] for r in sa["rows"]) == nl == sa["all"]["n"], f"{i}: 管区ごとの件数を足しても売り案件の数にならない")
        for k in ("paid", "before", "none"):
            ok(sum(r[k] for r in sa["rows"]) == sa["all"][k], f"{i}: 管区ごとの {k} を足しても全国にならない")
        ok(sa["all"]["paid"] + sa["all"]["before"] + sa["all"]["none"] == nl, f"{i}: 段の3つを足しても売り案件の数にならない")
        ok(sa["all"]["paid"] + sa["all"]["before"] == d["listings"]["withStage"], f"{i}: 段の表示がある数が合わない")
        for k in ("n", "paid", "soon", "both"):
            ok(sum(r[k] for r in hv["rows"]) == hv["all"][k], f"{i}: 高圧の完成渡しの {k} を足しても全国にならない")
        ok(all(r["both"] <= min(r["paid"], r["soon"]) <= r["n"] for r in hv["rows"]), f"{i}: 高圧の完成渡しの数の大小がおかしい")
        ok(all(r["n"] >= S.MIN_AREA or r["area"] == S.OTHER for r in sa["rows"] + hv["rows"]), f"{i}: 件数の少ない管区がまとまっていない")
        ok(sum(fn["buckets"].values()) == nreq, f"{i}: 区切りごとのリクエストを足してもリクエストの数にならない")
        ok(fn["buckets"]["lt5"] + fn["buckets"]["5to9"] == fn["lt10"], f"{i}: 10件未満の数が区切りと合わない")
        st = fn["steps"]
        ok([s["key"] for s in st] == S.STEP_KEYS and st[0]["median"] == nl, f"{i}: 条件の並びか、最初の数が違う")
        ok(all(a["median"] >= b["median"] and a["max"] >= b["max"] for a, b in zip(st, st[1:])), f"{i}: 条件を足したのに数が増えている")
        ok(hv["codLimit"] == S.ym_add(i, S.SOON_MONTHS), f"{i}: 運転開始が近いの線が、時点の月の{S.SOON_MONTHS}か月先でない")
        # 頁に結論の数が出ている・出してはいけない字が無い
        for lang, pre in (("ja", ""), ("en", "en/")):
            p = os.path.join(ROOT, f"{pre}research/survey/{i}/index.html")
            ok(os.path.isfile(p), f"{i}: 頁が無い（{lang}）")
            if not os.path.isfile(p):
                continue
            html = open(p, encoding="utf-8").read()
            body = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", "", html[html.find("<body"):], flags=re.S)
            body = body[: body.find('<section class="cta"')]
            for v in (str(nl), S.n_(st[-1]["median"]), S.n_(st[1]["median"]), str(hv["all"]["both"]), str(hv["all"]["n"])):
                ok(v in body, f"{i}: 頁に結論の数 {v} が出ていない（{lang}）")
            ok(not FORBID_PAGE.search(body), f"{i}: 頁に出してはいけない字がある（{lang}）: {FORBID_PAGE.search(body).group(0) if FORBID_PAGE.search(body) else ''}")
            ok(S.csv_path(i, lang) in html, f"{i}: 頁から CSV への結びが無い（{lang}）")
            ok('"@type": "Dataset"' in html, f"{i}: Dataset の構造化データが無い（{lang}）")
        csv = open(os.path.join(ROOT, S.csv_path(i, "ja").lstrip("/")), encoding="utf-8-sig").read()
        ok(not FORBID_PAGE.search(csv), f"{i}: CSV に出してはいけない字がある")
    # 焼いた物が控えと同じ（--check と同じ見方）
    for name, text in S.outputs(issues).items():
        p = os.path.join(ROOT, name)
        cur = open(p, "rb").read() if os.path.exists(p) else None
        ok(cur == text.encode("utf-8"), f"焼き直すとずれる: {name}（python3 scripts/build_survey.py を流す）")
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    for d in issues:
        for u in (f"/research/survey/{d['issue']}", f"/en/research/survey/{d['issue']}"):
            ok(sm.count(f"<loc>{S.BASE}{u}</loc>") == 1, f"sitemap に {u} が1行でない")


# ---------------------------------------------------------------- 年のまとめ
def annual_rules():
    cards = ([card("東京", "高圧", "完成渡し", 5, {"cod": "2027-03"})] * 8 + [card("東京", "高圧", "権利渡し", 2)] * 3 + [card("東京", "特別高圧", "両方", 4, {"cod": "2028-06"})]
             + [card("九州", "特別高圧", "権利渡し", 0)] * 10 + [card("四国", "高圧", "完成渡し", -1)] * 2)
    needs = [need(grid_area="東京・関西", sale_type="権利渡し", cod="2028年3月まで")] * 3 + [need(grid_area="東京", sale_type="完成渡し・権利渡し")] * 3 + [need(voltage="高圧")]
    projects = ([{"id": "ZZ-0001", "area": "東京", "pref": "Y県", "voltage": "高圧", "scheme": "完成渡し", "leadMonths": m, "codYm": "2027-06", "live": False} for m in (4, 6, 8, 10, 30)]
                + [{"id": "ZZ-0002", "area": "九州", "voltage": "特別高圧", "scheme": "権利譲渡", "leadMonths": m, "codYm": "2028-11", "live": False} for m in (24, 28, 30, 36, 40, 44)]
                + [{"id": "ZZ-0003", "area": "四国", "voltage": "高圧", "scheme": "完成渡し", "leadMonths": 12, "codYm": "2029-05", "live": False}] * 2
                + [{"id": "ZZ-0004", "area": "中部", "voltage": "高圧", "scheme": "完成渡し", "leadMonths": None, "codYm": "2030-01", "live": False}]
                + [{"id": "ZZ-0005", "area": "中部", "voltage": "高圧", "scheme": "完成渡し", "codYm": "2026-01", "live": True}])
    weekly = "﻿週,途中の週,件数,合計出力（MW）,高圧,特別高圧\r\n2026-09-21,,10,,8,2\r\n2026-09-28,,12,,9,3\r\n2026-10-05,途中,13,,9,4\r\n"
    monthly = [{"month": "2026-04", "need": 500.0, "bid": 150.0, "per100": 30.0, "yen": 12.0, "issue": "2026-04"},
               {"month": "2026-11", "need": 500.0, "bid": 490.0, "per100": 98.0, "yen": 2.8, "issue": "2026-12"}]
    fd = {"today": "2026-12-12", "ez": {"t": {"pmon": "2026年11月"}, "e": {"1-1": {"tokyo": [1.13], "kansai": [6.84]}, "1-0": {"tokyo": [1.91]}}},
          "sched": {"all": {"items": [{"d": "2026-12-29", "k": "holiday", "t": "年末年始", "u": ""}, {"d": "2027-01-01", "k": "need", "t": "必要量が替わる", "w": "", "u": "https://example.org/a"},
                                      {"d": "2027-01-11", "k": "holiday", "t": "成人の日", "u": ""}]}}}
    d = A.collect(2026, "2026-12-12", cards, needs, projects, weekly, monthly, fd, "2026-12-11T23:45:10.998Z")
    txt = S.issue_text(d)
    ok(not re.search(r"ZZ-000\d|X蓄電所|Y町|Y県|Z社", txt), "年のまとめ: 控えに案件の番号・名前・市区町村が入っている")
    mix = {r["area"]: r for r in d["mix"]["rows"]}
    ok(list(mix) == ["東京", "九州", S.OTHER], f"年のまとめ: 管区が決まった順でないか、小さい管区がまとまっていない: {list(mix)}")
    ok(mix["東京"] == {"area": "東京", "n": 12, "hvDone": 8, "hvRight": 3, "ehv": 1, "other": 0}, f"年のまとめ: 東京の内訳が違う: {mix['東京']}")
    ok(all(r["hvDone"] + r["hvRight"] + r["ehv"] + r["other"] == r["n"] for r in d["mix"]["rows"] + [d["mix"]["all"]]), "年のまとめ: 内訳を足しても母数にならない")
    L = d["lead"]
    ok([r["k"] for r in L["byArea"]] == ["東京", "九州"] and L["n"] == 13, f"年のまとめ: 月数の区分（{A.MIN_LEAD}件未満は出さない・管区の順）が違う: {L['byArea']}")
    ok(L["byArea"][0]["median"] == 8 and L["byArea"][1]["median"] == 33, f"年のまとめ: 月数の中央値が違う: {L['byArea']}")
    ok([r["k"] for r in L["byScheme"]] == ["完成渡し", "権利渡し"], "年のまとめ: 渡し方の言葉（権利譲渡 → 権利渡し）が違う")
    cod = d["cod"]
    ok([r["half"] for r in cod["rows"]] == ["2027年度上期", "2028年度下期", "2029年度以降"] and cod["rows"][-1]["n"] == 3 and cod["n"] == 14 and cod["live"] == 1,
       f"年のまとめ: 運転開始の半期（終わりの小さい半期をまとめる）が違う: {cod}")
    g = d["gap"]
    ok(g["area"] == [{"area": "東京", "req": 6, "list": 12}, {"area": S.OTHER, "req": 3, "list": 12}], f"年のまとめ: 管区のずれが違う: {g['area']}")
    ok({r["k"]: (r["req"], r["list"]) for r in g["sale"]} == {"完成渡し": (3, 11), "権利渡し": (6, 14)}, f"年のまとめ: 渡し方のずれが違う（「両方」はどちらにも合う）: {g['sale']}")
    ok(g["cod"] == [{"limit": "2028-03", "req": 3, "list": 8}], f"年のまとめ: 期限のずれが違う: {g['cod']}")
    ok(g["voltage"] == [] and g["voltSet"] == 1 and g["stage"] == [] and g["stageSet"] == 0, f"年のまとめ: リクエストの少ない電圧・段が出ている: {g['voltage']} {g['stage']}")
    g2 = A.gap_stats(cards, [need(voltage="高圧・特別高圧", grid_stage="本回答あり（またはその先）")] * 3 + [need(voltage="高圧", grid_stage="工事負担金支払済")] * 2)
    ok(g2["voltage"] == [{"k": "高圧", "req": 5, "list": 13}, {"k": "特別高圧", "req": 3, "list": 11}], f"年のまとめ: 電圧のずれが違う: {g2['voltage']}")
    ok(g2["stage"] == [{"k": "本回答あり", "req": 3, "list": 9}] and g2["stageSet"] == 5, f"年のまとめ: 手続きの段のずれが違う（少ない選択肢は出さない・段の表示なしは合わない）: {g2['stage']}")
    ok([w["week"] for w in d["weekly"]] == ["2026-09-21", "2026-09-28"], "年のまとめ: 途中の週が外れていない")
    ba = d["frame"]["byArea"]
    ok(ba["month"] == "2026-11" and [r["area"] for r in ba["rows"]] == S.AREA_ORDER and ba["rows"][2] == {"area": "東京", "frame": 1.13, "primary": 1.91}, "年のまとめ: 管区ごとの値段の並びか値が違う")
    ok([x["d"] for x in d["schedule"]] == ["2027-01-01"], f"年のまとめ: 予定（次の年の制度の日付だけ・祝日は外す）が違う: {d['schedule']}")
    for lang in ("ja", "en"):
        html = A.render_annual(d, lang)
        ok(not re.search(r"ZZ-000\d|X蓄電所|Y町|Y県", html), f"年のまとめ: 頁に案件の番号・名前・市区町村が出ている（{lang}）")
        ok(re.search(r"\?src=site-survey-2026-annual(-en)?\"", html) is not None, f"年のまとめ: マーケットへの入口に出所の印が無い（{lang}）")
        ok(not FORBID_PAGE.search(re.sub(r"<script\b.*?</script>|<style\b.*?</style>", "", html, flags=re.S).split('<section class="cta"')[0]), f"年のまとめ: 作り物の頁に出してはいけない字（{lang}）")
    ok(not FORBID_PAGE.search(A.annual_csv(d, "ja")), "年のまとめ: 作り物の CSV に出してはいけない字")
    # 月数を数えた範囲: 「月数のある案件」と書かない（払い終えた・つながっている・予定がずっと先の案件は、月数が在っても数えていない）。訳ごとの件数は、その日の控えが在る号だけ
    ds = A.collect(2026, "2026-12-12", cards, needs, projects, weekly, monthly, fd, "", {"withMonths": 14, "none": 1, "excluded": {"paid": 0, "live": 1, "later": 0}})
    base = d["lead"]["base"]
    ok("summary" not in d["lead"] and ds["lead"]["summary"]["none"] == 1, "年のまとめ: 月数の控えの持ち方が違う")
    for lang, no, yes in (("ja", "月数のある", f"全{base}件のうち残りの{base - 13}件は"), ("en", "with a figure", f"The other {base - 13} of the {base} projects are not counted")):
        h, hs = A.render_annual(d, lang), A.render_annual(ds, lang)
        ok(no not in h and h.count(yes) == 2 and hs.count(yes) == 2, f"年のまとめ: 月数を数えなかった案件の書き方が違う（{lang}）")
    ok("月数が無い案件が1件" not in A.render_annual(d, "ja") and "月数が無い案件が1件" in A.render_annual(ds, "ja"), "年のまとめ: 訳ごとの件数の出し方が違う（控えの無い号に今の控えを混ぜない）")


def annual_saved():
    for d in A.load_annuals():
        i = d["issue"]
        raw = open(A.annual_path(d["year"]), encoding="utf-8").read()
        ok(raw == S.issue_text(d), f"{i}: 控えの字の並びが決まった形でない")
        ok(not FORBID_KEYS.search(raw) and not re.search(r"HV-\d|SHV-\d|UR-\d|GT-\d", raw), f"{i}: 控えに、持たないと決めた欄か番号がある")
        ok(d["asOf"][:4] == str(d["year"]) and i == f"{d['year']}-annual", f"{i}: 年と時点が合わない")
        dw = sum(2 if ord(ch) > 0x2E7F else 1 for ch in A.texts(d, "ja")["desc"])   # 点検（scripts/seo/audit_pages.py）の線: 全角125字＝幅250
        ok(dw <= 250, f"{i}: 日本語の頁の説明文（description）が長い（幅 {dw}）")
        nl = d["survey"]["listings"]["n"]
        ok(sum(r["n"] for r in d["mix"]["rows"]) == nl == d["mix"]["all"]["n"] == d["gap"]["listings"], f"{i}: 管区ごとの件数を足しても売り案件の数にならない")
        ok(all(r["hvDone"] + r["hvRight"] + r["ehv"] + r["other"] == r["n"] for r in d["mix"]["rows"] + [d["mix"]["all"]]), f"{i}: 内訳を足しても母数にならない")
        ok(all(r["n"] >= S.MIN_AREA or r["area"] == S.OTHER for r in d["mix"]["rows"]), f"{i}: 件数の少ない管区がまとまっていない")
        for key, rows in (("area", d["mix"]["rows"]), ("k", d["lead"]["byArea"]), ("area", d["gap"]["area"]), ("area", d["frame"]["byArea"]["rows"] if d["frame"]["byArea"] else [])):
            names = [r[key] for r in rows if r[key] != S.OTHER]
            ok(names == [a for a in S.AREA_ORDER if a in names], f"{i}: 管区が北海道から九州の決まった順でない: {names}")
        L = d["lead"]
        ok(all(r["n"] >= A.MIN_LEAD and r["q1"] <= r["median"] <= r["q3"] for r in L["byArea"] + L["byVoltage"] + L["byScheme"]), f"{i}: 月数の区分が小さいか、中央値が幅の外")
        ok(sum(r["n"] for r in d["cod"]["rows"]) == d["cod"]["n"] and all(r["done"] + r["right"] + r["other"] == r["n"] for r in d["cod"]["rows"]), f"{i}: 運転開始の半期を足しても母数にならない")
        ok(all(r["req"] >= A.MIN_SHOW for r in d["gap"]["area"] + d["gap"]["sale"] + d["gap"]["voltage"] + d["gap"]["stage"] + d["gap"]["cod"]), f"{i}: リクエストの少ない選択肢が出ている")
        ms = d["frame"]["monthly"]
        ok(ms and all(m["month"][:4] == str(d["year"]) and abs(m["bid"] * 100 / m["need"] - m["per100"]) < 0.6 for m in ms) and [m["month"] for m in ms] == sorted(m["month"] for m in ms),
           f"{i}: 蓄電池向けの枠の月ごとの数のつじつまが合わない")
        ok(all(x["d"][:4] == str(d["year"] + 1) and x["u"].startswith("https://") for x in d["schedule"]), f"{i}: 予定に、次の年でない日付か、出どころの無い行がある")
        for lang, pre in (("ja", ""), ("en", "en/")):
            p = os.path.join(ROOT, f"{pre}research/survey/{i}/index.html")
            ok(os.path.isfile(p), f"{i}: 頁が無い（{lang}）")
            if not os.path.isfile(p):
                continue
            html = open(p, encoding="utf-8").read()
            body = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", "", html[html.find("<body"):], flags=re.S)
            body = body[: body.find('<section class="cta"')]
            for v in (str(nl), S.n_(L["byArea"][0]["median"]), f'{ms[0]["yen"]:.2f}', f'{ms[-1]["per100"]:.1f}'):
                ok(v in body, f"{i}: 頁に結論の数 {v} が出ていない（{lang}）")
            ok(not FORBID_PAGE.search(body), f"{i}: 頁に出してはいけない字がある（{lang}）: {FORBID_PAGE.search(body).group(0) if FORBID_PAGE.search(body) else ''}")
            ok(not re.search(r"<table\b", body), f"{i}: 頁に表がある（図で見せる決まり・{lang}）")
            ok(body.count('<figure class="sv-fig"') >= 7, f"{i}: 図が足りない（{lang}）")
            ok(("【調査の概要】" if lang == "ja" else "About this survey") in body, f"{i}: 調査の概要が無い（{lang}）")
            ok(A.csv_path(d, lang) in html and '"@type": "Dataset"' in html, f"{i}: CSV への結びか Dataset の構造化データが無い（{lang}）")
            ok(len(re.findall(r'dealroom\.scix\.co\.jp[^"]*\?src=' + re.escape(S.src_mark(i, lang)) + '"', html)) >= 4, f"{i}: マーケットへの入口（頭と終わり）の出所の印が足りない（{lang}）")
            if lang == "ja":
                ok(body.count("蓄電所マーケット（ベスマ）") == 1, f"{i}: 「蓄電所マーケット（ベスマ）」は最初の1回だけ")
        for lang in ("ja", "en"):
            ok(not FORBID_PAGE.search(open(os.path.join(ROOT, A.csv_path(d, lang).lstrip("/")), encoding="utf-8-sig").read()), f"{i}: CSV に出してはいけない字がある（{lang}）")
        sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
        for u in (f"/research/survey/{i}", f"/en/research/survey/{i}"):
            ok(sm.count(f"<loc>{S.BASE}{u}</loc>") == 1, f"sitemap に {u} が1行でない")


def live():
    issues = S.load_issues()
    if not issues:
        return
    d = issues[0]
    now = S.fetch(d["asOf"])
    for k in ("listings", "requests", "funnel", "stageByArea", "hvCompleted"):
        ok(now[k] == d[k], f"公開の口から今数え直した数が、{d['issue']} 号の控えと違う: {k}")


def main():
    rules()
    saved()
    annual_rules()
    annual_saved()
    if "--live" in sys.argv:
        live()
    if bad:
        print("NG " + str(len(bad)) + " 件")
        for b in bad:
            print(" - " + b)
        return 1
    print("OK 蓄電所マーケット調べの検査" + ("（公開の口との突き合わせつき）" if "--live" in sys.argv else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
