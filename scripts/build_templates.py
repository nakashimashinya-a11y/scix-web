#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「書式・手引き」の棚（/templates）と、書式1つ（1式）ごとの頁（/template-<名>）を、文のデータから作る。

足し方（3行）:
  1. ファイルを files/forms/ に置く。
  2. scripts/data/templates/template-<名>.md を1つ足す（who＝だれの棚に出すか・card＝札の1行・@files＝落とす物）。
  3. python3 scripts/build_templates.py を回す（棚の札・頁・sitemap・まとめて落とす zip ができる）→ python3 scripts/build_llms_txt.py
中身の無い棚（who に当たる書式が無い組）は出さない＝「作成中」「近日公開」は書かない。

    python3 scripts/build_templates.py          # 書く
    python3 scripts/build_templates.py --check  # 書かずに、ずれ・決まりに触れた所・無いファイルを見る（あれば 1）

2026-12-25 中島「このテンプレート集は多分実務で使うからコラムとは別だよね。どうホームページにする？」→「作って」・
「事業者、購入者、自治体、建設会社に必要な書式を全部用意しよう」。書式は日本語だけなので、英語・中国語の頁は作らず、英中のメニューからも結ばない。
本文の書式（段落・並び・表・リンク）は build_guides.py と同じ。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import glob
import html
import io
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_guides as G  # noqa: E402
import build_ga_tag as ga_tag  # noqa: E402
import build_template_thumbs as TH  # noqa: E402
import check_office_files as CO  # noqa: E402

DATA = os.path.join(ROOT, "scripts", "data", "templates")
BASE = G.BASE
HUB = "/templates"
KIND = {".docx": "Word", ".xlsx": "Excel", ".pdf": "PDF", ".zip": "まとめて（zip）"}
NOTE = ("この書式は、だれでも無料で使えます。自分の会社に合わせて直して使ってください。法律の助言ではないので、"
        "使う前に、弁護士など専門の方と、市町村や電力会社の窓口で確かめてください。使った結果について、当社は責任を負えません。")
e = lambda s: html.escape(s, quote=True)  # noqa: E731

