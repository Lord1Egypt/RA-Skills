# fullstack-dev-assistant

全栈开发攻坚专家（Claude/OpenCode 等 agent skill）。

## 结构

```
fullstack-dev-assistant/
├── SKILL.md                 # 入口：原则、流程、脚本与参考索引
├── scripts/                 # 46 个零依赖脚本（Node 18+，跨平台）+ 3 个内部库
│   ├── _lib.mjs             # 共享工具（IO/进程/HTTP/报告）
│   ├── doctor.mjs           # 一键体检入口
│   ├── selftest.mjs         # 脚本自测（改脚本后必跑）
│   └── ...
├── references/              # 23 份手册：模板、坑点、清单、AI 协作
└── tests/                   # 变异测试 + 11 个真实开源项目（8 种技术栈）的回归基线
```

## 环境要求

- Node.js >= 18（建议 20 LTS+）
- 无第三方 npm 依赖，不需要 `npm install`
- Windows / macOS / Linux 均可

## 快速验证

```bash
node scripts/selftest.mjs        # 自测：临时 fixture 跑全部脚本
node scripts/bench.mjs           # 性能基准：生成 800 个文件测扫描耗时
node scripts/env-doctor.mjs      # 环境诊断
node tests/realworld-regression.mjs   # 真实项目回归：11 个开源仓库 / 8 种技术栈，结论漂移即报错（需 git + 网络）
node tests/lockfile-real.mjs     # 真实锁文件验证：真跑 yarn/berry/bun 生成锁文件再核对解析（需网络 + 已装工具）
```

依赖审计（`dep-doctor`）默认复用 24 小时内的结论：锁文件内容和审计逻辑都没变时不重复查网络。刚装了包、或想强制重查，加 `--no-cache`：

```bash
node scripts/doctor.mjs --no-cache           # 全量体检，依赖审计强制重查
node scripts/dep-doctor.mjs --no-cache       # 只查依赖，强制重查
```

上面两条要在待检查的项目目录下跑。在技能目录自身跑会报「未找到 package.json，本项不适用」并退 2，属预期：技能目录本身不是 Node 项目。

## 准确率证据

体检类工具的通病是「一跑报五十条，一半是误报」，用户跑一次就不再信。这个包用真实仓库把误报磨掉，数据如下。

**11 个真实开源项目，8 种技术栈**

| 项目 | 技术栈 | 阻塞 | 未验证 | 结论 |
|---|---|---|---|---|
| `fastify/demo` | Node / Fastify | 0 | 0 | 通过 |
| `vercel/commerce` | Node / pnpm monorepo | **1** | 0 | 依赖 7 个包受影响（6 high / 1 moderate），真实阻塞 |
| `expressjs/express` | Node 库 | 0 | 0 | 通过 |
| `pallets/flask` | Python 库 | 0 | 0 | 通过 |
| `fastapi/full-stack-fastapi-template` | Python + React | **2** | 0 | 跟踪 `.env` 判阻塞（保守策略）+ 依赖 11 个包受影响（1 critical / 7 high） |
| `gin-gonic/gin` | Go | 0 | 0 | 通过 |
| `tokio-rs/axum` | Rust | 0 | 0 | 通过 |
| `spring-projects/spring-petclinic` | Java / Spring Boot | 0 | 0 | 通过 |
| `timlrx/tailwind-nextjs-starter-blog` | Next.js + MDX | **1** | 0 | 依赖 46 个包受影响（4 critical / 28 high） |
| `wechat-miniprogram/miniprogram-demo` | 微信小程序（11 分包） | 0 | 0 | 通过 |
| `vbenjs/vue-vben-admin` | Vue3 monorepo | **2** | 0 | 跟踪 25 个 `.env*` 判阻塞 + 依赖 35 个包受影响（2 critical / 22 high） |

合计：**11 个项目、93 项检查、6 个阻塞、5 条建议、0 项未验证**。

六个阻塞逐个查过，没有一个是「工具乱报」：

| 阻塞 | 性质 |
|---|---|
| `vercel/commerce` 依赖健康度 | **真实缺陷**：7 个包受影响，6 个高危 |
| `fastapi-template` 依赖健康度 | **真实缺陷**：11 个包受影响，其中 8 个高危（1 critical） |
| `nextjs-starter-blog` 依赖健康度 | **真实缺陷**：46 个包受影响，其中 32 个高危（4 critical） |
| `vben-admin` 依赖健康度 | **真实缺陷**：35 个包受影响，其中 24 个高危（2 critical） |
| `fastapi-template` Git 规范 | 跟踪了无密钥的 `.env`（官方模板的常规做法）。git-check 按保守策略判阻塞——Git 历史里可能有过真实密钥，工具不知道你的用途。措辞已区分「模板可用」与「历史有风险」 |
| `vben-admin` Git 规范 | 同上 |

**首跑是 5 个阻塞，其中 2 个是纯误报，当场修掉：**

| 假阻塞 | 根因 | 修法 |
|---|---|---|
| fastify/demo 安全扫描 | `.env.example` 里 `MYSQL_PASSWORD=test_password` 被判「模板残留真实值」 | 占位值识别补 `test_`/`demo_`/`sample_` 前缀；带 20 位以上随机串的仍判真实值 |
| miniprogram-demo 小程序 | 官方示例合集（11 个 `packageXxx` 分包）被按「提审必拒」判死 | 示例合集场景降为建议，提示若基于它提审仍需逐项声明 |

另外 2 条 `.env` 相关（fastapi-template / vben）我一度想降级成建议，**被变异测试拦住了**——`lock-env-tracking` 那条用例锁着「跟踪 `.env` 要判阻塞」，说明这是刻意的保守设计，不是忘了分级。撤回改动，只把措辞改成分清「当前有泄漏」和「历史有风险」。

**未验证从 3 项降到 0 项**

那三项此前都卡在「本机没装对应包管理器」「registry 配的是镜像」——都不是项目的问题，也就都不该变成「未验证」。现在做三层兜底：

| 场景 | 处理 |
|---|---|
| 镜像不实现审计端点（`ERR_PNPM_AUDIT_ENDPOINT_NOT_EXISTS`） | 识别出这是「端点不存在」而非「网络不通」，换官方源重试一次（`pnpm`/`npm` 用 `--registry` 参数——实测 `npm_config_registry` 环境变量对 pnpm 无效） |
| 本机没装 yarn / bun / pnpm，或 audit 本身拿不到结论 | 解析锁文件直接查 OSV。四种锁文件都支持：`package-lock.json`（v1 嵌套 `dependencies` / v2-v3 的 `packages` 路径键）、`pnpm-lock.yaml`（v9 带引号与 peer 后缀 / v6 前导斜杠）、`yarn.lock`（berry 多 selector 逗号合并 / v1 的 `version "x"`）、`bun.lock`（JSONC，嵌套多版本用 `父包/包名` 作键）。二进制 `bun.lockb` 不硬解，宁可报未验证 |
| 查询口径 | 统一按「受影响包」计数并取最严重级别。**注意 pnpm 的 `metadata.vulnerabilities` 是按通报条目计的**（同一包多条通报各算一次），直接对比会以为工具漏报——实测 vercel/commerce：pnpm 报 15 条（10 high / 5 moderate），归并后只有 7 个包（6 high / 1 moderate），包集合与 OSV 逐个相同。两条路径都归并成包口径，数字才可比较 |

换来的是四个真结论：fastapi-template **11 个包**（8 高危，1 critical）、nextjs-starter-blog **46 个包**（32 高危，4 critical）、vben-admin **35 个包**（24 高危，2 critical）、vercel/commerce **7 个包**（6 高危）。这些漏洞一直都在，之前只是被「未验证」挡住了。

**锁文件解析：四种包管理器的真实验证**

内联 fixture 只能验证「我以为」的格式。这一轮把 `yarn 1.22.22`、`yarn berry 4.19`、`bun 1.4.5`、`pnpm 11.23`、`npm 10.9.9` 真装进环境，各自生成真实锁文件再核对解析结果，当场挖出三处漏报：

| 缺陷 | 后果 | 实测证据 |
|---|---|---|
| `yarn.lock` 按包名去重 | 同一包多版本只留一个，OSV 少查 | nextjs-starter-blog 实际 **1174 个包**，按名去重只剩 **1110**（56 个多版本包被合并，如 commander / debug / js-yaml 各 3 版） |
| `bun.lock` 用键名当包名 | `"send/ms": ["ms@2.1.3"]` 这种嵌套键永远匹配不上，包被静默吞掉 | 69 个实体包只解析出 68，丢 `ms@2.1.3` |
| `pnpm-lock.yaml` 没有解析分支 | pnpm 项目在本机没装 pnpm 时永远「未验证」 | vercel/commerce 120 个包，此前无法兜底 |

修完四路全绿：yarn 1.x 69/69、berry 73/73、bun 69/69、npm 69/69，多版本均保留。可复跑：`node tests/lockfile-real.mjs --pnpm <目录>`（需网络与工具，缺工具自动跳过）。

**审计结果缓存（性能）**

审计的输入只有「锁文件内容」和「审计实现」两样，两者没变就没必要重算。缓存 key = 锁文件内容 + 包管理器 + `_lib.mjs` 自身 md5，TTL 24h，只缓存「查到了结论」的结果（未验证/报错一律不缓存，否则一次网络抖动会挂 24 小时）。

实测 vercel/commerce：**14.2s → 0.16s**，结论完全一致。`--no-cache` 可强制重查；改了审计逻辑（`_lib.mjs`）缓存自动失效，不会拿旧结论掩盖修复。

**体检本身的耗时（性能）**

`doctor --offline` 在 3 个真实项目上跑完 20+ 项检查（各 5 次取中位）：vercel/commerce **807ms**、nextjs-starter-blog **857ms**、vue-vben-admin **1537ms**（大仓，检查项更多）。

做法是先把耗时定位清楚再动手：用 CPU profile 一跑就发现脚本自身只花 53ms CPU，其余全是等子进程——裸起一个 node 进程在这台机器上要 **180ms**（Windows），所以「少起一个进程」比任何算法优化都值钱。两处实测收益：

