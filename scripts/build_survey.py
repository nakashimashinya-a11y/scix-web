#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""毎月の定点「蓄電所マーケット調べ」の頁（/research/survey/<YYYY-MM>・英語 /en/research/survey/<YYYY-MM>）を作る。

2026-12-06 新設。記者が引けるのは「独自の数えで比べた結果が1つ」ある、住所の動かない定点の頁。
市場データ（/market-data・毎朝焼き直す）と違い、号は発行した時点の数のまま動かさない（毎朝の同期には乗せない）。

元: 蓄電所マーケットの、登録なしで読める公開の口（/market-data のカードの段と同じ元）
  /api/open/cards   販売中の案件のカード（使う欄: 管区 area・電圧 voltage・渡し方 saleType・電力の手続きの段 gs.level・運転開始の見込み op）
  /api/open/needs   買主のリクエスト（使う欄: rows の grid_area・voltage・sale_type・grid_stage・cod の値）
  年のまとめ（/research/survey/<YYYY>-annual）は build_survey_annual.py が同じ部品で作り、控え <YYYY>-annual.json があればここの焼き直しに一緒に乗る。
  価格・案件名・番号・市区町村・写真・見た人の数・買主の属性は読んでも数えに使わず、控えにも頁にも書かない（O16-19・O07-60）。

数えるもの（count()）:
  1. 買主のリクエスト1件ごとに、書いてある条件を1つずつ足して、合う売り案件の数（エリア → 電圧 → 渡し方 → 手続きの段 → 運転開始の期限）。
     リクエスト全体の中央値・最小・最大・真ん中の半分（四分位）と、全条件で合う数の区切りごとのリクエストの数。
  2. 管区ごとに、工事費負担金が支払済以上と分かる案件・それより前の段の案件・段の表示のない案件の数。
  3. 高圧の完成渡し（2027年1月号から「両方」は含めない＝蓄電所マーケットの「高圧・完成渡し」の入口の頁と同じ数え方。2026年12月号は含めた数のまま＝号の数は発行した時点のまま動かさない。控えの hvCompleted.excludesBoth で見分ける）で、負担金支払済以上かつ運転開始の見込みが時点の月の12か月先まで（運転中を含む）の数を、管区ごとに。
  決め: 運転開始の見込みが空の案件は期限の条件に合わない扱い・「両方」の案件はどちらの渡し方にも合う扱い・必須と「あれば」は区別しない・
        段の表示のない案件は段の条件に合わない扱い・件数が MIN_AREA 未満の管区は「そのほかの管区」にまとめる（まとめた管区の名前は書かない）。

置く物:
  scripts/data/survey/<YYYY-MM>.json            号の数の控え（区分ごとの数だけ。番号・名前・市区町村は持たない）。号の正本＝頁と CSV はここから焼く
  research/survey/<YYYY-MM>/index.html          号（日本語）
  en/research/survey/<YYYY-MM>/index.html       号（英語）
  research/survey/index.html・en/research/survey/index.html   号の一覧
  files/market-data/survey-<YYYY-MM>.csv・-en.csv   号の数（UTF-8 BOM 付き・CRLF）
  sitemap.xml                                     上の頁の行（無ければ足す・lastmod は今の値を残す）

使い方（毎月の初めの営業日に、1つ目を流すだけ）:
    python3 scripts/build_survey.py --issue 2027-01 --fetch     # 公開の口を読んで号の控えを作り、頁と CSV を焼く（号が既にあれば止まる）
    python3 scripts/build_survey.py                              # 控えから全部の号を焼き直す（数は変わらない。文や見た目を直した時）
    python3 scripts/build_survey.py --check                      # 書かずに、ずれているかだけ見る（ずれていれば 1）
    python3 scripts/build_survey.py --issue 2026-12 --fetch --force   # 号の数を取り直す（出した号の数を動かすので、間違いを直す時だけ）
