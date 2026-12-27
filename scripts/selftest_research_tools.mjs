// 市場リサーチの「選んで見る」頁を、本物の Chrome（ヘッドレス）で開いて確かめる試験（2026-12-27）。
// 中島さん「NotePC考えると、左にメニューがあったほうが良くない。縦だと狭いよね…切り替えながら結果見るから重要」＝選ぶ所と結果が、下へ動かさずに一緒に見えるかを見張る。
//   node scripts/selftest_research_tools.mjs        ONLY=flash …1つの頁だけ   SHOTS=/dir …画像も撮る   （Chrome が無ければ飛ばす）
// 見ること: ①5つのPCの画面で、条件の板が全部・結果の頭が見え、横にはみ出さず、台本の誤り0 ②全部のボタンで、結果の数が頁の元の数字（JSON）と同じ・画面が動かない
//   ③「くわしく」でも、選んだ物が効く段の間だけ板が付いてくる・図を押すと板も替わる ④スマホの引き出し（上40%に結果が残る） ⑤キーボードだけで選べる ⑥台本が動かない時 ⑦住所の印・戻す・リンクを写す
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { spawn } from 'node:child_process';
import { closeWithMe } from './_chrome_guard.mjs';

const ROOT = path.resolve(import.meta.dirname, '..');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const chromeBin = [process.env.CHROME_BIN, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].filter(Boolean).find((x) => fs.existsSync(x));
if (!chromeBin) { console.log('SKIP: Chrome が見つからない（CHROME_BIN で指す）'); process.exit(0); }
const bad = []; let n = 0;
const ok = (name, c, more = '') => { n++; if (!c) { bad.push(name); console.log('NG', name, String(typeof more === 'string' ? more : JSON.stringify(more)).slice(0, 500)); } };
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg' };
const fileOf = (u) => { let f = path.join(ROOT, u); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); return path.extname(f) ? f : f + '.html'; };
const srv = http.createServer((q, r) => { const f = fileOf(decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(ROOT) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(fs.readFileSync(f)); });
await new Promise((r) => srv.listen(0, '127.0.0.1', r));
const BASE = `http://127.0.0.1:${srv.address().port}`;
const udir = fs.mkdtempSync(path.join(os.tmpdir(), 'restools-'));
const chrome = spawn(chromeBin, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${udir}`, '--no-first-run', '--use-mock-keychain', '--password-store=basic', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
closeWithMe(chrome, udir);
let port = ''; for (let i = 0; i < 80 && !port; i++) { await sleep(250); try { port = fs.readFileSync(path.join(udir, 'DevToolsActivePort'), 'utf8').split('\n')[0]; } catch { /* まだ */ } }
const ws = new WebSocket((await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl);
await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let id = 0; const wait = new Map(), onEvent = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { const w = wait.get(m.id); wait.delete(m.id); m.error ? w[1](new Error(m.error.message)) : w[0](m.result); } else onEvent.get(m.sessionId)?.(m); };
const send = (method, params = {}, sessionId) => new Promise((a, b) => { wait.set(++id, [a, b]); ws.send(JSON.stringify({ id, method, params, sessionId })); });
async function open(url, w, h, js = true) {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const S = (m, p) => send(m, p, sessionId), logs = [];
  onEvent.set(sessionId, (m) => {
    if (m.method === 'Fetch.requestPaused') S('Fetch.failRequest', { requestId: m.params.requestId, errorReason: 'BlockedByClient' }).catch(() => {});
    if (m.method === 'Runtime.exceptionThrown') logs.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') logs.push(m.params.args.map((a) => a.value || a.description).join(' '));
  });
  await S('Fetch.enable', { patterns: [{ urlPattern: 'https://*' }] });   // 外へは出ない
  await S('Page.enable'); await S('Runtime.enable'); await S('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 700 });
  await S('Emulation.setFocusEmulationEnabled', { enabled: true });
  await S('Emulation.setScriptExecutionDisabled', { value: !js });
  await S('Page.navigate', { url: BASE + url });
  const LIB = `const q=(s)=>document.querySelector(s),qa=(s)=>[...document.querySelectorAll(s)],y=(e)=>e.getBoundingClientRect(),nap=(t)=>new Promise((r)=>setTimeout(r,t)),till=async(f)=>{for(let i=0;i<60&&!f();i++)await nap(50);return !!f();},go=async(s,d=0)=>{document.documentElement.style.scrollBehavior='auto';for(let i=0;i<5;i++){q(s).scrollIntoView();scrollBy(0,d);await nap(160);}};`;
  const ev = async (x) => { const r = await S('Runtime.evaluate', { expression: `(async()=>{${LIB}${x}})()`, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) return { err: r.exceptionDetails.exception?.description || r.exceptionDetails.text }; return r.result.value; };
  for (let i = 0; i < 80; i++) { await sleep(80); if ((await ev(`return document.readyState==='complete'&&location.href!=='about:blank'`)) === true) break; }
  await sleep(js ? 450 : 100);
  const key = async (k, code, vk) => { for (const type of ['keyDown', 'keyUp']) await S('Input.dispatchKeyEvent', { type, key: k, code, windowsVirtualKeyCode: vk, text: type === 'keyDown' && k === 'Enter' ? '\r' : undefined }); };
  return { ev, logs, key, async shot(nm) { if (process.env.SHOTS) { const r = await S('Page.captureScreenshot', { format: 'png' }); fs.mkdirSync(process.env.SHOTS, { recursive: true }); fs.writeFileSync(path.join(process.env.SHOTS, nm + '.png'), Buffer.from(r.data, 'base64')); } }, async close() { onEvent.delete(sessionId); await send('Target.closeTarget', { targetId }).catch(() => {}); } };
}
const sign = (f) => createHash('md5').update(fs.readFileSync(path.join(ROOT, f))).digest('hex').slice(0, 8);
const PC = [[1280, 590], [1280, 660], [1366, 625], [1536, 730], [1920, 940]], SP = [[390, 760], [375, 560]];
const jobs = [];

// ---- 見通し（/research/flash・日英）
for (const [l, url] of [['ja', '/research/flash'], ['en', '/en/research/flash']]) {
  if (process.env.ONLY && process.env.ONLY !== 'flash') break;
  const at = `[${url}] `, nm = `flash-${l}`;
  const html = fs.readFileSync(fileOf(url), 'utf8');
  for (const f of ['sim.css', 'sim.js']) ok(at + f + ' の印が、いまのファイルの中身と同じ', html.includes(`"/${f}?v=${sign(f)}"`));
  for (const [w, h] of PC) jobs.push(async () => {
    const p = await open(url, w, h);
    const r = await p.ev(`const b=q('.sim-bd');return {over:document.documentElement.scrollWidth-innerWidth,board:y(b).bottom<=innerHeight&&b.scrollHeight<=b.clientHeight+1&&y(b).width>240,left:y(b).right<=y(q('#ez-tiles')).left,tiles:y(q('#ez-tiles')).bottom<=innerHeight,chart:y(q('#ez-chart svg')).top<innerHeight-150,all:y(q('#ez-chart svg')).bottom<=innerHeight,small:qa('#easy *').filter((e)=>e.offsetParent&&!e.closest('svg')&&[...e.childNodes].some((c)=>c.nodeType===3&&c.data.trim())&&parseFloat(getComputedStyle(e).fontSize)<11).map((e)=>e.outerHTML.slice(0,90))}`);
    ok(at + `${w}×${h} で、条件の板・4つの数・9管区の図が、下へ動かさずに見える`, r.over <= 0 && r.board && r.left && r.tiles && r.chart && (h < 650 || r.all) && !r.small.length && !p.logs.length, JSON.stringify(r) + p.logs.join('/'));
    await p.shot(`${nm}-${w}x${h}`); await p.close();
  });
  jobs.push(async () => {   // 全部のボタン
    const p = await open(url, 1280, 590);
    const r = await p.ev(`const Z=JSON.parse(q('#fl-area-data').textContent).ez,bad=[],f2=(v)=>(Math.round(v*100)/100).toFixed(2);let k=0;
      const see=(row,what)=>{k++;const t=q('#ez-tiles').textContent;if(row&&row[3]!=null&&!t.includes(f2(row[3])))bad.push(what);if(scrollY)bad.push('動いた '+what);};
      for(const c of qa('.fl-ez-code button')){c.click();for(const a of qa('.fl-ez-area button')){a.click();const s=a.dataset.area;see((Z.e[c.dataset.code]||{})[s],c.dataset.code+' '+s);
        if(a.getAttribute('aria-pressed')!=='true'||c.getAttribute('aria-pressed')!=='true'||qa('.fl-ez-area [aria-pressed=true]').length!==1)bad.push('印 '+s);if(!q('#ez-sel').textContent.includes(Z.short[c.dataset.code]))bad.push('名前 '+s);}}
      q('[data-mk=j]').click();for(const a of qa('.fl-ez-area button')){a.click();see(Z.j[a.dataset.area],'j '+a.dataset.area);}const hid=!q('.fl-ez-code').offsetParent;const u=location.search;
      const cut=qa('#ez-chart svg g').filter((g)=>{const R=g.querySelector('rect').getBBox();return [...g.querySelectorAll('text')].some((t)=>{const B=t.getBBox();return B.x<R.x-2||B.x+B.width>R.x+R.width+2;});}).length;
      q('.sim-reset').click();return {k,bad,hid,u,cut,back:location.search,sel:q('#ez-sel').textContent,off:q('.sim-reset').disabled}`);
    ok(at + '全部のボタン（種類×管区・卸×管区）で、数が元の数字と同じ・画面が動かない', r.k === 80 && !r.bad?.length && r.hid && /mk=j/.test(r.u) && /area=kyushu/.test(r.u), r);
    ok(at + '卸の図の数字が、となりの枠に切られない', r.cut === 0, r.cut);
    ok(at + '「戻す」で、はじめの形と住所に戻る', r.back === '' && r.off === true, r);
    const c = await p.ev(`let got='';Object.defineProperty(navigator,'clipboard',{value:{writeText:(t)=>{got=t;return Promise.resolve();}},configurable:true});q('.fl-ez-area [data-area=tokyo]').click();q('.sim-copy').click();await nap(80);return [got,q('.sim-copy').textContent,document.querySelector('.fl-road a').getAttribute('href')]`);
    ok(at + '「リンクを写す」と、売上ラボへの道に管区が入る', /\?area=tokyo$/.test(c[0]) && c[1].startsWith('✓') && /area=tokyo/.test(c[2]) && !p.logs.length, JSON.stringify(c) + p.logs.join('/'));
    await p.close();
  });
  jobs.push(async () => {   // くわしく: 段ごとの板
    const p = await open(url + '?area=tokyo', 1280, 660);
    const r = await p.ev(`q('#more').open=true;await nap(200);const b=q('.sim-bd'),o={};const st=()=>({use:b.parentNode.dataset.simUse,seen:y(b).top>=40&&y(b).bottom<=innerHeight+1,g:qa('.sim-bd .sim-g').filter((g)=>g.offsetParent).map((g)=>g.dataset.g).join(' ')});
      await go('#grid',300);o.a=st();const c=q('.fl-ez-code [data-code="3-2"]'),t0=y(c).top;c.click();await nap(250);o.mv=Math.abs(y(c).top-t0);o.why=qa('.fl-wc').filter((e)=>!e.hidden).map((e)=>e.dataset.code).join();o.on=qa('.fl-cp.on').map((e)=>e.dataset.code).join();
      await go('#why',300);q('.fl-wc:not([hidden]) .fl-wr[data-area="kansai"]').click();await nap(200);o.sync=[q('.fl-ez-area [aria-pressed=true]').dataset.area,q('.fl-an').textContent,location.search];o.b=st();
      await go('#national',200);o.nat=y(b).bottom<44||y(b).top>innerHeight;await go('#jepx',400);o.j=st();await go('#schedule',400);o.s=st();await go('#columns',100);o.col=y(b).bottom<44||y(b).top>innerHeight;await go('#easy',0);o.e=st();return o`);
    ok(at + '「くわしく」でも、選んだ物が効く段だけ板が付いてくる', r.a?.use === 'code area' && r.a.seen && r.a.g === 'code area' && r.b.seen && r.nat && r.j.use === 'area' && r.j.g === 'area' && r.j.seen && r.s.use === 'area' && r.s.seen && r.col && r.e.use === 'mk code area' && r.e.g === 'mk code area', r);
    ok(at + '「くわしく」で種類を替えると、図の印と理由が替わり、押した所が動かない', r.mv <= 1 && r.why === '3-2' && r.on === '3-2', r);
    ok(at + '理由の行を押すと、板も同じ管区に', r.sync?.[0] === 'kansai' && /area=kansai/.test(r.sync[2]) && !p.logs.length, JSON.stringify(r.sync) + p.logs.join('/'));
    await p.close();
  });
  for (const [w, h] of SP) jobs.push(async () => {   // スマホ
    const p = await open(url, w, h);
    const r = await p.ev(`const b=q('.sim-bd'),d=q('.sim-dk'),o={over:document.documentElement.scrollWidth-innerWidth,shut:getComputedStyle(b).visibility,dock:y(d).bottom<=innerHeight+1&&y(d).top<innerHeight};d.click();await till(()=>getComputedStyle(b).visibility==='visible'&&y(b).top/innerHeight<.43&&y(q('#ez-tiles')).top>=40&&y(q('#ez-tiles')).top+60<y(b).top);await nap(350);o.top=y(b).top/innerHeight;o.tile=y(q('#ez-tiles')).top>=40&&y(q('#ez-tiles')).top+60<y(b).top;
      const t=q('#ez-tiles').textContent;q('[data-code="3-2"]').click();await nap(60);o.chg=t!==q('#ez-tiles').textContent;o.tall=qa('.sim-bd button').filter((x)=>x.offsetParent&&y(x).height<43.5).map((x)=>x.textContent);o.txt=d.querySelector('.x').textContent;return o`);
    await p.shot(`${nm}-${w}x${h}-open`); await p.key('Escape', 'Escape', 27);
    const e = await p.ev(`const b=q('.sim-bd');await till(()=>getComputedStyle(b).visibility==='hidden');const o={end:getComputedStyle(b).visibility};q('#more').open=true;await go('#area-pick',60);const y0=scrollY;q('.sim-dk').click();await nap(350);o.stay=Math.abs(scrollY-y0);o.g=qa('.sim-bd .sim-g').filter((g)=>g.offsetParent).map((g)=>g.dataset.g).join(' ');q('.fl-ez-area [data-area=kyushu]').click();await nap(150);o.an=qa('.fl-ad').filter((x)=>!x.hidden).map((x)=>x.dataset.area).join();o.over=document.documentElement.scrollWidth-innerWidth;return o`);
    ok(at + `スマホ ${w}×${h} の引き出し（上に数が残る・押すと替わる・押す所44px）`, r.over <= 0 && r.shut === 'hidden' && r.dock && r.top >= 0.399 && r.tile && r.chg && !r.tall.length && e.end === 'hidden', JSON.stringify([r, e]));
    ok(at + `スマホ ${w}×${h} の「くわしく」では、見ている所のまま開く`, e.stay <= 1 && e.g === 'code area' && /kyushu/.test(e.an) && e.over <= 0 && !p.logs.length, JSON.stringify(e) + p.logs.join('/'));
    await p.close();
  });
  jobs.push(async () => {   // キーボードだけ
    const p = await open(url, 1280, 590);
    let hit = ''; for (let i = 0; i < 80; i++) { await p.key('Tab', 'Tab', 9); hit = await p.ev(`const a=document.activeElement;return a.dataset.area==='tokyo'&&a.closest('.sim-bd')?getComputedStyle(a).outlineStyle+getComputedStyle(a).outlineWidth:''`); if (hit) break; }
    await p.key('Enter', 'Enter', 13);
    const r = await p.ev(`await nap(100);return [q('.fl-ez-area [aria-pressed=true]').dataset.area,document.activeElement.dataset.area]`);
    ok(at + 'キーボードだけで管区を選べ、いまいる所が見える', /^solid3px/.test(hit) && r[0] === 'tokyo' && r[1] === 'tokyo', JSON.stringify([hit, r])); await p.close();
    const k = await open(url, 1280, 590, false), m = await k.ev(`return {bd:qa('.sim-bd,.sim-dk').every((e)=>!e.offsetHeight),tiles:qa('.fl-ez-tile').length,over:document.documentElement.scrollWidth-innerWidth,w:y(q('#ez-tiles')).width}`);
    ok(at + '台本が動かない時は、板を出さず4つの数が残る', m.bd && m.tiles === 4 && m.over <= 0 && m.w > 900, m); await k.close();
  });
}

// ---- 回収の年数の計算の道具（コラム48-20 図2・日英中）: 左で動かし、右の年数が一緒に見える
for (const url of ['/column-somosomo-20', '/en/column-somosomo-20', '/zh-column-somosomo-20']) {
  if (process.env.ONLY && process.env.ONLY !== 'calc') break;
  const at = `[${url}] `;
  for (const [w, h] of [...PC, [1024, 660], [800, 760], ...SP]) jobs.push(async () => {
    const p = await open(url, w, h);
    const r = await p.ev(`await go('.cc-box',-100);const B=(s)=>y(q(s)),pc=innerWidth>=1024,o={over:document.documentElement.scrollWidth-innerWidth,out:B('.cc-out').top>=90&&B('.cc-out').bottom<=innerHeight,
      ctl:pc?B('#cc-m').bottom<=innerHeight:B('.cc-areas').bottom<=innerHeight,side:!pc||B('.cc-areas').right<B('.cc-out').left,bars:!pc||B('.cc-bars').bottom<=innerHeight,cut:qa('.cc-out div,.cc-out output,.cc-tk button').filter((e)=>e.scrollWidth>e.clientWidth+1).length};
      const t=[q('.cc-main output').textContent];q('.cc-areas [data-a="8"]').click();t.push(q('.cc-main output').textContent);const k=q('#cc-k');k.value=5;k.dispatchEvent(new Event('input',{bubbles:true}));t.push(q('.cc-main output').textContent);
      if(!pc){await go('#cc-m',-innerHeight+80);o.stay=B('.cc-out').top>=90&&B('.cc-out').bottom<B('#cc-m').top;}o.t=t;o.d=new Set(t).size;return o`);
    ok(at + `${w}×${h} で、条件を動かしながら回収の年数が見える`, r.over <= 0 && r.out && r.ctl && r.side && r.bars && !r.cut && r.d === 3 && r.stay !== false && !p.logs.length, JSON.stringify(r) + p.logs.join('/'));
    if (w === 1280) await p.shot(`calc-${url.slice(1, 3) === 'co' ? 'ja' : url.slice(1, 3)}-${w}x${h}`);
    await p.close();
  });
}

let i = 0; const errs = [];
await Promise.all(Array.from({ length: 4 }, async () => { while (i < jobs.length) { const j = jobs[i++]; try { await j(); } catch (e) { errs.push(e); ok('試験そのものが動く', false, e.stack); } } }));
ws.close(); srv.close();
console.log(bad.length ? `NG ${bad.length}／${n}` : `OK 市場リサーチの選んで見る頁（${n} の確かめ）`);
process.exit(bad.length ? 1 : 0);
