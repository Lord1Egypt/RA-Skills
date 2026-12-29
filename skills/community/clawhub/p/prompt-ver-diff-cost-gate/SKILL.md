---
name: prompt-ver-diff-cost-gate
display_name: "大模型提示词模板版本差异、变量注入防转义安全与 Token 成本回归 CI 门禁器"
version: "1.0.0"
description: "Offline PR checks for prompt contracts, input boundaries and monthly token cost changes."
description_zh: "依据共享变量契约和外部计数，对比两个提示词版本，检查输入隔离并按拟议上限判断是否阻断。"
---
# 提示词版本门禁

适用于模板变更的 PR 审查。仅为静态审查辅助工具，不构成最终审计。
使用 Python 3.10+ 标准库。引擎与单元测试均不联网、不启动子进程。在本目录运行。

## 使用示例

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input prompt.json --format json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一，PATH 为 UTF-8 JSON 文件，支持 BOM，`-` 读取标准输入。
`--format json|md` 默认 json，`-h` 或 `--help` 显示帮助。
输入或参数错误写入标准错误并返回 1。报告正常生成时默认返回 0。
加 `--strict-exit` 后有 CRITICAL 返回 2，其余返回 0。演示含严重问题和警告。

以下为 prompt.json 示例，两项恰好达到拟议上限，预期 PASS、无告警，月费从 500 元增至 550 元。

```json
{
  "baseline": {"id":"v1","lines":["按 {style} 摘要","<user_input>{{query}}</user_input>"],"tokens":100},
  "candidate": {"id":"v2","lines":["按 {style} 分段摘要","<user_input>","{query}","</user_input>"],"tokens":"110.00"},
  "variables": [
    {"name":"style","required":true,"untrusted":false},
    {"name":"query","required":true,"untrusted":true,"wrapper":"user_input"}
  ],
  "monthly_requests":1000000,
  "price_per_million":"5",
  "policy":{"max_growth_pct":"10","max_monthly_delta":"50"}
}
```

## 输入约定

除标明可选的字段外均必填。拒绝重复键及未知字段。字符串中禁止 C0、DEL、C1（U+0000 至 U+001F、U+007F 至 U+009F）、
U+2028、U+2029 和孤立代理码点，包括 JSON 解码后出现的这些字符。
数值可用普通十进制 JSON 数或字符串，非负，最多 24 位整数、12 位小数。
数值字符串须完整匹配 `-?[0-9]{1,24}(?:\.[0-9]{1,12})?`，JSON 数还须遵循 JSON 语法。
两种形式均拒绝科学计数法。拒绝布尔数值、非有限数或带空白的数值字符串。
负零按零处理。正整数按数值判定，允许小数部分全为零。

|字段|约束|
|---|---|
|baseline、candidate|各含 id、lines、tokens。id 为 1 至 64 个 ASCII 字母、数字、下划线、点或短横线，两版不同|
|lines|字符串数组，每元素一行，最多 4000 行、共 20 万字符，至少一行有非空白文字|
|tokens|同一分词器、同一代表性输入下的每次提示 Token 正整数，由调用方测量|
|variables|两版共享的声明数组，可空。name 唯一，匹配 `[A-Za-z_][A-Za-z_0-9]*`。required 和 untrusted 为布尔值|
|wrapper|变量可选隔离标签名，默认 user_input，匹配 `[A-Za-z_][A-Za-z_0-9.-]*`，仅对不可信变量生效|
|monthly_requests、price_per_million|月请求正整数、每百万输入 Token 元价，可为零价|
|policy|可选对象，两个字段均可省略。拟议 / PENDING_POLICY_PARAM 默认 max_growth_pct 为 10（百分数），max_monthly_delta 为 100（元）|

## 判定与边界

按行识别 `{name}`、`{{name}}`，名称两侧可有 ASCII 空格，区分大小写。
从左至右扫描，下列引文与注释内的占位符、标签不参与判定。

