"""「元の決まりを、◯年◯月◯日に全部見直しました」と、この月に直した所の一覧（棚の頁と、1式の頁の部品）。

元は scripts/data/templates/_minaoshi.json だけ。bin/forms_refresh.py page --out が書く。この道具は、全部を見終えた月
（どれにも落ちていない資料 0・開けない資料 0・決めていない資料 0・別の目の検証の残り 0）だけ書くので、見終えていない月は前の日付のまま動かない。
ファイルが無ければ、どの部品も空（頁は今のまま）。日付を手で書き替えない。
"""
import html
import json
import os
import re

e = lambda s: html.escape(str(s), quote=True)   # noqa: E731
CSS = (".tp-mina{border:1px solid #cfdcd3;border-radius:10px;padding:14px 18px;margin:22px 0;background:#f6faf7}.tp-mina p{margin:0;font-size:15px;line-height:1.8}"
       ".tp-mina details{margin-top:8px}.tp-mina summary{cursor:pointer;font-size:14px;font-weight:600}.tp-mina li{font-size:14px;line-height:1.8}")


def load(data_dir):
    """返り: None（まだ1度も全部を見終えていない）か {date, count, fixed:[{file, why, after}]}。形が違えば止める（黙って古い日を出さない）。"""
    p = os.path.join(data_dir, "_minaoshi.json")
    if not os.path.isfile(p):
        return None
    m = json.load(open(p, encoding="utf-8"))
    assert re.fullmatch(r"20\d\d-\d\d-\d\d", m["date"]) and m["count"] > 0 and isinstance(m["fixed"], list), f"{p} の形が違う"
    return m


def day(s):
    y, m, d = s.split("-")
    return f"{y}年{int(m)}月{int(d)}日"


def _rows(fixed, label):
    """同じファイル・同じ訳は1行に。label: ファイル名 → (行き先, 見せる名)。知らないファイルは出さずに止める。"""
    seen, out = set(), []
    for f in fixed:
        k = (f["file"], f["why"])
        if k not in seen:
            seen.add(k)
            href, name = label[f["file"]]
            out.append(f'<li><a href="{e(href)}" target="_top">{e(name)}</a>: {e(f["why"])}</li>')
    return out


def hub_box(m, label):
    if not m:
        return ""
    rows = _rows(m["fixed"], label)
    tail = f'<details><summary>この月に直した所（{len(rows)}）</summary>\n<ul>\n' + "\n".join(rows) + "\n</ul></details>" if rows else "<p>書式を直す所は、ありませんでした。</p>"
    return (f'<div class="tp-mina"><p><strong>元の決まりを、<time datetime="{e(m["date"])}">{day(m["date"])}</time>に全部見直しました。</strong>'
            f'書式の元にした法律・役所・市町村・電力会社などの資料 {m["count"]:,}件です。毎月見直します。使う時は、その日の決まりを窓口で確かめてください。</p>{tail}</div>')


def item_line(m, label, files):
    """1式の頁: その頁と、その頁で配る書式の分だけ。"""
    if not m:
        return ""
    rows = _rows([f for f in m["fixed"] if f["file"] in files], label)
    return (f'<div class="tp-mina"><p>元の決まりを、<time datetime="{e(m["date"])}">{day(m["date"])}</time>に全部見直しました。</p>'
            + (f'<details open><summary>この月に直した所（{len(rows)}）</summary>\n<ul>\n' + "\n".join(rows) + "\n</ul></details>" if rows else "") + "</div>")


def labels(items, name_of):
    """load() の items から {ファイル名: (行き先, 見せる名)}。頁そのもの（template-*.md）も入れる。name_of は build_templates.label。"""
    o = {}
    for d in items:
        o[d["slug"] + ".md"] = ("/" + d["slug"], d["h1"])
        for f in d["files"]:
            o[os.path.basename(f["path"])] = ("/" + d["slug"], name_of(f))
    return o
