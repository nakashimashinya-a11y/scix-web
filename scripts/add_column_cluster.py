#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""コラムから、そのまとまり（トピッククラスター）の柱の頁へ結ぶ。

各コラム（日英中）に2つを足す。どちらも本文（中島さんの文）と h1 の外で、何度回しても同じ結果になる。
  1. 「このテーマの全体像: <柱の頁の題>」の1行（<!-- scix-cluster:begin --> … <!-- scix-cluster:end --> で囲む）。
     置き場は末尾の区画の並び（よくある質問 → 役割分け → この1行）の最後＝著者の箱の直前
     （著者の箱が無ければ本文の箱の終わりの手前）。並びの順は column_blocks.py の ORDER。
  2. パンくずの段: 画面のパンくず（nav[data-scix-breadcrumb]）の最後の段の前に柱の頁を1段（a[data-scix-cluster]）、
     構造化データの BreadcrumbList の最後の段の前にも同じ頁を1段。
柱の頁がその言葉に無いまとまり（例: 接続検討の柱は日本語だけ）は、その言葉のコラムには足さない。柱の頁そのものにも足さない。
土地の持ち主向けのコラム（land-buyback・land-lease・land-value）には足さない（O16-5）。

プレスリリースの記事（目次の表の "kind": "release"・2026-12-26）は、本文末の1行は置き、柱の頁のパンくずの段は置かない（画面は ホーム › ナレッジ › プレスリリース › 題）。
まとまり9個は、2026-11-22 のコラムの棚卸し（U4_clusters.csv）のとおり。柱の頁は新しい5本（scripts/build_guides.py）と、
今ある4本（/column-jcstar・/qa〔英語は /en/market-entry-guide・中国語は /zh-guide-japan-bess-market〕・/column-study-reply・/column-tax）。

    python3 scripts/add_column_cluster.py            # 書き換える
    python3 scripts/add_column_cluster.py --check    # 書き換えずに、ずれているかだけ見る（ずれていれば 1）
    python3 scripts/add_column_cluster.py --root DIR # 別の木で試す

2026-11-22 中島「これ全部やって。売上UPのために徹底的に進めて。すべて漏らさずやって。」（Gemini の助言の指令1）。
コラムを変える PR が入ったら、ほかの区画の生成器の後にこれを回す（--check が 0 になるまで）。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import glob
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import column_blocks as cb  # noqa: E402  区画の置き場と並びの共通部品

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if "--root" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--root") + 1])
BASE = "https://www.scix.co.jp"
B, E = "<!-- scix-cluster:begin -->", "<!-- scix-cluster:end -->"
LAND = {"land-buyback", "land-lease", "land-value", "land-zoning"}   # 土地の持ち主向け（O16-5・コラムの持ち場の column_blocks.py と同じ4本）
# 市場リサーチの柱（2026-12-20 中島「２MW蓄電池ってさ、コラムというより毎日更新しているから位置づけ違うよね。市場リサーチに近いよね」→「ぜんぶやって」）。
# 「2MW の蓄電所は、どこで、いくら稼げるか」の8頁は、パンくずが ホーム › 市場リサーチ › … になり、ナレッジのまとまりの1行も置かない（組むのは column56 の c56build＝
# c56_research.apply_page）。C3 の並びの字は c56build の update_cluster・assert_hand_edits が見るので残し、ここで外す。
RESEARCH_PILLAR = re.compile(r"^bess-earnings(?:-[a-z]+)?$")

