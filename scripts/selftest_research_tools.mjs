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

// ---- 見通し（/research/flash・日英）: 左のチェック8つ（はじめは全部付き）と、大きい3種類の図（①地図 ②9つの管区の棒 ③管区ごとの推移と見通し）。残りは「くわしく見る」
const LINE = `document.documentElement.style.scrollBehavior='auto';const D0=JSON.parse(q('#fl-area-data').textContent),V=D0.ez.v,AR=window.SIM?window.SIM.AREAS:D0.slugs,ALL=[...V.codes,'j'],f2=(v)=>v.toFixed(2),chk=(c)=>q('.fl-ck [data-on="'+c+'"]'),
  only=(...cs)=>{for(const c of ALL)if((chk(c).getAttribute('aria-checked')==='true')!==cs.includes(c))chk(c).click();},pickA=(s)=>s==='all'?q('.fl-ez-area button').click():q('.fl-mp .sim-a[data-i="'+AR.indexOf(s)+'"]').dispatchEvent(new MouseEvent('click',{bubbles:true})),
  add=(s,n)=>new Date(Date.parse(s+'T00:00:00Z')+n*864e5).toISOString().slice(0,10),gapd=(a,b)=>(Date.parse(b)-Date.parse(a))/864e5,
  val=(c,s,d)=>{const K=c==='j'?V.j:V.e[c],R=K.a[s],n=gapd(K.ld,d);if(n<=0)return R[0][R[0].length-1+n];if(n===1&&R[1])return R[1][0];return undefined;},
  shownV=(c,s,t)=>{const x=val(c,s,add(t,1)),K=c==='j'?V.j:V.e[c];return x!==undefined&&AR.some((a)=>val(c,a,add(t,1))!==undefined)?x:K.a[s][0].at(-1);},
  maps=()=>qa('.fl-mc').map((e)=>e.dataset.c),bars=()=>qa('#bars .fl-cp').map((e)=>e.dataset.code),trs=()=>qa('.fl-tk .m').map((e)=>ALL.find((c)=>V.n[c]===e.textContent)),
  drawT=async()=>{q('#trend').scrollIntoView();await till(()=>q('.fl-ts'));},
  // 地図の札の頭の4つの字が重なる所（いちばん長い管区の名前の組でも）
  headc=()=>qa('.fl-mc>p').filter((m)=>m.getClientRects().length).flatMap((m)=>{const W=(e)=>{const g=document.createRange();g.selectNodeContents(e);return g.getBoundingClientRect();},[a,b,c,d]=m.children,L=AR.map((s)=>V.ar[s]).sort((x,z)=>z.length-x.length),t=d.textContent,o=[];if(W(a).right>W(b).left-2||W(b).right>y(m).right+1)o.push(a.textContent+'×'+b.textContent);for(const s of [t,V.w.ab.replace('{a}',L[0]).replace('{b}',L[1])]){d.textContent=s;if((W(c).right>W(d).left-2&&W(c).bottom>W(d).top+2)||W(d).right>y(m).right+1)o.push(c.textContent+'×'+s);}d.textContent=t;return o;}),
  // 1つの svg の中の字が、重なる・切れる所
  clash=(g)=>{const b=y(g),T=[...g.querySelectorAll('text')].filter((t)=>t.textContent.trim()&&getComputedStyle(t).visibility!=='hidden').map((t)=>({s:t.textContent,...y(t).toJSON()})),o=[];T.forEach((a,i)=>{if(a.left<b.left-1||a.right>b.right+1||a.top<b.top-2||a.bottom>b.bottom+2)o.push('切れる '+a.s);T.slice(i+1).forEach((c)=>{const w=Math.min(a.right,c.right)-Math.max(a.left,c.left),h=Math.min(a.bottom,c.bottom)-Math.max(a.top,c.top);if(w>1&&h>4)o.push('重なる '+a.s+'×'+c.s);});});return o;},
  tiny=(r)=>[...qa(r+' *').filter((e)=>e.getClientRects().length&&!e.closest('svg,.sim-sr')&&[...e.childNodes].some((c)=>c.nodeType===3&&c.data.trim())&&parseFloat(getComputedStyle(e).fontSize)<12).map((e)=>e.outerHTML.slice(0,90)),...qa(r+' svg text').filter((t)=>t.getClientRects().length&&parseFloat(getComputedStyle(t).fontSize)*t.getScreenCTM().d<11.9).map((t)=>(parseFloat(getComputedStyle(t).fontSize)*t.getScreenCTM().d).toFixed(1)+' '+t.textContent)].slice(0,6);`;
