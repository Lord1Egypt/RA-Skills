---
name: queue-loss-erlangb
display_name: "无等待线路阻塞容量测算"
version: "1.0.0"
description: "Find the first feasible trunk count and expected loss rate for a no-wait Erlang B system."
description_zh: "按到达率、平均占用时长、阻塞目标及线路上限，测算最少线路数和单位时间预计损失到达量。"
---
# 无等待线路阻塞容量测算

适用于稳态、泊松到达、各次占用时长独立同分布、每次占用一条线路、全忙即损失的场景。
不模拟排队、重拨、突发流量或多线路占用。仅作容量规划辅助工具，不作为最终审计结论或服务承诺。
阻塞目标与线路上限均为 **拟议 / PENDING_POLICY_PARAM**，由使用者提供并核实。

## 使用示例

在仓库根目录运行，`--demo` 和 `--input` 二选一。`--format` 可选 `json`（默认）或 `md`。
`--strict-exit` 使含 CRITICAL 的报告返回 2，其他有效报告返回 0。不启用时有效报告均返回 0。
参数或输入错误返回 1，错误写入标准错误流。`-h` 或 `--help` 显示帮助。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

前两条使用同一组达标和不可达场景，分别返回 2 和 0。第三条使用以下 UTF-8 文件 `input.json`，返回 0。

```json
{
  "scenarios": [
    {"id":"A", "arrival_rate":4, "mean_hold":"0.25", "blocking_target":"0.2", "trunk_cap":3}
  ]
}
```

以小时为单位，每小时到达 4 次，平均占用 0.25 小时。话务量为 1，一条线路的阻塞率为 0.5，
两条线路时恰好为 0.2，首次达标，预计每小时损失 0.8 次。

## 输入约定

根对象只有 `scenarios` 数组，含 1 至 32 个对象。下表字段全部必填，拒绝重复键和额外字段。

|字段|取值|
|---|---|
|id|区分大小写的唯一字符串，1 至 48 个 ASCII 字母、数字、下划线或连字符|
|arrival_rate|每单位时间到达次数，非负|
|mean_hold|平均占用时长，非负，与到达率使用同一时间单位，输入前自行换算|
|blocking_target|阻塞概率上限，闭区间 [0,1]，按比例填写|
|trunk_cap|线路数上限，整数 1 至 4096，允许整数值的小数写法|

数值接受 JSON 数字或普通十进制字符串，整数部分 1 至 12 位 ASCII 数字，可带小数点和 1 至 12 位小数。
负零归零。拒绝布尔值、空白包裹、正号、指数、非有限数及控制字符。规模限制为计算边界。

## 计算与边界

话务量 A = arrival_rate × mean_hold。以 B(0) = 1 初始化，从 k = 1 递推到上限，
B(k) = A × B(k−1) / (k + A × B(k−1))。用十进制分子分母交叉相乘判定，分母始终为正。

|条件|结果|
|---|---|
|B(k) 大于目标，未到上限|继续增加线路|
|B(k) 等于或小于目标|立即返回首个达标 k，包括上限本身|
|到达上限仍大于目标|CRITICAL，按上限估算损失|
|话务量为零或目标为 1|1 条即达标|
|正话务量且目标为零|有限上限内不可达|
|概率越界或输入不合法|整批拒绝|

## JSON 输出

根对象中的 `title`、`policy`、`disclaimer` 分别为标题、拟议参数标记和辅助工具声明字符串。
`results` 按输入顺序返回对象数组，每项包含以下字段。

|字段|含义|
|---|---|
|id, arrival_rate, mean_hold, blocking_target, trunk_cap|回显输入，线路上限为整数，其余为字符串|
|traffic|精确话务量字符串，单位 Erlang|
|required_trunks|最少达标线路数，整数，不可达时为 null|
|evaluated_trunks|计算损失使用的线路数，整数，取最少达标数或不可达时的上限|
|blocking_probability|该线路数下的阻塞概率字符串|
|lost_arrivals|到达率乘以未舍入阻塞概率，单位时间预计损失次数字符串|
|status|字符串 PASS（达标）或 CRITICAL（上限内不可达）|

阻塞概率与损失分别用 ROUND_HALF_UP 舍入至 12 位小数。十进制字符串省略小数末尾的零。
显示为零可能源于舍入，判定以未舍入值为准。Markdown 展示同一结果。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI 和脱敏演示。
- `test_engine.py` 覆盖输入、递推、边界、文档示例与退出码。