流したあと: python3 scripts/build_llms_txt.py（llms.txt）・python3 scripts/selftest_survey.py（検査）。
"""
from __future__ import annotations  # launchd・CI の python3 は 3.9

import datetime
import json
import os
import re
import statistics
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_market_data as bmd  # noqa: E402  頭・下の帯・引用の箱・CSV の型は市場データの頁と同じ物を使う
import eprx_credit  # noqa: E402  取引所（EPRX）の出典の字と免責事項
import xdefault  # noqa: E402  hreflang の x-default（言葉の対がある頁だけ）
from inject_stats import _esc  # noqa: E402

BASE = bmd.BASE
CARDS_API = "https://dealroom.scix.co.jp/api/open/cards?lang=ja"
NEEDS_API = "https://dealroom.scix.co.jp/api/open/needs"
MARKET = "https://dealroom.scix.co.jp"
DATA_DIR = "scripts/data/survey"
CSV_DIR = "files/market-data"
AREA_ORDER = ["北海道", "東北", "東京", "中部", "北陸", "関西", "中国", "四国", "九州"]   # 管区の並びはどの図でもこの順（値で並べ替えない）
MIN_AREA = 10          # 件数がこれ未満の管区は「そのほかの管区」にまとめる（区分ごとの数が個別の案件を指さないように）
OTHER = "そのほかの管区"
PAID_LEVEL = 5         # 電力の手続きの段: 0 接続検討の回答 … 4 本回答 / 5 工事費負担金 支払済 / 6 完工 / 7 需給調整市場（-1 は段の表示なし）
SOON_MONTHS = 12       # 「運転開始が近い」＝見込みが、時点の月の12か月先の月まで（運転中を含む）
# 買主のリクエストの「電力の手続き」の選択肢 → 案件の段の下限（蓄電所マーケットの選択肢と同じ言葉。知らない言葉が来たら止まる）
NEED_STAGE = {"接続検討結果あり": 0, "保証金支払済": 2, "本回答あり": 4, "工事負担金支払済": 5, "完工済み": 6, "需給調整参加済み": 7}
STEP_KEYS = ["all", "grid_area", "voltage", "sale_type", "grid_stage", "cod"]
BUCKETS = [("lt5", 0, 5), ("5to9", 5, 10), ("10to49", 10, 50), ("ge50", 50, None)]

C_PAID, C_BEFORE, C_NONE = "#0F7A52", "#2F7FD6", "#C9CED6"   # 図の色（skills の検査で確かめた組: 緑と青は色覚の型を問わず見分けられる。灰は「分からない」）


# ---------------------------------------------------------------- 数える（ネットを使わない・試験はここを見る）
def ym_add(ym, k):
    t = int(ym[:4]) * 12 + int(ym[5:7]) - 1 + k
    return "%04d-%02d" % (t // 12, t % 12 + 1)


def _row(need, key):
    for r in need.get("rows") or []:
        if r.get("k") == key:
            return (r.get("value") or "").strip()
    return ""


def _level(card):
    lv = (card.get("gs") or {}).get("level")
    return lv if isinstance(lv, int) else -1


def _cod_ym(card):
    """運転開始の見込みの年月。運転中は 'RUN'、見込みが空なら None。"""
    op = card.get("op") or {}
    if op.get("running"):
        return "RUN"
    m = re.match(r"^(\d{4}-\d{2})", str(op.get("cod") or ""))
    return m.group(1) if m else None


def _by(card, lim):
    k = _cod_ym(card)
    return k == "RUN" or (k is not None and k <= lim)


def need_stage_level(v):
    base = re.sub(r"（またはその先）$", "", v)
    if base not in NEED_STAGE:
        raise ValueError("買主のリクエストの手続きの段に、知らない言葉がある: " + v)
    return NEED_STAGE[base]


def need_cod_limit(v):
    m = re.match(r"^(\d{4})年(\d{1,2})月まで$", v)
    if not m:
        raise ValueError("買主のリクエストの運転開始の期限に、知らない形がある: " + v)
    return "%s-%02d" % (m.group(1), int(m.group(2)))


def need_steps(need, cards):
    """リクエスト1件について、条件を1つずつ足した時に合う売り案件の数（STEP_KEYS の順）。書いていない条件は絞らない。"""
    cur, out = list(cards), [len(cards)]
    v = _row(need, "grid_area")
    if v:
        s = set(v.split("・"))
        cur = [c for c in cur if c.get("area") in s]
    out.append(len(cur))
    v = _row(need, "voltage")
    if v:
        s = set(v.split("・"))
        cur = [c for c in cur if c.get("voltage") in s]
    out.append(len(cur))
    v = _row(need, "sale_type")
    if v:
        s = set(v.split("・"))
        cur = [c for c in cur if c.get("saleType") == "両方" or c.get("saleType") in s]
    out.append(len(cur))
    v = _row(need, "grid_stage")
    if v:
        lv = need_stage_level(v)
        cur = [c for c in cur if _level(c) >= lv]
    out.append(len(cur))
    v = _row(need, "cod")
    if v:
        lim = need_cod_limit(v)
        cur = [c for c in cur if _by(c, lim)]
    out.append(len(cur))
    return out


def _num(x):
    """整数になる数は整数で持つ（控えの字を安定させる）。"""
    x = float(x)
    return int(x) if x == int(x) else round(x, 2)


def _spread(xs):
    xs = sorted(xs)
    if len(xs) >= 2:
        q = statistics.quantiles(xs, n=4, method="inclusive")
        q1, q3 = q[0], q[2]
    else:
        q1 = q3 = xs[0]
    return {"median": _num(statistics.median(xs)), "min": xs[0], "max": xs[-1], "q1": _num(q1), "q3": _num(q3)}


def _area_rows(cards, cell):
    """管区ごとの行（AREA_ORDER の順）。件数が MIN_AREA 未満の管区は OTHER の1行にまとめる。cell(案件の配列) → 数の dict。"""
    rows, small = [], []
    for a in AREA_ORDER:
        xs = [c for c in cards if c.get("area") == a]
        if len(xs) >= MIN_AREA:
            rows.append(dict(area=a, **cell(xs)))
        else:
            small += xs
    small += [c for c in cards if c.get("area") not in AREA_ORDER]
    if small:
        rows.append(dict(area=OTHER, **cell(small)))
    return rows


def count(cards, needs, as_of, generated_at=""):
    """公開のカードとリクエスト → 号の数の控え（区分ごとの数だけ）。"""
    if not cards or not needs:
        raise ValueError("カードかリクエストが空（数えない）")
    lim = ym_add(as_of[:7], SOON_MONTHS)
    steps = [need_steps(n, cards) for n in needs]
    final = [s[-1] for s in steps]
    funnel = {"steps": [dict(key=k, **_spread([s[i] for s in steps])) for i, k in enumerate(STEP_KEYS)],
              "buckets": {k: sum(1 for f in final if f >= lo and (hi is None or f < hi)) for k, lo, hi in BUCKETS},
              "lt10": sum(1 for f in final if f < 10), "zero": sum(1 for f in final if f == 0)}

    def stage_cell(xs):
        return {"n": len(xs), "paid": sum(1 for c in xs if _level(c) >= PAID_LEVEL),
                "before": sum(1 for c in xs if 0 <= _level(c) < PAID_LEVEL), "none": sum(1 for c in xs if _level(c) < 0)}

    def hv_cell(xs):
        return {"n": len(xs), "paid": sum(1 for c in xs if _level(c) >= PAID_LEVEL), "soon": sum(1 for c in xs if _by(c, lim)),
                "both": sum(1 for c in xs if _level(c) >= PAID_LEVEL and _by(c, lim))}
    hv = [c for c in cards if c.get("voltage") == "高圧" and c.get("saleType") == "完成渡し"]   # 「両方」は入れない＝マーケットの入口の頁の件数と同じ
    both = [c for c in hv if _level(c) >= PAID_LEVEL and _by(c, lim)]
    return {
        "issue": as_of[:7], "asOf": as_of, "sourceGeneratedAt": generated_at,
        "source": {"cards": MARKET + "/api/open/cards", "needs": MARKET + "/api/open/needs"},
        "listings": {"n": len(cards), "withStage": sum(1 for c in cards if _level(c) >= 0),
                     "withCod": sum(1 for c in cards if _cod_ym(c) is not None), "running": sum(1 for c in cards if _cod_ym(c) == "RUN")},
        "requests": {"n": len(needs), "set": {k: sum(1 for n in needs if _row(n, k)) for k in STEP_KEYS[1:]}},
        "funnel": funnel,
        "stageByArea": {"rows": _area_rows(cards, stage_cell), "all": stage_cell(cards)},
        "hvCompleted": {"codLimit": lim, "rows": _area_rows(hv, hv_cell), "all": hv_cell(hv), "excludesBoth": True,
                        "bothRunning": sum(1 for c in both if _cod_ym(c) == "RUN"),
                        "bothPastDue": sum(1 for c in both if _cod_ym(c) != "RUN" and _cod_ym(c) < as_of[:7])},
    }


# ---------------------------------------------------------------- 読む・控え
def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "scix-web-build/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch(as_of):
    c = _get(CARDS_API)
    n = _get(NEEDS_API)
    cards, needs = c.get("cards"), n.get("needs")
    if not isinstance(cards, list) or not isinstance(needs, list):
        raise ValueError("公開の口の形が変わった（cards・needs が配列でない）")
    return count(cards, needs, as_of, str(c.get("generatedAt") or ""))


def issue_path(issue):
    return os.path.join(ROOT, DATA_DIR, issue + ".json")


def issue_text(d):
    return json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def load_issues():
    """号の控えを新しい順に。"""
    d = os.path.join(ROOT, DATA_DIR)
    out = []
    for f in sorted(os.listdir(d), reverse=True) if os.path.isdir(d) else []:
        if re.match(r"^\d{4}-\d{2}\.json$", f):
            with open(os.path.join(d, f), encoding="utf-8") as fh:
                out.append(json.load(fh))
    return out


# ---------------------------------------------------------------- 言葉
EN_AREA = dict(bmd.EN_AREA, **{OTHER: "Other areas"})
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def n_(v):
    """数の字（8.5 は 8.5・24.0 は 24・1,234）。"""
    v = _num(v)
    return f"{v:,}" if isinstance(v, int) else f"{v:,.1f}".rstrip("0").rstrip(".") if v == round(v, 1) else f"{v:,.2f}"


def pct(a, b):
    return round(a * 100 / b) if b else 0


def ja_ym(ym):
    return f"{int(ym[:4])}年{int(ym[5:7])}月"


def ja_day(d):
    return f"{int(d[:4])}年{int(d[5:7])}月{int(d[8:10])}日"


def en_ym(ym):
    return f"{MONTH[int(ym[5:7]) - 1]} {ym[:4]}"


def en_day(d):
    return f"{int(d[8:10])} {MONTH[int(d[5:7]) - 1]} {d[:4]}"


def jst_time(iso):
    """公開の口の作られた時刻（UTC の ISO）→ 日本時間の (日付, 時:分)。読めなければ None。"""
    try:
        t = datetime.datetime.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S") + datetime.timedelta(hours=9)
        return t.strftime("%Y-%m-%d"), "%d:%02d" % (t.hour, t.minute)
    except (ValueError, TypeError):
        return None


STEP_JA = {"all": "売り案件の全部", "grid_area": "エリアが合う", "voltage": "＋電圧も合う", "sale_type": "＋渡し方も合う",
           "grid_stage": "＋電力の手続きの段階も合う", "cod": "＋運転開始の期限も合う"}
STEP_EN = {"all": "All listings", "grid_area": "Grid area matches", "voltage": "+ voltage class", "sale_type": "+ deal type",
           "grid_stage": "+ grid-procedure stage", "cod": "+ start-of-operation deadline"}
BUCKET_JA = {"lt5": "5件未満", "5to9": "5〜9件", "10to49": "10〜49件", "ge50": "50件以上"}
BUCKET_EN = {"lt5": "Fewer than 5", "5to9": "5 to 9", "10to49": "10 to 49", "ge50": "50 or more"}
SET_JA = {"grid_area": "エリア", "voltage": "電圧", "sale_type": "渡し方", "grid_stage": "電力の手続きの段階", "cod": "運転開始の期限"}
SET_EN = {"grid_area": "grid area", "voltage": "voltage class", "sale_type": "deal type", "grid_stage": "grid-procedure stage",
          "cod": "start-of-operation deadline"}


def area_name(a, lang):
    return a if lang == "ja" else EN_AREA.get(a, a)


def row_of(rows, area):
    return next((r for r in rows if r["area"] == area), None)


# ---------------------------------------------------------------- 図（素の HTML と CSS・JS なし。数は棒の先に1つ、くわしい数は title と CSV）
SV_CSS = """
.sv-wrap{max-width:820px}
.sv-three{list-style:none;padding:0;margin:22px 0 0;max-width:820px;display:grid;gap:12px}
.sv-three li{background:#fff;border:1px solid #E3E8F2;border-left:5px solid #0F7A52;border-radius:12px;padding:14px 18px;font-size:.98rem;line-height:1.85;color:#1F2A48}
.sv-three b{font-weight:800}
.sv-fig{margin:18px 0 0;max-width:820px}
.sv-fig figcaption{font-size:.84rem;color:#555;margin-top:10px;line-height:1.8}
.sv-row{display:grid;grid-template-columns:13.5em 1fr 5.2em;align-items:center;gap:12px;padding:7px 0;font-size:.9rem;line-height:1.5}
.sv-row.is-key .sv-l,.sv-row.is-key .sv-v{font-weight:800}
.sv-l{color:#1F2A48}.sv-l small{display:block;color:#666;font-size:.8em;font-weight:400}
.sv-v{color:#1F2A48;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}.sv-v small{color:#666;font-size:.82em;margin-left:1px;font-weight:400}
.sv-t{position:relative;height:20px;border-left:1px solid #C2C7D0}
.sv-b{display:block;height:100%;min-width:2px;background:#0F7A52;border-radius:0 4px 4px 0}
.sv-q{position:absolute;top:50%;height:0;border-top:2px solid #1F2A48;opacity:.75}
.sv-q::before,.sv-q::after{content:"";position:absolute;top:-6px;height:10px;border-left:2px solid #1F2A48}.sv-q::before{left:0}.sv-q::after{right:0}
.sv-t.is-part{background:#EEF1F5;border-radius:0 4px 4px 0}
.sv-stack{display:flex;gap:2px;height:20px;border-left:1px solid #C2C7D0}
.sv-stack i{display:block;height:100%;min-width:2px}.sv-stack i:last-child{border-radius:0 4px 4px 0}
.sv-row:hover .sv-b,.sv-row:hover .sv-stack i{filter:brightness(1.12)}
.sv-legend{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:.82rem;color:#555;margin:0 0 8px;padding:0;list-style:none}
.sv-legend i{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.sv-legend .sv-qk{display:inline-block;width:18px;height:0;border-top:2px solid #1F2A48;margin-right:6px;vertical-align:4px;opacity:.75}
.sv-dl{max-width:820px;margin:0;font-size:.92rem;line-height:1.9}
.sv-dl dt{font-weight:700;color:#1F2A48;margin-top:14px}.sv-dl dd{margin:2px 0 0;color:#24304A}
.sv-dl dd ul{margin:4px 0 0 1.2em;padding:0}.sv-dl dd li{margin:2px 0}
.sv-ent{list-style:none;padding:0;margin:14px 0 0;max-width:820px;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
.sv-ent a{display:block;height:100%;padding:14px 16px;background:#fff;border:1px solid #E3E8F2;border-radius:12px;text-decoration:none;color:#1F2A48;font-weight:700;font-size:.92rem;line-height:1.6}
.sv-ent a:hover{border-color:#0F7A52}.sv-ent a span{display:block;font-weight:400;font-size:.82rem;color:#555;margin-top:4px}
.sv-list{list-style:none;padding:0;margin:14px 0 0;max-width:820px}
.sv-list li{padding:16px 0;border-bottom:1px solid #E6E6E6}.sv-list a.t{font-weight:800;font-size:1.05rem;color:#1F2A48;text-decoration:none;border-bottom:1px solid #0F7A52}
.sv-list .d{font-size:.82rem;color:#666;margin:4px 0}.sv-list p{font-size:.9rem;color:#24304A;line-height:1.85}
.hero .sv-sub{font-size:1.08rem;font-weight:700;color:#1F2A48;line-height:1.7;margin:0 0 12px;max-width:820px}
@media(max-width:640px){.sv-row{grid-template-columns:8.4em 1fr 4.4em;gap:8px;font-size:.82rem}}
"""


def _w(v, mx):
    return f"{max(v, 0) * 100 / mx:.2f}%" if mx else "0%"


def fig_funnel(d, lang):
    """図1: 条件を足すごとに、合う売り案件の数（リクエスト全体の中央値）。細い線＝真ん中の半分のリクエストが入る幅。"""
    J = lang == "ja"
    L = STEP_JA if J else STEP_EN
    u = "件" if J else ""
    mx = d["listings"]["n"]
    rows = []
    for s in d["funnel"]["steps"]:
        last = s["key"] == "cod"
        tip = (f'{L[s["key"]]}: 中央値 {n_(s["median"])}件（真ん中の半分は {n_(s["q1"])}〜{n_(s["q3"])}件・最小 {s["min"]}件・最大 {s["max"]}件）' if J else
               f'{L[s["key"]]}: median {n_(s["median"])} (middle half {n_(s["q1"])}–{n_(s["q3"])}, min {s["min"]}, max {s["max"]})')
        q = ""
        if s["key"] != "all" and s["q3"] > s["q1"]:
            q = f'<span class="sv-q" style="left:{_w(s["q1"], mx)};width:{_w(s["q3"] - s["q1"], mx)}"></span>'
        rows.append(f'<div class="sv-row{" is-key" if last else ""}" title="{_esc(tip)}"><span class="sv-l">{_esc(L[s["key"]])}</span>'
                    f'<span class="sv-t"><span class="sv-b" style="width:{_w(s["median"], mx)}"></span>{q}</span>'
                    f'<span class="sv-v">{n_(s["median"])}<small>{u}</small></span></div>')
    f = d["funnel"]["steps"]
    a, z = f[1], f[-1]
    label = (f'条件を足すごとの、合う売り案件の数（中央値）。エリアだけで {n_(a["median"])}件、5つの条件を全部足すと {n_(z["median"])}件。' if J else
             f'Matching listings (median) as conditions are added: {n_(a["median"])} on grid area alone, {n_(z["median"])} with all five conditions.')
    legend = (f'<ul class="sv-legend"><li><i style="background:{C_PAID}"></i>買主のリクエスト{d["requests"]["n"]}件の中央値</li>'
              f'<li><span class="sv-qk"></span>リクエストの真ん中の半分が入る幅</li></ul>' if J else
              f'<ul class="sv-legend"><li><i style="background:{C_PAID}"></i>Median across the {d["requests"]["n"]} buyer requests</li>'
              f'<li><span class="sv-qk"></span>Range covering the middle half of the requests</li></ul>')
    cap = ("上から順に、条件を1つずつ足しています。数は、リクエスト1件ごとに合う売り案件を数えて、リクエスト全体の真ん中の値（中央値）を取ったものです。"
           "リクエストに書いていない条件は、絞り込みに使っていません。" if J else
           "Conditions are added one at a time from the top. For each request we counted the listings that match, then took the median across all requests. "
           "A condition a request does not state is not used to narrow the list.")
    return f'<figure class="sv-fig" role="img" aria-label="{_esc(label)}">{legend}{"".join(rows)}<figcaption>{cap}</figcaption></figure>'


def fig_buckets(d, lang):
    """図2: 全部の条件で合う売り案件の数ごとの、リクエストの数。"""
    J = lang == "ja"
    L = BUCKET_JA if J else BUCKET_EN
    b = d["funnel"]["buckets"]
    mx = max(b.values()) or 1
    u = "件" if J else ""
    rows = "".join(
        f'<div class="sv-row" title="{_esc((L[k] + "の売り案件が合うリクエスト: " + str(b[k]) + "件") if J else (L[k] + " matching listings: " + str(b[k]) + " requests"))}">'
        f'<span class="sv-l">{_esc(L[k])}{"<small>合う売り案件の数</small>" if J and i == 0 else ("<small>matching listings</small>" if not J and i == 0 else "")}</span>'
        f'<span class="sv-t"><span class="sv-b" style="width:{_w(b[k], mx)}"></span></span><span class="sv-v">{b[k]}<small>{u}</small></span></div>'
        for i, (k, _, _) in enumerate(BUCKETS))
    label = (f'買主のリクエスト{d["requests"]["n"]}件を、条件を全部満たす売り案件の数で分けた図。10件未満が {d["funnel"]["lt10"]}件。' if J else
             f'The {d["requests"]["n"]} buyer requests grouped by how many listings meet all their conditions; {d["funnel"]["lt10"]} have fewer than 10.')
    cap = (f'棒の長さは、リクエストの数です。合う売り案件が0件のリクエストは{d["funnel"]["zero"]}件でした。' if J else
           f'Bar length is the number of requests. {d["funnel"]["zero"]} requests had no matching listing.')
    return f'<figure class="sv-fig" role="img" aria-label="{_esc(label)}">{rows}<figcaption>{cap}</figcaption></figure>'


def fig_stage(d, lang):
    """図3: 管区ごとの、工事費負担金の支払いの進み具合（100%の帯）。棒の先の数は「支払済と分かる案件」の割合。"""
    J = lang == "ja"
    sa = d["stageByArea"]
    rows = []
    for r in sa["rows"] + [dict(area="__all__", **sa["all"])]:
        is_all = r["area"] == "__all__"
        name = ("全国" if J else "All areas") if is_all else area_name(r["area"], lang)
        sub = f'{r["n"]}件' if J else f'{r["n"]} listings'
        tip = (f'{name}（{r["n"]}件）: 支払済と分かる {r["paid"]}件・それより前の段階 {r["before"]}件・段階の表示なし {r["none"]}件' if J else
               f'{name} ({r["n"]} listings): paid {r["paid"]}, earlier stage {r["before"]}, no stage shown {r["none"]}')
        seg = "".join(f'<i style="flex:{v} 0 0;background:{c}"></i>' for v, c in ((r["paid"], C_PAID), (r["before"], C_BEFORE), (r["none"], C_NONE)) if v)
        rows.append(f'<div class="sv-row{" is-key" if r["area"] == "東京" else ""}" title="{_esc(tip)}"><span class="sv-l">{_esc(name)}<small>{sub}</small></span>'
                    f'<span class="sv-stack">{seg}</span><span class="sv-v">{pct(r["paid"], r["n"])}<small>%</small></span></div>')
    tk = row_of(sa["rows"], "東京")
    label = ((f'管区ごとの、工事費負担金を支払済と分かる案件の割合。' + (f'東京は{tk["n"]}件のうち{tk["paid"]}件（{pct(tk["paid"], tk["n"])}%）。' if tk else "")) if J else
             ('Share of listings shown as having paid the grid connection cost, by grid area.' + (f' Tokyo: {tk["paid"]} of {tk["n"]} ({pct(tk["paid"], tk["n"])}%).' if tk else "")))
    legend = (f'<ul class="sv-legend"><li><i style="background:{C_PAID}"></i>工事費負担金を支払済と分かる（完工・需給調整市場に参加済みを含む）</li>'
              f'<li><i style="background:{C_BEFORE}"></i>それより前の段階と分かる</li><li><i style="background:{C_NONE}"></i>段階の表示なし</li></ul>' if J else
              f'<ul class="sv-legend"><li><i style="background:{C_PAID}"></i>Grid connection cost shown as paid (incl. built / in the balancing market)</li>'
              f'<li><i style="background:{C_BEFORE}"></i>Shown at an earlier stage</li><li><i style="background:{C_NONE}"></i>No stage shown</li></ul>')
    has_other = any(r["area"] == OTHER for r in sa["rows"])
    cap = (("右の数は、その管区の売り案件のうち、支払済と分かる案件の割合です。段階の表示のない案件は「支払っていない」という意味ではありません。"
            + (f"売り案件が{MIN_AREA}件未満の管区は「{OTHER}」にまとめました。" if has_other else "")) if J else
           ("The figure on the right is the share of that area's listings shown as paid. A listing with no stage shown is not necessarily unpaid."
            + (f" Areas with fewer than {MIN_AREA} listings are grouped as “Other areas”." if has_other else "")))
    return f'<figure class="sv-fig" role="img" aria-label="{_esc(label)}">{legend}{"".join(rows)}<figcaption>{cap}</figcaption></figure>'


def fig_hv(d, lang):
    """図4: 高圧の完成渡しのうち、負担金支払済かつ運転開始が近い案件（管区ごと・帯は管区の高圧の完成渡しの全部）。"""
    J = lang == "ja"
    hv = d["hvCompleted"]
    mx = max(r["n"] for r in hv["rows"]) or 1
    u = "件" if J else ""
    rows = []
    for r in hv["rows"]:
        name = area_name(r["area"], lang)
        sub = f'{r["n"]}件のうち' if J else f'of {r["n"]}'
        tip = (f'{name}: 高圧の完成渡し {r["n"]}件・うち負担金支払済 {r["paid"]}件・運転開始が{ja_ym(hv["codLimit"])}まで {r["soon"]}件・両方に当たる {r["both"]}件' if J else
               f'{name}: {r["n"]} high-voltage completed-build listings; cost paid {r["paid"]}; start by {en_ym(hv["codLimit"])} {r["soon"]}; both {r["both"]}')
        rows.append(f'<div class="sv-row{" is-key" if r["area"] == "東京" else ""}" title="{_esc(tip)}"><span class="sv-l">{_esc(name)}<small>{sub}</small></span>'
                    f'<span class="sv-t is-part" style="width:{_w(r["n"], mx)}">' + (f'<span class="sv-b" style="width:{_w(r["both"], r["n"])}"></span>' if r["both"] else "") + '</span>'
                    f'<span class="sv-v">{r["both"]}<small>{u}</small></span></div>')
    a = hv["all"]
    label = (f'高圧の完成渡し{a["n"]}件のうち、工事費負担金を支払済で、{ja_ym(hv["codLimit"])}までに運転を始める見込みの案件は{a["both"]}件。管区ごとの数。' if J else
             f'Of {a["n"]} high-voltage completed-build listings, {a["both"]} have the grid connection cost paid and plan to start by {en_ym(hv["codLimit"])}; by grid area.')
    legend = (f'<ul class="sv-legend"><li><i style="background:{C_PAID}"></i>負担金支払済で、{ja_ym(hv["codLimit"])}までに運転開始の見込み（運転中を含む）</li>'
              f'<li><i style="background:#EEF1F5;border:1px solid #D5DAE2"></i>その管区の高圧の完成渡しの全部</li></ul>' if J else
              f'<ul class="sv-legend"><li><i style="background:{C_PAID}"></i>Cost paid and start of operation by {en_ym(hv["codLimit"])} (incl. operating)</li>'
              f'<li><i style="background:#EEF1F5;border:1px solid #D5DAE2"></i>All high-voltage completed-build listings in the area</li></ul>')
    has_other = any(r["area"] == OTHER for r in hv["rows"])
    cap = ((f'薄い帯の長さが、その管区の高圧の完成渡しの件数です。濃い部分と右の数が、2つの条件の両方に当たる案件です。'
            + (f'高圧の完成渡しが{MIN_AREA}件未満の管区は「{OTHER}」にまとめました。' if has_other else "")) if J else
           ("The pale bar is the number of high-voltage completed-build listings in the area; the dark part and the figure on the right meet both conditions."
            + (f" Areas with fewer than {MIN_AREA} such listings are grouped as “Other areas”." if has_other else "")))
    return f'<figure class="sv-fig" role="img" aria-label="{_esc(label)}">{legend}{"".join(rows)}<figcaption>{cap}</figcaption></figure>'


# ---------------------------------------------------------------- CSV（号の数・UTF-8 BOM 付き・CRLF）
def csv_path(issue, lang):
    return f"/{CSV_DIR}/survey-{issue}" + ("" if lang == "ja" else "-en") + ".csv"


def issue_csv(d, lang):
    J = lang == "ja"
    rows = [["図", "区分", "項目", "値", "単位", "母数", "時点"] if J else ["figure", "category", "item", "value", "unit", "base", "as_of"]]
    as_of = d["asOf"]
    nreq = d["requests"]["n"]
    L, BL = (STEP_JA, BUCKET_JA) if J else (STEP_EN, BUCKET_EN)
    f1 = "1 条件を足すごとの、合う売り案件の数" if J else "1 matching listings as conditions are added"
    for s in d["funnel"]["steps"]:
        for k, name in (("median", "中央値" if J else "median"), ("q1", "下から4分の1の値" if J else "first quartile"),
                        ("q3", "上から4分の1の値" if J else "third quartile"), ("min", "最小" if J else "min"), ("max", "最大" if J else "max")):
            rows.append([f1, L[s["key"]], name, n_(s[k]).replace(",", ""), "件" if J else "listings", f'{nreq}' + ("件のリクエスト" if J else " requests"), as_of])
    f2 = "2 条件を全部満たす売り案件の数ごとの、リクエストの数" if J else "2 requests by number of listings meeting all conditions"
    for k, _, _ in BUCKETS:
        rows.append([f2, BL[k], "リクエストの数" if J else "requests", d["funnel"]["buckets"][k], "件" if J else "requests", f'{nreq}' + ("件のリクエスト" if J else " requests"), as_of])
    f3 = "3 管区ごとの、工事費負担金の支払いの進み具合" if J else "3 grid connection cost payment by grid area"
    sa = d["stageByArea"]
    for r in sa["rows"] + [dict(area="全国" if J else "All areas", **sa["all"])]:
        name = area_name(r["area"], lang)
        for k, item in (("paid", "支払済と分かる（完工・需給調整市場に参加済みを含む）" if J else "shown as paid (incl. built / in the balancing market)"),
                        ("before", "それより前の段階と分かる" if J else "shown at an earlier stage"), ("none", "段階の表示なし" if J else "no stage shown")):
            rows.append([f3, name, item, r[k], "件" if J else "listings", f'{r["n"]}' + ("件" if J else " listings"), as_of])
        rows.append([f3, name, "支払済と分かる案件の割合" if J else "share shown as paid", pct(r["paid"], r["n"]), "%", f'{r["n"]}' + ("件" if J else " listings"), as_of])
    hv = d["hvCompleted"]
    lim = ja_ym(hv["codLimit"]) if J else en_ym(hv["codLimit"])
    f4 = "4 高圧の完成渡しで、負担金支払済かつ運転開始が近い案件" if J else "4 high-voltage completed-build listings with cost paid and near-term start"
    for r in hv["rows"] + [dict(area="全国" if J else "All areas", **hv["all"])]:
        name = area_name(r["area"], lang)
        for k, item in (("paid", "工事費負担金を支払済と分かる" if J else "grid connection cost shown as paid"),
                        ("soon", f"運転開始の見込みが{lim}まで（運転中を含む）" if J else f"start of operation by {lim} (incl. operating)"),
                        ("both", "両方に当たる" if J else "both")):
            rows.append([f4, name, item, r[k], "件" if J else "listings", f'{r["n"]}' + ("件" if J else " listings"), as_of])
    return bmd.csv_text(rows)


# ---------------------------------------------------------------- 頁
def page_head(lang, title, desc, path, alt_path, jsonld):
    """市場データの頁と同じ頭に、言葉の対（日・英）と、この頁の図の CSS を足す。"""
    url, alt = BASE + path, BASE + alt_path
    h = bmd.head(title, desc, path, jsonld)
    me, other = ("ja", "en") if lang == "ja" else ("en", "ja")
    h = h.replace(f'<link rel="alternate" hreflang="ja" href="{url}">',
                  f'<link rel="alternate" hreflang="{me}" href="{url}">\n<link rel="alternate" hreflang="{other}" href="{alt}">', 1)
    if lang == "en":
        h = (h.replace('<html lang="ja">', '<html lang="en">', 1).replace('content="ja_JP"', 'content="en_US"', 1)
             .replace(f"{BASE}/img/ogp-m.png", f"{BASE}/img/ogp-m-en.png"))
    return xdefault.head(h).replace("</style>", SV_CSS + "</style>", 1)


def src_mark(issue, lang):
    """蓄電所マーケットへの入口に付ける出所の印。マーケットの来訪の表が数える形（site-<頁>）にそろえる（?src=survey は other にまとまるため）。"""
    return f"site-survey-{issue}" + ("" if lang == "ja" else "-en")


def texts(d, lang):
    """結論の3行・題・説明（数は控えから）。"""
    J = lang == "ja"
    nl, nreq = d["listings"]["n"], d["requests"]["n"]
    f = d["funnel"]["steps"]
    area_med, all_med = n_(f[1]["median"]), n_(f[-1]["median"])
    sa, hv = d["stageByArea"], d["hvCompleted"]
    tk_hv = row_of(hv["rows"], "東京")
    top = max((r for r in sa["rows"] if r["area"] != OTHER), key=lambda r: r["n"])
    hi = [r for r in sa["rows"] if r["area"] not in (OTHER, top["area"])]   # ほかの管区は決まった順に全部（高い所だけを選ばない）
    lim = hv["codLimit"]
    if J:
        ym = ja_ym(d["issue"])
        title = f"蓄電所マーケット調べ {ym}号｜買主の条件に合う案件は中央値{all_med}件"   # 検索結果で切れない長さ（全角35字ほど）に収める
        sub = f"売りに出ている蓄電所の案件は{nl}件。買主1件の条件を全部当てると、残るのは中央値で{all_med}件でした"
        desc = (f"{ja_day(d['asOf'])}時点の定点。系統用蓄電池（蓄電所）の売り案件{nl}件のうち、買主のリクエスト1件の条件を全部満たすのは中央値で{all_med}件。"
                f"{top['area']}の管区で工事費負担金を支払済と分かる案件は{pct(top['paid'], top['n'])}%。運営 サイエンスエックス。図と CSV つき。")
        three = [
            f"売り案件<b>{nl}件</b>のうち、買主のリクエスト1件が書いた条件（エリア・電圧・渡し方・電力の手続きの段階・運転開始の期限）を全部満たす案件は、"
            f"中央値で<b>{all_med}件</b>でした。エリアだけなら{area_med}件です。リクエスト{nreq}件のうち{d['funnel']['lt10']}件は、合う案件が10件未満でした。",
            f"売り案件がいちばん多い{top['area']}の管区（{top['n']}件）で、工事費負担金を支払済と分かる案件は<b>{top['paid']}件（{pct(top['paid'], top['n'])}%）</b>でした。"
            + "ほかの管区は、" + "、".join(f"{r['area']}{pct(r['paid'], r['n'])}%" for r in hi) + "です。",
            f"高圧の完成渡し{hv['all']['n']}件のうち、工事費負担金を支払済で、{ja_ym(lim)}までに運転を始める見込み（運転中を含む）の案件は<b>{hv['all']['both']}件</b>でした。"
            + (f"東京の管区は{tk_hv['n']}件のうち{tk_hv['both']}件です。" if tk_hv else ""),
        ]
    else:
        ym = en_ym(d["issue"])
        title = f"Japan BESS Listings, {MON[int(d['issue'][5:7]) - 1]} {d['issue'][:4]} | Chikudensho Market Survey"   # 題65字・説明155字の内
        sub = f"{nl} battery storage projects are for sale. Apply all of one buyer's conditions and a median of {all_med} remain."
        desc = (f"As of {en_day(d['asOf'])}: of {nl} battery storage projects for sale in Japan, a median of {all_med} meet "
                f"all conditions of one buyer request. Charts and CSV.")
        three = [
            f"Of <b>{nl} listings</b>, a median of <b>{all_med}</b> meet every condition written in one buyer request (grid area, voltage class, deal type, "
            f"grid-procedure stage and start-of-operation deadline). On grid area alone the median is {area_med}. "
            f"{d['funnel']['lt10']} of the {nreq} requests have fewer than 10 matching listings.",
            f"In the {area_name(top['area'], 'en')} grid area, which has the most listings ({top['n']}), <b>{top['paid']} ({pct(top['paid'], top['n'])}%)</b> are shown as having paid "
            f"the grid connection cost. Other areas: " + ", ".join(f"{area_name(r['area'], 'en')} {pct(r['paid'], r['n'])}%" for r in hi) + ".",
            f"Of {hv['all']['n']} high-voltage completed-build listings, <b>{hv['all']['both']}</b> have the grid connection cost paid and plan to start operating by {en_ym(lim)} "
            f"(including those already operating)." + (f" In the Tokyo grid area it is {tk_hv['both']} of {tk_hv['n']}." if tk_hv else ""),
        ]
    return {"title": title, "sub": sub, "desc": desc, "three": three}


def overview(d, lang):
    """【調査の概要】主体・対象・時点・方法・母数・数え方・注意。"""
    J = lang == "ja"
    nl, nreq = d["listings"]["n"], d["requests"]["n"]
    ls, st, hv = d["listings"], d["requests"]["set"], d["hvCompleted"]
    t = jst_time(d.get("sourceGeneratedAt") or "")
    lim = hv["codLimit"]
    if J:
        when = ja_day(d["asOf"]) + (f"（公開の一覧が作られた時刻: {ja_day(t[0])} {t[1]}・日本時間）" if t else "")
        setline = "・".join(f"{SET_JA[k]} {st[k]}件" for k in STEP_KEYS[1:])
        return f"""<dl class="sv-dl">
  <dt>調査の名前</dt><dd>蓄電所マーケット調べ {ja_ym(d['issue'])}号</dd>
  <dt>調べた者</dt><dd>サイエンスエックス株式会社（蓄電所マーケットの運営会社）</dd>
  <dt>対象</dt><dd>蓄電所マーケット（<a href="{MARKET}/">dealroom.scix.co.jp</a>）に、時点で販売中として公開されていた系統用蓄電池（蓄電所）の売り案件 {nl}件と、公開されていた買主のリクエスト {nreq}件。</dd>
  <dt>時点</dt><dd><time datetime="{_esc(d['asOf'])}">{when}</time></dd>
  <dt>方法</dt><dd>蓄電所マーケットの、登録なしで読める公開の一覧を、機械で数えました。使った項目は、売り案件の管区・電圧・渡し方・電力の手続きの段階・運転開始の見込みと、買主のリクエストに書かれた条件（エリア・電圧・渡し方・電力の手続きの段階・運転開始の期限）です。価格・案件名・所在地は使っていません。</dd>
  <dt>母数</dt><dd>売り案件 {nl}件（電力の手続きの段階の表示があるもの {ls['withStage']}件・運転開始の見込みがあるもの {ls['withCod']}件。うち運転中 {ls['running']}件）。買主のリクエスト {nreq}件（条件を書いている数: {setline}）。</dd>
  <dt>数え方</dt><dd><ul>
    <li>図1・図2: リクエスト1件ごとに、書いてある条件に合う売り案件を数えました。条件は、エリア、電圧、渡し方、電力の手続きの段階、運転開始の期限の順に足しています。書いていない条件は、絞り込みに使っていません。「必須」と「あれば」の区別はせず、書いてある条件は全部当てました。</li>
    <li>電力の手続きの段階の条件（たとえば「工事負担金支払済（またはその先）」）は、売り案件の段階がそこまで進んでいると分かる時だけ、合うと数えました。段階の順は、接続検討の回答、発電調整の申込、保証金、受付番号（MS番号）、本回答、工事費負担金、完工、需給調整市場への参加です。段階の表示のない売り案件は、合わない扱いです。</li>
    <li>運転開始の期限の条件（たとえば「2028年3月まで」）は、売り案件の運転開始の見込みの月がその月まで（その月を含みます）の時と、運転中の時に、合うと数えました。見込みが日付まである時は、月で比べています。見込みのない売り案件は、合わない扱いです。</li>
    <li>渡し方が「両方」（完成渡しでも権利渡しでもよい）の売り案件は、どちらの渡し方の条件にも合う扱いです。渡し方の表示のない売り案件は、渡し方の条件に合わない扱いです。</li>
    <li>図3: 「支払済と分かる」は、電力の手続きの段階が「工事負担金 支払済」「完工済み」「需給調整参加済み」のどれかの売り案件です。</li>
    <li>図4: 高圧の完成渡し（{"渡し方が「両方」のものは含めません。蓄電所マーケットの「高圧・完成渡し」のページと同じ数え方です" if hv.get("excludesBoth") else "渡し方が「両方」のものを含む"}）のうち、上の「支払済と分かる」に当たり、かつ運転開始の見込みが{ja_ym(lim)}まで（時点の月の12か月先まで）か運転中の売り案件です。このうち運転中は{hv['bothRunning']}件、見込みの月が時点より前のままのものは{hv['bothPastDue']}件です。</li>
    <li>中央値は、リクエストを合う売り案件の少ない順に並べた時の、真ん中の値です（偶数の時は真ん中の2つの平均）。</li>
  </ul></dd>
  <dt>読む時の注意</dt><dd><ul>
    <li>日本の市場全体の統計ではありません。蓄電所マーケットに載っている売り案件とリクエストだけを数えた、当社の観測です。</li>
    <li>電力の手続きの段階の表示のない売り案件は、「支払っていない」という意味ではありません（資料から段階が読み取れていない案件です）。このため本文では「支払済と分かる案件」と書いています。</li>
    <li>リクエストには、住宅からの距離や浸水の深さなど、土地の条件を書いたものもあります。この調べでは当てていません。当てると、合う売り案件は同じか、さらに少なくなります。</li>
    <li>同じ買主が、条件の違うリクエストを複数載せている場合があります。</li>
    <li>件数が{MIN_AREA}件未満の管区は、「{OTHER}」にまとめています。</li>
    <li>数は時点のものです。売り案件とリクエストは日々入れ替わります。毎朝の数は<a href="/market-data">売り案件の市場データ</a>に、次の号は次の月の初めに出します。</li>
  </ul></dd>
</dl>"""
    when = en_day(d["asOf"]) + (f" (public list generated at {t[1]} JST on {en_day(t[0])})" if t else "")
    setline = ", ".join(f"{SET_EN[k]} {st[k]}" for k in STEP_KEYS[1:])
    return f"""<dl class="sv-dl">
  <dt>Survey</dt><dd>Chikudensho Market Survey, {en_ym(d['issue'])}</dd>
  <dt>Conducted by</dt><dd>Science X Inc., operator of Chikudensho Market</dd>
  <dt>Scope</dt><dd>{nl} grid-scale battery storage (BESS) projects shown as for sale on Chikudensho Market (<a href="{MARKET}/en">dealroom.scix.co.jp</a>) at the time, and {nreq} buyer requests shown there.</dd>
  <dt>As of</dt><dd><time datetime="{_esc(d['asOf'])}">{when}</time></dd>
  <dt>Method</dt><dd>A machine count of the marketplace's public list, which can be read without registering. Fields used: each listing's grid area, voltage class, deal type, grid-procedure stage and planned start of operation; and each request's stated conditions (grid area, voltage class, deal type, grid-procedure stage, start-of-operation deadline). Prices, project names and sites were not used.</dd>
  <dt>Base</dt><dd>{nl} listings ({ls['withStage']} with a grid-procedure stage shown; {ls['withCod']} with a planned start of operation, of which {ls['running']} already operating). {nreq} buyer requests (requests stating each condition: {setline}).</dd>
  <dt>How we counted</dt><dd><ul>
    <li>Figures 1 and 2: for each request we counted the listings matching its stated conditions, adding them in this order: grid area, voltage class, deal type, grid-procedure stage, start-of-operation deadline. A condition a request does not state is not applied. We did not distinguish “must” from “preferred”: every stated condition was applied.</li>
    <li>A stage condition (for example “grid connection cost paid, or beyond”) is met only when the listing is shown to have reached that stage. The order of stages is: connection study answered, generation-adjustment application, deposit, application (MS) number, final grid answer, grid connection cost, construction completed, in the balancing market. A listing with no stage shown does not match.</li>
    <li>A deadline condition (for example “by March 2028”) is met when the listing's planned month of start is on or before that month (the month itself counts), or the plant is already operating. Where the plan gives a day, we compare by month. A listing with no planned start does not match.</li>
    <li>A listing offered as “either” (completed-build handover or transfer of rights) matches both deal types. A listing with no deal type shown does not match a deal-type condition.</li>
    <li>Figure 3: “shown as paid” means the listing's stage is grid connection cost paid, construction completed, or in the balancing market.</li>
    <li>Figure 4: high-voltage completed-build listings ({"excluding “either”, the same count as the market’s high-voltage completed-build page" if hv.get("excludesBoth") else "including “either”"}) that are “shown as paid” and whose planned start is by {en_ym(lim)} (12 months after the month of the survey) or that are operating. Of these, {hv['bothRunning']} are operating and {hv['bothPastDue']} still show a planned month earlier than the survey month.</li>
    <li>The median is the middle value when the requests are ordered by the number of matching listings (the mean of the two middle values when the count is even).</li>
  </ul></dd>
  <dt>Notes for readers</dt><dd><ul>
    <li>These are not statistics for the whole Japanese market. They are ScienceX's own count of the listings and requests on Chikudensho Market.</li>
    <li>A listing with no stage shown is not necessarily unpaid: the stage could not be read from its documents. That is why we write “shown as paid”.</li>
    <li>Some requests also state land conditions, such as distance from houses or flood depth. They are not applied here; applying them would leave the same number of matches or fewer.</li>
    <li>One buyer may post more than one request with different conditions.</li>
    <li>Grid areas with fewer than {MIN_AREA} listings are grouped as “Other areas”.</li>
    <li>The figures are a snapshot. Listings and requests change daily: daily figures are on <a href="/en/market-data">market data</a>, and the next issue comes out early next month.</li>
  </ul></dd>
</dl>"""


def render_issue(d, lang):
    J = lang == "ja"
    issue = d["issue"]
    path = ("/research/survey/" if J else "/en/research/survey/") + issue
    alt = ("/en/research/survey/" if J else "/research/survey/") + issue
    idx = "/research/survey" if J else "/en/research/survey"
    tx = texts(d, lang)
    nl, nreq = d["listings"]["n"], d["requests"]["n"]
    hv, sa = d["hvCompleted"], d["stageByArea"]
    f = d["funnel"]["steps"]
    name = (f"蓄電所マーケット調べ {ja_ym(issue)}号" if J else f"Chikudensho Market Survey, {en_ym(issue)}")
    org = bmd.ORG if J else bmd.EN_ORG
    csv_u = csv_path(issue, lang)
    crumb = ([("ホーム", "/"), ("市場リサーチ", "/research"), ("蓄電所マーケット調べ", idx), (f"{ja_ym(issue)}号", path)] if J else
             [("Home", "/en"), ("Market Research", "/en/research"), ("Chikudensho Market Survey", idx), (en_ym(issue), path)])
    jsonld = "\n".join([
        bmd.ld({"@context": "https://schema.org", "@type": "Report", "@id": BASE + path + "#report", "url": BASE + path, "headline": name,
                "name": tx["title"], "description": tx["desc"], "inLanguage": lang, "datePublished": d["asOf"], "dateModified": d["asOf"],
                "author": org, "publisher": org, "isPartOf": {"@type": "WebSite", "url": BASE + "/", "name": "ScienceX"},
                "mainEntityOfPage": BASE + path}),
        bmd.ld({"@context": "https://schema.org", "@type": "Dataset", "@id": BASE + path + "#dataset", "name": name,
                "description": (f"蓄電所マーケットに{ja_day(d['asOf'])}時点で公開されていた系統用蓄電池の売り案件{nl}件と買主のリクエスト{nreq}件を数えた定点の調べ。"
                                "買主のリクエストの条件を足すごとの合う売り案件の数、管区ごとの工事費負担金の支払いの進み具合、高圧の完成渡しで負担金支払済かつ運転開始が近い案件の数。"
                                "価格・案件名・所在地は含まない。") if J else
                               (f"A fixed-date count of {nl} grid-scale battery storage listings and {nreq} buyer requests shown on Chikudensho Market on {en_day(d['asOf'])}: "
                                "matching listings as buyer conditions are added, grid connection cost payment by grid area, and high-voltage completed-build listings "
                                "with the cost paid and a near-term start. No prices, project names or sites."),
                "url": BASE + path, "inLanguage": lang, "creator": org, "publisher": org, "isAccessibleForFree": True,
                "datePublished": d["asOf"], "dateModified": d["asOf"], "temporalCoverage": d["asOf"],
                "spatialCoverage": {"@type": "Place", "name": "日本（9電力管内）" if J else "Japan (9 grid areas)"},
                "keywords": (["系統用蓄電池", "蓄電所", "売り案件", "買主のリクエスト", "工事費負担金", "完成渡し", "調査"] if J else
                             ["Japan", "grid-scale battery storage", "BESS", "projects for sale", "buyer requests", "survey"]),
                "measurementTechnique": ("蓄電所マーケットの公開の一覧（登録なしで読める項目）を、時点を決めて数えた集計" if J else
                                         "A count, at a fixed time, of the public list on Chikudensho Market (fields readable without registering)"),
                "creditText": (f"出典: サイエンスエックス株式会社『{name}』{BASE}{path}" if J else f"Source: Science X Inc., “{name}”, {BASE}{path}"),
                "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": BASE + csv_u,
                                  "name": "この号の数（CSV）" if J else "Figures in this issue (CSV)"}],
                "mainEntityOfPage": BASE + path}),
        bmd.ld(bmd.crumbs([(n, BASE + (u if u != "/" else "/")) for n, u in crumb])),
    ])
    src = src_mark(issue, lang)
    mk = MARKET + ("" if J else "/en")
    tk_hv = row_of(hv["rows"], "東京")
    top = max((r for r in sa["rows"] if r["area"] != OTHER), key=lambda r: r["n"])   # 売り案件がいちばん多い管区（texts() と同じ選び方。号ごとに替わる）
    top_slug = next(a[1] for a in bmd.AREAS if a[0] == top["area"])
    lim = hv["codLimit"]
    if J:
        ent = [(f"{mk}/catalog/voltage/high-voltage/completed?src={src}", "高圧・完成渡しの売り案件を見る", "図4の元になった区分の一覧です"),
               (f"{mk}/catalog/area/{top_slug}?src={src}", f"{top['area']}エリアの売り案件を見る", "図3でいちばん件数の多い管区です"),
               (f"{mk}/needs?src={src}", "買主のリクエストを見る", "図1・図2の元になった、買主の条件の一覧です"),
               (f"{mk}/?src={src}", "売り案件の一覧を全部見る", "写真つき・登録なしで見られます")]
        body = f"""{bmd.nav_crumbs(crumb)}
<section class="hero"><div class="container">
  <div class="section-label">毎月の定点・{ja_day(d['asOf'])}時点</div>
  <h1>蓄電所マーケット調べ {ja_ym(issue)}号</h1>
  <p class="sv-sub">{_esc(tx['sub'])}</p>
  <p>蓄電所マーケットは、系統用蓄電池（蓄電所）を買いたい会社と売りたい会社をつなぐ売買の場です。この調べは、そこに載っている売り案件と、買主が出している「こういう案件を探しています」というリクエストを、月に1回、時点を決めて数えたものです。数は<a href="#download">CSV</a>でも取れます（<a href="{alt}" hreflang="en">English</a>）。</p>
  <ul class="sv-three">{"".join(f"<li>{x}</li>" for x in tx['three'])}</ul>
</div></section>
<section class="md" id="match"><div class="container">
  <h2 class="md-h">図1　条件を足すごとに、合う売り案件はいくつ残るか</h2>
  <p class="md-lead">買主のリクエストには、エリア・電圧・渡し方などの条件が書いてあります。条件を1つずつ足していくと、合う売り案件は、エリアだけの{n_(f[1]['median'])}件から、5つ全部で{n_(f[-1]['median'])}件まで減りました。減り方が大きいのは、渡し方を足した所（{n_(f[2]['median'])}件から{n_(f[3]['median'])}件）です。</p>
  <p class="md-note">言葉の説明: 「渡し方」には、蓄電所を建てて引き渡す「完成渡し」と、土地と電力の接続の権利を引き渡す「権利渡し」があります。「電力の手続きの段階」は、送配電会社との接続の手続きがどこまで進んだかです。</p>
  {fig_funnel(d, 'ja')}
</div></section>
<section class="md" id="requests"><div class="container">
  <h2 class="md-h">図2　リクエストごとに見ると、合う売り案件は何件か</h2>
  <p class="md-lead">リクエスト{nreq}件のうち{d['funnel']['lt10']}件は、条件を全部満たす売り案件が10件未満でした。50件以上が合うリクエストは{d['funnel']['buckets']['ge50']}件です。</p>
  {fig_buckets(d, 'ja')}
</div></section>
<section class="md" id="stage"><div class="container">
  <h2 class="md-h">図3　管区ごとに、工事費負担金を支払済と分かる案件の割合</h2>
  <p class="md-lead">工事費負担金は、蓄電所を電線につなぐ工事のために、送配電会社へ払うお金です。送配電会社がつなぐ工事に取りかかるのは、この支払いのあとです。売り案件がいちばん多い{top['area']}の管区では、{top['n']}件のうち{top['paid']}件（{pct(top['paid'], top['n'])}%）が、支払済と分かる案件でした。全国では{sa['all']['n']}件のうち{sa['all']['paid']}件（{pct(sa['all']['paid'], sa['all']['n'])}%）です。</p>
  <p class="md-note">言葉の説明: 「管区」は、電力会社ごとの地域です。北海道から九州まで9つあります。</p>
  {fig_stage(d, 'ja')}
</div></section>
<section class="md" id="ready"><div class="container">
  <h2 class="md-h">図4　高圧の完成渡しで、負担金を支払済・運転開始が近い案件</h2>
  <p class="md-lead">高圧（出力がおおむね2MW未満の蓄電所）の完成渡しは{hv['all']['n']}件あります。このうち、工事費負担金を支払済と分かり、かつ{ja_ym(lim)}までに運転を始める見込み（運転中を含む）の案件は、{hv['all']['both']}件でした。{("東京の管区は" + str(tk_hv['n']) + "件のうち" + str(tk_hv['both']) + "件です。") if tk_hv else ""}</p>
  {fig_hv(d, 'ja')}
  <ul class="sv-ent">{"".join(f'<li><a href="{h}" target="_top" data-cta="body" data-cta-target="market">{_esc(t)} &rarr;<span>{_esc(s)}</span></a></li>' for h, t, s in ent)}</ul>
  <p class="md-note" style="margin-top:12px">蓄電所マーケットの案件の一覧は、登録なしで見られます。価格と資料は、無料の登録のあとで見られます。</p>
</div></section>
<section class="md" id="overview"><div class="container">
  <h2 class="md-h">【調査の概要】</h2>
  {overview(d, 'ja')}
</div></section>
<section class="md" id="download"><div class="container">
  <h2 class="md-h">データのダウンロードと、この数字を引く時は</h2>
  <p class="md-lead">この号の図の数は、CSV で取れます（UTF-8・BOM 付き）。号の数は、発行した時点のまま動かしません。価格・案件名・所在地は入っていません。</p>
  <ul class="md-dl"><li><a href="{csv_u}" download>この号の数（CSV）</a><small>図1〜図4の数・母数・時点</small></li></ul>
  {bmd.cite_html("ja", name, BASE + path, d['asOf'])}
  <p class="md-note" style="margin-top:12px">記事や資料では「サイエンスエックス『{name}』」「蓄電所マーケット調べ（{ja_ym(issue)}）」のように書いていただければ足ります。図は、出典を書けばそのままお使いいただけます（<a href="/press">引用・転載ガイド</a>）。ほかの号は<a href="{idx}">蓄電所マーケット調べの一覧</a>に。</p>
</div></section>
{bmd.CTA}{bmd.FOOTER}
</body>
</html>
"""
    else:
        ent = [(f"{mk}/catalog/voltage/high-voltage/completed?src={src}", "See high-voltage completed-build listings", "The group behind Figure 4"),
               (f"{mk}/catalog/area/{top_slug}?src={src}", f"See listings in the {area_name(top['area'], 'en')} grid area", "The area with the most listings in Figure 3"),
               (f"{mk}/needs?src={src}", "See the buyer requests", "The buyers' conditions behind Figures 1 and 2"),
               (f"{mk}?src={src}", "See all listings", "With photos, no registration needed")]
        body = f"""{bmd.nav_crumbs(crumb)}
<section class="hero"><div class="container">
  <div class="section-label">Monthly snapshot &middot; as of {en_day(d['asOf'])}</div>
  <h1>Chikudensho Market Survey, {en_ym(issue)}</h1>
  <p class="sv-sub">{_esc(tx['sub'])}</p>
  <p>Chikudensho Market is a marketplace in Japan that connects companies that want to buy grid-scale battery storage (BESS) projects with companies that want to sell them. Once a month, at a fixed time, this survey counts the projects listed for sale there and the requests buyers have posted describing the projects they are looking for. The figures are also available as <a href="#download">CSV</a> (<a href="{alt}" hreflang="ja">日本語</a>).</p>
  <ul class="sv-three">{"".join(f"<li>{x}</li>" for x in tx['three'])}</ul>
</div></section>
<section class="md" id="match"><div class="container">
  <h2 class="md-h">Figure 1. How many listings remain as a buyer's conditions are added</h2>
  <p class="md-lead">A buyer request states conditions such as grid area, voltage class and deal type. Adding them one at a time, the matching listings fall from a median of {n_(f[1]['median'])} on grid area alone to {n_(f[-1]['median'])} with all five. The largest drop comes when the deal type is added ({n_(f[2]['median'])} to {n_(f[3]['median'])}).</p>
  <p class="md-note">Terms: the deal type is either a completed-build handover (the plant is built and then handed over) or a transfer of rights (the land and the grid connection rights are handed over). The grid-procedure stage is how far the connection procedure with the grid operator has progressed.</p>
  {fig_funnel(d, 'en')}
</div></section>
<section class="md" id="requests"><div class="container">
  <h2 class="md-h">Figure 2. Matching listings, request by request</h2>
  <p class="md-lead">{d['funnel']['lt10']} of the {nreq} requests have fewer than 10 listings that meet all their conditions. {d['funnel']['buckets']['ge50']} requests match 50 or more.</p>
  {fig_buckets(d, 'en')}
</div></section>
<section class="md" id="stage"><div class="container">
  <h2 class="md-h">Figure 3. Share of listings shown as having paid the grid connection cost, by grid area</h2>
  <p class="md-lead">The grid connection cost is what a project pays the grid operator for the works that connect the plant to the grid. The grid operator starts those works after it is paid. In the {area_name(top['area'], 'en')} grid area, which has the most listings, {top['paid']} of {top['n']} ({pct(top['paid'], top['n'])}%) are shown as paid. Across all areas it is {sa['all']['paid']} of {sa['all']['n']} ({pct(sa['all']['paid'], sa['all']['n'])}%).</p>
  <p class="md-note">Terms: Japan has nine grid areas, one per regional grid operator, from Hokkaido to Kyushu.</p>
  {fig_stage(d, 'en')}
</div></section>
<section class="md" id="ready"><div class="container">
  <h2 class="md-h">Figure 4. High-voltage completed-build listings with the cost paid and a near-term start</h2>
  <p class="md-lead">There are {hv['all']['n']} high-voltage completed-build listings (high voltage is, broadly, plants under 2 MW). Of these, {hv['all']['both']} are shown as having paid the grid connection cost and plan to start operating by {en_ym(lim)} (including those already operating). {("In the Tokyo grid area it is " + str(tk_hv['both']) + " of " + str(tk_hv['n']) + ".") if tk_hv else ""}</p>
  {fig_hv(d, 'en')}
  <ul class="sv-ent">{"".join(f'<li><a href="{h}" target="_top" data-cta="body" data-cta-target="market">{_esc(t)} &rarr;<span>{_esc(s)}</span></a></li>' for h, t, s in ent)}</ul>
  <p class="md-note" style="margin-top:12px">Listings on Chikudensho Market can be browsed without registering. Prices and documents are shown after free registration.</p>
</div></section>
<section class="md" id="overview"><div class="container">
  <h2 class="md-h">About this survey</h2>
  {overview(d, 'en')}
</div></section>
<section class="md" id="download"><div class="container">
  <h2 class="md-h">Download the data, and how to cite it</h2>
  <p class="md-lead">The figures behind the charts in this issue are available as CSV (UTF-8 with BOM). An issue's figures stay as they were when it was published. No prices, project names or sites are included.</p>
  <ul class="md-dl"><li><a href="{csv_u}" download>Figures in this issue (CSV)</a><small>Figures 1 to 4, with bases and the as-of date</small></li></ul>
  {bmd.cite_html("en", name, BASE + path, d['asOf'])}
  <p class="md-note" style="margin-top:12px">Other issues are listed on the <a href="{idx}">Chikudensho Market Survey</a> page.</p>
</div></section>
{bmd.EN_CTA_MD}{bmd.EN_FOOTER}
</body>
</html>
"""
    return page_head(lang, tx["title"], tx["desc"], path, alt, jsonld) + body


def render_index(issues, lang, annuals=()):
    """号の一覧 /research/survey（英語 /en/research/survey）。新しい号が上。年のまとめ（build_survey_annual.py）は、時点の新しい順に同じ並びへ入れる。"""
    J = lang == "ja"
    path, alt = ("/research/survey", "/en/research/survey") if J else ("/en/research/survey", "/research/survey")
    org = bmd.ORG if J else bmd.EN_ORG
    if J:
        title = "蓄電所マーケット調べ｜売り案件と買主の条件を毎月数える定点"
        desc = ("蓄電所マーケットに載っている系統用蓄電池（蓄電所）の売り案件と買主のリクエストを、月に1回、時点を決めて数える定点の調べです。"
                "買主の条件に合う売り案件の数などを、図と CSV で出します。運営 サイエンスエックス。")
        crumb = [("ホーム", "/"), ("市場リサーチ", "/research"), ("蓄電所マーケット調べ", path)]
    else:
        title = "Chikudensho Market Survey: Monthly Japan BESS Count | ScienceX"
        desc = ("A monthly fixed-date count of battery storage projects for sale and buyer requests on Chikudensho Market in Japan. Charts and CSV.")
        crumb = [("Home", "/en"), ("Market Research", "/en/research"), ("Chikudensho Market Survey", path)]
    li, names = [], []
    for d in issues:
        tx = texts(d, lang)
        p = path + "/" + d["issue"]
        names.append((d["asOf"], d["issue"], (f'蓄電所マーケット調べ {ja_ym(d["issue"])}号' if J else f'Chikudensho Market Survey, {en_ym(d["issue"])}')))
        li.append(f'<li><a class="t" href="{p}">' + (f'蓄電所マーケット調べ {ja_ym(d["issue"])}号' if J else f'Chikudensho Market Survey, {en_ym(d["issue"])}') + '</a>'
                  f'<div class="d">' + (f'{ja_day(d["asOf"])}時点・売り案件{d["listings"]["n"]}件・買主のリクエスト{d["requests"]["n"]}件・CSV あり' if J else
                                        f'As of {en_day(d["asOf"])} &middot; {d["listings"]["n"]} listings &middot; {d["requests"]["n"]} buyer requests &middot; CSV') + '</div>'
                  f'<p>{_esc(tx["sub"])}</p></li>')
    if annuals:
        import build_survey_annual as bsa   # 年のまとめの行（遅く読む: 互いに読み合うため）
        both = [(d["asOf"], 0, x) for d, x in zip(issues, li)] + [(a["asOf"], 1, bsa.index_li(a, lang)) for a in annuals]
        li = [x for _, _, x in sorted(both, key=lambda t: (t[0], t[1]), reverse=True)]
        names += [(a["asOf"], a["issue"], bsa.name_of(a, lang)) for a in annuals]
        names.sort(key=lambda t: t[0], reverse=True)
    jsonld = "\n".join([
        bmd.ld({"@context": "https://schema.org", "@type": "CollectionPage", "@id": BASE + path + "#webpage", "url": BASE + path, "name": title,
                "description": desc, "inLanguage": lang, "publisher": org,
                "mainEntity": {"@type": "ItemList", "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "url": f'{BASE}{path}/{iss}', "name": nm} for i, (_, iss, nm) in enumerate(names)]}}),
        bmd.ld(bmd.crumbs([(n, BASE + u) for n, u in crumb])),
    ])
    if J:
        body = f"""{bmd.nav_crumbs(crumb)}
<section class="hero"><div class="container">
  <div class="section-label">毎月の定点</div>
  <h1>蓄電所マーケット調べ</h1>
  <p>蓄電所マーケットに載っている系統用蓄電池（蓄電所）の売り案件と、買主のリクエストを、月に1回、時点を決めて数える調べです。号ごとに住所があり、出した数はあとから動かしません。毎朝の数は<a href="/market-data">売り案件の市場データ</a>にあります（<a href="{alt}" hreflang="en">English</a>）。</p>
</div></section>
<section class="md" id="issues"><div class="container">
  <h2 class="md-h">号の一覧</h2>
  <ul class="sv-list">{"".join(li)}</ul>
  <p class="md-note" style="margin-top:14px">数字と図は、出典を書けばそのままお使いいただけます（<a href="/press">引用・転載ガイド</a>）。</p>
</div></section>
{bmd.CTA}{bmd.FOOTER}
</body>
</html>
"""
    else:
        body = f"""{bmd.nav_crumbs(crumb)}
<section class="hero"><div class="container">
  <div class="section-label">Monthly snapshot</div>
  <h1>Chikudensho Market Survey</h1>
  <p>Once a month, at a fixed time, we count the grid-scale battery storage (BESS) projects listed for sale on Chikudensho Market in Japan and the requests posted by buyers. Each issue has its own address, and its figures are not changed afterwards. Daily figures are on <a href="/en/market-data">market data</a> (<a href="{alt}" hreflang="ja">日本語</a>).</p>
</div></section>
<section class="md" id="issues"><div class="container">
  <h2 class="md-h">Issues</h2>
  <ul class="sv-list">{"".join(li)}</ul>
</div></section>
{bmd.EN_CTA_MD}{bmd.EN_FOOTER}
</body>
</html>
"""
    return page_head(lang, title, desc, path, alt, jsonld) + body


# ---------------------------------------------------------------- sitemap
def sync_sitemap(text, issues, annuals=()):
    """調べの頁の行（一覧と各号・日英）を、互いの hreflang つきで置く。無い行は終わりに足す。lastmod は今の値を残す（新しい行は号の時点。号の時点のほうが新しければ、そちらに進める）。"""
    def line(path, alt, lang, prio, lastmod):
        u, a = BASE + path, BASE + alt
        other = "en" if lang == "ja" else "ja"
        m = re.search(r"<url><loc>" + re.escape(u) + r"</loc>.*?<lastmod>([0-9-]{10})</lastmod>", text)
        return u, (f'  <url><loc>{u}</loc><xhtml:link rel="alternate" hreflang="{lang}" href="{u}"/><xhtml:link rel="alternate" hreflang="{other}" href="{a}"/>'
                   f'<priority>{prio}</priority><lastmod>{max(m.group(1), lastmod) if m else lastmod}</lastmod></url>\n')
    if not issues:
        return text
    newest = max(d["asOf"] for d in list(issues) + list(annuals))   # 一覧の行は、いちばん新しい号・年のまとめの時点（lastmod は後ろへ戻さない）
    want = [line("/research/survey", "/en/research/survey", "ja", "0.7", newest), line("/en/research/survey", "/research/survey", "en", "0.6", newest)]
    for d in list(issues) + list(annuals):
        mod = max([d["asOf"]] + [x["d"] for x in d.get("corrections") or []])   # 発行の後に直した号は、直した日
        want.append(line("/research/survey/" + d["issue"], "/en/research/survey/" + d["issue"], "ja", "0.7", mod))
        want.append(line("/en/research/survey/" + d["issue"], "/research/survey/" + d["issue"], "en", "0.6", mod))
    for u, ln in want:
        pat = re.compile(r"  <url><loc>" + re.escape(u) + r"</loc>.*?</url>\n")
        if pat.search(text):
            text = pat.sub(lambda _m, ln=ln: ln, text, count=1)
        else:
            text = text.replace("</urlset>", ln + "</urlset>", 1)
    return xdefault.sitemap(text)


# ---------------------------------------------------------------- 焼く
def load_annuals():
    import build_survey_annual as bsa
    return bsa.load_annuals()


def outputs(issues, annuals=None):
    annuals = load_annuals() if annuals is None else annuals
    pages = {}
    if annuals:
        import build_survey_annual as bsa
        pages.update(bsa.outputs(annuals))
    for d in issues:
        i = d["issue"]
        pages[f"research/survey/{i}/index.html"] = render_issue(d, "ja")
        pages[f"en/research/survey/{i}/index.html"] = render_issue(d, "en")
        pages[csv_path(i, "ja").lstrip("/")] = issue_csv(d, "ja")
        pages[csv_path(i, "en").lstrip("/")] = issue_csv(d, "en")
    if issues:
        pages["research/survey/index.html"] = render_index(issues, "ja", annuals)
        pages["en/research/survey/index.html"] = render_index(issues, "en", annuals)
        with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as fh:
            pages["sitemap.xml"] = sync_sitemap(fh.read(), issues, annuals)
    return {n: eprx_credit.with_terms_file(n, t) for n, t in pages.items()}   # 取引所の免責事項の全文と同意の1行（決まった出典の字がある頁だけ）


def _arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv and sys.argv.index(name) + 1 < len(sys.argv) else None


def main():
    check = "--check" in sys.argv
    issue = _arg("--issue")
    if "--fetch" in sys.argv:
        as_of = _arg("--as-of") or datetime.date.today().isoformat()
        issue = issue or as_of[:7]
        if not re.match(r"^\d{4}-\d{2}$", issue) or as_of[:7] != issue:
            print(f"NG 号（{issue}）と時点（{as_of}）の月が合わない。--issue YYYY-MM と --as-of YYYY-MM-DD をそろえる。", file=sys.stderr)
            return 2
        p = issue_path(issue)
        if os.path.exists(p) and "--force" not in sys.argv:
            print(f"NG {issue} 号の控えがもうある（出した号の数は動かさない）。間違いを直す時だけ --force。", file=sys.stderr)
            return 2
        try:
            d = fetch(as_of)
        except (OSError, ValueError) as e:
            print(f"NG 公開の口から数えられなかった（号は作っていない）: {e}", file=sys.stderr)
            return 2
        if check:
            print(issue_text(d))
            return 0
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(issue_text(d))
        print(f"[ok] {issue} 号の控えを書いた: 売り案件 {d['listings']['n']}件・リクエスト {d['requests']['n']}件・時点 {as_of}")
    return main_bake(check)


def main_bake(check=False):
    """控え（毎月の号・年のまとめ）から、頁・CSV・一覧・sitemap を焼く。check なら書かずに、ずれだけ見る。"""
    issues = load_issues()
    changed = []
    for name, text in outputs(issues).items():
        path = os.path.join(ROOT, name)
        b = text.encode("utf-8")
        cur = open(path, "rb").read() if os.path.exists(path) else None
        if cur != b:
            changed.append(name)
            if not check:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as fh:
                    fh.write(b)
    if check:
        print(f"[check] 要更新 {len(changed)} ファイル" + (": " + " ".join(changed) if changed else ""))
        return 1 if changed else 0
    print(f"[ok] {len(changed)} ファイルを更新（号 {len(issues)} 本）" + (": " + " ".join(changed) if changed else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
