#!/usr/bin/env node
/**
 * HTTP 安全响应头体检：安全头缺失、CORS 反射、泄露头、Cookie 标志
 *
 * 只发 GET 请求读响应头，不改任何数据。
 *
 * 用法:
 *   node http-headers-check.mjs                                  # http://localhost:3000/
 *   node http-headers-check.mjs --base http://127.0.0.1:3000 --path /login
 *   node http-headers-check.mjs --base https://example.com --strict
 *   node http-headers-check.mjs --base http://127.0.0.1:3000 --json --report artifacts/headers.json
 */
import {
  report,
  flag,
  args,
  hasFlag,
  httpRequest,
  jsonOut,
  writeReport,
  cliRawFlag,
} from './_lib.mjs';

const portFlag = typeof args.flags.port === 'string' ? args.flags.port : flag('port');
const portBase = portFlag && portFlag !== true ? ("" + "http://localhost:" + (portFlag)) : null;
const cliTarget = (typeof args.flags.base === 'string' && args.flags.base) || args.positional[0];
const base = (cliTarget || flag('base') || process.env.BASE_URL || portBase || 'http://localhost:3000').replace(/\/$/, '');
const routeRaw = String(flag('path') || '/');
const route = routeRaw.startsWith('/') ? routeRaw : ("" + "/" + (routeRaw));
const timeoutSeconds = Number(flag('timeout', 8));
if (!Number.isFinite(timeoutSeconds) || timeoutSeconds <= 0) {
  console.error(("" + "❌ --timeout 需要正数秒，收到: " + (flag('timeout'))));
  console.error('用法: node scripts/http-headers-check.mjs --timeout 8');
  process.exit(2);
}
const strict = hasFlag('strict');
const target = ("" + (base) + (route));
const r = report(("" + "🛡️  HTTP 安全响应头: " + (target)));

if (!/^https?:\/\//i.test(base)) {
  r.fail(("" + "地址必须以 http:// 或 https:// 开头，当前: " + (base)));
  r.done({ toolError: true });
  process.exit(2);
}

const res = await httpRequest(target, { timeout: timeoutSeconds * 1000 });
if (!res.ok) {
  r.warn(("" + "未验证：无法连接 " + (target) + "（" + (res.error || '请求失败') + "）—— 服务没启动就检查不了响应头"));
  jsonOut({ target, reachable: false, error: res.error || null });
  r.done({ toolError: true });
  process.exit(2);
}

const headers = {};
for (const [key, value] of Object.entries(res.headers || {})) headers[key.toLowerCase()] = String(value);
const isHttps = base.toLowerCase().startsWith('https://');
const findings = [];
r.info(("" + "HTTP " + (res.status) + "（" + (res.time) + "ms）"));
const missing = (message) => {
  findings.push(message);
  r.warn(message);
};

r.section('安全响应头');
const csp = headers['content-security-policy'] || '';
if (csp) r.ok('Content-Security-Policy: 已设置');
else missing('缺少 Content-Security-Policy（XSS 第一道防线；至少限制 script-src 与 frame-ancestors）');
if (/nosniff/i.test(headers['x-content-type-options'] || '')) r.ok('X-Content-Type-Options: nosniff');
else missing('缺少 X-Content-Type-Options: nosniff（浏览器可能按内容猜 MIME 类型）');
const frameBlocked = Boolean(headers['x-frame-options']) || /frame-ancestors/i.test(csp);
if (frameBlocked) {
  r.ok(("" + "点击劫持防护: " + (headers['x-frame-options'] ? ("" + "X-Frame-Options: " + (headers['x-frame-options'])) : 'CSP frame-ancestors')));
} else {
  missing("缺少点击劫持防护：设置 X-Frame-Options: DENY 或 CSP frame-ancestors 'none'");
}
if (headers['referrer-policy']) r.ok(("" + "Referrer-Policy: " + (headers['referrer-policy'])));
else missing('缺少 Referrer-Policy（建议 strict-origin-when-cross-origin）');
if (headers['permissions-policy']) r.ok('Permissions-Policy: 已设置');
else r.info('未设置 Permissions-Policy（可选：关闭摄像头/麦克风/定位等不需要的权限）');

