---
displayName: 嵌入式AI协作治理器
name: embedded-ai-governance
description: "Team-level AI coding governance for embedded projects: rule derivation, component catalog, header contracts, layer-dependency CI gates and review checklist."
version: 1.0.6
license: MIT-0
examples_en:
  - How to keep embedded code consistent when the team uses different AI models
  - Generate one AI rule source and sync it to Claude and Cursor
  - Check for layer violations such as App calling HAL directly
---



# 嵌入式 AI 协作治理器

## 什么时候用

**触发场景**：团队里几个人用不同的 AI 模型（Cursor / Copilot / Claude / 通义 / DeepSeek）写嵌入式代码，
几个月后代码量涨得快、项目却越来越难读——命名风格不一、错误码三套、两个 FIFO、
应用层直接调 HAL、中断里用了阻塞接口。

**核心判断**：问题的根源不是"模型不统一"，而是**项目没有给 AI 提供足够明确的约束**。
模型可以多样，但规则、上下文、接口和检查关卡必须统一。
AI 输出 ≈ 你给的上下文 + 模型自己的默认习惯；压缩模型"自己猜"的空间，输出就一致。

**边界**：本技能管**事前约束 + 提交门禁**（团队协作层）。
单文件的死机风险审查（ISR 阻塞、volatile、越界）由 `embedded-code-reviewer` 的 27 条规则管；
寄存器写入核验由 `embedded-register-verify` 管；故障定位由 `embedded-debug-trees` 管。
**不重叠，是上下游关系。**

## 五道防线与工具对应

| 防线 | 解决什么 | 本技能提供 |
|---|---|---|
| 1 · 规则文件 | 模型默认值自由发挥 | `scripts/gen_rules.py` + `templates/rules-master.md` |
| 2 · 项目上下文 | 重复造轮子 | `templates/component-catalog.md` + `templates/prompt-template.md` |
| 3 · 架构与接口 | 越层耦合、接口被改坏 | `templates/header-contract.h` + `scripts/check_layers.py` |
| 4 · 工具关卡 | 写错了进仓库 | `scripts/check_layers.py check` + `scripts/gen_rules.py check`（CI 门禁） |
| 5 · 人工评审 | 看似合理实则不适合的嵌入式代码 | `references/review-checklist.md` |

## 落地顺序（ newcomer 照着走）

### 第一步：建规则文件（10 分钟）

```bash
python scripts/gen_rules.py init --root <项目根>
```

在用户项目里生成 `docs/ai-rules.md`（唯一真源，不随包分发）+ 派生到 5 个主流工具位置。规则文件只写三类内容：
**硬性禁止项**（禁止动态内存/禁止 ISR 阻塞/禁止越层/禁止改接口）、
**项目约定**（命名/错误码/日志/类型）、**环境信息**（芯片/RAM/Flash/RTOS/编译器/看门狗）。
几十行就够，长篇规范会让模型抓不住重点。

**硬纪律**：派生文件头部有 `AUTO-GENERATED` 标记，不要手改；改主规则后 `sync` 重新派生。
`scripts/gen_rules.py` 遇到非本工具生成的文件**拒绝覆盖**（不删用户已有的工具规则文件）。

**项目里已经有手写的工具规则文件怎么办？** 用 `adopt` 显式认领：

```bash
python scripts/gen_rules.py adopt --root .   # 原文件备份为 .bak，内容换为主规则派生
```

这一步必须人主动执行——工具绝不擅自覆盖手写文件。`adopt` 之后该文件纳入漂移管控。
不认领也行：手写文件永久豁免漂移检查，只是享受不到"一处改、处处同步"的好处。

CI 里加漂移检查，`scripts/gen_rules.py check` 发现任一**受控派生文件**与主规则不一致就退出码 1。

### 第二步：填组件清单（持续维护）

复制 `templates/component-catalog.md` 到 `docs/component-catalog.md`，
按你们项目实际补齐：环形缓冲、CRC、软件定时器、状态机、日志、错误码……
每条写清头文件路径、核心接口、适用场景、不适用场景。
**新增公共组件时同步更新**——清单不更新，AI 就继续造轮子。

### 第三步：统一提问模板

把 `templates/prompt-template.md` 放进团队知识库，要求提问时粘贴：
规则文件 + 相关头文件 + 一个风格良好的同类模块 + 运行上下文（任务/ISR/初始化）。
第 3、4 条最关键：贴头文件让模型按现有接口写，说清运行上下文让它注意中断安全。

