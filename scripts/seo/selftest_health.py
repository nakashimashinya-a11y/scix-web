#!/usr/bin/env python3
"""健診（collect_daily.collect_health）の自己検査。合成のサイトを関数で返すので、ネットも本物の台帳も使わない。

    python3 scripts/seo/selftest_health.py

見る物: 時間切れの頁を読み直して誤報を出さない／読み直しても開けない頁は出す／切れたリンク・転送を指すリンク（会社サイト→マーケットも）／
検索に出たのに今は開けない住所（わざと消した 410 は出さない）／開けない物が一覧の先に来る。
"""
import json
import os
import pathlib
import sys
import tempfile


def main() -> int:
    TMP = pathlib.Path(tempfile.mkdtemp(prefix="scix-health-"))
    os.environ["SCIX_WEB_LEDGER"] = str(TMP)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import collect_daily as c  # noqa: E402

    B, M = c.BASE, c.MARKET
    c.time.sleep = lambda s: None
    NG = []

    def ok(cond, what):
        print(("ok   " if cond else "NG   ") + what)
        if not cond:
            NG.append(what)

    def page(path, links="", desc="あ" * 60):
        return (f'<html><head><title>題 {path}</title><meta name="description" content="{desc}"><link rel="canonical" href="{B}{path}"></head>'
                f"<body><h1>x</h1>{links}</body></html>")

    A = lambda *hs: "".join(f'<a href="{h}">x</a>' for h in hs)  # noqa: E731
    LINKS = A("/b", "/old", "/lost", f"{M}/start/buy?src=x#y", f"{M}/", f"{B}/files/a.pdf", "https://example.com/z", "#top", "mailto:a@example.com")
    SITE = {"/a": page("/a", LINKS), "/b": page("/b", A("/old"), desc="短い"), "/slow": page("/slow"), "/down": page("/down")}
    tries = {}

    def fetch(url):
        if url == B + "/sitemap.xml":
            return 200, url, "".join(f"<loc>{B}{p}</loc>" for p in SITE)
        p = c.path_of(url)
        tries[p] = tries.get(p, 0) + 1
        if p == "/down" or (p == "/slow" and tries[p] < 3):
            return 0, url, "timed out"
        return 200, url, SITE[p]

    HOPS = {B + "/old": (308, "/b"), B + "/b": (200, ""), B + "/lost": (404, ""), M + "/start/buy": (301, M + "/"), M + "/": (200, ""),
            B + "/gone": (404, ""), B + "/erased": (410, ""), B + "/moved": (308, "/b"), M + "/x": (404, "")}
    asked = []

    def hop(url):
        asked.append(url)
        return HOPS[url]

    (TMP / "gsc").mkdir()
    (TMP / "gsc" / "2026-01-01.json").write_text(json.dumps({"pages": [
        {"page": p, "impressions": n, "clicks": k} for p, n, k in (("/a", 9, 1), ("/gone", 7, 2), ("/erased", 8, 0), ("/moved", 5, 0), (M + "/x", 3, 0))]}))

    real = c.probe
    c.fetch, c.hop = fetch, hop
    c.fetch_patient.__defaults__ = (fetch, c.RETRY_WAIT)
    probe = lambda u: real(u, hop=hop)  # noqa: E731
    c.link_issues.__defaults__ = (probe, 0)
    c.gone_issues.__defaults__ = (probe, 0)
    r = c.collect_health(0)
    text = "\n".join(r["issues"])
    print(text)

    ok("/slow" not in text and tries["/slow"] == 3, "1回目と2回目が時間切れの頁は、読み直して開けたら問題に出さない")
    ok([p["url"] for p in r["pages"]] == list(SITE) and r["pages"][2]["title"] == "題 /slow", "読み直した頁も元の並びで中身が入る")
    ok("/down: HTTP 0（4回読み直しても開けない）" in text and tries["/down"] == 5, "読み直しても開けない頁は出す")
    ok("内部リンク /lost が HTTP 404（1ページから。例 /a）" in text and [b["link"] for b in r["broken_links"]] == ["/lost"], "切れたリンクを出す")
    ok("内部リンク /old が転送を指す → /b（2ページから" in text, "転送を指すリンクを出す")
    ok(f"内部リンク {M}/start/buy が転送を指す → {M}/" in text, "会社サイト→マーケットの転送も出す（? と # は落とす）")
    ok({m["link"] for m in r["moved_links"]} == {"/old", M + "/start/buy"}, "開けるリンクは出さない")
    ok(not any("example.com" in u or "/files/" in u for u in asked), "よそのサイトと置いてある物は開かない")
    ok("検索に出た住所が HTTP 404: /gone（28日の表示 7・クリック 2）" in text and f"{M}/x" in text, "検索に出たのに開けない住所を、表示の数と出す")
    ok("/erased" not in text and "/moved" not in text and [g["page"] for g in r["search_gone"]] == ["/gone", M + "/x"], "わざと消した 410 と、転送で届く住所は出さない")
    ok(r["issues"].index("/b: description が短い（2字）") == len(r["issues"]) - 1 and "HTTP" in r["issues"][0], "開けない物が一覧の先に来る")
    ok(json.loads((TMP / "health" / f"{c.today()}.json").read_text())["n"] == 4, "控えに残る")
    ok(real(B + "/loop", hop=lambda u: (301, "/loop"), wait=())["hops"] == 6, "転送の輪で止まらない事は無い")
    n = []
    c.link_issues({f"{M}/{i}": ["/a"] for i in range(50)}, probe=lambda u: n.append(u) or {"first": 0, "last": 0, "final": u, "hops": 0}, sleep=0)
    ok(len(n) == c.STOP_AFTER, "つながらない時は、リンクの行き先を叩き続けない")
    SITE.update({f"/p{i}": page(f"/p{i}") for i in range(c.RETRY_MAX + 5)})
    tries.clear()
    c.fetch = lambda url: fetch(url) if url.endswith((".xml", "/a")) else (0, url, tries.__setitem__(url, tries.get(url, 0) + 1))
    c.fetch_patient.__defaults__ = (c.fetch, c.RETRY_WAIT)
    r = c.collect_health(0)
    ok(max(tries.values()) == 1 and len(tries) == 1 + 2 * c.STOP_AFTER and len([i for i in r["issues"] if "HTTP 0" in i]) == 1 and "止まっている" in r["issues"][0], "本番ごと読めない朝は、読み直さず1行で書く")
    print(f"\n{'NG ' + str(len(NG)) if NG else 'ok'}: 健診の自己検査")
    return 1 if NG else 0


if __name__ == "__main__":
    raise SystemExit(main())
