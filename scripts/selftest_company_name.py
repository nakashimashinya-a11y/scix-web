#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""当社の英語の社名が「Science X Inc.」にそろっているか（2026-12-31 中島の決め）。scripts/company_name.py の試験と、追跡している物の全部の見張り。

    python3 scripts/selftest_company_name.py
PDF の中は PyMuPDF のある所だけで見る（無い所では「見ていない」と1行出す）。
"""
from __future__ import annotations

import io
import os
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import company_name as CN  # noqa: E402

OLD = "Science" + "X Inc."
NEW = "Science X Inc."
fails, n = [], 0


def ok(cond, name):
    global n
    n += 1
    if not cond:
        fails.append(name)


ok(CN.text("processed by " + OLD) == "processed by " + NEW, "字")
ok(CN.text("Science" + "X, Inc.") == "Science X, Inc.", "読点あり")
ok(CN.text("Science" + "X&nbsp;Inc.") == "Science X&nbsp;Inc.", "実体参照の空白")
ok(CN.text("Science" + "X株式会社") == "Science X株式会社", "日本語の法人名")
for keep in ("ScienceX", "© ScienceX Footer", "https://www.linkedin.com/company/sciencex-jp/", "ScienceX DealRoom", "ScienceX_Inc.pdf", "Incubate by ScienceX"):
    ok(CN.text(keep) == keep, "ブランド名・住所は変えない: " + keep)


def book(company):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        # 日付を決めて書く（決めないと「いま」が入り、2回作る間に2秒の境をまたぐと「同じ入力」でなくなって落ちる・2027-01-01 の PR 918）
        z.writestr(zipfile.ZipInfo("docProps/app.xml", (2026, 1, 1, 0, 0, 0)), "<Properties><Company>%s</Company></Properties>" % company)
        z.writestr(zipfile.ZipInfo("xl/media/a.bin", (2026, 1, 1, 0, 0, 0)), b"\x00\x01")
    return out.getvalue()


def app_of(data):
    return zipfile.ZipFile(io.BytesIO(data)).read("docProps/app.xml").decode()


fixed = CN.data_of("a.xlsx", book(OLD))
ok(NEW in app_of(fixed) and OLD not in app_of(fixed), "Excel の会社名")
ok(CN.data_of("a.xlsx", book(OLD)) == fixed, "同じ入力から同じ出力")
same = book(NEW)
ok(CN.data_of("a.xlsx", same) is same, "直す物が無ければ受け取ったまま")
outer = io.BytesIO()
with zipfile.ZipFile(outer, "w") as z:
    z.writestr("1/表.xlsx", book(OLD))
inner = zipfile.ZipFile(io.BytesIO(CN.data_of("all.zip", outer.getvalue()))).read("1/表.xlsx")
ok(NEW in app_of(inner), "まとめの zip の中")
ok(CN.data_of("a.png", OLD.encode()) == OLD.encode(), "画像は触らない")

try:
    import pymupdf
except ImportError:
    pymupdf = None
    print("見ていない: PDF の中（PyMuPDF が無い）")
if pymupdf:
    d = pymupdf.open()
    d.new_page().insert_text((72, 72), "processed by " + OLD)
    d.set_metadata({"author": "Dr. Shinya Nakashima, " + OLD})
    out = CN.pdf(d.tobytes())
    ok(NEW in pymupdf.open(stream=out, filetype="pdf").metadata["author"], "PDF の作成者")

tracked = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True, check=True, text=True).stdout.split("\0")
left = []
for rel in tracked:
    p = os.path.join(ROOT, rel)
    if not rel or os.path.basename(rel) in CN.SKIP or not os.path.isfile(p) or (rel.lower().endswith(".pdf") and not pymupdf):
        continue
    with open(p, "rb") as f:
        if CN.old_left(rel, f.read()):
            left.append(rel)
ok(not left, "追跡している物に前の綴りが残っている（直す: python3 scripts/company_name.py fix <ファイル>）: " + " ".join(left[:10]))

for x in fails:
    print("NG", x)
print(f"{n - len(fails)}/{n} 通過")
sys.exit(1 if fails else 0)
