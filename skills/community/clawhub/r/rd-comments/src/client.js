'use strict';
/**
 * _shared/client.js — 平台 /api/v1 API 客户端 (对齐转链 skill 同名模块)。
 *
 * - 内置全局 fetch, 单次请求默认 15s 超时 (AbortController), opts.timeoutMs 可覆盖
 * - 统一信封 {"code","message","data"}: code !== 0 抛 BizError
 * - HTTP 层失败 (连接拒绝/超时/非信封响应) 抛 NetworkError
 */
const REQUEST_TIMEOUT_MS = 15000;
// 会话步进超时 (2026-11-13): 排队改为「不设上限的严格 FIFO」后, 排在别人后面的步骤
// 可能要等前面会话把节点释放出来才轮到, 客户端不能再按 200s 掐断 (掐断会误报网络错误)。
// 服务端单步仍有 gateway.session_step_timeout_seconds(420s, 从拿到节点才开始计时) 兜底。
const STEP_TIMEOUT_MS = 900000;
// 两段式建会话 (2026-12-01): 建会话只落行 + 把节点探测丢到后台, 请求本身应在 1s 内
// 返回。以前 90s 的建会话超时与「排队可能几分钟」直接冲突 —— 客户端每次超时都重试
// start, 6 次重试 = 6 个会话挤在同一条队列里互相拖死, 且首个会话就绪时客户端已放弃。
// 超时仍留 90s: 老服务端不认识两段式头会退化成同步建会话, 行为要与旧版一致。
const START_TIMEOUT_MS = 90000;
const SESSION_PROBING = 'probing';

const { sleep } = require('./output');

let _insecureNoted = false;
let _httpWarned = false;
let _skillSourceWarned = false;
let _skillResponseWarned = false;
const _insecureHostsWarned = new Set();

/** 从命令行读取 AI 来源参数；真正的首次告警/二次拒绝由服务端统一判定。 */
function skillHeaders() {
  const args = process.argv.slice(2);
  const values = {};
  for (let i = 0; i < args.length; i++) {
    for (const name of ['skill-name', 'ai-entry']) {
      const prefix = `--${name}`;
      if (args[i] === prefix && args[i + 1] !== undefined) {
        values[name] = args[++i];
      } else if (args[i].startsWith(prefix + '=')) {
        values[name] = args[i].slice(prefix.length + 1);
      }
    }
  }

  let pkg = {};
  try { pkg = require('../package.json'); } catch { /* _shared 模板本身不直接运行 */ }
  const skillName = String(values['skill-name'] || '').trim();
  const aiEntry = String(values['ai-entry'] || '').trim();
  const problems = [];
  const headers = { 'X-Skill-Client': 'cli' };

  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(skillName)
      || (pkg.name && skillName !== pkg.name)) {
    problems.push(pkg.name ? `--skill-name ${pkg.name}` : '--skill-name <技能名>');
  } else {
    headers['X-Skill-Name'] = skillName;
  }
  if (!/^[a-z0-9][a-z0-9._-]{0,63}$/i.test(aiEntry)) {
    problems.push('--ai-entry <AI工具名，如 claude-code>');
  } else {
    headers['X-AI-Entry'] = aiEntry;
  }
  const version = String(pkg.version || '');
  if (/^[a-z0-9.+_-]{1,32}$/i.test(version)) headers['X-Skill-Version'] = version;

  if (problems.length && !_skillSourceWarned) {
    _skillSourceWarned = true;
    process.stderr.write(`[warn] 缺少或非法来源参数：${problems.join('、')}；本次是否放行由服务端判定，后续缺参将被拒绝\n`);
  }
  return headers;
}

/** 普通 API 与文件下载共用：服务端首次缺参放行时给出可见告警。 */
function warnSkillResponse(res) {
  const warning = res.headers.get('X-Skill-Metadata-Warning');
  if (warning && !_skillResponseWarned) {
    _skillResponseWarned = true;
    process.stderr.write(`[warn] 服务端已告警放行（${warning}）；请补传 --skill-name 和 --ai-entry，下次缺参将拒绝\n`);
  }
}

/** 忽略 HTTPS 证书校验 (服务端自签/域名不匹配证书时由 insecure 配置开启)。进程级。 */
function allowInsecureTls() {
  process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';
}

/** 业务错误: code 为后端错误码 (1001/1002/3001/...) */
class BizError extends Error {
  constructor(code, message) {
    super(message);
    this.name = 'BizError';
    this.code = code;
  }
}