CSS = """
.tp-wrap{max-width:1072px;margin:0 auto;padding:40px 24px 72px}
.tp-wrap h2{scroll-margin-top:84px}
html[data-side=form][data-page="/templates"]{--art:url(/img/forms/hero.webp)}
@media(min-width:1100px){html[data-page="/templates"] body .article-header:not(.x-top)::before{width:clamp(300px,29vw,400px)!important;height:94%!important}html[data-page="/templates"] body .article-header.fit-tight:not(.x-top)::before{display:block!important}html[data-page="/templates"] .article-header .header-desc{max-width:540px!important;text-wrap:pretty}}
.tp-q{margin:0 0 14px;font-size:21px;font-weight:900;line-height:1.5;color:#0B1530}
.tp-who{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:0 0 14px;padding:0;list-style:none}
.tp-who li{margin:0;padding:0;list-style:none}
.tp-who button{display:flex;flex-direction:column;align-items:center;width:100%;height:100%;padding:14px 12px 16px;border:2px solid #DCE3EF;border-radius:20px;background:#fff;color:#1F2A48;font:inherit;text-align:center;cursor:pointer;transition:border-color .15s,box-shadow .15s,transform .15s}
.tp-who button:hover{border-color:var(--acc);box-shadow:0 8px 20px rgba(31,42,72,.10);transform:translateY(-2px)}
.tp-who button[aria-pressed=true]{border-color:var(--acc-2);background:var(--acc-soft);box-shadow:0 0 0 2px var(--acc-2) inset}
.tp-who img{width:92px;height:92px}
.tp-who b{display:block;margin:8px 0 2px;font-size:16.5px;font-weight:900;line-height:1.4;color:#0B1530}
.tp-who span{display:block;font-size:13px;line-height:1.6;color:#4A5568}
.tp-find{display:flex;flex-wrap:wrap;align-items:center;gap:10px 16px;margin:0 0 34px}
.tp-find input{flex:1 1 320px;min-width:0;height:50px;padding:0 18px;border:2px solid #C9D2E3;border-radius:999px;background:#fff;color:#0B1530;font:inherit;font-size:16px}
.tp-find input:focus{outline:0;border-color:var(--acc-2);box-shadow:0 0 0 3px var(--acc-soft)}
.tp-now{margin:0;font-size:14.5px;font-weight:700;color:#1F2A48}
.tp-clear{padding:8px 16px;border:1px solid #C9D2E3;border-radius:999px;background:#fff;color:var(--acc-2);font:inherit;font-size:14px;font-weight:800;cursor:pointer}
.tp-wrap [hidden]{display:none!important}
.tp-dan h2,.tp-dan p,.tp-who span{word-break:auto-phrase;text-wrap:balance}
.tp-road{margin:0;padding:0;list-style:none}
.tp-road>li{position:relative;display:grid;grid-template-columns:232px minmax(0,1fr);gap:28px;margin:0;padding:0 0 32px;list-style:none}
.tp-road>li::before{content:"";position:absolute;left:115px;top:20px;bottom:0;width:0;border-left:4px dotted #A9D8DF}
.tp-road>li.last::before{display:none}
.tp-dan{position:relative;align-self:start;padding:0 0 8px;background:var(--m-bg,#FFFCF5);text-align:center}
.tp-dan img{display:block;width:232px;height:auto;margin:0 auto}
.tp-dan i{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;margin:0 0 4px;border-radius:50%;background:var(--acc-2);color:#fff;font-style:normal;font-size:17px;font-weight:900;line-height:1}
.tp-dan h2{margin:0!important;padding:0!important;border:0!important;font-size:19px!important;line-height:1.45!important;color:#0B1530}
.tp-dan h2::before,.tp-dan h2::after{display:none!important}
.tp-dan p{margin:4px 0 0;font-size:13.5px;line-height:1.7;color:#4A5568}
.tp-sets{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-content:start}
.tp-set{display:flex;flex-direction:column;padding:18px 18px 16px;border:1px solid #DCE3EF;border-radius:20px;background:#fff;color:#1F2A48;text-decoration:none;box-shadow:0 4px 14px rgba(31,42,72,.05);transition:border-color .15s,box-shadow .15s,transform .15s}
.tp-set:hover{border-color:var(--acc);box-shadow:0 12px 26px rgba(31,42,72,.13);transform:translateY(-2px)}
.tp-set.wide{grid-column:1/-1}
.tp-top{display:flex;align-items:baseline;justify-content:space-between;gap:12px}
.tp-top b{font-size:18px;font-weight:900;line-height:1.45;color:#0B1530}
.tp-top em{flex:0 0 auto;font-style:normal;font-size:14px;font-weight:800;color:var(--acc-2)}
.tp-top em strong{font-size:22px;font-weight:900}
.tp-pics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:12px 0 0}
.tp-set.wide .tp-pics{grid-template-columns:repeat(6,minmax(0,1fr))}
.tp-pic{display:flex;flex-direction:column;min-width:0}
.tp-set:not(.wide) .tp-pic:nth-child(n+4){display:none}
.tp-pg{position:relative;display:block;overflow:hidden;aspect-ratio:1/1.18;border:1px solid #D3DBE8;border-radius:8px;background:#fff}
.tp-pg img{display:block;width:100%;height:100%;object-fit:cover;object-position:left top}
.tp-pg u{position:absolute;right:5px;bottom:5px;padding:1px 7px;border-radius:5px;background:#1D4ED8;color:#fff;font-size:11.5px;font-weight:800;line-height:1.6;text-decoration:none}
.tp-pg u.x{background:#0F7A52}
.tp-pic small{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;margin:6px 0 0;font-size:12.5px;line-height:1.5;color:#24304A}
.tp-foot{display:flex;align-items:center;justify-content:space-between;gap:8px 12px;margin-top:auto;padding-top:12px}
.tp-foot span{flex:1 1 0;min-width:0;font-size:12.5px;line-height:1.5;color:#667085}
.tp-foot strong{flex:0 0 auto;white-space:nowrap;padding:6px 14px;border-radius:999px;background:var(--acc-soft);color:var(--acc-2);font-size:14px;font-weight:800;line-height:1.5}
.tp-set:hover .tp-foot strong{background:var(--acc-2);color:#fff}
.tp-read{grid-column:1/-1;margin:0;font-size:14px;line-height:1.8;color:#4A5568}
.tp-read a{color:var(--acc-2);font-weight:700}
.tp-names{margin:0 0 8px;border:1px solid #DCE3EF;border-radius:20px;background:#fff}
.tp-names summary{padding:16px 22px;font-size:16.5px;font-weight:900;line-height:1.6;color:#0B1530;cursor:pointer}
.tp-all{columns:2;column-gap:36px;margin:0;padding:4px 22px 18px}
.tp-all>div{break-inside:avoid;margin:0 0 22px}
.tp-all b{font-size:15.5px;font-weight:800;line-height:1.6}
.tp-all b a{color:#0B1530;text-decoration:none}
.tp-all ul{margin:4px 0 0;padding:0;list-style:none}
.tp-all li{display:flex;justify-content:space-between;gap:12px;margin:0;padding:6px 0;border-top:1px solid #E8EDF5;font-size:14.5px;line-height:1.6;list-style:none}
.tp-all li a{color:#1F2A48;text-decoration:none}
.tp-all a:hover{text-decoration:underline}
.tp-all li i{flex:0 0 auto;font-style:normal;font-size:12.5px;font-weight:800;color:#1D4ED8}
.tp-all li i.x{color:#0F7A52}
.tp-none{margin:0 0 24px;padding:18px 22px;border-radius:16px;background:var(--acc-soft);font-size:15px;line-height:1.8}
.tp-dl{margin:0 0 32px;padding:0;list-style:none;border:1px solid #DCE3EF;border-radius:16px;background:#fff;overflow:hidden}
.tp-dl li{margin:0;padding:0;list-style:none;border-top:1px solid #E8EDF5}
.tp-dl li:first-child{border-top:0}
.article-body .tp-dl a{display:grid;grid-template-columns:76px 62px minmax(0,1fr) auto;gap:4px 16px;align-items:center;padding:12px 18px;border:0;color:#1F2A48;text-decoration:none}
.article-body .tp-dl a:hover{background:var(--acc-soft)}
.article-body .tp-dl .tp-pg{width:76px}
.article-body .tp-dl .tp-pg img{margin:0;border-radius:0;box-shadow:none}
.article-body .tp-dl .tp-zip{display:flex;align-items:center;justify-content:center;border:0;background:var(--acc-soft);aspect-ratio:auto;height:54px;font-size:26px}
.tp-kind{padding:3px 0;border-radius:6px;background:#EAF1FF;color:#1D4ED8;font-size:12.5px;font-weight:800;text-align:center;line-height:1.5}
.tp-kind.x{background:#E3F6EC;color:#0F7A52}
.tp-kind.z{background:#1F2A48;color:#fff}
.tp-dl b{display:block;font-size:15.5px;font-weight:800;line-height:1.5;color:#0B1530}
.tp-dl small{display:block;font-size:13.5px;font-weight:400;line-height:1.6;color:#4A5568}
.tp-go{font-size:13.5px;font-weight:800;color:var(--acc-2);white-space:nowrap}
.tp-note{margin:40px 0 0;font-size:13.5px;line-height:1.85;color:#4A5568}
.tp-more{margin:36px 0 0;padding:18px 22px;border-radius:16px;background:var(--acc-soft);font-size:15px;line-height:1.9}
.tp-more a{color:var(--acc-2);font-weight:700}
@media(max-width:1000px){.tp-set.wide .tp-pics{grid-template-columns:repeat(4,minmax(0,1fr))}.tp-set.wide .tp-pic:nth-child(n+5){display:none}}
@media(max-width:860px){.tp-who{grid-template-columns:repeat(2,minmax(0,1fr))}.tp-road>li{grid-template-columns:minmax(0,1fr);gap:14px}.tp-road>li::before{display:none}
.tp-dan{display:grid;grid-template-columns:132px minmax(0,1fr);column-gap:14px;align-items:center;text-align:left}.tp-dan img{grid-row:1/4;width:132px}.tp-dan i{align-self:end}.tp-dan p{align-self:start}}
@media(max-width:600px){html[data-side=form] body .article-header:not(.x-top)::before{top:8px!important;height:50px!important}.tp-wrap{padding:28px 16px 56px}.tp-who button{padding:10px 8px 12px}.tp-who img{width:72px;height:72px}.tp-who b{font-size:15.5px}.tp-find input{flex-basis:100%}
.tp-sets{grid-template-columns:minmax(0,1fr)}.tp-set.wide .tp-pics{grid-template-columns:repeat(3,minmax(0,1fr))}.tp-set.wide .tp-pic:nth-child(n+4){display:none}.tp-all{columns:1;padding:4px 16px 14px}
.article-body .tp-dl a{grid-template-columns:64px minmax(0,1fr);gap:4px 14px;padding:14px}.article-body .tp-dl .tp-pg{grid-row:1/4;width:64px;align-self:start}.tp-kind{justify-self:start;padding:3px 12px}.tp-go{grid-column:2}}
"""


