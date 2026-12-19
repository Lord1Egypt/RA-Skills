---
name: flydb-multi-environment
description: >-
  组织 Flydb 多数据库、多环境的迁移发布：配置矩阵、密码注入、JSON/Plan 门禁、存量库 baseline 和离线驱动。用户要搭迁移 CI、晋升环境、管理多份 flydb.conf 或配置内网执行机时使用；单次 CLI/Web/MCP 操作由 flydb-cli-release 覆盖。
metadata:
  compatibility: 按 Flydb CLI 0.3.x 维护；完整命令、JSON/Plan 与 MCP 参考在 flydb-cli-release 中，建议同族安装；需要迁移脚本仓库与 CI runner。
---

# Flydb 多数据库多环境自动化

在多个数据库家族（MySQL、达梦、Oracle…）× 多套环境下组织迁移：**一个数据库×环境一份 `flydb.conf`，密码外部注入，使用同一发行包和脚本产物**。CLI 0.3.9+ 用 `flydb.config-import` 引用共享配置，环境文件只写覆盖项。个人工作台的环境标签用于显示。使用 0.3.10+ 在线服务版时，以项目、环境和发布版本选择服务端制品，操作步骤见同族 flydb-cli-release 的 references/team-service.md。组织审批由现有发布平台处理。执行具体 CLI 命令、写迁移脚本分别由 `flydb-cli-release`、`flydb-migration-scripts` 覆盖。

## 参考文档（按任务读取）

| 文件 | 何时读取 |
|---|---|
| [`references/multi-environment.md`](references/multi-environment.md) | 完整组织模式：配置矩阵、密码分层、脚本仓库布局、流水线、baseline、驱动分发、能力边界 |

命令参数、配置键、错误码与 JSON/Plan 的参考在 `flydb-cli-release` 的 `references/` 目录；独立安装缺少该技能时优先读目标发行包的 `docs/`，缺失再定位源码文档，不猜测 schema。

## 核心契约

1. **密码永不落盘到版本库/命令行**：本地明文仅限临时测试；CI 用 `FLYDB_PASSWORD` 或 `${env:VAR}`；生产用密码文件并收紧权限。自动化中不用 `-p/--password`。
2. **本机自动化显式传 `-c/--config`**：CI 与堡垒机工作目录不可控，隐式查找是配置漂移的主要来源；`flydb.locations` 一律写绝对路径。
3. **本地文件工作流使用一致命令序列**：`version → validate → --json --dry-run migrate →（生产审批门）→ migrate → info → validate`；每个环境独立生成计划和目标摘要，不能把测试库批准直接搬到生产。
4. **生产写入必须过审批门**：dry-run 清单与目标库摘要核对、获得明确授权后才 `migrate`；流水线中不自动 `repair`、不出现 `undo`/`clean`。
5. **迁移只有一个执行者**：CI 或应用启动（Spring Boot starter）二选一，避免时序依赖。

## 工作流

### 1. 盘点环境矩阵

与用户确认两个维度：**数据库家族**（mysql、dm、oracle…）× **环境**（uat、prod…），以及每格的连接信息来源、密码注入方式、执行者（CI 还是应用启动）。存量库要标注"已有手工历史，需 baseline"。

### 2. 组织配置与脚本仓库

按 [`references/multi-environment.md`](references/multi-environment.md) 第 2、4 节落地：

```text
deploy/
├── flydb.mysql.uat.conf      # 只放非敏感项；locations 用绝对路径
└── flydb.mysql.prod.conf
migrations/
├── mysql/    V1__init.sql  V2__add_order.sql   # 各家族版本流独立，天然隔离
└── dm/       V1__init.sql
```

- conf 进版本控制，密码位置全部外部化（第 3 节的分层表）。
- 新增脚本本身（命名/版本/纪律）交给 `flydb-migration-scripts` 技能。
- 未知 `flydb.*` 键会报 `FLYDB-4001`——把 conf 当作流水线最早一步就能校验的环境清单。

### 3. 搭流水线命令序列

