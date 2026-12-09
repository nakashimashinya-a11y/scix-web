#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""報道資料室の、プレスリリース1本ごとの頁（scripts/build_newsroom.py・scripts/newsroom_pages.py）の検査（2026-12-06 新設）。ネットには出ない。

見ること:
  1. 取り出し: 配信先の頁の形（PR TIMES・ValuePress! を模した作り物）から、題・前書き・配信の日時・段・小見出し・図の説明が取れるか。
     リンクは、配信先の数え口をほどき、計測の印（utm_*・src）を外し、蓄電所マーケット行きに ?src=newsroom が付くか。配信先の画像は持たないか。
  2. 載せない物: 価格・手数料・利回り・負担金の額・相場・実績・先行買取・地番・市区町村・案件の番号・人の名前・連絡先・知らない会社名・
     倉の外の一覧の語 が1つでも入った本文は止まるか。市場の公表価格・件数・当社の連絡先は通るか。allow は人が確かめた言い回しだけ外すか。
  3. 頁: 作り物の日本語の本と英語の本から作った頁に、canonical・hreflang・NewsArticle（headline・日時・author と publisher が当社・
     mainEntityOfPage・image は図を決めた本だけ）・出典の書き方・配信先の頁・蓄電所マーケットの入口（?src=newsroom）が入るか。
  4. 本物（リポジトリの今の中身）: 決まりに触れていないか・頁と sitemap がデータとずれていないか・本文を持つ本は頁と sitemap の行と一覧からのリンクがあり、
     頁にしない本は一覧の題が配信先へ向くか・頁に配信先の画像や計測の印が残っていないか。
使い方: python3 scripts/selftest_newsroom.py   （合わなければ 1）
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_newsroom as B  # noqa: E402
import newsroom_pages as NP  # noqa: E402

bad = []


def ok(cond, msg):
    if not cond:
        bad.append(msg)


def b64x2(u: str) -> str:
    return base64.b64encode(base64.b64encode(u.encode())).decode()


PT = """<html><head><script type="application/ld+json">[{"@type":"NewsArticle","headline":"試しの題　数字は12件",
"datePublished":"2026-12-04 14:00:02","dateModified":"2026-12-05 07:40:03"}]</script></head><body>
<h1 id="press-release-title">試しの題　数字は12件</h1><h2 id="press-release-subtitle"><span>前書きの文です</span></h2>
<div id="press-release-body" class="x"><div><p>最初の段です。<br>2行目。</p>
<div class="pr-img"><figure class="a"><img src="https://prcdn.freetls.fastly.net/release_image/1/2/x.png"><figcaption class="c">図の説明。出典: 公表データ</figcaption></figure></div>
<p></p><p>【調査の概要】</p><p>&nbsp;</p>
<p><a target="_blank" rel="nofollow ugc noopener" href="https://www.scix.co.jp/research/flash?area=chugoku&amp;utm_source=press_release&amp;utm_medium=pr#why">https://www.scix.co.jp/research/flash?area=chugoku&amp;utm_source=press_release&amp;utm_medium=pr#why</a></p>
<p>入口は<a href="https://dealroom.scix.co.jp/catalog/area/chugoku?src=press_release&amp;utm_campaign=x">こちら</a>と<a href="https://dealroom.scix.co.jp/?src=press_release">https://dealroom.scix.co.jp/?src=press_release</a>。</p>
<p>外の出どころ: <a href="https://www.eprx.or.jp/information/results.php">https://www.eprx.or.jp/information/results.php</a> <a href="/main/html/searchrlp/company_id/1">配信先の中</a></p>
<script>var x = "<p>本文ではない</p>";</script>
<p>TEL 03-6691-3484</p></div></div><div class="after"><p>本文の外</p></div></body></html>"""

