#!/usr/bin/env python3
"""コラムの文の中の、番号だけのリンク（54-3・COLUMN 51）に、行き先の頁の短い題を付ける（日英中・2026-12-27）。

番号だけでは、読む人に行き先が分からない。題は手で書かず、行き先の頁の今の題（h1 の「―」より前）から毎回取る。
長い題（日中 LIMIT 字・英 LIMIT 字より長い）は、ナレッジの目次の短い題（scripts/data/knowledge_toc.json の t）が短ければそれを使う。

  - 日 55-6「変圧器とキュービクルの納期」／英 55-6, “Transformer and cubicle lead times in Japan, 2026”／中 55-6「变压器和受电柜的交货期」
  - 1つの段落（p・li・td …）に同じ行き先が2度出る時は、初めの1つだけ。
  - 1つの段落に、題の要る行き先が3つ以上ある時は、題を並べると長くなるので付けない（文の中に「搬入の 55-4」のように話が書いてある）。
    話の書いていない番号だけ、行き先の題の中の短い語を1つ付ける（下の SHORT。新しく要る所は1行足す）。
  - もう題がそばに書いてある所（番号の後ろに「…」・直前に同じ題）と、1つずつ説明の付いた並び（p.qs-read）には足さない。
  - 売上ラボの8頁・書式の頁・市場リサーチは触らない（別の作り）。

何度走らせても同じ。行き先の題が変われば、付けた題も変わる。頁を組む台本（作業域の column57/台本/c57build.py・column_rebuild/setbuild.py）が組んだ後にも回る。
付けた題は、頁の中身の変更（14日の凍結・O16-37）に数えない（scripts/seo/common.py の _LINK_NAME_RE）。

    python3 scripts/add_link_names.py            # 書き換える
    python3 scripts/add_link_names.py --check    # 書き換えずに、ずれているかだけ見る（ずれていれば 1）
    python3 scripts/add_link_names.py --selftest # 決まりの自己検査
    python3 scripts/add_link_names.py 頁.html …   # その頁だけ（試し）
"""
from __future__ import annotations  # launchd の python3 は 3.9
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_PAGE = re.compile(r"^(?:en/|zh-)?(?:column-bess-earnings|template)")
LIMIT = {"ja": 24, "zh": 24, "en": 60}
MANY = 3
# 3つ以上並ぶ段落で、何の話かが文に書いていない番号に付ける語: {頁: {行き先: (日, 英, 中)}}。語は行き先の頁の h1 に在る物だけ（無ければ付けず、知らせる）
SHORT = {
    "buyer-check-contract": {
        "buyer-check": ("系統の権利", "grid rights", "电网接入权"),
        "buyer-check-site": ("土地", "land", "土地"),
        "buyer-check-equipment": ("電池", "batteries", "蓄电池"),
    },
    "cubicle-transformer": {
        "cubicle-transformer-transformer": ("損失", "losses", "损耗"),
        "cubicle-transformer-efficiency": ("2026年4月の基準", "the Top Runner standard", "领跑者标准"),
        "cubicle-transformer-grounding": ("接地", "grounding", "接地"),
    },
}
LINK = re.compile(r'<a class="c57x"(?P<at>[^>]*)>(?P<no>(?:COLUMN )?\d{1,3}(?:-\d{1,3})?)</a>')
NAME = re.compile(r'(<a class="c57x"[^>]*>(?:COLUMN )?\d{1,3}(?:-\d{1,3})?)<span class="c57t">[^<]*</span></a>')
SPLIT = re.compile(r"(</?(?:p|li|ul|ol|td|th|tr|dd|dt|dl|div|section|aside|figure|figcaption|table|h[1-6]|details|summary|blockquote|nav|article|main|br)\b[^>]*>)", re.I)
H1 = re.compile(r"<h1\b[^>]*>(.*?)</h1>", re.S)
UNSEEN = re.compile(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->", re.S | re.I)


def lang_of(f):
    return "en" if f.startswith("en/") else "zh" if f.startswith("zh-") else "ja"


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s)))


def h1_short(text):
    """h1 の、副題（<br>・span.c57sub・―・—）より前。"""
    m = H1.search(text)
    if not m:
        return ""
    t = plain(re.split(r'<br\b|<span class="c57sub"', m.group(1))[0]).strip()
    return re.split(r"\s*[―—｜|]\s*", t)[0].strip() or t


def toc_titles(root):
    out = {}

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("slug"), str) and isinstance(x.get("t"), dict):
                for k, v in x["t"].items():
                    out.setdefault((k, x["slug"]), v)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    p = os.path.join(root, "scripts/data/knowledge_toc.json")
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as fh:
            walk(json.load(fh))
    return out


