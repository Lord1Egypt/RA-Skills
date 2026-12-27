#!/usr/bin/env node
// Cross-platform AI Coding Agent Annual Report collector.
// Zero dependencies (Node 18+; Node 22.15+/26+ for native .jsonl.zst Codex decompression).
// Auto-detects Antigravity, Codex, and Claude Code logs on the local machine.

import fs from 'node:fs';
import path from 'node:path';
import {
  inferCategory,
  getCategoryMeta,
  sanitizeTitle,
  sanitizeSummary,
  sanitizePath,
  formatModelName,
  getModelPricing,
  estimatePricing,
  stripForbidden,
} from './sanitizer.mjs';
import { collectAntigravity } from './adapters/antigravity.mjs';
import { collectCodex } from './adapters/codex.mjs';
import { collectWorkBuddy } from './adapters/workbuddy.mjs';
import { collectClaudeCode } from './adapters/claude-code.mjs';

const PLATFORM_META = {
  all: { name: '全平台汇总', badge: 'All Agents', icon: '🌐', color: '#8b5cf6' },
  antigravity: { name: 'Antigravity', badge: 'Antigravity', icon: '🚀', color: '#06b6d4' },
  codex: { name: 'Codex', badge: 'Codex', icon: '⚡', color: '#8b5cf6' },
  workbuddy: { name: 'WorkBuddy', badge: 'WorkBuddy', icon: '🤝', color: '#bb9558' },
  'claude-code': { name: 'Claude Code', badge: 'Claude Code', icon: '🧠', color: '#f59e0b' },
};

const TOOL_LABELS = {
  terminal: { label: '终端命令', icon: '⌨️' },
  read: { label: '阅读与检索', icon: '📖' },
  edit: { label: '代码编辑', icon: '✏️' },
  write: { label: '文件创作', icon: '📝' },
  mcp: { label: 'MCP 工具', icon: '🔌' },
  search: { label: '网页检索', icon: '🔍' },
  browser: { label: '浏览器操控', icon: '🌐' },
  subagent: { label: '子 Agent 协同', icon: '🤝' },
  other: { label: '规划与控制', icon: '⚡' },
};

function parseArgs(argv) {
  const args = {
    year: String(new Date().getFullYear()),
    platforms: 'all',
    since: '',
    until: '',
    tzOffset: -new Date().getTimezoneOffset(), // minutes east of UTC (e.g., 480 for UTC+8)
    projectMap: '',
    out: './report_data.json',
  };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    const v = argv[i + 1];
    if (k === '--year' && v) { args.year = v; i++; }
    else if (k === '--platforms' && v) { args.platforms = v; i++; }
    else if (k === '--since' && v) { args.since = v; i++; }
    else if (k === '--until' && v) { args.until = v; i++; }
    else if (k === '--tz-offset' && v) { args.tzOffset = Number(v); i++; }
    else if (k === '--project-map' && v) { args.projectMap = v; i++; }
    else if (k === '--out' && v) { args.out = v; i++; }
  }
  return args;
}

function buildProjectLookup(projectMap) {
  const entries = [];
  for (const group of projectMap?.projects || []) {
    if (!group?.id) continue;
    for (const ws of group.workstreams || []) {
      for (const m of ws.members || []) {
        entries.push({ pattern: String(m), group, workstream: ws });
      }
    }
  }
  // Longer prefix matches win
  entries.sort((a, b) => b.pattern.length - a.pattern.length);
  return (taskKey) => {
    for (const e of entries) {
      if (taskKey === e.pattern || taskKey.startsWith(e.pattern)) return e;
    }
    return null;
  };
}

function toLocalParts(isoOrMs, tzOffsetMin) {
  const ms = typeof isoOrMs === 'number' ? isoOrMs : new Date(isoOrMs).getTime();
  if (isNaN(ms)) return null;
  const shifted = new Date(ms + tzOffsetMin * 60 * 1000);
  const iso = shifted.toISOString();
  const dow = shifted.getUTCDay(); // 0=Sun..6=Sat
  return {
    ms,
    year: iso.slice(0, 4),
    ym: iso.slice(0, 7),
    ymd: iso.slice(0, 10),
    hms: iso.slice(0, 19).replace('T', ' '),
    hm: iso.slice(0, 16).replace('T', ' '),
    hour: shifted.getUTCHours(),
    monIdx: (dow + 6) % 7, // 0=Mon..6=Sun
  };
}

function formatTzLabel(offsetMin) {
  const sign = offsetMin >= 0 ? '+' : '-';
  const abs = Math.abs(offsetMin);
  const h = Math.floor(abs / 60);
  const m = abs % 60;
  return `UTC${sign}${h}${m ? ':' + String(m).padStart(2, '0') : ''}`;
}

function inDateRange(loc, opts) {
  if (!loc) return false;
  if (opts.since && loc.ymd < opts.since) return false;
  if (opts.until && loc.ymd > opts.until) return false;
  if (!opts.since && !opts.until && opts.year !== 'all' && loc.year !== opts.year) return false;
  return true;
}

function buildPeakWindow(sortedEvents, winMs, metric, taskInfoMap, tzOffsetMin) {
  if (!sortedEvents.length) return null;
  let l = 0;
  let sumTot = 0, sumNet = 0, sumOut = 0, sumCtx = 0;
  let best = null;
  for (let r = 0; r < sortedEvents.length; r++) {
    const e = sortedEvents[r];
    sumTot += e.tot;
    sumNet += e.net;
    sumOut += e.out;
    sumCtx += e.inp + e.cr;
    while (e.ms - sortedEvents[l].ms > winMs) {
      const ev = sortedEvents[l];
      sumTot -= ev.tot;
      sumNet -= ev.net;
      sumOut -= ev.out;
      sumCtx -= ev.inp + ev.cr;
      l++;
    }
    const val = metric === 'net' ? sumNet : sumTot;
    if (!best || val > best.val) {
      const contrib = new Map();
      for (let k = l; k <= r; k++) {
        const key = sortedEvents[k].projectKey || sortedEvents[k].taskKey || `${sortedEvents[k].platform}:${sortedEvents[k].rootId}`;
        contrib.set(key, (contrib.get(key) || 0) + (metric === 'net' ? sortedEvents[k].net : sortedEvents[k].tot));
      }
      const topKey = [...contrib.entries()].sort((a, b) => b[1] - a[1])[0][0];
      const info = taskInfoMap.get(topKey) || {};
      best = {
        val,
        startMs: sortedEvents[l].ms,
        endMs: sortedEvents[r].ms,
        tot: sumTot,
        net: sumNet,
        out: sumOut,
        steps: r - l + 1,
        avgContextK: +(sumCtx / (r - l + 1) / 1000).toFixed(1),
        taskKey: topKey,
        shortId: info.shortId || '',
        platform: info.platform || sortedEvents[r].platform,
        taskTitle: info.title || '任务',
        taskSafeTitle: info.safeTitle || '核心任务',
      };
    }
  }
  const mins = winMs / 60000;
  const secs = winMs / 1000;
  const startLoc = toLocalParts(best.startMs, tzOffsetMin);
  const endLoc = toLocalParts(best.endMs, tzOffsetMin);
  return {
    windowMin: mins,
    start: startLoc.hms,
    end: endLoc.hms,
    startDate: startLoc.ymd,
    startMonth: startLoc.ym,
    tot: best.tot,
    net: best.net,
    out: best.out,
    steps: best.steps,
    avgContextK: best.avgContextK,
    ratePerMin: Math.round(best.val / mins),
    ratePerSec: Math.round(best.val / secs),
    shortId: best.shortId,
    platform: best.platform,
    taskTitle: best.taskTitle,
    taskSafeTitle: best.taskSafeTitle,
  };
}

