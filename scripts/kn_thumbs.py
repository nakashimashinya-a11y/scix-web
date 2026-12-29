#!/usr/bin/env python3
"""ナレッジのハブ（日・英・中）の記事の札に付ける絵を、各記事の本命の図から作る。

    <venv の python（playwright あり）> scripts/kn_thumbs.py            # 無い・図が変わった物だけ作る
    <venv の python（playwright あり）> scripts/kn_thumbs.py --force    # 全部作り直す
    <venv の python（playwright あり）> scripts/kn_thumbs.py --only column-noise

- 記事の一覧は gen_knowledge_jsonld.hub_cards（目次の表 scripts/data/knowledge_toc.json の本編）から取る＝表に1行足せば絵の対象にもなる。
- 絵は記事の最初の図（<figure> の中の図。無ければ本文のいちばん大きな図の svg）を、題・注・操作の部品を隠して撮り、
  白地の 16:10（960×600）に収めて img/kn/<ja|en|zh>/<記事の名前>.webp に置く。札に出す半分の大きさ（480×300）を同じ所の 480/ に置く（2026-12-26 札は幅200〜280pxなのに960の絵を読んでいた）。
- 図の無い記事は絵を作らない（目次の新着は絵なしで題だけ出す）。
- 図の中身が変わった時だけ撮り直す（img/kn/manifest.json に図の HTML の印を持つ）。
- 撮るのは手元の作業木（自分で起こす http.server）。本番の頁は読まない。
2026-12-18 字だけの一覧を、記事の中身が絵で分かる形にした。
"""
import argparse
import base64
import hashlib
import http.server
import json
import socket
import sys
import threading
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from gen_knowledge_jsonld import HUB_CARDS, hub_cards  # noqa: E402

