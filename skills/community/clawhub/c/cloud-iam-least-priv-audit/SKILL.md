---
name: cloud-iam-least-priv-audit
display_name: "多云 IAM 最小权限策略、提权路径（Privilege Escalation）与跨账号信任静态审计器"
version: "1.0.2"
description: "Offline review of normalized IAM grants, privilege escalation indicators, boundaries and role trust."
description_zh: "离线复核归一化 IAM 授权、权限边界、跨账号信任与未观察到的高权限动作。"
---
# 多云 IAM 静态审计

适用于上线前策略复核、跨账号接入及权限收敛。仅供辅助静态审查，不模拟实际授权，不构成最终审计结论。
所有评分、阈值和风险分级均为**拟议 / PENDING_POLICY_PARAM**。仅需 Python 3.10+ 标准库。

## 使用示例

在技能目录执行。--demo 与 --input 二选一，--format 默认 json，可选 md。-h 或 --help 查看帮助。

~~~bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
~~~

sample.json（UTF-8，可带 BOM）。全资源授权产生一条 WARNING，得分 5，退出 0。

~~~json
{
  "high_threshold": 70,
  "subjects": [
    {
      "id": "reader",
      "cloud": "A",
      "policies": [
        {"Id": "read", "Statement": [
          {"Sid": "objects", "Effect": "Allow", "Action": "storage:GetObject", "Resource": "*"}
        ]}
      ],
      "observed_actions": ["storage:GetObject"]
    }
  ]
}
~~~

输入或参数错误写入 stderr 并退出 1。有效报告默认退出 0。--strict-exit 遇任一 CRITICAL 退出 2，纯预警仍为 0。
演示含安全读取、角色传递组合、第三方公开信任和缺失边界，严格模式退出 2。

## 输入约定

先将不同云的等价权限转换成下列统一动作和文档结构。cloud 仅标记来源。拒绝未知字段、同一对象中完全重复的 JSON 键及 null。
键名和字符串值均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后解码也同样检查。
标识符为 1 至 64 个英文字母、数字、下划线或短横线。普通令牌非空，仅允许英文字母、数字及 `_./:@+=,*?-`。
具体令牌排除 `*` 和 `?`。动作写作 `*` 或 `服务:操作`，两段均非空，服务允许英数字及 `*?-`，操作另允许 `_./`。
动作匹配忽略大小写，标识符、资源和托管策略区分大小写。模式按整串匹配，`*` 匹配零或多个字符，`?` 匹配单字符，均可匹配斜线。

|层次|字段与类型|
|---|---|
|根|subjects 必填非空主体数组。可选 high_threshold 默认 70，十进制数或数字字符串，0 至 100 含端点，最多两位小数。字符串格式为 `-?[0-9]+(?:[.][0-9]{1,2})?`。负零按零处理，拒绝布尔、指数写法（含 JSON 科学计数法）及非有限数|
|主体必填|id 全局唯一标识符，cloud 标识符，policies 权限文档数组，可空，但权限、托管或信任至少有一项|
|主体可选数组|managed_policies 托管名称、admin_roles 管理员目标资源均为具体令牌数组，默认空。observed_actions 为观察窗口内已成功使用的具体动作数组，可空，缺省表示无历史|
|主体可选对象|permission_boundary 为单个权限文档，trust_policy 为单个信任文档|
|主体可选布尔|delegated_creator 标注委派创建者，third_party 标注第三方跨账号角色，均默认 false。后者为 true 须提供信任文档，混合信任请预先拆分|
|文档|可选 Id、Version 为标识符。必填 Statement 为单个语句或非空语句数组。Id 查重规则见下文|
|语句|可选 Sid 标识符及 Condition 对象。Sid 文档内唯一，缺省用从 1 开始的语句序号字符串并参与查重。必填 Effect 为 Allow 或 Deny，Action 为动作字符串或非空数组|
|权限语句|另须 Resource 为普通令牌或其非空数组|
|信任语句|另须 Principal 为普通令牌、其非空数组或非空对象，对象键限 AWS、Service、Federated，值为普通令牌或其非空数组|

