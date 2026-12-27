// 売上ラボの頁（8頁×日英中）と /research/earnings（日英）を、本物の Chrome（ヘッドレス）で開いて確かめる試験（2026-12-27）。
// 部品（sim-earn.js・theme.css）だけ新しく頁が前の版のまま出ると、操作盤が1つも出ない。それを公開の前に止める。
//   node scripts/selftest_sim_pages.mjs        CHROME_BIN=/path/to/chrome …（Chrome が無ければ飛ばす） SHOTS=/dir … 画像も撮る
// 見ること: ①操作盤が出る（data-ready・9管区の棒・卸だけのボタンの小さい字） ②台本のエラーと、当社の台本の警告が0
//   ③台本が動く前の数（HTML に焼いた数）が、動いた後も同じ順で全部残る（図の中の額の字） ④どちらも research/earnings/data.json と同じ（最新の月・全部の市場）
//   ⑤部品が1つ無い頁でも、操作盤ごと消えない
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
const bad = []; let n = 0;
const ok = (name, c, more = '') => { n++; if (!c) { bad.push(name); console.log('NG', name, String(more).slice(0, 400)); } };

const D = JSON.parse(fs.readFileSync(path.join(ROOT, 'research/earnings/data.json'), 'utf8'));
const LAST = D.months.at(-1);
const rnd = (v) => Math.floor(v + 0.5);
const REV = D.data[LAST].map((r) => rnd(r.c['1111'].reduce((a, b) => a + b, 0) + r.cap));
const money = (v, l) => l === 'en' ? '¥' + (v / 100).toFixed(2) + 'M' : v.toLocaleString('en-US') + (l === 'ja' ? '万円' : '万日元');

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg' };
const srv = http.createServer((q, r) => {
  let u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') u = '/index.html';
  let cut = false; if (u.startsWith('/__cut')) { cut = true; u = u.slice(6); }
  let f = path.join(ROOT, u); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); if (!path.extname(f)) f += '.html';
  if (!f.startsWith(ROOT) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  let b = fs.readFileSync(f);
  if (cut) b = Buffer.from(b.toString('utf8').replace(/class="sim-ws"/g, 'class="x-gone"'));   // 頁だけ前の版の時のまね
  r.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(b);
});
await new Promise((r) => srv.listen(0, '127.0.0.1', r));
const BASE = `http://127.0.0.1:${srv.address().port}`;

