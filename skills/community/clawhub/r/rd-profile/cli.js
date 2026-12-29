#!/usr/bin/env node
'use strict';
/**
 * cli.js — Reddit 主页作品 CLI (能力: rd_profile, 自包含)。
 *
 * 输入 Reddit 博主主页链接 / @username 或帖子/Reel 链接（每任务 1 个）+ 页数（1~10）→
 * 派发给**已登录 Reddit 且被管理端设为「采集境外/境外专属」**的采集节点 →
 * 采集主页作品列表（若给帖子链接，插件会先解析作者再进主页）→ 输出 CSV。
 *
 * 计费: 1 点/20 条（unit=page20，price=1），预扣 pages 点，target_count=pages*20，
 * 按实采条数退差；零结果全额返还。
 *
 * 输出规约: stdout 只输出 JSON, 提示走 stderr。
 * 退出码: 0 成功 / 1 参数错误 / 2 认证失败 / 3 点数不足 / 4 网络错误 / 5 其它。
 */
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { ApiClient, BizError, allowInsecureTls, skillHeaders, warnSkillResponse } = require('./src/client');
const { loadConfig, saveConfig, resolveConfig, maskToken, configPaths, DEFAULT_BASE_URL } = require('./src/config');
const {
  UsageError, printOk, printFail, pollTask, parsePositiveNumber,
} = require('./src/output');
const { handleFatal } = require('./src/pay');

const NAME = 'rd-profile';
const CAPABILITY = 'rd_profile';
const VERSION = '1.0.3';
const DEFAULT_PRICE = 1;
const DOWNLOAD_TIMEOUT_MS = 60000;

const MODE = 'single';
const MAX_PAGES = 10;
const PER_UNIT = 20;
const OUT_SUFFIX = 'rd_profile';
const TITLE_TEXT = 'Reddit主页作品';

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['yuan', 'channel', 'file', 'interval', 'timeout', 'token', 'base-url',
  'access-token', 'out', 'pages', 'profile-url', 'url', 'keyword', 'tab', 'sort', 't', 'flair', 'wiki-page', 'skill-name', 'ai-entry']);
const BOOL_FLAGS = new Set(['wait', 'help', 'link', 'check', 'force', 'version']);
const MULTI_FLAGS = new Set();

function camel(s) {
  return s.replace(/-([a-z])/g, (_, c) => c.toUpperCase());
}

