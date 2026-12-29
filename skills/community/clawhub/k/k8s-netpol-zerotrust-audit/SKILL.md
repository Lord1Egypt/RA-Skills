---
name: k8s-netpol-zerotrust-audit
display_name: "Kubernetes NetworkPolicy 零信任东西向可达性、默认拒绝缺口与横向移动路径静态审计器"
version: "1.0.0"
description: "Audit explicit isolation, DNS, IPv4 exposure and lateral reachability in an offline pod snapshot."
description_zh: "离线核查生产默认拒绝、敏感路径、元数据与全网出口，量化各 Pod 失陷影响。"
---
# 使用示例

适用于策略变更前复核与生产隔离巡检。Python 3.10+，仅标准库。在技能目录运行。

~~~bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input snapshot.json --format json --strict-exit
~~~

`--demo` 与 `--input` 必选其一。输入为 UTF-8 JSON 文件（可带 BOM），路径 `-` 读取标准输入。
`--format json|md` 默认 json。成功返回 0，启用 `--strict-exit` 且存在 CRITICAL 返回 2，输入错误返回 1。
演示含 edge → api → vault，卫生分 50.00，以上两条演示命令分别退出 2 和 0。
以下 snapshot.json 示例应得 100.00 分、无告警、退出 0，唯一直接边为 job → dns（示例端口 UDP/53）。

```json
{
  "namespaces": [{"name":"prod","production":true,"labels":{}}],
  "pods": [
    {"id":"job","namespace":"prod","ip":"10.1.0.1","labels":{"app":"job"},"role":"internal"},
    {"id":"dns","namespace":"prod","ip":"10.1.0.2","labels":{"app":"dns"},"role":"dns"}
  ],
  "policies": [
    {"name":"deny","namespace":"prod","podSelector":{},"policyTypes":["Ingress","Egress"]},
    {"name":"query","namespace":"prod","podSelector":{"matchLabels":{"app":"job"}},
     "policyTypes":["Egress"],"egress":[{"to":[{"podSelector":{"matchLabels":{"app":"dns"}}}],
     "ports":[{"protocol":"UDP","port":53},{"port":53}]}]},
    {"name":"reply","namespace":"prod","podSelector":{"matchLabels":{"app":"dns"}},
     "ingress":[{"from":[{"podSelector":{"matchLabels":{"app":"job"}}}]}]}
  ],
  "blastWarnPct":100
}
```

## 输入契约

只收扁平快照，拒绝重复键、未知字段和缺失必填项。字符串及键禁止 C0、DEL、C1 控制字符
（U+0000–001F、U+007F–009F），转义后同样拒绝。下列字段除标明可选外均必填。
名称及 ID 为 1–63 位 ASCII 小写字母、数字或内部连字符。标签为字符串映射，
键名及非空值为 1–63 位 ASCII 字母数字，可含内部分隔符 `-_.`。键可带以斜杠分隔的前缀，
前缀最长 253 位，由符合名称规则的各段以点连接。

- namespaces 非空数组，name 唯一，production 布尔，labels 自动补齐 kubernetes.io/metadata.name，冲突报错。
- pods 非空数组，逐个列出副本。id 全局唯一，namespace 已声明，ip 为全局唯一的 IPv4 点分十进制字符串。
  排除整个 0.0.0.0/8、127.0.0.0/8、169.254.0.0/16（链路本地）、224.0.0.0/4 和 240.0.0.0/4。
  这些限制只用于 Pod 地址，ipBlock 仍可描述上述网段，元数据地址仍独立核查。
  labels 为 Pod 标签，role 精确取 public、dmz、internal、database、kms、etcd、dns。
  可选 needsDNS 布尔，dns 默认 false，其余默认 true。
- policies 数组可空。name 在 namespace 内唯一，namespace 已声明，podSelector 只选本空间。
  可选 policyTypes 为 Ingress、Egress 的非空无重复数组。省略时含 Ingress，egress 非空再含 Egress。
  可选 ingress、egress 为规则数组，默认空，非空方向必须启用。
- 规则的可选 from（入站）或 to（出站）为 peer 数组，可选 ports 为端口对象数组。
  两组之间取交集，组内取并集，缺省或空数组表示该组不限。空规则放行全部。
- peer 为非空对象。podSelector 单独使用限本空间，namespaceSelector 单独使用选中空间内所有 Pod，
  同一 peer 同时指定则取交集。另一种形式为独占字段 ipBlock，含规范 IPv4 cidr 和可选 except 严格子网数组。
- 选择器可含 matchLabels 映射和 matchExpressions 数组，所有条件须同时成立，空选择器全选。
  表达式含 key、operator 和可选 values 数组。In、NotIn 要求非空值列表，NotIn 也匹配缺键。
  Exists、DoesNotExist 只检查键存在性，values 省略或为空。
