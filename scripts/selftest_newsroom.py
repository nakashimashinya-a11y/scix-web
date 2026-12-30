#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""報道資料室の、プレスリリース1本ごとの頁（scripts/build_newsroom.py・scripts/newsroom_pages.py）の検査（2026-12-06 新設）。ネットには出ない。

見ること:
  1. 取り出し: 配信先の頁の形（PR TIMES・ValuePress! を模した作り物）から、題・前書き・配信の日時・段・小見出し・図の説明が取れるか。
     リンクは、配信先の数え口をほどき、計測の印（utm_*・src）を外し、蓄電所マーケット行きに ?src=newsroom が付くか。配信先の画像は持たないか。
  2. 載せない物: 価格・手数料・利回り・負担金の額・相場・実績・先行買取・地番・市区町村・案件の番号・人の名前・連絡先・知らない会社名・
     倉の外の一覧の語 が1つでも入った本文は止まるか。市場の公表価格・件数・当社の連絡先は通るか。allow は人が確かめた言い回しだけ外すか。
     売上ラボの売上の額の狭い例外（2026-12-30）: 条件が揃った額だけ通り、1つでも欠けた額・値段や払うお金の額・ほかの決まりは今までどおり止まるか。
  3. 頁: 作り物の日本語の本と英語の本から作った頁に、canonical・hreflang・NewsArticle（headline・日時・author と publisher が当社・
     mainEntityOfPage・image は図を決めた本だけ）・出典の書き方・配信先の頁・蓄電所マーケットの入口（?src=newsroom）が入るか。
  4. 本物（リポジトリの今の中身）: 決まりに触れていないか・頁と sitemap がデータとずれていないか・本文を持つ本は頁と sitemap の行と一覧からのリンクがあり、
     頁にしない本は一覧の題が配信先へ向くか・頁に配信先の画像や計測の印が残っていないか。
  5. メディアでの紹介（2026-12-11・2026-12-29 に発表の掲載も）: 行の点検（形・種類・住所は外の媒体だけ・元の発表・載せない物が無い）・
     編集部の記事と名乗る転載が止まるか・媒体ごとの並びと表記ゆれ・3本から先を畳む・種類の札・リンク・足す命令（まとめて足す・直す・外す・受けない訳）・
     代表の頁に掲載を混ぜないか。本物の行と頁も同じに見る。
  6. 同じ発表を2つの配信先で出した本（2026-12-13）: 1本ごとの頁どうしで題（title）が重ならないか（点検が止めるか・本物の頁の <title> に重なりが無いか）。
     add は、題がもう在る行と同じ本を足す時に、後から足す方を一覧の行だけ（nopage）にするか。題が重ならない本・先の本が頁にしない本の時は今までどおりか。
     頁をやめた住所の転送（vercel.json の /newsroom/…）は、恒久で、行き先に頁があり、出どころに頁も sitemap の行も残っていないか。
  7. 計算の元のファイル（Excel と PDF・2026-12-24）: files の無い本の頁は1文字も変わらないか・在る本だけ段とリンク（種類と大きさ）が出るか。
     禁じる拡張子・大きすぎる・載せない字が中に在る（シート・コメント・図の題・名前の定義・式・数の見せ方・隣のセルに分かれた字）・隠したシート・マクロ・
     外への接続・画像・手元の道・作成者違い・迷子のファイル・住所の違い が止まるか。add は落ちたファイルだけ付けず、本は足すか。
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
import newsroom_files as NF  # noqa: E402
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
        "利用者の皆様がこれらの情報を使用されたことについて、責任を負うものではありません。",   # 「皆様」は人の名前ではない（取引所の決まった断り書き）
        "その日の空模様で、太陽光の量が変わります。",   # 「空模様」は人の名前ではない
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
        "人の名前": "担当の見本様からお聞きしました。", "人の名前（さん）": "見本さんに伺いました。", "人の名前（姓）": "山田様に伺いました。", "人の名前（姓と名）": "田中太郎様に伺いました。", "人の名前（皆の付く姓）": "皆川様に伺いました。", "人の名前（空模様の後）": "空模様について、見本様に伺いました。",
        "人の名前（皆様の後）": "利用者の皆様と、見本様に伺いました。", "人の名前（仕様の後）": "標準仕様について、見本様に伺いました。",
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


