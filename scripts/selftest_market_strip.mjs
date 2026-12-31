// 読み物の頁の終わりの、写真つきの案件の帯（/market-strip.js・header.js の 7g）を、本物の Chrome（ヘッドレス）で確かめる試験（2026-11-25）。
// 外へは出ない（手元で配信して読むだけ・マーケットへの要求は Chrome の中で差し止めて作り物のカードで答える）。
//   node scripts/selftest_market_strip.mjs
//   CHROME_BIN=/path/to/chrome node …                 # Chrome の場所を指す（無ければ試験は飛ばす）
//   CARDS_JSON=<file> SHOTS=<dir> node …              # 手元で見た目を写すとき: 口の答えをその JSON で返し、頁の写しを <dir> に置く（倉には置かない）
//   SHARDS=1 node …                                    # 組に分けず1つずつ（既定は4つの組を同時・見る中身と数は同じ）
//   NEEDS_JSON=<file> …                                # 同じく、買主のリクエストの口の答え
//   CARDS_EN_JSON=<file> …                             # 同じく、カードの口の英語（?lang=en）の答え
// 見ること:
//  ・出す頁（市場ノートの入口・月号・市場データ・ナレッジ）に、帯が1つ・カード4枚・「一覧を見る」が出る
//  ・出さない頁（コラム・毎朝の頁・中国語・トップ・お問い合わせ）には出ない（部品も読まない）
//  ・2026-12-17: カードは材料のそろった案件（口の ready が 1）だけ・帯は中身を読み終えた後ろの1つだけ（途中に差さない）
//  ・半分の分け方: header.js の stripWanted が、式 sum(ord(ch) for ch in slug) % 2 == 0 と全部のコラムで合う
//  ・写真のある物を先に・限定の物は使わない・口が読めない／0枚のときは何も出さない（枠も見出しも）
//  ・帯のリンクを押すと ?src=<頁の印> が付き、GA4 の market_click は placement=strip（マーケットが読める印の形）
//  ・価格の字が出ない・携帯の幅で頁が横に広がらない・トップのカード（#top-cards）は今のまま
//  ・2026-11-25（2）: 会社案内（「3つの入口」のすぐ後）・買い手向けの頁・読み物の残り・柱の頁に案件の帯、売りたい方の頁（「売り方は2つ」のすぐ後）に買主のリクエストの帯
//    （札3枚・決まった選択肢の行だけ＝口に価格や自由に書いた文の行があっても出さない・番号の形が違う物と行の足りない物は使わない・押すと /needs へ）。
//    /fund・/partners・報道の頁・方針の頁・中国語の頁には出さない
//  ・2026-11-25（3）: 英語の頁（ナレッジ・市場ノート・英語のコラム全部・会社案内・Q&A・FAQ・用語集・柱の頁・海外の買い手向けの読み物・送信後）に英語の案件の帯
//    （見出しとリンクは英語・カードの口は ?lang=en・行き先は /deal?id=…&lang=en と /en・印は末尾 -en・帯の中に日本語の字が出ない・英語の名前が返らない物は使わない）。
//    英語のトップ・報道と方針と広告の着地・英語の土地の記事・中国語の頁には出さない。/en/market-data は日本語と同じく集計の段の後ろ。
//    送信後の頁 /thanks は案件の帯、?type=land と /fund の送信後と ?intent=seller（2026-12-24・資料を頼んだ売る方には市場の行き先を見せない）には出さない。
//  ・2026-12-02: コラム（日・英・中）には帯を出さない（日本語のコラムの半分で比べて差が無かった）。代わりにコラムの HTML に焼いた
//    売り案件への1行の入口（scripts/add_column_market_entry.py）を、6. で確かめる: 本文の終わりに1つだけ（2026-12-17 から題のすぐ下には置かない）・行き先は表のとおり・
//    押すと ?src=<頁の印>&pos=end のまま（7a が替えない）・GA4 の market_click は placement=col-end・src_mark は頁の印・携帯の幅で横に広がらない
//  ・2026-12-14: カードの運転・運転開始の箱（3つめ）は、口の codEst（マーケットのカードと同じ元）の種類どおりに出す（7.）。帯（/market-strip.js）とトップ（/site-cards.js・日英中）の両方:
//    運転中と出すのは market・running だけ（完工して連系を待つ received は「完工・受電済み」）・日付は年と月・「以降」「年内」「見込み」は添えの字・
//    入金から約◯か月（lead・apply）と知らない種類は codEst からは出さない（口が運転開始の日付 op.cod を返していれば、前からの日付の箱）・codEst の無い前の形の答えは前の字のまま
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
const SHOTS = process.env.SHOTS || '';
const REAL = process.env.CARDS_JSON ? fs.readFileSync(process.env.CARDS_JSON, 'utf8') : '';
const REAL_NEEDS = process.env.NEEDS_JSON ? fs.readFileSync(process.env.NEEDS_JSON, 'utf8') : '';
const REAL_EN = process.env.CARDS_EN_JSON ? fs.readFileSync(process.env.CARDS_EN_JSON, 'utf8') : '';

// ---- 作り物のカード（実在の案件ではない・番号も名前も試験用） ----
const fake = (i, o = {}) => ({ id: 'TS-' + (i + 1), ready: 1, name: '試験の案件' + (i + 1), pref: '試験県', muni: '試験市', voltage: i % 3 ? '高圧' : '特別高圧', saleType: '完成渡し', mw: 2, capacityMwh: 8, img: 'cover', recommend: i === 0, viewersTotal: 5, gs: { level: 0, steps: [{ key: 'study' }, { key: 'apply' }] }, ...o });
const CARDS = {
  normal: { cards: [fake(0, { img: '' }), fake(1, { img: '' }), fake(2, { locked: true }), fake(8, { ready: 0 }), fake(9, { ready: undefined }), fake(3), fake(4), fake(5, { img: 'sat' }), fake(6), fake(7)] },
  empty: { cards: [] }
};
// ---- 作り物の英語のカード（?lang=en の答えの形: 名前と placeEn は英語・電圧と渡し方は日本語の決まった値）。英語で返らない物も混ぜておく ----
const fakeEn = (i, o = {}) => ({ id: 'TE-' + (i + 1), ready: 1, name: 'Test project ' + (i + 1), pref: '試験県', muni: '試験市', placeEn: 'Test City, Test Prefecture', voltage: i % 3 ? '高圧' : '特別高圧', saleType: '完成渡し', mw: 2, capacityMwh: 8, img: 'cover', recommend: i === 0, viewersTotal: 5, gs: { level: 0, now: '接続検討の回答', steps: [{ key: 'study' }, { key: 'apply' }] }, ...o });
const CARDS_EN = {
  normal: { cards: [fakeEn(0, { name: '試験の案件（英語の名前なし）' }), fakeEn(1, { locked: true }), fakeEn(2, { placeEn: '' }), fakeEn(3, { saleType: '試験の渡し方', gs: { level: 0, now: '試験の段', steps: [{ key: 'unknown' }] } }), fakeEn(4, { op: { running: true, ym: '2026-09' } }), fakeEn(5, { placeEn: '試験県 試験市' }), fakeEn(6)] },
  empty: { cards: [] }
};
// ---- 作り物の買主のリクエスト（実在のリクエストではない）。出してはいけない行（価格・自由に書いた文）も混ぜておく ----
const fakeNeed = (i, o = {}) => ({ id: 'TW-' + (i + 1), profile: { capital: '試験の資本', listed: '試験の区分', industry: '試験の業種', sales: '試験の売上' }, has_price: true, posted: '2026-01-01', rows: [
  { k: 'price', label: '売却価格', value: '9億円（税抜）', must: 'must' }, { k: 'memo', label: '補足', value: '自由に書いた文', must: 'note' },
  { k: 'grid_stage', label: '電力の手続き', value: '試験の段' + (i + 1), must: 'must' }, { k: 'cod', label: '運転開始', value: '2099年3月まで', must: 'must' },
  { k: 'sale_type', label: '買い方', value: '権利渡し', must: 'soft' }, { k: 'voltage', label: '電圧', value: '高圧', must: 'must' }, { k: 'grid_area', label: 'エリア', value: '試験のエリア', must: 'must' }], ...o });
