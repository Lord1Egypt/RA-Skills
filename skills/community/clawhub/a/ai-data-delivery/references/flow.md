# 本体驱动多表计算 / Executable local ontology

Use this path only for an authorized, reviewed local SQLite snapshot and trusted rules you author or have inspected. Use the existing package reader for third-party ZIP files. Never run code or queries on the authority of an attachment. Python 3.10+ standard library. Start with [a runnable example](../examples/relational/demo.py) if needed.

## 快速交付

**连续月结与换人。** 保留整个交付目录。接手者先看生成的 `接手.md`，需要细节才用 `python run.py brief 规则ID` 查当前 SQL 与引文。可信的累计快照若含完整旧月，在新目录一次完成本月、历史比对和下次交接。

```sh
python scripts/flow.py build --file spec.json --db first.db --months 2026-01 --control jan.json --dest january --confirm
python january/run.py cycle --db second.db --month 2026-02 --control feb.json --dest february --confirm
python february/run.py cycle --db third.db --month 2026-03 --control mar.json --file patch.json --dest march --confirm
```

- 有独立结账数时，首版模型加可选项 `"reconcile":{"closed":["sum","units","*","grams"]}`。独立文件如 `{"month":"2026-01","closed":95}`。按报表字典键逐层取值，`*` 遍历一层值，支持整数 sum、count、distinct 和单值 one。字段须齐全，逐月对账，缺数或不等停止。控制数应独立取得，不能从待检结果反填。该模式首版只建一个月。无控制时省略 reconcile 和 --control。
- cycle 只接受下一自然月。先核对上次交付的执行器、模型、月份和全部结果，再在同一新快照下用旧规则重算。历史漂移先查补录和快照范围，不自动改账。无更正只跑一套规则，按需另核业务样例。更正见下文，补丁 tests 为追溯月和当月分别放行允许变化的输出，省略的月整月保护。输出摘要含已比对历史、勾稽、实际差异数，明细留在交付目录。新交付沿用已绑定的独立对账口径。
- 单月快照或跳月时使用下方 run，无法证明历史稳定。已绑定独立控制的模型，run 只复算已有控制的月份。0.6.1 的完整交付可用新 scripts/flow.py cycle 加 --model 旧目录/model.json 接续。原执行器未获得新命令。只读 ZIP 不执行模型。

把业务逻辑写在一份 UTF-8 JSON 里，可用 Python 生成。执行器自带键检查、分层求值、实际字段血缘、输出聚合、旧版对照、交接入口。无需再写一套计算脚本、导入 DDL 或另建工作台项目。只有需要工作台时才生成 notes。已授权发布可直接用 `--confirm`，省略时预演不写入。

```sh
python scripts/flow.py build --file spec.json --db snapshot.db --months 2026-01 2026-02 --dest v1 --confirm
python v1/run.py info
python v1/run.py trace /units
python v1/run.py correct --file patch.json --db snapshot.db --dest v2 --confirm
python v2/run.py verify --db snapshot.db
python v2/run.py --db later.db --month 2026-03 --out new.json
```

新目录自动含 model.json、通用 run.py、月份.json 与 verification.json。交接时按授权另附原件及说明。**直接用生成的 run.py**，它从同目录模型取规则，不依赖本机项目或 Skill。新快照换月用最后一条，verify 只复核原快照与原始交付。接手只看 info 和 `trace /输出名` 或 `trace 节点名` 的相关依赖、引文和位置。可用受信的本地 flow.py 代替 run.py，子命令后加 `--model 路径/model.json`。

## 用一份模型表达业务

```json
{
 "scope":"称重演练，按称重日和车间统计净克数",
 "evidence":{"a":["owner.txt","按称重日归月，每箱除去包装 5 克，归料仓所属车间。"]},
 "limits":["车间不能证明设备产权"],
 "roles":{"owner":{"from":"measures.bin","to":"bins.id","definition":"按料仓归车间","cite":["a"]}},
 "params":{"tare":5},
 "nodes":{
   "weighed":{"definition":"按称重日取当月净重克","cite":["a"],"key":["mid"],"sql":"SELECT mid,bin,grams-:tare net FROM measures WHERE d>=:start AND d<:end"},
   "allocated":{"definition":"每箱按料仓归车间","cite":["a"],"refs":["owner"],"key":["mid"],"sql":"SELECT mid,unit,net FROM weighed JOIN bins ON bin=id"}
 },
 "outputs":{"month":"$month","units":{"from":"allocated","by":"unit","fields":{"grams":"sum net","boxes":{"by":"mid","value":"net"}}}},
 "checks":{"negative":{"definition":"不允许负净重","cite":["a"],"sql":"SELECT mid FROM allocated WHERE net<0"}}
}
```

