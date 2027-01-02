#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""報道資料室の、プレスリリース1本ごとの頁（/newsroom/<slug>・英語の本は /en/newsroom/<slug>）の部品。

scripts/build_newsroom.py が使う（この台本だけを走らせる事はない）。受け持ちは3つ:
  1. 取り出し  extract(outlet, html)   配信先の公開の頁（PR TIMES・ValuePress!）から、当社が配信した本の本文を段の並びにする。
  2. 検査      body_problems(body, page)  本文に、公開の倉に載せない物が入っていないかを見る（1つでもあれば頁にしない＝一覧の行だけ）。
  3. 頁        render_page(...)        動かない自社の頁（全文・出典の書き方・データの住所・配信先・蓄電所マーケットの入口・窓口・NewsArticle）。

本文は配信した本の字のまま（言い直さない）。変えるのは形だけ:
  - 空の段は落とす／【…】だけの段は小見出しにする
  - 配信先の頁の画像は使わない（図の説明の字だけ持ち、自社の頁の図を決めた本だけ図を出す）
  - リンクは、配信先の数え口（ValuePress! の link_counter）をほどき、計測の印（utm_*・src）を外す。蓄電所マーケット行きには ?src=newsroom を付ける

載せない物（O16-19・O16-7・O07-60）: 価格・単価・手数料・工事費負担金の額・利回り・区分ごとの相場・売主や窓口や関係者の名前と連絡先・
住所・地番・座標・案件の番号と個別の案件名・社内メモ・取引の実績（成約件数・取扱高・取引先名）・先行買取・NDA の相手の名前。
市場の公表価格（落札価格・上限価格・エリアプライスなど）は書いてよい。売上ラボの頁を指す本の、当社が計算した売上の額（○万円）だけは通す（狭い例外＝下の LAB_*）。機械で見切れない物（個別の案件名・人の名前）は、頁にする前に人の目でも読む。
名前そのものを公開の倉に書けない語（NDA の相手の名前など）は、倉の外のファイルを環境変数 SCIX_NG_WORDS_FILE で渡して見る（private_words）。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import base64
import html
import json
import os
import re
import unicodedata
import urllib.parse
from html.parser import HTMLParser

import xdefault
import eprx_credit  # 取引所（EPRX）の公表データの、決まった出典の字

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "eprx_credit.json"), encoding="utf-8") as _f:
    _eprx = json.load(_f)
EPRX_IDS, EPRX_MEMBER_IDS = frozenset(_eprx["newsroom"]), frozenset(_eprx["newsroom_members"])

BASE = "https://www.scix.co.jp"
MARKET = "https://dealroom.scix.co.jp"
OWN_HOSTS = ("www.scix.co.jp", "scix.co.jp")
MARKET_HOST = "dealroom.scix.co.jp"
MARKET_SRC = "newsroom"                      # 蓄電所マーケット行きのリンクに付ける印（?src=newsroom）
JST = "+09:00"

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
BLOCK = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "td", "th", "figcaption", "blockquote", "dt", "dd"}
SKIP = {"script", "style", "noscript", "template", "svg", "button", "form", "iframe"}


# ---------------------------------------------------------------- 1. 取り出し

def _clean(s: str) -> str:
    return re.sub(r"[ \t\r\n\u00a0]+", " ", s)


def clean_url(url: str) -> str:
    """リンクの行き先から計測の印を外す。自社の頁は /… の形に、蓄電所マーケット行きは ?src=newsroom に、ほかは https の住所のまま。
    使えない行き先（相対の住所・http 以外）は ""。"""
    url = url.strip()
    try:
        u = urllib.parse.urlsplit(url)
    except ValueError:
        return ""
    if u.scheme not in ("http", "https") or not u.netloc:
        return ""
    host = u.netloc.lower()
    q = [(k, v) for k, v in urllib.parse.parse_qsl(u.query, keep_blank_values=True)
         if not k.lower().startswith("utm_") and not (k == "src" and host in OWN_HOSTS + (MARKET_HOST,))]
    if host == MARKET_HOST:
        q.append(("src", MARKET_SRC))
    query = urllib.parse.urlencode(q)
    path = u.path or "/"
    if host in OWN_HOSTS:
        return path + ("?" + query if query else "") + ("#" + u.fragment if u.fragment else "")
    return urllib.parse.urlunsplit(("https" if host == MARKET_HOST else u.scheme, u.netloc, path, query, u.fragment))


# 蓄電所マーケットの側で住所が変わった頁（前の道 → 今の道）。配信した本の中の古い住所を、押した時に今の頁へ直に着くようにする
MARKET_MOVED = {"/start/buy": "/", "/start/sell": "/sell-start"}
_OWN_MOVED = None


def own_moved() -> dict:
    """会社サイトの中の転送（vercel.json の redirects のうち、決まった住所から自社の頁への物）。"""
    global _OWN_MOVED
    if _OWN_MOVED is None:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vercel.json"), encoding="utf-8") as fh:
            _OWN_MOVED = {r["source"]: r["destination"] for r in json.load(fh).get("redirects") or []
                          if not re.search(r"[:*(]", r["source"]) and not r.get("has") and not r.get("missing")}
    return _OWN_MOVED


