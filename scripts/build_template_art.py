#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""書式・手引きの棚の絵（段ごとの場面8枚 dan-1〜8・使う人5枚 hito-*）を img/forms/ に書く。

人・紙・電池の箱・鍵は、サイトの挿絵（img/site・img/market）と同じ形。色と形を直す時は、ここを直して回す。
    python3 scripts/build_template_art.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "img", "forms")
K, SKIN = "#1F2A48", "#F6C7A4"


def g(x, y, s, body, r=0):
    return f'<g transform="translate({x} {y}) scale({s})' + (f" rotate({r})" if r else "") + f'">{body}</g>'


def person(x, y, s, c, hat="", item="", face=1):
    """face=-1 は左向き（持ち物が左に来る）。"""
    hair = "" if hat else '<path d="M-16 -28 A16 16 0 0 1 16 -28 Q8 -36 -2 -34 Q-10 -33 -16 -28Z" fill="#2B2B3A"/>'
    helmet = f'<path d="M-18 -29 A18 17 0 0 1 18 -29Z" fill="{hat}" stroke="{K}" stroke-width="2.5"/><path d="M-22 -29 H22" stroke="{K}" stroke-width="4" stroke-linecap="round"/>' if hat else ""
    b = (f'<rect x="-15" y="34" width="12" height="42" rx="6" fill="#2B3350"/><rect x="3" y="34" width="12" height="42" rx="6" fill="#2B3350"/>'
         f'<rect x="-18" y="72" width="16" height="8" rx="4" fill="#2B2B3A"/><rect x="2" y="72" width="16" height="8" rx="4" fill="#2B2B3A"/>'
         f'<rect x="-22" y="-6" width="44" height="50" rx="18" fill="{c}"/><path d="M-6 -6 L0 6 L6 -6Z" fill="#fff" opacity=".9"/>'
         f'<path d="M-20 6 Q-30 22 -24 38" stroke="{c}" stroke-width="10" stroke-linecap="round" fill="none"/><circle cx="-24" cy="40" r="6" fill="{SKIN}"/>'
         f'{item}<path d="M20 6 Q32 14 34 24" stroke="{c}" stroke-width="10" stroke-linecap="round" fill="none"/><circle cx="35" cy="26" r="6" fill="{SKIN}"/>'
         f'<rect x="-5" y="-14" width="10" height="10" fill="{SKIN}"/><circle cx="0" cy="-26" r="16" fill="{SKIN}"/>{hair}{helmet}'
         f'<circle cx="-5" cy="-24" r="1.8" fill="#2B2B3A"/><circle cx="6" cy="-24" r="1.8" fill="#2B2B3A"/>'
         f'<path d="M-4 -17 Q1 -13 6 -17" stroke="#2B2B3A" stroke-width="1.8" fill="none" stroke-linecap="round"/>')
    return f'<g transform="translate({x} {y}) scale({s * face} {s})">{b}</g>'


def paper(x, y, s, c="#5B8DF6", r=0):
    return g(x, y, s, f'<rect width="36" height="46" rx="5" fill="#fff" stroke="{K}" stroke-width="3"/>'
             f'<path d="M8 12 H28 M8 20 H28 M8 28 H22" stroke="{c}" stroke-width="3" stroke-linecap="round"/><rect x="6" y="34" width="14" height="5" rx="2" fill="{K}"/>', r)


def sheet(x, y, s, r=0):
    return g(x, y, s, f'<rect width="46" height="38" rx="5" fill="#fff" stroke="{K}" stroke-width="3"/><rect x="1.5" y="1.5" width="43" height="9" rx="3" fill="#1FAE7A"/>'
             '<path d="M2 19 H44 M2 28 H44 M16 11 V36 M31 11 V36" stroke="#C5CFE0" stroke-width="2"/>', r)


def box(x, y, s, c="#1FAE7A"):
    ribs = "".join(f'<path d="M{i} 16 V54" stroke="#D5DAE6" stroke-width="2"/>' for i in (18, 37, 73, 92))
    return g(x, y, s, f'<rect width="110" height="62" rx="6" fill="#fff" stroke="{K}" stroke-width="3"/><rect x="1.5" y="1.5" width="107" height="12" rx="4" fill="{c}"/>{ribs}'
             f'<g transform="translate(40 24)"><rect width="26" height="16" rx="3" fill="#fff" stroke="{K}" stroke-width="2.5"/><rect x="26" y="5" width="4" height="6" rx="1" fill="{K}"/>'
             '<rect x="4" y="4" width="5" height="8" fill="#1FAE7A"/><rect x="10.5" y="4" width="5" height="8" fill="#1FAE7A"/><rect x="17" y="4" width="5" height="8" fill="#1FAE7A"/></g>'
             f'<rect x="6" y="62" width="10" height="6" fill="{K}"/><rect x="94" y="62" width="10" height="6" fill="{K}"/>')


