#!/usr/bin/env python3
"""検索でよく読まれている古いコラムの頭（要点・追記の下）に、同じ話題の新しい頁への案内の枠を差す（2026-12-07）。

なぜ: 検索から来る人がいちばん多い古いコラム（エリアのデータ・需給調整市場とは・騒音）から、同じ話題の新しい頁
（COLUMN 54 の連載・毎朝の頁＝蓄電所の市場ノート 見通し・立地リスクの全体ガイド）へのリンクが、本文の頭に無かった。
読み手が古い数字だけで帰らないように、新しい頁を頭に1区画で示す。

  行き先と文の表: scripts/data/column_newer.json（{頁のファイル: {label, links:[{href, text, note?}]}}）
    label … 枠の札の1行
    text  … （あれば）札の下に置く1段の文。古い数字の期間と、行き先の頁にあるいまの数を書く所（2026-12-13・COLUMN 35 に足した）
    links … 行き先（会社サイトの頁か、蓄電所マーケット）・札の字（行き先の題に合わせた物）・日付などの注
  書くのは、行き先の頁の題と、行き先の頁にもう書いてある事だけ（O16-8）。本文（中島さんの文）と h1 は触らない（O16-1）。
  同じ話題の新しい頁へのリンクが頭にもうある頁（例: column-jcstar → column-jcstar-2027）は表に入れない（重ねない）。

  GA4: 枠の印は data-placement="col-newer"、リンクに data-cta="col-newer"（header.js の 7f の cta_click の placement）。
  マーケットへのリンクは ?src=<頁の印>&pos=newer（印の形は add_column_market_entry.py と同じ）。
  検索結果の抜き出しに枠の字が出ないように data-nosnippet を付ける。

<!-- scix-newer:begin/end --> の目印で囲み、何度回しても同じ結果になる。

    python3 scripts/add_column_newer.py          # 書き換える
    python3 scripts/add_column_newer.py --check  # 書き換えずに、ずれているかだけ見る（ずれていれば 1）
"""
import sys

import column_blocks as cb

DATA = cb.load("column_newer.json")
MARKET = "https://dealroom.scix.co.jp"


def link_html(x):
    href = x["href"]
    own = href.startswith("/")
    target = "market" if href.startswith(MARKET) else None
    a = f'<a class="sn-a" target="_top" href="{cb.esc(href)}" data-cta="col-newer"'
    if target:
        a += f' data-cta-target="{target}"'
    a += ">" + cb.esc(x["text"].rstrip(" →"))
    if x.get("note"):
        a += f' <span class="sn-n">{cb.esc(x["note"])}</span>'
    a += " →</a>"
    if not own and not target:
        raise SystemExit(f"行き先が会社サイトでもマーケットでもない: {href}")
    return a


def block(u):
    inner = (f'<aside class="scix-newer" data-scix-newer data-placement="col-newer" data-nosnippet>'
             f'<div class="sn-t">{cb.esc(u["label"])}</div>'
             + (f'<p class="sn-p">{cb.esc(u["text"])}</p>' if u.get("text") else "")
             + "".join(link_html(x) for x in u["links"]) + "</aside>")
    return cb.wrap("newer", inner)


def apply(r, s):
    s = cb.strip(s, "newer")
    u = DATA.get(r)
    if not u:
        return s
    pos = cb.top_anchor(s)
    if pos is None:
        print("置き場が見つからない:", r)
        return s
    return cb.place(s, "newer", block(u), pos)


def check_targets():
    """会社サイトの行き先の頁のファイルがあるか（無ければ止める）。"""
    import os
    bad = 0
    for r, u in DATA.items():
        if not os.path.isfile(os.path.join(cb.ROOT, r)):
            print("表の頁のファイルが無い:", r)
            bad = 1
        for x in u["links"]:
            h = x["href"]
            if h.startswith("/"):
                p = h.strip("/")
                if not (os.path.isfile(os.path.join(cb.ROOT, p + ".html")) or os.path.isfile(os.path.join(cb.ROOT, p, "index.html"))):
                    print("行き先の頁のファイルが無い:", r, h)
                    bad = 1
    return bad


if __name__ == "__main__":
    if check_targets():
        sys.exit(1)
    sys.exit(cb.run_all(apply, "--check" in sys.argv))
