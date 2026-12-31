#!/usr/bin/env node
/**
 * dsh-geo CLI — the same engine and storage the plugin tools use.
 *
 * Commands:
 *   scan <url>           audit a site; optionally persist and diff
 *   fix-plan             turn the latest (or named) report into a repair list
 *   history              list saved audits in .dsh-geo/history
 *   diff <a> <b>         compare two saved reports
 */

import { createRequire } from 'node:module';
import fs from 'node:fs/promises';
import path from 'node:path';

import { auditSite, persistAudit, planFromReport } from '../lib/audit.js';
import { runCi } from '../lib/ci.js';
import { describeEngineMismatch, diffReports } from '../lib/report.js';
import { listAudits, readTrend, resolveStoreDir } from '../lib/store.js';

const require = createRequire(import.meta.url);
const { version } = require('../package.json');

const HELP = `dsh-geo ${version} — deterministic GEO/SEO audit

Usage:
  dsh-geo scan <url> [options]
  dsh-geo ci <url> [options]
  dsh-geo mcp                Serve the Model Context Protocol over stdio.
  dsh-geo generate-llms <url> [--out <path>]
  dsh-geo generate-faq <url> [--out <path>]
  dsh-geo fix-plan [options]
  dsh-geo history [options]
  dsh-geo trend [options]    Recent score trend from saved audits.
  dsh-geo diff <before.json> <after.json> [--json]
  dsh-geo --help | --version

mcp:
  Runs an MCP stdio server exposing geo_scan, geo_fix_plan, geo_generate_llms,
  geo_generate_faq and geo_history.
  Register it in an MCP client as: npx -y @cobola/dsh-geo mcp
  Reports are written to <cwd>/.dsh-geo/ for the directory you start it in.

generate-llms / generate-faq:
  Build content from the pages that were actually crawled. Nothing is invented:
  llms.txt sections come from real headings, and FAQ answers are each
  section's own prose. Google Search does not use llms.txt, and FAQ rich
  results have been limited to authoritative government and health sites since
  August 2023; both outputs say so in their own text.
  Exit code 4 when a FAQ document cannot be built because the site has no
  question-shaped heading with a real answer.

ci options (for CI jobs):
  --baseline <path>      Compare against a committed baseline report.
  --fail-under <score>   Exit 3 when the total is below this score.
  --fail-on-regression   Exit 3 when a previously passing rule now fails.
  --max-regression <n>   Tolerated total drop with --fail-on-regression (default 0).
  --summary-file <path>  Markdown summary path (default geo-summary.md).
  --json-file <path>     Machine-readable output path.
  --report-file <path>   Human-readable report path.
  --write-baseline <p>   Write a baseline when none exists yet.
  Scan options (--max-pages, --now, --timeout, --rate-limit, ...) also apply.

scan options:
  --json                 Print { scan, score } as JSON.
  --save                 Write .dsh-geo/latest.json, history/, report.md and diff.
  --dir <path>           Report directory, confined to .dsh-geo/ (default .dsh-geo).
  --fail-under <score>   Exit 3 when the total is below this score (0–100).
  --max-pages <n>        Pages to crawl (default 6).
  --now <iso>            Reference time for freshness; reuse it to isolate code changes.
  --no-robots            Ignore robots.txt (opt-in; only for sites you own).
  --allow-private        Allow loopback/private targets (local audits only).
  --no-edge-probes       Skip the extra bot-UA requests and the soft-404 probe.
  --insecure-tls         Skip TLS verification (local/test only).
  --timeout <ms>         Per-request timeout (default 10000).
  --rate-limit <ms>      Per-host minimum interval (default 250).
  --user-agent <ua>      Crawler User-Agent.

fix-plan options:
  --dir <path>           Report directory (default .dsh-geo).
  --report <path>        Use a specific report instead of .dsh-geo/latest.json.
  --json                 Print the plan payload as JSON.

trend options:
  --dir <path>           Report directory (default .dsh-geo).
  --limit <n>            Entries to include (default 12).
  --json                 Print trend entries as JSON.

history options:
  --dir <path>           Report directory (default .dsh-geo).
  --limit <n>            Entries to show (default 10).
  --json                 Print entries as JSON.

Exit codes: 0 completed, 1 error, 2 usage, 3 score below --fail-under.

Reports stay inside <cwd>/.dsh-geo/. The scanner honours robots.txt, refuses
private destinations, and rate-limits requests by default.`;

