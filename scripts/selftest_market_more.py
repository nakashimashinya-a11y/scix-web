#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""市場データの頁に足した集計の段（scripts/market_data_more.py）の検査（2026-11-25 新設）。

見ること:
  1. 決まり（ネット無し）: 小さい区分を「その他」にまとめるか・控えに案件の番号や名前が入らないか・まとめた区分の名前を注に書かないか・
     外した土地の組（建物までの距離）が控えと頁に出ないか。
  1b. 電力の手続きの段の名前（ネット無し）: 段の名前の全部に英語の名前があるか（並びの表・控えの段。--live のときは公開のカードの段も）・
     段が手続きの進んだ順に並ぶか・英語の名前の無い段が来ても、英語の頁に日本語の字を出さず数も落とさないか・
     英語の頁に足した段の全部に日本語の字が残っていないか。
  2. 控え files/market-data/open-cards-summary.json の数が、蓄電所マーケットの公開のカードの口から今数え直した数と合うか（--live のとき）。
  3. 頁（market-data.html・en/market-data.html）の新しい段に、控えと projects.json から作った段がそのまま入っているか。
  4. projects.json から作った段（管内×規模・取得の形×規模・管内×運転開始）に使う項目（管内・電圧・出力・取得の形）が、
     同じ番号の公開のカードと合うか（--live のとき）。
