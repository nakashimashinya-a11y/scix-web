#!/usr/bin/env python3
"""Sync sitemap.xml <lastmod> values to each page's last git commit date.

Run from the repo root after publishing or editing pages:

    python3 scripts/sync_sitemap_lastmod.py          # report only
    python3 scripts/sync_sitemap_lastmod.py --write  # apply
    python3 scripts/sync_sitemap_lastmod.py --dated [--write]   # only pages that carry a JSON-LD dateModified

`--dated` never falls back to the git date, so it is safe right after a site-wide
sweep. The morning sync (scripts/sync_projects_json.sh) runs it before the commit:
a page rebuilt by its generator keeps the generator's date, and a hand-made stamp in
the sitemap would otherwise stay one step ahead of the page (2026-12-27).

A page that carries a JSON-LD dateModified uses that date (so lastmod and
dateModified stay identical; 2026-11-22). Pages without one fall back to the
git commit date below.

Only <lastmod> is touched. URLs, hreflang clusters and <priority> are left
alone — adding or removing a <url> block is still a manual edit.

WARNING: this reads the last commit date, which cannot tell a content change
from a site-wide metadata sweep. Run the report first, and do NOT --write right
after a commit that touched many files for non-content reasons (a JSON-LD pass,
a link fix, a font cleanup) — it would stamp every page as updated today and
turn the sitemap's freshness signal into noise. In that situation, edit the
handful of genuinely-changed entries by hand instead.
"""
from __future__ import annotations  # launchd の python3 は 3.9＝`X | None` の注釈を実行時に評価させない
import re
import subprocess
import sys
from pathlib import Path

SITEMAP = Path("sitemap.xml")
BASE = "https://www.scix.co.jp"


def url_to_file(url: str) -> Path | None:
    """Resolve a public URL back to the HTML file Vercel serves for it."""
    path = url[len(BASE):] or "/"
    if path == "/":
        return Path("index.html")
    if path == "/en":
        return Path("en/index.html")
    # /column-x -> column-x.html, /research/flash -> research/flash/index.html
    for candidate in (Path(path.lstrip("/") + ".html"), Path(path.lstrip("/")) / "index.html"):
        if candidate.exists():
            return candidate
    return None


def modified_date(path: Path) -> str | None:
    """頁の JSON-LD dateModified（あれば）。lastmod はこの値に揃える。"""
    try:
        m = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d\d-\d\d)', path.read_text(encoding="utf-8"))
    except OSError:
        return None
    return m.group(1) if m else None


def git_date(path: Path) -> str | None:
    out = subprocess.run(
        ["git", "log", "-1", "--format=%cs", "--", str(path)],
        capture_output=True, text=True,
    ).stdout.strip()
    return out or None


def main() -> int:
    write, dated = "--write" in sys.argv, "--dated" in sys.argv
    text = SITEMAP.read_text(encoding="utf-8")
    block = re.compile(
        r"(<loc>(?P<url>[^<]+)</loc>.*?<lastmod>)(?P<date>[^<]+)(</lastmod>)",
        re.S,
    )

    changes: list[tuple[str, str, str]] = []
    unresolved: list[str] = []

    def repl(m: re.Match) -> str:
        url = m.group("url")
        f = url_to_file(url)
        if f is None:
            unresolved.append(url)
            return m.group(0)
        new = modified_date(f) or (None if dated else git_date(f))
        if not new or new == m.group("date"):
            return m.group(0)
        changes.append((url, m.group("date"), new))
        return m.group(1) + new + m.group(4)

    updated = block.sub(repl, text)

    for url, old, new in changes:
        print(f"{url}\n    {old} -> {new}")
    for url in unresolved:
        print(f"!! ファイルが見つかりません: {url}")

    print(f"\n更新 {len(changes)} 件 / 未解決 {len(unresolved)} 件")
    if write and changes:
        SITEMAP.write_text(updated, encoding="utf-8")
        print("sitemap.xml に書き込みました。")
    elif changes:
        print("（--write を付けると反映します）")
    return 1 if unresolved else 0


if __name__ == "__main__":
    raise SystemExit(main())
