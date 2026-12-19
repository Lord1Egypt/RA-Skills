# 语义月结

本地可信 SQLite 累计快照。Python 标准库。下文 C 代指 python -X utf8 -B scripts/close.py。每次交付都是独立可运行程序，不默认发往外部。常规调度不需要模型。

## 换人和结构更正

已有一批接手问题时用 C brief --prior LAST --file 更正.md --batch 请求.json，一次取得修改依据、原值与重述、退回线索。按需复核见[交付](delivery.md)。

只需上一期完整结果 LAST、已核实的新原件和可执行程序。不要转交聊天记录。交付包 app/close.py 与 C 支持同样命令。接手时只看本节即可。

    C resume --prior LAST --question "这笔停机扣款算谁的" --proof
    C resume --prior LAST --period 2026-02 --as-of first --path items W1 owner
    C resume --prior LAST --file 更正.md
    C resume --prior LAST owner orders.net
    C pack --prior LAST --file change.json --dest app2

按期查原值用 first，最新重述用 latest，指定月或已知签发日可按时点查。中文命中多个候选时先区分角色。查旧退回用 recall，附带依据的审核见[历史与退回](history.md)。resume 支持按通知里的字段和物理表检索。也可显式选字段、对象.字段、对象名或表名。无选择时返回索引。需要证据定位加 --proof。加 --period YYYY-MM 查历史，历史结果不可当最新回执。旧版缺失的决定标为只见存量月份。

~~~json
{"on":"resume 返回的 on","since":"2026-04","allow":["details","teams"],"notice":"更正.md",
 "objects":{"tags":{"from":"log","where":"day < end","latest":["id","day seq"],"keep":"id flag"}},
 "links":{"bill":{"tags g":"g.id == t.id"}},
 "put":{"bill.dept":"g.flag if g.flag is not None else PREVIOUS"}}
~~~

links 按对象合并左连接，键为完整的“表或对象 别名”，值为条件，null 删除。put 键为 对象.计算字段，PREVIOUS 仅在 put 中指原字段公式。透传字段改用计算字段时须从 keep 移除，用 set 修改 对象.keep。objects 只加新对象。set 仍可修改 对象.属性 或 对象.fields.字段。新对象支持 by 按键汇总加 fields（如 sum(minutes)），或 latest 按分组键及降序优先字段取最后一行并显式 keep。where 在 latest 前执行。条件按 Python 表达式，日期 start 含、end 不含，p.参数名。与参数同次纠正再加 "rule_file":"调价.csv"，须同一生效月。notice 是精短的已确认原件全文，长材料改用 evidence。路径相对 JSON。allow 仅填允许变化的输出。示例要求原对象已有 dept 公式并投影 id。

handoff.json 是可独立查阅的决定索引，随完整输出一起保存。resume 校验当前模型、回执与索引，pack 再核对全量交付。换版本时首个补丁重新核对旧 SQL。同版本只编译新增或编辑的对象，运行仍按依赖验证受影响结果。验证明细在 verification.json，区分 compile 和 work。常规月使用原程序；异常可用 python app/close.py ticket --prior LAST --against LAST.db --db BAD.db --dest ticket.json --html 审核.html。禁止代签。

## 首建

C pack --start 2026-01 --file model.json --dest app

已收到企业确认的 intake.json 时，同一条 pack 命令加 --intake intake.json，直接接入项目原件和已退回决定。

可加 --project 企业项目编号。JSON 顶层可加 "aliases":{"bill.net":["净额","实际扣款"]}，只登记已确认的计算字段别名。

```json
{"scope":"按月计件","evidence":{"a":["原件.md",2]},"params":{"fee":5},
"objects":{
 "recent":{"from":"events","where":"posted < end","latest":["id","posted seq"],"keep":"id flag"},
 "fees":{"from":"adjustments","where":"day < end","by":"id","fields":{"cost":"sum(cents)"}},
 "bill":{"title":"月内票据","from":"tickets t","where":"start <= t.day < end","join":{"recent r":"t.id == r.id","fees z":"t.id == z.id"},"keep":"id dept qty","fields":{"status":"'OK' if r.flag == 'Y' else 'WAIT'","net":"max(0,t.qty*p.fee-coalesce(z.cost,0))"},"key":"id","cite":"a"}},
"outputs":{"month":"$month","total":{"from":"bill","value":"sum qty"},"details":{"from":"bill","by":"id","value":["dept","status","net"]},"teams":{"from":"bill","by":"dept","value":{"by":"status","fields":{"n":"count","net":"sum net"}}}},
"views":{"finance":["month","total"],"desk":{"fields":["month","details"],"exclude":["details","status","OK"]}},"reconcile":{"quantity":["one","total"]}}
```