- 单引号和双引号分别与同行下一个有效同类引号配对。引号前连续反斜线为奇数时，该引号被转义，不参与配对。
  仅当单引号左右紧邻的字符均为 ASCII 字母时视作单词内撇号，不开始也不结束引文。
  因此 `选项1'!' {query} 'ok'` 会检查中间的变量，`选项1'{fake}'` 不计变量。
  单反引号按同行成对处理，无转义。未配对的引号本身按普通文字处理，继续检查后文。
- 注释从 `<!--` 到首个 `-->`，可跨行。孤立结束符、未闭合注释、正文中的 `--`（含嵌套起始符）
  及紧贴结束符前多出的短横线均报 MALFORMED。未闭合报起始行，正文错误按所在行报告。

仅解析无属性的简单 XML 风格标签，标签名规则同 wrapper，区分大小写。
标签本身须在一行内，名称与 `>` 或 `/>` 之间可有 ASCII 空格，开闭标签可跨行嵌套。
每次不可信插值都须位于指定标签的开闭之间，自闭合不能提供隔离。
对于缺右括号的 `{name`、缺 `>` 的 `<tag` 或 `</tag`，名称后跳过 ASCII 空格即到行尾、
遇到 `<` 或 `{` 时报告残缺。仅对残缺起始标签，若 `<` 前紧邻 Unicode 字母、数字或下划线，
按比较表达式处理。因此 `若温度<max`、`x<y` 和 `若温度 < max` 通过，
`若温度 <max` 及 `limit</user_input` 报 MALFORMED。完整标签不受比较规则影响。

|条件|代码及处理|
|---|---|
|未声明、缺必填、缺完整隔离|UNDECLARED、MISSING_REQUIRED、UNISOLATED|
|结束标签错配、起始标签未闭合|TAG_MISMATCH、UNCLOSED_TAG|
|不能构成双括号变量的 `{{`、上述残缺变量或标签、注释错误|MALFORMED|
|未使用可选变量|UNUSED_OPTIONAL，始终 WARNING|
|增幅小于或等于上限 / 大于上限|通过 / TOKEN_CAP|
|月增费用小于或等于上限 / 大于上限|通过 / BUDGET_CAP|

基线问题只记 WARNING，候选和费用问题除可选变量外均为 CRITICAL。
增幅 = (候选数 − 基线数) × 100 / 基线数。月费 = 每次 Token 数 × 月请求数 × 单价 / 1000000。
月增费用为候选月费减基线月费。增幅用交叉乘积精确比较，仅展示时按 ROUND_HALF_UP 保留至多六位小数。
金额保留精确十进制，所有数值字符串去除多余小数零。

## JSON 输出

- title、disclaimer 为标题和辅助工具声明。verdict 有严重问题为 BLOCK，否则 PASS。
- baseline_id、candidate_id 为版本。added、removed 为排序后的新增和移除变量名数组，diff 为统一差异行数组。
- policy 含 status（拟议 / PENDING_POLICY_PARAM）、max_growth_pct、max_monthly_delta，后两者为数值字符串。
- metrics 均为数值字符串，含 baseline_tokens、candidate_tokens、delta_tokens、growth_pct、
  monthly_requests、price_per_million、baseline_monthly、candidate_monthly、monthly_delta。
- alerts 为对象数组，每项含 level（WARNING 或 CRITICAL）、side（baseline、candidate 或 cost）、
  code、line（从 1 起的整数或 null）、message（中文说明）。

## 限制与资源索引

仅适用于上述方言。若渲染器在引文或注释中也插值，应先统一语法。
不校验完整 XML、表达式、任意花括号配平、运行时输入转义、输出格式或实际账单。
外部须转义用户输入中的结束标签。费用不含输出、缓存和阶梯折扣。差异含原文，请先脱敏。

- `engine.py` 提供 CLI、示例与报告。
- `test_engine.py` 提供 unittest 边界测试、文档示例回归和进程内 CLI 入口测试。
