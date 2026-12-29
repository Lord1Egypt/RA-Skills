#!/usr/bin/env node
'use strict';
/**
 * cli.js — X/Twitter 推文回复分步采集 CLI (能力: tw_comments 会话制, 自包含)。
 *
 * 交互协议:
 *   1. start  建会话 (免费: 只落会话行立即返回 status=probing, 节点探测在后台进行;
 *             用 wait 等就绪) → 返回推文标题/作者/回复总数/点赞/浏览数
 *   2. step --session <id> --page              采下一批主回复 (扣 1 点, 内嵌已加载子回复)
 *      step --session <id> --expand --root <主回复cid>
 *                                             对指定主回复展开一批子回复 (扣 1 点)
 *      step --session <id> --sub              自动逐楼推进子回复 + 顺带加载新主回复
 *                                             (扣 1 点; 没有可采回复时 no_more 免费)
 *   3. finish 主动结束会话 (空闲 3 分钟服务端也会自动过期并释放采集节点)
 *
 * 端点前缀 /tw/comments/sessions; 展开/转移参数为 root_cid; cid 是回复的 tweet_id。
 * ★ 需要采集节点已登录 X/Twitter 且被管理端设为「采集境外/境外专属」。
 *
 * 计费: 每步 1 点, 本步 0 条自动返还; 推文不可见/已删除/受保护不返还; 节点未登录/接口异常全额返还。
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
  exportPath: '/api/v1/tw/comments/sessions',
  csvPrefix: 'tw_comments',
  label: '回复',
  methods: { get: 'getTwCommentSession', list: 'listTwCommentSessions', items: 'listTwSessionComments' },
});
const { reportEndedSession, cmdWatch, cmdInbox } = SESSION;

const NAME = 'tw-comments';
const CAPABILITY = 'tw_comments';
const VERSION = '1.0.0';
const DOWNLOAD_TIMEOUT_MS = 60000;

// 链接识别口径：必须与服务端 app/capabilities/_tw_engine.parse_tweet_ref 一致（会话只收推文链接/裸 ID）
const HOSTS = new Set(['x.com', 'www.x.com', 'mobile.x.com',
  'twitter.com', 'www.twitter.com', 'mobile.twitter.com']);
const RE_TWEET_ID = /^\d{1,25}$/;
const RESERVED_SCREEN = new Set(['i', 'home', 'explore', 'search', 'messages', 'notifications',
  'settings', 'intent', 'share', 'hashtag', 'login', 'signup', 'tos', 'privacy', 'compose']);

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['yuan', 'channel', 'session', 'root', 'url', 'page', 'page-size', 'status',
  'token', 'base-url', 'access-token', 'out', 'skill-name', 'ai-entry', 'interval', 'max-wait', 'days']);
const BOOL_FLAGS = new Set(['help', 'link', 'check', 'version', 'expand', 'sub', 'no-export']);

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

const USAGE = `X/Twitter 推文回复分步采集 CLI (会话制, 按步计费: 每步 1 点数)

用法: node cli.js <命令> [参数]

采集流程命令:
  start --url <推文链接 / 裸数字tweet_id>  建立采集会话（免费：立即返回 status=probing，
                                    节点探测在后台进行；用 wait 等就绪）
                                    支持 x.com/<user>/status/<id>、twitter.com/<user>/status/<id>、
                                    x.com/i/web/status/<id> 与裸数字推文 ID
  wait --session <id> [--max-wait 240] [--interval 5]
                                    等会话探测就绪（probing → active），就绪后输出标题/
                                    作者/回复总数；本地等待超时不失败，再执行一次即可续等
  step --session <id> --page        采集下一批主回复（扣 1 点；本步 0 条返还）
  step --session <id> --expand --root <主回复cid>
                                    对指定主回复展开一批子回复（扣 1 点；root 取自
                                    page/sub 返回的 expandable 列表）
  step --session <id> --sub         自动逐楼推进子回复（扣 1 点；顺带滚动加载新主回复，
                                    返回 expand_pending / expand_done / all_done）
  status --session <id>             查询会话状态/累计采集量/展开进度
  comments --session <id> [--page N] [--page-size N]
                                    分页拉取本会话已累计的回复明细（免费）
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

★ 采集依赖节点浏览器已登录 X/Twitter，且节点需在管理端设为「采集境外/境外专属」。
★ 回复 cid 即回复的 tweet_id；主回复 root_cid=cid，子回复 root_cid=所在主回复的 tweet_id；
  未登录/接口异常本步点数全额返还。

全局参数: --token <token>（临时覆盖）  --base-url <url>（默认 ${DEFAULT_BASE_URL}）

AI 来源参数（所有 API 命令必填）: --skill-name <本Skill名> --ai-entry <AI工具标识>`;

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

/** 与服务端 _tw_engine.parse_tweet_ref 同口径：返回 { ok, tweet_id, url, key, reason }。 */
function parseRef(raw) {
  const v = String(raw || '').trim();
  if (!v) return { ok: false, reason: '链接不能为空' };
  if (RE_TWEET_ID.test(v)) {
    const url = `https://x.com/i/web/status/${v}`;
    return { ok: true, tweet_id: v, url, key: url };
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
      reason: '只支持 X/Twitter 推文链接（x.com/<user>/status/<id>、'
        + `x.com/i/web/status/<id>）: ${v.slice(0, 80)}`,
    };
  }
  const p = (u.pathname || '').replace(/\/+$/, '');
  const m = p.match(/^\/([A-Za-z0-9_]{1,15})\/status\/(\d{1,25})(?:\/|$)/);
  if (m && !RESERVED_SCREEN.has(m[1].toLowerCase())) {
    const tid = m[2];
    const url = `https://x.com/${m[1]}/status/${tid}`;
    return { ok: true, tweet_id: tid, url, key: url };
  }
  const m2 = p.match(/^\/i\/web\/status\/(\d{1,25})(?:\/|$)/)
    || p.match(/^\/status\/(\d{1,25})(?:\/|$)/);
  if (m2) {
    const tid = m2[1];
    const url = `https://x.com/i/web/status/${tid}`;
    return { ok: true, tweet_id: tid, url, key: url };
  }
  return {
    ok: false,
    reason: '链接里没有可识别的 X/Twitter 推文 ID（支持 x.com/<user>/status/<id> 或 '
      + `x.com/i/web/status/<id>）: ${v.slice(0, 80)}`,
  };
}

