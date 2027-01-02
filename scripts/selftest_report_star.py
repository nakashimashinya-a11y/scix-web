#!/usr/bin/env python3
"""月号の頭の物語（report_star.py・2027年1月号から）の自己試験（架空の文・外部アクセス無し）: python3 scripts/selftest_report_star.py"""
import json, os, struct, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_reports as B
import report_star as S

fails = []


def ok(c, msg):
    if not c:
        fails.append(str(msg))


def lang(l, w):
    return {"title": w + " 題", "lead": w + " 頭の文", "note": w + " 断り", "closing": f"{w} 結び\n売上ラボ: https://www.scix.co.jp/column-bess-earnings",
            "sections": [{"h": w + " 段1", "body": w + " 文1", "fig": f"m_{l}.png", "alt": w + " 絵"}, {"h": w + " 段2", "body": "・あ\n・い", "fig": "", "alt": ""}]}


with tempfile.TemporaryDirectory() as t:
    d = os.path.join(t, "star")
    os.makedirs(d)
    star = {"ym": "202701", "data_month": "2026-12", "asof": "2026-12-31", "ja": lang("ja", "架空"), "en": lang("en", "Sample")}
    for f in ("m_ja.png", "m_en.png", "star_cover_ja.png"):
        open(os.path.join(d, f), "wb").write(b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + struct.pack(">II", 1200, 675))

    def put(x):
        json.dump(x, open(os.path.join(d, "star.json"), "w", encoding="utf-8"), ensure_ascii=False)
    put(star)
    s, why = S.load(t, "2027-01")
    ok(s and not why, why)
    ok(S.load(t, "2026-12") == (None, ""), "前の号には当てない")
    ok(S.load(t, "2027-02")[0] is None, "号が違えば使わない")
    ok(S.cover(s["ja"])[0] == "star-cover.png" and S.cover(s["en"])[0] == "star1.png", "表紙")
    ok(set(S.files(s["ja"])) == {"star1.png", "star-cover.png"}, S.files(s["ja"]))
    doc = {"title": "号の名", "issued": "2027-01-01", "intro": "前の頭の文", "newsletter": "", "sections": [{"title": "今月の動き3つ", "num": "2", "items": [("li", "動き1")]}]}
    m = {"key": "2027-01", "ym": "202701", "star": s, "pdf": "", "en_pdf": ""}
    B.page_count = lambda *a, **k: 9
    for page, l, w in ((B.render_month(m, doc, {}, {}, True, ["2027-01"])[0], "ja", "架空"), (B.render_month_en(m, dict(doc, title="Battery Storage Market Notes, January 2027 issue"), {}, ["2027-01"])[0], "en", "Sample")):
        ok(f"<title>{w} 題" in page and f"<h1>{w} 題</h1>" in page, l + " 題")
        b = page[page.index("<h1>"):]                # 頭（検索の説明・og）の字を数えない
        order = [b.find(x) for x in (f"<h1>{w} 題", f"{w} 頭の文</p>", f"{w} 段1</h2>", "star1.png\"", f"{w} 文1", "<ul><li>あ</li><li>い</li></ul>", f"{w} 結び", 'class="st-src"', '<details class="st-more"', "前の頭の文", 'id="s2"', "</details>")]
        ok(-1 not in order and order == sorted(order), (l, order))
        ok("売上ラボ: https" not in page and page.count('data-cta="report-earn"') == 1, l + " 道は1本")
        ok(("star-cover.png" if l == "ja" else "star1.png") in page.split("og:image")[1][:200], l + " og")
    old = B.render_month(dict(m, key="2026-12", star=None), doc, {}, {}, False, ["2026-12"])[0]
    ok("st-more" not in old and "<h1>蓄電所の市場ノート 2026年12月号</h1>" in old, "前の号の形")
    ok(not B.star_hits(m), "漏れ止めの空振り")
    bad = json.loads(json.dumps(star)); bad["en"]["sections"][0]["body"] = "One reason is more sellers."; put(bad)
    ok(B.star_hits(dict(m, star=S.load(t, "2027-01")[0])), "公開してはいけない語を拾う")
    # 使えない物語の号だけを飛ばし、ほかの号は続ける
    src = os.path.join(t, "src")
    for k in ("202612", "202701"):
        os.makedirs(os.path.join(src, k + "_月報", "star"))
        for x in (".md", ".pdf"):
            open(os.path.join(src, k + "_月報", f"{B.NAME}_{k[:4]}-{k[4:]}{x}"), "w").close()
    B.SRC = src
    ok([x["key"] for x in B.find_months()] == ["2026-12"], "物語の無い号だけを飛ばす")
    bad["ja"]["sections"][0]["fig"] = "nai.png"; put(bad)
    ok(S.load(t, "2027-01")[0] is None, "絵が無ければ使わない")

print("NG\n" + "\n".join(fails) if fails else "OK report_star")
sys.exit(1 if fails else 0)
