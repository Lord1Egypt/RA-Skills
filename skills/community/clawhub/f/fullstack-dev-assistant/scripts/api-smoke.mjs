#!/usr/bin/env node
/**
 * API 冒烟测试：批量端点、认证、POST/PUT、期望状态码，支持从 OpenAPI/Swagger 自动生成用例
 *
 * 用法:
 *   node api-smoke.mjs http://localhost:3000
 *   node api-smoke.mjs --base http://localhost:3000 --token xxx \
 *     --endpoints /api/users,/api/users/1:200,/api/orders:401
 *   node api-smoke.mjs --method POST --path /api/login \
 *     --data '{"email":"a@b.com","password":"123456"}' --expect 200
 *   node api-smoke.mjs --openapi openapi.json --dry-run
 *   node api-smoke.mjs --openapi openapi.json --include-methods GET,HEAD
 *   node api-smoke.mjs --header "X-Tenant: demo" --header "Accept-Language: zh-CN"
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  hasFlag,
  valueFlag,
  args,
  httpRequest,
  readStructured,
  c,
} from './_lib.mjs';

const cwd = targetDir();
// 目标地址与凭据只认命令行：项目里的 fda.config.json 是仓库内容，不能让它改掉
// 用户显式选择的目标或偷偷带上凭据（扫描器关注：project setting 覆盖凭据目标）。
const cli = (name, fallback = undefined) =>
  args.flags[name] !== undefined ? args.flags[name] : fallback;
// --token 后面没跟值会被解析成 true，直接当字符串用会在 slice 处崩栈
if (args.flags.token === true) {
  console.error('❌ --token 必须跟 token 值，例如 --token=eyJhbGci...');
  process.exit(2);
}
// 凭据只认显式命令行 --token / --header：不读取环境变量，避免把环境里的 API_TOKEN 隐式发往测试目标
const token = cli('token') || null;
// --timeout 非法值（abc/0/-1）会被算成 NaN 传给 httpRequest，Node 在 timers 层直接崩栈；
// 参数写错属于"工具没用对"，与"服务不可达"区分，出口直接 2。
const timeoutSeconds = Number(cli('timeout', 8));
if (!Number.isFinite(timeoutSeconds) || timeoutSeconds <= 0) {
  console.error(("" + "❌ --timeout 需要正数秒，收到: " + (cli('timeout'))));
  console.error('用法: node scripts/api-smoke.mjs --timeout 8');
  process.exit(2);
}
const timeout = timeoutSeconds * 1000;
const dryRun = hasFlag('dry-run');

const parseHeaders = () => {
  const headers = {};
  const list = [];
  const raw = args.flags.header;
  if (raw !== undefined) list.push(...(Array.isArray(raw) ? raw : [raw]));
  const argv = process.argv.slice(2);
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--header' && argv[i + 1]) list.push(argv[i + 1]);
    if (argv[i].startsWith('--header=')) list.push(argv[i].slice('--header='.length));
  }
  for (const item of list) {
    const index = String(item).indexOf(':');
    if (index > 0) headers[String(item).slice(0, index).trim()] = String(item).slice(index + 1).trim();
  }
  return headers;
};

const customHeaders = parseHeaders();
const hasCredentialHeaders = Boolean(token) || Object.keys(customHeaders).length > 0;
const headers = {
  'Content-Type': 'application/json',
  ...(token ? { Authorization: ("" + "Bearer " + (token)) } : {}),
  ...customHeaders,
};

/* ------------------------------------------------------------------ *
 * 用例生成：手工 / OpenAPI
 * ------------------------------------------------------------------ */
const HTTP_METHODS = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options'];

function specBase(spec, fallback) {
  const server = spec.servers && spec.servers[0] && spec.servers[0].url;
  if (server) {
    const cleaned = server.replace(/\{[^}]+\}/g, '').replace(/\/$/, '');
    return /^https?:\/\//.test(cleaned) ? cleaned : new URL(cleaned || '/', fallback).toString().replace(/\/$/, '');
  }
  if (spec.host) {
    const scheme = (spec.schemes && spec.schemes[0]) || 'https';
    return ("" + (scheme) + "://" + (spec.host) + (spec.basePath || '')).replace(/\/$/, '');
  }
  return fallback;
}

