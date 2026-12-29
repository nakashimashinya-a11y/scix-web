#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""市場リサーチの入口（/research・/en/research）の「過去の月を選んで見る」（2026-12-27）。

中島さん 2026-12-27「もっとシンプルにして」「役割分けたほうがスッキリするよね」＝市場リサーチは市場の値段（円・%・MW）、売上ラボは1基の額。
入口の札（#tool）を押した時に開く。開くと、左の列＝行き先3つと、見る物5つ・月・管区（・申し込む値段）、右＝図を1枚。図の下は1文だけで、残りの説明は「この図の説明を読む ＋」に畳む。
図5つは毎月、作業域の column56/台本/c56build.py（market_tool.py）が scripts/data/research_tool.json に書く。ここは並べ方だけを持ち、
build_reports.py が入口の頁に入れる（月の図だけを替える時は `python3 scripts/research_tool.py put`）。動きは /research-tool.js・見た目は /research.css。
JavaScript が動かない時は、最新の月の図が5つとも縦に並ぶ。JSON が無ければ何も出さない。
守る線（公開リポジトリ・O16-19）: 公表データの集計だけ。1基の額（万円）は置かない。"""
from __future__ import annotations  # launchd・CI の python3 は 3.9

import json
import os
import re
import sys

import eprx_credit
import flash_top
import sim_earn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "scripts", "data", "research_tool.json")
JS = "research-tool.js"
PAGES = {"ja": "research/index.html", "en": "en/research/index.html"}
MARK = ("<!--RT-->", "<!--/RT-->")      # 道具の区画（毎月 put が中だけを替える）
VIEWS = (  # (図の id, 効く組)
    ("f56-room2", "ym"), ("f56-cap", "all"), ("f56-bought", "area ym x"), ("f56-boughth", "area ym x"), ("f56-bundle", "area ym"))
W = {
    "ja": {"h": "過去の月を選んで見る", "view": "見る物", "area": "管区", "ym": "月", "x": "値段", "read": "この図の説明を読む", "src": "出典: ",
           "name": ("買う量と売りたい量", "上限の値段なら", "いくらなら", "何時なら", "まとめた申し込み"),
           "all": "この図は、東京・中部・九州の全部の月を1枚で見る物です。月と管区は選びません。"},
    "en": {"h": "Choose a past month", "view": "Chart", "area": "Area", "ym": "Month", "x": "Price", "read": "Read about this chart", "src": "Source: ",
           "name": ("Amount to buy and offered", "At the price cap", "At what price", "At what hour", "Bundled offers"),
           "all": "This chart shows every month for Tokyo, Chubu and Kyushu at once, so there is no month or area to choose."},
}
esc = sim_earn.esc

ON = "(function(h){h.add('sim-on','rt-on');if(/^#(tool|f56-)/.test(location.hash))h.add('rt-open')})(document.documentElement.classList)"      # 印つきで来た人には、初めから開いた形で出す
OFF = "document.documentElement.classList.remove('sim-on','rt-on','rt-open')"


def data(lang):
    if not os.path.isfile(DATA) or not os.path.isfile(os.path.join(ROOT, JS)):
        return []
    with open(DATA, encoding="utf-8") as fh:
        return [x for x in json.load(fh).get(lang) or [] if x.get("html")]


def split(t):
    """1つの図の材料 → (図, 図の下の1文, 残りの説明)。1文は、材料の見出しに書いた読み取り（見出しが題だけの図は、頭の1文）。図の中の注も「残り」に回す。"""
    a, z = t.index("<figure"), t.index("</figure>") + len("</figure>")
    fig, say = re.sub(r"</b>[　 ]+<span>", "</b><span>", t[a:z], count=1), (t[:a] + t[z:]).strip()
    say = re.sub(r"<h2[^>]*>(.*?)</h2>", r"<h3>\1</h3>", say, flags=re.S)
    say = re.sub(r'<h3 class="c56msg"[^>]*>(.*?)</h3>', r"<h3>\1</h3>", say, flags=re.S)
    k = fig.index('<div class="c56n">')
    note = re.compile(r'(?s)<p class="cv[^"]*">.*?</p>|<details class="c56ftd[^"]*"[^>]*>.*?</details>|<p class="c56ft">.*?</p>')
    notes, fig = "".join(note.findall(fig[k:])), fig[:k] + note.sub("", fig[k:])
    heads = re.findall(r"(?s)<h[34][^>]*>(.*?)</h[34]>", say)
    msg = [h for h in heads if len(re.sub(r"<[^>]+>", "", h)) >= (22 if re.search(r"[ぁ-ん]", h) else 45)]
    if msg:
        one = msg[-1]
        say = re.sub(r"(?s)^<h[34][^>]*>%s</h[34]>\s*" % re.escape(one), "", say)
    else:
        q = re.search(r"(?s)<p[^>]*>(.*?)</p>", say)
        one = re.match(r"(?s).*?(?:。|[.](?=\s|$)|$)", q.group(1) if q else "").group(0)
    return fig, one, notes, say


def ratio(fig):
    m = re.search(r'<div class="c56w">\s*<svg[^>]*viewBox="0 0 ([\d.]+) ([\d.]+)"', fig)
    return float(m.group(1)) / float(m.group(2)) if m else 2.0


def head(lang):
    """頁の head の終わりに足す字（無ければ空）。"""
    if not data(lang):
        return ""
    return '<link rel="stylesheet" href="%s">\n<link rel="stylesheet" href="%s">\n<script>%s</script>\n' % (sim_earn.ver("sim.css"), sim_earn.ver("research.css"), ON)


def section(lang):
    """段そのもの（無ければ空）。"""
    got = {x["id"]: x["html"] for x in data(lang)}
    if not got:
        return ""
    w, views = W[lang], [(i, use, n) for (i, use), n in zip(VIEWS, W[lang]["name"]) if i in got]
    g = lambda k, lab, inner, hide=False, cls="": '<div class="pk sim-g%s" data-rt="%s"%s>%s%s</div>' % (cls, k, " hidden" if hide else "", sim_earn.lb(lab) if lab else "", inner)  # noqa: E731
    btn = "".join('<button type="button" data-v="%s" data-use="%s" aria-pressed="%s">%s</button>' % (i, use, "true" if k == 0 else "false", esc(n)) for k, (i, use, n) in enumerate(views))
    sw = sim_earn.W[lang]
    pick = sim_earn.picks(
        g("view", w["view"], '<div class="sim-ch rt-views" role="group" aria-label="%s">%s</div>' % (esc(w["view"]), btn))
        + g("ym", w["ym"], '<div class="sim-month"><button type="button" class="sim-prev" aria-label="%s">◀</button><select class="rt-ym" aria-label="%s"></select>'
            '<button type="button" class="sim-next" aria-label="%s">▶</button></div>' % (esc(sw["prev"]), esc(w["ym"]), esc(sw["next"])), cls=" in")
        + g("area", w["area"], '<div class="sim-seg sim-areas rt-areas" role="group" aria-label="%s"></div>' % esc(w["area"]), True)
        + g("x", w["x"], '<div class="rt-xs"><input type="range" class="rt-x" aria-label="%s"><output></output></div>' % esc(w["x"]), True, " in")
        + g("all", "", '<p class="rt-all">%s</p>' % esc(w["all"]), True))
    vs = []
    for k, (i, use, n) in enumerate(views):
        fig, one, notes, say = split(got[i])
        end = re.search(r'<div class="tip"|<p class="sr"', fig).start()      # 図の台本が、読み込みの時に中の字を探す＝台本より前に置く
        vs.append('<div class="rt-v%s" data-v="%s" style="--ar:%.3f">%s</div>' % (" on" if k == 0 else "", i, ratio(fig), fig[:end] + (
            '<p class="rt-one">%s</p><details class="sim-read rt-say"><summary>%s</summary>%s%s</details><p class="rt-src">%s%s</p>\n' % (
                one, esc(w["read"]), say, notes, esc(w["src"]), esc(eprx_credit.credit(lang)))) + fig[end:]))
    return MARK[0] + """
