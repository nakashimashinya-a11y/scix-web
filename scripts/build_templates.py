#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「書式・手引き」の棚（/templates）と、書式1つ（1式）ごとの頁（/template-<名>）を、文のデータから作る。

足し方（3行）:
  1. ファイルを files/forms/ に置く。
  2. scripts/data/templates/template-<名>.md を1つ足す（who＝だれの棚に出すか・card＝札の1行・@files＝落とす物）。
  3. python3 scripts/build_templates.py を回す（棚の札・頁・sitemap・まとめて落とす zip ができる）→ python3 scripts/build_llms_txt.py
中身の無い棚（who に当たる書式が無い組）は出さない＝「作成中」「近日公開」は書かない。

重みと場面の組（2026-12-27 中島「必須・できれば・あまり必要じゃないけど場合によって、を分けてメリハリつける」「人間は1段で大量に並ぶと嫌になる」）。どれも無くてもよく、無い頁は前と同じ形で出る:
  ## @files
  ### 説明する前 | 市の窓口に聞いた後、家を回る前に      ← 場面の組（1つの組は7点まで）
  - files/forms/a.docx | 名前.docx | 何に使うか | 必須 | 訳や条件   ← 重みは 必須・できれば・場合による の3つだけ。場合による には条件が要る（「農地がある時だけ」）
  ## @mazu     頭の帯「急ぐ人は、この○点だけ」。- files/forms/a.docx | なぜ要るか1行（5点まで・@files に在る物だけ）
  ## @omomi    3つの言葉の意味は重みがあれば決まり文で出る。この頁だけの一言を足す時に書く（無くてよい）
契約書の類（_hub.json の quiet に書いた頁）は、頭の注意書きを枠で出し、当社の宣伝を出さない:
  ## @lead     「はじめに読んでください。」より前＝題の下の1行（無ければ card の文）、後ろ＝頁の頭の枠に1文ずつ出る。この言葉が無ければ --check が止める
  @market は書けない。蓄電所マーケット・売り買いの相談の行き先は、足もとの帯と、スマホの固定のボタンからも外れる（<html data-quiet> を header.js が見る）
組の中は 必須→できれば→場合による の順に並べ直す。まとめて落とす zip は、重みごとのフォルダに分ける。

畳む段（2026-12-27。開いた時に見える字を6,000字までにして、残りを消さずに置く）。無い頁は前と同じ形で出る:
  ## @motto 市の決まりの例 | shi      ← この行から後ろの章を、1つずつ畳む。| の後ろは、ほかの頁から飛ぶための印（/template-x#shi。無くてよい）
  （ここに書いた段落は、組の見出しの下にそのまま出る）
  ## 章の題                            ← 畳む章。題だけで中身が分かるように書く。1つの組は7つまで
@motto の在る頁では、よくある質問（1問目だけ開く）・前後の仕事で使う書式・出典も畳む。

    python3 scripts/build_templates.py          # 書く
    python3 scripts/build_templates.py --check  # 書かずに、ずれ・決まりに触れた所・無いファイルを見る（あれば 1）

2026-12-25 中島「このテンプレート集は多分実務で使うからコラムとは別だよね。どうホームページにする？」→「作って」・
「事業者、購入者、自治体、建設会社に必要な書式を全部用意しよう」。書式は日本語だけなので、英語・中国語の頁は作らず、英中のメニューからも結ばない。
本文の書式（段落・並び・表・リンク）は build_guides.py と同じ。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import glob
import html
import html.parser
import io
import json
import os
import re
import sys
import unicodedata
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_guides as G  # noqa: E402
import build_ga_tag as ga_tag  # noqa: E402
import build_template_thumbs as TH  # noqa: E402
import check_office_files as CO  # noqa: E402
import templates_minaoshi as MN  # noqa: E402  # 「元の決まりを、◯年◯月◯日に全部見直しました」（毎月の見直しの回が _minaoshi.json を書いた後だけ出る）

DATA = os.path.join(ROOT, "scripts", "data", "templates")
BASE = G.BASE
HUB = "/templates"
KIND = {".docx": "Word", ".xlsx": "Excel", ".pptx": "PowerPoint", ".pdf": "PDF", ".zip": "まとめて（zip）"}
KCLS = {".xlsx": "x", ".pptx": "p", ".zip": "z"}   # 種類の札の色（Word と PDF は青のまま）
NOTE = ("この書式は、だれでも無料で使えます。自分の会社に合わせて直して使ってください。一般的な見本で、法律の助言ではありません。"
        "使う前に、弁護士など専門の方と、市町村や電力会社の窓口で確かめてください。")
e = lambda s: html.escape(s, quote=True)  # noqa: E731

