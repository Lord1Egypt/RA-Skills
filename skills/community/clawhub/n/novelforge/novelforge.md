---
name: novel-workflow
description: "通用长篇小说创作主流程：项目初始化、结构化大纲、章节蓝图、上下文编译、正文、审查、结算与原生 Wiki 构建。"
---

# Novel workflow

## 语言约定

本 Skill 的人机交互统一使用简体中文。命令、路径、JSON 键名、状态枚举和程序错误码
保持原样，以保证脚本兼容；其余说明、审查、交接和写作建议均用中文输出。

题材、作者、语言、章节长度和世界观由项目决定。项目可以选择一个或多个
Narrative Engine；Engine 的方法只在当前状态满足适用条件时激活。所有机器状态由
`scripts/novelforgectl.py` 管理。

## 0. SOP 流水线执行模型 (Pipeline Execution Model)

整套创作被组织为**可复用、可中断、可恢复的标准作业程序 (SOP 流水线)**，由系统统一协调并自动推进。

流水线标准阶段流转：

```text
INIT (项目初始化与 Wiki 脚手架创建)
  → BLUEPRINT (蓝图设计与校验)
  → CONTEXT (显式依赖编译与上下文锁定)
  → DRAFT (正文起草)
  → REVIEW (质量质检与引擎审查)
  → SETTLEMENT (事实结算与 Wiki 事实更新)
  → DELIVERY (Wiki 校验与交付)
```

用户只需用自然语言（如「写第1章」「继续写下一章」）发起指令，Agent 通过统一流水线调度器自动推进：

```bash
python3 scripts/novelforgectl.py pipeline advance <project-root> [chapter-id]
```

- **自动执行**：每当创作产物就绪（如蓝图已编写、正文已完成、审查已通过），流水线自动校验并推进所有确定性门禁。
- **可中断机制 (Interruptibility)**：
  - 当缺少必要创作产物（蓝图缺失、依赖未登记、正文未起草）、质检未通过且两轮补丁预算耗尽（见 0.4）、或用户主动发出暂停指令时，流水线会安全中断，将当前状态与原因持久化保存至 `.novelforge/state/pipeline.json`。
- **可恢复机制 (Resumability)**：
  - 用户随时可以通过自然语言「继续」「恢复」唤醒流水线（执行 `pipeline resume` 或 `pipeline advance`），系统基于文件哈希校验已有阶段产物，从中断点继续推进。
- **状态感知**：
  - 随时可通过 `pipeline status` 获取流水线当前阶段、待办事项与阻塞原因：
    ```bash
    python3 scripts/novelforgectl.py pipeline status <project-root> [chapter-id]
    ```

## 0.1 故事筑基与立项 (Story Genesis & Inception SOP)

对于新书立项或全新故事构建，系统提供专用的**故事筑基 SOP**（详见 [references/story-genesis.md](references/story-genesis.md)）。
在动笔前，Agent 引导作者或根据投喂资料完成：
1. **题材与基调对齐**：29 个主流题材映射与复合题材（7:3 规则）；
2. **规模梯队设定**：短篇 (`short`)、中短篇 (`novella`)、中长篇 (`standard`) 或宏大长篇 (`epic`)；
3. **承载力理性诊断**：
   ```bash
   python3 scripts/novelforgectl.py project assess-capacity --scale <tier> --words <count> [--ranks <r>] [--factions <f>]
   ```
   诊断动力不足（“小马拉大车”）与设定过度（“大马拉小车”）。
4. **总纲与项目画像落盘**：
   ```bash
   python3 scripts/novelforgectl.py project init <project-root> --genre <genre> --scale <tier> --words <count>
   ```

## 0.2 作品级阶段 (Book-level stages)

章节流水线之上还有一层全书进度，按固定顺序推进：

```text
立项 → 规划 → 创作 → 收束 → 精修 → 定稿
```

- **立项**：故事筑基、题材对齐、规模承载力诊断与项目画像落盘。
- **规划**：总纲、分卷大纲与阶段终点确定；人物弧光四要素（目标、转折、代价、归宿）绑定章节。
- **创作**：章节流水线逐章推进（蓝图 → 上下文 → 正文 → 审查 → 结算），按复盘节奏穿插章组复盘。
- **收束**：核心伏笔全部兑现、主线闭合、人物归宿已审。核心伏笔即带**必收标记**的
  伏笔，必须在**兑现窗口**内以正文证据兑现（见
  [references/settlement-spec.md](references/settlement-spec.md) 伏笔生命周期与收束
  门槛）。任一项未满足时禁止收束通过。
- **精修**：结构、人物、节奏、语言四轮精修（见 [references/quality-checklist.md](references/quality-checklist.md) 与 quality-checker Agent 规范）。
- **定稿**：精修产生的修订全部完成，受影响证据复验通过，全书校验无过期项。

阶段推进的硬性前提：相关产物齐备、审查与结算证据有效且不过期。任何 `STALE`、缺失或哈希不匹配的证据都会阻止推进，并在对应的 `book advance` 或 `pipeline status` 中报告原因，不得静默跳过。阶段查询与转换的具体命令见 [references/book.md](references/book.md)。