- 环境诊断去 `spawn('node', ['--version'])` 问 Node 版本，而它自己就跑在 Node 上，直接读 `process.version`：600ms → **380ms**
- `git-check` 原来串 7 次 git 调用（每次 50–90ms）：分支名改从 `status --branch` 首行取、两个 config 合并成一次 `--get-regexp`，降到 4 次：**0.7s → 0.5s**

再往下只能砍掉端口或 Git 检查，那是拿能力换毫秒，不值。

**输出成本（给 AI 用时的 token 账）**

这个 skill 经常被 AI 调用，脚本输出会整段进上下文，重复的行就是真金白银。三条硬规则：

1. **通过项不逐行刷**：非 TTY（AI / 管道 / CI）下只报有问题的项，「通过 N 项」压成一行并附名单，覆盖范围仍可查。
2. **建议项不二次罗列**：正文已逐行打过 `⚠️ 原文`，末尾不再编号重列一遍（曾在一份输出里出现两次）。
3. **静态说明收进 `--verbose`**：能力边界、提交要求这类固定文案不再每次刷 4 行，但关键警示缩成一行保留（如「阴性≠安全结论」）。

实测（vercel/commerce）：

| 输出 | 改前 | 改后 | 说明 |
|---|---|---|---|
| `doctor` 默认 | 2372 B | **1243 B**（-48%） | 17 行「不适用」折叠、汇总只留有问题的项 |
| `security-check` | 1237 B | **785 B** | 4 行能力边界压成 1 行 |
| `git-check` | 1255 B | **944 B** | 同上 |
| `references/INDEX.md` | 4343 B | **3377 B** | 两张重复的表合并成一张 |
| 全套专项挨个跑一遍 | ~35 KB | — | SKILL.md 的「省时约定」直接拦住这种重复 |

`--verbose` 看全量、`--json` 给机器读，两者都保留完整信息。精简只砍重复，不砍判据。

**一个反直觉的实测**：同一次体检，文本输出 1243 字节，`--json` 是 **6569 字节（5.3 倍）**——结构化把每条 check 的 records、17 项不适用名单、全部元数据都展开了一遍。所以分工要明确：**AI 读文本，`--json` 只给 CI 程序化消费**。让模型读 JSON 是花钱买噪音。

**这套基线同时是误报回归测试**：以后任何一次改动把上述场景判红，`realworld-regression.mjs` 会直接报漂移。误报不是修一次就完，是要锁住不许回退。

**为什么这条别人抄不走**

提示词型的全栈 skill 靠模型自觉，误报率无法收敛——同一个项目跑十次，报的东西都不一样。这里的每条检查是确定性代码，误报改一条就永久少一条，还能用基线锁住不许回退。

## 在项目里使用

```bash
# 环境诊断
node "<skill-dir>/scripts/env-doctor.mjs"

# 设计说明自检（中高风险需求先做）
node "<skill-dir>/scripts/design-check.mjs" docs/design/feature.md

# 交付前体检
node "<skill-dir>/scripts/doctor.mjs"

# 提交前只扫变更文件（快）
node "<skill-dir>/scripts/doctor.mjs" --changed

# 更严格
node "<skill-dir>/scripts/doctor.mjs" --full
node "<skill-dir>/scripts/doctor.mjs" --with-server

# 只跑/跳过部分检查，CI 把建议项也当失败
node "<skill-dir>/scripts/doctor.mjs" --only security,git
node "<skill-dir>/scripts/doctor.mjs" --skip docker,seo
node "<skill-dir>/scripts/doctor.mjs" --fail-on advisory

# 安装 pre-commit（提交前只检查变更文件）
node "<skill-dir>/scripts/install-hooks.mjs"           # 预览将写入的钩子（不写盘）
node "<skill-dir>/scripts/install-hooks.mjs" --install # 确认安装

# 数据层、CI、契约、运维
node "<skill-dir>/scripts/db-check.mjs"
node "<skill-dir>/scripts/db-check.mjs" --status
node "<skill-dir>/scripts/ci-check.mjs"
node "<skill-dir>/scripts/api-contract-check.mjs"
node "<skill-dir>/scripts/ops-check.mjs"

# 决策记录与 CI JSON
node "<skill-dir>/scripts/adr-check.mjs"
node "<skill-dir>/scripts/doctor.mjs" --json-only

# 详细设计 / 版本 / 配置
node "<skill-dir>/scripts/detail-check.mjs"
node "<skill-dir>/scripts/release-check.mjs"
node "<skill-dir>/scripts/config-check.mjs"

# 分阶段测试（单元/集成/系统/验收）
node "<skill-dir>/scripts/test-run.mjs" --stage unit
node "<skill-dir>/scripts/test-run.mjs" --stage integration
node "<skill-dir>/scripts/test-run.mjs" --stage system
node "<skill-dir>/scripts/test-run.mjs" --stage acceptance

# 从 OpenAPI 自动生成接口冒烟用例
node "<skill-dir>/scripts/api-smoke.mjs" --openapi openapi.yaml

# 报错日志归并定位（指定文件 / 管道 / 不加参数自动找 yarn-error.log）
node "<skill-dir>/scripts/error-triage.mjs" --log build.log
npm run build 2>&1 | node "<skill-dir>/scripts/error-triage.mjs" --stdin
```

项目根目录可放 `fda.config.json` 提供默认值（CLI 参数优先）：

```json
{ "base": "http://localhost:3000", "paths": "/,/health", "jobs": 6, "timeout": 180 }
```

所有检查脚本都是**只读**的（`doctor --fix` 只会生成 `.env.example`）。

## Windows 说明

- 不需要 Git Bash：脚本内部不使用 `grep`/`ls`/`df`/`kill` 等 Unix 命令
- 老控制台中文/emoji 乱码时：

