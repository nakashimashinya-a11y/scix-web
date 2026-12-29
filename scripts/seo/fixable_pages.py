#!/usr/bin/env python3
"""今日、自動の回が直せる頁の数を数える（weekly_run.sh の MODE=daily が、Claude を起こす前に見る）。

    SCIX_WEB_REPO=<作業ツリー> python3 scripts/seo/fixable_pages.py     # 例: fixable=0 editable=774 next=2026-12-31

fixable   検査が通す形の頁（guard_diff.editable_pages）のうち、14 日の凍結中（guard_diff.frozen_pages＝build_brief.cooldown_pages）でないもの
editable  検査が通す形の頁
next      fixable が 0 のとき、いちばん早く明ける見込みの日（変えた日＋凍結の日数＋1。朝の回の時刻には明けている日）。0 でなければ「-」
数え方はどちらも公開前の検査の物をそのまま使う（ここで別に決めない）。数えられなければ何も出さずに 1 で終わる＝呼ぶ側は Claude を起こす。
"""
from __future__ import annotations  # launchd の python3 は 3.9
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_brief import COOLDOWN_DAYS  # noqa: E402
from common import safe_d  # noqa: E402
import guard_diff as gd  # noqa: E402


def count() -> dict:
    editable, frozen = gd.editable_pages(), gd.frozen_pages()
    free = sorted(p for p in editable if p not in frozen)
    days = [x for x in (safe_d(frozen[p][0]) for p in editable if p in frozen) if x]
    return {"free": free, "editable": len(editable),
            "next": str(min(days) + datetime.timedelta(days=COOLDOWN_DAYS + 1)) if days and not free else None}


def main() -> int:
    try:
        c = count()
    except Exception as e:  # noqa: BLE001
        print(f"直せる頁を数えられない: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    print(f"fixable={len(c['free'])} editable={c['editable']} next={c['next'] or '-'}")
    if c["free"]:
        print(" ".join(c["free"][:20]), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
