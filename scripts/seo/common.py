#!/usr/bin/env python3
"""scix.co.jp の検索・行動データ収集と週次自動更新の共通部品（標準ライブラリのみ）。

台帳（データの置き場）は Drive `9_システム/scix-web解析/`。公開リポジトリには数字を置かない。
  gsc/YYYY-MM-DD.json     Search Console の日次（検索語×ページ・ページ・端末・国）
  ga4/YYYY-MM-DD.json     GA4 の日次（着地・ページ・内部遷移・イベント・チャネル）
  health/YYYY-MM-DD.json  本番HTMLの健診（status・title・description・canonical・内部リンク）
  ledger/changes.jsonl    自動更新と手動PRの変更台帳（効果測定の対象）
  ledger/measurements.jsonl 変更の2週後・4週後の前後比較
  weekly/YYYY-MM-DD/      週次のブリーフ・変更マニフェスト・結果

Google の認証は社内の管理画面と同じ `~/.config/scix-cockpit/` のトークンを使う。
  sc_token.json   Search Console（webmasters.readonly）
  ga4_token.json  GA4 Data API（analytics.readonly）— 無ければ `python3 scripts/seo/ga4_auth.py` で1回だけ取得
"""
from __future__ import annotations  # launchd の python3 は 3.9＝`X | None` の注釈を実行時に評価させない
import datetime
import html
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HOME = pathlib.Path.home()
REPO = pathlib.Path(os.environ.get("SCIX_WEB_REPO", HOME / "projects" / "scix-web"))
LEDGER = pathlib.Path(os.environ.get("SCIX_WEB_LEDGER", HOME / "マイドライブ" / "9_システム" / "scix-web解析"))
CFG = HOME / ".config" / "scix-cockpit"
SC_TOKEN = CFG / "sc_token.json"
GA4_TOKEN = CFG / "ga4_token.json"
GSC_SITE = "sc-domain:scix.co.jp"
GA4_PROPERTY = "532483329"
HOST = "www.scix.co.jp"
BASE = f"https://{HOST}"
def _tg_target() -> str:
    """宛先はリポジトリの外から取る（公開リポジトリに個人の宛先を書かない）。"""
    v = os.environ.get("SCIX_TG_TARGET")
    if v:
        return v.strip()
    try:
        with open(os.path.expanduser("~/.config/scix-web/tg_target"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


TG_TARGET = _tg_target()
UA = "scix-web-metrics/1.0 (+https://www.scix.co.jp/company)"

# 収益ページ（問い合わせに直結する着地・遷移先）。優先は 案件の買い手・売り手 ＞ 投資家。
# 土地だけの買取・賃借はしない（2026-10-18）ので /land は無い（/sourcing へ 301）。
COMMERCIAL = ["/projects", "/transfer", "/sourcing", "/investors", "/fund",
              "/contact", "/en/contact", "/zh-contact"]

# GA4 の機械らしい群（2026-11-22・指示4／指示5）。本体の数から引かず、別枠に数える（collect_daily.py の mix・build_brief.py の 13 節）。
# 根拠は 2026-11-22 の実測: 日本以外の Direct・Unassigned はエンゲージ率 5%（中国 Direct は画面 1280x1200 が 87%・米国 Direct は 800x600 と
# Council Bluffs）、着地 (not set) はエンゲージ 6%。日本の Direct（本人が URL を開いて問い合わせる群）は機械に数えない。
BOT_SCREENS = {"1280x1200", "800x600"}
BOT_CHANNELS = {"Direct", "Unassigned"}
# AI 経由の参照元（GA4 の既定チャネル AI Assistant に入らない openai・copilot.com なども拾う）。RE2 の部分一致・大文字小文字を問わない
AI_SOURCE_RX = (r"chatgpt|openai|perplexity|gemini|copilot|claude\.ai|anthropic|deepseek|kimi|moonshot|doubao|"
                r"yuanbao|tongyi|qianwen|grok|you\.com|phind|mistral|meta\.ai")


def bot_reason(country, channel, screen, landing):
    """GA4 の1行（国・既定のチャネル・画面・着地）が機械らしければ理由を、そうでなければ None を返す。重なりは先の理由に数える。"""
    if (landing or "(not set)") in ("(not set)", ""):
        return "着地なし"
    if screen in BOT_SCREENS:
        return f"画面 {screen}"
    if country != "Japan" and channel in BOT_CHANNELS:
        return f"日本以外の {channel}"
    return None


def log(msg: str) -> None:
    print(time.strftime("%F %T"), msg, flush=True)


def today() -> datetime.date:
    return datetime.date.today()


def d(s: str) -> datetime.date:
    return datetime.date.fromisoformat(s)


def safe_d(s):
    """d() と同じ。ただし暦に無い日付（"2026-09-31"）・空・文字列でないものは None（落とさない）。"""
    try:
        return datetime.date.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def daterange(start: datetime.date, end: datetime.date):
    cur = start
    while cur <= end:
        yield cur
        cur += datetime.timedelta(days=1)


def jload(path: pathlib.Path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as e:
        log(f"壊れたJSON {path}: {e}")
        return default


def jdump(path: pathlib.Path, obj) -> None:
    """途中で落ちても半端なファイルを残さない（tmp→rename）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=None, separators=(",", ":"))
    os.replace(tmp, path)


def append_jsonl(path: pathlib.Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def read_jsonl(path: pathlib.Path):
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    except FileNotFoundError:
        pass
    return out


def write_jsonl(path: pathlib.Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


# ---------------------------------------------------------------- Google API

class Google:
    """refresh_token でアクセストークンを更新して JSON API を叩く。googleapiclient に依存しない
    （launchd から動く python3 にはライブラリが入っていない。2026-09-19 実測）。"""

    def __init__(self, token_path: pathlib.Path):
        self.path = token_path
        self.t = jload(token_path)
        if not self.t:
            raise FileNotFoundError(f"トークンが無い: {token_path}")
        self.access = None
        self.exp = 0.0

    def token(self) -> str:
        if self.access and time.time() < self.exp - 60:
            return self.access
        t = self.t
        data = urllib.parse.urlencode({
            "client_id": t["client_id"], "client_secret": t["client_secret"],
            "refresh_token": t["refresh_token"], "grant_type": "refresh_token",
        }).encode()
        req = urllib.request.Request(t.get("token_uri", "https://oauth2.googleapis.com/token"), data=data)
        with urllib.request.urlopen(req, timeout=30) as res:
            j = json.load(res)
        self.access = j["access_token"]
        self.exp = time.time() + int(j.get("expires_in", 3600))
        return self.access

    def call(self, url: str, body=None, retries: int = 4):
        payload = json.dumps(body).encode() if body is not None else None
        last = None
        for attempt in range(retries):
            req = urllib.request.Request(url, data=payload, headers={
                "Authorization": "Bearer " + self.token(),
                "Content-Type": "application/json",
                "User-Agent": UA,
            })
            try:
                with urllib.request.urlopen(req, timeout=120) as res:
                    return json.load(res)
            except urllib.error.HTTPError as e:
                text = e.read().decode("utf-8", "replace")[:300]
                last = f"HTTP {e.code}: {text}"
                if e.code in (429, 500, 502, 503, 504):
                    time.sleep(2 ** attempt * 3)
                    continue
                raise RuntimeError(last) from None
            except (urllib.error.URLError, TimeoutError) as e:
                last = str(e)
                time.sleep(2 ** attempt * 3)
        raise RuntimeError(f"Google API が応答しない: {last}")


def gsc_query(g: Google, start, end, dims, row_limit=25000, dim_filters=None, data_state=None):
    """searchAnalytics.query。25,000行を超えたら startRow で続きを取る。"""
    site = urllib.parse.quote(GSC_SITE, safe="")
    url = f"https://searchconsole.googleapis.com/webmasters/v3/sites/{site}/searchAnalytics/query"
    rows, start_row = [], 0
    while True:
        body = {"startDate": str(start), "endDate": str(end), "dimensions": dims,
                "rowLimit": row_limit, "startRow": start_row}
        if dim_filters:
            body["dimensionFilterGroups"] = [{"filters": dim_filters}]
        if data_state:
            body["dataState"] = data_state
        r = g.call(url, body)
        got = r.get("rows", [])
        rows.extend(got)
        if len(got) < row_limit:
            break
        start_row += row_limit
    return rows


def ga4_report(g: Google, start, end, dims, mets, dim_filter=None, limit=100000, order_by=None):
    """GA4 Data API runReport。dims/mets は API 名。行は {dim名: 値, met名: 数値} の dict で返す。"""
    url = f"https://analyticsdata.googleapis.com/v1beta/properties/{GA4_PROPERTY}:runReport"
    out, offset = [], 0
    while True:
        body = {
            "dateRanges": [{"startDate": str(start), "endDate": str(end)}],
            "dimensions": [{"name": x} for x in dims],
            "metrics": [{"name": x} for x in mets],
            "limit": limit, "offset": offset,
            "keepEmptyRows": False,
        }
        if dim_filter:
            body["dimensionFilter"] = dim_filter
        if order_by:
            body["orderBys"] = order_by
        r = g.call(url, body)
        dh = [x["name"] for x in r.get("dimensionHeaders", [])]
        mh = [x["name"] for x in r.get("metricHeaders", [])]
        for row in r.get("rows", []):
            rec = {}
            for k, v in zip(dh, row.get("dimensionValues", [])):
                rec[k] = v.get("value")
            for k, v in zip(mh, row.get("metricValues", [])):
                val = v.get("value")
                try:
                    rec[k] = float(val) if "." in str(val) else int(val)
                except (TypeError, ValueError):
                    rec[k] = val
            out.append(rec)
        total = int(r.get("rowCount", 0))
        offset += limit
        if offset >= total or not r.get("rows"):
            break
    return out


# ---------------------------------------------------------------- 通知

def tg_send(msg: str) -> bool:
    """通知（代表宛）。rc を必ず見る。--target/--message が正しいフラグ（--to/--text は無い）。"""
    if not TG_TARGET:
        log("Telegram 宛先が未設定（SCIX_TG_TARGET）。送らずに続ける: %s" % msg[:80])
        return False
    try:
        r = subprocess.run(["openclaw", "message", "send", "--channel", "telegram",
                            "--target", TG_TARGET, "--message", msg],
                           capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            log("Telegram 送信失敗 rc=%d %s" % (r.returncode, (r.stderr or r.stdout)[:200]))
            return False
        return True
    except Exception as e:  # noqa: BLE001
        log("Telegram 送信失敗: %s" % e)
        return False


# ---------------------------------------------------------------- URL/ファイル

def url_to_file(url: str) -> pathlib.Path | None:
    path = url[len(BASE):] if url.startswith(BASE) else url
    path = path.split("?")[0].split("#")[0] or "/"
    if path == "/":
        return REPO / "index.html"
    if path == "/en":
        return REPO / "en" / "index.html"
    cand = REPO / (path.lstrip("/") + ".html")
    return cand if cand.exists() else None


def file_to_url(rel: str) -> str | None:
    if not rel.endswith(".html") or rel == "404.html" or rel.startswith(("embed/", "en/embed/")):   # 他のサイトに貼る図の頁（noindex）
        return None
    slug = rel[:-5]
    if slug == "index":
        return BASE + "/"
    if slug == "en/index":
        return BASE + "/en"
    if slug.endswith("/index"):   # research/data/index.html → /research/data（ディレクトリの頁）
        return f"{BASE}/{slug[:-6]}"
    return f"{BASE}/{slug}"


def path_of(url: str) -> str:
    """https://www.scix.co.jp/foo?x → /foo"""
    p = url[len(BASE):] if url.startswith(BASE) else url
    p = p.split("?")[0].split("#")[0]
    return p or "/"


# ---------------------------------------------------------------- 頁だけの中身（14 日の凍結の数え方・O16-37）

# 全頁にほぼ同じ形で入る区画（<!-- 名:begin --> … <!-- 名:end -->）。生成器が言葉・型ごとに同じ中身を配る＝その頁だけの中身ではない。
# 2026-12-16 に 501 頁の実物で数えた（区画の数に対して中身の種類が少ない物だけ）: scix-ft-dest（下の帯の行き先・474 頁で 4 通り）・
# scix-entrances（末尾の入口の札・322 頁で 27 通り）・scix-cluster（このテーマの全体像の 1 行・293 頁で 25 通り）・
# scix-mid-cta（途中の導線・195 頁で 6 通り）・scix-g:cta-mid／cta-end（ハブの導線・2 通り）・scix-g:crumb（ハブのパンくず）。
# 頁ごとに中身が違う区画（要点 scix-summary・よくある質問 scix-faq・追記 scix-update・
# あわせて読む scix-related-block・連載の札 scix-series-foot など）は、生成器が書いても読み手が読むその頁の文なので数える。
# 迷う区画は足さない（凍結する側に倒す）。
SHARED_REGIONS = ("scix-ft-dest", "scix-entrances", "scix-cluster", "scix-mid-cta", "scix-g:cta-mid", "scix-g:cta-end",
                  "scix-g:crumb", "scix-entry-top", "scix-entry-end",
                  "scix-eprx-terms")   # scix-eprx-terms＝取引所の免責事項の全文（scripts/eprx_credit.py・出典の字がある頁の全部に同じ字）
# 2026-12-17 に読み物の全部（日英中）から一度に外した宣伝の箱（中島「ナレッジの価値をなくしてまで広告しない」）。外した回を「頁を変えた」と数えない:
# 題のすぐ下の1行（scix-entry-top）と終わりの1行（scix-entry-end・よくある質問の後ろへ移した。どちらも上の SHARED_REGIONS）・1つ目の節の後の立場別の箱（用語集への行だけ残した）・柱の頁の冒頭の箱・英語のコラムの途中のマーケットへの行
_AD_BOX_RE = re.compile(r"<aside\b[^>]*\b(?:data-scix-guide|data-scix-guide-cta=\"top\")(?=[\s>])[^>]*>.*?</aside\s*>"
                        r"|<a\b[^>]*href=\"https://dealroom\.scix\.co\.jp/en\"[^>]*>Japan Grid-Scale BESS Projects for Sale[^<]*</a>", re.S | re.I)
_SHARED_REGION_RE = re.compile(r"<!--\s*(%s):begin\s*-->.*?<!--\s*\1:end\s*-->" % "|".join(re.escape(x) for x in SHARED_REGIONS), re.S)
# 同期・焼き直しが書く区画: <!--S:…-->（scripts/inject_stats.py・ナレッジの件数と新着）と <!--R:…-->（scripts/build_reports.py の最新号）
_GENERATED_RE = re.compile(r"<!--([A-Z]):([a-z]+)-->.*?<!--/\1:\2-->", re.S)
# 番号のリンクに機械が付けた、行き先の頁の題（scripts/add_link_names.py・2026-12-27）。行き先の題が変わると全部の頁で一度に変わる＝その頁の中身の変更に数えない
_LINK_NAME_RE = re.compile(r"<span class=\"c57t\">[^<]*</span>")
_SITE_FOOTER_RE = re.compile(r"<footer\b[^>]*\bclass=\"scix-footer\"[^>]*>.*?</footer\s*>", re.S | re.I)   # 下の帯（全頁共通）
_CRUMB_RE = re.compile(r"<nav\b[^>]*\bdata-scix-breadcrumb\b[^>]*>.*?</nav\s*>", re.S | re.I)          # パンくず（題とまとまりから作る）
_UNSEEN_RE = re.compile(r"<(script|style|noscript|template)\b.*?</\1\s*>", re.S | re.I)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
_TITLE_RE = re.compile(r"<title\b[^>]*>(.*?)</title\s*>", re.S | re.I)
_HEAD_TAG_RE = re.compile(r"<(meta|link)\b([^>]*)>", re.I)
_ATTR_RE = re.compile(r"([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)")
_ANY_TAG_RE = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b([^>]*)>")
_SRC_TAGS = {"img", "source", "iframe", "video", "audio", "object", "embed"}
# 書いた人の「この頁を更新した」の印（JSON-LD の dateModified・meta の article:modified_time）。下の帯や計測タグの一括のコミットは
# 上げず、中身を直したコミットは上げている（2026-12-16 に直近 90 日の 40 頁以上のコミットで確かめた）＝上げた版は変えた側に数える。
_MODIFIED_RE = re.compile(r"\"dateModified\"\s*:\s*\"([^\"]*)\"|article:modified_time\"\s+content=\"([^\"]*)\"")


def _attrs(s: str) -> dict:
    return {k.lower(): html.unescape(v.strip("\"'")) for k, v in _ATTR_RE.findall(s or "")}


def _squash(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def head_texts(text: str) -> tuple:
    """(題, 説明, robots)。<head> だけを見る（本文の SVG にも <title> がある）。空白をそろえ、実体参照は戻す。無ければ空。"""
    b = text.find("<body")
    head = text[:b] if b >= 0 else text
    m = _TITLE_RE.search(head)
    metas = {}
    for tag, rest in _HEAD_TAG_RE.findall(head):
        if tag.lower() == "meta":
            a = _attrs(rest)
            metas.setdefault((a.get("name") or "").lower(), _squash(a.get("content", "")))
    return (_squash(html.unescape(m.group(1))) if m else "", metas.get("description", ""), metas.get("robots", "").lower())


def page_own_content(text: str) -> str:
    """読み手と検索エンジンが見る、その頁だけの中身（O16-37 で「変えた」と数える物）。2 つの版でこれが同じなら、その差は共通の部品だけ。

    数える: <head> の title・meta の description／robots／googlebot・canonical と、<body> の見える文字（h1〜h6 は見出しの印つき。
    インラインの SVG の文字も）・リンクの行き先（a の href）・画像と埋め込みの src・alt／title／aria-label。
    除く: 下の帯（footer.scix-footer）・パンくず（nav[data-scix-breadcrumb]）・全頁共通の区画（SHARED_REGIONS）・同期と焼き直しの区画
    （<!--S:…-->・<!--R:…-->）・<script>・<style>・<noscript>・<template>・コメント・タグの形（class・style・幅と高さ）・空白の量。
    上の帯・ナビ・更新メールの登録は header.js が実行時に描く＝HTML に無いので、ここには出てこない。
    JSON-LD と <head> のほかの行（hreflang・og など）は数えない。ただし JSON-LD の dateModified（と meta の article:modified_time）は
    数える＝書いた人が「この頁を更新した」と上げた版は、本文が同じでも変えた側（_MODIFIED_RE の注）。"""
    b = text.find("<body")
    head, body = (text[:b], text[b:]) if b >= 0 else ("", text)
    out = []
    m = _TITLE_RE.search(head)
    out.append("title " + (_squash(html.unescape(m.group(1))) if m else ""))
    for tag, rest in _HEAD_TAG_RE.findall(head):
        a = _attrs(rest)
        if tag.lower() == "meta" and (a.get("name") or "").lower() in ("description", "robots", "googlebot"):
            out.append(f"meta {a['name'].lower()} " + _squash(a.get("content", "")))
        elif tag.lower() == "link" and (a.get("rel") or "").lower() == "canonical":
            out.append("canonical " + a.get("href", ""))
    out.extend("modified " + (x or y) for x, y in _MODIFIED_RE.findall(text))
    body = _UNSEEN_RE.sub(" ", body)
    body = _GENERATED_RE.sub(" ", body)
    body = _SHARED_REGION_RE.sub(" ", body)
    body = _LINK_NAME_RE.sub("", body)
    body = _AD_BOX_RE.sub(" ", body)
    body = _SITE_FOOTER_RE.sub(" ", body)
    body = _CRUMB_RE.sub(" ", body)
    body = _COMMENT_RE.sub(" ", body)

    def tag(mt):
        if mt.group(1):
            return " "
        name = mt.group(2).lower()
        a = _attrs(mt.group(3)) if mt.group(3).strip() else {}
        t = [f" [{name}] "] if name in ("h1", "h2", "h3", "h4", "h5", "h6") else []
        if name == "a" and a.get("href"):
            t.append(f" [href {a['href']}] ")
        if name in _SRC_TAGS:
            v = a.get("src") or a.get("srcset") or a.get("data")
            if v:
                t.append(f" [{name} {v}] ")
        for k in ("alt", "title", "aria-label"):
            if a.get(k):
                t.append(f" [{k} {a[k]}] ")
        return "".join(t) or " "
    out.append("body " + _squash(html.unescape(_ANY_TAG_RE.sub(tag, body))))
    return "\n".join(out)
