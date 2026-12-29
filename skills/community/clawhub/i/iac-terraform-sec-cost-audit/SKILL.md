---
name: iac-terraform-sec-cost-audit
display_name: "Terraform / IaC 基础设施代码静态安全误配、公网暴露与成本漂移预审器"
version: "1.0.0"
description: "Offline Terraform JSON checks for exposure, destructive changes and estimated spend deltas."
description_zh: "在 apply 前离线检查安全配置、有状态删除、标签及月度与年化成本增量。"
---
## 使用示例

Python 3.10+，仅标准库。在技能目录运行。将下方示例保存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

```json
{
  "unit_rates": {"small": "12.25", "large": "20.00"},
  "monthly_budget_cap": "27.75",
  "resource_changes": [{
    "address": "aws_db_instance.main",
    "type": "aws_db_instance",
    "change": {
      "actions": ["update"],
      "before": {"sku": "small", "quantity": 1},
      "after": {
        "sku": "large", "quantity": 2, "storage_encrypted": true,
        "deletion_protection": true, "logging": true,
        "tags": {"env": "prod", "cost_center": "group-a", "owner": "team-a"}
      }
    }
  }]
}
```

示例月增量 27.75，年化 333.00，无告警，退出 0。演示含红线，严格模式退出 2。

- 必选且互斥 `--demo` 或 `--input 路径`（UTF-8，可含 BOM）。`--format json|md` 默认 json。
- 成功生成报告时，默认退出 0。加 `--strict-exit` 后任一 CRITICAL 退出 2，只有 WARN 或无告警退出 0。
- 加密布尔标记互相矛盾或 no-op 两侧快照不一致属于值冲突。两种输出格式均只向 stderr 写入 `[ERROR] 值冲突` 及原因，不生成报告。默认退出 1，加 `--strict-exit` 退出 2。
- 参数、JSON、字段类型、范围和结构错误（包括动作所需快照缺失或多余）均退出 1，只向 stderr 报错。检查遇到错误或值冲突时立即停止。

## 输入约定

顶层对象，以下来源三选一，至少一个受管资源。`mode` 默认 `managed`，跳过 `data`，其他值拒绝，原始状态的空实例块也检查模式。计划中的 data 仍需有 change 对象和字符串数组 actions。
受管地址唯一。下文的标识须为非空字符串，通过 Python `str.isprintable()`，无首尾空白，且不含下文列出的不可见字符。此约束适用于地址、资源类型、名称、模块、字符串索引、批准地址、费率键、SKU 及下文要求为标识的字段。含不可见字符的标识直接退出 1，例如 `"aws_db_instance\ufe0f"`、`"aws_db_instance\u034f"`。
三种来源的受管资源类型均转小写后匹配规则，包括销毁、掩码和安全检查。例如 `AWS_DB_INSTANCE` 也检查加密。输出类型、原始状态地址拼接和默认 SKU 保留原始拼写。地址、批准清单、SKU 和费率键均区分大小写。
允许额外 Terraform 元数据。整个输入及参与检查的内嵌策略 JSON 均拒绝重复键、未加引号的非有限数（NaN、Infinity、-Infinity）、指数记法的 JSON 数字，以及解码后键或字符串中的 C0、DEL、C1 控制字符和孤立代理码位。JSON 结构间可正常换行，内嵌策略字符串请用单行。

|来源|结构|
|---|---|
|计划|resource_changes 数组，每项含 address、type、change。change.actions 为单元素 create、delete、update、replace、no-op 数组，或 delete 与 create 的任一排列。create 仅 after 对象，delete 仅 before 对象，缺侧可为 null，其余两侧均为对象。no-op 逐层比较 JSON 类型和值，对象键序无关，数组顺序须一致，1 与 1.00 相等，1/0 与 true/false 不等|
|展示状态|values.root_module 对象下可选 resources 数组，元素含 address、type、values 对象。递归可选 child_modules 数组|
|原始状态|resources 数组，元素含 type、name、可选 module 和 instances 数组。module 为 null 等同省略。实例含 attributes 对象、可选 index_key 字符串或非负整数。地址按 `[模块.]类型.名称` 组合，索引追加方括号，字符串索引用 JSON 引号|

输入嵌套深度受 Python 标准库 JSON 解码器限制，超出其限制退出 1。文本校验、未知值掩码遍历和 no-op 快照比较使用显式栈。对于成功解码且其他字段有效的 550 层数组，no-op 两侧相等时正常生成报告，叶子值变化时按值冲突处理。

