#!/usr/bin/env python3
"""台本が名指しで開く頁が、いま在るか（2026-12-26）。

似た頁をまとめて頁を消した時（#712）、add_eprx_credit.py だけが消えた頁を開こうとして落ち、毎月の頁の組み直しが止まる所だった。
頁を消す PR でここが赤になる。scripts/*.py の「"….html"」の字だけを見る（試験の台本の作り物の名は SKIP）。

    python3 scripts/selftest_gone_pages.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RX = re.compile(r"""["']((?:en/|research/|newsroom/)?[a-z0-9][a-z0-9\-/]*\.html)["']""")
SKIP = {"scripts/seo/guard_diff.py"}      # 昔の名前を「触らない頁」の表に持つだけで、開かない


def gone():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "scripts/**/*.py"), recursive=True)):
        rel = os.path.relpath(f, ROOT)
        if os.path.basename(f).startswith("selftest_") or rel in SKIP:
            continue
        with open(f, encoding="utf-8") as h:
            out += ["%s: %s" % (rel, x) for x in sorted(set(RX.findall(h.read()))) if not os.path.exists(os.path.join(ROOT, x))]
    return out


if __name__ == "__main__":
    bad = gone()
    print("\n".join("無い頁を名指ししている " + b for b in bad) or "ok（名指しの頁は全部在る）")
    sys.exit(1 if bad else 0)
