---
name: museum-relic-microenv-audit
display_name: "博物馆/档案馆藏品微环境温湿度波动稳定度、年累积光照曝光量与除酸防霉达标审计器"
version: "1.0.0"
description: "Audit sampled temperature, humidity, light dose, UV, pollutants and conservation records offline."
description_zh: "离线复核展柜、展厅或档案库房的温湿度、曝光、污染物、除酸与校准记录。"
---
# 藏品微环境审计

用于展期复盘、库房巡检和日志交接。仅供预防性保护辅助质控，不构成文物主管部门检查或最终审计结论。
所有默认和覆盖阈值均为**拟议 / PENDING_POLICY_PARAM**，应由保护人员按材料、工艺和保存状态复核。

## 使用示例

在技能目录用 Python 3.10+ 运行。以下 JSON 保存为 input.json。

```json
{
  "year": 2025, "material": "paper", "calibrated": true, "deacidified": true,
  "limits": {"gap_minutes": 60},
  "logs": [
    {"id":"A","at":"2025-06-01T23:30","temp":18,"rh":50,"so2":5,"no2":10,"o3":5,"formaldehyde":20},
    {"id":"B","at":"2025-06-02T00:30","temp":20,"rh":55,"so2":5,"no2":10,"o3":5,"formaldehyde":20}
  ],
  "light": [
    {"id":"L1","lux":50,"hours":900,"uv":75},
    {"id":"L2","lux":25,"hours":200,"uv":60}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例文件结果 OK，展示 1100 小时，累计 50000 lx·h，最大极差 2 ℃ 和 5 个湿度百分点。内置演示含严重超限。
--input 路径与 --demo 必选其一。--format 仅 json 或 md（默认 md）。-h 或 --help 查看帮助。
成功返回 0，启用 --strict-exit 后 CRITICAL 返回 2，只有 WARNING 仍返回 0。参数或输入错误返回 1，错误写 stderr。

## JSON 输入

UTF-8 对象，每份对应同一自然年、测点、材质和监测口径。拒绝重键、多余字段和 null。
year 为 1000 至 9999 的 JSON 整数。material 必须取下表英文值。logs、light 均必填且各有 1 至 100000 个对象。
每条必填 id，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`，各数组内区分大小写且唯一。只用脱敏编号。

- logs 必填 at（固定本地时间 YYYY-MM-DDTHH:MM，同年严格递增）、temp（−100 至 100 ℃）、rh（0 至 100 %RH）。可选 so2、no2、o3、formaldehyde（µg/m³）。
- light 每条代表该年互不重叠的恒定照明时段或其汇总，必填 lux（lx）、uv（µW/lm）、hours（小时，大于 0，合计不得超过平年 8760 或闰年 8784）。无光可报实际暗存小时与零照度。
- 可选顶层布尔值 calibrated（校准有效）、deacidified（纸质藏品已确认除酸记录，仅 paper 参与判断）。
- 可选顶层 limits 对象，允许逐项覆盖以下同名阈值。除 year 外各测量值和阈值接受普通十进制数或数字字符串，整数部分 1 至 10 位，小数最多 6 位，不接收指数或布尔值。未另列范围均为 0 至 1000000000，端点包含。

## 拟议 / PENDING_POLICY_PARAM 阈值与边界

|material|temp_min至temp_max ℃|rh_min至rh_max %|temp_swing ℃|rh_swing 百分点|lux|annual_lux_h|
|---|---|---|---:|---:|---:|---:|
|paper 纸|16–22|45–55|2|5|50|50000|
|textiles 织物含丝|16–22|45–55|2|5|50|50000|
|lacquer 漆器|18–24|50–60|2|5|100|150000|
|wood 木|16–24|45–60|2|5|150|300000|
|metal 金属|15–25|15–40|4|5|300|600000|
|stone 石|10–28|30–65|5|10|300|600000|

上下界沿用测量范围，下界不得高于上界。温度极差限值 0 至 200，湿度极差和 mold_rh 为 0 至 100。
通用 uv 为 75，so2、no2、o3、formaldehyde 依次为 10、20、10、50，单位同输入。
gap_minutes 默认 60，范围 (0,1440]。mold_hours 默认 24，范围 (0,8784]。mold_rh 默认 65。

|规则码|触发条件|级别|
|---|---|---|
|TEMP_BAND / RH_BAND|小于下界或大于上界|WARNING|
|TEMP_SWING / RH_SWING|每个采样点向前 24 小时含两端，实测最大减最小严格超过极差限值，不翻倍|CRITICAL|
|LOG_GAP|相邻间隔严格超过 gap_minutes|WARNING|
|MOLD|连续采样 rh 严格大于 mold_rh，首末时间差达到 mold_hours，每段首次达到时报告，断档或回落即重置|CRITICAL|
|LUX / UV|任一时段严格超过对应限值|CRITICAL|
|ANNUAL_LIGHT|各段 lux × hours 精确求和严格超过 annual_lux_h|CRITICAL|
|SO2 / NO2 / O3 / FORMALDEHYDE|单点严格超过对应限值|CRITICAL|
|AIR_MISSING|单点任一污染物缺测|WARNING|
|CALIBRATION / DEACIDIFICATION|对应确认缺失或为 false，后者仅纸质|WARNING|

## JSON 输出与局限

顶层 title、policy、disclaimer、material、status 均为字符串，year 为整数，limits 为全部生效阈值对象。
status 取最高级别 CRITICAL、WARNING，无提示为 OK。alerts 是对象数组，每项含字符串 level、code、ref、message。
ref 为触发记录 id（照明用 light，环境用 logs），全局用短横线。
max_temp_swing、max_rh_swing 为最大滚动极差，longest_high_rh_minutes 为最长连续高湿分钟数，
display_hours 为累计展示小时，annual_lux_h 为本年已报曝光量（lx·h）。这些量及 limits 值为无指数十进制字符串，零统一为 0。
使用 Decimal 和 ROUND_HALF_UP，按输入精度精确比较，无中间取整。

只比较实测点，不插值，断档两侧实测点仍参与极差。无法确认采样间真实连续性、首尾缺测、照明时段重叠或全年完整性。
不外推年剂量，不诊断霉害，不验证除酸效果或判定处理必要性。

## 资源索引

- engine.py 提供 CLI、演示数据和拟议参数。
- test_engine.py 提供标准库单元和 CLI 测试。