def live_href(href: str) -> str:
    """配信した本の中のリンクの、今の行き先。頁をまとめて住所が変わっていれば、転送を挟まず今の頁を指す（字と本文のデータは配信のまま）。"""
    for _ in range(5):
        u = urllib.parse.urlsplit(href)
        if href.startswith("/"):
            to = own_moved().get(u.path.rstrip("/") or "/")
        elif u.netloc.lower() == MARKET_HOST:
            to = MARKET_MOVED.get(u.path.rstrip("/"))
            to = to and MARKET + to
        else:
            to = None
        if not to:
            return href
        t = urllib.parse.urlsplit(to)
        href = clean_url(urllib.parse.urlunsplit((t.scheme or "https", t.netloc or OWN_HOSTS[0], t.path, t.query or u.query, t.fragment or u.fragment)))
    return href


def shown_url(href: str) -> str:
    """リンクの字が住所そのものだった時に出す字（計測の印の無い住所）。"""
    if href.startswith("/"):
        return BASE + href
    u = urllib.parse.urlsplit(href)
    if u.netloc.lower() == MARKET_HOST:
        q = [(k, v) for k, v in urllib.parse.parse_qsl(u.query, keep_blank_values=True) if k != "src"]
        return urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, urllib.parse.urlencode(q), u.fragment))
    return href


def unwrap(href: str, text: str) -> str:
    """配信先の数え口（ValuePress! の /bin/tools/link_counter?l=…）をほどいて、本の中の元の住所にする。"""
    if "/bin/tools/link_counter" in href:
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(href).query))
        s = q.get("l", "")
        for _ in range(2):                    # base64 が2重
            try:
                s = base64.b64decode(s + "=" * (-len(s) % 4)).decode("utf-8")
            except Exception:                 # noqa: BLE001
                s = ""
                break
        if s.startswith(("http://", "https://")):
            return s
        t = text.strip()
        return t if t.startswith(("http://", "https://")) else ""
    return href


class _Body(HTMLParser):
    """配信先の頁から、本文の入れ物の中だけを段の並びにする。"""

    def __init__(self, is_container):
        super().__init__(convert_charrefs=True)
        self.is_container = is_container
        self.depth = 0            # 入れ物に入ってからの入れ子の深さ（0＝外）
        self.done = False
        self.skip = 0
        self.blocks = []
        self.runs = []            # いまの段の中身（字か {"href","text"}）
        self.kind = "p"
        self.link = None
        self.in_fig = 0
        self.fig_at = 0

    def _flush(self, kind=None):
        runs = []
        for r in self.runs:
            if isinstance(r, str):
                if runs and isinstance(runs[-1], str):
                    runs[-1] += r
                else:
                    runs.append(r)
            else:
                runs.append(r)
        runs = [_clean(r) if isinstance(r, str) else r for r in runs]
        if runs and isinstance(runs[0], str):
            runs[0] = runs[0].lstrip()
        if runs and isinstance(runs[-1], str):
            runs[-1] = runs[-1].rstrip()
        runs = [r for r in runs if r != ""]
        self.runs = []
        k = kind or self.kind
        if k == "fig":
            self.blocks.append({"t": "fig", "caption": "".join(r if isinstance(r, str) else r["text"] for r in runs)})
        elif runs:
            self.blocks.append({"t": "h" if k == "h" else "p", "runs": runs})

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.done:
            return
        if self.depth == 0:
            if self.is_container(tag, a):
                self.depth = 1
            return
        if tag not in VOID:
            self.depth += 1
        if self.skip or tag in SKIP:
            if tag not in VOID:
                self.skip += 1
            return
        if tag in BLOCK:
            self._flush()
            self.kind = "h" if tag in ("h1", "h2", "h3", "h4", "h5", "h6") else ("fig" if tag == "figcaption" else "p")
        elif tag == "figure":
            self._flush()
            self.in_fig += 1
            self.fig_at = len(self.blocks)
        elif tag == "br":
            self.runs.append(" ")
        elif tag == "a":
            self.link = {"href": a.get("href") or "", "text": ""}

    def handle_endtag(self, tag):
        if self.done or self.depth == 0 or tag in VOID:
            return
        self.depth -= 1
        if self.depth == 0:
            self._flush()
            self.done = True
            return
        if self.skip:
            self.skip -= 1
            return
        if tag == "a" and self.link is not None:
            ln, self.link = self.link, None
            text = _clean(ln["text"]).strip()
            href = clean_url(unwrap(ln["href"], text))
            if not text:
                return
            if not href:
                self.runs.append(text)
                return
            if text.startswith(("http://", "https://")):
                text = shown_url(href)
            self.runs.append({"href": href, "text": text})
        elif tag in BLOCK:
            self._flush()
            self.kind = "p"
        elif tag == "figure":
            self._flush()
            self.in_fig -= 1
            if len(self.blocks) == self.fig_at:          # 説明の字の無い図も、図があった所として持つ
                self.blocks.append({"t": "fig", "caption": ""})

    def handle_data(self, data):
        if self.done or self.depth == 0 or self.skip:
            return
        if self.link is not None:
            self.link["text"] += data
        else:
            self.runs.append(data)


