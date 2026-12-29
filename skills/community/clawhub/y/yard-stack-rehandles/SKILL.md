---
name: yard-stack-rehandles
display_name: "堆场提箱倒箱次数模拟"
version: "1.0.0"
description: "Simulate ordered container retrievals, blocker relocations and extra lift charges by class."
description_zh: "按指定提箱顺序模拟倒箱，追踪无位阻塞并按箱类核算额外吊次费用。"
---
# 堆场提箱倒箱次数模拟

适用于复核提箱清单、估算倒箱成本和定位堆位不足。堆高上限及吊次单价均为拟议 / PENDING_POLICY_PARAM。
仅作辅助模拟，须人工复核，不构成最终审计结论或作业指令。

## 使用示例

Python 3.10+，仅用标准库。在技能目录运行以下命令。将下方 JSON 保存为 UTF-8 的 `input.json`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。
正常或仅警告返回 0。出现 CRITICAL 时仅在启用 `--strict-exit` 后返回 2，仍输出报告。
参数、文件或输入无效返回 1，错误写至标准错误。演示包含成功提箱及无位阻塞，严格模式返回 2。

```json
{
  "stacks": [
    {"id":"A","cap":3,"boxes":[{"id":"X","class":"普"},{"id":"Y","class":"冷"},{"id":"Z","class":"普"}]},
    {"id":"C","cap":1,"boxes":[]},
    {"id":"B","cap":"2.0","boxes":[]}
  ],
  "retrievals":["X","Z"],
  "lift_rates":{"普":"10.005","冷":20}
}
```

先将 Z 移至 B，再将 Y 移至 C，提取 X 后从 B 提取 Z。共 2 次，普箱 10.01 元，冷箱 20.00 元，合计 30.01 元。仅 C 留有 Y，退出码 0。

## 输入约定

所有字段必填，拒绝额外字段及重复键。标识为非空字符串，区分大小写，禁止首尾空白、C0、DEL、C1、Zl、Zp 和孤立代理码。
数值接受 JSON 数字或普通十进制字符串，整数和可选小数部分各 1 至 64 位 ASCII 数字。
允许前置负号但拒绝负值，负零归零。拒绝布尔和非有限数。cap 和单价均拒绝科学计数法，无论传入 JSON 数字还是字符串。

|字段|类型与约束|
|---|---|
|stacks|非空数组，每项含唯一堆号 id、正整数层数 cap、从底到顶的 boxes 数组（可空）|
|boxes 每项|对象，id 为全场唯一箱号，class 为箱类标识|
|retrievals|按执行顺序排列的非空箱号数组，禁止重复|
|lift_rates|非空对象，箱类标识映射至非负单价（元/次），须覆盖全部箱类|

## 规则与边界

|条件|处理|
|---|---|
|初始高度 > cap|输入无效|
|其他堆高度 = cap|跳过，不能再放|
|其他堆高度 < cap|每次选当前层数最少者，同高按堆号 Unicode 字典序升序，排除来源堆|
|目标已在顶层|直接提取，普通提箱不计费|
|目标上方有箱|逐个从顶层移走，每次按挡箱自身箱类记一次，立即更新位置|
|仍有挡箱且无可用堆|BLOCKED，保留已移箱位置和费用，目标留场，继续下一请求|
|目标不在场|NOT_FOUND，不移箱，继续下一请求|

按类汇总次数乘原始单价，以 ROUND_HALF_UP 舍入至分，再合计各类金额。
贪心模拟不保证全局最优，不考虑设备、作业时间、箱类混放限制或回搬。

## JSON 输出

|字段|内容|
|---|---|
|title、policy、disclaimer|标题、拟议参数说明、辅助工具声明字符串|
|alerts|数组，每项含 level（CRITICAL）、code（BLOCKED 或 NOT_FOUND）、target（箱号）、blocker（未能移动的顶箱号，缺箱时为 null）|
|steps|按请求排列，每项含 target、source（当前来源堆号，缺箱时为 null）、status（RETRIEVED 或对应告警码）、moves（实际倒箱数组）|
|moves 每项|box 挡箱号、kind 箱类、to 目的堆号，来源同所属步骤|
|by_class|按箱类升序排列，含零次类别，每项含 kind、rate 单价、lifts 次数、amount 金额|
|extra_lifts、total_cost|倒箱总次数、总费用（元）|
|final_stacks|堆号映射至从底到顶的剩余箱号数组|

次数、单价及金额均为字符串，次数为整数，单价去掉小数末尾零，金额固定两位小数。

## Markdown 输出（默认）

报告展示倒箱总次数和总费用、风险提示、分类费用、提箱及倒箱顺序和最终堆位。
标识中仅 ASCII 标点加反斜杠转义，全角标点原样保留，例如箱号 `箱（甲）`。

最终堆位按输入顺序逐堆标明剩余箱数。非空堆在箱数后按从底到顶的顺序列出箱号，以 ` → ` 分隔。空堆不列箱号。

|JSON 中的 final_stacks|Markdown 末行示例|
|---|---|
|`{"A":["空"]}`|`- A（剩余 1 箱）　空`|
|`{"A":[]}`|`- A（剩余 0 箱）`|

## 资源索引

- `engine.py` 提供命令行、输入校验、模拟和报告。
- `test_engine.py` 包含边界、文档示例及 CLI 回归测试。
