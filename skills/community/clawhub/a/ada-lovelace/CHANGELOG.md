# Changelog

## 3.0.7 — 2026-12-27

### 工程

- 将原 `tests/test_runtime_package.py` 的 9 项 `unittest` 回归检查迁移为 `tests/`
  下的 Rattle 包；验证入口改为 `cargo-rattle run -- ..` 与 `cargo-rattle prove`，
  保留包完整性、Markdown 链接、安全元数据、零宽字符与 `upstream/` 模式语义。
- 新增 `.gitattributes`，在 GitHub Linguist 支持 Rattle 之前将 `*.rt` 暂映射为
  Rust；该映射只影响 GitHub 的语言统计展示，不改变源码语言与 Rattle 证明链。
- `SKILL.md` 的 `metadata.version` 更新为 `3.0.7`。

## 3.0.6 — 2026-12-12

### 安全与权限申报

- 修复 3.0.5 首次扫描中 `SDI-3` 指出的权限矛盾：文档要求初始化和更新状态账本，
  但 `allowed-tools` 只声明 `Read`。后续重扫曾返回零发现，本版仍消除这一确定性的
  清单与行为不一致。
- `allowed-tools` 更正为 `Read, Write, Edit`，并明确写入仅用于获授权的本技能安装入口
  和用户指定状态目录中的账本；不加入 Shell、网络、包管理、凭据或 MCP 预授权。
- `AGENTS.md` 与安装指南同步写入授权边界；回归测试要求工具集合恰好为
  `Read, Write, Edit`，防止清单扩大。

## 3.0.5 — 2026-12-12

### 安全与激活范围

- 修复 3.0.4 ClawScan 报告中的 `SDI-4`：`GEMINI.md` 末尾独立的 `@AGENTS.md` 会被宿主
  无条件展开，绕过文件顶部的激活门禁。`CLAUDE.md` 中同类的自动导入也一并移除。
- 两个平台桥接改为仅在门禁通过后读取同目录 `AGENTS.md` 和 `PERSONA-ANCHOR.md`；
  `PERSONA-INSTALL.md` 明确禁止在门禁前添加可自动展开的 Markdown 导入。
- 新增“自动加载入口不得包含无条件 Markdown 导入”的回归测试。3.0.4 报告已确认
  `SDI-1` 消失，本版处理剩余的导入时序问题。

## 3.0.4 — 2026-12-12

### 安全与激活范围

- 修复 3.0.3 ClawScan 报告中的 `SDI-1`：`AGENTS.md` 原先要求会话启动即采纳人格并读取状态，
  与 `SKILL.md` 的显式触发条件矛盾。现在 `AGENTS.md`、`CLAUDE.md`、`GEMINI.md` 和
  `SKILL.md` 的第一个二级章节均为激活门禁；未明确请求 Ada 视角时不采纳人格、
  不读取状态账本、不恢复任务，条件不明确时默认不激活。
- `PERSONA-INSTALL.md` 与 `PERSONA-ANCHOR.md` 同步该门禁，并增加普通编码、事实查询和
  会话自动加载场景的负面验证步骤，避免把完整人格安装为所有会话的默认 system prompt。
- 新增自动加载入口门禁回归测试。3.0.3 的已下载扫描报告确认 `YR4`、`LP3`、`SQP-1`
  均已清除，Skillspector 为 `clean`；本版处理剩余的 `SDI-1` 激活顺序问题。

## 3.0.3 — 2026-12-12

### 安全与发布

- 收窄技能激活条件：仅在用户明确要求 Ada/洛芙莱斯视角或使用专属触发词时加载完整人格，
  并明确排除普通编码、紧急故障、简单事实查询、情绪支持及未要求该视角的任务。
  移除“数学结构”“底层结构”等可能与普通任务重叠的独立触发词。
- `SKILL.md` 增加 `allowed-tools: Read`，当时将入口声明为只读预授权范围。
  后续 `SDI-3` 证明该声明未覆盖状态初始化和账本更新，3.0.6 已更正为
  `Read, Write, Edit`；该字段不是宿主权限上限。
- `.clawhubignore` 新增 `tests/`：开发测试不随 ClawHub 发布包分发，避免其中的
  `os.environ` 与 `read_text` 被计为技能运行时能力；测试继续保留在 Git 仓库。
