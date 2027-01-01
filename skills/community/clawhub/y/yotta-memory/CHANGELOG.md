# Changelog

## v1.0.8 (2027-01-01)

- **主口令与恢复钥匙红线（用户主权）**：SKILL.md「边界」新增「主口令与恢复钥匙（用户主权红线）」——AI 不得代设加密库 `init` / `migrate` / `reset-password` 的主口令，不得把主口令写进命令行参数、环境变量、对话或记忆；恢复钥匙生成后必须交到用户手里（`--recovery-key-out <用户指定文件>`），AI 只告知路径，不得读取、复制、留存或转述。`references/faq.md` / `references/trust-card.md` / `references/cli-reference.md` / `USER_GUIDE.md` 同步。
- **help caution**：`init --password-stdin`、`migrate --password / --password-stdin`、`reset-password --password / --new-password / --password-stdin` 与 `--recovery-key-out` 的风险提示补充「主口令须由用户本人设置，AI 不得代设」「恢复钥匙由用户本人接管」；行为不变。
- **非交互运行提示**：非交互来源（`--password` / `--password-stdin` / `YOTTA_MEMORY_PASS`）设置口令时，`init` / `migrate` / `reset-password` 在 stderr 追加同一提示；非 TTY 且无口令的报错也追加该提示。参数、退出码与 stdout 不变。
- 兼容性：记忆格式、索引格式、CLI 参数、MCP 工具和退出码不变；1.0.7 可直接升级。

## v1.0.7 (2026-12-26)

- **智能体主动装 CLI**：开工第 0 步改为版本不一致或 PATH 无 CLI 时由智能体直接执行 `npm i -g @yottameta/yotta-memory@<技能版本>`，不再把安装推给用户；仅全局安装确实不可用时用精确版本 `npx` 兜底并告知。明确普通安装器 / ClawHub / 渠道安装器安装后没有 `bin/`，只有实际存在随包脚本时才使用。
- **CLI help 补全**：`backup setup` 的 `--dir` / `--time` 与 `backup doctor` 的 `--id` 进入帮助模型；参数行为不变。
- **manifest 命名对齐**：`skill-manifest.json` 的 `after_milestone` 钩子改用 `require_action: remember_commit`，不再把动作名 `remember_commit` 声明为不存在的 MCP 工具。
- **渠道包文档与许可**：渠道副本提供 `LICENSE.txt` / `NOTICE.txt`，README 的许可链接与渠道说明同步，移除因白名单裁剪而失效的 banner 引用；npm / GitHub 仍保留 `LICENSE` 与 `assets/banner.png`。
- **特性文档补齐**：`references/cli-reference.md` 补 `index --stats` 与 `layout`；FAQ 收敛重复的迁移步骤与旧版本前缀；`USER_GUIDE.md` 修正 `reset-password --recovery-key` 的占位符。
- **测试留在源码仓**：npm 发布件不包含 `test/`（保持既有边界）。
- 兼容性：记忆格式、索引格式、CLI 参数、MCP 工具和退出码不变；1.0.6 可直接升级。

## v1.0.6 (2026-12-12)

- **`forget --dry-run` 修复**：此前全局参数解析接受 `--dry-run`，但 `forget`
  未实现该分支，会静默执行真实删除。现在 `--dry-run` 只输出目标、回收路径、
  索引与审计预览，不建 `.trash` 目录、不改索引、不写审计；帮助与回归测试同步补齐。
- **序号单调高水位**：`forget` 后新写入不再复用仍留在 `.trash` 的同 owner / 同类型
  序号，避免同一路径在不同时间指向不同内容；扫描范围严格限定同 owner / 同类型，
  不影响其它私密区或类型。
- 兼容性：记忆格式、索引格式、MCP 工具和既有退出码不变；1.0.5 可直接升级。

## v1.0.5 (2026-12-06)

- **doctor --quick**：新增开工四项快速检查（版本 / 库位置 / 身份 / 密钥），
  输出单行结论；只读，严重项失败退出码 `2`，并支持 `--json`。