function validateContentUrl(raw) {
  if (!raw) {
    throw new UsageError('start 需要 --url <X/Twitter 推文链接>（形如 https://x.com/<user>/status/<id>，'
      + '也收 x.com/i/web/status/<id>、twitter.com 链接与裸数字推文 ID）');
  }
  const ref = parseRef(raw);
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
  const views = data.metrics && data.metrics.view_count;
  process.stderr.write(
    `会话已就绪 session_id=${data.session_id} (tweet_id=${data.tweet_id})\n` +
    `推文《${data.title || '(无标题)'}》作者: ${data.author_nickname || '未知'}`
    + `${data.author_screen_name ? ` (@${data.author_screen_name})` : ''}\n` +
    `回复总数: ${total === '' || total == null ? '未知' : total}（仅供参考，不可作为翻页依据），`
    + `点赞: ${(data.metrics && data.metrics.digg_count) || '未知'}，`
    + `浏览: ${views === '' || views == null ? '未知' : views}。\n` +
    '请把以上信息告知用户；本会话按步计费（每步 1 点）：\n' +
    '  - step --page 采下一批主回复；\n' +
    '  - 主回复里有可展开子回复时，用 step --expand --root <主回复cid> 展开某楼（每次 1 点）；\n' +
    '  - 或 step --sub 自动逐楼推进子回复（每步 1 点，顺带加载新主回复）。\n' +
    '确认后再开始计费采集。\n');
}

