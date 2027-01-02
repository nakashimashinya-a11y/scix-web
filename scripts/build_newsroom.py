#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""報道資料室（/newsroom・/en/newsroom）を、配信済みのプレスリリースの一覧 scripts/data/newsroom/releases.json から作る。

一覧の頁（/newsroom・/en/newsroom）の中身: メディアでの紹介（当社の発表が載った媒体の名前と、その頁の 題・日付・種類・リンクだけ。編集部が書いた記事も、発表がそのまま載った掲載も。行がある時だけ出す）、
配信済みのプレスリリースの一覧（新しい順・配信の日・配信先・題・配信先の頁へのリンク・関係する自社の頁）、
会社概要と代表の略歴（/company の字のまま）、使える素材（ロゴ・写真・図表の使い方＝/press・公開の CSV）、
取材・問い合わせの窓口（/press と同じ）、蓄電所マーケットの案内。
1本ごとの頁（/newsroom/<slug>・英語の本は /en/newsroom/<slug>）: 配信した本の全文（字のまま）・出典の書き方・関係する頁とデータ（CSV）・
配信先の頁・話題に合う蓄電所マーケットの入口（?src=newsroom）・報道の窓口。構造化データは NewsArticle。住所は配信の日・配信先・番号から決まり、動かない
（例 /newsroom/2026-12-04-prtimes-23）。記者・解説の書き手が、配信先でなく当社の頁を出典に張れるようにする（2026-12-06）。
  - 本文は scripts/data/newsroom/body/<id>.json に持つ（add が配信先の公開の頁を1回読んで取り出す。部品は scripts/newsroom_pages.py）。
  - 本文に載せない物（価格・単価・手数料・負担金の額・利回り・相場・関係者の名前と連絡先・住所・地番・座標・案件の番号と名前・
    取引の実績・先行買取 など）が1つでも当たった本は、頁にしない（一覧の行だけ・題のリンクは今までどおり配信先へ）。
    売上ラボの頁（--page）を指す本の、当社が計算した売上の額だけは通す（2026-12-30・条件は newsroom_pages.py の LAB_*。計算の元の Excel と PDF は今までどおり止める）。
  - 図は配信先の画像を使わない。本文が指す自社の頁の図がある本だけ --image で決める（無ければ図なし）。
載せるのは配信が済んだ本だけ（予約中・承認待ちの本を載せると、配信の前に題が出る＝解禁前の公開になる）。
書かない物: 価格・手数料・利回り・実績（成約件数・取扱高・取引先名）・先行買取・個別の案件名（O16-7・O16-19）。

■ 配信済みになった本を1行足す（毎営業日、配信の時刻を過ぎてから）
    python3 scripts/build_newsroom.py add --outlet valuepress \
        --url https://www.value-press.com/pressrelease/NNNNNN \
        --title "配信した題（配信先の頁の字のまま）" --page /research/2026-12
    python3 scripts/build_newsroom.py add --outlet prtimes \
        --url https://prtimes.jp/main/html/rd/p/00000000N.000195288.html \
        --title "…" --page https://dealroom.scix.co.jp/
  - PR TIMES の住所は prtimes.jp と prtimes.com のどちらでも受ける（2026-12-17 17:00 に prtimes.com へ移る。配信先の頁に出ている住所のまま渡す）。
  - --date は配信の日（省くと今日・日本時間）。今日より先の日は受け付けない。
  - add は配信先の住所を1回だけ読み、200 で、題がその頁に在るときだけ足す（まだ配信されていない本は 200 にならない）。
    同じ読みから本文を取り出し、載せない物の検査を通れば1本の頁も作る（通らなければ訳を出して、一覧の行だけ足す）。
    読めない所で足すときだけ --no-fetch（配信済みを自分の目で確かめてから。本文は取らない＝頁は後から body で作る）。
    この Mac から配信先につながらないときは、ブラウザで保存した配信先の頁を --html で渡す。
  - --file /手元の/道.xlsx（何本でも）は計算の元の Excel と PDF。newsroom/files/<slug>/ へ写し、頁の「計算の元のデータ」に出す（2026-12-24）。
    検査（scripts/newsroom_files.py）で落ちた物は付けずに、訳を1行出す（本そのものは足す）。後から付けるのは body --id <id> --file …。
  - --image /research/2026-12/f4.png は本文が指す自社の頁の図（リポジトリに在る画像だけ）。--market は話題に合う蓄電所マーケットの入口。
  - 英語で配信した本は --lang en（頁は /en/newsroom/<slug>）。同じ発表の日本語の本があれば --alt <その id> で対にする。
  - 同じ発表を2つの配信先で出した本（題がもう在る行と同じ・配信先が違う）は、後から足す方を自動で「一覧の行だけ」にする
    （nopage に訳を書き、その事を1行出す。同じ題・同じ本文の頁を2本にしない＝検索に同じ頁を2本出さない。2026-12-13）。
    先に足した本が頁にしない本（nopage）の時は、今までどおり（後から足す本の頁を作る）。
  - --page は関係する自社の頁（/research/2026-11・/column-x）か蓄電所マーケット（https://dealroom.scix.co.jp/…）。英語の頁は頁の hreflang から引く。
  - 足した後は git の枝で PR を出す（main へ直接 push しない）。作業域の台帳（~/.openclaw）はリポジトリから読まない。

■ もう一覧に在る本の頁を、後から作る・作り直す
    python3 scripts/build_newsroom.py body --missing              # 本文をまだ持っていない本を、配信先から1回ずつ読んで作る
    python3 scripts/build_newsroom.py body --id <id> --html a.html  # 1本だけ（保存した配信先の頁から）
    python3 scripts/build_newsroom.py body --missing --html-dir DIR # DIR/<id>.html を読む
  - 載せない物に当たった本は頁にせず、訳を出す。人が読んで頁にしないと決めた本は、releases.json のその本に "nopage": "訳" を書く。
    人が読んで載せない物ではないと確かめた言い回しだけ、
    body/<id>.json の "allow": [{"text": "本文の中の字", "why": "訳"}] に書いて通す（PR で人の目を通る）。

■ 「メディアでの紹介」に行を足す・直す・外す（2026-12-29 中島「媒体に掲載されていれば当社の記事のままでもいい」）
    python3 scripts/build_newsroom.py media-add --from rows.json          # まとめて（毎日の道具はこの形）
    python3 scripts/build_newsroom.py media-add --drop <id> …             # 消えた頁の行を外す（--from と一緒なら、外してから足す）
    python3 scripts/build_newsroom.py media-add --outlet "媒体の名前" --date 2026-12-10 --kind article \
        --url https://…（媒体の頁の住所） --title "題（媒体の頁の字のまま）" --release <元になった当社の発表の id>
  - 行は scripts/data/newsroom/media.json に持つ: id, date, outlet, title, url, release, lang（英語だけ）, allow, kind。
    kind は "article"（媒体の記者・編集部が書いた記事）か "carried"（当社の発表が、そのまま、または短く書き直されて載った掲載。発表を機械などで書き直して載せる Dellows News もこちら）。kind の無い行は article と読む。
    release は元の発表の id。編集部の記事で1つに決められない時だけ省ける。
  - rows.json は id の無い行の配列（id はこの命令が付ける）。媒体の頁は、探す側がもう読んで確かめた物として読み直さない。
    同じ住所の行がもう在れば、題か日が変わった時だけ書き換える（id は変えない）。受けなかった行は訳を1行ずつ出し、残りは足す。
    終わりに「足した N・直した N・外した N・受けなかった N」を1行ずつ出す。allow の付いた行は受けない（人が media.json に書く物）。
  - 1行だけの形は媒体の頁を1回だけ読み、200 で、題と当社の名前がその頁に在るときだけ足す。article は、元の発表の文がそのまま載った頁（転載）なら受けない
    （転載を「編集部の記事」と名乗らせない）。読めない頁は、保存した頁を --html で渡すか、確かめてから --no-fetch。英語の頁は --lang en。
  - article で、題に当社の発表の題がそのまま入っている行は、どの形でも受けない（それは carried）。
  - 頁に出すのは 媒体の名前・題・日付・種類の札・媒体の頁へのリンク・元の発表へのリンク だけ（本文・ロゴ・写真は写さない・要約しない）。
    媒体の名前の表記ゆれ・英語の頁での名前・全国紙と通信社の順は、下の OUTLET_NAMES の1つの表で決める。
  - 自社の頁と配信元（PR TIMES・ValuePress!）の頁は媒体として受けない。題と媒体の名前は、プレスリリースの本文と同じ「載せない物」の検査を通す
    （人が読んで載せない物ではないと確かめた言い回しだけ、その行の "allow": [{"text": …, "why": …}] に書いて通す）。
  - 編集部の記事は代表の頁（/nakashima ほか）にも出るので、行が変われば scripts/build_person.py も続けて書く（掲載だけの日は変わらない）。

    python3 scripts/build_newsroom.py            # 一覧の頁2本・1本ごとの頁・sitemap の行（lastmod）を書く
    python3 scripts/build_newsroom.py --check    # 書かずに、頁・構造化データ・sitemap がデータとずれていないか・載せない物が無いかを見る（あれば 1）

2026-11-23 中島「無意味なページよりも、受注・売上になるページをどんどん出して」（ValuePress!・PR TIMES の配信が続くので、記者が来る頁を1か所に）。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import argparse
import datetime
import html
import json
import os
import re
import sys
import unicodedata
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_ga_tag as ga_tag  # noqa: E402  GA の区画（全頁で同じ形）
from lab_name import link_name  # noqa: E402  「売上ラボ」へのリンクの字（題に残した探される言葉を外す）
import newsroom_files as NF  # noqa: E402  計算の元のファイル（Excel と PDF）の検査と置き場
import company_name  # noqa: E402  当社の英語の社名の綴りを1つにする（2026-12-31）
import eprx_credit  # noqa: E402  取引所（EPRX）の出典の字と免責事項
import xdefault  # noqa: E402  hreflang の x-default（言葉の対がある頁だけ）
import build_world_series as WS  # noqa: E402  連載「海外の蓄電池動向」の並び（/column-world-bess の頭）
import newsroom_pages as NP  # noqa: E402  1本ごとの頁（取り出し・載せない物の検査・頁）

DATA = os.path.join(ROOT, "scripts", "data", "newsroom", "releases.json")
BODY_DIR = os.path.join(ROOT, "scripts", "data", "newsroom", "body")   # 1本ごとの本文（<id>.json）
PAGE_DIRS = ("newsroom", "en/newsroom")                                # 1本ごとの頁の置き場（この台本だけが書く）
REC_KEYS = {"id", "date", "outlet", "url", "title", "page", "lang", "alt", "nopage", "head_title", "head_desc"}   # nopage＝1本の頁にしない訳（一覧の行だけ）・head_*＝検索の題と説明を配信の題と別にする本
BODY_KEYS = {"id", "source", "published", "posted", "modified", "title", "subtitle", "blocks", "image", "market", "allow", "files"}   # files＝計算の元の Excel と PDF（newsroom_files.py）
MEDIA = os.path.join(ROOT, "scripts", "data", "newsroom", "media.json")   # メディアでの紹介（当社の発表が載った媒体の頁の行）
MEDIA_KEYS = {"id", "date", "outlet", "title", "url", "release", "lang", "allow", "kind"}   # release＝元になった当社の発表の id・allow は本文と同じ形
MEDIA_KINDS = ("article", "carried")                                   # 編集部・記者の記事／当社の発表の掲載（無い行は article）
MEDIA_SHOW = 3                                                         # 媒体ごとの段で、畳まずに見せる行の数
# 媒体の名前の表（表記ゆれ・英語の頁での名前・並びの順は、ここ1か所）。
# (頁に出す名前, 英語の頁に出す名前, 段の住所の字, 段の組, ホスト, ほかの書き方)。
# 段の組＝1 全国紙と通信社（この表の順に頭へ並ぶ）・2 専門の媒体と地方の新聞・3 そのほか（ポータル・発表を書き直して載せる所）。
# 共同通信はホストを書かない（配信の会社「共同通信PRワイヤー」の頁を、通信社の名前で出さないため）。
# ホストが当たれば名前の書き方によらずその媒体に寄せる（1つのホストに別の媒体が同居する所は、ホストを書かずに名前で寄せる）。表に無い媒体は、行の名前のまま出る。
OUTLET_NAMES = (
    ("朝日新聞デジタル", "The Asahi Shimbun", "asahi", 1, ("asahi.com",), ("朝日新聞", "朝日新聞社", "asahi.com")),
    ("毎日新聞", "The Mainichi Shimbun", "mainichi", 1, ("mainichi.jp",), ("毎日新聞デジタル", "毎日新聞社")),
    ("読売新聞オンライン", "The Yomiuri Shimbun", "yomiuri", 1, ("yomiuri.co.jp",), ("読売新聞", "読売新聞社")),
    ("産経ニュース", "The Sankei Shimbun", "sankei", 1, ("sankei.com",), ("産経新聞", "産経新聞社")),
    ("日本経済新聞", "Nikkei", "nikkei", 1, ("nikkei.com",), ("日経新聞", "日経電子版", "日経")),
    ("時事ドットコム", "Jiji Press", "jiji", 1, ("jiji.com",), ("時事通信", "時事通信社", "時事ドットコムニュース")),
    ("共同通信", "Kyodo News", "kyodo", 1, (), ("共同通信社",)),
    ("環境ビジネスオンライン", "Kankyo Business Online", "kankyo-business", 2, ("kankyo-business.jp",), ("環境ビジネス",)),
    ("メガソーラービジネス plus（日経BP）", "Mega Solar Business plus (Nikkei BP)", "nikkeibp", 2, ("project.nikkeibp.co.jp",),
     ("日経BP", "メガソーラービジネス", "メガソーラービジネス plus", "日経BP メガソーラービジネス")),
    ("福島民報", "Fukushima Minpo", "minpo", 2, ("minpo.jp",), ("福島民報社",)),
    ("Infoseekニュース", "Infoseek News", "infoseek", 3, ("infoseek.co.jp",), ("Infoseek", "楽天Infoseekニュース")),
    ("エキサイトニュース", "Excite News", "excite", 3, ("excite.co.jp",), ("Excite", "エキサイト", "Exciteニュース")),
    ("ニコニコニュース", "Niconico News", "nicovideo", 3, ("news.nicovideo.jp",), ()),
    ("イザ！", "iza!", "iza", 3, ("iza.ne.jp",), ("iza", "イザ")),
    ("とれまがニュース", "Toremaga News", "toremaga", 3, ("toremaga.com",), ("とれまが",)),
    ("神戸新聞", "The Kobe Shimbun", "kobe-np", 2, ("kobe-np.co.jp",), ("神戸新聞NEXT", "神戸新聞社")),
    ("下野新聞", "Shimotsuke Shimbun", "shimotsuke", 2, ("shimotsuke.co.jp",), ("下野新聞社", "下野新聞デジタル")),
    ("ライブドアニュース", "livedoor News", "livedoor", 3, ("news.livedoor.com",), ("livedoor ニュース", "livedoor NEWS")),
    ("Mapionニュース", "Mapion News", "mapion", 3, ("mapion.co.jp",), ("Mapion", "マピオンニュース")),
    ("アットエス（静岡新聞SBS）", "@S (Shizuoka Shimbun SBS)", "at-s", 3, ("at-s.com",), ("アットエス",)),
    ("Dellows News", "Dellows News", "dellows", 3, ("news.dellows.jp",), ()),
)
MEDIA_OWN = ("サイエンスエックス", "ScienceX", "蓄電所マーケット")       # 記事の頁に在るはずの当社の名前（空白を詰めて見る）
MEDIA_NOT = ("scix.co.jp", "prtimes.jp", "prtimes.com", "value-press.com")   # 媒体として受けないホスト（自社・配信先＝発表そのものの頁）
MEDIA_REPRINT = 0.3                                                    # 元の発表の文がこの割合以上そのまま載っている頁は、転載と見る
IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".svg")
MAX_CSV = 6                                                            # 1本の頁に並べる CSV の本数
PARTS = os.path.join(ROOT, "scripts", "data", "guides", "_parts")   # 下の帯は柱の頁と同じ部品
SITEMAP = os.path.join(ROOT, "sitemap.xml")
BASE = "https://www.scix.co.jp"
MARKET_HOSTS = ("https://dealroom.scix.co.jp",)
MARKET_EN = {"https://dealroom.scix.co.jp/": "https://dealroom.scix.co.jp/en"}   # 蓄電所マーケットの入口の英語
# 配信先: 名前・配信後の住所の頭
OUTLETS = {"valuepress": ("ValuePress!", re.compile(r"https://www\.value-press\.com/pressrelease/\d+")),
           "prtimes": ("PR TIMES", re.compile(r"https://prtimes\.(?:jp|com)/main/html/rd/p/\d+\.\d+\.html"))}
