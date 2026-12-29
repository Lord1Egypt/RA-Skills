---
name: warehouse-pick-wave
display_name: "仓库分区拣选波次切分"
version: "1.0.0"
description: "Partition ordered tote demands into minimum-cost contiguous waves under zone capacities."
description_zh: "按订单顺序和分区容量切分波次，以启动费与最高分区人工费之和优化成本，提示超容及缺区。"
---
# 仓库分区拣选波次切分

适用于按单排波、分区容量核查及并行拣选费用估算。
容量、启动费及人工单价均为拟议 / PENDING_POLICY_PARAM，须由使用方确认。
仅作排波辅助工具，须经人工复核，不构成最终审计结论。

## 使用示例

在仓库根目录使用 Python 3.10+，仅依赖标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input orders.json --format json --strict-exit
python -X utf8 scripts/engine.py --input - --format md
```

必选其一，`--demo` 使用内置脱敏数据，`--input` 读取 UTF-8 文件（可带 BOM），
路径为 `-` 时读标准输入。可选 `--format json|md`，默认 md。
输入无效时错误写入标准错误并返回 1。成功返回 0，启用 `--strict-exit` 且有
CRITICAL 时返回 2（含演示）。`-h` 或 `--help` 显示帮助。

将以下内容保存为 orders.json 或送入标准输入。

```json
{
  "setup_cost": "3.00",
  "zones": [
    {"zone_id": "甲", "cap": 5, "labor_per_tote": "2"},
    {"zone_id": "乙", "cap": 4, "labor_per_tote": "1.50"}
  ],
  "orders": [
    {"order_id": "A", "demand": {"甲": 2}},
    {"order_id": "B", "demand": {"乙": 4}},
    {"order_id": "C", "demand": {"甲": 4}}
  ]
}
```

最优波次为 A 和 B、C 两波，分别为 7.00 元和 11.00 元，合计 18.00 元。

## 输入约定

示例中的对象字段全部必填，不允许多余字段或重复键。

|字段|类型与含义|
|---|---|
|setup_cost|每波固定启动费（元），非负|
|zones|非空分区数组，每项含唯一标识 zone_id、每波正整数容量 cap（箱）、非负人工单价 labor_per_tote（元/箱）|
|orders|非空订单数组，按输入顺序，每项含唯一标识 order_id 和 demand|
|demand|分区标识到非负整数箱数的对象，至少一项为正，零值及省略分区均无需求|

标识为区分大小写的非空字符串，禁止首尾空白、控制字符、格式字符、代理码位及行段分隔符。
数值接受 JSON 数字或普通十进制字符串，整数部分 1 至 30 位，可带 1 至 12 位小数，
只用半角数字，可带前置负号，负零归零。整数允许零小数尾数。拒绝布尔值、指数及非有限数。

## 规则与边界

|情形|处理|
|---|---|
|分区累计箱数小于或等于容量|该区可行，等于容量不告警|
|累计超过容量，单单可行|停止扩展该段，另行切分|
|单笔需求超过容量|CRITICAL，OVERSIZED_ORDER|
|正需求分区未配置|CRITICAL，MISSING_ZONE|
|重复标识、负值、零容量或全零订单|输入无效|

异常订单整单隔离，两侧不得跨单合波。对每个可排连续区间，从空前缀成本 0 开始，
逐个固定末单，反向枚举所有可行起点。每区人工费等于区内累计箱数乘以单价。
前缀最低成本取各候选的「起点之前最低成本 + 启动费 + 本波最高分区人工费」最小值。
精确成本相等时选末波起点最早者，回溯前缀沿用同一规则。
最坏时间复杂度为 O(订单数² × 分区数)。不拆单、不重排，不模拟行走、时窗或人员调度。

## JSON 输出

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议参数标记、人工复核声明|
|setup_cost|每波启动费|
|waves|已排波次数组，按原顺序，全部异常时为空|
|waves[].start、end|原订单数组中的起止位置，整数，从 1 开始，两端包含|
|waves[].order_ids、loads|订单标识数组、正需求分区到累计箱数字符串的对象|
|waves[].max_labor、cost|最高分区人工费、含启动费的波次费用|
|alerts|异常数组，每个异常分区一项，无异常时为空|
|alerts[].level、code|字符串，固定 CRITICAL 和上表对应代码|
|alerts[].order_id、zone_id、totes、cap|订单及分区标识、需求及容量箱数字符串，缺区时 cap 为 null|
|planned_cost、total_cost|已排小计、全量总成本，有异常时后者为 null|

金额均为元，计算及比较使用 Decimal，各金额独立按 ROUND_HALF_UP 输出两位小数字符串。
展示的波次费用之和可能与小计存在舍入差异。箱数无小数尾数。

## 资源索引

- `engine.py` 提供 CLI、校验、优化与中文报告。
- `test_engine.py` 提供 unittest 回归测试。