VP = """<html><head><script type="application/ld+json">{"@type":"NewsArticle","headline":"試しの題2","datePublished":"2026-12-04T11:00:00+09:00"}</script></head><body>
<section class="section"><p class="pressrelease_detail_text">
  まとめの文です。
</p></section>
<section class="section pressrelease_detail_text"><div class="main_text"><p>本文の段。</p><p>&nbsp;</p>
<p><a href="https://www.value-press.com/bin/tools/link_counter?a=abc&amp;l=%s" target="_blank" rel="nofollow" class="long-link-ellipsis">https://www.scix.co.jp/guide-balancing-market?utm_source=press_release&amp;utm_medium=pr</a></p>
<p>【会社概要】</p><p>MAIL s@scix.co.jp</p><br><br></div><p class="medias_btnbox_title">メディア関係者の方はこちら</p></section></body></html>""" % (
    b64x2("https://www.scix.co.jp/guide-balancing-market?utm_source=press_release&utm_medium=pr").replace("=", "%3D"))


def t_extract():
    b = NP.extract("prtimes", PT)
    ok(b["title"] == "試しの題　数字は12件" and b["subtitle"] == "前書きの文です", f"PR TIMES: 題・前書き {b['title']!r} {b['subtitle']!r}")
    ok(b["published"] == "2026-12-04T14:00:02+09:00", f"PR TIMES: 配信の日時 {b['published']}")
    kinds = [x["t"] for x in b["blocks"]]
    ok(kinds == ["p", "fig", "h", "p", "p", "p", "p"], f"PR TIMES: 段の並び {kinds}")
    ok(b["blocks"][0]["runs"] == ["最初の段です。 2行目。"], f"PR TIMES: 最初の段 {b['blocks'][0]}")
    ok(b["blocks"][1] == {"t": "fig", "caption": "図の説明。出典: 公表データ"}, "PR TIMES: 図は説明の字だけ持つ")
    ok(b["blocks"][2]["runs"] == ["【調査の概要】"], "PR TIMES: 【…】だけの段は小見出し")
    link = b["blocks"][3]["runs"][0]
    ok(link == {"href": "/research/flash?area=chugoku#why", "text": "https://www.scix.co.jp/research/flash?area=chugoku#why"}, f"自社のリンクから計測の印を外す {link}")
    runs = b["blocks"][4]["runs"]
    ok(runs[1] == {"href": "https://dealroom.scix.co.jp/catalog/area/chugoku?src=newsroom", "text": "こちら"}, f"マーケット行きは ?src=newsroom {runs}")
    ok(runs[3] == {"href": "https://dealroom.scix.co.jp/?src=newsroom", "text": "https://dealroom.scix.co.jp/"}, f"住所の字のリンクは印の無い住所を出す {runs}")
    runs = b["blocks"][5]["runs"]
    ok({"href": "https://www.eprx.or.jp/information/results.php", "text": "https://www.eprx.or.jp/information/results.php"} in runs, "外の出どころのリンクはそのまま")
    ok(any(isinstance(r, str) and "配信先の中" in r for r in runs) and not any(isinstance(r, dict) and "searchrlp" in r["href"] for r in runs), "配信先の中のリンクは字だけにする")
    txt = NP.body_text(b)
    ok("prcdn" not in txt and "本文ではない" not in txt and "本文の外" not in txt and "utm_" not in txt, "配信先の画像・script・入れ物の外・計測の印を持たない")

    v = NP.extract("valuepress", VP)
    ok(v["title"] == "試しの題2" and v["subtitle"] == "まとめの文です。" and v["published"] == "2026-12-04T11:00:00+09:00", f"ValuePress: 題・前書き・日時 {v}")
    ok([x["t"] for x in v["blocks"]] == ["p", "p", "h", "p"], f"ValuePress: 段の並び {[x['t'] for x in v['blocks']]}")
    ok(v["blocks"][1]["runs"] == [{"href": "/guide-balancing-market", "text": "https://www.scix.co.jp/guide-balancing-market"}], f"ValuePress: 数え口をほどく {v['blocks'][1]}")
    ok(NP.extract("prtimes", "<html><body><p>入れ物が無い</p></body></html>")["blocks"] == [], "本文の入れ物が無ければ段は空")
    ok(NP.clean_url("javascript:alert(1)") == "" and NP.clean_url("/relative") == "", "使えない行き先は捨てる")


def body_of(*paras, **kw):
    b = {"title": "題", "subtitle": "", "blocks": [{"t": "p", "runs": [p]} for p in paras]}
    b.update(kw)
    return b


