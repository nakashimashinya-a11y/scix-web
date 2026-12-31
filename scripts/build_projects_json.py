#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
案B: dealroom2 の案件データから、公開サイト scix.co.jp/projects 用の
公開セーフな projects.json を自動生成する（nightly から実行可能）。

source は functions/api/projects.ts と同じ:
  - data/projects-end.json（既存案件）
  - D1 dealroom2_new_projects（D1のみの新規案件）
  - D1 deal_edits（overlay。dealroom2Visible='off' は除外）
を merge/overlay/filter したうえで、**匿名のティーザー項目のみ**に落とす。

出力フィールド（守秘準拠・NDA前=都道府県レベルまで。2026-09-05 判断①で公開可とされた範囲）:
  id / area(管内) / pref(都道府県) / voltage / mw / mwh / status(進捗) / scheme
  cod(連系見込みの年度) / codYm(同・年月) / leadMonths(連系までの月数) / leadBasis(その起点)
  live(連系済み・稼働中) / firstSeen(この一覧に載った日) / updatedAt(公開項目が変わった日)
必ず除外: name・住所(地番)・lat/lng・price・seller・社内memo・**DR2 の自由記述そのもの**
  （運転開始予定や負担金の欄には売主の説明・金額が混じる。出すのは年月・整数・列挙値だけ）

連系の見込みの読み方（2026-09-20 改修）:
  DR2 の connectionDate は「回答日」（接続検討回答書が出た日＝過去の実績日）で、連系予定ではない。
  2026-09 まではこれを連系見込みとして読んでいたため、128件中115件が「要確認／未定」になっていた。
  連系予定は operationStartDate（運転開始予定日）、月数は leadMonthsFromPayment（工事費負担金の入金後）・
  leadMonthsFromApply（接続契約申込みの受付後）・constructionMonths（起点の明示なし）にある。

連系済み（live・進み具合の「連系済」）の決め方（2026-12-13 改修）:
  蓄電所マーケットの「電力の手続きの段」（DR2 の functions/_lib/grid_stage.ts の gridStage）で、段が
  完工（竣工して連系した）か需給調整市場（参加済み）まで進んだ案件＝マーケットのカードが「運転中」と出す案件と同じにする。
  材料も条件も同じ: 上書き欄 completionDate・marketJoinDate（日付か「済」）と、operationStartDate の決まった言葉。
  前は「DR2 に専用の列が無い」として運転開始予定欄の決まり文句だけを見ていたので、あとから足された専用の欄を読まず、
  同じ頁の中でマーケットのカードから数えた段の件数と食い違っていた。

使い方:
  python3 scripts/build_projects_json.py            # 既定パスで生成し ./projects.json を上書き
  SCIX_DEALROOM2_DIR=/path python3 scripts/build_projects_json.py --out projects.json
