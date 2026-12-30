// 稼ぎを読んだ人を、その管区の売り案件と登録へ渡す帯（/earn-road.js・header.js の 7i）を、本物の Chrome（ヘッドレス）で確かめる試験（2026-12-16）。
// 外へは出ない（手元で配信して読むだけ・マーケットへの要求は Chrome の中で差し止めて作り物のカードで答える）。
//   node scripts/selftest_earn_road.mjs
//   CHROME_BIN=/path/to/chrome node …   # Chrome の場所を指す（無ければ試験は飛ばす）
// 見ること:
//  ・出す頁: COLUMN 56 の8頁と、制度・税・工事の10本と管区ごとの電気の値段（COLUMN 60）の1本・管区ごとの需給調整市場の値段（/column-area-data）の1本（AREA_COLS・2026-12-24・12-25・12-29。/column-tax は動いている蓄電所をカードに出さない）（日・英・中）と毎朝の頁（日・英）だけ。ほかのコラム・トップ・市場ノートの入口と月号には出さない（部品も読まない）
//  ・差す所（2026-12-17 中島「この宣伝の位置を下げて、グラフ選択（ほかグラフ）が上」「ナレッジの価値をなくしてまで広告しない」）: コラムは本文の箱（監修の欄まで）の後ろ／
//    毎朝の頁は「くわしく見る」（#more）の後ろ。すぐ後ろにある同じ案内の箱（scix-column-cta・section.fl-end）は隠す。「この話題に近い入口」の箱は残る
//  ・カードは材料のそろった案件（口の ready が 1）だけ。件数の字は全部の数。そろった案件の無い管区は、カードを出さず一覧へのボタンだけ
//  ・中身: 見出し・管区の札10（全国＋9管区・決まった順・件数）・カード3枚（写真のある物を先に・限定と名前の無い物と売却済みは使わない・全国は、実物の写真で建っている物2枚〔2枚目は日替わり〕と新着1枚で管区を分ける＝2c）・主のボタン1つ・登録の一言とリンク
//  ・最初の管区（2026-12-18）: 住所の印 ?area=（COLUMN 56 の頁）→ 頁の図に出ている管区（図2〔-areas〕・図〔-day〕・毎朝の頁の「ひと目で」の札）→
//    COLUMN 56 のほかの頁で、この訪問の間に選んだ管区（sessionStorage・毎朝の頁は持ち越さない）→ 全国
//    図の初めの管区（読み手が選んだ物ではない）に出せる案件が1件も無い日は、その管区を使わない（4c・2026-12-29）
//  ・見出し（2026-12-18）: 「◯◯で、いま売りに出ている蓄電所（N件）」＝N は札・主のボタンと同じ数。0件の管区は件数を書かない。携帯の幅では塊の間で折れる
//  ・管区を替える: 帯の札・地図の管区（#f56-map の [data-i]）・図2の札・-day の図の札・毎朝の頁の札と図の枠・「くわしく見る」の中の札で替わる。
//    図の描き直し（月・市場を替える）では、帯の札で選んだ管区を戻さない。行き先はマーケットの管区の入口（北海道は都道府県の入口）
//  ・件数の無い管区: 「いまありません」と近くの管区の札と、その管区の案件のカード3枚（2026-12-29）・主のボタンは全国の一覧
//  ・式の頁（/column-bess-earnings-skill・日英中・2026-12-24）の全国だけは、その頁の計算と同じ大きさ（1.9〜2MW・7.5〜8.7MWh）の案件を、もう動いている物から並べる。
//    見出しと1段の説明が替わるのはこの頁の全国だけ・管区を選んだ時とほかの頁は今のまま・3件に満たなければ今のまま（2b）
//  ・口が読めない・0枚: 何も出さない（毎朝の頁の文字の案内はそのまま）
//  ・印: 押すと ?src=<頁の印>・GA4 market_click は placement=earn-area・link_path で行き先が分かる
//  ・英語の帯に日本語の字が無い・中国語の頁は英語の答え（?lang=en）を読む・価格の字が無い・ログイン中は登録の一言を出さない・携帯の幅で横に広がらない
//  ・話題の帯（1b）: 出す頁は header.js の TOPIC_COL の16本。件数＝見出し・主のボタン・行き先の一覧。税の連載（tax・2026-12-23）は、もう動いている物と、運転開始が4か月より手前の物をカードに出さない・
//    「税制が使える」と読める字と、税の期限に見える年月を書かない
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

// ---- 作り物のカード（実在の案件ではない・番号も名前も試験用） ----
const AREA_JA = ['北海道', '東北', '東京', '中部', '北陸', '関西', '中国', '四国', '九州'];
const PLAN = [2, 3, 5, 4, 1, 3, 2, 1, 4];   // 管区ごとの件数（四国は 'none' の答えで0にする）
function build(en, dropArea, noReady) {
  const cards = []; let n = 0;
  PLAN.forEach((k, ai) => {
    for (let j = 0; j < k; j++) {
      n++;
      cards.push({ id: 'TS-' + n, ready: 1, name: en ? 'Test project ' + n : '試験の案件' + n, pref: '試験県', muni: '試験市', placeEn: 'Test City', area: AREA_JA[ai],
        voltage: n % 3 ? '高圧' : '特別高圧', saleType: '完成渡し', mw: 2, capacityMwh: 8, img: j === 0 ? '' : 'cover', recommend: false, viewersTotal: 5,
        firstSeen: '2026-12-' + String(1 + (n % 15)).padStart(2, '0'), gs: { level: 0, steps: [{ key: 'study' }, { key: 'apply' }] } });
    }
  });
  // 使わない物（件数には入る物と入らない物）: 限定・名前なし（入る）・売却済み（入らない）・番号の形が違う（入らない）
  cards.push({ id: 'TS-90', name: '限定', area: '九州', locked: true, img: 'cover', firstSeen: '2026-12-31' });
  cards.push({ id: 'TS-91', name: '', area: '九州', img: 'cover', firstSeen: '2026-12-31' });
  cards.push({ id: 'TS-92', name: '売却済み', area: '九州', sold: true, img: 'cover', firstSeen: '2026-12-31' });
  cards.push({ id: 'bad id', name: '形が違う', area: '九州', img: 'cover', firstSeen: '2026-12-31' });
  // 材料のそろっていない案件（一番新しく写真もある）: 件数には入る・カードには出さない（2026-12-17）
  cards.push({ id: 'TS-94', name: en ? 'Test not ready' : '試験のそろわない案件', area: '九州', voltage: '高圧', saleType: '完成渡し', mw: 2, capacityMwh: 8, img: 'cover', firstSeen: '2026-12-31' });
  if (en) cards.push({ id: 'TS-93', ready: 1, name: '英語の名前なし', area: '東京', img: 'cover', firstSeen: '2026-12-30' });   // 英語の帯には使わない（件数には入る）
  return { cards: (dropArea ? cards.filter((c) => c.area !== dropArea) : cards).map((c) => (c.area === noReady ? { ...c, ready: undefined } : c)) };
}
// 話題の帯（page=topic）の作り物: 段と電圧を散らす。jcstar＝高圧・特別高圧で保証金から後ろ／balancing＝需給調整市場に参加済み
// tax（2026-12-23）＝完成渡しの全部を数え、カードは「まだ動いていない・運転開始の見込みが4か月より先」の物だけ。TP-21 から後ろは段が無い＝jcstar と balancing の数は変わらない
const ymIn = (n) => { const d = new Date(Date.now() + 9 * 3600e3), t = d.getUTCFullYear() * 12 + d.getUTCMonth() + n; return Math.floor(t / 12) + '-' + String(t % 12 + 1).padStart(2, '0'); };   // 今月（日本の時刻）の nか月先
const est = (kind, n) => ({ kind, ym: ymIn(n), label: ymIn(n).slice(0, 4) + '年' + Number(ymIn(n).slice(5)) + '月', labelEn: 'Starts ' + ymIn(n).slice(0, 4), sub: '', subEn: '' });
const STEPS8 = ['study', 'apply', 'deposit', 'ms', 'approval', 'cost', 'complete', 'market'].map((key) => ({ key }));
function topicCards(en) {
  const c = (n, voltage, level, over = {}) => ({ id: 'TP-' + n, ready: 1, name: en ? 'Topic project ' + n : '話題の案件' + n, pref: '試験県', muni: '試験市', placeEn: 'Test City', area: '九州', voltage, saleType: '完成渡し', mw: 2, capacityMwh: 8,
    img: 'cover', viewersTotal: 5, firstSeen: '2026-12-01', gs: level < 0 ? null : { level, steps: STEPS8 }, ...over });
  return { cards: [c(1, '高圧', 0), c(2, '高圧', 1), c(3, '高圧', 2, { img: '' }), c(4, '特別高圧', 5), c(5, '低圧', 5), c(6, '高圧', 7), c(7, '高圧', -1), c(8, '高圧', 7, { sold: true }), c(9, '高圧', 4, { locked: true }), c(10, '高圧', 2), c(11, '高圧', 7), c(12, '高圧', 7, { ready: 0, firstSeen: '2026-12-31' }),
    c(21, '高圧', -1, { op: { cod: ymIn(12) }, codEst: est('date', 12) }),                                      // 出す: 1年先
    c(22, '高圧', -1, { firstSeen: '2026-12-02', op: { running: true }, codEst: { kind: 'market', ym: ymIn(12), label: '運転中', labelEn: 'Operating', sub: '', subEn: '' } }),   // もう動いている＝数えるだけ
    c(23, '高圧', -1, { op: { cod: ymIn(3) }, codEst: est('building', 3) }),                                    // 3か月先＝国の確認が間に合わない＝数えるだけ
    c(24, '高圧', -1, { op: { cod: ymIn(4) }, codEst: est('date', 4) }),                                        // 出す: 4か月先（境目）
    c(25, '高圧', -1, { saleType: '権利渡し', op: { cod: ymIn(12) }, codEst: est('date', 12) }),                // 権利渡し＝数えない
    c(26, '高圧', -1, { saleType: '両方', op: { cod: ymIn(12) }, codEst: est('date', 12) }),                    // 両方＝マーケットの「完成渡し」の入口に並ばない＝数えない
    c(27, '高圧', -1, { ready: 0, op: { cod: ymIn(12) }, codEst: est('date', 12) }),                            // 材料がそろわない＝数えるだけ
    c(28, '特別高圧', -1, { codEst: est('est', 9) })] };                                                       // 出す: 月は codEst だけに在る
}
const TAX_N = 17, TAX_IDS = ['TP-21', 'TP-24', 'TP-28'];   // 件数＝完成渡しで売却済みでない物の全部（TP-1〜7・9〜12 の11件と、21・22・23・24・27・28 の6件）
const taxNone = (en) => ({ cards: topicCards(en).cards.filter((c) => !TAX_IDS.includes(c.id)) });
const DATA = { taxnone: { ja: taxNone(false), en: taxNone(true) }, thin: { ja: build(false, '', '中国'), en: build(true, '', '中国') }, topic: { ja: topicCards(false), en: topicCards(true) }, normal: { ja: build(false), en: build(true) }, none: { ja: build(false, '四国'), en: build(true, '四国') }, empty: { ja: { cards: [] }, en: { cards: [] } } };
// 全国の3枚（2c）の作り物: 完成した蓄電所の写真（img=cover）で建っている物・航空写真・まだ建っていない物を、口の並び（おすすめが先）で混ぜる
function mixCards(en) {
  const c = (n, area, img, est, firstSeen, over = {}) => ({ id: 'MX-' + n, ready: 1, name: en ? 'Mix project ' + n : '混ぜた案件' + n, pref: '試験県', muni: '試験市', placeEn: 'Test City', area, voltage: '高圧', saleType: '完成渡し', mw: 2, capacityMwh: 8,
    img, viewersTotal: 5, firstSeen, gs: null, codEst: est, op: { running: !!est && est.kind === 'market' }, ...over });
  const run = { kind: 'market', ym: ymIn(-6), label: '運転中', labelEn: 'Operating', sub: '', subEn: '' }, done = { kind: 'received', ym: ymIn(-1), label: '完工・受電済み', labelEn: 'Completed', sub: '', subEn: '' }, soon = est('date', 12);
  return { cards: [c(1, '九州', 'sat', soon, '2026-12-10', { recommend: true }), c(2, '東京', 'cover', run, '2026-11-01'), c(3, '東京', 'cover', done, '2026-11-01'), c(4, '東北', 'cover', run, '2026-11-01'), c(5, '中部', 'cover', done, '2026-11-01'),
    c(6, '中国', 'sat', run, '2026-11-01'), c(7, '関西', 'cover', soon, '2026-12-27'), c(8, '東北', 'sat', soon, '2026-12-28'), c(9, '中部', 'cover', run, '2026-12-30', { ready: 0 }), c(10, '九州', 'cover', run, '2026-12-30', { locked: true }), c(11, '九州', 'cover', run, '2026-12-30', { sold: true })] };
}
DATA.mix = { ja: mixCards(false), en: mixCards(true) };
AREA_JA.forEach((a, k) => { DATA['drop' + k] = { ja: build(false, a), en: build(true, a) }; });   // drop<k>＝その管区だけ0件（図の初めの管区が0件の日の作り物・2026-12-29）
// 式の頁（2b）の作り物: 計算と同じ大きさ（1.9〜2MW・7.5〜8.7MWh）と、その外側・もう動いている物・使わない物を混ぜる。出すのは SZ-2・SZ-3（動いている・実物の写真・境目の大きさ）→ SZ-16（動いている・航空写真。口の並びでは先頭）
const RUN = { kind: 'market', ym: ymIn(-6), label: '運転中', labelEn: 'Operating', sub: '', subEn: '' };
function sizeCards(en, few) {
  const c = (n, mw, capacityMwh, over = {}) => ({ id: 'SZ-' + n, ready: 1, name: en ? 'Size project ' + n : '大きさの案件' + n, pref: '試験県', muni: '試験市', placeEn: 'Test City', area: '九州', voltage: '高圧', saleType: '完成渡し', mw, capacityMwh,
    img: 'cover', viewersTotal: 5, firstSeen: '2026-12-01', gs: null, ...over });
  const on = { codEst: RUN, op: { running: true } };
  const cards = [c(16, 2, 8, { ...on, img: 'sat' }), c(1, 2, 8), c(2, 1.9, 7.5, on), c(3, 2, 8.7, on), c(4, 1.89, 8, on), c(5, 2, 8.8, on), c(6, 2, 7.4, on), c(7, 2.1, 8, on), c(8, 2, 8, { ...on, ready: 0 }), c(9, 2, 8, { ...on, sold: true }), c(10, 2, 8, { ...on, locked: true }),
    c(11, null, null, on), c(12, 50, 200, { ...on, voltage: '特別高圧' }), c(13, 2, 8, { ...on, img: '' }), c(14, 2, 8, { firstSeen: '2026-12-20', area: '東京' }), c(15, 30, 120, { firstSeen: '2026-12-22', voltage: '特別高圧', area: '東京' })];
  return { cards: few ? cards.filter((x) => !['SZ-1', 'SZ-13', 'SZ-14', 'SZ-16'].includes(x.id)) : cards };   // few＝同じ大きさの出せる案件が2件だけ
}
Object.assign(DATA, { size: { ja: sizeCards(false), en: sizeCards(true) }, sizefew: { ja: sizeCards(false, true), en: sizeCards(true, true) } });
const N = (data, lang, ai) => data[lang].cards.filter((c) => !c.sold && /^[A-Za-z]{1,6}-\d{1,6}$/.test(c.id) && (ai < 0 || c.area === AREA_JA[ai])).length;

