# 高频业务最小实现

可直接改用的骨架。默认假设：Node 20+ / TypeScript / Fastify + Prisma + Redis。
换成 Express/Nest 时保留结构，改装饰器与注册方式即可。
**所有示例都要求密钥来自环境变量，启动时校验。**

---

## 1. 统一响应与全局错误处理

```ts
// http.ts
export interface ApiOk<T> { code: 0; message: string; data: T }
export interface ApiErr { code: number; message: string }
export const ok = <T>(data: T, message = 'ok'): ApiOk<T> => ({ code: 0, message, data });

export class AppError extends Error {
  constructor(public statusCode: number, message: string, public code = statusCode) {
    super(message);
  }
}

// server.ts
fastify.setErrorHandler((error, request, reply) => {
  const status = error instanceof AppError ? error.statusCode : (error.statusCode ?? 500);
  // 5xx 只记日志，不把内部细节返回给客户端
  if (status >= 500) {
    request.log.error({ err: error }, 'unhandled error');
    return reply.code(500).send({ code: 500, message: '服务器内部错误' });
  }
  reply.code(status).send({ code: error.code ?? status, message: error.message });
});
```

---

## 2. JWT + Refresh Token

```ts
import jwt from '@fastify/jwt';
import crypto from 'node:crypto';

await fastify.register(jwt, { secret: process.env.JWT_SECRET! });

const ACCESS_TTL = '15m';
const REFRESH_TTL_MS = 7 * 24 * 3600 * 1000;

// 登录：签发 access + refresh（refresh 存 Redis，可撤销）
fastify.post('/auth/login', async (req, reply) => {
  const { email, password } = req.body as { email: string; password: string };
  const user = await prisma.user.findUnique({ where: { email } });
  if (!user || !(await bcrypt.compare(password, user.passwordHash))) {
    throw new AppError(401, '邮箱或密码错误');
  }
  const access = fastify.jwt.sign({ sub: user.id, role: user.role }, { expiresIn: ACCESS_TTL });
  const refresh = crypto.randomBytes(32).toString('hex');
  await redis.set(`rt:${refresh}`, user.id, 'PX', REFRESH_TTL_MS);

  reply.setCookie('refresh_token', refresh, {
    httpOnly: true, secure: true, sameSite: 'lax', path: '/auth', maxAge: REFRESH_TTL_MS / 1000,
  });
  return ok({ accessToken: access, user: { id: user.id, name: user.name } });
});

// 刷新：轮换 refresh，旧 token 立即失效
fastify.post('/auth/refresh', async (req, reply) => {
  const token = req.cookies.refresh_token;
  if (!token) throw new AppError(401, '未登录');
  const userId = await redis.get(`rt:${token}`);
  if (!userId) throw new AppError(401, '登录已过期');
  await redis.del(`rt:${token}`);
  // 重新签发（略，同上；refresh 也要换新）
});

// 鉴权装饰器
fastify.decorate('authenticate', async (req: any, reply: any) => {
  try { await req.jwtVerify(); } catch { reply.code(401).send({ code: 401, message: '未登录' }); }
});
```

要点：access 短、refresh 可撤销、`httpOnly + secure`、轮换后旧 refresh 作废。

---

## 3. 分页（offset + cursor）

```ts
// offset：管理后台、页数少
export async function paginate<T>(
  model: { count: (a: any) => Promise<number>; findMany: (a: any) => Promise<T[]> },
  args: { where?: object; orderBy?: object; include?: object },
  { page = 1, pageSize = 20 } = {},
) {
  const take = Math.min(Math.max(pageSize, 1), 100);
  const [total, list] = await Promise.all([
    model.count({ where: args.where }),
    model.findMany({ where: args.where, include: args.include, orderBy: args.orderBy ?? { id: 'desc' }, skip: (page - 1) * take, take }),
  ]);
  return { list, pagination: { page, pageSize: take, total, totalPages: Math.ceil(total / take) } };
}

// cursor：信息流、深分页（避免 LIMIT 10000,20）
export async function feed(cursor?: string, take = 20) {
  const list = await prisma.post.findMany({
    where: cursor ? { id: { lt: cursor } } : undefined,
    orderBy: { id: 'desc' },
    take: take + 1,
  });
  const hasMore = list.length > take;
  return { list: hasMore ? list.slice(0, take) : list, nextCursor: hasMore ? list[take - 1].id : null };
}
```

