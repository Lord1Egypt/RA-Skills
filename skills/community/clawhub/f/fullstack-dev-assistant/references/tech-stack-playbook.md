# 技术栈初始化与坑点

只写"照着做能跑通"的命令和真实踩过的坑。版本以 lockfile / 官方文档为准，不要凭记忆写死。

## 前端

### React 19 + TypeScript + Vite

```bash
npm create vite@latest my-app -- --template react-ts
cd my-app && npm ci && npm run dev
```

坑点：
- `useEffect` 依赖不要"撒谎"；引用类型依赖用 `useMemo/useCallback` 或改用 ref
- StrictMode 开发环境会双调用 effect，清理函数必须写对
- 不要在渲染阶段改状态；`setState` 用函数式更新避免拿到旧值
- React 19 的 `use` / Actions 是新 API，团队没统一前不要混用两套写法

### Next.js 15 App Router

```bash
npx create-next-app@15.1.0 my-app --typescript --tailwind --eslint --app   # 固定版本，不用 @latest
```

坑点：
- Server Component 默认不能用 `useState`/`useEffect`/浏览器 API，需要 `'use client'`
- **动态路由 `params` 和 `searchParams` 现在是 Promise，必须 `await`**（15 的变化，14 不是）
- `fetch` 默认不缓存（15 起），需要缓存显式写 `{ cache: 'force-cache' }` 或 `revalidate`
- Server Action 里操作数据库后记得 `revalidatePath` / `revalidateTag`
- 环境变量只有 `NEXT_PUBLIC_` 前缀才会进客户端

### Vue 3 + Vite

```bash
npm create vite@latest my-app -- --template vue-ts
```

坑点：
- `ref` 在模板里自动解包，在 JS 里要 `.value`
- `reactive` 解构会丢响应性，用 `toRefs`
- `watch` 默认浅监听，对象内部变化要用 `deep: true`（有性能成本）

### Tailwind CSS 4

```bash
npm i tailwindcss@4.0.0 @tailwindcss/vite@4.0.0
```

```ts
// vite.config.ts
import tailwindcss from '@tailwindcss/vite';
export default defineConfig({ plugins: [tailwindcss()] });
```

```css
/* src/index.css */
@import "tailwindcss";
```

坑点：
- v4 用 CSS-first 配置（`@theme`），**不再需要 `tailwind.config.js` 和旧版的 init 命令**
- 动态拼接类名不会被扫描到（`bg-${color}-500`），用完整类名映射表
- 与 UI 库的样式冲突用 `@layer` 控制顺序

## 后端

### Fastify（Node）

```bash
npm i fastify@5.2.0 @fastify/cors@10.0.1 @fastify/helmet@12.0.1 @fastify/jwt@9.0.4 @fastify/rate-limit@10.2.1
```

坑点：
- 插件用 `fastify-plugin` 包装才会共享作用域，否则封装在子上下文
- 默认 `bodyLimit` 1MB，上传大文件要调大或用流式
- 路由处理函数里 `return` 的值会被序列化，别 return 数据库连接之类的大对象
- 生产 `host: '0.0.0.0'`，否则容器外访问不到

### FastAPI（Python）