CSS = """
.tp-wrap{max-width:1072px;margin:0 auto;padding:40px 24px 72px}
.tp-wrap h2{scroll-margin-top:84px}
html[data-side=form][data-page="/templates"]{--art:url(/img/forms/hero.webp)}
@media(min-width:1100px){html[data-page="/templates"] body .article-header:not(.x-top)::before{width:clamp(300px,29vw,400px)!important;height:94%!important}html[data-page="/templates"] body .article-header.fit-tight:not(.x-top)::before{display:block!important}html[data-page="/templates"] .article-header .header-desc{max-width:540px!important;text-wrap:pretty}}
.tp-q{margin:0 0 14px;font-size:21px;font-weight:900;line-height:1.5;color:#0B1530}
.tp-who{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:0 0 14px;padding:0;list-style:none}
.tp-who.n5{grid-template-columns:repeat(5,minmax(0,1fr))}
.tp-who li{margin:0;padding:0;list-style:none}
.tp-who button{display:flex;flex-direction:column;align-items:center;width:100%;height:100%;padding:14px 12px 16px;border:2px solid #DCE3EF;border-radius:20px;background:#fff;color:#1F2A48;font:inherit;text-align:center;cursor:pointer;transition:border-color .15s,box-shadow .15s,transform .15s}
.tp-who button:hover{border-color:var(--acc);box-shadow:0 8px 20px rgba(31,42,72,.10);transform:translateY(-2px)}
.tp-who button[aria-pressed=true]{border-color:var(--acc-2);background:var(--acc-soft);box-shadow:0 0 0 2px var(--acc-2) inset}
.tp-who img{width:92px;height:92px}
.tp-who b{display:block;margin:8px 0 2px;font-size:16.5px;font-weight:900;line-height:1.4;color:#0B1530}
.tp-who span{display:block;font-size:13px;line-height:1.6;color:#4A5568}
.tp-find{display:flex;flex-wrap:wrap;align-items:center;gap:10px 16px;margin:0 0 34px}
.tp-more+.tp-find{margin-top:20px}
.tp-find input{flex:1 1 320px;min-width:0;height:50px;padding:0 18px;border:2px solid #C9D2E3;border-radius:999px;background:#fff;color:#0B1530;font:inherit;font-size:16px}
.tp-find input:focus{outline:0;border-color:var(--acc-2);box-shadow:0 0 0 3px var(--acc-soft)}
.tp-now{margin:0;font-size:14.5px;font-weight:700;color:#1F2A48}
.tp-clear{padding:8px 16px;border:1px solid #C9D2E3;border-radius:999px;background:#fff;color:var(--acc-2);font:inherit;font-size:14px;font-weight:800;cursor:pointer}
.tp-wrap [hidden]{display:none!important}
.tp-dan h2,.tp-dan p,.tp-who span,.tp-who b,.tp-top b{word-break:auto-phrase;text-wrap:balance}
.tp-road{margin:0;padding:0;list-style:none}
.tp-road>li{position:relative;display:grid;grid-template-columns:232px minmax(0,1fr);gap:28px;margin:0;padding:0 0 32px;list-style:none}
.tp-road>li::before{content:"";position:absolute;left:115px;top:20px;bottom:0;width:0;border-left:4px dotted #A9D8DF}
.tp-road>li.last::before{display:none}
.tp-dan{position:relative;align-self:start;padding:0 0 8px;background:var(--m-bg,#FFFCF5);text-align:center}
.tp-dan img{display:block;width:232px;height:auto;margin:0 auto}
.tp-dan i{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;margin:0 0 4px;border-radius:50%;background:var(--acc-2);color:#fff;font-style:normal;font-size:17px;font-weight:900;line-height:1}
.tp-dan h2{margin:0!important;padding:0!important;border:0!important;font-size:19px!important;line-height:1.45!important;color:#0B1530}
.tp-dan h2::before,.tp-dan h2::after{display:none!important}
.tp-dan p{margin:4px 0 0;font-size:13.5px;line-height:1.7;color:#4A5568}
.tp-sets{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-content:start}
.tp-set{display:flex;flex-direction:column;padding:18px 18px 16px;border:1px solid #DCE3EF;border-radius:20px;background:#fff;color:#1F2A48;text-decoration:none;box-shadow:0 4px 14px rgba(31,42,72,.05);transition:border-color .15s,box-shadow .15s,transform .15s}
.tp-set:hover{border-color:var(--acc);box-shadow:0 12px 26px rgba(31,42,72,.13);transform:translateY(-2px)}
.tp-set.wide{grid-column:1/-1}
.tp-top{display:flex;align-items:baseline;justify-content:space-between;gap:12px}
.tp-top b{font-size:18px;font-weight:900;line-height:1.45;color:#0B1530}
.tp-top em{flex:0 0 auto;font-style:normal;font-size:14px;font-weight:800;color:var(--acc-2)}
.tp-top em strong{font-size:22px;font-weight:900}
.tp-pics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:12px 0 0}
.tp-set.wide .tp-pics{grid-template-columns:repeat(6,minmax(0,1fr))}
.tp-pic{display:flex;flex-direction:column;min-width:0}
.tp-set:not(.wide) .tp-pic:nth-child(n+4){display:none}
.tp-pg{position:relative;display:block;overflow:hidden;aspect-ratio:1/1.18;border:1px solid #D3DBE8;border-radius:8px;background:#fff}
.tp-pg img{display:block;width:100%;height:100%;object-fit:cover;object-position:left top}
.tp-pg u{position:absolute;right:5px;bottom:5px;padding:1px 7px;border-radius:5px;background:#1D4ED8;color:#fff;font-size:11.5px;font-weight:800;line-height:1.6;text-decoration:none}
.tp-pg u.x{background:#0F7A52}
.tp-pg u.p{background:#B7410E}
.tp-pic small{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;margin:6px 0 0;font-size:12.5px;line-height:1.5;color:#24304A}
.tp-foot{display:flex;align-items:center;justify-content:space-between;gap:8px 12px;margin-top:auto;padding-top:12px}
.tp-foot span{flex:1 1 0;min-width:0;font-size:12.5px;line-height:1.5;color:#667085}
.tp-foot strong{flex:0 0 auto;white-space:nowrap;padding:6px 14px;border-radius:999px;background:var(--acc-soft);color:var(--acc-2);font-size:14px;font-weight:800;line-height:1.5}
.tp-set:hover .tp-foot strong{background:var(--acc-2);color:#fff}
.tp-read{grid-column:1/-1;margin:0;font-size:14px;line-height:1.8;color:#4A5568}
.tp-read a{color:var(--acc-2);font-weight:700}
.tp-names{margin:0 0 8px;border:1px solid #DCE3EF;border-radius:20px;background:#fff}
.tp-names summary{padding:16px 22px;font-size:16.5px;font-weight:900;line-height:1.6;color:#0B1530;cursor:pointer}
.tp-all{columns:2;column-gap:36px;margin:0;padding:4px 22px 18px}
.tp-all>div{break-inside:avoid;margin:0 0 22px}
.tp-all b{font-size:15.5px;font-weight:800;line-height:1.6}
.tp-all b a{color:#0B1530;text-decoration:none}
.tp-all ul{margin:4px 0 0;padding:0;list-style:none}
.tp-all li{display:flex;justify-content:space-between;gap:12px;margin:0;padding:6px 0;border-top:1px solid #E8EDF5;font-size:14.5px;line-height:1.6;list-style:none}
.tp-all li a{color:#1F2A48;text-decoration:none}
.tp-all a:hover{text-decoration:underline}
.tp-all li i{flex:0 0 auto;font-style:normal;font-size:12.5px;font-weight:800;color:#1D4ED8}
.tp-all li i.x{color:#0F7A52}
.tp-all li i.p{color:#B7410E}
.tp-none{margin:0 0 24px;padding:18px 22px;border-radius:16px;background:var(--acc-soft);font-size:15px;line-height:1.8}
.tp-dl{margin:0 0 32px;padding:0;list-style:none;border:1px solid #DCE3EF;border-radius:16px;background:#fff;overflow:hidden}
.tp-dl li{margin:0;padding:0;list-style:none;border-top:1px solid #E8EDF5}
.tp-dl li:first-child{border-top:0}
.article-body .tp-dl a{display:grid;grid-template-columns:76px 62px minmax(0,1fr) auto;gap:4px 16px;align-items:center;padding:12px 18px;border:0;color:#1F2A48;text-decoration:none}
.article-body .tp-dl a:hover{background:var(--acc-soft)}
.article-body .tp-dl .tp-pg{width:76px}
.article-body .tp-dl .tp-pg img{margin:0;border-radius:0;box-shadow:none}
.article-body .tp-dl .tp-zip{display:flex;align-items:center;justify-content:center;border:0;background:var(--acc-soft);aspect-ratio:auto;height:54px;font-size:26px}
.tp-kind{padding:3px 0;border-radius:6px;background:#EAF1FF;color:#1D4ED8;font-size:12.5px;font-weight:800;text-align:center;line-height:1.5}
.tp-kind.x{background:#E3F6EC;color:#0F7A52}
.tp-kind.p{background:#FCEBE1;color:#A33A0B}
.tp-kind.z{background:#1F2A48;color:#fff}
.tp-dl b{display:block;font-size:15.5px;font-weight:800;line-height:1.5;color:#0B1530}
.tp-dl small{display:block;font-size:13.5px;font-weight:400;line-height:1.6;color:#4A5568}
.tp-go{font-size:13.5px;font-weight:800;color:var(--acc-2);white-space:nowrap}
.tp-note{margin:40px 0 0;font-size:13.5px;line-height:1.85;color:#4A5568}
.tp-more{margin:36px 0 0;padding:18px 22px;border-radius:16px;background:var(--acc-soft);font-size:15px;line-height:1.9}
.tp-more a{color:var(--acc-2);font-weight:700}
@media(max-width:1000px){.tp-set.wide .tp-pics{grid-template-columns:repeat(4,minmax(0,1fr))}.tp-set.wide .tp-pic:nth-child(n+5){display:none}}
@media(max-width:1000px){.tp-who.n5{grid-template-columns:repeat(6,minmax(0,1fr))}.tp-who.n5 li{grid-column:span 2}.tp-who.n5 li:nth-child(n+4){grid-column:span 3}}
@media(max-width:860px){.tp-who{grid-template-columns:repeat(2,minmax(0,1fr))}.tp-road>li{grid-template-columns:minmax(0,1fr);gap:14px}.tp-road>li::before{display:none}
.tp-dan{display:grid;grid-template-columns:132px minmax(0,1fr);column-gap:14px;align-items:center;text-align:left}.tp-dan img{grid-row:1/4;width:132px}.tp-dan i{align-self:end}.tp-dan p{align-self:start}}
@media(max-width:600px){.tp-who.n5{grid-template-columns:repeat(2,minmax(0,1fr))}.tp-who.n5 li,.tp-who.n5 li:nth-child(n+4){grid-column:auto}.tp-who.n5 li:last-child{grid-column:1/-1}.tp-who.n5 li:last-child button{display:grid;grid-template-columns:72px minmax(0,1fr);column-gap:14px;text-align:left}.tp-who.n5 li:last-child img{grid-row:1/3}.tp-who.n5 li:last-child b{align-self:end;margin-top:0}.tp-who.n5 li:last-child span{align-self:start}
html[data-side=form] body .article-header:not(.x-top)::before{top:8px!important;height:50px!important}.tp-wrap{padding:28px 16px 56px}.tp-who button{padding:10px 8px 12px}.tp-who img{width:72px;height:72px}.tp-who b{font-size:15.5px}.tp-find input{flex-basis:100%}
.tp-sets{grid-template-columns:minmax(0,1fr)}.tp-set.wide .tp-pics{grid-template-columns:repeat(3,minmax(0,1fr))}.tp-set.wide .tp-pic:nth-child(n+4){display:none}.tp-all{columns:1;padding:4px 16px 14px}
.article-body .tp-dl a{grid-template-columns:64px minmax(0,1fr);gap:4px 14px;padding:14px}.article-body .tp-dl .tp-pg{grid-row:1/4;width:64px;align-self:start}.tp-kind{justify-self:start;padding:3px 12px}.tp-go{grid-column:2}}
"""

# 重み: ことば → (印, CSS の名, zip のフォルダ, 意味)。増やさない・言い換えない
OMOMI = {
    "必須": ("●", "w1", "1_必須", "無いと、法律や決まりに反する・仕事が止まる・大きな損や事故になる"),
    "できれば": ("○", "w2", "2_できれば", "無くても進む。あると、後のもめ事ややり直しが減る"),
    "場合による": ("△", "w3", "3_場合による", "当てはまる時だけ要る。どんな時かは、名前の上に書いてある"),
}
MAZU_MAX, KUMI_MAX = 5, 7
FOLD_MAX, MIERU_MAX = 7, 6000   # 1つの組で畳む章の数・開いた時に見える字の数

