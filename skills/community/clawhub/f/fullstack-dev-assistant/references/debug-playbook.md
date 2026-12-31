# 系统化调试手册

目标：**用最短路径从「坏了」走到「知道为什么坏了」，并且把结论变成可复核的证据。**

三条原则先立住：

1. **先分清是「环境问题」还是「代码问题」**。同一个报错在 CI 上出、本地不出，九成是环境差异，别急着改代码。
2. **一次只改一个变量**。同时改五处「试试看」，好了也不知道为什么好，坏了也不知道哪一步坏。
3. **没有证据就不下结论**。说「可能是缓存」之前，先拿到那条日志、那个快照、那次计时。

---

## 一、五步法

| 步 | 动作 | 产出 |
|---|---|---|
| 1 复现 | 记下触发条件、环境、输入、频率（必现/偶发） | 一条可重复的命令或操作序列 |
| 2 读错误 | 读**错误栈第一段**（最靠近业务代码的帧），不是最后一行 | 文件名 + 行号 |
| 3 缩小 | 二分：先用 `git stash push -u`（含未跟踪文件）或复制工作区到临时目录备份，再只保留一半改动复现；**禁止**用 `git clean -fd` / `git checkout .` 丢弃未跟踪或未提交改动 | 范围从「整个系统」缩到「一个函数」，且工作区改动不丢 |
| 4 验证 | 一次只改一个变量，改完立刻验证 | 一条能证明「改了就好」的对照 |
| 5 记录 | 写「现象 → 根因 → 修法 → 怎么防回归」 | 进 `pitfalls.md` 或项目文档 |

第 1 步的「频率」决定后面走哪条路：**必现**走确定性排查，**偶发**直接跳第九节（竞态）。

---

## 二、按症状分诊

先看症状落在哪一行，直接跳到对应节，别从头读。

| 症状 | 先查这里 | 最常见的根因 |
|---|---|---|
| 页面全白 / 一片报错 | §3.1 | 首个 JS 错误、chunk 404、环境变量缺失 |
| 接口 5xx | §3.2 | 未捕获异常、空值、下游超时 |
| 接口 401/403 | §3.3 | token 未带/过期、CORS 凭证、角色判断 |
| 浏览器报 CORS | §3.4 | 预检未放行、`*` 与凭证冲突 |
| 起不来 / 端口占用 | §3.5 | 旧进程未退、端口被别的东西占了 |
| 装依赖失败 | §3.6 | 版本冲突、镜像、Node 版本 |
| 连不上数据库 | §3.7 | 服务未起、容器内用 `127.0.0.1`、密码/防火墙 |
| 内存持续上涨、被 OOM Kill | §3.8 | 缓存无上限、监听器/定时器未清 |
| CPU 打满、响应变慢 | §3.9 | 死循环、正则回溯、同步大计算、GC 压力 |
| 偶发错乱、数据串了、重复提交 | §3.10 | 竞态、无幂等、顺序假设 |
| 单个接口慢，整体正常 | §3.11 | N+1 查询、缺索引、外部调用串行 |
| 跨服务超时、重试风暴 | §3.12 | 超时没传递、重试无退避、无幂等 |
| 构建失败但 dev 正常 | §3.13 | 类型检查、大小写、dev-only 变量 |
| 小程序真机与工具不一致 | §3.14 | 基础库版本、域名白名单、页面栈 |

---

## 三、分场景决策树

每节格式统一：**判据 → 命令 → 根因 → 下一步**。判据拿不到就不要往下走。

### 3.1 页面白屏 / 报错

**判据**

| 观察 | 指向 |
|---|---|
| 控制台有红错，且是 `Cannot read` / `undefined` | 数据未就绪就渲染 → 加默认值 + loading 分支 |
| 控制台有 `ChunkLoadError` / `Loading chunk N failed` | 发布后旧 hash 的 chunk 404 → 加错误边界 + 版本检测刷新 |
| Network 里 JS/CSS 404 | 构建产物路径错 / 部署目录不对 |
| Network 里接口 500 或 CORS 报错 | 转 §3.2 / §3.4 |
| 控制台全干净，但页面空 | 根节点挂载失败、路由未匹配、CSS 把内容藏了 |

