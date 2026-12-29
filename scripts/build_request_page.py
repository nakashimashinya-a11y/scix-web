#!/usr/bin/env python3
"""「探している条件を送る」: トップの選ぶ欄（日英中）と、送る頁 /request・/en/request・/zh-request を焼く。

- トップには選択肢だけを置く（お名前・メールアドレスなどの入力欄は置かない）。LinkedIn の Insight タグのある頁に入力のフォームを置かないため（O16-73）。
  選んだ条件は、選択肢の記号だけを住所の引数で送る頁へ渡す（/request?area=tokyo.kansai&volt=hv …。個人の情報は載せない）。
- 送る頁は、お問い合わせの頁と同じ受け口（/api/contact）・同じ迷惑よけ（_honey）・同じ同意の文を使う。頭と形（style・下の帯）はお問い合わせの頁から写す。
- 選択肢の記号（area・volt・sale・size・when・budget）は、届いた通の「条件の印」の行にそのまま入る。Mac の request_pick.py が読むので、記号は変えない（足すのはよい）。
使い方: python3 scripts/build_request_page.py [--check]
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.scix.co.jp"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from build_ga_tag import LI_RX, has_entry_form  # noqa: E402

LANGS = ("ja", "en", "zh")
PAGE = {"ja": "request.html", "en": "en/request.html", "zh": "zh-request.html"}
URL = {"ja": "/request", "en": "/en/request", "zh": "/zh-request"}
CONTACT = {"ja": "contact.html", "en": "en/contact.html", "zh": "zh-contact.html"}
TOP = {"ja": "index.html", "en": "en/index.html", "zh": "zh.html"}
HREFLANG = {"ja": "ja", "en": "en", "zh": "zh-CN"}

# (記号, 日, 英, 中)
AREA = [("hokkaido", "北海道", "Hokkaido", "北海道"), ("tohoku", "東北", "Tohoku", "东北"), ("tokyo", "東京", "Tokyo", "东京"), ("chubu", "中部", "Chubu", "中部"),
        ("hokuriku", "北陸", "Hokuriku", "北陆"), ("kansai", "関西", "Kansai", "关西"), ("chugoku", "中国", "Chugoku", "中国地区"), ("shikoku", "四国", "Shikoku", "四国"),
        ("kyushu", "九州", "Kyushu", "九州"), ("okinawa", "沖縄", "Okinawa", "冲绳")]
SELECTS = [
    ("volt", ("電圧", "Voltage", "电压"),
     [("hv", "高圧", "High voltage", "高压"), ("ehv", "特別高圧", "Extra-high voltage", "特别高压"), ("lv", "低圧", "Low voltage", "低压")]),
    ("sale", ("渡し方", "Sale type", "取得方式"),
     [("rights", "権利渡し（自分で建てる）", "Rights (you build)", "权利转让（自行建设）"), ("built", "完成渡し（できた蓄電所を買う）", "Completed build", "完工交付（购买建成的电站）")]),
    ("size", ("規模", "Size", "规模"),
     [("s", "2MW まで", "Up to 2 MW", "2MW 以内"), ("m", "2〜10MW", "2–10 MW", "2–10MW"), ("l", "10〜50MW", "10–50 MW", "10–50MW"), ("xl", "50MW 以上", "50 MW or more", "50MW 以上")]),
    ("when", ("運転開始の時期", "Start of operation", "投运时间"),
     [("now", "すぐ（運転中・完工済み）", "Now (operating or built)", "立即（运行中或已完工）"), ("2027", "2027年末まで", "By end of 2027", "2027年底前"),
      ("2028", "2028年末まで", "By end of 2028", "2028年底前"), ("later", "2029年以降でもよい", "2029 or later is fine", "2029年以后也可")]),
    ("budget", ("予算の目安（税抜）", "Budget (excl. tax)", "预算（不含税）"),
     [("100", "1億円まで", "≤ JPY 100M", "1亿日元以内"), ("300", "3億円まで", "≤ JPY 300M", "3亿日元以内"), ("600", "6億円まで", "≤ JPY 600M", "6亿日元以内"),
      ("1000", "10億円まで", "≤ JPY 1B", "10亿日元以内"), ("over", "10億円を超えてもよい", "> JPY 1B", "10亿日元以上")]),
]

T = {
    "ja": dict(
        h="探している条件を送る", lead="条件に合う案件を3件まで選び、メールでお返しします。登録は要りません。", area="エリア（いくつでも）", any="指定なし", go="次へ →",
        title="探している条件を送る｜サイエンスエックス — 系統用蓄電池", desc="買いたい系統用蓄電池のエリア・電圧・渡し方・規模・時期・予算の目安を選んで送ると、条件に合う売り案件を3件まで選び、原則1営業日以内にメールでお返しします。登録は要りません。",
        label="買いたい方", sub="条件に合う案件を3件まで選び、原則1営業日以内にメールでお返しします。登録は要りません。", cond="条件", you="お返しする先",
        email="メールアドレス", company="会社名", company_ph="株式会社○○（個人は「個人」）", note="ひとこと（任意）", note_ph="例: 太陽光の跡地に近い所を希望／2基まとめて買いたい", send="条件を送る →",
        priv='お預かりした情報は、ご連絡のためにのみ使用いたします。詳しくは<a href="/privacy" target="_top" style="color:inherit;text-decoration:underline">プライバシーポリシー</a>をご覧ください。',
        few="条件にぴったりの案件が3件に足りない時は、近い案件を、どこが違うかを添えてお返しします。",
        sell='案件を売りたい方は<a target="_top" href="/sourcing">無料の売却査定</a>へ。', home="ホーム"),
    "en": dict(
        h="Send us your criteria", lead="We pick up to three matching projects and reply by email. No registration needed.", area="Grid areas (any number)", any="Any", go="Next →",
        title="Send your criteria: Japan battery storage projects | ScienceX", desc="Choose area, voltage, size, timing and budget for a battery storage project in Japan. We email up to three matches, normally within one business day.",
        label="For buyers", sub="We pick up to three matching projects and reply by email, normally within one business day. No registration needed.", cond="Your criteria", you="Where we reply",
        email="Email", company="Company", company_ph="Example Ltd. (or “Individual”)", note="Anything else (optional)", note_ph="e.g. We would like to buy two sites together", send="Send criteria →",
        priv='Your information will only be used to respond to your inquiry. See our <a href="/en/privacy" target="_top" style="color:inherit;text-decoration:underline">Privacy Policy</a>.',
        few="If fewer than three projects match exactly, we send close ones and tell you what differs.",
        sell='Selling a project? <a target="_top" href="/en/contact?intent=seller">Request a free sale valuation</a>.', home="Home"),
    "zh": dict(
        h="发送您想找的条件", lead="我们最多挑选3个符合条件的项目，用邮件回复您。无需注册。", area="区域（可多选）", any="不限", go="下一步 →",
        title="发送您想找的条件 ｜ ScienceX — 日本电网侧储能项目", desc="选择您想在日本购买的电网侧储能项目的区域、电压、取得方式、规模、投运时间与预算，我们最多挑选3个符合条件的在售项目，原则上在1个工作日内用邮件回复。无需注册。",
        label="想买的一方", sub="我们最多挑选3个符合条件的项目，原则上在1个工作日内用邮件回复您。无需注册。", cond="条件", you="回复到哪里",
        email="邮箱", company="公司名称", company_ph="○○有限公司（个人请填“个人”）", note="补充说明（选填）", note_ph="例：希望一次购买两个项目", send="发送条件 →",
        priv='您提供的信息仅用于回复本次咨询。详见<a href="/zh-privacy" target="_top" style="color:inherit;text-decoration:underline">隐私政策</a>。',
        few="如果完全符合的项目不足3个，我们会发送相近的项目，并说明不同之处。",
        sell='想出售项目？请<a target="_top" href="/zh-contact?intent=seller">免费申请出售估价</a>。', home="首页"),
}
E = lambda s: html.escape(s, quote=True)  # noqa: E731


def cond_block(lang):
    """選ぶ欄（トップと送る頁で同じ形）。data-ja は、届く通に日本語で書くための名前。"""
    i = LANGS.index(lang)
    t = T[lang]
    chips = "".join(f'<button type="button" class="rq-chip" data-v="{a[0]}" data-ja="{a[1]}" aria-pressed="false">{E(a[1 + i])}</button>' for a in AREA)
    out = [f'<div class="rq-area" role="group" aria-label="{E(t["area"])}"><span class="rq-l">{E(t["area"])}</span><div class="rq-chips">{chips}</div></div>', '<div class="rq-sels">']
    for k, names, opts in SELECTS:
        o = "".join(f'<option value="{c[0]}" data-ja="{E(c[1])}">{E(c[1 + i])}</option>' for c in opts)
        out.append(f'<label class="rq-sel"><span class="rq-l">{E(names[i])}</span><select data-k="{k}" data-ja="{E(names[0])}"><option value="">{E(t["any"])}</option>{o}</select></label>')
    return "\n        ".join(out) + "\n        "


def top_block(lang):
    t = T[lang]
    return f"""<!--RQ:top（scripts/build_request_page.py が焼く・手で直さない）-->
    <div class="rq" id="request" data-rq="top">
      <h2 class="rq-h">{E(t["h"])}</h2>
      <p class="rq-p">{E(t["lead"])}</p>
        {cond_block(lang)}<a class="rq-go" target="_top" href="{URL[lang]}" data-cta="top-request" data-cta-target="request">{E(t["go"])}</a>
      </div>
    </div>
    <script defer src="/request.js"></script>
    <!--/RQ:top-->"""


def page(lang):
    t = T[lang]
    with open(os.path.join(ROOT, CONTACT[lang]), encoding="utf-8") as f:
        src = f.read()
    url, curl = SITE + URL[lang], SITE + "/" + CONTACT[lang][:-5]
    head = LI_RX.sub("", src[:src.index("<body>")])
    head = re.sub(r"<title>.*?</title>", lambda m: f"<title>{E(t['title'])}</title>", head, flags=re.S)
    head = re.sub(r'(<meta (?:name|property)="(?:og:|twitter:)?description" content=")[^"]*', lambda m: m.group(1) + E(t["desc"]), head)
    head = re.sub(r'(<meta (?:name|property)="(?:og|twitter):title" content=")[^"]*', lambda m: m.group(1) + E(t["title"]), head)
    head = re.sub(r'<meta name="keywords"[^>]*>\n?', "", head)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", head, flags=re.S)
    for x in LANGS:    # canonical・hreflang・og:url（お問い合わせ → この頁）
        head = head.replace(f'"{SITE}/{CONTACT[x][:-5]}"', f'"{SITE}{URL[x]}"')
    if curl in head or f'rel="canonical" href="{url}"' not in head:
        raise SystemExit(f"頭の住所を替えられない: {lang}")
    import json
    home = SITE + {"ja": "/", "en": "/en", "zh": "/zh"}[lang]
    ld = [{"@context": "https://schema.org", "@type": "ContactPage", "@id": url + "#webpage", "url": url, "name": t["h"], "description": t["desc"], "inLanguage": HREFLANG[lang],
           "isPartOf": {"@type": "WebSite", "url": SITE + "/", "name": "ScienceX"}, "publisher": {"@type": "Organization", "@id": SITE + "/#organization", "name": "ScienceX", "url": SITE + "/"}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": t["home"], "item": home}, {"@type": "ListItem", "position": 2, "name": t["h"], "item": url}]}]
    lds = "".join(f'<script type="application/ld+json">\n{json.dumps(x, ensure_ascii=False, indent=1)}\n</script>\n' for x in ld)
    head = head.replace('<link rel="stylesheet" href="/theme.css">', lds + '<link rel="stylesheet" href="/theme.css">', 1)
    if lds not in head:
        raise SystemExit(f"theme.css の行が見つからない: {lang}")
    m = re.search(r"<style>(?:(?!</style>).)*?\.scix-footer.*?</footer>", src[src.index("<body>"):], re.S)   # 下の帯（お問い合わせの頁と同じ物）
    if not m:
        raise SystemExit(f"下の帯が見つからない: {lang}")
    body = f"""<body>
