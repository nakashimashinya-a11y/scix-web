#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「蓄電所の市場ノート」（旧名 系統用蓄電池の月報・Drive の _作成物/<YYYYMM>_月報/）から、公開のページを焼く。
2026-11-03 改名（「月報」は他社の名称と紛らわしく、社内用に見えたため）。表に出る語に「月報」「レポート」を使わない。
2026-11-25 住所を /report から /research へ移した（中島「市場レポートは https://www.scix.co.jp/research の URL のほうがいいよね」）。
  /research は入口（頭は ENTRY＝前の手書きの research.html の字のまま）と月号の一覧の段（#monthly）の1枚。古い /report… は vercel.json の 308 で新しい住所へ。

2026-11-01 新設。ただしコラムは代表が書くので、
コラムとは別の「レポート」（毎月の機械発行のデータ月報）として /research と /research/<YYYY-MM> に置く。

読むもの（Drive。リポジトリには置かない）:
  ~/マイドライブ/9_システム/_作成物/<YYYYMM>_月報/蓄電所の市場ノート_<YYYY-MM>.md と .pdf
  図: ~/.openclaw/workspace/build/*月報*/<YYYYMM>/figs/f1.png〜（monthly_report_figs.py の出力）。
      無ければ PDF の各ページを画像にして載せる。
英語版（2026-11-02〜）: 同じフォルダの 蓄電所の市場ノート_<YYYY-MM>_en.md と _en.pdf、図は build/*月報*/<YYYYMM>/figs_en/（bin/monthly_report.py build-en が作る）が
  そろった月だけ en/research/<YYYY-MM>/index.html と en/research/index.html を焼く（図Nのファイルは f<N>.png。図の番号→ファイルは FIG_FILE）。
  日本語のページとは hreflang で相互に結ぶ（sitemap.xml も）。
生成するもの（全文を書き直す。手で直さない）:
  research/index.html                 月報の一覧（新しい月が上）
  research/<YYYY-MM>/index.html       各月のページ（今月の動き3つ・図・PDF・出典と試算の前提・引用の案内）
  research/<YYYY-MM>/f1.png …, scix-bess-monthly-<YYYY-MM>.pdf
  en/research/index.html, en/research/<YYYY-MM>/index.html, f1.png〜, scix-bess-monthly-<YYYY-MM>-en.pdf（英語版）
  sitemap.xml                       /research と各月の行（無ければ足す。英語版があれば hreflang の相互の行も）
  research/latest.json                最新号の要点（号・URL・今月の動きのうち需給調整市場と卸電気の1文ずつ・対象の月）。
                                    header.js が記事（需給調整市場・卸電気・容量市場）に「最新の数字」の札を出すのに読む（2026-11-21）。
                                    中身は号の頁（説明文・今月の動き3つ）に出している文だけで、新しい数字は作らない。
  research/data/, en/research/data/, research/area/<slug>/   号をまたいだ推移の頁と CSV（scripts/build_report_data.py。号と同じ md の表から）
2026-11-21（読まれやすくする第1段）:
  号の頁に「この号の数字の読み方」（関係する記事への段＝READING）を足し、SNS の画像（og:image）を号の図（OG_FIG・大きさと縦横比が合う物だけ）に。
  sitemap の lastmod は、焼き直して頁の中身が変わった日（変わらなければ前の値か発行日の新しいほう）にする。

置く前の検査（公開リポジトリ）: MD と PDF の文字に、住所・地番・案件ID・価格類（仕入値・売値・土地代）・
売主・成約実績の語が1つでもあれば、何も書かずに終了コード 2 で止まる。図の PNG は文字を持たないので、
図の中身は MD の図の説明文（図N …）で見る。

使い方:
    python3 scripts/build_reports.py            # 書き換えて差分を報告
    python3 scripts/build_reports.py --check    # 書き換えずに、ずれているかだけ見る（ずれていれば 1）
毎朝の同期（scripts/sync_projects_json.sh）の末尾から呼ぶ（月報が出た月に1回だけ差分が出る）。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import datetime
import glob
import html
import json
import os
import struct
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def modified_of(path, issued, text=None):
    """頁の dateModified＝sitemap の lastmod。発行日と、sitemap の今の値（頁を変えた日に stamp_sitemap.py が進める）の新しいほう。
    頁の JSON-LD と sitemap の2か所に同じ値を書き、焼き直しで値を戻さない（lastmod は前の値より古くしない＝O16-57）。"""
    if text is None:
        try:
            text = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
        except OSError:
            return issued
    mt = re.search(r"<url><loc>" + re.escape(BASE + path) + r"</loc>.*?<lastmod>([0-9-]{10})</lastmod>", text)
    return max(issued, mt.group(1)) if mt else issued
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_market_data as bmd  # noqa: E402  head / FOOTER / CSS / ld / crumbs / nav_crumbs / ORG を共用する
import eprx_credit  # noqa: E402  取引所（EPRX）の公表データの、決まった出典の字
import xdefault  # noqa: E402  hreflang の x-default（言葉の対がある頁だけ）
import shrink_png  # noqa: E402  月報の図を、住所と寸法を変えずに軽くする
import build_report_data as brd  # noqa: E402  市場データ（/research/data）とエリアの頁（/research/area/<slug>）

HOME = os.path.expanduser("~")
SRC = os.environ.get("SCIX_REPORT_SRC", os.path.join(HOME, "マイドライブ", "9_システム", "_作成物"))
FIGS = os.environ.get("SCIX_REPORT_FIGS", os.path.join(HOME, ".openclaw", "workspace", "build"))
BASE = bmd.BASE
DR2_REGISTER = "https://dealroom.scix.co.jp/register"
# 題と説明に数字の月を書くのは、この号から（出ている号の題は変えない＝同じ頁を14日以内に2度変えない決まり・O16-37）
TITLE_V2_FROM = "2026-12"
DR2_REGISTER_EN = "https://dealroom.scix.co.jp/en/register"
# 号の頁に台本が書く決まった字を、やさしい言葉（9_システム/市場の理論/やさしい言葉の決まり.md・毎朝の頁 build_flash.py の字）にするのは、この号から
# （2026-12-01 中島「相手は素人。電気も統計も数学も知らない」。前に出した号の頁は1字も変えない）。一覧・トップ・latest.json は今の1枚なので常に新しい字。
PLAIN_FROM = "2026-12"
PLAIN_WORDS = [("エリアの卸電気の", "の卸電力市場の"), ("、エリアの公開案件", "、管区の公開案件"), ("卸電気（JEPX）", "卸電力市場（JEPX）"), ("卸電気 JEPX", "卸電力市場 JEPX"), ("卸電気", "卸電力市場"),
               ("系統につなぐ", "送電網につなぐ"), ("エリア別に", "管区ごとに"),
               ("Wholesale power (JEPX)", "Wholesale electricity market (JEPX)"), ("JEPX wholesale power", "JEPX wholesale electricity market"),
               ("この頁の数字", "このページの数字"), ("頁の住所:", "ページの住所:")]   # 終わりの2つ＝引用の箱（build_market_data.cite_html は他の頁と共用なので、号の頁でだけ言い換える）


# 「コマ」は当社の中の呼び名なので、文の中では「30分」にする（2026-12-20 素人の目）。正式名の対応表の「30分ごとの区切り＝コマ」（＝の後ろ）の1回だけ残す。
KOMA_TOP_RE = re.compile(r"(上位\d+(?:\.\d+)?%の)コマ")     # 「上位10%のコマ」は「30分」だけだと、30分の10%と読めるので「30分の区切り」
KOMA_RE = re.compile(r"(?<!＝)コマ")


def koma_plain(text):
    return KOMA_RE.sub("30分", KOMA_TOP_RE.sub(r"\g<1>30分の区切り", text))


# 号の文の中の、素人が止まる所の言い換え（2026-12-20 素人の目・第2便）。台本（作業域 bin/monthly_report.py・market_area_reasons.py）は次の号から同じ形で書くので、
# 出ている2026-12号の頁にだけ、この表が当たる（次の号では、元の文がもう新しい形なので何も当たらない）。数字・日付・管区・確かさの印は変えない。
def _mw_of_man_kw(m):
    n = int(m.group(1).replace(",", "")) * 10          # 301万kW ＝ 3,010MW（必要量の MW と並べて読めるように）
    return "で使う電気は、平均%sMWです" % format(n, ",")


MONTH_PLAIN_JA = [
    (re.compile(r"で使う電気は、平均([\d,]+)万kWです"), _mw_of_man_kw),
    (re.compile(r"にある大きな発電機のうち、((?:[^。]*。){2})ここで大きな発電機とは、10万kW以上で、発電情報公開システムに登録のある物です。"),
     r"にある、10万kW以上で発電情報公開システムに登録のある大きな発電機のうち、\1"),
    (re.compile(r"かっこの中の「確かです」「おそらく、です」「まだ分かっていません」は、その理由がどれだけ確かかを示します。"),
     "かっこの中の「確かです」は、決まりや公表された数字で確かめたこと。「おそらく、です」は、数字からそう読めるが、ほかの説明を消せていないこと。「まだ分かっていません」は、確かめられていないことです。"),
    (re.compile(r"確報値は、月が終わってから公表される値で、速報値と少し違います。"), ""),
    (re.compile(r"待機には、反応の速さで7つの種類があります（市場の資料では「商品」と呼びます）。"),
     "待機には、反応の速さで7つの種類があります（一次調整力・一次調整力（オフライン枠）・二次調整力①・二次調整力②・三次調整力①・三次調整力②・複合商品。市場の資料では「商品」と呼びます）。"),
    (re.compile(r"この枠は別に売り買いされるので、「一次調整力（オフライン枠）」として別に示します。「一次調整力」は、蓄電池向けの枠（オフライン枠）のぶんを含む全体です。「一次調整力（オフライン枠）」は、そのうちの蓄電池向けの枠のぶんです。2つを足すと、同じぶんを2回数えることになります。"),
     "この枠は一次調整力の一部ですが、別に売り買いされるので、「一次調整力（オフライン枠）」として別に示します。「一次調整力」は枠のぶんを含む全体なので、2つを足すと同じぶんを2回数えます。"),
    (re.compile(r"(値段は、1kW の設備を30分待機させた時に受け取る額です（単位は円/kW・30分）。)kW は出せる電気の大きさの単位で、電気の量を表す kWh とは別です。"), r"\1"),
    (re.compile(r"(1MW は 1,000kW です。家庭およそ300軒が同時に使う電気の大きさです（目安）。)"), r"\1kW は出せる電気の大きさの単位で、電気の量を表す kWh とは別です。"),
    (re.compile(r"「システム（全国）」は、日本全体を1つの市場とみなしたときの値段です（システムプライス）。管区の間の送電線が混み合うと、北海道から九州までの管区ごとの値段が分かれます（エリアプライス）。"),
     "電気の値段は、2つで見ます。日本全体を1つの市場とみなした「全国の値段」（システムプライス）と、管区の間の送電線が混み合って、北海道から九州までの管区ごとに分かれた「管区の値段」（エリアプライス）です。"),
    (re.compile(r"システム（全国）"), "全国"),
]
MONTH_PLAIN_EN = [
    (re.compile(r'The words in parentheses \(certain, probable, not known\) show how sure each explanation is\.'),
     'The words in parentheses show how sure each explanation is: “certain” means checked against the rules or published figures; “probable” means the figures point that way but other explanations are not ruled out; “not known” means it could not be checked.'),
    (re.compile(r" ?Final figures are values published after the month ends, and they differ slightly from preliminary figures\."), ""),
    (re.compile(r'There are 7 types of standby, by speed of response \(market documents call them "products"\)\.'),
     'There are 7 types of standby, by speed of response: Primary reserve, Primary reserve (offline category), Secondary reserve 1, Secondary reserve 2, Tertiary reserve 1, Tertiary reserve 2 and the Composite product (market documents call them "products").'),
    (re.compile(r'This category is traded separately, so we show it separately as "Primary reserve \(offline category\)"\. "Primary reserve" is the whole, including the category open to batteries \(offline category\)\. "Primary reserve \(offline category\)" is the part of it in the category open to batteries\. Adding the 2 together counts the same part twice\.'),
     'This category is part of Primary reserve, but it is traded separately, so we show it separately as "Primary reserve (offline category)". "Primary reserve" is the whole, including that category, so adding the 2 together counts the same part twice.'),
    (re.compile(r"( \(unit: yen/kW per 30 min\)\.) kW is a unit of how much electricity can be put out\. It is different from kWh, which shows an amount of electricity\."), r"\1"),
    (re.compile(r"(1 MW is 1,000 kW\. That is about the amount of electricity that about 300 homes use at the same time \(a rough guide\)\.)"), r"\1 kW is a unit of how much electricity can be put out; it is different from kWh, which shows an amount of electricity."),
    (re.compile(r'"System \(nationwide\)" is the price when all of Japan is treated as 1 market \(system price\)\. When the power lines between grid areas get congested, the prices of the grid areas from Hokkaido to Kyushu split apart \(area prices\)\.'),
     'The electricity price is read in 2 ways: the "nationwide price" (system price), when all of Japan is treated as 1 market, and the "area price", which splits by grid area from Hokkaido to Kyushu when the power lines between areas get congested.'),
    (re.compile(r"the System \(nationwide\) price"), "the nationwide price"),
    (re.compile(r"in System \(nationwide\),"), "in the nationwide figure,"),
    (re.compile(r"Among the large generating units in ([A-Za-z]+), ([^.]*\.) Large here means 100 MW and above, as registered in the public HJKS system\."),
     r"Among the large generating units (100 MW and above, as registered in the public HJKS system) in \1, \2"),
]


