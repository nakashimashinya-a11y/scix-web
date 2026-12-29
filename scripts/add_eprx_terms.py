#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""取引所（EPRX）の免責事項の全文と同意の1行を、決まった出典の字がある頁の全部に入れる（字と形は scripts/eprx_credit.py の TERMS・with_terms）。

取引所の求めで載せる。頁を書く台本（build_flash・build_reports・build_survey・build_newsroom・build_guides・research_tool・sim_earn）は
書く直前に同じ with_terms を通すので、ここは手の頁とコラムのため。どの頁に出すかは、決まった出典の字が在るかだけで決まる
（取引の数を載せる頁を足したら、先に scripts/add_eprx_credit.py で出典の字を入れる）。何度回しても同じ結果。

    python3 scripts/add_eprx_terms.py          # 入れる
    python3 scripts/add_eprx_terms.py --check  # 書かずに、抜け・二重・字の古い頁を出す（あれば 1）
"""
from __future__ import annotations  # launchd の python3 は 3.9

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import eprx_credit  # noqa: E402

SKIP_DIRS = {"scripts", "node_modules", "docs", "files"}
# 取引の数を載せているのに、出典の字がコラムの出典の一覧や柱の頁の決まりの外にある頁。出典の字が消えたら、ここで分かるようにする
MUST = ("press.html", "en/press.html", "newsroom.html", "en/newsroom.html")


def pages(root=ROOT):
    """リポジトリの頁（.html）の相対の道の全部。"""
    out = []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if not x.startswith(".") and not (d == root and x in SKIP_DIRS)]
        out += [os.path.relpath(os.path.join(d, f), root) for f in fs if f.endswith(".html")]
    return sorted(out)


def main():
    check = "--check" in sys.argv
    have, changed, bad = 0, [], []
    for rel in pages():
        with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as f:
            s = f.read()
        t = eprx_credit.with_terms_file(rel, s)
        n = t.count(eprx_credit.TERMS_MARK)
        have += n
        if n != (1 if eprx_credit.has_credit(t) else 0) or (rel in MUST and n != 1):
            bad.append("%s: 免責の区画が %d（%s）" % (rel, n, "出典の字が無い" if rel in MUST and not eprx_credit.has_credit(t) else "入れる場所を確かめる"))
        if t != s:
            changed.append(rel)
            if not check:
                with open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="") as f:
                    f.write(t)
    for b in bad:
        print("NG " + b)
    print(("抜け・古い字: " if check else "更新: ") + ("%d 頁 %s" % (len(changed), ", ".join(changed[:12])) if changed else "なし") + "（免責のある頁 %d）" % have)
    return 1 if bad or (check and changed) else 0


if __name__ == "__main__":
    sys.exit(main())
