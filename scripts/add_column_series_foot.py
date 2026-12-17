#!/usr/bin/env python3
"""連載のコラムの頁の終わり（著者の箱の前）に、頁の頭と同じ「この連載は◯本です」の札（連載のほかの頁へのリンク）をもう1つ置く。

連載の札（<nav class="c50series">）は頁の頭にしか無く、読み終えた人がほかの頁へ行くには、頭まで戻る必要があった
（2026-11-30 中島「このコラムのシリーズに飛ぶのに、上にしかリンクがない。下にはないから一度上まで戻らないといけない。直して」）。

  - 頭の札をそのまま写す（リンク・字・いまの頁の印は頭の札と同じ）。class は "c50series c50series-foot"。
  - 置く所は、著者の箱（<div class="author-box">）のすぐ後ろ＝記事のいちばん下（著者の箱の直前には、よくある質問・まとまりの行など、
    ほかの台本が自分の区画を置き直すので、その並びには割り込まない）。印のコメント <!-- scix-series-foot:begin/end --> で囲む。
  - もう入っていれば、頭の札から作り直す（何度走らせても同じ。連載の本数が変わったら、走らせ直すだけで下の札もそろう）。
  - 頭の札が無い頁・著者の箱が無い頁には、何もしない。本文は書き換えない。
  - 2026-12-18 から、連載の頁の頭の札は scripts/add_column_series_tabs.py のタブに替わった（頭の札は外した）。
    その頁の下の札（c50series-foot）は今の形のまま残り、この台本はもう作り直さない。連載の頁が増えた時は、下の札のリンクも同じ回に足す。

    python3 scripts/add_column_series_foot.py          # 書き換える
    python3 scripts/add_column_series_foot.py --check  # 書き換えずに、ずれているかだけ見る（ずれていれば 1）
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
BEGIN = "<!-- scix-series-foot:begin -->"
END = "<!-- scix-series-foot:end -->"
TOP_RE = re.compile(r'<nav class="c50series"[^>]*>.*?</nav>', re.S)
FOOT_RE = re.compile(r"\n?" + re.escape(BEGIN) + r".*?" + re.escape(END), re.S)
ANCHOR = '<div class="author-box">'


def div_end(html, start):
    """start から始まる <div …> の、対の </div> の直後の位置（入れ子を数える）。読めなければ -1。"""
    depth = 0
    for m in re.finditer(r"<div\b|</div>", html[start:]):
        depth += 1 if m.group(0) != "</div>" else -1
        if depth == 0:
            return start + m.end()
    return -1


def build(html):
    """返す物: 直した HTML（変える所が無ければ、元と同じ物）。"""
    base = FOOT_RE.sub("", html)                     # 前に入れた下の札を外した形から作り直す
    tops = TOP_RE.findall(base)
    if len(tops) != 1 or base.count(ANCHOR) != 1:
        return html                                  # 頭の札が1つに決まらない・著者の箱が1つに決まらない頁は、触らない
    foot = tops[0].replace('<nav class="c50series"', '<nav class="c50series c50series-foot" style="margin-top:32px"', 1)
    block = BEGIN + "\n" + foot + "\n" + END + "\n"
    i = div_end(base, base.index(ANCHOR))
    if i < 0:
        return html                                  # 著者の箱の閉じが読めない頁は、触らない
    block = "\n" + block.rstrip("\n")
    return base[:i] + block + base[i:]


def pages():
    return sorted(set(glob.glob("*.html") + glob.glob("en/*.html")))


def main():
    check = "--check" in sys.argv[1:]
    changed, have = [], 0
    for p in pages():
        s = open(p, encoding="utf-8").read()
        if 'class="c50series"' not in s:
            continue
        have += 1
        t = build(s)
        if t != s:
            changed.append(p)
            if not check:
                open(p, "w", encoding="utf-8").write(t)
    if check:
        print("連載の札の在る頁 %d・ずれ: %s" % (have, "なし" if not changed else "%d頁（%s）" % (len(changed), "・".join(changed[:8]))))
        return 1 if changed else 0
    print("連載の札の在る頁 %d・書き換えた %d頁" % (have, len(changed)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
