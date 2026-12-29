#!/usr/bin/env node
'use strict';
/**
 * cli.js — cli.js — TikTok 关键词搜索 CLI（能力: tt_search，自包含）。tab 支持 video/top/user/photo，不支持 live。
 */
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { ApiClient, BizError, allowInsecureTls, skillHeaders, warnSkillResponse } = require('./src/client');
const { loadConfig, saveConfig, resolveConfig, maskToken, configPaths, DEFAULT_BASE_URL } = require('./src/config');
const {
  UsageError, printOk, printFail, exitWithError, pollTask, parsePositiveNumber,
} = require('./src/output');
const { handleFatal } = require('./src/pay');

const NAME = 'tt-search';
const CAPABILITY = 'tt_search';
const VERSION = '1.0.0';
const DEFAULT_PRICE = 1;
const DOWNLOAD_TIMEOUT_MS = 60000;

const MODE = 'keyword';
const MAX_PAGES = 10;
const PER_UNIT = 20;
const OUT_SUFFIX = 'tt_search';
const TITLE_TEXT = 'TikTok关键词搜索';

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(["yuan", "channel", "file", "interval", "timeout", "token", "base-url", "access-token", "out", "skill-name", "ai-entry", "keyword", "search-url", "tab", "url", "pages"]);
const BOOL_FLAGS = new Set(["wait", "help", "link", "check", "force", "version", "include-trending"]);
const MULTI_FLAGS = new Set([]);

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

const USAGE = `TikTok 关键词搜索 CLI（1 点/20 条主结果，按实采退差）

用法: node cli.js submit --keyword <关键词> [--tab video|top|user|photo] [--pages 1~10]
                          [--include-trending] [--search-url <带q=的链接>] [--wait]

  --tab video（默认）/ top（综合）/ user（用户卡，结果落 tt_search_users，按实采用户数计费）
              / photo（图文作品）；不支持直播 live。
  --include-trending  附带平台热搜词 trending_words 与猜你想搜 suggested_words（需插件 ≥1.43.0）。
  tab=user / tab=photo 需节点插件 ≥1.43.0（features 含 tt_challenge）。

计费: 1 点/20 条（unit=page20），预扣 pages*1 点，按实采主结果条数退差，零结果全额退差。
前置: features 含 tt_search，浏览器已登录 TikTok 且节点设为「境外专属」。

AI 来源参数（所有 API 命令必填）: --skill-name tt-search --ai-entry <AI工具标识>`;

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


// ---------------------------------------------------------------- TikTok 本地解析

const TT_ID_RE = /^\d{15,25}$/;
const TT_HANDLE_RE = /^[A-Za-z0-9._]{1,24}$/;
const TT_RESERVED = new Set(['video', 'photo', 'search', 'tag', 'music', 'live', 'following',
  'foryou', 'explore', 'login', 'signup', 'settings', 'fyp', 'discover', 'embed', 'share',
  'privacy', 'terms', 'about', 'help', 'api']);

function isTtHost(h) {
  h = String(h || '').toLowerCase();
  return h === 'tiktok.com' || h.endsWith('.tiktok.com');
}