使い方: python3 scripts/selftest_market_more.py [--live]   （合わなければ 1）
"""
from __future__ import annotations

import contextlib
import datetime
import io
import json
import os
import re
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import market_data_more as M  # noqa: E402

bad = []


def ok(cond, msg):
    if not cond:
        bad.append(msg)


def rules():
    cards = ([{"id": "HV-1", "name": "X蓄電所", "muni": "Y町", "area": "四国", "voltage": "高圧", "saleType": "完成渡し", "viewersTotal": 3,
               "gs": {"now": "完工済み"}, "land": {"zoning": "区域外"}}]
             + [{"id": f"HV-{i}", "name": "Z", "area": "九州", "voltage": "高圧", "saleType": "権利渡し", "viewersTotal": i,
                 "gs": {"now": "工事負担金 支払済"}, "land": {"zoning": "調整区域", "bldg": "30m未満"}} for i in range(2, 8)])
    s = M.cards_summary(cards)
    txt = M.cards_text(s)
    ok("HV-" not in txt and "蓄電所" not in txt and "Y町" not in txt, "控えに案件の番号・名前・市区町村が入っている")
    ok("四国" not in s["views"]["area"] and s["views"]["area"].get(M.OTHER, {}).get("n") == 1, "見た人の数の小さい管内が「その他」にまとまらない")
    ok(s["stage"].get("完工済み") is None and s["stage"].get(M.OTHER) == 1, "小さい段が「その他」にまとまらない")
    ok(s["land"]["zoning"].get("区域外") is None, "小さい土地の区分が「その他」にまとまらない")
    # 建物までの距離の組は、口のカードに値があっても数えない・控えに残さない・頁に出さない（2026-12-11・蓄電所マーケットが一覧と案件の頁から外した区分）
    ok("bldg" not in [k for k, _, _, _ in M.LAND_FIELDS] and "bldg" not in s["land"] and "30m未満" not in txt, "建物までの距離の組が控えに入っている")
    old = M.only_shown_land({"n": 7, "land": {"zoning": {"調整区域": 6}, "bldg": {"30m未満": 6}}})
    ok(set(old["land"]) == {"zoning"}, "前の控えに残った、頁に出さない土地の組が落ちない")
    for J in (True, False):
        html = M.section_land({**s, "asOf": "2026-12-11"}, J)
        ok(bool(html) and "建物" not in html and "building" not in html.lower(), "土地の区分の段に建物までの距離が出ている")
    ps = [{"area": "九州", "mw": 2.0, "scheme": "権利譲渡", "codYm": "2027-05"} for _ in range(6)] + [{"area": "四国", "mw": 40, "scheme": "完成渡し", "codYm": "2027-05"}]
    pst = M.project_stats(ps, datetime.date(2026, 11, 25))
    ok(pst["area_size"]["rows"] == ["九州", M.OTHER], "管内×規模の小さい行が「その他」にまとまらない")
    html = M.section_size_cross(pst, True)
    ok("四国" not in html, "まとめた区分の名前が頁に出ている")
    order_rules()


def order_rules():
    """入力の並びを入れ替えても、同じ表になるか（2026-12-18）。件数が同じ区分（同点）の並びが入力の並びで決まると、頁を焼いた時
    （公開のカードの口の並び）と、控えの JSON から読み直した時（鍵の字の順）で行が逆になり、下の 3. の検査が赤になる（中部と九州が同じ73件の時に起きた）。"""
    def card(area, i, volt="高圧", sale="完成渡し"):
        return {"id": f"HV-{i}", "area": area, "voltage": volt, "saleType": sale, "viewersTotal": 8, "gs": {"now": "完工済み" if area == "九州" else "着工済み"},
                "land": {"zoning": "区域外" if area == "九州" else "調整区域", "relief": "ゆるい", "chimoku": "山林が中心"}}
    # 同点を3組: 管内（九州6・中部6・東北6）・電圧（高圧9・特別高圧9）・取得の形（完成渡し9・権利渡し9）
    a = ([card("九州", i, "特別高圧", "権利渡し") for i in range(6)] + [card("中部", 10 + i) for i in range(6)]
         + [card("東北", 20 + i, "特別高圧" if i < 3 else "高圧", "権利渡し" if i < 3 else "完成渡し") for i in range(6)])
    forms = {"口の並び": M.cards_summary(a), "逆の並び": M.cards_summary(a[::-1]), "混ぜた並び": M.cards_summary(a[1::2] + a[0::2])}
    forms["控えから読み直し"] = json.loads(M.cards_text(forms["口の並び"]))
    base = {k: {**v, "asOf": "2026-12-18"} for k, v in forms.items()}
    first = base["口の並び"]
    ok([r[0] for r in M._view_rows(first, "area")[0]] == ["東北", "中部", "九州"], "見た人の数の表: 件数が同じ管内が、決まった順（北海道→九州）に並ばない")
    ok([r[0] for r in M._view_rows(first, "voltage")[0]] == ["高圧", "特別高圧"] and [r[0] for r in M._view_rows(first, "saleType")[0]] == ["完成渡し", "権利渡し"],
       "見た人の数の表: 件数が同じ電圧・取得の形が、決まった順に並ばない")
    for name, cs in base.items():
        for J in (True, False):
            for fn in (M.section_views, M.section_grid_stage, M.section_land):
                ok(fn(cs, J) == fn(first, J), f"入力の並び（{name}）で {fn.__name__} の表が変わる＝同点の並びが決まっていない")
    # 並びの表に無い区分どうしの同点（段・土地）も、入力の並びで変わらない
    c1, c2 = Counter({"い": 6, "あ": 6, "う": 7}), Counter({"あ": 6, "う": 7, "い": 6})
    ok(M.merged_pairs(c1, []) == M.merged_pairs(c2, []) == [("う", 7), ("あ", 6), ("い", 6)], "merged_pairs: 件数が同じ区分の並びが入力の並びで変わる")
    # projects.json からの表（管内×規模）と、リクエストの表も同じ
    ps = [{"area": ar, "mw": 2.0, "scheme": "権利譲渡", "codYm": "2027-05", "voltage": "高圧"} for ar in ("九州", "中部", "東京") for _ in range(6)]
    today = datetime.date(2026, 12, 18)
    r1, r2 = M.project_stats(ps, today), M.project_stats(ps[::-1], today)
    ok(r1["area_size"]["rows"] == r2["area_size"]["rows"] == ["東京", "中部", "九州"] and r1["area_cod"]["rows"] == r2["area_cod"]["rows"],
       "管内×規模・管内×運転開始: 件数が同じ管内の行が、入力の並びで変わる")
    nd1 = {"n": 9, "fields": {"grid_area": {"values": {"九州": 3, "中部": 3, "東京": 3}}}}
    nd2 = {"n": 9, "fields": {"grid_area": {"values": {"東京": 3, "中部": 3, "九州": 3}}}}
    ok([r[0] for r in M.needs_supply_rows(ps, nd1)] == [r[0] for r in M.needs_supply_rows(ps, nd2)] == ["東京", "中部", "九州"],
       "リクエストと売り物の表: 件数が同じ管内の行が、入力の並びで変わる")


JA_CHARS = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")   # かな・漢字（英語の頁の段に残っていれば、英語の名前の無い区分がある）


def _bars(html):
    """段の横棒の [(札, 件数)]（頁に出る順）。"""
    return [(a, int(b)) for a, b in re.findall(r'<span class="md-bar-l">([^<]*)</span>.*?<span class="md-bar-v">(\d+)', html, re.S)]


def stage_rules():
    """電力の手続きの段の名前（2026-12-11）。段の名前の全部に英語の名前があるか・段が手続きの進んだ順に並ぶか・
    英語の名前の無い段が来ても、英語の頁は日本語の字を出さずに「Other」に入れて数を落とさず、注と生成の記録に出すか
    （日本語の頁はその名前のまま出す）。名前の無い段は作り物（「試しの段」）で見る。"""
    ok(bool(M.STAGE_ORDER) and len(set(M.STAGE_ORDER)) == len(M.STAGE_ORDER) and set(M.STAGE_ORDER) == set(M.STAGE_EN),
       "段の並びの表と、段の英語の名前の表が合わない")
    for k in list(M.STAGE_ORDER) + [M.OTHER, M.NONE_STAGE]:
        e = M.en(k)
        ok(bool(e.strip()) and e != k and not JA_CHARS.search(e), f"段「{k}」に英語の名前が無い")
    known = {k: 6 + i for i, k in enumerate(M.STAGE_ORDER)}           # どの段も MIN_GROUP 以上（まとめられない）
    cs = {"n": sum(known.values()) + 2 + 9, "asOf": "2026-12-11", "stage": {**known, M.OTHER: 2, M.NONE_STAGE: 9}}
    ok(not M.unnamed_stages(cs), "英語の名前のある段を、名前の無い段に数えている")
    en_html, ja_html = M.section_grid_stage(cs, False), M.section_grid_stage(cs, True)
    ok(not JA_CHARS.search(en_html), "英語の頁の段に日本語の字が出ている")
    ok([a for a, _ in _bars(en_html)] == [M.en(k) for k in M.STAGE_ORDER] + [M.en(M.OTHER), M.en(M.NONE_STAGE)],
       "英語の頁の段が、手続きの進んだ順（その後に Other・段の表示なし）に並んでいない")
    ok([a for a, _ in _bars(ja_html)] == list(M.STAGE_ORDER) + [M.OTHER, M.NONE_STAGE], "日本語の頁の段が、手続きの進んだ順に並んでいない")
    ok(sum(v for _, v in _bars(en_html)) == cs["n"] == sum(v for _, v in _bars(ja_html)), "段の件数の合計がカードの件数と合わない")
    ok("newly added" not in en_html, "名前の無い段が無いのに、英語の頁の注に断りが出ている")
    new = {**cs, "n": cs["n"] + 40, "stage": {**cs["stage"], "試しの段": 40}}
    ok(M.unnamed_stages(new) == ["試しの段"], "英語の名前の無い段を見つけられない")
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        en_html = M.section_grid_stage(new, False)
    ok(not JA_CHARS.search(en_html), "英語の名前の無い段が、英語の頁に日本語の字のまま出ている")
    bars = _bars(en_html)
    ok(dict(bars).get(M.en(M.OTHER)) == 2 + 40 and sum(v for _, v in bars) == new["n"] and "newly added" in en_html,
       "英語の名前の無い段の件数が「Other」に入っていない（件数が落ちている）か、注に断りが無い")
    ok("試しの段" in err.getvalue(), "英語の名前の無い段を、生成の記録（stderr）に出していない")
    ok(dict(_bars(M.section_grid_stage(new, True))).get("試しの段") == 40, "日本語の頁に、新しい段がその名前のまま出ていない")


def median_rules():
    """連系までの月数の全体の中央値（「回答書の工期」の見出し）が、管内ごとの表の計の行と同じ決め方・同じ字の形か。
    作り物の月数だけで見る（0個・1個・奇数個・偶数個）。偶数個は真ん中2つの平均（上の真ん中の値を取らない）。"""
    import re
    import build_market_data as B
    day = datetime.date(2026, 11, 25)

    def mk(ms):
        return ([{"area": "九州", "voltage": "高圧", "mw": 2.0, "scheme": "権利譲渡", "leadMonths": m} for m in ms]
                or [{"area": "九州", "voltage": "高圧", "mw": 2.0, "scheme": "権利譲渡"}])
    cases = (([], None, None),                          # 0個: 中央値なし（見出しに中央値を出さない）
             ([7], 7, "7"),                             # 1個: その値
             ([30, 3, 9], 9, "9"),                      # 奇数個: 真ん中の値（並びは問わない）
             ([3, 9, 12, 30], 10.5, "10.5"),            # 偶数個: 真ん中2つの平均
             ([6, 8, 10, 12, 20, 30], 11, "11"),        # 偶数個で平均が整数: 「11.0」と出さない
             ([6, 8, 10, 13, 20, 30], 11.5, "11.5"),    # 偶数個: 上の真ん中（13）を取らない
             ([5, 6, 8, 10, 13, 20, 30], 10, "10"))
    heads = (("ja", B.render_market, r"回答書の工期（連系までの月数）([^<]*)</h3>", "\u3000中央値 %sか月", "%sか月"),
             ("en", B.render_en_market, r"Months to connection in the answer([^<]*)</h3>", " &middot; median %s months", "%s months"),
             ("zh", B.render_zh_market, r"答复书所载并网所需月数([^<]*)</h3>", "\u3000中位数 %s个月", None))
    for ms, want, shown in cases:
        ps = mk(ms)
        s = B.stats(ps, day)
        ok(s["lead_median"] == want and len(s["lead"]) == len(ms), f"月数{len(ms)}個の中央値が {s['lead_median']}（{want} のはず）")
        tbl = M.project_stats(ps, day)["area_months"]["all_med"]
        if len(ms) >= M.MIN_GROUP:
            ok(tbl == s["lead_median"], f"月数{len(ms)}個: 見出しの中央値 {s['lead_median']} が表の計 {tbl} と合わない")
        for lang, render, pat, head_fmt, cell_fmt in heads:
            html = render(ps, day, "2026-11-25")
            m = re.search(pat, html)
            ok(bool(m) and m.group(1) == ("" if shown is None else head_fmt % shown),
               f"{lang}・月数{len(ms)}個: 見出しの中央値の字が「{m.group(1) if m else '見出しなし'}」（{shown} のはず）")
            if cell_fmt and len(ms) >= M.MIN_GROUP:      # 表（管内ごと）の計の行の中央値のマスと同じ字か
                ok(f'<td class="n">{len(ms)}{"件" if lang == "ja" else ""}</td><td class="n">{cell_fmt % shown}</td></tr>' in html,
                   f"{lang}・月数{len(ms)}個: 表の計の行の中央値が {shown} でない")


SCHEME = {"権利渡し": "権利譲渡", "完成渡し": "完成渡し"}


def compare_ids(ps, cards):
    """projects.json の各案件の、管内×規模・取得の形×規模・管内×運転開始の表に使う項目（管内・電圧・出力・取得の形）が、
    同じ番号の公開のカードと合うか。出力は projects.json が小数2桁に丸めているので、カードの値を2桁に丸めて比べる。
    運転開始は、カードの方が広い出どころ（売主の入力を含む）なので比べない（頁の運転開始は projects.json の確かめた予定だけ）。"""
    cid = {c.get("id"): c for c in cards}
    miss = Counter()
    for p in ps:
        c = cid.get(p.get("id"))
        if c is None:
            miss["カードに無い"] += 1
            continue
        if (c.get("area") or None) != (p.get("area") or None):
            miss["管内"] += 1
        if (c.get("voltage") or None) != (p.get("voltage") or None):
            miss["電圧"] += 1
        cm, pm = c.get("mw"), p.get("mw")
        if (cm is None) != (pm is None) or (cm is not None and round(float(cm), 2) != round(float(pm), 2)):
            miss["出力"] += 1
        ps_ = p.get("scheme") if p.get("scheme") in ("権利譲渡", "完成渡し") else None
        if not (c.get("saleType") == "両方" and ps_) and SCHEME.get(c.get("saleType")) != ps_:   # カードの「両方」は一覧ではどちらか一方
            miss["取得の形"] += 1
    return miss


def _t(cx):
    return {k: v for k, v in cx["t"].items() if v}


def months_area_problem(page, ps, made, ja):
    """管内ごとの月数の段が、いまの一覧から作った物と同じか。だめな訳を返す（合っていれば空）。
    案件の中身が変わらない朝は、projects.json を書き換えずに頁だけをその日の日付で焼き直す（sync_projects_json.sh）。
    だから比べる日付は、頁の段に書いてある日付を使い、その日付が一覧を作った日より古い時だけ止める（2026-12-30）。"""
    m = re.search(r'<section class="md" id="grid-months-area">.*?</section>', page, re.S)
    d = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})">', m.group(0)) if m else None
    if not d:
        return "管内ごとの月数の段が入っていない"
    day = datetime.date.fromisoformat(d.group(1))
    if day < made:
        return f"管内ごとの月数の段が古い（段の日付 {day}・一覧を作った日 {made}）"
    if M.section_months_area(M.project_stats(ps, day), ja) not in page:
        return "管内ごとの月数の段が、いまの一覧から作った物と違う"
    return ""


def months_area_rules():
    """上の比べ方そのものの検査（ネット無し・作り物の一覧）。"""
    ps = [{"area": "東京", "voltage": "高圧", "mw": 2.0, "scheme": "権利譲渡", "leadMonths": m} for m in (6, 9, 12, 18, 24, 30)]
    made, one = datetime.date(2026, 12, 29), datetime.timedelta(days=1)
    for ja in (True, False):
        def page(day, rows=ps):
            return "<main>" + M.section_months_area(M.project_stats(rows, day), ja) + "</main>"
        ok(not months_area_problem(page(made), ps, made, ja), "月数の段の比べ方: 一覧を作った日に焼いた頁を止めている")
        ok(not months_area_problem(page(made + one), ps, made, ja), "月数の段の比べ方: 一覧を作った後の日に焼き直した頁を止めている")
        ok(months_area_problem(page(made - one), ps, made, ja), "月数の段の比べ方: 一覧より古い頁を通している")
        ok(months_area_problem(page(made, ps[1:]), ps, made, ja), "月数の段の比べ方: 数の違う頁を通している")
        ok(months_area_problem("<main></main>", ps, made, ja), "月数の段の比べ方: 段の無い頁を通している")


def main():
    live = "--live" in sys.argv
    rules()
    stage_rules()
    median_rules()
    months_area_rules()
    cs = M.load_cards()
    ok(cs is not None, f"控え {M.CARDS_JSON} が無い")
    ok(not M.unnamed_stages(cs), f"控え {M.CARDS_JSON} に、英語の名前の無い段がある（market_data_more.py の STAGE_EN に足す）: " + "・".join(M.unnamed_stages(cs)))
    try:   # 置いてある控えそのもの（load_cards は読むときに落とすので、ファイルを直に見る）
        with open(os.path.join(ROOT, M.CARDS_JSON), encoding="utf-8") as f:
            raw_land = set(json.load(f).get("land") or {})
    except (OSError, ValueError, AttributeError):
        raw_land = set()
    ok(raw_land <= {k for k, _, _, _ in M.LAND_FIELDS}, f"控え {M.CARDS_JSON} に、頁に出さない土地の組が残っている（build_market_data.py を回し直す）")
    with open(os.path.join(ROOT, "projects.json"), encoding="utf-8") as f:
        pj = json.load(f)
    ps = pj.get("projects", [])
    today = datetime.date.fromisoformat((pj.get("generatedAt") or datetime.date.today().isoformat())[:10])
    try:
        with open(os.path.join(ROOT, "files/market-data/buyer-requests.json"), encoding="utf-8") as f:
            import build_market_data as B
            nd = B.merge_small_needs(json.load(f))
    except (OSError, ValueError):
        nd = None
    if cs:
        for name, lang in (("market-data.html", "ja"), ("en/market-data.html", "en")):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                page = f.read()
            for part in (M.section_grid_stage(cs, lang == "ja"), M.section_land(cs, lang == "ja"), M.section_views(cs, lang == "ja")):
                ok(part and part in page, f"{name}: カードの段が控えのとおりに入っていない（build_market_data.py を回し直す）")
        # 英語の頁に足した段の全部（いまの控えと projects.json から作った物）に、日本語の字が残っていないか＝英語の名前の無い区分が無いか
        left = sorted(set(re.findall(JA_CHARS.pattern + "+", M.sections(ps, today, cs, nd, "en"))))
        ok(not left, "en/market-data.html: 足した段に日本語の字が残っている（market_data_more.py の EN・STAGE_EN に英語の名前を足す）: " + "・".join(left[:8]))
    # 管内ごとの連系までの月数の表の「計」が、今ある全体の段（回答書の工期）の数と合うか
    import build_market_data as B
    gs = B.stats(ps, today)
    mc = M.project_stats(ps, today)["area_months"]
    ok(sum(mc["rtot"].values()) == len(gs["lead"]), "管内ごとの月数の計が、全体の段の件数と合わない")
    ok(mc["all_med"] is None or mc["all_med"] == gs["lead_median"], "管内ごとの月数の表の計の中央値が、全体の段（回答書の工期）の見出しの中央値と合わない")
    for band, n in gs["bands"].items():
        ok(sum(mc["t"].get((r, band), 0) for r in mc["rows"]) == n, f"管内ごとの月数の「{band}」の計が、全体の段と合わない")
    ok(all(mc["med"][r] is None for r in mc["rows"] if mc["rtot"][r] < M.MIN_GROUP), "5件未満の行に中央値が出ている")
    ok(all(r == M.OTHER or mc["rtot"][r] >= M.MIN_GROUP for r in mc["rows"]), "管内ごとの月数に5件未満の行が残っている")
    if cs:
        for name, lang in (("market-data.html", "ja"), ("en/market-data.html", "en")):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                why = months_area_problem(f.read(), ps, today, lang == "ja")
            ok(not why, f"{name}: {why}（build_market_data.py を回し直す）")
    if live:
        cards = M.read_cards()
        now = M.cards_summary(cards)
        for k in ("n", "stage", "land", "views", "viewsAll"):
            ok(cs and cs.get(k) == now[k], f"控えの {k} が公開のカードから数え直した数と合わない（--fetch-needs で焼き直す）")
        ok(len(cards) == len(ps), f"件数が合わない（projects.json {len(ps)}・カード {len(cards)}）")
        new = sorted({(c.get("gs") or {}).get("now") or "" for c in cards} - set(M.STAGE_ORDER) - {""})
        ok(not new, "公開のカードに、英語の名前の無い段がある（market_data_more.py の STAGE_EN に足す）: " + "・".join(new))
        miss = compare_ids(ps, cards)
        ok(not miss, "projects.json の項目が公開のカードと合わない: " + "・".join(f"{k} {v}件" for k, v in miss.items()))
    for m in bad:
        print("NG " + m)
    print(f"[selftest_market_more] {'NG ' + str(len(bad)) if bad else 'ok'}{'（--live: 公開のカードと突き合わせた）' if live else ''}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