# まとまり: (柱の頁 {言葉: 住所}, 属するコラムの slug)
CLUSTERS = {
    "C1": ({"ja": "/guide-balancing-market", "en": "/en/guide-balancing-market", "zh": "/zh-guide-balancing-market"},
           "eprx balancing-market area-data day-ahead balancing-market-primary balancing-market-future balancing-market-penalty price-cap balancing-saturation balancing-saturation-volume balancing-saturation-supply "
           "balancing-saturation-floor bidding-ceiling bidding-ceiling-law bidding-ceiling-calc bidding-ceiling-market bidding-ceiling-monitoring price-cap-why price-cap-after price-cap-next bidding-ceiling-costs bidding-ceiling-recovery bidding-ceiling-review balancing-saturation-pumped balancing-saturation-grid aggregator-fee "
           "aggregators aggregators-roster aggregators-volume aggregators-pricing aggregators-overseas aggregators-switching aggregators-models aggregators-contract aggregators-self "
           "balancing-stats balancing-stats-quantity balancing-stats-bids balancing-stats-daily balancing-stats-abroad balancing-stats-connections balancing-stats-areas balancing-stats-offline balancing-stats-offline-price balancing-stats-tertiary2 balancing-stats-schedule balancing-stats-areas-east balancing-stats-areas-west balancing-stats-abroad-cases"),
    "C2": ({"ja": "/guide-capacity-lda", "en": "/en/guide-capacity-lda", "zh": "/zh-guide-capacity-lda"},
           "capacity-market lda auction long-term-contract long-term-contract-japan merchant capacity-market-battery lda-rounds capacity-market-rules"),
    "C3": ({"ja": "/guide-revenue-cost", "en": "/en/guide-revenue-cost", "zh": "/zh-guide-revenue-cost"},
           "revenue revenue-payment regional-revenue price-by-area cashflow construction-cost construction-cost-yen construction-cost-extra construction-cost-quote project-price-area project-price-forms project-price-seller biz "
           "bess-earnings bess-earnings-areas bess-earnings-day bess-earnings-sources bess-earnings-actuals "
           "bess-earnings-build bess-earnings-skill bess-earnings-markets"),
    "C4": ({"ja": "/guide-buy-sell", "en": "/en/guide-buy-sell", "zh": "/zh-guide-buy-sell"},
           "buyer-structures fit-solar-buyer trading project-price pricing transfer options buyer-check bess-buyer-questions bess-buyer-questions-grid bess-buyer-questions-land bess-buyer-questions-site bess-buyer-questions-equipment bess-buyer-questions-operating bess-buyer-questions-unasked financing financing-collateral financing-cases financing-review foreign-investor buyer-structures-payment buyer-structures-track buyer-structures-spc buyer-check-site buyer-check-equipment buyer-check-contract foreign-investor-fefta foreign-investor-tax"),
    "C5": ({"ja": "/column-study-reply"},
           "study-reply study-reply-2 study-reply-3 study-reply-4 grid grid-rules equipment nonfirm grid-charging grid-space contract-flow contracts low-voltage low-voltage-safety low-voltage-apply low-voltage-split low-voltage-market low-voltage-utilities low-voltage-cost development contracts-tariff contracts-charge contracts-study contracts-startup"),
    "C6": ({"ja": "/column-tax", "en": "/en/column-tax", "zh": "/zh-column-tax"},
           "tax investment-tax investment-tax-law investment-tax-practice investment-tax-schedule subsidies tax-lease tax-obligations tax-application tax-contract "
           "bess-tax-basics bess-tax-basics-timing bess-tax-basics-threshold bess-tax-basics-entity bess-tax-basics-holding bess-tax-basics-choice bess-tax-basics-subsidy bess-tax-basics-prefecture bess-tax-basics-town bess-tax-basics-company"),
    "C7": ({"ja": "/column-jcstar", "en": "/en/column-jcstar", "zh": "/zh-column-jcstar"},
           "jcstar jcstar-2027 jcstar-2027-list jcstar-2027-existing jcstar-2027-nationality jcstar-devices jcstar-auction jcstar-label"),
    "C8": ({"ja": "/guide-siting-risk", "en": "/en/guide-siting-risk", "zh": "/zh-guide-siting-risk"},
           "noise noise-distance noise-local noise-measure noise-schedule hazard-eal land-zoning land-value land-buyback land-lease land-contract land-permit land-farmland land-tax land-size land-distance four-labels om bess-insurance om-engineer om-workload om-downtime om-replace om-network om-fire bess-insurance-amount bess-insurance-bi bess-insurance-claim hazard-eal-calc hazard-eal-quake hazard-eal-check "
           "cubicle-transformer cubicle-transformer-cubicle cubicle-transformer-transformer cubicle-transformer-siting "
           "cubicle-transformer-law cubicle-transformer-supply cubicle-transformer-future cubicle-transformer-protection cubicle-transformer-standards cubicle-transformer-ehv cubicle-transformer-efficiency cubicle-transformer-life cubicle-transformer-inrush cubicle-transformer-grounding cubicle-transformer-clearance cubicle-transformer-disaster cubicle-transformer-oil cubicle-transformer-renewal cubicle-transformer-world cubicle-transformer-import cubicle-transformer-monitoring cubicle-transformer-sst"),
    "C9": ({"ja": "/qa", "en": "/en/market-entry-guide", "zh": "/zh-guide-japan-bess-market"},
           " ".join(["world-bess somosomo somosomo-2 somosomo-3 somosomo-4 somosomo-5 somosomo-6 somosomo-7 somosomo-nuclear somosomo-8 somosomo-9 somosomo-10 somosomo-11 somosomo-12 somosomo-13 somosomo-14 somosomo-15 somosomo-16 somosomo-17 somosomo-18 somosomo-19 somosomo-20"] + [f"somosomo-{i}" for i in range(2, 21)])),
}
LABEL = {"ja": "このテーマの全体像: ", "en": "The big picture on this topic: ", "zh": "本主题的全貌："}
FONT = {"ja": "'Noto Sans JP',sans-serif", "en": "'Noto Sans JP',sans-serif", "zh": "'Noto Sans SC','Noto Sans JP',sans-serif"}
SUFFIX_RX = re.compile(r"\s*(｜|\|)\s*(サイエンスエックス|ScienceX|Science X)\s*$")
SEP = '<span style="color:#C49A3C;margin:0 7px">›</span>'
# 画面のパンくずの区切りは頁によって3つの形がある（同じ見た目の › の実体参照・class="breadcrumb" の素の › ）
SEPS = (SEP, '<span style="color:#C49A3C;margin:0 7px">&rsaquo;</span>', " › ")