# 重み・組・帯のある頁にだけ足す（無い頁の HTML を変えない）
CSS_OMOMI = """
.tp-tag{display:inline-block;padding:1px 10px;border:1.5px solid var(--acc-2);border-radius:999px;background:#fff;color:var(--acc-2);font-size:12.5px;font-style:normal;font-weight:800;line-height:1.6;white-space:nowrap}
.tp-tag.w1{background:var(--acc-2);color:#fff}
.tp-tag.w3{border:1.5px dashed #8590A6;color:#4A5568}
.tp-mazu{margin:0 0 44px;border:3px solid var(--acc-2);border-radius:22px;background:var(--acc-2);overflow:hidden;box-shadow:0 10px 26px rgba(31,42,72,.10)}
.article-body .tp-mazu h2{margin:0!important;padding:13px 24px!important;background:var(--acc-2)!important;color:#fff!important;font-size:25px!important;line-height:1.4!important}
.tp-mazu h2 b{margin:0 2px;color:#FFE27A;font-size:1.34em;font-weight:900}
.tp-mazu ul{display:grid;gap:20px;margin:0;padding:20px 22px 18px;background:#fff;list-style:none}
.tp-mazu ul{grid-template-columns:repeat(3,minmax(0,1fr))}
.tp-mazu.n2 ul{grid-template-columns:repeat(2,minmax(0,1fr))}
.tp-mazu.n4 ul{grid-template-columns:repeat(4,minmax(0,1fr))}
.tp-mazu.n1 ul{grid-template-columns:minmax(0,1fr)}
@media(min-width:601px){.tp-mazu.n5 ul{grid-template-columns:repeat(6,minmax(0,1fr))}.tp-mazu.n5 li{grid-column:span 2}.tp-mazu.n5 li:nth-child(n+4){grid-column:span 3}}
.tp-mazu li{margin:0;padding:0;list-style:none}
.article-body .tp-mazu a{display:flex;flex-direction:column;height:100%;border:0;color:#1F2A48;font-weight:400;text-decoration:none}
.article-body .tp-mazu .tp-pg{aspect-ratio:auto;height:172px;border-width:2px}
.article-body .tp-mazu .tp-pg img{height:auto;margin:0;border-radius:0;box-shadow:none}
.tp-mz{display:block;margin:12px 0 12px}
.tp-mz b{display:block;font-size:17.5px;font-weight:900;line-height:1.45;color:#0B1530}
.tp-mz small{display:block;margin-top:3px;font-size:14px;line-height:1.65;color:#36425E}
.tp-btn{display:block;margin-top:auto;padding:9px 12px;border-radius:999px;background:#C2560A;color:#fff;font-size:15px;font-weight:900;line-height:1.5;text-align:center}
.article-body .tp-mazu.n1 a{display:grid;grid-template-columns:312px minmax(0,1fr);gap:0 22px}
.article-body .tp-mazu.n1 .tp-pg{grid-row:1/3}
.tp-mazu.n1 .tp-btn{justify-self:start;min-width:240px}
.tp-mazu a:hover .tp-btn{background:#9C4306}
.tp-bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px 18px;margin:0 0 14px}
.article-body .tp-bar h2{margin:0!important;font-size:23px!important}
.article-body .tp-bar a{padding:7px 16px;border:1.5px solid var(--acc-2);border-radius:999px;background:#fff;color:var(--acc-2);font-size:14px;font-weight:800;line-height:1.5;text-decoration:none}
.article-body .tp-bar a:hover{background:var(--acc-2);color:#fff}
.tp-omomi{margin:0 0 30px;padding:14px 18px;border-radius:14px;background:var(--acc-soft)}
.tp-omomi dl{margin:0}
.tp-omomi div{display:grid;grid-template-columns:104px minmax(0,1fr);gap:0 12px;align-items:baseline;padding:3px 0}
.tp-omomi dt{margin:0}
.tp-omomi dd{margin:0;font-size:14px;line-height:1.65;color:#1F2A48}
.article-body .tp-omomi p{margin:6px 0 0;font-size:14px;line-height:1.7}
.tp-gr{margin:0 0 34px}
.article-body .tp-gr h3{display:flex;align-items:baseline;gap:10px;margin:0 0 2px;font-size:20px;font-weight:900;line-height:1.45}
.tp-gr h3 span{font-size:14px;font-weight:800;color:var(--acc-2)}
.article-body .tp-gr>p{margin:0 0 10px;font-size:14.5px;line-height:1.7;color:#4A5568}
.tp-gr>p,.tp-tags em,.tp-mz small{word-break:auto-phrase;text-wrap:pretty}
.tp-gr .tp-dl{margin:0}
.article-body .tp-gr .tp-dl a{grid-template-columns:68px minmax(0,1fr) auto;gap:4px 16px;padding:9px 18px 9px 22px;background:#FBFCFE}
.article-body .tp-gr .tp-dl a:hover{background:var(--acc-soft)}
.article-body .tp-gr .tp-dl .tp-pg{justify-self:center;width:46px;border-radius:5px}
.article-body .tp-gr .tp-dl .w1 a{padding:13px 18px 13px 16px;border-left:6px solid var(--acc-2);background:#fff}
.article-body .tp-gr .tp-dl .w1 a:hover{background:var(--acc-soft)}
.article-body .tp-gr .tp-dl .w1 .tp-pg{width:68px;border-radius:8px}
.tp-tags{display:flex;flex-wrap:wrap;align-items:center;gap:2px 9px;margin:0 0 3px}
.tp-tags em{font-size:13px;font-style:normal;font-weight:400;line-height:1.6;color:#36425E}
.w3 .tp-tags em{font-weight:700;color:#1F2A48}
.tp-gr .tp-dl b{font-size:15px;font-weight:700}
.tp-gr .tp-dl .w1 b{font-size:17px;font-weight:900}
.tp-gr .tp-dl small{font-size:13px}
.tp-gr .tp-go{display:flex;flex-direction:column;align-items:center;gap:3px}
.tp-gr .tp-kind{min-width:58px;padding:1px 8px}
@media(min-width:1100px){.tp-mazu{margin-left:-176px;margin-right:-176px}}
@media(max-width:600px){.article-body .tp-mazu h2{padding:11px 16px!important;font-size:20px!important}
.article-body .tp-mazu ul{grid-template-columns:minmax(0,1fr)!important;gap:0;padding:2px 14px}
.tp-mazu li+li{border-top:1px solid #DCE3EF}
.article-body .tp-mazu a,.article-body .tp-mazu.n1 a{display:grid;grid-template-columns:88px minmax(0,1fr);gap:0 14px;padding:14px 0}.tp-mazu.n1 .tp-btn{justify-self:stretch;min-width:0}
.article-body .tp-mazu .tp-pg{grid-row:1/3;align-self:start;height:98px}.article-body .tp-mazu .tp-pg u{right:3px;bottom:3px;padding:0 6px;font-size:11px}
.tp-mz{margin:0 0 8px}.tp-mz b{font-size:16.5px}.tp-mz small{font-size:13.5px;line-height:1.6}.tp-btn{margin-top:0;padding:7px 10px;font-size:14.5px}
.article-body .tp-bar h2{font-size:20px!important}.tp-omomi{padding:10px 12px}.tp-omomi dd{font-size:13px;line-height:1.55}
.article-body .tp-gr .tp-dl a{grid-template-columns:52px minmax(0,1fr);gap:4px 12px;padding:11px 12px 11px 16px}.article-body .tp-gr .tp-dl .tp-pg{grid-row:1/3;width:40px}
.article-body .tp-gr .tp-dl .w1 a{padding:13px 12px 13px 10px}.article-body .tp-gr .tp-dl .w1 .tp-pg{width:52px}
.tp-gr .tp-go{flex-direction:row;gap:10px}}
"""
# 畳む段（@motto）のある頁にだけ足す
CSS_FOLD = """
.tp-motto{margin:52px 0 0}
.tp-motto>p{margin:0 0 14px}
.tp-fold{margin:0 0 10px;border:1px solid #DCE3EF;border-radius:14px;background:#fff}
.tp-fold[open]{border-color:var(--acc-2)}
.tp-fold>summary{display:flex;align-items:center;gap:12px;padding:13px 18px;border-radius:14px;cursor:pointer;list-style:none}
.tp-fold>summary::-webkit-details-marker{display:none}
.tp-fold>summary:hover{background:var(--acc-soft)}
.tp-fold>summary:focus-visible{outline:3px solid var(--acc-2);outline-offset:2px}
.article-body .tp-fold>summary h3{flex:1 1 0;min-width:0;margin:0;font-size:16.5px;font-weight:800;line-height:1.6;color:#0B1530;word-break:auto-phrase;text-wrap:pretty}
.tp-fold>summary::after{content:"＋";flex:0 0 auto;width:28px;height:28px;border-radius:50%;background:var(--acc-soft);color:var(--acc-2);font-size:16px;font-weight:900;line-height:28px;text-align:center}
.tp-fold[open]>summary::after{content:"－";background:var(--acc-2);color:#fff}
.tp-in{padding:4px 20px 8px;overflow-wrap:anywhere}
.tp-in>:first-child{margin-top:8px}
.article-body .tp-in h4{margin:22px 0 8px;font-size:16px;font-weight:800;line-height:1.6;color:#0B1530}
.tp-in .table-wrap{margin:12px 0 20px}
.article-body .comparison-table td a{color:var(--acc-2);font-weight:700}
.tp-in .comparison-table th,.tp-in .comparison-table td{padding:9px 12px}
details.faq-item{padding:0}
details.faq-item>summary.faq-q{margin:0;padding:15px 34px 15px 0;position:relative;cursor:pointer;list-style:none}
details.faq-item>summary::-webkit-details-marker{display:none}
details.faq-item>summary::after{content:"＋";position:absolute;right:4px;top:15px;font-weight:900;color:var(--acc-2)}
details.faq-item[open]>summary::after{content:"－"}
details.faq-item>.faq-a{padding:0 0 18px}
@media(max-width:600px){.tp-fold>summary{padding:12px 14px}.article-body .tp-fold>summary h3{font-size:15.5px}.tp-in{padding:2px 14px 6px}.tp-in .comparison-table.w3{min-width:540px}.tp-in .comparison-table.w5{min-width:720px}}
"""
# 印刷の時は全部開き、終わったら戻す。#印 で来た時に、その段が畳んであれば開く
JS_FOLD = """
(function(){
  var q=function(s){return [].slice.call(document.querySelectorAll(s))}, was=[];
  addEventListener('beforeprint',function(){ was=q('.article-body details:not([open])'); was.forEach(function(d){d.open=true}) });
  addEventListener('afterprint',function(){ was.forEach(function(d){d.open=false}); was=[] });
  function go(){ var x=location.hash&&document.getElementById(decodeURIComponent(location.hash.slice(1))), d=x&&x.closest('details'); if(d&&!d.open){d.open=true; x.scrollIntoView()} }
  addEventListener('hashchange',go); go();
})();
"""
# 契約書の類の頁の、頭の注意書きの枠（いちばん先に目に入る所に、開いたまま出す）
CSS_YOMU = """
.tp-yomu{margin:0 0 34px;padding:18px 24px 16px;border:3px solid #C2560A;border-radius:18px;background:#FFF6E9}
.article-body .tp-yomu h2{background:none!important;display:flex;align-items:center;gap:10px;margin:0 0 8px!important;padding:0!important;border:0!important;font-size:21px!important;line-height:1.45!important;color:#8A3A05}
.article-body .tp-yomu h2::before{content:"!";flex:0 0 auto;position:static!important;display:flex!important;align-items:center;justify-content:center;width:30px!important;height:30px!important;margin:0!important;border-radius:50%!important;background:#C2560A!important;color:#fff;font-size:19px;font-weight:900;line-height:1}
.article-body .tp-yomu h2::after{display:none!important}
.article-body .tp-yomu ul{columns:2;column-gap:34px;margin:0;padding:0;list-style:none}
.article-body .tp-yomu li{position:relative;break-inside:avoid;margin:0;padding:4px 0 4px 16px;list-style:none;font-size:15px;line-height:1.7;color:#1F2A48;word-break:auto-phrase;text-wrap:pretty}
.article-body .tp-yomu li::before{content:"";position:absolute;left:0;top:.95em;width:7px;height:7px;border-radius:50%;background:#C2560A}
@media(max-width:760px){.tp-yomu{padding:16px 16px 12px}.article-body .tp-yomu h2{font-size:19px!important}.article-body .tp-yomu ul{columns:1}.article-body .tp-yomu li{font-size:14.5px;line-height:1.65}}
"""
YOMU = "はじめに読んでください。"
MKT_RX = re.compile(r'href="(?:https://dealroom\.scix\.co\.jp[^"]*|/(?:transfer|sourcing|sell-form|partners|investors|fund|request|projects)(?:[#?/][^"]*)?)"')
CSS_OMOMI_HUB = """
.tp-1st{margin:7px 0 0;font-size:13.5px;font-weight:800;line-height:1.5;color:var(--acc-2)}
.tp-1st+.tp-pics{margin-top:6px}
.tp-pic.first .tp-pg{border:2px solid var(--acc-2)}
.tp-m{display:inline-block;width:1.4em;font-weight:800;color:#667085}
.tp-m.w1{color:var(--acc-2)}
.tp-all li a:has(.tp-m){padding-left:1.4em;text-indent:-1.4em}
.tp-all .tp-m{text-indent:0}
.tp-mk{margin:0;padding:0 22px 8px;font-size:13.5px;line-height:1.7;color:#4A5568}
@media(max-width:600px){.tp-mk{padding:0 16px 8px}}
"""


