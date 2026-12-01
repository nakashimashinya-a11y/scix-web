#!/usr/bin/env python3
"""市場ノートの頁に画面が差し込む物（header.js の 7h＝管区の入口の行／market-strip.js の spotMid＝早い位置の2つ目の帯）の目印が、
いまの頁に在るかを見る試験（2026-12-01）。外へは出ない・倉の中のファイルを読むだけ（ブラウザは使わない）。
  python3 scripts/selftest_market_areas.py
頁は別の台本（scripts/build_flash.py が毎朝・scripts/build_reports.py が毎月）が焼き直す。頁の作りが変わって目印が消えると、
差し込みは黙って出なくなる（頁はそのまま）。この試験が落ちたら、header.js の 7h か market-strip.js の spotMid の目印を、新しい作りに合わせる。
見ること:
  ・毎朝の頁（日・英）: #outlook の節の中に #grid（9管区を並べる最初の図）／#outlook .fl-why の ol.fl-wl に li.fl-wr[data-area]（9管区×商品・p.t つき）／#outlook のすぐ後が節
  ・最新の月号（日・英）: 「管区ごとに値段が違った訳」の節（見出しのすぐ後が段・管区ごとの段が9つ、決まった順で、すぐ後が箇条）／「今月、どうなるか」の節／「今月の動き3つ」の節のすぐ後が節
  ・header.js と market-strip.js に、同じ目印と置き場の印（area-row・area-why・strip-mid）が在る／管区の並びが 北海道→九州 の決まった順／行き先の形
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUGS = ["hokkaido", "tohoku", "tokyo", "chubu", "hokuriku", "kansai", "chugoku", "shikoku", "kyushu"]
JA = ["北海道", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州"]
EN = ["Hokkaido", "Tohoku", "Tokyo", "Chubu", "Hokuriku", "Kansai", "Chugoku", "Shikoku", "Kyushu"]
fails = []; passed = 0


def ok(name, cond, extra=""):
    global passed
    if cond:
        passed += 1
    else:
        fails.append(name); print("FAIL", name, extra)


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def sections(html):
    """<section class="md" …> ごとの (id, 中身) の並び。"""
    out = []
    for m in re.finditer(r'<section class="md"([^>]*)>', html):
        end = html.find("</section>", m.end())
        sid = re.search(r'id="([^"]+)"', m.group(1))
        out.append((sid.group(1) if sid else "", html[m.end():end]))
    return out


def text(x):
    return re.sub(r"<[^>]+>", "", x).strip()


# ---- 毎朝の頁 ----
for lang, rel in (("ja", "research/flash/index.html"), ("en", "en/research/flash/index.html")):
    h = read(rel); secs = sections(h); ids = [s[0] for s in secs]; at = "[%s] " % rel
    ok(at + "#outlook の節が在り、すぐ後も節", "outlook" in ids and ids.index("outlook") + 1 < len(ids), str(ids))
    out = dict(secs).get("outlook", "")
    ok(at + "#outlook の中に #grid（9管区を並べる最初の図）", len(re.findall(r'<div class="fl-cmp" id="grid"', out)) == 1)
    ok(at + "#outlook の中に .fl-why の入れ物", bool(re.search(r'<div class="fl-why[ "]', out)))
    lists = re.findall(r'<ol class="fl-wl[^"]*"[^>]*>(.*?)</ol>', out, flags=re.S)
    ok(at + "管区ごとの訳の並び（ol.fl-wl）が在る", len(lists) >= 1, str(len(lists)))
    for i, body in enumerate(lists):
        rows = re.findall(r'<li class="fl-wr" data-area="([a-z]+)"[^>]*>(.*?)</li>', body, flags=re.S)
        ok(at + "並び%d: 9管区が決まった順・どの行にも p.t" % (i + 1), [r[0] for r in rows] == SLUGS and all('<p class="t">' in r[1] for r in rows), str([r[0] for r in rows]))

# ---- 最新の月号 ----
months = sorted(d for d in os.listdir(os.path.join(ROOT, "research")) if re.fullmatch(r"\d{4}-\d{2}", d))
latest = months[-1]
for lang, rel in (("ja", "research/%s/index.html" % latest), ("en", "en/research/%s/index.html" % latest)):
    h = read(rel); secs = sections(h); at = "[%s] " % rel
    titles = [text(re.search(r'<h2 class="md-h">(.*?)</h2>', b, flags=re.S).group(1)) if re.search(r'<h2 class="md-h">', b) else "" for _i, b in secs]
    why_rx = re.compile(r"^Why prices differed by grid area", re.I) if lang == "en" else re.compile(r"管区ごとに値段が違った(?:訳|理由)")
    out_rx = re.compile(r"^Outlook for this month", re.I) if lang == "en" else re.compile(r"^今月、どうなるか")
    mov_rx = re.compile(r"今月の動き|(?:Three|3) (?:trends|things|moves|movements)", re.I)
    wi = [i for i, t in enumerate(titles) if why_rx.search(t)]; oi = [i for i, t in enumerate(titles) if out_rx.search(t)]; mi = [i for i, t in enumerate(titles) if mov_rx.search(t)]
    ok(at + "「管区ごとに値段が違った理由」（前の形は「…訳」）の節が1つ", len(wi) == 1, str(titles))
    ok(at + "「今月、どうなるか」の節が1つ", len(oi) == 1, str(titles))
    ok(at + "「今月の動き3つ」の節が1つで、すぐ後も節", len(mi) == 1 and mi[0] + 1 < len(secs), str(titles))
    if len(wi) == 1:
        b = secs[wi[0]][1]
        kids = re.findall(r"<(p|ul|ol|figure|div|h3|h4|details)\b[^>]*>(.*?)</\1>", b[b.find("</h2>") + 5:], flags=re.S)
        ok(at + "訳の節: 見出しのすぐ後が段（p）", bool(kids) and kids[0][0] == "p", str([k[0] for k in kids[:3]]))
        head_rx = re.compile(r"^(%s):\s" % "|".join(EN)) if lang == "en" else re.compile(r"^【(%s)】" % "|".join(JA))
        heads = [(m.group(1), kids[i + 1][0] if i + 1 < len(kids) else "") for i, (tag, body) in enumerate(kids) for m in [head_rx.match(text(body)) if tag == "p" else None] if m]
        ok(at + "訳の節: 管区ごとの段が9つ、決まった順で、すぐ後が箇条（ul）", [x[0] for x in heads] == (EN if lang == "en" else JA) and all(x[1] == "ul" for x in heads), str(heads))

# ---- 台本の側 ----
hj = read("header.js"); ms = read("market-strip.js")
order = re.search(r"var AREA_LIST = \[(.*?)\];", hj, flags=re.S)
ok("header.js: 管区の並びが 北海道→九州 の決まった順", bool(order) and re.findall(r"\['([a-z]+)', '([^']+)', '([A-Za-z]+)'\]", order.group(1)) == list(zip(SLUGS, JA, EN)))
for word in ("'area-row'", "'area-why'", "'strip-mid'", "getElementById('outlook')", "getElementById('grid')", ".fl-why .fl-wl > li.fl-wr[data-area]", "管区ごとに値段が違った(?:訳|理由)", "^今月、どうなるか",
             "Why prices differed by grid area", "Outlook for this month", "/catalog/pref/hokkaido", "/catalog/area/", "data-nosnippet"):
    ok("header.js に %s" % word, word in hj)
for word in ("strip-mid", "getElementById('outlook')", "今月の動き|(?:Three|3) (?:trends|things|moves|movements)", "data-mks-mid"):
    ok("market-strip.js に %s" % word, word in ms)
ok("market-strip.js: カードの口を読む所は1つ（帯が2つでも1回）", ms.count("fetch(") == 1 and "asked = fetch(" in ms)
block = hj[hj.find("// ---- 7h."):hj.find("// ---- 7g.")]
ok("header.js の 7h に、件数・価格の字を書く所が無い", bool(block) and not re.search(r"\d\s*(?:件|円|億|万)|listed|JPY|¥", re.sub(r"//[^\n]*", "", block)), "")

print("%d/%d 通過" % (passed, passed + len(fails)))
sys.exit(1 if fails else 0)
