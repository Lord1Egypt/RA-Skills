---
name: apparel-fabric-marker-cost
display_name: "服装纺织面料克重缩水率、排料利用率（Marker Efficiency）与成衣 CMT 核价核算器"
version: "1.0.0"
description: "Audit size-weighted fabric yields, CMT and FOB unit costs, and four-point roll inspection scores offline."
description_zh: "按尺码配比、经纬缩水与排料尺寸核算单件用布，核对成衣报价和布卷罚分。"
---
# 使用示例

适用于裁床排料复核、成衣询价和来料抽验。Python 3.10+，仅标准库，离线运行。
本工具仅辅助核价与验布复核，不构成最终审计、定价或验收结论。
全部判定门槛均为拟议 / PENDING_POLICY_PARAM，须按采购约定复核。

在技能目录运行。将下方示例另存为 UTF-8 无 BOM 的 input.json 即可使用第二条命令。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。`--format` 可选 json（默认）或 md。
成功返回 0，含 WARN 也为 0。加 `--strict-exit` 后含 CRITICAL 返回 2（演示即此情形）。
参数、文件、JSON 或数据无效时向标准错误输出诊断并返回 1。`-h` 或 `--help` 显示帮助。

```json
{
  "sizes": [{"id":"S","ratio":1},{"id":"M","ratio":2}],
  "fabrics": [{
    "id":"布A","kind":"shell","areas_m2":{"S":"0.6","M":"0.9"},
    "width_m":"1.05","selvedge_m":"0.05","gsm":200,"marker_m":3,
    "warp_pct":0,"weft_pct":0,"end_pct":6,"defect_pct":4,
    "unit":"m","price":9
  }],
  "trims":[{"id":"标签","qty":2,"price":"0.5"}],
  "cmt":{"sam":10,"minute_rate":"0.5"},
  "washing":1,"embroidery":0,"testing":1,"freight":2,
  "margin_pct":20,"quote":25,
  "rolls":[{"id":"卷A","length_yd":100,"width_in":54,"points":60}],
  "marker_floor_pct":80,"roll_limit":40
}
```

预期每版 3 件，利用率 80%，单件面料 10 元，成本 20 元，FOB 25 元，验布 40 分/百平方码，无预警。

## 输入约束

示例展示全部字段，仅根对象的 marker_floor_pct 和 roll_limit 可省略。拒绝重复键、多余字段和缺项。
数值为普通十进制 JSON 数或字符串，非负，整数部分 1–15 位，小数可省略或 1–6 位，负零归零。
数值不接受布尔、非有限值、空白或加号。JSON 数和数值字符串均禁用科学计数法。百分数以 80 表示 80%。
字段名和字符串值不接受 C0、DEL 或 C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括转义后解码得到的控制字符。
各数组最多 1000 行。id 全局唯一、区分大小写，限 1–48 个英文字母、数字、下划线、连字符或 U+4E00–U+9FFF 汉字。

- sizes 非空，每行 id 为尺码，ratio 为本版实际件数（正整数），不约分。
- fabrics 非空，每行 id 为面料编号，kind 取 shell 面布、lining 里布或 interlining 衬布。
  areas_m2 为尺码 id 到单件洗后净纸样面积（正数，平方米）的完整映射。
  width_m 全幅、marker_m 本版实测排料长度（米）、gsm 克重（克/平方米）均为正。
  selvedge_m 为两边合计布边宽（米），须小于全幅。
  warp_pct、weft_pct 为经纬缩水率，分别小于 100。end_pct、defect_pct 为占采购量的互斥尾料与疵布损耗率，合计小于 100。
  unit 为 m 或 kg，price 为对应每米或每公斤单价（元）。
