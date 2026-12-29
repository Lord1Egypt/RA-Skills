---
name: wms-abc-slotting-pallet
display_name: "智能仓储 WMS ABC 动销货位优化、托盘体积码放利用率与库容周转健康审计器"
version: "1.0.0"
description: "Audit pick velocity, golden-zone placement, pallet limits and dead stock offline."
description_zh: "按动销与 COI 排序，估算往返距离节省，复核单托净载、体积利用率、库容与周转。"
---
# 智能仓储 WMS 货位与托盘审计

适用于库位调整、单托码放方案比选和周期盘点。仅为辅助测算工具，不构成最终审计结论或承载安全许可。
全部分级、黄金区和拥堵规则均为 **拟议 / PENDING_POLICY_PARAM**，需按现场条件复核。

## 使用示例

在本目录以 Python 3.10+ 运行。下方 JSON 可保存为 input.json 或通过标准输入传入。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input - --format md
```

`--demo` 与 `--input` 必选其一。`--format` 仅支持 json（默认）和 md。
有效输入默认退出 0，启用 `--strict-exit` 时存在 CRITICAL 退出 2，只有 WARN 或无提示仍为 0。输入或参数错误退出 1。

```json
{
  "days": 30,
  "total_bins": 20,
  "policy": {"golden_m": 15},
  "skus": [
    {"id":"A1","picks":40,"cube_m3":"1.2","distance_m":20,"level":2,"bins":8,"avg_units":60,"outbound":80},
    {"id":"B1","picks":0,"cube_m3":2,"distance_m":30,"level":4,"bins":2,"avg_units":12,"outbound":0}
  ],
  "pallet": {
    "length_mm":1200,"width_mm":1000,"height_mm":1200,
    "carton_l_mm":500,"carton_w_mm":400,"carton_h_mm":300,
    "carton_kg":20,"pallet_kg":450,"rack_kg":400,"cartons":20
  }
}
```

示例仅触发 A1 的 GOLDEN_ZONE WARN，严格模式返回 0。预计减少 400 米，周转 22.50 天，
占用率 50.00%，零动销占已用位 20.00%。选 90°，每层 6 箱，限载后 3 满层加 2 箱，计划体积利用率 83.33%。

## JSON 输入

UTF-8 对象，允许 BOM。除 policy 及其内部键外均必填，禁止重复键和未知键。
数值接受 JSON 定点数或十进制字符串，整数部分最多 9 位、小数最多 6 位，禁指数、布尔、非有限数和负数。负零按零处理。
默认要求正数，计数项必须为整数。

|位置|字段与含义|
|---|---|
|根|days 统计天数、total_bins 可用总位数均为正整数。skus 为 1 至 10000 条同周期占位记录，pallet 为独立单托方案|
|skus[]|id 为区分大小写的唯一脱敏标识，首位英文字母，其余为英文字母、数字、下划线或短横线，总长 1 至 32|
|skus[]|picks 拣选次数、outbound 出库件数为非负整数，同时为零或每次至少一件。cube_m3 为该 SKU 占用体积（立方米），avg_units 为周期平均库存件数|
|skus[]|distance_m 为非负单程米数，level 为从 1 起的拣选层号，bins 为独占位数，后二者为正整数。各行占位之和不得超过总位数|
|pallet|length_mm、width_mm、height_mm 为货物可用长宽高，carton_l_mm、carton_w_mm、carton_h_mm 为箱长宽高，单位毫米|
|pallet|carton_kg 为单箱毛重，pallet_kg、rack_kg 为扣除自重等后的单托可用净载上限，单位千克。cartons 为计划箱数，非负整数|

## 规则与边界

policy 可逐项覆盖下表默认值（拟议 / PENDING_POLICY_PARAM）。两组百分比各自严格递增且在 0 与 100 之间。
golden_m 可为零，golden_level 为正整数。判定用未舍入值。

|参数或条件|计算与提示|
|---|---|
|a_pct=80，b_pct=95|按 picks 降序，平局按 COI（cube_m3 / picks）升序，再按 id 升序。加入本行前的累计次数占比低于 a_pct 为 A，达到 a_pct 但低于 b_pct 为 B，其余 C。零拣选始终 C|
|golden_m=15，golden_level=2|距离或层号严格超限对应 far 或 high。仅 A 类单项超限为 GOLDEN_ZONE WARN，两项超限为 CRITICAL。等于限值合规|
|往返节省|仅远端 A 类按 2 × (单程距离 − golden_m) × picks 计算米数。假设每次独立往返且目标位可用，忽略垂直耗时与搬迁成本|
|congestion_pct=85，severe_pct=90|已用位 / 总位 × 100 超过前者至后者（含）报 CONGESTION，超过后者仅报 SEVERE_CONGESTION，均为 CRITICAL。等于前者无告警|
|库存|周转天数 = avg_units × days / outbound。零出库位数 / 已用位数为零动销占比，不推断历史库龄|
|单托|分别将两个底边方向可放箱数向下取整再相乘，择大，平局选 0°。最大箱数取几何容量与净载允许整箱数的较小值，允许顶层未满|
|计划越界|计划箱数超过几何容量报 NO_SPACE，净重严格超过托盘、货架限额分别报 PALLET_OVER、RACK_OVER，均为 CRITICAL，可并发。等于限额不报|

只比较整层统一方向，忽略混排、倾斜、外伸、受压、稳定性及通道约束。拥堵为占用率代理指标。
统计周期仅输入天数，不接受起止时间。占位按 SKU 独占且无重叠，不能据此核验实际库位坐标。

## JSON 输出

所有数值为定点字符串，百分比与周转天数保留两位，COI 六位，ROUND_HALF_UP。其他数值去末尾多余小数零。

|位置|字段|
|---|---|
|根|title 标题，policy 拟议标记，thresholds 上表六项生效值，disclaimer 免责声明，days 统计天数，saved_m 合计节省米数，capacity、skus、pallet、alerts 如下|
|capacity|total_bins 总位，used_bins 已用位，occupancy_pct 占用率，dead_bins 零动销位，dead_share_pct 零动销占已用位百分比|
|skus[]|按排名输出 id、grade 分级、picks、coi、turnover_days 周转天数、far 和 high 布尔值、saved_m 节省米数。零动销时 coi 和 turnover_days 为 null|
|pallet|layer_0、layer_90 两种每层箱数，orientation_deg 选用角度，per_layer 选用每层箱数，height_layers 单看限高的层数，full_layers 可装满层数，top_cartons 余箱，max_cartons 最大箱数|
|pallet|cartons 计划箱数，weight_kg 计划净重，limit_kg 两限额较小值，weight_pct 计划重量利用率，volume_pct、max_volume_pct 分别为计划和最大箱数乘单箱体积占可用体积的百分比。超限计划不截断|
|alerts[]|level 为 WARN 或 CRITICAL，code 见边界表，message 为中文说明。无提示时为空数组|

## 资源索引

- `engine.py` 离线 CLI 与内置演示
- `test_engine.py` 标准库单元测试与命令行验证
