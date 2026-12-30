#!/usr/bin/env python3
"""コラムの本文の終わりに、その話に合う蓄電所マーケットの売り案件の頁への「1行の文＋リンク」を差す（2026-12-02）。

2026-12-17 から、読み始め（題のすぐ下）の1行はやめた＝本文の終わりだけ（中島「ナレッジの価値をなくしてまで広告しない」）。
前の頁に残っている読み始めの区画（scix-entry-top）は、回すたびに消す。

なぜ: コラムからマーケットへ進む人は約2%で、読み終わりの写真つきの案件の帯（market-strip.js）は、出す側と出さない側で差が無かった
（帯あり 594→10・帯なし 664→14）。毎朝の頁（/research/flash）で、読んだ管区の売り案件への1行の入口（header.js の 7h）は 94→10 だった。
読んでいる話に合う絞った一覧へ、文字の1行で運ぶ形をコラムにも入れる（帯はコラムから外した＝header.js の 7g）。

  行き先と文の表: scripts/data/column_market_entry.tsv（列 column・dest・top・end。日本語のコラム1本に1行）
    column … コラムの住所（/column-<slug>）
    dest   … マーケットの頁（/・/needs・/catalog/area|voltage|type|cod|stage/<…>。英語と中国語の頁は同じ道の /en の下＝英語の一覧）
    top    … 読み始めの1文（2026-12-17 から使わない。表の列は残す）
    end    … 監修の欄のすぐ前（関連の記事・出典・よくある質問・近い話題・全体像の、全部の後ろ）の1文
  英語・中国語のコラムは、日本語の行の行き先を使い、文は行き先ごとの決まった文（下の EN・ZH）。
  土地の持ち主向けの4本（column_blocks.LAND）には入れない（O16-5）。JA_ONLY_COLUMNS の頁は日本語だけなので、日本語の1本だけ。
  売上ラボの頁（column-bess-earnings*）にも入れない: 案件への案内は1つだけ（2026-12-27 中島「もっとシンプルにして」・add_column_entrances.py と同じ）。

  リンクの印: ?src=<頁の印>&pos=end
    頁の印は header.js の pageMark・stripMark と同じ形（col-<slug>・英語は -en・中国語は -zh）。マーケットの来訪の表
    （dealroom の functions/_lib/open_visits.ts の SITE_MARK_RX・48字まで）が読める形でない時は落とす（試験で止める）。
    pos はマーケットの来訪の表には残らない（表は src だけ）。GA4 の market_click の placement は col-end。
  GA4: 入れ物に data-placement="col-end"（header.js の 7a・7b の OWN_PLACEMENT）、リンクに data-cta（7f の cta_click）。
  件数・価格・案件の名前は書かない（O16-19・O07-60）。行き先の電圧・エリア・渡し方の案件が projects.json に1件も無い時は
  （マーケットの入口の頁は件数0だと404）、その回はマーケットのトップへ落とす。

本文と h1 は触らない。<!-- scix-entry-end:begin/end --> の目印で囲み、何度回しても同じ結果になる。

    python3 scripts/add_column_market_entry.py          # 書き換える
    python3 scripts/add_column_market_entry.py --check  # 書き換えずに、ずれているかだけ見る（ずれていれば 1）

2026-12-02 中島「全部今日」「ようは売上UPのしごとしろ」。
"""
import csv
import json
import os
import re
import sys

import column_blocks as cb