## 0.3 意图路由与统一入口 (Intent routing)

读写正文、改写与补伏笔共用统一入口，不允许绕过流水线的旁路操作：

| 用户意图 | 唯一入口 |
| --- | --- |
| 写新章 / 继续 | 章节流水线 `pipeline advance`（story-builder → story-writer） |
| 读正文 / 查进度 | `pipeline status` 与 `chapters/<chapter-id>.md` 本身 |
| 局部回修（未结算章节） | 质检反馈的差值补丁经 `scripts/apply_patch.py`（受 0.4 预算约束） |
| 历史改写（已结算章节） | 历史回改流程（见 0.6），禁止就地补丁 |
| 补充伏笔 / 钩子 | story-builder 在蓝图登记稳定钩子 ID，经流水线推进落地 |
| 调整大纲 | 大纲调整流程（见 0.7），先差异预览再确认 |
| 质检 / 复盘 | quality-checker、hook-inspector 审查与 0.5 复盘 |

正文的唯一产物路径是 `chapters/<chapter-id>.md`。脚本兼容历史项目的 `chapters/<chapter-id>.txt` 与 `wiki/` 布局读取，但新写入一律使用该路径。审查交付物为 `reviews/<chapter-id>-text.md` 与 `reviews/<chapter-id>-engine.md`；机器凭证 `.novelforge/reviews/<chapter-id>-<kind>.json` 由脚本写入，不手工填。命令细节见 [references/book.md](references/book.md)。

## 0.4 回修预算与失败路由 (Patch budget)

- 每章的局部修订最多 **两轮** 差值补丁；每轮补丁合并后必须重跑完整检查，不得只重跑上一轮失败项。
- 两轮补丁后审查仍不通过时，停止补丁，问题升级为**蓝图复核**：story-builder 重新检查该章的目标、因果链、显式依赖与结算变量，产出修订后的蓝图，再恢复正文回修。
- 禁止第三轮补丁、禁止整章重写掩盖局部问题。补丁预算与升级结论要写入审查记录，保证可追溯。

## 0.5 复盘节奏 (Arc reviews)

复盘按三个粒度执行，成果是结构化复盘记录，归档于 `.novelforge/state/book.json`（命名与查询命令见 [references/book.md](references/book.md)）：

- **章组复盘**：默认每 5 章或项目自定义的节点一次。
- **卷末复盘**：每卷结束时一次。
- **终局复盘**：收束前一次，作为「收束」阶段的输入证据。

每次复盘必须覆盖：主线与支线的实际推进（对照计划）、节奏（紧张与停顿的分布）、剩余篇幅（对照目标字数与规模梯队）、主题一致性，以及人物弧光的计划与实际偏差（见 [references/character-design.md](references/character-design.md)）。
弧光偏差必须写入下一章蓝图（承载计划节点或显式修订计划），不允许静默漂移。
复盘发现的**阻塞项**必须解决后才能继续推进章节流水线；非阻塞项登记为后续章节的调整依据。

## 0.6 历史回改 (Historical revision)

对已结算（`SETTLED` / `DELIVERABLE`）章节的任何改动都属于历史回改，只能走隔离流程：

```text
preview（只读预览：受影响范围 = 目标章 + 其后所有已结算章节，含历史基线检查）
  → confirm（快照项目、创建隔离副本、在副本内失效受影响范围）
  → 在隔离副本内改写目标章正文
  → resume（按原顺序重建受影响章节，需要新审查或结算提案时可中断、可恢复）
  → verify（确认旧事实无残留、重复恢复不重复结算）
  → 切换回项目
失败或放弃 → rollback（只恢复本次回改变更，不动其他内容）
```

硬性规则：

- `scripts/apply_patch.py` 会拒绝就地补丁已结算章节，必须先经 `confirm` 进入隔离副本。
- 受影响范围默认从目标章起顺序重审、重新结算，不自动重写后文正文。
- 缺失历史基线的旧项目禁止重建，脚本会报告原因；禁止用猜测补基线。
- 切换前必须 `verify` 通过；失败时保留原稿与账本，走 `rollback`。

## 0.7 大纲调整 (Outline replan)

大纲变更永不静默生效：

1. **preview**：只读列出蓝图差异与影响面（受影响的计划与上下文），不落盘。
2. **confirm**：确认后仅失效受影响章节的蓝图计划与上下文，未受影响章节保持不变。
3. 触及已结算事实的调整不在 replan 内应用，自动**转入历史回改**（见 0.6）处理。

## 1. Project initialization

初始化只创建空的文件型状态目录、审计日志、蓝图目录、章节目录和 Wiki 目录，
并把内置 Jin Yong Engine 作为可替换的初始 engine 配置。它不会创建任何人物、
世界观或章节内容。
项目画像可以声明：

- 项目题材和格式。
- 启用的 Engine ID。
- 视角、语言和章节长度。
- 风格检测器及其 `warning` / `blocking` 策略。
- 事实源目录和自定义字段。

用 `engine install` 添加引擎，用 `engine use` 显式切换当前引擎；安装本身不
会改变当前项目的写作状态。

