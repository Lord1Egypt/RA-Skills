# 纠正一笔，换人复算 / Correct and replay

Use this path for a distinct set of object IDs per group over a local date range. The input is an authorized flat projection. The recipient needs only the skill, the confirmed ZIP and a new CSV. No database, SQL evaluation, model key or author project is involved. Use the established external query for joins, amounts, rolling windows or other calculations. Compare actual rows where available. Never claim that a local example certified a production implementation.

## 保存决定前先对照一笔

在 capture 的预览结果看 `metric_context`。无法确定统计日期、对象或归属等会改变结果的问题放在依赖对象的 `properties.knowledge_gaps`。有未解决项时，复算预览会给出 blocking_gaps，即使样例 matched 也不能 apply。与本次取值无关、必须说明给接手人的限制（如只统计传入的样本，无法验证数据完整性）可用同一对象的 `properties.scope_limits` 文本列表，复算时会列出原对象和限制。不要移走或降级真正影响本次结果的缺口。

已有本体时直接用原指标。没有时可用 [capture](capture.md) 从访谈、表结构和已确认的决定建立指标、实体、关系、业务规则和实际字段映射。指标的 `refs` 指向所需规则与映射。先核实业务范围、字段来源和适用时间。仅在用户明确纠正或已有确认依据时提交，Agent 代填 ID 和计划。

例如分站统计交易，通常按服务站，三月起合作渠道按销售店。反例中，前两笔调换归属，总数没变。第三笔能揭示把所有渠道都改为销售店的错误。将下列示例按实际项目替换为 `fix.json`。其中 `m` 是已确认的指标 ID。初次登记也使用同一流程。

```json
{
  "metric":"m", "actor":"合成演练负责人",
  "reason":"三月起只有合作渠道改归销售店，其他渠道仍按服务站，统计日期不变。",
  "definition":"每月每站按交易号去重，合作渠道自 2026 年 3 月改归销售店，其余归服务站。",
  "properties":{"grain":"每站按交易号去重","time_scope":"按本地交易日所属自然月"},
  "plan":{"key":"id","date":"d","group":"site","unique_group":true,
          "overrides":[{"from":"2026-03-01","when":{"mode":"partner"},"group":"shop"}]},
  "cases":[{"id":"swap","start":"2026-03-01","end":"2026-04-01",
            "rows":[{"id":"001","d":"2026-03-01","mode":"partner","site":"E","shop":"W"},
                    {"id":"010","d":"2026-03-31","mode":"partner","site":"W","shop":"E"},
                    {"id":"011","d":"2026-03-10","mode":"store","site":"W","shop":"E"}],
            "expected":{"E":["010"],"W":["001","011"]}}]
}
```

- 若已有上游规则承载该决定，在同一文件增加 `"rules":{"归属规则ID":{"definition":"…","condition":"…","requirement":"…"}}`，与指标、依据、样例同事务保存。只支持同域同范围、已确认且已依赖的规则。其他使用它的指标需核对。用 `add_refs` 补充本次必需的已存在字段或映射身份。复杂关系调整先用 capture 维护。同步名称、范围、说明、过滤和所选字段的业务含义，不能仅改计划。
- `actor` 和 `reason` 作为人工证据随定义交付，只写获准分享的决定和角色。旧资料仍保留，说明哪些被更正、何时生效。只留获准存入本地项目历史、操作回执的最小样例，优先用脱敏或合成值。手工预期须独立于被测算法。
- 旧样例默认重跑，勿重复提交旧 ID。追溯修订确实推翻旧预期时，提供新样例和 `"supersede":{"旧样例ID":"明确替代依据"}`。原项目修订仍可查，已发包不被覆盖。仅复核旧样例时可省略 cases。勿为让检查通过而改答案。
- 一个指标只能选择一套实现。已有 query_plan 的指标通过原[查询绑定](query-control.md)核对，不能同时挂 replay。普通编辑改变依赖、来源或绑定后，已登记检查可能过时或失败，需核对后再次 apply。不要用单独的 properties.replay 手填替代校正。

```bash
python -X utf8 scripts/replay.py --project DIR preview --file fix.json
python -X utf8 scripts/replay.py --project DIR --revision N --operation-id OP apply --file fix.json --confirm
python -X utf8 scripts/replay.py --project DIR check --id m
python -X utf8 scripts/knowledge.py --project DIR export --id m --out corrected.zip
```

用 preview 的原修订号替换 N，OP 为本次唯一操作 ID。结果未知时用相同输入和 OP 重试。预览计算新旧样例和可能受影响的问题。保存还会做图谱、证据及并发校验。若旧版没有计划，prior 为空。样例差异 added 指计划多出的对象，removed 指漏掉的对象。检查失败先查原始字段和决定，未登记、已失败或过时的复算会阻断相应正式交付。

### 有正式更正文件时只提交一次

若旧指标说明中有已被本次决定解决的限制，将仍适用的完整文字列表放进修正文件的 `properties.scope_limits`。预览并排返回原列表 previous_metric_limits 和新范围内所有对象的 scope_limits。省略该属性沿用原值。不要删除其他未知项，计算所需的 knowledge_gaps 仍须单独查清。

先用 knowledge.py import 登记材料。直接在 fix.json 增加 `"citation":{"source":"纠正.txt"}`，以 reason 为精确引文。理由是概述时，在 citation 内另填 quote 指定原话。支持与 capture 相同的 source_id 和 fragment_id 消歧。若上游规则新增引用，可在对应的 rules 项内写 `"add_refs":["站点映射ID"]`。若条文与执行要求完全一致，可省略该项的 requirement，沿用 definition。无需先单独修改模型。保存时同一项目修订内核对原文、规则、引用、口径及样例，定位不唯一或结果不符时整批不写入。

## 独立接手

先用 semantic_read.py 检查包、依赖、日期和原文。须确认获授权的数据属于此项目和范围，外部预处理要提供对应投影及依据。run 仅消费调用者指定的 CSV，绝不从包中执行代码或连接数据库。

```bash
python -X utf8 scripts/replay.py --package corrected.zip run --id m --csv march.csv --start 2026-03-01 --end 2026-04-01 --out result.json
```

- 要判断需改哪些明细，追加 `--baseline 旧版结果.json`。旧结果须是同项目、同范围、同指标、同期 run 的输出。输入指纹不同不能把差异全部归因于口径。原件与快照来源须另行核实。
- 要发现外部程序未同步，追加 `--observed actual.json`，内容为该程序独立输出的分组到编号数组，如 `{"E":["001"],"W":["010","011"]}`。返回的 added 是外部多计、removed 是外部漏计。结果不同时返回 1。参数、证据和数据错误返回 2。原结果不覆盖，输出目录和文件需由调用方妥善保管。
- 新月份直接换 CSV 和起止日。UTF-8 表头按名称精确匹配。编号始终为文本，日期区间左闭右开。按组内唯一 ID 计数，跨组也应唯一时明确设置 unique_group。可选 `where` 是列值相等条件的合取。overrides 按原日期列取值，可用 from（含）与 until（不含），命中多个例外时拒绝。缺列、无效日期、所用值为空或无输入行都会报错。没有命中时返回空集合，无站点目录时不补造零值组。
- 业务问题可另用 `knowledge.py --project DIR handoff --scenario Q --out question.zip`。获准披露作者侧记录时加 `--share-review`，仅包含原问题按样例的本地登记状态，使用 1.1 任务格式，需新版读取器。默认仍为任务 1.0。作者记录不证明接手端、其他实现或不同数据的结果。交付的业务问题和预期本身也需要授权。
