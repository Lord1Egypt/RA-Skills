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
  flag,
  hasFlag,
  valueFlag,
  args,
  httpRequest,
  readStructured,
  c,
} from './_lib.mjs';

const cwd = targetDir();
// --token 后面没跟值会被解析成 true，直接当字符串用会在 slice 处崩栈
if (args.flags.token === true) {
  console.error('❌ --token 必须跟 token 值，例如 --token=eyJhbGci...');
  process.exit(2);
}
const token = flag('token') || process.env.API_TOKEN || null;
// --timeout 非法值（abc/0/-1）会被算成 NaN 传给 httpRequest，Node 在 timers 层直接崩栈；
// 参数写错属于"工具没用对"，与"服务不可达"区分，出口直接 2。
const timeoutSeconds = Number(flag('timeout', 8));
if (!Number.isFinite(timeoutSeconds) || timeoutSeconds <= 0) {
  console.error(`❌ --timeout 需要正数秒，收到: ${flag('timeout')}`);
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

const headers = {
  'Content-Type': 'application/json',
  ...(token ? { Authorization: `Bearer ${token}` } : {}),
  ...parseHeaders(),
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
    return `${scheme}://${spec.host}${spec.basePath || ''}`.replace(/\/$/, '');
  }
  return fallback;
}

function fillParams(route, params) {
  return route.replace(/\{([^}]+)\}/g, (_, name) => {
    const override = params.find((item) => item.startsWith(`${name}=`));
    if (override) return override.slice(name.length + 1);
    return /id$/i.test(name) ? '1' : 'test';
  });
}

function casesFromOpenApi(spec, fallbackBase) {
  const methods = String(flag('include-methods', 'GET'))
    .split(',')
    .map((m) => m.trim().toUpperCase())
    .filter(Boolean);
  const skip = String(flag('skip-paths', ''))
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
  const params = String(flag('param', ''))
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
let cases = [];
let base = (
  flag('base') ||
  args.positional.find((item) => /^https?:\/\//.test(item)) ||
  process.env.BASE_URL ||
  'http://localhost:3000'
);
let skippedRoutes = [];
let specFormat = null;

if (openapiFile) {
  const parsed = readStructured(path.resolve(cwd, openapiFile));
  if (!parsed.ok) {
    console.error(`读取 OpenAPI 失败: ${parsed.error}`);
    process.exit(1);
  }
  const generated = casesFromOpenApi(parsed.data, base);
  cases = generated.cases;
  skippedRoutes = generated.skipped;
  specFormat = parsed.format;
  if (!flag('base')) base = generated.base;
} else if (flag('path')) {
  cases = [
    {
      method: String(flag('method', 'GET')).toUpperCase(),
      path: flag('path'),
      expect: flag('expect') ? Number(flag('expect')) : null,
      data: flag('data') || null,
    },
  ];
} else {
  cases = String(flag('endpoints', '/,/health,/api/health'))
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
    .map((item) => {
      const [route, status] = item.split(':');
      return { method: 'GET', path: route, expect: status ? Number(status) : null, data: null };
    });
}

base = String(base).replace(/\/$/, '');
const r = report(`🌐 API 冒烟测试: ${base}`);
if (token) r.info(`使用 Token: ${String(token).slice(0, 6)}***（长度 ${String(token).length}，已打码）`);
if (openapiFile) {
  const skipped = skippedRoutes.length ? `，跳过 ${skippedRoutes.length} 个路径` : '';
  r.info(`来源: ${openapiFile}（${specFormat}，生成 ${cases.length} 个用例${skipped}）`);
}

if (cases.length === 0) {
  r.fail('没有可测试的端点（检查 --openapi / --endpoints / --include-methods）');
  r.done();
  process.exit(1);
}

if (dryRun) {
  r.section('用例预览');
  for (const item of cases) r.note(`${item.method.padEnd(7)} ${item.path}${item.expect ? ` (期望 ${item.expect})` : ''}`);
  r.done({ failExit: false, extra: ['', c.gray('--dry-run：未发起请求')] });
  process.exit(0);
}

let responded = 0;
const unreachable = [];
for (const item of cases) {
  const url = `${base}${item.path.startsWith('/') ? item.path : `/${item.path}`}`;
  const result = await httpRequest(url, {
    method: item.method,
    headers,
    body: item.data,
    timeout,
  });

  const label = `${item.method.padEnd(7)} ${item.path}`;
  if (!result.ok) {
    // 完全没有 HTTP 响应（拒绝连接/域名错/超时）：先攒着，等看完整体再判“未验证”还是“故障”
    unreachable.push(`${label} → ${result.error}`);
    continue;
  }
  responded++;
  const expect = item.expect;
  if (expect !== null) {
    if (result.status === expect) r.ok(`${label} → ${result.status}`);
    else r.fail(`${label} → ${result.status}（期望 ${expect}）`);
    continue;
  }
  if (result.status >= 200 && result.status < 400) r.ok(`${label} → ${result.status} (${result.time}ms)`);
  else if (result.status === 401 || result.status === 403) r.warn(`${label} → ${result.status}（需要认证/权限）`);
  else if (item.fromSpec && result.status >= 400 && result.status < 500) {
    r.warn(`${label} → ${result.status}（端点可达，参数/体不满足）`);
  } else r.fail(`${label} → ${result.status}`);
}

// 全部不可达 = 未验证（exit 2），不能报成“接口全挂”（exit 1）——调用方会误判
for (const line of unreachable) {
  if (responded === 0) r.warn(`${line}（未验证：服务整体不可达）`);
  else r.fail(`${line}（其他端点可达，说明这个路由本身有问题）`);
}
if (responded === 0 && unreachable.length > 0) {
  r.warn(`本次 ${unreachable.length} 个端点全部无响应，结论是「未验证」，不等于接口正常`);
}

r.done({
  toolError: responded === 0 && unreachable.length > 0,
  extra: [
    '',
    c.gray('提示：端点可写成 /api/orders:201 指定期望状态码；--data 只对单端点模式生效。'),
  ],
});