def t_lab():
    """売上ラボの売上の額だけを通す狭い例外（newsroom_pages.py の LAB_*・2026-12-30）。額と日は作り物。"""
    day = "/column-bess-earnings-day"
    title = "蓄電所1基の1日の売上　3月5日の北海道は120.5万円、次の日は18.3万円（当社の計算）"
    para = "2026年3月5日の北海道は、120.5万円でした。3月でいちばん多い日です。次の日は18.3万円でした。"
    cap = {"t": "fig", "caption": "3月の毎日の売上（当社の計算）。いちばん多い日は5日の120.5万円、いちばん少ない日は1日の15.2万円でした。出典: 取引実績データ"}

    def why(*blocks, page=day, **kw):
        b = {"title": title, "subtitle": "", "blocks": [{"t": "h" if x.startswith("【") else "p", "runs": [x]} if isinstance(x, str) else x for x in blocks]}
        return NP.body_problems(dict(b, **kw), page)

    def price(hit):                                      # 止めた訳が「価格」の決まりだけ（ほかの決まりに助けられていない）
        return [h.split(":")[0] for h in hit] == [NP.PRICE]

    # 通る: 題・段・図の説明・地域ごとの並び・全角の数字
    for x in ([para], [para, cap], ["【買われない日がある】", "稼ぎが0円の日もあります。", "いちばん少ない日は1日で、15.2万円でした。"],
              ["売上は、北海道1,200万円・東北980万円・東京で月561万円、2月は約1,100万円でした。"], ["次の日は１８.３万円でした。"]):
        ok(why(*x) == [], f"売上ラボの売上の額が止まった: {x} → {why(*x)}")
    ok(why(para, page=day + "?area=hokkaido#d") == [] and why(para, page="/column-bess-earnings") == [], "売上ラボの頁（印つき・本体）でも通る")
    ok(why(para, title="蓄電所1基の1日の売上を公開", blocks=[{"t": "p", "runs": [para]}, {"t": "p", "runs": ["額は、公表データから当社が計算しました。"]}]) == [], "「当社が計算」が本文に在れば通る")
    # 本の条件が1つでも欠ければ、今までどおり止まる
    for pg in (None, "", "/market-data", "/column-bess-earnings-build", "/column-bess-earnings-actuals", "/column-bess-earningsx", "/en" + day, "/column-x?u=" + day, B.MARKET_HOSTS[0] + day):
        ok(price(why(para, page=pg)), f"関係する頁が売上ラボでない本が通った: {pg}")
    plain = body_of(para, title=title)
    ok(price(NP.body_problems(plain)), "page を渡さなければ、今までどおり止まる")
    ok(price(why(para, title=title.replace("（当社の計算）", ""))), "「当社の計算」が無い本は止まる")
    ok(price(why(para, title="蓄電所1基の1日　3月5日の北海道は120.5万円（当社の計算）", subtitle="毎日の売上を公開しています")), "題が売上の話でない本は止まる")
    # 同じ本の中の、値段や払うお金の額は止まる
    for x in ("土地代は500万円です。", "負担金は3,200万円です。", "販売価格は1億2,000万円です。", "1kWあたり3万円です。", "北海道の土地は、500万円でした。", "建設にかかるお金は、北海道で900万円です。",
              "北海道は500万円で買えます。", "北海道は500万円で売り出し中です。", "北海道は、設備が500万円です。", "東京は、ある事業者の蓄電所が月500万円でした。", "当社の粗利は、北海道で500万円です。"):
        ok(why(para, x), f"値段や払うお金の額が通った: {x}")
        ok(NP.PRICE in " ".join(why(para, x)), f"価格の決まりで止まっていない: {x} → {why(para, x)}")
    # 形が「数字＋万円」だけでない額・1億円以上・すぐ前が地域や日や売上でない額は止まる
    for x in ("北海道は1億2,000万円でした。", "北海道は12,000万円でした。", "北海道は2億円でした。", "北海道は120万円/kWでした。", "北海道は120万円 ／ 年でした。", "北海道は120 万円でした。",
              "北海道は¥1,200,000でした。", "北海道は113〜147万円でした。", "北海道は3千200万円でした。", "北海道は12.0.5万円でした。", "ある蓄電所は、3,000万円で決まりました。", "500万円です。", "敷金500万円。"):
        ok(price(why(para, x)), f"形の違う額・何の額か分からない額が通った: {x} → {why(para, x)}")
    # まわり: 章の見出し・すぐ上の札の行（リンクの行き先は飛ばす）・売上の話でない章
    link = {"t": "p", "runs": [{"href": "/column-bess-earnings", "text": "https://www.scix.co.jp/column-bess-earnings"}]}
    for x in (["【土地の値段】", "売上とは別です。", "北海道は500万円です。"], ["土地代", "北海道は500万円です。"], ["土地代（税抜）:", link, "北海道は500万円です。"], ["【地域ごとのちがい】", "北海道は500万円です。"]):
        ok(price(why(para, *x)), f"まわりの語を見ずに通った: {x} → {why(para, *x)}")
    # 例外の効く本でも、ほかの決まりは全部かかる
    for x in ("売主は株式会社見本です。", "担当の見本様からお聞きしました。", "見本県見本市の蓄電所です。", "所在は字見本123番4です。", "HV-000 の蓄電所です。", "手数料は3%です。", "成約は12件です。", "窓口は sample@example.co.jp です。"):
        ok(why(para, x) and NP.PRICE not in " ".join(why(para, x)), f"ほかの決まりが効いていない: {x} → {why(para, x)}")
    # 呼ぶ所: 1本ごとの頁は一覧の行の page を見る。媒体の記事の題と、計算の元のファイルには例外が無い
    r = rec(title=title, page=day)
    b = dict(plain, id=r["id"], source=r["url"], published=r["date"] + "T10:00:00+09:00", posted=r["date"])
    hit = [[w for w in B.body_problems_for(b, dict(r, page=pg)) if "載せない物" in w] for pg in (day, "/market-data")]
    ok(hit[0] == [] and len(hit[1]) == 1, f"1本ごとの頁の点検が、関係する頁を渡していない {hit}")
    ok(B.media_text_problems({"title": title, "outlet": "x", "page": day}), "媒体の記事の題は、今までどおり止まる")
    ok(NF.text_problems(title), "計算の元のファイルの中の字は、今までどおり止まる")
    for pg in NP.LAB_PAGES:
        ok(B.page_file(pg), f"例外に書いた売上ラボの頁が無い: {pg}")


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
    ok(NP.market_entry(rec(page="https://dealroom.scix.co.jp/needs"), {"blocks": []}, "ja") == "https://dealroom.scix.co.jp/?src=newsroom", "入口: ボタンの字は「案件を見る」なので、案件の一覧でない頁（買主のリクエスト）は選ばずトップ")
    ok(NP.market_entry(rec(page="https://dealroom.scix.co.jp/catalog/type/rights"), {"blocks": []}, "ja") == "https://dealroom.scix.co.jp/catalog/type/rights?src=newsroom", "入口: 関係する頁がマーケットの案件の一覧")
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


def t_same():
    """同じ発表を2つの配信先で出した本: 頁どうしの題の重なりを点検が止める・add は後から足す方を一覧の行だけにする（ファイルは書かない）。"""
    import argparse
    import contextlib
    import copy
    import io
    a = rec()
    b = rec(id="2026-12-04-valuepress-999001", outlet="valuepress", url="https://www.value-press.com/pressrelease/999001", title="試しの題 数字は12件")
    every = lambda r: True  # noqa: E731
    hit = B.same_title_pages({"releases": [a, b]}, has=every)
    ok(len(hit) == 1 and b["id"] in hit[0] and a["id"] in hit[0], f"頁どうしで題が重なれば止める（空白の違いは見ない） {hit}")
    ok(B.same_title_pages({"releases": [a, dict(b, nopage="訳")]}, has=every) == [], "片方が頁にしない本なら通る")
    ok(B.same_title_pages({"releases": [a, b]}, has=lambda r: r is a) == [], "片方に本文が無ければ通る")
    ok(B.same_title_pages({"releases": [a, dict(b, title="別の題")]}, has=every) == [], "題が違えば通る")
    ok(B.same_title_row({"releases": [a]}, b) is a and B.same_title_row({"releases": [dict(a, nopage="訳")]}, b) is None
       and B.same_title_row({"releases": [a]}, dict(b, title="別の題")) is None and B.same_title_row({"releases": [a, b]}, b) is a,
       "題が同じで頁になる本だけを、同じ発表の本と見る（自分自身は見ない）")

    # add の動き（本物の一覧の写しに足す。読み書き・配信先の読み・焼き直しは差し替えて、何も書かない）
    real = B.load()
    paged = next((r for r in real["releases"] if B.has_page(r) and not r.get("nopage")), None)
    skipped = next((r for r in real["releases"] if r.get("nopage")), None)
    if not paged:
        return ok(False, "本物: 1本ごとの頁のある本が無い（add の試しができない）")
    fake = {"valuepress": "https://prtimes.jp/main/html/rd/p/000009999.000195288.html", "prtimes": "https://www.value-press.com/pressrelease/999999999"}
    other = {"valuepress": "prtimes", "prtimes": "valuepress"}

    def run(title, base):
        saved, made, bodies = [], [], []
        keep = {k: getattr(B, k) for k in ("load", "save", "fetch_ok", "make_body", "save_body", "build")}
        B.load = lambda: copy.deepcopy(real)
        B.save = saved.append
        B.fetch_ok = lambda url, title, html_file="": ("", "<html></html>")
        B.make_body = lambda r, text, **kw: (made.append(r["id"]) or {"id": r["id"]}, [])
        B.save_body = bodies.append
        B.build = lambda check: 0
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                rc = B.cmd_add(argparse.Namespace(outlet=other[base["outlet"]], url=fake[base["outlet"]], title=title, page=base["page"],
                                                  date=base["date"], lang=B.lang_of(base), alt=None, image=None, market=None, no_fetch=False, html=None, file=[]))
        except SystemExit as ex:
            rc = f"止まった: {ex}"
        finally:
            for k, v in keep.items():
                setattr(B, k, v)
        return rc, (saved[-1]["releases"][-1] if saved else {}), made, bodies, out.getvalue()

    rc, new, made, bodies, out = run(paged["title"], paged)
    ok(rc == 0 and paged["id"] in new.get("nopage", "") and not made and not bodies,
       f"add: 題がもう在る行と同じ本は、一覧の行だけ（nopage）で足す rc={rc} nopage={new.get('nopage')!r} made={made}")
    ok("一覧の行だけ" in out and paged["id"] in out, f"add: 一覧の行だけにした事を1行出す {out!r}")
    rc, new, made, bodies, out = run("試しの題　ほかの本と重ならない", paged)
    ok(rc == 0 and "nopage" not in new and made == [new.get("id")] and len(bodies) == 1 and "1本の頁: " in out and "同じ題" not in out,
       f"add: 題が重ならない本は今までどおり頁を作る rc={rc} new={new} made={made} out={out!r}")
    if skipped:
        rc, new, made, bodies, out = run(skipped["title"], skipped)
        ok(rc == 0 and "nopage" not in new and made == [new.get("id")],
           f"add: 先の本が頁にしない本（nopage）なら、後から足す本は今までどおり rc={rc} new={new}")


