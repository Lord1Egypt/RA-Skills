'use strict';
/**
 * recipe.js — fb-datahub 配方引擎：整单任务(提交+轮询+导出CSV+解析)、评论会话预算内步进、样本统计与 CSV 读写。
 * 仅依赖 Node 18+ 内置能力与本地 client/output 模块。
 */
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { skillHeaders, warnSkillResponse, BizError } = require('./client');
const { pollTask } = require('./output');

const NUM_COLS = new Set(['duration_ms', 'media_type', 'digg_count', 'comment_count', 'collect_count',
  'share_count', 'play_count', 'recommend_count', 'is_top', 'create_time', 'create_time_epoch',
  'going_count', 'interested_count', 'start_timestamp', 'end_timestamp', 'is_online',
  'is_reshare', 'ai_self_disclosed', 'ai_detected', 'is_branded_content', 'is_sponsored',
  'follower_count', 'member_count',
  'depth', 'is_pinned', 'is_author', 'is_verified', 'translation_available', 'is_hidden', 'is_disabled', 'ai_generated']);
const JSON_COLS = new Set(['topics', 'image_urls', 'play_urls', 'dash_urls', 'hls_urls', 'top_reactions', 'raw_json',
  'group_meta_json', 'meta_json', 'event_json', 'hosts_json', 'repost_json', 'group_ref_json', 'topic_ref_json',
  'location_json', 'external_urls', 'collaborators', 'badges']);

// ---------------------------------------------------------------- CSV

/** RFC4180 CSV 解析（正确处理引号、转义双引号、字段内换行/逗号、BOM）。 */
function parseCsv(text) {
  const s = String(text || '').replace(/^\uFEFF/, '');
  const rows = [];
  let row = [], cell = '', inQuotes = false;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (inQuotes) {
      if (ch === '"') {
        if (s[i + 1] === '"') { cell += '"'; i++; } else inQuotes = false;
      } else cell += ch;
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ',') {
      row.push(cell); cell = '';
    } else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && s[i + 1] === '\n') i++;
      row.push(cell); rows.push(row); row = []; cell = '';
    } else {
      cell += ch;
    }
  }
  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
  // 保留段间空行（由 parseExportCsv 分段），仅去掉文件末尾可能多出的空行
  while (rows.length && isBlankRow(rows[rows.length - 1])) rows.pop();
  return rows;
}

const isBlankRow = (r) => r.every((c) => String(c).trim() === '');

/** 解析平台/会话两段式导出 CSV，还原明细 records（跳过 # 标题段，按空行切段）。 */
function parseExportCsv(text) {
  const sections = [];
  let cur = [];
  for (const r of parseCsv(text)) {
    if (isBlankRow(r)) {
      if (cur.length) { sections.push(cur); cur = []; }
    } else {
      cur.push(r);
    }
  }
  if (cur.length) sections.push(cur);
  // 明细段 = 最后一个首格以 # 开头且后面还有表头行的段；没有则取最后一段
  let detail = sections[sections.length - 1] || [];
  for (let i = sections.length - 1; i >= 0; i--) {
    if (String(sections[i][0][0] || '').startsWith('#') && sections[i].length >= 2) {
      detail = sections[i];
      break;
    }
  }
  const headIdx = detail[0] && String(detail[0][0] || '').startsWith('#') ? 1 : 0;
  const header = detail[headIdx] || [];
  const records = [];
  for (const r of detail.slice(headIdx + 1)) {
    if (isBlankRow(r) || String(r[0] || '').startsWith('#')) continue;
    const obj = {};
    header.forEach((k, i) => { obj[k] = coerceCell(k, r[i]); });
    records.push(obj);
  }
  let summary = null;
  for (const sec of sections) {
    if (sec !== detail && sec.length >= 3) summary = sec[2];
  }
  return { records, header, summary_row: summary };
}

function coerceCell(key, raw) {
  const v = raw === undefined ? '' : String(raw);
  if (v === '') return NUM_COLS.has(key) ? null : '';
  if (NUM_COLS.has(key)) {
    const n = Number(v);
    return Number.isFinite(n) ? n : v;
  }
  if (JSON_COLS.has(key) && (v[0] === '{' || v[0] === '[')) {
    try { return JSON.parse(v); } catch { /* 非完整 JSON 保持原串 */ }
  }
  return v;
}

function csvCell(v) {
  if (v === null || v === undefined) return '';
  const s = typeof v === 'object' ? JSON.stringify(v) : String(v);
  return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}

function toCsv(rows, columns) {
  const cols = columns && columns.length ? columns : (rows[0] ? Object.keys(rows[0]) : []);
  const lines = [cols.map(csvCell).join(',')];
  for (const r of rows) lines.push(cols.map((c) => csvCell(r[c])).join(','));
  return '\uFEFF' + lines.join('\r\n') + '\r\n';
}

