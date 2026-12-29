---
name: cache-stack-distance
display_name: "缓存复用距离命中曲线测算"
version: "1.0.0"
description: "Estimate fully associative LRU hits and avoided bytes from ordered references and uniform object sizes."
description_zh: "按访问顺序标注冷访问，计算复用距离，对比不同容量下的命中率和避免读取字节数。"
---
# 缓存复用距离命中曲线测算

适用于等大对象缓存选型、访问轨迹复核。容量参数均为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，须人工复核，不构成最终审计结论。

## 使用示例

在技能目录运行 Python 3.10+，仅需标准库。将下列 UTF-8 JSON 保存为 input.json，可带 UTF-8 BOM。

```json
{
  "references": ["A", "B", "B", "A", "C", "A"],
  "object_bytes": "4.00",
  "capacities": [0, 4, 7, 8]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例距离依次为冷、冷、0、1、冷、1。四档容量命中 0、1、1、3 次，
避免读取 0、4、4、12 字节。最后一档命中率 50.00%。

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 json。
有效输入默认返回 0。加 `--strict-exit` 后任一 CRITICAL 返回 2，正常或仅警告返回 0。
演示含正常与零对象大小两个场景，严格模式返回 2。参数或输入错误写入 stderr 并返回 1。

## 输入

单场景只含以下三个必填字段。批量输入顶层只含 cases 非空数组，每项使用相同三个字段并必须增加唯一字符串 id。各场景从空缓存独立开始。

|字段|约束|
|---|---|
|references|按时间先后排列的非空对象 ID 字符串数组，重复表示复用|
|object_bytes|统一对象字节数|
|capacities|严格递增的非空容量数组，单位字节，禁止重复|

对象大小和容量均接受值为非负整数的 JSON 数字或十进制字符串，可带全零小数部分，负零归零。容量按归一化后的数值比较。
字符串须完整匹配 `-?[0-9]+(?:\.[0-9]+)?`，允许前导零。数字和字符串均禁止科学计数法（e 或 E）及非有限值。禁止布尔值、重复键和多余字段。
对象 ID 和场景 id 区分大小写，禁止空串、首尾空白、C0（U+0000 至 U+001F）、DEL 和 C1（U+007F 至 U+009F）、孤立代理码、行和段分隔符。JSON 转义解码后同样检查。请使用脱敏标识。

字节数以 Decimal 精确计算。每个场景按对象大小、最大容量和引用次数的位数设置精度，局部指数上限为 `decimal.MAX_EMAX`。整槽数和避免读取字节数可超过 100 万位，实际规模受 Python 的 Decimal 实现和可用内存限制。

## 判定边界

设 S 为容量整除对象字节数，d 为同一对象相邻两次访问之间的不同对象数。

|条件|处理|
|---|---|
|对象大小为 0|CRITICAL，保留轨迹，曲线为空|
|首次出现|冷访问，必未命中|
|d < S|命中一次，避免读取一个对象|
|d = S 或 d > S|未命中，零槽时连续复用也未命中|

假设全相联 LRU，每次未命中均尝试装入，忽略元数据、过期、预取、写回和并发。每档容量独立统计，不能跨档累加。实际节省量需结合业务验证。

## JSON 输出

顶层含 title、policy、disclaimer 三个字符串及 cases 场景数组，按输入顺序排列。
所有数值均为十进制字符串，整数不带小数，百分数按 ROUND_HALF_UP 保留两位。

|位置|字段及含义|
|---|---|
|cases[]|id（单场景为 default）、object_bytes、reference_count 总访问数、cold_count 冷访问数、trace、curve、alerts 三个数组|
|trace[]|object_id、cold 布尔值、distance 复用距离（冷访问为 null），与引用逐项对应|
|curve[]|capacity_bytes、slots 整槽数、hits、misses、hit_rate_pct（命中数占全部访问的百分数）、avoided_bytes（命中数乘对象大小）|
|alerts[]|level 为 CRITICAL、code 为 ZERO_OBJECT_BYTES、message 为中文说明。正常时数组为空|

## 资源索引

- `engine.py` 提供命令行、测算和中文报告。
- `test_engine.py` 覆盖边界、输入校验和 CLI。测试在进程内使用内存输入，无需创建临时文件或启动子进程。只读目录可运行 `python -B -X utf8 -m unittest -v test_engine`。
