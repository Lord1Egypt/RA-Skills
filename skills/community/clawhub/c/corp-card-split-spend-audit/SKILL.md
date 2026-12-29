---
name: corp-card-split-spend-audit
display_name: "企业公务卡/备用金拆单规避审批、节假日/夜间消费异常与商户类别（MCC）风控审计器"
version: "1.0.11"
description: "Screen posted transactions for split purchases, restricted MCCs, off-hours spend, duplicates, overdue receipts and Benford deviations."
description_zh: "离线扫描已入账的公务卡和备用金流水，定位疑似拆单、受限商户及时段异常，按持卡人列出复核顺序。"
---
# 公务卡与备用金流水复核

适用于账后抽查与月度对账。仅作审计辅助工具，异常线索须人工核实，不构成最终审计结论。
所有规则、阈值和类别映射均为 **拟议 / PENDING_POLICY_PARAM**，须结合内部审批制度确认。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。可将下方 JSON 保存为 sample.json。

~~~text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
~~~

必须在 `--demo` 和 `--input <路径>` 中二选一，且只能指定一次。重复指定同一来源、提供多个文件或混用来源均在读取前返回 1，不输出报告。`--input=<路径>` 同样计次。
仅当原始路径参数恰为 `-` 时读取标准输入。`./-` 和指向名为 `-` 的文件的绝对路径均读取该文件，读取失败返回 1。
`--format json|md` 默认 md。Markdown 在风险提示和排序表中用行内代码逐个显示持卡人和交易代号，保留下划线等原始字符。JSON 直接返回原始代号。
参数或输入无效返回 1。正常输出返回 0，
加 `--strict-exit` 时有 CRITICAL 返回 2，仅 WARNING 或无异常仍返回 0。
`-h` 或 `--help` 显示帮助。

~~~json
{
  "as_of": "2026-03-11T12:00:00",
  "threshold": "5000.00",
  "window_hours": 24,
  "holidays": ["2026-03-10"],
  "travel": [
    {"holder":"H1","start":"2026-03-10T08:00:00","end":"2026-03-10T18:00:00"}
  ],
  "transactions": [
    {"id":"X1","holder":"H1","source":"card","merchant":"Shop A","amount":"2800.01","at":"2026-03-09T10:00:00","mcc":"5111","submitted":true},
    {"id":"X2","holder":"H1","source":"cash","merchant":"SHOP  A","amount":2200,"at":"2026-03-10T10:00:00","mcc":"5111","submitted":false}
  ]
}
~~~

示例恰隔 24 小时，合计 5000.01 元，仅触发一条 CRITICAL SPLIT。第二笔有授权覆盖，严格模式返回 2。

## JSON 输入

UTF-8 对象（可带 BOM），禁止重复键和额外字段。字段名和字符串值均不得包含 C0、DEL 或 C1 控制字符（U+0000–001F、U+007F–009F），转义后也禁止。
所有时间按同一本地时钟，格式 YYYY-MM-DDTHH:MM:SS，无时区和小数秒。
数值接受十进制数或对应字符串，整数部分 1 至 12 位，小数至多 2 位，仅 ASCII 数字。数字和字符串均拒绝科学计数法，也不接受布尔值。

|顶层字段|要求|
|---|---|
|as_of|必填，审计时点|
|transactions|必填，非空对象数组，按 at 非递减排列，均不晚于 as_of|
|threshold|可选，正数，默认 5000 元|
|window_hours|可选，整数值，默认 48，闭区间 24 至 72|
|holidays|可选，本地节假日字符串数组 YYYY-MM-DD，默认空|
|travel|可选，已生效授权对象数组，默认空。每项必含 holder、start、end，起点不得晚于终点|

每笔交易下列字段全部必填。请预先脱敏，统一币种为元。

|字段|要求|
|---|---|
|id、holder|全账唯一交易代号、持卡人或经办人代号，均为 1 至 64 位 ASCII 字母、数字、下划线或短横线，区分大小写|
|source|card 公务卡或 cash 备用金|
|merchant|原始商户名须为 1 至 128 个字符且通过 Python `str.isprintable()`，按下述规则处理后不得为空|
|amount、at|正数支出、入账时间|
|mcc|四位 ASCII 数字字符串，备用金也须先补齐分类|
|submitted|截至审计时点是否已交票据，JSON 布尔值|

