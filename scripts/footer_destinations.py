#!/usr/bin/env python3
"""静的な下の帯（.scix-footer-nav）に、上の帯にあって静的な HTML に無かった行き先を足す。

上の帯は header.js が組むので、JS を動かさない読み手（検索の取得機・AI の読み取り・読み上げ）の HTML には、
市場ノート（見通し・月号）・蓄電所マーケットの売りたい・出す・ログイン・登録・関連の会社・団体の行き先が無かった。
下の帯は静的なので、そこへ足す。JS が動く人の見た目は変わらない: header.js の下の帯は、静的な帯の中身を
「前の下の帯のリンク」として読み、1段目と列にもう出す行き先は重ねない（O16-70）ので、ここで足す行き先は全部
header.js の列・1段目に前からある物だけにしてある（足した結果は header.js の帯の中身が変わらない）。
代表者の行は代表の頁（/nakashima）へ結ぶ（header.js の下の帯と同じ・2026-12-26）。
上の帯の札の数・並び・行き先は変えない（O16-26）。言葉の切り替えは head の hreflang にある。

  python3 scripts/footer_destinations.py          # 全頁（と、下の帯の部品・生成器の下の帯）に足す。何度回しても同じ
  python3 scripts/footer_destinations.py --check  # 書き換えずに、足りない頁を数える（足りなければ 1）
  --except=<部分文字列>                            # その名前を含む頁は触らない（別の枝で直している頁を避ける時。何度でも付けられる）
"""
import glob
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MKT = "https://dealroom.scix.co.jp"
BEGIN = "<!-- scix-ft-dest:begin -->"
END = "<!-- scix-ft-dest:end -->"
STYLE = "color:rgba(255,255,255,0.7);text-decoration:none;border-bottom:1px solid rgba(196,154,60,0.4);"

# 言葉ごとの行き先（上の帯と同じ行き先・言葉は header.js の下の帯の列と同じ）
DEST = {
    "ja": [
        (MKT + "/needs", "蓄電所マーケットで売りたい方"),
        (MKT + "/sell-start", "蓄電所を出す（無料）"),
        ("/research/flash", "市場ノート 見通し（毎日更新）"),
        ("/research", "市場ノート 月号（毎月1日）"),
        (MKT + "/benchmark", "管区ごとの蓄電所の稼ぎ（最高値・平均）"),
        (MKT + "/partners", "蓄電池関連の会社・団体"),
        (MKT + "/login", "ログイン"),
        (MKT + "/register", "無料で登録"),
    ],
    "en": [
        (MKT + "/en/needs", "Sell on Chikudensho Market"),
        ("/en/research/flash", "Market Notes: Daily Outlook"),
        ("/en/research", "Market Notes: Monthly Issue (on the 1st)"),
        (MKT + "/en/benchmark", "BESS Revenue by Area (best and typical)"),
        (MKT + "/en/partners", "Battery storage companies"),
        (MKT + "/en/login", "Log in"),
        (MKT + "/en/register", "Sign up free"),
    ],
    "zh": [
        (MKT + "/en", "蓄电所市场（英文页面）"),
        (MKT + "/en/needs", "出售项目（英文页面）"),
        ("/en/research/flash", "市场研究（英文页面）"),
        (MKT + "/en/benchmark", "各地区储能电站收益（最高与平均）（英文页面）"),
        (MKT + "/en/partners", "储能相关企业与机构（英文页面）"),
        (MKT + "/en/login", "登录（英文页面）"),
        (MKT + "/en/register", "免费注册（英文页面）"),
    ],
}
NAV = re.compile(r'(<div class="scix-footer-nav"[^>]*>)(.*?)(</div>)', re.S)
PRIV = {"/privacy": "ja", "/en/privacy": "en", "/zh-privacy": "zh"}


def lang_of(nav_html):
    for h in re.findall(r'href="([^"]+)"', nav_html):
        h = h.replace("https://www.scix.co.jp", "").split("#")[0].rstrip("/")
        if h in PRIV:
            return PRIV[h]
    return None


