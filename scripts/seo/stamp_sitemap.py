#!/usr/bin/env python3
"""変更した HTML の sitemap <lastmod> を今日にする（変更したページだけ。全体を触らない）。

頁に dateModified（JSON-LD）があれば、同じ日を頁の dateModified と article:modified_time にも書く
＝ sitemap の lastmod と頁の dateModified をいつも同じ値に保つ（2026-11-22 中島「Seo 対策も徹底してやって」）。

    python3 scripts/seo/stamp_sitemap.py column-x.html en/column-x.html
"""
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import file_to_url  # noqa: E402


def bump_date_modified(path: str, today: str) -> None:
    """頁に dateModified があれば今日にする（無い頁には足さない）。"""
    try:
        html = open(path, encoding="utf-8").read()
    except OSError:
        return
    new = re.sub(r'("dateModified"\s*:\s*")\d{4}-\d\d-\d\d((?:T00:00:00\+09:00)?")', lambda m: m.group(1) + today + m.group(2), html)
    new = re.sub(r'(<meta property="article:modified_time" content=")[^"]*(")', lambda m: m.group(1) + today + m.group(2), new)
    if new != html:
        # コラムの頭に見えている「公開 … ｜ 更新 …」も同じ日にする（片方だけ動くと、読む人に見える日と検索に渡す日がずれる）
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
        import add_column_dates
        new = add_column_dates.fix(os.path.relpath(path), new)
        open(path, "w", encoding="utf-8").write(new)


def main() -> int:
    files = [f for f in sys.argv[1:] if f.endswith(".html")]
    if not files:
        return 0
    text = open("sitemap.xml", encoding="utf-8").read()
    today = datetime.date.today().isoformat()
    n = 0
    for f in files:
        url = file_to_url(f)
        if not url:
            continue
        bump_date_modified(f, today)
        pat = re.compile(r"(<loc>" + re.escape(url) + r"</loc>.*?<lastmod>)([^<]+)(</lastmod>)", re.S)
        text, k = pat.subn(lambda m: m.group(1) + today + m.group(3), text, count=1)
        if k:
            n += 1
        else:
            print(f"sitemap に無い: {url}", file=sys.stderr)
    open("sitemap.xml", "w", encoding="utf-8").write(text)
    print(f"lastmod を {today} にした: {n} 件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