def split_who(s: str) -> list:
    return [x.strip() for x in re.split(r"[、,・]", s) if x.strip()]


def read_file_line(s: str) -> dict:
    p, name, what = ([x.strip() for x in s.split("|")] + ["", ""])[:3]
    return {"path": p, "name": name, "what": what, "ext": os.path.splitext(p)[1].lower()}


def load() -> tuple[dict, list]:
    hub = json.load(open(os.path.join(DATA, "_hub.json"), encoding="utf-8"))
    items = []
    for p in sorted(glob.glob(os.path.join(DATA, "template-*.md"))):
        d = G.read_data(p)
        d["who"] = split_who(d.get("who", ""))
        d["order"] = int(d.get("order", "50"))
        sec = dict((k, v) for k, v in d["sections"])
        d["files"] = [read_file_line(x[2:]) for x in sec.get("@files", []) if x.startswith("- ")]
        if d.get("zip"):
            z = read_file_line(d["zip"])
            z["what"] = f"{len(d['files'])}点をまとめて落とす"
            d["zip"] = z
        items.append(d)
    items.sort(key=lambda d: (d["order"], d["slug"]))
    return hub, items


def zip_bytes(d: dict) -> bytes:
    """まとめて落とす zip。日付を固定し、中身が同じなら同じ物になる。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for f in d["files"]:
            zi = zipfile.ZipInfo(f["name"], (2026, 1, 1, 0, 0, 0))
            zi.external_attr = 0o644 << 16
            z.writestr(zi, open(os.path.join(ROOT, f["path"]), "rb").read())
    return buf.getvalue()


def webp_dims(path: str) -> str:
    """WebP の幅と高さを width・height の属性にする（読む前に場所を取る＝頁がずれない）。読めなければ空。"""
    with open(path, "rb") as fh:
        b = fh.read(30)
    if b[:4] != b"RIFF" or b[8:12] != b"WEBP":
        return ""
    if b[12:16] == b"VP8 ":
        w, h = int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    elif b[12:16] == b"VP8L":
        n = int.from_bytes(b[21:25], "little")
        w, h = (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1
    else:
        w, h = int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
    return f' width="{w}" height="{h}"'


LAZY = ' loading="lazy"'


def pic(f: dict, lazy: bool = True) -> str:
    """書式の1頁目の小さい絵。まだ無い物は、種類の札だけの白い紙。"""
    b = TH.base(f["path"])
    p = os.path.join(TH.OUT, b + ".webp")
    img = f'<img src="/img/forms/p/{e(b)}.webp"{webp_dims(p)} alt=""{LAZY if lazy else ""} decoding="async">' if os.path.isfile(p) else ""
    return f'<span class="tp-pg">{img}<u{" class=x" if f["ext"] == ".xlsx" else ""}>{KIND.get(f["ext"], "")}</u></span>'


def label(f: dict) -> str:
    return re.sub(r"^[0-9]{2} |[.][a-z]+$", "", f["name"].replace("_", " "))


def mark(f: dict) -> str:
    return re.sub(r"[^a-z0-9-]", "", os.path.splitext(os.path.basename(f["path"]))[0].lower())


def kinds(d: dict) -> str:
    n: dict = {}
    for f in d["files"]:
        n[KIND.get(f["ext"], "")] = n.get(KIND.get(f["ext"], ""), 0) + 1
    return "・".join(f"{k} {v}点" for k, v in n.items())


def dl_html(d: dict) -> str:
    rows = []
    for f in ([d["zip"]] if d.get("zip") else []) + d["files"]:
        first = f is d["files"][0]   # 開いた画面に入る1枚目は、後回し（lazy）にしない
        cls = {".xlsx": " x", ".zip": " z"}.get(f["ext"], "")
        kind = "まとめて" if f["ext"] == ".zip" else KIND.get(f["ext"], "")
        name = re.sub(r"\.[a-z]+$", "", f["name"]).replace("_", " ")
        p = '<span class="tp-pg tp-zip" aria-hidden="true">🗂️</span>' if f["ext"] == ".zip" else re.sub(r"<u.*?</u>", "", pic(f, not first))
        rows.append(f'<li><a href="/{e(f["path"])}" download="{e(f["name"])}" data-cta="download" data-cta-target="{mark(f)}">{p}'
                    f'<span class="tp-kind{cls}">{kind}</span><span><b>{e(name)}</b><small>{e(f["what"])}</small></span><span class="tp-go">落とす ↓</span></a></li>')
    return '<ul class="tp-dl">\n' + "\n".join(rows) + "\n</ul>"


def head(title: str, desc: str, me: str, slug_note: str, lds: list) -> str:
    c = G.L["ja"]
    url = BASE + me
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<link rel="icon" type="image/svg+xml" href="/img/favicon.svg">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
{ga_tag.TAGS}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<!-- scripts/build_templates.py が scripts/data/templates/{slug_note} から作る頁（手で直さない） -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="style" href="{c['font']}" onload="this.onload=null;this.rel='stylesheet'">
<noscript><link rel="stylesheet" href="{c['font']}"></noscript>
<style>
{G.CSS % {"family": c["family"]}}{CSS}</style>
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="ja" href="{url}">
<link rel="alternate" hreflang="x-default" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}{c['og_img']}">
<meta property="og:site_name" content="ScienceX">
<meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{BASE}{c['og_img']}">
{chr(10).join(G.jsonld(x) for x in lds)}
<link rel="stylesheet" href="/theme.css">
</head>
<body>
<script src="/header.js"></script>
"""


