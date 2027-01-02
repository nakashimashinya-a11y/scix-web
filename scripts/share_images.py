#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""コラムの頁を渡した時・Google のおすすめ記事に出た時の絵（og:image・twitter:image・構造化データの image）を、その頁の図から作る（2026-12-30）。

    ~/.openclaw/workspace/.venv-forms/bin/python scripts/share_images.py --apply      # 無い絵・図が変わった絵だけ作り、頁の3か所を合わせる
    ~/.openclaw/workspace/.venv-forms/bin/python scripts/share_images.py --apply --only column-noise   # 1頁だけ
    ~/.openclaw/workspace/.venv-forms/bin/python scripts/share_images.py --apply --force               # 全部撮り直す
    python3 scripts/share_images.py --check   # 絵と頁が合っているか（ブラウザもネットも使わない・合わなければ 1）
    python3 scripts/share_images.py --list    # どの頁がどの図を使うかを出すだけ

- なぜ: 日本語のコラムは、どれも同じ1枚（/img/ogp-m.png）を指していた。Google の Discover の説明は「幅1200px以上・16:9・どの頁にも同じ絵や
  ロゴを使わない・字の多い絵を避ける」。Teams・LinkedIn・LINE で渡した時も、どの頁も同じ絵だった。
- 対象: 日本語の column-*.html のうち、索引に載せる頁（noindex・転送だけの頁は除く）。英語・中国語は、効いたら広げる。
- 図の選び方: 頁の図（<figure> の最初の svg＝広い画面の版）を上から見て、縦横比が RATIO の中で、1200×675 に収めた時にいちばん小さい字が
  MIN_FONT px 以上の、最初の1つ。合う図の無い頁は、共通の1枚のまま。目で見て合わなかった頁は PICK（何番目の図か）か SKIP（作らない訳）に書く。
  選ぶのは頁のファイルの字だけを見て決める（ブラウザは撮る時だけ）＝ --check が CI でも同じ図を選べる。
- 絵: 図を切らずに白地の 1200×675 に収めた JPEG（img/share/<頁の名前>.jpg）。WebP は、渡した先の画面で出ない事があるので使わない。
- 住所の後ろの ?v= は絵の中身の印。/img/ は1年の控えが効くので（vercel.json）、絵を替えたら住所も替わるようにする。
- 替えるのは head の絵の行と、Article の image だけ。題・説明・本文・dateModified・sitemap の日付は変えない。
- 図の印（svg の字の sha256）を img/share/manifest.json に持ち、図が変わったのに絵が古い頁を --check が名前で言う。
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import struct
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

BASE = "https://www.scix.co.jp"
COMMON = BASE + "/img/ogp-m.png"      # 共通の1枚（1200×630）
OUT = ROOT / "img" / "share"
MANIFEST = OUT / "manifest.json"
W, H, PAD = 1200, 675, 24
RATIO = (1.25, 2.6)
MIN_FONT = 12.0
MIN_WIDTH = 600                       # 図の svg の幅（viewBox）がこれより小さい物は、図の中の部品
VIEW = 1280                           # 撮る時の画面の幅（図の広い画面の版が出る幅）
CMD = "~/.openclaw/workspace/.venv-forms/bin/python scripts/share_images.py --apply"

# 組み立ての道具が毎月、頁を丸ごと書き直し、図の数も月ごとに替わる頁（売上ラボの8頁）。図の絵は作らず、数の無い1枚（scripts/ogp_cards.py の ogp-lab）を使う
AUTO = re.compile(r"^column-bess-earnings(-|$)")
# 目で見て決めた頁: 何番目の図を使うか（1から）。縦横比と字の大きさの決まりは見ない（2026-12-30 に全部の絵を見て決めた）
PICK = {
    # 既定の図に、ほかの会社の名前が写る
    "column-aggregators-overseas": 2, "column-cubicle-transformer-sst": 1, "column-cubicle-transformer-supply": 2,
    "column-cubicle-transformer-transformer": 3, "column-jcstar-2027": 2,
    # 既定の図に、案件の値段の相場か、当社が計算した売上の額が写る
    "column-project-price": 3, "column-trading": 1, "column-options": 2, "column-om-downtime": 4, "column-revenue": 2, "column-regional-revenue": 2,
    # 既定の図が、個別の蓄電所の一覧／番号の多い案内の図
    "column-land-size": 2, "column-tax": 2,
    # 縦横比か字の大きさが決まりから少しだけ外れるが、1200×675 で読める
    "column-aggregators-self": 1, "column-balancing-stats-abroad": 2, "column-cubicle-transformer-standards": 1, "column-development": 2,
    "column-foreign-investor-fefta": 1, "column-somosomo-4": 1, "column-somosomo-10": 1, "column-somosomo-12": 2, "column-somosomo-14": 1,
    "column-somosomo-17": 1,
}
# 合う図が無いと目で見て決めた頁: 共通の1枚のまま（訳）
SKIP = {
    "column-financing-cases": "どの図にも個別の蓄電所の名前と借りた額",
    "column-long-term-contract-japan": "どの図にもほかの会社の名前",
    "column-cashflow": "どの図も利回りか手元に残る額",
    "column-buyer-structures-track": "どの図も当社が計算した売上の額",
    "column-bess-insurance-bi": "どの図も当社が計算した売上の額",
    "column-project-price-area": "どの図にも案件の値段の相場",
}

