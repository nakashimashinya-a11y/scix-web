#!/usr/bin/env python3
"""ナレッジの目次（/knowledge・/en/knowledge・/zh-knowledge）を、表1つから3言語で組む。

    python3 scripts/build_knowledge_toc.py           # 組んだ結果を数えるだけ（書かない）
    python3 scripts/build_knowledge_toc.py --write   # 3つの頁の目次の区画を書き直す
    python3 scripts/build_knowledge_toc.py --check   # 表と頁の食い違い（表に無い記事・短い題の無い言葉・頁がまだ無い行）を見る

ふだんは scripts/gen_knowledge_jsonld.py --write が、この台本を呼んでから記事の一覧（ItemList）と件数を焼く。
記事や連載の本を足したら、表 scripts/data/knowledge_toc.json の rows に1行足して gen_knowledge_jsonld.py --write を回す。

表: scripts/data/knowledge_toc.json
  stages  蓄電所の一生の段（大きな絵の目次。段ごとの場面とテーマ）
  start   はじめての人の3本（大きな絵つきの札）
  themes  テーマの棚（並びは一生の順。rows＝頁の題の一覧。main＝本編〔太く〕・of＝連載の本編〔その下に下げて〕）
  paths   立場ごとの入口（#for-buyers・#for-sellers・#for-investors）
  doors   ほかの入口（入門Q&A・用語集・市場リサーチ・読む順の案内）
  ui      言葉ごとの見出しと文
  itemlist_lead  棚の外の頁で、記事の一覧（ItemList）の頭に入れる物（英語の市場参入ガイド）
絵: scripts/data/knowledge_toc_art.svg（テーマごとの場面の <symbol>。字は入れない。頁に1回だけ入れ、絵の目次と棚は <use> で呼ぶ）
書く所: 頁の <!-- scix-ktoc:begin --> 〜 <!-- scix-ktoc:end -->（目次）と <!-- scix-ktoc-css:begin --> 〜 :end -->（<head> の見た目）。
  ほかの所（頭の題・検索の欄・終わりの段・下の帯）は触らない。日付で変わる物（新着）は <!--S:knew--> の中だけに置く。
2026-12-19 目次を、蓄電所の一生の絵とテーマの棚に作り直した（同じ記事は新着と「はじめての3本」のほかは1回だけ）。
2026-12-20 新着を目次のいちばん上に移し、出てから NEW_DAYS 日の記事の題に「新着」の札を付けた（棚・はじめての3本・畳んだ所の「残り◯本」）。
2026-12-20 柱の行（表の行に "pillar": "research"）: 中島「２MW蓄電池ってさ、コラムというより毎日更新しているから位置づけ違うよね。市場リサーチに近いよね」→「ぜんぶやって」。
  「2MW の蓄電所は、どこで、いくら稼げるか」（8頁・住所は /column-bess-earnings… のまま）は市場リサーチの柱になった。表の8行は残し（コラムの台本の
  ktoc_rows.ensure が行を探す）、目次には本編の1行だけを「市場リサーチ」の札つきの案内として出す。連載の各本は出さない。記事の数・本編の札（構造化データの
  ItemList・トップの新着・絵・メルマガの下書き）・新着には数えない。はじめての3本の札は、案内の札（「市場リサーチ」の印）にする。
2026-12-26 ナレッジとプレスリリースを分けた（中島「内容の濃い本当のナレッジとリリース用を分けて見せたい」）。
  表の行の "kind": "release"＝話題に合わせて1頁で出した発表の記事。分ける線は字数でも頁数でもない。
  宣伝の回が作る1頁の話題の記事には、必ず "kind": "release" を付ける。
  印の付いた記事はテーマの棚・棚の「◯本」・「全N記事」・新着・はじめての3本・ItemList・トップの新着に出さず、「プレスリリース」の段
  （報道資料室の配信済みの本 scripts/data/newsroom/releases.json と合わせて新しい順に RELEASE_N 行）に出す。
  住所・sitemap・feed・llms.txt は変えない。公開日が KIND_SINCE 以降の1頁の本編に kind が無ければ組まずに止める（ナレッジとして出すなら "knowledge"）。
  段と札の数は <!--S:krel-->・<!--S:kreln-->・<!--S:ktab--> の中に置く（報道資料室に本が増えるだけの日は、焼き直しの差分として扱える）。
"""
import datetime
import hashlib
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "scripts/data/knowledge_toc.json"
ART = ROOT / "scripts/data/knowledge_toc_art.svg"

HUBS = {"ja": "knowledge.html", "en": "en/knowledge.html", "zh": "zh-knowledge.html"}
LANG_OF = {v: k for k, v in HUBS.items()}
HUB_HREF = {"ja": "/knowledge", "en": "/en/knowledge", "zh": "/zh-knowledge"}
RELEASE_WORD = {"ja": "プレスリリース", "en": "Press release", "zh": "新闻稿"}   # 題の上の小さな字
FOLD = 6            # テーマの棚で先に見せる行の数（残りは畳む）
NEW_N = 4           # 新着の本数
NEW_DAYS = 14       # 「新着」の札を付ける日数（いちばん新しい記事の日から数えて組み、開いた日に過ぎていれば頁の中の JS が外す）
RELEASE_N = 8       # プレスリリースの段の行数（kind: release の記事は、入り切らなくても落とさない）
KINDS = ("release", "knowledge")
KIND_SINCE = "2026-12-24"   # この日以降に公開した1頁だけの本編は、kind を書かないと組まない
NEWSROOM = {"ja": "/newsroom", "en": "/en/newsroom"}   # 中国語の報道資料室は無い
BEGIN, END = "<!-- scix-ktoc:begin -->", "<!-- scix-ktoc:end -->"
CSS_BEGIN, CSS_END = "<!-- scix-ktoc-css:begin -->", "<!-- scix-ktoc-css:end -->"


def esc(t):
    return html.escape(str(t), quote=False)


def attr(t):
    return html.escape(str(t), quote=True)


def table():
    return json.loads(TABLE.read_text(encoding="utf-8"))


def col_href(lang, slug):
    return {"ja": "/column-%s", "en": "/en/column-%s", "zh": "/zh-column-%s"}[lang] % slug


def col_file(lang, slug):
    return ROOT / ({"ja": "column-%s.html", "en": "en/column-%s.html", "zh": "zh-column-%s.html"}[lang] % slug)


def theme_id(lang, th):
    return ("kn-" + th["id"]) if lang == "zh" else th["id"]


def has(lang, slug):
    return col_file(lang, slug).exists()


def date_published(lang, slug):
    p = col_file(lang, slug)
    if not p.exists():
        return ""
    m = re.search(r'"datePublished":\s*"(\d{4}-\d{2}-\d{2})', p.read_text(encoding="utf-8"))
    return m.group(1) if m else ""


def fmt_date(lang, d):
    if not d:
        return ""
    if lang == "en":
        return datetime.date.fromisoformat(d).strftime("%b %-d, %Y")
    return d.replace("-", ".")


def text_of(d, lang):
    """表の言葉ごとの値（無ければ None）。"""
    if isinstance(d, dict):
        return d.get(lang)
    return d


# ---------------------------------------------------------------- 表を読む
def pillar_slugs(th):
    """市場リサーチの柱になった本編（"pillar" の印）の slug。"""
    return {r["slug"] for r in th["rows"] if r.get("pillar")}


def is_release(r):
    """プレスリリースの印の付いた行（ナレッジの棚・件数・新着に出さない）。"""
    return r.get("kind") == "release"


def release_slugs(tb=None):
    return {r["slug"] for th in (tb or table())["themes"] for r in th["rows"] if is_release(r)}


