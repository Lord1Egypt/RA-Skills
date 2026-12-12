# OpenClaw Memory Migrator

**迁移记忆，不迁移风险。**

一套带安全闸门的 OpenClaw Skill 与 CLI 工具，将 LanceDB Pro、官方
LanceDB 列表捕获、QMD 或 Markdown 的权威记忆迁移到 `memory-core`。

记忆迁移可能遭遇导出截断、scope 遗漏、内容重复，以及召回和回滚无法验证。
本工具通过 dry-run 清单、数量/ID/哈希对账、可审阅 Markdown 暂存和批准闸门，
让这些风险在切槽前暴露出来。

[English](README.md)

## 为什么需要它

更换记忆后端不是简单复制文件。可信迁移必须证明导出了什么、阻止不兼容向量
进入新索引、保护密钥、保留回滚路径，并在退役旧后端前量化对比召回质量。

本项目为希望从第三方记忆后端迁回 OpenClaw 官方 `memory-core` 的用户，
提供一条安全、可验证、易操作的迁移路径。

本项目提供：

- 版本化、可审阅的 JSONL 中间格式；
- 按来源核对数量、ID、哈希和重复内容；
- 生成 memory-core Markdown，但不自动改写根 `MEMORY.md`；
- 与 run ID 绑定的本地输出写入批准令牌；
- 持久化运行状态和手工回滚清单；
- 可复现的召回基准流程；
- 不直接写 OpenClaw SQLite 内部表。

## 支持状态

- 稳定：按版本探测的 memory-lancedb-pro JSON 捕获
- 稳定：Markdown 与 QMD 的权威 Markdown
- Beta：将官方 `memory-lancedb` 的 `ltm list` JSON 包装为带版本、按 Agent
  隔离的捕获清单
- 目标：通过 Markdown 与官方索引命令进入 memory-core

不支持解析不透明数据库、复制旧向量或自动删除重复内容。

重要：memory-lancedb-pro v1.1.0-beta.10 的 `export` 最多返回 1,000 条。
操作流程必须按 scope 与最新 stats 核对，超量时通过 `list --offset` 分页。

## 先用包内合成样本试跑

在安装或解包后的 Skill 目录中运行。Windows PowerShell、macOS 和 Linux 使用同一条命令：

```text
node examples/quickstart.js
```

只需要 Node.js 22+，不用启动 OpenClaw、联网或准备真实导出。脚本用
[包内合成导出](examples/lancedb-pro.json)执行预检、规范化、审计和渲染预览。
预期规范化和审计各 2 条记录，预览 `2026-01-02.md` 和 `durable.md`，
并报告 `"writes": "none"`；不会留下迁移输出。

自 1.0.8 起，[GitHub 发布包](https://github.com/airbing11/openclaw-memory-migrator/releases/latest)、
[ClawHub](https://clawhub.ai/skills/memory-core-migrator)、
[SkillHub](https://skillhub.cloud.tencent.com/skills/user_2eb03758/openclaw-memory-migrator)
与 `node bin/openclaw-memory-migrator.js --version` 使用同一个版本号，
GitHub 标签只多一个 `v` 前缀。第三方镜像是否最新，以这三个渠道为准。
ClawHub 安装名是 `memory-core-migrator`，包名是 `openclaw-memory-migrator`。
通过 `openclaw skills install memory-core-migrator` 安装后，
用 `openclaw skills info memory-core-migrator --json` 定位 Skill 目录。

## 使用自己的导出

按场景选择路线：

- **从 LanceDB Pro 迁回：**用下面的配方，按 scope 导出并对账。
- **只升级旧版 QMD，不转换原 Markdown：**按已安装 OpenClaw 对应的
  [官方 QMD 迁移说明](https://docs.openclaw.ai/concepts/memory-builtin#migrating-from-qmd)
  操作，不必把同一批 Markdown 再导入一遍。
- **转换已有 Markdown：**对明确指定的文件副本使用 `markdown` 适配器。本工具不改写现有根 `MEMORY.md`。

```bash
node bin/openclaw-memory-migrator.js --help
mkdir -p canonical reports staged-memory/imports
node bin/openclaw-memory-migrator.js preflight \
  --input export/global.json \
  --input export/main.json \
  --output canonical/memory-records.jsonl
node bin/openclaw-memory-migrator.js normalize --dry-run \
  --adapter lancedb-pro \
  --input export/global.json \
  --input export/main.json \
  --expected-total <trusted-snapshot-total> \
  --output canonical/memory-records.jsonl
# 在批准并执行 normalize --apply 写出 canonical JSONL 后：
node bin/openclaw-memory-migrator.js audit --dry-run \
  --adapter canonical-v1 \
  --input canonical/memory-records.jsonl
node bin/openclaw-memory-migrator.js render --dry-run \
  --adapter canonical-v1 \
  --input canonical/memory-records.jsonl \
  --output staged-memory/imports/lancedb-pro
```

CLI 默认只做本地、非破坏性转换。`--dry-run` 是该默认行为的显式别名，不能与
`--apply` 同时使用。生产使用前必须阅读 [`SKILL.md`](SKILL.md)。

召回对比方法见
[`docs/benchmark-methodology.md`](docs/benchmark-methodology.md)。
另见[常见问题](docs/faq.zh-CN.md)和[场景操作手册](docs/recipes.zh-CN.md)。

## 安全模型

- 仅 owner 私聊、Control UI 或本地运维终端执行
- 默认 dry-run
- 写操作前必须有 verified backup
- 批准绑定操作名与 run ID
- 环境漂移、数量或哈希不一致立即停止
- 报告保存在记忆索引范围外
- 回滚期内保留源数据

详见 [`references/operations.md`](references/operations.md) 与
[`SECURITY.md`](SECURITY.md)。

## 当前阶段

先使用合成样本或导出副本测试。生产切槽是手工清单，本 CLI 不会自动执行。

## 真实案例边界

一次脱敏运行对齐了 1,533 条导出与规范记录，并生成 29 个暂存 Markdown 文件。
其中 8/8 Hit@5 只是迁移后健康检查，不是成对前后基准；保留恢复产物只证明
rollback readiness，不代表执行过 rollback rehearsal。近似审计也只完成
10,000 / 1,174,211 个候选对。详见有明确证据边界的
[dogfood 记录](docs/dogfood-2026-09-18.md)；这些观测不保证其他安装环境获得
相同结果。

## 反馈

欢迎提交支持来源的脱敏 dry-run 计数，而不是原始记忆。请使用
Issue Form：

- [脱敏 dry-run 报告](https://github.com/airbing11/openclaw-memory-migrator/issues/new?template=dry-run-report.yml)
- [兼容性缺陷](https://github.com/airbing11/openclaw-memory-migrator/issues/new?template=compatibility-bug.yml)

不要上传导出文件、JSONL、截图、主机名或记忆正文。隐私红线见
[场景操作手册](docs/recipes.zh-CN.md#隐私红线)。

## 开发

```bash
npm test
npm run check
```

## 许可证

GitHub 源码仓库采用 MIT，见 [LICENSE](https://github.com/airbing11/openclaw-memory-migrator/blob/main/LICENSE)。通过 ClawHub 分发的 Skill
副本按照 ClawHub 发布规则采用 MIT-0。