可选顶层 unit_rates 为 SKU 到每单位月费的对象，默认空。monthly_budget_cap 为月净增量上限，省略则不比较。
approved_destroy 为唯一地址数组，默认空，每项须匹配有状态删除或替换。
同一输入使用同一币种。快照可补充 quantity（默认 1，允许按用量计费）和 sku（默认资源 type）。
数量、费率、预算、端口和协议编号用定点 JSON 数或十进制字符串，拒绝布尔、指数、空白和前导加号。数量、费率和预算即使写成字符串 `"NaN"`、`"Infinity"` 或 `"-Infinity"` 也会退出 1。
数量、单价、预算及数字索引范围 0 至 1000000000000，数量和单价最多六位小数，预算最多两位，数字索引和端口不带小数点。
`change.after_unknown` 省略或 null 等同空对象。接受布尔或对象，嵌套对象和数组的叶子须为布尔，任一 true 触发 WARN `UNKNOWN_VALUES`。布尔掩码作用于整个子树，根为 true 表示全部未知，缺省掩码按 false 处理。after 存在时，顶层 quantity、sku 掩码必须是布尔，标为未知时可缺省或为 null，非 null 仍须通过校验，计价按未知处理。入站规则和端口的掩码处理见下文，其余安全字段按实际输入校验。

## 规则与边界

全部阈值、费率和规则均为拟议 / PENDING_POLICY_PARAM。仅检查 after 或当前状态的配置。
有状态集合包括下表桶、库、卷、备份及 aws_kms_key、kms_key、aws_vpc、vpc。

|范围|判定|
|---|---|
|桶 aws_s3_bucket、bucket、storage_bucket、google_storage_bucket 及独立 aws_s3_bucket_acl|acl 含首尾空白（按 Python `str.strip()` 判断）或下列不可见字符时退出 1，例如 `" public-read "`。空串不命中。其余字符串转小写后整串匹配 public-read、public-write、public-read-write（例如 PUBLIC-READ），或布尔 public_read/public_write 为 true，触发 CRITICAL `PUBLIC_BUCKET`。三项均允许缺省或 null，类型错误退出 1。独立 ACL 不算有状态桶|
|库 aws_db_instance、aws_rds_cluster、db、database，卷 aws_ebs_volume、volume，备份 aws_db_snapshot、aws_ebs_snapshot、aws_backup_vault、backup|encrypted、storage_encrypted 忽略 null，非布尔属于输入错误，两个布尔值相反属于值冲突。明确 false 触发 CRITICAL `UNENCRYPTED`。均缺省或 null 触发 WARN `UNKNOWN_ENCRYPTION`（下行例外）|
|aws_backup_vault 的 kms_key_arn|缺省、null、空串或纯空白不提供加密依据。其余须为标识，即使有加密标记也校验。有效标识只免除未知提示，不验证 ARN 真实性|
|标签|tags_all、tags 可缺省或为 null。两个对象先分别校验全部值为字符串或 null，再用 tags 覆盖 tags_all。仅对合并后的 env、cost_center、owner 移除下文列出的字符，再去首尾空白。每个缺失、null 或处理后为空的标签只报一条 WARN `MISSING_TAG`。处理后非空且移除过所列字符的标签各报一条 WARN `TAG_FORMAT`。仅去除首尾空白不触发该告警|
|有状态资源的 env 经上述处理后忽略大小写为 prod 或 production|deletion_protection 仅接受布尔或 null，缺省或不为 true 触发 WARN `PROTECTION`。日志未开启触发 WARN `LOGGING`。例如 `"prod\u200b"` 会触发 `TAG_FORMAT`，仍执行两项生产检查|
|生产日志|logging 缺省或为 null 时回退 enabled_cloudwatch_logs_exports。所选值可为布尔、对象、列表或 null。对象含 enabled 时只看该布尔子键，类型不符拒绝。否则 true、非空对象、非空列表视为已开启。显式 false、空列表、空对象不回退|
|有状态 delete/replace|未批准 CRITICAL `DESTROY`，清单命中 WARN `APPROVED_DESTROY`|
|预算|月增量小于或等于上限通过，大于为 CRITICAL `OVER_BUDGET`。create、delete、update、replace 缺费率或计价参数未知时 WARN `UNPRICED`，该行、合计和年化为 null，跳过预算比较|

标识和桶 acl 拒绝以下不可见字符，必需标签值则在检查前移除它们。范围包括所有 Unicode 格式字符（类别 `Cf`，含 U+200B）以及以下码位（范围含两端）。其他组合标记如 U+0301 重音符保留。

