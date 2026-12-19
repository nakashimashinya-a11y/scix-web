#!/usr/bin/env python3
"""Generate CollectionPage + ItemList + BreadcrumbList JSON-LD for the three
knowledge hubs. 2026-12-19 から、目次の本体は scripts/build_knowledge_toc.py が表
scripts/data/knowledge_toc.json から組む。この台本はまずそれを呼んで目次を組み直し、
そのあと記事の一覧（ItemList）・件数・最終更新・トップの新着を焼く。

    python3 scripts/gen_knowledge_jsonld.py          # report only
    python3 scripts/gen_knowledge_jsonld.py --write  # apply

Re-run after adding a column so the ItemList stays in sync with the page.
新しい記事を足したら、先に scripts/kn_thumbs.py（記事の図から札の絵を作る）を回してから、これを回す。
図の無い記事は scripts/data/kn_keys.json に、記事の本文にある大事な数を足す（2026-12-18）。
ItemList の名前は各記事の頁の h1 のまま（ここで作らない）。

件数と日付（JA ハブとトップ）:
  * <!--S:kcount-->75<!--/S:kcount-->  … 記事数 = 目次の本編の数 + そもそも連載の子ページ数（従来の数え方のまま）
  * 「全N記事」 in the hub's <title> / meta description / og / twitter
  * <!--S:kdate-->…<!--/S:kdate-->  … 最新の datePublished
  * トップ（index.html）の <!--S:knew--> … 新しい3本（題は記事の h1）
ハブの <!--S:knew--> （新着4本）は build_knowledge_toc.py が組む。
"""
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_knowledge_toc as toc  # noqa: E402

BASE = "https://www.scix.co.jp"
MARKER = "<!-- scix-knowledge-jsonld -->"

HUBS = {
    "knowledge.html": {
        "url": f"{BASE}/knowledge",
        "lang_key": "ja",
        "name": "ナレッジ",
        "crumbs": [("ホーム", f"{BASE}/"), ("ナレッジ", f"{BASE}/knowledge")],
        "lang": None,
    },
    "en/knowledge.html": {
        "url": f"{BASE}/en/knowledge",
        "lang_key": "en",
        "name": "Knowledge",
        "crumbs": [("Home", f"{BASE}/en"), ("Knowledge", f"{BASE}/en/knowledge")],
        "lang": None,
    },
    "zh-knowledge.html": {
        "url": f"{BASE}/zh-knowledge",
        "lang_key": "zh",
        "name": "洞见",
        "crumbs": [("首页", f"{BASE}/zh"), ("洞见", f"{BASE}/zh-knowledge")],
        "lang": "zh-CN",
    },
}


def clean(fragment: str) -> str:
    text = re.sub(r"<br\s*/?>", " ", fragment)
    text = re.sub(r"<[^>]+>", "", text)
    return " ".join(html.unescape(text).split())


def meta(source: str, name: str) -> str:
    m = re.search(r'<meta name="%s" content="([^"]*)"' % name, source)
    return html.unescape(m.group(1)) if m else ""


def build(path: Path, cfg: dict) -> tuple[str, int]:
    src = path.read_text(encoding="utf-8")
    cards = hub_cards(path.as_posix(), src)
    if not cards:
        raise SystemExit(f"{path}: 目次の表に記事がありません")

    lead = []   # 棚の外の頁で一覧の頭に置く物（表の itemlist_lead・例: 英語の市場参入ガイド）
    for href in toc.table().get("itemlist_lead", {}).get(LANG[path.as_posix()], []):
        f = Path(href.lstrip("/") + ".html")
        m = re.search(r"<h1[^>]*>(.*?)</h1>", f.read_text(encoding="utf-8"), re.S) if f.exists() else None
        if not m:
            raise SystemExit(f"{href}: 頁か h1 が無い（knowledge_toc.json の itemlist_lead を直す）")
        lead.append({"href": href, "title": toc.h1_text(m.group(1))})
    items = [{"@type": "ListItem", "position": i, "url": BASE + c["href"], "name": c["title"]}
             for i, c in enumerate(lead + cards, 1)]

    title = re.search(r"<title>(.*?)</title>", src, re.S).group(1)
    collection = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": html.unescape(title).split("｜")[0].split("|")[0].strip(),
        "description": meta(src, "description"),
        "url": cfg["url"],
        "isPartOf": {"@type": "WebSite", "@id": BASE + "/#website", "name": "ScienceX", "url": BASE + "/"},
        "publisher": {"@type": "Organization", "@id": BASE + "/#organization", "name": "ScienceX"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(items),
            "itemListElement": items,
        },
    }
    if cfg["lang"]:
        collection["inLanguage"] = cfg["lang"]

    crumbs = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": n, "item": u}
            for i, (n, u) in enumerate(cfg["crumbs"], 1)
        ],
    }

    block = "%s\n<script type=\"application/ld+json\">\n%s\n</script>\n<script type=\"application/ld+json\">\n%s\n</script>" % (
        MARKER,
        json.dumps(collection, ensure_ascii=False, indent=2),
        json.dumps(crumbs, ensure_ascii=False, indent=2),
    )
    return block, len(items)