### 第四步：定头文件契约

用 `templates/header-contract.h` 做模板。头文件由人设计评审，AI 只填 .c 实现。
注释里写清四件事：阻塞性、线程安全、ISR 可否调用、满/错时返回值。
规则里写明 **AI 不得修改已有头文件的对外接口**，要改只提建议、走单独评审。

### 第五步：上门禁

```bash
python scripts/check_layers.py sample --out config/layers.json   # 生成配置样例，按项目改
python scripts/check_layers.py check --root . --config config/layers.json
python scripts/check_layers.py check --root . --config config/layers.json --format md
```

按 `prefix` 把目录映射到层（App/Service/HAL/Driver），`allow` 写该层可依赖的下游层。
扫所有 `.c/.h/.cpp` 的 `#include`，越层就报文件名+行号+源层+目标层，退出码 1。
标准库和 RTOS/厂商库头在 `external_ok` 里白名单，不参与判层；
识别不出的 include 记 unknown 默认不报（`--strict-unknown` 才报）——**宁漏勿误**。

配置写错会**明确报错（退出码 2）而非静默全绿**：空 layers、无名层、重复层名、
层无 prefix、`allow` 引用未定义层、非法 JSON 都会被拦。这条很重要——
最危险的失败模式不是报错，是"检查全过但其实什么都没查"。

其它已处理的边界：条件编译死分支（`#if 0`/`#elif`/`#else`，含嵌套）不算依赖；
注释里的伪 include 不算依赖；相对路径 `../hal/gpio.h` 会归一化到项目根再判层。

**两个已修的坑**：
- 白名单里的词若与内部层名重名（如 `external_ok` 里写 `hal`/`driver`，而项目也有 HAL/Driver 层），
  判层优先于白名单——否则指向这两个层的 include 会被当成外部库跳过，检查静默失效。
- 同层引用（如 `driver/ringbuf.c` 包含 `driver/ringbuf.h`）天然合法，不必在 `allow` 里写自己。

**存量项目用基线**（文章说的"新代码不再变乱，老代码分批整改"）：

```bash
python scripts/check_layers.py baseline --root . --config config/layers.json --out config/baseline.json
python scripts/check_layers.py check --root . --config config/layers.json --baseline config/baseline.json
```

先把当前越层存成基线，之后只报**新增**越层。基线按"文件+源层+include+目标层"匹配，
忽略行号——无关改动导致行号漂移不会把老问题误报成新的。存量清理完就删基线，回到全量检查。

提交前完整门禁链：

```bash
python scripts/gen_rules.py check --root .                          # 规则未漂移
python scripts/check_layers.py check --root . --config config/layers.json  # 无越层
python <embedded-code-reviewer>/reviewer.py <changed_file>          # 无死机风险
python <embedded-register-verify>/verify.py check <file> --chip <型号>  # 寄存器写入合法
```

### 第六步：评审环节换看法

按 `references/review-checklist.md` 的七项过一遍：中断安全、并发保护、实时性、
资源占用（**局部大数组撑爆任务栈**是最容易放过的一项）、重复实现、边界处理、硬件细节。

三条提交纪律：**标注 AI 参与程度**、**谁提交谁负责**、**看不懂的代码不允许提交**。

## 常见误区（对照自查）

1. **"统一用一个模型就好了"** —— 同一个模型面对不同人的不同提问方式，照样写出风格各异的代码。
2. **"规则文件写得越全越好"** —— 太长模型抓不住重点，关键禁止项会被淹没。短而精，其余交给工具和范例。
3. **"AI 写的代码很规范，不用细看"** —— "规范感"最容易让人放松警惕；看着整齐不代表在你的硬件/RTOS/实时性要求下正确。
4. **"让 AI 评审 AI 就够了"** —— 生成和评审用同一套思路，硬件时序和项目历史约定它发现不了，最终靠人。
5. **"项目已经乱了只能推倒重来"** —— 不必。先让新增代码统一，存量分批整改。

## 资源

- `scripts/gen_rules.py`：规则文件派生与漂移检查
- `scripts/check_layers.py`：分层依赖检查
- `templates/rules-master.md`：主规则模板
- `templates/component-catalog.md`：组件清单模板
- `templates/prompt-template.md`：提问模板
- `templates/header-contract.h`：头文件契约模板
- `references/review-checklist.md`：人工评审检查表