- trims 可空，每行 id 标识辅料，qty 为单件用量（正数），price 为配套单位单价（元）。
- cmt.sam 为单件标准工时（正分钟数），cmt.minute_rate 为每分钟人工费。washing、embroidery、testing、freight 分别为水洗、绣花、检测及运费分摊，均以元/件计。
- margin_pct 为售价毛利率，小于 100。quote 为供应商同口径单件报价（元）。
- rolls 可空，每行 id 为卷号，length_yd 实检长度（码）与 width_in 检验宽度（英寸）均为正，points 是已按四分制登记的整数总罚分。空数组表示未提供验布记录。
- marker_floor_pct 默认 80，范围 (0,100]。roll_limit 默认 40，可为零。

## 公式和边界

设 N 为配比之和，W 为全幅减布边，L 为排料长度。下式百分数先除以 100。
洗前纸样总面积 A = Σ(尺码面积 × 件数) ÷ [(1−经缩) × (1−纬缩)]。排料面积 B = W × L。
单件净米数 = A ÷ (N × W)，净公斤数 = A × gsm ÷ (N × 1000)。
计算净用量时将经纬保留率并入分母，最后一次性相除。净重先乘克重，避免提前除以件数产生循环小数。例：A 为 3.0625 平方米、gsm 为 165、N 为 3 时，净重 0.1684375 千克显示为 0.168438 千克。
单件毛米数 = L ÷ [N × (1−尾料率−疵布率)]，毛公斤数 = 毛米数 × 全幅 × gsm ÷ 1000。
实测 L 已包含排料空隙和缩水补偿，不再重复放大。采购重量含布边。
面料按对应毛用量计价，辅料按用量乘单价，CMT 仅含 SAM × 分钟费。
面辅料逐行、人工、各项费用及报价各自四舍五入到分。成本为各行费用之和，FOB = 成本 ÷ (1−毛利率)，取到分。
验布面积 = 长度 × 宽度 ÷ 36。按未舍入面积交叉相乘判定排料与验布。

|拟议 / PENDING_POLICY_PARAM 判定项|小于门槛|等于门槛|大于门槛|
|---|---|---|---|
|100 × A/B 与排料下限|WARN LOW_MARKER|通过|通过，超过 100% 为无效输入|
|报价与 FOB|通过|通过|WARN ABOVE_FOB|
|100 × 总罚分/验布面积与上限|通过|通过|CRITICAL ROLL_REJECT，建议拒收|

## JSON 输出

- 根字段 title、policy、disclaimer 为标题、拟议标记和辅助工具声明。marker_floor_pct、roll_limit 为生效门槛，garments 为 N。
- fabrics 各行含 id、kind、usable_m（W）、pattern_m2（A）、marker_m2（B）、efficiency_pct、net_m、net_kg、gross_m、gross_kg、unit、price、cost（单件金额）。
- trims 各行含 id、qty、price、cost。costs 含 shell、lining、interlining、trims、cmt、washing、embroidery、testing、freight、base（成本）、margin_pct、profit（FOB 减成本）、fob、quote、delta（报价减 FOB）。
- rolls 各行含 id、points、area_yd2、points_per_100yd2、reject（布尔）。alerts 各行含 level、code、id（报价提示为 null），无提示为 []。
- 全部数值输出为十进制字符串，Decimal 精度 128，ROUND_HALF_UP，最多显示 6 位小数，去尾零。临界附近以 alerts 和 reject 为准。

## Markdown 输出

报告列出拟议门槛、风险提示、每版件数、单件面辅料用量与核价、四分制验布结果。数值与 JSON 采用相同舍入规则。提示和明细中的 id 使用行内代码，保留下划线，区分 `A`、`_A_` 和 `__A__`。JSON 保留原始 id。

仅核算同一配比的版均单件值。未模拟裁片几何排布、逐疵点评级、税汇转换或实际贸易责任。请先统一费用范围并避免重复计费。

## 资源索引

- `engine.py` 计算、演示与报告入口。
- `test_engine.py` 单元与进程内 CLI 回归测试，无需启动子进程。在本目录执行 `python -X utf8 -m unittest -v test_engine`。