# PR TIMES は 2026-12-17 17:00 に prtimes.jp → prtimes.com へ移る（公式の知らせ。古い住所は新しい住所へ恒久の転送）。
# 受けるホストはこの2つの完全一致だけ。同じ本を2つのホストの住所で二重に載せないよう、重なりは url_key（ホストをそろえた住所）で見る。
OUTLET_HOST_ALIASES = {"https://prtimes.com/": "https://prtimes.jp/"}


def url_key(url: str) -> str:
    """配信後の住所の重なりを見る時の鍵（配信先がホストを移しても、同じ本は同じ鍵）。"""
    for new, old in OUTLET_HOST_ALIASES.items():
        if url.startswith(new):
            return old + url[len(new):]
    return url


ORG_ID = BASE + "/#organization"
LI_COMPANY = "https://www.linkedin.com/company/sciencex-jp/"   # 会社の LinkedIn の頁（Organization の sameAs）
YT_CHANNEL = "https://www.youtube.com/channel/UCH9WUVm8V2zsMc8s9WS2OYg"   # 会社の YouTube チャンネル（解説動画。Organization の sameAs と窓口の一行）
SITE_ID = BASE + "/#website"
PATHS = {"ja": "/newsroom", "en": "/en/newsroom"}
FILES = {"ja": "newsroom.html", "en": "en/newsroom.html"}
# 素材に書かない語（価格・手数料・利回り・実績・先行買取・比べの語・投資をすすめる語）。市場の公表価格（落札価格など）は書いてよい
NG = re.compile(r"手数料|利回り|IRR|成約|取扱高|取扱件数|先行買取|仕入|販売価格|売値|日本最大|業界初|No\.?\s?1|唯一|もうか|儲か|お得|確実|"
                r"commission|brokerage fee|yield|track record|largest in Japan|first in the industry|guaranteed", re.I)

FONT = "https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600..800&display=swap"

L = {
    "ja": dict(
        html_lang="ja", hreflang="ja", og_locale="ja_JP", og_img="/img/ogp-m.png", home=("ホーム", "/"),
        title="報道資料室｜プレスリリース・会社概要・取材窓口｜サイエンスエックス",
        desc=("サイエンスエックスの報道資料室。プレスリリースの一覧（蓄電所の市場ノートなど）、会社概要と代表の略歴、"
              "ロゴ・写真と図表・データ（CSV）の使い方、取材・問い合わせの窓口を1か所にまとめています。"),
        h1="報道資料室", label="記者・編集者の方へ",
        lead="サイエンスエックスのプレスリリース、会社概要、図表とデータの使い方、取材の窓口を、このページにまとめました。",
        toc=[("releases", "プレスリリース"), ("company", "会社概要"), ("profile", "代表の略歴"), ("assets", "使える素材"),
             ("contact", "取材・問い合わせの窓口"), ("market", "蓄電所マーケット")],
        rel_h="プレスリリース", rel_lead="配信したものを、新しいものから並べています。題を押すと、全文のページが開きます（配信先の ValuePress!・PR TIMES のページへのリンクも残しています）。",
        read="{}で読む ↗", related="関係するページを見る →", ja_only="", en_only="英語", list_name="サイエンスエックスのプレスリリース",
        none="まだありません。",
        med_h="メディアでの紹介",
        med_lead="「編集部の記事」は、当社の発表をもとに媒体が書いた記事です。「当社の発表の掲載」は、当社の発表が、そのまま、または短く直して載ったページです。題を押すと、媒体のページが開きます。",
        med_top="当社の発表が載った媒体", med_kind={"article": "編集部の記事", "carried": "当社の発表の掲載"}, med_n={"article": "編集部の記事 {}本", "carried": "当社の発表の掲載 {}本"}, med_last="最新 {}",
        med_more="ほか{}本を見る", med_src="元の発表 →", med_src_en="元の発表 →", med_lang={"ja": "", "en": "英語"},
        co_h="会社概要", co_more=("会社案内を見る →", "/company"),
        co_rows=[
            ("商号", "サイエンスエックス株式会社（Science X Inc.）"),
            ("所在地", "〒103-0016 東京都中央区日本橋小網町8-2 BIZMARKS日本橋茅場町"),
            ("代表者", "代表取締役 中島 晋也（工学博士）"),
            ("設立", "2021年"),
            ("資本金", "900万円"),
            ("事業内容", "系統用蓄電池（蓄電所）の案件の売買と、売買の場「蓄電所マーケット」の運営<br>系統用蓄電池の見極め・組成・運用設計<br>案件の権利譲渡／実物資産投資の組成支援"),
            ("役員", "代表取締役 中島 晋也（工学博士）<br>取締役 CTO 大井 俊夫（元 昭和電工（現 レゾナック）取締役）<br>取締役 CFO 唐澤 佳長（元 帝人 代表取締役副社長）"),
            ("法人番号", '6010001215846（<a href="https://info.gbiz.go.jp/hojin/ichiran?hojinBango=6010001215846" rel="noopener">国のgBizINFOで確認する</a>）'),
            ("連絡先", 'TEL <a href="tel:0366913484">03-6691-3484</a>　MAIL <a href="mailto:s@scix.co.jp">s@scix.co.jp</a>'),
        ],
        co_lead="系統用蓄電池に特化し、案件の売買を行う会社です。特定のメーカー・EPCと資本関係はありません。",
        pf_h="代表の略歴", pf_name="中島 晋也（工学博士）　代表取締役", pf_more=("略歴の全文と研究業績を見る →", "/company#profile"),
        pf_page=("中島 晋也のページ（話せること・作っている数字・媒体の記事）を見る →", "/nakashima"),
        pf_rows=[
            ("1988年", "進化製薬株式会社 入社（研究員／医薬品の品質管理・薬事申請・製剤研究）"),
            ("1991年", "西川計測株式会社 入社（横河電機／ヒューレット・パッカードの代理店として計測器・分析装置・プラント制御システムを扱う専門商社。化学分析システム・LIMSの開発、GC/MS分析ソリューションの設計に27年間従事）"),
            ("2010年", "熊本県立大学大学院 環境共生学研究科 博士後期課程 入学（2013年 単位取得）"),
            ("2014年", "博士（工学）取得（長崎総合科学大学）"),
            ("2021年", "東京家政大学 講師（化学）就任（5年間）"),
            ("2021年", "サイエンスエックス株式会社 設立、代表取締役 就任（現任）。バイオガスシステムを国内3箇所に導入"),
        ],
        as_h="使える素材", as_lead="記事の数値・図表は、出典を明記すれば許諾の連絡なしにお使いいただけます。出典の書き方・使える範囲・図の埋め込みコードは、引用・転載ガイドにまとめています。",
        as_press=("引用・転載ガイド（出典の書き方・図表・埋め込みコード）を見る →", "/press"),
        as_yt=("解説動画（YouTube チャンネル）を見る ↗", YT_CHANNEL),
        as_logo_h="ロゴと写真",
        as_logo=[("/img/logo-white.png", "ロゴ（白・透過 PNG。紺や濃い背景でお使いください）"),
                 ("/img/apple-touch-icon.png", "正方形のマーク（PNG）"),
                 ("/img/nakashima.png", "代表 中島 晋也の写真（PNG）")],
        as_data_h="データ（CSV）",
        as_data=[("蓄電所の市場データ", "/research/data", [
                    ("/research/data/jepx-spot-monthly.csv", "卸電力（JEPX）のエリア別の月平均と値差（月×エリア・全指標）"),
                    ("/research/data/capacity-main-auction.csv", "容量市場（OCCTO）メインオークションのエリアプライス"),
                    ("/research/data/long-term-decarbonization-auction.csv", "長期脱炭素電源オークションの約定容量")]),
                 ("系統用蓄電池の売り案件 市場データ", "/market-data", [
                    ("/files/market-data/market-data-summary.csv", "集計（管内別・電圧区分・連系の見込みなど）"),
                    ("/files/market-data/market-data-weekly.csv", "販売中の件数と規模の、週ごとの推移")])],
        ct_h="取材・問い合わせの窓口", ct_lead="次のご依頼をお受けします。",
        ct_items=["記事の元データの説明、図表の元の数表、必要な形（表のみ・エリア別の抜粋など）への整形",
                  "系統用蓄電池の制度・市場・売買についての取材と、媒体向けの寄稿",
                  'データ記事の更新のお知らせ（<a href="/feed.xml">RSS</a>）'],
        ct_who="サイエンスエックス株式会社　代表取締役 中島 晋也（工学博士）",
        ct_line='MAIL: <a href="mailto:s@scix.co.jp">s@scix.co.jp</a> ／ TEL: <a href="tel:0366913484">03-6691-3484</a>',
        ct_form=("お問い合わせフォームから送る →", "/contact?intent=proposal"),
        mk_h="蓄電所マーケット",
        mk_text="売り案件そのものは、蓄電所マーケットで登録なしで一覧できます（価格と資料は無料の登録のあと）。",
        mk_btn=("蓄電所マーケットで案件を見る", "https://dealroom.scix.co.jp/"),
        updated="最終更新",
    ),
    "en": dict(
        html_lang="en", hreflang="en", og_locale="en_US", og_img="/img/ogp-m-en.png", home=("Home", "/en"),
        title="Newsroom | Press Releases, Company Facts, Contact | ScienceX",
        desc=("ScienceX newsroom: press releases, company facts, the founder's profile, logos, photos, charts and data (CSV), "
              "and the contact for interviews and media."),
        h1="Newsroom", label="For journalists and editors",
        lead="Press releases from ScienceX, company facts, how to use our charts and data, and the contact for interviews, all on one page.",
        toc=[("releases", "Press releases"), ("company", "Company facts"), ("profile", "Founder profile"), ("assets", "Media assets"),
             ("contact", "Media contact"), ("market", "Chikudensho Market")],
        rel_h="Press releases", rel_lead="Releases we have distributed, newest first. Our press releases are in Japanese; each title opens the full text on this site, and the link to the distribution service's page (ValuePress! or PR TIMES) stays in each row.",
        read="Read on {} (Japanese) ↗", read_en="Read on {} ↗", related="Related page →", ja_only="In Japanese", en_only="",
        none="None yet.",
        med_h="In the media",
        med_lead="“Outlet's article” means the outlet wrote it from our release. “Our release, carried” means the page carries our release, in full or in a shortened form. Each title opens the page on the outlet's site.",
        med_top="Outlets that have carried our releases", med_kind={"article": "Outlet's article", "carried": "Our release, carried"}, med_n={"article": "{} written by the outlet", "carried": "{} carrying our release"}, med_last="Latest: {}",
        med_more="Show {} more", med_src="Our release (Japanese) →", med_src_en="Our release →", med_lang={"ja": "Japanese", "en": ""},
        list_name="Press releases from ScienceX",
        co_h="Company facts", co_more=("See the company page →", "/en/company"),
        co_rows=[
            ("Company name", "Science X Inc. (サイエンスエックス株式会社)"),
            ("Address", "BIZMARKS Nihonbashi Kayabacho 801, 8-2 Nihonbashi Koamicho, Chuo-ku, Tokyo 103-0016, Japan"),
            ("Representative", "Shinya Nakashima, Ph.D. (Eng.), Representative Director"),
            ("Founded", "2021"),
            ("Capital", "¥9 million"),
            ("Business", "Buying and selling grid-scale battery storage (BESS) projects in Japan, and operating Chikudensho Market<br>Grid-scale battery storage: project screening, structuring and operation planning<br>Transfer of rights in confirmed projects; support in structuring real-asset investment"),
            ("Officers", "Representative Director: Shinya Nakashima, Ph.D. (Eng.)<br>Director, CTO: Toshio Oi (Former Director, Showa Denko K.K. (now Resonac))<br>Director, CFO: Yoshinaga Karasawa (Former Representative Director and Executive Vice President, Teijin Limited)"),
            ("Corporate Number", '6010001215846 (<a href="https://info.gbiz.go.jp/hojin/ichiran?hojinBango=6010001215846" rel="noopener">check it on gBizINFO</a>)'),
            ("Contact", 'Phone <a href="tel:+81366913484">+81 3 6691 3484</a>　Email <a href="mailto:s@scix.co.jp">s@scix.co.jp</a>'),
        ],
        co_lead="We focus on grid-scale battery storage, buying and selling projects. We have no capital ties to any manufacturer or EPC.",
        pf_h="Founder profile", pf_name="Shinya Nakashima, Ph.D. (Eng.), Representative Director",
        pf_more=("Full profile and research output →", "/en/company#profile"),
        pf_page=("Shinya Nakashima's page (topics, data he publishes, media coverage) →", "/en/nakashima"),
        pf_rows=[
            ("1988", "Joined Shinka Pharmaceutical Co., Ltd. as a researcher (pharmaceutical quality control, regulatory submissions and formulation research)"),
            ("1991", "Joined Nishikawa Keisoku Co., Ltd., a specialist trading firm and distributor for Yokogawa Electric and Hewlett-Packard covering measuring instruments, analytical equipment and plant control systems; worked there for 27 years on developing chemical analysis systems and LIMS and designing GC/MS analysis solutions"),
            ("2010", "Entered the doctoral program at the Graduate School of the Prefectural University of Kumamoto (completed the coursework in 2013)"),
            ("2014", "Awarded a Ph.D. in Engineering by the Nagasaki Institute of Applied Science"),
            ("2021", "Appointed Lecturer in Chemistry, Tokyo Kasei University (five years)"),
            ("2021", "Founded Science X Inc. and became its Representative Director (current). Biogas systems installed at three sites in Japan"),
        ],
        as_h="Media assets", as_lead="Figures and charts in our articles may be used without asking permission, as long as you credit the source. How to cite, what you may use and the embed code for charts are in our Citation & Press Guide.",
        as_press=("See the Citation & Press Guide (how to cite, charts, embed code) →", "/en/press"),
        as_yt=("Explainer videos on the ScienceX YouTube channel (Japanese) ↗", YT_CHANNEL),
        as_logo_h="Logo and photo",
        as_logo=[("/img/logo-white.png", "Logo (white, transparent PNG; for use on navy or dark backgrounds)"),
                 ("/img/apple-touch-icon.png", "Square mark (PNG)"),
                 ("/img/nakashima.png", "Photo of Shinya Nakashima, Representative Director (PNG)")],
        as_data_h="Data (CSV)",
        as_data=[("Battery Storage Market Data", "/en/research/data", [
                    ("/en/research/data/jepx-spot-monthly.csv", "Wholesale electricity (JEPX): monthly averages and spreads by area (month × area, all measures)"),
                    ("/en/research/data/capacity-main-auction.csv", "Capacity market (OCCTO): main auction area prices"),
                    ("/en/research/data/long-term-decarbonization-auction.csv", "Long-Term Decarbonization Power Source Auction: contracted capacity")]),
                 ("Japan BESS Projects for Sale: Market Data", "/en/market-data", [
                    ("/files/market-data/market-data-summary-en.csv", "Summary tables (by grid area, voltage class, expected grid connection and more)"),
                    ("/files/market-data/market-data-weekly-en.csv", "Weekly figures for listed projects")])],
        ct_h="Media contact", ct_lead="We respond to the following.",
        ct_items=["Explaining the source data of an article, and shaping the underlying tables of the charts into the form you need (tables only, an excerpt by area, and so on)",
                  "Interviews on the rules, markets and transactions of grid-scale battery storage, and contributions for media",
                  'Notice of updates to the data articles (<a href="/feed.xml">RSS</a>)'],
        ct_who="Science X Inc.　Shinya Nakashima, Ph.D. (Eng.), Representative Director",
        ct_line='MAIL: <a href="mailto:s@scix.co.jp">s@scix.co.jp</a> / TEL: <a href="tel:+81366913484">+81 3 6691 3484</a>',
        ct_form=("Send us a message →", "/en/contact"),
        mk_h="Chikudensho Market",
        mk_text="The projects themselves are listed at Chikudensho Market, without registration (prices and documents after free registration).",
        mk_btn=("Browse projects at Chikudensho Market", "https://dealroom.scix.co.jp/en"),
        updated="Last updated",
    ),
}