def split_who(s: str) -> list:
    """使う人を「、」か「・」で区切る。「銀行・リース」は組の名前なので切らない。"""
    return [x.strip().replace("＋", "・") for x in re.split(r"[、,・]", s.replace("銀行・リース", "銀行＋リース")) if x.strip()]


def read_file_line(s: str) -> dict:
    c = [x.strip() for x in s.split("|")]
    p, name, what, omomi, why = (c + [""] * 4)[:5]
    return {"path": p, "name": unicodedata.normalize("NFC", name), "what": what, "ext": os.path.splitext(p)[1].lower(), "omomi": omomi, "why": why, "cols": len(c)}


def read_kumi(lines: list) -> list:
    """@files を場面の組に分ける。「### 名前 | いつ使うか」の無い頁は、名前の無い組1つ。組の中は重みの順（同じ重みは書いた順）。"""
    out = [{"name": "", "when": "", "files": []}]
    for x in lines:
        if x.startswith("### "):
            name, _, when = x[4:].partition("|")
            out.append({"name": name.strip(), "when": when.strip(), "files": []})
        elif x.startswith("- "):
            out[-1]["files"].append(read_file_line(x[2:]))
    order = list(OMOMI)
    for k in out:
        k["files"].sort(key=lambda f: order.index(f["omomi"]) if f["omomi"] in OMOMI else len(order))
    return out if out[0]["files"] or len(out) == 1 else out[1:]


def read_mazu(lines: list, files: list) -> list:
    by = {f["path"]: f for f in files}
    out = []
    for x in lines:
        if x.startswith("- "):
            p, _, why = x[2:].partition("|")
            out.append({"path": p.strip(), "why": why.strip(), "f": by.get(p.strip())})
    return out


def omomi_errs(d: dict) -> list:
    """重み・組・帯の書き方の間違い（--check が止める）。"""
    errs, seen = [], set()
    named = [k for k in d["kumi"] if k["name"]]
    for f in d["files"]:
        w, b = f["omomi"], os.path.basename(f["path"])
        if w and w not in OMOMI:
            errs.append(f"重みの言葉は {'・'.join(OMOMI)} の3つだけ: {b}（{w[:20]}）")
        if w == "場合による" and not f["why"]:
            errs.append(f"「場合による」なのに、どんな時かが無い: {b}")
        if f["why"] and not w:
            errs.append(f"条件や訳だけがあって、重みが無い: {b}")
        if f["cols"] > 5:
            errs.append(f"1点の行の | の区切りが多い（5つまで）: {b}")
        if f["path"] in seen:
            errs.append(f"同じ物が2回ある: {b}")
        seen.add(f["path"])
    for k in d["kumi"]:
        n = len(k["files"])
        if n > KUMI_MAX and (named or d["weighted"]):
            errs.append(f"1つの組は{KUMI_MAX}点まで: {k['name'] or '組の名前が無い所'}（{n}点）")
        if named and not k["name"]:
            errs.append(f"場面の組（### の行）の前に、落とす物が{n}点ある")
        if k["name"] and not n:
            errs.append(f"落とす物の無い組: {k['name']}")
    if len(d["mazu"]) > MAZU_MAX:
        errs.append(f"「急ぐ人は、この○点だけ」は{MAZU_MAX}点まで（{len(d['mazu'])}点）")
    for m in d["mazu"]:
        if not m["f"]:
            errs.append(f"@mazu の物が @files に無い: {m['path']}")
        elif not m["why"]:
            errs.append(f"@mazu に、なぜ要るかが無い: {os.path.basename(m['path'])}")
    # 棚と頁の「まずこれだけ」と、下の一覧の「● 必須」は、同じ物を同じ順に（棚は「まず『必須』だけを選んでください」と言う・2026-12-28）
    must, first = [f["path"] for f in d["files"] if f["omomi"] == "必須"], [m["path"] for m in d["mazu"] if m["f"]]
    if must != first and not errs:
        name = lambda xs: "・".join(os.path.basename(x) for x in xs) or "無し"  # noqa: E731
        errs.append(f"「まずこれだけ」と「必須」が合わない（物か順）: @mazu＝{name(first)} ／ 必須＝{name(must)}")
    return errs


def omomi_notes(d: dict) -> list:
    """止めないが、書いた人に知らせる事（重みの付け忘れ）。「まずこれだけ」と必須のずれは omomi_errs が止める。"""
    if not d["weighted"]:
        return ["@omomi があるのに、重みの付いた物が無い（言葉の意味は出ない）"] if any(k == "@omomi" for k, _ in d["sections"]) else []
    return [f"重みの無い物がある: {os.path.basename(f['path'])}" for f in d["files"] if not f["omomi"]]


def read_motto(sections: list) -> tuple[list, list]:
    """本文の章を、開いて出す章と、畳む組（@motto）に分ける。@motto の後ろの章はその組に入り、ほかの @ の段か出典で組が終わる。"""
    opened, groups, cur = [], [], None
    for k, v in sections:
        if k == "@motto" or k.startswith("@motto "):
            name, _, mark_ = k[6:].partition("|")
            cur = {"name": name.strip(), "id": mark_.strip(), "say": v, "chapters": []}
            groups.append(cur)
        elif k.startswith("@") or k == "出典":
            cur = None
        else:
            (cur["chapters"] if cur else opened).append((k, v))
    return opened, groups


def motto_errs(d: dict) -> list:
    """畳む段の書き方の間違い（--check が止める）。"""
    errs, seen = [], {"mazu", "zenbu", "faq", "shutten"}
    for g in d["motto"]:
        n = len(g["chapters"])
        if not g["name"]:
            errs.append("@motto に、組の名前が無い")
        if not n:
            errs.append(f"@motto の中に、畳む章が無い: {g['name']}")
        if n > FOLD_MAX:
            errs.append(f"@motto の1つの組は{FOLD_MAX}つまで: {g['name']}（{n}つ）")
        if g["id"] and not re.match(r"^[a-z][a-z0-9-]*$", g["id"]):
            errs.append(f"@motto の印は、小さい英字と数字だけ: {g['id']}")
        if g["id"] in seen:
            errs.append(f"@motto の印が、ほかと同じ: {g['id']}")
        seen.add(g["id"] or f"-{len(seen)}")
    return errs


