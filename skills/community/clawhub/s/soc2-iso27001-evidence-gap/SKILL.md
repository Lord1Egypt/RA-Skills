---
name: soc2-iso27001-evidence-gap
display_name: "SOC 2 Type II / ISO 27001 附录 A 控制项证据新鲜度、抽样覆盖率与外审就绪度评分器"
version: "1.0.0"
description: "Check evidence intervals, sampling logs and shared control gaps before an external audit."
description_zh: "按登记的必选控制检查证据缺口、抽样及例外，按域评分并排列整改顺序。"
---
# 外审就绪度辅助预检

适用于 SOC 2 Type II CC1–CC9 与 ISO 27001:2022 附录 A 的证据台账。仅供外审就绪度辅助预检，不构成 CPA 鉴证意见、认证机构认证或最终审计结论。与等保 2.0 评估无关。

## 使用示例

在本技能目录运行。将下方 JSON 保存为 UTF-8 的 input.json。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

--demo 与 --input 路径二选一且必选。--format 可选 json 或 md，默认 md。有效输入默认退出 0，加 --strict-exit 后含 CRITICAL 退出 2，正常或仅 WARNING 仍为 0。文件、参数或数据错误退出 1，错误写入标准错误。-h 或 --help 查看帮助。

```json
{
  "start": "2025-01-01",
  "end": "2025-12-31",
  "as_of": "2026-01-15",
  "minimum": {"annual": 1},
  "tolerance_pct": "5",
  "controls": [
    {
      "id": "Recovery",
      "domains": ["CC7", "A.5"],
      "frequency": "annual",
      "expected": 1,
      "population": 1,
      "evidence": [
        {"id": "Report", "start": "2025-01-01", "end": "2025-12-31", "expires": "2026-01-15", "complete": true}
      ],
      "samples": [
        {"id": "Trial", "date": "2025-09-10", "exception": false}
      ]
    }
  ]
}
```

该例两域及总体均为 100.00%，共享控制通过，退出 0。内置演示含严重缺口，严格模式退出 2。

## 输入契约

除 minimum、tolerance_pct 外示例字段全必填，不接受未知或重复键。日期均为 YYYY-MM-DD，有效公历日，区间含两端。ID 区分大小写，以英文字母开头，后续仅英文字母、数字、下划线或短横线，总长 1–40，禁用 NaN、Inf、Infinity 的任意大小写。每个数组内 ID 唯一。

- start、end、as_of 为观察期起止和复核日，依次非递减。controls 为非空数组，逐项列出所有必选控制，缺证也须登记。
- 控制 id 表示一个执行机制。domains 为不重复的非空域代码数组，取 CC1 至 CC9、A.5 至 A.8。同一控制跨框架时合并登记。frequency 取下表频率之一。
- expected 是独立确认的窗口应执行次数，正整数。population 是台账实际次数，非负整数。连续变更工单可按 daily 抽样，按应有工单数填 expected。
- evidence 数组逐项含 id、覆盖起止 start 和 end、到期日 expires、完整标志 complete（布尔）。覆盖结束不得晚于到期日或复核日。覆盖期指材料能证明的期间，不能用签发日期替代。
- samples 数组逐项含执行记录 id、观察期内的 date 和例外标志 exception（布尔）。数量不得超过 population。两个明细数组均允许为空，输入顺序不限。
- 数值接受普通十进制数或对应字符串，整数部分 1–9 位，最多 6 位小数，计数须为整数。不接受布尔、非有限值或指数表示。负零按零处理。
- minimum 可部分覆盖下表最低数，值为正整数。tolerance_pct 为例外容忍百分数，范围 0–100，默认 5。

## 判定与边界

全部抽样参数、容忍度和评分规则均为拟议 / PENDING_POLICY_PARAM。借鉴按频率分层的抽样思路，未采用任何机构强制样本表。

|frequency|daily|weekly|monthly|quarterly|annual|
|---|---:|---:|---:|---:|---:|
|默认最低数|25|5|3|2|1|

|条件|结果|
|---|---|
|无相交材料|MISSING|
|相交材料 expires 早于复核日，或 complete 为假|分别记 EXPIRED、INCOMPLETE，即使有替代材料也保留问题。当天到期仍有效|
|完整且有效的覆盖区间与窗口求交后合并，重叠或相邻均衔接，仍缺至少一天|GAP，列出全部缺口|
|population 小于或大于 expected|POPULATION，相等通过|
|样本数小于 min(expected, 频率最低数)|SAMPLE，等于或高于通过|
|例外数 × 100 大于容忍度 × 样本数|EXCEPTION，按未舍入值判断|
|存在例外但低于或等于容忍度|REVIEW，单独出现为 WARNING|

除 REVIEW 外任一问题均为 CRITICAL，无问题为 PASS。每域就绪度为该域非严重控制数除以域内控制数，总体按控制去重。百分比乘 100 后四舍五入至两位，分母为零返回 null，Markdown 显示破折号。

## JSON 输出

- 顶层 title、disclaimer、policy 为标题、免责声明和政策标签。start、end、as_of、minimum、tolerance_pct 返回观察期、复核日、完整有效抽样表和容忍度。百分数均为无百分号的字符串，计数为整数。
- overall 为评分对象，domains 按已登记域代码映射到评分对象。每个评分含 ready、total、readiness_pct（就绪数、总数、就绪度）。
- controls 按输入顺序返回 id、domains（排序）、shared（是否跨框架，布尔）、status、issues（问题代码数组）、gaps（含 start、end 的缺口数组）、frequency、expected、population、required（要求样本数）、sampled（实际样本数）、coverage_pct（抽样占实际总体）、exceptions（例外数）、exception_pct（例外占样本）。
- remediation 仅列有问题的控制，依次按严重优先、跨框架优先、id 升序，每项含 id、status、shared、actions（与 issues 同序的中文建议数组）。

## 限制与资源索引

仅检查声明的区间、总体与样本，不推断未登记控制、域映射、日历应执行次数或证据真实性，不验证随机性及逐次执行。请由审计人员核定范围与参数。

- engine.py 提供离线计算、演示和两种报告。
- test_engine.py 提供标准库单元与命令行测试。