def _ld_article(page: str) -> dict:
    for m in re.finditer(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            j = json.loads(m.group(1))
        except ValueError:
            continue
        for o in (j if isinstance(j, list) else [j]):
            if isinstance(o, dict) and o.get("@type") == "NewsArticle":
                return o
    return {}


def iso_jst(s: str) -> str:
    """配信先の頁の日時（"2026-12-04 14:00:02"・"2026-12-04T11:00:00+09:00"）を、日本時間の ISO の形にそろえる。読めなければ ""。"""
    m = re.match(r"(\d{4}-\d\d-\d\d)[ T](\d\d:\d\d)(?::(\d\d))?", s or "")
    if not m:
        return ""
    return f"{m.group(1)}T{m.group(2)}:{m.group(3) or '00'}{JST}"


def _inner_text(page: str, pattern: str) -> str:
    m = re.search(pattern, page, re.S)
    return _clean(html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip() if m else ""


def extract(outlet: str, page: str) -> dict:
    """配信先の公開の頁から、題・前書き・配信の日時・本文の段を取り出す。本文の入れ物が見つからなければ blocks は空。"""
    if outlet == "prtimes":
        is_c = lambda tag, a: a.get("id") == "press-release-body"                         # noqa: E731
        sub = _inner_text(page, r'<h2[^>]*id="press-release-subtitle"[^>]*>(.*?)</h2>')
    elif outlet == "valuepress":
        is_c = lambda tag, a: tag == "div" and "main_text" in (a.get("class") or "").split()   # noqa: E731
        sub = _inner_text(page, r'<p class="pressrelease_detail_text">(.*?)</p>')
    else:
        raise ValueError(outlet)
    p = _Body(is_c)
    p.feed(page)
    p.close()
    ld = _ld_article(page)
    blocks = []
    for b in p.blocks:
        if b["t"] == "p" and len(b["runs"]) == 1 and isinstance(b["runs"][0], str) and re.fullmatch(r"【[^】]{1,60}】", b["runs"][0]):
            b = {"t": "h", "runs": b["runs"]}
        blocks.append(b)
    return {"title": _clean(ld.get("headline") or "").strip(), "subtitle": sub,
            "published": iso_jst(ld.get("datePublished") or ""), "blocks": blocks}


def block_text(b: dict) -> str:
    if b["t"] == "fig":
        return b.get("caption", "")
    return "".join(r if isinstance(r, str) else r["text"] for r in b["runs"])


def body_text(body: dict) -> str:
    """検査にかける字の全部（題・前書き・段・図の説明・リンクの行き先）。"""
    parts = [body.get("title", ""), body.get("subtitle", "")]
    for b in body.get("blocks", []):
        parts.append(block_text(b))
        for r in b.get("runs", []):
            if not isinstance(r, str):
                parts.append(r["href"])
    return "\n".join(parts)


# ---------------------------------------------------------------- 2. 検査（載せない物）

OWN_MAIL = "s@scix.co.jp"
OWN_TEL = re.compile(r"03[-‐ー－ ]?6691[-‐ー－ ]?3484|\+81[- ]?3[- ]?6691[- ]?3484")
OWN_ADDR = ("東京都中央区",)                   # 当社の所在地（会社概要の段）
# 公表の出どころとして本に出てよい会社・団体（取引の相手ではない＝送配電会社・市場の運営・国の機関・配信先）
PUBLIC_ORGS = (
    "サイエンスエックス株式会社", "Science X Inc.", "ScienceX",
    "北海道電力ネットワーク株式会社", "東北電力ネットワーク株式会社", "東京電力パワーグリッド株式会社", "中部電力パワーグリッド株式会社",
    "北陸電力送配電株式会社", "関西電力送配電株式会社", "中国電力ネットワーク株式会社", "四国電力送配電株式会社", "九州電力送配電株式会社",
    "沖縄電力株式会社", "株式会社PR TIMES", "株式会社バリュープレス",
)
ORG_RX = re.compile(r"(?:[一-龥ァ-ヶーA-Za-zＡ-Ｚａ-ｚ0-9&＆・]{1,24})(?:株式会社|合同会社|有限会社|合資会社)"
                    r"|(?:株式会社|合同会社|有限会社|合資会社)(?:[一-龥ァ-ヶーA-Za-zＡ-Ｚａ-ｚ0-9&＆・ ]{1,24})"
                    r"|（株）|\(株\)|㈱|㈲")
NUM = r"[0-9０-９][0-9０-９,，.．]*"
PRICE = "価格・単価・相場"                      # この決まりにだけ、下の LAB_* の狭い例外がある
RULES = [
    ("手数料・利回り", re.compile(r"手数料|仲介料|紹介料|利回り|IRR|収益率|commission|brokerage fee|\byield", re.I)),
    ("取引の実績", re.compile(r"成約|取扱高|取扱件数|取引先|売却実績|販売実績|仲介実績|track record", re.I)),
    ("先行買取", re.compile(r"先行買取|先行取得")),
    (PRICE, re.compile(r"仕入|販売価格|売値|売価|希望価格|売買価格|買取価格|譲渡価格|坪単価|相場"
                              r"|%s\s*(?:兆|億|万)\s*(?:%s)?\s*(?:万\s*)?円|万円\s*[/／]|[¥￥$＄]\s*%s|%s\s*(?:million|billion)\s*(?:yen|JPY)" % (NUM, NUM, NUM, NUM), re.I)),
    ("工事費負担金の額", re.compile(r"負担金[^。\n]{0,24}?%s\s*(?:億|万|千)?\s*円" % NUM)),
    ("住所・地番・座標", re.compile(r"地番|番地|丁目|%s\s*番\s*%s|字[一-龥]{1,6}%s|[23]\d\.\d{3,}\s*[,、，]\s*1[234]\d\.\d{3,}" % (NUM, NUM, NUM))),
    ("市区町村（都道府県より細かい所）", re.compile(r"(?:都|道|府|県)[一-龥ァ-ヶー][一-龥ぁ-んァ-ヶー]{0,6}?(?:市|郡|町|村|区)(?![場街況販町])")),
    ("案件の番号", re.compile(r"(?<![A-Za-z])(?:S?HV|UR|GT)[-‐－]?\d{1,4}(?!\d)")),
    # 「仕様」「同様」「皆様」「空模様」は名前ではない（名前の終わりに来ない字＝仕・同・皆・模 の直後の「様」だけ外す。ほかの字の後の「様」は今までどおり止める）
    ("人の名前（敬称つき）", re.compile(r"[一-龥ァ-ヶー]{1,6}\s?(?:(?<![仕同皆模])様|さん)(?![々子式ま])|[一-龥]{1,4}\s?[一-龥]{1,4}氏")),
    ("社内の語", re.compile(r"社内メモ|内部参考|仕入値|owner限定|売主名|元付")),
]
NG_FILE_ENV = "SCIX_NG_WORDS_FILE"

# 狭い例外（2026-12-30）: 公表データから当社が計算した「2MW の蓄電所1基の売上」は、売上ラボの頁に毎日だれでも見られる形で出ている。その額の字だけを通す
# （案件の価格・土地代・負担金・手数料は今までどおり止める。PRICE のほかの決まりは1つも変わらない）。下の全部が揃った額だけで、迷う形は止める側に倒す。
#   本    … 関係する頁（releases.json の page）が LAB_PAGES に在る／題に「売上」か「稼」が在る／題か本文に「当社の計算」か「当社が計算」が在る
#   額    … 形が「数字＋万円」だけで1億円より小さい（億・円・千円・¥・幅の「〜」・後ろの「/」・間の空いた字は止まる）／すぐ前が、地域・日・月・売上の字（LAB_LEAD）
#   まわり … 額の在る段・その章の見出し【…】・すぐ上の札の行（「。」で終わらない短い行）に、値段や払うお金・よその蓄電所の語（LAB_STOP）が無い／その章に「売上」か「稼」が在る
# page を渡さない所（計算の元の Excel・PDF＝newsroom_files.py、媒体の記事の題＝build_newsroom.media_text_problems）には、例外は無い。
LAB_PAGES = tuple("/column-bess-earnings" + x for x in ("", "-day", "-areas", "-markets", "-skill", "-sources"))   # -build（建てる所と売り案件の本）・-actuals（よその実績）は入れない
LAB_SALES = re.compile(r"売上|稼")
LAB_CALC = re.compile(r"当社の計算|当社が計算")
LAB_LEAD = re.compile(r"(?:北海道|東北|東京|中部|北陸|関西|中国|四国|九州|[0-9][日月]|[次前]の[日月]|売上|稼ぎ)(?:は|が|で|では|の|も)?、?(?:月|1日)?約?$")
LAB_STOP = re.compile(r"[価値費税賃金坪払借貸譲損罰]|(?<![無資])料|代(?!表)|地(?!域)|資(?![料源])|買(?!われ)|売(?!上|り上)|[あ当]たり|につき|k[Ww]|m2"
                      r"|工事|建設|設備|撤去|造成|案件|物件|権利|契約|見積|査定|落札|入札|購入|取得|仕入|補助|予算|保[険証]|報酬|利(?!用)|客|他社|よそ|事業者|所有|実際|実績(?!データ)")


def private_words() -> list:
    """公開の倉に名前そのものを書けない語（NDA の相手の名前など）。倉の外のファイル（1行1語・# は注）を環境変数 SCIX_NG_WORDS_FILE で渡す。
    渡されていなければ空（その分は、頁にする前の人の目と、配信の前の検査が受け持つ）。"""
    path = os.environ.get(NG_FILE_ENV, "")
    if not path:
        return []
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError as ex:
        raise SystemExit(f"{NG_FILE_ENV} のファイルが読めない: {ex}")
    return [w.strip() for w in lines if w.strip() and not w.lstrip().startswith("#")]


MAIL_RX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
TEL_RX = re.compile(r"(?<![\d.])0\d{1,4}[-‐ー－ ]\d{1,4}[-‐ー－ ]\d{3,4}(?!\d)")


def _flat(s: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s))


def lab_release(body: dict, page: str | None, text: str) -> bool:
    """売上ラボの売上の額を通してよい本か（LAB_* の「本」の条件）。"""
    at = (page or "").split("#")[0].split("?")[0].rstrip("/")
    return at in LAB_PAGES and bool(LAB_SALES.search(body.get("title", "")) and LAB_CALC.search(text))


def lab_amount(text: str, m) -> bool:
    """PRICE に当たった1か所が、売上ラボの売上の額として通してよい物か（LAB_* の「額」と「まわり」の条件）。"""
    if not re.fullmatch(NUM + "万円", m.group(0)) or re.match(r"\s*[/／]", text[m.end():]):
        return False
    try:
        if float(_flat(m.group(0)[:-2]).replace(",", "")) >= 10000:
            return False
    except ValueError:
        return False
    if not LAB_LEAD.search(_flat(text[text.rfind("\n", 0, m.start()) + 1:m.start()])):
        return False
    lines, i = [_flat(x) for x in text.split("\n")], text.count("\n", 0, m.start())
    heads = [k for k, x in enumerate(lines) if re.fullmatch(r"【.+】", x)]
    top, end = max([k for k in heads if k <= i], default=0), min([k for k in heads if k > i], default=len(lines))
    label = next((x for x in reversed(lines[:i]) if x and not re.match(r"[a-z]+:|/", x)), "")   # リンクの行き先の行は飛ばす
    near = [lines[i], lines[top] if top in heads else "", label if len(label) <= 60 and not label.endswith("。") else ""]
    return bool(LAB_SALES.search("".join(lines[top:end]))) and not any(LAB_STOP.search(x) for x in near)


def body_problems(body: dict, page: str | None = None) -> list:
    """本文に載せない物が入っていないか。入っていれば訳の並び（空なら頁にしてよい）。
    page＝その本の関係する頁（releases.json の page）。渡した時だけ、売上ラボの売上の額の狭い例外（LAB_*）を見る。
    body["allow"]＝[{"text": 本文の中の字, "why": 訳}] は、人が読んで「載せない物ではない」と確かめた言い回し（その字だけ検査から外す）。"""
    text = body_text(body)
    for a in body.get("allow", []):
        if not a.get("text") or not a.get("why"):
            return ["allow には text と why が要る"]
        if a["text"] not in text:
            return [f"allow の字が本文に無い: {a['text'][:30]}"]
        text = text.replace(a["text"], " ")
    for s in OWN_ADDR + PUBLIC_ORGS:
        text = text.replace(s, " ")
    out, lab = [], lab_release(body, page, text)
    for name, rx in RULES:
        m = next((x for x in rx.finditer(text) if not (lab and name == PRICE and lab_amount(text, x))), None)
        if m:
            out.append(f"{name}: 「{_near(text, m)}」")
    for m in MAIL_RX.finditer(text):
        if m.group(0).lower() != OWN_MAIL:
            out.append(f"連絡先（メール）: 「{m.group(0)}」")
            break
    for m in TEL_RX.finditer(text):
        if not OWN_TEL.fullmatch(m.group(0)):
            out.append(f"連絡先（電話）: 「{m.group(0)}」")
            break
    m = ORG_RX.search(text)
    if m:
        out.append(f"会社の名前（公表の出どころの一覧に無い）: 「{_near(text, m)}」")
    low = text.lower()
    if any(w.lower() in low for w in private_words()):
        out.append("倉の外の一覧にある語（語そのものは出さない）")
    return out


def _near(text: str, m) -> str:
    a, b = max(0, m.start() - 12), min(len(text), m.end() + 12)
    return text[a:b].replace("\n", " ")


# ---------------------------------------------------------------- 3. 頁

PG = {
    "ja": dict(
        label="プレスリリース", crumb="{}の発表", by="サイエンスエックス株式会社", sep="　",
        dist="配信", posted="当サイトへの掲載", updated="最終更新",
        cite_h="この発表の数字を引く時は",
        cite_p="この発表の数字や図表は、出典を書いていただければ、許諾の連絡なしにお使いいただけます。出典は、次のように書いてください。",
        cite_fmt="出典：サイエンスエックス株式会社『{title}』（{date}）{url}",
        cite_more=("引用・転載ガイド（出典の書き方・図表・埋め込みコード）を見る →", "/press"),
        file_h="計算の元のデータ", file_label={"xlsx": "計算の元の数と図", "pdf": "印刷して読める資料"}, file_size="（{kind}・{size}）",
        data_h="関係する頁とデータ", data_page="関係する頁: ", csv="（CSV）",
        outlet_h="配信先", outlet_p="この発表は、{date}に {outlet} で配信しました。", outlet_a="{outlet} の頁を見る ↗",
        mk_h="蓄電所マーケット",
        mk_text="売り案件そのものは、蓄電所マーケットで登録なしで一覧できます（価格と資料は無料の登録のあと）。",
        mk_btn="蓄電所マーケットで案件を見る",
        ct_h="報道の窓口", ct_more=("取材・問い合わせの窓口を見る →", "/newsroom#contact"),
        back=("← プレスリリースの一覧へ", "/newsroom#releases"), fig_from="図の元の頁を見る →",
        org="サイエンスエックス株式会社", brand="サイエンスエックス", pipe="｜",
        other_lang="English version →",
    ),
    "en": dict(
        label="Press release", crumb="Release of {}", by="Science X Inc.", sep=" · ",
        dist="Distributed", posted="Posted on this site", updated="Last updated",
        cite_h="Citing the figures in this release",
        cite_p="You may use the figures and charts in this release without asking permission, as long as you credit the source. Please credit it as follows.",
        cite_fmt="Source: Science X Inc., \"{title}\" ({date}), {url}",
        cite_more=("See the Citation & Press Guide (how to cite, charts, embed code) →", "/en/press"),
        file_h="Source data for the figures", file_label={"xlsx": "Source figures and charts", "pdf": "Printable document"}, file_size=" ({kind}, {size})",
        data_h="Related page and data", data_page="Related page: ", csv=" (CSV)",
        outlet_h="Distribution", outlet_p="This release was distributed on {date} through {outlet}.", outlet_a="See it on {outlet} ↗",
        mk_h="Chikudensho Market",
        mk_text="The projects themselves are listed at Chikudensho Market, without registration (prices and documents after free registration).",
        mk_btn="Browse projects at Chikudensho Market",
        ct_h="Media contact", ct_more=("See the media contact →", "/en/newsroom#contact"),
        back=("← All press releases", "/en/newsroom#releases"), fig_from="See the page this chart comes from →",
        org="Science X Inc.", brand="ScienceX", pipe=" | ",
        other_lang="日本語版 →",
    ),
}

FILE_KIND = {"xlsx": "Excel", "pdf": "PDF"}
PAGE_CSS = """.pr-hero{padding:56px 0 30px;background:linear-gradient(160deg,var(--white) 0%,var(--off-white) 60%,#EEEEEC 100%)}
.pr-hero h1{font-size:clamp(1.3rem,3vw,1.9rem);font-weight:700;color:var(--navy);line-height:1.55;margin-bottom:14px;max-width:860px}
.pr-meta{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px;font-size:.86rem;color:var(--text-2)}
.pr-sub{margin-top:16px;font-size:1rem;font-weight:500;color:var(--navy-light);max-width:820px;line-height:1.85}
.pr-body{max-width:820px;padding-top:34px;padding-bottom:10px}
.pr-body p{font-size:.98rem;line-height:2;margin:0 0 1.05em;overflow-wrap:anywhere}
.pr-body h2{font-size:1.12rem;font-weight:700;color:var(--navy);margin:2em 0 .8em;padding-left:12px;border-left:4px solid var(--gold);line-height:1.6}
.pr-body a{color:var(--navy);text-decoration:none;border-bottom:1px solid var(--gold)}
.pr-fig{margin:1.4em 0 1.6em}.pr-fig img{display:block;max-width:100%;height:auto;border:1px solid var(--border);border-radius:8px}
.pr-fig figcaption{font-size:.84rem;color:var(--text-2);margin-top:8px;line-height:1.75}
.pr-cite{max-width:820px;background:var(--off-white);border:1px solid var(--border);border-radius:8px;padding:14px 18px;font-size:.9rem;line-height:1.85;overflow-wrap:anywhere;user-select:all}
.pr-back{font-size:.9rem;margin-top:26px}.pr-back a{color:var(--navy);text-decoration:none;border-bottom:1px solid var(--gold)}
@media(max-width:640px){.pr-hero{padding:44px 0 26px}}
"""


def slug_of(r: dict) -> str:
    """頁の住所の末尾。配信の日・配信先・配信先の番号から決まり、後から変わらない（例 2026-12-04-prtimes-23・2026-11-24-valuepress-385013）。"""
    num = r["url"].rstrip("/").split("/")[-1].replace(".html", "").split(".")[0]
    return f"{r['date']}-{r['outlet']}-{int(num)}"


def page_path(r: dict) -> str:
    return ("/en" if r.get("lang") == "en" else "") + "/newsroom/" + slug_of(r)


def page_file_rel(r: dict) -> str:
    return page_path(r).lstrip("/") + ".html"


def describe(body: dict, limit: int = 120) -> str:
    """頁の説明（前書き、無ければ最初の段）を、文の切れ目で limit 字の内に。"""
    src = body.get("subtitle") or next((block_text(b) for b in body.get("blocks", []) if b["t"] == "p"), "") or body.get("title", "")
    src = _clean(src).strip()
    if len(src) <= limit:
        return src
    cut = src[:limit]
    for stop in ("。", ". "):
        i = cut.rfind(stop)
        if i >= limit // 2:
            return cut[: i + 1].strip()
    return cut[: limit - 1].rstrip() + "…"


def market_entry(r: dict, body: dict, lg: str) -> str:
    """話題に合う蓄電所マーケットの入口（?src=newsroom つき）。本で決めた入口 → 本文が指す入口（トップでない最初の物）→ 関係する頁 → トップ。"""
    cand = []
    if body.get("market"):
        cand.append(body["market"])
    for b in body.get("blocks", []):
        for x in b.get("runs", []):
            if not isinstance(x, str) and x["href"].startswith(MARKET + "/"):
                cand.append(x["href"])
    if r.get("page", "").startswith(MARKET):
        cand.append(r["page"])
    top = MARKET + ("/en" if lg == "en" else "/")
    pick = ""
    for c in map(live_href, cand):
        u = urllib.parse.urlsplit(c)
        # ボタンの字は「蓄電所マーケットで案件を見る」なので、案件の一覧でない頁（使い方・買主のリクエスト・登録・売る方の入口）は選ばない
        if u.path.rstrip("/") not in ("", "/en") and "/catalog/" in u.path:
            pick = c
            break
    u = urllib.parse.urlsplit(pick or top)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(u.query, keep_blank_values=True) if k != "src" and not k.lower().startswith("utm_")]
    q.append(("src", MARKET_SRC))
    return urllib.parse.urlunsplit(("https", MARKET_HOST, u.path or "/", urllib.parse.urlencode(q), ""))


