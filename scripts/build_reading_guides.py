#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""読む順のガイド（読み手の問いごとに、当社のコラムを読む順に並べた頁）を、並びのデータ scripts/data/reading_guides.json から作る。

作る頁: guide-reading-<名>.html（日本語）と en/guide-reading-<名>.html（英語・データに en がある問いだけ）。
柱の頁（/guide-<題>・scripts/build_guides.py）は題ごとの要点の案内。この頁は「だれの・どの問いか」から入る、読む順の一覧。

頁に出る字は2種類だけ:
  1. データに書いた字 … 問い（h1）・題に使う短い名前（title）・並びの見出し。
  2. 各コラムの頁から引いた字 … 題（<title>）・紹介文（meta description）・公開日と更新日（構造化データの datePublished・dateModified）・住所。
     紹介文は言い換えない・足さない・切らない（コラムは中島さんが書く＝O16-1。ここで説明の文を新しく書かない）。
ほかは生成器の決まった枠（「公開」「更新」「前の回」などの札と、終わりの蓄電所マーケットへの1行）。

決まり:
  ・同じ話題に新旧があるコラムは新しい方を並べ、古い方は「前の回」として小さく添える（データの prev）。
  ・英語の頁は、英語の頁があるコラムだけを並べる（日本語だけのコラムは英語の頁から落とす）。
  ・2026-12-26: 買う人・売る人・リスク・需給調整市場・はじめての5本は、同じ話の柱の頁（/guide-buy-sell・/guide-sell-documents・
    /guide-siting-risk・/guide-balancing-market）と /qa へまとめた（並びは scripts/data/guides/_reading.json・柱の頁の終わりに畳んで出る）。残るのは税と制度の1本。
  ・土地の持ち主向けの4本（column_blocks.LAND）のうち用地の値段・貸し借りの3本は、柱の頁 /guide-sell-documents の
    「用地の条件」にだけ並べる（市街化調整区域の1本は、柱の頁 /guide-siting-risk と同じく買う前の確かめにも並べる）。
    土地の持ち主を呼ぶ題・導線は作らない（O16-5）。4本とも英語の頁には出さない。
  ・蓄電所マーケットへのリンクの印は ?src=site-<頁の名>（英語は -en）。header.js の pageMark と同じ形で、
    マーケットの来訪の表（dealroom の functions/_lib/open_visits.ts の SITE_MARK_RX・48字まで）が読める。
  ・行き先の入口に案件が1件も無い時（マーケットでは404）はマーケットのトップへ落とす（add_column_market_entry.live_dest と同じ）。
  ・構造化データは CollectionPage＋BreadcrumbList＋ItemList。Article・FAQPage・HowTo は付けない。
  ・sitemap.xml の「読む順のガイド」の区画もここが書く（hreflang つき・lastmod＝データの modified）。
    /llms.txt は sitemap から作るので、頁を足したら python3 scripts/build_llms_txt.py も回す。

    python3 scripts/build_reading_guides.py          # 頁と sitemap の区画を書く
    python3 scripts/build_reading_guides.py --check  # 書かずに、頁がコラムの今の字とずれていないか・決まりに触れていないかを見る（あれば 1）

コラムの題・紹介文・日付を変えた時は、この生成器を回し直す（引いた字が古くなる）。
2026-12-06 MK・PR の回（過去のコラムを、読み手の問いごとの新しい頁にまとめる）。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import html
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import add_column_market_entry as entry  # noqa: E402  マーケットの入口の表（DEST・LINK・live_dest・SITE_MARK_RX）
import build_ga_tag as ga_tag  # noqa: E402  GA の区画（全頁で同じ形）
from lab_name import link_name  # noqa: E402  「売上ラボ」へのリンクの字（題に残した探される言葉を外す）
import build_guides as pillar  # noqa: E402  柱の頁の見た目（CSS・下の帯）と、書かない語の表
import column_blocks as cb  # noqa: E402  土地の持ち主向けの4本（LAND）

DATA = os.path.join(ROOT, "scripts", "data", "reading_guides.json")
BASE = "https://www.scix.co.jp"
MARKET = "https://dealroom.scix.co.jp"
ORG_ID = BASE + "/#organization"
SITE_ID = BASE + "/#website"
PREFIX = "guide-reading-"
SLUG_RX = re.compile(r"^guide-reading-[a-z0-9-]+$")
COL_RX = re.compile(r"^column-[a-z0-9-]+$")
# 題の終わりの会社名（「｜サイエンスエックス」「｜サイエンスエックス ナレッジ」「| ScienceX」）は落とす。ほかの字は題のまま
SUFFIX_RX = re.compile(r"\s*(｜|\|)\s*(サイエンスエックス|ScienceX|Science X)(\s*ナレッジ|\s+Knowledge)?\s*$")
LAND_COLS = {"column-" + s for s in cb.LAND}
SELLER_SLUG = "guide-sell-documents"   # 用地の値段・貸し借りの3本を並べてよいただ1つの頁（売る時の資料のガイド＝build_guides.py。この生成器の頁には並べない）
LAND_SELLER_ONLY = LAND_COLS - {"column-land-zoning"}   # 市街化調整区域の1本は、柱の頁 /guide-siting-risk と同じく買う前の確かめにも並べる

