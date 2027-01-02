#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""コラム（日英中）の頭の日付を、その頁の構造化データの公開日・更新日にそろえる。

  公開 2026.05.24 ｜ 更新 2026.12.20      Published May 24, 2026 | Updated December 20, 2026      发布 … ｜ 更新 …

日付のすぐ下の「書き直した点」（<div class="c57rew">）は、押すと開く1行に畳む（2026-12-31。前は題と「答え」の上に3〜9行で出て、
スマホの最初の画面の3分の1から半分を取っていた）。組み立てや直しの台本は今までどおり <div class="c57rew">…</div> の形で書けばよく、ここが畳む。
見た目は theme.css の .c57rew>details。

更新日が公開日と同じなら公開日だけ（2026.12.20）。dateModified を動かす道具（scripts/seo/stamp_sitemap.py・組み立ての台本・月の回）が
どれでも、見える更新日はここで同じ日になる（stamp_sitemap.py は中で fix() を呼ぶ）。日付と、この注の畳みのほかは1字も触らない。
dateModified を進めるのは、題・説明・本文・図・数を変えた頁だけ（下の帯・宣伝・計測だけの差では進めない＝docs/seo-automation.md）。

    python3 scripts/add_column_dates.py          # そろえる
    python3 scripts/add_column_dates.py --check  # 書かずに、ずれている頁を出す（あれば 1）
"""
from __future__ import annotations  # launchd の python3 は 3.9

import datetime
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = {"ja": ("公開 ", "｜ 更新 "), "en": ("Published ", "| Updated "), "zh": ("发布 ", "｜ 更新 ")}
HEAD_RE = re.compile(r'<time class="header-date"[^>]*>[^<]*</time>(?:<span class="header-upd">[^<]*<time[^>]*>[^<]*</time></span>)?')
PUB_RE = re.compile(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})')
MOD_RE = re.compile(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})')
COLUMN_RE = re.compile(r"(?:^|/)(?:zh-)?column-[a-z0-9-]+\.html$")
NOTE_RE = re.compile(r'(<div class="c57rew"[^>]*>)\s*(<strong>[^<]*</strong>)((?:(?!</div>|<div).)*)</div>', re.S)


def lang_of(rel: str) -> str:
    return "en" if rel.startswith("en/") else "zh" if rel.startswith("zh-") else "ja"


def show(lang: str, d: str) -> str:
    if lang == "en":
        x = datetime.date.fromisoformat(d)
        return f"{x.strftime('%B')} {x.day}, {x.year}"
    return d.replace("-", ".")


def head(lang: str, pub: str, mod: str, live: str = "") -> str:
    """頭の日付の HTML。live＝開いた時に最新の日を読み直す頁の印（data-c56-last）。"""
    if mod <= pub:
        return f'<time class="header-date" datetime="{pub}"{live}>{pub.replace("-", ".")}</time>'
    a, b = WORDS[lang]
    return (f'<time class="header-date" datetime="{pub}">{a}{show(lang, pub)}</time>'
            f'<span class="header-upd">{b}<time datetime="{mod}"{live}>{show(lang, mod)}</time></span>')


def fold(text: str) -> str:
    """まだ畳んでいない「書き直した点」を、見出しの1行だけ見える形にする（字は1字も変えない・畳んだ物はそのまま）。"""
    return NOTE_RE.sub(lambda m: f"{m.group(1)}<details><summary>{m.group(2)}</summary>{m.group(3)}</details></div>", text)


def fix(rel: str, text: str) -> str:
    """rel の頁の頭の日付をそろえ、「書き直した点」を畳んだ字を返す（コラムでない頁・日付の無い頁はそのまま）。"""
    if not COLUMN_RE.search(rel):
        return text
    text = fold(text)
    m, pub, mod = HEAD_RE.search(text), PUB_RE.search(text), MOD_RE.search(text)
    if not (m and pub and mod):
        return text
    new = head(lang_of(rel), pub.group(1), mod.group(1), " data-c56-last" if "data-c56-last" in m.group(0) else "")
    return text[:m.start()] + new + text[m.end():]


def main() -> int:
    check = "--check" in sys.argv
    off, none, n = [], [], 0
    for pat in ("column-*.html", "en/column-*.html", "zh-column-*.html"):
        for p in sorted(glob.glob(os.path.join(ROOT, pat))):
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            with open(p, encoding="utf-8") as fh:
                s = fh.read()
            n += 1
            if not (HEAD_RE.search(s) and PUB_RE.search(s) and MOD_RE.search(s)):
                none.append(rel)
                continue
            t = fix(rel, s)
            if t != s:
                off.append(rel)
                if not check:
                    with open(p, "w", encoding="utf-8") as fh:
                        fh.write(t)
    for rel in none:
        print("頭の日付か構造化データの日付が無い:", rel)
    for rel in off:
        print("頭の日付が構造化データと違うか、「書き直した点」が畳まれていない:" if check else "そろえた:", rel)
    print(f"コラム {n} 頁: {'ずれ' if check else '直した'} {len(off)}・日付の無い頁 {len(none)}")
    return 1 if none or (check and off) else 0


if __name__ == "__main__":
    raise SystemExit(main())
