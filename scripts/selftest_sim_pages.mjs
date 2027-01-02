// 売上ラボの頁（8頁×日英中）を、本物の Chrome（ヘッドレス）で開いて確かめる試験（2026-12-27）。
// 部品（sim-earn.js・theme.css）だけ新しく頁が前の版のまま出ると、操作盤が1つも出ない。それを公開の前に止める。
//   node scripts/selftest_sim_pages.mjs        CHROME_BIN=/path/to/chrome …（Chrome が無ければ飛ばす） SHOTS=/dir … 画像も撮る
//   分けて流す: PART=pages（①〜④）・shape（⑤〜⑧）・day（⑨＝ブラウザは使わない）・step（⑩⑪・LG=ja で1つの言葉だけ）
// 見ること: ①部品が動く・台本のエラーと警告が0・部品が1つ無い頁でも動く ②台本が動く前の数（HTML に焼いた数）が動いた後も同じ順で残り、research/earnings/data.json（途中の月は research/bess-day/now.json）と同じ
//   ③頁が読む sim.css・sim.js・sim-earn.js・sim-day.js の印（?v=）が、いまのファイルの中身と同じ ④行き先のボタンは6つ
//   ⑤段①は 1366×700 と 1280×720 で下の1行まで見え、同じ額が2度出ない（地図と答えの同じ管区は除く） ⑥スマホ（390×760）は横にはみ出さず、答えと地図の上半分が最初の画面に入る
//   ⑦台本が動かない時も、焼いた図と一覧が残る ⑧目盛りはどの選び方でも動かず、棒の高さは額に比例する・選んだ物の額が元の数と同じ（でたらめな60通り）・住所・行き来・マーケットからの道で同じ画面になる
//   ⑨日ごとの部品が出す額が、research/bess-day/sim の元の数と全部の日で同じ・一覧と1日の図の目盛りはその月の中で動かない ⑩段②の一覧・開いた1日・自分の値段を実際に押す
//   ⑪段の行き来: 月の棒 → 毎日・地図のトップへ（どこからでも1回）・ブラウザの「戻る」・前の住所が全部開く・7つの幅で横にはみ出さない・替わるまでの時間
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
const ok = (name, c, more = '') => { n++; if (!c) { bad.push(name); console.log('NG', name, String(more).slice(0, 2500)); } };

const D = JSON.parse(fs.readFileSync(path.join(ROOT, 'research/earnings/data.json'), 'utf8'));
// 途中の月（まだ data.json に無い月）は now.json から。同じ月が両方に在れば data.json（sim-earn.js と同じ決まり）
const NF = path.join(ROOT, 'research/bess-day/now.json'), NOW = Object.fromEntries(Object.entries(fs.existsSync(NF) ? JSON.parse(fs.readFileSync(NF, 'utf8')).months : {}).filter(([m, x]) => !D.data[m] && x.days && x.rows?.length === 9));
const ROW = { ...D.data, ...Object.fromEntries(Object.entries(NOW).map(([m, x]) => [m, x.rows])) }, MS = Object.keys(ROW).sort(), LAST = MS.filter((m) => !NOW[m] || NOW[m].complete).at(-1), PT = MS.at(-1) !== LAST ? MS.at(-1) : '', WIN = 12 + (PT ? 1 : 0);
const rnd = (v) => Math.floor(v + 0.5);
const REV = ROW[LAST].map((r) => rnd(r.c['1111'].reduce((a, b) => a + b, 0) + r.cap));
const money = (v, l) => (v < 0 ? '−' : '') + (l === 'en' ? '¥' + (Math.abs(v) / 100).toFixed(2) + 'M' : Math.abs(v).toLocaleString('en-US') + (l === 'ja' ? '万円' : '万日元'));

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg' };
const srv = http.createServer((q, r) => {
  let u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') u = '/index.html';
  let cut = false; if (u.startsWith('/__cut')) { cut = true; u = u.slice(6); }
  let f = path.join(ROOT, u); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); if (!path.extname(f)) f += '.html';
  if (!f.startsWith(ROOT) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  let b = fs.readFileSync(f);
  if (cut) b = Buffer.from(b.toString('utf8').replace(/class="sim-prev m"/g, 'class="x-gone"'));   // 頁だけ前の版の時のまね
  r.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(b);
});
await new Promise((r) => srv.listen(0, '127.0.0.1', r));
const BASE = `http://127.0.0.1:${srv.address().port}`;

