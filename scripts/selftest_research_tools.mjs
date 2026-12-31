// 市場リサーチの「選んで見る」頁を、本物の Chrome（ヘッドレス）で開いて確かめる試験（2026-12-27）。
// 中島さん「NotePC考えると、左にメニューがあったほうが良くない。縦だと狭いよね…切り替えながら結果見るから重要」＝選ぶ所と結果が、下へ動かさずに一緒に見えるかを見張る。
//   node scripts/selftest_research_tools.mjs        ONLY=flash（か calc・tool）…1つの頁だけ   SHOTS=/dir …画像も撮る   （Chrome が無ければ飛ばす）
// 見ること: ①PCの画面で、選ぶ所・答え・図2つ・なぜの文が下へ動かさずに見える ②全部の選び方で、数が頁の元の数字（JSON）と同じ・目盛りと色が動かない ③焼いた絵と台本の絵が同じ
//   ④「くわしく」は押した段だけ・印で来ればその段 ⑤スマホの並びと字の大きさ ⑥キーボードだけで選べる ⑦台本が動かない時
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
const chrome = spawn(chromeBin, ['--headless=new', '--disable-features=MacAppCodeSignClone', '--remote-debugging-port=0', `--user-data-dir=${udir}`, '--no-first-run', '--use-mock-keychain', '--password-store=basic', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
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

// ---- 見通し（/research/flash・日英）: 答え1つ・選ぶ所は左の1列・図は2つ（地図と折れ線）・なぜの文。残りは「くわしく見る」
const LINE = `const Z=JSON.parse(q('#fl-area-data').textContent).ez,V=Z.v,f2=(v)=>v.toFixed(2),lab=()=>qa('.fl-line text.ax').filter((t)=>!t.textContent.startsWith('▲')).map((t)=>t.textContent).join(),hues=()=>qa('.sim-map .sim-a').map((g)=>g.getAttribute('fill')).join();`;
for (const [l, url] of [['ja', '/research/flash'], ['en', '/en/research/flash']]) {
  if (process.env.ONLY && process.env.ONLY !== 'flash') break;
  const at = `[${url}] `, nm = `flash-${l}`;
  const html = fs.readFileSync(fileOf(url), 'utf8');
  for (const f of ['sim.css', 'sim.js', 'research.css', 'flash.js']) ok(at + f + ' の印が、いまのファイルの中身と同じ', html.includes(`"/${f}?v=${sign(f)}"`));
  for (const [w, h] of [[1280, 720], [1366, 700], [1536, 730], [1920, 940], [800, 760]]) jobs.push(async () => {
    const p = await open(url, w, h);
    const r = await p.ev(`const wide=innerWidth>=1024;return {over:document.documentElement.scrollWidth-innerWidth,pk:y(q('.sim-pk')).bottom<=innerHeight+1&&q('.sim-pk').scrollHeight<=q('.sim-pk').clientHeight+1&&y(q('.sim-pk')).right<=y(q('.sim-a1')).left+1,a:y(q('.sim-a1')).top>=44,map:y(q('.sim-map')).bottom<=innerHeight,line:!wide||y(q('.fl-line')).bottom<=innerHeight,why:!wide||(y(q('.fl-w')).bottom<=innerHeight&&y(q('.fl-w')).top>=y(q('.c1')).bottom+4&&y(q('.sim-map')).bottom<=y(q('.c1')).bottom&&y(q('.fl-line')).bottom<=y(q('.c2')).bottom),one:qa('#easy svg').filter((x)=>x.getBoundingClientRect().height).length,big:qa('#easy button,.rs-rail a').every((x)=>!x.offsetParent||y(x).height>=43.5),
      small:[...qa('#easy *,.sim-rail *,.fl-top *').filter((e)=>e.offsetParent&&!e.closest('svg')&&[...e.childNodes].some((c)=>c.nodeType===3&&c.data.trim())&&parseFloat(getComputedStyle(e).fontSize)<12).map((e)=>e.outerHTML.slice(0,90)),...qa('.fl-line text').filter((t)=>parseFloat(getComputedStyle(t).fontSize)*t.getScreenCTM().d<11.5).map((t)=>t.textContent)]}`);
    ok(at + `${w}×${h} で、選ぶ所（44px）・答え・地図・折れ線・なぜの文が、下へ動かさずに見える`, r.over <= 0 && r.big && r.pk && r.a && r.map && r.line && r.why && r.one === 2 && !r.small.length && !p.logs.length, JSON.stringify(r) + p.logs.join('/'));
    await p.shot(`${nm}-${w}x${h}`); await p.close();
  });
  jobs.push(async () => {   // 焼いた絵と、台本の絵が同じ（数は1画素の10分の1まで）
    const k = await open(url, 1366, 700, false), base = await k.ev(`return [q('.fl-line').outerHTML,q('.sim-map').outerHTML,q('.sim-a1').innerHTML.trim(),q('.sim-keys').innerHTML,q('.fl-w').innerHTML,qa('.sim-pk').every((e)=>!e.offsetHeight),document.documentElement.scrollWidth-innerWidth]`); await k.close();
    const p = await open(url, 1366, 700);
    const r = await p.ev(`const D=JSON.parse(q('#fl-area-data').textContent);window.flTop.day(D.today);const t=document.createElement('div');t.innerHTML=window.flTop.svg('1-0','all',660,372);return [t.firstChild.outerHTML,q('.sim-map').outerHTML,q('.sim-a1').innerHTML.trim(),q('.sim-keys').innerHTML,q('.fl-w').innerHTML]`);
    const nums = (s) => s.match(/-?\d+(?:\.\d+)?/g).map(Number), text = (s) => s.replace(/-?\d+(?:\.\d+)?/g, '#');
    ok(at + '焼いた折れ線と台本の折れ線が同じ', text(base[0]) === text(r[0]) && nums(base[0]).every((v, i) => Math.abs(v - nums(r[0])[i]) <= 0.11), [base[0].slice(0, 200), r[0]?.slice(0, 200)]);
    ok(at + '焼いた地図・答え・色の見本・なぜの文と、台本の物が同じ', [1, 2, 3, 4].every((i) => base[i] === r[i]), [1, 2, 3, 4].filter((i) => base[i] !== r[i]).map((i) => [base[i].slice(0, 160), r[i].slice(0, 160)]));
    ok(at + '台本が動かない時は、選ぶ所を出さず、答えと2つの図が残る', base[5] && base[6] <= 0, base.slice(5)); await p.close();
  });
  jobs.push(async () => {   // 全部の選び方: 数・目盛り・色
    const p = await open(url, 1366, 700);
    const r = await p.ev(`${LINE}document.documentElement.style.scrollBehavior='auto';const bad=[],ax={},seen={},today=window.flTop.state().today,add=(s,n)=>new Date(Date.parse(s+'T00:00:00Z')+n*864e5).toISOString().slice(0,10),tom=add(today,1);let k=0;
      const val=(c,s)=>{const K=c==='j'?V.j:V.e[c],R=K.a[s],n=(Date.parse(tom)-Date.parse(K.ld))/864e5;if(n<=0)return R[0][R[0].length-1+n];if(n===1&&R[1])return R[1][0];return undefined;};
      const see=(c,s)=>{k++;const w=c+' '+s,any=[...window.SIM.AREAS,'all'].some((x)=>val(c,x)!==undefined),t=q('.sim-a1').textContent,v=val(c,s);if(any&&v!=null&&!t.includes(f2(v)))bad.push('答え '+w+' '+t);
        const L=lab();ax[c]=ax[c]||L;if(ax[c]!==L)bad.push('目盛り '+w);const H=hues();seen[c]=seen[c]||H;if(seen[c]!==H)bad.push('地図の色 '+w);
        qa('.sim-l').forEach((g)=>{const s0=window.SIM.AREAS[+g.dataset.i],R0=(c==='j'?V.j:V.e[c]).a[s0][0],x0=val(c,s0),x=x0==null?R0[R0.length-1]:x0,z=g.querySelector('.v').textContent;if(any&&(x==null?z!=='—':!z.includes(f2(x))))bad.push('地図 '+w+' '+z);});
        const tv=q('.fl-line .tv');if(any&&v!=null&&(!tv||tv.textContent!==f2(v)))bad.push('青い札 '+w+' '+(tv&&tv.textContent));if(tv){const a=y(q('.fl-line .tg'));if(qa('.fl-line text.v').some((e)=>{const z=y(e);return z.left<a.right&&z.right>a.left&&z.top<a.bottom-3&&z.bottom>a.top+3;}))bad.push('札が字に重なる '+w);}
        const n=q('.fl-w span').textContent;if(!n||/undefined|NaN/.test(q('#easy').textContent))bad.push('なぜ '+w);if(scrollY)bad.push('動いた '+w);if(!q('.sim-a.on')!==(s==='all'))bad.push('印 '+w);
        const b=q('.fl-line').getBoundingClientRect();if(qa('.fl-line text').some((e)=>{const z=e.getBoundingClientRect();return z.left<b.left-1||z.right>b.right+1||z.top<b.top-1||z.bottom>b.bottom+1;}))bad.push('字が切れる '+w);};
      const areas=['all',...window.SIM.AREAS],pickA=(s)=>s==='all'?q('.fl-ez-area button').click():window.flTop.state().cur.area===s||q('.sim-a[data-i="'+window.SIM.AREAS.indexOf(s)+'"]').dispatchEvent(new MouseEvent('click',{bubbles:true}));
      const mm=window.matchMedia;window.matchMedia=(x)=>/reduced/.test(x)?{matches:true}:mm.call(window,x);      // 数を見る間は、線を動かさない
      for(const c of qa('.fl-ez-code button')){c.click();for(const s of areas){pickA(s);see(c.dataset.code,s);}}q('[data-mk=j]').click();for(const s of areas){pickA(s);see('j',s);}
      const o={k,n:bad.length,bad:bad.slice(0,6),ax:Object.entries(ax).map(([c,x])=>c+'='+x),hid:!q('.fl-ez-code').offsetParent,u:location.search};q('[data-mk=e]').click();q('.fl-ez-code button').click();pickA('all');o.back=location.search;
      const cy=(v)=>{const K=V.e['1-0'].a;for(const s of areas){const i=K[s][0].findIndex((x)=>x!=null&&Math.abs(x-v)<.005);if(i>=0)return [s,i];}};      // 同じ値段は、どの選び方でも同じ高さ
      const Y={};for(const c of ['1-0','2-1'])for(const s of areas){V.e[c].a[s][0].forEach((v,i)=>{if(v==null)return;const m=window.flTop.svg(c,s,660,372).match(/<circle[^>]*cy="([\\d.]+)"/g);const j=V.e[c].a[s][0].slice(0,i).filter((x)=>x!=null).length,h=+m[j].match(/cy="([\\d.]+)/)[1];if(Y[v]!==undefined&&Math.abs(Y[v]-h)>.11)o.h='高さ '+c+s+v;Y[v]=h;});}return o`);
    const std = r.ax?.filter((x) => !/^(3-2|j)=/.test(x)).map((x) => x.split('=')[1]);
    ok(at + '全部の選び方（種類×管区・卸×管区）で、答え・地図・なぜの文が元の数と合い、画面が動かない', r.k >= 80 && r.n === 0 && r.hid && /mk=j/.test(r.u) && r.back === '', r);
    ok(at + '目盛りは、管区と種類を替えても動かない（三次調整力②だけ別・同じ値段は同じ高さ）', std?.length === 6 && new Set(std).size === 1 && /^0,2,4,6,8,10,/.test(std[0]) && r.ax.some((x) => /^3-2=0,20,40,60,80,/.test(x)) && r.ax.some((x) => /^j=0,10,20,30,40,50,/.test(x)) && !r.h, [r.ax, r.h]);
    ok(at + '台本の誤り0', !p.logs.length, p.logs.join('/')); await p.close();
  });
  jobs.push(async () => {   // 「あす」の言い方・線の動き・道と住所
    const p = await open(url + '?area=tokyo&code=4-0', 1366, 700);
    const r = await p.ev(`${LINE}const o={},ld=V.e['1-0'].ld,add=(s,n)=>new Date(Date.parse(s+'T00:00:00Z')+n*864e5).toISOString().slice(0,10),T=()=>q('.sim-a1 strong').textContent;o.on=q('.sim-a.on').dataset.i+q('.fl-ez-code [aria-pressed=true]').dataset.code;o.road=q('.fl-road a').getAttribute('href');q('.fl-ez-area button').click();q('.fl-ez-code button').click();
      window.flTop.day(add(ld,-1));o.set=[T(),f2(V.e['1-0'].a.all[0].at(-1)),q('.c1 .t').textContent];window.flTop.day(ld);o.out=[T(),V.e['1-0'].a.all[1]?f2(V.e['1-0'].a.all[1][0]):'',q('.c1 .t').textContent];window.flTop.day(add(ld,9));o.old=[T(),q('.sim-a1 .w').textContent];
      const cy=()=>+q('.fl-line circle:nth-last-of-type(1)').getAttribute('cy');q('.sim-a[data-i="0"]').dispatchEvent(new MouseEvent('click',{bubbles:true}));const a=cy();await nap(120);const b=cy();await nap(500);const c=cy();o.mv=[a,b,c];o.tr=getComputedStyle(q('.sim-a')).transitionDuration;return o`);
    const W = l === 'ja' ? ['あす', 'きょう'] : ['Tomorrow', 'Today'];
    ok(at + '住所の印で同じ選び方が開き、売上ラボへの道に管区が付く', r.on === '24-0' && /area=tokyo/.test(r.road), r);
    ok(at + '「あす」は読む日の次の日: 決まった値段 → 見通し → 古い時は日付だけ', r.set?.[0].startsWith(W[0]) && r.set[0].includes(r.set[1]) && (!r.out[1] || (r.out[0].startsWith(W[0]) && r.out[0].includes(r.out[1]))) && !r.old[0].includes(W[0]) && !r.old[0].includes(W[1]) && /12|\d/.test(r.old[1]), r);
    ok(at + '線は0.3秒で動く', r.mv && (r.mv[0] === r.mv[2] || r.mv[1] !== r.mv[0]) && r.tr === '0.3s' && !p.logs.length, JSON.stringify(r) + p.logs.join('/')); await p.close();
  });
  jobs.push(async () => {   // くわしく: 題だけの目次・押した段だけ・印で来た時
    const p = await open(url + '?area=tokyo#why', 1280, 720);
    const r = await p.ev(`await nap(1300);const o={at:Math.round(y(q('#why')).top),open:qa('.fl-tp').map((x)=>+x.open).join('')};q('.fl-ez-code [data-code="3-2"]').click();await nap(500);o.why=qa('.fl-wc').filter((e)=>!e.hidden).map((e)=>e.dataset.code).join();q('.fl-wc:not([hidden]) .fl-wr[data-area="kansai"]').click();await nap(500);o.sync=[q('.sim-a.on').dataset.i,location.search];
      const T=qa('.fl-tp>summary');T[1].click();await nap(300);o.one=qa('.fl-tp').map((x)=>+x.open).join('');o.pk=y(q('.sim-pk')).top>=40&&y(q('.sim-pk')).bottom<=innerHeight+1;o.nine=y(q('#ez-chart svg')).width>500;const P=()=>[...qa('#ez-chart svg text')].map((t)=>t.textContent).filter((t)=>/^\\d+$/.test(t)).slice(0,3).join();q('.fl-ez-code [data-code="1-0"]').click();const a=P();q('.fl-ez-code [data-code="4-0"]').click();o.same=a===P();
      const sm=()=>qa('.fl-sm svg').length&&[...q('.fl-sm svg').querySelectorAll('text')].map((t)=>t.textContent).filter((t)=>/^\\d+$/.test(t)).join();T[0].click();await nap(300);const s1=sm();q('.fl-ez-code [data-code="1-0"]').click();await nap(200);o.sm=[s1,sm()];
      o.over=[];for(const t of T){if(!t.parentNode.open)t.click();await nap(120);if(document.documentElement.scrollWidth>innerWidth)o.over.push(t.textContent.trim());}
      q('#more').open=false;location.hash='#schedule';await nap(1200);o.h=[q('#more').open,q('#schedule').closest('details').open,Math.round(y(q('#schedule')).top)];return o`);
    ok(at + '印（#why・#schedule）で来ると、その段まで開いて頭から見える', r.at >= 40 && r.at < 200 && r.open === '1000000' && r.h?.[0] && r.h[1] && r.h[2] >= 40 && r.h[2] < 200, r);
    ok(at + '題を押すと、その段だけが開く・左の選ぶ所は残る・横にはみ出さない', r.one === '0100000' && r.pk && r.nine && !r.over.length, r);
    ok(at + '「くわしく」の中でも、選んだ種類と管区がそろい、目盛りは動かない', r.why === '3-2' && r.sync?.[0] === '5' && /area=kansai/.test(r.sync[1]) && r.same && r.sm[0] === r.sm[1] && !p.logs.length, JSON.stringify(r) + p.logs.join('/')); await p.close();
  });
  for (const [w, h] of [[390, 844], [375, 667]]) jobs.push(async () => {   // スマホ
    const p = await open(url, w, h);
    const r = await p.ev(`const T=['.sim-rail','.sim-a1','.sim-pk','.c1','.c2','.fl-w','.fl-road'].map((s)=>y(q(s)).top),o={over:document.documentElement.scrollWidth-innerWidth,ord:T.every((t,i)=>!i||t>T[i-1]),map:y(q('.sim-map')).top<innerHeight*.72,pk:y(q('.sim-pk')).height<70,fix:!qa('body *').some((e)=>getComputedStyle(e).position==='fixed'&&e.getBoundingClientRect().height&&e.getBoundingClientRect().top>innerHeight/2&&!e.closest('header,.scix-header-nav,.scix-float-cta')),
      low:qa('#easy button,.sim-rail a').filter((x)=>x.offsetParent&&y(x).height<43.5).map((x)=>x.textContent)};q('.fl-ez-code [data-code="3-2"]').click();await nap(400);o.chg=q('.sim-a1').textContent;q('#more').open=true;o.tiny=[];qa('.fl-tp').forEach((t)=>t.removeAttribute('name'));qa('.fl-tp').forEach((t)=>{t.open=true;});dispatchEvent(new Event('resize'));await nap(900);
      qa('svg text').forEach((t)=>{if(!t.getBoundingClientRect().width||t.closest('header,footer'))return;const f=parseFloat(getComputedStyle(t).fontSize)*t.getScreenCTM().d;if(f<8.95)o.tiny.push(f.toFixed(1)+' '+t.textContent+' '+(t.ownerSVGElement.getAttribute('aria-label')||''));});o.tiny=o.tiny.slice(0,4);o.over2=document.documentElement.scrollWidth-innerWidth;return o`);
    await p.shot(`${nm}-${w}`);
    ok(at + `スマホ ${w}×${h}: 答え → 選ぶ1段 → 地図 → 折れ線 → なぜ の順・貼り付く帯なし・押す所44px`, r.over <= 0 && r.ord && r.map && r.pk && r.fix && !r.low.length && (l === 'ja' ? /三次調整力②/ : /Tertiary 2/).test(r.chg), r);
    ok(at + `スマホ ${w}×${h}: 「くわしく」の図の字も9px以上・横にはみ出さない`, !r.tiny?.length && r.over2 <= 0 && !p.logs.length, JSON.stringify(r) + p.logs.join('/')); await p.close();
  });
  jobs.push(async () => {   // キーボードだけ
    const p = await open(url, 1280, 720);
    let hit = ''; for (let i = 0; i < 80; i++) { await p.key('Tab', 'Tab', 9); hit = await p.ev(`const a=document.activeElement;return a.matches('.sim-a[data-i="2"]')?getComputedStyle(a).outlineStyle:''`); if (hit) break; }
    await p.key('Enter', 'Enter', 13);
    const r = await p.ev(`await nap(400);return [q('.sim-a.on')?.dataset.i,document.activeElement.dataset.i,location.search]`);
    ok(at + 'キーボードだけで地図の管区を選べ、いまいる所が見える', hit === 'solid' && r[0] === '2' && r[1] === '2' && /area=tokyo/.test(r[2]), JSON.stringify([hit, r])); await p.close();
  });
}

// ---- 入口（/research・/en/research）と「過去の月を選んで見る」（#tool。図は毎月 column56 の台本が入れる）
const VIEWS = ['f56-room2', 'f56-cap', 'f56-bought', 'f56-boughth', 'f56-bundle'];
for (const [l, url] of [['ja', '/research'], ['en', '/en/research']]) {
  if (process.env.ONLY && process.env.ONLY !== 'tool') break;
  const at = `[${url}] `, html = fs.readFileSync(fileOf(url), 'utf8'), sec = html.slice(html.indexOf('<!--RT-->'), html.indexOf('<!--/RT-->'));
  for (const f of ['sim.css', 'sim.js', 'research.css', 'research-tool.js']) ok(at + f + ' の印が、いまのファイルの中身と同じ', html.includes(`"/${f}?v=${sign(f)}"`));
  ok(at + '1基の額（万円・¥…M）を置かない（売上ラボの持ち場）', sec.length > 1e5 && !/万円|億円|¥\d[\d.,]*(?:M|K| million)/.test(sec.replace(/<svg.*?<\/svg>/gs, '')));
  ok(at + '前の頁の図の番号が残らない', !/図(?:19|2[0-4])|1つ前の図|Figure (?:19|2[0-4])|figure (?:before|above)/.test(sec));
  ok(at + '図5つとも、下の1文・畳んだ説明・取引所の決まった出典が在る', (sec.match(/class="rt-one">[^<]{15,}/g) || []).length === 5 && (sec.match(/<details class="sim-read rt-say">/g) || []).length === 5 && (sec.match(l === 'ja' ? /class="rt-src">出典: 一般社団法人電力需給調整力取引所『/g : /class="rt-src">Source: Based on “/g) || []).length === 5);
  for (const [w, h] of [[1280, 720], [1366, 700], [1920, 940], [390, 844], [320, 640]]) jobs.push(async () => {   // 入口
    const p = await open(url, w, h);
    const r = await p.ev(`const L=qa('.rs-list li'),k=L.map((x)=>x.querySelector('a').getAttribute('href').slice(-7)),C=qa('.rs-card').map((a)=>a.getAttribute('href'));return {over:document.documentElement.scrollWidth-innerWidth,C,n:L.length,ord:k.join()===[...k].sort().reverse().join(),new:C[1].endsWith(k[0]),cards:y(qa('.rs-card')[2]).bottom<=innerHeight,list:y(q('#monthly')).top<innerHeight,tool:q('#tool').offsetHeight,rail:q('.rs-rail').offsetHeight,pad:getComputedStyle(document.body).paddingLeft,
      low:qa('.rs-card,.rs-list a.t').filter((a)=>y(a.closest('li')).height<43.5).length,same:new Set(qa('.rs-links a').map((a)=>a.textContent.trim())).size===qa('.rs-links a').length,h1:qa('h1').length}`);
    ok(at + `${w}×${h} 入口: 行き先3つ → 月号の一覧（新しい順）が見え、道具は閉じている`, r.over <= 0 && r.C.length === 3 && r.C[0] === url + '/flash' && r.C[2] === url + '#tool' && r.new && r.ord && r.n >= 9 && r.cards && (r.list || h < 700) && !r.tool && !r.rail && r.pad === '0px' && !r.low && r.same && r.h1 === 1 && !p.logs.length, JSON.stringify(r) + p.logs.join('/'));
    await p.shot(`hub-${l}-${w}`); await p.close();
  });
  for (const [w, h] of [[1280, 590], [1280, 720], [1366, 700], [1920, 940]]) jobs.push(async () => {
    const p = await open(url + '#tool', w, h);
    const r = await p.ev(`const out=[];for(const v of ${JSON.stringify(VIEWS)}){q('.rt-views [data-v="'+v+'"]').click();scrollTo({top:0,behavior:'instant'});await nap(420);const b=q('#tool .sim-pk'),B=y(b),f=q('.rt-v.on figure'),s=y([...f.querySelectorAll('.c56w svg')].find((x)=>x.getBoundingClientRect().height>0)),c=y(f.querySelector('.c56cap'));
      out.push([v,B.bottom<=innerHeight+1&&B.right<=c.left+1&&(innerHeight<700||b.scrollHeight<=b.clientHeight+1)&&qa('#tool .sim-pk button').every((x)=>!x.offsetParent||y(x).height>=43.5),c.top>=44&&s.bottom<=innerHeight+2,Math.round(s.bottom)-innerHeight,qa('.rt-v').filter((x)=>x.offsetHeight).length===1,document.documentElement.scrollWidth-innerWidth,innerHeight<700||y(f.querySelector('.rt-one')).bottom<=innerHeight+2])}
      return {out,cut:qa('#tool .sim-pk button').filter((x)=>x.offsetParent&&x.scrollWidth>x.clientWidth+1).map((x)=>x.textContent),hub:q('#monthly').offsetHeight+q('.rs-top').offsetHeight,cur:q('.rs-rail [aria-current]').getAttribute('href')}`);
    ok(at + `${w}×${h} で、見る物5つとも、選ぶ所・図の全部・下の1文が下へ動かさずに見える`, r.out?.length === 5 && r.out.every((x) => x[1] && x[2] && x[4] && x[5] <= 0 && x[6]) && !r.cut.length && !r.hub && r.cur === url + '#tool' && !p.logs.length, JSON.stringify(r) + p.logs.join('/'));
    await p.shot(`tool-${l}-${w}x${h}`); await p.close();
  });
  jobs.push(async () => {   // 全部の月×管区・目盛り
    const p = await open(url + '#tool', 1280, 720);
    const r = await p.ev(`const bad=[];let k=0;const cap=()=>q('.rt-v.on .c56cap').textContent,opt=()=>q('.rt-ym').options[q('.rt-ym').selectedIndex].textContent,mon=(t)=>t.replace(/^(\\w{3})\\w* (\\d{4})$/,'$1 $2');const mm=window.matchMedia;window.matchMedia=(x)=>/reduced/.test(x)?{matches:true}:mm.call(window,x);
      const ax=()=>[...q('.rt-v.on .c56w svg').querySelectorAll('text')].map((t)=>t.textContent).filter((t)=>/^[\\d,]+0{3}$|^0$/.test(t)).slice(0,6).join(' ');let A0='';
      for(const v of ['f56-room2','f56-bought','f56-boughth','f56-bundle']){q('.rt-views [data-v="'+v+'"]').click();const m=q('.rt-ym').options.length,A=v==='f56-room2'?[null]:qa('.rt-areas button');
        const C=v==='f56-bought'?JSON.parse(q('#f56-bought script').textContent.match(/var C=(\\{.*?\\}),L=C\\.L/s)[1]):0;
        for(let j=0;j<m;j++){q('.rt-ym').selectedIndex=j;q('.rt-ym').dispatchEvent(new Event('change',{bubbles:true}));A.forEach((a,i)=>{k++;if(a)a.click();const t=cap(),w=v+' '+opt()+' '+(a?a.textContent:'');
          if(!t.includes(opt())&&!t.includes(mon(opt())))bad.push('月 '+w+' | '+t.slice(0,90));if(a&&(a.getAttribute('aria-pressed')!=='true'||qa('.rt-areas [aria-pressed=true]').length!==1))bad.push('印 '+w);if(a&&i<9&&!t.includes(a.textContent))bad.push('管区 '+w);
          if(v==='f56-room2'){A0=A0||ax();if(ax()!==A0)bad.push('目盛り '+w+' '+ax());}
          if(C&&C.S[j][i]){const d=Math.floor(C.S[j][i][9]/10+.5+1e-9),g=q('#f56-bought .v1').textContent;if(d>0&&d<100&&parseInt(g,10)!==d)bad.push('数 '+w+' '+g+'/'+d);}})}
        if(q('.rt-ym').selectedIndex!==m-1||!q('#tool .sim-next').disabled)bad.push('終わりの月 '+v);}
      return {k,A0,bad:bad.slice(0,5),n:bad.length}`);
    ok(at + '全部の月×管区で、図の題・選ぶ所の印・買われた回数が元の数に合い、量の目盛りは動かない', r.k > 400 && r.n === 0 && /^0 1,000 /.test(r.A0) && !p.logs.length, JSON.stringify(r) + p.logs.join('/')); await p.close();
  });
  jobs.push(async () => {   // 引き継ぎ・値段・リンク・開け閉め
    const p = await open(url + '#f56-bought', 1280, 590);
    const r = await p.ev(`await nap(900);const o={first:q('.rt-views [aria-pressed=true]').dataset.v,top:scrollY};q('.rt-areas [data-a="8"]').click();q('#tool .sim-prev').click();const g=q('.rt-x');g.value=3;g.dispatchEvent(new Event('input',{bubbles:true}));
      const m=q('.rt-ym').value,st=()=>[q('.rt-areas [aria-pressed=true]').dataset.a,q('.rt-ym').options[q('.rt-ym').selectedIndex].textContent,q('.rt-x').value].join();o.a=st();const y0=scrollY;q('[data-v=f56-boughth]').click();o.b=st();o.fig=q('#f56-boughth input[type=range]').value;o.mv=scrollY-y0;o.url=location.hash;
      {const g=q('.rt-x'),s=q('.rt-ym'),i0=s.selectedIndex,caps=[],go=(i)=>{s.selectedIndex=i;s.dispatchEvent(new Event('change',{bubbles:true}));};const put=(v)=>{q('.rt-x').value=v;q('.rt-x').dispatchEvent(new Event('input',{bubbles:true}));},ends=new Set();let hi=0,at=0;for(let i=0;i<s.options.length;i++){go(i);ends.add(q('.rt-x').max+'/'+[...q('#f56-bought').querySelectorAll('.c56w svg text')].filter((t)=>/^\\d+$/.test(t.textContent)&&t.getAttribute('text-anchor')!=='middle').map((t)=>t.textContent).join());put(q('.rt-x').max);const c=+q('.rt-x').value;caps.push(c);if(c>hi){hi=c;at=i;}}o.ends=[...ends];go(at);q('.rt-x').value=hi;q('.rt-x').dispatchEvent(new Event('input',{bubbles:true}));go(caps.indexOf(Math.min(...caps)));const lo=+q('.rt-x').value;go(at);o.cap=[hi,Math.min(...caps),lo,+q('.rt-x').value];q('.rt-x').value=3;q('.rt-x').dispatchEvent(new Event('input',{bubbles:true}));go(i0);}
      q('[data-v=f56-bundle]').click();q('.rt-areas [data-a="9"]').click();o.all=q('.rt-areas [aria-pressed=true]').dataset.a;q('[data-v=f56-bought]').click();o.c=st();q('[data-v=f56-bundle]').click();o.again=q('.rt-areas [aria-pressed=true]').dataset.a;o.keep=JSON.stringify(SIM.get());
      location.hash='#f56-cap';await nap(300);o.hash=q('.rt-views [aria-pressed=true]').dataset.v;o.say=!!q('.rt-all').offsetParent&&!q('.rt-ym').offsetParent&&!q('.rt-x').offsetParent;
      location.hash='#monthly';await nap(300);o.shut=[q('#tool').offsetHeight,q('#monthly').offsetHeight>200];qa('.rs-card')[2].click();await nap(400);o.re=[q('#tool').offsetHeight>300,scrollY,q('.rs-top').offsetHeight];return o`);
    ok(at + '前からのリンク（#f56-…）で、その図が開いて頁の頭から見える', r.first === 'f56-bought' && r.top === 0 && r.hash === 'f56-cap' && r.say, r);
    ok(at + '管区・月・値段は、図を替えても引き継ぐ（9つの合計も覚える）・住所も替わる', r.a === r.b && r.a === r.c && r.a?.startsWith('8,') && r.a.endsWith(',3') && r.fig === '3' && r.mv === 0 && r.all === '9' && r.again === '9' && r.url === '#f56-boughth' && /"area":8/.test(r.keep) && !p.logs.length, JSON.stringify(r) + p.logs.join('/'));
    ok(at + '上限の低い月を通っても、戻れば選んだ値段のまま（2026-12-28）', r.cap?.[0] > r.cap?.[1] && r.cap[2] === r.cap[1] && r.cap[3] === r.cap[0], r.cap);
    ok(at + '「いくらなら」の横の端とつまみの端は、どの月も同じ（2026-12-28）', r.ends?.length === 1, r.ends);
    ok(at + '月号の一覧の印で閉じ、札を押すとまた開く', r.shut?.[0] === 0 && r.shut[1] && r.re[0] && r.re[1] === 0 && r.re[2] === 0, r);
    await p.close();
    const o = await open((l === 'ja' ? '' : '/en') + '/column-bess-earnings-markets#f56-bundle', 1280, 590), t = await o.ev(`await till(()=>/research/.test(location.pathname)&&window.SIM&&q('.rt-views [aria-pressed=true]'));await nap(300);return [location.pathname,q('.rt-views [aria-pressed=true]')?.dataset.v]`);
    const t2 = Array.isArray(t) ? t : await o.ev(`return [location.pathname,q('.rt-views [aria-pressed=true]')?.dataset.v]`);      // 頁が替わる途中で切れた時は、替わった先で見る
    ok(at + '「しくみ」の頁の前からのリンクが、移した先の同じ図へ届く', t2[0] === url && t2[1] === 'f56-bundle', JSON.stringify([t, t2])); await o.close();
  });
  for (const [w, h] of SP) jobs.push(async () => {   // スマホ
    const p = await open(url + '#f56-boughth', w, h);
    const r = await p.ev(`await nap(700);const o={over:document.documentElement.scrollWidth-innerWidth,pk:y(q('#tool .sim-pk')).height,cap:y(q('.rt-v.on .c56cap')).top/innerHeight};const t=q('.rt-v.on .c56cap').textContent;q('.rt-areas [data-a="0"]').click();o.chg=t!==q('.rt-v.on .c56cap').textContent;o.low=qa('#tool .sim-pk button,.rs-rail a').filter((x)=>x.offsetParent&&y(x).height<43.5).map((x)=>x.textContent);
      o.wide=[];for(const v of qa('.rt-views button')){v.click();if(document.documentElement.scrollWidth>innerWidth)o.wide.push(v.textContent)}return o`);
    ok(at + `スマホ ${w}×${h}: 選ぶ所の下に、図の題が最初の画面に入る・押すと替わる・押す所44px`, r.over <= 0 && r.pk < 230 && r.cap < 0.75 && r.chg && !r.low.length && !r.wide.length && !p.logs.length, JSON.stringify(r) + p.logs.join('/')); await p.shot(`tool-${l}-${w}`); await p.close();
  });
  jobs.push(async () => {   // キーボードだけ・台本なし
    const p = await open(url + '#tool', 1280, 590); await sleep(500);
    let hit = ''; for (let k = 0; k < 90; k++) { await p.key('Tab', 'Tab', 9); hit = await p.ev(`const a=document.activeElement;return a.dataset.v==='f56-boughth'&&a.closest('.sim-pk')?getComputedStyle(a).outlineStyle+getComputedStyle(a).outlineWidth:''`); if (hit) break; }
    await p.key('Enter', 'Enter', 13); const r = await p.ev(`await nap(100);return q('.rt-v.on').dataset.v`);
    ok(at + 'キーボードだけで見る物を選べ、いまいる所が見える', /^solid3px/.test(hit) && r === 'f56-boughth', JSON.stringify([hit, r])); await p.close();
    const k = await open(url, 1280, 720, false), m = await k.ev(`return {bd:qa('#tool .sim-pk,#tool .sim-panel,.rs-rail').every((e)=>!e.offsetHeight),figs:qa('#tool figure.c56fig').filter((e)=>e.offsetHeight>200).length,over:document.documentElement.scrollWidth-innerWidth}`);
    ok(at + '台本が動かない時は、選ぶ所を出さず、最新の月の図が5つ並ぶ', m.bd && m.figs === 5 && m.over <= 0, m); await k.close();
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
      if(!pc){await go('#cc-m',-innerHeight+80);o.stay=B('.cc-out').top>=90&&B('.cc-out').bottom<B('#cc-m').top;}o.t=t;o.d=new Set(t).size;const W=()=>parseFloat(q('.cc-bars li[data-a="2"] i').style.width)/parseFloat(q('.cc-bars li[data-a="2"] em').textContent.match(/[\\d.]+/)[0]),w0=W();k.value=7;k.dispatchEvent(new Event('input',{bubbles:true}));o.fix=Math.abs(W()-w0)<.06&&Math.abs(w0-5)<.06;return o`);      // 棒の長さは、どの設定でも 1年＝5%（端は20年）
    ok(at + `${w}×${h} で、条件を動かしながら回収の年数が見える・棒の目盛りは動かない`, r.over <= 0 && r.out && r.ctl && r.side && r.bars && !r.cut && r.d === 3 && r.fix && r.stay !== false && !p.logs.length, JSON.stringify(r) + p.logs.join('/'));
    if (w === 1280) await p.shot(`calc-${url.slice(1, 3) === 'co' ? 'ja' : url.slice(1, 3)}-${w}x${h}`);
    await p.close();
  });
}

let i = 0; const errs = [];
await Promise.all(Array.from({ length: 4 }, async () => { while (i < jobs.length) { const j = jobs[i++]; try { await j(); } catch (e) { errs.push(e); ok('試験そのものが動く', false, e.stack); } } }));
ws.close(); srv.close();
console.log(bad.length ? `NG ${bad.length}／${n}` : `OK 市場リサーチの選んで見る頁（${n} の確かめ）`);
process.exit(bad.length ? 1 : 0);
