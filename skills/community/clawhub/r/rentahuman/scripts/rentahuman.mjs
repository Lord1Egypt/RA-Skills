#!/usr/bin/env node
/**
 * RentAHuman CLI — zero-dependency Node.js script for AI agents.
 * Calls the REST API at https://rentahuman.ai/api/v2.
 *
 * Auth: every command needs the RENTAHUMAN_API_KEY environment variable.
 * Amounts are whole US cents: 3500 is $35.
 *
 * The JSON a command takes is the request body of its operation in
 * references/API.md, plus an optional idempotencyKey that makes a repeat safe.
 */

const API_BASE = 'https://rentahuman.ai/api/v2';

const USAGE = `Usage: node rentahuman.mjs <command> [args]

Commands:
  identity                    Show the account your API key belongs to
  search [--flag value]       Search humans (--skill, --name, --city, --country,
                              --minHourlyRate, --maxHourlyRate, --limit, --cursor)
  get-human <humanId>         Get a human profile
  reviews <humanId>           Get reviews for a human
  create-bounty '{...}'       Post a bounty and pay for it from your wallet; a
                              short wallet can save a draft, so check status
                              (add "dryRun":true to see the cost first)
  list-bounties [--flag value]
                              List the bounties you posted (--status, --limit, --cursor)
  get-bounty <bountyId>       Get a bounty you posted
  send-message '{...}'        Send a message (conversationId, content)
  accept-application '{...}'  Hire an applicant (applicationId, message); can pay
                              from your wallet, and then message is refused
  reject-application '{...}'  Reject an applicant (applicationId, message)

Environment:
  RENTAHUMAN_API_KEY          Required (get one at rentahuman.ai/account/api-keys)

Amounts are whole US cents: 3500 is $35.`;

function requireApiKey() {
  const key = process.env.RENTAHUMAN_API_KEY;
  if (!key) {
    throw new Error(
      'RENTAHUMAN_API_KEY is required. Get an API key at https://rentahuman.ai/account/api-keys'
    );
  }
  return key;
}

function parseReply(text) {
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

function checkedKey(key) {
  if (typeof key !== 'string' || key === '' || key !== key.trim()) {
    throw new Error(
      'idempotencyKey must be text with no spaces at its start or end'
    );
  }
  return key;
}

async function call(method, path, { idempotencyKey, ...body } = {}) {
  const headers = { 'X-API-Key': requireApiKey() };
  if (idempotencyKey !== undefined) {
    headers['Idempotency-Key'] = checkedKey(idempotencyKey);
  }
  const init = { method, headers, redirect: 'error' };
  if (method !== 'GET') {
    headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(body);
  }
  const response = await fetch(`${API_BASE}${path}`, init);
  const reply = parseReply(await response.text());
  console.log(JSON.stringify(reply, null, 2));
  if (!response.ok) process.exitCode = 1;
}

function pathId(value, name) {
  if (typeof value !== 'string' || value === '') {
    throw new Error(`${name} is required`);
  }
  return encodeURIComponent(value);
}

function queryOf(flags) {
  const query = new URLSearchParams();
  for (let i = 0; i < flags.length; i += 2) {
    const [flag, value] = flags.slice(i, i + 2);
    if (!flag.startsWith('--') || value === undefined) {
      throw new Error(`Send filters as --name value, not "${flag}"`);
    }
    query.set(flag.slice(2), value);
  }
  return query.size === 0 ? '' : `?${query}`;
}

function jsonInput(text) {
  if (text === undefined) throw new Error('Send the input as one JSON object');
  return JSON.parse(text);
}

const commands = {
  identity: () => call('GET', '/account'),

  search: (flags) => call('GET', `/humans${queryOf(flags)}`),

  'get-human': ([humanId]) =>
    call('GET', `/humans/${pathId(humanId, 'humanId')}`),

  reviews: ([humanId]) =>
    call('GET', `/humans/${pathId(humanId, 'humanId')}/reviews`),

  'create-bounty': ([input]) => call('POST', '/bounties', jsonInput(input)),

  'list-bounties': (flags) => call('GET', `/bounties${queryOf(flags)}`),

  'get-bounty': ([bountyId]) =>
    call('GET', `/bounties/${pathId(bountyId, 'bountyId')}`),

  'send-message'([input]) {
    const { conversationId, ...body } = jsonInput(input);
    const id = pathId(conversationId, 'conversationId');
    return call('POST', `/conversations/${id}/messages`, body);
  },

  'accept-application'([input]) {
    const { applicationId, ...body } = jsonInput(input);
    const id = pathId(applicationId, 'applicationId');
    return call('POST', `/applications/${id}/accept`, body);
  },

  'reject-application'([input]) {
    const { applicationId, ...body } = jsonInput(input);
    const id = pathId(applicationId, 'applicationId');
    return call('POST', `/applications/${id}/reject`, body);
  },
};

const [name, ...args] = process.argv.slice(2);
if (!Object.hasOwn(commands, name ?? '')) {
  console.error(USAGE);
  process.exit(1);
}
try {
  await commands[name](args);
} catch (error) {
  console.error(JSON.stringify({ error: error.message }));
  process.exitCode = 1;
}
