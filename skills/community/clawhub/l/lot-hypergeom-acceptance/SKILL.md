---
name: lot-hypergeom-acceptance
display_name: "有限批抽样验收风险反算"
version: "1.1.0"
description: "Find the smallest single-sample plan meeting both exact finite-lot risk caps."
description_zh: "按好批与坏批缺陷数反算最小样本量和接收数，可同时复核指定方案。"
---
# 有限批抽样验收风险反算

适用于已知批量、拟定两种质量水平后设计一次抽样方案或复核既有方案。
所有质量界点、上限与方案参数均为 **拟议 / PENDING_POLICY_PARAM**。
仅作抽样方案辅助测算，不构成最终验收或审计结论。

## 使用示例

在仓库根目录执行，第二条使用下方内容保存的 UTF-8 文件。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

```json
{
  "N": 4,
  "good": 1,
  "bad": 3,
  "producer_cap": "0.25",
  "buyer_cap": "0.25",
  "max_n": 3,
  "n": 1,
  "c": 0
}
```

示例首个可行方案与送检方案均为 n=1、c=0，两项风险均为 0.250000000000，退出 0。
内置演示限定搜索最多抽 10 件，无解。独立复核的 50 件方案两项风险达标。
演示会报告 CRITICAL / NO_PLAN，默认退出 0，加 `--strict-exit` 退出 2。

- `--demo` 与 `--input <path.json>` 必选其一。支持 UTF-8 BOM。
- `--format json|md` 默认 json，md 为中文报告。使用 `-h` 或 `--help` 查看帮助。
- `--max-steps <正整数>` 只接受 ASCII 数字，默认 10000。搜索和复核分别拥有这么多步递推预算。
- 正常输出退出 0。加 `--strict-exit` 后有 CRITICAL 退出 2。参数或输入无效、文件读取失败、数值处理失败或递推超预算时退出 1，错误写入标准错误流，不输出报告。

## JSON 输入

单个对象，每个字段仅可出现一次。只接受普通十进制 JSON 数或匹配 `-?[0-9]+(?:\.[0-9]+)?` 的完整字符串，计数须为整数值。负零归零。
数值和字符串都不接受科学记数法、非有限值。拒绝布尔值、未知字段（包括 ID 和备注）。
字段名和字符串值不得含空白及控制字符（含 C0、DEL、C1），即使使用 JSON 转义也会拒绝。允许 JSON 结构中的标准空白。

|字段|必填|边界与含义|
|---|---|---|
|N|是|有限批总件数，至少 1|
|good、bad|是|好批、坏批各自的缺陷件数，0 ≤ good < bad ≤ N|
|producer_cap、buyer_cap|是|好批拒收、坏批接收的风险上限，各在 [0,1]，以比例输入|
|max_n|否|搜索上限，1 至 N，默认 N|
|n、c|否|成对提供，独立复核 1 ≤ n ≤ N、0 ≤ c ≤ n，搜索上限不约束复核|

## 规则与边界

等概率不放回抽取 n 件，缺陷件数 i ≤ c 时接收。缺陷总数为 D 时，
接收概率 A(D) 为从 max(0,n−N+D) 到 min(c,n,D) 的
`C(D,i) × C(N−D,n−i) / C(N,n)` 之和，空和为零。

|判据|低于上限|等于上限|高于上限|
|---|---|---|---|
|生产方风险 1−A(good)|达标|达标|超限|
|买方风险 A(bad)|达标|达标|超限|

n 从 1 递增，按 c 从 0 递增的顺序取首个双达标方案。
递推累计组合数，每多抽一件，满足生产方的最小 c 只可能保持或加一。
更大的 c 无法降低买方风险。双零上限时由两批样本缺陷范围分离直接得到
首个 n=N−bad+good+1、c=good。允许全检时理论上必有解。
使用 Decimal 交叉相乘判定，显示采用 ROUND_HALF_UP。

每递推到下一样本量计一步。搜索在找到方案或到达 max_n 时结束，双零上限且首个方案在范围内时直接返回，不消耗递推预算。
复核独立递推 n 步。恰好用完预算可正常返回，仍需继续时退出 1，不将未完成的搜索标为 NO_PLAN。
例如可用 `--max-steps 20000` 调高预算。预算不限制 N 或 max_n 的位数。大数运算仍受可用内存、Decimal 实现和组合数位数影响，步数上限不能保证运行时间。
不适用于有放回、分层或多阶段抽样，不推断实际缺陷数。

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、拟议标记和辅助测算声明字符串。
- `parameters` 回显输入，补齐 max_n，计数为整数，风险上限为普通十进制字符串。
- `plan` 为首个可行方案，无解时为 null。`last_checked` 仅无解时给出最后检查的方案，否则为 null。
- `candidate` 为送检方案，未提供时为 null。三个方案对象均含整数 `n`、`c`，12 位小数字符串
  `producer_risk`、`buyer_risk` 及精确判定布尔值 `producer_ok`、`buyer_ok`。
- `alerts` 为数组，无告警时为空。每项含字符串 `level`（CRITICAL）、`code`、`message`。
  NO_PLAN 表示搜索无解，PRODUCER_RISK、BUYER_RISK 分别表示送检方案对应风险超限。

JSON 中所有计数均为不带引号的完整十进制整数，Markdown 也显示全部数字。输出不依赖 Python 的整数转字符串位数设置。
读取超长整数时，Python 调用方可用 `json.loads(text, parse_int=Decimal)` 避免默认整数解析位数限制。

## 资源索引

- `engine.py` 提供本地 CLI 和内置演示。
- `test_engine.py` 提供标准库单元测试、穷举校验和进程内命令行验证。引擎和测试均不启动子进程。
