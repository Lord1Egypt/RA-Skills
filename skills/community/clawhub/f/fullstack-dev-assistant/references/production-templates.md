# 生产级代码模板

可直接复制，但**上线前必须逐行确认环境变量、端口、健康检查、退出码**。

## 一、Node.js 后端

### 1. Fastify 启动入口（ESM + TypeScript）

```ts
// src/server.ts
import Fastify from 'fastify';
import cors from '@fastify/cors';
import helmet from '@fastify/helmet';
import rateLimit from '@fastify/rate-limit';
import jwt from '@fastify/jwt';
import { fileURLToPath } from 'node:url';

const REQUIRED_ENV = ['DATABASE_URL', 'JWT_SECRET', 'CORS_ORIGIN'];
const missing = REQUIRED_ENV.filter((key) => !process.env[key]);
if (missing.length > 0) throw new Error(`缺少环境变量: ${missing.join(', ')}`);

export async function buildServer() {
  const app = Fastify({
    // 关闭默认请求日志（默认会记含 query 的完整 URL），需要时用脱敏后的日志自行记录
    disableRequestLogging: true,
    logger: {
      level: process.env.LOG_LEVEL ?? 'info',
      redact: ['req.headers.authorization', 'req.headers.cookie'],
      transport:
        process.env.NODE_ENV === 'development'
          ? { target: 'pino-pretty', options: { translateTime: 'SYS:standard' } }
          : undefined,
    },
  });

  await app.register(helmet);
  await app.register(cors, {
    // 带凭证时必须是具体域名列表，不能用 '*'
    origin: process.env.CORS_ORIGIN!.split(',').map((s) => s.trim()),
    credentials: true,
  });
  await app.register(rateLimit, { max: 100, timeWindow: '1 minute' });
  await app.register(jwt, { secret: process.env.JWT_SECRET! });

  app.get('/health', async () => ({ status: 'ok', time: Date.now() }));
  app.get('/health/ready', async () => {
    // 探活时确认关键依赖可用，失败返回 503 让编排系统摘流量
    await app.prisma.$queryRaw`SELECT 1`;
    return { status: 'ready' };
  });

  app.setErrorHandler((error, request, reply) => {
    const status = error.statusCode ?? 500;
    if (status >= 500) {
      request.log.error({ err: error }, 'unhandled');
      reply.code(500).send({ code: 500, message: '服务器内部错误' });
      return;
    }
    reply.code(status).send({ code: status, message: error.message });
  });

  return app;
}

const isMain = process.argv[1] === fileURLToPath(import.meta.url);
if (isMain) {
  const app = await buildServer();
  const port = Number(process.env.PORT ?? 3000);
  try {
    await app.listen({ port, host: '0.0.0.0' }); // 容器里必须 0.0.0.0
  } catch (error) {
    app.log.error(error);
    process.exit(1);
  }

  for (const signal of ['SIGTERM', 'SIGINT'] as const) {
    process.once(signal, async () => {
      await app.close(); // 优雅停机：停止接收新请求
      process.exit(0);
    });
  }
}
```

### 2. Prisma 单例

```ts
import { PrismaClient } from '@prisma/client';

const globalForPrisma = globalThis as unknown as { prisma?: PrismaClient };

export const prisma =
  globalForPrisma.prisma ??
  new PrismaClient({
    log: process.env.NODE_ENV === 'development' ? ['query', 'warn', 'error'] : ['error'],
  });

if (process.env.NODE_ENV !== 'production') globalForPrisma.prisma = prisma;
```

### 3. 分页与统一响应

```ts
export const ok = <T>(data: T, message = 'ok') => ({ code: 0, message, data });

export async function paginate<T>(
  model: { count: (args: any) => Promise<number>; findMany: (args: any) => Promise<T[]> },
  args: { where?: object; orderBy?: object; include?: object },
  query: { page?: number; pageSize?: number } = {},
) {
  const page = Math.max(1, Number(query.page) || 1);
  const pageSize = Math.min(100, Math.max(1, Number(query.pageSize) || 20));
  const [total, list] = await Promise.all([
    model.count({ where: args.where }),
    model.findMany({ ...args, skip: (page - 1) * pageSize, take: pageSize }),
  ]);
  return { list, pagination: { page, pageSize, total, totalPages: Math.ceil(total / pageSize) } };
}
```

## 二、前端

### 1. React Query 请求封装

