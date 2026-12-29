#!/usr/bin/env node
'use strict';
/**
 * cli.js — X/Twitter 用户主页作品 CLI (能力: tw_user, 自包含)。
 *
 * 输入 X/Twitter 用户名 / 主页链接（每任务 1 个）+ 页数 + 标签页
 * （tweets / with_replies / media）→ 派发给**已登录 X/Twitter 且被管理端设为
 * 「采集境外/境外专属」**的采集节点（插件端 sites/twitter.js）→ 采集用户资料与
 * 作品列表 → 输出 CSV。
 *
 * 计费: 1 点数/页（每页约 20 条），按实采条数退差；零结果全额返还。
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

const NAME = 'tw-user';
const CAPABILITY = 'tw_user';
const VERSION = '1.0.0';
const DEFAULT_PRICE = 1;
const DOWNLOAD_TIMEOUT_MS = 60000;

const MODE = 'single';
const MAX_PAGES = 10;
const PER_UNIT = 20;
const OUT_SUFFIX = 'tw_user';
const TITLE_TEXT = 'X/Twitter用户主页作品';
const TABS = new Set(['tweets', 'with_replies', 'media']);
const TAB_TEXT = { tweets: '推文', with_replies: '含回复', media: '媒体' };

// 链接识别口径：必须与服务端 app/capabilities/_tw_engine.parse_user_ref 一致
const HOSTS = new Set(['x.com', 'www.x.com', 'mobile.x.com',
  'twitter.com', 'www.twitter.com', 'mobile.twitter.com']);
const RE_SCREEN = /^[A-Za-z0-9_]{1,15}$/;
const RESERVED_SCREEN = new Set(['i', 'home', 'explore', 'search', 'messages', 'notifications',
  'settings', 'intent', 'share', 'hashtag', 'login', 'signup', 'tos', 'privacy', 'compose']);

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['yuan', 'channel', 'file', 'interval', 'timeout', 'token', 'base-url',
  'access-token', 'out', 'pages', 'keyword', 'tab', 'mode', 'screen', 'skill-name', 'ai-entry']);
const BOOL_FLAGS = new Set(['wait', 'help', 'link', 'check', 'force', 'version']);
const MULTI_FLAGS = new Set(['url']);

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

const USAGE = `X/Twitter 用户主页作品 CLI（${TITLE_TEXT}）

用法: node cli.js <命令> [参数]

命令:
  register --link                   生成注册二维码/链接（推荐；注册即送 10 点数）
  register --check --access-token <串>  用户完成注册后确认并保存 token
  login --link                      生成登录二维码/链接（推荐）
  login --check --access-token <串> 用户完成授权后确认并保存 token
  submit --url <主页链接> [--tab tweets|with_replies|media] [--pages N] [--wait] [--timeout 秒]
  submit --screen <用户名> [--tab tweets|with_replies|media] [--pages N] [--wait] [--timeout 秒]
                                    提交用户主页作品采集任务（每任务 1 个用户，最多 ${MAX_PAGES} 页）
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
  --url     主页链接（每任务只收 1 个）：x.com/<用户名>（可带 /with_replies、/media 后缀）、
            twitter.com/<用户名>
  --screen  用户名（等价于 --url）：@elonmusk 或 elonmusk
  --tab     主页标签页：tweets（默认）/ with_replies（含回复）/ media（媒体）
  --pages   采集页数 1~${MAX_PAGES}（默认 1；每页约 ${PER_UNIT} 条）

计费: 每页 ${DEFAULT_PRICE} 点数（每页约 ${PER_UNIT} 条），按实采条数退差；零结果全额返还。
说明: 由已登录 X/Twitter 且设为「境外专属」的采集节点执行。

全局参数: --token <token>（临时覆盖）  --base-url <url>（默认 ${DEFAULT_BASE_URL}）

AI 来源参数（所有 API 命令必填）: --skill-name <本Skill名> --ai-entry <AI工具标识>`;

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
  const refs = Array.isArray(opts.url) ? opts.url.slice() : [];
  if (opts.screen && opts.screen !== true) refs.unshift(String(opts.screen));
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

function parseTab(v, fallback) {
  const t = String(v || '').trim().toLowerCase();
  if (!t) return fallback;
  const norm = t === 'replies' ? 'with_replies' : t;
  if (!TABS.has(norm)) {
    throw new UsageError(`--tab 只支持 tweets / with_replies / media（收到 ${v}）`);
  }
  return norm;
}

/** 与服务端 _tw_engine.parse_user_ref 同口径：返回 { ok, url, screen_name, tab, key, reason }。 */
function parseRef(raw, explicitTab) {
  const v = String(raw || '').trim();
  if (!v) return { ok: false, reason: '用户名或主页链接不能为空' };
  const bare = v.replace(/^@/, '');
  if (!/^http/i.test(v) && !v.includes('/') && RE_SCREEN.test(bare)) {
    if (RESERVED_SCREEN.has(bare.toLowerCase())) {
      return { ok: false, reason: '用户名不能为系统保留字' };
    }
    const url = `https://x.com/${bare}`;
    return { ok: true, url, screen_name: bare, tab: explicitTab || 'tweets', key: `${url}|${explicitTab || 'tweets'}` };
  }
  const urlIn = /^http/.test(v) ? v : `https://${v}`;
  let u;
  try {
    u = new URL(urlIn);
  } catch {
    return { ok: false, reason: `链接格式无法解析: ${v.slice(0, 80)}` };
  }
  const host = (u.hostname || '').toLowerCase();
  if (!HOSTS.has(host)) {
    return {
      ok: false,
      reason: '只支持 X/Twitter 主页链接（x.com/<用户名>）或 @用户名: '
        + `${v.slice(0, 80)}`,
    };
  }
  const segs = (u.pathname || '').split('/').filter((s) => s);
  if (!segs.length) return { ok: false, reason: '链接里没有用户名' };
  const screen = segs[0].replace(/^@/, '');
  if (RESERVED_SCREEN.has(screen.toLowerCase()) || !RE_SCREEN.test(screen)) {
    return {
      ok: false,
      reason: `链接里没有可识别的 X/Twitter 用户名（x.com/<用户名>）: ${v.slice(0, 80)}`,
    };
  }
  let tabFromUrl = '';
  if (segs.length > 1) {
    const s1 = segs[1].toLowerCase();
    if (s1 === 'with_replies' || s1 === 'replies') tabFromUrl = 'with_replies';
    else if (s1 === 'media' || s1 === 'tweets') tabFromUrl = s1;
  }
  const url = `https://x.com/${screen}`;
  const tab = explicitTab || tabFromUrl || 'tweets';
  return { ok: true, url, screen_name: screen, tab, key: `${url}|${tab}` };
}