def crumb(trail: list) -> str:
    fam = G.L["ja"]["family"]
    out = []
    for name, href in trail:
        out.append(f'<a href="{href}" style="color:#555555;text-decoration:none">{e(name)}</a>' if href else f'<span style="color:#8C8C8C">{e(name)}</span>')
    return (f'<nav data-scix-breadcrumb aria-label="breadcrumb" style="max-width:760px;margin:0 auto;padding:14px 24px 0;font-family:{fam};'
            'font-size:12.5px;line-height:1.6;color:#8C8C8C">' + '<span style="color:#C49A3C;margin:0 7px">›</span>'.join(out) + "</nav>")


def hero(tag: str, h1: str, lead: str) -> str:
    return f"""<div class="article-header">
  <div class="header-inner">
    <div class="header-meta">
      <span class="header-tag">{e(tag)}</span>
    </div>
    <h1>{e(h1)}</h1>
    <p class="header-desc">{e(lead)}</p>
  </div>
</div>
"""


def ld_common(title: str, desc: str, me: str, d: dict, trail: list, typ: str) -> list:
    url = BASE + me
    org = {"@type": "Organization", "@id": G.ORG_ID, "name": "ScienceX", "alternateName": ["サイエンスエックス", "サイエンスエックス株式会社"],
           "url": BASE + "/", "logo": {"@type": "ImageObject", "url": BASE + "/img/logo-navy.png"}}
    page = {"@context": "https://schema.org", "@type": typ, "@id": url + "#webpage", "url": url, "name": title, "description": desc, "inLanguage": "ja",
            "isPartOf": {"@type": "WebSite", "@id": G.SITE_ID, "url": BASE + "/", "name": "ScienceX"}, "author": org, "publisher": {"@id": G.ORG_ID},
            "datePublished": d["published"], "dateModified": d["modified"], "isAccessibleForFree": True, "breadcrumb": {"@id": url + "#breadcrumb"}}
    bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": BASE + (h or me)} for i, (n, h) in enumerate(trail, 1)]}
    return [page, bc]