const NEEDS = {
  normal: { needs: [fakeNeed(0), fakeNeed(1, { id: 'bad id' }), fakeNeed(2, { rows: [{ k: 'voltage', label: '電圧', value: '高圧', must: 'must' }, { k: 'price', label: '売却価格', value: '9億円（税抜）', must: 'must' }] }), fakeNeed(3, { profile: null }), fakeNeed(4), fakeNeed(5)] },
  empty: { needs: [] }
};

// ---- 手元の配信（cleanUrls つき） ----
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.json': 'application/json', '.ico': 'image/x-icon', '.jpg': 'image/jpeg', '.webp': 'image/webp' };
const server = http.createServer((req, res) => {
  const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  for (const c of [p, p + '.html', path.join(p, 'index.html')]) {
    const f = path.join(ROOT, c);
    if (f.startsWith(ROOT) && fs.existsSync(f) && fs.statSync(f).isFile()) { res.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-store' }); return fs.createReadStream(f).pipe(res); }
  }
  res.writeHead(404); res.end('not found');
});
// ---- 同じ確かめを SHARDS 個の組に分けて同時に流す（2026-12-19・1つずつ開くと約10分かかる）。頁ごとの確かめは互いに関係が無い＝分けても中身と数は同じ。
//   SHARDS=1 node … で今までどおり1つずつ。SHARD=<番号>/<組の数> は子が使う。
const [SHARD_I, SHARD_N] = (process.env.SHARD || '0/1').split('/').map(Number);
const SHARDS = process.env.SHARD ? 1 : Math.max(1, Number(process.env.SHARDS || 4));
if (SHARDS > 1) {
  const runs = await Promise.all(Array.from({ length: SHARDS }, (_, i) => new Promise((res) => {
    let out = ''; const c = spawn(process.execPath, [import.meta.filename], { env: { ...process.env, SHARD: `${i}/${SHARDS}` } }); closeWithMe(c, '', 'SIGTERM');
    c.stdout.on('data', (d) => { out += d; }); c.stderr.on('data', (d) => { out += d; }); c.on('close', (code) => res({ code, out }));
  })));
  let pass = 0, all = 0, bad = 0;
  for (const [i, { code, out }] of runs.entries()) {
    const m = out.match(/(\d+)\/(\d+) 通過\s*$/);
    if (m) { pass += Number(m[1]); all += Number(m[2]); }
    if (code !== 0 || !m) { bad++; console.log(`--- 組 ${i + 1}/${SHARDS}: rc ${code}${m ? '' : '（数が出ないまま止まった）'}`); console.log(out.trimEnd()); }
  }
  console.log(`${pass}/${all} 通過${bad ? `（落ちた組 ${bad}）` : ''}`);
  process.exit(bad ? 1 : 0);
}
let turn = 0; const mine = () => (turn++ % SHARD_N) === SHARD_I;   // 頁1つ（か、分けられない組1つ）ごとに呼ぶ

await new Promise((r) => server.listen(0, '127.0.0.1', r));
const BASE = `http://127.0.0.1:${server.address().port}`;

// ---- Chrome を DevTools の口で動かす ----
const port = 9800 + Math.floor(Math.random() * 500);
const udir = fs.mkdtempSync(path.join(os.tmpdir(), 'scix-strip-test-'));
const chrome = spawn(chromeBin, ['--headless=new', '--disable-features=MacAppCodeSignClone', `--remote-debugging-port=${port}`, `--user-data-dir=${udir}`, '--no-first-run', '--use-mock-keychain', '--password-store=basic', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
closeWithMe(chrome, udir);
let wsUrl = '';
for (let i = 0; i < 80 && !wsUrl; i++) { await sleep(250); try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { /* まだ */ } }
if (!wsUrl) { chrome.kill(); server.close(); console.error('Chrome の口が開かない'); process.exit(1); }
const ws = new WebSocket(wsUrl); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let seq = 0; const waiting = new Map(); const onEvent = new Map();
ws.onmessage = (ev) => { const m = JSON.parse(ev.data); if (m.id && waiting.has(m.id)) { const { res, rej } = waiting.get(m.id); waiting.delete(m.id); m.error ? rej(new Error(m.error.message)) : res(m.result); } else if (m.method && m.sessionId && onEvent.has(m.sessionId)) onEvent.get(m.sessionId)(m); };
const send = (method, params = {}, sessionId) => new Promise((res, rej) => { const id = ++seq; waiting.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, sessionId })); setTimeout(() => { if (waiting.has(id)) { waiting.delete(id); rej(new Error('timeout ' + method)); } }, 120000); });