# 生成器の決まった枠の字（ここに説明の文を足さない）
F = {
    "ja": dict(
        html_lang="ja", in_lang="ja", hreflang="ja", og_locale="ja_JP", og_img="/img/ogp-m.png", font=pillar.FONT_JA,
        family="'Noto Sans JP',sans-serif", home=("ホーム", "/"), kn=("ナレッジ", "/knowledge"), back="← ナレッジ一覧に戻る",
        tag="読む順のガイド", made="作成", toc="このページの目次",
        title="{title}｜コラム{n}本｜サイエンスエックス",
        desc_head="{h1}。当社のコラム{n}本を、読む順に並べた案内です。", desc_tail="の順。", desc_more="ほか。", sec_join="、",
        lead="当社のコラム{n}本を、読む順に並べました。",
        note="各コラムの下の文は、そのコラムの紹介文をそのまま引いています。日付は各コラムの公開日と更新日です。",
        note_ref="紹介文でほかの回を番号で指した所は、ページの名前に替えています。",
        pub="公開", mod="更新", prev="前の回", list_name="読む順（コラム{n}本）",
        pillar="あわせて読む案内", others="ほかの読む順のガイド", next="次にすること",
        market={"buy": "いま売りに出ている案件は、蓄電所マーケットで登録なしで見られます。",
                "sell": "案件を売る側の方は、買主がいま探している案件の条件を先に見られます。"},
        sell=("接続検討の回答が出た案件をお持ちの方は、当社が買い取るか、買い手におつなぎします。", "無料で売却査定を依頼する", "/sell-form"),
        contact=("ご質問・個別のご相談は", "お問い合わせ", "/contact", "から。"),
    ),
    "en": dict(
        html_lang="en", in_lang="en", hreflang="en", og_locale="en_US", og_img="/img/ogp-m-en.png", font=pillar.FONT_JA,
        family="'Noto Sans JP',sans-serif", home=("Home", "/en"), kn=("Knowledge", "/en/knowledge"), back="← Back to Knowledge",
        tag="Reading guide", made="Published", toc="On this page",
        title="{title} | Reading guide | ScienceX",
        desc_head="{h1} {n} ScienceX columns in reading order: ", desc_tail=".", desc_more="; and more.", sec_join="; ",
        lead="{n} ScienceX columns, in reading order.",
        note="The text under each column is that column's own summary, quoted unchanged. Dates are each column's publication and last-update dates.",
        note_ref=" Where a summary points to another column by its number, we show that page's name instead.",
        pub="Published", mod="Updated", prev="Earlier column", list_name="Reading order ({n} columns)",
        pillar="Related guides", others="Other reading guides", next="What to do next",
        market={"buy": "To see how this applies to real projects, browse the ones on sale now.",
                "sell": "If you hold a project, you can first see what buyers are looking for."},
        sell=None,
        contact=("Questions are welcome through the", "contact form", "/en/contact", "."),
    ),
}

# 紹介文の下に添える一言（紹介文の件数だけ読むと合わなく見えるもの）
COL_NOTE = {
    ("column-bess-buyer-questions", "ja"): "この連載では、1件に用件が2つあれば両方に数えています。分類を足すと203件を超えます。",
    ("column-bess-buyer-questions", "en"): "In this series a question with two points is counted under both, so the categories add up to more than 203.",
}

CSS_MORE = """.rg-note{font-size:.88em;color:var(--text-light);margin:0 0 24px}
.rg-list{list-style:none;margin:0 0 8px;padding:0;counter-reset:none}
.rg-list>li{position:relative;margin:0;padding:18px 0 18px 46px;border-bottom:1px solid var(--border)}
.rg-list>li:last-child{border-bottom:none}
.rg-no{position:absolute;left:0;top:18px;width:34px;height:34px;border-radius:50%;background:var(--navy);color:#fff;font-family:'Inter Tight',sans-serif;font-weight:800;font-size:14px;line-height:34px;text-align:center}
.rg-title{font-weight:700;font-size:1.02em;line-height:1.6;margin:0 0 6px}
.rg-title a{color:var(--navy);text-decoration:none;border-bottom:1px solid var(--accent)}
.rg-quote{margin:0 0 8px;padding:0 0 0 12px;border-left:3px solid var(--border);font-size:.92em;line-height:1.85;color:#333}
.rg-meta{font-size:.8em;color:var(--text-light);margin:0;line-height:1.7;word-break:break-all}
.rg-meta time{white-space:nowrap}
.rg-prev{font-size:.8em;color:var(--text-light);margin:8px 0 0;line-height:1.7}
.rg-prev a{color:var(--text-light);text-decoration:underline}
.rg-links{margin:36px 0 0;padding:16px 22px;border:1px solid var(--border);border-radius:6px;font-size:.92em}
.rg-links .box-label{font-weight:700;margin-bottom:6px}
.rg-links ul{list-style:none;margin:0;padding:0}
.rg-links li{margin:0 0 4px}
.rg-links a{color:var(--navy);font-weight:600;text-decoration:none;border-bottom:1px solid var(--accent)}
.cta-section a{color:#fff;font-weight:700}
"""


