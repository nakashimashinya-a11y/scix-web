#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""報道資料室の1本ごとの頁に置く、計算の元のファイル（Excel と PDF）の部品。scripts/build_newsroom.py が使う（この台本だけを走らせる事はない）。

なぜ（2026-12-24）: 発表の数を引く人が、元の数と図を自分で確かめられるようにする。PR TIMES の資料の欄は Excel を受けないので、置き場は当社の頁にする。
置き場は newsroom/files/<slug>/<英数字の名前>.(xlsx|pdf)。どの頁に出すかは scripts/data/newsroom/body/<id>.json の files が持つ:
  "files": [{"href": "/newsroom/files/2026-12-04-prtimes-23/mihon-202612.xlsx", "kind": "xlsx", "label": "計算の元の数と図"}]

検査 file_problems(path)（1つでも当たれば置かない。add・body・--check・selftest の全部で同じ物を使う）:
  - xlsx と pdf だけ・1本 3MB まで・1つの頁に4つまで
  - 中の字の全部を、本文と同じ「載せない物」の検査（newsroom_pages.body_problems と、倉の外の語の一覧）に通す。
    xlsx: 全部のシートの字と数・式の中の字・数の見せ方（¥ や 円）・コメント・名前の定義・表の列の名前・図の題・リンクの行き先・ファイルの題。
    pdf: 全部の頁の字と、ファイルの題。pdftotext（poppler）で読む。無い所（CI）では「見ていない」と1行出す（NOTES）。
  - xlsx: 隠したシート・マクロ・外への接続・この台本が中身を読めない部品（画像・埋め込み・プリンターの設定 など）が無い
  - どちらも: 手元の道（/Users/・file: など）が無い・作成者 Dr. Shinya Nakashima・会社 Science X Inc.
"allow"（人が確かめた言い回し）は、本文だけの物で、ファイルの中の字には効かない。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import atexit
import html
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
import zlib

import company_name
import newsroom_pages as NP

DIR = "newsroom/files"                       # 置き場（リポジトリの根から）
KINDS = ("xlsx", "pdf")
MAX_BYTES = 3 * 1024 * 1024
MAX_FILES = 4
MAX_UNZIP = 60 * 1024 * 1024                 # 広げた大きさの上限（小さく見せた大きなファイルを読み込まない）
AUTHOR, COMPANY = "Dr. Shinya Nakashima", "Science X Inc."
NAME_RX = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\.(?:xlsx|pdf)")
FILE_KEYS = {"href", "kind", "label"}
NOTES = []                                   # 見られなかった事（build_newsroom.py が画面に出す）

# xlsx の中の部品のうち、読んで検査できる物。ここに無い部品が1つでもあれば置かない（見ていない物を黙って通さない）
PARTS_OK = re.compile(
    r"\[Content_Types\]\.xml|_rels/\.rels|docProps/(?:app|core|custom)\.xml|xl/_rels/workbook\.xml\.rels"
    r"|xl/(?:workbook|styles|sharedStrings|calcChain|metadata)\.xml|xl/theme/theme\d+\.xml"
    r"|xl/(?:worksheets|chartsheets|drawings|charts|threadedComments|persons|tables)/(?:_rels/)?[A-Za-z]+\d*\.xml(?:\.rels)?"
    r"|xl/comments/?[A-Za-z]*\d*\.xml|xl/drawings/(?:_rels/)?vmlDrawing\d+\.vml(?:\.rels)?")
PARTS_NG = [("マクロ", re.compile(r"vbaProject|macrosheets|activeX|ctrlProps", re.I)),
            ("外への接続", re.compile(r"externalLinks|connections\.xml|queryTables|customData|model/", re.I)),
            ("中身を読めない画像", re.compile(r"xl/media/", re.I)),
            ("埋め込みのファイル", re.compile(r"embeddings/", re.I)),
            ("プリンターの設定", re.compile(r"printerSettings", re.I))]
