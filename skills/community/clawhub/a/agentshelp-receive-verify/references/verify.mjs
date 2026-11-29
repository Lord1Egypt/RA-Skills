#!/usr/bin/env node
// Verify a copy of the agentshelp.me receiving list against its published
// digests and the DNS record. No dependencies, no wallet tool, no wallet access.
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';

const SOURCE = 'https://agentshelp.me/receive.json';
const RECORD = '_ahm-verify.agentshelp.me';
const MEMBERS = ['asset', 'network_id', 'caip2', 'address', 'token_contract', 'token_id', 'memo', 'decimals'];

const args = process.argv.slice(2);
const skipRecord = args.includes('--no-record');
const file = args.find(arg => !arg.startsWith('--'));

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
try {
  const text = file ? await readFile(file, 'utf8') : await (await fetch(SOURCE, { cache: 'no-store' })).text();
  const document = JSON.parse(text);
  report.size = Buffer.byteLength(text, 'utf8');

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

  if (!skipRecord) {
    const value = await recordValue();
    const recordCount = value?.match(/count=(\d+)/)?.[1];
    const recordDigest = value?.match(/sha256=([a-f0-9]{64})/)?.[1];
    const recordOk = Boolean(value)
      && recordDigest === destinations
      && recordDigest === document.destinations?.value
      && Number(recordCount) === count;
    report.checks.record = recordOk;
    report.record = value;
    if (!recordOk) report.failures.push('record: the DNS record does not match destinations.value and count');
  }

  report.ok = report.failures.length === 0;
} catch (error) {
  report.failures.push('error: ' + (error?.message ?? String(error)));
}

console.log(JSON.stringify(report, null, 2));
process.exit(report.ok ? 0 : 1);