# 図の下のはしが、図の枠（viewBox）の外へ出ている頁: 撮る時だけ、枠を下へこの分だけ広げる
GROW = {"column-regional-revenue": 10}

FIG = re.compile(r"<figure\b.*?</figure>", re.S)
SVG = re.compile(r"<svg\b.*?</svg>", re.S)
VIEWBOX = re.compile(r'<svg\b[^>]*\bviewBox="[\d.-]+[ ,]+[\d.-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"')
FONT = re.compile(r'<(?:text|tspan)\b[^>]*\bfont-size="([\d.]+)"')
OG = re.compile(r'(<meta property="og:image" content=")([^"]*)(">)')
OG_SIZE = re.compile(r'\n<meta property="og:image:(?:width|height)" content="[^"]*">')
TW = re.compile(r'(<meta name="twitter:image" content=")([^"]*)(">)')
LD = re.compile(r'("image":\s*\{\s*"@type":\s*"ImageObject",\s*"url":\s*")([^"]*)(",\s*"width":\s*)(\d+)(,\s*"height":\s*)(\d+)')


def pages() -> list:
    """索引に載せる日本語のコラムの名前。"""
    out = []
    for p in sorted(ROOT.glob("column-*.html")):
        head = p.read_text(encoding="utf-8").split("</head>", 1)[0]
        if re.search(r'<meta name="robots" content="[^"]*noindex', head) or 'http-equiv="refresh"' in head:
            continue
        out.append(p.stem)
    return out


def figures(src: str) -> list:
    """頁の図（広い画面の版の svg）を上から。number＝頁の中で何番目の <figure> か（1から）。"""
    out = []
    for n, f in enumerate(FIG.findall(src), 1):
        m = SVG.search(f)
        v = VIEWBOX.search(m.group(0)) if m else None
        if not v:
            continue
        w, h = float(v.group(1)), float(v.group(2))
        if w < MIN_WIDTH:              # HTML で組んだ図の中の小さい絵は、図そのものではない
            continue
        fonts = [float(x) for x in FONT.findall(m.group(0))]
        scale = min((W - 2 * PAD) / w, (H - 2 * PAD) / h)
        out.append({"number": n, "ratio": w / h, "font": min(fonts) * scale if fonts else 99.0, "svg": m.group(0),
                    "sig": hashlib.sha256(m.group(0).encode("utf-8")).hexdigest()[:16]})
    return out


def choose(name: str, src: str):
    """その頁の絵にする図。無ければ None（共通の1枚のまま）。"""
    if AUTO.match(name) or name in SKIP:
        return None
    figs = figures(src)
    if name in PICK:
        hit = [f for f in figs if f["number"] == PICK[name]]   # number は <figure> の順（HTML で組んだ図も数える）
        if not hit:
            raise SystemExit("NG %s に %d 番目の図が無い。頁の作りが変わったので、scripts/share_images.py の PICK を直す" % (name, PICK[name]))
        return hit[0]
    for f in figs:
        if RATIO[0] <= f["ratio"] <= RATIO[1] and f["font"] >= MIN_FONT:
            return f
    return None


def jpeg_size(b: bytes):
    """JPEG の幅と高さ（読めなければ None）。"""
    if b[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(b) and b[i] == 0xFF:
        n = struct.unpack(">H", b[i + 2:i + 4])[0]
        if 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 + n
    return None


def image_url(name: str) -> str:
    v = hashlib.sha256((OUT / (name + ".jpg")).read_bytes()).hexdigest()[:8]
    return "%s/img/share/%s.jpg?v=%s" % (BASE, name, v)


def set_head(name: str, src: str, url: str, w: int, h: int, size_lines: bool) -> str:
    """頁の3か所を url に合わせる。3か所がそろっていない頁は、書かずに止まる。"""
    for what, rx in (("og:image", OG), ("twitter:image", TW), ("構造化データの image", LD)):
        if len(rx.findall(src)) != 1:
            raise SystemExit("NG %s.html の %s が1つでない（%d）。先に頁の head を直す" % (name, what, len(rx.findall(src))))
    lines = ('\n<meta property="og:image:width" content="%d">\n<meta property="og:image:height" content="%d">' % (w, h)) if size_lines else ""
    out = OG_SIZE.sub("", src)
    out = OG.sub(lambda m: m.group(1) + url + m.group(3) + lines, out)
    out = TW.sub(lambda m: m.group(1) + url + m.group(3), out)
    return LD.sub(lambda m: m.group(1) + url + m.group(3) + str(w) + m.group(5) + str(h), out)


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}