function validateRefs(opts) {
  const refs = collectRefs(opts);
  if (!refs.length) {
    throw new UsageError('submit 需要 --url <X/Twitter 主页链接> 或 --screen <用户名>（该能力每个任务只采 1 个用户）');
  }
  const tabOpt = opts.tab ? parseTab(opts.tab, 'tweets') : '';
  const problems = [];
  const parsed = [];
  const seen = new Set();
  let dropped = 0;
  for (const r of refs) {
    const p = parseRef(r, tabOpt);
    if (!p.ok) { problems.push(`${r}：${p.reason}`); continue; }
    if (seen.has(p.key)) { dropped += 1; continue; }
    seen.add(p.key);
    parsed.push(p);
  }
  if (problems.length) {
    throw new UsageError(`以下链接不合法（未提交、未扣费）：\n  - ${problems.join('\n  - ')}`);
  }
  if (dropped > 0) {
    process.stderr.write(`[dedupe] 名单里有 ${dropped} 条重复用户，已合并，不重复扣费\n`);
  }
  if (parsed.length > 1) {
    throw new UsageError(`该能力每个任务只接受 1 个用户（本次 ${parsed.length} 个），请分多次提交`);
  }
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
  const items = [{
    id: 1,
    payload: { user_url: ref.url, tab: ref.tab, pages },
  }];
  const idemSource = `${ref.url}|${ref.tab}|${pages}|${price}`;
  const idemText = idemSource + (opts.force ? `|#force:${Date.now()}` : '');
  const idempotencyKey = crypto.createHash('sha256').update(idemText).digest('hex').slice(0, 32);

  process.stderr.write(
    `提交${TITLE_TEXT}任务（@${ref.screen_name}，标签页 ${TAB_TEXT[ref.tab]}，${pages} 页）\n` +
    `计费: 预扣 ${estimatedPoints} 点（每页 ${price} 点，约 ${PER_UNIT} 条/页）；` +
    '不足目标条数按实采退差，零结果全额返还\n' +
    `(幂等键 ${idempotencyKey}${opts.force ? ', force' : ''})...\n` +
    '提示: 采集由已登录 X/Twitter 且设为「境外专属」的节点执行。\n');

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
