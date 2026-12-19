---
name: dsh-prompt-engineering
description: DSH 提示词工程架构（v2：物理扁平技能库、YAML 真源索引、Mindware 责任链与校验工具）的便携分发包，用于备份、迁移、恢复整套提示词工程及随库技能。触发场景：在新 DSH_HOME 安装或迁移提示词工程、恢复 skills 树、分发/归档此架构。
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
      - node
    emoji: "🧠"
---

# DSH 提示词工程架构（便携版 v1.0.0）

这是一个 **ClawHub 可分发形态的单 Skill 包装**：根目录只有本 SKILL.md 是发布入口；完整可恢复的提示词工程保存在 `payload/`。

## 先读边界

- 把本技能装进 `skills/` 只会让加载器看见这个包装；**不会自动激活提示词工程**，也不会自动修改宿主文件。
- 要真正迁移/恢复，须在包含本 SKILL.md 的目录运行 `scripts/bootstrap.mjs` 把 `payload/` 还原到目标 DSH_HOME。恢复后重开新会话。
- ClawHub 发布格式要求“一个文件夹、根 SKILL.md、附件为普通文件”；嵌套在 payload 内的原始 SKILL.md 不是独立注册条目。OpenClaw grouped discovery 遇到根 SKILL.md 即停止向下发现；DSH 只扫描顶层 `skills/<slug>/SKILL.md`。
- 框架是否执行取决于宿主是否加载 AGENTS.md、是否按指令走链；YAML 不会自动执行。机制与环境能力分开判断。

## 内容

| 路径 | 说明 |
|---|---|
| `payload/skills/` | 原始 skills 树的可恢复副本：`entry.yaml`、`Mindware/`、`control/`、`Router/`、`ThinkingModule/`、`Tooling/`、`GeneralConstraintsEndPonit/`、`skill-extend/`，以及随库第三方技能 |
| `payload/AGENTS.md` | DSH 常驻指令模板（恢复时写入目标根并替换绝对路径） |
| `scripts/bootstrap.mjs` | 无网络、无删除、冲突默认中止的安全还原器 |
| `scripts/verify.mjs` | 校验包完整性，并在系统临时目录做一次真实还原 + validator + 约束 + installer verify |
| `manifest.json` | 版本、来源、文件 SHA-256、随库第三方技能的 owner/slug/version |
| `README.md` | 人类可读的备份、上传与恢复说明 |

## 恢复步骤

```powershell
# 在解压/下载后的技能目录（含本 SKILL.md）中执行
node scripts/verify.mjs
node scripts/bootstrap.mjs --target D:\dsh_home
```

- `--target` 省略时读环境变量 `DSH_HOME`，否则 Windows 默认 `D:\dsh_home`，POSIX 默认 `~/.dsh_home`。
- 支持 `--dry-run` 预览、`--force` 覆盖与 payload 不同的同名文件、`--skip-checks` 跳过校验。
- 目标已有不同内容的文件时默认**中止且不写入**；已有不同内容的 AGENTS.md 时保留原文件，另写 `AGENTS.portable.md`。
- bootstrap 把副本中的 `D:\dsh_home` / `D:/dsh_home` 字样替换为目标根路径；预算受限的约束文件使用 `<DSH_HOME>` 占位以保持 ≤3500B 预算。
- 只还原 `skills/` 与 AGENTS 文档；不复制 `_clawhub_src` staging。需要 ClawHub 更新跟踪时用包内 installer 重建。

## 校验与已知遗留

详见 [README.md](./README.md) 与 [manifest.json](./manifest.json)。原样保留的已知遗留：

1. `coverage-sandbox.mjs` 仍读取已删除的 `ThinkingModule/SoftwareDevelopment/index.md`，在 v2 会 ENOENT；v26 规则文本仍保留，此脚本待维护。
2. `ExtensionSkill/SKILL.md` 指向 v2 迁移后缺失的 `./index.md`。
3. 旧 Readme/安装器文档有自动写 index 的过时表述；以 YAML 真源与 validator 实测为准。

## 人工上传 ClawHub

上传**本目录本身**（不是 `payload/`），不要发布临时测试目录：

```powershell
clawhub publish "D:\dsh_home\BackUp\dsh-prompt-engineering" --slug dsh-prompt-engineering --version 1.0.0
```

上传前须自行登录 ClawHub；本次未执行推送。网页上传若只收 ZIP，使用 BackUp 中的 `dsh-prompt-engineering-1.0.0.zip`（其根为 `dsh-prompt-engineering/`）。