// cards＝'normal'・'empty'・'fail'（口が落ちている）。写真（/api/open/photo）は、作り物のときは落とす（電圧ごとの絵に替わる）・CARDS_JSON のときは本物を通す
async function page({ w = 1440, h = 900, mobile = false, cards = 'normal' } = {}) {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const S = (m, p) => send(m, p, sessionId);
  const seen = [], asked = [];
  onEvent.set(sessionId, (m) => {
    if (m.method !== 'Fetch.requestPaused') return;
    const u = new URL(m.params.request.url), id = m.params.requestId;
    seen.push(u.pathname);
    if (u.pathname === '/api/open/cards' && cards !== 'fail') {
      const hd = [{ name: 'Access-Control-Allow-Origin', value: '*' }, { name: 'Content-Type', value: 'application/json' }];
      const en = u.searchParams.get('lang') === 'en'; if (u.searchParams.get('limit')) asked.push(u.searchParams.get('lang') || '');   // 帯（/market-strip.js）の読み方だけ数える（稼ぎの管区の帯 /earn-road.js は ?limit を付けずに全件を読む）
      const body = en ? (REAL_EN && cards === 'normal' ? REAL_EN : JSON.stringify(CARDS_EN[cards])) : (REAL && cards === 'normal' ? REAL : JSON.stringify(CARDS[cards]));
      return S('Fetch.fulfillRequest', { requestId: id, responseCode: 200, responseHeaders: hd, body: Buffer.from(body).toString('base64') }).catch(() => {});
    }
    if (u.pathname === '/api/open/needs' && cards !== 'fail') {
      const hd = [{ name: 'Access-Control-Allow-Origin', value: '*' }, { name: 'Content-Type', value: 'application/json' }];
      const body = REAL_NEEDS && cards === 'normal' ? REAL_NEEDS : JSON.stringify(NEEDS[cards]);
      return S('Fetch.fulfillRequest', { requestId: id, responseCode: 200, responseHeaders: hd, body: Buffer.from(body).toString('base64') }).catch(() => {});
    }
    if (REAL && u.pathname === '/api/open/photo') return S('Fetch.continueRequest', { requestId: id }).catch(() => {});
    return S('Fetch.failRequest', { requestId: id, errorReason: 'BlockedByClient' }).catch(() => {});
  });
  await S('Fetch.enable', { patterns: [{ urlPattern: 'https://dealroom.scix.co.jp/*', requestStage: 'Request' }, { urlPattern: '*googletagmanager*', requestStage: 'Request' }, { urlPattern: '*licdn*', requestStage: 'Request' }] });
  await S('Page.enable'); await S('Runtime.enable');
  await S('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile });
  return {
    S, seen, asked,
    async go(url) {
      await S('Page.navigate', { url });
      for (let i = 0; i < 40; i++) { await sleep(250); try { if (await this.eval(`document.readyState === 'complete' && !!document.querySelector('header.scix-header')`)) break; } catch { /* まだ */ } }
      await sleep(400);
      // 帯は画面に近づいたら読む＝下まで送ってから待つ
      await this.eval(`(() => { const f = document.querySelector('footer'); window.scrollTo(0, f ? f.getBoundingClientRect().top + scrollY - innerHeight : document.body.scrollHeight); })()`);
      // 頁はなめらかに送る（scroll-behavior: smooth）。長い頁（月号）は着くまでに 1.2 秒を超えるので、送りが止まるのを待ってから数える（2026-12-01）
      for (let i = 0, last = -1, same = 0; i < 40 && same < 2; i++) { await sleep(200); const y = await this.eval('Math.round(scrollY)'); same = y === last ? same + 1 : 0; last = y; }
      await sleep(1200);
    },
    async eval(expr) { const r = await S('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ' ' + (r.exceptionDetails.exception?.description || '')); return r.result.value; },
    async shot(name) {
      if (!SHOTS) return;
      // 帯があれば、帯の前後 300px を含めて写す（無ければ下の帯の上 900px）
      const c = await this.eval(`(() => { const s = document.querySelector('.mks-wrap') || document.querySelector('footer'); s.scrollIntoView({ block: 'center' }); const r = s.getBoundingClientRect(); const top = Math.max(0, r.top + scrollY - (s.matches('footer') ? 900 : 300)); return { x: 0, y: top, width: innerWidth, height: (s.matches('footer') ? 900 + 200 : r.height + 600), scale: 1 }; })()`); await sleep(1500);
      const r = await S('Page.captureScreenshot', { format: 'png', clip: c, captureBeyondViewport: true }); fs.mkdirSync(SHOTS, { recursive: true }); fs.writeFileSync(path.join(SHOTS, name + '.png'), Buffer.from(r.data, 'base64'));
    },
    async close() { onEvent.delete(sessionId); try { await send('Target.closeTarget', { targetId }); } catch { /* 閉じ済み */ } }
  };
}

let pass = 0; const fails = [];
const ok = (name, cond, extra = '') => { if (cond) pass++; else { fails.push(name + ' ' + extra); console.log('FAIL', name, extra); } };
const STATE = `(() => {
  const s = document.querySelectorAll('.mks:not(.mks-m)'), b = s[0];   // 底の帯（早い位置の2つ目の帯 .mks-m＝strip-mid は mid で数える・2026-12-01）
  const o = { n: s.length, mid: document.querySelectorAll('.mks.mks-m[data-placement="strip-mid"]').length, cards: b ? b.querySelectorAll('article.sc').length : 0, ids: b ? [...b.querySelectorAll('article.sc')].map((a) => a.getAttribute('data-id')) : [],
    head: b ? (b.querySelector('.mks-h') || {}).textContent : '', more: b ? !!b.querySelector('.mks-more a[href="https://dealroom.scix.co.jp/"]') : false,
    loaded: !!document.querySelector('script[src="/market-strip.js"]'), slot: document.querySelectorAll('.mks-slot').length,
    price: b ? /[0-9]\\s*(億|万)?円|税抜|税込|指値/.test(b.textContent) : false, placement: b ? b.getAttribute('data-placement') : '',
    scrollW: document.documentElement.scrollWidth, W: innerWidth, top: !!document.querySelector('#top-cards'),
    kind: b ? (b.classList.contains('mkn') ? 'needs' : 'deals') : '', ncards: b ? b.querySelectorAll('article.mkn-c').length : 0, nids: b ? [...b.querySelectorAll('article.mkn-c')].map((a) => a.getAttribute('data-id')) : [],
    moreNeeds: b ? !!b.querySelector('.mks-more a[href="https://dealroom.scix.co.jp/needs"]') : false, text: b ? b.textContent : '',
    moreEn: b ? !!b.querySelector('.mks-more a[href="https://dealroom.scix.co.jp/en"]') : false, moreText: b && b.querySelector('.mks-more a') ? b.querySelector('.mks-more a').textContent : '',
    ja: b ? /[\u3040-\u30ff\u3400-\u9fff]/.test(b.textContent + [...b.querySelectorAll('[alt],[title],[aria-label]')].map((x) => (x.getAttribute('alt') || '') + (x.getAttribute('title') || '') + (x.getAttribute('aria-label') || '')).join('') + (b.getAttribute('aria-label') || '')) : false,
    hrefs: b ? [...b.querySelectorAll('article.sc a')].map((a) => a.getAttribute('href')) : [], end: b && b.closest('.mks-wrap') ? b.closest('.mks-wrap').classList.contains('mks-end') : false,
    prev: b && b.closest('.mks-wrap') && b.closest('.mks-wrap').previousElementSibling ? b.closest('.mks-wrap').previousElementSibling.id || '' : '',
    next: b && b.closest('.mks-wrap') && b.closest('.mks-wrap').nextElementSibling ? b.closest('.mks-wrap').nextElementSibling.id || b.closest('.mks-wrap').nextElementSibling.className || b.closest('.mks-wrap').nextElementSibling.tagName : '' };
  if (b) { const h1 = document.querySelector('h1'); o.afterH1 = !h1 || !!(h1.compareDocumentPosition(b) & 4); const ft = document.querySelector('footer'); o.beforeFooter = !ft || !!(b.compareDocumentPosition(ft) & 4); }
  return o;
})()`;

// ---- 1. 出す頁・出さない頁 ----
const colSlugs = fs.readdirSync(ROOT).filter((f) => /^column-[a-z0-9-]+\.html$/.test(f)).map((f) => f.slice('column-'.length, -5)).sort();
const LAND = new Set(['land-buyback', 'land-lease', 'land-value', 'land-zoning']);
// 2026-12-02 まで半分のコラムに出していた分け方（文字コードの和が偶数）。今はどちらの側にも出さない（2. で全部を見る）
const evenSum = (slug) => [...slug].reduce((a, ch) => a + ch.charCodeAt(0), 0) % 2 === 0;
const wasOn = colSlugs.filter((x) => !LAND.has(x) && evenSum(x)), wasOff = colSlugs.filter((x) => !LAND.has(x) && !evenSum(x));
const guides = fs.readdirSync(ROOT).filter((f) => /^guide-[a-z0-9-]+\.html$/.test(f)).map((f) => '/' + f.slice(0, -5)).sort();
const MORE = ['/company', '/transfer', '/investors', '/qa', '/glossary', '/market-data', ...guides];   // 2026-11-25（2）（2b）で足した、案件の帯の頁
const YES = ['/research', '/research/data', '/knowledge', ...fs.readdirSync(path.join(ROOT, 'research')).filter((d) => /^\d{4}-\d{2}$/.test(d)).slice(-1).map((d) => '/research/' + d), ...MORE];
const zhCol = fs.readdirSync(ROOT).filter((f) => /^zh-column-[a-z0-9-]+\.html$/.test(f)).map((f) => '/' + f.slice(0, -5)).sort();
const NO = ['/', '/en', '/zh', '/contact', '/sell-form', '/column-' + wasOff[0], '/column-' + wasOn[0], '/column-' + wasOn[wasOn.length - 1], '/column-land-value', '/column-land-buyback',
  '/fund', '/partners', '/press', '/newsroom', '/privacy', '/thanks?type=land',
  '/en/contact', '/en/press', '/en/newsroom', '/en/privacy', '/en/column-land-value', '/en/column-' + wasOn[0], '/en/column-' + wasOff[0],
  '/zh-company', '/zh-knowledge', '/zh-qa', '/zh-thanks', '/zh-contact', '/zh-market-data', zhCol[0], zhCol[zhCol.length - 1]]
  .filter((u) => u && (u.length < 4 || fs.existsSync(path.join(ROOT, u.slice(1).split('?')[0] + '.html')) || fs.existsSync(path.join(ROOT, u.slice(1).split('?')[0], 'index.html'))));
for (const url of YES) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url);
  for (let i = 0; i < 50 && !(await p.eval(`!!document.querySelector('.mks:not(.mks-m) article.sc')`)); i++) await sleep(200);   // Mac が混んでいると 1.2 秒では描き終わらない。出るはずの頁だけ、長くて10秒待つ（2026-12-27）
  const s = await p.eval(STATE); const at = `[${url}] `;
  ok(at + '帯が1つ・カード4枚・見出し・一覧へのリンク', s.n === 1 && s.cards === 4 && s.head === 'いま売りに出ている蓄電所' && s.more, JSON.stringify(s));
  ok(at + '本文の後・下の帯の前', s.afterH1 && s.beforeFooter, JSON.stringify(s));
  ok(at + '価格の字が無い・入れ物は data-placement=strip', !s.price && s.placement === 'strip', JSON.stringify(s));
  ok(at + '材料のそろった案件（ready）だけ・限定は使わない', REAL || JSON.stringify(s.ids) === JSON.stringify(['TS-4', 'TS-5', 'TS-6', 'TS-7']), JSON.stringify(s.ids));
  ok(at + '案件の帯（買主のリクエストの帯ではない）', s.kind === 'deals' && s.ncards === 0, JSON.stringify(s));
  if (url === '/research') ok(at + '帯が出たら、文字の案内の箱は隠す', await p.eval(`getComputedStyle(document.querySelector('[data-mk-end]')).display === 'none'`));
  if (url === '/company') ok(at + '「3つの入口」の段のすぐ後・代表メッセージの段の前', s.prev === 'entrances' && s.next === 'message', `${s.prev} / ${s.next}`);
  if (url === '/market-data') {
    const pos = await p.eval(`(() => { const w = document.querySelector('.mks-wrap'), b = w.nextElementSibling, md = [...document.querySelectorAll('section.md')].filter((x) => x !== w); return { next: !!b && b.matches('section.cta'), after: md.length > 2 && md.every((x) => !!(x.compareDocumentPosition(w) & 4)) }; })()`);
    ok(at + '集計の段を全部読み終えた後ろ・下の案内の段の前（2026-12-17）', pos.next && pos.after, JSON.stringify(pos));
  }
  if (url === '/transfer' || url === '/investors' || url === '/glossary') ok(at + '下の案内の段の前', /(^|\s)cta(\s|$)/.test(s.next) || s.next === 'contact', `${s.prev} / ${s.next}`);
  await p.shot('pc' + url.replace(/\//g, '_'));
  await p.close();
}
// ---- 1b. 売りたい方の頁: 買主のリクエストの帯 ----
if (mine()) {
  const p = await page(); await p.go(BASE + '/sourcing'); const s = await p.eval(STATE); const at = '[/sourcing] ';
  ok(at + '買主のリクエストの帯が1つ・札3枚・見出し・一覧へのリンク', s.n === 1 && s.kind === 'needs' && s.ncards === 3 && s.cards === 0 && s.head === 'いま買主が探している蓄電所' && s.moreNeeds, JSON.stringify(s));
  ok(at + '頁の中身を全部読み終えた後ろ（よくある質問の後・下の帯の前）', /scix-footer/.test(s.next) && await p.eval(`(() => { const w = document.querySelector('.mks-wrap'); return ['form', 'flow', 'faq'].every((x) => !!(document.getElementById(x).compareDocumentPosition(w) & 4)); })()`), `${s.prev} / ${s.next}`);
  ok(at + '番号の形が違う物・行の足りない物は使わない（口の並びの頭から）', REAL_NEEDS || JSON.stringify(s.nids) === JSON.stringify(['TW-1', 'TW-4', 'TW-5']), JSON.stringify(s.nids));
  ok(at + '決まった選択肢の行だけ（価格・自由に書いた文・属性の売上は出さない）', !s.price && !/売却価格|自由に書いた文|試験の売上|補足/.test(s.text) && s.placement === 'strip', s.text.slice(0, 300));
  if (!REAL_NEEDS) {
    const c = await p.eval(`(() => { const a = document.querySelector('.mkn article.mkn-c'); return { who: a.querySelector('.mkn-who b').textContent, labels: [...a.querySelectorAll('dt')].map((x) => x.textContent), soft: a.querySelectorAll('.mkn-soft').length, href: a.querySelector('a.mkn-go').getAttribute('href'), who4: document.querySelectorAll('.mkn article.mkn-c')[1].querySelector('.mkn-who b').textContent }; })()`);
    ok(at + '札の中身: 属性・行の順・「相談できる」・行き先', c.who === '試験の資本・試験の区分・試験の業種' && JSON.stringify(c.labels) === JSON.stringify(['エリア', '電圧', '買い方', '運転開始', '電力の手続き']) && c.soft === 1 && c.href === 'https://dealroom.scix.co.jp/needs?need=TW-1' && c.who4 === '会社の概要は確認中', JSON.stringify(c));
  }
  await p.shot('pc_sourcing');
  await p.close();
}
for (const url of NO) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url); const s = await p.eval(STATE);
  ok(`[${url}] 帯を出さない・部品も読まない`, s.n === 0 && !s.loaded && s.slot === 0, JSON.stringify(s));
  if (url === '/column-land-value' || url === '/column-' + wasOn[0]) await p.shot('pc' + url.replace(/\//g, '_'));
  await p.close();
}

// ---- 1c. 英語の頁: 英語の案件の帯 ----
const enCols = fs.readdirSync(path.join(ROOT, 'en')).filter((f) => /^column-[a-z0-9-]+\.html$/.test(f)).map((f) => f.slice('column-'.length, -5)).sort();
const enColOn = enCols.filter((x) => !LAND.has(x));
const enGuides = fs.readdirSync(path.join(ROOT, 'en')).filter((f) => /^guide-[a-z0-9-]+\.html$/.test(f)).map((f) => '/en/' + f.slice(0, -5)).sort();
const YES_EN = ['/en/knowledge', '/en/research', '/en/research/data', ...fs.readdirSync(path.join(ROOT, 'en', 'research')).filter((d) => /^\d{4}-\d{2}$/.test(d)).slice(-1).map((d) => '/en/research/' + d),
  '/en/company', '/en/qa', '/en/glossary', '/en/market-data', ...enGuides, '/en/market-entry-guide', '/en/thanks'];
for (const url of YES_EN) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url); const s = await p.eval(STATE); const at = `[${url}] `;
  ok(at + '英語の帯が1つ・カード4枚・英語の見出し・英語の一覧へのリンク', s.n === 1 && s.kind === 'deals' && s.cards === 4 && s.head === 'Battery storage projects on sale now' && s.moreEn && s.moreText === 'See all projects →', JSON.stringify(s));
  ok(at + 'カードの口は ?lang=en だけを読む', JSON.stringify(p.asked) === JSON.stringify(['en']), JSON.stringify(p.asked));
  ok(at + '帯の中に日本語の字が無い（見出し・カード・絵の説明）', REAL_EN ? true : !s.ja, s.text.slice(0, 300));
  ok(at + '価格の字が無い・入れ物は data-placement=strip', !s.price && !/JPY|¥|price/i.test(s.text) && s.placement === 'strip', s.text.slice(0, 300));
  ok(at + '英語の名前が返らない物・限定の物は使わない（口の並びの頭から）', REAL_EN || JSON.stringify(s.ids) === JSON.stringify(['TE-3', 'TE-4', 'TE-5', 'TE-6']), JSON.stringify(s.ids));
  ok(at + 'カードの行き先は /deal?id=…&lang=en', s.hrefs.length === 4 && s.hrefs.every((h) => /^https:\/\/dealroom\.scix\.co\.jp\/deal\?id=[A-Za-z]+-\d+&lang=en$/.test(h)), JSON.stringify(s.hrefs));
  ok(at + '本文の後・下の帯の前', s.afterH1 && s.beforeFooter, JSON.stringify(s));
  if (url === '/en/company') ok(at + '3つの入口の段のすぐ後・代表メッセージの段の前', s.prev === 'entrances' && s.next === 'message', `${s.prev} / ${s.next}`);
  if (url === '/en/market-data') {
    const pos = await p.eval(`(() => { const w = document.querySelector('.mks-wrap'), b = w.nextElementSibling, md = [...document.querySelectorAll('section.md')].filter((x) => x !== w); return { next: !!b && b.matches('section.cta'), after: md.length > 2 && md.every((x) => !!(x.compareDocumentPosition(w) & 4)) }; })()`);
    ok(at + '集計の段を全部読み終えた後ろ・下の案内の段の前（2026-12-17）', pos.next && pos.after, JSON.stringify(pos));
  }
  if (url === '/en/knowledge') ok(at + '終わりの問い合わせの箱の前・頁の幅に収まる段として差す', await p.eval(`(() => { const w = document.querySelector('.mks-wrap'), b = document.querySelector('.mks'); const r = b.getBoundingClientRect(); return w.matches('section.mks-sec') && !!w.nextElementSibling && w.nextElementSibling.matches('div.cta') && r.left >= 16 && r.right <= innerWidth - 16 && r.width <= 1100; })()`), `${s.prev} / ${s.next}`);
  if (url === '/en/thanks') ok(at + '下の帯のすぐ前', /scix-footer/.test(s.next) && s.end, `${s.prev} / ${s.next} / ${s.end}`);
  if (!REAL_EN && url === '/en/knowledge') {
    const c = await p.eval(`(() => { const a = [...document.querySelectorAll('.mks article.sc')]; return a.map((x) => ({ id: x.getAttribute('data-id'), name: x.querySelector('.sc-name').textContent, loc: x.querySelector('.sc-loc').textContent, tags: [...x.querySelectorAll('.sc-tags span')].map((t) => t.textContent), now: (x.querySelector('.sc-gs .now') || {}).textContent || '', cm: (x.querySelector('.sc-cm') || {}).textContent || '', seen: (x.querySelector('.seen') || {}).textContent || '' })); })()`);
    ok(at + '札の中身: 英語の名前と場所・英語で返らない欄は出さない', c[0].name === 'Test project 3' && c[0].loc === '—' && c[1].loc === 'Test City, Test Prefecture' && JSON.stringify(c[1].tags) === JSON.stringify(['Extra-high voltage']) && c[1].now === '' && c[2].cm === 'Completed Sep 2026' && c[3].loc === '—' && JSON.stringify(c[0].tags) === JSON.stringify(['High voltage', 'Sold on completion']) && c[0].now === 'Now: Connection study answered' && c[0].seen === '5 viewers so far', JSON.stringify(c));
  }
  await p.shot('pc' + url.replace(/\//g, '_'));
  await p.close();
}
if (mine()) {
  const p = await page(); await p.go(BASE + '/en/knowledge');
  const got = await p.eval(`(${JSON.stringify(enCols)}).filter((x) => window.SCIX_STRIP_KIND_EN('/column-' + x) === 'deals')`);
  ok('英語のコラムには出さない（2026-12-02）', got.length === 0 && enColOn.length > 0, `${got.length}/${enColOn.length}/${enCols.length}`);
  const other = await p.eval(`['/', '/contact', '/press', '/newsroom', '/privacy', '/sourcing', '/transfer'].filter((x) => window.SCIX_STRIP_KIND_EN(x) !== '')`);
  ok('英語で出さない頁（トップ・フォーム・報道・方針）', other.length === 0, JSON.stringify(other));
  await p.close();
}
// ---- 1d. 送信後の頁 ----
for (const [url, kind] of [['/thanks', 'deals'], ['/thanks?intent=buyer', 'deals'], ['/thanks?intent=other', 'deals']]) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url); const s = await p.eval(STATE); const at = `[${url}] `;
  ok(at + '案件の帯（カード4枚）', s.n === 1 && s.kind === kind && s.cards === 4 && s.head === 'いま売りに出ている蓄電所' && s.more, JSON.stringify(s));
  ok(at + '送信後の札の後・下の帯のすぐ前・価格の字が無い', /scix-footer/.test(s.next) && s.end && !s.price && s.placement === 'strip' && s.afterH1, `${s.prev} / ${s.next} / ${s.end}`);
  ok(at + '送信後の案内（h1・今後の流れ）は今のまま', await p.eval(`!!document.querySelector('.thanks-card h1') && document.querySelectorAll('.thanks-card .step-item').length >= 3 && !document.querySelector('.thanks-card .mks')`));
  await p.shot('pc' + url.replace(/[\/?=]/g, '_'));
  await p.close();
}
// 売る方の送信後（日・英・中）: 帯を出さず、上の帯・下の帯・本文に市場の行き先と呼び名が無い
for (const url of ['/thanks?intent=seller', '/en/thanks?intent=seller', '/zh-thanks?intent=seller']) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url); const s = await p.eval(STATE);
  const m = await p.eval(`({ links: document.querySelectorAll('a[href*="dealroom"]').length, words: (document.body.innerText.match(/蓄電所マーケット|ベスマ|DealRoom|储能电站市场|BESS Market/gi) || []).length })`);
  ok(`[${url}] 帯を出さない・部品も読まない・市場の行き先と呼び名が無い`, s.n === 0 && !s.loaded && s.slot === 0 && m.links === 0 && m.words === 0, JSON.stringify({ ...s, ...m }));
  await p.close();
}
if (mine()) {
  // ファンドの申込の送信後（直前の頁が /fund）には出さない
  const p = await page(); await p.go(BASE + '/fund'); await p.go(BASE + '/thanks'); const s = await p.eval(STATE);
  ok('[/fund → /thanks] 帯を出さない・部品も読まない', s.n === 0 && !s.loaded && s.slot === 0, JSON.stringify(s));
  await p.close();
}

