/* 「探している条件を送る」（scripts/build_request_page.py が焼く欄を動かす）。
   トップ: 選んだ条件の記号だけを、次の頁の住所に付ける（個人の情報は扱わない）。
   送る頁（/request・/en/request・/zh-request）: 住所の記号で欄を選んだ形にし、お問い合わせと同じ受け口 /api/contact へ送る。 */
(function () {
  var TXT = {
    ja: { none: '条件を1つ以上選ぶか、ひとことをお書きください。', busy: '送信中...', doneH: '条件を受け付けました', done: '条件に合う案件を3件まで選び、原則1営業日以内に、書いていただいたメールアドレスへお返しします。', to: 'お返事の宛先: ', late: '受付の自動メールはお送りしていません。1営業日を過ぎても届かない時や、宛先が違っている時は、s@scix.co.jp へお知らせください。', more: '売り案件の一覧を見る →', url: 'https://dealroom.scix.co.jp/',
      fail: '送信サーバーが一時的に応答していません。お手数ですが、下のリンクからメールでお送りください（書いていただいた内容は本文に入ります）。', mail: 'メールで送る →' },
    en: { none: 'Please choose at least one condition or write a short note.', busy: 'Sending...', doneH: 'We have received your criteria', done: 'We will pick up to three matching projects and reply to your email, normally within one business day.', to: 'We will reply to: ', late: 'We do not send an automatic confirmation email. If the address is wrong, or you have not heard from us after one business day, please write to s@scix.co.jp.', more: 'Browse projects for sale →', url: 'https://dealroom.scix.co.jp/en',
      fail: 'Our server is not responding right now. Please use the link below to send the same details by email.', mail: 'Send by email →' },
    zh: { none: '请至少选择一个条件，或填写补充说明。', busy: '发送中...', doneH: '已收到您的条件', done: '我们最多挑选3个符合条件的项目，原则上在1个工作日内回复到您填写的邮箱。', to: '回复邮箱：', late: '我们不会自动发送确认邮件。如果邮箱有误，或超过1个工作日仍未收到回复，请联系 s@scix.co.jp。', more: '查看在售项目（英文）→', url: 'https://dealroom.scix.co.jp/en',
      fail: '服务器暂时没有响应。请点击下方链接，用邮件发送相同内容。', mail: '用邮件发送 →' }
  };
  var LANG_JA = { ja: '日本語', en: '英語', zh: '中国語' };
  var KEYS = ['volt', 'sale', 'size', 'when', 'budget'];

  function each(list, fn) { for (var i = 0; i < list.length; i++) fn(list[i]); }
  function sel(box, k) { return box.querySelector('select[data-k="' + k + '"]'); }
  function areas(box) { var a = []; each(box.querySelectorAll('.rq-chip[aria-pressed="true"]'), function (c) { a.push(c); }); return a; }
  function codes(box) {
    var out = [], a = areas(box);
    if (a.length) out.push(['area', a.map(function (c) { return c.getAttribute('data-v'); }).join('.')]);
    each(KEYS, function (k) { var s = sel(box, k); if (s && s.value) out.push([k, s.value]); });
    return out;
  }
  function wire(box, changed) {
    each(box.querySelectorAll('.rq-chip'), function (c) {
      c.addEventListener('click', function () { c.setAttribute('aria-pressed', c.getAttribute('aria-pressed') === 'true' ? 'false' : 'true'); changed(); });
    });
    each(box.querySelectorAll('select[data-k]'), function (s) { s.addEventListener('change', changed); });
  }

  var topBox = document.querySelector('[data-rq="top"]');
  if (topBox) {
    var go = topBox.querySelector('.rq-go'), base = go.getAttribute('href');
    var sync = function () {
      var q = codes(topBox).map(function (p) { return p[0] + '=' + p[1]; }).join('&');
      go.setAttribute('href', base + (q ? '?' + q : ''));
    };
    wire(topBox, sync);
    sync();
    window.addEventListener('pageshow', sync);   // 戻るボタンで、ブラウザが選んだ形を戻した時
  }

  var form = document.querySelector('form[data-rq="form"]');
  if (!form) return;
  var lang = form.getAttribute('data-lang') || 'ja', tx = TXT[lang] || TXT.ja;
  var err = document.getElementById('rqErr');
  try {
    var q = new URLSearchParams(window.location.search);
    var want = '.' + (q.get('area') || '') + '.';
    each(form.querySelectorAll('.rq-chip'), function (c) { if (want.indexOf('.' + c.getAttribute('data-v') + '.') !== -1) c.setAttribute('aria-pressed', 'true'); });
    each(KEYS, function (k) {
      var s = sel(form, k), v = q.get(k);
      if (s && v) each(s.options, function (o) { if (o.value === v) s.value = v; });
    });
  } catch (e) { /* 古いブラウザ＝選び直してもらう */ }
  wire(form, function () { err.hidden = true; });

  // 入力の控え（/form-keep.js）。トップで選んだ条件が住所に付いている時は、条件はそちらを使い、ひとことだけ戻す
  var kept = window.ScixKeep && window.ScixKeep.draft(form, {
    lang: lang, skip: codes(form).length ? ['_x'] : [],
    extra: {
      get: function () { var c = codes(form); return c.length ? c : null; },
      set: function (saved) {
        each(saved, function (p) {
          if (p[0] === 'area') each(form.querySelectorAll('.rq-chip'), function (c) { if (('.' + p[1] + '.').indexOf('.' + c.getAttribute('data-v') + '.') !== -1) c.setAttribute('aria-pressed', 'true'); });
          else { var s = sel(form, p[0]); if (s) s.value = p[1]; }
        });
        return codes(form).length > 0;
      }
    }
  });
  function copyRows() {   // 受付の写し（画面の言葉のまま）
    var out = [], a = areas(form), l = form.querySelector('.rq-area .rq-l');
    if (a.length) out.push([l.textContent, a.map(function (c) { return c.textContent; }).join('・')]);
    each(KEYS, function (k) { var s = sel(form, k); if (s && s.value) out.push([s.parentNode.querySelector('.rq-l').textContent, s.options[s.selectedIndex].textContent]); });
    if (val('note')) out.push([form.querySelector('label[for="rqNote"]').textContent, val('note')]);
    return out;
  }

  function val(n) { return String((form.elements[n] || {}).value || '').trim(); }
  function message() {
    var L = ['【探している条件】（サイトの「探している条件を送る」から）'], a = areas(form);
    if (a.length) L.push('エリア: ' + a.map(function (c) { return c.getAttribute('data-ja'); }).join('・'));
    each(KEYS, function (k) {
      var s = sel(form, k);
      if (s && s.value) L.push(s.getAttribute('data-ja') + ': ' + s.options[s.selectedIndex].getAttribute('data-ja'));
    });
    L.push('ページの言葉: ' + (LANG_JA[lang] || lang));
    L.push('条件の印: ' + (codes(form).map(function (p) { return p[0] + '=' + p[1]; }).join(';') || 'なし'));
    if (val('note')) L.push('ひとこと: ' + val('note'));
    return L.join('\n');
  }

  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    if (!codes(form).length && !val('note')) { err.textContent = tx.none; err.hidden = false; return; }
    var btn = form.querySelector('.submit-btn'), orig = btn.innerHTML, settled = false, timer = null;
    var email = val('email');
    var data = {
      inquiry: '買いたい（条件に合う案件の希望）', name: email.split('@')[0], company: val('company'), email: email,   // お名前の欄は無い＝アドレスの @ の前（名簿の決まり）
      message: message(), _form: 'request', intent: 'buyer', _honey: val('_honey')
    };
    if (window.ScixKeep) data['受付番号'] = window.ScixKeep.no();
    each(form.querySelectorAll('input[type=hidden]'), function (h) { if (h.name) data[h.name] = h.value; });   // どこから来たか（header.js の 7d が足す隠し欄）
    function fail(reason) {
      if (timer) clearTimeout(timer);
      if (settled) return;
      settled = true;
      try { if (window.gtag) gtag('event', 'form_error', { form_type: 'request', reason: reason }); } catch (e) {}
      btn.innerHTML = orig; btn.disabled = false;
      err.textContent = tx.fail + ' ';
      var m = document.createElement('a');
      m.href = 'mailto:s@scix.co.jp?subject=' + encodeURIComponent('探している条件（' + data.company + '）') + '&body=' + encodeURIComponent(data.company + '\n' + email + '\n\n' + data.message);
      m.textContent = tx.mail;
      err.appendChild(m); err.hidden = false;
    }
    err.hidden = true;
    btn.textContent = tx.busy; btn.disabled = true;
    timer = setTimeout(function () { fail('timeout'); }, 25000);
    try {
      fetch(form.getAttribute('action'), { method: 'POST', body: JSON.stringify(data), headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' } })
        .then(function (r) { if (!r.ok) throw new Error('http_' + r.status); return r.json(); })
        .then(function (r) {
          if (!r || (r.success !== true && r.success !== 'true')) throw new Error('response');
          if (settled) return;
          settled = true; clearTimeout(timer);
          try { if (window.gtag) gtag('event', 'generate_lead', { form_type: 'request', intent: 'buyer', page_lang: document.documentElement.lang || lang, transport_type: 'beacon' }); } catch (e) {}
          var d = document.getElementById('rqDone'), h = document.createElement('h2'), p = document.createElement('p'), a = document.createElement('a');
          h.textContent = tx.doneH; p.textContent = tx.done; a.textContent = tx.more; a.href = tx.url; a.target = '_top'; a.className = 'rq-go';
          a.setAttribute('data-cta', 'request-done'); a.setAttribute('data-cta-target', 'market');
          var t = document.createElement('p'), l = document.createElement('p');
          t.textContent = tx.to; t.appendChild(document.createElement('b')).textContent = email; t.style.overflowWrap = 'anywhere';
          l.textContent = tx.late;
          d.appendChild(h); d.appendChild(p); d.appendChild(t); d.appendChild(l);
          if (window.ScixKeep) { window.ScixKeep.show(d, lang, { no: window.ScixKeep.no(), rows: copyRows() }); if (kept) kept.clear(); }
          d.appendChild(a);
          each(document.querySelectorAll('.fk-back'), function (n) { n.parentNode.removeChild(n); });   // 「前に入れた内容を戻しました」の知らせは、送った後には要らない
          form.hidden = true; d.hidden = false; d.focus();
          try { d.scrollIntoView({ block: 'center' }); } catch (e) {}
        })
        .catch(function (e) { fail(String((e && e.message) || 'network').slice(0, 40)); });
    } catch (e) { fail('exception'); }
  });
})();
