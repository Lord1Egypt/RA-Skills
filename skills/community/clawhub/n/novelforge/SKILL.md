---
name: novelforge
description: "通用小说创作与叙事引擎系统。面向短篇、中篇与长篇连载等各类小说，通过故事筑基 SOP 驱动题材对齐、规模承载力评估、总纲与世界观立项；通过自动化流水线驱动原生 Markdown Wiki 构建、蓝图校验、上下文编译、正文起草、双独立审查与事实结算；支持从小说或文章语料中两阶段提炼与构建自定义叙事引擎。当用户输入包括「新书立项」「故事筑基」「设计世界观」「规划总纲」「规模评估」「题材对齐」「写小说」「写下一章」「写第X章」「改写」「补充伏笔/钩子」「规划大纲」「检查质量」「章节结算」「继续流水线」「暂停写作」，或要求「参考某小说/文章提炼引擎」「构建叙事引擎」等任意小说创作与引擎构建任务时触发。"
metadata:
  openclaw:
    emoji: "🖋️"
    version: "1.1.0"
    requires:
      bins: ["python3", "git"]
---

# NovelForge 创作 Skill

触发后，根据自然语言意图定位项目根目录与章节，通过标准作业程序 (SOP 流水线)
自动串联蓝图、上下文、正文、审查、结算与交付。

## 不可绕过的边界

Markdown 只解释方法；脚本决定状态转换是否有效。Agent 使用
`scripts/novelforgectl.py pipeline advance` 统一驱动项目初始化、蓝图校验、上下文编译、
审查、结算与交付。
正文修改必须使用带源哈希的 `scripts/apply_patch.py`，以便原子地使章节链失效。
局部修订每章最多两轮补丁，两轮后仍不通过时停止补丁并退回蓝图复核；
已结算（`SETTLED` / `DELIVERABLE`）章节禁止就地补丁，必须走历史回改流程。
手工编辑 `.novelforge/state` 不属于有效工作流。

## 故事模型与记忆

每章都有小而明确的显式依赖集合。编译器生成 Context Ticket，其中包含依赖哈希、蓝图哈希和
Engine Snapshot。写作后必须通过两类独立审查。Settlement 记录事实并增量沉淀至故事记忆。
任何输入变化都会使下游产物失效，不会静默复用过期上下文。

小说的直接设定、蓝图与正文统一以原生的 Markdown Wiki 格式直接存储在项目根目录（`blueprints/`, `chapters/`, `characters/` 等），并通过双向链接建立引用网络，不得双份投影；机器运行状态、依赖工单与审查凭证严格以 JSON/JSONL 保存在 `.novelforge/` 供脚本确定性处理。

## 作品级阶段与意图路由

全书进度按 **立项 → 规划 → 创作 → 收束 → 精修 → 定稿** 推进；过期或缺失的证据
会阻止阶段推进。读写正文、改写与补伏笔共用统一入口：

| 意图 | 唯一入口 |
| --- | --- |
| 写新章 / 继续 / 读进度 | 章节流水线 `pipeline advance` / `pipeline status` |
| 局部回修（未结算章） | `apply_patch` 差值补丁，每章最多两轮，超限退回蓝图复核 |
| 历史改写（已结算章） | 历史回改：preview → confirm → 隔离副本改写 → resume → verify → 切换 |
| 补充伏笔 / 钩子 | story-builder 在蓝图登记稳定钩子 ID，经流水线落地 |
| 调整大纲 | 先列差异与影响再确认，仅失效受影响计划；触及已结算事实转入回改 |
| 质检 / 复盘 | quality-checker、hook-inspector；章组、卷末、终局复盘的阻塞项必须先解决 |

正文路径统一为 `chapters/<chapter-id>.md`。完整 SOP 见 [novelforge.md](novelforge.md)；
具体命令见 [references/book.md](references/book.md)。

## 内置引擎与扩展

`engines/jin-yong/` 是选择性复制、可独立运行的内置叙事引擎，包含可按阶段、场景类型和项目状态
激活的方法卡与研究切片。用户可通过自然语言要求系统参考样本小说或文章
提炼生成新引擎（详见 [references/engine-distillation.md](references/engine-distillation.md)），
或通过 `novelforgectl` 安装启用任意第三方引擎。

可选风格检测器默认以告警报告作者/作品信号。项目可以明确把指定检测器或规则提升为
`blocking`。

外部 AIGC 检测器（`scripts/aigc_check.py`）默认未启用：未配置时返回 `SKIPPED`，
不发请求也不写证据，不进入任何门禁。级别与配置见
[references/aigc-detector-spec.md](references/aigc-detector-spec.md)。

## Agent 职责

| Agent | 职责 | 机器交接物 |
| --- | --- | --- |
| `story-builder` | 大纲、章节蓝图、场景、伏笔与人物弧光设计、阶段复盘 | `blueprints/<chapter-id>.md` |
| `story-writer` | 起草正文和哈希校验的窄范围回修 | `chapters/<chapter-id>.md` |
| `quality-checker` | 文本诊断、结构化审查证据与精修四轮记录 | `reviews/<chapter-id>-text.md` |
| `hook-inspector` | 跨章连续性和引擎审查证据 | `reviews/<chapter-id>-engine.md` |

## 参考资料地图

- [novelforge.md](novelforge.md) — 可执行工作流与门禁顺序
- [references/story-genesis.md](references/story-genesis.md) — 故事筑基与规模承载力评估规范
- [references/engine-contract.md](references/engine-contract.md) — 引擎契约与启用规则
- [references/engine-distillation.md](references/engine-distillation.md) — 叙事引擎提炼与构建规范
- [references/project-profile-spec.md](references/project-profile-spec.md) — 项目自有选择
- [references/story-memory.md](references/story-memory.md) — 文件型记忆与 Context Ticket
- [references/state-machine.md](references/state-machine.md) — 章节状态机
- [references/character-design.md](references/character-design.md) — 角色档案、弧光四要素与压力累积模型
- [references/naming-methodology.md](references/naming-methodology.md) — 跨题材通用实体命名因果构词方法论
- [references/blueprint-template.md](references/blueprint-template.md) — 蓝图字段
- [references/quality-checklist.md](references/quality-checklist.md) — 结构与告警检查
- [references/settlement-spec.md](references/settlement-spec.md) — 结算规格、伏笔生命周期与收束门槛
- [references/project-override-spec.md](references/project-override-spec.md) — 可选项目策略
- [references/aigc-detector-spec.md](references/aigc-detector-spec.md) — 可选 AIGC 检测器契约与判定级别
- [references/book.md](references/book.md) — 命令与 CLI 参考
