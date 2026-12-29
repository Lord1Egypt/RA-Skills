---
name: waf-rule-order-fp-cost-audit
display_name: "API 网关 WAF 规则优先级冲突、高耗正则匹配开销与误杀拦截率（False Positive）审计器"
version: "1.0.0"
description: "Audit ordered L7 WAF selectors, aggregated block telemetry and capacity budgets offline."
description_zh: "离线检查网关放行绕过、规则遮蔽、长期仅计数、误杀率与容量超限。"
---
# 使用示例

适用于规则上线复核、误杀排查和网关容量评审。仅为辅助工具，不构成最终审计结论。
所有默认和自定义阈值均为**拟议 / PENDING_POLICY_PARAM**，需由使用方确认。

在技能目录下运行 Python 3.10+，将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一。`--format json|md` 默认 md。
成功返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 仍返回 0。
输入或参数错误返回 1，错误写入 stderr。`-h` 或 `--help` 查看帮助。

```json
{
  "wcu_cap": 80, "regex_cap": "9.5",
  "fp_warn_pct": 1, "fp_critical_pct": 5,
  "rules": [
    {"id":"inspect","priority":10,"action":"BLOCK","category":"XSS",
     "uri_prefix":"/checkout","method":"POST","headers":{"X-Channel":"app"},
     "ip":"192.0.2.8","wcu":60,"regex_cost":"9.5"}
  ],
  "logs": [
    {"id":"batch_a","rule_id":"inspect","total_blocks":200,"false_blocks":10}
  ]
}
```

示例误杀率 5%，仅触发 WARNING FP_HIGH，退出 0。演示数据含严重风险，严格模式退出 2。

## 输入约定

UTF-8 JSON 对象，可带 BOM。拒绝重复键、多余字段、空字符串及字符串首尾空白。
字符串中禁止 C0、DEL、C1（U+0000 至 U+001F、U+007F 至 U+009F）、
U+2028、U+2029 和未配对的代理码位，转义后仍按解码值检查。
数值可用 JSON 数或普通十进制字符串，非负，整数部分 1 至 30 位，小数最多 6 位。
两种写法均禁用指数、非有限值及布尔值。整数允许零小数尾数，负零按零处理。
规则与批次 id 分别唯一，均限 1 至 64 位 ASCII 字母、数字、下划线或短横线。

|顶层字段|约束|
|---|---|
|rules|必填非空规则数组|
|logs|必填汇总数组，可空。每项必填 id、rule_id、total_blocks、false_blocks。rule_id 指向 BLOCK，两个计数为整数，误杀不得超过拦截|
|wcu_cap、regex_cap|必填 WCU 整数上限、正则成本上限，允许零|
|fp_warn_pct、fp_critical_pct|可选百分数，默认 1、5，须满足 0 ≤ 预警线 < 严重线 ≤ 100|

|规则字段|约束|
|---|---|
|id、priority|必填标识和唯一整数优先级，数字越小越早|
|action|必填 ALLOW、BLOCK、COUNT 或 CHALLENGE|
|uri_prefix|必填，/ 开头，最长 1024 字符，无空白、? 或 #。区分大小写的字面前缀，/a 也匹配 /ab|
|wcu、regex_cost|必填 WCU 整数及正则成本，按同一网关口径预先提供|
|method|默认 * 表示不限，否则大写 ASCII 字母开头，后接大写字母、数字或短横线，总长至多 32|
|headers|默认空对象。名称限 ASCII 字母、数字、下划线和短横线，忽略大小写且不得重名。值为精确匹配字符串|
|ip|可选单个 IPv4 或 IPv6 地址，按规范化地址匹配，无区域标识，省略不限|
|category|默认 ALL 不限，或互斥的关键类别 SQLI、XSS、OWASP_OTHER。按显式分类匹配，不猜测名称|
|temporary|仅 COUNT 可填，布尔值，默认 false 表示长期|

## 判定边界

各选择器取交集。前序规则前缀更短或相同且匹配后序路径，前序所有等值条件均被后序包含时构成完全覆盖。
COUNT 继续匹配，其他动作视为终止。跳过已完全遮蔽的前序规则。
遮蔽告警引用最早的覆盖者。对每条 BLOCK，按优先级检查前序 ALLOW。
若某条 ALLOW 是其与 BLOCK 交集的最早覆盖者，则按该 ALLOW 是否覆盖整条 BLOCK
分别报告 ALLOW_BYPASS 或 PARTIAL_BYPASS。遮蔽和绕过告警可以同时出现。

|条件|结果|
|---|---|
|单条前序终止规则完全覆盖|WARNING SHADOWED|
|前序 ALLOW 与 BLOCK 全部或部分重叠，交集未被放行之前的单条终止规则覆盖|CRITICAL ALLOW_BYPASS 或 PARTIAL_BYPASS|
|关键类别长期 COUNT|CRITICAL COUNT_ONLY，临时或 ALL 不触发|
|BLOCK 无日志或拦截总数为零|WARNING NO_SAMPLE，误杀率为空|
|误杀率 ≤ 预警线 / > 预警线且 ≤ 严重线 / > 严重线|无误杀告警 / WARNING FP_HIGH / CRITICAL FP_HIGH|
|各项总用量 ≤ 上限 / > 上限|无容量告警 / CRITICAL WCU_CAP 或 REGEX_CAP|

按规则汇总互不重复批次，误杀率为已确认合法请求被拦截数之和除以拦截总数再乘 100。
用交叉相乘比较阈值，展示按 ROUND_HALF_UP 保留至多六位小数。容量包含所有配置规则。

## 输出

JSON 顶层 title、policy、disclaimer 为标题、政策标记和声明，fp_warn_pct、
fp_critical_pct 为生效阈值。capacity 含 wcu 和 regex_cost，各含 used、cap。
rules 按优先级升序，每行含 id、priority、action、category、wcu、regex_cost、
total_blocks、false_blocks、fp_pct。无日志时计数为 null，无法计算时 fp_pct 为 null。
所有非空数值均为去尾零的十进制字符串。alerts 数组每项含 level、code、message、
rule_id、earlier_id，不适用的标识为 null。JSON 保留原始标识。Markdown 展示阈值、
容量、规则和风险，表格及告警中的规则标识均用行内代码显示，缺失数值显示为「—」。

## 性能与限制

引擎按路径前缀和有序选择器建立终止规则索引。每条规则查询一次遮蔽，每个重叠的
ALLOW 与后续 BLOCK 组合至多再查询一次交集。路径长度和每条规则的选择器数量固定时，
规则匹配时间至多随规则数平方增长。未设规则条数上限。请求头条件越多，单次查询可能
遍历的匹配子集越多。大量部分重叠也可能产生平方量级的告警，报告在内存中生成。

仅模拟上述静态语义，不合并多条规则证明覆盖，不模拟挑战后的放行、路径改写或多攻击类别叠加。
输入须事先脱敏、规范化并按同一策略版本去重。无时间字段，不推断观察期限。
不执行正则，不测量实际延迟，不核验人工误杀标注。

## 资源索引

- `engine.py` 离线 CLI 和脱敏演示
- `test_engine.py` 标准库单元测试与 CLI 验证