// ---- 同じ確かめを SHARDS 個の組に分けて同時に流す（2026-12-24・selftest_market_strip.mjs と同じ形）。塊ごとの確かめは互いに関係が無い＝分けても中身と数は同じ。
//   SHARDS=1 node … で1つずつ。SHARD=<番号>/<組の数> は子が使う。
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
let turn = 0; const mine = () => (turn++ % SHARD_N) === SHARD_I;   // 塊1つごとに呼ぶ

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
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const BASE = `http://127.0.0.1:${server.address().port}`;

// ---- Chrome を DevTools の口で動かす ----
const port = 9800 + SHARD_I * 500 + Math.floor(Math.random() * 500);   // 組ごとに口の幅を分ける
const udir = fs.mkdtempSync(path.join(os.tmpdir(), 'scix-earn-test-'));
const chrome = spawn(chromeBin, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${udir}`, '--no-first-run', '--use-mock-keychain', '--password-store=basic', '--disable-gpu', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
closeWithMe(chrome, udir);
let wsUrl = '';
for (let i = 0; i < 80 && !wsUrl; i++) { await sleep(250); try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { /* まだ */ } }
if (!wsUrl) { chrome.kill(); server.close(); console.error('Chrome の口が開かない'); process.exit(1); }
const ws = new WebSocket(wsUrl); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let seq = 0; const waiting = new Map(); const onEvent = new Map();
ws.onmessage = (ev) => { const m = JSON.parse(ev.data); if (m.id && waiting.has(m.id)) { const { res, rej } = waiting.get(m.id); waiting.delete(m.id); m.error ? rej(new Error(m.error.message)) : res(m.result); } else if (m.method && m.sessionId && onEvent.has(m.sessionId)) onEvent.get(m.sessionId)(m); };
const send = (method, params = {}, sessionId) => new Promise((res, rej) => { const id = ++seq; waiting.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, sessionId })); setTimeout(() => { if (waiting.has(id)) { waiting.delete(id); rej(new Error('timeout ' + method)); } }, 120000); });

// cards＝'normal'・'none'（四国が0件）・'empty'・'fail'（口が落ちている）。写真は落とす（電圧ごとの絵に替わる）
async function page({ w = 1280, h = 900, mobile = false, cards = 'normal', days = 0 } = {}) {   // days＝頁の時計を何日進めるか（日替わりの確かめ）
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const S = (m, p) => send(m, p, sessionId);
  const asked = [];
  onEvent.set(sessionId, (m) => {
    if (m.method !== 'Fetch.requestPaused') return;
    const u = new URL(m.params.request.url), id = m.params.requestId;
    if (u.pathname === '/api/open/cards' && cards !== 'fail') {
      const lang = u.searchParams.get('lang') === 'en' ? 'en' : 'ja';
      if (!u.searchParams.get('limit')) asked.push(lang);   // この帯の読み方（?limit なしの全件）だけ数える
      const hd = [{ name: 'Access-Control-Allow-Origin', value: '*' }, { name: 'Content-Type', value: 'application/json' }];
      return S('Fetch.fulfillRequest', { requestId: id, responseCode: 200, responseHeaders: hd, body: Buffer.from(JSON.stringify(DATA[cards][lang])).toString('base64') }).catch(() => {});
    }
    return S('Fetch.failRequest', { requestId: id, errorReason: 'BlockedByClient' }).catch(() => {});
  });
  await S('Fetch.enable', { patterns: [{ urlPattern: 'https://dealroom.scix.co.jp/*', requestStage: 'Request' }, { urlPattern: '*googletagmanager*', requestStage: 'Request' }, { urlPattern: '*licdn*', requestStage: 'Request' }] });
  await S('Page.enable'); await S('Runtime.enable');
  if (days) await S('Page.addScriptToEvaluateOnNewDocument', { source: `{ const now = Date.now; Date.now = () => now() + ${days} * 864e5; }` });
  await S('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile });
  return {
    asked,
    async go(url) {
      await S('Page.navigate', { url });
      for (let i = 0; i < 40; i++) { await sleep(250); try { if (await this.eval(`document.readyState === 'complete' && !!document.querySelector('header.scix-header')`)) break; } catch { /* まだ */ } }
      for (let i = 0; i < 20; i++) { await sleep(200); if (await this.eval(`!!document.querySelector('section.ear') || (!!document.querySelector('script[src="/earn-road.js"]') && performance.now() > 4000)`)) break; }
      await sleep(300);
    },
    async eval(expr) { const r = await S('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ' ' + (r.exceptionDetails.exception?.description || '')); return r.result.value; },
    async close() { onEvent.delete(sessionId); try { await send('Target.closeTarget', { targetId }); } catch { /* 閉じ済み */ } }
  };
}

let pass = 0; const fails = [];
const ok = (name, cond, extra = '') => { if (cond) pass++; else { fails.push(name + ' ' + extra); console.log('FAIL', name, extra); } };
// 「この話題に近い入口」の箱（目印 scix-entrances）が見えているか
const ENT = `(() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_COMMENT); let n; while ((n = w.nextNode())) if (/scix-entrances:begin/.test(n.nodeValue)) { const b = n.nextElementSibling; return !!b && b.getClientRects().length > 0; } return null; })()`;
const STATE = `(() => {
  const e = document.querySelector('section.ear');
  const o = { n: document.querySelectorAll('section.ear').length, loaded: !!document.querySelector('script[src="/earn-road.js"]'), scrollW: document.documentElement.scrollWidth, W: innerWidth,
    flmk: [...document.querySelectorAll('.fl-mk')].map((x) => (x.getClientRects().length ? 'shown' : 'none')) };
  if (!e) return o;
  const prev = e.previousElementSibling, next = e.nextElementSibling;
  Object.assign(o, { area: e.getAttribute('data-area'), placement: e.getAttribute('data-placement'), head: e.querySelector('.ear-h').textContent, lead: [...e.querySelectorAll('.ear-lead')].map((x) => x.textContent).join('|'),
    chips: [...e.querySelectorAll(':scope > .ear-chips button.ear-c')].map((b) => b.textContent + (b.getAttribute('aria-pressed') === 'true' ? '*' : '')),
    ids: [...e.querySelectorAll('article.sc')].map((a) => a.getAttribute('data-id')), hrefs: [...e.querySelectorAll('article.sc a')].map((a) => a.getAttribute('href')),
    go: e.querySelectorAll('a.ear-go').length === 1 ? e.querySelector('a.ear-go').textContent : '', goHref: e.querySelector('a.ear-go') ? e.querySelector('a.ear-go').getAttribute('href') : '',
    reg: e.querySelector('.ear-reg') ? e.querySelector('.ear-reg').textContent : '', regHref: e.querySelector('.ear-reg a') ? e.querySelector('.ear-reg a').getAttribute('href') : '',
    regShown: e.querySelector('.ear-reg') ? getComputedStyle(e.querySelector('.ear-reg')).display !== 'none' : false,
    none: e.querySelector('.ear-none') ? e.querySelector('.ear-none').textContent : '', near: [...e.querySelectorAll('.ear-none button.ear-c')].map((b) => b.textContent),
    text: e.textContent, links: e.querySelectorAll('a').length,
    ja: /[\\u3040-\\u30ff\\u3400-\\u9fff]/.test(e.textContent + [...e.querySelectorAll('[alt],[title],[aria-label]')].map((x) => (x.getAttribute('alt') || '') + (x.getAttribute('title') || '') + (x.getAttribute('aria-label') || '')).join('')),
    price: /[0-9]\\s*(億|万)?円|税抜|税込|指値|JPY|¥|日元/.test(e.textContent),
    afterArt: !!prev && prev.matches('.article-body') && !!prev.querySelector('div.author-box'), prevMore: !!prev && prev.id === 'more',
    nextHidden: !!next && (next.matches('section.fl-end') || !!next.querySelector('a[href^="https://dealroom.scix.co.jp"]')) && getComputedStyle(next).display === 'none',
    nextSame: !!next && (next.matches('section.fl-end') || !!next.querySelector('a[href^="https://dealroom.scix.co.jp"]:not([href*="land="])')), nextShown: !!next && next.getClientRects().length > 0,
    entrances: ${ENT} });
  return o;
})()`;

const colSlugs = fs.readdirSync(ROOT).filter((f) => /^column-bess-earnings(-[a-z]+)?\.html$/.test(f)).map((f) => f.slice(0, -5)).sort();
const ALL_ZH = ['全国', '北海道', '东北', '东京', '中部', '北陆', '关西', '中国', '四国', '九州'];
const ALL = { ja: ['全国', ...AREA_JA], en: ['All Japan', 'Hokkaido', 'Tohoku', 'Tokyo', 'Chubu', 'Hokuriku', 'Kansai', 'Chugoku', 'Shikoku', 'Kyushu'], zh: ALL_ZH };
const chipsWant = (lang, data, on) => ALL[lang].map((nm, k) => nm + N(DATA[data], lang === 'ja' ? 'ja' : 'en', k - 1) + (k - 1 === on ? '*' : ''));

// 制度・税・工事のコラム10本（2026-12-24）と COLUMN 60（2026-12-25）・管区ごとの需給調整市場の値段（2026-12-29）＝header.js の AREA_COL
const AREA_COLS = ['column-noise', 'column-tax', 'column-cubicle-transformer', 'column-construction-cost', 'column-capacity-market', 'column-eprx', 'column-cubicle-transformer-cubicle', 'column-contract-flow', 'column-om', 'column-study-reply', 'column-price-by-area', 'column-area-data'];
// ---- 1. 出す頁の決め（header.js の 7i）と、出さない頁 ----
if (mine()) {
  const p = await page(); await p.go(BASE + '/knowledge');
  const allCols = fs.readdirSync(ROOT).filter((f) => /^column-[a-z0-9-]+\.html$/.test(f)).map((f) => '/' + f.slice(0, -5));
  const got = await p.eval(`(${JSON.stringify(allCols)}).filter((s) => window.SCIX_EARN_PAGE(s, false) === 'col')`);
  ok('出すコラムは COLUMN 56 の8頁と、制度・税・工事の10本・COLUMN 60・管区ごとの市場の値段だけ', JSON.stringify(got.sort()) === JSON.stringify([...colSlugs, ...AREA_COLS].map((s) => '/' + s).sort()) && colSlugs.length === 8 && AREA_COLS.length === 12, JSON.stringify(got));
  ok('土地の持ち主向けの4本には出さない（O16-5）', !got.some((s) => /^\/column-land-(buyback|lease|value|zoning)$/.test(s)), JSON.stringify(got));
  ok('毎朝の頁は日・英だけ（中国語の毎朝の頁は無い）', await p.eval(`window.SCIX_EARN_PAGE('/research/flash', false) === 'flash' && window.SCIX_EARN_PAGE('/research/flash/index', false) === 'flash' && window.SCIX_EARN_PAGE('/research/flash', true) === '' && window.SCIX_EARN_PAGE('/research', false) === '' && window.SCIX_EARN_PAGE('/research/2026-12', false) === ''`));
  await p.close();
}
for (const url of ['/', '/en', '/zh', '/knowledge', '/research', '/column-bess-insurance', '/en/column-aggregators', '/zh-column-aggregators', '/research/' + fs.readdirSync(path.join(ROOT, 'research')).filter((d) => /^\d{4}-\d{2}$/.test(d)).slice(-1)[0]]) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url); const s = await p.eval(STATE);
  ok(`[${url}] 帯を出さない・部品も読まない`, s.n === 0 && !s.loaded, JSON.stringify(s));
  await p.close();
}

// ---- 1b. 話題の帯（コラムの本文の箱の後ろ・日・英・中） ----
const TAX_SLUGS = ['', '-timing', '-threshold', '-entity', '-holding', '-choice', '-subsidy', '-prefecture', '-town', '-company'].map((x) => 'column-bess-tax-basics' + x);   // 税の連載 COLUMN 57 の10頁
const TOPICS = { 'column-jcstar': 'jcstar', 'column-jcstar-2027': 'jcstar', 'column-jcstar-2027-list': 'jcstar', 'column-jcstar-2027-existing': 'jcstar', 'column-jcstar-2027-nationality': 'jcstar', 'column-balancing-market': 'balancing',
  ...Object.fromEntries(TAX_SLUGS.map((x) => [x, 'tax'])) };
const TWANT = { jcstar: [['TP-4', 'TP-6', 'TP-10'], 7], balancing: [['TP-6', 'TP-11'], 3], tax: [TAX_IDS, TAX_N] };   // 話題 → [カード3枚, 見出しと主のボタンの件数]
const TSTATE = `(() => { const e = document.querySelector('section.ear'); const o = { n: document.querySelectorAll('section.ear').length, W: innerWidth, sw: document.documentElement.scrollWidth };
  o.top = !!document.querySelector('p.scix-entry[data-scix-entry="top"]'); o.ent = ${ENT};
  const ctas = [...document.querySelectorAll('body > div, main > div')].filter((x) => { let q = x.previousSibling; while (q && q.nodeType === 3) q = q.previousSibling; return q && q.nodeType === 8 && /scix-column-cta/.test(q.nodeValue); }); o.ctaShown = ctas.length ? ctas.some((x) => x.getClientRects().length > 0) : null;
  if (!e) return o; const prev = e.previousElementSibling, au = [...document.querySelectorAll('div.author-box')].pop(), r = e.getBoundingClientRect();
  return Object.assign(o, { place: e.getAttribute('data-placement'), topic: e.getAttribute('data-topic'), after: prev === au || (prev.matches('.article-body') && prev.contains(au)), l: Math.round(r.left), r: Math.round(r.right),
    ids: [...e.querySelectorAll('article.sc')].map((a) => a.getAttribute('data-id')), head: e.querySelector('.ear-h').textContent, lead: e.querySelector('.ear-lead').textContent, chips: e.querySelectorAll('button').length,
    go: e.querySelector('a.ear-go').textContent, href: e.querySelector('a.ear-go').getAttribute('href'), gos: e.querySelectorAll('a.ear-go').length, ja: /[\\u3040-\\u30ff]/.test(e.textContent), price: /[0-9]\\s*(億|万)?円|税抜|税込|JPY|¥/.test(e.textContent) }); })()`;
for (const [slug, topic] of Object.entries(TOPICS)) for (const lang of ['ja', 'en', 'zh']) {
  if (!mine()) continue;
  const url = { ja: '/', en: '/en/', zh: '/zh-' }[lang] + slug, mob = slug === 'column-jcstar' || topic === 'balancing' || slug === 'column-bess-tax-basics';
  for (const size of mob ? [{}, { w: 375, h: 812, mobile: true }] : [{}]) {
    const p = await page({ cards: 'topic', ...size }); await p.go(BASE + url); const s = await p.eval(TSTATE); const at = `[話題 ${url} ${size.w || 1280}] `;
    const [want, n] = TWANT[topic];   // 限定（TP-9）と材料のそろわない物（TP-12）は件数だけに入る・低圧・段の無い物・売却済みは入らない（tax は渡し方だけで数える＝低圧・段の無い物も入る）
    ok(at + '帯が1つ・本文の箱の後ろ・印は topic-band・すぐ後ろの同じ案内の箱は隠す・近い入口の箱は残る・題のすぐ下に案内が無い', s.n === 1 && s.place === 'topic-band' && s.topic === topic && s.after && s.ctaShown !== true && s.ent !== false && !s.top, JSON.stringify(s));
    ok(at + 'カードは話に合う段の物だけ（写真を先に）・件数', JSON.stringify(s.ids) === JSON.stringify(want) && s.head.includes(String(n)) && s.chips === 0, JSON.stringify([s.ids, s.head]));
    const en = lang !== 'ja' ? '/en' : '';
    // 主のボタンは、見出しの N件の一覧へ（2026-12-18: jcstar は全国の一覧 → 一覧を「保証金 支払済から後ろ」で絞った住所 ?stage=deposit・言葉は見出しと同じ件数）。balancing は前のまま
    const TGO = { jcstar: { ja: `保証金まで支払済みの案件を見る（${n}件）→`, en: `See the ${n} projects with the deposit paid →`, zh: `查看保证金已支付的项目（${n}个）→` },
      balancing: { ja: `参加済みの案件を見る（${n}件）→`, en: `See the plants in the market (${n}) →`, zh: `查看已参与市场的项目（${n}个）→` },
      tax: { ja: `完成渡しの案件を見る（${n}件）→`, en: `See the ${n} projects sold on completion →`, zh: `查看完工交付的项目（${n}个）→` } };
    const THREF = { jcstar: (en || '/') + '?stage=deposit', balancing: en + '/catalog/stage/market', tax: en + '/catalog/type/completed' };
    ok(at + '主のボタンは1つ・行き先は見出しの件数の一覧', s.gos === 1 && s.href === 'https://dealroom.scix.co.jp' + THREF[topic], JSON.stringify([s.go, s.href]));
    ok(at + '主のボタンの言葉は見出しと同じ件数', s.go === TGO[topic][lang] && s.head.includes(String(n)), JSON.stringify([s.go, s.head]));
    if (size.w) {
      const b = await p.eval(`(() => { const a = document.querySelector('section.ear a.ear-go'), lh = parseFloat(getComputedStyle(a).lineHeight), cs = getComputedStyle(a); return { lines: Math.round((a.getBoundingClientRect().height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom)) / lh), parts: [...a.querySelectorAll('.ear-hp')].map((x) => x.getClientRects().length) }; })()`);
      ok(at + '携帯の幅のボタンは2行まで（塊の途中で折れない）', b.lines <= 2 && b.parts.every((k) => k === 1), JSON.stringify(b));
      if (topic === 'tax') {
        const h = await p.eval(`(() => { const e = document.querySelector('section.ear .ear-h'); return { lines: Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight)), parts: [...e.querySelectorAll('.ear-hp')].map((x) => Math.round(x.getBoundingClientRect().height / parseFloat(getComputedStyle(x).lineHeight))) }; })()`);
        ok(at + '携帯の幅の見出しは2行まで（日本語と中国語は、塊の途中で折れない）', h.lines <= 2 && h.parts.length === (lang === 'en' ? 0 : 2) && h.parts.every((k) => k === 1), JSON.stringify(h));
      }
    }
    ok(at + '価格の字が無い・横に広がらない', !s.price && s.sw <= s.W && s.l >= 0 && s.r <= s.W, JSON.stringify(s));
    if (lang === 'en') ok(at + '日本語の字が無い', !s.ja, s.head + s.lead);
    if (topic === 'tax') {
      // 税の帯の言葉（2026-12-23）: 「この案件で税制が使える」と読める字を出さない・税の期限に見える年月を書かない（本文の期限は国の確認の2029年3月31日と、確認から5年）・国の確認が先に要る事と、動いている物は対象外の事を書く
      const TXT = { ja: [/税理士さん/, /受け取る前に国の確認/, /動いている蓄電所は、対象外/], en: [/tax accountant/, /government confirmation before you take delivery/, /already operating do not qualify/], zh: [/税理士/, /接收设备之前获得国家的确认/, /已经在运行的储能电站，不属于对象/] };
      ok(at + '前置き: 値段と時期・国の確認が先・動いている物は対象外', TXT[lang].every((r) => r.test(s.lead)), s.lead);
      ok(at + '「税制が使える」と読める字・税の期限に見える年月が無い', !/使えます|受けられます|対象になります|償却できます|節税|20\d\d年|20\d\d/.test(s.head + s.lead + s.go) && !/\b(?:eligible|qualif(?:y|ies) for|you can (?:use|claim|write off))\b/i.test(s.head + s.lead + s.go) && !/可以使用|能享受|符合条件|可享/.test(s.head + s.lead + s.go), s.head + s.lead + s.go);
      const run = await p.eval(`[...document.querySelectorAll('section.ear article.sc .sc-spec')].map((x) => x.textContent)`);
      ok(at + 'カードの3枚はどれも、これから動く物（「運転中」を出さない・時期が出る）', run.length === 3 && run.every((t) => !/運転中|Operating|运行中/.test(t) && /20\d\d/.test(t)), JSON.stringify(run));
    }
    await p.close();
  }
}
if (mine()) {
  // 税の帯に出せる物（これから動く・時期が分かる・4か月より先）が無い時は、数える物があっても帯を出さない
  const p = await page({ cards: 'taxnone' }); await p.go(BASE + '/column-bess-tax-basics'); await sleep(600); const s = await p.eval(TSTATE);
  ok('[話題 tax 出せるカードが無い] 帯を出さず、終わりの案内の箱が残る', s.n === 0 && s.ctaShown === true, JSON.stringify(s));
  await p.close();
}
for (const cards of ['empty', 'fail']) {
  if (!mine()) continue;
  const p = await page({ cards }); await p.go(BASE + '/column-jcstar'); await sleep(600); const s = await p.eval(TSTATE);
  ok(`[話題 ${cards}] 合う案件が無い・口が読めない時は何も出さず、終わりの案内の箱が残る`, s.n === 0 && s.ctaShown === true, JSON.stringify(s));
  await p.close();
}
if (mine()) {
  const p = await page({ cards: 'topic' }); await p.go(BASE + '/column-jcstar');
  const r = await p.eval(`(() => { window.__ev = []; window.gtag = function (a, b, c) { if (b === 'market_click') window.__ev.push(c); }; document.addEventListener('click', (e) => { if (e.target.closest && e.target.closest('a')) e.preventDefault(); });
    for (const a of [document.querySelector('section.ear article a'), document.querySelector('section.ear a.ear-go'), document.querySelector('section.ear .ear-reg a')]) { a.dispatchEvent(new MouseEvent('mousedown', { bubbles: true })); a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); }
    return window.__ev.map((e) => e.placement + ':' + e.src_mark); })()`);
  ok('[話題] GA4 market_click は placement=topic-band・印は頁の印', r.length === 3 && r.every((x) => x === 'topic-band:col-jcstar'), JSON.stringify(r));
  const g = await p.eval(`({ href: document.querySelector('section.ear a.ear-go').href, link: window.__ev.map((e) => e.link_path) })`);
  ok('[話題 jcstar] 押すと、絞り込みの印を残したまま出所の印が付く（?stage=deposit&src=…）・link_path は今の決まりのまま', g.href === 'https://dealroom.scix.co.jp/?stage=deposit&src=col-jcstar' && JSON.stringify(g.link) === JSON.stringify(['/deal', '/', '/register']), JSON.stringify(g));
  const only = await p.eval(`(${JSON.stringify(fs.readdirSync(ROOT).filter((f) => /^column-[a-z0-9-]+\.html$/.test(f)).map((f) => '/' + f.slice(0, -5)))}).filter((x) => window.SCIX_EARN_PAGE(x, false) === 'topic')`);
  ok('[話題] 出すコラムは決めた16本だけ', JSON.stringify(only.sort()) === JSON.stringify(Object.keys(TOPICS).map((x) => '/' + x).sort()) && only.length === 16, JSON.stringify(only));
  await p.close();
}
if (mine()) {
  // 税の連載（2026-12-23）: 倉に在る税の頁の全部（日・英・中）に出る＝頁を足して header.js の TOPIC_COL に足し忘れると落ちる
  const on = (re) => fs.readdirSync(ROOT).filter((f) => re.test(f)), enOn = fs.readdirSync(path.join(ROOT, 'en')).filter((f) => /^column-bess-tax-[a-z0-9-]+\.html$/.test(f));
  const want = JSON.stringify(TAX_SLUGS.slice().sort()), strip = (list, k) => JSON.stringify(list.map((f) => f.slice(k, -5)).sort());
  ok('[話題 tax] 倉の税の頁は、日・英・中とも決めた10頁', strip(on(/^column-bess-tax-[a-z0-9-]+\.html$/), 0) === want && strip(enOn, 0) === want && strip(on(/^zh-column-bess-tax-[a-z0-9-]+\.html$/), 3) === want, strip(on(/^(zh-)?column-bess-tax-/), 0));
  for (const [url, mark] of [['/column-bess-tax-basics', 'col-bess-tax-basics'], ['/en/column-bess-tax-basics-prefecture', 'col-bess-tax-basics-prefecture-en'], ['/zh-column-bess-tax-basics-timing', 'col-bess-tax-basics-timing-zh']]) {
    const p = await page({ cards: 'topic' }); await p.go(BASE + url);
    const r = await p.eval(`(() => { window.__ev = []; window.gtag = function (a, b, c) { if (b === 'market_click') window.__ev.push(c); }; document.addEventListener('click', (e) => { if (e.target.closest && e.target.closest('a')) e.preventDefault(); });
      const a = document.querySelector('section.ear a.ear-go'); if (!a) return { href: '', ev: [] }; a.dispatchEvent(new MouseEvent('mousedown', { bubbles: true })); a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
      return { href: a.href, ev: window.__ev.map((e) => e.placement + ' ' + e.src_mark + ' ' + e.link_path) }; })()`);
    const en = url[1] === 'c' ? '' : '/en';
    ok(`[話題 tax ${url}] 押すと、どの頁から来たかの印が付く（placement=topic-band・src=${mark}）`, r.href === `https://dealroom.scix.co.jp${en}/catalog/type/completed?src=${mark}` && JSON.stringify(r.ev) === JSON.stringify([`topic-band ${mark} ${en}/catalog/type/completed`]), JSON.stringify(r));
    await p.close();
  }
}