CSS = """:root{--navy:#1F2A48;--navy-light:#2D3A5C;--gold:#C49A3C;--green:#1A7A4C;--white:#fff;--off-white:#F5F5F3;--text:#1F2A48;--text-2:#555555;--text-3:#8C8C8C;--border:#E6E6E6;--sans:'Noto Sans JP',sans-serif;--serif:'Noto Sans JP',sans-serif}
*{margin:0;padding:0;box-sizing:border-box}html{font-size:16px;scroll-behavior:smooth}
body{font-family:var(--sans);color:var(--text);background:var(--white);line-height:1.9;-webkit-font-smoothing:antialiased;overflow-x:hidden}
.container{max-width:1100px;margin:0 auto;padding:0 24px}
.section-label{font-size:.78rem;font-weight:700;letter-spacing:.08em;color:var(--gold);margin-bottom:12px}
.hero{padding:64px 0 40px;background:linear-gradient(160deg,var(--white) 0%,var(--off-white) 60%,#EEEEEC 100%)}
.hero h1{font-family:var(--serif);font-size:clamp(1.5rem,3.4vw,2.2rem);font-weight:700;color:var(--navy);line-height:1.5;margin-bottom:16px}
.hero p{font-size:.95rem;color:var(--text-2);max-width:760px}
.nr-toc{list-style:none;display:flex;flex-wrap:wrap;gap:8px 10px;margin:22px 0 0;padding:0;max-width:760px}
.nr-toc a{display:inline-block;padding:6px 14px;border:1px solid var(--border);border-radius:999px;background:#fff;font-size:.84rem;color:var(--navy);text-decoration:none}
.nr-toc a:hover{border-color:var(--gold)}
section.md{padding:40px 0;border-top:1px solid var(--border);scroll-margin-top:72px}
h2.md-h{font-family:var(--serif);font-size:1.25rem;font-weight:700;color:var(--navy);margin-bottom:10px}
h3.md-s{font-size:1rem;font-weight:700;color:var(--navy);margin:22px 0 8px}
.md-lead{font-size:.92rem;color:var(--text-2);margin-bottom:18px;max-width:760px}
.md-more{margin-top:14px;font-size:.9rem}.md-more a,.md-body a{color:var(--navy);text-decoration:none;border-bottom:1px solid var(--gold)}
.md-body{max-width:860px}
.nr-list{list-style:none;padding:0;margin:0;border-top:1px solid var(--border);max-width:860px}
.nr-list>li{padding:20px 0;border-bottom:1px solid var(--border)}
.nr-meta{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;font-size:.84rem;color:var(--text-3)}
.nr-kind{display:inline-block;padding:2px 10px;border-radius:999px;background:#EEF2FA;color:#1E3A8A;font-size:.76rem;font-weight:700}
.nr-lang{font-size:.76rem;color:var(--text-3)}
a.nr-t{display:inline-block;margin-top:6px;font-size:1.1rem;font-weight:700;color:var(--navy);text-decoration:none;border-bottom:1px solid var(--gold);line-height:1.6}
.nr-links{margin-top:10px;font-size:.88rem;display:flex;flex-wrap:wrap;gap:6px 22px}.nr-links a{color:var(--navy);text-decoration:none;border-bottom:1px solid var(--gold)}
table.nr-t{border-collapse:collapse;font-size:.9rem;max-width:860px;width:100%}
.nr-t th,.nr-t td{border-bottom:1px solid var(--border);padding:9px 12px;text-align:left;vertical-align:top;line-height:1.8}
.nr-t th{color:var(--text-2);font-weight:500;background:var(--off-white);width:9em;white-space:nowrap}
.nr-t td a{color:var(--navy);text-decoration:none;border-bottom:1px solid var(--gold)}
.nr-pf-name{font-weight:700;color:var(--navy);margin-bottom:8px}
.nr-dl{list-style:none;padding:0;margin:0 0 6px;max-width:860px}.nr-dl li{padding:8px 0;border-bottom:1px solid var(--border);font-size:.9rem}
.nr-dl a{color:var(--navy);font-weight:600;text-decoration:none;border-bottom:1px solid var(--gold)}
.nr-sub{list-style:none;padding:0 0 0 1.1em;margin:6px 0 0}.nr-sub li{padding:3px 0;border:0;font-size:.86rem}.nr-sub a{font-weight:500}
.nr-ct{max-width:860px;background:var(--off-white);border:1px solid var(--border);border-radius:8px;padding:16px 20px;font-size:.92rem}
.nr-ct ul{padding-left:1.3em;margin:6px 0 12px}.nr-ct li{margin:4px 0}.nr-ct a{color:var(--navy);text-decoration:none;border-bottom:1px solid var(--gold)}
.rs-mk{max-width:1100px;margin:0;padding:20px 24px;background:#F3F6FD;border:1.5px solid #D2DCF2;border-radius:18px;display:flex;flex-wrap:wrap;align-items:center;gap:12px 24px}
.rs-mk p{flex:1 1 320px;font-size:.92rem;line-height:1.85;color:#24304A;margin:0}
.rs-mk a.rs-btn{display:inline-flex;align-items:center;justify-content:center;padding:13px 26px;background:#D4610A;color:#fff;font-weight:900;font-size:.95rem;border:0;border-radius:999px;text-decoration:none;box-shadow:0 6px 16px rgba(212,97,10,.30);white-space:nowrap}
.rs-mk a.rs-btn:hover{background:#EF7A1A;color:#fff}
.nr-upd{font-size:.82rem;color:var(--text-3);margin-top:22px}
@media(max-width:640px){.hero{padding:48px 0 32px}.nr-t th{width:auto;white-space:normal}.nr-t th,.nr-t td{display:block;border-bottom:0;padding:6px 10px}.nr-t tr{display:block;border-bottom:1px solid var(--border)}.rs-mk{padding:18px}.rs-mk a.rs-btn{width:100%;white-space:normal;text-align:center;line-height:1.5;padding:13px 16px}}
"""


# 「メディアでの紹介」の段だけの見た目（一覧の頁2本にだけ入れる。1本ごとの頁と代表の頁は CSS だけを使う）
MO_CSS = """.mo-top{list-style:none;margin:0 0 10px;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
.mo-top li{min-width:0}
html body .md-body .mo-top a,html body .md-body .mo-top a *{text-decoration:none!important}
html body .md-body .mo li a{border-bottom:0!important}
.md-body .mo-top a{display:block;height:100%;padding:14px 16px;border:1px solid var(--border);border-radius:14px;background:#fff;color:var(--navy);text-decoration:none}
.md-body .mo-top a:hover{border-color:#7EA2EE;background:#F6F9FF}.md-body .mo-top a:focus-visible{outline:3px solid #C2560A;outline-offset:2px}
.mo-top b{display:block;font-size:1.22rem;font-weight:800;line-height:1.4;overflow-wrap:anywhere}
.mo-top span{display:block;margin-top:4px;font-size:.78rem;line-height:1.6;color:var(--text-2)}
.mo{padding-top:26px;scroll-margin-top:72px}
.mo h4{font-size:1.12rem;font-weight:800;line-height:1.5;color:var(--navy);overflow-wrap:anywhere}
.mo h4 small{display:inline-block;margin-right:10px;font-size:.78rem;font-weight:500;color:var(--text-2)}
.mo ul{list-style:none;margin:6px 0 0;padding:0;border-top:1px solid var(--border)}
.mo li{padding:10px 0;border-bottom:1px solid var(--border);font-size:.92rem;line-height:1.7;overflow-wrap:anywhere}
.mo time{margin-right:10px;font-size:.8rem;color:var(--text-2)}
.mo li time+a{margin-right:10px}.mo li i{display:inline-block;margin-right:10px;font-style:normal;font-size:.74rem;color:var(--text-2)}
.mo li a+i+a{font-size:.8rem;white-space:nowrap}
.mo summary{display:inline-flex;align-items:center;min-height:44px;font-size:.88rem;font-weight:700;color:#1D4ED8;cursor:pointer}.mo details ul{margin-top:0}
@media(max-width:640px){.mo-top{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.md-body .mo-top a{padding:12px}.mo-top b{font-size:1.06rem}.mo li time{display:block}.mo li time+a{display:block;margin-right:0}}
"""


