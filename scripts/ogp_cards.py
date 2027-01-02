#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""市場ノート・市場データ・売上ラボの頁を渡した時の絵（og:image・twitter:image・構造化データの image）を描き、頁が正しい絵を指すかを見る（2026-12-30）。

    ~/.openclaw/workspace/.venv-forms/bin/python scripts/ogp_cards.py --apply             # 8枚を描いて img/ に置き、頁の絵の行も合わせる
    ~/.openclaw/workspace/.venv-forms/bin/python scripts/ogp_cards.py --apply --only ogp-lab-en   # 1枚だけ描き直す
    python3 scripts/ogp_cards.py --pages   # 頁の絵の行だけ合わせる（ブラウザもネットも使わない）
    python3 scripts/ogp_cards.py --check   # 絵が8枚在って 1200×630 で、頁がその絵を指すか（ブラウザもネットも使わない・合わなければ 1）

- なぜ: どの頁も共通の1枚（/img/ogp-m.png＝案件を売りたい方にも買いたい方にも）を指していて、市場の見通しや売上の試算を渡しても、売り買いの宣伝の絵が出ていた。
- どの頁がどの絵か: CARDS の pages。頁を作る道具（build_market_data.head を通る市場ノート・市場データ）は image(住所) を呼ぶ＝ここの表だけが元。
  売上ラボの頁は毎月の組み立ての道具（このリポジトリの外）が書くので、絵の名前を替える時は、そちらの表も替える。
- 絵に書かない物: 値段・売上・件数・日付・順位の数（頁は毎日変わるので古くなる）。地図の9つのエリアは全部同じ色（色を分けると、値の高い低いに見える）。目盛りのある軸。
- 絵の部品: 地図の形は scripts/data/sim_map.json（頁の図と同じ形）、蓄電池・変圧器・電柱は scripts/data/knowledge_toc_art.svg（ナレッジの目次の絵）から取る。
- /img/ は1年の控えが効く（vercel.json）。中身の違う絵に替える時は、名前も替える（上書きだと、前に見た人に古い絵が出続ける）。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import argparse
import base64
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

BASE = "https://www.scix.co.jp"
W, H, MAX_KB = 1200, 630, 200
COMMON = "/img/ogp-m.png"             # ほかの頁の共通の1枚（日本語）
LAB = ("", "-actuals", "-areas", "-build", "-day", "-markets", "-skill", "-sources")
CMD = "~/.openclaw/workspace/.venv-forms/bin/python scripts/ogp_cards.py --apply"