def footer() -> str:
    return open(os.path.join(G.DATA, "_parts", "footer.ja.part"), encoding="utf-8").read().rstrip("\n")


JS = """
(function(){
  var q=function(s,r){return [].slice.call((r||document).querySelectorAll(s))}, who='', box=document.getElementById('tp-kw');
  var norm=function(s){return (s||'').normalize('NFKC').toLowerCase().replace(/[\\u30a1-\\u30f6]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-96)})};
  function draw(){
    var kw=norm(box.value).split(/\\s+/).filter(Boolean), n=0, last=null;
    q('.tp-road>li').forEach(function(li){
      var on=[];
      q('.tp-set',li).forEach(function(c){ var ok=!who||(' '+c.getAttribute('data-who')+' ').indexOf(' '+who+' ')>=0; c.hidden=!ok; c.classList.remove('wide'); if(ok){on.push(c); n+=+c.getAttribute('data-n')} });
      q('.tp-read',li).forEach(function(p){ p.hidden=!!who&&(' '+p.getAttribute('data-who')+' ').indexOf(' '+who+' ')<0 });
      if(on.length%2) on[0].classList.add('wide');
      li.hidden=!on.length||!!kw.length; li.classList.remove('last'); if(on.length) last=li;
    });
    if(last) last.classList.add('last');
    var det=document.getElementById('zenbu'), hit=0;
    q('.tp-all>div').forEach(function(d){
      var any=0, set=norm(d.getAttribute('data-k'));
      q('li',d).forEach(function(li){ var t=norm(li.textContent+' '+li.getAttribute('data-k'))+' '+set, ok=kw.every(function(k){return t.indexOf(k)>=0}); li.hidden=!ok; if(ok) any++ });
      d.hidden=!any; hit+=any;
    });
    if(kw.length) det.open=true; else if(det.getAttribute('data-auto')) det.open=false;
    det.setAttribute('data-auto', kw.length?'1':''); det.hidden=!!kw.length&&!hit;
    document.getElementById('tp-none').hidden=!(kw.length&&!hit);
    q('.tp-who button').forEach(function(b){ b.setAttribute('aria-pressed', String(b.getAttribute('data-who')===who)) });
    var name=who&&document.querySelector('.tp-who button[data-who="'+who+'"] b').textContent;
    document.getElementById('tp-now').textContent=kw.length?'「'+box.value.trim()+'」の書式 '+hit+'点':(who?name+'が使う書式 '+n+'点':'全部で '+n+'点');
    document.getElementById('tp-clear').hidden=!who&&!kw.length;
  }
  q('.tp-who button').forEach(function(b){ b.addEventListener('click',function(){ var w=b.getAttribute('data-who'); who=who===w?'':w; box.value=''; draw(); try{history.replaceState(null,'',who?'#'+b.id:location.pathname+location.search)}catch(_){}} ) });
  box.addEventListener('input',function(){ if(box.value.trim()&&who){ who=''; try{history.replaceState(null,'',location.pathname+location.search)}catch(_){} } draw() });
  document.getElementById('tp-clear').addEventListener('click',function(){ who=''; box.value=''; draw(); try{history.replaceState(null,'',location.pathname+location.search)}catch(_){} });
  var h=location.hash&&document.getElementById(location.hash.slice(1));
  if(h&&h.getAttribute('data-who')) who=h.getAttribute('data-who');
  if(location.hash==='#zenbu') document.getElementById('zenbu').open=true;
  draw();
})();
"""