NEW_DAYS = 45
S_MARK = re.compile(r"(<!--S:(kcount|kdate|knew)-->)(.*?)(<!--/S:\2-->)", re.S)
LANG = {"knowledge.html": "ja", "en/knowledge.html": "en", "zh-knowledge.html": "zh"}
PIC_LANG = LANG
# 前の形（テーマの区画に札を並べた頁）を読んでいた道具のための名前。いまは目次の表が正。
HUB_CARDS = {name: {"lang": lang} for name, lang in LANG.items()}


def date_published(slug: str) -> str:
    """column-xxx → datePublished from its Article JSON-LD ('' if absent)."""
    p = Path(slug.lstrip("/") + ".html")
    if not p.exists():
        return ""
    m = re.search(r'"datePublished":\s*"(\d{4}-\d{2}-\d{2})', p.read_text(encoding="utf-8"))
    return m.group(1) if m else ""


def hub_cards(name: str, src: str = "") -> list:
    """そのハブの本編の記事（href・cat・cat_title・num・title＝頁の h1・short＝目次の短い題・desc・date）。
    目次の表 scripts/data/knowledge_toc.json から読む（src は前の形の名残で使わない）。"""
    return toc.hub_cards(LANG[name])


def ja_cards(src: str = "") -> list:
    return hub_cards("knowledge.html")


def by_date(cards: list) -> list:
    """新しい順（日付・番号）。日付の無い記事は末尾に、目次の並びのまま。"""
    def key(c):
        n = re.match(r"\d+", c["num"] or "")
        return (c["date"], int(n.group(0)) if n else 0)
    dated = sorted((c for c in cards if c["date"]), key=key, reverse=True)
    return dated + [c for c in cards if not c["date"]]


def stamp(src: str, values: dict) -> str:
    return S_MARK.sub(lambda m: m.group(1) + values[m.group(2)] + m.group(4) if m.group(2) in values else m.group(0), src)


def esc(t: str) -> str:
    return html.escape(t, quote=False)


def freshness(hub_src: str, index_path: Path, write: bool) -> str:
    """Stamp count / latest date into the JA hub, and count / date / 新着3枚 into the top page.
    Returns the (possibly rewritten) hub source."""
    cards = ja_cards()
    series_children = len(list(Path(".").glob("column-somosomo-*.html")))
    count = len(cards) + series_children
    dated = by_date([c for c in cards if c["date"]])
    latest = dated[0]["date"] if dated else ""

    # 全N記事 in title / meta / og / twitter
    head_end = hub_src.find("</head>")
    hub = re.sub(r"全\d+記事", f"全{count}記事", hub_src[:head_end]) + hub_src[head_end:]
    ymd = latest.replace("-", ".")
    hub = stamp(hub, {"kcount": str(count), "kdate": ymd})

    idx_new = "\n".join(
        '          <a target="_top" href="%s" class="k-card">\n'
        '            <div class="k-num">COLUMN %s <span class="k-tag">%s</span></div>\n'
        '            <h4>%s</h4>\n'
        '            <p class="k-desc">%s</p>\n'
        '          </a>' % (c["href"], esc(c["num"]), esc(c["cat_title"]), esc(c["title"]), esc(c["desc"]))
        for c in dated[:3]
    )
    idx = index_path.read_text(encoding="utf-8")
    idx2 = stamp(idx, {"kcount": str(count), "kdate": ymd, "knew": "\n" + idx_new + "\n        "})
    print(f"freshness: 記事数 {count}（本編 {len(cards)} + 連載 {series_children}）・最終更新 {latest}・新着 {[c['num'] for c in dated[:4]]}")
    if write and idx2 != idx:
        index_path.write_text(idx2, encoding="utf-8")
    return hub


def main() -> int:
    write = "--write" in sys.argv
    tb = toc.table()
    bad = toc.problems(tb)
    for b in bad:
        print("  ✗", b)
    if bad:
        raise SystemExit("目次の表と頁が食い違う（scripts/data/knowledge_toc.json を直す）")
    for b in toc.notes(tb):   # 新しい記事の行が無い等＝目次は組むが、表に1行足す
        print("  △ 目次:", b)
    for name, cfg in HUBS.items():
        path = Path(name)
        src = path.read_text(encoding="utf-8")
        src = toc.apply(LANG[name], src, tb)          # 目次（地図・はじめに・テーマの棚・新着・入口）を組み直す
        if name == "knowledge.html":
            src = freshness(src, Path("index.html"), write)
        else:
            print(f"{name}: 新着 {[c['num'] for c in by_date(hub_cards(name))[:4]]}・本編 {len(hub_cards(name))} 本")
        if write:
            path.write_text(src, encoding="utf-8")
        block, n = build(path, cfg)
        if MARKER in src:
            src = re.sub(
                re.escape(MARKER) + r".*?</script>\s*<script type=\"application/ld\+json\">.*?</script>",
                lambda _: block, src, count=1, flags=re.S,
            )
        else:
            assert "</head>" in src, name
            src = src.replace("</head>", block + "\n</head>", 1)
        print(f"{name}: 記事 {n} 件を ItemList 化")
        if write:
            path.write_text(src, encoding="utf-8")
    print("書き込みました。" if write else "（--write を付けると反映します）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
