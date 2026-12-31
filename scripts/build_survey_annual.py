#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「蓄電所マーケット調べ」の年のまとめの頁（/research/survey/<YYYY>-annual・英語 /en/research/survey/<YYYY>-annual）を作る。

毎月の号（build_survey.py）と同じ型・同じ部品で、1年の終わりに1本だけ出す特別号。図で見せ、細かい数は CSV で渡す。
号は発行した時点の数のまま動かさない（控え scripts/data/survey/<YYYY>-annual.json が正本。頁と CSV はここから焼く）。

元（どれも公開の物。価格・案件名・番号・市区町村・会社名は読んでも数えに使わず、控えにも頁にも書かない＝O16-19・O07-60）:
  蓄電所マーケットの公開の口 /api/open/cards・/api/open/needs          売り案件の今・買主のリクエスト（build_survey.count と同じ数え方）
  projects.json（公開の項目だけの一覧）                                 連系までの月数・運転開始の見込みの時期
  files/market-data/market-data-weekly.csv（/market-data の週ごとの推移）   数え始めた週からの件数
  research/<YYYY-MM>/（市場ノートの月報の「市場の数字」）                 蓄電池向けの枠の、月ごとの全国の数字
  research/flash/index.html（市場ノート 見通し）                         管区ごとの前月の値段・決まっている予定

決め: 管区の並びはどの図でも 北海道→九州 の決まった順（値で並べ替えない）。件数が MIN_AREA 未満の管区は「そのほかの管区」にまとめる。
      月数の中央値は、数えた案件が MIN_LEAD 件以上の区分だけ出す。1か所の収益・先の値段・価格は書かない。

使い方（年の終わりに、出す日の数字で1回）:
    python3 scripts/build_survey_annual.py --year 2026 --fetch            # 公開の口と、リポジトリの今の頁から数えて控えを作り、頁と CSV を焼く（控えが既にあれば止まる）
    python3 scripts/build_survey_annual.py --year 2026 --fetch --force    # 数を取り直す（出す前の焼き直し・出した後は間違いを直す時だけ）
    python3 scripts/build_survey.py                                        # 控えから全部（毎月の号・年のまとめ・一覧・sitemap）を焼き直す
    python3 scripts/build_survey.py --check                                # ずれを見るだけ