def _runs_html(runs: list) -> str:
    e = lambda s: html.escape(s, quote=True)  # noqa: E731
    out = []
    for x in runs:
        if isinstance(x, str):
            out.append(e(x))
        else:
            href = live_href(x["href"])
            ext = "" if href.startswith("/") else ' rel="noopener"'
            out.append(f'<a href="{e(href)}"{ext}>{e(x["text"])}</a>')
    return "".join(out)


def body_html(body: dict, image: dict | None, fig_from: str) -> str:
    """本文の段。図は、自社の頁の図（image）を決めた本だけ、最初の図の所に出す（配信先の画像は使わない）。"""
    e = lambda s: html.escape(s, quote=True)  # noqa: E731
    out, used = [], False
    for b in body.get("blocks", []):
        if b["t"] == "h":
            out.append(f"<h2>{_runs_html(b['runs'])}</h2>")
        elif b["t"] == "p":
            out.append(f"<p>{_runs_html(b['runs'])}</p>")
        elif b["t"] == "fig" and image and not used:
            used = True
            cap = b.get("caption") or image.get("alt", "")
            more = f' <a href="{e(image["page"])}">{e(fig_from)}</a>' if image.get("page") else ""
            out.append(f'<figure class="pr-fig"><img src="{e(image["src"])}" width="{image["w"]}" height="{image["h"]}" alt="{e(cap)}" loading="lazy">'
                       f"<figcaption>{e(cap)}{more}</figcaption></figure>")
    return "\n".join(out)


