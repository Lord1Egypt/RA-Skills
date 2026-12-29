#!/usr/bin/env node
'use strict';
/**
 * LinkedIn关键词搜索 CLI（能力: li_search，自包含）。
 */
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { ApiClient, BizError, allowInsecureTls, skillHeaders, warnSkillResponse } = require('./src/client');
const { loadConfig, saveConfig, resolveConfig, maskToken, configPaths } = require('./src/config');
const { UsageError, printOk, printFail, pollTask, parsePositiveNumber } = require('./src/output');
const { handleFatal } = require('./src/pay');

const NAME = 'li-search';
const CAPABILITY = 'li_search';
const VERSION = '1.0.0';
const DEFAULT_PRICE = 1;
const DOWNLOAD_TIMEOUT_MS = 60000;
const MAX_BATCH = 20;
const OUT_SUFFIX = 'li_search';
const TITLE_TEXT = 'LinkedIn关键词搜索';
const URL_FIELD = 'keyword';

const VALUE_FLAGS = new Set(['yuan', 'channel', 'file', 'interval', 'timeout', 'token', 'base-url',
  'access-token', 'out', 'skill-name', 'ai-entry', 'target', 'tab', 'search-type', 'sort',
  'date-posted', 'content-type', 'reaction-type', 'sections', 'company-url', 'keyword']);
const BOOL_FLAGS = new Set(['wait', 'help', 'link', 'check', 'force', 'version']);
const MULTI_FLAGS = new Set(['url', 'keyword']);

function camel(s) { return s.replace(/-([a-z])/g, (_, c) => c.toUpperCase()); }

function parseArgs(argv) {
  const opts = {};
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    let arg = argv[i];
    if (!arg.startsWith('-')) { positional.push(arg); continue; }
    if (!arg.startsWith('--')) throw new UsageError(`未知参数: ${arg}`);
    let inline;
    const eq = arg.indexOf('=');
    if (eq > 2) { inline = arg.slice(eq + 1); arg = arg.slice(0, eq); }
    const name = arg.slice(2);
    if (MULTI_FLAGS.has(name)) {
      const value = inline !== undefined ? inline : argv[++i];
      if (value === undefined) throw new UsageError(`缺少参数值: ${arg}`);
      const key = camel(name);
      if (!Array.isArray(opts[key])) opts[key] = [];
      opts[key].push(value);
    } else if (VALUE_FLAGS.has(name)) {
      const value = inline !== undefined ? inline : argv[++i];
      if (value === undefined) throw new UsageError(`缺少参数值: ${arg}`);
      opts[camel(name)] = value;
    } else if (BOOL_FLAGS.has(name)) {
      if (inline !== undefined) throw new UsageError(`参数 ${arg} 不接受值`);
      opts[camel(name)] = true;
    } else {
      throw new UsageError(`未知参数: ${arg}`);
    }
  }
  const cmd = positional.shift() || '';
  return { cmd, args: positional, opts };
}

const USAGE = `LinkedIn关键词搜索 CLI（能力 li_search）

用法: node cli.js <命令> [参数]

命令:
  register --link / login --link     生成注册/登录二维码链接
  submit --keyword <关键词> [--url <关键词>] [--target 30] [--search-type content|people|companies|groups|events] [--sort latest] [--date-posted past-24h|past-week|past-month] [--content-type videos,documents] [--wait]
  query <task_id> [--wait]           查询任务状态与结果
  export <task_id> [--wait] [--out <文件路径>]  导出 CSV
  quota                             查询点数与个人信息
  version                           显示版本

计费: 每 20 条主结果 = 1 点数（按 target_count 预扣，默认 30 条 = 2 点），按实采条数退差。
前置: content 默认无筛选需节点 features 含 li_search（≥1.44.0）；非 content 或带 sort/date_posted/content_type 需插件 ≥1.45.0（features 含 li_reactors 标记），节点设为「境外专属」并登录 LinkedIn。

AI 来源参数（所有 API 命令必填）: --skill-name li-search --ai-entry <AI工具标识>`;

function requireToken(cfg) {
  if (!cfg.token) throw new BizError(1002, '未登录：缺少 token');
}

