# 天涯技能上架体检器（tianya-skill-doctor）

[![skills.sh](https://skills.sh/b/316285964/tianya-skill-doctor)](https://skills.sh/316285964/tianya-skill-doctor)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

上架前先把 skill 过一遍体检：frontmatter 格式、文件数量、白名单、YAML 写法风险、文档与脚本是否自相矛盾，并按目标平台的规则模拟一次审核判定。该补的资料它备好模板，你确认即可。

不做自动发布 —— 发布动作仍走平台网页流程。

## 安装

```bash
npx skills add 316285964/tianya-skill-doctor
```

或直接把仓库放进你的 skills 目录。

## 它能查出什么

- **装不上**：frontmatter 重复键、缺 `name`/`description`、YAML 缩进错误 —— 这类问题会让官方 CLI 直接拒收，肉眼很难发现
- **传不全**：SKILL.md 里引用了 `scripts/`、`rules/`，但仓库里根本没这些文件
- **过不了审**：文件数超限、命名不合规、描述过长、必填字段缺失
- **说不清**：文档写的调用方式和脚本实际参数不一致

## 使用

在对话里说「帮我体检一下这个 skill 能不能上架」「上架前还要准备什么资料」「frontmatter 缺什么」，它会读取目标目录并逐项给出结论：通过 / 建议改 / 必须改。

支持按平台切换判定规则（`rules/skillhub.json`、`rules/open_workbuddy.json`），也可以只跑通用体检。

## 仓库结构

```
SKILL.md                  技能主体与判定流程
scripts/doctor.py         主检：frontmatter、文件、字段、引用一致性
scripts/rehearse.py       按平台规则模拟审核判定
scripts/prep.py           生成 LICENSE / CHANGELOG / README 模板
scripts/publish.py        输出发布步骤指引（不代发）
rules/*.json              各平台审核规则
cases/reject_cases.json   已知会被拒收的反例
```

## 已知反例

`cases/reject_cases.json` 收录了真实踩过的坑，例如：

- `author` 在 frontmatter 里写两次 → `YAML parse error: Map keys must be unique` → `npx skills add` 报 No valid skills found
- 只传 SKILL.md、不传被引用的脚本 → 装上也是空壳

## 许可

MIT