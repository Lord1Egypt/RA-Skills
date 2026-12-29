---
name: semver-changelog-diamond-chk
display_name: "软件发布列车语义化版本（SemVer）、变更日志一致性与菱形依赖冲突校验器"
version: "1.0.0"
description: "Audit candidate tags, PR coverage and shared dependency bounds offline before release."
description_zh: "打标签或发布前，根据提交、候选日志与依赖图核对最低升级、变更说明和共享版本交集。"
---
# 发布前核对

适用于发布列车冻结、候选包复核和打标签前检查。仅为发布辅助工具，不构成最终审计结论或上线授权。
所有升级映射、告警级别和评分策略均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录运行。将下方 JSON 保存为 release.json，或用 `--input -` 从标准输入读取 UTF-8 JSON。

```bash
python -X utf8 engine.py --input release.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

`--demo` 与 `--input <path.json>` 二选一且必选。可选 `--format json|md`，默认 json。
输入错误返回 1 并写标准错误。有效输入默认返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，纯 WARNING 或无告警返回 0。
上面三条依次返回 0、2、0。

```json
{
  "previous_tag": "v1.2.3",
  "candidate_tag": "v1.3.0",
  "release_date": "2026-04-08",
  "commits": [
    {"pr": "#1", "subject": "feat(core): 增加导出", "footers": []},
    {"pr": "#2", "subject": "fix: 修复排序"}
  ],
  "changelog": ["## [1.3.0] - 2026-04-08", "### 变更", "- #1 增加导出", "- #2 修复排序"],
  "root": "app",
  "dependencies": [
    {"from": "app", "to": "left", "range": "^1.0.0"},
    {"from": "app", "to": "right", "range": "~1.2.0"},
    {"from": "left", "to": "shared", "range": "^1.0.0"},
    {"from": "right", "to": "shared", "range": ">=1.2.0 <1.4.0"}
  ],
  "warning_cost": "5"
}
```

示例要求 minor，最低核心版本 1.3.0，shared 交集 [1.2.0, 1.4.0)，无告警，得分 100。

## JSON 输入

根对象及子对象仅接受所列字段，除标明可选外均必填。数组允许为空，禁止重复键。
文本逐行传入。字符串中禁止 C0（U+0000–001F）、DEL 和 C1（U+007F–009F）、U+2028、U+2029 及孤立代理码，包括转义后解码出的这些字符。被忽略的代码和注释也作此校验。

|字段|约束|
|---|---|
|previous_tag、candidate_tag|字符串，SemVer 2.0.0，可带小写 v。核心分量各最多 128 位|
|release_date|真实日历日期字符串 YYYY-MM-DD|
|commits|对象数组，每个 PR 一条。pr 为唯一 # 加正整数，无前导零。subject 为 `type(scope)!: 摘要`，作用域和 ! 可省略。type 以英文字母起始，续接英文字母、数字、下划线或连字符。作用域非空，不含括号或普通空格。可选 footers 为非空行字符串数组，默认 []|
|changelog|字符串数组。二级标题如示例，方括号及 v 可省，构建标识须一致。到下个一级或二级标题截止，候选标题不可重复|
|root、dependencies|根包字符串和边对象数组。每边 from、to、range 均为字符串。包名区分大小写，以英数字开头，后续还可用点、下划线、连字符。禁止重复有向边、环和不可达节点|
|warning_cost|可选 JSON 十进制数或同格式字符串，0 至 100，默认 5。仅允许可选负号、无多余前导零的整数部分及可选的小数部分（1 至 6 位）。拒绝布尔、指数记法和非有限数。尾零计入位数，先验位数再把合法的正负零统一输出为 `"0"`|

提交标题必须从行首开始。破坏性脚注区分大小写，必须从第一个字符起写 `BREAKING CHANGE:` 或 `BREAKING-CHANGE:`，前面不能缩进。标题和这两种脚注的冒号后均须有一个或多个普通空格（U+0020），紧接非空白字符。脚注用不换行空格（U+00A0）代替普通空格时不触发 major。

### 候选日志的识别范围

- 原行以至少四个普通空格开头时整行忽略，不改变围栏或注释状态。围栏可缩进零至三个普通空格，由至少三个连续反引号或至少三个连续波浪号开启。反引号围栏的起始行余下部分不能再有反引号，因此同一行闭合的三反引号片段不会开启围栏。结束行须使用同种符号，长度至少等于起始符，允许相同的缩进范围和尾部空白。
- 行首不在跨行注释中时，先按原行识别围栏，再处理注释，去除注释后不重新识别围栏。例如 `<!-- sample -->~~~` 不开启围栏，下一行的 `- BREAKING: #1 migrate` 可计入覆盖。若首行改成 `~~~`，则该说明在围栏内，不计覆盖。
- 围栏内不处理注释。围栏外忽略从 `<!--` 到首个 `-->` 的内容，可跨行。未闭合的围栏或注释延续至输入末尾。同一行成对的等长反引号、双引号或单引号可保护其中的注释起点。
- 在输入 JSON 解码后的日志行中，双引号前连续反斜杠为奇数个时，该引号是正文，不能开启或结束引用。偶数个（含零）时可作定界符。此规则仅用于双引号配对，不再次解码文本。例如 `{"example":"say \"<!--\" here"}` 与 `{"example":"say <!-- here"}` 均不会开启注释。未配对的双引号不能保护注释起点。
- 起始单引号的前一字符和结束单引号的后一字符均不能是 Unicode 字母、数字或下划线。两侧都是这类字符的撇号只作正文，即使在单引号内也不结束引用。例如 `Example 'Don't use <!--'` 中的 `<!--` 不开启注释，后续围栏内的示例不计覆盖，围栏外的真实说明正常计入。`Don't use <!--` 和缺少结束引号的 `Example 'Don't use <!--` 均会开启注释。
- 去除注释后仍忽略四空格缩进行，其余行去掉首尾空白，跳过空行。仅识别行首结构。标题标记、版本、日期分隔符 `-`、日期之间用一个或多个普通空格。候选标题可省略整段日期，此时报告 DATE_MISMATCH。
- 每项一行，使用 `- #2 修复排序` 或 `- BREAKING: #1 接口迁移说明`。列表符也可用 `*` 或 `+`。破坏性变更须在 PR 前写 `BREAKING:` 或 `BREAKING CHANGE:`，区分大小写。列表符、可选标记、PR 和说明之间使用一个或多个普通空格。行内引用或正文提及不计覆盖。
- 对 PR 说明、栏目名、列表内容和独立文本检查占位词。检查占位词和正文可见性时，在 Unicode NFKC 兼容规范化前后各过滤一次格式字符（Cf，如 U+200B）、非间距和包围标记（Mn、Me）、空白填充字符（U+115F、U+1160、U+2800、U+3164、U+FFA0），最后去掉首尾空白。版本、PR 编号和结构标记仍按原字符识别。
- 例如，U+FF9E 经 NFKC 转为 U+3099（Mn）。破坏性 PR 的唯一说明若为 `TODO` 后紧接其中任一字符，报告 PLACEHOLDER 和 MISSING_BREAKING。若说明仅含该字符，则视为空说明，仅报告 MISSING_BREAKING。
- `TODO`、`TBD`（忽略大小写）、`待补充`、`占位`、`...` 单独出现或开头紧接 Unicode 空白（含 U+00A0、U+3000）、半角或全角冒号时报告 PLACEHOLDER。`ＴＯＤＯ`、`ＴＢＤ`、`…` 分别等同于 `TODO`、`TBD`、`...`，而 `ＴＯＤＯ＿ＬＩＳＴ` 和 `…继续` 不匹配。空说明和占位说明均不计覆盖。三级至六级标题后若直到下个标题或输入结束都没有可见正文行，报告 EMPTY_SECTION。

