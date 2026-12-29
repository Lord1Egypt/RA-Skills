---
name: doc-terminology-style-lint
display_name: "企业文档术语一致性、禁用/合规措辞红线与中英文可读性静态质检器"
version: "1.0.0"
description: "Offline bilingual editorial checks for terminology, prohibited claims, readability and internal references."
description_zh: "离线检查企业文档的术语混用、禁用语、可读性与章节及图号引用。"
---
# 企业文档静态质检

适用于技术规格、营销文案、SOP 和提案的单文档发布前复核。Python 3.10+，仅标准库。
所有默认和自定义词表、阈值与判定规则均为**拟议 / PENDING_POLICY_PARAM**。
仅作编辑辅助工具，不构成法律意见或最终合规审计结论。禁用词表不代表法定清单。

## 使用示例

从仓库根目录运行。将下方 JSON 保存为 UTF-8 的 input.json 即可运行第二条命令。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "sections": [
    {"id": "A", "figures": ["1"], "text": "控制台见 [figure:1]。"},
    {"id": "B", "text": "控制面板见 [section:A]。Zero failure! “零故障”是反例。"}
  ],
  "glossary": {"控制台": ["控制面板"]},
  "forbidden": ["zero failure", "零故障"],
  "jargon": ["闭环", "synergy"],
  "long_sentence_limit": 60
}
```

示例依次产生 MIXED_TERM、DEPRECATED、MIXED_TERM、FORBIDDEN。第二条命令返回 2。
`--demo` 与 `--input 路径` 必选其一。仅当传入的参数值恰好为 `-` 时读取标准输入。
`./-`、Windows 下的 `.\-` 和指向同一文件的绝对路径均读取名为 `-` 的文件。文件读取失败时返回 1，不回退到标准输入。
可选 `--format json|md`，默认 json。
有效输入默认返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，只有 WARN 或无告警返回 0。
参数、文件、编码或数据无效时向标准错误输出错误并返回 1。`-h` 或 `--help` 查看帮助。

## JSON 输入

文件与标准输入均使用 UTF-8，可含 BOM。对象不允许重复键或未列字段。字符串须非空且非纯空白。
空白检查将盲文空白 U+2800 与 Unicode 空格分隔符（Zs）同等处理。
解码后的所有字符串（含正文、标识和词条）均拒绝 C0（U+0000–U+001F，含 TAB、LF、CR）、
DEL 和 C1（U+007F–U+009F）、独立代理码点（U+D800–U+DFFF）以及 U+2028、U+2029。
JSON 转义写法同样受限。字符串外可用合法的 JSON 空白排版。

|字段|类型与约束|
|---|---|
|sections|必填，非空对象数组，按文档顺序排列|
|sections[].id|必填，章节标识字符串|
|sections[].text|必填，单行正文字符串，多段可拆为不同章节|
|sections[].figures|可选，图标识字符串数组，默认空|
|glossary|可选，推荐词到别名字符串数组的对象，默认空|
|forbidden|可选，禁用短语字符串数组，替换默认词表，空数组关闭|
|jargon|可选，行话字符串数组，替换默认词表，空数组关闭|
|long_sentence_limit|可选，数学整数 JSON 数值，0 至 1000000，默认 60，拒绝布尔值|

标识区分大小写，1 至 64 个 ASCII 字母、数字、下划线、点或连字符，首位须为字母或数字。
章节和图各自全局唯一。Markdown 告警用行内代码显示章节标识，保留 `A.__1__` 与 `A.1` 的区别。
文件与标准输入中的阈值均允许合法的 JSON 科学计数法，按数值校验。`60`、`60.0`、`6e1` 等价。
零值统一输出 0。科学计数法的尾数为零时直接按零处理，指数不受 Decimal 表示范围限制。
例如 `-0`、`0e4`、`0e999999999999999999`、`0e1000000000000000000` 均有效。
非零值须能由 Decimal 精确表示且为范围内的整数。字符串、非有限数、非整数、越界值及错误的指数语法
（如 `1e-1`、`1e10`、`1e100000`、`1e1000000000000000000`、`0e+`）均返回 1。

词条经下述规范化后须含字母或数字，不能有首尾空格。各词表分别按规范化结果校验重复项。
术语表中推荐词及别名均不得冲突。默认禁用语为 100% guaranteed、zero failure、best in industry、
绝对保证、全网最佳、行业第一、零故障、国家级、最高级。默认行话为 synergy、leverage、赋能、闭环。

## 规则与边界

|条件|结果|
|---|---|
|出现别名|每处 WARN DEPRECATED|
|同一概念出现至少两种词形，包括不同别名|全文各处追加 WARN MIXED_TERM，大小写差异不算混用|
|未豁免禁用语|每处 CRITICAL FORBIDDEN|
|单句中日韩字符数小于或等于阈值|不提示长句|
|单句中日韩字符数大于阈值|WARN LONG_SENTENCE|
|章节或图引用无对应标识|WARN BROKEN_REFERENCE，允许向后引用|

术语、禁用语和行话共用同一套字面匹配规则。词条和待匹配文本均按以下顺序处理。

1. 忽略固定的 Unicode 15.1 格式字符集（Cf，含 U+200B、U+13430–U+1343F），不随 Python 版本变化。
   例如 JSON 正文 `"We promise ze\ud80d\udc39ro failure."` 中的代理对解码为单个 U+13439。
   使用默认词表时，`zero failure` 命中原文 `[11,24)`，严格模式返回 2。
   还忽略组合字素连接符 U+034F、
   韩文填充字符 U+115F、U+1160、U+3164、U+FFA0，高棉文固有元音符号 U+17B4、U+17B5，以及变体选择符
   U+180B–U+180D、U+180F、U+FE00–U+FE0F。还忽略 U+2065、U+FFF0–U+FFF8 和
   U+E0000–U+E0FFF（含标签字符、变体选择符 U+E0100–U+E01EF 及保留码点）。
   JSON 正文 `"零\u2065故障"` 命中 `[0,4)`，`"ze\udb40\udc00ro failure"` 中的代理对解码为单个 U+E0000，命中 `[0,13)`。
   例如 JSON 字符串 `"零\u3164故障"`、`"ze\u115fro failure"`、`"零\u17b4故障"` 和 `"ze\u17b5ro failure"` 均命中默认禁用语。
2. 全角 ASCII（U+FF01–U+FF5E，含 ％）转为半角。小型标点 `﹐`（U+FE50）、`﹒`（U+FE52）、
   `﹣`（U+FE63）、`﹪`（U+FE6A）分别转为 `,`、`.`、`-`、`%`。阿拉伯百分号 `٪`（U+066A）也转为 `%`。
   不做通用兼容规范化（NFKC）。
   将 Unicode 空格分隔符（Zs，含 U+0020、U+00A0、U+2009 和全角空格 U+3000）及
   盲文空白 U+2800（So）视为空格，连续或混合出现时折叠为一个空格。
   JSON 正文 `"zero\u2800failure"`、`"zero failure"` 和 `"zero\u2009failure"`
   均命中默认禁用语 `zero failure`，区间为 `[0,12)`，严格模式返回 2。
   中文字间也保留这个空格。仅用默认词表时，`零故障` 命中 `[0,3)`，严格模式返回 2，
   `"零\u3000故障"` 不命中，返回 0。要同时检查两种写法，可在自定义禁用词表中同时列出 `零故障` 和 `零 故障`。
   数字与百分号 `%` 之间的空格则全部忽略。匹配默认禁用语时，百分号与 `guaranteed` 之间仍需空格。
   默认禁用语 `100% guaranteed` 在原文 `100% guaranteed`、`100﹪ guaranteed` 和 JSON 正文 `"100\u066a guaranteed"` 中均命中 `[0,15)`，
   在 `100 % guaranteed`、`"100\u202f% guaranteed"` 和 `"100\u2800% guaranteed"` 中均命中 `[0,16)`，严格模式返回 2。
   同一词表中同时配置 `100%` 和 `100 %` 或 `"100 \u066a"` 视为重复，返回 1。
3. 对整个词条或整行待匹配文本依次进行规范分解（NFD）、`casefold()` 大小写折叠、再次规范分解和规范组合（NFC）。保留重音区别。
   I 与 i 等价，ı 与 I 不同。禁用 `café` 时，`"café"` 命中 `[0,4)`，`"cafe\u0301"` 命中 `[0,5)`。
   仅禁用 `cafe` 时，两种拼写均不命中。
   分解后的附标先按规范顺序排列，再折叠大小写。`"A\u0345\u0f73"` 与 `"A\u0f71\u0f72\u0345"`
   均得到 `"a\u0f71\u0f72\u03b9"`。禁用任一拼写时，两种原文分别命中 `[0,3)` 和 `[0,4)`。
   两种拼写同时列入同一词表时，输入无效，返回 1。

以上规范化用于词表校验和查找。引号识别在查找前单独处理，使用同一套不可见字符表，规则见下文。
规范分解与组合、大小写折叠及字母、数字、附标等分类仍使用当前 Python 的 Unicode 数据。
告警定位原文，包含命中内部的空格和被忽略的字符。
匹配不能截取单个原字符的部分折叠结果，也不能截断原字符及其后的附标序列。
若后续字符经 NFD 分解后的首个码点组合类非零，则将该字符并入同一原文区间。
匹配不跨行。规范化后，任一侧紧邻非中日韩的 Unicode 字母、数字、标记（M 类）、下划线或连字符时不命中。
词条边界检查识别半角连字符 U+002D、全角连字符 U+FF0D、小型连字符 U+FE63、普通连字符 U+2010 和不换行连字符 U+2011。
例如 JSON 正文 `"non\ufe63zero failure rate"` 和 `"zero failure\u2010rate"` 中的连字符换用上述任一种，默认词表均无告警，严格模式返回 0。
U+FF0D 和 U+FE63 在词条内部也转为 U+002D，同一词表中的 `non-zero` 与 `"non\ufe63zero"` 视为重复。
U+2010 和 U+2011 在词条内部仍按原字符匹配。短破折号 U+2013 和长破折号 U+2014 不阻止匹配。
中日韩词允许嵌入连续中文。无效候选不占位，同一词条从左到右取不重叠的有效命中。
例如 `Every very very` 中 `very very` 命中 `[6,15)`。不同词条独立匹配，重叠可分别计数。

以数字开头的词条另检查紧邻的前一个字符，避免把小数或分组数字的尾部当成独立数值。
以下规则按规范化后的文本判断，分组空格还要查验折叠前的原文。

|前一个字符|跳过候选的条件|不触发默认禁用语的示例|
|---|---|---|
|阿拉伯小数分隔符 U+066B|总是跳过|`0٫100% guaranteed`|
|点号 `.`|点号在行首，或点号前为数字或非字母数字字符|`.100% guaranteed`、`0.100% guaranteed`、`0﹒100% guaranteed`、`约 .100% guaranteed`|
|逗号 `,` 或阿拉伯千位分隔符 U+066C|分隔符前为数字|`1,100% guaranteed`、`1﹐100% guaranteed`、`"1\u066c100% guaranteed"`|
|撇号 `'`（含全角 `＇`）或 `’`（U+2019）|撇号前为数字|`1'100% guaranteed`、`1’100% guaranteed`|
|空格|空格前为数字，且该段原文空格中含 U+00A0、U+2007、U+2009 或 U+202F|`"1\u00a0100% guaranteed"`、`"1\u202f100 % guaranteed"`|

数字按 Python `isdigit()` 判定，字母数字按 `isalnum()` 判定。这里只检查局部边界，不校验分组位数。
表中各例单独作为正文时均无告警，严格模式返回 0。普通空格和盲文空白本身不作分组符，
`1 100% guaranteed`、`Plan.100% guaranteed`、`,100% guaranteed`、`0, 100% guaranteed` 和 `1’ 100% guaranteed` 仍触发告警。

跳过行内成对单双直引号、弯引号、直角引号「」『』及单反引号内容，
也跳过三反引号或三波浪号围栏、HTML 注释、斜杠星号块注释和双斜杠行尾注释。
反引号按连续整段识别。行内代码两端须各有一个反引号，中间不能再有反引号。
反引号围栏两端须各有连续三个反引号，可跨行，内部允许单反引号。连续两个或四个以上的反引号不作定界符。
下表使用默认词表，位置按原文码点计算。

|正文|严格模式结果|
|---|---|
|```` `x ```zero failure``` ````|孤立单反引号不拆开围栏，返回 0|
|```` ```zero failure `note` ````|围栏未闭合，仅跳过行内代码，FORBIDDEN `[3,15)`，返回 2|
|```` ``zero failure`` ````|双反引号不豁免，FORBIDDEN `[2,14)`，返回 2|

若 `//` 前跳过第 1 步所列不可见字符后紧邻半角冒号 `:`，则不作为行尾注释。空格会中断这一判断。
例如 JSON 正文 `":// zero failure"` 和 `":\u200b// zero failure"` 分别命中 `[4,16)` 和 `[5,17)`，英文词数均为 2。
扫描引号时将 `＂`（U+FF02）和 `＇`（U+FF07）视为对应的半角直引号，可全半角混合配对。
例如 `反例：＂零故障＂。` 与 `反例：＇零故障＇。` 均无告警。扫描时也将全角英文字母、数字和下划线
视为对应的 ASCII 字符，用于判断引号边界和词内撇号。其他全角字符保持原样。
判断直引号及 `’` 两侧的相邻字符时，跳过上文第 1 步列出的连续不可见字符，保留空格。
词内撇号也按此规则判断。注释和围栏标记仍须连续书写。扫描不改变原文位置。
两侧均为数字（`isdigit()`）的 `'`、`＇` 或 `’` 视为分组符，不开启或闭合引文。
例如 `‘1’100% guaranteed’` 整段豁免，`１'１００ zero failure ２'２００` 中的 `zero failure` 仍触发告警。
直引号内支持反斜杠转义，开引号不能紧跟反斜杠。直单引号的外侧不能紧邻全角或半角的英文字母、数字或下划线。
直引号内，反斜杠后的不可见字符也会跳过，包括两条反斜杠之间的不可见字符。
同类直引号前连续反斜杠为奇数条时转义该引号，偶数条时不转义。
例如 JSON 正文 `"\"path\\\u200b\\\" zero failure \"note\""` 命中 `[10,22)`，去掉 U+200B 后命中 `[9,21)`。
`"\"zero failure\\\u200b\\\""` 中的禁用语位于引文内，保留或去掉 U+200B 均无告警。
紧跟 Unicode 十进制数字（Nd）的直双引号可以闭合引文，不能开启引文，以免把两个英寸符号之间的正文跳过。
例如 `Plan: 5" panel, zero failure, 6" panel.` 仍触发禁用语告警。
JSON 正文 `"5\u200b\" panel, zero failure, 6\" panel."` 命中 `[11,23)`，换用 U+17B4 或 U+17B5 仍命中相同区间，去掉不可见字符后命中 `[10,22)`。
尺寸与引文混排时请人工复核，尤其是数字和英寸符号间有空格、引文内含尺寸或数字后直接开始引文的情况。
全角或半角英文字母间的 `'`、`＇` 或 `’` 作为词内撇号处理。
`It's zero failure that's promised.` 与 `Ｉｔ'ｓ zero failure ｔｈａｔ'ｓ promised.` 均命中 `[5,17)`。
`‘don’t use zero failure’`、`‘don’ｔ use zero failure’` 和 `'don't use zero failure'`
均不触发告警，也不计入可读性。被跳过的内容不能把两侧字符拼成一个词条。
例如 JSON 正文 `"‘don\u200b’t use zero failure’"` 与去掉 U+200B 后的引文一样，均无告警。

