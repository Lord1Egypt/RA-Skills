---
name: tianya-skill-doctor
slug: tianya-skill-doctor
displayName: 天涯技能上架体检器
displayName_en: Tianya Skill Doctor
display_name: 天涯技能上架体检器
display_name_en: Tianya Skill Doctor
description: 你有成熟的 skill 苦于不会上架？让它过一遍体检——格式哪里建议补全、平台环境跑不跑得通、文档和代码矛不矛盾，一句话的事。该补的它替你备好模板，你照着确认就行。
summary: 上架前给 skill 做一次完整体检：frontmatter 与 YAML 格式、文件数与白名单、平台审核规则预演，自动备好 LICENSE/CHANGELOG/README 模板，并给发布步骤指引。
description_zh: 技能上架前体检与资料准备：查 frontmatter/文件数/白名单/YAML 写法风险，模拟平台审核判定，自动备好 LICENSE/CHANGELOG/README 模板。不做自动化发布，发布走网页指引。
description_en: Pre-publish health check for skills - frontmatter, file limits, whitelist, YAML pitfalls, simulated platform review, and auto-prepared LICENSE/CHANGELOG/README templates. Guides web publishing; never auto-publishes.
version: 1.1.1
tags: [技能上架, 体检, 预演, 资料准备, 发布指引]
icon: 🩺
author: 天涯
license: MIT
schema_version: "1.0"
metadata:
  author: 天涯
  version: 1.1.1
examples_zh:
  - "帮我体检一下我那个 skill 能不能上架"
  - "这个 skill 上架前还要准备什么资料？"
  - "帮我看看 SKILL.md 的 frontmatter 缺什么"
examples_en:
  - "Check my skill before publishing"
  - "What do I need to prepare before publishing?"
  - "What frontmatter fields am I missing?"
---

# 技能上架体检器（skill-doctor）

> 定位：**体检 + 预演 + 资料准备 + 发布指引**。不做自动化发布——发布动作引导用户手动走完网页流程（平台限制，不代劳）。

## 适用场景

- 用户有成熟 skill，不知道能不能上架、哪里不达标
- 上架前想知道要准备什么资料（LICENSE/CHANGELOG/README/frontmatter）
- 想知道平台环境跑不跑得通（模拟审核判定）
- 想知道文档承诺和代码实现矛不矛盾

## 核心纪律

1. **体检只报告不代改**：查出问题列清单 + 给指引，自动修只修"明确安全"项（LICENSE 改名、frontmatter 补字段），修前备份原目录
2. **分层判定不硬卡**：平台硬限制（文件数/大小/禁目录）可阻断；官方建议字段只建议不阻断；实测验证只参考（标样本数）
3. **资料准备不代写**：LICENSE 让用户选许可类型，CHANGELOG/README 给骨架，文案用户填，全部标"AI 生成，用户确认"
4. **发布只做指引**：输出网页发布步骤指引（点哪、填什么、传哪个包），不自动点、不代提交
5. **不吹保证过审**：平台环境不可控，如实告知"本机验证≠平台结果"

## 用法

```
体检：python scripts/doctor.py <skill目录> [--platform skillhub|openworkbuddy|both] [--probe] [--fix]
四相预演：python scripts/rehearse.py <skill目录> [--platform ...] [--phases 1,2,3,4]
资料准备：python scripts/prep.py <skill目录> [--missing 项1,项2,...]
发布指引：python scripts/publish.py <skill目录> [--platform ...]
驳回沉淀：python scripts/publish.py --record-reject <skill名> <驳回原因> [--fix 整改方案] [--pass-version 过审版本]
历史案例：python scripts/publish.py --cases <skill名>
```

体检报告输出：✅达标 / ⚠️建议补全 / 🔴硬限制不达标 / 💡实测参考（标样本数）四层结论。

四相预演模拟平台审核完整判定链：
- Phase 1 格式检查（复用 doctor.py）
- Phase 2 安全扫描（**本地初筛，非平台安全扫描替代**）
- Phase 3 AI 模型安全评估（文档-实现对齐 + 夸大宣称扫描）
- Phase 4 质量评分仿真（环境层静态分析：ffprobe 降级/UA 可配置/429 退避/空结果降级）

## 边界

- 不自动发布任何平台（网页指引让用户手动走）
- 不内置非公开 CLI（本机检测到 CLI 时提示"本机可走 CLI 加速"，但不依赖）
- 不替用户写文案（description/summary 文案用户自己填）
- 不承诺 100% 检出 YAML 静默丢弃（平台解析器行为不可控）
- 体检不联网（slug 探测需联网，默认跳过，--probe 时才做）