# ---------------- コラムの頁から字を引く ----------------
def col_path(col: str, lang: str) -> str:
    return "/" + col if lang == "ja" else "/en/" + col


def col_file(col: str, lang: str) -> str:
    return os.path.join(ROOT, col + ".html" if lang == "ja" else os.path.join("en", col + ".html"))


_COLS: dict = {}


def column(col: str, lang: str) -> dict | None:
    """コラムの頁の題・紹介文・公開日・更新日（その頁に書いてあるまま）。頁が無ければ None。"""
    key = (col, lang)
    if key not in _COLS:
        fp = col_file(col, lang)
        if not os.path.isfile(fp):
            _COLS[key] = None
        else:
            s = open(fp, encoding="utf-8").read()
            t = re.search(r"<title>(.*?)</title>", s, re.S)
            d = re.search(r'<meta name="description" content="(.*?)"', s, re.S)
            dp = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', s)
            dm = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})', s)
            _COLS[key] = dict(
                col=col, path=col_path(col, lang),
                title=link_name(SUFFIX_RX.sub("", html.unescape(t.group(1)).strip())) if t else "",
                desc=html.unescape(d.group(1)).strip() if d else "",
                pub=dp.group(1) if dp else "", mod=dm.group(1) if dm else "")
    return _COLS[key]


# 紹介文の中で、ほかの回を番号だけで指した所（「（49）」「（COLUMN 14）」「39 で見ます」）。この頁の通し番号とは違うので、頁の名前に替える
REF_PAREN = {"ja": re.compile(r"（(?:COLUMN )?(\d{2}(?:-\d{1,2})?)）"), "en": re.compile(r"\((?:COLUMN )?(\d{2}(?:-\d{1,2})?)\)")}
REF_BARE_JA = re.compile(r" ?(?<![\d.,-])(\d{2}(?:-\d{1,2})?)"
                         r"(?=(?:、[^。0-9]{0,30}は \d{2}(?:-\d{1,2})?)? (?:で見|にあります|にまとめ|で挙げた)) ?")
_NUMS: dict = {}


def column_numbers(lang: str) -> dict:
    """コラムの番号（頁の上の COLUMN 49-3）→ コラム名。"""
    if lang not in _NUMS:
        d = os.path.join(ROOT, "" if lang == "ja" else "en")
        out = {}
        for f in sorted(os.listdir(d)):
            if re.match(r"^column-[a-z0-9-]+\.html$", f):
                m = re.search(r'class="header-num">COLUMN ([\d-]+)<', open(os.path.join(d, f), encoding="utf-8").read())
                if m:
                    out[m.group(1)] = f[:-5]
        _NUMS[lang] = out
    return _NUMS[lang]


def name_refs(quote: str, lang: str) -> str:
    """番号の参照を、リンクの付いた頁の名前に替える。名前は題の「―」より前（同じ物が2本ある時は題の全部）。quote は HTML にした後の字。"""
    def link(m: re.Match, left: str, right: str) -> str:
        col = column_numbers(lang).get(m.group(1))
        c = column(col, lang) if col else None
        if not c:
            return m.group(0)
        short = c["title"].split(" ― ")[0]
        same = [x for x in column_numbers(lang).values() if column(x, lang)["title"].split(" ― ")[0] == short]
        name = html.escape(c["title"] if len(same) > 1 else short, quote=True)
        return f'{left}<a target="_top" href="{c["path"]}">{name}</a>{right}'

    if lang == "ja":
        quote = REF_PAREN[lang].sub(lambda m: link(m, "（", "）"), quote)
        return REF_BARE_JA.sub(lambda m: link(m, "「", "」"), quote)
    return REF_PAREN[lang].sub(lambda m: link(m, "(", ")"), quote)


def page_title(path: str) -> str:
    """サイトの頁の題（<title> から会社名を落とした物）。頁が無ければ空。"""
    f = pillar.file_of(path)
    if not f:
        return ""
    s = open(os.path.join(ROOT, f), encoding="utf-8").read()
    m = re.search(r"<title>(.*?)</title>", s, re.S)
    return link_name(SUFFIX_RX.sub("", html.unescape(m.group(1)).strip())) if m else ""


