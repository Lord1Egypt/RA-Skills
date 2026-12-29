---
name: mtls-spiffe-mesh-authz-audit
display_name: "零信任服务网格 mTLS / SPIFFE 身份策略、明文降级与 L7 东西向鉴权静态审计器"
version: "1.0.0"
description: "Offline audit of normalized mesh policies and approved HTTP access."
description_zh: "离线检查明文降级、身份格式、敏感服务授权、拒绝冲突与未批准的跨服务访问。"
---
# 服务网格策略静态审计

适合变更前检查 PeerAuthentication 与 AuthorizationPolicy 快照。仅为静态辅助工具，不能替代最终审计。
所有分级、基线和上限均为**拟议 / PENDING_POLICY_PARAM**。仅用 Python 3.10+ 标准库。

## 使用示例

在本目录运行。必选且只能选 `--demo` 或 `--input 路径`，可选 `--format json|md`（默认 md）和 `--strict-exit`，帮助 `-h` 或 `--help`。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input snapshot.json --format json --strict-exit
```

前两条分别返回 2、0。第三条使用以下 UTF-8 snapshot.json，返回 0，放行 1 条，未批准 0 条，无告警。

```json
{
  "environment": "production",
  "rootNamespace": "mesh",
  "maxUnauthorized": "0",
  "identities": ["spiffe://mesh.test/ns/shop/sa/cart"],
  "services": [{
    "id": "pay", "namespace": "shop", "category": "payment",
    "labels": {"app": "pay"},
    "surfaces": [{"method": "POST", "path": "/pay",
                  "approved": ["spiffe://mesh.test/ns/shop/sa/cart"]}]
  }],
  "peerAuthentications": [
    {"id": "global", "namespace": "mesh", "spec": {"mtls": {"mode": "STRICT"}}}
  ],
  "authorizationPolicies": [
    {"id": "baseline", "namespace": "mesh", "spec": {}},
    {"id": "checkout", "namespace": "shop", "spec": {
      "selector": {"matchLabels": {"app": "pay"}},
      "action": "ALLOW",
      "rules": [{
        "from": [{"source": {"principals": ["spiffe://mesh.test/ns/shop/sa/cart"]}}],
        "to": [{"operation": {"methods": ["POST"], "paths": ["/pay"]}}]
      }]
    }}
  ]
}
```

## 输入约定

使用上例结构的 UTF-8 JSON（可带 BOM），拒绝重复键、未知字段、指数记法和非有限数。字符串字段须非空，无首尾空白，不含 C0、DEL、C1、U+2028、U+2029 或孤立代理码点。除注明可选项外字段必填。

- environment 为 production 或 nonproduction。rootNamespace 指网格根命名空间。命名空间及 id 为 1–63 位小写字母、数字或连字符，首尾为字母数字。服务 id 唯一，两类策略共用唯一 id 集合。
- maxUnauthorized 可选，默认 0。普通十进制数或十进制字符串，值须为非负整数，整数值最多 50 位。允许全零小数部分及负零，字符串可有前导零。数字和字符串均禁止指数和正号，不接受布尔值。
- identities 为非空去重身份数组。使用完整 `spiffe://<domain>/ns/<ns>/sa/<sa>`，domain 和 sa 为点分小写 DNS 标签，总长各至多 253，ns 为一个标签。导入前需将原生无方案主体规范化为 URI。
- services 非空。category 必须按业务标为 payment、admin 或 other。labels 是字符串字典，可空。键允许英文字母、数字、点、下划线、连字符、斜线，值同键但不含斜线。
- surfaces 非空，服务内 method 与 path 组合唯一。method 匹配 `[A-Z][A-Z0-9-]*`。path 从 / 开始，仅含英文字母、数字、点、下划线、波浪号、斜线和连字符，无双斜线及单独的 . 或 .. 段。approved 是 identities 的去重子集，可空。
- peerAuthentications 和 authorizationPolicies 均为数组，可空。每项含 id、namespace 和 spec。spec 所有字段可选。两类均支持 selector，其可选 matchLabels 同 labels，逐项相等才命中。空选择器覆盖整个命名空间，根命名空间跨空间生效。拒绝根级非空认证选择器。
- 认证 spec 支持 mtls 和 portLevelMtls。mtls 对象仅含可选 mode，取 STRICT、PERMISSIVE、DISABLE 或 UNSET（默认，继承上级）。portLevelMtls 为无前导零的 1–65535 端口字符串到同型对象的映射，非空时须有非空选择器。默认模式按工作负载、命名空间、网格依次查找，同服务同级多策略报输入错误。
- 授权 spec 支持 action（默认 ALLOW，另可 DENY）和 rules 数组（默认空）。规则可含 from 和 to 数组，每项分别须含 source 或 operation 对象。source 可含 principals 数组，operation 可含 methods 和 paths 数组。规则之间、同一数组内为或，来源和操作之间、同一操作的方法与路径之间为且。
- principals 元素为完整身份或 `*`。`["*"]` 匹配所有有身份的请求，**不覆盖匿名请求**。省略 from、`from: []`、任一 source 省略 principals 或指定 `principals: []` 均不限来源，覆盖匿名请求。
- 省略 to 或 `to: []` 表示所有操作。methods 和 paths 各自省略、为空数组或含 `*` 时，该维度不限。精确方法和路径遵循上述接口格式。策略路径也可用末尾单个 `*` 做字符串前缀匹配，**去掉星号后的前缀本身必须是规范化路径**。`/*` 覆盖全部路径。`/.*` 去掉星号后含独立的 `.` 段，输入错误，返回 1。`/.well-known/*` 合法，可匹配 `/.well-known/status`。