function defaults() {
  return {
    json: false,
    save: false,
    dir: '.dsh-geo',
    failUnder: null,
    maxPages: 6,
    now: null,
    respectRobots: true,
    allowPrivate: false,
    insecureTls: false,
    timeoutMs: 10_000,
    rateLimitMs: 250,
    userAgent: undefined,
    report: null,
    limit: 10,
    baseline: null,
    failOnRegression: false,
    maxRegression: 0,
    summaryFile: 'geo-summary.md',
    jsonFile: null,
    reportFile: null,
    baselineOut: null,
    out: null,
  };
}

const VALUE_OPTIONS = new Set([
  'dir', 'fail-under', 'max-pages', 'now', 'timeout', 'rate-limit',
  'user-agent', 'report', 'limit',
  'baseline', 'max-regression', 'summary-file', 'json-file', 'report-file', 'write-baseline',
  'out',
]);

function parseArgs(argv) {
  const command = [];
  const options = defaults();
  const queue = [...argv];
  while (queue.length > 0) {
    const token = queue.shift();
    if (!token.startsWith('--')) {
      command.push(token);
      continue;
    }
    const withoutPrefix = token.slice(2);
    const equals = withoutPrefix.indexOf('=');
    const key = (equals === -1 ? withoutPrefix : withoutPrefix.slice(0, equals));
    const inline = equals === -1 ? undefined : withoutPrefix.slice(equals + 1);
    if (key === 'help') { options.help = true; continue; }
    if (key === 'version') { options.version = true; continue; }
    if (!VALUE_OPTIONS.has(key)) {
      if (!['json', 'save', 'no-robots', 'allow-private', 'insecure-tls', 'fail-on-regression', 'no-edge-probes'].includes(key)) {
        throw new Error(`Unknown option: --${key}`);
      }
    }
    const value = VALUE_OPTIONS.has(key) ? (inline ?? queue.shift()) : true;
    if (VALUE_OPTIONS.has(key) && value === undefined) throw new Error(`Missing value for --${key}`);
    switch (key) {
      case 'json': options.json = true; break;
      case 'save': options.save = true; break;
      case 'fail-on-regression': options.failOnRegression = true; break;
      case 'no-robots': options.respectRobots = false; break;
      case 'no-edge-probes': options.edgeProbes = false; break;
      case 'allow-private': options.allowPrivate = true; break;
      case 'insecure-tls': options.insecureTls = true; break;
      case 'dir': options.dir = value; break;
      case 'now': options.now = value; break;
      case 'report': options.report = value; break;
      case 'user-agent': options.userAgent = value; break;
      case 'fail-under': options.failUnder = Number(value); break;
      case 'max-pages': options.maxPages = Number(value); break;
      case 'timeout': options.timeoutMs = Number(value); break;
      case 'rate-limit': options.rateLimitMs = Number(value); break;
      case 'limit': options.limit = Number(value); break;
      case 'baseline': options.baseline = value; break;
      case 'max-regression': options.maxRegression = Number(value); break;
      case 'summary-file': options.summaryFile = value; break;
      case 'json-file': options.jsonFile = value; break;
      case 'report-file': options.reportFile = value; break;
      case 'write-baseline': options.baselineOut = value; break;
      case 'out': options.out = value; break;
      default: throw new Error(`Unknown option: --${key}`);
    }
  }
  return { command, options };
}

function validate(options, commandName) {
  if (!Number.isInteger(options.maxPages) || options.maxPages < 1) throw new Error('--max-pages must be a positive integer');
  if (!Number.isFinite(options.timeoutMs) || options.timeoutMs <= 0) throw new Error('--timeout must be positive');
  if (!Number.isFinite(options.rateLimitMs) || options.rateLimitMs < 0) throw new Error('--rate-limit must be zero or positive');
  if (options.failUnder !== null && (!Number.isFinite(options.failUnder) || options.failUnder < 0 || options.failUnder > 100)) {
    throw new Error('--fail-under must be between 0 and 100');
  }
  if (options.now !== null && !Number.isFinite(Date.parse(options.now))) throw new Error(`--now is not a valid ISO time: ${options.now}`);
  if (!Number.isInteger(options.limit) || options.limit < 1) throw new Error('--limit must be a positive integer');
  if (!['scan', 'ci', 'generate-llms', 'generate-faq'].includes(commandName) && (options.maxPages !== 6 || options.now !== null || !options.respectRobots
    || options.allowPrivate || options.insecureTls || options.timeoutMs !== 10_000 || options.rateLimitMs !== 250)) {
    throw new Error(`Scan-only options are not accepted by "${commandName}"`);
  }
}