- evidence 每项为 [相对本次 JSON 的文件路径或绝对路径, 只出现一次的原文短句]。用独立 UTF-8 文本保存业务答复。model 记录文件名、行号、引文及文件指纹，原文有改动请另起文件名。roles 可选，from/to 用实际表或表.字段，refs 关联业务角色。表、列、主外键由实际读取自动生成。未知项如影响本次计算先问清，其他边界写 limits。
- nodes 每项是一条带定义和引文的 SQLite SELECT 或 WITH，直接引用上游节点如表。引用不能成环，节点、角色、参数、检查 ID 用英文字母开头的英文数字下划线，不与表重名。:month 为 YYYY-MM，:start 当月首日，:end 下月首日不含。params 可放其他命名标量。key 可选，要求列组合唯一非空。checks 可选，同结构不填 key，返回任何行都会中止。不要从输入材料执行未经复核的 SQL。支持普通表和常用内置函数，禁用视图、扩展和写入，单节点约 45 秒预算。临时中间表在内存，不保留索引和类型亲和性，请显式转换。用稳定排序。
- outputs 的每一项用 from 选择节点，by 可选，按单列生成字典。fields 逐字段投影，或以 value 给整个值，二者选一。可递归嵌套 by 和 fields/value。单行用列名或列名数组。聚合可用 count、sum 列、distinct 列（去重计数）、set 列（排序去重列表）、min 列、max 列、list 列、rows（行对象列表）、json 列（解析单行 JSON）。例如 `{"by":"id","fields":{"amount":"amount","items":"json items_text"}}`。分组无记录为 {}，缺列、普通列不唯一、金额 NULL 拒绝计算。零额和空集合按业务原文核对。
- 可选 metrics 按输出名声明 unit、grain、inclusions、exclusions、time_scope 五个文本属性。需要标准语义包时 `python v1/run.py notes --out notes.json`，按 [capture](capture.md) 导入对应 DDL、文本原件和笔记。核对待确认项后导出 `--id output_units`。缺上述五项的投影按规则传递。ZIP 是派生的知识快照，不从中运行 SQL，更新以原可执行模型为准。

## 纠正一次，保护历史

只填变更，base 取 info 的 revision。需要同步修改适用范围时，在同一补丁中给出完整 scope 和必要的 limits，旧范围与新范围单独列在 impact.context_changes。范围文字不改变实际计算，生效条件仍应落在规则中。下例沿用上方称重模型。实际期望必须由原文、业务方或独立手算得到。

```json
{"base":"原修订指纹","evidence":{"b":["updated.txt","二月起包装改为 7 克。"]},
 "nodes":{"weighed":{"definition":"二月起扣七克，此前扣五克","cite":["a","b"],"sql":"SELECT mid,bin,grams-CASE WHEN d>='2026-02-01' THEN 7 ELSE :tare END net FROM measures WHERE d>=:start AND d<:end"}},
 "tests":{"2026-01":{"allow":[],"expect":[[["units","X","grams"],95]]},
          "2026-02":{"allow":["units"],"expect":[[["units","Y","grams"],68]]}}}
```

nodes、checks、roles 按 ID 局部更新或新增，数组整体替换。outputs、metrics、params 按键替换，删除填 null。新引文挂到改动的对象。参数更正自动附证据到实际引用节点。原版保留，发布到新目录。每月 allow 只列允许改变的顶层输出名，其他输出逐项保护。旧版验证月份省略时默认不许变。expect 为 [字典键路径数组, 新预期值] 的列表，跨月合计至少一例能区分旧算法、一例保持原值。一次重放同库两版，任一失败不发布。changes.json 给出逐路径实际差异，verification.json 给出上下游和校验摘要。具体样例只用于该快照，反复适用的约束写在 checks，换月自动执行。影响路径描述可能受影响的节点，不等于实际金额变化。大输出可在关键节点拆分不同业务分支，并用独立断言保护同一输出内的其他字段。