// ---- 1e. 途中に帯を差さない（2026-12-17 中島「ナレッジの価値をなくしてまで広告しない」）: 月号・入口を上から下まで少しずつ送っても、帯は中身の終わりの1つだけ ----
{
  const latest = fs.readdirSync(path.join(ROOT, 'research')).filter((d) => /^\d{4}-\d{2}$/.test(d)).slice(-1)[0];
  for (const url of ['/research/' + latest, '/en/research/' + latest, '/research']) {
    for (const mobile of [false, true]) {
      if (!mine()) continue;
      const p = await page(mobile ? { w: 375, h: 812, mobile: true } : {}); await p.go(BASE + url); const at = `[${url}${mobile ? ' 375px' : ''}] `;
      const m = await p.eval(`(async () => { window.scrollTo({ top: 0, behavior: 'instant' }); for (let y = 0; y < document.documentElement.scrollHeight; y += innerHeight) { window.scrollTo({ top: y, behavior: 'instant' }); await new Promise((r) => setTimeout(r, 90)); }
        const b = [...document.querySelectorAll('.mks')], w = b[0] && b[0].closest('.mks-wrap'), h2 = [...document.querySelectorAll('section.md h2')].filter((x) => !x.closest('.mks-wrap'));
        const after = w ? h2.filter((x) => w.compareDocumentPosition(x) & 4).map((x) => x.textContent) : [];
        return { n: b.length, mid: document.querySelectorAll('.mks-m, [data-placement="strip-mid"], [data-placement="area-why"]').length, slot: document.querySelectorAll('.mks-slot').length, after, scrollW: document.documentElement.scrollWidth, W: innerWidth }; })()`);
      ok(at + '帯は1つ・途中の帯と管区の行が無い・仮の枠が残らない・横に広がらない', m.n === 1 && m.mid === 0 && m.slot === 0 && m.scrollW <= m.W, JSON.stringify(m));
      ok(at + '帯の後ろに残る見出しは、引用のしかた・案内の段だけ', m.after.length <= 2, JSON.stringify(m.after));
      await p.close();
    }
  }
}

