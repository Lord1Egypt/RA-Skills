# 脚本索引（46 个可用 + 3 个内部库）

> 从 `SKILL.md` 拆出。SKILL.md 只讲决策路径，完整脚本表、通用参数与性能基线在这里。
> 所有脚本位于技能根目录的 scripts/ 子目录，零第三方依赖，Node 18+ 直接跑，跨平台行为一致。

## 〇、通用参数（所有脚本都认）

| 参数 | 作用 |
|---|---|
| `--json` | 只输出一个 JSON 对象（统一 schema，`exitCode` 与真实退出码一致） |
| `--verbose` | 输出全量：默认折叠的逐项通过结果、静态说明段、建议清单原文。默认精简是为了让 AI 读上下文时不被重复行淹没 |
| `--no-emoji` | 去掉图标，CI 日志更干净 |
| `--no-color` | 关掉 ANSI 颜色（非 TTY 自动生效） |
| `--help` | 用法 + 通用参数 |

**三档输出的分工**：默认档给人看结论、`--json` 给机器读、`--verbose` 排查时看全量。三档的**判据完全一致**，精简只砍重复行，不砍检查项。

## 一、入口级（先跑这三个就够）

| 脚本 | 作用 | 关键参数 |
|---|---|---|
| `doctor.mjs` | 一键体检入口，并行执行、汇总阻塞/建议项；支持基线对比（基线只豁免 `fail`，不豁免「未验证」） | `--full` `--with-server --base <url>` `--changed` `--jobs` `--timeout` `--only` `--skip` `--baseline <json>` `--save-baseline <json>` `--report` `--fix` |
| `env-doctor.mjs` | 运行时、锁文件、磁盘、Git、端口 | `--names` `--json` |
| `deliver.mjs` | 交付闭环：体检 → 归类 → 结论（SHIPPED / PARTIAL / BLOCKED / NEEDS_INFO） | `--no-fix` `--dry-run` `--json` |

## 二、报错诊断类（读日志，不扫源码也不执行命令）

| 脚本 | 作用 | 关键参数 |
|---|---|---|
| `error-triage.mjs` | 报错定位：日志去重归并、按首次出现排序、根因与修法、未收录错误兜底、输出脱敏；`--list-rules` 列出规则表 | `--log <文件>` `--stdin` `--top N` `--all` |

## 三、执行类（真的跑命令，不是文本扫描）

| 脚本 | 作用 | 关键参数 |
|---|---|---|
| `build-check.mjs` | 安装/构建/产物/产物泄密（会执行项目脚本，仅可信项目） | `--install` `--script` |
| `dev-verify.mjs` | 只读检查（默认不执行任何项目脚本、不构建、不启动服务）；按需显式开启，开启后会执行项目脚本，仅可信项目 | `--run-scripts` `--build` `--install` `--serve` `--port` `--script` |
| `test-run.mjs` | 自动识别并执行测试（支持分阶段；会执行项目脚本，仅可信项目）；`--coverage --min-coverage <n>` 覆盖率门禁（只认本次 `coverage/coverage-summary.json`，缺报告判未验证） | `--stage` `--coverage` `--min-coverage` |
| `smoke-test.mjs` | 端点可用性（404 判失败） | `--base` `--paths` `--expect` |
| `api-smoke.mjs` | 批量接口 + Token + POST + OpenAPI 生成 | `--token` `--endpoints` `--method` `--data` `--openapi` `--allow-remote-token` |
| `perf-check.mjs` | 响应时间、首屏资源预算（真实传输字节）、产物、大依赖 | `--base` `--paths` |
| `lighthouse-basic.mjs` | 指标说明；`--run` 才真正跑分 | `--run` `--min` `--desktop` |
| `bench.mjs` | 生成临时项目测扫描速度 | `--files` `--runs` `--keep` |

## 四、源码扫描类（正则启发式，会误报也会漏报）

