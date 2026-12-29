---
name: external-merge-temp-io
display_name: "数据库外排序临时读写量测算"
version: "1.0.0"
description: "Estimate temporary bytes read and written by external merge sort and check each job against its quota."
description_zh: "根据数据页、缓冲页、页大小推算外排序各层临时读写字节并检查配额。"
---
# 数据库外排序临时读写量测算

用于数据库排序容量规划、缓冲页方案对比和临时 I/O 配额复核。配额均为**拟议 / PENDING_POLICY_PARAM**。
仅作容量规划辅助工具，不构成最终审计结论。

## 使用示例

使用 Python 3.10+，在技能目录执行。将以下内容保存为 `input.json`。

```json
{"N": 13, "B": 4, "page_bytes": 4096, "io_quota_bytes": "212992"}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例输入产生 4 段，依次归并为 2 组和 1 组。初始写入 53248 字节，第一层含单段复制，读写各 53248 字节，第二层仅读 53248 字节。合计 212992 字节，恰好用完配额，返回 OK。
演示含缓冲区内排序和超配额任务，严格模式返回 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`-h` 或 `--help` 显示帮助。
有效输入默认退出 0。加 `--strict-exit` 后，任一 CRITICAL 返回 2，其余返回 0。参数或输入无效时向标准错误输出错误并退出 1，整批不出报告。

## 输入

UTF-8 JSON（可带 BOM）。顶层为单任务对象，或仅含 `jobs` 的对象，值为非空任务数组。拒绝重复键和额外字段。

|任务字段|约束|
|---|---|
|id|单任务可省略，默认 single。批量必填且区分大小写、不可重复。限 1 至 64 个 ASCII 字母、数字或连字符|
|N|数据页数，≥ 0|
|B|缓冲页数，≥ 3|
|page_bytes|每页字节数，≥ 1|
|io_quota_bytes|该任务临时读写合计配额，字节，≥ 0|

四个数值必填，接受 JSON 数或普通十进制字符串，必须为整数值。数值字符串限可选负号、至少一位 ASCII 数字及可选小数部分（小数点后至少一位数字），不能含空白。负零按零处理。拒绝布尔值、非有限数，以及 JSON 数或数值字符串中的科学计数法（`e` 或 `E`）。字段名和字符串值均不得含 C0、DEL 或 C1 控制字符（U+0000–U+001F、U+007F–U+009F），转义后也拒绝。

## 计算与边界

全程 Decimal，ROUND_HALF_UP，整除有余数时商加一，不对非整数输入取整。按任务的整数位数设置精度，并在需要时提高局部指数上限。可处理的规模受 Python Decimal 实现和可用内存限制。

|条件|处理|
|---|---|
|N < B 或 N = B|初始段数 ceil(N/B)，空数据为 0 段。校验页大小但跳过 N × page_bytes，归并 0 层，临时读写均为 0，余额等于配额，判定 OK|
|N > B|生成 ceil(N/B) 段，初始写 N × page_bytes 字节|
|输入段数 R > 1|每层产生 ceil(R/(B−1)) 组，作为下层段数。余 1 段也复制|
|剩 1 组|末层流式输出，临时写为 0|
|总量 < 配额或 = 配额|OK|
|总量 > 配额|CRITICAL|

各层都读全量，中间层写全量。归并层数 L 不含初始分段，临时读写合计为 2 × N × page_bytes × L。
不计原表读取和最终输出，忽略压缩、缓存命中、并发及元数据开销。结果表示累计流量，不能推断峰值占用或实际耗时。

## 输出

JSON 顶层含 `title`、`policy`（配额标记）、`disclaimer`、`status`（任一任务超额即 CRITICAL，否则 OK）和按输入顺序排列的 `jobs` 数组。
所有数值均输出为无小数尾数的十进制整数字符串。每项含全部五个任务字段及下列字段。

|字段|含义|
|---|---|
|initial_runs, initial_write_bytes|初始段数、初始临时写字节|
|fan_in, merge_levels|最大归并路数 B−1、层数|
|passes|按层排列的数组，无归并时为空|
|temp_read_bytes, temp_write_bytes|临时读、写总字节，写含初始分段|
|temp_io_bytes, remaining_bytes|读写合计、配额减合计，负值表示超额|
|status|任务判定 OK 或 CRITICAL|

每层含 `level`（从 1 开始）、`input_runs`（输入段数）、`groups`（输出组数）、`singleton_copy`（是否复制单段，布尔值）、`read_bytes` 和 `write_bytes`（该层临时读、写字节）。
Markdown 展示中文汇总及逐层明细。

## 资源索引

- `engine.py` 提供命令行、演示、测算和报告。
- `test_engine.py` 覆盖百万位页大小、归并与配额边界、输入校验、文档示例和命令行。测试在进程内模拟输入文件，无需创建临时目录或启动子进程。