class _Mieru(html.parser.HTMLParser):
    """開いた時に見える字だけを拾う（頭の題から、足の前まで。閉じた details は見出しだけ）。"""
    VOID = ("br", "img", "meta", "link", "input", "hr", "source", "wbr")

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.st, self.on, self.n = [], False, 0

    def handle_starttag(self, t, a):
        a = dict(a)
        if t in self.VOID:
            return
        self.on = self.on or "article-header" in (a.get("class") or "").split()
        self.st.append((t, t in ("script", "style", "noscript") or "hidden" in a, t == "details" and "open" not in a))

    def handle_endtag(self, t):
        for i in range(len(self.st) - 1, -1, -1):
            if self.st[i][0] == t:
                del self.st[i:]
                break

    def handle_comment(self, s):
        self.on = self.on and "ScienceX Footer" not in s

    def handle_data(self, s):
        if self.on and not any(x[1] or (x[2] and not any(y[0] == "summary" for y in self.st[i + 1:])) for i, x in enumerate(self.st)):
            self.n += len(re.sub(r"\s", "", s))


def mieru(page: str) -> int:
    p = _Mieru()
    p.feed(page)
    return p.n


def load() -> tuple[dict, list]:
    hub = json.load(open(os.path.join(DATA, "_hub.json"), encoding="utf-8"))
    items = []
    for p in sorted(glob.glob(os.path.join(DATA, "template-*.md"))):
        d = G.read_data(p)
        d["who"] = split_who(d.get("who", ""))
        d["order"] = int(d.get("order", "50"))
        sec = dict((k, v) for k, v in d["sections"])
        d["kumi"] = read_kumi(sec.get("@files", []))
        d["files"] = [f for k in d["kumi"] for f in k["files"]]
        d["open"], d["motto"] = read_motto(d["sections"])
        d["mazu"] = read_mazu(sec.get("@mazu", []), d["files"])
        d["weighted"] = any(f["omomi"] in OMOMI for f in d["files"])
        if d.get("zip"):
            z = read_file_line(d["zip"])
            z["what"] = f"{len(d['files'])}点をまとめてダウンロード"
            d["zip"] = z
        items.append(d)
    items.sort(key=lambda d: (d["order"], d["slug"]))
    return hub, items


def zip_bytes(d: dict) -> bytes:
    """まとめて落とす zip。日付を固定し、中身が同じなら同じ物になる。重みのある物は、重みごとのフォルダに入れる。
    日本語の名前には zipfile が UTF-8 の旗（0x800）を付けるので、Mac でも Windows でも同じ字で開く。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for f in d["files"]:
            zi = zipfile.ZipInfo((OMOMI[f["omomi"]][2] + "/" if f["omomi"] in OMOMI else "") + f["name"], (2026, 1, 1, 0, 0, 0))
            zi.external_attr = 0o644 << 16
            z.writestr(zi, open(os.path.join(ROOT, f["path"]), "rb").read())
    return buf.getvalue()


def webp_dims(path: str) -> str:
    """WebP の幅と高さを width・height の属性にする（読む前に場所を取る＝頁がずれない）。読めなければ空。"""
    with open(path, "rb") as fh:
        b = fh.read(30)
    if b[:4] != b"RIFF" or b[8:12] != b"WEBP":
        return ""
    if b[12:16] == b"VP8 ":
        w, h = int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    elif b[12:16] == b"VP8L":
        n = int.from_bytes(b[21:25], "little")
        w, h = (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1
    else:
        w, h = int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
    return f' width="{w}" height="{h}"'


LAZY = ' loading="lazy"'


def kcls(f: dict) -> str:
    return f" class={KCLS[f['ext']]}" if f["ext"] in KCLS else ""


def pic(f: dict, lazy: bool = True) -> str:
    """書式の1頁目の小さい絵。まだ無い物は、種類の札だけの白い紙。"""
    b = TH.base(f["path"])
    p = os.path.join(TH.OUT, b + ".webp")
    img = f'<img src="/img/forms/p/{e(b)}.webp"{webp_dims(p)} alt=""{LAZY if lazy else ""} decoding="async">' if os.path.isfile(p) else ""
    return f'<span class="tp-pg">{img}<u{kcls(f)}>{KIND.get(f["ext"], "")}</u></span>'


def label(f: dict) -> str:
    return re.sub(r"^[0-9]{2} |[.][a-z]+$", "", f["name"].replace("_", " "))


def no_ext(f: dict) -> str:
    return re.sub(r"\.[a-z]+$", "", f["name"]).replace("_", " ")


def mark(f: dict) -> str:
    return re.sub(r"[^a-z0-9-]", "", os.path.splitext(os.path.basename(f["path"]))[0].lower())


def kinds(d: dict) -> str:
    n: dict = {}
    for f in d["files"]:
        n[KIND.get(f["ext"], "")] = n.get(KIND.get(f["ext"], ""), 0) + 1
    return "・".join(f"{k} {v}点" for k, v in n.items())


def dl_html(d: dict) -> str:
    rows = []
    for f in ([d["zip"]] if d.get("zip") else []) + d["files"]:
        first = f is d["files"][0]   # 開いた画面に入る1枚目は、後回し（lazy）にしない
        cls = " " + KCLS[f["ext"]] if f["ext"] in KCLS else ""
        kind = "まとめて" if f["ext"] == ".zip" else KIND.get(f["ext"], "")
        name = re.sub(r"\.[a-z]+$", "", f["name"]).replace("_", " ")
        p = '<span class="tp-pg tp-zip" aria-hidden="true">🗂️</span>' if f["ext"] == ".zip" else re.sub(r"<u.*?</u>", "", pic(f, not first))
        rows.append(f'<li><a href="/{e(f["path"])}" download="{e(f["name"])}" data-cta="download" data-cta-target="{mark(f)}">{p}'
                    f'<span class="tp-kind{cls}">{kind}</span><span><b>{e(name)}</b><small>{e(f["what"])}</small></span><span class="tp-go">ダウンロード ↓</span></a></li>')
    return '<ul class="tp-dl">\n' + "\n".join(rows) + "\n</ul>"


def a_dl(f: dict, place: str = "download") -> str:
    """落とすリンクの頭。place は押された場所の名（帯からか、一覧からかを分けて数える）。"""
    return f'<a href="/{e(f["path"])}" download="{e(f["name"])}" data-cta="{place}" data-cta-target="{mark(f)}">'


def tag(w: str) -> str:
    return f'<i class="tp-tag {OMOMI[w][1]}">{OMOMI[w][0]} {w}</i>' if w in OMOMI else ""


def dot(f: dict) -> str:
    """名前の一覧に付ける印だけ（意味は一覧の頭に1回）。"""
    w = f["omomi"]
    return f'<span class="tp-m {OMOMI[w][1]}" role="img" aria-label="{w}">{OMOMI[w][0]}</span>' if w in OMOMI else ""


def mazu_html(d: dict) -> str:
    """頭の帯「急ぐ人は、この○点だけ」。帯の物は、下の一覧の「● 必須」と同じ（違えば omomi_errs が止める）。
    section でなく div で囲う（theme.css が、section の中の並びのリンクに下線を引く）。"""
    ms = [m for m in d["mazu"] if m["f"]]
    if not ms:
        return ""
    lis = "\n".join(
        f'<li>{a_dl(m["f"], "download-first")}{pic(m["f"], False)}<span class="tp-mz"><b>{e(no_ext(m["f"]))}</b><small>{e(m["why"])}</small></span>'
        f'<span class="tp-btn">{KIND.get(m["f"]["ext"], "")} をダウンロード ↓</span></a></li>' for m in ms)
    return f'<div class="tp-mazu n{min(len(ms), MAZU_MAX)}" role="region" aria-labelledby="mazu">\n<h2 id="mazu">急ぐ人は、この<b>{len(ms)}点</b>だけ</h2>\n<ul>\n{lis}\n</ul>\n</div>\n\n'


def kumi_html(d: dict, note: str) -> str:
    """場面の組ごとの落とす物。必須は大きく濃く、ほかは小さく控えめに。"""
    out = []
    for k in d["kumi"]:
        rows = []
        for f in k["files"]:
            li = f'<li class="{OMOMI[f["omomi"]][1]}">' if f["omomi"] in OMOMI else "<li>"
            t = tag(f["omomi"]) + (f'<em>{e(f["why"])}</em>' if f["why"] else "")
            t = f'<span class="tp-tags">{t}</span>' if t else ""
            x = " " + KCLS[f["ext"]] if f["ext"] in KCLS else ""
            rows.append(f'{li}{a_dl(f)}{re.sub("<u.*?</u>", "", pic(f))}<span>{t}<b>{e(no_ext(f))}</b><small>{e(f["what"])}</small></span>'
                        f'<span class="tp-go"><span class="tp-kind{x}">{KIND.get(f["ext"], "")}</span>ダウンロード ↓</span></a></li>')
        h = (f'<h3>{e(k["name"])}<span>{len(k["files"])}点</span></h3>\n' if k["name"] else "") + (f'<p>{e(k["when"])}</p>\n' if k["when"] else "")
        out.append(f'<div class="tp-gr">\n{h}<ul class="tp-dl">\n' + "\n".join(rows) + "\n</ul>\n</div>")
    z = d.get("zip")
    zp = f'{a_dl(z)}🗂️ {len(d["files"])}点をまとめてダウンロード ↓</a>' if z else ""
    title = "使う場面から選ぶ" if any(k["name"] for k in d["kumi"]) else "全部の書式"
    imi = ""
    if d["weighted"]:
        imi = '<div class="tp-omomi">\n<dl>\n' + "\n".join(f"<div><dt>{tag(w)}</dt><dd>{v[3]}</dd></div>" for w, v in OMOMI.items()) + "\n</dl>\n" + ("<p>まとめてダウンロードすると、この印ごとのフォルダに分かれています。</p>\n" if z else "") + (note + "\n" if note else "") + "</div>\n\n"
    return f'<div class="tp-bar"><h2 id="zenbu">{title}</h2>{zp}</div>\n{imi}' + "\n".join(out)


def head(title: str, desc: str, me: str, slug_note: str, lds: list, css: str = "", quiet: bool = False) -> str:
    c = G.L["ja"]
    url = BASE + me
    return f"""<!DOCTYPE html>