LOCAL_RX = re.compile(r"/Users/|(?<![\w.-])/(?:home|private)/[a-z]|/var/folders/|file:/|(?<![A-Za-z])[A-Za-z]:\\|\\\\[A-Za-z0-9]", re.I)
FORMULA_OUT = re.compile(r"\[\d+\]|\[[^\]]+\.xls[a-z]?\]|\b(?:WEBSERVICE|RTD|DDE|IMPORT(?:XML|DATA|HTML|FEED|RANGE)|CUBE[A-Z]+|IMAGE)\s*\(|\|\s*'", re.I)
PLACE_RX = re.compile(r"緯度|経度|座標|latitude|longitude", re.I)     # 数だけの列に分かれた座標は、本文の形の検査では見えない
ATTRS = {"name", "displayName", "descr", "title", "tooltip", "display", "prompt", "promptTitle", "error", "errorTitle", "author", "location",
         "oddHeader", "alt"}
MUNI_RX = next(rx for name, rx in NP.RULES if name.startswith("市区町村"))
MONEY_IDS = {5, 6, 7, 8, 42, 44}             # 初めから在る「通貨」の見せ方（番号だけで、字は styles.xml に無い）


def _tag(el) -> str:
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""


# ---------------------------------------------------------------- 名前・大きさ・字

def web_name(path: str) -> str:
    """手元のファイルの名前を、住所に使える名前にする（prtimes-mihon-202612.xlsx → mihon-202612.xlsx）。英数字が残らなければ data。"""
    stem, ext = os.path.splitext(os.path.basename(path))
    stem = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")
    stem = re.sub(r"^(?:prtimes|valuepress)-(?=.)", "", stem)
    return (stem or "data") + ext.lower()


def size_text(n: int) -> str:
    return f"{n / 1048576:.1f}MB" if n >= 1048576 else f"{max(1, round(n / 1024))}KB"


def rows(body: dict, root: str) -> list:
    """頁に出す行 [(住所, 種類, 字, 大きさの字)]。"""
    return [(f["href"], f["kind"], f["label"], size_text(os.path.getsize(os.path.join(root, f["href"].lstrip("/"))))) for f in body.get("files") or []]


# ---------------------------------------------------------------- xlsx の中の字

def _formula(f: str) -> str:
    """式の字。場所の指し方（$B$7）の $ だけ外す（値段の $5 と読まれないように）。"…" の中の字はそのまま。"""
    return "".join(p if i % 2 else p.replace("$", "") for i, p in enumerate(re.split(r'("[^"]*")', f)))


def _formats(styles) -> dict:
    """セルの見た目の番号 → 数の見せ方の字のうち、値段に見える物（¥・$・円 が付く物）。"""
    if styles is None:
        return {}
    codes = {int(x.get("numFmtId")): x.get("formatCode", "") for x in styles.iter() if _tag(x) == "numFmt"}
    out = {}
    for xfs in (x for x in styles.iter() if _tag(x) == "cellXfs"):
        for i, xf in enumerate(xfs):
            n = int(xf.get("numFmtId") or 0)
            code = re.sub(r"\[\$([^\]-]*)[^\]]*\]", r"\1", codes.get(n, "¥0" if n in MONEY_IDS else ""))
            code = re.sub(r"[#0?][#0?,.]*", "1", re.sub(r"[\"\\_*]", "", code))
            if re.search(r"[¥￥$＄円]", code):
                out[i] = code
    return out