function parseArgs(argv) {
  const opts = {};
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    let arg = argv[i];
    if (!arg.startsWith('-')) {
      positional.push(arg);
      continue;
    }
    if (!arg.startsWith('--')) throw new UsageError(`未知参数: ${arg}`);
    let inline;
    const eq = arg.indexOf('=');
    if (eq > 2) {
      inline = arg.slice(eq + 1);
      arg = arg.slice(0, eq);
    }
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

const USAGE = `Reddit 主页作品 CLI（${TITLE_TEXT}）

用法: node cli.js <命令> [参数]

命令:
  register --link                   生成注册二维码/链接（推荐；注册即送 10 点数）
  register --check --access-token <串>  用户完成注册后确认并保存 token
  login --link                      生成登录二维码/链接（推荐）
  login --check --access-token <串> 用户完成授权后确认并保存 token
  submit --profile-url <主页/Wiki链接、用户名或r/社区> [--tab overview|submitted|comments] [--sort S] [--t T] [--flair F] [--wiki-page P] [--pages N] [--wait]
                                    提交主页作品采集任务（--url 为 --profile-url 的别名；
                                    每任务只收 1 个，最多 ${MAX_PAGES} 页）
  query <task_id> [--wait]          查询任务状态与结果
  export <task_id> [--wait] [--out <文件路径>] [--timeout 秒]
                                    导出任务结果 CSV（保留 7 天）
  quota                             查询点数与个人信息
  pay                               扫码充值点数（终端出二维码，付完自动继续）
  logout                            登出当前账号
  config set base-url <url>         设置后端服务地址
  config set insecure true|false    忽略 HTTPS 证书校验（自签证书时开）
  config show                       查看当前配置（token 脱敏）
  version                           显示版本

提交参数:
  --profile-url  Reddit 用户主页链接（/user/<名>/ 或 /u/<名>/，可含 /submitted/、/comments/）、
                 社区链接（/r/<社区>/，可含 /<sort>/ 或 /wiki/<页面>/）、用户名、@username、u/<名> 或 r/<社区>；
                 --url 为别名（每任务 1 个）。保留链接中的子路径与 t/sort/f 查询供后端推导
  --tab          可选：用户主页标签 overview（默认）/ submitted / comments（仅用户明确查看该主页对应标签时使用）
  --sort         可选排序：用户 new/hot/top；社区 best/hot/new/top/rising/controversial
  --t            可选时间范围：hour/day/week/month/year/all（overview 不拼入 URL）
  --flair        可选社区帖子 Flair 筛选文本（仅社区普通模式）
  --wiki-page    可选社区 Wiki 页面路径（如 index 或 about/rules；填写后进入 Wiki 模式并忽略社区 sort/t/flair）
  --pages        采集页数 1~${MAX_PAGES}（默认 1；计费目标条数 target_count = pages × ${PER_UNIT}）

计费: 1 点/20 条（unit=page20，price=1），预扣 pages 点，target_count=pages*20；按实采条数退差，零结果全额返还。
说明: 由已登录 Reddit 且设为「采集境外」（境外专属）的采集节点执行；正文列名为 description。

全局参数: --token <token>（临时覆盖）  --base-url <url>（默认 ${DEFAULT_BASE_URL}）

AI 来源参数（所有 API 命令必填）: --skill-name rd-profile --ai-entry <AI工具标识>`;

// ---------------------------------------------------------------- 公共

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
    `请把下面这段${action}引导原样发给用户：\n` +
    '----\n' +
    (isRegister
      ? '需要先注册账号（注册即送 10 免费点数，不注册无法使用采集服务）。请用手机扫码或打开链接注册：\n\n'
      : '需要先登录。请用手机扫码或打开链接登录账号：\n\n') +
    `${action}方式（二选一）\n` +
    `二维码图片：${qrUrl}\n` +
    `${action}链接：${pageUrl}\n` +
    `access_token（${action}后校验用）：${data.access_token}\n` +
    `扫码/${action}完成后告诉我一声，我会执行校验并保存凭证：\n\n` +
    `node cli.js ${scene} --check --access-token "${data.access_token}"\n` +
    '----\n');
  printOk({
    qr_url: qrUrl,
    [isRegister ? 'register_url' : 'login_url']: pageUrl,
    access_token: data.access_token,
    expires_in: data.expires_in,
  });
}

async function cmdSessionCheck(cfg, opts, scene) {
  const action = scene === 'register' ? '注册' : '登录';
  const accessToken = opts.accessToken;
  if (!accessToken || !/^[0-9a-f]{16,64}$/.test(accessToken)) {
    throw new UsageError(`${scene} --check 需要 --access-token（${scene} --link 下发的十六进制串）`);
  }
  const client = new ApiClient({ baseUrl: cfg.baseUrl });
  const data = await client.checkCliSession(accessToken);
  if (data.status === 'pending') {
    printFail('LOGIN_PENDING', `用户尚未完成${action}，请提醒用户完成扫码/链接${action}后再执行本命令`);
    process.exit(2);
  }
  if (data.status !== 'ready' || !data.token) {
    printFail('LOGIN_EXPIRED', `${action}会话已过期或已使用，请重新执行 ${scene} --link 发起${action}`);
    process.exit(2);
  }
  saveConfig({ base_url: cfg.baseUrl, token: data.token });
  process.stderr.write(`${action}成功，token 已保存到配置文件\n`);
  printOk({ phone: data.phone, quota_balance: data.quota_balance });
}

// ---------------------------------------------------------------- 提交

