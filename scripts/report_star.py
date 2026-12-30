"""月号の頁の頭の物語（2027年1月号から・build_reports.py が使う）。

2026-12-31 中島「月報全然つまらない。売上ラボが立派なのに。全く興味を惹かないデータだ。」＝頁のいちばん上を「その月にいちばん稼いだ蓄電所の物語」（題・絵・短い文）にし、
今までの節は消さず、その下の「くわしいデータ」に畳む（2026-12-08「頭はひと目で、くわしい段は畳んで消さない」）。
文・絵・数は作業域の bin/monthly_star.py が作り、号の置き場の star/star.json に在る。ここは形だけで、文も数も足さない。
物語が無い・使えない号（STAR_FROM 以降）は、古い形で出さずに飛ばす（load が訳を返す）。
使い方: report_star.py <号の置き場> <YYYY-MM>   … 頁にできるかだけを見る（読むだけ・rc 0＝できる）。作業域の bin/monthly_report.py が、号を出す前に呼ぶ。
"""
import html
import json
import os
import re
import sys

import eprx_credit

STAR_FROM = "2027-01"
URL = re.compile(r"https?://[^\s）)」]+")
W = {
    "ja": {"kick": "%s・毎月1回", "data": "くわしいデータ", "sub": "今月の動き3つ、管区ごとの値段、1日の山と谷、これからの日程（図と CSV）", "pdf": "PDF をダウンロード", "all": "これまでの号",
           "market": ("いま売りに出ている蓄電所を見る（登録なし）", "https://dealroom.scix.co.jp/"),
           "src": "出典: %s。日本卸電力取引所・電力広域的運営推進機関の公表データも合わせて集計"},
    "en": {"kick": "%s", "data": "Detailed data", "sub": "Three moves this month, prices by area, the shape of a day and dates ahead (charts and CSV)", "pdf": "Download the PDF", "all": "All reports",
           "market": ("See battery plants for sale (no login needed)", "https://dealroom.scix.co.jp/en"),
           "src": "Source: %s, together with public data from the Japan Electric Power Exchange (JEPX) and OCCTO"},
}
CSS = """
#st-top.st-hero h1{font-size:clamp(1.5rem,4.4vw,2.3rem)!important;line-height:1.4!important;text-wrap:balance;margin:4px 0 10px!important}
#story{padding-top:20px!important}
.st{max-width:860px}.st h2{font-size:clamp(1.25rem,3.4vw,1.7rem);line-height:1.45;color:var(--navy);margin:44px 0 12px;text-wrap:balance}
.st .st-lead{font-size:clamp(1.12rem,2.6vw,1.3rem);font-weight:700;line-height:1.75;color:var(--navy);margin:0 0 10px}
.st .st-lead+section h2{margin-top:26px}
.st p{font-size:1.06rem;line-height:1.95;margin:12px 0;overflow-wrap:anywhere}
.st ul{padding-left:1.2em;margin:12px 0}.st li{font-size:1.06rem;line-height:1.9;margin:8px 0}
.st figure{margin:0 0 6px}.st img{display:block;width:100%;height:auto;border-radius:14px;background:#fff}
.st .st-src{font-size:.78rem;line-height:1.7;color:var(--text-2);margin:26px 0 0}
.st-ways{display:grid;gap:12px;margin-top:22px}
.st-ways .rs-road{margin:0!important}
.st-more>summary{width:calc(100% - 48px);max-width:1024px;margin:36px auto 0}
.st-more>summary{list-style:none;cursor:pointer;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:6px 18px;min-height:56px;box-sizing:border-box;padding:12px 18px;border:2px solid #7EA2EE;border-radius:14px;background:#fff;color:#1F2A48}
.st-more>summary::-webkit-details-marker{display:none}
.st-more>summary b{font-size:1.1rem}.st-more>summary span{font-size:.86rem;color:var(--text-2);flex:1 1 260px}
.st-more>summary::after{content:"＋";font-size:1.3rem;font-weight:800;color:#1D4ED8}.st-more[open]>summary::after{content:"−"}
.st-more>summary:focus-visible{outline:3px solid #C2560A;outline-offset:2px}
"""
# 節への直のリンク（#s5 など）で来た人には、畳んだ段を開いてから見せる
OPEN_JS = ('<script>(function(){function o(){var h=location.hash.slice(1),e=h&&document.getElementById(h),d=e&&e.closest("details.st-more");if(d){d.open=true;e.scrollIntoView();}}'
           'addEventListener("hashchange",o);o();})();</script>')


def esc(s):
    return html.escape(str(s), quote=True)


def paras(s):
    return [x.strip() for x in str(s or "").splitlines() if x.strip()]


def load(folder, key):
    """(物語, "") か (None, 訳)。訳が "" で物語も None なら、物語を当てない前の号。"""
    if key < STAR_FROM:
        return None, ""
    d = os.path.join(folder, "star")
    try:
        with open(os.path.join(d, "star.json"), encoding="utf-8") as f:
            s = json.load(f)
        for lang in ("ja", "en"):
            t = s[lang]
            if not (paras(t["title"]) and paras(t["lead"]) and paras(t["note"]) and paras(t["closing"]) and t["sections"]):
                return None, "%s の文が欠けている" % lang
            t["figs"] = {}
            for x in t["sections"]:
                if not (paras(x["h"]) and paras(x["body"])):
                    return None, "%s の段に見出しか文が無い" % lang
                if x.get("fig"):
                    p = os.path.join(d, os.path.basename(x["fig"]))
                    if not os.path.isfile(p):
                        return None, "絵 %s が無い" % x["fig"]
                    x["file"] = "star%d.png" % (len(t["figs"]) + 1)      # 頁の住所は並びの番号（元の名前に月や地名が入っても、住所は変わらない）
                    t["figs"][x["file"]] = p
            if not t["figs"]:
                return None, "%s に絵が無い" % lang
            c = os.path.join(d, "star_cover_%s.png" % lang)      # 横長の表紙（検索と SNS の札・トップの札）。無ければ最初の絵
            t["cover"] = ("star-cover.png", c) if os.path.isfile(c) else ("star1.png", t["figs"]["star1.png"])
        if re.sub(r"\D", "", str(s.get("ym"))) != key.replace("-", ""):
            return None, "号が違う（%s）" % s.get("ym")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        return None, "star.json を使えない（%s: %s）" % (type(e).__name__, str(e)[:80])
    return s, ""


