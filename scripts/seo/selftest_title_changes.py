#!/usr/bin/env python3
"""題か説明を替えたコミットの自動の記帳（register_title_changes.py）と、直せる頁の数え方（fixable_pages.py）を、合成の git で確かめる。

    python3 scripts/seo/selftest_title_changes.py        # 0=全部通った（--keep で一時ディレクトリを残す）

  拾う      題を替えた・説明だけ替えた・PR のマージ（日付はマージの日・件名は PR の題）・6 頁以上（まとめの行＋クリックの多い 5 頁）
  拾わない  本文だけ・数字だけ・月の名前だけ・足したばかりの頁・noindex・auto(seo):・同じコミットか同じ PR か同じ日の手の行が在る頁・28 日より前
  書き方    既定は書かない・2 回流しても増えない・形はほかの行と同じ
  その後    measure_changes.py が前後比較で判定する・14 日の凍結が伸びない・ブリーフ 8 節は worse だけ表に出す
本物には触らない: リポジトリと台帳は一時ディレクトリ。
"""
from __future__ import annotations  # launchd の python3 は 3.9
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
TODAY = datetime.date.today()
results = []
PAGE = """<!DOCTYPE html>
<html lang="ja"><head><title>{t}</title><meta name="description" content="{d}">{x}</head>
<body><h1>見出し</h1><p>本文です。</p><svg><title>図の題</title></svg></body></html>
"""


def ago(n):
    return str(TODAY - datetime.timedelta(days=n))


def check(name, ok, tail=""):
    results.append((bool(ok), name, str(tail)[:300]))


