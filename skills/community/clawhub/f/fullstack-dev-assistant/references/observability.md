# 日志与监控配置

## 一、结构化日志

### Fastify/Pino 结构化日志配置
```typescript
// 生产环境日志配置
import { randomUUID } from 'node:crypto';

const fastify = Fastify({
  // 关闭 Fastify 自带请求日志：它默认会把完整 URL（含 query）打出来；
  // 改用下面 onRequest/onResponse 的脱敏日志（只记路径）。
  disableRequestLogging: true,
  // 请求 ID：Fastify 选项，不是 logger 选项
  genReqId: (req) => (req.headers['x-request-id'] as string) || randomUUID(),
  logger: {
    level: process.env.LOG_LEVEL || 'info',
    // 开发环境 pretty print
    transport: process.env.NODE_ENV === 'development' ? {
      target: 'pino-pretty',
      options: { colorize: true, translateTime: 'HH:MM:ss' },
    } : undefined,
    // 结构化基础字段
    base: {
      service: 'my-app',
      version: process.env.npm_package_version,
      env: process.env.NODE_ENV,
    },
    // 敏感字段不落日志：认证头、Cookie 一律打码
    redact: ['req.headers.authorization', 'req.headers.cookie'],
  },
});

// 请求日志自动记录响应时间
fastify.addHook('onRequest', async (request, reply) => {
  // 只记路径，不记完整 query（query 里可能带 token / 验证码 / 手机号）
  request.log.info({ url: request.url.split('?')[0], method: request.method }, '收到请求');
  reply.header('X-Request-ID', request.id);
});

fastify.addHook('onResponse', async (request, reply) => {
  request.log.info({
    url: request.url.split('?')[0], // 不记 query：可能带 token / 验证码 / 手机号
    method: request.method,
    statusCode: reply.statusCode,
    responseTime: reply.getResponseTime(),
  }, '请求完成');
});
```

日志格式（JSON，便于 ELK/Loki 等日志系统收集）：
```json
{"level":30,"time":1700000000000,"reqId":"xxx","method":"GET","url":"/api/users","statusCode":200,"responseTime":45}
```

### 日志级别规范
- `error`：错误，需要立即处理（接口500、数据库连接失败）
- `warn`：警告，需要关注但不影响服务（重试成功、配置不合理）
- `info`：常规信息（服务启动、请求完成、关键业务节点）
- `debug`：调试信息（开发环境打开，生产环境关闭）

**不要打日志的内容**：密码、Token、身份证、手机号等敏感信息。

## 二、Sentry 错误监控接入

### 后端接入
```typescript
import * as Sentry from '@sentry/node';

if (process.env.SENTRY_DSN) {
  Sentry.init({
    dsn: process.env.SENTRY_DSN,
    environment: process.env.NODE_ENV,
    release: process.env.npm_package_version,
    tracesSampleRate: process.env.NODE_ENV === 'production' ? 0.1 : 1.0,
  });
  // Fastify 错误上报
  fastify.setErrorHandler((error, request, reply) => {
    Sentry.withScope((scope) => {
      scope.setUser({ id: request.user?.id });
      scope.setTag('url', request.url.split('?')[0]); // 上报前同样去掉 query，避免把令牌送到第三方
      Sentry.captureException(error);
    });
    // 原有错误处理...
  });
}
```

### 前端接入 (React)
```tsx
import * as Sentry from '@sentry/react';

if (import.meta.env.PROD && import.meta.env.VITE_SENTRY_DSN) {
  Sentry.init({
    dsn: import.meta.env.VITE_SENTRY_DSN,
    integrations: [
      new Sentry.BrowserTracing({
        routingInstrumentation: Sentry.reactRouterV6Instrumentation(useEffect, useLocation),
      }),
      new Sentry.Replay({ maskAllInputs: true, maskAllText: true }),
    ],
    tracesSampleRate: 0.1,
    replaysSessionSampleRate: 0.1,
    replaysOnErrorSampleRate: 1.0,
  });
}
```

注意：日志、错误上报和 Session Replay 都可能携带个人信息（手机号、邮箱、Token、输入内容）。开启前做脱敏（如 `maskAllInputs` / 过滤敏感字段），按适用法规与隐私政策告知用户并取得同意；密码、密钥、身份证号不要进入任何日志或遥测。`tracesSampleRate` 等采样率按数据合规要求调整，非必要不采集。

## 三、健康检查与监控端点

```typescript
// /ready 就绪检查：依赖不可用时必须返回 503，不能返回 200 + status:'error'
// （负载均衡/Docker HEALTHCHECK 看的是状态码，200 会被当成已就绪）
fastify.get('/health', async (request, reply) => {
  // 检查数据库连接
  let dbOk = true;
  try {
    await prisma.$queryRaw`SELECT 1`;
  } catch {
    dbOk = false;
  }
  // 检查 Redis 连接
  let redisOk = true;
  try { await redis.ping(); } catch { redisOk = false; }

  const ready = dbOk && redisOk;
  reply.code(ready ? 200 : 503);
  // 健康检查端点对公网只返回最小必要状态：ok/unavailable + 时间，不暴露 uptime、内存、依赖拓扑等运行细节
  return {
    status: ready ? 'ok' : 'unavailable',
    timestamp: new Date().toISOString(),
  };
});

// /metrics 指标（Prometheus 格式）：只在管理网/鉴权后开放，不要裸露到公网
import promClient from 'prom-client';
promClient.collectDefaultMetrics();
fastify.get('/metrics', async (request, reply) => {
  // ① 仅允许内网/本机来源；② 或校验管理令牌（从环境变量读，不写死在代码里）
  const ip = request.ip || '';
  const localOnly = ip === '127.0.0.1' || ip === '::1' || ip.startsWith('10.') || ip.startsWith('192.168.');
  const tokenOk = request.headers.authorization === `Bearer ${process.env.METRICS_TOKEN || ''}` && Boolean(process.env.METRICS_TOKEN);
  if (!localOnly && !tokenOk) { reply.code(403).send({ error: 'forbidden' }); return; }
  reply.header('Content-Type', promClient.register.contentType);
  return promClient.register.metrics();
});
```

## 四、生产环境告警建议
1. **5xx 错误率 > 1%**：接口错误太多，报警
2. **接口 P95 响应时间 > 500ms**：性能下降
3. **进程重启次数**：如果服务频繁重启，有崩溃问题
4. **CPU/内存使用率 > 80%**：资源不足，考虑扩容
5. **数据库连接数 > 80%**：连接池快满了
6. **磁盘剩余空间 < 10%**：磁盘快满了，日志/数据占满会导致服务挂掉