```ts
import axios from 'axios';
import { QueryClient } from '@tanstack/react-query';

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, staleTime: 60_000, refetchOnWindowFocus: false },
    mutations: { retry: 0 },
  },
});

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? '/api',
  timeout: 15_000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res.data,
  (error) => Promise.reject(error.response?.data ?? { message: error.message }),
);
```

### 2. 错误边界

```tsx
import { Component, type ErrorInfo, type ReactNode } from 'react';

interface Props { children: ReactNode; fallback?: ReactNode }
interface State { error: Error | null }

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('ErrorBoundary', error, info.componentStack);
    // 上报 Sentry：Sentry.captureException(error)
  }

  render() {
    if (this.state.error) {
      return this.props.fallback ?? (
        <div className="p-8 text-center">
          <h2 className="text-xl font-bold mb-2">页面出错了</h2>
          <button onClick={() => location.reload()} className="rounded bg-blue-600 px-4 py-2 text-white">
            刷新重试
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
```

## 三、部署

### 1. 生产 Dockerfile（Node + Prisma）

```dockerfile
# ---------- 构建阶段 ----------
FROM node:20.18.1-alpine AS builder
WORKDIR /app
RUN apk add --no-cache openssl
COPY package*.json ./
RUN npm ci
COPY . .
RUN npx prisma@6.1.0 generate && npm run build

# ---------- 运行阶段 ----------
FROM node:20.18.1-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
RUN apk add --no-cache openssl && addgroup -S app && adduser -S app -G app

COPY package*.json ./
# 生产依赖（npm 7+ 用 --omit=dev）
RUN npm ci --omit=dev && npm cache clean --force

COPY --from=builder --chown=app:app /app/dist ./dist
COPY --from=builder --chown=app:app /app/prisma ./prisma
# Prisma 生成的客户端属于运行时产物，必须从 builder 带过来
COPY --from=builder --chown=app:app /app/node_modules/.prisma ./node_modules/.prisma
COPY --from=builder --chown=app:app /app/node_modules/@prisma ./node_modules/@prisma

USER app
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD node -e "fetch('http://127.0.0.1:3000/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["node", "dist/server.js"]
```

注意：`prisma` CLI 是 devDependency，**必须在 builder 阶段生成**；运行时只需要 `.prisma` 与 `@prisma/client`。

### 2. docker-compose 全家桶

```yaml
services:
  app:
    build: .
    ports: ['3000:3000']
    environment:
      DATABASE_URL: postgresql://postgres:${POSTGRES_PASSWORD}@db:5432/app
      REDIS_URL: redis://redis:6379
      CORS_ORIGIN: https://example.com
    depends_on:
      db: { condition: service_healthy }
      redis: { condition: service_started }
    restart: unless-stopped

  db:
    image: postgres:16.4-alpine
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: app
    volumes: ['pgdata:/var/lib/postgresql/data']
    healthcheck:
      test: ['CMD-SHELL', 'pg_isready -U postgres -d app']
      interval: 5s
      timeout: 5s
      retries: 10
    restart: unless-stopped

  redis:
    image: redis:7.2.5-alpine
    command: ['redis-server', '--appendonly', 'yes']
    volumes: ['redisdata:/data']
    restart: unless-stopped

volumes:
  pgdata:
  redisdata:
```

`.env`（不提交）：`POSTGRES_PASSWORD=<强密码>`

### 3. Nginx（1.25+ 写法）

```nginx
server {
    listen 80;
    server_name example.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    http2 on;                      # nginx >= 1.25.4；老版本用 listen 443 ssl http2;
    server_name example.com;

    ssl_certificate     /etc/nginx/cert/fullchain.pem;
    ssl_certificate_key /etc/nginx/cert/privkey.pem;

    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css application/json application/javascript application/xml image/svg+xml;

    root /var/www/app/dist;
    index index.html;

    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff2?)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    location / {
        try_files $uri $uri/ /index.html;   # HTML 不缓存
        add_header Cache-Control "no-cache";
    }

    location /api/ {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
        client_max_body_size 20m;
    }
}
```

## 四、GitHub Actions CI

```yaml
name: CI
on:
  push: { branches: [main] }
  pull_request: { branches: [main] }

jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - run: npm ci
      - run: npm run lint --if-present
      - run: npm run typecheck --if-present
      - run: npm test --if-present
      - run: npm run build --if-present
      - run: npm audit --audit-level=high
```

`--if-present` 避免没有对应脚本时 CI 直接失败；`npm audit --audit-level=high` 让高危漏洞阻断合并。
