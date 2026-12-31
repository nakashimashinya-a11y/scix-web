// 上の帯（header.js）の見た目と動きを、本物の Chrome（ヘッドレス）で確かめる試験（2026-11-23）。外へは出ない（手元で配信して読むだけ・マーケットへの要求は Chrome の中で差し止めて作り物で答える）。
//   node scripts/selftest_header.mjs            # 全部
//   CHROME_BIN=/path/to/chrome node …            # Chrome の場所を指す（無ければ試験は飛ばす）
// 見ること:
//  ・幅 320〜1920 × 日本語・英語・中国語: 帯の高さ（広い帯 44px・畳んだ形 52px）・頁が横に広がらない・札が折れない・広い帯（1101〜）は ロゴ → まとまり → 外の札 → ログイン → 言葉の切り替え の順で重ならず右にはみ出さない・畳んだメニュー（〜1100）は ロゴ → 言葉の切り替え → burger が1段
//  ・左上のロゴは3つの言葉とも同じ画像（/img/logo-navy.webp）・まとまりの名前は蓄電所マーケットのトップへ
//  ・引き出しのある札（日本語: 買いたい・売りたい・ナレッジ・市場リサーチ／英語: ナレッジ・市場リサーチ）の動き:
//      マウス＝合わせると開く・下ろす途中で閉じない・押すと頁へ（preventDefault されない）・離れると閉じる（押して固定されない）・別の札に合わせると前の札は閉じる・外を押すと閉じる
//      指（hover なし）と畳んだメニュー＝1回目の押下で開き（頁は移らない）・2回目で頁へ
//      キーボード＝Enter は頁へ・↓ で開いて最初のリンクへ・Esc で閉じて札へ戻る・aria-expanded が開閉に合う
//  ・読み物の頁の、幅 1000px 未満の帯の入口「売り案件」（2b・2026-12-24）: 出す頁と出さない頁・320〜999px で ロゴ → 国旗 → 入口 → 三本線 が重ならず1行・1000px から出ない・帯の高さは同じ・行き先と印（headerlink・site-headerlink）
//  ・三本線の押せる所 44×44、英字の Google の字が届かない時の英語の広い帯（2c・2026-12-27）
//  ・話題の帯の頁の対応（7i の TOPIC_COL）: 税の連載 COLUMN 57 の全部の頁・前からの2つの話題・渡さない頁
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { closeWithMe } from './_chrome_guard.mjs';

const ROOT = path.resolve(import.meta.dirname, '..');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const chromeBin = [process.env.CHROME_BIN, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].filter(Boolean).find((x) => fs.existsSync(x));
if (!chromeBin) { console.log('SKIP: Chrome が見つからない（CHROME_BIN で指す）'); process.exit(0); }