def month_plain(text, lang):
    for pat, new in (MONTH_PLAIN_JA if lang == "ja" else MONTH_PLAIN_EN):
        text = pat.sub(new, text)
    return text


def plain(text, key=None):
    """key が PLAIN_FROM より前の号なら text のまま（前の号の頁を変えない）。key=None は一覧・トップ（今の1枚）＝常に言い換える。"""
    if key is not None and key < PLAIN_FROM:
        return text
    for a, b in PLAIN_WORDS:
        text = text.replace(a, b)
    return koma_plain(text)
# 図N → 図のファイル（bin/monthly_report.py の FIG_FILE と同じ。月報の節の並び）
FIG_FILE = {1: "f9", 2: "f15", 3: "f18", 4: "f16", 5: "f13", 6: "f14", 7: "f5", 8: "f17", 9: "f1", 10: "f2", 11: "f12", 12: "f3", 13: "f10", 14: "f6", 15: "f7", 16: "f21", 17: "f22", 18: "f23", 19: "f24", 20: "f25"}   # bin/monthly_report.py の FIG_FILE と同じ（2026-11-05 の並び: 3つの稼ぎ口→①需給調整→②卸電気→③容量→当社の記録。2026-11-05 に図7＝管区ごとの約定率 f18 を足した。2026-11-29 に図16〜20＝「これから」のかたまりの図（見通し f21・必要量の表 f22・停止の計画 f23・これからの日程 f24・振り返り f25）を足した＝その図のある号だけ。同じ日に試した f19・f20 は外した）
NAME, NAME_EN = "蓄電所の市場ノート", "Battery Storage Market Notes"
HOME_FIG = "f16"          # トップの札に出す図（一次調整力の席の取り合い）
# 表を使わない号（bin/monthly_report.py の旗 monthly_no_tables_enabled・2026-11-29）は、図の番号を号の中の並びで振り、番号→ファイルを
# md と同じフォルダの <md の名前>_figs.json に置く。ある号はそれを、無い号（今までの号）は FIG_FILE を使う（set_fig_map が切り替える）。
FIG_ACTIVE = dict(FIG_FILE)
DT_MARK = "<!-- data-table -->"   # 表を使わない号の隠れた表（頁には出さず、CSV への結びにする。号をまたいだ数字の頁は今までどおり読む）
CSV_OUT = []                      # render_section が見つけた隠れた表 [(ファイル名, 行, 出典)]（render_month が号の CSV にする）


def csv_bytes(rows, src, key, lang="ja"):
    """隠れた表を CSV に（1行目に出典と号）。表の字のまま（数字を作り直さない）。"""
    import csv as _csv
    import io as _io
    buf = _io.StringIO()
    w = _csv.writer(buf, lineterminator="\n")
    w.writerow([("# 出典: %s（%s 号・サイエンスエックス株式会社 蓄電所の市場ノート）" if lang == "ja" else "# Source: %s (%s issue, Science X Inc. Battery Storage Market Notes)")
                % ((src.split(":", 1)[-1].strip() if src else ("公表データの当社集計" if lang == "ja" else "our tally of published data")), key)])
    for r in rows:
        w.writerow(r)
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def set_fig_map(m):
    """号 m の図の番号→ファイルに切り替える（_figs.json が無ければ FIG_FILE）。"""
    global FIG_ACTIVE
    FIG_ACTIVE = dict(FIG_FILE)
    p = (m.get("md") or "")[:-3] + "_figs.json" if m.get("md") else ""
    if p and os.path.isfile(p):
        try:
            FIG_ACTIVE = {int(k): v for k, v in json.load(open(p, encoding="utf-8")).items()}
        except (OSError, ValueError, AttributeError):
            FIG_ACTIVE = dict(FIG_FILE)
# 号の頁の SNS 用の画像（og:image）。号ごとに数字の変わる図を、トップの札と同じ図から先に選ぶ。図1（3つの稼ぎ口の模式図）は
# 毎号同じなので使わない。大きさと縦横比（1.91:1 に近い）が合わなければ次の図、どれも合わなければ今の共通の1枚のまま。
OG_MIN_W, OG_RATIO = 1200, (1.6, 2.1)
# 「この号の数字の読み方」＝号の頁から、数字の意味を説明している記事へ（2026-11-21）。記事の題は記事の <title> から読む
# （無い記事・英語版の無い記事は出さない＝JA 専用の記事は英語の頁に出ない）。
READING = [
    (("①需給調整市場（EPRX）", "① Balancing market (EPRX)"),
     ["balancing-stats", "balancing-market", "eprx", "area-data", "price-cap", "balancing-saturation"]),   # balancing-stats＝需給調整市場の数字の読み方（2026-11-29・ナレッジの入口。頁が無ければ出ない・READING_FROM の号から）
    (("②卸電気（JEPX）と、3つの稼ぎ方の組み合わせ", "② Wholesale power (JEPX) and stacking the three"),
     ["revenue", "regional-revenue", "merchant"]),
    (("③容量市場（OCCTO）", "③ Capacity market (OCCTO)"),
     ["capacity-market", "auction"]),
    (("当社の記録（系統につなぐ期間と費用）", "Our records (connecting to the grid)"),
     ["study-reply-4", "grid"]),
]
# 記事ごとの、出し始める号（これより前の号の頁には出さない＝出ている号の頁を変えない・同じ頁を14日以内に2度変えない決まり O16-37）
READING_FROM = {"balancing-stats": "2026-12"}
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
EN_ORG = {"@type": "Organization", "@id": bmd.BASE + "/#organization", "name": "ScienceX", "legalName": "Science X Inc.", "url": bmd.BASE + "/en"}
# publisher には、会社と同じ @id・名前に、紺のロゴ（画面の img のロゴとは別。構造化データのロゴは白地で読める紺の版＝2026-11-22 中島「Seo 対策も徹底してやって」）
_LOGO = {"@type": "ImageObject", "url": bmd.BASE + "/img/logo-navy.png"}
PUBLISHER = {**bmd.ORG, "logo": _LOGO}
EN_PUBLISHER = {**EN_ORG, "logo": _LOGO}

# 公開してはいけない語。「円」「価格」は卸電気の価格や試算で正当に出るので語としては禁じない。
FORBIDDEN = [
    (r"[都道府県][^\s、。]{0,8}?[市区町村郡][^\s、。]{0,12}?\d+\s*[-－ー番]\s*\d*", "住所らしい並び"),
    (r"地番|番地|丁目|緯度|経度|〒|登記", "住所・地番の語"),
    (r"\b(?:SHV|HV|UR|GT)-\d+", "案件ID"),
    (r"仕入|売主|売値|販売価格|希望価格|土地代|工事費負担金の額|元付", "価格類・関係者の語"),
    (r"成約|取扱高|取引実績(?!\s*デ\s*ー\s*タ\s*』)|買取実績", "実績の語（O16-7）"),
    (r"[\w.+-]+@(?!scix\.co\.jp)[\w-]+\.[\w.]+", "scix 以外のメールアドレス"),
    (r"(?:https?://)?(?:\S*\.)?(?:drive|docs)\.google\.com\S*", "Drive のリンク"),
]


# 英語の月報の安全の検査（案件 ID・メール・Drive のリンクは日本語と同じ正規表現）。英語の語を足す。
FORBIDDEN_EN = [f for f in FORBIDDEN if f[1] in ("案件ID", "scix 以外のメールアドレス", "Drive のリンク")] + [
    (r"(?i)\b(?:sellers?|purchase price|acquisition price|land price|closed deals|track record)\b", "価格類・関係者・実績の英語の語（O16-19・O16-7）"),
]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


# ---------------------------------------------------------------- 入力
def find_months():
    out = []
    for d in sorted(glob.glob(os.path.join(SRC, "[0-9][0-9][0-9][0-9][0-9][0-9]_月報"))):
        ym = os.path.basename(d)[:6]
        key = f"{ym[:4]}-{ym[4:]}"
        md = os.path.join(d, f"{NAME}_{key}.md")
        pdf = os.path.join(d, f"{NAME}_{key}.pdf")
        if os.path.isfile(md) and os.path.isfile(pdf):
            m = {"ym": ym, "key": key, "md": md, "pdf": pdf, "en_md": None, "en_pdf": None}
            em, ep = os.path.join(d, f"{NAME}_{key}_en.md"), os.path.join(d, f"{NAME}_{key}_en.pdf")
            if os.path.isfile(em) and os.path.isfile(ep) and fig_sources(m, "figs_en"):
                m["en_md"], m["en_pdf"] = em, ep
            out.append(m)
    return sorted(out, key=lambda m: m["key"], reverse=True)


def pdf_text(pdf):
    try:
        return subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, timeout=120, check=True).stdout
    except (OSError, subprocess.SubprocessError) as e:
        raise SystemExit(f"NG PDF の文字を取れない（pdftotext）: {pdf}: {e}")


PDF_CJK = os.path.expanduser("~/.openclaw/workspace/bin/pdf_cjk.py")   # 日本語の抜けの関所（PDF を作る・置く・公開する口の共通の1つ・2026-12-22）


def japanese_scan(pdf):
    """公開する PDF の日本語が抜けていないか（開くと日本語が空白になる PDF を会社サイトに出さない）。
    2026-12-22 中島「よくPDFで日本語が抜けていることがときどきある。ちゃんとやって」。関所が無い・動かない時も止める（黙って出さない）。"""
    py = os.path.expanduser("~/.openclaw/bin/python3")
    if not os.path.isfile(PDF_CJK) or not os.path.isfile(py):
        return [f"{os.path.basename(pdf)}: 日本語の関所（{PDF_CJK}）が無い＝確かめられない"]
    r = subprocess.run([py, "-B", PDF_CJK, pdf], capture_output=True, text=True, timeout=300)
    if r.returncode == 0:
        return []
    return [f"{os.path.basename(pdf)}: {(r.stdout or r.stderr).strip()[-300:]}"]


def safety_scan(m, md_text, pdf_txt, lang="ja"):
    hits = []
    for label, text in (("md", md_text), ("pdf", pdf_txt)):
        for pat, why in (FORBIDDEN if lang == "ja" else FORBIDDEN_EN):
            for mt in re.finditer(pat, text):
                hits.append(f"{m['key']} {lang} {label}: {why}: 「{mt.group(0)[:40]}」")
    return hits


def parse_md(text, lang="ja"):
    """MD を { title, issued, intro, sections:[{title, items:[(kind, text)]}], footer } にする。lang=en は英語版（Published … / (Figure N …)）。"""
    if lang == "ja":
        text = text.replace("最終ページ", "末尾の「前提と用語」")  # PDF では最終ページ・Web では末尾の節
    lines = text.splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), "")
    issued = ""
    if lang == "ja":
        mt = re.search(r"発行\s*(\d{4})年(\d{1,2})月(\d{1,2})日", text)
        if mt:
            issued = f"{mt.group(1)}-{int(mt.group(2)):02d}-{int(mt.group(3)):02d}"
    else:
        mt = re.search(r"Published\s+([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})", text)
        if mt and mt.group(1) in MONTHS_EN:
            issued = f"{mt.group(3)}-{MONTHS_EN.index(mt.group(1)) + 1:02d}-{int(mt.group(2)):02d}"
    body = text.split("\n---\n")[0]
    footer = text.split("\n---\n")[1] if "\n---\n" in text else ""
    sections, cur, intro = [], None, []
    dt = False
    for l in body.splitlines():
        s = l.strip()
        if s == DT_MARK:                                 # 次の表は隠れた表（頁には CSV への結びだけ）
            dt = True
            continue
        if not s.startswith("|"):
            dt = False if s else dt
        if not s or s.startswith("<!--") or s.startswith("# "):
            continue
        if re.match(r"サイエンスエックス株式会社　発行", s) or re.match(r"Science X Inc\.\s+Published", s):
            continue
        if s.startswith("## "):
            cur = {"title": re.sub(r"^\d+\.\s*", "", s[3:].strip()), "num": (re.match(r"^## (\d+)\.", s) or [None, ""])[1], "items": []}
            sections.append(cur)
        elif cur is None:
            intro.append(s)
        else:
            if s.startswith("|"):                       # 表（2026-11-03〜 5節の積み上げ・10節の市場の数字）
                cells = [c.strip() for c in s.strip("|").split("|")]
                if set("".join(cells)) <= set("-: "):
                    continue
                tk = "dtable" if dt else "table"
                if cur["items"] and cur["items"][-1][0] == tk:
                    cur["items"][-1][1].append(cells)
                else:
                    cur["items"].append((tk, [cells]))
            elif s.startswith("- "):
                cur["items"].append(("li", s[2:].strip()))
            elif re.match(r"^（図\d+", s):
                cur["items"].append(("fig", s[1:-1] if s.endswith("）") else s[1:]))
            elif re.match(r"^\(Figure \d+", s):
                cur["items"].append(("fig", s[1:-1] if s.endswith(")") else s[1:]))
            else:
                cur["items"].append(("p", s))
    nl = re.search(r"https://www\.linkedin\.com/newsletters/\d+/?", footer)
    return {"title": title, "issued": issued, "intro": " ".join(intro), "sections": sections,
            "newsletter": nl.group(0) if nl else ""}


def jp_date(iso):
    y, m, d = iso.split("-")
    return f"{y}年{int(m)}月{int(d)}日"