r.section('HSTS / HTTPS');
if (isHttps) {
  const hsts = headers['strict-transport-security'] || '';
  if (!hsts) {
    missing('HTTPS 站点缺少 Strict-Transport-Security（建议 max-age=31536000; includeSubDomains）');
  } else {
    const age = Number((hsts.match(/max-age=(\d+)/i) || [])[1] || 0);
    if (age < 15552000) missing(("" + "HSTS max-age 偏小（" + (age) + "s，建议 ≥ 15552000 半年）"));
    else r.ok(("" + "Strict-Transport-Security: " + (hsts)));
  }
} else {
  r.info('目标不是 HTTPS：本地/内网 HTTP 不要求 HSTS（上线走 HTTPS 后再查）');
}

r.section('信息泄露');
if (headers['x-powered-by']) {
  missing(("" + "响应头泄露框架：X-Powered-By: " + (headers['x-powered-by']) + "（Express 可用 app.disable('x-powered-by') 关闭）"));
} else {
  r.ok('未泄露 X-Powered-By');
}
const server = headers.server || '';
if (/[0-9]/.test(server) && /\//.test(server)) {
  missing(("" + "Server 头暴露版本号：" + (server) + "（Nginx 配 server_tokens off）"));
} else {
  r.ok('Server 头未暴露版本号或不存在');
}
for (const name of ['x-aspnet-version', 'x-aspnetmvc-version']) {
  if (headers[name]) missing(("" + "响应头泄露版本：" + (name) + ": " + (headers[name])));
}

r.section('CORS 与 Cookie');
const probeOrigin = 'https://fda-cors-probe.example';
const corsRes = await httpRequest(target, { timeout: timeoutSeconds * 1000, headers: { Origin: probeOrigin } });
if (!corsRes.ok) {
  r.info('CORS 探测请求失败，跳过（不影响前面的响应头结论）');
} else {
  const ch = {};
  for (const [key, value] of Object.entries(corsRes.headers || {})) ch[key.toLowerCase()] = String(value);
  const acao = ch['access-control-allow-origin'] || '';
  const acac = /^true$/i.test(ch['access-control-allow-credentials'] || '');
  if (acao === probeOrigin && acac) {
    findings.push('CORS 反射任意 Origin 且允许凭据');
    r.fail(("" + "CORS 反射任意 Origin 且允许凭据（ACAO 回显 " + (probeOrigin) + " + ACAC: true）——任何网站都能带用户 Cookie 读接口"));
  } else if (acao === probeOrigin) {
    findings.push('CORS 反射任意 Origin');
    r.warn('CORS 反射任意 Origin（ACAO 回显探测源），未允许凭据但建议改成白名单');
  } else if (acao === '*' && acac) {
    findings.push('CORS * 与 Allow-Credentials 冲突');
    r.fail('CORS 配置非法：Access-Control-Allow-Origin: * 同时 Allow-Credentials: true（浏览器会拒绝，通常说明配置写错）');
  } else if (acao === '*') {
    r.info('CORS: Access-Control-Allow-Origin: *（公开 API 可接受；带登录态的接口不要用 *）');
  } else if (acao) {
    r.ok(("" + "CORS 允许来源: " + (acao)));
  } else {
    r.info('未返回 CORS 头（同源调用不需要，跨域调用需配置白名单）');
  }
}
const cookies = [];
for (const [key, value] of Object.entries(res.headers || {})) {
  if (key.toLowerCase() !== 'set-cookie') continue;
  for (const item of [].concat(value)) cookies.push(...String(item).split(/,(?=\s*[A-Za-z0-9_-]+=)/));
}
if (cookies.length > 0) {
  const issues = [];
  for (const cookie of cookies) {
    const name = (cookie.split('=')[0] || '').trim();
    if (!/;\s*httponly\b/i.test(cookie)) issues.push(("" + (name) + " 缺 HttpOnly"));
    if (!/;\s*samesite\b/i.test(cookie)) issues.push(("" + (name) + " 缺 SameSite"));
    if (isHttps && !/;\s*secure\b/i.test(cookie)) issues.push(("" + (name) + " 缺 Secure"));
  }
  if (issues.length > 0) missing(("" + "Set-Cookie 标志不全: " + ([...new Set(issues)].slice(0, 5).join('；'))));
  else r.ok(("" + "Set-Cookie 标志齐全（" + (cookies.length) + " 条）"));
} else {
  r.ok('响应未设置 Cookie（无 Cookie 标志问题）');
}

const summary = {
  title: 'HTTP 安全响应头',
  target,
  reachable: true,
  status: res.status,
  https: isHttps,
  findings,
};
jsonOut(summary);
if (cliRawFlag('report')) {
  const file = writeReport(cliRawFlag('report'), summary);
  r.info(("" + "报告已写入 " + (file)));
}

r.done({ exitWhen: strict && findings.length > 0 });