**命令**

```bash
node "$SKILL_DIR/scripts/doctor.mjs" --with-server --port 3000   # 冒烟 + SEO + a11y 一把过
curl -sI "$PUBLIC_ORIGIN/assets/index-<hash>.js"               # 确认 chunk 是否真 404（PUBLIC_ORIGIN 换成你的站点源）
```

**下一步**：本地能跑、线上白屏 → 比 `NODE_ENV`、构建命令、Node 版本、`.env` 三件套。

### 3.2 接口 5xx

**判据**：先看 500 还是 502/504。

- **500**：应用自己抛的，看服务端 stack 第一段 → 定位到文件行。
- **502/504**：网关拿不到上游响应 → 查上游是否在、是否超时、是否启动中就接流量。

**命令**

```bash
curl -i -X POST http://localhost:3000/api/x -H 'Content-Type: application/json' -d '{"a":1}'
# 绕开前端，单独复现；能复现说明问题在后端
```

> 注意：POST 复现会真实写数据，只在本地/测试环境用测试数据；不要对生产接口发写请求。

**根因排序**：未捕获的 async 异常（`await` 没包 try）> 空值/类型 > 数据库约束冲突 > 下游超时未处理。

**只在特定参数下 500**：把参数逐项置空试，边界值（0、负数、超长、emoji、超长 ID）单独跑一遍。

### 3.3 接口 401/403

| 码 | 含义 | 排查顺序 |
|---|---|---|
| 401 | 没认证上 | 1. 请求头有没有 `Authorization` 2. token 是否过期 3. 签名/密钥各环境是否一致 4. header 名大小写 |
| 403 | 认证过了但没权限 | 1. 资源归属判断 2. 角色/租户隔离字段 3. 中间件顺序（鉴权是否在业务前） |

**浏览器特有的坑**：跨域带 cookie 必须 `credentials: 'include'`，且后端 `Access-Control-Allow-Origin` **不能是 `*`**，必须是具体域名 + `Access-Control-Allow-Credentials: true`。

### 3.4 CORS

**判据**：控制台报错文本决定分支。

- `No 'Access-Control-Allow-Origin' header` → 响应没带，或预检没放行。
- `The value of the 'Access-Control-Allow-Origin' header must not be '*' when credentials mode is 'include'` → 凭证与通配冲突。

**检查顺序**

1. 预检 `OPTIONS` 是否返回 2xx（很多网关只放行 GET/POST，把 OPTIONS 拦了）。
2. 预检响应是否带 `Access-Control-Allow-Methods` / `-Headers`。
3. 是否漏了自定义头（如 `X-Request-Id`）导致预检失败。

**更干净的做法**：开发期用 Vite `server.proxy` 或 Next `rewrites` 代理，前后端同源，不碰 CORS。

### 3.5 起不来 / 端口占用

```bash
node "$SKILL_DIR/scripts/port-check.mjs" 3000           # 先只报告：看端口占用者 PID/进程名/命令行
node "$SKILL_DIR/scripts/port-check.mjs" 3000 --kill    # 确认是自己的开发服务器后，再跨平台释放（只结束白名单运行时）
```

手工版：

```bash
# Windows（先温和结束；/F 会强制终止，可能丢掉未保存的数据，确认无误后再加 /F）
netstat -ano | findstr :3000 && taskkill /PID <PID> /T
# macOS / Linux（先 SIGTERM 让进程优雅退出；仍不退出再 kill -9）
lsof -i :3000 && kill <PID>
```

