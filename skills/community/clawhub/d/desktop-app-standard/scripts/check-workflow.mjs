#!/usr/bin/env node
import {readFileSync, statSync} from 'node:fs';
import {basename} from 'node:path';
import {versionFromTag} from './release-version.mjs';
import {load} from './vendor/js-yaml.mjs';

const installs = new Map([
  ['package-lock.json', 'npm ci'],
  ['npm-shrinkwrap.json', 'npm ci'],
  ['pnpm-lock.yaml', 'pnpm install --frozen-lockfile'],
  ['yarn.lock', 'yarn install --frozen-lockfile'],
  ['bun.lock', 'bun install --frozen-lockfile'],
  ['bun.lockb', 'bun install --frozen-lockfile'],
]);
const usage = 'Usage: node check-workflow.mjs <workflow.yml> <lockfile> [--tauri|--release-tauri|--release-electron]';
const [file, lock, option] = process.argv.slice(2);
function invalid(reason) {
  console.error(reason);
  process.exit(2);
}
if (!lock || process.argv.length > 5 || ![undefined, '--tauri', '--release-tauri', '--release-electron'].includes(option)) invalid(usage);
let install = installs.get(basename(lock));
if (!install) invalid('Unsupported lockfile: ' + lock);
let workflow;
try {
  if (!statSync(lock).isFile()) invalid('Expected a regular lockfile');
  if (basename(lock) === 'yarn.lock' && /^__metadata:/m.test(readFileSync(lock, 'utf8')))
    install = 'yarn install --immutable';
  workflow = load(readFileSync(file, 'utf8'));
} catch {
  invalid('Cannot read lockfile or parse workflow: ' + lock + ', ' + file);
}
if (!workflow?.jobs || typeof workflow.jobs !== 'object' || Array.isArray(workflow.jobs)) invalid('Expected workflow jobs');
function fail(job, rule) {
  console.error(file + ' [' + job + '] ' + rule);
  process.exitCode = 1;
}
const secrets = ['TAURI_SIGNING_PRIVATE_KEY', 'TAURI_SIGNING_PRIVATE_KEY_PASSWORD'];
function checkSecrets(job, env, required = false) {
  for (const key of secrets) {
    if (!required && !Object.hasOwn(env ?? {}, key)) continue;
    const ref = /^\$\{\{\s*secrets\.(\w+)\s*\}\}$/.exec(env?.[key]);
    if (ref?.[1] !== key) fail(job, 'source ' + key + ' from secrets.' + key);
  }
}
checkSecrets('workflow', workflow.env);
const events = typeof workflow.on === 'string' ? [workflow.on] : Array.isArray(workflow.on) ? workflow.on : Object.keys(workflow.on ?? {});
const pr = events.some(name => name === 'pull_request' || name === 'pull_request_target');
function checkPr(id, job) {
  const permissions = job.permissions ?? workflow.permissions;
  if (!permissions || permissions === 'write-all' || Object.values(permissions).includes('write'))
    fail(id, 'PR requires explicit read-only permissions');
  if (job.secrets || /\bsecrets(?:\.|\[)/i.test(JSON.stringify([workflow.env, job])))
    fail(id, 'do not pass secrets into PR checks');
}
let setup = false, tauri = false;
for (const [id, job] of Object.entries(workflow.jobs)) {
  if (pr && job) checkPr(id, job);
  if (job?.uses) {
    checkSecrets(id, job.secrets);
    continue;
  }
  if (!Array.isArray(job?.steps) || job.steps.some(s => !s || typeof s !== 'object')) invalid('Expected steps in ' + id);
  checkSecrets(id, job.env);
  for (const [i, step] of job.steps.entries()) {
    const label = id + ' step ' + (i + 1);
    checkSecrets(label, step.env);
    if (typeof step.run === 'string' && /\baudit\.mjs\b[^\n]*\|\|\s*(true|:|exit\s+0)\b/.test(step.run))
      fail(label, 'preserve audit exit status');
    if (/^actions\/setup-node@/i.test(step.uses)) {
      setup = true;
      if (step.if !== undefined || step['continue-on-error']) fail(label, 'require setup-node');
      if (!/^[1-9]\d*$/.test(String(step.with?.['node-version']))) fail(label, 'pin Node major');
      if (step.with?.cache !== install.split(' ')[0]) fail(label, 'align cache with ' + basename(lock));
      if (!job.steps.slice(i + 1).some(s => typeof s.run === 'string' && s.run.trim() === install && s.if === undefined && !s['continue-on-error']))
        fail(label, 'restore using ' + install + ' after setup-node');
    }
    if (/^tauri-apps\/tauri-action@/i.test(step.uses)) {
      tauri = true;
      const effective = {...workflow.env, ...job.env, ...step.env};
      if (option || secrets.some(key => Object.hasOwn(effective, key))) checkSecrets(label, effective, true);
    }
  }
}
if (!setup) fail('workflow', 'add setup-node');
if (option?.endsWith('tauri') && !tauri) fail('workflow', 'missing tauri-action');
if (option?.startsWith('--release-')) checkRelease(option === '--release-tauri');

// Follow filter order, including re-inclusion. Do not guess the intersection of arbitrary globs.
function versionFilters(tags, stack) {
  if (!Array.isArray(tags)) return false;
  const active = new Set();
  const metachar = /[*?+\[\\]/;
  const prefixOf = pattern => /^([^*?+\[\\]*)\*{1,2}$/.exec(pattern)?.[1];
  let review = false;
  for (const tag of tags) {
    if (typeof tag !== 'string' || !tag.trim() || tag === '!') return false;
    if (!tag.startsWith('!')) {
      active.add(tag);
      continue;
    }
    const pattern = tag.slice(1);
    const prefix = prefixOf(pattern);
    for (const include of active) {
      const fixed = include.split(metachar,1)[0];
      const guaranteed = include[fixed.length] === '?' ? fixed.slice(0,-1) : fixed;
      // A trailing * can cover only one path segment. Only ** spans slashes.
      const covered = prefix !== undefined && guaranteed.startsWith(prefix) &&
        (pattern.endsWith('**') || !include.slice(prefix.length).includes('/'));
      if (include === pattern || covered) active.delete(include);
    }
    if (metachar.test(pattern) && prefix === undefined) review = true;
  }
  // Validate the surviving set only. An excluded literal never reaches release-version.
  for (const pattern of active) {
    if (!pattern.startsWith('v')) return false;
    if (!metachar.test(pattern)) {
      try { versionFromTag(pattern,stack); } catch { return false; }
    } else if (!/^v(?:\*{1,2}|(?:0|[1-9]\d*)\.(?:(?:0|[1-9]\d*)\.)?\*)$/.test(pattern)) {
      if (prefixOf(pattern) !== undefined && /^v[a-z]/i.test(pattern)) return false;
      review = true;
    }
  }
  if (active.size && review) console.warn('Review complex release tag filters against actual version tags');
  return active.size > 0;
}

function checkRelease(isTauri) {
  // Both templates publish after a successful tag run, including manual dispatch.
  const push = workflow.on?.push;
  const versionTags = Array.isArray(push?.tags) && Object.keys(push).every(key=>key==='tags') &&
    versionFilters(push.tags,isTauri ? 'tauri' : 'electron');
  if (!events.length || events.some(e => e !== 'workflow_dispatch' && !(e === 'push' && versionTags)))
    fail('release', 'expected release triggers: version tag filters or manual dispatch');
  const {validate, build} = workflow.jobs;
  const publisher = isTauri ? workflow.jobs.verify : workflow.jobs.publish;
  const required = step => step && step.if === undefined && !step['continue-on-error'];
  const guard = step => required(step) && step.run?.trim() === 'node .github/scripts/release-state.mjs guard';
  if (![validate, build, publisher].every(job => required(job) && Array.isArray(job.steps)))
    return fail('release', 'require validation, build and publication jobs');
  const tag = validate.steps[0];
  if (workflow.env?.TAG !== '${{ github.ref_name }}' || tag?.if !== "github.ref_type != 'tag'" ||
      tag['continue-on-error'] || !/\bexit 1\s*$/.test(tag.run) ||
      !validate.steps.some(guard)) fail('validate', 'require a tag and release guard');
  const stack = isTauri ? 'tauri' : 'electron';
  if (workflow.concurrency?.group !== 'release-${{ github.ref_name }}' || workflow.concurrency['cancel-in-progress'] !== false)
    fail('release', 'serialize runs by tag without cancellation');
  const version = validate.steps.find(step => step.id === 'version');
  if (!required(version) || version.run?.trim() !== 'node .github/scripts/release-version.mjs resolve ' + stack ||
      validate.outputs?.commit !== '${{ steps.version.outputs.commit }}' || validate.outputs?.version !== '${{ steps.version.outputs.version }}')
    fail('validate', 'resolve tag version and publish commit outputs');
  if (publisher.env?.SOURCE_COMMIT !== '${{ needs.validate.outputs.commit }}')
    fail('release', 'publish the validated commit');
  if (!validate.steps.some(step => required(step) && /(?:^|&&\s*|\n\s*)(?:npm|yarn|pnpm|bun) (?:run )?test(?:\s|$)/.test(step.run)))
    fail('validate', 'require project tests');
  for (const job of [validate, build]) {
    const apply = job.steps.findIndex(step => required(step) && step.run?.trim() === 'node .github/scripts/release-version.mjs apply ' + stack);
    const expected = job === validate ? '${{ steps.version.outputs.version }}' : '${{ needs.validate.outputs.version }}';
    if (apply < 0 || job.steps[apply].env?.APP_VERSION !== expected ||
        !job.steps.slice(apply + 1).some(step => required(step) && step.run?.trim() === install))
      fail('release', 'apply the tag version before installing dependencies');
  }
  if (build.needs !== 'validate' || !['validate', 'build'].every(job => [publisher.needs].flat().includes(job)))
    fail('release', 'require successful validation and build');
  for (const job of [validate, build, publisher]) {
    const checkout = job.steps.find(step => step.uses?.startsWith('actions/checkout@'));
    const ref = job === validate ? '${{ github.sha }}' : '${{ needs.validate.outputs.commit }}';
    if (!required(checkout) || checkout.with?.ref !== ref) fail('release', 'checkout the validated commit');
  }
  if (publisher.concurrency?.group !== 'desktop-release-publication' || publisher.concurrency.queue !== 'max')
    fail('release', 'serialize publication with queue max');
  const steps = isTauri ? build.steps : publisher.steps;
  const index = steps.findIndex(step => step.id === (isTauri ? 'tauri' : 'stage'));
  const draft = steps[index];
  const action = isTauri ? 'tauri-apps/tauri-action@' : 'softprops/action-gh-release@';
  if (!required(draft) || !draft.uses?.startsWith(action) || !guard(steps[index - 1]) || draft.with?.[isTauri ? 'releaseDraft' : 'draft'] !== true)
    fail('release', 'guard before creating a draft');
  if (isTauri) {
    if (build.strategy?.['max-parallel'] !== 1 || draft?.with?.uploadUpdaterJson !== true)
      fail('build', 'serialize shared updater feed writes');
    if (build.outputs?.release_id !== '${{ steps.tauri.outputs.releaseId }}' ||
        publisher.env?.RELEASE_ID !== '${{ needs.build.outputs.release_id }}' ||
        !publisher.steps.some(step => required(step) && /^\s*node \.github\/scripts\/release-assets\.mjs verify-draft\s*$/m.test(step.run)))
      fail('verify', 'verify assets for the build draft ID');
  } else {
    if (steps[index + 1]?.env?.RELEASE_ID !== '${{ steps.stage.outputs.id }}' || draft?.with?.fail_on_unmatched_files !== true)
      fail('publish', 'require matching files and use the staged draft ID');
    if (!build.steps.some(step => required(step) && /\belectron-builder\s+[^\n]*--publish(?:=|\s+)never(?:\s|$)/.test(step.run)))
      fail('build', 'disable electron-builder publication');
  }
  const publish = publisher.steps.at(-1);
  if (!required(publish) || publish.run?.trim() !== 'node .github/scripts/release-state.mjs publish dist')
    fail('release', 'publish the verified draft as the final step');
}