# ---------------------------------------------------------------- 図
def fig_sources(m, sub="figs"):
    """図 f1..fN の PNG パスの dict。無ければ空。sub=figs_en は英語の図（ファイル番号で返す）。"""
    for d in glob.glob(os.path.join(FIGS, "*月報*", m["ym"], sub)):
        got = {}
        for p in glob.glob(os.path.join(d, "f*.png")):
            mt = re.match(r"f(\d+)\.png$", os.path.basename(p))
            if mt:
                got[int(mt.group(1))] = p
        if got:
            return got
    return {}


def en_fig_by_number(files):
    """英語の図（ファイル番号 → パス）を、図の番号 → パスにする（図4 は f9.png など）。"""
    return {n: files[k] for n, k in ((n, int(f[1:])) for n, f in FIG_ACTIVE.items()) if k in files}


def render_pdf_pages(pdf, tmp):
    base = os.path.join(tmp, "p")
    subprocess.run(["pdftoppm", "-r", "100", "-png", pdf, base], check=True, timeout=180)
    pages = sorted(glob.glob(base + "-*.png"))
    return {i + 1: p for i, p in enumerate(pages)}


def png_size(p):
    """PNG の幅と高さ（IHDR）。読めなければ (0, 0)。"""
    try:
        with open(p, "rb") as f:
            b = f.read(24)
        if b[:8] != b"\x89PNG\r\n\x1a\n":
            return 0, 0
        return struct.unpack(">II", b[16:24])
    except OSError:
        return 0, 0


def pick_og(figs):
    """号の SNS 用の画像にする図の番号（figs＝図の番号 → パス）。合う物が無ければ None（共通の1枚のまま）。"""
    home_n = next((n for n, f in FIG_ACTIVE.items() if f == HOME_FIG), None)
    order = ([home_n] if home_n in figs else []) + [n for n in sorted(figs) if n not in (home_n, 1)]
    for n in order:
        w, h = png_size(figs[n])
        if w >= OG_MIN_W and h and OG_RATIO[0] <= w / h <= OG_RATIO[1]:
            return n, w, h
    return None


def put_og(head_html, url, w, h):
    """head の og:image / twitter:image を号の図に替え、大きさの行を足す（共通の1枚の行が無ければ何もしない）。"""
    out = re.sub(r'(<meta property="og:image" content=")[^"]*(">)', lambda mt: mt.group(1) + url + mt.group(2)
                 + f'\n<meta property="og:image:width" content="{w}">\n<meta property="og:image:height" content="{h}">', head_html, count=1)
    return re.sub(r'(<meta name="twitter:image" content=")[^"]*(">)', lambda mt: mt.group(1) + url + mt.group(2), out, count=1)


def column_title(rel, lang):
    """記事の題（<title> から「｜サイエンスエックス」などを外した物）。ファイルが無ければ ""。"""
    p = os.path.join(ROOT, rel)
    if not os.path.isfile(p):
        return ""
    mt = re.search(r"<title>([^<]+)</title>", open(p, encoding="utf-8").read())
    if not mt:
        return ""
    t = html.unescape(mt.group(1)).strip()
    t = re.sub(r"\s*[｜|]\s*(?:サイエンスエックス|ScienceX)(?:\s*ナレッジ)?\s*$", "", t)
    return t.strip()


def reading_section(lang="ja", key=""):
    """「この号の数字の読み方」の段（記事への短いリンクの一覧だけ。説明の文は足さない）。key＝号（READING_FROM より前の号には、その記事を出さない）。"""
    groups = []
    for (h_ja, h_en), slugs in READING:
        links = []
        for s in slugs:
            if key < READING_FROM.get(s, ""):
                continue
            rel, href = (f"column-{s}.html", f"/column-{s}") if lang == "ja" else (f"en/column-{s}.html", f"/en/column-{s}")
            t = column_title(rel, lang)
            if t:
                links.append(f'<li><a href="{href}">{esc(t)}</a></li>')
        if links:
            groups.append(f'<div class="rp-read-g"><div class="rp-read-h">{esc(plain(h_ja if lang == "ja" else h_en, key))}</div><ul>{"".join(links)}</ul></div>')
    if not groups:
        return ""
    h2 = "この号の数字の読み方" if lang == "ja" else "How to read the numbers in this issue"
    return (f'<section class="md" id="reading"><div class="container rp-body">\n  <h2 class="md-h">{h2}</h2>\n'
            f'  <div class="rp-read">{"".join(groups)}</div>\n</div></section>')


# 号をまたいだ推移の頁（build_report_data.py が焼く）への入口。焼いた頁だけ出す（DATA_PAGES は main が決める）。
DATA_PAGES = set()
DATA_CSVS = set()   # 焼いた CSV（号の頁の Dataset の distribution に結ぶ・2026-11-22）
CSV_NAMES = {"jepx-spot-monthly.csv": ("卸電気（JEPX）の月ごとの数字（号をまたいだ CSV）", "JEPX spot prices by month (CSV across issues)"),
             "capacity-main-auction.csv": ("容量市場メインオークションのエリアプライス（CSV）", "Capacity market main auction area prices (CSV)"),
             "long-term-decarbonization-auction.csv": ("長期脱炭素電源オークションの約定容量（CSV）", "Long-Term Decarbonization Power Source Auction results (CSV)"),
             "eprx-monthly.csv": ("需給調整市場（EPRX）の月ごとの数字（CSV）", "EPRX balancing market by month (CSV)")}


def issue_dataset(path, title_h, desc, issued, modified, lang, pdf_url, key=""):
    """号の頁の Dataset（2026-11-22・Gemini の助言 指令2）。この号の PDF と、号をまたいだ推移の CSV（/research/data・焼いた物だけ）へ結ぶ。
    license は付けない（利用条件を名乗るかは中島さんの決め）。数字は号の本文のまま・新しい数字は作らない。"""
    J = lang == "ja"
    pre = "research/data/" if J else "en/research/data/"
    csvs = sorted(k for k in DATA_CSVS if k.startswith(pre))
    dist = [{"@type": "DataDownload", "encodingFormat": "application/pdf", "contentUrl": pdf_url, "name": "この号の PDF" if J else "This issue (PDF)"}]
    dist += [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{BASE}/{k}",
              "name": plain(CSV_NAMES.get(os.path.basename(k), (os.path.basename(k),) * 2)[0 if J else 1], key)} for k in csvs]
    return {"@context": "https://schema.org", "@type": "Dataset", "@id": BASE + path + "#dataset", "url": BASE + path,
            "name": f"{title_h}の数字" if J else f"{title_h}: figures",
            "description": plain((f"{title_h}に載せた、蓄電所の3つの稼ぎ口（需給調整市場 EPRX・卸電気 JEPX・容量市場 OCCTO）の数字と当社の記録の集計（図表・PDF）。"
                             "数字は公表データの表示どおりで、出典は号の本文に書いた。号をまたいだ推移の CSV は市場データ（/research/data）。") if J else
                            (f"The figures in {title_h}: the three income streams of a battery storage site (EPRX balancing market, JEPX wholesale power, "
                             "OCCTO capacity market) and our own records, as charts, tables and a PDF. Sources are given in the issue. "
                             "CSV files across issues are on the market data page (/en/research/data)."), key),
            "inLanguage": lang, "creator": bmd.ORG if J else EN_ORG, "publisher": PUBLISHER if J else EN_PUBLISHER,
            "isAccessibleForFree": True, "datePublished": issued, "dateModified": modified,
            "spatialCoverage": {"@type": "Place", "name": "日本" if J else "Japan"},
            "creditText": (f"出典: サイエンスエックス株式会社『{title_h}』{BASE}{path}" if J else f"Source: Science X Inc., \u201c{title_h}\u201d, {BASE}{path}"),
            "distribution": dist, "mainEntityOfPage": BASE + path}
DATA_LINKS = {
    "ja": [("/research/data", "市場データ（号をまたいだ推移）", "卸電気（JEPX）の月ごとの平均と4時間の値差、容量市場のエリアプライスを、エリア別に号をまたいで並べました。CSV もあります。"),
           ("/research/area/tokyo", "東京エリアの市場データ", "東京エリアの卸電気の月ごとの推移と容量市場の約定価格、エリアの公開案件の件数。"),
           ("/research/area/kyushu", "九州エリアの市場データ", "九州エリアの卸電気の月ごとの推移と容量市場の約定価格、エリアの公開案件の件数。")],
    "en": [("/en/research/data", "Market Data: JEPX spot and capacity prices across issues",
            "Monthly JEPX averages and 4-hour spreads by area, and capacity market area prices, laid out across issues. CSV downloads included.")],
}


def flash_section(lang="ja"):
    """一覧の頁の頭の、毎日更新の速報（/research/flash・scripts/build_flash.py）への入口。速報の頁が焼かれていなければ空（2026-11-23）。"""
    rel = "research/flash/index.html" if lang == "ja" else "en/research/flash/index.html"
    if not os.path.exists(os.path.join(ROOT, rel)):
        return ""
    if lang == "ja":
        h2, body = "毎日の数字は「速報」で", ('卸電気（JEPX）と需給調整市場（EPRX）の今月ここまでの数字・最新の1日の数字・前の月との比べは、公表された最新のデータを毎日取り直す'
                                            '<a href="/research/flash">蓄電所の市場ノート 速報</a>に載せています（毎日更新）。月の号は、前の月の全日の数字です。')
    else:
        h2, body = "Daily figures: the Daily Flash", ('This month so far, the latest day and the comparison with last month for JEPX wholesale and the EPRX balancing market are on the '
                                                   '<a href="/en/research/flash">Daily Flash</a>, re-fetched from the latest published data every day. Each monthly issue covers the whole previous month.')
    return (f'<section class="md" id="flash"><div class="container rp-body">\n  <h2 class="md-h">{h2}</h2>\n'
            f'  <p>{body}</p>\n</div></section>')


def data_section(lang="ja", key=""):
    """市場データ（号をまたいだ推移）とエリアの頁への入口の段（一覧の頁と各号の頁）。頁が焼かれていなければ空。"""
    items = [(h, t, d) for h, t, d in DATA_LINKS[lang] if h.lstrip("/") + "/index.html" in DATA_PAGES]
    if not items:
        return ""
    li = "".join(f'<li><a class="t" href="{h}">{esc(t)}</a><p>{esc(plain(d, key))}</p></li>' for h, t, d in items)
    h2 = "号をまたいだ数字" if lang == "ja" else "Figures across issues"
    return (f'<section class="md" id="data"><div class="container rp-body">\n  <h2 class="md-h">{h2}</h2>\n'
            f'  <ul class="rp-list">{li}</ul>\n</div></section>')


def latest_json(m, doc, md_text, en_doc=None, en_md=""):
    """research/latest.json の中身。号の頁の「今月の動き3つ」の文をそのまま入れる（言い直さない・数字を作らない）。"""
    def pick(d, src, eprx_re, jepx_re, month_re, text):
        s1 = moves_sec(d)
        moves = [t for k, t in (s1["items"] if s1 else []) if k == "li" and not t.startswith(src)]
        eprx = next((t for t in moves if re.search(eprx_re, t)), "")
        jepx = next((t for t in moves if re.search(jepx_re, t)), "")
        mt = re.search(month_re, text)
        return {"eprx": eprx, "jepx": jepx, "eprx_month": mt.group(1) if mt else ""}, moves
    y, mo = m["key"].split("-")
    ja, _ = pick(doc, "出典:", r"需給調整市場（EPRX）.*(?:応札倍率|買う量100に対して)", r"卸(?:電気|電力市場)（JEPX）",   # 2026-12-01 やさしい言葉の版も
                 r"対象の月: 需給調整市場（EPRX）は\s*(\d{4}年\d{1,2}月)", md_text)
    out = {"key": m["key"], "issued": doc["issued"], "title": f"{NAME} {y}年{int(mo)}月号", "url": f"/research/{m['key']}", **ja}
    if en_doc:
        en, _ = pick(en_doc, "Source", r"balancing market \(EPRX\).*(?:bid ratio|[Ff]or every 100)", r"wholesale (?:electricity|power)(?: market)? \(JEPX\)",
                     r"balancing market \(EPRX\) uses preliminary values for ([A-Z][a-z]+ \d{4})", en_md)
        out["en"] = {"title": en_doc["title"], "url": f"/en/research/{m['key']}", **en}
    return json.dumps(out, ensure_ascii=False, indent=1) + "\n"