- 端口对象可含 protocol（TCP 默认、UDP、SCTP）、port（1–65535 整数，默认该协议全部端口）、
  endPort（须有 port，闭区间上界不小于 port 且不超过 65535）。
- 可选 blastWarnPct 为 0–100 的 JSON 数字，最多两位有效小数，默认 50。全部分级和评分阈值均为拟议 / PENDING_POLICY_PARAM。

port、endPort 和 blastWarnPct 只收有限 JSON 数字，拒绝布尔值、数字字符串及带 `e` 或 `E` 的科学计数法
（包括 `5.3e1`、`1e2`）。按 Decimal 精确值校验，忽略小数末尾的零，超出有效精度直接报错。
端口 `53.000` 等于 53，阈值 `100.000` 输出 `100.00`，阈值 `-0.00` 归一为 `0.00`。

## 规则与边界

|检查|判定|级别|
|---|---|---|
|NS_DENY_GAP / POD_DENY_GAP|生产空间缺空选择器拒绝策略，或生产 Pod 缺匹配的拒绝策略，分方向核查|WARN|
|ALLOW_ALL|任意 Pod 未被该方向策略选中，或全网规则合计放行三协议全部端口|CRITICAL|
|WORLD_EGRESS / METADATA|不限对端或显式无例外 0.0.0.0/0，或允许 169.254.169.254，任一端口即计|CRITICAL|
|DNS_BLOCKED|需要解析，UDP/53 和 TCP/53 中确定受阻一项 / 两项|WARN / CRITICAL|
|DNS_UNKNOWN|没有 dns Pod，至少一个协议存在可能的出站目标。若另一协议确定受阻，同时报 WARN DNS_BLOCKED|WARN|
|SENSITIVE_PATH|public 或 dmz 到 database、kms、etcd，每对给一条最短路径|CRITICAL|
|BLAST_RADIUS|精确比例小于或等于阈值 / 大于阈值|无 / WARN|

拒绝策略指启用对应方向且该方向规则为空。所有匹配策略的允许规则叠加，显式拒绝不抵消放行。
按源出站与目标入站协议和端口交集建有向边，忽略自环。广度优先按 ID 排序遍历。
DNS 按协议分别检查，可以由不同解析器满足。needsDNS 为 false 时跳过。

- role 为 dns 且 needsDNS 为 true 时，视为可在同一 Pod 内解析。自身流量豁免策略检查，
  双向拒绝和显式放行自身都不触发 DNS 告警，也不增加自环。其他 Pod 访问它仍须双向放行。
- 其他角色且已列出 dns Pod 时，每种协议须至少有一个目标同时满足源出站和目标入站。没有出站候选记出站受阻，
  有候选但均不允许入站记入站受阻。
- 未列出 dns Pod 时，只判断出站是否可能允许新增解析器，不推断其入站。未隔离或匹配端口的规则不限对端时，
  该协议可能放行。限定对端时，同一条规则须同时匹配端口和至少一个可行 peer。
  ipBlock 扣除全部 except 的并集、上述禁用地址段和已占用 Pod 地址后须有剩余地址。
  namespaceSelector 须匹配至少一个已声明空间，省略时限策略所在空间。Pod 标签可未知，但同键的
  matchLabels 与 In 的交集扣除 NotIn 后须非空，要求存在的键不能同时要求不存在。
  无可行规则的协议记出站受阻。两项都受阻时仅报 CRITICAL DNS_BLOCKED，不报 DNS_UNKNOWN。

影响比例为可达其他 Pod 去重数除以其他 Pod 总数乘 100，单 Pod 为零。
卫生分为无 Pod 级告警的 Pod 占比乘 100，空间告警单列。Decimal 计算，展示按 ROUND_HALF_UP 保留两位。

## 输出与限制

JSON 根对象含 title、disclaimer、policy（拟议标记）、blastWarnPct、hygieneScore（后两项为定点字符串），以及

- coverage 数组按方向列出生产空间和所有 Pod，含 scope（namespace 或 pod）、id、direction、defaultDeny 布尔，pod 行另含 isolated、allowAll 布尔。
- graph 按源 ID 映射到目标 ID 与一个协议/端口示例的映射。blastRadius 数组含 id、reachable（ID 数组）、count 整数、pct 定点字符串。
- sensitivePaths 为 ID 路径数组的数组。alerts 数组含 level、code、subject（空间名或 Pod ID）、detail。
- Markdown 展示风险及路径、覆盖和可达性表。

仅为静态辅助工具，非最终审计结论。假设逐跳失陷，按快照 IP 匹配 CIDR，未模拟监听、真实漏洞、
Service 地址转换、主机网络或插件差异。不合并多个不同 CIDR 推断全网。不支持 YAML、IPv6、命名端口。
按 Pod 对计算，适合有限规模快照。仅输入脱敏数据。

## 资源索引

- engine.py 提供 CLI 与内置演示。
- test_engine.py 提供标准库回归测试，在同一进程中调用 CLI 入口，不启动子进程。
