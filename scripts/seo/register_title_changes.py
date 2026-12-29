#!/usr/bin/env python3
"""題（<title>）か説明（meta description）を替えたコミットを、変更台帳（ledger/changes.jsonl）へ自動で足す。

    python3 scripts/seo/register_title_changes.py            # 読むだけ（足す行の一覧）
    python3 scripts/seo/register_title_changes.py --write    # 台帳に足す（collect_daily.py が毎朝、効果測定の前に同じことをする）
    python3 scripts/seo/register_title_changes.py --days 14  # さかのぼる日数（既定 28）

2026-12-26 新設。register_new_pages.py は足した頁だけ、register_auto_commits.py は自動の公開だけを拾うので、手の PR が今ある頁の
題を替えても台帳に行が無く、2週後・4週後の判定が出なかった（12/19 に題から検索の語が落ちた頁が、クリックの減った後まで見つからなかった）。

  対象      origin/main の本線（--first-parent＝公開された単位。squash も merge も 1 コミット）の直近 N 日のうち、前から在る *.html の
            題か説明が変わったもの。日付はそのコミットの日（今日ではない）
  拾わない  題も説明も字が同じ（焼き直し・本文だけの直し）／数字と月の名前を除くと同じ字（件数・日付だけが替わる機械の頁）／
            noindex・404・thanks／自動の公開（件名 auto(seo):・auto(structure):＝ほかの係が記帳する）／公開から 15 日たたない頁
            （前の窓が無いので前後比較にならない。new-<slug> の行が立ち上がりで測っている）
  記帳済み  台帳の行に、同じコミット（か同じ PR 番号）で同じ頁が在る。commit の無い手の行は、同じ日・同じ頁なら同じ変更とみなす
  足す行    1 コミットに 1 行（id は title-<コミットの頭8字>。1 頁だけなら title-<頭8字>-<頁>）。6 頁以上なら、変更前 28 日の
            検索のクリックが多い上から 5 頁を 1 頁 1 行でも足す（まとめの行だけだと、クリックの多い頁の増減が埋もれる）
  その後    class=title なので measure_changes.py がいつもの前後比較で判定する。14 日の凍結は伸びない＝build_brief.cooldown_pages は
            この行を数えない（同じコミットを git の履歴で数えている）
"""
from __future__ import annotations  # launchd の python3 は 3.9
import argparse
import datetime
import functools
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import LEDGER, d, daterange, file_to_url, head_texts, jload, log, path_of, read_jsonl, today  # noqa: E402
import build_brief as bb  # noqa: E402
import newpages as npg  # noqa: E402
from measure_changes import PRE  # noqa: E402
from register_new_pages import publishable_ref  # noqa: E402

CHANGES = LEDGER / "ledger" / "changes.jsonl"
KPI = "GSC のクリックと CTR（2週後・4週後の前後比較）"
SOURCE, CLASS = "manual-auto", "title"
MANY_PAGES = 6           # 1 コミットの頁がこの数以上なら、クリックの多い頁を 1 頁 1 行でも足す
TOP_PAGES = 5
BEFORE_DAYS = 28
AUTO_RE = re.compile(r"^auto\((seo|structure)\): ")
MERGE_RE = re.compile(r"^Merge pull request #(\d+) ")
PR_RE = re.compile(r"\(#(\d+)\)\s*$")
# 件数・日付だけの違いは「題を替えた」に数えない（桁の区切り・小数点・英語の月の名前も数字と同じに扱う）
_NUM_RE = re.compile(r"[0-9０-９][0-9０-９,，.．]*(?<![,，.．])|\b(?:January|February|March|April|May|June|July|August|September|October"
                     r"|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\b")


def digitless(s: str) -> str:
    return _NUM_RE.sub("#", s)


def commits(days: int) -> list:
    """[{sha, date, subject, pr, files: [(ファイル, 前の blob, 後の blob)]}]。古い順。"""
    since = str(today() - datetime.timedelta(days=days))
    out = npg.git("log", npg.ref(), "--first-parent", "-m", f"--since={days + 1}.days", "--no-renames", "--diff-filter=M", "--raw",
                  "--no-abbrev", "--format=%x01%H%x09%cs%x09%s%x02%b%x02", "--", "*.html")
    rows = []
    for chunk in out.split("\x01")[1:]:
        head, body, raw = chunk.split("\x02", 2)
        sha, date, subj = head.split("\t", 2)
        if date < since or AUTO_RE.match(subj):
            continue
        m = MERGE_RE.match(subj)
        pr = m or PR_RE.search(subj)
        if m:   # マージの件名は枝の名前だけ＝本文の 1 行目（PR の題）を使う
            subj = next((l.strip() for l in body.splitlines() if l.strip()), subj)
            if AUTO_RE.match(subj):
                continue
        files = []
        for line in raw.splitlines():
            if line.startswith(":"):
                meta, _, f = line.partition("\t")
                files.append((f, meta.split()[2], meta.split()[3]))
        rows.append({"sha": sha, "date": date, "subject": subj, "pr": int(pr.group(1)) if pr else None, "files": files})
    return rows[::-1]


def title_changes(commit: dict, blobs) -> list:
    """そのコミットで題か説明が変わった頁。[{file, page, old: (題, 説明), new: (題, 説明)}]"""
    added = npg.added_commits()
    ready = str(d(commit["date"]) + datetime.timedelta(days=PRE[0]))   # この日より後に足した頁は、前の窓がそろわない
    out = []
    for f, old, new in commit["files"]:
        url = file_to_url(f)
        if not url or f in npg.NOT_PAGE_FILES or (f in added and added[f][0] > ready):
            continue
        a, b = head_texts(blobs.read(old)), head_texts(blobs.read(new))
        if "noindex" in b[2] or (digitless(a[0]), digitless(a[1])) == (digitless(b[0]), digitless(b[1])):
            continue
        out.append({"file": f, "page": path_of(url), "old": a[:2], "new": b[:2]})
    return out


