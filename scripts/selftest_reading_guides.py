#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""読む順のガイド（scripts/build_reading_guides.py）の自己検査。リポジトリの今の頁と並びのデータで確かめる（外へは出ない）。

    python3 scripts/selftest_reading_guides.py            # 生成器の中身（コラムの今の字から作った結果）を見る。書いてある頁が古いのは知らせるだけ
    python3 scripts/selftest_reading_guides.py --strict   # 書いてある頁が古いのも NG（頁を作り直した後・PR の前）

見る事:
  1. データの形（書いてよい鍵だけ＝説明の文を足す置き場が無い）・日本語のコラム全部（プレスリリースの記事を除く）がどれかの頁に並んでいる
  2. 頁に出るコラムの題・紹介文・日付が、そのコラムの頁の字と一字ずつ同じ（言い換え・切り詰めが無い）
  3. 画面の字のうち、コラムから引いた字を除いた残りが、データの字（問い・見出し）と生成器の枠の字だけ
  4. 構造化データ（CollectionPage・BreadcrumbList・ItemList）の数と順・canonical・hreflang の対
  5. 蓄電所マーケットへのリンク: 終わりに1本・印はマーケットの来訪の表が読める形・行き先は決まった入口
  6. 新旧の並び（前の回は新しい方より前の日付・前の回は並びの番号に入らない）
  7. 土地の持ち主向けのコラムは英語の頁に出ない・用地の値段と貸し借りの3本は売る人の頁だけ
  8. sitemap.xml と llms.txt に全部の頁が載っている・書いてある頁と生成の結果が同じ（違いは --strict の時だけ NG）
  9. 悪い入力を止める（説明の鍵を足す・同じコラムを2度・前の回の方が新しい・無いコラム）
