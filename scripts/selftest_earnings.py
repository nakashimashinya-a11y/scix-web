#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「売上ラボ」の元（research/earnings/data.json・scripts/build_earnings.py）の検査（2026-12-13 新設・ネットは使わない）。

見ること:
  1. data.json の形: 管区は決まった順の9つ・月は続いている・組み合わせは15（一次・複合・二次三次・卸の on/off・"0000" は持たない）・値は数・容量市場は管区ごとに決まった数でどの月も同じ（COLUMN 56 の CAPV）。
     外した色の分は0、卸だけの組は需給調整の分が0。全部 on と COLUMN 56 の 2026年11月の売上（容量を足した額）が9管区で合う。
  2. 頁（/research/earnings・英）は「試算する」へ送った（2026-12-27）: 転送が在る・頁のファイルが無い・data.json は送らない・sitemap と llms.txt とサイトの中のリンクに前の住所が残っていない。
使い方: python3 scripts/selftest_earnings.py   （合わなければ 1）
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_earnings as E  # noqa: E402

bad = []


def ok(cond, msg):
    if not cond:
        bad.append(msg)


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as fh:
        return fh.read()


# 1. data.json
CAPV = {2025: [179, 47, 37, 45, 48, 44, 47, 48, 65], 2026: [113, 126, 96, 117, 116, 111, 117, 117, 114]}      # COLUMN 56 の容量市場（万円/月・北海道〜九州）。月の属する年度（4月〜翌年3月）の値段。年度が替わったら1行足す
REV_1111 = dict(zip(E.AREA_ORDER, [1509, 1375, 577, 910, 1419, 1417, 989, 790, 1522]))   # COLUMN 56 の 2026年11月の売上（2027-01-02 版19・選んだ市場の中の、その月にいちばん多い組）（全部の市場＋容量・料金を引く前）
d = E.load()
ok([a["ja"] for a in d["areas"]] == E.AREA_ORDER, "管区の並び")
ok(len(E.COMBOS) == 15 and sorted(d["data"][d["months"][0]][0]["c"]) == sorted(E.COMBOS), "組み合わせが15通りでない")
if "2026-11" in d["data"]:
    for a, r in zip(E.AREA_ORDER, d["data"]["2026-11"]):
        ok(round(sum(r["c"]["1111"]) + r["cap"]) == REV_1111[a], f"2026-11 {a}: 全部 on の売上 {sum(r['c']['1111']) + r['cap']:.1f} が COLUMN 56 の {REV_1111[a]} と違う")
ms = d["months"]
for a, b in zip(ms, ms[1:]):
    y, m = int(a[:4]), int(a[5:])
    nxt = f"{y + (m == 12)}-{(m % 12) + 1:02d}"
    ok(b == nxt, f"月が飛んでいる: {a} → {b}")
