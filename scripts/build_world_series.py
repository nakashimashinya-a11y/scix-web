#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""連載「海外の蓄電池動向」の「出た回」の並びを、/column-world-bess（日英中）の頭に書く。

並べるのは、配信が済んだ本だけ: 報道資料室の一覧 scripts/data/newsroom/releases.json のうち、題が【海外の蓄電池動向】で始まる本を、新しい順に。
1行は、配信の日・国・1行の中身。日本語の行は題（頭の札と2つめの文を外した字）、英語・中国語の行は scripts/data/world_series.json の訳
（訳の無い本は日本語の題のまま、日本語と断って出す）。リンクは、日本語の頁は当社の全文の頁（/newsroom/…・無ければ配信先）、英語・中国語の頁は同じ頁の章。
まだ配信していない回は書かない。1本も無い間は、連載の説明の1文だけを出す。
書く所は <!-- series:begin --> から <!-- series:end --> まで。無ければ、目次（<!-- wb-toc:begin -->）の前に入れる。

報道資料室の build_newsroom.py が、書く時も --check の時も一緒に呼ぶ（配信の後に毎日流れる道と同じなので、手で流さなくてよい）。
    python3 scripts/build_world_series.py            # 3頁に書く
    python3 scripts/build_world_series.py --check    # ずれていれば rc 1
    python3 scripts/build_world_series.py --selftest