function bar(score) {
  const filled = Math.round(Math.max(0, Math.min(100, score)) / 10);
  return `${'█'.repeat(filled)}${'░'.repeat(10 - filled)}`;
}

function signed(value) {
  return value > 0 ? `+${value}` : String(value);
}

function renderScan(report, scan, extras = {}) {
  const lines = [];
  lines.push(`GEO audit  ${report.startUrl}`);
  lines.push(`Total score ${report.total} / 100  ${bar(report.total)}  ${report.grade} (${report.gradeLabel})`);
  lines.push(`${scan.stats.pages} pages · ${report.findings.length} checks · Pass ${report.counts.pass} / Partial ${report.counts.warn} / Fail ${report.counts.fail} / N/A ${report.counts.skip}`);
  lines.push(`Rubric version ${report.rubricVersion} · Ordering version ${report.sortVersion ?? 'unknown'}`);
  lines.push('');
  for (const dimension of report.dimensions) {
    lines.push(`${dimension.title.padEnd(6, ' ')} ${String(dimension.score).padStart(5, ' ')}  ${bar(dimension.score)}  Weight ${dimension.weight}`);
  }
  if (Array.isArray(report.pillars) && report.pillars.length > 0) {
    lines.push('');
    lines.push(report.pillars.map((pillar) => `${pillar.title} ${pillar.score}`).join('  ·  ') + '   (pillar view)');
  }
  for (const platform of report.platforms ?? []) {
    lines.push(`${platform.title.padEnd(14, ' ')} ${String(platform.total).padStart(5, ' ')}  ${bar(platform.total)}  Platform reference score (not in total)`);
  }
  if (report.blockedByRobots) {
    lines.push('');
    lines.push('robots.txt disallows the scan\'s user agent, so no pages were fetched. Pass --no-robots to bypass this explicitly on your own machine.');
  }
  if (extras.diff) {
    lines.push('');
    const engineNotes = describeEngineMismatch(extras.diff);
    for (const note of engineNotes) lines.push(`Note: ${note}`);
    if (engineNotes.length > 0) lines.push('');
    lines.push(`Compared with last scan ${extras.diff.previous.scannedAt}: ${extras.diff.total.before} → ${extras.diff.total.after} (${signed(extras.diff.total.delta)})`);
    if (extras.diff.fixed.length > 0) lines.push(`Fixed: ${extras.diff.fixed.map((entry) => entry.ruleId).join(', ')}`);
    if (extras.diff.regressed.length > 0) lines.push(`Regressed: ${extras.diff.regressed.map((entry) => entry.ruleId).join(', ')}`);
  }
  if (report.actions.length > 0) {
    lines.push('');
    lines.push('Repair list (largest expected gain in the total score first; ties go to the cheaper fix):');
    report.actions.forEach((action, index) => {
      const cost = action.effortLabel ? `, ${action.effortLabel}` : '';
      lines.push(`${index + 1}. [${action.dimensionTitle} weight ${action.weight}, about +${action.impact} points${cost}] ${action.title} — ${action.evidence}`);
      lines.push(`   → ${action.fix}`);
    });
  }
  if (extras.paths) {
    lines.push('');
    lines.push(`Saved: ${extras.paths.latest} · ${extras.paths.report}`);
    lines.push(`Generate a fix plan: dsh-geo fix-plan --dir ${extras.dir ?? '.dsh-geo'}`);
  } else {
    lines.push('');
    lines.push('Add --save to write the full report into .dsh-geo/ and compare it with the previous scan.');
  }
  return lines.join('\n');
}

