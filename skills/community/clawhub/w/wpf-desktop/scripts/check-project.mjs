import {readFileSync, statSync} from 'node:fs';
import {join} from 'node:path';
import {checkReleaseTemplate} from './check-release-template.mjs';
import {load} from './vendor/js-yaml.mjs';

// Inspect direct commands only. A YAML file cannot prove which tests ran or what was shipped.
const disabled = value => /^(?:\$\{\{\s*)?false(?:\s*\}\})?$/i.test(String(value).trim());
const optional = item => item['continue-on-error'] != null && !disabled(item['continue-on-error']);
const object = value => value && typeof value === 'object' && !Array.isArray(value);

// Follow direct cross-job artifact references without prescribing job or step IDs.
function checkArtifactSource(step, jobs, needs, label, issues) {
  const inputs = step.with ?? {};
  const ids = inputs['artifact-ids'];
  if (!ids) return;
  if (inputs.name || inputs.pattern) issues.push(label + ': conflicting artifact selectors');
  const ref = /^\s*\$\{\{\s*needs\.([\w-]+)\.outputs\.([\w-]+)\s*\}\}\s*$/.exec(ids);
  if (!ref) return; // Literal IDs and custom expressions need separate evidence.
  const [, jobId, key] = ref;
  const source = jobs[jobId];
  if (!needs.includes(jobId) || !source || (!source.uses && !source.outputs?.[key])) {
    issues.push(label + ': missing upstream artifact output');
    return;
  }
  const output = /^\s*\$\{\{\s*steps\.([\w-]+)\.outputs\.([\w-]+)\s*\}\}\s*$/.exec(source.outputs?.[key]);
  if (!output) return;
  const upload = source.steps?.find(item => item?.id === output[1]);
  if (!upload || disabled(upload.if) || optional(upload) ||
      (/^actions\/upload-artifact@/i.test(upload.uses ?? '') && output[2] !== 'artifact-id')) {
    issues.push(label + ': invalid upstream artifact ID');
  }
}