const SLUG = ['hokkaido', 'tohoku', 'tokyo', 'chubu', 'hokuriku', 'kansai', 'chugoku', 'shikoku', 'kyushu'];
// ---- 2. 出す頁: 差す所と中身（日・英・中のコラム8頁、日・英の毎朝の頁） ----
const PAGES = [];
// すぐ後ろの箱が、帯に無い中身（お問い合わせだけ・民家までの距離で絞る一覧）の頁＝箱を残す
const KEEP_CTA = new Set(['/column-noise', '/column-construction-cost', '/en/column-construction-cost', '/zh-column-construction-cost', '/column-contract-flow', '/column-om']);
for (const s of [...colSlugs, ...AREA_COLS]) PAGES.push(['/' + s, 'ja', 'col', s], ['/en/' + s, 'en', 'col', s], ['/zh-' + s, 'zh', 'col', s]);
PAGES.push(['/research/flash', 'ja', 'flash', ''], ['/en/research/flash', 'en', 'flash', '']);
const HEAD = { ja: (a, n) => `${a}で、いま売りに出ている蓄電所（${n}件）`, en: (a, n) => `Battery storage projects for sale in ${a} (${n})`, zh: (a, n) => `${a}区域正在出售的储能电站（${n}个）` };
const HEAD_ALL = { ja: (n) => `全国で、いま売りに出ている蓄電所（${n}件）`, en: (n) => `Battery storage projects for sale in Japan (${n})`, zh: (n) => `日本全国正在出售的储能电站（${n}个）` };
// 式の頁（図9・#f56-math）の全国の時だけの見出しと説明（2026-12-24）
const FORMULA = 'column-bess-earnings-skill';
const HEAD_SAME = { ja: 'この計算と同じ大きさの蓄電所が、いま売りに出ています', en: 'Battery storage projects for sale, the same size as in this calculation', zh: '与本页计算规模相同的储能电站，正在出售' };
const LEAD_SAME = { ja: (run) => `出力2MW・容量8MWh 前後の案件です。${run ? 'もう動いている蓄電所から並べています。' : ''}D の式に入れる「買う値段」は、案件ごとに違います。`,
  en: (run) => `These projects are about 2MW and 8MWh. ${run ? 'Plants already operating come first. ' : ''}The purchase price in formula D differs from project to project.`,
  zh: (run) => `这些项目的功率约2MW、容量约8MWh。${run ? '已在运行的电站排在前面。' : ''}公式 D 中的“购买价格”，每个项目都不同。` };