MARKET = "https://dealroom.scix.co.jp"
TABLE = os.path.join(cb.DATA, "column_market_entry.tsv")
# マーケットの来訪の表が読める頁の印（dealroom の functions/_lib/open_visits.ts の SITE_MARK_RX と同じ・48字まで）
SITE_MARK_RX = re.compile(r"^(top|top-card|knowledge|report(-\d{4}-\d{2}|-flash)?|(col|site)-[a-z0-9][a-z0-9-]{0,40})(-en|-zh)?$")
# 行き先（日本語の道）→ projects.json で数える欄と値（None＝数えない頁）
DEST = {
    "/": None,
    "/needs": None,
    "/catalog/type/completed": ("scheme", ("完成渡し",)),
    "/catalog/type/rights": ("scheme", ("権利渡し", "権利譲渡")),
    "/catalog/voltage/extra-high-voltage": ("voltage", ("特別高圧",)),
    "/catalog/voltage/high-voltage": ("voltage", ("高圧",)),
    "/catalog/voltage/low-voltage": ("voltage", ("低圧",)),
    "/catalog/area/tohoku": ("area", ("東北",)),
    "/catalog/area/tokyo": ("area", ("東京",)),
    "/catalog/area/chubu": ("area", ("中部",)),
    "/catalog/area/hokuriku": ("area", ("北陸",)),
    "/catalog/area/kansai": ("area", ("関西",)),
    "/catalog/area/chugoku": ("area", ("中国",)),
    "/catalog/area/shikoku": ("area", ("四国",)),
    "/catalog/area/kyushu": ("area", ("九州",)),
    # 2026-12-24: 読んだ人が次に知りたい事に合わせる（制度・税＝動き出す時期の見える物／騒音・設備＝もう動いている物）
    "/catalog/stage/market": ("live", (True,)),             # 需給調整市場に参加済み＝もう動いている（projects.json では連系済みの印）
    "/catalog/cod/by-2028-03": lambda p: "" < (p.get("codYm") or "") <= "2028-03",
    "/catalog/cod/ehv-by-2030-03": lambda p: p.get("voltage") == "特別高圧" and "" < (p.get("codYm") or "") <= "2030-03",
    "/catalog/pref/hokkaido": ("area", ("北海道",)),   # 北海道はエリア＝県なので県の頁が正規の住所
}
# リンクの字（行き先ごと）
LINK = {
    "ja": {"/": "売り案件", "/needs": "買主のリクエスト", "/catalog/type/completed": "完成渡しの売り案件", "/catalog/type/rights": "権利渡しの売り案件",
           "/catalog/voltage/extra-high-voltage": "特別高圧の売り案件", "/catalog/voltage/high-voltage": "高圧の売り案件",
           "/catalog/voltage/low-voltage": "低圧の売り案件", "/catalog/stage/market": "、もう動いている蓄電所の売り案件",
           "/catalog/cod/by-2028-03": "、2028年3月までに運転開始の見込みの売り案件", "/catalog/cod/ehv-by-2030-03": "、2030年3月までに運転開始の見込みの特別高圧の売り案件", "/catalog/pref/hokkaido": "北海道の売り案件"},
    "en": {"/": "projects for sale", "/needs": "buyer requests", "/catalog/type/completed": "completed (turnkey) projects for sale",
           "/catalog/type/rights": "rights-transfer projects for sale", "/catalog/voltage/extra-high-voltage": "extra-high-voltage projects for sale",
           "/catalog/voltage/high-voltage": "high-voltage projects for sale", "/catalog/voltage/low-voltage": "low-voltage projects for sale",
           "/catalog/stage/market": "plants already operating, for sale", "/catalog/cod/by-2028-03": "projects expected to start by March 2028",
           "/catalog/cod/ehv-by-2030-03": "extra-high-voltage projects expected to start by March 2030",
           "/catalog/pref/hokkaido": "projects for sale in Hokkaido"},
    "zh": {"/": "在售项目", "/needs": "买方的求购需求", "/catalog/type/completed": "完工交付的在售项目", "/catalog/type/rights": "权利转让的在售项目",
           "/catalog/voltage/extra-high-voltage": "特别高压的在售项目", "/catalog/voltage/high-voltage": "高压的在售项目",
           "/catalog/voltage/low-voltage": "低压的在售项目", "/catalog/stage/market": "已在运行的在售储能电站",
           "/catalog/cod/by-2028-03": "预计2028年3月前开始运行的在售项目", "/catalog/cod/ehv-by-2030-03": "预计2030年3月前开始运行的特别高压在售项目", "/catalog/pref/hokkaido": "北海道的在售项目"},
}
AREA_NAME = {"tohoku": ("東北", "Tohoku", "东北"), "tokyo": ("東京", "Tokyo (TEPCO)", "东京"), "chubu": ("中部", "Chubu", "中部"),
             "hokuriku": ("北陸", "Hokuriku", "北陆"), "kansai": ("関西", "Kansai", "关西"), "chugoku": ("中国", "Chugoku", "中国"),
             "shikoku": ("四国", "Shikoku", "四国"), "kyushu": ("九州", "Kyushu", "九州")}
