// リリースから来た人を、題の話の章へ着ける部品（/release-land.js・header.js の 7k）を、本物の Chrome（ヘッドレス）で確かめる試験（2027-01-01）。
// 外へは出ない（手元で配信して読むだけ）。
//   node scripts/selftest_release_land.mjs     （合わなければ 1）
//   CHROME_BIN=/path/to/chrome node …          （Chrome が無ければ飛ばす）
// 見ること:
//  ・読む頁: 印（utm_campaign=prtimes-…）のある訪問と、コラムの頁（日・英・中）だけ。ほかの頁では読まない
//  ・ふつうのコラム: 頭に着き、1行も章の札も出ず、終わりだけが短い。#sources・#numbers では開いてから着く。COLUMN 56 の「数字の扱い」はそのまま
//  ・着く所: 表の章へ寄り、上の帯（52px）に隠れず、上に1行が1つだけ出る。# があれば # が先。#series と、表に無い名前では寄せない
//  ・海外の頁: 章が全部「押すと開く」札になり、開いているのは1章めと着いた章だけ。目次・図への # は、閉じた章を開いてから着く。全部開くボタン
//  ・本文の字が、前と後で1字も減らない（動かすだけ・消さない）。頁は横に広がらない。英語の頁に日本語の字を足さない
//  ・「数字の扱い」「出典」は頭だけ。押すと全部出る。取引所（EPRX）の出典の行と免責の区画は、いつも見える
//  ・読む人が先に動かした後は、頁を動かさない。足した物の中に、外への案内（リンク）が無い
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { closeWithMe } from './_chrome_guard.mjs';

const ROOT = path.resolve(import.meta.dirname, '..');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const bin = [process.env.CHROME_BIN, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].filter(Boolean).find((x) => fs.existsSync(x));
if (!bin) { console.log('SKIP: Chrome が見つからない（CHROME_BIN で指す）'); process.exit(0); }
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  for (const c of [p + '.html', p, path.join(p, 'index.html')]) {
    const f = path.join(ROOT, c);
    if (f.startsWith(ROOT) && fs.existsSync(f) && fs.statSync(f).isFile()) { res.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); return fs.createReadStream(f).pipe(res); }
  }
  res.writeHead(404); res.end('not found');
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const BASE = `http://127.0.0.1:${server.address().port}`;
const port = 9300 + Math.floor(Math.random() * 400), udir = fs.mkdtempSync(path.join(os.tmpdir(), 'scix-land-test-'));
const chrome = spawn(bin, ['--headless=new', '--disable-features=MacAppCodeSignClone', `--remote-debugging-port=${port}`, `--user-data-dir=${udir}`, '--no-first-run', '--use-mock-keychain', '--password-store=basic', 'about:blank'], { stdio: 'ignore' });
closeWithMe(chrome, udir);
let wsUrl = '';
for (let i = 0; i < 80 && !wsUrl; i++) { await sleep(250); try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { /* まだ */ } }
if (!wsUrl) { console.error('Chrome の口が開かない'); process.exit(1); }
const ws = new WebSocket(wsUrl); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let seq = 0; const waiting = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data), w = m.id && waiting.get(m.id); if (w) { waiting.delete(m.id); m.error ? w.rej(new Error(m.error.message)) : w.res(m.result); } };
const send = (method, params = {}, sessionId) => new Promise((res, rej) => { const id = ++seq; waiting.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, sessionId })); });

