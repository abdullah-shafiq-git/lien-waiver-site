/*!
 * US Statutory Lien Waiver Generator — client-side engine.
 * Everything runs in the browser. No form data is sent anywhere.
 */
(function (root) {
  'use strict';

  /* =====================================================================
   * CONFIG — edit these before deploying
   * ===================================================================== */
  // Paste your Gumroad / Paddle / Lemon Squeezy checkout link here.
  var CHECKOUT_URL = ['https://', 'chabdullah1', '.gumroad', '.com/l/lien-waiver-unlock?wanted=true'].join('');
  var PRICE_LABEL = '$9';
  // Unlock keys look like LW27-XXXX-XXXX-XXXX (last character is a checksum).
  // Generate keys with:  python3 keygen.py 25     (see keygen.py; keep UNLOCK_SALT in sync)
  var UNLOCK_PREFIX = 'LW27';
  var UNLOCK_SALT = 48611;
  // Optional explicit allow-list of receipt codes (uppercase). Leave empty to use the checksum format only.
  var UNLOCK_KEYS = [];
  // How long an unlock stays active in this browser.
  var UNLOCK_VALID_HOURS = 24;
  // NOTE: any client-side check is a deterrent, not DRM. For hard enforcement, issue single-use
  // keys from your checkout provider and rotate UNLOCK_SALT / UNLOCK_KEYS regularly.

  var STORE_PROFILE = 'lw27_profile';
  var STORE_UNLOCK = 'lw27_unlock';
  var PROFILE_FIELDS = ['claimant_name', 'claimant_address', 'claimant_phone', 'claimant_license', 'signer_name', 'signer_title'];
  var ALPHA = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';

  /* =====================================================================
   * Pure helpers (also used by the Node test harness)
   * ===================================================================== */
  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function fmtMoney(v) {
    var raw = String(v == null ? '' : v).replace(/[^0-9.\-]/g, '');
    if (raw === '' || raw === '.' || raw === '-') return '';
    var n = parseFloat(raw);
    if (isNaN(n)) return '';
    return '$' + n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  function fmtDate(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '');
    if (!m) return '';
    return MONTHS[parseInt(m[2], 10) - 1] + ' ' + parseInt(m[3], 10) + ', ' + m[1];
  }

  function checksumChar(payload11) {
    var s = UNLOCK_SALT;
    for (var i = 0; i < payload11.length; i++) {
      s = (s * 31 + (ALPHA.indexOf(payload11.charAt(i)) + 1) * (i + 1)) % 32749;
    }
    return ALPHA.charAt(s % 32);
  }

  function makeKey(payload11) {
    var c = payload11 + checksumChar(payload11);
    return UNLOCK_PREFIX + '-' + c.slice(0, 4) + '-' + c.slice(4, 8) + '-' + c.slice(8, 12);
  }

  function isValidKey(input) {
    var k = String(input || '').toUpperCase().replace(/\s+/g, '');
    if (!k) return false;
    if (UNLOCK_KEYS.indexOf(k) !== -1) return true;
    if (k.indexOf(UNLOCK_PREFIX + '-') !== 0 && k.indexOf(UNLOCK_PREFIX) !== 0) return false;
    var body = k.slice(UNLOCK_PREFIX.length).replace(/-/g, '');
    if (body.length !== 12) return false;
    for (var i = 0; i < body.length; i++) if (ALPHA.indexOf(body.charAt(i)) === -1) return false;
    return checksumChar(body.slice(0, 11)) === body.charAt(11);
  }

  /* =====================================================================
   * Document renderer: values + context -> printable waiver HTML
   * ===================================================================== */
  function renderDoc(v, ctx, D) {
    var st = D.states[ctx.state];
    var fd = st.forms[ctx.form];
    var fm = D.forms[ctx.form];
    var isFinal = fm.final, isCond = fm.conditional;

    function tx(key) {
      var t = (v[key] || '').trim();
      return t ? '<span class="v">' + esc(t) + '</span>' : '<span class="blank"></span>';
    }
    function money(key) {
      var t = fmtMoney(v[key]);
      return t ? '<span class="mono">' + esc(t) + '</span>' : '<span class="blank"></span>';
    }
    function date(key) {
      var t = fmtDate(v[key]);
      return t ? '<span class="mono">' + esc(t) + '</span>' : '<span class="blank"></span>';
    }
    var ownerHtml = (v.owner_name || '').trim() ? tx('owner_name') : tx('customer_name');
    var countyHtml = (v.county_apn || '').trim() ? ', ' + esc(v.county_apn.trim()) : '';

    var tokens = {
      claimant: tx('claimant_name'),
      customer: tx('customer_name'),
      owner: ownerHtml,
      project: tx('project_name'),
      project_address: tx('project_address'),
      county_clause: countyHtml,
      through_date: date('through_date'),
      amount: money('amount'),
      check_maker: tx('check_maker'),
      release_scope: esc(st.release_scope),
      state_name: esc(st.name),
      statute: esc(st.citation)
    };
    function fill(tpl) {
      return tpl.replace(/\{\{(\w+)\}\}/g, function (_, k) { return tokens.hasOwnProperty(k) ? tokens[k] : ''; });
    }

    var h = [];
    h.push('<div class="stline">State of ' + esc(st.name) + ' &middot; <span class="mono">' + esc(fd.statute_ref) + '</span></div>');
    h.push('<h1 class="dt">' + esc(fd.title) + '</h1>');
    if (fd.notice) {
      h.push('<div class="notice' + (st.notice_large && !isCond ? ' xl' : '') + '">' + esc(fd.notice) + '</div>');
    }
    h.push('<div class="verify"><b>DRAFT WORDING, NOT THE STATUTORY FORM:</b> the body text below is a paraphrase. Replace it with the official form text before signing or relying on it.<br><b>STATUTORY NOTICE:</b> Verify the exact statutory text of this form against the current <span class="mono">' + esc(st.citation) +
      '</span> before execution. ' + esc(st.warning) + '</div>');

    // info table
    var rows = [];
    var claimantLines = [];
    if ((v.claimant_name || '').trim()) claimantLines.push('<b>' + esc(v.claimant_name.trim()) + '</b>');
    if ((v.claimant_address || '').trim()) claimantLines.push(esc(v.claimant_address.trim()).replace(/\n/g, '<br>'));
    var contact = [];
    if ((v.claimant_phone || '').trim()) contact.push('Tel <span class="mono">' + esc(v.claimant_phone.trim()) + '</span>');
    if ((v.claimant_license || '').trim()) contact.push('Lic. # <span class="mono">' + esc(v.claimant_license.trim()) + '</span>');
    if (contact.length) claimantLines.push(contact.join(' &nbsp;|&nbsp; '));
    rows.push(['Claimant', claimantLines.length ? claimantLines.join('<br>') : '<span class="blank"></span>']);
    rows.push(['Customer (hiring party)', tx('customer_name')]);
    rows.push(['Property owner', ownerHtml]);
    rows.push(['Job / project', tx('project_name')]);
    rows.push(['Property address', tx('project_address') + countyHtml]);
    if (!isFinal) rows.push(['Through date', date('through_date')]);
    rows.push([isFinal ? 'Final payment amount' : 'Progress payment amount', money('amount')]);
    if (isCond) rows.push(['Check maker', tx('check_maker')]);
    rows.push(['Check / invoice no.', (v.check_ref || '').trim() ? '<span class="mono">' + esc(v.check_ref.trim()) + '</span>' : '<span class="blank"></span>']);
    h.push('<table class="info">' + rows.map(function (r) { return '<tr><td>' + r[0] + '</td><td>' + r[1] + '</td></tr>'; }).join('') + '</table>');

    // body
    var tpls = D.families[st.family][ctx.form];
    tpls.forEach(function (t) { h.push('<p>' + fill(t) + '</p>'); });

    // exceptions
    var exc = [];
    var ret = fmtMoney(v.retention_amount);
    if (ret) exc.push('Unpaid retention: <span class="mono">' + esc(ret) + '</span>.');
    if ((v.exceptions_desc || '').trim()) exc.push(esc(v.exceptions_desc.trim()).replace(/\n/g, '<br>'));
    h.push('<div class="exc"><b>Exceptions / disputed claims / unpaid retention</b><br>' + (exc.length ? exc.join('<br>') : 'None.') + '</div>');

    // signature
    var sigInner = '';
    if (ctx.sigMode === 'draw' && ctx.sigImg) sigInner = '<img alt="Signature" src="' + ctx.sigImg + '">';
    else if (ctx.sigMode === 'type') {
      var typed = (ctx.sigText || v.signer_name || '').trim();
      if (typed) sigInner = '<span class="sigscript">' + esc(typed) + '</span>';
    }
    var signerLine = (v.signer_name || '').trim();
    h.push('<div class="sigblock">' +
      '<div><div class="sigline">' + sigInner + '</div><div class="cap">Signature of claimant or authorized agent' + (st.seal_block ? ' (SEAL)' : '') + '</div></div>' +
      '<div><div class="val">' + (fmtDate(v.sign_date) ? '<span class="mono">' + esc(fmtDate(v.sign_date)) + '</span>' : '&nbsp;') + '</div><div class="cap">Date signed</div></div>' +
      '<div><div class="val">' + (signerLine ? esc(signerLine) : '&nbsp;') + '</div><div class="cap">Printed name</div></div>' +
      '<div><div class="val">' + ((v.signer_title || '').trim() ? esc(v.signer_title.trim()) : '&nbsp;') + '</div><div class="cap">Title</div></div>' +
      '<div style="grid-column:1/-1"><div class="val">' + ((v.claimant_name || '').trim() ? esc(v.claimant_name.trim()) : '&nbsp;') + '</div><div class="cap">Claimant company</div></div>' +
      '</div>');

    // Georgia witness + seal
    if (st.witness_block) {
      h.push('<div class="witness"><h2>Execution &mdash; ' + esc(st.name) + '</h2>' +
        '<p>Signed, sealed and delivered in the presence of:</p>' +
        '<div class="sigblock"><div><div class="sigline"></div><div class="cap">Unofficial witness</div></div>' +
        '<div><div class="sigline"></div><div class="cap">Notary public (may be used in lieu of corporate seal) &mdash; commission expires</div></div></div></div>');
    }

    // Notary block(s)
    var wantNotary = st.notary_block === 'auto' || (st.notary_block === 'optional_pre2022' && ctx.txPre2022);
    if (wantNotary) {
      var count = (st.double_notary_final && isFinal) ? 2 : 1;
      for (var i = 1; i <= count; i++) {
        h.push('<div class="notary"><h2>Notary Public Acknowledgment' + (count > 1 ? ' (' + i + ' of ' + count + ')' : '') + '</h2>' +
          '<p>STATE OF <span class="ln"></span> &nbsp; COUNTY OF <span class="ln"></span></p>' +
          '<p>Sworn to (or affirmed) and subscribed before me this <span class="ln" style="min-width:50px"></span> day of <span class="ln"></span>, 20<span class="ln" style="min-width:36px"></span>, by ' +
          (signerLine ? '<b>' + esc(signerLine) + '</b>' : '<span class="ln"></span>') + (st.name ? ', on behalf of the claimant,' : '') +
          ' who is personally known to me or who has produced <span class="ln"></span> as identification.</p>' +
          '<div class="sigblock"><div><div class="sigline"></div><div class="cap">Notary Public (signature and seal)</div></div>' +
          '<div><div class="val">&nbsp;</div><div class="cap">My commission expires</div></div></div></div>');
      }
    }

    h.push('<div class="foot">Prepared with US Statutory Lien Waiver Generator &middot; document formatting only; not legal advice. Statutory reference: <span class="mono">' + esc(st.citation) + '</span>.</div>');

    var wm = ctx.unlocked ? '' : '<div class="wm" aria-hidden="true"><span>DRAFT PREVIEW &mdash; NOT FOR FINAL EXECUTION</span></div>';
    return wm + h.join('');
  }

  /* exports for tests */
  var api = { esc: esc, fmtMoney: fmtMoney, fmtDate: fmtDate, makeKey: makeKey, isValidKey: isValidKey, renderDoc: renderDoc, checksumChar: checksumChar };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.LW = api;
  if (typeof document === 'undefined') return;

  document.addEventListener('DOMContentLoaded', function () {
    var y = String(new Date().getFullYear());
    document.querySelectorAll('[data-current-year]').forEach(function (el) { el.textContent = y; });
  });

  /* =====================================================================
   * Browser UI
   * ===================================================================== */
  var D = root.LW_DATA;
  var body = document.body;
  var sheet = document.getElementById('sheet');
  if (!D || !sheet) return;

  var cur = {
    state: body.getAttribute('data-state') || 'california',
    form: body.getAttribute('data-form') || 'conditional-progress',
    sigMode: 'type', sigImg: null, sigText: '', txPre2022: false
  };
  if (!D.states[cur.state]) cur.state = 'california';
  if (!D.forms[cur.form]) cur.form = 'conditional-progress';

  var $ = function (id) { return document.getElementById(id); };
  var FIELD_IDS = ['claimant_name', 'claimant_address', 'claimant_phone', 'claimant_license', 'customer_name', 'owner_name', 'project_name', 'project_address',
    'county_apn', 'through_date', 'amount', 'check_maker', 'check_ref', 'retention_amount', 'exceptions_desc', 'signer_name', 'signer_title', 'sign_date'];

  function store(k, val) { try { if (val == null) localStorage.removeItem(k); else localStorage.setItem(k, val); } catch (e) { /* storage blocked */ } }
  function load(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }

  function values() {
    var v = {};
    FIELD_IDS.forEach(function (id) { var el = $(id); v[id] = el ? el.value : ''; });
    return v;
  }

  function toast(msg) {
    var t = document.createElement('div');
    t.className = 'toast'; t.setAttribute('role', 'status'); t.textContent = msg;
    document.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 2400);
  }

  /* ---- unlock ---- */
  function unlockActive() {
    var raw = load(STORE_UNLOCK);
    if (!raw) return false;
    try {
      var o = JSON.parse(raw);
      if (!o || !o.key || !isValidKey(o.key)) return false;
      return (Date.now() - o.ts) < UNLOCK_VALID_HOURS * 3600 * 1000;
    } catch (e) { return false; }
  }
  function applyUnlock() {
    var on = unlockActive();
    body.classList.toggle('unlocked', on);
    var s = $('lw-status'); if (s) s.textContent = on ? 'CLEAN PDF UNLOCKED' : 'FREE PREVIEW \u2022 WATERMARKED';
    var p = $('btn-print'); if (p) p.textContent = on ? 'Print / Save Clean PDF' : 'Print / Save Watermarked PDF (free)';
    render();
  }
  async function tryUnlock(key) {
    var clean = String(key || '').trim();
    if (!clean) {
      window.__lwLastErr = 'Please paste your license key first.';
      return false;
    }
    if (validKey(clean)) {
      store(STORE_UNLOCK, JSON.stringify({ key: clean.toUpperCase().replace(/\s+/g, ''), ts: Date.now() }));
      applyUnlock();
      return true;
    }
    var verifyUrl = ['https://', 'api', '.gumroad', '.com/v2/licenses/verify'].join('');
    var endpoints = [
      verifyUrl,
      'https://corsproxy.io?' + encodeURIComponent(verifyUrl)
    ];
    var lastErr = 'That license key is not valid. Check your Gumroad receipt and try again.';
    for (var i = 0; i < endpoints.length; i++) {
      try {
        var body = new URLSearchParams({
          product_id: 'LligCLC--jbli2GbMqOTZQ==',
          license_key: clean,
          increment_uses_count: 'true'
        });
        var res = await fetch(endpoints[i], {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: body.toString()
        });
        var data = await res.json();
        if (data && data.success) {
          if (data.purchase && (data.purchase.refunded || data.purchase.chargebacked)) {
            window.__lwLastErr = 'This purchase was refunded or disputed.';
            return false;
          }
          store(STORE_UNLOCK, JSON.stringify({ key: clean, ts: Date.now() }));
          applyUnlock();
          return true;
        }
        if (data && data.message) lastErr = data.message;
      } catch (e) {
        lastErr = 'Verification request blocked by browser/network. Try again in a moment.';
      }
    }
    window.__lwLastErr = lastErr;
    return false;
  }
  function openModal() { var m = $('unlock-modal'); if (!m) return; m.hidden = false; var i = $('unlock-input'); if (i) { i.value = ''; i.focus(); } $('unlock-err').textContent = ''; }
  function closeModal() { var m = $('unlock-modal'); if (m) m.hidden = true; }

  /* ---- render ---- */
  function render() {
    sheet.innerHTML = renderDoc(values(), {
      state: cur.state, form: cur.form, sigMode: cur.sigMode, sigImg: cur.sigImg,
      sigText: cur.sigText, txPre2022: cur.txPre2022, unlocked: body.classList.contains('unlocked')
    }, D);
    renderAlerts();
    applyVisibility();
    var link = $('open-page');
    if (link) {
      var st = D.states[cur.state];
      link.href = '/lien-waiver-site/' + cur.state + '-' + cur.form + '/';
      link.textContent = 'Open the dedicated ' + st.name + ' ' + D.forms[cur.form].short + ' page \u2192';
    }
  }
  function renderAlerts() {
    var box = $('alerts'); if (!box) return;
    var st = D.states[cur.state];
    var a = st.alert;
    box.innerHTML = '<div class="alert ' + (a.level === 'warn' ? 'warn' : '') + '" role="note"><strong>' + esc(a.title) + '</strong>' + esc(a.text) + '</div>' +
      '<div class="alert" role="note"><strong>Statutory reference: <span class="mono">' + esc(st.citation) + '</span></strong>' + esc(st.statutory_forms) + '</div>';
  }
  function applyVisibility() {
    var fm = D.forms[cur.form];
    var nodes = document.querySelectorAll('[data-when]');
    for (var i = 0; i < nodes.length; i++) {
      var w = nodes[i].getAttribute('data-when'), show = true;
      if (w === 'progress') show = !fm.final;
      else if (w === 'conditional') show = fm.conditional;
      else if (w === 'final') show = fm.final;
      else if (w === 'texas') show = cur.state === 'texas';
      nodes[i].hidden = !show;
    }
    var tabs = document.querySelectorAll('.tab[data-form]');
    for (var j = 0; j < tabs.length; j++) tabs[j].setAttribute('aria-selected', tabs[j].getAttribute('data-form') === cur.form ? 'true' : 'false');
  }

  /* ---- signature ---- */
  var pad = $('sigpad'), pctx = null, drawing = false;
  function sizePad() {
    if (!pad || !pad.offsetWidth) return;
    var dpr = root.devicePixelRatio || 1, w = pad.offsetWidth, h = pad.offsetHeight;
    var prev = cur.sigImg;
    pad.width = Math.round(w * dpr); pad.height = Math.round(h * dpr);
    pctx = pad.getContext('2d'); pctx.scale(dpr, dpr);
    pctx.lineWidth = 2.2; pctx.lineCap = 'round'; pctx.lineJoin = 'round'; pctx.strokeStyle = '#0a0a0a';
    if (prev) { var im = new Image(); im.onload = function () { pctx.drawImage(im, 0, 0, w, h); }; im.src = prev; }
  }
  function pt(e) { var r = pad.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  if (pad) {
    pad.addEventListener('pointerdown', function (e) {
      if (!pctx) sizePad();
      drawing = true; try { pad.setPointerCapture(e.pointerId); } catch (x) { /* ignore */ }
      var p = pt(e); pctx.beginPath(); pctx.moveTo(p.x, p.y); pctx.lineTo(p.x + 0.01, p.y + 0.01); pctx.stroke(); e.preventDefault();
    });
    pad.addEventListener('pointermove', function (e) { if (!drawing) return; var p = pt(e); pctx.lineTo(p.x, p.y); pctx.stroke(); e.preventDefault(); });
    var end = function () { if (!drawing) return; drawing = false; cur.sigImg = pad.toDataURL('image/png'); render(); };
    pad.addEventListener('pointerup', end); pad.addEventListener('pointercancel', end); pad.addEventListener('pointerleave', end);
    root.addEventListener('resize', function () { if (cur.sigMode === 'draw') sizePad(); });
  }
  function setSigMode(m) {
    cur.sigMode = m;
    var t = $('sig-type-wrap'), d = $('sig-draw-wrap');
    if (t) t.hidden = m !== 'type'; if (d) d.hidden = m !== 'draw';
    var bt = $('sig-mode-type'), bd = $('sig-mode-draw');
    if (bt) bt.setAttribute('aria-selected', m === 'type'); if (bd) bd.setAttribute('aria-selected', m === 'draw');
    if (m === 'draw') sizePad();
    render();
  }

  /* ---- profile ---- */
  function saveProfile() {
    var p = {}; PROFILE_FIELDS.forEach(function (id) { p[id] = $(id) ? $(id).value : ''; });
    store(STORE_PROFILE, JSON.stringify(p));
    toast('Company info saved in this browser only');
  }
  function loadProfile() {
    var raw = load(STORE_PROFILE); if (!raw) return;
    try {
      var p = JSON.parse(raw);
      PROFILE_FIELDS.forEach(function (id) { if ($(id) && !$(id).value && p[id]) $(id).value = p[id]; });
    } catch (e) { /* ignore */ }
  }
  function clearProfile() {
    store(STORE_PROFILE, null);
    PROFILE_FIELDS.forEach(function (id) { if ($(id)) $(id).value = ''; });
    render();
    toast('Saved company info cleared');
  }

  /* ---- print ---- */
  function doPrint() {
    var old = document.title;
    var st = D.states[cur.state];
    document.title = 'Lien Waiver - ' + st.name + ' - ' + D.forms[cur.form].short + (body.classList.contains('unlocked') ? '' : ' (DRAFT)');
    var restore = function () { document.title = old; root.removeEventListener('afterprint', restore); };
    root.addEventListener('afterprint', restore);
    render();
    root.print();
    setTimeout(restore, 4000);
  }

  /* ---- wire up ---- */
  FIELD_IDS.forEach(function (id) { var el = $(id); if (el) el.addEventListener('input', render); });
  var selState = $('sel-state');
  if (selState) { selState.value = cur.state; selState.addEventListener('change', function () { cur.state = selState.value; render(); }); }
  var tabs = document.querySelectorAll('.tab[data-form]');
  for (var ti = 0; ti < tabs.length; ti++) {
    tabs[ti].addEventListener('click', function () { cur.form = this.getAttribute('data-form'); render(); });
  }
  if ($('sig-mode-type')) $('sig-mode-type').addEventListener('click', function () { setSigMode('type'); });
  if ($('sig-mode-draw')) $('sig-mode-draw').addEventListener('click', function () { setSigMode('draw'); });
  if ($('sig_text')) $('sig_text').addEventListener('input', function () { cur.sigText = this.value; render(); });
  if ($('sig-clear')) $('sig-clear').addEventListener('click', function () { cur.sigImg = null; if (pctx && pad) pctx.clearRect(0, 0, pad.width, pad.height); render(); });
  if ($('tx-pre2022')) $('tx-pre2022').addEventListener('change', function () { cur.txPre2022 = this.checked; render(); });
  if ($('btn-save')) $('btn-save').addEventListener('click', saveProfile);
  if ($('btn-clear')) $('btn-clear').addEventListener('click', clearProfile);
  if ($('btn-print')) $('btn-print').addEventListener('click', doPrint);
  if ($('btn-buy')) { $('btn-buy').href = CHECKOUT_URL; $('btn-buy').textContent = 'Unlock Clean PDF \u2014 ' + PRICE_LABEL; }
  if ($('btn-have-key')) $('btn-have-key').addEventListener('click', openModal);
  if ($('unlock-cancel')) $('unlock-cancel').addEventListener('click', closeModal);
  if ($('unlock-apply')) $('unlock-apply').addEventListener('click', async function () {
    var btn = $('unlock-apply');
    var err = $('unlock-err');
    err.textContent = '';
    btn.disabled = true;
    btn.textContent = 'Checking...';
    var ok = await tryUnlock($('unlock-input').value);
    btn.disabled = false;
    btn.textContent = 'Unlock';
    if (ok) {
      closeModal();
      toast('Clean PDF unlocked on this device');
    } else {
      err.textContent = window.__lwLastErr || 'That code is not valid. Check your receipt email and try again.';
    }
  });
  if ($('unlock-input')) $('unlock-input').addEventListener('keydown', function (e) { if (e.key === 'Enter') $('unlock-apply').click(); if (e.key === 'Escape') closeModal(); });
  document.querySelectorAll('[data-open-unlock]').forEach(function (b) { b.addEventListener('click', openModal); });

  // defaults
  if ($('sign_date') && !$('sign_date').value) {
    var n = new Date(), pad2 = function (x) { return (x < 10 ? '0' : '') + x; };
    $('sign_date').value = n.getFullYear() + '-' + pad2(n.getMonth() + 1) + '-' + pad2(n.getDate());
  }
  loadProfile();

  // ?unlock=KEY
  try {
    var qp = new URLSearchParams(root.location.search);
    var uk = qp.get('unlock');
    if (uk) {      tryUnlock(uk).then(function (ok) { if (ok) toast('Clean PDF unlocked on this device'); else toast('Unlock code not recognised'); });      qp.delete('unlock');
      var q = qp.toString();
      root.history.replaceState(null, '', root.location.pathname + (q ? '?' + q : '') + root.location.hash);
    }
  } catch (e) { /* old browser */ }

  setSigMode('type');
  applyUnlock();
})(typeof window !== 'undefined' ? window : globalThis);