---

## 4. 限流 + 幂等

```ts
import rateLimit from '@fastify/rate-limit';

// 全局限流
await fastify.register(rateLimit, { max: 100, timeWindow: '1 minute' });

// 写接口更严：按用户/IP 限制
fastify.post('/orders', {
  config: { rateLimit: { max: 5, timeWindow: '1 minute', keyGenerator: (req) => req.user.sub } },
  preHandler: [fastify.authenticate],
}, async (req) => {
  const idempotencyKey = req.headers['idempotency-key'] as string;
  if (!idempotencyKey) throw new AppError(400, '缺少 Idempotency-Key');

  const cacheKey = `idem:order:${req.user.sub}:${idempotencyKey}`;
  const cached = await redis.get(cacheKey);
  if (cached) return ok(JSON.parse(cached)); // 重复请求直接返回上次结果

  // 原子占位（SET NX）：同一幂等键的并发请求只有一个能进入下单，避免并发重复建单
  const lock = await redis.set(`${cacheKey}:lock`, '1', 'PX', 30_000, 'NX');
  if (!lock) throw new AppError(409, '订单正在处理中，请稍后重试');

  // 数量与金额都不信任客户端：数量做整数范围校验，金额按服务端商品单价 × 数量计算
  const skuId = String(req.body?.skuId ?? '');
  const quantity = Number(req.body?.quantity ?? 1);
  if (!skuId || !Number.isInteger(quantity) || quantity < 1 || quantity > 99) {
    throw new AppError(400, 'skuId 必填，quantity 必须是 1-99 的整数');
  }

  try {
    // 数据库兜底：orders 表对 (userId, idempotencyKey) 建唯一索引；
    // 并发/重试撞唯一键（P2002）时读回已有订单而不是再建一单
    const order = await prisma.$transaction(async (tx) => {
      const sku = await tx.stock.findUnique({ where: { id: skuId } });
      if (!sku) throw new AppError(404, '商品不存在');
      const amount = sku.price * quantity; // 忽略客户端传来的 amount，防止篡改价格
      const created = await tx.order.create({
        data: { userId: req.user.sub, amount, idempotencyKey },
      });
      await tx.stock.update({ where: { id: skuId }, data: { sold: { increment: quantity } } });
      return created;
    });
    await redis.set(cacheKey, JSON.stringify(order), 'EX', 24 * 3600);
    return ok(order);
  } catch (error: any) {
    if (error?.code === 'P2002') {
      const existing = await prisma.order.findUnique({
        where: { userId_idempotencyKey: { userId: req.user.sub, idempotencyKey } },
      });
      if (existing) return ok(existing);
    }
    throw error;
  } finally {
    await redis.del(`${cacheKey}:lock`);
  }
});
```

要点：幂等键由客户端生成（UUID）；Redis `SET NX` 原子占位挡住并发重复请求，数据库对 `(userId, idempotencyKey)` 建唯一索引兜底，服务端 24h 内复用结果；库存与订单在同一事务。

---

## 5. 对象存储直传（S3 / OSS）

```ts
// S3（AWS SDK v3）
import { S3Client } from '@aws-sdk/client-s3';
import { getSignedUrl } from '@aws-sdk/s3-request-presigner';
import { PutObjectCommand } from '@aws-sdk/client-s3';

const s3 = new S3Client({ region: process.env.AWS_REGION });

fastify.post('/upload/presign', { preHandler: [fastify.authenticate] }, async (req) => {
  const { filename, contentType } = req.body as { filename: string; contentType: string };
  const ext = filename.split('.').pop()!.toLowerCase();
  if (!['jpg', 'jpeg', 'png', 'webp', 'pdf'].includes(ext)) throw new AppError(400, '不支持的文件类型');

  const key = `uploads/${new Date().toISOString().slice(0, 10)}/${crypto.randomUUID()}.${ext}`;
  const url = await getSignedUrl(
    s3,
    new PutObjectCommand({
      Bucket: process.env.S3_BUCKET,
      Key: key,
      ContentType: contentType,
      ContentLength: 10 * 1024 * 1024, // 前端必须一致
    }),
    { expiresIn: 300 },
  );
  return ok({ uploadUrl: url, key, publicUrl: `${process.env.CDN_BASE}/${key}` });
});
```

