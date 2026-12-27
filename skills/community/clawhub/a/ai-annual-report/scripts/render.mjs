#!/usr/bin/env node
// Compiles report_data.json + optional insights.json + resources/template.html
// into a single, 100% offline, self-contained interactive HTML annual report.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { stripForbidden } from './sanitizer.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_TEMPLATE = path.resolve(__dirname, '..', 'resources', 'template.html');

function parseArgs(argv) {
  const args = { data: '', insights: '', template: DEFAULT_TEMPLATE, out: './ai-annual-report.html' };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    const v = argv[i + 1];
    if (k === '--data' && v) { args.data = v; i++; }
    else if (k === '--insights' && v) { args.insights = v; i++; }
    else if (k === '--template' && v) { args.template = v; i++; }
    else if (k === '--out' && v) { args.out = v; i++; }
  }
  return args;
}

function mergeInsightsIntoView(view, insights) {
  if (!view || !insights) return;
  const viewIns = insights.views?.[view.id] || {};
  const taskIns = insights.tasks || {};

  // Persona
  const persona = viewIns.persona || insights.persona;
  if (persona) {
    view.persona = {
      ...view.persona,
      ...persona,
      safeTitle: stripForbidden(persona.safeTitle || view.persona.safeTitle),
      safeSubtitle: stripForbidden(persona.safeSubtitle || view.persona.safeSubtitle),
      safeQuote: stripForbidden(persona.safeQuote || view.persona.safeQuote),
    };
  }

  // Task summaries & safe overrides
  for (const t of view.topTasks || []) {
    const ov = taskIns[t.shortId] || taskIns[t.id] || taskIns[t.id?.slice(0, 8)];
    if (!ov) continue;
    if (ov.displayTitle) t.title = ov.displayTitle;
    if (ov.summary) t.rawSummary = ov.summary;
    if (ov.safeTitle) t.safeTitle = stripForbidden(ov.safeTitle);
    if (ov.safeSummary) t.safeSummary = stripForbidden(ov.safeSummary);
    if (ov.safePath) t.safePath = stripForbidden(ov.safePath);
    if (ov.icon) t.icon = ov.icon;
  }

  // Deep-dive insights override
  const ddIns = viewIns.topProjectDeepDive;
  if (ddIns && view.topProjectDeepDive) {
    if (ddIns.takeaway) view.topProjectDeepDive.takeaway = ddIns.takeaway;
    if (ddIns.safeTakeaway) view.topProjectDeepDive.safeTakeaway = stripForbidden(ddIns.safeTakeaway);
    if (ddIns.summary) view.topProjectDeepDive.project.summary = ddIns.summary;
    if (ddIns.safeSummary) view.topProjectDeepDive.project.safeSummary = stripForbidden(ddIns.safeSummary);
  }

  // Sync safe titles into peakDay & burnRate & milestones if overridden
  const byShortId = new Map((view.topTasks || []).map((t) => [t.shortId, t]));
  const byId = new Map((view.topTasks || []).map((t) => [t.id, t]));
  for (const pd of [view.peakDay, view.peakDayNet]) {
    if (!pd) continue;
    for (const b of pd.breakdown || []) {
      const ref = byShortId.get(b.shortId) || byId.get(b.shortId?.replace(/^project:/, ''));
      if (ref) {
        b.title = ref.title;
        b.safeTitle = ref.safeTitle;
      }
    }
  }
  for (const k of ['peak1MinTot', 'peak5MinTot', 'peak1MinNet', 'peak5MinNet']) {
    const br = view.burnRate?.[k];
    if (!br) continue;
    const ref = byShortId.get(br.shortId) || byId.get(br.shortId?.replace(/^project:/, ''));
    if (ref) {
      br.taskTitle = ref.title;
      br.taskSafeTitle = ref.safeTitle;
    }
  }
  if (view.milestones?.maxStepsTask) {
    const ref = (view.topTasks || []).find((t) => t.steps === view.milestones.maxStepsTask.steps && t.platform === view.milestones.maxStepsTask.platform);
    if (ref) {
      view.milestones.maxStepsTask.title = ref.title;
      view.milestones.maxStepsTask.safeTitle = ref.safeTitle;
    }
  }
  if (view.milestones?.maxSubagentsTask) {
    const ref = (view.topTasks || []).find((t) => t.subagents === view.milestones.maxSubagentsTask.subagents && t.platform === view.milestones.maxSubagentsTask.platform);
    if (ref) {
      view.milestones.maxSubagentsTask.title = ref.title;
      view.milestones.maxSubagentsTask.safeTitle = ref.safeTitle;
    }
  }
  if (view.costReport?.topCostProjects) {
    for (const cp of view.costReport.topCostProjects) {
      const ref = byShortId.get(cp.shortId) || byId.get(cp.id);
      if (ref) {
        cp.title = ref.title;
        cp.safeTitle = ref.safeTitle;
      }
    }
    if (view.costReport.topCostProject) {
      view.costReport.topCostProject = view.costReport.topCostProjects[0] || view.costReport.topCostProject;
    }
  }

  // Burn rate notes
  const brNotes = viewIns.burnRateNotes || insights.burnRateNotes;
  if (brNotes) {
    if (brNotes.totNote) view.burnRate.totNote = brNotes.totNote;
    if (brNotes.safeTotNote) view.burnRate.safeTotNote = stripForbidden(brNotes.safeTotNote);
    if (brNotes.netNote) view.burnRate.netNote = brNotes.netNote;
    if (brNotes.safeNetNote) view.burnRate.safeNetNote = stripForbidden(brNotes.safeNetNote);
  }

  // Timeline notes
  const tlNotes = viewIns.timelineNotes || insights.timelineNotes || {};
  for (const item of view.timeline || []) {
    const ov = tlNotes[item.ym];
    if (!ov) continue;
    if (ov.theme) item.theme = ov.theme;
    if (ov.safeTheme) item.safeTheme = stripForbidden(ov.safeTheme);
    if (ov.note) item.note = ov.note;
    if (ov.safeNote) item.safeNote = stripForbidden(ov.safeNote);
  }
}

function safeJsonForHtml(obj) {
  return JSON.stringify(obj)
    .replace(/</g, '\\u003c')
    .replace(/>/g, '\\u003e')
    .replace(/\u2028/g, '\\u2028')
    .replace(/\u2029/g, '\\u2029');
}

function main() {
  const opts = parseArgs(process.argv);
  if (!opts.data) {
    console.error('Usage: node render.mjs --data <report_data.json> [--insights <insights.json>] --out <report.html>');
    process.exit(1);
  }
  const data = JSON.parse(fs.readFileSync(path.resolve(opts.data), 'utf8'));
  if (opts.insights && fs.existsSync(path.resolve(opts.insights))) {
    const insights = JSON.parse(fs.readFileSync(path.resolve(opts.insights), 'utf8'));
    for (const view of Object.values(data.views || {})) {
      mergeInsightsIntoView(view, insights);
    }
  }
  const tpl = fs.readFileSync(path.resolve(opts.template), 'utf8');
  const marker = '/*__REPORT_DATA_PLACEHOLDER__*/null';
  if (!tpl.includes(marker)) {
    throw new Error('Template missing data placeholder marker.');
  }
  const html = tpl.replace(marker, () => safeJsonForHtml(data));
  const outPath = path.resolve(opts.out);
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, html, 'utf8');
  console.log(`Rendered single-file HTML report: ${outPath} (${(Buffer.byteLength(html, 'utf8') / 1024).toFixed(1)} KB)`);
}

main();
