#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""代表 中島 晋也の頁（/nakashima・/en/nakashima・/zh-nakashima）を作る。

「中島晋也」で調べた人・記者・セミナーの主催者・編集者が、この人は何を話せる人かを1頁で分かるようにする（2026-12-19）。
中身の順: ①顔と名前・1文の紹介 ②話せること5つ（それぞれ読める頁1つへ） ③自分で作って出し続けている数字（市場ノート・月号・管区ごとの売上の地図）
④媒体で紹介された記事 ⑤経歴 ⑥取材・寄稿・講演の頼み方。

手で写しを増やさない（同じ元から出す）:
  - ④は報道資料室と同じ scripts/data/newsroom/media.json（build_newsroom.py の media_entries）。
  - ⑤の年表と研究業績は、その言葉の会社案内（/company・/en/company・/zh-company）の「代表略歴」の段から、作るたびに読む（会社案内と食い違わない）。
  - ⑥の窓口は報道資料室（build_newsroom.py の L の ct_line・ct_form）と同じ。中国語は報道資料室が無いので、中国語のお問い合わせと英語の報道資料室へ。
  - 構造化データの Person は、会社案内の Organization.founder（@id https://www.scix.co.jp/company#shinya-nakashima）をそのまま使い、
    この頁で knowsAbout に話せることを足し、url と image を付ける（コラムの author も同じ @id を指している＝scripts/fix_column_author.py）。
書かない物: 第一人者・No.1 などの言い切り、成約件数・取扱高・取引先名・免許・先行買取、個別の案件の価格・売主の名前、予想・収益の保証（O16-7・O16-19）。

    python3 scripts/build_person.py           # 3つの頁と sitemap の3行を書く
    python3 scripts/build_person.py --check   # 書かずに、ずれ・リンク切れ・書かない語・会社案内との食い違いを見る（あれば 1）