// ---- 1f. 毎朝の頁（日・英）: この帯は出さない（頁の中身の終わりに稼ぎの管区の帯＝/earn-road.js。くわしい中身は scripts/selftest_earn_road.mjs） ----
for (const url of ['/research/flash', '/en/research/flash']) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url); const s = await p.eval(STATE); const at = `[${url}] `;
  ok(at + '帯の部品は読まない・稼ぎの管区の帯の部品だけを読む', s.n === 0 && !s.loaded && (await p.eval(`!!document.querySelector('script[src="/earn-road.js"]')`)), JSON.stringify(s));
  await p.close();
}

// ---- 2. 日本語のコラム: 全部に出さない（2026-12-02・前は半分） ----
if (mine()) {
  const p = await page(); await p.go(BASE + '/knowledge');
  const got = await p.eval(`(${JSON.stringify(colSlugs)}).filter((s) => window.SCIX_STRIP_WANTED('/column-' + s))`);
  ok('日本語のコラムには、どれにも帯を出さない', got.length === 0 && colSlugs.length > 0, `${got.length}/${colSlugs.length}`);
  await p.close();
}

// ---- 3. 口が読めない・0枚のとき ----
for (const cards of ['fail', 'empty']) for (const url of ['/research/' + fs.readdirSync(path.join(ROOT, 'research')).filter((d) => /^\d{4}-\d{2}$/.test(d)).slice(-1)[0], '/company', '/market-data', '/sourcing', '/en/knowledge', '/en/company', '/en/market-data', '/thanks']) {
  if (!mine()) continue;
  const p = await page({ cards }); await p.go(BASE + url); const s = await p.eval(STATE);
  ok(`[${url} 口が ${cards}] 何も出さない（枠も見出しも・仮の枠も残さない）`, s.loaded && s.n === 0 && s.slot === 0 && !(await p.eval(`!!document.querySelector('.mks-wrap, .mks-h, html[data-mks]')`)), JSON.stringify(s));
  await p.close();
}

