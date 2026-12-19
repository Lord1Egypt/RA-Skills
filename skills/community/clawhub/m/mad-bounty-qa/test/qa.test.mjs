// Tests for mad-bounty-qa. Run: node --test skill/mad-bounty-qa/test/qa.test.mjs
// Offline: no network, no wallet, no chain. The only external process used is the CLI itself and
// (for the public-commit demonstration) local `git show` against the enclosing repository.

import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdtempSync, existsSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  keccak256, sha256Hex, canonicalJson, hashSpecExact, toChecksumAddress, isValidAddress,
  encodePanelInit, decodePanelInit, parseUnits6, formatUnits6, minDeposit,
  validateCase, buildSpec, buildPreview, verifyBundle, verifySpecText,
  QaError, PANEL_V2, ZERO_ADDRESS, BOUNDS, MAX_UNIX, CASE_SCHEMA, SPEC_SCHEMA,
} from '../qa.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const skillDir = join(here, '..');
const repoRoot = join(skillDir, '..', '..');
const qaPath = join(skillDir, 'qa.mjs');
const samplePath = join(skillDir, 'examples', 'ci-repro-failed.json');
const sample = () => JSON.parse(readFileSync(samplePath, 'utf8'));
const clone = (v) => JSON.parse(JSON.stringify(v));
const NOW = 1797552000; // 2026-12-18T00:00:00Z

const PRIMARY = '0x1111111111111111111111111111111111111111';
const BACKUP = '0x2222222222222222222222222222222222222222';
const OTHER = '0x3333333333333333333333333333333333333333';

function validCase(over = {}) {
  const c = sample();
  return { ...c, ...over };
}

function expectInvalid(mutator, pathPart) {
  const c = clone(sample());
  mutator(c);
  const { errors } = validateCase(c);
  assert.ok(errors.length > 0, 'expected validation errors');
  if (pathPart) assert.ok(errors.some((e) => e.path.includes(pathPart)), `expected error at ${pathPart}, got ${JSON.stringify(errors)}`);
  return errors;
}

function cli(...args) {
  return spawnSync(process.execPath, [qaPath, ...args], { encoding: 'utf8' });
}

// ------------------------------------------------------------------------------------------ hashing