def t_rules():
    good = [
        "需給調整市場の一次調整力は応札倍率145.9%・平均落札価格3.22円でした（円/ΔkW・30分）。上限価格は10.00円です。",
        "容量市場のエリアプライスは11,421円/kWでした。卸電気の値差は26.23円/kWhです。",
        "売り案件は279件、合計出力は2,195MW（4,433MWh）、九州が69件、回答書の工期の中央値は18か月です。全国の設備は2.1億kWです。",
        "登録の前に見られるのは、案件名・県と市区町村・電圧・渡し方・規模です。価格（税抜）は登録のあとに見られます。",
        "サイエンスエックス株式会社（東京都中央区、代表取締役 中島晋也）　TEL 03-6691-3484　MAIL s@scix.co.jp",
        "中国電力ネットワーク株式会社のお知らせ（6月8日付）によると、揚水発電所（約15万kW）が止まる計画です。北海道の市場では一次調整力の申し込みが最少でした。",
        "負担金 支払済のカードが85件、本回答ありが44件です。",
        "蓄電池向けなどの特殊な仕様が入ると、納期は6〜10か月かかります。標準仕様の機器も同様です。",   # 「仕様」「同様」の「様」は敬称ではない
    ]
    for g in good:
        ok(NP.body_problems(body_of(g)) == [], f"通るはずの文が止まった: {g[:30]} → {NP.body_problems(body_of(g))}")
    ng = {
        "手数料": "手数料は3%です。", "利回り": "表面利回りは8%を見込みます。", "IRR": "IRR 10% の案件です。",
        "案件の額": "販売中の案件は1億2,000万円からです。", "万円": "土地代は500万円です。", "相場": "高圧の相場は上がっています。",
        "負担金の額": "工事費負担金は3,200万円です。", "仕入": "仕入の値段は出しません。",
        "実績": "成約は12件になりました。", "取扱高": "取扱高は50億に達しました。", "取引先": "取引先は30社です。",
        "先行買取": "当社が先行買取します。", "地番": "所在は字見本123番4です。", "市区町村": "見本県見本市の2MWの案件です。",
        "案件の番号": "HV-000 を新しく載せました。", "特高の番号": "SHV-000 は販売中です。",
        "人の名前": "担当の見本様からお聞きしました。", "人の名前（さん）": "見本さんに伺いました。", "人の名前（仕様の後）": "標準仕様について、見本様に伺いました。",
        "メール": "問い合わせは sample@example.co.jp まで。",
        "電話": "窓口は 090-0000-0000 です。", "会社名": "売主は株式会社見本です。", "合同会社": "見本エナジー合同会社の案件です。",
        "座標": "位置は 35.0000, 135.0000 です。", "社内の語": "元付から聞いた話です。",
    }
    for name, text in ng.items():
        ok(NP.body_problems(body_of("前の文。", text)), f"止まるはずの文が通った（{name}）: {text}")
    ok(NP.body_problems(body_of("本文。", subtitle="手数料は無料")), "前書きの中の載せない物も止める")
    ok(NP.body_problems({"title": "題", "subtitle": "", "blocks": [{"t": "fig", "caption": "売主は株式会社見本"}]}), "図の説明の中も見る")
    ok(NP.body_problems({"title": "題", "subtitle": "", "blocks": [{"t": "p", "runs": [{"href": "mailto:a@b.co.jp", "text": "連絡"}]}]}), "リンクの行き先の中も見る")
    b = body_of("資本金は900万円です。")
    ok(NP.body_problems(b), "allow が無ければ止まる")
    b["allow"] = [{"text": "資本金は900万円", "why": "当社の会社概要（公開の頁と同じ）"}]
    ok(NP.body_problems(b) == [], f"人が確かめた言い回しは通る {NP.body_problems(b)}")
    b["allow"] = [{"text": "資本金は900万円"}]
    ok(NP.body_problems(b), "allow には訳が要る")
    b["allow"] = [{"text": "本文に無い字", "why": "x"}]
    ok(NP.body_problems(b), "本文に無い allow は止める")
    # 倉の外の語の一覧（名前そのものを公開の倉に書けない語）: 環境変数でファイルを渡した時だけ見る
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as f:
        f.write("# 試しの語\nMihonWord\n")
    old = os.environ.get(NP.NG_FILE_ENV)
    try:
        os.environ[NP.NG_FILE_ENV] = f.name
        hit = NP.body_problems(body_of("これは mihonword を含む文です。"))
        ok(hit and "MihonWord" not in " ".join(hit) and "mihonword" not in " ".join(hit), f"倉の外の語は止め、語そのものは訳に出さない {hit}")
        ok(NP.body_problems(body_of("ふつうの文です。")) == [], "倉の外の語が無い文は通る")
    finally:
        if old is None:
            os.environ.pop(NP.NG_FILE_ENV, None)
        else:
            os.environ[NP.NG_FILE_ENV] = old
        os.remove(f.name)