%s
<section class="md" id="tool"><div class="container">
  <div class="sim-rd rs-tool">%s
  <h2 class="md-h">%s</h2>
  <div class="rt-vs">
%s
</div></div>
</div></section>
<script src="%s" onerror="%s"></script>
<script src="%s" onerror="%s"></script>
""" % (flash_top.rail(lang, 2), pick, esc(w["h"]), "\n".join(vs), sim_earn.ver("sim.js"), OFF, sim_earn.ver(JS), OFF) + MARK[1] + "\n"


def put():
    """毎月の回と、取れた月をその日に入れる回が、入口の2頁の道具の区画だけを替える（頁の残りは build_reports.py の持ち場）。→ 替わった頁。"""
    out = []
    for lang, rel in PAGES.items():
        p = os.path.join(ROOT, rel)
        with open(p, encoding="utf-8") as fh:
            s = fh.read()
        a, z = s.find(MARK[0]), s.find(MARK[1])
        new = section(lang).rstrip("\n")
        if a < 0 or z < a or s.count(MARK[0]) != 1 or not new:
            raise SystemExit("%s に道具の区画の印が1つに決まらないか、図の材料が無い（先に scripts/build_reports.py）" % rel)
        t = eprx_credit.with_terms_file(rel, s[:a] + new + s[z + len(MARK[1]):])   # 取引所の免責事項（決まった出典の字がある頁だけ）
        if t != s:
            out.append(rel)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(t)
    return out


if __name__ == "__main__":
    if sys.argv[1:] != ["put"]:
        sys.exit("使い方: python3 scripts/research_tool.py put")
    print("入口の道具を替えた頁: " + (", ".join(put()) or "なし（最新）"))
