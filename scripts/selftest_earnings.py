#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「管区ごとの、蓄電所の毎月の売上」（scripts/build_earnings.py）の検査（2026-12-13 新設・ネットは使わない）。

見ること:
  1. data.json の形: 管区は決まった順の9つ・月は続いている・組み合わせは7つ（"000" は持たない）・値は数・容量市場は数か null。
     一次を外した組は一次の分が0、複合を外した組は複合の分が0、卸だけの組は需給調整の分が0。
  2. 頁が data.json から焼いた物と同じこと（--check と同じ）・日英の hreflang と canonical・sitemap の2行・/research の入口の札。
  3. 頁に出さない物: 表（<table>）・決めた言葉で使わない語・案件や売主をにおわせる語・外の JS。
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
d = E.load()
ok([a["ja"] for a in d["areas"]] == E.AREA_ORDER, "管区の並び")
ms = d["months"]
for a, b in zip(ms, ms[1:]):
    y, m = int(a[:4]), int(a[5:])
    nxt = f"{y + (m == 12)}-{(m % 12) + 1:02d}"
    ok(b == nxt, f"月が飛んでいる: {a} → {b}")
for ym, rows in d["data"].items():
    for i, r in enumerate(rows):
        ok(r["cap"] is None or isinstance(r["cap"], (int, float)), f"{ym} {i} 容量市場の値")
        for k, v in r["c"].items():
            ok(all(isinstance(x, (int, float)) for x in v), f"{ym} {i} {k} 数でない")
            for j in range(3):
                if k[j] == "0":
                    ok(v[j] == 0, f"{ym} {i} {k}: 外した色 {j} に値 {v[j]}")
            ok(min(v) > -1.0, f"{ym} {i} {k}: 目に見えるマイナス {v}")

# 2. 頁と sitemap
for name, text in E.outputs(d).items():
    ok(read(name) == text, f"{name} が data.json から焼いた物と違う（python3 scripts/build_earnings.py を流す）")
ja, en = read("research/earnings/index.html"), read("en/research/earnings/index.html")
for page, lang, other in ((ja, "ja", "en"), (en, "en", "ja")):
    ok(f'<html lang="{lang}">' in page, f"{lang}: html lang")
    ok(f'<link rel="canonical" href="{E.BASE}{E.PATH[lang]}">' in page, f"{lang}: canonical")
    ok(f'hreflang="{other}" href="{E.BASE}{E.PATH[other]}"' in page, f"{lang}: hreflang の相手")
    ok("<table" not in page, f"{lang}: 表を使っている")
    ok(not re.search(r'<script[^>]+src="(?!/header\.js|https://www\.googletagmanager\.com/gtag/js)', page), f"{lang}: 外の JS を読んでいる（全頁共通の header.js と Google タグのほか）")
    ok('id="er-data"' in page and "application/ld+json" in page, f"{lang}: 埋め込みの数か構造化データが無い")
    ok("dealroom.scix.co.jp" in page, f"{lang}: 蓄電所マーケットへの案内が無い")
    ok(E.COLUMN[lang] in page, f"{lang}: COLUMN 56 への案内が無い")
body_ja = ja.split('<footer class="scix-footer">')[0]   # 全頁共通の下の帯の字は見ない
for w in ("呼ばれる", "呼ばれない", "決まった手順", "実際の蓄電池", "最高値", "つまり", "売主", "仕入", "成約", "地番"):
    ok(w not in body_ja, f"ja: 使わない語「{w}」")
sm = read("sitemap.xml")
for lang in ("ja", "en"):
    ok(f"<loc>{E.BASE}{E.PATH[lang]}</loc>" in sm, f"sitemap に {E.PATH[lang]} が無い")
ok('href="/research/earnings"' in read("research/index.html"), "/research の入口に札が無い（python3 scripts/build_reports.py）")
ok('href="/en/research/earnings"' in read("en/research/index.html"), "/en/research の入口に札が無い（python3 scripts/build_reports.py）")

if bad:
    print("NG", len(bad))
    for b in bad[:40]:
        print("  -", b)
    sys.exit(1)
print(f"OK 管区ごとの毎月の売上（{ms[0]}〜{ms[-1]}・{len(ms)}か月×9管区×7つの組）")
