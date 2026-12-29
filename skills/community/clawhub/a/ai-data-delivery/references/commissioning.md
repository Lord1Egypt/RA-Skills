# 按业务能力验收与交接 / Commission a field agent

Use one bounded capability per decision. Pack the source rules, test each capability on a frozen batch, then expose only approved results through the host. The examples below are synthetic. The host must establish identity, independence, scope and freshness outside the model.

先用[现场诊断](survey.md)实测缺口和替代映射。新项目按[证据核验与语言纠正](trust.md)取得两条采集路径及对应独立核查记录。

## 到场先确认一个任务

问负责人“拿到结果要决定什么，错把未知当零会有什么后果”。写出主体、业务日期、归属、状态、排除项、粒度、单位、有效期和一个有分歧的实例。让业务人员指出哪份原始记录能裁决。两次解读及访谈都可能同错。保留冲突判断与依据，设计会让两种算法算出不同值的样本。没有裁决依据先停该项，主动提供仍可回答的范围。

项目经理协助找原件、讲实例、确认变更影响和业务权限。AI 读取授权材料，沿用[对象建模](objects.md)或[多表规则](flow.md)，维护映射、正反例、缺口及验收动作。数据负责人提供完整性回执与独立原件。宿主负责隔离、审批、生效及撤销。每个能力都要给出可用范围、不可用原因、补什么、谁处理、何时复验。别让项目经理手填下列文件或自行决定客户政策。

## 建模与编译

将以下内容存为 model.json，同目录 rules.txt 第一行是“入账额按入账日归月，逐笔求和，单位元。”。Python 3.10+，从安装目录运行，项目输出另存到授权目录。

```json
{
 "project":"pilot","cards":[{
  "id":"fees","unit":"元","revision":"r1","since":"2026-01","basis":"按入账日，单位元",
  "terms":[["入账额","入账金额"]],
  "examples":[{"month":"2026-01","question":"1月入账金额是多少","accept":true},
              {"month":"2026-01","question":"仅总部入账金额","accept":false}],
  "assets":{"bills":{"key":["id"],"clocks":["posted"],"required":["amount"],"compare":["posted","amount"]}},
  "model":{"scope":"入账额","evidence":{"r":["rules.txt",1]},
   "nodes":{"paid":["按入账日归月","r","SELECT id,amount FROM bills WHERE posted>=:start AND posted<:end","id"]},
   "outputs":{"value":{"from":"paid","value":"sum amount"}}}
 }]}
```

- 模型只公开 value。优先使用 objects，复杂关系可用经复核的 nodes。查询路径须绑定 :start 和 :end，读取至少一个登记时钟和一个对账字段。按实际读取登记所有表、列。求和用 sum amount，计数用 count。SQL 中空集的 SUM 可为 NULL，缺失不可当作合法零。编译和血缘检查无法证明过滤条件正确。
- 每张表登记唯一非空键 key。required 与 clocks 非空，clocks 使用 ISO 日期。可选 links 形如 [{"fields":["org_id"],"to":"org","target":["id"]}]，必需的关联列也写入 required，目标须有独立的键约束。compare 是除键外的对账列，当前接受非空文本和有限数值，空值需先厘清业务含义。至少一张表提供逐笔核对。未核对列可能掩盖错误，关键状态、归属和金额均应覆盖。只绑定确实依赖的表。
- 单值应登记 unit，例如元、万元、分。结果携带已登记单位。受控词组只消化与登记单位一致的“多少元”之类问法。额外单位不做换算。整句或别名本身带单位时需审核它与实际计算是否一致。升级到 0.19.0 需用源配置和原件重新编包、复核并取得新授权，旧发布仍按原环境归档。
- terms 组间同时满足，组内任选一个，剩余文本只接受受控口语和单个月份。更严格可单独使用 patterns 如 ["{month}入账额是多少"]，{month} 可省略。两者同填则同时满足。exclude 拒绝指定片段。默认不推断新条件。也可使用[业务词组](language.md)配置 grammar。每项至少一正一反，反例表示不得选中本项。

```sh
python -B scripts/close.py field pack --file model.json --dest app
python -B scripts/close.py field inspect --app app
```

BUILT 仅说明已编译。审阅原文、已编译模型、有效期、反例和影响范围后，由宿主把对应的 bindings["fees@r1"] 绑定到本批审批。不能把程序自己输出的摘要当作审批或签名。保留源材料与实际批准记录，客户之间不可混用。

## 分批验收

下例还需单独提供 [trace.json](trust.md) 才能通过，缺失时只返回暂停。

batch/ledger.db 是静态 SQLite 快照，例中 bills(id,posted,amount) 有一行。batch/receipt.json 和 batch/proof.json 分别如下。替换占位符，回执中的日期区间含起不含止。行数为整张快照表。覆盖必须来自上游确认，最后一笔日期无法证明到齐。