"""
from __future__ import annotations  # launchd の python3 は 3.9

import argparse
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_newsroom as NR  # noqa: E402  媒体の記事・窓口・頁の部品（報道資料室と同じ元）
import build_ga_tag as ga_tag  # noqa: E402

BASE = NR.BASE
PID = "https://www.scix.co.jp/company#shinya-nakashima"   # 会社案内の Person の @id（コラムの author もこれ）
PATHS = {"ja": "/nakashima", "en": "/en/nakashima", "zh": "/zh-nakashima"}
FILES = {"ja": "nakashima.html", "en": "en/nakashima.html", "zh": "zh-nakashima.html"}
COMPANY = {"ja": "company.html", "en": "en/company.html", "zh": "zh-company.html"}
PHOTO = "/img/nakashima.png"
LINKEDIN = "https://www.linkedin.com/in/dr-shinya-nakashima"
MODIFIED = "2026-12-19"   # 頁の文を直したらこの日を替える（sitemap の lastmod と dateModified）
PUBLISHED = "2026-12-19"
# 頁に書かない語（言い切り・実績・取引の数字）。媒体の記事の題は媒体の字のままなので見ない
NG = re.compile(r"第一人者|No\.?\s?1|日本一|業界初|唯一|成約|取扱高|取扱件数|先行買取|手数料|利回り|宅建|免許|管理センター|"
                r"leading expert|number one|largest in Japan|track record|commission|首屈一指|第一人|佣金|收益率", re.I)

T = {
    "ja": dict(
        html_lang="ja", og_locale="ja_JP", home=("ホーム", "/"),
        title="中島 晋也（工学博士）｜需給調整市場と蓄電所の売買｜サイエンスエックス",
        desc=("サイエンスエックス株式会社 代表取締役・工学博士、中島 晋也のページ。需給調整市場の値段と蓄電所の売り買いを、"
              "公開されている数字で読み解いています。話せること、作っている数字、媒体の記事、経歴、取材・講演の頼み方。"),
        label="代表取締役・工学博士", name="中島 晋也", yomi="なかしま しんや ／ Shinya Nakashima",
        lead="需給調整市場の値段と、蓄電所の売り買いを、公開されている数字で読み解く工学博士です。",
        org="サイエンスエックス株式会社 代表取締役", li="LinkedIn ↗",
        tk_h="話せること", tk_lead="取材・講演・寄稿で話せることです。どれも、くわしく読めるページがあります。",
        talks=[
            ("需給調整市場の値段は、なぜ動くのか",
             "電気は、使う量と作る量がいつも同じでないと止まります。ずれをすぐ直せるように、送配電会社が発電所や蓄電池の「待機」を買う場が、需給調整市場です。その値段が上がり下がりする理由を、公表データで説明します。",
             "/column-balancing-stats"),
            ("地域で、蓄電所の売上はどれだけ違うのか",
             "同じ大きさの蓄電所でも、北海道から九州までのどの地域に置くかで、売上が変わります。公表データをもとに当社が計算した、地域ごとの売上で話します。",
             "/column-bess-earnings"),
            ("蓄電所の値段の見方",
             "蓄電所は、建てる前の権利の段階でも、できあがってからでも売り買いされます。値段が何で決まるのかを、段階ごとに説明します。",
             "/column-project-price"),
            ("蓄電所を買う前に、見ておく所",
             "買う前に、書類と機械で確かめておく所です。測る・制御する技術の仕事を30年してきた目で話します。",
             "/column-buyer-check"),
            ("蓄電所を、どこに建てるか",
             "音・災害・土地の決まり・保守・保険など、建てる場所で変わる危うさの見方です。",
             "/guide-siting-risk"),
        ],
        tk_read="読む →",
        nb_h="自分で作って、出し続けている数字",
        nb_lead="国や取引所が公表しているデータを、当社で集めて計算し、だれでも読めるページにしています。",
        numbers=[
            ("市場ノート 見通し（毎日更新）",
             "需給調整市場と卸電力市場（電気そのものを売り買いする市場）の公表データから、あすと1週間の見通しを毎日出しています。",
             "/research/flash"),
            ("市場ノート 月号（毎月1日）",
             "前の月の公表データを取り直して、毎月1日に1冊にまとめています。",
             "/research"),
            ("管区ごとの売上の地図",
             "2MW の蓄電所1基の売上を、公表データから当社が計算し、地域ごとに1日・1か月の額を地図で見られます。",
             "/research/flash#c56map"),
        ],
        nb_open="開く →",
        md_h="媒体で紹介された記事",
        md_lead="当社が公開した数字をもとに、媒体が書いた記事です。題を押すと、媒体のページが開きます。",
        md_more=("報道資料室で、元になった発表も見る →", "/newsroom#media"),
        cr_h="経歴", cr_lead="会社案内の「代表略歴」と同じ中身です。",
        cr_works="主な研究業績", cr_more=("会社案内で、略歴の全文を読む →", "/company#profile"),
        ak_h="取材・寄稿・講演の頼み方",
        ak_lead="系統用蓄電池の制度・市場・売り買いについての取材、媒体への寄稿、講演のご相談は、報道資料室の窓口で受けています。",
        ak_photo=("写真（PNG）は、このページの写真をお使いいただけます。", PHOTO),
        ak_newsroom=("報道資料室の窓口を見る →", "/newsroom#contact"),
        updated="最終更新",
        works_tag="",
    ),
    "en": dict(
        html_lang="en", og_locale="en_US", home=("Home", "/en"),
        title="Shinya Nakashima, Ph.D. | Japan Balancing Market, BESS | ScienceX",
        desc=("Shinya Nakashima, Ph.D. (Eng.), head of Science X Inc., reads Japan's balancing market prices and battery storage deals "
              "through published data."),
        label="Representative Director, Ph.D. (Eng.)", name="Shinya Nakashima", yomi="中島 晋也（なかしま しんや）",
        lead="An engineer with a Ph.D. who reads Japan's balancing market prices and battery storage deals through published numbers.",
        org="Representative Director, Science X Inc.", li="LinkedIn ↗",
        tk_h="Topics he can speak on", tk_lead="Topics for interviews, talks and articles. Each one has a page you can read in full.",
        talks=[
            ("Why Japan's balancing market prices move",
             "The power grid stops unless supply and demand stay matched. In the balancing market, the grid operators buy “standby” from power plants and batteries so that any gap can be closed at once. He explains, from published data, why its prices rise and fall.",
             "/en/column-balancing-stats"),
            ("How much a battery plant earns in each area",
             "A battery plant of the same size earns different amounts depending on which area of Japan, from Hokkaido to Kyushu, it sits in. He talks from the revenue by area that we calculated from published data.",
             "/en/column-bess-earnings"),
            ("How to read the price of a battery plant",
             "Battery plants change hands both as development rights before construction and as finished plants. He explains what sets the price at each stage.",
             "/en/column-project-price"),
            ("What to check before you buy",
             "The documents and equipment to check before buying a plant, seen through 30 years of work in measurement and control.",
             "/en/column-buyer-check"),
            ("Where to build",
             "How to read the risks that change with the site: noise, natural hazards, land-use rules, maintenance and insurance.",
             "/en/guide-siting-risk"),
        ],
        tk_read="Read →",
        nb_h="Numbers he builds and keeps publishing",
        nb_lead="We collect the data that the government and the exchanges publish, run the calculations, and put the results on pages anyone can read.",
        numbers=[
            ("Market Notes: Daily Outlook",
             "A daily outlook for tomorrow and the coming week, built from published data on the balancing market and the wholesale power market (where electricity itself is traded).",
             "/en/research/flash"),
            ("Market Notes: Monthly Issue (on the 1st)",
             "Each month's published data, collected again and put together in one issue on the 1st of the next month.",
             "/en/research"),
            ("Revenue map by area",
             "A map of the revenue we calculate for one 2MW battery plant from published data, per day and per month, in each area.",
             "/en/research/flash#c56map"),
        ],
        nb_open="Open →",
        md_h="In the media",
        md_lead="Articles that media outlets wrote from the numbers we published. Each title opens the article on the outlet's site (the articles are in Japanese).",
        md_more=("See the releases behind them in our newsroom →", "/en/newsroom#media"),
        cr_h="Career", cr_lead="The same facts as the founder profile on our company page.",
        cr_works="Selected research output", cr_more=("Read the full profile on the company page →", "/en/company#profile"),
        ak_h="Interviews, articles and talks",
        ak_lead="Requests for interviews on the rules, markets and transactions of grid-scale battery storage, for contributed articles, and for talks go to our media contact.",
        ak_photo=("You may use the photo on this page (PNG).", PHOTO),
        ak_newsroom=("See the media contact in our newsroom →", "/en/newsroom#contact"),
        updated="Last updated",
        works_tag="",
    ),
    "zh": dict(
        html_lang="zh-CN", og_locale="zh_CN", home=("首页", "/zh"),
        title="中岛晋也（工学博士）｜日本辅助服务市场与储能买卖｜ScienceX",
        desc=("Science X Inc. 代表董事、工学博士中岛晋也的介绍页。他用公开的数字解读日本辅助服务市场的价格与储能电站的买卖。"
              "可讲的主题、持续发布的数据、媒体报道、经历，以及采访与演讲的联系方式。"),
        label="代表董事・工学博士", name="中岛晋也", yomi="中島 晋也（なかしま しんや）／ Shinya Nakashima",
        lead="用公开的数字解读日本辅助服务市场价格与储能电站买卖的工学博士。",
        org="Science X Inc. 代表董事", li="LinkedIn ↗",
        tk_h="可讲的主题", tk_lead="可用于采访、演讲与投稿的主题。每个主题都有可以详细阅读的页面。",
        talks=[
            ("日本辅助服务市场的价格为何会变动",
             "电力的用量与发电量必须时刻一致，否则就会停电。为了能立即修正偏差，输配电公司向发电厂和储能购买“待机”，这个场所就是辅助服务市场。他用公开数据说明其价格涨跌的原因。",
             "/zh-column-balancing-stats"),
            ("各地区储能电站的营收差多少",
             "同样规模的储能电站，放在北海道到九州的哪个地区，营收就不同。他用本公司根据公开数据计算的各地区营收来讲。",
             "/zh-column-bess-earnings"),
            ("如何看储能电站的价格",
             "储能电站在建设前的权利阶段和建成之后都会被买卖。他按阶段说明价格由什么决定。",
             "/zh-column-project-price"),
            ("购买储能电站前要看的地方",
             "购买前要在文件和设备上确认的地方。他以从事计量与控制工作30年的眼光来讲。",
             "/zh-column-buyer-check"),
            ("储能电站建在哪里",
             "噪声、灾害、土地规则、运维、保险等，随建设地点而变的风险怎么看。",
             "/zh-guide-siting-risk"),
        ],
        tk_read="阅读 →",
        nb_h="自己计算、持续发布的数据",
        nb_lead="本公司收集政府与交易所公布的数据并加以计算，做成任何人都能阅读的页面（以下页面为英文）。",
        numbers=[
            ("市场笔记：每日展望（英文）",
             "根据辅助服务市场与批发电力市场（买卖电力本身的市场）的公开数据，每天发布明天和未来一周的展望。",
             "/en/research/flash"),
            ("市场笔记：月刊（每月1日，英文）",
             "重新收集上个月的公开数据，于每月1日汇编成一期。",
             "/en/research"),
            ("各地区营收地图（英文）",
             "本公司根据公开数据计算一座 2MW 储能电站的营收，用地图查看各地区每天、每月的金额。",
             "/en/research/flash#c56map"),
        ],
        nb_open="打开 →",
        md_h="媒体报道",
        md_lead="媒体根据本公司公开的数字撰写的报道（日文）。点击标题即打开媒体的页面。",
        md_more=("在新闻资料室查看报道所依据的发布（英文）→", "/en/newsroom#media"),
        cr_h="经历", cr_lead="与公司介绍中的“代表简历”内容相同。",
        cr_works="主要研究成果", cr_more=("在公司介绍中阅读完整简历 →", "/zh-company#profile"),
        ak_h="采访、投稿与演讲的洽谈",
        ak_lead="关于日本电网侧储能的制度、市场与买卖的采访、投稿与演讲洽谈，请通过下面的窗口联系。",
        ak_photo=("可以使用本页的照片（PNG）。", PHOTO),
        ak_newsroom=("查看新闻资料室的采访窗口（英文）→", "/en/newsroom#contact"),
        updated="最后更新",
        works_tag="",
    ),
}
# 取材の窓口（報道資料室と同じ字）。中国語は報道資料室が無いので英語の字と中国語のお問い合わせ
CONTACT = {
    "ja": (NR.L["ja"]["ct_line"], NR.L["ja"]["ct_form"]),
    "en": (NR.L["en"]["ct_line"], NR.L["en"]["ct_form"]),
    "zh": (NR.L["en"]["ct_line"], ("通过联系表单发送 →", "/zh-contact")),
}
MED_LANG = {"ja": {"ja": "", "en": "英語の記事"}, "en": {"ja": "Japanese", "en": ""}, "zh": {"ja": "日文", "en": "英文"}}
READ_ART = {"ja": "記事を読む ↗", "en": "Read the article ↗", "zh": "阅读报道 ↗"}

CSS = """
.np-hero .np-top{display:flex;gap:20px;align-items:center;margin-bottom:10px}
.np-hero .np-photo{flex:0 0 auto;width:96px;height:96px;border-radius:50%;object-fit:cover;object-position:50% 0;background:#fff;box-shadow:0 6px 18px rgba(31,42,72,.16);border:3px solid #fff}
.np-hero h1{margin:4px 0 2px!important;font-size:clamp(1.7rem,3.6vw,2.5rem)!important}
.np-hero .np-yomi{font-size:.9rem;margin:0}
.np-hero .np-lead{font-size:1rem;line-height:1.8;max-width:880px;margin:0}
.np-hero .np-org{font-size:.86rem;margin:2px 0 0}
.np-hero .np-org a{margin-left:10px}
.np-cards{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;max-width:1040px}
.np-cards li{background:#fff;border:1px solid var(--border);border-radius:14px;padding:16px 18px;box-shadow:0 4px 14px rgba(31,42,72,.06);display:flex;flex-direction:column}
.np-cards .np-n{font-family:'Inter Tight',sans-serif;font-weight:800;color:#7C3AED;font-size:.86rem}
.np-cards h3{font-size:1.02rem;font-weight:800;color:var(--navy);margin:2px 0 6px;line-height:1.55}
.np-cards p{font-size:.88rem;color:var(--text-2);line-height:1.8;margin:0 0 10px;flex:1}
.np-cards a{align-self:flex-start;color:var(--navy);font-weight:700;font-size:.9rem;text-decoration:none;border-bottom:2px solid #F59E0B}
.np-cards.np-num li{border-top:5px solid #2563EB}
.np-works{padding-left:1.3em;margin:6px 0 0;max-width:860px;font-size:.9rem;line-height:1.9}
.np-works li{margin:4px 0}.np-works a{color:var(--navy);text-decoration:none;border-bottom:1px solid var(--gold);margin-left:6px}
@media(max-width:1099px){.hero.np-hero::before{display:none!important}}
@media(max-width:640px){.np-hero .np-top{gap:14px;margin-bottom:6px;align-items:flex-start}.np-hero .np-photo{width:68px;height:68px}.np-hero .section-label{display:none!important}.np-hero h1{font-size:1.5rem!important;margin:0!important}.np-hero .np-yomi{font-size:.78rem;line-height:1.5}.np-hero .np-lead{font-size:.9rem;line-height:1.65}.np-hero .np-org{font-size:.76rem;line-height:1.5}.np-cards{grid-template-columns:1fr}}
"""


# ---------------------------------------------------------------- 会社案内から読む（同じ元）

def company_profile(lg: str) -> tuple[list, str]:
    """その言葉の会社案内の「代表略歴」の段から、年表（[(年, 文)]）と研究業績の <ul> の中身を読む。"""
    s = open(os.path.join(ROOT, COMPANY[lg]), encoding="utf-8").read()
    i = s.find('id="profile"')
    if i < 0:
        raise SystemExit(f"{COMPANY[lg]} に id=\"profile\" の段が無い")
    seg = s[i:]
    dl = re.search(r"<dl[^>]*>(.*?)</dl>", seg, re.S)
    rows = [(re.sub(r"<[^>]+>", "", a).strip(), re.sub(r"<[^>]+>", "", b).strip())
            for a, b in re.findall(r"<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", dl.group(1), re.S)] if dl else []
    ul = re.search(r"<ul[^>]*>((?:(?!</ul>).)*?jstage(?:(?!</ul>).)*)</ul>", seg, re.S)
    works = ul.group(1).strip() if ul else ""
    if not rows or not works:
        raise SystemExit(f"{COMPANY[lg]} の代表略歴から年表か研究業績を読めない")
    return rows, works


def company_person() -> dict:
    """会社案内（日本語）の Organization.founder（Person の本体）。"""
    s = open(os.path.join(ROOT, COMPANY["ja"]), encoding="utf-8").read()
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            o = json.loads(m.group(1))
        except ValueError:
            continue
        f = o.get("founder") if isinstance(o, dict) else None
        if isinstance(f, dict) and f.get("@id") == PID:
            return f
    raise SystemExit("company.html に founder（@id %s）が無い" % PID)


# ---------------------------------------------------------------- 頁

def person_ld(lg: str) -> dict:
    p = dict(company_person())
    c = T[lg]
    extra = {"ja": ["需給調整市場", "系統用蓄電池の売買", "蓄電所の立地"],
             "en": ["Japan's balancing market", "Buying and selling battery storage plants", "Battery storage siting"],
             "zh": ["日本辅助服务市场", "储能电站买卖", "储能电站选址"]}[lg]
    p["knowsAbout"] = list(p.get("knowsAbout", [])) + [x for x in extra if x not in p.get("knowsAbout", [])]
    p["url"] = BASE + PATHS[lg]
    p["image"] = BASE + PHOTO
    p["worksFor"] = {"@id": NR.ORG_ID}
    p["description"] = c["lead"]
    if LINKEDIN not in p.get("sameAs", []):
        p["sameAs"] = [LINKEDIN] + list(p.get("sameAs", []))
    return p


def media_html(lg: str) -> str:
    e = lambda s: html.escape(s, quote=True)  # noqa: E731
    rows = NR.media_entries(NR.load_media())
    lis = []
    for x in rows:
        xl = "en" if x.get("lang") == "en" else "ja"
        tag = MED_LANG[lg][xl]
        tg = f'<span class="nr-lang">{e(tag)}</span>' if tag else ""
        d = NR.disp_date(x["date"], "ja" if lg in ("ja", "zh") else "en")
        lis.append(f'  <li><div class="nr-meta"><time datetime="{x["date"]}">{e(d)}</time><span class="nr-kind">{e(x["outlet"])}</span>{tg}</div>\n'
                   f'    <a class="nr-t" href="{e(x["url"])}" rel="noopener" lang="{xl}">{e(x["title"])}</a>\n'
                   f'    <p class="nr-links"><a href="{e(x["url"])}" rel="noopener">{e(READ_ART[lg])}</a></p></li>')
    return "\n".join(lis)


def render(lg: str) -> str:
    c = T[lg]
    e = lambda s: html.escape(s, quote=True)  # noqa: E731
    url = BASE + PATHS[lg]
    rows, works = company_profile(lg)
    person = person_ld(lg)
    ld_page = {"@context": "https://schema.org", "@type": "ProfilePage", "@id": url + "#webpage", "url": url,
               "name": c["title"], "description": c["desc"], "inLanguage": c["html_lang"],
               "datePublished": PUBLISHED + "T00:00:00+09:00", "dateModified": MODIFIED + "T00:00:00+09:00",   # ProfilePage は日だけだと「日時の値が無効」になる
               "isPartOf": {"@type": "WebSite", "@id": NR.SITE_ID, "url": BASE + "/", "name": "ScienceX"},
               "breadcrumb": {"@id": url + "#breadcrumb"},
               "mainEntity": person}
    ld_bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": c["home"][0], "item": BASE + c["home"][1]},
        {"@type": "ListItem", "position": 2, "name": c["name"], "item": url}]}
    talks = "\n".join(f'<li><span class="np-n">{n:02d}</span><h3>{e(h)}</h3><p>{e(p)}</p><a href="{u}">{e(c["tk_read"])}</a></li>'
                      for n, (h, p, u) in enumerate(c["talks"], 1))
    nums = "\n".join(f'<li><h3>{e(h)}</h3><p>{e(p)}</p><a href="{u}">{e(c["nb_open"])}</a></li>' for h, p, u in c["numbers"])
    career = "\n".join(f'<tr><th scope="row">{e(y)}</th><td>{e(t)}</td></tr>' for y, t in rows)
    works_li = re.sub(r'\s*target="_blank"', "", works)
    line, form = CONTACT[lg]
    footer = open(os.path.join(NR.PARTS, f"footer.{lg}.part"), encoding="utf-8").read().rstrip("\n")
    alts = "\n".join(f'<link rel="alternate" hreflang="{h}" href="{BASE}{PATHS[k]}">'
                     for h, k in (("ja", "ja"), ("en", "en"), ("zh-CN", "zh"), ("x-default", "en")))
    # 中国語の頁は簡体字の書体を先頭に（Noto Sans JP が先だと、JP に無い簡体字だけ別の細い書体に落ちて太さがまだらになる）
    font, css, fam = NR.FONT, NR.CSS + CSS, "'Noto Sans JP',sans-serif"
    if lg == "zh":
        zfam = "'Noto Sans SC'," + fam
        font = font.replace("&display=swap", "&family=Noto+Sans+SC:wght@400;500;700;900&display=swap")
        css, fam = css.replace(fam, zfam), zfam
    crumb = (f'<nav data-scix-breadcrumb aria-label="breadcrumb" style="max-width:1100px;margin:0 auto;padding:14px 24px 0;'
             f"font-family:{fam};font-size:12.5px;line-height:1.6;color:#8C8C8C\">"
             f'<a href="{c["home"][1]}" style="color:#555555;text-decoration:none">{e(c["home"][0])}</a>'
             f'<span style="color:#C49A3C;margin:0 7px">›</span><span style="color:#8C8C8C">{e(c["name"])}</span></nav>')
    return f"""<!DOCTYPE html>
<html lang="{c['html_lang']}">
<head>
<link rel="icon" type="image/svg+xml" href="/img/favicon.svg">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
{ga_tag.TAGS}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<!-- scripts/build_person.py が作る頁（手で直さない。経歴は会社案内、媒体の記事は scripts/data/newsroom/media.json から） -->
<title>{e(c['title'])}</title>
<meta name="description" content="{e(c['desc'])}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
{alts}
<meta property="og:type" content="profile">
<meta property="og:title" content="{e(c['title'])}">
<meta property="og:description" content="{e(c['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="{c['og_locale']}">
<meta property="og:site_name" content="ScienceX">
<meta property="og:image" content="{BASE}{PHOTO}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{e(c['title'])}">
<meta name="twitter:description" content="{e(c['desc'])}">
<meta name="twitter:image" content="{BASE}{PHOTO}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="style" href="{font}" onload="this.onload=null;this.rel='stylesheet'">
<noscript><link rel="stylesheet" href="{font}"></noscript>
<style>
{css}</style>
{NR.jsonld(ld_page)}
{NR.jsonld(ld_bc)}
<link rel="stylesheet" href="/theme.css">
</head>
<body>
<script src="/header.js"></script>
{crumb}
<section class="hero np-hero"><div class="container">
  <div class="np-top">
    <img class="np-photo" src="{PHOTO}" width="372" height="509" alt="{e(c['name'])}">
    <div>
      <div class="section-label">{e(c['label'])}</div>
      <h1>{e(c['name'])}</h1>
      <p class="np-yomi">{e(c['yomi'])}</p>
      <p class="np-org">{e(c['org'])}<a href="{LINKEDIN}" rel="noopener">{e(c['li'])}</a></p>
    </div>
  </div>
  <p class="np-lead">{e(c['lead'])}</p>
</div></section>
<section class="md" id="talks"><div class="container">
<h2 class="md-h">{e(c['tk_h'])}</h2>
<p class="md-lead">{e(c['tk_lead'])}</p>
<ul class="np-cards">
{talks}
</ul>
</div></section>
<section class="md" id="numbers"><div class="container">
<h2 class="md-h">{e(c['nb_h'])}</h2>
<p class="md-lead">{e(c['nb_lead'])}</p>
<ul class="np-cards np-num">
{nums}
</ul>
</div></section>
<section class="md" id="media"><div class="container md-body">
<h2 class="md-h">{e(c['md_h'])}</h2>
<p class="md-lead">{e(c['md_lead'])}</p>
<ul class="nr-list">
{media_html(lg)}
</ul>
<p class="md-more"><a href="{c['md_more'][1]}">{e(c['md_more'][0])}</a></p>
</div></section>
<section class="md" id="career"><div class="container md-body">
<h2 class="md-h">{e(c['cr_h'])}</h2>
<p class="md-lead">{e(c['cr_lead'])}</p>
<table class="nr-t"><tbody>
{career}
</tbody></table>
<h3 class="md-s">{e(c['cr_works'])}</h3>
<ul class="np-works">
{works_li}
</ul>
<p class="md-more"><a href="{c['cr_more'][1]}">{e(c['cr_more'][0])}</a></p>
</div></section>
<section class="md" id="ask"><div class="container md-body">
<h2 class="md-h">{e(c['ak_h'])}</h2>
<div class="nr-ct">
<p>{e(c['ak_lead'])}</p>
<p>{line}</p>
<p class="md-more"><a href="{form[1]}">{e(form[0])}</a></p>
<p class="md-more"><a href="{c['ak_newsroom'][1]}">{e(c['ak_newsroom'][0])}</a></p>
<p class="md-more"><a href="{c['ak_photo'][1]}" download>{e(c['ak_photo'][0])}</a></p>
</div>
<p class="nr-upd">{e(c['updated'])}: <time datetime="{MODIFIED}">{e(NR.disp_date(MODIFIED, 'en' if lg == 'en' else 'ja'))}</time></p>
</div></section>
{footer}
</body>
</html>
"""


# ---------------------------------------------------------------- sitemap（この頁の3行だけ）

def sitemap_text(sm: str) -> str:
    def line(lg: str) -> str:
        links = "".join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{BASE}{PATHS[k]}"/>'
                        for h, k in (("ja", "ja"), ("en", "en"), ("zh-CN", "zh"), ("x-default", "en")))
        return (f"  <url><loc>{BASE}{PATHS[lg]}</loc>{links}"
                f'<priority>{"0.7" if lg == "ja" else "0.6"}</priority><lastmod>{MODIFIED}</lastmod></url>')
    for lg in ("ja", "en", "zh"):
        rx = re.compile(r"  <url><loc>%s</loc>.*?</url>" % re.escape(BASE + PATHS[lg]))
        if rx.search(sm):
            sm = rx.sub(lambda _m, lg=lg: line(lg), sm, count=1)
        else:
            m = re.search(r"  <url><loc>%s</loc>.*?</url>\n" % re.escape(BASE + "/company"), sm)
            at = m.end() if m else sm.index("</urlset>")
            sm = sm[:at] + line(lg) + "\n" + sm[at:]
    return sm


# ---------------------------------------------------------------- 点検

def visible(text: str) -> str:
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", text, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", t))


def problems(lg: str, text: str) -> list:
    out = []
    # 媒体の記事の題は媒体の字のまま（見ない）
    own = re.sub(r'<ul class="nr-list">.*?</ul>', " ", text, flags=re.S)
    for m in NG.finditer(visible(own)):
        out.append(f"{FILES[lg]}: 書かない語「{m.group(0)}」")
    for href in re.findall(r'href="(/[^"]*)"', text):
        if not NR.local_ok(html.unescape(href)):
            out.append(f"{FILES[lg]}: リンク先が無い {href}")
        frag = href.split("#", 1)[1] if "#" in href else ""
        if frag:
            f = NR.page_file(href.split("#")[0].split("?")[0])
            if f and f'id="{frag}"' not in open(f, encoding="utf-8").read():
                out.append(f"{FILES[lg]}: 頁はあるが #{frag} が無い {href}")
    # 経歴が会社案内の字と同じか（同じ元から読むので、ずれは会社案内の形が変わった時だけ）
    comp = re.sub(r"\s+", "", visible(open(os.path.join(ROOT, COMPANY[lg]), encoding="utf-8").read()))
    for y, t in company_profile(lg)[0]:
        if re.sub(r"\s+", "", t) not in comp:
            out.append(f"{FILES[lg]}: 経歴の行が会社案内に無い {y} {t[:30]}")
    return out


def targets() -> dict:
    out = {os.path.join(ROOT, FILES[lg]): render(lg) for lg in ("ja", "en", "zh")}
    out[NR.SITEMAP] = sitemap_text(open(NR.SITEMAP, encoding="utf-8").read())
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    want = targets()
    bad = []
    for lg in ("ja", "en", "zh"):
        bad += problems(lg, want[os.path.join(ROOT, FILES[lg])])
    for b in bad:
        print("決まりに触れる:", b)
    if bad:
        return 1
    drift = 0
    for path, text in want.items():
        cur = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
        if cur == text:
            continue
        if a.check:
            print("ずれ:", os.path.relpath(path, ROOT))
            drift += 1
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            print("書いた:", os.path.relpath(path, ROOT))
    return 1 if drift else 0


if __name__ == "__main__":
    sys.exit(main())