def text(t):
    """公開してはいけない語の検査に渡す、物語の字の全部。"""
    return "\n".join([t["title"], t["lead"], t["note"], t["closing"]] + [str(x.get(k) or "") for x in t["sections"] for k in ("h", "body", "alt")])


def lines(t):
    """結びの文。住所つきの行は、頁の下の道（売上ラボ・蓄電所マーケット）と同じか、この頁そのものなので出さない。"""
    return [p for p in paras(t["closing"]) if not URL.search(p)]


def prose(s):
    """本文の段。頭が「・」「-」「•」の行は箇条にする。"""
    out, li = [], []
    for p in paras(s) + [""]:
        m = re.match(r"[・•-]\s*(.+)", p)
        if m:
            li.append("<li>%s</li>" % esc(m.group(1)))
            continue
        if li:
            out.append("<ul>%s</ul>" % "".join(li))
            li = []
        if p:
            out.append("<p>%s</p>" % esc(p))
    return "".join(out)


def cover(t):
    """(頁での名前, ファイル, 説明)。"""
    return (*t["cover"], next(x.get("alt") or x["h"] for x in t["sections"] if x.get("file")))


def files(t):
    """頁の場所に置く絵の全部 {名前: ファイル}。"""
    return {**t["figs"], t["cover"][0]: t["cover"][1]}


def desc(t, n):
    s = " ".join(paras(t["lead"]) + paras(t["sections"][0]["body"]))
    if len(s) <= n:
        return s
    cut = s[:n - 1]
    return (cut.rsplit(" ", 1)[0] if re.match(r"[\x20-\x7e]", s) else cut).rstrip(" ,;:.、。") + "…"


def hero(t, lang, title_h, meta, pdf, pdf_name, back):
    """頭の札（題・数の断り・発行・PDF）。頭の文は body の先頭に置く（札の中だと、1画面目に入らない時に header.js が切る）。"""
    w = W[lang]
    return (f'<section class="hero st-hero" id="st-top"><div class="container">\n  <div class="section-label">{esc(w["kick"] % title_h)}</div>\n  <h1>{esc(t["title"])}</h1>\n'
            + "".join(f'  <p class="md-note">{esc(p)}</p>\n' for p in paras(t["note"]))
            + f'  <p class="md-note">{meta}</p>\n  <div class="rp-btns"><a class="btn-primary" href="{pdf}" download="{esc(pdf_name)}">{w["pdf"]}</a>\n'
            f'  <a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="{back}">{w["all"]}</a></div>\n</div></section>')


def body(t, lang, base, dims, road):
    """物語の段（見出し → 絵 → 文）と、結び、道（売上ラボ・蓄電所マーケット）、出典。base＝号の頁の道・dims＝絵の幅と高さ・road＝売上ラボへの道（build_reports.EARN_ROAD）。"""
    w, out = W[lang], []
    for i, x in enumerate(t["sections"]):
        fig = ""
        if x.get("file"):
            fig = f'<figure><img src="{base}/{x["file"]}"{dims(t["figs"][x["file"]])} alt="{esc(x.get("alt") or x["h"])}"{"" if i == 0 else " loading=" + chr(34) + "lazy" + chr(34)}></figure>'
        out.append(f'<section><h2>{esc(x["h"])}</h2>{fig}' + prose(x["body"]) + "</section>")
    lab, href = w["market"]
    market = f'<p class="rs-road"><a data-cta="report-market" href="{href}" target="_top"><span>{esc(lab)}</span><b>{"蓄電所マーケット" if lang == "ja" else "Chikudensho Market"} &rarr;</b></a></p>'
    return ('<section class="md" id="story"><div class="container rp-body"><div class="st">' + "".join(f'<p class="st-lead">{esc(p)}</p>' for p in paras(t["lead"])) + "\n".join(out) + "".join(f"<p>{esc(p)}</p>" for p in lines(t))
            + f'<div class="st-ways">{road}{market}</div><p class="st-src">{esc(w["src"] % eprx_credit.credit(lang))}</p></div></div></section>')


def fold(lang, intro, inner):
    """今までの節を畳む。"""
    w = W[lang]
    return (f'<details class="st-more" id="detail"><summary><b>{w["data"]}</b><span>{esc(w["sub"])}</span></summary>\n'
            f'<section class="md"><div class="container rp-body"><p>{esc(intro)}</p></div></section>\n{inner}\n</details>{OPEN_JS}')


if __name__ == "__main__":
    import build_reports as B
    star, why = load(sys.argv[1], sys.argv[2])
    if star:
        why = "・".join(B.star_hits({"key": sys.argv[2], "star": star}))
    print(why or ("使える" if star else "物語を当てない号"))
    sys.exit(1 if why else 0)