在弯单引号 `‘…’` 或直单引号 `'…'` 内，若候选闭引号前紧邻一个英文字母再加 `s` 或 `S`，后接一个或多个横向空格
（Zs、U+2800，内存正文还可用 TAB）再接英文字母，则检查同一行的下一个同类闭引号。
对于直单引号，跳过转义、词内和数字分组撇号后遇到的第一个 `'`，左侧须紧邻英文字母、数字 0–9 或下划线，
右侧不能紧邻这些字符。若不满足条件，就在当前候选处结束引文，以免跨过另一段引文的开引号。
若两者之间没有新的 `‘` 或分句符 `. ! ? 。 ！ ？`，则把当前符号当作复数所有格撇号，继续判断下一个候选。
否则当前符号闭合引文。此规则沿用上述全半角转换，在词尾两个字母之间、撇号两侧、横向空格之间及空格与后续字母之间
均跳过第 1 步所列的连续不可见字符。撇号后仍须有至少一个横向空格。所有格与引号仍有歧义，建议用弯双引号标出引文。

|正文（默认词表）|严格模式结果|
|---|---|
|`Avoid ‘customers’ zero failure claims’ in copy.`|复数所有格在引文内，英文词数为 3，无告警，返回 0|
|`Avoid 'customers' zero failure claims' in copy.`|直单引号内的复数所有格，英文词数为 3，无告警，返回 0|
|`Avoid 'customers' zero failure 'claims'`|两段独立引文，FORBIDDEN `[18,30)`，返回 2|
|JSON 正文 `"Avoid ‘customers’ \u200bzero failure claims’ in copy."`|空格后有不可见字符，英文词数为 3，无告警，返回 0|
|JSON 正文 `"Avoid ‘customer\u200bs’ zero failure claims’ in copy."`|词尾两个字母间有不可见字符，英文词数为 3，无告警，返回 0|
|JSON 正文 `"Avoid ‘customers’\u200b zero failure claims’ in copy."`|撇号后有不可见字符，英文词数为 3，无告警，返回 0|
|`Avoid ‘customer’s zero failure claims’ in copy.`|词内撇号在引文内，无告警，返回 0|
|`Avoid “customers’ zero failure claims” in copy.`|弯双引号内无告警，返回 0|
|`Avoid ‘customers’ zero failure`|没有后续闭引号，FORBIDDEN `[18,30)`，返回 2|
|`Avoid ‘customers’ zero failure ‘claims’`|两段独立引文，FORBIDDEN `[18,30)`，返回 2|