OUT = ROOT / "img" / "kn"
MANIFEST = OUT / "manifest.json"
W, H, PAD = 960, 600, 18
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# 記事ごとに撮る図を決める時だけ（選び方の既定で別の図になる記事）。隠す部品も隠さない。
# ここの記事は、目次の本編の一覧に無くても撮る（目次の入口の札が絵を使う）。指した所が頁に無ければ、何が無いかを言って止まる。
# column-bess-earnings の図（#f56-map）は操作盤ごとの道具になったので、日本地図（svg.sim-map）だけを、切らずに丸ごと撮る（2026-12-27）
OVERRIDE = {"column-bess-earnings": "#f56-map svg.sim-map"}
PREFIX = {"ja": "/", "en": "/en/", "zh": "/zh-"}
# 記事ごとに画面の幅を変える（既定は900。広い画面の横長の図で撮りたい記事だけ）
WIDTH = {"column-bess-tax-basics": 1280, "column-noise": 1280, "column-noise-distance": 1280, "column-noise-local": 1280, "column-balancing-market": 1280, "column-balancing-market-primary": 1280, "column-eprx": 1280, "column-day-ahead": 1280, "column-area-data": 1280, "column-balancing-market-future": 1280, "column-jcstar": 1280, "column-jcstar-devices": 1280, "column-jcstar-auction": 1280, "column-jcstar-2027": 1280, "column-jcstar-2027-list": 1280, "column-jcstar-2027-existing": 1280, "column-jcstar-2027-nationality": 1280, "column-tax": 1280, "column-investment-tax": 1280, "column-investment-tax-law": 1280, "column-investment-tax-schedule": 1280, "column-investment-tax-practice": 1280, "column-tax-lease": 1280, "column-subsidies": 1280, "column-tax-obligations": 1280, "column-four-labels": 1280, "column-land-value": 1280, "column-land-buyback": 1280, "column-land-lease": 1280, "column-land-contract": 1280, "column-land-zoning": 1280, "column-land-permit": 1280, "column-land-farmland": 1280, "column-low-voltage": 1280, "column-low-voltage-safety": 1280, "column-low-voltage-apply": 1280, "column-low-voltage-split": 1280, "column-low-voltage-market": 1280, "column-capacity-market": 1280, "column-capacity-market-battery": 1280, "column-lda": 1280, "column-lda-rounds": 1280, "column-auction": 1280, "column-merchant": 1280, "column-tax-application": 1280, "column-contracts": 1280, "column-development": 1280, "column-contract-flow": 1280, "column-contracts-tariff": 1280, "column-contracts-charge": 1280, "column-contracts-study": 1280, "column-contracts-startup": 1280, "column-balancing-market-penalty": 1280, "column-noise-measure": 1280, "column-noise-schedule": 1280, "column-revenue": 1280, "column-revenue-payment": 1280, "column-regional-revenue": 1280, "column-biz": 1280, "column-cashflow": 1280, "column-long-term-contract": 1280, "column-long-term-contract-japan": 1280, "column-financing": 1280, "column-financing-collateral": 1280, "column-financing-cases": 1280, "column-financing-review": 1280, "column-jcstar-label": 1280, "column-bess-buyer-questions": 1280, "column-bess-buyer-questions-grid": 1280, "column-bess-buyer-questions-land": 1280, "column-bess-buyer-questions-site": 1280, "column-bess-buyer-questions-equipment": 1280, "column-bess-buyer-questions-operating": 1280, "column-bess-buyer-questions-unasked": 1280, "column-tax-contract": 1280, "column-land-tax": 1280, "column-low-voltage-utilities": 1280, "column-capacity-market-rules": 1280, "column-construction-cost": 1280, "column-construction-cost-yen": 1280, "column-construction-cost-extra": 1280, "column-construction-cost-quote": 1280, "column-project-price": 1280, "column-project-price-area": 1280, "column-project-price-forms": 1280, "column-project-price-seller": 1280, "column-pricing": 1280, "column-grid": 1280, "column-grid-charging": 1280, "column-grid-rules": 1280, "column-nonfirm": 1280, "column-equipment": 1280, "column-study-reply": 1280, "column-study-reply-2": 1280, "column-study-reply-3": 1280, "column-study-reply-4": 1280, "column-trading": 1280, "column-transfer": 1280, "column-options": 1280, "column-buyer-structures": 1280, "column-buyer-structures-payment": 1280, "column-buyer-structures-track": 1280, "column-buyer-structures-spc": 1280, "column-buyer-check": 1280, "column-buyer-check-site": 1280, "column-buyer-check-equipment": 1280, "column-buyer-check-contract": 1280, "column-foreign-investor": 1280, "column-foreign-investor-fefta": 1280, "column-foreign-investor-tax": 1280, "column-om": 1280, "column-om-engineer": 1280, "column-om-workload": 1280, "column-om-downtime": 1280, "column-om-replace": 1280, "column-om-network": 1280, "column-om-fire": 1280, "column-bess-insurance": 1280, "column-bess-insurance-amount": 1280, "column-bess-insurance-bi": 1280, "column-bess-insurance-claim": 1280, "column-hazard-eal": 1280, "column-hazard-eal-calc": 1280, "column-hazard-eal-quake": 1280, "column-hazard-eal-check": 1280, "column-aggregators": 1280, "column-aggregators-roster": 1280, "column-aggregators-volume": 1280, "column-aggregators-pricing": 1280, "column-aggregators-overseas": 1280, "column-aggregator-fee": 1280, "column-aggregators-models": 1280, "column-aggregators-contract": 1280, "column-aggregators-switching": 1280, "column-aggregators-self": 1280, "column-price-cap": 1280, "column-price-cap-why": 1280, "column-price-cap-after": 1280, "column-price-cap-next": 1280, "column-bidding-ceiling": 1280, "column-bidding-ceiling-law": 1280, "column-bidding-ceiling-costs": 1280, "column-bidding-ceiling-calc": 1280, "column-bidding-ceiling-recovery": 1280, "column-bidding-ceiling-market": 1280, "column-bidding-ceiling-monitoring": 1280, "column-bidding-ceiling-review": 1280, "column-balancing-saturation": 1280, "column-balancing-saturation-volume": 1280, "column-balancing-saturation-pumped": 1280, "column-balancing-saturation-supply": 1280, "column-balancing-saturation-grid": 1280, "column-balancing-saturation-floor": 1280, "column-balancing-stats": 1280, "column-balancing-stats-quantity": 1280, "column-balancing-stats-bids": 1280, "column-balancing-stats-daily": 1280, "column-balancing-stats-abroad": 1280, "column-balancing-stats-connections": 1280, "column-balancing-stats-areas": 1280, "column-balancing-stats-offline": 1280, "column-balancing-stats-offline-price": 1280, "column-balancing-stats-tertiary2": 1280, "column-balancing-stats-schedule": 1280, "column-balancing-stats-areas-east": 1280, "column-balancing-stats-areas-west": 1280, "column-balancing-stats-abroad-cases": 1280, "column-somosomo": 1280, "column-somosomo-2": 1280, "column-somosomo-3": 1280, "column-somosomo-4": 1280, "column-somosomo-5": 1280, "column-somosomo-6": 1280, "column-somosomo-7": 1280, "column-somosomo-nuclear": 1280, "column-somosomo-8": 1280, "column-somosomo-9": 1280, "column-somosomo-10": 1280, "column-somosomo-11": 1280, "column-somosomo-12": 1280, "column-somosomo-13": 1280, "column-somosomo-14": 1280, "column-somosomo-15": 1280, "column-somosomo-16": 1280, "column-somosomo-17": 1280, "column-somosomo-18": 1280, "column-somosomo-19": 1280, "column-somosomo-20": 1280, "column-cubicle-transformer": 1280, "column-cubicle-transformer-cubicle": 1280, "column-cubicle-transformer-protection": 1280, "column-cubicle-transformer-standards": 1280, "column-cubicle-transformer-ehv": 1280, "column-cubicle-transformer-transformer": 1280, "column-cubicle-transformer-efficiency": 1280, "column-cubicle-transformer-life": 1280, "column-cubicle-transformer-inrush": 1280, "column-cubicle-transformer-grounding": 1280, "column-cubicle-transformer-siting": 1280, "column-cubicle-transformer-clearance": 1280, "column-cubicle-transformer-disaster": 1280, "column-cubicle-transformer-law": 1280, "column-cubicle-transformer-oil": 1280, "column-cubicle-transformer-renewal": 1280, "column-cubicle-transformer-supply": 1280, "column-cubicle-transformer-world": 1280, "column-cubicle-transformer-import": 1280, "column-cubicle-transformer-future": 1280, "column-cubicle-transformer-monitoring": 1280, "column-cubicle-transformer-sst": 1280, "column-land-size": 1280, "column-land-distance": 1280, "column-low-voltage-cost": 1280, "column-grid-space": 1280, "column-fit-solar-buyer": 1280, "column-price-by-area": 1280, "column-world-bess": 1280}
LANG = {"knowledge.html": "ja", "en/knowledge.html": "en", "zh-knowledge.html": "zh"}

