#!/usr/bin/env python3
"""書式（Word・Excel）を公開する前に、本物の Word・Excel でだけ出る壊れを探す（標準の部品だけで動く）。

LibreOffice では開けてしまうのに、本物では壊れる・崩れる形だけを見る（2026-12-26 に全部を本物で開いて見つけた4つ）:
  Excel: 式のかっこの数が合わない（「内容に問題」と出て、その欄の式が全部消える）
  Excel: 窓枠の固定を消した跡だけが残る（同じく「内容に問題」と出る）
  Excel: 式の中に #REF! が残っている
  Word : 表の1行が2枚の紙に割れる／表の頭の行だけが紙の下に残る

使い方:
    python3 scripts/check_office_files.py                 # files/forms と files/kinrin の全部
    python3 scripts/check_office_files.py <ファイル…>     # 名指し
build_templates.py --check からも呼ぶ。"""
from __future__ import annotations  # launchd の python3 は 3.9

import glob
import html
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 長い手引きは表が多く、頭の行の決まりを付けない作り。27枚の全部を本物の Word で見て、割れも残りも無かった（2026-12-26）
SEEN = {"shichoson-02-tebiki.docx"}
HIGH = 6800   # 高さ 120mm 以上の行（図や写真を貼る大きな欄）は、割れてもよい（単位は 1/20 ポイント）


def xlsx_errs(z: zipfile.ZipFile) -> list:
    errs = []
    for n in sorted(z.namelist()):
        if not re.match(r"xl/worksheets/[^/]+\.xml$", n):
            continue
        s = z.read(n).decode("utf-8")
        if "<pane " not in s and re.search(r"<selection[^>]* pane=", s):
            errs.append(f"{os.path.basename(n)}: 窓枠の固定を消した跡が残っている（Excel が「内容に問題」と出す）")
        bad = ref = 0
        first = ""
        for m in re.finditer(r'<c r="([A-Z]+\d+)"[^>]*>\s*<f[^>]*>([^<]*)</f>', s):
            f = re.sub(r'"[^"]*"|\'[^\']*\'', "", html.unescape(m.group(2)))
            if f.count("(") != f.count(")"):
                bad += 1
                first = first or m.group(1)
            if "#REF!" in f:
                ref += 1
                first = first or m.group(1)
        if bad:
            errs.append(f"{os.path.basename(n)}: 式のかっこの数が合わない {bad}か所（{first} から）")
        if ref:
            errs.append(f"{os.path.basename(n)}: 式に #REF! が残っている {ref}か所（{first} から）")
    return errs


def docx_errs(z: zipfile.ZipFile) -> list:
    import xml.etree.ElementTree as ET
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    split = head = 0
    for t in ET.fromstring(z.read("word/document.xml")).iter(w + "tbl"):
        rows = t.findall(w + "tr")
        if len(rows) < 2:
            continue
        for i, r in enumerate(rows):
            pr = r.find(w + "trPr")
            h = pr.find(w + "trHeight") if pr is not None else None
            top = pr is not None and pr.find(w + "tblHeader") is not None   # 頭の行は1〜2行の字なので割れを見ない
            if not top and (pr is None or pr.find(w + "cantSplit") is None) and not (h is not None and int(h.get(w + "val") or 0) >= HIGH):
                split += 1
            if i == 0 and top:
                if any(p.find(w + "pPr") is None or p.find(w + "pPr").find(w + "keepNext") is None for p in r.iter(w + "p")):
                    head += 1
    return ([f"表の行が2枚の紙に割れる {split}行（行に cantSplit が無い）"] if split else []) + \
           ([f"表の頭だけが紙の下に残る {head}つ（頭の行に keepNext が無い）"] if head else [])


def errs_of(path: str) -> list:
    if not path.endswith((".xlsx", ".docx")) or os.path.basename(path) in SEEN:
        return []
    with zipfile.ZipFile(path) as z:
        return [f"{os.path.basename(path)}: {e}" for e in (xlsx_errs(z) if path.endswith(".xlsx") else docx_errs(z))]


def main() -> int:
    fs = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, "files/forms/*")) + glob.glob(os.path.join(ROOT, "files/kinrin/*")))
    errs = [e for f in fs for e in errs_of(f)]
    print("\n".join(errs + [f"Word・Excel {sum(f.endswith(('.xlsx', '.docx')) for f in fs)}点・指摘 {len(errs)}"]))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