def rec(**kw):
    r = {"id": "2026-12-04-prtimes-000000023-000195288", "date": "2026-12-04", "outlet": "prtimes",
         "url": "https://prtimes.jp/main/html/rd/p/000000023.000195288.html", "title": "試しの題　数字は12件", "page": "/research/flash"}
    r.update(kw)
    return r


def ctx(r, image=None, alt=""):
    lg = B.lang_of(r)
    return {"L": B.L[lg], "css": B.CSS, "ga": "<!-- ga -->", "font": B.FONT, "footer": "<!-- ScienceX Footer -->", "org_id": B.ORG_ID,
            "outlet_name": B.OUTLETS[r["outlet"]][0], "date": B.disp_date, "related": ("/research/flash", "市場ノート 見通し", [("/research/flash/jepx-daily.csv", "卸電気の日ごとの値")]),
            "image": image, "alt_path": alt}


def lds(text):
    return [json.loads(m.group(1)) for m in re.finditer(r'<script type="application/ld\+json">\n(.*?)\n</script>', text, re.S)]


def t_page():
    r = rec()
    ok(NP.slug_of(r) == "2026-12-04-prtimes-23" and NP.page_path(r) == "/newsroom/2026-12-04-prtimes-23", f"住所 {NP.page_path(r)}")
    v = rec(outlet="valuepress", url="https://www.value-press.com/pressrelease/385012", id="2026-12-04-valuepress-385012")
    ok(NP.page_file_rel(v) == "newsroom/2026-12-04-valuepress-385012.html", f"ファイル {NP.page_file_rel(v)}")
    ex = NP.extract("prtimes", PT)
    b = {"id": r["id"], "source": r["url"], "published": ex["published"], "posted": "2026-12-06", "title": r["title"], "subtitle": ex["subtitle"], "blocks": ex["blocks"]}
    text = NP.render_page(r, b, ctx(r))
    url = "https://www.scix.co.jp/newsroom/2026-12-04-prtimes-23"
    ok(B.page_problems(text, r, b) == [], f"頁の点検 {B.page_problems(text, r, b)}")
    ok(f'<link rel="canonical" href="{url}">' in text and f'<link rel="alternate" hreflang="ja" href="{url}">' in text, "canonical・hreflang")
    art = next(o for o in lds(text) if o.get("@type") == "NewsArticle")
    ok(art["headline"] == r["title"] and art["datePublished"] == "2026-12-04T14:00:02+09:00" and art["dateModified"] == art["datePublished"], f"NewsArticle の題と日時 {art}")
    ok(art["author"]["name"] == "サイエンスエックス株式会社" and art["publisher"]["@type"] == "Organization" and art["mainEntityOfPage"]["@id"] == url, "NewsArticle の author・publisher・mainEntityOfPage")
    ok("image" not in art and "<img " not in text.split("<!-- ScienceX Footer")[0], "図を決めていない本は、図も image も出さない")
    ok(f"出典：サイエンスエックス株式会社『{r['title']}』（2026年12月4日）{url}" in text, "出典の書き方の例")
    ok('href="https://prtimes.jp/main/html/rd/p/000000023.000195288.html" rel="noopener"' in text, "配信先の頁へのリンク")
    ok('href="https://dealroom.scix.co.jp/catalog/area/chugoku?src=newsroom" data-cta="body"' in text, "話題に合う蓄電所マーケットの入口（本文が指す入口）")
    ok('href="/research/flash/jepx-daily.csv" download' in text and "当サイトへの掲載" in text, "関係するデータ（CSV）・当サイトへ載せた日")
    ok("utm_" not in text and "prcdn" not in text and "link_counter" not in text, "計測の印・配信先の画像・数え口が頁に無い")
    ok(NP.market_entry(rec(page="https://dealroom.scix.co.jp/needs"), {"blocks": []}, "ja") == "https://dealroom.scix.co.jp/needs?src=newsroom", "入口: 関係する頁がマーケット")
    ok(NP.market_entry(r, {"blocks": []}, "ja") == "https://dealroom.scix.co.jp/?src=newsroom" and NP.market_entry(r, {"blocks": []}, "en") == "https://dealroom.scix.co.jp/en?src=newsroom", "入口: 無ければトップ")
    ok(NP.market_entry(r, {"blocks": [], "market": "https://dealroom.scix.co.jp/catalog/voltage/ehv"}, "ja").endswith("/catalog/voltage/ehv?src=newsroom"), "入口: 本で決めた入口が先")

    # 図を決めた本・直した本・英語の本
    b2 = dict(b, modified="2026-12-08", image={"src": "/research/2026-12/f4.png", "w": 1504, "h": 801, "page": "/research/2026-12"})
    t2 = NP.render_page(r, b2, ctx(r, image=b2["image"]))
    a2 = next(o for o in lds(t2) if o.get("@type") == "NewsArticle")
    ok(a2["image"] == ["https://www.scix.co.jp/research/2026-12/f4.png"] and a2["dateModified"] == "2026-12-08T00:00:00+09:00", f"図と直した日 {a2.get('image')} {a2['dateModified']}")
    ok('<img src="/research/2026-12/f4.png" width="1504" height="801" alt="図の説明。出典: 公表データ"' in t2 and B.page_problems(t2, r, b2) == [], "図は自社の頁の図・説明は本の字")
    en = rec(lang="en", title="A test release with 12 projects", id="2026-12-04-prtimes-000000030-000195288",
             url="https://prtimes.jp/main/html/rd/p/000000030.000195288.html")
    be = {"id": en["id"], "source": en["url"], "published": "2026-12-04T10:00:00+09:00", "posted": "2026-12-04", "title": en["title"], "subtitle": "",
          "blocks": [{"t": "p", "runs": ["Body paragraph one. Body paragraph two."]}]}
    te = NP.render_page(en, be, ctx(en, alt="/newsroom/2026-12-04-prtimes-23"))
    ue = "https://www.scix.co.jp/en/newsroom/2026-12-04-prtimes-30"
    ae = next(o for o in lds(te) if o.get("@type") == "NewsArticle")
    ok(f'<link rel="canonical" href="{ue}">' in te and '<html lang="en">' in te and ae["inLanguage"] == "en" and ae["author"]["name"] == "Science X Inc.", "英語の本は /en/newsroom/<slug>")
    ok('hreflang="ja" href="https://www.scix.co.jp/newsroom/2026-12-04-prtimes-23"' in te and B.page_problems(te, en, be) == [], "英語の本の対の言葉・点検")
    ok(len(NP.describe({"subtitle": "あ" * 300})) <= 120 and NP.describe({"subtitle": "短い文。"}) == "短い文。", "説明は120字の内")

    # 本文を作る所: 載せない物が入った本は訳が返る（頁にしない）
    body, why = B.make_body(r, PT.replace("最初の段です。", "売主は株式会社見本、価格は1億円です。"))
    ok(any("載せない物" in w for w in why), f"載せない物の入った本は頁にしない {why}")
    body, why = B.make_body(r, "<html><body>入れ物なし</body></html>")
    ok(body is None and why, "本文の入れ物が無い頁は頁にしない")
    body, why = B.make_body(rec(title="別の題"), PT)
    ok(any("題" in w for w in why), "配信先の題と一覧の題が違えば止める")