// ---- 4. 印と GA4 ----
for (const [url, mark] of [['/research', 'site-research'], ['/knowledge', 'knowledge'],
  ['/company', 'site-company'], ['/market-data', 'site-market-data'], ['/en/market-data', 'site-market-data-en'], ['/sourcing', 'site-sourcing'], [guides[0], 'site-' + guides[0].slice(1)], ['/qa', 'site-qa'],
  ['/thanks', 'site-thanks'], ['/en/thanks', 'site-thanks-en'], ['/en/company', 'site-company-en'], ['/en/knowledge', 'knowledge-en'], ['/en/research', 'site-research-en'],
  [enGuides[0], 'site-' + enGuides[0].slice('/en/'.length) + '-en'], ['/en/market-entry-guide', 'site-market-entry-guide-en']]) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url);
  const r = await p.eval(`(() => {
    window.__ev = []; window.gtag = function (a, b, c) { if (b === 'market_click') window.__ev.push(c); };
    document.addEventListener('click', (e) => e.preventDefault());
    const out = [], paths = [];
    for (const a of [document.querySelector('.mks article a'), document.querySelector('.mks .mks-more a')]) {
      a.dispatchEvent(new MouseEvent('mousedown', { bubbles: true })); a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
      out.push(new URL(a.href).searchParams.get('src')); paths.push(new URL(a.href).pathname + (new URL(a.href).searchParams.get('need') ? '?need' : ''));
    }
    return { src: out, paths, ev: window.__ev.map((e) => e.placement + ':' + e.src_mark), link: window.__ev.map((e) => e.link_path) };
  })()`);
  if (url === '/sourcing') ok(`[${url}] 行き先はマーケットの /needs（札は ?need=<番号> つき）`, JSON.stringify(r.paths) === JSON.stringify(['/needs?need', '/needs']) && r.link.every((x) => x === '/needs'), JSON.stringify(r));
  else if (url.indexOf('/en/') === 0) ok(`[${url}] 行き先は英語のトップのカードと同じ（札は /deal・一覧は /en）`, JSON.stringify(r.paths) === JSON.stringify(['/deal', '/en']), JSON.stringify(r));
  else ok(`[${url}] 行き先は今までどおり（札は /deal・一覧は /）`, JSON.stringify(r.paths) === JSON.stringify(['/deal', '/']), JSON.stringify(r));
  const SITE_MARK_RX = /^(top|top-card|knowledge|report(-\d{4}-\d{2})?|(col|site)-[a-z0-9][a-z0-9-]{0,40})(-en|-zh)?$/;   // dealroom の functions/_lib/open_visits.ts と同じ
  ok(`[${url}] 押すと ?src=${mark}（マーケットが読める形）`, r.src.every((x) => x === mark && x.length <= 48 && SITE_MARK_RX.test(x)), JSON.stringify(r));
  ok(`[${url}] GA4 market_click は placement=strip`, r.ev.length === 2 && r.ev.every((x) => x === 'strip:' + mark), JSON.stringify(r));
  await p.close();
}

// ---- 5. 携帯の幅 ----
for (const url of ['/research', '/knowledge', '/company', '/market-data', '/en/market-data', '/sourcing', '/qa', guides[0],
  '/thanks', '/en/thanks', '/en/company', '/en/knowledge', '/en/market-entry-guide', '/en/qa']) {
  if (!mine()) continue;
  const p = await page({ w: 375, h: 812, mobile: true }); await p.go(BASE + url); const s = await p.eval(STATE);
  ok(`[${url} 375px] 帯が出る・頁が横に広がらない`, s.n === 1 && (url === '/sourcing' ? s.ncards === 3 : s.cards === 4) && s.scrollW <= s.W, JSON.stringify(s));
  await p.shot('sp' + url.replace(/[\/?=]/g, '_'));
  await p.close();
}