# ---------------------------------------------------------------- 読み書き

def load() -> dict:
    return json.load(open(DATA, encoding="utf-8"))


def save(d: dict) -> None:
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
        f.write("\n")


def load_media() -> dict:
    """メディアでの紹介の行（ファイルが無ければ空）。"""
    if not os.path.isfile(MEDIA):
        return {"items": []}
    return json.load(open(MEDIA, encoding="utf-8"))


def save_media(m: dict) -> None:
    with open(MEDIA, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
        f.write("\n")


def today_jst() -> str:
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()


def page_file(path: str) -> str | None:
    """自社の頁の住所（/research/2026-11・/column-x）を、リポジトリのファイルにする。無ければ None。"""
    p = path.split("#")[0].strip("/")
    for c in ([p + ".html", p + "/index.html"] if p else ["index.html"]):
        if os.path.isfile(os.path.join(ROOT, c)):
            return os.path.join(ROOT, c)
    return None


def is_local(path: str) -> bool:
    return path.startswith("/") and not path.startswith("//")


def squash(s: str) -> str:
    return re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", " ", s)))


def lang_of(r: dict) -> str:
    return "en" if r.get("lang") == "en" else "ja"


def body_path(rid: str) -> str:
    return os.path.join(BODY_DIR, rid + ".json")


def load_body(rid: str) -> dict | None:
    """1本の本文（無ければ None＝その本は一覧の行だけ）。"""
    p = body_path(rid)
    return json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else None


def save_body(b: dict) -> None:
    os.makedirs(BODY_DIR, exist_ok=True)
    with open(body_path(b["id"]), "w", encoding="utf-8") as f:
        json.dump(b, f, ensure_ascii=False, indent=1)
        f.write("\n")


def has_page(r: dict) -> bool:
    return os.path.isfile(body_path(r["id"]))


SAME_TITLE = "同じ題の本がもう在る（{}）。同じ発表を2つの配信先で出した本の頁は、先に足した1本だけにする"


def same_title_row(d: dict, rec: dict) -> dict | None:
    """もう在る行のうち、題が rec と同じで、頁になる（頁にしないと決めていない）本。無ければ None。
    同じ発表を ValuePress! と PR TIMES の両方で出した時に、後から足す方を一覧の行だけにするために見る。"""
    key = squash(rec.get("title", ""))
    for r in d.get("releases", []):
        if r is not rec and r.get("id") != rec.get("id") and not r.get("nopage") and key and squash(r.get("title", "")) == key:
            return r
    return None


def same_title_pages(d: dict, has=None) -> list:
    """1本ごとの頁どうしで、題が重なる組の訳（同じ題・同じ説明の頁を2本置かない）。has は「その本に頁があるか」（省くと本文の有無）。"""
    has = has or has_page
    out, seen = [], {}
    for r in d.get("releases", []):
        if not r.get("id") or r.get("nopage") or not has(r):
            continue
        key = squash(r.get("title", ""))
        if key in seen:
            out.append(f"{r['id']}: 1本の頁の題が {seen[key]} と重なる（同じ発表を2つの配信先で出した本は、片方に nopage の訳を書いて body を外す）")
        else:
            seen[key] = r["id"]
    return out


def png_size(path: str):
    """PNG の幅と高さ（PNG でなければ None）。"""
    import struct
    with open(path, "rb") as f:
        h = f.read(24)
    if len(h) < 24 or h[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", h[16:24])


def image_of(src: str, page: str = "") -> dict:
    """本文が指す自社の頁の図（リポジトリに在る画像）を、頁に出す形にする。使えなければ SystemExit。"""
    if not (is_local(src) and src.lower().endswith(IMG_EXT) and os.path.isfile(os.path.join(ROOT, src.lstrip("/")))):
        raise SystemExit(f"--image はリポジトリに在る自社の画像（/…{'・'.join(IMG_EXT)}）だけ: {src}")
    size = png_size(os.path.join(ROOT, src.lstrip("/")))
    if not size:
        raise SystemExit(f"--image は PNG だけ（幅と高さを読む）: {src}")
    out = {"src": src, "w": size[0], "h": size[1]}
    if page:
        out["page"] = page
    return out


_REDIRECTS = None


def local_ok(href: str) -> bool:
    """本文の中の自社の住所（/…）が、頁かファイルか vercel.json の転送に当たるか。"""
    global _REDIRECTS
    path = href.split("#")[0].split("?")[0]
    if page_file(path) or os.path.isfile(os.path.join(ROOT, path.lstrip("/"))):
        return True
    if _REDIRECTS is None:
        try:
            _REDIRECTS = [r.get("source", "") for r in json.load(open(os.path.join(ROOT, "vercel.json"), encoding="utf-8")).get("redirects", [])]
        except (OSError, ValueError):
            _REDIRECTS = []
    for src in _REDIRECTS:
        head = re.split(r"[:(*]", src)[0]
        if src == path or (head != src and head not in ("", "/") and path.startswith(head)):
            return True
    return False


# ---------------------------------------------------------------- 点検

def problems(d: dict, today: str | None = None) -> list:
    today = today or today_jst()
    out = []
    ids, urls = set(), set()
    for r in d.get("releases", []):
        rid = r.get("id", "")
        if set(r) - REC_KEYS:
            out.append(f"{rid}: 持たない欄がある: {sorted(set(r) - REC_KEYS)}")
        if r.get("lang", "ja") not in ("ja", "en"):
            out.append(f"{rid}: lang は ja か en")
        if not re.fullmatch(r"\d{4}-\d\d-\d\d-[a-z0-9-]+", rid):
            out.append(f"id の形が違う: {rid!r}")
        if rid in ids:
            out.append(f"id が重なる: {rid}")
        ids.add(rid)
        date = r.get("date", "")
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", date):
            out.append(f"{rid}: date の形が違う")
        elif date > today:
            out.append(f"{rid}: 配信の日 {date} が今日より先（配信の前の本は載せない）")
        outlet, url = r.get("outlet"), r.get("url", "")
        if outlet not in OUTLETS:
            out.append(f"{rid}: outlet は {sorted(OUTLETS)} のどれか")
        elif not OUTLETS[outlet][1].fullmatch(url):
            out.append(f"{rid}: url が {OUTLETS[outlet][0]} の配信後の住所の形でない: {url}")
        if url_key(url) in urls:
            out.append(f"{rid}: url が重なる: {url}")
        urls.add(url_key(url))
        title, page = r.get("title", ""), r.get("page", "")
        if not title:
            out.append(f"{rid}: title が要る")
        m = NG.search(title)
        if m:
            out.append(f"{rid}: 書かない語「{m.group(0)}」: {title[:40]}")
        if not page:
            out.append(f"{rid}: page（関係する自社の頁）が要る")
        elif is_local(page):
            if not page_file(page):
                out.append(f"{rid}: 頁のファイルが無い: {page}")
        elif not page.startswith(MARKET_HOSTS):
            out.append(f"{rid}: page は自社の頁（/…）か蓄電所マーケットだけ: {page}")
    by_id = {r.get("id"): r for r in d.get("releases", [])}
    slugs = {}
    for r in d.get("releases", []):
        if r.get("outlet") in OUTLETS and OUTLETS[r["outlet"]][1].fullmatch(r.get("url", "")) and re.fullmatch(r"\d{4}-\d\d-\d\d", r.get("date", "")):
            path = NP.page_path(r)
            if path in slugs:
                out.append(f"{r['id']}: 頁の住所が {slugs[path]} と重なる: {path}")
            slugs[path] = r["id"]
        alt = r.get("alt")
        if alt is not None:
            o = by_id.get(alt)
            if not o or lang_of(o) == lang_of(r) or o.get("alt") != r.get("id"):
                out.append(f"{r.get('id')}: alt は、別の言葉の本の id を互いに指す（{alt}）")
    out += body_file_problems(d)
    out += same_title_pages(d)
    return out


def body_problems_for(b: dict, r: dict) -> list:
    """本文1本の点検: 一覧の本と合うか・載せない物が無いか・リンクと図が自社の物か。"""
    out = []
    if set(b) - BODY_KEYS:
        out.append(f"持たない欄がある: {sorted(set(b) - BODY_KEYS)}")
    if b.get("id") != r.get("id") or b.get("source") != r.get("url"):
        out.append("id・source が一覧の本と合わない")
    if squash(b.get("title", "")) != squash(r.get("title", "")):
        out.append("題が一覧の題と合わない（配信先の頁の字のまま）")
    if not any(x.get("t") == "p" for x in b.get("blocks", [])):
        out.append("本文の段が無い")
    for x in b.get("blocks", []):
        if x.get("t") not in ("p", "h", "fig") or (x["t"] != "fig" and not x.get("runs")):
            out.append(f"段の形が違う: {str(x)[:40]}")
            return out
    pub = b.get("published", "")
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+09:00", pub):
        out.append("published は日本時間の ISO の形（2026-12-04T14:00:02+09:00）")
    elif pub[:10] != r.get("date"):
        out.append(f"published の日が、一覧の配信の日 {r.get('date')} と違う")
    for k in ("posted", "modified"):
        v = b.get(k)
        if (k == "posted" or v is not None) and not re.fullmatch(r"\d{4}-\d\d-\d\d", v or ""):
            out.append(f"{k} は YYYY-MM-DD")
    if re.fullmatch(r"\d{4}-\d\d-\d\d", b.get("posted") or "") and b["posted"] < (r.get("date") or ""):
        out.append("posted が配信の日より前")
    for why in NP.body_problems(b, r.get("page")):
        out.append(f"載せない物: {why}")
    for x in b.get("blocks", []):
        for run in x.get("runs", []) if x.get("t") != "fig" else []:
            if isinstance(run, str):
                continue
            href = run.get("href", "")
            if is_local(href):
                if not local_ok(href):
                    out.append(f"本文のリンクの先が無い: {href}")
            elif not href.startswith(("https://", "http://")):
                out.append(f"リンクの形が違う: {href[:60]}")
            elif any(h in href for h in ("value-press.com/bin/", "//prtimes.jp/", "//prtimes.com/", "prcdn.freetls")):
                out.append(f"配信先の数え口・配信先の中のリンクが残っている: {href[:80]}")
            elif href.startswith(MARKET_HOSTS):
                if "src=" + NP.MARKET_SRC not in href or "utm_" in href:
                    out.append(f"蓄電所マーケット行きのリンクは ?src={NP.MARKET_SRC} だけを付ける: {href[:80]}")
            elif re.search(r"[?&]utm_[a-z]+=", href):
                out.append(f"リンクに計測の印が残っている: {href[:80]}")
    img = b.get("image")
    if img is not None:
        f = os.path.join(ROOT, str(img.get("src", "")).lstrip("/"))
        if not (is_local(str(img.get("src", ""))) and os.path.isfile(f) and png_size(f) == (img.get("w"), img.get("h"))):
            out.append("image はリポジトリに在る自社の PNG と、その幅・高さ")
        if img.get("page") and not (is_local(img["page"]) and page_file(img["page"])):
            out.append("image.page は自社の頁")
    if b.get("market") is not None and not str(b["market"]).startswith(MARKET_HOSTS[0] + "/"):
        out.append("market は蓄電所マーケットの住所")
    return out


def body_file_problems(d: dict) -> list:
    """1本ごとの本文（body/<id>.json）の全部を点検する。"""
    out, hrefs = [], []
    by_id = {r.get("id"): r for r in d.get("releases", [])}
    names = sorted(os.listdir(BODY_DIR)) if os.path.isdir(BODY_DIR) else []
    for fn in names:
        if not fn.endswith(".json"):
            out.append(f"body/{fn}: 本文は <id>.json だけ")
            continue
        try:
            b = json.load(open(os.path.join(BODY_DIR, fn), encoding="utf-8"))
        except ValueError as ex:
            out.append(f"body/{fn}: JSON が読めない: {ex}")
            continue
        r = by_id.get(fn[:-5])
        if not r:
            out.append(f"body/{fn}: 一覧（releases.json）に無い本")
            continue
        if r.get("nopage"):
            out.append(f"body/{fn}: 頁にしないと決めた本（nopage）に本文がある")
            continue
        out += [f"body/{fn}: {why}" for why in body_problems_for(b, r) + NF.entry_problems(b, NP.slug_of(r), ROOT)]
        hrefs += [str(f.get("href")) for f in b.get("files") or [] if isinstance(f, dict)]
    out += [f"{p}: 置いてあるのに、どの頁からも指されていないファイル" for p in NF.strays(hrefs, ROOT)]
    return out


# ---------------------------------------------------------------- 点検（メディアでの紹介）

def media_text_problems(x: dict) -> list:
    """記事の行に出す字（題・媒体の名前）に、載せない物が入っていないか。プレスリリースの題と同じ語＋本文と同じ検査（allow も本文と同じ形）。"""
    body = {"title": x.get("title", ""), "subtitle": x.get("outlet", ""), "blocks": []}
    if x.get("allow"):
        body["allow"] = x["allow"]
    out = [f"載せない物: {why}" for why in NP.body_problems(body)]
    text = body["title"] + "\n" + body["subtitle"]
    for a in x.get("allow") or []:
        text = text.replace(a.get("text") or "\0", " ")
    m = NG.search(text)
    if m:
        out.append(f"書かない語「{m.group(0)}」")
    return out


def title_key(t: str) -> str:
    """題が発表と同じかを比べる時の字（媒体は「〜」を「～」に替える事がある。空白・全角半角の違いも見ない）。"""
    return squash(unicodedata.normalize("NFKC", t).replace("\u301c", "~"))


def listed_title(x: dict, rel: dict | None) -> bool:
    """発表の題のままの掲載か。その題は、同じ頁の「プレスリリース」の一覧にもう出ている字なので、載せない物の検査で落とさない（媒体の名前と、一覧と違う題は見る）。"""
    return bool(rel) and x.get("kind") == "carried" and title_key(x.get("title", "")) == title_key(rel.get("title", ""))


def media_problems(m: dict, d: dict, today: str | None = None) -> list:
    """メディアでの紹介の行の点検: 形・日付・記事の住所（外の媒体の頁だけ）・元になった当社の発表・載せない物。"""
    today = today or today_jst()
    out = []
    by_id = {r.get("id"): r for r in d.get("releases", [])}
    own_titles = [t for t in (title_key(r.get("title", "")) for r in d.get("releases", [])) if t]
    ids, urls = set(), set()
    for x in m.get("items", []):
        mid = x.get("id", "")
        if set(x) - MEDIA_KEYS:
            out.append(f"media {mid}: 持たない欄がある: {sorted(set(x) - MEDIA_KEYS)}")
        if not re.fullmatch(r"\d{4}-\d\d-\d\d-[a-z0-9-]+", mid):
            out.append(f"media: id の形が違う: {mid!r}")
        if mid in ids:
            out.append(f"media: id が重なる: {mid}")
        ids.add(mid)
        if x.get("lang", "ja") not in ("ja", "en"):
            out.append(f"media {mid}: lang は ja か en")
        date = x.get("date", "")
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", date):
            out.append(f"media {mid}: date の形が違う")
        elif date > today:
            out.append(f"media {mid}: 記事の日 {date} が今日より先")
        url = x.get("url", "")
        host = urllib.parse.urlsplit(url).netloc.lower()
        if not url.startswith("https://") or not host or re.search(r"[\s\"'<>]", url):
            out.append(f"media {mid}: url は https の住所: {url[:80]}")
        elif any(host == h or host.endswith("." + h) for h in MEDIA_NOT):
            out.append(f"media {mid}: url は外の媒体の頁だけ（自社の頁・配信元の頁は載せない）: {url[:80]}")
        if url in urls:
            out.append(f"media {mid}: url が重なる: {url[:80]}")
        urls.add(url)
        kind = x.get("kind", "article")
        if kind not in MEDIA_KINDS:
            out.append(f"media {mid}: kind は {'・'.join(MEDIA_KINDS)} のどれか: {kind!r}")
        for k in ("outlet", "title"):
            if not str(x.get(k) or "").strip():
                out.append(f"media {mid}: {k} が要る")
        rel = by_id.get(x.get("release"))
        if kind == "article" and any(t == title_key(x.get("title", "")) or (len(t) >= 15 and t in title_key(x.get("title", ""))) for t in own_titles):
            out.append(f"media {mid}: 題に当社の発表の題がそのまま入っている（編集部の記事でなく、発表の掲載＝kind は carried）")
        if not rel and kind == "article" and "release" not in x:
            pass                                             # 編集部の記事で、元の発表が1つに決められない時
        elif not rel:
            out.append(f"media {mid}: release は、一覧（releases.json）に在る当社の発表の id: {x.get('release')!r}")
        elif re.fullmatch(r"\d{4}-\d\d-\d\d", date) and date < rel.get("date", ""):
            out.append(f"media {mid}: 記事の日が、元になった発表の配信の日 {rel.get('date')} より前")
        out += [f"media {mid}: {why}" for why in media_text_problems(dict(x, title="") if listed_title(x, rel) else x)]
    return out


def reprint_share(page_text: str, body: dict | None) -> float:
    """記事の頁に、元になった発表の文がそのまま載っている割合（転載＝配信先の提携先に同じ文が載っただけの頁を見分ける）。
    発表の本文を持っていない・文が少ない時は 0（見分けられない）。"""
    if not body:
        return 0.0
    raw = "\n".join(NP.block_text(b) for b in body.get("blocks", []))
    sents = [t for t in (squash(x) for x in re.split(r"。|\.\s|\n", raw)) if len(t) >= 20]
    if len(sents) < 3:
        return 0.0
    page = squash(page_text)
    return sum(1 for t in sents if t in page) / len(sents)


def article_ok(url: str, title: str, body: dict | None, html_file: str = "", kind: str = "article") -> str:
    """記事の頁を1回だけ読み、載せてよいかを見る（だめなら訳・よければ ""）: 200・題が頁に在る・当社の名前が頁に在る・（編集部の記事だけ）元の発表の転載でない。"""
    why, page = read_outlet(url, html_file)
    if why:
        return why
    flat = squash(page)
    if squash(title) not in flat:
        return "題が記事の頁に無い（記事の頁の字のまま渡す。UTF-8 でない頁は、保存し直した頁を --html で）"
    if not any(squash(n) in flat for n in MEDIA_OWN):
        return "記事の頁に当社の名前が無い（載せるのは、当社の発表をもとにした記事だけ）"
    if kind == "article" and reprint_share(page, body) >= MEDIA_REPRINT:
        return "元になった発表の文が、そのまま載っている頁（転載は「編集部の記事」にしない＝--kind carried）"
    return ""


# ---------------------------------------------------------------- 頁を作る

def jsonld(o) -> str:
    return '<script type="application/ld+json">\n' + json.dumps(o, ensure_ascii=False, indent=1) + "\n</script>"


def disp_date(ymd: str, lg: str) -> str:
    y, m, dd = (int(x) for x in ymd.split("-"))
    if lg == "ja":
        return f"{y}年{m}月{dd}日"
    return datetime.date(y, m, dd).strftime("%B ") + f"{dd}, {y}"


def abs_url(page: str) -> str:
    return BASE + page if is_local(page) else page


def page_for(page: str, lg: str) -> str:
    """関係する頁の、その言葉の住所（英語は頁の hreflang・蓄電所マーケットの入口は /en。無ければ日本語のまま）。"""
    if lg == "ja":
        return page
    if is_local(page):
        return en_of(page) or page
    return MARKET_EN.get(page, page)


def entries(d: dict) -> list:
    """頁に出す並び（新しい日付から。同じ日はデータの後ろの物から）。"""
    rows = list(enumerate(d.get("releases", [])))
    rows.sort(key=lambda t: (t[1]["date"], t[0]), reverse=True)
    return [r for _i, r in rows]


def media_entries(m: dict) -> list:
    """メディアでの紹介の並び（新しい日付から。同じ日はデータの後ろの物から）。"""
    rows = list(enumerate(m.get("items", [])))
    rows.sort(key=lambda t: (t[1]["date"], t[0]), reverse=True)
    return [x for _i, x in rows]


def outlet_key(name: str) -> str:
    """媒体の名前を比べる時の字（空白・大文字小文字・全角半角の違いを見ない）。"""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", name)).lower()


def outlet_of(x: dict):
    """行の媒体が OUTLET_NAMES のどれか（ホスト→名前の順に見る）。無ければ None。"""
    host = urllib.parse.urlsplit(x.get("url", "")).netloc.lower()
    for o in OUTLET_NAMES:
        if any(host == h or host.endswith("." + h) for h in o[4]):
            return o
    key = outlet_key(x.get("outlet", ""))
    return next((o for o in OUTLET_NAMES if key in [outlet_key(n) for n in (o[0], *o[5])]), None)


def person_rows(m: dict) -> list:
    """代表の頁（/nakashima）の「媒体の記事」に出す行＝編集部の記事だけ。発表を機械で書き直して載せる所（段の組が3）の行は出さない。"""
    return [x for x in media_entries(m) if x.get("kind", "article") == "article" and (outlet_of(x) or (0,) * 4)[3] != 3]


def host_name(url: str) -> str:
    """住所のホストの、媒体の名前に当たる所（project.nikkeibp.co.jp → nikkeibp）。"""
    labels = [x for x in urllib.parse.urlsplit(url).netloc.lower().split(".") if x not in ("www", "co", "ne", "or", "ac", "go", "com", "net", "org", "jp", "info", "biz")]
    return re.sub(r"[^a-z0-9]+", "-", labels[-1] if labels else "").strip("-") or "media"


def outlet_groups(m: dict) -> list:
    """媒体ごとのまとまり [{name, en, key, rows（新しい順）, articles, carried}]。
    並び＝全国紙と通信社（表の順）→ 専門の媒体と地方の新聞（編集部の記事が在る方が先）→ そのほか。中は本数の多い順（同じなら新しい方・名前の順）。
    表に無い媒体は、編集部の記事が在るか、名前に「新聞」「新報」「日報」「民報」が在れば2つ目の組、ほかは3つ目。"""
    groups = {}
    for x in media_entries(m):
        o = outlet_of(x)
        g = groups.setdefault(o[0] if o else outlet_key(x["outlet"]),
                              {"name": o[0] if o else x["outlet"], "en": o[1] if o else x["outlet"], "key": o[2] if o else "", "rank": OUTLET_NAMES.index(o) if o and o[3] == 1 else 0, "tier": o[3] if o else 0, "rows": []})
        g["rows"].append(x)
    out = list(groups.values())
    for g in out:
        g["articles"] = sum(1 for x in g["rows"] if x.get("kind", "article") == "article")
        g["carried"] = len(g["rows"]) - g["articles"]
        g["tier"] = g["tier"] or (2 if g["articles"] or re.search("新聞|新報|日報|民報", g["name"]) else 3)
    out.sort(key=lambda g: g["name"])
    out.sort(key=lambda g: g["rows"][0]["date"], reverse=True)
    out.sort(key=lambda g: (g["tier"], g["rank"], 0 if g["articles"] and g["tier"] == 2 else 1, 0 if g["tier"] == 1 else -len(g["rows"])))
    # 段の住所の字。表に無い媒体はホストの名前から（同じ字になれば、名前の順に番号を足す）
    taken = {o[2] for o in OUTLET_NAMES}
    for g in sorted((g for g in out if not g["key"]), key=lambda g: g["name"]):
        base = key = host_name(g["rows"][-1]["url"])
        n = 1
        while key in taken:
            n += 1
            key = f"{base}-{n}"
        g["key"] = key
        taken.add(key)
    return out


def media_html(m: dict, d: dict, lg: str) -> str:
    """「メディアでの紹介」の段（行が無ければ ""）。頭に媒体の名前（本数・最新の日）を並べ、下に媒体ごとの行（新しい順・新聞と専門の媒体は4本目から、ポータルは2本目から畳む。字は HTML に在る）。
    1行＝日付・媒体の頁へのリンク（題は媒体の頁の字のまま）・種類の札・元の発表へのリンク。何百行になっても重くないよう、行の印は短くする。"""
    groups = outlet_groups(m)
    if not groups:
        return ""
    c = L[lg]
    e = lambda s: html.escape(s, quote=True)  # noqa: E731
    by_id = {r["id"]: r for r in d.get("releases", [])}

    def line(x: dict) -> str:
        xl = "en" if x.get("lang") == "en" else "ja"
        kind = c["med_kind"][x.get("kind", "article")] + (f'・{c["med_lang"][xl]}' if c["med_lang"][xl] and lg == "ja" else f' ({c["med_lang"][xl]})' if c["med_lang"][xl] else "")
        rel = by_id.get(x.get("release"))
        src = ""
        if rel:
            to = NP.page_path(rel) if has_page(rel) else f'{PATHS[lg]}#{rel["id"]}'   # 1本の頁の無い発表は、一覧のその行へ
            src = f'<a href="{e(to)}">{e(c["med_src"] if lang_of(rel) == "ja" else c["med_src_en"])}</a>'
        la = f' lang="{xl}"' if xl != lg else ""
        return (f'<li id="media-{e(x["id"])}"><time datetime="{x["date"]}">{e(disp_date(x["date"], lg))}</time>'
                f'<a href="{e(x["url"])}" rel="noopener"{la}>{e(x["title"])}</a><i>{e(kind)}</i>{src}</li>')

    def counts(g: dict) -> str:
        parts = [c["med_n"][k].format(n) for k, n in (("article", g["articles"]), ("carried", g["carried"])) if n]
        return "・".join(parts) if lg == "ja" else ", ".join(parts)

    top, secs = [], []
    for g in groups:
        name = e(g["name"] if lg == "ja" else g["en"])
        last = g["rows"][0]["date"]
        top.append(f'<li><a href="#mo-{g["key"]}"><b>{name}</b><span>{e(counts(g))}</span>'
                   f'<span>{e(c["med_last"].format(disp_date(last, lg)))}</span></a></li>')
        rows = [line(x) for x in g["rows"]]
        show = 1 if g["tier"] == 3 else MEDIA_SHOW                                # ポータルは同じ題が続くので1本だけ見せる
        more = rows[show:]
        secs.append(f'<div class="mo" id="mo-{g["key"]}"><h4>{name} <small>{e(counts(g))}</small></h4>\n<ul>\n' + "\n".join(rows[:show]) + "\n</ul>\n"
                    + (f'<details><summary>{e(c["med_more"].format(len(more)))}</summary><ul>\n' + "\n".join(more) + "\n</ul></details>\n" if more else "")
                    + "</div>\n")
    return (f'<section class="md" id="media"><div class="container md-body">\n'
            f'<h2 class="md-h">{e(c["med_h"])}</h2>\n'
            f'<h3 class="md-s">{e(c["med_top"])}</h3>\n'
            f'<ul class="mo-top">\n' + "\n".join(top) + "\n</ul>\n"
            f'<p class="md-lead">{e(c["med_lead"])}</p>\n' + "".join(secs) + "</div></section>\n")


def render(d: dict, lg: str, media: dict | None = None) -> str:
    c = L[lg]
    e = lambda s: html.escape(s, quote=True)  # noqa: E731
    url = BASE + PATHS[lg]
    rows = entries(d)
    med = media_html(load_media() if media is None else media, d, lg)
    org = {"@type": "Organization", "@id": ORG_ID, "name": "ScienceX",
           "alternateName": ["サイエンスエックス", "サイエンスエックス株式会社", "Science X Inc.", "Science X"],
           "url": BASE + "/", "logo": {"@type": "ImageObject", "url": BASE + "/img/logo-navy.png"},
           "sameAs": [YT_CHANNEL, LI_COMPANY]}
    own = {r["id"]: (NP.page_path(r) if has_page(r) else "") for r in rows}   # 1本ごとの頁がある本は、題のリンクを自社の頁へ
    items = [{"@type": "ListItem", "position": n, "url": (BASE + own[r["id"]]) if own[r["id"]] else r["url"], "name": r["title"]}
             for n, r in enumerate(rows, 1)]
    ld_page = {
        "@context": "https://schema.org", "@type": "CollectionPage", "@id": url + "#webpage", "url": url,
        "name": c["title"], "description": c["desc"], "inLanguage": c["hreflang"],
        "datePublished": d["published"], "dateModified": d["modified"],
        "isPartOf": {"@type": "WebSite", "@id": SITE_ID, "url": BASE + "/", "name": "ScienceX"},
        "about": {"@id": ORG_ID}, "publisher": org,
        "breadcrumb": {"@id": url + "#breadcrumb"},
        "mainEntity": {"@type": "ItemList", "@id": url + "#releases", "name": c["list_name"],
                       "numberOfItems": len(items), "itemListElement": items},
    }
    ld_bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": c["home"][0], "item": BASE + ("/" if c["home"][1] == "/" else c["home"][1])},
        {"@type": "ListItem", "position": 2, "name": c["h1"], "item": url}]}

    # プレスリリースの一覧（題は配信先の頁へ・関係する自社の頁は別のリンク）
    lis = []
    for r in rows:
        oname = OUTLETS[r["outlet"]][0]
        rel = page_for(r["page"], lg)
        rel_ext = "" if is_local(rel) else ' rel="noopener"'
        rl = lang_of(r)
        tag = c["ja_only"] if rl == "ja" else c["en_only"]
        lang_tag = f'<span class="nr-lang">{e(tag)}</span>' if tag else ""
        t_href, t_rel = (own[r["id"]], "") if own[r["id"]] else (r["url"], ' rel="noopener"')
        read = c["read"] if rl == "ja" else c.get("read_en", c["read"])
        lis.append(
            f'  <li id="{e(r["id"])}">\n'
            f'    <div class="nr-meta"><time datetime="{r["date"]}">{e(disp_date(r["date"], lg))}</time><span class="nr-kind">{e(oname)}</span>{lang_tag}</div>\n'
            f'    <a class="nr-t" href="{e(t_href)}"{t_rel} lang="{rl}">{e(r["title"])}</a>\n'
            f'    <p class="nr-links"><a href="{e(r["url"])}" rel="noopener">{e(read.format(oname))}</a>'
            f'<a href="{e(rel)}"{rel_ext}>{e(related_label(rel, c["related"]))}</a></p>\n'
            f"  </li>")
    rel_html = "\n".join(lis) if lis else f'  <li>{e(c["none"])}</li>'

    eprx_note = ("題にある需給調整市場の数字: " if lg == "ja" else "Balancing market figures in the titles: ") + eprx_credit.credit(lg) + ("。取引会員の数: " if lg == "ja" else " Trading member counts: ") + eprx_credit.credit(lg, "取引会員一覧")   # 題に取引の数・会員の数がある本が並ぶ
    co = "\n".join(f"<tr><th scope=\"row\">{e(k)}</th><td>{v}</td></tr>" for k, v in c["co_rows"])
    pf = "\n".join(f"<tr><th scope=\"row\">{e(k)}</th><td>{e(v)}</td></tr>" for k, v in c["pf_rows"])
    logos = "\n".join(f'<li><a href="{p}" download>{e(t)}</a></li>' for p, t in c["as_logo"])
    data_html = ""
    for name, page, csvs in c["as_data"]:
        data_html += f'<li><a href="{page}">{e(name)}</a><ul class="nr-sub">' + "".join(
            f'<li><a href="{p}" download>{e(t)}（CSV）</a></li>' if lg == "ja" else f'<li><a href="{p}" download>{e(t)} (CSV)</a></li>'
            for p, t in csvs) + "</ul></li>\n"
    toc = "".join(f'<li><a href="#{a}">{e(t)}</a></li>' for a, t in ([("media", c["med_h"])] if med else []) + c["toc"])
    cts = "".join(f"<li>{t}</li>" for t in c["ct_items"])
    footer = open(os.path.join(PARTS, f"footer.{lg}.part"), encoding="utf-8").read().rstrip("\n")
    alts = (f'<link rel="alternate" hreflang="ja" href="{BASE}{PATHS["ja"]}">\n'
            f'<link rel="alternate" hreflang="en" href="{BASE}{PATHS["en"]}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{BASE}{PATHS["en"]}">')
    crumb = (f'<nav data-scix-breadcrumb aria-label="breadcrumb" style="max-width:1100px;margin:0 auto;padding:14px 24px 0;'
             f"font-family:'Noto Sans JP',sans-serif;font-size:12.5px;line-height:1.6;color:#8C8C8C\">"
             f'<a href="{c["home"][1]}" style="color:#555555;text-decoration:none">{e(c["home"][0])}</a>'
             f'<span style="color:#C49A3C;margin:0 7px">›</span><span style="color:#8C8C8C">{e(c["h1"])}</span></nav>')
    return f"""<!DOCTYPE html>
<html lang="{c['html_lang']}">
<head>
<link rel="icon" type="image/svg+xml" href="/img/favicon.svg">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
{ga_tag.TAGS}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<!-- scripts/build_newsroom.py が scripts/data/newsroom/releases.json から作る頁（手で直さない） -->
<title>{e(c['title'])}</title>
<meta name="description" content="{e(c['desc'])}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
{alts}
<meta property="og:type" content="website">
<meta property="og:title" content="{e(c['title'])}">
<meta property="og:description" content="{e(c['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="{c['og_locale']}">
<meta property="og:site_name" content="ScienceX">
<meta property="og:image" content="{BASE}{c['og_img']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(c['title'])}">
<meta name="twitter:description" content="{e(c['desc'])}">
<meta name="twitter:image" content="{BASE}{c['og_img']}">
<link rel="alternate" type="application/rss+xml" title="ScienceX" href="/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="style" href="{FONT}" onload="this.onload=null;this.rel='stylesheet'">
<noscript><link rel="stylesheet" href="{FONT}"></noscript>
<style>
{CSS}{MO_CSS if med else ""}</style>
{jsonld(ld_page)}
{jsonld(ld_bc)}
<link rel="stylesheet" href="/theme.css">
</head>
<body>
<script src="/header.js"></script>
{crumb}
<section class="hero"><div class="container">
  <div class="section-label">{e(c['label'])}</div>
  <h1>{e(c['h1'])}</h1>
  <p>{e(c['lead'])}</p>
  <ul class="nr-toc">{toc}</ul>
</div></section>
{med}<section class="md" id="releases"><div class="container md-body">
<h2 class="md-h">{e(c['rel_h'])}</h2>
<p class="md-lead">{e(c['rel_lead'])}</p>
<ul class="nr-list">
{rel_html}
</ul>
<p class="md-note" style="max-width:860px;margin-top:14px">{e(eprx_note)}</p>
</div></section>
<section class="md" id="company"><div class="container md-body">
<h2 class="md-h">{e(c['co_h'])}</h2>
<p class="md-lead">{e(c['co_lead'])}</p>
<table class="nr-t"><tbody>
{co}
</tbody></table>
<p class="md-more"><a href="{c['co_more'][1]}">{e(c['co_more'][0])}</a></p>
</div></section>
<section class="md" id="profile"><div class="container md-body">
<h2 class="md-h">{e(c['pf_h'])}</h2>
<p class="nr-pf-name">{e(c['pf_name'])}</p>
<table class="nr-t"><tbody>
{pf}
</tbody></table>
<p class="md-more"><a href="{c['pf_page'][1]}">{e(c['pf_page'][0])}</a></p>
<p class="md-more"><a href="{c['pf_more'][1]}">{e(c['pf_more'][0])}</a></p>
</div></section>
<section class="md" id="assets"><div class="container md-body">
<h2 class="md-h">{e(c['as_h'])}</h2>
<p class="md-lead">{e(c['as_lead'])}</p>
<p class="md-more"><a href="{c['as_press'][1]}">{e(c['as_press'][0])}</a></p>
<p class="md-more"><a href="{c['as_yt'][1]}" rel="noopener">{e(c['as_yt'][0])}</a></p>
<h3 class="md-s">{e(c['as_logo_h'])}</h3>
<ul class="nr-dl">
{logos}
</ul>
<h3 class="md-s">{e(c['as_data_h'])}</h3>
<ul class="nr-dl">
{data_html}</ul>
</div></section>
<section class="md" id="contact"><div class="container md-body">
<h2 class="md-h">{e(c['ct_h'])}</h2>
<div class="nr-ct">
<p>{e(c['ct_lead'])}</p>
<ul>{cts}</ul>
<p>{e(c['ct_who'])}<br>{c['ct_line']}</p>
<p class="md-more"><a href="{c['ct_form'][1]}">{e(c['ct_form'][0])}</a></p>
</div>
</div></section>
<section class="md" id="market"><div class="container md-body">
<h2 class="md-h">{e(c['mk_h'])}</h2>
<div class="rs-mk"><p>{e(c['mk_text'])}</p><a class="rs-btn" href="{c['mk_btn'][1]}" data-cta="body" data-cta-target="market">{e(c['mk_btn'][0])}</a></div>
<p class="nr-upd">{e(c['updated'])}: <time datetime="{d['modified']}">{e(disp_date(d['modified'], lg))}</time></p>
</div></section>
{footer}
</body>
</html>
"""


