#!/usr/bin/env node
// 問い合わせ頁（日・英・中）と売却査定の頁の試験: 用件は3つ・売る方の欄は「売りたい」の時だけ・資料の箱はどの用件でも・
// 資料を頼む売る方へ渡す住所（/sell-form・?type=sell・#sell・売る方の送信後の頁）に当社の市場の名前と行き先が無い・送る中身の形。
// 上げる部品（別の住所の scix-uploader.js）と受け口（/api/contact）は作り物に差し替える（本物の口は通さない）。
//   node scripts/selftest_seller_form.mjs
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

let pass = 0, all = 0;
const ok = (name, cond, extra = '') => { all++; if (cond) pass++; else console.log('FAIL', name, extra); };

// ---- 作り物の上げる部品（本物と同じ呼び方） ----
const UPLOADER = `window.ScixUploader = { mount: function (host, o) {
  host.innerHTML = '<div class="scxu-want">want</div><div class="scxu-box">box ' + o.lang + '</div>';
  return { batch: function () { return 'batch-test'; }, pending: function () { return false; }, files: function () { return []; },
    whenDone: function () { return Promise.resolve({ batch: 'batch-test', done: 0, failed: 0 }); }, setStage: function (s) { window.__stage = s; }, setEntry: function () {} };
} };`;