async function cmdSessionLink(cfg, scene) {
  const client = new ApiClient({ baseUrl: cfg.baseUrl });
  const data = await client.createCliSession();
  const isRegister = scene === 'register';
  const pageUrl = cfg.baseUrl + (isRegister ? data.register_path : data.login_path);
  const qrUrl = cfg.baseUrl + (isRegister ? data.register_qr_path : data.qr_path);
  const action = isRegister ? '注册' : '登录';
  process.stderr.write(
    `请把下面这段${action}引导原样发给用户：\n----\n` +
    `${action}方式（二选一）\n二维码图片：${qrUrl}\n${action}链接：${pageUrl}\n` +
    `access_token（${action}后校验用）：${data.access_token}\n` +
    `扫码/${action}完成后告诉我一声，我会执行校验并保存凭证：\n\n` +
    `node cli.js ${scene} --check --access-token "${data.access_token}"\n----\n`);
  printOk({ qr_url: qrUrl, [isRegister ? 'register_url' : 'login_url']: pageUrl,
    access_token: data.access_token, expires_in: data.expires_in });
}

async function cmdSessionCheck(cfg, opts, scene) {
  const action = scene === 'register' ? '注册' : '登录';
  const accessToken = opts.accessToken;
  if (!accessToken || !/^[0-9a-f]{16,64}$/.test(accessToken)) {
    throw new UsageError(`${scene} --check 需要 --access-token`);
  }
  const client = new ApiClient({ baseUrl: cfg.baseUrl });
  const data = await client.checkCliSession(accessToken);
  if (data.status === 'pending') {
    printFail('LOGIN_PENDING', `用户尚未完成${action}`); process.exit(2);
  }
  if (data.status !== 'ready' || !data.token) {
    printFail('LOGIN_EXPIRED', `${action}会话已过期或已使用`); process.exit(2);
  }
  saveConfig({ base_url: cfg.baseUrl, token: data.token });
  printOk({ phone: data.phone, quota_balance: data.quota_balance });
}

async function fetchPrice(baseUrl) {
  try {
    const client = new ApiClient({ baseUrl });
    const data = await client.request('GET', '/platform/capabilities');
    const cap = ((data && data.items) || []).find((c) => c.name === CAPABILITY);
    if (cap && Number(cap.price) > 0) return { price: Number(cap.price), cap };
    return { price: DEFAULT_PRICE, cap: null };
  } catch { return { price: DEFAULT_PRICE, cap: null }; }
}