| 脚本 | 作用 | 关键参数 |
|---|---|---|
| `security-check.mjs` | 敏感信息粗筛：明文密钥、危险 API、.env 跟踪（**不是安全审计**） | `--offline` `--changed` `--report` `--json` |
| `bundle-leak-check.mjs` | 产物泄漏：打包进去的密钥、随产物发布的 source map、未替换的 `process.env`、写死的本地/内网地址 | `--dir` `--max-bytes` `--allow-sourcemap` |
| `code-quality.mjs` | debugger/console/TODO/any/长文件 | `--strict` `--changed` `--max-lines` |
| `import-graph-check.mjs` | 模块依赖图：JS/TS 悬空导入（必改，含 tsconfig/jsconfig `paths` 别名）、循环依赖（JS/TS + Python/Go）、孤立模块（建议） | `--strict` `--changed` `--limit` `--report` |
| `lint-check.mjs` | 编码标准化：BOM、CRLF、TAB、尾随空白、行长、松散相等、JSON 格式 | `--fix` `--only` `--max-width` `--strict` |
| `test-quality-check.mjs` | 测试质量：`.only` 残留、零断言、固定 sleep、空 catch、弱断言、覆盖缺口 | `--strict` `--changed` `--dir` `--max-files` |
| `i18n-check.mjs` | 硬编码中文 + 语言包 key 一致性（成对语言包间漏翻/多出 key）+ 代码 `t()` 字面量 key 与语言包对照 | `--changed` `--strict` `--limit` |
| `db-check.mjs` | 数据层：ORM、迁移、危险变更、种子 | `--status` `--strict` |
| `config-check.mjs` | 配置管理：env 模板/分层/密钥/启动校验 | `--strict` |
| `docker-check.mjs` | Dockerfile 与 compose 检查项 | — |
| `ci-check.mjs` | CI 是否覆盖安装/检查/测试/构建/缓存 | `--allow-missing` |
| `ops-check.mjs` | 健康检查/优雅停机/日志/监控/请求 ID | `--strict` `--source` |
| `cross-browser-check.mjs` | browserslist、polyfill、新语法 | — |
| `ai-app-check.mjs` | AI 应用专项（密钥、流式、超时/重试、分块） | `--json` |
| `wechat-miniapp-doctor.mjs` | 小程序配置、分包、体积（源码估算，>4MB 才必改） | `--dir` |
| `api-contract-check.mjs` | OpenAPI JSON/YAML 校验 + 跨格式破坏性变更 | `--spec` `--allow-breaking` |

## 五、HTML / 页面类（需要本地 HTML 或已启动服务）

| 脚本 | 作用 | 关键参数 |
|---|---|---|
| `seo-check.mjs` | SEO 标签、抓取配置、SPA 空壳归因 | `--base` `--dir` |
| `accessibility-check.mjs` | a11y 初筛（SPA 空壳跳过并记未验证） | `--no-live` `--dir` |
| `bundle-analyze.mjs` | 产物分块与分析器配置；体积基线保存/对比 | `--dir` `--baseline` `--save-baseline` `--max-growth` |
| `http-headers-check.mjs` | 在线响应头：CSP/HSTS/X-Frame-Options/nosniff/Referrer-Policy、CORS 反射任意 Origin、`X-Powered-By`/`Server` 版本泄露、Set-Cookie 标志 | `--base` `--path` `--strict` `--timeout` `--report` |

## 六、文档与流程类

| 脚本 | 作用 | 关键参数 |
|---|---|---|
| `readme-check.mjs` | README 完整性（缺简介/标题/安装是必改） | `--strict` `--json` |
| `style-check.mjs` | 文风：AI 腔词、模板收尾、破折号密度、占位符残留（本技能自有文档用） | `--strict` `--verbose` |
| `design-check.mjs` | 设计说明完整性评分 | `--min` `--strict` |
| `detail-check.mjs` | 详细设计评分（模块/状态/DDL/错误码/测试矩阵） | `--min` `--strict` |
| `adr-check.mjs` | 决策记录完整性（背景/备选/决策/后果/验证） | `--min` `--strict` |
| `release-check.mjs` | 版本管理：semver/CHANGELOG/tag/分支 | `--strict` `--version` |
| `git-check.mjs` | .gitignore、敏感文件、大文件、提交规范 | `--max-size` |

## 七、环境与依赖类

| 脚本 | 作用 | 关键参数 |
|---|---|---|
| `dep-doctor.mjs` | 废弃包、锁文件、依赖漏洞（npm/pnpm/bun audit 首轮固定 `--registry=https://registry.npmjs.org` 且不继承 `npm_config_*`；yarn / 包管理器缺失 / audit 失败兜底查 OSV；Python `requirements.txt` 的 `==` 版本或 `poetry.lock`、Go `go.mod` 直接查 OSV 不跑外部包管理器）、未使用依赖（仅 `dependencies`，建议项）、落后主版本（`npm outdated` 固定官方源，需 node_modules 且非 `--offline`）、（可选）体积 | `--offline` `--size` `--no-cache` |
| `port-check.mjs` | 端口占用与结束进程 | `--kill` `--names` `--strict` |
| `env-template.mjs` | .env → .env.example / 校验 | `--check` `--in` `--out` |
| `init-project.mjs` | 生成缺失的基础配置文件（只创建不覆盖，拒绝跟随符号链接） | `--dry-run` |
| `install-hooks.mjs` | 预览/安装 Git pre-commit（默认只预览，`--install` 才写入） | `--install` `--full` `--uninstall` `--force` `--dry-run` |

## 八、测试与自检（改脚本后必跑）