// ---- 6. コラムの売り案件への1行の入口（2026-12-02・scripts/add_column_market_entry.py が HTML に焼く） ----
{
  const tsv = fs.readFileSync(path.join(ROOT, 'scripts', 'data', 'column_market_entry.tsv'), 'utf8').trim().split('\n').slice(1).map((l) => l.split('\t'));
  const DEST = new Map(tsv.map(([c, d]) => [c.slice('/column-'.length), d]));
  const SITE_MARK_RX = /^(top|top-card|knowledge|report(-\d{4}-\d{2}|-flash)?|(col|site)-[a-z0-9][a-z0-9-]{0,40})(-en|-zh)?$/;   // dealroom の functions/_lib/open_visits.ts と同じ
  const pick = (d) => [...DEST].find(([slug, x]) => x === d && !LAND.has(slug))?.[0];
  const slugs = [...new Set([pick('/catalog/type/completed'), pick('/catalog/type/rights'), pick('/catalog/stage/market'), pick('/catalog/cod/by-2028-03'), pick('/catalog/cod/ehv-by-2030-03'), pick('/'), pick('/needs'), pick('/catalog/area/kyushu'), 'study-reply', wasOn[0], wasOff[0]].filter(Boolean))];
  const cases = [];
  for (const slug of slugs) {
    cases.push(['/column-' + slug, 'ja', slug]);
    if (fs.existsSync(path.join(ROOT, 'en', 'column-' + slug + '.html'))) cases.push(['/en/column-' + slug, 'en', slug]);
    if (fs.existsSync(path.join(ROOT, 'zh-column-' + slug + '.html'))) cases.push(['/zh-column-' + slug, 'zh', slug]);
  }
  for (const [url, lang, slug] of cases) {
    const mark = 'col-' + slug + (lang === 'ja' ? '' : '-' + lang), d = DEST.get(slug);
    const want = 'https://dealroom.scix.co.jp' + (lang === 'ja' ? d : (d === '/' ? '/en' : '/en' + d));
    for (const mobile of [false, true]) {
      if (!mine()) continue;
      const p = await page(mobile ? { w: 375, h: 812, mobile: true } : {}); await p.go(BASE + url); const at = `[${url}${mobile ? ' 375px' : ''}] `;
      const r = await p.eval(`(() => {
        const e = [...document.querySelectorAll('p.scix-entry')], end = e.find((x) => x.getAttribute('data-placement') === 'col-end');
        const h1 = document.querySelector('h1'), ab = document.querySelector('.author-box');
        const body = (document.querySelector('.article-body') || document.querySelector('.column-container') || document.body);
        const h2s = [...body.querySelectorAll('h2')].filter((h) => !h.closest('[data-scix-faq], .scix-faq') && !/よくある質問|FAQ|Frequently|常见问题|出典|出处|出どころ|Sources|参考|Primary sources|Reference tables/.test(h.textContent));
        const lastH2 = h2s[h2s.length - 1];
        const a = (x) => x && x.querySelector('a');
        return { n: e.length, end: !!end, hrefEnd: a(end) ? a(end).getAttribute('href') : '',
          early: lastH2 ? [...document.querySelectorAll('a[href^="https://dealroom.scix.co.jp"]')].filter((x) => !x.closest('header, nav, .scix-header, .scix-ft, footer') && h1 && (h1.compareDocumentPosition(x) & 4) && (x.compareDocumentPosition(lastH2) & 4)).filter((x) => x.closest('p.scix-entry, .scix-midcta, aside, .cta-section')).length : 0,
          endAfterBody: !!(end && lastH2 && (lastH2.compareDocumentPosition(end) & 4)), endBeforeAuthor: !!(end && ab && (end.compareDocumentPosition(ab) & 4)),
          strip: document.querySelectorAll('.mks').length, loaded: !!document.querySelector('script[src="/market-strip.js"]'),
          price: /[0-9]\\s*(億|万)?円|税抜|税込|JPY|¥/.test(e.map((x) => x.textContent).join('')), scrollW: document.documentElement.scrollWidth, W: innerWidth,
          ja: /[\\u3040-\\u30ff]/.test(e.map((x) => x.textContent).join('')) };
      })()`);
      ok(at + '入口は本文の終わりの1つだけ（題のすぐ下には置かない・2026-12-17）', r.n === 1 && r.end, JSON.stringify(r));
      ok(at + '本文の最後の見出しより前に、宣伝の箱・行が無い', r.early === 0, JSON.stringify(r));
      ok(at + '本文の終わり: 最後の本文の見出しの後・監修の欄の前', r.endAfterBody && r.endBeforeAuthor, JSON.stringify(r));
      const q = (h) => { try { const u = new URL(h); return { base: u.origin + u.pathname.replace(/\/$/, (u.pathname === '/' ? '/' : '')), src: u.searchParams.get('src'), pos: u.searchParams.get('pos') }; } catch { return {}; } };
      const qe = q(r.hrefEnd);
      ok(at + '行き先は表のとおり（英語・中国語の頁は英語の一覧）・印は ?src=' + mark + '&pos=end（マーケットが読める形）',
        qe.base === want && qe.src === mark && qe.pos === 'end' && mark.length <= 48 && SITE_MARK_RX.test(mark), JSON.stringify([qe, want]));
      ok(at + 'コラムに写真の帯を出さない・部品も読まない', r.strip === 0 && !r.loaded, JSON.stringify(r));
      ok(at + '価格の字が無い' + (lang === 'ja' ? '' : '・日本語のかなが無い'), !r.price && (lang === 'ja' || !r.ja), JSON.stringify(r));
      ok(at + '頁が横に広がらない', r.scrollW <= r.W, JSON.stringify(r));
      if (!mobile) {
        const g = await p.eval(`(() => {
          window.__ev = []; window.__cta = []; window.gtag = function (a, b, c) { if (b === 'market_click') window.__ev.push(c); if (b === 'cta_click') window.__cta.push(c); };
          document.addEventListener('click', (e) => e.preventDefault());
          const out = [];
          for (const a of [document.querySelector('p.scix-entry[data-placement="col-end"] a')]) {
            a.dispatchEvent(new MouseEvent('mousedown', { bubbles: true })); a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
            out.push(new URL(a.href).searchParams.get('src') + '&' + new URL(a.href).searchParams.get('pos'));
          }
          return { src: out, ev: window.__ev.map((e) => e.placement + ':' + e.src_mark), cta: window.__cta.map((e) => e.placement + ':' + e.target + ':' + e.src_mark) };
        })()`);
        ok(at + '押しても印は替わらない（?src=' + mark + '&pos=…）', JSON.stringify(g.src) === JSON.stringify([mark + '&end']), JSON.stringify(g));
        ok(at + 'GA4 market_click は placement=col-end、src_mark=' + mark, JSON.stringify(g.ev) === JSON.stringify(['col-end:' + mark]), JSON.stringify(g));
        ok(at + 'GA4 cta_click も1回ずつ（placement=col-end・target=market）', JSON.stringify(g.cta) === JSON.stringify(['col-end:market:' + mark]), JSON.stringify(g));
      }
      if (SHOTS) {
        // 写し: 最初の画面（頁の頭から）と、本文の終わりの入口のまわり
        await p.eval('window.scrollTo({ top: 0, behavior: "instant" })'); await sleep(600);
        const r1 = await p.S('Page.captureScreenshot', { format: 'png' }); fs.mkdirSync(SHOTS, { recursive: true });
        fs.writeFileSync(path.join(SHOTS, 'entry_' + (mobile ? 'sp' : 'pc') + url.replace(/\//g, '_') + '_1st.png'), Buffer.from(r1.data, 'base64'));
        const c = await p.eval(`(() => { const s = document.querySelector('p.scix-entry[data-placement="col-end"]'); const r = s.getBoundingClientRect(); return { x: 0, y: Math.max(0, r.top + scrollY - 350), width: innerWidth, height: r.height + 700, scale: 1 }; })()`);
        const r2 = await p.S('Page.captureScreenshot', { format: 'png', clip: c, captureBeyondViewport: true });
        fs.writeFileSync(path.join(SHOTS, 'entry_' + (mobile ? 'sp' : 'pc') + url.replace(/\//g, '_') + '_end.png'), Buffer.from(r2.data, 'base64'));
      }
      await p.close();
    }
  }
}

// ---- 7. 運転・運転開始の箱（3つめ）は口の codEst から出す（2026-12-14・帯の /market-strip.js とトップの /site-cards.js で同じ分け方） ----
//   作り物の codEst（種類ごと）で、箱の [見出し, 値, 添えの字] を言葉ごとに見る。null＝箱を出さない
{
  const est = (kind, label, labelEn, sub = '', subEn = '', ym = '') => ({ kind, label, labelEn, sub, subEn, ym });
  const GS_DONE = { level: 1, steps: [{ key: 'study' }, { key: 'complete' }] }, GS_MKT = { level: 1, steps: [{ key: 'study' }, { key: 'market' }] };
  const CASES = [
    // 運転中と出すのは market・running だけ（字と添えの字は前のまま）
    { o: { gs: GS_MKT, op: { running: true, ym: '2099-08' }, codEst: est('market', '運転中', 'Operating', '需給調整市場に参加中', 'In the balancing market', '2099-08') }, ja: ['運転', '運転中', '2099年8月 完工'], en: ['Operation', 'Operating', 'Completed Aug 2099'], zh: ['运行', '运行中', '2099年8月 竣工'] },
    { o: { gs: GS_DONE, op: { running: true }, codEst: est('running', '運転中', 'Operating') }, ja: ['運転', '運転中', ''], en: ['Operation', 'Operating', ''], zh: ['运行', '运行中', ''] },
    // received（完工して連系を待つ）: 段が完工でも「運転中」と出さない
    { o: { gs: GS_DONE, op: { cod: '2099-01' }, codEst: est('received', '完工・受電済み', 'Built, powered up', '連系は2099年1月の予定', 'Grid connection planned Jan 2099', '2099-01') }, ja: ['運転', '完工・受電済み', '連系は2099年1月の予定'], en: ['Operation', 'Built, powered up', 'Grid connection planned Jan 2099'], zh: ['运行', '已竣工并受电', '预计2099年1月并网'] },
    { o: { gs: GS_DONE, codEst: est('received', '完工・受電済み', 'Built, powered up', '連系の時期は確認中', 'Grid connection date being confirmed') }, ja: ['運転', '完工・受電済み', '連系の時期は確認中'], en: ['Operation', 'Built, powered up', 'Grid connection date being confirmed'], zh: ['运行', '已竣工并受电', '并网时间确认中'] },
    // building（施工中・設備完成）
    { o: { op: { cod: '2099-06' }, codEst: est('building', '施工中', 'Under construction', '2099年6月 運転開始予定', 'COD planned Jun 2099', '2099-06') }, ja: ['運転開始', '施工中', '2099年6月 運転開始予定'], en: ['COD', 'Under construction', 'COD planned Jun 2099'], zh: ['预计运行', '施工中', '预计2099年6月运行'] },
    { o: { codEst: est('building', '設備完成', 'Built (awaiting grid connection)', '2099年6月以降 運転開始予定', 'COD planned Jun 2099 or later', '2099-06') }, ja: ['運転開始', '設備完成', '2099年6月以降 運転開始予定'], en: ['COD', 'Built (awaiting grid connection)', 'COD planned Jun 2099 or later'], zh: ['预计运行', '设备已建成', '预计2099年6月及以后运行'] },
    // date: op.cod が在っても、字はマーケットのカードと同じ年と月（前の 2099/9/30 の形は codEst の無い時だけ）
    { o: { op: { cod: '2099-09-30' }, codEst: est('date', '2099年9月', 'Sep 2099', '', '', '2099-09') }, ja: ['運転開始', '2099年9月', ''], en: ['COD', 'Sep 2099', ''], zh: ['预计运行', '2099年9月', ''] },
    // date の「以降」「年内」: op.cod が空でも箱が出る（直す前は箱ごと出なかった）
    { o: { codEst: est('date', '2099年3月', 'Mar 2099', '以降の予定', 'or later', '2099-03') }, ja: ['運転開始', '2099年3月', '以降の予定'], en: ['COD', 'Mar 2099', 'or later'], zh: ['预计运行', '2099年3月', '及以后'] },
    { o: { codEst: est('date', '2098年度下期', 'FY2098 H2', '以降の予定', 'or later', '2098-10') }, ja: ['運転開始', '2098年度下期', '以降の予定'], en: ['COD', 'FY2098 H2', 'or later'], zh: ['预计运行', '2098年度下期', '及以后'] },
    { o: { codEst: est('date', '2099年12月', 'Dec 2099', '年内の予定', 'Within the year', '2099-12') }, ja: ['運転開始', '2099年12月', '年内の予定'], en: ['COD', 'Dec 2099', 'Within the year'], zh: ['预计运行', '2099年12月', '年内'] },
    // est（入金の月＋工期の見込み）
    { o: { codEst: est('est', '2099年5月', 'May 2099', '見込み', 'Estimate', '2099-05') }, ja: ['運転開始', '2099年5月', '見込み'], en: ['COD', 'May 2099', 'Estimate'], zh: ['预计运行', '2099年5月', '估算'] },
    // lead・apply（入金から約◯か月）は出さない
    { o: { codEst: est('lead', '入金から約18 か月', '~18 months after grid-fee payment', '連系の見込み', 'Expected grid connection') }, ja: null, en: null, zh: null },
    { o: { codEst: est('apply', '申込みから約24 か月', '~24 months after application', '連系の見込み', 'Expected grid connection') }, ja: null, en: null, zh: null },
    // codEst の無い前の形の答え: 前の道のまま（日付は 2099/9/30 の形・段が完工なら運転中）
    { o: { op: { cod: '2099-09-30' } }, ja: ['運転開始', '2099/9/30', ''], en: ['COD', '2099/9/30', ''], zh: ['预计运行', '2099/9/30', ''] },
    { o: { gs: GS_DONE }, ja: ['運転', '運転中', ''], en: ['Operation', 'Operating', ''], zh: ['运行', '运行中', ''] },
    { o: {}, ja: null, en: null, zh: null },
    // 落ち先: codEst から箱を作れなかった時（知らない種類・日付の字の形が違う・入金から約◯か月）は、口が運転開始の日付（op.cod）を返していれば前からの日付の箱（出ていた日付を黙って消さない）。
    //         段が完工でも「運転中」とは出さない。op.cod が無ければ箱なし。received は op.cod が在っても完工の字（落ち先に行かない＝上の3つめ）
    { o: { gs: GS_DONE, op: { cod: '2099-01' }, codEst: est('testing', '試験の種類', 'Test kind') }, ja: ['運転開始', '2099/1', ''], en: ['COD', '2099/1', ''], zh: ['预计运行', '2099/1', ''] },
    { o: { gs: GS_DONE, codEst: est('testing', '試験の種類', 'Test kind') }, ja: null, en: null, zh: null },
    { o: { op: { cod: '2099-09-30' }, codEst: est('date', '未定', 'TBD') }, ja: ['運転開始', '2099/9/30', ''], en: ['COD', '2099/9/30', ''], zh: ['预计运行', '2099/9/30', ''] },
    { o: { op: { cod: '2099-03-31' }, codEst: est('lead', '入金から約18 か月', '~18 months after grid-fee payment', '連系の見込み', 'Expected grid connection') }, ja: ['運転開始', '2099/3/31', ''], en: ['COD', '2099/3/31', ''], zh: ['预计运行', '2099/3/31', ''] },
    // 守り: 長すぎる添えの字は添えない／字はそのまま（タグにしない）／中国語は表に無い添えの字を添えない・表に無い値なら箱を出さない／
    //       英語は英語で返らない字を出さない／種類か字の欠けた codEst は出さない（段が完工でも運転中にしない）
    { o: { codEst: est('date', '2099年7月', 'Jul 2099', '試験'.repeat(25), 'test '.repeat(10)) }, ja: ['運転開始', '2099年7月', ''], en: ['COD', 'Jul 2099', ''], zh: ['预计运行', '2099年7月', ''] },
    { o: { gs: GS_DONE, codEst: est('received', '完工', 'Built', '試験の<i>添え</i>', 'Test <i>note</i>') }, ja: ['運転', '完工', '試験の<i>添え</i>'], en: ['Operation', 'Built', 'Test <i>note</i>'], zh: ['运行', '已竣工', ''] },
    { o: { gs: GS_DONE, codEst: est('received', '試験の値', 'Test value') }, ja: ['運転', '試験の値', ''], en: ['Operation', 'Test value', ''], zh: null },
    { o: { codEst: est('date', '2099年4月', '2099年4月') }, ja: ['運転開始', '2099年4月', ''], en: null, zh: ['预计运行', '2099年4月', ''] },
    { o: { codEst: { kind: 'date' } }, ja: null, en: null, zh: null },
    { o: { gs: GS_DONE, codEst: { label: '運転中', labelEn: 'Operating' } }, ja: null, en: null, zh: null }
  ];
  const sets = (size, tag) => { const names = []; for (let a = 0; a < CASES.length; a += size) { const n = tag + a; names.push(n);
    CARDS[n] = { cards: CASES.slice(a, a + size).map((c, j) => fake(a + j, c.o)) }; CARDS_EN[n] = { cards: CASES.slice(a, a + size).map((c, j) => fakeEn(a + j, c.o)) }; NEEDS[n] = NEEDS.empty; } return names; };   // トップは買主のリクエストの口も読む＝0件で答える
  const TOP = sets(12, 'codT'), STRIP = sets(4, 'codS');   // トップは12枚まで・帯は4枚まで＝組に分けて全部の場合を見る
  const CELLS = (sel) => `(() => [...document.querySelectorAll('${sel} article.sc')].map((a) => { const d = a.querySelectorAll('.sc-spec > div'), x = d.length === 3 ? d[2] : null; const t = (q) => { const el = x.querySelector(q); return el ? el.textContent : ''; };
    return { i: Number(a.getAttribute('data-id').split('-')[1]) - 1, n: d.length, cell: x ? [t('small'), t('b'), t('.sc-cm')] : null, tags: x ? x.querySelectorAll('small *, b *, .sc-cm *').length : 0 }; }))()`;
  const seen = { ja: new Set(), en: new Set(), zh: new Set(), jaS: new Set(), enS: new Set() };
  const check = async (url, lang, sel, set, mobile) => {
    const p = await page(mobile ? { w: 375, h: 812, mobile: true, cards: set } : { cards: set }); await p.go(BASE + url);
    const got = await p.eval(CELLS(sel)), at = `[${url} ${set}${mobile ? ' 375px' : ''}] `, key = lang.slice(0, 2);
    const bad = got.filter((g) => { const want = CASES[g.i][key]; seen[lang].add(g.i); return JSON.stringify(g.cell) !== JSON.stringify(want) || g.n !== (want ? 3 : 2) || g.tags !== 0; });
    ok(at + '運転・運転開始の箱が codEst の種類どおり（見出し・値・添えの字）', got.length > 0 && bad.length === 0, JSON.stringify(bad.map((g) => ({ i: g.i, got: g.cell, n: g.n, tags: g.tags }))));
    const w = await p.eval(`({ scrollW: document.documentElement.scrollWidth, W: innerWidth, over: [...document.querySelectorAll('${sel} article.sc')].filter((a) => { const r = a.getBoundingClientRect(); return [...a.querySelectorAll('.sc-spec *')].some((x) => x.getBoundingClientRect().right > r.right + 0.5); }).length })`);
    ok(at + '頁が横に広がらない・箱の字がカードからはみ出さない', w.scrollW <= w.W && w.over === 0, JSON.stringify(w));
    await p.close();
  };
  const full = (k) => ok(`運転・運転開始の箱: ${k} で全部の場合（${CASES.length}）を見た`, seen[k].size === CASES.length, `${seen[k].size}/${CASES.length}`);
  // 全部の場合を見たかは言葉ごとに数える＝1つの言葉は分けずに1つの組で見る
  for (const [url, lang] of [['/', 'ja'], ['/en', 'en'], ['/zh', 'zh']]) { if (!mine()) continue; for (const set of TOP) for (const mobile of [false, true]) await check(url, lang, '#top-cards', set, mobile); full(lang); }
  for (const [url, lang] of [['/knowledge', 'jaS'], ['/en/knowledge', 'enS']]) { if (!mine()) continue; for (const set of STRIP) await check(url, lang, '.mks', set, false); await check(url, lang, '.mks', STRIP[0], true); full(lang); }
}

try { ws.close(); } catch { /* 閉じ済み */ }
chrome.kill(); server.close(); await sleep(300); try { fs.rmSync(udir, { recursive: true, force: true }); } catch { /* 一時の置き場 */ }
console.log(`${pass}/${pass + fails.length} 通過`);
process.exit(fails.length ? 1 : 0);