const GO_ALL = { ja: (n) => `全国の案件を見る（${n}件）→`, en: (n) => `See all ${n} projects →`, zh: (n) => `查看全部项目（${n}个）→` };
const REG = { ja: 'https://dealroom.scix.co.jp/register', en: 'https://dealroom.scix.co.jp/en/register', zh: 'https://dealroom.scix.co.jp/en/register' };
for (const [url, lang, kind, slug] of PAGES) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url); const s = await p.eval(STATE); const at = `[${url}] `;
  const dl = lang === 'ja' ? 'ja' : 'en';
  // 図2（-areas）は北海道が押されている。図（-day）はいちばん新しい日にいちばん多い管区＝日ごとに替わるので、図の板で押されている札を読む
  const on = slug === 'column-bess-earnings-areas' ? 0 : slug === 'column-bess-earnings-day' ? await p.eval(`+document.querySelector('#f56-day').getAttribute('data-a')`) : -1;
  if (slug === 'column-bess-earnings-day') ok(at + '図に管区が1つ出ている', on >= 0 && on < 9, String(on));
  const fx = slug === FORMULA;   // 式の頁だけは、計算と同じ大きさの案件（くわしくは 2b）
  ok(at + '帯が1つ・印は earn-area', s.n === 1 && s.placement === 'earn-area', JSON.stringify(s));
  ok(at + (kind === 'col' ? '本文の箱の後ろ・すぐ後ろの同じ案内の箱は隠す・近い入口の箱は残る（売上ラボの頁は、案件への案内がこの1つだけ）' : '「くわしく見る」の後ろ・文字の案内は隠す'), kind === 'col' ? (s.afterArt && (KEEP_CTA.has(url) ? !s.nextSame && s.nextShown : s.nextHidden) && (s.entrances === true) === !/column-bess-earnings/.test(url)) : (s.prevMore && s.nextHidden && JSON.stringify(s.flmk) === '["none"]'), JSON.stringify(s));
  ok(at + '管区の札は全国＋9管区（決まった順・件数・選んだ札）', JSON.stringify(s.chips) === JSON.stringify(chipsWant(lang, 'normal', on)), JSON.stringify(s.chips));
  ok(at + '口はこの帯の分を1回だけ・' + (dl === 'en' ? '英語の答え' : '日本語の答え'), JSON.stringify(p.asked) === JSON.stringify([dl]), JSON.stringify(p.asked));
  if (on < 0) {
    // 全国: この作り物には建っている物が無い＝写真のある物を先に・新しく売りに出た順で、同じ管区は1枚まで（建っている物の選び方は 2c）。式の頁は口の並び（この作り物は全部が2MW・8MWh）。限定・名前なし・売却済み・形の違う物・（英語は）英語の名前の無い物は使わない
    const want = DATA.normal[dl].cards.map((c, i) => ({ c, i })).filter(({ c }) => c.ready === 1 && !c.sold && !c.locked && c.name && /^TS-\d+$/.test(c.id) && !(lang === 'en' && /[\u3040-\u30ff\u3400-\u9fff]/.test(c.name)) && !(lang === 'zh' && /[\u3040-\u30ff]/.test(c.name)))
      .sort((a, b) => ((a.c.img ? 0 : 1) - (b.c.img ? 0 : 1)) || (fx ? 0 : a.c.firstSeen < b.c.firstSeen ? 1 : a.c.firstSeen > b.c.firstSeen ? -1 : 0) || a.i - b.i).filter(({ c }, k, r) => fx || r.findIndex((x) => x.c.area === c.area) === k).slice(0, 3).map(({ c }) => c.id);
    ok(at + (fx ? '式の頁の3枚（写真を先に・口の並び・使わない物は外す）' : '全国の3枚（写真を先に・新しい順・同じ管区は1枚まで・使わない物は外す）'), JSON.stringify(s.ids) === JSON.stringify(want), JSON.stringify(s.ids) + ' want ' + JSON.stringify(want));
    ok(at + (fx ? '式の頁の見出しと説明（動いている物が無い時は、並べ方の文を書かない）' : '全国の見出しは、管区の見出しと同じ形（件数は札・主のボタンと同じ）・説明の段は無い'), fx ? s.head === HEAD_SAME[lang] && s.lead === LEAD_SAME[lang](false) : s.head === HEAD_ALL[lang](N(DATA.normal, dl, -1)) && s.lead === '', s.head + ' / ' + s.lead);
    ok(at + '主のボタン1つは全国の一覧へ', s.go === GO_ALL[lang](N(DATA.normal, dl, -1)) && s.goHref === 'https://dealroom.scix.co.jp' + (dl === 'en' ? '/en' : '/'), s.go + ' ' + s.goHref);
  } else {
    ok(at + '見出しは図の管区と件数・説明の段は無い', s.head === HEAD[lang](ALL[lang][on + 1], N(DATA.normal, dl, on)) && s.lead === '', s.head + ' / ' + s.lead);
    ok(at + 'その管区のカード（3枚まで）・主のボタンはその管区の入口', s.area === SLUG[on] && s.ids.length === Math.min(3, N(DATA.normal, dl, on)) && s.goHref === 'https://dealroom.scix.co.jp' + (dl === 'en' ? '/en' : '') + (on === 0 ? '/catalog/pref/hokkaido' : '/catalog/area/' + SLUG[on]) && s.go.indexOf(String(N(DATA.normal, dl, on))) >= 0, JSON.stringify(s));
  }
  ok(at + 'カードの行き先は /deal?id=…' + (dl === 'en' ? '&lang=en' : ''), s.hrefs.length === s.ids.length && s.hrefs.every((h) => new RegExp('^https://dealroom\\.scix\\.co\\.jp/deal\\?id=TS-\\d+' + (dl === 'en' ? '&lang=en' : '') + '$').test(h)), JSON.stringify(s.hrefs));
  ok(at + '登録の一言とリンク', s.regShown && s.regHref === REG[lang] && s.links === s.ids.length + 2, JSON.stringify([s.reg, s.regHref, s.links]));
  ok(at + '価格の字が無い', !s.price, s.text.slice(0, 200));
  if (lang === 'en') ok(at + '帯の中に日本語の字が無い', !s.ja, s.text.slice(0, 300));
  if (lang === 'zh') ok(at + '中国語の言葉', /查看|免费注册/.test(s.text) && !/[ぁ-ん]/.test(s.text.replace(/試験の案件\d+|試験県|試験市/g, '')), s.text.slice(0, 300));
  await p.close();
}

