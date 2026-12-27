#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""コラムの本文を読み終えた後ろに、同じ中身の動画の枠を置く（何度流しても同じ結果・外へ要求しない）。

元: scripts/data/column_videos.json（頁 → YouTube の番号・題・説明・長さ・公開した日時）。絵は img/video/<番号>.jpg。
置く所: 連載の札（scix-series-foot）の前。無い頁は、出典の見出し（id="sources"）の前。どちらも無い頁は止める。
形: 絵と「再生」の印。押した時だけ youtube-nocookie の枠に替わる（開いただけでは YouTube を読み込まない）。
    JavaScript が動かない時は YouTube の頁へのリンクとして開く。構造化データ（VideoObject）も同じ区画に入れる。
言葉: 動画の語りは日本語だけなので、日本語の頁にだけ置く（英語・中国語の頁には置かない）。

使い方:
    python3 scripts/add_column_video.py           # 置く・直す
    python3 scripts/add_column_video.py --check   # 置いた物が元と合うかだけ見る（ずれていれば終了コード 1）
"""
from __future__ import annotations

import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "scripts", "data", "column_videos.json")
BASE = "https://www.scix.co.jp"
BEGIN, END = "<!-- scix-video:begin -->", "<!-- scix-video:end -->"
ANCHORS = ("<!-- scix-series-foot:begin -->", '<h2 id="sources"')

STYLE = (
    ".sxv{margin:34px 0 26px;padding:16px;background:#fff;border:1px solid #DCE5F5;border-radius:16px;display:flex;gap:18px;align-items:center;font-family:'Noto Sans JP',sans-serif}"
    ".sxv-p{position:relative;display:block;flex:0 0 300px;max-width:100%;aspect-ratio:16/9;border-radius:10px;overflow:hidden;background:#EEF3FF}"
    ".sxv-p img,.sxv-p iframe{position:absolute;inset:0;width:100%;height:100%;border:0;display:block;object-fit:cover;margin:0}"
    ".sxv-b{position:absolute;left:50%;top:50%;width:58px;height:58px;margin:-29px 0 0 -29px;border-radius:50%;background:rgba(29,78,216,.94);box-shadow:0 4px 14px rgba(11,21,48,.28)}"
    ".sxv-b:after{content:'';position:absolute;left:23px;top:18px;border-left:18px solid #fff;border-top:11px solid transparent;border-bottom:11px solid transparent}"
    ".sxv-t{min-width:0;color:#24304A}.sxv-t b{display:block;font-size:17px;line-height:1.6;color:#0B1530;margin:2px 0 4px}"
    ".sxv-k{font-size:14px;font-weight:700;color:#1D4ED8}.sxv-d{font-size:15px;line-height:1.8;margin:0}.sxv-n{font-size:13px;color:#5A6480;margin:4px 0 0}"
    ".sxv.on{display:block}.sxv.on .sxv-t{margin-top:12px}"
    "@media(max-width:640px){.sxv{display:block}.sxv-t{margin-top:12px}}"
)
SCRIPT = (
    "(function(){var a=document.querySelector('.sxv-p[data-yt]');if(!a)return;a.addEventListener('click',function(e){"
    "if(e.metaKey||e.ctrlKey||e.shiftKey)return;e.preventDefault();var d=document.createElement('div');d.className='sxv-p';"
    "var f=document.createElement('iframe');f.src='https://www.youtube-nocookie.com/embed/'+a.getAttribute('data-yt')+'?autoplay=1&rel=0';"
    "f.title=a.getAttribute('data-title');f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';f.allowFullscreen=true;"
    "d.appendChild(f);a.parentNode.classList.add('on');a.parentNode.replaceChild(d,a);});})();"
)


def length_text(sec):
    m, s = divmod(int(sec), 60)
    return "%d分%d秒" % (m, s) if s else "%d分" % m


def block(v):
    e = lambda x: html.escape(x, quote=True)  # noqa: E731
    ld = {"@context": "https://schema.org", "@type": "VideoObject", "name": v["title"], "description": v["desc"],
          "thumbnailUrl": ["%s/img/video/%s.jpg" % (BASE, v["id"])], "uploadDate": v["uploaded"],
          "duration": "PT%dM%dS" % divmod(int(v["seconds"]), 60), "embedUrl": "https://www.youtube-nocookie.com/embed/" + v["id"],
          "inLanguage": "ja", "publisher": {"@id": BASE + "/#organization"}}
    return "\n".join([
        BEGIN,
        "<style>%s</style>" % STYLE,
        '<aside class="sxv" aria-label="この記事の動画"><a class="sxv-p" href="https://www.youtube.com/watch?v=%s" target="_blank" rel="noopener" data-yt="%s" data-title="%s" aria-label="動画を再生: %s">'
        '<img src="/img/video/%s.jpg" width="1280" height="720" loading="lazy" decoding="async" alt="動画の表紙: %s"><span class="sxv-b" aria-hidden="true"></span></a>'
        '<div class="sxv-t"><span class="sxv-k">この記事を動画で（%s）</span><b>%s</b><p class="sxv-d">%s</p><p class="sxv-n">%s</p></div></aside>'
        % (v["id"], v["id"], e(v["title"]), e(v["title"]), v["id"], e(v["title"]), length_text(v["seconds"]), e(v["title"]), e(v["desc"]), e(v.get("note", ""))),
        '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False),
        "<script>%s</script>" % SCRIPT,
        END]) + "\n"


def drop_other(text, vid):
    """同じ動画を手で埋め込んだ枠（video-box）と、その構造化データ（VideoObject）を外す＝1つの頁に同じ動画を2つ置かない。"""
    i = re.escape(vid)
    text = re.sub(r'<div class="video-box"[^>]*>(?:(?!<div class="video-box").)*?/embed/' + i + r'(?:(?!</iframe>).)*</iframe>\s*</div>\s*</div>\n*', "", text, flags=re.S)
    return re.sub(r'<script type="application/ld\+json">(?:(?!</script>).)*?</script>\n?',
                  lambda m: "" if '"VideoObject"' in m.group(0) and vid in m.group(0) else m.group(0), text, flags=re.S)


def apply(text, v, slug):
    text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n*", "", text, flags=re.S)
    text = drop_other(text, v["id"])
    if v["id"] in text:
        raise SystemExit("同じ動画がほかの形で頁に残っている（手で外す）: " + slug)
    for a in ANCHORS:
        if text.count(a) == 1:
            # 連載の札（add_column_series_tabs.py）は前に空の行を1つ置く。ここでも同じにする＝片方を回すともう片方がずれる、を無くす（2026-12-27）
            return text.replace(a, block(v) + ("\n" if a == ANCHORS[0] else "") + a)
    raise SystemExit("置く所が1つに決まらない: " + slug)


def main():
    check = "--check" in sys.argv[1:]
    bad = 0
    for slug, v in json.load(open(DATA, encoding="utf-8")).items():
        p = os.path.join(ROOT, slug + ".html")
        if not os.path.isfile(os.path.join(ROOT, "img", "video", v["id"] + ".jpg")):
            raise SystemExit("絵が無い: img/video/%s.jpg" % v["id"])
        s = open(p, encoding="utf-8").read()
        t = apply(s, v, slug)
        if s != t:
            bad += 1
            if not check:
                open(p, "w", encoding="utf-8").write(t)
            print(("ずれ: " if check else "置いた: ") + slug)
    print("頁 %d・%s %d" % (len(json.load(open(DATA, encoding="utf-8"))), "ずれ" if check else "変えた", bad))
    return 1 if check and bad else 0


if __name__ == "__main__":
    sys.exit(main())