// ---- 手元の配信（cleanUrls つき）と作り物の受け口 ----
const posted = [];
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.json': 'application/json', '.jpg': 'image/jpeg', '.webp': 'image/webp' };
const server = http.createServer(async (req, res) => {
  const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (p === '/api/contact') {
    const body = []; for await (const c of req) body.push(c);
    posted.push(JSON.parse(Buffer.concat(body).toString('utf8')));
    res.writeHead(200, { 'content-type': 'application/json' }); return res.end('{"ok":true,"success":true}');
  }
  const q = p === '/sell-form' ? '/sourcing' : p;   // vercel.json の rewrites と同じ（/sell-form は /sourcing と同じ1枚を開く）
  for (const c of [q, q + '.html', path.join(q, 'index.html')]) {
    const f = path.join(ROOT, c);
    if (f.startsWith(ROOT) && fs.existsSync(f) && fs.statSync(f).isFile()) { res.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-store' }); return fs.createReadStream(f).pipe(res); }
  }
  res.writeHead(404); res.end('not found');
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const BASE = `http://127.0.0.1:${server.address().port}`;

const port = 9300 + Math.floor(Math.random() * 500);
const udir = fs.mkdtempSync(path.join(os.tmpdir(), 'scix-seller-test-'));
const chrome = spawn(chromeBin, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${udir}`, '--no-first-run', '--use-mock-keychain', '--password-store=basic', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
closeWithMe(chrome, udir);
let wsUrl = '';
for (let i = 0; i < 80 && !wsUrl; i++) { await sleep(250); try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { /* まだ */ } }
if (!wsUrl) { chrome.kill(); server.close(); console.error('Chrome の口が開かない'); process.exit(1); }
const ws = new WebSocket(wsUrl); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let seq = 0; const waiting = new Map(); let onPaused = null;
ws.onmessage = (ev) => { const m = JSON.parse(ev.data); if (m.id && waiting.has(m.id)) { const { res, rej } = waiting.get(m.id); waiting.delete(m.id); m.error ? rej(new Error(m.error.message)) : res(m.result); } else if (m.method === 'Fetch.requestPaused' && onPaused) onPaused(m.params); };
const send = (method, params = {}, sessionId) => new Promise((res, rej) => { const id = ++seq; waiting.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, sessionId })); setTimeout(() => { if (waiting.has(id)) { waiting.delete(id); rej(new Error('timeout ' + method)); } }, 60000); });

const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
const S = (m, p) => send(m, p, sessionId);
onPaused = (p) => {
  const u = new URL(p.request.url), id = p.requestId;
  if (u.pathname === '/js/scix-uploader.js') return S('Fetch.fulfillRequest', { requestId: id, responseCode: 200, responseHeaders: [{ name: 'Content-Type', value: 'text/javascript; charset=utf-8' }], body: Buffer.from(UPLOADER).toString('base64') }).catch(() => {});
  return S('Fetch.failRequest', { requestId: id, errorReason: 'BlockedByClient' }).catch(() => {});
};
await S('Fetch.enable', { patterns: [{ urlPattern: 'https://dealroom.scix.co.jp/*' }, { urlPattern: '*googletagmanager*' }, { urlPattern: '*licdn*' }] });
await S('Page.enable'); await S('Runtime.enable');
const evalJs = async (expr) => { const r = await S('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ' ' + (r.exceptionDetails.exception?.description || '')); return r.result.value; };
const size = (w, mobile) => S('Emulation.setDeviceMetricsOverride', { width: w, height: mobile ? 800 : 900, deviceScaleFactor: 1, mobile });
const go = async (url) => {
  await S('Page.navigate', { url: 'about:blank' }); await sleep(100);
  await S('Page.navigate', { url: BASE + url });
  for (let i = 0; i < 60; i++) { await sleep(200); try { if (await evalJs(`document.readyState === 'complete' && !!document.querySelector('header.scix-header')`)) break; } catch { /* まだ */ } }
  await sleep(700);
};
const shown = (sel) => evalJs(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); return !!(e && e.offsetParent !== null && e.getClientRects().length); })()`);
const MARKET = `(() => { const c = document.body.cloneNode(true); c.querySelectorAll('script,style').forEach((e) => e.remove());
  const w = /蓄電所マーケット|ベスマ|DealRoom|蓄电所市场|Chikudensho Market/gi;
  return { text: (document.body.innerText.match(w) || []).length, html: (c.outerHTML.match(w) || []).length, links: document.querySelectorAll('a[href*="dealroom"]').length }; })()`;
const noMarket = async (at) => { const m = await evalJs(MARKET); ok(at + '当社の市場の名前と行き先が無い', !m.text && !m.html && !m.links, JSON.stringify(m)); };

// ---- 1. 資料を頼む売る方へ渡す住所 ----
for (const url of ['/contact?type=sell', '/en/contact?type=sell', '/zh-contact?type=sell', '/contact#sell', '/sell-form']) {
  for (const [w, m] of [[1280, false], [375, true]]) {
    await size(w, m); await go(url); const at = `[${url} ${w}] `;
    ok(at + '売る方の欄と資料の箱が出る', await shown('input[name="price_man"]') && await shown('.scxu-box') && await shown('.scxu-want'));
    await noMarket(at);
    ok(at + '横にはみ出さない', await evalJs('document.documentElement.scrollWidth <= document.documentElement.clientWidth'));
    if (url !== '/sell-form') ok(at + '「売りたい」が選ばれている', await evalJs(`(document.querySelector('input[name=inquiry]:checked') || {}).dataset?.intent === 'seller'`));
  }
}
// 売る方の1枚を普通に開いた時（/sourcing）: 同じ欄と資料の箱・自分でマーケットに出す方への1行は出る
for (const [w, m] of [[1280, false], [375, true]]) {
  await size(w, m); await go('/sourcing'); const at = `[/sourcing ${w}] `;
  ok(at + '売る方の欄と資料の箱が出る', await shown('input[name="price_man"]') && await shown('.scxu-box') && await shown('.scxu-want'));
  ok(at + '横にはみ出さない', await evalJs('document.documentElement.scrollWidth <= document.documentElement.clientWidth'));
  ok(at + '自分で出す方への1行', await evalJs(`!!document.querySelector('#selfSell a[href*="dealroom.scix.co.jp"]')`));
}
// ---- 2. 普通の開き方: 用件は3つ・売る方の欄は出ない・資料の箱はどの用件でも ----
for (const url of ['/contact', '/en/contact', '/zh-contact']) {
  await size(1280, false); await go(url); const at = `[${url}] `;
  const intents = await evalJs(`[...document.querySelectorAll('input[name=inquiry]')].map((x) => x.dataset.intent).join(',')`);
  ok(at + '用件は3つ', intents === 'seller,buyer,other', intents);
  ok(at + '選ぶ前: 売る方の欄は出ず、資料の箱は出る', !(await shown('input[name="price_man"]')) && await shown('.scxu-box') && !(await shown('.scxu-want')));
  for (const it of ['buyer', 'other', 'seller']) {
    await evalJs(`document.querySelector('input[data-intent=${it}]').closest('.chip').click()`);
    const s = await shown('input[name="price_man"]'), b = await shown('.scxu-box');
    ok(at + it + ': 売る方の欄は売る時だけ・資料の箱は出る', s === (it === 'seller') && b);
  }
  ok(at + '上の帯の市場の入口は残る', await evalJs(`!!document.querySelector('.scix-mg')`));
}
// ---- 3. 送る中身 ----
const fill = `(() => { const set = (n, v) => { const e = document.querySelector('[name="' + n + '"]'); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); };
  set('name', '試験'); set('company', '個人'); set('email', 'test@example.test'); set('price_man', '１億2,000万円');
  document.querySelector('input[name=price_tax][value="税込"]').click(); document.querySelector('input[name=stage][value=built]').click();
  document.querySelector('select[name=grid_stage]').value = '本回答あり'; document.querySelector('[data-ik=yy]').value = '2027'; document.querySelector('[data-ik=mm]').value = '06';
  return document.querySelector('form').checkValidity(); })()`;
for (const [url, thanks] of [['/contact?type=sell', '/thanks?intent=seller'], ['/en/contact?type=sell', '/en/thanks?intent=seller'], ['/zh-contact?type=sell', '/zh-thanks?intent=seller'], ['/sell-form', '/thanks?intent=seller'], ['/sourcing', '/thanks?intent=seller']]) {
  await size(1280, false); await go(url); const at = `[${url} 送信] `;
  ok(at + '空のままは送れない', !(await evalJs(`document.querySelector('form').checkValidity()`)));
  ok(at + 'そろえば送れる形', await evalJs(fill));
  const before = posted.length;
  await evalJs(`document.querySelector('form button[type=submit]').click()`);
  let at2 = ''; for (let i = 0; i < 40; i++) { await sleep(250); try { at2 = await evalJs('location.pathname + location.search'); } catch { /* 移る途中 */ } if (at2 === thanks) break; }
  const d = posted[posted.length - 1] || {};
  ok(at + '受け口へ1回送る', posted.length === before + 1, String(posted.length - before));
  ok(at + '中身の形', d.price_man === '12000' && d.price_tax === '税込' && d.stage === 'built' && d.stage_ym === '2027-06' && d.grid_stage === '本回答あり' && d.show_company === 'yes' && !('show_landowner' in d) && d.upload_batch === 'batch-test' && d.persona === 'seller' && !Object.keys(d).some((k) => /^want_|fiscal_month/.test(k)), JSON.stringify(d));
  ok(at + 'お礼の頁へ', at2 === thanks, at2);
  // 市場の入口を外すのは header.js（読み終わった後）。住所が替わっただけで測ると、混んだ Mac では外す前の HTML を読む＝読み終わりを待つ（2026-12-26）
  for (let i = 0; i < 60; i++) { try { if (await evalJs(`document.readyState === 'complete' && !!document.querySelector('header.scix-header')`)) break; } catch { /* まだ */ } await sleep(200); }
  await sleep(800); await noMarket(at + 'お礼の頁: ');
}
// ---- 4. 古い欄が残っていない・回し先 ----
const sell = fs.readFileSync(path.join(ROOT, 'sourcing.html'), 'utf8');
ok('[sourcing] 古い欄と上限の字が無い', !/name="(case_count|sale_form|grid_stage|deposit_status|seller_role|other_broker|uploaded_files)"|15MB|手数料/.test(sell));
ok('[sourcing] 静的な HTML にも市場の名前と行き先が無い', !/蓄電所マーケット|ベスマ|DealRoom|href="https:\/\/dealroom/.test(sell));
const vercel = JSON.parse(fs.readFileSync(path.join(ROOT, 'vercel.json'), 'utf8'));
ok('[vercel.json] /sell-form は /sourcing と同じ1枚を開く（住所は変えない）', (vercel.rewrites || []).some((r) => r.source === '/sell-form' && r.destination === '/sourcing') && !vercel.redirects.some((r) => r.source === '/sell-form') && !fs.existsSync(path.join(ROOT, 'sell-form.html')));
ok('[vercel.json] /en/sell-form の回し先', (vercel.redirects.find((r) => r.source === '/en/sell-form') || {}).destination === '/en/contact?type=sell');

console.log(`${pass}/${all} 通過`);
chrome.kill(); server.close(); ws.close();
process.exit(pass === all ? 0 : 1);