def eprx_line(r: dict, lg: str) -> str:
    """取引所（EPRX）の取引の数を使う発表（scripts/data/eprx_credit.json の newsroom）と、取引会員の一覧を数えた発表（同 newsroom_members）だけ、本文の下に決まった出典の字を1行。本文の字は配信のまま。"""
    if r["id"] in EPRX_MEMBER_IDS:
        lead, name = ("この発表の取引会員の数: " if lg == "ja" else "Trading member counts in this release: "), "取引会員一覧"
        return '\n<p class="md-note" style="max-width:820px;margin-top:18px">' + html.escape(lead + eprx_credit.credit(lg, name), quote=True) + "</p>"
    if r["id"] not in EPRX_IDS:
        return ""
    lead = "この発表の需給調整市場の数字: " if lg == "ja" else "Balancing market figures in this release: "
    return '\n<p class="md-note" style="max-width:820px;margin-top:18px">' + html.escape(lead + eprx_credit.credit(lg), quote=True) + "</p>"


TITLE_MAX = 70                               # 検索の題（<title>）の字数の目安。これを超える時だけ、後ろの社名を落とす（Bing の Site Scan・2026-12-26）


def search_title(title: str, pipe: str, brand: str) -> str:
    """<title> の字。「題＋社名」が TITLE_MAX を超える時は題だけ（題そのものは切らない。h1・og:title・headline は配信の題のまま）。"""
    full = f"{title}{pipe}{brand}"
    return full if len(full) <= TITLE_MAX else title