function checkWorkflow(workflow, requireTests) {
  const jobs = workflow?.jobs;
  if (!object(jobs) || !Object.keys(jobs).length) return ['expected a nonempty jobs mapping'];
  const issues = [];
  const builds = new Set(), implicitBuilds = new Set(), tests = new Set(), releases = [];
  const dependencies = new Map();
  for (const [id, job] of Object.entries(jobs)) {
    if (!object(job)) { issues.push(id + ': invalid job'); continue; }
    const needs = [job.needs ?? []].flat();
    dependencies.set(id, needs);
    for (const parent of needs) {
      if (typeof parent !== 'string' || !Object.hasOwn(jobs, parent)) issues.push(id + ': unknown dependency ' + parent);
    }
    if (job.uses) continue;
    if (!job['runs-on'] || !Array.isArray(job.steps) || !job.steps.length) {
      issues.push(id + ': expected runs-on and steps');
      continue;
    }
    if (disabled(job.if)) continue;
    const permissions = job.permissions ?? workflow.permissions;
    for (const [i, step] of job.steps.entries()) {
      const label = id + ' step ' + (i + 1);
      if (!object(step) || (!step.uses && !step.run)) { issues.push(label + ': invalid step'); continue; }
      if (disabled(step.if)) continue;
      if (/^actions\/download-artifact@/i.test(step.uses ?? ''))
        checkArtifactSource(step, jobs, needs, label, issues);
      const lines = String(step.run ?? '').split(/\r?\n/).map(line => line.trim());
      const publishes = /^(?:softprops\/action-gh-release|ncipollo\/release-action)@/i.test(step.uses ?? '') ||
        lines.some(line => /^gh\s+release\s+(?:create|upload|edit)\b/i.test(line) ||
          /^(?:&\s+)?[^\s#]*publish-release\.ps1\s+.*-Phase\s+Publish\b/i.test(line));
      if (publishes) {
        const bypass = [job.if, step.if].some(condition => /\b(?:always|failure)\s*\(/i.test(condition));
        if (bypass || optional(job) || optional(step)) issues.push(label + ': release can bypass failure checks');
        if (/^softprops\/action-gh-release@/i.test(step.uses ?? '') && step.with?.files &&
            [false, 'false'].includes(step.with.fail_on_unmatched_files))
          issues.push(label + ': release ignores unmatched files');
        releases.push({id, label, built: builds.has(id), implicit: implicitBuilds.has(id), tested: tests.has(id)});
        if (permissions != null && permissions !== 'write-all' && permissions.contents !== 'write' &&
            !step.with?.token && !step.env?.GH_TOKEN && !job.env?.GH_TOKEN && !workflow.env?.GH_TOKEN)
          issues.push(label + ': release lacks contents write or an explicit token');
      }
      if (/^actions\/upload-artifact@/i.test(step.uses ?? '') && !step.with?.path)
        issues.push(label + ': artifact upload missing path');
      for (const line of lines) {
        const command = /^(?:&\s+)?(?:dotnet(?:\.exe)?\s+(build|publish|test|msbuild)|msbuild(?:\.exe)?)(?:\s|$)/i.exec(line);
        if (!command) continue;
        const verb = command[1]?.toLowerCase() ?? 'msbuild';
        if (optional(job) || optional(step) || /\|\|\s*(?:true|exit\s+0)\s*$/i.test(line)) {
          issues.push(label + ': ' + verb + ' can ignore failure');
          continue;
        }
        if (/(?:^|\s)(?:--help|--version|--list-tests|--list-tests:.*|-h)(?:\s|$)/i.test(line)) continue;
        if (verb === 'test') {
          tests.add(id);
          if (/--minimum-expected-tests(?:\s+|=)0(?:\s|$)/.test(line))
            issues.push(label + ': minimum expected tests must be positive');
        }
        if (verb === 'msbuild' && /(?:^|\s)[/-](?:getProperty:|getItem:|(?:t|target):(?:Clean|Restore)(?:\s|$))/i.test(line)) continue;
        if (!/--no-build\b/i.test(line)) {
          if (verb === 'test') implicitBuilds.add(id);
          else builds.add(id);
        }
      }
    }
  }
  const requiredBuilds = builds.size ? builds : implicitBuilds;
  if (!requiredBuilds.size) issues.push('no direct .NET build found; inspect wrappers or reusable workflows separately');
  if (requireTests && !tests.size) issues.push('no direct dotnet test found');
  for (const {id, label, built, implicit, tested} of releases) {
    const upstream = new Set(dependencies.get(id));
    for (const parent of upstream) for (const next of dependencies.get(parent) ?? []) upstream.add(next);
    const linked = gates => [...upstream].some(parent => parent !== id && gates.has(parent));
    const localBuild = builds.size ? built : implicit;
    if (!localBuild && !linked(requiredBuilds)) issues.push(label + ': release must follow a build');
    if (tests.size && !tested && !linked(tests)) issues.push(label + ': release must follow tests');
  }
  return issues;
}

const args = process.argv.slice(2);
const requireTests = args.includes('--require-tests');
const strict = args.includes('--release-template');
const paths = args.filter(arg => !['--require-tests','--release-template'].includes(arg));
let file = paths[0];
if (paths.length !== 1 || file.startsWith('--')) {
  console.error('Usage: node check-project.mjs [--require-tests] [--release-template] <project-root | workflow.yml>');
  process.exitCode = file === '--help' ? 0 : 2;
} else {
  try {
    if (statSync(file).isDirectory()) file = join(file, '.github', 'workflows', 'ci.yml');
    const workflow = load(readFileSync(file, 'utf8'));
    const issues = checkWorkflow(workflow, requireTests);
    if (strict || String(workflow?.env?.WPF_RELEASE_TEMPLATE) === 'true')
      issues.push(...checkReleaseTemplate(workflow));
    for (const issue of issues) console.error(file + ': ' + issue);
    if (issues.length) process.exitCode = 1;
    else console.log(file + ': static .NET workflow checks passed');
  } catch (error) {
    console.error(file + ': ' + error.message);
    process.exitCode = 2;
  }
}
