# 全栈开发助手（fullstack-dev-assistant）· 安装说明

## 一、定位与边界

一句话接手 Web、AI 应用、微信小程序、管理后台与官网开发：从环境诊断、依赖健康、安全扫描、性能基线到冒烟测试与一键全量体检，每一步都有可验证产出。

**不代劳的部分**：

- 不擅自 commit、push、PR、生产部署或任何外部系统写操作——这些必须单独取得确认；
- 不做微服务拆分、Kubernetes、原生移动端、区块链等超出快速交付范围的架构决策，遇到即明确转介；
- 不编造依赖版本号；不把自测冒充独立 E2E 验收；E2E 跑不起来不假装通过；
- 所有脚本只做本地检查与建议，代码质量/SEO/可访问性/i18n 等扫描结果需人工复核，未验证项已在各脚本输出中标注。

## 二、安装

WorkBuddy / Trae CN：把整个 `fullstack-dev-assistant/` 目录复制到技能目录（用户级 `~/.workbuddy/skills/` 或项目级 `<workspace>/.workbuddy/skills/`），重启会话即可按描述触发。

环境要求：Node.js 18+（实测 v22.22.2）。全部脚本零第三方依赖，直接 `node` 运行。

## 三、快速开始与环境配置

环境要求：Node.js >= 18（无需 npm install / pnpm install，脚本零第三方依赖）。如需安装依赖，按各目标项目的包管理器执行即可。

启动命令：`node scripts/doctor.mjs`（一键体检）；被检查的服务通常监听 `localhost:3000`，也可用 `PORT` 环境变量指定。

环境变量：脚本自身不需要配置；对目标项目执行检查时，读取其 `.env` / `.env.example` 中的端口与 API Key 配置（敏感值由 `scripts/env-template.mjs` 自动清空）。

部署说明：本技能是本地开发工具，不涉及 Dockerfile 部署；其检查能力覆盖目标项目的 Docker Compose 配置。

技术栈：Node.js / TypeScript / React / Vue / FastAPI / Python / Go / PostgreSQL / Redis 等，详见 `references/tech-stack-playbook.md`。

## 四、能力表