# ---------------------------------------------------------------- sitemap（この頁の2行だけ）

def sitemap_text(sm: str, modified: str) -> str:
    def line(lg: str) -> str:
        me, other = (("ja", "en") if lg == "ja" else ("en", "ja"))
        return (f'  <url><loc>{BASE}{PATHS[lg]}</loc>'
                f'<xhtml:link rel="alternate" hreflang="{me}" href="{BASE}{PATHS[me]}"/>'
                f'<xhtml:link rel="alternate" hreflang="{other}" href="{BASE}{PATHS[other]}"/>'
                f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}{PATHS["en"]}"/>'
                f'<priority>{"0.6" if lg == "ja" else "0.5"}</priority><lastmod>{modified}</lastmod></url>')
    for lg in ("ja", "en"):
        rx = re.compile(r"  <url><loc>%s</loc>.*?</url>" % re.escape(BASE + PATHS[lg]))
        if rx.search(sm):
            sm = rx.sub(lambda _m, lg=lg: line(lg), sm, count=1)
        else:
            sm = sm.replace("</urlset>", line(lg) + "\n</urlset>", 1)
    return sm


def page_lastmod(b: dict) -> str:
    """sitemap の lastmod＝頁の dateModified の日（本文を直していなければ配信の日。後から頁にした日では新しく見せない）。"""
    return max((b.get("published") or "")[:10], b.get("modified") or "")