for _slug, (_ja, _en, _zh) in AREA_NAME.items():
    LINK["ja"]["/catalog/area/" + _slug] = _ja + "エリアの売り案件"
    LINK["en"]["/catalog/area/" + _slug] = "projects for sale in the " + _en + " area"
    LINK["zh"]["/catalog/area/" + _slug] = _zh + "区域的在售项目"
LINK_FMT = {"ja": "蓄電所マーケットで%sを見る（登録なし）→", "en": "See %s on Chikudensho Market (no sign-up) →",
            "zh": "在蓄电所市场查看%s（英文页面，无需注册）→"}
# 英語・中国語の文（行き先が買主のリクエストか、それ以外か）
EN = {"buy": ("The kind of project this article discusses is on sale on Chikudensho Market.",
              "To see how this applies to real projects, browse the ones on sale now."),
      "sell": ("If you hold a project, you can first see what buyers are looking for.",
               "Now that you know the steps, see what buyers are looking for.")}
ZH = {"buy": ("本文讨论的这类项目，正在蓄电所市场上出售。",
              "读完本文后，可以对照现在在售的项目来看。"),
      "sell": ("如果您持有项目，可以先看看买方正在寻找什么样的项目。",
               "了解手续后，可以查看买方的求购需求。")}
# 英語・中国語の終わりの文のうち、行き先で言える物（2026-12-24・日本語の表の end と同じ考え＝読んだ人が次に知りたい事）。無い行き先は上の EN・ZH
END_BY_DEST = {
    "en": {"/catalog/stage/market": "Now that you know what to look for, see plants that are already built and running.",
           "/catalog/cod/by-2028-03": "If timing matters to you, see projects that are expected to start soon.",
           "/catalog/cod/ehv-by-2030-03": "If you are looking for larger output, see projects with a start date in view.",
           "/catalog/type/completed": "If you would rather not build it yourself, see projects that are handed over once built.",
           "/catalog/type/rights": "If you want to order the equipment and build it yourself, see projects sold before construction."},
    "zh": {"/catalog/stage/market": "了解要点之后，可以看看已经建成并在运行的储能电站。",
           "/catalog/cod/by-2028-03": "如果您看重时间，可以先看预计较早开始运行的项目。",
           "/catalog/cod/ehv-by-2030-03": "如果您在找较大的输出功率，可以看看已有预计运行时间的项目。",
           "/catalog/type/completed": "如果不打算自己建设，可以看看建成后交付的项目。",
           "/catalog/type/rights": "如果想自己采购设备并建设，可以看看开工前转让权利的项目。"},
}
PRICE_RX = re.compile(r"\d\s*(?:億|万)?円|税抜|税込|JPY|¥|USD|\$")
PLACEMENT = {"top": "col-top", "end": "col-end"}