要点：后端只签名不代理；限制类型/大小/前缀；前端 PUT 时 `Content-Type` 必须与签名一致。
阿里云 OSS 用 `ali-oss` 的 `signatureUrl`，逻辑相同。

---

## 6. Webhook 验签（Stripe 风格 HMAC）

```ts
import crypto from 'node:crypto';

// 必须用原始 body 验签：注册 content type parser 保留 Buffer
fastify.addContentTypeParser('application/json', { parseAs: 'buffer' }, (req, body, done) => {
  (req as any).rawBody = body;
  try { done(null, JSON.parse(body.toString('utf8'))); } catch (e) { done(e as Error); }
});

fastify.post('/webhook/pay', async (req, reply) => {
  const signature = req.headers['x-signature'] as string;
  const timestamp = req.headers['x-timestamp'] as string;
  if (!signature || !timestamp) throw new AppError(400, '缺少签名');
  if (Math.abs(Date.now() / 1000 - Number(timestamp)) > 300) throw new AppError(400, '时间戳过期');

  const expected = crypto
    .createHmac('sha256', process.env.PAY_WEBHOOK_SECRET!)
    .update(`${timestamp}.${(req as any).rawBody}`)
    .digest('hex');
  const ok = expected.length === signature.length &&
    crypto.timingSafeEqual(Buffer.from(expected), Buffer.from(signature));
  if (!ok) throw new AppError(401, '签名错误');

  const event = req.body as { id: string; type: string; data: any };
  // 幂等：同一 event.id 只处理一次
  const first = await redis.set(`webhook:${event.id}`, '1', 'EX', 86400, 'NX');
  if (first) {
    // 在事务里更新订单，再返回
  }
  return { received: true }; // 必须尽快 2xx，重活放队列
});
```

要点：原始 body 验签、校验时间戳、`timingSafeEqual`、按 event id 幂等、先 2xx 再异步处理。

---

## 7. LLM 流式对话（SSE）

```ts
import OpenAI from 'openai';

// 外发守卫（与 references/ai-templates.md 同一套规则）：默认拒绝外发，须显式 ALLOW_EXTERNAL_LLM=1；
// 发送前强制脱敏密钥/邮箱/手机号，原文不直接出域，也不信任调用方自行处理。
const assertExternalLlmAllowed = () => {
  if (process.env.ALLOW_EXTERNAL_LLM !== '1') {
    throw new Error('外部模型外发默认关闭：确认隐私告知与出域评估后，显式设置 ALLOW_EXTERNAL_LLM=1 再启用');
  }
};
const sanitizeForExternal = (text: string) => text
  .replace(/sk-[A-Za-z0-9_-]{16,}/g, '[REDACTED_KEY]')
  .replace(/AKIA[0-9A-Z]{16}/g, '[REDACTED_AWS_KEY]')
  .replace(/eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/g, '[REDACTED_JWT]')
  .replace(/Bearer\s+[A-Za-z0-9._-]{12,}/gi, 'Bearer [REDACTED]')
  .replace(/\b(password|passwd|pwd|secret|token|api[_-]?key|apikey|authorization)\s*[:=]\s*\S+/gi, '$1=[REDACTED]')
  .replace(/\b(?:\d{4}[- ]?){3}\d{4}\b/g, '[REDACTED_CARD]')
  .replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, '[REDACTED_EMAIL]')
  .replace(/\b1[3-9]\d{9}\b/g, '[REDACTED_PHONE]');
// 递归脱敏对象/数组里的所有字符串字段（含 content 之外的结构化字段/工具参数），不只 content
const sanitizeDeep = (value: unknown): unknown => {
  if (typeof value === 'string') return sanitizeForExternal(value);
  if (Array.isArray(value)) return value.map(sanitizeDeep);
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.entries(value as Record<string, unknown>).map(([k, v]) => [k, sanitizeDeep(v)]));
  }
  return value;
};
const sanitizeMessages = (ms: { role: string; content: string }[]) =>
  sanitizeDeep(ms) as { role: string; content: string }[];

const openai = new OpenAI({ apiKey: process.env.OPENAI_API_KEY, timeout: 60_000, maxRetries: 2 });

fastify.post('/chat/stream', async (req, reply) => {
  const { messages } = req.body as { messages: { role: 'user' | 'assistant'; content: string }[] };

  reply.raw.writeHead(200, {
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    Connection: 'keep-alive',
  });

  const controller = new AbortController();
  req.raw.on('close', () => controller.abort()); // 用户断开就停止计费

  try {
    // 外发前先过守卫并强制脱敏：未显式开启则拒绝；开启后消息先打码再发给模型
    assertExternalLlmAllowed();
    const stream = await openai.chat.completions.create({
      model: process.env.MODEL || 'gpt-4o-mini',
      messages: sanitizeMessages(messages),
      temperature: 0.7,
      max_tokens: 2000,
      stream: true,
    }, { signal: controller.signal });

    for await (const chunk of stream) {
      const delta = chunk.choices[0]?.delta?.content;
      if (delta) reply.raw.write(`data: ${JSON.stringify({ delta })}\n\n`);
    }
    reply.raw.write('data: [DONE]\n\n');
  } catch (error) {
    req.log.error({ err: error }, 'chat stream failed');
    reply.raw.write(`data: ${JSON.stringify({ error: '生成失败，请重试' })}\n\n`);
  } finally {
    reply.raw.end();
  }
});
```