def house(x, y, s, c="#F2811D"):
    return g(x, y, s, f'<rect x="6" y="26" width="52" height="38" rx="3" fill="#fff" stroke="{K}" stroke-width="3"/><path d="M0 29 L32 2 L64 29Z" fill="{c}" stroke="{K}" stroke-width="3" stroke-linejoin="round"/>'
             f'<rect x="26" y="42" width="13" height="22" rx="2" fill="{K}"/><rect x="12" y="36" width="10" height="10" rx="1.5" fill="#BCD4FF" stroke="{K}" stroke-width="2"/><rect x="43" y="36" width="10" height="10" rx="1.5" fill="#BCD4FF" stroke="{K}" stroke-width="2"/>')


def pylon(x, y, s):
    return g(x, y, s, f'<path d="M8 100 L22 0 L36 100 M13 66 H31 M10 84 L33 66 M34 84 L12 66 M16 44 L29 66 M28 44 L14 66" stroke="{K}" stroke-width="3" fill="none" stroke-linejoin="round"/>'
             f'<path d="M0 22 H44 M4 40 H40" stroke="{K}" stroke-width="3.5" stroke-linecap="round"/><g fill="#F2811D"><circle cx="1" cy="27" r="3.5"/><circle cx="43" cy="27" r="3.5"/><circle cx="5" cy="45" r="3.5"/><circle cx="39" cy="45" r="3.5"/></g>')


def hall(x, y, s):
    win = "".join(f'<rect x="{i}" y="{j}" width="10" height="11" rx="1.5" fill="#BCD4FF" stroke="{K}" stroke-width="2"/>' for i in (9, 26, 74, 91) for j in (40, 58))
    return g(x, y, s, f'<path d="M55 -18 V8" stroke="{K}" stroke-width="3"/><path d="M56 -18 L76 -12 L56 -5Z" fill="#E5484D" stroke="{K}" stroke-width="2" stroke-linejoin="round"/>'
             f'<rect x="0" y="32" width="110" height="48" rx="3" fill="#fff" stroke="{K}" stroke-width="3"/><rect x="40" y="8" width="30" height="72" rx="3" fill="#EFE8FF" stroke="{K}" stroke-width="3"/>'
             f'<circle cx="55" cy="25" r="8" fill="#fff" stroke="{K}" stroke-width="2.5"/><path d="M55 20 V25 L59 27" stroke="{K}" stroke-width="2" fill="none" stroke-linecap="round"/><rect x="47" y="56" width="16" height="24" rx="2" fill="{K}"/>{win}')


def bank(x, y, s):
    """柱の並ぶ銀行の建物（幅104・高さ84）。屋根の丸は円の印。"""
    cols = "".join(f'<rect x="{i}" y="36" width="10" height="34" fill="#fff" stroke="{K}" stroke-width="2.5"/>' for i in (12, 34, 60, 82))
    return g(x, y, s, f'<rect x="8" y="34" width="88" height="38" fill="#BCD4FF"/><rect x="47" y="46" width="10" height="26" fill="{K}"/>{cols}'
             f'<path d="M2 34 L52 4 L102 34Z" fill="#FFE27A" stroke="{K}" stroke-width="3" stroke-linejoin="round"/><circle cx="52" cy="23" r="8" fill="#fff" stroke="{K}" stroke-width="2"/>'
             f'<path d="M48.5 18.5 L52 23 L55.5 18.5 M52 23 V28.5 M49 24.5 H55" stroke="{K}" stroke-width="1.8" fill="none" stroke-linecap="round"/>'
             f'<rect x="0" y="70" width="104" height="7" rx="2" fill="#fff" stroke="{K}" stroke-width="2.5"/><rect x="-5" y="77" width="114" height="7" rx="2" fill="#fff" stroke="{K}" stroke-width="2.5"/>')


def coins(x, y, s):
    return g(x, y, s, "".join(f'<ellipse cx="0" cy="{-7 * i}" rx="15" ry="5.5" fill="#FFC845" stroke="{K}" stroke-width="2.5"/>' for i in range(4)))