<html lang="ja"{" data-quiet" if quiet else ""}>
<head>
<link rel="icon" type="image/svg+xml" href="/img/favicon.svg">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
{ga_tag.TAGS}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<!-- scripts/build_templates.py が scripts/data/templates/{slug_note} から作る頁（手で直さない） -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="style" href="{c['font']}" onload="this.onload=null;this.rel='stylesheet'">
<noscript><link rel="stylesheet" href="{c['font']}"></noscript>
<style>
{G.CSS % {"family": c["family"]}}{CSS}{css}</style>
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="ja" href="{url}">
<link rel="alternate" hreflang="x-default" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}{c['og_img']}">
<meta property="og:site_name" content="ScienceX">
<meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{BASE}{c['og_img']}">
{chr(10).join(G.jsonld(x) for x in lds)}
<link rel="stylesheet" href="/theme.css">
</head>
<body>
<script src="/header.js"></script>
"""


def crumb(trail: list) -> str:
    fam = G.L["ja"]["family"]
    out = []
    for name, href in trail:
        out.append(f'<a href="{href}" style="color:#555555;text-decoration:none">{e(name)}</a>' if href else f'<span style="color:#8C8C8C">{e(name)}</span>')
    return (f'<nav data-scix-breadcrumb aria-label="breadcrumb" style="max-width:760px;margin:0 auto;padding:14px 24px 0;font-family:{fam};'
            'font-size:12.5px;line-height:1.6;color:#8C8C8C">' + '<span style="color:#C49A3C;margin:0 7px">›</span>'.join(out) + "</nav>")


def hero(tag: str, h1: str, lead: str) -> str:
    return f"""<div class="article-header">
  <div class="header-inner">
    <div class="header-meta">
      <span class="header-tag">{e(tag)}</span>
    </div>
    <h1>{e(h1)}</h1>
    <p class="header-desc">{e(lead)}</p>
  </div>
