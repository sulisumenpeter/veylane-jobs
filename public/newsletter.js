'use strict';
(() => {
  const byId = id => document.getElementById(id);
  const form = byId('newsletter-form'), category = byId('nl-category'), market = byId('nl-market');
  const status = byId('nl-status'), previewStatus = byId('nl-preview-status'), cards = byId('nl-jobs');
  const email = byId('nl-email'), consent = form.elements.consent, submit = byId('nl-submit');
  let feed = null, captchaWidget = null, token = '', available = false, pending = false;
  for (const name of Object.keys(fields)) {
    const option = document.createElement('option');
    option.textContent = name;
    category.append(option);
  }
  try { document.body.classList.toggle('dark', localStorage.dark === 'true'); } catch (_) {}
  function state(message) { status.textContent = message; }
  function updateButton() { submit.disabled = !available || !token || !consent.checked || pending; }
  function safeUrl(raw) {
    try { const u = new URL(raw); return ['http:', 'https:'].includes(u.protocol) && !u.username && !u.password ? u.href : null; }
    catch (_) { return null; }
  }
  function append(parent, element, text) {
    const el = document.createElement(element); el.textContent = text; parent.append(el); return el;
  }
  function preview() {
    if (!feed) return;
    const now = Date.now() / 1000, seen = new Set();
    if (!Number.isFinite(feed.updated) || now - feed.updated >= 86400) {
      cards.replaceChildren(); previewStatus.textContent = 'No recent feed available. Check the job board again shortly.'; return;
    }
    const jobs = [...feed.jobs].sort((a,b)=>b.posted-a.posted).filter(j=>{
      const source = feed.sources[j.source];
      if (!source?.ok || now - source.last >= 86400 || !Number.isFinite(j.posted) || j.posted > now
          || j.posted <= now-86400 || (j.expires && j.expires <= now)
          || (category.value !== 'All categories' && j.category !== category.value)
          || (market.value !== 'All regions' && !(j.markets || []).includes(market.value))
          || !safeUrl(j.url) || seen.has(j.url)) return false;
      seen.add(j.url); return true;
    }).slice(0,12);
    cards.replaceChildren();
    previewStatus.textContent = jobs.length ? 'Showing up to 12 recent roles in your selection. Check the employer for exact eligibility.' : 'No listings posted in the past 24 hours match this selection. Try another category or region.';
    for (const job of jobs) {
      const card = document.createElement('article'); card.className = 'nl-job';
      append(card, 'h3', job.title);
      append(card, 'p', job.company + ' · ' + job.location);
      append(card, 'small', job.category + ' · ' + Math.max(0,Math.floor((now-job.posted)/3600)) + 'h ago');
      const link = append(card, 'a', 'View source and apply ↗'); link.href = safeUrl(job.url);
      link.target = '_blank'; link.rel = 'noopener noreferrer'; cards.append(card);
    }
  }
  category.addEventListener('change', preview); market.addEventListener('change', preview);
  consent.addEventListener('change', updateButton);
  watchFeed(next => { feed = next; preview(); }, () => {
    previewStatus.textContent = 'Job feed temporarily unavailable. We will retry automatically.';
  });
  function enableChallenge(config) {
    const script = document.createElement('script');
    script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
    script.async = true; script.defer = true;
    script.onload = () => {
      try {
        captchaWidget = window.turnstile.render('#nl-challenge', {
          sitekey: config.sitekey, action: config.action, theme: 'auto', size: 'flexible',
          callback: value => { token = value; updateButton(); },
          'expired-callback': () => { token = ''; updateButton(); },
          'error-callback': () => { token = ''; updateButton(); state('Anti-spam check unavailable. Please reload and try again.'); }
        });
        available = true; email.disabled = consent.disabled = false;
        state(config.message); updateButton();
      } catch (_) { state('Email signup is temporarily unavailable.'); }
    };
    script.onerror = () => state('Email signup is temporarily unavailable. You can still preview jobs.');
    document.head.append(script);
  }
  async function loadStatus() {
    try {
      const response = await fetch('/api/newsletter', {cache:'no-store'});
      if (!response.ok) throw Error('Status unavailable');
      const config = await response.json();
      state(config.message || 'Email signup is temporarily unavailable.');
      if (config.available === true && typeof config.sitekey === 'string') enableChallenge(config);
    } catch (_) {
      state('Email alerts are not connected yet. You can still preview today’s jobs.');
    }
  }
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (!available || pending || !token || !form.reportValidity()) return;
    pending = true; updateButton(); state('Requesting a confirmation link…');
    try {
      const response = await fetch('/api/newsletter', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({email: email.value, category: category.value, market: market.value,
          consent: consent.checked, website: form.elements.website.value, challenge: token}),
        cache: 'no-store'
      });
      const result = await response.json();
      state(result.message || 'Email signup is temporarily unavailable.');
      if (response.status === 202 && result.status === 'confirmation_requested') {
        email.value = ''; consent.checked = false;
      }
    } catch (_) { state('We could not confirm the request. Try again later or check your inbox.'); }
    finally {
      token = ''; pending = false;
      if (captchaWidget !== null) window.turnstile.reset(captchaWidget);
      updateButton();
    }
  });
  loadStatus();
})();
