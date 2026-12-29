---
name: py-ast-complexity-debt-gate
display_name: "Python 代码圈复杂度（Cyclomatic Complexity）、函数膨胀、死分支与覆盖率增量门禁器"
version: "1.0.0"
description: "Audit Python function metrics, dead branches and literal keys, and block coverage regressions on modified files."
description_zh: "使用标准库 AST 复核函数复杂度、膨胀与死分支，按修改文件独立检查行与分支覆盖率回退。"
---
# Python 静态质量门禁

适用于代码评审与持续集成。本辅助工具仅供代码复核，不构成最终审计结论。
所有门限均为拟议 / PENDING_POLICY_PARAM，需结合团队规则确认。

## 使用示例

在技能目录中使用 Python 3.10+ 运行。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

```json
{
  "files": [{
    "path": "src/check.py",
    "source": "def ready(x):\n    return x is not None\n",
    "modified": true,
    "baseline": {"line": "89.5", "branch": 80},
    "candidate": {"line": 90, "branch": 80}
  }],
  "thresholds": {"cc_warn": 10, "cc_critical": 15, "depth": 4, "loc": 80, "args": 5}
}
```

示例返回 PASS，圈复杂度 1，行与分支变化分别为 0.5 和 0 个百分点。
内置演示含正常函数、静态预警与分支覆盖率下降，严格模式退出 2。

- `--demo` 与 `--input <path.json>` 必选其一，输入文件为 UTF-8，可带 BOM。
- `--format json|md` 可选，默认 json。所有文件分析完成后，按输入顺序将完整报告写入标准输出。
- `--strict-exit` 可选，启用时 CRITICAL 返回 2。其余有效报告返回 0。
  参数、文件、JSON、字段或源码解析错误写入标准错误并返回 1。

## 输入约定

对象禁止重复键与额外字段。根对象必填 files，可选 thresholds。

|字段|类型与约束|
|---|---|
|files|非空对象数组，每项必填下列五个字段|
|path|区分大小写的唯一相对文件标识，以 .py 结束，文件名前缀非空。目录用 / 分隔，段内仅允许 Unicode 字母数字、下划线、点和连字符，禁止 . 与 .. 路径段|
|source|非空白 Python 源码字符串，按当前解释器的 AST 语法解析|
|modified|布尔值，决定是否阻断覆盖率回退|
|baseline、candidate|各为对象，均必填 line 与 branch，分别表示行、分支覆盖率百分数，含端点 0 至 100|
|thresholds|对象，可单独覆盖下表五项正整数上限，最大 1000000，cc_warn 必须小于 cc_critical|

覆盖率和阈值接受普通十进制 JSON 数字或字符串，均拒绝科学计数法、布尔值及非有限数。
字符串可带前置负号，整数部分至少一位 ASCII 数字，可有前导零。若有小数点，后接 1 至 6 位数字，末尾零也计入精度。
JSON 数字同样最多六位小数。阈值的数值必须是正整数。覆盖率的负零统一输出为 `0`。
各字段拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。
仅 `source` 允许 Python 排版字符 `\t`、`\n`、`\r` 和 `\f`，在 JSON 字符串内须转义。
直接使用百分数，无需分母。无覆盖率数据时应先统一统计口径，缺项会报错。

## 规则与边界

下表全部为拟议 / PENDING_POLICY_PARAM。

|项目|默认上限|触发结果|
|---|---:|---|
|cc_warn|10|超过且不超过 cc_critical 时 WARN / CC_HIGH|
|cc_critical|15|超过时 CRITICAL / CC_HIGH|
|depth|4|超过时 WARN / DEPTH_HIGH|
|loc|80|超过时 WARN / LOC_HIGH|
|args|5|超过时 WARN / ARGS_HIGH|
|修改文件允许下降百分点（固定）|0|候选低于基线时 CRITICAL / LINE_REGRESSION 或 BRANCH_REGRESSION|

各上限相等时不触发该档。行与分支分别比较，不跨指标或文件抵扣。未修改文件仍输出差值并执行静态检查。