<script src="/header.js"></script>
<!-- scripts/build_request_page.py が焼く（手で直さない） -->
<section class="contact-hero">
  <div class="container">
    <div class="hero-inner">
      <div class="hero-label">{E(t["label"])}</div>
      <h1 class="hero-title">{E(t["h"])}</h1>
      <p class="hero-subtitle">{E(t["sub"])}</p>
    </div>
  </div>
</section>
<section class="contact-main">
  <div class="container rq-page">
    <div class="form-card">
      <form id="requestForm" action="/api/contact" method="POST" data-rq="form" data-lang="{lang}">
        <h2>{E(t["cond"])}</h2>
        {cond_block(lang)}</div>
        <h2 class="rq-h2b">{E(t["you"])}</h2>
        <div class="form-row">
          <div class="form-group"><label for="rqEmail">{E(t["email"])}<span class="required">*</span></label><input type="email" id="rqEmail" name="email" autocomplete="email" placeholder="{"yamada@example.co.jp" if lang == "ja" else "you@example.com"}" required></div>
          <div class="form-group"><label for="rqCompany">{E(t["company"])}<span class="required">*</span></label><input type="text" id="rqCompany" name="company" autocomplete="organization" placeholder="{E(t["company_ph"])}" required></div>
        </div>
        <div class="form-group"><label for="rqNote">{E(t["note"])}</label><textarea id="rqNote" name="note" rows="3" maxlength="2000" placeholder="{E(t["note_ph"])}"></textarea></div>
        <input type="text" name="_honey" style="display:none" tabindex="-1" autocomplete="off">
        <p class="rq-err" id="rqErr" role="alert" hidden></p>
        <button type="submit" class="submit-btn">{E(t["send"])}</button>
        <p class="form-note">{t["priv"]}</p>
      </form>
      <div id="rqDone" role="status" tabindex="-1" hidden></div>
    </div>
    <p class="rq-foot">{E(t["few"])}<br>{t["sell"]}</p>
  </div>
