#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""月報の図（PNG）を、住所と寸法を変えずに軽くする部品（256色の版にする・線と字の図なので見た目は変わらない）。

build_reports.py が、図のファイルを置く時に shrink(元の中身, 置き先) を通す。
- 軽くした物の中（tEXt の区画）に、元の図の印（sha256 の頭）を書いておく。同じ元なら置いてある物をそのまま返す＝
  Pillow の無い Python（launchd の /usr/bin/python3）でも、Pillow の版が変わっても、毎朝の回で中身が動かない。
- Pillow が無く、置いてある物も使えない時は、元のまま返す（重いだけで、頁は壊れない）。
- 軽くならない図（1割5分に届かない）・小さい図（MIN 未満）・色のずれが大きい図（写真など）は元のまま。
2026-12-26 新設（f3.png が1枚 510KB 前後あった）。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import hashlib
import io
import os
import struct

MIN = 100_000          # これより小さい図は触らない（バイト）
KEY = b"scix-src"
MAX_OFF = 0.02         # 色が 8/255 より多くずれた点の割合の上限


def mark(png: bytes) -> str:
    """軽くした図に書いた、元の図の印。無ければ空。"""
    i = 8
    while i + 8 <= len(png):
        n, kind = struct.unpack(">I4s", png[i:i + 8])
        if kind == b"IDAT":
            break
        if kind == b"tEXt" and png[i + 8:i + 8 + len(KEY) + 1] == KEY + b"\0":
            return png[i + 8 + len(KEY) + 1:i + 8 + n].decode("latin-1")
        i += 12 + n
    return ""


def shrink(src: bytes, dest: str) -> bytes:
    if len(src) < MIN or mark(src):
        return src
    sha = hashlib.sha256(src).hexdigest()[:16]
    try:
        with open(dest, "rb") as fh:
            now = fh.read()
        if mark(now) == sha:
            return now
    except OSError:
        pass
    try:
        from PIL import Image, ImageChops, PngImagePlugin
    except ImportError:
        return src
    im = Image.open(io.BytesIO(src))
    if im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 255:     # 透ける所のある図は触らない
        return src
    rgb = im.convert("RGB")
    q = rgb.quantize(256, method=Image.Quantize.MEDIANCUT, kmeans=1, dither=Image.Dither.NONE)
    r, g, b = ImageChops.difference(rgb, q.convert("RGB")).split()
    worst = ImageChops.lighter(ImageChops.lighter(r, g), b).histogram()
    if sum(worst[9:]) > MAX_OFF * rgb.width * rgb.height:
        return src
    info = PngImagePlugin.PngInfo()
    info.add_text(KEY.decode(), sha)
    out = io.BytesIO()
    q.save(out, "PNG", optimize=True, pnginfo=info)
    return out.getvalue() if len(out.getvalue()) < 0.85 * len(src) else src


def main() -> int:
    import sys
    for p in sys.argv[1:]:
        with open(p, "rb") as fh:
            old = fh.read()
        new = shrink(old, p + ".none")
        print(f"{os.path.relpath(p)} {len(old) // 1000}KB → {len(new) // 1000}KB")
        if new != old:
            with open(p, "wb") as fh:
                fh.write(new)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
