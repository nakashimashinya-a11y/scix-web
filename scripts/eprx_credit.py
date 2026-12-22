#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""電力需給調整力取引所（EPRX）の公表データを使う所に書く、決まった出典の字（取引所が示した形）。1つの置き場。

使う側: build_flash.py・build_reports.py・build_survey_annual.py・newsroom_pages.py・add_eprx_credit.py（コラムとガイド）。
字を変える時はここだけを直し、各台本を回し直す。「取引実績データ』」の字は取引所の資料の名前で、当社の実績の語（O16-7）ではない。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import re

URL = "https://www.eprx.or.jp/information/results.php"


def credit(lang="ja", name=""):
    """name は取引実績データ以外の資料を使う時の名前（調整力必要量・取引会員一覧）。"""
    if lang == "ja":
        return "一般社団法人電力需給調整力取引所『%s』を基にサイエンスエックス株式会社にて加工" % (name or "需給調整市場 取引実績データ")
    if lang == "zh":
        return "依据一般社団法人電力需給調整力取引所（EPRX，电力供需调整力交易所）《%s》，由 ScienceX（サイエンスエックス株式会社）加工" % (name or "需給調整市場 取引実績データ")
    en = {"": "Balancing Market Trading Results Data", "調整力必要量": "Required Reserve Volumes", "取引会員一覧": "List of Trading Members"}[name]
    return "Based on “%s” by Electric Power Reserve eXchange (EPRX), processed by ScienceX Inc." % en


# 月号の原稿（Drive の md）の出典の行 → 決まった字。号の数字・文には触らない（出典の行の中だけ）。
_JA_Q = "電力需給調整力取引所（EPRX）"


def report_text(text, lang="ja"):
    out = []
    for line in text.split("\n"):
        s = line.lstrip("- ").strip()
        if lang == "ja" and s.startswith("出典") and "電力需給調整力取引所" in s and "を基に" not in s:
            line = _ja(line)
        elif lang == "en" and s.startswith("Source") and re.search(r"Electric Power Reserve E?e?[Xx]change|EPRX", s) and "Based on “" not in s:
            line = _en(line)
        out.append(line)
    return "\n".join(out)


def _ja(line):
    c = credit("ja")
    m = re.match(r"^(\W*出典: )電力需給調整力取引所（EPRX）公表の(.+?)。当社集計。(.*)$", line)
    if m:
        return "%s%s。使った数: %s。%s" % (m[1], c, m[2], m[3])
    m = re.match(r"^(\W*出典: )電力需給調整力取引所（EPRX）公表の(.+?)から当社が計算。(.*)$", line)
    if m:
        return "%s%s。使った数: %s。%s" % (m[1], c, m[2], m[3])
    m = re.match(r"^(\W*出典: )電力需給調整力取引所（EPRX）が公表している「調整力必要量」から、当社が読み取り。(.*)$", line)
    if m:
        return "%s%s。%s" % (m[1], credit("ja", "調整力必要量"), m[2])
    m = re.search(r"電力需給調整力取引所 EPRX の(取引結果（[^）]*）と電源種別別の取引結果)", line)
    if m:
        return line.replace(m[0], "%s（EPRX の%s）" % (c, m[1].replace("（", "〔").replace("）", "〕")))
    return line       # 制度の出典（取引の数を使わない行）はそのまま


_EN_TAIL = r"(?:Our (?:totals|aggregation|compilation|tally)|(?:Compiled|Aggregated) by (?:us|ScienceX))\."


def _en(line):
    c = credit("en")
    if re.search(r"(?i)^\W*Sources?: (?:market )?rules of", line):
        return line                                    # 制度の出典（取引の数を使わない行）
    if re.match(r"^\W*Sources for the area notes", line):
        return line.rstrip() + " " + c
    m = re.match(r"^(\W*)Source: Read by us from the [\"“]Required Reserve Volume[\"”] published by the Electric Power Reserve Exchange \(EPRX\)\.(.*)$", line)
    if m:
        return "%sSource: %s%s" % (m[1], credit("en", "調整力必要量"), m[2])
    m = re.match(r"^(\W*)Source: (Calculated by us from )?(.*?),? ?published by the Electric Power Reserve Exchange \(EPRX\)(.*?)\. ?(.*)$", line)
    if m:
        what = (m[3].strip() + m[4]).strip()
        rest = re.sub(r"^" + _EN_TAIL + r" ?", "", m[5])
        return ("%sSource: %s Figures used: %s. %s" % (m[1], c, re.sub(r"^(Trading|Figures)", lambda x: x[1].lower(), what), rest)).rstrip()
    m = re.search(r"Electric Power Reserve Exchange(?: \(EPRX\)| EPRX) (trading results \([^)]*\) and trading results by [a-z ]+?)(?= /)", line)
    if m:
        return line.replace(m[0], "%s (%s)" % (c, m[1].replace("(", "[").replace(")", "]")))
    return line