拆单和重复入账使用同一商户匹配规则。先检查原始长度和可打印性，再移除任意位置的盲文空白字符 `U+2800` 和下列默认可忽略字符（含区间端点）：
`U+034F`、`U+115F–1160`、`U+17B4–17B5`、`U+180B–180D`、`U+180F`、`U+3164`、`U+FE00–FE0F`、`U+FFA0`、`U+E0100–E01EF`。
随后按以下顺序生成商户匹配键。

1. 先用 NFD 做规范分解并对组合符号排序，再执行 `str.casefold()`。这样在下标 ι（`U+0345`）展开为独立字母 ι 前，重音等符号已按规范顺序排列，规范等价的写法会生成相同的匹配键。
2. 用 NFKD 做兼容分解，再执行 `str.casefold()`，以处理分解产生的大写字母。随后将无点小写 ı（`U+0131`）映射为 ASCII 小写 i，使其与 Python `str.upper()` 产生的 I 匹配。保留组合符号，带点大写 İ（`U+0130`）仍与 I 区分。
3. 从 α、η 或 ω 开始，连续读取其后的 ι 和组合类非零的符号（`unicodedata.combining()` 返回非零值），遇到其他字符即停止。若读到一个或多个 ι，将这段中的组合符号按原顺序移到最后一个 ι 后，保留全部 ι。
4. 对含 ι 的结果用 NFD 分解并规范排序。若 α、η 或 ω 紧接一个或多个连续的 ι，且整串 ι 后的第一个字符是柔气符号（`U+0313`）或粗气符号（`U+0314`），将该符号移回首元音与第一个 ι 之间。长音符（`U+0304`）、重音等其余符号保留在最后一个 ι 后。
5. 用 NFKC 重新组合，去除首尾空白并将连续空白合并为一个空格，不额外删除标点。

将示例两笔商户都改为下表同一行的原名，再仅将第二笔商户改为该行任一变体。

|原名|匹配的变体|
|---|---|
|`Shop A\u0345\u0301`|NFD 形式 `Shop A\u0301\u0345` 或 NFC 形式 `Shop \u00c1\u0345`|
|`Shop \u0131`|`SHOP \u0131` 或原名的大写形式 `SHOP I`|
|`Shop \u1fb3\u0304`|NFD 形式 `Shop \u03b1\u0304\u0345` 或大写形式 `SHOP \u0391\u0399\u0304`|
|`SHOP \u1fb3\u0301`|NFC 形式 `SHOP \u1fb4`、NFD 形式 `SHOP \u03b1\u0301\u0345` 或大写形式 `SHOP \u0391\u0399\u0301`|
|`Shop \u1fb3\u0345\u0301`|NFD 形式 `Shop \u03b1\u0301\u0345\u0345` 或大写形式 `SHOP \u0391\u0399\u0399\u0301`|
|`SHOP \u1fb3\u0313`|NFD 形式 `SHOP \u03b1\u0313\u0345` 或大写形式 `SHOP \u0391\u0399\u0313`|
|`SHOP \u1f80\u0301`|大写形式 `SHOP \u1f08\u0399\u0301`|

变更前后均只触发 SPLIT，合计 5000.01 元。若第二笔时间和金额均与第一笔相同，变更前后均触发 DUPLICATE 和 SPLIT，合计 5600.02 元。两种情形下 H1 均列入排序，严格模式均返回 2。

重复下标展开后与普通 ι 无法区分。因此 `αίι` 和 `αιί` 会合并，ι 的数量、组合符号的种类和数量仍有区别。上述移位规则不适用于其他首字母，也不跨越分隔符。`είι` 与 `ειί`、`αί-ι` 与 `αι-ί` 分别保持不同。部分语言还将 ı 和 i 视为不同字母。对可能误合并的商户，请用原始流水中的稳定商户代号核对。

