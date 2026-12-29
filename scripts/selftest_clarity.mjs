// header.js の Microsoft Clarity（2026-12-27）: 番号が空なら読まない・LinkedIn のタグが読まれた頁でだけ1回読む・個人の値を渡さない。外へは出ない
import fs from 'node:fs'; import vm from 'node:vm'; import assert from 'node:assert/strict';
const src = fs.readFileSync(new URL('../header.js', import.meta.url), 'utf8');
const a = src.indexOf("  var CLARITY_ID = '"), part = src.slice(a, src.lastIndexOf('})();')); assert.ok(a > 0);
const run = (id, li) => { const got = [], mask = [], w = { document: { readyState: 'complete', documentElement: { setAttribute: (k, v) => mask.push(k + '=' + v) }, createElement: () => ({}), head: { appendChild: (e) => got.push(e.src) } } }; if (li) w._linkedin_partner_id = '1'; w.window = w;
  vm.runInNewContext(part.replace(/var CLARITY_ID = '[^']*'/, `var CLARITY_ID = '${id}'`), w); assert.deepEqual(mask, got.length ? ['data-clarity-mask=true'] : []); return got; };
assert.deepEqual(run('', true), []); assert.deepEqual(run('abcde12345', false), []);
assert.deepEqual(run('abcde12345', true), ['https://www.clarity.ms/tag/abcde12345']);
assert.ok(!/clarity\(\s*['"](identify|set|event)/.test(src));
// 読み込みの途中: 字が出た時（DOMContentLoaded）に読み、load が来ても2度は読まない
const got = [], on = {}, w = { addEventListener: (k, f) => { on[k] = f; }, document: { readyState: 'loading', addEventListener: (k, f) => { on[k] = f; }, documentElement: { setAttribute() {} }, createElement: () => ({}), head: { appendChild: (e) => got.push(e.src) } } }; w.window = w;
vm.runInNewContext(part, w); assert.equal(got.length, 0); w._linkedin_partner_id = '1'; on.DOMContentLoaded(); assert.equal(got.length, 1); on.load(); assert.equal(got.length, 1);
console.log('selftest_clarity: OK');