同一主体内，policies 各文档的 Id 与 permission_boundary 显式提供的 Id 共同查重。policies 缺省 Id 使用从 1 开始的数组序号字符串。边界缺省 Id 不占用序号。trust_policy 的 Id 仅作元数据。不同主体可复用 Id。
仅 policies 的 Id 禁用保留来源名 `trust`、`boundary`、`managed`。例如 `trust` 会与信任语句的来源冲突，`Trust` 则可用。违反查重或保留名规则时退出 1，不输出评分报告。

Condition 为非空对象，运算符限 Bool、StringEquals、ArnEquals、IpAddress，每项为非空键值对象。
条件键为普通令牌。Bool 值为布尔或字符串 `true`、`false`，其他值为普通令牌或其非空数组。
同一运算符内，条件键忽略大小写，先合并同键的全部标量和数组元素再判断，顺序无关。拼写完全相同的重复 JSON 键仍按输入错误处理。不同运算符分别判断。
仅 Bool 的 aws:MultiFactorAuthPresent 全为真计作 MFA，仅 StringEquals 的 sts:ExternalId 全为具体值计作外部标识。例如 `STS:EXTERNALID` 为 `*` 且 `sts:ExternalId` 为 `ok` 时仍缺外部标识。
满足以下任一条件即认定有范围限制。未列出的条件键只作格式校验。

- StringEquals 或 ArnEquals 下，aws:SourceAccount、aws:SourceArn、aws:PrincipalArn、aws:PrincipalOrgID、aws:SourceVpc、aws:SourceVpce、aws:RequestedRegion、iam:PermissionsBoundary 中至少一个键的值均具体。
- IpAddress 下 aws:SourceIp 的所有值均须能由 `ip_network(..., strict=False)` 解析，单个地址按主机前缀处理。按 IPv4、IPv6 分别合并网段，重复、重叠和可合并的相邻网段按并集计算。只有两个地址族都未被完整覆盖时，该键才算范围限制。任一地址族覆盖全部地址时（含直接写出或合并得到的 `/0`），该键不限制范围，其他有效条件仍可限定范围。此规则同时用于权限和边界。

例如，`["0.0.0.0/1","128.0.0.0/1","::/1","8000::/1"]` 与 `["0.0.0.0/0","::/0"]` 等效。仅有此条件时，全动作、全资源授权即使附有只允许普通读取的边界，仍触发两条通配告警，得 35 分，严格模式退出 2。同样的全开语句用作边界时触发 OPEN_BOUNDARY。

## 规则与边界

按主体合并 Allow。高权限动作须匹配授权，若提供权限边界，还须匹配边界 Allow 的动作，且双方至少一对资源模式能匹配同一个具体资源。例如 `role/*-A` 与 `role/*-B` 无交集，与 `role/X-*` 可共同匹配 `role/X-A`。
权限或边界中匹配该动作的无条件 Deny 按以下规则剔除授权侧或边界侧的候选资源。

- 具体资源按拒绝模式匹配。通配资源仅在拒绝模式覆盖全资源或双方模式归一化后相同时剔除。资源模式中每段连续的 `*`、`?` 保留原有数量的 `?`，若有 `*` 则在该段末尾保留一个 `*`。字面字符及大小写不变。
- 例如，`role/**` 与 `role/*` 等效，`role/*?*` 与 `role/?*` 等效。只有一项 `iam:PutRolePolicy` 授权指向 `role/*`，同动作无条件拒绝 `role/**` 时，高权限动作和告警均为空，得 0 分，严格模式退出 0。仅拒绝 `role/?*` 时仍保留该动作，因为 `role/*` 还允许空后缀。
- 不推断其他通配模式间的包含关系、多个拒绝的联合覆盖或仅覆盖两侧交集的拒绝。

全资源模式仅含一个或多个 `*` 和至多一个 `?`，可覆盖所有非空具体令牌。全动作模式为 `*` 或服务和操作两段都满足该通配规则的动作，如 `*:*`、`?*:*?`。数组中有一项满足即触发相应检查，不合并多个局部模式推断全覆盖。
通配授权、托管策略及信任按原文独立提示，边界或拒绝不会消除这些提示。信任 Deny、有条件 Deny、条件可满足性、组织控制、跨主体链路和真实日志完整性均不求解。

下表每行单独审计一个主体，仅包含所述授权和条件，均使用 --strict-exit。

