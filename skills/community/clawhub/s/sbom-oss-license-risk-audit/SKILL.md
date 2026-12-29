---
name: sbom-oss-license-risk-audit
display_name: "SBOM（SPDX / CycloneDX）开源许可证合规、强传染 Copyleft 污染与版本漏洞基线审计器"
version: "1.0.0"
description: "Offline SPDX and CycloneDX JSON pre-check for distribution risks, attribution and supplied CVSS advisories."
description_zh: "离线检查交付清单中的开源许可组合、署名材料、版本锁定、维护状态及随附漏洞通报。"
---
# SBOM 交付预检

适用于商业交付前筛查、依赖升级复查和发布门禁。仅供辅助预检，不构成法律意见或最终审计结论。
全部门禁和阈值均为**拟议 / PENDING_POLICY_PARAM**。仅使用输入数据，不联网查询漏洞、授权或维护记录。

## 使用示例

在技能目录下执行，Python 3.10+，仅用标准库。

~~~console
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --strict-exit
~~~

前两条使用同一脱敏数据，分别返回 2 和 0。将下例保存为 UTF-8 文件 sample.json，第三条返回 0，结果为 REVIEW，有一条 CVSS_HIGH。

~~~json
{
  "spdxVersion": "SPDX-2.3",
  "distribution_mode": "proprietary-binary",
  "packages": [
    {
      "SPDXID": "SPDXRef-core",
      "name": "基础组件",
      "versionInfo": "1.2.0",
      "licenseDeclared": "Apache-2.0",
      "copyrightText": "已提供",
      "notice_present": true
    }
  ],
  "advisories": [
    {"id": "ADV-A", "ref": "SPDXRef-core", "cvss": "7.0"}
  ]
}
~~~

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json，md 输出中文报告。
`--strict-exit` 仅在 BLOCK 时返回 2。有效输入其余情况返回 0。参数、文件或输入错误返回 1，诊断写入标准错误。`-h/--help` 显示帮助。

## JSON 输入

根对象直接使用以下一种清单。支持审计所需字段子集，不执行完整规范校验。整个文件拒绝重复 JSON 键、非有限数和科学计数法（含 e 或 E 的 JSON 数值）。
SPDX 根对象禁止出现 bomFormat、components、vulnerabilities，即使为空数组也拒绝。CycloneDX 根对象禁止出现 spdxVersion、packages。除这些限制与自定义通报字段要求外，额外元数据忽略。
可选扩展 distribution_mode 取 saas-network、proprietary-binary（默认）、open-source。组件总数至少一项。

|格式|根字段|组件必填字符串|组件可选字段|
|---|---|---|---|
|SPDX|spdxVersion 为 SPDX-2.x（x 为数字），packages 数组|SPDXID、name|versionInfo、licenseDeclared、licenseConcluded、copyrightText 均为字符串|
|CycloneDX|bomFormat 为 CycloneDX，components 数组缺省为空，可含 metadata.component 对象并计入组件总数|bom-ref、name|version、copyright 字符串，licenses 数组，components 子数组递归处理|

组件 ID 全局唯一，必填字符串非空。组件 ID、通报 ID、引用 ref 和 CycloneDX 的 license.id 均校验原文，不允许首尾空白，任何位置均禁止 C0（U+0000–001F）、DEL（U+007F）、C1（U+0080–009F，含 NEL）、行分隔符（U+2028）和段落分隔符（U+2029）。前三者区分大小写，允许内部普通空格。license.id 须为下文定义的单个许可标识，内部也禁止空白。
组件名称、版本、版权、许可表达式、license.name、spdxVersion、通报时间及参与评分校验的 method 均去除首尾空白。bomFormat 和 distribution_mode 按原文精确匹配。
每个组件可加布尔扩展 notice_present、eol、deprecated，缺省均为 false。

SPDX 的 licenseDeclared 和 licenseConcluded 去除首尾空白后，非空值都必须符合 ASCII 表达式语法，包括未采用的值。仅将 ASCII 的 NONE 和 NOASSERTION 视为占位值，忽略大小写。认定值缺失、为空或为占位值时采用声明，否则采用认定值并保留其大小写。采用认定值时，与非空声明忽略大小写比较，仍有差异则提示 DECLARATION_DIFF。声明缺失、为空或为占位值时提示 MISSING_LICENSE。

CycloneDX 的 licenses 元素须在 {"expression":"MIT OR Apache-2.0"} 和 {"license":{"id":"MIT"}} 两种形式中选一，多项按 AND 处理。
license 中的 id 和 name 必须且只能提供一个。name 仅在完整匹配下表的已知 ASCII 许可标识时保留，否则记为 NOASSERTION，不从自由文本提取关键字。licenses 缺失或为空数组时提示 MISSING_LICENSE。

可选漏洞字段均为数组，缺省为空。

- 两种格式均可加 advisories，元素仅含 id、ref、cvss。前两项为字符串，ref 指向组件 ID。
- CycloneDX 还可用 vulnerabilities，元素含字符串 id、非空 affects 对象数组（每项含 ref）及非空 ratings 对象数组。
  每项只要含 score 就必须通过下述分值校验，即使 method 不参与取最大值也一样。含 score 的项若提供 method，须为非空字符串。仅在 method 省略或为 CVSSv2、CVSSv3、CVSSv31、CVSSv4（区分大小写）时参与取最大值，至少要有一个这样的分值。无 score 的对象跳过。
  可选 published、updated 使用 YYYY-MM-DDTHH:MM:SS 加 Z 或 ±HH:MM，秒后可带 1 至 6 位小数。更新时间不得早于发布时间。
