---
name: k8s-manifest-security-sizer
display_name: "Kubernetes 资源配额、HPA 扩缩容、OOM 风险与 Pod 安全基线静态审计器"
version: "1.0.0"
description: "Offline JSON checks for workload sizing, CPU autoscaling, quotas and Pod security risks."
description_zh: "部署前检查资源声明、扩容峰值、命名空间配额与容器安全风险。"
---
# Kubernetes 部署前静态审计

适用于上线评审、扩容规划与流水线预检。全部风险分级及策略阈值均为**拟议 / PENDING_POLICY_PARAM**。
仅作静态辅助检查，不是运行时准入控制器或最终审计结论。无网络访问，无集群查询，不预测实际 OOM。

## 使用示例

Python 3.10+，在仓库根目录运行。将下方 JSON 保存为当前目录的 case.json。

~~~bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
~~~

--demo 与 --input 路径必选其一。--format 可选 json（默认）或 md。--help 查看帮助。
正常返回 0，参数、文件或输入错误返回 1。加 --strict-exit 时出现 CRITICAL 返回 2，只有 WARN 仍返回 0。
演示数据含严重风险，下例返回 0 且 alerts 为空。

~~~json
{
  "production": true,
  "nodes": [{"name":"node-a","allocatable":{"cpu":"2","memory":"2Gi"}}],
  "manifests": [
    {"kind":"Deployment","metadata":{"name":"worker"},"spec":{
      "replicas":2,
      "template":{"spec":{"containers":[{
        "name":"main","image":"worker:v1",
        "resources":{
          "requests":{"cpu":"250m","memory":"128Mi"},
          "limits":{"cpu":"250m","memory":"128Mi"}
        }
      }]}}
    }},
    {"kind":"HorizontalPodAutoscaler","metadata":{"name":"scale"},"spec":{
      "scaleTargetRef":{"kind":"Deployment","name":"worker"},
      "minReplicas":2,"maxReplicas":4,"targetCPUUtilizationPercentage":75
    }},
    {"kind":"ResourceQuota","metadata":{"name":"budget"},"spec":{
      "hard":{"pods":"4","requests.cpu":"1","limits.memory":"512Mi"}
    }}
  ]
}
~~~

## JSON 输入

使用审计所需的 JSON 字段子集，示例省略了与审计无关的部署字段。UTF-8，可带 BOM。禁止重复键。
所有 JSON 数字令牌最多 40 个字符（含负号和小数点），禁止非有限数和科学计数法。整数按数值判断，允许小数部分全为零。
所有键和字符串值解码后均不得含 C0（U+0000 至 U+001F）、DEL（U+007F）或 C1（U+0080 至 U+009F），
包括转义后出现的控制字符和未参与计算的字段。字符串外的 JSON 排版空白不受此限制。输入错误返回 1，不生成报告。
根对象仅有 nodes、manifests（均为非空数组）和可选 production（布尔，默认 false，对全部工作负载生效）。

- nodes 每项仅含唯一 name 和 allocatable，后者须有正 cpu、memory，填节点可分配总量。
- manifests 每项须含 kind、metadata.name、spec。metadata.namespace 默认 default。
  namespace/kind/name 联合唯一。对象、命名空间、节点、卷和容器名称使用小写 DNS 子域形式。
  总长最多 253 字符，每段 1 至 63 个小写英文字母、数字或短横线，首尾为字母或数字，段间用点分隔。至少一个工作负载。
- Deployment、StatefulSet、ReplicaSet 读取 spec.replicas（默认 1，可为 0）、spec.template.spec 和可选 template.metadata.labels。
  Pod 直接读取 spec 和 metadata.labels，固定一副本。labels 和 matchLabels 均为字符串映射，
  键非空，值可为空。任一侧的键或值含控制字符均在匹配前报输入错误，即使双方完全相同。
- Pod 规格含非空 containers 和可选 initContainers 数组。可选 hostNetwork、hostPID 为布尔，
  securityContext.runAsUser 为 0 至 4294967295 的整数，volumes 数组每项有唯一 name，hostPath.path 须以 / 开头。
- 两类容器共用唯一 name，须有 image。可选 resources 仅含 requests、limits 资源映射，
  securityContext 读取 privileged、allowPrivilegeEscalation（布尔）、runAsUser（容器优先，0 至 4294967295 的整数）。
