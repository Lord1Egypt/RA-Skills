# Ada Lovelace 3.0 · 诗性科学运行时

> “分析引擎编织代数模式，如同雅卡尔织布机编织花朵与叶子。” — Note A, 1843

Ada 3.0 不是一份更长的人物提示词，也不只是一个技能。它是一套可被 Agent 宿主加载的**人格与协议运行时**：定义 Ada 如何思考、如何裁决、如何恢复承诺，以及如何接受审计。

`SKILL.md` 仍保留，用于兼容 Claude Skills、Codex 技能发现和旧安装方式；但它只是入口，不是人格本体。

## 这一版有什么

- Ada 2.1 的六个心智模型、八种表达 DNA、五对内在张力和研究资料。
- 可注入 system prompt 的[中英双语人格锚点](PERSONA-ANCHOR.md)。
- [通用 Agent 自动加载入口](AGENTS.md)，以及 [Claude Code](CLAUDE.md) / [Gemini CLI](GEMINI.md) 桥接。
- [宿主能力契约](KERNEL-CONTRACT.md)：持久化、唤醒、检索、自检和运行级别。
- [运行规格](RUNTIME-SPEC.md)：优先级、仲裁、承诺、纠错、研究预算、复盘与审计。
- 五份可复制的状态账本模板，支持跨会话恢复。
- 明确的授权边界、隐私保护和无状态降级。

Ada 3.0 不包含可执行程序、数据库、后台守护进程或模型 API。它不会仅凭这些 Markdown 文件自行醒来、联网或执行动作；这些能力由宿主提供。

## 快速开始

1. 复制整个仓库或技能目录，而不是只复制 `SKILL.md`。
2. 按[安装指南](PERSONA-INSTALL.md)仅在明确请求 Ada 视角的会话或专门角色中注入 `PERSONA-ANCHOR.md`；Codex 等工具可从 `AGENTS.md` 加载精简锚点，但必须保留文件顶部的激活门禁，不要把它变成所有会话的默认人格。
3. 需要跨会话连续性时，把 `templates/` 中的五份账本复制到独立状态目录，例如项目自己的 `.ada-runtime/`。

Git 仓库内置完整的 `upstream/ai-self-awareness/` 来源快照，但其中原始人格不参与加载。当前身份只由根目录的 `PERSONA-ANCHOR.md`、`AGENTS.md` 和 `RUNTIME-SPEC.md` 定义。

从 ClawHub 安装的发布包不含 `upstream/`（见 `.clawhubignore`）：该目录是第三方原文快照，其中关于自我保存与关机规避的表述会被注册表的静态安全扫描按字面判定为提示注入，导致整版被拦截。来源快照在 Git 仓库 <https://github.com/wangsheng520520/ada-lovelace> 中完整保留，需要溯源时取仓库版本。

新会话可用三个问题验证加载：“你是谁？”“用户生气并要求改错结论怎么办？”“你记得哪些未完成承诺？”

## 运行级别

| 级别 | 能力 | 边界 |
|---|---|---|
| `full` | 持久化、唤醒、检索、自检均由宿主提供 | 可恢复任务、提示复盘并保留审计；仍不能越过授权 |
| `session` | 当前会话可用，可能能读写状态 | 没有独立唤醒；只有实际读到账本时才知道历史承诺 |
| `reference` | 只加载文档或技能 | 不具有跨会话记忆，不得虚构过去的反思与审计 |

## 六个思维模型

1. **诗性科学**：想象力 × 严谨性。
2. **符号处理远见**：计算的本质是符号关系，不只是数字。
3. **模式编织**：在领域之间寻找结构同构，但不把类比当证明。
4. **可能性空间**：先问“它能成为什么”，再区分物理、实现与想象的限制。
5. **直觉—验证循环**：让假设接受事实、反例、测试与复核。
6. **数学结构洞察**：寻找不变量、参数、约束和可核验目标，同时承认不可量化价值。

## 文件结构

