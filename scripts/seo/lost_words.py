#!/usr/bin/env python3
"""題（<title>）と説明（meta description）を書き直した時に、検索で表示の在る語が落ちていないかを見る。読むだけ。

    python3 scripts/seo/lost_words.py                     # PR を出す前: origin/main から分かれた所 → 手元のファイル
    python3 scripts/seo/lost_words.py --strict            # 落ちた語が在れば rc 1
    python3 scripts/seo/lost_words.py --published         # 公開した分: 56 日前の origin/main → 今の origin/main（毎朝の収集が同じ物を見る）

2026-12-26 新設。12/19 に題から検索の語が落ちた頁が、クリックの減った後まで見つからなかった。register_title_changes.py は「替えた」を
記帳するだけなので、「何が落ちたか」をここで見る。

  落ちた語  その頁に検索で来ている語のうち、前の題か説明に字が在り、今はどちらにも無い所（2字から。ひらがなだけの所は数えない）。
            「サイエンスエックス」で探した語は見ない。語は切り分けず、検索の語と文を字で突き合わせる（「蓄電所騒音」→「蓄電所の騒音」は落ちたに数えない）
  題だけ    題からは落ちたが説明には残る語。表示が多い時（TITLE_MIN 以上）だけ出す
  数        その頁×検索語の直近 56 日の表示・クリック（Drive の台帳 gsc/）。同じ所が落ちた検索語の分を足し、MIN_IMPR に届かない物は出さない
  直した時  前と今の2点を比べるので、語を戻せば次の朝に消える
  数は Drive の台帳から読むだけで、公開リポジトリには書かない（PR の本文・コミットにも検索の数を写さない）。
"""
from __future__ import annotations  # launchd の python3 は 3.9
import argparse
import os
import re
import subprocess
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import LEDGER, file_to_url, head_texts, jload, path_of  # noqa: E402
import newpages as npg  # noqa: E402

DAYS = 56          # 検索の数を足す日数。公開した分を比べる幅も同じ
MIN_IMPR = 30      # 題と説明の両方から落ちた所
TITLE_MIN = 100    # 題だけから落ちた所
_LATIN = re.compile(r"[a-z0-9]+(?:[.+\-/][a-z0-9]+)*")
_STOP = {"a", "an", "and", "are", "as", "at", "by", "for", "from", "how", "in", "is", "it", "of", "on", "or", "the", "to", "vs", "what", "with"}
_NAME = re.compile(r"サイエンスエックス|science ?x")   # 会社の名前で探した人の語は、題の書き方で決まらない
_KANA_ONLY = re.compile(r"^[\u3040-\u309fー]+$")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s or "").lower()).strip()


def covered(q: str, text: str) -> set:
    """検索の語 q の字のうち、text に在る所の位置。英数字は1語まるごと、日本語・中国語は2字以上つづけて在る所。"""
    out = set()
    words = set(_LATIN.findall(text))
    i = 0
    while i < len(q):
        m = _LATIN.match(q, i)
        if m:
            if m.group(0) in words:
                out.update(range(i, m.end()))
            i = m.end()
            continue
        j = i
        while j < len(q) and not _LATIN.match(q, j) and q[j] != " " and q[i:j + 1] in text:
            j += 1
        if j - i >= 2:
            out.update(range(i, j))
            i = j
        else:
            i += 1
    return out


def lost(q: str, old: str, new: str) -> list:
    """q のうち old に在って new に無い所（続きの字ごと）。"""
    q = norm(q)
    if _NAME.search(q):
        return []
    old, new = norm(old), norm(new)
    had = covered(q, old)
    gone = sorted(had - covered(q, new))
    runs, cur = [], []
    for i in gone:
        if cur and i != cur[-1] + 1:
            runs.append(cur)
            cur = []
        cur.append(i)
    runs += [cur] if cur else []
    parts = []
    for r in runs:
        if _KANA_ONLY.match(q[r[0]:r[-1] + 1]):   # 「マーチャントとは」→「マーチャントと…」は「は」が切れただけ。語は落ちていない
            continue
        i = r[0]
        while r[-1] + 1 - i < 3 and len(r) == 1 and i - 1 in had and q[i - 1] != " ":   # 「蓄電池」→「蓄電所」は「池」だけが残るので、前の字から戻して語にする
            i -= 1
        p = q[i:r[-1] + 1].strip()
        if len(p) >= 2 and p not in _STOP and not _KANA_ONLY.match(p) and (len(r) > 1 or p not in new):
            parts.append(p)
    return parts


def queries(pages: set, days: int = DAYS) -> dict:
    """{頁: {検索語: [表示, クリック]}}。台帳が無ければ空。"""
    out: dict = {}
    for f in sorted((LEDGER / "gsc").glob("????-??-??.json"))[-days:]:
        for r in (jload(f) or {}).get("query_page", []):
            if r["page"] in pages:
                v = out.setdefault(r["page"], {}).setdefault(r["query"], [0, 0])
                v[0] += r["impressions"]
                v[1] += r["clicks"]
    return out


