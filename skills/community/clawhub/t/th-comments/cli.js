#!/usr/bin/env node
'use strict';
/**
 * cli.js — Threads 帖子评论分步采集 CLI (能力: th_comments 会话制, 自包含)。
 *
 * 交互协议:
 *   1. start  建会话 (免费: 只落会话行立即返回 status=probing, 节点探测在后台进行;
 *             用 wait 等就绪) → 返回帖子标题/作者/评论总数
 *   2. step --session <id> --page              采下一页主评论 (扣 1 点, 内嵌已加载回复一并入库)
 *      step --session <id> --expand --root <主评论cid>
 *                                             对指定主评论展开一批回复 (扣 1 点)
 *      step --session <id> --sub              自动逐楼推进二级回复 + 顺带加载新主评论
 *                                             (扣 1 点; 没有可采回复时 no_more 免费)
 *   3. finish 主动结束会话 (空闲 3 分钟服务端也会自动过期并释放采集节点)
 *
 * 端点前缀 /th/comments/sessions; 展开参数为 root_cid（Threads 评论 ID 字符串）。一级回复 reply_to_cid=""。
 * ★ 需要采集节点已登录 Threads 且被管理端设为「采集境外/境外专属」。
 *
 * 计费: 每步 1 点, 本步 0 条自动返还; 内容不可见（unavailable）不返还; 节点未登录/风控/接口异常全额返还。
 * 输出规约: stdout 只输出 JSON, 提示走 stderr。
 * 退出码: 0 成功 / 1 参数错误 / 2 认证失败 / 3 点数不足 / 4 网络错误 / 5 其它。
 */
const fs = require('fs');
const path = require('path');
const { ApiClient, BizError, allowInsecureTls, skillHeaders, warnSkillResponse } = require('./src/client');
const { loadConfig, saveConfig, resolveConfig, maskToken, configPaths, DEFAULT_BASE_URL } = require('./src/config');
const { UsageError, printOk, printFail, parsePositiveNumber } = require('./src/output');
const { handleFatal } = require('./src/pay');
const { createSessionResult } = require('./src/session_result');

const SESSION = createSessionResult({
  exportPath: '/api/v1/th/comments/sessions',
  csvPrefix: 'th_comments',
  label: '评论',
  methods: { get: 'getThCommentSession', list: 'listThCommentSessions', items: 'listThSessionComments' },
});
const { reportEndedSession, cmdWatch, cmdInbox } = SESSION;

const NAME = 'th-comments';
const CAPABILITY = 'th_comments';
const VERSION = '1.1.0';
const DOWNLOAD_TIMEOUT_MS = 60000;

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['yuan', 'channel', 'session', 'root', 'url', 'page', 'page-size', 'status',
  'mode', 'sort', 'filter-type', 'token', 'base-url', 'access-token', 'out', 'skill-name', 'ai-entry', 'interval', 'max-wait', 'days']);
const BOOL_FLAGS = new Set(['help', 'link', 'check', 'version', 'expand', 'sub', 'no-export', 'with-subs']);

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
    if (BOOL_FLAGS.has(name)) {
      if (inline !== undefined) throw new UsageError(`参数 ${arg} 不接受值`);
      opts[camel(name)] = true;
    } else if (VALUE_FLAGS.has(name)) {
      let value = inline !== undefined ? inline : argv[i + 1];
      if (value === undefined || value.startsWith('--')) {
        // 无值形态: 该 flag 在部分命令里作布尔开关用 (如 step --page 显式采下一页)
        opts[camel(name)] = true;
      } else {
        if (inline === undefined) i++;
        opts[camel(name)] = value;
      }
    } else {
      throw new UsageError(`未知参数: ${arg}`);
    }
  }
  const cmd = positional.shift() || '';
  return { cmd, args: positional, opts };
}