# 図を選ぶ・隠す・撮る形にする（ページの中で動かす）
PICK_JS = r"""
(over) => {
  const main = document.querySelector('main') || document.body;
  const big = el => { const r = el.getBoundingClientRect(); return r.width >= 240 && r.height >= 120; };
  const isIcon = el => /(^|\s)(sxic|c56ic|ic|icon)(\s|$)/.test(el.getAttribute('class') || '');
  let pick = over ? document.querySelector(over) : null;
  if (over && !pick) return null;
  if (!pick) for (const f of main.querySelectorAll('figure')) {
    if ([...f.querySelectorAll('svg,img,canvas')].some(v => !isIcon(v) && big(v))) { pick = f; break; }
  }
  if (!pick) {
    let best = null, area = 0;
    for (const v of main.querySelectorAll('svg')) {
      if (isIcon(v) || v.closest('header,nav,footer,.site-header,.site-footer')) continue;
      const r = v.getBoundingClientRect();
      if (r.width >= 300 && r.height >= 150 && r.width * r.height > area) { best = v; area = r.width * r.height; }
    }
    pick = best;
  }
  if (!pick) return null;
  // 図の中のいちばん大きな絵が図の大半なら、その絵だけを撮る（白い余白と題を外して寄る）
  if (!over && pick.tagName.toLowerCase() === 'figure') {
    const fr = pick.getBoundingClientRect(); let v = null, va = 0;
    for (const e of pick.querySelectorAll('svg,img,canvas')) {
      if (isIcon(e)) continue; const r = e.getBoundingClientRect();
      if (r.width * r.height > va) { v = e; va = r.width * r.height; }
    }
    if (v && va >= 0.35 * fr.width * fr.height) pick = v;
  }
  pick.setAttribute('data-kn-pick', '1');
  const hide = 'figcaption,p,select,button,input,label,form,small,.src,.note,[class*="note"],[class*="cap"],[class*="hint"],[class*="scroll"]';
  if (pick.tagName.toLowerCase() === 'figure' && !over) {   // 図ごと撮る時は、題・注・操作の部品を隠す
    for (const el of pick.querySelectorAll(hide)) {
      if (el.querySelector('svg,img,canvas')) continue;   // 図そのものを包む物は隠さない
      el.style.setProperty('display', 'none', 'important');
    }
    pick.style.setProperty('margin', '0', 'important');
  }
  return pick.outerHTML.length + ':' + pick.outerHTML.slice(0, 20000);
}
"""

# 画面に貼り付く部品（頁の上のメニュー・連載の帯など）は、縦に長い図の上に重なって写るので、撮る前に消す
UNSTICK_JS = r"""
() => {
  const pick = document.querySelector('[data-kn-pick="1"]');
  for (const el of document.querySelectorAll('body *')) {
    if (el.contains(pick) || pick.contains(el)) continue;
    const p = getComputedStyle(el).position;
    if (p === 'fixed' || p === 'sticky') el.style.setProperty('display', 'none', 'important');
  }
}
"""