"""
from __future__ import annotations  # launchd の python3 は 3.9

import copy
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import add_column_market_entry as entry  # noqa: E402
import build_reading_guides as rg  # noqa: E402

FAILS: list = []
N = [0]


def ok(cond: bool, what: str) -> None:
    N[0] += 1
    if not cond:
        FAILS.append(what)
        print("NG:", what)


STALE: list = []


def stale(what: str) -> None:
    """書いてある頁が古い（コラムの題・紹介文・日付が後から変わった）。--strict の時だけ NG に数える。
    コラムの字は週次の自動更新でも変わるので、ふだんの検査（CI）では知らせるだけにして、生成器の中身の検査を止めない。"""
    STALE.append(what)
    print(("NG: " if STRICT else "古い: ") + what)
    if STRICT:
        FAILS.append(what)


STRICT = "--strict" in sys.argv


def raw_column(col: str, lang: str) -> dict:
    """生成器を通さずに、コラムの頁から字を読む（突き合わせの相手）。"""
    s = open(rg.col_file(col, lang), encoding="utf-8").read()
    t = html.unescape(re.search(r"<title>(.*?)</title>", s, re.S).group(1)).strip()
    d = html.unescape(re.search(r'<meta name="description" content="(.*?)"', s, re.S).group(1)).strip()
    return dict(title=re.sub(r"\s*(｜|\|)\s*(サイエンスエックス|ScienceX|Science X)(\s*ナレッジ|\s+Knowledge)?\s*$", "", t), desc=d,
                pub=re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', s).group(1),
                mod=re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})', s).group(1))


def text(h: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def main() -> int:
    data = rg.load()
    out, errs, infos = rg.build()

    # 1. データの形と、全コラム
    ok(not errs, f"決まりの指摘が無い: {errs[:3]}")
    all_cols = rg.guide_columns()   # プレスリリースの記事（目次の表の "kind": "release"）は並べない
    placed = set()
    for i in infos:
        if i["lang"] == "ja":
            placed |= set(i["items"]) | set(i["prev"])
    ok(placed and placed <= all_cols, f"並べているのは今あるコラムだけ・余る {sorted(placed - all_cols)[:5]}")
    # 2026-12-26: 柱の頁へまとめた並び（_reading.json）も、今あるコラムだけ・見出しと本がそろう・柱の頁に畳んで出ている
    moved = json.load(open(os.path.join(ROOT, "scripts", "data", "guides", "_reading.json"), encoding="utf-8"))
    for slug, langs in moved.items():
        for lang, secs in langs.items():
            page = open(os.path.join(ROOT, ("en/" if lang == "en" else "") + slug + ".html"), encoding="utf-8").read()
            cols = [x for _h, cs in secs for x in cs]
            ok(all(h and cs for h, cs in secs) and set(cols) <= all_cols and len(cols) == len(set(cols)), f"{slug}.{lang}: 並びの形")
            miss = [x for x in cols if os.path.isfile(rg.col_file(x, lang)) and f'href="{rg.col_path(x, lang)}"' not in page]
            ok(not miss and page.count('<details class="guide-rest">') == 1, f"{slug}.{lang}: 読む順の並びが柱の頁にある・足りない {miss[:5]}")

    by = {(i["slug"], i["lang"]): i for i in infos}
    for i in infos:
        rel = i["path"].lstrip("/") + ".html"
        page = out[rel]
        lang = i["lang"]
        body = page[page.find("<body"):page.find("<!-- ScienceX Footer")]

        # 2. 引いた字が、コラムの頁の字と同じ
        lis = re.findall(r'<li id="c(\d+)">(.*?)\n</li>', body, re.S)
        ok([int(n) for n, _ in lis] == list(range(1, i["n"] + 1)), f"{rel}: 番号が1から通し")
        ok(len(lis) == len(i["items"]) == i["n"], f"{rel}: 並びの数")
        for (no, li), col in zip(lis, i["items"]):
            src = raw_column(col, lang)
            a = re.search(r'<p class="rg-title"><a target="_top" href="([^"]+)">(.*?)</a></p>', li, re.S)
            q = re.search(r'<blockquote class="rg-quote" cite="([^"]+)">(.*?)</blockquote>', li, re.S)
            ok(bool(a) and a.group(1) == rg.col_path(col, lang) and html.unescape(a.group(2)) == src["title"], f"{rel} {col}: 題と住所がコラムの頁と同じ")
            ok(bool(q) and html.unescape(q.group(2)) == html.unescape(rg.name_refs(html.escape(src["desc"], quote=True), lang)) and q.group(1) == rg.BASE + rg.col_path(col, lang), f"{rel} {col}: 紹介文がコラムの頁と一字ずつ同じ（番号の参照だけ頁の名前）")
            times = re.findall(r'<time datetime="(\d{4}-\d{2}-\d{2})">(\d{4}-\d{2}-\d{2})</time>', li.split('<p class="rg-prev">')[0])
            ok(times == [(src["pub"], src["pub"]), (src["mod"], src["mod"])], f"{rel} {col}: 公開日と更新日がコラムの頁と同じ")
            ok(rg.BASE + rg.col_path(col, lang) + "</p>" in li, f"{rel} {col}: 住所が画面に出ている")
            ok(os.path.isfile(rg.col_file(col, lang)), f"{rel} {col}: 行き先の頁がある")

        # 3. 残りの字は、データの字と枠の字だけ
        c = rg.F[lang]
        g = next(x for x in data["guides"] if x["slug"] == i["slug"])
        rest = rg.frame_text(page)
        rest = re.sub(r'<p class="rg-meta">.*?</p>', " ", rest, flags=re.S)
        rest = re.sub(r"<nav data-scix-breadcrumb.*?</nav>", " ", rest, flags=re.S)
        rest = text(rest)
        dest = i["dest"]
        allowed = [c["tag"], c["made"] + " " + data["published"].replace("-", "."), g[lang]["h1"], c["lead"].format(n=i["n"]), c["back"], c["note"] + c["note_ref"], c["note"],
                   c["toc"], c["next"], c["market"]["sell" if dest == "/needs" else "buy"], entry.LINK_FMT[lang] % entry.LINK[lang][dest],
                   c["contact"][0], c["contact"][1], c["contact"][3]]
        if g.get("sell_form") and c["sell"]:
            allowed += [c["sell"][0], c["sell"][1]]
        for k, h in enumerate(i["heads"], 1):
            allowed += [h, f"{k}. {h}"]
        allowed += [str(k) for k in range(1, i["n"] + 1)]
        for s in sorted(set(allowed), key=len, reverse=True):
            rest = rest.replace(s, " ")
        ok(not re.sub(r"[\s.。]+", "", rest), f"{rel}: データと枠に無い字が画面にある: {rest.strip()[:80]!r}")

        # 4. 構造化データ・canonical・hreflang
        lds = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">\n(.*?)\n</script>', page, re.S)]
        types = [x["@type"] for x in lds]
        ok(types == ["CollectionPage", "BreadcrumbList", "ItemList"], f"{rel}: 構造化データは CollectionPage・BreadcrumbList・ItemList（{types}）")
        url = rg.BASE + i["path"]
        cp, bc, il = lds
        ok(cp["url"] == url and cp["mainEntity"]["@id"] == il["@id"] and cp["breadcrumb"]["@id"] == bc["@id"], f"{rel}: CollectionPage の結び")
        ok(cp["datePublished"] == data["published"] and cp["dateModified"] == (next(g for g in data["guides"] if g["slug"] == i["slug"]).get("modified") or data["modified"]) and cp["dateModified"] >= cp["datePublished"], f"{rel}: 頁の日付")
        ok(il["numberOfItems"] == i["n"] == len(il["itemListElement"]), f"{rel}: ItemList の数")
        ok([x["position"] for x in il["itemListElement"]] == list(range(1, i["n"] + 1)), f"{rel}: ItemList の順")
        ok([x["url"] for x in il["itemListElement"]] == [rg.BASE + rg.col_path(col, lang) for col in i["items"]], f"{rel}: ItemList の住所が画面の並びと同じ")
        ok(bc["itemListElement"][-1]["item"] == url and bc["itemListElement"][-1]["name"] == g[lang]["h1"], f"{rel}: パンくずの終わり")
        ok(f'<link rel="canonical" href="{url}">' in page, f"{rel}: canonical")
        ok(page.count("<h1>") == 1 and f"<h1>{html.escape(g[lang]['h1'], quote=True)}</h1>" in page, f"{rel}: h1 は問いの1つだけ")
        alts = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', page))
        want = {rg.F[x]["hreflang"]: rg.BASE + rg.me_path(i["slug"], x) for x in rg.langs_of(g)}
        want["x-default"] = rg.BASE + rg.me_path(i["slug"], "en" if "en" in g else "ja")
        ok(alts == want, f"{rel}: hreflang の対（{alts}）")
        ok('content="index,follow' in page and "noindex" not in page, f"{rel}: 検索に載せる")
        ok(rg.width(i["title"]) <= rg.TITLE_MAX and g[lang]["title"] in i["title"], f"{rel}: 題は短い名前から作り、表示幅 {rg.TITLE_MAX} まで（{rg.width(i['title'])}）")
        ok(70 <= rg.width(i["desc"]) <= rg.DESC_MAX and i["desc"].startswith(g[lang]["h1"]), f"{rel}: 説明は問いから始まり、表示幅 70〜{rg.DESC_MAX}（{rg.width(i['desc'])}）")
        ok(f'<meta name="description" content="{html.escape(i["desc"], quote=True)}">' in page, f"{rel}: 説明が head にある")

        # 5. 蓄電所マーケットへのリンク
        m = re.findall(r'href="(https://dealroom\.scix\.co\.jp[^"]*)"', body)
        ok(len(m) == 1, f"{rel}: マーケットへのリンクは1本（{len(m)}）")
        if m:
            mm = re.match(r"^https://dealroom\.scix\.co\.jp(/[a-z/-]*)?\?src=([A-Za-z0-9_-]+)$", html.unescape(m[0]))
            ok(bool(mm), f"{rel}: マーケットのリンクの形 {m[0]}")
            if mm:
                mark = mm.group(2)
                ok(len(mark) <= 48 and bool(entry.SITE_MARK_RX.match(mark)), f"{rel}: 印はマーケットの来訪の表が読める形 {mark}")
                ok(mark == "site-" + i["slug"] + ("-en" if lang == "en" else ""), f"{rel}: 印は header.js の頁の印と同じ {mark}")
                p = mm.group(1) or "/"
                p_ja = p if lang == "ja" else (re.sub(r"^/en", "", p) or "/")
                ok(p_ja == dest and dest in entry.DEST and (lang == "ja" or p.startswith("/en")), f"{rel}: 行き先は決まった入口 {p}")
        ok(not re.search(r"\d\s*(?:億|万)?円|税抜|税込|¥", text(rg.frame_text(page))), f"{rel}: 枠の字に価格が無い")

        # 6. 新旧
        for col, prev in [(rg.norm_item(it)) for items in g["sections"] for it in items]:
            for p in prev:
                if rg.column(p, lang) and rg.column(col, lang):
                    ok(raw_column(p, lang)["pub"] < raw_column(col, lang)["pub"], f"{rel}: 前の回 {p} は {col} より前の公開")
                    ok(p in i["prev"] and p not in i["items"], f"{rel}: 前の回 {p} は番号の並びに入らない")
                    ok(f'class="rg-prev">{c["prev"]}: <a target="_top" href="{rg.col_path(p, lang)}">' in page, f"{rel}: 前の回 {p} が小さく添えてある")

        # 7. 土地の持ち主向けのコラム
        used = set(i["items"]) | set(i["prev"])
        ok(lang == "ja" or not (used & rg.LAND_COLS), f"{rel}: 英語の頁に土地の持ち主向けのコラムが無い")
        ok(i["slug"] == rg.SELLER_SLUG or not (used & rg.LAND_SELLER_ONLY), f"{rel}: 用地の値段・貸し借りの3本は売る人の頁だけ")
        ok(not re.search(r"土地の持ち主|土地をお持ちの方|地主|landowner", g[lang]["h1"] + " ".join(g[lang]["sections"]), re.I), f"{rel}: 問い・見出しで土地の持ち主を呼ばない")

        # 8. 書いてある頁・sitemap・llms.txt
        fp = os.path.join(ROOT, rel)
        ok(os.path.isfile(fp), f"{rel}: 頁のファイルがある")
        if os.path.isfile(fp) and open(fp, encoding="utf-8").read() != page:
            stale(f"{rel}: 書いてある頁が、コラムの今の字から作り直した結果と違う（python3 scripts/build_reading_guides.py を回す）")
        sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
        ok(sm.count(f"<loc>{url}</loc>") == 1, f"{rel}: sitemap に1行")
        ok(f"]({url}):" in open(os.path.join(ROOT, "llms.txt"), encoding="utf-8").read(), f"{rel}: llms.txt に載っている（python3 scripts/build_llms_txt.py）")
        # ほかの読む順のガイドへ結んでいる（同じ言葉の頁の全部）
        for o in data["guides"]:
            if o["slug"] != i["slug"] and lang in o:
                ok(f'href="{rg.me_path(o["slug"], lang)}"' in body, f"{rel}: {o['slug']} へ結んでいる")
        # 英語の頁は、英語の頁があるコラムだけ
        if lang == "en":
            ja = by[(i["slug"], "ja")]
            ok(set(i["items"]) <= set(ja["items"]) and set(ja["items"]) - set(i["items"]) == set(i["dropped"]), f"{rel}: 英語の頁は日本語の並びから英語の無いコラムを落とした物")
    if out["sitemap.xml"] != open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read():
        stale("sitemap.xml の区画が生成の結果と違う（python3 scripts/build_reading_guides.py を回す）")
    ok(out["sitemap.xml"].count(rg.SM_BEGIN) == 1 and out["sitemap.xml"].count(rg.SM_END) == 1, "sitemap の区画は1つ")

    # 9. 悪い入力を止める
    def bad(mut, what):
        d = copy.deepcopy(data)
        mut(d)
        e = rg.check_data(d)
        if not e:
            projects = entry._projects()
            for g in d["guides"]:
                for lang in rg.langs_of(g):
                    try:
                        _p, e2, _i = rg.render(g, lang, d, projects)
                    except Exception as ex:  # noqa: BLE001  形が崩れた入力は例外でも止まればよい
                        e2 = [str(ex)]
                    e += e2
        ok(bool(e), f"悪い入力を止める: {what}")

    bad(lambda d: d["guides"][0]["ja"].update(desc="新しく書いた説明"), "頁に説明の鍵を足す")
    bad(lambda d: d["guides"][0].update(note="新しく書いた文"), "頁に決まっていない鍵を足す")
    bad(lambda d: d["guides"][0]["sections"][0].append({"col": "column-biz", "desc": "x"}) or d["guides"][0]["sections"][0].append("column-biz"), "同じコラムを2度")
    bad(lambda d: d["guides"][0]["sections"][0].append("column-does-not-exist"), "無いコラム")
    bad(lambda d: d["guides"][0]["sections"].pop(), "見出しの数と並びの数が違う・コラムが並びから落ちる")
    bad(lambda d: d["guides"][0].update(market="/catalog/type/unknown"), "決まっていないマーケットの行き先")
    bad(lambda d: d["guides"][0]["ja"].update(h1="x" * 81), "長すぎる問い")
    bad(lambda d: d["guides"][0]["ja"].update(title="長" * 23), "長すぎる題の短い名前")

    def swap_prev(d):
        for g in d["guides"]:
            for items in g["sections"]:
                for k, it in enumerate(items):
                    if isinstance(it, dict) and it.get("prev"):
                        items[k] = {"col": it["prev"][0], "prev": [it["col"]]}
                        return
        # データに前の回が1つも無い時は、同じ頁を前の回に置く（日付が同じ＝前の回が新しくない）
        items = d["guides"][0]["sections"][0]
        c = items[0] if isinstance(items[0], str) else items[0]["col"]
        items[0] = {"col": c, "prev": [c]}
    bad(swap_prev, "前の回の方が新しい")

    print(f"読む順のガイドの自己検査: {N[0]} 項目・NG {len(FAILS)}・古い頁 {len(STALE)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
