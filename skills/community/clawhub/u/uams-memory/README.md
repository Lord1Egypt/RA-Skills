# 跨AI共享记忆系统（UAMS）1.0.0

把 WorkBuddy / Claude / Codex / Trae / Kiro 的记忆统一成一套公地：一键部署、跨AI随时调取；
写入强制带来源 + 替代机制 + 审计日志；纯 Python 零依赖、本地优先、数据不上云。

## 使用边界（不用于什么）

- **不用于**：云端记忆同步、跨设备自动备份——数据只在本地，不碰云
- **上架包不含 `uams/` 引擎目录**（见 `.releaseignore`）：引擎按 `SKILL.md` 指引从上游
  `ai-memory/uams-root` 一键部署获取，包内只带入口与说明——这是刻意设计，不是缺文件
- 对未跑过复核命令的部署结论不作担保

## 能力一览

| 能力 | 入口 |
|------|------|
| 部署与接入说明 | `SKILL.md`（AI 助手自动加载） |
| 场景说明 | `references/` |
| 部署脚本 | `scripts/` |

## 复核命令（装完先跑一遍）

```bash
python -c "import os,glob;fs=sorted(os.path.relpath(f,'.') for f in glob.glob('./**/*.*',recursive=True));print(len(fs),'files');assert any(f.endswith('SKILL.md') for f in fs)"
```

## 真实输出示例

```text
47 files
```

## 版本记录

- 1.0.2（现行）：README 上架包五要素补齐（使用边界/能力一览/复核命令/真实输出/版本记录）
- 1.0.0：SKILL.md 实读版本；两份同版本号产物（45 文件发布 zip / 82 文件归档）已在
  台账 `local.contentVariants` 登记 sha256
- 后续每次内容变更同步升版本号并在此记录
