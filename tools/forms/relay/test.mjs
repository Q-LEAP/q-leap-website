// Tests the relay without Cloudflare or Brevo: worker.js runs in Node with Brevo's API simulated.
// Usage: node tools/forms/relay/test.mjs
import assert from 'node:assert/strict';
import worker from './worker.js';

const env = {
  BREVO_API_KEY: 'test-key',
  RECIPIENT: 'digital@q-leap.eu',
  JOBS_RECIPIENT: 'jobs@q-leap.eu',
  SENDER_EMAIL: 'bot@q-leap.eu',
  SENDER_NAME: 'Site q-leap.eu',
  ALLOWED_ORIGINS: 'https://q-leap.eu,https://q-leap.github.io',
};
const SITE = 'https://q-leap.eu';

let sent = [];
let brevo = { send: 201, domain: { status: 200, body: { domain: 'q-leap.eu', verified: true, authenticated: true } } };
globalThis.fetch = async (url, init = {}) => {
  assert.equal(init.headers['api-key'], 'test-key');
  if (url === 'https://api.brevo.com/v3/smtp/email') {
    sent.push(JSON.parse(init.body));
    return new Response(JSON.stringify({ messageId: '<x@brevo>' }), { status: brevo.send });
  }
  if (url === 'https://api.brevo.com/v3/senders/domains/q-leap.eu') {
    return new Response(JSON.stringify(brevo.domain.body), { status: brevo.domain.status });
  }
  throw new Error(`unexpected fetch ${url}`);
};

const post = (form, origin = SITE) => worker.fetch(new Request('https://relay.test/', { method: 'POST', body: form, headers: { Origin: origin } }), env);
const pdf = (name, size) => new File([new Uint8Array(size).fill(37)], name, { type: 'application/pdf' });
const application = (files) => {
  const form = new FormData();
  form.append('Type de demande', 'Candidature spontanée');
  form.append('Nom', 'Test <b>Lucas</b>');
  form.append('E-mail', 'candidat@example.com');
  form.append('_subject', 'Candidature spontanée\r\nBcc: evil@example.com');
  form.append('_replyto', 'candidat@example.com');
  files.forEach(([label, file]) => form.append(label, file));
  return form;
};
const tests = [];
const test = (name, run) => tests.push([name, run]);

test('application with CV and cover letter: one mail, both attached', async () => {
  const response = await post(application([['CV', pdf('cv.pdf', 300_000)], ['Lettre de motivation', pdf('lettre.pdf', 1000)]]));
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), { ok: true });
  assert.equal(response.headers.get('Access-Control-Allow-Origin'), SITE);
  assert.equal(sent.length, 1);
  const [mail] = sent;
  assert.deepEqual(mail.to, [{ email: 'digital@q-leap.eu' }]);
  assert.equal(mail.sender.email, 'bot@q-leap.eu');
  assert.equal(mail.subject, 'Candidature spontanée Bcc: evil@example.com', 'no header injection');
  assert.deepEqual(mail.replyTo, { email: 'candidat@example.com' });
  assert.deepEqual(mail.attachment.map((file) => file.name), ['cv.pdf', 'lettre.pdf']);
  assert.equal(Buffer.from(mail.attachment[0].content, 'base64').length, 300_000);
  assert.match(mail.htmlContent, /Test &lt;b&gt;Lucas&lt;\/b&gt;/, 'fields are escaped');
  assert.doesNotMatch(mail.htmlContent, /_subject|_replyto/);
});

test('contact form without file', async () => {
  const form = new FormData();
  form.append('Type de demande', 'Contact général');
  form.append('Message', 'Bonjour');
  form.append('_subject', 'Contact : devis');
  const response = await post(form);
  assert.equal(response.status, 200);
  assert.equal(sent[0].attachment, undefined);
  assert.equal(sent[0].replyTo, undefined);
});

test('CV over 4 MB is refused before Brevo', async () => {
  const response = await post(application([['CV', pdf('cv.pdf', 4 * 1024 * 1024 + 1)]]));
  assert.equal(response.status, 413);
  assert.equal(sent.length, 0);
});