def crane(x, y, s):
    """左の下が車・腕は右上。先の鉤は (96, 0)。"""
    return g(x, y, s, f'<path d="M22 78 L90 -6" stroke="#F2A20D" stroke-width="10" stroke-linecap="round"/><path d="M22 78 L90 -6" stroke="{K}" stroke-width="2" stroke-dasharray="5 7"/>'
             f'<path d="M92 -6 V26" stroke="{K}" stroke-width="2.5"/><rect x="0" y="72" width="62" height="24" rx="5" fill="#F2A20D" stroke="{K}" stroke-width="3"/><rect x="38" y="56" width="22" height="22" rx="4" fill="#BCD4FF" stroke="{K}" stroke-width="3"/>'
             f'<circle cx="14" cy="100" r="8" fill="{K}"/><circle cx="34" cy="100" r="8" fill="{K}"/><circle cx="54" cy="100" r="8" fill="{K}"/><g fill="#fff"><circle cx="14" cy="100" r="3"/><circle cx="34" cy="100" r="3"/><circle cx="54" cy="100" r="3"/></g>')


def pin(x, y, s):
    return g(x, y, s, f'<path d="M0 40 C-6 26 -18 18 -18 4 A18 18 0 0 1 18 4 C18 18 6 26 0 40Z" fill="#E5484D" stroke="{K}" stroke-width="3" stroke-linejoin="round"/><circle cx="0" cy="4" r="6.5" fill="#fff"/>')


def lens(x, y, s, r=0):
    return g(x, y, s, f'<path d="M12 12 L28 28" stroke="{K}" stroke-width="8" stroke-linecap="round"/><circle r="16" fill="#EAF6FF" fill-opacity=".85" stroke="{K}" stroke-width="4"/><path d="M-8 -3 Q-5 -9 1 -9" stroke="#fff" stroke-width="3.5" fill="none" stroke-linecap="round"/>', r)


def tag(x, y, s):
    return g(x, y, s, f'<path d="M0 18 L18 0 H58 V40 H18 Z" fill="#F2811D" stroke="{K}" stroke-width="3" stroke-linejoin="round"/><circle cx="16" cy="20" r="4" fill="#fff" stroke="{K}" stroke-width="2"/>'
             '<path d="M32 9 L39 19 L46 9 M39 19 V32 M33 22 H45 M33 27 H45" stroke="#fff" stroke-width="3.2" fill="none" stroke-linecap="round"/>')


def key(x, y, s, r=0):
    return g(x, y, s, f'<path d="M0 0 H34 M24 0 V10 M32 0 V8" stroke="{K}" stroke-width="10" stroke-linecap="round"/><path d="M0 0 H34 M24 0 V10 M32 0 V8" stroke="#FFC845" stroke-width="5" stroke-linecap="round"/>'
             f'<circle cx="-8" cy="0" r="12" fill="#FFC845" stroke="{K}" stroke-width="3"/><circle cx="-10" cy="0" r="4" fill="#fff" stroke="{K}" stroke-width="2.5"/>', r)


def tick(x, y, s):
    return g(x, y, s, f'<circle r="15" fill="#1FAE7A" stroke="{K}" stroke-width="3"/><path d="M-7 0 L-2 6 L8 -6" stroke="#fff" stroke-width="4.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')


def star(x, y, s, c="#FFC845"):
    return f'<path transform="translate({x} {y}) scale({s})" d="M0 -12 L3 -3 L12 0 L3 3 L0 12 L-3 3 L-12 0 L-3 -3Z" fill="{c}"/>'


def bubble(x, y, s, body, r=False):
    tail = "M52 38 L60 52 L40 40Z" if r else "M18 38 L10 52 L30 40Z"
    return g(x, y, s, f'<path d="{tail}" fill="#fff" stroke="{K}" stroke-width="3" stroke-linejoin="round"/><rect width="70" height="41" rx="12" fill="#fff" stroke="{K}" stroke-width="3"/><path d="M20 37 H50" stroke="#fff" stroke-width="5"/>{body}')


def held(c):   # 手に持つ紙
    return paper(26, 0, 0.62, c)


def ground(c="#CDEBD9"):
    return f'<ellipse cx="130" cy="152" rx="112" ry="13" fill="{c}"/>'


def svg(bg, body, vb="0 0 260 170"):
    return f'<svg viewBox="{vb}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">' + (f'<circle cx="130" cy="86" r="80" fill="{bg}"/>' if bg else "") + body + "</svg>\n"


