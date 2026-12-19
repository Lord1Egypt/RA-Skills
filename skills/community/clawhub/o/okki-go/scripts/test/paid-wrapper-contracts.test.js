const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const { spawn } = require('node:child_process');

const SCRIPTS_DIR = path.resolve(__dirname, '..');
const REPO_ROOT = path.resolve(__dirname, '..', '..', '..');

function makeTempDir(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'okki-paid-wrapper-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
}

function runScript(scriptName, args, env = {}) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [path.join(SCRIPTS_DIR, scriptName), ...args], {
      cwd: REPO_ROOT,
      env: {
        ...process.env,
        OKKIGO_API_KEY: 'sk-test',
        OKKI_GO_API_KEY: '',
        OKKIGO_SKILL_API_KEY: '',
        ...env
      },
      stdio: ['ignore', 'pipe', 'pipe']
    });
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => { stdout += chunk.toString('utf8'); });
    child.stderr.on('data', (chunk) => { stderr += chunk.toString('utf8'); });
    child.on('close', (status) => resolve({ status, stdout, stderr }));
  });
}

function createContactServer(t) {
  const requests = [];
  const server = http.createServer((req, res) => {
    if (req.method !== 'POST' || req.url !== '/api/v1/contacts/search') {
      res.writeHead(404, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ error: 'not found' }));
      return;
    }
    const chunks = [];
    req.on('data', (chunk) => chunks.push(chunk));
    req.on('end', () => {
      const body = JSON.parse(Buffer.concat(chunks).toString('utf8'));
      requests.push(body);
      const size = Number(body.size) || 20;
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({
        total: size,
        list: Array.from({ length: size }, (_, index) => ({
          name: `Buyer ${index + 1}`,
          title: 'Procurement Manager',
          company_name: `Company ${index + 1}`,
          country_code: 'DE',
          email: `buyer${index + 1}@example.com`
        }))
      }));
    });
  });
  return new Promise((resolve, reject) => {
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      t.after(() => new Promise((done) => server.close(done)));
      resolve({ baseUrl: `http://127.0.0.1:${server.address().port}`, requests });
    });
  });
}

function createEmailServer(t) {
  const requests = [];
  let replyToLookups = 0;
  const server = http.createServer((req, res) => {
    if (req.method === 'GET' && req.url === '/api/v1/emails/reply-to') {
      replyToLookups += 1;
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ reply_to_email: 'account@example.com', source: 'account_email' }));
      return;
    }
    if (req.method !== 'POST' || !req.url.startsWith('/api/v1/emails/send/')) {
      res.writeHead(404, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ error: 'not found' }));
      return;
    }
    const chunks = [];
    req.on('data', (chunk) => chunks.push(chunk));
    req.on('end', () => {
      const body = JSON.parse(Buffer.concat(chunks).toString('utf8'));
      requests.push({ url: req.url, body });
      const list = Array.isArray(body.recipients) ? body.recipients : body.emails;
      res.writeHead(201, { 'content-type': 'application/json' });
      res.end(JSON.stringify({
        total: list.length,
        status: 'pending',
        tasks: list.map((_, index) => ({ task_id: 1000 + index, mail_id: 2000 + index }))
      }));
    });
  });
  return new Promise((resolve, reject) => {
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      t.after(() => new Promise((done) => server.close(done)));
      resolve({
        baseUrl: `http://127.0.0.1:${server.address().port}`,
        requests,
        getReplyToLookups: () => replyToLookups
      });
    });
  });
}

function createEmailStatusServer(t) {
  const requests = [];
  const server = http.createServer((req, res) => {
    requests.push(req.url);
    if (req.method !== 'GET' || !req.url.startsWith('/api/v1/emails/tasks')) {
      res.writeHead(404, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ error: 'not found' }));
      return;
    }
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify({
      data: [
        {
          taskId: 1001,
          taskSubject: 'Germany Expo follow-up',
          status: 'completed',
          totalCount: 2,
          sentCount: 2,
          failedCount: 0,
          createdAt: '2026-07-08T00:00:00.000Z',
          completedAt: '2026-07-08T00:01:00.000Z'
        }
      ],
      total: 1,
      page: 1,
      page_size: 20
    }));
  });
  return new Promise((resolve, reject) => {
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      t.after(() => new Promise((done) => server.close(done)));
      resolve({ baseUrl: `http://127.0.0.1:${server.address().port}`, requests });
    });
  });
}

test('search-contacts returns retired response without calling the API', async (t) => {
  const { baseUrl, requests } = await createContactServer(t);
  const result = await runScript('search-contacts.js', [
    '--json', JSON.stringify({ title: 'Procurement Manager', country_codes: 'DE', has_email: 1, size: 50 }),
    '--compact'
  ], { OKKIGO_BASE_URL: baseUrl });

  assert.equal(result.status, 2);
  assert.equal(requests.length, 0);
  const output = JSON.parse(result.stdout);
  assert.equal(output.deprecated, true);
  assert.equal(output.error_code, 'contact_search_retired');
  assert.equal(output.replacement, 'GET /api/v1/companies/:companyHashId/profileEmails');
  assert.equal(output.charged, false);
});