def render_hub(hub: dict, items: list) -> tuple[str, list]:
    """棚: 使う人を選ぶ → 段ごとに、場面の絵と、書式の1頁目が見える札 → 名前の一覧（畳む・探すと開く）。同じ1式は1回だけ出す（2026-12-26 中島「すごく画面がそっけない。わかりにくい」）。"""
    links, listed, road = [], [], []
    by = {d["slug"]: d for d in items}
    left = set(by) - {x for st in hub["stages"] for x in st["sets"]}
    assert not left, f"_hub.json の stages に無い1式: {sorted(left)}"
    gid = {x["who"]: x["id"] for x in hub["groups"]}
    lost = sorted({w for d in items for w in d["who"]} - set(gid))
    assert not lost, f"_hub.json の groups に無い使う人: {lost}"
    say = {x["who"]: x["say"] for x in hub["groups"]}
    stages = [(i, st, [by[x] for x in st["sets"] if x in by]) for i, st in enumerate(hub["stages"], 1)]
    stages = [x for x in stages if x[2]]
    for i, st, ds in stages:
        cards = []
        for j, d in enumerate(ds):
            name = hub["names"].get(d["slug"], d["h1"])
            pics = "".join(f'<span class="tp-pic">{pic(f)}<small>{e(re.sub("^蓄電所の", "", label(f)))}</small></span>' for f in sorted(d["files"], key=lambda f: "使い方" in f["name"])[:6])
            wide = " wide" if len(ds) % 2 and j == 0 else ""
            cards.append(f'<a class="tp-set{wide}" href="/{d["slug"]}" target="_top" data-who="{" ".join(gid[w] for w in d["who"])}" data-n="{len(d["files"])}">'
                         f'<span class="tp-top"><b>{e(name)}</b><em><strong>{len(d["files"])}</strong>点</em></span><span class="tp-pics">{pics}</span>'
                         f'<span class="tp-foot"><span>使う人: {e("、".join(say[w] for w in d["who"]))}</span><strong>中を見て落とす →</strong></span></a>')
            links.append("/" + d["slug"])
            listed.append(("/" + d["slug"], d["h1"]))
        yomu = [x for x in hub["links"] if x["stage"] == i]   # 落とす物でない頁は、札と分けて1行で置く
        for x in yomu:
            links.append(x["href"])
            listed.append((x["href"], x["name"]))
        cards += [f'<p class="tp-read" data-who="{" ".join(gid[w] for w in x["who"])}">{e(x["kind"])}: <a href="{e(x["href"])}" target="_top">{e(x["name"])}</a>（{e(x["card"])}）</p>' for x in yomu]
        road.append(f'<li{" class=last" if i == stages[-1][0] else ""}>\n<div class="tp-dan"><img src="/img/forms/dan-{i}.svg" width="260" height="170" alt=""{"" if i == 1 else " loading=lazy"}><i>{i}</i><h2 id="dan-{i}">{e(st["name"])}</h2><p>{e(st["when"])}</p></div>\n'
                    f'<div class="tp-sets">\n' + "\n".join(cards) + "\n</div>\n</li>")
    who = "\n".join(f'<li><button type="button" id="{x["id"]}" data-who="{x["id"]}" aria-pressed="false"><img src="/img/forms/hito-{x["id"]}.svg" width="120" height="120" alt=""><b>{e(x["say"])}</b><span>{e(x["what"])}</span></button></li>'
                    for x in hub["groups"] if any(x["who"] in d["who"] for d in items))
    num = sum(len(d["files"]) for d in items)
    zen = "\n".join(
        f'<div data-k="{e(d["h1"])} {e(hub["names"].get(d["slug"], ""))}"><b><a href="/{d["slug"]}" target="_top">{e(d["h1"])}</a></b>\n<ul>' + "".join(
            f'<li data-k="{e(f["what"])}"><a href="/{e(f["path"])}" download="{e(f["name"])}" data-cta="download" data-cta-target="{mark(f)}">'
            f'{e(label(f))}</a><i{" class=x" if f["ext"] == ".xlsx" else ""}>{KIND.get(f["ext"], "")}</i></li>' for f in d["files"]) + "</ul></div>"
        for d in {d["slug"]: d for _, _, ds in stages for d in ds}.values())
    main = (f'<p class="tp-q">どの立場で使いますか？</p>\n<ul class="tp-who">\n{who}\n</ul>\n<p class="tp-more">{e(hub["groups_note"])}</p>\n'
            f'<div class="tp-find"><input id="tp-kw" type="search" autocomplete="off" aria-label="書式の名前で探す" placeholder="名前で探す（例: 同意書、工程表、見積もり）"><p class="tp-now" id="tp-now" aria-live="polite">全部で {num}点</p><button type="button" class="tp-clear" id="tp-clear" hidden>全部を見る</button></div>\n'
            '<p class="tp-none" id="tp-none" hidden>その名前の書式は、まだありません。短い言葉で探し直すか、お問い合わせから教えてください。</p>\n'
            '<ol class="tp-road">\n' + "\n".join(road) + "\n</ol>\n\n"
            f'<details class="tp-names" id="zenbu"><summary>名前の一覧から、すぐ落とす（{num}点）</summary>\n<div class="tp-all">\n{zen}\n</div>\n</details>')
    trail = [("ホーム", "/"), (hub["h1"], "")]
    lds = ld_common(hub["title"], hub["description"], HUB, hub, trail, "CollectionPage")
    lds[0]["mainEntity"] = {"@id": BASE + HUB + "#itemlist"}
    lds.append({"@context": "https://schema.org", "@type": "ItemList", "@id": BASE + HUB + "#itemlist", "name": hub["h1"], "numberOfItems": len(listed),
                "itemListElement": [{"@type": "ListItem", "position": i, "url": BASE + h, "name": n} for i, (h, n) in enumerate(listed, 1)]})
    body = (head(hub["title"], hub["description"], HUB, "", lds) + crumb(trail) + "\n" + hero("無料・登録なし", hub["h1"], hub["lead"].replace("{N}", str(num))) +
            '<div class="tp-wrap">\n' + main +
            '\n\n<p class="tp-more">ほしい書式が無い時は、<a href="/contact" target="_top" data-cta="end" data-cta-target="contact">お問い合わせ</a>から教えてください。どんな場面で使うかを1行で書いていただければ、足す順を決める参考にします。</p>\n'
            f'<p class="tp-note">{e(hub["scope"])}{e(NOTE)}</p>\n</div>\n<script>{JS}</script>\n\n{footer()}\n</body>\n</html>\n')
    return body, links + ["/contact"]