// ---- 手元の配信（cleanUrls つき） ----
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.json': 'application/json', '.ico': 'image/x-icon', '.jpg': 'image/jpeg', '.webp': 'image/webp' };
const server = http.createServer((req, res) => {
  const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  for (const c of [p, p + '.html', path.join(p, 'index.html')]) {
    const f = path.join(ROOT, c);
    if (f.startsWith(ROOT) && fs.existsSync(f) && fs.statSync(f).isFile()) { res.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-store' }); return fs.createReadStream(f).pipe(res); }
  }
  res.writeHead(404); res.end('not found');
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const BASE = `http://127.0.0.1:${server.address().port}`;

// ---- Chrome を DevTools の口で動かす ----
const port = 9300 + Math.floor(Math.random() * 500);
const udir = fs.mkdtempSync(path.join(os.tmpdir(), 'scix-header-test-'));
const chrome = spawn(chromeBin, ['--headless=new', '--disable-features=MacAppCodeSignClone', `--remote-debugging-port=${port}`, `--user-data-dir=${udir}`, '--no-first-run', '--use-mock-keychain', '--password-store=basic', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
closeWithMe(chrome, udir);
let wsUrl = '';
for (let i = 0; i < 80 && !wsUrl; i++) { await sleep(250); try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { /* まだ */ } }
if (!wsUrl) { chrome.kill(); server.close(); console.error('Chrome の口が開かない'); process.exit(1); }
const ws = new WebSocket(wsUrl); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let seq = 0; const waiting = new Map();
const onEvent = new Map();   // sessionId → 出来事の受け手（マーケットへの要求の差し止め・2026-11-23）
ws.onmessage = (ev) => { const m = JSON.parse(ev.data); if (m.id && waiting.has(m.id)) { const { res, rej } = waiting.get(m.id); waiting.delete(m.id); m.error ? rej(new Error(m.error.message)) : res(m.result); } else if (m.method && m.sessionId && onEvent.has(m.sessionId)) onEvent.get(m.sessionId)(m); };
const send = (method, params = {}, sessionId) => new Promise((res, rej) => { const id = ++seq; waiting.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, sessionId })); setTimeout(() => { if (waiting.has(id)) { waiting.delete(id); rej(new Error('timeout ' + method)); } }, 120000); });
// マーケット（dealroom.scix.co.jp）への要求は外へ出さず、ここで答える（2026-11-23 ログインの持ち越し）:
//   /api/site/session → signed なら作り物の人（名前と頭文字）・そうでなければ { signed:false }。CORS は手元の元＋資格つき（本物は www と apex だけに返す）
//   /api/site/prices → signed なら作り物の価格（id ごと）。ほかの道は通信の失敗（カードは焼いた行のまま）
const FAKE_ME = { signed: true, initial: '試', name: '試験 花子' };
async function page({ w, h = 800, mobile = false, touch = false, signed = false }) {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const S = (m, p) => send(m, p, sessionId);
  onEvent.set(sessionId, (m) => {
    if (m.method !== 'Fetch.requestPaused') return;
    const u = new URL(m.params.request.url), id = m.params.requestId;
    const cors = [{ name: 'Access-Control-Allow-Origin', value: BASE }, { name: 'Access-Control-Allow-Credentials', value: 'true' }, { name: 'Content-Type', value: 'application/json' }, { name: 'Cache-Control', value: 'private, no-store' }];
    const body = (o) => Buffer.from(JSON.stringify(o)).toString('base64');
    if (u.pathname === '/api/site/session') return S('Fetch.fulfillRequest', { requestId: id, responseCode: 200, responseHeaders: cors, body: body(signed ? FAKE_ME : { signed: false }) }).catch(() => {});
    if (u.pathname === '/api/site/prices') {
      const ids = (u.searchParams.get('ids') || '').split(',').filter(Boolean);
      return S('Fetch.fulfillRequest', { requestId: id, responseCode: 200, responseHeaders: cors, body: body(signed ? { signed: true, prices: Object.fromEntries(ids.map((x, i) => [x, { price: (i % 4 === 3 ? '' : (i + 2) + '億円（税抜）'), status: '販売中', mw: 2, maxPower: 1999 }])) } : { signed: false }) }).catch(() => {});
    }
    return S('Fetch.failRequest', { requestId: id, errorReason: 'BlockedByClient' }).catch(() => {});
  });
  await S('Fetch.enable', { patterns: [{ urlPattern: 'https://dealroom.scix.co.jp/*', requestStage: 'Request' }] });
  await S('Page.enable'); await S('Runtime.enable');
  await S('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile });
  if (touch) { await S('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 }); await S('Emulation.setEmitTouchEventsForMouse', { enabled: true, configuration: 'mobile' }); }
  return {
    S,
    async go(url) { await S('Page.navigate', { url }); for (let i = 0; i < 40; i++) { await sleep(250); try { if (await this.eval(`!!document.querySelector('header.scix-header .scix-lang')`)) break; } catch { /* まだ */ } } await sleep(500); },
    async eval(expr) { const r = await S('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ' ' + (r.exceptionDetails.exception?.description || '')); return r.result.value; },
    async close() { onEvent.delete(sessionId); try { await send('Target.closeTarget', { targetId }); } catch { /* 閉じ済み */ } }
  };
}

let pass = 0; const fails = [];
const ok = (name, cond, extra = '') => { if (cond) pass++; else { fails.push(name + ' ' + extra); console.log('FAIL', name, extra); } };

// ---- 1. 幅ごとの寸法 ----
const MEASURE = `(() => {
  const W = innerWidth, hdr = document.querySelector('header.scix-header');
  const o = { W, scrollW: document.documentElement.scrollWidth, hdrH: Math.round(hdr.getBoundingClientRect().height), bad: [] };
  const r = (s) => { const e = hdr.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return b.width ? { l: b.left, r: b.right } : null; };
  const logo = r('.scix-header-logo img'), mg = r('.scix-mg'), auth = r('.scix-auth'), lang = r('.scix-lang'), burger = r('.scix-header-burger');
  const lightEls = [...hdr.querySelectorAll('.scix-header-nav > a, .scix-header-nav > .scix-nav-dd')].filter((e) => e.getBoundingClientRect().width);
  const light = lightEls.length ? { l: lightEls[0].getBoundingClientRect().left, r: lightEls[lightEls.length - 1].getBoundingClientRect().right } : null;
  const lines = (el) => { const rg = document.createRange(); rg.selectNodeContents(el); return new Set([...rg.getClientRects()].filter((x) => x.width > 0).map((x) => Math.round(x.top / 4))).size; };
  for (const el of hdr.querySelectorAll('.scix-nav-main span, .scix-mg-name span, .scix-login span, .scix-mk, .scix-header-nav > a span')) if (el.getBoundingClientRect().width && lines(el) > 1) o.bad.push('折れ:' + el.textContent.trim().slice(0, 18));
  if (W > 1100) {
    { const nb = hdr.querySelector('.scix-mg-name'); const nr = nb && nb.getBoundingClientRect(); if (nr && nr.width) { if (nr.top < 0 || nr.bottom > o.hdrH) o.bad.push('名前の箱が帯の外:' + Math.round(nr.top) + '-' + Math.round(nr.bottom)); if (parseFloat(getComputedStyle(nb).fontSize) < 12) o.bad.push('名前の字が12px未満'); const mk = nb.querySelector('.scix-mg-mark'); if (mk && mk.getBoundingClientRect().top < 0) o.bad.push('名前の印が画面の上へはみ出す'); } }
    const seq = [logo, mg, light, auth, lang];
    if (seq.some((x) => !x)) o.bad.push('部品が無い');
    else { for (let i = 1; i < seq.length; i++) if (seq[i].l < seq[i - 1].r + 2) o.bad.push('重なり:' + i); if (lang.r > W - 8) o.bad.push('右にはみ出し'); }
  } else {
    if (!(logo && lang && burger)) o.bad.push('部品が無い');
    else { if (lang.l < logo.r) o.bad.push('ロゴと言葉の切り替えが重なる'); if (burger.l < lang.r) o.bad.push('言葉の切り替えと burger が重なる'); if (burger.r > W) o.bad.push('burger がはみ出す'); }
  }
  { const fs = (q) => [...new Set([...hdr.querySelectorAll(q)].map((e) => parseFloat(getComputedStyle(e).fontSize)))]; o.fsSide = fs('.scix-mg .scix-nav-main'); o.fsOuter = fs('.scix-header-nav > a, .scix-header-nav > .scix-nav-dd > .scix-nav-main'); }
  o.logoSrc = hdr.querySelector('.scix-header-logo img').getAttribute('src'); o.logoHref = hdr.querySelector('.scix-header-logo').getAttribute('href');
  const nm = hdr.querySelector('.scix-mg-name'); o.nameHref = nm ? nm.getAttribute('href') : ''; o.mgLinks = hdr.querySelectorAll('.scix-mg .scix-nav-main').length;
  return o;
})()`;
const PAGES = [['ja', '/', '/'], ['en', '/en', '/en'], ['zh', '/zh', '/zh']];
const WIDTHS = (process.env.WIDTHS || '320,375,420,768,1024,1100,1101,1150,1180,1199,1200,1279,1280,1366,1440,1920').split(',').map(Number);
for (const [lg, url, logoHref] of PAGES) for (const w of WIDTHS) {
  const p = await page({ w, h: 700, mobile: w < 500 }); await p.go(BASE + url);
  const m = await p.eval(MEASURE); const at = `[${lg} ${w}px] `;
  ok(at + '帯の高さ（広い帯 44px・畳んだ形 52px）', m.hdrH === (w > 1100 ? 44 : 52), String(m.hdrH));
  ok(at + '頁が横に広がらない', m.scrollW <= m.W, `${m.scrollW}>${m.W}`);
  ok(at + '並び・はみ出し・折れ', m.bad.length === 0, m.bad.join(' / '));
  ok(at + '札の字の大きさがそろっている（広い帯は全部 14px・畳んだ形は外の札どうし、側の札どうし）', w > 1100 ? [...m.fsSide, ...m.fsOuter].every((x) => x === 14) : m.fsSide.length === 1 && m.fsOuter.length === 1, `側=${m.fsSide} 外=${m.fsOuter}`);
  ok(at + 'ロゴは ScienceX の紺の版で固定・行き先は会社サイトのトップ', m.logoSrc === '/img/logo-navy.webp' && m.logoHref === logoHref, `${m.logoSrc} ${m.logoHref}`);
  ok(at + 'まとまりの名前はマーケットのトップへ・買いたい／売りたいの2つ', /dealroom\.scix\.co\.jp\/(en)?$/.test(m.nameHref) && m.mgLinks === 2, `${m.nameHref} ${m.mgLinks}`);
  await p.close();
}

// ---- 1b. 売上ラボの札（2026-12-27）: 市場リサーチのすぐ左・行き先・売上の頁ではこの札だけが光る・市場リサーチの引き出しは2つ ----
{
  const SIM = `(() => { const nav = document.querySelector('.scix-header-nav'), a = nav.querySelector(':scope > a[data-page="/column-bess-earnings"]'), rs = nav.querySelector('.scix-nav-dd[data-group=research]');
    return { href: a && a.getAttribute('href'), text: a && a.textContent.trim(), next: !!a && a.nextElementSibling === rs, on: !!a && a.classList.contains('active'), rsOn: rs.querySelector('.scix-nav-dd-toggle').classList.contains('active'), knOn: !!nav.querySelector('.scix-nav-dd[data-group=knowledge] .active'),
      note: (rs.querySelector('.scix-nav-dd-menu .scix-dd-head') || {}).textContent || '', sub: a && a.dataset.sub || '', menu: [...rs.querySelectorAll('.scix-nav-dd-menu a')].map((x) => x.getAttribute('href')) }; })()`;
  const S3 = { ja: ['売上ラボ', '/column-bess-earnings', '/research'], en: ['Revenue Lab', '/en/column-bess-earnings', '/en/research'], zh: ['收益实验室', '/zh-column-bess-earnings', '/en/research'] };
  const p = await page({ w: 1280 });
  for (const [lg, url, sim, rsOn] of [['ja', '/', 0, 0], ['ja', '/column-bess-earnings', 1, 0], ['en', '/en/column-bess-earnings', 1, 0], ['zh', '/zh-column-bess-earnings', 1, 0], ['ja', '/column-bess-earnings-day', 1, 0], ['ja', '/research/flash', 0, 1], ['en', '/en/research', 0, 1]]) {
    await p.go(BASE + url); const s = await p.eval(SIM), at = `[売上の札 ${url}] `;
    ok(at + '市場リサーチのすぐ左・名前と行き先', s.next && s.text === S3[lg][0] && s.href === S3[lg][1], JSON.stringify(s));
    ok(at + '市場リサーチの引き出しは見通しと月号の2つ', s.menu.length === 2 && /\/research\/flash$/.test(s.menu[0]) && s.menu[1] === S3[lg][2], JSON.stringify(s.menu));
    ok(at + '2つが別の物だと言う小さい字（市場リサーチの引き出しの頭・売上の札）', !!s.note && !!s.sub && s.note !== s.sub, JSON.stringify(s));
    ok(at + '光る札', s.on === !!sim && s.rsOn === !!rsOn && !(sim && s.knOn), JSON.stringify(s));
  }
  await p.close();
}

// ---- 2. 動き ----
const rectOf = (p, sel) => p.eval(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return null; const r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
const state = (p) => p.eval(`(() => { const o = {}; document.querySelectorAll('.scix-nav-dd').forEach((d) => { o[d.dataset.group] = [d.classList.contains('open'), d.querySelector('.scix-nav-dd-toggle').getAttribute('aria-expanded'), getComputedStyle(d.querySelector('.scix-nav-dd-menu')).display]; }); return o; })()`);
const watch = (p) => p.eval(`(() => { window.__dp = []; document.addEventListener('click', (e) => { const a = e.target.closest && e.target.closest('a'); if (a && a.closest('#scix-header')) { window.__dp.push({ href: a.getAttribute('href'), dp: e.defaultPrevented }); e.preventDefault(); } }, false); })()`);
const mm = (p, x, y) => p.S('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y, button: 'none' });
const click = async (p, x, y) => { await mm(p, x, y); await p.S('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1 }); await p.S('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', clickCount: 1 }); };
const key = async (p, k, vk) => { await p.S('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: k, code: k, windowsVirtualKeyCode: vk }); await p.S('Input.dispatchKeyEvent', { type: 'keyUp', key: k, code: k, windowsVirtualKeyCode: vk }); };
const tap = async (p, x, y) => { await p.S('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] }); await p.S('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await sleep(150); };
// 混んでいる Mac では、描き終わる前に押すと指が札に当たらず、当たっても答えが 150ms より遅れる（本番では同じ札が毎回開く・2026-12-23 に実測）。
// 札の位置が止まってから押し、押した印（window.__dp）が出るまで待つ（長くて3秒）。見る中身は変えない＝印が出なければ・2つ出れば落ちる。
const stillRect = async (p, sel) => { let a = await rectOf(p, sel); for (let i = 0; i < 50; i++) { await p.eval('new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))'); await sleep(60); const b = await rectOf(p, sel); if (a && b && b.x > 0 && b.y > 0 && a.x === b.x && a.y === b.y) return b; a = b; } return a; };
const tapLink = async (p, r) => { await p.eval('window.__dp = []'); await tap(p, r.x, r.y); for (let i = 0; i < 60 && !(await p.eval('window.__dp.length')); i++) await sleep(50); await sleep(60); };
const openMenu = async (p) => { const b = await stillRect(p, '#scix-header-burger'); await tap(p, b.x, b.y); for (let i = 0; i < 60 && !(await p.eval(`document.getElementById('scix-header').classList.contains('scix-header-open')`)); i++) await sleep(50); };

for (const [lg, url] of [['ja', '/'], ['en', '/en']]) {
  const groups = lg === 'ja' ? ['sell', 'knowledge', 'research', 'co'] : ['sell', 'knowledge', 'research'];   // 2026-11-23（O16-72）: 日本語の買いたいは引き出しの無い札（マーケットの一覧へ直行）
  const sel = (g) => `.scix-nav-dd[data-group=${g}] .scix-nav-dd-toggle`;
  {   // マウス（1440・hover あり）
    const p = await page({ w: 1440 }); await p.go(BASE + url); await watch(p); const at = `[マウス ${lg}] `;
    for (const g of groups) {
      const r = await rectOf(p, sel(g)); await mm(p, 5, 300); await sleep(250); await mm(p, r.x, r.y); await sleep(60);
      let st = await state(p); ok(at + `${g} 合わせると開く（aria-expanded=true）`, st[g][0] && st[g][1] === 'true' && st[g][2] !== 'none', JSON.stringify(st[g]));
      const first = await rectOf(p, `.scix-nav-dd[data-group=${g}] .scix-nav-dd-menu a`); let stayed = true;
      for (let i = 1; i <= 14; i++) { await mm(p, r.x + (first.x - r.x) * i / 14, r.y + (first.y - r.y) * i / 14); await sleep(25); st = await state(p); if (!st[g][0]) stayed = false; }
      await sleep(250); st = await state(p); ok(at + `${g} 下ろす途中・着いた後も閉じない`, stayed && st[g][0], JSON.stringify(st[g]));
      await mm(p, r.x, r.y); await sleep(60); await p.eval('window.__dp = []'); await click(p, r.x, r.y); await sleep(80);
      const dp = await p.eval('window.__dp'); ok(at + `${g} 札を押すと頁へ`, dp.length === 1 && dp[0].dp === false, JSON.stringify(dp));
      await mm(p, 5, 300); await sleep(350); st = await state(p); ok(at + `${g} 離れると閉じる（押して固定されない）`, !st[g][0] && st[g][1] === 'false', JSON.stringify(st[g]));
    }
    const a = await rectOf(p, sel('knowledge')), c = await rectOf(p, sel('research'));
    await mm(p, a.x, a.y); await sleep(60); await mm(p, c.x, c.y); await sleep(60); let st = await state(p); ok(at + '別の札に合わせると前の札は閉じる', !st.knowledge[0] && st.research[0], JSON.stringify(st));
    const gap = await p.eval(`(() => { const h = document.querySelector('.scix-auth').getBoundingClientRect(); const l = [...document.querySelectorAll('.scix-header-nav > a, .scix-header-nav > .scix-nav-dd')].pop().getBoundingClientRect(); return (h.left + l.right) / 2; })()`);
    await click(p, gap, 30); await sleep(100); st = await state(p); ok(at + '外を押すと閉じる', !st.research[0], JSON.stringify(st.research));
    await p.eval(`document.querySelector(${JSON.stringify(sel('research'))}).focus()`); await p.eval('window.__dp = []'); await key(p, 'Enter', 13); await sleep(80);
    const dpk = await p.eval('window.__dp'); ok(at + 'キーボード Enter は頁へ', dpk.length === 1 && dpk[0].dp === false, JSON.stringify(dpk));
    await key(p, 'ArrowDown', 40); await sleep(80); st = await state(p); const f1 = await p.eval(`document.activeElement.getAttribute('href')`);
    ok(at + 'キーボード ↓ で開いて最初のリンクへ', st.research[0] && st.research[1] === 'true' && /\/research\/flash$/.test(f1), JSON.stringify(st.research) + f1);
    await key(p, 'Escape', 27); await sleep(80); st = await state(p); ok(at + 'Esc で閉じて札へ戻る', !st.research[0] && st.research[1] === 'false' && /scix-nav-dd-toggle/.test(await p.eval('document.activeElement.className')), JSON.stringify(st.research));
    await p.close();
  }
  {   // 指（1280・hover なし）
    const p = await page({ w: 1280, touch: true }); await p.go(BASE + url); await watch(p); const at = `[指1280 ${lg}] `;
    ok(at + 'hover:none', (await p.eval(`matchMedia('(hover:hover)').matches`)) === false);
    for (const g of groups) {
      const r = await stillRect(p, sel(g)); await tapLink(p, r);
      let st = await state(p), dp = await p.eval('window.__dp'); ok(at + `${g} 1回目の押下で開く（頁は移らない）`, st[g][0] && st[g][1] === 'true' && dp.length === 1 && dp[0].dp === true, JSON.stringify(st[g]) + JSON.stringify(dp));
      await tapLink(p, r); dp = await p.eval('window.__dp'); ok(at + `${g} 2回目の押下で頁へ`, dp.length === 1 && dp[0].dp === false, JSON.stringify(dp));
      await p.go(BASE + url); await watch(p);
    }
    await p.close();
  }
  {   // 畳んだメニュー（375）
    const p = await page({ w: 375, h: 780, mobile: true, touch: true }); await p.go(BASE + url); await watch(p); const at = `[畳んだメニュー ${lg}] `;
    await openMenu(p);
    ok(at + 'メニューが開く', await p.eval(`document.getElementById('scix-header').classList.contains('scix-header-open')`));
    const first = await p.eval(`(() => { const h = document.querySelector('.scix-header-nav'); const e = h.firstElementChild; return e.className; })()`);
    ok(at + '一番上はまとまり', /scix-mg/.test(first), first);
    for (const g of groups) {
      const r = await stillRect(p, sel(g)); await tapLink(p, r);
      let st = await state(p), dp = await p.eval('window.__dp');
      ok(at + `${g} 1回目の押下で開く（頁は移らない・メニューは閉じない）`, st[g][0] && dp.length === 1 && dp[0].dp === true && (await p.eval(`document.getElementById('scix-header').classList.contains('scix-header-open')`)), JSON.stringify(st[g]) + JSON.stringify(dp));
      await tapLink(p, r); dp = await p.eval('window.__dp'); ok(at + `${g} 2回目の押下で頁へ`, dp.length === 1 && dp[0].dp === false, JSON.stringify(dp));
      await p.go(BASE + url); await watch(p); await openMenu(p);
    }
    await p.close();
  }
}

// ---- 2b. 読み物の頁の、幅 1000px 未満の帯の入口「売り案件」（.scix-hl・2026-12-24） ----
{
  const HL = `(() => {
    const h = document.querySelector('header.scix-header'), e = h.querySelector('.scix-hl'), o = { dom: !!e, on: h.classList.contains('has-hl'), H: Math.round(h.getBoundingClientRect().height), sw: document.documentElement.scrollWidth, W: innerWidth, shown: false };
    const r = (x) => { const b = x.getBoundingClientRect(); return { l: b.left, r: b.right, t: b.top, b: b.bottom }; };
    if (!e || !e.getClientRects().length) return o;
    const g = document.createRange(); g.selectNodeContents(e);
    const logo = r(h.querySelector('.scix-header-logo img')), lang = r(h.querySelector('.scix-lang')), hl = r(e), bg = r(h.querySelector('.scix-header-burger'));
    return Object.assign(o, { shown: true, text: e.textContent, href: e.getAttribute('href'), label: e.getAttribute('aria-label'), place: e.getAttribute('data-placement'), gaps: [lang.l - logo.r, hl.l - lang.r, bg.l - hl.r, innerWidth - bg.r].map(Math.round),
      lines: new Set([...g.getClientRects()].filter((x) => x.width > 0).map((x) => Math.round(x.top / 4))).size, inBar: hl.t >= 0 && hl.b <= o.H, flags: [...h.querySelectorAll('.scix-lang a')].every((a) => a.getBoundingClientRect().width >= 24), next: e.nextElementSibling.id });
  })()`;
  const WORD = { ja: ['売り案件', 'https://dealroom.scix.co.jp/', 'site-headerlink'], en: ['For sale', 'https://dealroom.scix.co.jp/en', 'site-headerlink-en'], zh: ['出售项目', 'https://dealroom.scix.co.jp/en', 'site-headerlink-zh'] };
  const seen = (s, lg) => s.shown && s.text === WORD[lg][0] && s.href === WORD[lg][1] && s.label.indexOf(s.text) === 0 && s.place === 'headerlink' && s.lines === 1 && s.inBar && s.H === 52 && s.sw <= s.W && s.flags && s.next === 'scix-header-burger' && Math.min(...s.gaps.slice(0, 3)) >= 4 && s.gaps[3] >= 8;
  for (const [lg, url] of [['ja', '/column-jcstar'], ['en', '/en/column-jcstar'], ['zh', '/zh-column-jcstar']]) {
    for (const w of [320, 344, 359, 360, 374, 375, 389, 390, 430, 479, 480, 768, 999]) {   // 段の境目（359/360・374/375・389/390・479/480）の両側も見る
      const p = await page({ w, h: 700, mobile: w < 500 }); await p.go(BASE + url); const s = await p.eval(HL);
      ok(`[入口 ${lg} ${w}px] ロゴ → 国旗 → 入口 → 三本線 が重ならず1行・帯の高さ 52px・横に広がらない・行き先は公開の一覧`, seen(s, lg), JSON.stringify(s));
      await p.eval(`(() => { const c = document.createElement('style'); c.textContent = '.scix-header,.scix-header *{font-family:"Hiragino Sans",Arial,sans-serif!important}'; document.head.appendChild(c); })()`); await sleep(120);
      const f = await p.eval(HL); ok(`[入口 ${lg} ${w}px] 字の読み込みが遅れて、代わりの字で出ている間も同じ`, seen(f, lg), JSON.stringify(f));
      await p.close();
    }
    for (const w of [1000, 1100, 1101, 1440]) {
      const p = await page({ w, h: 700 }); await p.go(BASE + url); const s = await p.eval(HL);
      ok(`[入口 ${lg} ${w}px] 1000px から上は出ない`, s.dom && !s.shown && s.sw <= s.W, JSON.stringify(s));
      await p.close();
    }
  }
  const guide = fs.readdirSync(ROOT).filter((f) => /^guide-[a-z0-9-]+\.html$/.test(f)).sort()[0].slice(0, -5), issue = fs.readdirSync(path.join(ROOT, 'research')).filter((d) => /^\d{4}-\d{2}$/.test(d)).sort().slice(-1)[0];
  for (const [lg, url] of [['ja', '/knowledge'], ['ja', '/' + guide], ['ja', '/glossary'], ['ja', '/qa'], ['ja', '/research'], ['ja', '/research/' + issue], ['ja', '/research/flash'], ['ja', '/research/data'], ['ja', '/research/survey'], ['ja', '/column-bess-earnings'], ['en', '/en/knowledge'], ['en', '/en/research/flash'], ['zh', '/zh-knowledge'], ['zh', '/zh-qa']]) {
    const p = await page({ w: 390, h: 700, mobile: true }); await p.go(BASE + url); const s = await p.eval(HL);
    ok(`[入口 ${url} 390px] 読み物の頁には出る`, seen(s, lg), JSON.stringify(s));
    await p.close();
  }
  for (const url of ['/', '/en', '/zh', '/contact', '/en/contact', '/zh-contact', '/sell-form', '/company', '/transfer', '/sourcing', '/investors', '/market-data', '/newsroom']) {
    if (![url, url + '.html', url + '/index.html'].some((f) => { try { return fs.statSync(path.join(ROOT, f)).isFile(); } catch { return false; } }) && url !== '/') continue;   // 倉に無い頁は見ない
    const p = await page({ w: 390, h: 700, mobile: true });
    await p.S('Page.navigate', { url: BASE + url }); for (let i = 0; i < 40; i++) { await sleep(250); try { if (await p.eval(`document.readyState === 'complete'`)) break; } catch { /* まだ */ } } await sleep(400);
    ok(`[入口 ${url}] 読み物でない頁には出さない（HTML にも書かない）`, await p.eval(`!document.querySelector('.scix-hl, .has-hl, [data-placement="headerlink"]')`));
    await p.close();
  }
  for (const [lg, url] of [['ja', '/column-jcstar'], ['en', '/en/column-jcstar'], ['zh', '/zh-column-jcstar']]) {
    const p = await page({ w: 390, h: 780, mobile: true, touch: true }); await p.go(BASE + url);
    const clean = await p.eval(`document.querySelector('.scix-hl').getAttribute('href')`);
    const r = await p.eval(`(() => { const ev = []; window.gtag = function (a, b, c) { if (a === 'event') ev.push([b, c.placement || c.nav_group || '', c.src_mark || '', c.from_path || '', c.link_path || '']); };
      const a = document.querySelector('.scix-hl'); document.addEventListener('click', (e) => { if (e.target.closest && e.target.closest('.scix-hl')) e.preventDefault(); });
      a.dispatchEvent(new MouseEvent('mousedown', { bubbles: true })); a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); return { ev, href: a.getAttribute('href') }; })()`);
    ok(`[入口 ${lg}] 押すと market_click が1回（placement=headerlink・src=${WORD[lg][2]}・どの頁から押したか）・リンクの印は押す直前に付く`,
      clean === WORD[lg][1] && r.href === WORD[lg][1] + '?src=' + WORD[lg][2] && JSON.stringify(r.ev) === JSON.stringify([['market_click', 'headerlink', WORD[lg][2], url, lg === 'ja' ? '/' : '/en']]), JSON.stringify([clean, r]));
    await openMenu(p); await sleep(500);
    ok(`[入口 ${lg}] メニューを開くと、入口はメニューの下に隠れる（三本線は押せる）`, await p.eval(`(() => { const c = (e) => { const b = e.getBoundingClientRect(); return document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); }; const a = document.querySelector('.scix-hl'), g = document.getElementById('scix-header-burger'); return !a.contains(c(a)) && g.contains(c(g)); })()`));
    await p.close();
  }
}

// ---- 2c. 三本線の押せる所は 44×44（見た目は 28×20・隣の国旗や「売り案件」に重ならない）・英字の Google の字が届かない時も、英語の広い帯で札がログインの印の下に潜らない（2026-12-27） ----
for (const url of ['/', '/en', '/zh', '/column-jcstar', '/en/column-jcstar']) for (const w of [320, 359, 360, 390, 768, 1100]) {
  const p = await page({ w, h: 700, mobile: w < 500 }); await p.go(BASE + url);
  const m = await p.eval(`(() => { const b = document.getElementById('scix-header-burger'), q = b.getBoundingClientRect(), hit = (x, y) => { const e = document.elementFromPoint(x, y); return !!e && b.contains(e); };
    let l = q.left, r = q.right, t = q.top, d = q.bottom; const y = q.top + 10, x = q.left + 14; while (hit(l - .5, y)) l -= .5; while (hit(r + .5, y)) r += .5; while (hit(x, t - .5)) t -= .5; while (hit(x, d + .5)) d += .5;
    const n = [...document.querySelectorAll('.scix-lang a, .scix-hl')].filter((e) => e.getClientRects().length).map((e) => e.getBoundingClientRect().right); return { w: r - l, h: d - t, look: q.width + 'x' + q.height, gap: l - Math.max(...n) }; })()`);
  ok(`[三本線 ${url} ${w}px] 押せる所 44×44・見た目 28×20・隣に重ならない`, m.w >= 43.5 && m.h >= 43.5 && m.look === '28x20' && m.gap >= 0, JSON.stringify(m));
  await p.close();
}
for (const url of ['/en', '/en/research', '/en/contact']) for (const signed of [false, true]) for (const w of [1101, 1200, 1280, 1360]) {
  const p = await page({ w, h: 700, signed }); await p.S('Network.enable'); await p.S('Network.setBlockedURLs', { urls: ['*fonts.googleapis.com*', '*fonts.gstatic.com*'] }); await p.go(BASE + url);
  const m = await p.eval(MEASURE); ok(`[字が届かない ${url} ${w}px ${signed ? 'ログイン中' : 'ログイン前'}] 並び・はみ出し・折れ`, m.bad.length === 0 && m.scrollW <= m.W, m.bad.join(' / '));
  await p.close();
}

// ---- 3. 市場リサーチの入口の頁（/research・/en/research）: 言葉の対・畳んだメニューは全部閉じて始まる・札の題が語の途中で折れない ----
{
  const PAIRS = [['/research', 'ja', { en: '/en/research' }], ['/en/research', 'en', { ja: '/research' }]];
  for (const [url, lg, want] of PAIRS) {
    const p = await page({ w: 1440 }); await p.go(BASE + url); const at = `[${url}] `;
    const hrefs = await p.eval(`(() => { const o = {}; document.querySelectorAll('.scix-lang a').forEach((a) => { o[a.getAttribute('hreflang')] = a.getAttribute('href'); }); return o; })()`);
    for (const [code, h] of Object.entries(want)) ok(at + `言葉の切り替え ${code} は対の頁（${h}）`, hrefs[code] === h, JSON.stringify(hrefs));
    ok(at + '言葉の切り替え 中文 は中国語のトップ（入口の頁は無い）', hrefs.zh === '/zh', JSON.stringify(hrefs));
    await p.close();
  }
  for (const [lg, url] of [['ja', '/research'], ['en', '/en/research']]) {   // 畳んだメニュー: この頁を含む札（市場リサーチ）も閉じて始まる
    const p = await page({ w: 375, h: 780, mobile: true, touch: true }); await p.go(BASE + url); await watch(p); const at = `[畳んだメニュー ${lg} ${url}] `;
    await openMenu(p);
    let st = await state(p); ok(at + '開いたとき、引き出しは全部閉じている', Object.values(st).every((v) => !v[0] && v[1] === 'false' && v[2] === 'none'), JSON.stringify(st));
    ok(at + '今の頁の札（市場リサーチ）は光っている', await p.eval(`!!document.querySelector('.scix-nav-dd[data-group=research] .scix-nav-dd-toggle.active')`));
    const r = await stillRect(p, '.scix-nav-dd[data-group=research] .scix-nav-dd-toggle'); await tapLink(p, r);
    st = await state(p); let dp = await p.eval('window.__dp'); ok(at + '1回目の押下で開く（頁は移らない）', st.research[0] && dp.length === 1 && dp[0].dp === true, JSON.stringify(st.research) + JSON.stringify(dp));
    await tapLink(p, r); dp = await p.eval('window.__dp'); ok(at + '2回目の押下で頁へ', dp.length === 1 && dp[0].dp === false, JSON.stringify(dp));
    await p.close();
  }
  for (const w of [320, 375, 768, 1000, 1280]) for (const url of ['/research', '/en/research']) {   // 札の題は、まとまりの途中で折れない（折れるのは「 」の所だけ）
    const p = await page({ w, h: 800, mobile: w < 500 }); await p.go(BASE + url);
    const bad = await p.eval(`(() => { const o = []; const lines = (el) => { const rg = document.createRange(); rg.selectNodeContents(el); return new Set([...rg.getClientRects()].filter((x) => x.width > 0).map((x) => Math.round(x.top / 4))).size; }; document.querySelectorAll('.rs-card b .nb').forEach((e) => { if (lines(e) > 1) o.push(e.textContent); }); return o; })()`);
    ok(`[${url} ${w}px] 札の題が語の途中で折れない`, bad.length === 0, bad.join(' / '));
    await p.close();
  }
}

// ---- 4. 下の帯（header.js の 8・2026-11-23）: 組み替わる・行き先は帯の中で1回・列の言葉は上の帯と食い違わない・1段目の並び・横に広がらない ----
// 列（header.js の 8 の COLS）は上の帯の定義（nav）と別の場所に手で写しているので、上の帯の言葉が変わったらここで落ちる（下の帯も直す）。
{
  const FT = `(() => {
    const ft = document.querySelector('footer.scix-ft'); if (!ft) return { built: false };
    const strip = (el) => { const c = el.cloneNode(true); c.querySelectorAll('.scix-en-tag, .scix-dd-caret').forEach((x) => x.remove()); return c.textContent.replace(/\\s+/g, ' ').trim(); };
    const hd = {}; document.querySelectorAll('header.scix-header .scix-header-nav a[href]').forEach((a) => { (hd[a.getAttribute('href')] = hd[a.getAttribute('href')] || []).push(strip(a)); });
    const hrefs = [...ft.querySelectorAll('a[href]')].filter((a) => !a.closest('.scix-ft-lang')).map((a) => a.getAttribute('href').replace(/\\/$/, ''));
    const cnt = {}; hrefs.forEach((h) => { cnt[h] = (cnt[h] || 0) + 1; });
    const mkTop = ft.querySelector('.scix-ft-mg-name').getAttribute('href').replace(/\\/$/, '');
    const dups = Object.entries(cnt).filter(([h, n]) => n > (h === mkTop ? 2 : 1)).map(([h, n]) => h + 'x' + n);
    const words = [];
    ft.querySelectorAll('.scix-ft-cols a[href]').forEach((a) => { const h = a.getAttribute('href'), fl = strip(a); if (hd[h] && !hd[h].some((hl) => hl.includes(fl) || fl.includes(hl))) words.push(h + ' 下:' + fl + ' 上:' + hd[h].join('/')); });
    const R = (s) => { const b = ft.querySelector(s).getBoundingClientRect(); return { l: b.left, r: b.right, t: b.top }; };
    const cols = ft.querySelector('.scix-ft-cols');
    const colMax = Math.max(...[...cols.querySelectorAll('.scix-ft-col')].map((c) => c.querySelectorAll('a[href]').length));
    const sellCol = cols.querySelector('.scix-ft-col.is-sell'); const sellFirst = sellCol && sellCol.querySelector('a[href]') ? strip(sellCol.querySelector('a[href]')) : '';
    return { built: true, W: innerWidth, sw: document.documentElement.scrollWidth, dups, words, colMax, sellFirst, rs: [...cols.querySelectorAll('.scix-ft-col.is-research .scix-ft-h')].map((h) => strip(h)), rsn: cols.querySelectorAll('.scix-ft-col.is-research .scix-ft-n').length, logo: R('.scix-ft-logo'), mg: R('.scix-ft-mg'), auth: R('.scix-ft-auth'),
      ncol: cols.querySelectorAll('.scix-ft-col').length, tracks: getComputedStyle(cols).gridTemplateColumns.split(' ').length };
  })()`;
  for (const [, url] of [['ja', '/column-aggregators-switching'], ['en', '/en'], ['zh', '/zh'], ['ja', '/fund']]) for (const w of [1440, 1280, 1101, 900, 768, 721, 390, 320]) {
    const p = await page({ w, h: 800, mobile: w < 500 }); await p.go(BASE + url);
    const m = await p.eval(FT); const at = `[下の帯 ${url} ${w}px] `;
    ok(at + '組み替わる', m.built);
    if (m.built) {
      ok(at + '頁が横に広がらない', m.sw <= m.W, `${m.sw}>${m.W}`);
      ok(at + '行き先は帯の中で1回（マーケットのトップだけ2回）', m.dups.length === 0, m.dups.join(' '));
      ok(at + '列の言葉は上の帯と食い違わない', m.words.length === 0, m.words.join(' / '));
      ok(at + '列ごとに4つまで（O16-72）', m.colMax <= 4, String(m.colMax));
      ok(at + '売上ラボと市場リサーチは別の小見出し（混ぜない）', m.rs.length === 2 && m.rsn === 2 && m.rs.join('|') === ({ '/en': 'Revenue Lab|Market Research', '/zh': '收益实验室|市场研究' }[url] || '売上ラボ|市場リサーチ'), m.rs.join('|'));
      if (url === '/column-aggregators-switching' || url === '/fund') ok(at + '売りたいの列の先頭は「蓄電所を出す（無料）」', m.sellFirst === '蓄電所を出す（無料）', m.sellFirst);
      if (w > 1100) ok(at + '格子は列の数と同じ（空いた列を残さない）', m.tracks === m.ncol, `${m.tracks}/${m.ncol}`);
      if (w > 720) {
        const pad = w <= 768 ? 16 : 24, right = m.W - pad;   // 下の帯の中身は画面いっぱい（上の帯の .scix-header-inner と同じ左右 24px・〜768px は本文と同じ 16px）
        ok(at + 'ロゴの左端は帯の左の余白（上の帯のロゴと同じ並び）', Math.abs(m.logo.l - pad) <= 2, `${m.logo.l} ${pad}`);
        ok(at + 'まとまりはロゴのすぐ右', m.mg.l > m.logo.r && m.mg.l - m.logo.r <= 32 && Math.abs(m.mg.t - m.logo.t) < 12, JSON.stringify([m.logo, m.mg]));
        ok(at + 'ログインの組は右端', Math.abs(m.auth.r - right) <= 2, `${m.auth.r} ${right}`);
        if (w >= 768) ok(at + '1段目は1行', Math.abs(m.auth.t - m.mg.t) < 12, JSON.stringify([m.mg, m.auth]));
      }
    }
    await p.close();
  }
}

// ---- 5. ログインの持ち越し（2026-11-23 中島「サイエンスのTOPに行くとログアウトする仕様はおかしい。ログインしたままにして。」） ----
// マーケットにログイン中（作り物の答え）なら: 上の帯・畳んだメニュー・下の帯が人の印＋ログアウトになり「ログイン」「無料で登録」が無い・人の印はリンクでない・名前は字のまま（HTML にしない）・
// 帯の寸法は今のまま（高さ 52px・重ならない・横に広がらない）・トップのカードに価格の段・「登録のあとに見られます」を出さない・頁の「無料登録」の誘いの字を替える。
// ログインしていない答えなら今のまま。印（localStorage）だけ残っている人は、答えでログインなしの形に戻る。
{
  const SIGNED = `(() => {
    const q = (s) => document.querySelector(s);
    const vis = (e) => !!e && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden' && e.getBoundingClientRect().width > 0;
    return { attr: document.documentElement.getAttribute('data-mkt-signed'), inN: document.querySelectorAll('.scix-auth.scix-in, .scix-auth-m.scix-in, .scix-ft-auth.scix-in').length,
      logins: document.querySelectorAll('.scix-login, .scix-reg, .scix-ft-login, .scix-ft-reg').length, meLinks: document.querySelectorAll('.scix-in a').length,
      name: (q('.scix-auth .scix-un') || {}).textContent || '', av: (q('.scix-auth .scix-av') || {}).textContent || '', nameHtml: (q('.scix-auth .scix-un') || {}).innerHTML || '',
      prices: document.querySelectorAll('#top-cards .sc-price:not(.wait)').length, waits: document.querySelectorAll('#top-cards .sc-price.wait').length, hmPr: vis(q('.hm-pr')),
      regText: [...document.querySelectorAll('a[href*="dealroom.scix.co.jp/register"], a[href*="dealroom.scix.co.jp/en/register"]')].map((a) => a.textContent).filter((t) => /無料登録|無料で登録|free registration|Register|Sign up|免费注册/.test(t)).length };
  })()`;
  const wait = async (p, expr, ms = 4000) => { for (let i = 0; i < ms / 100; i++) { if (await p.eval(expr)) return true; await sleep(100); } return false; };
  for (const [lg, url, top] of [['ja', '/', true], ['en', '/en', true], ['zh', '/zh', true], ['ja', '/column-eprx', false], ['ja', '/market-data', false]]) for (const w of [1440, 1360, 1200, 1101, 1024, 390]) {
    const p = await page({ w, h: 800, mobile: w < 500, signed: true }); await p.go(BASE + url);
    await wait(p, `document.documentElement.getAttribute('data-mkt-signed') === '1' && !!document.querySelector('footer .scix-ft-auth.scix-in')`);
    if (top) await wait(p, `document.querySelectorAll('#top-cards .sc-price:not(.wait)').length > 0`);
    const s = await p.eval(SIGNED), m = await p.eval(MEASURE); const at = `[ログイン中 ${lg} ${url} ${w}px] `;
    ok(at + '3か所がログイン中の形・「ログイン」「無料で登録」が無い', s.attr === '1' && s.inN === 3 && s.logins === 0, JSON.stringify(s));
    ok(at + '人の印はリンクでない・名前と頭文字は字のまま', s.meLinks === 0 && s.name === '試験 花子' && s.av === '試' && s.nameHtml === '試験 花子', JSON.stringify(s));
    ok(at + '帯の高さ（広い帯 44px・畳んだ形 52px）・頁が横に広がらない・並び', m.hdrH === (w > 1100 ? 44 : 52) && m.scrollW <= m.W && m.bad.length === 0, `${m.hdrH} ${m.scrollW}/${m.W} ${m.bad.join(' / ')}`);
    ok(at + '頁の「無料登録」の誘いの字が残らない', s.regText === 0, String(s.regText));
    if (top) ok(at + 'トップのカードに価格の段・仮置きが残らない・「登録のあと」を出さない', s.prices > 0 && s.waits === 0 && !s.hmPr, JSON.stringify(s));
    await p.close();
  }
  {   // ログインしていない答え: 今のまま
    const p = await page({ w: 1440, signed: false }); await p.go(BASE + '/'); await sleep(600);
    const s = await p.eval(SIGNED);
    ok('[ログインなし] 今のまま（ログイン・無料で登録・価格なし・「登録のあと」は見える）', !s.attr && s.inN === 0 && s.logins === 6 && s.prices === 0 && s.waits === 0 && s.hmPr, JSON.stringify(s));
    await p.close();
  }
  {   // 印だけ残っている人: 最初は「ログイン」を隠し、答え（signed:false）で戻る・印を消す
    const p = await page({ w: 1440, signed: false }); await p.go(BASE + '/'); await p.eval(`localStorage.setItem('scix.mkt.signed', '1')`); await p.go(BASE + '/'); await sleep(600);
    const s = await p.eval(SIGNED), left = await p.eval(`localStorage.getItem('scix.mkt.signed')`);
    ok('[印だけ] 答えでログインなしの形に戻り、仮置きも印も消える', !s.attr && s.logins === 6 && s.waits === 0 && s.hmPr && left === null, JSON.stringify(s) + left);
    await p.close();
  }
}

// ---- 6. 話題の帯の頁の対応（header.js の 7i の TOPIC_COL・2026-12-23） ----
// 税の連載 COLUMN 57 の頁には tax を渡す・前からの2つの話題（jcstar・balancing）はそのまま・連載でない税のコラムには渡さない。
// 英語と中国語は、はじめの2頁だけ見る（道から言葉の印を外す所は同じ）。30頁の全部で帯が出るか・中身・件数・置き場は selftest_earn_road.mjs が見る。
{
  const tax = fs.readdirSync(ROOT).filter((f) => /^column-bess-tax-[a-z-]+\.html$/.test(f)).map((f) => '/' + f.slice(0, -5));   // 頁を足したら TOPIC_COL にも足す（忘れるとここで落ちる）
  const CASES = [];
  tax.forEach((u, i) => { for (const [lang, url] of [['ja', u], ['en', '/en' + u], ['zh', '/zh-' + u.slice(1)]].slice(0, i < 2 ? 3 : 1)) CASES.push([url, { lang, page: 'topic', topic: 'tax' }]); });
  CASES.push(['/column-jcstar', { lang: 'ja', page: 'topic', topic: 'jcstar' }], ['/en/column-balancing-market', { lang: 'en', page: 'topic', topic: 'balancing' }]);
  CASES.push(['/column-investment-tax', null]);
  // 管区を選ぶ帯の頁（7i の AREA_COL・2026-12-24）: 話題は渡さない・/column-tax だけ「もう動いている物を出さない」の印を渡す
  CASES.push(['/column-tax', { lang: 'ja', page: 'col', topic: '', ahead: true }], ['/zh-column-tax', { lang: 'zh', page: 'col', topic: '', ahead: true }], ['/column-noise', { lang: 'ja', page: 'col', topic: '' }]);
  ok('[話題の頁] 税の連載は10頁ある', tax.length === 10, String(tax.length));
  const p = await page({ w: 1280 });
  for (const [url, want] of CASES) {
    await p.go(BASE + url);
    const got = await p.eval(`({ at: location.pathname, cfg: window.SCIX_EARN || null })`);
    ok(`[話題の頁 ${url}] ${want ? (want.topic || '管区の帯の印') + ' を渡す' : '渡さない'}`, got.at === url && JSON.stringify(got.cfg) === JSON.stringify(want), JSON.stringify(got));
  }
  await p.close();
}

try { ws.close(); } catch { /* 閉じ済み */ }
chrome.kill(); server.close(); await sleep(300); try { fs.rmSync(udir, { recursive: true, force: true }); } catch { /* 一時の置き場 */ }
console.log(`${pass}/${pass + fails.length} 通過`);
process.exit(fails.length ? 1 : 0);
