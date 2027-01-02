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

const STAGES = ['land', 'build', 'built', 'running'];   // 渡し方の4つ（intake.js と同じ字）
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
let receiptAnswer = true;   // 受け口の「控えのメールが本人へ出たか」の答え（null＝欄が無い古い受け口）
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.json': 'application/json', '.jpg': 'image/jpeg', '.webp': 'image/webp' };
const server = http.createServer(async (req, res) => {
  const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (p === '/api/contact') {
    const body = []; for await (const c of req) body.push(c);
    posted.push(JSON.parse(Buffer.concat(body).toString('utf8')));
    res.writeHead(200, { 'content-type': 'application/json' }); return res.end(JSON.stringify({ ok: true, success: true, ...(receiptAnswer === null ? {} : { receipt: receiptAnswer }) }));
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
const chrome = spawn(chromeBin, ['--headless=new', '--disable-features=MacAppCodeSignClone', `--remote-debugging-port=${port}`, `--user-data-dir=${udir}`, '--no-first-run', '--use-mock-keychain', '--password-store=basic', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
closeWithMe(chrome, udir);
let wsUrl = '';
for (let i = 0; i < 80 && !wsUrl; i++) { await sleep(250); try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { /* まだ */ } }
if (!wsUrl) { chrome.kill(); server.close(); console.error('Chrome の口が開かない'); process.exit(1); }
const ws = new WebSocket(wsUrl); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let seq = 0; const waiting = new Map(); let onPaused = null;
let nameEffect = { ratio: null };   // 社名のある蓄電所が何倍見られているかの口（/api/name-effect）の作り物の答え
ws.onmessage = (ev) => { const m = JSON.parse(ev.data); if (m.id && waiting.has(m.id)) { const { res, rej } = waiting.get(m.id); waiting.delete(m.id); m.error ? rej(new Error(m.error.message)) : res(m.result); } else if (m.method === 'Fetch.requestPaused' && onPaused) onPaused(m.params); };
const send = (method, params = {}, sessionId) => new Promise((res, rej) => { const id = ++seq; waiting.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, sessionId })); setTimeout(() => { if (waiting.has(id)) { waiting.delete(id); rej(new Error('timeout ' + method)); } }, 60000); });

const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
const S = (m, p) => send(m, p, sessionId);
onPaused = (p) => {
  const u = new URL(p.request.url), id = p.requestId;
  if (u.pathname === '/js/scix-uploader.js') return S('Fetch.fulfillRequest', { requestId: id, responseCode: 200, responseHeaders: [{ name: 'Content-Type', value: 'text/javascript; charset=utf-8' }], body: Buffer.from(UPLOADER).toString('base64') }).catch(() => {});
  if (u.pathname === '/api/name-effect') return S('Fetch.fulfillRequest', { requestId: id, responseCode: 200, responseHeaders: [{ name: 'Content-Type', value: 'application/json' }, { name: 'Access-Control-Allow-Origin', value: '*' }], body: Buffer.from(JSON.stringify(nameEffect)).toString('base64') }).catch(() => {});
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

// ---- 0. 欄の中で Enter を押しただけでは送らない（2026-12-30・入力の途中で送られた、という声）。送信のボタンでは送れる ----
for (const [url, form] of [['/contact', '#contactForm'], ['/en/contact', '#contactForm'], ['/zh-contact', '#contactForm'], ['/request', '#requestForm'], ['/en/request', '#requestForm'], ['/zh-request', '#requestForm'], ['/sourcing', '#sellForm'], ['/fund', '#invForm']]) {
  await size(1280, false); await go(url); const at = `[${url} Enter] `, was = posted.length;
  await evalJs(`(() => { const f = document.querySelector('${form}'); window.__sub = 0; f.addEventListener('submit', (e) => { window.__sub++; e.preventDefault(); e.stopImmediatePropagation(); }, true);
    f.querySelectorAll('[required]').forEach((e) => { if (e.type === 'radio' || e.type === 'checkbox') e.checked = true; else if (e.tagName === 'SELECT') e.selectedIndex = 1; else e.value = e.type === 'email' ? 'a@example.com' : 'テスト'; });
    const i = [...f.querySelectorAll('input')].find((e) => /^(text|email|tel)$/.test(e.type) && e.offsetParent); i.focus(); })()`);
  for (const type of ['rawKeyDown', 'char', 'keyUp']) await S('Input.dispatchKeyEvent', { type, key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, ...(type === 'char' ? { text: '\r' } : {}) });
  await sleep(150);
  ok(at + '欄の Enter では送らない', await evalJs('window.__sub') === 0 && posted.length === was, String(await evalJs('window.__sub')));
  await evalJs(`document.querySelector('${form} button[type=submit]').click()`); await sleep(100);
  ok(at + 'ボタンでは送れる', await evalJs(`window.__sub > 0 || !document.querySelector('${form}').checkValidity()`));
}
await evalJs('localStorage.clear(); sessionStorage.clear()');   // 入れた値の控えを、次の確かめに持ち込まない
if (process.env.ONLY_ENTER) { console.log(`${pass}/${all}`); chrome.kill(); server.close(); process.exit(pass === all ? 0 : 1); }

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
// ---- 1b. 載せる時の名前（2026-12-27）: 社名は付けるが初めの値・見本に会社名がその場で出る・付けない道・住所の選択肢は無い（yes を送る）・数の行は口の答えが使える時だけ・見本の札2枚から選ぶ ----
for (const [url, own, co, short] of [['/sourcing', '御社名', '株式会社みらい蓄電', 'みらい蓄電'], ['/en/contact?type=sell', 'Your company', 'Mirai Storage Co., Ltd.', 'Mirai Storage'], ['/zh-contact?type=sell', '贵公司名称', '未来储能有限公司', '未来储能']]) {
  await size(1280, false); const at = `[${url} 載せる名前] `;
  for (const [ratio, shows] of [[1.6, true], [null, false]]) {
    nameEffect = { ratio, n_named: 30, n_other: 100, from: '2026-12-22', to: '2026-12-27' }; await go(url); await sleep(300);
    const s = await evalJs(`(() => { const f = document.querySelector('[data-ik=show]'), q = (x) => f.querySelector(x); return { fx: q('[data-ik=nmfx]').getClientRects().length > 0, txt: q('[data-ik=nmfx]').textContent, co: q('[data-ik=nmco]').textContent, sc: q('[name=show_company]:checked').value, sa: q('[name=show_address]').value, radios: f.querySelectorAll('input[type=radio][name=show_company]').length, tax: (document.querySelector('[name=price_tax]:checked') || {}).value }; })()`);
    ok(at + `数の行は比がある時だけ・件数と期間は口の返事のまま（${ratio}）`, s.fx === shows && (!shows || (/1\.6/.test(s.txt) && /30\D+100/.test(s.txt) && /12\D+22/.test(s.txt) && /27/.test(s.txt))), JSON.stringify(s));
    ok(at + '初めは社名あり・住所は yes・見本の札は2枚・税抜が初めの値', s.sc === 'yes' && s.sa === 'yes' && s.radios === 2 && s.co === own && s.tax === '税抜', JSON.stringify(s));
  }
  const type = (v) => evalJs(`(() => { const c = document.querySelector('input[name=company]'); c.value = ${JSON.stringify(v)}; c.dispatchEvent(new Event('input', { bubbles: true })); return document.querySelector('[data-ik=nmco]').textContent; })()`);
  ok(at + '会社名が見本に出る（会社の形は外す）', (await type(co)) === short); ok(at + '「個人」は社名にしない', (await type('個人')) === own);
  const val = (b) => evalJs(`(() => { document.querySelector('input[name=show_company][value=${b}]').click(); return document.querySelector('[name=show_company]:checked').value; })()`);
  ok(at + '付けない道と戻す道', (await val('no')) === 'no' && (await shown('[data-ik=nmoff]')) && !(await shown('[data-ik=nmsee]')) && (await val('yes')) === 'yes' && !(await shown('[data-ik=nmoff]')) && (await shown('[data-ik=nmsee]')));
}
// ---- 1c. 渡し方（2026-12-27）: 「これから建てる」2つと「もう建っている」2つ。電力の手続きを選ぶ欄は建てる前の時だけ・建っている時は自動で入る ----
for (const url of ['/sourcing', '/en/contact?type=sell', '/zh-contact?type=sell']) {
  await size(1280, false); await go(url); const at = `[${url} 渡し方] `;
  const pick = (v) => evalJs(`(() => { document.querySelector('input[name=stage][value=${v}]').click(); const vis = (s) => { const e = document.querySelector(s); return !!e && e.getClientRects().length > 0; }; const f = new FormData(document.querySelector('form')); return { box: vis('[data-ik=gridbox]'), auto: vis('[data-ik=gridauto]'), sent: f.getAll('grid_stage').filter(Boolean) }; })()`);
  ok(at + '選ぶ札は4つ', (await evalJs(`[...document.querySelectorAll('input[name=stage]')].map((x) => x.value).join(',')`)) === STAGES.join(','));
  for (const v of STAGES) {
    const s = await pick(v), before = v === 'land' || v === 'build';
    ok(at + v + ': 電力の手続きは建てる前の時だけ選ぶ', s.box === before && s.auto === !before && s.sent.length === (before ? 0 : 1), JSON.stringify(s));
  }
}
// ---- 1d. 控え（2026-12-27）: 書きかけは次に開いた時に戻る・名前と連絡先は端末に残さない・「消して、初めから」で消える ----
for (const url of ['/sourcing', '/en/contact?intent=seller', '/zh-contact?intent=seller']) {
  await size(1280, false); await go(url); const at = `[${url} 控え] `;
  await evalJs(`(() => { for (const [n, v] of [['name', '試験太郎'], ['company', '試験会社'], ['email', 'taro@example.test'], ['phone', '09000000000'], ['price_man', '9876']]) { const e = document.querySelector('[name="' + n + '"]'); if (e) { e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); } } })()`);
  await sleep(900);
  const kept = await evalJs(`JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage)])`);
  ok(at + '名前と連絡先は端末に残さない', /9876/.test(kept) && !/試験太郎|試験会社|taro@example|09000000000/.test(kept), kept);
  await go(url);
  const back = await evalJs(`(() => { const v = (n) => (document.querySelector('[name="' + n + '"]') || {}).value; return { p: v('price_man'), n: v('name'), m: v('email'), c: v('company'), note: !!document.querySelector('.fk-back') }; })()`);
  ok(at + '次に開くと戻る（名前と連絡先は空）', back.p === '9876' && !back.n && !back.m && !back.c && back.note, JSON.stringify(back));
  await evalJs(`document.querySelector('.fk-back button').click()`); await sleep(1500);
  ok(at + '「消して、初めから」で消える', !/9876/.test(await evalJs(`JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage)])`)) && (await evalJs(`document.querySelector('[name=price_man]').value`)) === '');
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
// ---- 需給調整市場 参加済み: 市場に参加した年月を訊く（2026-12-28 中島「いつから需給調整市場に参加したかしりたい」）----
for (const [url, word] of [['/contact?type=sell', '市場に参加した年月'], ['/en/contact?type=sell', 'Month it joined the balancing market'], ['/zh-contact?type=sell', '参加市场的年月']]) {
  await size(1280, false); await go(url);
  const r = await evalJs(`(() => { const q = (s) => document.querySelector(s), pick = (v) => q('input[name=stage][value=' + v + ']').click(); pick('built'); q('[data-ik=yy]').value = String(new Date().getFullYear() - 2); q('[data-ik=mm]').value = '03'; pick('running');
    return { shown: !q('[data-ik=ym]').hidden, word: q('[data-ik=ymlabel]').textContent, req: q('[data-ik=yy]').required, kept: q('[data-ik=yy]').value + q('[data-ik=mm]').value, past: !q('[data-ik=yy] option[value="' + (new Date().getFullYear() - 2) + '"]').disabled }; })()`);
  ok(`[${url} 参加した月] 欄が出て必須・前の月は持ち越さない・過ぎた年を選べる`, r.shown && r.word === word && r.req && r.kept === '' && r.past, JSON.stringify(r));
}
// 価格の読み方（2026-12-30）: 「千万」「百万」と、円で書いた額も読む。読めない字は送る前に止める
await size(1280, false); await go('/sourcing');
{
  const r = await evalJs(`(() => { const e = document.querySelector('input[name=price_man]'); return ['1億2千万', '１億2,000万円', '5百万円', '1億2千5百万', '120,000,000円', '12,000', '万', '1億2千', '応相談'].map((v) => { e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); return e.checkValidity(); }); })()`);
  ok('価格: 読める字は通り、読めない字は止まる', JSON.stringify(r) === JSON.stringify([true, true, true, true, true, true, false, false, false]), JSON.stringify(r));
}
// ---- 3. 送る中身 ----
const fill = `(() => { const set = (n, v) => { const e = document.querySelector('[name="' + n + '"]'); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); };
  set('name', '試験'); set('company', '個人'); set('email', 'test@example.test'); set('price_man', '1億2千万');
  document.querySelector('input[name=price_tax][value="税込"]').click(); document.querySelector('input[name=stage][value=build]').click();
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
  ok(at + '中身の形', d.price_man === '12000' && d.price_tax === '税込' && d.stage === 'build' && d.stage_ym === '2027-06' && d.grid_stage === '本回答あり' && d.show_company === 'yes' && d.show_address === 'yes' && !('show_landowner' in d) && d.upload_batch === 'batch-test' && d.persona === 'seller' && /^W\d{4}-[0-9A-Z]{4}$/.test(d['受付番号'] || '') && !Object.keys(d).some((k) => /^want_|fiscal_month/.test(k)), JSON.stringify(d));
  ok(at + 'お礼の頁へ', at2 === thanks, at2);
  // 市場の入口を外すのは header.js（読み終わった後）。住所が替わっただけで測ると、混んだ Mac では外す前の HTML を読む＝読み終わりを待つ（2026-12-26）
  for (let i = 0; i < 60; i++) { try { if (await evalJs(`document.readyState === 'complete' && !!document.querySelector('header.scix-header')`)) break; } catch { /* まだ */ } await sleep(200); }
  await sleep(800); await noMarket(at + 'お礼の頁: ');
  ok(at + 'お礼の頁に、送った物と同じ受付番号と宛先が出る', await evalJs(`document.body.innerText.includes(${JSON.stringify(d['受付番号'] || '無し')}) && document.body.innerText.includes('test@example.test')`));
  // 控えのメール（2026-12-28）: 出た時だけ「お送りしました」と書く。出なかった・欄の無い時は「お送りしていません」のまま
  const zl = url.startsWith('/en') ? 'en' : url.startsWith('/zh') ? 'zh' : 'ja', SENT = { ja: '控えを、ご記入のメールアドレスにお送りしました', en: 'We have emailed a copy of your submission', zh: '我们已将受理回执发送到您填写的邮箱' }[zl], NOT = { ja: '自動メールはお送りしていません', en: 'We do not send an automatic', zh: '我们不会自动发送' }[zl];
  ok(at + '控えのメールの言葉', d._lang === zl, String(d._lang));
  const has = (w) => evalJs(`document.body.innerText.includes(${JSON.stringify(w)})`);
  ok(at + 'お礼の頁: 控えを送ったと出る', await has(SENT) && !(await has(NOT)));
  await evalJs(`sessionStorage.setItem('scix_receipt', JSON.stringify({ no: 'W1228-ABCD', rows: [], files: 0, mail: false }))`); await go(thanks);
  ok(at + 'お礼の頁: 控えが出なかった時は、送ったと書かない', await has(NOT) && !(await has(SENT)));
}
// ---- 3b. 英語・中国語の「Sell」「出售」は、「売りたい」が選ばれた問い合わせへ（2026-12-27） ----
for (const [url, word, to] of [['/en', 'Sell', '/en/contact?intent=seller'], ['/zh', '出售', '/zh-contact?intent=seller']]) {
  await size(1280, false); await go(url);
  // 上の帯の札は引き出しの印（▾）が付くので、印を外した字で比べる
  const hrefs = await evalJs(`[...document.querySelectorAll('header.scix-header a, footer.scix-footer a')].filter((a) => a.textContent.replace('▾', '').trim() === ${JSON.stringify(word)}).map((a) => a.getAttribute('href'))`);
  ok(`[${url}] ${word} の行き先`, hrefs.length >= 2 && hrefs.every((h) => h === to), JSON.stringify(hrefs));
  const menu = await evalJs(`[...document.querySelectorAll('header.scix-header .scix-nav-dd[data-group=sell] .scix-nav-dd-menu a')].map((a) => a.getAttribute('href'))`);
  ok(`[${url}] ${word} の引き出しは買主のリクエストと査定の2つ`, menu.length === 2 && menu[0] === 'https://dealroom.scix.co.jp/en/needs' && menu[1] === to, JSON.stringify(menu));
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