def render_page(r: dict, body: dict, c: dict) -> str:
    """プレスリリース1本の頁。c は build_newsroom.py が渡す部品:
    L（一覧の頁の言葉）・css・ga・font・footer・org_id・site_id・outlet_name・date(ymd, lg)・related(href, title, csvs)・image・alt_path・
    files（計算の元のファイル [(住所, 種類, 字, 大きさ)]。無い本は段そのものを出さない）。"""
    lg = "en" if r.get("lang") == "en" else "ja"
    g, li = PG[lg], c["L"]
    e = lambda s: html.escape(s, quote=True)  # noqa: E731
    path = page_path(r)
    url = BASE + path
    list_path = "/en/newsroom" if lg == "en" else "/newsroom"
    title = r["title"]
    # 検索の題と説明を別に決めた本（英語の頁なのに配信の題が日本語から始まる物）。頁の h1 と NewsArticle の headline は配信の題のまま。
    desc = r.get("head_desc") or describe(body)
    head_title = r.get("head_title") or search_title(title, g["pipe"], g["brand"])
    og_title = r.get("head_title") or title
    date = c["date"](r["date"], lg)
    published = body.get("published") or f"{r['date']}T00:00:00{JST}"
    posted = body.get("posted") or r["date"]
    modified = body.get("modified") or ""
    modified_dt = f"{modified}T00:00:00{JST}" if modified and modified > published[:10] else published
    image = c.get("image")
    org = {"@type": "Organization", "@id": c["org_id"], "name": g["org"], "url": BASE + "/",
           "logo": {"@type": "ImageObject", "url": BASE + "/img/logo-navy.png"}}
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "@id": url + "#article",
          "mainEntityOfPage": {"@type": "WebPage", "@id": url},
          "headline": title, "description": desc, "inLanguage": lg,
          "datePublished": published, "dateModified": modified_dt,
          "author": {"@type": "Organization", "@id": c["org_id"], "name": g["org"], "url": BASE + "/"},
          "publisher": org,
          "isPartOf": {"@type": "CollectionPage", "@id": BASE + list_path + "#webpage"}}
    if image:
        ld["image"] = [BASE + image["src"]]
    ld_bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": li["home"][0], "item": BASE + ("/" if li["home"][1] == "/" else li["home"][1])},
        {"@type": "ListItem", "position": 2, "name": li["h1"], "item": BASE + list_path},
        {"@type": "ListItem", "position": 3, "name": title, "item": url}]}
    jsonld = lambda o: '<script type="application/ld+json">\n' + json.dumps(o, ensure_ascii=False, indent=1) + "\n</script>"  # noqa: E731

    alt = c.get("alt_path") or ""
    alts = f'<link rel="alternate" hreflang="{lg}" href="{url}">'
    if alt:
        alts += f'\n<link rel="alternate" hreflang="{"ja" if lg == "en" else "en"}" href="{BASE}{alt}">'
        alts = xdefault.head(alts)
    alt_line = f'<p class="pr-back"><a href="{alt}">{e(g["other_lang"])}</a></p>\n' if alt else ""
    word = {"prev": "Previous: ", "next": "Next: "} if lg == "en" else {"prev": "前の発表: ", "next": "次の発表: "}
    near = "".join(f'<p class="pr-back">{word[k]}<a href="{e(h)}">{e(t)}</a></p>\n' for k, h, t in c.get("around") or [])
    og_img = BASE + (image["src"] if image else li["og_img"])
    crumb = (f'<nav data-scix-breadcrumb aria-label="breadcrumb" style="max-width:1100px;margin:0 auto;padding:14px 24px 0;'
             f"font-family:'Noto Sans JP',sans-serif;font-size:12.5px;line-height:1.6;color:#8C8C8C\">"
             f'<a href="{li["home"][1]}" style="color:#555555;text-decoration:none">{e(li["home"][0])}</a>'
             f'<span style="color:#C49A3C;margin:0 7px">›</span>'
             f'<a href="{list_path}" style="color:#555555;text-decoration:none">{e(li["h1"])}</a>'
             f'<span style="color:#C49A3C;margin:0 7px">›</span><span style="color:#8C8C8C">{e(g["crumb"].format(date))}</span></nav>')
    oname = c["outlet_name"]
    sub = f'  <p class="pr-sub">{e(body["subtitle"])}</p>\n' if body.get("subtitle") else ""
    posted_line = (f'<span>{e(g["posted"])}: <time datetime="{posted}">{e(c["date"](posted, lg))}</time></span>' if posted != r["date"] else "")
    upd_line = (f'<span>{e(g["updated"])}: <time datetime="{modified}">{e(c["date"](modified, lg))}</time></span>'
                if modified and modified > posted else "")
    rel_href, rel_title, csvs = c["related"]
    rel_ext = "" if rel_href.startswith("/") else ' rel="noopener"'
    data_rows = f'<li>{e(g["data_page"])}<a href="{e(rel_href)}"{rel_ext}>{e(rel_title)}</a></li>\n' + "".join(
        f'<li><a href="{e(p)}" download>{e(t)}{e(g["csv"])}</a></li>\n' for p, t in csvs)
    files = "".join(f'<li><a href="{e(p)}" download>{e(t)}</a>{e(g["file_size"].format(kind=FILE_KIND[k], size=size))}</li>\n' for p, k, t, size in c.get("files") or [])
    file_html = f'<h3 class="md-s" id="files">{e(g["file_h"])}</h3>\n<ul class="nr-dl">\n{files}</ul>\n' if files else ""
    cite = g["cite_fmt"].format(title=title, date=date, url=url)
    mk = market_entry(r, body, lg)
    return f"""<!DOCTYPE html>
<html lang="{lg}">
<head>
<link rel="icon" type="image/svg+xml" href="/img/favicon.svg">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
{c['ga']}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<!-- scripts/build_newsroom.py が scripts/data/newsroom/ の releases.json と body/{r['id']}.json から作る頁（手で直さない） -->
<title>{e(head_title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
{alts}
<meta property="og:type" content="article">
<meta property="og:title" content="{e(og_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="{li['og_locale']}">
<meta property="og:site_name" content="ScienceX">
<meta property="og:image" content="{og_img}">
<meta property="article:published_time" content="{published}">
<meta property="article:modified_time" content="{modified_dt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(og_title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{og_img}">
<link rel="alternate" type="application/rss+xml" title="ScienceX" href="/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="style" href="{c['font']}" onload="this.onload=null;this.rel='stylesheet'">
<noscript><link rel="stylesheet" href="{c['font']}"></noscript>
<style>
{c['css']}{PAGE_CSS}</style>
{jsonld(ld)}
{jsonld(ld_bc)}
<link rel="stylesheet" href="/theme.css">
</head>
<body>
<script src="/header.js"></script>
{crumb}
<article>
<header class="pr-hero"><div class="container">
  <div class="section-label">{e(g['label'])}</div>
  <h1>{e(title)}</h1>
  <div class="pr-meta"><time datetime="{published}">{e(date)}</time><span>{e(g['by'])}</span>{posted_line}{upd_line}</div>
{sub}</div></header>
<div class="container" id="body"><div class="pr-body">
{body_html(body, image, g['fig_from'])}{eprx_line(r, lg)}
</div></div>
</article>
<section class="md" id="cite"><div class="container md-body">
<h2 class="md-h">{e(g['cite_h'])}</h2>
<p class="md-lead">{e(g['cite_p'])}</p>
<p class="pr-cite">{e(cite)}</p>
<p class="md-more"><a href="{g['cite_more'][1]}">{e(g['cite_more'][0])}</a></p>
{file_html}<h3 class="md-s">{e(g['data_h'])}</h3>
<ul class="nr-dl">
{data_rows}</ul>
</div></section>
<section class="md" id="outlet"><div class="container md-body">
<h2 class="md-h">{e(g['outlet_h'])}</h2>
<p class="md-lead">{e(g['outlet_p'].format(date=date, outlet=oname))} <a href="{e(r['url'])}" rel="noopener">{e(g['outlet_a'].format(outlet=oname))}</a></p>
</div></section>
<section class="md" id="market"><div class="container md-body">
<h2 class="md-h">{e(g['mk_h'])}</h2>
<div class="rs-mk"><p>{e(g['mk_text'])}</p><a class="rs-btn" href="{e(mk)}" data-cta="body" data-cta-target="market">{e(g['mk_btn'])}</a></div>
</div></section>
<section class="md" id="contact"><div class="container md-body">
<h2 class="md-h">{e(g['ct_h'])}</h2>
<div class="nr-ct">
<p>{e(li['ct_who'])}<br>{li['ct_line']}</p>
<p class="md-more"><a href="{g['ct_more'][1]}">{e(g['ct_more'][0])}</a></p>
</div>
{alt_line}{near}<p class="pr-back"><a href="{g['back'][1]}">{e(g['back'][0])}</a></p>
</div></section>
{c['footer']}
</body>
</html>
"""
