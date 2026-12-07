/* Hebrew With Mor private counter (Mor asked for it on 1 Dec 2026), the same one resightit.com uses.
   Anonymous counts of what visitors do: where the visit came from, phone or computer, which parts
   of the page they see, how far they scroll, what they click (booking buttons, Cal.com, PayPal),
   whether they start, send or give up on the contact form, the booking calendar or a payment,
   and how long they stay.
   No cookies, no IDs, nothing typed into a form is ever sent (only a form's name and the name of
   the last field touched). Counts go to https://resightit.com/api/e (resightit-website repo,
   tools/site-checker/worker.js), stored in Cloudflare Analytics Engine; resightit-website's
   tools/visitors/fetch.py reads them nightly into visitors.json ("hebrew").
   Each kind of event is sent at most once per page load, so counts are about "page loads that did X". */
(function () {
  if (window.__rsCount) return; window.__rsCount = 1;
  if (/bot|crawl|spider|headless|lighthouse/i.test(navigator.userAgent)) return;
  var API = 'https://resightit.com/api/e';
  var page = location.pathname.replace(/index\.html$/, '') || '/';
  var qs = new URLSearchParams(location.search);
  var own = /(^|\.)hebrew-with-mor\.com$/;

  // Where this visit came from: an ad (utm tags), Facebook, Google, another site, or direct.
  // Kept for the rest of the visit (this tab only) so later pages keep the source.
  var src = '';
  try { src = sessionStorage.getItem('hm-src') || ''; } catch (e) {}
  var camp = qs.get('utm_campaign'), usrc = qs.get('utm_source');
  if (camp || usrc) src = (usrc ? usrc + ':' : '') + (camp || '');
  else if (!src) {
    var r = ''; try { r = document.referrer ? new URL(document.referrer).hostname.replace(/^www\./, '') : ''; } catch (e) {}
    if (qs.get('fbclid') || /facebook|fb\.com|instagram|messenger/.test(r)) src = 'facebook';
    else if (qs.get('gclid') || qs.get('gbraid') || qs.get('wbraid')) src = 'google-ads';
    else if (/(^|\.)google\./.test(r)) src = 'google';
    else if (/^practice\.hebrew-with-mor\.com$/.test(r)) src = 'daily-hebrew-app';
    else src = !r ? 'direct' : own.test(r) ? '' : r;
  }
  src = (src || 'direct').slice(0, 60);
  try { sessionStorage.setItem('hm-src', src); } catch (e) {}

  var sent = {};
  function send(ev, detail, num, always) {
    detail = String(detail || '').slice(0, 80);
    var k = ev + '|' + detail;
    if (!always && sent[k]) return; sent[k] = 1;
    var body = JSON.stringify({ p: page, e: ev, d: detail, s: src, n: +num || 0, m: matchMedia('(max-width:700px)').matches ? 'phone' : 'computer' });
    try {
      if (navigator.sendBeacon && navigator.sendBeacon(API, body)) return;
      fetch(API, { method: 'POST', body: body, keepalive: true, mode: 'no-cors' });
    } catch (e) {}
  }

  send('view', qs.get('book') ? 'book=' + qs.get('book') : '');

  // How far down the page people get
  var maxPct = 0;
  addEventListener('scroll', function () {
    var h = document.documentElement.scrollHeight - innerHeight;
    var pct = h > 0 ? Math.round(scrollY / h * 100) : 100;
    if (pct > maxPct) maxPct = pct;
    [25, 50, 75, 100].forEach(function (m) { if (maxPct >= m - 2) send('scroll', m); });
  }, { passive: true });

  function ready(fn) { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn); else fn(); }
  ready(function () {
    // Which parts of the page people actually see (every section and form)
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) { send('see', e.target.id || String(e.target.className).split(' ')[0]); io.unobserve(e.target); } });
      }, { threshold: 0.3 });
      document.querySelectorAll('main section, form[id]').forEach(function (el) { if (el.id || el.className) io.observe(el); });
    }
    // Videos played, and how far people watched (Mor, 7 Dec 2026), the same as resightit.com:
    // "<id>" = pressed play, then "<id> 25%", "<id> 50%", "<id> 75%", "<id> end" (silent background plays don't count)
    document.querySelectorAll('video').forEach(function (v, i) {
      var id = v.id || ('video' + (i + 1));
      var real = function () { return !v.muted || v.controls; };
      v.addEventListener('play', function () { if (real()) send('video', id); });
      v.addEventListener('timeupdate', function () {
        if (!real() || !v.duration || !isFinite(v.duration)) return;
        var pct = v.currentTime / v.duration * 100;
        [25, 50, 75].forEach(function (m) { if (pct >= m) send('video', id + ' ' + m + '%'); });
      });
      v.addEventListener('ended', function () { if (real()) send('video', id + ' end'); });
    });
  });

  // Clicks on links and buttons (where they lead, or the button's words; never anything typed)
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a,button,summary');
    if (!a) return;
    var d, words = (a.getAttribute('aria-label') || a.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 30);
    if (a.tagName === 'A') {
      var href = a.getAttribute('href') || '';
      if (/paypal\.com/.test(href)) d = 'PayPal ' + (href.split('/').pop() || '');
      else if (/cal\.com/.test(href)) d = 'Cal.com ' + href.replace(/^https?:\/\/(app\.)?cal\.com\//, '');
      else if (/^mailto:/.test(href)) d = 'email';
      else if (/^tel:/.test(href)) d = 'phone';
      else if (/wa\.me|whatsapp/.test(href)) d = 'WhatsApp';
      else if (/^https?:/.test(href) && !/hebrew-with-mor\.com\/?$|\/\/(www\.)?hebrew-with-mor\.com\//.test(href)) { try { d = 'out: ' + new URL(href).hostname.replace(/^www\./, ''); } catch (x) { d = 'out'; } }
      else d = href.replace(/^https?:\/\/(www\.)?hebrew-with-mor\.com/, '') || '/';
      if (a.getAttribute('data-booking')) d = 'book: ' + a.getAttribute('data-booking') + ' (' + d + ')';
      d += ' | ' + words;
    } else if (a.getAttribute('data-pay')) {
      d = 'book: ' + a.getAttribute('data-pay') + ' | ' + words;
    } else {
      d = (a.tagName === 'SUMMARY' ? 'open: ' : 'button: ') + (words || a.id || '');
    }
    send('click', d);
  }, true);

  // Forms (the contact form, the Cal.com booking calendar and PayPal payments):
  // started, last field or step reached, sent, error, given up
  var formState = {};
  function st(n) { return (formState[n] = formState[n] || {}); }
  function fname(f) { return f.id || f.getAttribute('name') || 'form'; }
  document.addEventListener('focusin', function (e) {
    var el = e.target, f = el && el.form;
    if (!f || el.type === 'hidden' || el.type === 'submit' || el.tagName === 'BUTTON') return;
    var n = fname(f);
    st(n).last = el.name || el.id || el.type;
    send('form start', n);
  }, true);
  document.addEventListener('submit', function (e) {
    var n = fname(e.target);
    st(n).submitted = 1;
    send('form submit', n);
  }, true);
  // The contact form sends in the background (Web3Forms)
  if (window.fetch) {
    var of = window.fetch;
    window.fetch = function (u) {
      var url = String(u && u.url || u || ''), p = of.apply(this, arguments);
      if (/web3forms\.com/.test(url)) {
        var form = (document.activeElement && document.activeElement.form) || null;
        var n = form ? fname(form) : Object.keys(formState).filter(function (k) { return formState[k].submitted && !formState[k].done; })[0];
        if (n) p.then(function (r) { return r.clone().json(); }).then(function (j) {
          if (j && j.success) { st(n).done = 1; send('form sent', n); } else send('form error', n);
        }).catch(function () { send('form error', n); });
      }
      return p;
    };
  }
  // Called by the page for the booking calendar and payments, e.g.
  // hmCount('start', 'Cal.com lesson'), hmCount('step', 'Cal.com lesson', 'calendar shown'), hmCount('sent', 'PayPal lesson')
  window.hmCount = function (what, n, step) {
    try {
      var s = st(n);
      if (what === 'start') { s.last = step || 'opened'; s.done = 0; s.reported = 0; send('form start', n); }
      else if (what === 'step') { if (!s.done) s.last = step; }
      else if (what === 'sent') { s.done = 1; send('form sent', n); }
      else if (what === 'error') send('form error', n);
    } catch (e) {}
  };

  // On leaving (or switching away): time on page once, and forms, bookings and payments started but not finished.
  // People who switch away and come back (e.g. to the PayPal or Apple Pay page) are checked again when they next leave.
  var t0 = Date.now(), hidden = 0, hid = 0, timeSent = false, seenVisible = !document.hidden;
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) hid = Date.now();
    else { seenVisible = true; if (hid) { hidden += Date.now() - hid; hid = 0; } }
  });
  function leave() {
    if (!seenVisible) return;
    if (!timeSent) {
      timeSent = true;
      var secs = Math.round((Date.now() - t0 - hidden - (hid ? Date.now() - hid : 0)) / 1000);
      var b = secs < 10 ? '0-10s' : secs < 30 ? '10-30s' : secs < 60 ? '30-60s' : secs < 180 ? '1-3min' : secs < 600 ? '3-10min' : '10min+';
      send('leave', b, secs);
    }
    Object.keys(formState).forEach(function (n) {
      var f = formState[n];
      if (!f.done && !f.reported) { f.reported = 1; send('form left', n + (f.submitted ? ' (after submit)' : '') + ' at ' + (f.last || '?')); }
    });
  }
  addEventListener('pagehide', leave);
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') leave(); });
})();