| 脚本 | 解决什么问题 | 执行时机 |
|---|---|---|
| `scripts/init-project.mjs` | 新项目标准化初始化：.gitignore/.dockerignore/.editorconfig/VSCode 配置 | 新项目开始 |
| `scripts/env-doctor.mjs` | 环境诊断：运行时版本、`engines.node`、锁文件、依赖状态、磁盘/内存（纯 Node，不依赖 df）、Git 状态 | 开发前 |
| `scripts/dep-doctor.mjs` | 依赖健康度：废弃包、锁文件冲突、npm audit、同名多版本依赖；高危漏洞 exit 1 | 安装依赖后 |
| `scripts/dev-verify.mjs` | 基础验证：默认只做依赖检查；`--build` 构建/类型检查/Lint，`--serve` 启动服务并探测端口 | 实现完成后 |
| `scripts/smoke-test.mjs` / `scripts/api-smoke.mjs` | API 冒烟：2xx/3xx 核对（404 判失败）、批量端点、认证（token 不进日志） | 服务启动后 |
| `scripts/security-check.mjs` | 硬编码密钥（含 YAML/INI 未加引号值、云厂商/常见 token 前缀）、`.env` 系列、CORS、依赖漏洞扫描 | 交付前 |
| `scripts/perf-check.mjs` / `scripts/bundle-analyze.mjs` | 响应时间（不可达标未验证）、大依赖、实测 dist/ 产物体积与 source map 泄漏 | 交付前 |
| `scripts/ai-app-check.mjs` | LLM SDK/向量库识别、`.env.example` 模板残留真实值、`.env` 是否被 Git 跟踪 | AI 应用交付前 |
| `scripts/wechat-miniapp-doctor.mjs` | 小程序页面入口、`requiredPrivateInfos` 隐私接口声明、分包、主包体积（不算 node_modules） | 小程序开发时 |
| `scripts/seo-check.mjs` / `scripts/accessibility-check.mjs` / `scripts/i18n-check.mjs` | SEO（meta 属性顺序无关）、WCAG（本地 HTML + 在线页）、硬编码中文扫描 | 官网/多语言项目 |
| `scripts/git-check.mjs` / `scripts/code-quality.mjs` / `scripts/docker-check.mjs` / `scripts/readme-check.mjs` | Git 规范、代码质量（行号准确）、Docker 配置检查（含 compose.yaml）、README 完整性（必改项缺失 exit 1） | 交付前 |
| `scripts/lint-check.mjs` | 编码标准化：BOM、CRLF、TAB、尾随空白、行长两档、松散相等、JSON 格式；`--fix` 只修无损项并剔除已修项 | 交付前 |
| `scripts/test-quality-check.mjs` | 测试质量：`.only` 残留、零断言、固定 sleep、空 catch、弱断言、`echo`/`--passWithNoTests` 假测试脚本；覆盖缺口（没有测试文件直接引用的源码模块，建议项） | 写测试后 |
| `scripts/bundle-leak-check.mjs` | 产物泄漏：产物里的高置信密钥、随产物发布的 source map、被打包的 `.env`、未替换的 `process.env`、写死的内网地址 | 构建后、交付前 |
| `scripts/error-triage.mjs` | 报错定位：107 条规则把日志归并成几种问题，给出首次出现行号、根因、修法与命令；失败结果行与原因行分开，未收录的错误照样列出，输出里的密钥打码 | 安装、构建、启动失败时 |
| `scripts/style-check.mjs` | 文风：营销腔、模板收尾、破折号密度、装饰 emoji、占位符残留（只对本技能自有文档强制） | 改文档后 |
| `scripts/port-check.mjs` / `scripts/lighthouse-basic.mjs` / `scripts/cross-browser-check.mjs` / `scripts/env-template.mjs` | 端口占用、离线性能审计、浏览器兼容、env 模板生成（泄漏自检不过拒写） | 按需 |
| `scripts/doctor.mjs` | **全量体检入口**：自动探测并调度全部适用检查，结果四态（通过/失败/未验证/不适用）；`--only=` 选跑、`--fix` 自动修复、`--json` 机读报告；默认不构建、不启动服务、不写文件 | 交付前一键执行 |
| `scripts/_lib.mjs` | 共享库：报告与退出码三态（0 通过 / 1 必改 / 2 未验证）、目录遍历、HTTP、端口、Git、JSON 输出 | 被各脚本引用 |
| `scripts/_port-parse.mjs` | 端口表解析纯函数（netstat / lsof / ss / ps / tasklist），用真实输出样本可测 | 被 `_lib` 与 port-check 引用 |
| `scripts/adr-check.mjs` / `scripts/design-check.mjs` / `scripts/detail-check.mjs` | 决策记录、设计说明、详细设计评分（背景/备选/验收/边界/状态/DDL/错误码） | 中高风险需求动手前 |
| `scripts/api-contract-check.mjs` / `scripts/db-check.mjs` / `scripts/ci-check.mjs` / `scripts/ops-check.mjs` | OpenAPI 破裂变更、迁移与危险 DDL、CI 覆盖度、健康检查与优雅停机 | 接口/数据层/流水线 |
| `scripts/build-check.mjs` / `scripts/test-run.mjs` / `scripts/config-check.mjs` / `scripts/release-check.mjs` / `scripts/install-hooks.mjs` | 构建与产物泄密、分阶段测试、配置分层与密钥、版本与 CHANGELOG、pre-commit 安装 | 交付前 |
| `scripts/deliver.mjs` | 一句话接手：体检→分诊→低风险修复→验收，终止四态 SHIPPED / PARTIAL / BLOCKED / NEEDS_INFO | 交付编排 |
| `scripts/selftest.mjs` / `scripts/bench.mjs` | 行为自测（216 条断言，含输出经济性三条、编码与文风闸门自证 16 条、测试质量与产物泄漏自证 9 条、报错定位与覆盖缺口自证 21 条、注册表与介绍计数自证 4 条、2.0.40 registry/基线/非 Node 自证 16 条、2.0.48 钩子默认只预览自证 2 条）与扫描性能基准 | 改脚本后必跑 |
| `tests/mutation_test.mjs` | 169 项变异测试：证明检查真能抓错（含 54 项源码变异；源码变异改的是临时副本，真实源码不动） | 改脚本后必跑 |
| `tests/lockfile-real.mjs` | 真实锁文件验证：真跑 yarn 1.x / berry / bun 生成锁文件，再核对解析结果（需网络与工具） | 改锁文件解析后必跑 |

22 篇 `references/` 手册（`INDEX.md` 为导航）覆盖技术栈配置、安全/性能/调试/部署手册、生产级代码模板、AI 模板、测试指南、可观测性、错误速查、踩坑大全、Git 工作流与交付闭环。

## 五、复核命令

在技能目录（含 SKILL.md 的目录）执行：

```bash
# 1. 全部脚本语法体检
for f in scripts/*.mjs; do node --check "$f" || exit 1; done

# 2. 一键全量体检（真实输出见下节）
node scripts/doctor.mjs

# 3. 单项复核示例
node scripts/env-doctor.mjs
node scripts/security-check.mjs
node scripts/readme-check.mjs

# 4. 变异测试（改脚本后必跑；159 项，exit 0 为全绿）
node tests/mutation_test.mjs

# 5. 真实项目回归（需 git 与网络；11 个真实开源仓库 / 8 种技术栈，结论漂移即 exit 1）
node tests/realworld-regression.mjs                            # 首次自动 clone 到系统临时目录
node tests/realworld-regression.mjs --only vuejs-create-vue    # 改脚本后单项目快验
```

包内引用核对：SKILL.md 提到的 `scripts/*.mjs` 与 `references/*.md` 共 37 个文件，全部真实存在。

## 六、真实输出样例

以下为 2026-12-09 对两个真实开源仓库执行的实际输出（本机路径已脱敏为占位符，除省略处外均为原文）。

### 6.1 正常项目：expressjs/express（Node 库）

`node scripts/doctor.mjs` 的汇总段：