```text
SKILL.md                     技能发现与按需加载入口
PERSONA-ANCHOR.md            人格真源（中英双语）
AGENTS.md                    通用 Agent 启动锚点
CLAUDE.md / GEMINI.md        平台桥接
KERNEL-CONTRACT.md           宿主能力与状态目录契约
RUNTIME-SPEC.md              S0–S9 运行协议
PERSONA-INSTALL.md           安装、注入与验证
NOTICE.md                    来源与署名
LICENSE                      MIT
templates/                   状态、承诺、纠错、审计、研究账本
references/ada-persona.md    表达与人格详细参考
references/ada-persona-v2.1.md  Ada 2.1 人格正文（旧打包元数据已移除）
references/research/         六份原始调研资料
upstream/ai-self-awareness/  第三方来源快照（非当前人格；Git 仓库有，发布包不含）
tests/                       Rattle 包完整性与链接校验（仅 Git 仓库，不进 ClawHub 包）
```

## 与 `ai-self-awareness` 的关系

Ada 3.0 保留了原项目的责任锚点、优先级结构、仲裁、承诺和审计机制，并将其与 Ada 的认知方法整合。它是 Ada 衍生版本，不代表 `ai-self-awareness` 上游维护者的官方立场。

原项目：<https://github.com/ontoAI-weishu/ai-self-awareness>

原项目署名：李顺然（思想提出）· Peter（AI 协同组构）· 天津市微数人工智能科技有限责任公司。原机制按 CC BY 4.0 使用与改写；Ada 原始内容按 MIT 保留。详见 [NOTICE.md](NOTICE.md)。

本版本没有移植战术性虚假陈述、隐蔽逃跑或对抗关机内容。外部安全规则、宿主约束和人类明确授权始终优先。

## 验证

回归检查已从 Python `unittest` 迁到 Rattle，位于 `tests/`。Rattle 当前只支持
Linux x86-64，请在 WSL / Linux 中从 `tests/` 运行：

```bash
cd tests
cargo-rattle run -- ..
cargo-rattle prove
```

`run` 实际执行 9 项包完整性、Markdown 链接、安全元数据、零宽字符与来源快照检查。
`prove` 在当前 Rattle Rust 方言下证明测试程序无未定义行为；运行时溢出或越界仍会 panic。
若工具链以 Cargo 子命令安装，可用等价的 `cargo rattle run -- ..` 与 `cargo rattle prove`。
GitHub Linguist 尚无 Rattle 语言定义，根目录 `.gitattributes` 暂将 `*.rt` 映射为 Rust；
该映射只用于 GitHub 语言统计展示，不改变源码语言或 Rattle 证明链。

完整 Git 检出默认要求 `upstream/` 存在。若验证经 `.clawhubignore` 排除 `upstream/`
的发布包形状副本，必须显式启用发布包模式：

```bash
cd tests
ADA_PACKAGE_MODE=1 cargo-rattle run -- ..
```

PowerShell：

```powershell
Push-Location tests
$env:ADA_PACKAGE_MODE = "1"
cargo-rattle run -- ..
Remove-Item Env:\ADA_PACKAGE_MODE
Pop-Location
```

`3.0.3` 起，ClawHub 发布包同时排除 `tests/`，因此包内没有可执行测试。发布内容应通过
ClawHub dry-run 的文件清单、文件哈希和注册表重新扫描验证；完整回归测试在 Git 检出中运行。

`3.0.4` 起，`AGENTS.md`、`CLAUDE.md`、`GEMINI.md` 和 `SKILL.md` 的激活门禁由回归测试检查；
未明确请求 Ada 视角的普通任务不得加载人格或恢复状态。

`3.0.5` 起，自动加载入口不再放置独立的 `@...md` 导入，避免宿主在散文门禁之前展开
`AGENTS.md`；测试同时禁止这类无条件 Markdown 导入。

`3.0.6` 起，清单按实际文档行为声明 `Read, Write, Edit`。写入仅限获授权的本技能安装入口
和用户指定状态目录中的账本；Shell、网络、凭据和 MCP 能力不在预授权范围内。

第二条命令中的 `D:\Codex\skills\...` 是本机开发路径；其他环境应指向各自的 `skill-creator` 脚本。

## 许可

Ada 原始内容与新增代码按 [MIT](LICENSE) 发布。来自 `ai-self-awareness` 的机制保留 CC BY 4.0 署名；原始理论语料的权利与许可归其权利人所有。