FIT_HTML = """<!doctype html><html><body style="margin:0;background:#fff">
<canvas id="c" width="%d" height="%d"></canvas>
<script>
window.fit = async (src, pad, whole) => {
  const im = new Image(); im.src = src; await im.decode();
  const c = document.getElementById('c'), x = c.getContext('2d');
  x.fillStyle = '#ffffff'; x.fillRect(0, 0, c.width, c.height);
  x.imageSmoothingQuality = 'high';
  if (!whole && im.width / im.height < 1.0) {   // 縦に長い図は、幅いっぱいにして上から切る（撮る所を決めた図は丸ごと）
    const s = (c.width - 2 * pad) / im.width, sh = (c.height - pad) / s;
    x.drawImage(im, 0, 0, im.width, Math.min(sh, im.height), pad, pad, c.width - 2 * pad, Math.min(sh, im.height) * s);
  } else {
    const s = Math.min((c.width - 2 * pad) / im.width, (c.height - 2 * pad) / im.height);
    const w = im.width * s, h = im.height * s;
    x.drawImage(im, (c.width - w) / 2, (c.height - h) / 2, w, h);
  }
  const s2 = document.createElement('canvas'); s2.width = c.width / 2; s2.height = c.height / 2;   // 一覧の札に出す半分の大きさ
  const y = s2.getContext('2d'); y.imageSmoothingQuality = 'high'; y.drawImage(c, 0, 0, s2.width, s2.height);
  return [c.toDataURL('image/webp', 0.82), s2.toDataURL('image/webp', 0.82)];
};
</script></body></html>""" % (W, H)


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def page_path(href: str) -> str:
    return (href.lstrip("/") + ".html")


def out_path(lang: str, href: str) -> Path:
    name = href.rstrip("/").split("/")[-1]
    if name.startswith("zh-"):
        name = name[3:]
    return OUT / lang / f"{name}.webp"


def targets(only: set) -> list:
    out = []
    for hub, lang in LANG.items():
        src = (ROOT / hub).read_text(encoding="utf-8")
        for c in hub_cards(hub, src):
            href = c["href"]
            if only and href.rstrip("/").split("/")[-1].removeprefix("zh-") not in only:
                continue
            if (ROOT / page_path(href)).exists():
                out.append((lang, href))
    # 本編の一覧に無い、撮る図を決めた記事（入口の札の絵）。これが抜けると、札の絵が古い数のまま残る
    for name in OVERRIDE:
        for lang in LANG.values():
            href = PREFIX[lang] + name
            if (lang, href) not in out and (not only or name.removeprefix("zh-") in only) and (ROOT / page_path(href)).exists():
                out.append((lang, href))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", action="append", default=[])
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright

    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    port = free_port()
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    handler.log_message = lambda *x, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    made = kept = none = 0
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=CHROME, headless=True)
            pg = b.new_page(viewport={"width": 900, "height": 1400}, device_scale_factor=2)
            fit = b.new_page()
            fit.set_content(FIT_HTML)
            for lang, href in targets(set(a.only)):
                key = f"{lang}:{href}"
                name = href.rstrip("/").split("/")[-1].removeprefix("zh-")
                pg.set_viewport_size({"width": WIDTH.get(name, 900), "height": 1400})
                pg.goto(f"http://127.0.0.1:{port}/{page_path(href)}", wait_until="networkidle")
                pg.wait_for_timeout(600)
                sig = pg.evaluate(PICK_JS, OVERRIDE.get(name))
                dst = out_path(lang, href)
                if not sig and name in OVERRIDE:
                    raise SystemExit(f"{href} に、撮る所（{OVERRIDE[name]}）が無い。頁の作りが変わったので、scripts/kn_thumbs.py の OVERRIDE を直す")
                if not sig:
                    manifest[key] = None
                    if dst.exists():
                        dst.unlink()
                    none += 1
                    continue
                h = hashlib.sha256(sig.encode()).hexdigest()[:16]
                if not a.force and manifest.get(key) == h and dst.exists():
                    kept += 1
                    continue
                pg.evaluate(UNSTICK_JS)
                el = pg.query_selector('[data-kn-pick="1"]')
                el.scroll_into_view_if_needed()
                pg.wait_for_timeout(300)
                png = el.screenshot()
                url, half = fit.evaluate("([s,p,w]) => window.fit(s,p,w)",
                                   ["data:image/png;base64," + base64.b64encode(png).decode(), PAD, name in OVERRIDE])
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(base64.b64decode(url.split(",", 1)[1]))
                small = dst.parent / "480" / dst.name
                small.parent.mkdir(exist_ok=True)
                small.write_bytes(base64.b64decode(half.split(",", 1)[1]))
                manifest[key] = h
                made += 1
                print(f"作った {dst.relative_to(ROOT)}  {dst.stat().st_size // 1024}KB")
            b.close()
    finally:
        srv.shutdown()
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(sorted(manifest.items())), ensure_ascii=False, indent=1) + "\n")
    print(f"作った {made}・そのまま {kept}・図なし {none}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
