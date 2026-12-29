---
name: log-redact-redos-sec-audit
display_name: "日志敏感信息脱敏规则覆盖率与正则表达式 ReDoS 灾难性回溯静态审计器"
version: "1.0.4"
description: "Check a regex rulebook against synthetic logs and flag structural backtracking risks before deployment."
description_zh: "发布前检查日志脱敏规则的漏脱敏、误脱敏、回溯风险与超时声明。"
---
# 日志敏感信息脱敏规则覆盖率与正则表达式 ReDoS 灾难性回溯静态审计器

适用于规则变更评审与上线前门禁。仅为辅助工具，合成样本与静态启发式结果不构成最终审计结论。
只接收规则库，不读取生产日志，不评估日志留存期限或真实个人信息。

## 使用示例

在本目录使用 Python 3.10+ 标准库运行。将下方 JSON 保存为 `rules.json`。

```json
{
  "rules": [
    {"id":"fields","pattern":"^(?:card=|Authorization: Bearer |id=|email=|phone=|password=|api_key=|\\{\"password\":\").+$"}
  ],
  "timeout_ms": 80,
  "policy": {"max_rules":32,"max_timeout_ms":100,"max_collateral_pct":10}
}
```

```bash
python -X utf8 engine.py --input rules.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例按前缀遮盖整行，仅说明样本计分，预期 CLEAN、召回 100.00%、误脱敏 0.00%、退出 0。
演示的 `legacy` 规则 `(a+)+$` 同时触发 ADJACENT_OVERLAP 和 NESTED_REPEAT，另有漏项和超时声明告警。Markdown 演示退出 0，最后一条命令退出 2。
`--demo` 与 `--input PATH` 必选其一。`--format json|md` 默认 md。
有效输入默认退出 0，加 `--strict-exit` 后 CRITICAL 退出 2，CLEAN 和 WARNING 退出 0。
参数、文件或输入无效退出 1，仅向标准错误写入错误提示。帮助使用 `-h` 或 `--help`。
例如在示例的 `fields` 模式前加 `(?t)` 会启用不支持的模板模式，整份输入无效，不生成评分报告。

## 输入约定

UTF-8 JSON 对象，允许 BOM，最多 128 KiB。所有层级拒绝重复键和未知字段。
数值限普通 JSON 十进制数，含符号和小数点最长 32 字符。所有数值字段均拒绝字符串、科学计数法（`e` 或 `E`）、非有限数及布尔值。整数按数值判断，负零归零。
JSON 解码后的字符串字段拒绝 C0、DEL 和 C1 控制字符（U+0000–001F、U+007F–009F）。
JSON 排版空白不受影响。正则转义文本仍可使用，例如 JSON 中的 `"\\t"` 表示反斜杠和字母 t，`"\t"` 解码为制表符会被拒绝。
同理，JSON 中的 `"\\x1c"` 可用于匹配 U+001C，直接写入 `"\u001c"` 会被拒绝。

|字段|类型及范围|缺省|
|---|---|---|
|rules|1 至 128 个对象的数组|必填|
|rules[].id|大小写敏感、唯一，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`，使用脱敏代号|必填|
|rules[].pattern|非全空白的可打印 ASCII 正则字符串（U+0020–007E），1 至 256 字符|必填|
|timeout_ms|声明的超时毫秒整数，0 至 60000|0，未设置|
|policy|对象，以下三项均可选|空对象|
|policy.max_rules|整数 1 至 128|32|
|policy.max_timeout_ms|整数 1 至 60000|100|
|policy.max_collateral_pct|数值 0 至 100，最多两位小数|10|

## 判定与边界

以下门槛与评分均为**拟议 / PENDING_POLICY_PARAM**。超时只检查声明，工具不测量耗时或验证部署配置。

|条件|下方或相等|超过|
|---|---|---|
|规则数与 max_rules|通过|WARNING RULE_LIMIT|
|正超时与 max_timeout_ms|通过|WARNING TIMEOUT_LIMIT|
|误脱敏率与 max_collateral_pct|通过|WARNING COLLATERAL_LIMIT|
|漏项数与 0|等于时通过|每项 CRITICAL SECRET_LEAK|

缺省或零超时触发 CRITICAL NO_TIMEOUT。结构检查与预算告警也为 CRITICAL，整条规则跳过，不贡献覆盖。