def siblings(slug: str, stages: list) -> list:
    """同じ段と、その前後の段の書式（自分を除く・並びは棚の順）。1つの紙を使う人が、次に要る紙へ進むための並び。"""
    at = next(i for i, st in enumerate(stages) if slug in st["sets"])
    return [x for st in stages[max(0, at - 1):at + 2] for x in st["sets"] if x != slug]


def also_html(d: dict, hub: dict, h1: dict) -> str:
    rows = "\n".join(f'<li><a href="/{x}" target="_top">{e(h1[x])}</a>（{e(hub["names"].get(x, ""))}）</li>' for x in siblings(d["slug"], hub["stages"]) if x in h1)
    return f'\n<h2>前後の仕事で使う書式</h2>\n<ul>\n{rows}\n</ul>\n' if rows else ""


def render_item(d: dict, generated: dict, hub: dict, h1: dict) -> tuple[str, list, list]:
    me = "/" + d["slug"]
    ctx = {"generated": generated, "errors": [], "links": [], "where": d["slug"], "cta": None}
    sec = {k: v for k, v in d["sections"] if k.startswith("@")}
    lead = " ".join(x.strip() for x in sec.get("@lead", []) if x.strip()) or d["description"]
    chapters = [(k, v) for k, v in d["sections"] if not k.startswith("@") and k != "出典"]
    src = [v for k, v in d["sections"] if k == "出典"]
    body = "\n".join(f"<h2>{e(k)}</h2>\n" + G.blocks(v, ctx) for k, v in chapters)
    faqs = G.faq_items(sec.get("@faq", []), ctx)
    faq = "\n".join(f'<div class="faq-item">\n  <div class="faq-q">{e(q)}</div>\n  <div class="faq-a">{a}</div>\n</div>' for q, a in faqs)
    tldr = G.blocks(sec.get("@tldr", []), ctx)
    src_html = f'\n<h2>出典</h2>\n<div class="tp-src">{G.blocks(src[0], ctx)}</div>' if src else ""
    ctx["cta"] = "end"
    mk = G.blocks(sec.get("@market", []), ctx)
    ctx["cta"] = None
    trail = [("ホーム", "/"), ("書式・手引き", HUB), (d["h1"], "")]
    lds = ld_common(d["title"], d["description"], me, d, trail, "WebPage")
    lds[0]["hasPart"] = [{"@type": "DigitalDocument", "name": re.sub(r"\.[a-z]+$", "", f["name"]).replace("_", " "), "url": BASE + "/" + f["path"],
                          "inLanguage": "ja", "isAccessibleForFree": True} for f in d["files"]]
    page = (head(d["title"], d["description"], me, d["slug"] + ".md", lds) + crumb(trail) + "\n" + hero("書式・無料・登録なし", d["h1"], lead) +
            f'<div class="article-body">\n<a target="_top" href="{HUB}" class="back-link">← 書式・手引きの一覧</a>\n\n{dl_html(d)}\n\n'
            f'<div class="highlight-box">\n<div class="box-label">3行で言うと</div>\n{tldr}\n</div>\n\n{body}\n\n'
            + (f'<section id="faq">\n<h2>よくある質問</h2>\n{faq}\n</section>\n' if faqs else "") + also_html(d, hub, h1) + src_html +
            f'\n<p class="tp-note">{e(NOTE)}</p>\n' + (f'<div class="tp-more">{mk}</div>\n' if mk else "") + f"</div>\n\n{footer()}\n</body>\n</html>\n")
    return page, ctx["errors"], ctx["links"]