题材规则必须来自项目画像或显式 genre pack。

## 2. Outline and blueprint

每个章节蓝图是 `blueprints/<chapter-id>.md`，YAML frontmatter 至少包含：

```yaml
---
id: v01-c001
phase: scene
dependencies:
  entities: []
  hooks: []
  relations: []
  events: []
viewpoint: null
scene_types: []
state: {}
---
```

蓝图必须先通过 `blueprint validate`，再进入上下文编译。缺失依赖不能由 Agent
猜测补全。

## 3. Context compilation

`context build` 根据蓝图 ID 读取显式声明的人物、地点、物品、关系、事件和伏笔文件，生成
带正文哈希、依赖哈希和 Engine Snapshot 的 Context Ticket。严格只加载蓝图中显式声明的依赖集合，
不隐式扩散或猜测未声明的实体。

## 4. Draft and review

正文 Agent 只能使用有效 Context Ticket，产出章节正文和结构化提交元数据。正文写入
`chapters/<chapter-id>.md`，审查交付写入 `reviews/<chapter-id>-text.md` 与
`reviews/<chapter-id>-engine.md`（路径约定与命令见 0.3 和
[references/book.md](references/book.md)）。质检失败后的回修遵守 0.4 的两轮补丁
预算与蓝图复核路由。质量审查分成三类：

- 结构/事实审查：脚本硬门禁，检查状态、哈希、链接、时间线、关系和伏笔引用。
- 文学/风格审查：Agent 按当前 Engine Snapshot 输出带证据的 JSON；风格检测默认
  只产生 warning。
- 可选外部 AIGC 检测（默认关闭，契约见
  [references/aigc-detector-spec.md](references/aigc-detector-spec.md)）：
  ```bash
  python3 scripts/aigc_check.py check <project>/chapters/<chapter-id>.md --json
  ```
  项目已配置 `.novelforge/aigc/state.json` 或用户显式要求时执行；未配置时可跳过，不写证据、不阻塞；
  已配置时证据写入 `.novelforge/diagnostics/<chapter-id>-aigc.json`。检测结果
  只作为审查证据与退出码，不拦截 `review apply`。

正文可以使用心理描写、解释、留白或不同语言风格；是否推荐某种表现方式由项目
画像和 Engine 方法卡决定。

## 5. Settlement and memory

只有 `TEXT_PASS` 和 `ENGINE_PASS` 都完成后，才允许提交 Settlement。Settlement 写入
`settlements/<chapter-id>.md` 后由 `settlement apply` 绑定当前正文哈希，并记录：

- 发生的事件及其来源。
- 实体属性变化。
- 角色心理压力事件（`pressure_event` 累积至阈值后触发性格转变）。
- 关系和立场变化。
- 角色新获得或失去的知识。
- 伏笔的引入、推进、兑现或失效（状态迁移与正文证据规则见
  [references/settlement-spec.md](references/settlement-spec.md) 伏笔生命周期）。
- 时间和地点变化。

脚本以原子写入方式更新根目录对应设定分类文件夹（`characters/`, `locations/`, `items/` 等）下的实体 Markdown 文件（前置 YAML 元数据与 Markdown 正文叙事）并重建根目录 `index.md` 索引网络，同时在 `.novelforge/settlements/` 和 `.novelforge/audit.jsonl` 中记录机器账本。绝不进行双份投影。正文或蓝图改变后，相关上下文和 Settlement 自动标记为 `STALE`。已结算章节的
事后改动一律走 0.6 历史回改：不得就地补丁正文、不得直接改写结算文件、不得
让旧事实残留进重建结果。

## 6. Engine usage & Distillation

内置 `engines/jin-yong/` 是选择性方法卡集合，详见 [engine-contract.md](references/engine-contract.md)。
它提供人物因果、情感具象化、求变、长线根、道德选择、间接呈现、幻想与人性，
以及伏笔、节奏、双重回响、逆向规划、章末牵引、对话指纹和环境舞台等方法。
每章只接收满足 `phase`、`scene_types` 和 `requires` 的卡片。

用户可通过自然语言指令要求系统参考特定小说或文章生成新引擎。
系统自动提炼因果心智模型与场景技法卡（详见 [engine-distillation.md](references/engine-distillation.md)），
并调用底层构建器打包自校验引擎：

```bash
python3 scripts/novelforgectl.py engine distill <source-path> --id <engine-id> [--label <label>]
```

## 7. Completion gate

交付前必须执行：

```bash
python3 scripts/novelforgectl.py project verify <project-root>
python3 -m unittest discover -s tests -p 'test_*.py'
```

任何结构错误、事实冲突、过期哈希或缺失审查证据都会阻止交付。风格检测只有
在项目画像明确设为 `blocking` 时才阻止交付；AIGC 检测的任何级别都只产生证据
与退出码，不参与交付判定。

定稿还要求 0.2 的阶段前提成立：精修四轮（结构、人物、节奏、语言）记录齐备，
修订后受影响证据全部复验通过；收束门槛（核心伏笔兑现、主线闭合、人物归宿
已审）未满足时不得交付。各阶段查询与转换命令见
[references/book.md](references/book.md)。