# 絵の名前: 言葉・右の絵・見出し（1行ずつ。[o:…]＝橙・[b:…]＝青）・字の大きさ・小さい1行・左下の札・会社の行・使う頁
CARDS = {
    "ogp-note": dict(
        lang="ja", art="note", size=80, head=["蓄電所の市場、", "値段の動きと、", "[b:あすの見通し]。"],
        sub="無料・登録なしで見られます", tag="市場ノート｜毎朝更新", org="サイエンスエックス株式会社　scix.co.jp",
        pages=["/research", "/research/flash", "/research/data", "/research/area/tokyo", "/research/area/kyushu", "/research/embed"]),
    "ogp-note-en": dict(
        lang="en", art="note", size=64, head=["Japan’s battery", "storage market:", "[b:tomorrow’s outlook]"],
        sub="Prices by area. Free, no sign-up.", tag="Market Notes | Updated daily", org="Science X Inc.　scix.co.jp/en",
        pages=["/en/research", "/en/research/flash", "/en/research/data", "/en/research/embed"]),
    "ogp-data": dict(
        lang="ja", art="data", size=84, head=["蓄電所の", "[o:売り案件]、", "いまの数字。"],
        sub="無料・登録なしで見られます", tag="市場データ｜毎朝更新", org="サイエンスエックス株式会社　scix.co.jp", pages=["/market-data"]),
    "ogp-data-en": dict(
        lang="en", art="data", size=70, head=["Battery projects", "[o:for sale] in Japan,", "by the numbers"],
        sub="By area, size and voltage. Free, no sign-up.", tag="Market Data | Updated daily", org="Science X Inc.　scix.co.jp/en", pages=["/en/market-data"]),
    "ogp-data-zh": dict(
        lang="zh", art="data", size=84, head=["日本储能", "[o:在售项目]", "最新数据"],
        sub="免费查看，无需注册", tag="市场数据｜每天更新", org="ScienceX　scix.co.jp/zh", pages=["/zh-market-data"]),
    "ogp-lab": dict(
        lang="ja", art="lab", size=68, head=["2MWの蓄電所は、", "[o:どこで]、", "[b:いくら]稼げるか。"],
        sub="無料・登録なしで見られます", tag="売上ラボ", org="サイエンスエックス株式会社　scix.co.jp", pages=["/column-bess-earnings" + s for s in LAB]),
    "ogp-lab-en": dict(
        lang="en", art="lab", size=76, head=["How much can", "[b:a 2MW battery]", "earn in Japan?"],
        sub="By area, hour and market. Free, no sign-up.", tag="Revenue Lab", org="Science X Inc.　scix.co.jp/en", pages=["/en/column-bess-earnings" + s for s in LAB]),
    "ogp-lab-zh": dict(
        lang="zh", art="lab", size=76, head=["2MW储能电站，", "[o:在日本各地]", "[b:能赚多少]？"],
        sub="免费查看，无需注册", tag="收益实验室", org="ScienceX　scix.co.jp/zh", pages=["/zh-column-bess-earnings" + s for s in LAB]),
}
BY_PAGE = {p: n for n, c in CARDS.items() for p in c["pages"]}


def image(path: str) -> str:
    """その住所の頁を渡した時の絵（/img/…）。表に無い頁は、日本語の共通の1枚（英語・中国語の頁は、頭を作る側がその言葉の1枚に替える）。"""
    return "/img/%s.png" % BY_PAGE[path] if path in BY_PAGE else COMMON


# ---------------------------------------------------------------- 頁
OG = re.compile(r'(<meta property="og:image" content=")([^"]*)(">)')
TW = re.compile(r'(<meta name="twitter:image" content=")([^"]*)(">)')
LD = re.compile(r'("image":\s*\{\s*"@type":\s*"ImageObject",\s*"url":\s*")([^"]*)(")')      # 構造化データの image（在る頁だけ）


def page_file(path: str) -> Path:
    p = ROOT / (path.lstrip("/") + ".html")
    return p if p.is_file() else ROOT / path.lstrip("/") / "index.html"


def set_page(src: str, url: str) -> str:
    for rx in (OG, TW, LD):
        src = rx.sub(lambda m: m.group(1) + url + m.group(3), src)
    return src


def left_out() -> list:
    """増える事のある頁（エリアの頁・売上ラボの頁）のうち、表に無い物。"""
    got = ["/" + str(p.parent.relative_to(ROOT)) for p in ROOT.glob("research/area/*/index.html")]
    got += ["/" + str(p.relative_to(ROOT))[:-5] for g in ("", "en/", "zh-") for p in ROOT.glob(g + "column-bess-earnings*.html")]
    return sorted(p for p in got if p not in BY_PAGE)


def align() -> int:
    """頁の絵の行を表に合わせる（ほかの字は変えない）。"""
    n = 0
    for path in BY_PAGE:
        f = page_file(path)
        if not f.is_file():
            print("飛ばした %s（頁が無い。CARDS の pages を直す）" % path)
            continue
        src = f.read_text(encoding="utf-8")
        new = set_page(src, BASE + image(path))
        if new != src:
            f.write_text(new, encoding="utf-8")
            n += 1
    print("頁の絵の行を合わせた %d 頁（表の頁 %d）" % (n, len(BY_PAGE)))
    return 0


def png_size(b: bytes):
    return struct.unpack(">II", b[16:24]) if b[:8] == b"\x89PNG\r\n\x1a\n" else None