async function cmdStart(opts) {
  const ref = validateContentUrl(opts.url);
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  process.stderr.write('建立采集会话（立即返回，节点探测在后台进行，免费）...\n');
  const data = await client.createTwCommentSession(ref.url);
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
    (sid) => client.getTwCommentSession(sid), sessionId,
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
      throw new UsageError('step --expand 需要 --root <主回复cid>（取自上一步返回的 expandable 列表）');
    }
    process.stderr.write(`展开子回复: session=${sessionId} root=${root}（扣 1 点）...\n`);
    data = await client.stepTwCommentSession(sessionId, 'expand', String(root));
    if (data.no_more) {
      process.stderr.write('该主回复的子回复已全部展开完（本次未扣费）。\n');
    } else {
      process.stderr.write(
        `本次展开 ${(data.comments || []).length} 条子回复, 该主回复累计 ${data.subs_collected_for_root} 条, ` +
        `约剩 ${data.subs_remaining_estimate == null ? '?' : data.subs_remaining_estimate} 条, ` +
        `${data.sub_has_more ? '还有更多（继续展开需再扣 1 点, 请先询问用户）' : '已全部展开'}。\n`);
    }
  } else if (opts.sub) {
    process.stderr.write(`逐楼推进子回复: session=${sessionId}（扣 1 点）...\n`);
    data = await client.stepTwCommentSession(sessionId, 'sub');
    if (data.no_more) {
      process.stderr.write('已没有可展开的子回复（本次未扣费）。\n');
    } else {
      const refunded = data.refunded_this_step ? '（本步 0 条，已返还本步点数）' : '';
      process.stderr.write(
        `本步展开 root=${data.root_cid || '?'} 子回复 ${(data.comments || []).length} 条${refunded}, ` +
        `顺带新主回复 ${data.new_mains_count || 0} 条; ` +
        `整体进度: 待展开楼 ${data.expand_pending == null ? '?' : data.expand_pending} 座, ` +
        `已完成楼 ${data.expand_done == null ? '?' : data.expand_done} 座, ` +
        `${data.all_done ? '全部完成' : (data.sub_has_more || (data.expand_pending || 0) > 0
          ? '还有更多（继续 step --sub 需再扣 1 点, 请先询问用户）' : '已全部展开')}。\n`);
    }
  } else {
    process.stderr.write(`采集下一批主回复: session=${sessionId}（扣 1 点）...\n`);
    data = await client.stepTwCommentSession(sessionId, 'page');
    if (data.no_more) {
      process.stderr.write('主回复已全部采完（本次未扣费）。\n');
    } else {
      const ex = Array.isArray(data.expandable) ? data.expandable : [];
      const refunded = data.refunded_this_step ? '（本步 0 条，已返还本步点数）' : '';
      process.stderr.write(
        `第 ${data.page_no} 批: ${(data.comments || []).length} 条主回复${refunded} ` +
        `(累计 ${data.mains_collected} 主 + ${data.subs_collected} 子), ` +
        `${data.has_more_main ? '还有下一批（继续采需再扣 1 点, 请先询问用户）' : '已全部加载'}。\n` +
        (ex.length
          ? `本批有 ${ex.length} 条主回复含可展开子回复: ` +
            ex.map((e) => `${e.root_cid}(共${e.sub_count == null ? '?' : e.sub_count}条,`
              + `已采${e.subs_collected == null ? 0 : e.subs_collected})`).join(', ') +
            ' — 可 step --expand --root <root_cid> 或 step --sub 自动推进（每步 1 点，先问用户）。\n'
          : '本批主回复均无可展开子回复。\n'));
    }
  }
  printOk(data);
}

async function cmdStatus(opts) {
  const sessionId = requireSessionId(opts);
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  printOk(await client.getTwCommentSession(sessionId));
}

async function cmdComments(opts) {
  const sessionId = requireSessionId(opts);
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const page = opts.page === true ? 1 : parsePositiveNumber(opts.page, 'page', 1);
  const pageSize = opts.pageSize === true ? 100 : parsePositiveNumber(opts.pageSize, 'page-size', 100);
  printOk(await client.listTwSessionComments(sessionId, page, pageSize));
}

async function cmdFinish(opts) {
  const sessionId = requireSessionId(opts);
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const data = await client.finishTwCommentSession(sessionId);
  process.stderr.write(`会话已结束 (status=${data.status})，采集节点已释放。\n`);
  printOk(data);
}

async function cmdListSessions(opts) {
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const page = opts.page === true ? 1 : parsePositiveNumber(opts.page, 'page', 1);
  printOk(await client.listTwCommentSessions(page, 20, opts.status || ''));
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
      `${cfg.baseUrl}/api/v1/tw/comments/sessions/${encodeURIComponent(sessionId)}/export`,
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
  const out = opts.out || `${sessionId}_tw_comments.csv`;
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
