#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hreflang の x-default（言葉の決まらない読み手に出す頁）を、頁の head と sitemap.xml の行にそろえて足す部品。

決まり: 言葉の対が2つ以上ある頁だけに付ける。行き先は英語の頁（コラム・柱の頁・トップと同じ）。英語が無ければ日本語。
日本語だけの頁には付けない（対が無い頁の x-default は自分を指すだけで、検索エンジンに伝える事が無い）。
もう x-default がある頁・行はそのまま（何度通しても同じ）。

頁を焼く台本は、書く前に head(text) を、sitemap の行を書く台本は、返す前に sitemap(text) を通す。

    python3 scripts/xdefault.py           # 公開の頁と sitemap.xml に足す
    python3 scripts/xdefault.py --check   # 書かずに、足りない頁・行を数える（あれば 1）
2026-12-26 新設（市場データ・市場リサーチの 40 頁に x-default が無かった）。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK = re.compile(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">')
XLINK = re.compile(r'<xhtml:link rel="alternate" hreflang="([^"]+)" href="([^"]+)"/>')


def target(alts: dict) -> str:
    """x-default の行き先。付けない時（対が無い・もう在る）は空。"""
    if len(alts) < 2 or "x-default" in alts:
        return ""
    return alts.get("en") or alts.get("ja") or next(iter(alts.values()))


def _add(text: str, rx, form: str) -> str:
    ms = list(rx.finditer(text))
    to = target(dict(m.groups() for m in ms))
    return text[:ms[-1].end()] + form % to + text[ms[-1].end():] if to else text


def head(text: str) -> str:
    """頁（か head だけ）の字に、x-default の行を足す。"""
    end = text.find("</head>")
    h, rest = (text[:end], text[end:]) if end >= 0 else (text, "")
    return _add(h, LINK, '\n<link rel="alternate" hreflang="x-default" href="%s">') + rest


def sitemap(text: str) -> str:
    """sitemap.xml の全部の行に、x-default を足す。"""
    return re.sub(r"<url>.*?</url>", lambda m: _add(m.group(0), XLINK, '<xhtml:link rel="alternate" hreflang="x-default" href="%s"/>'), text, flags=re.S)


def main() -> int:
    check, n = "--check" in sys.argv, 0
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if not d.startswith(".") and d not in ("scripts", "docs", "files", "img", "embed", "node_modules")]
        for fn in fns:
            if not (fn.endswith(".html") or (dp == ROOT and fn == "sitemap.xml")):
                continue
            p = os.path.join(dp, fn)
            with open(p, encoding="utf-8", newline="") as fh:
                old = fh.read()
            new = sitemap(old) if fn == "sitemap.xml" else head(old)
            if new != old:
                n += 1
                print(("足りない: " if check else "足した: ") + os.path.relpath(p, ROOT))
                if not check:
                    with open(p, "w", encoding="utf-8", newline="") as fh:
                        fh.write(new)
    print(f"x-default の無い頁・ファイル {n}")
    return 1 if check and n else 0


if __name__ == "__main__":
    sys.exit(main())