def sitemap_pages(sm: str, d: dict) -> str:
    """1本ごとの頁の行を、一覧の頁の行のすぐ後に置き直す（頁の無い本の行は消える。並びはデータの順＝足した順）。"""
    sm = re.sub(r"  <url><loc>%s(?:/en)?/newsroom/[^<]+</loc>.*?</url>\n" % re.escape(BASE), "", sm)
    by_id = {r["id"]: r for r in d.get("releases", [])}
    lines = []
    for r in d.get("releases", []):
        b = load_body(r["id"])
        if not b:
            continue
        lg, url = lang_of(r), BASE + NP.page_path(r)
        alt = by_id.get(r.get("alt") or "")
        alt_link = (f'<xhtml:link rel="alternate" hreflang="{lang_of(alt)}" href="{BASE}{NP.page_path(alt)}"/>'
                    if alt and has_page(alt) else "")
        lines.append(f'  <url><loc>{url}</loc><xhtml:link rel="alternate" hreflang="{lg}" href="{url}"/>{alt_link}'
                     f"<priority>0.5</priority><lastmod>{page_lastmod(b)}</lastmod></url>\n")
    if not lines:
        return sm
    m = re.search(r"  <url><loc>%s</loc>.*?</url>\n" % re.escape(BASE + PATHS["en"]), sm)
    at = m.end() if m else sm.index("</urlset>")
    return xdefault.sitemap(sm[:at] + "".join(lines) + sm[at:])


# ---------------------------------------------------------------- 書く・見る