class Titles:
    def __init__(self, root=ROOT):
        self.root, self.toc, self.memo, self.full = root, toc_titles(root), {}, {}

    def get(self, href):
        """(行き先の題, 目次の短い題)。頁が無ければ ("", "")。"""
        path = re.sub(r"^https://www\.scix\.co\.jp", "", href).split("#")[0].split("?")[0]
        if path not in self.memo:
            f = os.path.join(self.root, path.lstrip("/") + ".html")
            t = ""
            if path.startswith("/") and os.path.isfile(f):
                with open(f, encoding="utf-8") as fh:
                    src = fh.read()
                t, h = h1_short(src), H1.search(src)
                self.full[path] = plain(h.group(1)) if h else ""
            m = re.match(r"^/(en/|zh-)?column-(.+)$", path)
            s = self.toc.get(({"en/": "en", "zh-": "zh", None: "ja"}[m.group(1)], m.group(2)), "") if m else ""
            self.memo[path] = (t, s)
        return self.memo[path]

    def word(self, page, href, lang):
        """3つ以上並ぶ段落で、その番号に付ける短い語（SHORT）。行き先の題に無い語は付けない。"""
        slug = lambda x: re.sub(r"^/?(?:en/|zh-)?column-", "", re.sub(r"\.html$", "", x))
        path = re.sub(r"^https://www\.scix\.co\.jp", "", href).split("#")[0].split("?")[0]
        w = SHORT.get(slug(page), {}).get(slug(path))
        w = w[("ja", "en", "zh").index(lang)] if w else ""
        self.get(href)
        if w and re.sub(r"^the ", "", w.lower()) not in self.full.get(path, "").lower():
            print("SHORT の語「%s」が行き先の題に無い: %s → %s" % (w, page, path), file=sys.stderr)
            return ""
        return w

    def name(self, href, lang):
        t, s = self.get(href)
        return s if s and len(t) > LIMIT[lang] and len(s) < len(t) else t


def quoted(name, lang):
    name = re.sub(r"^[“\"]([^“”\"]*)[”\"]$", r"\1", name)   # 題がまるごとかぎの中の時は、外のかぎを重ねない
    if lang == "en":
        name = re.sub(r"“([^”]*)”|\"([^\"]*)\"", lambda m: "‘%s’" % (m.group(1) or m.group(2)), name)
        return ", “%s”" % html.escape(name, quote=False)
    if lang == "ja":
        name = name.replace("「", "『").replace("」", "』")
    return "「%s」" % html.escape(name, quote=False)


def strip(text):
    return NAME.sub(r"\1</a>", text)


def convert(text, lang, titles, stat=None, page=""):
    text = strip(text)
    hidden = [m.span() for m in UNSEEN.finditer(text)]
    parts, pos, out, last_open = SPLIT.split(text), 0, [], ""
    for i, seg in enumerate(parts):
        start = pos
        pos += len(seg)
        if i % 2:
            last_open = seg
            out.append(seg)
            continue
        links = [m for m in LINK.finditer(seg) if not any(a <= start + m.start() < b for a, b in hidden)]
        if not links or "qs-read" in last_open:
            out.append(seg)
            continue
        todo, seen = [], set()
        for m in links:
            href = re.search(r'href="([^"]*)"', m.group("at"))
            href = html.unescape(href.group(1)) if href else ""
            name = titles.name(href, lang)
            if not name or href in seen:
                continue
            after, before = plain(seg[m.end():m.end() + 400]), plain(seg[max(0, m.start() - 600):m.start()])[-100:]
            if re.match(r"\s*[,，、]?\s*[「『《“\"]", after) or any(x and x in before for x in titles.get(href)):
                seen.add(href)
                continue
            seen.add(href)
            todo.append((m, name))
        rows = [(m, quoted(n, lang)) for m, n in todo]
        if len(todo) >= MANY:
            words = [(m, titles.word(page, html.unescape(re.search(r'href="([^"]*)"', m.group("at")).group(1)), lang)) for m, _ in todo]
            rows = [(m, " on " + html.escape(w, quote=False) if lang == "en" else "「%s」" % html.escape(w, quote=False)) for m, w in words if w]
        if stat is not None:
            for k, v in (("links", len(links)), ("word" if len(todo) >= MANY else "inline", len(rows)), ("left", len(todo) - len(rows))):
                stat[k] = stat.get(k, 0) + v
        for m, q in reversed(rows):
            seg = seg[:m.end() - 4] + '<span class="c57t">' + q + "</span></a>" + seg[m.end():]
        out.append(seg)
    return "".join(out)


def pages():
    fs = glob.glob("*.html") + glob.glob("en/*.html")
    return sorted(f for f in fs if not SKIP_PAGE.match(f))