def release_columns() -> set:
    """目次の表（scripts/data/knowledge_toc.json）で "kind": "release" の記事（プレスリリース。読む順の案内には並べない）。"""
    tb = json.load(open(os.path.join(ROOT, "scripts", "data", "knowledge_toc.json"), encoding="utf-8"))
    return {"column-" + r["slug"] for th in tb["themes"] for r in th["rows"] if r.get("kind") == "release"}


def guide_columns() -> set:
    """読む順の案内に並べる日本語のコラム全部（プレスリリースの記事を除く）。"""
    return {f[:-5] for f in os.listdir(ROOT) if re.match(r"^column-[a-z0-9-]+\.html$", f)} - release_columns()


# ---------------- データ ----------------
def load() -> dict:
    return json.load(open(DATA, encoding="utf-8"))


def norm_item(it) -> tuple[str, list]:
    if isinstance(it, str):
        return it, []
    return it["col"], list(it.get("prev", []))


def me_path(slug: str, lang: str) -> str:
    return "/" + slug if lang == "ja" else "/en/" + slug


def langs_of(g: dict) -> list:
    return [x for x in ("ja", "en") if x in g]


def page_mark(slug: str, lang: str) -> str:
    """header.js の pageMark と同じ形（site-<頁>・英語は -en）。"""
    return "site-" + slug + ("-en" if lang == "en" else "")


def plan(g: dict, lang: str) -> tuple[list, list, list]:
    """この言葉の頁に並べる物: [(見出し, [(コラム, [前の回…])…])…]・落としたコラム・誤り。"""
    secs, dropped, errs = [], [], []
    heads = g[lang]["sections"]
    if len(heads) != len(g["sections"]):
        errs.append(f"{g['slug']}.{lang}: 見出しの数（{len(heads)}）と並びの数（{len(g['sections'])}）が違う")
        return secs, dropped, errs
    for head, items in zip(heads, g["sections"]):
        rows = []
        for it in items:
            col, prev = norm_item(it)
            c = column(col, lang)
            if c is None:
                if lang == "ja":
                    errs.append(f"{g['slug']}: コラムの頁が無い {col}")
                else:
                    dropped.append(col)
                continue
            if lang != "ja" and col in LAND_COLS:
                dropped.append(col)
                continue
            if not (c["title"] and c["desc"] and c["pub"] and c["mod"]):
                errs.append(f"{g['slug']}.{lang}: 題・紹介文・日付のどれかを引けない {col}")
                continue
            ps = []
            for p in prev:
                pc = column(p, lang)
                if pc is None:
                    if lang == "ja":
                        errs.append(f"{g['slug']}: 前の回の頁が無い {p}")
                    continue
                if pc["pub"] >= c["pub"]:
                    errs.append(f"{g['slug']}.{lang}: 前の回 {p}（{pc['pub']}）が {col}（{c['pub']}）より新しい")
                ps.append(pc)
            rows.append((c, ps))
        if rows:
            secs.append((head, rows))
    return secs, dropped, errs


# ---------------- 頁を組む ----------------
TITLE_MAX, DESC_MAX = 70, 250   # 検索結果の表示幅（全角2・半角1）。scripts/seo/audit_pages.py と同じ線


def width(s: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in s)


def make_desc(c: dict, h1: str, n: int, heads: list) -> str:
    """頁の説明: 問い＋本数＋並びの見出し（どれもデータと枠の字）。長すぎる時は見出しを後ろから落として「ほか」を付ける。"""
    head = c["desc_head"].format(h1=h1, n=n)
    for k in range(len(heads), 0, -1):
        d = head + c["sec_join"].join(heads[:k]) + (c["desc_more"] if k < len(heads) else c["desc_tail"])
        if width(d) <= DESC_MAX:
            return d
    return head.rstrip(": ")


def jsonld(o) -> str:
    return '<script type="application/ld+json">\n' + json.dumps(o, ensure_ascii=False, indent=2) + "\n</script>"


def market_href(lang: str, dest: str, slug: str) -> str:
    path = dest if lang == "ja" else ("/en" if dest == "/" else "/en" + dest)
    return f"{MARKET}{path}?src={page_mark(slug, lang)}"