- 每个同步或异步 def 独立计算圈复杂度，函数体从 1 起算。if、elif、条件表达式、for（含异步）、while、assert、每个异常处理器各加 1。每个 and/or 连接符加 1。推导式每个生成子句与筛选条件各加 1。
- match 每个可失败模式加 1，守卫另加 1。捕获或通配模式不可失败，或模式整体计一次模式判断。else、finally、with、链式比较不另加分。保留死代码中的决策点。
- depth 从 0 起，if、循环、with、try、match 每层加 1，包含异步形式与解释器支持的异常组。按源码关键字识别 `elif`，与同组分支平级。`else` 语句块中的 `if` 另加一层，即使续行使两处 `if` 位于同一列。换页符不另起一行。表达式不增加块深度。
- loc 从 def 或 async def 至 AST 末行，包含中间空行与注释，不含装饰器。args 含接收者、位置参数、仅关键字参数及两种变长参数。嵌套定义占物理行，嵌套函数的决策与深度独立。函数头（含装饰器、默认值和签名注解）、类体与 lambda 不计入外层决策和深度。
- 函数体内直接定义的类，其装饰器、基类、关键字实参和解释器支持的类型参数中的决策计入当前函数。类体内的方法单独计量。例如 `class C(a or b if a else object): pass` 为外层函数增加 2 个决策点。若函数无其他决策，圈复杂度为 3，设置 `cc_warn=1`、`cc_critical=2` 时触发 CRITICAL。
- 以下静态提示均为 WARN。BARE_EXCEPT 指裸捕获。MUTABLE_DEFAULT 检查列表、字典、集合字面量及其推导式和直接调用 list、dict、set、bytearray 的默认值，含 lambda。
- UNREACHABLE 标记同一语句列表内紧跟 return、raise、break、continue 的语句。DEAD_BRANCH 标记常量 if 不会进入的分支首句。DUPLICATE_KEY 标记同一字典内重复的常量键，按 Python 键相等性比较。识别 AST 常量、带单个正负号的整数及这些值组成的元组。

AST 遍历使用显式栈。长 `elif` 链和连续加法在语法树中可嵌套很深，报告中的 `depth` 只计算上述语句块。沿用输入示例的阈值与覆盖率，仅替换 `source` 时，严格模式结果如下。

|函数源码结构|cc|depth|loc|结果与退出码|
|---|---:|---:|---:|---|
|`def f(x):` 后接一行 `if x: pass` 和 199 行同级 `elif x: pass`|201|1|201|CRITICAL，CC_HIGH 与 LOC_HIGH（WARN），退出 2|
|`def f(x):` 后接 200 行同级 `if x: pass`|201|1|201|CRITICAL，CC_HIGH 与 LOC_HIGH（WARN），退出 2|
|单行 `def f(x): return ...`，返回 250 个 `x` 连加的表达式|1|0|1|PASS，退出 0|

若将示例文件的候选行与分支覆盖率均改为 0，再追加一个路径不同、覆盖率不回退的上述连加函数文件，报告保留两个文件。首个文件同时触发 LINE_REGRESSION 和 BRANCH_REGRESSION，严格模式退出 2。

## 输出约定

JSON 根对象包含 policy（拟议标记）、disclaimer（辅助工具声明）、thresholds（生效的五项整数上限）、allowed_drop_pp（允许下降的百分点，固定字符串 "0"）、status（按 CRITICAL、WARN、PASS 取最高等级）、files（输入顺序数组）。静态提示按行号升序排列，覆盖率提示附在末尾。

|每个文件的字段|内容|
|---|---|
|path、modified|原文件标识与修改标记|
|coverage|line、branch 各含 baseline、candidate、delta 三个十进制定点字符串，delta 为候选减基线，单位为百分点|
|functions|对象数组，每项含 name（点分作用域名）、line（起始行）、cc、depth、loc、args，后五项均为整数|
|alerts|对象数组，每项含 level（WARN 或 CRITICAL）、code（见规则）、line（从 1 起的行号，覆盖率为 null）、scope（点分作用域名、`<module>` 或 `<file>`）|

两种报告均保留输入的 `path`。`functions[].name` 和 `alerts[].scope` 中的类名、函数名采用 Python AST 经 Unicode NFKC 规范化后的标识符。不同拼写可能得到同一名称，无法仅凭这些字段还原源码拼写。

例如，将示例中的 `source` 改为 `"def K(x=[]): pass\ndef K(y=[]): pass"`，两个函数的 `name` 和两条 `MUTABLE_DEFAULT` 提示的 `scope` 均为 `K`。两组记录的 `line` 分别为 1 和 2，可据此回查源码。门禁结果为 WARN，严格模式退出 0。

Markdown 按文件列出覆盖率、函数指标与风险提示。文件路径、函数名、提示代码及作用域使用行内代码格式，例如 `__init__.py`、`C.__init__`、`<module>` 和 `<file>`。JSON 字符串不附加 Markdown 反引号。

## 限制

仅解析输入源码，路径仅作标识。工具不执行代码、不采集覆盖率、不验证修改标记或覆盖率来源。
静态检查不展开动态键或字典解包，不推断名称遮蔽、跨语句常量传播或完整控制流。
AST 解析不保证程序可运行。遍历不修改解释器递归上限。超大或极深的输入仍受 JSON 解码器、Python 源码解析器及可用内存限制。任一文件解析失败时，命令返回 1，不输出部分报告。请为这类输入设置运行环境资源限制。本工具不提供安全漏洞审计。

## 资源索引

- `engine.py` 命令行入口与内置演示
- `test_engine.py` 单元测试与命令行回归测试
- `SKILL.md` 输入输出及规则说明
