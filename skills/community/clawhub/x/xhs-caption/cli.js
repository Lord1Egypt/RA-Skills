#!/usr/bin/env node
'use strict';
/**
 * cli.js — 小红薯视频口播文案提取 CLI (能力: xhs_caption, 自包含)。
 *
 * 链路: 插件读笔记页 SSR 的 video.media.stream 直链(H.264+AAC 混流 mp4) → 交给
 * 语音识别服务转文字。小红薯 Web 端不下发字幕, 口播文字只能靠识别, 因此结果是
 * 「自动识别文本」, 按时间戳分段, 专有名词可能有误。
 *
 * 前置校验: 小红薯图文与视频链接同形(都是 /explore/<笔记ID>), 本地判不出类型,
 * 所以提交前用一次匿名 H5 探测 (probe) 读页面 SSR 的 note.type 分出 video/normal,
 * 图文笔记直接拦下不提交。探测被风控拦时降级为 unknown 放行, 由节点再判一次。
 *
 * 输出规约 (对齐 xhs-dpt): stdout 只输出 JSON, 提示走 stderr。
 * 退出码: 0 成功 / 1 参数错误 / 2 认证失败 / 3 点数不足 / 4 网络错误 / 5 其它。
 *
 * 命令: version / register --link / login --link / submit / query / quota /
 *       export / logout / config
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

const CAPABILITY = 'xhs_caption';
const MIN_BATCH = 1;
const MAX_BATCH = 50;
const VERSION = '1.0.1';
const DOWNLOAD_TIMEOUT_MS = 60000; // 导出文件下载超时 (放宽于 API 15s, 防半开连接永久挂起)

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['yuan', 'channel', 'file', 'interval', 'timeout', 'token', 'base-url', 'access-token', 'out', 'skill-name', 'ai-entry']);
const MULTI_FLAGS = new Set(['url']);
const BOOL_FLAGS = new Set(['wait', 'help', 'link', 'check', 'force', 'version', 'no-precheck']);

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
    if (VALUE_FLAGS.has(name)) {
      const value = inline !== undefined ? inline : argv[++i];
      if (value === undefined) throw new UsageError(`缺少参数值: ${arg}`);
      opts[camel(name)] = value;
    } else if (MULTI_FLAGS.has(name)) {
      const value = inline !== undefined ? inline : argv[++i];
      if (value === undefined) throw new UsageError(`缺少参数值: ${arg}`);
      (opts[camel(name)] = opts[camel(name)] || []).push(value);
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

const USAGE = `小红薯视频口播文案提取 CLI (读笔记页视频直链 → 语音识别转文字)

用法: node cli.js <命令> [参数]

命令:
  register --link                   生成注册二维码/链接（推荐；注册即送 10 点数）
  register --check --access-token <串>  用户完成注册后确认并保存 token
  login --link                      生成登录二维码/链接（推荐）
  login --check --access-token <串> 用户完成授权后确认并保存 token
  check --url <笔记链接> [--url ...] [--file <路径>]
                                    只做前置校验: 判该笔记是视频还是图文(不提交、不扣费)
  submit --url <笔记链接> [--url ...] [--file <路径>] [--wait] [--interval 秒] [--timeout 秒]
                                    提交提取任务（1~50 条；--file 按行读取, 忽略空行与 # 注释；
                                    只支持 /explore/<id> 与 /discovery/item/<id> 直链（须带
                                    xsec_token）与 xhslink 短链；图文笔记会被前置校验拦下）
  query <task_id> [--wait]          查询任务状态与结果（含时间戳分段 + 全文）
  export <task_id> [--wait] [--out <文件路径>] [--timeout 秒]
                                    导出任务结果 CSV（保留 7 天；--wait 等待生成, 默认超时 300s）
  quota                             查询点数与个人信息
  pay                               扫码充值点数（终端出二维码，付完自动继续）
  logout                            登出当前账号
  config set base-url <url>         设置后端服务地址
  config set insecure true|false    忽略 HTTPS 证书校验（自签证书时开）
  config show                       查看当前配置（token 脱敏）
  version                           显示版本

计费: 5 分钟 = 1 点数（不足 5 分钟算 1 点），单条视频上限 120 分钟。
      提交时不预扣，取得真实时长后按条扣费；余额不足的条目请先充值再重新提交。
      扣费前失败不扣点；扣费后服务侧失败按实扣点数返还。

全局参数: --token <token>（临时覆盖）  --base-url <url>（默认 ${DEFAULT_BASE_URL}）

AI 来源参数（所有 API 命令必填）: --skill-name <本Skill名> --ai-entry <AI工具标识>`;

// ---------------------------------------------------------------- 各命令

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

function collectUrls(opts) {
  const urls = [...(opts.url || [])];
  if (opts.file) {
    let content;
    try {
      content = fs.readFileSync(opts.file, 'utf8');
    } catch {
      throw new UsageError(`无法读取文件: ${opts.file}`);
    }
    for (const line of content.split(/\r?\n/)) {
      const s = line.trim();
      if (!s || s.startsWith('#')) continue;
      urls.push(s);
    }
  }
  if (urls.length < MIN_BATCH) throw new UsageError('请通过 --url 或 --file 提供至少 1 条小红薯笔记链接');
  if (urls.length > MAX_BATCH) throw new UsageError(`超出单次批量上限（${MAX_BATCH} 条），当前 ${urls.length} 条`);
  return urls;
}

// ---------------------------------------------------------------- 链接校验（强约束）

/**
 * 提交前本地校验链接（不扣费、不发请求），口径对齐服务端 app/capabilities/xhs_caption.py:
 *  1) xhslink.com / xhslink.cn 短链直接放行 (笔记 ID 与 xsec_token 由节点浏览器打开后还原);
 *  2) xiaohongshu.com / www.xiaohongshu.com 只接受 /explore/<24位笔记ID> 与
 *     /discovery/item/<24位笔记ID> 直链, 且**必须带 xsec_token** —— 实测不带 token
 *     网页端直接跳 /404?error_code=300031「当前笔记暂时无法浏览」, 节点白跑一趟;
 *  3) /user/profile/ 主页链接提示改用 xhs-user-profile skill。
 *
 * ★链接层判不出「视频/图文」: 小红薯两类笔记都是 /explore/<24hex>, 类型只在页面 SSR
 *   的 note.type 里 (video / normal)。真正的类型校验由前置探测 probeNote 完成。
 */