// ---- 2b. 式の頁（/column-bess-earnings-skill）の全国: 計算と同じ大きさの案件を、もう動いている物から（2026-12-24） ----
for (const [url, lang] of [['/' + FORMULA, 'ja'], ['/en/' + FORMULA, 'en'], ['/zh-' + FORMULA, 'zh']]) {
  if (!mine()) continue;
  const dl = lang === 'ja' ? 'ja' : 'en', at = `[${url} 大きさ] `;
  const p = await page({ cards: 'size' }); await p.go(BASE + url); let s = await p.eval(STATE);
  const all = (x) => x.area === 'all' && x.head === HEAD_SAME[lang] && x.lead === LEAD_SAME[lang](true) && JSON.stringify(x.ids) === JSON.stringify(['SZ-2', 'SZ-3', 'SZ-16']);
  ok(at + '1.9〜2MW・7.5〜8.7MWh（境目を含む）だけを、もう動いている物から（その中では実物の写真の物が先・航空写真は後）。大きさの違う物・そろわない物・売却済み・限定は出さない', all(s), JSON.stringify([s.area, s.head, s.lead, s.ids]));
  ok(at + '印は earn-area・管区の札は件数つきのまま・主のボタンは全国の一覧（件数は札と同じ）・リンクはカード＋2', s.placement === 'earn-area' && JSON.stringify(s.chips) === JSON.stringify(chipsWant(lang, 'size', -1)) && s.go === GO_ALL[lang](N(DATA.size, dl, -1)) && s.links === 5, JSON.stringify([s.placement, s.chips, s.go, s.links]));
  ok(at + '価格の字が無い・元が取れる年数や稼ぎで案件をすすめない', !s.price && !/元が取れ|稼|利回り|収益|もうか|payback|earn back|profit|yield|return|收回成本|收益|回报/i.test(s.head + s.lead), s.head + s.lead);
  s = await after(p, `document.querySelector('section.ear button.ear-c[data-a="2"]').click()`);
  ok(at + '管区を選ぶと、ほかの頁と同じ形（見出しと件数・説明の段は無い・その管区の案件）', s.area === 'tokyo' && s.head === HEAD[lang](ALL[lang][3], N(DATA.size, dl, 2)) && s.lead === '' && JSON.stringify(s.ids) === JSON.stringify(['SZ-14', 'SZ-15']), JSON.stringify([s.area, s.head, s.lead, s.ids]));
  s = await after(p, `document.querySelector('section.ear button.ear-c[data-a="-1"]').click()`);
  ok(at + '全国に戻すと、また同じ大きさの案件', all(s), JSON.stringify([s.area, s.head, s.lead, s.ids]));
  await p.close();
  const f = await page({ cards: 'sizefew' }); await f.go(BASE + url); s = await f.eval(STATE);
  ok(at + '同じ大きさの出せる案件が3件に満たない時は、ほかの頁と同じ形（建っている物の先頭＋新着・見出しに件数）', s.head === HEAD_ALL[lang](N(DATA.sizefew, dl, -1)) && s.lead === '' && JSON.stringify(s.ids) === JSON.stringify(['SZ-2', 'SZ-15', 'SZ-3']), JSON.stringify([s.head, s.lead, s.ids]));
  await f.close();
  const m = await page({ w: 375, h: 812, mobile: true, cards: 'size' }); await m.go(BASE + url);
  const r = await m.eval(`(() => { const h = document.querySelector('section.ear .ear-h'); return { lines: Math.round(h.getBoundingClientRect().height / parseFloat(getComputedStyle(h).lineHeight)), parts: [...h.querySelectorAll('.ear-hp')].map((x) => x.getClientRects().length), sw: document.documentElement.scrollWidth, W: innerWidth, lead: document.querySelector('section.ear .ear-lead').scrollWidth <= document.querySelector('section.ear .ear-lead').clientWidth }; })()`);
  ok(at + '375px: 見出しは2行まで・塊の途中で折れない・横に広がらない', r.lines <= 2 && r.parts.every((k) => k === 1) && r.sw <= r.W && r.lead, JSON.stringify(r));
  await m.close();
}
for (const [url, lang] of [['/column-bess-earnings', 'ja'], ['/en/column-bess-earnings-markets', 'en'], ['/zh-column-bess-earnings-sources', 'zh']]) {
  if (!mine()) continue;
  const p = await page({ cards: 'size' }); await p.go(BASE + url); const s = await p.eval(STATE);
  ok(`[${url} 大きさ] 式の頁でない頁は、大きさで選ばない今の形のまま（2c）・説明の段は無い`, s.head === HEAD_ALL[lang](N(DATA.size, lang === 'ja' ? 'ja' : 'en', -1)) && s.lead === '' && JSON.stringify(s.ids) === JSON.stringify(['SZ-2', 'SZ-15', 'SZ-14']), JSON.stringify([s.head, s.lead, s.ids]));
  await p.close();
}
// ---- 2c. 全国の3枚（2026-12-29）: 1枚目＝実物の写真で建っている物の先頭（口の並び）・2枚目＝別の管区の同じ物を日替わり・3枚目＝また別の管区の、いちばん新しい物 ----
for (const [url, lang] of [['/column-bess-earnings', 'ja'], ['/en/column-bess-earnings', 'en'], ['/zh-column-bess-earnings', 'zh'], ['/research/flash', 'ja'], ['/column-noise', 'ja'], ['/en/column-area-data', 'en']]) {
  if (!mine()) continue;
  for (const days of [0, 1]) {
    const p = await page({ cards: 'mix', days }); await p.go(BASE + url); const s = await p.eval(STATE);
    const day = Math.floor((Date.now() + days * 864e5 + 9 * 3600e3) / 864e5) % 2;   // 2枚目の候補は2件（MX-4・MX-5。MX-3 は1枚目と同じ管区）
    const want = day === 0 ? ['MX-2', 'MX-4', 'MX-7'] : ['MX-2', 'MX-5', 'MX-8'];
    ok(`[${url} 全国の3枚・${days}日後] 建っている実物の写真2枚（2枚目は日替わり）＋新着1枚・管区は全部別・見出しに件数`, s.area === 'all' && JSON.stringify(s.ids) === JSON.stringify(want) && s.head === HEAD_ALL[lang](N(DATA.mix, lang === 'ja' ? 'ja' : 'en', -1)), JSON.stringify([s.ids, want, s.head]));
    if (!days) {
      const k = await after(p, `document.querySelector('section.ear button.ear-c[data-a="1"]').click()`);
      ok(`[${url}] 管区を選んだ時の3枚は今のまま（口の並び）`, k.area === 'tohoku' && JSON.stringify(k.ids) === JSON.stringify(['MX-4', 'MX-8']), JSON.stringify(k.ids));
      const b = await after(p, `document.querySelector('section.ear button.ear-c[data-a="-1"]').click()`);
      ok(`[${url}] 全国に戻すと、同じ3枚`, JSON.stringify(b.ids) === JSON.stringify(want), JSON.stringify(b.ids));
    }
    await p.close();
  }
}
if (mine()) {
  // もう動いている物を出さない頁（/column-tax）の全国は、建っている物を先に出さず、新しい順・管区を分ける
  const p = await page({ cards: 'mix' }); await p.go(BASE + '/column-tax'); const s = await p.eval(STATE);
  ok('[/column-tax 全国の3枚] 運転中を出さない・新しい順・同じ管区は1枚まで', JSON.stringify(s.ids) === JSON.stringify(['MX-8', 'MX-7', 'MX-1']), JSON.stringify(s.ids));
  await p.close();
}
if (mine()) {
  // 携帯の幅の見出し（件数つきの全国）: 2行まで・塊の途中で折れない
  for (const [url, lang] of [['/column-bess-earnings', 'ja'], ['/en/column-bess-earnings', 'en'], ['/zh-column-bess-earnings', 'zh']]) {
    const p = await page({ cards: 'mix', w: 375, h: 812, mobile: true }); await p.go(BASE + url);
    const r = await p.eval(`(() => { const h = document.querySelector('section.ear .ear-h'); return { lines: Math.round(h.getBoundingClientRect().height / parseFloat(getComputedStyle(h).lineHeight)), parts: [...h.querySelectorAll('.ear-hp')].map((x) => x.getClientRects().length), n: h.querySelectorAll('.ear-hn').length, sw: document.documentElement.scrollWidth, W: innerWidth }; })()`);
    ok(`[${url} 375px 全国] 見出しは2行まで・件数の字が1つ・横に広がらない`, r.lines <= 2 && r.n === 1 && r.sw <= r.W && (lang === 'en' ? r.parts.length === 1 : r.parts.length === 2 && r.parts.every((k) => k === 1)), JSON.stringify(r));
    await p.close();
  }
}