def render(g: dict, lang: str, data: dict, projects: list) -> tuple[str, list, dict]:
    c = F[lang]
    slug = g["slug"]
    me = me_path(slug, lang)
    url = BASE + me
    e = lambda s: html.escape(s, quote=True)  # noqa: E731
    secs, dropped, errs = plan(g, lang)
    n = sum(len(rows) for _, rows in secs)
    h1 = g[lang]["h1"]
    heads = [h for h, _ in secs]
    title = c["title"].format(title=g[lang]["title"], n=n)
    desc = make_desc(c, h1, n, heads)

    # 並び（番号は見出しをまたいで通し）
    toc, body, items, prevs, no = [], [], [], [], 0
    named = False   # 紹介文の番号の参照を頁の名前に替えたか（替えた頁だけ、そう断る）
    for i, (head, rows) in enumerate(secs, 1):
        hid = f"r{i}"
        toc.append(f'<li><a href="#{hid}">{e(head)}</a></li>')
        lis = []
        for col, ps in rows:
            no += 1
            items.append(col)
            prev_html = ""
            if ps:
                prevs += ps
                prev_html = "".join(
                    f'\n  <p class="rg-prev">{e(c["prev"])}: <a target="_top" href="{p["path"]}">{e(p["title"])}</a>'
                    f'（{e(c["pub"])} <time datetime="{p["pub"]}">{p["pub"]}</time>）</p>' for p in ps)
            quote = name_refs(e(col["desc"]), lang)
            named = named or quote != e(col["desc"])
            add = COL_NOTE.get((col["col"], lang))
            add_html = f'  <p class="rg-meta">{e(add)}</p>\n' if add else ""
            lis.append(
                f'<li id="c{no}">\n  <span class="rg-no" aria-hidden="true">{no}</span>\n'
                f'  <p class="rg-title"><a target="_top" href="{col["path"]}">{e(col["title"])}</a></p>\n'
                f'  <blockquote class="rg-quote" cite="{BASE}{col["path"]}">{quote}</blockquote>\n{add_html}'
                f'  <p class="rg-meta">{e(c["pub"])} <time datetime="{col["pub"]}">{col["pub"]}</time>・{e(c["mod"])} '
                f'<time datetime="{col["mod"]}">{col["mod"]}</time>・{BASE}{col["path"]}</p>{prev_html}\n</li>')
        body.append(f'<h2 id="{hid}">{i}. {e(head)}</h2>\n<ol class="rg-list" start="{no - len(rows) + 1}">\n' + "\n".join(lis) + "\n</ol>")

    # あわせて読む案内（柱の頁など・行き先の題そのまま）と、ほかの読む順のガイド。
    # 2つを包む <section id="cols">（頁の終わりの案件の帯は 2026-12-17 から「次にすること」の前＝[data-scix-guide-cta=end]）
    link_rows = []
    for p in g.get("pillar", []):
        lp = p if lang == "ja" else "/en" + p
        t = page_title(lp)
        if not t:
            if lang == "ja":
                errs.append(f"{slug}: あわせて読む案内の頁が無い {p}")
            continue
        link_rows.append((lp, t))
    pillar_html = ""
    if link_rows:
        pillar_html = (f'<nav class="rg-links" aria-label="{e(c["pillar"])}">\n<div class="box-label">{e(c["pillar"])}</div>\n<ul>\n'
                       + "\n".join(f'<li><a target="_top" href="{p}">{e(t)}</a></li>' for p, t in link_rows) + "\n</ul>\n</nav>")
    others = [(me_path(o["slug"], lang), o[lang]["h1"]) for o in data["guides"] if o["slug"] != slug and lang in o]
    others_html = ""
    if others:
        others_html = (f'<nav class="rg-links" aria-label="{e(c["others"])}">\n<div class="box-label">{e(c["others"])}</div>\n<ul>\n'
                       + "\n".join(f'<li><a target="_top" href="{p}">{e(t)}</a></li>' for p, t in others) + "\n</ul>\n</nav>")

    # 終わりの1行（蓄電所マーケットの、話題に合う入口）
    dest = entry.live_dest(g["market"], projects)
    side = "sell" if dest == "/needs" else "buy"
    m_href = market_href(lang, dest, slug)
    m_link = entry.LINK_FMT[lang] % entry.LINK[lang][dest]
    end = [f'<p>{e(c["market"][side])} <a target="_top" href="{e(m_href)}" data-cta="end" data-cta-target="market">{e(m_link)}</a></p>']
    if g.get("sell_form") and c["sell"]:
        s_txt, s_lab, s_href = c["sell"]
        end.append(f'<p>{e(s_txt)} <a target="_top" href="{s_href}" data-cta="end" data-cta-target="sell_form">{e(s_lab)}</a></p>')
    pre, lab, href, post = c["contact"]
    end.append(f'<p>{e(pre)} <a target="_top" href="{href}" data-cta="end" data-cta-target="contact">{e(lab)}</a>{e(post)}</p>')
    end_html = f'<div class="cta-section" data-scix-guide-cta="end">\n<h2>{e(c["next"])}</h2>\n' + "\n".join(end) + "\n</div>"

    # head
    ls = langs_of(g)
    alts = [(F[x]["hreflang"], BASE + me_path(slug, x)) for x in ls]
    xdef = BASE + me_path(slug, "en" if "en" in ls else "ja")
    alt_html = "\n".join(f'<link rel="alternate" hreflang="{h}" href="{u}">' for h, u in alts)
    alt_html += f'\n<link rel="alternate" hreflang="x-default" href="{xdef}">'
    org = {"@type": "Organization", "@id": ORG_ID, "name": "ScienceX",
           "alternateName": ["サイエンスエックス", "サイエンスエックス株式会社", "Science X Inc.", "Science X"],
           "url": BASE + "/", "logo": {"@type": "ImageObject", "url": BASE + "/img/logo-navy.png"}}
    ld_page = {
        "@context": "https://schema.org", "@type": "CollectionPage", "@id": url + "#webpage", "url": url,
        "name": title, "description": desc, "inLanguage": c["in_lang"],
        "isPartOf": {"@type": "WebSite", "@id": SITE_ID, "url": BASE + "/", "name": "ScienceX"},
        "author": org, "publisher": {"@id": ORG_ID},
        "datePublished": data["published"], "dateModified": g.get("modified") or data["modified"],
        "image": {"@type": "ImageObject", "url": BASE + c["og_img"], "width": 1200, "height": 630},
        "breadcrumb": {"@id": url + "#breadcrumb"}, "mainEntity": {"@id": url + "#itemlist"},
    }
    ld_bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": c["home"][0], "item": BASE + c["home"][1]},
        {"@type": "ListItem", "position": 2, "name": c["kn"][0], "item": BASE + c["kn"][1]},
        {"@type": "ListItem", "position": 3, "name": h1, "item": url}]}
    ld_list = {"@context": "https://schema.org", "@type": "ItemList", "@id": url + "#itemlist", "name": c["list_name"].format(n=n),
               "itemListOrder": "https://schema.org/ItemListOrderAscending", "numberOfItems": n, "itemListElement": [
                   {"@type": "ListItem", "position": i, "url": BASE + x["path"], "name": x["title"]} for i, x in enumerate(items, 1)]}
    crumb = (f'<nav data-scix-breadcrumb aria-label="breadcrumb" style="max-width:760px;margin:0 auto;padding:14px 24px 0;font-family:{c["family"]};'
             f'font-size:12.5px;line-height:1.6;color:#8C8C8C"><a href="{c["home"][1]}" style="color:#555555;text-decoration:none">{e(c["home"][0])}</a>'
             f'<span style="color:#C49A3C;margin:0 7px">›</span><a href="{c["kn"][1]}" style="color:#555555;text-decoration:none">{e(c["kn"][0])}</a>'
             f'<span style="color:#C49A3C;margin:0 7px">›</span><span style="color:#8C8C8C">{e(h1)}</span></nav>')
    footer = open(os.path.join(pillar.DATA, "_parts", f"footer.{lang}.part"), encoding="utf-8").read().rstrip("\n")
    made = data["published"].replace("-", ".")
    page = f"""<!DOCTYPE html>
<html lang="{c['html_lang']}">
<head>
<link rel="icon" type="image/svg+xml" href="/img/favicon.svg">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
{ga_tag.TAGS}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<!-- scripts/build_reading_guides.py が scripts/data/reading_guides.json と各コラムの頁の字から作る頁（手で直さない） -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="style" href="{c['font']}" onload="this.onload=null;this.rel='stylesheet'">
<noscript><link rel="stylesheet" href="{c['font']}"></noscript>
<style>
{pillar.CSS % {"family": c["family"]}}{CSS_MORE}</style>
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
{alt_html}
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}{c['og_img']}">
<meta property="og:site_name" content="ScienceX">
<meta property="og:locale" content="{c['og_locale']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{BASE}{c['og_img']}">
{jsonld(ld_page)}
{jsonld(ld_bc)}
{jsonld(ld_list)}
<link rel="stylesheet" href="/theme.css">
</head>
<body>
<script src="/header.js"></script>
{crumb}
<div class="article-header">
  <div class="header-inner">
    <div class="header-meta">
      <span class="header-tag">{e(c['tag'])}</span>
      <time class="header-date" datetime="{data['published']}">{e(c['made'])} {made}</time>
    </div>
    <h1>{e(h1)}</h1>
    <p class="header-desc">{e(c['lead'].format(n=n))}</p>
  </div>
</div>
<div class="article-body" data-scix-reading-guide="{slug}">
<a target="_top" href="{c['kn'][1]}" class="back-link">{e(c['back'])}</a>

<p class="rg-note">{e(c['note'] + (c['note_ref'] if named else ''))}</p>

<nav class="guide-toc" aria-label="{e(c['toc'])}">
<div class="box-label">{e(c['toc'])}</div>
<ol>
{chr(10).join(toc)}
</ol>
</nav>

{chr(10).join(body)}

<section id="cols" class="rg-more">
{pillar_html}

{others_html}
</section>

{end_html}

</div>

{footer}
</body>
</html>
"""
    info = dict(slug=slug, lang=lang, path=me, title=title, desc=desc, h1=h1, n=n, items=[x["col"] for x in items], prev=[p["col"] for p in prevs],
                dropped=dropped, dest=dest, market_href=m_href, heads=heads)
    return page, errs, info