const NOTE_ID = '[0-9a-f]{24}';
const NOTE_PATH_RE = new RegExp(`^/(?:explore|discovery/item)/${NOTE_ID}/?$`);

function checkNoteUrls(urls) {
  const problems = [];
  urls.forEach((raw, i) => {
    const no = i + 1;
    let u;
    try {
      u = new URL(raw);
    } catch {
      problems.push(`第 ${no} 条链接格式不合法（需 http(s):// 开头的完整 URL）: ${raw}`);
      return;
    }
    const host = u.hostname.toLowerCase();
    if (host === 'xhslink.com' || host === 'www.xhslink.com' || host === 'xhslink.cn') {
      return; // 短链: 落地后才知道笔记 ID, 由节点还原
    }
    if (host === 'xiaohongshu.com' || host === 'www.xiaohongshu.com') {
      if (NOTE_PATH_RE.test(u.pathname)) {
        if (!u.searchParams.get('xsec_token')) {
          problems.push(`第 ${no} 条缺少 xsec_token（网页端会直接显示「当前笔记暂时无法浏览」）。`
            + `请从浏览器地址栏或 App 分享链接复制完整链接（带 ?xsec_token=）: ${raw}`);
        }
        return;
      }
      if (/^\/user\/profile\//.test(u.pathname)) {
        problems.push(`第 ${no} 条是用户主页链接（主页作品列表请用 xhs-user-profile skill）: ${raw}`);
        return;
      }
      if (/^\/search_result/.test(u.pathname)) {
        problems.push(`第 ${no} 条是搜索结果页（关键词搜索请用 xhs-keyword-search skill）: ${raw}`);
        return;
      }
      problems.push(`第 ${no} 条不是笔记详情链接（需 /explore/<笔记ID> 或 /discovery/item/<笔记ID>）: ${raw}`);
      return;
    }
    problems.push(`第 ${no} 条不是小红薯链接（域名 ${host}）: ${raw}`);
  });
  if (problems.length) {
    const msg =
      '链接校验未通过，本次未提交、未扣费。共 ' + problems.length + ' 条问题:\n' +
      problems.map((p) => `  - ${p}`).join('\n') +
      '\n说明: 只支持 /explore/<笔记ID>、/discovery/item/<笔记ID> 直链（必须带 xsec_token）' +
      '与 xhslink 短链；主页采集请用 xhs-user-profile skill。';
    throw new UsageError(msg);
  }
}