test('file type Brevo would refuse', async () => {
  const response = await post(application([['CV', new File(['x'], 'cv.exe')]]));
  assert.equal(response.status, 415);
  assert.equal(sent.length, 0);
});

test('unknown origin is refused', async () => {
  const response = await post(application([]), 'https://evil.example');
  assert.equal(response.status, 403);
  assert.equal(sent.length, 0);
});

test('Brevo failure becomes a 502 (the site shows its e-mail fallback)', async () => {
  brevo.send = 400;
  const response = await post(application([]));
  brevo.send = 201;
  assert.equal(response.status, 502);
  assert.equal((await response.json()).ok, false);
});

const withReply = (type, lang, topic, email = 'visiteur@example.com') => {
  const form = new FormData();
  form.append('Message', 'Bonjour <script>');
  form.append('_subject', 'Formulaire');
  if (email) form.append('_replyto', email);
  form.append('_autoreply', type);
  if (lang) form.append('_lang', lang);
  if (topic !== undefined) form.append('_topic', topic);
  return form;
};

test('autoreply: team mail first, then the visitor gets a French acknowledgement', async () => {
  const response = await post(withReply('training', 'fr', 'ISTQB® Foundation <b>Level</b>'));
  assert.deepEqual(await response.json(), { ok: true });
  assert.equal(sent.length, 2);
  const [team, reply] = sent;
  assert.deepEqual(team.to, [{ email: 'digital@q-leap.eu' }]);
  assert.deepEqual(reply.to, [{ email: 'visiteur@example.com' }]);
  assert.deepEqual(reply.replyTo, { email: 'digital@q-leap.eu' }, 'answering the acknowledgement reaches the team');
  assert.equal(reply.sender.name, 'Q-Leap');
  assert.equal(reply.subject, 'Nous avons bien reçu votre demande de formation – Q-Leap');
  assert.match(reply.htmlContent, /Bonjour,/);
  assert.match(reply.htmlContent, /ISTQB® Foundation &lt;b&gt;Level&lt;\/b&gt;/, 'topic is escaped');
  assert.doesNotMatch(reply.htmlContent, /Bonjour &lt;script|<script/, 'no visitor text in the acknowledgement');
  assert.equal(reply.attachment, undefined);
});

test('job applications go to jobs@, and answering the acknowledgement reaches jobs@ too', async () => {
  sent = [];
  const response = await post(withReply('job', 'fr', 'Test Manager (M/F)'));
  assert.deepEqual(await response.json(), { ok: true });
  const [team, reply] = sent;
  assert.deepEqual(team.to, [{ email: 'jobs@q-leap.eu' }]);
  assert.equal(team.sender.name, 'Site q-leap.eu');
  assert.deepEqual(reply.replyTo, { email: 'jobs@q-leap.eu' });
  sent = [];
  await post(withReply('contact', 'fr'));
  assert.deepEqual(sent[0].to, [{ email: 'digital@q-leap.eu' }], 'contact requests stay on RECIPIENT');
});

test('autoreply in English, and English when the language is unknown', async () => {
  await post(withReply('job', 'en', 'Test Analyst (M/F)'));
  assert.equal(sent[1].subject, 'We have received your application – Q-Leap');
  assert.match(sent[1].htmlContent, /Thank you for applying for the <strong>Test Analyst \(M\/F\)<\/strong> position/);
  sent = [];
  await post(withReply('contact', 'de'));
  assert.equal(sent[1].subject, 'We have received your message – Q-Leap');
});

test('autoreply without topic uses the generic text (unsolicited application)', async () => {
  await post(withReply('job', 'fr', ''));
  assert.match(sent[1].htmlContent, /candidature spontanée/);
  assert.doesNotMatch(sent[1].htmlContent, /<strong><\/strong>/);
});

