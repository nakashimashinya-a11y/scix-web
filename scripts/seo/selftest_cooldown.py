#!/usr/bin/env python3
"""14 日の凍結（O16-37）の数え方を、合成の git リポジトリで確かめる（2026-12-16）。

    python3 scripts/seo/selftest_cooldown.py        # 0=全部通った（--keep で一時ディレクトリを残す）

数え方は build_brief.cooldown_pages（公開前の検査 guard_diff.py も同じ関数を呼ぶ）: 直近 14 日のコミットは、その頁だけの中身
（common.page_own_content）が変わったときだけ数える。変更台帳の変更は中身を見ずに全部数える。
確かめること:
  - 共通の部品だけの差（下の帯・パンくず・全頁共通の区画・同期の区画・CSS・script・<head> のほかの行・class・空白）＝凍結しない
  - title・description・本文の文字・見出しの印・リンクの行き先・画像・dateModified・頁ごとの区画（よくある質問）の差＝凍結する
  - 足したファイル＝凍結する／chore( のコミット・15 日より前のコミット＝凍結しない／マージがあっても数え方が崩れない
  - 変更台帳に載った頁＝git に差が無くても凍結する（14 日を過ぎた行は外れる）
  - 一斉の言い替え（1 つのコミットで 20 頁以上）＝凍結しない。同じコミットでも題・説明・canonical・robots・画像が違う頁、段落を足した・
    消した・書き直した頁、直しの多い頁、足した頁は凍結する。19 頁以下の小さい直しは今までどおり凍結する
  - git の履歴を読めない・blob を読めない: strict=True は例外、ブリーフ用（strict=False）は落とさない（blob は変えた側に数える）
  - 検査（guard_diff.cooldown_problems）も同じ数え方: 下の帯だけ変わった頁は止めず、題を変えた頁は止める
本物には触らない: リポジトリと台帳は一時ディレクトリ。python3 は呼んだもの（launchd の 3.9 でも走る形）。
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
<html lang="ja">
<head>
<!-- Google Analytics（selftest） -->
<meta charset="utf-8">
<title>selftest の頁 {n}｜サイエンスエックス</title>
<meta name="description" content="selftest の頁 {n} の説明。">
<link rel="canonical" href="https://www.scix.co.jp/{n}">
<link rel="alternate" hreflang="ja" href="https://www.scix.co.jp/{n}">
<meta property="og:title" content="selftest の頁 {n}">
<style>.a{{color:#123}}</style>
<script type="application/ld+json">{{"@type":"Article","headline":"selftest の頁 {n}","datePublished":"2026-01-01","dateModified":"2026-01-02"}}</script>
</head>
<body>
<nav data-scix-breadcrumb aria-label="breadcrumb"><a href="/">トップ</a> › <a href="/knowledge">ナレッジ</a> › selftest の頁 {n}</nav>
<main class="article">
<h1>selftest の頁 {n}</h1>
<!-- scix-summary:begin -->
<div class="sum3"><p>頁 {n} の要点です。</p></div>
<!-- scix-summary:end -->
<p class="lead">本文の段落です。蓄電所の話をします。</p>
<p>ここが本文の二段落目です。<a href="/column-grid">接続の話</a>へ。</p>
<figure><img src="/img/selftest/{n}.png" alt="図 {n}" width="320" height="200"></figure>
<!-- scix-faq:begin -->
<div class="faq-item"><h3>よくある質問 {n}</h3><p>答えです。</p></div>
<!-- scix-faq:end -->
<p class="count">全<!--S:count-->12<!--/S:count-->件</p>
<!-- scix-entrances:begin -->
<div class="entr"><p>この話題に近い入口</p><a href="https://dealroom.scix.co.jp/">蓄電所マーケット</a></div>
<!-- scix-entrances:end -->
</main>
<script>var x = 1;</script>
<footer class="scix-footer">
  <div class="scix-footer-nav">
    <a href="/company">会社案内</a>
    <!-- scix-ft-dest:begin -->
    <a href="/research/flash">市場ノート 見通し</a>
    <!-- scix-ft-dest:end -->
  </div>
</footer>
</body>
</html>
"""