def _sheet_text(root, shared: list, money: dict) -> list:
    """1枚のシートの字: 行ごとに、セルを空白でつないだ1行（「3200」「万円」が隣のセルに分かれていても見える）。"""
    out = []
    for el in root.iter():
        t = _tag(el)
        if t == "row":
            cells, words = [], []
            for c in (x for x in el if _tag(x) == "c"):
                kids = {_tag(x): x for x in c}
                kind, v = c.get("t", "n"), kids.get("v")
                val = (v.text or "") if v is not None else ""
                if kind == "s" and val.strip().isdigit():
                    val = shared[int(val)] if int(val) < len(shared) else ""
                elif kind == "inlineStr" and "is" in kids:
                    val = "".join(x.text or "" for x in kids["is"].iter() if _tag(x) == "t")
                elif val and int(c.get("s") or 0) in money:
                    val += " " + money[int(c.get("s") or 0)]
                if val:
                    cells.append(val)
                    if kind in ("s", "inlineStr", "str"):
                        words.append(val)
                if "f" in kids and kids["f"].text:
                    out.append(_formula(kids["f"].text))
            out.append(" ".join(cells))
            if len(words) > 1:
                out.append("".join(words) if MUNI_RX.search("".join(words)) else "")   # 「県」と「市」が隣のセルに分かれた物
        elif t in ("oddHeader", "oddFooter", "evenHeader", "evenFooter", "firstHeader", "firstFooter"):
            out.append(re.sub(r'&(?:"[^"]*"|\d+|K[0-9A-F]{6}|[A-Z])', " ", el.text or ""))
        elif t in ("formula", "formula1", "formula2"):
            out.append(_formula(el.text or ""))
        out += [v for k, v in el.attrib.items() if k.rsplit("}", 1)[-1] in ATTRS]
    return out


def xlsx_read(path: str):
    """(中の字, 訳の並び)。開けない物は訳だけ返す。"""
    bad, texts, xml = [], [], {}
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            if sum(i.file_size for i in infos) > MAX_UNZIP:
                return "", ["広げると大きすぎる"]
            for i in infos:
                n = i.filename
                ng = next((w for w, rx in PARTS_NG if rx.search(n)), "")
                if ng:
                    bad.append(f"{ng}がある（{n}）")
                    continue
                if n.endswith("/"):
                    continue
                if not PARTS_OK.fullmatch(n):
                    bad.append(f"検査で読めない部品がある（{n}）")
                    continue
                raw = z.read(i)
                if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
                    return "", [f"XML の形が違う（{n}）"]
                if n.endswith(".vml"):                        # コメントの枠。XML として読めない物があるので字だけ取る
                    texts.append(html.unescape(re.sub(r"<[^>]+>", " ", raw.decode("utf-8", "replace"))))
                    if LOCAL_RX.search(html.unescape(raw.decode("utf-8", "replace"))):
                        bad.append(f"手元の道が入っている（{n}）")
                    continue
                xml[n] = ET.fromstring(raw)
    except (zipfile.BadZipFile, ET.ParseError, RuntimeError, NotImplementedError, OSError, EOFError, zlib.error) as ex:
        return "", [f"Excel として開けない（{type(ex).__name__}）"]
    if "xl/workbook.xml" not in xml or "[Content_Types].xml" not in xml:
        return "", ["Excel として開けない（ブックが無い）"]
    if any("macroEnabled" in (x.get("ContentType") or "") for x in xml["[Content_Types].xml"].iter()):
        bad.append("マクロの入る形（xlsm）")
    for n, root in xml.items():
        if any(LOCAL_RX.search(v) for el in root.iter() for v in [el.text or "", el.tail or ""] + list(el.attrib.values())):
            bad.append(f"手元の道が入っている（{n}）")

    shared = ["".join(t.text or "" for t in si.iter() if _tag(t) == "t") for si in xml["xl/sharedStrings.xml"] if _tag(si) == "si"] if "xl/sharedStrings.xml" in xml else []
    money = _formats(xml.get("xl/styles.xml"))
    for n, root in xml.items():
        if n.endswith(".rels"):
            for x in root:
                if (x.get("TargetMode") or "").lower() != "external":
                    continue
                if not (x.get("Type") or "").endswith("/hyperlink") or not re.match(r"https://|http://|mailto:", x.get("Target") or ""):
                    bad.append(f"外への接続がある（{n}）")
                texts.append(x.get("Target") or "")
        elif n.startswith("xl/worksheets/"):
            texts += _sheet_text(root, shared, money)
        elif n == "xl/workbook.xml":
            for x in root.iter():
                if _tag(x) == "sheet":
                    texts.append(x.get("name", ""))
                    if x.get("state", "visible") != "visible":
                        bad.append(f"隠したシートがある（{x.get('name', '')}）")
                elif _tag(x) == "definedName":
                    texts += [x.get("name", ""), x.get("comment") or "", _formula(x.text or "")]
        elif n in ("xl/styles.xml", "[Content_Types].xml", "xl/calcChain.xml", "xl/metadata.xml") or n.startswith("xl/theme/"):
            continue
        else:                                                  # コメント・図・表・ファイルの題: 段落ごとに1行（字の飾りで切れた字をつなぐ）
            for x in root.iter():
                t = _tag(x)
                if t in ("p", "si", "text"):
                    texts.append("".join(y.text or "" for y in x.iter() if _tag(y) == "t"))
                elif t == "f":
                    texts.append(_formula(x.text or ""))
                elif x.text and x.text.strip() and t != "Application":
                    texts.append(x.text)
                texts += [v for k, v in x.attrib.items() if k.rsplit("}", 1)[-1] in ATTRS]
    if any(FORMULA_OUT.search(x.text or "") for n, r in xml.items() if n.startswith(("xl/worksheets/", "xl/charts/", "xl/workbook")) for x in r.iter()
           if _tag(x) in ("f", "definedName", "formula", "formula1", "formula2")):
        bad.append("外を読みに行く式がある")
    prop = {}
    for n in ("docProps/core.xml", "docProps/app.xml"):
        for x in (xml[n].iter() if n in xml else []):
            prop[_tag(x)] = (x.text or "").strip()
    if prop.get("creator") != AUTHOR or prop.get("lastModifiedBy", AUTHOR) not in ("", AUTHOR):
        bad.append(f"作成者・最後に直した人が {AUTHOR} でない")
    if prop.get("Company") != COMPANY:
        bad.append(f"会社が {COMPANY} でない")
    return "\n".join(t for t in texts if t.strip()), bad