function saveText(filePath, content) {
  const abs = path.resolve(filePath);
  fs.mkdirSync(path.dirname(abs), { recursive: true });
  fs.writeFileSync(abs, content);
  return abs;
}

// ---------------------------------------------------------------- 数值与统计（缺字段不补 0）

function numOrNull(v) {
  if (v === null || v === undefined || v === '' || typeof v === 'boolean') return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

function meanOf(rows, key) {
  const vals = rows.map((r) => numOrNull(r[key])).filter((v) => v !== null);
  if (!vals.length) return { mean: null, sample_size: 0 };
  const mean = vals.reduce((a, b) => a + b, 0) / vals.length;
  return { mean: Math.round(mean * 100) / 100, sample_size: vals.length };
}

function summarizePosts(posts, sourceLabel) {
  const sorted = posts.slice().sort((a, b) => (numOrNull(b.digg_count) || 0) - (numOrNull(a.digg_count) || 0));
  return {
    scope: sourceLabel || '当前返回样本（非账号/平台全量）',
    sample_count: posts.length,
    avg_digg: meanOf(posts, 'digg_count'),
    avg_comment: meanOf(posts, 'comment_count'),
    avg_share: meanOf(posts, 'share_count'),
    avg_play: meanOf(posts, 'play_count'),
    top3_by_digg: sorted.slice(0, 3).map((p) => ({
      post_id: p.post_id, url: p.url, digg_count: numOrNull(p.digg_count),
      comment_count: numOrNull(p.comment_count), share_count: numOrNull(p.share_count),
      text_preview: String(p.description || p.title || '').slice(0, 120),
    })),
  };
}

// ---------------------------------------------------------------- 整单任务 → 导出 CSV → records

async function downloadExportFile(cfg, exportId) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 60000);
  try {
    const res = await fetch(`${cfg.baseUrl}/api/v1/platform/exports/${encodeURIComponent(exportId)}/file`, {
      headers: { Authorization: `Bearer ${cfg.token}`, ...skillHeaders() }, signal: ctrl.signal,
    });
    warnSkillResponse(res);
    if (!res.ok) throw new BizError('EXPORT_FAILED', `下载导出文件失败 HTTP ${res.status}`);
    return Buffer.from(await res.arrayBuffer());
  } finally {
    clearTimeout(timer);
  }
}

async function waitExport(client, exportId, timeoutSec = 300) {
  const deadline = Date.now() + timeoutSec * 1000;
  for (;;) {
    const info = await client.getExport(exportId);
    if (info.status === 'done') return info;
    if (info.status !== 'pending' && info.status !== 'running') {
      throw new BizError('EXPORT_FAILED', `导出任务未完成 (status=${info.status})`);
    }
    if (Date.now() > deadline) throw new BizError('TIMEOUT', `等待导出超时（${timeoutSec}s），export_id=${exportId}`);
    await new Promise((r) => setTimeout(r, 1000));
  }
}

function settleSummary(task) {
  const r = (task.items && task.items[0] && task.items[0].result) || {};
  const pick = {};
  for (const k of ['collected_count', 'requested_pages', 'settle_charged', 'refunded_diff',
    'charged_points', 'keyword', 'sec_uid', 'blogger_nickname']) {
    if (r[k] !== undefined) pick[k] = r[k];
  }
  return {
    status: task.status,
    success_count: task.success_count,
    fail_count: task.fail_count,
    result_summary: pick,
    items_fail_reason: (task.items || []).map((it) => it.fail_reason).filter(Boolean),
  };
}

async function runBatchRecipe(client, cfg, { capability, payload, items: customItems, outDir, timeoutSec = 300, label = '' }) {
  const items = customItems || [{ id: '1', payload }];
  const body = JSON.stringify(items);
  const idem = crypto.createHash('sha256').update(`${capability}|${body}`).digest('hex').slice(0, 32);
  process.stderr.write(`[fb-datahub] 提交 ${capability} (${label || body.slice(0, 80)})，幂等键=${idem}\n`);
  const created = await client.submitTask(capability, items, idem);
  const taskId = created.task_id;
  process.stderr.write(`[fb-datahub] task_id=${taskId} 已创建，等待采集完成...\n`);
  const task = await pollTask(client, taskId, { intervalSec: 3, timeoutSec });
  const settle = settleSummary(task);
  const itemResults = (task.items || []).map((it) => (it && it.result) || {});
  if (task.status === 'failed') {
    return { task_id: taskId, settle, records: [], csv_path: null, item_results: itemResults,
      note: '任务失败；非业务不可见原因服务端会自动返还点数。' };
  }
  process.stderr.write(`[fb-datahub] 任务状态=${task.status}，开始导出 CSV...\n`);
  const exp = await client.createExport(taskId);
  const info = await waitExport(client, exp.export_id, 300);
  const buf = await downloadExportFile(cfg, info.export_id);
  const csvText = buf.toString('utf8');
  const csvPath = saveText(path.join(outDir, `${taskId}.csv`), csvText);
  const { records } = parseExportCsv(csvText);
  return { task_id: taskId, export_id: info.export_id, settle, records, csv_path: csvPath, item_results: itemResults };
}