未闭合的开引号本身不豁免后文。对弯引号、直角引号和块注释，同类开符号共用未找到闭符号的搜索结果。
行内引号只查到行尾，块注释可跨行查到章节末尾。不解析嵌套语法、否定语义或词义，请人工复核上下文。
识别 `[section:A]`、`[figure:f]` 及英文数字形式 `Section 2.1`、`Figure 1`，关键字忽略大小写。
方括号内标识按原始大小写查找。英文数字形式只接受 ASCII 数字段以半角点分隔。
关键字和数字之间须有一个或多个 Zs 空格或 U+2800，可混用。`calculate(data)` 还接受 TAB，`--input` 拒绝 TAB。
英文数字引用前面不能紧邻 ASCII 单词字符、点或连字符，后面不能紧邻 ASCII 单词字符、连字符或点加 ASCII 单词字符。
引用按原文识别，不跳过 U+200B 等不可见字符。图号 9 未定义时，JSON 正文 `"Figure\u00a09"` 和
`"Figure 9"` 均产生 WARN BROKEN_REFERENCE `[0,8)`，保留原文分隔符，严格模式返回 0。
引用标记不计入可读性，仍检查术语和禁用语。其他引用格式不检查。

## JSON 输出

顶层 title、policy、disclaimer 为标题、政策标记和免责声明字符串，long_sentence_limit 为生效整数，
metrics 为下表对象，alerts 为按章节顺序、offset、code 排序的数组。
每条告警含 level、code、detail（提示文本）、section（章节标识）四个字符串和四个整数
line、column（均从 1 起）、offset、end（章节原文从 0 起、左闭右开）。按 Unicode 码点定位。
长句从首个计数字符定位到该句片段末尾，不含分句符。Markdown 给出相同指标和提示，空指标显示“无样本”。

