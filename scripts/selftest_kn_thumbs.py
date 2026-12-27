#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""目次の札の絵（scripts/kn_thumbs.py）が、撮る図を決めた記事を撮り漏らさず、指した所が頁にあることを見る（2026-12-27・ネットもブラウザも使わない）。

起きた事: 売上の頁が目次の本編の一覧から外れた後、札の絵が作り直されなくなり、古い月の額のまま出ていた。
使い方: python3 scripts/selftest_kn_thumbs.py   （合わなければ 1）
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import kn_thumbs as K  # noqa: E402

bad = []
got = K.targets(set())
for name, sel in K.OVERRIDE.items():
    for lang in K.LANG.values():
        href = K.PREFIX[lang] + name
        path = os.path.join(ROOT, K.page_path(href))
        if not os.path.exists(path):
            continue
        if (lang, href) not in got:
            bad.append("%s: 撮る対象に入っていない" % href)
        with open(path, encoding="utf-8") as f:
            h = f.read()
        for i in re.findall(r"#([\w-]+)", sel):
            if 'id="%s"' % i not in h:
                bad.append("%s: id=%s が頁に無い（OVERRIDE %s）" % (href, i, sel))
        for c in re.findall(r"\.([\w-]+)", sel):
            if not re.search(r'class="(?:[^"]* )?%s(?: [^"]*)?"' % re.escape(c), h):
                bad.append("%s: class=%s が頁に無い（OVERRIDE %s）" % (href, c, sel))
only = K.targets({"column-bess-earnings"})
if len(only) != 3:
    bad.append("--only column-bess-earnings で日英中の3つにならない（%s）" % only)

if bad:
    print("\n".join("NG " + b for b in bad))
    sys.exit(1)
print("ok: 札の絵の撮る所（%d 記事）" % len(K.OVERRIDE))
