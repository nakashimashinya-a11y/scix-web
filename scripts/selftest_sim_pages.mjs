// 売上ラボの頁（8頁×日英中）を、本物の Chrome（ヘッドレス）で開いて確かめる試験（2026-12-27）。
// 部品（sim-earn.js・theme.css）だけ新しく頁が前の版のまま出ると、操作盤が1つも出ない。それを公開の前に止める。
//   node scripts/selftest_sim_pages.mjs        CHROME_BIN=/path/to/chrome …（Chrome が無ければ飛ばす） SHOTS=/dir … 画像も撮る
//   分けて流す: PART=pages（①〜④）・shape（⑤〜⑧）・day（⑨⑩）
// 見ること: ①部品が動く・台本のエラーと警告が0・部品が1つ無い頁でも動く ②台本が動く前の数（HTML に焼いた数）が動いた後も同じ順で残り、research/earnings/data.json と同じ
//   ③頁が読む sim.css・sim.js・sim-earn.js・sim-day.js の印（?v=）が、いまのファイルの中身と同じ ④行き先は3つだけ（読む5頁では、その下に「計算のしかた」）・読む5頁には行き来の1段
//   ⑤「どこで、いくら？」は 1366×700 と 1280×720 で下の1行まで見え、同じ額が2度出ない（地図と答えの同じ管区は除く） ⑥スマホ（390×760）は横にはみ出さず、答えと地図の上半分が最初の画面に入る
//   ⑦台本が動かない時も、焼いた図が残る ⑧目盛りはどの選び方でも動かず、棒の高さは額に比例する・選んだ物（管区・月・市場・待機・見る額）の額が data.json と同じ（でたらめな60通り）・住所・行き来・マーケットからの道で同じ画面になる
//   ⑨「1日」の市場の入/切・ネガポジ・自分の値段の額が、research/bess-day/sim の元の数と全部の日で同じ・目盛りはその月の中で動かない ⑩「1日」を実際に押して、額・地図・天気・住所・控えが替わる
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
const money = (v, l) => (v < 0 ? '−' : '') + (l === 'en' ? '¥' + (Math.abs(v) / 100).toFixed(2) + 'M' : Math.abs(v).toLocaleString('en-US') + (l === 'ja' ? '万円' : '万日元'));

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg' };
const srv = http.createServer((q, r) => {
  let u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') u = '/index.html';
  let cut = false; if (u.startsWith('/__cut')) { cut = true; u = u.slice(6); }
  let f = path.join(ROOT, u); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); if (!path.extname(f)) f += '.html';
  if (!f.startsWith(ROOT) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  let b = fs.readFileSync(f);
  if (cut) b = Buffer.from(b.toString('utf8').replace(/class="sim-prev"/g, 'class="x-gone"'));   // 頁だけ前の版の時のまね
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
  ok(at + '行き先のボタン6つが、枠つきで全部見える（毎日・30分ごとの頁では「売上を見る」を選んだ見え方）', JSON.stringify(rail.h) === JSON.stringify(go) && JSON.stringify(rail.cur) === JSON.stringify([go.indexOf(url.endsWith('-actuals') ? root + '-skill' : url.endsWith('-day') ? root : url)]) && rail.see.every(Boolean) && !rail.old && btn, JSON.stringify(rail) + btn);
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
    ok(at + '選ぶ所と図が動く', R.ready === '1' && R.sw === 7 && R.ch === 3 && R.bars === 12, JSON.stringify(R));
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
const dayMoney = (y, l) => { const t = Math.floor(Math.abs(y) / 1000 + 0.5 + 1e-9), s = y < 0 && t ? '−' : ''; return l === 'en' ? `${s}¥${t.toLocaleString('en-US')}k` : `${s}${Math.floor(t / 10).toLocaleString('en-US')}.${t % 10}${l === 'ja' ? '万円' : '万日元'}`; };
if (PART('shape')) await Promise.all([['ja', '/'], ['en', '/en/'], ['zh', '/zh-']].map(async ([l, pre]) => {
  const u = pre + 'column-bess-earnings', at = `[${u}] `;
  for (const [w, h] of [[1366, 700], [1280, 720]]) { const c = await open(u, true, w, h);
    const r = await c.ev(`(async () => { const q = (s) => document.querySelector(s), y = (e) => e.getBoundingClientRect(), v = () => [...document.querySelectorAll('.sim-map .v')].map((e) => e.textContent).join(); const o = { rail: y(q('nav.sim-rail')).top > 40, pk: y(q('.sim-pk')).bottom <= innerHeight, ans: y(q('.sim-a1')).bottom, map: y(q('.sim-map')).bottom, bars: y(q('.sim-cols')).bottom, foot: y(q('.sim-foot')).bottom, h: innerHeight, over: document.documentElement.scrollWidth - innerWidth };
      // 同じ額が、画面に2度出ない（地図と答えの同じ管区は除く）。棒の額は単位なしの字なので、数だけにして比べる。選んだ月の棒の上にも、その額が出る（中島さん 2026-12-27「選んでる縦棒に数字がない」）
      const own = q('.sim-a1 strong').textContent.replace(/^(月|毎月|每月)\\s*|\\s*a month$/g, '').trim(), text = q('.sim-a1').innerText + q('.sim-two').innerText;
      o.own = own; o.n = text.split(own).length - 1; o.on = q('.sim-cols li.on b').textContent; const num = (x) => +x.replace(/[^\\d.]/g, ''); o.once = o.n === 2 && Math.abs(num(own) - num(o.on)) <= 0.051; const lb = y(q('.sim-cols li.on b')), tp = [...document.querySelectorAll('.sim-cols li.on .p i')].map((e) => y(e)).filter((e) => e.height > 0.5); o.lb = Math.round(Math.min(...tp.map((e) => e.top)) - lb.bottom); o.pm = [...document.querySelectorAll('.pk-m button')].map((e) => Math.min(y(e).width, y(e).height)); o.once = o.once && o.lb >= 0 && o.lb <= 8 && o.pm.length === 2 && Math.min(...o.pm) >= 44 && q('.sim-ym').value === document.querySelector('.sim-cols li.on button').dataset.ym; o.fig = [...document.querySelectorAll('.sim-v .sim-card')].filter((e) => e.offsetHeight).length;
      const a0 = q('.sim-a1').textContent, v0 = v(); document.querySelectorAll('.sim-ch button')[1].click(); await new Promise((r) => setTimeout(r, 300)); o.moved = a0 !== q('.sim-a1').textContent && v0 !== v(); o.y = scrollY; return o; })()`);
    ok(at + `${w}×${h} で、答え・地図・棒・下の1行まで見え、市場を替えると動く`, r.rail && r.pk && r.ans < r.h && r.map < r.h && r.bars < r.h && r.foot <= r.h && r.over <= 0 && r.moved && r.y === 0, JSON.stringify(r));
    ok(at + `${w}×${h} 同じ額が2度出ない・選んだ棒のすぐ上に額・月のボタンは44px以上・図は2つ`, r.once && r.fig === 2, JSON.stringify(r)); await c.close(); }
  { const c = await open(u + '-day', true), a = BDM.days.at(-1).a, v = a.map((x) => x[2]), i = v.indexOf(Math.max(...v)), r = await c.ev(`[document.querySelector('[data-sim-day]').dataset.d, document.querySelector('[data-sim-day] .sim-a1 strong').textContent, [...document.querySelectorAll('[data-sim-day] .sim-map .v')].map((e) => e.textContent), document.querySelectorAll('[data-sim-day] .sim-pk').length]`);
    ok(at + '「1日」の額が元の数と同じ', r[0] === BDL && r[1] === dayMoney(v[i], l) && JSON.stringify(r[2]) === JSON.stringify(v.map((x) => dayMoney(x, l))) && r[3] === 1, JSON.stringify(r));
    // 毎日: 棒の高さ（市場の色を足した物）が、その日の額に比例し、目盛りは9つの管区の最大の額。選んだ日だけ青い札
    const g = await c.ev(`(async () => { document.querySelectorAll('.sim-vw a')[1].click(); for (let i = 0; i < 60 && !document.querySelector('.dy-grid li'); i++) await new Promise((r) => setTimeout(r, 50)); await new Promise((r) => setTimeout(r, 500)); return [...document.querySelectorAll('.dy-grid li')].map((e) => { const h = e.querySelector('.p').getBoundingClientRect().height; return [[...e.querySelectorAll('.p i')].reduce((s, x) => s + x.getBoundingClientRect().height, 0) / h, e.querySelector('b').textContent, e.className.split(' ').includes('on'), e.querySelectorAll('.p i').length]; }); })()`), dv = BDM.days.map((x) => x.a[i][2]), dt = Math.ceil(Math.max(...BDM.days.flatMap((x) => x.a.map((y) => y[2]))) / 1e5 - 1e-3) * 1e5;
    ok(at + '「毎日」の棒の高さが、その日の額に比例し、選んだ日だけ青い札', g.length === dv.length && g.every((x, k) => Math.abs(x[0] - Math.max(0, dv[k]) / dt / 1.01) < 0.006 && x[2] === (k === dv.length - 1) && x[3] === 6) && g.at(-1)[1] === dayMoney(dv.at(-1), l), JSON.stringify(g.map((x, k) => [x[0].toFixed(3), (dv[k] / dt / 1.01).toFixed(3), x[1]]))); await c.close(); }
  { const c = await open(u, true, 390, 760), r = await c.ev(`(() => { const y = (s) => document.querySelector(s).getBoundingClientRect(), m = y('.sim-map'); return { over: document.documentElement.scrollWidth - innerWidth, rail: y('nav.sim-rail').height, ans: y('.sim-a1').bottom, half: (m.top + m.bottom) / 2, h: innerHeight, order: [y('nav.sim-rail').top, y('.sim-a1').top, y('.sim-ch').top, y('.sim-map').top, y('.sim-cols').top, y('.pk-more').top, y('.sim-foot').top], dk: [...document.querySelectorAll('.sim-dk,.sim-bd')].filter((e) => e.offsetHeight).length }; })()`);
    ok(at + ' スマホ: 上から 行き先・答え・市場・地図・棒・細かく選ぶ・下の1行、答えと地図の上半分が最初の画面', r.over <= 0 && r.rail <= 104 && r.half <= r.h && r.order.every((x, i) => !i || x > r.order[i - 1]) && !r.dk && !c.logs.length, JSON.stringify(r)); await c.close(); }
  // 「これからどうなる？」: 答え1行・近い順の5行（PC は1行ずつ）・残りは畳む・図は1つ。題を押すと、畳んだ中のその予定が開く。過ぎた予定は隠れる
  for (const [w, h] of [[1366, 700], [1280, 720], [390, 844]]) { const c = await open(u + '-build', true, w, h), pc = w > 767; const r = await c.ev(`(async () => { const q = (s) => document.querySelector(s), qa = (s) => [...document.querySelectorAll(s)], y = (e) => e.getBoundingClientRect(), o = { over: document.documentElement.scrollWidth - innerWidth, h: innerHeight, foot: y(q('.sim-plan .sim-foot')).bottom, last: y(qa('.pl-t>li:not([hidden])').at(-1)).bottom, rows: qa('.pl-t>li:not([hidden])').map((e) => [e.dataset.until, Math.round(y(e).height), [...e.children].every((x) => x.scrollWidth <= x.clientWidth + 1 || getComputedStyle(x).display === 'inline')]), all: qa('.pl-l>li').length, open: qa('.sim-plan details[open]').length, figs: qa('figure.c56fig').filter((e) => !e.closest('details:not([open])')).length, old: qa('.sim-plan-ax,.sim-eff,.sim-plan .k').length, src: qa('.pl-l a[target="_blank"]').length };
    qa('.pl-t a')[2].click(); await new Promise((r) => setTimeout(r, 250)); const e = q(qa('.pl-t a')[2].hash); o.jump = q('.sim-plan details').open && y(e).top >= 0 && y(e).top < innerHeight;
    const part = (await (await fetch('/sim.js')).text()).match(/document\\.querySelectorAll\\('\\.sim-plan \\.pl-t'\\)[\\s\\S]*?\\n  \\}\\);/), was = qa('.pl-t>li:not([hidden])').map((e) => e.dataset.until), ids = () => qa('.pl-t>li:not([hidden]) a').map((e) => e.hash), b4 = ids();
    qa('.pl-t>li')[0].dataset.until = '2000-01-01'; if (part) new Function('today', part[0])('2026-12-28'); const af = ids(); o.next = !!part && was.length === 5 && af.length === 5 && b4.slice(1).join() === af.slice(0, 4).join() && !b4.includes(af[4]); return o; })()`);
    ok(at + ` これからどうなる ${w}幅: 近い順の5行（過ぎると次の1つが出る）・残りは畳む・図は1つ・題を押すとその予定が開く`, r.over <= 0 && r.rows.length === 5 && r.rows.every((x, i) => (!pc || x[1] <= 56) && x[2] && r.rows[0][0] <= x[0]) && r.all === r.src + 1 && r.src >= 5 && !r.open && r.next && r.figs === 1 && !r.old && r.jump && (pc ? r.foot <= r.h : r.last <= r.h + 20), JSON.stringify(r)); await c.close(); }
  for (const p of ['-markets', '-areas', '-sources', '-build', '-actuals', '-skill']) { const c = await open(u + p, true, 390, 760), r = await c.ev(`[document.documentElement.scrollWidth - innerWidth, [...document.querySelectorAll('.sim-pk')].filter((e) => !e.closest('.sim-off') && !e.offsetHeight).length]`); ok(at + p + ' スマホで横にはみ出さず、選ぶ所が出ている', r[0] <= 0 && !r[1] && !c.logs.length, JSON.stringify(r) + c.logs.join('/')); await c.close(); }
  { const c = await open(u + '-day', true, 390, 760), r = await c.ev(`(() => { const y = (s) => document.querySelector('[data-sim-day] ' + s).getBoundingClientRect(), m = y('.sim-map'); return { over: document.documentElement.scrollWidth - innerWidth, half: (m.top + m.bottom) / 2, h: innerHeight, order: [y('.sim-a1').top, y('.dy-when').top, y('.dy-gm').top, y('.sim-map').top, y('.dy-ch').top, y('.pk-more').top, y('.dy-gv').top, y('.sim-foot').top], dk: document.querySelectorAll('.sim-dk,.sim-bd').length }; })()`);
    ok(at + '-day スマホ: 上から 答え・日と月・市場・地図・図・細かく選ぶ・見方・下の1行、答えと地図の上半分が最初の画面', r.over <= 0 && r.half <= r.h && r.order.every((x, i) => !i || x > r.order[i - 1]) && !r.dk && !c.logs.length, JSON.stringify(r) + c.logs.join('/')); await c.close();
    const d = await open(u + '-day', false, 1280, 900), k = await d.ev(`[[...document.querySelectorAll('.sim-pk')].every((e) => !e.offsetHeight), document.querySelector('.dy-ch').offsetHeight > 200, document.querySelector('.sim-a1').offsetHeight > 30]`); ok(at + '-day 台本が動かない時は、押しても動かない物を出さず、答えと図が残る', k.every(Boolean), JSON.stringify(k)); await d.close(); }
  { const d = await open(u, false, 1280, 900), k = await d.ev(`[document.querySelector('.sim-a1').offsetHeight > 30, document.querySelector('.sim-map').getBoundingClientRect().height > 200, [...document.querySelectorAll('.sim-pk')].every((e) => !e.offsetHeight)]`); ok(at + ' 台本が動かない時は、押しても動かない物を出さず、答えと図が残る', k.every(Boolean), JSON.stringify(k)); await d.close(); }
}));

// ⑧選んだ物が、住所・頁の行き来・マーケットからの道で、同じ画面になる（中島さん 2026-12-27「売上ラボのボタン、試算するのボタンを押した時画面違う。この毎月の棒グラフほしい」）
// 押す順番で額が変わらない（中島さん 2026-12-28）: 「細かく選ぶ」を閉じたまま見えている物（月・管区・選び方の札・料金のスイッチ）が同じなら、額はいつも同じ。地図・棒・上の額もそろう
if (PART('shape')) for (const [w, h] of [[1366, 768], [390, 760]]) { const b = await open('/column-bess-earnings?ym=2026-11&area=kyushu&m=11111', true, w, h), r = await b.ev(`(() => {
    const R = document.querySelector('[data-sim-tool]'), q = (s) => [...R.querySelectorAll(s)], keep = history.replaceState, open = {}, shut = {}, bad = []; history.replaceState = () => {}; let z = 7; const rnd = (n) => { z = (z * 1103515245 + 12345) % 2147483648; return Math.floor(z / 2147483648 * n); };
    const vis = (e) => { const d = e.closest('details'); return (!d || d.contains(e.closest('summary'))) && e.getBoundingClientRect().height > 0; }, sw = q('.sim-tg'), out = sw.filter(vis), n0 = (t) => String(t || '').replace(/[^\\d−]/g, '');
    for (let i = 0; i < 2500; i++) { const all = [...q('.sim-ch button'), ...sw, ...sw, ...q('.sim-prev,.sim-next'), ...q('.sim-cols li button').slice(-3), ...q('.sim-a').slice(-3)].filter((x) => !x.disabled); all[rnd(all.length)].dispatchEvent(new MouseEvent('click', { bubbles: true }));
      if (q('.sim-two')[0].hidden) continue; const on = (x) => x.getAttribute('aria-pressed') === 'true' || x.getAttribute('aria-checked') === 'true' ? 1 : 0, at = R.querySelector('.sim-ym').value + q('.sim-a').filter(on).map((x) => x.dataset.i), v = R.querySelector('.sim-a1 strong').textContent, pre = q('.sim-ch button').map(on).join('');
      const k = at + sw.map(on).join(''); if ((open[k] = open[k] || v) !== v) bad.push(['細かく', k, open[k], v]);
      if (pre !== '000') { const c = at + '/' + pre + '/' + out.map(on).join(''); if ((shut[c] = shut[c] || v) !== v) bad.push(['閉じた時', c, shut[c], v]); }
      const m = q('.sim-l').find((x) => x.dataset.i === R.querySelector('.sim-a.on').dataset.i).querySelector('.v').textContent, bar = R.querySelector('.sim-cols li.on b').textContent; if (n0(m) !== n0(v) || n0(bar) !== n0(v)) bad.push(['地図・棒', k, v, m, bar]); }
    history.replaceState = keep; return { n: Object.keys(open).length, net: out.some((x) => x.matches('.net')), bad: bad.length, eg: bad.slice(0, 3) }; })()`);
  ok(`[売上ラボ ${w}幅] でたらめに2,500回押しても、見えている選び方が同じなら同じ額（料金のスイッチは、いつも見える）`, r.n > 200 && r.net && r.bad === 0, JSON.stringify(r)); await b.close(); }

// 毎月の棒は、どの月を選んでも、続いた12か月（中島さん 2026-12-28 の写し: 2025年11月を選ぶと、残りの4本に前に見ていた 2026年8〜11月が残っていた）。選んだ月の中身の額は data.json と同じで、0円の市場が在る時は訳が出る
if (PART('shape')) { const b = await open('/column-bess-earnings?ym=2026-11&area=tohoku&m=11111', true, 1366, 700), r = await b.ev(`(() => { const q = (s) => document.querySelector('[data-sim-tool] ' + s), qa = (s) => [...document.querySelectorAll('[data-sim-tool] ' + s)], keep = history.replaceState, o = []; history.replaceState = () => {};
    for (const p of [0, 1, 2]) { qa('.sim-ch button')[p].click(); for (const ym of [...q('.sim-ym').options].map((x) => x.value).reverse()) { const s = q('.sim-ym'); s.value = ym; s.dispatchEvent(new Event('change', { bubbles: true }));
      o.push([p, ym, qa('.sim-cols li button').map((x) => x.dataset.ym), qa('.sim-cols li.on').length, qa('.sim-keys.mix span:not(:has(.gr))').map((x) => x.textContent.replace(/[^\\d−]/g, '')), !!q('.sim-keys.mix small'), qa('.sim-cols em').map((x) => x.textContent.trim()).join()]); } }
    history.replaceState = keep; return o; })()`), i = 1, bad = [];
  for (const [p, ym, ms, on, mix, why, em] of r) { const at = D.months.indexOf(ms[0]), x = D.data[ym][i], key = ['1111', '1001', '0001'][p], v = [...key].map((k, j) => k === '1' ? rnd(x.c[key][j]) : null).filter((y) => y !== null).concat(p ? [] : [rnd(x.cap)]);
    if (ms.length !== 12 || at < 0 || JSON.stringify(ms) !== JSON.stringify(D.months.slice(at, at + 12)) || !ms.includes(ym) || on !== 1 || em !== ms.map((m) => +m.slice(5) + '月').join()) bad.push(['12か月', p, ym, ms]);
    if (p < 2 && (JSON.stringify(mix) !== JSON.stringify(v.map((y) => String(y).replace('-', '−'))) || why !== v.includes(0))) bad.push(['中身', p, ym, mix, v, why]); }
  ok('[売上ラボ] どの月を選んでも続いた12か月・選んだ月の中身が data.json と同じ', r.length === D.months.length * 3 && !bad.length, bad.length + JSON.stringify(bad.slice(0, 2))); await b.close(); }

if (PART('shape')) { const SEE = `(() => { const r = document.querySelector('[data-sim-tool]'); return { st: JSON.stringify(r.__sim.state()), bars: r.querySelectorAll('.sim-cols li').length, t: r.querySelector('.sim-a1').innerText + r.querySelector('.sim-two').innerText + r.querySelector('.sim-foot').innerText, on: [...r.querySelectorAll('.sim-a')].filter((x) => x.classList.contains('on')).map((x) => +x.dataset.i).join(), ch: [...r.querySelectorAll('.sim-ch button')].findIndex((x) => x.getAttribute('aria-pressed') === 'true'), more: r.querySelector('.pk-more').open, url: location.href, u: r.__sim.url() }; })()`;
  const want = (ym, m, ng, view) => D.data[ym].map((r) => { const k = m.slice(0, 4), c = m[4] === '1', no = !ng && m[3] === '1' && m.slice(0, 3) !== '000'; return rnd(view ? (no ? r.net_ng0 : r.net)[k] + (c ? r.cap_net : 0) : (no ? r.combos_ng0 : r.c)[k].reduce((a, b) => a + b, 0) + (c ? r.cap : 0)); });
  await Promise.all([['ja', '/column-bess-earnings', '/column-bess-earnings-areas'], ['en', '/en/column-bess-earnings', '/en/column-bess-earnings-areas'], ['zh', '/zh-column-bess-earnings', '/zh-column-bess-earnings-areas']].map(async ([l, url, tab]) => {
    const p = await open(url, true, 1366, 700), at = `[${url}] `, s0 = await p.ev(SEE), top = REV.indexOf(Math.max(...REV)), S = (x) => JSON.parse(x.st), same = (x, a, ym, m, ng, view) => x.t.includes(money(want(ym, m, ng, view)[a], l));
    ok(at + 'はじめは、その月にいちばん多い管区と毎月の棒', s0.bars === 12 && S(s0).open === top && s0.on === String(top) && s0.ch === 0 && !s0.more, JSON.stringify(s0));
    const tap = (js) => p.ev(`(() => { const r = document.querySelector('[data-sim-tool]'), q = (s) => r.querySelector(s), qa = (s) => [...r.querySelectorAll(s)]; ${js} })()`);
    await tap(`q('.sim-a[data-i="8"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`); const s1 = await p.ev(SEE);
    ok(at + '地図を押すと、その管区の答えと棒・住所に替わる', S(s1).open === 8 && s1.on === '8' && s1.t !== s0.t && same(s1, 8, LAST, '11111', true, 0) && s1.url === s1.u && /area=kyushu/.test(s1.url), JSON.stringify(s1));
    const M9 = D.months.at(-3); await tap(`q('[data-ym="${M9}"]').click()`); const s2 = await p.ev(SEE); ok(at + '棒を押すと、その月に替わる', S(s2).ym === M9 && same(s2, 8, M9, '11111', true, 0) && s2.bars === 12, JSON.stringify(s2));
    await tap(`q('.sim-prev').click()`); const s3 = await p.ev(SEE); ok(at + '◀ で前の月', S(s3).ym === D.months.at(-4) && same(s3, 8, D.months.at(-4), '11111', true, 0), JSON.stringify(s3)); const ym3 = await p.ev(`document.querySelector('.sim-ym').value`), Y = D.months.at(-6); await tap(`const s = q('.sim-ym'); s.value = '${Y}'; s.dispatchEvent(new Event('change', { bubbles: true }))`); const s5 = await p.ev(SEE); ok(at + '月の一覧で選ぶと、その月に替わる', ym3 === D.months.at(-4) && S(s5).ym === Y && same(s5, 8, Y, '11111', true, 0) && s5.url === s5.u, JSON.stringify(s5));
    await tap(`q('[data-ym="${LAST}"]').click()`);
    await tap(`qa('.sim-ch button')[1].click()`); const s4 = await p.ev(SEE); ok(at + '一次＋卸だけ', S(s4).m === '10010' && s4.ch === 1 && same(s4, 8, LAST, '10010', true, 0), JSON.stringify(s4)); await tap(`qa('.sim-ch button')[0].click()`);
    // 同じ窓のまま、別の頁へ行き、2つの入口から戻る
    const go = async (js) => { await p.ev(js); await sleep(400); for (let i = 0; i < 60; i++) { try { if (await p.ev(`document.readyState === 'complete' && [...document.querySelectorAll('[data-sim-tool]')].every((x) => x.dataset.ready)`)) break; } catch { /* 移る途中 */ } await sleep(150); } await sleep(300); };
    const link = await p.ev(`(document.querySelector('a[data-sim-link][href*="column-bess-earnings?"]') || {}).href || ''`);
    ok(at + '「試算する」の道に、選んだ管区が付く', /area=kyushu/.test(link), link);
    const c0 = await p.ev(SEE); await go(`location.href = '${tab}'`); await go(`location.href = ${JSON.stringify(link)}`); const a = await p.ev(SEE);
    await go(`location.href = '${tab}'`); await go(`location.href = '${url}'`); const b = await p.ev(SEE);
    ok(at + '「試算する」と「売上ラボ」で同じ画面', a.st === b.st && a.t === b.t && c0.t === b.t && S(a).open === 8, a.st + ' ≠ ' + b.st);
    // 細かく選んだ物も、行き来して消えない。3つの選び方と違う組は、開いたままで、どれも押されていない
    await tap(`qa('.sim-tg.mk')[1].click(); q('.sim-tg.ng').click(); q('.sim-tg.net').click()`); const c = await p.ev(SEE);
    await go(`location.href = '${tab}'`); await go(`location.href = '${url}'`); const d = await p.ev(SEE), dst = S(d);
    ok(at + '市場・待機・見る額も、行き来して同じ画面', c.st === d.st && c.t === d.t && dst.m === '10111' && !dst.ng && dst.view === 1 && d.ch === -1 && d.more && same(d, 8, LAST, '10111', false, 1), c.st + ' ≠ ' + d.st);
    await go(`location.href = '${url}?ym=${LAST}&area=tokyo&m=11111'`); const e = S(await p.ev(SEE)); ok(at + '写したリンクは、受け取った人が前に選んだ物より先', e.m === '11111' && e.ng && !e.view && e.open === 2, JSON.stringify(e));
    // でたらめに選んだ60通り（月・市場・待機・見る額・管区）の、地図の9つの額と順位の字
    let sd = 1227; const rn = (k) => (sd = (sd * 48271) % 2147483647) % k, cases = Array.from({ length: 60 }, () => ({ ym: D.months[D.months.length - 1 - rn(12)], m: (1 + rn(31)).toString(2).padStart(5, '0'), ng: !!rn(2), view: rn(2), a: rn(9) }));
    // 目盛りは何を選んでも動かない・棒の高さは額に比例する（中島さん 2026-12-27「グラフのスケールが自動…だとなんか比較できない」「ぜんぶそう」）
    const AX = Math.max(...D.months.flatMap((m) => D.data[m].map((r) => r.c['1111'].reduce((x, y) => x + y, 0) + r.cap)));
    const px = await p.ev(`(async () => { const r = document.querySelector('[data-sim-tool]'), q = (s) => r.querySelector(s), qa = (s) => [...r.querySelectorAll(s)], z = document.createElement('style'); z.textContent = '.sim-cols .p :is(i,u){transition:none!important}'; document.head.append(z); const o = [];
      for (const a of [0, 2, 4, 8]) for (const m of [0, 1, 2, 3, 4]) { q('.sim-a[data-i="' + a + '"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); qa('.sim-ch button')[m % 3].click(); if (m === 3) q('.sim-tg.net').click(); if (m === 4) { q('.sim-tg.ng').click(); } const H = q('.sim-cols .p').getBoundingClientRect().height;
        o.push([a, r.__sim.state(), qa('.sim-ax span').map((x) => x.textContent + '@' + Math.round(x.getBoundingClientRect().top)).join(), qa('.sim-cols li').map((x) => [...x.querySelectorAll('.p i')].reduce((s, y) => s + y.getBoundingClientRect().height, 0) / H), qa('.sim-cols u').map((x) => getComputedStyle(x).opacity === '1' ? x.getBoundingClientRect().height / H : -1), !!q('.sim-a1 .df'), qa('.sim-keys .gr').length]); if (m === 3) q('.sim-tg.net').click(); if (m === 4) q('.sim-tg.ng').click(); }
      z.remove(); return o; })()`), last12 = D.months.slice(-12), nice = [100, 200, 500, 1000, 2000, 5000, 10000].find((x) => AX / x <= 4), tp = nice * Math.ceil(AX / nice) * 1.01;
    ok(at + '管区・市場・待機・見る額を替えても、目盛りの字と場所が1つも変わらない', new Set(px.map((x) => x[2])).size === 1 && px[0][2].split(',').length >= 3, JSON.stringify([...new Set(px.map((x) => x[2]))]));
    const wrong = px.flatMap(([a, z, , h, u]) => last12.map((ym, k) => { const r = D.data[ym][a], s = z.m.slice(0, 4), no = !z.ng && z.m[3] === '1' && z.m.slice(0, 3) !== '000', c = (no ? r.combos_ng0 : r.c)[s], w = z.view ? Math.abs((no ? r.net_ng0 : r.net)[s] + (z.m[4] === '1' ? r.cap_net : 0)) : c.concat(z.m[4] === '1' ? r.cap : 0).reduce((x, y) => x + Math.abs(y), 0), f = r.c['1111'].reduce((x, y) => x + y, 0) + r.cap;
      return Math.abs(h[k] - w / tp) < 0.006 && (u[k] < 0 ? z.m === '11111' && z.ng && !z.view : Math.abs(u[k] - f / tp) < 0.006) ? '' : `${a} ${ym} ${z.m} ${h[k]}≠${w / tp} ${u[k]}`; })).filter(Boolean);
    ok(at + '棒と点線の枠の高さが、どの選び方でも額に比例する（同じ額は同じ高さ）', px.length === 20 && !wrong.length, wrong.length + '件 ' + wrong.slice(0, 3).join(' ｜ '));
    // 塗ると、実際にある売上に見える（中島さん 2026-12-27「このグレー部分が存在している売上のように誤解する。点々にするか、グレーをなくすか」）
    const hol = await p.ev(`[...document.querySelectorAll('.sim-cols u'), ...document.querySelectorAll('.sim-keys .gr')].map((x) => getComputedStyle(x)).map((c) => c.backgroundColor + c.backgroundImage + c.borderTopStyle)`); ok(at + '全部の市場に出した時の高さは、塗らずに点線の枠', hol.length >= 12 && hol.every((x) => x === 'rgba(0, 0, 0, 0)nonedashed'), [...new Set(hol)].join());
    ok(at + '全部でない時だけ、差の字と点線の枠の見本が出る', px.every(([, z, , , , df, g]) => (z.m === '11111' && z.ng ? !df : true) && (g === 1) === !(z.m === '11111' && z.ng && !z.view)), JSON.stringify(px.map((x) => [x[1].m, x[5], x[6]])));
    await tap(`q('.sim-a[data-i="8"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); qa('.sim-ch button')[0].click()`);
    const got = await p.ev(`(() => { const r = document.querySelector('[data-sim-tool]'), q = (s) => r.querySelector(s), qa = (s) => [...r.querySelectorAll(s)]; return ${JSON.stringify(cases)}.map((c) => { while (r.__sim.state().ym !== c.ym) { const b = q('[data-ym="' + c.ym + '"]'); (b || q('.sim-next')).click(); }
      if (r.__sim.state().m === '00000') qa('.sim-ch button')[0].click(); [...c.m].map((x, k) => [x, k]).sort((x, y) => y[0] - x[0]).forEach(([x, k]) => { const b = qa('.sim-tg.mk')[k]; if ((b.getAttribute('aria-checked') === 'true') !== (x === '1')) b.click(); }); const s = r.__sim.state(); if (s.ng !== c.ng && !q('.sim-tg.ng').disabled) q('.sim-tg.ng').click(); if (s.view !== c.view) q('.sim-tg.net').click();
      q('.sim-a[data-i="' + c.a + '"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); return [r.__sim.state(), qa('.sim-map .sim-l').sort((x, y) => x.dataset.i - y.dataset.i).map((x) => x.querySelector('.v').textContent), q('.sim-a1').textContent]; }); })()`);
    const off = got.map(([z, v, t], k) => { const c = cases[k], w = want(c.ym, z.m, z.ng, c.view), o = w.map((_, i) => i).sort((x, y) => w[y] - w[x] || x - y), no = o.indexOf(c.a), nt = l === 'en' ? ['1st', '2nd', '3rd', '4th', '5th', '6th', '7th', '8th', '9th'][no] : (l === 'zh' ? '第' : 'で') + (no + 1);
      const tie = new Set(w.map((x) => x)).size < 9; return z.m === c.m && z.view === c.view && JSON.stringify(v) === JSON.stringify(w.map((x) => money(x, l))) && t.includes(money(w[c.a], l)) && (tie || t.includes(nt)) ? '' : JSON.stringify([c, v, w, t]); }).filter(Boolean);
    ok(at + 'でたらめに選んだ60通りの、9つの管区の額と順位が、data.json と同じ', got.length === 60 && !off.length, off.length + '件 ' + off.slice(0, 2).join(' ｜ '));
    ok(at + '台本のエラー0', p.logs.length === 0, p.logs.join(' / ')); await p.close();
    const mk = await open(url + '?m=11110&ng=0', true), z = await mk.ev(SEE), zs = S(z); ok(at + 'マーケットからの道（?m=11110&ng=0）', zs.m === '11110' && !zs.ng && z.ch === -1 && z.more && same(z, zs.open, LAST, '11110', false, 0), JSON.stringify(z));
    await mk.ev(`(() => { for (const b of document.querySelectorAll('.sim-tg.mk[aria-checked="true"]')) b.click(); })()`); const none = await mk.ev(`[document.querySelector('.sim-a1').innerText, document.querySelector('.sim-two').offsetHeight]`); ok(at + '全部切ると、1つ以上入れてと出る', none[0].length > 5 && !none[1], JSON.stringify(none)); await mk.close();
  }));
}

// ⑨「1日」の数: 部品（/sim-day.js の kit）が出す額を、元のファイルから別に引いた額と、全部の月・日・管区・選び方で照らす（ブラウザは使わない）
const BD = path.join(ROOT, 'research/bess-day'), J = (f) => JSON.parse(fs.readFileSync(path.join(BD, f + '.json'), 'utf8')), IX = J('index'), SIX = J('sim/index');
ok('「1日」の月の並びと最後の日が、2つの置き場で同じ', JSON.stringify([IX.months, IX.last]) === JSON.stringify([SIX.months, SIX.last]), JSON.stringify([IX.last, SIX.last]));
const box = { exports: null }; new Function('module', 'document', fs.readFileSync(path.join(ROOT, 'sim-day.js'), 'utf8').replace("typeof document === 'undefined'", 'true'))(box);
const DC = Object.fromEntries([['ja', 'column-bess-earnings-day'], ['en', 'en/column-bess-earnings-day'], ['zh', 'zh-column-bess-earnings-day']].map(([l, f]) => [l, JSON.parse(fs.readFileSync(path.join(ROOT, f + '.html'), 'utf8').match(/<script type="application\/json" class="sim-text">(.*?)<\/script>/s)[1])]));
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
    if (D.data[ym]) for (const m of ['11111', '10010', '00010']) { const V = m === '11111' ? M : K.conv(M, S, m, true); D.data[ym].forEach((r, a) => { const w = Math.floor(r.c[m.slice(0, 4)].reduce((p, v) => p + v, 0) + (m[4] === '1' ? r.cap : 0) + 0.5), h = K.ansHTML(V, 0, a, '', false, V, true), v = K.moneyMan(K.rnd(K.sum(V, a) / 1e4)); mo++; if (!h.includes(v) || Math.abs(K.sum(V, a) / 1e4 - w) > 1.01) miss.push(`${ym} ${a} ${m} 毎月の額と毎日の合計 ${w}≠${v}`); else if (v !== K.moneyMan(w)) near++; }); }
    B.a.forEach((A, a) => A.forEach((X, q) => { for (let x = 1; x <= K.topOf(B, q); x++) { let s = 0, all = 0; B.days.forEach((d, t) => { const e = K.bidDay(B, t, a, q, x); bidN++; if (X.p[t] === null ? e.st !== 1 : x > d.top[q] ? e.st !== 2 : e.st !== 0 || e.y !== X.y[t][x - 1] || e.p !== X.p[t][x - 1]) miss.push(`${d.d} ${a} ${q} ${x}円`); if (!e.st) { s += e.y; all++; } });
      if (X.m && all === X.m.days && Math.abs(s - X.m.y[x - 1]) > all / 2) miss.push(`${ym} ${a} ${q} ${x}円 月の合計 ${s}≠${X.m.y[x - 1]}`); } }));
  }
  // 「買われなかった」は、待機（充電しながらの物を除く）で稼ぎが0円の30分だけに出る。いちばん新しい月の全部の日・管区・時刻を、3つの選び方で（1日の図の下の1行の字を見る）
  { let zero = 0, other = 0; const bad = [], M = J(IX.last.slice(0, 7)), S = J('sim/' + IX.last.slice(0, 7)); for (const m of ['11111', '10010', '00010']) { const V = m === '11111' ? M : K.conv(M, S, m, true); V.days.forEach((x, t) => x.a.forEach((y, a) => { for (let k = 0; k < 48; k++) { const h = K.slotHTML(V, t, a, k, false, null), want = /[1-5]/.test(y[0][k]) && y[1][k] === 0; want ? zero++ : other++; if (h.includes(DC.ja.nb) !== want) bad.push(`${x.d} ${a} ${k} ${m}`); } })); }
    ok('「買われなかった」は、待機で稼ぎが0円の30分だけに出る', zero > 500 && other > 5000 && !bad.length, `${bad.length}件 ${bad.slice(0, 3).join(' ｜ ')}`); console.log(`買われなかった30分 ${zero.toLocaleString()}・そのほか ${other.toLocaleString()}`); }
  ok('「1日」の選び方ごとの額と、自分の値段の額が、元の数と同じ', cnt > 300000 && bidN > 500000 && !miss.length, miss.length + '件 ' + miss.slice(0, 4).join(' ｜ '));
  console.log(`⑨ 照らした数: 市場の選び方 ${cnt.toLocaleString()}・自分の値段 ${bidN.toLocaleString()}（${IX.months.length}か月）・毎月の額と毎日の合計 ${mo}（字が1違う ${near}）`);
  // 売り買いがマイナスの日の訳の1行: 「前の日の値段で同じ時間に売り買いしたら黒字」の日だけに出る。買う電気の倍率は、卸だけの日の額と値段から管区ごとに別に出す
  const PR = {}; for (const ym of IX.months) for (const d of J(`sim/${ym}-jepx`).days) PR[d.d] = d.a; const rr = Array.from({ length: 9 }, () => ({ C: [], D: [] })), W = [0, 0, 0], bad = [];
  for (const ym of IX.months) { const S = J('sim/' + ym), q = S.sets.indexOf('0001'); S.days.forEach((d) => d.a.forEach((t, a) => { const c = t.k[C36.indexOf(t.i[q])]; for (let k = 0; k < 48; k++) if (rr[a][c[0][k]] && PR[d.d][a][k] > 8) rr[a][c[0][k]].push(c[1][k] / PR[d.d][a][k]); })); }
  const mid = (v) => v.sort((x, y) => x - y)[v.length >> 1], RT = rr.map((x) => ({ C: mid(x.C), D: mid(x.D) }));
  for (const ym of IX.months) { const M = J(ym), S = J('sim/' + ym); for (const m of ['11111', '10011', '00011', '01011', '00111', '11011', '10111', '01111']) for (const ng of [true, false]) { const V = K.conv(M, S, m, ng); V.days.forEach((x, t) => x.a.forEach((y, a) => {
    const T0 = V.bk[t][a][3], d0 = new Date(Date.parse(x.d) - 864e5).toISOString().slice(0, 10), Y = PR[d0] ? PR[d0][a] : null, h = K.lossHTML(V, t, a, Y); if (T0 >= -500) { if (h) bad.push(`${x.d} ${a} ${m} 黒字なのに出る`); return; } W[0]++;
    let s = 0; if (Y) for (let k = 0; k < 48; k++) { const c = y[0][k]; s += c === 'D' ? Y[k] * RT[a].D : c === 'C' || /[a-e]/.test(c) ? Y[k] * RT[a].C : 0; } if (h) { W[1]++; if (!(s > 0)) bad.push(`${x.d} ${a} ${m} 前の日の値段でも赤字なのに出る`); } else if (s > 1500) bad.push(`${x.d} ${a} ${m} 出るはずが出ない ${Math.round(s)}`); else W[2]++; })); } }
  ok('売り買いがマイナスの日の訳は、当てが外れた日だけに出る', W[1] > 1000 && W[2] > 0 && !bad.length, `${W} ${bad.length}件 ${bad.slice(0, 3).join(' ｜ ')}`); console.log(`売り買いがマイナス ${W[0]}・訳を出す ${W[1]}・出さない ${W[2]}`);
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

// ⑩「1日」の左の列と図を押す
if (PART('day')) await Promise.all([['ja', '/'], ['en', '/en/'], ['zh', '/zh-']].map(async ([l, pre]) => {
  const u = pre + 'column-bess-earnings-day', at = `[${u}] `, K = box.exports(DC[l]), ym = IX.last.slice(0, 7), M = J(ym), S = J('sim/' + ym), B = J(`sim/${ym}-bid`), t = M.days.length - 1, AR = ['hokkaido', 'tohoku', 'tokyo', 'chubu', 'hokuriku', 'kansai', 'chugoku', 'shikoku', 'kyushu'];
  const p = await open(u, true, 1366, 700), W = 'await new Promise((r) => setTimeout(r, 60)); for (let i = 0; i < 60 && R.hasAttribute("aria-busy"); i++) await new Promise((r) => setTimeout(r, 50));';
  const act = (js) => p.ev(`(async () => { const R = document.querySelector('[data-sim-day]'), q = (s) => R.querySelector(s), qa = (s) => [...R.querySelectorAll(s)], map = (i) => q('.sim-map .sim-a[data-i="' + i + '"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); ${js}; ${W} const y = (e) => e && e.getBoundingClientRect(); return { s: R.__sim.state(), v: (q('.sim-a1 strong') || {}).textContent, t: q('.sim-a1').innerText, map: qa('.sim-l').sort((a, b) => a.dataset.i - b.dataset.i).map((x) => x.querySelector('.v').textContent), foot: y(q('.sim-foot')).bottom, gt: Math.max(0, ...qa('.gp').map((e) => y(e).bottom)), pk: y(q('.dy-gv')).bottom, h: innerHeight, ax: (q('.dy-ch .yx') || {}).innerHTML || '', box: q('.dy-ch .pl') ? Math.round(y(q('.dy-ch .pl')).height) : 0, wx: q('.dy-wx').innerText, key: q('.dy-one .sim-keys').innerText, url: location.href, u: R.__sim.url(), y: scrollY, o: document.documentElement.scrollWidth - innerWidth, all: q('.sim-a1').innerText + q('.sim-two').innerText }; })()`);
  const val = (m, ng, a, d = t) => K.dayVal(K.conv(M, S, m, ng).days[d].a[a][2]), maps = (m, ng) => JSON.stringify(Array.from({ length: 9 }, (_, a) => val(m, ng, a))), axis = (r) => r.ax.replace(/<small>.*?<\/small>/, '') + r.box;
  let r = await act(`map(0)`); const ax0 = axis(r), v0 = M.days[t].a[0];
  ok(at + '地図で管区を選ぶ・1366×700 で左の列も下の1行まで見え、同じ額が2度出ない', r.s.a === 0 && r.v === val('11111', true, 0) && JSON.stringify(r.map) === maps('11111', true) && r.foot <= r.h && r.pk <= r.h && r.y === 0 && r.o <= 0 && r.all.split(r.v).length === 3, JSON.stringify(r));
  ok(at + '天気の1行と色の見本が、その管区・その日の物', r.wx === await p.ev(`(() => { const e = document.querySelector('.dy-wx').cloneNode(false); e.innerHTML = ${JSON.stringify(K.skyHTML(M, t, 0, IX.last))}; document.querySelector('.dy-wx').after(e); const x = e.innerText; e.remove(); return x; })()`) && [...'12345'].every((c, i) => r.key.includes(K.kn({ kinds: [[c]] }, 0)) === (v0[0].includes(c) || v0[0].includes('abcde'[i]))), r.wx + ' / ' + r.key);
  r = await act(`map(8)`); const r8 = r; r = await act(`qa('.sim-tg.mk')[2].click()`); ok(at + '市場を1つ切ると、その選び方の額（地図も）', r.s.m === '11011' && r.v === val('11011', true, 8) && JSON.stringify(r.map) === maps('11011', true) && r.url === r.u && /m=11011/.test(r.url), JSON.stringify(r));
  { const g = K.conv(M, S, '11011', true).days[t].a[8][2] - M.days[t].a[8][2], df = Math.abs(g) >= 500 ? K.fm(g < 0 ? DC[l].less : DC[l].more, { v: K.dayVal(Math.abs(g)) }) : ''; ok(at + '全部の市場とのちがいの字', df ? r.t.includes(df) : !(await p.ev(`!!document.querySelector('.sim-a1 .df')`)), df + ' / ' + r.t); }
  r = await act(`q('.sim-tg.ng').click()`); ok(at + '充電しながら待機をやめる', !r.s.ng && r.v === val('11011', false, 8) && /ng=0/.test(r.url), JSON.stringify(r)); const link = r.url;
  r = await act(`qa('.sim-tg.mk')[4].click()`); ok(at + '容量市場を切る', r.v === val('11010', false, 8), JSON.stringify(r));
  const seen = [ax0, axis(r8), axis(r)]; for (const js of [`qa('[data-seg="preset"] button')[2].click()`, `q('.dy-d .sim-prev').click()`, `map(3)`, `qa('[data-seg="preset"] button')[0].click()`, ...M.days.slice(0, -1).filter((_, i) => i % 4 === 0).flatMap((x) => [0, 4, 8].map((a) => `R.__sim.go(${a}, '${ym}', ${+x.d.slice(8)})`)), `R.__sim.go(3, '${ym}', ${+M.days[t - 1].d.slice(8)})`, `qa('[data-seg="preset"] button')[1].click()`]) { r = await act(js); seen.push(axis(r)); }
  { const g = await p.ev(`[...document.querySelectorAll('.dy-ch .gh'), ...document.querySelectorAll('.dy-one .sim-keys .gr')].map((x) => { const c = getComputedStyle(x); return x.tagName === 'I' ? c.backgroundColor + c.borderTopStyle : c.fill + (c.strokeDasharray === 'none' ? '' : 'dash'); })`); ok(at + '全部の市場に出した時の30分は、塗らずに点線の枠', g.join() === 'nonedash,rgba(0, 0, 0, 0)dashed', g.join()); }
  ok(at + '日・管区・市場を替えても、棒の目盛りの字と場所が1つも動かない', new Set(seen).size === 1 && r.s.m === '10010' && r.v === val('10010', true, 3, t - 1), JSON.stringify([...new Set(seen)]));
  r = await act(`qa('[data-seg="preset"] button')[2].click(); await new Promise((r) => setTimeout(r, 60)); qa('.sim-tg.mk')[3].click()`); ok(at + '全部切ると、1つ以上入れてと出る', r.s.m === '00000' && !r.v && r.t.trim() === DC[l].nomk && !(await p.ev(`document.querySelector('.sim-two').offsetHeight`)), JSON.stringify(r));
  r = await act(`qa('[data-seg="preset"] button')[0].click()`); ok(at + '「全部」で元へ', r.s.m === '11111' && r.s.ng && r.v === val('11111', true, 3, t - 1), JSON.stringify(r));
  // 日と月の字が、狭い画面の左の列でも切れない（字の幅を測る）
  for (const w of [768, 1024, 390]) { const c = await open(u, true, w, 900), g = await c.ev(`(() => { const x = document.createElement('canvas').getContext('2d'); return [...document.querySelectorAll('.dy-when select')].map((e) => { const s = getComputedStyle(e); x.font = s.fontWeight + ' ' + s.fontSize + ' ' + s.fontFamily; return Math.round(e.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight) - x.measureText(e.selectedOptions[0].text).width); }); })()`); ok(at + `${w}幅: 日と月の字が切れない`, g.length === 2 && g.every((x) => x >= 0), JSON.stringify(g)); await c.close(); }
  // 選んだ30分の額の札: 字がその30分の稼ぎ・棒のすぐ上（目盛りの字から測る）・枠からはみ出さない。日と月のボタンは44px以上（スマホも）
  for (const [w, h] of [[1366, 700], [390, 844]]) { const c = await open(`${u}?d=2026-12-26&a=kyushu`, true, w, h), T = M.days.find((x) => x.d === '2026-12-26').a[8][1], g = await c.ev(`(async () => { const R = document.querySelector('[data-sim-day]'), q = (s) => R.querySelector(s), y = (e) => e.getBoundingClientRect(), key = (k) => q('.dy-ch .pl').dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true })), o = [], ti = [...R.querySelectorAll('.dy-ch .yx i')], pc = (e) => parseFloat(e.style.top) / 100, B = ti.slice(0, 1)[0], H = () => y(q('.dy-ch .pl'));
    key('Home'); for (let n = 0; n < 48; n++) { const t = y(q('.dy-ch .tg')), b = H(); o.push([q('.dy-ch .tg').textContent, b.top + b.height * pc(ti.at(-1)) - t.bottom, b.height * (pc(ti.at(-1)) - pc(B)), t.left >= b.left - 1 && t.right <= b.right + 1, y(q('.dy-ch .cur')).left < t.right && y(q('.dy-ch .cur')).right > t.left]); key('ArrowRight'); }
    return { o, st: ${K.sc(M).u > 4e4 ? 2e4 : 1e4}, btn: [...R.querySelectorAll('.dy-when button')].map((e) => Math.min(y(e).width, y(e).height)) }; })()`);
    ok(at + `${w}幅: 選んだ30分の額が、その棒のすぐ上に出る・日と月のボタンは44px以上`, g.btn.length === 4 && g.btn.every((x) => x >= 44) && g.o.every((x, i) => x[0] === K.yen(T[i]) && x[3] && x[4] && Math.abs(x[1] - Math.max(0, Math.min(T[i], K.sc(M).u)) / g.st * x[2] - 4) < 4), JSON.stringify([g.btn, g.o.map((x, i) => [i, T[i], ...x]).filter((x, i) => !(x[2] === K.yen(T[i]) && x[5] && x[6] && Math.abs(x[3] - Math.max(0, Math.min(T[i], K.sc(M).u)) / g.st * x[4] - 4) < 4)).slice(0, 4)])); await c.close(); }
  // 題の横の1行は、題と同じ行（入らない幅では下の1行の終わり）・頁に見えるのは1つだけ。1か月の表のますでも「買われなかった」が出る
  for (const w of [1440, 1366, 1280, 1024, 390]) { const c = await open(u, w > 700, w, 844), g = await c.ev(`(() => { const y = (e) => e.getBoundingClientRect(), a = document.querySelector('.sim-app p.dy-free'), f = document.querySelector('.sim-foot .dy-free'), h = document.querySelector('.sim-app h1'); return { n: [a, f].filter((e) => e.offsetHeight).length, top: !!a.offsetHeight, same: Math.abs((y(a).top + y(a).bottom) / 2 - (y(h).top + y(h).bottom) / 2) < 4, over: document.documentElement.scrollWidth - innerWidth, t: [a.textContent, f.textContent] }; })()`); ok(at + `${w}幅: 題の横の1行は1つだけ・題と同じ行`, g.n === 1 && (g.top ? g.same : w < (l === 'en' ? 1400 : 1366)) && g.over <= 0 && g.t[0] === g.t[1] && g.t[0].length > 10, JSON.stringify(g)); await c.close(); }
  // 押す順と、前に選んでいた物で、動きが替わらない（中島さん 2026-12-28「グラフや30分のどこが選ばれているかによって挙動違わない」）:
  // 選んだ30分・日・値段は、ほかの物（管区・市場・月・見方）を替えても動かない。在る月に戻れば元の日と元の値段。ほかの札へ行って戻っても同じ画面
  { const c = await open(`${u}?d=2026-10-31&a=tokyo`, true, 1366, 900), g = await c.ev(`(async () => { const R = document.querySelector('[data-sim-day]'), q = (s) => R.querySelector(s), qa = (s) => [...R.querySelectorAll(s)], W = async () => { await new Promise((r) => setTimeout(r, 40)); for (let i = 0; i < 80 && R.hasAttribute('aria-busy'); i++) await new Promise((r) => setTimeout(r, 25)); }, now = () => +q('.dy-ch .pl').getAttribute('aria-valuenow'), S = () => { const s = R.__sim.state(); return { d: s.d, a: s.a, t: now(), x: s.x }; }, map = (i) => q('.sim-map .sim-a[data-i="' + i + '"]').dispatchEvent(new MouseEvent('click', { bubbles: true })), key = (k) => q('.dy-ch .pl').dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true })), o = {};
    const walk = async () => { const l = [S()]; for (const f of [() => map(8), () => map(0), () => qa('[data-seg="preset"] button')[1].click(), () => qa('.sim-tg.ng')[0].click(), () => qa('[data-seg="preset"] button')[0].click(), () => map(2), () => q('.dy-m .sim-prev').click(), () => q('.dy-m .sim-prev').click(), () => q('.dy-m .sim-next').click(), () => q('.dy-m .sim-next').click(), () => qa('.sim-vw a')[1].click(), () => qa('.sim-vw a')[2].click()]) { f(); await W(); l.push(S()); } return l; };
    o.free = await walk(); key('Home'); key('ArrowRight'); key('ArrowRight'); key('ArrowRight'); o.pin = await walk();
    const B2 = q('.dy-best'), vis = () => getComputedStyle(B2).visibility === 'visible' && !B2.hidden; o.b = vis(); B2.click(); await W(); o.best = [now(), R.__sim.kit.best(R.__sim.month().days.at(-1).a[2]), vis()];
    // どの30分を選んでも、図の箱の高さが同じ（前は、下の1行が1〜3行に替わるたびに図が伸び縮みした）
    const HH = new Set(), key0 = [31, 2]; for (const [d, a] of [[12, 2], [3, 8], [20, 5], [8, 6]]) { await R.__sim.go(a, '2026-11', d); key('Home'); for (let n = 0; n < 48; n++) { HH.add(Math.round(q('.dy-ch .pl').getBoundingClientRect().height)); key('ArrowRight'); } } o.hh = [...HH]; await R.__sim.go(key0[1], '2026-10', key0[0]);
    q('.sim-tg.own').click(); await W(); q('.dy-gx input').value = q('.dy-gx input').max; q('.dy-gx input').dispatchEvent(new Event('input', { bubbles: true })); const xs = [S().x]; for (const m of ['2026-03', '2026-04', '2026-12', '2026-10']) { const s = q('.dy-m select'); s.value = m; s.dispatchEvent(new Event('change', { bubbles: true })); await W(); xs.push(S().x); } o.xs = xs;
    // 値段の表: ますを押して来ても、つまみと日の欄で来ても、同じ字
    const gp = q('.dy-bid .gp'), bx = gp.getBoundingClientRect(), n = R.__sim.bid().days.length, top = +q('.dy-gx input').max; gp.dispatchEvent(new MouseEvent('click', { bubbles: true, clientX: bx.left + bx.width * 4.5 / top, clientY: bx.top + bx.height * 9.5 / n })); await W(); gp.dispatchEvent(new PointerEvent('pointerleave', { pointerType: 'mouse' })); q('.dy-bid .bg').dispatchEvent(new PointerEvent('pointerleave', { pointerType: 'mouse' })); const t1 = R.innerText; q('.dy-d .sim-next').click(); await W(); q('.dy-gx .pu').click(); await W(); q('.dy-gx .mi').click(); await W(); q('.dy-d .sim-prev').click(); await W(); o.same = t1 === R.innerText; o.st = R.__sim.state(); return o; })()`);
    const fix = (l) => l.every((x, i) => x.t === l[0].t && x.d === (i === 8 ? '2026-08-31' : i === 7 || i === 9 ? '2026-09-30' : '2026-10-31')); ok(at + '選んだ30分と日は、管区・市場・月・見方を替えても動かない（31日→30日の月→31日に戻る）', fix(g.free) && fix(g.pin) && g.pin[0].t === 3, JSON.stringify([g.free, g.pin]));
    ok(at + 'どの日のどの30分を選んでも、図の高さが同じ', g.hh.length === 1 && g.hh[0] > 200, g.hh.join()); ok(at + '「この日の最高へ」を押すと、最高の30分へ', g.b && g.best[0] === g.best[1] && !g.best[2], JSON.stringify([g.b, g.best])); ok(at + '自分の値段: 上限の低い月を通っても、戻れば元の値段', g.xs[0] === g.xs[4], g.xs.join()); ok(at + '値段の表: ますを押して来ても、つまみと日の欄で来ても、同じ画面', g.same, '');
    await c.ev(`location.href = '${BASE}${pre}column-bess-earnings-sources'`); await sleep(700); await c.ev(`location.href = '${BASE}${u}'`); await sleep(900); for (let i = 0; i < 40; i++) { try { if (await c.ev(`document.querySelector('[data-sim-day]').dataset.ready === '1'`)) break; } catch { /* 移る途中 */ } await sleep(100); }
    const b = await c.ev(`document.querySelector('[data-sim-day]').__sim.state()`); ok(at + 'ほかの札へ行って戻っても、同じ画面', JSON.stringify({ ...b, slot: 0 }) === JSON.stringify({ ...g.st, slot: 0 }), JSON.stringify([g.st, b])); await c.close(); }
  { const c = await open(u + '?view=month', true, 1366, 700), g = await c.ev(`(async () => { for (let i = 0; i < 60 && !document.querySelector('.dy-band .bd'); i++) await new Promise((r) => setTimeout(r, 50)); const e = document.querySelector('.dy-band .bd'), b = e.getBoundingClientRect(), s = document.querySelector('.dy-gt'), o = []; for (let r = 0; r < ${M.days.length}; r += 3) for (let k = 0; k < 48; k += 2) { e.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, pointerType: 'mouse', clientX: b.left + (r + .5) / ${M.days.length} * b.width, clientY: b.top + (k + .5) / 48 * b.height })); o.push([r, k, s.innerText]); } return { a: document.querySelector('[data-sim-day]').__sim.state().a, o }; })()`), bad = g.o.filter(([r, k, x]) => { const y = M.days[r].a[g.a]; return !x.includes(K.hm(k)) || !x.includes(K.yen(y[1][k])) || x.includes(DC[l].nb) !== (/[1-5]/.test(y[0][k]) && y[1][k] === 0); });
    ok(at + '毎日の帯: 指した日と時刻の、していた事と額が出る（「買われなかった」は、待機で0円の所だけ）', g.o.some((x) => x[2].includes(DC[l].nb)) && !bad.length, bad.length + ' ' + JSON.stringify(bad.slice(0, 2))); await c.close(); }
  // 毎日: 答えと地図は選んだ日の額・終わりにその月の合計。棒を押すと、その日に替わる（頁は移らない）
  r = await act(`qa('.sim-vw a')[1].click(); await new Promise((r) => setTimeout(r, 300)); q('.dy-grid button[data-n="4"]').click()`); const dT = K.moneyMan(K.rnd(K.sum(M, 3) / 1e4));
  ok(at + '毎日: 棒を押すと、答えと地図がその日の額・月の合計も出る', r.s.mode === 1 && r.s.d === M.days[4].d && r.v === val('11111', true, 3, 4) && r.t.includes(dT) && JSON.stringify(r.map) === JSON.stringify(Array.from({ length: 9 }, (_, a) => val('11111', true, a, 4))) && /view=month/.test(r.url) && r.o <= 0, JSON.stringify(r));
  { const g = await p.ev(`(() => { const q = (s) => document.querySelector(s), y = (e) => e.getBoundingClientRect(), t = y(q('.dy-grid li.on b')), c = y(q('.sim-card.c2')), over = [...document.querySelectorAll('.dy-grid li:not(.on) b')].filter((e) => getComputedStyle(e).visibility !== 'hidden').filter((e) => { const b = y(e); return b.left < t.right - 1 && b.right > t.left + 1 && b.top < t.bottom - 3 && b.bottom > t.top + 3; }).length; return { in: t.left >= c.left && t.right <= c.right, over, on: document.querySelectorAll('.dy-grid li.on').length, card: c.bottom, h: innerHeight, mix: q('.dy-mon .mix').innerText }; })()`), pt = K.parts(K.conv(M, S, '11111', true), 4, 3);
    ok(at + '毎日: 選んだ日の札が枠の中・ほかの字と重ならない・その日の中身が市場ごとに出る', g.in && !g.over && g.on === 1 && g.card <= g.h && pt.every((v) => g.mix.includes(K.rnd(Math.abs(v) / 1000) < 1 ? DC[l].nil : K.dayVal(v))), JSON.stringify([g, pt])); }
  // 右上の「◯日の30分ごとを見る」→ 左上の「毎日へ戻る」→ ブラウザの「戻る」。どれも同じ日のまま
  { const steps = []; for (const js of [`q('.sim-dayl.fw').click()`, `q('.sim-dayl.bk').click()`, `history.back(); await new Promise((r) => setTimeout(r, 250))`, `history.forward(); await new Promise((r) => setTimeout(r, 250))`]) { const x = await act(js); steps.push([x.s.mode, x.s.d, x.v, await p.ev(`[...document.querySelectorAll('.sim-vw a')].findIndex((e) => e.hasAttribute('aria-current'))`)]); }
    ok(at + '30分ごとへ・毎日へ戻る・ブラウザの戻ると進む: 同じ日のまま行き来できる', JSON.stringify(steps.map((x) => x[0])) === '[0,1,0,1]' && steps.every((x) => x[1] === M.days[4].d && x[2] === val('11111', true, 3, 4) && x[3] === (x[0] ? 1 : 2)), JSON.stringify(steps)); }
  // 売り買いがマイナスの日の訳・何も買われなかった日の字
  { const w = await open(`${u}?d=2026-12-26&a=kyushu&m=00010`, true, 1366, 700); await sleep(400); const G = `(() => { const e = document.querySelector('.dy-loss'); return [e.hidden ? '' : e.innerText, document.querySelector('.sim-foot').getBoundingClientRect().bottom]; })()`, t1 = await w.ev(G); await w.ev(`document.querySelector('[data-sim-day]').__sim.set({ m: '11111' })`); await sleep(300); const t2 = await w.ev(G); ok(at + '売り買いがマイナスの日だけに訳の1行（下の1行も見える）', t1[0] === DC[l].loss && t1[1] <= 700 && t2[0] === '', JSON.stringify([t1, t2])); await w.close(); }
  // 自分の値段
  const BX = B.a[r.s.a][0], bx = BX.m ? BX.m.b[0] : 5, X = B.a[1][0]; r = await act(`q('.sim-tg.own').click(); await new Promise((r) => setTimeout(r, 300)); map(1)`);
  const by = (q, x, d) => JSON.stringify(K.bidVals(B, d, q, x).map((v) => (v === null ? '—' : K.dayVal(v)))); r = await act(`q('.dy-d select').selectedIndex = ${t}; q('.dy-d select').dispatchEvent(new Event('change', { bubbles: true }))`);
  ok(at + '自分の値段: はじめは、その管区でその月にいちばん多かった値段。管区を替えても値段は動かない（地図も同じ値段の額）', r.s.mode === 2 && r.s.x === bx && r.v === (X.y[t] ? K.dayVal(X.y[t][bx - 1]) : '—') && JSON.stringify(r.map) === by(0, bx, t) && r.gt > 0 && r.gt <= r.h && r.pk <= r.h && r.o <= 0, JSON.stringify(r));
  r = await act(`q('.dy-gx input').value = 3; q('.dy-gx input').dispatchEvent(new Event('input', { bubbles: true })); q('.dy-gx .pu').click()`); ok(at + 'つまみと＋で4円', r.s.x === 4 && r.v === (X.y[t] ? K.dayVal(X.y[t][3]) : '—') && /view=bid/.test(r.url) && /x=4/.test(r.url), JSON.stringify(r));
  r = await act(`{ const g = q('.dy-bid .gp'), b = g.getBoundingClientRect(); g.dispatchEvent(new MouseEvent('click', { bubbles: true, clientX: b.left + b.width * 6.5 / K0(), clientY: b.top + b.height * 1.5 / ${M.days.length} })); function K0() { return +q('.dy-gx input').max; } }`);
  ok(at + '表の1ますを押すと、その日とその値段', r.s.d === ym + '-02' && r.s.x === 7 && r.v === (X.y[1] ? K.dayVal(X.y[1][6]) : '—'), JSON.stringify(r));
  r = await act(`q('.dy-gk select').selectedIndex = 4; q('.dy-gk select').dispatchEvent(new Event('change', { bubbles: true })); await new Promise((r) => setTimeout(r, 60)); q('.sim-tg.by').click()`); ok(at + '商品と、色で見る物を替える', r.s.kind === '4' && r.s.by === 1 && r.s.x === (B.a[1][4].m ? B.a[1][4].m.b[0] : 5) && /k=4/.test(r.url) && /c=p/.test(r.url), JSON.stringify(r));
  const z = JSON.stringify(r.s), zu = r.url; ok(at + '台本のエラー0', p.logs.length === 0, p.logs.join(' / ')); await p.close();
  const w = await open(zu.replace(BASE, ''), true), ws1 = await w.ev(`JSON.stringify({ ...document.querySelector('[data-sim-day]').__sim.state(), slot: -1 })`); ok(at + '写したリンクで同じ画面（自分の値段）', ws1 === JSON.stringify({ ...JSON.parse(z), slot: -1 }), ws1 + ' ≠ ' + z);
  await w.ev(`location.href = ${JSON.stringify(link)}`); await sleep(900); for (let i = 0; i < 40; i++) { try { if (await w.ev(`document.querySelector('[data-sim-day]').dataset.ready === '1'`)) break; } catch { /* 移る途中 */ } await sleep(150); }
  const e = await w.ev(`[document.querySelector('.sim-a1 strong').textContent, sessionStorage.getItem('scix-sim-m'), sessionStorage.getItem('scix-sim-ng'), document.querySelector('.pk-more').open]`); ok(at + '写したリンクで同じ額・選んだ市場を「毎月」と同じ控えに覚え、細かく選ぶ所を開いて見せる', e[0] === val('11011', false, 8) && e[1] === '11011' && e[2] === '0' && e[3], JSON.stringify(e)); await w.close();
  // 上限が月の途中で下がった月（2026-03）と、取引の少ない日・1回も買われなかった日
  const M3 = J('sim/2026-03-bid'), low = M3.days.findIndex((d) => d.top[0] < K.topOf(M3, 0)), g = await open(`${u}?view=bid&d=${M3.days[low].d}&a=tokyo&k=1&x=${K.topOf(M3, 0)}`, true), gt = await g.ev(`document.querySelector('.sim-a1').innerText`); ok(at + 'その日の上限より高い値段では、申し込めないと出る', low > 0 && gt.includes('—') && gt.includes(K.yn(M3.days[low].top[0])), gt);
  let f = null, f0 = null; for (const m of IX.months.slice().reverse()) { const b = J(`sim/${m}-bid`); b.a.forEach((A, a) => A.forEach((Y, q) => Y.p.forEach((x, n) => { if (!f && x === null) f = [b.days[n].d, a, b.kinds[q][0]]; if (!f0 && x && Y.b[n][1] === 0) f0 = [b.days[n].d, a, b.kinds[q][0]]; }))); if (f && f0) break; }
  const to = async (x) => { await g.ev(`location.href = '${u}?view=bid&d=${x[0]}&a=${AR[x[1]]}&k=${x[2]}'`); await sleep(1200); return g.ev(`[document.querySelector('.sim-a1').innerText, document.querySelectorAll('.dy-bid .ov em').length, document.querySelector('.dy-sum .bs').textContent]`); };
  if (f) { const h = await to(f); ok(at + '取引が少ない日は、出していないと書く', h[0].includes('—') && h[1] > 0, JSON.stringify([f, h])); }
  if (f0) { const h = await to(f0); ok(at + '1回も買われなかった日は、「どの値段でも買われませんでした」（いちばん多かった値段を出さない）', h[0].includes(DC[l].b_zero) && h[2].includes(DC[l].b_zero), JSON.stringify([f0, h])); } else ok('1回も買われなかった日が、元の数に在る', false);
  ok(at + '台本のエラー0（2）', !g.logs.length, g.logs.join('/')); await g.close();
}));

// ⑪ 毎月・毎日・30分ごと の切り替え（中島さん 2026-12-28「30分ごとにいったあと戻るボタンがない。…3つの切り替えが本当だよね」）:
// どの画面でも同じ場所に3つ・いまの所だけ塗ってある・場所と月と日を持ったまま行き来する・月の途中の月から「毎月」へ行くと、いちばん新しい月と訳の1句
if (PART('shape')) await Promise.all([['ja', '/', 1440], ['en', '/en/', 1366], ['zh', '/zh-', 1024], ['ja', '/', 390]].map(async ([l, pre, w]) => {
  const root = pre + 'column-bess-earnings', at = `[${root} ${w}幅] `, c = await open(`${root}?area=kyushu&ym=2026-10`, true, w, 900);
  const see = async () => { for (let i = 0; i < 60; i++) { try { if (await c.ev(`(() => { const r = document.querySelector('[data-sim-tool],[data-sim-day]'); return r.dataset.ready === '1' && !r.hasAttribute('aria-busy'); })()`)) break; } catch { /* 移る途中 */ } await sleep(100); } await sleep(150); return c.ev(`(() => { const v = [...document.querySelectorAll('.sim-vw a')], y = (e) => e.getBoundingClientRect(), s = document.querySelector('[data-sim-tool],[data-sim-day]').__sim.state(), f = document.querySelector('figure.sim-v'); return { p: location.pathname, n: v.length, cur: v.map((e, i) => e.hasAttribute('aria-current') ? i : -1).filter((i) => i >= 0), box: v.map((e) => [Math.round(y(e).left), Math.round(y(e).top + scrollY - y(f).top - scrollY), Math.round(y(e).width), Math.round(y(e).height)]), bg: new Set(v.map((e) => getComputedStyle(e).backgroundColor)).size, ym: s.ym, a: s.open ?? s.a, d: s.d, mode: s.mode, t: document.querySelector('.sim-a1').innerText + ((document.querySelector('.sim-late') || {}).innerText || ''), big: v.every((e) => y(e).height >= 44), over: document.documentElement.scrollWidth - innerWidth, pill: [...document.querySelectorAll('.sim-dayl')].filter((e) => e.offsetHeight).length }; })()`); };
  const press = async (js) => { await c.ev(js); await sleep(500); return see(); }, L = (n) => `document.querySelectorAll('.sim-vw a')[${n}].click()`;
  const m0 = await see(), d0 = await press(L(1)), d1 = await press(`document.querySelector('.dy-grid button[data-n="12"]').click()`), h1 = await press(L(2)), m1 = await press(L(0)), h2 = await press(L(2)), d2 = await press(`document.querySelector('.sim-dayl.bk').click()`), m2 = await press(`document.querySelector('.sim-dayl.bk').click()`), d3 = await press(`document.querySelector('.sim-dayl').click()`);
  const all = [m0, d0, d1, h1, m1, h2, d2, m2, d3], cur = [0, 1, 1, 2, 0, 2, 1, 0, 1];
  ok(at + '3つの切り替えが、どの画面でも同じ場所に同じ大きさで在り、いまの所だけ塗ってある', all.every((x, i) => x.n === 3 && x.cur.join() === String(cur[i]) && x.bg === 2 && x.big && x.over <= 0 && x.pill >= 1 && JSON.stringify(x.box) === JSON.stringify(all[0].box)), JSON.stringify(all.map((x) => [x.cur, x.box, x.over])));
  ok(at + '場所・月・日を持ったまま行き来できる（戻るボタンも）', all.every((x) => x.a === 8 && x.ym === '2026-10') && d0.d === '2026-10-31' && [d1, h1, h2, d2, d3].every((x) => x.d === '2026-10-13'), JSON.stringify(all.map((x) => [x.p, x.a, x.ym, x.d])));
  if (!D.data[IX.last.slice(0, 7)]) { await press(`document.querySelector('[data-sim-day]').__sim.go(8, '${IX.last.slice(0, 7)}', 5)`); const x = await press(L(0)), y = await press(L(1)); const mm = { ja: '年' + +IX.last.slice(5, 7) + '月の合計は', en: 'total appears once the month ends', zh: '年' + +IX.last.slice(5, 7) + '月的合计在月底之后显示' }[l]; ok(at + '月の途中の月から「毎月」へ: いちばん新しい月と、訳の1句。そこから「毎日」へ行くと、見えていた月', x.ym === LAST && x.t.includes(mm) && y.ym === LAST && y.d === LAST + '-05', JSON.stringify([x.ym, x.t, y.ym, y.d])); }
  ok(at + '台本のエラー0', !c.logs.length, c.logs.join(' / ')); await c.close();
}));

ws.close(); srv.close();
console.log(bad.length ? `NG ${bad.length}／${n}` : `OK 売上ラボの頁 ${LIST.length} 本（${n} の確かめ・${LAST}）`);
process.exit(bad.length ? 1 : 0);