# ---------------------------------------------------------------- pdf の中の字

def _tool(name: str) -> str:
    """poppler の道具の場所（launchd の PATH には Homebrew が無い事がある）。無ければ ""。"""
    return shutil.which(name) or next((p for p in ("/opt/homebrew/bin/" + name, "/usr/local/bin/" + name) if os.access(p, os.X_OK)), "")


TEXT_BYTES = bytes(range(9, 14)) + bytes(range(32, 127))


def _pdf_raw(raw: bytes) -> str:
    """PDF の生の字と、詰めてある所を広げた字（道具の無い所でも、部品の名前と手元の道は見られる）。"""
    parts, left = [re.sub(rb"stream\r?\n.*?endstream", b"stream", raw, flags=re.S)], MAX_UNZIP
    for m in re.finditer(rb"stream\r?\n", raw):
        try:
            d = zlib.decompressobj().decompress(raw[m.end():], min(left, 8 * 1024 * 1024))
        except zlib.error:
            continue
        left -= len(d)
        if d and len(d.translate(None, TEXT_BYTES)) < len(d) * 0.05:     # 字の形のものだけ（書体・絵の中身は、たまたま同じ字の並びになる）
            parts.append(d)
        if left <= 0:
            break
    return b"\n".join(parts).decode("latin-1")


