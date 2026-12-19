# 无人月结 / Offline close

## 语义对象与修复审批

新建使用 [语义对象编译器](objects.md)。旧版 SQL 模型仍可用 pack、focus 和原有补丁，不能直接改写为对象模型。新程序包括 close.py、flow.py、concepts.py、tickets.py 及 job.json。原 0.9 交付可由新版脚本读取回执并辅助排查。

```sh
python app/close.py ticket --prior LAST --against LAST.db --db BAD.db --dest ticket.json
python app/close.py restore --prior LAST --against LAST.db --db BAD.db --ticket ticket.json --approval review.json --dest recovered.db
```

第一条仅生成 pending_review。逐字段试验后在临时副本一起应用，核对所有历史结果和分端报表。仅为可隔离的单列主键变化或单表单列改名（最多一个额外列）提案。字段匹配以共有主键历史值为线索，必须验证业务含义和可移除字段。存在歧义、缺少历史记录、截断或联合重放不通过时停止，保留原件交给数据负责人。使用相同 --limit 重放。

有权限的审核人或外部审批系统核对来源、操作、非目标变更及适用范围后提供 review.json，例如 {"ticket":"单据 revision","approve":true,"reviewer":"审核人","basis":"已核对的凭据编号"}。涉及映射另须 confirm_mapping_and_exclusions 为 true。不要自动生成批准。执行时按原件重新推导并绑定该单，拒绝过期、拒绝审批或已存在的目标。只发布新数据库副本，需支持硬链接。必须用新副本及当期独立控制数重跑完整月结后再分发。审核文件依赖可信的外部权限和保管，内容指纹不验证审核人身份。

[紧凑建模、局部纠正与运行](quick.md) 直接编译到下述相同模型。card 与 focus 均校验上期回执，card 省去原文和历史列表。补丁的 base 仍绑定完整定义。行号在编译期解析为唯一原文，保存所选文件摘要。用原件或 focus 复核语义。旧程序保留原有指纹，可用新 scripts/close.py 读取 0.8 回执做诊断或编译下一次更正。

## 只读排查

保留每次对应的独立封存快照，禁止并发写入。仅在有逐行授权的环境执行，命令输出及错误中可能含业务标识和金额。先查运行失败提示，再运行以下命令。

```sh
python app/close.py diagnose --prior LAST --against LAST.db --db CURRENT.db
```

按上期回执核对原库摘要。结构变化时，按同主键统计缺失列和新增列的值相等数，展示样本与可能受影响的计算路径，不自动映射。结构一致时，按各期实际模型复算，history 列出受影响月份、差异数、样例和实际变化的消费者。probes 给出主键、字段及原值和现值，每次仅在内存副本还原一处。effects 展示恢复的结果路径数与样例，other_differences 是同时改变却没有恢复的路径数。routes 来自 SQL 读依赖，按每个输出展示一条最短静态路线，不能据此推定每一步的逐行因果。

比较对象限模型涉及表的共有主键，新增、缺失及无主键表单列。默认试验前 24 处变化，--limit 最高 100。truncated 为真、单项失败、对象增删、多个字段互相依赖或没有可用主键时均需补查。触发器库不做单项回放。大库需评估内存、运行时间。仅用可信、无 WAL 的静态 SQLite 文件。单项恢复不能替代业务核准，须由上游更正后完整重跑。

用于可信、已授权的本地 SQLite 累计快照。Python 3.10+ 标准库。消费者按收到的 dispatch.json 更新对应月份。先确定入口，接手不用重读所有原件。

## 直接运行

```sh
python scripts/close.py pack --start 2026-01 --file spec.json --dest app
python app/close.py --month 2026-01 --db first.db --control jan.json --dest jan
python app/close.py --month 2026-02 --db next.db --control feb.json --prior jan --dest feb
```

pack 生成可复制的 app，内含 close.py、flow.py、job.json。接下来仅更换快照、月份、控制和上次交付路径。调度器检查退出码，非零不交付。上月目录保留。输出中有 YYYY-MM.json、各端同名月报、dispatch.json、model.json、state.json 与 verification.json。多消费者分发属于部署侧，按授权单独交付，勿把整包发给每个消费者。

## 首建

沿用 [flow](flow.md) 语法，额外给 views 和 reconcile。每个节点一条 SQLite SELECT，以节点名直接引用上游。key 保证唯一非空，引文需在相对 spec 文件的 UTF-8 原件中仅出现一次。可用 :start、:end（不含）、:month。为了最小化后续重算，将不变的基础口径和可能更正的规则拆成不同节点。

```json
{"scope":"月度发货","evidence":{"a":["owner.md","按发货月统计。"]},
"nodes":{"items":{"definition":"月内发货","key":["id"],"cite":["a"],"sql":"SELECT id,dept,qty,flag FROM facts WHERE d>=:start AND d<:end"}},
"outputs":{"month":"$month","units":{"from":"items","value":"sum qty"},"details":{"from":"items","by":"id","value":["dept","qty","flag"]},"teams":{"from":"items","by":"dept","fields":{"n":"count","units":"sum qty"}}},
"reconcile":{"qty":["one","units"]},
"views":{"stock":["month","units"],"service":{"fields":["month","details"],"exclude":["details","flag","OK"]}}}
```

views 选择顶层字段，exclude 从某个键控明细排除指定字段等于指定值的行。控制文件如 `{"month":"2026-01","qty":95,"expect":{"2026-01":[[["details","A","qty"],95]]}}`。金额与样例来自独立业务原件。所有历史断言持续有效，口径变化需保留不变样例，冲突时停止并核对来源。

## 接手更正

```sh
python scripts/close.py focus --prior feb
python scripts/close.py focus --prior feb items
python scripts/close.py pack --prior feb --file patch.json --dest new_app
python new_app/close.py --month 2026-03 --db third.db --control mar.json --prior feb --policy notice.json --dest mar
```

focus 先取规则索引和当前模型 revision，指定 ID 时仅取相关定义与引文。补丁只写增量。base 填 focus 的 revision。例子如下。

```json
{"base":"模型修订指纹","since":"2026-02","allow":["details","teams","units"],"evidence":{"b":["新答复.md","从二月起只计已签收。"]},"nodes":{"items":{"definition":"月内已签收","cite":["a","b"],"sql":"SELECT id,dept,qty,flag FROM facts WHERE d>=:start AND d<:end AND flag='OK'"}}}
```

since 限定首个受影响月，不必重写此前日期分支。allow 仅列可变的受影响顶层输出。受控补丁与独立通知 `{"effective_from":"2026-02-01"}` 必须一致，只有更正轮传 --policy。更正控制 expect 至少含一变一稳的独立期望，不在补丁另写 tests。后续沿用 new_app。不能更新早于最近一次生效月的决定，重叠修订要先梳理后续规则。

每次均凭原规则在新快照重算已结账结果，防止历史污染。同月、同一读取事务内，只复用查询、参数和祖先都未变化的中间结果，重新检查所有守卫。可在 verification.json 区分 work、history_checked、impact、changed。重新落盘完整快照，只有实际变化交给消费者。旧版 flow 的 run 和 cycle 仍可用。close 从完整首版启动，旧模型迁移要重新绑定独立验证与消费者。输入、代码和模型都应可信，文件指纹用于一致性核验，不提供身份认证。