</section>
<script src="/form-keep.js"></script>
<script src="/request.js"></script>

{m.group(0)}
</body>
</html>
"""
    out = head + body
    if not has_entry_form(out) or "snap.licdn.com" in out:
        raise SystemExit(f"送る頁に LinkedIn のタグが在る: {lang}")
    return out


TOP_RX = re.compile(r"<!--RQ:top.*?<!--/RQ:top-->", re.S)


def top(lang):
    with open(os.path.join(ROOT, TOP[lang]), encoding="utf-8") as f:
        s = f.read()
    if TOP_RX.search(s):
        s = TOP_RX.sub(lambda m: top_block(lang), s, count=1)
    else:     # 初めての1回: 「すべての案件を見る」のすぐ下（売りたい方の1行の前）
        a = '    <p class="hm-sell">'
        if s.count(a) != 1:
            raise SystemExit(f"置く所が見つからない: {TOP[lang]}")
        s = s.replace(a, "    " + top_block(lang) + "\n" + a)
    if has_entry_form(s):
        raise SystemExit(f"トップに入力のフォームが在る: {TOP[lang]}")
    return s


def main():
    check = "--check" in sys.argv
    bad = []
    for lang in LANGS:
        for name, text in ((PAGE[lang], page(lang)), (TOP[lang], top(lang))):
            p = os.path.join(ROOT, name)
            cur = open(p, encoding="utf-8").read() if os.path.exists(p) else None
            if cur != text:
                bad.append(name)
                if not check:
                    with open(p, "w", encoding="utf-8") as f:
                        f.write(text)
    print(("[check] 要更新 " if check else "[ok] 更新 ") + f"{len(bad)}: {' '.join(bad)}")
    return 1 if check and bad else 0


if __name__ == "__main__":
    sys.exit(main())
