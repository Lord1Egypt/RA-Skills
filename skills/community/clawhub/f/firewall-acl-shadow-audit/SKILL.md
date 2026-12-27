---
name: firewall-acl-shadow-audit
display_name: 政企防火墙 ACL 策略冲突检测、高危宽放（any-any/高危端口）与冗余影子规则审计器
version: "1.0.0"
description: Offline first-match IPv4 ACL audit for shadows, conflicts, broad allows and stale rules.
description_zh: 按首匹配顺序检查 IPv4 ACL 覆盖、动作冲突、公网敏感端口和临时规则治理风险。
examples_zh:
  - 检查变更后的拒绝规则是否被前面的放行规则覆盖
  - 排查公网敏感端口、临时规则过期和零命中候选
---

# 政企防火墙 ACL 策略冲突检测、高危宽放（any-any/高危端口）与冗余影子规则审计器

用于变更评审、存量策略清理和工单复核。仅供静态辅助排查，不构成最终审计结论。请结合实际路由、命中记录和审批复核。

## 调用

Python 3.10+，仅标准库。从仓库根目录运行。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input acl.json --format json --strict-exit
```

必选其一 `--demo` 或 `--input <path.json>`。可选 `--format json|md` 默认 md，`--strict-exit` 使存在 CRITICAL 的有效报告返回 2。其他有效报告返回 0。输入或参数错误返回 1，诊断写入 stderr。用 `-h` 或 `--help` 查看帮助。

## 输入示例 acl.json

```json
{
  "audit_date": "2026-06-01",
  "rules": [
    {"id":"A","action":"allow","src":"10.1.0.0/16","dst":"10.2.0.0/16","proto":"tcp","port":[440,450],"owner":"维护组","ticket":"T-A","hit_count":8},
    {"id":"B","action":"deny","src":"10.1.1.0/24","dst":"10.2.0.0/16","proto":"tcp","port":443,"owner":"维护组","ticket":"T-B","expire_date":"2026-06-01","hit_count":0}
  ]
}
```

示例中 B 依次产生 ZERO_HITS、SHADOWED、CONFLICT，后两项关联 A，严格模式返回 2。

UTF-8 JSON 对象，仅接受下表字段，拒绝重复键、null、额外字段和类型替换。数字须为整数值，允许小数部分全零，负零按零处理，禁止布尔、数字字符串、非有限数和指数记法。

|层级与字段|要求|
|---|---|
|根 audit_date|必填，有效 YYYY-MM-DD 字符串，不读取系统日期|
|根 rules|必填，非空对象数组，按执行先后排列|
|规则 id|必填，区分大小写的唯一字符串，1 至 64 个英文字母、数字、下划线或连字符|
|action|必填字符串 allow 或 deny|
|src、dst|均必填，any 或规范 IPv4 CIDR 字符串，前缀长度 0 至 32，主机位须为零|
|proto|必填字符串 tcp、udp、icmp 或 any|
|port|必填目的端口，字符串 any、整数或两个整数构成的闭区间 [低,高]，1 ≤ 低 ≤ 高 ≤ 65535。icmp 和 any 协议只接受 any|
|owner、ticket|可选脱敏字符串，分别表示责任组和工单，缺省或空白告警|
|expire_date|可选，同 audit_date 格式，省略表示无到期日|
|hit_count|可选，非负 64 位无符号整数，省略表示未知|

## 输出与判定

JSON 根字段为 title（标题字符串）、audit_date（输入日期字符串）、policy（口径标记字符串）、disclaimer（辅助工具声明字符串）、rule_count（规则数整数）、alerts（告警数组，无告警为空数组）。每项含 level（WARNING 或 CRITICAL）、code（下表代码）、rule_id（本条 ID）、earlier_id（关联前条 ID，单条检查为 null）、message（中文说明），除 null 外均为字符串。Markdown 展示相同审计信息。

所有阈值、分类和等级均为 **拟议 / PENDING_POLICY_PARAM**，固定在本版本。按输入顺序逐条检查，先检查本条，再按先后顺序与每条前序规则比较。

|代码|级别|边界与口径|
|---|---|---|
|ANY_ANY|CRITICAL|allow 的源和目的均为 any 或等价 /0，不限服务|
|PUBLIC_PORT|CRITICAL|allow 的源含公网，tcp、udp 或 any 目的端口覆盖 22、23、445、3306、3389、5236、6379 中任一，含端点，单条合并列出。icmp 跳过|
|EXPIRED|WARNING|到期日早于审计日告警，等于或晚于均不报|
|MISSING_OWNER、MISSING_TICKET|WARNING|分别检查缺省或去空白后为空|
|ZERO_HITS|WARNING|命中数等于 0 时提示，正数和未知不报，负数无效|
|SHADOWED|WARNING|单条前序规则在源、目的、协议、端口四维均为超集或相等，后条不可达|
|CONFLICT|CRITICAL|四维同时相交且动作相反，包含端点相接。完全覆盖时同时报 SHADOWED。同动作仅部分交叠不报|

协议 any 覆盖全部协议，端口 any 覆盖完整端口区间。公网按源网段是否含以下排除范围之外的地址判断，192.0.0.9 和 192.0.0.10 例外，按公网处理。排除范围为
`0.0.0.0/8`、`10.0.0.0/8`、`100.64.0.0/10`、`127.0.0.0/8`、`169.254.0.0/16`、`172.16.0.0/12`、`192.0.0.0/24`、`192.0.2.0/24`、`192.88.99.0/24`、`192.168.0.0/16`、`198.18.0.0/15`、`198.51.100.0/24`、`203.0.113.0/24`、`224.0.0.0/3`。

只输入同一方向、同一策略链中已配置启用的规则。过期和被覆盖的配置仍参与逐对检查。不会合并多条前序规则推算联合覆盖，也不模拟 NAT、状态跟踪、设备定时停用或实际公网可达性。比较次数随规则数平方增长。零命中仅作复核线索，工具不修改设备。