/** 网络/服务不可达错误 */
class NetworkError extends Error {
  constructor(message) {
    super(message);
    this.name = 'NetworkError';
    this.code = 'NETWORK_ERROR';
  }
}

class ApiClient {
  /** @param {{baseUrl: string, token?: string}} opts */
  constructor({ baseUrl, token }) {
    this.baseUrl = String(baseUrl).replace(/\/+$/, '');
    this.token = token || '';
  }

  /** 发起 API 请求, 成功返回信封 data。opts.timeoutMs 可覆盖默认 15s 超时。 */
  async request(method, apiPath, opts = {}) {
    const { body, headers = {}, timeoutMs = REQUEST_TIMEOUT_MS } = opts;
    // 明文 http + 携带 token 时提示一次 (每进程仅一次), 不打断请求
    if (!_httpWarned && this.token && this.baseUrl.startsWith('http://')) {
      _httpWarned = true;
      process.stderr.write('[warn] 当前服务地址为明文 http，token 会明文传输，建议确认网络安全或切换 https\n');
    }
    // insecure 生效时, 对每个 https 目标域名明确提示证书校验已关闭 (审计 S-P2-2:
    // 原先只有一行不含目标域名的提示, agent 通常不读 stderr, 风险不透明)
    if (!_insecureNoted && this.baseUrl.startsWith('https://')
        && process.env.NODE_TLS_REJECT_UNAUTHORIZED === '0') {
      _insecureNoted = true;
      _insecureHostsWarned.add(this.baseUrl);
      process.stderr.write(`[warn] 目标 ${this.baseUrl} 的 HTTPS 证书校验已关闭（insecure=true），存在中间人风险，请确认网络环境\n`);
    }
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeoutMs);
    let res;
    let payload = null;
    try {
      res = await fetch(this.baseUrl + '/api/v1' + apiPath, {
        method,
        headers: {
          ...(body ? { 'Content-Type': 'application/json' } : {}),
          ...(this.token ? { Authorization: `Bearer ${this.token}` } : {}),
          ...skillHeaders(),
          ...headers,
        },
        body: body ? JSON.stringify(body) : undefined,
        signal: ctrl.signal,
      });
      warnSkillResponse(res);
      try {
        payload = await res.json();
      } catch (err) {
        if (err.name === 'AbortError') throw err;
        /* 非 JSON 响应, 按 HTTP 层错误处理 */
      }
    } catch (err) {
      if (err.name === 'AbortError') {
        throw new NetworkError(`请求超时（${Math.round(timeoutMs / 1000)}s）: ${this.baseUrl}`);
      }
      throw new NetworkError(`无法连接后端服务 ${this.baseUrl}: ${err.message}`);
    } finally {
      clearTimeout(timer);
    }