// ---- 3. 管区を替える ----
const AREA_GO = { ja: (a, n) => `${a}の案件を見る（${n}件）→`, en: (a, n) => `See ${n} project${n === 1 ? '' : 's'} in ${a} →`, zh: (a, n) => `查看${a}区域的项目（${n}个）→` };
async function after(p, js) { await p.eval(js); await sleep(250); return p.eval(STATE); }
for (const [url, lang] of [['/column-bess-earnings', 'ja'], ['/en/column-bess-earnings', 'en'], ['/zh-column-bess-earnings', 'zh']]) {
  if (!mine()) continue;
  const dl = lang === 'ja' ? 'ja' : 'en';
  const p = await page(); await p.go(BASE + url);
  for (const ai of [8, 2, 4]) {   // 九州・東京・北陸（帯の札）
    const s = await after(p, `document.querySelector('section.ear button.ear-c[data-a="${ai}"]').click()`);
    const n = N(DATA.normal, dl, ai), href = 'https://dealroom.scix.co.jp' + (dl === 'en' ? '/en' : '') + '/catalog/area/' + SLUG[ai];
    ok(`[${url}] 帯の札で ${SLUG[ai]}: 見出し・カードはその管区・主のボタンは管区の入口`, s.area === SLUG[ai] && s.go === AREA_GO[lang](ALL[lang][ai + 1], n) && s.goHref === href &&
      s.ids.length === Math.min(3, DATA.normal[dl].cards.filter((c) => c.ready === 1 && c.area === AREA_JA[ai] && !c.locked && c.name && !c.sold && /^TS-/.test(c.id) && !(lang === 'en' && /[ぁ-ん一-龥]/.test(c.name)) && !(lang === 'zh' && /[ぁ-ヿ]/.test(c.name))).length) &&
      s.ids.every((id) => DATA.normal[dl].cards.find((c) => c.id === id).area === AREA_JA[ai]) && s.head === HEAD[lang](ALL[lang][ai + 1], n), JSON.stringify(s));
  }
  // 地図の管区を押す（広い地図の札の箱・多角形）
  let s = await after(p, `document.querySelector('#f56-map .sim-map .sim-a[data-i="5"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`);
  ok(`[${url}] 地図の関西を押すと、帯も関西`, s.area === 'kansai' && s.chips[6].endsWith('*'), JSON.stringify(s.chips));
  s = await after(p, `document.querySelector('#f56-map .sim-map .sim-l[data-i="1"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`);
  ok(`[${url}] 地図の東北の札を押すと、帯も東北`, s.area === 'tohoku', s.area);
  s = await after(p, `document.querySelector('section.ear button.ear-c[data-a="-1"]').click()`);
  ok(`[${url}] 全国の札に戻せる`, s.area === 'all' && s.go === GO_ALL[lang](N(DATA.normal, dl, -1)), s.area + ' ' + s.go);
  await p.close();
}
if (mine()) {
  // 狭い幅の地図の、管区の名前の字を押す
  const p = await page({ w: 390, h: 844, mobile: true }); await p.go(BASE + '/column-bess-earnings');
  const s = await after(p, `(() => { const g = document.querySelector('#f56-map .sim-map .sim-l[data-i="6"]'); g.scrollIntoView({ block: 'center' }); const r = g.querySelector('.v').getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2; document.elementFromPoint(x, y).dispatchEvent(new MouseEvent('click', { bubbles: true, clientX: x, clientY: y })); })()`);
  ok('[/column-bess-earnings 390px] 狭い地図の中国の字を押すと、帯も中国', s.area === 'chugoku', s.area);
  ok('[/column-bess-earnings 390px] 頁が横に広がらない', s.scrollW <= s.W, JSON.stringify([s.scrollW, s.W]));
  await p.close();
}
if (mine()) {
  const p = await page(); await p.go(BASE + '/column-bess-earnings-areas');
  const s = await after(p, `document.querySelectorAll('#f56-year .abs button.ar')[3].click()`);
  ok('[/column-bess-earnings-areas] 図2で中部を押すと、帯も中部', s.area === 'chubu', s.area);
  await p.close();
}
for (const url of ['/research/flash', '/en/research/flash']) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url);
  let s = await after(p, `document.querySelector('.sim-map .sim-a[data-i="8"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`);
  ok(`[${url}] 最初の画面の地図で九州を押すと、帯も九州`, s.area === 'kyushu', s.area);
  s = await after(p, `document.querySelector('.fl-ez-area button[data-area="all"]').click()`);
  ok(`[${url}] 地図の横の「全国」を押すと、帯も全国`, s.area === 'all', s.area);
  await p.close();
}

// ---- 3b. 図（-day＝蓄電所の1日）の管区について行く（2026-12-18）----
// 図は月のデータを読んでから替わる＝帯は「押されている札」の替わりを見る。図の描き直し（月を替える）では、帯の札で選んだ管区を戻さない
const DAY_A = `(() => { const R = document.getElementById('f56-day'), s = R && R.__sim ? R.__sim.state() : null; return s && !R.hasAttribute('aria-busy') && R.getAttribute('data-ready') === '1' ? s.a : -1; })()`;
async function dayIs(p, a) { for (let i = 0; i < 40; i++) { if ((await p.eval(DAY_A)) === a) break; await sleep(150); } await sleep(250); return p.eval(STATE); }
for (const [url, lang] of [['/column-bess-earnings-day', 'ja'], ['/en/column-bess-earnings-day', 'en'], ['/zh-column-bess-earnings-day', 'zh']]) {
  if (!mine()) continue;
  const dl = lang === 'ja' ? 'ja' : 'en';
  const p = await page(); await p.go(BASE + url);
  let first = -1; for (let i = 0; i < 40 && first < 0; i++) { first = await p.eval(DAY_A); if (first < 0) await sleep(150); }
  let s = await dayIs(p, first);
  ok(`[${url}] 最初は図に出ている管区（いちばん新しい日にいちばん多い管区・見出しに件数）`, first >= 0 && s.area === SLUG[first] && s.head === HEAD[lang](ALL[lang][first + 1], N(DATA.normal, dl, first)) && (first === 0 ? /catalog\/pref\/hokkaido$/ : new RegExp('catalog/area/' + SLUG[first] + '$')).test(s.goHref), JSON.stringify([first, s.area, s.head, s.goHref]));
  await p.eval(`document.querySelector('#f56-day .sim-map .sim-a[data-i="3"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`);
  s = await dayIs(p, 3);
  ok(`[${url}] 図の地図で中部を押すと、帯も中部`, s.area === 'chubu', s.area);
  await p.eval(`(() => { document.querySelector('#f56-day .sim-map .sim-a[data-i="5"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); })()`);
  s = await dayIs(p, 5);
  ok(`[${url}] 図の地図で関西を押すと、帯も関西`, s.area === 'kansai' && s.head === HEAD[lang](ALL[lang][6], N(DATA.normal, dl, 5)) && /catalog\/area\/kansai$/.test(s.goHref) && s.go === AREA_GO[lang](ALL[lang][6], N(DATA.normal, dl, 5)), JSON.stringify([s.area, s.head, s.go, s.goHref]));
  s = await after(p, `document.querySelector('section.ear button.ear-c[data-a="8"]').click()`);
  ok(`[${url}] 帯の札で九州（図は関西のまま）`, s.area === 'kyushu' && (await p.eval(DAY_A)) === 5, s.area);
  await p.eval(`document.querySelector('#f56-day .dy-m .sim-prev').click()`);   // 前の月へ（図が描き直され、押されている札は関西のまま書き直される）
  for (let i = 0; i < 40; i++) { await sleep(150); if ((await p.eval(DAY_A)) === 5) break; }
  await sleep(300); s = await p.eval(STATE);
  ok(`[${url}] 図の月を替えても、帯の札で選んだ九州のまま`, s.area === 'kyushu', s.area);
  await p.eval(`(() => { try { sessionStorage.removeItem('scix-earn-area'); sessionStorage.removeItem('scix-sim-ym'); } catch (e) {} })()`);   // 図が覚えた管区を、ほかの試験に残さない
  await p.close();
}
if (mine()) {
  // 住所の ?a=（図の印）で九州を開く＝図が遅れて替わっても、帯は九州
  const p = await page(); await p.go(BASE + '/column-bess-earnings-day?a=kyushu');
  const s = await dayIs(p, 8);
  ok('[/column-bess-earnings-day?a=kyushu] 図が九州で開けば、帯も九州', s.area === 'kyushu', s.area);
  await p.close();
}

// ---- 3c. 毎朝の頁: 「ひと目で」の図の枠・「くわしく見る」の中の札でも替わる。住所の印 ?area= で開けば最初からその管区（2026-12-18）----
for (const [url, lang] of [['/research/flash', 'ja'], ['/en/research/flash', 'en']]) {
  if (!mine()) continue;
  const dl = lang === 'ja' ? 'ja' : 'en';
  const p = await page(); await p.go(BASE + url);
  await p.eval(`document.getElementById('more').open = true; document.querySelectorAll('.fl-tp').forEach((x) => { x.removeAttribute('name'); x.open = true; })`); await sleep(500);
  let s = await after(p, `document.querySelector('#ez-chart [data-area="tokyo"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`);
  ok(`[${url}] 「くわしく見る」の9つの管区の図で東京の枠を押すと、帯も東京（見出しに件数）`, s.area === 'tokyo' && s.head === HEAD[lang](ALL[lang][3], N(DATA.normal, dl, 2)) && /catalog\/area\/tokyo$/.test(s.goHref), JSON.stringify([s.area, s.head, s.goHref]));
  s = await after(p, `document.querySelector('#ez-chart [data-area="tokyo"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`);
  ok(`[${url}] 同じ枠をもう1度押しても、その管区のまま（売上ラボの地図と同じ・2026-12-28）`, s.area === 'tokyo' && s.head === HEAD[lang](ALL[lang][3], N(DATA.normal, dl, 2)), s.area);
  s = await after(p, `document.querySelector('#fl-top .sim-map [data-i="8"]').dispatchEvent(new MouseEvent('click', { bubbles: true })); document.querySelector('#fl-top .sim-map [data-i="8"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`);
  ok(`[${url}] 最初の画面の地図を2度押しても、その管区のまま`, s.area === 'kyushu', s.area);
  s = await after(p, `document.querySelector('.fl-ez-area [data-area="all"]').click()`);
  ok(`[${url}] 「全国」のボタンで全国に戻り、帯も全国`, s.area === 'all' && s.head === HEAD_ALL[lang](N(DATA.normal, dl, -1)), s.area);
  s = await after(p, `document.querySelector('#outlook .fl-wr[data-area="chubu"]').click()`);
  ok(`[${url}] 「くわしく見る」の中の理由の行で中部を押すと、帯も中部`, s.area === 'chubu', s.area);
  s = await after(p, `document.querySelector('section.ear button.ear-c[data-a="8"]').click()`);
  s = await after(p, `document.querySelector('.fl-ez-mk button[data-mk="j"]').click()`);   // 市場を替える（図が描き直され、札は同じ物が押されたまま書き直される）
  ok(`[${url}] 図の市場を替えても、帯の札で選んだ九州のまま`, s.area === 'kyushu', s.area);
  await p.go(BASE + url + '?area=kansai'); s = await p.eval(STATE);
  ok(`[${url}?area=kansai] 住所の印で開くと、最初から関西`, s.area === 'kansai' && s.head === HEAD[lang](ALL[lang][6], N(DATA.normal, dl, 5)), JSON.stringify([s.area, s.head]));
  await p.close();
}