def load_table():
    rows = {}
    with open(TABLE, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            col = (r.get("column") or "").strip()
            m = re.match(r"^/column-([a-z0-9-]+)$", col)
            if not m:
                raise SystemExit("表の住所の形が違う: %r" % col)
            dest = (r.get("dest") or "").strip()
            if dest not in DEST:
                raise SystemExit("表の行き先が決まった頁でない: %s %r" % (col, dest))
            for k in ("top", "end"):
                t = (r.get(k) or "").strip()
                if not t or PRICE_RX.search(t) or "\t" in t or "<" in t:
                    raise SystemExit("表の文が空か、価格の字・タグがある: %s %s %r" % (col, k, t))
            if m.group(1) in rows:
                raise SystemExit("表に同じコラムが2行: %s" % col)
            rows[m.group(1)] = {"dest": dest, "top": r["top"].strip(), "end": r["end"].strip()}
    return rows


def _projects():
    try:
        with open(os.path.join(cb.ROOT, "projects.json"), encoding="utf-8") as fh:
            return json.load(fh)["projects"]
    except (OSError, ValueError, KeyError):
        return []


def live_dest(dest, ps):
    """件数0の入口の頁（マーケットでは404）を指さない: projects.json に1件も無ければマーケットのトップへ。"""
    rule = DEST[dest]
    if rule is None:
        return dest
    if callable(rule):
        return dest if any(rule(p) for p in ps) else "/"
    key, vals = rule
    return dest if any(p.get(key) in vals for p in ps) else "/"


def clean_mark(v):
    return re.sub(r"^-+|-+$", "", re.sub(r"-{2,}", "-", re.sub(r"[^A-Za-z0-9_-]+", "-", v)))


def page_mark(slug, lang):
    """header.js の pageMark → stripMark と同じ形（コラムの印 col-<slug>・英語 -en・中国語 -zh）。"""
    sfx = {"ja": "", "en": "-en", "zh": "-zh"}[lang]
    m = clean_mark("col-" + slug) or "site"
    m = m[:64 - len(sfx)].rstrip("-") + sfx
    if len(m) <= 48 and SITE_MARK_RX.match(m):
        return m
    m = clean_mark("site-column-" + slug).lower()[:46].rstrip("-") + sfx
    return m if SITE_MARK_RX.match(m) else "site-page" + sfx


def href(lang, dest, slug, pos):
    """日本語の頁は日本語の一覧・英語と中国語の頁は英語の一覧（/en の下の同じ道）。"""
    path = dest if lang == "ja" else ("/en" if dest == "/" else "/en" + dest)
    return "%s%s?src=%s&amp;pos=%s" % (MARKET, path, page_mark(slug, lang), pos)


def text_of(lang, row, pos, dest=None):
    i = 0 if pos == "top" else 1
    if lang == "ja":
        return row[pos]
    if pos == "end" and dest in END_BY_DEST[lang]:
        return END_BY_DEST[lang][dest]
    side = "sell" if row["dest"] == "/needs" else "buy"
    return (EN if lang == "en" else ZH)[side][i]


def block(lang, slug, row, dest, pos):
    name = "entry-" + pos
    pl = PLACEMENT[pos]
    link = LINK_FMT[lang] % LINK[lang][dest]
    inner = ('<p class="scix-entry" data-scix-entry="%s" data-placement="%s" data-nosnippet>%s '
             '<a target="_top" href="%s" data-cta="%s" data-cta-target="market">%s</a></p>'
             % (pos, pl, cb.esc(text_of(lang, row, pos, dest)), href(lang, dest, slug, pos), pl, cb.esc(link)))
    return cb.wrap(name, inner)


def end_pos(s):
    """差す所＝監修の欄（author-box）のすぐ前。よくある質問・出典・関連の記事・全体像の区画の、全部の後ろ（column_blocks.ORDER の一番後ろ）。
    2026-12-17 までは「最後の本文の段のすぐ後＝よくある質問と出典の前」だった（中島「ナレッジの価値をなくしてまで広告しない」で、読み終えた後ろへ）。"""
    return cb.end_anchor(s)


TABLE_ROWS = None
PROJECTS = None


def apply(r, s):
    global TABLE_ROWS, PROJECTS
    if TABLE_ROWS is None:
        TABLE_ROWS, PROJECTS = load_table(), _projects()
    s = cb.strip(cb.strip(s, "entry-top"), "entry-end")
    slug, lang = cb.slug_of(r), cb.lang_of(r)
    if slug in cb.LAND or slug.startswith("bess-earnings"):
        return s
    row = TABLE_ROWS.get(slug)
    if row is None:
        if lang == "ja":
            print("表に行が無い:", r)
        return s
    dest = live_dest(row["dest"], PROJECTS)
    end = end_pos(s)
    if end is None:
        print("本文の終わりの置き場が見つからない:", r)
        return s
    return cb.place(s, "entry-end", block(lang, slug, row, dest, "end"), end)


def summary():
    """表の行き先ごとの本数（言葉ごと・入れた頁だけ）。"""
    rows, ps = load_table(), _projects()
    out = {}
    for p in cb.column_files():
        r = cb.rel(p)
        slug, lang = cb.slug_of(r), cb.lang_of(r)
        if slug in cb.LAND or slug not in rows:
            continue
        d = live_dest(rows[slug]["dest"], ps)
        out.setdefault(lang, {}).setdefault(d, 0)
        out[lang][d] += 1
    return out


if __name__ == "__main__":
    if "--summary" in sys.argv:
        for lang, m in summary().items():
            print(lang, sum(m.values()), json.dumps(dict(sorted(m.items(), key=lambda x: -x[1])), ensure_ascii=False))
        sys.exit(0)
    sys.exit(cb.run_all(apply, "--check" in sys.argv))
