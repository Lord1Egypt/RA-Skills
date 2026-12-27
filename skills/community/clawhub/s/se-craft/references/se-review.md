# se-review 只读审查

先完整读取本指南，再单独开始取证。不要把状态预览与加载指南并行执行。审查阶段只读。建议写在回复中，保留项目文件、符号链接、暂存内容、依赖与生成物。用户另有明确的修改要求时，把实施和验证作为独立步骤。

从首次预览到补查 HEAD 和最终复核，每次差异检查都用 `git --no-optional-locks diff --no-ext-diff --no-textconv` 加所需范围，禁用外部差异程序与文本转换器。状态查询用 `git --no-optional-locks status`，避免可选的索引刷新。依据见 [Git 差异选项](https://git-scm.com/docs/git-diff)与[后台状态查询](https://git-scm.com/docs/git-status#_background_refresh)。这些选项不能保证所有 Git 元数据不变。

## 锁定审查对象

先读适用的项目指令、需求、架构决策和已有审查规则。用户指定的文件、补丁、提交或范围优先。分别核对“需求是否实现”和“实现是否符合项目约定”。缺少规格时说明可核实的范围。

| 对象 | 取证方法 |
| --- | --- |
| 当前未提交工作 | 在仓库根分别查 `git --no-optional-locks diff --no-ext-diff --no-textconv --cached`、`git --no-optional-locks diff --no-ext-diff --no-textconv` 和 `git ls-files --others --exclude-standard -z`。读范围内的新文件，复核最终工作树，避免把暂存后又修正的问题报到最终版本。 |
| 仅暂存区 | 只审 `git --no-optional-locks diff --no-ext-diff --no-textconv --cached`。用 `git cat-file blob :路径` 读索引中的规格和上下文。只报本次暂存引入或放大的问题。基线也缺少的功能，若本次未承诺交付，不因本地有未跟踪文件就判为漏提交。 |
| PR 或已提交分支 | 确认基线与目标引用。PR 通常看 `git --no-optional-locks diff --no-ext-diff --no-textconv BASE...TIP`，明确指定两个端点则比较两个快照。用 `git cat-file blob TIP:路径` 读目标版本的规格、入口和测试，排除本地改动。 |
| 目录、文件或粘贴片段 | 按给定内容检查。无基线时只报告现状，不推断引入时间。片段无路径时用符号、相对行号或短摘录定位。 |

缺失引用、命令失败、没有差异分别报告。只在范围明确包含工作区时合并未提交内容。对变更审查，区分新增或放大的问题和既有问题，指出改变行为的具体行。

## 选择证据

- 先读[裁决顺序与严重级](precedence-and-severity.md)。按问题选择一种或两种视角。
- **macro** 沿入口、读写点、资源释放和依赖方向追一条真实业务路径，参照[模块深度与坏味道](module-depth-and-smells.md)。仅在查看当前工作树且有 Git 历史时，可用[热点脚本](../scripts/hotspots.py)定位候选。从技能根目录运行 `python3 scripts/hotspots.py --repo "/仓库绝对路径" --since 180.days --top 20`。按实际语言选用 `--ext`，需要时用 `--path` 缩小到子目录。热点混合 HEAD 历史与当前行数，禁用于暂存区或 PR 快照。非零退出需列漏读或执行错误，部分结果只作线索。空结果、浅克隆或无法执行时，从入口和依赖图继续。
- **micro** 沿输入、分支、失败、并发时序和可见副作用检查，再看[坏味道](module-depth-and-smells.md)与[测试价值](testing-value.md)。涉及相应代码时加载 [Flutter / Dart](stacks/flutter-dart.md) 或 [Android / Kotlin](stacks/android-kotlin.md)。其他语言依据项目版本、测试和可查证的语言约定。
- 优先复用已有分析结果。只运行能确认符合只读范围的非交互检查，保留退出状态和错误。会改写文件、安装依赖或触发外部任务的命令跳过，继续静态取证。工具报告仍需检查触发条件与实际影响。

## 交付

1. 按影响排序。每项写清级别、文件行号、触发输入或事件顺序、实际与预期的差异、最小修复及可区分修复前后的验证方法。合并同一根因，标出影响位置。
2. 找不到可达调用、配置或必要运行证据时，列为「待核实」并指出缺口。没有确认的缺陷就直说。无需为了填表列出风格意见或总分。
3. 交代覆盖范围和有意义的验证结果。通过用 `PASS`，运行失败用 `FAIL`，未执行用 `NOT_RUN`，缺少前提无法执行用 `BLOCKED`。避免用局部结果替整个项目背书。
