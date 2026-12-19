---
name: skill-dev-checklist
display_name: "Skill 开发与发布自检清单"
display_name_en: "Skill Dev & Release Checklist"
description: "skill 开发与发布自检清单——建任何新 skill 前后必跑，发布上架前必过自动检查。提炼自已验证的 skill 实战惯例：建前查重与落位、SKILL.md 结构模板、触发词设计、防僵化声明、诚实边界、坑内嵌、建后实测验证与回填；内置 publish_check.py 八项发布自动抽查（杂物/必填字段/examples 配对/版本一致/引用实体/编码/个人词残留/沙箱裸跑模拟）。触发词：\"建 skill\"\"新 skill\"\"做个 skill\"\"skill 开发\"\"把这个流程 skill 化\"\"评估 skill\"\"这个 skill 值不值得下\"。解决\"经验内嵌在范例里没有成文清单、每次建 skill 靠回忆\"+\"下载或发布 skill 前无法分辨好坏\"两个问题。"
description_zh: "skill 开发与发布自检清单：建新 skill 前后必跑的实战清单，发布前必过八项自动检查（含沙箱裸跑模拟），也能用来体检市场上待下载的 skill。"
description_en: "A battle-tested checklist plus an 8-item automated release checker (publish_check.py) for building, reviewing and publishing skills."
version: 1.3.3
author: dzz-777
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Glob
  - Grep
examples_zh:
  - "帮我检查这个 skill 能不能发布"
  - "我想做一个新 skill，先过一遍建前检查"
examples_en:
  - "Check whether this skill package is ready to publish"
  - "I want to build a new skill, run the pre-build checklist first"
triggers:
  - 建 skill
  - 新 skill
  - 做个 skill
  - skill 开发
  - 把这个流程 skill 化
  - skill 化
tags:
  - skill 开发
  - 元经验
  - 自检清单
agent_created: true
---

# skill 开发与发布自检清单

> 来源：从已跑通的 skill 中提炼的元经验（2026-10-16 首次成文，2026-12-16 通用化）。官方 `skill-creator` 管通用规范，本清单管**实战沉淀的风格与铁律**，两者叠加使用。

## 建前三查（30 秒）

1. **查重**：`ls ~/.workbuddy/skills/` 先看有没有功能重叠的——有则考虑**扩展现有 skill**，不造触发词打架的新轮子。
2. **落位**：跨项目复用 → 用户级 `~/.workbuddy/skills/`；单项目专用 → 项目级 `{workspace}/.workbuddy/skills/`。
3. **定位一句话**：这个 skill 解决什么痛点、何时触发？说不清就不建（用记忆/文档即可）。

## SKILL.md 结构模板（frontmatter + 五段）

```yaml
---
name: kebab-case-英文名
description: 一段话=解决什么痛点+什么场景触发+何时不用（AI 靠它决定是否加载，写具体）
triggers: [中文动词短语 4-8 个]   # 用户会说的话，不是术语
allowed-tools: [最小集，不堆砌]
tags: [3-5 个]
agent_created: true
---
```

正文五段（顺序固定）：
1. **Overview**——它是干什么 + 核心认知一句话；
2. **工作流**——编号步骤，每步给可执行动作（不是空话）；
3. **与已有机制的衔接**——开局/收尾/定时翻谁调它，不孤岛；
4. **诚实边界**——它不能做什么、什么时候不该用（必写）；
5. **Resources**——references 文件清单 + 相关路径。

## 买入体检（下载别人的 skill 前，2026-11-10 增）

> 背景：市场上 skill 品质参差，下载量/推荐视频无法反映真实质量。skill 本质=给 LLM 的操作手册，**品质=首次做对率+出错自愈率，两者从结构就能推断**。

**九项静态体检**（读 SKILL.md+references 就能打分，每项 0/1/2，≥14 可下）：

1. 触发边界清晰（何时用/何时不用写了吗）
2. 加载经济学（SKILL.md ≤150 行精炼、细节下沉 references）
3. 词汇纪律（一词一义，无同词异义）
4. **验证闸门**（权重最高：有"怎么知道做对了"的检查步骤吗——没有=全靠模型自觉）
5. 工具链真实性（引用的脚本/命令真实存在吗——**引用不存在的脚本=红灯一票否决**）
6. 防幻觉设计（关键参数给了字面值还是让模型"猜"）
7. 可复现性（换台机器能跑通吗，路径/依赖写死还是声明）
8. 出处与许可
9. 依赖声明（明文密钥=红灯）

**下载后三次评测兜底**：首跑过闸率（真实任务一次通过？）→ 出错自愈力（报错时 skill 里有修复路径吗）→ 咬合成本（与你现有工作流冲突多少）。