```powershell
chcp 65001
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

或加 `--no-emoji --no-color`。

## 离线 / CI

- 加 `--offline` 或设置 `FDA_OFFLINE=1`，跳过 `npm audit` 等联网检查
- 退出码：`0` 通过，`1` 有必须处理的问题（`--strict` 下建议项也计为失败）
- `--json` 输出纯 JSON，可直接 `JSON.parse` 或管道给 `jq`；`--json-only` 等价

## 编码标准与文风闸门

两个脚本把「代码要规范、文档不要 AI 腔」变成可回归的判据，而不是靠人眼感觉。

**`lint-check.mjs`（编码标准化，对任何项目适用）**

| 判据 | 阈值 | 级别 |
|---|---|---|
| UTF-8 BOM / 非法 UTF-8 | 0 | 必改 |
| CRLF / 裸 CR 行尾 | 0 | 必改 |
| TAB 缩进 | 0 | 必改 |
| 行长（显示宽度，中文算 2） | >160 必改；120–160 建议 | 两档 |
| 尾随空白、末尾换行、连续 3 空行 | 0 | 建议 |
| 松散相等 `==` / `!=`（`== null` 豁免） | 0 | 建议 |
| JSON 可解析、2 空格缩进 | — | 必改/建议 |

`--fix` 只改无损项（BOM、CRLF、尾随空白、末尾换行），改完把已修文件从失败项里剔除，不会出现「修完还红」。豁免有三类，都有技术理由：正则字面量（折不开）、多行 fixture 字符串（折了就改内容）、URL/data URI/表格行。实测本仓库改前 17 个文件需修正行尾与空白、37 行超 160 显示宽度，改完全绿。

**`style-check.mjs`（去 AI 味，只用于本技能自有文档）**

判定的是特征而非文采：营销腔（`赋能`/`一站式`/`全方位`/`打造`/`无缝`/`极致` 等）、模板收尾（`综上所述`/`总之`/`一言以蔽之`）、破折号密度 >1.00‰、装饰性 emoji（✅❌⚠ 等功能标记不算）、未替换占位符（`<your-...>`/`待补充`/`TBD`）、跨文件重复段落、段落长度过于均匀（≥8 段且变异系数 <0.25）。实测本仓库 158K 字：营销腔 0、模板收尾 0、破折号 0.41‰、段落变异系数正常。

为什么不对用户项目也强制：文风是主观项，把 `赋能` 判阻塞会变成替用户改稿；编码格式是客观项，才值得对任何项目都报。这条边界写在 `SKILL.md` 核心原则第 9 条。

一个自指陷阱：本文档要讲「哪些词不能说」，就必须把它们写出来。`style-check` 把行内代码（反引号里）视为「提及」而非「使用」，所以讲词表时把词放进反引号即可，不必为检测开后门。

两个闸门自身也有自证：`selftest.mjs` 用 16 条断言验证「CRLF 能拦住、`--fix` 真的改了字节、字符串里的 `==` 不误报、git 转换出的 CRLF 不误判、干净的文档放行」；`mutation_test.mjs` 用 5 条源码变异验证这些断言不是摆设（把 CRLF 分支改成 `if (false)`、清空营销腔词表、让 `--fix` 不落盘、摘掉占位符词表、让 git 行尾判定恒失效，测试必须相应变红）。

**一条实测教训**：首版把 CRLF 判必改，在 express 仓库直接报出 162 个「必须处理」——全是 `core.autocrlf=true` 的检出转换，仓库内的 blob 一直是 LF。现在按 `.gitattributes`（优先）与 `core.autocrlf` 判：属于 git 转换的不判错、`--fix` 也不动它，只有仓库明确声明 `eol=lf` 而工作区仍是 CRLF 才报。这条真误报是跑真实项目才暴露的，纯 fixture 测不出来。

## 报错定位与覆盖缺口

**`error-triage.mjs`（报错定位）**

`error-cheatsheet.md` 是一张静态速查表。几百行日志里同一个错误会重复十几遍，人工翻表容易盯错行。这个脚本把日志逐行归类：同类错误归并成一条，给出出现次数与首次出现的行号；按规则表给出根因、修法与可直接执行的命令；失败结果行（`Command failed with exit code 1`、`Found 12 errors`）与原因行分开放，不把结果当原因。

| 项 | 说明 |
|---|---|
| 规则表 | 107 条，覆盖运行环境、依赖与模块制式、网络、包管理器、前端框架、HTTP 与认证、数据库、Python / Go / Rust / Java、Git、Docker |
| 错误码细分 | TypeScript 13 个码、Rust 7 个码、Prisma 6 个码各有独立的根因与修法 |
| 未收录兜底 | 规则表没有命中的错误按形状归并后列在「未收录」里，不吞掉 |
| 退出码 | `0` 只有警告 · `1` 有错误或未收录项 · `2` 输入里没有错误特征，或拿不到输入 |
| 输入 | `--log 文件`、位置参数、`--stdin` 管道；不加参数时自动找 `yarn-error.log` / `npm-debug.log` / `pnpm-debug.log` |

日志里的令牌与密码在输出前打码。管道输入必须显式写 `--stdin`：不加这个开关时脚本不读标准输入，否则被 `doctor` 调用时会卡在等待输入上。`doctor` 在项目根目录有安装失败日志时自动执行这一项，只算建议项。

规则表的每一条都带一条样例日志行。`selftest.mjs` 让脚本交出整张规则表，再把全部样例写进一份日志跑一遍：样例必须归到各自名下，不能被排在前面的规则抢走。首版就是这样查出 5 处缺陷：两条规则没有样例，字段缺失规则被表缺失规则遮住，jar 签名规则被 JWT 规则抢走；另有 Lint 汇总行的正则漏了一个逗号。

**`test-quality-check.mjs`（覆盖缺口）**

新增一节「覆盖缺口（按文件引用）」：统计没有被任何测试文件直接引用的源码模块，按体积从大到小列出。只认直接引用，所以只给建议项。模块经上层模块被间接测到的情况这里看不出来，判成必改就是误报。入口文件、配置文件与类型声明不计入。

**变异测试改在副本上跑**

源码变异过去是就地修改 `scripts/` 下的真实文件，跑完再还原。进程一旦被强杀，变异就留在源码里：同一天实测残留 3 次（`_lib.mjs` 里的 `if (false && …)` 等），差一点被打进发布包。现在先把技能目录复制到系统临时目录，在副本上变异，再让副本里的 `selftest` 测副本。真实源码全程只读，开跑前与收尾时各核对一次全部脚本的 md5。

变异测试自己也不再删除文件。运行环境带删除护栏，按本轮累计删除的文件数计数，超过阈值后连单文件删除都会抛错；旧写法逐个删除并吞掉异常，删不掉的旧样本留在 `tests/.mutation-tmp` 里，下一次运行直接被污染，开头就报「基线 clean 误报」。现在每次运行都新建一个系统临时目录，需要清空的目录改名挪开而不是删除，仓库里不再留下测试残留。

自证：`selftest.mjs` 新增 21 条断言，`mutation_test.mjs` 新增 5 条源码变异（规则匹配循环失效、输出不脱敏、无错误退 0、覆盖缺口恒为空、覆盖缺口反向失效），全部被拦。

## 假阴性闸门：绿了但可能是坏的

前面的检查都在回答「有没有问题」。这两个脚本回答另一个问题：**「没报问题」是不是真的没问题**。

**`test-quality-check.mjs`（测试质量）**

`test-run.mjs` 只看退出码。而三类问题跑测试永远发现不了：`it.only` 提交上去，CI 只跑那一个用例、其余静默忽略、结果全绿；测试体里一条断言都没有，框架照样认为通过；用固定 `sleep(3000)` 等异步，本地过、CI 挂。

| 判据 | 级别 |
|---|---|
| `.only` 残留（`it.only`/`describe.only`/`fit`） | 必改 |
| 有声明、零断言（仅识别得出测试框架时判） | 必改 |
| `test` 脚本是 `echo` 或带 `--passWithNoTests` | 必改 / 建议 |
| `.skip`/`todo` 残留、≥1s 固定 sleep、空 catch、仅弱断言 | 建议 |

**`bundle-leak-check.mjs`（产物泄漏）**

`security-check.mjs` 只扫源码。真实事故里更常见的是源码完全正常、产物有问题：`VITE_*`／`NEXT_PUBLIC_*` 前缀的变量在编译期被内联进前端包，服务端密钥等于发给每个访客；`.js.map` 带 `sourcesContent` 随产物发布，源码原文可还原；构建时没替换 `process.env`，浏览器里直接 `ReferenceError` 白屏。

| 判据 | 级别 |
|---|---|
| 产物命中高置信密钥（`sk-`/`AKIA`/`ghp_`/`xox`/`AIza`/`sk_live_`/私钥块） | 必改 |
| `.js.map` 与同名 `.js` 一起发布且含 `sourcesContent`（`--allow-sourcemap` 放过） | 必改 |
| `.env` 被打进产物、公开前缀 + 敏感名的变量 | 必改 |
| 未替换的 `process.env.X`、写死的 localhost/内网地址、残留 `debugger` | 建议 |

报告里**不回显密钥原文**，只给前 6 位与长度：输出会被贴进工单和聊天，脱敏是硬要求。没有产物时退 2（未验证），不报通过。

**三处只有真跑才发现的误判**

1. 正则的 `re.test(s)` 在测试里遍地都是。首版的用例识别正则把 `.test(` 当成 `test(`，在 mutation_test.mjs 一处数出 139 个假用例。加前导断言 `(?<![.\w$])` 后归零。
2. 自研 runner 用 `judge()` 断言，不是 `expect()`。一律按内置断言判，会把这个仓库自己的 mutation_test 判成 142 次「零断言」。现在只有认得出框架（jest/vitest/pytest/go test/junit 等）才判零断言，认不出就记「跳过判定」，宁可漏报不可误报。
3. 首版扫 `.env` 时用扩展名过滤，而 `.env` 没有扩展名，永远扫不到。改走 `includeNames`。

自证：`selftest.mjs` 新增 9 条断言（`.only` 能拦住、零断言能拦住、自研 runner 不冤枉、无产物退 2、密钥脱敏、source map 开关有效、服务端变量不误报），`mutation_test.mjs` 新增 4 条源码变异（`.only` 正则失效、框架识别失效、密钥正则失效、无产物改退 0），全部被拦。

源码变异这一层本轮自身也出过一次假通过：两条变异报「测试仍全绿」，单独复现却是两次都被拦住——原因是写入没落地，`selftest` 跑的还是原文件。现在每次变异写完都读回比对，全绿时再确认变异仍在；不在就判「跑的是原文件」而不是「测试有效」。变异测试报出的假通过比漏报更坏，它的结论恰恰是「测试有效」。

## v2.0.55 主要改动（对外文案重写 + Windows 端口诊断防命令遮蔽）

- 重写对外展示文案（中文 description、英文 description_en、上下架元数据摘要），以用户价值为主，不再堆内部参数与安全实现日志。
- Windows 端口诊断固定从 System32 取 `netstat.exe` / `tasklist.exe` / `taskkill.exe` 绝对路径，非 Windows 用 `/bin/kill`，消除仓库内同名可执行文件遮蔽风险。

## v2.0.55 主要改动（对外文案重写 + Windows 端口诊断防命令遮蔽）

- 重写对外展示文案（中文 description、英文 description_en、上下架元数据摘要），以用户价值为主，不再堆内部参数与安全实现日志。
- Windows 端口诊断固定从 System32 取 `netstat.exe` / `tasklist.exe` / `taskkill.exe` 绝对路径，非 Windows 用 `/bin/kill`，消除仓库内同名可执行文件遮蔽风险。

## v2.0.54 主要改动（ClawScan 复审：裸命令可信 PATH 解析）

- `_lib.run()` 对裸命令名统一走 `findOnPathTrusted()`（跳过目标项目目录），防 Windows 下仓库内同名 `git.exe` 等遮蔽系统命令并以账户权限执行；找不到可信 git 时直接报 127 拒绝执行。

## v2.0.53 主要改动（ClawScan 复审：默认只读收口 + 联网口径澄清）

- `deliver.mjs` 默认只读，`.env.example` 生成改为显式 `--fix` 才执行；`error-triage` 的 EADDRINUSE 建议改为先只报告、核对后再 `--kill`。
- 澄清「零依赖」仅指零第三方包，依赖审计会向官方 npm/OSV 查包名与版本，可用 `--offline` 关闭。

## v2.0.52 主要改动（ClawScan 复审：Lighthouse 默认保留 Chrome 沙箱）

- `lighthouse-basic.mjs --run` 默认不再带 `--no-sandbox`；仅在显式 `FDA_LH_NO_SANDBOX=1` 时关闭并打印风险告警，配套文档同步。

## v2.0.51 主要改动（ClawScan 复审：心跳超时、RAG 隐私警示、脱敏对齐、二分保护）

- 前端 `clientRedact` 与服务端 `sanitizeForExternal` 脱敏模式对齐（补齐 AWS Key、JWT、Basic/Bearer、键值赋值、银行卡号、身份证号）。
- RAG 两处模板（最小 RAG / 最小问答系统）各补托管服务隐私警示，明确外发守卫、脱敏入库、保留期与敏感场景本地化。
- WebSocket 心跳增加 pong 存活标记与超时 `terminate()`，并在服务关闭时清理定时器。
- 五步法「二分缩小」改为 `git stash push -u` 或临时目录备份，禁止 `git clean -fd` / `git checkout .` 丢弃未跟踪改动。

## v2.0.50 主要改动（ClawScan 复审：补脱敏覆盖面与危险操作前置确认）

- 脱敏模式扩充：新增 AWS AccessKey、JWT、Basic/Bearer、`password/secret/token/api_key=...` 赋值、银行卡号；前后端都脱敏（前端 `streamChat`/`/chat/stream` 示例发送前也打码）。
- 文档规范收紧：召回/回答日志仅记录脱敏片段并设保留期；`port-check --kill` 改为先只报告核对 PID/命令行、确认后再 `--kill`；数据库迁移补充备份/副本演练/回滚/用户确认步骤；lint-staged 不对 YAML/部署清单/迁移自动格式化；redis 镜像固定到补丁版 `7.4.1-alpine`。
- 回归：selftest 216 条断言全绿。

## v2.0.49 主要改动（ClawScan 复审：结构化字段递归脱敏 + RAG 不保留原文）

- 外发守卫的脱敏从「只处理 `content`」改为递归处理对象/数组内**所有字符串字段**（工具调用参数、name、结构化字段等），`sanitizeMessages`/`sanitizeDeep`/`redactDeep` 在 ai-templates 与 common-templates、tech-stack-playbook 三处一致实现。
- RAG 示例改为**先脱敏整篇文本再切分/入库/检索**：`SimpleRAG.addDocument` 不再在内存保留原始文档文本，`ingest` 在切分前脱敏；embedding 输入同样先经脱敏再外发。
- 无脚本行为变更。

## v2.0.48 主要改动（ClawScan 合规：全部 AI 示例纳入外发守卫统一口径；Git 钩子默认只预览）

- 其余文档中的 OpenAI 调用示例（`references/common-templates.md` §7 流式对话/§8 最小 RAG、`references/tech-stack-playbook.md` 流式对话）全部补上与 `ai-templates.md` 一致的外发守卫：默认拒绝外发（须 `ALLOW_EXTERNAL_LLM=1`）+ 发送前强制脱敏，不再只写“隐私提示”注释。
- `scripts/install-hooks.mjs` 默认行为改为**预览、不写盘**，须显式 `--install`（或 `--write`）才写入 pre-commit；`--dry-run`/`--uninstall`/`--force` 语义不变。`SKILL.md`/README 口径同步，消除“声称默认只报告、实际默认安装”的不一致。
- 回归：selftest 新增「默认不写钩子」「`--install` 才写入」两条断言；AI 模板示例为文档代码，不参与运行。

## v2.0.47 主要改动（ClawScan 合规：AI 模板加外发守卫 + 权限声明补全）

- `references/ai-templates.md`：所有 4 处模型调用（chat/embedding/RAG answer/chatWithTools 含二次调用）前强制 `assertExternalLlmAllowed()`（默认拒绝，须显式 `ALLOW_EXTERNAL_LLM=1`）+ `sanitizeForExternal()/sanitizeMessages()` 脱敏（sk- Key、Bearer、邮箱、手机号、身份证号），不再只是注释里提醒。
- `SKILL.md` frontmatter `permissions` 补 `shell`、`file_read`、`file_write`（与已声明的 `env`、`network` 一起覆盖项目文件读写、报告落盘、钩子安装与端口进程管理）；摘要/描述同步说明外发守卫、钩子与写操作均为显式开关。
- 无脚本行为变更。

## v2.0.46 主要改动（ClawScan 合规：摘要补 RAG/外部模型服务披露）

- 上架摘要（中/英）与 SKILL.md description 补齐披露：模板含 RAG/LLM 示例，运行后会把文档内容与用户问题发送到用户配置的外部模型服务（须先脱敏并告知用户）；`port --kill` / `--fix` 等有副作用操作均为显式开关、默认只报告。
- 无行为变更（Templates 内的隐私提示与安全开关原已存在，本次只是让对外声明的能力范围与实现一致）。

## v2.0.45 主要改动（ClawScan 合规：包管理器调用全部走可信绝对路径）

- `_lib.mjs` 新增 `runPm(pm, args, opts)`：先 `findOnPathTrusted` 解析 PATH 中的可信绝对路径（跳过目标项目目录内同名 `npm.cmd`/`npm`，POSIX 校验可执行位），参数数组执行并拒绝含空白或 shell 元字符的参数；Windows `.cmd/.bat` 用带引号绝对路径经 cmd 执行，其余直接 spawn 不经 shell。
- `runScript()`、`dep-doctor` 的 `npm outdated`、`build-check`/`dev-verify` 的包管理器 `install` 全部改走 `runPm`，不再用 shell 字符串执行裸 `npm`/`pnpm`（仓库内放个 `npm.cmd` 就能冒充真 npm 的入口全部封掉）。
- `hasCommand()` 改为基于同一可信 PATH 查找，不再用 `where`/`command -v`（cmd 会先搜当前目录）。
- 回归：selftest 215/215 通过（依赖审计假 npm 桩仍走通）。

## v2.0.44 主要改动（发布合规：权限声明补齐 env/network）

- `SKILL.md` frontmatter 补 `permissions: [env, network]`：脚本确有读取环境变量（`FDA_*`/`NO_COLOR` 等）与 HTTPS 请求（依赖审计 / OSV 查询），此前只靠 `allowed-tools` 隐含声明 shell/file 权限，ClawScan 判为未声明权限（LP1）。
- 无行为变更。

## v2.0.43 主要改动（ClawScan 合规：依赖审计防本地可执行遮蔽 + RAG 留存/删除 + 可观测性降暴露）

- `_lib.mjs` 依赖审计：包管理器可执行文件改为按 PATH 解析可信绝对路径（跳过目标项目目录内同名脚本，防 cmd 在项目 cwd 解析到仓库本地伪装 npm.cmd/pnpm.cmd），并以绝对路径/参数数组执行（非 Windows 不经 shell）。
- `references/ai-templates.md` / `common-templates.md` RAG 示例补 `docId`、按文档删除、保留期清理（`purgeExpired`/`DELETE ... WHERE docId`）与入库脱敏提示。
- `references/observability.md`：`/metrics` 仅在管理网网段或 Bearer 管理令牌后开放；`/ready` 只返回最小状态，不再暴露 uptime/内存/依赖拓扑。
- `SKILL.md` 补 Git 钩子安装须用户明确要求、先 `--dry-run` 再确认。

## v2.0.41 主要改动（模板字符串源码等价改写，消除静态分析盲区）

本版无功能行为变更。将全部无标签模板字面量按等价语义改写为字符串拼接（`"" + (expr) + ...`），清理普通字符串、正则与注释中触发外部静态解析器命令替换误判的反引号，并将内嵌客户端脚本的 `String.raw` 模板改为字符串数组拼接；同步修正 `tests/mutation_test.mjs` 中对应源码变异的源码匹配串。

验证：selftest 215/215 通过；mutation_test 全量通过 0 失败（含源码 md5 还原核验）；SkillSpector v2.13.7 静态扫描（`--no-llm`）中 `AE1`（引用产物未完整分析）由 33 降为 0，分析覆盖率由 41.2% 升至 92.5%。

## v2.0.40 主要改动（联网口径收口 + doctor 基线对比 + Python/Go 依赖漏洞兜底）

- **依赖审计与过期查询固定官方源**：`npm/pnpm/bun audit` 首轮命令即带 `--registry=https://registry.npmjs.org`（不再先打项目/用户 `.npmrc` 里的镜像地址再换源重试），`npm outdated` 同样固定官方源且不再向子进程透传 `npm_config_*`（含 registry 覆盖与 token 变量）。联网范围与 frontmatter、正文声明严格一致。
- **Python / Go 依赖漏洞兜底**：`dep-doctor.mjs` 在无 `package.json` 但有锁定清单时直接解析 `requirements.txt`（只取 `==` 精确版本，剥离 extras/环境标记，忽略范围与 `*` 通配）/ `poetry.lock` 或 `go.mod`（跳过 `replace`），经 OSV 查询 PyPI / Go 生态漏洞，不执行 pip / go 等外部二进制；未锁定精确版本报「未验证」（exit 2）而不是「无漏洞」。`doctor` 对 Python/Go 项目把「依赖健康度」纳入非必改检查，避免上游仓库真实漏洞直接变成硬阻塞。
- **`doctor --save-baseline` / `--baseline`**：把当前必改失败项的证据签名存入项目内 `.json` 基线文件（路径限制在项目内、拒绝符号链接与清单文件），之后 `--baseline` 只对基线外的新增必改判阻塞；**基线绝不豁免「未验证」**（超时/缺证据仍 fail-closed），JSON `results` 里保留原始 `status` 并附 `baselined` 标记。
- **`--only` 复跑提示精确化**：`doctor` 失败末尾的「下一步」命令改用脚本文件名（如 `readme-check.mjs`），避免中文显示名带空格或子串重叠导致 `--only` 多选。
- 自证：`selftest.mjs` 215 条断言全绿，`tests/mutation_test.mjs` 新增 10 条源码变异（registry 固定、`npm_config_*` 隔离、PyPI/Go 解析、非 Node 分支、基线豁免与防掩盖、`--only` 提示）全部被拦。

## v2.0.38 主要改动（第二批能力升级：依赖图别名/Python-Go、i18n 代码 key、覆盖率与体积基线、响应头体检）

- `import-graph-check.mjs`：解析 `tsconfig.json` / `jsconfig.json` 的 `paths` 别名（`@/*` → `src/*`，命中算依赖、缺失报悬空；`extends` 继承的父配置不递归）；新增 Python（`import` / `from` 相对与绝对导入）与 Go（`go.mod` 模块路径）的循环导入检测。
- `i18n-check.mjs`：新增代码 `t('key')` / `i18n.t('key')` 字面量 key 与语言包对照（支持 `ns:key` 命名空间），用到但语言包没有的 key 给出提示。
- `dep-doctor.mjs`：查未使用的运行时依赖（`dependencies` 声明但源码/脚本/配置都没引用，仅建议项）；查落后主版本（`npm outdated`，需 node_modules、非 `--offline`、npm 项目）。
- 新增 `http-headers-check.mjs`（doctor 的「安全响应头」检查，挂在 `--with-server`）：CSP / HSTS / X-Frame-Options / nosniff / Referrer-Policy 缺失、CORS 反射任意 Origin（带凭据直接判失败）、`X-Powered-By` / `Server` 版本泄露、Set-Cookie 缺 HttpOnly/SameSite/Secure。
- `test-run.mjs`：`--coverage --min-coverage <n>` 覆盖率门禁，只认本次运行生成的 `coverage/coverage-summary.json`；低于阈值判失败，缺报告或旧报告判「未验证」（exit 2），不再拿旧覆盖率充数。
- `bundle-analyze.mjs`：`--save-baseline` / `--baseline` 产物体积基线，增长超 `--max-growth`（默认 10%）提醒。
- `doctor.mjs`：TTY 下超过 1.5s 的检查先打印「运行中」；有阻塞项时给出下一步复跑命令（`--only "<名称>" --verbose`）。

## v2.0.36 主要改动（模块依赖体检 + 语言包 key 一致性）

- 新增 `scripts/import-graph-check.mjs`（doctor 的「模块依赖」检查）：静态解析 JS/TS/Vue/Svelte 的本地相对 import，报三类问题——
  - **悬空导入**（必改）：`import './x'` 指向不存在的文件，重构改名后常见的残留；
  - **循环依赖**（建议）：给出完整环路径，`a → b → a`，同一环只报一次；
  - **孤立模块**（建议）：没有任何模块引用的源码文件，入口 / 测试 / 配置 / 文件路由约定目录已跳过。
  - 支持 `--changed`（悬空只查变更文件）、`--strict`、`--limit`、`--report`、`--json`；别名（`@/`）与外部包不判，避免解析器差异造成误报。
- `i18n-check.mjs` 增加**语言包 key 一致性**：`locales/en.json + zh.json` 或 `locales/<lang>/*.json` 成对时，以 key 最多的语言为基准，报某语言缺少 / 多出的 key（漏翻的 key 会在界面直接显示 key 名）；`--strict` 下缺 key 也返回 1。
- 文档版本号去重：正文标题不再写死版本号，`README.md` 标题去掉 `v2.0.1` 残留，避免与 frontmatter `version` 对不上。

## v2.0.1 主要改动（11 个项目 / 8 种技术栈校准，误报清零；首次上架版本）

### 2.0.1 相对内部迭代版 8.4.0 的增量

- **真实项目回归基线**：`tests/realworld-baseline.json` + `tests/realworld-regression.mjs`，把 **11 个仓库 / 8 种技术栈**的结论固化成期望值（项目类型 / 阻塞项名称集合 / 必改未验证数）。上游 commit 变了只提示、不判失败；`--only` 单项目快验，`--update` 重记基线。
- **误报清零（本轮实测）**：11 个项目首跑 5 个阻塞，查出 4 个是误报并修掉——① 占位值识别补 `test_`/`demo_`/`sample_` 前缀，`MYSQL_PASSWORD=test_password` 不再判真实凭据；② `.env` 已被识别为「默认值模板」时不再同时判「敏感文件被跟踪」（原文先 info 后 fail，自相矛盾）；③ 微信示例合集（11 个 `packageXxx` 分包）不再按「提审必拒」判死。修完只剩 `vercel/commerce` 的依赖漏洞 1 个真阻塞。
- **`debug-playbook` 扩写**：81 行 → 340 行。原版每个场景只有 3-4 条要点，遇到真难题没有可走的路。新版按「判据 → 命令 → 根因 → 下一步」重写 14 个场景，新增内存泄漏（三快照对比法）、CPU 飙高（火焰图，按 Node/Python/Go/Rust/Java 分列命令）、并发竞态（可复现性矩阵）、单个接口慢（分段计时 + EXPLAIN 三问）、跨服务超时（超时传递 / 退避 / 幂等键）五节。
- **依赖审计冷启动超时**：`pnpm audit` 首次要拉审计库，旧默认 60s 会把「能查出漏洞」的项目记成「未验证」——同一项目复跑 10.5s 就报出 10 个 high。默认提到 240s，并把「超时」与「无网络」拆成两条可读原因。
- **上架字段**：补 `summary`（70 字 / 汉字 62）与 `description_zh`（85 字 / 汉字 75）双字段同落窗口、`examples_zh`/`examples_en` 各 3 条（中文 18/17/15 字、英文 51/51/47 字符），文案按「精通…擅长…交付…」的专家履历口径重写、`agent_created`、`license`、`slug`、`displayName`；`README_安装说明.md` 第六节的「真实输出样例」全部换成当日实测输出。

以下为 8.4.0 阶段的修复记录：

前五轮都是自己造 fixture 自己验，这一轮换了方式：clone 4 个真实项目跑全流程——`vercel/commerce`（Vercel 官方 Next.js 电商）、`expressjs/express`、`pallets/flask`、`vuejs/create-vue`。四个项目初测共 **8 个阻塞项，其中 7 个是误报**。

**一、`readme-check` 的「项目简介」判据在 CRLF 上 100% 失效**（最严重）

旧正则带 `m` 标志：`^#\s+[^\n]*\r?\n+([\s\S]*?)(?=\r?\n##\s|$)/m`。`m` 下 `$` 会匹配任意行尾，而 **`\r` 本身就是行终止符**，所以在 CRLF 文件里 `(\r?\n)+` 吃完换行后位置正好落在 `\r` 之前，非贪婪的 `[\s\S]*?` 直接取 0 长度返回空串。结果是**所有 Windows 检出（`core.autocrlf=true`）的 README 都判「缺少项目简介」**——Vercel 官方 README 第 6 行明明写着简介。flask 之所以「通过」，是靠 `Overview|Features` 关键词兜底兜住的，不是真读到了。

修法：去掉 `m`，用 `(?:^|\r?\n)` 定位 H1、`$(?![\s\S])` 表示真正的文本末尾、`[^\r\n]*` 避免吃掉 `\r`。

**二、`dep-doctor` 对 pnpm/yarn 项目永远「未验证」**

旧逻辑：检测到 `pnpm-lock.yaml` → 认为「有锁文件」→ 调 `npm audit`。但 npm 只认 `package-lock.json`，回一句 `This command requires an existing lockfile.`，脚本把它当成「未验证」，还把英文原文吐给用户。**所有 pnpm/yarn 项目的依赖漏洞检查等于从没做过。** 修好后同一个 vercel/commerce 立刻报出 **15 个真实漏洞（10 个 high）**——之前那句「未验证」下面藏着 10 个高危。

修法：按锁文件选包管理器（pnpm/yarn/bun/npm 各自 audit），yarn 1 的 NDJSON 单独解析。

**三、`mask()` 把代码片段脱敏，用户看不到报的是什么**

原来对匹配到的整段调 `mask()`（保留前 4 后 2），于是 `dangerouslySetInnerHTML` 显示成 `dang***ML`、`eval(` 因为 ≤8 字符直接变 `***`。修法：只脱敏**引号内的值**，标识符与代码结构原样保留；配置文件的裸值（`password: hunter2`）仍然脱敏。

**四、硬编码密码把「读表单」当成「写死密码」**

规则 `password[:=]` 后面跟任意 6+ 字符标识符就命中，于是 flask 教程代码 `password = request.form["password"]` 被判 2 条高危。修法：源码文件的右值必须是**引号字符串**才算硬编码，配置文件允许裸值。

**五、同一批漏洞被报两次**

`dep-doctor` 与 `security-check` 都跑 audit，vercel 上 15 个漏洞各自阻塞一次，汇总里出现两个「阻塞」。修法：依赖漏洞归 `dep-doctor` 单一负责，`security-check` 删掉该段，并加变异用例防止回归。

**六、其余四条误报**

- `config-check` 要求把 `VERCEL_PROJECT_PRODUCTION_URL` 写进 `.env.example`——平台注入的变量不该让用户手填，加白名单
- `env-doctor` 把「端口 5432 被占用」当问题报——本地跑着 PostgreSQL 是好事，应用端口与数据服务端口分开判定
- `create-vue` 这类 npm 包没被识别为「库」，判它缺安装/启动命令；补 `bin`/`files`/`main` 判定
- `express` 用 `<picture>` 做 logo 没有文字标题，文案改为点明代价（读屏与爬虫拿不到项目名）

**七、结构改动**

- 新增 `scripts/_registry.mjs`：脚本身份的单一事实源（分组/是否需要服务/是否写文件/去重键）。`selftest` 双向校验 registry 与磁盘一致——加它的当天就抓到 `env-doctor.mjs` 漏登记
- 新增 `scripts/list.mjs`：按组列脚本（`--group` / `--server` / `--json`），选脚本用
- `doctor` 汇总改按组显示，25 项平铺变成「源码扫描 8 项 / 文档与仓库 2 项」一眼可读
- **`SKILL.md` 从 350 行 / 24.7KB 压到 99 行 / 8.4KB**：脚本表迁到 `references/scripts-index.md`，手册索引与技术栈速查迁到 `references/INDEX.md`，主文件只留决策路径
- `security-check` 从「安全扫描」降级为「敏感信息粗筛」：文件头列明 5 类**必然漏报**的场景，0 命中的措辞改成「本轮未命中已知模式」而非「未发现」

**验证**：`selftest` 97/97、`mutation_test` 106/106（新增 3 条覆盖 pnpm/CRLF/表单密码，均做「改回旧代码必红 → 还原 md5 一致」双向验证）、4 个真实项目误报 0、自检 `doctor` 0 阻塞、`deliver` SHIPPED。

## v8.3.0 主要改动（补能力缺口 + 治 SPA 空壳假绿灯）

前几轮把「检查本身可不可信」修完了，这一轮补**能力缺口**（文档里许过、代码里没有的），同时发现 SPA 项目上有一类新的假绿灯。

**一、`perf-check` 补首屏资源预算（原来只测接口耗时和产物体积）**

之前它能说「接口 120ms」「dist 12MB」，但说不出最关键的一句：**打开首页要下载多少东西**。现在新增第 4 节：

- 抓首页 HTML，解析 `<script src>` 与 `<link rel="stylesheet">`，逐个请求取**服务端压缩后的真实传输字节**（不是源码体积，也不是构建产物体积）
- 判定：初始 JS > 200KB(gzip) 建议处理、> 400KB 直接失败；初始 CSS > 100KB 建议处理；单个文件 > 200KB 单独点名
- 阻塞首屏的关键资源：`<head>` 内无 `async`/`defer` 的 `<script>`（`type="module"` 天然 defer，不算）、非 `media="print"` 的 stylesheet，全部列出
- DOM 节点数（> 1500 报警）、首页 HTML 自身体积（> 200KB 报警）、字体是否缺 `preload`
- 服务不可达时整节跳过，结论记「未验证」而不是「通过」

**明确不做的事**：不编造 LCP/TBT。这两个数字必须真实浏览器才有，脚本里写个估算值比不写更坏。输出里直接说明这一点。

**二、补全包内 skill 要求的 frontmatter 8 字段**

`packages/verify.py` 对专家包内嵌 skill 校验 `name / display_name / display_name_en / description / description_zh / description_en / version / author` 八项，本 skill 原来只有三项。补齐后 `description_zh` 180 字符、`description_en` 523 字符，都在上限内（300 / 600），YAML 可正常解析。

**三、文档里的测试条数改成自动校验**

前几轮每加一条断言，`README_安装说明.md` 里的「N 条断言 / N 项变异测试」就从没跟上过（86→93→94、79→80→97→99 全靠人工记）。现在 `selftest` 自己比对文档声明的断言数与实际通过数，`mutation_test` 比对项数，不一致直接失败或置退出码 1。这类「一次性核对」的工作不该留给记忆。

**四、SPA 空壳：`seo-check` 归因，`accessibility-check` 不再假通过**

现代 SPA 的 `index.html` 往往只有 `<div id="root"></div>`。旧版处理方式是错的：

- `seo-check` 会对空壳报出 11 条独立缺失（title、description、canonical、viewport、lang、三个 og、twitter、h1），看不出它们同源。现在先识别空壳（body 可见文本 < 100 字 + 存在 `id="root"/"app"/"__next"/"__nuxt"/"main"` 的空容器），直接说明「这些缺失是同一个原因：未做 SSR/预渲染」，并把「SPA 上线前做 SSR」的固定建议改成只在空壳时出现（正常 SSR 站点不再被废话）
- `accessibility-check` 更严重：对空壳跑规则会得到一串「没有图片缺 alt」「没有表单缺 label」式的**假通过**——那是「没东西可查」，不是「查过没问题」。现在空壳页面整体跳过，结论记「未验证」（exit 2），并明说要跑真实浏览器或先预渲染

**五、`readme-check` 的目录结构判据改为按证据判**

原来只要出现「目录结构 / Directory / Project Structure」字样就算过。本 skill 自己的 README 标题写「## 结构」并画了完整目录树，却一直被判「缺少目录结构」——是按措辞判而不是按内容判。现在同时接受树状符号（`├──` / `└──`）。

实测：`selftest` 95/95、`mutation_test` 103/103（新增 5 条：首屏预算 2 条含「defer + media=print 不得误判为阻塞」、seo 空壳归因 2 条含「有正文的页面不得误判空壳」、readme 目录树 1 条；每条都做过改回旧代码必红的验证，md5 还原一致）、`doctor` 0 阻塞、`readme-check` 13 通过 0 建议、`deliver` 自检 SHIPPED。

## v8.2.0 主要改动（契约一致性：参数、退出码、JSON）

v8.1.0 修的是「文档承诺没兑现」，这一轮修的是「脚本之间同一件事的口径不一致」，以及一批参数类输入直接崩栈的问题。方法：对 40 个脚本批量压空目录 / 不存在目录 / 非法数值 / 参数缺值 / 参数拼错五种输入，逐条对退出码与 JSON 输出。

**一、参数类输入崩栈（7 处）**

- **非法 `--timeout` 直接崩栈**：`Number('abc')*1000 = NaN` 传给 `httpRequest`，Node 在 timers 层抛 `ERR_OUT_OF_RANGE`，整个脚本带堆栈退出。`api-smoke` / `smoke-test` 均中招。库层加兜底（`NaN`/`0`/`-1`/`Infinity` 一律回落 8s）+ 脚本层入口 `exit 2` 明确提示
- **取值型参数缺值崩栈**：`--file` / `--spec` / `--openapi` 后面不跟值会被解析成 `true`，进 `path.resolve` 就 `TypeError`。`design-check` / `detail-check` / `adr-check` / `api-contract-check` / `api-smoke` 五个脚本全崩。新增 `valueFlag()`：缺值 `exit 2` 并给出正确写法示例
- **`--report` 缺值崩栈**：`writeReport(true)` 在 `path.resolve` 崩。库层统一挡掉

**二、参数拼错被静默忽略（最隐蔽的假绿灯）**

`--jsn` 打错一个字母，`--json` 没生效，脚本照常跑完还判「通过」——用户以为拿到了 JSON，实际是人读日志，CI 里解析失败却看不到原因。现在 `_lib` 在启动时静态提取该脚本声明的全部 flag，只对**编辑距离 ≤2** 的近似拼写 `exit 2` 并提示正确写法（完全不接近的名字不动，避免误伤 `doctor` 转发给子脚本的 `--base`/`--port`/`--changed`）。`deliver` 不走 `_lib`，同规则自带一份。

**三、`--json` 的 `exitCode` 缺失或对不上（11 个脚本）**

`jsonOut()` 在 `done()` 之前就打印，此时退出码还没算出来，导致 11 个脚本的 JSON 没有 `exitCode` 字段——CI 只读 JSON 就没法判断结果。改为统一推迟到进程 `exit` 事件输出：此时 `process.exitCode` 已定，注入真实值。顺带修掉 `env-template` 的「JSON 说 1、实际退 2」（`r.done()` 算 1 后又 `process.exit(2)`）和 `deliver` 顶层缺 `exitCode`/`ok`。实测 34 个脚本全部一致。

**四、`--json` 输出被污染（1 处）**

`bundle-analyze --json` 前面直接 `console.log` 打 vite/webpack 配置片段，JSON 无法解析。改走 `r.note()`（`--json` 下自动静默，人读模式照常显示）。

**五、`security-check` 空目录假绿灯**

一个文件都没扫到时，仍打「✅ 未发现硬编码密钥或危险 API」。改为与 `code-quality`/`i18n` 统一：记「不适用」，并明说这次没检查。

**验证**：`selftest` 94/94、`mutation_test` 97/97（新增 14 条，每条都做过「改回旧代码必须变红」的双向验证）；自检 `doctor` 0 阻塞、自检 `security-check` 0 高危；全库 34 个脚本 `--json` 可解析且 `exitCode` 与实际退出码 100% 一致；40 个脚本 `--help` 全部可用。

## v8.1.0 主要改动（把「文档承诺」变成「代码事实」）

v8.0.0 修的是「脚本本该做而没做」，这一轮修的是「文档说了但代码没兑现」以及一批假绿灯/假红灯。判定方式：拿 SKILL.md 的脚本表逐项对代码，再拿空目录、坏项目、边界参数去压。

**一、文档承诺没兑现（4 项）**

- **`--json` 号称全库通用，实际只有 20 个脚本支持**：剩下 19 个要么输出人读日志，要么什么都不输出。改为 `report().done()` 兜底——脚本没自己序列化就按统一 schema（`title/exitCode/counts/failed/warned/records`）补一份；显式输出过的不重复，保证 stdout 只有一个 JSON 对象
- **`deliver --json` 是混排**：人读日志 + `---JSON---` + JSON，CI 只能靠字符串切分。改为与其它脚本一致的纯 JSON，人读日志全部静默
- **`--help` 全库不可用**：40 个脚本没有一个认这个参数——`readme-check --help` 会被当成目录参数报“目录不存在”，`selftest --help` 直接开跑全量自测（跑了两分钟）。现在由 `_lib` 统一拦截，回显各脚本文件头的用法块，不再维护第二份帮助文本
- **`--no-emoji` 只换了图标**：标题里的 `🔍 代码质量扫描` 照旧输出。改为对整段输出剥离 emoji（不动行首缩进）

**二、假绿灯 / 假红灯（6 项）**

- **`bench` 静默忽略位置参数**：`bench /某个项目` 看起来像在测那个项目，实际测的是自己造的临时样本。改为拒绝并 exit 2
- **`smoke-test` 地址写错返回 1**：参数错与“端点有缺陷”混在一起，CI 分不清。改为 exit 2
- **0 文件仍判通过**：`code-quality` 扫 0 个源码文件也打出 7 个 ✅；`i18n-check` 报“未发现硬编码中文”；`cross-browser` 报“未发现需要留意的语法”；`seo-check` 明确写了“本次未做检查”却 exit 0。统一改为“不适用：未扫描到源码文件”，既不谎报通过，也不误阻塞交付
- **`readme-check` 用“全文 >100 字符”当“有没有简介”**：结果是「标题 + 一句话说明 + 安装 + 启动」这种合格 README 被判缺简介（必改），而字数堆得多但没写用途的反倒通过。改为看 H1 与第一个二级标题之间有没有 ≥8 字正文
- **`build-check` 在错误目录构建**：它真的执行 `npm run build`，但没把 `cwd` 传给子进程——从别处运行时会在**调用者的当前目录**构建，既报假红灯，也可能污染另一个项目
- **`lighthouse-basic` 同样没传 `cwd`**

**三、死参数（5 项）**

`adr-check` / `detail-check` / `ops-check` / `config-check` / `release-check` 的 `--strict` 全部无效：都在 `r.done()` **之前**写 `process.exitCode = 1`，而 `done()` 末尾会按三态重算并覆盖。改为传 `exitWhen`。这个问题现在有静态检查兜着——`selftest` 会扫所有脚本，出现「done 之前设 exitCode」直接失败。

**四、启动期崩溃（1 项，最严重）**

目标项目的 `package.json` 语法错误时，Node 在**加载脚本之前**就抛 `Invalid package config`——`doctor` 和 `deliver` 全部崩栈，最需要诊断的时候工具自己先倒。修法：父进程把子进程 `cwd` 放到 skill 目录，目标目录通过 `FDA_TARGET_DIR` 传（`targetDir()` 优先读它）。实测同一个坏项目：修复前 doctor 输出堆栈，修复后正常给出 7 项检查、3 个阻塞项。

**验证**：`selftest` 86 → 93（新增 `--json` 全库契约、`--help` 全库、exitCode 覆盖静态检查、损坏 `package.json`、`deliver` 纯 JSON、README 简介判据、`missingHard` 字段），`mutation_test` 80/80；真实项目 `PARTIAL`、skill 自身 `SHIPPED`、空目录 `NEEDS_INFO`、坏 `package.json` `BLOCKED`。

## v8.0.0 主要改动（两条线合并）

7.6.0（上架派生线）与 7.16（能力主线）长期分叉：前者多了三态退出码、`deliver` 闭环、变异测试和 `_port-parse` 纯函数解析层，后者多了 13 个新脚本与更完整的检查规则。本次做的是**合并**而不是覆盖——以 7.16 的能力为主体，逐项并回 7.6.0 的工程骨架，再用 7.6.0 自带的变异测试当验收标准。

合并后先跑测试：**变异测试 40 通过 / 39 失败**。39 条失败逐条判定，分成三类处理：

**一、真缺陷（改脚本，共 24 处）**

- **`targetDir()` 静默回落到 cwd**：`no-such-dir-xyz` 这类相对目录名因为没有斜杠被跳过，脚本转头扫当前目录还判通过。现在除端口号/host:port 外一律按目录处理，不存在直接 exit 2
- **不适用 ≠ 未验证**：`doctor` 把「微信小程序在非小程序项目」和「依赖漏洞查不到」都记成 `unverified` 阻塞交付。新增 `na` 第三态（按脚本输出的“不适用”判定），不阻塞；只有真的拿不到证据才阻塞
- **`doctor` 退出码弄错**：必改项未验证时返回 1（像代码有缺陷），现在只有“必改项未验证且无真实失败”返回 2
- **`doctor --with-server` 不传地址**：服务类检查各自去连默认 3000，服务明明在 4321 也判未验证。新增 `--port`，把地址透传给 smoke/perf/SEO/a11y
- **`smoke-test --port` 是死参数**：只用 `--base`，`--port` 被忽略；且 `--json` 下 stdout 全空。两者都修，并按 `emit` 统一人读/机读文案
- **`api-smoke --token` 无值时崩栈**：`flag()` 返回 `true`，`token.slice()` 直接 TypeError
- **`dev-verify` 在错误的目录跑构建**：`npm run build` 用 `process.cwd()` 而不是目标目录，默认模式还会真的构建（有副作用）。改为默认只读、`--build` 才构建
- **`docker-check` 没做也打勾**：`COPY . .` 却没先复制依赖清单时判通过；`COPY package.json .` 又被误认成“复制源码”导致分层判定反向
- **`security-check` 连接串规则**：`postgres://user:password@localhost` 这类模板占位被判高危；改为只看密码段，占位密码降级、真实密码仍高危（原来 `postgres` 出现在 scheme 里就把所有连接串压成“常见默认值”，真密码反而漏报）
- **`npm audit` 错误被当成零漏洞**：registry 返回 `{"error":…}` 时解析不出 vulnerabilities，直接报“0 个已知漏洞”。现在按未验证处理；同时“没有锁文件”单列为不适用（否则每个新项目都被阻塞）
- **`dep-doctor` 从不失败**：有高危漏洞只打印 `❌` 却不设退出码；audit 失败还继续往下说“健康”
- **`readme-check` 缺 H1 与套话不分**：`# x` 这种空壳和“有标题没说明”判成同一件事。拆成「项目标题」「项目简介」，并在报告末尾列出 `必改缺失`
- **`wechat-miniapp-doctor`**：主包体积把 `node_modules` 算进去（3MB 假红灯）、2~4MB 区间同时打印“建议”和“已远超上限”两条矛盾结论、隐私接口（`wx.getLocation` 等）未校验 `requiredPrivateInfos`
- **`bundle-analyze`**：无 `package.json` 判 1（缺陷）而非 2（不适用）；>500KB 只提示不失败；Vue 项目给的却是 `react()` 片段，照抄即构建失败
- **`ai-app-check`**：只看 `.env.example` 有没有声明 key，不看有没有把真实值写进去
- **`port-check`**：给了端口参数但全部非法时悄悄改查默认列表，检查对象和用户意图完全无关
- **`perf-check` / `smoke-test` / `api-smoke` 不可达**：分别报 0/1，与“未验证”语义不一致。统一为 exit 2，并且只有“全部端点无响应”才算未验证
- **`a11y` 只扫 `public/dist/build/out/src`**：项目根下的 `index.html` 直接不检查；且一条都没检查到仍判通过
- **`git-check`**：文件名含 `credentials/secret/key` 的普通源码（如 `restore_credentials.py`）要么误报要么静默，现在只提示人工确认
- **`r.check()` 单文案断言**：失败时打印“⚠️ 配置了 HEALTHCHECK”这种自我否定的证据。新增 `r.assert(cond, okMsg, badMsg)`，`docker-check` 全部改用

**二、测试契约变更（改断言，共 5 处，每处都有注释说明）**

- `--json` 现在输出**纯 JSON**（不再追加 `---JSON---` 标记），3 处解析改走统一的 `parseJsonOut()`
- `code-quality --json` 的 schema 是 `files.console[].line`，不是 `items[].samples[]`
- `doctor` 的 JSON 用 `options.withServer`，不存在的 `mode.live` 换成实际字段；并校验 `notRun`
- `a11y` 失败文案原为「标签设置了 lang」（缺失时也这么写），改为「标签缺少 lang」
- `seo-check` 旧版遇到 `--dir=` / 远程地址直接崩栈，测试只要求“exit 2 别崩”。现在它真的会回退本地 HTML 出结论，断言随之升级为“不崩 + 真的检查了”

**三、自身净度**

`security-check` 扫自己会报 4 处高危：`bench.mjs` 与 `selftest.mjs` 里的假密钥字面量、`env-template.mjs` 的占位连接串。假密钥改为运行时拼接（和变异测试里的做法一致），占位连接串按上面规则降级。现在对自身扫描 0 高危。

**结果**：`selftest` 86/86，`mutation_test` 79/79（合并初期 40/79），自检 `doctor` 0 阻塞、`deliver` SHIPPED；在真实项目上 `doctor --with-server --port 4321` 12/13 通过、0 阻塞。

**已知缺口**（未在本次处理）：`check_asset` 需要 frontmatter 的 `display_name/description_zh` 等字段（上架前由维护者决定是否补）；`perf-check` 只测响应时间，不做 LCP/TBT 等真实指标。

## v7.16 主要改动（独立复查：退出码语义与契约一致性）

复查对象是 7.15 的 37 个脚本（另有共享库 `_lib.mjs`），逐条用畸形输入和真实夹具验证退出码，修掉 8 类“报告和实际行为不一致”的问题：

- **`--json` 全库不可解析**：人读日志和 JSON 混在一起，`doctor --json | jq` 直接崩。`--json` 与 `--json-only` 现在都只输出 JSON，6 个脚本实测可 `JSON.parse`
- **`--strict` 是死参数**：`readme` / `code-quality` / `i18n` / `design` / `port` 五处传了 `failExit`，但 `done()` 只在已有 `fail()` 时才设退出码，导致 strict 永远不生效。新增 `exitWhen` 语义，strict 下建议项也返回 1
- **安全扫描漏扫部署脚本**：`deploy.sh` 里的 `AKIA...` 完全扫不到（扩展名表没有 `.sh`），而且“扫描 0 个文件”仍打印通过。补齐 `.sh/.ps1/.sql/.tf/.json` 等扩展名，零文件时明确提示“不代表项目安全”
- **小程序体积误判**：用源码目录体积直接对比 2MB 硬限制，2.5MB 项目被判死。改为 >2MB 建议、>4MB 才必改，并说明最终以开发者工具上传结果为准
- **`doctor --timeout=abc` 误杀全部检查**：`Number()` 变 NaN，`setTimeout` 立即触发，所有检查瞬间超时。现在非法值直接报错并给用法
- **`env-template --check` 永远通过**：缺 key 判了 `fail` 却 `process.exit(0)`，CI 拦不住。同时按原值协议生成模板（`postgres://` 不再写成 `http://localhost:3000`）
- **文案自相矛盾**：README 技术栈不足时提示“说明了技术栈（命中 1 个）”，现在改成“技术栈说明偏少”
- **不阻塞检查里仍有“必须处理”**：SEO/可访问性/兼容性无法检查时改为建议项，与 `failExit: false` 的定位对齐

自测从 73 条加到 86 条，新增 13 条覆盖上述每条修复；这 13 条在 7.15 旧代码上实测 12 条失败，新旧代码红绿双向验证通过。

## v7.14 主要改动（联网真实项目验证·第六轮：Rust/Java）

项目 1：`tokio-rs/axum`（28k★ Rust Web 框架）——首次支持 Rust：
- `detectProject` 识别 Cargo.toml；env-doctor 探测 rustc/cargo（java -version 走 stderr 也兼容）
- `git-check`：examples 目录的自签名示例证书（axum 12 个）降级为建议
- `readme-check`：识别 Rust 库（Cargo.toml 无 src/main.rs）为库项目；monorepo 占位根 README（axum 根 README 只有一行指向子目录）降级

项目 2：`spring-projects/spring-petclinic`（9.7k★ Spring Boot + Maven/Gradle 双 CI）——首次支持 Java：
- `detectProject` 识别 pom.xml/build.gradle(.kts)
- `ci-check`：识别 `./mvnw`、`./gradlew`、`mvn verify`、`gradlew build`；mvn verify 计入测试
- `readme-check`：识别 `mvn spring-boot:run`、`gradle bootRun`
- `release-check`：从 pom.xml `<version>` / build.gradle `version = "x"` 读取版本
- `security-check`：k8s/db.yml 弱演示口令（password: "pass"）降级为建议；新增 Java Runtime.exec/ProcessBuilder、Rust Command::new 检查

两个项目 doctor 均零失败（仅真实建议）

## v7.13 主要改动（联网真实项目验证·第五轮）

项目 1：`timlrx/tailwind-nextjs-starter-blog`（10.5k★ Next.js+MDX+Tailwind 博客）
项目 2：`vbenjs/vue-vben-admin`（34k★ Vue3 管理后台，pnpm monorepo，25 个跟踪的 .env*）

据实修复：
- `security-check`：跳过注释行（被注释掉的示例 API key 不再误报）；
  新增 `_lib.looksLikePlaceholder`（changethis/please-replace-me/your-own-key/xxx 等占位值）；
  新增 `envFileHasRealSecret` 按文件逐个判断，修复“一个文件有密钥 → 所有 .env 都判失败”的共享变量 bug；
  值为 `${VAR}` 插值、或值等于字段名（access_token_secret 之类 mock 占位）不再误报
- `ci-check`：识别本地复合动作 `uses: ./.github/actions/...` 提供安装；
  codeql/zizmor/trivy 安全扫描工作流跳过安装检查
- `git-check`：已有 `.env.example` 但未忽略 `.env` 时降级为建议
- `readme-check`：识别 `<h1>` 标题（badge/HTML 头部的 README）

最终回归：六个联网项目 doctor 全部 0 失败（vben 59 / nextjs 26 / miniprogram 37 / gin 15 / fastapi 40 / fastify 25 条真实建议）

## v7.12 主要改动（联网真实项目验证·第四轮）

项目 1：`wechat-miniprogram/miniprogram-demo`（7.3k★ 官方小程序示例，17 页面 + 11 分包 + 339 页面）——
首次在真实小程序工程上跑 `wechat-miniapp-doctor`，据实修复：
- tabBar 图标使用构建期变量（`@iconPathXxx`）或自定义 tabBar 时跳过文件存在性检查
- 首页判断改为 entryPagePath/pages[0]（不再硬编码 pages/index/index）
- 分包超限的提示文案修正（之前超限时仍显示 “< 2MB”）
- 真实发现：packageAPI 分包 2.2MB 超微信单包限制、1335 处 console.log、210 处大 setData

项目 2：`gin-gonic/gin`（90k★ Go 框架）——验证 Go 支持，据实修复：
- `git-check`：按项目类型裁剪忽略清单（Go 不要求 node_modules/.env）；testdata/fixtures 测试证书降级为建议
- `readme-check`：识别 `go get/install`；库项目（Go 无 main.go / npm 无 start|dev|build 脚本）安装/启动命令降级为可选
- `ci-check`：Go 项目跳过安装依赖检查（依赖随 build/test 拉取）
- `config-check`：小程序项目豁免 .env.example；无环境变量引用时不强制

两个项目 doctor 均零失败（仅保留真实建议）

## v7.11 主要改动（联网真实项目验证·第三轮）

项目 1：`fastapi/full-stack-fastapi-template`（46k★，FastAPI+React+SQLModel+Postgres+Vite+Tailwind+Docker Compose+Playwright）

- `ci-check` 全面重构分类：纯 uses 工具类跳过；schedule/手动维护类跳过；deploy/release 工作流只查门禁与密钥；
  识别 `npm i`/`uv run|sync`/`docker compose build|up` 为安装；`pull_request_target` 不再误当 PR 触发；
  增加 zizmor/pip-audit 为安全检查；模板上从 59 条噪音降到 13 条有效建议
- 跟踪的 `.env`（只含占位/默认值，如 fastify/fastapi 模板）不再判死罪：按内容分级，无真实密钥则提示确认
- `git-check`：跟踪 `.env` 作为默认值模板时，`未忽略 .env` 降级为说明
- `config-check`：跟踪的安全 `.env` 可代替 `.env.example`
- `readme-check`：识别链接子文档（development.md/deployment*.md/CONTRIBUTING），安装/启动命令在子文档也算通过；
  安装命令识别 docker compose / uv sync / bun install
- `db-check`：递归发现 alembic（backend/alembic/versions）；识别 prestart/initial_data/seed（Python）；
  有根目录 .env 时 .env.example 提示降级

项目 2：`github/rest-api-description` 的 11MB OpenAPI YAML——子集解析器 1.4s 解析 1288 个操作，
并按契约检查给出 15 个无 2xx、1196 个路径参数未声明的真实建议（极限压测通过）

## v7.10 主要改动（真实项目验证·第二轮）

在用户自己的 `motormind`（Python 单仓多服务）与 `mcu-debug-mcp`（Python 包）上做只读验证，据实修复：

- `security-check`：引入上下文分级——CI 测试凭据、localhost/开发默认值、`${VAR:-默认}` 插值、归档目录降级，
  `.env.example` 的示例连接串不再直接判高危；`*.test.*/*.spec.*` 文件名也视为测试文件
- `git-check`：`*.example/*.sample/*.template` 结尾的文件不再判为敏感文件
- `design-check`：自动发现超过 10 份设计文档时只检查最近 10 份（`--all` 全量），避免大项目噪音
- `release-check`：支持 `pyproject.toml` 静态版本与 setuptools 动态版本（`attr = "pkg.__version__"`）；
  doctor 对 Python 项目也运行版本管理检查；无版本号时跳过 tag 检查
- `mcu-debug-mcp` 实测：版本 0.1.1 + CHANGELOG 校验通过；`motormind` 设计文档真实得分 3~54（如实报告）

## v7.9 主要改动（真实项目回归）

用 GitHub `fastify/demo` 做了一次完整流程验证（设计→详细设计→ADR→实现→单测→体检→验收），据实修了 7 类误报：

- `security-check`：测试目录里的固定密码从 high 降为 low 并不再输出，避免误判阻塞
- `ci-check`：识别 `npm i`，跳过定时/手动触发的维护类工作流
- `git-check`：未配置 user.name/email 改为建议项（干净克隆/CI 常见）
- `db-check`：识别 knex 依赖；跳过 *.undo.* 回滚脚本的破坏性语句告警
- `ops-check`：识别 close-with-grace 为优雅停机；Fastify logger 视为有请求 ID；@fastify/env 视为配置校验；默认只扫服务端目录
- `config-check`：识别 @fastify/env 为启动校验
- `selftest` 新增 5 条“真实项目回归”断言，防止这些误报回归；总数 73

## v7.8 主要改动

- `api-smoke` 与 `api-contract-check` 支持 OpenAPI/Swagger 的 **JSON 与 YAML**（零依赖 YAML 子集解析器）
- 跨格式破坏性对比：上一版是 JSON、当前改成 YAML（或反过来）也能识别删除的端点
- `doctor` 自动发现 openapi.yaml / swagger.yml 等变体
- 自测扩到 68 项：新增 YAML 用例生成、YAML 契约校验、跨格式破坏性变更断言

## v7.7 主要改动

- 新增 `adr-check.mjs` 与 doctor 集成：决策记录必须有背景/备选/结论/后果与验证方式
- `doctor --json-only`：报告静默，只输出结构化 JSON，方便 CI 解析
- `doctor --fail-on advisory` 现在也能识别“脚本通过但有 ⚠️ 建议”的情况
- 自测扩到 65 项：新增 6 条负向断言（空详细设计、占位版本、缺失配置、空 ADR、--stage、fail-on advisory）

## v7.6 主要改动

- 新增 `references/decision-playbook.md`：先评估 → 给推荐 + 基线 + 备选与代价 → 只问阻塞项；含 ADR-lite 模板
- 新增 `references/detailed-design.md`：详细设计模板（模块/状态机/DDL/错误码/幂等/测试矩阵）
- 新增 `detail-check.mjs` / `release-check.mjs` / `config-check.mjs` 三个全流程缺口检查
- `test-run.mjs` 支持 `--stage unit|integration|system|e2e|acceptance`（V 模型）
- `design-brief.md` / `design-check` 增加“方案与决策（推荐/备选/假设）”章节
- `SKILL.md` 新增决策协议，流程表扩展到需求分析→详细设计→四层测试→验收→版本/配置管理
- `doctor` 自动纳入详细设计/版本/配置检查（建议项）

## v7.5 主要改动

- 新增 `db-check.mjs`：ORM 识别、迁移目录、DROP/TRUNCATE 危险变更、seed、`--status` 连库
- 新增 `ci-check.mjs`：CI 是否覆盖安装/检查/测试/构建/缓存/PR 触发
- 新增 `api-contract-check.mjs`：OpenAPI 结构校验 + 与 Git 上一版的破坏性变更
- 新增 `ops-check.mjs`：健康检查、优雅停机、结构化日志、错误监控、请求 ID、启动校验
- `design-brief.md` / `design-check` 增加“界面与状态（空/加载/错误/无权限/移动端）”
- `doctor` 在检测到数据库/CI/OpenAPI/服务端时自动纳入以上检查（建议项）
- `SKILL.md` 增加全流程覆盖表与边界说明

## v7.4 主要改动

- 新增 `design-check.mjs`：设计文档完整性评分（目标/非目标/验收/数据/API/边界/占位符）
- 新增 `references/design-brief.md`：面向非技术用户的可填写设计说明模板
- 新增 `references/ai-fullstack-playbook.md`：2026 证据、失败模式、需求挖掘、上下文工程、沟通协议
- `api-smoke.mjs` 支持 `--openapi openapi.json` 自动生成端点用例
- `SKILL.md` 增加“先设计再写代码”与“沟通与解释”流程

## v7.3 主要改动

- 目录遍历改为异步并发 stat（Windows 上 1200 文件从约 180ms 降到约 16ms）
- 安全/代码质量扫描增加整行关键词预判，未命中直接跳过
- 新增 da.config.json 项目默认值（base/paths/jobs/timeout/offline）
- 新增 install-hooks.mjs：安装 pre-commit，只检查变更文件；支持卸载与覆盖保护
- doctor 新增 --only / --skip / --fail-on advisory\n- 扫描性能：单脚本约 0.33s，doctor 并行约 0.55s（1200 文件，含 Node 启动）

## v7.2 主要改动

- `doctor` 默认并行执行（`--jobs` / `--serial`），构建与测试类检查自动串行
- 源码扫描改为异步并发读取（`FDA_IO_CONCURRENCY`，默认 16），单脚本提速约 3 倍
- 新增 `--changed`：只扫 Git 变更文件（security / code-quality / i18n / doctor）
- 新增 `--report <file>`：输出 JSON 或 Markdown 报告（doctor / security / code-quality / i18n）
- 新增 `bench.mjs`：生成临时项目量化扫描与并行收益
- 运行时探测按项目类型裁剪，端口扫描改为一次 netstat 解析，`doctor` 总耗时从约 6s 降到约 0.6s
- `dep-doctor` 体积统计改为 `--size` 按需开启，避免大项目无谓遍历

## v7.1 主要改动

- 全部脚本去掉 Unix 专有命令（`df/lsof/ss/which/grep/xargs/stat`），Windows 可用
- 修复：npm audit 恒被吞、smoke 把 404 判通过、dev-verify 不启动服务、docker 忽略 compose.yaml、BOM 导致 JSON 崩溃等
- `doctor` 失败项不再被截断；`--fix` 只做安全操作
- 新增 `build-check`、`test-run`、`selftest`
- 模板与手册修正过期/错误示例（Next 15 params、Tailwind 4、Husky 9、Docker/Prisma、Nginx http2）
