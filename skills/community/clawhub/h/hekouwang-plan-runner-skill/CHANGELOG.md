# 变更记录

## 0.6.2 — 2026-12-24

- `plan_hook.py` 熔断计数改为 PostToolUse 与 Stop 共用：抽出 `error_fingerprint()` / `should_block()`，同一错误集合指纹累计反馈/拦截达到 `max_blocks`（默认 2）后不再阻断（含 Codex PostToolUse 的 `decision: block`），错误集合变化后自动恢复；Plan 变为无错误时重置计数。
- 描述与 summary 补全校验范围披露：宿主 Hook 默认只处理 `v0.5-strict` Plan；`.harness` 门禁默认 strict-only、可选 `--all` 全量校验；手动 `plan_check.py check` 默认全量检查。
- `tests/test_plan_hook.py` 更新熔断用例为 post/stop 共享计数语义，并新增 Codex PostToolUse 达上限后停止阻断及错误集合变化后恢复的用例。

## 0.6.1 — 2026-12-24

- 修复 `plan_hook.py` 状态清理可能误删无关文件的问题：自清理改为归属校验，只在自身 `sess-<24位哈希>.json`（含对应 `.tmp.<pid>`）状态文件超过 200 个时，删除其中 48 小时前的旧文件；目录内其他文件、目录与软链一律不碰。`save()` 仅在新建状态目录时设 0700，不再改写已有 `--state-dir` 的权限。
- 补充 Hook 披露：`plan_hook.py` 帮助文案、模块说明与 `SKILL.md` / `README.md` 明确状态文件存会话哈希文件名、触碰过的 Plan 路径与计数，不存正文或提示词；说明自清理范围与 `--state-dir` 勿指向共享目录。
- 修正描述与行为一致性：移除「硬阻断」绝对表述，明确 Hook 仅对带 `v0.5-strict` 且存在确定性校验错误的 Plan 阻断，同一错误集合指纹最多拦截 `max_blocks`（默认 2）次后熔断放行以防会话死循环；CI 式硬失败用 `harness_plan_gate.sh`。
- `tests/test_plan_hook.py` 新增状态清理用例：锁定只删 48 小时前的自身状态文件，无关文件与目录不受影响。

## 0.6.0 — 2026-12-23

- 想法池 `backlog.md` 模板（4.1）改为 Markdown 表格（`序号 | 想法记录 | 关联进展`）：「想法记录」保留用户原始表述，不堆评审长文、代码路径或测试清单；「关联进展」回链整理出的过程文件。
- 新增「评审想法池」闭环规则：实现可行性、优缺点与方案取舍统一写进 `plans/` 下的 4.4 逐项审核 Plan（全为纯枚举 `待审核`，待选方案写「待选门禁」，详情按新排版规范组织），想法池只回链；想法在 Plan 中拍板立项或 S 事项完成后删除对应行并重排序号。第 9 节触发示例新增「评审想法池」，并同步「整理进 Plan，我逐个审核」。
- 4.4 新增第 6 条「审核项详情排版与机器兼容」规则及结构化模板：`>` 核心结论引用块 + `####` 四级小标题分区 + 方案对比表/产品规则矩阵 + 粗体引导短列表；禁止详情内部 `###` 三级标题与 `- 状态` 行；明确 `- 验证记录：` / `- 决定记录：` 等记录行必须用不加粗的纯前缀（保证哈希排除与 `PR009` 识别），`####` 标题与记录行不参与契约哈希。
- 明确分组多行 `- 涉及：`（如 `- 涉及：界面 — \`a/b.svelte\``）与 `PR008` 的兼容契约：标签前缀不可改名、反引号只包文件路径、多行取并集；已生成 Prompt 后修改详情非记录行需整段重生成 Prompt 并 `refresh-hash`。
- `README.md` 同步版本号与上述规则说明；`tests/test_plan_check.py` 新增用例锁定富文本详情排版、多行分组 `- 涉及：` 的 `PR008` 冲突识别与依赖放行、纯前缀记录行哈希排除及错误写法拦截。

## 0.5.0 — 2026-12-22

