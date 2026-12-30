#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""当社の英語の社名を「Science X Inc.」にそろえる（2026-12-31 中島の決め・エラー点検の D4）。

前の綴り「ScienceX Inc.」だけを直す。Inc. の付かないブランド名の「ScienceX」・ドメイン・ファイル名・URL は変えない。
  - 字（頁・CSV・JSON）: text()
  - Word・Excel・PowerPoint・zip: 中の字と属性（会社名）を書き替える。部品の並び・日付は変えない（同じ入力から同じ出力）
  - PDF: 属性（作成者・作った道具）と、本文の字。本文は「Science」と「X」の間に空白の幅を足すだけ（字の形・字体は変えない）
前の綴りが1つも無いファイルは、受け取ったままの中身を返す。

使い方:
  python3 scripts/company_name.py fix  <ファイル>…          その場で直す（PDF は PyMuPDF の入った python で）
  python3 scripts/company_name.py check [<ファイル>…]        前の綴りが残っていれば名前を出して rc 1（ファイルを渡さなければ追跡している物の全部）
  python3 scripts/company_name.py pipe-pdf < in.pdf > out.pdf   build_reports.py が呼ぶ口
"""
from __future__ import annotations

import io
import os
import re
import subprocess
import sys
import zipfile

NEW = "Science X"
OLD_RE = re.compile(r"ScienceX(?=(?:,| |\u00a0|&nbsp;|&#160;|\\u00a0|\\n)*(?:Inc\b|INC\b|株式会社))")
ZIPS = (".docx", ".xlsx", ".pptx", ".docm", ".xlsm", ".zip")
BINARIES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".woff", ".woff2", ".mp4", ".mp3")   # ここに無い物は、字として読めれば字として見る（台本・SVG も）
SKIP = ("company_name.py", "selftest_company_name.py")   # 前の綴りを、見分けるためにわざと持っている台本


def text(s: str) -> str:
    return OLD_RE.sub(NEW, s)


def _zip(data: bytes) -> bytes:
    src = zipfile.ZipFile(io.BytesIO(data))
    parts, changed = [], False
    for info in src.infolist():
        body = src.read(info)
        new = data_of(info.filename, body)
        changed = changed or new != body
        parts.append((info, new))
    if not changed:
        return data
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.comment = src.comment
        for info, body in parts:
            z.writestr(info, body, compress_type=info.compress_type)
    return out.getvalue()


# ---------------------------------------------------------------- PDF
def _cmap(stream: bytes) -> dict:
    s = stream.decode("latin-1")
    uni = lambda h: bytes.fromhex(h).decode("utf-16-be", "replace")
    m = {}
    for block in re.findall(r"beginbfchar(.*?)endbfchar", s, re.S):
        for a, b in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>", block):
            m[int(a, 16)] = uni(b)
    for block in re.findall(r"beginbfrange(.*?)endbfrange", s, re.S):
        for a, b, c in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f]*>|\[[^\]]*\])", block):
            lo, hi = int(a, 16), int(b, 16)
            if c.startswith("["):
                for i, h in enumerate(re.findall(r"<([0-9A-Fa-f]*)>", c)):
                    m[lo + i] = uni(h)
            else:
                base = uni(c[1:-1])
                for i in range(hi - lo + 1):
                    m[lo + i] = base[:-1] + chr(ord(base[-1]) + i)
    return m


def _font(doc, xref: int):
    """(字の番号→字, 番号の長さ, 空白の幅／1000)。読めない字体は None。"""
    k, v = doc.xref_get_key(xref, "ToUnicode")
    if k == "xref":
        cmap = _cmap(doc.xref_stream(int(v.split()[0])))
    elif doc.xref_get_key(xref, "Subtype")[1] == "/Type1" and doc.xref_get_key(xref, "Encoding")[1] in ("null", "/WinAnsiEncoding"):
        cmap = {i: bytes([i]).decode("cp1252", "replace") for i in range(32, 256)}   # 埋め込まない基本の字体
    else:
        return None
    size = 2 if doc.xref_get_key(xref, "Subtype")[1] == "/Type0" else 1
    width = 278
    space = next((c for c, u in cmap.items() if u == " "), None)
    fk, first = doc.xref_get_key(xref, "FirstChar")
    wk, wv = doc.xref_get_key(xref, "Widths")
    if wk == "xref":
        wv = doc.xref_object(int(wv.split()[0]))
    if space is not None and fk == "int" and wk in ("array", "xref"):
        ws = [float(x) for x in re.findall(r"-?[\d.]+", wv)]
        if 0 <= space - int(first) < len(ws):
            width = round(ws[space - int(first)])
    return cmap, size, width


OPS_RE = re.compile(rb"/([^\s/\[\]<>()]+)\s+-?[\d.]+\s+Tf|\[((?:\s|<[0-9A-Fa-f]*>|-?\d*\.?\d+)*)\]\s*TJ|<([0-9A-Fa-f]*)>\s*Tj")


def _patch_stream(stream: bytes, fonts: dict) -> bytes:
    """文字を出す命令を、出す順に1本の字の並びにして、「Science」と「X Inc」の間に空白の幅を足す。"""
    cur, chars, ops = None, [], []
    for m in OPS_RE.finditer(stream):
        if m.group(1) is not None:
            cur = fonts.get(m.group(1).decode("latin-1"))
            continue
        items = re.findall(rb"<[0-9A-Fa-f]*>|-?\d*\.?\d+", m.group(2)) if m.group(2) is not None else [b"<" + m.group(3) + b">"]
        ops.append((m, items, cur))
        if cur is None:
            chars.append(("\x00", None))
            continue
        cmap, size, _ = cur
        for i, it in enumerate(items):
            if it.startswith(b"<"):
                h = it[1:-1]
                for j in range(0, len(h), size * 2):
                    for ch in cmap.get(int(h[j:j + size * 2], 16), "\ufffd"):
                        chars.append((ch, (len(ops) - 1, i, j + 0)))
    line = "".join(c for c, _ in chars)
    cuts: dict = {}
    for m in re.finditer(r"Science(?=X,?[ \u00a0]*Inc)", line):
        where = chars[m.end()][1]
        if where:
            cuts.setdefault(where[0], {}).setdefault(where[1], set()).add(where[2])
    if not cuts:
        return stream
    out, last = [], 0
    for n, (m, items, font) in enumerate(ops):
        if n not in cuts:
            continue
        kern = b"-%d" % font[2]
        new = []
        for i, it in enumerate(items):
            if i not in cuts[n]:
                new.append(it)
                continue
            h, at = it[1:-1], 0
            for j in sorted(cuts[n][i]):
                if j > at:
                    new.append(b"<" + h[at:j] + b">")
                new.append(kern)
                at = j
            new.append(b"<" + h[at:] + b">")
        out.append(stream[last:m.start()] + b"[" + b" ".join(new) + b"]TJ")
        last = m.end()
    out.append(stream[last:])
    return b"".join(out)


def pdf(data: bytes) -> bytes:
    try:
        import pymupdf
    except ImportError:   # 会社サイトの台本の python には無い事がある。作業域の道具の python で同じ台本を呼ぶ
        py = os.path.expanduser("~/.openclaw/skills-venv/bin/python3")
        if not os.path.isfile(py) or os.environ.get("SCIX_COMPANY_NAME_PY"):
            raise SystemExit("NG PDF の社名を直せない（PyMuPDF が無い）")
        r = subprocess.run([py, "-B", os.path.abspath(__file__), "pipe-pdf"], input=data, capture_output=True, timeout=600,
                           env={**os.environ, "SCIX_COMPANY_NAME_PY": "1"})
        if r.returncode:
            raise SystemExit("NG PDF の社名を直せない: " + r.stderr.decode("utf-8", "replace")[-300:])
        return r.stdout
    doc = pymupdf.open(stream=data, filetype="pdf")
    changed = False
    meta = dict(doc.metadata or {})
    fixed = {k: text(v) if isinstance(v, str) else v for k, v in meta.items()}
    if fixed != meta:
        doc.set_metadata({k: v for k, v in fixed.items() if k not in ("format", "encryption")})
        changed = True
    xmp = doc.get_xml_metadata()
    if xmp and text(xmp) != xmp:
        doc.set_xml_metadata(text(xmp))
        changed = True
    cache, done = {}, set()
    for page in doc:
        fonts = {}
        for f in page.get_fonts():
            if f[0] not in cache:
                cache[f[0]] = _font(doc, f[0])
            fonts[f[4]] = cache[f[0]]
        for x in list(page.get_contents()) + [x[0] for x in page.get_xobjects()]:
            if x in done:
                continue
            done.add(x)
            s = doc.xref_stream(x)
            if not s:
                continue
            new = _patch_stream(s, fonts)
            if new != s:
                doc.update_stream(x, new)
                changed = True
    if not changed:
        return data
    out = doc.tobytes(garbage=0, deflate=True, no_new_id=True)
    left = old_left("x.pdf", out)
    if left:
        raise SystemExit("NG PDF に前の綴りが残った: " + " ".join(left))
    return out


def data_of(name: str, body: bytes) -> bytes:
    low = name.lower()
    if low.endswith(".pdf"):
        return pdf(body)
    if low.endswith(ZIPS):
        return _zip(body)
    if not low.endswith(BINARIES):
        try:
            s = body.decode("utf-8")
        except UnicodeDecodeError:
            return body
        t = text(s)
        return body if t == s else t.encode("utf-8")
    return body


def old_left(name: str, body: bytes) -> list:
    """前の綴りが残っている所の名前。PDF は本文を読んで見る。"""
    low = name.lower()
    if low.endswith(".pdf"):
        import pymupdf
        d = pymupdf.open(stream=body, filetype="pdf")
        out = [f"{i + 1}頁" for i, p in enumerate(d) if OLD_RE.search(" ".join(p.get_text().split()))]
        if any(OLD_RE.search(v) for v in (d.metadata or {}).values() if isinstance(v, str)) or OLD_RE.search(d.get_xml_metadata() or ""):
            out.append("属性")
        return out
    if low.endswith(ZIPS):
        z = zipfile.ZipFile(io.BytesIO(body))
        return [f"{n}>{w}" for n in z.namelist() for w in old_left(n, z.read(n))]
    if not low.endswith(BINARIES):
        try:
            s = body.decode("utf-8")
        except UnicodeDecodeError:
            return []
        if low.endswith(".xml"):   # Word・Excel は1つの語が札で分かれる事がある
            s = s + re.sub(r"<[^>]+>", "", s)
        return ["字"] if OLD_RE.search(s) else []
    return []


def _reexec() -> None:
    """PDF を読める python で呼び直す（fix と check の口。PyMuPDF がここに無い時だけ）。"""
    try:
        import pymupdf  # noqa: F401
    except ImportError:
        py = os.path.expanduser("~/.openclaw/skills-venv/bin/python3")
        if not os.path.isfile(py) or os.environ.get("SCIX_COMPANY_NAME_PY"):
            raise SystemExit("NG PDF を読めない（PyMuPDF が無い）")
        os.environ["SCIX_COMPANY_NAME_PY"] = "1"   # 呼び直しは1回だけ
        os.execv(py, [py, "-B", os.path.abspath(__file__), *sys.argv[1:]])


def main(argv: list) -> int:
    if argv[:1] in (["fix"], ["check"]):
        _reexec()
    if argv[:1] == ["pipe-pdf"]:
        sys.stdout.buffer.write(pdf(sys.stdin.buffer.read()))
        return 0
    if argv[:1] == ["fix"] and argv[1:]:
        for p in argv[1:]:
            with open(p, "rb") as f:
                body = f.read()
            new = data_of(p, body)
            if new != body:
                with open(p, "wb") as f:
                    f.write(new)
                print("直した", p)
        return 0
    if argv[:1] == ["check"]:
        files = argv[1:] or subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True, text=True).stdout.split("\0")
        bad = 0
        for p in files:
            if not p or os.path.basename(p) in SKIP or not os.path.isfile(p):
                continue
            with open(p, "rb") as f:
                left = old_left(p, f.read())
            if left:
                bad += 1
                print("NG", p, " ".join(left[:5]))
        print(f"前の綴りの残り: {bad}本")
        return 1 if bad else 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