# ---------------- 検査 ----------------
def frame_text(page: str) -> str:
    """頁の画面の字のうち、コラムから引いた字（題・紹介文・前の回の題）と下の帯を除いた物＝データと枠の字。"""
    b = page[page.find("<body"):page.find("<!-- ScienceX Footer")]
    b = re.sub(r"<(script|style)\b.*?</\1>", " ", b, flags=re.S)
    b = re.sub(r'<blockquote class="rg-quote".*?</blockquote>', " ", b, flags=re.S)
    b = re.sub(r'<p class="rg-(?:title|prev)">.*?</p>', " ", b, flags=re.S)
    b = re.sub(r'<nav class="rg-links".*?</nav>', " ", b, flags=re.S)   # 行き先の頁の題（あわせて読む案内・ほかの読む順のガイド）
    return b


def check_page(rel: str, page: str, g: dict, info: dict) -> list:
    errs = []
    vis = frame_text(page)
    txt = html.unescape(re.sub(r"<[^>]+>", " ", vis))
    for rx, why in pillar.BANNED:
        m = rx.search(vis) if "href" in rx.pattern else rx.search(txt)   # 下の帯（全頁で同じ）は見ない
        if m:
            errs.append(f"{rel}: {why}（{m.group(0)[:30]}）")
    if width(info["title"]) > TITLE_MAX:
        errs.append(f"{rel}: 題が長い（表示幅 {width(info['title'])}・{TITLE_MAX} まで）")
    if not 70 <= width(info["desc"]) <= DESC_MAX:
        errs.append(f"{rel}: 説明の長さ（表示幅 {width(info['desc'])}・70〜{DESC_MAX}）")
    if info["n"] < 3:
        errs.append(f"{rel}: 並べたコラムが少ない（{info['n']}本）")
    mark = page_mark(info["slug"], info["lang"])
    if len(mark) > 48 or not entry.SITE_MARK_RX.match(mark):
        errs.append(f"{rel}: マーケットの来訪の表が読めない印 {mark}")
    if info["dest"] not in entry.DEST:
        errs.append(f"{rel}: マーケットの行き先が決まった頁でない {info['dest']}")
    tg = re.findall(r'data-cta="end" data-cta-target="([a-z_]+)"', page)
    if tg.count("market") != 1:
        errs.append(f"{rel}: 終わりの蓄電所マーケットへのリンクが1本でない")
    if "contact" not in tg:
        errs.append(f"{rel}: 終わりに問い合わせが無い")
    if '"FAQPage"' in page or '"HowTo"' in page or '"Article"' in page:
        errs.append(f"{rel}: 付けない構造化データ（Article・FAQPage・HowTo）がある")
    used = set(info["items"] + info["prev"])
    if info["lang"] != "ja" and used & LAND_COLS:
        errs.append(f"{rel}: 土地の持ち主向けのコラムは日本語の頁だけ（{sorted(used & LAND_COLS)}）")
    if info["slug"] != SELLER_SLUG and used & LAND_SELLER_ONLY:
        errs.append(f"{rel}: 用地の値段・貸し借りのコラムを並べてよいのは {SELLER_SLUG} だけ（{sorted(used & LAND_SELLER_ONLY)}）")
    for h in re.findall(r'href="(/[^"#?]*)', page[page.find("<body"):page.find("<!-- ScienceX Footer")]):
        if h != "/" and not pillar.file_of(h) and not h.startswith("/" + PREFIX) and not h.startswith("/en/" + PREFIX):
            errs.append(f"{rel}: 行き先の頁が無い {h}")
    return errs