|输入场景|告警|得分|退出码|
|---|---|---|---|
|第三方信任允许具体主体执行 sts:AssumeRole，要求 MFA，StringEquals 下两个大小写不同的 ExternalId 键分别给出 `ok` 和 `*`|MISSING_EXTERNAL_ID|30|2|
|允许 storage:Get 访问 `*`，StringEquals 下 aws:SourceAccount 和 AWS:SOURCEACCOUNT 分别给出 `ok` 和 `*`|WILDCARD_RESOURCE|5|0|
|允许 iam:PutRolePolicy 访问 `role/*-A` 且要求 MFA，边界只允许同一动作访问 `role/*-B` 或具体资源 `role/X-B`|无|0|0|
|同上，边界改为允许该动作访问 `role/X-A`|ESCALATION_PRIMITIVE|30|2|
|对 item 允许 `*` 或 `*:*`，边界只允许 storage:Get 访问 item|WILDCARD_ACTION|30|2|

|规则码|触发条件|级别|
|---|---|---|
|WILDCARD_ACTION / WILDCARD_RESOURCE|policies 的 Allow 无上述范围限制且 Action / Resource 含全动作 / 全资源模式|分别 CRITICAL / WARNING|
|ADMIN_MANAGED|精确命中 AdministratorAccess、arn:aws:iam::aws:policy/AdministratorAccess、Owner、roles/owner 或 AdminAccess，按全权限展开|CRITICAL|
|UNKNOWN_MANAGED / OPEN_BOUNDARY|未知托管名称不展开 / 边界 Allow 无范围限制且同时包含全动作和全资源模式|WARNING|
|ESCALATION_PRIMITIVE|iam:CreatePolicyVersion、iam:AttachUserPolicy、iam:PutRolePolicy 逐项提示|CRITICAL|
|PASS_AND_LAUNCH|iam:PassRole 与任一 ec2:RunInstances、lambda:CreateFunction、lambda:UpdateFunctionConfiguration、compute:CreateInstance、ecs:RunTask 并存|CRITICAL|
|ASSUME_ADMIN|sts:AssumeRole 匹配 admin_roles 中的具体目标|CRITICAL|
|MISSING_BOUNDARY|委派标记或授予 iam:CreateUser、iam:CreateRole，且未提供边界|CRITICAL|
|PUBLIC_TRUST / MISSING_EXTERNAL_ID|信任 Allow 主体含通配符 / 第三方信任允许 sts:AssumeRole 且缺外部标识|CRITICAL|
|MISSING_MFA|上述 12 种高权限动作的授权语句或允许 sts:AssumeRole 的信任语句缺 MFA|WARNING|
|UNUSED_HIGH|提供历史且有未观察到的高权限动作|WARNING|

托管策略名称按主体去重。高权限动作按授权语句逐条检查，每条语句至多提示一次缺 MFA。管理员目标按语句去重，角色传递组合按主体和启动动作去重。缺边界和未观察动作各按主体至多提示一次。
所有主体合计评分，每条 CRITICAL 加 30，每条 WARNING 加 5，最高 100。得分低于阈值为 false，等于或高于阈值为 true，独立于退出码。
冗余率为主体未观察到的高权限动作去重数除以其高权限动作去重数乘 100，Decimal 四舍五入保留两位。
仅统计表中有限动作集。未观察到不代表可直接撤销。未接收原始时间戳或日志区间，需预先核实窗口与主体归属。

## 输出

JSON 根含 title、policy、disclaimer 字符串，high_threshold 两位小数字符串、risk_score 整数字符串、high_risk 布尔值及以下数组。
- subjects 每项含 id、cloud、high_actions 排序动作数组、unused_actions 排序动作数组及 excess_pct 百分数字符串。无历史时后两项为 null，有历史但分母为零时分别为空数组和 null。
- alerts 每项均为字符串字段 id、level、code、source、message。source 使用 `Id/Sid`、`trust/Sid`、`boundary/Sid`、`managed`（托管策略提示）、`managed/名称`（展开授权）、`subject` 或 `history`。组合路径用 `+` 连接两个动作各自首次命中的来源。
- md 为中文评分摘要、主体权限表和风险列表。

## 资源索引

- engine.py 离线 CLI 与内置演示。
- test_engine.py 规则、输入校验及 CLI 回归测试。测试在本技能目录内创建临时输入文件，结束时自动清理。脚本入口在同一进程中运行，直接读取上方 JSON 样例的 UTF-8 和带 BOM 版本。
- SKILL.md 使用说明与数据约定。
