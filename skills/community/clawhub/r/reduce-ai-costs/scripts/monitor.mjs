import { appendFile, lstat, readFile, realpath } from 'node:fs/promises';
import { isAbsolute, relative, resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { scan } from './scan.mjs';
import { compare, validateUsage } from './compare.mjs';

const catalogUrl = 'https://api.cheaperinference.com/public/models';
const dimensions = ['input', 'output', 'cache_read', 'cache_write'];
const help = `reduce-ai-costs monitor [--base DIR] [--root DIR] [--catalog FILE] [--usage FILE]
                        [--budget-usd USD] [--json]
Compare checked-out source trees at the same public prices, or review one tree.
Usage belongs to the base, or to the current tree when --base is omitted.
A monthly provider list budget requires usage. Exit 2 means over budget or incomplete.`;

const signature = c => JSON.stringify([c.model, [...c.features].sort()]);
const route = c => JSON.stringify([c.path, c.provider, c.sdk, c.endpoint, c.customBase]);
const identity = c => JSON.stringify([route(c), signature(c), c.line]);

function pair(oldCalls, newCalls) {
  if (!oldCalls) return newCalls.map(after => ({ change: 'current', after }));
  const groups = new Map();
  for (const [key, calls] of [['old', oldCalls], ['new', newCalls]]) {
    for (const call of calls) {
      const id = route(call);
      if (!groups.has(id)) groups.set(id, { old: [], new: [] });
      groups.get(id)[key].push(call);
    }
  }
  const pairs = [];
  for (const group of groups.values()) {
    const available = new Map();
    for (const c of group.new) {
      const id = signature(c);
      if (!available.has(id)) available.set(id, []);
      available.get(id).push(c);
    }
    for (const before of group.old) {
      const matches = available.get(signature(before));
      if (matches?.length) {
        pairs.push({ before, after: matches.pop(), change: 'unchanged' });
      } else if (group.old.length === 1 && group.new.length === 1 && before.model && group.new[0].model) {
        pairs.push({ before, after: group.new[0], change: 'changed' });
        available.clear();
      } else pairs.push({ before, change: 'removed' });
    }
    for (const left of available.values()) for (const after of left) pairs.push({ after, change: 'added' });
  }
  return pairs;
}

function price(tokens, rates, scale = 1) {
  if (!rates) return null;
  let sum = 0;
  for (const key of dimensions) {
    if (!tokens[key]) continue;
    if (rates[key] == null) return null;
    sum += tokens[key] * rates[key];
  }
  const usd = sum * scale / 1e6;
  return Number.isFinite(usd) ? usd : null;
}

function prices(inventory, catalog) {
  const map = new Map();
  const byModel = new Map(catalog.models.map(m => [m.id, m]));
  for (const row of compare(inventory, catalog).rows) {
    for (const call of row.calls) {
      const eligible = !row.issues.length;
      const list = eligible ? row.list : null;
      const quote = eligible ? row.quote : null;
      map.set(identity(call), { list, quote, issues: row.issues, limits: byModel.get(row.catalogId) });
    }
  }
  return map;
}

function assignUsage(pairs, usage, base) {
  const totals = new Map();
  const candidates = new Map();
  for (const pair of pairs) {
    const c = base ? pair.before : pair.after;
    if (!c?.model) continue;
    if (!candidates.has(c.model)) candidates.set(c.model, []);
    candidates.get(c.model).push(pair);
  }
  let unmatched = 0;
  for (const item of usage?.models ?? usage?.requests ?? []) {
    const matches = (candidates.get(item.model) ?? []).filter(p => {
      const call = base ? p.before : p.after;
      return ['path', 'line', 'endpoint', 'provider'].every(k => item[k] == null || item[k] === call[k]);
    });
    if (matches.length !== 1 || item.unsupported || item.success === false) { unmatched++; continue; }
    const key = matches[0];
    if (usage.models && totals.has(key)) throw new Error('Aggregate usage rows overlap at a single call site.');
    const counts = totals.get(key) ?? { input: 0, output: 0, cache_read: 0, cache_write: 0, peakInput: 0, peakOutput: 0, peakTotal: 0 };
    for (const k of dimensions) {
      counts[k] += item[k] ?? 0;
      if (!Number.isSafeInteger(counts[k])) throw new Error('Usage exceeds safe token precision.');
    }
    if (usage.requests) {
      const input = item.input + (item.cache_read ?? 0) + (item.cache_write ?? 0);
      counts.peakInput = Math.max(counts.peakInput, input);
      counts.peakOutput = Math.max(counts.peakOutput, item.output);
      counts.peakTotal = Math.max(counts.peakTotal, input + item.output);
    }
    totals.set(key, counts);
  }
  return { totals, unmatched };
}

const basket = { input: 1000000, output: 250000 };
const sumAll = (rows, side, key) => rows.length && rows.every(r => r[side]?.[key] != null)
  ? rows.reduce((sum, r) => sum + r[side][key], 0) : null;

export function monitorReport({ base, head, usage, catalog, budgetUsd }) {
  if (usage) validateUsage(usage);
  if (usage?.requests && !usage.days) throw new Error('Specify days for a representative usage sample.');
  if (budgetUsd != null && !usage) throw new Error('--budget-usd requires a usage file.');
  const pairs = pair(base?.calls, head.calls);
  const { totals, unmatched } = assignUsage(pairs, usage, base);
  const oldPrices = base && prices(base, catalog), newPrices = prices(head, catalog);
  const scale = usage?.days ? 30 / usage.days : 1;
  const rows = pairs.map(p => {
    const volume = totals.get(p);
    function side(c, lookup) {
      if (!c) return null;
      const { list, quote, issues, limits } = lookup.get(identity(c));
      const invalid = volume && limits && (
        volume.peakInput > (limits.input_token_price_threshold ?? Infinity) ||
        volume.peakTotal > (limits.context_length ?? Infinity) ||
        volume.peakOutput > (limits.max_output_tokens ?? Infinity));
      return {
        model: c.model, line: c.line, features: c.features,
        issues: invalid ? [...issues, 'usage exceeds model or base-tier limits'] : issues,
        unitList: price(basket, list), unitCheaper: price(basket, quote),
        monthlyList: volume && !invalid ? price(volume, list, scale) : null,
        monthlyCheaper: volume && !invalid ? price(volume, quote, scale) : null,
      };
    }
    const c = p.after ?? p.before;
    const before = side(p.before, oldPrices), after = side(p.after, newPrices);
    const delta = key => before?.[key] != null && after?.[key] != null ? after[key] - before[key] : null;
    return { change: p.change, path: c.path, provider: c.provider, endpoint: c.endpoint, before, after,
      unitListDelta: delta('unitList'), unitCheaperDelta: delta('unitCheaper'),
      monthlyListDelta: delta('monthlyList'), monthlyCheaperDelta: delta('monthlyCheaper') };
  });
  const warnings = (base?.warnings.length ?? 0) + head.warnings.length;
  // Never assume that removed traffic vanished or new traffic has zero volume.
  const full = !warnings && !unmatched && !rows.some(r => ['added', 'removed'].includes(r.change));
  const monthlyList = full ? sumAll(rows, 'after', 'monthlyList') : null;
  const monthlyCheaper = full ? sumAll(rows, 'after', 'monthlyCheaper') : null;
  return { comparison: !!base, basket, rows, warnings, unmatched,
    days: usage?.days ?? null, hasUsage: !!usage, monthlyList, monthlyCheaper,
    previousMonthlyList: full && base ? sumAll(rows, 'before', 'monthlyList') : null,
    budgetUsd: budgetUsd ?? null, status: budgetUsd == null ? 'review' : monthlyList == null
      ? 'incomplete' : monthlyList > budgetUsd + 1e-9 ? 'over budget' : 'within budget' };
}

const usd = value => value == null ? '?' : '$' + Number(value.toFixed(6));
const literal = value => '`' + String(value ?? 'dynamic').replace(/[^a-zA-Z0-9._/:-]/g, '_').slice(0, 120) + '`';
function render(report) {
  const lines = ['## AI cost review', '', report.source, '',
    'USD at public base rates for **1M input + 250K output tokens** per row.' +
      (report.comparison ? ' Both revisions use one price snapshot. Changes in parentheses are per basket.' : ''),
    'A question mark means missing prices, usage or unverified compatibility. No spend is inferred from call counts.', ''];
  if (report.hasUsage) {
    lines.push('Monthly provider list estimate **' + usd(report.monthlyList) + '**. Cheaper Inference **' +
      usd(report.monthlyCheaper) + '**. ' + (report.days ? 'Scaled from ' + report.days + ' days to 30.' : 'Using monthly usage.'), '');
    if (report.comparison) lines.push('Previous list estimate ' + usd(report.previousMonthlyList) +
      '. The head estimate holds attributed traffic constant.', '');
    if (report.monthlyList == null) lines.push('Monthly coverage is incomplete. Unmatched or excluded usage rows: ' + report.unmatched + '.', '');
    if (report.budgetUsd != null) lines.push('Provider list budget ' + usd(report.budgetUsd) + ' **' + report.status + '**.', '');
  }
  if (report.warnings) lines.push('The scanner reported skipped items. Review locally before drawing conclusions.', '');
  const visible = report.rows.filter(r => r.change !== 'unchanged');
  if (!visible.length) lines.push(report.comparison ? 'No detected model changes.' : 'No model calls detected.');
  else {
    lines.push('| Change | Call site | Model | List | Cheaper Inference |' + (report.hasUsage ? ' Monthly list | Monthly CI |' : ''),
      '|---|---|---|---:|---:|' + (report.hasUsage ? '---:|---:|' : ''));
    for (const r of visible.slice(0, 100)) {
      const values = [r.before, r.after].filter(Boolean);
      const amount = key => {
        const delta = key.startsWith('unit') ? r[key + 'Delta'] : null;
        return values.map(s => usd(s[key])).join(' → ') +
          (delta == null || delta === 0 ? '' : ' (' + (delta > 0 ? '+' : '-') + usd(Math.abs(delta)) + ')');
      };
      const cells = [r.change, literal(r.path) + ' ' + literal(r.endpoint),
        values.map(s => literal(s.model)).join(' → '), amount('unitList'), amount('unitCheaper')];
      if (report.hasUsage) cells.push(amount('monthlyList'), amount('monthlyCheaper'));
      lines.push('| ' + cells.join(' | ') + ' |');
    }
    if (visible.length > 100) lines.push('', 'Showing 100 of ' + visible.length + ' rows. Use --json for all rows.');
  }
  return lines.join('\n') + '\n';
}

function actionOptions() {
  const env = process.env;
  return { root: env.COST_ROOT, base: env.COST_BASE, catalog: env.COST_CATALOG, usage: env.COST_USAGE,
    'budget-usd': env.COST_BUDGET, comment: env.COST_COMMENT === 'true' };
}

function contains(root, path) {
  const part = relative(root, path);
  return part !== '..' && !part.startsWith('..' + sep) && !isAbsolute(part);
}

async function checkedPath(name, workspace, folder = false) {
  const file = resolve(workspace ?? '.', name);
  if (workspace && (isAbsolute(name) || !contains(workspace, file) || await realpath(file) !== file))
    throw new Error('Action inputs must stay inside the workspace without symlinks.');
  const stat = await lstat(file);
  if (folder ? !stat.isDirectory() : !stat.isFile() || stat.size > 32 * 1024 * 1024)
    throw new Error('Expected a checkout directory or a regular JSON file up to 32 MiB.');
  return file;
}

async function localJson(name, workspace) {
  const file = await checkedPath(name, workspace);
  try { return JSON.parse(await readFile(file, 'utf8')); }
  catch { throw new Error('Invalid monitoring JSON input.'); }
}

async function publicCatalog() {
  try {
    const res = await fetch(catalogUrl, { credentials: 'omit', redirect: 'error', signal: AbortSignal.timeout(20000) });
    if (res.ok) return await res.json();
  } catch { /* Show a fixed error, never upstream text. */ }
  throw new Error('Public pricing unavailable. Retry or provide --catalog FILE.');
}

async function comment(markdown) {
  const env = process.env;
  if (env.GITHUB_EVENT_NAME !== 'pull_request' || env.GITHUB_API_URL !== 'https://api.github.com') return;
  const repo = env.GITHUB_REPOSITORY;
  const { pull_request: pr } = JSON.parse(await readFile(env.GITHUB_EVENT_PATH, 'utf8'));
  if (!/^[\w.-]+\/[\w.-]+$/.test(repo) || !Number.isSafeInteger(pr?.number) || pr.number < 1 ||
      pr.head?.repo?.full_name !== repo || pr.base?.repo?.full_name !== repo ||
      !['OWNER', 'MEMBER', 'COLLABORATOR'].includes(pr.author_association)) return;
  if (!env.COST_GITHUB_TOKEN) throw new Error('A trusted PR comment requires github-token.');
  const res = await fetch('https://api.github.com/repos/' + repo + '/issues/' + pr.number + '/comments', {
    method: 'POST', redirect: 'error', signal: AbortSignal.timeout(15000),
    headers: { authorization: 'Bearer ' + env.COST_GITHUB_TOKEN, 'content-type': 'application/json' },
    body: JSON.stringify({ body: markdown }),
  });
  if (!res.ok) throw new Error('Could not post the requested PR comment.');
}

export async function monitor(argv) {
  if (argv.includes('--help')) return console.log(help);
  const github = argv.length === 1 && argv[0] === '--github' && process.env.GITHUB_ACTIONS === 'true';
  const string = { type: 'string' };
  const args = github ? actionOptions() : parseArgs({ args: argv, options: {
    root: string, base: string, usage: string, catalog: string, 'budget-usd': string, json: { type: 'boolean' },
  } }).values;
  const workspace = github ? await realpath(process.env.GITHUB_WORKSPACE) : null;
  const root = await checkedPath(args.root || '.', workspace, true);
  const basePath = args.base ? await checkedPath(args.base, workspace, true) : null;
  if (basePath && (contains(root, basePath) || contains(basePath, root)))
    throw new Error('Use separate base and head checkouts.');
  const budget = args['budget-usd'];
  if (budget && (!/^\d{1,12}(?:\.\d{1,6})?$/.test(budget) || !args.usage))
    throw new Error('Specify a nonnegative budget in USD and a usage file.');
  const usage = args.usage ? await localJson(args.usage, workspace) : null;
  const catalog = args.catalog ? await localJson(args.catalog, workspace) : await publicCatalog();
  const report = monitorReport({ head: await scan(root), base: basePath && await scan(basePath),
    catalog, usage, budgetUsd: budget ? Number(budget) : null });
  report.source = args.catalog ? 'Local catalog snapshot.' : 'Public catalog retrieved ' + new Date().toISOString() + '.';
  const markdown = render(report);
  if (github) {
    await appendFile(process.env.GITHUB_STEP_SUMMARY, markdown);
    if (args.comment) await comment(markdown);
  } else console.log(args.json ? JSON.stringify(report, null, 2) : markdown);
  if (['over budget', 'incomplete'].includes(report.status)) process.exitCode = 2;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  monitor(process.argv.slice(2)).catch(err => {
    console.error(process.env.GITHUB_ACTIONS === 'true' ? 'AI cost review failed. Check input paths, JSON and permissions.' : err.message);
    process.exitCode = 1;
  });
}