def selftest():
    class T(Titles):
        def __init__(self):
            self.toc, self.memo = {}, {"/column-a": ("題あ", ""), "/column-b": ("題い", ""), "/column-c": ("題「う」", ""), "/column-d": ("と" * 30, "短い題"), "/en/column-a": ("Title “A”", "")}
            self.root, self.full = "/nonexistent", {"/column-a": "題あ ― 副題", "/column-b": "題い"}
    t, bad = T(), []
    a = lambda s, no: '<a class="c57x" target="_top" href="%s">%s</a>' % (s, no)
    n = lambda s, no, q: '<a class="c57x" target="_top" href="%s">%s<span class="c57t">%s</span></a>' % (s, no, q)

    def eq(name, src, want, lang="ja", page=""):
        got = convert(src, lang, t, page=page)
        if got != want:
            bad.append("%s\n   得 %s\n   望 %s" % (name, got, want))
        if convert(got, lang, t, page=page) != got:
            bad.append(name + ": 2度目で変わる")
        if strip(got) != src:
            bad.append(name + ": 外すと元に戻らない")
    A, B, C, D = a("/column-a", "1-1"), a("/column-b", "COLUMN 2"), a("/column-c", "3"), a("/column-d", "4")
    eq("1つ", "<p>文（%s）。</p>" % A, "<p>文（%s）。</p>" % n("/column-a", "1-1", "「題あ」"))
    eq("英語", "<p>x (%s).</p>" % a("/en/column-a", "1-1"), "<p>x (%s).</p>" % n("/en/column-a", "1-1", ", “Title ‘A’”"), "en")
    eq("同じ段落の2度目", "<p>%s と %s</p><p>%s</p>" % (A, A, A), "<p>%s と %s</p><p>%s</p>" % (n("/column-a", "1-1", "「題あ」"), A, n("/column-a", "1-1", "「題あ」")))
    eq("題が既に在る", "<p>%s「題あ」で見ます。</p><p>「題い」（%s）</p>" % (A, B), "<p>%s「題あ」で見ます。</p><p>「題い」（%s）</p>" % (A, B))
    eq("長い題は目次の短い題・かぎの中のかぎ", "<li>%s・%s</li>" % (D, C), "<li>%s・%s</li>" % (n("/column-d", "4", "「短い題」"), n("/column-c", "3", "「題『う』」")))
    eq("3つ以上は番号のまま", "<p>前の%s・%s・%s で</p>" % (A, B, C), "<p>前の%s・%s・%s で</p>" % (A, B, C))
    SHORT["x"] = {"a": ("題", "title", "题"), "b": ("無い語", "none", "无")}
    three = "<p>%s・%s・%s</p>"
    eq("3つ以上で話の無い番号には、題の中の語", three % (A, B, C), three % (n("/column-a", "1-1", "「題」"), B, C), page="x")
    eq("説明つきの並び・頁の無い行き先", '<p class="qs-read">%s（土地）</p><p>%s</p>' % (A, a("/column-zzz", "9")), '<p class="qs-read">%s（土地）</p><p>%s</p>' % (A, a("/column-zzz", "9")))
    print("\n".join(bad) if bad else "ok: 番号のリンクの題の自己検査")
    return 1 if bad else 0


def main():
    os.chdir(ROOT)
    args = sys.argv[1:]
    if "--selftest" in args:
        return selftest()
    check = "--check" in args
    only = [a for a in args if not a.startswith("--")]
    titles, stat, changed, bare = Titles(), {}, [], set()
    for f in only or pages():
        with open(f, encoding="utf-8", newline="") as fh:
            src = fh.read()
        if 'class="c57x"' not in src:
            continue
        for m in LINK.finditer(strip(src)):
            h = re.search(r'href="([^"]*)"', m.group("at"))
            if h and not titles.name(html.unescape(h.group(1)), lang_of(f)):
                bare.add(h.group(1))
        new = convert(src, lang_of(f), titles, stat, f)
        if new != src:
            changed.append(f)
            if not check:
                with open(f, "w", encoding="utf-8", newline="") as fh:
                    fh.write(new)
    print("番号のリンク %d本: 題を付けた %d・短い語を付けた %d・3つ以上並んで番号のまま %d%s・%s %d頁" % (
        stat.get("links", 0), stat.get("inline", 0), stat.get("word", 0), stat.get("left", 0),
        "・行き先の題が取れない %s" % " ".join(sorted(bare)) if bare else "", "ずれ" if check else "書き換えた", len(changed)))
    if check and changed:
        print("  " + " ".join(changed[:12]) + (" …" if len(changed) > 12 else "") + "\n  → python3 scripts/add_link_names.py")
    return 1 if check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