def book(path, cells=(("管区", "月の値"), ("北海道", 134)), sheet="はじめに", state="visible", author="Dr. Shinya Nakashima", company="Science X Inc.",
         names="", styles="", fmt=0, formula="", links="", extra=None):
    """試しの Excel（標準の zipfile だけで作る）。extra＝足す部品 {名前: 中身}。"""
    import zipfile
    from xml.sax.saxutils import escape
    M = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rows = "".join("<row>" + "".join(f'<c t="inlineStr"><is><t>{escape(v)}</t></is></c>' if isinstance(v, str) else f'<c s="{fmt}"><v>{v}</v></c>' for v in row) + "</row>" for row in cells)
    if formula:
        rows += f"<row><c><f>{escape(formula)}</f><v>1</v></c></row>"
    parts = {
        "[Content_Types].xml": '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
        "xl/workbook.xml": f'<workbook {M}><sheets><sheet name="見本" sheetId="1"/><sheet name="{escape(sheet)}" sheetId="2" state="{state}"/></sheets>{names}</workbook>',
        "xl/worksheets/sheet1.xml": f"<worksheet {M}><sheetData>{rows}</sheetData></worksheet>",
        "xl/worksheets/_rels/sheet1.xml.rels": f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{links.replace("REL", R)}</Relationships>',
        "xl/styles.xml": f"<styleSheet {M}>{styles}</styleSheet>",
        "docProps/core.xml": f'<cp xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:creator>{author}</dc:creator></cp>',
        "docProps/app.xml": f"<Properties><Company>{company}</Company></Properties>"}
    parts.update(extra or {})
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, t in parts.items():
            z.writestr(n, t)
    return path