</div>
"""


def ld_common(title: str, desc: str, me: str, d: dict, trail: list, typ: str) -> list:
    url = BASE + me
    org = {"@type": "Organization", "@id": G.ORG_ID, "name": "ScienceX", "alternateName": ["サイエンスエックス", "サイエンスエックス株式会社"],
           "url": BASE + "/", "logo": {"@type": "ImageObject", "url": BASE + "/img/logo-navy.png"}}
    page = {"@context": "https://schema.org", "@type": typ, "@id": url + "#webpage", "url": url, "name": title, "description": desc, "inLanguage": "ja",
            "isPartOf": {"@type": "WebSite", "@id": G.SITE_ID, "url": BASE + "/", "name": "ScienceX"}, "author": org, "publisher": {"@id": G.ORG_ID},
            "datePublished": d["published"], "dateModified": d["modified"], "isAccessibleForFree": True, "breadcrumb": {"@id": url + "#breadcrumb"}}
    bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": BASE + (h or me)} for i, (n, h) in enumerate(trail, 1)]}
    return [page, bc]


def footer(quiet: bool = False) -> str:
    s = open(os.path.join(G.DATA, "_parts", "footer.ja.part"), encoding="utf-8").read().rstrip("\n")
    return "\n".join(x for x in s.split("\n") if not MKT_RX.search(x)) if quiet else s


def lead_split(d: dict, lead: str) -> tuple[str, list]:
    """契約書の類の頁の @lead を、題の下の1行と、頭の枠に出す注意書き（1文ずつ）に分ける。"""
    line, mark_, rest = lead.partition(YOMU)
    if not mark_:
        return lead, []
    line = line.strip() or d.get("card", "").strip().rstrip("。") + "。"
    return line, [x.strip() + "。" for x in rest.split("。") if x.strip()]


def yomu_html(says: list) -> str:
    if not says:
        return ""
    return (f'<div class="tp-yomu" role="note" aria-labelledby="yomu">\n<h2 id="yomu">はじめに読んでください</h2>\n<ul>\n'
            + "\n".join(f"<li>{e(x)}</li>" for x in says) + "\n</ul>\n</div>\n\n")


JS = """
(function(){
  var q=function(s,r){return [].slice.call((r||document).querySelectorAll(s))}, who='', box=document.getElementById('tp-kw');
  var norm=function(s){return (s||'').normalize('NFKC').toLowerCase().replace(/[\\u30a1-\\u30f6]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-96)})};
  function draw(){
    var kw=norm(box.value).split(/\\s+/).filter(Boolean), n=0, last=null;
    q('.tp-road>li').forEach(function(li){
      var on=[];
      q('.tp-set',li).forEach(function(c){ var ok=!who||(' '+c.getAttribute('data-who')+' ').indexOf(' '+who+' ')>=0; c.hidden=!ok; c.classList.remove('wide'); if(ok){on.push(c); n+=+c.getAttribute('data-n')} });
      q('.tp-read',li).forEach(function(p){ p.hidden=!!who&&(' '+p.getAttribute('data-who')+' ').indexOf(' '+who+' ')<0 });
      if(on.length%2) on[0].classList.add('wide');
      li.hidden=!on.length||!!kw.length; li.classList.remove('last'); if(on.length) last=li;
    });
    if(last) last.classList.add('last');
    var det=document.getElementById('zenbu'), hit=0;
    q('.tp-all>div').forEach(function(d){
      var any=0, set=norm(d.getAttribute('data-k'));
      q('li',d).forEach(function(li){ var t=norm(li.textContent+' '+li.getAttribute('data-k'))+' '+set, ok=kw.every(function(k){return t.indexOf(k)>=0}); li.hidden=!ok; if(ok) any++ });
      d.hidden=!any; hit+=any;
    });
    if(kw.length) det.open=true; else if(det.getAttribute('data-auto')) det.open=false;
    det.setAttribute('data-auto', kw.length?'1':''); det.hidden=!!kw.length&&!hit;
    document.getElementById('tp-none').hidden=!(kw.length&&!hit);
    q('.tp-who button').forEach(function(b){ b.setAttribute('aria-pressed', String(b.getAttribute('data-who')===who)) });
    var name=who&&document.querySelector('.tp-who button[data-who="'+who+'"] b').textContent;
    document.getElementById('tp-now').textContent=kw.length?'「'+box.value.trim()+'」の書式 '+hit+'点':(who?name+'が使う書式 '+n+'点':'全部で '+n+'点');
    document.getElementById('tp-clear').hidden=!who&&!kw.length;
  }
  q('.tp-who button').forEach(function(b){ b.addEventListener('click',function(){ var w=b.getAttribute('data-who'); who=who===w?'':w; box.value=''; draw(); try{history.replaceState(null,'',who?'#'+b.id:location.pathname+location.search)}catch(_){}} ) });
  box.addEventListener('input',function(){ if(box.value.trim()&&who){ who=''; try{history.replaceState(null,'',location.pathname+location.search)}catch(_){} } draw() });
  document.getElementById('tp-clear').addEventListener('click',function(){ who=''; box.value=''; draw(); try{history.replaceState(null,'',location.pathname+location.search)}catch(_){} });
  var h=location.hash&&document.getElementById(location.hash.slice(1));
  if(h&&h.getAttribute('data-who')) who=h.getAttribute('data-who');
  if(location.hash==='#zenbu') document.getElementById('zenbu').open=true;
  draw();
})();
"""


def render_hub(hub: dict, items: list) -> tuple[str, list]:
    """棚: 使う人を選ぶ → 段ごとに、場面の絵と、書式の1頁目が見える札 → 名前の一覧（畳む・探すと開く）。同じ1式は1回だけ出す（2026-12-26 中島「すごく画面がそっけない。わかりにくい」）。"""
    links, listed, road = [], [], []
    by = {d["slug"]: d for d in items}
    left = set(by) - {x for st in hub["stages"] for x in st["sets"]}
    assert not left, f"_hub.json の stages に無い1式: {sorted(left)}"
    gid = {x["who"]: x["id"] for x in hub["groups"]}
    lost = sorted({w for d in items for w in d["who"]} - set(gid))
    assert not lost, f"_hub.json の groups に無い使う人: {lost}"
    say = {x["who"]: x["say"] for x in hub["groups"]}
    stages = [(i, st, [by[x] for x in st["sets"] if x in by]) for i, st in enumerate(hub["stages"], 1)]
    stages = [x for x in stages if x[2]]
    for i, st, ds in stages:
        cards = []
        for j, d in enumerate(ds):
            name = hub["names"].get(d["slug"], d["h1"])
            first = [m["f"]["path"] for m in d["mazu"] if m["f"]]   # 「まずこれだけ」の物を先に見せる
            show = sorted(d["files"], key=lambda f: (first.index(f["path"]) if f["path"] in first else len(first), "使い方" in f["name"]))[:6]
            pics = "".join(f'<span class="tp-pic{" first" if f["path"] in first else ""}">{pic(f)}<small>{e(re.sub("^蓄電所の", "", label(f)))}</small></span>' for f in show)
            once = f'<span class="tp-1st">まずこれだけ {len(first)}点</span>' if first else ""
            wide = " wide" if len(ds) % 2 and j == 0 else ""
            cards.append(f'<a class="tp-set{wide}" href="/{d["slug"]}" target="_top" data-who="{" ".join(gid[w] for w in d["who"])}" data-n="{len(d["files"])}">'
                         f'<span class="tp-top"><b>{e(name)}</b><em><strong>{len(d["files"])}</strong>点</em></span>{once}<span class="tp-pics">{pics}</span>'
                         f'<span class="tp-foot"><span>使う人: {e("、".join(say[w] for w in d["who"]))}</span><strong>中を見てダウンロード →</strong></span></a>')
            links.append("/" + d["slug"])
            listed.append(("/" + d["slug"], d["h1"]))
        yomu = [x for x in hub["links"] if x["stage"] == i]   # 落とす物でない頁は、札と分けて1行で置く
        for x in yomu:
            links.append(x["href"])
            listed.append((x["href"], x["name"]))
        cards += [f'<p class="tp-read" data-who="{" ".join(gid[w] for w in x["who"])}">{e(x["kind"])}: <a href="{e(x["href"])}" target="_top">{e(x["name"])}</a>（{e(x["card"])}）</p>' for x in yomu]
        road.append(f'<li{" class=last" if i == stages[-1][0] else ""}>\n<div class="tp-dan"><img src="/img/forms/dan-{i}.svg" width="260" height="170" alt=""{"" if i == 1 else " loading=lazy"}><i>{i}</i><h2 id="dan-{i}">{e(st["name"])}</h2><p>{e(st["when"])}</p></div>\n'
                    f'<div class="tp-sets">\n' + "\n".join(cards) + "\n</div>\n</li>")
    groups = [x for x in hub["groups"] if any(x["who"] in d["who"] for d in items)]
    who = "\n".join(f'<li><button type="button" id="{x["id"]}" data-who="{x["id"]}" aria-pressed="false"><img src="/img/forms/hito-{x["id"]}.svg" width="120" height="120" alt=""><b>{e(x["say"])}</b><span>{e(x["what"])}</span></button></li>'
                    for x in groups)
    num = sum(len(d["files"]) for d in items)
    must = sum(f["omomi"] == "必須" for d in items for f in d["files"])   # 棚の頭の {M}（「必須」の点数）
    mina = MN.hub_box(MN.load(DATA), hub["_labels"])
    zen = "\n".join(
        f'<div data-k="{e(d["h1"])} {e(hub["names"].get(d["slug"], ""))}"><b><a href="/{d["slug"]}" target="_top">{e(d["h1"])}</a></b>\n<ul>' + "".join(
            f'<li data-k="{e((f["what"] + " " + f["omomi"]).strip())}">{a_dl(f)}{dot(f)}{e(label(f))}</a><i{kcls(f)}>{KIND.get(f["ext"], "")}</i></li>' for f in d["files"]) + "</ul></div>"
        for d in {d["slug"]: d for _, _, ds in stages for d in ds}.values())
    mk = '<p class="tp-mk">' + "　".join(f"{v[0]} {w}" for w, v in OMOMI.items()) + "</p>\n" if any(d["weighted"] for d in items) else ""
    main = (f'<p class="tp-q">どの立場で使いますか？</p>\n<ul class="tp-who{" n5" if len(groups) == 5 else ""}">\n{who}\n</ul>\n<p class="tp-more">{e(hub["groups_note"])}</p>\n{mina}'
            f'<div class="tp-find"><input id="tp-kw" type="search" autocomplete="off" aria-label="書式の名前で探す" placeholder="名前で探す（例: 同意書、工程表、見積もり）"><p class="tp-now" id="tp-now" aria-live="polite">全部で {num}点</p><button type="button" class="tp-clear" id="tp-clear" hidden>全部を見る</button></div>\n'
            '<p class="tp-none" id="tp-none" hidden>その名前の書式は、まだありません。短い言葉で探し直すか、お問い合わせから教えてください。</p>\n'
            '<ol class="tp-road">\n' + "\n".join(road) + "\n</ol>\n\n"
            f'<details class="tp-names" id="zenbu"><summary>名前の一覧から、すぐダウンロード（{num}点）</summary>\n{mk}<div class="tp-all">\n{zen}\n</div>\n</details>')
    trail = [("ホーム", "/"), (hub["h1"], "")]
    lds = ld_common(hub["title"], hub["description"], HUB, hub, trail, "CollectionPage")
    lds[0]["mainEntity"] = {"@id": BASE + HUB + "#itemlist"}
    lds.append({"@context": "https://schema.org", "@type": "ItemList", "@id": BASE + HUB + "#itemlist", "name": hub["h1"], "numberOfItems": len(listed),
                "itemListElement": [{"@type": "ListItem", "position": i, "url": BASE + h, "name": n} for i, (h, n) in enumerate(listed, 1)]})
    css = CSS_OMOMI_HUB if any(d["weighted"] or d["mazu"] for d in items) else ""
    body = (head(hub["title"], hub["description"], HUB, "", lds, css + (MN.CSS if mina else "")) + crumb(trail) + "\n" + hero("無料・登録なし", hub["h1"], hub["lead"].replace("{N}", str(num)).replace("{M}", str(must))) +
            '<div class="tp-wrap">\n' + main +
            '\n\n<p class="tp-more">ほしい書式が無い時は、<a href="/contact" target="_top" data-cta="end" data-cta-target="contact">お問い合わせ</a>から教えてください。どんな場面で使うかを1行で書いていただければ、足す順を決める参考にします。</p>\n'
            f'<p class="tp-note">{e(hub["scope"])}{e(NOTE)}</p>\n</div>\n<script>{JS}</script>\n\n{footer()}\n</body>\n</html>\n')
    return body, links + ["/contact"]


def siblings(slug: str, stages: list) -> list:
    """同じ段と、その前後の段の書式（自分を除く・並びは棚の順）。1つの紙を使う人が、次に要る紙へ進むための並び。"""
    at = next(i for i, st in enumerate(stages) if slug in st["sets"])
    return [x for st in stages[max(0, at - 1):at + 2] for x in st["sets"] if x != slug]


def fold(title: str, inner: str, mark_: str = "") -> str:
    """1つの章を畳む。中の小見出し（h3）は、章の題（h3）の下になるよう h4 にする。"""
    i = f' id="{e(mark_)}"' if mark_ else ""
    # 3列からの表は、スマホで字をつぶさず横に送る（幅は CSS の w3・w5）
    inner = re.sub(r'<table class="comparison-table">(<thead><tr>.*?</tr>)', lambda m: f'<table class="comparison-table{" w5" if m[1].count("<th ") > 4 else " w3" if m[1].count("<th ") > 2 else ""}">{m[1]}', inner)
    return f'<details class="tp-fold"{i}><summary><h3>{e(title)}</h3></summary>\n<div class="tp-in">\n{inner.replace("<h3>", "<h4>").replace("</h3>", "</h4>")}\n</div></details>'


def motto_html(d: dict, ctx: dict) -> str:
    out = []
    for g in d["motto"]:
        i = f' id="{e(g["id"])}"' if g["id"] else ""
        out.append(f'<div class="tp-motto">\n<h2{i}>{e(g["name"])}</h2>\n{G.blocks(g["say"], ctx)}\n' + "\n".join(fold(k, G.blocks(v, ctx)) for k, v in g["chapters"]) + "\n</div>")
    return "\n".join(out)


def also_html(d: dict, hub: dict, h1: dict) -> str:
    rows = "\n".join(f'<li><a href="/{x}" target="_top">{e(h1[x])}</a>（{e(hub["names"].get(x, ""))}）</li>' for x in siblings(d["slug"], hub["stages"]) if x in h1)
    if rows and d["motto"]:
        return "\n" + fold("前後の仕事で使う書式", f"<ul>\n{rows}\n</ul>") + "\n"
    return f'\n<h2>前後の仕事で使う書式</h2>\n<ul>\n{rows}\n</ul>\n' if rows else ""


def render_item(d: dict, generated: dict, hub: dict, h1: dict) -> tuple[str, list, list]:
    me = "/" + d["slug"]
    ctx = {"generated": generated, "errors": [], "links": [], "where": d["slug"], "cta": None}
    sec = {k: v for k, v in d["sections"] if k.startswith("@")}
    lead = " ".join(x.strip() for x in sec.get("@lead", []) if x.strip()) or d["description"]
    quiet = d["slug"] in hub.get("quiet", [])
    lead, says = lead_split(d, lead) if quiet else (lead, [])
    src = [v for k, v in d["sections"] if k == "出典"]
    body = "\n".join(f"<h2>{e(k)}</h2>\n" + G.blocks(v, ctx) for k, v in d["open"])
    folds = motto_html(d, ctx)
    faqs = G.faq_items(sec.get("@faq", []), ctx)
    if folds:
        faq = "\n".join(f'<details class="faq-item"{" open" if i == 0 else ""}><summary class="faq-q">{e(q)}</summary>\n  <div class="faq-a">{a}</div>\n</details>' for i, (q, a) in enumerate(faqs))
    else:
        faq = "\n".join(f'<div class="faq-item">\n  <div class="faq-q">{e(q)}</div>\n  <div class="faq-a">{a}</div>\n</div>' for q, a in faqs)
    tldr = G.blocks(sec.get("@tldr", []), ctx)
    src_html = f'\n<h2>出典</h2>\n<div class="tp-src">{G.blocks(src[0], ctx)}</div>' if src else ""
    if src and folds:
        inner = G.blocks(src[0], dict(ctx, links=[]))
        src_html = "\n" + fold(f"出典（元の資料 {inner.count('<a ')}本）", f'<div class="tp-src">{inner}</div>', "shutten")
    ctx["cta"] = "end"
    mk = G.blocks(sec.get("@market", []), ctx)
    ctx["cta"] = None
    trail = [("ホーム", "/"), ("書式・手引き", HUB), (d["h1"], "")]
    lds = ld_common(d["title"], d["description"], me, d, trail, "WebPage")
    lds[0]["hasPart"] = [{"@type": "DigitalDocument", "name": re.sub(r"\.[a-z]+$", "", f["name"]).replace("_", " "), "url": BASE + "/" + f["path"],
                          "inLanguage": "ja", "isAccessibleForFree": True} for f in d["files"]]
    new = d["weighted"] or bool(d["mazu"]) or any(k["name"] for k in d["kumi"])
    dl = mazu_html(d) + kumi_html(d, G.blocks(sec.get("@omomi", []), ctx)) if new else dl_html(d)
    mina = MN.item_line(MN.load(DATA), hub["_labels"], {d["slug"] + ".md"} | {os.path.basename(f["path"]) for f in d["files"]})
    page = (head(d["title"], d["description"], me, d["slug"] + ".md", lds, (CSS_OMOMI if new else "") + (CSS_FOLD if folds else "") + (CSS_YOMU if says else "") + (MN.CSS if mina else ""), quiet) + crumb(trail) + "\n" + hero("書式・無料・登録なし", d["h1"], lead) +
            f'<div class="article-body">\n<a target="_top" href="{HUB}" class="back-link">← 書式・手引きの一覧</a>\n\n{yomu_html(says)}{dl}\n\n'
            f'<div class="highlight-box">\n<div class="box-label">3行で言うと</div>\n{tldr}\n</div>\n\n{body}\n\n{folds}' + ("\n\n" if folds else "")
            + (f'<section id="faq">\n<h2>よくある質問</h2>\n{faq}\n</section>\n' if faqs else "") + also_html(d, hub, h1) + src_html +
            f'\n{mina}<p class="tp-note">{e(NOTE)}</p>\n' + (f'<div class="tp-more">{mk}</div>\n' if mk else "") + "</div>\n" + (f"<script>{JS_FOLD}</script>\n" if folds else "") + f"\n{footer(quiet)}\n</body>\n</html>\n")
    if quiet and not says:
        ctx["errors"].append(f"{d['slug']}: 契約書の類の頁なのに、@lead に「{YOMU}」からの注意書きが無い（枠が出ない）")
    if quiet and (mk or MKT_RX.search(page)):
        ctx["errors"].append(f"{d['slug']}: 契約書の類の頁に、当社の宣伝の行き先がある（{(MKT_RX.search(page) or ['@market'])[0]}）")
    return page, ctx["errors"], ctx["links"]


def check(rel: str, page: str, links: list, d: dict | None) -> list:
    errs = []
    vis = G.visible_text(page)
    txt = html.unescape(re.sub(r"<[^>]+>", " ", vis))
    for rx, why in G.BANNED:
        m = rx.search(vis) if "href" in rx.pattern else rx.search(txt)
        if m:
            errs.append(f"{rel}: {why}（{m.group(0)[:30]}）")
    for w in ("作成中", "近日公開", "準備中"):
        if w in txt:
            errs.append(f"{rel}: まだ無い物を書いている（{w}）")
    for h in links:
        if not h.startswith("http") and not h.startswith("#") and not G.file_of(h) and h.strip("/") + ".html" not in (d or {}).get("_made", []):
            errs.append(f"{rel}: 行き先の頁が無い {h}")
    n = len(re.findall(r'href="https://dealroom\.scix\.co\.jp[^"]*"', page.split("<!-- ScienceX Footer")[0]))
    if n > 1:
        errs.append(f"{rel}: 蓄電所マーケットの案内は1つまで（{n}）")
    if d and "files" in d:
        errs += [f"{rel}: {x}" for x in omomi_errs(d) + motto_errs(d)]
        for f in d["files"]:
            if not os.path.isfile(os.path.join(ROOT, f["path"])):
                errs.append(f"{rel}: ファイルが無い {f['path']}")
            else:   # 本物の Word・Excel でだけ出る壊れ（かっこの数・窓枠の跡・行の割れ）
                errs += [f"{rel}: {e}" for e in CO.errs_of(os.path.join(ROOT, f["path"]))]
        if not d["files"] or not d["who"]:
            errs.append(f"{rel}: 落とす物か、だれの棚かが無い")
    return errs


SM_BEGIN = "  <!-- 書式・手引き（scripts/build_templates.py が書く・手で直さない） -->"
SM_END = "  <!-- /書式・手引き -->"


def sitemap_text(hub: dict, items: list) -> str:
    rows = []
    for me, mod, pr in [(HUB, hub["modified"], "0.8")] + [("/" + d["slug"], d["modified"], "0.7") for d in items]:
        u = BASE + me
        rows.append(f'  <url><loc>{u}</loc><xhtml:link rel="alternate" hreflang="ja" href="{u}"/><xhtml:link rel="alternate" hreflang="x-default" href="{u}"/>'
                    f"<priority>{pr}</priority><lastmod>{mod}</lastmod></url>")
    block = SM_BEGIN + "\n" + "\n".join(rows) + "\n" + SM_END
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    if SM_BEGIN in sm:
        return re.sub(re.escape(SM_BEGIN) + r".*?" + re.escape(SM_END), lambda _m: block, sm, count=1, flags=re.S)
    return sm.replace("</urlset>", block + "\n</urlset>", 1)


def mark_errs(out: dict, links: dict) -> list:
    """頁の中の印（/template-x#shi）が、行き先の頁に在るか。"""
    errs = []
    for rel, hs in links.items():
        for h in sorted({h for h in hs if "#" in h and not h.startswith("http")}):
            to, _, m = h.partition("#")
            f = to.strip("/") + ".html" if to else rel
            page = out.get(f) or (open(os.path.join(ROOT, G.file_of(to)), encoding="utf-8").read() if to and G.file_of(to) else "")
            if page and m and f'id="{m}"' not in page:
                errs.append(f"{rel}: 行き先の頁に、その印が無い {h}")
    return errs


