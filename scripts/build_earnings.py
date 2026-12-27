#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「売上シミュレーション」の道具の元 research/earnings/data.json の番（2026-12-27 から。頁は焼かない）。

2026-12-13〜12-27 は、この道具が /research/earnings（日英）の頁も焼いていた。同じ道具が /column-bess-earnings「試算する」にも在り、市場リサーチの中に
売上の頁が混ざって見えたので、頁は「試算する」へ送り（vercel.json の転送）、ここは数の元を確かめる役だけにした（中島「リサーチとシュミレーション。…役割分けたほうがスッキリするよね」）。
data.json の住所（/research/earnings/data.json）は変えない: /sim-earn.js・/top-tools.js・scripts/sim_earn.py・作業域の c56build.py が読む。転送もしない。

数の元: 公表データ〔EPRX・JEPX・OCCTO〕だけから作った、管区×月×出す市場の組み合わせの売上・万円/月。
  作るのは ~/.openclaw/workspace/bin/area_earnings_combos.py（このリポジトリの外）。新しい月は scripts/sync_projects_json.sh が毎朝足す。
  形: {"months": [YYYY-MM…], "areas": [{"ja","en"}×9], "data": {YYYY-MM: [{"cap": 万円, "c": {"PCSW": [一次, 複合, 二次三次, 卸]}}×9]}}
  PCSW は 一次調整力・複合商品・二次三次調整力（二次②・三次①・三次②）・卸電力市場 の on(1)/off(0)（"0000" は持たない・15通り）。
  cap（容量市場）は、その月の年度の約定価格で落札した場合の額（版16〔2026-12-27〕から月ごとに違う）。
使い方: python3 scripts/build_earnings.py   （--check も同じ。形が違えば rc 1・何も書かない）。くわしい検査は scripts/selftest_earnings.py。
守る線（公開リポジトリ・O16-19）: 公表データの集計だけ。案件・売主・価格・社名は載せない。
"""
from __future__ import annotations  # launchd・CI の python3 は 3.9

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "research", "earnings", "data.json")
MOVED = {"/research/earnings": "/column-bess-earnings", "/en/research/earnings": "/en/column-bess-earnings"}   # 頁の送り先（vercel.json の転送と同じ・selftest_earnings.py が照らす）
AREA_ORDER = ["北海道", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州"]   # 決まった順（値で並べ替えない）
COMBOS = ["%d%d%d%d" % (p, c, s, w) for p in (1, 0) for c in (1, 0) for s in (1, 0) for w in (1, 0)][:-1]   # 一次・複合・二次三次・卸 の on/off（"0000" は持たない）
NG_KEYS = [k for k in COMBOS if k[3] == "1" and k[:3] != "000"]   # ネガポジ（充電しながら待機も売る）が効く組


def load():
    with open(DATA, encoding="utf-8") as fh:
        d = json.load(fh)
    assert [a["ja"] for a in d["areas"]] == AREA_ORDER, "管区の並びが決まった順と違う"
    assert d["months"] == sorted(d["data"]), "months と data の月が合わない"
    for ym, rows in d["data"].items():
        assert re.match(r"^\d{4}-\d{2}$", ym)
        assert len(rows) == 9
        for r in rows:
            assert sorted(r["c"]) == sorted(COMBOS), ym
            assert all(len(v) == 4 for v in r["c"].values())
            assert isinstance(r["cap"], (int, float)), ym
            if (d.get("schema") or 0) >= 3:
                assert sorted(r["net"]) == sorted(COMBOS + ["0000"]) and sorted(r["net_ng0"]) == sorted(r["combos_ng0"]) == sorted(NG_KEYS), ym
                assert isinstance(r["cap_net"], (int, float)), ym
    return d


def main():
    try:
        d = load()
    except (AssertionError, OSError, ValueError, KeyError, TypeError) as ex:
        print("NG research/earnings/data.json の形が違う: %r" % ex)
        return 1
    print("[ok] research/earnings/data.json（%s〜%s・%dか月）" % (d["months"][0], d["months"][-1], len(d["months"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