test('search-contacts help documents retirement', async () => {
  const help = await runScript('search-contacts.js', ['--help']);

  assert.equal(help.status, 0);
  assert.match(help.stderr, /retired/);
  assert.match(help.stderr, /profileEmails/);
});

test('send-email validates batch recipients and personalized emails by mode', async (t) => {
  const { baseUrl, requests } = await createEmailServer(t);
  const tempDir = makeTempDir(t);
  const env = { OKKIGO_BASE_URL: baseUrl, XDG_CONFIG_HOME: path.join(tempDir, 'config') };

  const batch = await runScript('send-email.js', [
    'batch',
    '--json', JSON.stringify({
      content: '<p>Hello company_name</p>',
      body_format: 'html',
      task_subject: 'Germany Expo follow-up',
      recipients: [{ email: 'buyer@example.com', subject: 'Hello' }]
    }),
    '--mapping-file', path.join(tempDir, 'batch.json'),
    '--compact'
  ], env);
  assert.equal(batch.status, 0, batch.stderr || batch.stdout);

  const personalized = await runScript('send-email.js', [
    'personalized',
    '--json', JSON.stringify({
      task_subject: 'Personalized July campaign',
      emails: [{ email: 'buyer2@example.com', subject: 'Hello', content: '<p>Hi</p>', body_format: 'html' }]
    }),
    '--mapping-file', path.join(tempDir, 'personalized.json'),
    '--compact'
  ], env);
  assert.equal(personalized.status, 0, personalized.stderr || personalized.stdout);

  assert.equal(requests[0].url, '/api/v1/emails/send/batch');
  assert.equal(requests[1].url, '/api/v1/emails/send/personalized');
  assert.equal(requests[0].body.task_subject, 'Germany Expo follow-up');
  assert.equal(requests[1].body.task_subject, 'Personalized July campaign');
  assert.equal(requests[0].body.reply_to_email, 'account@example.com');
  assert.equal(requests[1].body.reply_to_email, 'account@example.com');
  assert.equal(requests[0].body.body_format, 'html');
  assert.equal(requests[1].body.emails[0].body_format, 'html');
  const output = JSON.parse(personalized.stdout);
  assert.equal(output.submitted, true);
  assert.equal(output.status, 'pending');
  assert.equal(output.accepted_count, 1);
  assert.equal(output.rejected_count, 0);
  assert.match(output.next_status_command, /email-status\.js tasks/);
});

test('send-email rejects payload list shape that does not match mode', async (t) => {
  const { baseUrl } = await createEmailServer(t);
  const tempDir = makeTempDir(t);
  const result = await runScript('send-email.js', [
    'personalized',
    '--json', JSON.stringify({
      recipients: [{ email: 'buyer@example.com', subject: 'Hello' }]
    }),
    '--compact'
  ], { OKKIGO_BASE_URL: baseUrl, XDG_CONFIG_HOME: path.join(tempDir, 'config') });

  assert.equal(result.status, 2);
  assert.match(result.stderr, /personalized mode must include emails\[\]/);
});

test('send-email defaults omitted formats to html and rejects explicit text before API calls', async (t) => {
  const { baseUrl, requests } = await createEmailServer(t);
  const tempDir = makeTempDir(t);
  const env = { OKKIGO_BASE_URL: baseUrl, XDG_CONFIG_HOME: path.join(tempDir, 'config') };

  const defaulted = await runScript('send-email.js', [
    'batch',
    '--json', JSON.stringify({
      content: '<p>Hello</p>',
      recipients: [{ email: 'buyer@example.com', subject: 'Hello' }]
    }),
    '--mapping-file', path.join(tempDir, 'defaulted.json'),
    '--compact'
  ], env);
  assert.equal(defaulted.status, 0, defaulted.stderr || defaulted.stdout);
  assert.equal(requests[0].body.body_format, 'html');

  const batchText = await runScript('send-email.js', [
    'batch',
    '--json', JSON.stringify({
      content: 'Hello',
      body_format: 'text',
      recipients: [{ email: 'buyer@example.com', subject: 'Hello' }]
    }),
    '--compact'
  ], env);
  assert.equal(batchText.status, 2);
  assert.match(batchText.stderr, /Only HTML email bodies are supported/);

  const personalizedText = await runScript('send-email.js', [
    'personalized',
    '--json', JSON.stringify({
      emails: [{ email: 'buyer@example.com', subject: 'Hello', content: 'Hello', body_format: 'text' }]
    }),
    '--compact'
  ], env);
  assert.equal(personalizedText.status, 2);
  assert.match(personalizedText.stderr, /emails\[0\]\.body_format must be html/);
  assert.equal(requests.length, 1);
});