def t_files():
    """計算の元のファイル（newsroom_files.py）。試しのファイルは一時の置き場に作り、リポジトリには書かない。"""
    import argparse
    import contextlib
    import copy
    import io
    import tempfile
    from unittest import mock
    A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
    M = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    with tempfile.TemporaryDirectory() as d:
        x = os.path.join(d, "prtimes-Mihon_202612.xlsx")
        P = lambda **kw: NF.file_problems(book(x, **kw))  # noqa: E731
        ok(P() == [], f"ファイル: 通るはずの Excel が止まった {P()}")
        ok(P(cells=[("1kWあたり年10,361円", "出典: 電力広域的運営推進機関")], formula="B5-$B$7") == [], "ファイル: 公表の値段と、場所の指し方（$B$7）は通る")
        ng = {
            "シートの字": ("人の名前", dict(cells=[("担当の見本様",)])),
            "隣のセルに分かれた値段": ("価格", dict(cells=[("合計", 3200, "万円")])),
            "隣のセルに分かれた県と市": ("市区町村", dict(cells=[("見本県", "見本市")])),
            "数の見せ方（¥）": ("価格", dict(fmt=1, styles='<numFmts><numFmt numFmtId="170" formatCode="&quot;¥&quot;#,##0"/></numFmts><cellXfs><xf numFmtId="0"/><xf numFmtId="170"/></cellXfs>')),
            "数の見せ方（通貨の番号）": ("価格", dict(fmt=1, styles='<cellXfs><xf numFmtId="0"/><xf numFmtId="6"/></cellXfs>')),
            "式の中の字": ("手数料", dict(formula='IF(B2>1,"手数料は別","")')),
            "シートの名前": ("取引の実績", dict(sheet="成約の一覧")),
            "コメント": ("会社の名前", dict(extra={"xl/comments/comment1.xml": f"<comments {M}><commentList><comment><text><r><t>売主は株式会</t></r><r><t>社見本</t></r></text></comment></commentList></comments>"})),
            "コメントを書いた人": ("連絡先（メール）", dict(extra={"xl/persons/person1.xml": '<personList><person displayName="sample@example.co.jp"/></personList>'})),
            "図の題": ("手数料", dict(extra={"xl/charts/chart1.xml": f"<c {A}><a:p><a:r><a:t>手数</a:t></a:r><a:r><a:t>料の推移</a:t></a:r></a:p></c>"})),
            "図の説明": ("案件の番号", dict(extra={"xl/drawings/drawing1.xml": '<d><cNvPr id="1" name="図" descr="HV-000 の位置"/></d>'})),
            "名前の定義": ("手数料", dict(names="<definedNames><definedName name=\"仲介料\">見本!$A$1</definedName></definedNames>")),
            "緯度・経度の欄": ("緯度・経度", dict(cells=[("緯度", "経度"), (35.0001, 135.0001)])),
            "隠したシート": ("隠したシート", dict(state="hidden")), "深く隠したシート": ("隠したシート", dict(state="veryHidden")),
            "マクロ": ("マクロ", dict(extra={"xl/vbaProject.bin": "x"})),
            "外のブック": ("外への接続", dict(extra={"xl/externalLinks/externalLink1.xml": "<x/>"})),
            "外への接続": ("外への接続", dict(extra={"xl/connections.xml": "<x/>"})),
            "外の図": ("外への接続", dict(links='<Relationship Id="r1" Type="REL/image" Target="https://example.com/a.png" TargetMode="External"/>')),
            "外を読む式": ("外を読みに行く式", dict(formula='WEBSERVICE("https://example.com")')),
            "画像": ("中身を読めない画像", dict(extra={"xl/media/image1.png": "x"})),
            "知らない部品": ("検査で読めない部品", dict(extra={"xl/richData/x.xml": "<x/>"})),
            "手元の道": ("手元の道", dict(cells=[("/Users/mihon/a.xlsx",)])),
            "手元の道へのリンク": ("手元の道", dict(links='<Relationship Id="r1" Type="REL/hyperlink" Target="file:///C:/a.xlsx" TargetMode="External"/>')),
            "作成者": ("作成者", dict(author="openpyxl")), "会社": ("会社が", dict(company="")),
        }
        for name, (word, kw) in ng.items():
            hit = P(**kw)
            ok(any(word in w for w in hit), f"ファイル: 止まるはずの Excel が通った（{name}）: {hit}")
        with open(os.path.join(d, "ng.txt"), "w", encoding="utf-8") as f:
            f.write("MihonWord\n")
        with mock.patch.dict(os.environ, {NP.NG_FILE_ENV: f.name}):
            hit = P(cells=[("mihon word の表",)])
            ok(any("倉の外" in w for w in hit) and "mihon" not in " ".join(hit).lower(), f"ファイル: 倉の外の語は、間に空白が在っても止め、語は出さない {hit}")

        put = lambda name, raw: (open(os.path.join(d, name), "wb").write(raw), os.path.join(d, name))[1]  # noqa: E731
        ok(any("だけ" in w for w in NF.file_problems(put("a.csv", b"x"))) and any("だけ" in w for w in NF.file_problems(put("a.xlsm", b"x"))), "ファイル: xlsx と pdf だけ")
        ok(any("大きすぎる" in w for w in NF.file_problems(put("b.xlsx", b"0" * (NF.MAX_BYTES + 1)))), "ファイル: 大きすぎる物は止める")
        ok(any("開けない" in w for w in NF.file_problems(put("c.xlsx", b"x"))) and any("開けない" in w for w in NF.file_problems(put("c.pdf", b"x"))), "ファイル: 形の違う物は止める")
        ok(NF.file_problems(os.path.join(d, "nai.xlsx")) == ["ファイルが無い"], "ファイル: 無い物は訳を返す")

        # pdf: 道具の無い所では「見ていない」を残して通す・動く部品と手元の道は道具が無くても止める
        pdf = b"%PDF-1.7\n1 0 obj<</Type/Catalog>>endobj\n"
        keep, NF.NOTES[:] = list(NF.NOTES), []
        with mock.patch.object(NF, "_tool", lambda n: ""):
            ok(NF.file_problems(put("d.pdf", pdf)) == [] and any("見ていない" in n and "d.pdf" in n for n in NF.NOTES), f"PDF: 道具が無い所では「見ていない」と出す {NF.NOTES}")
            ok(NF.file_problems(put("e.pdf", pdf + b"<</S/JavaScript/JS(x)>>")) and NF.file_problems(put("e.pdf", pdf + b"(file:///Users/mihon)")), "PDF: 動く部品・手元の道は、道具が無くても止める")
        NF.NOTES[:] = keep
        info = "Author:   Dr. Shinya Nakashima, Science X Inc.\nPages: 1\n"

        def tool(text, meta=info):
            return mock.patch.object(NF, "_tool", lambda n: "/x/" + n), mock.patch.object(
                NF.subprocess, "run", lambda cmd, **kw: argparse.Namespace(returncode=0, stdout=(text if "pdftotext" in cmd[0] else meta).encode("utf-8")))
        for name, word, text, meta in (("ふつうの字", "", "容量市場の追加オークションの結果をまとめた表です。", info), ("載せない字", "手数料", "この表の数字に、仲介の手数料は入っていません。", info),
                                       ("折り返しで切れた字", "手数料", "この表の数字に、仲介の手数\n料は入っていません。", info), ("絵だけ", "字が取れない", "\f", info),
                                       ("作成者", "作成者", "容量市場の追加オークションの結果をまとめた表です。", "Author: x\n")):
            t1, t2 = tool(text, meta)
            with t1, t2:
                hit = NF.file_problems(put("f.pdf", pdf))
            ok((hit == []) if not word else any(word in w for w in hit), f"PDF: {name}: {hit}")

        # 名前・大きさ・付け方・住所・迷子
        ok([NF.web_name(n) for n in ("/a/prtimes-mihon-202612.xlsx", "見本 A_1.PDF", "見本.xlsx")] == ["mihon-202612.xlsx", "a-1.pdf", "data.xlsx"], "ファイル: 住所に使える名前")
        ok([NF.size_text(n) for n in (300, 24400, 1572864)] == ["1KB", "24KB", "1.5MB"], "ファイル: 大きさの字")
        r = rec()
        ex = NP.extract("prtimes", PT)
        b = {"id": r["id"], "source": r["url"], "published": ex["published"], "posted": "2026-12-06", "title": r["title"], "subtitle": ex["subtitle"], "blocks": ex["blocks"]}
        plain = NP.render_page(r, b, ctx(r))
        ok(NF.entry_problems(b, NP.slug_of(r), d) == [] and "計算の元のデータ" not in plain and 'id="files"' not in plain, "files の無い本: 点検は空・段を出さない")
        ok(NP.render_page(r, b, dict(ctx(r), files=NF.rows(b, d))) == plain, "files の無い本の頁は1文字も変わらない")
        book(x)
        b2 = copy.deepcopy(b)
        done, miss = NF.attach(b2, NP.slug_of(r), [x, put("a.csv", b"x"), os.path.join(d, "nai.pdf")], d, "ja")
        href = "/newsroom/files/2026-12-04-prtimes-23/mihon-202612.xlsx"
        ok(done == [href] and [n for n, _w in miss] == ["a.csv", "nai.pdf"] and b2["files"] == [{"href": href, "kind": "xlsx", "label": "計算の元の数と図"}], f"付けた物と付けなかった物 {done} {miss} {b2.get('files')}")
        ok(set(b2) <= B.BODY_KEYS and NF.entry_problems(b2, NP.slug_of(r), d) == [], f"付けた本の点検 {NF.entry_problems(b2, NP.slug_of(r), d)}")
        t2 = NP.render_page(r, b2, dict(ctx(r), files=NF.rows(b2, d)))
        li = f'<li><a href="{href}" download>計算の元の数と図</a>（Excel・{NF.size_text(os.path.getsize(x))}）</li>'
        ok(li in t2 and "計算の元のデータ" in t2 and t2.index(li) < t2.index("関係する頁とデータ") and B.page_problems(t2, r, b2) == [], "ファイル付きの頁: 段・リンク・種類と大きさ")
        a, z = t2.index('<h3 class="md-s" id="files">'), t2.index('<h3 class="md-s">関係する頁とデータ')
        ok(t2[:a] + t2[z:] == plain, "ファイル付きの頁は、足した段のほかは同じ字")
        was = NF.digest(b2, d)
        ok(NF.attach(b2, NP.slug_of(r), [x], d, "ja")[0] == [href] and len(b2["files"]) == 1 and NF.digest(b2, d) == was and was[0][0] == href, "同じ名前の物は置き替える（増えない）")
        ok(NF.strays([href], d) == [] and NF.strays([], d) == [href[1:]], "迷子のファイル（どの頁からも指されていない）を見つける")
        f0 = b2["files"][0]
        for name, files in (("別の本の置き場", [dict(f0, href=href.replace("-23/", "-24/"))]), ("ファイルが無い", [dict(f0, href=href.replace("mihon", "nai"))]), ("種類違い", [dict(f0, kind="pdf")]),
                            ("上の置き場へ出る", [dict(f0, href="/newsroom/files/2026-12-04-prtimes-23/../x.xlsx")]), ("持たない欄", [dict(f0, x=1)]), ("空", []), ("字に載せない物", [dict(f0, label="手数料の表")]),
                            ("5つ", [dict(f0, href=href.replace("mihon", "m%d" % i)) for i in range(5)]), ("同じ住所", [f0, f0])):
            ok(NF.entry_problems(dict(b, files=files), NP.slug_of(r), d), f"files の点検: 止まるはずが通った（{name}）")
        book(os.path.join(d, href[1:]), state="hidden")
        ok(NF.entry_problems(b2, NP.slug_of(r), d), "置いた後のファイルも、中身を見る")

        # add の動き: 落ちたファイルは付けず、本は足す。1本の頁にならない本には付けず、訳を出す
        real = B.load()
        base = next(q for q in real["releases"] if B.has_page(q) and q["outlet"] == "valuepress")
        good, hidden = book(os.path.join(d, "good.xlsx")), book(os.path.join(d, "hidden.xlsx"), state="hidden")

        def add(why):
            bodies, out = [], io.StringIO()
            with mock.patch.multiple(B, ROOT=d, load=lambda: copy.deepcopy(real), save=lambda _d: None, problems=lambda _d: [], media_problems=lambda *_a: [], build=lambda check: 0,
                                     fetch_ok=lambda *_a: ("", "<html></html>"), make_body=lambda q, t, **kw: ({"id": q["id"]}, why), save_body=bodies.append,
                                     has_page=lambda q: bool(bodies)), contextlib.redirect_stdout(out):
                rc = B.cmd_add(argparse.Namespace(outlet="prtimes", url="https://prtimes.com/main/html/rd/p/000009999.000195288.html", title="試しの題　ほかと重ならない", page=base["page"],
                                                  date=base["date"], lang="ja", alt=None, image=None, market=None, no_fetch=False, html=None, file=[good, hidden]))
            return rc, bodies, out.getvalue()
        rc, bodies, out = add([])
        ok(rc == 0 and [f["href"].split("/")[-1] for f in bodies[0]["files"]] == ["good.xlsx"] and "ファイルを付けない: hidden.xlsx: 隠したシート" in out and "1本の頁: " in out, f"add: 落ちた物だけ付けない {rc} {bodies} {out!r}")
        rc, bodies, out = add(["載せない物: x"])
        ok(rc == 0 and not bodies and out.count("ファイルを付けない: ") == 2 and "1本の頁が無い" in out, f"add: 1本の頁にならない本には付けず、訳を出す {out!r}")