def compare(changes: list, qs: dict) -> list:
    """changes: [{page, old: (題, 説明), new: (題, 説明)}] → [{page, word, where, impressions, clicks, queries}]。表示の多い順。"""
    rows: dict = {}
    for c in changes:
        for q, (imp, clk) in qs.get(c["page"], {}).items():
            both = lost(q, " ".join(c["old"]), " ".join(c["new"]))
            title = [w for w in lost(q, c["old"][0], c["new"][0]) if w not in both]
            for where, ws in (("題と説明", both), ("題だけ", title)):
                for w in set(ws):
                    r = rows.setdefault((c["page"], where, w), {"page": c["page"], "word": w, "where": where, "impressions": 0, "clicks": 0,
                                                               "queries": [], "old": c["old"][0], "new": c["new"][0]})
                    r["impressions"] += imp
                    r["clicks"] += clk
                    r["queries"].append((imp, q))
    out = [r for r in rows.values() if r["impressions"] >= (MIN_IMPR if r["where"] == "題と説明" else TITLE_MIN)]
    for r in out:
        r["queries"] = [q for _, q in sorted(r["queries"], reverse=True)[:3]]
    return sorted(out, key=lambda r: (r["where"] != "題と説明", -r["impressions"], r["page"], r["word"]))


def _show(refs: list) -> dict:
    """{ref:path: 中身}（git cat-file を1回だけ起こす）。無い物は入らない。"""
    p = subprocess.run(["git", "cat-file", "--batch"], cwd=npg.REPO, input="".join(r + "\n" for r in refs).encode(), capture_output=True, timeout=300)
    out, buf, i = {}, p.stdout, 0
    for r in refs:
        j = buf.index(b"\n", i)
        head = buf[i:j].decode().split()
        i = j + 1
        if head[-1] == "missing":
            continue
        n = int(head[2])
        out[r] = buf[i:i + n].decode("utf-8", "replace")
        i += n + 1
    return out


def changed(old_ref: str, new_ref: str = "") -> list:
    """old_ref → new_ref（空なら手元のファイル）で題か説明が変わった頁。"""
    files = [f for f in npg.git("diff", "--name-only", "--no-renames", "--diff-filter=M", old_ref, *([new_ref] if new_ref else []), "--", "*.html").splitlines()
             if file_to_url(f) and f not in npg.NOT_PAGE_FILES]
    a = _show([f"{old_ref}:{f}" for f in files])
    b = _show([f"{new_ref}:{f}" for f in files]) if new_ref else {f":{f}": open(os.path.join(npg.REPO, f), encoding="utf-8").read() for f in files}
    out = []
    for f in files:
        x, y = head_texts(a.get(f"{old_ref}:{f}", "")), head_texts(b.get(f"{new_ref}:{f}", ""))
        if x[0] and "noindex" not in y[2] and x[:2] != y[:2]:
            out.append({"page": path_of(file_to_url(f)), "old": x[:2], "new": y[:2]})
    return out


def published(days: int = DAYS) -> list:
    """days 日前の本番の枝 → 今の本番の枝。"""
    base = npg.git("rev-list", "-1", "--first-parent", f"--before={days}.days", npg.ref()).strip()
    if not base:
        return []
    ch = changed(base, npg.ref())
    return compare(ch, queries({c["page"] for c in ch}))


def line(r: dict) -> str:
    return (f"{r['page']}: 「{r['word']}」が{'題と説明から消えた' if r['where'] == '題と説明' else '題から消えた・説明には残る'}（{DAYS}日の表示 {r['impressions']}・クリック {r['clicks']}・検索語 {'／'.join(r['queries'])}）"
            f" 今の題: {r['new']}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--published", action="store_true", help="手元でなく、公開した分を見る")
    ap.add_argument("--base", default="", help="比べる元（既定は origin/main と分かれた所）")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    if not list((LEDGER / "gsc").glob("*.json")):
        print(f"検索の台帳が無い（{LEDGER / 'gsc'}）。見ていない", file=sys.stderr)
        return 2
    if a.published:
        rows, n = published(), None
    else:
        base = a.base or npg.git("merge-base", "HEAD", npg.ref()).strip()
        ch = changed(base)
        rows, n = compare(ch, queries({c["page"] for c in ch})), len(ch)
    for r in rows:
        print("⚠️ " + line(r))
    print(f"検索の語が落ちた所: {len(rows)}" + (f"（題か説明を替えた頁 {n}）" if n is not None else ""))
    return 1 if rows and a.strict else 0


if __name__ == "__main__":
    raise SystemExit(main())
