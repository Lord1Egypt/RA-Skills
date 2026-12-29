#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const C = require('./client');
const { fromCollection } = require('./collection');

const HELP = `用法: node zzr-postman.js <命令> [参数]

  init                                  生成配置文件（不覆盖已有配置）
  status                                查看配置与登录会话状态
  login <auth> [--account 名称] [--code 123456]  登录并缓存会话
  logout [auth|all]                     清除本地会话
  call <service> <METHOD> <path> [选项] 调用接口
  call --request <file.json>            按请求文件调用（对象或数组）
  call <service> --collection <file> --name <请求名> [--var k=v]
  smoke [service|all] [--code 123456]   用订单分页接口验证登录和调用

call 选项:
  --query k=v      查询参数，可重复
  --form k=v       表单参数，可重复
  --json <json|@file>  JSON 请求体
  --header k:v     额外请求头，可重复
  --gray <值>      本次请求的 gray 请求头
  --auth <auth>    覆盖登录配置，可用 oms、oms:账号名
  --account <名称> 使用该登录类型下的指定账号
  --no-auth        不带登录态
  --code <验证码>  需要登录时使用的动态验证码
  --out <file>     将完整结果写入文件
  --config <file>  使用其他配置文件`;

const MULTI = new Set(['query', 'form', 'header', 'var']);
const FLAGS = new Set(['no-auth', 'help']);

function parseArgs(argv) {
  const pos = [], opt = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) { pos.push(a); continue; }
    const eq = a.indexOf('=');
    const key = eq > 0 ? a.slice(2, eq) : a.slice(2);
    if (FLAGS.has(key)) { opt[key] = true; continue; }
    const val = eq > 0 ? a.slice(eq + 1) : argv[++i];
    if (val === undefined) throw new C.Fail(`--${key} 缺少参数`);
    if (MULTI.has(key)) (opt[key] ||= []).push(val); else opt[key] = val;
  }
  return { pos, opt };
}

function kv(list, sep = '=') {
  const o = {};
  for (const item of list || []) {
    const i = item.indexOf(sep);
    if (i <= 0) throw new C.Fail(`参数格式错误：${item}`);
    const k = item.slice(0, i).trim(), v = item.slice(i + 1);
    o[k] = k in o ? [].concat(o[k], v) : v;
  }
  return o;
}

function jsonArg(v) {
  const text = v.startsWith('@') ? fs.readFileSync(v.slice(1), 'utf8').replace(/^\uFEFF/, '') : v;
  try { JSON.parse(text); } catch { throw new C.Fail('--json 不是合法 JSON，建议改用 --json @文件'); }
  return text;
}

async function guard(fn, ctx = {}) {
  try { return await fn(); } catch (e) {
    if (e instanceof C.Fail) return { ok: false, ...ctx, error: e.message, ...e.extra };
    return { ok: false, ...ctx, error: `执行异常：${e.message}` };
  }
}

function status(cfg) {
  const sessions = C.loadSessions();
  return {
    ok: true,
    config: C.CONFIG,
    env: cfg.env,
    gray: cfg.gray || '',
    auth: Object.fromEntries(Object.entries(cfg.auth).map(([n, a]) => {
      const profiles = C.profilesOf(cfg);
      const current = profiles[n] || {};
      const s = sessions[n];
      const live = s && Date.now() + (s.clockOffset || 0) < s.sessionExpiresAt;
      const accounts = a.accounts && typeof a.accounts === 'object'
        ? Object.fromEntries(Object.keys(a.accounts).map((account) => {
          const profile = `${n}:${account}`;
          const item = profiles[profile] || {};
          const saved = sessions[profile] || (current.account === account ? s : null);
          const alive = saved && Date.now() + (saved.clockOffset || 0) < saved.sessionExpiresAt;
          return [account, {
            username: item.username || '',
            configured: !!(item.username && item.password),
            autoCode: !!item.totpSecret,
            session: alive ? new Date(saved.sessionExpiresAt - (saved.clockOffset || 0)).toISOString() : null,
          }];
        }))
        : undefined;
      return [n, {
        type: a.type || n,
        username: current.username || '',
        configured: !!(current.username && current.password),
        autoCode: !!current.totpSecret,
        default: a.accounts ? (a.default || Object.keys(a.accounts)[0]) : undefined,
        accounts,
        session: live ? new Date(s.sessionExpiresAt - (s.clockOffset || 0)).toISOString() : null,
      }];
    })),
    services: Object.fromEntries(Object.keys(cfg.services).map((n) => {
      const s = C.serviceOf(cfg, n);
      return [n, { base: s.base, auth: s.auth || null }];
    })),
  };
}

