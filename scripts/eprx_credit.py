#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""電力需給調整力取引所（EPRX）の公表データを使う所に書く、決まった出典の字（取引所が示した形）。1つの置き場。

使う側: build_flash.py・build_reports.py・build_survey_annual.py・newsroom_pages.py・add_eprx_credit.py（コラムとガイド）。
同じ所に、取引所の免責事項の全文と同意の1行も置く（TERMS・取引所の求めで、決まった出典の字がある頁の全部に出す）。頁を書く台本は、書く直前に
with_terms(頁の字, 言葉) を通す。手の頁は scripts/add_eprx_terms.py が入れる。確かめは scripts/selftest_eprx_terms.py。
字を変える時はここだけを直し、各台本を回し直す。「取引実績データ』」の字は取引所の資料の名前で、当社の実績の語（O16-7）ではない。
"""
from __future__ import annotations  # launchd の python3 は 3.9

import html as _html
import re

URL = "https://www.eprx.or.jp/information/results.php"


def credit(lang="ja", name=""):
    """name は取引実績データ以外の資料を使う時の名前（調整力必要量・取引会員一覧）。"""
    if lang == "ja":
        return "一般社団法人電力需給調整力取引所『%s』を基にサイエンスエックス株式会社にて加工" % (name or "需給調整市場 取引実績データ")
    if lang == "zh":
        return "依据一般社団法人電力需給調整力取引所（EPRX，电力供需调整力交易所）《%s》，由 ScienceX（サイエンスエックス株式会社）加工" % (name or "需給調整市場 取引実績データ")
    en = {"": "Balancing Market Trading Results Data", "調整力必要量": "Required Reserve Volumes", "取引会員一覧": "List of Trading Members"}[name]
    return "Based on “%s” by Electric Power Reserve eXchange (EPRX), processed by Science X Inc." % en


NAMES = ("", "調整力必要量", "取引会員一覧")          # credit の name に渡せる資料の名前（"" は取引実績データ）
_CUT = {"ja": ("", "を基に"), "en": ("Based on ", ", processed by"), "zh": ("依据", "，由 ScienceX")}
_SEP = {"ja": "／", "en": " / ", "zh": "／"}


def origin(lang="ja", name=""):
    """出典だけの字（加工した旨を含まない）。覚書8条は、出典（1項）と加工した旨（2項「出典とは別途」）の2つを求める（2026-12-30）。字は credit から切り出す＝写さない。"""
    s, (a, b) = credit(lang, name), _CUT[lang]
    if not s.startswith(a) or b not in s:
        raise ValueError("出典の字の形が変わった＝出典だけの字を切り出せない: " + s[:60])
    return s[len(a):s.index(b)]


def both(lang="ja", name=""):
    """出典と加工した旨の2つを並べた字。頁の外へ1つで出る物（CSV・貼る図のコード）に使う。頁は、免責の区画の頭に出典の行が入る（terms_block）。"""
    return origin(lang, name) + _SEP[lang] + credit(lang, name)


def with_origin(text):
    """字の中の決まった字（credit）を、2つを並べた字（both）にする。もう2つ並んでいる所は変えない。"""
    for lg in ("ja", "en", "zh"):
        for n in NAMES:
            text = text.replace(both(lg, n), credit(lg, n)).replace(credit(lg, n), both(lg, n))
    return text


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


# ---------------------------------------------------------------- 免責事項の全文と同意の1行（取引所の求めで載せる）
# 日本語は取引所の字そのもの。1字も変えない・3段目（ご注意）も落とさない。英語・中国語は参考の訳で、日本語が正。
TERMS = {
    "ja": (
        "一般社団法人 電力需給調整力取引所（以下、「当法人」といいます。）は、当ウェブサイトに掲載されている内容について、正確であるよう努めております。しかしながら、当法人は、当ウェブサイトの情報が完全であり、または正確であるとの表示または保証は一切行いません。また、当法人は皆様がこれらの情報を使用されたこと、もしくは、ご使用になれなかったこと、また、当ウェブサイトをご利用になったことにより生じるいかなる損害についても責任を負うものではありません。",
        "当法人は、当ウェブサイトの構成、利用条件、URLおよびコンテンツ等を、予告なしに変更または中止することがあります。また、当ウェブサイトの運営を予告なしに中断または中止することがあります。",
        "ご注意　当ウェブサイトの公開データを商用目的（個人利用・組織内利用を除きます。）で利用する場合は、事前に当法人との間で契約を締結いただく必要があります。また、当該データについて自動的な大量取得（スクレイピング等）を行う場合は、必ず当法人の事前承諾が必要です。これらの利用をご希望の場合はお問合せフォームよりお問い合わせください。",
    ),
    "en": (
        "The Electric Power Reserve eXchange, a general incorporated association (hereinafter “EPRX”), endeavors to ensure that the content published on this website is accurate. However, EPRX makes no representation or warranty whatsoever that the information on this website is complete or accurate. EPRX is also not liable for any damage arising from your use of, or inability to use, this information, or from your use of this website.",
        "EPRX may change or discontinue the structure, terms of use, URLs, content and other elements of this website without notice. It may also suspend or discontinue the operation of this website without notice.",
        "Note: To use the public data on this website for commercial purposes (excluding personal use and use within an organization), you must enter into an agreement with EPRX in advance. In addition, automated bulk collection of the data (scraping, etc.) always requires EPRX's prior consent. If you wish to use the data in these ways, please contact EPRX through its inquiry form.",
    ),
    "zh": (
        "一般社团法人 电力供需调整力交易所（以下称“本法人”）努力使本网站所刊载的内容准确无误。但是，本法人对本网站的信息完整或准确，不作任何表示或保证。此外，对于各位使用这些信息、未能使用这些信息，以及使用本网站所产生的任何损害，本法人均不承担责任。",
        "本法人可能不经预告而变更或中止本网站的构成、使用条件、URL及内容等。此外，也可能不经预告而中断或中止本网站的运营。",
        "注意　将本网站的公开数据用于商业目的（个人使用、组织内部使用除外）时，须事先与本法人签订合同。此外，对该数据进行自动大量获取（抓取等）时，必须事先取得本法人的同意。希望进行上述使用时，请通过咨询表单联系。",
    ),
}
AGREE = {"ja": "ご利用の方は、これに同意いただいたものとします",
         "en": "Anyone who uses this page is deemed to have agreed to it",
         "zh": "使用本页者，视为已同意本免责事项"}
_SUM = {"ja": "電力需給調整力取引所の免責事項（全文）。" + AGREE["ja"],
        "en": "Disclaimer of the Electric Power Reserve eXchange (EPRX), full text. " + AGREE["en"],
        "zh": "电力供需调整力交易所（EPRX）的免责事项（全文）。" + AGREE["zh"]}
_LEAD = {"ja": "このページには、電力需給調整力取引所がウェブサイトで公表しているデータを、当社が加工した数字があります。次は、同取引所の免責事項の全文です（「当法人」は同取引所、「当ウェブサイト」は同取引所のウェブサイトのことです）。",
         "en": "This page contains figures that ScienceX processed from data EPRX publishes on its website. Below is the full text of the EPRX disclaimer in Japanese, followed by a translation for reference. The Japanese text governs. “This website” in the disclaimer means the EPRX website.",
         "zh": "本页载有本公司根据该交易所在其网站上公布的数据加工而成的数字。以下是该交易所免责事项的日文全文，其后附有供参考的译文，以日文为准。免责事项中的“本法人”指该交易所，“本网站”指该交易所的网站。"}
_REF = {"en": "Translation for reference (the Japanese text governs)", "zh": "参考译文（以日文为准）"}
TERMS_MARK = "data-eprx-terms"
_BEGIN, _END = "<!-- scix-eprx-terms:begin -->", "<!-- scix-eprx-terms:end -->"      # scripts/seo/common.py の SHARED_REGIONS と同じ名前（全頁共通の区画＝頁の中身の変更に数えない）
_TERMS_RE = re.compile(re.escape(_BEGIN) + r".*?" + re.escape(_END) + r"\n?", re.S)
_TERMS_CSS = ("<style>.eprx-terms-w{box-sizing:border-box;max-width:1024px;margin:28px auto 0;padding:0 24px;font-size:.8rem;line-height:1.8;color:#4A5568;text-align:left}"
              ".eprx-src{margin:0;padding:0;color:#4A5568;font-size:inherit;line-height:inherit}.eprx-terms summary{cursor:pointer;padding:6px 0;color:#4A5568;font-weight:400}.eprx-terms p{margin:0 0 8px;padding:0;color:#4A5568;font-size:inherit;line-height:inherit}"
              ".eprx-terms-b{padding:2px 0 6px 14px;border-left:3px solid #D2DCF2}main.e .eprx-terms-w{margin:4px 0 0;padding:0;font-size:.72rem;line-height:1.6}main.e .eprx-terms summary{padding:2px 0}</style>")


_ORIGIN = {"ja": ("出典：", "、"), "en": ("Source: ", "; "), "zh": ("出处：", "、")}


def names_in(text):
    """頁に在る決まった字の、資料の名前（NAMES の並び）。"""
    t = _html.unescape(_TERMS_RE.sub("", text))
    return [n for n in NAMES if any(credit(lg, n) in t for lg in ("ja", "en", "zh"))]


def terms_block(lang="ja", names=("",)):
    """出典の行（加工した旨は頁の中の決まった字）と、免責事項の全文と同意の1行（畳んだ形。閉じていても、題と同意の1行は見える）。台本（JavaScript）を使わない。"""
    e = lambda t: _html.escape(t, quote=False)  # noqa: E731
    ps = lambda k: "".join("<p>%s</p>" % e(t) for t in TERMS[k])  # noqa: E731
    inner = "<p>%s</p>" % e(_LEAD[lang])
    if lang == "ja":
        inner += ps("ja") + "<p>%s。</p>" % e(AGREE["ja"])
    else:
        inner += '<div lang="ja">%s<p>%s。</p></div><p>%s</p>%s<p>%s</p>' % (
            ps("ja"), e(AGREE["ja"]), e(_REF[lang]), ps(lang), e(AGREE[lang] + ("." if lang == "en" else "。")))
    src = _ORIGIN[lang][0] + _ORIGIN[lang][1].join(origin(lang, n) for n in names)
    return ('%s\n<div class="eprx-terms-w" data-nosnippet>%s<p class="eprx-src">%s</p><details class="eprx-terms" id="eprx-terms" %s><summary>%s</summary><div class="eprx-terms-b">%s</div></details></div>\n%s\n'
            % (_BEGIN, _TERMS_CSS, e(src), TERMS_MARK, e(_SUM[lang]), inner, _END))


def has_credit(text):
    """頁に、決まった出典の字（取引の数・調整力必要量・取引会員一覧）があるか。"""
    return bool(names_in(text))


def lang_of(rel):
    """頁の相対の道 → 言葉（en/… は英語・zh… は中国語・ほかは日本語）。"""
    r = rel.replace("\\", "/")
    return "en" if r.startswith("en/") else "zh" if re.match(r"zh[-./]", r) else "ja"


def with_terms(text, lang="ja"):
    """決まった出典の字がある頁に、免責の区画をちょうど1つ入れる（下の帯の前・下の帯の無い埋め込みの図は </main> の前）。
    前に入れた区画は今の字に入れ替えるので、何度通しても同じ。出典の字が無い頁は、区画の無い形で返す。"""
    t = _TERMS_RE.sub("", text)
    names = names_in(t)
    if not names:
        return t
    m = re.search(r"<footer\b", t)
    at = m.start() if m else t.rfind("</main>")
    if at < 0:
        at = t.rfind("</body>")
    return t if at < 0 else t[:at] + terms_block(lang, names) + t[at:]


def pdf_text(text, lang="ja"):
    """月号の PDF にする md。頁の免責の区画が無いので、出典の行（資料の名前ごと）と免責事項の全文を、終わりの区切り（---）の前に足す（md のファイルは変えない・2026-12-30）。
    呼ぶ所: 作業域 bin/monthly_report.py の eprx_credit。取引所の数の出典が無い号には足さない。"""
    t = report_text(text, lang)
    names = names_in(t)
    if not names:
        return t
    head = {"ja": "## 電力需給調整力取引所（EPRX）の数字の出典と免責事項", "en": "## Source and disclaimer for Electric Power Reserve eXchange (EPRX) figures"}[lang]
    lead = {"ja": "このノートには、同取引所がウェブサイトで公表しているデータを、当社が加工した数字があります。次は、同取引所の免責事項の全文です（「当法人」は同取引所、「当ウェブサイト」は同取引所のウェブサイトのことです）。" + AGREE["ja"] + "。",
            "en": "This issue contains figures that ScienceX processed from data EPRX publishes on its website. Below is a translation of the EPRX disclaimer for reference; the Japanese text governs. Anyone who uses this issue is deemed to have agreed to it."}[lang]
    add = [head, "", *["- " + _ORIGIN[lang][0] + origin(lang, n) for n in names], "", lead, ""] + [x for p in TERMS[lang] for x in (p, "")]
    i = t.rfind("\n---\n")
    body, tail = (t.rstrip("\n") + "\n", "") if i < 0 else (t[:i].rstrip("\n") + "\n", t[i:])
    return body + "\n" + "\n".join(add).rstrip("\n") + "\n" + tail


def with_terms_file(rel, data):
    """書き出しの直前に通す形: .html だけに with_terms（data は str か bytes。同じ型で返す）。"""
    if not rel.endswith(".html"):
        return data
    if isinstance(data, bytes):
        return with_terms(data.decode("utf-8"), lang_of(rel)).encode("utf-8")
    return with_terms(data, lang_of(rel))