def recorded(entries: list, commit: dict) -> set:
    """このコミットの変更として、もう台帳に載っている頁。"""
    pages = set()
    for e in entries:
        sha = str(e.get("commit") or "")
        same = commit["sha"].startswith(sha) if len(sha) >= 7 else e.get("date") == commit["date"]
        if same or (commit["pr"] and e.get("pr") == commit["pr"]):
            pages.update(e.get("pages") or [])
    return pages


@functools.lru_cache(maxsize=None)
def _gsc_day(day: str):
    """その日の GSC のうち頁ごとの数だけ（語ごとの行は大きいので持たない）。無ければ None。"""
    g = jload(LEDGER / "gsc" / f"{day}.json")
    return {"totals": g["totals"], "pages": g["pages"], "query_page": []} if g else None


@functools.lru_cache(maxsize=None)
def before_pages(day: str) -> dict:
    """変更前 28 日の頁ごとの検索の数。形は brief.json の pages（週次の行の before）と同じ。台帳に 1 日も無ければ空。"""
    end = d(day) - datetime.timedelta(days=1)
    recs = [_gsc_day(str(x)) for x in daterange(end - datetime.timedelta(days=BEFORE_DAYS - 1), end)]
    return bb.agg_gsc([r for r in recs if r])[1]


def _cut(s: str, n: int = 90) -> str:
    return s if len(s) <= n else s[:n - 1] + "…"


def _change_text(c: dict) -> str:
    k, name = (0, "題") if digitless(c["old"][0]) != digitless(c["new"][0]) else (1, "説明")
    a, b = c["old"][k], c["new"][k]
    same = len(os.path.commonprefix([a, b]))
    if len(a) > 90 and same > 30:   # 長い説明の後ろだけが変わった時は、違う所の少し前から写す（頭から切ると前後が同じ字に見える）
        a, b = "…" + a[same - 10:], "…" + b[same - 10:]
    return f"{name}: {_cut(a) or '（無し）'} → {_cut(b) or '（無し）'}"


def _slug(page: str) -> str:
    return page.strip("/").replace("/", "-") or "index"


def entry(eid: str, commit: dict, changes: list, before: dict, summary: str) -> dict:
    e = {"id": eid, "date": commit["date"], "source": SOURCE, "commit": commit["sha"], "files": [c["file"] for c in changes],
         "pages": [c["page"] for c in changes], "class": CLASS, "summary": summary, "rationale": commit["subject"][:120], "kpi": KPI,
         "before": {c["page"]: before.get(c["page"]) for c in changes}, "check_days": [14, 28], "measured": {}}
    if commit["pr"]:
        e["pr"] = commit["pr"]
    return e


def plan(days: int = 28) -> list:
    """足す行。台帳と git は読むだけ。"""
    entries = read_jsonl(CHANGES)
    out, blobs = [], None
    try:
        for c in commits(days):
            if blobs is None:
                blobs = bb._Blobs(npg.REPO)
            done = recorded(entries, c)
            ch = [x for x in title_changes(c, blobs) if x["page"] not in done]
            if not ch:
                continue
            before = before_pages(c["date"])

            def rank(x):
                a = before.get(x["page"]) or {}
                return (-a.get("clicks", 0), -a.get("impressions", 0), x["page"])
            ch.sort(key=rank)
            sha8 = c["sha"][:8]
            if len(ch) == 1:
                out.append(entry(f"title-{sha8}-{_slug(ch[0]['page'])}", c, ch, before, _change_text(ch[0])))
                continue
            text = _change_text(ch[0]) + f"（{ch[0]['page']}。ほか {len(ch) - 1} 頁）"
            out.append(entry(f"title-{sha8}", c, ch, before, text))
            if len(ch) >= MANY_PAGES:
                for x in ch[:TOP_PAGES]:
                    if (before.get(x["page"]) or {}).get("clicks"):   # 数が取れない・クリック 0 の頁は、まとめの行だけ
                        out.append(entry(f"title-{sha8}-{_slug(x['page'])}", c, [x], before, _change_text(x)))
    finally:
        if blobs is not None:
            blobs.close()
    return out


def run(days: int = 28, dry: bool = False) -> list:
    """足した（dry なら足すはずの）行を返す。"""
    if not dry and not publishable_ref():
        log("題の変更の記帳: origin/main が見つからないので書かない")
        return []
    new = plan(days)
    if new and not dry:
        CHANGES.parent.mkdir(parents=True, exist_ok=True)
        with open(CHANGES, "a", encoding="utf-8") as f:   # 1 回の書き込みで全部＝1 コミットの行が途中までで残らない
            f.write("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in new))
    return new


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="台帳に足す（既定は読むだけ）")
    ap.add_argument("--days", type=int, default=28)
    a = ap.parse_args()
    if a.write and not publishable_ref():
        print("origin/main が見つからない（SCIX_WEB_REF も無い）。書かずに終了", file=sys.stderr)
        return 1
    new = run(a.days, dry=not a.write)
    for e in new:
        clicks = sum((b or {}).get("clicks", 0) for b in e["before"].values())
        print(f"{'記帳' if a.write else '（読むだけ）'} {e['date']} {e['id']} {len(e['pages'])}頁・前28日のクリック {clicks}"
              f" {' '.join(e['pages'][:3])}{'…' if len(e['pages']) > 3 else ''} — {e['summary']}")
    print(f"{'台帳に追記' if a.write else '書かずに終了'}: {len(new)} 行・{len({e['commit'] for e in new})} コミット（直近 {a.days} 日・{npg.ref()}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
