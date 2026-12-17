#!/usr/bin/env python3
"""読み物の宣伝が、中身を読み終えた後ろにだけあるかを見る試験（2026-12-17）。外へは出ない・倉の中のファイルを読むだけ。

決まり: 中島「ナレッジの価値をなくしてまで広告しない」「この宣伝の位置を下げて、グラフ選択（ほかグラフ）が上」
「こうゆう中途半端な材料が揃ってない（つまり価格がない、連係時期不明とか）は広告として逆にベスマの価値を下げる」。
  python3 scripts/selftest_ads_after_content.py
見ること:
  ・コラム・柱の頁・ナレッジの入口・用語集・よくある質問（日英中）に、題のすぐ下と途中の宣伝の区画が1つも無い
  ・毎朝の頁（日英）: マーケットへのリンクは、頁の中身（details#more）が終わった後ろの1つだけ
  ・台本の側: 途中に差す部品が無い／案件を出す3つの部品（earn-road・market-strip・site-cards）は、材料のそろった案件（ready）だけを出す
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
passed = 0


def ok(name, cond, extra=""):
    global passed
    if cond:
        passed += 1
    else:
        fails.append(name)
        print("FAIL", name, extra)


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


pages = sorted(os.path.relpath(p, ROOT) for pat in ("column-*.html", "zh-column-*.html", "en/column-*.html", "guide-*.html", "zh-guide-*.html", "en/guide-*.html")
               for p in glob.glob(os.path.join(ROOT, pat)))
pages += [p for p in ("knowledge.html", "en/knowledge.html", "zh-knowledge.html", "glossary.html", "en/glossary.html", "zh-glossary.html", "qa.html", "en/qa.html", "zh-qa.html",
                      "faq.html", "en/faq.html", "zh-faq.html", "en/primer.html", "zh-primer.html", "en/market-entry-guide.html") if os.path.isfile(os.path.join(ROOT, p))]
MARKS = ("scix-entry-top:begin", "scix-mid-cta:begin", "scix-midcta", 'class="guide-cta-top"', "scix-g:cta-mid", 'data-cta="mid"', 'data-cta="top"', 'data-cta="hub-mid"')
ok("読む頁が在る", len(pages) > 250, str(len(pages)))
for m in MARKS:
    hit = [p for p in pages if m in read(p)]
    ok("途中の宣伝 %s が無い" % m, not hit, str(hit[:5]))
# 1つ目の節の後の箱（この記事の用語）に、マーケット・売却査定へのリンクが無い
hit = [p for p in pages if any("dealroom.scix.co.jp" in g or "/sell-form" in g for g in re.findall(r"<aside data-scix-guide\b.*?</aside>", read(p), flags=re.S))]
ok("「この記事の用語」の箱に宣伝が無い", not hit, str(hit[:5]))

# コラムの終わりの1行は、監修の欄のすぐ前（よくある質問・出典・関連の記事の後ろ）
hit = [p for p in pages if "scix-entry-end:end -->" in read(p) and not re.match(r'\s*<div class="author-box"', read(p).split("scix-entry-end:end -->", 1)[1])]
ok("コラムの終わりの1行は、監修の欄のすぐ前", not hit, str(hit[:5]))

for rel in ("research/flash/index.html", "en/research/flash/index.html"):
    h = read(rel)
    body = h[h.index('<section class="hero'):h.index("<footer")]
    links = [m.start() for m in re.finditer(r'href="https://dealroom\.scix\.co\.jp', body)]
    ok("[%s] マーケットへのリンクは1つ" % rel, len(links) == 1, str(len(links)))
    ok("[%s] 頁の中身が終わった後ろ" % rel, bool(links) and body.rindex("</details>", 0, links[0]) < body.index('class="md fl-end"') < links[0] and '<section class="md" id="' not in body[links[0]:])

for rel in ("research/index.html", "en/research/index.html"):
    h = read(rel)
    body = h[h.index('<section class="hero'):h.index("<footer")]
    ok("[%s] 蓄電所マーケットへの案内は、月号の一覧の後ろの1つだけ" % rel, body.count('href="https://dealroom.scix.co.jp') == 1 and body.index('<ul class="rp-list">') < body.index("data-mk-end"))

hj, ms, er, sc = read("header.js"), read("market-strip.js"), read("earn-road.js"), read("site-cards.js")
code = lambda s: re.sub(r"(?m)^\s*//[^\n]*|/\*.*?\*/", "", s, flags=re.S)
for word in ("strip-mid", "spotMid", "data-mks-mid"):
    ok("途中に差す部品が無い: %s" % word, word not in code(ms) and word not in code(hj))
ok("header.js は管区の行を途中に差さない", "areasPlace" not in hj and "area-why" not in code(hj))
ok("market-strip.js: 材料のそろった案件だけ（口は ?ready=1・画面の側でも見る）", "ready=1" in code(ms) and re.search(r"\.ready\s*!==\s*1", code(ms)))
ok("site-cards.js: 材料のそろった案件だけ", "ready=1" in code(sc))
ok("earn-road.js: 材料のそろった案件だけ", re.search(r"\.ready\s*!==\s*1", code(er)))
ok("market-strip.js: カードの口を読む所は1つ", code(ms).count("fetch(") <= 2)

print("%d/%d 通過" % (passed, passed + len(fails)))
sys.exit(1 if fails else 0)