async function fetchPrice(baseUrl) {
  try {
    const client = new ApiClient({ baseUrl });
    const data = await client.request('GET', '/platform/capabilities');
    const cap = ((data && data.items) || []).find((c) => c.name === CAPABILITY);
    if (cap && Number(cap.price) > 0) return { price: Number(cap.price), cap };
    return { price: DEFAULT_PRICE, cap: null };
  } catch {
    return { price: DEFAULT_PRICE, cap: null };
  }
}

function collectRefs(opts) {
  const refs = [];
  if (opts.profileUrl) refs.push(opts.profileUrl);
  if (opts.url) refs.push(opts.url);
  if (opts.file) {
    let text;
    try {
      text = fs.readFileSync(opts.file, 'utf8');
    } catch (e) {
      throw new UsageError(`读不到 --file 指定的文件: ${opts.file}（${e.message}）`);
    }
    refs.push(...text.split(/\r?\n/).map((s) => s.trim()).filter((s) => s && !s.startsWith('#')));
  }
  return refs;
}

function parsePages(v) {
  if (v === undefined || v === null || v === true) return 1;
  const n = Number(v);
  if (!Number.isFinite(n) || n < 1 || Math.trunc(n) !== n) {
    throw new UsageError(`--pages 需要 1~${MAX_PAGES} 的整数`);
  }
  if (n > MAX_PAGES) {
    throw new UsageError(`--pages 最大 ${MAX_PAGES} 页（本次 ${n} 页），请减少页数后重试`);
  }
  return n;
}

