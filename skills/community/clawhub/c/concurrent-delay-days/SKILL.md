---
name: concurrent-delay-days
display_name: "工期并发延误责任天数切分"
version: "1.0.0"
description: "Split critical delay dates by party and price eligible overhead."
description_zh: "按关键路径区间、排除日和并发计入比例切分责任天数并测算管理费。"
---
# 工期并发延误责任天数切分

适用于工期索赔台账复核、并发延误对账及日管理费试算。仅为辅助测算工具，非最终审计或责任认定结论，须人工复核关键路径、排除日及计价约定。

## 使用示例

Python 3.10+，仅依赖标准库。在技能目录执行，最后一条读取下方示例保存的 UTF-8 文件。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

```json
{
  "intervals": [
    {"id":"A","party":"owner","start":"2026-04-01","end":"2026-04-04","critical":true},
    {"id":"B","party":"contractor","start":"2026-04-03","end":"2026-04-05","critical":true}
  ],
  "exclusions": ["2026-04-04"],
  "daily_overhead": "850.01",
  "concurrent_share": "0.5"
}
```

示例中 1、2 日为发包方独有，3 日并发，4 日排除，5 日为承包方独有。计价 2.5 天，金额 2125.03 元。内置演示另含倒序区间 C，暂停计价。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h/--help` 查看帮助。
输入错误返回 1 并向标准错误输出诊断。报告默认返回 0，加 `--strict-exit` 后若有 CRITICAL 返回 2，否则返回 0。

## 输入与边界

根对象及区间对象的字段均必填，拒绝多余字段、重复键和重复 ID。

|字段或条件|规则|
|---|---|
|intervals|非空数组，每项包含 id、party、start、end、critical|
|id / party|全局唯一、区分大小写的非空 ASCII 字母数字、下划线或连字符组合。party 取 owner（发包方）或 contractor（承包方）|
|start < end / start = end / start > end|真实 YYYY-MM-DD 自然日，含首尾 / 单日 / CRITICAL，跳过该区间并暂停整体计价|
|critical|仅布尔值，true 纳入关键区间，false 仍检查倒序|
|exclusions|YYYY-MM-DD 字符串数组，可空，重复日去重，区间外日期无影响|
|daily_overhead|元/天，小于 0 拒绝，等于 0 或正数可用|
|concurrent_share|并发日计入发包方的比例，0 不计、1 全计、中间按比例，越界拒绝|

两项计价参数均为**拟议 / PENDING_POLICY_PARAM**，无默认值。接受普通十进制 JSON 数值或完整匹配 `-?[0-9]+(\.[0-9]+)?` 的字符串，负零归零。拒绝布尔值、非有限数和科学计数法（包括 JSON 数值和字符串中的 e/E 写法）。所有字段名和字符串值均拒绝 C0、DEL 和 C1 控制字符（U+0000–U+001F、U+007F–U+009F），即使使用 JSON 转义也不例外。

同方合并去重，双方各自扣除排除日。交集为并发，两个差集为各自独有。计价天数 = 发包方独有天数 + 并发天数 × concurrent_share。乘日管理费后仅对总额按 ROUND_HALF_UP 舍入到分。

计价时按输入位数设置局部 Decimal 精度，指数范围取当前实现的 MIN_EMIN 至 MAX_EMAX。乘积或舍入进位的调整指数可超过默认上限 999999。可处理的位数仍受 Decimal 实现和可用内存限制。逐日展开占用内存，适用于单项目台账。工具不推断关键路径、节假日、合同效力或实际损失。

## JSON 输出

|字段|类型与含义|
|---|---|
|title / policy / disclaimer|字符串，标题、拟议参数标记、人工复核声明|
|daily_overhead / concurrent_share|去除无效小数尾零的十进制字符串|
|dates / counts|两个对象，均含 owner_only、contractor_only、concurrent、excluded，分别为升序日期字符串数组及整数天数。excluded 仅计实际剔除的关键日期|
|alerts|数组，正常为空。倒序项含 level（CRITICAL）、code（REVERSED_DATES）、id（区间 ID）、message（说明），均为字符串|
|priced_days / amount|精确计价天数字符串、固定两位小数金额字符串。倒序时均为 null，日期及计数仅反映其余有效区间|

## 资源索引

- `engine.py` 提供 CLI、日期切分和报告。
- `test_engine.py` 在进程内以内存输入验证边界、百万位费率、示例及退出码，不启动子进程或创建临时输入文件。
- `SKILL.md` 提供输入契约和复核口径。
