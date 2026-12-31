---
name: construction-form-pressure
display_name: "模板侧压分段合力核算"
version: "1.0.0"
description: "Integrate capped lateral pressure over a constant-width panel and check a declared resultant."
description_zh: "根据浇筑高度、重度、给定压力上限及板宽核算侧压力合力、顶面力矩和作用深度。"
---
# 模板侧压分段合力核算

适用于已给定压力上限、板宽恒定、顶部压力为零的线性增长后封顶模型。
P 一律标注为 **拟议 / PENDING_POLICY_PARAM**，须由使用方确认。
仅为辅助核算工具，不构成最终审计、设计或施工安全结论。不推导 P，不校验承载力。

## 使用示例

以下命令从仓库根目录运行，使用 Python 3.10+ 标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

将下列单工况保存为 UTF-8 的 `input.json`。计算得分界深度 2 m，三角形合力 72 kN，
矩形合力 144 kN，总合力 216 kN，顶面力矩 528 kN·m，作用深度 2.444444 m，退出 0。

```json
{"H":4,"g":24,"P":48,"w":"1.5","declared_force_kN":216}
```

批量示例与 `--demo` 一致。B 申报 210 kN，计算为 216 kN，严格模式退出 2。

```json
{"cases":[
  {"id":"A","H":2,"g":24,"P":60,"w":1},
  {"id":"B","H":4,"g":24,"P":48,"w":"1.5","declared_force_kN":210}
]}
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
成功默认返回 0，启用 `--strict-exit` 时任一 CRITICAL 返回 2，仍输出完整报告。
参数或输入错误返回 1，错误写至标准错误。`-h` 或 `--help` 查看帮助。

## 输入约定

根对象为单工况，或仅含非空工况数组 `cases` 的对象。拒绝重复键和未知字段。

|工况字段|含义|要求|
|---|---|---|
|H|浇筑高度 m|必填正数|
|g|重度 kN/m³|必填正数|
|P|侧压力上限 kPa|必填正数|
|w|板宽 m|必填正数|
|declared_force_kN|申报合力 kN|可选正数|
|id|脱敏工况标识|单项默认 single，批量必填且区分大小写唯一，1 至 64 个 ASCII 字母、数字、下划线或短横线|

正数接受 JSON 数字或普通十进制字符串，整数部分 1 至 40 位，小数点后如有须为 1 至 24 位。
拒绝布尔值、符号前缀、空白、控制字符、指数、非有限值及零（含负零）。

## 计算与边界

从浇筑顶面向下计深度。取 h = min(H, P/g)。

|条件|分界与处理|
|---|---|
|gH < P|h = H，全高三角形|
|gH = P|h = H，底部恰达上限，矩形合力为零|
|gH > P|h = P/g，出现矩形段，正常计算|
|申报与计算合力各舍入至六位小数后不等|CRITICAL / FORCE_CONFLICT|
|未申报或核对一致|无告警|

三角形合力 T = wgh²/2，矩形合力 R = wP(H−h)。
总合力 F = T + R，顶面力矩 M = T×2h/3 + R×(H+h)/2，合力作用深度为 M/F。
计算使用 Decimal，输出各自按 ROUND_HALF_UP 保留至多六位小数，省略尾零。
微小正数可能显示为 0，分项显示值之和可能与总值略有差异。

## JSON 输出

根对象含字符串 `title`、`policy`（P 的拟议标记）、`disclaimer` 和按输入顺序排列的
`results` 数组。每项字段如下，数值均为普通十进制字符串。

|字段|含义|
|---|---|
|id|工况标识字符串|
|inputs|含 H、g、P、w 的对象，保留输入精度并去尾零|
|declared_force_kN|去尾零的申报值，未提供为 null|
|h_m、depth_m|分界深度、合力作用深度，m|
|triangle_kN、rectangle_kN、total_force_kN|三角形、矩形及总合力，kN|
|triangle_moment_kNm、rectangle_moment_kNm、top_moment_kNm|两段及合计对顶面力矩，kN·m|
|alerts|空数组或含一条告警的数组，告警含 level（CRITICAL）、code（FORCE_CONFLICT）、message（中文说明）三个字符串|

## 资源索引

- `engine.py` 提供命令行、计算和报告。
- `test_engine.py` 覆盖边界、异常输入、文档示例和命令行退出码。