`SHOP \u0390` 与其大写形式 `SHOP \u0399\u0308\u0301` 匹配，去掉重音符号后的 `SHOP \u0399\u0308` 则视为不同商户。
例如示例第二笔商户名改为 `"Shop A\u2800"`，或在原名末尾加上 `\u034f` 或 `\ufe0f`，仍与第一笔匹配。仅含 `\u2800` 的商户名无效。仅靠这些字符区分的商户会合并，需人工核对。

## 规则与边界（拟议 / PENDING_POLICY_PARAM）

|代码|级别|判定与计数|
|---|---|---|
|SPLIT|CRITICAL|同人同商户跨来源，只取单笔严格低于门槛的交易。首末间隔 ≤ 窗口且合计严格大于门槛，每个不被其他有效窗口包含的窗口报一次，可重叠|
|RESTRICTED_MCC|CRITICAL|精确匹配 7995 博彩、5921 酒类、5651 个人零售（服饰）、6010 柜台取现、6011 自动取现|
|OFF_HOURS|WARNING|周六日、指定节假日或夜间 [22:00, 次日 06:00)，同人授权闭区间未覆盖时每笔合报一次。授权只豁免本项|
|DUPLICATE|WARNING|全账同商户、同金额、同自然日，每笔后续入账关联首笔，计入后续经办人，可跨人跨来源|
|AGED_RECEIPT|WARNING|未交且距审计时点严格超过 30 × 24 小时|
|BENFORD|WARNING|公务卡至少 200 笔才检验，未舍入卡方值严格大于 15.507 时全账提示一次|

取正金额的首个非零数字 d，期望频数 E = 样本数 × log10(1 + 1/d)，
卡方值为九组 (观察频数 − E)² / E 之和。Decimal 精度 50，输出按 ROUND_HALF_UP 舍入。
固定定价、限额及小范围金额可能导致偏差。重复入账仍参与其他检查，复核时应核对原始凭据。
不处理退款、汇兑、调休或商户别名，不推断真实审批意图，也不代替报销单预审。

## JSON 输出

|字段|内容|
|---|---|
|as_of、transactions、disclaimer|审计时点字符串、交易总笔数、辅助工具声明|
|policy|tag 政策标记，threshold 两位小数字符串，window_hours、receipt_days、night_start、night_end 为整数，restricted_mcc 为代码到类别的对象，benford_min 为整数，chi_limit 为十进制字符串|
|alerts|对象数组。level、code 见规则表，holder 为代号，ids 为关联交易代号数组，message 为中文说明。全账提示用 null 和空数组|
|benford|sample 为公务卡笔数，counts 为 1 至 9 顺序的九个整数，chi_square 为六位小数字符串，status 为 OK 或 DEVIATION。样本不足分别为 null 和 INSUFFICIENT|
|ranking|仅列有个人提示的对象，holder 为代号，critical、warning 为提示次数。依次按严重次数降序、提醒次数降序、代号升序排列|

## 大批量流水

CLI 完成全账校验和计算后再输出。各 SPLIT 窗口共享分组流水，按原流水顺序逐窗展开代号。JSON 增量写出，Markdown 逐行写出。输入、索引、提示和当前窗口仍占用内存，空间随流水及授权、节假日记录数线性增长。
重叠窗口会重复列出同一交易代号，报告长度和写出时间最坏可随流水笔数平方增长。建议将大报告重定向到文件。

直接调用 Python 的 `calculate(data)` 会保留所有代号数组，`render_markdown(report)` 会生成完整字符串。大批量处理可用 `calculate(data, compact=True)`，此时 SPLIT 的 `ids` 为可重复遍历的窗口对象。与 CLI 一样，可用 `json.dump(report, stream, default=list, ensure_ascii=False, allow_nan=False, indent=2)` 写出 JSON，或遍历 `markdown_lines(report)` 逐行写出 Markdown。

## 资源索引

- `engine.py` 提供离线 CLI、内置演示和报告。
- `test_engine.py` 提供规则边界、文档示例、输入来源和 CLI 退出码测试，在当前进程内运行。
- `SKILL.md` 提供字段约定与复核口径。