test('keccak256 matches Ethereum test vectors', () => {
  assert.equal(keccak256(''), '0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470');
  assert.equal(keccak256('abc'), '0x4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45');
  assert.equal(keccak256('The quick brown fox jumps over the lazy dog'), '0x4d741b6f1eb29cb2a9b9911c82f56fa8d73b04959d3d9d222895df6c0b28aa15');
  assert.equal(keccak256('{"a":1}'), '0x25e7c2a96531eb50246780c1f25742e489bf55210e26981dc02992bb585feb97');
  // multi-block input (> 136-byte rate) exercises the absorb loop
  assert.equal(keccak256('a'.repeat(200)), '0x96ea54061def936c4be90b518992fdc6f12f535068a256229aca54267b4d084d');
  assert.equal(sha256Hex('abc'), 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad');
});

test('canonicalJson sorts keys, drops undefined, rejects non-canonical values', () => {
  assert.equal(canonicalJson({ b: 1, a: [true, null, 'x'] }), '{"a":[true,null,"x"],"b":1}');
  assert.equal(canonicalJson({ a: 1, b: undefined }), '{"a":1}');
  assert.throws(() => canonicalJson({ a: NaN }), QaError);
  assert.throws(() => canonicalJson([undefined]), QaError);
  assert.throws(() => canonicalJson({ a: 1n }), QaError);
});

test('addresses: EIP-55 checksum and validation', () => {
  assert.equal(toChecksumAddress('0xab132ed224dea155959a9b057fae88d658f02493'), PANEL_V2);
  assert.equal(isValidAddress(PANEL_V2), true);
  assert.equal(isValidAddress(PANEL_V2.toLowerCase()), true);
  assert.equal(isValidAddress('0xAB132ED224DEA155959A9B057FAE88D658F02493'), true);
  const bad = PANEL_V2.slice(0, -1) + (PANEL_V2.endsWith('3') ? '4' : '3');
  assert.equal(isValidAddress(bad), false, 'mixed-case with wrong checksum is rejected');
  assert.equal(isValidAddress('0x1234'), false);
});

test('PanelVerifierV2 verifierInit encoding matches the ABI layout (viem parity vector)', () => {
  const init = encodePanelInit({ signers: [PRIMARY], m: 1, backups: [BACKUP], stepTimeout: 43200 });
  // value produced by viem encodeAbiParameters([address[],uint8,address[],uint32], [[PRIMARY],1,[BACKUP],43200])
  assert.equal(init, '0x'
    + '0000000000000000000000000000000000000000000000000000000000000080'
    + '0000000000000000000000000000000000000000000000000000000000000001'
    + '00000000000000000000000000000000000000000000000000000000000000c0'
    + '000000000000000000000000000000000000000000000000000000000000a8c0'
    + '0000000000000000000000000000000000000000000000000000000000000001'
    + '0000000000000000000000001111111111111111111111111111111111111111'
    + '0000000000000000000000000000000000000000000000000000000000000001'
    + '0000000000000000000000002222222222222222222222222222222222222222');
  assert.deepEqual(decodePanelInit(init), { signers: [PRIMARY], m: 1, backups: [BACKUP], stepTimeout: 43200 });
  assert.throws(() => decodePanelInit('0x'), QaError);
  assert.throws(() => decodePanelInit(init + '00'.repeat(32)), QaError);
  assert.throws(() => decodePanelInit(init.replace('0000000000000000000000000000000000000000000000000000000000000080', '00000000000000000000000000000000000000000000000000000000000000a0')), QaError);
});

test('amounts: 6-decimal USDC parsing and ceil-10% deposit floor', () => {
  assert.equal(parseUnits6('25'), 25_000_000n);
  assert.equal(parseUnits6('1.000001'), 1_000_001n);
  assert.equal(parseUnits6('0.1'), 100_000n);
  assert.equal(parseUnits6('1.0000001'), null);
  assert.equal(parseUnits6('-1'), null);
  assert.equal(parseUnits6('1e3'), null);
  assert.equal(parseUnits6(25), 25_000_000n);
  assert.equal(formatUnits6(2_500_000n), '2.5');
  assert.equal(formatUnits6(1_000_000n), '1');
  assert.equal(minDeposit(1_010_000n), 101_000n); // ceil(10% of 1.01)
  assert.equal(minDeposit(1_000_000n), 100_000n);
});

// ---------------------------------------------------------------------------------------- spec build

test('sample case builds a hash-bound spec', () => {
  const b = buildSpec(sample());
  assert.equal(b.spec.schema, SPEC_SCHEMA);
  assert.equal(b.specText, canonicalJson(b.spec));
  assert.equal(b.specHash, keccak256(b.specText));
  assert.equal(b.specHash, hashSpecExact(b.specText));
  assert.match(b.specHash, /^0x[0-9a-f]{64}$/);
  assert.equal(b.specSha256, sha256Hex(b.specText));
  assert.equal(b.specBytes, Buffer.byteLength(b.specText, 'utf8'));
  assert.ok(b.specBytes <= BOUNDS.MAX_SPEC_BYTES);
  assert.equal(b.criteriaCount, 5);
  assert.equal(b.stepsCount, 1);
  assert.equal(b.spec.repo.commit, '473b73a55cf42f4bd5b064de0c1b2583ed882409');
  assert.deepEqual(b.spec.reviewer.backupPermissions, { may: ['accept', 'reject'], mayNot: ['revise', 'reverse'] });
  assert.equal(b.spec.reviewer.backupActiveAfterSeconds, 43200);
  assert.equal(b.spec.reviewer.verifier, PANEL_V2);
  assert.ok(b.specText.includes('"criteria"'));
  assert.ok(!b.specText.includes('\n'));
});

test('spec is deterministic across key order and JSON whitespace', () => {
  const a = sample();
  const shuffled = Object.fromEntries(Object.entries(a).reverse());
  const b = buildSpec(a);
  const c = buildSpec(shuffled);
  assert.equal(b.specText, c.specText);
  assert.equal(b.specHash, c.specHash);
});

test('spec rejects oversize text (> 16 KB on-chain cap)', () => {
  const c = sample();
  c.criteria = Array.from({ length: 50 }, (_, i) => ({
    id: `C${i + 1}`, check: 'stdout-contains', command: 'echo hi', expect: 'x'.repeat(1500),
  }));
  assert.throws(() => buildSpec(c), (e) => e instanceof QaError && e.code === 'SPEC_TOO_LARGE');
});

test('spec rejects secret-like fields and PEM keys anywhere in the case', () => {
  const c = sample();
  c.reviewer.privateKey = 'nope';
  assert.ok(validateCase(c).errors.some((e) => e.path.includes('privateKey')));
  const d = sample();
  d.steps[0].run = 'echo "-----BEGIN RSA PRIVATE KEY-----"';
  assert.ok(validateCase(d).errors.some((e) => e.path.includes('steps[0].run')));
});

test('spec binds only normalised fields (extra case fields never leak into the hash)', () => {
  const a = sample();
  const b = sample();
  b.extra = { note: 'ignored' };
  b.bounty.extra = 1;
  assert.equal(buildSpec(a).specText, buildSpec(b).specText);
});

// ------------------------------------------------------------------------------------- invalid cases

test('invalid cases are rejected with a path', () => {
  expectInvalid((c) => { c.schema = 'other'; }, 'schema');
  expectInvalid((c) => { c.title = 'ab'; }, 'title');
  expectInvalid((c) => { c.title = 'a\nb'; }, 'title');
  expectInvalid((c) => { c.repo.url = 'http://github.com/x'; }, 'repo.url');
  expectInvalid((c) => { c.repo.commit = '473b73a'; }, 'repo.commit');
  expectInvalid((c) => { c.repo.commit = c.repo.commit.toUpperCase(); }, 'repo.commit');
  expectInvalid((c) => { c.steps = []; }, 'steps');
  expectInvalid((c) => { c.steps.push({ id: 'S1', run: 'echo dup' }); }, 'steps');
  expectInvalid((c) => { c.steps[0].run = '   '; }, 'steps');
  expectInvalid((c) => { c.criteria = []; }, 'criteria');
  expectInvalid((c) => { c.criteria[1].id = 'C1'; }, 'criteria');
  expectInvalid((c) => { c.criteria[0].check = 'regex-match'; }, 'criteria');
  expectInvalid((c) => { c.criteria[0].after = 'S9'; }, 'criteria');
  expectInvalid((c) => { c.criteria[0].expect = 1; }, 'criteria');
  expectInvalid((c) => { c.criteria[2].path = '/etc/passwd'; }, 'criteria');
  expectInvalid((c) => { c.criteria[2].path = 'repo/../../secret'; }, 'criteria');
  expectInvalid((c) => { c.criteria[2].expect = 'abc'; }, 'criteria');
  expectInvalid((c) => { c.criteria[4].expect = 256; }, 'criteria');
  expectInvalid((c) => { c.evidence.required = ['sanitized-log']; }, 'evidence');
  expectInvalid((c) => { c.evidence.maxLogBytes = 0; }, 'evidence');
  expectInvalid((c) => { c.reviewer.primary = '0x1234'; }, 'reviewer.primary');
  expectInvalid((c) => { c.reviewer.primary = ZERO_ADDRESS; }, 'reviewer.primary');
  expectInvalid((c) => { c.reviewer.backup = c.reviewer.primary; }, 'reviewer.backup');
  expectInvalid((c) => { c.reviewer.backupActiveAfterSeconds = 3599; }, 'reviewer.backupActiveAfterSeconds');
  expectInvalid((c) => { c.bounty.asset = 'MAD'; }, 'bounty.asset');
  expectInvalid((c) => { c.bounty.reward = '0.5'; }, 'bounty.reward');
  expectInvalid((c) => { c.bounty.reward = '1000.01'; }, 'bounty.reward');
  expectInvalid((c) => { c.bounty.reward = 'abc'; }, 'bounty.reward');
  expectInvalid((c) => { c.bounty.deposit = '2.4'; }, 'bounty.deposit');
  expectInvalid((c) => { c.bounty.deposit = '26'; }, 'bounty.deposit');
  expectInvalid((c) => { c.bounty.workWindowSeconds = 3599; }, 'bounty.workWindowSeconds');
  expectInvalid((c) => { c.bounty.workWindowSeconds = 2592001; }, 'bounty.workWindowSeconds');
  expectInvalid((c) => { c.bounty.reviewWindowSeconds = 43199; }, 'bounty.reviewWindowSeconds');
  expectInvalid((c) => { c.bounty.reviewWindowSeconds = 2592001; }, 'bounty.reviewWindowSeconds');
  expectInvalid((c) => { c.bounty.openUntilDays = 0; }, 'bounty.openUntilDays');
  expectInvalid((c) => { c.bounty.openUntilDays = 181; }, 'bounty.openUntilDays');
  expectInvalid((c) => { c.bounty.openUntil = NOW + 1000; }, 'bounty.openUntil');
  expectInvalid((c) => { c.poster = c.reviewer.primary; }, 'poster');
  // backup step + 12h inclusion margin must fit the review window
  expectInvalid((c) => { c.bounty.reviewWindowSeconds = 86399; c.reviewer.backupActiveAfterSeconds = 43200; }, 'reviewer.backupActiveAfterSeconds');
});

test('validation accepts the exact boundaries', () => {
  const min = clone(sample());
  min.bounty.reward = '1';
  min.bounty.deposit = '0.1';
  min.bounty.workWindowSeconds = 3600;
  min.bounty.reviewWindowSeconds = 46800; // 1h step + 12h margin exactly
  min.reviewer.backupActiveAfterSeconds = 3600;
  min.bounty.openUntilDays = 180;
  assert.deepEqual(validateCase(min).errors, []);
  const max = clone(sample());
  max.bounty.reward = '1000';
  max.bounty.deposit = '1000';
  max.bounty.workWindowSeconds = 2592000;
  max.bounty.reviewWindowSeconds = 2592000;
  max.bounty.openUntilDays = 1;
  assert.deepEqual(validateCase(max).errors, []);
  // default deposit = ceil(10%)
  const d = clone(sample());
  delete d.bounty.deposit;
  d.bounty.reward = '1.01';
  assert.equal(validateCase(d).value.bounty.deposit, '0.101');
});

// ----------------------------------------------------------------------------------------- preview

test('preview: unsigned, verified, no executable transaction output', () => {
  const p = buildPreview(sample(), { now: NOW });
  assert.equal(p.ok, true);
  assert.equal(p.schema, 'madbounty.qa.preview.v1');
  assert.equal(p.unsigned, true);
  assert.equal(p.signable, false);
  assert.equal(p.broadcast, false);
  assert.ok(p.checks.every((c) => c.ok));
  assert.equal(p.checks.length, 14);
  assert.ok(p.warnings.some((w) => /placeholder/.test(w)));
  assert.equal(p.params.verifier, PANEL_V2);
  assert.equal(p.params.asset, 'USDC');
  assert.equal(p.params.reward, '25000000');
  assert.equal(p.params.deposit, '2500000');
  assert.equal(p.params.openUntil, String(NOW + 7 * 86400));
  assert.equal(p.params.specHash, buildSpec(sample()).specHash);
  assert.equal(p.params.encKey, '0x');
  assert.equal(p.params.funder, ZERO_ADDRESS);
  assert.equal(p.params.referrer, ZERO_ADDRESS);
  assert.equal(p.params.claimAuthorizer, ZERO_ADDRESS);
  assert.deepEqual(decodePanelInit(p.params.verifierInit), { signers: [PRIMARY], m: 1, backups: [BACKUP], stepTimeout: 43200 });
  // params are exactly the madb_v2_post postSchema fields this skill uses — nothing extra
  assert.deepEqual(Object.keys(p.params), [
    'verifier', 'claimAuthorizer', 'reward', 'deposit', 'asset', 'workWindowSeconds', 'reviewWindowSeconds',
    'openUntil', 'specHash', 'encKey', 'verifierInit', 'funder', 'referrer',
  ]);
  assert.deepEqual(p.reviewer.backupPermissions.may, ['accept', 'reject']);
  assert.deepEqual(p.reviewer.backupPermissions.mayNot, ['revise', 'reverse']);
  assert.match(p.fingerprint.hash, /^0x[0-9a-f]{64}$/);
  assert.ok(p.humanSummary.length >= 5);
  assert.ok(p.humanSummary.some((l) => /UNSIGNED PREVIEW ONLY/.test(l)));
  // No field anywhere that a signer could hand to a wallet.
  const forbidden = new Set(['data', 'calldata', 'to', 'value', 'tx', 'txs', 'transactions', 'raw', 'rawTransaction', 'signature', 'signedTransaction', 'gas', 'nonce', 'chainId']);
  const walk = (v, path) => {
    if (Array.isArray(v)) return v.forEach((x, i) => walk(x, `${path}[${i}]`));
    if (v && typeof v === 'object') {
      for (const [k, x] of Object.entries(v)) {
        assert.ok(!forbidden.has(k), `forbidden executable-tx field ${path}.${k}`);
        walk(x, `${path}.${k}`);
      }
    }
  };
  walk(p, '$');
});

test('preview is deterministic for a fixed --now and changes openUntil with now', () => {
  const a = buildPreview(sample(), { now: NOW });
  const b = buildPreview(sample(), { now: NOW });
  assert.deepEqual(a, b);
  const later = buildPreview(sample(), { now: NOW + 3600 });
  assert.equal(later.params.openUntil, String(NOW + 3600 + 7 * 86400));
  assert.equal(later.fingerprint.hash === a.fingerprint.hash, false);
  assert.throws(() => buildPreview(sample(), { now: -1 }), (e) => e.code === 'BAD_ARG');
  assert.throws(() => buildPreview(sample(), { now: 1.5 }), (e) => e.code === 'BAD_ARG');
  assert.throws(() => buildPreview(sample(), { now: MAX_UNIX + 1 }), (e) => e.code === 'BAD_ARG');
  assert.equal(buildPreview(sample(), { now: MAX_UNIX }).ok, true);
});

test('preview fails closed when the backup is not a distinct reviewer or poster collides', () => {
  const p = buildPreview(sample(), { now: NOW, poster: PRIMARY });
  assert.equal(p.ok, false);
  const failed = p.checks.filter((c) => !c.ok).map((c) => c.id);
  assert.deepEqual(failed, ['QA-05-reviewer-distinct']);
  // valid poster (different address) keeps the preview green
  const ok = buildPreview(sample(), { now: NOW, poster: OTHER });
  assert.equal(ok.ok, true);
  // real (non-placeholder) reviewers drop the placeholder warning
  const real = clone(sample());
  real.reviewer.primary = '0x4444444444444444444444444444444444444444';
  real.reviewer.backup = '0x5555555555555555555555555555555555555555';
  const rp = buildPreview(real, { now: NOW });
  assert.equal(rp.ok, true);
  assert.ok(!rp.warnings.some((w) => /placeholder/.test(w)));
});

test('preview refuses an invalid case outright', () => {
  const c = sample();
  c.bounty.reward = '0';
  assert.throws(() => buildPreview(c, { now: NOW }), (e) => e instanceof QaError && e.code === 'CASE_INVALID' && e.details.length > 0);
});

// ------------------------------------------------------------------------------------------ verify

test('verifyBundle accepts the built bundle and rejects tampering', () => {
  const b = buildSpec(sample());
  const ok = verifyBundle(b);
  assert.equal(ok.ok, true);
  assert.equal(ok.specHash, b.specHash);
  const tampered = clone(b);
  tampered.specText = tampered.specText.replace('"reward":"25"', '"reward":"26"');
  const bad = verifyBundle(tampered);
  assert.equal(bad.ok, false);
  assert.equal(bad.checks.find((c) => c.id === 'V-01-keccak-bound').ok, false);
});

test('verifySpecText binds exact bytes (whitespace change breaks the hash)', () => {
  const b = buildSpec(sample());
  assert.equal(verifySpecText(b.specText, b.specHash).ok, true);
  assert.equal(verifySpecText(b.specText, '0x' + '00'.repeat(32)).ok, false);
  assert.equal(verifySpecText(b.specText + '\n', b.specHash).ok, false);
  assert.equal(verifySpecText(b.specText + '\n', b.specHash).canonical, false);
});

// ---------------------------------------------------------------------------------------------- CLI

test('CLI: spec and preview on the shipped sample', () => {
  const spec = cli('spec', '--case', samplePath);
  assert.equal(spec.status, 0, spec.stderr);
  const bundle = JSON.parse(spec.stdout);
  assert.equal(bundle.specHash, buildSpec(sample()).specHash);

  const prev = cli('preview', '--case', samplePath, '--now', String(NOW));
  assert.equal(prev.status, 0, prev.stderr);
  const p = JSON.parse(prev.stdout);
  assert.equal(p.ok, true);
  assert.equal(p.asOf.unix, NOW);
});

test('CLI: --out writes the same JSON it prints; verify round-trips it', () => {
  const dir = mkdtempSync(join(tmpdir(), 'madbounty-qa-'));
  const bundlePath = join(dir, 'bundle.json');
  const out = cli('spec', '--case', samplePath, '--out', bundlePath);
  assert.equal(out.status, 0, out.stderr);
  assert.equal(readFileSync(bundlePath, 'utf8'), out.stdout);
  const v = cli('verify', '--bundle', bundlePath);
  assert.equal(v.status, 0, v.stderr);
  assert.equal(JSON.parse(v.stdout).ok, true);

  const textPath = join(dir, 'spec.txt');
  writeFileSync(textPath, JSON.parse(out.stdout).specText);
  const vt = cli('verify', '--spec-text', textPath, '--hash', JSON.parse(out.stdout).specHash);
  assert.equal(vt.status, 0, vt.stderr);
  assert.equal(JSON.parse(vt.stdout).ok, true);
  const wrong = cli('verify', '--spec-text', textPath, '--hash', '0x' + '11'.repeat(32));
  assert.equal(wrong.status, 1);
  assert.equal(JSON.parse(wrong.stdout).ok, false);
});

test('CLI: invalid input exits 1 with a structured error, bad usage exits 2', () => {
  const dir = mkdtempSync(join(tmpdir(), 'madbounty-qa-'));
  const badPath = join(dir, 'bad.json');
  const bad = sample();
  bad.reviewer.backup = bad.reviewer.primary;
  bad.bounty.reward = '0';
  writeFileSync(badPath, JSON.stringify(bad));
  const r = cli('spec', '--case', badPath);
  assert.equal(r.status, 1);
  const err = JSON.parse(r.stderr);
  assert.equal(err.ok, false);
  assert.equal(err.error.code, 'CASE_INVALID');
  assert.ok(err.error.details.length >= 2);
  assert.equal(r.stdout, '');

  const missing = cli('spec');
  assert.equal(missing.status, 1);
  assert.equal(JSON.parse(missing.stderr).error.code, 'BAD_ARG');

  const unknown = cli('frobnicate');
  assert.equal(unknown.status, 1);
  assert.equal(JSON.parse(unknown.stderr).error.code, 'UNKNOWN_COMMAND');

  const notJson = join(dir, 'notjson.json');
  writeFileSync(notJson, '{oops');
  assert.equal(cli('spec', '--case', notJson).status, 1);

  const help = cli('--help');
  assert.equal(help.status, 0);
  assert.match(help.stdout, /UNSIGNED PREVIEW ONLY/);

  // preview with a failing check still prints the preview and exits 1
  const failing = cli('preview', '--case', samplePath, '--now', String(NOW), '--poster', PRIMARY);
  assert.equal(failing.status, 1);
  assert.equal(JSON.parse(failing.stdout).ok, false);
});

test('CLI is offline by construction: no network, wallet or tx-building code in qa.mjs', () => {
  const src = readFileSync(qaPath, 'utf8');
  for (const banned of ['node:http', 'node:https', 'node:net', 'node:tls', 'node:dns', 'XMLHttpRequest', 'WebSocket', 'fetch(', 'sendTransaction', 'signTransaction', 'writeContract', 'eth_sendRawTransaction', 'privateKeyToAccount', 'mnemonicToAccount']) {
    assert.ok(!src.includes(banned), `qa.mjs must not contain ${banned}`);
  }
  // Only Node built-ins are imported.
  const imports = [...src.matchAll(/from '([^']+)'/g)].map((m) => m[1]);
  assert.ok(imports.length > 0);
  for (const i of imports) assert.ok(i.startsWith('node:'), `unexpected import ${i}`);
});

// ------------------------------------------------------------------------ actual public commit demo

test('sample criteria hold at the real public commit (git object check, skipped if unavailable)', (t) => {
  if (!existsSync(join(repoRoot, '.git'))) return t.skip('not inside the git repository');
  const commit = sample().repo.commit;
  const probe = spawnSync('git', ['-C', repoRoot, 'cat-file', '-t', commit], { encoding: 'utf8' });
  if (probe.status !== 0 || probe.stdout.trim() !== 'commit') return t.skip('commit not present in this clone');

  const show = (path) => spawnSync('git', ['-C', repoRoot, 'show', `${commit}:${path}`], { maxBuffer: 16 * 1024 * 1024 });
  const c = sample();
  const byId = Object.fromEntries(c.criteria.map((x) => [x.id, x]));

  const subject = spawnSync('git', ['-C', repoRoot, 'log', '-1', '--format=%s', commit], { encoding: 'utf8' }).stdout.replace(/\n$/, '');
  assert.equal(subject, byId.C2.expect);

  for (const id of ['C3', 'C4']) {
    const path = byId[id].path.replace(/^repo\//, '');
    const out = show(path);
    assert.equal(out.status, 0, `git show ${commit}:${path}`);
    assert.equal(sha256Hex(out.stdout), byId[id].expect, `${path} sha256 at ${commit}`);
  }
  const tree = spawnSync('git', ['-C', repoRoot, 'rev-parse', `${commit}^{commit}`], { encoding: 'utf8' }).stdout.trim();
  assert.equal(tree, byId.C1.expect);
});
