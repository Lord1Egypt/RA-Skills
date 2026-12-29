# 多平台技能发布技术包（Multi-Platform Skill Publishing Kit）

把一个 Agent Skill 从资产审计、编码规范化到多平台上架与状态归档，变成可重复执行的规则与脚本。

> 开发者：**秋秋** ｜ 版本：v1.0.1 ｜ 许可：MIT

![icon](icon.png)

## 能做什么

- **自包含审计**：扫描外部内置 skill / 子代理引用、隐私信息、frontmatter 必填字段、BOM 与 CRLF
- **规范化打包**：统一 UTF-8 无 BOM + LF 换行，单一顶层目录，13 项跨平台 ZIP 预检
- **状态归档**：JSON 状态机 + Markdown 报告，覆盖 6 个平台的发布进度
- **平台规则速查**：10 个平台的入口、认证、审核机制与 9 条常见报错解法
- **真实案例**：`ics-calendar-builder` v1.0.1 从审核被拒到五平台全上线的完整复盘

## 覆盖平台

WorkBuddy 技能广场、GitHub、ClawHub、skills.sh、百度千帆、火山方舟、腾讯云 ADP、扣子 Coze、腾讯 SkillHub、小红书 Red Skill。

## 快速使用

```bash
python scripts/skill_audit.py <skill_dir_or_zip> --json
python scripts/pack_norm.py <skill_dir> <out.zip> --name <slug>
python scripts/publish_state.py init state.json
python scripts/publish_state.py set state.json GitHub published --url https://github.com/...
python scripts/publish_state.py report state.json report.md
```

## 目录结构

```
multi-platform-skill-publish/
├── SKILL.md
├── references/
│   ├── platforms.md
│   └── case-study.md
├── scripts/
│   ├── skill_audit.py
│   ├── pack_norm.py
│   └── publish_state.py
├── icon.png
└── icon.svg
```

## 安装

```bash
git clone https://github.com/xqlcom-max/multi-platform-skill-publish.git
npx skills add xqlcom-max/multi-platform-skill-publish
clawhub install multi-platform-skill-publish
```

## 依赖

Python 3.9+ 标准库，无需第三方包。

## 许可

MIT