// ---------------------------------------------------------------- 前置校验（视频 / 图文）

const PROBE_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
  + '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';
const PROBE_TIMEOUT_MS = 20000;

/**
 * 匿名 H5 探测一条笔记: 小红薯网页端把 SSR 状态内联在 HTML 里
 * (`window.__INITIAL_STATE__.note.noteDetailMap`), 只读 note.type 即可分出
 * video / normal —— 2026-11-19 实测 (带 xsec_token 的公开笔记, 匿名 GET 200)。
 *
 * 返回 {state, note_id, final_url, reason}
 *   state: video(视频, 可提文案) / image(图文, 没音轨) / unavailable(不可见) / unknown(探测不出)
 * unknown 一律放行: 风控/登录墙挡住探测时不能误杀, 交给采集节点再判一次。
 */
async function probeNote(raw) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), PROBE_TIMEOUT_MS);
  try {
    // 匿名探测走裸 fetch（不带 token/skillHeaders，避免泄露账号凭证给第三方站点）；
    // 用 globalThis.fetch 是为了不被 sync_skill_source 的来源参数改写误认成 API 请求
    const res = await globalThis.fetch(raw, {
      redirect: 'follow',
      headers: { 'User-Agent': PROBE_UA, 'Accept-Language': 'zh-CN,zh;q=0.9' },
      signal: ctrl.signal,
    });
    const finalUrl = res.url || raw;
    const noteIdMatch = finalUrl.match(new RegExp(`/(?:explore|discovery/item)/(${NOTE_ID})`));
    const base = { note_id: noteIdMatch ? noteIdMatch[1] : '', final_url: finalUrl };
    if (res.status === 404) {
      return { ...base, state: 'unavailable', reason: 'HTTP 404（笔记不可见/已删除，或 xsec_token 已失效）' };
    }
    const html = await res.text();
    const at = html.indexOf('noteDetailMap');
    if (at >= 0) {
      // 详情紧跟 noteDetailMap 之后, 截一段足够覆盖首个笔记对象的窗口
      const m = html.slice(at, at + 200000).match(/"type":"(video|normal|image)"/);
      if (m) {
        return {
          ...base,
          state: m[1] === 'video' ? 'video' : 'image',
          reason: m[1] === 'video' ? '' : '这是图文笔记（不是视频），没有音轨，提不出口播文案',
        };
      }
    }
    if (html.includes('300031') || html.includes('当前笔记暂时无法浏览')) {
      return { ...base, state: 'unavailable', reason: '页面返回「当前笔记暂时无法浏览」(笔记不可见/token 失效)' };
    }
    return { ...base, state: 'unknown', reason: `页面未下发笔记详情（HTTP ${res.status}，可能需登录或触发风控）` };
  } catch (err) {
    return {
      state: 'unknown', note_id: '',
      reason: err && err.name === 'AbortError'
        ? `探测超时（${PROBE_TIMEOUT_MS / 1000}s）` : `探测失败: ${err && err.message ? err.message : err}`,
    };
  } finally {
    clearTimeout(timer);
  }
}

// 小并发探测 (5 路): 50 条链接串行探测要一两分钟, 并发后 20s 级别
async function probeNotes(urls) {
  const results = new Array(urls.length);
  let cursor = 0;
  const workers = Array.from({ length: Math.min(5, urls.length) }, async () => {
    for (;;) {
      const i = cursor++;
      if (i >= urls.length) return;
      results[i] = await probeNote(urls[i]);
    }
  });
  await Promise.all(workers);
  return results;
}

// 把探测结果汇总成「拦下 / 放行」结论; 拦下时抛 UsageError (不提交、不扣费)
function applyProbeResults(urls, probes) {
  const blocked = [];
  probes.forEach((p, i) => {
    if (p.state === 'image') {
      blocked.push(`第 ${i + 1} 条是图文笔记（不是视频，没有音轨，提不出口播文案）: ${urls[i]}`);
    } else if (p.state === 'unavailable') {
      blocked.push(`第 ${i + 1} 条笔记不可见（已删除/私密，或 xsec_token 已失效）: ${urls[i]}（${p.reason}）`);
    } else if (p.state === 'unknown') {
      process.stderr.write(`[warn] 第 ${i + 1} 条未能判定视频/图文，放行交给采集节点复核: ${p.reason}\n`);
    }
  });
  if (blocked.length) {
    throw new UsageError(
      '前置校验未通过，本次未提交、未扣费。\n' + blocked.map((b) => `  - ${b}`).join('\n')
      + '\n说明: 小红薯图文笔记没有音轨；链接需带 xsec_token；'
      + '如确认是视频但探测被风控拦截，可加 --no-precheck 跳过本次探测。');
  }
}

