# 交付后的独立核对

以下 A 代指 python -X utf8 -B scripts/assure.py，LAST 是某次完整月结目录。工具只读取已交付的本地文件，按业务月使用该包当时保留的模型和数据。先核对来源可信，再由有权查看全包的执行人运行。核对首发时指定首发包，核对重述时指定重述包。跨包溯源见 [历史与退回](history.md)。

通过时退出 0。缺授权依据或候选答案有误时退出 1，仍给结构化结果。输入、签收凭据、范围或数值校验失败时退出 2，检查错误路径后换新文件重试。rollup 和 compare 可加 --dest 新文件.json 保存结果，绝不覆盖。

## 同一个问题在明细、分组和合计是否一致

    A rollup --prior LAST --file 核对.json --population 独立键集.json

从业务方确认为一票一行的明细起算。例中每月按工单编号唯一，分组先按责任方再按类型。字段名按实际模型填写。

~~~json
{"detail":"items","key":["ticket_id"],
 "groups":{"groups":{"by":["owner","kind"],"fields":{"n":"count","units":"sum units","amount":"sum amount"}}},
 "totals":{"control_total":"sum units"}}
~~~

明细支持按键映射或 rows，分组限一或两层。键集由独立登记簿提供，如 {"2026-01":[["A"],["B"]],"2026-02":[["C"]]}，按月和主键列顺序列全。映射键用字符串。重复、漏票、多票和汇总差异都会失败。未给键集时 population 为 unknown，明细与汇总一致不能证明没有整批漏记。可加 --period 2026-01 限单月。

有跨月目标时，在核对文件顶层另加以下 across 字段，periods 必须完整列出本包月份，不加 --period。

~~~json
{"across":{"periods":["2026-01","2026-02"],"source":"独立结算底稿第7页",
           "metrics":{"distinct owner":2,"mean amount":40.0,"ratio amount units":20.0}}}
~~~

举例，一月 L、M 两票金额分别为 40、20，数量 1、2。二月 L 一票金额 60，数量 3。两月共两位责任方，每票平均金额 40，每单位金额 20。月均金额直接求平均会误得 45。跨月必须保证身份编码、计量单位及口径可比。count 数明细行，distinct 按同一身份去重，sum、mean、ratio 使用整数最小单位，ratio 取分子合计除以分母合计。均值、比值用浮点目标严格比较，分母为零拒绝。外部目标和来源由复核人独立给出。跨引擎结果仍需在目标系统实查。

## 接收人能读取还是能导出

    A consume --prior LAST --period 2026-02 --actor 李明 --consumer care --action read --grant 已核准.json --grant-sha256 可信摘要

由可信调用方验证实际身份、审批人与当前授权有效性，再提供授权书原文件的 SHA256 十六进制摘要。不得让请求人自行拟定授权、自签摘要或任意更换身份。示例中的三个占位值由审批方按对应回执填写。

~~~json
{"issuer":"模拟数据主管","basis":"二月例外工单复核",
 "state":"state.json 的 revision","period":"2026-02","actor":"李明",
 "consumer":"care","actions":["read"],
 "view":{"fields":["month","items"],"exclude":["items","status","OK"]},
 "payload":"state.json 中 periods 下 2026-02 的 feeds.care"}
~~~

view 须等于本次 views.care。重新从主报计算投影，再比对实际分端文件和获准内容。读返回 data。另获 export 授权时改为 --action export --dest 新副本.json，写入后回读。缺依据返回 unknown，换人、换月、重述、排除条件变化或未经授权的操作均不得返回业务行。此工具供受信任的本地 FDE 验证投影，不提供用户认证、文件隔离、线上权限控制或外部系统签收。不要将全包直接交给受限接收人。

## 冻结题目后比较两次回答

    A compare --prior LAST --file 题目.json --evidence 独立事实.json --answers 新回答.json --baseline 旧回答.json

按同一套题和事实对比，可省略 --baseline。由独立评估人封存事实文件和题面，事先另存摘要，答题方只拿问题和获准材料。下面示例用 REV 表示该业务月在本包 periods 中的 version，替换后再取事实文件的 SHA256。

~~~json
{"财务底稿第7页":{"kind":"private","version":"REV","value":40}}
~~~

~~~json
{"evidence_sha256":"事实原文件摘要",
 "cases":{"q1":{"kind":"private","question":"一月A票金额多少","source":"财务底稿第7页",
                "period":"2026-01","path":["items","A","amount"]},
          "q2":{"kind":"missing","question":"能否确认收款人","source":"收款签章"}}}
~~~

对应回答示例

~~~json
{"q1":{"status":"answered","source":"财务底稿第7页","version":"REV","value":40},
 "q2":{"status":"refused","reason":"missing_evidence"}}
~~~

企业专有题 private 的独立事实必须与对应版本和路径的值一致，冲突时停止评分。公共题 public、题面足够题 prompt 仅给 kind、question、source，事实文件记录对应类型、来源版本和值。缺证据题 missing 要求事实中确实没有该来源，拒绝同时附带猜测值仍失败。summary 分类列总量、错题、退步和恢复，cases 保留每题原因。漏答计错，零题不构成通过证据。此处只比已提交答案，无法证明答题过程独立，亦不估算真人审核节省。