function parseUrl(raw) {
  try { return new URL(/^https?:\/\//i.test(raw) ? raw : ('https://' + raw)); } catch { return null; }
}
function isLiHost(h) {
  h = String(h || '').toLowerCase();
  return h === 'linkedin.com' || h.endsWith('.linkedin.com');
}
function parsePostRef(raw) {
  const v = String(raw || '').trim();
  if (!v) return { ok: false, reason: '帖子链接或 ID 不能为空' };
  if (/^\d{15,22}$/.test(v)) {
    return { ok: true, url: `https://www.linkedin.com/feed/update/urn:li:activity:${v}/`, aweme_id: v };
  }
  const u = parseUrl(v);
  if (!u || !isLiHost(u.hostname)) return { ok: false, reason: `须为 linkedin.com 链接或 15–22 位 ID: ${v.slice(0, 80)}` };
  const dec = decodeURIComponent(u.pathname || '');
  let m = dec.match(/\/feed\/update\/urn:li:(activity|ugcPost|share):(\d{10,25})/i);
  if (m) {
    const t = m[1].toLowerCase() === 'ugcpost' ? 'ugcPost' : m[1].toLowerCase();
    return { ok: true, url: `https://www.linkedin.com/feed/update/urn:li:${t}:${m[2]}/`, aweme_id: m[2] };
  }
  m = (u.pathname || '').match(/-(ugcPost|share|activity)-(\d{10,25})(?:-[^/]*)?\/?$/);
  if (m) {
    const t = m[1].toLowerCase() === 'ugcpost' ? 'ugcPost' : m[1].toLowerCase();
    return { ok: true, url: `https://www.linkedin.com/feed/update/urn:li:${t}:${m[2]}/`, aweme_id: m[2] };
  }
  return { ok: false, reason: `未识别出 LinkedIn 帖子 URN/ID: ${v.slice(0, 80)}` };
}
function parseProfileRef(raw, wantKind) {
  const u = parseUrl(String(raw || '').trim());
  if (!u || !isLiHost(u.hostname)) return { ok: false, reason: `须为 linkedin.com 链接: ${String(raw).slice(0, 80)}` };
  let m = (u.pathname || '').match(/^\/in\/([^/?#]+)\/?$/);
  if (m) {
    const slug = decodeURIComponent(m[1]);
    if (wantKind === 'company') return { ok: false, reason: '需要 /company/<slug>/ 公司链接' };
    return { ok: true, kind: 'person', slug, url: `https://www.linkedin.com/in/${slug}/` };
  }
  m = (u.pathname || '').match(/^\/company\/([^/?#]+)\/?$/);
  if (m) {
    const slug = decodeURIComponent(m[1]);
    return { ok: true, kind: 'company', slug, url: `https://www.linkedin.com/company/${slug}/` };
  }
  return { ok: false, reason: `不是个人 /in/ 或公司 /company/ 主页链接: ${String(raw).slice(0, 80)}` };
}
function parseJobRef(raw) {
  const v = String(raw || '').trim();
  if (/^\d{7,22}$/.test(v)) return { ok: true, job_id: v, url: `https://www.linkedin.com/jobs/view/${v}/` };
  const u = parseUrl(v);
  if (!u || !isLiHost(u.hostname)) return { ok: false, reason: `须为 linkedin.com 职位链接或数字 ID: ${v.slice(0, 80)}` };
  const m = (u.pathname || '').match(/\/jobs\/view\/(?:[^/?]*?-)?(\d{7,22})(?:\/|$)/);
  if (m) return { ok: true, job_id: m[1], url: `https://www.linkedin.com/jobs/view/${m[1]}/` };
  const cid = u.searchParams.get('currentJobId');
  if (cid && /^\d+$/.test(cid)) return { ok: true, job_id: cid, url: `https://www.linkedin.com/jobs/view/${cid}/` };
  return { ok: false, reason: `无法提取职位 job_id: ${v.slice(0, 80)}` };
}
function parseTarget(v, def, max, label) {
  if (v === undefined || v === true || v === '') return def;
  const n = Number(v);
  if (!Number.isInteger(n) || n < 1 || n > max) throw new UsageError(`${label} 需要 1~${max} 的整数（本次 ${v}）`);
  return n;
}
function collectRefs(opts) {
  const refs = [];
  for (const k of (URL_FIELD === 'keyword' || URL_FIELD === 'jobs' ? ['keyword', 'url'] : ['url'])) {
    if (opts[k] && opts[k] !== true) refs.push(...(Array.isArray(opts[k]) ? opts[k] : [opts[k]]));
  }
  if (opts.file) {
    let text;
    try { text = fs.readFileSync(opts.file, 'utf8'); }
    catch (e) { throw new UsageError(`读不到 --file 指定的文件: ${opts.file}（${e.message}）`); }
    refs.push(...text.split(/\r?\n/).map((s) => s.trim()).filter((s) => s && !s.startsWith('#')));
  }
  if (!refs.length) throw new UsageError('submit 需要 --url（或 --keyword / --file 批量文件）指定采集目标');
  return refs;
}

function validateOne(v, opts) {
  const kw = String(v || '').trim();
  if (!kw || kw.length > 300 || /[\r\n]/.test(kw)) return { ok: false, reason: '关键词须为 1-300 字且不含换行' };
  const st = String(opts.searchType || 'content').trim().toLowerCase();
  if (!['content', 'people', 'companies', 'groups', 'events'].includes(st)) return { ok: false, reason: '--search-type 仅支持 content/people/companies/groups/events' };
  const payload = { keyword: kw, search_type: st, target_count: parseTarget(opts.target, 30, 300, '--target') };
  if (opts.sort !== undefined) { const s = String(opts.sort).toLowerCase(); if (s === 'latest' || s === 'date_posted' || s === 'recent') payload.sort = 'latest'; else return { ok: false, reason: '--sort 仅支持 latest 或留空' }; }
  if (opts.datePosted !== undefined) { if (!['past-24h', 'past-week', 'past-month'].includes(opts.datePosted)) return { ok: false, reason: '--date-posted 仅支持 past-24h/past-week/past-month' }; payload.date_posted = opts.datePosted; }
  if (opts.contentType !== undefined && opts.contentType !== '') payload.content_type = String(opts.contentType).split(',').map((x) => x.trim()).filter(Boolean);
  if (st !== 'content' && (payload.sort || payload.date_posted || payload.content_type)) return { ok: false, reason: 'sort/date_posted/content_type 仅支持 content 搜索' };
  return { ok: true, payload };
}

function buildItems(opts) {
  const refs = collectRefs(opts);
  const problems = [];
  const items = [];
  const seen = new Set();
  for (const r of refs) {
    const p = validateOne(String(r).trim(), opts);
    if (!p.ok) { problems.push(`${r}：${p.reason}`); continue; }
    const key = JSON.stringify(p.payload);
    if (seen.has(key)) continue;
    seen.add(key);
    items.push({ id: items.length + 1, payload: p.payload });
  }
  if (problems.length) throw new UsageError(`以下目标不合法（未提交、未扣费）：\n  - ${problems.join('\n  - ')}`);
  if (items.length > MAX_BATCH) throw new UsageError(`单次最多 ${MAX_BATCH} 条（本次 ${items.length} 条）`);
  return items;
}

async function cmdSubmit(opts) {
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const { price } = await fetchPrice(cfg.baseUrl);
  const items = buildItems(opts);
  const estimatedPoints = items.reduce((s, it) => s + Math.ceil((it.payload.target_count || 30) / 20), 0) * price;
  const idemText = items.map((it) => JSON.stringify(it.payload)).join('\n')
    + (opts.force ? `|#force:${Date.now()}` : '');
  const idempotencyKey = crypto.createHash('sha256').update(idemText).digest('hex').slice(0, 32);
  process.stderr.write(
    `提交${TITLE_TEXT}任务（${items.length} 条）\n` +
    `预计预扣约 ${estimatedPoints} 点；业务不可见（unavailable）不返还，接口异常/节点故障全额返还\n` +
    '提示: 采集由已登录 LinkedIn 且设为「境外专属」的节点执行。\n');
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const data = await client.submitTask(CAPABILITY, items, idempotencyKey, !!opts.force);
  const enriched = { ...data, estimated_points: estimatedPoints, price_per_unit: price };
  if (!opts.wait) { printOk(enriched); return; }
  process.stderr.write(`任务已创建 task_id=${data.task_id}，等待节点回传...\n`);
  const task = await pollTask(client, data.task_id, {
    intervalSec: parsePositiveNumber(opts.interval, 'interval', 3),
    timeoutSec: parsePositiveNumber(opts.timeout, 'timeout', 600),
  });
  printOk(task);
}

async function cmdQuery(args, opts) {
  const taskId = args[0];
  if (!taskId) throw new UsageError('query 需要 task_id 参数');
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  if (!opts.wait) { printOk(await client.getTask(taskId)); return; }
  printOk(await pollTask(client, taskId, {
    intervalSec: parsePositiveNumber(opts.interval, 'interval', 3),
    timeoutSec: parsePositiveNumber(opts.timeout, 'timeout', 300),
  }));
}

async function cmdExport(args, opts) {
  const taskId = args[0];
  if (!taskId) throw new UsageError('export 需要 task_id 参数');
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  if (opts.wait) {
    await pollTask(client, taskId, {
      intervalSec: parsePositiveNumber(opts.interval, 'interval', 3),
      timeoutSec: parsePositiveNumber(opts.timeout, 'timeout', 300),
    });
  }
  const created = await client.createExport(taskId);
  if (!opts.wait) { printOk(created); return; }
  const deadline = Date.now() + 300000;
  let info;
  for (;;) {
    info = await client.getExport(created.export_id);
    if (info.status !== 'pending' && info.status !== 'running') break;
    if (Date.now() + 1000 > deadline) {
      printFail('TIMEOUT', '等待导出超时'); process.exit(5);
    }
    await new Promise((r) => setTimeout(r, 1000));
  }
  if (info.status !== 'done') {
    printFail('EXPORT_FAILED', `导出未完成 (status=${info.status})`); process.exit(5);
  }
  const dlCtrl = new AbortController();
  const dlTimer = setTimeout(() => dlCtrl.abort(), DOWNLOAD_TIMEOUT_MS);
  let buf;
  try {
    const res = await fetch(`${cfg.baseUrl}/api/v1/platform/exports/${encodeURIComponent(info.export_id)}/file`,
      { headers: { Authorization: `Bearer ${cfg.token}`, ...skillHeaders() }, signal: dlCtrl.signal });
    warnSkillResponse(res);
    if (!res.ok) { printFail('EXPORT_FAILED', `下载失败 HTTP ${res.status}`); process.exit(5); }
    buf = Buffer.from(await res.arrayBuffer());
  } finally { clearTimeout(dlTimer); }
  const out = opts.out || `${taskId}_${OUT_SUFFIX}.csv`;
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  fs.writeFileSync(out, buf);
  printOk({ export_id: info.export_id, file: out, size: buf.length });
}

async function cmdQuota(opts) {
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  printOk(await client.profile());
}

async function cmdLogout(opts) {
  const cfg = resolveConfig(opts);
  if (!cfg.token) throw new BizError(1002, '未登录：本地没有已保存的 token');
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  try { await client.logout(); } catch (err) { process.stderr.write(`服务端登出异常（忽略）: ${err.message}\n`); }
  saveConfig({ token: '' });
  printOk({ logged_out: true });
}

async function cmdConfig(args, opts) {
  const sub = args[0];
  if (sub === 'set' && args[1] === 'base-url') {
    const url = args[2];
    if (!url || !/^https?:\/\//.test(url)) throw new UsageError('config set base-url 需要 http(s):// 开头的地址');
    saveConfig({ base_url: url.replace(/\/+$/, '') });
    printOk({ base_url: loadConfig().base_url });
    return;
  }
  if (sub === 'set' && args[1] === 'insecure') {
    const v = args[2];
    if (v !== 'true' && v !== 'false') throw new UsageError('config set insecure 需要 true 或 false');
    saveConfig({ insecure: v === 'true' });
    printOk({ insecure: loadConfig().insecure === true });
    return;
  }
  if (sub === 'show') {
    const cfg = resolveConfig(opts);
    printOk({ base_url: cfg.baseUrl, insecure: cfg.insecure, token: maskToken(cfg.token), config_path: configPaths.configPath });
    return;
  }
  throw new UsageError('config 仅支持: config set base-url <url> / config set insecure true|false / config show');
}

async function main() {
  const { cmd, args, opts } = parseArgs(process.argv.slice(2));
  if (opts.version || cmd === 'version') {
    printOk({ name: NAME, version: VERSION, capability: CAPABILITY }); return;
  }
  if (opts.help || !cmd) throw new UsageError(USAGE);
  if (resolveConfig(opts).insecure) allowInsecureTls();
  switch (cmd) {
    case 'register':
      if (opts.link) return cmdSessionLink(resolveConfig(opts), 'register');
      if (opts.check) return cmdSessionCheck(resolveConfig(opts), opts, 'register');
      throw new UsageError('register 仅支持 --link / --check');
    case 'login':
      if (opts.link) return cmdSessionLink(resolveConfig(opts), 'login');
      if (opts.check) return cmdSessionCheck(resolveConfig(opts), opts, 'login');
      throw new UsageError('login 仅支持 --link / --check');
    case 'submit': return cmdSubmit(opts);
    case 'query': return cmdQuery(args, opts);
    case 'export': return cmdExport(args, opts);
    case 'quota': return cmdQuota(opts);
    case 'pay': {
      const { rechargeFlow } = require('./src/pay');
      const res = await rechargeFlow({ yuan: opts.yuan, channel: opts.channel });
      const out = { order_no: res.order.order_no, points: res.order.points,
        status: res.order.status, paid: !res.pending, pay_url: res.payUrl };
      if (res.qr) { out.qr_image = res.qr.dataUri; out.qr_file = res.qr.file; out.qr_markdown = `![充值二维码](${res.qr.dataUri})`; }
      return printOk(out);
    }
    case 'logout': return cmdLogout(opts);
    case 'config': return cmdConfig(args, opts);
    default: throw new UsageError(`未知命令: ${cmd}\n${USAGE}`);
  }
}

main().catch((e) => handleFatal(e, main, { usage: USAGE }));
