// Progressive enhancement only. Every page reads fine without this file.
(function () {
  var doc = document.documentElement;
  doc.classList.add('js');
  var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ----- Black Week 2026: a strip on every page from 23 to 30 November, Lisbon time ----- */
  // Lisbon is on UTC in late November, so the window is two UTC instants and does not
  // depend on the visitor's time zone. From 1 December the strip is never added and the
  // offer page shows its closed state. Nothing has to be removed by hand.
  var BW_START = Date.UTC(2026, 10, 23, 0, 0, 0);
  var BW_END = Date.UTC(2026, 11, 1, 0, 0, 0);
  var bwNow = Date.now();
  var bwState = bwNow >= BW_END ? 'closed' : (bwNow >= BW_START ? 'open' : 'before');
  var bwParams = null;
  try { bwParams = new URLSearchParams(window.location.search); } catch (e) { bwParams = null; }
  // Preview copies only, never on redaccel.com: ?bw=open, ?bw=closed or ?bw=before forces a state.
  if (bwParams && !/(^|\.)redaccel\.com$/.test(window.location.hostname)) {
    var bwForce = bwParams.get('bw');
    if (bwForce === 'open' || bwForce === 'closed' || bwForce === 'before') bwState = bwForce;
  }
  var bwHeader = document.querySelector('.site-header');
  if (bwState === 'open' && bwHeader) {
    var strip = document.createElement('a');
    strip.className = 'bw-strip';
    strip.href = '/black-week/';
    var bwLong = document.createElement('span');
    bwLong.className = 'bw-long';
    bwLong.textContent = 'Black Week: 30% off a three-month retainer for new clients. Closes Monday 30 November.';
    var bwShort = document.createElement('span');
    bwShort.className = 'bw-short';
    bwShort.textContent = 'Black Week: 30% off three months. Ends 30 Nov.';
    var bwGo = document.createElement('span');
    bwGo.className = 'bw-go';
    var bwGoText = document.createElement('span');
    bwGoText.className = 'bw-go-text';
    bwGoText.textContent = 'See the offer ';
    bwGo.appendChild(bwGoText);
    bwGo.appendChild(document.createTextNode('\u2192'));
    strip.appendChild(bwLong);
    strip.appendChild(bwShort);
    strip.appendChild(document.createTextNode(' '));
    strip.appendChild(bwGo);
    bwHeader.parentNode.insertBefore(strip, bwHeader);
  }
  var bwOpenBlock = document.querySelector('[data-bw="open"]');
  var bwClosedBlock = document.querySelector('[data-bw="closed"]');
  if (bwOpenBlock && bwClosedBlock && bwState === 'closed') {
    bwOpenBlock.hidden = true;
    bwClosedBlock.hidden = false;
    document.title = 'The Black Week offer has closed | Redaccel';
  }

  /* ----- where a request came from: ?src=tag, or a visit to the Black Week page ----- */
  var SRC_RE = /^[a-z0-9-]{1,40}$/;
  var srcTag = '';
  try {
    var srcSeen = (bwParams && bwParams.get('src')) || '';
    if (!srcSeen && bwOpenBlock && bwState !== 'closed') srcSeen = 'black-week';
    if (SRC_RE.test(srcSeen)) window.sessionStorage.setItem('ra_src', srcSeen);
    srcTag = window.sessionStorage.getItem('ra_src') || '';
  } catch (e) { srcTag = ''; }

  /* ----- analytics: Google Analytics 4 with Consent Mode v2, only after a yes ----- */
  // Nothing is loaded from Google and no cookie is set until the visitor accepts in the
  // banner. While GA_ID is the placeholder, the banner never shows and no Google code runs.
  // Google Ads reads the same tag through the Analytics link (conversions and audiences).
  var GA_ID = 'G-YK5CE8CEZL';
  var CONSENT_KEY = 'ra_consent';
  var CONSENT_MS = 182 * 864e5; // the choice is kept about six months, then asked again
  var gaOn = /^G-[A-Z0-9]{6,12}$/.test(GA_ID) && GA_ID !== 'G-XXXXXXXXXX';
  var gaLoaded = false;
  var consentNow = '';
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  try {
    var savedChoice = JSON.parse(window.localStorage.getItem(CONSENT_KEY) || 'null');
    if (savedChoice && (savedChoice.v === 'granted' || savedChoice.v === 'denied') &&
        Date.now() - savedChoice.t < CONSENT_MS) consentNow = savedChoice.v;
  } catch (e) { consentNow = ''; }
  var consentAll = function (v) {
    return { ad_storage: v, ad_user_data: v, ad_personalization: v, analytics_storage: v };
  };
  var loadGa = function () {
    if (gaLoaded || !gaOn) return;
    gaLoaded = true;
    gtag('consent', 'update', consentAll('granted'));
    var gs = document.createElement('script');
    gs.async = true;
    gs.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(gs);
    gtag('js', new Date());
    gtag('config', GA_ID);
  };
  var dropGaCookies = function () {
    var host = window.location.hostname;
    var domains = ['', host, '.' + host, '.' + host.split('.').slice(-2).join('.')];
    document.cookie.split(';').forEach(function (c) {
      var name = c.split('=')[0].trim();
      if (!/^(_ga|_gid|_gcl_)/.test(name)) return;
      domains.forEach(function (d) {
        document.cookie = name + '=; Max-Age=0; path=/' + (d ? '; domain=' + d : '');
      });
    });
  };
  var track = function (name, params) {
    if (gaLoaded && consentNow === 'granted') gtag('event', name, params || {});
  };
  var consentBox = null;
  var setConsent = function (v) {
    consentNow = v;
    try { window.localStorage.setItem(CONSENT_KEY, JSON.stringify({ v: v, t: Date.now() })); } catch (e) { /* private mode */ }
    if (v === 'granted') {
      loadGa();
      if (gaLoaded) gtag('consent', 'update', consentAll('granted'));
    } else {
      if (gaLoaded) gtag('consent', 'update', consentAll('denied'));
      dropGaCookies();
    }
    if (consentBox) consentBox.hidden = true;
  };
  var showConsent = function () {
    if (!consentBox) {
      consentBox = document.createElement('div');
      consentBox.className = 'consent';
      consentBox.setAttribute('role', 'region');
      consentBox.setAttribute('aria-label', 'Cookie choice');
      var cp = document.createElement('p');
      cp.innerHTML = 'May we use Google cookies to count visits, measure our ads and show our ads to past visitors? ' +
        'Nothing is set unless you accept, and the site works the same either way. ' +
        '<a href="/privacy/#cookies">What this means</a>';
      var acts = document.createElement('div');
      acts.className = 'consent-actions';
      [['denied', 'No thanks'], ['granted', 'Accept']].forEach(function (b) {
        var cb = document.createElement('button');
        cb.type = 'button';
        cb.className = 'btn btn-secondary btn-sm';
        cb.setAttribute('data-consent', b[0]);
        cb.textContent = b[1];
        cb.addEventListener('click', function () { setConsent(b[0]); });
        acts.appendChild(cb);
      });
      consentBox.appendChild(cp);
      consentBox.appendChild(acts);
      document.body.appendChild(consentBox);
    }
    consentBox.hidden = false;
  };
  if (gaOn) {
    gtag('consent', 'default', consentAll('denied'));
    if (consentNow === 'granted') loadGa();
    else if (!consentNow) showConsent();
    document.querySelectorAll('[data-consent-open]').forEach(function (a) {
      a.addEventListener('click', function (e) { e.preventDefault(); showConsent(); });
    });
    // A plain link to Calendly opens Calendly's own site, where a booking cannot be seen
    // from here. The click is kept as intent only, not as a booked call.
    document.querySelectorAll('a[href^="https://calendly.com/"]').forEach(function (a) {
      a.addEventListener('click', function () { track('calendly_click', { link_url: a.href }); });
    });
  }

  /* ----- after an audit request: an optional call time, booked inside the page ----- */
  // Calendly tells the page about a booking with a postMessage from calendly.com. That is
  // the only booking this site can see, so it is the "call booked" conversion.
  var CALL_URL = 'https://calendly.com/redaccel/ai-visibility-audit-walkthrough';
  var callListening = false;
  var showCallStep = function (afterEl, email) {
    if (!afterEl || document.querySelector('.call-step')) return;
    var box = document.createElement('div');
    box.className = 'call-step';
    var t = document.createElement('p');
    t.className = 'call-step-title';
    t.textContent = 'Pick a time for your walkthrough';
    var p = document.createElement('p');
    p.textContent = 'In 20 minutes we show you what the AI engines say, why, and what to do first. Bring whoever decides on marketing. ' +
      'Pick a time two or more days out. Only want the PDF? It still arrives by email.';
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'btn btn-secondary';
    b.textContent = 'Show open times';
    b.addEventListener('click', function () {
      b.hidden = true;
      if (!callListening) {
        callListening = true;
        window.addEventListener('message', function (e) {
          if (e.origin !== 'https://calendly.com' || !e.data || e.data.event !== 'calendly.event_scheduled') return;
          track('call_booked', { booked_from: 'audit_form' });
        });
      }
      var q = '?embed_domain=' + encodeURIComponent(window.location.host) + '&embed_type=Inline';
      if (email) q += '&email=' + encodeURIComponent(email);
      var f = document.createElement('iframe');
      f.src = CALL_URL + q;
      f.title = 'Pick a time for the audit walkthrough';
      box.appendChild(f);
      track('call_times_opened', { booked_from: 'audit_form' });
    });
    box.appendChild(t);
    box.appendChild(p);
    box.appendChild(b);
    afterEl.parentNode.insertBefore(box, afterEl.nextSibling);
    var card = afterEl.closest('.form-card');
    if (card) card.classList.add('is-done');
  };

  /* ----- mobile nav ----- */
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.querySelector('.site-nav');
  var setNav = function (open) {
    nav.classList.toggle('open', open);
    doc.classList.toggle('nav-open', open);
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
  };
  if (toggle && nav) {
    toggle.addEventListener('click', function () { setNav(!nav.classList.contains('open')); });
  }

  /* ----- "Learn" disclosure menu ----- */
  var menu = document.querySelector('.nav-menu');
  var menuBtn = menu && menu.querySelector('.nav-menu-btn');
  var setMenu = function (open) {
    menu.classList.toggle('open', open);
    menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
  };
  if (menuBtn) {
    menuBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      setMenu(!menu.classList.contains('open'));
    });
    document.addEventListener('click', function (e) {
      if (!menu.contains(e.target)) setMenu(false);
    });
    menu.addEventListener('focusout', function (e) {
      if (window.innerWidth >= 1024 && !menu.contains(e.relatedTarget)) setMenu(false);
    });
  }
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (menu && menu.classList.contains('open')) { setMenu(false); menuBtn.focus(); }
    if (nav && nav.classList.contains('open')) { setNav(false); toggle.focus(); }
  });

  /* ----- header: hairline once the page scrolls ----- */
  var header = document.querySelector('.site-header');
  if (header) {
    var onScroll = function () { header.classList.toggle('scrolled', window.scrollY > 4); };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  /* ----- scroll reveals (skipped under reduced motion) ----- */
  if (!reduced && 'IntersectionObserver' in window) {
    var targets = document.querySelectorAll(
      '.section-head, .stats, .card, .case, .plan, .steps > li, .post, .deliverables, .surface, ' +
      '.nots > li, .split > *, .faq-list, .cta-panel, .price-callout, .chips'
    );
    var counts = [];
    var parents = [];
    // Read every position first, then write classes, so the browser lays out once.
    var fold = window.innerHeight * 0.9;
    var below = Array.prototype.filter.call(targets, function (el) {
      return el.getBoundingClientRect().top >= fold; // skip what is already on screen
    });
    below.forEach(function (el) {
      el.classList.add('reveal');
      var i = parents.indexOf(el.parentElement);
      if (i < 0) { parents.push(el.parentElement); counts.push(0); i = parents.length - 1; }
      if (counts[i]) el.style.setProperty('--d', Math.min(counts[i] * 0.07, 0.35) + 's');
      counts[i]++;
    });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add('in'); io.unobserve(entry.target); }
      });
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0.05 });
    document.querySelectorAll('.reveal').forEach(function (el) { io.observe(el); });
    setTimeout(function () {
      document.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('in'); });
    }, 5000);
  }

  /* ----- hero audit card: results land one by one ----- */
  var mock = document.querySelector('.mock');
  if (mock && !reduced) {
    mock.querySelectorAll('.mk, .mock-sources li').forEach(function (el, i) {
      el.style.setProperty('--d', (0.25 + i * 0.09) + 's');
    });
    mock.classList.add('pending');
    requestAnimationFrame(function () {
      setTimeout(function () { mock.classList.remove('pending'); }, 150);
    });
  }

  /* ----- article pages: reading progress + on-this-page nav ----- */
  var article = document.querySelector('main.article');
  if (article) {
    var bar = document.createElement('div');
    bar.className = 'progress-bar';
    bar.setAttribute('aria-hidden', 'true');
    document.body.appendChild(bar);
    var ticking = false;
    var onProgress = function () {
      var max = doc.scrollHeight - window.innerHeight;
      bar.style.transform = 'scaleX(' + (max > 0 ? Math.min(window.scrollY / max, 1) : 0) + ')';
      ticking = false;
    };
    onProgress();
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(onProgress); }
    }, { passive: true });

    var heads = Array.prototype.filter.call(
      article.querySelectorAll('.shell > h2, .shell > article > h2'),
      function (h) { return !h.closest('.sources') && !h.closest('.cta-panel'); }
    );
    if (heads.length > 2) {
      var toc = document.createElement('nav');
      toc.className = 'toc';
      toc.setAttribute('aria-label', 'On this page');
      var title = document.createElement('h2');
      title.textContent = 'On this page';
      var list = document.createElement('ul');
      heads.forEach(function (h, i) {
        if (!h.id) h.id = 'sec-' + (i + 1);
        var li = document.createElement('li');
        var a = document.createElement('a');
        a.href = '#' + h.id;
        a.textContent = h.textContent;
        li.appendChild(a);
        list.appendChild(li);
      });
      toc.appendChild(title);
      toc.appendChild(list);
      document.body.appendChild(toc);
      if ('IntersectionObserver' in window) {
        var spy = new IntersectionObserver(function (entries) {
          entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            toc.querySelectorAll('a').forEach(function (a) {
              a.classList.toggle('active', a.getAttribute('href') === '#' + entry.target.id);
            });
          });
        }, { rootMargin: '-15% 0px -70% 0px' });
        heads.forEach(function (h) { spy.observe(h); });
      }
    }
  }

  /* ----- citation links: open the sources panel before jumping ----- */
  document.querySelectorAll('sup.cite a').forEach(function (a) {
    a.addEventListener('click', function () {
      var d = document.querySelector('details.sources');
      if (d) d.setAttribute('open', '');
    });
  });

  /* ----- website field: accept a bare domain, return a full https URL or '' ----- */
  function normaliseSite(raw) {
    var v = String(raw || '').trim();
    if (!v || /\s/.test(v)) return '';
    if (!/^[a-z][a-z0-9+.-]*:\/\//i.test(v)) v = 'https://' + v.replace(/^\/+/, '');
    var m = v.match(/^(https?):\/\/([^\/?#]+)([^]*)$/i);
    if (!m) return '';
    var host = m[2].toLowerCase().replace(/:\d+$/, '');
    if (!/^([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z0-9-]{2,}$/.test(host)) return '';
    return m[1].toLowerCase() + '://' + host + m[3];
  }

  /* ----- audit form: JSON POST to the same endpoint as before ----- */
  var form = document.querySelector('.audit-form[data-endpoint]');
  if (form) {
    var status = form.querySelector('.form-status');
    var btn = form.querySelector('button[type="submit"]');
    var label = btn.textContent;
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var data = {};
      new FormData(form).forEach(function (v, k) { data[k] = v; });
      if (SRC_RE.test(srcTag)) data.source = srcTag;
      var web = form.querySelector('[name="website"]');
      if (web) {
        var norm = normaliseSite(web.value);
        if (!norm) {
          status.className = 'form-status err';
          status.textContent = 'Enter your website like yourcompany.com';
          web.focus();
          return;
        }
        web.value = norm;
        data.website = norm;
      }
      // Only now: a website we cannot read must leave the button ready for another try.
      btn.disabled = true;
      btn.textContent = 'Sending…';
      fetch(form.getAttribute('data-endpoint'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      })
        .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
        .then(function () {
          form.querySelectorAll('input').forEach(function (el) { el.value = ''; });
          status.className = 'form-status ok';
          status.textContent = 'Received. Your audit will be in your inbox within 48 hours.';
          btn.textContent = 'Request sent';
          track('audit_request', { form_name: 'free_audit', source_tag: data.source || '' });
          showCallStep(form, data.email || '');
        })
        .catch(function () {
          status.className = 'form-status err';
          status.innerHTML = 'The form is not responding right now. Email the same details to ' +
            '<a href="mailto:contact@redaccel.com?subject=Free%20AI%20visibility%20audit">contact@redaccel.com</a> ' +
            'and we will run the audit from there.';
          btn.disabled = false;
          btn.textContent = label;
        });
    });
  }
})();