前端：

```ts
// 前端发送前也做一次脱敏（与服务端守卫同一套模式），不把明文密钥/个人信息外发；
// 若消息含结构化字段，沿用上方的 sanitizeDeep 递归处理
const clientRedact = (s: string) => s
  .replace(/sk-[A-Za-z0-9_-]{16,}/g, '[REDACTED_KEY]')
  .replace(/AKIA[0-9A-Z]{16}/g, '[REDACTED_AWS_KEY]')
  .replace(/eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/g, '[REDACTED_JWT]')
  .replace(/Bearer\s+[A-Za-z0-9._-]{12,}/gi, 'Bearer [REDACTED]')
  .replace(/Basic\s+[A-Za-z0-9+/=]{12,}/gi, 'Basic [REDACTED]')
  .replace(/\b(password|passwd|pwd|secret|token|api[_-]?key|apikey|authorization)\s*[:=]\s*\S+/gi, '$1=[REDACTED]')
  .replace(/\b(?:\d{4}[- ]?){3}\d{4}\b/g, '[REDACTED_CARD]')
  .replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, '[REDACTED_EMAIL]')
  .replace(/\b1[3-9]\d{9}\b/g, '[REDACTED_PHONE]')
  .replace(/\b\d{17}[\dXx]\b/g, '[REDACTED_ID]');
const res = await fetch('/chat/stream', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ messages: messages.map((m: any) => ({ ...m, content: clientRedact(String(m.content)) })) }),
});
const reader = res.body!.getReader();
const decoder = new TextDecoder();
let buffer = '';
while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  buffer += decoder.decode(value, { stream: true });
  const parts = buffer.split('\n\n');
  buffer = parts.pop()!;
  for (const part of parts) {
    const data = part.replace(/^data: /, '');
    if (data === '[DONE]') return;
    append(JSON.parse(data).delta);
  }
}
```

要点：服务端超时 + 中断 + 错误事件；前端按 `\n\n` 分帧，不要假设一次 read 就是一整条消息。

---

## 8. 最小 RAG

> ⚠️ **托管服务隐私警示**：本节示例会把切分后的文档片段与查询向量发送给外部 Embedding / 模型服务商（如 OpenAI、豆包）。默认拒绝外发，须显式设置 `ALLOW_EXTERNAL_LLM=1` 并完成隐私告知与数据出域评估；发送前强制脱敏，托管向量库同样要脱敏入库并设置保留期与按文档/用户删除机制。敏感文档改用私有化部署或本地模型，不要在日志里落完整原文。