- U+034F、U+17B4–U+17B5。
- 变体选择符 U+180B–U+180D、U+180F、U+FE00–U+FE0F、U+E0100–U+E01EF。
- 填充字符 U+115F、U+1160、U+3164、U+FFA0，以及盲文空白 U+2800。

例如，加密的 db 资源若标签为 `{"env":"pro\u034fd","owner":"\ufe0f","cost_center":"\u034f"}`，则 env 报 `TAG_FORMAT` 并按 prod 检查，另两个标签各报 `MISSING_TAG`。缺少删除保护与日志时再报 `PROTECTION` 和 `LOGGING`。这五条均为 WARN，单独出现时严格模式退出 0。
同理，`"pro\u2800d"` 仍触发生产检查，仅含 `"\u2800"` 的 owner 视为缺失。

每行按后值数量乘月费减前值数量乘月费，缺侧为零。状态与 no-op 增量为零。
Decimal 精确汇总后分别按月、按原始净额乘 12 年化，以 ROUND_HALF_UP 保留两位，预算比较采用舍入后月额。行金额独立舍入。
单项 create 的数量与单价均取上限 1000000000000 时，月增量为 1000000000000000000000000.00，年化为 12000000000000000000000000.00。

### 安全组入站

- 检查 aws_security_group、security_group 的 ingress 数组（缺省或 null 为空），以及 aws_vpc_security_group_ingress_rule。aws_security_group_rule 的 after 或当前状态中，属性 type 必须是 ingress 或 egress，egress 跳过公网判定。
- 来源取 cidr_blocks、ipv6_cidr_blocks 数组及 cidr_ipv4、cidr_ipv6、cidr_ip 单值，忽略缺省和 null。每项须为标识且通过 `ipaddress.ip_network` 严格解析，按实际地址族归类。解析后按数值网段合并，IPv6 作用域标识不增加覆盖范围。比如 `::/1` 与 `::%a/1` 只覆盖下半区，与 `8000::/1` 拼合才覆盖整个 IPv6。
- 协议依次取 ip_protocol、protocol 的首个非 null 值，即使该字段标为未知也使用给定值。两项均缺省或为 null 时默认 tcp，显式未知时按下文作条件判断。名称转小写后须匹配 `[a-z][a-z0-9_-]*`。编号须为整数值，`6.0` 等同 `6`，拒绝 `6.1` 等非整数和带空白的协议。
- 内联组的 `after_unknown.ingress` 只能是布尔或按规则下标排列的数组。数组每项必须为布尔或对象。即使 ingress 为空或掩码超出规则条数，也校验全部掩码。允许合法的多余项，仍按其中的 true 触发 `UNKNOWN_VALUES`。整条规则标为 true 时允许该内联规则为 null 并跳过。
- 两种独立规则直接读取 `after_unknown`。内联与独立规则的对象掩码中，ip_protocol、protocol、from_port、to_port 均只接受布尔。删除时即使 after 缺失或为 null，仍校验掩码结构。例如独立规则的 `{"from_port":[]}` 会导致退出 1。

|协议|端口校验与覆盖范围|
|---|---|
|tcp/6、udp/17|要求 `0 ≤ from_port ≤ to_port ≤ 65535`。仅对应掩码为 true 时允许缺省或 null，例如 `{"ingress":[{"from_port":true}]}`。仍校验另一端、协议和来源，区间不完整时该规则不参与公网判定|
|-1/all|两端均可单独缺省或为 null。提供的非 null 端口须为 0 至 65535 的整数，两端均有值时须满足 from_port ≤ to_port。校验后按 TCP 和 UDP 全端口计算，即使两端均为 0 或 443|
|icmp/1、icmpv6/58|跳过端口值与公网判定|
|其他格式有效的协议|跳过端口值与公网判定，触发 WARN `PROTOCOL`。字符串 `"NaN"` 和 `"Infinity"` 转小写后符合协议名称语法，只有此告警时严格模式退出 0。字符串 `"-Infinity"` 不符合名称或编号语法，退出 1|

前两行的非 null 端口即使标为未知也校验，拒绝布尔、小数、指数、带空白或前导加号的值。TCP/UDP 使用给定的完整区间。