for (const [l, url] of [['ja', '/research/flash'], ['en', '/en/research/flash']]) {
  if (process.env.ONLY && process.env.ONLY !== 'flash') break;
  const at = `[${url}] `, nm = `flash-${l}`;
  const html = fs.readFileSync(fileOf(url), 'utf8');
  for (const f of ['sim.css', 'sim.js', 'research.css', 'flash.js']) ok(at + f + ' の印が、いまのファイルの中身と同じ', html.includes(`"/${f}?v=${sign(f)}"`));
  for (const [w, h] of [[1280, 720], [1366, 700], [1536, 730], [1920, 940]]) jobs.push(async () => {   // はじめの画面
    const p = await open(url, w, h);
    const r = await p.ev(`${LINE}const C=qa('.fl-ck button'),pk=q('.sim-pk'),o={over:document.documentElement.scrollWidth-innerWidth,n:C.length,on:C.every((b)=>b.getAttribute('aria-checked')==='true'&&b.getAttribute('role')==='checkbox'),pk:C.every((b)=>y(b).height>=43.5&&y(b).bottom<=innerHeight+1&&y(b).top>=0)&&pk.scrollHeight<=pk.clientHeight+1&&y(pk).right<=y(q('#maps')).left+1,
      old:qa('.fl-ez-code,.fl-ez-mk,.sim-a1').length,first:y(q('.fl-mc')).top<innerHeight*.4,col:qa('.fl-mc').filter((e)=>Math.abs(y(e).top-y(q('.fl-mc')).top)<2).length,mp:Math.round(y(q('.fl-mp')).height),maps:maps().join(),bars:bars().join(),open:['#maps','#bars','#trend'].map((s)=>!q(s).closest('details')&&y(q(s)).height>200),ord:y(q('#maps')).top<y(q('#bars')).top&&y(q('#bars')).top<y(q('#trend')).top,all:ALL.join(),cmp:qa('.fl-cmp').length};
      await drawT();await nap(150);o.tr=qa('.fl-ts').length;o.trs=trs().join();o.tcol=qa('.fl-tc').filter((e)=>Math.abs(y(e).top-y(q('.fl-tc')).top)<2).length;o.pk2=y(pk).top>=40&&y(pk).bottom<=innerHeight+1;o.tiny=tiny('#fl-top');o.clash=qa('#fl-top svg').filter((g)=>y(g).height>50).flatMap(clash).slice(0,6);o.head=headc();o.low=qa('#fl-top button,.rs-rail a').filter((x)=>x.getClientRects().length&&y(x).height<43.5).map((x)=>x.outerHTML.slice(0,80));return o`);
    ok(at + `${w}×${h} はじめは9つのチェックが全部付き、下へ動かさずに全部見える（44px）・前の1つずつ選ぶボタンは無い`, r.over <= 0 && r.n === 9 && r.on && r.pk && r.pk2 && !r.old && !r.low?.length, r);
    ok(at + `${w}×${h} 3種類の図が畳まずに並び、どれにも8つの市場が出る（地図は4列・9枚は3列）`, r.maps === r.all && r.bars === r.all && r.trs === r.all && r.tr === 9 && r.open?.every(Boolean) && r.ord && r.cmp === 1 && r.col === 4 && r.tcol === 3 && r.first, r);
    ok(at + `${w}×${h} 図の字が12px以上で、重ならず、切れない`, !r.tiny?.length && !r.clash?.length && !r.head?.length, [r.tiny, r.clash, r.head]);
    if (h === 700) ok(at + '1366×700 で、8枚の地図がだいたい1つの画面に入る', r.mp <= 700, r.mp);
    ok(at + `${w}×${h} 台本の誤り0`, !p.logs.length, p.logs.join('/'));
    await p.shot(`${nm}-${w}x${h}`); await p.close();
  });
  jobs.push(async () => {   // 焼いた絵と、台本の絵が同じ
    const take = `[q('.fl-mp').innerHTML,q('.fl-w').innerHTML,q('#maps h3').outerHTML,q('#maps .fl-h small').outerHTML,q('#maps .fl-nt').innerHTML,q('#fl-say').innerHTML]`;
    const k = await open(url, 1366, 700, false), base = await k.ev(`return [${take},qa('.sim-pk').every((e)=>!e.offsetHeight),document.documentElement.scrollWidth-innerWidth,qa('#bars noscript,#trend noscript').length,y(q('.fl-mc')).height]`); await k.close();
    const p = await open(url, 1366, 700), r = await p.ev(`const D=JSON.parse(q('#fl-area-data').textContent);window.flTop.day(D.today);return ${take}`);
    ok(at + '焼いた地図・題・なぜの文・注・読み上げの文と、台本の物が1字も違わない', base[0]?.length === 6 && base[0].every((x, i) => x && x === r[i]), base[0]?.map((x, i) => { if (x === r[i]) return ''; let j = 0; while (x[j] === r[i][j]) j++; return [x.slice(j - 40, j + 60), r[i].slice(j - 40, j + 60)]; }));
    ok(at + '台本が動かない時は、チェックを出さず、地図と、台本が要る事の1行が残る', base[1] && base[2] <= 0 && base[3] === 2 && base[4] > 150, base.slice(1)); await p.close();
  });
  jobs.push(async () => {   // 地図と棒の数が元の数と同じ・目盛りと色は動かない・頭に全国の値段が無い
    const p = await open(url, 1366, 700);
    const r = await p.ev(`${LINE}const bad=[],hue={},ax={},Y={},t=window.flTop.state().today;let k=0;
      const cellv=(x)=>x==='—'||!/\\d/.test(x)?null:+x,near=(a,b,d)=>a!=null&&b!=null&&Math.abs(a-b)<=d;
      const see=(s,w)=>{qa('.fl-mc').forEach((m)=>{const c=m.dataset.c,top=V.top[c][0],big=m.querySelector('strong').textContent,X=AR.map((a)=>shownV(c,a,t));
          AR.forEach((a,i)=>{k++;const v=m.querySelector('.fl-l[data-i="'+i+'"] .v').textContent,g=m.querySelector('.sim-a[data-i="'+i+'"]'),h=g.getAttribute('fill'),out=val(c,a,add(t,1))===undefined&&AR.some((z)=>val(c,z,add(t,1))!==undefined);if(X[i]==null?cellv(v)!==null:v!==f2(X[i]))bad.push('地図 '+w+c+a+' '+v);
            if(out&&h!=='#E5E9F0')bad.push('灰 '+w+c+a);if(!out){const key=c+(X[i]==null?'':X[i]);hue[key]=hue[key]||h;if(hue[key]!==h)bad.push('色 '+w+c+a);}if(g.classList.contains('on')!==(a===s))bad.push('印 '+w+c+a);});
          const F=AR.map((a)=>val(c,a,add(t,1))).filter((x)=>x!=null),G=F.length?F:X.filter((x)=>x!=null);if(s==='all'){if(G.length&&(!big.includes(Math.min(...G).toFixed(1))||!big.includes(Math.max(...G).toFixed(1))))bad.push('幅 '+w+c+' '+big);}else{const v=X[AR.indexOf(s)];if(v!=null&&!big.includes(f2(v)))bad.push('頭 '+w+c+' '+big);}});
        qa('#bars .fl-cp').forEach((e)=>{const c=e.dataset.code;e.querySelectorAll('.fl-ca').forEach((g)=>{k++;const a=g.dataset.area,x=c==='j'?{a7:D0.ez.j[a][2],y:D0.ez.j[a][3]}:D0.hm[c][a],v=g.querySelector('.fl-cv7'),u=g.querySelector('.fl-cvt');if(x.a7!=null&&!near(cellv(v&&v.textContent),x.a7,.0501))bad.push('棒 '+w+c+a);if(x.t&&!near(cellv(u&&u.textContent),x.t[0],.0501))bad.push('あす '+w+c+a);
            const b=g.querySelector('.fl-cb');if(b&&x.a7<=V.top[c][0]){const z=(+b.getAttribute('height'))/x.a7*V.top[c][0];if(x.a7>.3){Y[c[0]==='j'||c==='3-2'?c:'e']=Y[c[0]==='j'||c==='3-2'?c:'e']||z;if(Math.abs(Y[c[0]==='j'||c==='3-2'?c:'e']-z)>1)bad.push('棒の高さ '+w+c+a+z);}}if(g.classList.contains('on')!==(a===s))bad.push('棒の印 '+w+c+a);});
          const L=[...e.querySelectorAll('text')].map((z)=>z.textContent).filter((z)=>/^\\d+$/.test(z)).join();ax[c]=ax[c]||L;if(ax[c]!==L)bad.push('棒の目盛り '+w+c);});
        const T=q('#fl-top').textContent;if(/undefined|NaN|null/.test(T))bad.push('字 '+w);if(/全国(?!の送配電)|ationwide|ational|ll Japan|ystem price|システムプライス/.test(T+q('#fl-top').innerHTML.replace(/class="[^"]*"/g,'')))bad.push('全国 '+w);};
      await drawT();scrollTo(0,0);const H=()=>q('.fl-ts').innerHTML.match(/class="ax"[^>]*>[^<]*/g).join(),h0=H();
      for(const s of ['all',...AR]){pickA(s);see(s,s+' ');if(H()!==h0)bad.push('推移の目盛り '+s);}pickA('all');
      for(const c of ALL){only(c);see('all','1つ ');}q('.fl-ck [data-on="all"]').click();return {k,n:bad.length,bad:bad.slice(0,8),u:location.search,ax}`);
    ok(at + '全部の管区と市場で、地図と棒の数・色・印が元の数と合い、目盛りは動かず、頭に全国の値段が1つも無い', r.k > 1000 && r.n === 0 && r.u === '', r);
    const e6 = r.ax && Object.entries(r.ax).filter(([c]) => !/^(3-2|j)$/.test(c)).map((x) => x[1]);
    ok(at + '棒の目盛りは、待機の6種類が同じ0〜10円・三次調整力②0〜80円・卸電力0〜50円', e6?.length === 6 && new Set(e6).size === 1 && /^0,2,4,6,8,10/.test(e6[0]) && /^0,20,40,60,80/.test(r.ax['3-2']) && /^0,10,20,30,40,50/.test(r.ax.j), r.ax);
    ok(at + '台本の誤り0', !p.logs.length, p.logs.join('/')); await p.close();
  });
  jobs.push(async () => {   // 推移の9枚: 線の点が元の数の高さ・はみ出した値は▲・帯は1つだけ残した時だけ・目盛りは管区で同じ
    const p = await open(url, 1366, 700);
    const r = await p.ev(`${LINE}await drawT();const bad=[];let k=0;
      const look=(w,cs)=>{const ax=new Set(),LD=V.codes.map((c)=>V.e[c].ld).sort().at(-1);qa('.fl-tc').forEach((e,i)=>{const a=AR[i],g=e.querySelector('svg');ax.add([...g.querySelectorAll('.ax')].map((z)=>z.textContent).join());
          const rg=[...g.querySelectorAll('rect.z')].map((z)=>({t:+z.getAttribute('y'),h:+z.getAttribute('height')})),lane=(c)=>{const o=[];if(cs.some((z)=>z!=='j'&&z!=='3-2'))o.push('e');if(cs.includes('3-2'))o.push('3-2');if(cs.includes('j'))o.push('j');return rg[o.indexOf(c==='j'||c==='3-2'?c:'e')];};
          const P=[...g.querySelectorAll('path.h')].map((z)=>z.getAttribute('d').match(/[ML][\\d.-]+ [\\d.-]+/g).map((u)=>+u.split(' ')[1]));let pi=0;
          for(const c of cs){const K=c==='j'?V.j:V.e[c],v=K.a[a][0],off=gapd(LD,K.ld)+28-v.length,vis=v.filter((x,j)=>x!=null&&off+j>=0&&off+j<35),L=lane(c);if(!vis.length)continue;const ys=P[pi++];if(!ys||ys.length!==vis.length){bad.push('点の数 '+w+c+a+(ys&&ys.length)+'/'+vis.length);continue;}
            vis.forEach((x,j)=>{k++;if(Math.abs(L.t+L.h*(1-Math.min(x,V.top[c][0])/V.top[c][0])-ys[j])>.11)bad.push('高さ '+w+c+a+j);});
            if(vis.some((x)=>x>V.top[c][0])&&!g.querySelector('.up'))bad.push('▲ '+w+c+a);}
          if(g.querySelectorAll('.bd').length&&cs.length>1)bad.push('帯 '+w+a);if(cs.length===1&&cs[0]!=='j'){const q0=V.e[cs[0]].a[a];if(!!(q0[1]||q0[2])!==!!g.querySelector('.bd'))bad.push('帯が無い '+w+a);}});
        if(ax.size!==1)bad.push('目盛り '+w);};
      look('全部 ',ALL);for(const c of ALL){only(c);look('1つ ',[c]);}only('1-0','2-1');look('2つ ',['1-0','2-1']);
      // 線の上に置くと、その日の全部の市場の値段が高い順
      q('.fl-ck [data-on="all"]').click();await nap(50);const g=qa('.fl-tc')[2].querySelector('svg'),b=y(g),w=g.viewBox.baseVal.width,x=b.left+(28+(w-36)*(20.5/35))/w*b.width;qa('.fl-tc')[2].dispatchEvent(new PointerEvent('pointermove',{bubbles:true,clientX:x,clientY:b.top+60}));
      const T=q('.fl-tip2').textContent.split('\\n'),N=T.slice(1).map((s)=>+s.match(/(\\d+\\.\\d\\d)/)[1]),day=add(V.codes.map((c)=>V.e[c].ld).sort().at(-1),-7),W=ALL.map((c)=>val(c,AR[2],day)).filter((z)=>z!=null).map((z)=>+f2(z)).sort((m,n)=>n-m);
      return {k,n:bad.length,bad:bad.slice(0,8),tip:T,N:N.join(),W:W.join(),cur:+g.querySelector('.cur').getAttribute('x1')>0}`);
    ok(at + '推移の線の点が、元の数の高さに在る・目盛りは9枚で同じ・越えた値は▲・幅の帯は1つだけ残した時だけ', r.k > 2000 && r.n === 0, r);
    ok(at + '線の上に置くと、その日の全部の市場の値段が、高い順に出る', r.N === r.W && r.W.split(',').length >= 6 && r.cur && !p.logs.length, r); await p.close();
  });
  jobs.push(async () => {   // チェック: 外すと3種類の図の全部から消える・住所・全部・0個・覚えない
    const p = await open(url, 1366, 700);
    const r = await p.ev(`${LINE}await drawT();const bad=[],u=()=>decodeURIComponent(location.search),st=()=>chk('all').getAttribute('aria-checked');
      for(const c of ALL){chk(c).click();const L=ALL.filter((x)=>x!==c).join();if(maps().join()!==L||bars().join()!==L||trs().join()!==L||st()!=='mixed'||u()!=='?code='+L||q('#fl-say').textContent.includes(V.n[c]+(D0.lang==='ja'?'は':':')))bad.push(c+' '+maps()+'|'+bars()+'|'+trs()+'|'+st()+u());chk(c).click();if(maps().join()!==ALL.join()||u()!==''||st()!=='true')bad.push('戻す '+c);}
      const o={bad};chk('all').click();await nap(50);o.none=[u(),st(),!q('.fl-zero').hidden&&y(q('.fl-zero')).height>40,['#maps','#bars','#trend','.fl-w'].map((s)=>q(s).getClientRects().length).join(),q('.fl-zero').innerText.trim()];q('.fl-zero button').click();o.back=[u(),maps().join()===ALL.join(),y(q('#bars')).height>200];
      chk('1-0').click();chk('all').click();o.some=[u(),st()];only('2-1','1-0');o.two=[u(),maps().join(),qa('.c2').length];only('j');o.j=[u(),maps().join(),qa('.fl-line').length];only('3-2');const L1=q('.fl-line').outerHTML;only('1-0','3-2');chk('1-0').click();o.same=L1===q('.fl-line').outerHTML;   // 押す順で結果は変わらない
      only('j');await nap(150);chk('j').click();await nap(250);o.last=q('.fl-zero').hidden;   // 1つだけ残した後、それも外す（箱が隠れた時の描き直しで、台本が落ちない＝p.logs が見る）
      o.ls=Object.keys(localStorage).join()+Object.values(sessionStorage).join();return o`);
    ok(at + 'チェックを外すと、地図・棒・推移の全部からその市場だけが消え、付ければ戻る（住所も替わり、全部の時は何も付かない）', r.bad && !r.bad.length, r);
    ok(at + '「全部」は、一部なら全部付き・全部なら全部外れる。0個の時は1文と「全部出す」だけ', r.none?.[0] === '?code=none' && r.none[1] === 'false' && r.none[2] && r.none[3] === '0,0,0,0' && r.none[4].length > 10 && r.back?.join() === ',true,true' && r.some?.join() === ',true', r);
    ok(at + '1つだけ残すと右に折れ線・住所は ?code=・押す順で結果は変わらない', r.two?.join('|') === '?code=1-0,2-1|1-0,2-1|0' && r.j?.join('|') === '?code=j|j|1' && r.same && r.last === false && !/1-0|code/.test(r.ls) && !p.logs.length, JSON.stringify(r) + p.logs.join('/'));
    await p.close();
    for (const [qs, want, area] of [['', 'ALL', 'all'], ['?code=1-0', '1-0', 'all'], ['?code=1-0,2-1', '1-0,2-1', 'all'], ['?code=j', 'j', 'all'], ['?mk=j', 'j', 'all'], ['?mk=j&code=1-0', 'j', 'all'], ['?code=none', '', 'all'], ['?code=zzz', 'ALL', 'all'], ['?area=all', 'ALL', 'all'], ['?area=tokyo&code=4-0', '4-0', 'tokyo'], ['?area=zzz', 'ALL', 'all']]) {
      const z = await open(url + qs, 1280, 720), s = await z.ev(`${LINE}const c=window.flTop.state().cur;return [c.on.join()===ALL.join()?'ALL':c.on.join(),c.area,qa('.sim-a.on').length,(q('.fl-road a')||{}).href,q('.fl-ez-area button').getAttribute('aria-pressed'),location.search]`);
      ok(at + `住所 ${qs || '（何も無し）'} で、決めた市場と管区が開く`, s[0] === want && s[1] === area && (area === 'all' ? s[2] === 0 && s[4] === 'true' : s[2] > 0 && /area=tokyo/.test(s[3]) && s[4] === 'false') && !z.logs.length, JSON.stringify(s) + z.logs.join('/')); await z.close();
    }
  });
  jobs.push(async () => {   // 管区: 地図・棒・推移のどれを押しても、全部の図で選ばれる。「9管区ぜんぶ」で戻る。画面は動かない
    const p = await open(url, 1366, 700);
    const r = await p.ev(`${LINE}await drawT();const on=()=>[new Set(qa('.sim-a.on').map((e)=>AR[+e.dataset.i])),new Set(qa('#bars .fl-ca.on').map((e)=>e.dataset.area)),new Set(qa('.fl-tc.on').map((e)=>e.dataset.area))].map((s)=>[...s].join()).join('|')+location.search,o=[];
      const hit=async(e)=>{e.scrollIntoView({block:'center'});await nap(60);const t=y(e).top;e.dispatchEvent(new MouseEvent('click',{bubbles:true}));await nap(200);return Math.abs(y(document.contains(e)?e:q('#maps')).top-(document.contains(e)?t:y(q('#maps')).top));};
      o.push(await hit(qa('.fl-mc')[3].querySelector('.sim-a[data-i="2"]')),on());o.push(await hit(qa('#bars .fl-ca[data-area="kansai"]')[4]),on());o.push(await hit(q('.fl-tc[data-area="kyushu"]')),on());o.push(await hit(q('.fl-tc[data-area="kyushu"]')),on());
      q('.fl-ez-area button').click();o.push(on());return {o,cnt:qa('.sim-a[tabindex="0"]').length,w:qa('.fl-y em').length,cur:getComputedStyle(q('.sim-a')).cursor+getComputedStyle(q('.fl-tc')).cursor+getComputedStyle(q('#bars .fl-ca')).cursor}`);
    const S = (a) => `${a}|${a}|${a}?area=${a}`;
    ok(at + '地図・棒・推移のどれを押しても、3種類の図の全部でその管区が選ばれ、画面は動かない。「9管区ぜんぶ」で戻る', r.o && r.o[1] === S('tokyo') && r.o[3] === S('kansai') && r.o[5] === S('kyushu') && r.o[7] === S('kyushu') && r.o[8] === '||' && [0, 2, 4, 6].every((i) => r.o[i] <= 1.5) && r.cnt === 9 && r.w > 0 && /^(pointer){3}$/.test(r.cur) && !p.logs.length, JSON.stringify(r) + p.logs.join('/')); await p.close();
  });
  jobs.push(async () => {   // 「あす」は読む日の次の日
    const p = await open(url, 1366, 700);
    const r = await p.ev(`${LINE}const o={},ld=V.e['1-0'].ld,T=()=>[q('#maps h3').textContent,q('#maps .fl-h small').textContent,q('.fl-mc small').textContent,q('.fl-mc .fl-l[data-i="2"] .v').textContent];window.flTop.day(add(ld,-1));o.set=[...T(),f2(V.e['1-0'].a.tokyo[0].at(-1))];window.flTop.day(ld);o.out=[...T(),V.e['1-0'].a.tokyo[1]?f2(V.e['1-0'].a.tokyo[1][0]):''];window.flTop.day(add(ld,9));o.old=T();return o`);
    const W = l === 'ja' ? ['あす', 'きょう'] : ['Tomorrow', 'Today'];
    ok(at + '「あす」は読む日の次の日: 決まった値段 → 見通し → 古い時は日付だけ', r.set?.[0].startsWith(W[0]) && r.set[3] === r.set[4] && (!r.out[4] || (r.out[0].startsWith(W[0]) && r.out[3] === r.out[4])) && !new RegExp(W.join('|'), 'i').test(r.old.join()) && /\d/.test(r.old[0]) && !p.logs.length, JSON.stringify(r) + p.logs.join('/')); await p.close();
  });
  for (const [qs, what] of [['?code=1-0', '1つ'], ['?code=1-0&area=tokyo', '1つと東京'], ['?code=3-2', '三次調整力②'], ['?code=j', '卸電力'], ['?code=1-0,2-1', '2つ'], ['?code=1-0,2-1,j', '3つ'], ['?area=hokkaido', '北海道'], ['?code=none', '0個']]) for (const [w, h] of [[1024, 768], [1280, 720], [390, 844]]) jobs.push(async () => {   // 字の重なりと切れ
    const p = await open(url + qs, w, h);
    const r = await p.ev(`${LINE}if(!q('.fl-ts')&&q('#trend').getClientRects().length){await drawT();await nap(120);}return {head:headc(),over:document.documentElement.scrollWidth-innerWidth,tiny:tiny('#fl-top'),clash:qa('#fl-top svg').filter((g)=>y(g).height>50).flatMap(clash).slice(0,6)}`);
    ok(at + `${what}を選んだ ${w}px: 字は12px以上・重ならない・切れない・横にはみ出さない`, r.over <= 0 && !r.tiny?.length && !r.clash?.length && !r.head?.length && !p.logs.length, JSON.stringify(r) + p.logs.join('/')); await p.close();
  });
  jobs.push(async () => {   // くわしく: 題だけの目次・押した段だけ・印で来た時
    const p = await open(url + '?area=tokyo&code=3-2#why', 1280, 720);
    const r = await p.ev(`${LINE}await nap(1300);const o={at:Math.round(y(q('#why')).top),open:qa('.fl-tp').map((x)=>+x.open).join('')};o.why=qa('.fl-wc').filter((e)=>!e.hidden).map((e)=>e.dataset.code).join();q('.fl-wc:not([hidden]) .fl-wr[data-area="kansai"]').click();await nap(500);o.sync=[qa('.sim-a.on')[0].dataset.i,location.search];
      const T=qa('.fl-tp>summary');T[1].click();await nap(300);o.one=qa('.fl-tp').map((x)=>+x.open).join('');o.pk=y(q('.sim-pk')).top>=40&&y(q('.sim-pk')).bottom<=innerHeight+1;o.nine=y(q('#ez-chart svg')).width>500;const pk1=(c)=>q('.fl-p1 [data-pick="'+c+'"]').click(),P=()=>[...qa('#ez-chart svg text')].map((t)=>t.textContent).filter((t)=>/^\\d+$/.test(t)).slice(0,3).join();pk1('1-0');const a=P();pk1('4-0');o.same=a===P();o.keep=location.search+maps().join();
      const sm=()=>qa('.fl-sm svg').length&&[...q('.fl-sm svg').querySelectorAll('text')].map((t)=>t.textContent).filter((t)=>/^\\d+$/.test(t)).join();T[0].click();await nap(300);const s1=sm();T[1].click();await nap(200);pk1('1-0');T[0].click();await nap(300);o.sm=[s1,sm()];
      o.over=[];for(const t of T){if(!t.parentNode.open)t.click();await nap(120);if(document.documentElement.scrollWidth>innerWidth)o.over.push(t.textContent.trim());}
      q('#more').open=false;location.hash='#schedule';await nap(1200);o.h=[q('#more').open,q('#schedule').closest('details').open,Math.round(y(q('#schedule')).top)];o.miss=['grid','why','schedule','national','outlook','fl-now','jepx'].filter((i)=>!document.getElementById(i));q('#more').open=false;location.hash='#grid';await nap(1000);o.grid=Math.round(y(q('#grid')).top);q('#more').open=false;await nap(80);pickA('chubu');only('2-1');await nap(80);q('#fl-now').closest('details').open=true;q('#more').open=true;await nap(400);o.late=[q('#ez-sel').textContent,q('.fl-p1 [aria-pressed="true"]').dataset.pick,qa('#ez-chart svg rect[fill="#EEF0F5"]').length];return o`);
    ok(at + '印（#why・#schedule・#grid）で来ると、その段まで開いて頭から見える。前からの印は全部生きている', r.at >= 40 && r.at < 200 && r.open === '1000000' && r.h?.[0] && r.h[1] && r.h[2] >= 40 && r.h[2] < 200 && !r.miss.length && r.grid >= 30 && r.grid < 220, r);
    ok(at + '「くわしく」を畳んだまま替えた市場と管区も、開いた時にそろう', r.late?.[1] === '2-1' && (l === 'ja' ? /中部.*二次調整力①/ : /Chubu.*Secondary/).test(r.late[0]) && r.late[2] === 1, r.late);
    ok(at + '題を押すと、その段だけが開く・左の選ぶ所は残る・横にはみ出さない', r.one === '0100000' && r.pk && r.nine && !r.over.length, r);
    ok(at + '「くわしく」の中でも、選んだ種類と管区がそろい、目盛りは動かない。中の市場のボタンは、左のチェックを替えない', r.why === '3-2' && r.sync?.[0] === '5' && /area=kansai/.test(r.sync[1]) && r.same && r.sm[0] === r.sm[1] && /code=3-2/.test(r.keep) && r.keep.endsWith('3-2') && !p.logs.length, JSON.stringify(r) + p.logs.join('/')); await p.close();
  });
  for (const [w, h] of [[390, 844], [375, 667]]) jobs.push(async () => {   // スマホ
    const p = await open(url, w, h);
    const r = await p.ev(`${LINE}const T=['.sim-rail','.sim-pk','#maps','.fl-w','.fl-road','#bars','#trend'].map((s)=>y(q(s)).top),C=qa('.fl-ck button'),ck=q('.fl-ck'),mp=q('.fl-mp'),M=qa('.fl-mc'),o={over:document.documentElement.scrollWidth-innerWidth,ord:T.every((t,i)=>!i||t>T[i-1]),row:new Set(C.map((b)=>Math.round(y(b).top))).size===1&&[ck,ck.parentNode,q('.sim-pk')].some((e)=>e.scrollWidth>e.clientWidth+20&&/auto|scroll/.test(getComputedStyle(e).overflowX)),mp:y(M[0]).top<innerHeight*.72,
        card:[y(M[0]).width/innerWidth,y(M[1]).left<innerWidth,getComputedStyle(mp).scrollSnapType,mp.scrollWidth>mp.clientWidth*5],one:new Set(qa('#bars .fl-cp').map((e)=>Math.round(y(e).left))).size===1,
        fix:!qa('body *').some((e)=>getComputedStyle(e).position==='fixed'&&e.getBoundingClientRect().height&&e.getBoundingClientRect().top>innerHeight/2&&!e.closest('header,.scix-header-nav,.scix-float-cta')),low:qa('#fl-top button,.sim-rail a').filter((x)=>x.getClientRects().length&&y(x).height<43.5).map((x)=>x.outerHTML.slice(0,80))};
      mp.scrollLeft=900;await nap(100);const sl=mp.scrollLeft;q('.fl-mc:nth-child(3) .sim-a[data-i="3"]').dispatchEvent(new MouseEvent('click',{bubbles:true}));await nap(100);o.stay=Math.abs(mp.scrollLeft-sl);await drawT();await nap(200);o.t1=new Set(qa('.fl-tc').map((e)=>Math.round(y(e).left))).size===1;o.small=tiny('#fl-top');o.clash=qa('#fl-top svg').filter((g)=>y(g).height>50).flatMap(clash).slice(0,6);o.over1=document.documentElement.scrollWidth-innerWidth;
      q('#more').open=true;o.tiny=[];qa('.fl-tp').forEach((t)=>t.removeAttribute('name'));qa('.fl-tp').forEach((t)=>{t.open=true;});dispatchEvent(new Event('resize'));await nap(900);
      qa('svg text').forEach((t)=>{if(!t.getBoundingClientRect().width||t.closest('header,footer'))return;const f=parseFloat(getComputedStyle(t).fontSize)*t.getScreenCTM().d;if(f<8.95)o.tiny.push(f.toFixed(1)+' '+t.textContent+' '+(t.ownerSVGElement.getAttribute('aria-label')||''));});o.tiny=o.tiny.slice(0,4);o.over2=document.documentElement.scrollWidth-innerWidth;return o`);
    await p.shot(`${nm}-${w}`);
    ok(at + `スマホ ${w}×${h}: チェックは横に送る1段 → 地図（横に送る札）→ なぜ → 棒1列 → 推移1列・貼り付く帯なし・押す所44px`, r.over <= 0 && r.over1 <= 0 && r.ord && r.row && r.mp && r.card?.[0] > .74 && r.card[0] < .9 && r.card[1] && /x/.test(r.card[2]) && r.card[3] && r.one && r.t1 && r.fix && !r.low.length && r.stay <= 2, r);
    ok(at + `スマホ ${w}×${h}: 3種類の図の字が12px以上・重ならない・切れない`, !r.small?.length && !r.clash?.length, [r.small, r.clash]);
    ok(at + `スマホ ${w}×${h}: 「くわしく」の図の字も9px以上・横にはみ出さない`, !r.tiny?.length && r.over2 <= 0 && !p.logs.length, JSON.stringify(r) + p.logs.join('/')); await p.close();
  });
  jobs.push(async () => {   // キーボードだけ
    const p = await open(url, 1280, 720);
    const tab = async (sel) => { for (let i = 0; i < 90; i++) { await p.key('Tab', 'Tab', 9); const h = await p.ev(`const a=document.activeElement;return a.matches('${sel}')?getComputedStyle(a).outlineStyle:''`); if (h) return h; } return ''; };
    const a = await tab('.fl-ck [data-on="2-1"]'); await p.key(' ', 'Space', 32);
    const r1 = await p.ev(`await nap(200);return [q('.fl-ck [data-on="2-1"]').getAttribute('aria-checked'),document.activeElement.dataset.on,qa('.fl-mc').length]`);
    const b = await tab('.sim-a[data-i="2"]'); await p.key('Enter', 'Enter', 13);
    const r2 = await p.ev(`await nap(400);return [q('.sim-a.on')?.dataset.i,document.activeElement.dataset.i,location.search]`);
    ok(at + 'キーボードだけでチェックを外せ、地図の管区を選べ、いまいる所が見える', a === 'solid' && r1[0] === 'false' && r1[1] === '2-1' && r1[2] === 7 && b === 'solid' && r2[0] === '2' && r2[1] === '2' && /area=tokyo/.test(r2[2]), JSON.stringify([a, r1, b, r2])); await p.close();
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
