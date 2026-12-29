---
name: thin-capitalization-interest
display_name: "关联融资利息扣除限额测算"
version: "1.0.0"
description: "Offline time-weighted debt and equity workpapers with interest pool allocation."
description_zh: "按主体加权合格债务和权益，按利息池分列豁免、限额内、潜在不得扣除和待复核金额。"
---
# 关联融资利息扣除限额测算

适用于已筛选合格余额、准备复核关联融资利息的工作底稿。比例上限、豁免期及测算规则均为拟议 / PENDING_POLICY_PARAM。
仅作离线辅助测算，须经专业人员复核，不构成最终审计或税务结论。
不核验关联关系、豁免资格、实际计息轨迹或适用法规。各主体使用同一币种（元），不跨主体抵销。

## 使用示例

在技能目录运行 Python 3.10+。将下方 JSON 作为 UTF-8 输入 example.json（可带 BOM）。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input example.json --format json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一。`--format json|md` 默认 md。`-h` 或 `--help` 显示帮助并返回 0。
Markdown 用行内代码显示主体和利息池 ID，保留下划线，因此 `_P1_` 与 `P1` 可区分。JSON 原样输出 ID。

|结果|默认退出码|加 `--strict-exit`|输出|
|---|---|---|---|
|OK 或 WARN|0|0|stdout 输出报告|
|CRITICAL|0|2|stdout 输出报告|
|全期债务为零且任一池有正利息|1|2|仅向 stderr 输出输入冲突原因|
|参数错误、文件读取失败或输入格式、字段、范围、期间等无效|1|1|仅向 stderr 输出错误原因|

```json
{
  "entities": [{
    "entity_id": "甲",
    "ratio_limit": "2.00",
    "balances": [
      {"start":"2024-02-27","end":"2024-02-28","debt":400,"equity":100},
      {"start":"2024-02-29","end":"2024-03-01","debt":200,"equity":100}
    ],
    "exemptions": [{"start":"2024-02-28","end":"2024-02-29"}],
    "pools": [
      {"pool_id":"P1","start":"2024-02-27","end":"2024-03-01","interest":"12.00"}
    ]
  }]
}
```

示例日均债务 300，日均权益 100，债资比 3。利息 12 中豁免 6，限额内 4，潜在不得扣除 2，待复核 0。严格模式返回 2。
若将两段 debt 都改为 0 并保留利息 12.00，默认返回 1，严格模式返回 2。两种模式下 stdout 均为空，stderr 输出 `[ERROR] 输入冲突，全期债务为零却有正利息`。将豁免期扩至全期也得到相同结果。

## JSON 输入

示例展示全部字段，均必填，不接受额外字段或重复键。每个数组最多 1000 项，仅 exemptions 可为空。
ID 限 1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字，区分大小写。
字段名和字符串值均不允许 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后解码出的字符。
日期 start、end 为 YYYY-MM-DD，含首尾且起日不晚于止日。
数值可用 JSON 数字或相同写法的字符串，整数部分最多 24 位，禁止前导多余零、指数、非有限数、布尔值和数值字符串中的空白。负零归零。`2e0` 和 `"2e0"` 均属无效输入，严格模式也返回 1。

- entities 为主体数组，entity_id 全局唯一。ratio_limit 为非负倍数，最多 6 位小数。
- balances 按日连续有序、无重叠，首尾定义主体全期。每段 debt 为非负合格债务，equity 为可正可负或零的权益，均为段内恒定金额，最多 2 位小数。
- exemptions 为主体全期内按时间排列且互不重叠的豁免区间，适用于所有池。
- pools 按起日非降序排列，均在全期内。pool_id 在主体内唯一。各池独立，可同期，须自行排除重复入账。interest 为非负利息，最多 2 位小数。

## 拟议规则与边界

债务积数 D、权益积数 E 分别为各段余额乘日数之和，包含豁免日。日均值为积数除全期日数。
若 D 为零且任一池的原始利息为正，立即按输入冲突终止，即使该池全额豁免或 E 非正也一样。
每池按天均匀分摊，豁免额为利息乘豁免交集日数除池日数，先舍入到分。剩余利息记作 B。
仅当 E 正时用未舍入积数比较，L 为该主体上限。

|条件|分配与主体等级|
|---|---|
|E ≤ 0|B 全部待复核，WARN，债资比为 null|
|E > 0，D < L×E 或相等|B 全部限额内，OK，包括零债务零利息|
|E > 0，D > L×E|各池潜在不得扣除额为 B×(D−L×E)/D，余款限额内。主体潜在不得扣除合计为正时 CRITICAL，否则 WARN|

金额按 ROUND_HALF_UP 保留两位，逐池舍入再加总。每层利息等于其余四类之和。显示日均值和比率不参与判断。

## JSON 输出

- 根对象含 title（标题）、policy（拟议标记）、disclaimer（声明）、level（最高等级，CRITICAL > WARN > OK）、entities（主体数组）、totals（合计）。
- 主体含 entity_id、start、end、days（全期整数天数）、debt_days、equity_days（元·日）、avg_debt、avg_equity（日均元）、ratio_limit（去尾零字符串）、ratio（D/E 六位小数字符串或 null）、level、reason（说明）、exemptions（原区间数组）、pools、totals。
- 池含 pool_id、start、end、days、exempt_days（两项天数为整数）及下列五个金额字段。每个 totals 也仅含这五项。
- interest 为利息，exempt 为豁免，within_limit 为限额内，potential_disallowed 为潜在不得扣除，unresolved 为待复核。金额及积数均为两位小数字符串，其余文本字段为字符串。

## 资源索引

- `engine.py` 提供离线命令行、演示及报告。
- `test_engine.py` 在进程内覆盖边界、异常输入、文档示例、ID 显示及退出码。