`--input` 每章只有一行。内置演示及 Python 直接调用 `calculate(data)` 为兼容多行正文，
仅在正文中额外允许 TAB、LF、CR。TAB 在词表查找和英文数字引用中视为空格，LF、CR、CRLF 分行，CRLF 占两个码点。
`calculate(data, allow_layout=False)` 与 `--input` 的控制字符限制一致。

|metrics 字段|口径|
|---|---|
|english_words, english_sentences, syllables|英文词数 W、含英文词的句数 S、估计音节数 Y|
|fk_grade|0.39 × W/S + 11.8 × Y/W − 15.59，允许负值|
|cjk_chars, cjk_sentences, cjk_average|汉字、假名及韩文音节数 C，含这些字符的句数 N，平均 C/N|
|long_sentences, long_ratio|长句数及其占 N 的比例|
|passive_hits, passive_density|英语 be 形式后接常见分词或 ed 词的命中数及其与 W 的比|
|jargon_hits, jargon_density|行话命中数及其与 W+C 的比|

中日韩计数和词条边界使用以下码点范围（十六进制）：
汉字区 3400–4DBF、4E00–9FFF、F900–FAFF、20000–323AF，
假名区 3041–3096、309D–309F、30A1–30FA、30FC–30FF、31F0–31FF、FF66–FF9D，
韩文音节 AC00–D7A3。按范围计数，含长音符，不单计半角浊音符和半浊音符。
`中・文` 的间隔号 U+30FB 不计，合计 2 字。`ｱｲｳ` 计 3 字。

切句、英文词数和被动形式使用跳过引文、注释、代码和引用后的原文，不套用词表规范化或引号扫描的全半角转换。
按换行及 `. ! ? 。 ！ ？` 切句，末尾片段也计入，双语句可分别计数。
英文词为独立 ASCII 字母串，可含内部撇号 `'` 或 `’`。音节按去掉撇号后的连续 aeiouy 组估计，通常略去尾 e，保留辅音加 le，至少一个。
被动形式按 ASCII 单词边界忽略大小写，am、is、are、was、were、be、been、being 后接一个或多个半角空格（U+0020）或制表符，
再接至少两个字母加 ed，或 sent、made、given、seen、done、built、shown、written、known、taken、held、set。
缩写、专名、静音字母和不规则分词可能造成偏差。计数为整数，其他指标用 Decimal 计算，
ROUND_HALF_UP 保留两位小数字符串，舍入为零统一输出 `0.00`，分母为零时为 null。比例不乘 100。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示、词表和判定逻辑。
- `test_engine.py` 包含边界、示例、输入校验和命令行回归测试。示例从本文提取，在内存中模拟文件读取和标准输入，不创建临时文件。