SM_BEGIN = "  <!-- 読む順のガイド（scripts/build_reading_guides.py が書く・手で直さない） -->"
SM_END = "  <!-- /読む順のガイド -->"


def sitemap_text(data: dict) -> str:
    rows = []
    for lang in ("ja", "en"):
        for g in data["guides"]:
            if lang not in g:
                continue
            ls = langs_of(g)
            alt = "".join(f'<xhtml:link rel="alternate" hreflang="{F[x]["hreflang"]}" href="{BASE + me_path(g["slug"], x)}"/>' for x in ls)
            alt += f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE + me_path(g["slug"], "en" if "en" in ls else "ja")}"/>'
            rows.append(f"  <url><loc>{BASE + me_path(g['slug'], lang)}</loc>{alt}<priority>0.8</priority><lastmod>{g.get('modified') or data['modified']}</lastmod></url>")
    block = SM_BEGIN + "\n" + "\n".join(rows) + "\n" + SM_END
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    if SM_BEGIN in sm:
        return re.sub(re.escape(SM_BEGIN) + r".*?" + re.escape(SM_END), lambda _m: block, sm, count=1, flags=re.S)
    return sm.replace("</urlset>", block + "\n</urlset>", 1)


def check_data(data: dict) -> list:
    """データの形: 書いてよい鍵だけ（説明の文を足す置き場を作らない）・住所の形・同じ頁の中の重なり。全部のコラムの一覧は /knowledge が持つ。"""
    errs = []
    if set(data) - {"_note", "published", "modified", "guides"}:
        errs.append(f"データに決まっていない鍵: {sorted(set(data) - {'_note', 'published', 'modified', 'guides'})}")
    seen_slugs, placed = set(), set()
    for g in data["guides"]:
        slug = g.get("slug", "")
        if not SLUG_RX.match(slug) or slug in seen_slugs:
            errs.append(f"頁の名前の形が違うか、重なっている: {slug!r}")
        seen_slugs.add(slug)
        extra = set(g) - {"slug", "modified", "market", "sell_form", "pillar", "ja", "en", "sections"}
        if extra:
            errs.append(f"{slug}: 決まっていない鍵 {sorted(extra)}")
        if "ja" not in g:
            errs.append(f"{slug}: 日本語が無い")
        for lang in langs_of(g):
            ex = set(g[lang]) - {"h1", "title", "sections"}
            if ex:
                errs.append(f"{slug}.{lang}: 決まっていない鍵 {sorted(ex)}（問い・題の短い名前・並びの見出しだけ）")
            if width(g[lang].get("title", "")) > 44:
                errs.append(f"{slug}.{lang}: 題の短い名前が長い（表示幅44まで）: {g[lang].get('title', '')!r}")
            for s in [g[lang].get("h1", ""), g[lang].get("title", "")] + list(g[lang].get("sections", [])):
                if not s or len(s) > 80 or "<" in s:
                    errs.append(f"{slug}.{lang}: 問い・見出しが空か長すぎる（80字まで）: {s[:40]!r}")
        if g.get("market") not in entry.DEST:
            errs.append(f"{slug}: マーケットの行き先が決まった頁でない {g.get('market')!r}")
        here = []
        for items in g.get("sections", []):
            for it in items:
                col, prev = norm_item(it)
                for x in [col] + prev:
                    if not COL_RX.match(x):
                        errs.append(f"{slug}: コラムの名前の形が違う {x!r}")
                    here.append(x)
        dup = sorted({x for x in here if here.count(x) > 1})
        if dup:
            errs.append(f"{slug}: 同じ頁に同じコラムが2度 {dup}")
        placed |= set(here)
    all_cols = guide_columns()
    releases = release_columns()
    if placed & releases:
        errs.append(f"プレスリリースの記事は読む順に並べない: {sorted(placed & releases)}")
    if placed - all_cols:
        errs.append(f"並べられないコラム: {sorted(placed - all_cols)}")
    return errs


