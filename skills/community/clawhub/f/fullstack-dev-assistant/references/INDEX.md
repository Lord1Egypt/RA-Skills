# 参考手册索引

> 遇到对应领域**先读手册再动手**，不要凭印象写 API。
> SKILL.md 讲决策路径，手册清单与技术栈速查在这里。

## 手册（按需只读你需要的那个）

| 场景 | 文件 | 内容 |
|---|---|---|
| 搭新项目骨架 | `tech-stack-playbook.md` | 各栈初始化命令与真实坑点 |
| 写接口 / 页面 / 中间件 | `common-templates.md` | 12 个高频业务最小实现 |
| 上生产的完整配置 | `production-templates.md` | Fastify / React / Docker / Nginx / CI |
| 接 LLM / RAG / 流式 | `ai-templates.md`<br>`ai-fullstack-playbook.md` | 流式对话、RAG、Function Calling 实现；AI 全栈难点、上下文与沟通规范 |
| 排查报错 | `debug-playbook.md`<br>`error-cheatsheet.md` | 系统化调试流程（判据→命令→根因→下一步）；高频错误对症表。日志较长时先跑 `error-triage.mjs` 归并定位，再查表 |
| 安全加固 | `security-playbook.md` | OWASP 防护、鉴权、上传、密钥管理 |
| 性能优化 | `performance-playbook.md` | 前后端清单与量化目标 |
| 写测试 | `testing-guide.md` | 单测 / 集成 / E2E 模板与反模式 |
| 加日志 / 监控 | `observability.md` | 结构化日志、Sentry、健康检查、指标 |
| 管分支与提交 | `git-workflow.md` | Conventional Commits、分支策略、Husky |
| 上线部署 | `deployment-playbook.md`<br>`delivery-checklist.md` | Vercel / Docker / Nginx / 上线检查；分阶段验收与门禁 |
| 交付闭环 / `--json` 约定 | `delivery-loop.md` | 终止状态、机器可读契约 |
| 代码评审 | `code-review-checklist.md` | 40 项评审清单 |
| 小程序 / 公众号 / 支付 | `wechat-ecosystem.md` | 原生与 Taro / uni-app、网页授权、微信支付 |
| 避坑 | `pitfalls.md` | 44 条实战踩坑 |
| 做决策 / 写 ADR | `decision-playbook.md` | 先评估后推荐、基线优先、何时必须暂停 |
| 写详细设计 | `detailed-design.md` | 模块/状态/接口/错误码/幂等/测试矩阵 |
| 写设计说明 | `design-brief.md` | 目标/非目标/流程/数据/API/权限/边界/验收 |
| 查脚本参数 | `scripts-index.md` | 全部脚本参数表、退出码契约、性能基线 |

## 技术栈速查

| 分类 | 选型 |
|---|---|
| 前端 | React 19 / Vue 3.5 / Next.js 15+ / Nuxt 3 / SvelteKit / Astro / Remix |
| 构建 | Vite 6 / Webpack 5 / Rspack / Turbopack / esbuild / Rollup |
| 语言 | TypeScript 5.x / JavaScript / Python 3.11+ / Go 1.22+ |
| UI | Tailwind CSS 4 / shadcn/ui / Ant Design 5 / Element Plus / Naive UI / MUI |
| 表单/请求 | React Hook Form + Zod / VeeValidate；TanStack Query / SWR / Axios / tRPC |
| 状态 | Zustand / Pinia / Redux Toolkit / Jotai |
| 后端 | NestJS / Fastify / Express / Hono；FastAPI / Django / Flask；Gin / Echo / Fiber |
| 数据 | PostgreSQL / MySQL / SQLite / MongoDB / Redis；pgvector / Pinecone / Qdrant；Meilisearch |
| ORM | Prisma / Drizzle / TypeORM；SQLAlchemy；GORM |
| AI | OpenAI / Anthropic / 豆包（Ark）/ 通义 SDK、LangChain、RAG、Function Calling |
| 微信 | 原生小程序 / Taro / uni-app、公众号 H5、微信支付、网页授权 |
| 实时 | WebSocket / Socket.io / SSE |
| 认证 | JWT + Refresh Token / Auth.js / OAuth2 / Session |
| 队列/部署 | BullMQ / Celery；Docker / Compose / Nginx / Caddy / PM2；Vercel / Railway / 阿里云 / 腾讯云 |
| 测试 | Vitest / Jest / pytest / Playwright / Cypress |
