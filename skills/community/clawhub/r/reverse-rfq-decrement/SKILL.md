---
name: reverse-rfq-decrement
display_name: "采购反向竞价轮次与降幅核验"
version: "1.0.0"
description: "Replay sealed reverse bidding rounds offline and check decrements, extensions, tie order and award variance."
description_zh: "从密封报价日志重建各轮领先者，复核最低降幅、同价顺序、延期及授标价差。"
---
# 采购反向竞价轮次与降幅核验

适用于单标的、统一币种、每方每轮一次密封报价的事后复盘。
所有规则和阈值均为拟议 / PENDING_POLICY_PARAM，须与采购文件核对。
仅作辅助核验，须经专业人员复核，不构成最终审计或授标意见。

## 使用示例

在本目录使用 Python 3.10+，仅依赖标准库。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

```json
{
  "opening_price": "1000.00", "min_decrement": 10, "window": 5, "extension": 10,
  "rounds": [
    {"id":"R1","open":0,"close":60,"closed_at":70,"bids":[
      {"id":"Q1","bidder":"A","at":55,"price":970},
      {"id":"Q2","bidder":"B","at":62,"price":970}
    ]},
    {"id":"R2","open":80,"close":140,"closed_at":140,"bids":[
      {"id":"Q3","bidder":"B","at":100,"price":960}
    ]}
  ],
  "award":{"bidder":"B","price":960}
}
```

示例首轮 `A` 同价先到，次轮 `B` 恰好降 10 元胜出，价差 "0.00"，退出 0。
若仅将 `award.bidder` 改为 `_B_`，价差仍为 "0.00"，但授标方与赢家 `B` 不同。
两种格式均报告 `INVALID_AWARD`，引用 `_B_`，严格模式退出 2。
内置演示另含降幅不足和错误授标，价差 "5.00"，严格模式退出 2。

- --demo 与 --input 路径必选其一，路径 - 读取标准输入。UTF-8，可含 BOM。
- --format 取 json（默认）或 md。-h / --help 显示帮助。
- 参数、文件或数据错误退出 1，错误写入标准错误。成功生成报告默认退出 0。
  --strict-exit 下存在 CRITICAL 退出 2，仅 WARNING 或无告警仍退出 0。

## 输入约定

对象字段均必填，拒绝多余字段和重复键。数值可用 JSON 数字或普通十进制字符串，
整数部分 1 至 24 位，小数部分最多 12 位，禁指数、非有限值、布尔和空白。
金额为正数（元），须精确到分。时间统一为非负整秒，允许尾随小数零，负零按零处理。
标识符区分大小写，仅限 1 至 64 位 ASCII 字母、数字、下划线和短横线。
标识符和数值字符串均禁止 C0、DEL 和 C1 控制字符，包括经 JSON 转义写入的字符。

|位置|字段与限制|
|---|---|
|根|opening_price 起始价，min_decrement 最低降价额，须小于起始价|
|根|window 末段窗口，extension 单次延长秒数，同时为零关闭，或均为正。窗口不超过每轮计划时长|
|根|rounds 非空轮次数组，award 为 null（尚未授标）或含 bidder、price 的对象|
|rounds[]|id 轮号，open 开轮，close 计划截止，closed_at 记录关轮，后两者均晚于开轮。bids 提交数组可空|
|bids[]|id 提交号，与全部轮号和提交号全局互异。bidder 报价方，轮内唯一。at 提交秒，轮内非递减。price 报价|

## 拟议规则与边界

以轮号归属分组，后轮开轮须严格晚于前轮记录关轮和重建截止。每轮固定基准，
首轮用起始价，此后用上轮领先价，无领先者仍用起始价。仅关轮后确定领先者。

|条件（按顺序判定）|处理|
|---|---|
|at < open 或 at > 当前截止|EARLY 或 LATE，排除。开轮和截止当秒均可报|
|基准减报价 < min_decrement|DECREMENT，排除。等于或大于均达标|
|有效且启用延期，剩余秒数 ≤ window|当前截止加 extension，可连续触发，无次数上限。超过窗口不延|
|有效报价多笔|低价优先，同价取较早 at，同秒按数组先后。无有效新报价沿用原领先者|
|closed_at 与重建截止不等|CLOSE_CONFLICT，仍以重建截止计算，不推断缺失报价|
|最终无领先者|NO_WINNER。若仍有授标，同时触发 INVALID_AWARD|
|授标方或价格与赢家不一致|INVALID_AWARD，包括同价错授、低价错授|

引擎假定输入涵盖完整提交尝试，无法验证原始时间戳、同秒顺序、密封性、资质或撤回记录。

## JSON 输出

金额为两位小数字符串，时间为整数字符串。采用 Decimal 和 ROUND_HALF_UP。

- title 标题，policy 拟议标记，disclaimer 复核提示，parameters 含 opening_price、min_decrement、window、extension。
- rounds[] 含 id、open、close、closed_at、expected_close（应截止）、base（基准）、
  ceiling（基准减最低降幅，非正时无可接受正报价）、bids、leader（关轮领先者）。
- 输出 bids[] 含 id、bidder、at、price、decrement（基准减报价）、reason（排除码或 null）、
  extended（是否触发延期）、end（处理本笔后的截止）。
- winner 最终赢家，与 leader 均为 null 或含 id、bidder、at、price 的提交对象。
- award 原授标（金额规范化），award_valid 表示是否匹配赢家，未授标为 null。
  price_difference 为授标价减赢家价，任一缺失为 null。
- alerts[] 含 level、code、ref。EARLY、LATE、DECREMENT 为 WARNING，引用提交号。
  NO_WINNER 为 WARNING，引用 null。CLOSE_CONFLICT、INVALID_AWARD 为 CRITICAL，分别引用轮号、授标方。

## Markdown 输出

授标核验、轮次标题、关轮领先者、报价表和风险提示中的标识符均用行内代码表示，
保留原始大小写、下划线和短横线。`NO_WINNER` 无引用，提示中省略标识符。

## 资源索引

- engine.py 离线命令行引擎
- test_engine.py 标准库单元及命令行测试
