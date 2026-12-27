// 売上ラボの頁（8頁×日英中）を、本物の Chrome（ヘッドレス）で開いて確かめる試験（2026-12-27）。
// 部品（sim-earn.js・theme.css）だけ新しく頁が前の版のまま出ると、操作盤が1つも出ない。それを公開の前に止める。
//   node scripts/selftest_sim_pages.mjs        CHROME_BIN=/path/to/chrome …（Chrome が無ければ飛ばす） SHOTS=/dir … 画像も撮る
// 見ること: ①操作盤が出る（data-ready・9管区の棒・卸だけのボタンの小さい字） ②台本のエラーと、当社の台本の警告が0
//   ③台本が動く前の数（HTML に焼いた数）が、動いた後も同じ順で全部残る（図の中の額の字） ④どちらも research/earnings/data.json と同じ（最新の月・全部の市場）
//   ⑤部品が1つ無い頁でも、操作盤ごと消えない ⑥頁が読む sim.css・sim.js・sim-earn.js・sim-day.js の印（?v=）が、いまのファイルの中身と同じ
//   ⑦1280×590（小さいノートPC）で、条件の板が全部・答え・図が下へ動かさずに見え、市場を1つ切ると答えと図の額が動く ⑧「1日」の額が research/bess-day の元の数と同じ
//   ⑨スマホ（390×760）で横にはみ出さず、「条件を変える」で引き出しが開き、上40%に答えが残る ⑩台本が動かない時は、条件の板を出さず、焼いた図が残る
//   ⑪毎月の棒がいつも出て、どの入口から来ても、選んだ物（月・管区・市場・ネガポジ・見る額）が同じなら同じ画面
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { execFileSync, spawn } from 'node:child_process';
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
async function open(url, js, w = 1280, h = 900) {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const S = (m, p) => send(m, p, sessionId), logs = [];
  onEvent.set(sessionId, (m) => {
    if (m.method === 'Fetch.requestPaused') S('Fetch.failRequest', { requestId: m.params.requestId, errorReason: 'BlockedByClient' }).catch(() => {});
    if (m.method === 'Runtime.exceptionThrown') logs.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) logs.push(m.params.args.map((a) => a.value || a.description).join(' '));
  });
  await S('Fetch.enable', { patterns: [{ urlPattern: 'https://*' }] });   // 外へは出ない
  await S('Page.enable'); await S('Runtime.enable'); await S('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 700 });
  await S('Emulation.setScriptExecutionDisabled', { value: !js });
  await S('Page.navigate', { url: BASE + url });
  const ev = async (x) => { const r = await S('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result.value; };
  for (let i = 0; i < 60; i++) { await sleep(150); try { if (await ev(`document.readyState === 'complete' && location.href !== 'about:blank'`) && (!js || await ev(`[...document.querySelectorAll('[data-sim-tool],[data-sim-day]')].every((x) => x.dataset.ready)`))) break; } catch { /* まだ */ } }
  await sleep(js ? 500 : 100);
  return { ev, logs, async close(shot) { if (shot && process.env.SHOTS) { const r = await S('Page.captureScreenshot', { format: 'png' }); fs.mkdirSync(process.env.SHOTS, { recursive: true }); fs.writeFileSync(path.join(process.env.SHOTS, shot + '.png'), Buffer.from(r.data, 'base64')); } onEvent.delete(sessionId); await send('Target.closeTarget', { targetId }).catch(() => {}); } };
}

const SRC = JSON.parse(execFileSync('python3', ['-c', 'import sys,json;sys.path.insert(0,"scripts");import sim_earn as S;print(json.dumps({l:S.esc(S.W[l]["src"]) for l in S.W if S.credit(l) in S.W[l]["src"]}))'], { cwd: ROOT, encoding: 'utf8' }));
const sign = (f) => createHash('md5').update(fs.readFileSync(path.join(ROOT, f))).digest('hex').slice(0, 8);
const PG = ['', '-day', '-areas', '-markets', '-sources', '-build', '-actuals', '-skill'];
const LIST = [];
for (const [l, pre] of [['ja', '/'], ['en', '/en/'], ['zh', '/zh-']]) for (const p of PG) LIST.push([l, `${pre}column-bess-earnings${p}`]);
const todo = [...LIST], one = async ([l, url]) => {
  ok(`[${url}] 頁が在る`, fs.existsSync(path.join(ROOT, url + '.html')) || fs.existsSync(path.join(ROOT, url, 'index.html')));
  const a = await open(url, false), s0 = await a.ev(NUMS); await a.close();
  const b = await open(url, true), s1 = await b.ev(NUMS), at = `[${url}] `;
  ok(at + '台本のエラー・警告が0', b.logs.length === 0, b.logs.join(' / '));
  // 台本が後から足す字（読み上げの1行・下の帯）は在ってよい。焼いた額が、同じ順で全部残っているかを見る
  const df = s0.map((x) => { const y = s1.find((z) => z[0] === x[0])?.[1] || []; let k = 0; for (const v of y) if (v === x[1][k]) k++; return k === x[1].length ? '' : `${x[0]}: ${k}番目の ${x[1][k]} が動いた後に無い`; }).filter(Boolean);
  ok(at + '台本が動く前の図の額が、動いた後も同じ', s0.length > 0 && df.length === 0, df.join(' ｜ '));
  if (/research|earnings$/.test(url)) {
    const R = (await b.ev(`(() => { const r = document.querySelector('[data-sim-tool]'); if (!r) return null; const p = r.querySelector('.sim-bd'), w = r.querySelector('.sim-ws'); return { ready: r.dataset.ready, seen: !!p && p.offsetHeight > 100, v: [...r.querySelectorAll('.sim-row .v')].map((x) => x.textContent.trim()), sw: r.querySelectorAll('.sim-sw').length, ws: !!w }; })()`)) || {};
    ok(at + '操作盤が出る', R.ready === '1' && R.seen && R.sw === 5 && R.ws, JSON.stringify(R));
    const want = REV.map((v) => money(v, l));
    ok(at + '9管区の額が data.json と同じ（動いた後）', JSON.stringify(R.v) === JSON.stringify(want), JSON.stringify(R.v) + ' ≠ ' + JSON.stringify(want));
    const html = fs.readFileSync(fs.existsSync(path.join(ROOT, url + '.html')) ? path.join(ROOT, url + '.html') : path.join(ROOT, url, 'index.html'), 'utf8');
    ok(at + '9管区の額が HTML に焼いてある', want.every((x) => html.includes(x)));
    ok(at + '出典が、取引所の決まりの字（scripts/eprx_credit.py と同じ・部品の字がそのまま頁に在る）', SRC[l] && html.includes(SRC[l]), SRC[l]);
  }
  const src = fs.readFileSync(path.join(ROOT, url + '.html'), 'utf8'), used = [...src.matchAll(/(?:href|src)="\/(sim[\w-]*\.(?:css|js))(?:\?v=(\w+))?"/g)];
  ok(at + '印が、いまのファイルの中身と同じ', used.some((x) => x[1] === 'sim.css') && used.some((x) => x[1] === 'sim.js') && used.every((x) => x[2] === sign(x[1])), used.map((x) => x[0]).join(' '));
  await b.close(url.replace(/\//g, '_'));
};
await Promise.all(Array.from({ length: 4 }, async () => { while (todo.length) await one(todo.shift()); }));      // 4頁ずつ並べて開く（1つの Chrome の中）
{ const c = await open('/__cut/column-bess-earnings', true), r = await c.ev(`(() => { const r = document.querySelector('[data-sim-tool]'); return [r.dataset.ready, r.classList.contains('sim-js'), r.querySelectorAll('.sim-row .v').length]; })()`);
  ok('部品が1つ無い頁でも、操作盤が動く', r[0] === '1' && r[1] && r[2] === 9 && !c.logs.length, JSON.stringify(r) + c.logs.join('/')); await c.close(); }


// ⑦〜⑩ 画面の形
const BDL = JSON.parse(fs.readFileSync(path.join(ROOT, 'research/bess-day/index.json'), 'utf8')).last, BDM = JSON.parse(fs.readFileSync(path.join(ROOT, `research/bess-day/${BDL.slice(0, 7)}.json`), 'utf8'));
const dayMoney = (y, l) => { const t = Math.floor(Math.abs(y) / 1000 + 0.5 + 1e-9), s = y < 0 && t ? '−' : ''; return l === 'en' ? `${s}¥${t.toLocaleString('en-US')}k` : `${s}${Math.floor(t / 10).toLocaleString('en-US')}.${t % 10}${l === 'ja' ? '万円' : '万日元'}`; };
await Promise.all([['ja', '/'], ['en', '/en/'], ['zh', '/zh-']].map(async ([l, pre]) => {
  const u = pre + 'column-bess-earnings', at = `[${u}] `;
  { const c = await open(u, true, 1280, 590);
    const r = await c.ev(`(async () => { const q = (s) => document.querySelector(s), b = q('.sim-bd'), y = (e) => e.getBoundingClientRect(), v = () => [...document.querySelectorAll('.sim-row .v')].map((e) => e.textContent).join(); const o = { board: y(b).bottom <= innerHeight && b.scrollHeight <= b.clientHeight + 1, top: y(b).top > 40, ans: y(q('.sim-ans')).bottom < innerHeight, rows: [...document.querySelectorAll('.sim-row')].filter((e) => y(e).bottom <= innerHeight + 12).length, map: y(q('.sim-map')).bottom < innerHeight };
      const a0 = q('.sim-ans').textContent, v0 = v(); document.querySelectorAll('.sim-sw')[1].click(); await new Promise((r) => setTimeout(r, 500)); o.moved = a0 !== q('.sim-ans').textContent && v0 !== v(); o.y = scrollY; return o; })()`);
    ok(at + '1280×590 で、条件の板・答え・図が下へ動かさずに見え、市場を切ると動く', r.board && r.top && r.ans && r.map && r.rows === 9 && r.moved && r.y === 0, JSON.stringify(r)); await c.close(); }
  { const c = await open(u + '-day', true), a = BDM.days.at(-1).a, v = a.map((x) => x[2]), i = v.indexOf(Math.max(...v)), r = await c.ev(`[document.querySelector('[data-sim-day]').dataset.d, document.querySelector('[data-sim-day] .n strong').textContent, [...document.querySelectorAll('[data-sim-day] .sim-map .v')].map((e) => e.textContent), document.querySelectorAll('[data-sim-day] .sim-bd').length]`);
    ok(at + '「1日」の額が元の数と同じ', r[0] === BDL && r[1] === dayMoney(v[i], l) && JSON.stringify(r[2]) === JSON.stringify(v.map((x) => dayMoney(x, l))) && r[3] === 1, JSON.stringify(r));
    // 1か月をならべる: 右の棒の長さが、額と比例する（いちばん多い日が、いちばん長い）
    const g = await c.ev(`(async () => { document.querySelectorAll('[data-seg="mode"] button')[1].click(); await new Promise((r) => setTimeout(r, 200)); return [...document.querySelectorAll('.gb i')].map((e) => [e.querySelector('s').getBoundingClientRect().width, e.querySelector('s').getBoundingClientRect().right <= e.querySelector('b').getBoundingClientRect().left + 1]); })()`), dv = BDM.days.map((x) => Math.max(0, x.a[i][2])), mx = Math.max(...dv), mw = Math.max(...g.map((x) => x[0]));
    ok(at + '「1か月をならべる」の棒の長さが、額に比例する', g.length === dv.length && mw > 40 && g.every((x, k) => Math.abs(x[0] / mw - dv[k] / mx) < 0.02 && x[1]), JSON.stringify(g.map((x, k) => [(x[0] / mw).toFixed(2), (dv[k] / mx).toFixed(2), x[1]]))); await c.close(); }
  for (const p of ['', '-day', '-areas', '-sources']) {
    const c = await open(u + p, true, 390, 760), r = await c.ev(`(async () => { const q = (s) => document.querySelector(s), o = { over: document.documentElement.scrollWidth - innerWidth, shut: getComputedStyle(q('.sim-bd')).visibility }; const till = async (f) => { for (let i = 0; i < 60 && !f(); i++) await new Promise((r) => setTimeout(r, 50)); }, up = () => q('.sim-bd').getBoundingClientRect().bottom <= innerHeight + 1; q('.sim-dk').click(); await till(up); const t = q('.sim-bd').getBoundingClientRect().top, a = (q('.sim-ans') || q('.sim-res')).getBoundingClientRect(); o.open = getComputedStyle(q('.sim-bd')).visibility; o.top = t / innerHeight; o.ans = a.top >= 0 && a.top < t; q('.sim-x').click(); await till(() => getComputedStyle(q('.sim-bd')).visibility === 'hidden'); o.end = getComputedStyle(q('.sim-bd')).visibility; return o; })()`);
    ok(at + p + ' スマホの引き出し', r.over <= 0 && r.shut === 'hidden' && r.open === 'visible' && r.top >= 0.399 && r.ans && r.end === 'hidden' && !c.logs.length, JSON.stringify(r) + c.logs.join('/')); await c.close();
    const d = await open(u + p, false, 1280, 900), k = await d.ev(`[...document.querySelectorAll('.sim-bd,.sim-dk')].every((e) => !e.offsetHeight) && document.querySelector('.sim-res').offsetHeight > 200`); ok(at + p + ' 台本が動かない時は、板を出さず図が残る', k); await d.close();
  }
}));

// ⑪どの入口から来ても同じ画面（中島さん 2026-12-27「売上ラボのボタン、試算するのボタンを押した時画面違う。この毎月の棒グラフほしい」）
//   毎月の棒グラフは、管区を押していなくても出る（はじめは、いちばん多い管区）。管区を押した後は、メニューの「売上ラボ」からでも、上の札の「試算する」からでも、その管区のまま
{ const SEE = `(() => { const r = document.querySelector('[data-sim-tool]'), d = r.querySelector('.sim-detail'), s = r.__sim.state(); return { st: JSON.stringify(s), open: s.open, h: d.offsetHeight, bars: d.querySelectorAll('.sim-cols li').length, t: d.innerText, on: [...r.querySelectorAll('.sim-row')].findIndex((x) => x.classList.contains('on')), close: r.querySelectorAll('.sim-close').length }; })()`;
  await Promise.all([['ja', '/column-bess-earnings', '/column-bess-earnings-areas'], ['en', '/en/column-bess-earnings', '/en/column-bess-earnings-areas'], ['zh', '/zh-column-bess-earnings', '/zh-column-bess-earnings-areas']].map(async ([l, url, tab]) => {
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
    // 出す市場・ネガポジ・見る額も、札を行き来して消えない／「戻す」で、いちばん多い管区の棒を出したまま、はじめの形へ
    await p.ev(`document.querySelectorAll('.sim-sw')[1].click(); document.querySelectorAll('[data-seg="ng"] button')[1].click(); document.querySelectorAll('[data-seg="view"] button')[1].click()`); const c = await p.ev(SEE);
    await go(`location.href = '${tab}'`); await go(`location.href = '${url}'`); const d = await p.ev(SEE), dst = JSON.parse(d.st);
    ok(at + '市場・ネガポジ・見る額も、行き来して同じ画面', c.st === d.st && c.t === d.t && dst.m === '10111' && !dst.ng && dst.view === 1, c.st + ' ≠ ' + d.st);
    await go(`location.href = '${url}?ym=${LAST}&area=tokyo&m=11111'`); const e = JSON.parse((await p.ev(SEE)).st); ok(at + '写したリンクは、受け取った人が前に選んだ物より先', e.m === '11111' && e.ng && !e.view && e.open === 2, JSON.stringify(e));
    await p.ev(`document.querySelectorAll('.sim-sw')[1].click(); document.querySelector('.sim-reset').click()`); const f = await p.ev(SEE); ok(at + '「戻す」で、いちばん多い管区の棒が出たまま', f.open === top && f.bars === 12 && f.h > 100, JSON.stringify(f));
    ok(at + '閉じるボタンが残っていない・台本のエラー0', !a.close && !b.close && p.logs.length === 0, p.logs.join(' / '));
    await p.close();
  }));
}

ws.close(); srv.close();
console.log(bad.length ? `NG ${bad.length}／${n}` : `OK 売上ラボの頁 ${LIST.length} 本（${n} の確かめ・${LAST}）`);
process.exit(bad.length ? 1 : 0);