function fillParams(route, params) {
  return route.replace(/\{([^}]+)\}/g, (_, name) => {
    const override = params.find((item) => item.startsWith(("" + (name) + "=")));
    if (override) return override.slice(name.length + 1);
    return /id$/i.test(name) ? '1' : 'test';
  });
}

function casesFromOpenApi(spec, fallbackBase) {
  const methods = String(cli('include-methods', 'GET'))
    .split(',')
    .map((m) => m.trim().toUpperCase())
    .filter(Boolean);
  const skip = String(cli('skip-paths', ''))
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
  const params = String(cli('param', ''))
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);

  const cases = [];
  const skipped = [];
  for (const [route, item] of Object.entries(spec.paths || {})) {
    if (skip.some((keyword) => route.includes(keyword))) {
      skipped.push(route);
      continue;
    }
    for (const method of Object.keys(item)) {
      if (!HTTP_METHODS.includes(method)) continue;
      if (!methods.includes(method.toUpperCase())) continue;
      // 参数化路径只测 GET（POST 需要真实 body，避免误报）
      if (method !== 'get' && !hasFlag('force-methods') && route.includes('{')) continue;
      cases.push({
        method: method.toUpperCase(),
        path: fillParams(route, params),
        expect: null,
        data: null,
        fromSpec: true,
      });
    }
  }
  return { cases, skipped, base: specBase(spec, fallbackBase) };
}

