import {load} from './vendor/js-yaml.mjs';
import {jobSubmission, runPublication} from './winget-commands.mjs';

const wingetTool = /\b(?:wingetcreate|winget-releaser|komac)\b/i;

function stepPublication(step, job, workflow) {
  if (typeof step.run === 'string') return runPublication(step, job, workflow);
  let draft;
  if (/^(?:softprops\/action-gh-release|ncipollo\/release-action)@/i.test(step.uses)) draft = step.with?.draft;
  else if (/^tauri-apps\/tauri-action@/i.test(step.uses) && step.with?.tagName) draft = step.with.releaseDraft;
  else return 'none';
  if (draft === true || draft === 'true') return 'none';
  return draft === undefined || draft === false || draft === 'false' ? 'public' : 'unknown';
}

function literalBoolean(value) {
  if (typeof value === 'boolean') return value;
  const literal = String(value).trim().replace(/^\$\{\{\s*(.*?)\s*\}\}$/, '$1');
  if (literal === 'true') return true;
  if (literal === 'false') return false;
  return undefined;
}

// A job inherits the success requirement of every transitive need unless it has a status condition.
function jobReachability(jobs) {
  const memo = new Map();
  function reachable(job) {
    if (!job) return undefined;
    if (memo.has(job)) return memo.get(job);
    memo.set(job, undefined); // Cyclic and unresolved edges cannot prove publication.
    let result = literalBoolean(job.if ?? true);
    if (result !== false && !hasStatusCondition(job.if)) {
      for (const name of [job.needs ?? []].flat()) {
        const parent = reachable(Object.hasOwn(jobs, name) ? jobs[name] : null);
        if (parent === false) { result = false; break; }
        if (parent === undefined) result = undefined;
      }
    }
    memo.set(job, result);
    return result;
  }
  return reachable;
}

export const hasStatusCondition = condition => /\b(?:always|cancelled|failure|success)\s*\(/i
  .test(String(condition).replace(/'(?:''|[^'])*'/g, "''"));
const requiresSuccess = node => literalBoolean(node['continue-on-error'] ?? false) === false;

function publication(workflow, resolveCall, dependent) {
  const jobs = workflow.jobs;
  const reachable = jobReachability(jobs);
  const candidates = dependent ? upstreamJobs(dependent, jobs) : Object.values(jobs).map(job => [job, true]);
  let result = 'none';
  for (const [job, successRequired] of candidates) {
    const active = reachable(job);
    if (!job || active === false) continue;
    const required = successRequired && active === true && requiresSuccess(job);
    if (job.uses) {
      const status = resolveCall(job.uses);
      if (status === 'public' && required) return status;
      if (status !== 'none') result = 'unknown';
      continue;
    }
    for (const step of job.steps ?? []) {
      const enabled = literalBoolean(step.if ?? true);
      if (enabled === false) continue;
      const status = stepPublication(step, job, workflow);
      if (status === 'public' && required && enabled === true && requiresSuccess(step)) return status;
      if (status !== 'none') result = 'unknown';
    }
  }
  return result;
}

// A predicate is mandatory in a conjunction, or when every alternative requires it.
// Treat strings and function arguments as opaque so examples cannot prove ordering.
function guardsSuccess(condition, jobName) {
  function required(expression) {
    const and = [], or = [];
    let depth = 0, outerEnd = -1;
    for (const {0: token, index} of expression.matchAll(/'(?:''|[^'])*'|\(|\)|&&|\|\|/g)) {
      if (token === '(') depth++;
      if (token === ')') {
        depth--;
        if (depth === 0 && outerEnd < 0) outerEnd = index;
      }
      if (!depth && token === '&&') and.push(index);
      if (!depth && token === '||') or.push(index);
    }
    const splits = or.length ? or : and;
    if (splits.length) {
      const terms = [...splits, expression.length].map((end, i) =>
        expression.slice(i ? splits[i - 1] + 2 : 0, end).trim());
      return or.length ? terms.every(required) : terms.some(required);
    }
    if (expression.startsWith('(') && outerEnd === expression.length - 1)
      return required(expression.slice(1, -1).trim());
    const success = /^success\s*\(\s*\)$/i;
    if (success.test(expression)) return true;
    const comparison = /^(.*?)\s*(==|!=)\s*(.*?)$/.exec(expression);
    if (comparison) {
      const [, left, operator, right] = comparison;
      const literal = success.test(left) ? right : success.test(right) ? left : '';
      if (literal.toLowerCase() === (operator === '==' ? 'true' : 'false')) return true;
    }
    const match = /^(?:'success'\s*==\s*(.+)|(.+?)\s*==\s*'success')$/i.exec(expression);
    const dep = /^(?:needs\.([\w-]+)|needs\[\s*'([\w-]+)'\s*\])\.result$/i.exec(match?.[1] ?? match?.[2]);
    return !!dep && (dep[1] ?? dep[2]).toLowerCase() === jobName.toLowerCase();
  }
  return required(String(condition).trim().replace(/^\$\{\{\s*([\s\S]*?)\s*\}\}$/, '$1'));
}

