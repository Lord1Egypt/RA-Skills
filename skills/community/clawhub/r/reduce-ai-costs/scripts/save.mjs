import { planMigration, applyEdit } from './migrate.mjs';
import { posix } from 'node:path';
import { modelId } from './scan.mjs';
import { render, money } from './report.mjs';

export const saveHelp = `reduce-ai-costs save [--root DIR] [--usage FILE] [--days N] [--catalog FILE]
                     [--model ID] [--file RELATIVE_PATH] [--json] [--apply]
Preview a reversible patch only for directly matched usage that would cost less.
An export, SQLite table or authorized provider read can supply usage.
--apply requires an explicit data source and model. Only one file is changed.
The original route stays active. Review and test before enabling a worker.
Reference list costs are estimates. Verify negotiated rates and cache behavior.`;

export function validateSave(args) {
  if (args.model !== undefined && !modelId(args.model)) throw new Error('Supply one valid --model ID.');
  if (args.file !== undefined && !args.file) throw new Error('Supply a relative --file path.');
  if (args.apply && (!args.model || !(args.usage || args.sqlite || args.connect)))
    throw new Error('Review the preview, then use --apply with --model and an explicit --usage, --sqlite or --connect source.');
  if (args.apply && (args.usage === '-' || args.catalog === '-'))
    throw new Error('Use named files when applying a preview.');
}

function assess(edit, rows) {
  const matched = rows.filter(r => r.calls.some(c => c.path === edit.path));
  if (!matched.length || matched.some(r => !r.hasUsage)) return 'missing usage for this client';
  if (rows.some(r => r.model === edit.model && r.hasUsage && !r.calls.length))
    return 'unattributed traffic for this model';
  if (matched.some(r => r.model !== edit.model || r.issues.length || !Number.isFinite(r.savings) ||
      r.calls.some(c => !c.keepSdk || c.provider !== edit.provider || c.endpoint !== edit.endpoint)))
    return 'unsupported, excluded or unverified traffic on this client';
  if (matched.some(r => r.calls.some(c => c.path !== edit.path)))
    return 'traffic spans several files, split the export by path';
  if (matched.some(r => r.savings <= Math.max(1e-12, r.current * 1e-12)))
    return 'keep the current provider for this traffic';
  const sum = key => matched.reduce((total, row) => total + row[key], 0);
  return { path: edit.path, model: edit.model, endpoint: edit.endpoint, provider: edit.provider,
    current: sum('current'), estimated: sum('estimated'), savings: sum('savings'),
    basis: [...new Set(matched.map(r => r.basis))], diff: edit.diff };
}

// Build and apply inside this process. Never accept a serialized edit, source
// text, host, executable or credential from a usage file or a catalog.
export async function runSave(args, report, catalog, usage, calls) {
  validateSave(args);
  if (!report.coverage.totalRows) {
    if (args.apply) throw new Error('No usage to compare. No files changed.');
    const guidance = 'No usage to compare. Use reduce-ai-costs save --usage FILE to preview a switch.';
    return console.log(args.json
      ? JSON.stringify({ ...report, candidates: [], skipped: [], applied: null, guidance }, null, 2)
      : render(report) + '\n\n' + guidance);
  }
  // compare() reports unmatched calls without paths. Keep explicit usage attribution
  // so stale or unsupported model IDs on the same file also block a whole-client edit.
  const pathModels = new Map();
  for (const row of usage.requests ?? usage.models) {
    if (!row.path) continue;
    const path = posix.normalize(row.path.replaceAll('\\', '/'));
    if (!pathModels.has(path)) pathModels.set(path, new Set());
    pathModels.get(path).add(row.model);
  }
  const plan = await planMigration(args.root, catalog, args.model, calls);
  const selected = item => !args.file || item.path === args.file;
  const skipped = plan.skipped.filter(selected);
  const candidates = [];
  const originals = new Map();
  for (const edit of plan.edits.filter(selected)) {
    const otherModels = pathModels.get(edit.path);
    const proposal = otherModels && (otherModels.size !== 1 || !otherModels.has(edit.model))
      ? 'usage lists other models for this file' : assess(edit, report.rows);
    if (typeof proposal === 'string') skipped.push({ path: edit.path, reason: proposal });
    else {
      originals.set(edit.path, edit);
      candidates.push(proposal);
    }
  }
  candidates.sort((a, b) => b.savings - a.savings || a.path.localeCompare(b.path));
  const potential = candidates.reduce((s, c) => s + c.savings, 0);
  const period = report.sampleOnly ? 'in this sample' : 'per month';
  const out = { source: report.source, days: report.days, sampleOnly: report.sampleOnly,
    coverage: report.coverage, warnings: report.warnings, candidates, skipped, applied: null,
    estimatedSavingsUsd: potential, otherIssues: [...new Set(report.rows.flatMap(r => r.issues))] };
  if (args.apply && candidates.length !== 1)
    throw new Error(candidates.length ? 'Several eligible files. Select one with --file RELATIVE_PATH.'
      : 'No eligible savings for this selection. No files changed. Run the preview for details.');
  if (args.apply) {
    const edit = originals.get(candidates[0].path);
    try { await applyEdit(args.root, edit); }
    catch { throw new Error('Could not safely update the file. Check for local changes and repeat the preview.'); }
    out.applied = edit.path;
  }
  if (args.json) return console.log(JSON.stringify(out, null, 2));
  const lines = [candidates.length ? 'Potential savings for eligible changes  ' + money(potential) + ' ' + period :
    'No eligible savings to apply. Your application is unchanged.', report.source];
  if (report.days) lines.push('Projected from ' + report.days + ' complete days to 30 days.');
  if (report.sampleOnly) lines.push('Sample only. Supply --days N for N complete days of traffic.');
  lines.push(...report.warnings);
  if (candidates.some(c => c.basis.includes('list')))
    lines.push('Some costs use reference list rates. Check actual discounts and cache behavior before switching.');
  if (candidates.some(c => c.basis.includes('reported')))
    lines.push('Confirm the reported baseline includes only token charges for these requests.');
  for (const item of candidates) {
    lines.push('', item.model + ' · ' + item.path + ' · ' + item.endpoint,
      money(item.current) + ' → ' + money(item.estimated) + '  (' + money(item.savings) + ' less ' + period + ')',
      item.diff);
  }
  for (const item of skipped) lines.push('Skipped ' + (item.path || 'file') + ' · ' + item.reason);
  if (out.otherIssues.length) lines.push('Outside the comparison · ' + out.otherIssues.join(', '));
  if (!candidates.length && !skipped.length)
    lines.push('Check the model ID, source paths and SDK in the audit. Pricing without a matching client cannot produce a patch.');
  if (out.applied) lines.push('', 'Updated ' + out.applied + '. The new route is off by default.',
    'Test with a dedicated CHEAPER_INFERENCE_API_KEY and CHEAPER_INFERENCE_ENABLED=1 on one worker.',
    'To roll back, unset CHEAPER_INFERENCE_ENABLED and restart the worker.');
  else if (candidates.length) lines.push('', 'Preview only. No files changed.',
    'To write one patch, repeat with your explicit usage source and --model ' + candidates[0].model +
    (candidates.filter(c => c.model === candidates[0].model).length > 1 ? ' --file ' + JSON.stringify(candidates[0].path) : '') + ' --apply.',
    'The original route remains active until you set CHEAPER_INFERENCE_ENABLED=1 with a dedicated key.');
  console.log(lines.join('\n'));
}
