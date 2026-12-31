# Releases

Agent 用量分析报告（agent-analytics-report）的 GitHub Release 与版本速览。
详细行为变更说明见 `CHANGELOG.md`；更早版本的完整记录见
git 仓库 `docs/releases_full.md`（不随发布包分发）。

## 速览

| 版本 | 日期 | 摘要 |
|------|------|------|
| **v2.0.8** | 2026-12-31 | 权限声明与 AAR_TASK_LLM_API_KEY 对齐、坏数据披露、估算口径警示，ClawHub SkillSpector 6 项闭环 |
| **v2.0.7** | 2026-12-30 | 数据源边界 fail-closed、QwenWork 状态派生、消除 sys.path 前置劫持面、ClawHub 安全扫描修复 |
| **v2.0.6** | 2026-12-13 | token 完整性口径修正、示例写盘边界对齐、千问办公文档口径收窄 |
| **v2.0.1** | 2026-12-13 | 宿主感知分发统一、会话路径白名单、权限声明对齐、数据完整性计数 |
| **v2.0.0** | 2026-12-08 | 计费口径归位、六源支持、宿主感知 auto、Claude 双计费口径 |

## 详情

## v2.0.8 — 2026-12-31
ClawHub SkillSpector 6 项 findings 闭环：能力权限列表化、opt-in API Key 显式声明、
百度搭子坏数据计数披露、Token 子报告估算口径警示。

## v2.0.7 — 2026-12-30
数据源边界 fail-closed、QwenWork 状态派生修复、sys.path 前置劫持面消除与
ClawHub 安全扫描 review 项闭环；同步接入 Kimi K3.2-Flash / Hy4.1 flash 并下架 Hy4 flash。

## v2.0.6 — 2026-12-13
通用适配器 token 完整性口径修正、示例写盘边界对齐、千问办公文档口径收窄；
新增 2 组回归测试。

## v2.0.1 — 2026-12-13
同日连续 5 个补丁版（2.0.1–2.0.5）合并摘要：
实时报告入口统一为宿主感知分发、会话路径白名单边界、权限声明对齐、
数据完整性计数与计费真值防污染。

## v2.0.0 — 2026-12-08
重大行为变更：计费口径归位（平台限免/下架/折扣仅限官方通道）、六源支持、
宿主感知 `--source auto`、Claude 双计费口径、模型清单扩充（GLM-5.4 / MiniMax-M4）。
**自定义端点不再继承平台限免**，对账依赖旧口径的请改用官方通道或本机
`pricing.local.json` 覆盖。

---

> **更早版本（v1.9.x 及以前）**：完整 Release 说明见 git 仓库
> `docs/releases_full.md`（不随发布包分发，避免静态解析超限）。