“可变多次”指量词上限大于 1 且上下限不同，含无上限的情形。可空项可以不消耗字符，锚点按可空处理。
上限为 0 的子表达式仍校验语法与支持范围，随后从序列中移除。空分组和重复体为空序列的量词也会移除，分组是否捕获不影响判定。它们不改变通配重复的识别，也不算后续项。可选字符、锚点和选择中的空分支仍保留。每条规则的同一风险代码只报一次。

静态检查与样本匹配均在 U+0000–007F 范围内计算字符集。`(?a)` 模式下 `\s` 仅含空格和 `\t\n\r\f\v`，默认 Unicode 模式还包含 U+001C–001F。`\S` 取当前模式下的补集。局部模式 `(?a:...)`、`(?u:...)` 仅在组内生效，嵌套时以内层为准。

通配重复的重复体必须是单字符谓词，字符集覆盖全部 ASCII 或仅排除换行符 LF（U+000A）。点号、字符类、各分支均为单字符谓词的选择都按此标准检查，选择取各分支字符集的并集。分组和恰好一次的重复保留此性质。仅首字符集满足条件的多字符分支不算通配，例如 `(?:\sX|\S)`。排除回车符的 `[^\r]` 也不算通配。

- NESTED_REPEAT 检查可变多次重复内的可变多次重复，如 `(a+)+`、`([a-z]*)*`。
- OVERLAPPING_BRANCH 检查上限大于 1 的重复体内，原始选择分支是否有首字符集相交或可空分支。固定次数和可变次数均检查。首字符集按各自作用域的大小写标志计算，保留解析器可能提取的公共前缀。`(?:ab|ac)+` 触发，直接写成 `(?:a[bc])+` 不触发。
- ADJACENT_WILDCARDS 与 ADJACENT_OVERLAP 检查首字符集相交的两段可变多次重复。两段均为通配重复时报告前者，否则报告后者。分组、选择分支和可空间隔可传递首尾的重复，必经的消耗字符会隔断相邻关系。可变多次的外层重复保留内层首尾的重复，同时参与比较。固定或可变次数的上限大于 1 时，也比较相邻副本的尾和首。
- UNANCHORED_WILDCARD 检查缺少起始锚点且序列中还有后续项的可变多次通配重复，如 `.*secret`。检查跨越分组和重复边界，重复上限大于 1 时，可能出现的下一副本也算后续项。前缀中必经的 `^` 或 `\A` 可通过多层分组传递，即使锚点前有选填字符也有效。选填分组或仅部分分支含有的锚点不能保证起始位置。
- MATCH_LIMIT 表示单条规则在全部样本上超过 50000 次匹配节点访问或达到解释器递归限制。

以下三对正则各自只触发 UNANCHORED_WILDCARD。每对使用相同的单字符集合。

- `Z.*Q` 与 `Z[^\n]*Q`
- `Z[\s\S]*Q` 与 `Z(?:\s|\S)*Q`
- `Z[\w\W]*Q` 与 `Z(?:\w|\W)*Q`

嵌套重复可同时触发多个告警。每条规则的结构告警按代码排序。

|正则原文|结构告警|
|---|---|
|`(?:x.*)+Q`|NESTED_REPEAT、UNANCHORED_WILDCARD|
|`(?:x.*){2}Q`|UNANCHORED_WILDCARD|
|`^(?:ba+)+a+$`|ADJACENT_OVERLAP、NESTED_REPEAT|
|`^(?:ba+){2}a+$`|ADJACENT_OVERLAP|

将下列正则原文逐个作为 `probe` 规则追加到使用示例，每次只追加一条。写入 JSON 时，反斜杠需转义。使用 `--strict-exit` 时，触发风险的规则均跳过，就绪分为 0.00，退出 2。CLEAN 时就绪分为 100.00，退出 0。

- ADJACENT_WILDCARDS　`^.*.*Z$`、`^.*(.*Z)$`
- ADJACENT_OVERLAP　`^x\d+\d+$`、`^(x\d+)\d+$`
- CLEAN　`^a+ba+$`、`^(?:a+b){1}a+$`、`^(a+b){0}a+$`
- OVERLAPPING_BRANCH　`^(a|aa){3}$`、`^(a|aa){2,3}$`、`^(?:a|){3}$`、`^(?:a|){2,3}$`
- OVERLAPPING_BRANCH　`(?i)^(?:Ab|ac)+$`、`(?i)^(?:ab|ac)+$`
- CLEAN　`(?a)^\s+\x1c+$`、`(?a)^(?:\s|\x1c)+$`
- ADJACENT_OVERLAP　`(?a)^\S+\x1c+$`
- OVERLAPPING_BRANCH　`(?a)^(?:\S|\x1c)+$`
- CLEAN　`((^a)b).*Z`、`^ab.*Z`、`(?:x.*){1}`、`^(?:x.*){2}`
- UNANCHORED_WILDCARD　`(?:x.*){2}`、`x.*x.*`
- UNANCHORED_WILDCARD　`Z.*Q`、`Z(?:b{0}.)*Q`、`Z(?:(b{0}).)*Q`
- CLEAN　`Z.*b{0}`、`Z.*(b{0})`、`(x?^).*Z`、`(?:x?^).*Z`