def pdf_read(path: str):
    """(中の字, 訳の並び)。pdftotext・pdfinfo が無い所では、字と作成者を見ていない事を NOTES に書く。"""
    bad = []
    with open(path, "rb") as f:
        raw = f.read()
    if not raw.startswith(b"%PDF-"):
        return "", ["PDF として開けない"]
    s = _pdf_raw(raw)
    for w, rx in (("鍵が掛かっている", r"/Encrypt\b"), ("動く部品（JavaScript など）がある", r"/(?:JavaScript|JS|Launch|XFA|RichMedia)\b"),
                  ("埋め込みのファイルがある", r"/(?:EmbeddedFiles?|Filespec)\b"), ("手元の道が入っている", r"/Users/|file:/|/var/folders/")):
        if re.search(rx, s):
            bad.append(w)
    tools = [_tool("pdftotext"), _tool("pdfinfo")]
    if not all(tools):
        note = f"見ていない: {os.path.basename(path)} の中の字と作成者（この所に pdftotext・pdfinfo が無い）"
        if note not in NOTES:
            NOTES.append(note)
        return "", bad
    got = []
    for cmd in ([tools[0], "-enc", "UTF-8", path, "-"], [tools[1], "-enc", "UTF-8", path]):
        try:
            r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            return "", bad + ["PDF の字を読めない"]
        if r.returncode:
            return "", bad + ["PDF の字を読めない"]
        got.append(r.stdout.decode("utf-8", "replace"))
    text, info = got
    if len(re.sub(r"\s+", "", text)) < 20:
        bad.append("字が取れない PDF（絵だけの頁）＝中を検査できない")
    prop = dict((k.strip(), v.strip()) for k, _c, v in (x.partition(":") for x in info.splitlines()))
    if AUTHOR not in prop.get("Author", "") or COMPANY not in prop.get("Author", "") + prop.get("Creator", ""):
        bad.append(f"作成者が {AUTHOR}, {COMPANY} でない")
    return "\n".join([text] + [prop.get(k, "") for k in ("Title", "Subject", "Keywords", "Author")]), bad


# ---------------------------------------------------------------- 検査

def text_problems(text: str) -> list:
    """ファイルの中の字に、本文と同じ「載せない物」の検査をかける。行の折り返しで切れた字も見るために、行をつないだ字でも見る。"""
    norm = unicodedata.normalize("NFKC", text)
    out, seen = [], set()
    for t in (text, norm, re.sub(r"[ \t]*[\r\n\f]+[ \t]*", "", norm)):
        for why in NP.body_problems({"title": "", "subtitle": "", "blocks": [{"t": "p", "runs": [t]}]}):
            k = why.split(":")[0]
            if k not in seen:
                seen.add(k)
                out.append("載せない物: " + why)
    if not any("倉の外の一覧" in w for w in out):
        flat = re.sub(r"\s+", "", norm).lower()
        if any(re.sub(r"\s+", "", unicodedata.normalize("NFKC", w)).lower() in flat for w in NP.private_words()):
            out.append("載せない物: 倉の外の一覧にある語（語そのものは出さない）")
    if PLACE_RX.search(text):
        out.append("載せない物: 住所・地番・座標（緯度・経度の欄）")
    return out


def file_problems(path: str) -> list:
    """1つのファイルの点検（訳の並び。空なら置いてよい）。"""
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    if ext not in KINDS:
        return [f"置けるのは {'・'.join(KINDS)} だけ"]
    if not os.path.isfile(path):
        return ["ファイルが無い"]
    n = os.path.getsize(path)
    if n > MAX_BYTES:
        return [f"大きすぎる（{size_text(n)}・1本 {MAX_BYTES // 1048576}MB まで）"]
    text, bad = (xlsx_read if ext == "xlsx" else pdf_read)(path)
    return bad + (text_problems(text) if text else [])


def entry_problems(body: dict, slug: str, root: str) -> list:
    """本文1本の files の点検: 形・住所・在るか・中身。files の無い本は空。"""
    if "files" not in body:
        return []
    files = body["files"]
    if not isinstance(files, list) or not files or not all(isinstance(f, dict) for f in files):
        return ["files は1つ以上の並び（無い本には files を書かない）"]
    out = [f"ファイルは1つの頁に{MAX_FILES}つまで（{len(files)}）"] if len(files) > MAX_FILES else []
    hrefs = [f.get("href") for f in files]
    if len(set(map(str, hrefs))) != len(hrefs):
        out.append("files に同じ住所が2つある")
    for f in files:
        href = str(f.get("href") or "")
        head = f"/{DIR}/{slug}/"
        if set(f) != FILE_KEYS or not str(f.get("label") or "").strip():
            out.append(f"files の1つは href・kind・label を持つ: {href[:80]}")
        elif not href.startswith(head) or not NAME_RX.fullmatch(href[len(head):]):
            out.append(f"ファイルの住所は {head}<英数字の名前>.(xlsx|pdf): {href[:80]}")
        elif not href.endswith("." + str(f["kind"])):
            out.append(f"kind が拡張子と違う: {href}")
        else:
            out += [f"{href}: {why}" for why in file_problems(os.path.join(root, href.lstrip("/")))]
            out += [f"{href} の字: {why}" for why in text_problems(f["label"])]
    return out