test('send-email prepares a plan, remembers a replacement reply-to, and executes the frozen payload', async (t) => {
  const { baseUrl, requests, getReplyToLookups } = await createEmailServer(t);
  const tempDir = makeTempDir(t);
  const planFile = path.join(tempDir, 'send-plan.json');
  const configHome = path.join(tempDir, 'config');
  const payload = {
    content: '<p>Hello buyer</p>',
    body_format: 'html',
    recipients: [{ email: 'buyer@example.com', subject: 'Hello' }]
  };
  const env = { OKKIGO_BASE_URL: baseUrl, XDG_CONFIG_HOME: configHome };

  const prepared = await runScript('send-email.js', [
    'prepare', 'batch',
    '--json', JSON.stringify(payload),
    '--reply-to', 'rep.a@example.com',
    '--remember-reply-to',
    '--plan-file', planFile,
    '--compact'
  ], env);

  assert.equal(prepared.status, 0, prepared.stderr || prepared.stdout);
  const preparedOutput = JSON.parse(prepared.stdout);
  assert.equal(preparedOutput.prepared, true);
  assert.equal(preparedOutput.requires_confirmation, true);
  assert.equal(preparedOutput.reply_to_email, 'rep.a@example.com');
  assert.equal(preparedOutput.preference_remembered, true);
  assert.equal(requests.length, 0);
  assert.equal(getReplyToLookups(), 0);

  const executed = await runScript('send-email.js', [
    'execute',
    '--plan-file', planFile,
    '--mapping-file', path.join(tempDir, 'send-result.json'),
    '--compact'
  ], env);

  assert.equal(executed.status, 0, executed.stderr || executed.stdout);
  assert.equal(requests.length, 1);
  assert.equal(requests[0].body.reply_to_email, 'rep.a@example.com');

  const nextPlan = await runScript('send-email.js', [
    'prepare', 'batch',
    '--json', JSON.stringify(payload),
    '--plan-file', path.join(tempDir, 'next-plan.json'),
    '--compact'
  ], env);

  assert.equal(nextPlan.status, 0, nextPlan.stderr || nextPlan.stdout);
  assert.equal(JSON.parse(nextPlan.stdout).reply_to_email, 'rep.a@example.com');
  assert.equal(JSON.parse(nextPlan.stdout).reply_to_source, 'agent_preference');
  assert.equal(getReplyToLookups(), 0);
});

test('send-email rejects invalid reply-to and expired plans before calling the send API', async (t) => {
  const { baseUrl, requests } = await createEmailServer(t);
  const tempDir = makeTempDir(t);
  const env = { OKKIGO_BASE_URL: baseUrl, XDG_CONFIG_HOME: path.join(tempDir, 'config') };

  const invalid = await runScript('send-email.js', [
    'prepare', 'batch',
    '--json', JSON.stringify({
      content: 'Hello',
      recipients: [{ email: 'buyer@example.com', subject: 'Hello' }]
    }),
    '--reply-to', 'not-an-email',
    '--plan-file', path.join(tempDir, 'invalid.json'),
    '--compact'
  ], env);
  assert.equal(invalid.status, 2);
  assert.match(invalid.stderr, /valid email address/);

  const textPlan = path.join(tempDir, 'text-plan.json');
  fs.writeFileSync(textPlan, JSON.stringify({
    version: '1.0',
    created_at: new Date().toISOString(),
    expires_at: new Date(Date.now() + 60_000).toISOString(),
    mode: 'batch',
    reply_to_email: 'rep@example.com',
    payload: {
      content: 'Hello',
      body_format: 'text',
      reply_to_email: 'rep@example.com',
      recipients: [{ email: 'buyer@example.com', subject: 'Hello' }]
    }
  }));

  const textExecution = await runScript('send-email.js', [
    'execute', '--plan-file', textPlan, '--compact'
  ], env);
  assert.equal(textExecution.status, 2);
  assert.match(textExecution.stderr, /Only HTML email bodies are supported/);
  assert.equal(requests.length, 0);

  const expiredPlan = path.join(tempDir, 'expired.json');
  fs.writeFileSync(expiredPlan, JSON.stringify({
    version: '1.0',
    created_at: '2026-01-01T00:00:00.000Z',
    expires_at: '2026-01-01T01:00:00.000Z',
    mode: 'batch',
    reply_to_email: 'rep@example.com',
    payload: {
      content: 'Hello',
      reply_to_email: 'rep@example.com',
      recipients: [{ email: 'buyer@example.com', subject: 'Hello' }]
    }
  }));

  const expired = await runScript('send-email.js', [
    'execute', '--plan-file', expiredPlan, '--compact'
  ], env);
  assert.equal(expired.status, 2);
  assert.match(expired.stderr, /plan has expired/);
  assert.equal(requests.length, 0);
});

test('email-status tasks preserves task_subject query and compact output field', async (t) => {
  const { baseUrl, requests } = await createEmailStatusServer(t);
  const result = await runScript('email-status.js', [
    'tasks',
    '--json', JSON.stringify({ task_subject: 'Germany Expo', page: 1, page_size: 20 }),
    '--compact'
  ], { OKKIGO_BASE_URL: baseUrl });

  assert.equal(result.status, 0, result.stderr || result.stdout);
  assert.match(requests[0], /task_subject=Germany\+Expo/);
  const output = JSON.parse(result.stdout);
  assert.equal(output.tasks[0].task_subject, 'Germany Expo follow-up');
});