**注意**：`EADDRINUSE` 有时不是端口被占，而是上一次进程没退干净（`nodemon` 子进程、Docker 端口映射残留）。杀之前先核对 PID 对应的命令行确实是你自己的开发服务（`tasklist /FI "PID eq <PID>"` 或 `ps -p <PID> -o pid,comm,args`），不要凭端口号直接强杀——同一端口可能是别的服务或数据库。优先用上面的 `port-check.mjs 3000 --kill`（它只允许结束白名单内的开发服务器运行时）。

### 3.6 依赖安装失败

**判据**：读报错第一段。

| 报错关键词 | 根因 | 处置 |
|---|---|---|
| `ERESOLVE` / `peer dep` | 版本冲突 | 先看是谁要求了不兼容版本，升级那个包，别急着 `--force` |
| `ETIMEDOUT` / `ECONNRESET` | 网络 | 换镜像源重试 |
| `EBADENGINE` | Node 版本不满足 `engines` | 换 Node 版本，别改 `engines` 骗过去 |
| `EACCES` | 权限 | 不要用 `sudo npm`，修目录权限或换 `nvm` 装 |
| `EINTEGRITY` / 校验和不匹配 | 缓存损坏 | `npm cache verify`，再清对应包 |

**最后手段才是**删 `node_modules` + 锁文件重装——它掩盖了真实原因。

### 3.7 连不上数据库

| 报错 | 根因 | 处置 |
|---|---|---|
| `ECONNREFUSED` | 服务没起 / 端口错 / 容器网络 | 容器内用**服务名**（`db:5432`），不是 `127.0.0.1` |
| `P1001`（Prisma） | 网络 / 防火墙 / 密码 / URL 格式 | 先 `psql "$DATABASE_URL"` 直连验证 |
| `too many connections` | 连接泄漏或池过大 | 查是否 `finally` 里没释放；池上限按 DB `max_connections` 反推 |
| `password authentication failed` | 密码或 `pg_hba.conf` | 确认连的是目标库，不是本地同名库 |
| 时区/编码乱码 | 连接参数 | 显式 `?charset=utf8mb4` / `timezone=UTC` |

### 3.8 内存泄漏（持续上涨 / 被 OOM Kill）

**第一步先确认是不是真泄漏**：不是「用得多」，是「用得越来越多且不回落」。

| 观察 | 结论 |
|---|---|
| 峰值高但 GC 后回落 | 正常，是负载特征 |
| 每次 GC 后基线抬高 | 泄漏 |
| 线性增长、与请求量成正比 | 每次请求泄漏一点（最常见） |
| 阶跃式上涨 | 某个批量操作/大对象一次性留存 |

**Node 抓取法（三快照对比）**

```bash
node --inspect=9229 app.js
# Chrome 打开 chrome://inspect → Memory → Heap snapshot
# 快照1 → 跑 100 次可疑请求 → 快照2 → 再跑 100 次 → 快照3
# 用 Comparison 看「快照3 - 快照2」里持续增长且未释放的构造器
```

`--max-old-space-size=4096` 只是把爆炸时间推后，不是修复。

**常见根因**

- `Map` / `Set` / 数组当缓存用，没有上限和淘汰（LRU 或 TTL）
- `setInterval` / `eventEmitter.on` / `addEventListener` 注册后没 `clear` / `off`
- 闭包持有大对象（请求上下文被异步回调长期引用）
- `Buffer` / `Stream` 未 `destroy`
- 全局变量累积日志、错误列表

**Python**：`tracemalloc` 取两次快照比对；`objgraph.show_most_common_types()` 看谁在涨。
**Go**：`import _ "net/http/pprof"` → `go tool pprof http://localhost:6060/debug/pprof/heap`。
**Java**：`jcmd <pid> GC.heap_info` 看老年代；`jmap -histo:live <pid>` 看对象计数；必要时 `-XX:+HeapDumpOnOutOfMemoryError`。

> 注意：堆快照/内存转储可能含密钥、Token、用户数据，只在本地保存并限制访问，用完删除，不要上传到公共位置；抓取本身也会暂停服务（Stop-the-world），避免在生产高峰执行。