async function open(url, { w = 375, h = 812, before = '' } = {}) {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' }), { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const S = (m, p) => send(m, p, sessionId);
  await S('Network.enable'); await S('Network.setBlockedURLs', { urls: ['https://*'] }); await S('Page.enable'); await S('Runtime.enable');
  await S('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 600 });
  if (before) await S('Page.addScriptToEvaluateOnNewDocument', { source: before });
  await S('Page.navigate', { url: BASE + url });
  const ev = async (x) => { const r = await S('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
  for (let i = 0; i < 60; i++) { await sleep(150); try { if (await ev(`document.readyState === 'complete' && !!document.querySelector('.scix-header')`)) break; } catch { /* まだ */ } }
  await sleep(750);
  return { ev, close: () => send('Target.closeTarget', { targetId }).catch(() => {}) };
}
let pass = 0; const fails = [];
const ok = (name, c, x = '') => { if (c) pass++; else { fails.push(name); console.log('FAIL', name, typeof x === 'string' ? x : JSON.stringify(x)); } };
const ST = `(() => { const l = document.querySelectorAll('.rl-here'), v = (e) => !!e && e.getClientRects().length > 0, ch = [...document.querySelectorAll('details.rl-ch')];
  return { js: !!document.querySelector('script[src="/release-land.js"]'), lines: l.length, top: l[0] ? Math.round(l[0].getBoundingClientRect().top) : null, head: Math.round(document.querySelector('.scix-header').getBoundingClientRect().bottom), y: Math.round(scrollY),
    next: l[0] && l[0].nextElementSibling ? (l[0].nextElementSibling.id || (l[0].nextElementSibling.querySelector('h2') || {}).id || '') : '', ch: ch.length, open: ch.filter((d) => d.open).map((d) => d.querySelector('h2').id),
    added: [...document.querySelectorAll('.rl-here,.rl-btn')].map((e) => e.textContent).join('|'), out: [...document.querySelectorAll('.rl-here a,.rl-btn a')].filter((a) => a.getAttribute('href') !== '#').length,
    wide: document.documentElement.scrollWidth - innerWidth, clip: !!document.querySelector('.rl-clip'), rest: document.querySelectorAll('ul.rl-few > li.rl-rest').length, credit: [...document.querySelectorAll('[data-eprx-credit]')].every(v), terms: !document.getElementById('eprx-terms') || v(document.getElementById('eprx-terms').closest('.eprx-terms-w') || document.getElementById('eprx-terms')), H: document.documentElement.scrollHeight }; })()`;
// 本文の字が1字も減っていないか（部品が足した物を除いて、元の HTML とくらべる）
const SAME = `(async () => { const d = new DOMParser().parseFromString(await (await fetch(location.pathname + '.html')).text(), 'text/html'), n = (r) => { const b = r.querySelector('.article-body').cloneNode(true); b.querySelectorAll('.rl-here,.rl-btn,script,style,.scix-strip,section.ear').forEach((x) => x.remove()); return b.textContent.replace(/\\s+/g, ''); }; const a = n(d), b = n(document); return { a: a.length, b: b.length, in: a.slice(0, a.length - 800) === b.slice(0, a.length - 800) }; })()`;
const U = '?utm_source=press_release&utm_medium=pr&utm_campaign=';

await Promise.all([
  (async () => {   // 読まない頁
    for (const u of ['/knowledge', '/qa', '/market-data' + U + 'li_press_x']) { const p = await open(u), s = await p.ev(ST); ok('読まない ' + u, !s.js && !s.lines && !s.ch && !s.clip, s); await p.close(); }
    for (const u of ['/column-balancing-market', '/en/column-balancing-market', '/zh-column-balancing-market']) {      // ふつうのコラム
      const p = await open(u), s = await p.ev(ST), t = await p.ev(SAME);
      ok(u + ' 終わりだけ短い', s.js && !s.lines && !s.ch && s.y === 0 && s.clip && s.rest > 2 && s.credit && s.terms && s.wide <= 0, s); ok(u + ' 字が減らない', t.in, t);
      await p.close();
    }
    for (const h of ['#sources', '#numbers']) { const p = await open('/column-balancing-market' + h), s = await p.ev(ST); ok('開いてから着く ' + h, (h === '#sources' ? s.rest === 0 && s.clip : !s.clip && s.rest > 2) && s.y > 3000, s); await p.close(); }
    const k = await open('/column-bess-earnings-day'), ks = await k.ev(ST); ok('COLUMN 56 の数字の扱いはそのまま', !ks.clip && ks.credit && ks.terms, ks); await k.close();
  })(),
  (async () => {   // 海外の頁（日・英・中）・印なし
    for (const u of ['/column-world-bess', '/en/column-world-bess', '/zh-column-world-bess']) {
      const p = await open(u), s = await p.ev(ST), t = await p.ev(SAME);
      ok(u + ' 章が札になる', s.js && s.ch >= 18 && s.open.join() === 's1', s.open); ok(u + ' 1行は出ず、頭に着く', s.lines === 0 && s.y === 0, s);
      ok(u + ' 横に広がらない', s.wide <= 0, s.wide); ok(u + ' 字が減らない', t.in && t.a > 20000, t); ok(u + ' 終わりが短い', s.clip && s.rest > 50 && s.H < 21000, s);
      if (u.startsWith('/en/')) ok('英語に日本語を足さない', !/[\u3040-\u30ff\u3400-\u9fff]/.test(s.added), s.added);
      await p.ev(`document.querySelector('.wb-toc a[href="#s9"]').click()`); await sleep(400);
      const a = await p.ev(`({ y: Math.round(document.getElementById('s9').getBoundingClientRect().top), open: document.getElementById('s9').closest('details').open })`);
      ok(u + ' 目次から着く', a.open && a.y > 50 && a.y < 200, a);
      await p.ev(`location.hash = '#fig-18'`); await sleep(400);
      const f = await p.ev(`({ y: Math.round(document.getElementById('fig-18').getBoundingClientRect().top), h: document.getElementById('fig-18').getBoundingClientRect().height })`);
      ok(u + ' 図へ着く', f.h > 100 && f.y > 50 && f.y < 200, f);
      await p.ev(`[...document.querySelectorAll('.rl-btn')].forEach((b) => b.click())`);
      const z = await p.ev(ST); ok(u + ' 全部開く', z.open.length === z.ch && !z.clip && z.rest === 0 && await p.ev(`[...document.querySelectorAll('.rl-btn')].every((b) => b.hidden)`), z);
      await p.close();
    }
  })(),
  (async () => {   // 着く所
    for (const [u, id, w] of [['/column-world-bess' + U + 'prtimes-selftest', 's6', 375], ['/column-world-bess' + U + 'prtimes-selftest', 's6', 1280], ['/en/column-world-bess' + U + 'prtimes-selftest', 's6', 375], ['/column-world-bess' + U + 'prtimes-none#s16-1', 's16-1', 375], ['/column-price-by-area' + U + 'prtimes-selftest', 's6', 375]]) {
      const p = await open(u, { w, h: w < 600 ? 812 : 800 }), s = await p.ev(ST);
      ok(`${u} ${w}: ${id} に着く`, s.lines === 1 && s.next === id && s.top > s.head && s.top < 190 && s.y > 300, s); ok(`${u} ${w}: 横・案内・出典`, s.wide <= 0 && s.out === 0 && s.credit && s.terms, s);
      if (s.ch) ok(`${u} ${w}: 開いているのは1章めと着いた章`, s.open.length === 2 && s.open[1] === (id === 's16-1' ? 's16' : id), s.open);
      await p.close();
    }
    // 連載の一覧（#series）へのリンクは、海外の本の全部に入っている: 箱の頭（連載の名前）が、上の帯の裏に隠れない（2027-01-01）
    await Promise.all(['/column-world-bess', '/en/column-world-bess', '/zh-column-world-bess'].flatMap((u) => [375, 1280].map(async (w) => {
      const p = await open(u + '?utm_source=press_release#series', { w, h: 800 }), s = await p.ev(`(() => { const b = document.getElementById('series').getBoundingClientRect(), h = document.querySelector('.scix-header').getBoundingClientRect(); return { top: Math.round(b.top), head: Math.round(h.bottom) }; })()`);
      ok('#series の頭が帯に隠れない ' + u + ' ' + w, s.top >= s.head + 8 && s.top < s.head + 90, s); await p.close();
    })));
    for (const u of ['/column-world-bess' + U + 'prtimes-selftest#series', '/column-price-by-area' + U + 'prtimes-none']) { const p = await open(u), s = await p.ev(ST); ok('寄せない ' + u, s.lines === 0 && s.credit && s.terms && (u.includes('#') ? s.y < 6000 : s.y === 0), s); await p.close(); }
    // 頁の字が届いている途中で指が触れた（部品が動く前）・着いた後に自分で戻した
    const q = await open('/column-world-bess' + U + 'prtimes-selftest', { before: `new MutationObserver(() => { if (window.SCIX_LAND && !window.__t) { window.__t = 1; dispatchEvent(new Event('touchstart')); } }).observe(document, { childList: true, subtree: true });` });
    const q1 = await q.ev(`({ y: scrollY, t: window.__t, lines: document.querySelectorAll('.rl-here').length })`); ok('先に触れた人は動かさない', q1.lines === 1 && (!q1.t || q1.y < 80), q1); await q.close();
    const r = await open('/column-world-bess' + U + 'prtimes-selftest');
    await r.ev(`dispatchEvent(new Event('wheel')); scrollTo(0, 50)`); await sleep(700); ok('着いた後に戻した人は動かさない', await r.ev('scrollY') < 80, String(await r.ev('scrollY'))); await r.close();
  })(),
]);
console.log(`${pass}/${pass + fails.length} 通過`);
server.close(); process.exit(fails.length ? 1 : 0);