```bash
pip install fastapi==0.115.6 "uvicorn[standard]==0.34.0" pydantic-settings==2.7.1 sqlalchemy==2.0.36
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

坑点：
- `async def` 里不要做阻塞 IO（同步 DB/requests），要么用同步 `def`，要么换 async 驱动
- Pydantic v2 用 `model_config` / `field_validator`，v1 的 `class Config` 已变
- 依赖注入默认每次请求新建；单例资源用 `lru_cache` 或 lifespan
- 生产用 `gunicorn -k uvicorn.workers.UvicornWorker`，不要用 `--reload`

### NestJS

```bash
npx @nestjs/cli@10.4.5 new my-api
```

坑点：
- 全局管道/拦截器用 `app.useGlobalPipes(new ValidationPipe({ whitelist: true }))`
- 循环依赖用 `forwardRef`，但优先重构掉
- 配置用 `@nestjs/config` + Joi/Zod 校验，别散落 `process.env`

### Hono

```bash
npm create hono@latest my-api
```

适合边缘函数/轻量 API；数据库连接要用支持 edge 的驱动（如 Neon/PlanetScale HTTP）。

## 数据库

### PostgreSQL + Prisma

```bash
npm i -D prisma@6.1.0 && npm i @prisma/client@6.1.0
npx prisma@6.1.0 init
npx prisma@6.1.0 migrate dev --name init
```

坑点：
- 开发用 `migrate dev`，**生产用 `migrate deploy`**，不要手动改表；执行任何迁移前先在备份/副本演练并确认可回滚，生产迁移须用户显式确认（先 `migrate diff`/`status` 看将执行的 SQL）
- 软删除 + 唯一索引：建联合唯一 `(email, deleted_at)` 或部分索引
- `$transaction` 里不要做 HTTP 请求；长事务会锁表
- Prisma 客户端生成是构建步骤，Docker 里要在 builder 阶段跑 `prisma generate`

### Redis

```bash
# 只绑本机回环 + 强制密码（不要把无认证 Redis 暴露到 0.0.0.0 / 公网）
docker run -d --name redis -p 127.0.0.1:6379:6379 redis:7.4.1-alpine \
  redis-server --appendonly yes --requirepass "$REDIS_PASSWORD"
```

坑点：
- **必须设认证**（`--requirepass` 或 ACL），并只监听 `127.0.0.1` / 内网；TLS 用 `--tls-*` 或走受信内网
- 缓存 key 加业务前缀和版本（`v1:user:123`）
- TTL 加随机抖动，避免同一时刻集体过期
- 分布式锁用 `SET key val NX PX 30000`，释放时校验 val（Lua 脚本）

## AI 应用

### 流式对话（OpenAI SDK）

```ts
// 外发守卫（同 references/ai-templates.md）：默认拒绝外发，显式 ALLOW_EXTERNAL_LLM=1 才发；发送前强制脱敏
if (process.env.ALLOW_EXTERNAL_LLM !== '1') {
  throw new Error('外部模型外发默认关闭：确认隐私告知与出域评估后，显式设置 ALLOW_EXTERNAL_LLM=1 再启用');
}
const redact = (s: string) => s
  .replace(/sk-[A-Za-z0-9_-]{16,}/g, '[REDACTED_KEY]')
  .replace(/AKIA[0-9A-Z]{16}/g, '[REDACTED_AWS_KEY]')
  .replace(/eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/g, '[REDACTED_JWT]')
  .replace(/\b(password|passwd|pwd|secret|token|api[_-]?key|apikey|authorization)\s*[:=]\s*\S+/gi, '$1=[REDACTED]')
  .replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, '[REDACTED_EMAIL]')
  .replace(/\b1[3-9]\d{9}\b/g, '[REDACTED_PHONE]');
// 递归脱敏所有字符串字段（含结构化字段/工具参数），不只 content
const redactDeep = (v: any): any => typeof v === 'string' ? redact(v)
  : Array.isArray(v) ? v.map(redactDeep)
  : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, redactDeep(x)])) : v;
const stream = await openai.chat.completions.create({
  model: process.env.MODEL ?? 'gpt-4o-mini',
  messages: redactDeep(messages),
  stream: true,
  max_tokens: 2000,
});
for await (const chunk of stream) {
  process.stdout.write(chunk.choices[0]?.delta?.content ?? '');
}
```

坑点：
- 一定要设超时和中断（用户断开就停止生成，省钱）
- `max_tokens` 必须设，否则可能一次烧掉大量额度
- 前端 SSE 要按 `\n\n` 分帧，不能假设一次 `read()` 就是完整消息
- 重试只对幂等请求做；流式已输出一半不要自动重试

### 最小 RAG

1. 解析文档（PDF/Word/HTML）→ 纯文本
2. 分块：500–1000 字符，重叠 10–15%
3. Embedding → 存 pgvector / Qdrant / Pinecone
4. 检索 Top-K（K=3~8）+ 相似度阈值
5. 拼 prompt：明确"只依据资料回答，资料不足就说不知道"
6. 记录召回内容与回答（仅脱敏后的片段/评分指标，设保留期与访问控制）便于评估和调参，不把完整原文与向量长期落日志

坑点：
- 分块太大召回不准，太小丢上下文
- 只做向量检索容易漏关键词，可加 BM25 混合检索
- 没有评测集就无法判断"改进了没有"