### 3.9 CPU 飙高 / 响应变慢

**先分清是「CPU 型」还是「等待型」**：`top` 里 CPU 高 → CPU 型；CPU 不高但慢 → 等待型（IO/锁/下游），转 §3.11。

**Node**

```bash
node --cpu-prof app.js           # 产出 .cpuprofile，Chrome DevTools Performance 加载
clinic flame -- node app.js      # 火焰图，看最宽的那条
```

**Python**：`py-spy top --pid <pid>`（不改代码、不停服务）；`py-spy dump --pid <pid>` 抓当前栈。
**Go**：`go tool pprof http://localhost:6060/debug/pprof/profile?seconds=30`。
**Rust**：`cargo flamegraph`；`perf top -p <pid>`。
**Java**：`jstack` 连打 5 次看哪些线程栈重复；Async Profiler 出火焰图。

**高频根因**

| 现象 | 根因 |
|---|---|
| 某个正则耗时暴涨 | 灾难性回溯（嵌套量词 + 长输入），换非回溯写法或限制长度 |
| 同步大计算阻塞事件循环 | 移到 worker / 子进程 |
| GC 频繁 | 短生命周期大对象太多，复用 buffer |
| 死循环 | 循环条件里用了浮点比较 / 异步标志位 |
| 锁竞争 | 临界区太大，缩小到必要范围 |

### 3.10 偶发错乱 / 数据串了 / 重复提交（竞态）

**判据：先建立可复现性**。不可复现的 bug 不是不能修，是要先把它变成可复现。

| 手段 | 做法 |
|---|---|
| 加并发 | 只在本地/测试环境、面向测试数据做：`k6 run` 或 `ab -n 100 -c 10` 打**测试环境**接口；不要在线上/生产压测，也不要用真实用户账号或写接口 |
| 加延迟 | 在可疑的 IO 前后人为 `sleep(50ms)`，放大时序窗口 |
| 降并发 | 单线程/单请求跑，若问题消失 → 确认是并发问题 |
| 加日志 | 每步打 `traceId + 时间戳(ms) + 线程/请求ID`，按 traceId 排序看交错顺序 |
| 重复执行 | 同一请求连发两次，看是否产生两条记录（幂等性） |

**高频根因**

- 检查再写入（check-then-act）没有原子性 → 加唯一索引 + `upsert`，或行锁
- 缓存击穿：缓存失效瞬间大量请求打到 DB → 单飞（singleflight）/ 互斥锁
- 前端连点两次提交 → 按钮 disable + 服务端幂等键
- 异步顺序假设：`await a(); b();` 写成 `a(); b();`
- 连接池耗尽导致排队超时，表现为「偶发慢」

**不要**用 `setTimeout` 掩盖时序问题——那只是把窗口挪了个位置。

### 3.11 单个接口慢（整体正常）

**第一步分段计时**，把总耗时切成四段：网络 / 框架 / 业务 / 下游（DB、Redis、外部 API）。

```js
const t0 = performance.now();
const rows = await db.query(sql);
const t1 = performance.now();
console.log({ db: t1 - t0, total: performance.now() - t0 });
```

**判断**

| 分段结果 | 结论 |
|---|---|
| DB 占大头 | 查 SQL：`EXPLAIN ANALYZE`，看是否全表扫、索引未命中、估算行数与实际差一个量级 |
| 下游调用串行且各 100ms+ | 能并行的改 `Promise.all` |
| 一次请求发 N 条相似 SQL | N+1，改批量查询 / `include` / `join` |
| 框架层就慢 | 中间件过多、序列化大对象、同步日志 |

**索引三问**：查询条件有没有索引？复合索引的**最左前缀**用上了吗？函数包裹字段（`WHERE date(created_at) = ...`）导致索引失效了吗？

### 3.12 跨服务超时 / 重试风暴

