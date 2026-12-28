/* 売上ラボの8頁に共通の動き（2026-12-27）。
   1. 選んだ管区と月（と、市場・ネガポジ・見る額）を、ほかの札（頁）へ引き継ぐ: 住所の ?area=tokyo&ym=2026-11 → この訪問の間の控え（sessionStorage・タブを閉じれば消える）→ 図。
      管区の控えの鍵は earn-road.js（頁の終わりの帯）と同じ scix-earn-area。無い管区・無い月は、黙って図の今の形のまま。
   2. 市場リサーチの頁の条件の板（.sim-bd）: スマホ（横767以下）では、下の帯「条件を変える」で下から出す。売上ラボの頁は使わない。
   3. 過ぎた予定を隠す。
   図の台本は替えない: 図の「管区の札」「月の選ぶ所」を外から押すだけ。①と③の道具（sim-earn.js・sim-day.js）は window.SIM を使う。 */
(function () {
  'use strict';
  var AREAS = ['hokkaido', 'tohoku', 'tokyo', 'chubu', 'hokuriku', 'kansai', 'chugoku', 'shikoku', 'kyushu'];
  var K = { area: 'scix-earn-area', ym: 'scix-sim-ym', m: 'scix-sim-m', ng: 'scix-sim-ng', v: 'scix-sim-v', day: 'scix-sim-day' };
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
  // 「毎月・毎日・30分ごと」のリンク（data-view）は、いま画面に出ている月（SIM.at）へ行く。ほかの行き先は、人が選んだ月だけを渡す
  function links() {
    var a = okA(read('area')), m = okM(read('ym'));
    document.querySelectorAll('a[data-sim-link]').forEach(function (x) {
      var h = x.getAttribute('href').split('?')[0], w = x.hasAttribute('data-view'), v = w && x.getAttribute('data-view'), y = (w && okM(SIM.at || '')) || m;
      var s = [v && 'view=' + v, a && 'area=' + a, y && 'ym=' + y].filter(Boolean).join('&');
      x.setAttribute('href', s ? h + '?' + s : h);
    });
  }
  var SIM = window.SIM = {
    AREAS: AREAS, at: '',
    get: function () { return { area: AREAS.indexOf(okA(read('area'))), ym: okM(read('ym')) }; },
    set: function (o) {
      if ('area' in o) store('area', o.area >= 0 ? AREAS[o.area] : '');
      if ('ym' in o) store('ym', okM(o.ym || ''));
      links();
    },
    // 選んだ市場（m＝5桁の入切）・ネガポジ（ng）・見る額（v）も、この訪問の間 覚える（①と③が使う。空の字＝はじめの形）。day＝③で見ていた日・見方・30分・値段（住所の印の形のまま。ほかの札へ行って戻っても、同じ画面）
    keep: function (o) { for (var k in o) store(k, o[k]); },
    kept: function () { return { m: read('m'), ng: read('ng'), v: read('v'), day: read('day') }; },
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
  function monthSel(fig) { return fig.querySelector(':is(.sim-panel,.sim-bd,.sim-pk) :is(select.sm-sel,select.sm)'); }
  function areaBtns(fig) { var b = fig.querySelectorAll(':is(.sim-panel,.sim-bd,.sim-pk) :is(button.ar,button.ab)'); return b.length >= 9 ? b : null; }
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
    var s = fig.querySelector(':is(.sim-panel,.sim-bd,.sim-pk) select.sa');
    if (s && s.options.length === 9 && s.selectedIndex !== a) { s.selectedIndex = a; s.dispatchEvent(new Event('change', { bubbles: true })); }
  }
  function figs() { return document.querySelectorAll('figure.c56fig:not([data-sim-tool],[data-sim-day])'); }
  function apply() {
    var st = SIM.get();
    applying = true;
    try {
      figs().forEach(function (f) {
        if (!f.querySelector('.sim-panel,.sim-bd,.sim-pk')) return;
        if (st.area >= 0) setArea(f, st.area);
        if (st.ym) setMonth(f, st.ym);
      });
    } finally { applying = false; }
  }
  // 読み手が図で選んだ物を覚える
  document.addEventListener('click', function (e) {
    if (applying) return;
    var t = e.target.closest ? e.target.closest(':is(.sim-panel,.sim-bd,.sim-pk) button') : null;
    var f = t && t.closest('figure.c56fig:not([data-sim-tool],[data-sim-day])');
    if (!f) return;
    var b = areaBtns(f), i = b ? Array.prototype.indexOf.call(b, t) : -1;
    if (i >= 0 && i < 9) SIM.set({ area: i });
    if (t.matches('.bp,.bn')) setTimeout(function () { var s = monthSel(f); if (s) SIM.set({ ym: ymOf(s.options[s.selectedIndex]) }); }, 0);
  });
  document.addEventListener('change', function (e) {
    if (applying || !e.target.closest) return;
    var f = e.target.closest('figure.c56fig:not([data-sim-tool],[data-sim-day])');
    if (!f || !e.target.closest('.sim-panel,.sim-bd,.sim-pk')) return;
    if (e.target === monthSel(f)) SIM.set({ ym: ymOf(e.target.options[e.target.selectedIndex]) });
    if (e.target.matches('select.sa') && e.target.options.length === 9) SIM.set({ area: e.target.selectedIndex });
  });
  SIM.apply = apply;                                                  // 図を1枚ずつ見せる頁（市場リサーチの入口）が、図を替えた時に呼ぶ
  if (figs().length) apply();
  // 市場・待機・見る額の選びを受け取れない図は、選んである時だけ「全部の市場の額です」の1行を出す（額が替わる訳）
  (function () { var k = SIM.kept(); if (k.m || k.ng || k.v) document.querySelectorAll('.sim-all').forEach(function (x) { x.hidden = false; }); })();

  // ---- スマホの引き出し（条件の板 .sim-bd と、下の帯 .sim-dk）
  (function () {
    var bd = document.querySelector('.sim-bd'), dk = document.querySelector('.sim-dk'), H = document.documentElement;
    if (!bd || !dk) return;
    var fig = bd.closest('.sim-w'), res = fig.querySelector('.sim-res'), txt = dk.querySelector('.x'), y0 = 0, narrow = window.matchMedia('(max-width:767px)');
    var plain = !fig.matches('.sim-page');
    // 1枚の板を、頁の何か所かの段（.sim-w.sim-page・その段で効く物＝data-sim-use）で使う頁（市場リサーチの見通し）。段の外では、板は付いてこない
    var zones = fig.matches('.sim-page') ? [].slice.call(document.querySelectorAll('.sim-w.sim-page')) : [fig], seen = [], zone = fig;
    function enter(z) {
      if (!z || !z.matches('.sim-page')) return;
      zone = z; res = z.querySelector('.sim-res');
      var use = (z.getAttribute('data-sim-use') || '').split(' ');
      bd.querySelectorAll('.sim-g[data-g]').forEach(function (g) { g.hidden = use.indexOf(g.getAttribute('data-g')) < 0; });
      // 広い画面は、板そのものを今の段の左へ移す（引き出しの時は画面の下に固定なので、動かさない）
      var home = narrow.matches ? zones[0] : z, had = bd.contains(document.activeElement) ? document.activeElement : null;
      if (bd.parentNode !== home) { home.insertBefore(bd, home.firstChild); if (had) had.focus({ preventScroll: true }); }
      SIM.use = use; window.dispatchEvent(new Event('sim-zone'));
    }
    SIM.dock = function (t) { txt.textContent = t; };
    // ほかの頁の図（毎月・中身）は、押してある札と月の字をそのまま並べる
    function now() {
      var s = [];
      bd.querySelectorAll('button[aria-pressed="true"]').forEach(function (b) { s.push((b.querySelector('.t') || b).textContent); });
      bd.querySelectorAll('select').forEach(function (x) { if (x.selectedIndex >= 0) s.push(x.options[x.selectedIndex].textContent); });
      SIM.dock(s.join(document.documentElement.lang === 'en' ? ' · ' : '・'));
    }
    if (plain) { now(); ['click', 'change'].forEach(function (v) { bd.addEventListener(v, function () { setTimeout(now, 0); }); }); }
    function open(on) {
      if (on === H.classList.contains('sim-drawer')) return;
      if (on) y0 = scrollY;
      H.classList.toggle('sim-drawer', on); dk.setAttribute('aria-expanded', on ? 'true' : 'false');
      if (on) {
        var t = res.getBoundingClientRect().top;
        if (!fig.matches('.sim-page') || t > 120) window.scrollTo(0, Math.max(0, t + scrollY - 56));   // 段の長い頁は、いま見ている図のまま開く
        bd.querySelector('.sim-x').focus({ preventScroll: true });
      }
      else { if (Math.abs(scrollY - y0) > 40 && y0 < scrollY) window.scrollTo(0, y0); dk.focus({ preventScroll: true }); }
      window.dispatchEvent(new Event('sim-drawer'));
    }
    dk.addEventListener('click', function () { open(true); });
    bd.querySelector('.sim-x').addEventListener('click', function () { open(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && H.classList.contains('sim-drawer')) open(false); });
    narrow.addEventListener('change', function () { enter(zone); if (!narrow.matches) { H.classList.remove('sim-drawer'); dk.setAttribute('aria-expanded', 'false'); } });
    // 帯は、図が見えている間だけ出す（読み物の所では、じゃまをしない）
    var io = window.IntersectionObserver && new IntersectionObserver(function (es) {
      es.forEach(function (e) { var k = seen.indexOf(e.target); if (k >= 0) seen.splice(k, 1); if (e.isIntersecting) seen.push(e.target); });
      var on = seen.length > 0; if (on && seen.indexOf(res) < 0) enter(seen[0].closest('.sim-w')); dk.classList.toggle('away', !on); H.classList.toggle('sim-dkon', on && narrow.matches);
      if (!on && H.classList.contains('sim-drawer')) open(false);
    }, { rootMargin: '-60px 0px -90px 0px' });
    if (io) zones.forEach(function (z) { io.observe(z.querySelector('.sim-res')); });
    enter(fig);
  })();

  // ---- 開く所を開いた時に、中の図を正しい幅で描き直させる
  document.querySelectorAll('details.sim-open').forEach(function (d) {
    d.addEventListener('toggle', function () { if (d.open) window.dispatchEvent(new Event('resize')); });
  });

  // ---- 「これからどうなる？」の表: 過ぎた予定を隠す（組み直しを待たずに落ちる）
  var now = new Date(), today = now.getFullYear() + '-' + ('0' + (now.getMonth() + 1)).slice(-2) + '-' + ('0' + now.getDate()).slice(-2);
  document.querySelectorAll('.sim-plan [data-until]').forEach(function (x) { if (x.getAttribute('data-until') < today) x.hidden = true; });
  // はじめの画面の表は、過ぎた分だけ次の予定を出して、いつも同じ数（data-n）にする
  document.querySelectorAll('.sim-plan .pl-t').forEach(function (t) {
    var left = +t.getAttribute('data-n') || 5;
    t.querySelectorAll('li').forEach(function (x) { x.hidden = x.getAttribute('data-until') < today || left < 1; if (!x.hidden) left -= 1; });
  });
  // 予定の表の題を押すと、畳んである全部の予定を開いて、その予定の所へ（住所の #p-… で来た時も）
  function openPlan() { var m = /^#p-[\w-]+$/.exec(location.hash), e = m && document.getElementById(m[0].slice(1)), d = e && e.closest('details'); if (d && !d.open) { d.open = true; e.scrollIntoView(); } }
  if (document.querySelector('.sim-plan')) { window.addEventListener('hashchange', openPlan); openPlan(); document.querySelector('.sim-plan').addEventListener('click', function (e) { var a = e.target.closest('.pl-t a'); if (a && a.hash === location.hash) { e.preventDefault(); location.hash = ''; location.hash = a.hash; } }); }
})();