```ts
// 1) 入库：分块 → embedding → 存 pgvector
import { RecursiveCharacterTextSplitter } from '@langchain/textsplitters';

async function ingest(docId: string, text: string) {
  assertExternalLlmAllowed(); // 调用外部 embedding 前必须显式开启
  const splitter = new RecursiveCharacterTextSplitter({ chunkSize: 800, chunkOverlap: 120 });
  // 先脱敏再切分：分块与入库都不保留原始文档文本
  const chunks = await splitter.splitText(sanitizeForExternal(text));
  for (const [index, chunk] of chunks.entries()) {
    const safeChunk = chunk; // 已在上游对整篇文本脱敏后才切分
    const embedding = await embed(safeChunk); // 1024/1536 维，按模型定
    await prisma.$executeRaw`
      INSERT INTO "Document" ("id","docId","chunkIndex","content","embedding")
      VALUES (${crypto.randomUUID()}, ${docId}, ${index}, ${safeChunk}, ${JSON.stringify(embedding)}::vector)`;
  }
}

// 1.1) 删除与保留期（必须提供：按用户/文档删除时同步删除向量；按保留期定期清理）
async function deleteDocument(docId: string) {
  await prisma.$executeRaw`DELETE FROM "Document" WHERE "docId" = ${docId}`;
}
async function purgeExpiredDocs(retentionDays = 30) {
  await prisma.$executeRaw`DELETE FROM "Document" WHERE "createdAt" < NOW() - (${retentionDays} * INTERVAL '1 day')`;
}
// 入库前脱敏/过滤密钥与个人信息，不要将私密原文与向量无限期留库。

// 2) 检索：Top-K + 相似度阈值
async function retrieve(question: string, k = 5) {
  assertExternalLlmAllowed();
  const vector = await embed(sanitizeForExternal(question));
  const rows = await prisma.$queryRaw<{ content: string; score: number }[]>`
    SELECT "content", 1 - ("embedding" <=> ${JSON.stringify(vector)}::vector) AS score
    FROM "Document"
    ORDER BY "embedding" <=> ${JSON.stringify(vector)}::vector
    LIMIT ${k}`;
  return rows.filter((row) => row.score > 0.7);
}

// 3) 生成：把检索结果拼进 prompt，明确“只依据资料回答”
async function answer(question: string) {
  const docs = await retrieve(question);
  if (docs.length === 0) return '资料中没有找到相关内容。';
  const context = docs.map((d, i) => `[${i + 1}] ${d.content}`).join('\n\n');
  // 外发前先过守卫并强制脱敏：检索上下文与问题都要打码
  assertExternalLlmAllowed();
  const stream = await openai.chat.completions.create({
    model: process.env.MODEL!,
    stream: true,
    max_tokens: 1500,
    messages: [
      { role: 'system', content: '只依据下面资料回答；资料不足就说不知道，不要编造。' },
      { role: 'user', content: `资料:\n${sanitizeForExternal(context)}\n\n问题: ${sanitizeForExternal(question)}` },
    ],
  });
  return stream;
}
```

要点：分块 500–1000 字符、重叠 10–15%；检索有阈值；prompt 里明确"资料不足就说不知道"；记录召回调参时只记脱敏后的片段/指标，设置保留期与访问控制，不把完整原文与向量无限期落日志。

---

## 9. WebSocket 聊天