| 检查 | 正确做法 |
|---|---|
| 超时是否逐层传递 | 下游超时 < 上游超时（如 下游 800ms / 上游 1s），否则上游先放弃、下游白干 |
| 重试是否有退避 | 指数退避 + jitter；无退避的重试会在故障时放大 3-5 倍流量 |
| 重试是否幂等 | 非幂等接口（创建订单）必须带幂等键，否则重试产生重复数据 |
| 是否有请求 ID | 入口生成 `x-request-id`，逐层透传，日志按它串起来 |
| 熔断 | 下游连续失败要快速失败（熔断），不要每个请求都等满超时 |

**排查顺序**：拿 traceId → 看是哪一跳变慢 → 是目标服务慢，还是网络/连接池 → 目标服务是 CPU 型还是等待型（回 §3.9 / §3.11）。

### 3.13 构建失败但本地 dev 正常

**判据**：dev 用 esbuild/vite 的宽松转译，build 走完整类型检查 + 生产优化，两者严格程度不同。

| 报错类型 | 根因 |
|---|---|
| 类型错误 | dev 不检查类型（Vite 默认 transpile-only），CI/build 才跑 `tsc` |
| 模块找不到，但本地能看到文件 | 大小写：Windows/macOS 不敏感，Linux 敏感 |
| `process.env.X is undefined` | 生产构建只注入白名单变量（Vite 只暴露 `VITE_` 前缀） |
| 循环依赖导致的 `undefined` | tree-shaking 后顺序变了 |
| 内存溢出 | 构建产物大，`NODE_OPTIONS=--max-old-space-size=4096` |

**验证方式**：本地跑一次和生产完全一致的命令（`npm run build && npm start`），不要只跑 `dev`。

### 3.14 小程序

| 现象 | 判据 | 处置 |
|---|---|---|
| 请求失败，工具里正常 | 域名未配 / 未备案 | 开发期勾「不校验合法域名」，上线前必须配 |
| 页面跳不动 | 页面栈超 10 层 | `redirectTo` / `reLaunch` 替代 `navigateTo` |
| 卡顿、白屏 | `setData` 数据过大 / 频繁 | 分页、只更新变化字段、避免整对象回传 |
| 真机与工具不一致 | 基础库版本差异 | 打印 `wx.getSystemInfoSync()` 对齐版本 |
| 分包加载失败 | 单包超 2MB / 总包超 20MB | 拆分包、图片走 CDN |

可直接跑：

```bash
node "$SKILL_DIR/scripts/wechat-miniapp-doctor.mjs"
```

---

## 四、不要做的事

- 不要同时改五处「试试看」——好了不知道为什么好，坏了不知道哪步坏
- 不要用 `try {} catch {}` 吞掉错误来「修复」
- 不要靠加 `setTimeout` 掩盖竞态
- 不要在没有日志的情况下猜线上问题
- 不要把「重启后好了」当成修好了（那是把证据重启掉了）
- 不要用 `--force` / `--legacy-peer-deps` 掩盖依赖冲突
- 不要在生产环境直接改代码验证——用同一镜像在本地或预发复现

---

## 五、把结论交给体检脚本

定位完成后，用脚本把「已经确认的问题」固化成可复核的检查，避免下次重犯：

```bash
node "$SKILL_DIR/scripts/doctor.mjs"                     # 常规体检，看还有没有同类问题
node "$SKILL_DIR/scripts/doctor.mjs" --full              # 加构建 + 测试（会执行项目脚本，仅可信项目）
node "$SKILL_DIR/scripts/doctor.mjs" --with-server --port 3000   # 加冒烟/性能/SEO/a11y
```

修复后必须做一次**红绿验证**：先在修复前的代码上跑，确认检查项报红；再在修复后跑，确认转绿。只在修复后跑一次绿，说明不了检查真的覆盖了这个问题——检查器自己骗自己是常见事故。

结论记录到两处：

- 项目内：`pitfalls.md` 追加「现象 → 根因 → 修法 → 怎么防」
- 团队内：提交信息写清根因，不只写「fix bug」