def page_title_of(page: str) -> str:
    """自社の頁の題（<title> の、区切りの前まで）。"""
    f = page_file(page)
    m = re.search(r"<title>(.*?)</title>", open(f, encoding="utf-8").read(), re.S) if f else None
    t = html.unescape(m.group(1)).strip() if m else ""
    return link_name(re.split(r"\s*[｜|]\s*", t)[0]) if t else page


def related_label(rel: str, fallback: str) -> str:
    """一覧の「関係する頁」の札の字。自社の頁は行き先の題を出す（どこへ行くかが押す前に分かるように）。マーケットの頁は決まった名前。"""
    if is_local(rel):
        t = page_title_of(rel)
        return f"{t} →" if t and t != rel else fallback
    if rel.startswith("https://dealroom.scix.co.jp"):
        path, en = urllib.parse.urlsplit(rel).path, "Related" in fallback
        kind = next((v for k, v in (("/needs", ("買主のリクエスト", "buyer requests")), ("/how", ("使い方", "how it works")),
                                    ("/catalog/", ("案件の一覧", "projects for sale"))) if k in path), None)
        return (f"Chikudensho Market: {kind[1]} →" if kind else "Chikudensho Market →") if en else (f"蓄電所マーケット（{kind[0]}） →" if kind else "蓄電所マーケット →")
    return fallback


def page_csvs(page: str) -> list:
    """自社の頁の中の CSV のダウンロードのリンク（住所・字）を、出てくる順に MAX_CSV 本まで。"""
    f = page_file(page)
    if not f:
        return []
    out = []
    for href, text in re.findall(r'<a [^>]*href="([^"]+\.csv)"[^>]*>(.*?)</a>', open(f, encoding="utf-8").read(), re.S):
        label = html.unescape(re.sub(r"<[^>]+>", "", text)).strip()
        label = re.sub(r"\s*[（(]\s*CSV\s*[）)]\s*$", "", label)
        if href.startswith(BASE):
            href = href[len(BASE):]
        if label and is_local(href) and href not in [h for h, _ in out] and os.path.isfile(os.path.join(ROOT, href.lstrip("/"))):
            out.append((href, label))
    return out[:MAX_CSV]


def around(d: dict, r: dict) -> list:
    """同じ言葉の、ひとつ前と次の発表 [(前か次か, 住所, 題)]。1本の頁へ、室の一覧のほかからも行ける道。"""
    rows = sorted((o for o in d.get("releases", []) if lang_of(o) == lang_of(r) and has_page(o)), key=lambda o: (o["date"], o["id"]))
    at = next((i for i, o in enumerate(rows) if o["id"] == r["id"]), None)
    if at is None:
        return []
    return [(k, NP.page_path(rows[i]), rows[i]["title"]) for k, i in (("prev", at - 1), ("next", at + 1)) if 0 <= i < len(rows)]


def page_ctx(d: dict, r: dict, b: dict) -> dict:
    """1本ごとの頁に渡す部品（言葉・見た目・関係する頁とデータ・図・対の言葉の頁）。"""
    lg = lang_of(r)
    c = L[lg]
    rel = page_for(r["page"], lg)
    if is_local(rel):
        related = (rel, page_title_of(rel), page_csvs(rel))
    else:
        related = (NP.clean_url(rel), c["mk_h"], [])        # 蓄電所マーケットの頁（?src=newsroom を付ける）
    alt = next((o for o in d.get("releases", []) if o.get("id") == r.get("alt")), None)
    return {"L": c, "css": CSS, "ga": ga_tag.TAGS, "font": FONT,
            "footer": open(os.path.join(PARTS, f"footer.{lg}.part"), encoding="utf-8").read().rstrip("\n"),
            "org_id": ORG_ID, "outlet_name": OUTLETS[r["outlet"]][0], "date": disp_date, "related": related,
            "files": NF.rows(b, ROOT), "image": b.get("image"), "around": around(d, r), "alt_path": NP.page_path(alt) if alt and has_page(alt) else ""}


def page_problems(text: str, r: dict, b: dict) -> list:
    """作った1本の頁の点検: canonical・構造化データ（NewsArticle）・配信先の画像を使っていないか・蓄電所マーケット行きの印。"""
    out = []
    url = BASE + NP.page_path(r)
    if f'<link rel="canonical" href="{url}">' not in text:
        out.append("canonical が自分の住所でない")
    lds = []
    for m in re.finditer(r'<script type="application/ld\+json">\n(.*?)\n</script>', text, re.S):
        try:
            lds.append(json.loads(m.group(1)))
        except ValueError:
            out.append("構造化データが JSON として読めない")
    art = next((o for o in lds if o.get("@type") == "NewsArticle"), None)
    if not art:
        return out + ["構造化データに NewsArticle が無い"]
    if art.get("headline") != r["title"]:
        out.append("NewsArticle の headline が題と違う")
    if (art.get("mainEntityOfPage") or {}).get("@id") != url:
        out.append("NewsArticle の mainEntityOfPage が自分の住所でない")
    pub, mod = art.get("datePublished", ""), art.get("dateModified", "")
    if pub != b.get("published") or not mod or mod < pub:
        out.append("NewsArticle の datePublished・dateModified が本文の日時と合わない")
    for k in ("author", "publisher"):
        o = art.get(k) or {}
        if o.get("@type") != "Organization" or o.get("@id") != ORG_ID or o.get("name") != NP.PG[lang_of(r)]["org"]:
            out.append(f"NewsArticle の {k} が当社（Organization）でない")
    img = art.get("image")
    if (img is not None) != (b.get("image") is not None) or (img and not all(str(i).startswith(BASE + "/") for i in img)):
        out.append("NewsArticle の image は、自社の図を決めた本だけ")
    if not any(o.get("@type") == "BreadcrumbList" for o in lds):
        out.append("構造化データに BreadcrumbList が無い")
    for m in re.finditer(r'<img [^>]*src="([^"]+)"', text):
        if not m.group(1).startswith("/"):
            out.append(f"自社の物でない画像: {m.group(1)[:60]}")
    main = text.split("<!-- ScienceX Footer", 1)[0]           # 下の帯（全頁で同じ部品）の中のリンクは見ない
    for m in re.finditer(r'href="(%s[^"]*)"' % re.escape(MARKET_HOSTS[0]), main):
        if "src=" + NP.MARKET_SRC not in m.group(1):
            out.append(f"蓄電所マーケット行きのリンクに ?src={NP.MARKET_SRC} が無い: {html.unescape(m.group(1))[:70]}")
    if e_url(r["url"]) not in text:
        out.append("配信先の頁へのリンクが無い")
    return out


def e_url(u: str) -> str:
    return html.escape(u, quote=True)


def page_targets(d: dict):
    """(1本ごとの頁 {ファイル: 中身}, 頁の点検の訳の並び)。"""
    out, bad = {}, []
    for r in d.get("releases", []):
        b = load_body(r["id"])
        if not b:
            continue
        text = NP.render_page(r, b, page_ctx(d, r, b))
        bad += [f"{NP.page_path(r)}: {why}" for why in page_problems(text, r, b)]
        out[os.path.join(ROOT, NP.page_file_rel(r))] = text
    return out, bad


def targets(d: dict) -> dict:
    out = {os.path.join(ROOT, FILES[lg]): render(d, lg) for lg in ("ja", "en")}
    pages, bad = page_targets(d)
    if bad:
        raise SystemExit("\n".join("頁が決まりに触れる: " + b for b in bad))
    out.update(pages)
    out.update(WS.targets(d["releases"]))
    out = {p: eprx_credit.with_terms_file(os.path.relpath(p, ROOT), t) for p, t in out.items()}   # 取引所の免責事項の全文と同意の1行（決まった出典の字がある頁だけ）
    out[SITEMAP] = sitemap_pages(sitemap_text(open(SITEMAP, encoding="utf-8").read(), d["modified"]), d)
    return out


def stale_pages(want: dict) -> list:
    """置き場に在るのに、データに無い1本ごとの頁（本文を外した本・住所が変わった本の残り）。"""
    out = []
    for rel in PAGE_DIRS:
        dd = os.path.join(ROOT, rel)
        for fn in sorted(os.listdir(dd)) if os.path.isdir(dd) else []:
            f = os.path.join(dd, fn)
            if fn.endswith(".html") and f not in want:
                out.append(f)
    return out


def build(check: bool) -> int:
    d = load()
    bad = problems(d) + media_problems(load_media(), d)
    for n in NF.NOTES:
        print(n)
    for b in bad:
        print("決まりに触れる:", b)
    if bad:
        return 1
    drift = 0
    want = targets(d)
    for path, text in want.items():
        text = company_name.text(text)                     # PR TIMES に配った前の本の字に残る、社名の前の綴り
        cur = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
        if cur == text:
            continue
        if check:
            print("ずれ:", os.path.relpath(path, ROOT))
            drift += 1
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            print("書いた:", os.path.relpath(path, ROOT))
    for path in stale_pages(want):
        if check:
            print("ずれ（データに無い頁）:", os.path.relpath(path, ROOT))
            drift += 1
        else:
            os.remove(path)
            print("消した（データに無い頁）:", os.path.relpath(path, ROOT))
    if check:
        return 1 if drift else 0
    return 0


# ---------------------------------------------------------------- add・set-vp

def en_of(page: str) -> str:
    f = page_file(page)
    if not f:
        return ""
    m = re.search(r'<link rel="alternate" hreflang="en" href="([^"]+)"', open(f, encoding="utf-8").read())
    if not m or not m.group(1).startswith(BASE):
        return ""
    p = m.group(1)[len(BASE):]
    return p if page_file(p) else ""


def read_outlet(url: str, html_file: str = ""):
    """配信先の頁を1回だけ読む（User-Agent に社名・連絡先は付けない）。(訳, 頁の中身)。読めたら訳は ""。
    html_file があれば、保存してある配信先の頁をそこから読む（配信先につながらない所で使う）。"""
    if html_file:
        try:
            return "", open(html_file, encoding="utf-8", errors="replace").read()
        except OSError as ex:
            return f"読めない: {ex}", ""
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            code, body = res.status, res.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as ex:
        return f"HTTP {ex.code}（まだ配信されていないか、住所が違う）", ""
    except Exception as ex:   # noqa: BLE001
        return f"読めない: {ex}", ""
    if code != 200:
        return f"HTTP {code}", ""
    return "", body


def fetch_ok(url: str, title: str, html_file: str = ""):
    """配信先の住所を1回だけ読み、200 で題が頁に在れば ("", 頁の中身)、違えば (訳, "")。"""
    why, body = read_outlet(url, html_file)
    if why:
        return why, ""
    if squash(title) not in squash(body):
        return "題が配信先の頁に無い（配信先の頁の字のまま渡す）", ""
    return "", body


def make_body(r: dict, page_text: str, old: dict | None = None, image: dict | None = None, market: str = ""):
    """配信先の頁の中身から、1本の本文を作って点検する。(本文, 訳の並び)。訳があれば頁にしない。
    old（前に作った本文）があれば、当サイトに載せた日・人が決めた図と入口と allow・計算の元のファイルを引き継ぐ。"""
    ex = NP.extract(r["outlet"], page_text)
    if not ex["blocks"]:
        return None, ["配信先の頁に、本文の入れ物が見つからない（配信先の頁の作りが変わった）"]
    old = old or {}
    b = {"id": r["id"], "source": r["url"], "published": ex["published"] or f"{r['date']}T00:00:00+09:00",
         "posted": old.get("posted") or today_jst(), "title": r["title"], "subtitle": ex["subtitle"], "blocks": ex["blocks"]}
    if old and (old.get("blocks") != b["blocks"] or old.get("subtitle") != b["subtitle"]):
        b["modified"] = today_jst()
    elif old.get("modified"):
        b["modified"] = old["modified"]
    for k, v in (("image", image or old.get("image")), ("market", market or old.get("market")), ("allow", old.get("allow")), ("files", old.get("files"))):
        if v:
            b[k] = v
    bad = []
    if squash(ex["title"]) and squash(ex["title"]) != squash(r["title"]):
        bad.append("配信先の頁の題が、一覧の題と違う")
    return b, bad + body_problems_for(b, r)


def attach_files(body: dict, r: dict, paths) -> list:
    """手元の Excel・PDF を検査して、body の files に足す。足した住所の並び。付けなかった物は、訳を1行ずつ出す（本そのものは足す）。"""
    done, bad = NF.attach(body, NP.slug_of(r), paths or [], ROOT, lang_of(r))
    for href in done:
        print("ファイルを付けた:", href)
    for name, why in bad:
        print(f"ファイルを付けない: {name}: {why}")
    return done