def check(rel: str, page: str, links: list, d: dict | None) -> list:
    errs = []
    vis = G.visible_text(page)
    txt = html.unescape(re.sub(r"<[^>]+>", " ", vis))
    for rx, why in G.BANNED:
        m = rx.search(vis) if "href" in rx.pattern else rx.search(txt)
        if m:
            errs.append(f"{rel}: {why}（{m.group(0)[:30]}）")
    for w in ("作成中", "近日公開", "準備中"):
        if w in txt:
            errs.append(f"{rel}: まだ無い物を書いている（{w}）")
    for h in links:
        if not h.startswith("http") and not h.startswith("#") and not G.file_of(h) and h.strip("/") + ".html" not in (d or {}).get("_made", []):
            errs.append(f"{rel}: 行き先の頁が無い {h}")
    n = len(re.findall(r'href="https://dealroom\.scix\.co\.jp[^"]*"', page.split("<!-- ScienceX Footer")[0]))
    if n > 1:
        errs.append(f"{rel}: 蓄電所マーケットの案内は1つまで（{n}）")
    if d and "files" in d:
        for f in d["files"]:
            if not os.path.isfile(os.path.join(ROOT, f["path"])):
                errs.append(f"{rel}: ファイルが無い {f['path']}")
            else:   # 本物の Word・Excel でだけ出る壊れ（かっこの数・窓枠の跡・行の割れ）
                errs += [f"{rel}: {e}" for e in CO.errs_of(os.path.join(ROOT, f["path"]))]
        if not d["files"] or not d["who"]:
            errs.append(f"{rel}: 落とす物か、だれの棚かが無い")
    return errs


SM_BEGIN = "  <!-- 書式・手引き（scripts/build_templates.py が書く・手で直さない） -->"
SM_END = "  <!-- /書式・手引き -->"


def sitemap_text(hub: dict, items: list) -> str:
    rows = []
    for me, mod, pr in [(HUB, hub["modified"], "0.8")] + [("/" + d["slug"], d["modified"], "0.7") for d in items]:
        u = BASE + me
        rows.append(f'  <url><loc>{u}</loc><xhtml:link rel="alternate" hreflang="ja" href="{u}"/><xhtml:link rel="alternate" hreflang="x-default" href="{u}"/>'
                    f"<priority>{pr}</priority><lastmod>{mod}</lastmod></url>")
    block = SM_BEGIN + "\n" + "\n".join(rows) + "\n" + SM_END
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    if SM_BEGIN in sm:
        return re.sub(re.escape(SM_BEGIN) + r".*?" + re.escape(SM_END), lambda _m: block, sm, count=1, flags=re.S)
    return sm.replace("</urlset>", block + "\n</urlset>", 1)


def build() -> tuple[dict, list]:
    hub, items = load()
    hub["modified"] = max([hub["modified"]] + [d["modified"] for d in items])
    made = ["templates.html"] + [d["slug"] + ".html" for d in items]
    generated = {"/" + d["slug"]: G.SUFFIX_RX.sub("", d["title"]) for d in items}
    out: dict = {}
    page, links = render_hub(hub, items)
    errs = check("templates.html", page, links, {"_made": made})
    out["templates.html"] = page
    for d in items:
        d["_made"] = made
        page, er, links = render_item(d, generated, hub, {x["slug"]: x["h1"] for x in items})
        rel = d["slug"] + ".html"
        errs += er + check(rel, page, links, d)
        out[rel] = page
        if d.get("zip"):
            out[d["zip"]["path"]] = zip_bytes(d)
    out["sitemap.xml"] = sitemap_text(hub, items)
    return out, errs


def main() -> int:
    if "--check" not in sys.argv:
        ng = TH.make([f["path"] for d in load()[1] for f in d["files"]])   # 書式の1頁目の絵。足りない物だけ
        if ng:
            print(f"絵の足りない書式 {len(ng)}点（種類の札だけの紙の絵で出す）: {', '.join(ng[:5])}")
    out, errs = build()
    drift = []
    for r, p in out.items():
        fp, b = os.path.join(ROOT, r), p if isinstance(p, bytes) else p.encode("utf-8")
        if not os.path.isfile(fp) or open(fp, "rb").read() != b:
            drift.append(r)
            if "--check" not in sys.argv:
                open(fp, "wb").write(b)
    for x in errs:
        print("決まり:", x)
    if "--check" in sys.argv:
        for r in drift:
            print(f"ずれ: {r}（python3 scripts/build_templates.py を回す）")
        print(f"書式の頁 {sum(r.endswith('.html') for r in out)} 本・ずれ {len(drift)}・決まりの指摘 {len(errs)}")
        return 1 if drift or errs else 0
    print(f"書いた: {', '.join(drift) or 'なし'}（決まりの指摘 {len(errs)}）")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