function authName(cfg, n, account) {
  const requested = C.profilesOf(cfg)[n] ? n : C.serviceOf(cfg, n).auth;
  return C.resolveAuthName(cfg, requested, account);
}

async function main() {
  const { pos, opt } = parseArgs(process.argv.slice(2));
  const cmd = pos.shift();
  if (!cmd || opt.help || cmd === 'help') { console.log(HELP); return; }
  if (cmd === 'init') return { ok: true, config: C.init() };
  const cfg = C.loadConfig(opt.config ? path.resolve(opt.config) : C.CONFIG);
  if (opt.gray !== undefined) cfg.gray = opt.gray;

  if (cmd === 'status') return status(cfg);
  if (cmd === 'login') {
    const n = authName(cfg, pos[0], opt.account);
    const s = await C.login(cfg, n, { code: opt.code });
    return { ok: true, auth: n, expiresAt: new Date(s.sessionExpiresAt - (s.clockOffset || 0)).toISOString() };
  }
  if (cmd === 'logout') {
    const names = !pos[0] || pos[0] === 'all' ? Object.keys(C.loadSessions()) : [authName(cfg, pos[0], opt.account)];
    names.forEach((n) => C.saveSession(n, null));
    return { ok: true, cleared: names };
  }
  if (cmd === 'smoke') {
    const list = !pos[0] || pos[0] === 'all' ? ['b2b', 'order', 'openPlatformOrder'] : [pos[0]];
    const results = [];
    for (const s of list) {
      const svc = C.serviceOf(cfg, s);
      const code = list.length === 1 || cfg.auth[svc.auth]?.type === 'oms' ? opt.code : undefined;
      results.push(await guard(() => C.smoke(cfg, s, code), { service: s }));
    }
    return { ok: results.every((r) => r.ok), results };
  }
  if (cmd === 'call') {
    let reqs;
    if (opt.request) {
      const data = C.readRequest(opt.request);
      reqs = Array.isArray(data) ? data : [data];
    } else if (opt.collection) {
      reqs = [{ service: pos[0], ...fromCollection(opt.collection, opt.name, kv(opt.var)) }];
    } else {
      const [service, method, p] = pos;
      if (!p) throw new C.Fail('用法：call <service> <METHOD> <path>');
      const r = { service, method, path: p };
      if (opt.query) r.query = kv(opt.query);
      if (opt.form) r.form = kv(opt.form);
      if (opt.json) r.json = jsonArg(opt.json);
      if (opt.header) r.headers = Object.fromEntries(Object.entries(kv(opt.header, ':')).map(([k, v]) => [k, String(v).trim()]));
      reqs = [r];
    }
    const results = [];
    for (const r of reqs) {
      const merged = { ...r, code: r.code || opt.code, auth: opt.auth || r.auth, account: opt.account || r.account, noAuth: opt['no-auth'] || r.noAuth };
      results.push(await guard(() => C.call(cfg, merged), { service: r.service, path: r.path }));
    }
    return results.length === 1 ? results[0] : { ok: results.every((r) => r.ok), results };
  }
  throw new C.Fail(`未知命令 ${cmd}，执行 help 查看用法`);
}

main().then((res) => {
  if (!res) return;
  const { opt } = parseArgs(process.argv.slice(2));
  const text = JSON.stringify(res, null, 2);
  if (opt.out) {
    fs.mkdirSync(path.dirname(path.resolve(opt.out)), { recursive: true });
    fs.writeFileSync(opt.out, text);
  }
  console.log(text);
  if (!res.ok) process.exitCode = 1;
}).catch((e) => {
  console.log(JSON.stringify({ ok: false, error: e.message, ...(e.extra || {}) }, null, 2));
  process.exitCode = 1;
});
