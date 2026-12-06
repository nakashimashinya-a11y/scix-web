#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""毎月の定点「蓄電所マーケット調べ」（scripts/build_survey.py）の検査（2026-12-06 新設）。

見ること:
  1. 数え方（ネット無し・作り物のカードとリクエスト）: 条件を足すごとの数・「両方」の渡し方・段の表示なし・見込みなし・運転中・
     期限の月の比べ・小さい管区のまとめ・中央値と区切り・知らない言葉で止まること。
  2. 控え（scripts/data/survey/<号>.json）に、案件の番号・名前・市区町村・価格の欄が入っていないこと、数のつじつま（足して母数になる）。
  3. 頁と CSV が控えから焼いた物と同じこと（--check と同じ）と、頁に結論の数が出ていること、頁に出してはいけない字が無いこと。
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