async function cmdSubmit(opts) {
  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const urls = collectUrls(opts);
  checkNoteUrls(urls);
  // 前置校验: 分出视频 / 图文 (小红薯链接同形, 本地判不出类型)
  if (!opts.noPrecheck) {
    process.stderr.write(`前置校验 ${urls.length} 条笔记的视频/图文类型...\n`);
    applyProbeResults(urls, await probeNotes(urls));
  }
  const items = urls.map((video_url, i) => ({ id: i + 1, payload: { video_url } }));
  // 幂等键按内容派生 (仅审计留痕: 后端不做去重, 重提会新建任务并扣点)
  const idemSource = urls.join('\n');
  const idempotencyKey = crypto.createHash('sha256').update(idemSource).digest('hex').slice(0, 32);
  process.stderr.write(`提交 ${items.length} 条小红薯口播文案提取任务（取得真实时长后按条扣费；幂等键 ${idempotencyKey}）...\n`);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  const data = await client.submitTask(CAPABILITY, items, idempotencyKey, false);
  if (!opts.wait) {
    printOk(data);
    return;
  }
  process.stderr.write(`任务已创建 task_id=${data.task_id}，等待结果...\n`);
  const task = await pollTask(client, data.task_id, {
    intervalSec: parsePositiveNumber(opts.interval, 'interval', 2),
    timeoutSec: parsePositiveNumber(opts.timeout, 'timeout', 300),
  });
  printOk(task);
}

// 只做前置校验, 不提交任务、不扣费 (agent 在提交前确认「是不是视频」用这个)
async function cmdCheck(opts) {
  const urls = collectUrls(opts);
  checkNoteUrls(urls);
  process.stderr.write(`探测 ${urls.length} 条笔记的视频/图文类型...\n`);
  const probes = await probeNotes(urls);
  const items = probes.map((p, i) => ({
    url: urls[i], note_id: p.note_id || '', state: p.state,
    is_video: p.state === 'video',
    reason: p.reason || '',
  }));
  printOk({
    total: items.length,
    video_count: items.filter((x) => x.state === 'video').length,
    image_count: items.filter((x) => x.state === 'image').length,
    unavailable_count: items.filter((x) => x.state === 'unavailable').length,
    unknown_count: items.filter((x) => x.state === 'unknown').length,
    items,
  });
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
    intervalSec: parsePositiveNumber(opts.interval, 'interval', 2),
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
  const created = await client.createExport(taskId);
  if (!opts.wait) {
    printOk(created);
    return;
  }
  process.stderr.write(`导出任务已创建 export_id=${created.export_id}，等待生成...\n`);
  // 复用 --timeout (默认 300s), 超时报 TIMEOUT 退出码 5 (对齐 pollTask 风格)
  const timeoutSec = parsePositiveNumber(opts.timeout, 'timeout', 300);
  const deadline = Date.now() + timeoutSec * 1000;
  let info;
  for (;;) {
    info = await client.getExport(created.export_id);
    // 终态完备: 只对 pending/running 继续等待, 其余任何状态立即跳出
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
  // 下载 CSV (复用 token; 带 AbortController 超时)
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
  const out = opts.out || `${taskId}_xhs_captions.csv`;
  // --out 路径兜底: 目录不存在自动创建; 覆盖已有文件时在 stderr 提示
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
    printOk({ name: 'xhs-caption', version: VERSION, capability: CAPABILITY });
    return;
  }
  if (opts.help || !cmd) throw new UsageError('缺少命令');
  if (resolveConfig(opts).insecure) allowInsecureTls();
  switch (cmd) {
    case 'version': return printOk({ name: 'xhs-caption', version: VERSION, capability: CAPABILITY });
    case 'check': return cmdCheck(opts);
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
      // 主动充值: 建单 → 终端二维码 → (交互)等到账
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

// 接线 USAGE: 参数错误时在 stderr 输出帮助文案
main().catch((e) => handleFatal(e, main, { usage: USAGE }));