- **安装器收敛**：`bin/install.js` 成为唯一真源，`install.sh` 改为薄包装
  （Node 定位 + Windows Git Bash 路径转换 + 参数透传），避免双实现漂移。
- **测试口径**：README 明确 npm 包只含运行时技能，`test/` / `test-fixtures/`
  仅在源码仓；MCP full 工具数量由测试与 SKILL.md 自动对齐。
- **CHANGELOG 归档**：1.0.0 之前版本记录移到
  `references/changelog-archive.md`，主文件只保留 1.0.0 及以后。
- 兼容性：记忆格式、索引格式、既有 CLI 参数和退出码不变；1.0.4 可直接升级。

## v1.0.4 (2026-12-03)

- **文档事实修正**：`references/protocol.md` 标题不再沿用旧版号 `v0.24.1`，改为标注适用技能版本与索引格式代际（version=5，兼容 v4）。
- **FAQ 编号修复**：`references/faq.md` 修正 init 条目错位与两个「13」重复，后续条目顺延，内容不变。
- 兼容性：记忆格式、索引格式、CLI 参数、MCP 工具和退出码不变；1.0.3 可直接升级。

## v1.0.3 (2026-11-29)

- **CLI 装配提示**：SKILL.md 第 0 步明确按「PATH 中版本匹配的 CLI → 当前技能目录的 `node bin/yotta-memory.js` → 精确版本 npx → 用户确认长期使用后全局安装」解析；不再因 `PATH` 缺命令直接安装。
- 每条路径都要求回读版本并与已装 `SKILL.md` 的 `version:` 对齐；随包入口可离线、零安装运行。
- 兼容性：记忆格式、索引格式、命令参数、MCP 工具和退出码不变；1.0.2 可直接升级。

## v1.0.2 (2026-11-29)

- 重建元忆 Agent Plugin，修复 marketplace `shortDescription` 在词中断开的问题；插件版本继续与源技能版本同步。
- 记忆格式、索引格式、CLI 参数、MCP 工具和退出码不变；1.0.1 可直接升级。

## v1.0.1 (2026-11-28)

- **局域网传输边界**：`references/lan-mode.md` 新增 4.5.1，明确 `serve` 的 MCP 默认是 HTTP 明文，`Authorization: Bearer` 与 `X-Agent-Key` 会随请求在网络上传输；只在可信局域网 / VPN / SSH 隧道内使用，跨网段改用 TLS 反向代理或 SSH 端口转发，`--no-auth` 只用于一次性排障。
- **信任卡与 SKILL 同步**：`references/trust-card.md`「不承诺什么」补充「不承诺局域网传输机密性」；`SKILL.md` 数据边界补充同样的传输口径与文档指引。
- **兼容性**：只改文档，不改记忆格式、索引格式、CLI 参数或退出码；1.0.0 可直接升级。

## v1.0.0 (2026-11-28)

- **对外口径升级**：定位统一为「数据永不出你本机的下一代记忆引擎」——`--help` 首行、SKILL.md、README / README.zh-CN、USER_GUIDE 与各发布渠道门面同批更新。无云端、无账号、无遥测；局域网共享与本地 provider 都由用户显式发起。
- **context 段预算**：没有分页提供方且显式 `--budget` 时，内置规则层按段分配预算（有 focus：focus 40% / 走廊 35% / 高价值 25%；无 focus：走廊 55% / 高价值 45%），每个非空段至少保留 1 条；预算只统计动态记忆条目，提供方状态不被覆盖。`--explain` 输出段配额，丢弃原因标注 `budget_exceeded (section: …)`。
- **文档重写**：SKILL.md 收口为「能做什么 / 怎么用 / 边界」三层，版本特性移入本文件；完整命令表移入 `references/cli-reference.md`，局域网流程移入 `references/lan-mode.md`；新增 `references/trust-card.md`（数据在哪、谁能读、怎么删、备份与故障口径）。
- **兼容性**：记忆格式、索引格式、CLI 参数与退出码不变，无破坏性变更；0.24.5 可直接升级。

> 1.0.0 之前的版本记录已归档到 `references/changelog-archive.md`。
