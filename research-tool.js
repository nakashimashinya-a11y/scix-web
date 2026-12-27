/* 市場リサーチの入口「過去の月を選んで見る」（2026-12-27）。
   住所の印（#tool・#f56-…）が在る間だけ開く（<html class="rt-open">・頁の頭の1行が先に付ける）。入口の札・左の列・ブラウザの「戻る」は、どれも住所の印で動く。
   左の列（.sim-pk）で選ぶと、右の図（figure.c56fig・図ごとに自分の台本と隠した操作盤を持つ）の同じ所を押す。左の列の字は、いつも図の今の形から写す。
   管区と月は /sim.js の控えで、売上ラボと行き来しても引き継ぐ。 */
(function () {
  'use strict';
  var T = document.querySelector('.rs-tool'), H = document.documentElement;
  if (!T || !window.SIM || !window.SIM.apply) { H.classList.remove('rt-on', 'sim-on', 'rt-open'); return; }
  var bd = T.querySelector('.sim-pk'), vb = [].slice.call(bd.querySelectorAll('.rt-views button')), vs = [].slice.call(T.querySelectorAll('.rt-v'));
  var ym = bd.querySelector('.rt-ym'), pv = bd.querySelector('.sim-prev'), nx = bd.querySelector('.sim-next'), ar = bd.querySelector('.rt-areas'), rg = bd.querySelector('.rt-x'), out = bd.querySelector('.rt-xs output');
  var cur = vs[0].getAttribute('data-v'), whole = true;      // whole＝「9つの合計」を選んでいる
  function box() { return vs.filter(function (v) { return v.getAttribute('data-v') === cur; })[0]; }
  function pn(v) { return v.querySelector('.sim-panel'); }
  function mSel(v) { var p = pn(v); return p && p.querySelector('.sim-month select'); }
  function aBtn(v) { var p = pn(v); return p ? [].slice.call(p.querySelectorAll('.sim-areas button')) : []; }
  function aSel(v) { var p = pn(v); return p && p.querySelector('select.sa'); }
  function xIn(v) { var p = pn(v); return p && p.querySelector('input[type=range]'); }
  function names(v) { var b = aBtn(v), s = aSel(v); return b.length ? b.map(function (x) { return x.textContent; }) : s ? [].map.call(s.options, function (x) { return x.textContent; }) : []; }
  function area(v) { var b = aBtn(v), s = aSel(v), i; if (s) return s.selectedIndex; for (i = 0; i < b.length; i++) if (b[i].getAttribute('aria-pressed') === 'true') return i; return -1; }
  // 図の今の形を板へ写す
  function show() {
    var v = box(), use = '';
    vb.forEach(function (b) { var on = b.getAttribute('data-v') === cur; b.setAttribute('aria-pressed', on ? 'true' : 'false'); if (on) use = ' ' + b.getAttribute('data-use') + ' '; });
    vs.forEach(function (x) { x.classList.toggle('on', x === v); });
    bd.querySelectorAll('[data-rt]').forEach(function (g) { var k = g.getAttribute('data-rt'); g.hidden = k !== 'view' && use.indexOf(' ' + k + ' ') < 0; });
    var s = mSel(v), n = names(v), a = area(v), x = xIn(v), i, html = '';
    if (s) {
      if (ym.options.length !== s.options.length || ym.options[0].textContent !== s.options[0].textContent) {
        for (i = 0; i < s.options.length; i++) html += '<option value="' + i + '">' + s.options[i].textContent + '</option>';
        ym.innerHTML = html;
      }
      ym.selectedIndex = s.selectedIndex; pv.disabled = s.selectedIndex === 0; nx.disabled = s.selectedIndex === s.options.length - 1;
    }
    if (n.length) {
      if (ar.children.length !== n.length) {
        ar.textContent = '';
        n.forEach(function (t, k) { var b = document.createElement('button'); b.type = 'button'; b.setAttribute('data-a', k); b.textContent = t; ar.appendChild(b); });
      }
      for (i = 0; i < n.length; i++) ar.children[i].setAttribute('aria-pressed', i === a ? 'true' : 'false');
    }
    if (x) {
      rg.min = x.min; rg.max = x.max; rg.step = x.step; rg.value = x.value;
      out.textContent = pn(v).querySelector('output').textContent; rg.setAttribute('aria-valuetext', out.textContent);
    }
  }
  function open(id) {
    cur = id;
    SIM.apply();                                                      // ほかの図で選んだ月と管区を、この図にも
    var b = aBtn(box());
    if (whole && b.length === 10 && b[9].getAttribute('aria-pressed') !== 'true') b[9].click();
    show();
    window.dispatchEvent(new Event('resize'));
  }
  function setArea(i) {
    var v = box(), b = aBtn(v), s = aSel(v);
    if (i < 9) SIM.set({ area: i });
    whole = i === 9;
    if (b.length) b[i].click(); else if (s) { s.selectedIndex = i; s.dispatchEvent(new Event('change', { bubbles: true })); }
    show();
  }
  function setYm(i) { var s = mSel(box()); if (!s || i < 0 || i >= s.options.length) return; s.selectedIndex = i; s.dispatchEvent(new Event('change', { bubbles: true })); show(); }
  bd.addEventListener('click', function (e) {
    var b = e.target.closest('button');
    if (!b) return;
    if (b.parentNode === ar) setArea(+b.getAttribute('data-a'));
    else if (vb.indexOf(b) >= 0) { open(b.getAttribute('data-v')); try { history.replaceState(null, '', '#' + cur); } catch (x) { /* 住所を書けなくても図は替わる */ } }
    else if (b === pv) setYm(ym.selectedIndex - 1);
    else if (b === nx) setYm(ym.selectedIndex + 1);
  });
  ym.addEventListener('change', function () { setYm(ym.selectedIndex); });
  rg.addEventListener('input', function () { var x = xIn(box()); if (!x) return; x.value = rg.value; x.dispatchEvent(new Event('input', { bubbles: true })); show(); });
  // 図そのものを押して月や時間が替わった時（まとめた申し込みの縦の棒など）も、板をついてこさせる
  T.querySelector('.rt-vs').addEventListener('click', function () { setTimeout(function () { var s = mSel(box()); if (s && s.selectedIndex !== ym.selectedIndex) setYm(s.selectedIndex); else show(); }, 0); });
  T.querySelector('.rt-vs').addEventListener('keyup', function () { setTimeout(show, 0); });
  // 住所の印: #tool＝開くだけ・#f56-bought など＝その図を開く・ほかの印と印なし＝閉じて入口に戻る
  function hash() {
    var id = location.hash.slice(1), v = vb.some(function (b) { return b.getAttribute('data-v') === id; });
    var on = v || id === 'tool', was = H.classList.contains('rt-open');
    H.classList.toggle('rt-open', on);
    if (!on) return;
    open(v ? id : cur);
    if (!was || !hash.ran) [0, 60].forEach(function (t) { setTimeout(function () { window.scrollTo({ top: 0, behavior: 'instant' }); }, t); });      // ブラウザが印の所まで送った後に、頁の頭へ戻す
  }
  window.addEventListener('hashchange', hash);
  // 入口の札（#tool）を押した時は、ブラウザに印の所まで送らせず、その場で開いて頁の頭を見せる
  document.addEventListener('click', function (e) {
    var l = e.target.closest && e.target.closest('a[href$="#tool"]');
    if (!l || l.pathname !== location.pathname || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault(); if (location.hash !== '#tool') history.pushState(null, '', '#tool'); hash();
  });
  window.addEventListener('popstate', hash);
  if (SIM.get().area >= 0) whole = false;
  hash(); hash.ran = true;
  // 開いた時は、ブラウザが印の所まで送る前の、頁の頭から見せる
  if (H.classList.contains('rt-open')) window.addEventListener('load', function () { window.scrollTo({ top: 0, behavior: 'instant' }); });
})();