LINES = '<path d="M14 15 H56 M14 25 H42" stroke="#5B8DF6" stroke-width="4" stroke-linecap="round"/>'
ART = {
    "dan-1": svg("#DDF6EA", ground("#BFE5CF") + '<path d="M170 58 Q110 92 -4 66 M174 76 Q116 108 -4 86" stroke="#7C88A3" stroke-width="2.5" fill="none"/>' + pylon(168, 48, 1.02)
                 + f'<path d="M62 118 L146 110 L166 142 L48 148Z" fill="#8FD8AF" stroke="{K}" stroke-width="3" stroke-linejoin="round"/><path d="M72 124 L138 118 L152 137 L62 142Z" fill="none" stroke="#fff" stroke-width="2.5" stroke-dasharray="6 5"/>'
                 + pin(104, 86, 1.05) + lens(60, 74, 0.95)),
    "dan-2": svg("#FFEBD6", ground("#F6D9BC") + house(8, 62, 1.25, "#F2811D") + person(128, 84, 0.86, "#2563EB", item=held("#5B8DF6")) + person(206, 86, 0.84, "#1FAE7A", face=-1) + bubble(142, 4, 0.92, LINES, True)),
    "dan-3": svg("#EFE8FF", ground("#DCD0FA") + hall(20, 62, 1.12) + person(196, 88, 0.82, "#2563EB", item="", face=-1) + paper(146, 92, 0.86, "#7C4DDB", -6) + star(222, 34, 0.7, "#7C4DDB") + star(30, 44, 0.6)),
    "dan-4": svg("#FFF1CF", ground("#F3DFA9") + crane(18, 42, 1.03) + f'<path d="M113 66 L88 88 M113 66 L166 88" stroke="{K}" stroke-width="2.5"/>' + box(84, 88, 0.8, "#F2811D") + person(216, 88, 0.82, "#0C8599", hat="#FFD23F", face=-1)),
    "dan-5": svg("#DDF1FF", ground("#BFDDF2") + f'<circle cx="52" cy="38" r="15" fill="#FFC845"/><path d="M52 12 V18 M52 58 V64 M26 38 H32 M72 38 H78 M34 20 L38 24 M66 52 L70 56 M70 20 L66 24" stroke="#FFC845" stroke-width="4" stroke-linecap="round"/>'
                 + '<path d="M204 20 A17 17 0 1 0 222 44 A14 14 0 0 1 204 20Z" fill="#7C8FD9"/>' + box(20, 82, 0.92) + box(112, 90, 0.8, "#2563EB") + person(222, 92, 0.76, "#0C8599", hat="#FFD23F", item="", face=-1) + tick(112, 74, 0.9)),
    "dan-6": svg("#FFE4EC", ground("#F6CBD9") + person(42, 88, 0.84, "#F2811D") + person(220, 88, 0.84, "#2563EB", face=-1) + sheet(80, 82, 1.0, -4) + sheet(134, 78, 1.0, 4) + lens(134, 92, 0.95) + tag(98, 22, 0.95)),
    "dan-7": svg("#E3F6EC", ground("#BFE5CF") + box(76, 86, 0.98) + person(46, 86, 0.86, "#F2811D") + person(214, 86, 0.86, "#2563EB", face=-1) + key(120, 56, 1.15, 0) + star(92, 30, 0.7) + star(176, 26, 0.8, "#1FAE7A")),
    "dan-8": svg("#FFF6D0", ground("#F1E2A6") + bank(18, 60, 1.02) + person(150, 90, 0.8, "#0B6B7A") + box(180, 108, 0.56) + sheet(176, 52, 1.0, 5) + lens(214, 78, 0.8) + coins(132, 46, 0.8)),
}
V = "70 0 120 120"
HITO = {
    "hito-jigyosha": svg("", f'<circle cx="130" cy="60" r="58" fill="#FFE2C2"/>' + box(134, 66, 0.44, "#F2811D") + person(118, 60, 0.82, "#F2811D"), V),
    "hito-konyusha": svg("", f'<circle cx="130" cy="60" r="58" fill="#DCEBFF"/>' + person(118, 60, 0.82, "#2563EB") + tag(142, 70, 0.62), V),
    "hito-jichitai": svg("", f'<circle cx="130" cy="60" r="58" fill="#EFE8FF"/>' + hall(116, 60, 0.6) + person(106, 62, 0.78, "#7C4DDB"), V),
    "hito-kensetsu": svg("", f'<circle cx="130" cy="60" r="58" fill="#FFF1CF"/>' + person(118, 62, 0.82, "#0C8599", hat="#FFD23F") + sheet(140, 70, 0.8, 4), V),
    "hito-ginko": svg("", f'<circle cx="130" cy="60" r="58" fill="#FFF3C4"/>' + bank(116, 58, 0.62) + person(106, 62, 0.78, "#0B6B7A"), V),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for n, s in {**ART, **HITO}.items():
        open(os.path.join(OUT, n + ".svg"), "w", encoding="utf-8").write(s)
    print(f"絵 {len(ART) + len(HITO)}枚 → img/forms/")


if __name__ == "__main__":
    main()
