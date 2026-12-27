# 结构化安全事件观察

保存Monitor get_events的JSON结果，查询明确窗口并选severity=info、include_routine=true：

```sh
vmware-harden report security-events monitor-events.json --source monitor \
  --target lab --start 2026-12-20T11:00:00Z --end 2026-12-20T13:00:00Z \
  --administrator-role-id=-1
```

管理员角色ID由声明的角色上下文提供，命令没有默认管理员角色。目标与角色集合在结果中
标为caller_reported；示例-1是示例输入，没有自动查询当前角色目录。

四类观察按明确类型及字段匹配：SSH开启对应esx.audit.ssh.enabled；锁定模式关闭对应
esx.audit.lockdownmode.disabled；管理员授权对应PermissionAddedEvent中角色ID命中
给定集合，或PermissionUpdatedEvent改变角色/扩大传播范围；失败登录对应
BadUsernameSessionEvent或esx.audit.ssh.session.failed。原生类名可带vim.event.前缀。

只给角色名不足以分类。反向设置、收缩权限、普通成功登录及文本仅提及关键词不会命中。
单次失败登录保留失败事实，安全意图与当前安全状态未知。事件时间需带UTC偏移，窗口
含两端点。缺少时钟/角色上下文、事件ID及对象引用时列明缺口。

同源同目标下相同原生ID的完全重复记录去重，冲突记录保留无法判定。缺原生ID时保留
响应行引用，distinct_matching_events为null。输入SHA256及行号定位原payload。
历史覆盖保持unknown，保留源complete及截断状态。

Log Insight search_logs使用--source log-insight --field-map mapping.json，映射值
为实际返回fields中的原始字段名。可映射event_type、event_id、entity_id、role_id、
previous_role_id、principal、group、username、peer_ip及传播字段；event_time可指定明确的
时间字段，否则使用源timestamp_ms毫秒值。静态字段缺少类型/角色时仍列缺口，不匹配
非结构化正文关键词。

结果debug_evidence_args把Harden CLI标为派生证据来源；与报告payload一并交
Debug submit_case_evidence，再调用record_case_timeline。events载体使用源事件时间，
严重度/安全结论保持unknown。模板省略fetched_at，Debug记录提交时间回退，公开抓取
时间未知。原始源结果通过输入摘要/行号保留可复查入口。


将完整解析后的CLI报告对象作为payload，直接复用，不从叙述或选定字段手工重建。
参数构造为submit_case_evidence(case_id=CASE_ID, **report["debug_evidence_args"],
payload=report)，实际调用工具。调用层summary可简短；证据payload保留原gaps数组、
每个events/observations对象及event_time_basis和全部reference（input_sha256、
source_row、source_event_id），计数/窗口/覆盖字段也保留。query中的输入hash不能代替
逐行引用。不要把gaps改成数量/代码列表，也不要缩写事件和观察结构。空白/键顺序可变，
解析后的证据字段和值需与CLI输出一致。辅助debug_evidence_args复制到调用参数后，
可从payload省略该辅助字段，证据字段仍完整保留。先读全被截断保存的CLI输出再构造
调用；无法传递完整对象时报告提交不完整，不以手写payload替代。时间线使用已提交
的完整报告，真实来源与合成控制证据分别保留。

### 补正提交元数据

query从report["debug_evidence_args"]复制，作为独立对象参数传入。嵌在summary中的
查询JSON或工具参数标记仍是摘要文本，Debug不会将它提取为可选query参数。核实际
提交参数；证据ID返回成功或payload中仍有辅助query，都不足以核出外层已保存query。

补正会新增一条证据。即使只补外层query或summary，也复用完整原始解析报告：

```python
args = dict(report["debug_evidence_args"])
args["summary"] = "补正先前证据E...的query"
args["case_id"] = CASE_ID
args["payload"] = report
submit_case_evidence(**args)
```

先前证据ID可写在summary中说明来历，payload各字段仍完整保留。gaps保持原数组，
不要换成gaps_count、gaps_basis或“见E...”指针。原对象已不在时，重新读全原CLI输出；
无法取回完整对象时报告补正不完整。保留原条目，分别报告原提交与补正结果；核时间线
来源时使用补正后的证据。

[字段及官方来源](security-events.md)。本批为选定事件类型，其它schema及未取得的历史
类型分别补证；真实只读样本与合成正反例分别署结果。