## 规则与边界

|条件|结果|
|---|---|
|任意认证默认或端口 PERMISSIVE、DISABLE，即使被覆盖|PLAINTEXT_DOWNGRADE，生产 CRITICAL，其他 WARNING|
|服务继承后仍为 UNSET|STRICT_UNVERIFIED，同上|
|策略主体通过字符串校验且不是 `*`，但 URI 格式错误|INVALID_SPIFFE，CRITICAL，按字面比较，不匹配合法清单身份|
|服务缺少下述两种默认拒绝基线|MISSING_DEFAULT_DENY，有适用 ALLOW 时 WARNING，无适用 ALLOW 时 CRITICAL|
|payment 或 admin 的 ALLOW 规则不限来源、含主体 `*`，或任一操作全开方法或路径（含 `/*`）|SENSITIVE_WILDCARD，CRITICAL，每条命中规则对每个适用服务报一次|
|同一服务 ALLOW 与 DENY 在主体、方法、路径均有交集，包括部分遮蔽|DENY_SHADOW，每策略对一次 CRITICAL，不限于清单样本|
|未批准边数 < 上限或 = 上限|不触发超限|
|未批准边数 > 上限|EXPOSURE_LIMIT，CRITICAL|

DENY 优先。无适用 ALLOW 时其余请求放行，有适用 ALLOW 时须至少匹配一条 ALLOW 规则。空 rules 不匹配请求，单个空对象规则匹配全部。
每个登记身份与服务接口组合只计一次。未列入对应 approved 的放行边计入未批准数。无时间、比例或区间输入。

### 默认拒绝基线与放行图

服务的适用策略满足以下任一条件时，`defaultDeny` 为 true。

1. 存在独立的 ALLOW 策略，其 rules 省略或为 `[]`。
2. 存在一条 DENY 规则，来源不限（含匿名），且同一个 operation 同时覆盖全部方法和全部路径。省略或留空 to 也满足全操作条件。

以输入示例为准，仅将 authorizationPolicies 换成一条根命名空间 DENY 策略（id 为 stop），rules 中只放下表的一条规则。图只统计登记身份，三种情况的 `graph` 均为 `[]`、`allowed` 均为 `"0"`，基线判定还要检查匿名覆盖范围。

|唯一的 DENY 规则|defaultDeny|告警|`--strict-exit` 退出码|
|---|---|---|---|
|`{"from":[{"source":{"principals":["*"]}}]}`|false|CRITICAL MISSING_DEFAULT_DENY|2|
|`{"from":[{"source":{"principals":[]}}]}`|true|无|0|
|`{}`|true|无|0|

## 输出与限制

JSON 顶层含字符串 title、environment、policy（参数标记）、disclaimer（免责声明）、maxUnauthorized、allowed（放行数）、unauthorized（未批准数），三个数量均为规范化整数字符串。另含三个数组。

- services 项含 id、defaultMtls（不含端口覆盖）、defaultDeny（布尔，是否存在上述基线）。
- graph 项含 identity、service（服务 id）、method、path、approved（布尔）。
- alerts 项含 level（WARNING 或 CRITICAL）、code、target（策略 id、服务 id 或 mesh）、message。

Markdown 展示摘要、风险提示、服务基线和放行图。图中路径使用行内代码，保留 `/_pay_` 等路径的下划线，JSON 的 path 保留原值。输入或参数错误返回 1，错误写入标准错误。有效输入默认返回 0，严格模式遇 CRITICAL 返回 2，仅有 WARNING 或无告警时返回 0。
图不推断匿名、未登记身份、未知接口、证书有效性、信任关系或真实流量。仅处理上述字段，未模拟代理路径改写、其他条件或 L3/L4 网络策略。格式异常的策略身份须修正后再复核图。

## 资源索引

- `engine.py` 提供离线 CLI 和内置示例。
- `test_engine.py` 提供标准库单元测试，在同一进程调用 CLI 入口并检查输出及退出码。
- `SKILL.md` 提供输入样例和判定口径。