# 一斉の直しの試験の頁: 本文を長くする（3% の中に 1 段落が収まる長さ＝一続きの字の線が効くことを確かめる）
FILLER = "".join(f"<p>系統につなぐ蓄電所の手続きと費用の話を{i}番目の段で順に書きます。</p>\n" for i in range(90))
LONG = "この段は書き直しや削除の試験に使う段で、蓄電所を建てる前に確かめる土地と連系と資金の三つを順に述べています。"
BULK = PAGE.replace("<!-- scix-faq:begin -->", "<p>この頁は段を追って読む頁です。</p>\n<p>" + LONG + "</p>\n" + FILLER.replace("{", "{{").replace("}", "}}")
                    + "<!-- scix-faq:begin -->")


def reword(s: str) -> str:
    """言い替えだけ: 本文の「頁」を「ページ」に、「段を追って」を「段階を追って」に（<head> は変えない）。"""
    head, body = s.split("<body>", 1)
    return head + "<body>" + body.replace("この頁は段を追って読む頁です。", "このページは段階を追って読むページです。").replace("頁 ", "ページ ")


def run(args, cwd, env=None, check=False):
    r = subprocess.run([str(a) for a in args], cwd=str(cwd), capture_output=True, text=True, errors="replace", env=env)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, args))}: {r.stderr[:400]}")
    return r


def check(name, ok, tail=""):
    results.append((bool(ok), name, str(tail)[:200]))


