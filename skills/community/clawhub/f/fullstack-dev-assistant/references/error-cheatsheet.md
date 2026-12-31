# 高频错误速查

先看错误文本第一段，再对照本表。命令按平台标注。

日志超过一屏时先跑 `node "$SKILL_DIR/scripts/error-triage.mjs" --log <日志文件>`：它把同类错误归并成一条，按规则表给出根因与修法，没收录的单独列出。本表用于人工核对与补充脚本没有覆盖的情况。

## Node.js

| 错误 | 原因 | 解决 |
|---|---|---|
| `EACCES: permission denied` | 文件/端口权限不足 | 不要用 sudo 跑 npm；1024 以下端口用 Nginx 反代 |
| `EADDRINUSE :::3000` | 端口被占用 | 先 `node scripts/port-check.mjs 3000` 核对占用进程，确认是自己的开发服务再加 `--kill`（或换端口） |
| `MODULE_NOT_FOUND` | 依赖没装 / 路径大小写错 | `npm ci`（按 lockfile 安装）；Linux 区分大小写，检查 import 路径 |
| `Cannot use import statement outside a module` | CJS 项目里用了 ESM | package.json 加 `"type": "module"`，或改用 `require` |
| `JavaScript heap out of memory` | 内存不足（大项目构建） | `NODE_OPTIONS=--max-old-space-size=4096 npm run build` |
| `ECONNREFUSED 127.0.0.1:5432` | 数据库/Redis 没启动 | 检查服务是否运行、地址端口、容器内用服务名 |
| `413 Payload Too Large` | 请求体超限 | Fastify `bodyLimit` / Express `express.json({ limit })` / Nginx `client_max_body_size` |
| `429 Too Many Requests` | 触发限流 | 检查限流配置与是否有循环请求 |
| `JWT expired` / `invalid signature` | token 过期 / 密钥不一致 | 刷新 token；确认各环境 `JWT_SECRET` 一致 |
| Prisma `P1001` | 连不上数据库 | 检查 `DATABASE_URL`、网络、防火墙、密码 |
| Prisma `P2002` | 唯一约束冲突 | 先查再插，或用 `upsert` |
| `Cannot find module '@prisma/client'` | 客户端没生成 | `npx prisma@6.1.0 generate`（Docker 里在 builder 阶段做） |

## React / 前端

| 错误 | 原因 | 解决 |
|---|---|---|
| `Too many re-renders` | 渲染中直接 setState | 移到事件处理或 `useEffect` |
| `Cannot read properties of null (reading 'map')` | 数据未加载就渲染 | 默认值 `data ?? []` + loading 分支 |
| `Hydration mismatch` | SSR 与客户端内容不一致 | 浏览器 API 放 `useEffect`；时间/随机数避免在渲染期生成 |
| `useEffect has a missing dependency` | 依赖数组漏变量 | 补依赖，或把变量移进 effect / 用 ref |
| `Maximum update depth exceeded` | effect 里改依赖自身 | 检查依赖与 setState 位置 |
| `Failed to fetch dynamically imported module` | 发布后旧 chunk 失效 | 加加载失败重试或提示刷新 |
| `ResizeObserver loop limit exceeded` | 观察回调里改尺寸 | 可忽略；或防抖后改 |
| `Network Error`（浏览器） | CORS / 服务未启动 / 混合内容 | 看 Network 面板；HTTPS 页面不能请求 HTTP |

## CSS

| 现象 | 解决 |
|---|---|
| iOS 底部被工具栏挡住 | 用 `100dvh`，不要只写 `100vh` |
| iOS 输入框聚焦放大页面 | input `font-size >= 16px` |
| z-index 不生效 | 父元素有 `transform/opacity/filter` 会新建层叠上下文 |
| flex 子项被挤爆 | 加 `min-width: 0` 或 `overflow: hidden` |
| 图片下方空白 | `display: block` 或 `vertical-align: middle` |
| 弹窗打开背景还能滚 | body `overflow: hidden`（iOS 需 `position: fixed; width: 100%`） |
| sticky 不生效 | 父级不能有 `overflow: hidden/auto`，且要写 `top` |

## 数据库

| 错误 | 原因 | 解决 |
|---|---|---|
| `unique constraint violation` | 重复插入 | 先查再插 / `upsert` / 捕获 P2002 |
| `foreign key constraint violation` | 关联数据不存在 | 检查外键、删除顺序 |
| `deadlock detected` | 事务互相等待 | 事务缩短、固定访问顺序、失败重试 |
| `too many connections` | 连接池满 / 泄漏 | 缩小池、检查是否用完释放、加连接上限 |
| `relation "xxx" does not exist` | 迁移没跑 / 表名大小写 | 执行迁移；Postgres 未加引号的标识符会转小写 |
| 查询慢 | 缺索引 / N+1 / 深分页 | `EXPLAIN ANALYZE`，补索引，改游标分页 |

## 微信小程序

| 错误 | 解决 |
|---|---|
| `request:fail url not in domain list` | 开发工具勾"不校验合法域名"；上线前在后台配置域名 |
| `navigateTo:fail page limit exceeded` | 页面栈最多 10 层，用 `redirectTo` / `reLaunch` |
| `setData data size exceed` | 单次数据别超过约 1MB，分批更新 |
| 订阅消息没弹窗 | 一次点击只能弹一次，拒绝后只能引导去设置页 |
| 支付失败 | 检查商户号、支付目录、签名、时间戳（5 分钟内） |

## Docker

| 现象 | 解决 |
|---|---|
| 容器内访问其他服务 `connection refused` | 用 compose 服务名，不要 `127.0.0.1` |
| 容器启动即退出 | 前台运行（不要 `nohup`/`&`），看 `docker logs` |
| 文件权限错误 | 镜像里 `chown`，或 `COPY --chown` |
| 镜像过大 | 多阶段构建 + `--omit=dev` + alpine/slim 基础镜像 |
| 改了代码不生效 | 生产是 `COPY` 进镜像，要重新 build；开发用 volume |
| 时区不对 | 设 `TZ=Asia/Shanghai` 或统一 UTC |

## Git

| 错误 | 解决 |
|---|---|
| `Permission denied (publickey)` | 配置 SSH key 并加到平台：`ssh -T git@github.com` |
| `failed to push some refs` | 远程有新提交：`git pull --rebase` 后再推 |
| `merge conflict` | 手动解决后 `git add` + `git rebase --continue`（或 `git commit`） |
| `detached HEAD` | `git switch -c <new-branch>` 保存当前提交 |
| 提交到错的分支 | `git stash` → 切分支 → `git stash pop` |
| 误提交 `.env` | `git rm --cached .env` + 加 `.gitignore` + **轮换密钥** |

## 网络 / 部署

| 现象 | 解决 |
|---|---|
| CORS 报错 | 后端允许具体 Origin；预检 `OPTIONS` 返回 200；带凭证不能用 `*` |
| 502 Bad Gateway | 后端没起 / 端口不对 / Nginx `proxy_pass` 地址错 |
| 504 Gateway Timeout | 后端超时，调 `proxy_read_timeout` 并优化慢接口 |
| HTTPS 混合内容被拦 | 所有资源与接口走 HTTPS |
| SSE 不实时 | Nginx `proxy_buffering off`，响应头 `X-Accel-Buffering: no` |