const openapiFile = valueFlag('openapi', 'openapi.yaml');
if (args.flags.base === true) {
  console.error('❌ --base 必须跟地址，例如 --base http://localhost:3000');
  process.exit(2);
}
// 只有显式给出的目标（--base / 位置参数 / BASE_URL）才算可信目标；
// OpenAPI 文档里的 servers 地址不可信，不能带着 Token 往那里发（防凭据外泄）。
const explicitBase =
  (typeof cli('base') === 'string' && cli('base')) ||
  args.positional.find((item) => /^https?:\/\//.test(item)) ||
  process.env.BASE_URL ||
  null;
let base = explicitBase || 'http://localhost:3000';
// 地址来自 OpenAPI 文档里的 servers（不可信）：只有这种情况才因带凭据被拒
let baseFromDoc = false;
let cases = [];
let skippedRoutes = [];
let specFormat = null;

if (openapiFile) {
  const parsed = readStructured(path.resolve(cwd, openapiFile));
  if (!parsed.ok) {
    console.error(("" + "读取 OpenAPI 失败: " + (parsed.error)));
    process.exit(1);
  }
  const generated = casesFromOpenApi(parsed.data, base);
  cases = generated.cases;
  skippedRoutes = generated.skipped;
  specFormat = parsed.format;
  if (!explicitBase) {
    base = generated.base;
    baseFromDoc = true;
  }
} else if (cli('path')) {
  cases = [
    {
      method: String(cli('method', 'GET')).toUpperCase(),
      path: cli('path'),
      expect: cli('expect') ? Number(cli('expect')) : null,
      data: cli('data') || null,
    },
  ];
} else {
  cases = String(cli('endpoints', '/,/health,/api/health'))
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
    .map((item) => {
      const [route, status] = item.split(':');
      return { method: 'GET', path: route, expect: status ? Number(status) : null, data: null };
    });
}

base = String(base).replace(/\/$/, '');
if (hasCredentialHeaders && baseFromDoc) {
  console.error('❌ 带了 Token/自定义请求头，但目标地址来自 OpenAPI 文档（不是显式指定）。');
  console.error('   拒绝把凭据发送到文档里的 server 地址；请用 --base <url> 明确目标，或去掉 --token/--header。');
  process.exit(2);
}
const targetHost = (() => {
  try { return new URL(base).hostname.toLowerCase(); } catch { return ''; }
})();
const isLoopback = ['localhost', '127.0.0.1', '::1', '[::1]'].includes(targetHost);
if (hasCredentialHeaders && !isLoopback && !args.flags['allow-remote-token']) {
  console.error(("" + "❌ 凭据（--token/--header）默认只允许发往本机（localhost/127.0.0.1），目标是 " + (targetHost || '未知主机') + "。"));
  console.error('   确认这是测试环境后可显式加 --allow-remote-token，或去掉凭据只做无认证冒烟。');
  process.exit(2);
}
const r = report(("" + "🌐 API 冒烟测试: " + (base)));
if (token) r.info(("" + "使用 Token: " + (String(token).slice(0, 6)) + "***（长度 " + (String(token).length) + "，已打码）"));
if (openapiFile) {
  const skipped = skippedRoutes.length ? ("" + "，跳过 " + (skippedRoutes.length) + " 个路径") : '';
  r.info(("" + "来源: " + (openapiFile) + "（" + (specFormat) + "，生成 " + (cases.length) + " 个用例" + (skipped) + "）"));
}

if (cases.length === 0) {
  r.fail('没有可测试的端点（检查 --openapi / --endpoints / --include-methods）');
  r.done();
  process.exit(1);
}

if (dryRun) {
  r.section('用例预览');
  for (const item of cases) r.note(("" + (item.method.padEnd(7)) + " " + (item.path) + (item.expect ? ("" + " (期望 " + (item.expect) + ")") : '')));
  r.done({ failExit: false, extra: ['', c.gray('--dry-run：未发起请求')] });
  process.exit(0);
}

let responded = 0;
const unreachable = [];
for (const item of cases) {
  const url = ("" + (base) + (item.path.startsWith('/') ? item.path : ("" + "/" + (item.path))));
  const result = await httpRequest(url, {
    method: item.method,
    headers,
    body: item.data,
    timeout,
  });

  const label = ("" + (item.method.padEnd(7)) + " " + (item.path));
  if (!result.ok) {
    // 完全没有 HTTP 响应（拒绝连接/域名错/超时）：先攒着，等看完整体再判“未验证”还是“故障”
    unreachable.push(("" + (label) + " → " + (result.error)));
    continue;
  }
  responded++;
  const expect = item.expect;
  if (expect !== null) {
    if (result.status === expect) r.ok(("" + (label) + " → " + (result.status)));
    else r.fail(("" + (label) + " → " + (result.status) + "（期望 " + (expect) + "）"));
    continue;
  }
  if (result.status >= 200 && result.status < 400) r.ok(("" + (label) + " → " + (result.status) + " (" + (result.time) + "ms)"));
  else if (result.status === 401 || result.status === 403) r.warn(("" + (label) + " → " + (result.status) + "（需要认证/权限）"));
  else if (item.fromSpec && result.status >= 400 && result.status < 500) {
    r.warn(("" + (label) + " → " + (result.status) + "（端点可达，参数/体不满足）"));
  } else r.fail(("" + (label) + " → " + (result.status)));
}

// 全部不可达 = 未验证（exit 2），不能报成“接口全挂”（exit 1）——调用方会误判
for (const line of unreachable) {
  if (responded === 0) r.warn(("" + (line) + "（未验证：服务整体不可达）"));
  else r.fail(("" + (line) + "（其他端点可达，说明这个路由本身有问题）"));
}
if (responded === 0 && unreachable.length > 0) {
  r.warn(("" + "本次 " + (unreachable.length) + " 个端点全部无响应，结论是「未验证」，不等于接口正常"));
}

// 一个都没通过（全不可达，或全是 401/403 这类未验证的警告）= 没拿到证据，不能算通过
const nothingVerified = r.counts.fail === 0 && r.counts.pass === 0;
if (nothingVerified && responded > 0) {
  r.warn('没有任何端点返回预期结果，结论是「未验证」，不等于接口正常');
}

r.done({
  toolError: (responded === 0 && unreachable.length > 0) || nothingVerified,
  extra: [
    '',
    c.gray('提示：端点可写成 /api/orders:201 指定期望状态码；--data 只对单端点模式生效。'),
  ],
});