function parseUrl(raw) {
  try {
    return new URL(/^https?:\/\//i.test(raw) ? raw : ('https://' + raw));
  } catch { return null; }
}

function ttExtractAwemeId(raw) {
  const s = String(raw || '').trim();
  if (!s) return '';
  if (TT_ID_RE.test(s)) return s;
  const u = parseUrl(s);
  if (!u || !isTtHost(u.hostname)) return '';
  const m = (u.pathname || '').match(/\/(?:video|photo)\/(\d{15,25})(?:\/|$)/);
  if (m) return m[1];
  for (const k of ['modal_id', 'item_id', 'aweme_id']) {
    const v = u.searchParams.get(k) || '';
    if (TT_ID_RE.test(v)) return v;
  }
  return '';
}

function ttExtractHandle(raw) {
  const u = parseUrl(String(raw || '').trim());
  if (!u || !isTtHost(u.hostname)) return '';
  const seg = (u.pathname || '').split('/').filter(Boolean)[0] || '';
  if (!seg.startsWith('@')) return '';
  const h = decodeURIComponent(seg.slice(1));
  if (!TT_HANDLE_RE.test(h) || TT_RESERVED.has(h.toLowerCase())) return '';
  return h;
}

function ttCanonicalItemUrl(aid, handle = '', photo = false) {
  const h = handle || 'tiktok';
  return `https://www.tiktok.com/@${h}/${photo ? 'photo' : 'video'}/${aid}`;
}

function ttParseItemRef(raw, allowBareId = true) {
  const v = String(raw || '').trim();
  if (!v) return { ok: false, reason: '链接或作品 ID 不能为空' };
  if (TT_ID_RE.test(v)) {
    if (!allowBareId) return { ok: false, reason: `需要完整 TikTok 作品链接，不支持裸 ID: ${v}` };
    return { ok: true, url: ttCanonicalItemUrl(v), aweme_id: v, key: v, photo: false };
  }
  const u = parseUrl(v);
  if (!u || !isTtHost(u.hostname)) {
    return { ok: false, reason: `须为 tiktok.com 链接${allowBareId ? '或 15-25 位作品 ID' : ''}: ${v.slice(0, 80)}` };
  }
  const aid = ttExtractAwemeId(v);
  if (!aid) {
    return { ok: false, reason: `TikTok 链接中未找到 15-25 位作品 ID（支持 /@handle/video/<id>、/@handle/photo/<id> 或含 modal_id 链接）: ${v.slice(0, 80)}` };
  }
  const photo = /\/photo\//.test(u.pathname || '');
  return { ok: true, url: ttCanonicalItemUrl(aid, ttExtractHandle(v), photo), aweme_id: aid, key: aid, photo };
}

function parsePages(v) {
  if (v === undefined || v === null || v === true) return 1;
  const n = Number(v);
  if (!Number.isFinite(n) || n < 1 || Math.trunc(n) !== n || n > MAX_PAGES) {
    throw new UsageError(`--pages 需要 1~${MAX_PAGES} 的整数（本次 ${v}）`);
  }
  return n;
}

function collectUrlArgs(opts, hint) {
  const refs = [];
  if (opts.url) refs.push(...(Array.isArray(opts.url) ? opts.url : [opts.url]));
  if (opts.file) {
    let text;
    try {
      text = fs.readFileSync(opts.file, 'utf8');
    } catch (e) {
      throw new UsageError(`读不到 --file 指定的文件: ${opts.file}（${e.message}）`);
    }
    refs.push(...text.split(/\r?\n/).map((s) => s.trim()).filter((s) => s && !s.startsWith('#')));
  }
  if (!refs.length) throw new UsageError(hint);
  return refs;
}

function buildSinglePayload(opts) {
  const positional = opts.__args && opts.__args[0];
  let keyword = String(opts.keyword || positional || '').trim();
  let searchUrl = String(opts.searchUrl || '').trim();
  const urlArg = Array.isArray(opts.url) ? opts.url[0] : opts.url;
  if (!keyword && urlArg) {
    if (/^https?:\/\//i.test(String(urlArg))) searchUrl = String(urlArg).trim();
    else keyword = String(urlArg).trim();
  }
  if (!keyword && searchUrl && searchUrl.startsWith('http') === false && TT_ID_RE.test(searchUrl) === false) {
    keyword = searchUrl;
    searchUrl = '';
  }
  if (searchUrl) {
    const u = parseUrl(searchUrl);
    if (!u || !isTtHost(u.hostname)) throw new UsageError('--search-url 须为 tiktok.com 搜索链接');
    if (!keyword) keyword = (u.searchParams.get('q') || u.searchParams.get('keyword') || '').trim();
  }
  if (!keyword) throw new UsageError('submit 需要 --keyword <关键词> 或 --search-url <带 q= 的搜索链接>');
  if (keyword.length > 200) throw new UsageError('关键词最长 200 字');
  if (/[\r\n]/.test(keyword)) throw new UsageError('关键词不能包含换行符');

  const rawTab = String(opts.tab || '').trim().toLowerCase();
  const alias = { video: 'video', videos: 'video', top: 'top', general: 'top',
    user: 'user', users: 'user', photo: 'photo', photos: 'photo' };
  if (rawTab === 'live' || rawTab === 'lives') {
    throw new UsageError('tt_search 不支持直播 tab（live），支持 video / top / user / photo');
  }
  if (rawTab && !alias[rawTab]) {
    throw new UsageError(`--tab 只支持 video / top / user / photo（不含直播 live），本次为 ${opts.tab}`);
  }
  const tab = rawTab ? alias[rawTab] : 'video';
  const payload = { keyword, tab, pages: parsePages(opts.pages) };
  if (searchUrl) payload.search_url = searchUrl;
  if (opts.includeTrending) payload.include_trending = true;
  if ((tab === 'user' || tab === 'photo' || payload.include_trending)) {
    process.stderr.write('提示: tab=user / tab=photo / --include-trending 需节点插件 ≥1.43.0（features 含 tt_challenge）。\n');
  }
  return payload;
}
async function cmdSubmit(opts) {
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const { price } = await fetchPrice(cfg.baseUrl);
  const payload = buildSinglePayload(opts);
  const pages = payload.pages || 1;
  const estimatedPoints = pages * price;
  const items = [{ id: 1, payload }];
  const idemText = JSON.stringify(payload) + (opts.force ? `|#force:${Date.now()}` : '');
  const idempotencyKey = crypto.createHash('sha256').update(idemText).digest('hex').slice(0, 32);

  process.stderr.write(
    `提交${TITLE_TEXT}任务（${pages} 页）\n` +
    `计费: 1 点/20 条（unit=page20），预扣 ${estimatedPoints} 点，target_count=${pages * 20}；` +
    '按实采条数退差，零结果全额退差；业务不可见（unavailable）不返还\n' +
    `(幂等键 ${idempotencyKey}${opts.force ? ', force' : ''})...\n` +
    '提示: 采集由已登录 TikTok 且设为「采集境外」（境外专属）的节点执行。\n');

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
    `任务完成: status=${task.status}，实采 ${r0.collected_count || 0} 条，` +
    '请查看 result 里的 settle_charged(实收点数)/refunded_diff(退差点数) 如实汇报给用户。\n');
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
    case 'submit': opts.__args = args; return cmdSubmit(opts);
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