// An always()/failure() consumer can run even if its upstream publication failed.
// A second, success-dependent path to the same job can still establish ordering.
function upstreamJobs(dependent, jobs) {
  const upstream = new Map();
  function visit(job, successRequired) {
    for (const name of [job.needs ?? []].flat()) {
      if (!Object.hasOwn(jobs, name)) continue;
      const parent = jobs[name];
      const required = successRequired && (!hasStatusCondition(job.if) || guardsSuccess(job.if, name));
      if (upstream.has(parent) && (upstream.get(parent) || !required)) continue;
      upstream.set(parent, required);
      visit(parent, required);
    }
  }
  visit(dependent, true);
  return upstream;
}

export function wingetOrder(source, workflows) {
  if (!wingetTool.test(source)) return null;
  const workflow = load(source);
  const jobs = workflow?.jobs ?? {};
  const resolved = new Map();
  function resolveCall(uses) {
    if (!/^\.\/\.github\/workflows\/[^/]+\.ya?ml$/.test(uses)) return 'unknown';
    if (resolved.has(uses)) return resolved.get(uses);
    resolved.set(uses, 'unknown'); // Missing, unreadable and cyclic calls need inspection.
    const target = workflows.get(uses.slice(2));
    if (target) {
      try {
        const called = load(target);
        if (called?.jobs) resolved.set(uses, publication(called, resolveCall));
      } catch { /* An unresolved call is reported at its caller. */ }
    }
    return resolved.get(uses);
  }

  let unresolved = null;
  for (const [name, job] of Object.entries(jobs)) {
    const submission = jobSubmission(job, workflow);
    if (submission === 'none') continue;
    const status = publication(workflow, resolveCall, job);
    if (status === 'public') continue;
    // Flow mappings and aliases may have no distinct job line. The detail always names the job.
    const headers = /^[\w-]+$/.test(name) ? [...source.matchAll(new RegExp("^ +['\"]?" + name + "['\"]?:[ \\t]*$", 'gm'))] : [];
    const line = headers.length === 1 ? source.slice(0, headers[0].index).split('\n').length : null;
    if (status === 'none' && submission === 'submit') return {line, detail: name + ' 的依赖链中未找到公开 Release 的步骤，提交时安装包可能仍不可用。',
      fix: '让 winget job 依赖实际公开并核验 Release 的 job，再提交稳定版清单。'};
    unresolved = {line, severity: 'notice', confidence: 'unknown', detail: submission === 'unknown'
      ? name + ' 的脚本可能提交清单，需确认实际命令及其发布依赖。' : name + ' 的依赖链包含未核验的发布条件或复用工作流。',
      fix: '检查依赖 job 的生效条件与复用工作流，确认提交清单前已公开安装包。'};
  }
  return unresolved;
}