# ---------------------------------------------------------------- ページ
EXTRA_CSS = """
.rp-list{list-style:none;padding:0;margin:0;border-top:1px solid var(--border);max-width:900px}
.rp-list li{padding:18px 0;border-bottom:1px solid var(--border)}
.rp-list a.t{font-size:1.1rem;font-weight:700;color:var(--navy);text-decoration:none;border-bottom:1px solid var(--gold)}
.rp-list .d{font-size:.84rem;color:var(--text-3);margin:4px 0}
.rp-list p{font-size:.92rem;line-height:1.85;color:var(--text-2);margin:6px 0 0}
.rp-fig{margin:18px 0 6px;max-width:860px}.rp-fig img{display:block;width:100%;height:auto;border:1px solid var(--border);border-radius:6px;background:#fff}
.rp-fig figcaption{font-size:.84rem;color:var(--text-2);margin-top:6px}
.rp-body{max-width:860px}.rp-body p{line-height:1.95;margin:10px 0}.rp-body ul{padding-left:1.3em;line-height:1.9;margin:10px 0}
.rp-body li{margin:4px 0}
.rp-three{border:1px solid var(--border);border-left:4px solid var(--gold);border-radius:8px;padding:6px 20px 10px;background:var(--off-white);max-width:860px}
.rp-three li{margin:10px 0;line-height:1.9}
.rp-btns{margin-top:18px}.rp-btns a{margin:4px 10px 4px 0}
.rp-page{max-width:860px;display:flex;flex-direction:column;gap:14px}
.rp-table{overflow-x:auto;margin:14px 0 6px;max-width:860px}
.rp-table table{border-collapse:collapse;width:max-content;min-width:100%;font-size:.84rem;line-height:1.5}
.rp-table th{background:var(--navy);color:#fff;font-weight:700;text-align:left;padding:7px 9px;vertical-align:bottom;min-width:5.5em;max-width:13em}
.rp-table td{border-bottom:1px solid var(--border);padding:6px 9px;color:var(--text-2);white-space:nowrap}
.rp-table td.rp-n{text-align:right;font-variant-numeric:tabular-nums}
.rp-table tbody tr:nth-child(even){background:var(--off-white)}
.rp-msw{padding-top:14px}
"""
# 「この号の数字の読み方」の段と、長い URL（前提と用語の出典）の折り返し（号の頁だけ。一覧の頁の head は変えない）。
# 折り返しが無いと、スマホの幅で「前提と用語」の OCCTO の PDF の URL が文書の幅を 835px に広げていた（2026-11-21 実測）。
READ_CSS = """
.rp-body p,.rp-body li,.rp-body .md-note{overflow-wrap:anywhere}
.rp-read{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px;margin-top:14px}
.rp-read-g{background:#fff;border:1px solid var(--border);border-top:4px solid #138A62;border-radius:16px;padding:14px 18px 10px}
.rp-read-h{font-weight:800;color:var(--navy);font-size:.92rem;margin-bottom:6px}
.rp-read-g ul{list-style:none;padding:0;margin:0}.rp-read-g li{margin:0;padding:7px 0;border-top:1px solid var(--border);line-height:1.6;font-size:.88rem}
.rp-read-g li:first-child{border-top:0}.rp-read-g a{color:var(--navy);text-decoration:none;font-weight:600}.rp-read-g a:hover{text-decoration:underline}
"""

SEC_MORE = {"1": "three"}
MOVES_RE = re.compile(r"今月の動き|(?:Three|3) (?:trends|things|moves|movements)", re.I)   # 「今月の動き3つ」の節


def moves_sec(doc):
    return next((s for s in doc["sections"] if MOVES_RE.search(s["title"])), None)


def page_head(title, desc, path, jsonld, en_path=None):
    """日本語ページの head。英語版があれば hreflang="en" の行を足す（ほかは変えない）。"""
    h = bmd.head(title, desc, path, jsonld)
    if en_path:
        ja = f'<link rel="alternate" hreflang="ja" href="{BASE}{path}">'
        assert ja in h
        h = xdefault.head(h.replace(ja, ja + f'\n<link rel="alternate" hreflang="en" href="{BASE}{en_path}">', 1))
    return h.replace("</style>", EXTRA_CSS + "</style>", 1)


def page_head_en(title, desc, path, jsonld, ja_path):
    """英語ページの head（render_en_projects と同じ置き換え。日本語のページと hreflang で相互に結ぶ）。"""
    url = BASE + path
    h = (bmd.head(title, desc, path, jsonld)
         .replace('<html lang="ja">', '<html lang="en">')
         .replace(f'<link rel="alternate" hreflang="ja" href="{url}">',
                  f'<link rel="alternate" hreflang="en" href="{url}">\n<link rel="alternate" hreflang="ja" href="{BASE}{ja_path}">')
         .replace('content="ja_JP"', 'content="en_US"')
         .replace(f"{BASE}/img/ogp-m.png", f"{BASE}/img/ogp-m-en.png"))
    return xdefault.head(h).replace("</style>", EXTRA_CSS + "</style>", 1)


def en_date(iso):
    y, m, d = iso.split("-")
    return f"{MONTHS_EN[int(m) - 1]} {int(d)}, {y}"


def img_dims(path):
    """PNG の幅と高さ（IHDR）を width・height の属性にする（読み込みの前に場所を確保＝CLS を出さない）。読めなければ空。"""
    try:
        with open(path, "rb") as fh:
            head = fh.read(24)
        if head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR":
            return f' width="{int.from_bytes(head[16:20], "big")}" height="{int.from_bytes(head[20:24], "big")}"'
    except (OSError, TypeError):
        pass
    return ""


PARTIAL_RE = {"ja": re.compile(r"^(\d{4})年(\d{1,2})月の途中経過"), "en": re.compile(r"^([A-Z][a-z]+ \d{4}) so far")}
PARTIAL_ROW = re.compile(r"（月の途中）|\(partway through the month\)")
PARTIAL_NOTE = re.compile(r"の途中経過の節は|section shows preliminary figures from partway through the month")


def move_partial(doc, lang="ja"):
    """号の中の「（発行する月）の途中経過」の節を、毎日更新の速報（/research/flash）への案内に置き換える（2026-11-23 中島「毎日最新データを落として速報。
    毎月１日に先月のデータを落として月報」＝月の号に当月の途中の数字は入れない）。節の番号は残す（本文の「3節」などの指し先を変えない）。
    あわせて「この号のデータの時点」の表の月の途中の行と、前提と用語の途中経過の注を外す。前の月の数字の節は1字も変えない。返り: 置き換えたか。"""
    hit = False
    for sec in doc["sections"]:
        m = PARTIAL_RE[lang].match(sec["title"])
        if not m:
            continue
        hit = True
        if lang == "ja":
            mon = f"{m.group(1)}年{int(m.group(2))}月"
            sec["title"] = f"{mon}の途中経過は「速報」へ移しました"
            sec["items"] = [("html", f'<p>{esc(mon)}の途中の数字（今月ここまで・最新の1日・前の月との比べ・週ごと）は、公表された最新のデータを毎日取り直す'
                                     f'<a href="/research/flash">蓄電所の市場ノート 速報</a>に載せています。この号は前の月の全日の数字です。</p>')]
        else:
            mon = m.group(1)
            sec["title"] = f"{mon} so far: moved to the Daily Flash"
            sec["items"] = [("html", f'<p>Figures for {esc(mon)} so far (this month to date, the latest day, comparison with last month and by week) are on the '
                                     f'<a href="/en/research/flash">Daily Flash</a>, re-fetched from the latest published data every day. This issue covers the whole previous month.</p>')]
    if not hit:
        return False
    for sec in doc["sections"]:
        items = []
        for kind, txt in sec["items"]:
            if kind == "p":                              # 「…の途中の数字は、次の節に載せました。」→ 速報を指す（次の節にはもう数字が無い＝2026-11-23 別の目①）
                txt = re.sub(r"(\d{4}年\d{1,2}月)の途中の数字は、次の節に載せました。", r"\1の途中の数字は、毎日更新の速報に移しました。", txt)
                txt = re.sub(r"Figures for part of ([A-Z][a-z]+ \d{4}) are in the next section\.", r"Figures for part of \1 have moved to the Daily Flash.", txt)
            if kind == "table":
                txt = [r for i, r in enumerate(txt) if i == 0 or not PARTIAL_ROW.search(r[0])]
            elif kind == "li" and PARTIAL_NOTE.search(txt):
                continue
            items.append((kind, txt))
        sec["items"] = items
    return True


# 「これから」の節（月報の今月の見通し・先月の見通しの振り返り・新しい発表と論文＝bin/market_outlook_report.py・2026-11-29）だけ、本文の URL をリンクにする。
# ほかの節の URL は今までどおり文字のまま（前に出した号の頁を変えない）。英語の見出しは bin/monthly_report.py の EN_OUTLOOK のとおり。
OUTLOOK_SEC_RE = re.compile(r"の見通し｜需給調整市場$|^\d{4}年\d{1,2}月の見通しの振り返り$|^新しい発表・論文（|^Outlook for this month|^Looking back at the .*outlook|^New publications and papers|^必要量の表の月ごとの値｜需給調整市場$|^Outlook for the next three months|^Outlook by area|^Monthly values in the requirement tables|見通し｜需給調整市場（管区ごと）$|に決まっている(?:事|こと)｜需給調整市場$|^Outlook for the next one to two weeks|^Already set for this month|^これからの見通しは、毎朝の頁で$|^For the outlook, see the daily page$|管区ごとに値段が違った(?:訳|理由)｜需給調整市場$|^Why prices differed by grid area ")   # 2026-11-29 夜: これから1〜2週間（管区ごと）と今月決まっている事の節も
URL_IN_TEXT = re.compile(r"https?://[A-Za-z0-9._~:/?#\[\]@!$&;=%+,*'-]+")


def linkify(escaped, lang="ja"):
    """esc 済みの文の URL を <a> にする。当社の頁は住所だけにし、英語の頁では英語版がある物を /en/ へ（無ければ日本語の頁）。"""
    def one(mt):
        u = mt.group(0)
        tail = ""
        while u and u[-1] in ".,;:":
            if u.endswith("&amp;"):
                break
            tail, u = u[-1] + tail, u[:-1]
        href = u
        own = re.match(r"https://www\.scix\.co\.jp(/[^#?]*)?(.*)$", html.unescape(u))
        if own:
            path, rest = own.group(1) or "/", own.group(2)
            if lang == "en" and not path.startswith("/en/"):
                if path == "/research/flash" or os.path.isfile(os.path.join(ROOT, "en", path.lstrip("/") + ".html")):
                    path = "/en" + path
            return f'<a href="{esc(path + rest)}">{u}</a>{tail}'
        return f'<a href="{href}" rel="noopener" target="_blank">{u}</a>{tail}'
    return URL_IN_TEXT.sub(one, escaped)


# 月号の売上の地図の節（1月号から）: 売上の頁の住所を文字のまま出さず、中身が分かる押せる札4つにする（2026-12-25 中島「目立たなくておせない…もっとみせて」）。前に出した号の頁は変えない。
EARN_GO_FROM = "2027-01"
EARN_URL_RE = re.compile(r"\s*[:：]?\s*https://www\.scix\.co\.jp/(?:en/)?column-bess-earnings(?![\w-])")
EARN_GO = {"ja": ("売上シミュレーション（全部、無料・登録なし）", "", [("", "試算する（月と市場を選ぶ）"), ("-day", "1日の、30分ごとの動きと稼ぎ"), ("-skill", "売上を出した計算の式"), ("-markets", "蓄電池が稼ぐ仕組み")]),
           "en": ("Revenue Simulator (all free, with no sign-up)", "/en", [("", "Try it: choose a month and the markets"), ("-day", "Every 30 minutes of a day"), ("-skill", "The formulas behind the revenue"), ("-markets", "How a battery earns money")])}
EARN_GO_CSS = ("<style>.rp-earn{margin:14px 0 6px}.rp-earn p{font-weight:800;margin:0 0 8px}.rp-earn div{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px}"
               ".rp-body .rp-earn a{display:block;padding:13px 16px;border:2px solid #1D4ED8;border-radius:10px;background:#fff;color:#1D4ED8;font-weight:800;line-height:1.4;text-decoration:none}"
               ".rp-body .rp-earn a:hover{background:#EAF0FE}</style>")


def earn_go(lang):
    head, pre, rows = EARN_GO[lang]
    return EARN_GO_CSS + '<div class="rp-earn"><p>%s</p><div>%s</div></div>' % (esc(head), "".join(
        '<a data-cta="report-earn-%s" href="%s/column-bess-earnings%s">%s &rarr;</a>' % (k.strip("-") or "month", pre, k, esc(x)) for k, x in rows))


