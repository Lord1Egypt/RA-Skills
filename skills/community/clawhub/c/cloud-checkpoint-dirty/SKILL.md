---
name: cloud-checkpoint-dirty
display_name: "虚机热迁移脏页收敛测算"
version: "1.0.0"
description: "Estimate pre-copy rounds, total bytes and final pause under constant transfer and dirtying rates."
description_zh: "按固定带宽和脏页生成速率测算热迁移流量、最终暂停和收敛停滞风险。"
---
# 虚机热迁移脏页收敛测算

用于迁移窗口评估和多组带宽方案比较。停机预算与预拷贝轮次上限均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助测算，不构成最终审计结论或迁移保证。假定速率恒定，忽略压缩、重传、切换开销和页粒度。

## 使用示例

在技能目录执行，第三条命令读取下方示例保存的 UTF-8 文件。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

```json
{
  "scenarios": [
    {"id":"vm-a","memory_bytes":8000,"transfer_bps":1000,"dirty_bps":"500","stop_budget_s":"1.0","round_cap":3}
  ]
}
```

示例依次预拷贝 8000、4000、2000 字节，停机复制 1000 字节。合计 15000 字节，暂停 1 秒，结果为 FIT，退出 0。

必选且互斥的来源为 `--demo` 和 `--input <path.json>`。可选 `--format json|md` 默认 md。
有效输入默认退出 0。加 `--strict-exit` 后任一 CRITICAL 退出 2（含演示），其余退出 0。无效输入或参数退出 1，错误写入 stderr。

## 输入 JSON

根对象仅含 `scenarios` 数组，1 至 100 个场景。各场景仅含下表全部字段。拒绝重复键。
数值接受 JSON 数字或同形字符串，遵循 JSON 普通十进制写法，整数部分最多 24 位，小数最多 12 位。
拒绝指数、非有限数、布尔值和空白包围的数字字符串。负零归零，整数允许小数部分全零。

|字段|含义与范围|
|---|---|
|id|区分大小写的唯一脱敏标识，1 至 64 个 ASCII 字母、数字、下划线或短横线|
|memory_bytes|内存 M，正整数字节|
|transfer_bps|有效传输速率 B，正数，字节/秒|
|dirty_bps|脏页生成速率 D，非负，字节/秒|
|stop_budget_s|停机预算，非负秒数|
|round_cap|预拷贝轮次上限，整数 0 至 256，256 为计算规模限制|

## 计算与边界

初始剩余 R=M。每轮开始前比较暂停 R/B 和预算。若超预算且尚有轮次，累计 R 字节预拷贝量，
本轮耗时 t=R/B 秒，更新 R=min(M,D×t)。以共同分母保留精确比较，最后再加一次 R 作为停机复制量。
停机期间不再产生脏页。最终暂停为 R/B，停机复制不占预拷贝轮次。

|条件|结果|
|---|---|
|暂停小于或等于预算，包括初始或最后一轮恰好达标|OK / FIT|
|暂停大于预算且还有轮次|继续预拷贝，D=0 时一次清空|
|用尽轮次仍超预算，实际预拷贝过且 D≥B|CRITICAL / STALLED，按完整上限累计传输|
|用尽轮次仍超预算，D<B 或上限为 0|CRITICAL / CAP|

## 输出 JSON

根对象含 `policy`（拟议标记字符串）、`disclaimer`（辅助测算声明字符串）、`results`（输入顺序的场景结果数组）。
结果中的十进制字符串按 ROUND_HALF_UP 保留最多 12 位小数，去掉末尾小数零。显示值可能掩盖微小超限，判定使用舍入前的值。

|结果字段|类型及含义|
|---|---|
|id|原标识字符串|
|stop_budget_s|十进制字符串，停机预算秒数|
|round_cap、rounds|整数，预拷贝上限与实际轮数|
|remaining_bytes|十进制字符串，停机复制字节数|
|total_transferred_bytes|十进制字符串，含停机复制的总字节数|
|final_pause_s|十进制字符串，最终暂停秒数|
|stalled|布尔值，实际预拷贝过且 D≥B 时为真|
|reason|字符串 FIT、CAP 或 STALLED|
|level|字符串 OK 或 CRITICAL|

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库命令行引擎和中文 Markdown 报告。
- `test_engine.py` 提供边界和命令行回归测试，在技能目录运行 `python -X utf8 -m unittest discover -v`。
