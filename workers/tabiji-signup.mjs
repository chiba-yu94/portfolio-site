const PATH = '/api/tabiji/signup';
const PRODUCTION_ORIGIN = 'https://yutchiapps.com';
const LOCAL_HOSTS = new Set(['127.0.0.1', 'localhost']);
const CONSENT_VERSION = 'tabiji-contact-v1';
const LOCALES = new Set(['ja', 'es', 'en']);
const ROUTES = new Set(['tokaido', 'camino', 'both']);
const CAMPAIGN_KEYS = ['utm_source', 'utm_medium', 'utm_campaign'];
const CAMPAIGN_VALUE = /^[A-Za-z0-9][A-Za-z0-9._~-]{0,63}$/;
const EMAIL_LOCAL = /^[a-z0-9.!#$%&'*+\/=?^_`{|}~-]{1,64}$/;
const EMAIL_DOMAIN = /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/;
const MAX_BODY_BYTES = 4096;
const TEST_SECRET = /^[123]x0{28,}[A-Z]{2}$/;

function response(status, ok = false) {
  return Response.json({ok}, {
    status,
    headers: {'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'}
  });
}

async function readBody(request) {
  if (!request.body || Number(request.headers.get('content-length')) > MAX_BODY_BYTES) return null;
  const reader = request.body.getReader();
  const buffer = new Uint8Array(MAX_BODY_BYTES);
  let length = 0;
  try {
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      if (length + value.length > buffer.length) {
        await reader.cancel();
        return null;
      }
      buffer.set(value, length);
      length += value.length;
    }
    return JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(buffer.subarray(0, length)));
  } catch {
    return null;
  } finally {
    reader.releaseLock();
  }
}

function normalizeEmail(value) {
  if (typeof value !== 'string' || /[\r\n]/.test(value)) return null;
  const trimmed = value.trim();
  if (trimmed.length > 254 || !/^[!-~]+$/.test(trimmed)) return null;
  const email = trimmed.toLowerCase();
  const parts = email.split('@');
  if (parts.length !== 2) return null;
  const [local, domain] = parts;
  if (!EMAIL_LOCAL.test(local) || local.startsWith('.') || local.endsWith('.') || local.includes('..') ||
      !EMAIL_DOMAIN.test(domain)) return null;
  return email;
}

function campaignValues(body) {
  return CAMPAIGN_KEYS.map(key => {
    const value = body[key];
    return typeof value === 'string' && CAMPAIGN_VALUE.test(value) ? value : null;
  });
}

async function verifyTurnstile(env, token, hostname, local) {
  const secret = env.TABIJI_TURNSTILE_SECRET;
  if (typeof secret !== 'string' || !secret || (!local && TEST_SECRET.test(secret))) return false;
  const verify = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
    method: 'POST',
    body: new URLSearchParams({secret, response: token}),
    signal: AbortSignal.timeout(7000)
  });
  if (!verify.ok) throw new Error('Verification service unavailable');
  const result = await verify.json();
  if (result.success !== true) return false;
  if (local && TEST_SECRET.test(secret)) return true;
  return result.hostname === hostname && result.action === 'tabiji_signup';
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== PATH) return response(404);
    if (request.method !== 'POST') {
      const invalid = response(405);
      invalid.headers.set('Allow', 'POST');
      return invalid;
    }

    const local = env.TABIJI_LOCAL_PREVIEW === '1' && LOCAL_HOSTS.has(url.hostname);
    if ((!local && url.origin !== PRODUCTION_ORIGIN) ||
        request.headers.get('origin') !== url.origin || url.search) return response(403);
    const contentType = request.headers.get('content-type')?.split(';', 1)[0].trim().toLowerCase();
    if (contentType !== 'application/json') return response(415);

    const body = await readBody(request);
    if (!body || typeof body !== 'object' || Array.isArray(body)) return response(400);
    const {locale, route, step_app: stepApp, consent, consent_version: consentVersion, token} = body;
    const email = normalizeEmail(body.email);
    if (!email || !LOCALES.has(locale) || (route != null && !ROUTES.has(route)) ||
        ![null, 'yes', 'no'].includes(stepApp ?? null) || consent !== true || consentVersion !== CONSENT_VERSION ||
        typeof token !== 'string' || !token || token.length > 2048) return response(400);

    try {
      if (!await verifyTurnstile(env, token, url.hostname, local)) return response(403);
      const [source, medium, campaign] = campaignValues(body);
      const result = await env.TABIJI_DB.prepare(
        'INSERT INTO signups (email, market, locale, route, step_app, utm_source, utm_medium, utm_campaign, created_at, contact_consent, consent_version) ' +
        'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?) ON CONFLICT(email, market) DO NOTHING'
      ).bind(
        email, locale, locale, route ?? null, stepApp ?? null, source, medium, campaign, new Date().toISOString(), CONSENT_VERSION
      ).run();
      return result.success === true ? response(200, true) : response(503);
    } catch {
      // A provider error can include request details. Send only a generic response.
      return response(503);
    }
  }
};
