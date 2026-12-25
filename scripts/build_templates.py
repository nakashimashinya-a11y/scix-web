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

DATA = os.path.join(ROOT, "scripts", "data", "templates")
BASE = G.BASE
HUB = "/templates"
KIND = {".docx": "Word", ".xlsx": "Excel", ".pdf": "PDF", ".zip": "まとめて（zip）"}
NOTE = ("この書式は、だれでも無料で使えます。自分の会社に合わせて直して使ってください。法律の助言ではないので、"
        "使う前に、弁護士など専門の方と、市町村や電力会社の窓口で確かめてください。使った結果について、当社は責任を負えません。")
e = lambda s: html.escape(s, quote=True)  # noqa: E731

CSS = """
.tp-wrap{max-width:1072px;margin:0 auto;padding:40px 24px 72px}
.tp-jump{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px;padding:0;list-style:none}
.tp-jump li{margin:0}
.tp-jump a{display:inline-block;padding:8px 16px;border:1px solid #C9D2E3;border-radius:999px;background:#fff;color:#1F2A48;font-size:14px;font-weight:700;line-height:1.5;text-decoration:none}
.tp-jump a:hover{border-color:var(--acc-2);color:var(--acc-2)}
.tp-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:0 0 8px;padding:0;list-style:none}
.tp-grid li{margin:0;padding:0;list-style:none}
.tp-card{display:flex;flex-direction:column;height:100%;padding:18px 20px;border:1px solid #DCE3EF;border-radius:16px;background:#fff;color:#1F2A48;text-decoration:none}
.tp-card:hover{border-color:var(--acc-2);box-shadow:0 6px 18px rgba(31,42,72,.08)}
.tp-card b{display:block;margin:0 0 4px;font-size:16.5px;font-weight:800;line-height:1.5;color:#0B1530}
.tp-card span{display:block;font-size:14px;line-height:1.7;color:#4A5568}
.tp-card i{display:block;margin-top:auto;padding-top:10px;font-style:normal;font-size:13px;font-weight:700;color:var(--acc-2)}
.tp-wrap h2{scroll-margin-top:84px}
.tp-card em{display:block;margin-top:2px;font-style:normal;font-size:12.5px;line-height:1.6;color:#667085}
.tp-read{margin:6px 0 0;font-size:14px;line-height:1.8;color:#4A5568}
.tp-read a{color:var(--acc-2);font-weight:700}
.tp-dan{margin:0 0 8px;padding:0;list-style:none;border:1px solid #DCE3EF;border-radius:16px;background:#fff;overflow:hidden;counter-reset:dan}
.tp-dan li{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 18px;margin:0;padding:12px 18px;border-top:1px solid #E8EDF5;list-style:none;counter-increment:dan}
.tp-dan li:first-child{border-top:0}
.tp-dan b{flex:0 0 15em;font-size:15px;font-weight:800;line-height:1.6;color:#0B1530}
.tp-dan b::before{content:counter(dan) ". ";color:var(--acc-2)}
.tp-dan a{font-size:14.5px;font-weight:700;line-height:1.7;color:var(--acc-2);text-decoration:none}
.tp-dan a:hover,.tp-all a:hover{text-decoration:underline}
.tp-all{columns:2;column-gap:36px;margin:0}
.tp-all>div{break-inside:avoid;margin:0 0 22px}
.tp-all b{font-size:15.5px;font-weight:800;line-height:1.6}
.tp-all b a{color:#0B1530;text-decoration:none}
.tp-all ul{margin:4px 0 0;padding:0;list-style:none}
.tp-all li{display:flex;justify-content:space-between;gap:12px;margin:0;padding:5px 0;border-top:1px solid #E8EDF5;font-size:14px;line-height:1.6;list-style:none}
.tp-all li a{color:#1F2A48;text-decoration:none}
.tp-all li i{flex:0 0 auto;font-style:normal;font-size:12.5px;font-weight:700;color:#667085}
.tp-dl{margin:0 0 32px;padding:0;list-style:none;border:1px solid #DCE3EF;border-radius:16px;background:#fff;overflow:hidden}
.tp-dl li{margin:0;padding:0;list-style:none;border-top:1px solid #E8EDF5}
.tp-dl li:first-child{border-top:0}
.article-body .tp-dl a{display:grid;grid-template-columns:62px minmax(0,1fr) auto;gap:4px 14px;align-items:center;padding:14px 18px;border:0;color:#1F2A48;text-decoration:none}
.article-body .tp-dl a:hover{background:var(--acc-soft)}
.tp-kind{padding:3px 0;border-radius:6px;background:#EAF1FF;color:#1D4ED8;font-size:12.5px;font-weight:800;text-align:center;line-height:1.5}
.tp-kind.x{background:#E3F6EC;color:#0F7A52}
.tp-kind.z{background:#1F2A48;color:#fff}
.tp-dl b{display:block;font-size:15.5px;font-weight:800;line-height:1.5;color:#0B1530}
.tp-dl small{display:block;font-size:13.5px;font-weight:400;line-height:1.6;color:#4A5568}
.tp-go{font-size:13.5px;font-weight:800;color:var(--acc-2);white-space:nowrap}
.tp-note{margin:40px 0 0;font-size:13.5px;line-height:1.85;color:#4A5568}
.tp-more{margin:36px 0 0;padding:18px 22px;border-radius:16px;background:var(--acc-soft);font-size:15px;line-height:1.9}
.tp-more a{color:var(--acc-2);font-weight:700}
@media(max-width:900px){.tp-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:600px){.tp-wrap{padding:28px 16px 56px}.tp-grid{grid-template-columns:minmax(0,1fr)}.tp-all{columns:1}.tp-dan b{flex-basis:100%}.article-body .tp-dl a{grid-template-columns:54px minmax(0,1fr);padding:14px}.tp-go{grid-column:2}}
"""


