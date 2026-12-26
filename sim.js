/* 売上シミュレーションの頁に共通の動き（2026-12-27）。
   1. 選んだ管区と月を、ほかの札（頁）へ引き継ぐ: 住所の ?area=tokyo&ym=2026-11 → この訪問の間の控え（sessionStorage・タブを閉じれば消える）→ 図。
      管区の控えの鍵は earn-road.js（頁の終わりの帯）と同じ scix-earn-area。無い管区・無い月は、黙って図の今の形のまま。
   2. 年表の過ぎた予定を隠す。
   3. 上の札を、いまいる札が見える所へ寄せる。
   図の台本は替えない: 図の「管区の札」「月の選ぶ所」を外から押すだけ。①の道具（sim-earn.js）は window.SIM を使う。 */
(function () {
  'use strict';
  var AREAS = ['hokkaido', 'tohoku', 'tokyo', 'chubu', 'hokuriku', 'kansai', 'chugoku', 'shikoku', 'kyushu'];
  var K = { area: 'scix-earn-area', ym: 'scix-sim-ym' };
  var MN = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
  function store(k, v) { try { if (v) sessionStorage.setItem(K[k], v); else sessionStorage.removeItem(K[k]); } catch (e) { /* 覚えられなくても図はそのまま */ } }
  function read(k) { try { return sessionStorage.getItem(K[k]) || ''; } catch (e) { return ''; } }
  function q(name) { var m = String(location.search || '').match(new RegExp('[?&]' + name + '=([^&#]*)')); return m ? decodeURIComponent(m[1].replace(/\+/g, ' ')) : ''; }
  function okA(v) { return AREAS.indexOf(v) >= 0 ? v : ''; }
  function okM(v) { return /^20\d\d-(0[1-9]|1[0-2])$/.test(v) ? v : ''; }
  // 住所の印（無ければ、1日の頁の古い印 a と d も見る）
  var qa = okA(q('area')) || okA(q('a')), qm = okM(q('ym')) || okM(String(q('d')).slice(0, 7));
  if (qa) store('area', qa);
  if (qm) store('ym', qm);
  function links() {
    var a = okA(read('area')), m = okM(read('ym'));
    var s = (a ? 'area=' + a : '') + (a && m ? '&' : '') + (m ? 'ym=' + m : '');
    document.querySelectorAll('a[data-sim-link]').forEach(function (x) {
      var h = x.getAttribute('href').split('?')[0];
      x.setAttribute('href', s ? h + '?' + s : h);
    });
  }
  var SIM = window.SIM = {
    AREAS: AREAS,
    get: function () { return { area: AREAS.indexOf(okA(read('area'))), ym: okM(read('ym')) }; },
    set: function (o) {
      if ('area' in o) store('area', o.area >= 0 ? AREAS[o.area] : '');
      if ('ym' in o) store('ym', okM(o.ym || ''));
      links();
    },
    links: links
  };
  links();

  // ---- 図の月の選ぶ所: 値は「2026-11」か、並びの番号。番号の時は字（2026年11月・November 2026・Nov 2026）から読む
  function ymOf(o) {
    if (!o) return '';
    if (okM(o.value)) return o.value;
    var t = o.textContent, m = t.match(/(20\d\d)\s*年\s*(\d{1,2})\s*月/);
    if (m) return m[1] + '-' + ('0' + m[2]).slice(-2);
    m = t.toLowerCase().match(/([a-z]{3,9})\.? (20\d\d)/);
    if (!m) return '';
    for (var i = 0; i < 12; i++) if (MN[i].slice(0, 3) === m[1].slice(0, 3)) return m[2] + '-' + ('0' + (i + 1)).slice(-2);
    return '';
  }
  var applying = false;
  function monthSel(fig) { return fig.querySelector('.sim-panel select.sm-sel, .sim-panel select.sm'); }
  function areaBtns(fig) { var b = fig.querySelectorAll('.sim-panel button.ar, .sim-panel button.ab'); return b.length >= 9 ? b : null; }
  function setMonth(fig, ym) {
    var s = monthSel(fig);
    if (!s) return;
    for (var i = 0; i < s.options.length; i++) {
      if (ymOf(s.options[i]) !== ym) continue;
      if (s.selectedIndex !== i) { s.selectedIndex = i; s.dispatchEvent(new Event('change', { bubbles: true })); }
      return;
    }
  }
  function setArea(fig, a) {
    var b = areaBtns(fig);
    if (b && b[a] && b[a].getAttribute('aria-pressed') !== 'true') b[a].click();
    var s = fig.querySelector('.sim-panel select.sa');
    if (s && s.options.length === 9 && s.selectedIndex !== a) { s.selectedIndex = a; s.dispatchEvent(new Event('change', { bubbles: true })); }
  }
  function figs() { return document.querySelectorAll('figure.c56fig:not([data-sim-tool])'); }
  function apply() {
    var st = SIM.get();
    applying = true;
    try {
      figs().forEach(function (f) {
        if (!f.querySelector('.sim-panel')) return;
        if (f.id === 'f56-day') { later(f); return; }
        if (st.area >= 0) setArea(f, st.area);
        if (st.ym) setMonth(f, st.ym);
      });
    } finally { applying = false; }
  }
  // 1日の図は数を後から読むので、読み終わった印（data-ready）を待って1度だけ合わせる（住所に ?d= がある時は、その日の月のまま）
  function later(f) {
    var run = function () {
      var st = SIM.get(), api = f.__f56, s = monthSel(f), i, has = false;
      if (f.getAttribute('data-ready') !== '1' || !api || !api.go || q('d')) return;
      for (i = 0; s && i < s.options.length; i++) if (ymOf(s.options[i]) === st.ym) has = true;
      var now = api.state(), a = st.area >= 0 ? st.area : now.a, m = has ? st.ym : now.ym;
      if (a !== now.a || m !== now.ym) api.go(AREAS[a], m);
    };
    if (f.getAttribute('data-ready') === '1') { run(); return; }
    var ob = new MutationObserver(function () { if (f.getAttribute('data-ready')) { ob.disconnect(); run(); } });
    ob.observe(f, { attributes: true, attributeFilter: ['data-ready'] });
  }
  // 読み手が図で選んだ物を覚える
  document.addEventListener('click', function (e) {
    if (applying) return;
    var t = e.target.closest ? e.target.closest('.sim-panel button') : null;
    var f = t && t.closest('figure.c56fig:not([data-sim-tool])');
    if (!f) return;
    var b = areaBtns(f), i = b ? Array.prototype.indexOf.call(b, t) : -1;
    if (i >= 0 && i < 9) SIM.set({ area: i });
    if (t.matches('.bp,.bn')) setTimeout(function () { var s = monthSel(f); if (s) SIM.set({ ym: ymOf(s.options[s.selectedIndex]) }); }, 0);
  });
  document.addEventListener('change', function (e) {
    if (applying || !e.target.closest) return;
    var f = e.target.closest('figure.c56fig:not([data-sim-tool])');
    if (!f || !e.target.closest('.sim-panel')) return;
    if (e.target === monthSel(f)) SIM.set({ ym: ymOf(e.target.options[e.target.selectedIndex]) });
    if (e.target.matches('select.sa') && e.target.options.length === 9) SIM.set({ area: e.target.selectedIndex });
  });
  if (figs().length) apply();

  // ---- 開く所を開いた時に、中の図を正しい幅で描き直させる
  document.querySelectorAll('details.sim-open').forEach(function (d) {
    d.addEventListener('toggle', function () { if (d.open) window.dispatchEvent(new Event('resize')); });
  });

  // ---- 年表（これから）: 過ぎた予定を隠す（組み直しを待たずに落ちる）
  var now = new Date(), today = now.getFullYear() + '-' + ('0' + (now.getMonth() + 1)).slice(-2) + '-' + ('0' + now.getDate()).slice(-2);
  document.querySelectorAll('.sim-plan [data-until]').forEach(function (x) { if (x.getAttribute('data-until') < today) x.hidden = true; });

  // ---- 上の札: いまいる札を見える所へ（読み手が触ったら、もう動かさない）
  var u = document.querySelector('nav.sim-tabs ul'), cur = u && u.querySelector('[aria-current]');
  if (cur) {
    var li = cur.parentNode, touched = false;
    var fit = function () {
      if (!touched && u.scrollWidth > u.clientWidth + 1) u.scrollLeft = Math.max(0, li.offsetLeft - (u.clientWidth - li.offsetWidth) / 2);
      edge();
    };
    var edge = function () {
      var n = u.parentNode, over = u.scrollWidth - u.clientWidth;
      n.classList.toggle('more-r', over > 2 && u.scrollLeft < over - 2);
      n.classList.toggle('more-l', over > 2 && u.scrollLeft > 2);
    };
    ['touchstart', 'wheel', 'pointerdown'].forEach(function (x) { u.addEventListener(x, function () { touched = true; }, { passive: true }); });
    u.addEventListener('scroll', edge, { passive: true });
    fit();
    window.addEventListener('load', fit);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
    var w0 = innerWidth;
    window.addEventListener('resize', function () { if (innerWidth !== w0) { w0 = innerWidth; touched = false; } fit(); });
  }
})();
