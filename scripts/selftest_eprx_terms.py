#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""取引所（EPRX）の免責事項の全文と同意の1行（scripts/eprx_credit.py の TERMS・scripts/add_eprx_terms.py）の検査。ネットには出ない。

  1. 日本語の3段が、取引所の字と一字一句同じか（字の数と SHA-256。取引所が字を変えたら、新しい字を写してからここの値も直す）。3段目「ご注意」が在るか。
  2. 決まった出典の字がある頁の全部に、区画がちょうど1つ在り、下の帯（埋め込みの図は </main>）の前に在り、日本語の3段と同意の1行が入っているか。
     英語・中国語の頁には、訳と「日本語が正」が在るか。出典の字の無い頁に区画が残っていないか。取引の数を配る頁（MUST）に在るか。
  3. with_terms を2回通しても変わらないか。字が古い区画は入れ替わるか。出典の字の無い頁・頁でないファイルに入らないか。頁のほかの字を変えないか。
使い方: python3 scripts/selftest_eprx_terms.py   （合わなければ 1）
"""
from __future__ import annotations  # launchd の python3 は 3.9

import hashlib
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "seo"))
import add_eprx_terms as A  # noqa: E402
import eprx_credit as E  # noqa: E402

SHA = "8faa6577ceca31322dd8e33d270124fc9f3b660a354b3a44be8536f321f04863"      # 取引所の字（3段を改行2つでつないだ物）
bad = []


def ok(cond, msg):
    if not cond:
        bad.append(msg)


ja = E.TERMS["ja"]
ok(len(ja) == 3 and hashlib.sha256("\n\n".join(ja).encode("utf-8")).hexdigest() == SHA, "免責事項の日本語が、取引所の字と違う")
ok(ja[2].startswith("ご注意　"), "3段目（ご注意）が無い")
ok(all(len(E.TERMS[x]) == 3 for x in ("en", "zh")), "訳の段の数が3でない")

n = {"ja": 0, "en": 0, "zh": 0}
for rel in A.pages():
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        s = f.read()
    k = s.count(E.TERMS_MARK)
    if not E.has_credit(s):
        ok(k == 0 and "scix-eprx-terms" not in s, "出典の字の無い頁に免責の区画がある: " + rel)
        ok(rel not in A.MUST, "取引の数を配る頁に、決まった出典の字が無い: " + rel)
        continue
    lang = E.lang_of(rel)
    n[lang] += 1
    ok(k == 1 and s.count('id="eprx-terms"') == 1, "免責の区画が1つでない（%d）: %s" % (k, rel))
    ok(E.with_terms(s, lang) == s, "免責の区画の字か場所が今の決まりと違う（python3 scripts/add_eprx_terms.py）: " + rel)
    m = re.search(r"<details class=\"eprx-terms\".*?</details>", s, re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", m.group(0))) if m else ""
    ok(all(p in t.split("\n") for p in ja), "日本語の全文が入っていない: " + rel)
    ok(E.AGREE["ja"] in t and E.AGREE[lang] in html.unescape(re.sub(r"<[^>]+>", "", (re.findall(r"<summary>.*?</summary>", s[m.start():m.end()], re.S) or [""])[0])) if m else False, "同意の1行が無い: " + rel)
    ok(lang == "ja" or (all(p in t for p in E.TERMS[lang]) and E._REF[lang] in t), "訳か「日本語が正」が無い: " + rel)
    ends = [x.start() for x in re.finditer(r"<footer\b", s)] or [s.rfind("</main>")]
    ok(m is not None and m.end() < ends[0] and not re.sub(r"<!--.*?-->|</div>|\s", "", s[m.end():ends[0]]), "区画が下の帯（埋め込みは </main>）のすぐ前に無い: " + rel)
ok(min(n.values()) > 0, "見た頁が無い言葉がある: %s" % n)

for lang in ("ja", "en", "zh"):
    c = html.escape(E.credit(lang), quote=False)
    for page in ("<body><p>%s</p>\n<footer class=\"scix-footer\">x</footer></body>" % c, "<body><main class=\"e\"><p>%s</p>\n</main>\n<script>1</script></body>" % c):
        one = E.with_terms(page, lang)
        ok(one.count(E.TERMS_MARK) == 1 and E.with_terms(one, lang) == one, "2回通すと変わる: " + lang)
        ok(one.replace(E.terms_block(lang), "") == page, "頁のほかの字が変わる: " + lang)
        ok(E.with_terms(one.replace(ja[2], "古い字"), lang) == one, "古い字の区画が入れ替わらない: " + lang)
        ok(E.with_terms(one.replace(c, ""), lang).count(E.TERMS_MARK) == 0, "出典の字を外した頁に区画が残る: " + lang)
ok(E.with_terms("<body><p>EPRX</p><footer></footer></body>") == "<body><p>EPRX</p><footer></footer></body>", "出典の字の無い頁に入る")
ok(E.with_terms_file("a.csv", E.credit("ja")) == E.credit("ja") and E.with_terms_file("a.svg", b"x") == b"x", "頁でないファイルに入る")
ok([E.lang_of(x) for x in ("a.html", "en/a.html", "zh-a.html", "zh.html", "embed/flash/a.html", "en/embed/a.html")] == ["ja", "en", "zh", "zh", "ja", "en"], "言葉の見分けが違う")

import common  # noqa: E402  scripts/seo（頁の中身を変えたかの数え方）
p = "<html><body><p>%s</p><footer class=\"scix-footer\"></footer></body></html>" % E.credit("ja")
ok(common.page_own_content(p) == common.page_own_content(E.with_terms(p)), "免責の区画が「頁の中身の変更」に数えられる（自動更新の14日の凍結）")

for b in bad[:40]:
    print("NG " + b)
print("免責のある頁: 日本語 %d・英語 %d・中国語 %d" % (n["ja"], n["en"], n["zh"]) + ("" if not bad else "・合わない所 %d" % len(bad)))
sys.exit(1 if bad else 0)
