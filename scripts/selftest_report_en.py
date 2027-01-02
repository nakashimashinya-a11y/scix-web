#!/usr/bin/env python3
"""build_reports.py の英語ページの自己試験（架空の文・外部アクセス無し）: python3 scripts/selftest_report_en.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_reports as B

EN = """# Grid-Scale Battery Storage Monthly Report, October 2026

Science X Inc.  Published November 1, 2026

Intro.

## 1. Three things

- First move.

(Figure 1  Average price (yen/kWh))

- Source: JEPX. Our tally.

---
Newsletter "X": https://www.linkedin.com/newsletters/123/
"""
fails = []


def ok(c, msg):
    if not c:
        fails.append(msg)


d = B.parse_md(EN, "en")
ok(d["issued"] == "2026-11-01", "issued")
ok(d["intro"] == "Intro.", "intro")
ok(d["sections"][0]["items"] == [("li", "First move."), ("fig", "Figure 1  Average price (yen/kWh)"), ("li", "Source: JEPX. Our tally.")], d["sections"][0]["items"])
ok(d["newsletter"].endswith("/123/"), "newsletter")
m = {"key": "2026-10"}
for bad in ("our seller list", "purchase price", "track record", "SHV-123", "a@example.com", "https://drive.google.com/x"):
    ok(B.safety_scan(m, bad, "", "en"), "should flag: " + bad)
ok(not B.safety_scan(m, "Selling rights, a 2MW site, sold out.", "", "en"), "false positive")
sec = B.render_section(d["sections"][0], {1: "x"}, "2026-10", set(), "en")
ok('src="/en/research/2026-10/f1.png"' in sec and '<p class="md-note">Source: JEPX' in sec, "render_section en")
# 文の中の「コマ」→「30分」（2026-12-20）: 正式名の対応表の「＝コマ」だけ残す・前に出した号の頁は変えない・上位の割合は「30分の区切り」
ok(B.koma_plain("広域予備率が10%を切るコマは46%") == "広域予備率が10%を切る30分は46%", "koma 1")
ok(B.koma_plain("売上の上位10%のコマに集まりました") == "売上の上位10%の30分の区切りに集まりました", "koma top")
ok(B.koma_plain("30分ごとの区切り＝コマ、蓄電池向けの枠＝オフライン枠") == "30分ごとの区切り＝コマ、蓄電池向けの枠＝オフライン枠", "koma glossary kept")
JA = "# 蓄電所の市場ノート\n\n## 1. 節\n\n- 10%を切るコマは46%。\n- 30分ごとの区切り＝コマ。\n"
dj = B.parse_md(JA, "ja")
ok("10%を切る30分は46%" in B.render_section(dj["sections"][0], {}, B.PLAIN_FROM, set()) and "＝コマ" in B.render_section(dj["sections"][0], {}, B.PLAIN_FROM, set()), "koma section new issue")
ok("切るコマは46%" in B.render_section(dj["sections"][0], {}, "2026-11", set()), "koma: older issue unchanged")
sm = '<urlset>\n  <url><loc>https://www.scix.co.jp/research</loc><xhtml:link rel="alternate" hreflang="ja" href="https://www.scix.co.jp/research"/><priority>0.7</priority><lastmod>2026-11-01</lastmod></url>\n</urlset>\n'
rows = [{"key": "2026-10", "issued": "2026-11-01"}]
out = B.sitemap_add(sm, rows, rows)
ok('hreflang="en" href="https://www.scix.co.jp/en/research/2026-10"' in out and out.count("<loc>https://www.scix.co.jp/research</loc>") == 1, "sitemap en")
ok(B.sitemap_add(sm, rows) .count('hreflang="en"') == 0, "sitemap without en keeps ja only")
# 図の番号→ファイルの並びは号ごと（<md>_figs.json）か FIG_FILE で、並べ替えのたびに番号が動く（2026-11-05・11-29）。
# 期待の番号を書き込まず、今の並び（FIG_ACTIVE）から確かめる（2026-12-02 不具合点検: 古い番号の期待のまま main で落ちていた）。
files = {9: "p9", 12: "p12", 16: "p16", 18: "p18", 1: "p1"}
B.set_fig_map({})
fa = B.en_fig_by_number(files)
ok(fa.get(1) == "p9" and sorted(fa.values()) == sorted(files.values())
   and all(B.FIG_ACTIVE[n] == "f%d" % int(p[1:]) for n, p in fa.items()), fa)   # 図1＝f9（3つの稼ぎ口）・渡した5枚が全部どれかの番号に載る
import json, tempfile
with tempfile.TemporaryDirectory() as td:
    md = os.path.join(td, "x.md")
    open(md, "w").close()
    json.dump({"1": "f12", "2": "f9"}, open(os.path.join(td, "x_figs.json"), "w"))
    B.set_fig_map({"md": md})
    ok(B.en_fig_by_number(files) == {1: "p12", 2: "p9"}, "figs.json の号は号の並び")
    B.set_fig_map({})
ok(B.FIG_ACTIVE == B.FIG_FILE, "figs.json の無い号は FIG_FILE")
# 1月号（2027-01）から使う「売上ラボへの道」の行。定義だけが消えて、1月号を焼く時に初めて NameError で落ちる形だった（2026-12-31）
ok(all('class="rs-road"' in B.earn_go(l) and 'data-cta="report-earn"' in B.earn_go(l) and "hub-earn" not in B.earn_go(l) for l in ("ja", "en")), "earn_go（2027-01 の号から）")
print("\n".join("NG " + str(f) for f in fails) if fails else "OK report_en")
sys.exit(1 if fails else 0)
