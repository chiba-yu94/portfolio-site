(() => {
  'use strict';

  const cta = document.querySelector('[data-tabiji-cta]');
  const form = document.getElementById('tabiji-form');
  if (!cta || !form) return;

  const heading = document.getElementById('tabiji-signup');
  const challenge = document.getElementById('tabiji-challenge');
  const status = document.getElementById('tabiji-status');
  const success = document.getElementById('tabiji-success');
  const submit = form.querySelector('button[type="submit"]');
  const siteKey = form.dataset.siteKey;
  const campaignKeys = ['utm_source', 'utm_medium', 'utm_campaign'];
  const search = new URLSearchParams(window.location.search);
  const campaign = {};
  for (const key of campaignKeys) {
    const values = search.getAll(key);
    if (values.length === 1 && /^[A-Za-z0-9][A-Za-z0-9._~-]{0,63}$/.test(values[0])) {
      campaign[key] = values[0];
    }
  }

  let widget;
  let verifyToken;
  let sending = false;
  let loaded = false;
  let registered = false;

  function challengeFailed() {
    verifyToken = undefined;
    submit.disabled = true;
    status.textContent = status.dataset.challenge;
  }

  function renderWidget() {
    try {
      widget = window.turnstile.render(challenge, {
        sitekey: siteKey,
        action: 'tabiji_signup',
        language: document.documentElement.lang,
        size: form.clientWidth < 335 ? 'compact' : 'normal',
        'response-field': false,
        callback(token) {
          verifyToken = token;
          if (!sending && !registered) submit.disabled = false;
          if (status.textContent === status.dataset.challenge) status.textContent = '';
        },
        'expired-callback': challengeFailed,
        'error-callback': challengeFailed,
        'timeout-callback': challengeFailed
      });
    } catch {
      status.textContent = status.dataset.unavailable;
    }
  }

  cta.addEventListener('click', () => {
    form.hidden = false;
    cta.setAttribute('aria-expanded', 'true');
    heading.focus();
    if (!siteKey) {
      status.textContent = status.dataset.unavailable;
      return;
    }
    if (loaded) return;
    loaded = true;
    const script = document.createElement('script');
    window.onTabijiTurnstileLoad = () => {
      delete window.onTabijiTurnstileLoad;
      renderWidget();
    };
    script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=onTabijiTurnstileLoad';
    script.async = true;
    script.referrerPolicy = 'no-referrer';
    script.onerror = () => {
      delete window.onTabijiTurnstileLoad;
      loaded = false;
      script.remove();
      status.textContent = status.dataset.unavailable;
    };
    document.head.append(script);
  });
  cta.hidden = false;

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (sending || registered || !form.reportValidity()) return;
    if (!verifyToken) {
      challengeFailed();
      return;
    }

    sending = true;
    submit.disabled = true;
    status.textContent = status.dataset.pending;
    const fields = new FormData(form);
    const route = fields.get('route') || null;
    try {
      const result = await fetch(form.action, {
        method: 'POST',
        credentials: 'omit',
        cache: 'no-store',
        redirect: 'error',
        referrerPolicy: 'no-referrer',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          email: fields.get('email'),
          route,
          step_app: fields.get('step_app') || null,
          consent: fields.has('consent'),
          consent_version: form.dataset.consentVersion,
          locale: document.documentElement.lang,
          token: verifyToken,
          ...campaign
        }),
        signal: AbortSignal.timeout(15000)
      });
      if (!result.ok || (await result.json()).ok !== true) throw new Error('Signup failed');
    } catch {
      status.textContent = status.dataset.failure;
      verifyToken = undefined;
      sending = false;
      window.turnstile.reset(widget);
      return;
    }
    sending = false;
    registered = true;
    form.reset();
    form.hidden = true;
    cta.setAttribute('aria-expanded', 'false');
    cta.hidden = true;
    success.hidden = false;
    success.focus();
    document.dispatchEvent(new CustomEvent('tabiji:signup', {detail: route}));
    window.turnstile.remove(widget);
  });
})();
