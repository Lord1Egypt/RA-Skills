---
name: graphql-depth-n1-sec-audit
display_name: "GraphQL Schema 查询深度炸弹、复杂度成本上限、N+1 风险与字段鉴权静态审计器"
version: "1.0.0"
description: "Offline audit of normalized GraphQL object definitions and sample operations."
description_zh: "发布前检查递归、分页、查询成本、批处理、生产内省和字段鉴权。"
---
# 使用示例

在技能目录中运行，需 Python 3.10+。仅辅助静态排查，不构成最终审计结论。所有上限均为拟议 / PENDING_POLICY_PARAM。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
输入或参数错误返回 1；成功默认返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARN 或无告警返回 0。

sample.json 内容如下。结果深度 4，复杂度 6，数据库调用 9，两个 N_PLUS_ONE 警告，严格模式返回 0。

```json
{
  "production": true,
  "introspection": false,
  "policy": {"depth": 4, "complexity": 6, "aliases": 0, "batch_size": 1},
  "types": {
    "Query": {"groups": {"type": "[Group!]!", "first": 2}},
    "Group": {"members": {"type": "[Member]", "limit": 3}},
    "Member": {"team": {"type": "Team"}},
    "Team": {"id": {"type": "ID"}}
  },
  "queries": [
    {"id": "Sample", "document": "query Check($n:Int!) { groups(first:$n) { members { team { id } } } }", "variables": {"n": 2}}
  ]
}
```

## 输入约定

输入为 UTF-8 JSON 对象，最多 1 MiB（含可选的 UTF-8 BOM 和空白）。禁止重复键及未列出的属性。标识符匹配 `[_A-Za-z][_A-Za-z0-9]*`，长度为 1 至 80 个字符，区分大小写。

- JSON 计数须为数值在 0 至 999999999999999999 之间的整数，要求正数的字段从 1 起。允许 `2.0` 等值为整数的小数，`-0` 和 `-0.0` 归一为 `0`。拒绝科学计数法（含 `1e10`、`1e18`）、非整数值、布尔值、数字字符串、NaN 和正负无穷。
- 标识符与普通字符串中禁止直接出现 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。JSON 解码后，document 仅允许制表、回车和换行作为排版空白，可用于词元之间、注释或块字符串。整篇源码不得含孤立代理项。

- 必填 production、introspection 为布尔值。可选 policy 为对象，各键均可省略，见下表。
- types 为归一化 Schema 对象 AST，以类型名为键，1 至 400 个类型，必须含 Query，可含 Mutation。值为非空字段名到字段定义的映射。
- 字段必填 type，支持对象引用、ID/String/Int/Float/Boolean、单层列表和非空标记。列表可填 first、limit 表示服务端硬上限，均须为正数。两者同时生效时取小值。
- 字段可填布尔 batched、dataLoader、pii，默认 false。directives 默认为空数组，元素为互异的 `@` 加指令名，如 `["@auth"]`，不带参数。指令名按标识符校验，前缀 `@` 不计入 80 字符上限。
- queries 为非空数组。每项必填唯一标识符 id、字符串 document。可填正数 batch_size（默认 1）与 variables（默认空对象，键为不带 $ 的变量名，值为计数）。
- 每个 document 接受一条 query（可简写）或 mutation。支持别名、注释、字符串和块字符串、整数、名称值、Int 或 Int! 变量。变量须声明、提供且使用。拒绝重复响应键、重复参数、片段、查询指令、复杂输入值及超过 128 层的样本。请先展开片段并规范化样本。
- GraphQL 整数字面量匹配 `-?(0|[1-9][0-9]*)`，连同负号最多 80 字符，拒绝 `+2`、`02`、`2.0` 和 `1e10`。first、limit 专用于列表，只接受上述非负计数范围内的整数字面量或变量，可为零。
- 普通字符串支持 `\"`、`\\`、`\/`、`\b`、`\f`、`\n`、`\r`、`\t` 和 Unicode 转义。`\u0041` 与 `\u{41}` 等价。花括号内须有至少一位十六进制数字，值为 Unicode 标量（不超过 U+10FFFF，排除 U+D800 至 U+DFFF）。四位转义可用连续的高、低代理项对表示补充字符，如 `\uD83D\uDE00`。拒绝孤立代理项、错误配对和不完整转义。以上写法均指 JSON 解码后的文档，JSON 文件中每个反斜杠须写为 `\\`。注释和块字符串不解析 Unicode 转义，块字符串内用 `\"""` 表示三个连续双引号。

## 规则与边界

|policy 键|默认值|未超过（含相等）|超过|
|---|---|---|---|
|depth 正数|8|通过|DEPTH_EXCEEDED|
|complexity 正数|10000|通过|COMPLEXITY_EXCEEDED|
|aliases 非负数|null|通过|ALIASES_EXCEEDED|
|batch_size 正数|null|通过|BATCH_SIZE_EXCEEDED|

- aliases、batch_size 缺省或 null 表示未设限，分别报 ALIASES_UNBOUNDED、BATCH_SIZE_UNBOUNDED。别名按所有层的语法出现次数计。生产开启内省报 PROD_INTROSPECTION。
- 类型图每个递归强连通分量报 TYPE_CYCLE（WARN）。分页只能限制宽度，递归深度仍需运行时控制。缺少 Schema 分页上限报 LIST_UNBOUNDED，即使样例自行分页。
- 根字段深度为 1。列表宽度取样本 first、limit 和服务端上限中的最小值，零表示空结果。全部缺失报 QUERY_UNBOUNDED。复杂度为各标量叶子路径宽度连乘之和，零乘无界为零，无界成本超过任何有限上限。
- 每个根字段、列表或对象字段各视为一个数据库解析器，每个父项调用一次，普通嵌套标量不计。任一批处理标记为真时，每条路径有父项只计一次。列表下父项上界大于 1 或无界且未批处理报 N_PLUS_ONE（WARN）。示例为 1 + 2 + 2×3。成本和调用均按单次操作计算，批量大小单独审计。
- Mutation 字段未包含 @auth、@role、@roles 中的任何一个标记时，报 MUTATION_AUTH。pii 为真或字段名去下划线转小写后完整命中 email、phone、mobile、address、ssn、idcard、phonenumber、mobilephone、emailaddress、nationalid、passport、bankaccount 时同样检查，缺失报 PII_AUTH。
- 除标明 WARN 外均为 CRITICAL。工具不验证指令实现、缓存、真实数据库访问或网关策略，也不执行完整 GraphQL 类型检查。仅分析提供的对象定义及样本路径，不连接服务。

## JSON 输出

- title、disclaimer、policy_status 为字符串，policy 为四个生效上限。
- queries 数组每项含 id、operation（query 或 mutation）、depth、complexity、aliases、batch_size、db_queries。
- 所有输出计数均为十进制整数字符串。无界 policy 值、complexity 或 db_queries 为 JSON null，Markdown 显示 UNBOUNDED。
- alerts 数组每项含 level、code、path、message 四个字符串。path 为策略项、开关、类型集合、类型字段、样本 ID 或带响应键的样本路径。

## 资源索引

- `engine.py` 离线命令行与内置演示
- `test_engine.py` 边界、解析及命令行回归测试
- `SKILL.md` 输入输出和审计规则