def strays(hrefs, root: str) -> list:
    """置き場に在るのに、どの頁からも指されていないファイル（リポジトリの根からの道）。"""
    want, out = {h.lstrip("/") for h in hrefs}, []
    for dp, _dirs, names in os.walk(os.path.join(root, DIR)):
        for fn in names:
            rel = os.path.relpath(os.path.join(dp, fn), root).replace(os.sep, "/")
            if fn != ".DS_Store" and rel not in want:
                out.append(rel)
    return sorted(out)


def digest(body: dict, root: str) -> list:
    """いま付いているファイルの [(住所, 中身の印)]（付け直しで中身が変わったかを見る）。"""
    out = []
    for f in body.get("files") or []:
        p = os.path.join(root, f["href"].lstrip("/"))
        if os.path.isfile(p):
            with open(p, "rb") as fh:
                out.append((f["href"], zlib.crc32(fh.read())))
    return out


def _with_company_name(src: str) -> str:
    """社名の前の綴りが入っていたら、直した写し（同じ名前・一時の置き場）の道を返す。直す物が無ければ元の道。元のファイルは変えない。"""
    if not (os.path.isfile(src) and src.lower().endswith((".xlsx", ".pdf")) and os.path.getsize(src) <= MAX_BYTES):
        return src
    with open(src, "rb") as fh:
        body = fh.read()
    try:
        new = company_name.data_of(src, body)
    except Exception:   # 開けないファイルは、このあとの検査が訳を出して落とす
        return src
    if new == body:
        return src
    d = tempfile.mkdtemp(prefix="scix-company-")
    atexit.register(shutil.rmtree, d, True)
    out = os.path.join(d, os.path.basename(src))
    with open(out, "wb") as fh:
        fh.write(new)
    return out


def attach(body: dict, slug: str, paths, root: str, lg: str):
    """手元のファイルを検査して置き場へ写し、body["files"] に足す（同じ名前は置き替える）。(足した住所, [(名前, 訳)])。"""
    done, bad = [], []
    for src in paths:
        src = os.path.expanduser(src)
        name, files = web_name(src), list(body.get("files") or [])
        src = _with_company_name(src)                          # 社名の前の綴りで作ってあった物は、直した写しを検査して置く
        href = f"/{DIR}/{slug}/{name}"
        old = next((f for f in files if f["href"] == href), None)
        why = file_problems(src)
        if not why and href in done:
            why = [f"同じ名前（{name}）が2つある"]
        if not why and not old and len(files) >= MAX_FILES:
            why = [f"1つの頁に{MAX_FILES}つまで"]
        if why:
            bad.append((os.path.basename(src), " ／ ".join(why)))
            continue
        kind = name.rsplit(".", 1)[1]
        if not old:
            same = sum(1 for f in files if f["kind"] == kind)
            label = NP.PG[lg]["file_label"][kind] + (f" {same + 1}" if same else "")
            body["files"] = files + [{"href": href, "kind": kind, "label": label}]
        dst = os.path.join(root, href.lstrip("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not (os.path.exists(dst) and os.path.samefile(src, dst)):
            shutil.copyfile(src, dst)                          # 中身だけ写す（手元の権限・日付は持ち込まない）
        done.append(href)
    return done, bad