# 選んだ図の svg を頁の中で見つけて印を付ける（viewBox と読み上げの字が同じで、画面に出ている物）
MARK_JS = r"""
([vb, label, grow]) => {
  const v = [...document.querySelectorAll('figure svg')].find(s => s.getAttribute('viewBox') === vb
    && (s.getAttribute('aria-label') || '') === label && s.getBoundingClientRect().width >= 300);
  if (!v) return false;
  v.setAttribute('data-kn-pick', '1');
  if (grow) { const b = v.viewBox.baseVal; v.setAttribute('viewBox', [b.x, b.y, b.width, b.height + grow].join(' ')); }
  for (const k of ['border', 'padding', 'margin', 'border-radius', 'box-shadow']) v.style.setProperty(k, k === 'box-shadow' ? 'none' : '0', 'important');   // 頁の札の枠は写さない
  return true;
}
"""

FIT_HTML = """<!doctype html><html><body><canvas id="c" width="%d" height="%d"></canvas><script>
window.fit = async (src, pad) => {
  const im = new Image(); im.src = src; await im.decode();
  const c = document.getElementById('c'), x = c.getContext('2d');
  x.fillStyle = '#ffffff'; x.fillRect(0, 0, c.width, c.height);
  x.imageSmoothingQuality = 'high';
  const e = 3, iw = im.width - 2 * e, ih = im.height - 2 * e;   // 撮った絵のふちの細い線（端数の画素）は写さない
  const s = Math.min((c.width - 2 * pad) / iw, (c.height - 2 * pad) / ih), w = iw * s, h = ih * s;
  x.drawImage(im, e, e, iw, ih, (c.width - w) / 2, (c.height - h) / 2, w, h);
  return c.toDataURL('image/jpeg', 0.88);
};
</script></body></html>""" % (W, H)


