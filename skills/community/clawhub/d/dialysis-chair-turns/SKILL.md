---
name: dialysis-chair-turns
display_name: "透析椅消毒周转占用核算"
version: "1.0.0"
description: "Merge chair occupancy through cleanup, flag conflicts and count complete extra cycles."
description_zh: "按椅核算清洁结束时间、占用冲突与开放空档内可增场数。"
---
# 透析椅消毒周转占用核算

适用于排班复核、消毒周转冲突检查和余量测算。所有排班参数均为**拟议 / PENDING_POLICY_PARAM**。
仅作排班辅助，须人工复核，不构成最终审计结论。工具不判断消毒效果、临床适宜性或人员可用性。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。将下方 JSON 保存为 input.json。

```json
{
  "session_minutes": "240",
  "cleaning_minutes": 30,
  "chairs": [
    {
      "chair_id": "A",
      "windows": [{"start": 480, "end": 1290}],
      "sessions": [
        {"session_id": "S1", "start": 480, "end": 720},
        {"session_id": "S2", "start": 735, "end": 975}
      ]
    }
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例中 S1 至 750 才释放，S2 提前 15 分钟开始，触发 CHAIR_OVERLAP。
合并占用 [480,1005)，空档 [1005,1290) 可增 1 场。严格模式返回 2。
内置演示另含椅 B 的正常衔接、越窗预警和 1 个可增场次，合计 2 场。

--demo 与 --input 必选其一。--input 接受 UTF-8 JSON 文件路径或 -（标准输入），允许 BOM。
--format 选 json 或 md，默认 md。-h 或 --help 查看帮助。
有效输入默认返回 0。加 --strict-exit 后有 CRITICAL 返回 2，无告警或仅 WARNING 返回 0。
无效参数、文件或数据返回 1，错误写入标准错误，无核算报告。

## 输入结构

各层字段全部必填，拒绝多余或重复字段。时间统一为同一原点起算的非负分钟，跨日须累计。
分钟接受 JSON 数字或十进制字符串，整数部分 1 至 18 位 ASCII 数字，可带 1 至 6 位小数。
负零归零，拒绝布尔值、负数、非有限值及带空白的分钟字符串。数字和字符串均不接受科学计数法。
ID 为 1 至 64 位 Unicode 字母或数字、下划线、短横线或点，区分大小写。请仅用脱敏代号。
ID 和分钟字符串均拒绝 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后的这些字符。

|层级|字段与约束|
|---|---|
|根对象|session_minutes 拟增单场时长，须大于零。cleaning_minutes 每场统一清洁时长，可为零。chairs 为 1 至 1000 个椅对象|
|椅对象|chair_id 全局唯一。windows 为 1 至 1000 个开放区间。sessions 为 0 至 1000 个已有场次|
|开放区间|start 开始，end 结束|
|已有场次|session_id 在所有场次中唯一，start 开始，end 治疗结束，尚未含清洁|

## 确定性规则与边界

按椅独立计算，区间左闭右开，输入数组可乱序。已有场次采用实际起止时长。
同椅按开始、结束、场次 ID 依次升序检查冲突，ID 按 Unicode 码点排序，冲突先场也按此顺序列出。
分别合并重叠或相接的开放区间和占用区间。
占用保留窗外部分。仅在开放并集内扣除占用，逐空档计数后相加。

|条件|结果|
|---|---|
|end < start 或 end = start|分别报 REVERSED_INTERVAL 或 EMPTY_INTERVAL，返回 1|
|end > start|有效，场次释放时间为 end 加清洁时长|
|同椅后场开始 < 先场释放|CRITICAL CHAIR_OVERLAP，列出仍在占用的全部先场|
|后场开始 = 或 > 先场释放|该对无冲突|
|含清洁的场次未完整落入合并后的开放窗口|WARNING OUTSIDE_WINDOW，仍参与核算|
|空档小于、等于、大于一个完整周期|分别为 0、1、空档长度整除周期，余量不跨空档拼接|

## 报告输出

默认 Markdown 在椅标题、复核提示和场次表中以行内代码逐个展示 ID，保留 `A` 和 `__A__` 等代号的区别。
命令行在核验全部输入后逐条展开冲突先场，分块写出 JSON 或逐行写出 Markdown。
每椅 1000 场完全重叠时，999 条重叠提示共列出 499500 个先场引用，不截断。输出量随冲突对数增长。

### JSON 字段

所有分钟和场数均为普通十进制字符串，分钟按 ROUND_HALF_UP 保留至多六位小数，去尾零。
完整周期为拟增单场时长加清洁时长。场数用精确 Decimal 整除，无四舍五入进位。

|层级|字段|
|---|---|
|根对象|policy 参数标记，disclaimer 辅助声明，session_minutes、cleaning_minutes、cycle_minutes 为时长，total_slots 为可增总场数，chairs 和 alerts 为数组|
|chairs 元素|chair_id，windows 合并开放数组，sessions 已有场次数组，occupied 合并占用数组，gaps 空档数组，slots 本椅可增场数|
|windows、occupied 元素|start、end|
|sessions 元素|session_id、start、end、release（清洁结束）|
|gaps 元素|start、end、slots（本空档可增场数）|
|alerts 元素|level、code 见边界表，chair_id、session_id 定位场次，conflicts_with 为冲突先场 ID 数组，越窗时为空|

## 资源索引

- engine.py 提供命令行、内置演示和中英文标识的核算结果。
- test_engine.py 使用标准库 unittest 在同一进程内测试边界、脚本入口及两种报告格式。