def file_of(p: str):
    p = p.strip("/")
    for c in (p + ".html", p + "/index.html"):
        if os.path.isfile(os.path.join(ROOT, c)):
            return c
    return None


def pillar_name(p: str) -> str:
    """柱の頁の題: <title> から会社名を落とし、最初の区切り（｜・—・──）の前（短すぎれば題のまま）。"""
    s = open(os.path.join(ROOT, file_of(p)), encoding="utf-8").read()
    t = SUFFIX_RX.sub("", html.unescape(re.search(r"<title>(.*?)</title>", s, re.S).group(1)).strip())
    head = re.split(r"\s*(?:｜|\||──|—)\s*", t, maxsplit=1)[0]
    return head if len(head) >= 6 else t


def targets():
    """(コラムのファイル, 言葉, 柱の住所)。"""
    out = []
    for _cid, (pillars, slugs) in CLUSTERS.items():
        for slug in slugs.split():
            if slug in LAND or RESEARCH_PILLAR.match(slug):
                continue
            for lg, pre in (("ja", "column-"), ("en", "en/column-"), ("zh", "zh-column-")):
                rel = pre + slug + ".html"
                pil = pillars.get(lg)
                if not pil or not file_of(pil) or not os.path.isfile(os.path.join(ROOT, rel)):
                    continue
                if "/" + rel[:-5] == pil:   # 柱の頁そのもの
                    continue
                out.append((rel, lg, pil))
    return out


def strip_mine(s: str, pillars: set) -> str:
    s = re.sub(re.escape(B) + r".*?" + re.escape(E) + r"\n?", "", s, flags=re.S)
    s = re.sub(r'<a data-scix-cluster [^>]*>.*?</a>(?:' + "|".join(re.escape(x) for x in SEPS) + ")", "", s)
    return s


def put_line(s: str, block: str) -> str:
    # 末尾の区画の並び（よくある質問 → 役割分け → この1行）の最後＝著者の箱の直前。
    # column_blocks.py の ORDER に cluster を載せてあるので、ほかの生成器を回しても並びは崩れない。
    pos = cb.end_anchor(s)
    if pos is not None:
        return cb.place(s, "cluster", block, pos)
    m = re.search(r"\n</div>\s*\n\s*(?:<!-- scix-column-cta|<!-- scix-entrances|<!-- ScienceX Footer)", s)
    if m:
        return s[:m.start() + 1] + block + s[m.start() + 1:]
    raise ValueError("置き場が見つからない")


def put_crumb(s: str, lg: str, pil: str, name: str) -> str:
    m = re.search(r"<nav\b[^>]*data-scix-breadcrumb[^>]*>.*?</nav>", s, re.S)
    if not m:
        return s
    nav = m.group(0)
    i, sep = max((nav.rfind(x), x) for x in SEPS)
    if i < 0:
        return s
    lim = 56 if lg == "en" else 36   # 今の柱の題は全部この字数に収まる（切らずに出す）
    short = name if len(name) <= lim else name[:lim - 1] + "…"
    style = "" if sep == " › " else ' style="color:#555555;text-decoration:none"'
    a = f'<a data-scix-cluster href="{pil}"{style}>{html.escape(short, quote=False)}</a>'
    nav2 = nav[:i + len(sep)] + a + sep + nav[i + len(sep):]
    return s[:m.start()] + nav2 + s[m.end():]


