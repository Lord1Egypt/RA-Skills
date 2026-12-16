# 日志与监控配置

## 一、结构化日志

### Fastify/Pino 结构化日志配置
```typescript
// 生产环境日志配置
import { randomUUID } from 'node:crypto';

const fastify = Fastify({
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
  },
});

// 请求日志自动记录响应时间
fastify.addHook('onRequest', async (request, reply) => {
  request.log.info({ url: request.url, method: request.method }, '收到请求');
  reply.header('X-Request-ID', request.id);
});

fastify.addHook('onResponse', async (request, reply) => {
  request.log.info({
    url: request.url,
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
      scope.setTag('url', request.url);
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
      new Sentry.Replay(),
    ],
    tracesSampleRate: 0.1,
    replaysSessionSampleRate: 0.1,
    replaysOnErrorSampleRate: 1.0,
  });
}
```

## 三、健康检查与监控端点

```typescript
// /health 健康检查
fastify.get('/health', async () => {
  // 检查数据库连接
  try {
    await prisma.$queryRaw`SELECT 1`;
  } catch (e) {
    return { status: 'error', db: 'disconnected', timestamp: new Date().toISOString() };
  }
  // 检查 Redis 连接
  let redisOk = true;
  try { await redis.ping(); } catch { redisOk = false; }

  return {
    status: redisOk ? 'ok' : 'degraded',
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
    memory: process.memoryUsage(),
    db: 'connected',
    redis: redisOk ? 'connected' : 'disconnected',
  };
});

// /metrics 指标（Prometheus 格式）
import promClient from 'prom-client';
promClient.collectDefaultMetrics();
fastify.get('/metrics', async (request, reply) => {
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