// ---- 3d. COLUMN 56 の頁の間で、選んだ管区を持ち越す（この訪問の間だけ・毎朝の頁は持ち越さない・図に管区が出ている頁は図にも引き継ぐ＝/sim.js）（2026-12-18・12-27）----
for (const [pre, lang] of [['/', 'ja'], ['/en/', 'en'], ['/zh-', 'zh']]) {
  if (!mine()) continue;
  const dl = lang === 'ja' ? 'ja' : 'en';
  const p = await page(); await p.go(BASE + pre + 'column-bess-earnings');
  let s = await after(p, `document.querySelector('section.ear button.ear-c[data-a="8"]').click()`);
  await p.go(BASE + pre + 'column-bess-earnings-sources'); s = await p.eval(STATE);
  ok(`[${pre}column-bess-earnings → -sources] 帯の札で選んだ九州が、次の頁で最初から出る`, s.area === 'kyushu' && s.head === HEAD[lang](ALL[lang][9], N(DATA.normal, dl, 8)) && s.chips[9].endsWith('*') && /catalog\/area\/kyushu$/.test(s.goHref), JSON.stringify([s.area, s.head, s.goHref]));
  await p.go(BASE + pre + 'column-bess-earnings-areas'); s = await p.eval(STATE);
  ok(`[→ ${pre}column-bess-earnings-areas] 図に管区が出ている頁は、図も帯も、選んだ九州を引き継ぐ（2026-12-27 /sim.js）`, s.area === 'kyushu', s.area);
  s = await after(p, `document.querySelectorAll('#f56-year .abs button.ar')[3].click()`);   // 図2で中部
  await p.go(BASE + pre + 'column-bess-earnings-skill'); s = await p.eval(STATE);
  ok(`[→ ${pre}column-bess-earnings-skill] 図2で選んだ中部が、次の頁で最初から出る`, s.area === 'chubu', s.area);
  if (lang !== 'zh') {
    await p.go(BASE + (lang === 'en' ? '/en' : '') + '/research/flash'); s = await p.eval(STATE);
    ok(`[→ ${lang} 毎朝の頁] 毎朝の頁には持ち越さない（全国）`, s.area === 'all', s.area);
  }
  await p.go(BASE + pre + 'column-bess-earnings-build');
  s = await after(p, `document.querySelector('section.ear button.ear-c[data-a="-1"]').click()`);   // 全国に戻す
  await p.go(BASE + pre + 'column-bess-earnings-actuals'); s = await p.eval(STATE);
  ok(`[→ ${pre}column-bess-earnings-actuals] 全国に戻した後は、次の頁も全国`, s.area === 'all' && s.head === HEAD_ALL[lang](N(DATA.normal, dl, -1)), s.area);
  await p.close();
}
if (mine()) {
  // 地図で選んだ管区も持ち越す。別のタブ（別の訪問）には持ち越さない
  const p = await page(); await p.go(BASE + '/column-bess-earnings');
  await after(p, `document.querySelector('#f56-map .sim-map .sim-a[data-i="5"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`);
  await p.go(BASE + '/column-bess-earnings-markets'); const s = await p.eval(STATE);
  ok('[/column-bess-earnings の地図で関西 → -markets] 次の頁で最初から関西', s.area === 'kansai', s.area);
  const q = await page(); await q.go(BASE + '/column-bess-earnings-markets'); const s2 = await q.eval(STATE);
  ok('[別のタブ] 持ち越さない（全国）', s2.area === 'all', s2.area);
  await p.close(); await q.close();
}

// ---- 3e. 住所の印 ?area=<管区>（COLUMN 56 の頁）（2026-12-18）----
for (const [url, want] of [['/column-bess-earnings?area=tokyo', 'tokyo'], ['/en/column-bess-earnings-skill?area=kansai', 'kansai'], ['/zh-column-bess-earnings-sources?x=1&area=kyushu', 'kyushu'],
  ['/column-bess-earnings-areas?area=kyushu', 'kyushu'], ['/column-bess-earnings?area=osaka', 'all'], ['/column-bess-earnings?area=', 'all'], ['/column-bess-earnings?subarea=tokyo', 'all']]) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url); const s = await p.eval(STATE);
  ok(`[${url}] 最初の管区は ${want}`, s.area === want, s.area);
  if (want === 'tokyo') { await p.go(BASE + '/column-bess-earnings-build'); const s2 = await p.eval(STATE); ok('[?area=tokyo → -build] 印で来た管区も、次の頁へ持ち越す', s2.area === 'tokyo', s2.area); }
  await p.close();
}

// ---- 3f. 携帯の幅の見出し: 塊の間で折れる（言葉の途中で折れない）・2行まで（2026-12-18）----
for (const [url, lang] of [['/column-bess-earnings-areas', 'ja'], ['/zh-column-bess-earnings-areas', 'zh'], ['/en/column-bess-earnings-areas', 'en']]) {
  if (!mine()) continue;
  const p = await page({ w: 375, h: 812, mobile: true }); await p.go(BASE + url);
  await after(p, `document.querySelector('section.ear button.ear-c[data-a="3"]').click()`);   // 中部（件数は1桁でも2桁でも同じ形）
  const r = await p.eval(`(() => { const h = document.querySelector('section.ear .ear-h'), lh = parseFloat(getComputedStyle(h).lineHeight); return { lines: Math.round(h.getBoundingClientRect().height / lh), parts: [...h.querySelectorAll('.ear-hp')].map((x) => x.getClientRects().length), n: h.querySelectorAll('.ear-hn').length, sw: document.documentElement.scrollWidth, W: innerWidth }; })()`);
  ok(`[${url} 375px] 見出しは2行まで・件数の字が1つ・頁が横に広がらない` + (lang === 'en' ? '（英語は1つの塊・空白で折れる）' : '・2つの塊は1行ずつ'), r.lines <= 2 && r.n === 1 && r.sw <= r.W && (lang === 'en' ? r.parts.length === 1 : r.parts.length === 2 && r.parts.every((k) => k === 1)), JSON.stringify(r));
  const hk = await after(p, `document.querySelector('section.ear button.ear-c[data-a="0"]').click()`);   // いちばん長い名前（北海道・Hokkaido）
  const r2 = await p.eval(`(() => { const h = document.querySelector('section.ear .ear-h'); return Math.round(h.getBoundingClientRect().height / parseFloat(getComputedStyle(h).lineHeight)); })()`);
  ok(`[${url} 375px] いちばん長い名前の管区でも、見出しは2行まで`, hk.area === 'hokkaido' && r2 <= 2, String(r2));
  await p.close();
}

// ---- 3g. 携帯の右下に浮く「相談する」（header.js の .scix-float-cta）: 帯が画面の下の端に掛かっている間は引っ込み、帯の前と後ろでは出る（2026-12-29・帯の「無料で登録」の上に乗って押せなかった） ----
for (const [url, cards] of [['/column-bess-earnings'], ['/en/column-bess-earnings'], ['/zh-column-bess-earnings'], ['/research/flash'], ['/column-tax'], ['/column-jcstar-2027-list', 'topic']]) {
  if (!mine()) continue;
  const p = await page({ w: 390, h: 844, mobile: true, cards: cards || 'normal' }); await p.go(BASE + url); const at = `[浮くボタン ${url}] `;
  const r = await p.eval(`(async () => {
    const f = document.querySelector('.scix-float-cta'), b = document.querySelector('section.ear'); if (!f || !b) return null;
    const H = innerHeight, wait = () => new Promise((r) => setTimeout(r, 330)), on = () => f.classList.contains('on') && getComputedStyle(f).pointerEvents === 'auto';
    const to = async (y) => { scrollTo({ top: y, behavior: 'instant' }); await wait(); };
    const top = () => b.getBoundingClientRect().top + scrollY, bot = () => b.getBoundingClientRect().bottom + scrollY, o = {};
    await to(0); o.first = on();
    await to(top() - H - 40); o.before = on() === scrollY > H * 0.9;   // 短い頁では、帯の手前がまだ1画面目（出ない）の事がある
    await to(top() - H + 200); o.enter = on();
    // 帯の中のリンクを1つずつ画面の下の端（浮くボタンの高さ）へ持ってきて、本当に押せるか
    o.bad = [];
    for (const a of b.querySelectorAll('a,button')) {
      const c = a.getBoundingClientRect(); if (!c.width) continue;
      await to(c.top + scrollY - H + 40);
      const q = a.getBoundingClientRect(), hit = document.elementFromPoint(Math.min(q.right - 4, 370), q.top + Math.min(q.height, 30) / 2);
      if (on() || (hit && hit.closest('.scix-float-cta'))) o.bad.push(a.textContent.slice(0, 20));
    }
    await to(bot() - H + 120); o.after = on(); o.room = document.documentElement.scrollHeight - bot();
    return o; })()`);
  ok(at + '最初の画面では出ない・帯の前では（1画面ぶん下なら）出る・帯が下の端に掛かると引っ込む・帯を過ぎるとまた出る', !!r && !r.first && r.before && !r.enter && r.after, JSON.stringify(r));
  ok(at + '帯の中の押す所の上に、浮くボタンが乗らない', !!r && r.bad.length === 0, JSON.stringify(r && r.bad));
  await p.close();
}
{
  if (mine()) {
    const p = await page({ w: 1280, h: 900 }); await p.go(BASE + '/column-bess-earnings');
    ok('[浮くボタン PC] 広い幅では今までどおり出さない', await p.eval(`(() => { scrollTo(0, 3000); return getComputedStyle(document.querySelector('.scix-float-cta')).display === 'none'; })()`));
    await p.close();
  }
}

// ---- 4. 件数の無い管区 ----
for (const [url, lang] of [['/column-bess-earnings', 'ja'], ['/en/column-bess-earnings', 'en'], ['/zh-column-bess-earnings', 'zh']]) {
  if (!mine()) continue;
  const dl = lang === 'ja' ? 'ja' : 'en';
  const p = await page({ cards: 'none' }); await p.go(BASE + url);
  const s = await after(p, `document.querySelector('section.ear button.ear-c[data-a="7"]').click()`);
  const nearIds = s.ids.map((id) => DATA.none[dl].cards.find((c) => c.id === id).area);
  ok(`[${url} 四国が0件] 「いまありません」・近くの管区（関西・中国）の札・その管区の案件のカード3枚・主のボタンは全国の一覧`, s.area === 'shikoku' && s.ids.length === 3 && nearIds.every((a) => a === '関西' || a === '中国') &&
    new RegExp({ ja: '四国で売りに出ている案件は、いまありません。近くの管区で、いま売りに出ている蓄電所:', en: 'No projects are for sale in Shikoku right now\\.For sale in nearby areas:', zh: '四国区域目前没有在售项目。邻近区域正在出售的储能电站：' }[lang]).test(s.none) &&
    JSON.stringify(s.near) === JSON.stringify([ALL[lang][6] + N(DATA.none, dl, 5), ALL[lang][7] + N(DATA.none, dl, 6)]) && s.go === GO_ALL[lang](N(DATA.none, dl, -1)), JSON.stringify(s));
  ok(`[${url} 四国が0件] 見出しに件数を書かない（「0件」と書かない）`, s.head.indexOf(ALL[lang][8]) >= 0 && !/\d/.test(s.head), s.head);
  const s2 = await after(p, `document.querySelector('section.ear .ear-none button.ear-c').click()`);
  ok(`[${url} 四国が0件] 近くの管区の札を押すと、その管区`, s2.area === 'kansai', s2.area);
  await p.close();
}

// ---- 4b. 件数はあるが、材料のそろった案件の無い管区（2026-12-17）: カードは出さず、その管区の一覧へのボタンだけ ----
for (const [url, lang] of [['/column-bess-earnings', 'ja'], ['/en/column-bess-earnings', 'en'], ['/zh-column-bess-earnings', 'zh']]) {
  if (!mine()) continue;
  const dl = lang === 'ja' ? 'ja' : 'en';
  const p = await page({ cards: 'thin' }); await p.go(BASE + url);
  const s = await after(p, `document.querySelector('section.ear button.ear-c[data-a="6"]').click()`);
  ok(`[${url} 中国はそろった案件が0] カード無し・件数は出る・ボタンは中国の一覧`, s.area === 'chugoku' && s.ids.length === 0 && s.go === AREA_GO[lang](ALL[lang][7], N(DATA.thin, dl, 6)) && /catalog\/area\/chugoku$/.test(s.goHref), JSON.stringify(s));
  await p.close();
}