    if (payload && typeof payload.code === 'number') {
      if (payload.code === 0) return payload.data;
      throw new BizError(payload.code, payload.message || `业务错误 code=${payload.code}`);
    }
    if (res.status === 429) throw new BizError(4290, '触发限流，请稍后重试');
    throw new NetworkError(`后端返回异常响应 HTTP ${res.status}（期望统一信封 JSON）`);
  }

  // ---- auth ----
  // (审计 G3: 删除 sendSmsCode/register/login 三个遗留方法 —— 本 skill 终端无法展示
  //  图形/短信验证码, SKILL.md 明确一律走 --link, register/login 被调用也必被后端 2003 拒绝)
  logout() {
    return this.request('POST', '/auth/logout');
  }
  createCliSession() {
    // 上送本 Skill 名 (取自 package.json, 与 --skill-name 校验同源, 不依赖 agent 传参):
    // 服务端记录到 users.source_skill (仅首绑), 用于统计用户从哪个 Skill 下载而来
    let pkg = {};
    try { pkg = require('../package.json'); } catch { /* _shared 模板本身不直接运行 */ }
    const body = {};
    if (pkg.name && /^[a-z0-9]+(-[a-z0-9]+)*$/.test(pkg.name)) body.skill_name = pkg.name;
    return this.request('POST', '/auth/cli-session', { body });
  }
  checkCliSession(accessToken) {
    return this.request('POST', '/auth/cli-session/check', { body: { access_token: accessToken } });
  }

  // ---- profile session (xhs_profile 分步会话采集, 2026-10-12) ----
  // 建会话免费 (仅 URL 解析/短链还原); 每步一页 30 条 = 1 点, no_more 不扣费。
  createProfileSession(profileUrl) {
    return this.request('POST', '/profile/sessions', {
      body: { url: profileUrl }, timeoutMs: 90000,
    });
  }
  getProfileSession(sessionId) {
    return this.request('GET', `/profile/sessions/${encodeURIComponent(sessionId)}`);
  }
  listProfileSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/profile/sessions' + q);
  }
  stepProfileSession(sessionId) {
    // 步进 = 滚动主页一页 (服务端调内网节点), 排队期可能长时间无响应, 用统一长超时
    return this.request('POST', `/profile/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: {}, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishProfileSession(sessionId) {
    return this.request('POST', `/profile/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listProfileSessionNotes(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/profile/sessions/${encodeURIComponent(sessionId)}/notes?page=${page}&page_size=${pageSize}`);
  }

  // ---- dy danmaku session (dy_danmaku 分步会话采集, 2026-11-13) ----
  // 明细路径是 /danmakus (不是 /comments), 与评论类不同
  createDyDanmakuSession(url) {
    return this.request('POST', '/dy/danmaku/sessions', {
      body: { url }, timeoutMs: 90000,
    });
  }
  getDyDanmakuSession(sessionId) {
    return this.request('GET', `/dy/danmaku/sessions/${encodeURIComponent(sessionId)}`);
  }
  listDyDanmakuSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/dy/danmaku/sessions' + q);
  }
  stepDyDanmakuSession(sessionId, type = 'page', rootCid = '') {
    return this.request('POST', `/dy/danmaku/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishDyDanmakuSession(sessionId) {
    return this.request('POST', `/dy/danmaku/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listDySessionDanmakus(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/dy/danmaku/sessions/${encodeURIComponent(sessionId)}/danmakus?page=${page}&page_size=${pageSize}`);
  }

  // ---- user ----
  profile() {
    return this.request('GET', '/user/profile');
  }

  // ---- tasks (平台采集; 2026-09 单服务融合后路径为 /platform/*, 与转链 /tasks 区分) ----
  submitTask(capability, items, idempotencyKey, force = false) {
    return this.request('POST', '/platform/tasks', {
      body: { capability, items, force },
      headers: { 'X-Idempotency-Key': idempotencyKey },
    });
  }
  getTask(taskId) {
    return this.request('GET', `/platform/tasks/${encodeURIComponent(taskId)}`);
  }
  createExport(taskId) {
    return this.request('POST', `/platform/tasks/${encodeURIComponent(taskId)}/export`);
  }
  getExport(exportId) {
    return this.request('GET', `/platform/exports/${encodeURIComponent(exportId)}`);
  }

  // ---- comments session (xhs_comments v2 分步会话采集, 2026-10-10) ----
  createCommentSession(url) {
    // 建会话内含转链 + 互动数采集 (服务端串行 HTTP), 放宽超时
    return this.request('POST', '/comments/sessions', { body: { url }, timeoutMs: 90000 });
  }
  getCommentSession(sessionId) {
    return this.request('GET', `/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/comments/sessions' + q);
  }
  stepCommentSession(sessionId, type, rootCommentId = '') {
    // 步进服务端最长执行 ~180s (滚动一页/展开一次 + 节点回传), 放宽超时
    return this.request('POST', `/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_comment_id: rootCommentId }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishCommentSession(sessionId) {
    return this.request('POST', `/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- dy comments session (dy_comments 分步会话采集, 2026-10-15) ----
  // 与 xhs comments session 平行, 路径前缀 /dy/comments; 步进参数为 root_cid
  createDyCommentSession(url, mode = '', { asyncProbe = false } = {}) {
    // 建会话内含节点免费 probe 探测 (服务端默认 60s 超时), 放宽超时。
    // mode (2026-11-11): main=只采一级 (默认) / both=一二级同采 / sub=只采二级回复;
    // 空串不传 = 服务端默认 main (向后兼容老服务端)。
    // asyncProbe (2026-12-01): 两段式 —— 只落行, 立即返回 status=probing 快照。
    const body = mode ? { url, mode } : { url };
    return this.startSession('/dy/comments/sessions', body, { asyncProbe });
  }

  /**
   * 两段式建会话第一段 (2026-12-01): 带 X-Session-Async 头。
   *
   * 服务端只落会话行 + 把节点探测丢到后台, 立即返回 status='probing' 快照 ——
   * 「排队等节点」不再塞进一条 HTTP 请求里 (旧实现排队可达 10 分钟, 而客户端只有
   * 90s 超时, 必然超时重试, 每次重试又新建一条会话把队列越排越长)。
   * 老服务端不认这个头, 会退化成同步返回, 调用方按返回的 status 判断即可。
   */
  startSession(apiPath, body = {}, { asyncProbe = true } = {}) {
    const headers = asyncProbe ? { 'X-Session-Async': '1' } : {};
    return this.request('POST', apiPath, { body, timeoutMs: START_TIMEOUT_MS, headers });
  }

  /**
   * 两段式建会话第二段: 轮询会话直到离开 probing (active/failed/expired)。
   *
   * 每次 GET 都是短请求, 进程被上层工具掐断后重跑 wait 即可续等, 服务端后台探测
   * 不受影响 (不会因为客户端断开而丢会话)。超时也返回最后一次快照, 由调用方按
   * status 决定下一步。
   * @param {(sid: string) => Promise<object>} getFn 会话详情方法
   * @param {number} maxWaitMs 本地最多等多久 (默认 240s)
   * @param {(snap: object, waitedSec: number) => void} onTick 每轮回调 (打进度用)
   */
  async waitSessionReady(getFn, sessionId, { maxWaitMs = 240000, intervalMs = 5000,
                                             onTick } = {}) {
    const started = Date.now();
    let waited = 0;
    let snap = await getFn(sessionId);
    while (snap && snap.status === SESSION_PROBING && waited < maxWaitMs) {
      if (onTick) onTick(snap, Math.round(waited / 1000), false);
      await sleep(Math.min(intervalMs, Math.max(0, maxWaitMs - waited)));
      waited = Date.now() - started;
      snap = await getFn(sessionId);
    }
    if (onTick) onTick(snap, Math.round(waited / 1000), true);
    return snap;
  }
  getDyCommentSession(sessionId) {
    return this.request('GET', `/dy/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listDyCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/dy/comments/sessions' + q);
  }
  stepDyCommentSession(sessionId, type, rootCid = '') {
    // 步进服务端最长执行 ~180s (滚动一页/展开一次 + 节点回传), 放宽超时
    return this.request('POST', `/dy/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishDyCommentSession(sessionId) {
    return this.request('POST', `/dy/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listDySessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/dy/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- ks comments session (ks_comments 分步会话采集, 2026-10-16) ----
  // 与 dy comments session 平行, 路径前缀 /ks/comments; 步进参数为 root_cid
  createKsCommentSession(url) {
    // 建会话内含节点免费 probe 探测 (服务端默认 60s 超时), 放宽超时
    return this.request('POST', '/ks/comments/sessions', { body: { url }, timeoutMs: 90000 });
  }
  getKsCommentSession(sessionId) {
    return this.request('GET', `/ks/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listKsCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/ks/comments/sessions' + q);
  }
  stepKsCommentSession(sessionId, type, rootCid = '') {
    // 步进服务端最长执行 ~180s (滚动一页/展开一次 + 节点回传), 放宽超时
    return this.request('POST', `/ks/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishKsCommentSession(sessionId) {
    return this.request('POST', `/ks/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listKsSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/ks/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- b comments session (b_comments 分步会话采集, 2026-10-19) ----
  // 与 ks/dy comments session 平行, 路径前缀 /b/comments; 步进参数为 root_cid
  createBCommentSession(url) {
    // 建会话内含节点免费 probe 探测 (服务端默认 60s 超时), 放宽超时
    return this.request('POST', '/b/comments/sessions', { body: { url }, timeoutMs: 90000 });
  }
  getBCommentSession(sessionId) {
    return this.request('GET', `/b/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listBCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/b/comments/sessions' + q);
  }
  stepBCommentSession(sessionId, type, rootCid = '') {
    // 步进服务端最长执行 ~180s (翻一页/翻一次回复 + 节点回传), 放宽超时
    return this.request('POST', `/b/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishBCommentSession(sessionId) {
    return this.request('POST', `/b/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listBSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/b/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- wb comments session (wb_comments 分步会话采集, 2026-10-29) ----
  // 与 dy/ks/b comments session 平行, 路径前缀 /wb/comments; 步进参数为 root_cid
  // 微博主评论每页固定 20 条 (buildComments count 参数无效), 回复按 max_id 游标翻页
  createWbCommentSession(url) {
    // 建会话内含节点免费 probe 探测 (服务端默认 60s 超时), 放宽超时
    return this.request('POST', '/wb/comments/sessions', { body: { url }, timeoutMs: 90000 });
  }
  getWbCommentSession(sessionId) {
    return this.request('GET', `/wb/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listWbCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/wb/comments/sessions' + q);
  }
  stepWbCommentSession(sessionId, type, rootCid = '') {
    // 步进服务端最长执行 ~180s (翻一页主评论/翻一页回复 + 节点回传), 放宽超时
    return this.request('POST', `/wb/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishWbCommentSession(sessionId) {
    return this.request('POST', `/wb/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listWbSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/wb/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- sohu comments session (sohu_comments 分步会话采集, 2026-11-03) ----
  // ★ 与其余评论平台的差异: 服务端 httpx 直连，不派发浏览器节点；
  //   没有 expand 步 —— 盖楼回复随主评论页一次性给全 (parents 祖先链)。
  createSohuCommentSession(url) {
    // 建会话内含免费 probe (文章 SSR + 评论接口探测), 服务端默认 60s 超时
    return this.request('POST', '/sohu/comments/sessions', { body: { url }, timeoutMs: 90000 });
  }
  getSohuCommentSession(sessionId) {
    return this.request('GET', `/sohu/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listSohuCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/sohu/comments/sessions' + q);
  }
  stepSohuCommentSession(sessionId, type = 'page', rootCid = '') {
    // 服务端直连, 单步实测 1-3s; 仍留足超时余量 (服务端最坏会重试一次)
    return this.request('POST', `/sohu/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: 60000,
    });
  }
  finishSohuCommentSession(sessionId) {
    return this.request('POST', `/sohu/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listSohuSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/sohu/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- autohome comments session (autohome_comments 分步会话采集, 2026-11-04) ----
  // ★ 与其余评论平台的差异: 服务端 httpx 直连，不派发浏览器节点；
  //   没有 expand 步 —— 楼中楼/二级回复随页一次性给全；
  //   页大小由服务端按内容类型决定：论坛 20 条/页、文章 10 条/页。
  createAhCommentSession(url) {
    // 建会话内含免费 probe (论坛抓第 1 页 / 文章打 1 次评论接口), 服务端默认 60s 超时
    return this.request('POST', '/autohome/comments/sessions', { body: { url }, timeoutMs: 90000 });
  }
  getAhCommentSession(sessionId) {
    return this.request('GET', `/autohome/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listAhCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/autohome/comments/sessions' + q);
  }
  stepAhCommentSession(sessionId, type = 'page', rootCid = '') {
    // 服务端直连, 单步实测 2-5s (论坛还会补一批楼中楼); 留足超时余量
    return this.request('POST', `/autohome/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: 60000,
    });
  }
  finishAhCommentSession(sessionId) {
    return this.request('POST', `/autohome/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listAhSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/autohome/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- dcd comments session (dcd_comments 分步会话采集, 2026-11-04) ----
  // 走插件端(懂车帝内容页强制登录), 路径前缀 /dcd/comments; 步进参数为 root_cid。
  // ★无 expand 步: 楼中楼随主评论一页给全(has_expand=False), 只需 type=page。
  createDcdCommentSession(url) {
    // 建会话内含节点免费 probe 探测(插件打开内容页读 __NEXT_DATA__), 放宽超时
    return this.request('POST', '/dcd/comments/sessions', { body: { url }, timeoutMs: 90000 });
  }
  getDcdCommentSession(sessionId) {
    return this.request('GET', `/dcd/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listDcdCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/dcd/comments/sessions' + q);
  }
  stepDcdCommentSession(sessionId, type = 'page', rootCid = '') {
    // 一步 = 插件导航到内容页 + 取一页主评论 + 补楼中楼(每条最多翻 reply_list),
    // 实测 20~40s; 留足余量到 200s(与 dy 插件端会话一致)
    return this.request('POST', `/dcd/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishDcdCommentSession(sessionId) {
    return this.request('POST', `/dcd/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listDcdSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/dcd/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- zh comments session (zh_comments 分步会话采集, 2026-11-04) ----
  // 走插件端(知乎登录态 + 页面上下文无签名 fetch), 路径前缀 /zh/comments;
  // 步进参数为 root_cid。
  // ★无 expand 步(has_expand=False): 楼中楼在 page 步内随页补齐, 只需 type=page;
  //   page_size 恒 10(v5 root_comment 的 limit 写死 10, 传 20/30 也只给 10)。
  createZhCommentSession(url) {
    // 建会话内含节点免费 probe(插件打开文章/回答页取首包评论总数), 放宽超时
    return this.request('POST', '/zh/comments/sessions', { body: { url }, timeoutMs: 90000 });
  }
  getZhCommentSession(sessionId) {
    return this.request('GET', `/zh/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listZhCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/zh/comments/sessions' + q);
  }
  stepZhCommentSession(sessionId, type = 'page', rootCid = '') {
    // 一步 = 插件取一页 10 条主楼 + 逐主楼补 child_comment(间隔 0.5~1.2s),
    // 实测 10~30s; 留足余量到 200s(与 dcd 插件端会话一致)
    return this.request('POST', `/zh/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishZhCommentSession(sessionId) {
    return this.request('POST', `/zh/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listZhSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/zh/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- ig comments session (ig_comments 分步会话采集) ----
  // 走插件端(需节点已登录 Instagram 且设为境外专属);
  // 路径前缀 /ig/comments; 步进参数 root_cid。
  // ★有 expand/sub 步: page=主评论翻页 / expand=指定楼展开回复 / sub=逐楼自动推进。
  createIgCommentSession(url, mode = 'main') {
    // 两段式: 只落行立即返回 status=probing, 探测在服务端后台进行 (免费)
    // mode: main=只采一级主评论 (默认, 子评论开关关闭) / both=开启子评论 (允许 expand/sub) / sub=仅 sub 步进
    return this.startSession('/ig/comments/sessions', { url, mode: mode || 'main' }, { asyncProbe: true });
  }
  getIgCommentSession(sessionId) {
    return this.request('GET', `/ig/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listIgCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/ig/comments/sessions' + q);
  }
  stepIgCommentSession(sessionId, type = 'page', rootCid = '') {
    // 插件端翻页/展开, 排队 + 执行可能较久, 用统一长超时
    return this.request('POST', `/ig/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishIgCommentSession(sessionId) {
    return this.request('POST', `/ig/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listIgSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/ig/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- rd comments session (rd_comments 分步会话采集, 插件 v1.37.0) ----
  createRdCommentSession(url, mode = 'main', sort = '') {
    const body = { url, mode: mode || 'main' };
    if (sort) body.sort = sort;
    return this.startSession('/rd/comments/sessions', body, { asyncProbe: true });
  }
  getRdCommentSession(sessionId) {
    return this.request('GET', `/rd/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listRdCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/rd/comments/sessions' + q);
  }
  stepRdCommentSession(sessionId, type = 'page', rootCid = '') {
    return this.request('POST', `/rd/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishRdCommentSession(sessionId) {
    return this.request('POST', `/rd/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listRdSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/rd/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }

  // ---- tw comments session (tw_comments 分步会话采集, 2026-12-17) ----
  // 走插件端(sites/twitter.js, 需节点已登录 X/Twitter 且设为境外专属);
  // 路径前缀 /tw/comments; 步进参数 root_cid。
  // ★有 expand/sub 步: page=主回复翻页 / expand=指定楼展开子回复 / sub=逐楼自动推进。
  createTwCommentSession(url) {
    // 两段式: 只落行立即返回 status=probing, 探测在服务端后台进行 (免费)
    return this.startSession('/tw/comments/sessions', { url }, { asyncProbe: true });
  }
  getTwCommentSession(sessionId) {
    return this.request('GET', `/tw/comments/sessions/${encodeURIComponent(sessionId)}`);
  }
  listTwCommentSessions(page = 1, pageSize = 20, status = '') {
    const q = `?page=${page}&page_size=${pageSize}` +
      (status ? `&status=${encodeURIComponent(status)}` : '');
    return this.request('GET', '/tw/comments/sessions' + q);
  }
  stepTwCommentSession(sessionId, type = 'page', rootCid = '') {
    // 插件端翻页/展开, 排队 + 执行可能较久, 用统一长超时
    return this.request('POST', `/tw/comments/sessions/${encodeURIComponent(sessionId)}/step`, {
      body: { type, root_cid: rootCid }, timeoutMs: STEP_TIMEOUT_MS,
    });
  }
  finishTwCommentSession(sessionId) {
    return this.request('POST', `/tw/comments/sessions/${encodeURIComponent(sessionId)}/finish`);
  }
  listTwSessionComments(sessionId, page = 1, pageSize = 100) {
    return this.request('GET',
      `/tw/comments/sessions/${encodeURIComponent(sessionId)}/comments?page=${page}&page_size=${pageSize}`);
  }
}

module.exports = {
  ApiClient, BizError, NetworkError, REQUEST_TIMEOUT_MS, allowInsecureTls,
  skillHeaders, warnSkillResponse,
};
