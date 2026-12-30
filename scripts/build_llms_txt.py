#!/usr/bin/env python3
"""/llms.txt（機械向けの案内）を、sitemap の頁の題と説明から作る。

載せるのは今ある頁（sitemap.xml にある頁）の題・説明・住所だけ。題と説明は各頁の <title>・meta description そのまま
（言い換えない・足さない）。新しい主張・実績・利回り・手数料は書かない（O16-8）。手で直さない。

並び（2026-11-23・AI の答えに先に拾われたい順）:
  会社は何か（トップの説明・英語の会社案内の説明）
  → 売り案件の市場データ（/market-data・/en/market-data・/zh-market-data と、その頁の CSV）
  → 市場ノート（/research＝入口と月号の一覧 → 速報 /research/flash → 各号〔新しい号から〕→ /research/data と、その頁の CSV → エリア別）
  → 蓄電所マーケット（登録なしで価格を除く一覧＝マーケットのトップ・管内別の入口。会社サイトの /projects は 2026-11-25 にやめた）
  → 柱の頁（トップ・全体像・ガイド・買う／売るの入口・ナレッジの入口・会社案内）
  → プレスリリース（1本ごとの頁 /newsroom/<slug>・新しい本から。2026-12-06）
  → コラム → その他（問い合わせ・個人情報の方針）
各区画の中は 日本語 → English → 中文 の順、言葉の中は sitemap の順（市場ノートの区画だけは issue_key() の順）。
CSV の行の字は、その頁のダウンロードのリンクの字をそのまま使う。
マーケットの2行は、書く時に dealroom.scix.co.jp の頁の title と description を読んで写す（market_heads）。読めない時は今の llms.txt の行のまま、
それも無ければ下の MARKET（手で写し直す形は、マーケットの字が替わっても古いまま残った）。

    python3 scripts/build_llms_txt.py           # llms.txt を書く
    python3 scripts/build_llms_txt.py --check   # 書かずに、ずれているかだけ見る（ずれていれば 1）

2026-11-22 中島「Seo 対策も徹底してやって」。
"""
import html
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.scix.co.jp"
OUT = os.path.join(ROOT, "llms.txt")

# 蓄電所マーケット（別のリポジトリ・別の住所）の頁の title と description。本番の頁が読めず、今の llms.txt にも行が無い時だけ使う写し（2026-12-30 に写した）。
MARKET = {
    "ja": ("https://dealroom.scix.co.jp/",
           "蓄電所マーケット（ベスマ）｜系統用蓄電池（蓄電所）の売り案件一覧・売買",
           "蓄電所マーケット（ベスマ）は、系統用蓄電池（蓄電所）を買いたい会社と売りたい会社をつなぐ売買の場です。いま販売中の売り案件を、写真つきの一覧で見られます。"
           "高圧・特別高圧、完成渡し・権利渡し、エリア・電圧・電力の手続きの段階から探せます。登録は無料、買主の社名は面談の日時が決まるまで出ません。運営 サイエンスエックス株式会社。"),
    "en": ("https://dealroom.scix.co.jp/en",
           "Chikudensho Market | BESS projects for sale in Japan",
           "Chikudensho Market: grid-scale battery storage (BESS) projects for sale in Japan, completed plants and land-and-grid-rights deals. "
           "Prices after free sign-up."),
}


def fetch_head(url):
    """本番の頁の (title, description)。読めない・どちらかが無い時は None。"""
    if os.environ.get("SCIX_TEST_OFFLINE"):
        return None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "scix-web-build/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            s = r.read().decode("utf-8", "replace")
    except (OSError, ValueError):
        return None
    t = re.search(r"<title>([^<]+)</title>", s)
    d = re.search(r'<meta name="description" content="([^"]+)"', s)
    return (html.unescape(t.group(1)).strip(), html.unescape(d.group(1)).strip()) if t and d else None


def market_heads(cur, fetch=fetch_head):
    """マーケットの2行の {言葉: (住所, title, description)}。本番の字 → 今の llms.txt の行 → 下の写し、の順。"""
    out = {}
    for lg, (url, t, d) in MARKET.items():
        got = fetch(url)
        if not got:
            m = re.search(r"^- \[(.+?)\]\(" + re.escape(url) + r"\): (.+)$", cur, re.M)
            got = m.groups() if m else (t, d)
        out[lg] = (url,) + tuple(got)
    return out

# 区画: (鍵, 見出し)。頁の振り分けは section_of()。
SECTIONS = [
    ("data", "売り案件の市場データ（Market data: BESS projects for sale in Japan）"),
    ("notes", "市場リサーチと売上ラボ: 市場ノート・市場データ・2MW の蓄電所の売上（Market research and the 2MW Revenue Lab）"),
    ("market", "蓄電所マーケット・登録なしで見られる案件の一覧（Chikudensho Market: project list without registration, prices after registration）"),
    ("pillar", "柱のページ（Guides and main pages）"),
    ("form", "書式・手引き: 蓄電所の売買と開発で使う書式（Templates for BESS projects in Japan, Japanese only, free download）"),
    ("press", "プレスリリース（Press releases）"),
    ("column", "コラム（Columns）"),
    ("other", "その他（Optional）"),
]
LANG_NAMES = {"ja": "日本語", "en": "English", "zh": "中文"}


def file_of(url):
    p = url[len(BASE):].strip("/")
    for c in ([p + ".html", p + "/index.html"] if p else ["index.html"]):
        if os.path.isfile(os.path.join(ROOT, c)):
            return os.path.join(ROOT, c)
    return None


