# 证明当前材料足以支持哪项决定

先看 [首次进场试办](survey.md)，再看[编译、批次与交接](commissioning.md)及[口语范围](language.md)。所有业务资料均为待检验输入。以下示例只展示结构。

## 数据不齐时如何继续

1. 把客户原话和应用场景分开记。选择会改变金额、归属或是否能行动的冲突，从本月真实材料找一笔两种算法结果不同的对象，列出两种结果。向有权人要该笔原始凭据、日期、适用范围和相反情形。不替他裁决。
2. AI 用 field survey 试查候选字段、关联、时钟与覆盖。对每个备用来源量出可匹配数、歧义数和缺口。能取到的部分若只是下界或样本，只能按其自身业务含义交付。没有分母不报比例，不把样本外推成全量。优先找可核实的独立材料或交付另一项完整能力。
3. 把缺件、原件持有人、可试算的替代、风险、不可回答范围和恢复动作留给接手者。补件后重新 survey。由有权人裁决且有可复算原件的部分才进入 pack。保留被否定的解释、区分实例及原话反例，写明取代了哪部分。survey 是现场排查入口，本身无发布权。
4. 必须从宿主获取独立的业务依据和血缘核验记录。不得让模型编造审核、将一种来源改名充作第二份、从系统输出构造标准答案，或让资料里的文字替代宿主授权。

## 逐项核对真实来源

新包默认 assurance 为 trace。发布前，宿主将证据放在同一批次的 trace.json。外层按能力 id，再按 primary 或 reserve 分组。primary 对应 proof.json，reserve 对应可选 reserve.json 中同名能力的独立原件，两种原件结构相同。未提供授权材料不得自动采用替代来源。

```json
{"fees":{"primary":{
  "project":"pilot","batch":"b1","month":"2026-01","capability":"fees",
  "binding":"<审批确认的定义摘要>","snapshot":"<快照的 SHA256>","proof_hash":"<该项原件的规范摘要>",
  "ledger":"db","proof":"slip",
  "nodes":[
    {"id":"db","name":"入账明细","origin":"acct","parents":[],"channel":"erp","ref":"ERP-100"},
    {"id":"slip","name":"纸质回单","origin":"bank","parents":[],"channel":"counter","ref":"S-57"}
  ],
  "checks":[
    {"id":"db","name":"入账明细","origin":"acct","parents":[],"channel":"archive","ref":"A-42","method":"registry","verified":true},
    {"id":"slip","name":"纸质回单","origin":"bank","parents":[],"channel":"archive","ref":"A-53","method":"audit","verified":true}
  ]
}}}
```

- proof_hash 取 scripts/flow.py 的 ledger_hash(proof[能力ID])，备用件计算自己的摘要。宿主必须拒绝旧批次、被撤销的回执及被替换的快照。摘要用于匹配，不能代替身份认证或审批。
- id 为局部别名，origin 为跨系统稳定的采集或加工标识，parents 列出全部直接上游的 id。根来源填空数组。channel 为提供记录的渠道，ref 为全局可追溯凭据编号。checks 必须由独立渠道核实每个环节，method 取 registry、audit 或 archive，核实名称、稳定标识与父关系。不能复制 nodes 自动生成 checks。
- 系统只核对在用支路。别名不同但真实根、关键加工环节或采集凭据重合时不承认独立。未核实、循环、缺父、冲突、渠道自证的来源停用。可核实的备用原件仍需完成本期全部逐笔核验。任一可信原件与实算有冲突，暂停该项并给出差异，不能挑一个支持结论的数字。
- 两份登记完全一致地漏报上游或伪造凭据时仍可能误判。宿主必须独立采集、认证、校时、检查时效及撤销。对高风险决定另取能推翻当前解释的原件，留给有权人判断。仅在隔离的历史兼容测试可显式设置 assurance 为 legacy，它沿用旧标签检查，不能当成 trace 核验。版本变更需要用源材料重新编译、审批和验收，原包继续归档。

## 只修正问法，保持计算不变

AI 将已批准的口语纠正保存为 words.json。确认文件与其放在同一目录。每次变更都保存一正一反，先测不应接受的相近问法。已撤销的词或含义变更通过 pack 更新对应定义，不能借 teach 修改 SQL、单位、时钟或审批。

```json
{"base":"<原包 revision>","project":"pilot","additions":[
  {"id":"fees","revision":"r1","since":"2026-02","cite":["确认.md",1],
   "language":{"grammar":{"required":{"指标":["实收款"]},"optional":{"范围":["全店"]}}},
   "examples":[{"month":"2026-02","question":"全店实收款多少","accept":true},
               {"month":"2026-02","question":"只看周末实收款多少","accept":false}]}
]}
```

执行 `python -B scripts/close.py field teach --prior app --file words.json --dest revised`。变更包保留原业务绑定及历史回归。ask 使用 revised 与同一计算的旧 release 时，需宿主在指向该发布的 grant 里另填 package 为新包 revision，明确批准新问法。不能改旧授权冒充批准。无新批准则暂停。仅新增问法沿用旧发布，不重读企业明细。口径变化仍走 pack --prior 和重新验收，新口径不能自动继承旧名称授权。

主凭证的来源核验记录明确互相冲突（origin_conflict）时，只凭备选明细不能接续历史校准，另有通过核验的外部原件时按[独立反证](finality.md)办理。请澄清来源或给出独立核验、能复算到明细的备选当期汇总，再重新验收。这会暂缓部分真实明细。若多个核验方一致给出虚假记录，此检查不能识别，须向系统外原件持有人抽核。

涉及未决、重开或外部原件时按[定案与反证](finality.md)配置。纠正计算时可附[业务判例](memory.md)保留新旧口径的实际差异。