"""
from __future__ import annotations  # launchd の python3 は 3.9

import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import newsroom_pages as NP  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "scripts/data/world_series.json")
RELEASES = os.path.join(ROOT, "scripts/data/newsroom/releases.json")
BODY = os.path.join(ROOT, "scripts/data/newsroom/body")
HEAD = "【海外の蓄電池動向】"
PAGES = {"ja": "column-world-bess.html", "en": "en/column-world-bess.html", "zh": "zh-column-world-bess.html"}
BEGIN, END, TOC = "<!-- series:begin -->", "<!-- series:end -->", "<!-- wb-toc:begin -->"
OPEN = 5        # 開いたまま並べる数。これより前の回はたたむ
TXT = {
    "ja": {"h": "連載「海外の蓄電池動向」", "about": "海外の蓄電池の動きを、日本の数とくらべて、図で伝える連載です。このページに、くらべた数と図をまとめています。",
           "sub": "最近の回（新しい順）", "more": "前の回（{}本）", "jp": ""},
    "en": {"h": "Series: World battery storage trends", "about": "This series follows battery storage around the world and compares it with Japan, in charts. This page collects the figures and charts.",
           "sub": "Recent releases (newest first)", "more": "Earlier releases ({})", "jp": " (in Japanese)"},
    "zh": {"h": "连载“海外储能动向”", "about": "这个连载把海外储能的动向与日本的数字相比，用图来说明。本页汇总了相比的数字和图。",
           "sub": "最近的内容（从新到旧）", "more": "更早的内容（{}篇）", "jp": "（日语）"},
}


def load_data() -> dict:
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


def series(releases: list) -> list:
    """配信済みの一覧から、連載の本だけ（新しい順。同じ題を2つの配信先で出した本は1行）。"""
    out, seen = [], set()
    for r in sorted(releases, key=lambda r: r["date"], reverse=True):
        if r["title"].startswith(HEAD) and r["title"] not in seen:
            seen.add(r["title"])
            out.append(r)
    return out


def country(title: str, data: dict, lang: str) -> str:
    """題のいちばん前に出てくる国の名前（同じ所から始まるなら長い名前）。無ければ空。"""
    hit = [(title.find(c[0]), -len(c[0]), c) for c in data["countries"] if c[0] in title]
    if not hit:
        return ""
    c = min(hit)[2]
    if lang == "ja":
        return next(x[0] for x in data["countries"] if x[1] == c[1])
    return c[1 if lang == "en" else 2]


def row_of(title: str, data: dict) -> dict | None:
    return next((x for x in data["rows"] if all(k in title for k in x["key"])), None)


def day(d: str, lang: str) -> str:
    y, m, dd = (int(x) for x in d.split("-"))
    if lang == "en":
        return "{} {}, {}".format(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")[m - 1], dd, y)
    return "{}年{}月{}日".format(y, m, dd)


def line(r: dict, data: dict, lang: str, has_page) -> str:
    e = html.escape
    body = r["title"][len(HEAD):].strip()
    full = NP.page_path(r) if has_page(r) else r["url"]
    row = row_of(body, data)
    c = country(body, data, lang)
    if lang == "ja":
        text, href, tail, attr = body.split("\u3000")[0], full, "", ""
    elif row:
        text, href, tail, attr = row[lang], "#" + row["s"], "", ""
    else:
        text, href, tail, attr = body.split("\u3000")[0], full, TXT[lang]["jp"], ' lang="ja"'
    rel = ' rel="noopener"' if href.startswith("http") else ""
    return ('<li style="margin:0 0 7px"><time datetime="{d}" style="color:#555555;font-size:.9em">{dd}</time>{c}　'
            '<a class="c57x" href="{h}"{rel}{attr}>{t}</a>{tail}</li>').format(
                d=r["date"], dd=day(r["date"], lang), c="　<b>%s</b>" % e(c) if c else "", h=e(href), rel=rel, attr=attr, t=e(text), tail=tail)


def block(releases: list, data: dict, lang: str, has_page) -> str:
    t, rows = TXT[lang], [line(r, data, lang, has_page) for r in series(releases)]
    # scroll-margin-top: 海外の本の全部が「連載の一覧」で #series へ飛ばす。箱の頭が、上の帯（52px）の裏に隠れないように下げる
    ul = '<ul style="list-style:none;margin:0;padding:0">{}</ul>'
    s = ('<section id="series" class="wb-series" aria-label="{h}" style="scroll-margin-top:72px;margin:0 0 26px;padding:16px 18px;border:1px solid var(--border);'
         'border-radius:10px;line-height:1.75"><p style="margin:0 0 6px;font-weight:700">{h}</p><p style="margin:0">{a}</p>').format(h=html.escape(t["h"]), a=t["about"])
    if rows:
        s += '<p style="margin:12px 0 6px;font-weight:700">%s</p>' % t["sub"] + ul.format("".join(rows[:OPEN]))
    if rows[OPEN:]:
        s += '<details style="margin-top:6px"><summary>%s</summary>%s</details>' % (t["more"].format(len(rows) - OPEN), ul.format("".join(rows[OPEN:])))
    return s + "</section>"


def put(text: str, blk: str) -> str:
    """区画を差し替える（無ければ目次の前に入れる）。"""
    new = BEGIN + "\n" + blk + "\n" + END
    if BEGIN in text:
        a, z = text.index(BEGIN), text.index(END) + len(END)
        return text[:a] + new + text[z:]
    if text.count(TOC) != 1:
        raise SystemExit("連載の並びを入れる所（%s）が1か所に決まらない" % TOC)
    return text.replace(TOC, new + "\n" + TOC)


def targets(releases: list | None = None) -> dict:
    """{頁の道: 書く中身}。build_newsroom.targets() が足して使う。"""
    if releases is None:
        with open(RELEASES, encoding="utf-8") as f:
            releases = json.load(f)["releases"]
    data = load_data()

    def has_page(r):
        return os.path.isfile(os.path.join(BODY, r["id"] + ".json"))
    out = {}
    for lang, rel in PAGES.items():
        path = os.path.join(ROOT, rel)
        with open(path, encoding="utf-8") as f:
            out[path] = put(f.read(), block(releases, data, lang, has_page))
    return out


def selftest() -> int:
    bad = []

    def ok(c, m):
        if not c:
            bad.append(m)
    data = load_data()
    mk = lambda i, d, t: {"id": "%s-prtimes-%09d-000195288" % (d, i), "date": d, "outlet": "prtimes", "url": "https://prtimes.jp/main/html/rd/p/%09d.000195288.html" % i, "title": t}  # noqa: E731
    a = mk(1, "2027-01-04", HEAD + "米国カリフォルニアは夕方の電気の15%を蓄電池が出す、日本は約0.05%（2025年）　2つめの文")
    b = mk(2, "2027-01-05", HEAD + "米国東部の「電気の備え」、必要な量に約1割届かず")
    c = mk(3, "2027-01-06", HEAD + "表に無い国の<新しい>話　2つめ")
    x = mk(4, "2027-01-07", "ほかの本")
    yes, no = (lambda r: True), (lambda r: False)
    ja, en, zh = (block([a, x, c, b], data, lg, yes) for lg in ("ja", "en", "zh"))
    ok(ja.count("<li") == 3 and "ほかの本" not in ja, "連載の本だけを拾う")
    ok(ja.index("表に無い国") < ja.index("電気の備え") < ja.index("カリフォルニア"), "新しい物が上")
    ok("2つめ" not in ja and HEAD not in ja, "日本語は題の1つめの文だけ")
    ok("<b>米国</b>" in ja and 'href="/newsroom/2027-01-04-prtimes-1"' in ja, "国の名前と全文の頁")
    ok("&lt;新しい&gt;" in ja and "<新しい>" not in ja, "字をそのまま HTML にしない")
    ok('href="#s1"' in en and "Jan 4, 2027" in en and "United States" in en, "英語の行")
    ok('href="#s5"' in zh and "美国" in zh, "中国語の行")
    ok('lang="ja"' in en and "(in Japanese)" in en, "訳の無い本は日本語と断る")
    ok('href="https://prtimes.jp/' in block([a], data, "ja", no), "全文の頁が無い本は配信先へ")
    none = block([x], data, "ja", yes)
    ok("<li" not in none and "近日" not in none and "最近の回" not in none, "0本の時は説明だけ")
    ok(all("scroll-margin-top:72px" in block([], data, lg, yes) for lg in PAGES), "#series へ飛んだ時、箱の頭が上の帯に隠れない")
    many = block([mk(i, "2027-02-%02d" % i, HEAD + "英国の%d番目の話" % i) for i in range(1, 12)], data, "ja", yes)
    ok(many.count("<li") == 11 and "前の回（6本）" in many, "5本より前はたたむ")
    p1 = put("あ\n" + TOC + "\nい", ja)
    ok(put(p1, ja) == p1 and p1.count(BEGIN) == 1, "2回流しても1つ")
    ok(put(p1, none) == put("あ\n" + TOC + "\nい", none), "差し替えで古い並びが残らない")
    for lang, rel in PAGES.items():
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            t = f.read()
        ok(t.count(BEGIN) == t.count(END) == 1, "区画が1つ: " + rel)
        for r in data["rows"]:
            ok('id="%s"' % r["s"] in t, "%s に章 %s が無い" % (rel, r["s"]))
    for m in bad:
        print("NG:", m)
    print("build_world_series --selftest:", "NG %d 件" % len(bad) if bad else "OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    drift = 0
    for path, text in targets().items():
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                continue
        drift += 1
        print("ずれ:" if "--check" in argv else "書いた:", os.path.relpath(path, ROOT))
        if "--check" not in argv:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
    return 1 if drift and "--check" in argv else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