def main() -> int:
    keep = "--keep" in sys.argv
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="scix-cooldown-selftest-"))
    try:
        repo, ledger = tmp / "repo", tmp / "ledger"
        repo.mkdir()
        (ledger / "ledger").mkdir(parents=True)
        os.environ["SCIX_WEB_REPO"] = str(repo)
        os.environ["SCIX_WEB_LEDGER"] = str(ledger)
        sys.path.insert(0, str(HERE))
        import build_brief as bb   # noqa: PLC0415 — 置き場の環境変数を入れてから読む
        import common              # noqa: PLC0415
        import guard_diff as gd    # noqa: PLC0415
        bb.REPO = repo
        bb.LEDGER = ledger
        gd.REPO = repo

        def git(*args, days_ago=None, check_=True):
            env = dict(os.environ)
            if days_ago is not None:
                when = (datetime.datetime.now() - datetime.timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%S")
                env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
            return run(["git", "-c", "user.name=selftest", "-c", "user.email=selftest@example.invalid", "-c", "commit.gpgsign=false", *args],
                       repo, env=env, check=check_).stdout.strip()

        names = ["footer", "shared", "title", "desc", "body", "heading", "href", "img", "modified", "faq", "chore", "old",
                 "ledger", "ledger-old", "merge-side", "untouched", "lang", "cache"]
        plain = [f"bulk-{i:02d}" for i in range(20)]
        special = ["bulk-title", "bulk-desc", "bulk-canon", "bulk-robots", "bulk-para", "bulk-rewrite", "bulk-cut", "bulk-many",
                   "bulk-img", "bulk-imgver"]
        small = [f"small-{i:02d}" for i in range(19)]
        edge = [f"edge-{i:02d}" for i in range(20)]
        git("init", "-q", "-b", "main")
        for n in names:
            (repo / f"column-{n}.html").write_text(PAGE.format(n=n), encoding="utf-8")
        for n in plain + special + small + edge:
            (repo / f"column-{n}.html").write_text(BULK.format(n=n), encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", "selftest: 30 日前の中身", days_ago=30)
        # 15 日前のコミット（凍結の窓の外）。git log --since は、親より古い日付のコミットの先祖をたどらない＝日付は古い順に積む
        p_old = repo / "column-old.html"
        p_old.write_text(p_old.read_text(encoding="utf-8").replace("ここが本文の二段落目です。", "ここが本文の二段落目です（古い）。", 1), encoding="utf-8")
        git("commit", "-qam", "fix: 15 日前の本文", days_ago=15)

        def edit(n, a, b, subject, days_ago=2):
            p = repo / f"column-{n}.html"
            s = p.read_text(encoding="utf-8")
            assert a in s, f"{n}: {a!r} が無い"
            p.write_text(s.replace(a, b, 1), encoding="utf-8")
            git("commit", "-qam", subject, days_ago=days_ago)

        # 共通の部品だけの差（凍結しない）
        edit("footer", "<!-- scix-ft-dest:end -->", '<a href="https://dealroom.scix.co.jp/benchmark">管区ごとの稼ぎ</a>\n    <!-- scix-ft-dest:end -->',
             "feat(footer): 下の帯に 1 行")
        edit("footer", '<a href="/company">会社案内</a>', '<a href="/company">会社案内</a>\n    <a href="/glossary">用語集</a>', "feat(footer): 下の帯の外側に 1 行")
        p = repo / "column-shared.html"
        s = p.read_text(encoding="utf-8")
        s = (s.replace("› <a href=\"/knowledge\">ナレッジ</a>", "› <a href=\"/knowledge\">ナレッジ</a> › <a href=\"/guide\">柱</a>")
              .replace("この話題に近い入口", "この話題に近い入口（新しい札）")
              .replace("<!--S:count-->12<!--/S:count-->", "<!--S:count-->13<!--/S:count-->")
              .replace(".a{color:#123}", ".a{color:#456}").replace("var x = 1;", "var x = 2;")
              .replace("<!-- Google Analytics（selftest） -->", "<!-- Google Analytics（selftest・新） -->\n<script>gtag()</script>")
              .replace('hreflang="ja"', 'hreflang="ja-JP"').replace('content="selftest の頁 shared"', 'content="selftest の頁 shared（og）"')
              .replace('<p class="lead">', '<p class="lead lead-big">').replace("</h1>\n", "</h1>\n\n    "))
        p.write_text(s, encoding="utf-8")
        git("commit", "-qam", "fix(site): 共通の部品・CSS・script・<head> のほかの行・class・空白だけ")
        # その頁だけの中身の差（凍結する）
        edit("title", "<title>selftest の頁 title｜", "<title>selftest の頁 title を直した｜", "seo: 題")
        edit("desc", "selftest の頁 desc の説明。", "selftest の頁 desc の説明を直した。", "seo: 説明")
        edit("body", "ここが本文の二段落目です。", "ここが本文の二段落目です。一文足しました。", "fix: 本文")
        edit("heading", '<p class="lead">本文の段落です。蓄電所の話をします。</p>', "<h2>本文の段落です。蓄電所の話をします。</h2>", "fix: 段落を見出しに")
        edit("href", '<a href="/column-grid">', '<a href="/column-grid-rules">', "fix: 本文のリンクの行き先")
        edit("img", '/img/selftest/img.png', '/img/selftest/img-2.png', "fix: 図の差し替え")
        edit("modified", '"dateModified":"2026-01-02"', '"dateModified":"2026-12-01"', "fix: 更新日だけ（書いた人が更新の印を上げた）")
        edit("faq", "<p>答えです。</p>", "<p>答えを直しました。</p>", "fix: よくある質問（頁ごとの区画）")
        (repo / "column-added.html").write_text(PAGE.format(n="added"), encoding="utf-8")
        git("add", "column-added.html")
        git("commit", "-qm", "feat: 頁を足した")
        # 数えないコミット
        edit("chore", "ここが本文の二段落目です。", "ここが本文の二段落目です（同期）。", "chore(projects): 同期")
        # マージ: 枝で下の帯だけ・本線で別の頁の本文。マージのコミットがあっても数え方が崩れない
        git("checkout", "-qb", "side")
        edit("merge-side", "<!-- scix-ft-dest:end -->", '<a href="/x">x</a>\n    <!-- scix-ft-dest:end -->', "feat(footer): 枝で下の帯", days_ago=3)
        git("checkout", "-q", "main")
        edit("lang", "ここが本文の二段落目です。", "ここが本文の二段落目です（本線）。", "fix: 本線の本文", days_ago=3)
        git("merge", "-q", "--no-ff", "side", "-m", "Merge branch side", days_ago=1)
        # 一斉の言い替え（20 頁以上の 1 コミット）。同じコミットの中で、中身を変えた頁だけが凍結に残る
        def rewrite(n, *pairs):
            p = repo / f"column-{n}.html"
            s = reword(p.read_text(encoding="utf-8"))
            for a, b in pairs:
                assert a in s, f"{n}: {a!r} が無い"
                s = s.replace(a, b)
            p.write_text(s, encoding="utf-8")

        for n in plain:
            rewrite(n)
        rewrite("bulk-title", ("<title>selftest の頁 bulk-title｜", "<title>selftest の頁 bulk-title｜短い"))
        rewrite("bulk-desc", ("selftest の頁 bulk-desc の説明。", "selftest の頁 bulk-desc の説明文。"))
        rewrite("bulk-canon", ('rel="canonical" href="https://www.scix.co.jp/bulk-canon"', 'rel="canonical" href="https://www.scix.co.jp/bulk-00"'))
        rewrite("bulk-robots", ('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex">'))
        rewrite("bulk-para", ("<!-- scix-faq:begin -->",
                              "<p>蓄電所を売る前には、土地の権利と電力会社の回答書の期限を先に確かめておくと、話が早く進みます。</p>\n<!-- scix-faq:begin -->"))
        rewrite("bulk-rewrite", (LONG, "別の話に差し替えます。買う人は、引き渡しの後に誰が運用し、故障の時にどの会社が駆けつけるかを契約の前に聞いてください。"))
        rewrite("bulk-cut", ("<p>" + LONG + "</p>\n", ""))
        rewrite("bulk-many", ("番目の段で順に", "個目の章で次々"))
        rewrite("bulk-img", ("/img/selftest/bulk-img.png", "/img/selftest/bulk-img-new.png"))
        rewrite("bulk-imgver", ("/img/selftest/bulk-imgver.png", "/img/selftest/bulk-imgver.png?v=2"))
        (repo / "column-bulk-added.html").write_text(PAGE.format(n="bulk-added"), encoding="utf-8")
        git("add", "column-bulk-added.html")
        git("commit", "-qam", "fix(site): 全頁の言い方をそろえる")
        for n in small:                       # 19 頁の同じ直し＝一斉に数えない
            rewrite(n)
        git("commit", "-qam", "fix(site): 19 頁の言い方")
        for n in edge:                        # ちょうど 20 頁＝一斉
            rewrite(n)
        git("commit", "-qam", "fix(site): 20 頁の言い方")

        # 変更台帳
        rows = [{"id": "auto-1", "date": str(TODAY - datetime.timedelta(days=3)), "class": "title", "source": "auto",
                 "pages": ["/column-ledger"], "summary": "selftest: 台帳の変更"},
                {"id": "auto-0", "date": str(TODAY - datetime.timedelta(days=20)), "class": "title", "source": "auto",
                 "pages": ["/column-ledger-old"], "summary": "selftest: 20 日前の台帳の変更"}]
        (ledger / "ledger" / "changes.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

        cd = bb.cooldown_pages(strict=True)
        frozen = set(cd)
        want_free = ["/column-footer", "/column-shared", "/column-chore", "/column-old", "/column-merge-side", "/column-untouched",
                     "/column-ledger-old"]
        want_frozen = ["/column-title", "/column-desc", "/column-body", "/column-heading", "/column-href", "/column-img",
                       "/column-modified", "/column-faq", "/column-added", "/column-lang", "/column-ledger"]
        for p in want_free:
            check(f"凍結しない: {p}", p not in frozen, cd.get(p))
        for p in want_frozen:
            check(f"凍結する: {p}", p in frozen, sorted(frozen))
        check("凍結の理由は、その頁を変えた新しいコミットの件名（題を変えた頁）",
              cd.get("/column-title", ("", ""))[1].startswith("seo: 題"), cd.get("/column-title"))
        check("凍結の理由: 台帳の行は台帳の日付と summary", cd.get("/column-ledger", ("", ""))[0] == rows[0]["date"], cd.get("/column-ledger"))
        for n in plain + ["bulk-imgver"] + edge:
            check(f"一斉の言い替えだけは凍結しない: /column-{n}", f"/column-{n}" not in frozen, cd.get(f"/column-{n}"))
        for n, why in (("title", "題"), ("desc", "説明"), ("canon", "canonical"), ("robots", "robots"), ("para", "段落を足した"),
                       ("rewrite", "段落を書き直した"), ("cut", "段落を消した"), ("many", "直しが本文の 3% を超える"), ("img", "画像"),
                       ("added", "足した頁")):
            check(f"一斉のコミットでも凍結する（{why}）: /column-bulk-{n}", f"/column-bulk-{n}" in frozen)
        for n in small:
            check(f"19 頁の直しは凍結する: /column-{n}", f"/column-{n}" in frozen)
        base_long = BULK.format(n="u")
        blocks = common.page_text_blocks(base_long)
        check("一斉の線の前提: 足した段落は本文の 3% の中に収まる長さ（一続きの字の線で止まる）", sum(map(len, blocks)) * bb.BULK_MAX_RATIO > 60,
              sum(map(len, blocks)))
        check("page_text_blocks: リンクの行き先・alt・下の帯は字に数えない",
              not any("column-grid" in x or "図u" in x or "会社案内" in x for x in blocks), [x for x in blocks if "図" in x])
        bulk_probs = gd.cooldown_problems([{"class": "title", "files": ["column-bulk-00.html", "column-bulk-para.html"],
                                            "pages": ["/column-bulk-00", "/column-bulk-para"]}],
                                          ["column-bulk-00.html", "column-bulk-para.html"], False, {})
        check("検査: 一斉の言い替えだけの頁は凍結で止めず、段落を足した頁は止める",
              not any(x.startswith("/column-bulk-00:") for x in bulk_probs) and any(x.startswith("/column-bulk-para:") for x in bulk_probs),
              bulk_probs)
        check("ブリーフ用（strict=False）も同じ結果", set(bb.cooldown_pages()) == frozen)
        check("構成レビュー用（structure=True）もハブ・トップ以外は同じ結果", set(bb.cooldown_pages(structure=True)) == frozen)

        # page_own_content: 下の帯の 1 行だけの差は同じ・本文の 1 字の差は違う（単体）
        base = PAGE.format(n="u")
        check("page_own_content: 下の帯の 1 行は数えない",
              common.page_own_content(base) == common.page_own_content(base.replace("</footer>", '<a href="/y">y</a></footer>')))
        check("page_own_content: 本文の 1 字は数える",
              common.page_own_content(base) != common.page_own_content(base.replace("蓄電所の話", "蓄電池の話")))
        no, linked = '<a class="c57x" href="/column-a">1-1</a>', '<a class="c57x" href="/column-a">1-1<span class="c57t">「題」</span></a>'
        check("page_own_content: 番号のリンクに機械が付けた題は数えない（行き先を替えれば数える）",
              common.page_own_content(base.replace("蓄電所の話", "蓄電所の話" + no)) == common.page_own_content(base.replace("蓄電所の話", "蓄電所の話" + linked))
              != common.page_own_content(base.replace("蓄電所の話", "蓄電所の話" + linked.replace("column-a", "column-b"))))
        check("page_own_content: 閉じていない共通の区画は外さない（迷う物は凍結する側）",
              common.page_own_content(base.replace("<!-- scix-entrances:end -->", "")) !=
              common.page_own_content(base.replace("<!-- scix-entrances:end -->", "").replace("この話題に近い入口", "別の入口")))

        # 検査（guard_diff）も同じ数え方: 下の帯だけ変わった頁は止めず、題を変えた頁は止める
        entries = [{"class": "title", "files": ["column-footer.html"], "pages": ["/column-footer"]},
                   {"class": "title", "files": ["column-title.html"], "pages": ["/column-title"]}]
        probs = gd.cooldown_problems(entries, ["column-footer.html", "column-title.html"], False, {})
        check("検査: 下の帯だけ変わった頁は凍結で止めない", not any(x.startswith("/column-footer:") for x in probs), probs)
        check("検査: 題を変えた頁は凍結で止める", any(x.startswith("/column-title: 14日以内に変えたページは変えない") for x in probs), probs)

        # blob を読めない: strict=True は例外・ブリーフ用は変えた側に数える
        real_read = bb._Blobs.read

        def broken(self, oid):
            raise RuntimeError("selftest: blob を読めない")
        bb._Blobs.read = broken
        try:
            try:
                bb.cooldown_pages(strict=True)
                raised = False
            except Exception:  # noqa: BLE001
                raised = True
            loose = bb.cooldown_pages()
        finally:
            bb._Blobs.read = real_read
        check("blob を読めない: strict=True は例外を上げる", raised)
        check("blob を読めない: ブリーフ用は落とさず、変えた側に数える（下の帯だけの頁も凍結）", "/column-footer" in loose, sorted(loose)[:5])

        # git の履歴を読めない: strict=True は例外・ブリーフ用は台帳だけ
        nogit = tmp / "not-a-repo"
        nogit.mkdir()
        bb.REPO = nogit
        try:
            try:
                bb.cooldown_pages(strict=True)
                raised = False
            except Exception:  # noqa: BLE001
                raised = True
            loose = bb.cooldown_pages()
        finally:
            bb.REPO = repo
        check("git を読めない: strict=True は例外を上げる", raised)
        check("git を読めない: ブリーフ用は落とさず、台帳の分だけ", set(loose) == {"/column-ledger"}, sorted(loose))

        bad = [x for x in results if not x[0]]
        for ok_, name, tail in results:
            print(f"{'ok  ' if ok_ else 'FAIL'} {name}" + (f" — {tail}" if tail and not ok_ else ""))
        print(f"\n{len(results) - len(bad)}/{len(results)} 通過（一時ディレクトリ {tmp}{'・残す' if keep or bad else ''}）")
        if bad:
            keep = True
        return 1 if bad else 0
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