for ym, rows in d["data"].items():
    for i, r in enumerate(rows):
        fy, cs = int(ym[:4]) - (int(ym[5:]) < 4), d["cap_source"][ym][E.AREA_ORDER[i]]
        # 出どころ（その年度の取引の値段 × 調整係数 ÷ 12か月 × 2,000kW）から計算し直した額と、控えの額の両方と照らす
        ok(cs["fy"] == fy, f"{ym} {i} 容量市場の年度が違う: {cs}")
        ok(isinstance(r["cap"], (int, float)) and r["cap"] == round(cs["price"] * cs["coef"] / 100 / 12 * 2000 / 1e4), f"{ym} {i} 容量市場の値が、値段と調整係数からの計算と違う: {r['cap']} {cs}")
        if fy in CAPV:
            ok(r["cap"] == CAPV[fy][i], f"{ym} {i} 容量市場の値が COLUMN 56 の CAPV と違う")
        for k, v in r["c"].items():
            ok(len(v) == 4 and all(isinstance(x, (int, float)) for x in v), f"{ym} {i} {k} 数でない")
            for j in range(4):
                if k[j] == "0":
                    ok(v[j] == 0, f"{ym} {i} {k}: 外した色 {j} に値 {v[j]}")
            # 版16（2026-12-27）: 動かし方を、値段が決まる前に決めるので、卸が月の計で少しマイナスになる月がある（全部の市場でいちばん大きくて −8.4万円・一部の市場の組で −19.4万円）。
            # 引き間違いを見つけるための線なので、待機の3色は前のまま −1.0、卸だけ、全部の市場は −10、一部の市場の組は −25 まで通す
            lim = [-1.0, -1.0, -1.0, -10.0 if k == "1111" else -25.0]
            ok(all(x > y for x, y in zip(v, lim)), f"{ym} {i} {k}: 目に見えるマイナス {v}")
        # 版17（2026-12-28 中島「数え直して公開」）: 市場を足して減る事は無い（売上も、料金の後も、充電中の待機を外した時も）。0.05 は書き出しの丸め
        for ng0 in (False, True):
            T = {"売上": {k: sum((r["combos_ng0"] if ng0 and k in r["combos_ng0"] else r["c"])[k]) for k in r["c"]}, "手元": {k: (r["net_ng0"] if ng0 and k in r["net_ng0"] else r["net"])[k] for k in r["net"]}}
            for what, t in T.items():
                for x in t:
                    for y in t:
                        if x != y and all(p <= q for p, q in zip(x, y)):
                            ok(t[y] >= t[x] - 0.06, f"{ym} {i} {what}{'・充電中の待機なし' if ng0 else ''}: 市場を足すと減る（{x} {t[x]} → {y} {t[y]}）")
        for k in r["combos_ng0"]:
            ok(sum(r["c"][k]) >= sum(r["combos_ng0"][k]) - 0.06 and r["net"][k] >= r["net_ng0"][k] - 0.06, f"{ym} {i} {k}: 充電中の待機を入れると減る")

# 2. 頁は「試算する」へ送った（2026-12-27）。data.json だけが元の住所に残る
import subprocess  # noqa: E402

red = json.loads(read("vercel.json"))["redirects"]
for src, dst in E.MOVED.items():
    ok([r for r in red if r["source"] == src] == [{"source": src, "destination": dst, "permanent": True}], f"{src} の転送が vercel.json に無いか違う")
    ok(not os.path.exists(os.path.join(ROOT, src.lstrip("/"), "index.html")) and not os.path.exists(os.path.join(ROOT, src.lstrip("/") + ".html")), f"{src} の頁が残っている（転送より先に古い頁が出る・焼き直さない）")
    ok(os.path.exists(os.path.join(ROOT, dst.lstrip("/") + ".html")), f"{dst} の頁が無い")
    ok(f"<loc>https://www.scix.co.jp{src}</loc>" not in read("sitemap.xml") and f"scix.co.jp{src})" not in read("llms.txt"), f"sitemap か llms.txt に {src} が残っている")
for r in red:                                          # 道具の元は送らない（末尾まで一致の形だけ・:path* や正規の形で巻き込まない）
    rx = re.sub(r":\w+\*", ".*", re.sub(r":\w+(?![\w*])", "[^/]+", r["source"]))
    try:
        hit = re.fullmatch(rx, "/research/earnings/data.json")
    except re.error:
        hit = None
    ok(not hit, f"data.json を送ってしまう転送: {r['source']}")
# 頁の中のリンクに、前の住所が残っていない（data.json を読む台本は別）
tracked = subprocess.run(["git", "ls-files", "-z", "*.html", "*.js", "*.txt", "*.xml"], cwd=ROOT, capture_output=True, text=True).stdout.split("\0")
RX = re.compile(r"/research/earnings(?![\w/-])")
for name in tracked:
    if name and os.path.exists(os.path.join(ROOT, name)):
        t = re.sub(r"(?m)^\s*//.*$|(?<=[;{}\s])// .*$|/\*.*?\*/", "", read(name), flags=re.S) if name.endswith(".js") else read(name)
        ok(not RX.search(t), f"{name} に /research/earnings へのリンクが残っている（/column-bess-earnings へ）")

if bad:
    print("NG", len(bad))
    for b in bad[:40]:
        print("  -", b)
    sys.exit(1)
print(f"OK 管区ごとの毎月の売上（{ms[0]}〜{ms[-1]}・{len(ms)}か月×9管区×15の組）")