def check() -> int:
    bad = []
    for n in CARDS:
        f = ROOT / "img" / (n + ".png")
        if not f.is_file():
            bad.append("img/%s.png が無い" % n)
            continue
        b = f.read_bytes()
        if png_size(b) != (W, H):
            bad.append("img/%s.png の大きさが %d×%d でない（%s）" % (n, W, H, png_size(b)))
        if len(b) > MAX_KB * 1024:
            bad.append("img/%s.png が %dKB を超えている（%dKB）" % (n, MAX_KB, len(b) // 1024))
    for path in BY_PAGE:
        f = page_file(path)
        if not f.is_file():
            bad.append("%s: 頁が無い（scripts/ogp_cards.py の CARDS の pages を直す）" % path)
            continue
        src, want = f.read_text(encoding="utf-8"), BASE + image(path)
        got = [("og:image", [m[1] for m in OG.findall(src)]), ("twitter:image", [m[1] for m in TW.findall(src)])]
        if LD.search(src):
            got.append(("構造化データの image", sorted({m[1] for m in LD.findall(src)})))
        off = ["%s＝%s" % (what, " ".join(u.replace(BASE, "") for u in urls) or "行が無い") for what, urls in got if urls != [want]]
        if off:
            bad.append("%s: %s を指していない（%s）" % (path, image(path), "・".join(off)))
    if left_out():                         # 新しい頁は共通の1枚でも誤りではないので、知らせるだけ
        print("知らせ: 絵の表に無い頁（scripts/ogp_cards.py の CARDS の pages に足す）: %s" % " ".join(left_out()))
    if bad:
        print("\n".join("NG " + b for b in bad))
        print("直し方: 頁の行だけなら python3 scripts/ogp_cards.py --pages／絵が無い・大きさが違う時は、Mac で %s" % CMD)
        return 1
    print("ok: 市場ノート・市場データ・売上ラボの、渡した時の絵（%d 枚・%d 頁）" % (len(CARDS), len(BY_PAGE)))
    return 0


# ---------------------------------------------------------------- 絵（描く時だけ使う）
# 字の形は頁と同じ: 英数字は Inter Tight（Google から）・日本語と中国語は端末の物（Mac のヒラギノと PingFang）
FONTS = "https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600..800&display=block"
FACE = {"ja": "'Inter Tight','Hiragino Sans'", "en": "'Inter Tight'", "zh": "'Inter Tight','PingFang SC'"}
AW, AH = 470, 420                     # 右の絵の枠の大きさ
SVGNS = "http://www.w3.org/2000/svg"
# ナレッジの目次の絵の部品（<symbol> の名前と、その中で何番目か）。どれも足もとが y=0
PARTS = {"battery": ("kts-capacity", 1, 1), "pcs": ("kts-earn", 1, 4, 4), "transformer": ("kts-grid", 1), "pole": ("kts-grid", 2)}
BOLT = "M7 -17 L-9 3 H-1 L-6 17 L10 -5 H2 Z"


def sprite():
    """部品の絵の字と、色の決まり（defs）。"""
    import xml.etree.ElementTree as ET
    ET.register_namespace("", SVGNS)
    root = ET.fromstring((ROOT / "scripts/data/knowledge_toc_art.svg").read_text(encoding="utf-8"))
    sym = {s.get("id"): s for s in root.iter("{%s}symbol" % SVGNS)}
    out = {}
    for name, (sid, *idx) in PARTS.items():
        e = sym[sid]
        for i in idx:
            e = e[i]
        out[name] = "".join(ET.tostring(c, encoding="unicode") for c in e)
    return out, "".join(ET.tostring(c, encoding="unicode") for c in root.find("{%s}defs" % SVGNS))


def at(x, y, s, body):
    return '<g transform="translate(%s %s) scale(%s)">%s</g>' % (x, y, s, body)


def cloud(x, y, s):
    return at(x, y, s, '<path d="M-34 14 a13 13 0 0 1 2 -26 a20 20 0 0 1 38 -5 a16 16 0 0 1 26 13 a9.5 9.5 0 0 1 -1 18 Z" fill="#fff"/>')


def sun(x, y, r):
    rays = "".join('<path d="M0 %.1f V%.1f" transform="rotate(%d)"/>' % (-r * 1.28, -r * 1.62, a) for a in range(0, 360, 45))
    return at(x, y, 1, '<g stroke="#F9B529" stroke-width="%.1f" stroke-linecap="round">%s</g><circle r="%s" fill="#FFC845"/>' % (r * .15, rays, r))


def bolt(x, y, r):
    return at(x, y, 1, '<circle r="%s" fill="#1F2A48"/><path d="%s" fill="#FFC845" transform="scale(%.3f)"/>' % (r, BOLT, r / 27.0))


def polygons():
    polys = json.loads((ROOT / "scripts/data/sim_map.json").read_text(encoding="utf-8"))
    return "".join('<polygon points="%s"/>' % p for area in polys for p in area)


def japan(x, y, s):
    """9つのエリアの地図（全部同じ色・白い線で分ける）。"""
    pts = polygons()
    return at(x, y, s, '<g transform="translate(2 3)" fill="#1F2A48" opacity=".15">%s</g><g fill="#1FAE7A" stroke="#fff" stroke-width="1.1" stroke-linejoin="round">%s</g>' % (pts, pts))


def board(x, y, w, h, line, ahead=(), legs=28, feet=(.18, .82), extra=""):
    """市場の画面（紺の板に、折れ線。ahead＝これから先の点線・extra＝板の上に置く絵）。目盛りと字は描かない。"""
    d, o = 9, []
    pts = lambda ps: " ".join("%.1f,%.1f" % (x + px * w, y + py * h) for px, py in ps)  # noqa: E731
    if legs < 40:
        o.append('<ellipse cx="%s" cy="%s" rx="%s" ry="6" fill="#1F2A48" opacity=".14"/>' % (x + w / 2, y + h + legs - 1, w * .52))
    o += ['<rect x="%.1f" y="%s" width="9" height="%s" rx="2" fill="#6E7785"/>' % (x + k * w - 4, y + h - 2, legs) for k in feet]
    o.append('<path d="M%s %s l%s %s h%s l%s %s Z" fill="#33415F"/>' % (x, y, d, -d, w, -d, d))
    o.append('<path d="M%s %s l%s %s v%s l%s %s Z" fill="#131C33"/>' % (x + w, y, d, -d, h, -d, d))
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="3" fill="#1F2A48"/>%s' % (x, y, w, h, extra))
    o.append('<polyline points="%s" fill="none" stroke="#7DD3A8" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>' % pts(line))
    if ahead:
        o.append('<polyline points="%s" fill="none" stroke="#FFC845" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="1 10"/>' % pts([line[-1]] + list(ahead)))
        o.append('<circle cx="%.1f" cy="%.1f" r="8" fill="#FFC845" stroke="#fff" stroke-width="3"/>' % (x + ahead[-1][0] * w, y + ahead[-1][1] * h))
    return "".join(o)


def sky(top="#D6E8FF", low="#F4F9FF"):
    return '<linearGradient id="oc-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient><rect width="%d" height="%d" fill="url(#oc-sky)"/>' % (top, low, AW, AH)


def cell(x, y, s):
    """地図に立てる小さな蓄電池（遠目でも地図の欠けに見えないよう、紺のふちと橙の屋根）。足もとの真ん中が x, y。"""
    return at(x, y, s, '<ellipse cx="4" cy="1" rx="34" ry="5" fill="#0B1530" opacity=".22"/><g stroke="#1F2A48" stroke-width="2.6" stroke-linejoin="round"><path d="M-26 -32 l11 -9 h52 l-11 9 Z" fill="#F2811D"/>'
              '<path d="M26 -32 l11 -9 v31 l-11 10 Z" fill="#C9D6EA"/><rect x="-26" y="-32" width="52" height="32" fill="#fff"/><rect x="-13" y="-23" width="23" height="14" rx="3" fill="none"/></g>'
              '<path d="M13.4 -19 v6" stroke="#1F2A48" stroke-width="3" stroke-linecap="round"/><path d="M-9 -19.6 v7.2 M-4 -19.6 v7.2 M1 -19.6 v7.2" stroke="#1FAE7A" stroke-width="3.4"/>')


def paper(x, y):
    """集計の紙（円と横の棒の印だけ。数と字は描かない）。"""
    ring = "".join('<circle r="19" fill="none" stroke="%s" stroke-width="13" stroke-dasharray="%.2f 200" transform="rotate(%d)"/>' % (c, 19 * 6.2832 * n / 360, a)
                   for c, a, n in (("#2563EB", -90, 170), ("#F2811D", 80, 110), ("#8FB4F7", 190, 80)))
    rows = "".join('<rect x="0" y="%d" width="%d" height="9" rx="4.5" fill="%s"/>' % (i * 19, n, c) for i, (n, c) in enumerate(((50, "#1F2A48"), (36, "#8A94A6"), (44, "#8A94A6"))))
    return at(x, y, 1, '<rect x="3" y="5" width="152" height="96" rx="13" fill="#1F2A48" opacity=".13"/><rect width="152" height="96" rx="13" fill="#fff"/>'
              + at(42, 48, 1, ring) + at(84, 25, 1, rows))


def art_note(p):
    return (sky() + cloud(200, 58, 1.0) + cloud(66, 214, .78) + sun(84, 86, 32) + japan(6, 0, 1.44)
            + bolt(168, 158, 27) + board(290, 307, 156, 78, [(.07, .72), (.2, .5), (.31, .66), (.45, .28), (.57, .48)], [(.72, .22), (.88, .4)]))


def art_data(p):
    spots = [(332, 82), (294, 178), (262, 268), (176, 310), (70, 366)]
    return (sky() + cloud(200, 58, 1.0) + cloud(66, 206, .78) + sun(84, 86, 32) + japan(6, 0, 1.44)
            + "".join(cell(x, y, .9) for x, y in spots) + paper(296, 300))


def art_lab(p):
    o = [sky("#D6E8FF", "#FFF6E6"), cloud(214, 50, .82), sun(60, 62, 25)]
    o.append('<path d="M0 330 Q120 296 250 318 T470 306 V420 H0 Z" fill="#7FD3B0"/>')
    o.append(at(430, 366, 1.3, p["pole"]))
    o.append('<path d="M0 352 Q150 326 300 344 T470 336 V420 H0 Z" fill="#1FAE7A"/>')
    small = '<g fill="#8FB4F7" stroke="#1F2A48" stroke-width="1.4" transform="translate(52 121) scale(.35)">%s</g>' % polygons()
    o.append(board(48, 124, 204, 108, [(.52, .5), (.6, .72), (.68, .68), (.77, .34), (.85, .24), (.94, .5)], legs=70, feet=(.2, .72), extra=small))
    ring = "".join('<circle r="64" fill="none" stroke="%s" stroke-width="9" stroke-linecap="round" stroke-dasharray="%.2f 900" transform="rotate(%d)"/>' % (c, 64 * 6.2832 * 116 / 360, a)
                   for c, a in (("#1FAE7A", -148), ("#F2811D", 32)))
    o.append(at(348, 116, 1, '<circle r="74" fill="#1F2A48" opacity=".12" cx="3" cy="5"/><circle r="74" fill="#fff"/><circle r="64" fill="none" stroke="#DDE3EC" stroke-width="9"/>' + ring
                + "".join('<path d="M0 -51 V-43" stroke="#8A94A6" stroke-width="4.5" stroke-linecap="round" transform="rotate(%d)"/>' % a for a in range(0, 360, 30))
                + '<path d="M0 0 L-22 -20" stroke="#1F2A48" stroke-width="9" stroke-linecap="round"/><path d="M0 0 L25 -30" stroke="#1F2A48" stroke-width="6" stroke-linecap="round"/><circle r="7" fill="#1F2A48"/>'))
    o.append(at(108, 376, 1.45, p["battery"]) + at(264, 376, .95, p["pcs"]) + at(356, 376, .9, p["transformer"]))
    o.append("".join('<path d="M%s 296 Q%s %s %s 218" fill="none" stroke="#5A6472" stroke-width="1.6"/>' % (x, x + 34, 262 + i * 3, 403 + i * 27) for i, x in enumerate((334, 344, 354))))
    return "".join(o)


ART = {"note": art_note, "data": art_data, "lab": art_lab}

CSS = """*{box-sizing:border-box;margin:0;padding:0}
body{width:1200px;height:630px;overflow:hidden;position:relative;color:#0B1530;font-family:%s,sans-serif;-webkit-font-smoothing:antialiased}
#bg{position:absolute;left:0;top:0}
.o{position:absolute;border-radius:50%%;background:rgba(255,255,255,.38)}
.logo{position:absolute;left:64px;top:54px;width:146px;height:64px;border-radius:32px;background:#fff;box-shadow:0 8px 22px rgba(31,42,72,.12);display:flex;align-items:center;justify-content:center}
.logo img{width:102px;height:auto;display:block}
h1{position:absolute;left:64px;top:%dpx;font-size:%dpx;line-height:%s;font-weight:800;letter-spacing:%s;-webkit-text-stroke:%s currentColor}
h1 span{display:table;white-space:nowrap}
.k-o{color:#C2560A;font-style:normal}.k-b{color:#1D4ED8;font-style:normal}
.sub{position:absolute;left:66px;top:458px;font-size:23px;line-height:1.3;font-weight:700;color:#3A4563;white-space:nowrap}
.tag{position:absolute;left:64px;top:504px;height:70px;border-radius:35px;padding:0 32px 0 13px;background:linear-gradient(90deg,#F97316,#F59E0B);box-shadow:0 10px 24px rgba(242,129,29,.32);display:flex;align-items:center;gap:14px;color:#fff;font-size:28px;white-space:nowrap}
.tag b{font-weight:800}
.org{position:absolute;left:66px;top:580px;font-size:18px;line-height:1.35;font-weight:700;color:#1F2A48;white-space:nowrap}
.art{position:absolute;left:682px;top:104px;width:470px;height:420px;border-radius:28px;overflow:hidden;box-shadow:0 22px 44px rgba(31,42,72,.16)}
.art svg{display:block}"""
# 地の色は、CSS のぼかしで塗ると細かい粒が乗って PNG が倍近く重くなるので、1点ずつ塗る（斜め120度・青→桃→黄）
BG_JS = """{const c=document.getElementById('bg'),x=c.getContext('2d'),W=c.width,H=c.height,im=x.createImageData(W,H),d=im.data,S=[[199,219,255],[255,224,238],[255,232,174]],
sx=Math.sin(2*Math.PI/3),sy=.5,L=W*sx+H*sy;
for(let y=0,i=0;y<H;y++)for(let q=0;q<W;q++,i+=4){const t=2*Math.min(1,Math.max(0,((q+.5-W/2)*sx+(y+.5-H/2)*sy)/L+.5)),k=t<1?0:1;
for(let j=0;j<3;j++)d[i+j]=Math.round(S[k][j]+(S[k+1][j]-S[k][j])*(t-k));d[i+3]=255}x.putImageData(im,0,0)}"""
ICON = ('<svg width="44" height="44" viewBox="0 0 44 44"><rect width="44" height="44" rx="11" fill="#1E3A8A"/><rect x="9" y="13" width="23" height="18" rx="4.5" fill="none" stroke="#fff" stroke-width="3"/>'
        '<path d="M34.5 19 v6" stroke="#fff" stroke-width="3.4" stroke-linecap="round"/><path d="M13 22.5 h3.4 l2.2 -4 l3.4 7.4 l2.2 -3.4 h3.6" fill="none" stroke="#FFC845" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/></svg>')


def html(name: str) -> str:
    c = CARDS[name]
    p, defs = sprite()
    logo = base64.b64encode((ROOT / "img/logo-navy.png").read_bytes()).decode()
    cjk = c["lang"] != "en"
    lh = 1.2 if cjk else 1.08
    top = 142 + (300 - len(c["head"]) * c["size"] * lh) / 2          # 見出しは、札と小さい1行の間の真ん中
    head = "".join("<span>%s</span>" % re.sub(r"\[([ob]):([^\]]*)\]", r'<i class="k-\1">\2</i>', t) for t in c["head"])
    css = CSS % (FACE[c["lang"]], top, c["size"], lh, "0" if cjk else "-.025em", "2px" if c["lang"] == "zh" else "0")   # PingFang は太い字が無いので、ふちで太らせる
    return ('<!doctype html><html lang="%s"><head><meta charset="utf-8"><link rel="stylesheet" href="%s"><style>%s</style></head><body><canvas id="bg" width="%d" height="%d"></canvas><script>%s</script>'
            '<div class="o" style="left:520px;top:-110px;width:260px;height:260px"></div><div class="o" style="left:-90px;top:390px;width:380px;height:380px"></div>'
            '<div class="logo"><img src="data:image/png;base64,%s" alt=""></div><h1>%s</h1><p class="sub">%s</p><div class="tag">%s<b>%s</b></div><p class="org">%s</p>'
            '<div class="art"><svg width="%d" height="%d" viewBox="0 0 %d %d"><defs>%s</defs>%s</svg></div></body></html>'
            % (c["lang"], FONTS, css, W, H, BG_JS, logo, head, c["sub"], ICON, c["tag"], c["org"], AW, AH, AW, AH, defs, ART[c["art"]](p)))


# 使う字の形が全部在るかを返す（無いと、別の形の字で写る）。端末の字体は、無い時の字（monospace）と英字の幅が違うかで見る
FONT_JS = """async f => { const got = await Promise.all([700, 800].map(w => document.fonts.load(w + " 20px 'Inter Tight'", 'MWij'))); await document.fonts.ready;
  const x = document.createElement('canvas').getContext('2d'), wide = q => { x.font = '800 60px ' + q; return x.measureText('MWij').width; };
  return got.every(a => a.length > 0) && f.split(',').every(q => wide(q + ',monospace') !== wide('monospace')); }"""


def shoot(names: list) -> None:
    from playwright.sync_api import sync_playwright
    from kn_thumbs import CHROME

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True)
        pg, errs = b.new_page(viewport={"width": W, "height": H}), []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for n in names:
            face = FACE[CARDS[n]["lang"]]
            pg.set_content(html(n), wait_until="load")
            if not pg.evaluate(FONT_JS, face):
                raise SystemExit("NG %s: 字の形（%s）が読めていない。ネットにつないで、もう一度流す" % (n, face))
            pg.wait_for_timeout(200)
            wide = pg.evaluate("Math.max(...[...document.querySelectorAll('h1 span,.sub,.tag,.org')].map(e => e.getBoundingClientRect().right))")
            if wide > 668:
                raise SystemExit("NG %s: 左の字が、右の絵の枠にかかる（右の端 %d px・668 まで）" % (n, wide))
            if errs:                       # 地の色が塗れていない（白い地の絵になる）
                raise SystemExit("NG %s: 絵の頁の中で誤り: %s" % (n, errs[0]))
            dst = ROOT / "img" / (n + ".png")
            dst.write_bytes(pg.screenshot())
            print("描いた img/%s.png（%dKB・見出しの右の端 %d px）" % (n, dst.stat().st_size // 1024, wide), flush=True)
        b.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--apply", action="store_true")
    g.add_argument("--pages", action="store_true")
    g.add_argument("--check", action="store_true")
    ap.add_argument("--only", action="append", default=[], choices=sorted(CARDS))
    a = ap.parse_args()
    if a.check:
        return check()
    if a.apply:
        shoot([n for n in CARDS if not a.only or n in a.only])
    return align()


if __name__ == "__main__":
    sys.exit(main())