function buildView(viewId, adapters, opts, projectMap = null) {
  const tzOffsetMin = opts.tzOffset;
  const tzLabel = formatTzLabel(tzOffsetMin);
  const yearLabel = opts.since || opts.until
    ? `${opts.since || '起'} ~ ${opts.until || '今'}`
    : opts.year === 'all'
    ? '全历史'
    : opts.year;

  const lookupProject = buildProjectLookup(projectMap);

  // Merge tasks, events, conversations, tools, errors from included adapters
  const taskMap = new Map();
  const events = [];
  const allConvs = [];
  const tools = new Map();
  const mergedTaskTools = new Map();
  let totalErrors = 0;
  const errorBreakdown = { network: 0, command: 0, other: 0 };
  let totalSubagents = 0;

  for (const ad of adapters) {
    for (const [id, t] of ad.tasks.entries()) {
      taskMap.set(`${ad.platform}:${id}`, t);
    }
    for (const ev of ad.events) {
      const loc = toLocalParts(ev.ts, tzOffsetMin);
      if (inDateRange(loc, opts)) {
        const rawTaskKey = `${ev.platform}:${ev.rootId}`;
        const match = lookupProject(rawTaskKey);
        const projectKey = match ? `project:${match.group.id}` : rawTaskKey;
        events.push({
          ...ev,
          ...loc,
          rawTaskKey,
          taskKey: projectKey,
          projectKey,
          projectGroup: match ? match.group : null,
          workstream: match ? match.workstream : null,
        });
      }
    }
    if (ad.taskTools) {
      for (const [rootId, toolMap] of ad.taskTools.entries()) {
        const rawTaskKey = `${ad.platform}:${rootId}`;
        const match = lookupProject(rawTaskKey);
        const destKey = match ? `project:${match.group.id}` : rawTaskKey;
        let dest = mergedTaskTools.get(destKey);
        if (!dest) { dest = new Map(); mergedTaskTools.set(destKey, dest); }
        for (const [k, cnt] of toolMap.entries()) {
          dest.set(k, (dest.get(k) || 0) + cnt);
        }
      }
    }
    for (const c of ad.allConversations) {
      const loc = c.createdAt ? toLocalParts(c.createdAt, tzOffsetMin) : null;
      if (!loc || inDateRange(loc, opts)) {
        allConvs.push({ ...c, ym: loc?.ym || '', ymd: loc?.ymd || '' });
      }
    }
    for (const [k, v] of ad.tools.entries()) {
      tools.set(k, (tools.get(k) || 0) + v);
    }
    totalErrors += ad.errorCount || 0;
    errorBreakdown.network += ad.errorBreakdown?.network || 0;
    errorBreakdown.command += ad.errorBreakdown?.command || 0;
    errorBreakdown.other += ad.errorBreakdown?.other || 0;
    totalSubagents += ad.subagentIds?.size || 0;
  }

  events.sort((a, b) => a.ms - b.ms);

  // Aggregate per-task stats first to build stable safe titles
  const taskStats = new Map();
  const projectWorkstreamCost = new Map();
  const projectModelCost = new Map();
  const projectDayCost = new Map();
  let tot = 0, inp = 0, cr = 0, out = 0, net = 0;
  let estCost = 0, estNoCache = 0;
  let minTokMs = Infinity, maxTokMs = 0;
  const byPlatform = new Map();

  for (const ev of events) {
    tot += ev.tot; inp += ev.inp; cr += ev.cr; out += ev.out; net += ev.net;
    if (ev.ms < minTokMs) minTokMs = ev.ms;
    if (ev.ms > maxTokMs) maxTokMs = ev.ms;

    const price = estimatePricing(ev.model, ev.inp, ev.cr, ev.out, ev.platform);
    estCost += price.actual;
    estNoCache += price.noCache;

    // Track per-project internal cost breakdowns
    if (ev.projectGroup && ev.workstream) {
      let wsM = projectWorkstreamCost.get(ev.projectKey);
      if (!wsM) { wsM = new Map(); projectWorkstreamCost.set(ev.projectKey, wsM); }
      const wl = ev.workstream.label;
      const wa = wsM.get(wl) || { label: wl, safeLabel: stripForbidden(ev.workstream.safeLabel || wl), tot: 0, net: 0, steps: 0, costActual: 0, costNoCache: 0 };
      wa.tot += ev.tot; wa.net += ev.net; wa.steps++; wa.costActual += price.actual; wa.costNoCache += price.noCache;
      wsM.set(wl, wa);
    }
    {
      let pmM = projectModelCost.get(ev.projectKey);
      if (!pmM) { pmM = new Map(); projectModelCost.set(ev.projectKey, pmM); }
      const mi = formatModelName(ev.model, ev.platform);
      const mk = `${ev.platform}|${ev.model}`;
      const ma = pmM.get(mk) || { label: mi.displayName, safeLabel: mi.displayName, platform: ev.platform, tot: 0, steps: 0, costActual: 0, costNoCache: 0 };
      ma.tot += ev.tot; ma.steps++; ma.costActual += price.actual; ma.costNoCache += price.noCache;
      pmM.set(mk, ma);
    }
    {
      let pdM = projectDayCost.get(ev.projectKey);
      if (!pdM) { pdM = new Map(); projectDayCost.set(ev.projectKey, pdM); }
      const da = pdM.get(ev.ymd) || { ymd: ev.ymd, ym: ev.ym, tot: 0, steps: 0, costActual: 0 };
      da.tot += ev.tot; da.steps++; da.costActual += price.actual;
      pdM.set(ev.ymd, da);
    }

    const pAcc = byPlatform.get(ev.platform) || {
      id: ev.platform,
      name: PLATFORM_META[ev.platform]?.name || ev.platform,
      icon: PLATFORM_META[ev.platform]?.icon || '✨',
      color: PLATFORM_META[ev.platform]?.color || '#8b5cf6',
      tot: 0, net: 0, inp: 0, cr: 0, out: 0, steps: 0,
      tasks: new Set(), minMs: Infinity, maxMs: 0,
    };
    pAcc.tot += ev.tot; pAcc.net += ev.net; pAcc.inp += ev.inp; pAcc.cr += ev.cr; pAcc.out += ev.out;
    pAcc.steps++; pAcc.tasks.add(ev.taskKey);
    if (ev.ms < pAcc.minMs) pAcc.minMs = ev.ms;
    if (ev.ms > pAcc.maxMs) pAcc.maxMs = ev.ms;
    byPlatform.set(ev.platform, pAcc);

    const ts = taskStats.get(ev.projectKey) || {
      taskKey: ev.projectKey,
      platform: ev.platform,
      platforms: new Set(),
      memberKeys: new Set(),
      projectGroup: ev.projectGroup || null,
      id: ev.projectGroup ? ev.projectGroup.id : ev.rootId,
      tot: 0, net: 0, inp: 0, cr: 0, out: 0, steps: 0,
      costActual: 0, costNoCache: 0, costSavings: 0,
      minMs: Infinity, maxMs: 0,
    };
    ts.platforms.add(ev.platform);
    ts.memberKeys.add(ev.rawTaskKey);
    ts.tot += ev.tot; ts.net += ev.net; ts.inp += ev.inp; ts.cr += ev.cr; ts.out += ev.out; ts.steps++;
    ts.costActual += price.actual; ts.costNoCache += price.noCache; ts.costSavings += price.savings;
    if (ev.ms < ts.minMs) ts.minMs = ev.ms;
    if (ev.ms > ts.maxMs) ts.maxMs = ev.ms;
    taskStats.set(ev.projectKey, ts);
  }

  // Enrich taskStats sorted by tot descending (assigns stable #01, #02 safe numbers)
  const rankedTasks = [...taskStats.values()].sort((a, b) => b.tot - a.tot);
  const taskInfoMap = new Map();
  const topTasks = rankedTasks.map((ts, idx) => {
    const isMerged = Boolean(ts.projectGroup);
    const platformsArr = [...ts.platforms];
    if (isMerged) {
      const g = ts.projectGroup;
      let subagentSum = 0;
      let firstPath = '';
      for (const mk of ts.memberKeys) {
        const mr = taskMap.get(mk);
        if (mr) {
          subagentSum += mr.subagents?.size || 0;
          if (!firstPath && mr.topPath) firstPath = mr.topPath;
        }
      }
      const effPlatform = platformsArr.length > 1 ? 'multi' : (platformsArr[0] || ts.platform);
      const item = {
        id: g.id,
        taskKey: ts.taskKey,
        shortId: `project:${g.id}`,
        platform: effPlatform,
        platforms: platformsArr,
        platformName: platformsArr.length > 1 ? '跨平台' : (PLATFORM_META[effPlatform]?.name || effPlatform),
        title: g.title,
        safeTitle: stripForbidden(g.safeTitle || `核心项目 #${String(idx + 1).padStart(2, '0')}`),
        category: g.category || '【开发】',
        safeCategory: g.safeCategory || '软件开发',
        icon: g.icon || '💻',
        tags: ['merged', ...platformsArr],
        memberCount: ts.memberKeys.size,
        isMerged: true,
        tot: ts.tot,
        net: ts.net,
        inp: ts.inp,
        cr: ts.cr,
        out: ts.out,
        steps: ts.steps,
        costActual: +ts.costActual.toFixed(2),
        costNoCache: +ts.costNoCache.toFixed(2),
        costSavings: +ts.costSavings.toFixed(2),
        subagents: subagentSum,
        startDate: toLocalParts(ts.minMs, tzOffsetMin)?.ymd || '',
        endDate: toLocalParts(ts.maxMs, tzOffsetMin)?.ymd || '',
        startMonth: toLocalParts(ts.minMs, tzOffsetMin)?.ym || '',
        endMonth: toLocalParts(ts.maxMs, tzOffsetMin)?.ym || '',
        rawSummary: g.summary || '',
        safeSummary: stripForbidden(g.safeSummary || '跨周期持续演进的核心项目。'),
        topPath: firstPath,
        safePath: sanitizePath(firstPath),
        isDeleted: false,
      };
      taskInfoMap.set(ts.taskKey, item);
      return item;
    }

    const raw = taskMap.get(ts.taskKey) || {};
    const title = (raw.title || raw.firstUser?.slice(0, 48) || (raw.isDeleted ? '已删除的历史会话' : `任务 ${ts.id.slice(0, 8)}`)).trim();
    const cat = inferCategory(title, raw.topPath || '', raw.firstUser || '');
    const catMeta = getCategoryMeta(cat);
    const shortId = `${ts.platform}:${ts.id.slice(0, 8)}`;
    const safeTitle = sanitizeTitle(title, cat, idx + 1, raw.rawSummary || raw.firstUser || '');
    const rawSummary = (raw.rawSummary || raw.firstUser || '').replace(/\s+/g, ' ').trim().slice(0, 180);
    const safeSummary = sanitizeSummary(rawSummary, cat, title);
    const safePath = sanitizePath(raw.topPath || '');
    const item = {
      id: ts.id,
      taskKey: ts.taskKey,
      shortId,
      platform: ts.platform,
      platforms: platformsArr,
      platformName: PLATFORM_META[ts.platform]?.name || ts.platform,
      title,
      safeTitle,
      category: catMeta.name,
      safeCategory: catMeta.safeName,
      icon: catMeta.icon,
      tags: raw.tags || [],
      memberCount: 1,
      isMerged: false,
      tot: ts.tot,
      net: ts.net,
      inp: ts.inp,
      cr: ts.cr,
      out: ts.out,
      steps: ts.steps,
      costActual: +ts.costActual.toFixed(2),
      costNoCache: +ts.costNoCache.toFixed(2),
      costSavings: +ts.costSavings.toFixed(2),
      subagents: raw.subagents?.size || 0,
      startDate: toLocalParts(ts.minMs, tzOffsetMin)?.ymd || '',
      endDate: toLocalParts(ts.maxMs, tzOffsetMin)?.ymd || '',
      startMonth: toLocalParts(ts.minMs, tzOffsetMin)?.ym || '',
      endMonth: toLocalParts(ts.maxMs, tzOffsetMin)?.ym || '',
      rawSummary,
      safeSummary,
      topPath: raw.topPath || '',
      safePath,
      isDeleted: Boolean(raw.isDeleted),
    };
    taskInfoMap.set(ts.taskKey, item);
    return item;
  });

  // Categories aggregation
  const catMap = new Map();
  for (const t of topTasks) {
    const acc = catMap.get(t.category) || {
      name: t.category, safeName: t.safeCategory, icon: t.icon,
      tasks: 0, tot: 0, net: 0, out: 0, steps: 0,
    };
    acc.tasks++; acc.tot += t.tot; acc.net += t.net; acc.out += t.out; acc.steps += t.steps;
    catMap.set(t.category, acc);
  }
  const categories = [...catMap.values()].sort((a, b) => b.tot - a.tot);

  // Monthly aggregation (01..12 for full-year chart)
  const monthMap = new Map();
  const activeYear = opts.year !== 'all' ? opts.year : (events[0]?.year || String(new Date().getFullYear()));
  for (let m = 1; m <= 12; m++) {
    const mm = String(m).padStart(2, '0');
    const ym = `${activeYear}-${mm}`;
    monthMap.set(ym, {
      ym, monthNum: m, label: `${m}月`,
      tot: 0, net: 0, out: 0, steps: 0,
      tasks: new Set(), days: new Set(), allConvCount: 0,
      byPlatform: {}, cats: new Map(), sampleTitles: [], safeSampleTitles: [],
    });
  }
  for (const c of allConvs) {
    if (c.ym && monthMap.has(c.ym)) monthMap.get(c.ym).allConvCount++;
  }
  for (const ev of events) {
    if (!monthMap.has(ev.ym)) {
      monthMap.set(ev.ym, {
        ym: ev.ym, monthNum: Number(ev.ym.slice(5, 7)), label: `${Number(ev.ym.slice(5, 7))}月`,
        tot: 0, net: 0, out: 0, steps: 0,
        tasks: new Set(), days: new Set(), allConvCount: 0,
        byPlatform: {}, cats: new Map(), sampleTitles: [], safeSampleTitles: [],
      });
    }
    const acc = monthMap.get(ev.ym);
    acc.tot += ev.tot; acc.net += ev.net; acc.out += ev.out; acc.steps++;
    acc.tasks.add(ev.taskKey); acc.days.add(ev.ymd);
    acc.byPlatform[ev.platform] = (acc.byPlatform[ev.platform] || 0) + ev.tot;
    const tInfo = taskInfoMap.get(ev.taskKey);
    if (tInfo) {
      acc.cats.set(tInfo.safeCategory, (acc.cats.get(tInfo.safeCategory) || 0) + ev.tot);
    }
  }
  const monthlyRaw = [...monthMap.values()].sort((a, b) => a.ym.localeCompare(b.ym));
  let peakMonthTot = '', peakMonthNet = '', maxMTot = -1, maxMNet = -1;
  for (const m of monthlyRaw) {
    if (m.tot > maxMTot) { maxMTot = m.tot; peakMonthTot = m.ym; }
    if (m.net > maxMNet) { maxMNet = m.net; peakMonthNet = m.ym; }
  }
  const monthly = monthlyRaw.map((m) => ({
    ym: m.ym,
    monthNum: m.monthNum,
    label: m.label,
    tot: m.tot,
    net: m.net,
    out: m.out,
    steps: m.steps,
    tasks: m.tasks.size,
    activeDays: m.days.size,
    allConvCount: m.allConvCount,
    byPlatform: m.byPlatform,
    isPeakTot: m.ym === peakMonthTot && m.tot > 0,
    isPeakNet: m.ym === peakMonthNet && m.net > 0,
  }));

  // Daily aggregation
  const dayMap = new Map();
  const dayTaskMap = new Map();
  for (const ev of events) {
    const d = dayMap.get(ev.ymd) || {
      ymd: ev.ymd, ym: ev.ym, tot: 0, net: 0, out: 0, steps: 0, tasks: new Set(),
    };
    d.tot += ev.tot; d.net += ev.net; d.out += ev.out; d.steps++; d.tasks.add(ev.taskKey);
    dayMap.set(ev.ymd, d);

    const dk = `${ev.ymd}|${ev.taskKey}`;
    const dt = dayTaskMap.get(dk) || { ymd: ev.ymd, taskKey: ev.taskKey, tot: 0, net: 0, out: 0, steps: 0 };
    dt.tot += ev.tot; dt.net += ev.net; dt.out += ev.out; dt.steps++;
    dayTaskMap.set(dk, dt);
  }
  const daily = [...dayMap.values()]
    .sort((a, b) => a.ymd.localeCompare(b.ymd))
    .map((d) => {
      const topDT = [...dayTaskMap.values()]
        .filter((x) => x.ymd === d.ymd)
        .sort((a, b) => b.tot - a.tot)[0];
      const info = topDT ? taskInfoMap.get(topDT.taskKey) : null;
      return {
        ymd: d.ymd,
        ym: d.ym,
        tot: d.tot,
        net: d.net,
        out: d.out,
        steps: d.steps,
        tasks: d.tasks.size,
        topTaskTitle: info?.title || '',
        topTaskSafeTitle: info?.safeTitle || '',
        topTaskPlatform: info?.platform || '',
        topTaskTot: topDT?.tot || 0,
      };
    });

  function makePeakDay(metric) {
    const sorted = [...daily].sort((a, b) => (metric === 'net' ? b.net - a.net : b.tot - a.tot));
    const top = sorted[0];
    if (!top) return null;
    const breakdown = [...dayTaskMap.values()]
      .filter((x) => x.ymd === top.ymd)
      .sort((a, b) => (metric === 'net' ? b.net - a.net : b.tot - a.tot))
      .slice(0, 6)
      .map((x) => {
        const info = taskInfoMap.get(x.taskKey) || {};
        return {
          shortId: info.shortId || '',
          platform: info.platform || '',
          title: info.title || '任务',
          safeTitle: info.safeTitle || '核心任务',
          tot: x.tot,
          net: x.net,
          out: x.out,
          steps: x.steps,
        };
      });
    return { ...top, breakdown };
  }

  // Burn rate peaks
  const peak1MinTot = buildPeakWindow(events, 60 * 1000, 'tot', taskInfoMap, tzOffsetMin);
  const peak5MinTot = buildPeakWindow(events, 5 * 60 * 1000, 'tot', taskInfoMap, tzOffsetMin);
  const peak1MinNet = buildPeakWindow(events, 60 * 1000, 'net', taskInfoMap, tzOffsetMin);
  const peak5MinNet = buildPeakWindow(events, 5 * 60 * 1000, 'net', taskInfoMap, tzOffsetMin);

  // Hourly & Weekday
  const hourly = Array.from({ length: 24 }, (_, hour) => ({ hour, tot: 0, net: 0, steps: 0 }));
  const weekdayLabels = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];
  const weekday = weekdayLabels.map((label, i) => ({ day: i, label, tot: 0, net: 0, steps: 0 }));
  for (const ev of events) {
    hourly[ev.hour].tot += ev.tot;
    hourly[ev.hour].net += ev.net;
    hourly[ev.hour].steps++;
    weekday[ev.monIdx].tot += ev.tot;
    weekday[ev.monIdx].net += ev.net;
    weekday[ev.monIdx].steps++;
  }
  const peakHour = [...hourly].sort((a, b) => b.tot - a.tot)[0] || hourly[0];
  let bestStart = 0, bestSum = -1;
  for (let h = 0; h < 24; h++) {
    let s = 0;
    for (let k = 0; k < 4; k++) s += hourly[(h + k) % 24].tot;
    if (s > bestSum) { bestSum = s; bestStart = h; }
  }
  const goldenRange = `${String(bestStart).padStart(2, '0')}:00–${String((bestStart + 3) % 24).padStart(2, '0')}:59`;
  const lateNightTot = hourly.slice(0, 6).reduce((s, x) => s + x.tot, 0);
  const lateNightNet = hourly.slice(0, 6).reduce((s, x) => s + x.net, 0);
  const lateNightSteps = hourly.slice(0, 6).reduce((s, x) => s + x.steps, 0);

  // Models breakdown (full un-truncated list with standard API pricing metadata)
  const modelMap = new Map();
  for (const ev of events) {
    const info = formatModelName(ev.model, ev.platform);
    const pricing = getModelPricing(ev.model, ev.platform);
    const evPrice = estimatePricing(ev.model, ev.inp, ev.cr, ev.out, ev.platform);
    const key = `${ev.platform}|${ev.model}`;
    const acc = modelMap.get(key) || {
      rawModel: pricing.isFreeOrLocal && /[a-z]:[\\/]/i.test(String(ev.model || '')) ? 'local-gguf-model' : ev.model,
      displayName: info.displayName,
      family: info.family,
      tier: info.tier,
      platform: ev.platform,
      tot: 0, net: 0, inp: 0, cr: 0, out: 0, steps: 0,
      costActual: 0, costNoCache: 0, costSavings: 0,
      rateIn: pricing.rateIn,
      rateCache: pricing.rateCache,
      rateOut: pricing.rateOut,
      isFreeOrLocal: pricing.isFreeOrLocal,
      commercialRateIn: pricing.commercialRateIn,
      commercialRateCache: pricing.commercialRateCache,
      commercialRateOut: pricing.commercialRateOut,
      priceTierLabel: pricing.priceTierLabel,
    };
    acc.tot += ev.tot; acc.net += ev.net; acc.inp += ev.inp; acc.cr += ev.cr; acc.out += ev.out; acc.steps++;
    acc.costActual += evPrice.actual; acc.costNoCache += evPrice.noCache; acc.costSavings += evPrice.savings;
    modelMap.set(key, acc);
  }
  const models = [...modelMap.values()]
    .sort((a, b) => b.tot - a.tot)
    .map((m) => ({
      ...m,
      costActual: +m.costActual.toFixed(4),
      costNoCache: +m.costNoCache.toFixed(4),
      costSavings: +m.costSavings.toFixed(4),
      pctTot: tot > 0 ? +(m.tot / tot * 100).toFixed(1) : 0,
      pctNet: net > 0 ? +(m.net / net * 100).toFixed(1) : 0,
    }));

  // Tools
  const toolsList = [...tools.entries()]
    .map(([key, count]) => ({
      key,
      label: TOOL_LABELS[key]?.label || key,
      icon: TOOL_LABELS[key]?.icon || '⚡',
      count,
    }))
    .sort((a, b) => b.count - a.count);

  // Platform split
  const platformSplit = [...byPlatform.values()]
    .sort((a, b) => b.tot - a.tot)
    .map((p) => ({
      id: p.id,
      name: p.name,
      icon: p.icon,
      color: p.color,
      tot: p.tot,
      net: p.net,
      out: p.out,
      steps: p.steps,
      tasks: p.tasks.size,
      cacheHitRatePct: p.inp + p.cr > 0 ? +(p.cr / (p.inp + p.cr) * 100).toFixed(1) : 0,
      pctTot: tot > 0 ? +(p.tot / tot * 100).toFixed(1) : 0,
      pctNet: net > 0 ? +(p.net / net * 100).toFixed(1) : 0,
      dateRange: [
        toLocalParts(p.minMs, tzOffsetMin)?.ymd || '',
        toLocalParts(p.maxMs, tzOffsetMin)?.ymd || '',
      ],
    }));

  // Milestones
  const maxStepsTask = [...topTasks].sort((a, b) => b.steps - a.steps)[0] || null;
  const maxSubagentsTask = [...topTasks].sort((a, b) => b.subagents - a.subagents)[0] || null;

  // Deep-dive analysis for the #1 highest-consumption project in this view
  let topProjectDeepDive = null;
  if (topTasks.length > 0) {
    const top1 = topTasks[0];
    const pEvents = events.filter((ev) => ev.projectKey === top1.taskKey);
    const pDayMap = new Map();
    let mainTot = 0, subTot = 0, mainNet = 0, subNet = 0, mainSteps = 0, subSteps = 0;

    for (const ev of pEvents) {
      if (ev.isSubagent) { subTot += ev.tot; subNet += ev.net; subSteps++; }
      else { mainTot += ev.tot; mainNet += ev.net; mainSteps++; }

      const pd = pDayMap.get(ev.ymd) || { ymd: ev.ymd, ym: ev.ym, tot: 0, net: 0, steps: 0 };
      pd.tot += ev.tot; pd.net += ev.net; pd.steps++;
      pDayMap.set(ev.ymd, pd);
    }

    const pDays = [...pDayMap.values()];
    const peakDays = [...pDays].sort((a, b) => b.tot - a.tot).slice(0, 5);
    const peakDaysNet = [...pDays].sort((a, b) => b.net - a.net).slice(0, 5);

    let workstreams = [];
    if (top1.isMerged) {
      const wsMap = new Map();
      for (const ev of pEvents) {
        const ws = ev.workstream || { label: '其他任务', safeLabel: '其他模块', detail: '', safeDetail: '' };
        const key = ws.label;
        const acc = wsMap.get(key) || {
          label: ws.label,
          safeLabel: stripForbidden(ws.safeLabel || ws.label),
          detail: ws.detail || '',
          safeDetail: stripForbidden(ws.safeDetail || ws.detail || ''),
          platforms: new Set(),
          memberKeys: new Set(),
          tot: 0, net: 0, steps: 0,
          minMs: Infinity, maxMs: 0,
        };
        acc.platforms.add(ev.platform);
        acc.memberKeys.add(ev.rawTaskKey);
        acc.tot += ev.tot; acc.net += ev.net; acc.steps++;
        if (ev.ms < acc.minMs) acc.minMs = ev.ms;
        if (ev.ms > acc.maxMs) acc.maxMs = ev.ms;
        wsMap.set(key, acc);
      }
      workstreams = [...wsMap.values()]
        .map((w) => {
          let subSum = 0;
          for (const mk of w.memberKeys) subSum += taskMap.get(mk)?.subagents?.size || 0;
          return {
            label: w.label,
            safeLabel: w.safeLabel,
            detail: w.detail,
            safeDetail: w.safeDetail,
            platforms: [...w.platforms],
            tot: w.tot,
            net: w.net,
            pctTot: top1.tot > 0 ? +(w.tot / top1.tot * 100).toFixed(1) : 0,
            pctNet: top1.net > 0 ? +(w.net / top1.net * 100).toFixed(1) : 0,
            steps: w.steps,
            subagents: subSum,
            startDate: toLocalParts(w.minMs, tzOffsetMin)?.ymd || '',
            endDate: toLocalParts(w.maxMs, tzOffsetMin)?.ymd || '',
          };
        })
        .sort((a, b) => b.tot - a.tot);
    } else if (subSteps > 0) {
      workstreams = [
        {
          label: '主线程推进', safeLabel: '主线程推进',
          detail: '核心需求拆解、主流程修改与最终验收', safeDetail: '核心需求拆解、主流程修改与最终验收',
          platforms: top1.platforms, tot: mainTot, net: mainNet,
          pctTot: top1.tot > 0 ? +(mainTot / top1.tot * 100).toFixed(1) : 0,
          pctNet: top1.net > 0 ? +(mainNet / top1.net * 100).toFixed(1) : 0,
          steps: mainSteps, subagents: 0, startDate: top1.startDate, endDate: top1.endDate,
        },
        {
          label: '子 Agent 协同', safeLabel: '子 Agent 协同',
          detail: `并行派发 ${top1.subagents} 个子任务分担调研、修复与校验`, safeDetail: `并行派发 ${top1.subagents} 个子任务分担调研与校验`,
          platforms: top1.platforms, tot: subTot, net: subNet,
          pctTot: top1.tot > 0 ? +(subTot / top1.tot * 100).toFixed(1) : 0,
          pctNet: top1.net > 0 ? +(subNet / top1.net * 100).toFixed(1) : 0,
          steps: subSteps, subagents: top1.subagents, startDate: top1.startDate, endDate: top1.endDate,
        },
      ].sort((a, b) => b.tot - a.tot);
    } else {
      const chronDays = [...pDays].sort((a, b) => a.ymd.localeCompare(b.ymd));
      if (chronDays.length >= 3) {
        const chunks = [
          { label: '启动与探索', safeLabel: '启动与探索', days: chronDays.slice(0, Math.ceil(chronDays.length / 3)) },
          { label: '核心推进', safeLabel: '核心推进', days: chronDays.slice(Math.ceil(chronDays.length / 3), Math.ceil(chronDays.length * 2 / 3)) },
          { label: '收尾与校验', safeLabel: '收尾与校验', days: chronDays.slice(Math.ceil(chronDays.length * 2 / 3)) },
        ].filter((c) => c.days.length > 0);
        workstreams = chunks.map((c) => {
          const wTot = c.days.reduce((s, d) => s + d.tot, 0);
          const wNet = c.days.reduce((s, d) => s + d.net, 0);
          const wSteps = c.days.reduce((s, d) => s + d.steps, 0);
          return {
            label: c.label, safeLabel: c.safeLabel,
            detail: `${c.days[0].ymd} ~ ${c.days[c.days.length - 1].ymd} · ${c.days.length} 个活跃日`,
            safeDetail: `共 ${c.days.length} 个活跃日`,
            platforms: top1.platforms, tot: wTot, net: wNet,
            pctTot: top1.tot > 0 ? +(wTot / top1.tot * 100).toFixed(1) : 0,
            pctNet: top1.net > 0 ? +(wNet / top1.net * 100).toFixed(1) : 0,
            steps: wSteps, subagents: 0,
            startDate: c.days[0].ymd, endDate: c.days[c.days.length - 1].ymd,
          };
        }).sort((a, b) => b.tot - a.tot);
      } else {
        workstreams = peakDays.map((d) => ({
          label: d.ymd, safeLabel: d.ym,
          detail: `单日 ${d.steps} 步`, safeDetail: `单日 ${d.steps} 步`,
          platforms: top1.platforms, tot: d.tot, net: d.net,
          pctTot: top1.tot > 0 ? +(d.tot / top1.tot * 100).toFixed(1) : 0,
          pctNet: top1.net > 0 ? +(d.net / top1.net * 100).toFixed(1) : 0,
          steps: d.steps, subagents: 0, startDate: d.ymd, endDate: d.ymd,
        }));
      }
    }

    const pToolMap = mergedTaskTools.get(top1.taskKey) || new Map();
    const pToolSum = Math.max(1, [...pToolMap.values()].reduce((s, c) => s + c, 0));
    const topTools = [...pToolMap.entries()]
      .map(([key, count]) => ({
        key,
        label: TOOL_LABELS[key]?.label || key,
        icon: TOOL_LABELS[key]?.icon || '⚡',
        count,
        pct: +(count / pToolSum * 100).toFixed(1),
      }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 6);

    const topWs = workstreams[0];
    const topTool = topTools[0];
    const pkD = peakDays[0];
    const autoTakeaway = [
      topWs ? `「${topWs.label}」占比最高（${topWs.pctTot}%）` : '',
      subSteps > 0 ? `子 Agent 协同分担了 ${+(subTot / Math.max(1, top1.tot) * 100).toFixed(1)}% 算力` : '',
      topTool ? `最频繁动作是「${topTool.label}」（${topTool.count} 次）` : '',
      pkD ? `最忙一天 ${pkD.ymd}` : '',
    ].filter(Boolean).join('，') + '。';
    const autoSafeTakeaway = [
      topWs ? `「${topWs.safeLabel}」占比最高（${topWs.pctTot}%）` : '',
      subSteps > 0 ? `子任务协同分担了 ${+(subTot / Math.max(1, top1.tot) * 100).toFixed(1)}% 算力` : '',
      topTool ? `高频动作为「${topTool.label}」（${topTool.count} 次）` : '',
    ].filter(Boolean).join('，') + '。';

    topProjectDeepDive = {
      project: {
        id: top1.id,
        shortId: top1.shortId,
        title: top1.title,
        safeTitle: stripForbidden(top1.safeTitle),
        category: top1.category,
        safeCategory: top1.safeCategory,
        icon: top1.icon,
        platform: top1.platform,
        platforms: top1.platforms,
        memberCount: top1.memberCount,
        isMerged: top1.isMerged,
        tot: top1.tot,
        net: top1.net,
        inp: top1.inp,
        cr: top1.cr,
        out: top1.out,
        steps: top1.steps,
        subagents: top1.subagents,
        activeDays: pDays.length,
        startDate: top1.startDate,
        endDate: top1.endDate,
        startMonth: top1.startMonth,
        endMonth: top1.endMonth,
        shareTotPct: tot > 0 ? +(top1.tot / tot * 100).toFixed(1) : 0,
        shareNetPct: net > 0 ? +(top1.net / net * 100).toFixed(1) : 0,
        cacheHitRatePct: top1.inp + top1.cr > 0 ? +(top1.cr / (top1.inp + top1.cr) * 100).toFixed(1) : 0,
        summary: top1.rawSummary,
        safeSummary: stripForbidden(top1.safeSummary),
      },
      workstreams,
      executionSplit: {
        mainTot, subTot, mainNet, subNet, mainSteps, subSteps,
        mainPctTot: top1.tot > 0 ? +(mainTot / top1.tot * 100).toFixed(1) : 0,
        subPctTot: top1.tot > 0 ? +(subTot / top1.tot * 100).toFixed(1) : 0,
        mainPctNet: top1.net > 0 ? +(mainNet / top1.net * 100).toFixed(1) : 0,
        subPctNet: top1.net > 0 ? +(subNet / top1.net * 100).toFixed(1) : 0,
      },
      tokenComposition: {
        cr: top1.cr,
        inp: top1.inp,
        out: top1.out,
        crPct: top1.tot > 0 ? +(top1.cr / top1.tot * 100).toFixed(1) : 0,
        inpPct: top1.tot > 0 ? +(top1.inp / top1.tot * 100).toFixed(1) : 0,
        outPct: top1.tot > 0 ? +(top1.out / top1.tot * 100).toFixed(1) : 0,
      },
      topTools,
      peakDays,
      peakDaysNet,
      takeaway: autoTakeaway,
      safeTakeaway: stripForbidden(autoSafeTakeaway),
    };
  }

  // Timeline highlights for active months
  const timeline = monthlyRaw
    .filter((m) => m.tot > 0 || m.allConvCount > 0)
    .map((m) => {
      const topCats = [...m.cats.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3).map((x) => x[0]);
      const monthTasks = topTasks.filter((t) => t.startMonth <= m.ym && t.endMonth >= m.ym).slice(0, 3);
      return {
        ym: m.ym,
        label: m.label,
        allConvCount: m.allConvCount,
        tot: m.tot,
        net: m.net,
        steps: m.steps,
        platforms: Object.keys(m.byPlatform),
        topCategories: topCats,
        sampleTitles: monthTasks.map((t) => t.title),
        safeSampleTitles: monthTasks.map((t) => t.safeTitle),
        theme: topCats.length ? `${topCats.slice(0, 2).join(' · ')} 主线` : '探索与对话初始化',
        safeTheme: topCats.length ? `${topCats.slice(0, 2).join(' · ')} 主线` : '探索与环境初始化',
        note: '',
        safeNote: '',
      };
    });

  // Full conversation date range (including early conversations without token fields)
  const convDates = allConvs.map((c) => c.ymd).filter(Boolean).sort();
  const tokenStart = minTokMs < Infinity ? toLocalParts(minTokMs, tzOffsetMin)?.ymd : '';
  const tokenEnd = maxTokMs > 0 ? toLocalParts(maxTokMs, tzOffsetMin)?.ymd : '';

  // Output equivalents (approximate Chinese characters ~0.65-0.8 per token -> conservative 0.75)
  const outputChineseCharsApprox = Math.round(out * 0.75);
  const threeBodyBooksApprox = +(outputChineseCharsApprox / 880000).toFixed(1);
  const tenKWordPapersApprox = Math.round(outputChineseCharsApprox / 10000);

  // Standard API cost summary & costliest projects ranking (RMB at default 7.20)
  const FX = 7.2;
  const totalActualUsd = +estCost.toFixed(2);
  const totalNoCacheUsd = +estNoCache.toFixed(2);
  const totalSavingsUsd = +Math.max(0, estNoCache - estCost).toFixed(2);

  // Enrich every topTask with RMB cost fields, internal costBreakdown & peakCostDay
  for (const t of topTasks) {
    const pCost = t.costActual || 0;
    t.costActualCny = Math.round(pCost * FX);
    t.costNoCacheCny = Math.round((t.costNoCache || 0) * FX);
    t.costSavingsCny = Math.round((t.costSavings || 0) * FX);
    t.shareCostPct = totalActualUsd > 0 ? +(pCost / totalActualUsd * 100).toFixed(1) : 0;

    const wsM = t.isMerged ? projectWorkstreamCost.get(t.taskKey) : null;
    if (wsM && wsM.size > 0) {
      t.costBreakdown = [...wsM.values()]
        .sort((a, b) => b.costActual - a.costActual)
        .map((w) => ({
          label: w.label,
          safeLabel: stripForbidden(w.safeLabel),
          costCny: Math.round(w.costActual * FX),
          costNoCacheCny: Math.round(w.costNoCache * FX),
          sharePct: pCost > 0 ? +(w.costActual / pCost * 100).toFixed(1) : 0,
          tot: w.tot,
          steps: w.steps,
          kind: 'workstream',
        }));
    } else {
      const pmM = projectModelCost.get(t.taskKey);
      t.costBreakdown = pmM
        ? [...pmM.values()]
            .sort((a, b) => b.costActual - a.costActual)
            .slice(0, 4)
            .map((m) => ({
              label: m.label,
              safeLabel: m.safeLabel,
              costCny: Math.round(m.costActual * FX),
              costNoCacheCny: Math.round(m.costNoCache * FX),
              sharePct: pCost > 0 ? +(m.costActual / pCost * 100).toFixed(1) : 0,
              tot: m.tot,
              steps: m.steps,
              kind: 'model',
            }))
        : [];
    }

    const pdM = projectDayCost.get(t.taskKey);
    if (pdM && pdM.size > 0) {
      const bestD = [...pdM.values()].sort((a, b) => b.costActual - a.costActual)[0];
      t.peakCostDay = { ymd: bestD.ymd, ym: bestD.ym, costCny: Math.round(bestD.costActual * FX), tot: bestD.tot, steps: bestD.steps };
    } else {
      t.peakCostDay = null;
    }
  }

  // Enrich deep-dive workstreams with cost fields
  if (topProjectDeepDive && Array.isArray(topProjectDeepDive.workstreams)) {
    const top1Key = topTasks[0]?.taskKey;
    const wsM = top1Key ? projectWorkstreamCost.get(top1Key) : null;
    const top1Cost = topTasks[0]?.costActual || 0;
    for (const w of topProjectDeepDive.workstreams) {
      const hit = wsM?.get(w.label);
      if (hit) {
        w.costActualCny = Math.round(hit.costActual * FX);
        w.costSharePct = top1Cost > 0 ? +(hit.costActual / top1Cost * 100).toFixed(1) : 0;
      }
    }
  }

  const topCostProjects = [...topTasks]
    .sort((a, b) => (b.costActual || 0) - (a.costActual || 0))
    .slice(0, 10)
    .map((t) => ({
      id: t.id,
      shortId: t.shortId,
      platform: t.platform,
      title: t.title,
      safeTitle: stripForbidden(t.safeTitle),
      tot: t.tot,
      steps: t.steps,
      rawSummary: t.rawSummary,
      safeSummary: stripForbidden(t.safeSummary),
      costActual: t.costActual || 0,
      costNoCache: t.costNoCache || 0,
      costSavings: t.costSavings || 0,
      costActualCny: t.costActualCny,
      costNoCacheCny: t.costNoCacheCny,
      costSavingsCny: t.costSavingsCny,
      shareCostPct: t.shareCostPct,
      costBreakdown: t.costBreakdown,
      peakCostDay: t.peakCostDay,
    }));
  const costReport = {
    fxRate: FX,
    totalActualUsd,
    totalNoCacheUsd,
    totalSavingsUsd,
    totalActualCny: Math.round(totalActualUsd * FX),
    totalNoCacheCny: Math.round(totalNoCacheUsd * FX),
    totalSavingsCny: Math.round(totalSavingsUsd * FX),
    savingsPct: totalNoCacheUsd > 0 ? +(totalSavingsUsd / totalNoCacheUsd * 100).toFixed(1) : 0,
    topCostProject: topCostProjects[0] || null,
    topCostProjects,
  };

  return {
    id: viewId,
    meta: {
      label: PLATFORM_META[viewId]?.name || viewId,
      icon: PLATFORM_META[viewId]?.icon || '🌐',
      year: yearLabel,
      tzLabel,
      fullConvDateRange: [convDates[0] || tokenStart, convDates[convDates.length - 1] || tokenEnd],
      tokenDateRange: [tokenStart, tokenEnd],
      totalConversations: allConvs.length,
      tokenTrackedTasks: topTasks.length,
      activeDays: daily.length,
      subagentCount: totalSubagents,
      modelCount: models.length,
    },
    overview: {
      tot,
      inp,
      cr,
      out,
      net,
      steps: events.length,
      cacheHitRatePct: inp + cr > 0 ? +(cr / (inp + cr) * 100).toFixed(1) : 0,
      totalErrors,
      estimatedCostUsd: +estCost.toFixed(2),
      estimatedNoCacheCostUsd: +estNoCache.toFixed(2),
      cacheSavingsUsd: +Math.max(0, estNoCache - estCost).toFixed(2),
      outputChineseCharsApprox,
      threeBodyBooksApprox,
      tenKWordPapersApprox,
    },
    platformSplit,
    topTasks: topTasks.slice(0, 15).map((t) => ({
      ...t,
      safeTitle: stripForbidden(t.safeTitle),
      safeSummary: stripForbidden(t.safeSummary),
      safePath: stripForbidden(t.safePath),
    })),
    categories,
    monthly,
    daily,
    topProjectDeepDive,
    peakDay: makePeakDay('tot'),
    peakDayNet: makePeakDay('net'),
    burnRate: {
      peak1MinTot,
      peak5MinTot,
      peak1MinNet,
      peak5MinNet,
      totNote: '',
      safeTotNote: '',
      netNote: '',
      safeNetNote: '',
    },
    hourly,
    peakHour,
    goldenRange,
    lateNightTot,
    lateNightNet,
    lateNightSteps,
    weekday,
    models,
    costReport,
    tools: toolsList.slice(0, 9),
    milestones: {
      maxStepsTask: maxStepsTask
        ? {
            title: maxStepsTask.title,
            safeTitle: maxStepsTask.safeTitle,
            platform: maxStepsTask.platform,
            steps: maxStepsTask.steps,
            tot: maxStepsTask.tot,
            subagents: maxStepsTask.subagents,
          }
        : null,
      maxSubagentsTask: maxSubagentsTask
        ? {
            title: maxSubagentsTask.title,
            safeTitle: maxSubagentsTask.safeTitle,
            platform: maxSubagentsTask.platform,
            steps: maxSubagentsTask.steps,
            tot: maxSubagentsTask.tot,
            subagents: maxSubagentsTask.subagents,
          }
        : null,
      totalErrors,
      errorBreakdown,
    },
    timeline,
    persona: {
      archetype: 'AI 协奏架构师',
      title: '全栈造物极客',
      safeTitle: '跨端构建者',
      subtitle: '善用缓存与多 Agent 协同的深度实践者',
      safeSubtitle: '高效协同多模型工具链的构建者',
      badges: ['高缓存命中', '多线程指挥', '深夜高能'],
      quote: '这一年，你把想法变成了可运行的系统，也把重复交给了不知疲倦的数字搭档。',
      safeQuote: '这一年，你用清晰的目标驱动工具链，把灵感沉淀为可复用的数字成果。',
    },
  };
}