const USAGE = `Threads 帖子评论分步采集 CLI (会话制, 按步计费: 每步 1 点数)

用法: node cli.js <命令> [参数]

采集流程命令:
  start --url <Threads帖子链接> [--with-subs | --mode main|both|sub] [--sort recent|top] [--filter-type all]
                                    建立采集会话（免费：立即返回 status=probing，
                                    节点探测在后台进行；用 wait 等就绪；支持 /@u/post/<短码> 或 /post/<短码> 链接）
                                    默认只翻主评论（不主动展开回复）；加 --with-subs 开启回复展开
                                    （mode=both，允许 expand/sub，每步 1 点，建会话前应询问用户是否开启回复展开）
                                    支持 threads.com 帖子链接（/@u/post/<短码> 或 /post/<短码>）
                                    --sort recent（最新，别名 latest/new）/ top（热门，别名 default/best）；
                                    --filter-type 过滤类型（默认空=插件默认 all）。排序仅在 page/expand/sub
                                    步下发，首次切页若触发页面跳转服务端自动重试本步且不重复扣费（需插件 v1.40.0+）
  wait --session <id> [--max-wait 240] [--interval 5]
                                    等会话探测就绪（probing → active），就绪后输出标题/
                                    作者/评论总数；本地等待超时不失败，再执行一次即可续等
  step --session <id> --page        采集下一页主评论（扣 1 点；本页 0 条返还）
  step --session <id> --expand --root <主评论cid>
                                    对指定主评论展开一批回复（扣 1 点，需 start --with-subs 会话；
                                    root 取自 page 返回的 expandable 列表）
  step --session <id> --sub         自动逐楼推进二级回复（扣 1 点，需 start --with-subs 会话；
                                    返回 expand_pending / expand_done / all_done）
  status --session <id>             查询会话状态/累计采集量/展开进度
  comments --session <id> [--page N] [--page-size N]
                                    分页拉取本会话已累计的评论明细（免费）
  export --session <id> [--out <文件路径>]
                                    下载会话累计结果 CSV（免费）
  watch --session <id> [--interval 10] [--max-wait 1800]
                                    守候到会话结束/过期，自动整理已采结果并导出 CSV
  inbox [--days 7] [--no-export]    列出「已结束但还没告诉过用户」的会话结果
  finish --session <id>             主动结束会话（释放采集节点；空闲 3 分钟也会自动过期）
  sessions [--status active] [--page N]
                                    列出自己的会话

账号命令:
  register --link                   生成注册二维码/链接（推荐；注册即送 10 点数）
  register --check --access-token <串>  用户完成注册后确认并保存 token
  login --link                      生成登录二维码/链接（推荐）
  login --check --access-token <串> 用户完成授权后确认并保存 token
  quota                             查询点数与个人信息
  pay                               扫码充值点数（终端出二维码，付完自动继续）
  logout                            登出当前账号
  config set base-url <url>         设置后端服务地址
  config set insecure true|false    忽略 HTTPS 证书校验（自签证书时开）
  config show                       查看当前配置（token 脱敏）
  version                           显示版本

★ 采集依赖节点浏览器已登录 Threads，且节点需在管理端设为「采集境外/境外专属」。
★ 主评论 root_cid 是评论 ID 字符串，回复的 reply_to_cid 指向父评论；未登录/风控/节点异常本步点数全额返还。

全局参数: --token <token>（临时覆盖）  --base-url <url>（默认 ${DEFAULT_BASE_URL}）

AI 来源参数（所有 API 命令必填）: --skill-name th-comments --ai-entry <AI工具标识>`;

// ---------------------------------------------------------------- 公共

function requireToken(cfg) {
  if (!cfg.token) throw new BizError(1002, '未登录：缺少 token');
}

function requireSessionId(opts) {
  const sid = opts.session;
  if (!sid || !/^[0-9a-f]{32}$/.test(sid)) {
    throw new UsageError('需要 --session <32位会话id>（由 start 命令返回）');
  }
  return sid;
}


