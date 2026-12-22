#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""需給調整市場の取引の数を使う手の頁に、取引所（EPRX）が示した決まった出典の字を入れる（字は scripts/eprx_credit.py）。

  1. コラム（scripts/data/eprx_credit.json の columns・members・日英中）: 出典の一覧の先頭に1行（<li data-eprx-credit>）。
  2. 図の下の出典の行（FIGS）: 取引所の名だけの行を、決まった字の行に替える。
  3. 一覧の無い頁（NOTES・Q&A と市場の構造の頁と英語の入門の頁）: 決まった場所に1行。
柱の頁（guide-*）は文のデータ scripts/data/guides/ の「出典:」の行、月号・毎朝の頁・調べ・発表の頁は各台本が同じ字を入れる。
何度回しても同じ結果。コラムを原稿から組み直した後は、もう一度回す。

    python3 scripts/add_eprx_credit.py          # 入れる
    python3 scripts/add_eprx_credit.py --check  # 書かずに、抜けている頁を出す（あれば 1）
"""
from __future__ import annotations  # launchd の python3 は 3.9

import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from eprx_credit import credit  # noqa: E402

JA, EN, ZH = (html.escape(credit(x), quote=False) for x in ("ja", "en", "zh"))
TAIL = {"ja": "（この頁の需給調整市場の数字と、それを使った売上の計算）",
        "en": " (balancing market figures on this page, and revenue calculated from them)",
        "zh": "（本页的供需调整市场数字，以及据此计算的收入）"}
LI_RE = re.compile(r"<li data-eprx-credit>.*?</li>", re.S)
HEAD_RE = re.compile(r'(<h2 id="sources">[^<]*</h2>\s*<ul class="source-list">)')

# 図の下の出典の行: (元の字, 替えた字)。元の字が残っている頁だけに当たる。
FIGS = [
    ("出典: 電力需給調整力取引所・日本卸電力取引所・電力広域的運営推進機関の公表データから当社が集計",
     "出典: " + JA + "。日本卸電力取引所・電力広域的運営推進機関の公表データも合わせて集計"),
    ("出典: 電力需給調整力取引所・日本卸電力取引所の公表データから当社が計算",
     "出典: " + JA + "。日本卸電力取引所の公表データも合わせて計算"),
    ("出典: 電力需給調整力取引所の取引結果から当社が集計（買う量）", "出典: " + JA + "（買う量）"),
    ("出典: 電力需給調整力取引所の取引結果（速報値）から当社が集計", "出典: " + JA + "（取引結果の速報値）"),
    ("出典: 電力需給調整力取引所の取引結果から当社が集計", "出典: " + JA),
    ("・電力需給調整力取引所（EPRX）「取引結果」・日本卸電力取引所（JEPX）「スポット市場 取引結果」・電力広域", "・" + JA + "・日本卸電力取引所（JEPX）「スポット市場 取引結果」・電力広域"),
    ("出典：電力需給調整力取引所（EPRX）取引実績、資源", "出典：" + JA + "（エリア別の約定の分析）、資源"),
    ("第7次エネルギー基本計画、サイエンスエックスによるエリア別約定実績の分析。希少性", "第7次エネルギー基本計画。希少性"),
    ("Source: aggregated by ScienceX from data published by the Electric Power Reserve Exchange, the Japan Electric Power Exchange and the Organization for Cross-regional Coordination of Transmission Operators",
     "Source: " + EN + " Data published by the Japan Electric Power Exchange and the Organization for Cross-regional Coordination of Transmission Operators is also used"),
    ("Source: calculated by ScienceX from data published by the Electric Power Reserve Exchange and the Japan Electric Power Exchange",
     "Source: " + EN + " Data published by the Japan Electric Power Exchange is also used"),
    ("Source: aggregated by ScienceX from the trading results of the Electric Power Reserve Exchange (amount bought)", "Source: " + EN + " (amount bought)"),
    ("Source: aggregated by ScienceX from the trading results (preliminary figures) of the Electric Power Reserve Exchange", "Source: " + EN + " (preliminary figures)"),
    ("Source: aggregated by ScienceX from the trading results of the Electric Power Reserve Exchange", "Source: " + EN),
    ("Electric Power Reserve Exchange (EPRX), trading results; Japan Electric Power Exchange (JEPX), spot", EN + "; Japan Electric Power Exchange (JEPX), spot"),
    ("compiled from EPRX trading results (preliminary), JEPX spot market results and OCCTO main auction results. JEPX", "compiled from EPRX trading results (preliminary), JEPX spot market results and OCCTO main auction results. Balancing market figures: " + EN + " JEPX"),
    ("来源：本公司根据电力供需调整力交易所、日本批发电力交易所、电力广域运营推进机关的公布数据汇总", "来源：" + ZH + "。并使用日本批发电力交易所、电力广域运营推进机关的公布数据"),
    ("来源：本公司根据电力供需调整力交易所、日本批发电力交易所的公布数据计算", "来源：" + ZH + "。并使用日本批发电力交易所的公布数据"),
    ("来源：本公司根据电力供需调整力交易所的交易结果汇总（购买量）", "来源：" + ZH + "（购买量）"),
    ("来源：本公司根据电力供需调整力交易所的交易结果（速报值）汇总", "来源：" + ZH + "（速报值）"),
    ("来源：本公司根据电力供需调整力交易所的交易结果汇总", "来源：" + ZH),
    ("・电力供需调整力交易所（EPRX）「交易结果」・日本电力交易所", "・" + ZH + "・日本电力交易所"),
]
# 出典の一覧の無い頁: 決まった字の1行を、この字のすぐ後ろに足す
NOTES = {
    "qa.html": ("特定案件への投資勧誘、法務・税務・財務に関する助言ではありません。", "<br>需給調整市場の数字: " + JA + "。"),
    "en/qa.html": ("not a solicitation to invest in any specific project nor legal, tax, or financial advice.", "<br>Balancing market figures: " + EN),
    "zh-qa.html": ("不构成对特定项目的投资劝诱，亦非法律、税务或财务建议。", "<br>供需调整市场的数字：" + ZH + "。"),
}


def rel_of(name, lang):
    return {"ja": "column-%s.html", "en": "en/column-%s.html", "zh": "zh-column-%s.html"}[lang] % name


def lis(name, lang, data):
    out = []
    if name in data["columns"]:
        c = html.escape(credit(lang), quote=False)
        out.append("<li data-eprx-credit>%s%s</li>" % (c, TAIL[lang]))
    if name in data["members"]:
        out.append("<li data-eprx-credit>%s</li>" % html.escape(credit(lang, "取引会員一覧"), quote=False))
    return "".join(out)


def main():
    check = "--check" in sys.argv
    with open(os.path.join(ROOT, "scripts", "data", "eprx_credit.json"), encoding="utf-8") as f:
        data = json.load(f)
    want, bad = {}, []

    def text(rel):
        if rel not in want:
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                t = f.read()
            want[rel] = [t, t]
        return want[rel][1]

    names = sorted(set(data["columns"]) | set(data["members"]))
    for name in names:
        for lang in ("ja", "en", "zh"):
            rel = rel_of(name, lang)
            if not os.path.exists(os.path.join(ROOT, rel)):
                bad.append("頁が無い: " + rel)
                continue
            t = LI_RE.sub("", text(rel))
            t, n = HEAD_RE.subn(lambda m: m.group(1) + lis(name, lang, data), t)
            if n != 1:
                bad.append("出典の一覧が1つでない（%d）: %s" % (n, rel))
                continue
            want[rel][1] = t
    for rel in list(want) + ["grid-storage.html", "en/market-entry-guide.html"]:
        t = text(rel)
        for a, b in FIGS:
            t = t.replace(a, b)
        want[rel][1] = t
    for rel, (after, add) in NOTES.items():
        t = text(rel)
        if add in t:
            continue
        if t.count(after) != 1:
            bad.append("足す場所が1つでない（%d）: %s" % (t.count(after), rel))
            continue
        want[rel][1] = t.replace(after, after + add)
    changed = [r for r, (o, n) in want.items() if o != n]
    if not check:
        for r in changed:
            with open(os.path.join(ROOT, r), "w", encoding="utf-8") as f:
                f.write(want[r][1])
    for b in bad:
        print("NG " + b)
    print(("抜け: " if check else "更新: ") + ("%d 頁 %s" % (len(changed), ", ".join(changed[:12])) if changed else "なし") + "（見た頁 %d）" % len(want))
    return 1 if bad or (check and changed) else 0


if __name__ == "__main__":
    sys.exit(main())