所有环境同一序列，按 [流水线参考](references/multi-environment.md#5-流水线所有环境同一套命令序列)生成失败即停的脚本；stdout JSON 与 stderr 分开留档，保留进程退出码，不解析中文表格。退出码 `3` 只有确认锁冲突且符合重试策略时才有限重试，执行失败或结果未知不重放。

```bash
set -eu
CONF=/opt/deploy/deploy/flydb.dm.prod.conf
bin/flydb -c "$CONF" --json version
bin/flydb -c "$CONF" --json validate
bin/flydb -c "$CONF" --json --dry-run migrate
```

以上为预检阶段。将目标与计划送入 CI 平台的真实审批门；通过后由独立执行阶段按参考核对计划，再执行 migrate → info → validate。不能用同一段脚本中的注释充当暂停或授权。

### 团队服务流水线（0.3.10+）

从服务器目录确认项目、环境和版本；远程任务用环境坐标与制品 SHA-256，不复用本地 `-c` 命令序列。预演后送 CI 审批的内容同时包括脱敏目标、制品摘要和计划；由同一身份确认引用。等待超时或断连时按原任务编号查询，禁止自动新建执行。具体命令和账号准备使用发行包的 `docs/getting-started/team-service.md` 或同族 `flydb-cli-release` 的离线副本。

在 0.3.11 中，环境管理员改标识后应从 `remote catalog` 获取当前坐标与修订号，更新 CI 示例并核对原权限、制品和历史仍属同一环境。旧标识仍指向原环境，不能作为新目标复用。环境移除会停收发布操作但保留原记录；须核对环境、等待在途任务结束并取得明确授权。恢复前也应重新读取服务端修订号。

在 0.3.12 跨项目复制环境时，连接配置来源与访问权限来源是两个选择。若目标已存在，用「使用已有项目」保留表单，再选目标项目中有管理权限的环境作为权限来源。标识被已移除环境保留或无权访问时，按提示恢复、换标识或请管理员处理，不通过换账号绕过权限。

### 4. 存量库接入（baseline）

已有手工历史的生产库：先人工对账已应用版本 → `baseline --baseline-version <版本>` 或 conf 设 `baseline-on-migrate=true` → 测试环境演练后才进流水线。失败记录阻断时（`FLYDB-2004`）由人确认修复策略，不自动 repair。

### 5. 驱动分发与离线机

CI 镜像预置 `drivers/` 或走企业私服（`--maven-settings`）；网络受限执行机设 `flydb.offline=true`；达梦/KingbaseES/openGauss 写完整坐标，伴随 JAR 一并放入 `drivers/`；不重新分发厂商驱动 JAR。

## 边界情况

- **机器输出与计划**：读取 `protocolVersion=1` 信封与 `flydb-plan-v1` 的 `plan.id`；摘要不绑定数据库目标，普通 CLI/MCP 写命令不消费批准摘要，外部审批必须绑定目标、配置和不可变产物。不能杜撰 `--plan-id` 或声称已实现原子审批。
- **MCP 与长迁移**：工具开放不等于逐次授权；本机 stdio Adapter 超时会终止子进程，远程团队服务用任务编号获取真实终态。CI 保持前台并设置足够 Job 超时，终端后台托管与结果未知的处置见 CLI 技能。
- **共享配置（0.3.9+）**：环境文件可导入一份共享配置。导入路径从声明文件所在目录解析，迁移脚本相对路径从项目工作目录解析。旧版 CLI 使用独立完整配置。
- **`undo`/`clean` 不进自动化**：仅本地排障人工执行。
- **信创数据库**：单测/契约测试通过不等于厂商兼容证明，生产接入前先在授权实例完成最小验证。
- **同一 locations 需要切分子集**：优先拆分 locations（各 conf 指向不同目录），路径过滤会影响 info/validate/repair/undo 看到的全部集合，是次选。

## 汇报格式

1. **环境矩阵**：数据库×环境清单、各格执行者与密码注入方式（脱敏）。
2. **产出**：新增/修改的 conf 与目录布局，流水线脚本片段。
3. **门禁**：审批门位置、退出码分流策略。
4. **风险**：存量库对账结论、驱动/离线约束、能力边界提示。
5. **后续**：需要用户决策的事项（如 baseline 版本对账、审批门负责人）。

## 项目来源

本技能族服务于开源项目 [Flydb](https://github.com/zzxCoding/Flydb)（Apache-2.0；国内镜像 [Gitee](https://gitee.com/zzhenxuan/Flydb)）。开源不易，欢迎 [Star](https://github.com/zzxCoding/Flydb) 支持与参与贡献。