const udir = fs.mkdtempSync(path.join(os.tmpdir(), 'simpages-'));
const chrome = spawn(chromeBin, ['--headless=new', '--disable-features=MacAppCodeSignClone', '--remote-debugging-port=0', `--user-data-dir=${udir}`, '--no-first-run', '--use-mock-keychain', '--password-store=basic', '--disable-gpu', '--hide-scrollbars', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', 'about:blank']   /* 3つの言葉を同時に開くので、裏の札の時計を遅らせない（押してから替わるまでの時間が1秒に見えた 2027-01-01） */, { stdio: 'ignore' });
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
  const { targetId } = await send('Target.createTarget', { url: 'about:blank', newWindow: true });   // 札ごとに別の窓（同じ窓の裏の札は、絵も時計も止まる）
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
  for (let i = 0; i < 60; i++) { await sleep(150); try { if (await ev(`document.readyState === 'complete' && location.href !== 'about:blank'`) && (!js || await ev(`[...document.querySelectorAll('[data-sim-tool]')].every((x) => x.dataset.ready)`))) break; } catch { /* まだ */ } }
  await sleep(js ? 500 : 100);
  return { ev, logs, size: (w, h) => S('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 700 }), async close(shot) { if (shot && process.env.SHOTS) { const r = await S('Page.captureScreenshot', { format: 'png' }); fs.mkdirSync(process.env.SHOTS, { recursive: true }); fs.writeFileSync(path.join(process.env.SHOTS, shot + '.png'), Buffer.from(r.data, 'base64')); } onEvent.delete(sessionId); await send('Target.closeTarget', { targetId }).catch(() => {}); } };
}

const SRC = JSON.parse(execFileSync('python3', ['-c', 'import sys,json;sys.path.insert(0,"scripts");import sim_earn as S;print(json.dumps({l:S.esc(S.W[l]["src"]) for l in S.W if S.credit(l) in S.W[l]["src"]}))'], { cwd: ROOT, encoding: 'utf8' }));
const sign = (f) => createHash('md5').update(fs.readFileSync(path.join(ROOT, f))).digest('hex').slice(0, 8);
const PG = ['', '-day', '-areas', '-markets', '-sources', '-build', '-actuals', '-skill'];
const LIST = [];
for (const [l, pre] of [['ja', '/'], ['en', '/en/'], ['zh', '/zh-']]) for (const p of PG) LIST.push([l, `${pre}column-bess-earnings${p}`]);
const LG = (v) => v.filter((x) => !process.env.LG || x[0] === process.env.LG);      // LG=ja … 1つの言葉だけ
const PART = (p) => !process.env.PART || process.env.PART === p;
const todo = PART('pages') ? [...LIST] : [], one = async ([l, url]) => {
  ok(`[${url}] 頁が在る`, fs.existsSync(path.join(ROOT, url + '.html')) || fs.existsSync(path.join(ROOT, url, 'index.html')));
  const a = await open(url, false), s0 = await a.ev(NUMS); await a.close();
  const b = await open(url, true), s1 = await b.ev(NUMS), at = `[${url}] `;
  ok(at + '台本のエラー・警告が0', b.logs.length === 0, b.logs.join(' / '));
  // 台本が後から足す字（読み上げの1行・下の帯）は在ってよい。焼いた額が、同じ順で全部残っているかを見る
  const df = s0.map((x) => { const y = s1.find((z) => z[0] === x[0])?.[1] || []; let k = 0; for (const v of y) if (v === x[1][k]) k++; return k === x[1].length ? '' : `${x[0]}: ${k}番目の ${x[1][k]} が動いた後に無い`; }).filter(Boolean);
  ok(at + '台本が動く前の図の額が、動いた後も同じ', s0.length > 0 && df.length === 0, df.join(' ｜ '));
  const rail = await b.ev(`(() => { const a = [...document.querySelectorAll('nav.sim-rail a')], here = a.filter((x) => x.hasAttribute('aria-current')); return { h: a.map((x) => new URL(x.href).pathname), cur: here.map((x) => a.indexOf(x)), see: a.map((x) => !!x.offsetHeight), old: document.querySelectorAll('.sim-tabs,.sim-subs,.c56thumbs,.c56strip').length }; })()`);
  const root = url.replace(/earnings.*$/, 'earnings'), pk = PG.indexOf(url.slice(root.length));
  // 行き先は、どの頁からも6つ全部が、枠のあるボタンで見える（中島さん 2026-12-28「ちゃんと詳細も見られるのがめりっと。ボタンを配置して」「これが押せると気付けない」）。「計算の確かめ」の頁では、数式を選んだ見え方
  const go = ['', '-sources', '-areas', '-build', '-markets', '-skill'].map((x) => root + x), btn = await b.ev(`[...document.querySelectorAll('nav.sim-rail a')].every((e) => { const c = getComputedStyle(e); return parseFloat(c.borderTopWidth) >= 1 && c.borderTopStyle === 'solid' && c.backgroundColor !== 'rgba(0, 0, 0, 0)' && e.getBoundingClientRect().height >= 34; })`);
  ok(at + '行き先のボタン6つが、枠つきで全部見える（毎日の頁では、どれも押せる見え方）', JSON.stringify(rail.h) === JSON.stringify(go) && JSON.stringify(rail.cur) === JSON.stringify(url.endsWith('-day') ? [] : [go.indexOf(url.endsWith('-actuals') ? root + '-skill' : url)]) && rail.see.every(Boolean) && !rail.old && btn, JSON.stringify(rail) + btn);
  // 数か所の蓄電所（一次と卸だけ）の実際と、全部の市場の計算は比べられない（中島さん 2026-12-27「それを盛って７割というのおかしいいらないよ」）。下の1行のリンクは数式の頁へ
  { const h = await b.ev(`document.documentElement.textContent`), fl = await b.ev(`[...document.querySelectorAll('.sim-foot a')].map((x) => new URL(x.href).pathname)`); ok(at + '「実際は計算の約7割」を書かない・下の1行にリンクを置かない', !/計算の約7割|計算より2〜3割低|about 70% of (this|our|the sales)|20–30% less than our|计算的七成|低2〜3成/.test(h) && (pk > 1 || !fl.length), JSON.stringify(fl)); }
  // 「計算の確かめ」の図は、同じ市場（一次＋卸）の計算だけと並べる。割合は書かない（中島さん 2026-12-27）
  if (url.includes('-actuals')) { const f = await b.ev(`(() => { const g = document.getElementById('f56-aggr-months'); return { t: g ? g.textContent : '', p: document.querySelector('main, article, body').textContent }; })()`); ok(at + '確かめの図に全部の市場の計算を並べない・割合を書かない', f.t.length > 300 && !/全部の市場|all markets|全部市场/i.test(f.t) && !/[7-9]割(ほど|前後|弱)でした|around 90% for|about 70% for|约为七成/.test(f.p), f.t.slice(0, 80)); }
  // 計算の数式への大きい入口は、図の頁2つに1つずつ。中の式は、数式の頁に在る式と同じ（中島さん 2026-12-28「式をもっと目立たせて」）
  { const f = await b.ev(`[...document.querySelectorAll('a.sim-fx')].map((x) => [new URL(x.href).pathname, x.offsetHeight, x.querySelector('.go').offsetHeight])`), h0 = fs.readFileSync(path.join(ROOT, url + '.html'), 'utf8'), m = (h0.match(/<a class="sim-fx"[\s\S]*?(<math[\s\S]*?<\/math>)/) || [])[1] || '', sk = fs.readFileSync(path.join(ROOT, root + '-skill.html'), 'utf8');
    ok(at + '計算の数式への大きい入口（図の頁に1つ・式は数式の頁と同じ）', pk < 2 ? f.length === 1 && f[0][0] === root + '-skill' && f[0][1] >= 50 && f[0][2] >= 44 && m.length > 500 && sk.includes(m) : !f.length, JSON.stringify(f) + m.length);
    ok(at + '数式の頁だけに、計算の確かめへの道', (await b.ev(`document.querySelectorAll('.sim-chk a[href*="-actuals"]').length`)) === (url.endsWith('-skill') ? 1 : 0)); }
  if (pk === 0) {
    const R = (await b.ev(`(() => { const r = document.querySelector('[data-sim-tool]'); return { ready: r.dataset.ready, v: [...r.querySelectorAll('.sim-map .sim-l')].sort((x, y) => x.dataset.i - y.dataset.i).map((x) => x.querySelector('.v').textContent.trim()), sw: r.querySelectorAll('.sim-tg').length, ch: r.querySelectorAll('.sim-ch button').length, bars: r.querySelectorAll('.sim-cols li').length }; })()`)) || {};
    ok(at + '選ぶ所と図が動く', R.ready === '1' && R.sw === 9 && R.ch === 3 && R.bars === WIN, JSON.stringify(R));
    const want = REV.map((v) => money(v, l)), html = fs.readFileSync(path.join(ROOT, url + '.html'), 'utf8');
    ok(at + '9管区の額が data.json と同じ（動いた後）', JSON.stringify(R.v) === JSON.stringify(want), JSON.stringify(R.v) + ' ≠ ' + JSON.stringify(want));
    ok(at + '9管区の額が HTML に焼いてある', want.every((x) => html.includes(x)));
    ok(at + '充電しながらの待機に、ネガポジの名前が付く', { ja: '（ネガポジ）', en: '(nega-posi)', zh: '（负正交易）' }[l] && html.includes({ ja: '充電しながら待機も売る（ネガポジ）', en: 'Sell standby while charging (nega-posi)', zh: '充电时也出售待命（负正交易）' }[l]));
    ok(at + '出典が、取引所の決まりの字（scripts/eprx_credit.py と同じ・部品の字がそのまま頁に在る）', SRC[l] && html.includes(SRC[l]), SRC[l]);
  }
  const src = fs.readFileSync(path.join(ROOT, url + '.html'), 'utf8'), used = [...src.matchAll(/(?:href|src)="\/(sim[\w-]*\.(?:css|js))(?:\?v=(\w+))?"/g)];
  ok(at + '印が、いまのファイルの中身と同じ', used.some((x) => x[1] === 'sim.css') && used.some((x) => x[1] === 'sim.js') && used.every((x) => x[2] === sign(x[1])), used.map((x) => x[0]).join(' '));
  await b.close(url.replace(/\//g, '_'));
};
await Promise.all(Array.from({ length: 4 }, async () => { while (todo.length) await one(todo.shift()); }));      // 4頁ずつ並べて開く（1つの Chrome の中）
if (PART('pages')) { const c = await open('/__cut/column-bess-earnings', true), r = await c.ev(`(() => { const r = document.querySelector('[data-sim-tool]'); return [r.dataset.ready, r.querySelectorAll('.sim-map .v').length]; })()`);
  ok('部品が1つ無い頁でも、図が動く', r[0] === '1' && r[1] === 9 && !c.logs.length, JSON.stringify(r) + c.logs.join('/')); await c.close(); }

// ⑤〜⑦ 画面の形
const BDL = JSON.parse(fs.readFileSync(path.join(ROOT, 'research/bess-day/index.json'), 'utf8')).last, BDM = JSON.parse(fs.readFileSync(path.join(ROOT, `research/bess-day/${BDL.slice(0, 7)}.json`), 'utf8'));
if (PART('shape')) await Promise.all([['ja', '/'], ['en', '/en/'], ['zh', '/zh-']].map(async ([l, pre]) => {
  const u = pre + 'column-bess-earnings', at = `[${u}] `;
  for (const [w, h] of [[1366, 700], [1280, 720]]) { const c = await open(u, true, w, h);
    const r = await c.ev(`(async () => { const q = (s) => document.querySelector(s), y = (e) => e.getBoundingClientRect(), v = () => [...document.querySelectorAll('.sim-map .v')].map((e) => e.textContent).join(); const o = { rail: y(q('nav.sim-rail')).top > 40, pk: y(q('.sim-pk')).bottom <= innerHeight, ans: y(q('.sim-a1')).bottom, map: y(q('.sim-map')).bottom, bars: y(q('.sim-cols')).bottom, foot: y(q('.sim-foot')).bottom, h: innerHeight, over: document.documentElement.scrollWidth - innerWidth };
      // 同じ額が、画面に2度出ない（地図と答えの同じ管区は除く）。棒の額は単位なしの字なので、数だけにして比べる。選んだ月の棒の上にも、その額が出る（中島さん 2026-12-27「選んでる縦棒に数字がない」）
      const own = q('.sim-a1 strong').textContent.replace(/^(月|当月|Month)\\s*/, '').trim(), text = q('.sim-a1').innerText + q('.sim-two').innerText;
      o.own = own; o.n = text.split(own).length - 1; o.on = q('.sim-cols li.on b').textContent; const num = (x) => +x.replace(/[^\\d.]/g, ''); o.once = o.n === 2 && Math.abs(num(own) - num(o.on)) <= 0.051; const lb = y(q('.sim-cols li.on b')), tp = [...document.querySelectorAll('.sim-cols li.on .p i')].map((e) => y(e)).filter((e) => e.height > 0.5); o.lb = Math.round(Math.min(...tp.map((e) => e.top)) - lb.bottom); o.pm = [...document.querySelectorAll('.pk-m .m')].map((e) => Math.min(y(e).width, y(e).height)); o.once = o.once && o.lb >= 0 && o.lb <= 8 && o.pm.length === 2 && Math.min(...o.pm) >= 44 && q('.sim-ym').value === document.querySelector('.sim-cols li.on button').dataset.ym; o.fig = [...document.querySelectorAll('.sim-v .sim-card')].filter((e) => e.offsetHeight).length;
      const a0 = q('.sim-a1').textContent, v0 = v(); document.querySelectorAll('.sim-ch button')[1].click(); await new Promise((r) => setTimeout(r, 300)); o.moved = a0 !== q('.sim-a1').textContent && v0 !== v(); o.y = scrollY; return o; })()`);
    ok(at + `${w}×${h} で、答え・地図・棒・下の1行まで見え、市場を替えると動く`, r.rail && r.pk && r.ans < r.h && r.map < r.h && r.bars < r.h && r.foot <= r.h && r.over <= 0 && r.moved && r.y === 0, JSON.stringify(r));
    ok(at + `${w}×${h} 同じ額が2度出ない・選んだ棒のすぐ上に額・月のボタンは44px以上・図は2つ`, r.once && r.fig === 2, JSON.stringify(r)); await c.close(); }
  { const c = await open(u, true, 390, 760), r = await c.ev(`(() => { const y = (s) => document.querySelector(s).getBoundingClientRect(), m = y('.sim-map'); return { over: document.documentElement.scrollWidth - innerWidth, rail: y('nav.sim-rail').height, ans: y('.sim-a1').bottom, half: (m.top + m.bottom) / 2, h: innerHeight, order: [y('nav.sim-rail').top, y('.sim-a1').top, y('.sim-ch').top, y('.sim-map').top, y('.sim-cols').top, y('.pk-more').top, y('.sim-foot').top], dk: [...document.querySelectorAll('.sim-dk,.sim-bd')].filter((e) => e.offsetHeight).length }; })()`);
    ok(at + ' スマホ: 上から 行き先・答え・市場・地図・棒・細かく選ぶ・下の1行、答えと地図の上半分が最初の画面', r.over <= 0 && r.rail <= 104 && r.half <= r.h && r.order.every((x, i) => !i || x > r.order[i - 1]) && !r.dk && !c.logs.length, JSON.stringify(r)); await c.close(); }
  // 「これからどうなる？」: 答え1行・近い順の5行（PC は1行ずつ）・残りは畳む・図は1つ。題を押すと、畳んだ中のその予定が開く。過ぎた予定は隠れる
  for (const [w, h] of [[1366, 700], [1280, 720], [390, 844]]) { const c = await open(u + '-build', true, w, h), pc = w > 767; const r = await c.ev(`(async () => { const q = (s) => document.querySelector(s), qa = (s) => [...document.querySelectorAll(s)], y = (e) => e.getBoundingClientRect(), o = { over: document.documentElement.scrollWidth - innerWidth, h: innerHeight, foot: y(q('.sim-plan .sim-foot')).bottom, last: y(qa('.pl-t>li:not([hidden])').at(-1)).bottom, rows: qa('.pl-t>li:not([hidden])').map((e) => [e.dataset.until, Math.round(y(e).height), [...e.children].every((x) => x.scrollWidth <= x.clientWidth + 1 || getComputedStyle(x).display === 'inline')]), all: qa('.pl-l>li').length, open: qa('.sim-plan details[open]').length, figs: qa('figure.c56fig').filter((e) => !e.closest('details:not([open])')).length, old: qa('.sim-plan-ax,.sim-eff,.sim-plan .k').length, src: qa('.pl-l a[target="_blank"]').length };
    qa('.pl-t a')[2].click(); await new Promise((r) => setTimeout(r, 250)); const e = q(qa('.pl-t a')[2].hash); o.jump = q('.sim-plan details').open && y(e).top >= 0 && y(e).top < innerHeight;
    const part = (await (await fetch('/sim.js')).text()).match(/document\\.querySelectorAll\\('\\.sim-plan \\.pl-t'\\)[\\s\\S]*?\\n  \\}\\);/), was = qa('.pl-t>li:not([hidden])').map((e) => e.dataset.until), ids = () => qa('.pl-t>li:not([hidden]) a').map((e) => e.hash), b4 = ids();
    qa('.pl-t>li')[0].dataset.until = '2000-01-01'; if (part) new Function('today', part[0])('2026-12-28'); const af = ids(); o.next = !!part && was.length === 5 && af.length === 5 && b4.slice(1).join() === af.slice(0, 4).join() && !b4.includes(af[4]); return o; })()`);
    ok(at + ` これからどうなる ${w}幅: 近い順の5行（過ぎると次の1つが出る）・残りは畳む・図は1つ・題を押すとその予定が開く`, r.over <= 0 && r.rows.length === 5 && r.rows.every((x, i) => (!pc || x[1] <= 56) && x[2] && r.rows[0][0] <= x[0]) && r.all === r.src + 1 && r.src >= 5 && !r.open && r.next && r.figs === 1 && !r.old && r.jump && (pc ? r.foot <= r.h : r.last <= r.h + 20), JSON.stringify(r)); await c.close(); }
  for (const p of ['-markets', '-areas', '-sources', '-build', '-actuals', '-skill']) { const c = await open(u + p, true, 390, 760), r = await c.ev(`[document.documentElement.scrollWidth - innerWidth, [...document.querySelectorAll('.sim-pk')].filter((e) => !e.closest('.sim-off') && !e.offsetHeight).length]`); ok(at + p + ' スマホで横にはみ出さず、選ぶ所が出ている', r[0] <= 0 && !r[1] && !c.logs.length, JSON.stringify(r) + c.logs.join('/')); await c.close(); }
  { const d = await open(u + '-day', false, 1280, 900), k = await d.ev(`[[...document.querySelectorAll('.sim-pk')].every((e) => !e.offsetHeight), [...document.querySelectorAll('.dl .dr')].filter((e) => e.offsetHeight).length, document.querySelector('.sim-a1').offsetHeight > 30, document.querySelector('.sim-map').getBoundingClientRect().height]`); ok(at + '-day 台本が動かない時は、押しても動かない物を出さず、答えと一覧が残る', k[0] && k[1] === BDM.days.length + 1 && k[2] && !k[3], JSON.stringify(k)); await d.close(); }
  { const d = await open(u, false, 1280, 900), k = await d.ev(`[document.querySelector('.sim-a1').offsetHeight > 30, document.querySelector('.sim-map').getBoundingClientRect().height > 200, [...document.querySelectorAll('.sim-pk')].every((e) => !e.offsetHeight)]`); ok(at + ' 台本が動かない時は、押しても動かない物を出さず、答えと図が残る', k.every(Boolean), JSON.stringify(k)); await d.close(); }
}));

// ⑧選んだ物が、住所・頁の行き来・マーケットからの道で、同じ画面になる（中島さん 2026-12-27「売上ラボのボタン、試算するのボタンを押した時画面違う。この毎月の棒グラフほしい」）
// 押す順番で額が変わらない（中島さん 2026-12-28）: 「細かく選ぶ」を閉じたまま見えている物（月・管区・選び方の札・料金のスイッチ）が同じなら、額はいつも同じ。地図・棒・上の額もそろう
if (PART('shape')) for (const [w, h] of [[1366, 768], [390, 760]]) { const b = await open('/column-bess-earnings?ym=2026-11&area=kyushu&m=11111', true, w, h), r = await b.ev(`(() => {
    const R = document.querySelector('[data-sim-tool]'), q = (s) => [...R.querySelectorAll(s)], keep = history.replaceState, open = {}, shut = {}, bad = []; history.replaceState = history.pushState = () => {}; let z = 7; const rnd = (n) => { z = (z * 1103515245 + 12345) % 2147483648; return Math.floor(z / 2147483648 * n); };
    const vis = (e) => { const d = e.closest('details'); return (!d || d.contains(e.closest('summary'))) && e.getBoundingClientRect().height > 0; }, sw = q('.sim-tg:not(.own,.by)'), out = sw.filter(vis), n0 = (t) => String(t || '').replace(/[^\\d−]/g, '');
    for (let i = 0; i < 2500; i++) { const all = [...q('.sim-ch button'), ...sw, ...sw, ...q('.sim-pk .m'), ...q('.sim-cols li button').slice(-3), ...q('.sim-a').slice(-3), ...q('.sim-ar button').slice(-3), ...q('.sim-vw a'), ...q('.sim-home')].filter((x) => !x.disabled); all[rnd(all.length)].dispatchEvent(new MouseEvent('click', { bubbles: true }));
      if (q('.sim-two')[0].hidden) continue; const on = (x) => x.getAttribute('aria-pressed') === 'true' || x.getAttribute('aria-checked') === 'true' ? 1 : 0, at = R.dataset.step + R.querySelector('.sim-ym').value + q('.sim-a').filter(on).map((x) => x.dataset.i), v = R.querySelector('.sim-a1 strong').textContent, pre = q('.sim-ch button').map(on).join('');
      const k = at + sw.map(on).join(''); if ((open[k] = open[k] || v) !== v) bad.push(['細かく', k, open[k], v]);
      if (pre !== '000') { const c = at + '/' + pre + '/' + out.map(on).join(''); if ((shut[c] = shut[c] || v) !== v) bad.push(['閉じた時', c, shut[c], v]); }
      const m = q('.sim-l').find((x) => x.dataset.i === R.querySelector('.sim-a.on').dataset.i).querySelector('.v').textContent, bar = R.querySelector('.sim-cols li.on b').textContent; if (n0(m) !== n0(v) || n0(bar) !== n0(v)) bad.push(['地図・棒', k, v, m, bar]); }
    history.replaceState = keep; return { n: Object.keys(open).length, net: out.some((x) => x.matches('.net')), bad: bad.length, eg: bad.slice(0, 3) }; })()`);
  ok(`[売上ラボ ${w}幅] でたらめに2,500回押しても、見えている選び方が同じなら同じ額（料金のスイッチは、いつも見える）`, r.n > 200 && r.net && r.bad === 0, JSON.stringify(r)); await b.close(); }

// 今日までの1年の額（中島さん 2027-01-01「今日までの年間売上も欲しい」）: 9つの管区×市場の選び方×料金の前後で元の数と同じ・いつもちょうど1年分（日ごとの売上の足しとも合う）・地図は月と年を選べる・どの月を見ていても同じ
if (PART('shape')) { const L = MS.at(-1), P = NOW[L] && !NOW[L].complete ? NOW[L] : null, G = P && P.ago, use = P && !G ? MS.slice(-13, -1) : MS.slice(-12), rows = use.map((m) => ROW[m]).concat(G && G.days ? [G.rows] : []);
  const from = G ? G.from || use[0] + '-01' : use[0] + '-01', to = G ? P.upto : new Date(Date.UTC(+use[11].slice(0, 4), +use[11].slice(5), 0)).toISOString().slice(0, 10), span = Math.round((Date.parse(to) - Date.parse(from)) / 864e5) + 1;
  const sum = (i, k, cap, net) => rows.reduce((t, r) => t + (net ? r[i].net[k] + (cap ? r[i].cap_net : 0) : r[i].c[k].reduce((x, y) => x + y, 0) + (cap ? r[i].cap : 0)), 0);
  const big = (v, l, short) => { const n = Math.abs(rnd(v)), o = l === 'ja' ? ['億', '円'] : ['亿', '日元'], g = rnd(v) < 0 ? '−' : ''; return l === 'en' ? g + '¥' + (n / 100).toFixed(1) + 'M' : n < 10000 ? money(rnd(v), l) : g + (short ? (n / 10000).toFixed(2) + o[0] : Math.floor(n / 10000) + o[0] + (n % 10000 ? (n % 10000).toLocaleString('en-US') + '万' : '')) + o[1]; };
  let day = Array(9).fill(0); for (const m of new Set([from.slice(0, 7), ...MS])) { const d = JSON.parse(fs.readFileSync(path.join(ROOT, 'research/bess-day', m + '.json'), 'utf8')); for (const x of d.days) if (x.d >= from && x.d <= to) x.a.forEach((v, i) => { day[i] += v[2] / 1e4; }); }
  const off = day.map((d, i) => sum(i, '1111', true, false) - d); ok('[売上ラボ] 1年の額は、ちょうど1年分で、日ごとの売上の足しと合う', [365, 366].includes(span) && off.every((x) => x > -13 && x < 160), JSON.stringify({ from, to, span, off: off.map((x) => +x.toFixed(1)) }));
  await Promise.all([['ja', '/'], ['en', '/en/'], ['zh', '/zh-']].map(async ([l, pre]) => { const b = await open(pre + 'column-bess-earnings?ym=2026-05&area=tokyo&m=11111', true, 1366, 700), r = await b.ev(`(() => { const q = (s) => document.querySelector('[data-sim-tool] ' + s), qa = (s) => [...document.querySelectorAll('[data-sim-tool] ' + s)], keep = history.replaceState, o = []; history.replaceState = () => {};
    const map = () => qa('.sim-map .sim-l').sort((x, y) => x.dataset.i - y.dataset.i).map((x) => x.querySelector('.v').textContent), mt = qa('.sim-mt button');
    for (const net of [0, 1]) { for (const p of [0, 1, 2]) { qa('.sim-ch button')[p].click(); mt[1].click(); const m = map(), c = q('.sim-mc').textContent; for (let a = 0; a < 9; a++) { q('.sim-a[data-i="' + a + '"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); o.push([net, p, a, q('.sim-yr strong').textContent, m, c, q('.sim-yr .w').textContent]); } const s = q('.sim-ym'), y0 = q('.sim-yr').textContent; s.value = s.options[2].value; s.dispatchEvent(new Event('change', { bubbles: true })); o.push(['same', y0 === q('.sim-yr').textContent && JSON.stringify(m) === JSON.stringify(map())]); mt[0].click(); o.push(['back', q('.sim-a.on').dataset.i, q('.sim-a1 strong').textContent, map()[q('.sim-a.on').dataset.i]]); } if (!net) q('.sim-tg.net').click(); }
    history.replaceState = keep; return o; })()`), bad = [], u = { ja: `${+to.slice(0, 4)}年${+to.slice(5, 7)}月${+to.slice(8)}日`, en: `${+to.slice(8)}, ${to.slice(0, 4)}`, zh: `${+to.slice(0, 4)}年${+to.slice(5, 7)}月${+to.slice(8)}日` }[l];
    for (const x of r) { if (x[0] === 'same') { if (!x[1]) bad.push(['月で動いた']); continue; } if (x[0] === 'back') { if (x[2].replace(/[^\d.]/g, '') !== x[3].replace(/[^\d.]/g, '')) bad.push(x); continue; } const [net, p, a, v, m, c, w] = x, k = ['1111', '1001', '0001'][p], cap = p === 0, V = [0, 1, 2, 3, 4, 5, 6, 7, 8].map((_, i) => sum(i, k, cap, net));
      if (!v.includes(big(V[a], l)) || JSON.stringify(m) !== JSON.stringify(V.map((y) => big(y, l, true))) || !c.includes(u) || !w.includes(u)) bad.push([net, p, a, v, big(V[a], l), m[a], c, w]); }
    ok(`[売上ラボ ${l}] 1年の額と、地図の年の額が元の数と同じ・月を替えても動かない・月へ戻せる`, r.length === 66 && !bad.length, bad.length + JSON.stringify(bad.slice(0, 2))); await b.close(); })); }

// 毎月の棒は、どの月を選んでも、続いた12か月と途中の月（中島さん 2026-12-28 の写し: 2025年11月を選ぶと、残りの4本に前に見ていた 2026年8〜11月が残っていた）。選んだ月の中身の額は data.json と同じで、0円の市場が在る時は訳が出る
if (PART('shape')) { const b = await open('/column-bess-earnings?ym=2026-11&area=tohoku&m=11111', true, 1366, 700), r = await b.ev(`(() => { const q = (s) => document.querySelector('[data-sim-tool] ' + s), qa = (s) => [...document.querySelectorAll('[data-sim-tool] ' + s)], keep = history.replaceState, o = []; history.replaceState = () => {};
    for (const p of [0, 1, 2]) { qa('.sim-ch button')[p].click(); for (const ym of [...q('.sim-ym').options].map((x) => x.value).reverse()) { const s = q('.sim-ym'); s.value = ym; s.dispatchEvent(new Event('change', { bubbles: true }));
      o.push([p, ym, qa('.sim-cols li button').map((x) => x.dataset.ym), qa('.sim-cols li.on').length, qa('.sim-keys.mm span:not(:has(.gr))').map((x) => x.textContent.replace(/[^\\d−]/g, '')), !!q('.sim-keys.mm small'), qa('.sim-cols em').map((x) => x.textContent.trim()).join()]); } }
    history.replaceState = keep; return o; })()`), i = 1, bad = [];
  for (const [p, ym, ms, on, mix, why, em] of r) { const at = MS.indexOf(ms[0]), x = ROW[ym][i], key = ['1111', '1001', '0001'][p], v = [...key].map((k, j) => k === '1' ? rnd(x.c[key][j]) : null).filter((y) => y !== null).concat(p ? [] : [rnd(x.cap)]);
    if (ms.length !== WIN || at < 0 || JSON.stringify(ms) !== JSON.stringify(MS.slice(at, at + WIN)) || !ms.includes(ym) || on !== 1 || em !== ms.map((m) => +m.slice(5) + '月').join()) bad.push(['12か月', p, ym, ms]);
    if (p < 2 && (JSON.stringify(mix) !== JSON.stringify(v.map((y) => String(y).replace('-', '−'))) || why !== v.includes(0))) bad.push(['中身', p, ym, mix, v, why]); }
  ok('[売上ラボ] どの月を選んでも続いた12か月（と途中の月）・選んだ月の中身が元の数と同じ', r.length === MS.length * 3 && !bad.length, bad.length + JSON.stringify(bad.slice(0, 2))); await b.close(); }

if (PART('shape')) { const SEE = `(() => { const r = document.querySelector('[data-sim-tool]'); return { st: JSON.stringify(r.__sim.state()), bars: r.querySelectorAll('.sim-cols li').length, t: r.querySelector('.sim-a1').innerText + r.querySelector('.sim-two').innerText + r.querySelector('.sim-foot').innerText, on: [...r.querySelectorAll('.sim-a')].filter((x) => x.classList.contains('on')).map((x) => +x.dataset.i).join(), ch: [...r.querySelectorAll('.sim-ch button')].findIndex((x) => x.getAttribute('aria-pressed') === 'true'), more: r.querySelector('.pk-more').open, url: location.href, u: r.__sim.url() }; })()`;
  const want = (ym, m, ng, view) => ROW[ym].map((r) => { const k = m.slice(0, 4), c = m[4] === '1', no = !ng && m[3] === '1' && m.slice(0, 3) !== '000'; return rnd(view ? (no ? r.net_ng0 : r.net)[k] + (c ? r.cap_net : 0) : (no ? r.combos_ng0 : r.c)[k].reduce((a, b) => a + b, 0) + (c ? r.cap : 0)); });
  await Promise.all([['ja', '/column-bess-earnings', '/column-bess-earnings-areas'], ['en', '/en/column-bess-earnings', '/en/column-bess-earnings-areas'], ['zh', '/zh-column-bess-earnings', '/zh-column-bess-earnings-areas']].map(async ([l, url, tab]) => {
    const p = await open(url, true, 1366, 700), at = `[${url}] `, s0 = await p.ev(SEE), top = REV.indexOf(Math.max(...REV)), S = (x) => JSON.parse(x.st), same = (x, a, ym, m, ng, view) => x.t.includes(money(want(ym, m, ng, view)[a], l));
    ok(at + 'はじめは、その月にいちばん多い管区と毎月の棒', s0.bars === WIN && S(s0).a === top && s0.on === String(top) && s0.ch === 0 && !s0.more, JSON.stringify(s0));
    const tap = (js) => p.ev(`(() => { const r = document.querySelector('[data-sim-tool]'), q = (s) => r.querySelector(s), qa = (s) => [...r.querySelectorAll(s)]; ${js} })()`);
    await tap(`q('.sim-a[data-i="8"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`); const s1 = await p.ev(SEE);
    ok(at + '地図を押すと、その管区の答えと棒・住所に替わる', S(s1).a === 8 && s1.on === '8' && s1.t !== s0.t && same(s1, 8, LAST, '11111', true, 0) && s1.url === s1.u && /area=kyushu/.test(s1.url), JSON.stringify(s1));
    const M9 = D.months.at(-3); await tap(`q('[data-ym="${M9}"]').click()`); const s2a = await p.ev(SEE), d2 = await p.ev(`document.querySelector('.sim-dayl').innerText`); await tap(`q('[data-ym="${M9}"]').click()`); const s2 = await p.ev(SEE); ok(at + '月の棒: 1回目は①のまま、その月の額に替わるだけ・もう1度押すと、その月の毎日へ', S(s2a).ym === M9 && S(s2a).step === 1 && same(s2a, 8, M9, '11111', true, 0) && /ym=/.test(s2a.url) && s2a.url === s2a.u && d2.includes(l === 'en' ? String(+M9.slice(0, 4)) : +M9.slice(5) + '月') && S(s2).ym === M9 && S(s2).step === 2 && same(s2, 8, M9, '11111', true, 0) && s2.bars === WIN, JSON.stringify([s2a, s2, d2]));
    await tap(`q('.sim-home').click()`); await tap(`q('.sim-pk .sim-prev').click()`); const s3 = await p.ev(SEE); ok(at + '◀ で前の月', S(s3).ym === D.months.at(-4) && same(s3, 8, D.months.at(-4), '11111', true, 0), JSON.stringify(s3)); const ym3 = await p.ev(`document.querySelector('.sim-ym').value`), Y = D.months.at(-6); await tap(`const s = q('.sim-ym'); s.value = '${Y}'; s.dispatchEvent(new Event('change', { bubbles: true }))`); const s5 = await p.ev(SEE); ok(at + '月の一覧で選ぶと、その月に替わる', ym3 === D.months.at(-4) && S(s5).ym === Y && same(s5, 8, Y, '11111', true, 0) && s5.url === s5.u, JSON.stringify(s5));
    await tap(`{ const s = q('.sim-ym'); s.value = '${LAST}'; s.dispatchEvent(new Event('change', { bubbles: true })); }`);
    await tap(`qa('.sim-ch button')[1].click()`); const s4 = await p.ev(SEE); ok(at + '一次＋卸だけ', S(s4).m === '10010' && s4.ch === 1 && same(s4, 8, LAST, '10010', true, 0), JSON.stringify(s4)); await tap(`qa('.sim-ch button')[0].click()`);
    // 同じ窓のまま、別の頁へ行き、2つの入口から戻る
    const go = async (js) => { await p.ev(js); await sleep(400); for (let i = 0; i < 60; i++) { try { if (await p.ev(`document.readyState === 'complete' && [...document.querySelectorAll('[data-sim-tool]')].every((x) => x.dataset.ready)`)) break; } catch { /* 移る途中 */ } await sleep(150); } await sleep(300); };
    const link = await p.ev(`(document.querySelector('a[data-sim-link][href*="column-bess-earnings?"]') || {}).href || ''`);
    ok(at + '「試算する」の道に、選んだ管区が付く', /area=kyushu/.test(link), link);
    const c0 = await p.ev(SEE); await go(`location.href = '${tab}'`); await go(`location.href = ${JSON.stringify(link)}`); const a = await p.ev(SEE);
    await go(`location.href = '${tab}'`); await go(`location.href = '${url}'`); const b = await p.ev(SEE);
    ok(at + '「試算する」と「売上ラボ」で同じ画面', a.st === b.st && a.t === b.t && c0.t === b.t && S(a).a === 8, a.st + ' ≠ ' + b.st);
    // 細かく選んだ物も、行き来して消えない。3つの選び方と違う組は、開いたままで、どれも押されていない
    await tap(`qa('.sim-tg.mk')[1].click(); q('.sim-tg.ng').click(); q('.sim-tg.net').click()`); const c = await p.ev(SEE);
    await go(`location.href = '${tab}'`); await go(`location.href = '${url}'`); const d = await p.ev(SEE), dst = S(d);
    ok(at + '市場・待機・見る額も、行き来して同じ画面', c.st === d.st && c.t === d.t && dst.m === '10111' && !dst.ng && dst.view === 1 && d.ch === -1 && d.more && same(d, 8, LAST, '10111', false, 1), c.st + ' ≠ ' + d.st);
    await go(`location.href = '${url}?ym=${LAST}&area=tokyo&m=11111'`); const e = S(await p.ev(SEE)); ok(at + '写したリンクは、受け取った人が前に選んだ物より先', e.m === '11111' && e.ng && !e.view && e.a === 2, JSON.stringify(e));
    // でたらめに選んだ60通り（月・市場・待機・見る額・管区）の、地図の9つの額と順位の字
    let sd = 1227; const rn = (k) => (sd = (sd * 48271) % 2147483647) % k, cases = Array.from({ length: 60 }, () => ({ ym: MS[MS.length - 1 - rn(12)], m: (1 + rn(31)).toString(2).padStart(5, '0'), ng: !!rn(2), view: rn(2), a: rn(9) }));
    // 目盛りは何を選んでも動かない・棒の高さは額に比例する（中島さん 2026-12-27「グラフのスケールが自動…だとなんか比較できない」「ぜんぶそう」）
    const AX = Math.max(...MS.flatMap((m) => ROW[m].map((r) => r.c['1111'].reduce((x, y) => x + y, 0) + r.cap)));
    const px = await p.ev(`(async () => { const r = document.querySelector('[data-sim-tool]'), q = (s) => r.querySelector(s), qa = (s) => [...r.querySelectorAll(s)], z = document.createElement('style'); z.textContent = '.sim-cols .p :is(i,u){transition:none!important}'; document.head.append(z); const o = [];
      for (const a of [0, 2, 4, 8]) for (const m of [0, 1, 2, 3, 4]) { q('.sim-a[data-i="' + a + '"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); qa('.sim-ch button')[m % 3].click(); if (m === 3) q('.sim-tg.net').click(); if (m === 4) { q('.sim-tg.ng').click(); } const H = q('.sim-cols .p').getBoundingClientRect().height;
        o.push([a, r.__sim.state(), qa('.sim-ax span').map((x) => x.textContent + '@' + Math.round(x.getBoundingClientRect().top)).join(), qa('.sim-cols li').map((x) => [...x.querySelectorAll('.p i')].reduce((s, y) => s + y.getBoundingClientRect().height, 0) / H), qa('.sim-cols u').map((x) => getComputedStyle(x).opacity === '1' ? x.getBoundingClientRect().height / H : -1), !!q('.sim-a1 .df'), qa('.sim-keys .gr').length]); if (m === 3) q('.sim-tg.net').click(); if (m === 4) q('.sim-tg.ng').click(); }
      z.remove(); return o; })()`), last12 = MS.slice(-WIN), nice = [100, 200, 500, 1000, 2000, 5000, 10000].find((x) => AX / x <= 4), tp = nice * Math.ceil(AX / nice) * 1.01;
    ok(at + '管区・市場・待機・見る額を替えても、目盛りの字と場所が1つも変わらない', new Set(px.map((x) => x[2])).size === 1 && px[0][2].split(',').length >= 3, JSON.stringify([...new Set(px.map((x) => x[2]))]));
    const wrong = px.flatMap(([a, z, , h, u]) => last12.map((ym, k) => { const r = ROW[ym][a], s = z.m.slice(0, 4), no = !z.ng && z.m[3] === '1' && z.m.slice(0, 3) !== '000', c = (no ? r.combos_ng0 : r.c)[s], w = z.view ? Math.abs((no ? r.net_ng0 : r.net)[s] + (z.m[4] === '1' ? r.cap_net : 0)) : c.concat(z.m[4] === '1' ? r.cap : 0).reduce((x, y) => x + Math.abs(y), 0), f = r.c['1111'].reduce((x, y) => x + y, 0) + r.cap;
      return Math.abs(h[k] - w / tp) < 0.006 && (u[k] < 0 ? z.m === '11111' && z.ng && !z.view : Math.abs(u[k] - f / tp) < 0.006) ? '' : `${a} ${ym} ${z.m} ${h[k]}≠${w / tp} ${u[k]}`; })).filter(Boolean);
    ok(at + '棒と点線の枠の高さが、どの選び方でも額に比例する（同じ額は同じ高さ）', px.length === 20 && !wrong.length, wrong.length + '件 ' + wrong.slice(0, 3).join(' ｜ '));
    // 塗ると、実際にある売上に見える（中島さん 2026-12-27「このグレー部分が存在している売上のように誤解する。点々にするか、グレーをなくすか」）
    const hol = await p.ev(`[...document.querySelectorAll('.sim-cols u'), ...document.querySelectorAll('.sim-keys .gr')].map((x) => getComputedStyle(x)).map((c) => c.backgroundColor + c.backgroundImage + c.borderTopStyle)`); ok(at + '全部の市場に出した時の高さは、塗らずに点線の枠', hol.length >= 12 && hol.every((x) => x === 'rgba(0, 0, 0, 0)nonedashed'), [...new Set(hol)].join());
    ok(at + '全部でない時だけ、差の字と点線の枠の見本が出る', px.every(([, z, , , , df, g]) => (z.m === '11111' && z.ng ? !df : true) && (g === 1) === !(z.m === '11111' && z.ng && !z.view)), JSON.stringify(px.map((x) => [x[1].m, x[5], x[6]])));
    await tap(`q('.sim-a[data-i="8"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); qa('.sim-ch button')[0].click()`);
    const got = await p.ev(`(() => { const r = document.querySelector('[data-sim-tool]'), q = (s) => r.querySelector(s), qa = (s) => [...r.querySelectorAll(s)]; return ${JSON.stringify(cases)}.map((c) => { { const e = q('.sim-ym'); e.value = c.ym; e.dispatchEvent(new Event('change', { bubbles: true })); }
      if (r.__sim.state().m === '00000') qa('.sim-ch button')[0].click(); [...c.m].map((x, k) => [x, k]).sort((x, y) => y[0] - x[0]).forEach(([x, k]) => { const b = qa('.sim-tg.mk')[k]; if ((b.getAttribute('aria-checked') === 'true') !== (x === '1')) b.click(); }); const s = r.__sim.state(); if (s.ng !== c.ng && !q('.sim-tg.ng').disabled) q('.sim-tg.ng').click(); if (s.view !== c.view) q('.sim-tg.net').click();
      q('.sim-a[data-i="' + c.a + '"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); return [r.__sim.state(), qa('.sim-map .sim-l').sort((x, y) => x.dataset.i - y.dataset.i).map((x) => x.querySelector('.v').textContent), q('.sim-a1').textContent]; }); })()`);
    const off = got.map(([z, v, t], k) => { const c = cases[k], w = want(c.ym, z.m, z.ng, c.view), o = w.map((_, i) => i).sort((x, y) => w[y] - w[x] || x - y), no = o.indexOf(c.a), nt = l === 'en' ? ['1st', '2nd', '3rd', '4th', '5th', '6th', '7th', '8th', '9th'][no] : (l === 'zh' ? '第' : 'で') + (no + 1);
      const tie = new Set(w.map((x) => x)).size < 9; return z.m === c.m && z.view === c.view && JSON.stringify(v) === JSON.stringify(w.map((x) => money(x, l))) && t.includes(money(w[c.a], l)) && (tie || t.includes(nt)) ? '' : JSON.stringify([c, v, w, t]); }).filter(Boolean);
    ok(at + 'でたらめに選んだ60通りの、9つの管区の額と順位が、data.json と同じ', got.length === 60 && !off.length, off.length + '件 ' + off.slice(0, 2).join(' ｜ '));
    ok(at + '台本のエラー0', p.logs.length === 0, p.logs.join(' / ')); await p.close();
    const mk = await open(url + '?m=11110&ng=0', true), z = await mk.ev(SEE), zs = S(z); ok(at + 'マーケットからの道（?m=11110&ng=0）', zs.m === '11110' && !zs.ng && z.ch === -1 && z.more && same(z, zs.a, LAST, '11110', false, 0), JSON.stringify(z));
    await mk.ev(`(() => { for (const b of document.querySelectorAll('.sim-tg.mk[aria-checked="true"]')) b.click(); })()`); const none = await mk.ev(`[document.querySelector('.sim-a1').innerText, document.querySelector('.sim-two').offsetHeight]`); ok(at + '全部切ると、1つ以上入れてと出る', none[0].length > 5 && !none[1], JSON.stringify(none)); await mk.close();
  }));
}

// ⑨「1日」の数: 部品（/sim-day.js の kit）が出す額を、元のファイルから別に引いた額と、全部の月・日・管区・選び方で照らす（ブラウザは使わない）
const BD = path.join(ROOT, 'research/bess-day'), J = (f) => JSON.parse(fs.readFileSync(path.join(BD, f + '.json'), 'utf8')), IX = J('index'), SIX = J('sim/index');
ok('「1日」の月の並びと最後の日が、2つの置き場で同じ', JSON.stringify([IX.months, IX.last]) === JSON.stringify([SIX.months, SIX.last]), JSON.stringify([IX.last, SIX.last]));
const box = { exports: null }; new Function('module', 'document', fs.readFileSync(path.join(ROOT, 'sim-day.js'), 'utf8').replace("typeof document === 'undefined'", 'true'))(box);
const DC = Object.fromEntries([['ja', 'column-bess-earnings-day'], ['en', 'en/column-bess-earnings-day'], ['zh', 'zh-column-bess-earnings-day']].map(([l, f]) => [l, JSON.parse(fs.readFileSync(path.join(ROOT, f + '.html'), 'utf8').match(/<script type="application\/json" class="sim-text">(.*?)<\/script>/s)[1]).c]));
if (PART('day')) { const K = box.exports(DC.ja), C36 = '0123456789ABCDEFGHIJKL'; let cnt = 0, bidN = 0, mo = 0, near = 0; const miss = [];
  for (const ym of IX.months) {
    const M = J(ym), S = J('sim/' + ym), B = J(`sim/${ym}-bid`), P = J(`sim/${ym}-jepx`);
    if (JSON.stringify(M.days.map((x) => x.d)) !== JSON.stringify(S.days.map((x) => x.d)) || B.days.length !== M.days.length || P.days.length !== M.days.length) miss.push(ym + ' 日の数');
    M.days.forEach((x, t) => x.a.forEach((y, a) => { const k = S.days[t].a[a], z = k.k[C36.indexOf(k.i[S.sets.indexOf('1111')])]; if (z[0] !== y[0] || JSON.stringify(z[1]) !== JSON.stringify(y[1]) || z[2] !== y[2]) miss.push(`${x.d} ${a} 全部の市場が、軽いファイルと違う`); }));
    for (let n = 0; n < 32; n++) for (const ng of [true, false]) {
      const m = n.toString(2).padStart(5, '0'), key = m.slice(0, 4), cap = m[4] === '1', V = K.conv(M, S, m, ng), z = S.sets_ng0.indexOf(key), q = !ng && z >= 0 ? 15 + z : S.sets.indexOf(key), sum = Array(9).fill(0);
      V.days.forEach((x, t) => x.a.forEach((y, a) => {
        { const pt = K.parts(V, t, a), st = K.stack(pt, y[2]), add = (v) => v.reduce((p, w) => p + w, 0); if (q >= 0 && Math.abs(pt[4] - (cap ? S.cap_day[a] : 0)) > 4) miss.push(`${x.d} ${a} ${m} 毎日の棒の内訳 容量 ${pt[4]}`); if (Math.abs(add(st) - Math.max(0, y[2])) > 1 || st.some((v) => v < 0)) miss.push(`${x.d} ${a} ${m} 毎日の棒の高さ ${add(st)}≠${y[2]}`); }
        const k = S.days[t].a[a], act = q < 0 ? null : k.k[C36.indexOf(k.i[q])], w = act ? (cap ? act[2] : act[3]) : cap ? S.cap_day[a] : 0; cnt++; sum[a] += y[2];
        if (y[2] !== w || y[0].length !== 48 || y[1].length !== 48 || (act && (y[0] !== act[0] || act[4].reduce((p, c) => p + c, 0) !== act[3])) || (act && JSON.stringify(V.bk[t][a]) !== JSON.stringify(act[4]))) miss.push(`${x.d} ${m} ${ng} ${a}: ${y[2]}≠${w}`);
      }));
      // 月の合計: 元は足してから1円に丸め、こちらは1日ずつ丸めた物を足す＝1日あたり0.5円までは丸めの差
      if (q >= 0) sum.forEach((v, a) => { if (Math.abs(v - S.sum[a][q] - (cap ? V.days.reduce((p, _, t) => p + S.days[t].a[a].k[C36.indexOf(S.days[t].a[a].i[q])][2] - S.days[t].a[a].k[C36.indexOf(S.days[t].a[a].i[q])][3], 0) : 0)) > V.days.length / 2) miss.push(`${ym} ${m} ${ng} ${a} 月の合計`); });
    }
    // 毎日の画面の「◯月の合計」と、毎月の画面の額が、同じ数で出る（3つの選び方×9つの管区）
    if (D.data[ym]) for (const m of ['11111', '10010', '00010']) { const V = m === '11111' ? M : K.conv(M, S, m, true); D.data[ym].forEach((r, a) => { const w = Math.floor(r.c[m.slice(0, 4)].reduce((p, v) => p + v, 0) + (m[4] === '1' ? r.cap : 0) + 0.5), v = K.moneyMan(K.rnd(K.sum(V, a) / 1e4)); mo++; if (Math.abs(K.sum(V, a) / 1e4 - w) > 1.01) miss.push(`${ym} ${a} ${m} 毎月の額と毎日の合計 ${w}≠${v}`); else if (v !== K.moneyMan(w)) near++; }); }
    B.a.forEach((A, a) => A.forEach((X, q) => { for (let x = 1; x <= K.topOf(B, q); x++) { let s = 0, all = 0; B.days.forEach((d, t) => { const e = K.bidDay(B, t, a, q, x); bidN++; if (X.p[t] === null ? e.st !== 1 : x > d.top[q] ? e.st !== 2 : e.st !== 0 || e.y !== X.y[t][x - 1] || e.p !== X.p[t][x - 1]) miss.push(`${d.d} ${a} ${q} ${x}円`); if (!e.st) { s += e.y; all++; } });
      if (X.m && all === X.m.days && Math.abs(s - X.m.y[x - 1]) > all / 2) miss.push(`${ym} ${a} ${q} ${x}円 月の合計 ${s}≠${X.m.y[x - 1]}`); } }));
  }
  // 「買われなかった」は、待機（充電しながらの物を除く）で稼ぎが0円の30分だけに出る。新しい方から2つの月（月の初めは1日分しか無い）の全部の日・管区・時刻を、3つの選び方で（1日の図の下の1行の字を見る）
  { let zero = 0, other = 0; const bad = []; for (const ym of IX.months.slice(-2)) { const M = J(ym), S = J('sim/' + ym); for (const m of ['11111', '10010', '00010']) { const V = m === '11111' ? M : K.conv(M, S, m, true); V.days.forEach((x, t) => x.a.forEach((y, a) => { for (let k = 0; k < 48; k++) { const h = K.slotHTML(V, t, a, k, false, null), want = /[1-5]/.test(y[0][k]) && y[1][k] === 0; want ? zero++ : other++; if (h.includes(DC.ja.nb) !== want) bad.push(`${x.d} ${a} ${k} ${m}`); } })); } }
    ok('「買われなかった」は、待機で稼ぎが0円の30分だけに出る', zero > 500 && other > 5000 && !bad.length, `${bad.length}件 ${bad.slice(0, 3).join(' ｜ ')}`); console.log(`買われなかった30分 ${zero.toLocaleString()}・そのほか ${other.toLocaleString()}`); }
  ok('「1日」の選び方ごとの額と、自分の値段の額が、元の数と同じ', cnt > 300000 && bidN > 500000 && !miss.length, miss.length + '件 ' + miss.slice(0, 4).join(' ｜ '));
  console.log(`⑨ 照らした数: 市場の選び方 ${cnt.toLocaleString()}・自分の値段 ${bidN.toLocaleString()}（${IX.months.length}か月）・毎月の額と毎日の合計 ${mo}（字が1違う ${near}）`);
  // 売り買いがマイナスの日の訳の1行: 「時間を決めるのに見た値段で同じ時間に売り買いしたら黒字」の日だけに出る（待機も売った日と、卸だけの動かし方をした管区と月は、見えていた最後の日までの7日の平均。ほかの市場も選んだ時の、卸だけで動かした日は前の日の値段＝画面の back・seen とは別に、ここで卸だけの選び方と毎日同じ動きかを見て決める）。買う電気の倍率は、卸だけの日の額と値段から管区ごとに別に出す
  const PR = {}; for (const ym of IX.months) for (const d of J(`sim/${ym}-jepx`).days) PR[d.d] = d.a; const rr = Array.from({ length: 9 }, () => ({ C: [], D: [] })), W = [0, 0, 0, 0], bad = [];
  for (const ym of IX.months) { const S = J('sim/' + ym), q = S.sets.indexOf('0001'); S.days.forEach((d) => d.a.forEach((t, a) => { const c = t.k[C36.indexOf(t.i[q])]; for (let k = 0; k < 48; k++) if (rr[a][c[0][k]] && PR[d.d][a][k] > 8) rr[a][c[0][k]].push(c[1][k] / PR[d.d][a][k]); })); }
  const mid = (v) => v.sort((x, y) => x - y)[v.length >> 1], RT = rr.map((x) => ({ C: mid(x.C), D: mid(x.D) })); RT.forEach((x, a) => { if (!(Math.abs(-x.C / x.D - K.BUY[a]) < .002)) bad.push(`${a} 買う電気の倍率 ${K.BUY[a]}≠${(-x.C / x.D).toFixed(4)}`); });
  for (const ym of IX.months) { const M = J(ym), S = J('sim/' + ym); for (const m of ['11111', '10011', '00011', '01011', '00111', '11011', '10111', '01111']) for (const ng of [true, false]) { const V = K.conv(M, S, m, ng), W0 = K.conv(M, S, '00011', true), SO = Array.from({ length: 9 }, (_, a) => V.days.every((x, t) => x.a[a][0] === W0.days[t].a[a][0] && x.a[a][1].join() === W0.days[t].a[a][1].join())); if (m === '00011' && SO.includes(false)) bad.push(`${ym} 卸だけなのに7日でない`); V.days.forEach((x, t) => x.a.forEach((y, a) => {
    const T0 = V.bk[t][a][3], sb = [...y[0]].some((c) => !'CD-'.includes(c)), n = SO[a] || sb ? 7 : 1, wk = ['土', '日', '月', '火', '水', '木', '金'].indexOf('日月火水木金土'[new Date(x.d + 'T00:00:00Z').getUTCDay()]), f0 = sb && x.d < '2026-03-14' ? wk + 3 : 1, D0 = Array.from({ length: n }, (_, i) => new Date(Date.parse(x.d) - (i + f0) * 864e5).toISOString().slice(0, 10)), Y = D0.every((d) => PR[d]) ? PR[D0[0]][a].map((_, k) => D0.reduce((q, d) => q + PR[d][a][k], 0) / n) : null; if (K.back(V, a, t) !== n || K.seen(V, t, a) !== f0) bad.push(`${x.d} ${a} ${m} 見る日の数 ${K.back(V, a, t)}≠${n}・${K.seen(V, t, a)}≠${f0}`); const h = K.lossHTML(V, t, a, Y); if (T0 >= -500) { if (h) bad.push(`${x.d} ${a} ${m} 黒字なのに出る`); return; } W[0]++;
    let s = 0; if (Y) for (let k = 0; k < 48; k++) { const c = y[0][k]; s += c === 'D' ? Y[k] * RT[a].D : c === 'C' || /[a-e]/.test(c) ? Y[k] * RT[a].C : 0; } if (h) { W[1]++; if (n === 7) W[3]++; if (!(s > 0)) bad.push(`${x.d} ${a} ${m} 見た値段でも赤字なのに出る`); } else if (s > 1500) bad.push(`${x.d} ${a} ${m} 出るはずが出ない ${Math.round(s)}`); else W[2]++; })); } }
  ok('売り買いがマイナスの日の訳は、当てが外れた日だけに出る', W[1] > 1000 && W[2] > 0 && W[3] > 100 && !bad.length, `${W} ${bad.length}件 ${bad.slice(0, 3).join(' ｜ ')}`); console.log(`売り買いがマイナス ${W[0]}・訳を出す ${W[1]}・出さない ${W[2]}・7日の平均で見た ${W[3]}`);
  // 目盛りは、その月の中では、日・管区・市場を替えても1つも動かない。棒の高さは額に比例し、枠からはみ出す30分は100回に1.5回まで（▲を付ける）
  const ng = []; let cn = 0, cut = 0, all = 0; for (const ym of IX.months.slice(-4)) { const M = J(ym), S = J('sim/' + ym), sc = K.sc(M); let line = '';
    for (const m of ['11111', '10010', '00010', '01111']) { const V = m === '11111' ? M : K.conv(M, S, m, true); V.days.forEach((x, t) => { if (t % 3 === 1) return; x.a.forEach((y, a) => {
      const h = K.chart(V, t, a, null, M, 0), g = h.match(/class="yx".*?<\/div>/s)[0] + h.match(/class="z" d="M0 ([\d.]+)h/)[1] + h.match(/viewBox="([^"]+)"/)[1]; line = line || g; cn++; if (g !== line) ng.push(`${x.d} ${a} ${m} 目盛りが動く`);
      const z = +h.match(/class="z" d="M0 ([\d.]+)h/)[1], H = [...h.replace(/<path class="gh".*?\/>/, '').matchAll(/M([\d.]+) ([\d.]+)h7\.6v([\d.]+)h-7\.6z/g)].map((q) => [Math.round((q[1] - 1.2) / 10), +q[3]]), px = (300 - 94 - 1) / (sc.u + sc.d);
      if (H.length !== y[1].filter(Boolean).length) ng.push(`${x.d} ${a} ${m} 棒の数`);
      for (const [k, v] of H) { const e = y[1][k], w = Math.max(1.5, Math.min(Math.abs(e), e > 0 ? sc.u : sc.d) * px); if (Math.abs(v - w) > 0.11) ng.push(`${x.d} ${a} ${m} ${k}: ${v}≠${w.toFixed(1)}`); if (m === '11111') { all++; if (e > sc.u || -e > sc.d) cut++; } }
      if (/M[\d.]+ [\d.]+l3 /.test(h) !== y[1].some((e) => e > sc.u || -e > sc.d)) ng.push(`${x.d} ${a} ${m} ▲の有無`); if (!z) ng.push('0の線');
      if (V !== M) { const gh = (h.match(/<path class="gh" d="(.*?)"/) || ['', ''])[1].split('M').slice(1).map((q) => Math.round((parseFloat(q) - 1.2) / 10)), wg = y[1].map((e, k) => [k, (Math.min(M.days[t].a[a][1][k], sc.u) - Math.max(0, Math.min(e, sc.u))) * px]).filter((q) => q[1] > 2).map((q) => q[0]); if (gh.join() !== wg.join()) ng.push(`${x.d} ${a} ${m} 点線の枠 ${gh}≠${wg}`); } }); }); } }
  ok('30分の棒の目盛りは、日・管区・市場を替えても動かず、棒は額に比例し、点線の枠は全部の市場より足りない30分だけに出る', cn > 2000 && !ng.length && cut / all < 0.015, `${cn} はみ出し ${cut}/${all} ${ng.length}件 ${ng.slice(0, 3).join(' ｜ ')}`); console.log(`枠からはみ出した30分 ${cut}／${all}`);
  { const M = J(IX.last.slice(0, 7)), f = K.fills([0, K.sc(M).day, K.sc(M).day * 9, -5], K.sc(M).day); ok('地図の色は、0円が薄い端・その月の最大が濃い端', f[0] === '#F9E3F0' && f[1] === '#B0247E' && f[2] === f[1] && f[3] === f[0], f.join()); } }

// 一覧の数（ブラウザは使わない）: 全部の行の額・48コマの棒の数と高さ・横の棒の長さ・1日の平均が、元の数と同じ。コマの目盛りは、その月の中で管区・市場を替えても動かない
if (PART('day')) { const K = box.exports(DC.ja), bad = []; let cell = 0, cut = 0, row = 0;
  for (const ym of IX.months) { const M = J(ym), S = J('sim/' + ym), T = K.scC(M), day = K.sc(M).day, v = M.days.flatMap((x) => x.a.flatMap((y) => y[1])).filter((e) => e > 0), over = v.filter((e) => e > T).length / v.length; if (over > 0.05) bad.push(`${ym} はみ出し ${over}`);
    for (const m of ['11111', '10010', '00010']) { const V = m === '11111' ? Object.assign(M, { bk: K.split(M, S, S.sets.indexOf('1111')) }) : K.conv(M, S, m, true);
      for (let a = 0; a < 9; a++) { const L = K.rows(V, a, M).split('<li').slice(1); if (L.length !== V.days.length + 1 + (+M.upto.slice(8) < new Date(Date.UTC(+ym.slice(0, 4), +ym.slice(5), 0)).getUTCDate() ? 1 : 0)) bad.push(`${ym} ${a} 行の数 ${L.length}`);
        V.days.forEach((x, i) => { const y = x.a[a], h = L[i]; row++; if (!h.includes(`>${K.dayVal(y[2]).replace('万円', '')}</span>`) || !h.includes(K.dayVal(y[2]))) bad.push(`${x.d} ${a} ${m} 額`);
          const b = [...h.matchAll(/class="s"[^>]* d="([^"]*)"/g)].flatMap((q) => [...q[1].matchAll(/M(\d+) 26v-([\d.]+)/g)].map((z) => [(z[1] - 5) / 10, +z[2]])), n = y[1].filter((e) => K.rnd(e)).length; cell += n; if (b.length !== n || b.some(([k, z]) => Math.abs(z - Math.max(1.2, Math.min(Math.abs(y[1][k]) / T, 1) * 26)) > 0.06)) bad.push(`${x.d} ${a} ${m} コマ`);
          const w = [...h.matchAll(/<i style="width:([\d.]+)%/g)].reduce((p, q) => p + +q[1], 0); if (Math.abs(w - Math.max(0, y[2]) / day * 100) > 0.06) bad.push(`${x.d} ${a} ${m} 横の棒 ${w}`); if (/l3 -5l3 5z/.test(h) !== y[1].some((e) => Math.abs(e) > T)) bad.push(`${x.d} ${a} ${m} 印`); cut += y[1].some((e) => Math.abs(e) > T) ? 1 : 0; });
        const mean = V.days.reduce((p, x) => p + x.a[a][2], 0) / V.days.length; if (!L[V.days.length].includes(`>${K.dayVal(mean).replace('万円', '')}</span>`)) bad.push(`${ym} ${a} ${m} 平均`); } } }
  ok('一覧の全部の行の額・コマの棒・横の棒・1日の平均が、元の数と同じ', row > 15000 && !bad.length, `${bad.length}件 ${bad.slice(0, 4).join(' ｜ ')}`); console.log(`一覧 ${row.toLocaleString()}行・コマ ${cell.toLocaleString()}・はみ出しの印のある行 ${cut.toLocaleString()}`); }

const AR = ['hokkaido', 'tohoku', 'tokyo', 'chubu', 'hokuriku', 'kansai', 'chugoku', 'shikoku', 'kyushu'];
const TOOL = `const R = document.querySelector('[data-sim-tool]'), q = (s) => R.querySelector(s), qa = (s) => [...R.querySelectorAll(s)], y = (e) => e.getBoundingClientRect(), slp = (t) => new Promise((r) => setTimeout(r, t)), W = async () => { await slp(40); for (let i = 0; i < 100 && R.hasAttribute('aria-busy'); i++) await slp(20); await slp(30); }, click = async (s, n = 0) => { (typeof s === 'string' ? qa(s)[n] : s).dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); await W(); }, st = () => R.__sim.state(), key = (k) => q('.dy-ch .pl').dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true }));`;
const run = (c, js) => c.ev(`(async () => { ${TOOL} ${js} })()`);
const until = async (c) => { await sleep(300); for (let i = 0; i < 60; i++) { try { if (await c.ev(`document.readyState === 'complete' && document.querySelector('[data-sim-tool]').dataset.ready === '1' && !document.querySelector('[data-sim-tool]').hasAttribute('aria-busy')`)) break; } catch { /* 移る途中 */ } await sleep(100); } await sleep(100); };

// ⑩段②: 一覧・開いた1日・自分の値段
const LOSS = [['2026-12-25', 'tohoku', true], ['2026-12-03', 'hokkaido', false]];      // 卸だけで売り買いがマイナスだった日（2つ目は、7日の平均が前の月のファイルにもまたがる日）。3つ目の印＝全部の市場に出しても売り買いがマイナスか（1行が出るか。額との照らしは PART=day）
if (PART('step')) await Promise.all(LG([['ja', '/'], ['en', '/en/'], ['zh', '/zh-']]).map(async ([l, pre]) => {
  const root = pre + 'column-bess-earnings', u = root + '-day', at = `[${u}] `, K = box.exports(DC[l]), ym = MS.at(-1), M = J(ym), S = J('sim/' + ym), B = J(`sim/${ym}-bid`), t = M.days.length - 1, V0 = Object.assign(J(ym), { bk: K.split(M, S, S.sets.indexOf('1111')) }), val = (V, d, a) => K.dayVal(V.days[d].a[a][2]);
  const bare = (x) => x.replace(/万円|万日元|¥|k$/g, '');
  const p = await open(u, true, 1366, 900);
  // 9つの管区 × 選び方: 一覧の全部の日の額・管区の札の額・答えの額
  const g = await run(p, `const o = []; for (const m of [1, 2, 0]) { await click('[data-seg="preset"] button', m); for (let a = 0; a < 9; a++) { await click('.sim-ar button', a); o.push([m, a, st(), qa('.dl button.dr .y').map((e) => e.textContent), qa('.sim-ar em').map((e) => e.textContent), q('.sim-a1 strong').textContent, qa('.dl .av').length, qa('.dl .nx').length, q('.sim-cols li.on b').textContent]); } } return o;`);
  { const bad = g.filter(([m, a, s, d, v, x]) => { const k = ['11111', '10010', '00010'][m], V = k === '11111' ? M : K.conv(M, S, k, true), w = ROW[ym].map((r) => money(rnd(r.c[k.slice(0, 4)].reduce((p, c) => p + c, 0) + (k[4] === '1' ? r.cap : 0)), l)); return s.step !== 2 || s.m !== k || s.a !== a || s.ym !== ym || JSON.stringify(d) !== JSON.stringify(V.days.map((_, i) => bare(val(V, i, a)))) || JSON.stringify(v) !== JSON.stringify(w) || !x.includes(w[a]); });
    ok(at + 'はじめは今月（昨日まで）の一覧。9つの管区×3つの選び方の、全部の日の額と札の額が、元の数と同じ', g.length === 27 && !bad.length && g.every((x) => x[6] === 1 && x[7] === (PT ? 1 : 0)), bad.length + ' ' + JSON.stringify(bad[0])); }
  // 途中の月は「月◯万円」と言い切らない
  if (PT) { const x = await run(p, `return [q('.sim-a1 strong').textContent, q('.sim-a1 .w').textContent, qa('.sim-cols li.pt').length, q('.sim-cols li.pt small').textContent]`), d = String(+NOW[PT].upto.slice(8)); ok(at + '途中の月は「◯日まで」と書き、月の額と言い切らない・棒は斜線', !/^(月|当月|Month)/.test(x[0]) && x[1].includes(d) && x[2] === 1 && x[3].includes(d), JSON.stringify(x)); }
  // コマを指すと、決まった1行にその中身
  const pt = await run(p, `const o = [], c = qa('.dl button.dr .ce'); for (let r = 0; r < c.length; r += 3) for (let k = 0; k < 48; k += 3) { const b = y(c[r]); c[r].dispatchEvent(new PointerEvent('pointermove', { bubbles: true, pointerType: 'mouse', clientX: b.left + (k + .5) / 48 * b.width, clientY: b.top + 5 })); const e = y(q('.dl-lc')); o.push([r, k, q('.dl-rd').innerText, Math.abs(e.left - b.left - k / 48 * b.width) < 1.5 && Math.abs(e.width - b.width / 48) < 1.5, y(q('.dl-rd')).height]); } q('.dl-u').dispatchEvent(new PointerEvent('pointerleave', { pointerType: 'mouse' })); return { o, a: st().a, end: q('.dl-rd').innerText };`);
  { const bad = pt.o.filter(([r, k, x, col, h]) => { const e = M.days[r].a[pt.a]; return !x.includes(K.hm(k)) || !x.includes(K.yen(e[1][k])) || !col || h !== pt.o[0][4]; }); ok(at + '一覧のコマ: 指した日と時刻の額が、決まった1行に出て、列の光も合う', pt.o.length === 16 * Math.ceil(M.days.length / 3) && !bad.length && pt.end === DC[l].l_hint, bad.length + JSON.stringify(bad[0])); }
  // 行を押すと、すぐ下にその日。1つだけ開き、もう1度押すと閉じる。前の日・次の日は月をまたぐ
  const od = await run(p, `await click('.sim-ar button', 8); await click('.sim-cols button', qa('.sim-cols button').length - 2); const o = {}, S = () => [st().ym, st().day, qa('.dl .op').length, q('.dl .op') ? +q('.dl .op').previousElementSibling.dataset.n : -1, qa('.dl .dr[aria-expanded="true"]').length], b = (n) => qa('.dl button.dr')[n].querySelector('.d');
    await click(b(5)); o.a = S(); await click(b(9)); o.b = S(); await click(b(9)); o.c = S(); await click(b(0)); await click('.dy-one .dp'); o.d = S(); await click('.dy-one .dn'); o.e = S(); await click('.dy-one .dx'); o.f = S(); o.foc = document.activeElement.className; o.y = scrollY; return o;`), pm = MS[MS.indexOf(LAST) - 1], pl = +J(pm).days.at(-1).d.slice(8);
  if (PT) ok(at + '行を押すと、その日が1つだけ、すぐ下に開く・もう1度で閉じる・前の日と次の日は月をまたぐ', JSON.stringify([od.a, od.b, od.c, od.d, od.e, od.f]) === JSON.stringify([[LAST, 6, 1, 5, 1], [LAST, 10, 1, 9, 1], [LAST, 0, 0, -1, 0], [pm, pl, 1, pl - 1, 1], [LAST, 1, 1, 0, 1], [LAST, 0, 0, -1, 0]]) && od.foc === 'dr', JSON.stringify(od));
  // 開いた1日: 選んだ30分は、管区・市場・日・月を替えても動かない。どの30分を選んでも図の高さが同じ・額の札がその30分の稼ぎ
  const c = await open(`${u}?d=2026-10-31&a=tokyo`, true, 1366, 900), T = J('2026-10').days.at(-1).a[2][1], h = await run(c, `const o = {}, now = () => +q('.dy-ch .pl').getAttribute('aria-valuenow'); o.s = st(); key('Home'); o.v = []; const H = new Set(); for (let n = 0; n < 48; n++) { o.v.push(q('.dy-ch .tg').textContent); H.add(Math.round(y(q('.dy-one')).height)); key('ArrowRight'); } o.h = [...H]; key('Home'); key('ArrowRight'); key('ArrowRight'); key('ArrowRight'); const w = [];
    for (const f of [() => click('.sim-ar button', 8), () => click('[data-seg="preset"] button', 1), () => click('.sim-tg.ng'), () => click('[data-seg="preset"] button', 0), () => click('.dy-one .dp'), () => click('.sim-ar button', 2), () => click('.dy-one .dn')]) { await f(); w.push(now()); } o.w = w; o.st = st();
    const B2 = q('.dy-best'), vis = () => getComputedStyle(B2).visibility === 'visible'; o.b = [vis()]; await click(B2); o.b.push(vis(), now() === R.__sim.kit.best(R.__sim.S.M.days.at(-1).a[2])); o.wx = q('.dy-wx').textContent; o.mix = q('.dy-one .mix').textContent; o.url = location.href === R.__sim.url(); return o;`);
  ok(at + '前の住所 ?d=&a= で、その日が開く・30分の額が元の数と同じ・図の高さが動かない', h.s.step === 2 && h.s.day === 31 && h.s.a === 2 && JSON.stringify(h.v) === JSON.stringify(T.map((e) => K.yen(e))) && h.h.length === 1, JSON.stringify([h.s, h.h, h.v.slice(0, 4)]));
  ok(at + '選んだ30分は、管区・市場・日を替えても動かない・「この日の最高」へ', h.w.every((x) => x === 3) && h.b.join() === 'true,false,true' && h.url, JSON.stringify([h.w, h.b]));
  { const O = J('2026-10'), OS = J('sim/2026-10'), pv = K.parts(Object.assign(O, { bk: K.split(O, OS, OS.sets.indexOf('1111')) }), O.days.length - 1, 2); ok(at + 'その日の中身と天気', pv.every((x) => h.mix.includes(K.rnd(Math.abs(x) / 1000) < 1 ? DC[l].nil : K.dayVal(x))) && h.wx.includes(O.days.at(-1).a[2][3][{ ja: 0, en: 1, zh: 2 }[l]]), JSON.stringify([h.mix, h.wx])); } await c.close();
  // 売り買いがマイナスの日の訳
  for (const [dd, ar, all] of LOSS) { const w = await open(`${u}?d=${dd}&a=${ar}&m=00010`, true, 1366, 700); await sleep(400); const G = `[document.querySelector('.dy-loss').hidden, document.querySelector('.dy-loss').textContent]`, t1 = await w.ev(G); await run(w, `await click('[data-seg="preset"] button', 0); await slp(300)`); const t2 = await w.ev(G); ok(at + `売り買いがマイナスの日だけに訳の1行（${dd}）`, !t1[0] && t1[1] === DC[l].loss && t2[0] === !all && (!all || t2[1] === DC[l].loss), JSON.stringify([t1, t2])); await w.close(); }
  // 自分の値段（左に地図・右に表）。切ると、入る前の段へ
  const by = (k, x, d) => JSON.stringify(K.bidVals(B, d, k, x).map((v) => (v === null ? '—' : K.dayVal(v)))), see = `const Z = () => ({ s: st(), v: (q('.sim-a1 strong') || {}).textContent, map: qa('.sim-l').sort((a, b) => a.dataset.i - b.dataset.i).map((x) => x.querySelector('.v').textContent), url: location.href, o: document.documentElement.scrollWidth - innerWidth, step: R.dataset.step });`;
  const n2 = Math.min(2, M.days.length), X = B.a[1][0], BX = B.a[1][0].m, b1 = await run(p, `${see} const s = q('.sim-ym'); s.value = '${ym}'; s.dispatchEvent(new Event('change', { bubbles: true })); await W(); await click('.sim-ar button', 1); await click('.sim-tg.own'); const o = [Z()]; await click('.sim-map .sim-a[data-i="8"]'); o.push(Z()); await click('.sim-map .sim-a[data-i="1"]'); q('.dy-gx input').value = 3; q('.dy-gx input').dispatchEvent(new Event('input', { bubbles: true })); await click('.dy-gx .pu'); o.push(Z());
    { const e = q('.dy-bid .gp'), b = y(e); e.dispatchEvent(new MouseEvent('click', { bubbles: true, clientX: b.left + b.width * 6.5 / +q('.dy-gx input').max, clientY: b.top + b.height * ${n2 - .5} / ${M.days.length} })); await W(); } o.push(Z()); qa('.dy-gk button')[4].click(); await W(); await click('.sim-tg.by'); o.push(Z()); return o;`), bx = BX ? BX.b[0] : 5;
  ok(at + '自分の値段: はじめは、その月にいちばん多かった値段・管区を替えても値段は動かない（地図も同じ値段の額）', b1[0].step === '3' && b1[0].s.x === bx && b1[0].v === (X.y[t] ? K.dayVal(X.y[t][bx - 1]) : '—') && b1[1].s.x === bx && JSON.stringify(b1[1].map) === by(0, bx, t) && b1[0].o <= 0, JSON.stringify(b1.slice(0, 2)));
  ok(at + '自分の値段: つまみと＋で4円・表の1ますで日と値段・商品と色で見る物', b1[2].s.x === 4 && b1[2].v === (X.y[t] ? K.dayVal(X.y[t][3]) : '—') && /view=bid/.test(b1[2].url) && /x=4/.test(b1[2].url) && b1[3].s.bd === n2 && b1[3].s.x === 7 && b1[3].v === (X.y[n2 - 1] ? K.dayVal(X.y[n2 - 1][6]) : '—') && b1[4].s.kind === '4' && b1[4].s.by === 1 && b1[4].s.x === (B.a[1][4].m ? B.a[1][4].m.b[0] : 5) && /c=p/.test(b1[4].url), JSON.stringify(b1.slice(2)));
  { const w = await open(b1[4].url.replace(BASE, ''), true), z = await run(w, 'return st()'); ok(at + '写したリンクで同じ画面（自分の値段）', JSON.stringify(z) === JSON.stringify(b1[4].s), JSON.stringify([z, b1[4].s])); await w.close(); }
  { const z = await run(p, `await click('.sim-tg.own'); return [st().step, st().ym]`); ok(at + '自分の値段を切ると、入る前の段へ', z[0] === 2 && z[1] === ym, JSON.stringify(z)); }
  ok(at + '台本のエラー0', !p.logs.length, p.logs.join(' / ')); await p.close();
  const M3 = J('sim/2026-03-bid'), low = M3.days.findIndex((d) => d.top[0] < K.topOf(M3, 0)), e = await open(`${u}?view=bid&d=${M3.days[low].d}&a=tokyo&k=1&x=${K.topOf(M3, 0)}`, true), gt = await e.ev(`document.querySelector('.sim-a1').innerText`); ok(at + 'その日の上限より高い値段では、申し込めないと出る', low > 0 && gt.includes('—') && gt.includes(K.yn(M3.days[low].top[0])), gt);
  let f = null, f0 = null; for (const m of IX.months.slice().reverse()) { const b = J(`sim/${m}-bid`); b.a.forEach((A, a) => A.forEach((Y, k) => Y.p.forEach((x, n) => { if (!f && x === null) f = [b.days[n].d, a, b.kinds[k][0]]; if (!f0 && x && Y.b[n][1] === 0) f0 = [b.days[n].d, a, b.kinds[k][0]]; }))); if (f && f0) break; }
  const to = async (x) => { await e.ev(`location.href = '${u}?view=bid&d=${x[0]}&a=${AR[x[1]]}&k=${x[2]}'`); await until(e); return e.ev(`[document.querySelector('.sim-a1').innerText, document.querySelectorAll('.dy-bid .ov em').length, document.querySelector('.dy-sum .bs').textContent]`); };
  if (f) { const x = await to(f); ok(at + '取引が少ない日は、出していないと書く', x[0].includes('—') && x[1] > 0, JSON.stringify([f, x])); }
  if (f0) { const x = await to(f0); ok(at + '1回も買われなかった日は、「どの値段でも買われませんでした」', x[0].includes(DC[l].b_zero) && x[2].includes(DC[l].b_zero), JSON.stringify([f0, x])); } else ok('1回も買われなかった日が、元の数に在る', false);
  ok(at + '台本のエラー0（2）', !e.logs.length, e.logs.join('/')); await e.close();
}));

// ⑪段の行き来（中島さん 2026-12-31「最初は 左：日本地図、右：選んだ管区の毎月。毎月を選ぶと 左：その管区の毎月グラフ 右 …毎日」「いきなり地図のトップに戻るボタンも欲しい」）
if (PART('step')) await Promise.all(LG([['ja', '/'], ['en', '/en/'], ['zh', '/zh-']]).map(async ([l, pre]) => {
  const root = pre + 'column-bess-earnings', at = `[${root}] `, c = await open(root, true, 1366, 700);
  const now = `const see = () => ({ step: +R.dataset.step, ym: st().ym, a: st().a, day: st().day, cards: qa('.sim-card').map((e) => e.offsetHeight ? 1 : 0).join(''), cur: qa('.sim-vw a').findIndex((e) => e.hasAttribute('aria-current')), box: JSON.stringify(y(q('.sim-vw')).width | 0), home: qa('.sim-home').some((e) => e.offsetHeight && getComputedStyle(e).visibility === 'visible' && y(e).top >= 0 && y(e).bottom <= innerHeight), top: Math.round(y(q('.sim-hd')).top), over: document.documentElement.scrollWidth - innerWidth });`;
  // 今月の棒の額が now.json と同じ（9つの管区）
  if (PT) { const v = await run(c, `const o = []; for (let a = 0; a < 9; a++) { await click('.sim-map .sim-a[data-i="' + a + '"]'); o.push([qa('.sim-cols li').at(-1).querySelector('button').getAttribute('aria-label'), qa('.sim-cols li').at(-1).className]); } return o;`), w = ROW[PT].map((r) => money(rnd(r.c['1111'].reduce((a, b) => a + b, 0) + r.cap), l)); ok(at + '今月（途中）の棒の額が、now.json と同じ', v.every((x, a) => x[0].endsWith(' ' + w[a]) && x[1].includes('pt')), JSON.stringify([v, w])); }
  const nav = await run(c, `${now} await click('.sim-map .sim-a[data-i="8"]'); const o = [see()]; const tm = async (f, done) => { const t0 = performance.now(); f(); for (let i = 0; i < 2000 && !done(); i++) await new Promise((r) => setTimeout(r, 1)); return Math.round(performance.now() - t0); }, T = {};
    await slp(600); const col = qa('.sim-cols button').find((b) => b.dataset.ym === '2026-10'); col.dispatchEvent(new PointerEvent('pointerover', { bubbles: true, pointerType: 'mouse' })); await slp(400); for (const m of [st().ym, '2026-10', st().ym === '2026-12' ? '2026-11' : '2026-12', '2026-10']) { await click(qa('.sim-cols button').find((b) => b.dataset.ym === m)); if (R.dataset.step !== '1' || st().ym !== m || !q('.sim-dayl').classList.contains('tap')) throw new Error('月の棒の1回目で進んだ ' + m); }
    T.step = await tm(() => col.click(), () => R.dataset.step === '2' && qa('.dl button.dr').length === 31 && !R.hasAttribute('aria-busy')); await W(); o.push(see());
    T.area = await tm(() => qa('.sim-ar button')[3].click(), () => q('.sim-a1 .n').textContent === qa('.sim-ar button span')[3].textContent && !R.hasAttribute('aria-busy')); T.month = await tm(() => qa('.sim-cols button').find((b) => b.dataset.ym === '2026-07').click(), () => st().ym === '2026-07' && !R.hasAttribute('aria-busy') && R.__sim.S.M.ym === '2026-07'); await W(); o.push(see());
    await click(qa('.dl button.dr')[20].querySelector('.d')); window.scrollBy(0, 500); for (let i = 0; i < 60 && !q('.sim-band').classList.contains('on'); i++) await slp(50); await slp(250); o.push(see()); await click(qa('.sim-home').find((e) => y(e).top >= 0 && getComputedStyle(e).visibility === 'visible')); o.push(see());
    await click('.sim-vw a', 1); o.push(see()); await click('.sim-hd .sim-home'); o.push(see()); await click('.sim-tg.own'); o.push(see()); await click('.sim-hd .sim-home'); o.push(see());
    await click('.sim-vw a', 1); window.scrollTo(0, 900); await slp(200); await click(document.querySelector('nav.sim-rail li:first-child a')); o.push(see()); return { o, T };`), o = nav.o;
  ok(at + '月の棒 → その管区の毎日 → 札と棒で替わる → 日を開いた長い一覧の途中からも、自分の値段からも、左のいちばん上のボタンからも、1回で地図へ（管区と月はそのまま）', o.map((x) => x.step).join('') === '1222121311' && [[0, 8, LAST], [1, 8, '2026-10'], [2, 3, '2026-07'], [3, 3, '2026-07'], [4, 3, '2026-07'], [8, 3, '2026-07'], [9, 3, '2026-07']].every(([i, a, m]) => o[i].a === a && o[i].ym === m) && [4, 6, 8, 9].every((i) => o[i].top >= 0 && o[i].top < 200 && !o[i].day) && [1, 2, 3, 5, 7].every((i) => o[i].home) && o.every((x) => x.over <= 0 && x.box === o[0].box), JSON.stringify(o));
  ok(at + '段ごとに、出る板が決まっている（1＝地図と棒・2＝棒と一覧・3＝地図と表）', o.every((x) => x.cards === { 1: '1100', 2: '0110', 3: '1001' }[x.step] && x.cur === (x.step === 3 ? -1 : x.step - 1)), JSON.stringify(o.map((x) => [x.step, x.cards, x.cur])));
  console.log(`${at}押してから替わるまで（先に読んだ後）: 段①→② ${nav.T.step}ms・管区の札 ${nav.T.area}ms・月 ${nav.T.month}ms`); ok(at + '押してから絵が替わるまで1秒以内', Object.values(nav.T).every((x) => x < 1000), JSON.stringify(nav.T));
  // ブラウザの「戻る」で前の段へ・「進む」で戻る・読み直しても同じ画面
  { const b = await run(c, `${now} await click('.sim-cols button', 5); await click('.sim-cols button', 5); const o = [see()]; await click('.sim-ar button', 5); o.push(see()); history.back(); await slp(300); await W(); o.push(see()); history.forward(); await slp(300); await W(); o.push(see()); return o;`); await c.ev('location.reload()'); await until(c); const r = await run(c, `${now} return see()`);
    ok(at + '「戻る」で前の段・「進む」で元・読み直しても同じ', b.map((x) => x.step).join('') === '2212' && b[2].a === 3 && b[3].a === 5 && b[3].ym === b[1].ym && r.step === 2 && r.a === 5 && r.ym === b[1].ym, JSON.stringify([b, r])); }
  ok(at + '台本のエラー0', !c.logs.length, c.logs.join(' / '));
  // 前の住所が全部開く
  const end = MS.at(-1), lastD = +J(end).days.at(-1).d.slice(8), old = [['', '?ym=2026-09&area=tokyo&m=10010&ng=1&v=net', [1, '2026-09', 2, 0, '10010', 1]], ['', '', [1, LAST]], ['-day', '', [2, end]], ['-day', '?d=2026-10-05&a=kyushu&t=20', [2, '2026-10', 8, 5]], ['-day', '?view=month&ym=2026-08&area=chubu', [2, '2026-08', 3, 0]], ['-day', '?view=30&area=kansai', [2, end, 5, lastD]], ['-day', '?view=bid&d=2026-11-03&a=tohoku&k=5&x=4&c=p', [3, '2026-11', 1]], ['', '?view=month&ym=2026-06&area=shikoku', [2, '2026-06', 7, 0]], ['-day', '?view=map&ym=2026-06&area=shikoku', [1, '2026-06', 7, 0]], ['', '?ym=2099-01&area=mars', [1, LAST]]];
  for (const [p, qs, w] of old) { await c.ev(`sessionStorage.clear(); location.href = '${root}${p}${qs}'`); await until(c); const z = await run(c, `const s = st(); return [s.step, s.ym, s.a, s.day, s.m, s.view]`); ok(at + `前の住所 ${p}${qs}`, w.every((x, i) => x === z[i]), JSON.stringify([w, z])); }
  // view=30（市場ノートの「昨日の売上を見る」の行き先）は、この訪問で前の月を見ていても、いちばん新しい日が開く
  { await c.ev(`sessionStorage.clear(); location.href = '${root}-day?ym=${end}'`); await until(c); await run(c, `${now} await click(qa('.sim-cols button').find((b) => b.dataset.ym === '2026-08')); return 1`); await c.ev(`location.href = '${root}-day?view=30'`); await until(c); const z = await run(c, `const s = st(); return [s.step, s.ym, s.day]`); ok(at + '前の月を見た後でも、view=30 はいちばん新しい日', z[0] === 2 && z[1] === end && z[2] === lastD, JSON.stringify(z)); }
  // 7つの幅: 横にはみ出さない・押せる物は高さ36以上（指の幅）・字の札がはみ出さない
  for (const [p, s] of [[`?ym=${LAST}&area=kyushu`, 1], [`-day?ym=${end}&area=hokkaido`, 2], ['-day?d=2026-10-05&area=hokuriku', 2], [`-day?view=bid&area=hokuriku&ym=${LAST}`, 3]]) { await c.ev(`sessionStorage.clear(); location.href = '${root}${p}'`); await until(c); for (const w of [1920, 1440, 1366, 1280, 1024, 768, 390]) { await c.size(w, 844); await sleep(180);
    const z = await run(c, `const cut = [...document.querySelectorAll('.sim-vw a,.sim-home,.sim-ar button,.dy-one .ot button,nav.sim-rail a,.sim-a1 strong,.sim-hd .sim-a1')].filter((e) => e.offsetHeight && e.scrollWidth > e.clientWidth + 1).map((e) => e.className + e.textContent), small = qa('.sim-vw a,.sim-home,.sim-ar button,.dy-one .ot button,.sim-pk button,.sim-band button').filter((e) => e.offsetHeight && e.offsetHeight < 34).map((e) => e.className + e.offsetHeight); const a1 = q('.sim-hd .sim-a1'); if (a1.scrollHeight > a1.clientHeight + 3) cut.push('答えが枠より高い ' + a1.scrollHeight + '/' + a1.clientHeight); { const B = qa('.sim-cols b').filter((e) => getComputedStyle(e).visibility === 'visible' && e.offsetHeight).map((e) => [e.textContent, y(e)]); for (let i = 1; i < B.length; i++) if (B[i][1].left < B[i - 1][1].right - 2 && Math.abs(B[i][1].top - B[i - 1][1].top) < 14) cut.push('棒の額が重なる ' + B[i - 1][0] + '・' + B[i][0]); } return { s: st().step, over: document.documentElement.scrollWidth - innerWidth, cut, small, rows: qa('.dl button.dr').filter((e) => e.offsetHeight >= 24).length };`);
    ok(at + `${p} ${w}幅: 横にはみ出さず、字が切れない`, z.s === s && z.over <= 0 && !z.cut.length && (w > 767 || !z.small.length) && (s !== 2 || z.rows === J(MS.at(-1)).days.length || z.rows >= 28), JSON.stringify(z)); } await c.size(1366, 700); }
  // スマホ: 月を押すと、一覧の頭が見える所まで送る・帯が出て、地図へ1回で戻る
  await c.size(390, 844); await c.ev(`sessionStorage.clear(); location.href = '${root}?area=kyushu'`); await until(c); const mb = await run(c, `${now} const y1 = scrollY; await click('.sim-cols button', 6); if (R.dataset.step !== '1' || scrollY !== y1) throw new Error('スマホ: 月の棒の1回目で動いた'); await click('.sim-cols button', 6); await slp(300); const o = [see(), Math.round(y(q('.c3')).top), q('.sim-band').classList.contains('on')]; await click('.sim-band .sim-home'); o.push(see(), scrollY); return o;`);
  ok(at + ' スマホ: 月を2回押すと一覧の頭が見え、帯から地図へ1回で戻る', mb[0].step === 2 && mb[1] >= 40 && mb[1] < 200 && mb[2] && mb[3].step === 1 && mb[3].top >= 0 && mb[3].top < 200, JSON.stringify(mb));
  await c.close();
}));

ws.close(); srv.close();
console.log(bad.length ? `NG ${bad.length}／${n}` : `OK 売上ラボの頁 ${LIST.length} 本（${n} の確かめ・${LAST}）`);
process.exit(bad.length ? 1 : 0);