- evidence 引用相对路径和唯一整行的行号（从 1 起）或唯一原文。cite 可填空格分隔的证据 ID，默认引用本次新增证据。对象名不与物理表或参数重名。from 可为上游对象名。join 为左连接，值为匹配条件。用 key 验证唯一非空粒度。
- keep 为来源表透传字段，空格分隔，* 全选。有 fields 默认仅输出计算字段，没有则默认全选。不能同层引用刚生成的字段，拆下游对象。latest 先按 where 过滤，再按分组键、排序字段从大到小取首条，给出可唯一决胜的顺序及显式 keep，不能同时 join。by 分组输出分组键及聚合字段，不能写 keep。
- 字段公式使用 Python 风格，编译为 SQLite 表达式。日期参数 start 含、end 不含、month 为 YYYY-MM，p.参数名，别名别用 p。字符串写单引号。支持 + - * // %，比较、and/or/not、is None、in、条件表达式、sum/min/max/count/abs/coalesce/nullif、distinct(x)；total(x,组键) 求组内总和，first(组键,权重,编号) 标记权重最大且编号最小的一行。采用 SQLite 空值逻辑，整数 // 向零截断。用整数最小单位，注意溢出和零分母。缺匹配按业务明确处理。
- 对账由外部 control.json 提供 month、绑定量和 expect 路径样例。运行 python app/close.py --db CURRENT.db --month YYYY-MM --control control.json --dest NEW，续期加 --prior LAST，仅更正月再加 --policy notice.json，effective_from 必须为生效月首日。

### 企业已有资料

在上述 JSON 加入 "sources":{"ddl":"结构.sql","dictionary":"字典.csv","rules":"规则.csv"}，路径相对 JSON。删除与规则编号重名的 params 项，在公式中用 p.规则编号。原件只解析、留指纹，规则行自动成为证据。业务说明仍用 evidence 引用。只消费已确认的参数，文字条件和例外由建模者写入对象并用独立样例检查。

- SQLite CREATE TABLE 的主键可用 "key":"@pk"（必须投影同名键），仅一个明确指向父表主键的外键可用 "join":{"machines m":"@fk t"} 代替等式。非外键关联写明条件。执行时核对表列类型、主外键，不执行 DDL。
- UTF-8 CSV 或 TSV，表头为 表名,字段名,中文名,单位 和 规则编号,名称,类型,值,状态,生效日,说明。也认 table,column,label,unit 和 id,name,type,value,status,effective,note。sources 内可用 "headers":{"label":"业务释义"} 等改列名。允许附加列。每条占一行。物理表别名可写 t.中文名（合法标识符，表内唯一），字典还为工单提供标签和单位。规则编号为英文标识符，类型 int 或 text，状态 已确认 或 approved，生效日 YYYY-MM-01。每个参数一条且必须被使用。初版在起始月已生效。

## 更正

C delta --prior LAST 只给 base 和对象字段索引，加 bill.join bill.fields.net 只看选定定义和可能受影响的对象、输出。仅参数更正直接用已确认的增量表（同一生效月，只保留变动行），无需读取原表或写补丁。

    C delta --prior LAST --file 调价.csv
    C pack --prior LAST --file 调价.csv --base 上一步的base --allow details teams --dest app2

delta 只校验 model.json 指纹，展示对象级潜在影响。pack 重查完整交付与证据，运行时再按原版本重算、回归、按实际变化分发。结构变化用下列补丁。

## 结构补丁

C pack --prior LAST --file patch.json --dest app2

```json
{"base":"上期模型指纹","since":"2026-02","allow":["details","teams"],"evidence":{"b":["更正.md",2]},"set":{"bill.fields.net":"max(0,t.qty*p.fee-coalesce(z.cost,0)-2)","bill.title":"减免两分"}}
```

set 按 对象.属性 或 对象.fields.字段 修改或新增，null 删除，join 等整项替换。也可用 params 改参数、objects 追加对象。仅列允许改变的受影响输出，需有独立的一变一稳样例。保留此前月份。禁止混入手写 SQL。老版 nodes 任务仍按 [原路径](quick.md) 更正。

## 异常

python app/close.py ticket --prior LAST --against LAST.db --db BAD.db --dest ticket.json --html 审核.html 自动生成待审批单和离线审核页，包含 plan、单字段验证、影响端及历史回放。先核对映射和排除项，不明确时用 diagnose。业务人员在页面核对拟改值、范围与排除项，填写姓名和依据后导出决定。仅批准可用 python app/close.py restore --prior LAST --against LAST.db --db BAD.db --ticket ticket.json --approval 决定.json --dest NEW.db 生成副本，再做当期月结。禁止代签。详见 [审批与限制](close.md)。

Agent 读取工单时，review.feeds_kind 为 potential 表示改名前的可能影响，为 observed 表示实际历史差异。review.feeds 给出接收端到字段的映射。分月看 diagnosis.history 下的 feed_fields。单字段试还原路径不能覆盖联合变化。旧单缺少 feeds_kind 时，实际受影响端以 diagnosis.history 各月 consumers 为准。