/** Reddit 用户/社区主页或用户名、r/<社区> 校验：返回 { ok, url, key, reason }。 */
const RD_RESERVED = new Set(['r','u','user','users','comments','search','explore','submit','login','register','logout','settings','help','about','popular','all','home']);
function parseRef(raw) {
  const v = String(raw || '').trim();
  if (!v) return { ok: false, reason: '主页链接或用户名不能为空' };
  if (/^https?:\/\//i.test(v) || /(^|\.)reddit\.com\//i.test(v)) {
    let u;
    try { u = new URL(/^https?:\/\//i.test(v) ? v : `https://${v}`); } catch { return { ok: false, reason: `链接无法解析: ${v.slice(0,80)}` }; }
    const host = (u.hostname || '').toLowerCase();
    if (!(host === 'reddit.com' || host.endsWith('.reddit.com'))) return { ok: false, reason: `只支持 reddit.com 链接: ${v.slice(0,80)}` };
    const p = u.pathname || '';
    const tail = `${u.pathname || ''}${u.search || ''}`;
    let m = p.match(/^\/r\/([^/?#]+)(?:\/.*)?$/i);
    if (m && /^[A-Za-z0-9_]{2,21}$/.test(m[1]) && !RD_RESERVED.has(m[1].toLowerCase())) {
      const base = `https://www.reddit.com/r/${m[1]}/`;
      const isRoot = /^\/r\/[^/]+\/?$/i.test(p);
      return { ok: true, url: isRoot ? (base + (u.search || '')) : `https://www.reddit.com${tail}`, key: base.toLowerCase() };
    }
    m = p.match(/^\/(?:user|u)\/([^/?#]+)(?:\/.*)?$/i);
    if (m && /^[A-Za-z0-9_-]{2,20}$/.test(m[1]) && !RD_RESERVED.has(m[1].toLowerCase())) {
      const base = `https://www.reddit.com/user/${m[1]}/`;
      const isRoot = /^\/(?:user|u)\/[^/]+\/?$/i.test(p);
      return { ok: true, url: isRoot ? (base + (u.search || '')) : `https://www.reddit.com${tail}`, key: base.toLowerCase() };
    }
    return { ok: false, reason: `链接需为 /user/<名>/ 或 /r/<社区>/: ${v.slice(0,80)}` };
  }
  let name = v.replace(/^@/, '').replace(/^\/+/, '');
  let sub = false;
  let m = name.match(/^r\/([^/]+)(?:\/.+)?$/i);
  if (m) {
    sub = true;
    const rest = name.slice(m[1].length);
    if (/^[A-Za-z0-9_]{2,21}$/.test(m[1]) && !RD_RESERVED.has(m[1].toLowerCase())) {
      const base = `https://www.reddit.com/r/${m[1]}/`;
      return { ok: true, url: (rest && rest !== '/' ? `https://www.reddit.com/r/${m[1]}${rest}` : base), key: base.toLowerCase() };
    }
  }
  else if ((m = name.match(/^(?:user|u)\/([^/]+)$/i))) { name = m[1]; }
  if (sub && /^[A-Za-z0-9_]{2,21}$/.test(name) && !RD_RESERVED.has(name.toLowerCase())) {
    const clean = `https://www.reddit.com/r/${name}/`;
    return { ok: true, url: clean, key: clean.toLowerCase() };
  }
  if (/^[A-Za-z0-9_-]{2,20}$/.test(name) && !RD_RESERVED.has(name.toLowerCase())) {
    const clean = `https://www.reddit.com/user/${name}/`;
    return { ok: true, url: clean, key: clean.toLowerCase() };
  }
  return { ok: false, reason: `无法识别为 Reddit 用户名或社区: ${v.slice(0,80)}` };
}

function validateRefs(opts) {
  const refs = collectRefs(opts);
  if (!refs.length) {
    throw new UsageError('submit 需要 --profile-url <Reddit 用户/社区主页链接、用户名或 r/<社区>>');
  }
  const parsed = [];
  const seen = new Set();
  for (const r of refs) {
    const p = parseRef(r);
    if (!p.ok) throw new UsageError(`链接不合法（未提交、未扣费）：${r}：${p.reason}`);
    if (!seen.has(p.key)) { seen.add(p.key); parsed.push(p); }
  }
  if (parsed.length > 1) throw new UsageError('该能力每个任务只接受 1 个主页，请分多次提交');
  return parsed;
}

async function cmdSubmit(opts) {
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const { price } = await fetchPrice(cfg.baseUrl);
  const parsed = validateRefs(opts);
  const ref = parsed[0];
  const pages = parsePages(opts.pages);
  const estimatedPoints = pages * price;
  const payload = { profile_url: ref.url, pages };
  if (opts.tab !== undefined && opts.tab !== true) {
    const tab = String(opts.tab).trim().toLowerCase();
    if (!['overview', 'submitted', 'comments'].includes(tab)) {
      throw new UsageError('--tab 只支持 overview / submitted / comments');
    }
    payload.tab = tab;
  } else if (opts.tab === true) {
    throw new UsageError('--tab 需要指定值: overview / submitted / comments');
  }
  const sort = String(opts.sort || '').trim().toLowerCase();
  if (sort) payload.sort = sort;
  const t = String(opts.t || '').trim().toLowerCase();
  if (t) {
    if (!['hour', 'day', 'week', 'month', 'year', 'all'].includes(t)) {
      throw new UsageError('--t 只支持 hour / day / week / month / year / all');
    }
    payload.t = t;
  }
  const flair = String(opts.flair || '').trim().slice(0, 80);
  if (flair) payload.flair = flair;
  const wikiPage = String(opts['wiki-page'] !== undefined ? opts['wiki-page'] : (opts.wikiPage || '')).trim();
  if (opts['wiki-page'] === true) throw new UsageError('--wiki-page 需要指定值');
  if (wikiPage) payload.wiki_page = wikiPage;
  const items = [{ id: 1, payload }];
  const idemSource = `${JSON.stringify(payload)}|${price}`;
  const idemText = idemSource + (opts.force ? `|#force:${Date.now()}` : '');
  const idempotencyKey = crypto.createHash('sha256').update(idemText).digest('hex').slice(0, 32);

  process.stderr.write(
    `提交${TITLE_TEXT}任务（${ref.url}，${pages} 页）\n` +
    `计费: 1 点/${PER_UNIT} 条（unit=page20），预扣 ${estimatedPoints} 点，target_count=${pages * PER_UNIT}；` +
    '按实采条数退差，零结果全额返还\n' +
    `(幂等键 ${idempotencyKey}${opts.force ? ', force' : ''})...\n` +
    '提示: 采集由已登录 Reddit 且设为「采集境外」（境外专属）的节点执行；若给帖子链接会先解析作者再进主页。\n');

  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const data = await client.submitTask(CAPABILITY, items, idempotencyKey, !!opts.force);

  const enriched = { ...data, estimated_points: estimatedPoints, price_per_unit: price };
  if (!opts.wait) {
    printOk(enriched);
    return;
  }
  process.stderr.write(`任务已创建 task_id=${data.task_id}，等待节点回传...\n`);
  const task = await pollTask(client, data.task_id, {
    intervalSec: parsePositiveNumber(opts.interval, 'interval', 3),
    timeoutSec: parsePositiveNumber(opts.timeout, 'timeout', 300),
  });
  const r0 = (task.items && task.items[0] && task.items[0].result) || {};
  process.stderr.write(
    `任务完成: status=${task.status}，实采 ${r0.collected_count || 0} 条，`
    + '请查看 result 里的 settle_charged(实收点数)/refunded_diff(退差点数) 如实汇报给用户。\n');
  printOk(task);
}

async function cmdQuery(args, opts) {
  const taskId = args[0];
  if (!taskId) throw new UsageError('query 需要 task_id 参数');
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  if (!opts.wait) {
    printOk(await client.getTask(taskId));
    return;
  }
  const task = await pollTask(client, taskId, {
    intervalSec: parsePositiveNumber(opts.interval, 'interval', 3),
    timeoutSec: parsePositiveNumber(opts.timeout, 'timeout', 300),
  });
  printOk(task);
}

async function cmdExport(args, opts) {
  const taskId = args[0];
  if (!taskId) throw new UsageError('export 需要 task_id 参数');
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });

  if (opts.wait) {
    process.stderr.write(`等待任务 ${taskId} 完成...\n`);
    await pollTask(client, taskId, {
      intervalSec: parsePositiveNumber(opts.interval, 'interval', 3),
      timeoutSec: parsePositiveNumber(opts.timeout, 'timeout', 300),
    });
  }

  const created = await client.createExport(taskId);
  if (!opts.wait) {
    printOk(created);
    return;
  }
  process.stderr.write(`导出任务已创建 export_id=${created.export_id}，等待生成...\n`);
  const timeoutSec = 300;
  const deadline = Date.now() + timeoutSec * 1000;
  let info;
  for (;;) {
    info = await client.getExport(created.export_id);
    if (info.status !== 'pending' && info.status !== 'running') break;
    if (Date.now() + 1000 > deadline) {
      printFail('TIMEOUT', `等待导出超时（${timeoutSec}s），导出仍为 ${info.status} 状态，可稍后重试 export ${taskId}`);
      process.exit(5);
    }
    await new Promise((r) => setTimeout(r, 1000));
  }
  if (info.status !== 'done') {
    printFail('EXPORT_FAILED', `导出未完成 (status=${info.status}), 请稍后重试`);
    process.exit(5);
  }
  const dlCtrl = new AbortController();
  const dlTimer = setTimeout(() => dlCtrl.abort(), DOWNLOAD_TIMEOUT_MS);
  let buf;
  try {
    const res = await fetch(`${cfg.baseUrl}/api/v1/platform/exports/${encodeURIComponent(info.export_id)}/file`,
      { headers: { Authorization: `Bearer ${cfg.token}`, ...skillHeaders() }, signal: dlCtrl.signal });
    warnSkillResponse(res);
    if (!res.ok) {
      printFail('EXPORT_FAILED', `下载失败 HTTP ${res.status}`);
      process.exit(5);
    }
    buf = Buffer.from(await res.arrayBuffer());
  } catch (err) {
    printFail('EXPORT_FAILED', err && err.name === 'AbortError'
      ? `下载超时（${DOWNLOAD_TIMEOUT_MS / 1000}s），请检查网络后重试 export ${taskId}`
      : `下载失败: ${err && err.message ? err.message : err}`);
    process.exit(5);
  } finally {
    clearTimeout(dlTimer);
  }
  const out = opts.out || `${taskId}_${OUT_SUFFIX}.csv`;
  try {
    fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  } catch { /* 目录已存在 */ }
  if (fs.existsSync(out)) {
    process.stderr.write(`[warn] 目标文件已存在，将覆盖: ${out}\n`);
  }
  fs.writeFileSync(out, buf);
  process.stderr.write(`已下载: ${out}\n`);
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
  try {
    await client.logout();
  } catch (err) {
    process.stderr.write(`服务端登出异常（已忽略，继续清除本地 token）: ${err.message}\n`);
  }
  saveConfig({ token: '' });
  process.stderr.write('已登出，本地 token 已清除；可执行 login --link 登录其他账号\n');
  printOk({ logged_out: true });
}

async function cmdConfig(args, opts) {
  const sub = args[0];
  if (sub === 'set' && args[1] === 'base-url') {
    const url = args[2];
    if (!url || !/^https?:\/\//.test(url)) throw new UsageError('config set base-url 需要 http(s):// 开头的地址');
    saveConfig({ base_url: url.replace(/\/+$/, '') });
    process.stderr.write(`base_url 已保存到 ${configPaths.configPath}\n`);
    printOk({ base_url: loadConfig().base_url });
    return;
  }
  if (sub === 'set' && args[1] === 'insecure') {
    const v = args[2];
    if (v !== 'true' && v !== 'false') throw new UsageError('config set insecure 需要 true 或 false');
    saveConfig({ insecure: v === 'true' });
    process.stderr.write(`insecure 已保存到 ${configPaths.configPath}\n`);
    printOk({ insecure: loadConfig().insecure === true });
    return;
  }
  if (sub === 'show') {
    const cfg = resolveConfig(opts);
    printOk({
      base_url: cfg.baseUrl,
      insecure: cfg.insecure,
      token: maskToken(cfg.token),
      config_path: configPaths.configPath,
    });
    return;
  }
  throw new UsageError('config 仅支持: config set base-url <url> / config set insecure true|false / config show');
}

// ---------------------------------------------------------------- 入口

async function main() {
  const { cmd, args, opts } = parseArgs(process.argv.slice(2));
  if (opts.version) {
    printOk({ name: NAME, version: VERSION, capability: CAPABILITY });
    return;
  }
  if (opts.help || !cmd) throw new UsageError('缺少命令');
  if (resolveConfig(opts).insecure) allowInsecureTls();
  switch (cmd) {
    case 'version': return printOk({ name: NAME, version: VERSION, capability: CAPABILITY });
    case 'register':
      if (opts.link) return cmdSessionLink(resolveConfig(opts), 'register');
      if (opts.check) return cmdSessionCheck(resolveConfig(opts), opts, 'register');
      throw new UsageError('register 仅支持 --link / --check (终端注册会被 2003 拒绝)');
    case 'login':
      if (opts.link) return cmdSessionLink(resolveConfig(opts), 'login');
      if (opts.check) return cmdSessionCheck(resolveConfig(opts), opts, 'login');
      throw new UsageError('login 仅支持 --link / --check (终端登录会被 2003 拒绝)');
    case 'submit': return cmdSubmit(opts);
    case 'query': return cmdQuery(args, opts);
    case 'export': return cmdExport(args, opts);
    case 'quota': return cmdQuota(opts);
    case 'pay': {
      const { rechargeFlow } = require('./src/pay');
      const res = await rechargeFlow({ yuan: opts.yuan, channel: opts.channel });
      const out = { order_no: res.order.order_no, points: res.order.points,
        status: res.order.status, paid: !res.pending, pay_url: res.payUrl };
      if (res.qr) {
        out.qr_image = res.qr.dataUri;
        out.qr_file = res.qr.file;
        out.qr_markdown = `![充值二维码](${res.qr.dataUri})`;
      }
      return printOk(out);
    }
    case 'logout': return cmdLogout(opts);
    case 'config': return cmdConfig(args, opts);
    default: throw new UsageError(`未知命令: ${cmd}`);
  }
}

main().catch((e) => handleFatal(e, main, { usage: USAGE }));
