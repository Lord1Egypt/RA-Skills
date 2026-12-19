# 已实测可装的 ClawHub 技能清单

2026-12-15 复核，版本为 `clawhub list` 报告值。行数指包内 SKILL.md 行数，用作内容密度参考（<50 行基本是空壳）。

## 技术栈类

| reference | 版本 | 行数 | 用途 |
|---|---|---|---|
| `ivangdavila/vue` | 1.0.3 | 201 | Vue3 响应式、组件、composable、Pinia、Router、表单 |
| `ivangdavila/typescript` | 1.0.5 | 199 | 类型安全写法、类型收窄、泛型、tsconfig strict |
| `ivangdavila/csharp` | 1.0.1 | 33 | C# 空引用/async/LINQ/Dispose 陷阱（内容在 references 下） |
| `rockbenben/wpf-desktop` | 1.3.78 | 108 | WPF 窗口生命周期、多屏 DPI、自启、NuGet 与 .NET 迁移 |
| `weslon1987/wpf-developer` | 1.0.2 | 79 | MVVM 落地、XAML 自定义控件、绑定调试、性能优化 |
| `vince-winkintel/sql-server-skills` | 1.0.2 | 2387 | SQL Server 综合：性能诊断、索引、执行计划、查询优化、Schema/迁移、备份恢复、监控；单文件约 94KB |
| `include5943/uniapp-expert` | 1.0.0 | 631 | uni-app 开发：Vue2/Vue3、迁移检查清单、微信小程序自动化测试；不含环境搭建与多端发布全流程 |
| `ivangdavila/nginx` | 1.0.5 | 236 | Nginx 配置与排障 |
| `ivangdavila/linux` | 1.0.6 | 240 | Linux 通用命令与诊断 |
| `kowl64/linux-service-triage` | 1.0.0 | 81 | systemd 服务起不来的分诊流程 |
| `ivangdavila/docker` | 1.0.10 | 225 | 镜像、网络、卷、容器排障 |
| `ivangdavila/docker-compose` | 1.0.0 | 80 | compose 编排与依赖 |
| `weiguang1017/jenkins-ci-skill` | 0.1.1 | 80 | Jenkins Pipeline/Job 编写 |
| `gitgoodordietrying/cicd-pipeline` | 1.0.0 | 585 | 流水线设计 |
| `ryan-wuxl/prd-writer-pro` | 1.0.0 | 240 | 中文 PRD 撰写 |

## 角色类

| reference | 版本 | 行数 | 用途 |
|---|---|---|---|
| `ivangdavila/devops` | 1.0.2 | 261 | 运维架构：流水线、环境分层、发布策略、可观测性 |
| `chilu18/cto-playbook` | 1.0.0 | 299 | 工程效能与架构决策（CTO 视角） |
| `wpank/architecture-patterns` | 1.0.0 | 355 | 后端架构模式库：分层、边界、依赖方向 |
| `mikeclaw007/system-design` | 1.0.0 | 170 | 系统设计推导流程：容量→API→一致性→失败模式→权衡 |
| `wangzhiming1999/frontend-architecture` | 1.0.0 | 355 | 前端架构：模块边界、依赖管理、拆包、技术债（中英双语触发词） |
| `Wscats/eno` → 实装为 `wscats/eno` | 1.0.0 | 289 | 前端项目架构分析、选型评估、组件设计审查 |
| `ivangdavila/design-system` | 1.0.0 | 135 | design tokens、间距/字号体系、明暗主题 |
| `mtsatryan/ah-ui-designer` | 1.0.0 | 154 | 界面设计与视觉规范评审 |
| `kokxi/qa-test-automation-arch` | 1.8.0 | 155 | 自动化测试架构：选型、分层、数据管理、CI 集成 |
| `kokxi/qa-test-strategy-design` | 1.8.0 | 110 | 测试策略设计（自动化架构的上游输入） |
| `kokxi/qa-api-testing` | 1.8.0 | 119 | 接口测试设计与用例组织 |
| `kyro-ma/unit-test-coverage-helper` | 0.20261130.40108 | 50 | 覆盖率辅助 |
| `ryanlee-gemini/cn-resume-optimizer` | 1.0.0 | 148 | 简历诊断→改写→JD 定制→面试准备（含 STAR 法则） |
| `yottameta/yotta-resume` | 0.2.9 | 179 | 简历诊断与成品导出（体积 800K） |
| `ivangdavila/resume` | 1.0.0 | 119 | 英文语境简历 |
| `bowen-aijishu/interview-crash-coach` | 0.1.19 | 347 | 面试突击，把项目经历拆成可追问的问答链 |

`kokxi/qa-*` 是一套带上下游链路的系列（`qa-tech-selection → qa-test-strategy-design → qa-test-automation-arch → qa-ci-cd-testing`），只装中间一节会因上游输入缺失而降效。

## 已移除的过期包

| reference | 问题 | 替换为 |
|---|---|---|
| `sqlservr/sql-server-toolkit` | 1.0.1，39 行；`SKILL.md` 没有 YAML frontmatter，DSH 显示「未提供简介」并告警，技能路由不可用 | `vince-winkintel/sql-server-skills` |
| `w333bao/uniapp-guide` | 1.0.0，569 行但只有正文标题、没有 frontmatter；入口是小写 `skill.md`；环境配置仍推荐 Node 16/18 | `include5943/uniapp-expert` |

## 实测可用但不推荐

| reference | 问题 |
|---|---|
| `weslon1987/ui-designer` | 下载量 1.8k 但 SKILL.md 仅 9 行，正文混入了别人的 prompt 片段，属未清理的批量生成产物；装了会污染技能描述列表 |
| `thcjp/terraform-iac-architect` | 518 行但 description 是模板空话「Use when 用户需要 xxx 相关功能时使用」，且 license Proprietary，无法被正确触发 |
| `agenticweb4/architect-frontend-fsd-cn` | 51 行且强绑定 Feature-Sliced Design，非该体系会造成路由干扰 |
| `zhouqkt/agency-backend-architect` | 54 行 |
| `golngod/system-architect-agent` | 82 行 |

## 装不上的

所有 `skills-sh:` 前缀条目当前均报 `Downloaded skills.sh folder hash does not match the approved ClawHub resolver`，包括曾列入候选的 `skills-sh:antfu/skills/vue`、`skills-sh:dotnet/skills/optimizing-ef-core-queries`、`skills-sh:github/awesome-copilot/dotnet-best-practices`、`skills-sh:superagent-ai/skills/ci-cd-security`。同类功能请改用上表中非 `skills-sh:` 的包。

## 同名 slug 需注意

ClawHub 上同 slug 多包现象普遍：`ui-designer` 至少有 mark197011 / mtsatryan / tyronecoh / weslon1987 / a2mus 五份，`architecture-review` 有四份。**同一 slug 只能留一个**，否则 `sync` 会整体拒绝该 slug 并报冲突。