def render_section(sec, figs, month_key, used, lang="ja"):
    src_pre = "出典:" if lang == "ja" else "Source"
    ln = (lambda t: linkify(esc(t), lang)) if OUTLOOK_SEC_RE.search(sec["title"]) else esc
    if month_key >= PLAIN_FROM:      # 文の中の「コマ」→「30分」と、素人が止まる所の言い換え（前に出した号の頁は1字も変えない）
        _ln = ln
        ln = (lambda t: _ln(month_plain(koma_plain(t), "ja"))) if lang == "ja" else (lambda t: _ln(month_plain(t, "en")))  # noqa: E731
    base = "/research" if lang == "ja" else "/en/research"
    out = [f'<section class="md" id="s{sec["num"] or ""}"><div class="container rp-body">']
    if sec["num"]:
        out.append(f'<div class="section-label">{sec["num"].zfill(2)}</div>')
    out.append(f'<h2 class="md-h">{esc(sec["title"])}</h2>')
    items, i = sec["items"], 0
    first = bool(MOVES_RE.search(sec["title"]))
    prev_fig = False
    while i < len(items):
        kind, txt = items[i]
        if kind == "p" and month_key >= EARN_GO_FROM and EARN_URL_RE.search(txt):
            out.append(f"<p>{ln(EARN_URL_RE.sub('', txt).rstrip('。.') + ('.' if lang == 'en' else '。'))}</p>" + earn_go(lang))
            prev_fig = False
        elif kind == "p":
            out.append(f"<p>{ln(txt)}</p>")
            prev_fig = False
        elif kind == "li":
            if txt.startswith(src_pre) and prev_fig:
                out.append(f'<p class="md-note">{ln(txt)}</p>')
            else:
                j = i
                lis = []
                while j < len(items) and items[j][0] == "li" and not (items[j][1].startswith(src_pre) and prev_fig):
                    lis.append(items[j][1]); j += 1
                cls = ' class="rp-three"' if first and lis else ""
                out.append(f"<ul{cls}>" + "".join(f"<li>{ln(t)}</li>" for t in lis) + "</ul>")
                i = j - 1
            prev_fig = False
        elif kind == "table":
            head, *body_rows = txt
            num = re.compile(r"^[-−—\d,.%]+$")
            out.append('<div class="rp-table"><table><thead><tr>' + "".join(f"<th>{esc(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f'<td{" class=rp-n" if j and num.match(c) else ""}>{esc(c)}</td>' for j, c in enumerate(r)) + "</tr>" for r in body_rows)
                       + "</tbody></table></div>")
            prev_fig = False
        elif kind == "dtable":                         # 表を使わない号の隠れた表: 頁には CSV への結び（細かい数字は CSV で）
            src = next((t for k2, t in items[i + 1:] if k2 == "li" and t.startswith(src_pre)), "")
            name = "data-s%s-%d.csv" % (sec["num"] or "0", sum(1 for k2, _ in items[:i] if k2 == "dtable") + 1)
            CSV_OUT.append((name, txt, src))
            lab = ("この数字の表（CSV）" if lang == "ja" else "These figures as a table (CSV)")
            out.append(f'<p class="md-note"><a href="{base}/{month_key}/{name}" download>{esc(lab)}: {esc(" / ".join(txt[0][:4]))}{" …" if len(txt[0]) > 4 else ""}</a></p>')
            prev_fig = False
        elif kind == "html":                           # move_partial が置く速報への案内（中身は決まった文だけ）
            out.append(txt)
            prev_fig = False
        elif kind == "fig":
            n = int(re.match(r"(?:図|Figure )(\d+)", txt).group(1))
            src = figs.get(n)
            if src:
                used.add(n)
                out.append(f'<figure class="rp-fig"><img src="{base}/{month_key}/f{n}.png"{img_dims(src)} alt="{esc(txt)}" loading="lazy">'
                           f"<figcaption>{esc(txt)}</figcaption></figure>")
            prev_fig = True
        i += 1
    out.append("</div></section>")
    return "\n".join(out)


def month_strip(keys, cur="", lang="ja"):
    """月号を選ぶ札の列（古い号が左・いまの号は塗りつぶし）。頭の札のすぐ下と、入口の月号の一覧の上に置く。見た目は theme.css の .rp-ms。
    2026-12-27 中島「他のページも月が選べるとか…全体的に地味な部品で全然わからない。解析ツールのボタンとして配置してくれ」＝前の号・次の号の字のリンク（issue_nav）をこれに替えた。"""
    J = lang == "ja"
    base = "/research" if J else "/en/research"
    ks = sorted(keys)
    lis = []
    for i, k in enumerate(ks):
        y, mo = k.split("-")
        name = f"{int(mo)}月号" if J else MONTHS_EN[int(mo) - 1][:3]
        full = f"{y}年{int(mo)}月号" if J else f"{MONTHS_EN[int(mo) - 1]} {y} issue"
        now = ' aria-current="page"' if k == cur else ""
        rel = ""
        if cur in ks:
            rel = ' rel="prev"' if i == ks.index(cur) - 1 else (' rel="next"' if i == ks.index(cur) + 1 else "")
        lis.append(f'<li><a href="{base}/{k}"{rel}{now} aria-label="{full}"><b>{name}</b><small>{y}{"年" if J else ""}</small></a></li>')
    # 新しい号（いまの号）が見える所まで、列を送っておく
    js = ('<script>(function(){var u=document.querySelector(".rp-ms ul"),c=u&&(u.querySelector("[aria-current]")||u.lastElementChild);'
          'if(c)u.scrollLeft=c.offsetLeft-(u.clientWidth-c.offsetWidth)/2;})();</script>')
    return (f'<nav class="rp-ms" aria-label="{"月号を選ぶ" if J else "Choose an issue"}"><div class="rp-ms-in"><p class="rp-ms-h">{"月号を選ぶ" if J else "Choose an issue"}</p>'
            f'<ul>{"".join(lis)}</ul></div></nav>{js}')


def render_month(m, doc, figs, page_imgs, has_en=False, nav=None):
    key = m["key"]
    y, mo = key.split("-")
    path = f"/research/{key}"
    title_h = f"{NAME} {y}年{int(mo)}月号"
    title = f"{title_h}｜需給調整市場・卸電気の価格・容量市場・接続検討｜サイエンスエックス"
    s1 = moves_sec(doc)
    moves = [t for k, t in (s1["items"] if s1 else []) if k == "li" and not t.startswith("出典:")]
    desc = (f"{title_h}。" + (moves[0] if moves else doc["intro"]))[:160]
    if key >= TITLE_V2_FROM:   # 号の名前は発行の月・中身は前月の数字（data_month）＝数字の月で探す人に分かるよう、題と説明に数字の月を書く。h1 は号の名前のまま
        title = f"{title_h}（{data_month_ja(key)}の数字）｜需給調整市場・卸電力市場・容量市場｜サイエンスエックス"
        desc = (f"{title_h}（{data_month_ja(key)}の数字）。" + (moves[0] if moves else doc["intro"]))[:160]
    pdf_name = f"scix-bess-monthly-{key}.pdf"
    mod = modified_of(path, doc["issued"])
    jsonld = "\n".join([
        bmd.ld({"@context": "https://schema.org", "@type": "Report", "@id": BASE + path + "#report", "url": BASE + path,
                "name": title_h, "description": desc, "inLanguage": "ja", "datePublished": doc["issued"],
                "dateModified": mod, "author": bmd.ORG, "publisher": PUBLISHER,
                "encoding": {"@type": "MediaObject", "contentUrl": f"{BASE}{path}/{pdf_name}", "encodingFormat": "application/pdf"}}),
        bmd.ld(issue_dataset(path, title_h, desc, doc["issued"], mod, "ja", f"{BASE}{path}/{pdf_name}", key)),
        bmd.ld(bmd.crumbs([("ホーム", BASE + "/"), ("市場ノート", BASE + "/research"), (title_h, BASE + path)])),
    ])
    used = set()
    secs = [render_section(s, figs, key, used) for s in doc["sections"]]
    gallery = ""
    if not figs and page_imgs:
        gallery = ('<section class="md"><div class="container rp-body"><h2 class="md-h">PDF の各ページ</h2>'
                   + "".join(f'<figure class="rp-fig"><img src="/research/{key}/p{n}.png"{img_dims(page_imgs[n])} alt="{NAME} {y}年{int(mo)}月号 {n}ページ" loading="lazy"></figure>'
                             for n in sorted(page_imgs)) + "</div></section>")
    nl = (f'<p>毎月の更新は、LinkedIn のニュースレター「系統用蓄電池の一次データ」でもお届けしています。'
          f'<a href="{esc(doc["newsletter"])}" rel="noopener" target="_blank">ニュースレターを購読する →</a></p>') if doc["newsletter"] else ""
    cite = f"""<section class="md"><div class="container rp-body">
  {plain(bmd.cite_html("ja", title_h, BASE + path, mod,
                 '<p>数字は公表データと当社の記録の集計です。値差は1kWh あたりの価格の差で、実際の収益を示すものではありません。集計のしかたは上の「前提と用語」に書きました。'
                 '号をまたいだ推移は <a href="/research/data">市場データ</a>（CSV あり）に、転載の決まりは <a href="/press">引用・転載ガイド</a> に。</p>'), key)}
  {nl}
</div></section>"""
    cta = """<section class="cta"><div class="container">
  <h2>このノートの数字の元になった案件を、買い手の方へ</h2>
  <p>当社の蓄電所マーケットでは、今ある案件を登録なしでご覧いただけます。価格と資料は、無料登録のあとで見られます（登録画面で秘密保持の誓約に同意いただきます。紙の署名は要りません）。</p>
  <a class="btn-primary" href="%s" target="_top" rel="nofollow">無料登録して価格と資料を見る →</a>
  <a class="btn-secondary" href="https://dealroom.scix.co.jp/" target="_top">蓄電所マーケットで案件を見る</a>
</div></section>
""" % DR2_REGISTER
    body = f"""{bmd.nav_crumbs([("ホーム", "/"), ("市場ノート", "/research"), (title_h, path)])}
<section class="hero"><div class="container">
  <div class="section-label">毎月発行・出典つき</div>
  <h1>{esc(title_h)}</h1>
  <p>{esc(doc["intro"])}</p>
  <p class="md-note">サイエンスエックス株式会社　発行 {jp_date(doc["issued"])}　A4・全{page_count(m)}ページ</p>
  <div class="rp-btns"><a class="btn-primary" href="{path}/{pdf_name}" download="{NAME}_{key}.pdf">PDF をダウンロード</a>
  <a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="/research">これまでの号</a></div>
</div></section>
<div class="container rp-msw">{month_strip(nav, key)}</div>
{chr(10).join(secs)}
{gallery}
{reading_section("ja", key)}
{data_section("ja", key)}
{cite}
{cta}{bmd.FOOTER}
</body>
</html>
"""
    head = page_head(title, desc, path, jsonld, f"/en/research/{key}" if has_en else None).replace("</style>", READ_CSS + "</style>", 1)
    og = pick_og(figs)
    if og:
        head = put_og(head, f"{BASE}{path}/f{og[0]}.png", og[1], og[2])
    return head + body, desc


def render_month_en(m, doc, figs, nav=None):
    """英語の市場ノートのページ（en/research/<YYYY-MM>/index.html）。図は図の番号 → パス。"""
    key = m["key"]
    path = f"/en/research/{key}"
    title_h = doc["title"]
    ym = title_h.removesuffix(" issue").rsplit(", ", 1)[-1]   # "April 2026"
    title = f"Japan Battery Storage Market Notes, {ym} | ScienceX"   # 検索の題は国の名前から（h1 は号の名前のまま）
    s1 = moves_sec(doc)
    moves = [t for k, t in (s1["items"] if s1 else []) if k == "li" and not t.startswith("Source")]
    desc = f"{title_h}. " + (moves[0] if moves else doc["intro"])
    if len(desc) > 155:  # 検索結果の description は155字まで。語の切れ目で切る
        desc = desc[:154].rsplit(" ", 1)[0].rstrip(" ,;:.") + "…"
    pdf_name = f"scix-bess-monthly-{key}-en.pdf"
    mod = modified_of(path, doc["issued"])
    jsonld = "\n".join([
        bmd.ld({"@context": "https://schema.org", "@type": "Report", "@id": BASE + path + "#report", "url": BASE + path,
                "name": title_h, "description": desc, "inLanguage": "en", "datePublished": doc["issued"],
                "dateModified": mod, "author": EN_ORG, "publisher": EN_PUBLISHER,
                "encoding": {"@type": "MediaObject", "contentUrl": f"{BASE}{path}/{pdf_name}", "encodingFormat": "application/pdf"}}),
        bmd.ld(issue_dataset(path, title_h, desc, doc["issued"], mod, "en", f"{BASE}{path}/{pdf_name}", key)),
        bmd.ld(bmd.crumbs([("Home", BASE + "/en"), ("Reports", BASE + "/en/research"), (title_h, BASE + path)])),
    ])
    used = set()
    secs = [render_section(s, figs, key, used, "en") for s in doc["sections"]]
    nl = (f'<p>Each month\'s update also arrives in our LinkedIn newsletter, &ldquo;Japan grid-scale BESS: primary data&rdquo;. '
          f'<a href="{esc(doc["newsletter"])}" rel="noopener" target="_blank">Subscribe to the newsletter &rarr;</a></p>') if doc["newsletter"] else ""
    cite = f"""<section class="md"><div class="container rp-body">
  {bmd.cite_html("en", title_h, BASE + path, mod,
                 '<p>The figures are tallies of published data and our own records. The price spread is a difference in price per kWh and does not show actual revenue. '
                 'How we compiled them is in the last section, &ldquo;Assumptions and terms&rdquo;. Figures across issues are on <a href="/en/research/data">market data</a> (CSV), '
                 'and the reuse terms are in the <a href="/en/press">citation guide</a>.</p>')}
  {nl}
</div></section>"""
    cta = """<section class="cta"><div class="container">
  <h2>Want to see the projects behind these numbers? Visit Chikudensho Market</h2>
  <p>On Chikudensho Market, our marketplace for battery storage sites, you can browse current listings without registering. Prices and documents are available after free registration, where you agree to a confidentiality undertaking on the registration screen (no signed paper is needed).</p>
  <a class="btn-primary" href="%s" target="_top" rel="nofollow">Register free to see prices and documents &rarr;</a>
  <a class="btn-secondary" href="https://dealroom.scix.co.jp/en" target="_top">Browse projects on Chikudensho Market</a>
</div></section>
""" % DR2_REGISTER_EN
    body = f"""{bmd.nav_crumbs([("Home", "/en"), ("Reports", "/en/research"), (title_h, path)])}
<section class="hero"><div class="container">
  <div class="section-label">Monthly &middot; Sources cited</div>
  <h1>{esc(title_h)}</h1>
  <p>{esc(doc["intro"])}</p>
  <p class="md-note">Science X Inc. &middot; Published {en_date(doc["issued"])} &middot; A4, {page_count(m, True)} pages</p>
  <div class="rp-btns"><a class="btn-primary" href="{path}/{pdf_name}" download="{pdf_name}">Download the PDF</a>
  <a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="/en/research">All reports</a></div>
</div></section>
<div class="container rp-msw">{month_strip(nav, key, "en")}</div>
{chr(10).join(secs)}
{reading_section("en", key)}
{data_section("en", key)}
{cite}
{cta}{bmd.EN_FOOTER}
</body>
</html>
"""
    head = page_head_en(title, desc, path, jsonld, f"/research/{key}").replace("</style>", READ_CSS + "</style>", 1)
    og = pick_og(figs)
    if og:
        head = put_og(head, f"{BASE}{path}/f{og[0]}.png", og[1], og[2])
    return head + body, desc


_PAGES = {}


def page_count(m, en=False):
    ck = (m["key"], en)
    if ck not in _PAGES:
        out = subprocess.run(["pdfinfo", m["en_pdf" if en else "pdf"]], capture_output=True, text=True).stdout
        mt = re.search(r"Pages:\s+(\d+)", out)
        _PAGES[ck] = int(mt.group(1)) if mt else 0
    return _PAGES[ck]


def data_month(key):
    """号の名前 → 中身の月（2026年11月号から、号の名前は発行する月・中身は前月＝bin/monthly_report.py の NAMING_FROM。2026年10月号までは同じ月）。"""
    if key >= "2026-11":
        y, m = int(key[:4]), int(key[5:])
        return "%04d-%02d" % (y - (m == 1), 12 if m == 1 else m - 1)
    return key


def data_month_ja(key):
    k = data_month(key)
    return f"{k[:4]}年{int(k[5:])}月"


# 一覧の「◯月の数字」と号の中身がずれる号の訳（2026年10月号だけ: 11月5日に作った号で、需給調整市場は9月・卸電力市場と当社の記録は10月の数字。
# 2026-12-08 の点検で、一覧の「2026年10月の数字」が中身の9月とずれていると指摘）。ほかの号は 号の名前＝数字の月（〜10月号）か 前の月（11月号〜）で食い違わない。
DATA_MIXED = {"2026-10": ("需給調整市場は2026年9月・卸電力市場は2026年10月", "balancing market data: September 2026; wholesale electricity market data: October 2026")}


def data_label_ja(key):
    return (DATA_MIXED[key][0] + "の数字") if key in DATA_MIXED else (data_month_ja(key) + "の数字")


def data_label_en(key):
    return DATA_MIXED[key][1] if key in DATA_MIXED else (data_month_en(key) + " data")


def data_month_en(key):
    k = data_month(key)
    return f"{MONTHS_EN[int(k[5:]) - 1]} {k[:4]}"


def backnumber_note(rows, lang):
    """あとから作った号（発行日が中身の月の翌月より後）の注。「毎月1日発行」とうたう一覧で、発行日が月の1日でない号の訳を書く（2026-11-23 別の目②）。"""
    late = []
    for r in rows:
        dm = data_month(r["key"])
        y, m = int(dm[:4]), int(dm[5:])
        lim = "%04d-%02d-31" % (y + (m == 12), m % 12 + 1)    # 中身の月の翌月の末まで＝その頃に出た号
        if r["issued"] > lim:
            late.append(r)
    if not late:
        return ""
    keys = sorted(r["key"] for r in late)
    when = max(r["issued"] for r in late)
    if lang == "ja":
        span = f"{int(keys[0][:4])}年{int(keys[0][5:])}月号〜{int(keys[-1][:4])}年{int(keys[-1][5:])}月号" if len(keys) > 1 else f"{int(keys[0][:4])}年{int(keys[0][5:])}月号"
        return f'<p class="md-note" style="margin-top:12px">{esc(span)}は、{esc(jp_date(when))}までに公表データから作り直したバックナンバーです。2026年12月号から、毎月1日（休日のときは次の営業日）に前月の数字の号を出します。</p>'
    span = f"{MONTHS_EN[int(keys[0][5:]) - 1]} {keys[0][:4]} to {MONTHS_EN[int(keys[-1][5:]) - 1]} {keys[-1][:4]}" if len(keys) > 1 else f"{MONTHS_EN[int(keys[0][5:]) - 1]} {keys[0][:4]}"
    return (f'<p class="md-note" style="margin-top:12px">The {esc(span)} issues are back issues rebuilt from published data by {esc(en_date(when))}. '
            'From the December 2026 issue, each issue comes out on the 1st of the month (the next business day if the 1st is a holiday) with the previous month\'s figures.</p>')


# ---------------------------------------------------------------- 入口の頁 /research（2026-11-25）
# 中島さんの 11/23 の決めで作った入口（速報と月号の2枚の札・市場データへの1行・蓄電所マーケットへの案内・引用の案内）の頭を、字と並びのまま持つ。
# 前の手書きの research.html・en/research.html から写した（リンクの先だけ新しい住所。「月号を読む →」は下の月号の一覧の段 #monthly へ）。
# 手書きの頁はもう無い＝頭を直すときはここを直す。
ENTRY = {'ja': {'title': '蓄電所の市場リサーチ｜需給調整市場・卸電力の見通しと月号｜サイエンスエックス', 'desc': '蓄電所（系統用蓄電池）の市場を数字で見る入口です。需給調整市場と卸電力市場の見通しを毎日出す「市場ノート 見通し」、前の月の数字を毎月1日にまとめる月号の2つ。2MW の蓄電所が管区ごとにいくら稼げるかの「売上シミュレーション」へもここから。出典つき、CSV と PDF あり。', 'css': '\n.rp-body ul.rs-cards{list-style:none;padding:0;margin:18px 0 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px;max-width:1100px}\n.rs-cards li{margin:0}\n.rp-body a.rs-card{border-bottom-color:transparent}\n.rs-card{display:flex;flex-direction:column;height:100%;padding:22px 22px 20px;background:#fff;border:1px solid #E3E8F2;border-top:5px solid #138A62;border-radius:18px;box-shadow:0 8px 22px rgba(31,42,72,.08);text-decoration:none;color:inherit;transition:transform .15s,box-shadow .15s}\n.rs-card:hover{transform:translateY(-2px);box-shadow:0 16px 32px rgba(31,42,72,.15)}\n.rs-card:focus-visible{outline:2px solid #F97316;outline-offset:3px}\n.rs-card.rs-deal{border-top-color:#10B981}\n.rs-card b{display:block;text-wrap:balance;font-size:1.12rem;line-height:1.55;color:#1F2A48;margin-bottom:8px}\n.rs-card b .nb{display:inline;white-space:nowrap;font:inherit;line-height:inherit;color:inherit}\n.rs-card span{display:block;font-size:.9rem;line-height:1.85;color:#24304A}\n.rs-card em{display:block;margin-top:auto;padding-top:14px;font-style:normal;font-size:.86rem;font-weight:700;color:#0F7A52}\n.rs-mk{max-width:1100px;margin:28px 0 0;padding:20px 24px;background:#F3F6FD;border:1.5px solid #D2DCF2;border-radius:18px;display:flex;flex-wrap:wrap;align-items:center;gap:12px 24px}\n.rs-mk p{flex:1 1 320px;font-size:.92rem;line-height:1.85;color:#24304A;margin:0}\n.rp-body .rs-mk a.rs-btn{display:inline-flex;align-items:center;justify-content:center;padding:13px 26px;background:#D4610A;color:#fff;font-weight:900;font-size:.95rem;border:0;border-radius:999px;text-decoration:none;box-shadow:0 6px 16px rgba(212,97,10,.30);white-space:nowrap}\n.rp-body .rs-mk a.rs-btn:hover{background:#EF7A1A;color:#fff}\n@media(max-width:640px){.rs-mk{padding:18px}.rp-body .rs-mk a.rs-btn{width:100%;white-space:normal;text-align:center;line-height:1.5;text-wrap:balance;padding:13px 16px}}\n', 'body': '<section class="hero"><div class="container">\n  <div class="section-label">数字で見る</div>\n  <h1>市場リサーチ</h1>\n  <p>蓄電所（系統用蓄電池）の市場を、公表データと当社の記録から数字で見る頁です。</p>\n</div></section>\n<section class="md"><div class="container rp-body">\n  <ul class="rs-cards"><li><a class="rs-card" href="/research/flash"><b><span class="nb">市場ノート 見通し</span> <span class="nb">（毎日更新）</span></b><span>需給調整市場（EPRX）を待機の種類と管区で並べたます目と、あす・これから1週間の見通し（理由つき）。全国の流れと卸電力市場（JEPX）の毎日の図、これからの予定と見通しの材料、読み解くコラム。公表された最新のデータを毎日取り直して出します。</span><em>見通しを見る &rarr;</em></a></li><li><a class="rs-card" href="/research#monthly"><b><span class="nb">市場ノート 月号</span> <span class="nb">（毎月1日）</span></b><span>前の月の全日の数字を、需給調整市場（EPRX）・卸電力市場（JEPX）・容量市場（OCCTO）の順に図でまとめた号です。出典つき、PDF あり。</span><em>月号を読む &rarr;</em></a></li></ul>\n  <p class="md-note" style="margin-top:14px">号をまたいだ月ごとの推移と CSV は<a href="/research/data">市場データ</a>、当社の蓄電所マーケットに載る売り案件の集計は<a href="/market-data">系統用蓄電池の売り案件 市場データ</a>にあります。</p>\n  <div class="rs-mk"><p>売り案件そのものは、蓄電所マーケットで登録なしで一覧できます（価格と資料は無料の登録のあと）。</p><a class="rs-btn" href="https://dealroom.scix.co.jp/" data-cta="body" data-cta-target="market">蓄電所マーケットで案件を見る</a></div>\n  <p class="md-note" style="margin-top:18px">図表や数値は、出典を明記すればそのままお使いいただけます（<a href="/press">引用・転載ガイド</a>）。</p>'}, 'en': {'title': 'Japan BESS Market Research: Daily Outlook, Reports | ScienceX', 'desc': "Japan battery storage market research: a daily outlook of EPRX prices by area, JEPX figures, monthly Market Notes, and what a 2MW battery earns by area.", 'css': '\n.rp-body ul.rs-cards{list-style:none;padding:0;margin:18px 0 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px;max-width:1100px}\n.rs-cards li{margin:0}\n.rp-body a.rs-card{border-bottom-color:transparent}\n.rs-card{display:flex;flex-direction:column;height:100%;padding:22px 22px 20px;background:#fff;border:1px solid #E3E8F2;border-top:5px solid #138A62;border-radius:18px;box-shadow:0 8px 22px rgba(31,42,72,.08);text-decoration:none;color:inherit;transition:transform .15s,box-shadow .15s}\n.rs-card:hover{transform:translateY(-2px);box-shadow:0 16px 32px rgba(31,42,72,.15)}\n.rs-card:focus-visible{outline:2px solid #F97316;outline-offset:3px}\n.rs-card.rs-deal{border-top-color:#10B981}\n.rs-card b{display:block;text-wrap:balance;font-size:1.12rem;line-height:1.55;color:#1F2A48;margin-bottom:8px}\n.rs-card span{display:block;font-size:.9rem;line-height:1.85;color:#24304A}\n.rs-card em{display:block;margin-top:auto;padding-top:14px;font-style:normal;font-size:.86rem;font-weight:700;color:#0F7A52}\n.rs-mk{max-width:1100px;margin:28px 0 0;padding:20px 24px;background:#F3F6FD;border:1.5px solid #D2DCF2;border-radius:18px;display:flex;flex-wrap:wrap;align-items:center;gap:12px 24px}\n.rs-mk p{flex:1 1 320px;font-size:.92rem;line-height:1.85;color:#24304A;margin:0}\n.rp-body .rs-mk a.rs-btn{display:inline-flex;align-items:center;justify-content:center;padding:13px 26px;background:#D4610A;color:#fff;font-weight:900;font-size:.95rem;border:0;border-radius:999px;text-decoration:none;box-shadow:0 6px 16px rgba(212,97,10,.30);white-space:nowrap}\n.rp-body .rs-mk a.rs-btn:hover{background:#EF7A1A;color:#fff}\n@media(max-width:640px){.rs-mk{padding:18px}.rp-body .rs-mk a.rs-btn{width:100%;white-space:normal;text-align:center;line-height:1.5;text-wrap:balance;padding:13px 16px}}\n', 'body': '<section class="hero"><div class="container">\n  <div class="section-label">In figures</div>\n  <h1>Market Research</h1>\n  <p>Where to see Japan\'s battery storage market in figures, from published data and our own records.</p>\n</div></section>\n<section class="md"><div class="container rp-body">\n  <ul class="rs-cards"><li><a class="rs-card" href="/en/research/flash"><b><span class="nb">Market Notes:</span> <span class="nb">Daily Outlook</span></b><span>The balancing market (EPRX) as a product × area grid, with the outlook for tomorrow and the next 7 days and the reasons behind it. Daily charts of the national trend and JEPX wholesale power, the upcoming schedule and inputs, and columns that explain the numbers. Re-fetched from the latest published data every day.</span><em>See the Daily Outlook &rarr;</em></a></li><li><a class="rs-card" href="/en/research#monthly"><b><span class="nb">Market Notes:</span> <span class="nb">Monthly Issue (on the 1st)</span></b><span>The whole previous month in charts: the balancing market (EPRX), wholesale power (JEPX) and the capacity market (OCCTO). Sources cited, PDF available.</span><em>Read the Market Notes &rarr;</em></a></li></ul>\n  <p class="md-note" style="margin-top:14px">Month-by-month figures across issues, with CSV, are on <a href="/en/research/data">Market Data</a>; counts of projects listed on our marketplace are on <a href="/en/market-data">Japan BESS Projects for Sale: Market Data</a>.</p>\n  <div class="rs-mk"><p>The projects themselves are listed at Chikudensho Market, without registration (prices and documents after free registration).</p><a class="rs-btn" href="https://dealroom.scix.co.jp/en" data-cta="body" data-cta-target="market">Browse projects at Chikudensho Market</a></div>\n  <p class="md-note" style="margin-top:18px">Figures may be used as they are with the source credited (<a href="/en/press">Citation guide</a>).</p>'}}


# 柱「2MW の蓄電所は、どこで、いくら稼げるか」（/column-bess-earnings の8頁と /research/earnings）を1枚の札にまとめる（2026-12-20 中島
# 「２MW蓄電池ってさ、コラムというより毎日更新しているから位置づけ違うよね。市場リサーチに近いよね」→「ぜんぶやって」）。
# 札は2つの行き先を持つので、札全体をリンクにせず（div）、下に2本のリンクを並べる。
# 2026-12-27: この柱は「売上シミュレーション」という独立の道具になった（上の帯も別の札）。市場リサーチ＝市場の値段／売上シミュレーション＝その値段でいくら稼ぐか、が1回で分かる札にする。
PILLAR_CARD_JA = ('<li><div class="rs-card rs-pl"><b><span class="nb">売上シミュレーション</span></b>'
                  '<span class="rs-role">市場の値段は、この市場リサーチで。その値段で蓄電所がいくら稼ぐかは、売上シミュレーションで。</span>'
                  '<span>2MW・8MWh の蓄電所1基が、9つの管区でいくら稼げるかを、当社が公表データから計算した道具です。月と市場を選ぶと、その場で額が変わります'
                  '（1日の売上は毎日、ほかは毎月更新）。全部、無料・登録なしで使えます。</span>'
                  '<span class="rs-go"><a class="rs-main" data-cta="hub-earn-month" href="/column-bess-earnings">試算する &rarr;</a><a data-cta="hub-earn-day" href="/column-bess-earnings-day">1日の、30分ごとの動きと稼ぎ &rarr;</a>'
                  '<a data-cta="hub-earn-compare" href="/research/earnings">管区と市場を選んで比べる &rarr;</a><a data-cta="hub-earn-markets" href="/column-bess-earnings-markets">蓄電池が稼ぐ仕組み &rarr;</a><a data-cta="hub-earn-skill" href="/column-bess-earnings-skill">計算の式を全部 &rarr;</a></span></div></li>')
PILLAR_CARD_EN = ('<li><div class="rs-card rs-pl"><b><span class="nb">Revenue Simulator</span></b>'
                  '<span class="rs-role">Market prices: here in Market Research. What a battery earns at those prices: the Revenue Simulator.</span>'
                  '<span>A tool that shows what one 2MW / 8MWh battery storage plant can earn in each of Japan\'s nine grid areas, calculated by us from published data. '
                  'Choose a month and the markets, and the amounts change on the spot (daily revenue is updated every day, the rest monthly). All free, with no sign-up.</span>'
                  '<span class="rs-go"><a class="rs-main" data-cta="hub-earn-month" href="/en/column-bess-earnings">Try it &rarr;</a><a data-cta="hub-earn-day" href="/en/column-bess-earnings-day">Every 30 minutes of a day &rarr;</a>'
                  '<a data-cta="hub-earn-compare" href="/en/research/earnings">Compare areas and markets &rarr;</a><a data-cta="hub-earn-markets" href="/en/column-bess-earnings-markets">How a battery earns money &rarr;</a><a data-cta="hub-earn-skill" href="/en/column-bess-earnings-skill">All the formulas &rarr;</a></span></div></li>')
PILLAR_CSS = ('.rp-body .rs-card .rs-go{display:flex;flex-direction:column;gap:6px;margin-top:auto;padding-top:14px}\n'
              '.rp-body .rs-card .rs-go a{display:block;padding:9px 12px;border:2px solid #1D4ED8;border-radius:9px;background:#fff;font-size:.88rem;font-weight:700;line-height:1.4;color:#1D4ED8;text-decoration:none}\n'
              '.rp-body .rs-card .rs-go a:hover{background:#EAF0FE}\n'
              '.rp-body .rs-card .rs-go a.rs-main{padding:12px 14px;border-color:#1E3A8A;background:#1E3A8A;color:#fff;font-size:1rem;text-align:center}\n'
              '.rp-body .rs-card .rs-go a.rs-main:hover{background:#16306F}\n'
              '.rp-body .rs-card.rs-pl{border-top-color:#1E3A8A}\n'
              '.rs-card .rs-role{font-weight:700;color:#1F2A48;margin-bottom:8px}\n'
              '.rs-card.rs-pl:hover{transform:none;box-shadow:0 8px 22px rgba(31,42,72,.08)}\n')
for _l in ENTRY:
    if PILLAR_CSS not in ENTRY[_l]["css"]:
        ENTRY[_l]["css"] += PILLAR_CSS


def entry_body(lang):
    """入口の頭（ENTRY の body）。東京・九州のエリアの市場データ（焼いた頁だけ）は、市場データの行のすぐ下に1行で足す。"""
    b = ENTRY[lang]["body"]
    # 柱「2MW の蓄電所は、どこで、いくら稼げるか」の札を札の並びの3枚目に足す（2026-12-20・前は /research/earnings だけの札）
    card = (PILLAR_CARD_JA if lang == "ja" else PILLAR_CARD_EN)
    b = b.replace("</li></ul>", "</li>" + card + "</ul>", 1)
    areas = [(h, t) for h, t, _ in DATA_LINKS[lang] if "/area/" in h and h.lstrip("/") + "/index.html" in DATA_PAGES]
    if areas:
        note = ('  <p class="md-note">エリアごとの数字は ' + "・".join(f'<a href="{h}">{esc(t)}</a>' for h, t in areas) + ' に。</p>') if lang == "ja" else \
               ('  <p class="md-note">By area: ' + " / ".join(f'<a href="{h}">{esc(t)}</a>' for h, t in areas) + '.</p>')
        key = '<a href="/research/data">' if lang == "ja" else '<a href="/en/research/data">'
        lines = b.split("\n")
        k = next(n for n, l in enumerate(lines) if key in l)
        lines.insert(k + 1, note)
        b = "\n".join(lines)
    # 毎月の定点「蓄電所マーケット調べ」（scripts/build_survey.py が焼く・焼いた頁がある時だけ）は、市場データの行の段の終わりに1行で足す（2026-12-06）
    sv = "research/survey/index.html" if lang == "ja" else "en/research/survey/index.html"
    if os.path.isfile(os.path.join(ROOT, sv)):
        note = ('  <p class="md-note">蓄電所マーケットの売り案件と買主のリクエストを、月に1回、時点を決めて数える定点は <a href="/research/survey">蓄電所マーケット調べ</a> に。</p>'
                if lang == "ja" else
                '  <p class="md-note">A monthly fixed-date count of the listings and buyer requests on Chikudensho Market: <a href="/en/research/survey">Chikudensho Market Survey</a>.</p>')
        key = '<div class="rs-mk">'
        lines = b.split("\n")
        k = next((n for n, l in enumerate(lines) if key in l), None)
        if k is not None:
            lines.insert(k, note)
            b = "\n".join(lines)
    return b


def entry_split(lang):
    """入口の頭を (案内の箱を除いた頭, 蓄電所マーケットへの案内の箱) に分ける。箱は月号の一覧の後ろ＝頁の終わりに置く
    （2026-12-17 中島「ナレッジの価値をなくしてまで広告しない」）。写真つきの帯（/market-strip.js）が差された時は、台本がこの箱を隠す（data-mk-end）。"""
    lines = entry_body(lang).split("\n")
    mk = [l for l in lines if '<div class="rs-mk">' in l]
    return "\n".join(l for l in lines if l not in mk), "\n".join(mk).replace('<div class="rs-mk">', '<div class="rs-mk" data-mk-end style="margin-top:28px">')


def entry_jsonld(lang, rows):
    J = lang == "ja"
    path = "/research" if J else "/en/research"
    e = ENTRY[lang]
    items = [(BASE + path + "/flash", "蓄電所の市場ノート 見通し" if J else "Battery Storage Market Notes: Daily Outlook")]
    items.append((BASE + ("/column-bess-earnings" if J else "/en/column-bess-earnings"),
                  "売上シミュレーション（2MW の蓄電所は、どこで、いくら稼げるか）" if J else "Revenue Simulator: where, and how much, can a 2MW battery storage plant earn?"))
    if os.path.isfile(os.path.join(ROOT, path.lstrip("/"), "earnings", "index.html")):
        items.append((BASE + path + "/earnings", "管区ごとの、蓄電所の毎月の売上" if J else "Monthly revenue of a battery storage plant, by grid area"))
    items += [(f"{BASE}{path}/{r['key']}", r["title_h"]) for r in rows]
    return "\n".join([
        bmd.ld({"@context": "https://schema.org", "@type": "CollectionPage", "@id": BASE + path + "#webpage", "url": BASE + path,
                "name": e["title"], "description": e["desc"], "inLanguage": lang, "publisher": PUBLISHER if J else EN_PUBLISHER,
                "mainEntity": {"@type": "ItemList", "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "url": u, "name": n} for i, (u, n) in enumerate(items)]}}),
        bmd.ld(bmd.crumbs([("ホーム", BASE + "/"), ("市場リサーチ", BASE + path)] if J else [("Home", BASE + "/en"), ("Market Research", BASE + path)])),
    ])


def render_index_en(rows):
    """入口の頁 /en/research（頭は ENTRY["en"]・その下に月号の一覧の段 #monthly）。"""
    path = "/en/research"
    e = ENTRY["en"]
    head, mk = entry_split("en")
    li = "".join(
        f'<li><a class="t" href="/en/research/{r["key"]}">{esc(r["title_h"])}</a>'
        f'<div class="d">Published {en_date(r["issued"])} &middot; {esc(data_label_en(r["key"]))} &middot; PDF available</div><p>{esc(r["lead"])}</p></li>' for r in rows)
    body = f"""{bmd.nav_crumbs([("Home", "/en"), ("Market Research", path)])}
{head}
</div></section>
<section class="md" id="monthly"><div class="container rp-body">
  <h2 class="md-h">Monthly issues</h2>
  {month_strip([r["key"] for r in rows], "", "en")}
  <ul class="rp-list">{li}</ul>
  {backnumber_note(rows, "en")}
{mk}
</div></section>
{bmd.EN_FOOTER}
</body>
</html>
"""
    return page_head_en(e["title"], e["desc"], path, entry_jsonld("en", rows), "/research").replace("</style>", e["css"] + "</style>", 1) + body


def render_index(rows, has_en=False):
    """入口の頁 /research（頭は ENTRY["ja"]・その下に月号の一覧の段 #monthly・新しい号が上）。"""
    path = "/research"
    e = ENTRY["ja"]
    head, mk = entry_split("ja")
    li = "".join(
        f'<li><a class="t" href="/research/{r["key"]}">{esc(r["title_h"])}</a>'
        f'<div class="d">発行 {jp_date(r["issued"])}・{esc(data_label_ja(r["key"]))}・PDF あり</div><p>{esc(koma_plain(r["lead"]))}</p></li>' for r in rows)
    body = f"""{bmd.nav_crumbs([("ホーム", "/"), ("市場リサーチ", path)])}
{head}
</div></section>
<section class="md" id="monthly"><div class="container rp-body">
  <h2 class="md-h">月号の一覧</h2>
  {month_strip([r["key"] for r in rows])}
  <ul class="rp-list">{li}</ul>
  {backnumber_note(rows, "ja")}
{mk}
</div></section>
{bmd.FOOTER}
</body>
</html>
"""
    return page_head(e["title"], e["desc"], path, entry_jsonld("ja", rows), "/en/research" if has_en else None).replace("</style>", e["css"] + "</style>", 1) + body


# ---------------------------------------------------------------- トップの「今月の月報」の札（2026-11-03: 目立たなかったため追加）
HOME_MARK = ("<!--R:latest-->", "<!--/R:latest-->")
HOME_CSS = """<style>
.rp-home{padding:56px 0;background:#fff;border-top:4px solid var(--gold);border-bottom:1px solid var(--border,#e5e5e5)}
.rp-home-in{display:grid;grid-template-columns:1.05fr 1fr;gap:36px;align-items:center}
.rp-home ul{margin:14px 0 18px;padding-left:1.2em;line-height:1.85;color:var(--text-secondary,#555)}
.rp-home ul li{margin:6px 0}
.rp-home-lead{color:var(--text-secondary,#555);line-height:1.9;font-size:.92rem}
.rp-home-btns a{margin:4px 12px 4px 0;display:inline-block}
.rp-home-fig{display:block;text-decoration:none;color:var(--text-secondary,#555);font-size:.84rem}
.rp-home-fig img{display:block;width:100%;height:auto;border:1px solid var(--border,#e5e5e5);border-radius:8px;background:#fff;margin-bottom:6px}
@media (max-width:860px){.rp-home-in{grid-template-columns:1fr;gap:22px}.rp-home{padding:40px 0}}
</style>"""


def home_card(m, doc, figs, lang="ja"):
    """トップに置く最新号の札（今月の動き3つ・HOME_FIG の図・読む／PDF）。新しい号が出るたびに書き換わる。"""
    key = m["key"]
    y, mo = key.split("-")
    s1 = moves_sec(doc)
    src = "出典:" if lang == "ja" else "Source"
    moves = [t for k, t in (s1["items"] if s1 else []) if k == "li" and not t.startswith(src)][:3]
    fn = next((n for n, f in FIG_ACTIVE.items() if f == HOME_FIG), None)
    hit = next(((s, t) for s in doc["sections"] for k, t in s["items"] if k == "fig" and fn and re.match(r"(?:図|Figure )%d\b" % fn, t)), (None, ""))
    sec_f, cap_f = hit
    if lang == "ja":
        base, pdf = f"/research/{key}", f"/research/{key}/scix-bess-monthly-{key}.pdf"
        title = f"{NAME} {y}年{int(mo)}月号"
        lead = "蓄電所の3つの稼ぎ口、①需給調整市場（EPRX）・②卸電力市場（JEPX）・③容量市場（OCCTO）の数字を、公表データと当社の記録から毎月まとめています。図と数字は、出典を書けば資料にそのままお使いいただけます。"
        btn, pdf_l, back = f"{int(mo)}月号を読む", "PDF をダウンロード", "バックナンバー"
        back_href, label = "/research", "蓄電所の市場ノート"
        flash_href, flash_l = "/research/flash", "毎朝の見通し"
    else:
        base, pdf = f"/en/research/{key}", f"/en/research/{key}/scix-bess-monthly-{key}-en.pdf"
        title = doc["title"]
        lead = "A battery storage site earns from three markets: the balancing market (EPRX), the wholesale electricity market (JEPX) and the capacity market (OCCTO). Every month we chart the figures for all three from public data and our own records. Charts and figures may be reused with the source stated."
        btn, pdf_l, back = "Read this issue", "Download PDF", "All issues"
        back_href, label = "/en/research", "Market Notes"
        flash_href, flash_l = "/en/research/flash", "Daily Outlook"
    credit = ("需給調整市場の数字: " if lang == "ja" else "Balancing market figures: ") + eprx_credit.credit(lang)
    flash_link = (f'<a href="{flash_href}" style="color:var(--navy);border-bottom:1px solid var(--gold);text-decoration:none">{flash_l}</a>'
                  if os.path.exists(os.path.join(ROOT, flash_href.lstrip("/"), "index.html")) else "")
    fig = (f'<a class="rp-home-fig" href="{base}#s{sec_f["num"]}"><img src="{base}/f{fn}.png" alt="{esc(cap_f)}"{img_dims(figs[fn])} loading="lazy">{esc(cap_f)}</a>'
           if fn in figs and sec_f else "")
    return (f"""{HOME_MARK[0]}
{HOME_CSS}
<section class="rp-home" id="monthly-report"><div class="container"><div class="rp-home-in">
  <div>
    <div class="section-label">{label}</div>
    <h2 class="section-title" style="margin-bottom:10px"><a href="{base}" style="color:inherit;text-decoration:none">{esc(title)}</a></h2>
    <p class="rp-home-lead">{esc(lead)}</p>
    <ul>{"".join(f"<li>{esc(t)}</li>" for t in moves)}</ul>
    <p class="rp-home-lead" style="font-size:.8rem;margin:0 0 14px">{esc(credit)}</p>
    <p class="rp-home-btns"><a class="btn-primary" href="{base}">{btn}</a><a class="btn-secondary" style="color:var(--navy);border-color:var(--navy)" href="{pdf}" download>{pdf_l}</a><a href="{back_href}" style="color:var(--navy);border-bottom:1px solid var(--gold);text-decoration:none">{back}</a>{flash_link}</p>
  </div>
  {fig}
</div></div></section>
{HOME_MARK[1]}""")


def put_home(rel, card):
    """index.html の印の間を札に替えた中身を返す（印が無ければ None）。"""
    p = os.path.join(ROOT, rel)
    t = open(p, encoding="utf-8").read()
    i, j = t.find(HOME_MARK[0]), t.find(HOME_MARK[1])
    if i < 0 or j < i:
        print(f"注意: {rel} に {HOME_MARK[0]} の印が無い（トップの札は書かない）")
        return None
    return t[:i] + card + t[j + len(HOME_MARK[1]):]


# ---------------------------------------------------------------- 書き出し
def sitemap_add(text, rows, en_rows=()):
    """/research と各月の行を足す。英語版（en_rows＝英語のページがある月）があれば hreflang の相互の行も（日本語の行は書き直す）。
    lastmod は 発行日と今の sitemap の値の新しいほう＝頁の JSON-LD の dateModified と同じ値（modified_of。頁を変えた日は stamp_sitemap.py が
    sitemap と頁の両方を進めるので、焼き直しで戻さない。2026-11-22 中島「Seo 対策も徹底して やって」）。"""
    en_keys = {r["key"] for r in en_rows}

    def lastmod_of(path, issued):
        return modified_of(path, issued, text)

    def ent(path, lastmod, pr, en_path=None, lang="ja"):
        lastmod = lastmod_of(path, lastmod)
        other = ""
        if en_path:
            ja_p, en_p = (path, en_path) if lang == "ja" else (en_path, path)
            self_en, self_ja = f'<xhtml:link rel="alternate" hreflang="en" href="{BASE}{en_p}"/>', f'<xhtml:link rel="alternate" hreflang="ja" href="{BASE}{ja_p}"/>'
            links = (self_ja + self_en) if lang == "ja" else (self_en + self_ja)
        else:
            links = f'<xhtml:link rel="alternate" hreflang="ja" href="{BASE}{path}"/>'
        return f"  <url><loc>{BASE}{path}</loc>{links}<priority>{pr}</priority><lastmod>{lastmod}</lastmod></url>\n"
    want = [("/research", max(r["issued"] for r in rows), "0.7", "/en/research" if en_keys else None, "ja")] + [
        (f"/research/{r['key']}", r["issued"], "0.6", f"/en/research/{r['key']}" if r["key"] in en_keys else None, "ja") for r in rows]
    if en_keys:
        want += [("/en/research", max(r["issued"] for r in en_rows), "0.6", "/research", "en")] + [
            (f"/en/research/{r['key']}", r["issued"], "0.5", f"/research/{r['key']}", "en") for r in en_rows]
    add = ""
    for p, d, pr, enp, lang in want:
        new = ent(p, d, pr, enp, lang)
        pat = re.compile(r"  <url><loc>" + re.escape(BASE + p) + r"</loc>.*?</url>\n")
        if pat.search(text):
            text = pat.sub(lambda _m: new, text, count=1)   # 既にある行は同じ形に（日本語の行に hreflang="en" が足されるだけ）
        else:
            add += new
    return xdefault.sitemap(text.replace("</urlset>", add + "</urlset>", 1) if add else text)


def main():
    check = "--check" in sys.argv
    months = find_months()
    if not months:
        # 号は消えない＝1本も無いのは、置き場（外付けの Drive）が見えていない時。0 で返すと、頁が古いまま「変化なし」で終わる（2026-12-25）
        print("月報が見つからない（Drive の _作成物/<YYYYMM>_月報/）。何も書かずに rc 3 で返す。")
        return 3
    docs, hits = {}, []
    for m in months:
        md_text = open(m["md"], encoding="utf-8").read()
        hits += japanese_scan(m["pdf"]) + safety_scan(m, md_text, pdf_text(m["pdf"]))
        docs[m["key"]] = parse_md(eprx_credit.report_text(md_text, "ja"))   # 取引所の数の出典の行は、取引所が示した決まった字で出す
        move_partial(docs[m["key"]])                     # 月の途中の数字は速報の頁へ（2026-11-23）
        if m["en_md"]:
            en_text = open(m["en_md"], encoding="utf-8").read()
            hits += japanese_scan(m["en_pdf"]) + safety_scan(m, en_text, pdf_text(m["en_pdf"]), "en")
            docs[m["key"] + ":en"] = parse_md(eprx_credit.report_text(en_text, "en"), "en")
            move_partial(docs[m["key"] + ":en"], "en")
    if hits:
        print("NG 公開してはいけない語が月報の中にある。何も書かずに止める:")
        print("\n".join(hits))
        return 2

    files = {}   # 相対パス -> bytes
    rows = []
    # 市場データ（号をまたいだ推移）とエリアの頁（2026-11-21）。号と同じ md の表から焼く（build_report_data.py）。
    # 号の頁・一覧の頁の入口（data_section）が、焼かれた頁だけを指すように、先に焼く。
    rd_files, rd_sm, rd_notes = brd.build(sys.modules[__name__], months, docs)
    for n in rd_notes:
        print(n)
    if any(n.startswith("NG") for n in rd_notes):        # 容量市場・長期脱炭素の CSV の出典の列が空など。--check でも通さない（2026-11-23）
        return 2
    files.update(rd_files)
    DATA_PAGES.clear()
    DATA_PAGES.update(k for k in rd_files if k.endswith("/index.html"))
    DATA_CSVS.clear()
    DATA_CSVS.update(k for k in rd_files if k.endswith(".csv"))
    with tempfile.TemporaryDirectory() as tmp:
        for m in months:                                 # 新しい月が先
            doc = docs[m["key"]]
            nav = [x["key"] for x in months]             # 月号を選ぶ札（全部の号）
            if not doc["issued"]:
                print(f"NG {m['key']}: 発行日が MD に無い"); return 2
            set_fig_map(m)                               # 表を使わない号は号の図の番号（_figs.json）
            CSV_OUT.clear()
            figs = en_fig_by_number(fig_sources(m))      # 図N → ファイル（図4 は f9.png など。日本語も同じ対応＝2026-11-02 まで図4〜10 が題と別の図だった）
            page_imgs = {} if figs else render_pdf_pages(m["pdf"], tmp)
            html_, _ = render_month(m, doc, figs, page_imgs, bool(m["en_md"]), nav)
            d = f"research/{m['key']}"
            files[f"{d}/index.html"] = html_.encode("utf-8")
            for name, crows, src in CSV_OUT:             # 隠れた表の CSV（1行目に出典）。名前は crows（外の rows＝号の一覧を上書きしない。表を使わない号で一覧が壊れて落ちた＝2026-12-01）
                files[f"{d}/{name}"] = csv_bytes(crows, src, m["key"], "ja")
            files[f"{d}/scix-bess-monthly-{m['key']}.pdf"] = open(m["pdf"], "rb").read()
            for n, p in figs.items():
                files[f"{d}/f{n}.png"] = shrink_png.shrink(open(p, "rb").read(), os.path.join(ROOT, d, f"f{n}.png"))
            for n, p in page_imgs.items():
                files[f"{d}/p{n}.png"] = shrink_png.shrink(open(p, "rb").read(), os.path.join(ROOT, d, f"p{n}.png"))
            s1 = moves_sec(doc)
            moves = [t for k, t in (s1["items"] if s1 else []) if k == "li" and not t.startswith("出典:")]
            y, mo = m["key"].split("-")
            rows.append({"key": m["key"], "issued": doc["issued"], "title_h": f"{NAME} {y}年{int(mo)}月号",
                         "lead": " ".join(moves[:2]) or doc["intro"]})
        files["research/index.html"] = render_index(rows, any(m["en_md"] for m in months)).encode("utf-8")
        latest = months[0]                                # find_months は新しい月が先（2026-11-05 バックナンバーを足したら [-1] は一番古い4月号になる。最新月が一番上に来るようにする）
        set_fig_map(latest)
        home = put_home("index.html", home_card(latest, docs[latest["key"]], en_fig_by_number(fig_sources(latest))))
        if home is not None:
            files["index.html"] = home.encode("utf-8")
        en_rows = []
        en_months = [m for m in months if m["en_md"]]
        for m in en_months:
            nav_en = [x["key"] for x in en_months]
            doc = docs[m["key"] + ":en"]
            if not doc["issued"]:
                print(f"NG {m['key']}: 英語版の発行日（Published …）が MD に無い"); return 2
            set_fig_map(m)
            CSV_OUT.clear()
            figs = en_fig_by_number(fig_sources(m, "figs_en"))
            html_, _ = render_month_en(m, doc, figs, nav_en)
            d = f"en/research/{m['key']}"
            files[f"{d}/index.html"] = html_.encode("utf-8")
            for name, crows, src in CSV_OUT:
                files[f"{d}/{name}"] = csv_bytes(crows, src, m["key"], "en")
            files[f"{d}/scix-bess-monthly-{m['key']}-en.pdf"] = open(m["en_pdf"], "rb").read()
            for n, p in figs.items():
                files[f"{d}/f{n}.png"] = shrink_png.shrink(open(p, "rb").read(), os.path.join(ROOT, d, f"f{n}.png"))
            s1 = moves_sec(doc)
            moves = [t for k, t in (s1["items"] if s1 else []) if k == "li" and not t.startswith("Source")]
            en_rows.append({"key": m["key"], "issued": doc["issued"], "title_h": doc["title"], "lead": " ".join(moves[:2]) or doc["intro"]})
        if en_rows:
            files["en/research/index.html"] = render_index_en(en_rows).encode("utf-8")
            le = [m for m in months if m["en_md"]][0]     # 英語版のある最新の月
            set_fig_map(le)
            home = put_home("en/index.html", home_card(le, docs[le["key"] + ":en"], en_fig_by_number(fig_sources(le, "figs_en")), "en"))
            if home is not None:
                files["en/index.html"] = home.encode("utf-8")
        lt = months[0]
        files["research/latest.json"] = latest_json(
            lt, docs[lt["key"]], open(lt["md"], encoding="utf-8").read(),
            docs.get(lt["key"] + ":en"), open(lt["en_md"], encoding="utf-8").read() if lt["en_md"] else "").encode("utf-8")
        sm_path = os.path.join(ROOT, "sitemap.xml")
        sm = open(sm_path, encoding="utf-8").read()
        sm2 = sitemap_add(sm, rows, en_rows)
        # 市場データ・エリアの頁の lastmod も号の頁と同じ（最新の号の発行日＝頁の dateModified）
        sm2 = brd.sitemap_add(sm2, list(rd_sm), BASE)
        if sm2 != sm:
            files["sitemap.xml"] = sm2.encode("utf-8")

        changed = []
        for rel, data in sorted(files.items()):
            p = os.path.join(ROOT, rel)
            old = open(p, "rb").read() if os.path.isfile(p) else None
            if old != data:
                changed.append(rel)
                if not check:
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "wb") as f:
                        f.write(data)
    print(("ずれ: " if check else "更新: ") + (", ".join(changed) if changed else "なし（最新）"))
    return 1 if (check and changed) else 0


if __name__ == "__main__":
    sys.exit(main())