def fix_ld(s: str, pil: str, name: str, pillars: set) -> str:
    def one(m):
        try:
            o = json.loads(m.group(1))
        except ValueError:
            return m.group(0)
        if not isinstance(o, dict) or o.get("@type") != "BreadcrumbList":
            return m.group(0)
        before = json.dumps(o, sort_keys=True)
        items = [it for it in o.get("itemListElement", []) if str(it.get("item", "")).replace(BASE, "") not in pillars]
        if len(items) < 2:
            return m.group(0)
        items.insert(len(items) - 1, {"@type": "ListItem", "position": 0, "name": name, "item": BASE + pil})
        for n, it in enumerate(items, 1):
            it["position"] = n
        o["itemListElement"] = items
        if json.dumps(o, sort_keys=True) == before:
            return m.group(0)
        # 元の書式（1行か、字下げの幅）に合わせて書き、区画の外の書式の差分を出さない
        orig = m.group(1)
        lines = orig.strip().split("\n")
        if len(lines) == 1:
            dumped = json.dumps(o, ensure_ascii=False)
        else:
            ind = len(lines[1]) - len(lines[1].lstrip(" ")) or 2
            dumped = json.dumps(o, ensure_ascii=False, indent=ind)
            if re.search(r'^\s*\{ "@type": "ListItem"', orig, re.M):   # 段を1行ずつ書く元の形
                sp = " " * ind
                rows = ",\n".join(sp * 2 + "{ " + ", ".join(f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in it.items()) + " }"
                                  for it in items)
                head = {k: v for k, v in o.items() if k != "itemListElement"}
                dumped = "{\n" + "".join(f"{sp}{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},\n" for k, v in head.items()) \
                    + f'{sp}"itemListElement": [\n{rows}\n{sp}]\n}}'
        return m.group(0).replace(orig, dumped, 1)
    return re.sub(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', one, s, flags=re.S)


def release_slugs() -> set:
    """目次の表で "kind": "release" の記事（パンくずは ホーム › ナレッジ › プレスリリース › 題＝テーマと柱の段を置かない）。"""
    t = os.path.join(ROOT, "scripts", "data", "knowledge_toc.json")
    if not os.path.isfile(t):
        return set()
    tb = json.load(open(t, encoding="utf-8"))
    return {r["slug"] for th in tb["themes"] for r in th["rows"] if r.get("kind") == "release"}


def apply(s: str, lg: str, pil: str, name: str, pillars: set, crumb: bool = True) -> str:
    s = strip_mine(s, pillars)
    line = (f'{B}\n<p class="scix-cluster" data-scix-cluster style="margin:20px 0;padding:10px 16px;background:#F7F7F7;border:1px solid #E6E6E6;'
            f'border-radius:6px;font-family:{FONT[lg]};font-size:14px;line-height:1.8;color:#1F2A48">{html.escape(LABEL[lg], quote=False)}'
            f'<a target="_top" href="{pil}" style="color:#1F2A48;font-weight:700">{html.escape(name, quote=False)} →</a></p>\n{E}\n')
    s = put_line(s, line)
    if not crumb:
        return s
    s = put_crumb(s, lg, pil, name)
    return fix_ld(s, pil, name, pillars)


def main() -> int:
    check = "--check" in sys.argv
    pillars = {p for ps, _ in CLUSTERS.values() for p in ps.values()}
    names = {}
    releases = release_slugs()
    bad, n = 0, 0
    for rel, lg, pil in targets():
        if pil not in names:
            names[pil] = pillar_name(pil)
        p = os.path.join(ROOT, rel)
        s = open(p, encoding="utf-8").read()
        try:
            slug = re.sub(r"^(?:en/|zh-)?column-", "", rel[:-5])
            out = apply(s, lg, pil, names[pil], pillars, crumb=slug not in releases)
        except ValueError as e:
            print(f"止めた: {rel}（{e}）")
            bad = 1
            continue
        n += 1
        if out != s:
            if check:
                print("ずれ:", rel)
                bad = 1
            else:
                open(p, "w", encoding="utf-8").write(out)
    print(f"まとまりの行: 対象 {n} 頁・柱 {len(names)} 本" + ("（--check）" if check else "（書いた）"))
    return bad


if __name__ == "__main__":
    sys.exit(main())