每条可用规则独立处理原始文本，按从左到右非重叠的非空匹配遮盖整个匹配区间，再合并所有规则遮盖的位置。
重复体可空时，满足下限所需的空迭代也计次。达到下限后，若还有剩余次数，仍按贪婪或懒惰顺序尝试。额外迭代匹配为空时，该路径停止扩展，后续匹配失败时可以回溯。
10 个正样本各含一个敏感值，覆盖全部敏感字符才召回。样本包括 Luhn 合成卡号、Bearer、JWT、模拟证件号、示例域邮箱、电话占位串（11 个零）、
口令、API 密钥、JSON 口令及百分号编码邮箱。10 个正常对照包括状态、计数、字段名、说明文字等，遮盖任一字符即计一次误脱敏。
召回率和漏脱敏率各以正样本数为分母，误脱敏率以对照数为分母。正样本的额外遮盖不计误脱敏。
存在 CRITICAL 时就绪分为 0，否则为召回百分数乘以（1 − 误脱敏比例），每条 WARNING 再扣 5 分，最低 0。
采用 Decimal 原值比较，百分数与分值以 ROUND_HALF_UP 保留两位。

**局部遮盖回归示例**　从使用示例的 `fields` 模式中删除 `password=|`，唯一漏项为 `password`。再追加规则 `{"id":"probe","pattern":"^password=Fak(?:.??[!2]?){1,2}[!2]"}`，它在合成文本 `password=Fake!42` 上只匹配从零开始的半开区间 `[0, 14)`，末尾 `42` 未遮盖。追加前后均为 9/10 召回，触发 CRITICAL SECRET_LEAK，就绪分 0.00，使用 `--strict-exit` 退出 2。

## JSON 输出

|字段|类型与含义|
|---|---|
|policy_status, disclaimer|字符串，拟议标识与辅助工具声明|
|policy|生效对象，max_rules、max_timeout_ms 为整数，max_collateral_pct 为两位小数字符串|
|rule_count, timeout_ms|整数，规则总数、声明毫秒数|
|skipped_rules|跳过的规则 id 字符串数组|
|case_count, covered_count, control_count|整数，正样本、完整召回、对照数量|
|leaks, collateral|漏项、误脱敏对照的样本标签字符串数组|
|recall_pct, leak_pct, collateral_pct, readiness_score|两位小数字符串，不带百分号|
|status|最高级别 CRITICAL、WARNING 或 CLEAN|
|alerts|对象数组，level 为 CRITICAL 或 WARNING，code 为上述代码，subject 为规则 id、漏项标签、rules、timeout_ms 或 controls|

## 适用限制与资源索引

- `engine.py` 内含 CASES、CONTROLS 和 CLI。依赖 CPython 内部正则解析和分词接口，升级时应回归测试。
  静态检查先分析原始解析树，再在分支分隔符后插入空标志组以保留选择结构，合并两次检查的风险。样本匹配由内置解释器遍历原始模式的解析树。工具不调用 Python 正则匹配引擎执行用户模式，也不测量实际回溯耗时。
  支持 ASCII 字面量与范围、字符类、点号、常用锚点、分组、选择、贪婪和懒惰量词及解析器允许的内联标志 `a i m s u x`。拒绝模板标志 `t`，包括组合标志 `(?it)` 和没有量词的模板模式。按解析结果判定，转义文本、字符类或注释中的同形文本不会启用标志。
  不支持前后查找、反向引用、条件组、原子组、占有量词或非 ASCII 字面量。解析时的 FutureWarning 和 DeprecationWarning 均按输入错误处理。
  每条样本均为单行 ASCII，不解码、不模拟替换模板或级联替换。结构特征可能误报或漏报，无法证明生产安全性。
- `test_engine.py` 含边界、示例和进程内 CLI 回归测试，可用 `python -X utf8 -m unittest discover -s . -p "test_*.py" -v` 运行。