- 通报 ID 在两组中全局唯一。同一通报的 ref 不重复，须能解析。多组件通报只计一次。只传已确认适用的通报，不推断影响范围或处置状态。
- cvss 和 score 为 0 至 10 的普通十进制 JSON 数或十进制字符串，最多 100 位小数，均拒绝科学计数法和布尔值。字符串须完整匹配 `-?[0-9]+(?:\.[0-9]+)?`，不含空白。Decimal 原值比较，ROUND_HALF_UP 上下文，无预先舍入。输出定点字符串，所有零值统一为 "0"。

## 拟议规则与边界

许可标识须完整匹配 `[A-Za-z0-9][A-Za-z0-9.:-]*\+?`，分类时忽略大小写。表达式支持括号及大写 WITH、AND、OR，优先级依次降低。这三个大写运算符为保留词。用普通空格或制表符分词，括号单独成词，每个表达式最多 256 个词元。
WITH 只能紧跟单个许可标识，后接一个匹配 `[A-Za-z0-9][A-Za-z0-9.-]*` 的非保留词，保留基础许可风险并提示 EXCEPTION。OR 提示 CHOICE，须留存分支选择证据。分类和材料提示覆盖所采用表达式的所有分支。

|条件|处理|
|---|---|
|MIT、Apache-2.0、BSD、BSD-0/2/3-Clause、0BSD|Permissive|
|LGPL-2.0/2.1/3.0、MPL-1.0/1.1/2.0|Weak Copyleft，WARN COPYLEFT|
|GPL-2.0/3.0、AGPL-3.0|Strong Copyleft，WARN COPYLEFT。三种 GPL 家族均支持 -only、-or-later、+ 后缀|
|Proprietary、LicenseRef-Proprietary|Proprietary，WARN PROPRIETARY|
|其余标识、NONE、NOASSERTION、缺失|Unknown，WARN UNKNOWN_LICENSE|
|组件每个可选路径均触发模式限制|CRITICAL MODE_CONFLICT。网络模式限制 AGPL，闭源二进制限制 GPL 和 AGPL，开源模式无此限制|
|全清单每种组合都含 Apache-2.0 和 GPL-2.0-only（含旧名 GPL-2.0）|CRITICAL LICENSE_CONFLICT|
|版权空缺或 NONE/NOASSERTION，或含 Apache-2.0 且未确认 NOTICE|WARN MISSING_COPYRIGHT 或 MISSING_NOTICE|
|缺版本、内部空白、下述通配或范围符号、独立的 x 段、-SNAPSHOT 后缀、latest/dev/main/master/head/stable/next/any/unknown/none/noassertion/snapshot|WARN UNPINNED|
|eol 或 deprecated 为真|WARN EOL 或 DEPRECATED|
|0 ≤ CVSS < 7.0|Other，无评分提示|
|7.0 ≤ CVSS < 9.0|High，WARN CVSS_HIGH|
|9.0 ≤ CVSS ≤ 10|Critical，CRITICAL CVSS_CRITICAL|

默认视为同一交付组合。仅检查表内冲突，模式与组合分别判定，不求联合最优解。未验证链接方式、修改情况、例外效力、实际署名内容或上游是否提供 NOTICE。
缺通报或状态标记不证明安全或仍受维护。

版本锁定为启发式检查，关键字、后缀和以点分隔的 x 段忽略大小写。包含 `* ~ ^ < > = | , [ ] ( )` 中任一符号或内部含 Python `str.isspace()` 识别的空白均提示 UNPINNED，包括普通空格、制表符和不换行空格（U+00A0）。因此 `1.0 - 2.0` 用普通空格或不换行空格分隔时结果一致。
对 [1.2,2.0) 等两端为点分十进制整数的括号区间逐段比较，末尾补零。括号内侧和逗号两侧可含上述空白。下限大于上限时拒绝，两端相等时仅双闭区间有效。有效区间仍提示 UNPINNED。其他范围不判顺序。

## JSON 输出

- policy、disclaimer、format（SPDX 或 CycloneDX）、distribution_mode 为字符串。thresholds 含 critical、high 两个定点字符串。
- verdict 为 BLOCK（有 CRITICAL）、REVIEW（仅 WARN）或 PASS（无提示）。severity_counts 含 Critical、High、Other 三个整数。
- components 数组每项含字符串 ref、name、version（缺失为空串），及字符串数组 expressions（采用的表达式）、classes、codes、advisories（通报 ID）。
- advisories 数组每项含字符串 id、cvss、severity 及字符串数组 refs。
- alerts 数组每项含 ref（整体冲突为 null）、level、code、message。组件按代码去重，除表列 CRITICAL 外均为 WARN。

## 资源索引

- engine.py 提供 CLI、规则和脱敏演示。
- test_engine.py 提供单元测试、文档样例验证和进程内 CLI 测试。输入夹具存放在内存中，无需创建临时文件或启动子进程。
- SKILL.md 说明接口、策略与适用边界。