test('no autoreply without a valid visitor address, an unknown type, or AUTOREPLY=off', async () => {
  await post(withReply('contact', 'fr', undefined, 'not-an-address'));
  assert.equal(sent.length, 1);
  sent = [];
  await post(withReply('hello', 'fr'));
  assert.equal(sent.length, 1);
  sent = [];
  env.AUTOREPLY = 'off';
  await post(withReply('contact', 'fr'));
  delete env.AUTOREPLY;
  assert.equal(sent.length, 1);
});

test('a failed autoreply does not fail the request (the team got it)', async () => {
  let calls = 0;
  const original = globalThis.fetch;
  globalThis.fetch = async (url, init) => (++calls === 2 ? new Response('quota', { status: 402 }) : original(url, init));
  const response = await post(withReply('contact', 'fr'));
  globalThis.fetch = original;
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), { ok: true });
});

test('preflight', async () => {
  const response = await worker.fetch(new Request('https://relay.test/', { method: 'OPTIONS', headers: { Origin: SITE } }), env);
  assert.equal(response.status, 204);
  assert.equal(response.headers.get('Access-Control-Allow-Origin'), SITE);
});

test('health: OK only when the domain is authenticated', async () => {
  const health = () => worker.fetch(new Request('https://relay.test/health'), env);
  assert.equal((await health()).status, 200);
  brevo.domain.body = { domain: 'q-leap.eu', verified: true, authenticated: false };
  const pending = await health();
  assert.equal(pending.status, 502);
  assert.equal((await pending.json()).authenticated, false);
  brevo.domain = { status: 401, body: { code: 'unauthorized' } };
  assert.equal((await health()).status, 502);
  brevo.domain = { status: 200, body: { domain: 'q-leap.eu', verified: true, authenticated: true } };
});

// Abuse limits, with a fake KV namespace: past the hourly limit the address gets a 429 and nothing
// is sent; the acknowledgement goes once a day per address, the team gets every request.
const kv = () => { const store = new Map(); return { get: async (k) => store.get(k) ?? null, put: async (k, v) => { store.set(k, v); } }; };
const contactForm = () => {
  const form = new FormData();
  form.append('Message', 'Bonjour');
  form.append('_replyto', 'visiteur@example.com');
  form.append('_autoreply', 'contact');
  return form;
};
const from = (limited, ip = '203.0.113.9') => worker.fetch(new Request('https://relay.test/', { method: 'POST', body: contactForm(), headers: { Origin: SITE, 'CF-Connecting-IP': ip } }), limited);
test('limit per address: 429 past 10 forms an hour, nothing sent', async () => {
  const limited = { ...env, LIMITS: kv() };
  for (let i = 0; i < 10; i += 1) assert.equal((await from(limited)).status, 200);
  const before = sent.length;
  assert.equal((await from(limited)).status, 429);
  assert.equal(sent.length, before);
  assert.equal((await from(limited, '198.51.100.7')).status, 200); // another address is not affected
});
test('IPv6: the whole /64 counts as one address', async () => {
  const limited = { ...env, LIMITS: kv() };
  for (let i = 0; i < 10; i += 1) assert.equal((await from(limited, `2001:db8:1:2::${i + 1}`)).status, 200);
  assert.equal((await from(limited, '2001:db8:1:2:ffff::9')).status, 429);
});
test('one acknowledgement a day per address; the team still gets each request', async () => {
  const limited = { ...env, LIMITS: kv() };
  await from(limited);
  await from(limited, '198.51.100.7');
  assert.deepEqual(sent.map((mail) => mail.to[0].email), ['digital@q-leap.eu', 'visiteur@example.com', 'digital@q-leap.eu']);
});

let failed = 0;
for (const [name, run] of tests) {
  sent = [];
  try {
    await run();
    console.log(`ok    ${name}`);
  } catch (error) {
    failed += 1;
    console.log(`FAIL  ${name}\n      ${error.message}`);
  }
}
console.log(failed ? `${failed} test(s) failed` : `${tests.length} tests passed`);
process.exit(failed ? 1 : 0);
