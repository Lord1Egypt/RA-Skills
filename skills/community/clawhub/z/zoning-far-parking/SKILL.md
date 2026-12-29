---
name: zoning-far-parking
display_name: "商业地产容积率与车位配比"
version: "1.0.0"
description: "Check floor area, site coverage and shared parking, then rank eligible layouts by usable area."
description_zh: "离线核算商业地产计容面积、建筑密度与分用途共享车位，按可用面积比较达标方案。"
---
# 商业地产容积率与车位配比

用于开发可研阶段的方案筛选。**全部规则与阈值均为拟议 / PENDING_POLICY_PARAM**，包括扣除口径、计容与密度上限、停车基数、系数、取整和预警边界。仅供可研辅助，须由专业人员复核，不构成最终审计或审批结论。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。将下方 JSON 保存为 UTF-8 文件 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。可选 `--strict-exit` 使任一 CRITICAL 返回 2。其余有效运行返回 0，输入或参数错误返回 1，错误写入标准错误。演示含超限方案。

```json
{
  "parcel": 1100, "land_excluded": 100,
  "max_far": "1.5", "max_density": "0.4",
  "rules": [
    {"id":"零售","per_100":"1.5","share":"0.8","rounding":"ceil"},
    {"id":"办公","per_100":1,"share":1,"rounding":"half_up"}
  ],
  "variants": [
    {"id":"甲","footprint":350,"spaces":16,"uses":[
      {"id":"零售","gross":520,"excluded":100,"usable":390},
      {"id":"办公","gross":1000,"excluded":50,"usable":800}
    ]}
  ]
}
```

示例净地 1000，计容上限 1500，基底上限 400。甲计容 1370，可用 1190。零售 5.04 取 6，办公 9.5 取 10，合需 16 位，恰好满足，WARN，排名为 ["甲"]，严格退出码 0。

## 输入约定

字段均必填，拒绝多余或重复键。字段名和字符串值均不得含控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。面积单位为平方米，比例用小数。所有数值接受普通十进制 JSON 数字或数字字符串，非负，整数部分 1 至 18 位，可带 1 至 6 位小数，数字限 ASCII。负零归零，数字和数字字符串均禁用科学计数法，拒绝布尔值及非有限数。

rules、variants、uses 均为 1 至 1000 项的对象数组。id 在各自数组内唯一，区分大小写，仅允许 1 至 64 个 ASCII 字母、数字、下划线、连字符或一至鿿区间汉字。仅使用脱敏代号。

|位置|字段与约束|
|---|---|
|根|parcel 宗地 > 0，land_excluded 扣除用地 < parcel，max_far 容积率上限 > 0，max_density 建筑密度上限在 (0,1]，rules 用途规则，variants 方案|
|rules[]|id 用途，per_100 每百计容平方米车位数，share 共享后保留系数在 (0,1]，rounding 为 ceil 向上取整或 half_up 四舍五入|
|variants[]|id 方案，footprint 建筑基底 > 0 且不超过净地和总建筑面积，spaces 可供车位整数，uses 用途明细|
|uses[]|id 须匹配规则，可仅选部分用途。gross 建筑面积 > 0，excluded 免计面积、usable 可用面积分别不超过 gross|

## 计算与边界

净地 land = parcel − land_excluded。各用途 counted = gross − excluded。raw_spaces = counted × per_100 × share ÷ 100，按用途分别取整为 required 后累加。可用面积按输入求和，允许与免计部分重叠。共享系数由用户预先核定，不模拟时段或跨用途调剂。

|余量键|计算|负值|零|正值|
|---|---|---|---|---|
|FAR|净地 × max_far − 总计容|超限|临界|通过|
|DENSITY|净地 × max_density − 基底|超限|临界|通过|
|PARKING|供给 − 总需求|不足|临界|通过|

任一负值为 CRITICAL 并排除，否则有零为 WARN，全正为 OK。达标方案按总 usable 降序，同值按方案 id 的 Unicode 码点升序。仅筛选给定布局，不自动缩减面积或推算车库占地。Decimal 精度 96，默认 ROUND_HALF_UP，判定使用未舍入余量。

## 输出结构

JSON 数值均为普通十进制字符串，去除小数末尾零，id 保留原文。Markdown 在配建规则列表、达标排名、方案标题和用途表格中均以行内代码显示 id，保留连字符和下划线。例如 `---`、`A`、`_A_`、`__A__` 均为不同的标识。排名用箭头（→）分隔，空排名显示“无达标方案”。各方案按输入顺序展示状态、超限原因、余量和用途明细。

- 根含 policy 政策标记、disclaimer 声明、parcel、land_excluded、land、max_far、max_density、far_cap 计容上限、base_cap 基底上限、rules 原规则数组、variants 原序结果数组、ranking 达标方案 id 数组（可为空）。
- variants[] 含 id、status（OK/WARN/CRITICAL）、violations（负余量键数组）、margins（FAR、DENSITY、PARKING 三键对象）、footprint、spaces、gross、counted、usable、required、far（总计容除以净地）、density（基底除以净地）、uses。far 和 density 四舍五入至最多六位小数。
- uses[] 含 id、gross、excluded、counted、usable、raw_spaces、required。

## 资源索引

- `engine.py` 离线命令行与内置演示
- `test_engine.py` 标准库单元测试及 CLI 验证
