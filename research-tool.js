/* 市場リサーチの入口「月と管区を選んで見る」（2026-12-27）。
   左の板（.sim-bd）で選ぶと、右の図（figure.c56fig・図ごとに自分の台本と隠した操作盤を持つ）の同じ所を押す。板の字は、いつも図の今の形から写す。
   管区と月は /sim.js の控えで、売上ラボと行き来しても引き継ぐ。スマホの引き出しも /sim.js。 */
(function () {
  'use strict';
  var T = document.querySelector('.rs-tool'), H = document.documentElement;
  if (!T || !window.SIM || !window.SIM.apply) { H.classList.remove('rt-on', 'sim-on'); return; }
  var bd = T.querySelector('.sim-bd'), vb = [].slice.call(bd.querySelectorAll('.rt-views button')), vs = [].slice.call(T.querySelectorAll('.rt-v'));
  var ym = bd.querySelector('.rt-ym'), pv = bd.querySelector('.sim-prev'), nx = bd.querySelector('.sim-next'), ar = bd.querySelector('.rt-areas'), rg = bd.querySelector('.rt-x'), out = bd.querySelector('.sim-range output');
  var cur = vs[0].getAttribute('data-v'), whole = true, sep = H.lang === 'en' ? ' · ' : '・';      // whole＝「9つの合計」を選んでいる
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
    var v = box(), use = '', dock = [];
    vb.forEach(function (b) { var on = b.getAttribute('data-v') === cur; b.setAttribute('aria-pressed', on ? 'true' : 'false'); if (on) { use = ' ' + b.getAttribute('data-use') + ' '; dock.push(b.textContent); } });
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
      dock.push(n[a]);
    }
    if (s) dock.push(ym.options[ym.selectedIndex].textContent);
    if (x) {
      rg.min = x.min; rg.max = x.max; rg.step = x.step; rg.value = x.value;
      out.textContent = pn(v).querySelector('output').textContent; rg.setAttribute('aria-valuetext', out.textContent); dock.push(out.textContent);
    }
    SIM.dock(dock.join(sep));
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
    else if (vb.indexOf(b) >= 0) open(b.getAttribute('data-v'));
    else if (b === pv) setYm(ym.selectedIndex - 1);
    else if (b === nx) setYm(ym.selectedIndex + 1);
  });
  ym.addEventListener('change', function () { setYm(ym.selectedIndex); });
  rg.addEventListener('input', function () { var x = xIn(box()); if (!x) return; x.value = rg.value; x.dispatchEvent(new Event('input', { bubbles: true })); show(); });
  // 図そのものを押して月や時間が替わった時（まとめた申し込みの縦の棒など）も、板をついてこさせる
  T.querySelector('.sim-res').addEventListener('click', function () { setTimeout(function () { var s = mSel(box()); if (s && s.selectedIndex !== ym.selectedIndex) setYm(s.selectedIndex); else show(); }, 0); });
  T.querySelector('.sim-res').addEventListener('keyup', function () { setTimeout(show, 0); });
  // 前からのリンク（#f56-bought など）で来た時は、その図を開く。頁の上の部分は読み込みの後に高さが替わるので、読み手が触るまでは止まる所を合わせ直す
  var touched = false;
  ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach(function (x) { window.addEventListener(x, function () { touched = true; }, { passive: true }); });
  function go(x) {
    var tool = location.hash === '#tool', top = parseFloat(getComputedStyle(H).getPropertyValue('--sim-top')) || 52;
    if (!touched || x) window.scrollTo({ top: Math.max(0, (tool ? document.getElementById('tool') : T).getBoundingClientRect().top + scrollY - (tool ? top - 8 : top + 8)), behavior: 'instant' });
  }
  function hash() {
    var id = location.hash.slice(1);
    if (!vb.some(function (b) { return b.getAttribute('data-v') === id; })) return id === 'tool';
    open(id); return true;
  }
  window.addEventListener('hashchange', function () { if (hash()) go(true); });
  if (SIM.get().area >= 0) whole = false;
  var here = hash();
  if (!here || location.hash === '#tool') open(cur);
  if (here) { go(); window.addEventListener('load', function () { go(); [150, 500, 1100].forEach(function (t) { setTimeout(function () { go(); }, t); }); }); }
})();
