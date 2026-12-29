#!/usr/bin/env python3
"""lost_words.py の自己検査。合成の git と台帳を一時フォルダに作る（ネット・本物の台帳は使わない）。

    python3 scripts/seo/selftest_lost_words.py
"""
import datetime
import json
import os
import pathlib
import subprocess
import sys
import tempfile


def main() -> int:
    TMP = pathlib.Path(tempfile.mkdtemp(prefix="scix-lost-"))
    REPO, LEDGER = TMP / "repo", TMP / "ledger"
    os.environ.update(SCIX_WEB_REPO=str(REPO), SCIX_WEB_LEDGER=str(LEDGER), SCIX_WEB_REF="main")
    HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, HERE)
    NG = []

    def ok(cond, what):
        print(("ok   " if cond else "NG   ") + what)
        if not cond:
            NG.append(what)

    def git(*a, day=0):
        t = (datetime.datetime.now() - datetime.timedelta(days=day)).strftime("%Y-%m-%dT%H:%M:%S")
        env = {**os.environ, "GIT_AUTHOR_DATE": t, "GIT_COMMITTER_DATE": t, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=REPO, env=env, check=True, capture_output=True)

    def put(name, title, desc="", head=""):
        (REPO / name).write_text(f'<html><head><title>{title}</title><meta name="description" content="{desc}">{head}</head><body>本文</body></html>', encoding="utf-8")

    REPO.mkdir()
    (LEDGER / "gsc").mkdir(parents=True)
    git("init", "-q", "-b", "main")
    put("column-noise.html", "系統用蓄電池の騒音トラブル", "夜の音")
    put("column-cap.html", "上限価格の推移", "約定の値段")
    put("column-fee.html", "手数料の相場", "率の決まり")
    put("en/column-x.html" if (REPO / "en").mkdir() is None else "", "Battery storage market in Japan", "Rules and prices")
    git("add", "-A")
    git("commit", "-qm", "前", day=90)
    put("column-noise.html", "蓄電所の騒音トラブル", "夜の音")                      # 「系統用」「蓄電池」が両方から落ちた
    put("column-cap.html", "上限の推移", "価格と約定の値段")                          # 「価格」は説明に残る＝題だけ
    put("column-fee.html", "手数料は、いくらか", "率の決まり")                        # 落ちた語はあるが表示が少ない
    git("commit", "-qam", "後", day=10)

    day = datetime.date.today() - datetime.timedelta(days=3)
    rows = [("系統用蓄電池 騒音", "/column-noise", 100, 9), ("蓄電池 騒音", "/column-noise", 50, 4), ("サイエンスエックス 蓄電池", "/column-noise", 500, 90),
            ("上限 価格", "/column-cap", 300, 5), ("手数料 相場", "/column-fee", 5, 0), ("battery and storage market", "/en/column-x", 60, 1)]
    (LEDGER / "gsc" / f"{day}.json").write_text(json.dumps({"query_page": [{"query": q, "page": p, "impressions": i, "clicks": c} for q, p, i, c in rows]}))

    import lost_words as w  # noqa: E402

    ok(w.lost("系統用蓄電池 騒音", "系統用蓄電池の騒音", "蓄電所の騒音") == ["系統用", "蓄電池"], "前に在って今は無い所を、続きの字ごとに出す")
    ok(w.lost("蓄電所騒音", "蓄電所騒音の話", "蓄電所の騒音") == [], "間に「の」が入っただけは、落ちたに数えない")
    ok(w.lost("ＪＣ－ＳＴＡＲ とは", "JC-STAR とは", "jc-star の話") == [], "全角・大文字の違いは数えない（ひらがなだけの所も）")
    ok(w.lost("マーチャントとは", "マーチャントとは", "マーチャント（merchant）とは｜フルマーチャントと蓄電池") == [], "語の終わりの「は」だけが切れた時は、落ちたに数えない")
    ok(w.lost("jepx eprx", "JEPX と EPRX", "EPRX とは") == ["jepx"] and w.lost("bess", "BESS Japan", "Bessemer") == ["bess"], "英数字は1語まるごとで見る")
    ok(w.lost("騒音 規制", "騒音の話", "音の話") == ["騒音"], "前から無い語は出さない")

    got = w.published()
    print("\n".join(w.line(r) for r in got))
    key = {(r["page"], r["word"], r["where"]): (r["impressions"], r["clicks"]) for r in got}
    ok(key.get(("/column-noise", "系統用", "題と説明")) == (100, 9) and key.get(("/column-noise", "蓄電池", "題と説明")) == (150, 13), "公開した分: 両方から落ちた語と、その語で来た検索の数")
    ok(key.get(("/column-cap", "価格", "題だけ")) == (300, 5), "説明には残る語は「題だけ」で出す")
    ok(not any(p == "/column-fee" for p, _, _ in key), "表示の少ない語は出さない")
    ok(got[0]["where"] == "題と説明" and got[0]["impressions"] == 150, "両方から落ちた物・表示の多い物が先")

    put("en/column-x.html", "Battery storage in Japan", "Rules")
    r = subprocess.run([sys.executable, os.path.join(HERE, "lost_words.py"), "--strict"], capture_output=True, text=True, env=os.environ)
    print(r.stdout, r.stderr)
    ok(r.returncode == 1 and "/en/column-x: 「market」が題と説明から消えた" in r.stdout and "「and」" not in r.stdout and "column-noise" not in r.stdout,
       "PR の前: まだコミットしていない手元の直しだけを見る（英語のつなぎの語は数えない）")
    put("column-noise.html", "系統用蓄電池・蓄電所の騒音トラブル", "夜の音")
    git("commit", "-qam", "戻す")
    ok(not any(x["page"] == "/column-noise" for x in w.published()), "語を戻したら消える")
    os.environ["SCIX_WEB_LEDGER"] = str(TMP / "none")
    r = subprocess.run([sys.executable, os.path.join(HERE, "lost_words.py")], capture_output=True, text=True, env=os.environ)
    ok(r.returncode == 2 and "見ていない" in r.stderr, "台帳が無い時は「0」と言わず、見ていないと言う")
    print(f"\n{'NG ' + str(len(NG)) if NG else 'ok'}: 題と説明から落ちた語の自己検査")
    return 1 if NG else 0


if __name__ == "__main__":
    raise SystemExit(main())