def rows_of(lang, th):
    """そのテーマの、その言葉に頁のある行（表の順）。柱の本編は案内の1行として残し、その連載の各本は出さない。
    プレスリリースの印の行は、棚に出さない（プレスリリースの段が出す）。"""
    pil = pillar_slugs(th)
    return [r for r in th["rows"] if has(lang, r["slug"]) and r.get("of") not in pil and not is_release(r)]


def article_rows(lang, th):
    """記事として数える行（柱の案内の行を除く）。"""
    return [r for r in rows_of(lang, th) if not r.get("pillar")]


def article_count(lang, tb=None):
    """目次の棚にある記事の数（棚の「◯本」の合計）。頁の頭の「全N記事」もこの数。柱の案内の行は数えない。"""
    return sum(len(article_rows(lang, th)) for th in (tb or table())["themes"])


def latest_date(lang, tb=None):
    """棚の記事（連載の各本も）の、いちばん新しい公開日。頁の頭の「最終更新」。"""
    return max([first_date(lang, r["slug"]) for th in (tb or table())["themes"] for r in article_rows(lang, th)] or [""])


def problems(tb=None):
    """表と頁の食い違い。空なら合っている。"""
    tb = tb or table()
    out = []
    slugs = [r["slug"] for th in tb["themes"] for r in th["rows"]]
    seen = set()
    for s in slugs:
        if s in seen:
            out.append("表に同じ記事が2回ある: %s" % s)
        seen.add(s)
    mains = {r["slug"] for th in tb["themes"] for r in th["rows"] if r.get("main")}
    for th in tb["themes"]:
        for r in th["rows"]:
            if r.get("of") and r["of"] not in mains:
                out.append("%s の本編 %s が表に無い" % (r["slug"], r["of"]))
    rel = release_slugs(tb)
    for st in tb["start"]:
        if st["slug"] not in seen:
            out.append("はじめての3本の記事が表に無い: %s" % st["slug"])
        if st["slug"] in rel:
            out.append("はじめての3本にプレスリリースの記事は置けない: %s" % st["slug"])
    kids = {r["of"] for th in tb["themes"] for r in th["rows"] if r.get("of")}
    for th in tb["themes"]:
        for r in th["rows"]:
            kind, slug = r.get("kind"), r["slug"]
            if "kind" in r and kind not in KINDS:
                out.append('%s の kind が違う: %r（"release" か "knowledge"）' % (slug, kind))
            if kind == "release" and (r.get("of") or slug in kids or r.get("pillar") or not r.get("main")):
                out.append('%s: "kind": "release" を付けられるのは、1頁だけの本編の行' % slug)
            if kind == "release":
                for lg in HUBS:
                    if has(lg, slug):
                        src = col_file(lg, slug).read_text(encoding="utf-8")
                        if '<span class="header-num">%s</span>' % RELEASE_WORD[lg] not in src or 'href="%s#releases"' % HUB_HREF[lg] not in src:
                            out.append('%s（%s）: プレスリリースの記事の頁なのに、題の上の「%s」か、パンくずの %s#releases が無い（「COLUMN N」やテーマの段のままにしない・手本は column-price-by-area）'
                                       % (slug, lg, RELEASE_WORD[lg], HUB_HREF[lg]))
            if r.get("main") and not r.get("pillar") and slug not in kids and "kind" not in r:
                day = min([d for d in (date_published(lg, slug) for lg in HUBS) if d] or [""])
                if day >= KIND_SINCE:
                    out.append('%s（公開 %s）: 1頁の新しい記事に kind が無い。話題に合わせた発表の記事なら "kind": "release"、'
                               'ナレッジとして出すなら "kind": "knowledge" を書く' % (slug, day))
    keys = {th["key"] for th in tb["themes"]}
    for sg in tb["stages"]:
        for k in sg["themes"]:
            if k not in keys:
                out.append("段 %s のテーマ %s が無い" % (sg["key"], k))
    return out


def notes(tb=None):
    """組むのは止めないが、表に足すべき物（新しい記事の行が無い・訳した頁の短い題が無い＝頁の h1 で代わりに出す）。"""
    tb = tb or table()
    out = []
    seen = {r["slug"] for th in tb["themes"] for r in th["rows"]}
    for th in tb["themes"]:
        for r in th["rows"]:
            if not any(has(lg, r["slug"]) for lg in HUBS):
                out.append("表にあるが頁がまだ無い（目次に出さない）: %s" % r["slug"])
            for lg in HUBS:
                if has(lg, r["slug"]) and not text_of(r["t"], lg):
                    out.append("%s の頁はあるのに、目次の短い題が無い（頁の h1 で出す）: %s" % (lg, r["slug"]))
    pat = {"ja": "column-*.html", "en": "en/column-*.html", "zh": "zh-column-*.html"}
    for lg, g in pat.items():
        for p in sorted(ROOT.glob(g)):
            slug = re.sub(r"^(zh-)?column-", "", p.stem)
            if slug not in seen:
                out.append("目次の表に無い記事（%s・目次に出ない）: %s → scripts/data/knowledge_toc.json の rows に1行足す" % (lg, p.relative_to(ROOT)))
    return out


def short_title(lang, r):
    """目次の短い題（表に無ければ頁の h1）。"""
    return text_of(r["t"], lang) or page_h1(lang, r["slug"])


def first_date(lang, slug):
    """その記事が最初に出た日（訳した頁は、日本語の頁の公開日の方が早ければそちら。前からある記事の訳が「新着」に並ぶのを防ぐ）。"""
    d = [x for x in (date_published(lang, slug), date_published("ja", slug)) if x]
    return min(d) if date_published(lang, slug) else ""


def new_slugs(lang, tb=None):
    """「新着」の札を付ける記事 {slug: 出た日}。本編が新着の連載は、本編だけに付ける（各本には付けない＝札だらけにしない）。"""
    tb = tb or table()
    rows = [r for th in tb["themes"] for r in article_rows(lang, th)]
    days = {r["slug"]: first_date(lang, r["slug"]) for r in rows}
    last = max([d for d in days.values() if d] or [""])
    if not last:
        return {}
    edge = (datetime.date.fromisoformat(last) - datetime.timedelta(days=NEW_DAYS)).isoformat()
    hit = {s for s, d in days.items() if d and d > edge}
    return {r["slug"]: days[r["slug"]] for r in rows if r["slug"] in hit and (r.get("main") or r.get("of") not in hit)}


def new_badge(lang, day, tb):
    """「新着」の札（day が無ければ空）。data-d から NEW_DAYS 日を過ぎたら、頁の中の JS が外す。"""
    return '<span class="kt-nb" data-d="%s">%s</span>' % (day, esc(tb["ui"][lang]["new_b"])) if day else ""


def series_size(lang, slug, tb=None):
    """その本編の連載の (頁数, 図の数)。その言葉の頁がある本だけ数える。図は本文の <figure の数。"""
    tb = tb or table()
    pages = [s for s in [slug] + [r["slug"] for th in tb["themes"] for r in th["rows"] if r.get("of") == slug] if has(lang, s)]
    return len(pages), sum(len(re.findall(r"<figure\b", col_file(lang, s).read_text(encoding="utf-8"))) for s in pages)


def hub_cards(lang, tb=None):
    """目次の本編の札（gen_knowledge_jsonld・kn_thumbs・newsletter_draft が読む形）。並びは目次の順。"""
    tb = tb or table()
    out = []
    for th in tb["themes"]:
        for r in article_rows(lang, th):
            if not r.get("main"):
                continue
            out.append({"href": col_href(lang, r["slug"]), "cat": theme_id(lang, th), "cat_title": text_of(th["tag"], lang) or "",
                        "num": r.get("num", ""), "title": page_h1(lang, r["slug"]) or text_of(r["t"], lang),
                        "short": short_title(lang, r), "desc": page_desc(lang, r["slug"]),
                        "date": first_date(lang, r["slug"]), "slug": r["slug"]})
    return out