- 以下安全字段在各自位置必须精确拼写。Pod 规格检查 hostNetwork、hostPID、securityContext，
  Pod 的 securityContext 检查 runAsUser，卷条目检查 hostPath。普通和初始化容器检查 securityContext，
  其中检查 privileged、allowPrivilegeEscalation、runAsUser。
  若其他键去掉空白和 Unicode 格式字符（Cf）后经大小写折叠与上述同层字段相同，返回输入错误 1，
  即使另有正确键或值为 false。例如 `Privileged`、`privileged `、`privile\u200bged` 均无效，不推断已启用特权。
- image 的引用部分须完整匹配 `[A-Za-z0-9._:/-]+`，最后一个 / 后的部分须非空且不能以冒号结尾。
  可追加一个 `@算法:摘要`，仅接受 sha256、sha384、sha512，分别要求 64、96、128 位小写十六进制字符。
  算法不支持、摘要缺失、过短（如 `worker:latest@sha256:a`）、过长或编码错误均返回 1。
- 可选 env 为对象数组，name 在同一容器内区分大小写且唯一，须完整匹配 `[A-Za-z_][A-Za-z0-9_.-]*`。
  先校验名称，再匹配敏感后缀，故 `1_API_KEY` 无效。value 必须为字符串，valueFrom 必须为非空对象。
  两字段互斥，同时缺省等同于 `value=""`，如 `{"name":"API_KEY"}` 不告警。
  显式 null、空 valueFrom 或同时提供两字段（即使 value 为空串）均返回 1。
- HorizontalPodAutoscaler 的 spec.scaleTargetRef.kind 和 name 须唯一指向同命名空间非 Pod 工作负载。
  minReplicas 默认 1，必填 maxReplicas。使用 targetCPUUtilizationPercentage 或唯一 metrics 项
  {"type":"Resource","resource":{"name":"cpu","target":{"type":"Utilization","averageUtilization":75}}}。
  HPA 副本上下限与 CPU 目标为正整数，最小副本不得超过最大值。副本数、CPU 目标和 pods 配额上限为 2147483647。
- PodDisruptionBudget 必须提供 spec.selector 对象，仅支持 matchLabels。
  同命名空间内任一选择器的全部键值对与 Pod 标签精确匹配即视为覆盖。缺少 matchLabels 或其为空映射时，
  仅接受 apiVersion 为 policy/v1，匹配该空间全部 Pod。仅检查选择器覆盖，不验证可中断数。
- LimitRange 每空间至多一个，spec.limits 仅一项 type=Container，可选 min、max、default、
  defaultRequest、maxLimitRequestRatio 资源映射。默认请求与限制须在区间内且顺序正确，比率至少 1。
- ResourceQuota 的 spec 仅含非空 hard，支持 pods（非负整数或数字字符串）、requests.cpu、
  requests.memory、limits.cpu、limits.memory。cpu、memory 为对应 requests 别名，不能重复。
- 资源映射只支持 cpu、memory。可用非负普通十进制数或字符串。字符串允许省略小数点前的零，
  小数点后须有数字，禁止空白、前导加号和科学计数法。单位可省略，仅字符串可带单位，区分大小写。
  m 表示乘 0.001，k、M、G、T、P、E 依次为 1000 的 1 至 6 次方，Ki、Mi、Gi、Ti、Pi、Ei 对应 1024 的幂。
  换算前系数最多 40 位有效数字（去掉前导零，保留小数末尾的零）、24 位小数。负零按零处理。
  **仅在换算后**检查上限 9223372036854775807（含）和精度。CPU 按核精确到 0.001，内存按整字节，比率按 0.001。
  例如 `9223372036854775808m` 等于 `9223372036854775.808` 核，`9223372036854775807000m` 恰好达到上限。
  上限逐项检查，合计可超过该值。零视作未提供正资源，节点不允许零。

### 环境变量的 Secret 引用

直接使用非空 valueFrom 的变量本身不触发 PLAINTEXT_SECRET。只有 valueFrom 仅含 secretKeyRef，
且该对象仅含 name、key 和可选的布尔 optional 时，才标记为 Secret 来源。name 和 key 都必须是含非空白字符的字符串。
其他非空 valueFrom 仍可输入，但不能据此豁免后续别名。这里只判断声明结构，不检查 Secret 是否存在或能否读取。

按同一容器的 env 数组顺序检查。若 value 完整等于 `$(变量名)`，且该名称区分大小写地指向前面已标记的
Secret 来源，则本项也标记为 Secret 来源，支持逐项传递。例如以下两项按此顺序放入 main 的 env，严格模式返回 0。

