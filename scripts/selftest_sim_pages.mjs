// 売上ラボの頁（8頁×日英中）を、本物の Chrome（ヘッドレス）で開いて確かめる試験（2026-12-27）。
// 部品（sim-earn.js・theme.css）だけ新しく頁が前の版のまま出ると、操作盤が1つも出ない。それを公開の前に止める。
//   node scripts/selftest_sim_pages.mjs        CHROME_BIN=/path/to/chrome …（Chrome が無ければ飛ばす） SHOTS=/dir … 画像も撮る
// 見ること: ①操作盤が出る（data-ready・9管区の棒・卸だけのボタンの小さい字） ②台本のエラーと、当社の台本の警告が0
//   ③台本が動く前の数（HTML に焼いた数）が、動いた後も同じ順で全部残る（図の中の額の字） ④どちらも research/earnings/data.json と同じ（最新の月・全部の市場）
//   ⑤部品が1つ無い頁でも、操作盤ごと消えない ⑥頁が読む sim.css・sim.js・sim-earn.js・sim-day.js の印（?v=）が、いまのファイルの中身と同じ
//   ⑦1280×590（小さいノートPC）で、条件の板が全部・答え・図が下へ動かさずに見え、市場を1つ切ると答えと図の額が動く ⑧「1日」の額が research/bess-day の元の数と同じ
//   ⑨スマホ（390×760）で横にはみ出さず、「条件を変える」で引き出しが開き、上40%に答えが残る ⑩台本が動かない時は、条件の板を出さず、焼いた図が残る
//   ⑪どの入口から来ても同じ画面 ⑫「1日」の市場の入/切・ネガポジ・自分の値段の額が、research/bess-day/sim の元の数と全部の日で同じ ⑬「1日」の新しい板を実際に押して、額・住所・控えが替わる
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
// 分けて流す時: PART=pages（①〜⑥）・shape（⑦〜⑪）・day（⑫⑬）。何も付けなければ全部
const PART = (p) => !process.env.PART || process.env.PART === p;
const todo = PART('pages') ? [...LIST] : [], one = async ([l, url]) => {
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
if (PART('pages')) { const c = await open('/__cut/column-bess-earnings', true), r = await c.ev(`(() => { const r = document.querySelector('[data-sim-tool]'); return [r.dataset.ready, r.classList.contains('sim-js'), r.querySelectorAll('.sim-row .v').length]; })()`);
  ok('部品が1つ無い頁でも、操作盤が動く', r[0] === '1' && r[1] && r[2] === 9 && !c.logs.length, JSON.stringify(r) + c.logs.join('/')); await c.close(); }


// ⑦〜⑩ 画面の形
const BDL = JSON.parse(fs.readFileSync(path.join(ROOT, 'research/bess-day/index.json'), 'utf8')).last, BDM = JSON.parse(fs.readFileSync(path.join(ROOT, `research/bess-day/${BDL.slice(0, 7)}.json`), 'utf8'));
const dayMoney = (y, l) => { const t = Math.floor(Math.abs(y) / 1000 + 0.5 + 1e-9), s = y < 0 && t ? '−' : ''; return l === 'en' ? `${s}¥${t.toLocaleString('en-US')}k` : `${s}${Math.floor(t / 10).toLocaleString('en-US')}.${t % 10}${l === 'ja' ? '万円' : '万日元'}`; };
if (PART('shape')) await Promise.all([['ja', '/'], ['en', '/en/'], ['zh', '/zh-']].map(async ([l, pre]) => {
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
if (PART('shape')) { const SEE = `(() => { const r = document.querySelector('[data-sim-tool]'), d = r.querySelector('.sim-detail'), s = r.__sim.state(); return { st: JSON.stringify(s), open: s.open, h: d.offsetHeight, bars: d.querySelectorAll('.sim-cols li').length, t: d.innerText, on: [...r.querySelectorAll('.sim-row')].findIndex((x) => x.classList.contains('on')), close: r.querySelectorAll('.sim-close').length }; })()`;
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

// ⑫「1日」の数: 部品（/sim-day.js の kit）が出す額を、元のファイルから別に引いた額と、全部の月・日・管区・選び方で照らす（ブラウザは使わない）
const BD = path.join(ROOT, 'research/bess-day'), J = (f) => JSON.parse(fs.readFileSync(path.join(BD, f + '.json'), 'utf8')), IX = J('index'), SIX = J('sim/index');
ok('「1日」の月の並びと最後の日が、2つの置き場で同じ', JSON.stringify([IX.months, IX.last]) === JSON.stringify([SIX.months, SIX.last]), JSON.stringify([IX.last, SIX.last]));
const box = { exports: null }; new Function('module', 'document', fs.readFileSync(path.join(ROOT, 'sim-day.js'), 'utf8').replace("typeof document === 'undefined'", 'true'))(box);
const DC = Object.fromEntries([['ja', 'column-bess-earnings-day'], ['en', 'en/column-bess-earnings-day'], ['zh', 'zh-column-bess-earnings-day']].map(([l, f]) => [l, JSON.parse(fs.readFileSync(path.join(ROOT, f + '.html'), 'utf8').match(/<script type="application\/json" class="sim-text">(.*?)<\/script>/s)[1])]));
if (PART('day')) { const K = box.exports(DC.ja), C36 = '0123456789ABCDEFGHIJKL'; let cnt = 0, bidN = 0; const miss = [];
  for (const ym of IX.months) {
    const M = J(ym), S = J('sim/' + ym), B = J(`sim/${ym}-bid`), P = J(`sim/${ym}-jepx`);
    if (JSON.stringify(M.days.map((x) => x.d)) !== JSON.stringify(S.days.map((x) => x.d)) || B.days.length !== M.days.length || P.days.length !== M.days.length) miss.push(ym + ' 日の数');
    M.days.forEach((x, t) => x.a.forEach((y, a) => { const k = S.days[t].a[a], z = k.k[C36.indexOf(k.i[S.sets.indexOf('1111')])]; if (z[0] !== y[0] || JSON.stringify(z[1]) !== JSON.stringify(y[1]) || z[2] !== y[2]) miss.push(`${x.d} ${a} 全部の市場が、軽いファイルと違う`); }));
    for (let n = 0; n < 32; n++) for (const ng of [true, false]) {
      const m = n.toString(2).padStart(5, '0'), key = m.slice(0, 4), cap = m[4] === '1', V = K.conv(M, S, m, ng), z = S.sets_ng0.indexOf(key), q = !ng && z >= 0 ? 15 + z : S.sets.indexOf(key), sum = Array(9).fill(0);
      V.days.forEach((x, t) => x.a.forEach((y, a) => {
        const k = S.days[t].a[a], act = q < 0 ? null : k.k[C36.indexOf(k.i[q])], w = act ? (cap ? act[2] : act[3]) : cap ? S.cap_day[a] : 0; cnt++; sum[a] += y[2];
        if (y[2] !== w || y[0].length !== 48 || y[1].length !== 48 || (act && (y[0] !== act[0] || act[4].reduce((p, c) => p + c, 0) !== act[3])) || K.mix(V, t, a).reduce((p, c) => p + c.y, 0) !== w || (act && (K.mix(V, t, a)[1].y !== act[4][3] || K.mix(V, t, a)[0].y !== act[4][0] + act[4][1] + act[4][2])) || (cap && Math.abs(K.mix(V, t, a)[2].y - S.cap_day[a]) > 1)) miss.push(`${x.d} ${m} ${ng} ${a}: ${y[2]}≠${w}`);
      }));
      // 月の合計: 元は足してから1円に丸め、こちらは1日ずつ丸めた物を足す＝1日あたり0.5円までは丸めの差
      if (q >= 0) sum.forEach((v, a) => { if (Math.abs(v - S.sum[a][q] - (cap ? V.days.reduce((p, _, t) => p + S.days[t].a[a].k[C36.indexOf(S.days[t].a[a].i[q])][2] - S.days[t].a[a].k[C36.indexOf(S.days[t].a[a].i[q])][3], 0) : 0)) > V.days.length / 2) miss.push(`${ym} ${m} ${ng} ${a} 月の合計`); });
    }
    B.a.forEach((A, a) => A.forEach((X, q) => { for (let x = 1; x <= K.topOf(B, q); x++) { let s = 0, all = 0; B.days.forEach((d, t) => { const e = K.bidDay(B, t, a, q, x); bidN++; if (X.p[t] === null ? e.st !== 1 : x > d.top[q] ? e.st !== 2 : e.st !== 0 || e.y !== X.y[t][x - 1] || e.p !== X.p[t][x - 1]) miss.push(`${d.d} ${a} ${q} ${x}円`); if (!e.st) { s += e.y; all++; } });
      if (X.m && all === X.m.days && Math.abs(s - X.m.y[x - 1]) > all / 2) miss.push(`${ym} ${a} ${q} ${x}円 月の合計 ${s}≠${X.m.y[x - 1]}`); } }));
  }
  ok('「1日」の選び方ごとの額と、自分の値段の額が、元の数と同じ', cnt > 300000 && bidN > 500000 && !miss.length, miss.length + '件 ' + miss.slice(0, 4).join(' ｜ '));
  console.log(`⑫ 照らした数: 市場の選び方 ${cnt.toLocaleString()}・自分の値段 ${bidN.toLocaleString()}（${IX.months.length}か月）`);
  // 売り買いがマイナスの日の訳の1行: 「前の日の値段で同じ時間に売り買いしたら黒字」の日だけに出る。買う電気の倍率は、卸だけの日の額と値段から管区ごとに別に出す
  const PR = {}; for (const ym of IX.months) for (const d of J(`sim/${ym}-jepx`).days) PR[d.d] = d.a; const rr = Array.from({ length: 9 }, () => ({ C: [], D: [] })), W = [0, 0, 0], bad = [];
  for (const ym of IX.months) { const S = J('sim/' + ym), q = S.sets.indexOf('0001'); S.days.forEach((d) => d.a.forEach((t, a) => { const c = t.k[C36.indexOf(t.i[q])]; for (let k = 0; k < 48; k++) if (rr[a][c[0][k]] && PR[d.d][a][k] > 8) rr[a][c[0][k]].push(c[1][k] / PR[d.d][a][k]); })); }
  const mid = (v) => v.sort((x, y) => x - y)[v.length >> 1], RT = rr.map((x) => ({ C: mid(x.C), D: mid(x.D) }));
  for (const ym of IX.months) { const M = J(ym), S = J('sim/' + ym); for (const m of ['11111', '10011', '00011', '01011', '00111', '11011', '10111', '01111']) for (const ng of [true, false]) { const V = K.conv(M, S, m, ng); V.days.forEach((x, t) => x.a.forEach((y, a) => {
    const T0 = V.bk[t][a][3], d0 = new Date(Date.parse(x.d) - 864e5).toISOString().slice(0, 10), Y = PR[d0] ? PR[d0][a] : null, h = K.lossHTML(V, t, a, Y); if (T0 >= -500) { if (h) bad.push(`${x.d} ${a} ${m} 黒字なのに出る`); return; } W[0]++;
    let s = 0; if (Y) for (let k = 0; k < 48; k++) { const c = y[0][k]; s += c === 'D' ? Y[k] * RT[a].D : c === 'C' || /[a-e]/.test(c) ? Y[k] * RT[a].C : 0; } if (h) { W[1]++; if (!(s > 0)) bad.push(`${x.d} ${a} ${m} 前の日の値段でも赤字なのに出る`); } else if (s > 1500) bad.push(`${x.d} ${a} ${m} 出るはずが出ない ${Math.round(s)}`); else W[2]++; })); } }
  ok('売り買いがマイナスの日の訳は、当てが外れた日だけに出る', W[1] > 1000 && W[2] > 0 && !bad.length, `${W} ${bad.length}件 ${bad.slice(0, 3).join(' ｜ ')}`); console.log(`売り買いがマイナス ${W[0]}・訳を出す ${W[1]}・出さない ${W[2]}`);
  // 1日の棒の図: 0の線の下に空けるのは、その日に充電で払った分だけ（払っていない日に、下が空いて棒が小さくならない）・上はその月の最高まで
  const ng = []; let cn = 0; for (const ym of IX.months.slice(-3)) { const M = J(ym); M.days.forEach((x, t) => x.a.forEach((y, a) => { const h = K.chart(M, t, a), H = +h.match(/viewBox="0 0 480 ([\d.]+)"/)[1], z = +h.match(/class="z" d="M0 ([\d.]+)h/)[1], up = Math.max(1, ...M.days.map((d) => Math.max(...d.a[a][1]))), lo = Math.max(0, ...y[1].map((e) => -e)), w = Math.max(lo * 120 / (up + lo), 4); cn++; if (Math.abs(H - z - w) > 1) ng.push(`${x.d} ${a}: 下 ${(H - z).toFixed(1)}≠${w.toFixed(1)}`); })); }
  ok('1日の棒の図は、0の線の下をその日に払った分だけ空ける', cn > 300 && !ng.length, `${cn} ${ng.slice(0, 3).join(' ｜ ')}`); }

// ⑬「1日」の板を押す
if (PART('day')) await Promise.all([['ja', '/'], ['en', '/en/'], ['zh', '/zh-']].map(async ([l, pre]) => {
  const u = pre + 'column-bess-earnings-day', at = `[${u}] `, K = box.exports(DC[l]), ym = IX.last.slice(0, 7), M = J(ym), S = J('sim/' + ym), B = J(`sim/${ym}-bid`), t = M.days.length - 1;
  const p = await open(u, true, 1280, 590), W = 'await new Promise((r) => setTimeout(r, 60)); for (let i = 0; i < 60 && R.hasAttribute("aria-busy"); i++) await new Promise((r) => setTimeout(r, 50));';
  const act = (js) => p.ev(`(async () => { const R = document.querySelector('[data-sim-day]'), q = (s) => R.querySelector(s), qa = (s) => [...R.querySelectorAll(s)]; ${js}; ${W} const y = (e) => e && e.getBoundingClientRect(); return { s: R.__sim.state(), v: (q('.sim-ans .n strong') || {}).textContent, t: q('.sim-ans').innerText, b: y(q('.sim-bd')).bottom, c: y(q('.sim-ans')).bottom, g: (y(q('.dy-one:not([hidden]) .pl') || q('.dy-bid .gp')) || {}).top, h: innerHeight, url: location.href, u: R.__sim.url(), y: scrollY, o: document.documentElement.scrollWidth - innerWidth }; })()`);
  const val = (m, ng, a) => K.dayVal(K.conv(M, S, m, ng).days[t].a[a][2]);
  let r = await act(`q('.dy-a select').selectedIndex = 0; q('.dy-a select').dispatchEvent(new Event('change', { bubbles: true }))`);
  ok(at + '管区を選ぶ・板と答えと図が 1280×590 に入る', r.s.a === 0 && r.v === val('11111', true, 0) && r.b <= r.h && r.c < r.h && r.g < r.h - 150 && r.y === 0 && r.o <= 0, JSON.stringify(r));
  r = await act(`qa('.sim-sw')[2].click()`); ok(at + '市場を1つ切ると、その選び方の額', r.s.m === '11011' && r.v === val('11011', true, 0) && r.url === r.u && /m=11011/.test(r.url) && r.t.length > 30, JSON.stringify(r));
  r = await act(`qa('[data-seg="ng"] button')[1].click()`); ok(at + 'ネガポジをやらない', !r.s.ng && r.v === val('11011', false, 0) && /ng=0/.test(r.url), JSON.stringify(r)); const link = r.url;
  r = await act(`qa('.sim-sw')[4].click()`); ok(at + '容量市場を切る', r.v === val('11010', false, 0), JSON.stringify(r));
  r = await act(`qa('[data-seg="preset"] button')[2].click(); await new Promise((r) => setTimeout(r, 60)); qa('.sim-sw')[3].click()`); ok(at + '全部切ると、1つ以上入れてと出る', r.s.m === '00000' && !r.v && r.t.trim() === DC[l].nomk, JSON.stringify(r));
  r = await act(`q('.sim-reset').click()`); const v = M.days[t].a.map((x) => x[2]), top = v.indexOf(Math.max(...v)); ok(at + '戻す', r.s.m === '11111' && r.s.ng && r.s.a === top && r.v === val('11111', true, top), JSON.stringify(r));
  { let f = null; for (const mm of IX.months.slice().reverse()) { const N = J(mm); N.days.forEach((x) => x.a.forEach((y, a) => { if (!f && /[a-e]/.test(y[0])) f = [x.d, a, mm]; })); if (f) break; }
    if (f) { const Sx = J('sim/' + f[2]), k = Sx.days.find((x) => x.d === f[0]).a[f[1]], c4 = k.k['0123456789ABCDEFGHIJKL'.indexOf(k.i[Sx.sets.indexOf('1111')])][4], w4 = K.dayVal(c4[0] + c4[1] + c4[2]);
      const s4 = await p.ev(`(async () => { const R = document.querySelector('[data-sim-day]'); await R.__sim.go(${f[1]}, '${f[2]}', ${+f[0].slice(8)}); return R.querySelector('ul.ml').innerText; })()`); ok(at + '充電しながら待機した日の内訳で、待機の代金と電気の売り買いが分かれている', s4.includes(w4) && s4.includes(DC[l].mx[2]) && !s4.includes(DC[l].mx[1]), JSON.stringify([f, w4, s4])); await act(`q('.sim-reset').click()`); } }
  { const w = await open(`${u}?d=2026-12-26&a=kyushu&m=00010`, true); await sleep(400); const t1 = await w.ev(`document.querySelector('.sim-ans .w')?.innerText || ''`), t2 = await w.ev(`(async () => { await document.querySelector('[data-sim-day]').__sim.go(8, '2026-12', 1); await new Promise((r) => setTimeout(r, 500)); return document.querySelectorAll('.sim-ans .w').length; })()`); ok(at + '売り買いがマイナスの日に、訳が1行だけ出る', t1 === DC[l].loss && t2 <= 1, t1 + ' / ' + t2); await w.close(); }
  // 自分の値段
  r = await act(`qa('[data-seg="mode"] button')[2].click(); await new Promise((r) => setTimeout(r, 300)); q('.dy-a select').selectedIndex = 1; q('.dy-a select').dispatchEvent(new Event('change', { bubbles: true }))`);
  const X = B.a[1][0], bx = X.m ? X.m.b[0] : 5; ok(at + '自分の値段: はじめは、その月にいちばん多かった値段', r.s.mode === 2 && r.s.x === bx && r.v === (X.y[t] ? K.dayVal(X.y[t][bx - 1]) : '—') && r.b <= r.h && r.c < r.h && r.g < r.h - 150 && r.o <= 0, JSON.stringify(r));
  r = await act(`q('.dy-gx input').value = 3; q('.dy-gx input').dispatchEvent(new Event('input', { bubbles: true })); q('.dy-gx .pu').click()`); ok(at + 'つまみと＋で4円', r.s.x === 4 && r.v === (X.y[t] ? K.dayVal(X.y[t][3]) : '—') && /view=bid/.test(r.url) && /x=4/.test(r.url), JSON.stringify(r));
  r = await act(`{ const g = q('.dy-bid .gp'), b = g.getBoundingClientRect(); g.dispatchEvent(new MouseEvent('click', { bubbles: true, clientX: b.left + b.width * 6.5 / K0(), clientY: b.top + b.height * 1.5 / ${M.days.length} })); function K0() { return +q('.dy-gx input').max; } }`);
  ok(at + '表の1ますを押すと、その日とその値段', r.s.d === ym + '-02' && r.s.x === 7 && r.v === (X.y[1] ? K.dayVal(X.y[1][6]) : '—'), JSON.stringify(r));
  r = await act(`qa('[data-seg="kind"] button')[4].click(); await new Promise((r) => setTimeout(r, 60)); qa('[data-seg="by"] button')[1].click()`); ok(at + '商品と、色で見る物を替える', r.s.kind === '4' && r.s.by === 1 && r.s.x === (B.a[1][4].m ? B.a[1][4].m.b[0] : 5) && /k=4/.test(r.url) && /c=p/.test(r.url), JSON.stringify(r));
  const z = JSON.stringify(r.s), zu = r.url; ok(at + '台本のエラー0', p.logs.length === 0, p.logs.join(' / ')); await p.close();
  const w = await open(zu.replace(BASE, ''), true), ws1 = await w.ev(`JSON.stringify({ ...document.querySelector('[data-sim-day]').__sim.state(), slot: -1 })`); ok(at + '写したリンクで同じ画面（自分の値段）', ws1 === JSON.stringify({ ...JSON.parse(z), slot: -1 }), ws1 + ' ≠ ' + z);
  await w.ev(`location.href = ${JSON.stringify(link)}`); await sleep(900); for (let i = 0; i < 40; i++) { try { if (await w.ev(`document.querySelector('[data-sim-day]').dataset.ready === '1'`)) break; } catch { /* 移る途中 */ } await sleep(150); }
  const e = await w.ev(`[document.querySelector('.sim-ans .n strong').textContent, sessionStorage.getItem('scix-sim-m'), sessionStorage.getItem('scix-sim-ng')]`); ok(at + '写したリンクで同じ額・選んだ市場を「試算する」と同じ控えに覚える', e[0] === val('11011', false, 0) && e[1] === '11011' && e[2] === '0', JSON.stringify(e)); await w.close();
  // 上限が月の途中で下がった月（2026-03）と、取引の少ない日
  const M3 = J('sim/2026-03-bid'), low = M3.days.findIndex((d) => d.top[0] < K.topOf(M3, 0)), g = await open(`${u}?view=bid&d=${M3.days[low].d}&a=tokyo&k=1&x=${K.topOf(M3, 0)}`, true), gt = await g.ev(`document.querySelector('.sim-ans').innerText`); ok(at + 'その日の上限より高い値段では、申し込めないと出る', low > 0 && gt.includes('—') && gt.includes(K.yn(M3.days[low].top[0])), gt);
  let f = null; for (const m of IX.months.slice().reverse()) { const b = J(`sim/${m}-bid`); b.a.forEach((A, a) => A.forEach((Y, q) => Y.p.forEach((x, n) => { if (!f && x === null) f = [b.days[n].d, a, b.kinds[q][0]]; }))); if (f) break; }
  if (f) { await g.ev(`location.href = '${u}?view=bid&d=${f[0]}&a=${['hokkaido', 'tohoku', 'tokyo', 'chubu', 'hokuriku', 'kansai', 'chugoku', 'shikoku', 'kyushu'][f[1]]}&k=${f[2]}'`); await sleep(1200); const h = await g.ev(`[document.querySelector('.sim-ans').innerText, document.querySelectorAll('.dy-bid .ov em').length]`); ok(at + '取引が少ない日は、出していないと書く', h[0].includes('—') && h[1] > 0, JSON.stringify([f, h])); }
  ok(at + '台本のエラー0（2）', !g.logs.length, g.logs.join('/')); await g.close();
}));

ws.close(); srv.close();
console.log(bad.length ? `NG ${bad.length}／${n}` : `OK 売上ラボの頁 ${LIST.length} 本（${n} の確かめ・${LAST}）`);
process.exit(bad.length ? 1 : 0);