def main() -> int:
    keep = "--keep" in sys.argv
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="scix-title-selftest-"))
    try:
        repo, ledger = tmp / "repo", tmp / "ledger"
        repo.mkdir()
        (ledger / "ledger").mkdir(parents=True)
        (ledger / "gsc").mkdir()
        os.environ.update(SCIX_WEB_REPO=str(repo), SCIX_WEB_LEDGER=str(ledger))
        os.environ.pop("SCIX_WEB_REF", None)
        sys.path.insert(0, str(HERE))

        def git(*args, days=None):
            env = dict(os.environ)
            if days is not None:   # days は日数（正午）か、時刻つきの日時
                when = days if isinstance(days, str) else f"{ago(days)}T12:00:00"
                env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
            r = subprocess.run(["git", "-c", "user.name=selftest", "-c", "user.email=selftest@example.invalid", "-c", "commit.gpgsign=false",
                                *args], cwd=repo, env=env, capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(f"git {args[0]}: {r.stderr[:300]}")
            return r.stdout.strip()

        def put(name, t, d="説明です。", x=""):
            p = repo / f"{name}.html"
            p.parent.mkdir(exist_ok=True)
            p.write_text(PAGE.format(t=t, d=d, x=x), encoding="utf-8")

        def commit(subject, days):
            git("add", "-A")
            git("commit", "-qm", subject, days=days)
            return git("rev-parse", "HEAD")

        many = [f"column-m{i}" for i in range(1, 8)]
        names = ["column-a", "column-desc", "column-body", "column-num", "en/column-month", "column-lp", "column-auto", "column-hand",
                 "column-pr", "column-day", "column-merge", "column-old", "column-edge", "en/column-a", *many]
        git("init", "-q", "-b", "main")
        for n in names:
            put(n, f"{n} の題", x='<meta name="robots" content="noindex">' if n == "column-lp" else "")
        put("column-num", "一覧 189件 — 11月12日の版")
        put("en/column-month", "Prices in November 2026")
        commit("selftest: 90 日前の頁", 90)
        put("column-old", "古い変更")
        commit("seo: 40 日前の題", 40)

        # 14 日と 1 時間前＝git の数え方では凍結が明けている。台帳の行（日の単位）で数えると、今日いっぱい凍結が伸びる
        put("column-edge", "ちょうど凍結の境目")
        s_edge = commit("seo: 14 日前の題", (datetime.datetime.now() - datetime.timedelta(days=14, hours=1)).strftime("%Y-%m-%dT%H:%M:%S"))
        put("column-a", "新しい題 &amp; 語")
        put("en/column-a", "New title")
        s_a = commit("コラムの組み直し (#11)", 10)
        put("column-desc", "column-desc の題", d="説明を直した。")
        s_desc = commit("説明だけ", 9)
        p = repo / "column-body.html"
        p.write_text(p.read_text(encoding="utf-8").replace("本文です。", "本文を直した。").replace("図の題", "図の新しい題"), encoding="utf-8")
        put("column-num", "一覧 1,197件 — 12月7日の版")
        put("en/column-month", "Prices in December 2026")
        put("column-lp", "広告の頁の新しい題", x='<meta name="robots" content="noindex">')
        put("column-new", "足した頁")
        commit("本文・数字・月・広告の頁・足した頁", 8)
        put("column-new", "足した頁の題を直した")
        commit("足したばかりの頁の題", 7)
        put("column-auto", "自動の新しい題")
        commit("auto(seo): 題", 7)
        put("column-hand", "手で記帳した題")
        s_hand = commit("手で記帳した変更", 6)
        put("column-pr", "PR 番号で記帳した題")
        commit("手で記帳した変更 (#22)", 6)
        put("column-day", "日付で記帳した題")
        commit("手で記帳した変更（commit の欄は空）", 5)
        git("checkout", "-qb", "side")
        put("column-merge", "枝で替えた題")
        commit("枝のコミット", 5)
        git("checkout", "-q", "main")
        git("merge", "-q", "--no-ff", "side", "-m", "Merge pull request #33 from x/side\n\n枝の PR の題", days=4)
        s_merge = git("rev-parse", "HEAD")
        for n in many:
            put(n, f"{n} を直した")
        s_many = commit("7 頁を直した (#44)", 3)
        git("update-ref", "refs/remotes/origin/main", "HEAD")

        for n in range(1, 60):
            pages = [{"page": f"/{m}", "clicks": i, "impressions": 100, "position": 5.0} for i, m in enumerate(many)]
            pages.append({"page": "/column-a", "clicks": 9, "impressions": 100, "position": 3.0})
            (ledger / "gsc" / f"{ago(n)}.json").write_text(json.dumps(
                {"totals": {"clicks": 1, "impressions": 1, "position": 1.0}, "pages": pages, "query_page": []}), encoding="utf-8")
        hand = [{"id": "h1", "date": ago(6), "source": "manual", "class": "title", "commit": s_hand[:10], "pages": ["/column-hand"]},
                {"id": "h2", "date": ago(5), "source": "manual", "class": "title", "commit": "", "pr": 22, "pages": ["/column-pr"]},
                {"id": "h3", "date": ago(5), "source": "manual", "class": "title", "commit": "", "pages": ["/column-day"]},
                # 足した頁の行が同じコミットを指していても、同じコミットで題を替えたほかの頁は拾う
                {"id": "new-x", "date": ago(10), "source": "manual-auto", "class": "new-column", "commit": s_a, "pages": ["/column-x"]}]
        chg = ledger / "ledger" / "changes.jsonl"
        chg.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in hand), encoding="utf-8")

        import build_brief as bb   # noqa: PLC0415 — 置き場の環境変数を入れてから読む
        import guard_diff as gd    # noqa: PLC0415
        import fixable_pages as fp  # noqa: PLC0415
        import measure_changes as mc  # noqa: PLC0415
        import register_title_changes as rt  # noqa: PLC0415

        def ledger_rows():
            return [json.loads(l) for l in chg.read_text(encoding="utf-8").splitlines()]
        cd0 = bb.cooldown_pages(strict=True)

        tool = [sys.executable, str(HERE / "register_title_changes.py")]
        r = subprocess.run(tool, capture_output=True, text=True)
        check("既定は読むだけ（台帳は増えない・足す行は出す）", r.returncode == 0 and len(ledger_rows()) == 4 and "title-" + s_a[:8] in r.stdout,
              r.stdout + r.stderr)
        r = subprocess.run(tool + ["--write"], capture_output=True, text=True)
        new = ledger_rows()[4:]
        by = {e["id"]: e for e in new}
        want = {f"title-{s_edge[:8]}-column-edge", f"title-{s_a[:8]}", f"title-{s_desc[:8]}-column-desc", f"title-{s_merge[:8]}-column-merge",
                f"title-{s_many[:8]}", *(f"title-{s_many[:8]}-column-m{i}" for i in (3, 4, 5, 6, 7))}
        check("拾う行と拾わない行（本文だけ・数字だけ・月の名前だけ・noindex・足した頁・自動の公開・記帳済み・28 日より前は無い）",
              r.returncode == 0 and set(by) == want, sorted(set(by) ^ want) or r.stderr)
        a = by.get(f"title-{s_a[:8]}", {})
        check("1 コミット 1 行: 2 頁を並べ、クリックの多い頁の 前の題 → 新しい題 を書く（同じコミットの新規の行に消されない）",
              a.get("pages") == ["/column-a", "/en/column-a"] and "題: column-a の題 → 新しい題 & 語" in a.get("summary", ""), a)
        check("形: 日付はコミットの日・source・class・check_days・commit・PR・before（28 日の合計）",
              (a.get("date"), a.get("source"), a.get("class"), a.get("check_days"), a.get("commit"), a.get("pr"), a.get("measured"))
              == (ago(10), "manual-auto", "title", [14, 28], s_a, 11, {})
              and a["before"]["/column-a"]["clicks"] == 9 * 28 and a["before"]["/en/column-a"] is None, a)
        check("説明だけの変更は「説明:」と書く", by.get(f"title-{s_desc[:8]}-column-desc", {}).get("summary") == "説明: 説明です。 → 説明を直した。")
        g = by.get(f"title-{s_merge[:8]}-column-merge", {})
        check("PR のマージ: 日付はマージの日・PR 番号・件名は PR の題", (g.get("date"), g.get("pr"), g.get("rationale")) == (ago(4), 33, "枝の PR の題"), g)
        check("6 頁以上: まとめの行は全部の頁・別の行はクリックの多い 5 頁だけ", len(by.get(f"title-{s_many[:8]}", {}).get("pages", [])) == 7)
        r = subprocess.run(tool + ["--write"], capture_output=True, text=True)
        check("2 回流しても増えない", r.returncode == 0 and len(ledger_rows()) == 4 + len(want) and "0 行" in r.stdout, r.stdout)
        check("凍結は伸びない（足す前と後で同じ頁・同じ日）", bb.cooldown_pages(strict=True) == cd0 and "/column-edge" not in cd0,
              set(bb.cooldown_pages(strict=True)) ^ set(cd0))
        check("数が取れない時は、まとめの 1 行だけ", all("-" not in e["id"][len("title-"):] for e in _no_gsc(rt, s_many)))

        # 効果測定: 20 日前の変更（窓がそろう）は前後比較で worse になり、ブリーフの表に出る。未判定の行は件数だけ
        for n in range(0, 40):
            clicks = 1 if n < 20 else 10
            (ledger / "gsc" / f"{ago(n)}.json").write_text(json.dumps(
                {"totals": {"clicks": clicks, "impressions": 100, "position": 5.0}, "query_page": [],
                 "pages": [{"page": "/column-a", "clicks": clicks, "impressions": 100, "position": 5.0}]}), encoding="utf-8")
        row = dict(a, id="title-worse-column-a", date=ago(20), pages=["/column-a"], measured={})
        chg.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in [row, by[f"title-{s_desc[:8]}-column-desc"]]), encoding="utf-8")
        got = mc.run()
        check("効果測定: class=title の行は前後比較（ramp でない）で判定する",
              [(x["id"], x["check"], x["verdict"], x.get("mode")) for x in got] == [("title-worse-column-a", 14, "worse", None)], got)
        text = bb.render()
        check("ブリーフ 8 節: worse の行だけ表に出し、残りは件数・新規ページの件数に混ぜない",
              "| title-worse-column-a |" in text and f"| title-{s_desc[:8]}" not in text and "自動記帳（register_title_changes.py" in text
              and "新規ページの自動記帳" not in text)

        # 直せる頁: 凍結していない頁が在れば数え、全部凍結なら 0 と明ける日・台帳が無ければ例外
        c = fp.count()
        check("直せる頁: 凍結中の頁と触らない頁を除いて数える", "/column-old" in c["free"] and "/column-a" not in c["free"] and c["next"] is None, c)
        chg.write_text(json.dumps({"id": "z", "date": ago(3), "class": "body", "source": "manual", "pages": list(gd.editable_pages())}) + "\n",
                       encoding="utf-8")
        c = fp.count()
        check("直せる頁が 0: 明ける日は、いちばん古い変更の日＋15 日", c["free"] == [] and c["next"] == str(TODAY + datetime.timedelta(days=5)), c)
        for f in ("privacy.html", "en/privacy.html", "zh-privacy.html", "market-data.html", "en/market-data.html"):
            check(f"触らない頁に数えない: {f}", gd.forbidden_file(f))
        shutil.rmtree(ledger / "ledger")
        r = subprocess.run([sys.executable, str(HERE / "fixable_pages.py")], capture_output=True, text=True)
        check("数えられない: 0 と言わずに 1 で終わる", r.returncode == 1 and r.stdout == "" and "数えられない" in r.stderr, r.stdout + r.stderr)

        bad = [x for x in results if not x[0]]
        for ok_, name, tail in results:
            print(f"{'ok  ' if ok_ else 'FAIL'} {name}" + (f" — {tail}" if tail and not ok_ else ""))
        print(f"\n{len(results) - len(bad)}/{len(results)} 通過（一時ディレクトリ {tmp}{'・残す' if keep or bad else ''}）")
        keep = keep or bool(bad)
        return 1 if bad else 0
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


def _no_gsc(rt, sha) -> list:
    """GSC の台帳が無い時に、7 頁のコミットから作る行。"""
    real, entries = rt._gsc_day, rt.read_jsonl
    rt._gsc_day, rt.read_jsonl = (lambda day: None), (lambda path: [])
    rt.before_pages.cache_clear()
    try:
        rows = [e for e in rt.plan() if e["commit"] == sha]
    finally:
        rt._gsc_day, rt.read_jsonl = real, entries
        rt.before_pages.cache_clear()
    return rows or [{"id": "title-x-無い"}]


if __name__ == "__main__":
    raise SystemExit(main())
