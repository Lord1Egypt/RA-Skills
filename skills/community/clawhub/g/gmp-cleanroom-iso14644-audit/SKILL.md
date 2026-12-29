---
name: gmp-cleanroom-iso14644-audit
display_name: "制药/电子 GMP 洁净室 ISO 14644 悬浮粒子分级、压差梯度与换气次数（ACH）合规审计器"
version: "1.0.0"
description: "Offline Decimal checks for cleanroom qualification logs and HEPA due dates."
description_zh: "对制药、生物技术及电子洁净室的单次环境确认记录做离线辅助复核。"
---
# 洁净室环境确认记录复核

仅供设施质量辅助复核，不构成 GMP 认证或最终审计结论。全部限值和统计判据均为**拟议 / PENDING_POLICY_PARAM**，包括现场补充值。使用前须对照适用版本和已批准的现场方案。

## 使用示例

在本技能目录以 Python 3.10+ 执行。二选一指定 `--demo` 或 `--input <路径>`，路径 `-` 读取标准输入。支持 UTF-8 和 UTF-8 BOM。可选 `--format json|md` 默认 md，可选 `--strict-exit`。

```text
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

将下例作为 sample.json。预期 ACH 为 30，p05 均值为 20500、UCL95 为 23657，无预警，退出 0。演示含压差反向等严重问题，严格模式退出 2。

```json
{
  "audit_date": "2026-01-02",
  "use_ucl95": true,
  "rooms": [{
    "id": "R2", "grade": "C", "state": "at_rest",
    "pressure_pa": 25, "supply_airflow_m3h": 3000, "room_volume_m3": 100,
    "recovery_min": 18, "hepa_test": "2025-01-01", "hepa_due": "2026-02-01",
    "points": [{"id":"P1","p05":20000,"p50":200},{"id":"P2","p05":21000,"p50":220}]
  }],
  "pairs": []
}
```

## JSON 输入

仅接受下列字段，除注明可选外均必填。拒绝重复键。键名和字符串值解码后均不得含 C0、DEL、C1 控制字符（U+0000–U+001F、U+007F–U+009F）。日期为 YYYY-MM-DD。数值为普通十进制 JSON 数字或同形字符串，整数部分 1–24 位，小数最多 12 位，禁止前导多余零、正号、指数、非有限值和布尔数。除压力外均非负，负零归零。ID 为 1–48 位 ASCII 字母、数字、基本汉字（U+4E00–U+9FFF）、下划线或连字符，首位不能为后两者。

- 根对象含 audit_date 审计日、rooms 房间数组、pairs 邻接数组。可选 use_ucl95 为布尔值，默认 true。每个数组最多 10000 项，只有 pairs 可空。
- rooms[] 每房间一次记录，id 全局唯一，grade 见下表，state 为 at_rest（静态）或 in_operation（动态）。同批所有房间的 state 必须一致，即使分属不同邻接组。混合工况在计算压差前按输入错误拒绝，请分批提交。points[] 每项含房间内唯一 id 和 p05、p50，分别为 ≥0.5、≥5.0 μm 累计浓度（粒/m³），p50 ≤ p05。
- pressure_pa 为同一基准的压力（Pa），supply_airflow_m3h 为送风量（m³/h），room_volume_m3 为正体积（m³），recovery_min 为实测恢复分钟数。velocity_ms 为单向流风速（m/s），仅 A 级必填，其他等级禁填。
- hepa_test 为最近完整性测试日，不晚于审计日且严格早于到期日 hepa_due。
- 房间可选正数 min_ach、max_recovery_min 分别覆盖换气下限和恢复上限。可选对象 site_caps 仅可补下表空缺，键 p05 和 p50 各自可选，值为正，双限齐备时 p50 上限不得超过 p05 上限。填入与同一粒径预设值不同的正数（更低或更高）属于限值冲突。重复相同值、数值无效或限值次序错误属于输入错误。
- pairs[] 含 room、adjacent 两个不同的已知房间 ID，direction 为 positive 或 negative，可选正数 min_pa 覆盖梯度下限。禁止重复或反向重复登记。多房间时每间至少参加一对，单室填空数组。

## 分级参考与边界

粒子列依次为 p05 / p50。参考 ISO 14644-1:2015 表 1 和 EU GMP Annex 1（2022）表 1 的分级口径。— 表示未设分级值，现场补充后仍缺值的粒径触发 WARNING NO_CAP。ACH 为内部示例参数。

|grade|静态|动态|最低 ACH|
|---|---|---|---:|
|ISO5|3520 / —|3520 / —|240|
|ISO6|35200 / 293|35200 / 293|90|
|ISO7|352000 / 2930|352000 / 2930|30|
|ISO8|3520000 / 29300|3520000 / 29300|15|
|A|3520 / —|3520 / —|240|
|B|3520 / —|352000 / 2930|60|
|C|352000 / 2930|3520000 / 29300|30|
|D|3520000 / 29300|— / —|15|

每点等权，按粒径计算均值和样本 SD（分母 n−1）。单点 SD 空。内部附加 UCL95 检查沿用旧版小样本思路，非 2015 版分级要求。仅启用且 n 为 2–9 时计算均值 + t × SD / √n，单侧 t 依次固定为 6.314、2.920、2.353、2.132、2.015、1.943、1.895、1.860。判限使用未舍入数据，UCL 用平方比较，ACH 用交叉相乘。

UCL95 显示时合并根式，用整数平方根精确截取到小数第 13 位，再按 ROUND_HALF_UP 舍入到第 12 位。例如将上例改为 ISO6，送风量改为 9000，两点 p50 分别改为 `"183.289999998172"` 和 `"213.289999998672"`，UCL95 为 293.0000000000005，两种格式均显示 293.000000000001，超过上限 293，触发 UCL_HIGH。

|检查|CRITICAL 条件|
|---|---|
|POINT_HIGH / UCL_HIGH|任一点 / UCL95 严格大于对应上限|
|REVERSAL / GRADIENT_LOW|原始差为 room 减 adjacent，负压要求时取反得到定向差。负值为反向，零至下限以下为不足。grade 相同默认 10 Pa，否则 15 Pa|
|VELOCITY|A 级低于 0.36 或高于 0.54 m/s|
|ACH_LOW|送风量除以体积低于下限|
|RECOVERY_SLOW|恢复分钟数大于上限，默认 20|
|HEPA_OVERDUE|审计日晚于到期日，相等仅 WARNING HEPA_DUE|

## JSON 输出与退出码

- 根对象含 title、policy、disclaimer、audit_date、use_ucl95、velocity_range_ms（下限、上限数组）、rooms、pairs、alerts。
- rooms[] 含 id、grade、state、point_count（整数）、particles、pressure_pa、velocity_ms、ach、min_ach、recovery_min、max_recovery_min、hepa_test、hepa_due。particles 的 p05、p50 各含 cap、mean、sd、t95、ucl95。
- pairs[] 含 room、adjacent、direction、delta_pa（原始差）、gradient_pa（定向差）、min_pa。alerts[] 含 level、target（房间或房间/邻室）、code、message。
- 除点数与布尔开关外，标量均为字符串或 null（未设或不适用）。Decimal 精度 100，显示按 ROUND_HALF_UP 至最多 12 位小数，去尾零。临界值以告警为准。

|结果|默认退出码|加 `--strict-exit`|输出|
|---|---:|---:|---|
|无告警或仅 WARNING|0|0|stdout 报告|
|含 CRITICAL|0|2|stdout 报告|
|site_caps 限值冲突|1|2|stderr 错误，无报告|
|参数、读取或其他输入错误（含混合工况）|1|1|stderr 错误，无报告|

仅核查已登记邻接和输入记录，不验证平面拓扑完整性、采样布点和体积、仪器校准、微生物或过滤器测试结果。

## 资源索引

- `engine.py` 离线 CLI、演示及拟议参数表。
- `test_engine.py` 边界、输入校验与 CLI 回归测试。