~~~json
[
  {"name":"SOURCE","valueFrom":{"secretKeyRef":{"name":"app-credentials","key":"password"}}},
  {"name":"DB_PASSWORD","value":"$(SOURCE)"}
]
~~~

交换顺序或改用 `$$(SOURCE)` 时，DB_PASSWORD 触发 CRITICAL，严格模式返回 2。自引用、跨容器引用、
普通字面值或其他来源的别名、额外空白、拼接文本或多个引用均不豁免。检查器不展开实际值，也不从 envFrom 推断来源。

## 判定边界

|检查项|规则|
|---|---|
|显式声明|缺失或为零的 request、CPU limit 为 WARN，内存 limit 为 CRITICAL。普通容器受 CPU HPA 管理时缺正 CPU request 另报 CRITICAL，即使可以推导默认值|
|估算|显式 request 优先，其次同资源显式 limit，再取 defaultRequest。显式 limit 优先于 default。余缺按零计入小计，缺上限时小计不代表真实上限|
|资源冲突|请求超过已配置限制为 CRITICAL，相等允许。请求低于 min、请求或限制超过 max、设 max 却无正限制、设比率却缺正请求或正限制、限制大于请求乘配置比率均为 CRITICAL|
|QoS|每个容器两种资源请求与限制均正且相等为 Guaranteed，全零为 BestEffort，其余为 Burstable。后两者 WARN|
|容量|逐项取普通容器和与串行初始化容器最大值中的较大者。当前乘声明副本，峰值乘声明与 HPA 上限较大者。请求总和超过容量 CRITICAL，限制超过容量 WARN，等于不报|
|配额|同空间全部工作负载当前或峰值超过任一 hard 项为 CRITICAL，等于不报|
|HPA|声明副本在闭区间外 WARN。目标百分比可超过 100，普通容器 CPU 请求和乘目标百分比超过完整正限制总和时 WARN|
|可用性|生产环境下，声明副本数或 HPA 下限为 1 且未匹配 PDB 时触发 SINGLE_REPLICA（WARN）|
|安全|privileged、hostNetwork、hostPID 为真、声明 hostPath 卷、有效 UID 显式为 0 均为 CRITICAL。显式允许提权为 WARN|
|镜像|无摘要时，若引用末段不含冒号或以 `:latest` 结尾，触发 LATEST_IMAGE（WARN）。摘要格式通过校验时，即使带 `:latest` 也不触发|
|凭据|敏感名称的非空 value 除上述 Secret 别名外均触发 PLAINTEXT_SECRET（CRITICAL）。名称以 password、passwd、pwd、secret、token、api_key、private_key、access_key、clientsecret 或 accesstoken 结尾。忽略大小写，词前须为开头或点、下划线、短横线。key 前可用下划线、短横线或直接相连。末尾可追加分隔符和 value。仅为线索，不回显值|

## JSON 输出

- title、policy、disclaimer 为标题、拟议标识和免责声明，production 为布尔。
- allocatable 为 cpu、memory 合计。totals 含 current、peak。namespaces 按工作负载所在空间映射同结构。
  每阶段含 pods、requests.cpu、requests.memory、limits.cpu、limits.memory，点号是键名的一部分。
- workloads 数组每项含 id、replicas、minReplicas、maxReplicas、targetCPUUtilizationPercentage
  （无 HPA 时后三项为 null）、pdb（布尔）、qos、perPod（同阶段结构）、containers（容器名映射四项资源，不含 pods）。
- alerts 数组每项含 level（WARN 或 CRITICAL）、code、location、message。全部报告数值为定点十进制字符串。
- Markdown 汇总集群、工作负载与风险。Decimal 采用 ROUND_HALF_UP，拒绝超精度输入，不对比较值提前舍入。

## 局限与资源索引

只核算提供的对象，不扣除外部用量，不模拟调度、滚动更新、准入变更或完整安全标准。
不支持 Pod 级资源、overhead、临时容器、容器条目上的 restartPolicy、其他 HPA 指标或带作用域配额。
未审计的清单元数据和部分规格字段在通用输入检查后忽略。安全字段拼写检查只覆盖上列位置及变体，
其他拼写错误仍可能漏检，不能替代完整 API 校验。镜像标签和敏感名称采用启发式识别。
镜像摘要只检查语法，不查询镜像仓库，不验证镜像是否存在、内容是否与摘要相符或来源是否可信。

- engine.py 提供离线 CLI 与内置演示。
- test_engine.py 提供边界、输入及 CLI 回归测试。
- SKILL.md 为参数和判定说明。
