---
name: property-area-load
display_name: "商业楼宇公摊面积分级核算"
version: "1.0.0"
description: "Allocate floor and building common areas and reconcile rounded rentable areas."
description_zh: "按套内使用面积分摊楼层公用面积，再按增广面积分摊整栋公用面积，核对可租总面积。"
---
# 商业楼宇公摊面积分级核算

仅作面积核算辅助工具，不构成最终审计或测绘结论。适用于同栋楼统一分摊范围，需自行确认测量数据、分摊资格及合同口径。所有政策参数均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录运行，第三条命令使用下方内容保存的 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "building_common": "30",
  "declared_total": 330,
  "max_load_pct": 32,
  "floors": [
    {"floor_id": "F1", "floor_common": 40, "suites": [
      {"suite_id": "A", "usable": 50},
      {"suite_id": "B", "usable": 150}
    ]},
    {"floor_id": "F2", "floor_common": 10, "suites": [
      {"suite_id": "C", "usable": 50}
    ]}
  ]
}
```

示例可租面积依次为 66.00、198.00、66.00，合计 330.00，公摊率 32.00%，无预警。内置演示同时触发超限预警和申报冲突。

- 必选其一 `--demo` 或 `--input <path.json>`（UTF-8，可含 BOM）。
- `--format json|md` 默认 md。使用 `-h` 或 `--help` 查看帮助。
- 正常和仅预警返回 0。存在 CRITICAL 时加 `--strict-exit` 返回 2，否则返回 0。参数、文件或数据无效返回 1，错误写入 stderr。

## JSON 输入

各层均为对象，拒绝重复键及额外字段。面积单位为平方米。

|位置|必填字段|可选字段|
|---|---|---|
|根|building_common 整栋公用面积，floors 非空楼层数组|declared_total 申报可租总面积，max_load_pct 拟议公摊率上限（百分数，32 表示 32%）|
|floors 各项|floor_id 楼层 ID，floor_common 本层公用面积，suites 非空套间数组|无|
|suites 各项|suite_id 套间 ID，usable 套内使用面积|无|

ID 为 1 至 64 位字符串，限基本汉字及扩展 A、ASCII 字母、数字、短横线、下划线。楼层 ID 和套间 ID 分别在全栋唯一，区分大小写。Markdown 明细用行内代码显示两列 ID，保留 `A` 和 `_A_` 等标识的区别。JSON 原样输出 ID。

数值为非负普通十进制 JSON 数字或同形字符串，整数最多 30 位，小数最多 6 位，无多余前导零、空格、正号或指数。负零仅去掉负号。ID 和数值字符串均拒绝 C0、DEL 和 C1 控制字符。上述格式约束为技术限制。

## 规则及边界

1. 每套楼层分摊 = 本层公用面积 × 套内使用面积 ÷ 本层使用面积合计。增广面积 = 使用面积 + 楼层分摊。
2. 整栋分摊 = 整栋公用面积 × 增广面积 ÷ 全栋增广面积合计。可租面积初值为增广面积与整栋分摊之和。中间步骤不按显示精度截断。
3. 全栋目标为全部使用面积和两级公用面积之和。目标与各套初值分别按 ROUND_HALF_UP 保留两位。尾差为目标减各套舍入初值之和，优先分给原始使用面积最大的套间，同面积按 suite_id 的 Unicode 码点升序。负尾差最多扣至零，余量按相同顺序继续扣减。
4. 公摊率 = 两级公用面积合计 ÷ 全栋使用面积 × 100%。按未舍入值比较，未提供上限或申报值时跳过对应核对。

|比较项|小于|等于|大于|
|---|---|---|---|
|每层使用面积合计与零|无效|无效|可计算，允许单套为零|
|公摊率与 max_load_pct（拟议 / PENDING_POLICY_PARAM）|通过|通过|WARNING / LOAD_HIGH|
|申报与目标（均舍入至两位）|CRITICAL / TOTAL_CONFLICT|通过|CRITICAL / TOTAL_CONFLICT|

## JSON 输出

- 根对象字符串 title、policy、disclaimer 分别为标题、政策标记及辅助工具声明。
- usable_total、floor_common_total、building_common、rentable_total、declared_total、residual 分别为使用合计、楼层公摊合计、整栋公摊、核算可租合计、申报合计、调整前尾差。load_pct 为公摊率，max_load_pct 为原精度上限。未提供的两个可选值输出 null。
- suites 按输入顺序展平。每项含 floor_id、suite_id、usable、floor_share、augmented、building_share、adjustment、rentable，依次为楼层、套间、使用面积、楼层分摊、增广面积、整栋分摊、尾差调整、调整后可租面积。
- 提供 max_load_pct 时，JSON 以字符串保留输入的小数位数，Markdown 按相同精度显示百分数。例如数字 `0.000000` 或字符串 `"0.000000"` 分别在两种报告中显示为 `"0.000000"` 和 `0.000000%`。
- 除上限外，所有数值为两位小数字符串。各展示分项独立舍入，仅保证 rentable 合计等于 rentable_total。
- alerts 为数组，每项含字符串 level、code、message（级别、代码、中文说明），无提示时为空数组。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库命令行引擎和脱敏演示。
- `test_engine.py` 提供分摊、校验、文档示例与退出码测试。CLI 测试在当前进程内调用入口，用内存模拟输入文件，无需创建临时目录或文件。
