---
name: agile-sprint-capacity-audit
display_name: "敏捷研发 Sprint 速率稳定性、团队可用工时容量、范围蔓延与确定性发布预测审计器"
version: "1.0.0"
description: "Audit team hours, rolling velocity, added scope and deterministic release scenarios offline."
description_zh: "离线复核团队净工时、迭代速率波动、范围变更及保守发布承诺。"
---
# 敏捷迭代审计

适用于 Scrum 规划、复盘和按固定周期汇总的 Kanban 数据。仅辅助复核，不构成最终审计结论或交付保证。
演示数据均为模拟。所有策略阈值均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在本目录使用 Python 3.10+。将下列模拟输入保存为 input.json。

```json
{
  "start":"2026-04-01", "sprint_days":14, "workdays":10, "hours_per_day":8,
  "members":[
    {"id":"M1","pto_days":1,"holiday_days":1},
    {"id":"M2","pto_days":0,"holiday_days":1}
  ],
  "on_call_pct":10, "ceremony_pct":10, "focus_factor":0.75, "hours_per_pt":4,
  "committed_pts":20, "backlog_pts":60, "release_date":"2026-05-12",
  "history":[
    {"id":"S1","start":"2026-01-07","end":"2026-01-20","committed_pts":20,"added_pts":0,"completed_pts":20},
    {"id":"S2","start":"2026-01-21","end":"2026-02-03","committed_pts":20,"added_pts":3,"completed_pts":20},
    {"id":"S3","start":"2026-02-04","end":"2026-02-17","committed_pts":20,"added_pts":0,"completed_pts":20},
    {"id":"S4","start":"2026-02-18","end":"2026-03-03","committed_pts":20,"added_pts":0,"completed_pts":20},
    {"id":"S5","start":"2026-03-04","end":"2026-03-17","committed_pts":20,"added_pts":0,"completed_pts":20},
    {"id":"S6","start":"2026-03-18","end":"2026-03-31","committed_pts":20,"added_pts":0,"completed_pts":20}
  ]
}
```

```sh
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件得到 136 可用小时、81.6 净小时、20.4 点容量，三种情景均需 3 轮，恰好如期，无告警。
--demo 和 --input 路径必选其一。--format 可选 json（默认）或 md。-h / --help 显示帮助。
成功返回 0，输入或参数无效向标准错误写入提示并返回 1。指定 --strict-exit 且有 CRITICAL 时返回 2，仍输出报告。内置演示含 WARN 和 CRITICAL。

## 输入契约

UTF-8 JSON 对象，可含 BOM。示例所列字段全部必填，无扩展字段，不允许重复键。
数量使用非负普通十进制数或数字字符串，整数部分最多 10 位，最多 6 位小数，默认上限 1000000000。
拒绝布尔、非有限值、科学计数法（含 JSON 数值和数字字符串）和空白包装。日期为 YYYY-MM-DD，首尾均计入。
字段名和字符串值均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后解码得到的字符。
两个列表各最多 10000 项，id 为匿名代码，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`，各列表内部区分大小写且唯一。

|字段|含义与约束|
|---|---|
|start, release_date|本轮起点、承诺发布日，后者不得更早|
|sprint_days, workdays|每轮日历天数 1 至 366，休假前工作日数 1 至日历天数，均为整数|
|hours_per_day, hours_per_pt|每人每日工时大于 0 且至多 24，每点所需有效工时大于 0|
|members|至少一人，每项含 id、pto_days 及 holiday_days，分别为个人请假和公共假日，可含小数，须事先去重且合计不超过工作日|
|on_call_pct, ceremony_pct|值班及会议占比，以百分数输入，合计至多 100|
|focus_factor|历史专注系数，0 至 1，应用于扣除开销后的工时|
|committed_pts, backlog_pts|本轮承诺点数、起点尚余的全部发布积压点数，积压已含本轮相关任务|
|history|至少六轮已结束记录，含 id、start、end，按时间升序，起止有效，互不重叠，结束早于本轮起点|
|history 每轮点数|committed_pts 初始承诺须为正，added_pts 中途新增，completed_pts 总完成量不得超过前两者之和|

## 计算与边界

可用小时为各人剩余工作日之和乘每日工时。净小时为可用小时乘 (1 − 开销合计 / 100) 再乘专注系数。
容量为净小时除每点工时。人数由名单确定。每轮新增率为新增除初始承诺，结转率为 max(承诺 − 总完成, 0) 除承诺。
总完成含新增任务，因此结转只反映净缺口，无法识别原任务被替换的情况。

|判定（拟议 / PENDING_POLICY_PARAM）|结果|
|---|---|
|本轮承诺 ≤ 容量 × 1.15|无容量告警|
|本轮承诺 > 容量 × 1.15|CRITICAL OVERCOMMITTED|
|历史新增率 ≤ 15%|无范围告警|
|15% < 新增率 ≤ 20%|WARN SCOPE_CREEP|
|新增率 > 20%|CRITICAL SCOPE_CREEP|
|保守轮数超过可用完整轮数或无法完成|CRITICAL RELEASE_CONFLICT，恰好相等不报|

仅取最近 3 和 6 轮总完成点数计算算术均值、中位数、总体标准差（方差分母为窗口长度）和变异系数（标准差除均值）。
预测固定使用最近六轮。乐观为均值加标准差，预期为中位数，保守为均值减标准差，保留负值。
积压除正速率向上取整，按连续完整日历轮推算，完成日为起点加轮数乘日历天数再减一天。
零积压为零轮、起点完成。可用轮数按含首尾的天数除日历天数向下取整。
应使用周期和估点口径可比的数据。预测不模拟未来增员、范围变化或停工，不提供概率区间或关键路径。

## 输出契约

JSON 顶层及嵌套字段如下。除 headcount 为整数外，数量均为定点字符串，百分数以 100 为满值。
内部 Decimal 精度 100，判定先于展示舍入。展示按 ROUND_HALF_UP 保留至多六位小数，去尾零，负零归零。
Markdown 按风险、容量、速率、范围与发布预测分节。

|字段|内容|
|---|---|
|title, disclaimer, policy|标题、辅助工具声明、拟议策略标记，均为字符串|
|thresholds|capacity_multiplier、scope_warn_pct、scope_critical_pct|
|capacity|headcount、available_hours、net_hours、capacity_pts、committed_pts|
|history[]|id、completed_pts、added_pct、spillover_pct，保持输入顺序|
|rolling_3, rolling_6|各含 mean、median、sd、cv_pct，均值为零时 cv_pct 为 null|
|forecast|start、release_date、backlog_pts、available_sprints 及 optimistic、expected、conservative 三个对象|
|各情景|velocity、sprints、finish（日期字符串）。正积压且速率非正时后两项为 null，超日期范围仅 finish 为 null|
|alerts[]|level（WARN 或 CRITICAL）、code、message、sprint_id（整体风险为 null）、policy，无告警返回空数组|

## 资源索引

- engine.py 提供离线 CLI、模拟数据与报告。
- test_engine.py 通过标准库 unittest 在当前进程内调用 CLI，校验文档示例和退出码，无需创建子进程。在本目录运行 `python -X utf8 -B -m unittest test_engine`。