- 同一资源内，同一协议、同一端口的来源并集覆盖整个 IPv4 或 IPv6 即公网，包括 `0.0.0.0/1` 与 `128.0.0.0/1` 拼合。覆盖 22、3389、3306、5432、6379 任一端口触发 CRITICAL `PUBLIC_PORT`，仅覆盖其他端口触发 WARN `PUBLIC_INGRESS`。单条已覆盖公网的规则独立报告，其余规则合并检查。不同资源地址之间不拼合。
- 两个协议字段都无值，且任一协议掩码为 true（含继承）时，仅假设协议为 TCP。依赖此假设的公网暴露报 WARN `PUBLIC_PORT` 或 WARN `PUBLIC_INGRESS`，消息注明“若为 TCP”。例如公网 22 端口的 protocol 为 null 且协议掩码为 true 时，`UNKNOWN_VALUES` 与 `PUBLIC_PORT` 均为 WARN，无其他红线时严格模式退出 0。未标为未知的默认 TCP 仍按普通规则判定。
- 合并检查分别记录敏感端口和是否有普通端口暴露。先报告已确认的覆盖，再比较假设成立后的覆盖。新增敏感端口时只为这些端口报 WARN `PUBLIC_PORT`。没有新增敏感端口且首次出现普通端口暴露时，报 WARN `PUBLIC_INGRESS`。例如已确认仅 22 对公网开放，假设成立后 443 也开放，则保留 22 的 CRITICAL 并追加普通端口的条件告警，严格模式退出 2。

### IAM 与桶策略

检查 aws_iam_policy、aws_iam_role_policy、aws_iam_user_policy、aws_iam_group_policy、iam_policy、桶和 aws_s3_bucket_policy 的 policy。缺省或 null 跳过，否则须为对象或编码该对象的 JSON 字符串。Statement 为单对象或非空对象数组。

- 每条 Effect 为 Allow 或 Deny。Action 与 NotAction 必须且只能选一项，Resource 与 NotResource 同理。四个字段均接受单个标识或非空标识数组。所有语句均校验结构，只有 Allow 参与告警。
- NotResource 为 `"*"` 或其数组中包含 `"*"` 时，该语句排除了全部资源，不触发任何策略告警，包括 `CONDITIONAL_POLICY`。其他语句独立检查。
- 同一 Allow 的 Action 含 `*` 或 `*:*` 且 Resource 含 `*` 触发 CRITICAL `IAM_WILDCARD`。
- 桶和 aws_s3_bucket_policy 的可选 Principal 为标识、非空标识数组或对象。对象只取 AWS 子键，格式同前两种。缺省或对象不含 AWS 时不判匿名。其余 Allow 语句中，Principal 或其 AWS 含字面量 `*` 且 Action 匹配 `s3:GetObject`、`s3:PutObject`、`s3:DeleteObject` 任一项，触发 CRITICAL `PUBLIC_BUCKET`。除上述全部排除情形外，不解析 Resource 或 NotResource 的实际覆盖范围，也不推导 NotAction 补集。操作忽略大小写，`*` 匹配任意长度，`?` 匹配单字符，包括 `*`、`*:*`、`s3:*`、`s3:GetObject*` 等模式。两条红线可同时触发。
- 可选 Condition 为运算符到条件对象的映射。运算符名和条件键为标识，条件值为非空白字符串、布尔、数值或这些值的非空数组。仅当 Condition 和每个运算符的对象均非空时，命中的同一条语句改报一条 WARN `CONDITIONAL_POLICY`。`{}` 或 `{"StringEquals": {}}` 保留原告警。仅检查结构，不判断条件实际约束力。

## 输出与限制

JSON 顶层 title、policy、disclaimer 为字符串，resources 为行数组（address、type、action、monthly_delta），
action 为单动作名、replace 或 state。alerts 为数组（address，预算项为 null；level 为 WARN 或 CRITICAL；code、message 为字符串）。
cost_complete 为布尔，出现 UNPRICED 时为 false，否则为 true。每行的 monthly_delta 和顶层的 monthly_delta、annual_delta、monthly_budget_cap 均为两位定点字符串或 null（未知或未设置）。Markdown 展示风险和成本表。
Markdown 在告警地址、成本表地址及资源类型中将字面量 `&` 写为 `&amp;`，防止渲染时解析字符引用。例如 `db.main["&#97;"]` 与 `db.main["a"]` 渲染后仍可区分。批准匹配与 JSON 输出使用原始地址。

仅供 apply 前辅助预审，未访问云端，不构成最终安全审计或账单。请使用脱敏地址和输入。
不解析 HCL、时间线、跨资源依赖、实际授权优先级、外部日志配置或用量阶梯。资源类型转小写后仍未匹配时，仅检查通用输入约束、未知值、标签与费用。上述字符检查不识别所有视觉相似字符。
原生计划可能需补充计价字段，未知项须人工复核。批准清单由调用方核验。

## 资源索引

- engine.py 提供 CLI 和内置演示。
- test_engine.py 提供规则、回归、文档示例与进程内 CLI 测试，不启动子进程。
- SKILL.md 提供输入输出及边界说明。