```
汇总
  [源码扫描]
    有建议  安全扫描         0.6s  (1 条建议)
    有建议  代码质量         0.6s  (3 条建议)
    有建议  CI/CD        0.2s  (8 条建议)
    建议  配置管理         0.5s  (2 条建议)
  [文档与仓库]
    有建议  Git 规范       1.0s  (5 条建议)
    有建议  README 完整性   0.2s  (6 条建议)
    有建议  版本管理         0.6s  (4 条建议)
  [环境与依赖]
    有建议  环境诊断         0.7s  (2 条建议)
    有建议  依赖健康度        0.1s  (1 条建议)
  不适用 16 项: Docker 配置、设计文档、数据迁移、API 契约、可运维性、详细设计、决策记录、微信小程序、AI 应用、国际化、构建检查、测试执行、冒烟测试、性能基线、SEO 检查、可访问性（前置条件不满足，未检查）

通过 8/9　阻塞 0　建议 9　总耗时 4.5s
```

判读：9 项里 8 项通过、**阻塞 0**。9 条建议都是「可以更好」而非「坏了」——库项目没有 `.env.example` 属于可接受，不会被升成阻塞。

### 6.2 能抓出真问题：vercel/commerce（pnpm 项目）

`node scripts/dep-doctor.mjs` 的原文：

```
锁文件
✅ 锁文件: pnpm-lock.yaml

运行时约束
⚠️ package.json 未声明 engines.node，协作时容易出现 Node 版本不一致

安全漏洞
❌ 发现 10 个高危漏洞（Critical: 0 / High: 10 / Moderate: 5 / Low: 0）
   修复：pnpm audit fix（先看 npm audit 详情，避免破坏性升级）

✅ 通过 2   ⚠️ 建议 1   ❌ 问题 1
```

判读：10 高危 + 5 中危来自 registry 的真实返回，不是误报。这条能查到的前提是**按 `pnpm-lock.yaml` 选 `pnpm audit`**——旧版固定调 `npm audit`，对 pnpm 项目只会回「requires an existing lockfile」，然后把「查不到」记成「未验证」。

### 6.3 技能自身（干净解压副本）

```
通过 3/3　阻塞 0　建议 1　总耗时 0.6s
⚠️ 无阻塞项，建议项按需处理。
```

### 6.4 交付闭环

`node scripts/deliver.mjs` 在一个全绿项目上的实测结尾：

```
[2/4] 🩺 体检：运行 doctor 全量调度
  体检结果: 3/3 通过，必改失败 0，建议失败 0，建议项 1，必改未验证 0

[3/4] 🩹 分诊与低风险修复

[4/4] ✅ 验收：重跑对比
  验收结果: 3/3 通过，必改 0

🎉 SHIPPED: 全绿，可交付
```

**未验证不会被当成通过**：把 npm 换成返回错误的假命令后，同一项目输出 `BLOCKED: 必改项 依赖健康度、安全扫描 未能验证，不能视为通过`，退出码 1。

### 6.5 真实项目回归基线（2.0.1 新增）

`tests/realworld-regression.mjs` 拿 11 个真实开源仓库（8 种技术栈）当基线，锁「项目类型 / 阻塞项名称集合 / 必改未验证数」三项结论；上游 commit 变了只提示、不判失败。2026-12-09 实测输出：

```
真实项目回归 · 11 个项目 · 缓存 <目录>

✅ fastify-demo  阻塞 0 · 未验证 0 · exit 0
✅ vercel-commerce  阻塞 1 · 未验证 0 · exit 1
✅ expressjs-express  阻塞 0 · 未验证 0 · exit 0
✅ pallets-flask  阻塞 0 · 未验证 0 · exit 0
✅ fastapi-template  阻塞 0 · 未验证 1 · exit 2
✅ gin-gonic-gin  阻塞 0 · 未验证 0 · exit 0
✅ tokio-rs-axum  阻塞 0 · 未验证 0 · exit 0
✅ spring-petclinic  阻塞 0 · 未验证 0 · exit 0
✅ nextjs-starter-blog  阻塞 0 · 未验证 1 · exit 2
✅ miniprogram-demo  阻塞 0 · 未验证 0 · exit 0
✅ vue-vben-admin  阻塞 0 · 未验证 1 · exit 2

合计：一致 11 / 漂移 0 / 跳过 0
```

为什么值得单列：拿旧代码做变异（把 `looksLikeLibrary` 的 `bin/files` 判据去掉）→ create-vue 类项目立刻出现「阻塞项 [] → [README 完整性]」漂移；把 pnpm 锁文件识别改回不存在 → commerce 从「阻塞 1」变成「阻塞 0、exit 0」，正是上一版把「查不到」当「很干净」的假通过；把 `test_` 占位值识别去掉 → fastify-demo 从「阻塞 0」变回「安全扫描阻塞」。三次变异均做红绿双向验证，还原后 md5 一致。

`未验证 1 / exit 2` 不是失败，是**证据缺失时如实说不知道**：这三个项目用的包管理器本机没装（bun 等），依赖漏洞查不到就记未验证，不假装干净。

## 七、版本记录