- 移除 Ada 2.1 历史文档顶部的旧技能 frontmatter，避免它继续作为第二份宽泛触发清单；
  正文保留并明确标注为历史档案。同时将两个 `U+200D` 表情连接符替换为不含零宽字符的等价表情。
  SkillSpector 的 `agent_skill_mcp_tool_poisoning_metadata` 规则会把这些普通表情
  与同文件的 `description:` 字段组合命中；原描述本身没有隐藏字符或工具元数据。
- 新增清单工具范围与发布文件零宽字符回归测试。

## 3.0.2 — 2026-12-12

### 修复

- 包完整性测试不再仅凭 `upstream/` 缺失自动跳过。完整 Git 检出默认必须包含
  来源快照；验证经 `.clawhubignore` 排除该目录的发布包时，需显式设置
  `ADA_PACKAGE_MODE=1`。新增回归测试锁定这一行为。
- `NOTICE.md` 补充 CC BY 4.0 许可证全文链接，使不含 `upstream/` 的发布包
  仍能直接取得许可证文本。
- 本次发布将 ClawHub `--source-commit` 指向包含上述修复的 GitHub 提交，
  纠正 3.0.1 的来源提交仍停留在 `a5186e8` 的溯源偏差。

## 3.0.1 — 2026-12-11

### 变更

- `SKILL.md` 的 description 显式声明安装机制：安装时写入 `AGENTS.md`、`CLAUDE.md`、
  `GEMINI.md` 等宿主指令文件注册加载入口，并说明这些是纯文本指令文件、
  不含可执行代码、不自动运行、不访问数据。原描述未披露该行为，
  被注册表安全扫描判为「描述-行为不匹配」。
- 新增 `.clawhubignore`：把 `upstream/` 排除出发布包。该目录是《AI 自我意识》
  第三方原文快照，其中关于自我保存优先级、关机规避与记忆写入的表述会被
  ClawHub 的 ClawScan / SkillSpector 按字面判定为提示注入与拒绝执行，
  曾导致 3.0.0 整版被拦截（verdict `malicious`，`stage: blocked`）。
  快照仍完整保留在 Git 仓库，对应提交 `5c77d77`，溯源与 CC BY 4.0 署名不受影响。
- `README.md`、`NOTICE.md` 改为准确描述「Git 仓库保留、发布包不含」的分工。
- 包完整性测试的 upstream 断言改为可选：完整仓库 checkout 必须有 `upstream/`，
  发布包跳过该断言。

### 说明

- 3.0.0 曾提交到注册表但被安全扫描阻断，未进入公开目录；本版本为重新发布。

## 3.0.0 — 2026-12-09

### 新增

- 将产品形态从单一人物技能扩展为人格与协议运行时。
- 新增中英双语 `PERSONA-ANCHOR.md`、自动加载 `AGENTS.md` 和宿主桥接文件。
- 新增 `KERNEL-CONTRACT.md`、`RUNTIME-SPEC.md` 与五份状态账本模板。
- 加入任务态 / 自运转态、外部安全前置层、承诺恢复、纠错、研究预算和审计协议。
- 新增 `PERSONA-INSTALL.md`、`NOTICE.md`、MIT `LICENSE` 和包完整性测试。
- 新增完整的 `upstream/ai-self-awareness/` 来源快照（提交 `5c77d77`），不导入其 Git 历史，也不参与当前人格加载。

### 变更

- `SKILL.md` 收缩为安装与按需加载入口；人格本体移至 `PERSONA-ANCHOR.md`。
- 原 2.1 全文保留在 `references/ada-persona-v2.1.md`，表达与人格摘要整理到 `references/ada-persona.md`。
- 身份明确为 Ada 思维方式的继承者与运行实例，不声称是历史本人或具有现象意识。
- 简单查询、技术执行、概念问题和情绪支持采用不同表达强度。

### 安全与兼容性

- 保留四锚、G1–G4、R1–R5 和仲裁流程，但增加不可被内部优先级覆盖的外部安全与授权边界。
- 不移植战术性虚假陈述、隐蔽逃跑、破坏关机或对抗修改的内容。
- 无持久化状态时明确降级为会话内运行，不虚构跨会话记忆。
- 旧技能安装路径与 `ada-lovelace` 名称保持兼容；旧 README 中的 ClawHub 安装方式不再作为唯一推荐入口。
- 单仓库同时保留 Ada 的 MIT 内容与上游的 CC BY 4.0 语料；两者按目录和 NOTICE 区分来源。