// ---- 4c. 図の初めの管区（読み手が選んだ物ではない）が0件の日（2026-12-29）----
// -areas は順の先頭の北海道が押された形で開く＝北海道が0件なら、帯は全国の3枚から始める。自分で北海道を押したら「いまありません」と東北の案件。選んだ管区は次の頁へ持ち越す
for (const [pre, lang] of [['/', 'ja'], ['/en/', 'en'], ['/zh-', 'zh']]) {
  if (!mine()) continue;
  const dl = lang === 'ja' ? 'ja' : 'en', url = pre + 'column-bess-earnings-areas';
  for (const size of [{}, { w: 390, h: 844, mobile: true }]) {
    const p = await page({ cards: 'drop0', ...size }); await p.go(BASE + url); let s = await p.eval(STATE); const at = `[${url} ${size.w || 1280} 北海道が0件] `;
    ok(at + '図は北海道のまま、帯は全国の3枚から始まる（「いまありません」で始めない）', s.area === 'all' && s.head === HEAD_ALL[lang](N(DATA.drop0, dl, -1)) && s.ids.length === 3 && !s.none && s.go === GO_ALL[lang](N(DATA.drop0, dl, -1)), JSON.stringify([s.area, s.head, s.ids, s.none]));
    s = await after(p, `document.querySelectorAll('#f56-year .abs button.ar')[0].click()`);
    ok(at + '自分で北海道を押すと「いまありません」と、東北の案件のカード3枚', s.area === 'hokkaido' && s.none.length > 0 && s.ids.length === 3 && s.ids.every((id) => DATA.drop0[dl].cards.find((c) => c.id === id).area === '東北') && JSON.stringify(s.near) === JSON.stringify([ALL[lang][2] + N(DATA.drop0, dl, 1)]) && s.scrollW <= s.W, JSON.stringify([s.area, s.none, s.ids, s.near, s.scrollW]));
    await p.go(BASE + pre + 'column-bess-earnings-areas'); s = await p.eval(STATE);
    ok(at + '自分で選んだ北海道は、開き直しても北海道のまま（0件でも、選んだ管区を捨てない）', s.area === 'hokkaido' && s.ids.length === 3, JSON.stringify([s.area, s.ids]));
    s = await after(p, `document.querySelectorAll('#f56-year .abs button.ar')[2].click()`);
    ok(at + '東京を押せば、いつもの東京の形', s.area === 'tokyo' && !s.none && s.ids.length === 3 && s.head === HEAD[lang](ALL[lang][3], N(DATA.drop0, dl, 2)), JSON.stringify([s.area, s.head]));
    await p.close();
  }
}
// 前に自分で選んだ管区があれば、図の初めの管区が0件でも、その管区から。住所の印 ?area=hokkaido で来た時は、0件でも北海道（印は人が選んだ物）
if (mine()) {
  const p = await page({ cards: 'drop0' }); await p.go(BASE + '/column-noise');
  await after(p, `document.querySelector('section.ear button.ear-c[data-a="8"]').click()`);
  await p.go(BASE + '/column-bess-earnings-areas'); let s = await p.eval(STATE);
  ok('[/column-noise の帯で九州 → -areas・北海道が0件] 九州から始まる', s.area === 'kyushu' && !s.none, JSON.stringify([s.area, s.none]));
  await p.close();
  const q = await page({ cards: 'drop0' }); await q.go(BASE + '/column-bess-earnings-areas?area=hokkaido'); s = await q.eval(STATE);
  ok('[-areas?area=hokkaido・北海道が0件] 印で来た人には北海道の「いまありません」と東北の3枚', s.area === 'hokkaido' && s.none.length > 0 && s.ids.length === 3, JSON.stringify([s.area, s.none, s.ids]));
  await q.close();
}
// -day: 図の初めの管区は日で替わる＝いまの初めの管区を読んで、その管区だけ0件の答えで開き直す。図が後から0件の管区に替わっても（読み手が押したのでなければ）帯は動かさない
for (const [url, lang] of [['/column-bess-earnings-day', 'ja'], ['/en/column-bess-earnings-day', 'en'], ['/zh-column-bess-earnings-day', 'zh']]) {
  if (!mine()) continue;
  const p0 = await page(); await p0.go(BASE + url); let first = -1; for (let i = 0; i < 40 && first < 0; i++) { first = await p0.eval(DAY_A); if (first < 0) await sleep(150); }
  await p0.close();
  const other = first === 3 ? 5 : 3, p = await page({ cards: 'drop' + first }); await p.go(BASE + url); let s = await dayIs(p, first);
  ok(`[${url} 図の初めの管区が0件] 帯は全国の3枚から始まる`, first >= 0 && s.area === 'all' && s.ids.length === 3 && !s.none, JSON.stringify([first, s.area, s.none]));
  const t = await after(p, `(() => { const d = document.getElementById('f56-day'); d.setAttribute('data-a', '${other}'); })()`);
  ok(`[${url}] 図が後から件数のある管区に替わったら、帯もその管区（今のまま）`, t.area === SLUG[other], t.area);
  const u = await after(p, `(() => { const d = document.getElementById('f56-day'); d.setAttribute('data-a', '${first}'); })()`);
  ok(`[${url}] 図が後から0件の管区に替わっても、押したのでなければ全国`, u.area === 'all' && u.ids.length === 3, JSON.stringify([u.area, u.none]));
  await p.eval(`document.querySelector('#f56-day .sim-map .sim-a[data-i="${other}"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`); await dayIs(p, other);
  await p.eval(`document.querySelector('#f56-day .sim-map .sim-a[data-i="${first}"]').dispatchEvent(new MouseEvent('click', { bubbles: true }))`); s = await dayIs(p, first);
  ok(`[${url}] 自分で地図の0件の管区を押せば、その管区の「いまありません」と近くの案件`, s.area === SLUG[first] && s.none.length > 0 && s.ids.length > 0, JSON.stringify([s.area, s.none, s.ids]));
  await p.eval(`(() => { try { sessionStorage.removeItem('scix-earn-area'); sessionStorage.removeItem('scix-sim-ym'); } catch (e) {} })()`);
  await p.close();
}

// ---- 5. 口が読めない・0枚 ----
for (const cards of ['fail', 'empty']) for (const url of ['/column-bess-earnings', '/en/column-bess-earnings-areas', '/zh-column-bess-earnings-day', '/research/flash']) {
  if (!mine()) continue;
  const p = await page({ cards }); await p.go(BASE + url); await sleep(600); const s = await p.eval(STATE);
  ok(`[${url} 口が ${cards}] 何も出さない（枠も残さない）・毎朝の頁の文字の案内はそのまま`, s.loaded && s.n === 0 && !(await p.eval(`!!document.querySelector('.ear, #ear-css, html[data-ear]')`)) && s.flmk.every((d) => d !== 'none'), JSON.stringify(s));
  await p.close();
}

// ---- 6. 印と GA4 ----
for (const [url, mark] of [['/column-bess-earnings', 'col-bess-earnings'], ['/en/column-bess-earnings-areas', 'col-bess-earnings-areas-en'], ['/zh-column-bess-earnings', 'col-bess-earnings-zh'],
  ...AREA_COLS.flatMap((s) => [['/' + s, s.replace('column-', 'col-')], ['/en/' + s, s.replace('column-', 'col-') + '-en'], ['/zh-' + s, s.replace('column-', 'col-') + '-zh']]),
  ['/research/flash', 'site-research-flash'], ['/en/research/flash', 'site-research-flash-en']]) {
  if (!mine()) continue;
  const p = await page(); await p.go(BASE + url);
  const r = await p.eval(`(() => {
    window.__ev = []; window.gtag = function (a, b, c) { if (b === 'market_click') window.__ev.push(c); };
    document.addEventListener('click', (e) => { if (e.target.closest && e.target.closest('a')) e.preventDefault(); });
    const out = [];
    for (const a of [document.querySelector('section.ear article a'), document.querySelector('section.ear a.ear-go'), document.querySelector('section.ear .ear-reg a')]) {
      a.dispatchEvent(new MouseEvent('mousedown', { bubbles: true })); a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
      out.push(new URL(a.href).searchParams.get('src'));
    }
    return { src: out, ev: window.__ev.map((e) => e.placement + ':' + e.src_mark), link: window.__ev.map((e) => e.link_path) };
  })()`);
  const SITE_MARK_RX = /^(top|top-card|knowledge|report(-\d{4}-\d{2})?|(col|site)-[a-z0-9][a-z0-9-]{0,40})(-en|-zh)?$/;   // dealroom の functions/_lib/open_visits.ts と同じ
  ok(`[${url}] 押すと ?src=${mark}（マーケットが読める形）`, r.src.every((x) => x === mark && SITE_MARK_RX.test(x)), JSON.stringify(r));
  ok(`[${url}] GA4 market_click は placement=earn-area・link_path でカード・一覧・登録が分かる`, r.ev.length === 3 && r.ev.every((x) => x === 'earn-area:' + mark) &&
    r.link[0] === '/deal' && /^\/(en)?\/?$|^\/(en\/)?catalog\/(area|pref)\/[a-z]+$/.test(r.link[1]) && /^\/(en\/)?register$/.test(r.link[2]), JSON.stringify(r));
  await p.close();
}

// ---- 6b. 制度・税・工事のコラム（2026-12-24）: /column-tax のカードに、もう動いている蓄電所を出さない（件数には入れたまま）・ほかの9本には出る・管区を選ぶと本文の道へ持ち越す ----
for (const [url, run] of [['/column-tax', false], ['/en/column-tax', false], ['/zh-column-tax', false], ['/column-noise', true]]) {
  if (!mine()) continue;
  const p = await page({ cards: 'topic' }); await p.go(BASE + url);
  const spec = `[...document.querySelectorAll('section.ear article.sc .sc-spec')].map((x) => x.textContent)`, isRun = (t) => /運転中|Operating|运行中/.test(t);
  const s = await p.eval(STATE), t = await p.eval(spec);
  ok(`[${url} 動いている物のある一覧] ${run ? '動いている物も出る' : '動いている物を出さない・3枚は埋まる・件数は一覧の全部'}`, s.ids.length === 3 && t.length === 3 && t.some(isRun) === run && s.go.includes(String(N(DATA.topic, url[1] === 'c' ? 'ja' : 'en', -1))), JSON.stringify([s.ids, t, s.go]));
  const k = await after(p, `document.querySelector('section.ear button.ear-c[data-a="8"]').click()`), t2 = await p.eval(spec);
  ok(`[${url}] 九州を選んでも${run ? '3枚' : '動いている物を出さない'}・主のボタンは九州の一覧`, k.area === 'kyushu' && t2.length === 3 && (run || !t2.some(isRun)) && /catalog\/area\/kyushu$/.test(k.goHref), JSON.stringify([k.area, t2, k.goHref]));
  await p.go(BASE + (url[1] === 'c' ? '/' : url.slice(0, 4)) + 'column-om'); const m = await p.eval(STATE);
  ok(`[${url} → column-om] 選んだ九州が、次のコラムで最初から出る`, m.area === 'kyushu', m.area);
  await p.close();
}

// ---- 7. ログイン中・携帯の幅 ----
if (mine()) {
  const p = await page(); await p.go(BASE + '/column-bess-earnings');
  const shown = await p.eval(`(() => { document.documentElement.setAttribute('data-mkt-signed', '1'); return getComputedStyle(document.querySelector('section.ear .ear-reg')).display; })()`);
  ok('[/column-bess-earnings ログイン中] 登録の一言を出さない', shown === 'none', shown);
  await p.close();
}
for (const url of ['/column-bess-earnings', '/en/column-bess-earnings', '/zh-column-bess-earnings', '/column-bess-earnings-markets', ...AREA_COLS.flatMap((s) => ['/' + s, '/en/' + s, '/zh-' + s]), '/research/flash', '/en/research/flash']) {
  if (!mine()) continue;
  const p = await page({ w: 375, h: 812, mobile: true }); await p.go(BASE + url); const s = await p.eval(STATE);
  const w = await p.eval(`(() => { const e = document.querySelector('section.ear'); const r = e.getBoundingClientRect(); return { l: Math.round(r.left), r: Math.round(r.right), grid: getComputedStyle(e.querySelector('.ear-grid')).display, go: Math.round(e.querySelector('a.ear-go').getBoundingClientRect().width) }; })()`);
  ok(`[${url} 375px] 帯が出る・頁が横に広がらない・カードは横に送る・主のボタンは幅いっぱい`, s.n === 1 && s.ids.length === 3 && s.scrollW <= s.W && w.l >= 0 && w.r <= 375 && w.grid === 'flex' && w.go > 280, JSON.stringify(w));
  await p.close();
}

try { ws.close(); } catch { /* 閉じ済み */ }
chrome.kill(); server.close(); await sleep(300); try { fs.rmSync(udir, { recursive: true, force: true }); } catch { /* 一時の置き場 */ }
console.log(`${pass}/${pass + fails.length} 通過`);
process.exit(fails.length ? 1 : 0);
