#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""書式（Word・Excel・PowerPoint・PDF）の1頁目を小さい絵にして img/forms/p/<名>.webp に置く。棚と書式の頁が使う。

build_templates.py が書く時に、足りない物・元が変わった物だけを自動で作る（この Mac だけ。Office を PDF にする道具 office_pdf.py と pdftoppm・cwebp が要る）。
道具の無い所（GitHub の検査など）では何もしない。絵の無い書式は、頁では種類だけの紙の絵になる。
    python3 scripts/build_template_thumbs.py          # 足りない物を作る
    python3 scripts/build_template_thumbs.py --check  # 足りない物・古い物を数える（止めない）
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "img", "forms", "p")
MAN = os.path.join(OUT, "manifest.json")
PY, TOOL = os.path.expanduser("~/.openclaw/bin/python3"), os.path.expanduser("~/.openclaw/workspace/bin/office_pdf.py")


def base(path: str) -> str:
    """絵の名前。同じ名前の Excel・PDF が横に在る Word は「-word」を付ける（1つの絵を2点が取り合い、組み直すたびに入れ替わらないように）。"""
    b, x = os.path.splitext(os.path.basename(path))
    return b + "-word" if x == ".docx" and any(os.path.isfile(os.path.join(ROOT, os.path.dirname(path), b + y)) for y in (".xlsx", ".pdf")) else b


def manifest() -> dict:
    return json.load(open(MAN, encoding="utf-8")) if os.path.isfile(MAN) else {}


def sha(path: str) -> str:
    return hashlib.sha1(open(os.path.join(ROOT, path), "rb").read()).hexdigest()[:12]


def stale(paths: list) -> list:
    m = manifest()
    return [p for p in paths if m.get(base(p)) != sha(p) or not os.path.isfile(os.path.join(OUT, base(p) + ".webp"))]


def howto_first(path: str) -> bool:
    """Excel の1枚目のシートの名前が「使い方」か（頁の文は書式の題で始まる物があり、文だけでは分からない）。"""
    try:
        with zipfile.ZipFile(path) as z:
            m = re.search(r'<sheet [^>]*name="([^"]+)"', z.read("xl/workbook.xml").decode("utf-8"))
        return bool(m) and m.group(1).startswith("使い方")
    except (OSError, KeyError, zipfile.BadZipFile):
        return False


def face(pngs: list, out: str) -> bool:
    """見せる頁を選び（Excel は字のいちばん多い頁＝「使い方」の白い頁を出さない）、まわりの白を落として、上から切り出す。"""
    from PIL import Image, ImageChops
    best = None
    for f in pngs:
        im = Image.open(f).convert("RGB")
        gray = im.convert("L")
        ink = sum(gray.resize((200, 200)).histogram()[:225])
        if best is None or ink > best[0] * 1.15:
            best = (ink, im)
    if best is None:
        return False
    im = best[1]
    bb = ImageChops.difference(im, Image.new("RGB", im.size, "#fff")).convert("L").point(lambda v: 255 if v > 18 else 0).getbbox()
    if not bb:
        return False
    pad = im.width // 40
    x0, y0, x1, y1 = max(0, bb[0] - pad), max(0, bb[1] - pad), min(im.width, bb[2] + pad), min(im.height, bb[3] + pad)
    w, h = x1 - x0, y1 - y0
    if h < w * 1.18:   # 横長の表は、左の上を大きく見せる
        w = max(int(h / 1.18), int(w * .62))
    page = Image.new("RGB", (w, int(w * 1.18)), "#fff")
    page.paste(im.crop((x0, y0, x0 + w, min(y1, y0 + int(w * 1.18)))), (0, 0))
    page.resize((360, 425), Image.LANCZOS).save(out)
    return True


def slides(pngs: list, out: str) -> bool:
    """PowerPoint は横長なので、頭の2枚を縦に並べて全部見せる（左の上だけを切り出すと、何の紙か分からない）。"""
    from PIL import Image
    if not pngs:
        return False
    page, y = Image.new("RGB", (360, 425), "#E8EDF5"), 6
    for f in pngs[:2]:
        im = Image.open(f).convert("RGB")
        im = im.resize((348, max(1, round(348 * im.height / im.width))), Image.LANCZOS)
        page.paste(im, (6, y))
        y += im.height + 8
    page.save(out)
    return True


def make(paths: list, pdf_dir: str = "") -> list:
    """足りない物を作り、作れなかった物を返す。pdf_dir に <名>.pdf が在れば使う。"""
    todo = stale(paths)
    pp, cw = shutil.which("pdftoppm"), shutil.which("cwebp")
    if not todo or not (pp and cw and os.path.isfile(TOOL)):
        return todo
    try:
        import PIL  # noqa: F401
    except ImportError:   # 画像の部品の入った Python で同じ事をする
        subprocess.run([PY, os.path.abspath(__file__)], env=dict(os.environ, PDF_DIR=pdf_dir), capture_output=True)
        return stale(paths)
    os.makedirs(OUT, exist_ok=True)

    def one(p: str) -> str:
        b = base(p)
        with tempfile.TemporaryDirectory() as t:
            pdf = os.path.join(pdf_dir, b + ".pdf") if pdf_dir else ""
            if not (pdf and os.path.isfile(pdf)):
                if p.endswith(".pdf"):   # PDF の書式は、そのまま1頁目を使う
                    pdf = os.path.join(ROOT, p)
                else:
                    subprocess.run([PY, TOOL, os.path.join(ROOT, p), "--outdir", t], capture_output=True)
                    pdf = os.path.join(t, os.path.splitext(os.path.basename(p))[0] + ".pdf")
            if os.path.isfile(pdf):
                subprocess.run([pp, "-r", "110", "-png", "-f", "1", "-l", "4" if p.endswith(".xlsx") else "2" if p.endswith(".pptx") else "1", pdf, os.path.join(t, "p")], capture_output=True)
            pngs = sorted(glob.glob(os.path.join(t, "p-*.png")))
            if p.endswith(".xlsx") and len(pngs) > 1:   # 「使い方」のシートでなく、書き込む表を見せる
                first = howto_first(os.path.join(ROOT, p))
                txt = subprocess.run([shutil.which("pdftotext") or "true", "-l", "4", "-layout", pdf, "-"], capture_output=True, text=True).stdout.split("\f")
                pngs = [x for i, x in enumerate(pngs) if not (first and i == 0) and (i >= len(txt) or not txt[i].strip().startswith("使い方"))] or pngs
            ok = (slides if p.endswith(".pptx") else face)(pngs, os.path.join(t, "o.png"))
            ok = ok and not subprocess.run([cw, "-quiet", "-q", "72", os.path.join(t, "o.png"), "-o", os.path.join(OUT, b + ".webp")], capture_output=True).returncode
            return sha(p) if ok else ""

    m, bad = manifest(), []
    with ThreadPoolExecutor(3 if pdf_dir else 1) as ex:   # Office の変換は1本ずつ
        for p, h in zip(todo, ex.map(one, todo)):
            if h:
                m[base(p)] = h
            else:
                bad.append(p)
    json.dump(dict(sorted(m.items())), open(MAN, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return bad


if __name__ == "__main__":
    import build_templates as T
    fs = [f["path"] for d in T.load()[1] for f in d["files"]]
    left = stale(fs) if "--check" in sys.argv else make(fs, os.environ.get("PDF_DIR", ""))
    print(f"書式 {len(fs)}点・絵の足りない物 {len(left)}" + ("".join("\n  " + x for x in left)))