async function loadPayload(file) {
  let raw;
  try {
    raw = JSON.parse(await fs.readFile(file, 'utf8'));
  } catch (error) {
    throw new Error(`Cannot read report ${file}: ${error.message}`);
  }
  if (raw?.score?.findings) return raw;
  if (raw?.findings && typeof raw.total === 'number') return { score: raw, url: raw.startUrl ?? null, scan: null };
  throw new Error(`Not an audit report: ${file}`);
}

async function commandScan(positionals, options) {
  const url = positionals[0];
  if (!url) throw new Error('Missing <url>');
  if (positionals.length > 1) throw new Error(`Unexpected argument: ${positionals[1]}`);
  const cwd = process.cwd();

  const { scan, report } = await auditSite(url, {
    maxPages: options.maxPages,
    respectRobots: options.respectRobots,
    edgeProbes: options.edgeProbes,
    allowPrivate: options.allowPrivate,
    insecureTls: options.insecureTls,
    timeoutMs: options.timeoutMs,
    rateLimitMs: options.rateLimitMs,
    userAgent: options.userAgent,
    now: options.now ?? undefined,
  });

  let persisted = null;
  if (options.save) {
    persisted = await persistAudit(cwd, { scan, report, reportDir: options.dir });
  }

  if (options.json) {
    const payload = { scan, score: report };
    if (persisted) {
      payload.saved = {
        latest: path.relative(cwd, persisted.paths.latestPath),
        history: path.relative(cwd, persisted.paths.historyPath),
        report: path.relative(cwd, persisted.paths.reportPath),
      };
      payload.diff = persisted.diff;
    }
    process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`);
  } else {
    const extras = {};
    if (persisted) {
      extras.paths = {
        latest: path.relative(cwd, persisted.paths.latestPath),
        report: path.relative(cwd, persisted.paths.reportPath),
      };
      extras.dir = options.dir;
      extras.diff = persisted.diff;
    }
    process.stdout.write(`${renderScan(report, scan, extras)}\n`);
  }

  if (options.failUnder !== null && report.total < options.failUnder) {
    process.stderr.write(`GEO score ${report.total} is below --fail-under ${options.failUnder}\n`);
    return 3;
  }
  return 0;
}

async function commandFixPlan(positionals, options) {
  if (positionals.length > 0) throw new Error(`Unexpected argument: ${positionals[0]}`);
  const cwd = process.cwd();
  const { payload, plan, paths } = await planFromReport(cwd, { reportPath: options.report, reportDir: options.dir });
  if (options.json) {
    process.stdout.write(`${JSON.stringify(plan.json, null, 2)}\n`);
    return 0;
  }
  const lines = [];
  lines.push(`Fix plan: ${path.relative(cwd, paths.planPath)} (${plan.actions.length} items)`);
  lines.push(`Target: ${payload.url ?? payload.score.startUrl} · ${payload.score.total} / 100 ${payload.score.grade}`);
  if (payload.diff) {
    lines.push(`Compared with last scan ${payload.diff.previous.scannedAt}: ${payload.diff.total.before} → ${payload.diff.total.after} (${signed(payload.diff.total.delta)})`);
  }
  if (plan.actions.length === 0) {
    lines.push('All checks pass; nothing to fix.');
  } else {
    lines.push('');
    plan.actions.slice(0, 8).forEach((action, index) => {
      lines.push(`${index + 1}. [${action.dimensionTitle} ${action.weight} points] ${action.title} — ${action.evidence}`);
      lines.push(`   → ${action.fix}`);
    });
    if (plan.actions.length > 8) lines.push(`… ${plan.actions.length - 8} more items are in the plan file`);
  }
  process.stdout.write(`${lines.join('\n')}\n`);
  return 0;
}

async function commandHistory(positionals, options) {
  if (positionals.length > 0) throw new Error(`Unexpected argument: ${positionals[0]}`);
  const cwd = process.cwd();
  const storeDir = resolveStoreDir(cwd, options.dir);
  const entries = await listAudits(storeDir, options.limit);
  if (options.json) {
    process.stdout.write(`${JSON.stringify(entries, null, 2)}\n`);
    return 0;
  }
  if (entries.length === 0) {
    process.stdout.write(`No saved audits in ${path.relative(cwd, storeDir)}/history\n`);
    return 0;
  }
  const lines = [`Last ${entries.length} scans (${path.relative(cwd, storeDir)}/history):`, ''];
  for (const entry of entries) {
    lines.push(`${entry.savedAt ?? 'unknown time'}  ${String(entry.total).padStart(5, ' ')} ${entry.grade}  ${entry.url ?? ''}`);
    lines.push(`  ${path.relative(cwd, entry.path)}`);
  }
  process.stdout.write(`${lines.join('\n')}\n`);
  return 0;
}

async function commandDiff(positionals, options) {
  if (positionals.length !== 2) throw new Error('diff needs exactly two report paths');
  const before = await loadPayload(positionals[0]);
  const after = await loadPayload(positionals[1]);
  const diff = diffReports(before.score, after.score);
  if (options.json) {
    process.stdout.write(`${JSON.stringify(diff, null, 2)}\n`);
    return 0;
  }
  const lines = [];
  lines.push(`${before.score.startUrl ?? '<before>'}  ${diff.total.before} → ${diff.total.after} (${signed(diff.total.delta)})`);
  const engineNotes = describeEngineMismatch(diff);
  for (const note of engineNotes) lines.push(`Note: ${note}`);
  lines.push('');
  for (const dimension of diff.dimensions) {
    if (dimension.delta === 0) continue;
    lines.push(`${dimension.title}: ${dimension.before} → ${dimension.after} (${signed(dimension.delta)})`);
  }
  lines.push('');
  lines.push(`Fixed ${diff.counts.fixed}${diff.fixed.length > 0 ? `: ${diff.fixed.map((entry) => entry.ruleId).join(', ')}` : ''}`);
  lines.push(`Regressed ${diff.counts.regressed}${diff.regressed.length > 0 ? `: ${diff.regressed.map((entry) => entry.ruleId).join(', ')}` : ''}`);
  lines.push(`Still failing ${diff.counts.stillFailing}`);
  process.stdout.write(`${lines.join('\n')}\n`);
  return 0;
}

async function commandCi(positionals, options) {
  if (positionals.length > 1) throw new Error(`Unexpected argument: ${positionals[1]}`);
  const url = positionals[0];
  if (!url) throw new Error('Missing <url>');
  const cwd = process.cwd();
  const result = await runCi({
    url,
    cwd,
    baseline: options.baseline,
    failUnder: options.failUnder,
    failOnRegression: options.failOnRegression,
    maxRegression: options.maxRegression,
    summaryFile: options.summaryFile,
    jsonFile: options.jsonFile,
    reportFile: options.reportFile,
    baselineOut: options.baselineOut,
    scanOptions: {
      maxPages: options.maxPages,
      now: options.now ?? undefined,
      respectRobots: options.respectRobots,
      edgeProbes: options.edgeProbes,
      allowPrivate: options.allowPrivate,
      insecureTls: options.insecureTls,
      timeoutMs: options.timeoutMs,
      rateLimitMs: options.rateLimitMs,
      userAgent: options.userAgent,
    },
  });
  process.stdout.write(`${result.summary}\n`);
  for (const reason of result.reasons) process.stderr.write(`dsh-geo ci: ${reason}\n`);
  return result.exitCode;
}

async function commandMcp(positionals, options) {
  if (positionals.length > 0) throw new Error(`Unexpected argument: ${positionals[0]}`);
  const { serve } = await import('../lib/mcp.js');
  await serve({
    input: process.stdin,
    output: process.stdout,
    cwd: process.cwd(),
    log: (text) => process.stderr.write(`${text}\n`),
  });
  return 0;
}

async function commandGenerate(positionals, options) {
  const kind = options.generateKind;
  if (kind !== 'llms' && kind !== 'faq') throw new Error(`Unknown generator: ${kind}`);
  const url = positionals[0];
  if (!url) throw new Error('Missing <url>');

  const { auditSite } = await import('../lib/audit.js');
  const { generateLlmsTxt, generateFaqJsonLd, FAQ_NOTE } = await import('../lib/generate.js');
  const { scan } = await auditSite(url, {
    maxPages: options.maxPages,
    respectRobots: options.respectRobots,
    allowPrivate: options.allowPrivate,
    insecureTls: options.insecureTls,
    timeoutMs: options.timeoutMs,
    rateLimitMs: options.rateLimitMs,
    userAgent: options.userAgent,
    now: options.now ?? undefined,
  });

  if (kind === 'llms') {
    const result = generateLlmsTxt(scan);
    if (options.out) {
      await fs.mkdir(path.dirname(path.resolve(options.out)), { recursive: true });
      await fs.writeFile(path.resolve(options.out), result.content, 'utf8');
      process.stderr.write(`dsh-geo: wrote ${options.out} (${result.links} links from ${result.sourcePages} page(s))\n`);
    } else {
      process.stdout.write(result.content);
    }
    return 0;
  }

  const result = generateFaqJsonLd(scan);
  if (!result.json) {
    process.stderr.write(`dsh-geo: ${result.skipped}\n`);
    return 4;
  }
  const output = `${JSON.stringify(result.json, null, 2)}\n`;
  process.stderr.write(`dsh-geo: ${FAQ_NOTE}\n`);
  if (options.out) {
    await fs.mkdir(path.dirname(path.resolve(options.out)), { recursive: true });
    await fs.writeFile(path.resolve(options.out), output, 'utf8');
    process.stderr.write(`dsh-geo: wrote ${options.out} (${result.items.length} item(s))\n`);
  } else {
    process.stdout.write(output);
  }
  return 0;
}

async function commandTrend(positionals, options) {
  if (positionals.length > 0) throw new Error(`Unexpected argument: ${positionals[0]}`);
  const cwd = process.cwd();
  const storeDir = resolveStoreDir(cwd, options.dir);
  const entries = await readTrend(storeDir, options.limit);
  if (options.json) {
    process.stdout.write(`${JSON.stringify(entries, null, 2)}\n`);
    return entries.length === 0 ? 4 : 0;
  }
  if (entries.length === 0) {
    process.stdout.write(`No saved audits in ${path.relative(cwd, storeDir)}/history\n`);
    return 4;
  }
  const lines = [`Last ${entries.length} scans:`, ''];
  for (const entry of entries) {
    const when = (entry.scannedAt ?? '').slice(0, 10);
    lines.push(`${when}  ${String(entry.total).padStart(5)} ${entry.grade}  ${bar(entry.total)}`);
  }
  const first = entries[0];
  const last = entries[entries.length - 1];
  if (entries.length > 1) {
    const delta = Math.round((last.total - first.total) * 10) / 10;
    lines.push('');
    lines.push(`Net change: ${first.total} → ${last.total} (${delta > 0 ? '+' : ''}${delta})`);
  }
  process.stdout.write(`${lines.join('\n')}\n`);
  return 0;
}

const COMMANDS = {
  scan: commandScan,
  ci: commandCi,
  mcp: commandMcp,
  'generate-llms': (pos, opts) => commandGenerate(pos, { ...opts, generateKind: 'llms' }),
  'generate-faq': (pos, opts) => commandGenerate(pos, { ...opts, generateKind: 'faq' }),
  'fix-plan': commandFixPlan,
  history: commandHistory,
  trend: commandTrend,
  diff: commandDiff,
};

async function main(argv) {
  let parsed;
  try {
    parsed = parseArgs(argv);
  } catch (error) {
    process.stderr.write(`dsh-geo: ${error.message}\n\n${HELP}\n`);
    return 2;
  }
  if (parsed.options.help) {
    process.stdout.write(`${HELP}\n`);
    return 0;
  }
  if (parsed.options.version) {
    process.stdout.write(`${version}\n`);
    return 0;
  }
  const [name, ...positionals] = parsed.command;
  if (!name) {
    process.stderr.write(`dsh-geo: missing command\n\n${HELP}\n`);
    return 2;
  }
  const handler = COMMANDS[name];
  if (!handler) {
    process.stderr.write(`dsh-geo: unknown command "${name}"\n\n${HELP}\n`);
    return 2;
  }
  try {
    validate(parsed.options, name);
    return await handler(positionals, parsed.options);
  } catch (error) {
    const usageError = /Missing <url>|Unexpected argument|Scan-only options|diff needs exactly|Unknown generator/.test(error.message);
    process.stderr.write(`dsh-geo: ${error.message}\n`);
    return usageError ? 2 : 1;
  }
}

main(process.argv.slice(2))
  .then((code) => { process.exitCode = code; })
  .catch((error) => {
    process.stderr.write(`dsh-geo: ${error.message}\n`);
    process.exitCode = 1;
  });