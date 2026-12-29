---
name: pharmacy-vial-mix
display_name: "药房单次配发整瓶成本优化"
version: "1.0.1"
description: "Minimize whole-vial cost for one approved amount and one product under stock limits."
description_zh: "在同一产品的库存范围内，按总成本、弃置量和瓶数向量依次择优，缺货时列出缺口。"
---
# 药房单次配发整瓶成本优化

适用于已核准用量、单次配发、不共享余量的成本复核。仅作成本核算辅助工具，不构成最终审核或用药建议。
不判断剂量、规格可替代性或临床适用性，不扣减实际库存。未确认政策参数均为拟议 / PENDING_POLICY_PARAM，本工具不设弃置预警阈值。

## 使用示例

在仓库根目录运行，Python 3.10+，仅依赖标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --input - --format md
```

`--demo` 与 `--input` 必选其一。后者读取 UTF-8 JSON 文件，路径为 `-` 时读取标准输入，两者均允许 UTF-8 BOM。
`--format` 可选 json（默认）或 md。正常返回 0，参数或输入无效返回 1。
缺货默认返回 0，加 `--strict-exit` 返回 2。演示的两个独立场景分别核准 120 和 190 mg，后者缺 10 mg。

以下为 case.json 全文。所有字段必填，拒绝多余字段和重复键。

```json
{
  "approved_mg": 120,
  "vials": [
    {"id":"A","product_id":"P","mg_per_vial":50,"stock":2,"unit_price":"32.50"},
    {"id":"B","product_id":"P","mg_per_vial":80,"stock":1,"unit_price":"47"}
  ]
}
```

该例返回 0，A、B 各 1 瓶，整瓶总量 130 mg，弃置 10 mg，总成本 79.5 元。

## 输入与边界

数值可用 JSON 数字或普通十进制字符串，整数部分 1–30 位，若有小数则 1–12 位。
数字和数值字符串均拒绝指数形式，数值字段也拒绝布尔值、非有限值、加号和数值内的空白。负零按零处理。
标识是无首尾空白的非空字符串，拒绝控制字符（U+0000–001F、U+007F–009F）、格式字符、代理码位及行段分隔符。
按原始 Unicode 码点区分标识，不合并内部空格。

|字段或条件|规则|
|---|---|
|approved_mg|单次核准量，严格大于 0|
|vials|1 至 64 个规格对象|
|id / product_id|规格标识唯一，产品标识全部相同，区分大小写|
|mg_per_vial|每瓶含量，严格大于 0 mg|
|stock / unit_price|库存为非负整数瓶，单价为非负元/瓶|
|库存总量低于核准量|CRITICAL，缺口为两者之差，无方案|
|整瓶总量等于核准量|恰好覆盖，弃置为 0|
|整瓶总量高于核准量|超出部分全部弃置，允许参与择优|

按总 mg 建立有界背包表，库存二进制拆包，同量保留成本最低、瓶数向量字典序最小的状态。
达标即停止扩展，最后一种规格只补足缺口。可行方案依次最小化总成本、弃置 mg、瓶数向量。
向量按 ID 的 Unicode 码点升序排列，逐项比较瓶数。十进制精度 96，ROUND_HALF_UP，按输入精度精确比较，不预先舍入到分。
未达标表超过 100000 个状态时返回 1，属于实现容量限制，不输出近似解。

## JSON 输出

顶层 `policy` 为拟议标记，`disclaimer` 为辅助声明，`results` 为场景数组（文件或标准输入 1 项，演示 2 项）。
所有输出数值为无多余小数零的十进制字符串。

|场景字段|内容|
|---|---|
|product_id|产品标识|
|approved_mg / available_mg / shortage_mg|核准量、库存总量、缺口（可覆盖时为 0）|
|plan|缺货时为 null，否则为下述对象|
|plan.counts|全部规格 ID 到整瓶数的映射，含零瓶|
|plan.total_mg / plan.discarded_mg / plan.total_cost|整瓶总量、弃置量、总成本（元）|
|alerts|可覆盖时为空数组，缺货时含一个对象，level 为 CRITICAL，code 为 SHORTAGE，message 为中文说明|

## Markdown 输出

每个场景列出产品标识、核准量和库存总量。可覆盖时列出整瓶总量、弃置量、总成本和全部规格的瓶数（含零瓶）。缺货时列出 CRITICAL、SHORTAGE 和缺口。

产品标题和规格表使用 GFM 行内代码保留标识原文，包括下划线、反引号和全角标点。表格内的竖线按 GFM 规则转义。
例如 `A B` 和 `A  B` 分别含一个和两个空格。连续空格使用 `white-space: pre-wrap` 保留显示间距。若阅读器过滤行内样式，核对时可使用 GFM 纯文本输出或 JSON 的 `plan.counts`。

## 资源索引

- `engine.py` 提供输入校验、求解及双格式报告。
- `test_engine.py` 提供边界、穷举比对、标识渲染与进程内 CLI 回归测试。
