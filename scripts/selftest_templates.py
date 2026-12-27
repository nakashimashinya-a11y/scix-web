#!/usr/bin/env python3
"""書式の頁の重み（必須・できれば・場合による）・場面の組・頭の帯・zip のフォルダ・契約書の類の枠の自己検査。ネットは使わず、頁も書かない。

    python3 scripts/selftest_templates.py     （CI では selftest_seo_tech.py が呼ぶ）
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_templates as bt  # noqa: E402

FM = """---
slug: template-tochi
title: 試しの1式｜サイエンスエックス
h1: 試しの1式
description: 試し
who: 事業者
published: 2026-12-27
modified: 2026-12-27
zip: files/forms/tochi-all.zip | 試しの1式.zip
---

"""
TLDR = "\n## @tldr\n- 試し\n"


def run(ok) -> None:
    real = bt.DATA
    fs = [f["path"] for d in bt.load()[1] for f in d["files"]][:9]   # 本物の書式の住所だけを借りる（中身と重みは見ない）
    row = lambda i, *w: " | ".join((f"- {fs[i]}", f"書式{i}{os.path.splitext(fs[i])[1]}", f"何{i}") + w)  # noqa: E731
    good = "\n".join(["## @mazu", f"- {fs[1]} | 無いと始まらない", f"- {fs[3]} | 終わりに要る", "## @files", "### 使う前 | 最初の日に",
                      row(0, "場合による", "農地がある時だけ"), row(1, "必須"), row(2, "できれば"), "### 使った後 | 終わった日に", row(3, "必須", "法律で要る"), row(4, "できれば")])

    with tempfile.TemporaryDirectory() as t:
        shutil.copy(os.path.join(real, "_hub.json"), t)
        bt.DATA = t

        def put(body: str) -> dict:
            with open(os.path.join(t, "template-tochi.md"), "w", encoding="utf-8") as fh:
                fh.write(FM + body + "\n" + TLDR)
            return bt.load()[1][0]

        try:
            d = put(good)
            out, errs = bt.build()
            page, hub = out["template-tochi.html"], out["templates.html"]
            ok(not errs and not bt.omomi_notes(d), "書式の重み: 正しいデータは指摘が無い" + "".join("／" + x for x in errs))
            ok("この<b>2点</b>だけ" in page and page.index('class="tp-mazu n2"') < page.index('class="tp-bar"'), "書式の重み: 頭の帯が先に出て、必須と同じ数を言う")
            ok([f["omomi"] for f in d["files"]] == ["必須", "できれば", "場合による", "必須", "できれば"], "書式の重み: 組の中は 必須→できれば→場合による")
            ok(page.count("<h3>使う前<span>3点</span></h3>") == 1 and '△ 場合による</i><em>農地がある時だけ</em>' in page, "書式の重み: 組の見出しと、札の横の条件が出る")
            ok('<span class="tp-1st">まずこれだけ 2点</span>' in hub and hub.count('<span class="tp-m ') == 5, "書式の重み: 棚に「まずこれだけ」と、名前の一覧の印が出る")
            z = out["files/forms/tochi-all.zip"]
            info = zipfile.ZipFile(io.BytesIO(z)).infolist()
            ok({i.filename.split("/")[0] for i in info} == {"1_必須", "2_できれば", "3_場合による"} and all(i.flag_bits & 0x800 for i in info) and len(info) == 5,
               "書式の重み: zip は重みのフォルダ3つ・日本語の名前に UTF-8 の旗")
            ok(z == bt.build()[0]["files/forms/tochi-all.zip"], "書式の重み: 同じ中身なら同じ zip")

            old = put("## @files\n" + "\n".join(row(i) for i in range(9)))
            out, errs = bt.build()
            ok(not errs and not re.search(r"tp-(mazu|tag|gr|omomi)", out["template-tochi.html"]) and not re.search(r"tp-(1st|m)\b", out["templates.html"])
               and all("/" not in n for n in zipfile.ZipFile(io.BytesIO(bt.zip_bytes(old))).namelist()), "書式の重み: 重みの無い頁は前と同じ形（9点でも止めない）")

            fold = "\n## 開いた章\n見える字\n## @motto 市の例 | shi\n組の説明\n## 畳む章\n### 小見出し\n[同じ頁へ](/template-tochi#shi)\n## @faq\n### 一つ目の問い\n答え1\n### 二つ目の問い\n答え2\n## 出典\n- [元](https://example.com/a)\n"
            put(good + fold)
            out, errs = bt.build()
            page = out["template-tochi.html"]
            ok(not errs and '<h2 id="shi">市の例</h2>' in page and '<summary><h3>畳む章</h3></summary>' in page and "<h4>小見出し</h4>" in page and "<h2>開いた章</h2>" in page,
               "書式の畳む段: @motto の前の章は開き、後ろの章は畳む" + "".join("／" + x for x in errs))
            ok(page.count('<details class="faq-item" open>') == 1 and page.count('<details class="faq-item">') == 1 and "出典（元の資料 1本）" in page, "書式の畳む段: 質問は1問目だけ開き、出典も畳む")
            short = re.sub(r"答え2|小見出し|同じ頁へ", "", page)
            ok(bt.mieru(page) == bt.mieru(short) > 0 and bt.mieru(page.replace("見える字", "")) == bt.mieru(page) - 4, "書式の畳む段: 見える字は、畳んだ中を数えない")
            put(good + fold.replace("tochi#shi", "tochi#nai"))
            ok([x for x in bt.build()[1] if "その印が無い" in x], "書式の畳む段: 頁の中の印の行き先が無ければ止める")
            for body, want in ((fold.replace(" 市の例", " "), "名前が無い"), (fold.replace("## 畳む章\n", ""), "畳む章が無い"), (fold.replace("| shi", "| 市"), "小さい英字"),
                               (fold.replace("| shi", "| faq"), "ほかと同じ"), (fold.replace("## 畳む章\n", "".join(f"## 章{i}\n" for i in range(8))), "7つまで")):
                got = bt.motto_errs(put(good + body))
                ok(len(got) == 1 and want in got[0], f"書式の畳む段: 止める＝{want}" + ("" if len(got) == 1 else f"（{got}）"))
            put(good + "\n## 開いた章\n見える字\n")
            ok(not re.search(r"tp-(fold|motto|in)\b", bt.build()[0]["template-tochi.html"]), "書式の畳む段: @motto の無い頁は前と同じ形")

            # 契約書の類の頁（_hub.json の quiet）: 頭の注意書きは枠・当社の宣伝は出さない
            hub_path = os.path.join(t, "_hub.json")
            keep = open(hub_path, encoding="utf-8").read()
            plain = bt.build()[0]["template-tochi.html"]
            ok("data-quiet>" not in plain and 'class="tp-yomu"' not in plain and "dealroom.scix.co.jp" in plain, "書式の契約書の類: ほかの頁は、足もとの案内も形も前と同じ")
            h = json.loads(keep)
            h["quiet"] = ["template-tochi"]
            with open(hub_path, "w", encoding="utf-8") as fh:
                json.dump(h, fh, ensure_ascii=False)
            put("## @lead\n1行の説明。はじめに読んでください。一般的な見本です。弁護士に確かめてください。\n" + good)
            out, errs = bt.build()
            page = out["template-tochi.html"]
            ok(not errs and '<html lang="ja" data-quiet>' in page and '<p class="header-desc">1行の説明。</p>' in page and page.count("<li>一般的な見本です。</li>") == 1
               and page.index('class="tp-yomu"') < page.index('class="tp-mazu'), "書式の契約書の類: 注意書きが、落とす物より前の枠に1文ずつ出る" + "".join("／" + x for x in errs))
            ok(not bt.MKT_RX.search(page) and 'href="/contact"' in page and 'href="/company"' in page, "書式の契約書の類: 市場・売買の行き先が無く、会社とお問い合わせは残る")
            put(good)
            ok(any("注意書きが無い" in x for x in bt.build()[1]), "書式の契約書の類: 注意書きの無い頁は止める")
            put("## @lead\nはじめに読んでください。見本です。\n" + good + "\n## @market\n- [蓄電所マーケット](https://dealroom.scix.co.jp/)\n")
            ok(any("宣伝の行き先" in x for x in bt.build()[1]), "書式の契約書の類: 宣伝の段（@market）は止める")
            with open(hub_path, "w", encoding="utf-8") as fh:
                fh.write(keep)

            ok(bt.split_who("自治体、銀行・リース") == ["自治体", "銀行・リース"] and bt.split_who("事業者・購入者") == ["事業者", "購入者"], "書式の使う人: 「銀行・リース」は1つの組")
            sl = {"path": "files/forms/x.pptx", "ext": ".pptx", "omomi": ""}
            ok(bt.pic(sl).endswith("<u class=p>PowerPoint</u></span>"), "書式の種類: PowerPoint の札")
            gs = {x["who"]: x for x in json.loads(keep)["groups"]}
            ok(all(os.path.isfile(os.path.join(bt.ROOT, "img/forms", f"hito-{x['id']}.svg")) for x in gs.values())
               and all(os.path.isfile(os.path.join(bt.ROOT, "img/forms", f"dan-{i}.svg")) for i in range(1, len(json.loads(keep)["stages"]) + 1)), "書式の棚: 使う人と段の絵が全部在る")

            many = "\n".join(row(i, "できれば") for i in range(8))
            bad = [
                (good.replace("| 必須 |", "| 絶対 |"), "3つだけ", "決まりに無い重みの言葉"),
                (good.replace(" | 農地がある時だけ", ""), "どんな時かが無い", "条件の無い「場合による」"),
                (good.replace("- %s | 無いと" % fs[1], "- files/forms/nai.docx | 無いと"), "@files に無い", "@mazu の物が無い"),
                (good.replace(" | 無いと始まらない", ""), "なぜ要るかが無い", "@mazu に訳が無い"),
                ("## @mazu\n" + "\n".join(f"- {x} | 訳" for x in fs[:6]) + "\n## @files\n### 前 | 前に\n" + "\n".join(row(i, "必須") for i in range(6)), "5点まで", "@mazu が6点"),
                (good.replace(f"- {fs[3]} | 終わりに要る\n", ""), "合わない", "必須なのに「まずこれだけ」に無い物"),
                (good.replace(f"- {fs[1]} | 無いと始まらない\n- {fs[3]} | 終わりに要る", f"- {fs[3]} | 終わりに要る\n- {fs[1]} | 無いと始まらない"), "合わない", "「まずこれだけ」と必須の並びの違い"),
                ("## @files\n### 前 | 前に\n" + many, "7点まで", "1つの組が8点"),
                ("## @files\n" + many, "7点まで", "重みはあるが組が無いまま8点"),
                (good.replace("## @files\n", "## @files\n" + row(5, "必須") + "\n"), "の前に、落とす物が", "組の前に点がある"),
                (good + "\n" + row(0, "できれば"), "2回ある", "同じ物が2回"),
            ]
            for body, want, what in bad:
                got = bt.omomi_errs(put(body))
                ok(len(got) == 1 and want in got[0], f"書式の重み: 止める＝{what}" + ("" if len(got) == 1 and want in got[0] else f"（{got}）"))
            ok(any("3つだけ" in x for x in (put(bad[0][0]), bt.build()[1])[1]), "書式の重み: 間違いは --check の指摘に入る")
            ok(len(bt.omomi_notes(put(good.replace(" | 必須\n", "\n", 1)))) == 1, "書式の重み: 重みの付け忘れは知らせるだけ")
        finally:
            bt.DATA = real


def main() -> int:
    ng = []

    def ok(cond, what):
        print(("ok   " if cond else "NG   ") + what)
        if not cond:
            ng.append(what)

    run(ok)
    print(f"\n{'NG ' + str(len(ng)) if ng else 'ok'}: 書式の重みの自己検査")
    return 1 if ng else 0


if __name__ == "__main__":
    sys.exit(main())