| 脚本 | 作用 |
|---|---|
| `scripts/selftest.mjs` | 行为自测（216 条断言） |
| `tests/mutation_test.mjs` | 变异测试（159 项；源码变异在临时副本上进行，真实源码不动） |

## 通用参数（所有脚本）

| 参数 | 行为 |
|---|---|
| `--help` | 回显该脚本文件头的用法，exit 0 |
| `--json` / `--json-only` | stdout 只有一个 JSON 对象，`exitCode` 与真实退出码一致 |
| `--offline` | 不联网（跳过 audit、外链探测） |
| `--no-color` / `--no-emoji` | 纯文本输出，适合 CI 日志 |
| `--changed` | 只扫 Git 变更文件（批量检查支持） |
| `--report <file>` | 输出报告，`.json` 或 `.md` |
| `--strict` | 建议项也返回退出码 1（readme/code-quality/i18n/design/detail/config/release/adr/db/ops/port） |

参数写错不会静默忽略：近似拼写的未知参数（如 `--jsn`）直接 exit 2 并提示正确写法；`--file` / `--spec` / `--report` 这类取值型参数缺值同样 exit 2 而不是崩栈。

## 退出码三态（硬契约）

| 码 | 含义 | 注意 |
|---|---|---|
| `0` | 通过 | 检查执行了，且没有必改项 |
| `1` | 有必须处理的问题 | 或 `--strict` 下存在建议项 |
| `2` | 未验证或不适用 | 缺服务、缺文件、参数错、必改项拿不到证据 |

**`2` 不等于通过。** doctor 对必改项按阻塞处理；只有「未验证」且无必改项时，doctor 自身才以 2 退出。

## 性能基线

- `doctor` 默认并行跑互不依赖的检查（`--jobs` 调并行度，`--serial` 回退串行）；构建/测试这类会写产物的检查自动串行。
- 源码扫描用异步并发读取 + 异步目录遍历（`FDA_IO_CONCURRENCY` 可调，默认 16），Windows 上比同步逐个读快 3~4 倍。
- 大仓库用 `--changed` 只扫变更文件；依赖体积统计默认关闭，需要时 `--size`。
- 量化基线：1200 个 TS 文件（约 2.6MB）单个扫描约 0.33s，`doctor` 并行约 0.55s（Windows，含 Node 启动）。用 `node scripts/bench.mjs` 可复测。
- 真实项目参考（2026-12-09 实测）：`pallets/flask` 全量 doctor 2.5s；`vercel/commerce` 含 pnpm audit 13.6s；`vuejs/create-vue` 含 audit 56.9s（audit 本身耗时，非扫描）。

## 覆盖的开发流程

| 阶段 | 产出与检查 | 对应能力 |
|---|---|---|
| 决策 | 推荐方案 + 基线 + 备选 + ADR | `decision-playbook.md` + `design-check`「方案与决策」 |
| 需求分析 | 角色、痛点、流程、可测试验收 | `design-brief.md` + playbook 12 问 |
| 方案设计 / 选型 | 架构、技术栈、约束 | `tech-stack-playbook.md` + `production-templates.md` |
| 协议制定 | OpenAPI / 数据契约 / 错误码 | `api-contract-check.mjs` + `api-smoke.mjs` |
| 设计说明 | 目标、非目标、权限、边界、指标 | `design-brief.md` + `design-check.mjs` |
| 详细设计 | 模块、状态机、DDL、幂等、测试矩阵 | `detailed-design.md` + `detail-check.mjs` |
| 配置管理 | 分层环境、模板、启动校验、密钥 | `config-check.mjs` + `env-template.mjs` |
| 版本管理 | semver、CHANGELOG、tag、分支 | `release-check.mjs` + `git-workflow.md` |
| 代码实现 | 契约先行、模板、小步验证 | `common-templates.md` + `dev-verify.mjs` + `code-quality.mjs` |
| 单元测试 | 函数/模块级边界与异常 | `test-run.mjs --stage unit` |
| 集成测试 | 模块 + 真实依赖/接口 | `test-run.mjs --stage integration` + `api-smoke.mjs` |
| 系统测试 | 完整流程、异常、性能、安全、可访问性 | `test-run.mjs --stage system` + perf / security / a11y |
| 验收 | 对照验收标准逐条验证 | `test-run.mjs --stage acceptance` + `delivery-checklist.md` |
| 构建 / CI | 安装、检查、测试、构建 | `ci-check.mjs` + `build-check.mjs` |
| 部署 | 镜像、反代、环境 | `docker-check.mjs` + `deployment-playbook.md` |
| 运维 | 健康检查、日志、监控、优雅停机 | `ops-check.mjs` + `observability.md` |
| 交付 / 迭代 | README、变更检查、回归 | `readme-check.mjs` + `doctor --changed` + `install-hooks.mjs` |