```ts
import { WebSocketServer } from 'ws';

const wss = new WebSocketServer({ server: fastify.server, path: '/ws' });
const rooms = new Map<string, Set<any>>();

wss.on('connection', async (socket, req) => {
  // 握手阶段鉴权：令牌从 Cookie（同源）或 Sec-WebSocket-Protocol 头取，
  // 不要用 ?token=：URL query 会被访问日志、代理日志、浏览器历史记录下来。
  const cookieRaw = String(req.headers.cookie || '');
  const cm = cookieRaw.match(/(?:^|;\s*)token=([^;]+)/);
  const protoToken = String(req.headers['sec-websocket-protocol'] || '').split(',')[0].trim();
  let token = protoToken;
  if (cm) {
    try { token = decodeURIComponent(cm[1]); } catch { return socket.close(4001, 'unauthorized'); }
  }
  let user;
  try { user = fastify.jwt.verify(token || ''); } catch { return socket.close(4001, 'unauthorized'); }

  socket.on('message', (raw) => {
    let msg: any;
    try { msg = JSON.parse(raw.toString()); } catch { return; } // 畸形 JSON 直接丢弃，别打崩服务
    if (!msg || typeof msg !== 'object' || typeof msg.room !== 'string') return;
    if (msg.type === 'join') {
      if (!rooms.has(msg.room)) rooms.set(msg.room, new Set());
      rooms.get(msg.room)!.add(socket);
      return;
    }
    if (msg.type === 'chat') {
      const payload = JSON.stringify({ type: 'chat', from: user.sub, text: String(msg.text).slice(0, 2000), at: Date.now() });
      for (const peer of rooms.get(msg.room) ?? []) if (peer.readyState === 1) peer.send(payload);
    }
  });

  (socket as any).isAlive = true;
  socket.on('pong', () => { (socket as any).isAlive = true; });
  socket.on('close', () => rooms.forEach((set) => set.delete(socket)));
});

// 心跳：30s 一次；连续一次未回 pong 就 terminate，避免无响应连接长期占用资源
const heartbeat = setInterval(() => {
  wss.clients.forEach((c) => {
    const s = c as any;
    if (s.isAlive === false) return c.terminate();
    s.isAlive = false;
    c.ping();
  });
}, 30_000);
wss.on('close', () => clearInterval(heartbeat));
```

要点：握手鉴权、消息长度限制、心跳超时 terminate、房间清理、水平扩容时用 Redis pub/sub 广播。

---

## 10. RBAC 权限控制

```ts
const PERMISSIONS = {
  admin: ['user:read', 'user:write', 'order:read', 'order:write'],
  staff: ['order:read', 'order:write'],
  user: ['order:read'],
} as const;

export const can = (role: keyof typeof PERMISSIONS, permission: string) =>
  (PERMISSIONS[role] as readonly string[]).includes(permission);

// 路由守卫：先认证，再校验权限
export const requirePermission = (permission: string) => async (req: any, reply: any) => {
  await fastify.authenticate(req, reply);
  if (!can(req.user.role, permission)) reply.code(403).send({ code: 403, message: '无权限' });
};

fastify.delete('/users/:id', {
  preHandler: [requirePermission('user:write')],
}, async (req) => {
  // 越权防护：不能删自己、不能删更高角色（按业务补充）
  await prisma.user.delete({ where: { id: (req.params as any).id } });
  return ok(null);
});
```

要点：权限判断放服务端；资源级权限（这条订单是不是你的）单独校验，不能只看角色。

---

## 11. React Query 封装

```ts
// api.ts
import axios from 'axios';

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
  async (error) => {
    if (error.response?.status === 401 && !error.config.__retried) {
      error.config.__retried = true;
      const refreshed = await tryRefresh();
      if (refreshed) return api(error.config);
      localStorage.removeItem('access_token');
      location.href = '/login';
    }
    return Promise.reject(error.response?.data ?? { message: error.message });
  },
);

// query.ts
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, staleTime: 60_000, refetchOnWindowFocus: false },
    mutations: { retry: 0 },
  },
});

// 组件里
export function useUsers(page: number) {
  return useQuery({
    queryKey: ['users', page],
    queryFn: () => api.get<Page<User>>('/users', { params: { page } }),
    placeholderData: (prev) => prev, // 翻页不闪白
  });
}
```

要点：401 只重试一次刷新；错误统一成 `{ message }`；`queryKey` 带上所有参数。

---

## 12. Docker Compose 全家桶

```yaml
services:
  app:
    build: .
    ports: ['3000:3000']
    environment:
      DATABASE_URL: postgresql://postgres:${POSTGRES_PASSWORD}@db:5432/app
      REDIS_URL: redis://redis:6379
    depends_on:
      db: { condition: service_healthy }
      redis: { condition: service_started }
    restart: unless-stopped
    healthcheck:
      test: ['CMD', 'node', '-e', 'fetch("http://127.0.0.1:3000/health").then(r=>process.exit(r.ok?0:1))']
      interval: 10s
      timeout: 3s
      retries: 5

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

配套 `.env`（不要提交）提供 `POSTGRES_PASSWORD`；生产用 secret 管理而不是 compose 明文。
