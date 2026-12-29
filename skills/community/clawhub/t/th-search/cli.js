#!/usr/bin/env node
'use strict';
/**
 * cli.js — Reddit 关键词搜索 CLI (能力: rd_search, 自包含)。
 *
 * 输入关键词（或 Reddit 搜索链接）+ 搜索类型/排序等可选参数 + 份数（1~10 份，每页 20 条目标）→ 派发给**已登录 Reddit
 * 且被管理端设为「采集境外/境外专属」**的采集节点 → 采集搜索结果 → 输出 CSV。
 *
 * 计费: 1 点/20 条（unit=page20，price=1），预扣 pages 点，target_count=pages*50，
 * 按实采条数退差；真实零结果全额退差并成功返回。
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

const NAME = 'th-search';
const CAPABILITY = 'th_search';
const VERSION = '1.1.0';
const DEFAULT_PRICE = 1;
const DOWNLOAD_TIMEOUT_MS = 60000;

const MODE = 'keyword';
const MAX_PAGES = 10;
const PER_UNIT = 20;
const OUT_SUFFIX = 'th_search';
const TITLE_TEXT = 'Threads关键词搜索';

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['yuan', 'channel', 'interval', 'timeout', 'token', 'base-url',
  'access-token', 'out', 'pages', 'keyword', 'tab', 'search-url', 'tag-id', 'media-type',
  'exact-match', 'from-author', 'after-date', 'before-date', 'days', 'lookback-min-unixtime',
  'lookback-max-unixtime', 'community-tag-id', 'community-tag-name', 'trend-fbid', 'meta-place-id',
  'skill-name', 'ai-entry']);
const BOOL_FLAGS = new Set(['wait', 'help', 'link', 'check', 'force', 'version', 'include-sport-games']);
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

const USAGE = `Threads 关键词/用户搜索 CLI（top 综合 / recent 最新 / profiles 用户，1 点/20 条主结果）

用法: node cli.js <命令> [参数]

  submit --keyword <关键词> [--tab top|recent|profiles] [--tag-id <话题ID>] [--pages 1] [--wait] [--timeout 秒]
      或 --keyword <含 q 参数的 Threads 搜索链接>
      高级筛选（v1.40.0+）:
        --media-type <image|video|text>   媒体类型筛选
        --exact-match <true|false>        精确匹配（显式给 true 或 false 才下发）
        --from-author <用户名>            限定作者（可带 @）
        --after-date <YYYY-MM-DD>         起始日期（兼容 YYYYMMDD）
        --before-date <YYYY-MM-DD>        截止日期（兼容 YYYYMMDD）
        --days <1..3650>                  回溯天数（未给 after-date 时按当前 UTC 时间向前推）
        --lookback-min-unixtime <秒>      起始 unix 时间戳（仅在未显式给 after-date 时生效）
        --lookback-max-unixtime <秒>      截止 unix 时间戳（仅在未显式给 before-date 时生效）
        --community-tag-id <正整数>       社区标签 ID（无前导零；与 community-tag-name 配合）
        --community-tag-name <名称>       社区标签名（最长 80 字符）
        --trend-fbid <数字ID>             趋势 ID（trend_fbid）
        --meta-place-id <地点ID>          地点 ID（字母数字._-，最长 64 位）
        --include-sport-games             包含体育比赛内容
  query <task_id> [--wait]    查询任务结果
  export <task_id> [--wait] [--out 文件.csv]  导出 CSV（含帖子/用户/社区卡多段明细）
  quota                       查询点数与个人信息

计费: 每 20 条主结果 = 1 点数，按 pages 预扣，按实采条数退差；真实零结果全额退差。
tab=top/recent 主结果为帖子（落 th_search_items）；tab=profiles 主结果为用户卡（落 th_search_users）。
日期窗口倒挂时服务端与插件均清空日期窗口（window_cleared=true），不报错。
需境外专属节点浏览器已登录 Threads（插件 v1.40.0+）。

AI 来源参数（所有 API 命令必填）: --skill-name th-search --ai-entry <AI工具标识>`;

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

const TH_SEARCH_TABS = ['top', 'recent', 'profiles'];
function optStr(v) {
  if (v === undefined || v === null || v === '') return '';
  if (v === true) throw new UsageError('该参数需要指定值，不能裸写开关');
  return String(v).trim();
}
function buildSearchPayload(opts) {
  let k = String(opts.keyword || '').trim();
  let searchUrl = String(opts.searchUrl || '').trim();
  if (!searchUrl && opts.url) searchUrl = String(Array.isArray(opts.url) ? opts.url[0] : opts.url).trim();
  const first = k || searchUrl;
  if (!first) throw new UsageError('需要 --keyword <关键词或 Threads 搜索链接>');
  if (/^https?:\/\//i.test(first) || /(^|\.)threads\.(com|net)\//i.test(first)) {
    const raw = /^https?:\/\//i.test(first) ? first : `https://${first}`;
    let u;
    try { u = new URL(raw); } catch { throw new UsageError(`链接无法解析: ${first}`); }
    if (!(u.hostname === 'threads.com' || u.hostname.endsWith('.threads.com')
          || u.hostname === 'threads.net' || u.hostname.endsWith('.threads.net'))) {
      throw new UsageError('搜索链接 host 必须是 threads.com 域');
    }
    if (!u.searchParams.get('q') && !k) throw new UsageError('Threads 搜索链接缺少 q 参数');
    if (!k) k = u.searchParams.get('q').trim();
    searchUrl = u.toString();
  }
  if (k.length > 200) throw new UsageError('关键词最多 200 字');
  const tab = String(opts.tab || 'top').trim().toLowerCase();
  const tabAlias = { latest: 'recent', default: 'top', profile: 'profiles', user: 'profiles', users: 'profiles' };
  const normTab = tabAlias[tab] || tab;
  if (!TH_SEARCH_TABS.includes(normTab)) {
    throw new UsageError('--tab 只支持 top / recent / profiles（profiles 为搜用户）');
  }
  const pages = parsePages(opts.pages);
  const payload = { keyword: k, tab: normTab, pages };
  if (searchUrl) payload.search_url = searchUrl;
  const tagId = optStr(opts.tagId);
  if (tagId) payload.tag_id = tagId;
  const mt = optStr(opts.mediaType).toLowerCase();
  if (mt) {
    const mtMap = { image: 'image', photo: 'image', photos: 'image', images: 'image', video: 'video', videos: 'video', text: 'text' };
    if (!mtMap[mt]) throw new UsageError('--media-type 只支持 image / video / text');
    payload.media_type = mtMap[mt];
  }
  const em = optStr(opts.exactMatch).toLowerCase();
  if (em) {
    if (!['true', 'false', '1', '0'].includes(em)) throw new UsageError('--exact-match 只支持 true 或 false');
    payload.exact_match = em === 'true' || em === '1';
  }
  const fa = optStr(opts.fromAuthor);
  if (fa) payload.from_author = fa;
  const ad = optStr(opts.afterDate);
  const bd = optStr(opts.beforeDate);
  if (ad) payload.after_date = ad;
  if (bd) payload.before_date = bd;
  const daysRaw = optStr(opts.days);
  if (daysRaw) {
    const d = Number(daysRaw);
    if (!Number.isInteger(d) || d < 1 || d > 3650) throw new UsageError('--days 需要 1~3650 的整数');
    payload.days = d;
  }
  const lm = optStr(opts.lookbackMinUnixtime);
  const lmax = optStr(opts.lookbackMaxUnixtime);
  for (const [val, key, flag] of [[lm, 'lookback_min_unixtime', '--lookback-min-unixtime'], [lmax, 'lookback_max_unixtime', '--lookback-max-unixtime']]) {
    if (val) {
      const n = Number(val);
      if (!Number.isInteger(n) || n < 0 || n > 2147483647) throw new UsageError(`${flag} 需要 0~2147483647 的整数秒`);
      payload[key] = n;
    }
  }
  const ctid = optStr(opts.communityTagId);
  const ctn = optStr(opts.communityTagName);
  if (ctid) {
    if (!/^[1-9]\d*$/.test(ctid)) throw new UsageError('--community-tag-id 需要无前导零的正整数');
    payload.community_tag_id = ctid;
  }
  if (ctn) payload.community_tag_name = ctn;
  const tf = optStr(opts.trendFbid);
  if (tf) payload.trend_fbid = tf;
  const mp = optStr(opts.metaPlaceId);
  if (mp) payload.meta_place_id = mp;
  if (opts.includeSportGames) payload.include_sport_games = true;
  return payload;
}

async function cmdSubmit(opts) {
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const { price } = await fetchPrice(cfg.baseUrl);
  const payload = buildSearchPayload(opts);
  const label = payload.keyword || payload.search_url;
  const pages = payload.pages;
  const estimatedPoints = pages * price;
  const items = [{ id: 1, payload }];
  const idemSource = `${JSON.stringify(payload)}|${price}`;
  const idemText = idemSource + (opts.force ? `|#force:${Date.now()}` : '');
  const idempotencyKey = crypto.createHash('sha256').update(idemText).digest('hex').slice(0, 32);

  process.stderr.write(
    `提交${TITLE_TEXT}任务（关键词「${label}」，${pages} 页）\n` +
    `计费: 1 点/${PER_UNIT} 条（unit=page20），预扣 ${estimatedPoints} 点，target_count=${pages * PER_UNIT}；` +
    '按实采条数退差，真实零结果全额退差\n' +
    `(幂等键 ${idempotencyKey}${opts.force ? ', force' : ''})...\n` +
    '提示: 采集由已登录 Threads 且设为「采集境外」（境外专属）的节点执行（插件需 v1.40.0+）。\n');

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
    timeoutSec: parsePositiveNumber(opts.timeout, 'timeout', 600),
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