// ---------------------------------------------------------------- 评论会话（预算内步进）

/** 分页拉取会话已累计落库的全部评论（安全上限 10000 条防异常死循环）。 */
async function fetchAllComments(client, sessionId) {
  const pageSize = 100;
  let page = 1;
  const items = [];
  for (;;) {
    const data = await client.listFbSessionComments(sessionId, page, pageSize);
    const batch = (data && (data.items || data.list)) || [];
    items.push(...batch);
    const total = data && Number(data.total);
    if (!batch.length || (Number.isFinite(total) && items.length >= total) || items.length >= 10000) break;
    page++;
  }
  return items;
}

async function runCommentsRecipe(client, { url, pages = 1, withSubs = false, subSteps = 0,
  expandRoots = [], keepSession = false, timeoutMs = 240000, label = '' }) {
  const mode = withSubs ? 'both' : 'main';
  if (subSteps > 0 && !withSubs) {
    throw new (require('./output').UsageError)('--sub-steps 需配合 --with-subs 一起使用（子评论步进每步 1 点，需先征得用户同意）');
  }
  process.stderr.write(`[fb-datahub] 创建评论会话 mode=${mode} url=${url}${label ? ` (${label})` : ''}\n`);
  let snap = await client.startSession('/fb/comments/sessions', { url, mode }, { asyncProbe: true });
  const sid = snap.session_id;
  if (snap.status === 'probing') {
    snap = await client.waitSessionReady((id) => client.getFbCommentSession(id), sid, {
      maxWaitMs: timeoutMs, intervalMs: 4000,
      onTick: (_, sec) => { if (sec > 0 && sec % 12 === 0) process.stderr.write(`[fb-datahub] 等待评论会话探测就绪... ${sec}s\n`); },
    });
  }
  if (!snap || snap.status !== 'active') {
    try { await client.finishFbCommentSession(sid); } catch { /* 忽略清理异常 */ }
    throw new BizError((snap && snap.fail_code) || 'SESSION_NOT_READY',
      `评论会话未就绪（status=${snap && snap.status}，probe 免费不扣点）：${(snap && (snap.fail_reason || snap.message)) || ''}`);
  }

  const stepsLog = [];
  let finished = false;
  let finalSnap = null;
  let comments = [];
  try {
    const runStep = async (type, rootCid = '') => {
      process.stderr.write(`[fb-datahub] 会话 ${sid.slice(0, 8)} 步进 type=${type}${rootCid ? ` root_cid=${rootCid}` : ''}\n`);
      const out = await client.stepFbCommentSession(sid, type, rootCid);
      const got = Array.isArray(out.comments) ? out.comments.length : 0;
      stepsLog.push({ type, root_cid: rootCid || undefined, returned_comments: got });
      return out;
    };
    for (let i = 0; i < pages; i++) {
      const out = await runStep('page');
      if (out && out.has_more_main === false) break;
    }
    if (mode === 'both') {
      for (const cid of expandRoots) await runStep('expand', cid);
      for (let i = 0; i < subSteps; i++) {
        const out = await runStep('sub');
        const ex = (out && out.expandable) || [];
        if (!ex.length) break;
      }
    }
    finalSnap = await client.getFbCommentSession(sid);
    comments = await fetchAllComments(client, sid);
    if (!keepSession) {
      try { await client.finishFbCommentSession(sid); finished = true; } catch { /* 已终结 */ }
    }
  } catch (err) {
    if (!keepSession) {
      try { await client.finishFbCommentSession(sid); finished = true; } catch { /* 忽略 */ }
    }
    err.session_id = sid;
    throw err;
  }
  const m = (finalSnap && finalSnap.metrics) || finalSnap || {};
  return {
    session_id: sid,
    mode,
    finished,
    steps: stepsLog,
    pages_collected: m.pages_collected ?? null,
    mains_collected: m.mains_collected ?? null,
    subs_collected: m.subs_collected ?? null,
    charged_steps: m.charged_steps ?? null,
    refunded_steps: m.refunded_steps ?? null,
    comment_total_reported: m.comment_count ?? null,
    comments,
  };
}

module.exports = {
  parseCsv, parseExportCsv, toCsv, saveText, numOrNull, meanOf, summarizePosts,
  runBatchRecipe, runCommentsRecipe, fetchAllComments,
};
