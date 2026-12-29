<img align="right" width="104" height="104" alt="AI Data Delivery" src="https://raw.githubusercontent.com/franklinxkk/ai-data-delivery/v0.21.2/docs/images/ai-data-delivery.png">

# AI Data Delivery · 0.21.2

[English](README.md) · [下载安装包](https://github.com/franklinxkk/ai-data-delivery/releases/tag/v0.21.2) · [更新日志](CHANGELOG.md) · [安全说明](SECURITY.zh-CN.md)

**让接手的 Agent 知道业务怎么算、依据在哪、什么时候该停算。**

面向 FDE、项目经理和数据团队。把客户提供的表关系、业务口述与制度原文整理成可计算的企业本体。业务改一次口径，团队能查到受影响的月份、对象和依据，新 Agent 可以通过只读接口复算，无需翻找旧对话。

## 先跑一次交接

下载带外层目录的安装包，解压后将整个 `ai-data-delivery` 目录放到宿主指定的技能目录。若宿主要求 ZIP 根目录直接包含 `SKILL.md`，请选文件名以 `_community.zip` 结尾的包。两份内容一致，任选其一。进入与 `SKILL.md` 同级的目录，用 Python 3.10 或更高版本运行。

```bash
python -X utf8 examples/ontology/demo.py
```

假设同一班组连续三个月各报 11 小时，常规上限为 8 小时，二月临时放宽到 9 小时。运行时会在临时目录构建、交付并重新读取本体，直接调用本地查询函数，使用合成记录。无需安装第三方依赖、启动服务器或提供模型密钥。

| 看输出中的哪一项 | 应该看到什么 |
| --- | --- |
| `rows` | 一至三月核定 8、9、8 小时，原始工时各 11 小时 |
| `citations` | 只有二月同时引用常规依据和临时条款 |
| `receipt_after_withdrawal` | 撤下临时条款后，原三个月的回执被阻止复用 |
| `still_available` | 一月和三月仍可单独查询，分别为 8 小时 |

可以让 Agent 从这样一个任务开始。

> 用我授权的表结构、指标说明和两条样本建立业务本体。请列出哪几条关系还需要业务确认，用一笔能区分两种口径的记录复算，并告诉接手人哪些结果可以直接查询。

## 按当前任务开始

| 你手上有什么 | 从哪里开始 |
| --- | --- |
| 表不齐、说法相互矛盾 | [现场诊断](references/survey.md)定位缺列、归属和时点。用[独立来源](references/trust.md)核对原始凭证，区分取不到和取到反证。 |
| 目录、业务知识和授权数据 | 用[可组合本体](references/relations.md)定义对象、关系、业务键和生效期。[检查关联粒度](references/grain.md)后发布只读查询服务。 |
| 不同部门都引用同一份数据 | 找到[原始事件记录](references/event-anchor.md)，核对[定案时间与反证](references/finality.md)，再按[现场交付](references/commissioning.md)配置允许回答的范围。 |
| 工作台收到多目标提问 | [分项核对授权和证据](references/portal.md)。换问法时保留[正反例](references/language.md)，避免把措辞变化当作口径调整。 |
| 一次业务纠正或退回 | [登记业务判例](references/memory.md)，按[交付与回归](references/delivery.md)重放新旧口径，核查[历史结果](references/history.md)和[独立对照](references/assure.md)。 |
| 交接月结任务 | 用[对象编译](references/objects.md)维护规则和受影响的依赖，用[审核单](references/close.md)定位差异。[月结](references/flow.md)可换快照复算，旧节点作业见[快速指引](references/quick.md)。可运行 `python examples/relational/demo.py` 查看称重示例。 |
| 访谈记录和 DDL | 通过[批量采集](references/capture.md)保留来源，按需要[离线复算](references/replay.md)或继续下方操作。 |

**从旧版本升级**　保留原运行包与快照。已发布的服务不会随安装自动更新。由 relations/1 迁移到 relations/2 时，复核凭证业务键、单号是否每月重置、收件截止日和生效依据，重新构建、核验、交付并由宿主授权。[迁移与调用示例](references/relations.md)

## 导入结构，读取第一份模型

以下操作需要完整依赖。请在 Skill 根目录使用同一 Python 环境执行。Windows 也可用 `py -3` 或虚拟环境内的 Python。首次使用先安装固定版本的依赖。

```bash
python -m pip install -r requirements.txt
```

要检查安装，可运行 `python scripts/smoke.py`。它在临时目录导入合成表、导出模型、读取并比较全包和只含车辆表的子包。要保留一份可编辑的模型，请运行下面的命令。

以下示例使用新的项目目录。第一条命令将随包合成 SQL 作为文本解析并保存结构草稿。第二条导出 ZIP，第三条用独立进程读取该包。全程可在本机运行，无需服务或模型密钥。

```bash
python -X utf8 scripts/knowledge.py --project "./work/transport" --language zh import --file "examples/semantic-workbench/transport.sql" --seed-draft
python -X utf8 scripts/knowledge.py --project "./work/transport" export --out "./work/transport.zip" --draft
python -X utf8 scripts/semantic_read.py --package "./work/transport.zip" verify
```

导入回执的 `result.result.seeded.counts` 为 `{"dataset": 2, "field": 5, "relation": 1}`，对应两张表、五个字段和一条外键。读取器返回的部分字段如下。

```json
{"status": "verified", "draft": true, "asset_count": 8, "complete": false}
```

包通过了完整性校验，八项定义均为草稿。要查看车辆表，可在包中搜索。

```bash
python -X utf8 scripts/semantic_read.py --package "./work/transport.zip" search --query vehicle --kind dataset
```

样例返回一个匹配项。取 `matches[0].asset.id`，用 `sources --id ID` 读取原始 `CREATE TABLE vehicle` 片段，可以核实 `vehicle.company_id` 引用 `company.id`。车辆归属和维护责任还需要各自的业务依据。换用自己的 DDL 时，请替换文件路径，并搜索实际表名。[离线读取与分页](references/agent-reader.md)

## 从字段引用追到业务责任

可以问 Agent：“哪家企业负责车辆维护？请给出依据原文。”在**同一项目**中导入随包合成业务说明。

```bash
python -X utf8 scripts/knowledge.py --project "./work/transport" import --file "examples/semantic-workbench/transport-v1.txt"
```

取回执中的 `result.result.batch_id`，让 Agent 用 `task --batch 批次ID` 读取“企业负责本企业车辆维护。”这段原文。将该引文及来源修订附在业务关系上，再核对依赖。获得确认授权前保留草稿。原先导出的 ZIP 仍对应旧修订，交付新模型时应使用新文件名。[建模与按范围导出](references/modeling.md)

需要看图时，运行 `python -X utf8 scripts/start.py --project "./work/transport" --language zh`，打开终端打印的本机网址。点表查看字段，点**新建对象**补充业务对象。选择**连线**后依次点两端，保存前核对箭头方向。选择 **3D 关系图**可查看改动涉及的对象。用 **Ctrl+C** 停止服务。需要离线图时，运行 `python scripts/knowledge.py --project "./work/transport" --language zh graph-view --out 变更.html`，分享前核对所含引文。

## 拿到两份交付，旧结论还能用吗

可以直接问 Agent：“两次交付的逾期规则变了吗？找出受影响的指标，用一笔会得出不同结果的记录说明。”提供同一项目的两份语义包即可，无需原项目或数据库。

```bash
python -X utf8 scripts/semantic_read.py --package "本次.zip" compare --baseline "首次.zip"
```

例如总则从 10 天变为 5 天，附则的依据写着“顺延 2 天”，旧定义还写 12 天。工具指出总则的变化和依赖它的附则。Agent 回查两份原文，算出按新总则应为 7 天，再看新规是否适用于在途单。只在旧包出现的对象可能超出本次交付范围，不能据此判定已删除。[如何读比对结果](references/agent-reader.md#compare-deliveries)

## 常见问题

| 遇到的情况 | 处理办法 |
| --- | --- |
| 同名资料属于不同地区或领域 | 按来源的领域、范围和修订号选择。更新原来源时省略 `--domain`、`--scope` 或传入原值。另建来源时去掉 `--source-id` 和 `--source-key`，用 `--distinct-source` 保留两份。 |
| 内网机器无法联网安装 | 在联网且操作系统、架构和 Python 版本一致的机器执行 `python -m pip download --only-binary=:all: -r requirements.txt -d wheels`。将下载的 wheels 带入目标环境，再执行 `python -m pip install --no-index --find-links ./wheels -r requirements.txt`。 |
| 建模 CLI 返回 `argument_error` | 全局选项 `--project`、`--language zh`、`--revision`、`--progress` 放在子命令前面。`--file`、`--seed-draft`、`--out` 放在各自的子命令后面。`--progress` 在标准错误显示阶段，标准输出仍是一份 JSON 回执。 |
| 已有项目，或源表结构更新了 | 用原目录重开。再次导入时省略 `--seed-draft` 并核对变化。定期导出的 DDL 可从首次导入起复用固定 `--source-key`，已登记来源可用 `--source-id` 更新。GBK 文件使用 `import --encoding gb18030 --file 文件`。 |
| 写入结果未知，或遇到修订冲突 | 需支持重试的写入先指定唯一全局 `--operation-id`。中断后在同一项目运行 `receipt 操作ID` 查回执。遇到 `status: conflict` 时，用 `state --summary` 看修订号，再用 `state` 读取受影响对象，比较并合并当前输入，携带核对过的修订号重试。 |
| 导出失败 | 选择已有目录中的新文件名。若返回 `details.code: NOT_PUBLISHABLE`，按所列问题核对相应定义与依赖。接手方需要草稿时使用 `--draft`。 |
| 收到的包查不到词或 ID | 无匹配时，从 `fallback.candidates` 查看当前范围内的用词。遇到 `error.code: UNKNOWN_ID` 时，重新搜索本次快照，使用匹配项返回的实际 ID。 |

## 其他入口

| 目标 | 使用入口 |
| --- | --- |
| 源表很少声明外键，想找可能的连接 | `knowledge.py --project DIR relation-hints` 列出字段组合和元数据线索，保存关系前核对业务依据。 |
| 读取指定 SQLite、PostgreSQL、MySQL 表的结构 | [只读目录接入](references/readonly-metadata.md) |
| 交接某个问题或核对变更影响 | [问题交付与影响检查](references/question-delivery.md) |
| 与 Neo4j 或 ontology-graph-spec 交换模型 | [离线交换](references/neo4j-interop.md) |

宿主 Agent 解读材料，本工具在本机保存模型与依据。生产查询、企业权限和多人管理需由相应系统承担。已有项目升级前请保留备份。分发包内可打开 `LICENSE.md` 阅读 MIT 许可证。[架构](references/architecture.md) · [源码许可证](https://github.com/franklinxkk/ai-data-delivery/blob/main/LICENSE) · [Skill 指令](SKILL.zh-CN.md) · [改动历史](CHANGELOG.md)
