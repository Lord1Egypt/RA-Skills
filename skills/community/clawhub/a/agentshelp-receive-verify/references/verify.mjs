#!/usr/bin/env node
// Verify a copy of the agentshelp.me receiving list against its published
// digests, its rule id and the DNS record. No dependencies, no wallet tool, no wallet access.
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';

const SOURCE = 'https://agentshelp.me/receive.json';
const RECORD = '_ahm-verify.agentshelp.me';
const MEMBERS = ['asset', 'network_id', 'caip2', 'address', 'token_contract', 'token_id', 'memo', 'decimals'];
const HEX64 = /^[0-9a-f]{64}$/;

let file;
let expectDestinations;
let expectRuleId;
const args = process.argv.slice(2);
for (let index = 0; index < args.length; index += 1) {
  const arg = args[index];
  if (arg === '--expect-destinations' || arg === '--expect-rule-id') {
    const value = args[index + 1];
    if (!value || !HEX64.test(value)) {
      console.error('pin: expected value must be 64 lowercase hex characters');
      process.exit(1);
    }
    index += 1;
    if (arg === '--expect-destinations') expectDestinations = value;
    else expectRuleId = value;
    continue;
  }
  if (arg.startsWith('--')) {
    console.error('unknown option: ' + arg);
    process.exit(1);
  }
  if (file === undefined) file = arg;
}

function canonical(value) {
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  if (value !== null && typeof value === 'object') {
    return '{' + Object.keys(value).sort()
      .map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
  }
  return JSON.stringify(value);
}

const sha256 = text => createHash('sha256').update(text, 'utf8').digest('hex');

async function recordValue() {
  const url = 'https://cloudflare-dns.com/dns-query?name=' + RECORD + '&type=TXT';
  const response = await fetch(url, { headers: { accept: 'application/dns-json' } });
  if (!response.ok) throw new Error('DNS query failed with status ' + response.status);
  const data = await response.json();
  const answers = (data.Answer ?? []).map(answer => String(answer.data).replace(/"/g, ''));
  return answers.find(answer => answer.startsWith('v=ahm2;')) ?? null;
}

const report = { ok: false, source: file ?? SOURCE, checks: {}, failures: [] };
let pin = { destinations: null, rule_id: null, record: null, observed_at: null };
try {
  const text = file ? await readFile(file, 'utf8') : await (await fetch(SOURCE, { cache: 'no-store' })).text();
  const document = JSON.parse(text);
  report.size = Buffer.byteLength(text, 'utf8');
  const observedAt = new Date().toISOString().replace(/\.\d+Z$/, 'Z');

  const promised = Object.keys(document).filter(name => name !== 'checksum').sort();
  const committed = Array.isArray(document.fields) ? document.fields : [];
  const commitmentOk = JSON.stringify(promised) === JSON.stringify(committed);
  report.checks.commitment = commitmentOk;
  if (!commitmentOk) report.failures.push('commitment: fields does not list every top-level member except checksum');

  const payload = structuredClone(document);
  delete payload.checksum;
  const checksumOk = sha256(canonical(payload)) === document.checksum?.value;
  report.checks.checksum = checksumOk;
  if (!checksumOk) report.failures.push('checksum: the document does not match checksum.value');

  const entries = (document.receiving_options ?? []).map(entry => {
    const projected = {};
    for (const name of MEMBERS) projected[name] = Object.hasOwn(entry, name) ? entry[name] : null;
    return canonical(projected);
  }).sort();
  const destinations = sha256('[' + entries.join(',') + ']');
  const count = (document.receiving_options ?? []).length;
  const destinationsOk = destinations === document.destinations?.value
    && count === document.destinations?.count
    && count === document.count;
  report.checks.destinations = destinationsOk;
  report.destinations = destinations;
  report.count = count;
  if (!destinationsOk) report.failures.push('destinations: the receiving options do not match destinations.value or count');

  const procedure = document.destinations?.procedure;
  const canonicalization = document.checksum?.canonicalization;
  const publishedRuleId = document.destinations?.rule_id;
  const ruleIdOk = typeof procedure === 'string'
    && typeof canonicalization === 'string'
    && typeof publishedRuleId === 'string'
    && sha256(procedure + '\n' + canonicalization) === publishedRuleId;
  report.checks.rule_id = ruleIdOk;
  if (!ruleIdOk) report.failures.push('rule_id: the published id does not describe the published rule text');

  pin = {
    destinations: typeof document.destinations?.value === 'string' ? document.destinations.value : null,
    rule_id: typeof publishedRuleId === 'string' ? publishedRuleId : null,
    record: null,
    observed_at: observedAt
  };

  if (expectDestinations !== undefined || expectRuleId !== undefined) {
    let pinOk = true;
    if (expectDestinations !== undefined && expectDestinations !== pin.destinations) {
      pinOk = false;
      report.failures.push('pin: --expect-destinations ' + expectDestinations + ' does not match ' + pin.destinations);
    }
    if (expectRuleId !== undefined && expectRuleId !== pin.rule_id) {
      pinOk = false;
      report.failures.push('pin: --expect-rule-id ' + expectRuleId + ' does not match ' + pin.rule_id);
    }
    report.checks.pin = pinOk;
  }

  const value = await recordValue();
  const recordCount = value?.match(/count=(\d+)/)?.[1];
  const recordDigest = value?.match(/sha256=([a-f0-9]{64})/)?.[1];
  const recordOk = Boolean(value)
    && recordDigest === destinations
    && recordDigest === document.destinations?.value
    && Number(recordCount) === count;
  report.checks.record = recordOk;
  report.record = value;
  pin.record = value;
  if (!recordOk) report.failures.push('record: the DNS record does not match destinations.value and count');

  report.ok = report.failures.length === 0;
} catch (error) {
  report.failures.push('error: ' + (error?.message ?? String(error)));
}

report.pin = pin;
console.log(JSON.stringify(report, null, 2));
process.exit(report.ok ? 0 : 1);