def cmd_add(a) -> int:
    d = load()
    date = a.date or today_jst()
    num = re.sub(r"\D+", "-", a.url.split("/")[-1].replace(".html", "")).strip("-")
    rec = {"id": f"{date}-{a.outlet}-{num}", "date": date, "outlet": a.outlet, "url": a.url,
           "title": a.title.strip(), "page": a.page}
    if a.lang == "en":
        rec["lang"] = "en"
    if any(url_key(r["url"]) == url_key(a.url) for r in d["releases"]):
        raise SystemExit(f"もう載っている: {a.url}")
    if a.alt:
        other = next((r for r in d["releases"] if r["id"] == a.alt), None)
        if not other or other.get("alt") or lang_of(other) == lang_of(rec):
            raise SystemExit(f"--alt は、別の言葉で配信した同じ発表の本の id（まだ対の無い本）: {a.alt}")
        rec["alt"], other["alt"] = other["id"], rec["id"]
    twin = same_title_row(d, rec)
    if twin:
        rec["nopage"] = SAME_TITLE.format(twin["id"])
    image = image_of(a.image, a.page if is_local(a.page) else "") if a.image else None
    if a.market and not a.market.startswith(MARKET_HOSTS[0] + "/"):
        raise SystemExit("--market は蓄電所マーケットの住所")
    d["releases"].append(rec)
    bad = problems(d) + media_problems(load_media(), d)
    if bad:
        for b in bad:
            print("決まりに触れる:", b)
        return 1
    page_text = ""
    if not a.no_fetch or a.html:
        why, page_text = fetch_ok(a.url, rec["title"], a.html or "")
        if why:
            print("足さない:", why)
            return 1
    d["modified"] = today_jst()
    save(d)
    print("足した:", rec["id"], "／", rec["title"])
    if rec.get("nopage"):
        print("1本の頁は作らない（一覧の行だけ）:", rec["nopage"])
    elif page_text:
        body, why = make_body(rec, page_text, image=image, market=a.market or "")
        if why:
            print("1本の頁は作らない（一覧の行だけ）:", " ／ ".join(why))
        else:
            attach_files(body, rec, a.file)
            save_body(body)
            print("1本の頁:", NP.page_path(rec))
    else:
        print("1本の頁は作っていない（配信先を読んでいない）。後から: build_newsroom.py body --id", rec["id"])
    if a.file and not has_page(rec):
        for p in a.file:
            print(f"ファイルを付けない: {os.path.basename(p)}: 1本の頁が無い（一覧の行だけの本には、置く所が無い）")
    return build(check=False)


def cmd_body(a) -> int:
    """もう一覧に在る本の本文を、配信先の頁から取り出して1本の頁にする（後から埋める・作り直す）。"""
    d = load()
    by_id = {r["id"]: r for r in d["releases"]}
    if a.id:
        if a.id not in by_id:
            raise SystemExit(f"一覧に無い id: {a.id}")
        todo = [by_id[a.id]]
    elif a.missing:
        todo = [r for r in d["releases"] if not has_page(r) and not r.get("nopage")]
    else:
        raise SystemExit("--id <id> か --missing")
    made, skipped, failed = 0, 0, 0
    for r in todo:
        if r.get("nopage"):
            print(f"頁にしない本（{r['nopage']}）: {r['id']}")
            skipped += 1
            continue
        src = a.html or (os.path.join(a.html_dir, r["id"] + ".html") if a.html_dir else "")
        why, page_text = fetch_ok(r["url"], r["title"], src)
        if why:
            print(f"読めない: {r['id']}: {why}")
            failed += 1
            continue
        image = image_of(a.image, r["page"] if is_local(r["page"]) else "") if a.image else None
        body, bad = make_body(r, page_text, old=load_body(r["id"]), image=image, market=a.market or "")
        if bad:
            print(f"頁にしない: {r['id']}: " + " ／ ".join(bad))
            skipped += 1
            continue
        was = NF.digest(body, ROOT)
        if a.file and attach_files(body, r, a.file) and NF.digest(body, ROOT) != was:
            body["modified"] = today_jst()                    # 頁に出す物が増えた・替わった
        if body != load_body(r["id"]):
            save_body(body)
            made += 1
            print("1本の頁:", NP.page_path(r), "／", r["title"][:40])
        if a.sleep and r is not todo[-1] and not src:
            import time
            time.sleep(a.sleep)
    print(f"作った・直した {made} 本／頁にしない {skipped} 本／読めない {failed} 本")
    if made:
        d["modified"] = today_jst()
        save(d)
    rc = build(check=False)
    return rc or (1 if failed else 0)


def media_id(date: str, url: str, taken=()) -> str:
    """記事の行の id（記事の日・媒体のホストの名前・住所の末尾から。例 2026-12-10-nikkeibp-06276）。重なれば -2・-3… を付ける。"""
    u, name = urllib.parse.urlsplit(url), host_name(url)
    pr = re.search(r"0*(\d+)[._]0*195288(?!\d)|195288-0*(\d+)", url)      # 発表の番号が住所に在る掲載は、その番号（住所の末尾がどれも同じ字の媒体がある）
    m = re.match(r"\d+", pr.group(1) or pr.group(2)) if pr else re.search(r"[a-z0-9]{1,12}", u.path.rstrip("/").split("/")[-1].lower().replace(".html", ""))
    base = f"{date}-{name}" + (f"-{m.group(0)}" if m else "")
    out, n = base, 1
    while out in taken:
        n += 1
        out = f"{base}-{n}"
    return out


MEDIA_IN = ("date", "outlet", "title", "url", "release", "lang", "kind")   # 足す行に書ける欄（id は命令が付ける・allow は人が media.json に書く）


def media_put(m: dict, d: dict, row) -> tuple:
    """m に1行を足すか直す。("足した"／"直した"／"変わりなし"／"受けなかった", 行, 訳)。受けなかった時は m を変えない。"""
    if not isinstance(row, dict):
        return "受けなかった", {}, "行が {…} の形でない"
    row = {k: v.strip() if isinstance(v, str) else v for k, v in row.items() if k != "id" and v not in (None, "")}
    odd = sorted(set(row) - set(MEDIA_IN))
    if odd:
        return "受けなかった", row, f"受けない欄がある: {'・'.join(odd)}"
    if not all(isinstance(v, str) for v in row.values()):
        return "受けなかった", row, "欄の中身は字だけ"
    if row.get("lang") == "ja":
        del row["lang"]
    items = m.setdefault("items", [])
    at = next((i for i, x in enumerate(items) if x.get("url") == row.get("url")), None)
    if at is None:
        rec = {"id": media_id(row.get("date", ""), row.get("url", ""), {x.get("id") for x in items}), **{k: row[k] for k in MEDIA_IN if k in row}}
        rec.setdefault("kind", "article")
    else:
        rec = dict(items[at], **{k: row[k] for k in ("title", "date") if k in row})
        if rec == items[at]:
            return "変わりなし", rec, ""
    bad = media_problems({"items": [rec]}, d)
    if bad:
        return "受けなかった", rec, " ／ ".join(w.split(": ", 1)[-1] for w in bad)
    if at is None:
        items.append(rec)
        return "足した", rec, ""
    items[at] = rec
    return "直した", rec, ""


def person_pages() -> int:
    """代表の頁の「媒体の記事」を、今の行で書き直す（変わった頁だけ書く）。"""
    import subprocess
    return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_person.py")], check=False).returncode


def cmd_media_add(a) -> int:
    """「メディアでの紹介」の行を足す・直す・外す。--from は読み直さずまとめて、1行だけの形は媒体の頁を1回読んで確かめてから。"""
    d, m = load(), load_media()
    items = m.setdefault("items", [])
    one = [k for k in ("outlet", "url", "title", "date", "release") if getattr(a, k)]
    if a.rows and one:
        raise SystemExit("--from と、1行だけの形（--outlet など）は一緒に使わない")
    if one and not all(getattr(a, k) for k in ("outlet", "url", "title", "date")):
        raise SystemExit("1行だけの形は --outlet・--url・--title・--date が要る（掲載は --release も）")
    if not (a.rows or one or a.drop):
        raise SystemExit("--from rows.json か、1行だけの形か、--drop <id> が要る")
    rows = []
    if a.rows:
        try:
            rows = json.load(open(a.rows, encoding="utf-8"))
        except (OSError, ValueError) as ex:
            raise SystemExit(f"--from が読めない: {ex}")
        if not isinstance(rows, list):
            raise SystemExit("--from は行の配列")
    elif one:
        rows = [{k: getattr(a, k) for k in (*one, "lang", "kind")}]
    done = {"足した": 0, "直した": 0, "外した": 0, "受けなかった": 0, "変わりなし": 0}
    article = False                                          # 編集部の記事の行が変わったか（代表の頁も書き直す）

    def note(what: str, mid: str, *more) -> None:
        done[what] += 1
        print(" ／ ".join([f"{what}: {mid}"] + [str(t) for t in more if t]))

    for mid in dict.fromkeys(a.drop or []):
        x = next((x for x in items if x.get("id") == mid), None)
        if not x:
            note("受けなかった", mid, "外す行が無い")
            continue
        items.remove(x)
        article |= x.get("kind", "article") == "article"
        note("外した", mid, x.get("outlet"), x.get("title"))
    for row in rows:
        trial = {"items": list(items)}
        what, x, why = media_put(trial, d, row)
        if one and what in ("足した", "直した") and (not a.no_fetch or a.html):
            kind = x.get("kind", "article")
            why = article_ok(x["url"], x["title"], load_body(x.get("release") or ""), a.html or "", kind)
            what = "受けなかった" if why else what
        if what in ("足した", "直した"):
            items[:] = trial["items"]
            article |= x.get("kind", "article") == "article"
        note(what, x.get("id") or "-", x.get("outlet"), x.get("title"), why, x.get("url") if why else "")
    changed = done["足した"] + done["直した"] + done["外した"]
    rc = 0
    if changed:
        bad = media_problems(m, d)                           # 前からの行も合わせて見る（ここで落ちたら何も書かない）
        if bad:
            for b in bad:
                print("決まりに触れる:", b)
            print("何も書いていない")
            return 1
        save_media(m)
        d["modified"] = today_jst()
        save(d)
        rc = build(check=False)
        if article and not rc:
            rc = person_pages()
    for k in ("足した", "直した", "外した", "受けなかった", "変わりなし"):
        print(k, done[k])
    return rc or (1 if one and done["受けなかった"] else 0)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("add", help="配信済みになった本を1行足し、1本の頁を作る")
    p.add_argument("--outlet", required=True, choices=sorted(OUTLETS))
    p.add_argument("--url", required=True, help="配信後の住所")
    p.add_argument("--title", required=True, help="配信した題（配信先の頁の字のまま）")
    p.add_argument("--page", required=True, help="関係する自社の頁（/research/2026-12）か蓄電所マーケットの頁")
    p.add_argument("--date", help="配信の日 YYYY-MM-DD（省くと今日・日本時間）")
    p.add_argument("--no-fetch", action="store_true", help="配信先を読まずに足す（配信済みを目で確かめたときだけ。1本の頁は作らない）")
    p.add_argument("--html", help="保存してある配信先の頁（配信先につながらない所で、読む代わりに渡す）")
    p.add_argument("--lang", choices=["ja", "en"], default="ja", help="配信した本の言葉（en の頁は /en/newsroom/<slug>）")
    p.add_argument("--alt", help="同じ発表を別の言葉で配信した本の id（互いを対にする）")
    p.add_argument("--image", help="本文が指す自社の頁の図（リポジトリに在る PNG。例 /research/2026-12/f4.png）")
    p.add_argument("--market", help="話題に合う蓄電所マーケットの入口（例 https://dealroom.scix.co.jp/catalog/area/chugoku）")
    p.add_argument("--file", action="append", default=[], help="計算の元のファイル（手元の .xlsx・.pdf。何本でも。検査で落ちた物は付けずに訳を出す）")
    p = sub.add_parser("body", help="もう一覧に在る本の1本の頁を、配信先の頁から作る・作り直す")
    p.add_argument("--id", help="1本だけ")
    p.add_argument("--missing", action="store_true", help="本文をまだ持っていない本の全部")
    p.add_argument("--html", help="保存してある配信先の頁（--id と使う）")
    p.add_argument("--html-dir", help="保存してある配信先の頁の置き場（<id>.html）")
    p.add_argument("--image", help="本文が指す自社の頁の図（--id と使う）")
    p.add_argument("--market", help="話題に合う蓄電所マーケットの入口（--id と使う）")
    p.add_argument("--file", action="append", default=[], help="計算の元のファイル（手元の .xlsx・.pdf。--id と使う）")
    p.add_argument("--sleep", type=float, default=2.0, help="配信先を続けて読むときの間（秒）")
    p = sub.add_parser("media-add", help="「メディアでの紹介」に、当社の発表が載った媒体の頁の行を足す・直す・外す")
    p.add_argument("--from", dest="rows", metavar="rows.json", help="行の配列（確かめ済みの物。媒体の頁は読み直さない）")
    p.add_argument("--drop", nargs="+", metavar="ID", help="消えた頁の行を外す")
    p.add_argument("--outlet", help="媒体の名前（媒体の頁に出ている名前。表記ゆれは OUTLET_NAMES の表が寄せる）")
    p.add_argument("--url", help="媒体の頁の住所（https）")
    p.add_argument("--title", help="題（媒体の頁の字のまま）")
    p.add_argument("--date", help="媒体の頁の公開の日 YYYY-MM-DD")
    p.add_argument("--release", help="元になった当社の発表の id（releases.json の id。編集部の記事で決められない時だけ省ける）")
    p.add_argument("--kind", choices=MEDIA_KINDS, default="article", help="article＝編集部・記者の記事／carried＝当社の発表の掲載")
    p.add_argument("--lang", choices=["ja", "en"], default="ja", help="媒体の頁の言葉")
    p.add_argument("--no-fetch", action="store_true", help="媒体の頁を読まずに足す（題・当社の名前・種類を確かめ済みのときだけ）")
    p.add_argument("--html", help="保存してある媒体の頁（読む代わりに渡す）")
    a = ap.parse_args()
    if a.cmd == "add":
        return cmd_add(a)
    if a.cmd == "media-add":
        return cmd_media_add(a)
    if a.cmd == "body":
        if (a.html or a.image or a.market or a.file) and not a.id:
            raise SystemExit("--html・--image・--market・--file は --id と使う")
        return cmd_body(a)
    return build(check=a.check)


if __name__ == "__main__":
    sys.exit(main())
