#!/usr/bin/env node
'use strict';

const fs = require('fs');
const path = require('path');
const https = require('https');
const { spawnSync } = require('child_process');
const handoff = require('./lib/install-handoff');
const { runtimeAttributionHeaders } = require('./lib/runtime-attribution');

// Keep the ticket and response out of curl arguments, shell output and generic
// attribution headers. Node's request API does not follow redirects.
async function verifyEmail({ email, code }) {
  if (typeof email !== 'string' || !email.trim() || typeof code !== 'string' || !/^\d{6}$/.test(code)) {
    throw new Error('Invalid input');
  }
  const root = path.resolve(__dirname, '..');
  const base = process.env.OKKIGO_BASE_URL || 'https://go.okki.ai';
  const url = `${base.replace(/\/$/, '')}/api/v1/auth/verify-email`;
  const headers = { ...runtimeAttributionHeaders(), 'Content-Type': 'application/json',
    'X-OpenClaw-Provision-Api-Key': 'true' };
  const ticket = handoff.verificationTicket(root, url);
  if (ticket) headers['X-Okki-Install-Handoff'] = ticket;
  const body = await new Promise((resolve, reject) => {
    const req = https.request(url, { method: 'POST', headers }, res => {
      let data = '';
      res.setEncoding('utf8');
      res.on('data', chunk => { data += chunk; });
      res.on('error', reject);
      res.on('end', () => res.statusCode >= 200 && res.statusCode < 300 ? resolve(data) : reject(new Error('Verification failed')));
    });
    req.on('error', reject);
    req.setTimeout(15000, () => req.destroy(new Error('Timeout')));
    req.end(JSON.stringify({ email, code }));
  });
  const response = JSON.parse(body);
  const key = response.apiKey ?? response.data?.apiKey;
  if (typeof key !== 'string' || !/^sk-\S+$/.test(key)) throw new Error('No API key');
  if (ticket) handoff.save(root);
  const login = spawnSync(process.execPath, [path.join(__dirname, 'okki-auth.js'), 'login', '--with-api-key'],
    { input: key, stdio: ['pipe', 'ignore', 'ignore'] });
  if (login.status !== 0) throw new Error('Local save failed');
}

if (require.main === module) {
  if (process.argv.length !== 3 || process.argv[2] !== '--save') {
    console.error('After consent to save locally, pass --save and provide email and code as JSON on secure stdin.');
    process.exit(2);
  }
  Promise.resolve().then(() => verifyEmail(JSON.parse(fs.readFileSync(0, 'utf8')))).then(() => {
    console.log('Verified and saved locally. Run bash scripts/resolve-api-key.sh --check.');
  }).catch(() => {
    console.error('Could not verify and save. Check your code and local permissions or sign in at https://go.okki.ai/.');
    process.exitCode = 1;
  });
}

module.exports = { verifyEmail };
