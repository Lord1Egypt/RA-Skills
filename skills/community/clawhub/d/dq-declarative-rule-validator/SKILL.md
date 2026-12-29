---
name: dq-declarative-rule-validator
display_name: "声明式数据质量规则引擎（完整性/唯一性/值域/正则/引用一致性/新鲜度）批量体检器"
version: "1.0.0"
description: "Validate JSON rows against weighted expectations and locate release blockers."
description_zh: "按声明式规则检查六维数据质量，输出加权评分、失败行和放行建议。"
---
# 使用示例

在仓库根目录执行。必须二选一指定 `--demo` 或 `--input 路径`。
`--format json|md` 默认 json，`--strict-exit` 可选，`-h/--help` 显示帮助。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input pack.json --strict-exit
```

将以下内容保存为 UTF-8 的 pack.json。示例通过率分别为 50%、100%、100%，质量分 75.000000，外键规则 WARNING，恰达门槛，退出 0。

```json
{
  "rows": [
    {"key":"A","start":"2026-02-01","end":"2026-02-02","ts":"2026-02-02T00:00:00Z"},
    {"key":"B","start":"2026-02-02","end":"2026-02-02","ts":"2026-02-02T00:01:00Z"}
  ],
  "as_of":"2026-02-02T00:02:00Z",
  "lookups":{"keys":["A"]},
  "release_threshold":75,
  "rules":[
    {"id":"ref","type":"foreign_key","column":"key","lookup":"keys","weight":2},
    {"id":"dates","type":"compare","left":"end","op":">=","right":"start","mode":"date","blocking":true},
    {"id":"latest","type":"freshness","column":"ts","sla_seconds":60}
  ]
}
```

# 输入约定

所有阈值、权重、判据与默认策略均为**拟议 / PENDING_POLICY_PARAM**。
仅供数据质量辅助检查，摘要凭证不构成最终审计结论。

- 顶层必填 rows（非空对象的非空数组）、rules（非空规则数组）。可选 release_threshold（0 至 100，默认 95）、lookups（名称到非空集合数组的对象）、as_of（UTC 整秒 YYYY-MM-DDTHH:MM:SSZ，新鲜度必填）。
- 输入为 UTF-8 JSON（可带 BOM）。拒绝重复键、未定义配置字段及无效 Unicode。解码后，所有键和字符串值（含 pattern）禁止 C0（U+0000 至 U+001F）、DEL（U+007F）、C1（U+0080 至 U+009F）、行分隔符（U+2028）和段落分隔符（U+2029）。直接写入和通过 JSON 转义写入均拒绝。字符串外允许 JSON 排版空白。
- 列名、集合名和规则 id 为 1 至 64 个 Unicode 字母数字、下划线、点或短横线。引用列至少出现一次。id 全局唯一。
- 单元格限字符串、十进制数或 null。缺列视作 null。空值含 null、空串与纯空白串。枚举和引用集合禁止空值与重复值。字符串区分大小写、空格及类型，数字按数值比较。
- 名称、单元格文本、allowed 和 lookups 成员禁止整串为非有限数或科学计数法。检测时先去两端空白再忽略下划线，大小写不敏感，可带正负号。非有限数包括 Inf、Infinity、NaN、sNaN，后两者可带诊断数字。科学计数法的尾数和指数、NaN 诊断数字均覆盖 Unicode 十进制数字。例如 `１e２`、`-.٣E+४`、`NaN123`、`sNaN42` 均拒绝。检测不改写原文，`编号１e２` 和 `NaN_code` 可用。正则模式按模式语法解析。
- 所有 JSON 数字均禁止指数写法（如 `1e2`）、非有限值及超限精度。数值参数和数值运算也接受数字字符串。十进制格式限 ASCII 数字，可带负号，整数部分 1 至 24 位，可带 1 至 12 位小数，禁指数、布尔数及非有限值。数值负零归零。range 与数值 compare 的非空数字字符串按数值归一后统计和展示。非空但格式错误的运算数、日期或时间使输入无效。
- 规则必填 id、type 及下表字段。通用可选 weight（正数，默认 1）、blocking（布尔，默认 false）、min_pass_pct（0 至 100，默认 100）。
- 行规则对每行检查一次，参与列任一为空即该行失败。新鲜度按整表检查一次。

|type|必填专用字段|通过条件与边界|
|---|---|---|
|not_null|column|非空，完整率达到 min_pass_pct 即达标|
|unique|columns|非空且不重复的列名数组，单键或组合键仅出现一次，重复组全标|
|range|column, min, max|min ≤ 值 ≤ max，上下界允许相等，倒置报错|
|enum|column, allowed|属于 allowed 集合数组|
|regex|column, pattern|非空字符串按 Python re.fullmatch 整串匹配，模式长度 1 至 256 个字符，非法模式使输入无效|
|compare|left, op, right, mode|左右列按 number 或 date（YYYY-MM-DD）比较，支持 ==、!=、<、<=、>、>=|
|foreign_key|column, lookup|属于 lookups 中指定名称的集合|
|freshness|column, sla_seconds|全部时间须合法且不晚于 as_of。as_of 减最大时间 ≤ 非负 SLA 秒数时通过，超时定位所有并列最新行|

仅 compare 的 number 模式可加 `"arithmetic":{"op":"*","column":"price"}`，
将右侧改为 right 列与 column 列的运算结果，支持 +、-、*。例如 left 为 total、op 为 ==、right 为 qty 时验证总价。

# 输出与门槛

- JSON 顶层 policy、disclaimer 为策略标记和辅助声明。certificate 含 row_count、rule_count、breached_rules（未达标规则数）、score、release_threshold、release（布尔）。
- results 按规则顺序列出 id、type、dimension、columns（参与列，比较按左、右、附加列排序）、weight、blocking、min_pass_pct、passed、checked、pass_pct、level、failed_indices（从 0 起）、unexpected。新鲜度另含 max_timestamp、lag_seconds、sla_seconds。
- unexpected 按首次失败顺序列出 {values, count}，values 按 columns 排列，保留文本和 null，数值为 `{"number":"1.2"}`。计数与索引为整数，其他输出数值为定点字符串。
- pass_pct = 100 × passed / checked。score 为通过率的加权平均，范围 0 至 100。两者按 ROUND_HALF_UP 显示六位小数，以未舍入值判定。
- 通过率 ≥ min_pass_pct 为 PASS，低于时 blocking 为真则 CRITICAL，否则 WARNING。score 低于 release_threshold 另报 CRITICAL，等于时不触发。任一 CRITICAL 使 release 为 false。
- alerts 数组每项含 level、code（RULE_BREACH 或 LOW_SCORE）、rule_id（总分告警为 null）。Markdown 输出中文摘要、告警、明细和定位。告警与明细中的规则 id 和各列名分别用行内代码显示，以区分 `__x__` 和 `x` 等名称。JSON 保留原始名称。
- 成功默认退出 0，严格模式有 CRITICAL 退出 2，含警告但无严重告警仍为 0。输入错误退出 1 并写标准错误，不生成报告。演示在严格模式退出 2，普通模式退出 0。

# 限制与资源索引

仅处理内存内的脱敏批次，报告包含失败值。无联网、自动修复、模糊匹配或外部认证。

仅加载可信规则包。每条正则编译一次，匹配前不裁剪文本。模式可显式匹配空白，如 JSON 中的 `"A\\sB"` 可匹配 `"A B"`。CLI 在执行规则前拒绝 JSON 字符串内的换行，包括 LF、CR、U+0085、U+2028 和 U+2029。即使模式允许换行，输入 `"A\u2028B"` 或 `"A\u2029B"` 也会使整个批次退出 1，不生成报告。纯空白单元格仍按空值处理。Python 正则无超时保护，模式长度上限不能保证运行时间，请避免可能引发大量回溯的模式。

- `engine.py` 提供命令行与内置演示。
- `test_engine.py` 在进程内测试边界、命令行入口与文档示例，使用内存输入，无需创建临时文件或启动子进程。