流したあと: python3 scripts/build_llms_txt.py・python3 scripts/selftest_survey.py。
"""
from __future__ import annotations  # launchd・CI の python3 は 3.9

import csv
import datetime
import io
import json
import os
import re
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_market_data as bmd  # noqa: E402
import build_survey as bs  # noqa: E402
import eprx_credit  # noqa: E402  取引所（EPRX）の公表データの、決まった出典の字
from inject_stats import _esc  # noqa: E402

BASE, MARKET = bs.BASE, bs.MARKET
AREA_ORDER, OTHER = bs.AREA_ORDER, bs.OTHER
MIN_LEAD = 5            # 月数の中央値を出す区分の下限（数えた案件の数）
MIN_SHOW = 3            # リクエストの数がこれ未満の選択肢は出さない（/market-data の買主のリクエストの段と同じ線）
SLUG = {a: s for a, s, _ in bmd.AREAS}
C_G, C_B, C_N, C_X = bs.C_PAID, bs.C_BEFORE, "#1F2A48", bs.C_NONE   # 緑・青・紺・灰（明るさも違う組）
FRAME, PRIMARY = "1-1", "1-0"   # 市場ノート 見通しの頁の記号: 蓄電池向けの枠・一次調整力


# ---------------------------------------------------------------- 数える（ネットを使わない・試験はここを見る）
def _q(xs):
    xs = sorted(xs)
    q = statistics.quantiles(xs, n=4, method="inclusive") if len(xs) >= 2 else [xs[0]] * 3
    return {"n": len(xs), "median": bs._num(statistics.median(xs)), "q1": bs._num(q[0]), "q3": bs._num(q[2])}


def mix_cell(xs):
    hv = [c for c in xs if c.get("voltage") == "高圧"]
    a = sum(1 for c in hv if c.get("saleType") == "完成渡し")
    b = sum(1 for c in hv if c.get("saleType") == "権利渡し")
    e = sum(1 for c in xs if c.get("voltage") == "特別高圧")
    return {"n": len(xs), "hvDone": a, "hvRight": b, "ehv": e, "other": len(xs) - a - b - e}


def lead_stats(projects):
    """projects.json（公開の項目）→ 連系までの月数（回答書の記載）の、管区・電圧・渡し方ごとの中央値と真ん中の半分。"""
    # 一覧の leadMonths は、払い終えた・もうつながっている・予定がずっと先の案件では空（build_projects_json.py の cod_info）＝「月数のある案件の全部」ではない
    ps = [p for p in projects if isinstance(p.get("leadMonths"), (int, float)) and not isinstance(p.get("leadMonths"), bool)]

    def rows(key, order):
        out = []
        for k in order:
            xs = [p["leadMonths"] for p in ps if key(p) == k]
            if len(xs) >= MIN_LEAD:
                out.append(dict(k=k, **_q(xs)))
        return out
    return {"base": len(projects), "n": len(ps), "all": _q([p["leadMonths"] for p in ps]) if ps else None,
            "byArea": rows(lambda p: p.get("area"), AREA_ORDER),
            "byVoltage": rows(lambda p: p.get("voltage"), ["高圧", "特別高圧"]),
            "byScheme": rows(lambda p: {"権利譲渡": "権利渡し"}.get(p.get("scheme"), p.get("scheme")), ["完成渡し", "権利渡し"])}


def cod_stats(projects, as_of):
    """運転開始の見込みの月が時点の月か、それより後の案件（運転中を除く）を、年度の半期ごと・渡し方ごとに。終わりの小さい半期は「…年度以降」にまとめる。"""
    now = as_of[:7]
    fut = [p for p in projects if re.match(r"^\d{4}-\d{2}$", str(p.get("codYm") or "")) and p["codYm"] >= now and not p.get("live")]
    halves = sorted({bmd.fiscal_half(p["codYm"]) for p in fut}, key=lambda h: (int(h[:4]), 0 if "上期" in h else 1))

    def cell(xs):
        d = sum(1 for p in xs if p.get("scheme") == "完成渡し")
        r = sum(1 for p in xs if p.get("scheme") == "権利譲渡")
        return {"n": len(xs), "done": d, "right": r, "other": len(xs) - d - r}
    rows = [dict(half=h, **cell([p for p in fut if bmd.fiscal_half(p["codYm"]) == h])) for h in halves]
    i = len(rows)
    while i > 0 and rows[i - 1]["n"] < MIN_LEAD:            # 終わりに続く小さい半期をまとめて「…年度以降」の1行にする
        i -= 1
    if len(rows) - i >= 2:
        tail = rows[i:]
        rows[i:] = [{"half": tail[0]["half"][:4] + "年度以降", "n": sum(r["n"] for r in tail), "done": sum(r["done"] for r in tail),
                     "right": sum(r["right"] for r in tail), "other": sum(r["other"] for r in tail)}]
    return {"n": len(fut), "live": sum(1 for p in projects if p.get("live")), "rows": rows, "base": len(projects)}


def gap_stats(cards, needs):
    """買主のリクエストが書いた条件と、いまある売り案件のずれ（管区・渡し方・電圧・電力の手続きの段・運転開始の期限）。"""
    n, nreq = len(cards), len(needs)

    def sets(key):
        return [set(v.split("・")) for v in (bs._row(x, key) for x in needs) if v]
    ar = sets("grid_area")
    big = [a for a in AREA_ORDER if sum(1 for c in cards if c.get("area") == a) >= bs.MIN_AREA and sum(1 for s in ar if a in s) >= MIN_SHOW]
    area = [{"area": a, "req": sum(1 for s in ar if a in s), "list": sum(1 for c in cards if c.get("area") == a)} for a in big]
    rest_req = sum(1 for s in ar if any(x not in big for x in s))
    rest_list = sum(1 for c in cards if c.get("area") not in big)
    if rest_list or rest_req:
        area.append({"area": OTHER, "req": rest_req, "list": rest_list})
    st = sets("sale_type")
    sale = [{"k": k, "req": sum(1 for s in st if k in s), "list": sum(1 for c in cards if c.get("saleType") in (k, "両方"))} for k in ("完成渡し", "権利渡し")]
    lims = {}
    for x in needs:
        v = bs._row(x, "cod")
        if v:
            lims[bs.need_cod_limit(v)] = lims.get(bs.need_cod_limit(v), 0) + 1
    cod = [{"limit": k, "req": v, "list": sum(1 for c in cards if bs._by(c, k))} for k, v in sorted(lims.items()) if v >= MIN_SHOW]
    vt = sets("voltage")
    volt = [{"k": k, "req": sum(1 for s in vt if k in s), "list": sum(1 for c in cards if c.get("voltage") == k)} for k in ("高圧", "特別高圧")]
    stg = {}
    for x in needs:
        v = bs._row(x, "grid_stage")
        if v:
            bs.need_stage_level(v)                       # 知らない言葉なら止まる
            b = re.sub(r"（またはその先）$", "", v)
            stg[b] = stg.get(b, 0) + 1
    stage = [{"k": k, "req": stg[k], "list": sum(1 for c in cards if bs._level(c) >= bs.NEED_STAGE[k])} for k in bs.NEED_STAGE if stg.get(k, 0) >= MIN_SHOW]
    return {"listings": n, "requests": nreq, "areaSet": len(ar), "saleSet": len(st), "codSet": sum(lims.values()), "voltSet": len(vt), "stageSet": sum(stg.values()),
            "area": area, "sale": [r for r in sale if r["req"] >= MIN_SHOW], "voltage": [r for r in volt if r["req"] >= MIN_SHOW], "stage": stage, "cod": cod,
            "codKnown": sum(1 for c in cards if bs._cod_ym(c) is not None)}


def weekly_rows(text):
    """/market-data の週ごとの推移の CSV → 週・件数・高圧・特別高圧（途中の週は外す）。"""
    out = []
    for r in list(csv.reader(io.StringIO(text.lstrip("﻿"))))[1:]:
        if len(r) >= 6 and re.match(r"^\d{4}-\d{2}-\d{2}$", r[0]) and not r[1].strip() and r[2].strip().isdigit():
            out.append({"week": r[0], "n": int(r[2]), "hv": int(r[4] or 0), "ehv": int(r[5] or 0)})
    return out


def p1(v):
    """買う量100に対する申し込み（小数1桁でそろえる）。"""
    return f"{v:.1f}"


def _f(s):
    try:
        return float(str(s).replace(",", "").replace("%", "").strip())
    except ValueError:
        return None


def frame_monthly(issue_dir, year):
    """市場ノートの月報の「市場の数字」から、蓄電池向けの枠（一次調整力のオフライン枠）の全国の月ごとの数字を読む。
    読むのは 表の題「需給調整市場（YYYY年M月・速報値・全国）」の月と、名前に「オフライン」のある行だけ。同じ月が2つの号にあれば新しい号。"""
    got = {}
    for name in sorted(os.listdir(issue_dir)) if os.path.isdir(issue_dir) else []:
        p = os.path.join(issue_dir, name, "index.html")
        if not re.match(r"^\d{4}-\d{2}$", name) or not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as fh:
            h = fh.read()
        m = re.search(r"需給調整市場（(\d{4})年(\d{1,2})月・速報値・全国）", h)
        if not m or int(m.group(1)) != year:
            continue
        month = "%s-%02d" % (m.group(1), int(m.group(2)))
        row = None
        tb = re.search(r"<table[^>]*>(?:(?!</table>).)*?募集量（MW）.*?</table>", h, re.S)
        if tb:
            for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", tb.group(0), re.S):
                cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
                if len(cells) >= 7 and "オフライン" in cells[0]:
                    row = cells
        else:
            for f in sorted(os.listdir(os.path.join(issue_dir, name))):
                if not f.endswith(".csv"):
                    continue
                with open(os.path.join(issue_dir, name, f), encoding="utf-8-sig") as fh:
                    rs = [r for r in csv.reader(fh) if r and not r[0].startswith("#")]
                if rs and rs[0][:2] == ["商品", "募集量（MW）"]:
                    row = next((r for r in rs[1:] if "オフライン" in r[0]), row)
        if row and None not in (_f(row[1]), _f(row[2]), _f(row[6])):
            got[month] = {"month": month, "need": _f(row[1]), "bid": _f(row[2]), "per100": _f(row[4]) if _f(row[4]) is not None else round(_f(row[2]) * 100 / _f(row[1]), 1),
                          "yen": _f(row[6]), "issue": name}
    return [got[k] for k in sorted(got)]


def flash_data(html_text):
    m = re.search(r'id="fl-area-data"[^>]*>(.*?)</script>', html_text, re.S)
    return json.loads(m.group(1)) if m else {}


def area_prices(fd):
    """市場ノート 見通しの頁の「ひと目で」の元から、管区ごとの前月の平均の値段（蓄電池向けの枠・一次調整力）。"""
    e = (fd.get("ez") or {}).get("e") or {}
    lab = ((fd.get("ez") or {}).get("t") or {}).get("pmon") or ""
    m = re.match(r"^(\d{4})年(\d{1,2})月$", lab)
    if not m or FRAME not in e:
        return None

    def v(code, a):
        x = ((e.get(code) or {}).get(SLUG[a]) or [None])[0]
        return x if isinstance(x, (int, float)) else None
    rows = [{"area": a, "frame": v(FRAME, a), "primary": v(PRIMARY, a)} for a in AREA_ORDER]
    return {"month": "%s-%02d" % (m.group(1), int(m.group(2))), "rows": rows, "madeOn": fd.get("today") or ""}


def schedule(fd, year):
    """市場ノート 見通しの頁の「決まっている予定」から、次の年の制度の日付（必要量の切り替え・入札の日程）。祝日は外す。"""
    its = (((fd.get("sched") or {}).get("all") or {}).get("items")) or []
    return [{"d": x["d"], "k": x["k"], "t": x.get("t") or "", "w": x.get("w") or "", "u": x.get("u") or ""} for x in its
            if isinstance(x, dict) and str(x.get("d") or "")[:4] == str(year + 1) and x.get("k") in ("need", "auction", "rule") and x.get("u")]


def collect(year, as_of, cards, needs, projects, weekly_csv, monthly, fd, generated_at="", lead_summary=None):
    """公開の元 → 年のまとめの控え（区分ごとの数だけ）。"""
    sv = bs.count(cards, needs, as_of, generated_at)
    return {
        "kind": "annual", "year": year, "issue": f"{year}-annual", "asOf": as_of, "sourceGeneratedAt": generated_at,
        "survey": sv,
        "mix": {"rows": bs._area_rows(cards, mix_cell), "all": mix_cell(cards)},
        "weekly": weekly_rows(weekly_csv),
        "cod": cod_stats(projects, as_of),
        "lead": dict(lead_stats(projects), **({"summary": lead_summary} if lead_summary else {})),
        "gap": gap_stats(cards, needs),
        "frame": {"monthly": monthly, "byArea": area_prices(fd)},
        "schedule": schedule(fd, year),
    }


# ---------------------------------------------------------------- 読む・控え
def annual_path(year):
    return os.path.join(ROOT, bs.DATA_DIR, f"{year}-annual.json")


def load_annuals():
    d = os.path.join(ROOT, bs.DATA_DIR)
    out = []
    for f in sorted(os.listdir(d), reverse=True) if os.path.isdir(d) else []:
        if re.match(r"^\d{4}-annual\.json$", f):
            with open(os.path.join(d, f), encoding="utf-8") as fh:
                out.append(json.load(fh))
    return out


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def fetch(year, as_of):
    c = bs._get(bs.CARDS_API)
    n = bs._get(bs.NEEDS_API)
    cards, needs = c.get("cards"), n.get("needs")
    if not isinstance(cards, list) or not isinstance(needs, list):
        raise ValueError("公開の口の形が変わった（cards・needs が配列でない）")
    pj = json.loads(_read("projects.json"))
    projects, ls = pj.get("projects") or [], pj.get("leadSummary")
    return collect(year, as_of, cards, needs, projects, _read("files/market-data/market-data-weekly.csv"),
                   frame_monthly(os.path.join(ROOT, "research"), year), flash_data(_read("research/flash/index.html")), str(c.get("generatedAt") or ""),
                   {k: ls[k] for k in ("withMonths", "none", "excluded")} if ls else None)


# ---------------------------------------------------------------- 言葉と図
CSS = """
.sva-g{font-size:.82rem;font-weight:700;color:#555;margin:14px 0 2px;padding-top:10px;border-top:1px dashed #D5DAE2}
.sva-g:first-of-type{border-top:0;padding-top:0;margin-top:4px}
.sva-abs{display:block;height:20px;border-left:1px solid #C2C7D0}
.sva-abs .sv-stack{border-left:0}
.sva-r{position:relative;height:20px;border-left:1px solid #C2C7D0;background:linear-gradient(#EEF1F5,#EEF1F5) 0 50%/100% 2px no-repeat}
.sva-rg{position:absolute;top:50%;height:8px;margin-top:-4px;background:#9AD3B8;border-radius:4px}
.sva-dot{position:absolute;top:50%;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;background:#0F7A52;box-shadow:0 0 0 2px #fff}
.sva-ax{display:grid;grid-template-columns:13.5em 1fr 5.2em;gap:12px;font-size:.9rem;color:#666}
.sva-ax span{display:flex;justify-content:space-between}.sva-ax b{font-size:.74rem;font-weight:400}
.sva-p .sv-row{padding:2px 0}.sva-p .sv-row.is-a{padding-top:9px}.sva-p .sv-t{height:13px}
.sva-p .sv-b.is-b{background:#2F7FD6}.sva-p .sv-b.is-n{background:#1F2A48}
.sva-when{list-style:none;padding:0;margin:14px 0 0;max-width:820px}
.sva-when li{display:grid;grid-template-columns:8.5em 1fr;gap:12px;padding:12px 0;border-bottom:1px solid #E6E6E6;font-size:.92rem;line-height:1.8}
.sva-when time{font-weight:800;color:#1F2A48}.sva-when small{display:block;color:#555;font-size:.86em}
@media(max-width:640px){.sva-ax{grid-template-columns:8.4em 1fr 4.4em;gap:8px;font-size:.82rem}.sva-when li{grid-template-columns:1fr;gap:2px}}
"""
STAGE_JA = {"接続検討結果あり": "接続検討の回答から先", "保証金支払済": "保証金 支払済から先", "本回答あり": "本回答から先", "工事負担金支払済": "工事費負担金 支払済から先",
            "完工済み": "完工済みから先", "需給調整参加済み": "需給調整市場に参加済み"}
STAGE_EN = {"接続検討結果あり": "Connection study answered or beyond", "保証金支払済": "Deposit paid or beyond", "本回答あり": "Final grid answer or beyond",
            "工事負担金支払済": "Grid connection cost paid or beyond", "完工済み": "Construction completed or beyond", "需給調整参加済み": "In the balancing market"}
SCHEME_EN = {"完成渡し": "Completed-build handover", "権利渡し": "Transfer of rights"}
VOLT_EN = {"高圧": "High voltage", "特別高圧": "Extra-high voltage"}


def an(a, lang):
    return bs.area_name(a, lang)


def ym_lab(ym, lang, short=False):
    y, m = int(ym[:4]), int(ym[5:7])
    if lang == "ja":
        return f"{m}月" if short else f"{y}年{m}月"
    return bs.MON[m - 1] if short else f"{bs.MONTH[m - 1]} {y}"


def half_lab(h, lang):
    if lang == "ja":
        return h
    m = re.match(r"^(\d{4})年度(上期|下期|以降)$", h)
    if not m:
        return h
    return {"上期": f"FY{m.group(1)} H1 (Apr–Sep)", "下期": f"FY{m.group(1)} H2 (Oct–Mar)", "以降": f"FY{m.group(1)} or later"}[m.group(2)]


def _row(label, sub, track, val, unit, tip, key=False, cls=""):
    c = "sv-row" + (" is-key" if key else "") + ((" " + cls) if cls else "")
    s = f"<small>{_esc(sub)}</small>" if sub else ""
    return (f'<div class="{c}" title="{_esc(tip)}"><span class="sv-l">{_esc(label)}{s}</span>{track}'
            f'<span class="sv-v">{val}<small>{_esc(unit)}</small></span></div>')


def _bar(v, mx, cls=""):
    b = f'<span class="sv-b{(" " + cls) if cls else ""}" style="width:{bs._w(v, mx)}"></span>' if v else ""
    return f'<span class="sv-t">{b}</span>'


def _legend(items):
    return '<ul class="sv-legend">' + "".join(f'<li><i style="background:{c}"></i>{_esc(t)}</li>' for c, t in items) + "</ul>"


def _fig(label, inner, cap):
    return f'<figure class="sv-fig" role="img" aria-label="{_esc(label)}">{inner}<figcaption>{cap}</figcaption></figure>'


def fig_mix(d, lang):
    """管区ごとの売り案件の数と、電圧・渡し方の内訳（積み上げ・件数）。"""
    J = lang == "ja"
    mx = max(r["n"] for r in d["mix"]["rows"]) or 1
    keys = [("hvDone", C_G, "高圧・完成渡し", "High voltage, completed-build"), ("hvRight", C_B, "高圧・権利渡し", "High voltage, transfer of rights"),
            ("ehv", C_N, "特別高圧", "Extra-high voltage"), ("other", C_X, "そのほか（低圧・渡し方が「両方」か表示なし）", "Other (low voltage; deal type “either” or not shown)")]
    rows = []
    for r in d["mix"]["rows"]:
        name = an(r["area"], lang)
        tip = name + (": " if not J else "（%d件）: " % r["n"]) + ("・" if J else ", ").join(f"{(k[2] if J else k[3])} {r[k[0]]}" + ("件" if J else "") for k in keys)
        seg = "".join(f'<i style="flex:{r[k]} 0 0;background:{c}"></i>' for k, c, _, _ in keys if r[k])
        rows.append(_row(name, "", f'<span class="sva-abs"><span class="sv-stack" style="width:{bs._w(r["n"], mx)}">{seg}</span></span>', r["n"], "件" if J else "", tip))
    a = d["mix"]["all"]
    label = (f'管区ごとの売り案件の数と内訳。全国{a["n"]}件のうち、高圧の完成渡し{a["hvDone"]}件・高圧の権利渡し{a["hvRight"]}件・特別高圧{a["ehv"]}件。' if J else
             f'Listings by grid area. Of {a["n"]} in total: {a["hvDone"]} high-voltage completed-build, {a["hvRight"]} high-voltage transfer of rights, {a["ehv"]} extra-high voltage.')
    has_other = any(r["area"] == OTHER for r in d["mix"]["rows"])
    cap = (("棒の長さは件数です。管区は、北海道から九州への決まった順に並べています。" + (f"売り案件が{bs.MIN_AREA}件未満の管区は「{OTHER}」にまとめました。" if has_other else "")) if J else
           ("Bar length is the number of listings. Areas are in a fixed north-to-south order." + (f" Areas with fewer than {bs.MIN_AREA} listings are grouped as “Other areas”." if has_other else "")))
    return _fig(label, _legend([(c, j if J else e) for _, c, j, e in keys]) + "".join(rows), cap)


def fig_weekly(d, lang):
    """数え始めた週からの、売り案件の数（週の終わりの件数）。"""
    J = lang == "ja"
    ws = d["weekly"]
    mx = max(w["n"] for w in ws) or 1
    rows = []
    for w in ws:
        dt = datetime.date.fromisoformat(w["week"])
        lab = f"{dt.month}月{dt.day}日の週" if J else f"Week of {dt.day} {bs.MON[dt.month - 1]}"
        tip = (f'{lab}: {w["n"]}件（高圧 {w["hv"]}件・特別高圧 {w["ehv"]}件）' if J else f'{lab}: {w["n"]} listings (high voltage {w["hv"]}, extra-high voltage {w["ehv"]})')
        seg = "".join(f'<i style="flex:{v} 0 0;background:{c}"></i>' for v, c in ((w["hv"], C_G), (w["ehv"], C_N), (w["n"] - w["hv"] - w["ehv"], C_X)) if v > 0)
        rows.append(_row(lab, "", f'<span class="sva-abs"><span class="sv-stack" style="width:{bs._w(w["n"], mx)}">{seg}</span></span>', w["n"], "件" if J else "", tip))
    label = (f'週ごとの売り案件の数。{ws[0]["week"]}の週の{ws[0]["n"]}件から、{ws[-1]["week"]}の週の{ws[-1]["n"]}件まで。' if J else
             f'Listings by week, from {ws[0]["n"]} in the week of {ws[0]["week"]} to {ws[-1]["n"]} in the week of {ws[-1]["week"]}.')
    cap = ("週の終わりに一覧に載っていた件数です。件数の増え方は、当社が一覧に載せた作業の波（まとめて載せた日があります）で、市場の伸びを表すものではありません。" if J else
           "Listings shown at the end of each week. Growth in the count reflects when we added projects to the list (some in batches); it is not a measure of market growth.")
    lg = _legend([(C_G, "高圧" if J else "High voltage"), (C_N, "特別高圧" if J else "Extra-high voltage"), (C_X, "そのほか" if J else "Other")])
    return _fig(label, lg + "".join(rows), cap)


def fig_cod(d, lang):
    """運転開始の見込みの時期（年度の半期ごと・渡し方の内訳）。"""
    J = lang == "ja"
    rs = d["cod"]["rows"]
    mx = max(r["n"] for r in rs) or 1
    rows = []
    for r in rs:
        lab = half_lab(r["half"], lang)
        tip = (f'{lab}: {r["n"]}件（完成渡し {r["done"]}件・権利渡し {r["right"]}件）' if J else f'{lab}: {r["n"]} (completed-build {r["done"]}, transfer of rights {r["right"]})')
        seg = "".join(f'<i style="flex:{v} 0 0;background:{c}"></i>' for v, c in ((r["done"], C_G), (r["right"], C_B), (r["other"], C_X)) if v > 0)
        rows.append(_row(lab, "", f'<span class="sva-abs"><span class="sv-stack" style="width:{bs._w(r["n"], mx)}">{seg}</span></span>', r["n"], "件" if J else "", tip))
    c = d["cod"]
    label = (f'運転開始の見込みの時期ごとの売り案件の数。見込みの月が{bs.ja_ym(d["asOf"][:7])}か、それより後の{c["n"]}件。' if J else f'Listings by planned start of operation: the {c["n"]} with a planned month in {bs.en_ym(d["asOf"][:7])} or later.')
    run = d["survey"]["listings"]["running"]   # 運転中の数は、マーケットの公開の一覧の表示（当社サイトの一覧の live は決まり文句だけを拾うので少なく出る）
    cap = (f'年度は4月から翌年3月まで、上期は4〜9月、下期は10〜3月です。売り案件{c["base"]}件のうち、運転開始の見込みの月が{bs.ja_ym(d["asOf"][:7])}か、それより後のもの{c["n"]}件を数えました。蓄電所マーケットの一覧で「運転中」と出ている案件は{run}件です。' if J else
           f'The fiscal year runs April to March (H1 = Apr–Sep, H2 = Oct–Mar). Of {c["base"]} listings, the {c["n"]} with a planned month in {bs.en_ym(d["asOf"][:7])} or later are counted. {run} listings are shown as operating on the marketplace list.')
    lg = _legend([(C_G, "完成渡し" if J else "Completed-build handover"), (C_B, "権利渡し" if J else "Transfer of rights"), (C_X, "確認中" if J else "To be confirmed")])
    return _fig(label, lg + "".join(rows), cap)


def left_out(L, lang):
    """月数を数えなかった案件が何か（/market-data と同じ字）。訳ごとの件数は、その日の控え（L["summary"]）が在る号だけ書く。"""
    return bmd.lead_left_out(L["base"], L["n"], lang, L.get("summary") or {})


def fig_lead(d, lang):
    """連系までの月数: 管区・電圧・渡し方ごとの、中央値（点）と真ん中の半分（帯）。"""
    J = lang == "ja"
    L = d["lead"]
    allr = L["byArea"] + L["byVoltage"] + L["byScheme"]
    top = max(r["q3"] for r in allr)
    mx = max(12, int((top + 5.999) // 6) * 6)
    u = "か月" if J else " mo"

    def row(name, r, key=False):
        tip = (f'{name}: 中央値 {bs.n_(r["median"])}か月（真ん中の半分は {bs.n_(r["q1"])}〜{bs.n_(r["q3"])}か月・数えた{r["n"]}件）' if J else
               f'{name}: median {bs.n_(r["median"])} months (middle half {bs.n_(r["q1"])}–{bs.n_(r["q3"])}; {r["n"]} listings counted)')
        tr = (f'<span class="sva-r"><span class="sva-rg" style="left:{bs._w(r["q1"], mx)};width:{bs._w(r["q3"] - r["q1"], mx)}"></span>'
              f'<span class="sva-dot" style="left:{bs._w(r["median"], mx)}"></span></span>')
        return _row(name, (f'{r["n"]}件' if J else f'{r["n"]} listings'), tr, bs.n_(r["median"]), u, tip, key)
    ax = f'<div class="sva-ax"><span></span><span><b>0</b><b>{mx // 2}</b><b>{mx}{"か月" if J else " months"}</b></span><span></span></div>'
    parts = [f'<p class="sva-g">{"管区ごと" if J else "By grid area"}</p>'] + [row(an(r["k"], lang), r) for r in L["byArea"]]
    parts += [f'<p class="sva-g">{"電圧ごと" if J else "By voltage class"}</p>'] + [row(r["k"] if J else VOLT_EN[r["k"]], r) for r in L["byVoltage"]]
    parts += [f'<p class="sva-g">{"渡し方ごと" if J else "By deal type"}</p>'] + [row(r["k"] if J else SCHEME_EN[r["k"]], r) for r in L["byScheme"]]
    lab_areas = ("、" if J else ", ").join(an(r["k"], lang) + ("" if J else " ") + bs.n_(r["median"]) + ("か月" if J else "") for r in L["byArea"])
    label = (f'連系までの月数の中央値。管区ごとに、{lab_areas}。' if J else f'Median months to grid connection by area: {lab_areas}.')
    lg = ('<ul class="sv-legend"><li><i style="background:#0F7A52;border-radius:50%"></i>' + ("中央値（真ん中の値）" if J else "Median") + '</li>'
          '<li><i style="background:#9AD3B8;height:8px;width:18px;border-radius:4px"></i>' + ("真ん中の半分の案件が入る幅" if J else "Range covering the middle half of listings") + "</li></ul>")
    cap = (f'「連系までの月数」は、送配電会社の回答書（接続検討回答書）に書かれた、電線につながるまでの工事の月数です。起点（工事費負担金の支払いからなど）は回答書の記載のままです。売り案件{L["base"]}件のうち、{L["n"]}件を数えました。{left_out(L, "ja")}数えた案件が{MIN_LEAD}件未満の区分は出していません。' if J else
           f'“Months to grid connection” is the works period written in the grid operator’s connection study reply; the starting point (for example, from payment of the grid connection cost) is as written there. Of {L["base"]} listings, {L["n"]} are counted. {left_out(L, "en")} Groups with fewer than {MIN_LEAD} counted listings are not shown.')
    return _fig(label, lg + "".join(parts) + ax, cap)


def fig_gap(d, lang):
    """買主のリクエストと売り案件のずれ: 管区ごと・渡し方ごとに、リクエストが挙げた割合と、売り案件の割合を並べる。"""
    J = lang == "ja"
    g = d["gap"]
    out = [f'<p class="sva-g">{"管区（リクエストは、いくつも選べます）" if J else "Grid area (a request may name several)"}</p>']

    def pair(name, req, rb, lst, lb):
        pr, pl = bs.pct(req, rb), bs.pct(lst, lb)
        t1 = (f'{name}: リクエスト{rb}件のうち{req}件（{pr}%）が挙げた' if J else f'{name}: named by {req} of {rb} requests ({pr}%)')
        t2 = (f'{name}: 売り案件{lb}件のうち{lst}件（{pl}%）' if J else f'{name}: {lst} of {lb} listings ({pl}%)')
        return (_row(name, "", _bar(pr, 100, "is-b"), pr, "%", t1, cls="is-a") + _row("", "", _bar(pl, 100), pl, "%", t2))
    for r in g["area"]:
        out.append(pair(an(r["area"], lang), r["req"], g["areaSet"], r["list"], g["listings"]))
    if g["sale"]:
        out.append(f'<p class="sva-g">{"渡し方" if J else "Deal type"}</p>')
        for r in g["sale"]:
            out.append(pair(r["k"] if J else SCHEME_EN[r["k"]], r["req"], g["saleSet"], r["list"], g["listings"]))
    if g.get("voltage"):
        out.append(f'<p class="sva-g">{"電圧" if J else "Voltage class"}</p>')
        for r in g["voltage"]:
            out.append(pair(r["k"] if J else VOLT_EN[r["k"]], r["req"], g["voltSet"], r["list"], g["listings"]))
    if g.get("stage"):
        out.append(f'<p class="sva-g">{"電力の手続きの段階" if J else "Grid-procedure stage"}</p>')
        for r in g["stage"]:
            out.append(pair((STAGE_JA if J else STAGE_EN)[r["k"]], r["req"], g["stageSet"], r["list"], g["listings"]))
    if g["cod"]:
        out.append(f'<p class="sva-g">{"運転開始の期限" if J else "Start-of-operation deadline"}</p>')
        for r in g["cod"]:
            nm = (bs.ja_ym(r["limit"]) + "まで") if J else ("By " + bs.en_ym(r["limit"]))
            out.append(pair(nm, r["req"], g["codSet"], r["list"], g["listings"]))
    lg = _legend([(C_B, f'その条件を書いたリクエストの割合' if J else "Share of requests stating the condition"),
                  (C_G, f'その条件に合う売り案件の割合（{g["listings"]}件のうち）' if J else f'Share of the {g["listings"]} listings that meet it')])
    label = ("買主のリクエストが書いた条件と、売り案件のずれ。" if J else "Gap between the conditions in buyer requests and the listings.")
    sale_t = next((r for r in g["sale"] if r["k"] == "権利渡し"), None)
    if sale_t:
        label += (f'権利渡しは、リクエスト{g["saleSet"]}件のうち{sale_t["req"]}件、売り案件{g["listings"]}件のうち{sale_t["list"]}件。' if J else
                  f' Transfer of rights: {sale_t["req"]} of {g["saleSet"]} requests; {sale_t["list"]} of {g["listings"]} listings.')
    cap = ((f'青は、その条件を書いたリクエストの割合です（管区は{g["areaSet"]}件、渡し方は{g["saleSet"]}件、電圧は{g.get("voltSet", 0)}件、電力の手続きの段階は{g.get("stageSet", 0)}件、運転開始の期限は{g["codSet"]}件のリクエストが条件を書いています）。'
            f'緑は、売り案件{g["listings"]}件のうち、その条件に合う割合です。渡し方が「両方」の売り案件は、どちらにも合う扱いです。'
            f'電力の手続きの段階は、送配電会社との接続の手続きがどこまで進んだかです。段階がそこまで進んでいると分かる売り案件を数え、段階の表示のない売り案件は合わない扱いです。'
            f'運転開始の期限は、見込みがその月まで（運転中を含む）の売り案件を数え、見込みのない売り案件は合わない扱いです。リクエストが{MIN_SHOW}件未満の選択肢は出していません。') if J else
           (f'Blue: share of requests stating the condition ({g["areaSet"]} requests state a grid area, {g["saleSet"]} a deal type, {g.get("voltSet", 0)} a voltage class, {g.get("stageSet", 0)} a grid-procedure stage, {g["codSet"]} a deadline). '
            f'Green: share of the {g["listings"]} listings that meet it. A listing offered as “either” matches both deal types. '
            f'The grid-procedure stage is how far the connection procedure with the grid operator has progressed; listings shown to have reached the stage are counted, and listings with no stage shown do not match. '
            f'For a deadline, listings planned to start by that month (or already operating) are counted; listings with no plan do not match. Options stated by fewer than {MIN_SHOW} requests are not shown.'))
    return _fig(label, lg + '<div class="sva-p">' + "".join(out) + "</div>", cap)


def fig_frame_monthly(d, lang):
    """蓄電池向けの枠（全国）の月ごと: 値段の平均と、買う量100に対する申し込み。"""
    J = lang == "ja"
    ms = d["frame"]["monthly"]
    mxp = max(m["yen"] for m in ms) or 1
    mxr = max(max(m["per100"] for m in ms), 100)
    a = [f'<p class="sva-g">{"値段の平均（円・1kWを30分待機させた時）" if J else "Average price (yen per kW per 30 minutes)"}</p>']
    b = [f'<p class="sva-g">{"買う量100に対する、申し込みの量" if J else "Offers per 100 of volume bought"}</p>']
    for m in ms:
        lab = ym_lab(m["month"], lang, True)
        tp = (f'{ym_lab(m["month"], lang)}: 値段の平均 {m["yen"]:.2f}円' if J else f'{ym_lab(m["month"], lang)}: average price {m["yen"]:.2f} yen')
        tr = (f'{ym_lab(m["month"], lang)}: 買う量 {bs.n_(m["need"])}MW に対して申し込み {bs.n_(m["bid"])}MW（買う量100に対して {p1(m["per100"])}）' if J else
              f'{ym_lab(m["month"], lang)}: {bs.n_(m["bid"])} MW offered against {bs.n_(m["need"])} MW bought ({p1(m["per100"])} per 100)')
        a.append(_row(lab, "", _bar(m["yen"], mxp, "is-n"), f'{m["yen"]:.2f}', "円" if J else " yen", tp))
        b.append(_row(lab, "", _bar(m["per100"], mxr, "is-b"), p1(m["per100"]), "", tr))
    f, l = ms[0], ms[-1]
    label = (f'蓄電池向けの枠の全国の数字。{ym_lab(f["month"], lang)}は値段の平均{f["yen"]:.2f}円・買う量100に対して申し込み{p1(f["per100"])}、{ym_lab(l["month"], lang)}は{l["yen"]:.2f}円・{p1(l["per100"])}。' if J else
             f'Battery category, national: {ym_lab(f["month"], lang)} average price {f["yen"]:.2f} yen with {p1(f["per100"])} offered per 100 bought; {ym_lab(l["month"], lang)} {l["yen"]:.2f} yen and {p1(l["per100"])}.')
    cap = ("出典: " + eprx_credit.credit("ja") + "（取引結果の速報値を、月ごとに集計。蓄電所の市場ノートの各号の「市場の数字」）。全国の、月の全部の日の数字です。" if J else
           "Source: " + eprx_credit.credit("en") + " Trading results (preliminary), aggregated by month (the “market figures” in each issue of Battery Storage Market Notes). National figures for all days of each month.")
    return _fig(label, '<div class="sva-p">' + "".join(a) + "".join(b) + "</div>", cap)


def fig_frame_area(d, lang):
    """管区ごとの、前月の値段の平均（蓄電池向けの枠と一次調整力）。管区は決まった順。"""
    J = lang == "ja"
    ba = d["frame"]["byArea"]
    vals = [v for r in ba["rows"] for v in (r["frame"], r["primary"]) if v is not None]
    mx = max(vals) or 1
    out = []
    for r in ba["rows"]:
        name = an(r["area"], lang)
        for i, (k, cls, nm) in enumerate((("frame", "is-n", "蓄電池向けの枠" if J else "battery category"), ("primary", "is-b", "一次調整力" if J else "primary reserve"))):
            v = r[k]
            tip = f'{name}・{nm}: ' + (f"{v:.2f}円" if v is not None else "数字なし") if J else f'{name}, {nm}: ' + (f"{v:.2f} yen" if v is not None else "no figure")
            out.append(_row(name if i == 0 else "", "", _bar(v or 0, mx, cls), (f"{v:.2f}" if v is not None else "—"), ("円" if J else " yen") if v is not None else "", tip, cls="is-a" if i == 0 else ""))
    fr = [r for r in ba["rows"] if r["frame"] is not None]
    lab_areas = ("、" if J else ", ").join(an(r["area"], lang) + ("" if J else " ") + f'{r["frame"]:.2f}' + ("円" if J else "") for r in fr)
    label = (f'{ym_lab(ba["month"], lang)}の蓄電池向けの枠の値段の平均。{lab_areas}。' if J else f'Average price of the battery category in {ym_lab(ba["month"], lang)}: {lab_areas} (yen).')
    lg = _legend([(C_N, "蓄電池向けの枠" if J else "Battery category"), (C_B, "一次調整力（蓄電池向けの枠の分を含む全体）" if J else "Primary reserve (all, including the battery category)")])
    cap = (f'{ym_lab(ba["month"], lang)}の月の全部の日の平均です。値段は、1kWの設備を30分待機させた時に受け取る額です。出典: {eprx_credit.credit("ja")}（取引結果の速報値・<a href="/research/flash">蓄電所の市場ノート 見通し</a>の「ひと目で」と同じ数字）。「—」は、その月の数字がない管区です。' if J else
           f'Averages over all days of {ym_lab(ba["month"], lang)}. The price is what 1 kW of capacity receives for standing by for 30 minutes. Source: {eprx_credit.credit("en")} Trading results, preliminary (the same figures as “At a glance” on <a href="/en/research/flash">Battery Storage Market Notes: Daily Outlook</a>). “—” means no figure for that month.')
    return _fig(label, lg + '<div class="sva-p">' + "".join(out) + "</div>", cap)


def schedule_html(d, lang):
    J = lang == "ja"
    li = []
    for x in d["schedule"]:
        dt = x["d"]
        day = bs.ja_day(dt) if J else bs.en_day(dt)
        t = x["t"] if J else {"need": "The required volumes in the balancing market switch to the values for " + bs.en_ym(dt[:7]),
                              "auction": "Bids open for the Long-Term Decarbonization Power Source Auction"}.get(x["k"], x["t"])
        w = f'<small>{_esc(x["w"])}</small>' if (J and x["w"]) else ""
        src = f' <a href="{_esc(x["u"])}" rel="noopener">{"出どころ" if J else "Source"}</a>'
        li.append(f'<li><time datetime="{_esc(dt)}">{day}</time><span>{_esc(t)}{src}{w}</span></li>')
    return '<ol class="sva-when">' + "".join(li) + "</ol>"


# ---------------------------------------------------------------- CSV
def csv_path(d, lang):
    return f"/{bs.CSV_DIR}/survey-{d['issue']}" + ("" if lang == "ja" else "-en") + ".csv"


def annual_csv(d, lang):
    J = lang == "ja"
    as_of = d["asOf"]
    rows = [["図", "区分", "項目", "値", "単位", "母数", "時点"] if J else ["figure", "category", "item", "value", "unit", "base", "as_of"]]
    U = "件" if J else "listings"

    def add(fig, cat, item, v, unit, base, when=as_of):
        rows.append([fig, cat, item, v, unit, base, when])
    f1 = "1 管区ごとの売り案件の数と内訳" if J else "1 listings by grid area"
    names = {"hvDone": ("高圧・完成渡し", "high voltage, completed-build"), "hvRight": ("高圧・権利渡し", "high voltage, transfer of rights"),
             "ehv": ("特別高圧", "extra-high voltage"), "other": ("そのほか", "other")}
    for r in d["mix"]["rows"] + [dict(area="全国" if J else "All areas", **d["mix"]["all"])]:
        for k in ("hvDone", "hvRight", "ehv", "other"):
            add(f1, an(r["area"], lang), names[k][0 if J else 1], r[k], U, r["n"])
    f2 = "2 週ごとの売り案件の数" if J else "2 listings by week"
    for w in d["weekly"]:
        add(f2, w["week"], "件数" if J else "listings", w["n"], U, "", w["week"])
        add(f2, w["week"], "高圧" if J else "high voltage", w["hv"], U, w["n"], w["week"])
        add(f2, w["week"], "特別高圧" if J else "extra-high voltage", w["ehv"], U, w["n"], w["week"])
    f3 = "3 管区ごとの、工事費負担金の支払いの進み具合" if J else "3 grid connection cost payment by grid area"
    sa = d["survey"]["stageByArea"]
    for r in sa["rows"] + [dict(area="全国" if J else "All areas", **sa["all"])]:
        for k, item in (("paid", "支払済と分かる" if J else "shown as paid"), ("before", "それより前の段階と分かる" if J else "shown at an earlier stage"), ("none", "段階の表示なし" if J else "no stage shown")):
            add(f3, an(r["area"], lang), item, r[k], U, r["n"])
    f4 = "4 運転開始の見込みの時期" if J else "4 planned start of operation"
    for r in d["cod"]["rows"]:
        for k, item in (("done", "完成渡し" if J else "completed-build handover"), ("right", "権利渡し" if J else "transfer of rights"), ("other", "確認中" if J else "to be confirmed")):
            add(f4, half_lab(r["half"], lang), item, r[k], U, r["n"])
    f5 = "5 連系までの月数" if J else "5 months to grid connection"
    L = d["lead"]
    for grp, rs, nm in ((("管区", "grid area"), L["byArea"], lambda k: an(k, lang)), (("電圧", "voltage class"), L["byVoltage"], lambda k: k if J else VOLT_EN[k]),
                        (("渡し方", "deal type"), L["byScheme"], lambda k: k if J else SCHEME_EN[k])):
        for r in rs:
            for k, item in (("median", "中央値" if J else "median"), ("q1", "下から4分の1の値" if J else "first quartile"), ("q3", "上から4分の1の値" if J else "third quartile")):
                add(f5, f"{grp[0 if J else 1]}: {nm(r['k'])}", item, bs.n_(r[k]).replace(",", ""), "か月" if J else "months", r["n"])
    f6 = "6 買主のリクエストと売り案件のずれ" if J else "6 buyer requests versus listings"
    g = d["gap"]
    for grp, rs, key, base, nm in ((("管区", "grid area"), g["area"], "area", g["areaSet"], lambda k: an(k, lang)),
                                   (("渡し方", "deal type"), g["sale"], "k", g["saleSet"], lambda k: k if J else SCHEME_EN[k]),
                                   (("電圧", "voltage class"), g.get("voltage") or [], "k", g.get("voltSet", 0), lambda k: k if J else VOLT_EN[k]),
                                   (("電力の手続きの段階", "grid-procedure stage"), g.get("stage") or [], "k", g.get("stageSet", 0), lambda k: (STAGE_JA if J else STAGE_EN)[k]),
                                   (("運転開始の期限", "deadline"), g["cod"], "limit", g["codSet"], lambda k: (bs.ja_ym(k) + "まで") if J else ("by " + bs.en_ym(k)))):
        for r in rs:
            add(f6, f"{grp[0 if J else 1]}: {nm(r[key])}", "条件を書いたリクエスト" if J else "requests stating it", r["req"], "件" if J else "requests", base)
            add(f6, f"{grp[0 if J else 1]}: {nm(r[key])}", "条件に合う売り案件" if J else "listings meeting it", r["list"], U, g["listings"])
    f7 = "7 条件を足すごとの、合う売り案件の数" if J else "7 matching listings as conditions are added"
    SL = bs.STEP_JA if J else bs.STEP_EN
    for s in d["survey"]["funnel"]["steps"]:
        for k, item in (("median", "中央値" if J else "median"), ("q1", "下から4分の1の値" if J else "first quartile"), ("q3", "上から4分の1の値" if J else "third quartile")):
            add(f7, SL[s["key"]], item, bs.n_(s[k]).replace(",", ""), U, f'{d["survey"]["requests"]["n"]}' + ("件のリクエスト" if J else " requests"))
    f8 = "8 蓄電池向けの枠（全国・月ごと）" if J else "8 battery category, national, by month"
    for m in d["frame"]["monthly"]:
        add(f8, m["month"], "値段の平均" if J else "average price", f'{m["yen"]:.2f}', "円（1kW・30分あたり）" if J else "yen per kW per 30 min", "", m["month"])
        add(f8, m["month"], "送配電会社が買う量" if J else "volume bought", bs.n_(m["need"]).replace(",", ""), "MW", "", m["month"])
        add(f8, m["month"], "申し込みの量" if J else "volume offered", bs.n_(m["bid"]).replace(",", ""), "MW", "", m["month"])
        add(f8, m["month"], "買う量100に対する申し込み" if J else "offers per 100 bought", p1(m["per100"]), "", "", m["month"])
    ba = d["frame"]["byArea"]
    if ba:
        f9 = "9 管区ごとの値段の平均" if J else "9 average price by grid area"
        for r in ba["rows"]:
            for k, item in (("frame", "蓄電池向けの枠" if J else "battery category"), ("primary", "一次調整力" if J else "primary reserve")):
                add(f9, an(r["area"], lang), item, "" if r[k] is None else f"{r[k]:.2f}", "円（1kW・30分あたり）" if J else "yen per kW per 30 min", "", ba["month"])
    return bmd.csv_text(rows)


# ---------------------------------------------------------------- 頁
def name_of(d, lang):
    return f"蓄電所マーケット調べ {d['year']}年のまとめ" if lang == "ja" else f"Chikudensho Market Survey: {d['year']} in Review"


def texts(d, lang):
    J = lang == "ja"
    sv, L, g, ms = d["survey"], d["lead"], d["gap"], d["frame"]["monthly"]
    nl = sv["listings"]["n"]
    la = L["byArea"]
    lead_ja = "、".join(f'{r["k"]}{bs.n_(r["median"])}か月' for r in la)
    lead_en = ", ".join(f'{an(r["k"], "en")} {bs.n_(r["median"])}' for r in la)
    lo, hi = min(la, key=lambda r: r["median"]), max(la, key=lambda r: r["median"])
    # 説明文（description）には管区を全部並べず、いちばん短い管区と長い管区だけを書く（点検の線 全角125字の内に収める。全部の管区は頭の3行と図5に在る）
    lead_span = lead_ja if len(la) < 3 else f'{lo["k"]}{bs.n_(lo["median"])}か月〜{hi["k"]}{bs.n_(hi["median"])}か月'
    sr = next((r for r in g["sale"] if r["k"] == "権利渡し"), None)
    f, l = (ms[0], ms[-1]) if ms else (None, None)
    if J:
        title = f"蓄電所マーケット調べ {d['year']}年のまとめ｜売り案件{nl}件を管区ごとに"
        sub = f"売りに出ている蓄電所の案件{nl}件を、管区・電圧・渡し方で数えました。連系までの月数は、管区で大きく違います"
        desc = (f"{bs.ja_day(d['asOf'])}時点。系統用蓄電池（蓄電所）の売り案件{nl}件の、管区・電圧・渡し方ごとの数、連系までの月数の管区ごとの中央値（{lead_span}）、"
                f"買主のリクエストとのずれ、需給調整市場の1年。図と CSV つき。運営 サイエンスエックス。")
        three = [f"送配電会社の回答書に書かれた<b>連系までの月数</b>の中央値は、管区ごとに、<b>{lead_ja}</b>でした（{bmd.lead_scope('ja')}{L['n']}件）。"]
        if sr:
            three.append(f"買主のリクエストで渡し方を書いた{g['saleSet']}件のうち、<b>{sr['req']}件が権利渡し</b>を挙げました。売り案件{g['listings']}件のうち、権利渡しに合うのは<b>{sr['list']}件（{bs.pct(sr['list'], g['listings'])}%）</b>です。")
        if f:
            three.append(f"需給調整市場の蓄電池向けの枠（全国）は、{ym_lab(f['month'], 'ja')}は、送配電会社が買う量100に対して申し込みが<b>{p1(f['per100'])}</b>、値段の平均は<b>{f['yen']:.2f}円</b>でした。"
                         f"{ym_lab(l['month'], 'ja')}は、申し込みが<b>{p1(l['per100'])}</b>、値段の平均は<b>{l['yen']:.2f}円</b>でした。")
    else:
        title = f"Chikudensho Market Survey: {d['year']} in Review | Japan BESS Listings"
        sub = f"{nl} battery storage projects for sale in Japan, counted by grid area, voltage class and deal type. Months to grid connection differ widely by area."
        desc = (f"As of {bs.en_day(d['asOf'])}: {nl} battery storage projects for sale in Japan by grid area, voltage and deal type, "
                "months to grid connection and buyer demand.")
        three = [f"The median <b>months to grid connection</b> written in grid operators’ replies, by area: <b>{lead_en}</b> ({L['n']} listings; {bmd.lead_scope('en')})."]
        if sr:
            three.append(f"Of the {g['saleSet']} buyer requests stating a deal type, <b>{sr['req']} name transfer of rights</b>. Of {g['listings']} listings, <b>{sr['list']} ({bs.pct(sr['list'], g['listings'])}%)</b> can be bought that way.")
        if f:
            three.append(f"In the balancing market’s battery category (national), {ym_lab(f['month'], 'en')} saw <b>{p1(f['per100'])}</b> offered per 100 of volume bought, at an average price of <b>{f['yen']:.2f} yen</b>; "
                         f"{ym_lab(l['month'], 'en')} saw <b>{p1(l['per100'])}</b> and <b>{l['yen']:.2f} yen</b>.")
    return {"title": title, "sub": sub, "desc": desc, "three": three}


def modified(d):
    """直した日（直した点が無ければ、数えた日）。構造化データと sitemap の更新日。"""
    return max([d["asOf"]] + [x["d"] for x in d.get("corrections") or []])


def fixes(d, lang):
    """発行した後に直した点（控えの corrections。数は動かさず、書き方の間違いだけを直した時に1行足す）。"""
    J = lang == "ja"
    return "".join(f'    <li>{bs.ja_day(x["d"]) + "に直した点: " if J else "Correction, " + bs.en_day(x["d"]) + ": "}{_esc(x[lang])}</li>\n' for x in d.get("corrections") or [])


def overview(d, lang):
    J = lang == "ja"
    sv, L, c, g = d["survey"], d["lead"], d["cod"], d["gap"]
    nl, nreq = sv["listings"]["n"], sv["requests"]["n"]
    t = bs.jst_time(d.get("sourceGeneratedAt") or "")
    ms, ba = d["frame"]["monthly"], d["frame"]["byArea"]
    if J:
        when = bs.ja_day(d["asOf"]) + (f"（公開の一覧が作られた時刻: {bs.ja_day(t[0])} {t[1]}・日本時間）" if t else "")
        span = (f"{ym_lab(ms[0]['month'], 'ja')}〜{ym_lab(ms[-1]['month'], 'ja')}" if ms else "")
        return f"""<dl class="sv-dl">
  <dt>調査の名前</dt><dd>{name_of(d, 'ja')}</dd>
  <dt>調べた者</dt><dd>サイエンスエックス株式会社（蓄電所マーケットの運営会社）</dd>
  <dt>対象</dt><dd>蓄電所マーケット（<a href="{MARKET}/">dealroom.scix.co.jp</a>）に、時点で販売中として公開されていた系統用蓄電池（蓄電所）の売り案件 {nl}件と、公開されていた買主のリクエスト {nreq}件。需給調整市場の数字は、取引所が公表した取引結果です。</dd>
  <dt>期間と時点</dt><dd>売り案件とリクエストは <time datetime="{_esc(d['asOf'])}">{when}</time>。週ごとの件数は {d['weekly'][0]['week']} の週から {d['weekly'][-1]['week']} の週まで。需給調整市場は {span}（月ごと）{("と、" + ym_lab(ba['month'], 'ja') + "（管区ごと）") if ba else ""}。</dd>
  <dt>方法</dt><dd>蓄電所マーケットの、登録なしで読める公開の一覧と、当社サイトの公開の一覧（都道府県までの項目）を、機械で数えました。使った項目は、管区・電圧・渡し方・電力の手続きの段階・運転開始の見込み・回答書に書かれた連系までの月数と、買主のリクエストに書かれた条件です。価格・案件名・所在地は使っていません。</dd>
  <dt>数え方</dt><dd><ul>
    <li>図1・図3・図6・図7: 蓄電所マーケットの公開の一覧の売り案件 {nl}件を数えました。数え方は、<a href="/research/survey">毎月の号</a>と同じです。</li>
    <li>図2: 週の終わりに一覧に載っていた件数です（<a href="/market-data">売り案件の市場データ</a>の「週ごとの推移」と同じ数字）。</li>
    <li>図4・図5: 当社サイトの公開の一覧の {L['base']}件のうち、運転開始の見込みの月が{bs.ja_ym(d['asOf'][:7])}か、それより後の {c['n']}件（図4）と、連系までの月数を数えた {L['n']}件（図5）です。図5では、{left_out(L, 'ja')}月数の起点は、回答書の記載のままです。</li>
    <li>図5の中央値は、案件を月数の短い順に並べた時の、真ん中の値です。帯は、真ん中の半分の案件が入る幅です。</li>
    <li>図6: リクエストが書いた条件ごとに、その条件を書いたリクエストの数と、条件に合う売り案件の数を並べました。管区はいくつも選べるので、割合の合計は100%を超えます。</li>
    <li>図8・図9: {eprx_credit.credit("ja")}した数字です（取引結果の速報値）。蓄電所の市場ノートの月報と、毎朝のページに載せた数字だけを使っています。</li>
  </ul></dd>
  <dt>読む時の注意</dt><dd><ul>
    <li>日本の市場全体の統計ではありません。売り案件とリクエストの数は、蓄電所マーケットに載っているものだけを数えた、当社の観測です。</li>
    <li>売り案件の数の増え方は、当社が一覧に載せた作業の波で、市場の伸びを表すものではありません。</li>
    <li>連系までの月数は、回答書に書かれた見込みです。実際にかかる月数は、案件ごとに変わります。</li>
    <li>需給調整市場の数字は、過去の月の結果です。これからの値段を示すものではありません。1か所の蓄電所の収入を示すものでもありません。</li>
    <li>件数が{bs.MIN_AREA}件未満の管区は「{OTHER}」にまとめ、数えた案件が{MIN_LEAD}件未満の区分は出していません。</li>
{fixes(d, 'ja')}    <li>数は時点のものです。毎朝の数は<a href="/market-data">売り案件の市場データ</a>と<a href="/research/flash">蓄電所の市場ノート 見通し</a>にあります。</li>
  </ul></dd>
</dl>"""
    when = bs.en_day(d["asOf"]) + (f" (public list generated at {t[1]} JST on {bs.en_day(t[0])})" if t else "")
    span = (f"{ym_lab(ms[0]['month'], 'en')} to {ym_lab(ms[-1]['month'], 'en')}" if ms else "")
    return f"""<dl class="sv-dl">
  <dt>Survey</dt><dd>{name_of(d, 'en')}</dd>
  <dt>Conducted by</dt><dd>Science X Inc., operator of Chikudensho Market</dd>
  <dt>Scope</dt><dd>{nl} grid-scale battery storage (BESS) projects shown as for sale on Chikudensho Market (<a href="{MARKET}/en">dealroom.scix.co.jp</a>) at the time, and {nreq} buyer requests shown there. Balancing-market figures are trading results published by the exchange.</dd>
  <dt>Period and date</dt><dd>Listings and requests as of <time datetime="{_esc(d['asOf'])}">{when}</time>. Weekly counts from the week of {d['weekly'][0]['week']} to the week of {d['weekly'][-1]['week']}. Balancing market: {span} (monthly){(" and " + ym_lab(ba['month'], 'en') + " (by grid area)") if ba else ""}.</dd>
  <dt>Method</dt><dd>A machine count of the marketplace's public list (readable without registering) and of the public project list on our website (fields down to prefecture). Fields used: grid area, voltage class, deal type, grid-procedure stage, planned start of operation, the months to grid connection written in the grid operator's reply, and the conditions stated in buyer requests. Prices, project names and sites were not used.</dd>
  <dt>How we counted</dt><dd><ul>
    <li>Figures 1, 3, 6 and 7: the {nl} listings on the marketplace's public list, counted the same way as in the <a href="/en/research/survey">monthly issues</a>.</li>
    <li>Figure 2: listings shown at the end of each week (the same figures as “weekly trend” on <a href="/en/market-data">market data</a>).</li>
    <li>Figures 4 and 5: of the {L['base']} projects on our website's public list, the {c['n']} with a planned month of start in {bs.en_ym(d['asOf'][:7])} or later (Figure 4) and the {L['n']} counted for months to grid connection (Figure 5). In Figure 5, {(lambda s: s[:1].lower() + s[1:])(left_out(L, 'en'))} The starting point of the period is as written in each reply.</li>
    <li>The median in Figure 5 is the middle value when listings are ordered by months; the band covers the middle half of listings.</li>
    <li>Figure 6: for each condition, the number of requests stating it and the number of listings meeting it. A request may name several grid areas, so shares add up to more than 100%.</li>
    <li>Figures 8 and 9: {eprx_credit.credit("en")} Trading results, preliminary. Only figures already published in Battery Storage Market Notes are used.</li>
  </ul></dd>
  <dt>Notes for readers</dt><dd><ul>
    <li>These are not statistics for the whole Japanese market. Listing and request counts are ScienceX's own count of what is on Chikudensho Market.</li>
    <li>Growth in the number of listings reflects when we added projects to the list; it is not a measure of market growth.</li>
    <li>Months to grid connection are the estimates written in the replies; actual periods vary by project.</li>
    <li>Balancing-market figures are results for past months. They do not indicate future prices, nor the income of any single plant.</li>
    <li>Grid areas with fewer than {bs.MIN_AREA} listings are grouped as “Other areas”; groups with fewer than {MIN_LEAD} counted listings are not shown.</li>
{fixes(d, 'en')}    <li>The figures are a snapshot. Daily figures are on <a href="/en/market-data">market data</a> and <a href="/en/research/flash">Battery Storage Market Notes: Daily Outlook</a>.</li>
  </ul></dd>
</dl>"""


def _sec(i, title, lead, fig, note=""):
    n = f'\n  <p class="md-note">{note}</p>' if note else ""
    return f"""<section class="md" id="{i}"><div class="container">
  <h2 class="md-h">{title}</h2>
  <p class="md-lead">{lead}</p>{n}
  {fig}
</div></section>
"""


def render_annual(d, lang):
    J = lang == "ja"
    issue = d["issue"]
    path = ("/research/survey/" if J else "/en/research/survey/") + issue
    alt = ("/en/research/survey/" if J else "/research/survey/") + issue
    idx = "/research/survey" if J else "/en/research/survey"
    tx = texts(d, lang)
    name = name_of(d, lang)
    sv, L, g, c = d["survey"], d["lead"], d["gap"], d["cod"]
    nl, nreq = sv["listings"]["n"], sv["requests"]["n"]
    mixa, sa = d["mix"]["all"], sv["stageByArea"]
    ms, ba = d["frame"]["monthly"], d["frame"]["byArea"]
    ws = d["weekly"]
    fn = sv["funnel"]["steps"]
    org = bmd.ORG if J else bmd.EN_ORG
    csv_u = csv_path(d, lang)
    crumb = ([("ホーム", "/"), ("市場リサーチ", "/research"), ("蓄電所マーケット調べ", idx), (f"{d['year']}年のまとめ", path)] if J else
             [("Home", "/en"), ("Market Research", "/en/research"), ("Chikudensho Market Survey", idx), (f"{d['year']} in Review", path)])
    jsonld = "\n".join([
        bmd.ld({"@context": "https://schema.org", "@type": "Report", "@id": BASE + path + "#report", "url": BASE + path, "headline": name, "name": tx["title"],
                "description": tx["desc"], "inLanguage": lang, "datePublished": d["asOf"], "dateModified": modified(d), "author": org, "publisher": org,
                "isPartOf": {"@type": "WebSite", "url": BASE + "/", "name": "ScienceX"}, "mainEntityOfPage": BASE + path}),
        bmd.ld({"@context": "https://schema.org", "@type": "Dataset", "@id": BASE + path + "#dataset", "name": name, "description": tx["desc"] + (" 価格・案件名・所在地は含まない。" if J else " No prices, project names or sites."),
                "url": BASE + path, "inLanguage": lang, "creator": org, "publisher": org, "isAccessibleForFree": True, "datePublished": d["asOf"], "dateModified": modified(d),
                "temporalCoverage": str(d["year"]), "spatialCoverage": {"@type": "Place", "name": "日本（9電力管内）" if J else "Japan (9 grid areas)"},
                "keywords": (["系統用蓄電池", "蓄電所", "売り案件", "管区", "連系までの月数", "買主のリクエスト", "需給調整市場", "調査"] if J else
                             ["Japan", "grid-scale battery storage", "BESS", "projects for sale", "grid connection lead time", "balancing market", "survey"]),
                "creditText": (f"出典: サイエンスエックス株式会社『{name}』{BASE}{path}" if J else f"Source: Science X Inc., “{name}”, {BASE}{path}"),
                "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": BASE + csv_u, "name": "このまとめの数（CSV）" if J else "Figures in this review (CSV)"}],
                "mainEntityOfPage": BASE + path}),
        bmd.ld(bmd.crumbs([(n, BASE + (u if u != "/" else "/")) for n, u in crumb])),
    ])
    src = bs.src_mark(issue, lang)
    mk = MARKET + ("" if J else "/en")
    top_ = f"{mk}/?src={src}" if J else f"{mk}?src={src}"
    la = L["byArea"]
    lead_list = ("、" if J else ", ").join(f'{an(r["k"], lang)}{"" if J else " "}{bs.n_(r["median"])}' + ("か月" if J else "") for r in la)
    lv = {r["k"]: r for r in L["byVoltage"]}
    ls = {r["k"]: r for r in L["byScheme"]}
    sale = {r["k"]: r for r in g["sale"]}
    sched = schedule_html(d, lang) if d["schedule"] else ""
    if J:
        ent = [(top_, "売り案件の一覧を全部見る", "写真つき・登録なしで見られます"),
               (f"{mk}/catalog/voltage/high-voltage/completed?src={src}", "高圧・完成渡しの売り案件を見る", "図1でいちばん件数の多い区分です"),
               (f"{mk}/needs?src={src}", "買主のリクエストを見る", "図6・図7の元になった、買主の条件の一覧です")]
        secs = [
            _sec("areas", "図1　管区ごとの売り案件の数と、電圧・渡し方の内訳",
                 f"売り案件は{nl}件です。高圧の完成渡しが{mixa['hvDone']}件、高圧の権利渡しが{mixa['hvRight']}件、特別高圧が{mixa['ehv']}件でした。管区ごとに並べると、件数にも、内訳にも差があります。",
                 fig_mix(d, "ja"),
                 "言葉の説明: 「管区」は、電力会社ごとの地域です。北海道から九州まで9つあります。「高圧」は出力がおおむね2MW未満、「特別高圧」はそれより大きい蓄電所です。「完成渡し」は蓄電所を建てて引き渡す売り方、「権利渡し」は土地と電力の接続の権利を引き渡す売り方です。"),
            _sec("weekly", "図2　数え始めた週からの、売り案件の数",
                 f"{ws[0]['week'][:4]}年{int(ws[0]['week'][5:7])}月{int(ws[0]['week'][8:10])}日の週は{ws[0]['n']}件、{int(ws[-1]['week'][5:7])}月{int(ws[-1]['week'][8:10])}日の週は{ws[-1]['n']}件でした。当社が一覧に載せた作業の波を含む数です。",
                 fig_weekly(d, "ja")),
            _sec("stage", "図3　管区ごとに、工事費負担金を支払済と分かる案件の割合",
                 f"工事費負担金は、蓄電所を電線につなぐ工事のために、送配電会社へ払うお金です。全国では{sa['all']['n']}件のうち{sa['all']['paid']}件（{bs.pct(sa['all']['paid'], sa['all']['n'])}%）が、支払済と分かる案件でした。",
                 bs.fig_stage(sv, "ja")),
            _sec("cod", "図4　運転開始の見込みの時期",
                 f"運転開始の見込みの月が{bs.ja_ym(d['asOf'][:7])}か、それより後の売り案件は{c['n']}件です。半年ごとに並べました。",
                 fig_cod(d, "ja")),
            _sec("lead", "図5　連系までの月数は、管区・電圧・渡し方でどれだけ違うか",
                 f"送配電会社の回答書に書かれた連系までの月数の中央値は、管区ごとに、{lead_list}でした。"
                 + (f"電圧で分けると、高圧は{bs.n_(lv['高圧']['median'])}か月、特別高圧は{bs.n_(lv['特別高圧']['median'])}か月です。" if "高圧" in lv and "特別高圧" in lv else "")
                 + (f"渡し方で分けると、完成渡しは{bs.n_(ls['完成渡し']['median'])}か月、権利渡しは{bs.n_(ls['権利渡し']['median'])}か月です。" if "完成渡し" in ls and "権利渡し" in ls else ""),
                 fig_lead(d, "ja"),
                 "言葉の説明: 「連系」は、蓄電所が電線につながって、電気を出し入れできるようになることです。"),
            _sec("gap", "図6　買主のリクエストと、いまある売り案件のずれ",
                 "買主のリクエストは、「こういう案件を探しています」という条件の一覧です。リクエストが書いた条件と、いまある売り案件を、同じ図に並べました。"
                 + (f"渡し方を書いたリクエスト{g['saleSet']}件のうち、権利渡しを挙げたのは{sale['権利渡し']['req']}件です。売り案件{g['listings']}件のうち、権利渡しに合うのは{sale['権利渡し']['list']}件でした。" if "権利渡し" in sale else ""),
                 fig_gap(d, "ja")),
            _sec("match", "図7　条件を足すごとに、合う売り案件はいくつ残るか",
                 f"リクエスト1件ごとに、書いてある条件を1つずつ足しました。合う売り案件は、管区（エリア）だけなら中央値で{bs.n_(fn[1]['median'])}件、5つの条件を全部足すと{bs.n_(fn[-1]['median'])}件でした。",
                 bs.fig_funnel(sv, "ja")),
        ]
        if ms:
            f0, l0 = ms[0], ms[-1]
            secs.append(_sec("frame", f"図8　需給調整市場の「蓄電池向けの枠」の{d['year']}年（全国・月ごと）",
                             f"{ym_lab(f0['month'], 'ja')}は、送配電会社が買う量100に対して、申し込みが{p1(f0['per100'])}でした。値段の平均は{f0['yen']:.2f}円でした。"
                             f"{ym_lab(l0['month'], 'ja')}は、申し込みが{p1(l0['per100'])}、値段の平均は{l0['yen']:.2f}円でした。これは過去の月の結果で、これからの値段を示すものではありません。",
                             fig_frame_monthly(d, "ja"),
                             "言葉の説明: 電気は、使う量と作る量がいつも同じでないと、止まります。ずれをすぐ直せるように、送配電会社が発電所や蓄電池の「待機」を買う場が、需給調整市場です。「蓄電池向けの枠」は、いちばん速い待機（一次調整力）のうち、専用の通信線を引かなくても参加できる枠です（正式には「オフライン枠」）。値段は、1kWの設備を30分待機させた時に受け取る額です。"))
        if ba:
            secs.append(_sec("frame-areas", f"図9　管区ごとの値段の平均（{ym_lab(ba['month'], 'ja')}）",
                             f"同じ月でも、値段の平均は管区で違いました。{ym_lab(ba['month'], 'ja')}の蓄電池向けの枠は、" + "、".join(f"{r['area']}{r['frame']:.2f}円" for r in ba["rows"] if r["frame"] is not None) + "でした。管区ごとの理由は、毎朝のページに書いています。",
                             fig_frame_area(d, "ja")))
        if sched:
            secs.append(f"""<section class="md" id="schedule"><div class="container">
  <h2 class="md-h">{d['year'] + 1}年に決まっている予定</h2>
  <p class="md-lead">制度の日付のうち、公表された資料で決まっているものです。蓄電所の市場ノートが毎朝取り直している「決まっている予定」（これから3か月）から、{d['year'] + 1}年の分を並べました。</p>
  <p class="md-note">言葉の説明: 「必要量」は、送配電会社が「これだけ待機が要る」と前もって決めて、公表している量です。月ごとに決まっています。待機には、反応の速さで種類があります。いちばん速いのが一次調整力です。</p>
  {sched}
  <p class="md-note" style="margin-top:12px">その先の予定は、<a href="/research/flash#schedule">蓄電所の市場ノート 見通し</a>に、決まり次第のせます。</p>
</div></section>
""")
        body = f"""{bmd.nav_crumbs(crumb)}
<section class="hero"><div class="container">
  <div class="section-label">年のまとめ・{bs.ja_day(d['asOf'])}時点</div>
  <h1>{name}</h1>
  <p class="sv-sub">{_esc(tx['sub'])}</p>
  <p>蓄電所マーケット（ベスマ）は、系統用蓄電池（蓄電所）を買いたい会社と売りたい会社をつなぐ売買の場です。このまとめは、毎月の定点「蓄電所マーケット調べ」の特別号です。{d['year']}年の終わりに、売り案件と買主のリクエストを、管区・電圧・渡し方ごとに数えました。売り案件は<a href="{top_}" target="_top" data-cta="hero" data-cta-target="market">蓄電所マーケットの一覧</a>で、登録なしで見られます。数は<a href="#download">CSV</a>でも取れます（<a href="{alt}" hreflang="en">English</a>）。</p>
  <ul class="sv-three">{"".join(f"<li>{x}</li>" for x in tx['three'])}</ul>
</div></section>
{"".join(secs)}<section class="md" id="entrances"><div class="container">
  <h2 class="md-h">蓄電所マーケットで、案件を見る</h2>
  <ul class="sv-ent">{"".join(f'<li><a href="{h}" target="_top" data-cta="body" data-cta-target="market">{_esc(t)} &rarr;<span>{_esc(s)}</span></a></li>' for h, t, s in ent)}</ul>
  <p class="md-note" style="margin-top:12px">蓄電所マーケットの案件の一覧は、登録なしで見られます。価格と資料は、無料の登録のあとで見られます。</p>
</div></section>
<section class="md" id="overview"><div class="container">
  <h2 class="md-h">【調査の概要】</h2>
  {overview(d, 'ja')}
</div></section>
<section class="md" id="download"><div class="container">
  <h2 class="md-h">データのダウンロードと、この数字を引く時は</h2>
  <p class="md-lead">図の数は、CSV で取れます（UTF-8・BOM 付き）。出した数は、発行した時点のまま動かしません。価格・案件名・所在地は入っていません。</p>
  <ul class="md-dl"><li><a href="{csv_u}" download>このまとめの数（CSV）</a><small>図1〜図9の数・母数・時点</small></li></ul>
  {bmd.cite_html("ja", name, BASE + path, d['asOf'])}
  <p class="md-note" style="margin-top:12px">記事や資料では「サイエンスエックス『{name}』」のように書いていただければ足ります。図は、出典を書けばそのままお使いいただけます（<a href="/press">引用・転載ガイド</a>）。毎月の号は<a href="{idx}">蓄電所マーケット調べの一覧</a>に。</p>
</div></section>
{bmd.CTA}{bmd.FOOTER}
</body>
</html>
"""
    else:
        ent = [(top_, "See all listings", "With photos, no registration needed"),
               (f"{mk}/catalog/voltage/high-voltage/completed?src={src}", "See high-voltage completed-build listings", "The largest group in Figure 1"),
               (f"{mk}/needs?src={src}", "See the buyer requests", "The buyers' conditions behind Figures 6 and 7")]
        secs = [
            _sec("areas", "Figure 1. Listings by grid area, with voltage class and deal type",
                 f"There are {nl} listings: {mixa['hvDone']} high-voltage completed-build, {mixa['hvRight']} high-voltage transfer of rights and {mixa['ehv']} extra-high voltage. Both the counts and the mix differ by grid area.",
                 fig_mix(d, "en"),
                 "Terms: Japan has nine grid areas, one per regional grid operator, from Hokkaido to Kyushu. High voltage is, broadly, plants under 2 MW; extra-high voltage is larger. A completed-build handover means the plant is built and then handed over; a transfer of rights means the land and the grid connection rights are handed over."),
            _sec("weekly", "Figure 2. Listings by week since counting began",
                 f"There were {ws[0]['n']} listings in the week of {ws[0]['week']} and {ws[-1]['n']} in the week of {ws[-1]['week']}. The figures include the effect of when we added projects to the list.",
                 fig_weekly(d, "en")),
            _sec("stage", "Figure 3. Share of listings shown as having paid the grid connection cost, by grid area",
                 f"The grid connection cost is what a project pays the grid operator for the works that connect the plant to the grid. Across all areas, {sa['all']['paid']} of {sa['all']['n']} listings ({bs.pct(sa['all']['paid'], sa['all']['n'])}%) are shown as paid.",
                 bs.fig_stage(sv, "en")),
            _sec("cod", "Figure 4. Planned start of operation",
                 f"{c['n']} listings have a planned month of start in {bs.en_ym(d['asOf'][:7])} or later. They are shown by half-year.",
                 fig_cod(d, "en")),
            _sec("lead", "Figure 5. Months to grid connection by grid area, voltage class and deal type",
                 f"The median months to grid connection written in grid operators' replies, by area: {lead_list}."
                 + (f" By voltage class: high voltage {bs.n_(lv['高圧']['median'])}, extra-high voltage {bs.n_(lv['特別高圧']['median'])}." if "高圧" in lv and "特別高圧" in lv else "")
                 + (f" By deal type: completed-build {bs.n_(ls['完成渡し']['median'])}, transfer of rights {bs.n_(ls['権利渡し']['median'])}." if "完成渡し" in ls and "権利渡し" in ls else ""),
                 fig_lead(d, "en")),
            _sec("gap", "Figure 6. Buyer requests versus the listings available",
                 "A buyer request lists the conditions of the projects a buyer is looking for. The chart puts the conditions stated in requests next to the listings available."
                 + (f" Of the {g['saleSet']} requests stating a deal type, {sale['権利渡し']['req']} name transfer of rights; {sale['権利渡し']['list']} of {g['listings']} listings can be bought that way." if "権利渡し" in sale else ""),
                 fig_gap(d, "en")),
            _sec("match", "Figure 7. How many listings remain as a buyer's conditions are added",
                 f"For each request we added its stated conditions one at a time. The matching listings fall from a median of {bs.n_(fn[1]['median'])} on grid area alone to {bs.n_(fn[-1]['median'])} with all five conditions.",
                 bs.fig_funnel(sv, "en")),
        ]
        if ms:
            f0, l0 = ms[0], ms[-1]
            secs.append(_sec("frame", f"Figure 8. The balancing market's battery category in {d['year']} (national, by month)",
                             f"In {ym_lab(f0['month'], 'en')}, {p1(f0['per100'])} was offered per 100 of volume bought, at an average price of {f0['yen']:.2f} yen. "
                             f"In {ym_lab(l0['month'], 'en')}, it was {p1(l0['per100'])} and {l0['yen']:.2f} yen. These are results for past months and do not indicate future prices.",
                             fig_frame_monthly(d, "en"),
                             "Terms: in the balancing market, grid operators buy “standby” from power plants and batteries so that supply and demand can be rebalanced at once. The battery category is the part of the fastest product (primary reserve) that can be joined without a dedicated communication line (officially the “offline” category). The price is what 1 kW of capacity receives for standing by for 30 minutes."))
        if ba:
            secs.append(_sec("frame-areas", f"Figure 9. Average price by grid area ({ym_lab(ba['month'], 'en')})",
                             f"Within the same month, the average price differed by grid area. Battery category, {ym_lab(ba['month'], 'en')}: " + ", ".join(f"{an(r['area'], 'en')} {r['frame']:.2f}" for r in ba["rows"] if r["frame"] is not None) + " yen. The reasons by area are covered on the daily page.",
                             fig_frame_area(d, "en")))
        if sched:
            secs.append(f"""<section class="md" id="schedule"><div class="container">
  <h2 class="md-h">Dates already fixed for {d['year'] + 1}</h2>
  <p class="md-lead">Regulatory dates fixed in published documents, taken from the “fixed schedule” (next three months) that Battery Storage Market Notes refreshes every morning.</p>
  {sched}
  <p class="md-note" style="margin-top:12px">Later dates are added to <a href="/en/research/flash#schedule">Battery Storage Market Notes: Daily Outlook</a> as they are fixed.</p>
</div></section>
""")
        body = f"""{bmd.nav_crumbs(crumb)}
<section class="hero"><div class="container">
  <div class="section-label">Year in review &middot; as of {bs.en_day(d['asOf'])}</div>
  <h1>{name}</h1>
  <p class="sv-sub">{_esc(tx['sub'])}</p>
  <p>Chikudensho Market is a marketplace in Japan that connects companies that want to buy grid-scale battery storage (BESS) projects with companies that want to sell them. This review is a special issue of the monthly Chikudensho Market Survey: at the end of {d['year']}, it counts the projects for sale and the buyer requests by grid area, voltage class and deal type. The listings can be browsed on <a href="{top_}" target="_top" data-cta="hero" data-cta-target="market">Chikudensho Market</a> without registering. The figures are also available as <a href="#download">CSV</a> (<a href="{alt}" hreflang="ja">日本語</a>).</p>
  <ul class="sv-three">{"".join(f"<li>{x}</li>" for x in tx['three'])}</ul>
</div></section>
{"".join(secs)}<section class="md" id="entrances"><div class="container">
  <h2 class="md-h">Browse the projects on Chikudensho Market</h2>
  <ul class="sv-ent">{"".join(f'<li><a href="{h}" target="_top" data-cta="body" data-cta-target="market">{_esc(t)} &rarr;<span>{_esc(s)}</span></a></li>' for h, t, s in ent)}</ul>
  <p class="md-note" style="margin-top:12px">Listings on Chikudensho Market can be browsed without registering. Prices and documents are shown after free registration.</p>
</div></section>
<section class="md" id="overview"><div class="container">
  <h2 class="md-h">About this survey</h2>
  {overview(d, 'en')}
</div></section>
<section class="md" id="download"><div class="container">
  <h2 class="md-h">Download the data, and how to cite it</h2>
  <p class="md-lead">The figures behind the charts are available as CSV (UTF-8 with BOM). Published figures stay as they were at publication. No prices, project names or sites are included.</p>
  <ul class="md-dl"><li><a href="{csv_u}" download>Figures in this review (CSV)</a><small>Figures 1 to 9, with bases and dates</small></li></ul>
  {bmd.cite_html("en", name, BASE + path, d['asOf'])}
  <p class="md-note" style="margin-top:12px">Monthly issues are listed on the <a href="{idx}">Chikudensho Market Survey</a> page.</p>
</div></section>
{bmd.EN_CTA_MD}{bmd.EN_FOOTER}
</body>
</html>
"""
    return bs.page_head(lang, tx["title"], tx["desc"], path, alt, jsonld).replace("</style>", CSS + "</style>", 1) + body


def index_li(d, lang):
    """号の一覧（/research/survey）に足す、年のまとめの1行。"""
    J = lang == "ja"
    p = ("/research/survey/" if J else "/en/research/survey/") + d["issue"]
    tx = texts(d, lang)
    nl = d["survey"]["listings"]["n"]
    meta = (f'{bs.ja_day(d["asOf"])}時点・売り案件{nl}件・年のまとめ・CSV あり' if J else f'As of {bs.en_day(d["asOf"])} &middot; {nl} listings &middot; year in review &middot; CSV')
    return f'<li><a class="t" href="{p}">{name_of(d, lang)}</a><div class="d">{meta}</div><p>{_esc(tx["sub"])}</p></li>'


def outputs(annuals):
    pages = {}
    for d in annuals:
        i = d["issue"]
        pages[f"research/survey/{i}/index.html"] = render_annual(d, "ja")
        pages[f"en/research/survey/{i}/index.html"] = render_annual(d, "en")
        pages[csv_path(d, "ja").lstrip("/")] = annual_csv(d, "ja")
        pages[csv_path(d, "en").lstrip("/")] = annual_csv(d, "en")
    return pages


def main():
    year = int(bs._arg("--year") or datetime.date.today().year)
    if "--fetch" in sys.argv:
        as_of = bs._arg("--as-of") or datetime.date.today().isoformat()
        p = annual_path(year)
        if os.path.exists(p) and "--force" not in sys.argv:
            print(f"NG {year}年のまとめの控えがもうある（出した数は動かさない）。出す前の焼き直しと、間違いを直す時だけ --force。", file=sys.stderr)
            return 2
        try:
            d = fetch(year, as_of)
        except (OSError, ValueError, KeyError) as e:
            print(f"NG 数えられなかった（控えは作っていない）: {e}", file=sys.stderr)
            return 2
        if not d["frame"]["monthly"] or not d["lead"]["byArea"] or not d["weekly"]:
            print("NG 元の頁から読めない節がある（月報の数字・月数・週ごとの推移のどれかが空）。控えは作っていない。", file=sys.stderr)
            return 2
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(bs.issue_text(d))
        print(f"[ok] {year}年のまとめの控えを書いた: 売り案件 {d['survey']['listings']['n']}件・リクエスト {d['survey']['requests']['n']}件・時点 {as_of}")
    return bs.main_bake("--check" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