def t_media():
    """「メディアでの紹介」の段（当社の発表が載った媒体の頁の行。編集部の記事と、発表の掲載。scripts/data/newsroom/media.json）。"""
    import contextlib
    import copy
    import html as H
    import io
    import tempfile
    from unittest import mock
    T = "2026-12-31"
    a = rec()                                                             # 1本の頁がある発表（下で has_page を差し替える）
    nop = rec(id="2026-12-05-valuepress-385099", date="2026-12-05", outlet="valuepress", url="https://www.value-press.com/pressrelease/385099", title="頁の無い発表")
    en = rec(id="2026-12-06-prtimes-000000031-000195288", date="2026-12-06", url="https://prtimes.jp/main/html/rd/p/000000031.000195288.html",
             title="An English release", lang="en")
    d = {"published": "2026-11-24", "modified": "2026-12-11", "releases": [a, nop, en]}
    row = {"id": "2026-12-10-mihon-0001", "date": "2026-12-10", "outlet": "見本ビジネス plus（見本BP）", "title": "試しの記事の題、東京81％・中部96％",
           "url": "https://news.mihon.example.jp/atcl/0001/", "release": a["id"]}

    # 行の点検
    ok(B.media_problems({"items": [row]}, d, today=T) == [], f"メディア: 通るはずの行が止まった {B.media_problems({'items': [row]}, d, today=T)}")
    ok(B.media_problems({"items": []}, d, today=T) == [] and B.media_problems({}, d, today=T) == [], "メディア: 行が無くてもよい")
    stop = {
        "id の形": dict(row, id="Mihon_1"), "今日より先の日": dict(row, date="2027-01-01"), "元の発表より前の日": dict(row, date="2026-12-03"),
        "http の住所": dict(row, url="http://news.mihon.example.jp/a"), "住所でない字": dict(row, url="https://news.mihon.example.jp/a b"),
        "自社の頁": dict(row, url="https://www.scix.co.jp/newsroom/2026-12-04-prtimes-23"),
        "蓄電所マーケットの頁": dict(row, url="https://dealroom.scix.co.jp/"),
        "配信先の頁（PR TIMES）": dict(row, url="https://prtimes.jp/main/html/rd/p/000000023.000195288.html"),
        "配信先の頁（PR TIMES の新しいホスト）": dict(row, url="https://prtimes.com/main/html/rd/p/000000023.000195288.html"),
        "配信先の頁（ValuePress!）": dict(row, url="https://www.value-press.com/pressrelease/385012"),
        "一覧に無い発表": dict(row, release="2026-12-04-prtimes-000000099-000195288"), "元の発表が空": dict(row, release=""),
        "題が無い": dict(row, title=" "), "媒体の名前が無い": dict(row, outlet=""), "持たない欄（記事の要約）": dict(row, summary="記事の要約"),
        "言葉": dict(row, lang="zh"), "種類": dict(row, kind="reprint"),
        "掲載で元の発表が無い": {k: v for k, v in dict(row, kind="carried").items() if k != "release"},
        "編集部の記事で、一覧に無い発表": dict(row, kind="article", release="x"),
        "発表の題のままなのに編集部の記事": dict(row, title=a["title"]),
        "掲載でも、配信元の頁": dict(row, kind="carried", url="https://prtimes.jp/main/html/rd/p/000000023.000195288.html"),
        "掲載でも、題に手数料": dict(row, kind="carried", title="蓄電所の売買、手数料は3%"),
        "題に手数料": dict(row, title="蓄電所の売買、手数料は3%"), "題に額": dict(row, title="蓄電所、1件あたり3億円で売買"),
        "題に会社の名前": dict(row, title="株式会社見本が蓄電所を売却"), "題に人の名前": dict(row, title="見本さんに聞く蓄電所の買い方"),
        "題に案件の番号": dict(row, title="HV-000 が販売中"), "題に市区町村": dict(row, title="見本県見本市の蓄電所が売りに"),
        "題に比べの語": dict(row, title="日本最大の蓄電所の売買サイト"), "題に実績": dict(row, title="蓄電所の成約が12件に"),
    }
    for name, x in stop.items():
        ok(B.media_problems({"items": [x]}, d, today=T), f"メディア: 止まるはずの行が通った（{name}）")
    ok(B.media_problems({"items": [{k: v for k, v in row.items() if k != "release"}]}, d, today=T) == [], "メディア: 編集部の記事は、元の発表を決められなければ省ける")
    ok(B.media_problems({"items": [dict(row, kind="carried", title=a["title"])]}, d, today=T) == [], "メディア: 発表の掲載は、発表の題のままで通る")
    long = dict(d, releases=[dict(a, title="系統用蓄電池の売り案件を、4〜9月にエリアごとに数えた結果を公表")])
    ok(B.media_problems({"items": [dict(row, title=long["releases"][0]["title"].replace("〜", "～") + " - 見本新聞")]}, long, today=T), "メディア: 発表の題に媒体の名前が付いただけの題も、編集部の記事にしない")
    ok(any("url が重なる" in w for w in B.media_problems({"items": [row, dict(row, id="2026-12-10-mihon-0002")]}, d, today=T)), "メディア: 同じ記事は1回だけ")
    ok(any("id が重なる" in w for w in B.media_problems({"items": [row, dict(row, url=row["url"] + "?p=2")]}, d, today=T)), "メディア: id は重ならない")
    x = dict(row, title="蓄電所の「相場」の頁を公開")
    ok(B.media_problems({"items": [x]}, d, today=T), "メディア: allow が無ければ止まる")
    x["allow"] = [{"text": "「相場」の頁", "why": "機能の呼び名（数字は無い）"}]
    ok(B.media_problems({"items": [x]}, d, today=T) == [], f"メディア: 人が確かめた言い回しは通る {B.media_problems({'items': [x]}, d, today=T)}")
    x["allow"] = [{"text": "「相場」の頁"}]
    ok(B.media_problems({"items": [x]}, d, today=T), "メディア: allow には訳が要る")

    # 行の id
    ok(B.media_id("2026-12-10", "https://project.mihon.co.jp/ms/atcl/19/news/00001/06276/") == "2026-12-10-mihon-06276", "メディア: id（ホストの名前と住所の末尾）")
    for u in ("https://www.mihon.jp/jc/article?k=000000124.000195288&g=prt", "https://news.mihon.jp/article/prtimes_000000124_000195288/", "https://www.mihon.jp/news/article/Prtimes_2026-12-28-195288-124/"):
        ok(B.media_id("2026-12-28", u) == "2026-12-28-mihon-124", f"メディア: id（発表の番号が住所に在る掲載） {B.media_id('2026-12-28', u)}")
    ok(B.media_id("2026-12-01", "https://www.mihon-business.jp/news/77219301-ddc2-4ba5", {"2026-12-01-mihon-business-77219301"}) == "2026-12-01-mihon-business-77219301-2",
       "メディア: id が重なれば番号を足す")

    # 転載の見分けと、記事の頁の確かめ（保存した頁を渡す＝ネットには出ない）
    body = {"blocks": [{"t": "p", "runs": ["これは発表の一つ目の文で、二十字を超える長さがあります。これは発表の二つ目の文で、同じく二十字を超えています。"]},
                       {"t": "h", "runs": ["【見出し】"]},
                       {"t": "p", "runs": ["三つ目の文も、発表の字のまま二十字を超える長さで書いてあります。", {"href": "/x", "text": "短い字"}]}]}
    head = f"<html><body><h1>{row['title']}</h1>"
    reprint = head + ("<p>サイエンスエックス株式会社は発表しました。これは発表の一つ目の文で、二十字を超える長さがあります。これは発表の二つ目の文で、<br>"
                      "同じく二十字を超えています。</p><p>三つ目の文も、発表の字のまま二十字を超える長さで書いてあります。</p></body></html>")
    article = head + "<p>サイエンスエックス（東京都中央区）は、数字を公表した。記者が自分の言葉で書いた文で、発表の文とは違う。</p></body></html>"
    ok(B.reprint_share(reprint, body) >= B.MEDIA_REPRINT and B.reprint_share(article, body) == 0, "メディア: 発表の文がそのまま載った頁は転載と見る")
    ok(B.reprint_share(reprint, None) == 0 and B.reprint_share(reprint, {"blocks": [{"t": "p", "runs": ["短い。"]}]}) == 0, "メディア: 発表の本文が無い・短い時は見分けない")
    with tempfile.TemporaryDirectory() as td:
        def put(name, text):
            f = os.path.join(td, name)
            with open(f, "w", encoding="utf-8") as fh:
                fh.write(text)
            return f
        ok(B.article_ok(row["url"], row["title"], body, put("a.html", article)) == "", "メディア: 題と当社の名前が在る記事は通る")
        ok("題" in B.article_ok(row["url"], "頁に無い題", body, put("a.html", article)), "メディア: 題が頁に無ければ足さない")
        ok("当社の名前" in B.article_ok(row["url"], row["title"], body, put("b.html", head + "<p>当社の名前が出てこない記事。</p></body></html>")),
           "メディア: 当社の名前が頁に無ければ足さない")
        ok("転載" in B.article_ok(row["url"], row["title"], body, put("c.html", reprint)), "メディア: 転載は、編集部の記事としては足さない")
        ok(B.article_ok(row["url"], row["title"], body, put("c.html", reprint), kind="carried") == "", "メディア: 転載は、発表の掲載としてなら通る")
        ok("当社の名前" in B.article_ok(row["url"], row["title"], body, put("b.html", head + "</body></html>"), kind="carried"), "メディア: 掲載も、当社の名前が頁に無ければ足さない")
        ok(B.article_ok(row["url"], row["title"], body, os.path.join(td, "none.html")) != "", "メディア: 読めない頁は足さない")

    # 段の字（作り物の行）
    rows = [row,
            dict(row, id="2026-12-06-mihon-0002", date="2026-12-06", url="https://news.mihon.example.jp/atcl/0002/", title='頁の無い発表の記事 A&B <試し> "引用"', release=nop["id"]),
            dict(row, id="2026-12-12-mihon-0003", date="2026-12-12", url="https://en.mihon.example.com/news/0003", outlet="Mihon Wire", title="An article in English", release=en["id"], lang="en"),
            {k: v for k, v in dict(row, id="2026-12-11-mihon-0004", date="2026-12-11", url="https://news.mihon.example.jp/atcl/0004/", title="元の発表を決められない記事").items() if k != "release"}]
    ok(B.media_problems({"items": rows}, d, today=T) == [], f"メディア: 作り物の行 {B.media_problems({'items': rows}, d, today=T)}")
    keep = B.has_page
    B.has_page = lambda r: r["id"] in (a["id"], en["id"])
    try:
        ja, e2 = B.render(d, "ja", media={"items": rows}), B.render(d, "en", media={"items": rows})
        none = B.render(d, "ja", media={"items": []})
        many = [dict(row, id=f"2026-12-{10 + i % 9}-m{i}", date=f"2026-12-{10 + i % 9}", url=f"https://m{i % 30}.example.jp/{i}", outlet=f"見本媒体{i % 30}",
                     title=a["title"], kind="carried") for i in range(1500)]
        big = B.media_html({"items": many}, d, "ja")
    finally:
        B.has_page = keep
    sec = lambda t: t.split('<section class="md" id="media">', 1)[1].split("</section>", 1)[0]   # noqa: E731
    ok('id="media"' not in none and "#media" not in none and "メディアでの紹介" not in none and ".mo-top" not in none, "メディア: 行が無ければ段も目次の札も見た目も出さない")
    for text, h2 in ((ja, "メディアでの紹介"), (e2, "In the media")):
        p = sec(text)
        ok(text.count('<section class="md" id="media">') == 1 and text.index('id="media"') < text.index('id="releases"'), "メディア: 段は1つ・プレスリリースの一覧の前")
        ok(f'<h2 class="md-h">{h2}</h2>' in p and f'<li><a href="#media">{h2}</a></li><li><a href="#releases">' in text, "メディア: 見出しと目次の札")
        ids = re.findall(r'<li id="media-([^"]+)"', p)
        ok(ids == ["2026-12-11-mihon-0004", "2026-12-10-mihon-0001", "2026-12-06-mihon-0002", "2026-12-12-mihon-0003"], f"メディア: 媒体ごとに、新しい順 {ids}")
        ok(re.findall(r'<li><a href="#([^"]+)"><b>([^<]+)</b>', p) == [("mo-example", row["outlet"]), ("mo-example-2", "Mihon Wire")] or
           re.findall(r'<li><a href="#([^"]+)"><b>([^<]+)</b>', p) == [("mo-example-2", row["outlet"]), ("mo-example", "Mihon Wire")], "メディア: 頭に媒体の名前・住所は重ならない")
        ok(all(p.count(f'id="{x}"') == 1 for x in re.findall(r'href="#([^"]+)"', p)), "メディア: 媒体の名前を押した先の段が在る")
        ok(f'<a href="{row["url"]}" rel="noopener"' in p and f'>{row["title"]}</a>' in p, "メディア: 題は媒体の頁の字のまま・外へのリンク（rel=noopener）")
        ok(len(re.findall(r'href="https://[^"]+" rel="noopener"', p)) == 4 and len(re.findall(r'href="https?://', p)) == 4 and 'target="' not in p, "メディア: 外へのリンクは行ごとに1つ")
        ok("頁の無い発表の記事 A&amp;B &lt;試し&gt; &quot;引用&quot;</a>" in p and "<試し>" not in text, "メディア: 題の字はそのまま出さずに escape する")
        ok('"numberOfItems": 3' in text and "mihon.example" not in text.split("</head>", 1)[0], "メディア: 構造化データ（発表の一覧）は変えない")
        no_rel = p.split('id="media-2026-12-11-mihon-0004"', 1)[1].split("</li>", 1)[0]
        ok(no_rel.count("<a ") == 1, "メディア: 元の発表の無い記事には、発表へのリンクを出さない")
    ok('<a href="/newsroom/2026-12-04-prtimes-23">元の発表 →</a>' in sec(ja) and f'<a href="/newsroom#{nop["id"]}">元の発表 →</a>' in sec(ja),
       "メディア: 元の発表へのリンク（1本の頁・頁の無い発表は一覧の行）")
    ok(sec(ja).count("<i>編集部の記事</i>") == 3 and sec(ja).count("<i>編集部の記事・英語</i>") == 1 and "編集部の記事 3本</span><span>最新 2026年12月11日</span>" in sec(ja), "メディア: 日本語の頁の種類の札・本数・最新の日")
    ok(sec(e2).count("<i>Outlet&#x27;s article (Japanese)</i>") == 3 and "3 written by the outlet</span><span>Latest: December 11, 2026</span>" in sec(e2), "メディア: 英語の頁の種類の札・本数・最新の日")
    ok('<a href="/newsroom/2026-12-04-prtimes-23">Our release (Japanese) →</a>' in sec(e2)
       and '<a href="/en/newsroom/2026-12-06-prtimes-31">Our release →</a>' in sec(e2) and f'<a href="/en/newsroom#{nop["id"]}">' in sec(e2), "メディア: 英語の頁の、元の発表へのリンク")

    # 並びの順・表記ゆれ・畳む行・大きさ
    def mk(i, outlet, host, kind="carried", day=20):
        return dict(row, id=f"2026-12-{day}-x{i}", date=f"2026-12-{day}", url=f"https://{host}/{i}", outlet=outlet, kind=kind, title="掲載の題")
    mix = ([mk(i, "見本ポータル", "portal.example.jp") for i in range(5)] + [mk(10, "見本専門紙", "senmon.example.jp", "article", 11)]
           + [mk(20, "時事通信", "www.jiji.com"), mk(21, "時事ドットコム", "www.jiji.com"), mk(22, "朝日新聞", "www.asahi.com"), mk(23, "Ｉｎｆｏｓｅｅｋ", "a.example.jp"), mk(24, "見本 紙", "b.example.jp"), mk(25, "見本紙", "b.example.jp"),
              mk(26, "共同通信PRワイヤー", "kyodonewsprwire.example.jp")])
    g = B.outlet_groups({"items": mix})
    ok([x["name"] for x in g][:4] == ["朝日新聞デジタル", "時事ドットコム", "見本専門紙", "見本ポータル"], f"メディア: 並び＝全国紙と通信社→編集部の記事が在る媒体→本数 {[x['name'] for x in g]}")
    ok(len(g[1]["rows"]) == 2 and any(x["name"] == "Infoseekニュース" for x in g) and sum(len(x["rows"]) for x in g) == len(mix), "メディア: 表記ゆれは1つの媒体に寄せる・行は落とさない")
    ok(len([x for x in g if B.outlet_key(x["name"]) == "見本紙"]) == 1 and all(x["name"] != "共同通信" for x in g), "メディア: 空白だけの違いは同じ媒体・配信の会社を通信社の名前で出さない")
    ok(len({x["key"] for x in g}) == len(g) and all(re.fullmatch(r"[a-z0-9-]+", x["key"]) for x in g), "メディア: 段の住所の字は重ならない")
    g3 = [x["name"] for x in B.outlet_groups({"items": [mk(40 + i, "Dellows News", "news.dellows.jp", "article") for i in range(6)] + [mk(50 + i, "見本ポータル", "portal.example.jp") for i in range(9)]
                                             + [mk(60, "見本日報", "nippo.example.jp"), mk(61, "環境ビジネス", "www.kankyo-business.jp", "article"), mk(62, "毎日新聞", "mainichi.jp")]})]
    ok(g3 == ["毎日新聞", "環境ビジネスオンライン", "見本日報", "見本ポータル", "Dellows News"], f"メディア: 書き直しの媒体とポータルは、本数が多くても新聞と専門の媒体の下 {g3}")
    pr = {x["outlet"] for x in B.person_rows({"items": [mk(70, "Dellows News", "news.dellows.jp", "article"), mk(71, "環境ビジネス", "www.kankyo-business.jp", "article"), mk(72, "毎日新聞", "mainichi.jp"),
                                                        mk(73, "見本専門紙", "s.example.jp", "article")]})}
    ok(pr == {"環境ビジネス", "見本専門紙"}, f"メディア: 代表の頁は編集部の記事だけ・書き直しの媒体は出さない {pr}")
    keys = [o[2] for o in B.OUTLET_NAMES]
    names = [B.outlet_key(n) for o in B.OUTLET_NAMES for n in {B.outlet_key(x): x for x in (o[0], *o[5])}]
    ok(len(set(keys)) == len(keys) and len(set(names)) == len(names), "メディア: 媒体の名前の表に、重なりが無い")
    h = B.media_html({"items": mix}, dict(d, releases=[a]), "ja")
    port = h.split('<h4>見本ポータル', 1)[1].split("</div>", 1)[0]
    ok(port.split("<details>")[0].count("<li ") == 1 and port.split("<details>")[1].count("<li ") == 4 and "ほか4本を見る" in port, "メディア: ポータルは1本だけ見せ、残りは畳む（字は HTML に在る）")
    asa = B.media_html({"items": [mk(80 + i, "朝日新聞", "www.asahi.com") for i in range(5)]}, dict(d, releases=[a]), "ja")
    ok(asa.split("<details>")[0].count("<li id=") == 3 and "ほか2本を見る" in asa, "メディア: 新聞は3本まで見せ、残りは畳む")
    ok(h.count("<i>当社の発表の掲載</i>") == len(mix) - 1 and "当社の発表の掲載 2本" in h, "メディア: 掲載には「当社の発表の掲載」と出す")
    ok("<img" not in h and big.count("<li id=") == 1500 and len(big.encode()) < 1500 * 700, f"メディア: 1500行でも1行700バイトまで（{len(big.encode()) // 1500}）")

    # 発表の題のままの掲載は、題に額や「相場」が在っても通す（同じ頁の一覧にもう出ている字）。題が違う物・編集部の記事・媒体の名前は、今までどおり見る
    ng = dict(a, title="蓄電所の売り案件の相場を集計しました　仕入値は1,638万円")
    nd = dict(d, releases=[ng])
    pr = lambda **k: B.media_problems({"items": [dict(row, kind="carried", title=ng["title"], release=ng["id"], **k)]}, nd, T)  # noqa: E731
    ok(B.media_text_problems({"title": ng["title"], "outlet": "x"}) and pr() == [], f"メディア: 一覧と同じ題の掲載は通す {pr()}")
    more = [B.media_problems({"items": [dict(row, kind=k, title=t, outlet=o, release=ng["id"])]}, nd, T) for k, t, o in
            (("carried", ng["title"].replace("1,638", "1,641"), "見本紙"), ("article", "相場は1,641万円", "見本紙"), ("carried", ng["title"], "仕入値新聞"))]
    ok(all(more), f"メディア: 題が違う掲載・編集部の記事・媒体の名前は見る {more}")

    # 足す命令（作り物の置き場。ネットにも本物のファイルにも触らない）
    def tool(rows, items=(), drop=(), extra=()):
        store = {"items": copy.deepcopy(list(items))}
        rel, saved, person = copy.deepcopy(d), [], []
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "rows.json")
            json.dump(rows, open(f, "w", encoding="utf-8"), ensure_ascii=False)
            argv = ["build_newsroom.py", "media-add"] + (["--from", f] if rows is not None else []) + (["--drop", *drop] if drop else []) + list(extra)
            out = io.StringIO()
            with mock.patch.multiple(B, load=lambda: rel, load_media=lambda: store, save=lambda _d: None, save_media=lambda m: saved.append(copy.deepcopy(m["items"])),
                                     build=lambda check: 0, person_pages=lambda: person.append(1) or 0, today_jst=lambda: T,
                                     read_outlet=lambda *_a: (_ for _ in ()).throw(AssertionError("頁を読みに行った"))), \
                    mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out):
                rc = B.main()
        n = {k: int(v) for k, v in re.findall(r"^(\S+) (\d+)$", out.getvalue(), re.M)}
        return rc, (saved[-1] if saved else None), n, out.getvalue(), len(person)
    new = {k: v for k, v in row.items() if k != "id"}
    car = dict(new, url="https://www.jiji.com/jc/article?k=000000023.000195288&g=prt", outlet="時事ドットコム", title=a["title"], kind="carried")
    rc, got, n, text, per = tool([car, dict(new, title="蓄電所の売買、手数料は3%"), new, "字", dict(car, url="https://x.example.jp/1", allow=[]), dict(car, url="https://prtimes.jp/x")])
    ok(rc == 0 and n == {"足した": 2, "直した": 0, "外した": 0, "受けなかった": 4, "変わりなし": 0} and len(got) == 2, f"メディア: まとめて足す・受けなかった行が在っても残りは足す {rc} {n}")
    ok("受けない欄がある: allow" in text and "書かない語" in text and all(k in B.MEDIA_KEYS for x in got for k in x) and got[0]["kind"] == "carried" and per == 1, f"メディア: 受けなかった訳を出す・機械の allow は受けない {text}")
    old = [dict(car, id="2026-12-10-jiji-1"), row]
    rc, got, n, _t, per = tool([dict(car, title=a["title"] + "（直し）", outlet="別の名前")], old)
    ok(rc == 0 and n["直した"] == 1 and got[0]["title"].endswith("（直し）") and got[0]["id"] == "2026-12-10-jiji-1" and got[0]["outlet"] == "時事ドットコム" and per == 0,
       "メディア: 同じ住所は題と日だけ書き換え・id は動かない・掲載だけなら代表の頁は書かない")
    rc, got, n, _t, _p = tool([car, new], old)
    ok(rc == 0 and got is None and n["変わりなし"] == 2 and n["足した"] == 0, "メディア: 変わりが無ければ何も書かない")
    rc, got, n, text, per = tool(None, old, drop=[row["id"], "無い-id"])
    ok(rc == 0 and [x["id"] for x in got] == ["2026-12-10-jiji-1"] and n["外した"] == 1 and n["受けなかった"] == 1 and "外す行が無い" in text and per == 1, "メディア: 行を外す・無い id は訳を出す")
    one = ["--outlet", "時事ドットコム", "--url", car["url"], "--title", a["title"], "--date", car["date"], "--release", a["id"], "--no-fetch"]
    rc, got, n, _t, _p = tool(None, extra=one + ["--kind", "carried"])
    ok(rc == 0 and got[0]["kind"] == "carried" and got[0]["release"] == a["id"], "メディア: 1行だけの形に --kind")
    rc, got, n, _t, _p = tool(None, extra=one)
    ok(rc == 1 and got is None and n["受けなかった"] == 1, "メディア: 発表の題のまま、編集部の記事としては足せない（1行だけの形は rc 1）")

    # 代表の頁に出すのは、編集部の記事だけ
    import build_person as BP
    with mock.patch.object(BP.NR, "load_media", lambda: {"items": [row, dict(car, id="2026-12-10-jiji-1")]}):
        h = BP.media_html("ja")
    ok(row["title"] in h and "jiji.com" not in h and h.count("<li>") == 1, "メディア: 代表の頁の「媒体の記事」に、発表の掲載を混ぜない")

    # 本物（リポジトリの今の行と頁）
    d, m = B.load(), B.load_media()
    items = m.get("items", [])
    probs = B.media_problems(m, d)
    ok(probs == [], f"本物のメディアの行: 決まりに触れる {probs[:3]}")
    by_id = {r["id"]: r for r in d["releases"]}
    for lg in ("ja", "en"):
        text = open(os.path.join(ROOT, B.FILES[lg]), encoding="utf-8").read()
        ok(text.count('<li id="media-') == len(items) and text.count('<section class="md" id="media">') == (1 if items else 0), f"本物のメディアの段（{lg}）: 行の数がデータと違う")
        if not items or probs:
            continue
        part = sec(text)
        for x in items:
            li = part.split(f'<li id="media-{x["id"]}">', 1)[-1].split("</li>", 1)[0]
            ok(f'<a href="{H.escape(x["url"], quote=True)}" rel="noopener"' in li and f'>{H.escape(x["title"], quote=True)}</a>' in li, f"本物のメディアの段（{lg}）: 題と媒体の頁へのリンク {x['id']}")
            ok(f'<i>{H.escape(B.L[lg]["med_kind"][x.get("kind", "article")], quote=True)}' in li, f"本物のメディアの段（{lg}）: 種類の札 {x['id']}")
            rel = by_id.get(x.get("release"))
            if rel:
                ok(f'<a href="{NP.page_path(rel) if B.has_page(rel) else B.PATHS[lg] + "#" + rel["id"]}">' in li, f"本物のメディアの段（{lg}）: 元の発表へのリンク {x['id']}")
        seen = H.unescape(re.sub(r"<[^>]+>", " ", part))
        for al in [al for x in items for al in x.get("allow", [])]:
            seen = seen.replace(al["text"], " ")
        for x in items:                                      # 発表の題のままの掲載は、下の一覧にもう出ている字
            if B.listed_title(x, by_id.get(x.get("release"))):
                seen = seen.replace(x["title"], " ")
        hit = [w for t in seen.split("\n") for w in NP.body_problems({"title": t, "subtitle": "", "blocks": []})] + ([B.NG.search(seen).group(0)] if B.NG.search(seen) else [])
        ok(hit == [], f"本物のメディアの段（{lg}）: 載せない物 {hit}")
    return len(items)