def t_hosts():
    """PR TIMES のホストの移行（2026-12-17 17:00 に prtimes.jp → prtimes.com）: 2つのホストだけ受け、同じ本を2つの住所で二重に載せない。"""
    rx = B.OUTLETS["prtimes"][1]
    tail = "/main/html/rd/p/000000023.000195288.html"
    ok(rx.fullmatch("https://prtimes.jp" + tail) and rx.fullmatch("https://prtimes.com" + tail), "PR TIMES の住所は2つのホストで受ける")
    for h in ("https://www.prtimes.com", "https://prtimes.co", "https://prtimes.com.example.jp", "http://prtimes.com", "https://prtimes.jp.example.com",
              "https://xprtimes.com", "https://prtimes.net"):
        ok(not rx.fullmatch(h + tail), f"似た住所は受けない: {h}")
    ok(B.url_key("https://prtimes.com" + tail) == B.url_key("https://prtimes.jp" + tail) == "https://prtimes.jp" + tail, "住所の鍵はホストをそろえる")
    ok(B.url_key("https://www.value-press.com/pressrelease/385013") == "https://www.value-press.com/pressrelease/385013", "ほかの配信先の住所の鍵はそのまま")
    a = rec()
    b = rec(id="2026-12-18-prtimes-000000023-000195288", date="2026-12-18", url="https://prtimes.com" + tail)
    hit = B.problems({"releases": [a, b]}, today="2026-12-31")
    ok(any("url が重なる" in x for x in hit), f"同じ本を2つのホストの住所で載せたら止める {hit}")
    c = rec(id="2026-12-18-prtimes-000000040-000195288", date="2026-12-18", url="https://prtimes.com/main/html/rd/p/000000040.000195288.html")
    hit = B.problems({"releases": [a, c]}, today="2026-12-31")
    ok(not any("url" in x for x in hit), f"新しいホストの別の本は通る {hit}")
    body = {"title": "題", "subtitle": "", "blocks": [{"t": "p", "runs": [{"href": "https://prtimes.com/main/html/searchrlp/company_id/195288", "text": "配信先"}]}]}
    hit = B.body_problems_for(dict(body, id=c["id"]), c)
    ok(any("配信先" in x for x in hit), f"本文に残った新しいホストの中のリンクも止める {hit}")


