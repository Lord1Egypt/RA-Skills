---
name: ai-beam-search-budget
display_name: "束搜索候选扩展计算量核算"
version: "1.0.0"
description: "Replay ranked beam expansions and reconcile scored logits with retained candidates."
description_zh: "按排名重放束搜索，核对活跃父节点、终止返回、保留量与拟议计分预算。"
---
# 束搜索候选扩展计算量核算

适用于推理轨迹复核和容量估算。所有策略参数均为拟议 / PENDING_POLICY_PARAM。
仅供辅助核算，不构成最终审计结论。不验证模型分数、真实排名、耗时或硬件开销。

## 使用示例

在本目录使用 Python 3.10+，将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

--demo 与 --input 二选一。--format 可选 json（默认）或 md。
正常和仅 WARNING 返回 0，CRITICAL 在 --strict-exit 下返回 2，否则返回 0。
参数、文件或数据无效时向标准错误输出诊断并返回 1。

```json
{
  "beam_width": 2,
  "vocab_size": 3,
  "requested_returns": 2,
  "logit_budget": 9,
  "steps": [
    {"step": 1, "candidates": [
      {"rank": 1, "id": "A", "parent": "ROOT", "terminal": false},
      {"rank": 2, "id": "B", "parent": "ROOT", "terminal": false}
    ]},
    {"step": 2, "candidates": [
      {"rank": 1, "id": "C", "parent": "B", "terminal": true},
      {"rank": 2, "id": "D", "parent": "A", "terminal": true}
    ]}
  ]
}
```

示例返回 C、D，QUOTA，累计计分 9，保留 4，丢弃 5，退出 0。
内置演示累计计分 96000，超过拟议预算 90000，严格模式退出 2。

## 输入约定

UTF-8 JSON 对象。仅 logit_budget 可省略，拒绝未知字段和重复键。
计数接受普通十进制数或字符串，整数与小数部分各最多 64 位，小数部分只能为零。
不接受指数、布尔值和非有限数，负零归零。

|字段|约束|
|---|---|
|beam_width / vocab_size|正整数，束宽 / 每个父节点的词表大小|
|requested_returns|正整数，本技能采用不超过束宽的返回配额|
|logit_budget|非负整数，拟议累计 logits 上限，省略时不比较|
|steps|非空数组，每项含 step 和 candidates|
|step / rank|步骤序号 / 步内全局排名，各按数组顺序从 1 连续递增|
|candidates|非空数组，每项含 rank、id、parent、terminal|
|id / parent|区分大小写的非空字符串，无首尾空白、控制符、代理码位或行段分隔符。id 全局唯一且不得为 ROOT|
|terminal|JSON 布尔值，true 表示终止|

## 规则与边界

初始唯一父节点为 ROOT。每步先对所有活跃父节点计分，每个父节点最多列出 vocab_size 项。
按排名扫描，终止项直接返回，不占下一束位置，非终止项依次填入下一束。
下一步 parent 必须来自上一束保留的活跃 ID。同一步未扫描的尾项仍校验排名、父节点、字段和唯一性。

|条件|处理|
|---|---|
|下一束未满且未达配额|必须列完所有计分项，否则排名不完整，退出 1|
|下一束恰满|停止扫描，后续排名可省略，尾项不返回|
|累计返回达到配额|QUOTA，立即停止，清空本步暂选活跃项|
|未达配额且无活跃项|EXHAUSTED，CRITICAL / RETURN_SHORTFALL|
|以上两种停止后仍有步骤|拒绝，退出 1|
|记录结束仍有活跃项且未达配额|TRACE_END，WARNING / TRACE_END|
|累计计分小于或等于预算|无预算告警|
|累计计分大于预算|CRITICAL / OVER_BUDGET，可与其他告警并存|

## JSON 输出

计数均为十进制整数字符串，Decimal 按 ROUND_HALF_UP 输出。

- title、policy、disclaimer 分别为标题、拟议标记、辅助声明。
- beam_width、vocab_size、requested_returns、logit_budget 回显参数，未设预算为 null。
- stop 为上表停止原因，returned_ids 为按顺序累计返回的 ID 数组。
- steps 每项含 step、parents（活跃父节点数）、returned_ids（本步新增）、next_live_ids（下一束）及下列五项。
- totals 逐项累加 scored（父节点数乘词表大小）、ranked（列出数）、scanned（实际扫描数）、
  retained（本步新增返回数加下一束大小）、discarded（scored 减 retained）。
  保留量按步累计，同一路径跨步分别计数。丢弃量含未列出项和停止时撤销的暂选项。
- alerts 为告警数组，每项含 level、code、message，无告警时为空数组。

## 资源索引

- engine.py 提供命令行、演示、轨迹核算与中文报告。
- test_engine.py 提供边界、文档示例及命令行回归测试。