> 说明：8.x 为内部迭代编号（未上架）。首次对外发布统一收敛为 **2.0.1**，下表 8.x 行只保留真实迭代轨迹。

| 版本 | 日期 | 变更 |
|---|---|---|
| 2.0.1 | 2026-12-09 | **首次上架版本**（内部迭代号 8.4.0 收敛而来）。三块改动：**一、上架 frontmatter**：补 `summary`（70 字 / 汉字 62）与 `description_zh`（85 字 / 汉字 75），两字段同落平台能力介绍自动带出的 60–100 字窗口、`examples_zh` / `examples_en` 各 3 条（中文 18/17/15 字、英文 51/51/47 字符），文案按「精通…擅长…交付…」的专家履历口径重写、不复述产品名、`agent_created: true`、`license: MIT`；八件套含 `display_name_en` 齐备，真 YAML 解析通过。**二、真实项目回归基线**：新增 `tests/realworld-baseline.json` + `tests/realworld-regression.mjs`，把 11 个真实仓库（8 种技术栈）的结论固化成可回归的期望值（项目类型 / 阻塞项名称 / 必改未验证数），支持 `--only` 单项目快验、`--refresh` 重拉上游、`--update` 重记基线；上一版这 4 个项目只跑过一次，改完脚本没有对照。**三、依赖审计冷启动超时**：`pnpm audit` 首次要拉审计库，超过旧的 60s 内部超时会被记「未验证」，而同一项目复跑 10.5s 就报出 10 high —— 同一输入两种结论；默认提到 240s，并把「超时」与「无网络」拆成两条可读原因。**四、误报清零**：11 个项目首跑 5 个阻塞，查出 4 个是误报——占位值 `test_password` 被判真实凭据、已识别为默认值模板的 `.env` 仍判「敏感文件被跟踪」、微信示例合集被按「提审必拒」判死；修完只剩 commerce 的依赖漏洞 1 个真阻塞。**五、`debug-playbook` 扩写**：81 行 → 340 行，14 个场景按「判据→命令→根因→下一步」重写，新增内存泄漏 / CPU 火焰图 / 并发竞态 / 慢接口分段计时 / 跨服务超时五节。实测 selftest 102/102、mutation 109/109、真实项目回归 11/11 一致；三个变异（库类判据回退、pnpm 识别回退、`test_` 占位识别回退）均被拦，还原后 md5 一致。**六、依赖审计三层兜底 + 缓存**：11 个真实仓库里有 3 个永远停在「未验证」，原因都不是项目问题——yarn 未装、bun 未装、pnpm 配了 npmmirror 而镜像不实现 `/-/npm/v1/security/advisories/bulk`（`ERR_PNPM_AUDIT_ENDPOINT_NOT_EXISTS`）。现在的链路：镜像端点缺失 → 换官方源重试（用 `--registry` 参数，实测 `npm_config_registry` 环境变量对 pnpm 无效）；包管理器缺失 → 解析锁文件（`yarn.lock` 按块、`bun.lock` 按 JSONC）查 OSV；计数口径按「受影响包」并取最严重级别，与 `npm audit` 的 `metadata.vulnerabilities` 对齐（同项目对照：npm 报 10、OSV 报 10，分级差 1 条）。未验证 3 项 → 0 项，换来三个真结论：fastapi-template 8 high、nextjs-starter-blog 25 high、vben-admin 75 high。同时加锁文件级审计缓存（key = 锁文件内容 + 包管理器 + `_lib.mjs` 自身 md5，TTL 24h，只缓存「查到了结论」的结果），commerce 实测 14.2s → 0.16s。测试侧修了两处自身问题：变异用例共用 fixture 导致缓存串味（每个用例改用独立缓存目录）、源码变异在 CRLF 检出上匹配不到（行尾归一化后匹配，写回还原原行尾）。 |
| 8.4.0 | 2026-12-09 | 真实项目验收版：clone 4 个真实开源项目（vercel/commerce、express、flask、create-vue）全流程跑，初测 8 个阻塞项里 **7 个是误报**。**一、readme-check 简介判据在 CRLF 上 100% 失效**：旧正则带 `m` 标志，`$` 匹配任意行尾而 `\r` 本身是行终止符，非贪婪 `[\s\S]*?` 取 0 长度返回空串 → 所有 Windows 检出（core.autocrlf=true）的 README 都判「缺简介」，Vercel 官方 README 中招；flask 靠 Overview 关键词兜底才「通过」。**二、dep-doctor 对 pnpm/yarn 永远未验证**：检测到 pnpm-lock.yaml 却调 npm audit，npm 回 requires an existing lockfile，被当成未验证并吐出英文原文；修好后同一项目立刻报出 15 个真实漏洞（10 high）。改为按锁文件选 pnpm/yarn/bun/npm 各自 audit，yarn 1 的 NDJSON 单独解析。**三、mask 把代码脱敏**：`dangerouslySetInnerHTML` 显示成 `dang***ML`、`eval(` 变 `***` → 只脱敏引号内的值，标识符与结构原样保留。**四、硬编码密码误报**：`password = request.form["password"]` 是读表单不是写死，flask 教程代码被判 2 条高危 → 源码文件右值必须是引号字符串才命中。**五、漏洞被报两次**：dep-doctor 与 security-check 各报一次各自阻塞 → 依赖漏洞归 dep-doctor 单一负责。**六、其余四条**：config-check 要求填平台注入变量（VERCEL_*）、env-doctor 把 5432 端口占用当问题（数据库在跑是好事）、create-vue 这类 npm 包没被识别为库、express 用 picture logo 无文字标题（文案改点明代价）。**七、结构**：新增 `_registry.mjs` 脚本身份单一事实源（selftest 双向校验，加它当天就抓到 env-doctor 漏登记）、新增 `list.mjs` 按组列脚本、doctor 汇总按组显示、**SKILL.md 350 行/24.7KB → 99 行/8.4KB**（脚本表迁 scripts-index.md、手册索引迁 INDEX.md）、security-check 降级为「敏感信息粗筛」并列明 5 类必然漏报场景。实测 selftest 97/97、mutation 106/106（新增 3 条均做红绿双向验证 md5 一致）、4 个真实项目误报 0、自检 doctor 0 阻塞、deliver SHIPPED。 |
| 8.3.0 | 2026-12-09 | 补能力缺口 + 治 SPA 空壳假绿灯。**一、`perf-check` 补首屏资源预算**（原来只测接口耗时与产物体积，说不出「打开首页要下载多少」）：抓首页 HTML 解析 `<script src>` 与 `<link rel=stylesheet>`，逐个取服务端压缩后的**真实传输字节**；初始 JS > 200KB(gzip) 建议、> 400KB 失败，初始 CSS > 100KB 建议，单文件 > 200KB 点名；列阻塞首屏的关键资源（`<head>` 内无 `async`/`defer` 的 script、非 `media=print` 的 stylesheet）；报 DOM 节点数（> 1500 报警）、首页 HTML 自身体积、字体 `preload` 缺失；服务不可达时整节跳过并记「未验证」，不报「通过」。**明确不编造 LCP/TBT**——这两个必须真实浏览器，输出里写明。**二、补全包内 skill 的 frontmatter 8 字段**：`packages/verify.py` 对专家包内嵌 skill 校验 `name/display_name/display_name_en/description/description_zh/description_en/version/author`，本 skill 原只有 3 项，补齐后 `description_zh` 180 字、`description_en` 523 字符（上限 300/600），YAML 可解析。**三、SPA 空壳两类假结论**：`seo-check` 对空壳原先列 11 条独立缺失，看不出同源 → 先识别空壳（body 可见文本 < 100 字 + 存在 `id=root/app/__next/__nuxt/main` 的空容器），归因为「未做 SSR/预渲染」，并把该建议改成只在空壳时出现；`accessibility-check` 对空壳会得到一串「没有图片缺 alt」式假通过（那是没东西可查，不是查过没问题）→ 空壳整体跳过，结论记「未验证」（exit 2）并提示跑真实浏览器或先预渲染。**四、readme 目录结构判据改按证据判**：原来只认「目录结构/Directory/Project Structure」字样，本 skill 自己的 README 写「## 结构」并画了目录树却被判缺失；现在同时接受 `├──`/`└──` 树状符号。**五、文档测试条数自动校验**：`selftest` 比对安装说明声明的断言数与实际通过数，`mutation_test` 比对项数，漂移即失败（前几轮 86→93→94、79→80→97→101 全靠人工跟，必然漏）。实测 selftest 95/95、mutation 103/103（新增 5 条，均做过改回旧代码必红的双向验证）、doctor 0 阻塞、security 0 高危、deliver SHIPPED。 |
| 8.2.0 | 2026-12-09 | 契约一致性版：对 40 个脚本批量压「空目录 / 不存在目录 / 非法数值 / 参数缺值 / 参数拼错」五种输入，修出四类问题。**参数崩栈 7 处**：非法 `--timeout`（`NaN` 进 `ClientRequest` → `ERR_OUT_OF_RANGE` 崩栈，`api-smoke`/`smoke-test` 中招；库层兜底 + 脚本层 exit 2）、`--file`/`--spec`/`--openapi` 缺值（解析成 `true` → `path.resolve` TypeError，`design`/`detail`/`adr`/`api-contract`/`api-smoke` 五个脚本全崩；新增 `valueFlag()` 统一 exit 2）、`--report` 缺值（`writeReport(true)` 崩）。**参数拼错静默忽略**：`--jsn` 少个字母，`--json` 不生效但脚本照跑并判「通过」，CI 拿到人读日志却看不到原因 → `_lib` 启动时静态提取该脚本声明的全部 flag，只对编辑距离 ≤2 的近似拼写 exit 2 并提示正确写法（不误伤 `doctor` 转发的 `--base`/`--port`/`--changed`）；`deliver` 不走 `_lib`，自带同规则。**`--json` 的 exitCode 缺失或不符**：`jsonOut()` 在 `done()` 前打印，退出码未定，11 个脚本的 JSON 没有 `exitCode` → 统一推迟到进程 exit 事件输出并注入真实值；顺带修 `env-template`「JSON 说 1、实际退 2」（`done()` 算 1 后又 `process.exit(2)`）与 `deliver` 顶层缺 `exitCode`/`ok`。实测 34 个脚本 100% 一致。**JSON 被污染 1 处**：`bundle-analyze --json` 前面 `console.log` 打 vite/webpack 片段致无法解析 → 改 `r.note()`。**security 空目录假绿灯**：0 文件仍打「✅ 未发现硬编码密钥」→ 改「不适用」并明说没检查。实测 selftest 94/94、mutation 97/97（新增 14 条，全部做过改回旧代码必红的双向验证）、自检 doctor 0 阻塞、自检 security 0 高危、40 脚本 `--help` 全可用。 |
| 8.1.0 | 2026-12-09 | 把「文档承诺」变成「代码事实」。**文档承诺未兑现 4 项**：`--json` 号称全库通用但 19/39 脚本不支持（改为 `done()` 兜底输出统一 schema：`title/exitCode/counts/failed/warned/records`，显式输出过的不重复）；`deliver --json` 是人读日志+`---JSON---`+JSON 混排（改为纯 JSON）；`--help` 全库不可用（`readme-check --help` 被当目录参数、`selftest --help` 直接跑全量自测两分钟）→ `_lib` 统一拦截回显文件头用法；`--no-emoji` 只换图标，标题里的 emoji 照旧。**假绿灯/假红灯 6 项**：`bench` 静默忽略位置参数（看着像测指定项目，实际测自造样本）→ exit 2 拒绝；`smoke-test` 地址非法返回 1（应为 2）；0 文件仍判通过（`code-quality` 打 7 个 ✅、`i18n`/`cross-browser` 报“未发现”、`seo` 明写“未做检查”却 exit 0）→ 统一“不适用”；`readme-check` 用“全文>100 字符”代理“有没有简介”，把合格 README 判必改 → 改看 H1 与首个 H2 之间 ≥8 字正文；`build-check`/`lighthouse-basic` 真跑子进程却没传 `cwd`，会在调用者目录构建（假红灯 + 污染别的项目）。**死参数 5 项**：`adr`/`detail`/`ops`/`config`/`release` 的 `--strict` 全部无效（先写 `process.exitCode` 再调 `done()`，被三态重算覆盖）→ 改走 `exitWhen`，并加静态自测禁止该写法。**启动期崩溃 1 项（最严重）**：目标 `package.json` 语法错误时 Node 在加载脚本前就抛 `Invalid package config`，`doctor`/`deliver` 全部崩栈 → 父进程 `cwd` 放 skill 目录 + `FDA_TARGET_DIR` 传目标（实测同一坏项目从「输出堆栈」变为「7 项检查 3 个阻塞」）。实测 selftest 93/93、mutation 80/80；真实项目 PARTIAL、skill 自身 SHIPPED、空目录 NEEDS_INFO、坏 package.json BLOCKED。 |
| 8.0.0 | 2026-12-09 | 架构合并版（两条线合成一份，不再并行维护）：以 40 脚本的能力线为主体，把另一条线的工程骨架并回来。**已并入**：退出码三态（`_lib.done` 增 `toolError`，`--strict` 用 `exitWhen` 不再是死参数）、`deliver.mjs` 交付闭环（改为直接解析 `doctor --json` 纯 JSON，失败 fail-closed 判 BLOCKED）、`tests/mutation_test.mjs` 变异测试、`_port-parse.mjs` 接入 `_lib.listeningPorts`（解析层可单测）、`env-template` 安全重写（CRLF/export/跨行值全部清空 + 写盘前泄漏自检 + 不覆盖已有模板）、`port-check --kill` 安全护栏（无显式端口拒绝执行，避免误杀 5432/6379）、`--json` 纯输出、`targetDir` 位置参数目录（不存在的路径直接 exit 2，不回落 cwd）。**修掉的明确缺陷**：安全规则前置词按数组下标绑定导致新规则永久失效（阿里云 LTAI 全部漏报）、`looksLikePlaceholder` 被误用于变量名使 `.env` 真实值全判占位、YAML 无引号密码漏报、腾讯云 SecretId 缺失、`.env.example` 残留真实值未拦、`.sh` 等部署脚本未扫、`killPid` 因 taskkill `/T` 子进程报错被误判失败。**合并后第二轮（拿变异测试当验收标准，39 条失败逐条归因）**：真缺陷 24 处已改脚本——`targetDir` 对相对目录名静默回落 cwd、`doctor` 把“不适用”算成“未验证”阻塞交付（新增 `na` 第三态）、`doctor` 必改未验证时退出码应为 2、`doctor --with-server` 不传端口导致服务类检查全连默认 3000、`smoke-test --port` 死参数且 `--json` 无输出、`api-smoke --token` 无值崩栈、`dev-verify` 在 cwd 而不是目标目录构建且默认模式有副作用、`docker-check` 未分层 COPY 打勾、`security-check` 占位连接串误报高危（且 scheme 里的 postgres 会把真密码压成建议）、`npm audit` 返回 error 被当零漏洞、`dep-doctor` 从不失败、`readme-check` 不分“没标题/没说明”、`wechat` 主包体积含 node_modules + 结论自相矛盾 + 无隐私接口校验、`bundle-analyze` 退出码/Vue 片段、`ai-app-check` 不查模板残留真实值、`port-check` 非法端口静默改查默认列表、`perf/smoke/api-smoke` 不可达退出码不统一、`a11y` 漏扫项目根 HTML、`git-check` 敏感词文件名处理、`r.check()` 单文案导致“⚠️ 配置了 HEALTHCHECK”式自我否定（新增 `r.assert`）；契约变更 5 处只改断言并注明理由（`--json` 纯 JSON、`code-quality` JSON schema、`doctor` 字段名、a11y lang 文案、seo 从“崩溃”升级为“回退本地 HTML 真检查”）。自身净度：假密钥改为运行时拼接，对自己扫描 0 高危。实测 selftest 86/86、mutation 79/79、自检 doctor 0 阻塞 + deliver SHIPPED、真实项目 `doctor --with-server --port 4321` 12/13 通过 0 阻塞。 |
| 7.6.0 | 2026-12-03 | 必改项可失败版（复查清剿 9 条，逐条实测复现）：**必改项永不失败**——`readme-check` 旧版只有 pass/warn 两个计数，除"文件不存在"外恒 exit 0，而 doctor 把 README 当 required 项，于是一个 20 字空壳 README 也能让 deliver 判 SHIPPED；现分必改（标题/安装/启动/配置/技术栈，缺即 exit 1）与建议两级，并补 `--json`。**假绿灯**——`code-quality`/`lighthouse-basic` 不校验目录，对不存在的目录 walk 出空集、"全部通过"exit 0；`doctor --only` 写错名字输出"通过: 0/0"并 exit 0，现 exit 2 并列出可用项。**参数错被当成项目缺陷**——`doctor --timeout=abc` 经 `Number()` 变 NaN，`execFileSync` 立刻抛错，被 classify 成"必改项: 环境诊断"，用户会去查环境；现校验后 exit 2。**退出码语义**——`smoke-test`/`api-smoke` 全部连不上原来报 1（像接口故障），改为 2（未验证），与 `perf-check` 一致。**没做却打勾**——`docker-check` 的"未单独 COPY package.json"用 ✅ 展示，现改 ⚠️。**扫描面漏**——`security-check` 扩展名只有 js/ts/py/go，`export K=AKIA…` 写在 `deploy.sh` 里结果是"扫描 0 个文件"；补 .sh/.ps1/.bat/.php/.rb/.java/.rs/.cs 等，文件数达上限时提示"其余未检查"并计入未验证，`.env` 被 Git 跟踪直接报高危。**误阻断**——`wechat` 用未压缩体积按 2MB 判 error（微信按压缩后计算），压缩后 800KB 的项目被拦成必须修复；改为 ≥3MB 才判必改、2–3MB 只提示，分包补 root 目录与页面文件校验。**建议片段本身报错**——`bundle-analyze` 对 Vue 项目仍给 `react()` / `react-vendor`，照抄即构建失败，改为按实际依赖生成。`lighthouse` 补 `--strict`；`cross-browser` 措辞改为按配置字符串判断。变异测试 70→79，第八轮 9 条在旧代码上全部失败、还原 md5 一致。 |
| 7.5.1 | 2026-12-03 | POSIX 分支可测化版：`port-check` 的两个解析缺陷用真实命令输出样本复现并修掉——Linux 上非 root 跑 `ss -ltnp` 时别人的进程没有 `pid=`，旧实现要求 pid 与端口同时命中，整条跳过 → 端口被判空闲（假绿灯）；macOS 的 `lsof` 分支用 `:([0-9]+)\b` 取端口，IPv6 的 `n[::1]:5173` 先匹配到 `::1` 的 `:1` → 端口 1。现把解析层抽成 `_port-parse.mjs` 纯函数（不执行命令），用 netstat/lsof/ss/ps/tasklist 真实输出样本做用例，跨平台分支不再依赖"本机恰好是什么系统"；归属不可见的端口记为占用并拒绝 `--kill`，不再当空闲放过。`dev-verify` 补 SIGINT/SIGTERM/SIGHUP 清理（POSIX 下子进程是 detached 进程组，Ctrl+C 时原 `finally` 不执行会留孤儿；现先 SIGTERM 整组、300ms 未退再 SIGKILL）。变异测试 63→70，两处缺陷变异精确命中（67/2 与 68/1）、还原后 md5 一致。 |
| 7.5.0 | 2026-12-03 | 可信结论版（同类问题清剿，34 条新变异用例逐条复现后修）：**凭据泄漏**——`env-template` 在 CRLF / `export` / 缩进 / 多行值下把真实密钥原样抄进 `.env.example`，改为解析修复 + 写盘前泄漏自检（命中拒写 exit 1）+ 已有模板不覆盖；`security-check` 的 `.env` 系列因 `extname` 为空从未被扫描，YAML/INI 未加引号密码、云厂商与常见 token 前缀、内嵌密码连接串全部漏报，已补齐并加占位符过滤；`api-smoke` 不再把 token 前缀打进日志。**假绿灯 / 检查项从未执行**——`dep-doctor` 打印 ❌ 却 exit 0、audit 失败仍说"健康"、"重复依赖检查"下面什么都没查（现读 package-lock 统计同名多版本）；`smoke-test` 404 判 ✅；`perf`/`a11y`/`seo`/`dev-verify` 服务不可达仍"通过"，`dev-verify` 还宣称"服务可以正常启动"却从未启动；`a11y` 收集了 HTML 文件却一条规则没跑；`i18n` 扫描文件数恒为 0；`wechat` 主包体积把 node_modules 算进去、无 tabBar 却打印"tabBar 配置存在"、console.log 按文件而非次数；`doctor` 把退出码 2 一律当必改失败、把必改项"未能验证"当通过（deliver 据此 SHIPPED），现改四态分类，必改项未验证 → doctor exit 2 / deliver BLOCKED；`env-doctor` 磁盘检查在普通 Windows 下静默消失（之前测试全在 Git Bash 下跑把问题盖住了），改纯 Node `statfs`。**崩溃 / 误判**——`--strict`、`--dir=.`、`--token xxx` 被当成 URL 崩栈、https 崩栈、无超时，统一走 `_core.fetchUrl`/`positional`；browserslist 为字符串崩栈；`docker-compose.yaml` 永不匹配、`USER 1000` 误报；README 中文标题 `\w` 不匹配；`code-quality` 块注释后行号错位；`init-project` 生成的 VS Code 配置是非法 JSON；`bundle-analyze` 推荐的配置片段本身是错代码且不做任何实测。**新增能力**：`doctor --build/--serve`（默认"仅检查"不再触发 `npm run build`）、`dev-verify --serve` 启动服务并探测端口后结束进程树、`bundle-analyze` 实测产物体积/source map、`wechat` 的 `requiredPrivateInfos` 隐私接口声明与页面入口文件检查、`env-doctor` 的 `engines.node` 校验、`seo` 的 canonical/robots noindex 检查、`a11y` 对本地 HTML 逐文件跑规则；17 个脚本补 `--json`。变异测试 27→63，红绿双向（新用例在旧代码上 34 条失败）。 |
| 7.4.0 | 2026-12-03 | Windows 可用性版：`port-check` 跨平台重写（旧版在 Windows 整脚本不可用，且端口被占仍 exit 0），`--kill` 须显式指定端口并拒绝杀系统/自身/父进程；17 个脚本统一支持 `[dir]` 位置参数；`npm audit` 改为从 stdout 解析（旧版发现漏洞时因退出码 1 被当失败丢弃，漏洞静默消失）；`git-check` 大文件与敏感文件检查改纯 Node 实现（旧版在 Windows 被 catch 静默跳过），敏感文件改两级判定（凭据文件本体为 error，仅名称含 secret/credential 的为提示），Git 配置缺失不再被静默吞掉；`doctor` 不再向子脚本转发 `--json`、删除重复 Git 条目、`--live` 文档化；"不适用"退出码统一为 2。变异测试 11→27 项，红绿双向验证。 |
| 7.3.0 | 2026-12-03 | 打磨版：doctor --json 输出去噪（不嵌子脚本 stdout，20.5KB→10.2KB，标记 3→1）；security-check 复用 _core.walk/readText + maxFiles/超大/二进制跳过 + 位置参数支持 + --json，跳过 tests/ 变异夹具消除 3 个假高危；变异测试 8→11 项覆盖 security；数字口径统一为 24 可执行脚本+1 共享库；README 输出样例更新为实测 4/4 + SHIPPED。 |
| 7.2.0 | 2026-12-03 | 闭环交付版：新增 deliver.mjs 一句话接手（接手→体检→分诊→低风险修复→验收→四态终止），实测 SHIPPED/PARTIAL/BLOCKED/NEEDS_INFO/fail-closed 五场景；修 doctor JSON 内嵌标记解析陷阱（曾导致假绿灯）；SKILL.md 薄入口化+@路由+证据承诺；13 篇 references 补可复核章节（17 篇全覆盖）。 |
| 7.1.0 | 2026-12-03 | 深度优化：doctor 从只跑 3 项升级为按项目类型调度全部适用检查（21 项，未验证项如实列出）；新建 `_core.mjs` 统一证据四态/退出码 0-1-2/JSON 报告；修 6 个假绿灯脚本（code-quality/docker/a11y/i18n/perf/cross-browser 补门禁）；lighthouse-basic 从纯文案改为零依赖离线审计；补实 3 篇 references 至 40 项 checklist / 可复核性能与安全手册；新增 8 项变异测试并抓出修掉 TODO 逃逸 bug。 |
| 7.0.0 | 2026-12-03 | 导入 ls 源码区并完成规范化：去除 21 处 `/mnt` 沙箱硬编码路径改为包根相对路径；frontmatter 补齐八件套 + license/agent_created/examples/summary，version 由 7.0 升为语义化 7.0.0；补本 README。 |
| 7.0 | 原始包 | 全栈开发助手最终版，23 个工程脚本 + 16 篇参考文档。 |