function thCodeToPostId(code) {
  const alpha = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
  let n = 0n;
  for (const ch of String(code || '')) {
    const idx = alpha.indexOf(ch);
    if (idx < 0) return '';
    n = n * 64n + BigInt(idx);
  }
  return n.toString();
}
function thPostIdToCode(pid) {
  const alpha = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
  let n = BigInt(String(pid || '0'));
  if (n <= 0n) return '';
  let out = '';
  while (n > 0n) { out = alpha[Number(n % 64n)] + out; n /= 64n; }
  return out;
}
function isThHost(h) {
  h = String(h || '').toLowerCase();
  return h === 'threads.com' || h.endsWith('.threads.com') || h === 'threads.net' || h.endsWith('.threads.net');
}
function thExtractCode(raw) {
  const s = String(raw || '').trim();
  if (!s) return '';
  if (s.indexOf('/') < 0 && s.indexOf(':') < 0 && !/^\d+$/.test(s)) {
    return /^[A-Za-z0-9_-]{5,20}$/.test(s) ? s : '';
  }
  let u;
  try {
    u = new URL(s.startsWith('/') ? ('https://www.threads.com' + s)
      : (/^https?:\/\//i.test(s) ? s : 'https://' + s));
  } catch { return ''; }
  if (!isThHost(u.hostname)) return '';
  const m = (u.pathname || '').match(/\/post\/([A-Za-z0-9_-]{5,20})(?:\/|$)/);
  return m ? m[1] : '';
}
function thParsePostRef(raw) {
  const v = String(raw || '').trim();
  if (!v) return { ok: false, reason: '帖子链接或短码不能为空' };
  let code = thExtractCode(v);
  let pid = '';
  if (!code && /^\d{5,30}$/.test(v)) { pid = v; code = thPostIdToCode(pid); }
  if (!code) return { ok: false, reason: `需要 Threads 帖子链接（含 /post/<短码>）或短码: ${v.slice(0, 80)}` };
  if (!pid) pid = thCodeToPostId(code);
  const url = `https://www.threads.com/post/${code}`;
  return { ok: true, url, code, key: code, post_id: pid };
}

function parseRef(raw) { return thParsePostRef(raw); }

function validateContentUrl(raw) {
  if (!raw) {
    throw new UsageError('start 需要 --url <Threads 帖子链接>（形如 https://www.threads.com/@user/post/<短码> 或 /post/<短码>）');
  }
  const ref = thParsePostRef(raw);
  if (!ref.ok) throw new UsageError(ref.reason);
  return ref;
}

// ---------------------------------------------------------------- 账号命令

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

// ---------------------------------------------------------------- 会话命令

function reportReady(data) {
  const total = data.metrics && data.metrics.comment_count;
  const postKey = data.post_id || data.note_id || data.video_id || '';
  const subOn = (data.mode || 'main') !== 'main';
  process.stderr.write(
    `会话已就绪 session_id=${data.session_id} (post_id=${postKey}, mode=${data.mode || 'main'})\n` +
    `帖子《${data.title || '(无标题)'}》作者: ${data.author_nickname || '未知'}\n` +
    `评论总数: ${total === '' || total == null ? '未知' : total}（仅供参考，不可作为翻页依据）。\n` +
    '请把以上信息告知用户；本会话按步计费（每步 1 点）：\n' +
    '  - step --page 采下一页主评论；\n' +
    (subOn
      ? '  - 已开启子评论：用 step --expand --root <主评论cid> 展开某楼，或 step --sub 自动逐楼推进（每步 1 点）。\n'
      : '  - 当前子评论开关关闭（mode=main）：expand/sub 会被服务端拒绝；若用户要采子评论，请重新 start --with-subs 建会话。\n') +
    '确认后再开始计费采集。\n');
}

async function cmdStart(opts) {
  const ref = validateContentUrl(opts.url);
  let mode = opts.withSubs ? 'both' : 'main';
  if (opts.mode !== undefined && opts.mode !== true) {
    mode = String(opts.mode).trim().toLowerCase();
    if (!['main', 'both', 'sub'].includes(mode)) {
      throw new UsageError('--mode 只支持 main / both / sub');
    }
  } else if (opts.mode === true) {
    throw new UsageError('--mode 需要指定值: main / both / sub');
  }
  let sort = '';
  if (opts.sort !== undefined) {
    if (opts.sort === true) throw new UsageError('--sort 需要指定值: recent / top');
    const s = String(opts.sort).trim().toLowerCase();
    if (['recent', 'latest', 'new'].includes(s)) sort = 'recent';
    else if (['top', 'default', 'best'].includes(s)) sort = 'top';
    else throw new UsageError('--sort 只支持 recent 或 top');
  }
  let filterType = '';
  if (opts.filterType !== undefined) {
    if (opts.filterType === true) throw new UsageError('--filter-type 需要指定值（如 all）');
    filterType = String(opts.filterType).trim();
    if (filterType && !/^[A-Za-z0-9_]{1,40}$/.test(filterType)) {
      throw new UsageError('--filter-type 只能包含字母/数字/下划线（1~40 位）');
    }
  }
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  process.stderr.write(
    `建立采集会话（mode=${mode}${sort ? '，sort=' + sort : ''}${filterType ? '，filter_type=' + filterType : ''}，${mode === 'main' ? '仅一级主评论，未开启子评论' : '开启子评论相关采集'}；立即返回，节点探测免费）...\n`);
  const data = await client.createThCommentSession(ref.url, mode, sort, filterType);
  if (data.status === 'probing') {
    process.stderr.write(
      `会话已创建 session_id=${data.session_id}，节点探测/排队中 (status=probing)。\n` +
      '探测就绪前不能计费采集。请执行下面命令等它就绪（被中断可重复执行，不影响服务端）:\n' +
      `  node cli.js wait --session ${data.session_id}\n`);
    printOk(data);
    return;
  }
  reportReady(data);
  printOk(data);
}

async function cmdWait(opts) {
  const sessionId = requireSessionId(opts);
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const maxWait = parsePositiveNumber(opts.maxWait === true ? undefined : opts.maxWait,
    'max-wait', 240);
  const interval = parsePositiveNumber(opts.interval === true ? undefined : opts.interval,
    'interval', 5);
  process.stderr.write(`等待会话就绪: session=${sessionId}（最多 ${maxWait}s）...\n`);
  const data = await client.waitSessionReady(
    (sid) => client.getThCommentSession(sid), sessionId,
    {
      maxWaitMs: maxWait * 1000,
      intervalMs: interval * 1000,
      onTick: (snap, sec) => {
        if (snap && snap.status === 'probing') {
          process.stderr.write(`[wait] ${sec}s status=probing（节点排队/探测中）\n`);
        }
      },
    });
  if (!data) {
    printFail('SESSION_NOT_FOUND', '会话不存在或不属于当前账号');
    process.exit(5);
  }
  if (data.status === 'probing') {
    process.stderr.write(
      `本地等待 ${maxWait}s 仍未就绪（服务端仍在排队/探测）。稍后再执行一次本命令即可继续等，`
      + '会话不会因为本次等待结束而失败。\n');
    printOk({ watching_timeout: true, session_id: sessionId, status: data.status });
    return;
  }
  if (data.status !== 'active') {
    const reason = data.fail_reason || '会话在探测阶段结束';
    process.stderr.write(`会话未就绪即结束 (status=${data.status}): ${reason}\n`);
    printFail(data.status === 'failed' ? 'SESSION_FAILED' : 'SESSION_EXPIRED', reason);
    process.exit(5);
  }
  reportReady(data);
  printOk(data);
}

async function cmdStep(opts) {
  const sessionId = requireSessionId(opts);
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const picked = ['expand', 'sub'].filter((k) => opts[k]);
  if (picked.length > 1) throw new UsageError('step 一次只能选一种类型: --page / --expand / --sub');
  let data;
  if (opts.expand) {
    const root = opts.root;
    if (!root || root === true) {
      throw new UsageError('step --expand 需要 --root <主评论cid>（取自上一步返回的 expandable 列表）');
    }
    process.stderr.write(`展开回复: session=${sessionId} root=${root}（扣 1 点）...\n`);
    data = await client.stepThCommentSession(sessionId, 'expand', String(root));
    if (data.no_more) {
      process.stderr.write('该主评论的回复已全部展开完（本次未扣费）。\n');
    } else {
      process.stderr.write(
        `本次展开 ${(data.comments || []).length} 条回复, 该主评论累计 ${data.subs_collected_for_root} 条, ` +
        `约剩 ${data.subs_remaining_estimate == null ? '?' : data.subs_remaining_estimate} 条, ` +
        `${data.sub_has_more ? '还有更多（继续展开需再扣 1 点, 请先询问用户）' : '已全部展开'}。\n`);
    }
  } else if (opts.sub) {
    process.stderr.write(`逐楼推进二级回复: session=${sessionId}（扣 1 点）...\n`);
    data = await client.stepThCommentSession(sessionId, 'sub');
    if (data.no_more) {
      process.stderr.write('已没有可展开的回复（本次未扣费）。\n');
    } else {
      const refunded = data.refunded_this_step ? '（本步 0 条，已返还本步点数）' : '';
      process.stderr.write(
        `本步展开 root=${data.root_cid || '?'} 回复 ${(data.comments || []).length} 条${refunded}, ` +
        `顺带新主评论 ${data.new_mains_count || 0} 条; ` +
        `整体进度: 待展开楼 ${data.expand_pending == null ? '?' : data.expand_pending} 座, ` +
        `已完成楼 ${data.expand_done == null ? '?' : data.expand_done} 座, ` +
        `${data.all_done ? '全部完成' : (data.sub_has_more || (data.expand_pending || 0) > 0
          ? '还有更多（继续 step --sub 需再扣 1 点, 请先询问用户）' : '已全部展开')}。\n`);
    }
  } else {
    process.stderr.write(`采集下一页主评论: session=${sessionId}（扣 1 点）...\n`);
    data = await client.stepThCommentSession(sessionId, 'page');
    if (data.no_more) {
      process.stderr.write('主评论已全部采完（本次未扣费）。\n');
    } else {
      const ex = Array.isArray(data.expandable) ? data.expandable : [];
      const refunded = data.refunded_this_step ? '（本页 0 条，已返还本页点数）' : '';
      process.stderr.write(
        `第 ${data.page_no} 页: ${(data.comments || []).length} 条主评论${refunded} ` +
        `(累计 ${data.mains_collected} 主 + ${data.subs_collected} 子), ` +
        `${data.has_more_main ? '还有下一页（继续采需再扣 1 点, 请先询问用户）' : '已是最后一页'}。\n` +
        (ex.length
          ? `本页有 ${ex.length} 条主评论含可展开回复: ` +
            ex.map((e) => `${e.root_cid}(共${e.sub_count == null ? '?' : e.sub_count}条,`
              + `已采${e.subs_collected == null ? 0 : e.subs_collected})`).join(', ') +
            ' — 可 step --expand --root <root_cid> 或 step --sub 自动推进（每步 1 点，先问用户）。\n'
          : (data.mode || 'main') === 'main'
            ? '当前会话子评论开关关闭（mode=main）；若用户要采回复，需重新 start --with-subs 建会话。\n'
            : '本页主评论均无可展开回复。\n'));
    }
  }
  printOk(data);
}

async function cmdStatus(opts) {
  const sessionId = requireSessionId(opts);
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  printOk(await client.getThCommentSession(sessionId));
}

async function cmdComments(opts) {
  const sessionId = requireSessionId(opts);
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const page = opts.page === true ? 1 : parsePositiveNumber(opts.page, 'page', 1);
  const pageSize = opts.pageSize === true ? 100 : parsePositiveNumber(opts.pageSize, 'page-size', 100);
  printOk(await client.listThSessionComments(sessionId, page, pageSize));
}

async function cmdFinish(opts) {
  const sessionId = requireSessionId(opts);
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const data = await client.finishThCommentSession(sessionId);
  process.stderr.write(`会话已结束 (status=${data.status})，采集节点已释放。\n`);
  printOk(data);
}

async function cmdListSessions(opts) {
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const page = opts.page === true ? 1 : parsePositiveNumber(opts.page, 'page', 1);
  printOk(await client.listThCommentSessions(page, 20, opts.status || ''));
}

async function cmdExport(opts) {
  const sessionId = requireSessionId(opts);
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const dlCtrl = new AbortController();
  const dlTimer = setTimeout(() => dlCtrl.abort(), DOWNLOAD_TIMEOUT_MS);
  let buf;
  try {
    const res = await fetch(
      `${cfg.baseUrl}/api/v1/th/comments/sessions/${encodeURIComponent(sessionId)}/export`,
      { headers: { Authorization: `Bearer ${cfg.token}`, ...skillHeaders() }, signal: dlCtrl.signal });
    warnSkillResponse(res);
    if (!res.ok) {
      let msg = `HTTP ${res.status}`;
      try { msg = (await res.json()).message || msg; } catch { /* 非信封 */ }
      printFail('EXPORT_FAILED', `导出失败: ${msg}`);
      process.exit(5);
    }
    buf = Buffer.from(await res.arrayBuffer());
  } catch (err) {
    printFail('EXPORT_FAILED', err && err.name === 'AbortError'
      ? `下载超时（${DOWNLOAD_TIMEOUT_MS / 1000}s），请检查网络后重试`
      : `下载失败: ${err && err.message ? err.message : err}`);
    process.exit(5);
  } finally {
    clearTimeout(dlTimer);
  }
  const out = opts.out || `${sessionId}_th_comments.csv`;
  try {
    fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  } catch { /* 目录已存在 */ }
  if (fs.existsSync(out)) {
    process.stderr.write(`[warn] 目标文件已存在，将覆盖: ${out}\n`);
  }
  fs.writeFileSync(out, buf);
  process.stderr.write(`已下载: ${out}\n`);
  printOk({ session_id: sessionId, file: out, size: buf.length });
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
    case 'start': return cmdStart(opts);
    case 'wait': return cmdWait(opts);
    case 'step': return cmdStep(opts);
    case 'status': return cmdStatus(opts);
    case 'comments': return cmdComments(opts);
    case 'finish': return cmdFinish(opts);
    case 'sessions': return cmdListSessions(opts);
    case 'export': return cmdExport(opts);
    case 'watch': return cmdWatch(opts);
    case 'inbox': return cmdInbox(opts);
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

main().catch(async (e) => {
  // 会话已结束/过期 (3006): 先把已采结果收敛出来交给用户, 不走通用错误处理
  let opts = {};
  try { opts = parseArgs(process.argv.slice(2)).opts || {}; } catch { /* 参数不全时忽略 */ }
  try {
    if (await reportEndedSession(e, opts)) return;
  } catch (inner) {
    process.stderr.write(`[session] 过期结果回报失败: ${inner && inner.message}\n`);
  }
  return handleFatal(e, main, { usage: USAGE });
});