def page_h1(lang, slug):
    """記事の頁の題（h1 の字だけ）。構造化データ・トップの新着・メルマガの下書きが使う。"""
    p = col_file(lang, slug)
    if not p.exists():
        return ""
    m = re.search(r"<h1[^>]*>(.*?)</h1>", p.read_text(encoding="utf-8"), re.S)
    if not m:
        return ""
    return h1_text(m.group(1))


def h1_text(frag):
    """h1 の中身を1行の字に（改行の <br> は、前が半角・後ろが英数字かダッシュのときだけ空白にする）。"""
    parts = [" ".join(html.unescape(re.sub(r"<[^>]+>", "", x)).split()) for x in re.split(r"<br\s*/?>", frag)]
    out = ""
    for x in parts:
        if not x:
            continue
        if out and (out[-1].isascii() or x[0] in "―—─" or x[0].isascii() and x[0].isalnum()):
            out += " "
        out += x
    return out


def page_desc(lang, slug):
    p = col_file(lang, slug)
    if not p.exists():
        return ""
    m = re.search(r'<meta name="description" content="([^"]*)"', p.read_text(encoding="utf-8"))
    return html.unescape(m.group(1)) if m else ""


# ---------------------------------------------------------------- 絵
LAZY = ' loading="lazy"'


def kpic(lang, slug, cat, load=LAZY):
    """記事の札の絵（gen_knowledge_jsonld と同じ形＝週次の検査が焼き直しとして扱える形）。load: 最初の画面に入る絵だけ、後回し（lazy）にしない。"""
    img = ROOT / "img/kn" / lang / ("column-%s.webp" % slug)
    if img.exists():
        ver = hashlib.sha256(img.read_bytes()).hexdigest()[:8]
        src = "/%s?v=%s" % (img.relative_to(ROOT).as_posix(), ver)
        half = img.parent / "480" / img.name            # 札の大きさに合う半分の絵（kn_thumbs.py が一緒に作る）
        ss = ""
        if half.exists():
            hv = hashlib.sha256(half.read_bytes()).hexdigest()[:8]
            ss = ' srcset="/%s?v=%s 480w, %s 960w" sizes="(max-width:760px) 46vw, 260px"' % (half.relative_to(ROOT).as_posix(), hv, src)
        return ('<!--kpic--><span class="kpic" data-cat="%s"><img src="%s"%s alt=""%s decoding="async" '
                'width="960" height="600"></span><!--/kpic-->' % (cat, src, ss, load))
    return ""


def scene(key, cls="kt-pic", label=None):
    a = ' role="img" aria-label="%s"' % attr(label) if label else ' aria-hidden="true" focusable="false"'
    return '<svg class="%s" viewBox="0 0 240 160"%s><use href="#kts-%s"/></svg>' % (cls, a, key)


def tw(s, size):
    """字の幅のおおよそ（全角1・半角は字ごと）。"""
    w = 0.0
    for ch in str(s):
        o = ord(ch)
        if o > 0x2E7F or ch in "（）「」・、。★":
            w += 1.0
        elif ch in " il.,:;'|!’":
            w += 0.3
        elif ch in "fjrt()-":
            w += 0.4
        elif ch in "mwMW":
            w += 0.88
        elif ch.isupper() or ch.isdigit():
            w += 0.66
        else:
            w += 0.57
    return w * size


def fit(s, size, width, low=12.5):
    """幅に入るまで字を小さくする（下は low）。"""
    while size > low and tw(s, size) > width:
        size -= 0.5
    return size


def svg_text(x, y, s, size, fill="#0B1530", anchor="start", weight=700, extra=""):
    return '<text x="%.1f" y="%.1f" font-size="%.1f" fill="%s" text-anchor="%s" font-weight="%s"%s>%s</text>' % (
        x, y, size, fill, anchor, weight, (" " + extra) if extra else "", esc(s))


def pill(x, y, s, size, href, w=None, center=True):
    """押せる札（字の幅で大きさを決める）。x は中心（center）か左端。返す: (svg, 幅)。"""
    pw = w or tw(s, size) + 22
    h = 30 if size <= 16 else size + 15
    x0 = x - pw / 2 if center else x
    return ('<a href="%s" class="kt-mp"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f"/>%s</a>' % (
        attr(href), x0, y, pw, h, h / 2, svg_text(x0 + pw / 2, y + h / 2 + size * 0.36, s, size, "#1F2A48", "middle", 700)), pw)


def badge(x, y, n, start=False):
    fill = "#C2560A" if start else "#1F2A48"
    t = svg_text(x, y + 5.5, n, 15, "#FFFFFF", "middle", 800) if n else ""
    return '<circle cx="%.1f" cy="%.1f" r="14" fill="%s" stroke="#FFFFFF" stroke-width="3"/>%s' % (x, y, fill, t)


