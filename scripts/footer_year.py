#!/usr/bin/env python3
"""footer_year.py — 帯の著作権の年（© 2025–2026）を、いまの年にそろえる（2026-12-30）。

全部の頁に手で書いてあり、年が明けると古い年のまま残る。毎朝の同期（sync_projects_json.sh）が呼び、年が替わった最初の回だけ書き替わる。
頁を焼く道具の中の字（build_market_data.py・guides/_parts）も同じ回に替える＝次に焼いた時に前の年へ戻らない。年を前へは戻さない。
使い方: python3 scripts/footer_year.py [--apply] [--year 2027]   替わる物が無ければ何も書かない（rc 0）
"""
import argparse
import datetime
import re
import subprocess
import sys

RX = re.compile(r"((?:&copy;|©) ?2025–)(20\d\d)( Science X Inc)")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--year", type=int, help="試し用（既定は日本時間のいまの年）")
    a = ap.parse_args(argv)
    year = a.year or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).year
    r = subprocess.run(["git", "grep", "-lzE", "2025–20[0-9]{2} Science X Inc"], capture_output=True, timeout=60)
    if r.returncode not in (0, 1):
        print("NG 頁を数えられない: %s" % r.stderr.decode("utf-8", "replace")[:200])
        return 2
    n = 0
    for p in [x for x in r.stdout.decode("utf-8").split("\0") if x and not x.endswith("footer_year.py")]:
        with open(p, encoding="utf-8", newline="") as f:
            s = f.read()
        t = RX.sub(lambda m: m.group(1) + str(max(year, int(m.group(2)))) + m.group(3), s)
        if t == s:
            continue
        n += 1
        if a.apply:
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(t)
    print("帯の年 %d: 替わる物 %d%s" % (year, n, "（書いた）" if a.apply and n else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
