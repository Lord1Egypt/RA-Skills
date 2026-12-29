---
name: emergency-shelter-evac-calc
display_name: "应急避难场所人均承载容量、防汛/危化疏散路径耗时校核与救援物资储备缺口审计器"
version: "1.0.0"
description: "Offline Decimal pre-check of shelter capacity, independent evacuation routes and relief stock coverage."
description_zh: "按输入定额校核单场所承载人数、防汛与危化预警时间、六类库存缺口及批次有效期。"
---
# 应急避难场所预案校核

用于预案编制、变更复核与库存盘点。全部定额、阈值及判定规则均为拟议 / PENDING_POLICY_PARAM。
仅供应急预案辅助预检，不构成正式人防审批、最终审计或现场疏散指令。
示例为虚构数据，无内置法定标准。仅使用 Python 3.10+ 标准库。

## 使用示例

在技能目录执行，示例输入保存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

--demo 与 --input 路径必须二选一。--format 可选 json 或 md（默认 md）。
-h 或 --help 查看帮助。输入或参数错误返回 1。正常出报告返回 0，
启用 --strict-exit 且存在 CRITICAL 时返回 2。仅 WARNING 仍返回 0。

```json
{
  "as_of": "2030-06-01",
  "days": 2,
  "shelter": {"term":"short","gross_m2":25,"obstacles_m2":2,"lanes_m2":3,"assigned_pop":10},
  "norms": {
    "short_m2":2,"long_m2":3,"water_l_day":3,"rations_day":3,
    "blankets_each":1,"people_per_tent":5,"people_per_toilet":10,
    "fuel_l_hour":2.5,"generator_hours_day":8
  },
  "routes": [
    {"id":"R1","hazard":"flood","distance_m":600,"speed_m_min":60,
     "width_m":1,"flow_per_m_min":10,"lead_min":11}
  ],
  "batches": [
    {"id":"A","item":"water_l","qty":60,"expires_on":"2030-06-02"},
    {"id":"B","item":"rations","qty":60,"expires_on":"2030-06-02"},
    {"id":"C","item":"blankets","qty":10,"expires_on":"2030-06-02"},
    {"id":"D","item":"tents","qty":2,"expires_on":"2030-06-02"},
    {"id":"E","item":"toilets","qty":1,"expires_on":"2030-06-02"},
    {"id":"F","item":"fuel_l","qty":40,"expires_on":"2030-06-02"}
  ]
}
```

此例有效面积 20 ㎡，容量 10 人，清空 11 分钟，六项缺口均为 0，严格模式返回 0。
内置演示严格模式返回 2。

## JSON 输入

UTF-8 对象，结构及全部必填键见上例，拒绝重复键和额外键。数值为普通十进制 JSON 数或同形字符串，
整数部分最多九位，无多余前导零，小数最多六位，禁用指数、布尔及非有限值。
除明确可为零外均为正数，负零按零处理。整数约束按数值判断。

- as_of 为保障首日，days 为整数天数，含首尾日，末日不得超出 9999 年。日期均为 YYYY-MM-DD。
- shelter.term 取 short（短期）或 long（长期）。gross_m2 为总面积，obstacles_m2、lanes_m2 为互不重叠的障碍、通道面积（均可零），合计不得超过总面积。assigned_pop 为分配人数整数。
- norms.short_m2、long_m2 为对应人均面积（㎡），长期不得小于短期。其余定额单位见下表。
- routes 为 1 至 1000 条独立全员方案。hazard 取 flood 或 chemical。
  distance_m 为行程米数（可零），speed_m_min 为步行或转运等效速度（米/分钟），
  width_m 为瓶颈净宽（米），flow_per_m_min 为每米每分钟通过人数，lead_min 为预警提前分钟数（可零）。
- batches 为 0 至 1000 条在库批次。item 取下表键，qty 为数量（可零，除升外均须整数），
  expires_on 为最后有效日，耐用品填已核实的可用截止日。未列物资库存按零计。
- 两数组的 id 全局唯一，使用脱敏代号，须全匹配 `[A-Z][A-Z0-9_-]{0,31}`。

## 定额与边界

用 N 表示分配人数，D 表示保障天数。按全部分配人数计算，即使超载也不缩减需求。

|item|需求公式及单位|
|---|---|
|water_l|N × D × water_l_day 升（每人每日用水）|
|rations|N × D × rations_day 份（每人每日口粮），总量向上取整|
|blankets|N × blankets_each 条（每人配额），向上取整|
|tents|N ÷ people_per_tent 顶（每顶人数为整数），向上取整|
|toilets|N ÷ people_per_toilet 座（每座人数为整数），向上取整|
|fuel_l|D × fuel_l_hour × generator_hours_day 升（每小时耗油、每日运行小时数，后者至多 24）|

容量为（总面积 − 障碍 − 通道）÷ 对应人均面积，向下取整。
清空分钟数为行程 ÷ 速度 + N ÷（净宽 × 单位流量）。用交叉乘积判定，展示分钟数按 ROUND_HALF_UP 保留至多六位小数。
不模拟多路分流、集结延迟、动态灾情、车辆调度或逐日耗用。保障中途失效的批次整批剔除，可能高估缺口。

|比较|小于|等于|大于|
|---|---|---|---|
|分配人数与容量|通过|通过|CRITICAL OVERLOAD|
|清空耗时与提前量|通过|通过|CRITICAL OVERTIME|
|有效库存与需求|CRITICAL SHORTAGE|通过|通过|
|截止日与首日|WARNING EXPIRED|复核末日|复核末日|
|未过期截止日与末日|WARNING EARLY_EXPIRY|计入|计入|

## JSON 输出

数值均为普通十进制字符串，零统一为 "0"。Markdown 按风险、容量、路径、储备分节。

- title、policy、disclaimer 为标题、拟议标记和免责声明。as_of、through、days 为首日、末日和天数，norms 为同名定额对象。
- shelter 含 term、effective_m2（有效面积）、m2_per_person（选用定额）、effective_capacity（容量）、assigned_pop。
- routes 按输入顺序，每项含 id、hazard、travel_min、bottleneck_min、clearance_min、lead_min 和 late（是否超时，布尔）。
- supplies 以上表六个 item 为键，各含 required（需求）、usable（有效库存）、excluded（剔除量）、gap（需求减有效库存，最小为零）。
- alerts 为数组，无异常时为空。各项含 level、code（见边界表）、target（shelter、路线或批次 id、物资键）、message（中文说明）。

## 资源索引

- engine.py 提供离线命令行与内置演示。
- test_engine.py 提供边界、输入、文档示例及命令行回归测试。