def map_wide(lang, tb):
    """広い画面の絵の目次: 左から右へ、蓄電所の一生の7つの段（場面・番号・段の名前・その段のテーマの札）。"""
    ths = {th["key"]: th for th in tb["themes"]}
    widths = {"start": 140, "land": 140, "grid": 140, "build": 140, "run": 300, "tax": 140, "sell": 140}
    W = sum(widths.get(sg["key"], 132) for sg in tb["stages"])
    tag_fs, tag_h, tag_gap = 15, 30, 8
    sh = 90                                   # 場面の高さ（幅 135＝どの段にも入る）
    road_y = 12 + sh + 22
    name_y, tag_y = road_y + 40, road_y + 56
    cols, x = [], 0
    for sg in tb["stages"]:
        w = widths.get(sg["key"], 132)
        cols.append((sg, x, w))
        x += w
    lay, maxrows = {}, 1
    for sg, x0, w in cols:
        ncol = 2 if len(sg["themes"]) > 3 else 1
        rows_ = (len(sg["themes"]) + ncol - 1) // ncol
        lay[sg["key"]] = (ncol, rows_)
        maxrows = max(maxrows, rows_)
    H = tag_y + maxrows * (tag_h + tag_gap) + 6
    s = ['<svg class="kt-map kt-map-w" viewBox="0 0 %d %d" role="group" aria-label="%s" font-family="\'Noto Sans JP\',\'Noto Sans SC\',sans-serif">'
         % (W, H, attr(tb["ui"][lang]["map_aria"]))]
    xs = [x0 + w / 2 for _, x0, w in cols]
    d = "M%.1f,%.1f L%.1f,%.1f" % (xs[0], road_y, xs[-1], road_y)
    s.append('<path d="%s" stroke="#E1DDD6" stroke-width="14" stroke-linecap="round" fill="none"/>' % d)
    s.append('<path d="%s" stroke="#FFFFFF" stroke-width="2" stroke-dasharray="10 9" fill="none"/>' % d)
    n = 0
    for sg, x0, w in cols:
        cx = x0 + w / 2
        first = ths[sg["themes"][0]]
        name = text_of(sg["name"], lang)
        start = sg["key"] == "start"
        if not start:
            n += 1
        sw = sh * 240 / 160
        s.append('<a href="#%s" class="kt-ms" aria-label="%s">' % (attr(theme_id(lang, first)), attr(name)))
        s.append('<rect x="%.1f" y="2" width="%.1f" height="%.1f" rx="14" class="kt-msb"/>' % (x0 + 3, w - 6, name_y + 10))
        s.append('<svg x="%.1f" y="12" width="%.1f" height="%.1f" viewBox="0 0 240 160"><use href="#kts-%s"/></svg>'
                 % (cx - sw / 2, sw, sh, sg["scene"]))
        s.append(badge(cx, road_y, "" if start else str(n), start))
        s.append(svg_text(cx, name_y, name, fit(name, 19, w - 10, 14), "#0B1530", "middle", 800))
        s.append("</a>")
        ncol, _ = lay[sg["key"]]
        cw = (w - 12 - (ncol - 1) * 8) / ncol
        for i, k in enumerate(sg["themes"]):
            t = text_of(ths[k]["tag"], lang)
            fs = fit(t, tag_fs, cw - 18, 14.5)   # 箱 1024px で 12.6px 以上
            c_, r_ = (i % ncol, i // ncol) if ncol > 1 else (0, i)
            px = x0 + 6 + c_ * (cw + 8) + cw / 2
            p, _ = pill(px, tag_y + r_ * (tag_h + tag_gap), t, fs, "#" + theme_id(lang, ths[k]), cw if ncol > 1 else min(cw, tw(t, fs) + 22))
            s.append(p)
    s.append("</svg>")
    return "".join(s)


def map_narrow(lang, tb):
    """狭い画面の絵の目次: 上から下へ、段ごとに1行（左に場面、右に名前と押せる札）。"""
    ths = {th["key"]: th for th in tb["themes"]}
    W, SX, SW = 360, 0, 128
    TX = SW + 14
    tag_fs, gap = 15, 7
    s, y, n = [], 6, 0
    rows = []
    for sg in tb["stages"]:
        start = sg["key"] == "start"
        if not start:
            n += 1
        name = text_of(sg["name"], lang)
        tags = []
        x, line = TX, 0
        for k in sg["themes"]:
            t = text_of(ths[k]["tag"], lang)
            pw = tw(t, tag_fs) + 22
            if x + pw > W - 2 and x > TX:
                x, line = TX, line + 1
            tags.append((t, k, x, line, pw))
            x += pw + gap
        hgt = max(SW * 160 / 240 + 12, 40 + (line + 1) * (tag_fs + 15 + gap) + 8)
        rows.append((sg, start, n, name, tags, y, hgt))
        y += hgt + 8
    H = y
    s.append('<svg class="kt-map kt-map-n" viewBox="0 0 %d %d" role="group" aria-label="%s" font-family="\'Noto Sans JP\',\'Noto Sans SC\',sans-serif">'
             % (W, H, attr(tb["ui"][lang]["map_aria"])))
    s.append('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#E1DDD6" stroke-width="10" stroke-linecap="round"/>' % (TX - 2, rows[0][5] + 16, TX - 2, rows[-1][5] + 16))
    for sg, start, n_, name, tags, y0, hgt in rows:
        first = ths[sg["themes"][0]]
        href = "#" + theme_id(lang, first)
        s.append('<a href="%s" class="kt-ms" aria-label="%s">' % (attr(href), attr(name)))
        s.append('<rect x="0" y="%.1f" width="%.1f" height="%.1f" rx="12" class="kt-msb"/>' % (y0, SW, hgt))
        sh = SW * 160 / 240
        s.append('<svg x="%.1f" y="%.1f" width="%.1f" height="%.1f" viewBox="0 0 240 160"><use href="#kts-%s"/></svg>'
                 % (SX, y0 + (hgt - sh) / 2, SW, sh, sg["scene"]))
        s.append(badge(TX - 2, y0 + 16, "" if start else str(n_), start))
        s.append(svg_text(TX + 20, y0 + 22, name, fit(name, 17, W - TX - 22, 14), "#0B1530", "start", 800))
        s.append("</a>")
        for t, k, x, line, pw in tags:
            p, _ = pill(x, y0 + 38 + line * (tag_fs + 15 + gap), t, tag_fs, "#" + theme_id(lang, ths[k]), pw, center=False)
            s.append(p)
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- 段
def sec_map(lang, tb):
    ui = tb["ui"][lang]
    return ('<section class="kt-sec kt-mapsec" id="kt-map" aria-labelledby="kt-map-h">\n'
            '<h2 class="kt-h2" id="kt-map-h">%s</h2>\n<p class="kt-sub">%s</p>\n'
            '<div class="kt-mapbox">%s\n%s</div>\n</section>\n' % (esc(ui["map_h"]), esc(ui["map_sub"]), map_wide(lang, tb), map_narrow(lang, tb)))


def sec_start(lang, tb):
    ui = tb["ui"][lang]
    ths = {th["key"]: th for th in tb["themes"]}
    fresh = new_slugs(lang, tb)
    cards = []
    for st in tb["start"]:
        if not has(lang, st["slug"]):
            continue
        th = ths[st["theme"]]
        pic = kpic(lang, st["slug"], th["key"]) or scene(th["scene"], "kt-pic kt-stp")
        if st["slug"] in pillar_slugs(th):   # 市場リサーチの柱: 案内の札（新着の札は付けない）
            cards.append('<a class="kt-st kt-stx" href="%s">%s<span class="kt-stt">%s</span><span class="kt-stl">%s</span><span class="kt-go">%s</span></a>'
                         % (col_href(lang, st["slug"]), pic, pillar_badge(lang, tb) + esc(text_of(st["t"], lang)), esc(text_of(st["lead"], lang)), esc(ui.get("pillar_go") or ui["read"])))
            continue
        cards.append('<a class="kt-st" href="%s">%s<span class="kt-stt">%s</span><span class="kt-stl">%s</span><span class="kt-go">%s</span></a>'
                     % (col_href(lang, st["slug"]), pic, new_badge(lang, fresh.get(st["slug"]), tb) + esc(text_of(st["t"], lang)), esc(text_of(st["lead"], lang)), esc(ui["read"])))
    return ('<section class="kt-sec kt-start" id="kt-start" aria-labelledby="kt-start-h">\n<h2 class="kt-h2" id="kt-start-h">%s</h2>\n'
            '<div class="kt-stg">\n%s\n</div>\n</section>\n' % (esc(ui["start_h"]), "\n".join(cards)))


def pillar_badge(lang, tb):
    """市場リサーチの柱の札（案内の行・はじめての札の題の頭）。"""
    return '<span class="kt-xb">%s</span>' % esc(tb["ui"][lang].get("pillar_b") or "")


def row_html(lang, r, nb="", tb=None, pages=1):
    short = short_title(lang, r)
    t = esc(short)
    href = col_href(lang, r["slug"])
    full = page_h1(lang, r["slug"])
    k = ' data-k="%s"' % attr(full) if full and full != short else ""   # 検索は記事の正式な題でも当たる
    if r.get("pillar"):   # 市場リサーチの柱への案内の1行（記事に数えない・新着の札なし）
        return '<li class="kt-r kt-x"%s><a class="kt-m kt-xa" href="%s">%s%s</a></li>' % (k, href, pillar_badge(lang, tb or table()), t)
    if r.get("main"):
        num = ' data-num="%s"' % attr(r["num"]) if r.get("num") else ""
        size = ('<span class="kt-pp">%s</span>' % esc((tb or table())["ui"][lang]["pages"].format(n=pages))) if pages > 1 else ""
        return '<li class="kt-r"%s><a class="kt-m" href="%s"%s>%s%s%s</a></li>' % (k, href, num, nb, t, size)
    return '<li class="kt-r kt-c"%s><a class="kt-s" href="%s">%s%s</a></li>' % (k, href, nb, t)


def sec_shelves(lang, tb):
    ui = tb["ui"][lang]
    bar = ['<nav class="kh-bar kt-bar" aria-label="%s">' % attr(ui["theme_nav"])]
    blocks = []
    fresh = new_slugs(lang, tb)
    for th in tb["themes"]:
        rows = rows_of(lang, th)
        if not rows:
            continue
        tid = theme_id(lang, th)
        bar.append('<a href="#%s">%s</a>' % (tid, esc(text_of(th["tag"], lang))))
        lines = [row_html(lang, r, new_badge(lang, fresh.get(r["slug"]), tb), tb, series_size(lang, r["slug"], tb)[0] if r.get("main") else 1)
                 for r in rows]
        head, rest = lines[:FOLD], lines[FOLD:]
        # 畳む所で連載が切れても、連載の残りは畳んだ中に続ける（行の字は全部 HTML に在る）
        b = ['<div class="cat-block kt-th" id="%s" data-key="%s">' % (tid, th["key"])]
        if lang == "zh":
            b.append('<span id="%s" class="kt-anc" aria-hidden="true"></span>' % th["id"])
        b.append('<div class="kt-hd">%s<div class="kt-hx"><h2 class="cat-title">%s<span class="kt-n">%s</span></h2><p class="kt-lead">%s</p></div></div>'
                 % (scene(th["scene"]), esc(text_of(th["q"], lang)), esc(ui["count"].format(n=len(article_rows(lang, th)))), esc(text_of(th["lead"], lang))))
        b.append('<ol class="kt-list">\n' + "\n".join(head) + "\n</ol>")
        if rest:
            # 畳んだ中に新着があれば、開く前でも分かるように「残り◯本」の横にも札を出す
            inner = max([fresh[r["slug"]] for r in rows[FOLD:] if r["slug"] in fresh] or [""])
            b.append('<details class="kt-fold"><summary><span class="o">%s</span><span class="c">%s</span></summary>\n<ol class="kt-list">\n%s\n</ol>\n</details>'
                     % (esc(ui["more"].format(n=len(rest))) + new_badge(lang, inner, tb), esc(ui["close"]), "\n".join(rest)))
        gl = [g for g in th.get("guides", []) if text_of(g["href"], lang)]
        if gl:
            b.append('<p class="kt-guide">%s%s</p>' % (esc(ui["guide"]), " ・ ".join(
                '<a href="%s">%s →</a>' % (attr(text_of(g["href"], lang)), esc(text_of(g["label"], lang))) for g in gl)))
        b.append("</div>")
        blocks.append("\n".join(b))
    bar.append("</nav>")
    return ('<section class="kt-sec kt-shelves" aria-labelledby="kt-sh-h">\n<h2 class="kt-h2" id="kt-sh-h">%s</h2>\n%s\n'
            '<div class="kh-none" id="kh-none">%s</div>\n<div class="kt-grid">\n%s\n</div>\n</section>\n'
            % (esc(ui["shelf_h"]), "".join(bar), esc(ui["none"]), "\n".join(blocks)))


def latest_html(lang, tb=None):
    """新着（日付で変わる所＝<!--S:knew--> の中に入る）。"""
    tb = tb or table()
    cards = [c for c in hub_cards(lang, tb) if c["date"]]
    cards.sort(key=lambda c: (c["date"], int(re.match(r"\d+", c["num"] or "0").group(0)) if re.match(r"\d+", c["num"] or "") else 0), reverse=True)
    fresh = new_slugs(lang, tb)
    out = []
    for i, c in enumerate(cards[:NEW_N]):
        key = re.sub(r"^(kn-)?cat-", "", c["cat"])
        pic = kpic(lang, c["slug"], key, "" if i else ' fetchpriority="high"')   # 頁の一番上の絵（スマホの低速の回線で、出るまで7秒かかっていた）
        pages, figs = series_size(lang, c["slug"], tb)
        size = ('<span class="kt-ns">%s</span>' % esc(tb["ui"][lang]["series"].format(p=pages, f=figs))) if pages > 1 else ""
        out.append('<a class="kt-nw" href="%s">%s<span class="kt-nd">%s<time datetime="%s">%s</time></span><span class="kt-nt">%s</span>%s</a>'
                   % (c["href"], pic, new_badge(lang, fresh.get(c["slug"]), tb), c["date"], esc(fmt_date(lang, c["date"])), esc(c["short"]), size))
    return "\n" + "\n".join(out) + "\n"


def sec_new(lang, tb):
    ui = tb["ui"][lang]
    return ('<section class="kt-sec kt-new" id="latest" aria-labelledby="kl-h">\n<h2 class="kt-h2" id="kl-h">%s</h2>\n<p class="kt-sub">%s</p>\n'
            '<div class="kt-newg"><!--S:knew-->%s<!--/S:knew--></div>\n</section>\n' % (esc(ui["new_h"]), esc(ui["new_sub"].format(n=NEW_DAYS)), latest_html(lang, tb)))


def en_title(t):
    """英語で配信した本の題は「日本語の題｜英語の題」の形なので、英語の頁では英語の側だけを出す。"""
    tail = t.rsplit("｜", 1)[-1].strip()
    return tail if tail.isascii() and " " in tail else t


def release_items(lang, tb=None):
    """プレスリリースの全部 [{date, title, href, ext, article}]（新しい順）。
    報道資料室の配信済みの本（その言葉で配信した物・同じ題は1本）と、kind: release の記事（その言葉の頁がある物）。
    中国語は報道資料室が無いので記事だけ。本のリンクは報道資料室の一覧と同じ（当社の頁があればそこ・無ければ配信先）。"""
    tb = tb or table()
    arts = [{"date": first_date(lang, r["slug"]), "title": page_h1(lang, r["slug"]), "href": col_href(lang, r["slug"]), "ext": False, "article": True}
            for th in tb["themes"] for r in th["rows"] if is_release(r) and has(lang, r["slug"])]
    books = []
    if lang in NEWSROOM:
        import build_newsroom as nr   # 報道資料室の並びとリンクの決め方をそのまま使う
        seen = {}
        for r in nr.entries(nr.load()):
            if nr.lang_of(r) != lang:
                continue
            own = nr.NP.page_path(r) if nr.has_page(r) else ""
            key = nr.squash(r["title"])
            if key in seen:           # 同じ発表を2つの配信先で出した本: 当社の頁がある方の1本
                if own and seen[key]["ext"]:
                    seen[key].update(href=own, ext=False)
                continue
            seen[key] = {"date": r["date"], "title": en_title(r["title"]) if lang == "en" else r["title"], "href": own or r["url"], "ext": not own, "article": False}
        books = list(seen.values())
    return sorted(arts + books, key=lambda x: x["date"], reverse=True)


def release_rows(lang, tb=None):
    """段に出す行: 記事は全部、残りを報道資料室の新しい本で RELEASE_N 行まで。新しい順。"""
    items = release_items(lang, tb)
    room = max(0, RELEASE_N - sum(1 for x in items if x["article"]))
    out = []
    for x in items:
        if x["article"]:
            out.append(x)
        elif room:
            out.append(x)
            room -= 1
    return out


def sec_releases(lang, tb):
    ui = tb["ui"][lang]
    rows = release_rows(lang, tb)
    if not rows:
        return ""
    lis = "\n".join('<li class="kt-r kt-pr"><a class="kt-pa" href="%s"%s><time datetime="%s">%s</time><span>%s</span></a></li>'
                    % (attr(x["href"]), ' rel="noopener"' if x["ext"] else "", x["date"], esc(fmt_date(lang, x["date"])), esc(x["title"])) for x in rows)
    more = ('<p class="kt-prm"><a href="%s">%s →</a></p>' % (NEWSROOM[lang], esc(ui["rel_all"]))) if lang in NEWSROOM else ""
    return ('<section class="kt-sec kt-rel" id="releases" aria-labelledby="kt-rel-h">\n<h2 class="kt-h2" id="kt-rel-h">%s</h2>\n<p class="kt-sub">%s</p>\n'
            '<div class="kt-prbox"><!--S:krel-->\n<ul class="kt-prl">\n%s\n</ul>\n<!--/S:krel-->%s</div>\n</section>\n'
            % (esc(ui["rel_h"]), esc(ui["rel_sub"]), lis, more))


def sec_tabs(lang, tb):
    """目次のいちばん上の、ナレッジとプレスリリースの切り替え（それぞれの段へ飛ぶだけのリンク）。"""
    ui = tb["ui"][lang]
    n = len(release_items(lang, tb))
    pr = ('<a href="#releases">%s <b><!--S:kreln-->%s<!--/S:kreln--></b></a>' % (esc(ui["rel_h"]), esc(ui["count"].format(n=n)))) if n else ""
    k = ui["count"].format(n="<!--S:ktab-->%d<!--/S:ktab-->" % article_count(lang, tb))
    return ('<nav class="kt-tabs" aria-label="%s"><a href="#latest">%s <b>%s</b></a>%s</nav>\n'
            % (attr(ui["tabs_aria"]), esc(ui["tab_k"]), k, pr))


def sec_paths(lang, tb):
    ui = tb["ui"][lang]
    ths = {th["key"]: th for th in tb["themes"]}
    boxes = []
    for p in tb["paths"]:
        name = text_of(p["name"], lang)
        if not name:
            continue
        chips = " ".join('<a href="#%s">%s</a>' % (theme_id(lang, ths[k]), esc(text_of(ths[k]["tag"], lang))) for k in p["themes"] if rows_of(lang, ths[k]))
        links = [l for l in p.get("links", []) if text_of(l["href"], lang)]
        more = "".join('<a class="kt-pl" href="%s">%s →</a>' % (attr(text_of(l["href"], lang)), esc(text_of(l["label"], lang))) for l in links)
        boxes.append('<div class="kt-path" id="%s"><h3>%s</h3><p class="kt-chips">%s</p>%s</div>' % (p["id"], esc(name), chips, more))
    doors = [d for d in tb["doors"] if text_of(d["href"], lang)]
    dl = "".join('<a href="%s">%s</a>' % (attr(text_of(d["href"], lang)), esc(text_of(d["label"], lang))) for d in doors)
    return ('<section class="kt-sec kt-paths" id="for-you" aria-labelledby="kh-paths-h">\n<h2 class="kt-h2" id="kh-paths-h">%s</h2>\n'
            '<div class="kt-pathg">%s</div>\n<h2 class="kt-h2 kt-h2s">%s</h2>\n<nav class="kt-doors">%s</nav>\n</section>\n'
            % (esc(ui["paths_h"]), "".join(boxes), esc(ui["doors_h"]), dl))


SCRIPT = r"""<script>
(function(){
  // 「新着」の札は、出てから %d 日を過ぎたら外す（頁を組み直さない週でも古い札を残さない）
  [].slice.call(document.querySelectorAll('.kt-nb')).forEach(function(b){ if(Date.now()-Date.parse(b.getAttribute('data-d')+'T00:00:00+09:00')>%d*864e5) b.parentNode.removeChild(b); });
  var q=document.getElementById('kq'), cnt=document.getElementById('kq-count'), none=document.getElementById('kh-none');
  var rows=[].slice.call(document.querySelectorAll('.kt-r')), blocks=[].slice.call(document.querySelectorAll('.kt-th'));
  var folds=[].slice.call(document.querySelectorAll('.kt-fold')), keys=null, typed=false, timer=null, was={};
  if(!q||!rows.length) return;
  function norm(t){return (t||'').toLowerCase().replace(/[\s\u3000]+/g,'');}
  function apply(){
    if(!keys){ keys=rows.map(function(r){return norm(r.textContent+' '+(r.getAttribute('data-k')||''));}); }
    var v=norm(q.value), shown=0;
    rows.forEach(function(r,i){var hit=!v||keys[i].indexOf(v)!==-1;r.classList.toggle('is-hidden',!hit);if(hit&&v)shown++;});
    blocks.forEach(function(b){b.classList.toggle('is-empty',!!v&&!b.querySelector('.kt-r:not(.is-hidden)'));});
    var rel=document.getElementById('releases'); if(rel) rel.classList.toggle('is-empty',!!v&&!rel.querySelector('.kt-r:not(.is-hidden)'));
    folds.forEach(function(f,i){ if(v){ if(!(i in was)) was[i]=f.open; f.open=true; } else if(i in was){ f.open=was[i]; delete was[i]; } });
    document.documentElement.classList.toggle('kh-q',!!v);
    if(cnt) cnt.textContent=v?(shown+(document.documentElement.lang==='en'?'':(document.documentElement.lang.indexOf('zh')===0?'篇':'件'))):'';
    if(none) none.classList.toggle('show',!!v&&shown===0);
    clearTimeout(timer);
    if(v&&typed&&typeof window.gtag==='function'){
      timer=setTimeout(function(){try{window.gtag('event','knowledge_search',{search_term:q.value.slice(0,40),results:shown});}catch(e){}},1200);
    }
  }
  q.addEventListener('input',function(e){ if(e.isComposing) return; typed=true; apply(); });
  q.addEventListener('compositionend',function(){ typed=true; apply(); });
  q.addEventListener('keydown',function(e){if(e.key==='Escape'){q.value='';apply();}});
  // 絵やテーマの帯の住所（#cat-…）へ飛ぶ時は、検索を外して棚を見せる
  window.addEventListener('hashchange',function(){ if(q.value){ q.value=''; apply(); } });
  try{var m=/[?&]q=([^&]+)/.exec(location.search);if(m){q.value=decodeURIComponent(m[1].replace(/\+/g,' '));apply();}}catch(e){}
})();
</script>""".replace("%d", str(NEW_DAYS))


def region(lang, tb=None):
    tb = tb or table()
    art = ART.read_text(encoding="utf-8").strip()
    parts = [BEGIN, "<!-- この区画は scripts/build_knowledge_toc.py が表 scripts/data/knowledge_toc.json から組む。手で直さない。 -->",
             art, '<div class="kt">', sec_tabs(lang, tb), sec_new(lang, tb), sec_map(lang, tb), sec_start(lang, tb), sec_shelves(lang, tb),
             sec_releases(lang, tb) + sec_paths(lang, tb),
             "</div>", SCRIPT, END]
    return "\n".join(parts)


CSS = r"""<style>
/* ナレッジの目次（scripts/build_knowledge_toc.py が書く） */
.kt{--kt-ink:#0B1530;--kt-body:#24304A;--kt-mut:#4A5568;--kt-line:#E3E8F2;--kt-navy:#1F2A48;--kt-acc:#5B32B5;font-family:var(--m-cjk,'Noto Sans JP','Noto Sans SC',sans-serif);color:var(--kt-body);padding-top:30px}
.kt-sec{margin:0 0 44px}
.kt-tabs{display:flex;gap:8px;margin:-12px 0 26px}
.kt .kt-tabs a{font-size:15px;font-weight:800;line-height:1.5;color:var(--kt-navy);background:#fff;border:1px solid #C9D0DC;border-radius:999px;padding:6px 18px;white-space:nowrap}
.kt .kt-tabs a:first-child{color:#fff;background:var(--kt-navy);border-color:var(--kt-navy)}
.kt-tabs b{font-size:13px;font-weight:700;opacity:.8;margin-left:4px}
.kt .kt-tabs a:hover{border-color:var(--kt-acc);color:var(--kt-acc)}
.kt .kt-tabs a:first-child:hover{color:#fff;background:var(--kt-acc)}
#latest,#releases{scroll-margin-top:110px}
.kt .kt-h2{font-size:22px!important;line-height:1.4;font-weight:800;color:var(--kt-ink);margin:0 0 6px;letter-spacing:.01em}
.kt .kt-h2.kt-h2s{font-size:17px!important;margin-top:22px!important}
.kt-sub{font-size:14px;color:var(--kt-mut);margin:0 0 14px;line-height:1.6}
.kt-mapbox{background:#fff;border:1px solid var(--kt-line);border-radius:18px;padding:16px 14px 10px;box-shadow:0 8px 22px rgba(31,42,72,.06)}
.kt-map{display:block;width:100%;height:auto}
.kt-map-n{display:none;max-width:420px;margin:0 auto}
.kt-map a{cursor:pointer}
.kt-map .kt-msb{fill:transparent;transition:fill .15s}
.kt-map a.kt-ms:hover .kt-msb,.kt-map a.kt-ms:focus .kt-msb{fill:#F2EDFF}
.kt-map .kt-mp rect{fill:#F4F7FD;stroke:#C9D0DC;stroke-width:1.2;transition:fill .15s,stroke .15s}
.kt-map .kt-mp:hover rect,.kt-map .kt-mp:focus rect{fill:#F2EDFF;stroke:#5B32B5}
.kt-map a:focus{outline:none}
.kt-map a:focus-visible .kt-msb,.kt-map a:focus-visible rect{stroke:#5B32B5;stroke-width:2}
.kt-stg{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.kt-st{display:flex;flex-direction:column;background:#fff;border:1px solid var(--kt-line);border-radius:18px;padding:14px 16px 16px;text-decoration:none;color:inherit;box-shadow:0 8px 22px rgba(31,42,72,.06);transition:transform .15s,box-shadow .15s}
.kt-st:hover{transform:translateY(-3px);box-shadow:0 16px 32px rgba(31,42,72,.12)}
.kt-st .kpic{display:block;margin:0 0 12px;border-radius:12px;overflow:hidden;border:1px solid var(--kt-line);background:#fff}
.kt-st .kpic img{display:block;width:100%;height:auto;aspect-ratio:16/10;object-fit:contain}
.kt-st .kt-stp{display:block;width:100%;height:auto;aspect-ratio:16/10;background:#F6F8FC;border-radius:12px;margin:0 0 12px}
.kt-stt{font-size:18px;font-weight:800;color:var(--kt-ink);line-height:1.45}
.kt-stl{font-size:14px;line-height:1.7;color:var(--kt-mut);margin:6px 0 10px;flex:1}
.kt-go{font-size:14px;font-weight:700;color:var(--kt-acc)}
.kt-bar.kh-bar{position:sticky;top:44px;z-index:20;display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;background:rgba(255,252,245,.96);padding:8px 2px;margin:4px 0 14px;border:0;border-radius:0;box-shadow:none}
.kt-bar.kh-bar::-webkit-scrollbar{display:none}
.kt-bar.kh-bar a{flex:0 0 auto;font-size:13.5px;font-weight:700;color:var(--kt-navy);text-decoration:none;background:#fff;border:1px solid var(--kt-line);border-radius:999px;padding:5px 12px;white-space:nowrap}
.kt-bar.kh-bar a.on,.kt-bar.kh-bar a:hover{border-color:var(--kt-acc);color:var(--kt-acc);background:#F2EDFF}
.kt-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start}
.kt .kt-th{margin:0!important;}
.kt-th{background:#fff;border:1px solid var(--kt-line);border-radius:18px;padding:16px 18px 14px;scroll-margin-top:110px;box-shadow:0 8px 22px rgba(31,42,72,.05)}
.kt-anc{display:block;position:relative;top:-110px}
.kt-hd{display:flex;gap:14px;align-items:center;margin:0 0 10px}
.kt-pic{flex:0 0 120px;width:120px;height:80px;background:#F6F8FC;border-radius:12px}
.kt-hx{min-width:0}
.kt .kt-th h2.cat-title{font-size:19px!important;line-height:1.4;font-weight:800;color:var(--kt-ink);margin:0;padding:0;border:0}
/* 中国語の頁は本文の入れ物（.column-container）の中にあり、theme.css の本文の h2 の飾り（縦の色線・上の余白・大きな字）が当たる。目次の見出しでは外す */
.kt .kt-h2,.kt h2.cat-title{border:0!important;padding:0!important;background:none!important;margin-top:0!important;line-height:1.4!important}
.kt-n{display:inline-block;font-size:12.5px;font-weight:700;color:var(--kt-mut);background:#F4F7FD;border-radius:999px;padding:1px 9px;margin-left:8px;vertical-align:2px}
.kt-lead{font-size:13.5px;line-height:1.6;color:var(--kt-mut);margin:4px 0 0}
.kt-list{list-style:none;margin:0;padding:0}
.kt-r{border-top:1px solid #EEF1F6}
.kt-r a{display:block;text-decoration:none;color:var(--kt-body);font-size:15px;line-height:1.5;padding:8px 22px 8px 2px;position:relative}
.kt-r a::after{content:"›";position:absolute;right:4px;top:50%;transform:translateY(-52%);color:#9AA4B3;font-size:18px}
.kt-r a:hover{color:var(--kt-acc)}
.kt-r a.kt-m{font-weight:800;color:var(--kt-ink)}
.kt-r.kt-c a{padding-left:20px;font-size:14px;color:var(--kt-body)}
.kt-r.kt-c a::before{content:"";position:absolute;left:7px;top:8px;bottom:50%;width:7px;border-left:1.5px solid #C9D0DC;border-bottom:1.5px solid #C9D0DC;border-bottom-left-radius:4px}
.kt-fold summary{list-style:none;cursor:pointer;font-size:14px;font-weight:700;color:var(--kt-acc);padding:9px 2px 2px;border-top:1px solid #EEF1F6}
.kt-fold summary::-webkit-details-marker{display:none}
.kt-fold summary::after{content:" ↓"}
.kt-fold[open] summary::after{content:" ↑"}
.kt-fold summary .c,.kt-fold[open] summary .o{display:none}
.kt-fold[open] summary .c{display:inline}
.kt-fold[open] summary{padding-bottom:4px}
.kt-guide{font-size:13px;color:var(--kt-mut);margin:10px 0 0;line-height:1.7}
.kt .kt-guide a{color:var(--kt-navy)!important;font-weight:700;border-bottom:1px solid #C9D0DC}
.kt-newg{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.kt-nw{display:flex;flex-direction:column;background:#fff;border:1px solid var(--kt-line);border-radius:14px;padding:10px 12px 12px;text-decoration:none;color:inherit}
.kt-nw:hover{border-color:var(--kt-acc)}
.kt-nw .kpic{display:block;border-radius:10px;overflow:hidden;border:1px solid var(--kt-line);margin:0 0 8px}
.kt-nw .kpic img{display:block;width:100%;height:auto;aspect-ratio:16/10;object-fit:contain;background:#fff}
.kt-nd{display:flex;align-items:center;gap:8px;margin:0 0 5px}
.kt-nw time{font-size:13px;font-weight:700;color:var(--kt-mut)}
.kt-nt{font-size:14.5px;font-weight:800;line-height:1.5;color:var(--kt-ink);flex:1}
.kt-ns{display:block;font-size:12.5px;font-weight:700;color:var(--kt-mut);margin-top:8px}
.kt-pp{display:inline-block;font-size:12px;font-weight:700;line-height:1.5;color:var(--kt-mut);background:#F4F7FD;border-radius:999px;padding:0 8px;margin-left:7px;vertical-align:1px;white-space:nowrap}
.kt-prbox{background:#fff;border:1px solid var(--kt-line);border-radius:14px;padding:4px 18px}
.kt-prl{list-style:none;margin:0;padding:0}
.kt-r.kt-pr:first-child{border-top:0}
.kt-r.kt-pr a{display:flex;gap:16px;align-items:baseline;font-size:14px}
.kt-r.kt-pr a:hover{color:var(--kt-acc)}
.kt-pr time{flex:0 0 6.6em;font-size:13px;font-weight:700;color:var(--kt-mut);font-variant-numeric:tabular-nums}
.kt-pr span{min-width:0;overflow-wrap:anywhere}
.kt-prm{border-top:1px solid #EEF1F6;margin:0;padding:10px 0 8px;font-size:14px;font-weight:700}
.kt .kt-prm a{color:var(--kt-acc)}
.kt-nb{display:inline-block;font-size:12px;font-weight:800;line-height:1.5;color:#fff;background:#C2410C;border-radius:6px;padding:1px 7px;margin-right:7px;vertical-align:1px;white-space:nowrap}
.kt-nd .kt-nb{margin-right:0}
.kt-xb{display:inline-block;font-size:12px;font-weight:800;line-height:1.5;color:#0F7A52;background:#E6F4EE;border-radius:6px;padding:1px 7px;margin-right:7px;vertical-align:1px;white-space:nowrap}
.kt-xa .kt-xb{display:table;margin:0 0 3px}
.kt-fold summary .kt-nb{margin:0 0 0 8px}
.kt-pathg{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.kt-path{background:#fff;border:1px solid var(--kt-line);border-radius:14px;padding:12px 14px;scroll-margin-top:110px}
.kt .kt-path h3{font-size:16px;font-weight:800;color:var(--kt-ink);margin:0 0 8px}
.kt-chips{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 6px}
.kt .kt-chips a{font-size:13px;font-weight:700;color:var(--kt-navy)!important;text-decoration:none;background:#F4F7FD;border:1px solid var(--kt-line);border-radius:999px;padding:3px 10px}
.kt-chips a:hover{border-color:var(--kt-acc);color:var(--kt-acc)}
.kt .kt-pl{display:block;font-size:13.5px;color:var(--kt-navy)!important;text-decoration:none;font-weight:600;padding:3px 0}
.kt-pl:hover{color:var(--kt-acc)}
.kt-doors{display:flex;flex-wrap:wrap;gap:8px}
.kt .kt-doors a{font-size:14px;font-weight:700;color:var(--kt-navy)!important;text-decoration:none;background:#fff;border:1px solid var(--kt-line);border-radius:999px;padding:6px 14px}
.kt-doors a:hover{border-color:var(--kt-acc);color:var(--kt-acc)}
.kt a{text-decoration:none!important}
.kt .is-hidden,.kt .is-empty{display:none!important}
.kh-q .kt-mapsec,.kh-q .kt-start,.kh-q .kt-new,.kh-q .kt-paths,.kh-q .kt-tabs,.kh-q .kt-prm,.kh-q .kt-fold summary{display:none}
.kh-q .kt-grid{grid-template-columns:1fr}
.kh-none{display:none;padding:22px;border:1px dashed var(--kt-line,#E3E8F2);border-radius:12px;color:#5B667A;font-size:14px;text-align:center;margin:0 0 16px}
.kh-none.show{display:block}
.kh-search{display:flex;align-items:center;gap:12px;max-width:640px}
.kh-search input{flex:1;font:inherit;font-size:15px;padding:10px 16px 10px 42px;border:1px solid #E3E8F2;border-radius:10px;background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%235B667A' stroke-width='2.2' stroke-linecap='round'%3E%3Ccircle cx='11' cy='11' r='7'/%3E%3Cpath d='m20 20-3.5-3.5'/%3E%3C/svg%3E") no-repeat 15px center;outline:none;min-width:0}
.kh-search input:focus{border-color:#5B32B5;box-shadow:0 0 0 3px rgba(91,50,181,.12)}
.kh-search .kq-count{font-size:13px;color:#5B667A;white-space:nowrap;min-width:3em}
@media (max-width:1000px){.kt-newg{grid-template-columns:1fr 1fr}}
@media (max-width:860px){.kt-grid{grid-template-columns:1fr}.kt-stg{grid-template-columns:1fr 1fr 1fr;gap:10px}.kt-stt{font-size:16px}.kt-stl{font-size:13px}}
/* 広い絵は字が12px以上になる幅（箱 1024px＝頭の帯と同じ幅）で出す。本文の入れ物より広いので、箱だけ左右へはみ出させる */
@media (min-width:1100px){.kt-mapbox{margin-left:calc((100% - 1024px) / 2);margin-right:calc((100% - 1024px) / 2)}}
@media (max-width:1099px){.kt-map-w{display:none}.kt-map-n{display:block}}
@media (max-width:759px){
  .section > .wrapper > .kt{margin-left:-34px;margin-right:-34px}
  .column-container > .kt{margin-left:-10px;margin-right:-10px}
  .kt-mapbox{padding:12px 8px 8px}
  .kt-stg{grid-template-columns:1fr}
  .kt-st{flex-direction:row;flex-wrap:wrap;align-items:flex-start;padding:12px}
  .kt-st .kpic,.kt-st .kt-stp{flex:0 0 132px;width:132px;margin:0 12px 0 0}
  .kt-stt{flex:1;min-width:0;font-size:16px}
  .kt-stl{flex:0 0 100%;margin:8px 0 6px;font-size:13.5px}
  .kt-pathg{grid-template-columns:1fr}
  .kt-bar.kh-bar{top:52px}
  .kt-th{padding:14px 14px 12px}
  .kt-pic{flex-basis:96px;width:96px;height:64px}
  .kt .kt-th h2.cat-title{font-size:17px!important}
  .kt-r a{padding-top:6px;padding-bottom:6px;font-size:14.5px}
  .kt-r.kt-c a{font-size:13.5px}
  .kt-sec{margin-bottom:36px}
  .kt-tabs{margin:-14px 0 22px}
  .kt .kt-tabs a{font-size:14px;padding:6px 14px}
  .kt-prbox{padding:4px 12px}
  .kt-r.kt-pr a{flex-direction:column;gap:1px}
  .kt-pr time{flex:none}
  .kt-path{padding:10px 12px}
  .kt .kt-path h3{margin-bottom:6px}
  .kt .kt-h2{font-size:20px!important}
}
@media (max-width:480px){.kt-newg{grid-template-columns:1fr 1fr;gap:10px}.kt-nt{font-size:13.5px}.kh-search .kq-count{display:none}}
</style>"""


def css_block():
    return CSS_BEGIN + "\n" + CSS + "\n" + CSS_END


def apply(lang, src, tb=None):
    """頁の目次の区画と見た目の区画を書き直す（区画の印が無い頁は止まる）。"""
    tb = tb or table()
    if BEGIN not in src or END not in src:
        raise SystemExit("%s に %s の印が無い" % (HUBS[lang], BEGIN))
    if CSS_BEGIN not in src:
        raise SystemExit("%s に %s の印が無い" % (HUBS[lang], CSS_BEGIN))
    i, j = src.index(BEGIN), src.index(END) + len(END)
    src = src[:i] + region(lang, tb) + src[j:]
    i, j = src.index(CSS_BEGIN), src.index(CSS_END) + len(CSS_END)
    return src[:i] + css_block() + src[j:]


def main():
    write = "--write" in sys.argv
    tb = table()
    bad = problems(tb)
    for b in bad:
        print("  ✗", b)
    soft = notes(tb)
    for b in soft:
        print("  △", b)
    if "--check" in sys.argv:
        return 1 if bad or soft else 0
    if bad:
        raise SystemExit("表と頁が食い違うので組まない（上の行を直す）")
    for lang, name in HUBS.items():
        p = ROOT / name
        src = p.read_text(encoding="utf-8")
        new = apply(lang, src, tb)
        n = sum(len(rows_of(lang, th)) for th in tb["themes"])
        print("%s: ナレッジ %d本・プレスリリース %d本（段に %d行）" % (name, article_count(lang, tb), len(release_items(lang, tb)), len(release_rows(lang, tb))))
        print("%s: テーマ %d・行 %d・本編 %d%s" % (name, len([t for t in tb["themes"] if rows_of(lang, t)]), n, len(hub_cards(lang, tb)),
                                          "" if new == src else "（変わる）"))
        if write and new != src:
            p.write_text(new, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
