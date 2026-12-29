#!/usr/bin/env node
/**
 * 上线可运维性检查：健康检查、优雅停机、结构化日志、错误监控、请求 ID、启动校验
 *
 * 用法:
 *   node ops-check.mjs             # 有服务端代码时检查
 *   node ops-check.mjs --strict    # 建议项也按失败处理
 *   node ops-check.mjs --source src,server
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  readJson,
  readText,
  walkFiles,
  jsonOut,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🩺 上线可运维性检查');
const strict = hasFlag('strict');

const pkg = readJson(path.join(cwd, 'package.json'));
const deps = pkg.ok ? { ...(pkg.data.dependencies || {}), ...(pkg.data.devDependencies || {}) } : {};
const SERVER_DEPS = ['fastify', 'express', 'koa', '@nestjs/core', 'hono', '@hapi/hapi', 'restify'];
const PY_DEPS = ['fastapi', 'flask', 'django'];
const detected = SERVER_DEPS.filter((dep) => deps[dep]);
const sourceDirs = (flag('source') ? String(flag('source')).split(',') : ['src', 'server', 'app', 'api', 'backend'])
  .map((dir) => path.resolve(cwd, dir))
  .filter((dir) => fs.existsSync(dir));

const files = [];
for (const dir of sourceDirs) {
  files.push(...walkFiles(dir, { exts: ['.ts', '.tsx', '.js', '.mjs', '.py', '.go'], maxFiles: 3000 }));
}
const uniqueFiles = [...new Set(files)];
const contents = uniqueFiles.map((file) => ({ file, text: readText(file) || '' }));
const allText = contents.map((item) => item.text).join('\n');
const hasPattern = (re) => re.test(allText);

const serverDetected = detected.length > 0 || hasPattern(/\b(listen|createServer|uvicorn|gunicorn|app\.run)\s*\(/);
if (!serverDetected) {
  // 纯前端/库项目没有服务端可查：这是“不适用”，不是“通过”。
  // 用 exit 2 让 doctor 归到 na（不阻塞），同时人读也能看出这项没做。
  r.info('不适用：未检测到服务端代码（纯前端/库项目可忽略本检查）');
  r.done({ failExit: false, toolError: true, extra: [c.gray('有后端后可重新运行。')] });
  process.exit(2);
}
r.info(("" + "服务端框架: " + (detected.length ? detected.join(', ') : '自定义 HTTP 服务')));
r.info(("" + "扫描 " + (uniqueFiles.length) + " 个源码文件"));

const check = (ok, passMsg, failMsg, level = 'warn') => {
  if (ok) r.ok(passMsg);
  else if (level === 'fail') r.fail(failMsg);
  else r.warn(failMsg);
};

/* 1. 健康检查 --------------------------------------------------------- */
r.section('健康检查');
const health = hasPattern(/(['"\x60]\/health(?:z|check)?['"\x60]|\/readyz|\/livez|healthCheck|health_check)/);
check(health, '存在健康检查端点（/health 或 /healthz）', '缺少健康检查端点（编排系统无法探活）', 'fail');

/* 2. 优雅停机 --------------------------------------------------------- */
r.section('优雅停机');
const sigterm = hasPattern(/SIGTERM|SIGINT/);
const close = hasPattern(/\.close\s*\(|shutdown\s*\(|server\.stop\s*\(/);
const graceful = (sigterm && close) || hasPattern(/closeWithGrace|close-with-grace/);
check(graceful, '监听 SIGTERM/SIGINT 并关闭服务（或 close-with-grace）', '没有优雅停机（SIGTERM/SIGINT + close）');
if (sigterm && !close) r.note('有信号处理但没有 close/shutdown 调用，容器重启时可能丢请求');

/* 3. 日志 ------------------------------------------------------------- */
r.section('日志');
const loggerDep = ['pino', 'winston', 'consola', 'bunyan', 'log4js', 'pino-pretty'].filter((dep) => deps[dep]);
const usesLogger = loggerDep.length > 0 || hasPattern(/\b(logger|log)\.(info|warn|error)\s*\(/);
check(usesLogger, ("" + "结构化日志: " + (loggerDep.join(', ') || 'logger 调用')), '没有结构化日志（用 pino/winston）');
const consoleCount = (allText.match(/console\.(log|debug)\s*\(/g) || []).length;
check(consoleCount === 0, '服务端代码没有 console.log', ("" + "服务端仍有 " + (consoleCount) + " 处 console.log/debug"));

/* 4. 错误监控 --------------------------------------------------------- */
r.section('错误监控');
const sentry = ['@sentry/node', '@sentry/browser', 'dd-trace', '@opentelemetry/api', 'highlight.run'].filter((dep) => deps[dep]);
check(sentry.length > 0, ("" + "错误/链路监控: " + (sentry.join(', '))), '没有错误监控（Sentry 等），线上报错只能翻日志');

/* 5. 请求 ID / 追踪 --------------------------------------------------- */
r.section('请求追踪');
const requestId = hasPattern(/requestId|reqId|x-request-id|genReqId|X-Request-ID/i) || (usesLogger && hasPattern(/\bfastify\b/i));
check(requestId, '有请求 ID（便于串联一次请求的日志）', '没有请求 ID，日志无法串联一次请求');

/* 6. 启动校验与限流 --------------------------------------------------- */
r.section('配置与防护');
const envCheck = hasPattern(/REQUIRED_ENV|requiredEnv|required_env|envalid|BaseSettings|zod[\s\S]{0,80}env|envSchema/i)
  || Boolean(deps['@fastify/env']) || hasPattern(/@fastify\/env|register\(\s*env/i);
check(envCheck, '启动时校验必填环境变量', '启动时没有校验必填环境变量');
const rateLimit = hasPattern(/rateLimit|rate-limit|slowapi|Limiter|throttle/i);
check(rateLimit, '登录/写接口有限流', '没有限流（登录/写接口易被刷）');
const timeout = hasPattern(/timeout|AbortController|AbortSignal|asyncio\.wait_for/i);
check(timeout, '外部调用有超时', '外部调用没有超时（可能无限等待）');

jsonOut({ server: detected, files: uniqueFiles.length, health, graceful: sigterm && close, logger: usesLogger, sentry });

r.done({
  failExit: true,
  // strict 交给 done()：单独赋 process.exitCode 会被覆盖
  exitWhen: strict && r.counts.warn > 0,
  extra: [
    '',
    c.gray('目标：进程能被编排系统探活、能优雅退出、出错能定位到一次请求。'),
  ],
});