def t_real():
    d = B.load()
    probs = B.problems(d)
    ok(probs == [], f"本物: 決まりに触れる {probs[:3]}")
    if probs:
        return
    want = B.targets(d)
    for path, text in want.items():
        cur = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
        ok(cur == text, f"本物: ずれ {os.path.relpath(path, ROOT)}（python3 scripts/build_newsroom.py で焼き直す）")
    ok(B.stale_pages(want) == [], f"本物: データに無い頁が残っている {B.stale_pages(want)[:3]}")
    sm = open(B.SITEMAP, encoding="utf-8").read()
    ja = open(os.path.join(ROOT, "newsroom.html"), encoding="utf-8").read()
    n = 0
    for r in d["releases"]:
        path = NP.page_path(r)
        b = B.load_body(r["id"])
        if not b:
            ok(f'href="{path}"' not in ja and f"<loc>{B.BASE}{path}</loc>" not in sm and not os.path.isfile(os.path.join(ROOT, NP.page_file_rel(r))),
               f"本物: 本文の無い本に頁・行・リンクがある {r['id']}")
            ok(f'<a class="nr-t" href="{r["url"]}" rel="noopener"' in ja, f"本物: 頁の無い本の題は配信先へ {r['id']}")
            continue
        n += 1
        ok(not r.get("nopage"), f"本物: 頁にしない本に本文がある {r['id']}")
        text = open(os.path.join(ROOT, NP.page_file_rel(r)), encoding="utf-8").read()
        ok(B.page_problems(text, r, b) == [], f"本物: {path}: {B.page_problems(text, r, b)}")
        main = text.split("<!-- ScienceX Footer", 1)[0]
        ok(not re.search(r"utm_[a-z]+=|link_counter|prcdn\.|src=press_release", main), f"本物: {path} に計測の印・配信先の物が残っている")
        ok(sm.count(f"<loc>{B.BASE}{path}</loc>") == 1, f"本物: sitemap に {path} が1行でない")
        ok(f'<a class="nr-t" href="{path}" lang="{B.lang_of(r)}">' in ja, f"本物: 一覧の題が {path} へ向いていない")
        ok(f'href="{r["url"]}" rel="noopener">' in ja, f"本物: 一覧に配信先へのリンクが残っていない {r['id']}")
    ok(n > 0, "本物: 1本ごとの頁が1本も無い")
    return n


def main():
    t_extract()
    t_rules()
    t_page()
    t_hosts()
    n = t_real()
    for b in bad:
        print("NG:", b)
    print(f"selftest_newsroom: {'NG ' + str(len(bad)) + ' 件' if bad else 'OK'}（本物の頁 {n} 本）")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