def build() -> tuple[dict, list, list]:
    data = load()
    errs = check_data(data)
    projects = entry._projects()
    out, infos = {}, []
    for g in data["guides"]:
        for lang in langs_of(g):
            page, e, info = render(g, lang, data, projects)
            rel = me_path(g["slug"], lang).lstrip("/") + ".html"
            errs += e + check_page(rel, page, g, info)
            out[rel] = page
            infos.append(info)
    out["sitemap.xml"] = sitemap_text(data)
    return out, errs, infos


def main() -> int:
    out, errs, infos = build()
    if "--check" in sys.argv:
        drift = [r for r, p in out.items() if not os.path.isfile(os.path.join(ROOT, r)) or open(os.path.join(ROOT, r), encoding="utf-8").read() != p]
        for r in drift:
            print(f"ずれ: {r}（python3 scripts/build_reading_guides.py を回す）")
        for e in errs:
            print("決まり:", e)
        print(f"読む順のガイド {len(out) - 1} 本＋sitemap の区画・ずれ {len(drift)}・決まりの指摘 {len(errs)}")
        return 1 if (drift or errs) else 0
    if errs:
        for e in errs:
            print("決まり:", e)
        print("決まりの指摘があるので書かない")
        return 1
    for r, p in out.items():
        fp = os.path.join(ROOT, r)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, "w", encoding="utf-8").write(p)
    for i in infos:
        print(f"  {i['path']}  並べた {i['n']} 本・前の回 {len(i['prev'])} 本・落とした {len(i['dropped'])} 本 → {i['dest']}")
    print(f"読む順のガイドを書いた: {len(out) - 1} 本＋sitemap の区画")
    return 0


if __name__ == "__main__":
    sys.exit(main())