def add(s):
    """下の帯の部品 s に足した結果を返す（足す物が無い・形が違えば s のまま）。戻り値は (結果, 言葉 or None)。"""
    m = NAV.search(s)
    if not m:
        return s, None
    body = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?\s*", "", m.group(2), flags=re.S)
    lang = lang_of(body)
    if not lang:
        return s, None
    have = set(h.replace("https://www.scix.co.jp", "").split("#")[0].rstrip("/") or "/" for h in re.findall(r'href="([^"]+)"', body))
    seller_page = 'id="sellForm"' in s or "<html lang=\"ja\" data-quiet>" in s   # 契約書のひな形の類の頁（build_templates.py の quiet）も、市場の行き先を足さない
    items = [(h, t) for h, t in DEST[lang] if not (seller_page and h.startswith(MKT)) and (h.replace("https://www.scix.co.jp", "").rstrip("/") or "/") not in have]
    if not items:
        return s[:m.start(2)] + body + s[m.end(2):], lang
    ind = re.search(r"\n([ \t]*)<a ", body)
    ind = ind.group(1) if ind else "        "
    blk = ind + BEGIN + "\n" + "".join('%s<a href="%s" style="%s">%s</a>\n' % (ind, h, STYLE, t) for h, t in items) + ind + END + "\n"
    # プライバシーポリシーの前に入れる（無ければ末尾）
    pm = re.search(r'\n[ \t]*<a href="[^"]*privacy"', body)
    if pm:
        body = body[:pm.start() + 1] + blk + body[pm.start() + 1:]
    else:
        body = body.rstrip() + "\n" + blk + ind[:-2] if len(ind) >= 2 else body + blk
    return s[:m.start(2)] + body + s[m.end(2):], lang


REP = re.compile(r'(<div class="representative">)((?:(?!<a\b|</div>).)+)(</div>)', re.S)
PERSON = {"ja": "/nakashima", "en": "/en/nakashima", "zh": "/zh-nakashima"}


def person(s, lang):
    """下の帯の代表者の行を、代表の頁（scripts/build_person.py）へ結ぶ。header.js の下の帯も同じ行を同じ頁へ結ぶので、見た目は変わらない（2026-12-26）。"""
    if lang not in PERSON:
        return s
    return REP.sub(lambda m: '%s<a href="%s">%s</a>%s' % (m.group(1), PERSON[lang], m.group(2).strip(), m.group(3)), s)


def targets(skip=()):
    out = []
    for f in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
        rel = os.path.relpath(f, ROOT)
        if rel.startswith(("node_modules", ".claude", "docs", "embed", "en/embed", ".git")) or rel == "404.html":
            continue
        if any(k in rel for k in skip):
            continue
        out.append(f)
    out += glob.glob(os.path.join(ROOT, "scripts", "data", "guides", "_parts", "footer.*.part"))
    out.append(os.path.join(ROOT, "scripts", "build_market_data.py"))
    return sorted(out)


def main():
    check = "--check" in sys.argv
    skip = tuple(a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--except="))
    changed = 0
    for f in targets(skip):
        s = open(f, encoding="utf-8").read()
        if f.endswith(".py"):
            # 生成器の下の帯（FOOTER・EN_FOOTER・ZH_FOOTER の三つの文字列）。文字列ごとに足す
            out = re.sub(r'(?s)(<footer class="scix-footer">.*?</footer>)', lambda m: person(*add(m.group(1))), s)
        else:
            out = person(*add(s))
        if out != s:
            changed += 1
            if check:
                print("ずれ:", os.path.relpath(f, ROOT))
            else:
                open(f, "w", encoding="utf-8").write(out)
    print(("足りない: " if check else "書き換えた: ") + str(changed))
    return 1 if (check and changed) else 0


if __name__ == "__main__":
    sys.exit(main())