const udir = fs.mkdtempSync(path.join(os.tmpdir(), 'simpages-'));
const chrome = spawn(chromeBin, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${udir}`, '--no-first-run', '--use-mock-keychain', '--password-store=basic', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
closeWithMe(chrome, udir);
let port = ''; for (let i = 0; i < 80 && !port; i++) { await sleep(250); try { port = fs.readFileSync(path.join(udir, 'DevToolsActivePort'), 'utf8').split('\n')[0]; } catch { /* まだ */ } }
const ws = new WebSocket((await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl);
await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let id = 0; const wait = new Map(), onEvent = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { const w = wait.get(m.id); wait.delete(m.id); m.error ? w[1](new Error(m.error.message)) : w[0](m.result); } else onEvent.get(m.sessionId)?.(m); };
const send = (method, params = {}, sessionId) => new Promise((a, b) => { wait.set(++id, [a, b]); ws.send(JSON.stringify({ id, method, params, sessionId })); });

// 図の中の額の字（部品ごと・出ている順）。台本が動く前と後で同じか比べる
const NUMS = `(() => { const o = []; document.querySelectorAll('figure, [data-sim-tool]').forEach((g, i) => { const t = []; const go = (e) => { for (const c of e.childNodes) { if (c.nodeType === 3) t.push(c.data); else if (c.nodeType === 1 && !/^(script|style|template)$/i.test(c.tagName)) go(c); } }; go(g);
  o.push([g.id || g.className || i, t.join(' ').match(/¥[\\d.,]+M|[−-]?[\\d,]+(?:\\.\\d+)?(?:万円|万日元)/g) || []]); }); return o; })()`;
async function open(url, js) {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const S = (m, p) => send(m, p, sessionId), logs = [];
  onEvent.set(sessionId, (m) => {
    if (m.method === 'Fetch.requestPaused') S('Fetch.failRequest', { requestId: m.params.requestId, errorReason: 'BlockedByClient' }).catch(() => {});
    if (m.method === 'Runtime.exceptionThrown') logs.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) logs.push(m.params.args.map((a) => a.value || a.description).join(' '));
  });
  await S('Fetch.enable', { patterns: [{ urlPattern: 'https://*' }] });   // 外へは出ない
  await S('Page.enable'); await S('Runtime.enable'); await S('Emulation.setDeviceMetricsOverride', { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
  await S('Emulation.setScriptExecutionDisabled', { value: !js });
  await S('Page.navigate', { url: BASE + url });
  const ev = async (x) => { const r = await S('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result.value; };
  for (let i = 0; i < 60; i++) { await sleep(150); try { if (await ev(`document.readyState === 'complete' && location.href !== 'about:blank'`) && (!js || await ev(`[...document.querySelectorAll('[data-sim-tool]')].every((x) => x.dataset.ready)`))) break; } catch { /* まだ */ } }
  await sleep(js ? 500 : 100);
  return { ev, logs, async close(shot) { if (shot && process.env.SHOTS) { const r = await S('Page.captureScreenshot', { format: 'png' }); fs.mkdirSync(process.env.SHOTS, { recursive: true }); fs.writeFileSync(path.join(process.env.SHOTS, shot + '.png'), Buffer.from(r.data, 'base64')); } onEvent.delete(sessionId); await send('Target.closeTarget', { targetId }).catch(() => {}); } };
}

const PG = ['', '-day', '-areas', '-markets', '-sources', '-build', '-actuals', '-skill'];
const LIST = [];
for (const [l, pre] of [['ja', '/'], ['en', '/en/'], ['zh', '/zh-']]) for (const p of PG) LIST.push([l, `${pre}column-bess-earnings${p}`]);
for (const [l, url] of LIST) {
  ok(`[${url}] 頁が在る`, fs.existsSync(path.join(ROOT, url + '.html')) || fs.existsSync(path.join(ROOT, url, 'index.html')));
  const a = await open(url, false), s0 = await a.ev(NUMS); await a.close();
  const b = await open(url, true), s1 = await b.ev(NUMS), at = `[${url}] `;
  ok(at + '台本のエラー・警告が0', b.logs.length === 0, b.logs.join(' / '));
  // 台本が後から足す字（読み上げの1行・下の帯）は在ってよい。焼いた額が、同じ順で全部残っているかを見る
  const df = s0.map((x) => { const y = s1.find((z) => z[0] === x[0])?.[1] || []; let k = 0; for (const v of y) if (v === x[1][k]) k++; return k === x[1].length ? '' : `${x[0]}: ${k}番目の ${x[1][k]} が動いた後に無い`; }).filter(Boolean);
  ok(at + '台本が動く前の図の額が、動いた後も同じ', s0.length > 0 && df.length === 0, df.join(' ｜ '));
  if (/research|earnings$/.test(url)) {
    const R = (await b.ev(`(() => { const r = document.querySelector('[data-sim-tool]'); if (!r) return null; const p = r.querySelector('.sim-panel'), w = r.querySelector('.sim-ws'); return { ready: r.dataset.ready, seen: !!p && p.offsetHeight > 100, v: [...r.querySelectorAll('.sim-row .v')].map((x) => x.textContent.trim()), sw: r.querySelectorAll('.sim-sw').length, ws: !!w }; })()`)) || {};
    ok(at + '操作盤が出る', R.ready === '1' && R.seen && R.sw === 5 && R.ws, JSON.stringify(R));
    const want = REV.map((v) => money(v, l));
    ok(at + '9管区の額が data.json と同じ（動いた後）', JSON.stringify(R.v) === JSON.stringify(want), JSON.stringify(R.v) + ' ≠ ' + JSON.stringify(want));
    const html = fs.readFileSync(fs.existsSync(path.join(ROOT, url + '.html')) ? path.join(ROOT, url + '.html') : path.join(ROOT, url, 'index.html'), 'utf8');
    ok(at + '9管区の額が HTML に焼いてある', want.every((x) => html.includes(x)));
  }
  await b.close(url.replace(/\//g, '_'));
}
{ const c = await open('/__cut/column-bess-earnings', true), r = await c.ev(`(() => { const r = document.querySelector('[data-sim-tool]'); return [r.dataset.ready, r.classList.contains('sim-js'), r.querySelectorAll('.sim-row .v').length]; })()`);
  ok('部品が1つ無い頁でも、操作盤が動く', r[0] === '1' && r[1] && r[2] === 9 && !c.logs.length, JSON.stringify(r) + c.logs.join('/')); await c.close(); }

// ⑥どの入口から来ても同じ画面（中島さん 2026-12-27「売上ラボのボタン、試算するのボタンを押した時画面違う。この毎月の棒グラフほしい」）
//   毎月の棒グラフは、管区を押していなくても出る（はじめは、いちばん多い管区）。管区を押した後は、メニューの「売上ラボ」からでも、上の札の「試算する」からでも、その管区のまま
{ const SEE = `(() => { const r = document.querySelector('[data-sim-tool]'), d = r.querySelector('.sim-detail'), s = r.__sim.state(); return { st: JSON.stringify(s), open: s.open, h: d.offsetHeight, bars: d.querySelectorAll('.sim-cols li').length, t: d.innerText, on: [...r.querySelectorAll('.sim-row')].findIndex((x) => x.classList.contains('on')), close: r.querySelectorAll('.sim-close').length }; })()`;
  for (const [l, url, tab] of [['ja', '/column-bess-earnings', '/column-bess-earnings-areas'], ['en', '/en/column-bess-earnings', '/en/column-bess-earnings-areas'], ['zh', '/zh-column-bess-earnings', '/zh-column-bess-earnings-areas']]) {
    const p = await open(url, true), at = `[${url}] `, s0 = await p.ev(SEE), top = REV.indexOf(Math.max(...REV));
    ok(at + '毎月の棒グラフが、押さなくても出ている', s0.h > 200 && s0.bars === 12 && s0.open === top && s0.on === top, JSON.stringify(s0));
    await p.ev(`document.querySelectorAll('.sim-row button')[8].click()`); const s1 = await p.ev(SEE);
    ok(at + '管区を押すと、その管区の棒に替わる', s1.open === 8 && s1.t !== s0.t && s1.bars === 12, JSON.stringify(s1));
    await p.ev(`document.querySelectorAll('.sim-row button')[8].click()`);
    ok(at + 'もう一度押しても消えない', (await p.ev(SEE)).t === s1.t);
    // 同じ窓のまま、別の札へ行き、2つの入口から戻る
    const go = async (js) => { await p.ev(js); await sleep(400); for (let i = 0; i < 60; i++) { try { if (await p.ev(`document.readyState === 'complete' && [...document.querySelectorAll('[data-sim-tool]')].every((x) => x.dataset.ready)`)) break; } catch { /* 移る途中 */ } await sleep(150); } await sleep(300); };
    await go(`location.href = '${tab}'`);
    const link = await p.ev(`(document.querySelector('a[data-sim-link][href*="column-bess-earnings?"]') || {}).href || ''`);
    ok(at + '「試算する」の道に、選んだ管区が付く', /area=kyushu/.test(link), link);
    await go(`location.href = ${JSON.stringify(link)}`); const a = await p.ev(SEE);
    await go(`location.href = '${tab}'`); await go(`location.href = '${url}'`); const b = await p.ev(SEE);
    ok(at + '「試算する」と「売上ラボ」で同じ画面', a.st === b.st && a.t === b.t && a.open === 8 && a.bars === 12, a.st + ' ≠ ' + b.st);
    ok(at + '閉じるボタンが残っていない・台本のエラー0', !a.close && !b.close && p.logs.length === 0, p.logs.join(' / '));
    await p.close();
  }
}

ws.close(); srv.close();
console.log(bad.length ? `NG ${bad.length}／${n}` : `OK 売上ラボの頁 ${LIST.length} 本（${n} の確かめ・${LAST}）`);
process.exit(bad.length ? 1 : 0);
