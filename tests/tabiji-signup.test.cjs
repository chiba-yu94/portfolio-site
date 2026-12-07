'use strict';

const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const path = require('node:path');
const {DatabaseSync} = require('node:sqlite');
const {test} = require('node:test');

const origin = 'https://yutchiapps.com';
const endpoint = origin + '/api/tabiji/signup';
const migration = readFileSync(path.join(__dirname, '../migrations/tabiji/0001_signups.sql'), 'utf8');
const valid = {
  email: '  Hiker+Tabiji@Example.TEST ',
  locale: 'es',
  route: 'camino',
  step_app: 'yes',
  consent: true,
  consent_version: 'tabiji-contact-v1',
  token: 'turnstile-test-token',
  utm_source: 'community',
  utm_medium: 'post',
  utm_campaign: 'tabiji-es',
};

async function fixture(t) {
  const {default: worker} = await import('../workers/tabiji-signup.mjs');
  const database = new DatabaseSync(':memory:');
  database.exec(migration);
  t.after(() => database.close());
  const db = {
    prepare(sql) {
      return {
        bind(...args) {
          return {run() {
            database.prepare(sql).run(...args);
            return {success: true};
          }};
        },
      };
    },
  };
  const verification = {success: true, hostname: 'yutchiapps.com', action: 'tabiji_signup'};
  const verify = t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(url, 'https://challenges.cloudflare.com/turnstile/v0/siteverify');
    assert.equal(options.method, 'POST');
    assert.deepEqual([...options.body.keys()], ['secret', 'response']);
    assert.equal(options.body.get('response'), valid.token);
    return Response.json(verification);
  });
  const send = (body = JSON.stringify(valid), options = {}) => worker.fetch(
    new Request(options.url ?? endpoint, {
      method: options.method ?? 'POST',
      headers: {'Content-Type': 'application/json', Origin: origin, ...options.headers},
      body,
    }),
    {TABIJI_DB: options.db ?? db, TABIJI_TURNSTILE_SECRET: 'dummy-unit-only-secret', ...options.env},
  );
  const rows = () => database.prepare('SELECT * FROM signups ORDER BY market').all();
  return {rows, send, verification, verify};
}

test('signup normalizes email and deduplicates retries per market without exposing membership', async t => {
  const {send, rows, verify} = await fixture(t);
  const first = await send();
  assert.equal(first.status, 200);
  assert.equal(first.headers.get('cache-control'), 'no-store');
  assert.deepEqual(await first.json(), {ok: true});
  const duplicate = await send(JSON.stringify({...valid, email: 'hiker+tabiji@example.test', route: 'both'}));
  assert.equal(duplicate.status, 200);
  assert.deepEqual(await duplicate.json(), {ok: true});
  const otherMarket = await send(JSON.stringify({...valid, locale: 'en', route: null, step_app: null}));
  assert.equal(otherMarket.status, 200);
  assert.equal(verify.mock.callCount(), 3);
  const entries = rows();
  assert.deepEqual(entries.map(row => row.market), ['en', 'es']);
  const [en, es] = entries;
  assert.equal(en.route, null);
  assert.equal(en.step_app, null);
  assert.equal(es.email, 'hiker+tabiji@example.test');
  assert.equal(es.locale, 'es');
  assert.equal(es.route, 'camino');
  assert.equal(es.step_app, 'yes');
  assert.equal(es.utm_source, 'community');
  assert.equal(es.utm_medium, 'post');
  assert.equal(es.utm_campaign, 'tabiji-es');
  assert.equal(es.consent_version, 'tabiji-contact-v1');
  assert.equal(es.contact_consent, 1);
  assert.ok(!Number.isNaN(Date.parse(es.created_at)));
});

test('signup drops malformed UTM values and validates input before visiting Turnstile', async t => {
  const {send, rows, verify} = await fixture(t);
  for (const fields of [
    {consent: false}, {consent_version: 'outdated'}, {email: 'bad@example'},
    {email: 'a..b@example.test'}, {email: 'a@b.test\r\n'}, {route: 'not-a-route'},
    {locale: 'xx'}, {step_app: 'free text'}, {token: 'x'.repeat(2049)},
  ]) {
    assert.equal((await send(JSON.stringify({...valid, ...fields}))).status, 400);
  }
  for (const body of ['{', 'x'.repeat(4097), null]) assert.equal((await send(body)).status, 400);
  assert.equal((await send('{}', {headers: {'Content-Type': 'application/x-www-form-urlencoded'}})).status, 415);
  assert.equal((await send('{}', {headers: {Origin: 'https://example.test'}})).status, 403);
  assert.equal((await send('{}', {url: endpoint + '?unexpected=true'})).status, 403);
  assert.equal(verify.mock.callCount(), 0);

  assert.equal((await send(JSON.stringify({
    ...valid, utm_source: 'private@example.test', utm_medium: 'x'.repeat(65), utm_campaign: {name: 'unexpected'},
  }))).status, 200);
  const [row] = rows();
  assert.deepEqual([row.utm_source, row.utm_medium, row.utm_campaign], [null, null, null]);
});

test('signup rejects invalid challenges and API reads and reports database failure generically', async t => {
  const {send, rows, verification, verify} = await fixture(t);
  for (const option of [
    {url: origin + '/api/tabiji/'}, {method: 'GET'}, {method: 'OPTIONS'},
  ]) {
    const response = await send(null, option);
    assert.equal(response.status, option.url ? 404 : 405);
    assert.deepEqual(await response.json(), {ok: false});
  }
  assert.equal(verify.mock.callCount(), 0);
  for (const fields of [
    {success: false}, {hostname: 'wrong.example'}, {action: 'wrong'},
  ]) {
    Object.assign(verification, {success: true, hostname: 'yutchiapps.com', action: 'tabiji_signup'}, fields);
    const response = await send();
    assert.equal(response.status, 403);
    assert.deepEqual(await response.json(), {ok: false});
  }
  Object.assign(verification, {success: true, hostname: 'yutchiapps.com', action: 'tabiji_signup'});
  const result = await send(undefined, {db: {prepare() { throw new Error('Sensitive database details'); }}});
  assert.equal(result.status, 503);
  assert.deepEqual(await result.json(), {ok: false});
  assert.deepEqual(rows(), []);
});