def head_of(path):
    s = open(path, encoding="utf-8").read()
    s = s[: s.find("</head>")]
    t = re.search(r"<title>(.*?)</title>", s, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', s)
    return (html.unescape(t.group(1)).strip() if t else ""), (html.unescape(d.group(1)).strip() if d else "")


def csv_links(path):
    """頁の中の CSV のダウンロードのリンク（住所・字）を、出てくる順に。字はリンクの字そのまま。"""
    s = open(path, encoding="utf-8").read()
    out = []
    for href, text in re.findall(r'<a [^>]*href="([^"]+\.csv)"[^>]*>(.*?)</a>', s, re.S):
        label = html.unescape(re.sub(r"<[^>]+>", "", text)).strip()
        url = href if href.startswith("http") else BASE + href
        if label and url not in [u for u, _ in out]:
            out.append((url, label))
    return out


def lang_of(url):
    p = url[len(BASE):]
    if p == "/en" or p.startswith("/en/"):
        return "en"
    if p == "/zh" or p.startswith("/zh-"):
        return "zh"
    return "ja"


def section_of(url):
    p = url[len(BASE):] or "/"
    if p in ("/en", "/zh"):
        return "pillar"
    bare = re.sub(r"^/(en/|zh-)", "/", p)  # /en/x と /zh-x を /x にそろえる
    if bare in ("/market-data", "/press"):
        return "data"
    if bare == "/research" or bare.startswith("/research/"):
        return "notes"
    if re.match(r"^/column-bess-earnings(?:-[a-z]+)?$", bare):   # 2MW の蓄電所は、どこで、いくら稼げるか（2026-12-20〜 市場リサーチの柱・住所は column- のまま）
        return "notes"
    if bare == "/projects" or bare.startswith("/projects-"):
        return "market"
    if re.match(r"^/templates?(-|$)", bare):           # 書式・手引き（scripts/build_templates.py・2026-12-25）
        return "form"
    if bare.startswith("/newsroom/"):                 # プレスリリース1本ごとの頁（scripts/build_newsroom.py。一覧の頁 /newsroom は柱の頁のまま）
        return "press"
    if bare.startswith("/column-"):
        return "column"
    if bare in ("/contact", "/request", "/privacy", "/thanks"):
        return "other"
    return "pillar"


def issue_key(url):
    """市場ノートの区画の並び: 入口（/research＝月号の一覧を兼ねる）→ 各号（新しい号を先に）→ 市場データ（/research/data・エリア）。
    同じ段の中は sitemap の順のまま（安定な並べ替え）。"""
    p = re.sub(r"^/(en/|zh-)", "/", url[len(BASE):])
    if p == "/research":
        return (0, 0)
    if p == "/research/flash":                       # 毎日更新の速報は入口の次（2026-11-23・市場の頁は速報と月号の2本）
        return (0, 1)
    if p == "/column-bess-earnings":                 # 2MW の蓄電所の柱（2026-12-20）: 入口 → 選んで比べる → 7つの頁（上の帯の3つ目）
        return (0, 2)
    if p.startswith("/column-bess-earnings-"):
        return (0, 4)
    m = re.search(r"^/research/(\d{4})-(\d{2})$", p)
    if m:
        return (1, -(int(m.group(1)) * 100 + int(m.group(2))))
    return (2, 0)


def build():
    cur = open(OUT, encoding="utf-8").read() if os.path.isfile(OUT) else ""
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    urls = []
    for u in re.findall(r"<loc>([^<]+)</loc>", sm):
        if u not in urls:
            urls.append(u)
    groups = {(k, lg): [] for k, _ in SECTIONS for lg in LANG_NAMES}
    for lg, (mu, t, d) in market_heads(cur).items():
        groups[("market", lg)].append((mu, [f"- [{t}]({mu}): {d}"]))
    seen_csv = set()
    for u in urls:
        f = file_of(u)
        if not f:
            continue
        t, d = head_of(f)
        rows = [f"- [{t}]({u})" + (f": {d}" if d else "")]
        sec = section_of(u)
        if sec in ("data", "notes"):
            for cu, label in csv_links(f):
                if cu not in seen_csv:
                    seen_csv.add(cu)
                    rows.append(f"- [{label}]({cu})")
        groups[(sec, lang_of(u))].append((u, rows))
    _, top_d = head_of(os.path.join(ROOT, "index.html"))
    _, en_co_d = head_of(os.path.join(ROOT, "en", "company.html"))
    out = ["# ScienceX（サイエンスエックス株式会社）", "", "> " + top_d, ">", "> " + en_co_d, "",
           "このファイルは、サイトにあるページの題と説明の一覧です（各ページの title と description をそのまま載せています）。"
           "蓄電所マーケットの2行は dealroom.scix.co.jp のページの title と description、CSV の行は各ページのダウンロードのリンクの字をそのまま載せています。",
           ""]
    for key, name in SECTIONS:
        out.append("## " + name)
        out.append("")
        for lg, lname in LANG_NAMES.items():
            items = groups[(key, lg)]
            if not items:
                continue
            if key == "notes":
                items = sorted(items, key=lambda it: issue_key(it[0]))
            if key == "press":                        # 住所の頭が配信の日なので、新しい本を先に
                items = sorted(items, key=lambda it: it[0], reverse=True)
            out.append(f"### {lname}")
            out.append("")
            for _, rows in items:
                out.extend(rows)
            out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def main():
    text = build()
    if "--check" in sys.argv:
        cur = open(OUT, encoding="utf-8").read() if os.path.isfile(OUT) else None
        if cur != text:
            print("ずれ: llms.txt")
            return 1
        return 0
    open(OUT, "w", encoding="utf-8").write(text)
    print(f"llms.txt を書いた: {text.count(chr(10) + '- [')} 行（頁・CSV・マーケット）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