"""
import argparse
import datetime
import json
import os
import re
import statistics
import subprocess
import sys
import unicodedata

def _resolve_d2_dir():
    """dealroom2 アプリのディレクトリを決める。

    環境変数 SCIX_DEALROOM2_DIR があればそれを使う。無ければ既知の候補を順に探す。
    ⚠️ 実在しないパスを既定値にして黙って先へ進むと、D1 が引けないまま
    projects-end.json だけの短い一覧を「最新」として書き出してしまう（2026-09 に発覚）。
    見つからなければ None を返し、呼び出し側で止める。
    """
    env = os.environ.get("SCIX_DEALROOM2_DIR")
    if env:
        return env if os.path.isdir(env) else None
    home = os.path.expanduser("~")
    candidates = [
        os.path.join(home, "マイドライブ/9_システム/1AI営業支援/scix/scix-dealroom2"),
        os.path.join(home, "Library/CloudStorage/GoogleDrive-s@scix.co.jp/"
                           "マイドライブ/9_システム/1AI営業支援/scix/scix-dealroom2"),
    ]
    for c in candidates:
        if os.path.isdir(c):
            return c
    return None


DEFAULT_D2 = _resolve_d2_dir()
D1_DB = "scix-dealroom-db"

# 公開してよい販売ステータスはこれだけ。売却済み・交渉中・準備中は一覧に出さない。
# （2026-09 まで絞り込みが無く、売却済みの案件が「販売中」として載り続けていた）
PUBLIC_SALES_STATUS = {"販売中"}

# 一般送配電事業者 → 電力管内（都道府県の上位の地域区分）
AREA_MAP = {
    "北海道電力ネットワーク": "北海道",
    "東北電力ネットワーク": "東北",
    "東京電力PG": "東京", "東京電力パワーグリッド": "東京",
    "中部電力PG": "中部", "中部電力パワーグリッド": "中部",
    "北陸電力送配電": "北陸",
    "関西電力送配電": "関西",
    "中国電力ネットワーク": "中国",
    "四国電力送配電": "四国",
    "九州電力送配電": "九州",
    "沖縄電力": "沖縄",
}

PREFECTURES = [
    "北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県",
    "茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県",
    "新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県",
    "静岡県", "愛知県", "三重県", "滋賀県", "京都府", "大阪府", "兵庫県",
    "奈良県", "和歌山県", "鳥取県", "島根県", "岡山県", "広島県", "山口県",
    "徳島県", "香川県", "愛媛県", "高知県", "福岡県", "佐賀県", "長崎県",
    "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県",
]
# 「京都」「大阪」など県を欠く表記の補正
PREF_ALIASES = {"京都": "京都府", "大阪": "大阪府", "東京": "東京都", "北海道": "北海道"}

# 各都道府県 → 管内（gridOperator が無い案件のフォールバック）
PREF_TO_AREA = {
    "北海道": "北海道",
    "青森県": "東北", "岩手県": "東北", "宮城県": "東北", "秋田県": "東北", "山形県": "東北", "福島県": "東北",
    "茨城県": "東京", "栃木県": "東京", "群馬県": "東京", "埼玉県": "東京", "千葉県": "東京", "東京都": "東京", "神奈川県": "東京", "山梨県": "東京",
    "新潟県": "東北", "長野県": "中部", "静岡県": "中部", "愛知県": "中部", "岐阜県": "中部", "三重県": "中部",
    "富山県": "北陸", "石川県": "北陸", "福井県": "北陸",
    "滋賀県": "関西", "京都府": "関西", "大阪府": "関西", "兵庫県": "関西", "奈良県": "関西", "和歌山県": "関西",
    "鳥取県": "中国", "島根県": "中国", "岡山県": "中国", "広島県": "中国", "山口県": "中国",
    "徳島県": "四国", "香川県": "四国", "愛媛県": "四国", "高知県": "四国",
    "福岡県": "九州", "佐賀県": "九州", "長崎県": "九州", "熊本県": "九州", "大分県": "九州", "宮崎県": "九州", "鹿児島県": "九州",
    "沖縄県": "沖縄",
}

# projects.ts と同じ overlay 対象（公開出力に関係するものだけ）
OVERLAY_STR = ["status", "voltage", "gridOperator", "area", "connectionDate", "saleType",
               "depositStatus", "operationStartDate", "dealroom2Visible", "constructionCostStatus",
               # 連系済み（live）を決める材料。DR2 では上書き欄にだけある（D1 の案件の表に列は無い）。**公開はしない**（読むだけ）
               "completionDate", "marketJoinDate",
               # 受電の日（完工したが連系待ちの印・DR2 の grid_stage.ts の connectWait）。**公開はしない**（読むだけ）
               "receivedDate",
               # 電力の手続きの段（grid_level）を決める材料。DR2 の grid_stage.ts が読む欄と同じ。**公開はしない**（読むだけ）
               "studyAnswerDate", "supplyApplyDate", "gridStageSaid", "depositDate", "applicationAcceptedDate", "msNo",
               "approvalDate", "constructionCostDate"]
OVERLAY_NUM = ["mw", "capacity", "maxPower",
               "constructionMonths", "leadMonthsFromPayment", "leadMonthsFromApply"]

# projects.json の1件が持つキー（順序もこのとおり）。.github/workflows/projects-freshness.yml の
# allowed と CLAUDE.md の「公開してよい項目」と3か所そろえる。
PUBLIC_KEYS = ["id", "area", "pref", "voltage", "mw", "mwh", "cod", "codYm", "leadMonths", "leadBasis",
               "live", "status", "scheme", "firstSeen", "updatedAt"]
# 掲載日・更新日の持ち回りで「中身が変わったか」を比べる対象（日付そのものは比べない）
CONTENT_KEYS = [k for k in PUBLIC_KEYS if k not in ("firstSeen", "updatedAt")]
SCHEMA = 3   # 3 = 進み具合（status）を手続きの段の記録から決める（2026-12-30）。段の記録が無い案件は status が null。 1 = 2026-09-20 まで（cod/codYm が回答日由来）。2 = 運転開始予定＋月数＋掲載日


class D1Unavailable(RuntimeError):
    """D1 が引けなかった。部分的な一覧を書き出さずに止めるための例外。"""


def wrangler_json(command):
    """dealroom2 ディレクトリで wrangler d1 を実行し results を返す。

    ⚠️ 失敗を握りつぶさない。D1 が引けないまま続けると、D1 にしか無い案件
    （新規登録分）が丸ごと落ちた一覧を「最新」として公開してしまう。
    """
    # 非対話（launchd・cron）では npx wrangler の OAuth が失効する。
    # SCIX_WRANGLER にトークン自動更新ラッパー（~/.config/scix-cockpit/wr）を渡せるようにする。
    wrangler = os.environ.get("SCIX_WRANGLER")
    argv = ([wrangler] if wrangler else ["npx", "wrangler"]) + [
        "d1", "execute", D1_DB, "--remote", "--json", "--command", command]
    try:
        out = subprocess.run(
            argv, cwd=DEFAULT_D2, capture_output=True, text=True, timeout=180,
        )
    except Exception as e:  # noqa
        raise D1Unavailable(f"wrangler の起動に失敗: {e}")
    if out.returncode != 0:
        tail = (out.stderr or out.stdout or "").strip().splitlines()[-3:]
        raise D1Unavailable(f"wrangler が exit {out.returncode}: {' / '.join(tail)}")
    try:
        data = json.loads(out.stdout)
    except json.JSONDecodeError as e:
        raise D1Unavailable(f"wrangler の出力が JSON でない: {e}")
    if isinstance(data, list):
        return data[0]["results"]
    if isinstance(data, dict) and "result" in data:
        return data["result"][0]["results"]
    raise D1Unavailable(f"wrangler の出力の形が想定外: {type(data).__name__}")


def extract_pref(address):
    if not address:
        return None
    a = address.strip()
    for p in PREFECTURES:
        if a.startswith(p):
            return p
    m = re.match(r"^(.+?[都道府県])", a)
    if m:
        cand = PREF_ALIASES.get(m.group(1), m.group(1))
        return cand if cand in PREFECTURES else None   # 47都道府県に無い文字列（町名・郵便番号つき）は出さない
    return None


def norm_voltage(v):
    if not v:
        return None
    v = str(v).strip()
    if v in ("特高", "特別高圧", "特高圧"):
        return "特別高圧"
    if v in ("高圧",):
        return "高圧"
    return v


def norm_scheme(s):
    if not s:
        return None
    s = str(s).strip()
    if "完成" in s or "ターンキー" in s:
        return "完成渡し"
    if "権利" in s or "EPC" in s.upper():
        # 「EPCフリー」=買い手が自らEPC選定＝開発段階の権利譲渡に相当
        return "権利譲渡"
    return "権利譲渡"


# 運転開始予定として採ってよいのは「欄の全体が年月（と無害な添え字）だけ」のもの。
# 先頭一致や部分一致で拾うと、「未定（希望日は不可との回答）」のような注記の中の日付を見込みとして出してしまう。
_YM_PATTERNS = [
    re.compile(r"^(\d{4})-(\d{1,2})(?:-\d{1,2})?\s*(?:以降|頃|ごろ)?$"),
    re.compile(r"^(\d{4})/(\d{1,2})(?:/\d{1,2})?\s*(?:以降|頃|ごろ)?$"),
    re.compile(r"^(\d{4})年\s*(\d{1,2})月(?:\s*\d{1,2}日)?\s*(?:以降|頃|ごろ|予定|（予定）|\(予定\))?$"),
]
# 連系済み（live）の読み。蓄電所マーケットの段の決め方（DR2 の functions/_lib/grid_stage.ts）の「完工」「需給調整市場」と
# 一字ずつ同じにする（dayOf・doneMark・RUNNING_HINT・MARKET_HINT）。**ここだけを広げたり狭めたりしない**:
# 片方だけ変えると、会社サイトの「連系済」の件数とマーケットのカードの「運転中」の件数がまた食い違う。変えるときは DR2 の側と同じ回に。
_GS_DAY = re.compile(r"(20[0-9]{2})[-/年.]\s*([0-9]{1,2})(?:[-/月.]\s*([0-9]{1,2}))?")   # 欄のどこかに日付（年月まででも）
_GS_DONE_MARK = re.compile(r"済|あり")                                                      # 日付が分からず「済」とだけ書いた欄
_GS_RUNNING_HINT = re.compile(r"運転開始済|稼働中|稼働実績|連系済")                          # 運転開始予定欄に日付の代わりに書いてある言葉
_GS_MARKET_HINT = re.compile(r"需給調整市場[^。予]{0,12}(?:参加|参入)(?![^。]{0,3}予定)")    # 同（「参入予定」は読まない）
_CONTRACT_MONTHS = re.compile(
    r"^(?:ご?契約後|契約締結後)\s*(?:約)?\s*(\d{1,2})\s*(?:か|ヶ|ケ|カ|ヵ|箇)月\s*(?:程度|以内|前後|ほど)?$")
_LOOSE_YM = re.compile(r"(20\d{2})\s*[-/年]\s*(\d{1,2})")
# 月数が分からない案件で、工事費負担金が支払済と確認できないときに「これより手前の年月は守れない」とみなす月数
MIN_LEAD_MONTHS = {"高圧": 6, "特別高圧": 12}


def parse_ym_strict(value):
    """欄の全体が年月として読めるときだけ (年, 月) を返す。注記つき・範囲・「年内」は None。"""
    if value is None:
        return None
    v = str(value).strip().replace("　", " ")
    for pat in _YM_PATTERNS:
        m = pat.match(v)
        if m:
            y, mo = int(m.group(1)), int(m.group(2))
            if 2000 <= y <= 2100 and 1 <= mo <= 12:
                return (y, mo)
    return None


def _ym_str(ym):
    return f"{ym[0]:04d}-{ym[1]:02d}" if ym else None


def _fy_str(ym):
    if not ym:
        return None
    return f"{ym[0] if ym[1] >= 4 else ym[0] - 1}年度"


def _add_months(ym, n):
    idx = ym[0] * 12 + (ym[1] - 1) + int(n)
    return (idx // 12, idx % 12 + 1)


def _pos_int(v):
    """'12' / 12 / 12.0 → 12。0以下・120超・数でないものは None（D1 の --json は NULL を 'null' と出す）。"""
    try:
        n = int(round(float(v)))
    except (TypeError, ValueError):
        return None
    return n if 1 <= n <= 120 else None


def grid_cost_paid(p, today=None):
    """工事費負担金を払い終えたか（内部判定用の3値）。段の表示と同じ読み（_cost_kind）だけで決める。**案件ごとの値は公開しない**（判断①の範囲外。出すのは lead_summary の件数だけ）。
    2027-01-01 まで: ここだけ別の読み方で、段の表示（_cost_kind）と食い違う案件があった。
    分割の途中・一部だけ・割合が分からない物・保証金だけの物は払い終えにしない。"""
    if _cost_kind(p.get("constructionCostStatus"), p.get("constructionCostDate"), today) == "paid":
        return "paid"
    return "unpaid" if _gs_str(p.get("constructionCostStatus")).startswith(("未払", "未納")) else "unknown"


def _gs_str(v):
    """DR2 の str() と同じ: 無ければ空、あれば前後の空白を落とした文字列。"""
    return "" if v is None else str(v).strip()


def grid_done(p):
    """(完工の記録がある, 需給調整市場に参加した記録がある)。DR2 の gridStage の own.complete・own.market と同じ条件:
      完工         = completionDate に日付か「済」がある／operationStartDate に「運転開始済」「稼働中」「稼働実績」「連系済」とある
      需給調整市場 = marketJoinDate に日付か「済」がある／operationStartDate に「需給調整市場…参加（参入）」とある（「…予定」は除く）
    予定は別の欄（運転開始予定＝operationStartDate の日付・参入の予定＝marketPlanDate）に入る決まりなので、ここでは日付の前後を見ない（DR2 も見ない）。
    「完成渡し」は売り方で、完工ではない（scheme からは読まない）。"""
    op = _gs_str(p.get("operationStartDate"))
    comp, join = _gs_str(p.get("completionDate")), _gs_str(p.get("marketJoinDate"))
    complete = bool(_GS_DAY.search(comp) or _GS_DONE_MARK.search(comp) or _GS_RUNNING_HINT.search(op))
    market = bool(_GS_DAY.search(join) or _GS_DONE_MARK.search(join) or _GS_MARKET_HINT.search(op))
    return complete, market


_PLAN_ASIS = re.compile("予定(?:どおり|通り|より)|市場[^()。、・,;]{0,8}?(?:参入|参加)[^()。、・,;]{0,12}?(?:予定|見込み?)")
_PLAN_WORD = re.compile("予定|見込")
_PLAN_DONE = re.compile("完了|済|しました")
_PLAN_CONNECT = re.compile("運転開始|連系|運開")
_PLAN_GROW = re.compile("増設|二期|2期")
_PLAN_OTHER = re.compile("(?<!予定)(?<!見込)(?<!見込み)は|市場|参入|参加|追加|引渡|引き渡|精算|登記|契約|入金|支払|検査|竣工|完工")


def _plan_head(v):
    """運転開始の欄の頭の年月 (年, 月)|None と、その月に「予定・見込み」が掛かっているか。欄を（）。、・で区切って、区切りごとに「何の予定か」を見る:
      「予定どおり・予定通り・予定より」と「市場へ…参入予定」は予定と読まない／頭の区切りに「運転開始・連系」と「完了・済・しました」があれば（予定の字が無い限り）もう済んだ月／
      運転開始・連系の予定か、何の予定か書いていない区切り（「31日の予定」）だけを、この月の予定と読む。増設・市場への参入・引渡し などの予定は読まない。
    DR2 の functions/_lib/grid_stage.ts の planHead と同じ読み・同じ例の試験（片方だけ変えると件数が食い違う）"""
    s = _PLAN_ASIS.sub("", re.sub(r"\s+", "", unicodedata.normalize("NFKC", _gs_str(v))))
    m = re.search(r"(20[0-9]{2})[-/年.]([0-9]{1,2})", s) if re.match(r"[^0-9]{0,4}20[0-9]{2}", s) else None
    if not m:
        return None, False
    parts = [c for c in re.split(r"[()。、・,;]", s) if c]
    head = next((c for c in parts if m.group(0) in c), "")
    planned = not (_PLAN_CONNECT.search(head) and _PLAN_DONE.search(head) and not _PLAN_WORD.search(head)) and any(
        _PLAN_WORD.search(c) and not _PLAN_GROW.search(c) and (_PLAN_CONNECT.search(c) or not _PLAN_OTHER.search(c)) for c in parts)
    return (int(m.group(1)), int(m.group(2))), planned


def connect_wait(p, today=None):
    """完工したが、まだ系統につないでいない（連系待ち）か。DR2 の functions/_lib/grid_stage.ts の connectWait と同じ読み
    （売主側が「受電済み＝完工」と言う案件。マーケットのカードは「完工・受電済み／連系は◯年◯月の予定」で運転中と出さない）:
      完工の記録があって、需給調整市場の参加の記録も「運転開始済・稼働中・稼働実績・連系済」の言葉も無く、
      ① receivedDate（受電の日・日付か「済」）がある → 連系待ち
      ② receivedDate が無くても、運転開始予定の欄の頭の年月が今月より後で、完工の月より後 → 連系待ち
        その月に「予定」「見込み」と書いてあれば（_plan_head）、完工と同じ月でも、月が今月でも過ぎても連系待ちのまま
    返り: True／False（予定の月は cod_info が運転開始予定の欄から読む）"""
    op = _gs_str(p.get("operationStartDate"))
    comp, join = _gs_str(p.get("completionDate")), _gs_str(p.get("marketJoinDate"))
    if not (_GS_DAY.search(comp) or _GS_DONE_MARK.search(comp)):
        return False
    if _GS_DAY.search(join) or _GS_DONE_MARK.search(join) or _GS_RUNNING_HINT.search(op) or _GS_MARKET_HINT.search(op):
        return False
    rv = _gs_str(p.get("receivedDate"))
    if _GS_DAY.search(rv) or "済" in rv:
        return True
    plan, planned = _plan_head(op)
    if not plan:
        return False
    today = today or _jst_today()
    c = _GS_DAY.search(comp)
    comp_ym = (int(c.group(1)), int(c.group(2))) if c else None
    # 「予定」「見込み」と書いてある月は、今月になっても過ぎても「つながった」と読まない（2027-01-01: 月が替わっただけで連系済に数えていた案件があった）
    return (plan > (today.year, today.month) or planned) and (comp_ym is None or plan > comp_ym or (planned and plan == comp_ym))


def is_live(p, today=None):
    """連系済み・稼働中＝蓄電所マーケットの段が「完工」か「需給調整市場」まで進んだ案件（カードが「運転中」と出す案件と同じ）。
    需給調整市場に参加していれば完工も済み（段の並びで前が済む）。販売ステータスからは読まない（公開するのは「販売中」だけ）。
    完工したが連系待ち（connect_wait）の案件は、マーケットのカードが「運転中」と出さないので、ここも連系済みにしない。"""
    complete, market = grid_done(p)
    if market:
        return True
    return complete and not connect_wait(p, today)


def lead_info(p):
    """連系までの月数と起点。起点が回答書から明示で取れているものを優先する。
      payment     = 工事費負担金の入金後（leadMonthsFromPayment）
      apply       = 接続契約申込みの受付後（leadMonthsFromApply）
      contract    = 契約後（運転開始予定欄が「契約後Nか月」とだけ書かれている案件。cod_info が先に判定する）
      unspecified = constructionMonths。DR2 では起点が混在している＝起点を言い切らない
    """
    n = _pos_int(p.get("leadMonthsFromPayment"))
    if n:
        return n, "payment"
    n = _pos_int(p.get("leadMonthsFromApply"))
    if n:
        return n, "apply"
    n = _pos_int(p.get("constructionMonths"))
    if n:
        return n, "unspecified"
    return None, None


def cod_info(p, today):
    """連系の見込み（年月）と月数を決める。返り値 (codYm文字列|None, leadMonths|None, leadBasis|None, live)。

    年月は「守れる見込み」だけを出す:
      - 元は operationStartDate（運転開始予定日）。connectionDate は回答日なので、運転開始予定が**空のときだけ**、
        未来日なら保険で使う（文章が入っていて読めないときは使わない＝「不可と回答された希望日」を拾わない）
      - 過去の年月は出さない
      - 工事費負担金が支払済と確認できない案件は、今日入金しても間に合わない年月を出さない
        （月数が分かる案件は「今月＋月数」、分からない案件は電圧区分ごとの最短工期 MIN_LEAD_MONTHS で判定）
      - 支払済の案件は時計がもう回っているので、月数は出さない（年月が無ければ確認中）
      - 年月が月数よりずっと先（＋12か月超）なら月数は付けない（入金時期が先という意味で、並べると矛盾して見える）
      - 運転開始予定欄に読めない文章があり、その中の年月が「今月＋月数」よりずっと先なら、短い月数だけを出さない
    """
    if is_live(p, today):
        return None, None, None, True
    raw = str(p.get("operationStartDate") or "").strip()
    if raw.lower() == "null":
        raw = ""
    # 売主が運転開始予定を「契約後Nか月」と書いている案件は、それが一番正確な言い方。日付の保険より優先する
    m = _CONTRACT_MONTHS.match(raw)
    if m and _pos_int(m.group(1)):
        return None, _pos_int(m.group(1)), "contract", False
    this_month = (today.year, today.month)
    ym = parse_ym_strict(raw)
    if not ym and not raw:
        alt = parse_ym_strict(p.get("connectionDate"))
        if alt and alt >= this_month:
            ym = alt
    if ym and ym < this_month:
        ym = None
    if connect_wait(p, today):   # 工事は終わっている＝入金からの月数は出さない。予定の月だけ（DR2 の connectWait の plan と同じ: 受電・完工の月より後で、今月以降）
        plan, planned = _plan_head(raw)
        rv = _GS_DAY.search(_gs_str(p.get("receivedDate")))
        got = rv or "済" in _gs_str(p.get("receivedDate"))
        c = rv or _GS_DAY.search(_gs_str(p.get("completionDate")))
        base = (int(c.group(1)), int(c.group(2))) if c else None
        ok = plan and plan >= this_month and (base is None or plan > base or (planned and not got and plan == base))
        return (_ym_str(plan) if ok else None), None, None, False
    months, basis = lead_info(p)
    paid = grid_cost_paid(p, today)
    if paid == "paid":
        return _ym_str(ym), None, None, False
    if ym:
        floor = months if months else MIN_LEAD_MONTHS.get(norm_voltage(p.get("voltage")), 6)
        if _add_months(this_month, floor) > ym:
            ym = None
    if ym and months and ym > _add_months(this_month, months + 12):
        months, basis = None, None
    if not ym and months and raw:
        hints = [(int(y), int(mo)) for y, mo in _LOOSE_YM.findall(raw) if 1 <= int(mo) <= 12]
        if hints and max(hints) > _add_months(this_month, months + 12):
            months, basis = None, None
    return _ym_str(ym), months, basis, False


LEAD_AREA_MIN = 5   # 管区ごとの控えは、月数が在る案件がこの数以上の管区だけ（市場データの頁の MIN_GROUP と同じ）


def lead_summary(items, today):
    """連系までの月数の控え（件数だけ・案件の番号は入れない）。一覧の leadMonths は、払い終えた・もうつながっている・予定の日がずっと先の案件では空なので、
    「月数が在るのに数えていない」件数は一覧だけからは分からない。市場データの頁が、除いた件数と、除かない時の数を書くのに使う。
    items: [(DR2 の案件（上書き済み）, 公開の1件)]。
      withMonths 月数が在る件数／none 月数が無い件数／excluded 月数は在るが数えていない訳ごとの件数／byArea 除いた物も入れた時の管区ごとの数"""
    exc = {"paid": 0, "live": 0, "later": 0}
    months, by_area = [], {}
    for p, rec in items:
        n = rec.get("leadMonths") or lead_info(p)[0]
        if not n:
            continue
        months.append(n)
        by_area.setdefault(rec.get("area") or "確認中", []).append(n)
        if rec.get("leadMonths"):
            continue
        exc["live" if is_live(p, today) else "paid" if grid_cost_paid(p, today) == "paid" else "later"] += 1
    areas = {}
    for a, xs in sorted(by_area.items()):
        if len(xs) >= LEAD_AREA_MIN:
            areas[a] = {"n": len(xs), "within12": sum(x <= 12 for x in xs), "over24": sum(x > 24 for x in xs), "median": statistics.median(xs)}
    return {"withMonths": len(months), "none": len(items) - len(months), "excluded": exc, "byArea": areas}


# 電力の手続きの段の読み（DR2 の functions/_lib/grid_stage.ts の depositKind・costKind・gridStage と同じ条件。片方だけ変えると件数が食い違う。
#   払ったかの読みは、ここ1か所を段の表示〔derive_status〕と月数の控え〔grid_cost_paid〕の両方が使う）
_GS_PAID_WORD = re.compile(r"(?:支払い?|払い?込み?|振替払込|振り?込み?|入金|納付)\s*(?:済|完了)")
_GS_PAID_NEG_BEFORE = re.compile(r"未|まだ|不")
_GS_PAID_NEG_AFTER = re.compile(r"^\s*み?\s*(?:予定|見込|の?見通し|前|待ち|か(?!ら)|[？?]|では?な|でな|じゃな|になっていな|していな|とな(?:ら|って)な)")
_GS_CLAUSE = re.compile(r"[・、，,。；;：:（()）\s]")
_GS_APPROVAL_HINT = re.compile(r"供給承諾|接続承諾|契約申込み?への(?:承諾|回答)|契約申込回答")
# 「◯円を YYYY-MM-DD に ◯◯ へ振込（振込の控えあり）」「払込の手続き済み（YYYY-MM-DD…控えあり）」＝払った（日付が今日より後＝予約なら違う・日付の無い文は読まない）。DR2 の SLIP_PAID と同じ
_GS_SLIP_PAID = re.compile(r"^[^。（(]{0,40}円\s*(?:〔[^〕]*〕)?\s*を\s*(20[0-9]{2}-[0-9]{2}-[0-9]{2})\s*に[^。（(]{1,40}へ(?:振込|払込)\s*[（(][^）)]*控えあり"
                           r"|^払込の手続き済み\s*[（(]\s*(20[0-9]{2}-[0-9]{2}-[0-9]{2})[^）)]*控えあり")
# 払ったと書いてあっても、全額を払い終えたと読まない文（一部だけ・分割の途中・残りがまだ・残りの年月が先・保証金だけ・予定）。NFKC にそろえ、〔…〕の注を外した字で見る。
# 決まりの中身は DR2 の PART_*・DEP_USED・PLAN_PAREN と同じ（説明もそちら）。片方だけ変えない
_GS_PART_HEAD = re.compile(r"一部|[0-9]\s*[割%]")
_GS_PART_WHOLE = re.compile(r"100\s*%|10\s*割")
_GS_PART_PAREN = re.compile(r"\(\s*(?:一部|[0-9.]+\s*%\s*(?:分|のみ|だけ|まで))")
_GS_PART_SPLIT = re.compile(r"分割(?!なし|ではな|せず|払いではな|払いなし)|[0-9一二三四五六]\s*(?:回目|期目|回分|期分)|第\s*[0-9一二三四五六]\s*[回期]|[0-9]/[2-9]\s*回"
                            r"|初回|半額|半金|(?<!案)内金|着手金|頭金|手付")
_GS_PART_FULL = re.compile(r"(?<!目は)(?<!目の)(?<!目が)全額(?!では|でな|じゃ)|(?<!未)完済(?!では|でな|じゃ|していな)|回とも|(?:いずれも|すべて|全て|一括(?:で|して)?)(?:払込|振込|支払い?|入金)")
_GS_PART_REST = re.compile(r"残(?:額|り|金)(?:(?!(?:に|を)(?:払込|振込|入金|支払)(?!の?予定|み予定|待ち))[^。・、)]){0,40}"
                           r"(?:未払|未納|未入金|予定|これから|来年|来期|買主負担|買主の負担|買主が負担|譲渡後|待ち|(?:期日|期限|請求)(?![^。・、)]{0,20}(?:に|どおり|通り)(?:払込|振込|入金|支払)(?!の?予定)))"
                           r"|残(?:額|り|金)が?あり|(?:増額|追加|差額)[^。・、)]{0,15}(?:未払|未納|請求の?待ち|は請求)|[2-9二三四五六]\s*(?:回目|期目)[^。、)]{0,20}(?:未払|未納|未入金)|割合は確認中")
_GS_PART_LATER = re.compile(r"(?:残(?:額|り|金)|[2-9二三四五六]\s*(?:回目|期目))[^。・、)]{0,30}?(20[0-9]{2})\s*[-/年.]\s*([0-9]{1,2})")
_GS_DEP_USED = re.compile(r"差し?引|控除|充当|除|引い|残|全額|負担金(?!保証金)(?!(?:は|の請求は?|が)?(?:未|まだ|これから))|込み|含")
_GS_PLAN_PAREN = re.compile(r"\(\s*(?:20[0-9]{2}\s*[-/年.]\s*[0-9]{1,2}(?:\s*[-/月.]\s*[0-9]{1,2}日?)?月?\s*)?(?:に|の)?\s*(?:振込|支払い?|入金|払込)?の?(?:予定|見込)(?!どおり|通り|額|日)")
LV_STUDY, LV_APPLY, LV_DEPOSIT, LV_MS, LV_APPROVAL, LV_COST, LV_COMPLETE, LV_MARKET = range(8)


def _paid_in(s, other=None):
    """文の中に「払った」と読める言葉があるか。other＝その言葉の前（同じ区切りの中）にあれば別の物の支払い。"""
    for m in _GS_PAID_WORD.finditer(s):
        clause = _GS_CLAUSE.split(s[:m.start()])[-1]
        if _GS_PAID_NEG_BEFORE.search(clause) or (other and other in clause) or _GS_PAID_NEG_AFTER.match(s[m.end():m.end() + 12]):
            continue
        return True
    return False


def _jst_today():
    """日本の今日（端末の時刻の設定によらない。DR2 と同じ）"""
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()


def _slip_paid(s, today=None):
    """振込の控えを見て「払った」と書いた文か（DR2 の slipPaidDay）。"""
    m = _GS_SLIP_PAID.match(unicodedata.normalize("NFKC", s))
    return bool(m) and (m.group(1) or m.group(2)) <= (today or _jst_today()).isoformat()


def _pay_parts(s):
    """(そろえた字, 頭の句, すぐ後ろの括弧)"""
    t = re.sub(r"〔[^〕]*〕", "", unicodedata.normalize("NFKC", s))
    head = re.split(r"[(。]", t)[0]
    m = re.match(r"\([^)]*\)?", t[len(head):])
    return t, head, m.group(0) if m else ""


def _partly_paid(s, today=None):
    t, head, paren = _pay_parts(s)
    if _GS_PART_HEAD.search(_GS_PART_WHOLE.sub("", head)) or _GS_PART_PAREN.match(paren) or _GS_PART_REST.search(t):
        return True
    ym = (today or _jst_today()).isoformat()[:7]
    if any("%s-%02d" % (m.group(1), int(m.group(2))) > ym for m in _GS_PART_LATER.finditer(t)):
        return True
    return bool(_GS_PART_SPLIT.search(t)) and not _GS_PART_FULL.search(t)


def _deposit_only(s, slip):
    """払ったのは保証金だけか。slip＝振込の控えの文（振り込んだ物＝日付の前の字と、控えの括弧の中）"""
    _, head, paren = _pay_parts(s)

    def dep(x):
        return "保証金" in x and not _GS_DEP_USED.search(x)
    if slip:
        return dep(re.split(r"20[0-9]{2}-", head)[0]) or dep(paren)
    return bool(re.match(r"\(\s*(?:系統連系)?(?:工事費負担金)?保証金", paren)) and dep(paren)


def _deposit_kind(status, date, today=None):
    s = _gs_str(status)
    if s.startswith("不要"):
        return "none"
    if s.startswith(("未", "まだ")):
        return "unpaid"
    if s.startswith("請求書待ち"):
        return ""
    if s.startswith("請求"):
        return "billed"
    applied = re.search(r"充当(?!\s*(?:予定|見込|前|待ち|でき|され(?:な|ず)|しな))", s) and not re.search(r"未充当|まだ充当", s)
    if _paid_in(s) or applied or _slip_paid(s, today) or (not s and _GS_DAY.search(_gs_str(date))):
        return "paid"
    return ""


def _cost_kind(status, date, today=None):
    s = _gs_str(status)
    slip = _slip_paid(s, today)
    said = slip or (not s.startswith(("未", "まだ")) and _paid_in(re.split(r"[（(。]", s)[0], "保証金") and not _GS_PLAN_PAREN.match(_pay_parts(s)[2]))
    if said and not _deposit_only(s, slip):
        return "partial" if _partly_paid(s, today) else "paid"
    if re.search(r"^[0-9]+\s*[%％]\s*支払|分割払い", s):
        return "partial"
    if re.search(r"請求済|請求書あり", s) and not s.startswith(("概算", "未請求")):
        return "billed"
    if s.startswith(("概算", "未請求")):
        return "estimate"
    return "paid" if not s and _GS_DAY.search(_gs_str(date)) else ""


def grid_level(p, today=None):
    """記録のある、いちばん進んだ手続きの段（0＝接続検討の回答 … 4＝本回答・5＝負担金の支払い・6＝完工・7＝需給調整市場）。記録が1つも無ければ -1。
    蓄電所マーケットのカードの「いま」と同じ決め方（DR2 の gridStage の level）。中の値は公開しない（公開するのは derive_status の言葉だけ）。"""
    def day(k):
        m = _GS_DAY.search(_gs_str(p.get(k)))
        return tuple(int(x) if x else 0 for x in m.groups()) if m else None
    ds, cs, said = _gs_str(p.get("depositStatus")), _gs_str(p.get("constructionCostStatus")), _gs_str(p.get("gridStageSaid"))
    dep, cost = _deposit_kind(ds, p.get("depositDate"), today), _cost_kind(cs, p.get("constructionCostDate"), today)
    approval, conn = day("approvalDate"), day("connectionDate")
    complete, market = grid_done(p)
    own = {
        # 回答日が本回答と同じ日なら、それは本回答の日＝接続検討の段に写さない
        LV_STUDY: day("studyAnswerDate") or (conn and conn != approval) or "接続検討" in cs or said == "接続検討結果あり",
        LV_APPLY: day("supplyApplyDate") or re.search(r"発調|発電量調整", ds) or dep == "billed",
        LV_DEPOSIT: dep in ("paid", "none"),
        LV_MS: day("applicationAcceptedDate") or _gs_str(p.get("msNo")),
        LV_APPROVAL: approval or said == "本回答あり" or _GS_APPROVAL_HINT.search(cs) or cost in ("billed", "partial"),
        LV_COST: cost == "paid",
        LV_COMPLETE: complete,
        LV_MARKET: market,
    }
    return max([k for k, v in own.items() if v], default=-1)


def derive_status(p, today):
    """進み具合の言葉。段の記録（grid_level）がある物だけを書き、記録が無い案件は None（頁では「段の記録なし」）。
      連系済               完工・需給調整市場の参加の記録があり、連系待ちでない（is_live＝蓄電所マーケットが「運転中」と出す案件）
      負担金確定           契約申込みの本回答が出ている（工事費負担金の額が決まった段）。負担金を払った物・完工して連系待ちの物も入る
      接続検討なし（低圧） 低圧（50kW未満）には接続検討の手続きが無く、契約の申込みから始まる（資源エネルギー庁 2026-10-06 資料2 15ページ）
      接続検討回答済       接続検討の回答から、本回答の前まで（発電調整の申込・保証金の支払い・受付番号まで進んだ物も入る）
    2026-12-30 まで: 保証金（depositStatus）の支払いを「負担金確定」と読み、段の記録が無い案件も「接続検討回答済」と書いていた。"""
    if is_live(p, today):
        return "連系済"
    lv = grid_level(p, today)
    if lv >= LV_APPROVAL:
        return "負担金確定"
    if norm_voltage(p.get("voltage")) == "低圧":
        return "接続検討なし（低圧）"
    return "接続検討回答済" if lv >= LV_STUDY else None


def apply_overlay(p, edits):
    if not edits:
        return p
    out = dict(p)
    for f in OVERLAY_STR:
        if f in edits and edits[f] != "":
            out[f] = edits[f]
    for f in OVERLAY_NUM:
        if f in edits and edits[f] != "":
            try:
                out[f] = float(edits[f])
            except ValueError:
                pass
    return out


def to_public(p, today):
    pref = extract_pref(p.get("address"))
    area = AREA_MAP.get(str(p.get("gridOperator") or "").strip())
    if not area and pref:
        area = PREF_TO_AREA.get(pref)
    mw = p.get("mw")
    mwh = p.get("capacityMwh")
    if mwh is None and isinstance(p.get("capacity"), (int, float)):
        mwh = round(p["capacity"] / 100) / 10  # kWh → MWh
    rec = {
        "id": p.get("id"),
        "area": area,
        "pref": pref,
        "voltage": norm_voltage(p.get("voltage")),
        "mw": round(float(mw), 2) if isinstance(mw, (int, float)) else None,
        "mwh": round(float(mwh), 1) if isinstance(mwh, (int, float)) else None,
        "cod": None, "codYm": None, "leadMonths": None, "leadBasis": None, "live": False,
        "status": derive_status(p, today),
        "scheme": norm_scheme(p.get("saleType")),
        "firstSeen": None, "updatedAt": None,   # main() が前回の一覧から持ち回る
    }
    ym, months, basis, live = cod_info(p, today)
    rec["codYm"] = ym
    rec["cod"] = _fy_str(parse_ym_strict(ym)) if ym else None
    rec["leadMonths"], rec["leadBasis"], rec["live"] = months, basis, live   # live の案件の status は derive_status が「連系済」にしている
    return {k: rec.get(k) for k in PUBLIC_KEYS}


def first_seen_from_git(repo_dir, rel_path="projects.json"):
    """掲載日の初期値を git の履歴から起こす（schema 1→2 の移行で1回だけ使う）。
    古い順に projects.json の版をたどり、各 id が「今の掲載が始まった日」を返す。いったん消えて戻った id は戻った日。
    git が使えない・履歴が無いときは {} を返す（その場合は掲載日なしで始まる）。"""
    try:
        log = subprocess.run(["git", "-C", repo_dir, "log", "--reverse", "--format=%H %cs", "--", rel_path],
                             capture_output=True, text=True, timeout=60)
        if log.returncode != 0:
            return {}
        seen, prev_ids = {}, set()
        for line in log.stdout.splitlines():
            sha, day = line.split()[:2]
            blob = subprocess.run(["git", "-C", repo_dir, "show", f"{sha}:{rel_path}"],
                                  capture_output=True, text=True, timeout=30)
            if blob.returncode != 0:
                continue
            try:
                ids = {x.get("id") for x in json.loads(blob.stdout).get("projects", [])}
            except (json.JSONDecodeError, AttributeError):
                continue
            for i in ids - prev_ids:
                seen[i] = day
            prev_ids = ids
        return {i: d for i, d in seen.items() if i in prev_ids}
    except Exception:  # noqa: BLE001 — 掲載日が起こせないだけで一覧の生成は止めない
        return {}


def selftest():
    """連系の見込みの読み取り規則の自己検査（CI の py39-import.yml から呼ぶ。D1 は引かない）。
    ⚠️ ここは公開リポジトリ。**実案件の文言・ID・金額を写さない**。検査データは型だけ似せた合成の文にする。"""
    t = datetime.date(2026, 9, 20)
    HV, SHV = {"voltage": "高圧"}, {"voltage": "特別高圧"}
    def c(d, base=HV):
        x = dict(base); x.update(d); return x
    cases = [
        # (案件の欄, 期待する (codYm, leadMonths, leadBasis, live))
        (c({"operationStartDate": "2027-06"}), ("2027-06", None, None, False)),
        (c({"operationStartDate": "2027/6"}), ("2027-06", None, None, False)),
        (c({"operationStartDate": "2027年8月（予定）"}), ("2027-08", None, None, False)),
        (c({"operationStartDate": "2027-12-08"}), ("2027-12", None, None, False)),
        # 回答日（過去）は連系見込みに使わない
        (c({"connectionDate": "2025-02-01"}), (None, None, None, False)),
        (c({"connectionDate": "2025-02-01", "operationStartDate": "2027-12"}), ("2027-12", None, None, False)),
        # 運転開始予定が空で、回答日の欄に未来日が入っているときだけ保険で使う
        (c({"connectionDate": "2027-11-30"}), ("2027-11", None, None, False)),
        # 文章が入っていて読めないときは、回答日の欄の保険も使わない（不可と回答された希望日を拾わない）
        (c({"operationStartDate": "未定（希望日は不可との回答。調整中）", "connectionDate": "2027-07-01",
            "leadMonthsFromPayment": "8"}), (None, 8, "payment", False)),
        # 注記つきの日付は年月として採らない
        (c({"operationStartDate": "2027年3月1日（申請時の希望日。再設定が必要）", "leadMonthsFromPayment": 18}),
         (None, 18, "payment", False)),
        (c({"operationStartDate": "2030〜2031年頃"}), (None, None, None, False)),
        (c({"operationStartDate": "2026年内予定"}), (None, None, None, False)),
        # 今から入金しても間に合わない年月は出さず、月数にする
        (c({"operationStartDate": "2027-01", "leadMonthsFromPayment": 12, "constructionCostStatus": "未払"}),
         (None, 12, "payment", False)),
        (c({"operationStartDate": "2027-01", "constructionMonths": 12}), (None, 12, "unspecified", False)),
        # 月数が分からない案件は、電圧区分ごとの最短工期より手前の年月を出さない
        (c({"operationStartDate": "2026/9", "depositStatus": "未払"}), (None, None, None, False)),
        (c({"operationStartDate": "2026-12"}), (None, None, None, False)),
        (c({"operationStartDate": "2027-03"}), ("2027-03", None, None, False)),
        (c({"operationStartDate": "2027-06"}, SHV), (None, None, None, False)),
        (c({"operationStartDate": "2027-09"}, SHV), ("2027-09", None, None, False)),
        # 間に合うなら年月＋月数
        (c({"operationStartDate": "2027-10", "leadMonthsFromPayment": 8}), ("2027-10", 8, "payment", False)),
        # 年月が月数よりずっと先なら月数は付けない／「以降」は年月として読む
        (c({"operationStartDate": "2031-11以降", "leadMonthsFromPayment": 7, "leadMonthsFromApply": 85}),
         ("2031-11", None, None, False)),
        # 読めない文章の中にずっと先の年月があるとき、短い月数だけを出さない
        (c({"operationStartDate": "2031年11月頃の見込み（系統側の工事待ち）", "leadMonthsFromPayment": 7}),
         (None, None, None, False)),
        # 支払済なら月数は出さない（年月が無ければ確認中）
        (c({"operationStartDate": "2026-10", "leadMonthsFromPayment": 12, "constructionCostStatus": "支払済"}),
         ("2026-10", None, None, False)),
        (c({"operationStartDate": "2025-10-25", "constructionMonths": 4, "constructionCostStatus": "支払済"}),
         (None, None, None, False)),
        # 自由記述の支払状況は「支払済」と見なさない
        (c({"operationStartDate": "2027-01", "leadMonthsFromPayment": 12,
            "constructionCostStatus": "一部入金済み・残額は別途"}), (None, 12, "payment", False)),
        # 「支払済」で始まらない払い終えの書き方（2026-12-31）。保証金だけ・分割の途中・残りがある物は払い終えにしない
        (c({"operationStartDate": "2026-10", "leadMonthsFromPayment": 12, "constructionCostStatus": "払込済み（控えは取り寄せ中）"}), ("2026-10", None, None, False)),
        (c({"leadMonthsFromPayment": 12, "constructionCostStatus": "払込の手続き済み（2026-09-01 付の振込の控えあり・領収書は確認中）"}), (None, None, None, False)),
        (c({"leadMonthsFromPayment": 12, "constructionCostStatus": "請求額 1,000円〔税込〕を 2026-09-01 に架空電力へ振込（振込の控えあり）"}), (None, None, None, False)),
        (c({"leadMonthsFromPayment": 12, "constructionCostStatus": "保証金 1,000円を 2026-09-01 に架空電力へ振込（振込の控えあり）"}), (None, 12, "payment", False)),
        (c({"leadMonthsFromPayment": 12, "constructionCostStatus": "分割払い（1回目 払込済・2回目は来年）"}), (None, 12, "payment", False)),
        (c({"leadMonthsFromPayment": 12, "constructionCostStatus": "払込済み（1回目だけ。2回目は来年）"}), (None, 12, "payment", False)),
        (c({"leadMonthsFromPayment": 12, "constructionCostStatus": "未払込（請求済）"}), (None, 12, "payment", False)),
        # 起点の優先順
        (c({"leadMonthsFromApply": 24, "constructionMonths": 30}), (None, 24, "apply", False)),
        (c({"operationStartDate": "契約後6か月"}), (None, 6, "contract", False)),
        (c({"operationStartDate": "契約後 約6ヶ月程度", "connectionDate": "2027-11-30", "constructionMonths": 9,
            "constructionCostStatus": "支払済"}), (None, 6, "contract", False)),
        (c({"constructionMonths": "null"}), (None, None, None, False)),
        # 過去の予定は出さない
        (c({"operationStartDate": "2025-12", "constructionMonths": 9}), (None, 9, "unspecified", False)),
        # 連系済みは、蓄電所マーケットの段の「完工」「需給調整市場」と同じ読み（運転開始予定欄の決まった言葉）。
        # 前の版は欄の全体が決まり文句の時だけだったが、マーケットは欄の中の言葉で読むので、それに合わせた（件数を食い違わせない）
        (c({"operationStartDate": "運転開始済み"}), (None, None, None, True)),
        (c({"operationStartDate": "需給調整市場に参加・稼働実績あり", "constructionMonths": 9}), (None, None, None, True)),
        (c({"operationStartDate": "需給調整市場へ参入済み"}), (None, None, None, True)),
        # 「参入予定」「参加の予定」は連系済みにしない
        (c({"operationStartDate": "需給調整市場に参入予定", "constructionMonths": 9}), (None, 9, "unspecified", False)),
        (c({"operationStartDate": "需給調整市場に参加の予定", "constructionMonths": 9}), (None, 9, "unspecified", False)),
        # 専用の欄（完工の日・需給調整市場の参加の日）。日付か「済」。運転開始予定欄に昔の予定が残っていても連系済み
        (c({"completionDate": "2026-05-20"}), (None, None, None, True)),
        (c({"completionDate": "2026-05", "operationStartDate": "2026-04", "leadMonthsFromPayment": 8}), (None, None, None, True)),
        (c({"completionDate": "済"}), (None, None, None, True)),
        (c({"marketJoinDate": "2026-08-01"}), (None, None, None, True)),
        (c({"marketJoinDate": "済", "operationStartDate": "2027-10"}), (None, None, None, True)),
        # 欄が空・読めない字だけなら連系済みにしない（予定は運転開始予定欄で読む）
        (c({"completionDate": "", "marketJoinDate": None, "operationStartDate": "2027-10", "leadMonthsFromPayment": 8}),
         ("2027-10", 8, "payment", False)),
        (c({"completionDate": "未定", "operationStartDate": "2027-10"}), ("2027-10", None, None, False)),
        # 売り方が完成渡しでも、完工の記録が無ければ連系済みにしない
        (c({"saleType": "完成渡し", "operationStartDate": "2027-10"}), ("2027-10", None, None, False)),
        # 完工したが連系待ち（受電の日がある・DR2 の connectWait と同じ）は連系済みにしない。連系の予定の月は運転開始予定の欄から（支払済なら月数は出さない）
        (c({"completionDate": "2026-09-10", "receivedDate": "2026-09-10", "operationStartDate": "2027-01-31", "constructionCostStatus": "支払済"}), ("2027-01", None, None, False)),
        (c({"completionDate": "2026-09-10", "receivedDate": "済", "operationStartDate": "2026-09-10"}), (None, None, None, False)),
        # 受電の印が無くても、完工の月より後で今月より後の運転開始の予定がある＝連系待ち
        (c({"completionDate": "2026-09", "operationStartDate": "2027-03", "constructionCostStatus": "支払済"}), ("2027-03", None, None, False)),
        # 「予定」と書いてある月は、過ぎても連系済みにしない（月も出さない）。予定の字の無い日付だけなら今までどおり連系済み
        (c({"completionDate": "2026-05", "operationStartDate": "2026年6月（予定）", "constructionCostStatus": "支払済"}), (None, None, None, False)),
        (c({"completionDate": "2026-05", "operationStartDate": "2026-06"}), (None, None, None, True)),
        (c({"completionDate": "2026-05", "operationStartDate": "2026年5月予定", "leadMonthsFromPayment": 12}), (None, None, None, False)),
        # 月に掛かる「予定」だけを読む（DR2 の tests/connect_wait.test.mjs と同じ例）
        *[(c({"completionDate": "2026-04", "operationStartDate": s}), (None, None, None, False)) for s in (
            "2026年6月（30日の予定・竣工は2026年4月に済み）", "2026-06（予定）", "2026年6月 運転開始予定", "2026年6月末見込み", "予定 2026年6月", "2026/6/25 予定", "2026 年 6 月 予定", "２０２６年６月予定",
            "2026年6月 運転開始（予定）", "2026年6月 連系（予定）", "2026-06 系統連系(見込み)", "2026年6月30日 運転開始（予定）", "2026年6月（30日）予定", "2026年6月(末)予定", "2026年6月、運転開始予定", "2026年6月・運転開始予定", "2026年6月 追加工事の後に連系予定", "2026年6月 需給調整市場と同時に運転開始予定", "2026年6月 工事完了予定", "連系は2026年6月の予定",
            "2026年6月以降（売主の見込みは2026年6月〜7月ごろ）", "2026年6月 工事完了・連系予定", "2026年6月 竣工済、運転開始予定")],
        *[(c({"completionDate": "2026-04", "operationStartDate": s}), (None, None, None, True)) for s in (
            "2026年6月 連系完了（予定どおり）", "2026-06 予定どおり運転開始", "2026年6月に系統連系（予定より前倒し）", "2026年6月 運転開始（増設は予定）", "2026-06 連系・需給調整市場は2027年3月に参入予定",
            "2026-06 商業運転開始、需給調整市場は2027年度の見込み", "2026-06 運開済（増設予定）", "2026年6月 運転開始しました（市場参入は予定）",
            "予定通り2026年6月に運転開始", "2026年6月 連系完了（需給調整市場の運転開始は2027年3月予定）", "2026年6月 運転開始（引渡しは2027年3月の予定）", "2026年6月 運転開始（増設分の運転開始は2027年3月予定）",
            "2026年6月 運転開始 2027年4月市場参入予定", "2026年6月に運転開始し市場参入は2027年度予定", "2026年6月 連系完了 市場参入予定")],
        (c({"completionDate": "2026-04", "operationStartDate": "2026年度（2027-03 予定）"}), ("2027-03", None, None, False)),
        # 受電の日があっても、需給調整市場に参加・運転開始予定の欄に連系済みとあれば連系済み
        (c({"completionDate": "2026-09-10", "receivedDate": "2026-09-10", "marketJoinDate": "済"}), (None, None, None, True)),
        (c({"completionDate": "2026-09-10", "receivedDate": "2026-09-10", "operationStartDate": "2027年1月 連系済み"}), (None, None, None, True)),
    ]
    bad = 0
    for src, want in cases:
        got = cod_info(src, t)
        if got != want:
            bad += 1
            print(f"NG {src} → {got}（期待 {want}）", file=sys.stderr)
    # 公開キーに自由記述・住所の断片が紛れ込まないこと
    rec = to_public({"id": "HV-0", "address": "架空市見本町1-2-3", "voltage": "高圧", "status": "販売中",
                     "operationStartDate": "売主の説明では12か月（99万円入金済み）",
                     "constructionCostStatus": "一部（99万円）入金済み"}, t)
    dump = json.dumps(rec, ensure_ascii=False)
    if list(rec) != PUBLIC_KEYS or "99" in dump or "見本町" in dump or rec["pref"] is not None:
        bad += 1
        print(f"NG 公開項目に想定外の値: {rec}", file=sys.stderr)
    # 進み具合（status）と live は同じ決め方: 完工か需給調整市場の記録がある案件だけ「連系済」。販売ステータスからは読まない
    st_cases = [
        ({"completionDate": "2026-05-20"}, ("連系済", True)),
        ({"completionDate": "2026-09-10", "receivedDate": "2026-09-10", "depositStatus": "支払済", "operationStartDate": "2027-01"}, ("負担金確定", False)),   # 完工・連系待ち
        ({"marketJoinDate": "済", "depositStatus": "支払済"}, ("連系済", True)),
        ({"depositStatus": "支払済"}, ("接続検討回答済", False)),   # 保証金の支払いは負担金ではない
        ({"depositStatus": "支払済", "approvalDate": "2026-11-20"}, ("負担金確定", False)),
        ({"constructionCostStatus": "支払済"}, ("負担金確定", False)),
        ({"constructionCostStatus": "売主負担・保証金は支払済"}, (None, False)),
        ({"constructionCostStatus": "未払込済"}, (None, False)),
        ({"connectionDate": "2026-05-20"}, ("接続検討回答済", False)),
        ({"connectionDate": "2026-05-20", "approvalDate": "2026-05-20"}, ("負担金確定", False)),
        ({"gridStageSaid": "接続検討結果あり"}, ("接続検討回答済", False)),
        ({"applicationAcceptedDate": "2026-08-01"}, ("接続検討回答済", False)),
        ({"status": "販売中", "operationStartDate": "2027-10"}, (None, False)),   # 段の記録なし
        ({"voltage": "低圧", "status": "販売中"}, ("接続検討なし（低圧）", False)),
        ({"voltage": "低圧", "completionDate": "2026-05-20"}, ("連系済", True)),
    ]
    for src, want in st_cases:
        r = to_public(dict({"id": "HV-0", "voltage": "高圧"}, **src), t)
        if (r["status"], r["live"]) != want:
            bad += 1
            print(f"NG {src} → {(r['status'], r['live'])}（期待 {want}）", file=sys.stderr)
    # 払ったかの読み（段の表示と月数の控えが使う1つの読み）。DR2 の tests/grid_stage.test.mjs の COST_CASES・DEPOSIT_CASES と同じ例（片方だけ変えない）
    t2 = datetime.date(2026, 12, 30)
    COST_CASES = [
        ("支払済", "", "paid"),
        ("払込済み（控えは取り寄せ中）", "", "paid"),
        ("負担金支払済", "", "paid"),
        ("確定・払込済み（2026-03-03 請求）", "", "paid"),
        ("請求額 1,000円〔税込〕を 2026-03-03 に架空電力へ振込（振込の控えあり・領収書は未着）", "", "paid"),
        ("900円〔税込〕を 2026-04-04 に架空電力へ振込（振込の控えあり）。負担金 1,000円から保証金 100円を差し引いた額", "", "paid"),
        ("保証金 100円を差し引いた 900円を 2026-04-04 に架空電力へ振込（振込の控えあり）", "", "paid"),
        ("請求額 900円〔税込・保証金 100円を控除〕を 2026-04-04 に架空電力へ振込（振込の控えあり）", "", "paid"),
        ("残額 900円を 2026-04-04 に架空電力へ振込（振込の控えあり）", "", "paid"),
        ("払込の手続き済み（2026-03-03 付の振込の控えあり・領収書は確認中）", "", "paid"),
        ("支払済（保証金を当てて、残りを 2026-05-05 に払込）", "", "paid"),
        ("支払済（全額。10% 100円を2026-03-03、残り 900円を2026-05-05に払込・請求書と受領証）", "", "paid"),
        ("支払済（保証金10%は2025年3月・残り90%は2025年5月）", "", "paid"),
        ("支払済（分割の2回とも払込済）", "", "paid"),
        ("支払済（分割払い・全額払込済）", "", "paid"),
        ("支払済（分割なし・一括）", "", "paid"),
        ("支払済（保証金を差し引いた残額を買主が払込）", "", "paid"),
        ("残額支払済", "", "paid"),
        ("100％入金済", "", "paid"),
        ("100%支払済", "", "paid"),
        ("", "2026-03-03", "paid"),
        ("1,000円を 2027-05-05 に架空電力へ振込（振込の控えあり）", "", ""),
        ("請求額を架空電力へ振込（振込の控えあり）", "", ""),
        ("1,000円を 2026-04-04 に架空電力へ振込の予定", "", ""),
        ("払込の手続き済み（領収書は確認中）", "", ""),
        ("保証金 100円を 2026-03-03 に架空電力へ振込（振込の控えあり）", "", ""),
        ("100円を 2026-03-03 に架空電力へ振込（系統連系保証金・振込の控えあり）", "", ""),
        ("売主負担（価格に含む）・保証金100円は2026-03-03支払済み", "", ""),
        ("保証金は支払済み・負担金は未払い", "", ""),
        ("支払済（保証金のみ）", "", ""),
        ("支払済（系統連系保証金 100円）", "", ""),
        ("支払済（保証金。負担金の請求は未着）", "", ""),
        ("未払い（2027年5月に入金の予定）", "", ""),
        ("入金済かは確認中", "", ""),
        ("支払済（予定）", "", ""),
        ("支払済（2027-05-05 に振込予定）", "", ""),
        ("払込済み（1回目だけ。2回目は来年）", "", "partial"),
        ("支払済（1回目。2回目は 2027年5月の入金予定）", "", "partial"),
        ("支払済（1期目。2期目は 2027年5月）", "", "partial"),
        ("1期目支払済", "", "partial"),
        ("第一回支払済・第二回は2027年5月", "", "partial"),
        ("第1回 支払済", "", "partial"),
        ("初回分支払済", "", "partial"),
        ("半金入金済", "", "partial"),
        ("着手金支払済", "", "partial"),
        ("支払済（1/2回）", "", "partial"),
        ("一部支払済（売主の提示）", "", "partial"),
        ("支払済（一部。残りは確認中）", "", "partial"),
        ("支払済（10%のみ）", "", "partial"),
        ("支払済（10％分。90％は2027年5月）", "", "partial"),
        ("1割入金済み・残額は買主負担", "", "partial"),
        ("支払済（残額は来年度の予定）", "", "partial"),
        ("支払済（残額 900円〔税込・2026-04-04 請求〕は未払）", "", "partial"),
        ("支払済（残額 900円は 2027-05-05 期日）", "", "partial"),
        ("支払済（残りは2027年5月）", "", "partial"),
        ("支払済（残額の請求書待ち）", "", "partial"),
        ("支払済（残額あり）", "", "partial"),
        ("支払済（増額分は未払）", "", "partial"),
        ("支払済（1回目は全額。2回目は 2027年5月）", "", "partial"),
        ("1回目支払済・全額ではない", "", "partial"),
        ("支払済（未完済・1回目のみ）", "", "partial"),
        ("1回目 1,000円を 2026-03-03 に架空電力へ振込（振込の控えあり）。2回目は来年", "", "partial"),
        ("100円を 2026-03-03 に架空電力へ振込（振込の控えあり）。残額 900円は 2027-05-05 期日", "", "partial"),
        ("税込1,000円を支払済（2026-03-03）。総額に対する支払済みの割合は確認中", "", "partial"),
        ("分割払い（1回目 2026-03-03 払込済・2回目の期日 2027-05-05）", "", "partial"),
        ("90%支払済", "", "partial"),
        ("支払済（保証金は 2026-01-14、負担金は 2026-03-03 に払込）", "", "paid"),
        ("支払済（保証金・負担金とも 2026-03-03 に払込）", "", "paid"),
        ("支払済（保証金込み・2026-03-03）", "", "paid"),
        ("支払済（2026-03-03・保証金100円を差し引いた残額900円・連系は2027年9月）", "", "paid"),
        ("支払済（契約のご案内金額 1,000円）", "", "paid"),
        ("支払済（2026-03-03 予定どおり払込）", "", "paid"),
        ("支払済（残額 900円は期日の 2026-03-03 に払込）", "", "paid"),
        ("支払済（残額 900円を請求どおり払込）", "", "paid"),
        ("1回目支払済・2回目は未払（いずれも税込）", "", "partial"),
        ("分割払い契約済・1期分支払済（いずれも税込）", "", "partial"),
        ("1回目支払済（書類はすべて受領）", "", "partial"),
        ("1回目支払済（2回目から一括払いに変更を協議中）", "", "partial"),
        ("支払済（追加請求 1,000円は未払）", "", "partial"),
        ("払込済・差額の請求待ち", "", "partial"),
        ("請求済・未払（分割の契約で、1回目の期日 2026-03-03）", "", "billed"),
        ("未払込（請求済）", "", "billed"),
        ("概算（接続検討の回答）", "", "estimate"),
    ]
    DEPOSIT_CASES = [
        ("支払済", "", "paid"),
        ("100円〔税込〕を 2026-03-03 に架空電力へ振込（振込の控えあり）", "", "paid"),
        ("100円を 2027-05-05 に架空電力へ振込（振込の控えあり）", "", ""),
        ("負担金に充当（供給承諾 2026-04-04）", "", "paid"),
        ("充当予定", "", ""),
        ("請求 2026-03-03（控えは届いていない）", "", "billed"),
        ("未払", "", "unpaid"),
        ("不要（少額のため）", "", "none"),
        ("", "2026-03-03", "paid"),
    ]
    for kind, rows in ((_cost_kind, COST_CASES), (_deposit_kind, DEPOSIT_CASES)):
        for text, day, want in rows:
            if kind(text, day, t2) != want:
                bad += 1
                print(f"NG {kind.__name__} {text}|{day} → {kind(text, day, t2)!r}（期待 {want!r}）", file=sys.stderr)
    for text, day, want in COST_CASES:
        if (grid_cost_paid({"constructionCostStatus": text, "constructionCostDate": day}, t2) == "paid") != (want == "paid"):
            bad += 1
            print(f"NG 月数の控えの読みが段の読みと違う: {text}", file=sys.stderr)
    # 連系済みを決める材料の欄が、D1 の上書き欄から読む一覧に入っていること（抜けると黙って連系済みが減る）。公開の欄には入れない
    fields = ("completionDate", "marketJoinDate", "operationStartDate", "receivedDate", "studyAnswerDate", "supplyApplyDate", "gridStageSaid",
              "depositDate", "applicationAcceptedDate", "msNo", "approvalDate", "constructionCostDate", "depositStatus", "constructionCostStatus")
    for f in fields:
        if f not in OVERLAY_STR or f in PUBLIC_KEYS:
            bad += 1
            print(f"NG 上書き欄の一覧: {f}", file=sys.stderr)
    # 月数の控え: 除いた訳ごとの件数を足すと、月数が在る件数と合う・番号や自由記述は入らない
    srcs = [c({"id": "HV-%d" % i, "gridOperator": "東京電力", "leadMonthsFromPayment": 8, **x}) for i, x in enumerate(
        [{}, {}, {"constructionCostStatus": "払込済み"}, {"completionDate": "済"}, {"operationStartDate": "2031-01"}, {"leadMonthsFromPayment": None}])]
    recs = [to_public(p, t) for p in srcs]
    got = lead_summary(list(zip(srcs, recs)), t)
    if (got["withMonths"], got["none"], got["excluded"]) != (5, 1, {"paid": 1, "live": 1, "later": 1}) or "HV-" in json.dumps(got):
        bad += 1
        print(f"NG 月数の控え: {got}", file=sys.stderr)
    n = len(cases) + 2 + len(st_cases) + len(fields) + 2 * len(COST_CASES) + len(DEPOSIT_CASES)
    print(f"selftest: {n - bad}/{n} OK", file=sys.stderr)
    return 1 if bad else 0


def main():
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "projects.json"))
    ap.add_argument("--end", default=None,
                    help="projects-end.json のパス（既定は dealroom2 ディレクトリの data/ 配下）")
    ap.add_argument("--prev", default=None,
                    help="掲載日・更新日を持ち回る元（前回の projects.json）。既定は --out と同じファイル")
    args = ap.parse_args()
    today = _jst_today()

    if not DEFAULT_D2:
        print("[error] dealroom2 のディレクトリが見つからない。"
              "SCIX_DEALROOM2_DIR を指定して再実行する。", file=sys.stderr)
        return 2
    if args.end is None:
        args.end = os.path.join(DEFAULT_D2, "data", "projects-end.json")

    # 生成前の一覧（差分を出すため）
    out_path = os.path.abspath(args.out)
    before_ids = set()
    before_generated = None
    prev_by_id, prev_schema = {}, None
    prev_path = os.path.abspath(args.prev) if args.prev else out_path
    if os.path.exists(prev_path):
        try:
            with open(prev_path, encoding="utf-8") as f:
                prev = json.load(f)
            prev_by_id = {p.get("id"): p for p in prev.get("projects", [])}
            before_ids = set(prev_by_id)
            before_generated = prev.get("generatedAt")
            prev_schema = prev.get("schema", 1)
        except (OSError, json.JSONDecodeError):
            pass

    # DR2 は 2026-06-22 に D1（dealroom2_new_projects）へ一元化済み。旧 projects-end.json は DR2 側でも
    # import 停止・ロールバック用の残置なので、D1 を正にする。旧ファイルは D1 に無い id の保険にだけ使う
    # （2026-09-20 実測: 旧ファイルの案件は全て D1 にあり、旧ファイル側の古い日付が公開に出ている案件があった）。
    base = list(wrangler_json("SELECT * FROM dealroom2_new_projects"))
    base_ids = {p.get("id") for p in base}
    try:
        with open(args.end, encoding="utf-8") as f:
            end = json.load(f)
    except (OSError, json.JSONDecodeError):
        end = {}
    for r in end.get("projects", []):
        rid = r.get("id")
        if rid and rid not in base_ids:
            base.append(r)
            base_ids.add(rid)

    edit_rows = wrangler_json(
        "SELECT deal_id, field, value FROM deal_edits WHERE field IN ("
        + ",".join("'%s'" % f for f in (OVERLAY_STR + OVERLAY_NUM)) + ")"
    )
    overlays = {}
    for r in edit_rows:
        overlays.setdefault(r["deal_id"], {})[r["field"]] = r["value"]

    public = []
    raw_by_id = {}
    hidden = 0
    skipped_no_id = 0
    not_for_sale = {}
    for p in base:
        pid = p.get("id")
        if not pid:
            skipped_no_id += 1
            continue
        o = apply_overlay(p, overlays.get(pid))
        if str(o.get("dealroom2Visible") or "") == "off":
            hidden += 1
            continue
        # 販売中だけを公開する。売却済み・交渉中・準備中は落とす。
        sales = str(o.get("status") or "").strip()
        if sales not in PUBLIC_SALES_STATUS:
            not_for_sale[sales or "(空欄)"] = not_for_sale.get(sales or "(空欄)", 0) + 1
            continue
        public.append(to_public(o, today))
        raw_by_id.setdefault(pid, o)

    # 最終dedup（id重複を保険で排除・先勝ち。base内やD1側の想定外重複に備える・2026-07-20）
    seen_ids = set()
    deduped = []
    for rec in public:
        if rec["id"] in seen_ids:
            continue
        seen_ids.add(rec["id"])
        deduped.append(rec)
    public = deduped

    # no（=番号）降順で並べたいが公開には no を出さないため id 由来でソート
    def sort_key(rec):
        m = re.search(r"(\d+)", rec["id"] or "")
        return -(int(m.group(1)) if m else 0)
    public.sort(key=sort_key)

    # 掲載日（firstSeen）と更新日（updatedAt）を前回の一覧から持ち回る。
    #   新しく載った id  → 掲載日 = 今日
    #   中身が変わった id → 更新日 = 今日（掲載日・更新日そのものの違いは数えない）
    # schema 1 からの移行の回は全件の中身が変わって見えるので、更新日は付けず、掲載日を git の履歴から起こす。
    #   連系の見込みは今日の日付にも依存する（月が替わると年月が落ちる）。DR2 を誰も触っていないのに
    #   「更新」が一斉に付かないよう、前回の生成日の時点で作り直した中身が前回と同じなら、時間の経過だけとみなす。
    migrating = bool(prev_by_id) and prev_schema != SCHEMA
    git_seen = first_seen_from_git(os.path.dirname(prev_path)) if (migrating or not prev_by_id) else {}
    try:
        prev_day = datetime.date.fromisoformat(before_generated) if before_generated else None
    except ValueError:
        prev_day = None
    for rec in public:
        old = prev_by_id.get(rec["id"])
        if old is None:
            rec["firstSeen"] = git_seen.get(rec["id"]) if not prev_by_id else today.isoformat()
            continue
        rec["firstSeen"] = old.get("firstSeen") or git_seen.get(rec["id"])
        rec["updatedAt"] = old.get("updatedAt")
        if migrating or all(old.get(k) == rec.get(k) for k in CONTENT_KEYS):
            continue
        as_of_prev = to_public(raw_by_id[rec["id"]], prev_day) if prev_day else None
        if as_of_prev and all(old.get(k) == as_of_prev.get(k) for k in CONTENT_KEYS):
            continue   # 元データは同じ。日付が進んだだけ
        rec["updatedAt"] = today.isoformat()

    out = {
        "generatedAt": today.isoformat(),
        "schema": SCHEMA,
        "source": "dealroom2 (auto-export / public-safe subset)",
        "projectCount": len(public),
        "leadSummary": lead_summary([(raw_by_id[r["id"]], r) for r in public], today),
        "projects": public,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # サマリ（stderr）
    from collections import Counter
    print(f"[ok] wrote {out_path}", file=sys.stderr)
    print(f"  total visible: {len(public)}  (hidden/off: {hidden}, no-id skipped: {skipped_no_id})", file=sys.stderr)
    print(f"  除外（販売中以外）: {not_for_sale or 'なし'}", file=sys.stderr)
    print(f"  area: {dict(Counter(r['area'] for r in public))}", file=sys.stderr)
    print(f"  voltage: {dict(Counter(r['voltage'] for r in public))}", file=sys.stderr)
    print(f"  status: {dict(Counter(r['status'] for r in public))}", file=sys.stderr)
    print(f"  scheme: {dict(Counter(r['scheme'] for r in public))}", file=sys.stderr)
    def _cod_kind(r):
        if r["live"]:
            return "連系済み"
        if r["codYm"]:
            return "年月＋月数" if r["leadMonths"] else "年月"
        return ("月数のみ(%s)" % r["leadBasis"]) if r["leadMonths"] else "確認中"
    print(f"  連系の見込み: {dict(Counter(_cod_kind(r) for r in public))}", file=sys.stderr)

    after_ids = {r["id"] for r in public}
    if before_ids:
        added = sorted(after_ids - before_ids)
        removed = sorted(before_ids - after_ids)
        print(f"  差分（前回 {before_generated} / {len(before_ids)}件 → 今回 {len(after_ids)}件）:",
              file=sys.stderr)
        print(f"    追加 {len(added)}件: {', '.join(added) or 'なし'}", file=sys.stderr)
        print(f"    削除 {len(removed)}件: {', '.join(removed) or 'なし'}", file=sys.stderr)

    missing = [r["id"] for r in public if not r["pref"] or not r["area"]]
    if missing:
        print(f"  [warn] pref/area 欠落: {missing}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except D1Unavailable as e:
        # 部分的な一覧を書き出さない。commit させないため非ゼロで終わる。
        print(f"[error] D1 を読めなかったので projects.json を更新しない: {e}", file=sys.stderr)
        sys.exit(3)