def split_who(s: str) -> list:
    return [x.strip() for x in re.split(r"[、,]", s) if x.strip()]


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


def kinds(d: dict) -> str:
    n: dict = {}
    for f in d["files"]:
        n[KIND.get(f["ext"], "")] = n.get(KIND.get(f["ext"], ""), 0) + 1
    return "・".join(f"{k} {v}点" for k, v in n.items())


def dl_html(d: dict) -> str:
    rows = []
    for f in ([d["zip"]] if d.get("zip") else []) + d["files"]:
        cls = {".xlsx": " x", ".zip": " z"}.get(f["ext"], "")
        kind = "まとめて" if f["ext"] == ".zip" else KIND.get(f["ext"], "")
        label = re.sub(r"\.[a-z]+$", "", f["name"]).replace("_", " ")
        mark = re.sub(r"[^a-z0-9-]", "", os.path.splitext(os.path.basename(f["path"]))[0].lower())
        rows.append(f'<li><a href="/{e(f["path"])}" download="{e(f["name"])}" data-cta="download" data-cta-target="{mark}">'
                    f'<span class="tp-kind{cls}">{kind}</span><span><b>{e(label)}</b><small>{e(f["what"])}</small></span><span class="tp-go">落とす ↓</span></a></li>')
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


def render_hub(hub: dict, items: list) -> tuple[str, list]:
    links, secs, jump, listed = [], [], [], []
    first: dict = {}   # 同じ1式が2つ目の組に出る時は「同じ物」と書く
    by = {d["slug"]: d for d in items}
    for g in hub["groups"]:
        cards = []
        for d in items:
            if g["who"] in d["who"]:
                cards.append((d["order"], "/" + d["slug"], d["h1"], d["card"], kinds(d)))
        if not cards:
            continue   # 書式の無い組は出さない
        cards.sort(key=lambda t: t[0])
        lis = "\n".join(f'<li><a class="tp-card" href="{e(h)}" target="_top"><b>{e(n)}</b><span>{e(c)}</span><i>{e(k)} →</i>'
                        + (f'<em>{e(first[h])}の欄と同じ物です</em>' if h in first else "") + "</a></li>" for _, h, n, c, k in cards)
        for _, h, *_r in cards:
            first.setdefault(h, g["who"])
        yomu = [x for x in hub["links"] if g["who"] in x["who"]]   # 落とす物でない頁は、札と分けて1行で置く
        secs.append(f'<h2 id="{g["id"]}">{e(g["head"])}</h2>\n<ul class="tp-grid">\n{lis}\n</ul>' + "".join(
            f'\n<p class="tp-read">{e(x["kind"])}: <a href="{e(x["href"])}" target="_top">{e(x["name"])}</a>（{e(x["card"])}）</p>' for x in yomu))
        cards += [(900, x["href"], x["name"], "", "") for x in yomu]
        jump.append(f'<li><a href="#{g["id"]}">{e(g["who"])}</a></li>')
        for _, h, n, *_r in cards:
            links.append(h)
            if (h, n) not in listed:
                listed.append((h, n))
    stages = [(st["name"], [by[x] for x in st["sets"] if x in by]) for st in hub["stages"]]
    left = set(by) - {x for st in hub["stages"] for x in st["sets"]}
    assert not left, f"_hub.json の stages に無い1式: {sorted(left)}"
    dan = '<h2 id="dan">いまの段から選ぶ</h2>\n<ol class="tp-dan">\n' + "\n".join(
        f'<li><b>{e(n)}</b>' + "".join(f'<a href="/{d["slug"]}" target="_top">{e(d["h1"])}</a>' for d in ds) + "</li>" for n, ds in stages if ds) + "\n</ol>"
    num = sum(len(d["files"]) for d in items)
    zen = f'<h2 id="zenbu">全部の書式（{num}点）</h2>\n<div class="tp-all">\n' + "\n".join(
        f'<div><b><a href="/{d["slug"]}" target="_top">{e(d["h1"])}</a></b>\n<ul>' + "".join(
            f'<li><a href="/{e(f["path"])}" download="{e(f["name"])}" data-cta="download" data-cta-target="{re.sub(r"[^a-z0-9-]", "", os.path.splitext(os.path.basename(f["path"]))[0].lower())}">'
            f'{e(re.sub(r"^[0-9]{2} |[.][a-z]+$", "", f["name"].replace("_", " ")))}</a><i>{KIND.get(f["ext"], "")}</i></li>' for f in d["files"]) + "</ul></div>"
        for d in {d["slug"]: d for _, ds in stages for d in ds}.values()) + "\n</div>"
    trail = [("ホーム", "/"), (hub["h1"], "")]
    lds = ld_common(hub["title"], hub["description"], HUB, hub, trail, "CollectionPage")
    lds[0]["mainEntity"] = {"@id": BASE + HUB + "#itemlist"}
    lds.append({"@context": "https://schema.org", "@type": "ItemList", "@id": BASE + HUB + "#itemlist", "name": hub["h1"], "numberOfItems": len(listed),
                "itemListElement": [{"@type": "ListItem", "position": i, "url": BASE + h, "name": n} for i, (h, n) in enumerate(listed, 1)]})
    body = (head(hub["title"], hub["description"], HUB, "", lds) + crumb(trail) + "\n" + hero("無料・登録なし", hub["h1"], hub["lead"].replace("{N}", str(num))) +
            '<div class="tp-wrap">\n' + f'<ul class="tp-jump" aria-label="使う人で選ぶ">\n{chr(10).join(jump)}\n<li><a href="#zenbu">全部の書式</a></li>\n</ul>\n' + dan + "\n\n" + "\n\n".join(secs) + "\n\n" + zen +
            '\n\n<p class="tp-more">ほしい書式が無い時は、<a href="/contact" target="_top" data-cta="end" data-cta-target="contact">お問い合わせ</a>から教えてください。どんな場面で使うかを1行で書いていただければ、足す順を決める参考にします。</p>\n'
            f'<p class="tp-note">{e(NOTE)}</p>\n</div>\n\n{footer()}\n</body>\n</html>\n')
    return body, links + ["/contact"]


def render_item(d: dict, generated: dict) -> tuple[str, list, list]:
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
            + (f'<section id="faq">\n<h2>よくある質問</h2>\n{faq}\n</section>\n' if faqs else "") + src_html +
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
        page, er, links = render_item(d, generated)
        rel = d["slug"] + ".html"
        errs += er + check(rel, page, links, d)
        out[rel] = page
        if d.get("zip"):
            out[d["zip"]["path"]] = zip_bytes(d)
    out["sitemap.xml"] = sitemap_text(hub, items)
    return out, errs


def main() -> int:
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