def shoot(jobs: list) -> None:
    """jobs＝[(頁の名前, 図)]。手元の作業木を自分で起こした http.server で開いて撮る（本番の頁は読まない）。"""
    import http.server
    from functools import partial
    from html import unescape
    from playwright.sync_api import sync_playwright
    from kn_thumbs import CHROME, UNSTICK_JS, free_port

    port = free_port()
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    http.server.SimpleHTTPRequestHandler.log_message = lambda *x, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=CHROME, headless=True)
            pg = b.new_page(viewport={"width": VIEW, "height": 1400}, device_scale_factor=2)
            fit = b.new_page()
            fit.set_content(FIT_HTML)
            for name, f in jobs:
                tag = re.match(r"<svg\b[^>]*>", f["svg"]).group(0)
                vb = re.search(r'\bviewBox="([^"]*)"', tag).group(1)
                label = re.search(r'\baria-label="([^"]*)"', tag)
                pg.goto("http://127.0.0.1:%d/%s.html" % (port, name), wait_until="load")
                pg.evaluate("document.fonts.ready.then(() => 1)")
                pg.wait_for_timeout(300)
                if not pg.evaluate(MARK_JS, [vb, unescape(label.group(1)) if label else "", GROW.get(name, 0)]):
                    raise SystemExit("NG %s の %d 番目の図が、幅 %dpx の画面に出ていない" % (name, f["number"], VIEW))
                pg.evaluate(UNSTICK_JS)
                el = pg.query_selector('[data-kn-pick="1"]')
                el.scroll_into_view_if_needed()
                pg.wait_for_timeout(150)
                png = base64.b64encode(el.screenshot()).decode()
                url = fit.evaluate("([s, p]) => window.fit(s, p)", ["data:image/png;base64," + png, PAD])
                dst = OUT / (name + ".jpg")
                dst.write_bytes(base64.b64decode(url.split(",", 1)[1]))
                print("作った img/share/%s.jpg（図%d・%dKB）" % (name, f["number"], dst.stat().st_size // 1024), flush=True)
            b.close()
    finally:
        srv.shutdown()


def apply(only: set, force: bool) -> int:
    man = load_manifest()
    names = [n for n in pages() if not only or n in only]
    if only - set(names):
        raise SystemExit("NG 対象に無い頁: %s" % " ".join(sorted(only - set(names))))
    src = {n: (ROOT / (n + ".html")).read_text(encoding="utf-8") for n in names}
    pick = {n: choose(n, src[n]) for n in names}
    jobs = [(n, f) for n, f in pick.items() if f and (force or man.get(n) != f["sig"] or not (OUT / (n + ".jpg")).exists())]
    if jobs:
        shoot(jobs)
    changed = 0
    for n in names:
        if pick[n]:
            man[n] = pick[n]["sig"]
            new = set_head(n, src[n], image_url(n), W, H, True)
        else:
            man.pop(n, None)
            new = src[n] if not (OG.search(src[n]) and "/img/share/" in OG.search(src[n]).group(2)) else set_head(n, src[n], COMMON, 1200, 630, False)
        if new != src[n]:
            (ROOT / (n + ".html")).write_text(new, encoding="utf-8")
            changed += 1
    if not only:                       # 無くなった頁・対象から外した頁の絵を片づける
        for n in [k for k in man if k not in pick]:
            man.pop(n)
        for f in OUT.glob("*.jpg"):
            if f.stem not in man:
                f.unlink()
                print("消した img/share/%s" % f.name)
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(sorted(man.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("作った %d・頁を書き換えた %d・頁の絵 %d・共通の1枚のまま %d" % (
        len(jobs), changed, sum(1 for f in pick.values() if f), sum(1 for f in pick.values() if not f)))
    return 0


def check() -> int:
    man, bad, todo, seen = load_manifest(), [], [], set()
    for n in pages():
        src = (ROOT / (n + ".html")).read_text(encoding="utf-8")
        f = choose(n, src)
        og, tw, ld = OG.findall(src), TW.findall(src), LD.findall(src)
        url = og[0][1] if og else ""
        if n not in man:
            if "/img/share/" in url:
                bad.append("%s: 頁は自分の絵を指しているのに、控え（img/share/manifest.json）に無い" % n)
            elif f:
                todo.append(n)
            continue
        seen.add(n)
        jpg = OUT / (n + ".jpg")
        if not jpg.is_file():
            bad.append("%s: 絵のファイル img/share/%s.jpg が無い" % (n, n))
            continue
        size = jpeg_size(jpg.read_bytes())
        if size != (W, H):
            bad.append("%s: 絵の大きさが %d×%d でない（%s）" % (n, W, H, size))
        if not f or f["sig"] != man[n]:
            bad.append("%s: 頁の図が変わったのに、絵が前の図のまま" % n)
        want = image_url(n)
        if [x[1] for x in og] != [want] or [x[1] for x in tw] != [want] or [(x[1], x[3], x[5]) for x in ld] != [(want, str(W), str(H))]:
            bad.append("%s: og:image・twitter:image・構造化データの image の3か所が、この頁の絵 %s を指していない" % (n, want[len(BASE):]))
        sizes = re.findall(r'<meta property="og:image:(width|height)" content="(\d+)">', src)
        if sizes != [("width", str(W)), ("height", str(H))]:
            bad.append("%s: og:image:width・height が %d・%d でない" % (n, W, H))
    for n in sorted(set(man) - seen):
        bad.append("%s: 頁が無い（または noindex）のに、絵が残っている" % n)
    for f in sorted(OUT.glob("*.jpg")):
        if f.stem not in man:
            bad.append("%s: 控えに無い絵 img/share/%s が残っている" % (f.stem, f.name))
    if todo:                           # 新しい頁は共通の1枚でも誤りではないので、知らせるだけ
        print("知らせ: 頁の絵がまだ無い %d 頁（共通の1枚のまま）: %s" % (len(todo), " ".join(todo)))
    if bad:
        print("\n".join("NG " + b for b in bad))
        print("直し方（Mac で・Chrome で撮る）: %s\n終わったら、変わった頁と img/share/ を一緒にコミットする" % CMD)
        return 1
    print("ok: 渡した時の絵（%d 頁）" % len(man))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--apply", action="store_true")
    g.add_argument("--check", action="store_true")
    g.add_argument("--list", action="store_true")
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.check:
        return check()
    if a.list:
        for n in pages():
            f = choose(n, (ROOT / (n + ".html")).read_text(encoding="utf-8"))
            print(n, "図%d %.2f %.1fpx" % (f["number"], f["ratio"], f["font"]) if f else "-")
        return 0
    return apply(set(a.only), a.force)


if __name__ == "__main__":
    sys.exit(main())