## 判定边界（拟议 / PENDING_POLICY_PARAM）

|条件|结果|
|---|---|
|标题含紧贴冒号前的 ! 或脚注符合上述破坏性脚注格式|major，包括 0.x|
|否则 feat / fix / 其他或无提交|minor / patch / none，类型忽略大小写，取所有提交最高级|
|候选优先级 ≤ 前版|CRITICAL NON_MONOTONIC，预发布按 SemVer 排序，构建信息不参与优先级|
|核心版本 <、=、> 最低核心版本|分别为 CRITICAL INSUFFICIENT_BUMP、满足、WARNING EXCESS_BUMP（none 不报超额）。指定分量加一并清零右侧，none 沿用前版核心，预发布也按此规则|
|缺候选标题 / 日期缺失或不符 / 缺破坏性 PR 明示|CRITICAL MISSING_HEADER / DATE_MISMATCH / MISSING_BREAKING|
|缺 feat 或 fix 记录 / 占位 / 空的三级至六级栏目|WARNING MISSING_PR / PLACEHOLDER / EMPTY_SECTION|
|共享下界 < 上界或无上界|有共同版本|
|共享下界 = 或 > 上界|CRITICAL DIAMOND_CONFLICT|

range 按一个或多个允许的 Unicode 空白分隔并取交集，忽略首尾空白，接受 U+00A0 和 U+3000。支持 >=、<、^、~ 紧接完整稳定版 X.Y.Z，每个分量最多 128 位。默认下界 0.0.0。
~ 的排他上界递增次版本，^ 递增首个非零分量（全零递增补丁），右侧归零。
单边空集为输入错误。对全部可达且有多个直接父包的节点，取最大含下界与最小排他上界。
假定每个包只选一个版本且边固定，不检查仓库可用性、可选依赖、预发布范围、锁文件或拼写冒用。
仅核对结构化证据，无法判断说明内容是否真实完整，不解析任意 Markdown 或原始提交正文。

## JSON 输出

- title、policy、disclaimer 为标题、拟议标记及辅助工具声明字符串。
- previous_tag、candidate_tag、release_date 回显，required_bump 为 none、patch、minor 或 major，minimum_core 为版本字符串。
- diamonds 按包名排序，每项含 package 字符串、parents 字符串数组、lower 字符串、upper 字符串或 null（无上界）、conflict 布尔值。
- alerts 为对象数组，含 level（WARNING 或 CRITICAL）、code、message 三个字符串。
- warning_cost、readiness_score 为十进制字符串。任一严重项得 0，否则从 100 按每条警告扣分，最低 0，四舍五入至两位并去尾零。分数不决定退出码。

## 资源索引

- `engine.py` 离线 CLI 与内置演示
- `test_engine.py` 标准库 unittest 边界及 CLI 测试
