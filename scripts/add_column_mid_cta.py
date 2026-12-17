#!/usr/bin/env python3
"""読み物（コラムと柱の頁）の題のすぐ下と途中から、宣伝を外す（2026-12-17）。入れる台本ではなく、外したままに保つ台本。

決まり: 2026-12-17 中島「ナレッジの価値をなくしてまで広告しない」「この宣伝の位置を下げて、グラフ選択（ほかグラフ）が上」。
  売り案件・売却査定への案内は、中身を読み終えた後ろ（本文の終わりの1行＝add_column_market_entry.py の end・監修の欄の後ろの箱）にだけ置く。
  前は、最初の h2 の直前に大きな箱とボタン（2026-11-22〜12-17・scix-mid-cta）と、1つ目の節の後に立場別の案内の文があった。

外す物:
  1. <!-- scix-mid-cta:begin/end --> の区画（コラム・日英中）
  2. <aside data-scix-guide>（1つ目の節の後の箱）の中の、売り案件・売却査定・自社の案内の頁へ送る段。「この記事の用語」の行と市場の数字への行は残す。残る段が無ければ箱ごと外す
本文と h1 は触らない。何度回しても同じ結果になる。新しいコラムを足した回にも回す（前の頁を写して作ると、途中の箱が混ざるため）。

    python3 scripts/add_column_mid_cta.py          # 外す
    python3 scripts/add_column_mid_cta.py --check  # 残っていれば 1（書き換えない）
"""
import re
import sys

import column_blocks as cb

GUIDE_RE = re.compile(r"(?:<!-- scix-guide: [^>]*-->\n?)?<aside data-scix-guide\b[^>]*>.*?</aside>\n?", re.S)
P_RE = re.compile(r"[ \t]*<p\b[^>]*>.*?</p>\n?", re.S)
# 宣伝の段＝マーケット・売却査定・自社の案内の頁（買う・投資・売る）へ送る段
AD_RE = re.compile(r'href="(?:https://dealroom\.scix\.co\.jp[^"]*|/sell-form[^"]*|/transfer|/investors|/sourcing|/fund)"')


def apply(r, s):
    s = cb.strip(s, "mid-cta")

    def guide(m):
        g = P_RE.sub(lambda p: "" if AD_RE.search(p.group(0)) else p.group(0), m.group(0))
        return g if P_RE.search(g) else ""

    return GUIDE_RE.sub(guide, s)


if __name__ == "__main__":
    sys.exit(cb.run_all(apply, "--check" in sys.argv))