async function main() {
  const opts = parseArgs(process.argv);
  const requested = opts.platforms === 'all'
    ? ['codex', 'antigravity', 'workbuddy', 'claude-code']
    : opts.platforms.split(',').map((s) => s.trim().toLowerCase()).filter(Boolean);

  const adapters = [];
  for (const name of requested) {
    if (name === 'antigravity') {
      const ad = await collectAntigravity();
      if (ad.available) adapters.push(ad);
    } else if (name === 'codex') {
      const ad = await collectCodex();
      if (ad.available) adapters.push(ad);
    } else if (name === 'workbuddy') {
      const ad = await collectWorkBuddy();
      if (ad.available) adapters.push(ad);
    } else if (name === 'claude-code') {
      const ad = await collectClaudeCode();
      if (ad.available) adapters.push(ad);
    }
  }

  if (!adapters.length) {
    console.error('No supported AI coding agent logs found on this machine.');
    process.exit(1);
  }

  let projectMap = null;
  if (opts.projectMap && fs.existsSync(path.resolve(opts.projectMap))) {
    projectMap = JSON.parse(fs.readFileSync(path.resolve(opts.projectMap), 'utf8'));
    console.log(`Loaded project map: ${path.resolve(opts.projectMap)} (${(projectMap.projects || []).length} group(s))`);
  }

  const views = {};
  const availablePlatforms = [];
  for (const ad of adapters) {
    const v = buildView(ad.platform, [ad], opts, projectMap);
    if (v.overview.steps > 0 || v.meta.totalConversations > 0) {
      views[ad.platform] = v;
      availablePlatforms.push({
        id: ad.platform,
        name: PLATFORM_META[ad.platform]?.name || ad.platform,
        icon: PLATFORM_META[ad.platform]?.icon || '✨',
        color: PLATFORM_META[ad.platform]?.color || '#8b5cf6',
      });
    }
  }

  // Build combined "all" view if > 1 platform available, else mirror the single platform
  const allView = buildView('all', adapters, opts, projectMap);
  const payload = {
    schemaVersion: 2,
    generatedAt: new Date().toISOString(),
    tzLabel: formatTzLabel(opts.tzOffset),
    year: opts.year,
    availablePlatforms: [
      { id: 'all', name: '全平台汇总', icon: '🌐', color: '#8b5cf6' },
      ...availablePlatforms,
    ],
    defaultView: availablePlatforms.length > 1 ? 'all' : availablePlatforms[0]?.id || 'all',
    views: {
      all: allView,
      ...views,
    },
  };

  const outPath = path.resolve(opts.out);
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, JSON.stringify(payload, null, 2), 'utf8');

  console.log(`Saved report data to ${outPath}`);
  console.log(`Detected platforms: ${availablePlatforms.map((p) => p.name).join(', ')}`);
  console.log(
    `[ALL] Total: ${(allView.overview.tot / 1e6).toFixed(2)}M | Net: ${(allView.overview.net / 1e6).toFixed(2)}M | Out: ${(allView.overview.out / 1e6).toFixed(2)}M | Cache Hit: ${allView.overview.cacheHitRatePct}% | Steps: ${allView.overview.steps} | Peak Day: ${allView.peakDay?.ymd} (${((allView.peakDay?.tot || 0) / 1e6).toFixed(2)}M)`
  );
  for (const p of availablePlatforms) {
    const v = views[p.id];
    console.log(
      `[${p.id.toUpperCase()}] Total: ${(v.overview.tot / 1e6).toFixed(2)}M | Net: ${(v.overview.net / 1e6).toFixed(2)}M | Cache Hit: ${v.overview.cacheHitRatePct}% | Steps: ${v.overview.steps} | Tasks: ${v.meta.tokenTrackedTasks} | Peak Day: ${v.peakDay?.ymd} (${((v.peakDay?.tot || 0) / 1e6).toFixed(2)}M)`
    );
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
