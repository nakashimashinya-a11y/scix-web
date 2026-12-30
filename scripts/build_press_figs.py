#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""引用・転載ガイド（/press・/en/press）の図・CSV・貼るコードを、今の記事から作る。

なぜ: 図の PNG と CSV を手で置いていたので、記事を作り直した後も、2026年8月までの値段の図と、1つ前の年度の容量市場の表を配っていた（2026-12-30）。
何から: 図＝記事（column-*.html・en/column-*.html）の中の SVG（FIGS の表）。CSV＝研究の頁が毎月作り直す /research/data/*.csv（ここでは作らず、つなぐだけ）。
書く所: img/press/<名>.png（日本語）・<名>-en.png（英語）と、press.html・en/press.html の「<!-- PRESS:… -->」の間。最終更新日は、中身が変わった時だけ今日にする。

    python3 scripts/build_press_figs.py            # 図と頁を書く（Google Chrome で SVG を2倍の PNG にする）
    python3 scripts/build_press_figs.py --check    # 記事の図と、配っている図・頁がずれていれば 1（書かない・Chrome は使わない）
記事の図を直したら（コラムの月の回も）、同じ PR でこれを1回流す。前と同じ図は作り直さない（scripts/data/press_figs.json に、元の SVG の印を控える）。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import datetime as dt
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import eprx_credit  # noqa: E402  取引所（EPRX）の決まった出典の字（貼るコードは頁の外へ出るので、出典と加工した旨の2つ）
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
MARK = os.path.join(ROOT, "scripts/data/press_figs.json")
BASE = "https://www.scix.co.jp"
# 中身の違う図に替える時は PNG の名も替える（前の名は、よそのサイトに貼られているので残す）。
# (記事, 記事の何番目の図, PNG の名, 種類 pub=公表データの集計／obs=当社の観測)
FIGS = [("column-price-cap", 1, "price-cap-steps", "pub"), ("column-area-data", 1, "area-data-fig1", "pub"), ("column-area-data", 3, "area-data-fig3", "pub"),
        ("column-project-price", 1, "project-price-fig1", "obs"), ("column-project-price", 2, "project-price-fig2", "obs")]
CSVS = [("jepx-spot-monthly.csv", "jepx"), ("capacity-main-auction.csv", "capacity"), ("long-term-decarbonization-auction.csv", "long-term")]
T = {
    "ja": {"page": "press.html", "pre": "", "suf": "", "art": "記事", "png": "PNG を開く", "src": "出典: サイエンスエックス株式会社『%s』", "obs": "当社の観測", "pub": "公表データの当社集計", "eprx": eprx_credit.both("ja"), "sep": " ── ",
           "csv_h": "<strong>市場の数字の表（CSV）</strong> ── 毎月、新しい月を足して作り直します。", "csv_t": "（CSV・出典つき）",
           "csv": {"jepx": "卸電力市場（JEPX）の値段 ― 月ごと・管区ごと", "capacity": "容量市場メインオークションの管区ごとの値段 ― 全部の年度", "long-term": "長期脱炭素電源オークションの約定した容量 ― 年度ごと"},
           "csv_more": '図で見る時は<a target="_top" href="/research/data">市場データ</a>、需給調整市場の月ごとの数字は<a target="_top" href="/research/">市場ノートの月の号</a>へ。', "fig_h": "（PNG・2倍の大きさ）", "upd": ("最終更新日：", "%d年%d月%d日")},
    "en": {"page": "en/press.html", "pre": "/en", "suf": "-en", "art": "article", "png": "Open PNG", "src": "Source: Science X Inc., “%s”", "obs": "ScienceX observation", "pub": "ScienceX tabulation of published data", "eprx": eprx_credit.both("en"), "sep": " ── ",
           "csv_h": "<strong>Market figures (CSV)</strong> ── rebuilt every month with the newest month added.", "csv_t": " (CSV with sources; column names are in Japanese)",
           "csv": {"jepx": "Wholesale prices (JEPX) by month and area", "capacity": "Capacity market main-auction prices by area, all delivery years", "long-term": "Long-term decarbonization auction: awarded capacity by year"},
           "csv_more": 'For charts, see <a target="_top" href="/en/research/data">Market data</a>; for monthly balancing-market figures, see the <a target="_top" href="/en/research/">monthly issues</a>.', "fig_h": " (PNG, 2x)", "upd": ("Last updated: ", None)},
}


def rd(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def plain(s):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s))).strip()


def fig(lang, art, n):
    t = rd("%s%s.html" % ("en/" if lang == "en" else "", art))
    h1 = plain(re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S).group(1))
    m = [x for x in re.findall(r"<figure[^>]*>.*?</figure>", t, re.S) if "<figcaption" in x and "c57w" in x][n - 1]
    cap = plain(re.search(r"<figcaption[^>]*>(.*?)</figcaption>", m, re.S).group(1))
    svg = re.search(r'<div class="c57w">\s*(<svg.*?</svg>)', m, re.S).group(1)
    return {"h1": h1, "cap": re.sub(r"^(図|Figure )\s*\d+[\s　]*", "", cap), "svg": svg, "label": html.unescape(re.search(r'aria-label="([^"]*)"', svg).group(1)),
            "wh": tuple(int(float(x)) for x in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups()), "url": "%s%s/%s" % (BASE, "/en" if lang == "en" else "", art), "path": "%s/%s" % ("/en" if lang == "en" else "", art)}


def shot(svg, wh, out):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "fig." + "html")
        with open(p, "w", encoding="utf-8") as f:
            f.write('<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#fff}svg{display:block;width:%dpx;height:%dpx}</style>%s' % (wh[0], wh[1], svg))
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--user-data-dir=" + os.path.join(d, "u"), "--force-device-scale-factor=2",
                        "--window-size=%d,%d" % wh, "--screenshot=" + out, "file://" + p], check=True, capture_output=True, timeout=90)


def blocks(lang, figs):
    t = T[lang]
    e = lambda s: html.escape(s, quote=True)
    L = ["<p>%s</p>" % t["csv_h"], "<ul>"]
    L += ['  <li><a href="/research/data/%s" download>%s</a>%s</li>' % (f, t["csv"][k], t["csv_t"]) for f, k in CSVS]
    L += ["</ul>", "<p>%s</p>" % t["csv_more"]]
    emb, last = [], None
    for (art, n, name, kind), f in figs:
        if art != last:
            L.append('<p style="margin-top:20px"><strong>%s</strong>%s<a target="_top" href="%s">%s</a>%s</p>' % (e(f["h1"]), t["sep"], f["path"], t["art"], t["fig_h"]))
            last = art
        img, why = "/img/press/%s%s.png" % (name, t["suf"]), t[kind]
        L.append('<div class="press-fig"><a href="%s" target="_blank" rel="noopener"><img src="%s" alt="%s" loading="lazy" width="360" height="%d"></a><p><strong>%s</strong>%s<br><a href="%s" target="_blank" rel="noopener">%s</a></p></div>'
                 % (img, img, e(f["label"]), round(360 * f["wh"][1] / f["wh"][0]), e(f["cap"]), why, img, t["png"]))
        code = '<a href="%s"><img src="%s%s" alt="%s" style="max-width:100%%;height:auto"></a><br><small>%s <a href="%s">%s</a>%s</small>' % (f["url"], BASE, img, e(f["cap"]), t["src"] % e(f["h1"]), f["url"], f["url"], "<br>" + t["eprx"] if kind == "pub" else "")
        emb += ['<p style="margin:10px 0 2px"><strong>%s</strong></p>' % e(f["cap"]), '<code class="press-embed">%s</code>' % html.escape(code, quote=False)]
    ind = lambda x: "\n".join("      " + y for y in x)
    return {"figs": ind(L), "embed": ind(emb)}


def main():
    check = "--check" in sys.argv
    old = json.loads(rd("scripts/data/press_figs.json")) if os.path.exists(MARK) else {}
    new, bad, jobs = {}, [], []
    for lang, t in T.items():
        figs = [(x, fig(lang, x[0], x[1])) for x in FIGS]
        for (art, n, name, _), f in figs:
            png = "img/press/%s%s.png" % (name, t["suf"])
            new[png] = hashlib.sha256(f["svg"].encode()).hexdigest()[:16]
            if old.get(png) != new[png] or not os.path.exists(os.path.join(ROOT, png)):
                bad.append("図が記事とずれている: %s（%s の図%d）" % (png, art, n))
                if not check:
                    jobs.append((f["svg"], f["wh"], os.path.join(ROOT, png)))
        s = p = rd(t["page"])
        for k, v in blocks(lang, figs).items():
            s, c = re.subn(r"(<!-- PRESS:%s -->\n).*?(\n\s*<!-- /PRESS:%s -->)" % (k, k), lambda m: m.group(1) + v + m.group(2), s, flags=re.S)
            if c != 1:
                raise SystemExit("%s に PRESS:%s の区画が無い" % (t["page"], k))
        if s != p:
            bad.append("頁が記事とずれている: %s" % t["page"])
            if not check:
                d = dt.date.today()
                day = "%d年%d月%d日" % (d.year, d.month, d.day) if lang == "ja" else d.strftime("%B ") + "%d, %d" % (d.day, d.year)
                s = re.sub(re.escape(t["upd"][0]) + r"(?:\d{4}年\d+月\d+日|[A-Z][a-z]+ \d+, \d{4})", t["upd"][0] + day, s)
                with open(os.path.join(ROOT, t["page"]), "w", encoding="utf-8") as fh:
                    fh.write(s)
    if not check:
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(lambda j: shot(*j), jobs))
        with open(MARK, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(new, ensure_ascii=False, indent=1) + "\n")
    print("\n".join(bad) if bad else "引用ガイドの図と頁は、今の記事のとおり（図 %d 枚）" % len(new))
    return 1 if check and bad else 0


if __name__ == "__main__":
    sys.exit(main())
