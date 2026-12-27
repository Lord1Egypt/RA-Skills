import { readFileSync, createReadStream } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const sha = /^[a-f0-9]{40}$/;
const digest = /^[a-f0-9]{64}$/;
export function validate(r) {
  const fail = () => { throw new Error('Invalid custom-build report'); };
  const keys = (v, names) => {
    if (!v || Array.isArray(v) || typeof v !== 'object' ||
        Object.keys(v).length !== names.length || names.some(k => !(k in v))) fail();
  };
  const text = v => typeof v === 'string' && v.trim().length > 0 && v.length <= 4000;
  keys(r, ['schema','runId','baseSha','candidateSha','candidateTree','patches','result','cleanup','tests','artifacts','summary']);
  if (!['openclaw.custom-build-report/v1', 'openclaw.custom-build-report/v2'].includes(r.schema) ||
      !/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(r.runId) ||
      ![r.baseSha,r.candidateSha,r.candidateTree].every(x => typeof x === 'string' && sha.test(x)) ||
      !Array.isArray(r.patches) || r.patches.length > 100 || !r.patches.every(x => typeof x === 'string' && sha.test(x)) ||
      !['passed','failed','blocked','not-evaluated'].includes(r.result) ||
      !['complete','retained','failed','not-required'].includes(r.cleanup) || !text(r.summary) ||
      !Array.isArray(r.tests) || r.tests.length > 100 || !Array.isArray(r.artifacts) || r.artifacts.length > 100) fail();
  for (const t of r.tests) {
    keys(t, r.schema.endsWith('/v2') ? ['surface','result','proof','component'] : ['surface','result','proof']);
    if (!text(t.surface) || !['passed','failed','blocked'].includes(t.result) ||
        !['source','automated','runtime','human'].includes(t.proof)) fail();
    if (r.schema.endsWith('/v2') && (['runtime','human'].includes(t.proof) ? !text(t.component) : t.component !== null)) fail();
  }
  for (const a of r.artifacts) {
    if (r.schema === 'openclaw.custom-build-report/v1') {
      keys(a, ['component','sha256','platform']);
      if (!text(a.component) || !text(a.platform) || typeof a.sha256 !== 'string' || !digest.test(a.sha256)) fail();
    } else {
      keys(a, ['component','sha256','platform','version','testedSha256','testedPlatform','testedVersion']);
      if (!text(a.component) || !text(a.platform) || !text(a.version) ||
          typeof a.sha256 !== 'string' || !digest.test(a.sha256) ||
          a.testedSha256 !== a.sha256 || a.testedPlatform !== a.platform || a.testedVersion !== a.version) fail();
    }
  }
  if (r.schema.endsWith('/v2') && (new Set(r.artifacts.map(a => a.component)).size !== r.artifacts.length ||
      r.tests.some(t => t.component !== null && !r.artifacts.some(a => a.component === t.component)))) fail();
  if (r.schema.endsWith('/v2') && r.result === 'passed') {
    const tested = new Set(r.tests.map(t => t.component));
    if (!r.artifacts.length || r.artifacts.some(a => !tested.has(a.component))) fail();
  }
  if (r.result === 'passed' && (!r.tests.length || r.tests.some(t => t.result !== 'passed'))) fail();
  if (r.tests.some(t => t.result === 'failed') && r.result !== 'failed') fail();
  if (r.result === 'not-evaluated' && r.tests.length) fail();
  return r;
}
const escapeHtml = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
export function render(value) {
  const r = validate(value);
  const json = JSON.stringify(r).replaceAll('<','\\u003c').replaceAll('>','\\u003e').replaceAll('&','\\u0026');
  const body = `## Custom build validation\n\nBase: \`${r.baseSha}\`\nCandidate: \`${r.candidateSha}\`\nTree: \`${r.candidateTree}\`\nResult: **${r.result}**\nCleanup: ${r.cleanup}\n\n${escapeHtml(r.summary)}\n\n` +
    r.tests.map(t => `- ${escapeHtml(t.surface)}: ${t.result} (${t.proof})`).join('\n') +
    `\n\n<!-- openclaw-custom-build-report:${r.schema.endsWith('/v2') ? 'v2' : 'v1'}\n${json}\n-->\n`;
  if (Buffer.byteLength(body, 'utf8') >= 60000) throw new Error('Comment exceeds UTF-8 byte limit');
  return body;
}
if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try {
    if (process.argv.length === 4 && process.argv[2] === '--digest') {
      const hash = createHash('sha256');
      for await (const chunk of createReadStream(process.argv[3])) hash.update(chunk);
      process.stdout.write(hash.digest('hex') + '\n');
    } else {
      if (process.argv.length !== 3) throw new Error('Usage: node report.mjs sanitized-export.json | --digest artifact');
      const raw = readFileSync(process.argv[2], 'utf8');
      if (Buffer.byteLength(raw) > 1000000) throw new Error('Report input too large');
      process.stdout.write(render(JSON.parse(raw)));
    }
  } catch (e) { console.error(e.message); process.exitCode = 1; }
}