- 新增「逐项审核模式」（`SKILL.md` 4.4）：面向「整理进 Plan 我逐个审核」场景，提供任务与审核总表 + 活跃详情 + 暂缓/已否决存档模板；状态限定 6 个纯枚举且只存于总表一处。
- 确立状态单源与禁止手写派生计数/快照句规则：常规模式以执行清单复选框为唯一任务状态存放点，禁止文件头或详情复述逐任务状态，禁止写「共 N 项 / 一次审完 N 项 / 按下面 N 批 / 全部编号均」等易过期计数句；缩小范围必须先改一句话描述再同步正文，禁止括号补丁式双口径。
- 新增包内脚本 `scripts/plan_check.py`（Python 标准库、零第三方依赖）：`check` 严格只读支持文件、目录（含 `OVERVIEW.md` 链接核对）与 stdin、`--json` 机器输出和稳定规则码 `PR001`–`PR011`；拦截状态多源、未收敛待选门禁、同文件写入无依赖冲突（按传递依赖闭包排序，并拦截依赖环）、完成缺验证记录、孤儿详情与暂缓项超长等问题。
- Prompt 引入契约哈希：绑定计划契约视图（锁定边界、任务契约、有效批准集合）与 Prompt 正文，进度回写（`- 验证记录` 与勾选状态）不误报过期；任何局部手改 Prompt 或改契约后未整段重生成都会被 `PR004` 拦截。`refresh-hash` 在非哈希检查与任务覆盖全部通过后才写入哈希，失败不改文件。
- 更新执行规则第 6 节为固定四步变更流程（改单源与一句话 → 整段重写 Prompt → `refresh-hash` → `check` 0 错误后才汇报），并补充对应触发示例。
- 新增宿主 Hook 自动门禁（方案 B，`scripts/plan_hook.py`）：`post` / `stop` 入口按各宿主真实协议适配 Kimi Code（`updatedToolOutput`、Stop 退出码 2 + stderr）、CodeBuddy（`additionalContext`、`decision:"block"`）、千问/Qwen `~/.qwen`（`additionalContext`、`decision:"deny"`）、Cursor CLI 原生（`additional_context`、`followup_message`、`loop_limit`）、Grok agent-host 接管入口（`additionalContext`、`decision:"block"`，覆盖 `cursor-agent` 指向 `~/.grok/bin/agent-host` 的环境）与 Codex（`PostToolUse`/`Stop` 的 `decision:"block"`）。
- 新增 `.harness` 门禁包装脚本 `scripts/harness_plan_gate.sh`（方案 A）：可直接接入项目 `.harness/scripts/verify.sh`，无 `.plan-runner` 时跳过返回 0，支持 `--all` 全量模式。
- 引入 strict 标记 `plan-runner: v0.5-strict` 与 `plan_check.py check --strict-only`：Hook 与默认 `.harness` 门禁只拦截带标记 Plan，历史旧格式计划不被误伤；4.2、4.4 模板默认带标记。`plan_check.py --json` 的 summary 新增 `skipped_untagged` 字段（只新增不改义）。
- 防死循环与 fail-open 保障：`stop_hook_active`、`loop_count`/`loop_limit`、会话级错误集合指纹熔断（默认同指纹最多拦 2 次后熔断至错误集变化）；脚本异常或配置缺失静默放行；状态仅写临时目录 0600 权限文件（只存路径与计数）；支持 `PLAN_HOOK_DEBUG=1` 诊断输出。
- Codex 信任门处理：明确 Codex 非托管 Hook 需用户在 `/hooks` 人工信任，脚本不伪造 `config.toml` 的 `trusted_hash`。
- 前置运行时新增 `python3`（仅标准库）与 `bash`；新增标准库测试 `tests/test_plan_check.py`、`tests/test_plan_hook.py`（六宿主协议、strict 隔离、防循环、熔断与 fail-open 等）与 `tests/test_sync_workbench_hooks.py`（可选校验本机 `~/.user-agents/sync-plan-hooks.py` 合并幂等与保留原配置）。

## 0.4.1 — 2026-12-17

- 更新甘特图模板的水平留白配置：`leftPadding: 16`、`rightPadding: 8`，充分利用正文与专注查看画布宽度。
- 同步阅读器甘特图版式细节：分段卡片铺满画布宽度、卡片左右留白 `clamp(20px, 2.4vw, 28px)`、分段内上下各 `8px`、分段间距 `6px`；按容器宽度原生渲染并始终保留专注查看入口。
- 明确模板不要用空任务或额外 `leftPadding` / `rightPadding` 模拟卡片外侧留白。

## 0.4.0 — 2026-12-17

- L 级总览新增里程碑开始日期、完成/状态日期与 Mermaid 时间甘特图模板。
- 明确实际执行区间、同日任务、暂停/规划/调研状态节点和未来目标日期的图表口径。
- 甘特图模板增加行高、行距、留白和双日刻度设置，降低密集里程碑的视觉拥挤。
- 里程碑状态、归档链接、日期或甘特图变化后必须同步更新总览。

## 0.3.0 — 2026-12-12

- 新增按需生成 Agent 执行 Prompt：规划确认后写入 Plan 固定区块，并在回复中完整输出可复制文本。
- 固定执行授权、项目上下文、任务契约、执行策略、共同约束、集成验收和结果回报结构。
- 多个独立任务默认生成主 Agent + 多子代理并行模式，明确子代理授权、文件所有权、依赖顺序和串行降级。
- 增加 Prompt 质量检查、版本更新和安全边界；生成 Prompt 不自动启动实现。

## 0.2.2 — 2026-12-10

- 显示名统一为“会勇禾口王·项目规划执行流程管家”。
- `tags` 改为 YAML 列表，兼容 SkillHub 元数据解析。
- 补充 ClawHub `metadata.openclaw.requires.bins: [git]` 依赖声明。
- 描述补充“只使用本机全局 Git ignore”，避免能力披露缺口。
- README 移除对包外体检脚本的直接调用，改为外部工具说明。
- 许可文件改为 `LICENSE.md`，兼容 SkillHub 文件类型白名单；README 补充 Git 前置条件。

## 0.2.1 — 2026-12-10

- 统一名称为“会勇禾口王项目规划执行流程管家”。
- 收窄触发范围，只服务需要跨会话推进的项目事项。
- 增加任务真源优先规则，避免与项目既有任务清单重复。
- 明确断线续跑优先处理 `[~]`，验证通过后才标记 `[x]`。
- 修正 L 级总览中未建立里程碑的写法，禁止假路径。
- 明确 `.plan-runner/` 只加入本机全局 Git ignore，不修改项目 `.gitignore`。

## 0.2.0 — 2026-12-10

- 项目规划执行流程初始版本。
- 支持五阶段、S/M/L 分级、过程文件模板与归档。
