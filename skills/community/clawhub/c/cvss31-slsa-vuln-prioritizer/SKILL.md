---
name: cvss31-slsa-vuln-prioritizer
display_name: "容器/软件包 CVE 漏洞 CVSS v3.1 精确复算、SLSA 溯源等级与修复优先级 SLA 排序器"
version: "1.0.0"
description: "Recalculate CVSS v3.1, compare vendor base scores, check production evidence and schedule open findings offline."
description_zh: "离线复算漏洞分数，核对供应商基础分和生产制品溯源、验签状态，按风险与期限排列待修复项。"
---
适用于已有向量的未修复记录复核、生产发布检查和排期。仅作辅助工具，不构成最终审计结论。
不扫描制品、不查询 KEV、不实际验签、不认证 SLSA 等级，也不判断许可证义务或分差成因。

## 使用示例

在技能目录使用 Python 3.10+。以下示例保存为 UTF-8 的 input.json。

```json
{
  "as_of": "2026-03-08",
  "findings": [{
    "id": "V-01",
    "artifact": "image-a",
    "vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H/E:F/CR:H",
    "vendor_base": "9.7",
    "discovered": "2026-03-01",
    "kev": true,
    "active_exploitation": false,
    "internet_reachable": true,
    "tier": "critical",
    "production": true,
    "slsa": 2,
    "signature_verified": true
  }]
}
```

```text
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例输入得到基础分 9.8、时间分与环境分均为 9.6、P0，截止 2026-03-08，剩余 0 天，仅 WARN，退出 0。
--demo 与 --input 路径二选一。--format 取 json 或 md（默认 md）。-h 或 --help 显示帮助。
正常返回 0，--strict-exit 遇任意 CRITICAL 返回 2（演示会触发），无效输入返回 1 并写标准错误。

## JSON 输入

仅接受下列字段，除 vendor_base 外全部必填。拒绝重复键、未知字段、空数组与非法日期。

|位置|类型与约束|
|---|---|
|as_of|评估日字符串 YYYY-MM-DD|
|findings|非空对象数组，每项描述一个制品上的一条未修复记录|
|id、artifact|记录标识、制品标识，各匹配 `[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}`，id 区分大小写且唯一|
|discovered|发现日字符串 YYYY-MM-DD，不能晚于评估日，计算后截止日不得超过年份 9999|
|vector|严格大写 CVSS:3.1 向量，斜线分隔，指标顺序不限，无空白、重复或未知指标|
|vendor_base|可省略，供应商基础分 0 至 10|
|kev、active_exploitation、internet_reachable|布尔，分别表示已列入 KEV、存在活跃利用、互联网可达|
|tier|critical 或 standard|
|production、signature_verified|布尔，分别表示生产发布、已验签通过|
|slsa|声明的构建溯源等级，整数 0 至 3|

两个数值字段接受 JSON 数字或同形字符串，普通十进制，最多一位小数，整数可带 .0。
拒绝多余前导零、指数、非有限数和布尔值，负零按零处理。

## 复算与边界

每组花括号内为允许的单字符值。必填 AV{NALP} AC{LH} PR{NLH} UI{NR} S{UC} C/I/A{NLH}。
可选时间指标 E{XHFPU} RL{XUWTO} RC{XCRU}。环境指标 CR/IR/AR{XHML} 和八项基础指标加 M 前缀（可取原值或 X）。
时间和需求指标缺省或 X 的权重为 1，修改指标缺省或 X 继承基础选择，MPR 按最终 MS 取权重。
按 CVSS v3.1 第 7 节使用 Decimal 计算，ISS、Impact、Exploitability 保留原值，范围变化时原始 Impact 可为负。
影响非正时对应总分为零，否则封顶 10 后向上取至一位小数。时间分使用已进位基础分。
环境计算将 MISS 限至 0.915，变化范围采用 0.9731 和 13 次幂，修改总分进位后再乘时间系数并再次进位。

以下全部排序、时限和告警门槛均为 **拟议 / PENDING_POLICY_PARAM**，固定策略。按表自上而下首次命中。
B 为复算基础分，关键指 tier 为 critical，可达指 internet_reachable 为真。

|条件|优先级|发现日后自然日|
|---|---|---:|
|kev 或 active_exploitation，或 B ≥ 9 且（关键或可达）|P0|7|
|B ≥ 7 或（关键且可达）|P1|30|
|B ≥ 4 或关键或可达|P2|60|
|其他|P3|90|

|条件|告警|
|---|---|
|未报分或绝对分差为 0|无分差告警|
|绝对分差大于 0 且小于 1|WARN BASE_MISMATCH|
|绝对分差 ≥ 1|CRITICAL BASE_MISMATCH|
|评估日晚于截止日，等于时不触发|CRITICAL SLA_OVERDUE|
|生产且等级低于 L2|CRITICAL LOW_SLSA|
|生产且验签未通过|CRITICAL SIGNATURE_UNVERIFIED|

## JSON 输出

- 根对象 title、policy、disclaimer、as_of 为字符串，critical 为是否存在 CRITICAL 的布尔值。
- queue 为对象数组，按优先级 P0 至 P3、截止日升序、基础分降序、id 字典升序排列。
- 每项包含所有输入记录字段。slsa 输出整数，vendor_base 输出定点字符串，未提供为 null。
- iss、impact、exploitability 为原始基础子项定点字符串，base 为一位小数字符串。
- temporal、environmental 分别在向量含对应组指标（含 X）时输出一位小数字符串，否则为 null。
- priority 为 P0 至 P3 字符串，sla_days 为整数天数，fix_by 为截止日 YYYY-MM-DD，
  days_left 为截止日减评估日的整数天数。alerts 为对象数组，每项含字符串 level 与 code，取值见表，无告警为空数组。

## 资源索引

- engine.py 提供离线 CLI 与脱敏演示。
- test_engine.py 提供 unittest 回归用例，含本页 JSON 示例。