def build() -> tuple[dict, list]:
    hub, items = load()
    mi = MN.load(DATA)
    hub["modified"] = max([hub["modified"], mi["date"] if mi else ""] + [d["modified"] for d in items])
    hub["_labels"] = MN.labels(items, label)
    made = ["templates.html"] + [d["slug"] + ".html" for d in items]
    generated = {"/" + d["slug"]: G.SUFFIX_RX.sub("", d["title"]) for d in items}
    out: dict = {}
    page, links = render_hub(hub, items)
    errs = check("templates.html", page, links, {"_made": made})
    out["templates.html"] = page
    alinks = {"templates.html": links}
    for d in items:
        d["_made"] = made
        page, er, links = render_item(d, generated, hub, {x["slug"]: x["h1"] for x in items})
        rel = d["slug"] + ".html"
        errs += er + check(rel, page, links, d)
        out[rel], alinks[rel] = page, links
        if d.get("zip"):
            out[d["zip"]["path"]] = zip_bytes(d)
    out["sitemap.xml"] = sitemap_text(hub, items)
    return out, errs + mark_errs(out, alinks)


def main() -> int:
    if "--check" not in sys.argv:
        ng = TH.make([f["path"] for d in load()[1] for f in d["files"]])   # 書式の1頁目の絵。足りない物だけ
        if ng:
            print(f"絵の足りない書式 {len(ng)}点（種類の札だけの紙の絵で出す）: {', '.join(ng[:5])}")
    out, errs = build()
    drift = []
    for r, p in out.items():
        fp, b = os.path.join(ROOT, r), p if isinstance(p, bytes) else p.encode("utf-8")
        if not os.path.isfile(fp) or open(fp, "rb").read() != b:
            drift.append(r)
            if "--check" not in sys.argv:
                open(fp, "wb").write(b)
    for x in errs:
        print("決まり:", x)
    for d in load()[1]:
        for x in omomi_notes(d):
            print(f"知らせ（止めない）: {d['slug']}.html: {x}")
        n = mieru(out[d["slug"] + ".html"]) if d["motto"] else 0
        if n > MIERU_MAX:
            print(f"知らせ（止めない）: {d['slug']}.html: 開いた時に見える字が{MIERU_MAX:,}字を越えている（{n:,}字）。@motto の後ろへ移す")
    if "--check" in sys.argv:
        for r in drift:
            print(f"ずれ: {r}（python3 scripts/build_templates.py を回す）")
        print(f"書式の頁 {sum(r.endswith('.html') for r in out)} 本・ずれ {len(drift)}・決まりの指摘 {len(errs)}")
        return 1 if drift or errs else 0
    print(f"書いた: {', '.join(drift) or 'なし'}（決まりの指摘 {len(errs)}）")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