def t_real():
    d = B.load()
    probs = B.problems(d) + B.media_problems(B.load_media(), d)
    ok(probs == [], f"本物: 決まりに触れる {probs[:3]}")
    if probs:
        return 0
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
    # 1本ごとの頁どうしで <title> が重ならない（同じ発表を2つの配信先で出した本は、頁を1本だけにする）
    titles = {}
    for r in d["releases"]:
        f = os.path.join(ROOT, NP.page_file_rel(r))
        m = re.search(r"<title>(.*?)</title>", open(f, encoding="utf-8").read(), re.S) if B.has_page(r) and os.path.isfile(f) else None
        if m:
            titles.setdefault(B.squash(m.group(1)), []).append(NP.page_path(r))
    dup = [v for v in titles.values() if len(v) > 1]
    ok(dup == [], f"本物: 1本ごとの頁の title が重なる {dup[:3]}（後から足した方に nopage の訳を書いて body を外す）")
    # 頁をやめた住所の転送（vercel.json）: 恒久・行き先に頁がある・出どころに頁も sitemap の行も残っていない
    paths = {NP.page_path(r) for r in d["releases"] if B.has_page(r)}
    for rd in json.load(open(os.path.join(ROOT, "vercel.json"), encoding="utf-8")).get("redirects", []):
        src, dst = rd.get("source", ""), rd.get("destination", "")
        if not src.startswith(("/newsroom/", "/en/newsroom/")):
            continue
        ok(rd.get("permanent") is True and dst in paths, f"本物: 転送 {src} の行き先 {dst} は、1本ごとの頁（恒久の転送）")
        ok(src not in paths and not os.path.isfile(os.path.join(ROOT, src.lstrip("/") + ".html")) and f"<loc>{B.BASE}{src}</loc>" not in sm,
           f"本物: 転送の出どころ {src} に頁・sitemap の行が残っている（転送が頁を隠す）")
    return n


def main():
    t_extract()
    t_rules()
    t_lab()
    t_page()
    t_hosts()
    t_same()
    t_files()
    nm = t_media()
    n = t_real()
    for n in NF.NOTES:
        print(n)
    for b in bad:
        print("NG:", b)
    print(f"selftest_newsroom: {'NG ' + str(len(bad)) + ' 件' if bad else 'OK'}（本物の頁 {n} 本・メディアでの紹介 {nm} 行）")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
