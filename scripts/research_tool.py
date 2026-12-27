#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""市場リサーチの入口（/research・/en/research）の「月と管区を選んで見る」（2026-12-27）。

中島さん 2026-12-27「NotePC考えると、左にメニューがあったほうが良くない。縦だと狭いよね。…切り替えながら結果見るから重要」
「役割分けたほうがスッキリするよね」＝市場リサーチは市場の値段（円・%・MW）、売上ラボは1基の額。
図5つは毎月、作業域の column56/台本/c56build.py（market_tool.py）が scripts/data/research_tool.json に書く。ここは並べ方だけを持ち、
build_reports.py が入口の頁に入れる（月の図だけを替える時は `python3 scripts/research_tool.py put`）。左＝見る物・管区・月・値段（スマホは下からの引き出し）、右＝選んだ図を1枚。動きは /research-tool.js。
JavaScript が動かない時は、最新の月の図が5つとも縦に並ぶ。JSON が無ければ何も出さない。
守る線（公開リポジトリ・O16-19）: 公表データの集計だけ。1基の額（万円）は置かない。"""
from __future__ import annotations  # launchd・CI の python3 は 3.9

import json
import os
import re
import sys

import sim_earn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "scripts", "data", "research_tool.json")
JS = "research-tool.js"
PAGES = {"ja": "research/index.html", "en": "en/research/index.html"}
MARK = ("<!--RT-->", "<!--/RT-->")      # 道具の区画（毎月 put が中だけを替える）
VIEWS = (  # (図の id, 効く組)
    ("f56-room2", "ym"), ("f56-cap", "all"), ("f56-bought", "area ym x"), ("f56-boughth", "area ym x"), ("f56-bundle", "area ym"))
W = {
    "ja": {"h": "月と管区を選んで見る", "lead": "左で選ぶと、右の図がその場で替わります。", "view": "見る物", "area": "管区", "ym": "月", "x": "申し込む値段",
           "name": ("買う量と売りたい量", "上限の値段なら", "いくらなら", "何時なら", "まとめた申し込み"),
           "all": "この図は、東京・中部・九州の全部の月を1枚で見る物です。月と管区は選びません。",
           "card": ("月と管区を選んで見る", "（毎月更新）", "待機の買う量と売りたい量、いくらなら・何時なら買われたか、まとめた申し込みの割合。月と管区を選ぶと、図がその場で替わります。", "選んで見る")},
    "en": {"h": "Choose a month and an area", "lead": "Pick on the left and the chart on the right changes at once.", "view": "Chart", "area": "Area", "ym": "Month", "x": "Offer price",
           "name": ("Amount to buy and offered", "At the price cap", "At what price", "At what hour", "Bundled offers"),
           "all": "This chart shows every month for Tokyo, Chubu and Kyushu at once, so there is no month or area to choose.",
           "card": ("Choose a month and an area", "(updated monthly)", "How much standby is bought and offered, at what price and hour it is bought, and the share of bundled offers. Pick a month and an area and the chart changes at once.", "Open the charts")},
}
esc = sim_earn.esc

CSS = """
/* 月と管区を選んで見る（左の板と右の図が入る幅は、売上ラボ・見通しと同じ） */
#tool{padding-top:16px;scroll-margin-top:40px}
#tool .container{box-sizing:border-box!important;width:min(1528px,calc(100vw - 32px))!important;max-width:none!important;padding:0!important;margin:0 auto!important}
#tool .rt-h{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 14px;margin:0 0 8px}
#tool .rt-h h2{margin:0;font-size:22px;line-height:1.4}
#tool .rt-lead{margin:0;font-size:.92rem;line-height:1.6;color:#24304A}
#tool .rs-tool{scroll-margin-top:60px;font-family:var(--m-cjk)}
html:not(.sim-on) #tool .sim-panel,html:not(.rt-on) #tool .rt-lead{display:none}
.rt-on #tool .sim-panel{display:none}
.rt-on #tool .rt-v:not(.on){display:none}
#tool figure.c56fig{width:auto!important;max-width:none;margin:0;padding:0;transform:none;background:none;border:0;scroll-margin-top:60px}
#tool .c56cap{margin:0 0 4px;font-size:12px;line-height:1.5;color:#4A5568}
#tool .c56cap b{display:block;margin:0;font-size:17px;line-height:1.45;color:#0B1530}
#tool .c56cap .ss{display:block}
#tool .c56w,#tool .c56n{margin:0 auto}
#tool :is(.c56w,.c56n)>svg{display:block;width:100%;height:auto;background:#fff;border:1px solid #E3E8F2;border-radius:8px;box-sizing:border-box}
#tool .c56n{display:none}
#tool .c56fig :is(.c56ft,.cv,.be,.ro){max-width:1000px}
#tool .c56fig .lg{margin:2px 2px 4px}
#tool .rt-say{max-width:1000px;margin-top:14px}
#tool .rt-say :is(h3,h4){margin:16px 0 4px;padding:0;border:0;font-size:1.05rem;line-height:1.55;color:#0B1530;font-weight:800}
#tool .rt-say p{margin:6px 0 0;font-size:.95rem;line-height:1.85;color:#24304A}
#tool .rt-say .c56own{background:#E3F6EC;border-left:4px solid #0F7A52;padding:10px 14px;border-radius:0 8px 8px 0;margin-top:12px}
#tool .rt-v+.rt-v{margin-top:44px}
.rt-on #tool .rt-v+.rt-v{margin-top:0}
#tool .sim-g[hidden]{display:none}
#tool .rt-all{margin:0;font-size:13px;line-height:1.6;color:#24304A}
#tool .sim-bd .rt-views{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px;background:none}
#tool .sim-bd .rt-views>button{margin:0;padding:2px;border-radius:8px;line-height:1.25;white-space:nowrap;letter-spacing:-.02em}
#tool .sim-bd .sim-month select{flex:1 1 auto;min-width:0;min-height:36px;margin:0 -2px;padding:0 4px;border:1.5px solid var(--sim-line);border-radius:0;background-color:#fff;color:var(--sim-navy);font-size:14.5px;font-weight:800;text-align:center;text-align-last:center}
#tool .sim-bd .rt-views>button:first-child,#tool .sim-bd .rt-areas>button:nth-child(10){grid-column:1/-1}
#tool .sim-bd .sim-range{min-height:36px;gap:8px}
#tool .sim-bd .sim-range input{flex:1 1 120px;min-width:90px;height:36px}
#tool .sim-bd .sim-range output{min-width:3.9em;padding:4px 6px;font-size:16px}
@media(min-width:768px) and (max-width:1023px){#tool .sim-bd .rt-views>button{font-size:12px;letter-spacing:-.05em}}
@media(min-width:601px){
/* 背の高い図は、選ぶ所と一緒に1画面に入る幅まで（--ar＝図の横÷縦） */
#tool .c56w{max-width:calc(max(var(--rt-min,440px),100vh - var(--rt-used,170px)) * var(--ar,2))}
#tool [data-v="f56-bought"]{--rt-used:262px;--rt-min:330px}
#tool [data-v="f56-bought"] .st>div{padding:4px 14px}
#tool [data-v="f56-bought"] .st span{display:inline-block;margin-right:10px}
#tool [data-v="f56-bought"] .st strong{font-size:22px}
}
@media(max-width:600px){#tool .c56w{display:none}#tool .c56n{display:block}#tool .c56n svg{max-width:420px;margin:0 auto}#tool .c56cap b{font-size:15.5px}}
"""
ON = "document.documentElement.classList.add('sim-on','rt-on')"
OFF = "document.documentElement.classList.remove('sim-on','rt-on')"


def data(lang):
    if not os.path.isfile(DATA) or not os.path.isfile(os.path.join(ROOT, JS)):
        return []
    with open(DATA, encoding="utf-8") as fh:
        return [x for x in json.load(fh).get(lang) or [] if x.get("html")]


def split(t):
    """1つの図の材料 → (図, 前後の文)。文の見出しは h3 に揃える。"""
    a, z = t.index("<figure"), t.index("</figure>") + len("</figure>")
    say = (t[:a] + t[z:]).strip()
    say = re.sub(r"<h2[^>]*>(.*?)</h2>", r"<h3>\1</h3>", say, flags=re.S)
    say = re.sub(r'<h3 class="c56msg"[^>]*>(.*?)</h3>', r"<h3>\1</h3>", say, flags=re.S)
    return re.sub(r"</b>[　 ]+<span>", "</b><span>", t[a:z], count=1), say


def ratio(fig):
    m = re.search(r'<div class="c56w">\s*<svg[^>]*viewBox="0 0 ([\d.]+) ([\d.]+)"', fig)
    return float(m.group(1)) / float(m.group(2)) if m else 2.0


def card(lang):
    """入口の頭の札（3枚目）。"""
    if not data(lang):
        return ""
    t, s, d, go = W[lang]["card"]
    return ('<li><a class="rs-card" href="%s/research#tool"><b><span class="nb">%s</span> <span class="nb">%s</span></b><span>%s</span><em>%s &rarr;</em></a></li>'
            % ("" if lang == "ja" else "/en", esc(t), esc(s), esc(d), esc(go)))


def head(lang):
    """頁の head の終わりに足す字（無ければ空）。"""
    if not data(lang):
        return ""
    return '<link rel="stylesheet" href="%s">\n<script>%s</script>\n' % (sim_earn.ver("sim.css"), ON)


def section(lang):
    """段そのもの（無ければ空）。"""
    got = {x["id"]: x["html"] for x in data(lang)}
    if not got:
        return ""
    w, views = W[lang], [(i, use, n) for (i, use), n in zip(VIEWS, W[lang]["name"]) if i in got]
    g = lambda k, lab, inner, hide=False: '<div class="sim-g" data-rt="%s"%s>%s%s</div>' % (k, " hidden" if hide else "", sim_earn.lb(lab) if lab else "", inner)  # noqa: E731
    btn = "".join('<button type="button" data-v="%s" data-use="%s" aria-pressed="%s"><span class="t">%s</span></button>' % (i, use, "true" if k == 0 else "false", esc(n))
                  for k, (i, use, n) in enumerate(views))
    sw = sim_earn.W[lang]
    inner = (g("view", w["view"], '<div class="sim-seg rt-views" role="group" aria-label="%s">%s</div>' % (esc(w["view"]), btn))
             + g("ym", w["ym"], '<div class="sim-month"><button type="button" class="sim-prev" aria-label="%s">◀</button><select class="rt-ym" aria-label="%s"></select>'
                 '<button type="button" class="sim-next" aria-label="%s">▶</button></div>' % (esc(sw["prev"]), esc(w["ym"]), esc(sw["next"])))
             + g("area", w["area"], '<div class="sim-seg sim-areas rt-areas" role="group" aria-label="%s"></div>' % esc(w["area"]), True)
             + g("x", w["x"], '<div class="sim-range"><input type="range" class="rt-x" aria-label="%s"><output></output></div>' % esc(w["x"]), True)
             + g("all", "", '<p class="rt-all">%s</p>' % esc(w["all"]), True))
    board = sim_earn.board(lang, inner)
    vs = []
    for k, (i, use, n) in enumerate(views):
        fig, say = split(got[i])
        vs.append('<div class="rt-v%s" data-v="%s" style="--ar:%.3f">%s<div class="rt-say">%s</div></div>' % (" on" if k == 0 else "", i, ratio(fig), fig, say))
    return MARK[0] + """
<section class="md" id="tool"><div class="container">
  <div class="rt-h"><h2 class="md-h">%s</h2><p class="rt-lead">%s</p></div>
  <div class="sim-w sim-page rs-tool">%s<div class="sim-res">
%s
</div></div>
</div></section>
<script src="%s" onerror="%s"></script>
<script src="%s" onerror="%s"></script>
""" % (esc(w["h"]), esc(w["lead"]), board, "\n".join(vs), sim_earn.ver("sim.js"), OFF, sim_earn.ver(JS), OFF) + MARK[1] + "\n"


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
        t = s[:a] + new + s[z + len(MARK[1]):]
        if t != s:
            out.append(rel)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(t)
    return out


if __name__ == "__main__":
    if sys.argv[1:] != ["put"]:
        sys.exit("使い方: python3 scripts/research_tool.py put")
    print("入口の道具を替えた頁: " + (", ".join(put()) or "なし（最新）"))