**反向信号速查**：只有 README 没有可执行内容 / description 口号化 / 截图精美但 SKILL.md 空洞 / 要求明文 API key。

**最硬的评估仍是自建**：用真实任务分布做 benchmark——本清单管造就顺手管买，评估不合格的 skill 价值≠0：可拆它的局部知识（如 ppt-craft 对 ppt-master 只 vendor scripts/）。

## 实战铁律（写进正文，不是装饰）

- **防僵化声明必写**：「可选工具 / 非流水线；轻量任务精简走，重度才全跑」——框架是可选工具，这是第一原则。
- **细节下沉 references/**：SKILL.md 保持精炼（目标 ≤150 行），命令模板/路由表/坑清单放 `references/*.md`。
- **坑内嵌**：实测踩过的坑（签名、编码、参数格式）**写在 skill 里带修正代码**，不散落在笔记文件——用工具时经验自动在场。
- **触发词用户化**：用用户真实会说的话（"收尾吧""用我的库做 X"），不用英文术语当触发词。
- **一个 skill 一个职责**：多功能就拆多 skill + 互挂指针。

## 建后三验（不验不算完成）

1. **实测**：用真实（或构造）任务跑一遍主流程，看触发词能否命中、步骤能否走通——只写不跑 = 假交付。
2. **回填**：跑通的 skill 记入你的沉淀库一行（含边界与坑）；这属于任务完结，走你的收尾流程。
3. **发布**：若要分享，zip 放你约定的发布包目录；上架市场前过平台合规检查与自动抽查（见下节）。

## 反面模式（看到就停）

- ❌ 触发词与现有 skill 重叠（用户说一句话弹出两个 skill）
- ❌ description 写成口号（"强大的助手！"），没写触发场景
- ❌ 正文塞满命令细节，SKILL.md 变成 500 行巨物
- ❌ 没写诚实边界，什么场景都抢答
- ❌ 建完不实测、不回填，"看起来很全"就交差

## 命名与文案规范（2026-12-02 固化）

命名（name 查重/区分度后缀）、内嵌文案（display_name 双语、介绍 40-50 字写价值不写工序、examples 3+3 质量标准、quickPrompts 零重合）、系列名查重、**发布时机纪律（宁缺毋滥：三问过闸 + 成熟标准 + 免费观察定价）** → 详读 `references/publishing-spec.md`。

## 发布坑（实测）

- **发布前自动抽查（2026-11-10 固化，必跑）**：打包后先跑内置脚本，8 项全过再上传平台（第 8 项=沙箱裸跑模拟，2026-11-19 三次同款驳回后固化为自动闸门）：
  ```bash
  python3 <skill目录>/scripts/publish_check.py 包1.zip [包2.zip ...]
  ```
  检查项：①杂物（.DS_Store/__MACOSX）②平台必填字段（name/display_name/version/author/description_zh/description_en——后两项 2026-12-02 平台实测必填，漏了直接解析失败）③examples_zh 与 examples_en 等量配对 ④front-matter 版本号与文件名一致 ⑤正文引用的 references/scripts/assets 实体文件真实在包内（工具链真实性）⑥全文件 UTF-8 可解 ⑦个人词残留（LEAK_WORDS 按需增删：脚本同目录放 `leak_words.local.txt` 逗号分隔即可注入，该文件不入发布包）⑧**沙箱裸跑模拟**：解包到临时目录，scripts/*.py 逐个「无参数 + --help」实跑（30s 超时），任何非零退出/超时即 fail——依据=平台评测器会实跑文件，无 MCP/凭据环境所有路径必须优雅退出（无参数友好引导+--selftest/--demo 零依赖自证）。有问题 exit 1。
- **YAML frontmatter 引号坑（2026-11-06 平台解析失败实测）**：未加引号的值里出现英文"冒号+空格"（如 `description_en: Teardown ... sources: grade ...`）→ 平台报 "mapping values are not allowed in this context" 拒包。**规则：frontmatter 所有含标点的长文本值一律加英文双引号**；本地发布前用 `ruby -ryaml`（stdlib）跑一遍解析验证再打包，不让用户当测试员。
- **zip 中文文件名坑**：references 用中文文件名在 Windows/GBK 解压会乱码 → 发布版 references 全用英文文件名，SKILL.md 内引用同步改。
- **zip 打包路径坑**：必须在目标目录的父目录执行 `zip -r ... 包内目录名`，在目录自身内部打包会 exit 12。
- **必填字段**：平台要求 name/display_name/version/author 必填，examples_zh 控制详情页【试试这样用】展示位（下载率杠杆），漏了白丢展示。
- **examples_zh/en 数量配对坑（2026-11-06 平台实测）**：examples_zh 与 examples_en 数量必须一致，只写中文不写英文照样拒包 → 用了 examples_zh 就必须补等量 examples_en。