```json
{"project":"pilot","batch":"b1","snapshot":"<ledger.db 的 SHA256>","approved":{"fees":"<已核准 binding>"},"tables":{"bills":{"rows":1,"complete":true,"since":{"posted":"2026-01-01"},"through":{"posted":"2026-02-01"}}}}
```

```json
{"fees":{"project":"pilot","batch":"b1","month":"2026-01","capability":"fees","revision":"r1","source":"独立入账回单 01","expected":{"value":120},"lines":{"bills":{"columns":["id","posted","amount"],"rows":[["T1","2026-01-02",120]]}}}}
```

逐笔原件按 key 加 compare 覆盖整个快照，含跨月记录。首次或变更后必须独立提供 expected，不得从本次计算回填。后续月可由宿主指定 --baseline jan，把同客户、同能力定义、同运行时与实际依赖结构的较早直接验收作为依据。仅当本期缺少 expected 时使用，仍需本期授权、快照、回执、逐笔原件并重算。已有矛盾绝不绕过，借用过的验收不能继续传递。宿主必须核验基准来源、有效性和适用期限，变化后撤销旧授权。

```sh
python -B scripts/close.py field certify --app app --batch batch --month 2026-01 --dest jan
python -B scripts/close.py field certify --app app --batch next --month 2026-02 --baseline jan --dest feb
```

CHECKED、PARTIAL、HOLD 分别表示全项、部分、无一通过。检查退出码及每项状态。review.json 只供受权排查，定位到依赖、字段、失败条件及恢复措施。release.json 含全部验收结果，只供受控服务读取。缺源、覆盖不足先找数据负责人。口径冲突复核原件，订正定义或批次后写入全新目录，重新批准并替换宿主的有效引用。已撤销的旧结果不能继续对外。无法验证同源造假，证据不足时暂停该能力。

## 消费与换人

宿主从当前身份、审批记录取得 grant.json，格式为 {"project":"pilot","batch":"b1","month":"2026-01","revision":"<jan 的验收 revision>","allow":["fees"]}。用户仅提交业务问题，宿主决定查询月和可选的两份独立解读。q.json 可以是单项或数组，示例为 {"month":"2026-01","question":"一月入账额多少","readings":["fees","fees"]}。

```sh
python -B scripts/close.py field ask --app app --release jan --grant grant.json --request q.json
python -B scripts/close.py field pack --prior app --file patch.json --dest app2
```

默认模式必须在批次目录提供 [trace.json](trust.md)。直接验收和后续复用均核对当前原件的完整上游。经受控渠道确证的备用材料放在 reserve.json。当主材料的可信度不够时可以换用备用件，可信原件相互矛盾时停下。旧版的两个来源标签不能满足此要求。

仅 OK 可展示 value，附期间、批次、口径修订及核验方式。direct 有当期汇总和逐笔核验，calibrated 只有当期逐笔与历史校验依据。CLARIFY 仅核对影响结果的冲突，UNSUPPORTED 提示当前可查范围，HOLD 或 DATA_GAP 不得替换成零。现场排查可用 field run --app app --batch batch --request q.json，输出含内部证据，禁止作为用户入口。

patch.json 保持 project，base 取原包 revision。cards 仅放改变的完整能力或新增能力，替换时同 id，replaces 指向原 revision，使用新 revision 和更晚的 since。继承未改能力，旧定义截至新月份之前。超期旧例标 retired，给新定义补活跃正反例，重新验收新旧月份，检查历史答复、退回说法及跨月数据。原包和原验收保留，不自动重述历史。若发现旧数据错，先由宿主撤销受影响的发布，再走重新核对流程。

本入口适用于有授权的离线月度查询。对话生成、在线身份与行权限、反馈工单、外部系统写入、跨月任意分析、实时同步和发布回滚均需外部工程。不要将目录或原件直接交给终端模型。

### 跨月复核

若签收后 3 个自然日内的复核能改变归月结果，在 reviews 表原有 clocks 中登记 ruled_on，加 `"lag_days":{"ruled_on":3}`。计算写 `date(e.signed_on,'+' || :lag_reviews_ruled_on || ' days')`，不要在模型参数里重复定义天数。3 月的回执 through 至少要到 4 月 4 日（不含），4 月 3 日整天都须到齐。重建包并重新验收。系统能检查日期字段和参数出现在输出依赖中，仍需用边界原件核实算式、方向和是否包含当天。未配置的时钟沿用整月检查，工作日或不定期追溯须另核。

涉及未决、重开或外部原件时按[定案与反证](finality.md)配置。纠正计算时可附[业务判例](memory.md)保留新旧口径的实际差异。
