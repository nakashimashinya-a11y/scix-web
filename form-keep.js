/* お問い合わせ・売却査定・条件を送る（日英中）で使う「入力の控え」と「受付の写し」（2026-12-27）。
   控え: 打つたびに、この端末のブラウザに残し、開き直したら戻す。送れたら消す・14日で消える。
         名前・会社名・電話・メールアドレス・部署・役職は控えない。自由に書く欄は、名前が混じるので、このタブの中だけ（閉じたら消える）。
   写し: 送った後の画面に、受付の番号と、送った中身を出す（名前と連絡先は出さない）。番号は送る中身にも「受付番号」で入れるので、当社に届く通と合う。
   どちらも外へは何も送らない。控えられないブラウザでは、何も出さずに今までどおり動く。 */
(function () {
  'use strict';
  var DAYS = 14;
  var PERSONAL = /^(name|company|email|phone|tel|department|title|_.*)$/;
  var FREE = /^(message|note)$/;
  var T = {
    ja: { back: '前に入れた内容を戻しました。お名前・ご連絡先と資料は、もう一度入れてください。', clear: '消して、初めから',
          no: '受付番号', sub: 'お電話やメールでお尋ねの時は、この番号をお伝えください。', copy: '送った内容の写しを見る', hint: 'お名前とご連絡先は、ここには出していません。写しが要る方は、この画面を保存してください。', files: '資料', n: '本', mail: '受け付けの控えを、ご記入のメールアドレスにお送りしました。' },
    en: { back: 'We put back what you entered before. Please enter your name and contact details, and add your files, again.', clear: 'Clear and start over',
          no: 'Reference number', sub: 'Please quote this number if you call or write to us about this message.', copy: 'See a copy of what you sent', hint: 'Your name and contact details are not shown here. If you need a copy, please save this page.', files: 'Files', n: '', mail: 'We have emailed a copy of your submission to the address you entered.' },
    zh: { back: '已恢复您之前填写的内容。姓名、联系方式和资料，请重新填写和上传。', clear: '清除并重新填写',
          no: '受理编号', sub: '来电或来信询问时，请告知此编号。', copy: '查看所提交内容的副本', hint: '此处不显示您的姓名和联系方式。如需留存，请保存本页面。', files: '资料', n: '份', mail: '我们已将受理回执发送到您填写的邮箱。' }
  };
  function store(kind) { try { var s = window[kind]; s.setItem('scix_t', '1'); s.removeItem('scix_t'); return s; } catch (e) { return null; } }
  var L = store('localStorage'), S = store('sessionStorage');
  function read(s, k) { try { return s ? JSON.parse(s.getItem(k) || 'null') : null; } catch (e) { return null; } }
  function write(s, k, v) { try { if (s) { if (v) s.setItem(k, JSON.stringify(v)); else s.removeItem(k); } } catch (e) { /* いっぱい・使えない */ } }
  function text(el) { return el ? String(el.textContent || '').replace(/\s+/g, ' ').replace(/^\s+|\s+$/g, '') : ''; }
  function css() {
    if (document.getElementById('fk-css')) return;
    var s = document.createElement('style');
    s.id = 'fk-css';
    s.textContent = '.fk-back{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;margin:0 0 20px;padding:12px 16px;border:2px solid #7EA2EE;border-radius:10px;background:#F6F9FF;color:#1F2A48;font-size:14px;line-height:1.7}' +
      '.fk-back span{flex:1 1 240px}.fk-back button{min-height:44px;padding:8px 16px;border:2px solid #1D4ED8;border-radius:10px;background:#fff;color:#1D4ED8;font:inherit;font-weight:700;cursor:pointer}' +
      '.fk-rc{margin:16px 0 24px;padding:14px 16px;border:1px solid #C9D6F2;border-radius:12px;background:#F6F9FF;color:#1F2A48;font-size:14px;line-height:1.7;text-align:left}' +
      '.fk-rc p{margin:0}.fk-rc .fk-no{font-size:16px}.fk-rc .fk-no b{font-size:20px;letter-spacing:.04em;margin-left:8px;white-space:nowrap}' +
      '.fk-rc details{margin-top:10px}.fk-rc summary{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:44px;padding:8px 14px;border:2px solid #1D4ED8;border-radius:10px;background:#fff;color:#1D4ED8;font-weight:700;cursor:pointer;list-style:none}' +
      '.fk-rc summary::-webkit-details-marker{display:none}.fk-rc summary::after{content:"＋";font-weight:800}.fk-rc details[open] summary::after{content:"−"}' +
      '.fk-rc dl{margin:10px 0 0}.fk-rc dt{font-size:12.5px;color:#4A5468;margin-top:8px}.fk-rc dd{margin:0;font-size:14.5px;white-space:pre-wrap;overflow-wrap:anywhere}.fk-rc .fk-hint{margin-top:10px;font-size:12.5px;color:#4A5468}' +
      '.fk-back button:focus-visible,.fk-rc summary:focus-visible{outline:3px solid #C2560A;outline-offset:2px}';
    document.head.appendChild(s);
  }

  /* 欄の控えの鍵。名前の無い欄は data-ik（年・月）か、選ぶ箱の値。控えない欄は '' */
  function keyOf(el) {
    var t = (el.type || '').toLowerCase();
    if (/^(hidden|password|file|submit|button|reset)$/.test(t)) return '';
    var k = el.name || el.getAttribute('data-ik') || (t === 'checkbox' ? 'cb_' + el.value : '');
    return PERSONAL.test(k) ? '' : k;
  }
  function fire(el) {
    var ev;
    try { ev = new Event('change', { bubbles: true }); } catch (e) { ev = document.createEvent('Event'); ev.initEvent('change', true, true); }
    el.dispatchEvent(ev);
  }

  /* opts: { lang, at: 知らせを前に置く要素, skip: 戻さない欄の鍵の並び, extra: { get, set }（欄でない物の控え） } */
  function draft(form, opts) {
    var key = 'scix_draft:' + window.location.pathname.replace(/\.html$/, ''), t = T[opts.lang] || T.ja, skip = opts.skip || [];
    var timer = null, off = false, first = null;
    function take() {
      var kept = {}, free = {}, ask = '';
      for (var i = 0; i < form.elements.length; i++) {
        var el = form.elements[i], k = keyOf(el), ty = (el.type || '').toLowerCase();
        if (!k || el.disabled) continue;
        if (k === 'inquiry') { if (el.checked) ask = el.value; }   // 用件は、ほかに入れた物がある時だけ控える
        else if (ty === 'radio') { if (el.checked && first[k] !== el.value) kept[k] = el.value; }
        else if (ty === 'checkbox') { if (el.checked) kept[k] = 1; }
        else if (el.value && el.value !== first[k]) (FREE.test(k) ? free : kept)[k] = el.value;
      }
      var x = opts.extra && opts.extra.get();
      if (x) kept._x = x;
      if (ask && (some(kept) || some(free))) kept.inquiry = ask;
      return { kept: kept, free: free };
    }
    function some(o) { for (var k in o) return true; return false; }
    function save() {
      if (off) return;
      var v = take();
      write(L, key, some(v.kept) ? { at: Date.now(), v: v.kept } : null);
      write(S, key, some(v.free) ? v.free : null);
    }
    function clear() { off = true; if (timer) clearTimeout(timer); write(L, key, null); write(S, key, null); }

    // 開いた時の値（初めから入っている値は、控えたことにしない）
    first = {};
    for (var i = 0; i < form.elements.length; i++) {
      var e0 = form.elements[i], k0 = keyOf(e0);
      if (k0 && (!/^(radio|checkbox)$/.test(e0.type) || e0.checked)) first[k0] = e0.value;
    }

    var saved = read(L, key), free = read(S, key), put = 0;
    if (saved && !(Date.now() - saved.at < DAYS * 864e5)) { write(L, key, null); saved = null; }
    var vals = (saved && saved.v) || {};
    for (var f in free || {}) vals[f] = free[f];
    function restore(pass) {   // 用件・渡し方を先に戻す（それで出る欄があるため）
      for (var i = 0; i < form.elements.length; i++) {
        var el = form.elements[i], k = keyOf(el), ty = (el.type || '').toLowerCase();
        if (!k || !(k in vals) || skip.indexOf(k) !== -1) continue;
        if ((k === 'inquiry' ? 0 : k === 'stage' ? 1 : 2) !== pass) continue;
        if (ty === 'radio') { if (el.value === vals[k] && !el.checked) { el.checked = true; fire(el); put++; } }
        else if (ty === 'checkbox') { if (!el.checked) { el.checked = true; fire(el); put++; } }
        else if (el.value === (first[k] || '') && !(FREE.test(k) && el.value)) { el.value = vals[k]; if (el.value) { fire(el); put++; } }
      }
    }
    restore(0); restore(1); restore(2);
    if (opts.extra && vals._x && skip.indexOf('_x') === -1 && opts.extra.set(vals._x)) put++;
    if (put) {
      css();
      var note = document.createElement('div'), b = document.createElement('button');
      note.className = 'fk-back';
      note.setAttribute('role', 'status');
      note.appendChild(document.createElement('span')).textContent = t.back;
      b.type = 'button';
      b.textContent = t.clear;
      b.addEventListener('click', function () { clear(); window.location.reload(); });
      note.appendChild(b);
      var at = opts.at || form;
      at.parentNode.insertBefore(note, at);
    }
    function later() { if (timer) clearTimeout(timer); timer = setTimeout(save, 300); }
    form.addEventListener('input', later);
    form.addEventListener('change', later);
    form.addEventListener('click', later);
    window.addEventListener('pagehide', save);
    return { clear: clear, save: save };
  }

  var number = '';
  /* 受付の番号（この頁を開いている間は同じ＝送り直しても番号は変わらない）。読み違える字（0 O 1 I）は使わない */
  function no() {
    if (number) return number;
    var d = new Date(), c = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ', r = '';
    for (var i = 0; i < 4; i++) {
      var n;
      try { n = window.crypto.getRandomValues(new Uint8Array(1))[0]; } catch (e) { n = Math.floor(Math.random() * 256); }
      r += c.charAt(n % 32);
    }
    number = 'W' + ('0' + (d.getMonth() + 1)).slice(-2) + ('0' + d.getDate()).slice(-2) + '-' + r;
    return number;
  }

  /* 画面の言葉のまま、送った中身を [欄の名, 値] の並びにする（名前と連絡先は入れない） */
  function lines(form, labels) {
    var out = [], at = {};
    for (var i = 0; i < form.elements.length; i++) {
      var el = form.elements[i], k = keyOf(el), ty = (el.type || '').toLowerCase(), v;
      if (!k || el.disabled) continue;
      if (ty === 'radio' || ty === 'checkbox') {
        if (!el.checked) continue;
        v = el.getAttribute('data-copy') || text(el.closest('label') || el.parentNode);
      }
      else if (el.tagName === 'SELECT') v = el.value ? text(el.options[el.selectedIndex]) + (el.getAttribute('data-unit') || '') : '';
      else v = String(el.value || '').replace(/^\s+|\s+$/g, '');
      if (!v) continue;
      var g = el.closest('.form-group, fieldset, .inquiry-types, .rq-sel'), h = g && g.querySelector('legend, .rq-l, label');
      var name = el.getAttribute('data-l') || (labels && labels[k]) || text(h).replace(/\*/g, '');
      if (name in at) out[at[name]][1] += (ty === 'checkbox' ? '・' : ' ') + v;
      else { at[name] = out.length; out.push([name, v]); }
    }
    return out;
  }

  /* 送れた後: お礼の頁へ渡す（このタブの中だけ） */
  function sent(rows, files, mail) { write(S, 'scix_receipt', { no: no(), rows: rows, files: files || 0, mail: !!mail }); }   // mail＝控えのメールが本人へ出た（売却・査定の時だけ・受け口の返事で決まる）

  /* 番号と写しを box の中に描く。r が無ければ、このタブの控えから。無ければ何もしない */
  function show(box, lang, r) {
    r = r || read(S, 'scix_receipt');
    if (!box || !r || !r.no) return false;
    var t = T[lang] || T.ja, auto = document.getElementById('autoNote');
    if (r.mail && auto) auto.textContent = t.mail;   // 「受付の自動メールはお送りしていません」の文を替える
    css();
    var d = document.createElement('div'), p = document.createElement('p');
    d.className = 'fk-rc';
    p.className = 'fk-no';
    p.textContent = t.no;
    p.appendChild(document.createElement('b')).textContent = r.no;
    d.appendChild(p);
    d.appendChild(document.createElement('p')).textContent = t.sub;
    var rows = (r.rows || []).slice();
    if (r.files) rows.push([t.files, r.files + t.n]);
    if (rows.length) {
      var de = document.createElement('details'), dl = document.createElement('dl');
      de.appendChild(document.createElement('summary')).textContent = t.copy;
      for (var i = 0; i < rows.length; i++) {
        dl.appendChild(document.createElement('dt')).textContent = rows[i][0];
        dl.appendChild(document.createElement('dd')).textContent = rows[i][1];
      }
      de.appendChild(dl);
      var h = de.appendChild(document.createElement('p'));
      h.className = 'fk-hint';
      h.textContent = t.hint;
      d.appendChild(de);
    }
    box.appendChild(d);
    box.hidden = false;
    return true;
  }

  /* 欄の中で Enter を押しただけでは送らない（2026-12-30・入力の途中で送られた、という声）。送るのは送信のボタンだけ。
     自由に書く欄（改行）・ボタン・漢字の確定の Enter は今までどおり */
  document.addEventListener('keydown', function (ev) {
    var el = ev.target;
    if (ev.key !== 'Enter' || ev.isComposing || !el || el.tagName !== 'INPUT' || /^(submit|button|image|reset|file)$/i.test(el.type || '')) return;
    if (el.form && el.form.getAttribute('action') === '/api/contact') ev.preventDefault();
  });

  window.ScixKeep = { draft: draft, no: no, lines: lines, sent: sent, show: show };
})();
