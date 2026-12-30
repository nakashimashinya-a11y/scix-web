#!/usr/bin/env python3
"""頁の技術の側の部品の自己検査（x-default・図を軽くする・報道資料室のリンクの今の行き先・前後の発表・書式の頁の並びと重み・字の形の読み込みの本数・渡した時の絵の言葉）。ネットは使わない。

    python3 scripts/selftest_seo_tech.py
"""
import glob
import io
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def ja_image(rel, src):
    """英語・中国語の頁が、日本語の字の絵（共通の1枚と、日本語のコラムの図の絵）を指しているか（日本語の頁を写して作ると混ざる・2026-12-30 に472頁）。"""
    return rel.startswith(("en/", "zh/", "zh-", "zh.")) and re.search(r"/img/(?:ogp-(?:m|note|data|lab)\.png|share/(?!en/|zh/))", src) is not None


def main() -> int:
    sys.path.insert(0, HERE)
    import build_newsroom as bn
    import build_templates as bt
    import newsroom_pages as npg
    import selftest_templates
    import shrink_png as sp
    import xdefault as xd
    ng = []

    def ok(cond, what):
        print(("ok   " if cond else "NG   ") + what)
        if not cond:
            ng.append(what)

    link = '<link rel="alternate" hreflang="%s" href="https://x/%s">\n'
    pair = "<head>\n" + link % ("ja", "a") + link % ("en", "en/a") + "</head><body></body>"
    ok('hreflang="x-default" href="https://x/en/a">' in xd.head(pair), "x-default: 対のある頁は英語の頁を指す")
    ok(xd.head(xd.head(pair)) == xd.head(pair), "x-default: 二度通しても同じ")
    alone = "<head>\n" + link % ("ja", "a") + "</head>"
    ok(xd.head(alone) == alone, "x-default: 対の無い頁には付けない")
    row = '<url><loc>https://x/a</loc><xhtml:link rel="alternate" hreflang="ja" href="https://x/a"/><xhtml:link rel="alternate" hreflang="zh-CN" href="https://x/zh-a"/></url>'
    ok('hreflang="x-default" href="https://x/a"/></url>' in xd.sitemap(row), "x-default: 英語が無ければ日本語（sitemap の行も）")

    ok(npg.live_href("https://dealroom.scix.co.jp/start/buy?src=newsroom").startswith("https://dealroom.scix.co.jp/?src=newsroom"), "報道資料室: 動いたマーケットの頁は今の住所を指す（? は残す）")
    moved = npg.own_moved()
    ok(moved and all(npg.live_href(k) not in moved for k in list(moved)[:200] if k.startswith("/")), f"報道資料室: 会社サイトの転送の元（{len(moved)}本）を指したままにしない")
    ok(npg.live_href("/column-noise") == "/column-noise" and npg.live_href("https://example.com/start/buy") == "https://example.com/start/buy", "報道資料室: 動いていない頁とよそのサイトは変えない")

    d = json.load(open(bn.DATA, encoding="utf-8"))
    rows = [r for r in d["releases"] if bn.has_page(r)]
    near = {r["id"]: bn.around(d, r) for r in rows}
    ok(all(near.values()) and all(p != npg.page_path(r) for r in rows for _, p, _ in near[r["id"]]), f"報道資料室: {len(rows)}本の全部に、前か次の発表がある（自分は指さない）")
    ok(all(p.startswith("/en/") == (bn.lang_of(r) == "en") for r in rows for _, p, _ in near[r["id"]]), "報道資料室: 前後の発表は同じ言葉どうし")

    hub, items = bt.load()
    sib = {x["slug"]: bt.siblings(x["slug"], hub["stages"]) for x in items}
    ok(all(v and k not in v and len(v) == len(set(v)) for k, v in sib.items()), "書式: どの頁にも、前後の仕事の書式がある（自分・重なりは無い）")

    selftest_templates.run(ok)   # 書式: 重み・場面の組・「まずこれだけ」の帯・zip のフォルダ

    # 字の形（2026-12-26 1頁で 120〜140本を読んでいたのをやめた）: 日本語・中国語の字は端末の物・Google から読むのは数字と見出しの Inter Tight と、theme.css の Noto の2本（数字・英字／矢印）だけ
    root = os.path.dirname(HERE)
    bad = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("node_modules", "__pycache__")]
        for f in files:
            if f.endswith((".html", ".js", ".css")) or (f.endswith(".py") and base.startswith(HERE)):
                s = open(os.path.join(base, f), encoding="utf-8", errors="ignore").read()
                if re.search(r"fonts\.googleapis\.com/css2?\?[^\"'\s)]*Noto|family=Noto\+Sans", s) and f != os.path.basename(__file__):
                    bad.append(os.path.relpath(os.path.join(base, f), root))
    ok(not bad, "字の形: 日本語・中国語の字を Google から読む行が無い" + ("（%d枚: %s）" % (len(bad), "・".join(bad[:5])) if bad else ""))
    css = open(os.path.join(root, "theme.css"), encoding="utf-8").read()
    urls = set(re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+)\)", css))
    ok(len(urls) == 2 and all("unicode-range" in x for x in re.findall(r"@font-face\{[^}]*url\([^}]*\}", css)), "字の形: theme.css が読む字体は2本（数字・英字と矢印）だけ")
    first = re.findall(r'src:local\("([^"]+)"\)', css)
    ok(first and all(x.startswith(("Hiragino", "PingFang")) for x in first), "字の形: 端末の字体は Mac・iPhone の名前を先に探す（外れを先に探すと最初の表示が遅れる）")
    ok(all("unicode-range:U+0100-" in x for x in re.findall(r"@font-face\{[^}]*src:local\([^}]*\}", css)), "字の形: 端末の日本語の字体を英数字に使わない（使うと、英数字の字体が届いた時に行が詰まって頁がずれる）")
    links = [h["value"] for r in json.load(open(os.path.join(root, "vercel.json"), encoding="utf-8"))["headers"] for h in r["headers"] if h["key"] == "Link"]
    ok(len(links) == 1 and links[0][1:links[0].index(">")] in urls and "crossorigin" in links[0], "字の形: vercel.json で先に取る字体は theme.css の英数字の1本と同じ物")
    half = [f for f in glob.glob(os.path.join(root, "img/kn/*/*.webp")) if not os.path.exists(os.path.join(os.path.dirname(f), "480", os.path.basename(f)))]
    ok(not half, "札の絵: 全部に半分の大きさの版がある（無い物 %d枚）" % len(half))

    # sitemap の日付（2026-12-27）: 置き場の index.html の頁も見る・--dated は日付の無い頁に commit の日を付けない
    import sync_sitemap_lastmod as sl
    sys.path.insert(0, os.path.join(HERE, "seo"))
    import audit_pages as ap
    here = os.getcwd()
    with tempfile.TemporaryDirectory() as t:
        os.chdir(t)
        try:
            os.makedirs("research/flash")
            for p, s in (("research/flash/index.html", '{"dateModified": "2026-12-26"}'), ("column-a.html", '{"dateModified":"2026-12-20T00:00:00+09:00"}'), ("plain.html", "<p>x</p>")):
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(s)
            with open("sitemap.xml", "w", encoding="utf-8") as fh:
                fh.write("".join(f"<url><loc>https://www.scix.co.jp/{x}</loc><lastmod>2026-12-27</lastmod></url>\n" for x in ("research/flash", "column-a", "plain")))
            argv, out = sys.argv, sys.stdout
            sys.argv, sys.stdout = ["x", "--dated", "--write"], io.StringIO()
            try:
                rc = sl.main()
            finally:
                sys.argv, sys.stdout = argv, out
            with open("sitemap.xml", encoding="utf-8") as fh:
                got = re.findall(r"<lastmod>([^<]+)<", fh.read())
        finally:
            os.chdir(here)
    ok(rc == 0 and got == ["2026-12-26", "2026-12-20", "2026-12-27"], "sitemap: 日付の在る頁だけ、頁の日に揃える（置き場の頁も・日付の無い頁は触らない）")
    m = "https://dealroom.scix.co.jp/catalog/"
    ok(ap.missing_entries(f"{m}area/hokkaido {m}voltage/low-voltage") == [] and ap.missing_entries(f"{m}area/hokaido") == ["area/hokaido"], "マーケットの入口: 0件の管区は止めず、無い名前だけ止める")

    ok(ja_image("en/a.html", '<meta property="og:image" content="https://www.scix.co.jp/img/ogp-m.png">') and ja_image("zh-a.html", '"url": "https://www.scix.co.jp/img/share/column-x.jpg?v=1"')
       and all(ja_image("en/a.html", "/img/ogp-%s.png" % k) and not ja_image("en/a.html", "/img/ogp-%s-en.png" % k) for k in ("note", "data", "lab"))
       and not ja_image("en/a.html", '<meta property="og:image" content="https://www.scix.co.jp/img/ogp-m-en.png">') and not ja_image("a.html", "/img/ogp-m.png"), "渡した時の絵: 日本語の字の絵を指す英語・中国語の頁を見つける")
    root = os.path.dirname(HERE)
    both = [os.path.relpath(p, root) for p in glob.glob(os.path.join(root, "en", "**", "*.html"), recursive=True) + glob.glob(os.path.join(root, "zh*.html")) + glob.glob(os.path.join(root, "zh", "**", "*.html"), recursive=True)]
    hit = [f for f in sorted(both) if ja_image(f, open(os.path.join(root, f), encoding="utf-8").read())]
    ok(len(both) > 100 and not hit, f"渡した時の絵: 英語・中国語の {len(both)} 頁が、日本語の字の絵を指していない（/img/ogp-m-en.png・/img/ogp-m-zh.png にする）" + ("" if not hit else ": " + " ".join(hit[:8])))

    ok(sp.shrink(b"x" * 10, "/nonexistent") == b"x" * 10, "図: 小さい物は触らない")
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("--   図を軽くする試験は飛ばした（Pillow が無い）")
    else:
        im = Image.new("RGB", (1600, 1200), "white")
        dr = ImageDraw.Draw(im)
        for i in range(0, 1600, 3):
            dr.line((i, 0, 1600 - i, 1200), fill=((i * 7) % 200, (i * 3) % 160, 120))
        b = io.BytesIO()
        im.save(b, "PNG", compress_level=1)
        src = b.getvalue()
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "a.png")
            a = sp.shrink(src, p)
            ok(len(a) < 0.85 * len(src) and Image.open(io.BytesIO(a)).size == (1600, 1200) and sp.mark(a), f"図: 寸法はそのままで軽くなる（{len(src) // 1000}→{len(a) // 1000}KB）")
            with open(p, "wb") as fh:
                fh.write(a)
            ok(sp.shrink(src, p) == a and sp.shrink(a, p) == a, "図: 同じ元なら、置いてある物をそのまま返す（毎朝の回で中身が動かない）")
    print(f"\n{'NG ' + str(len(ng)) if ng else 'ok'}: 頁の技術の側の自己検査")
    return 1 if ng else 0


if __name__ == "__main__":
    raise SystemExit(main())
