---
name: software-delivery-accept-kit
display_name: "软件项目终验交付物齐全度、源代码/文档/测试缺陷关闭率与知识产权移交清单核验器"
version: "1.0.0"
description: "Audit software delivery inventories, defect closure, test results, license declarations and warranty dates offline."
description_zh: "离线核对终验材料、摘要清单、缺陷与测试门槛、许可声明及质保日期。"
---
# 软件终验交付核验

适用于交付预检、整改复核和终验材料归档。仅供辅助核验，不构成最终审计或验收结论。全部规则、默认值与覆盖后的门槛均为**拟议 / PENDING_POLICY_PARAM**，须按合同复核。

## 运行

Python 3.10+，仅用标准库。在本技能目录运行。将下面的示例保存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 文件` 必选其一。可选 `--format json|md`，默认 md。用 `-h` 或 `--help` 查看帮助。有效输入默认退出 0，加 `--strict-exit` 后 CRITICAL 退出 2，OK 和 WARNING 仍为 0。参数、文件或数据错误写入标准错误，退出 1。演示含缺培训记录、缺接口摘要、P1 未清零、用例未达标，前两条命令依次退出 2、0。

## 输入示例

以下为刻意缺项的模拟数据，第三条命令退出 2。齐全度为 90.91%，缺少培训记录，缺陷与用例均恰好达标，摘要只覆盖两项。

```json
{
  "artifacts": ["repo", "tag", "build", "deployment", "ops", "schema", "dictionary", "api", "test_report", "ip_transfer"],
  "sha256": {
    "repo": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "tag": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  },
  "defects": {"total": 20, "closed": 19, "p0_open": 0, "p1_open": 0},
  "tests": {"total": 50, "passed": 49},
  "thresholds": {"closure_pct": "95", "pass_pct": "98"},
  "licenses": [{"id": "lib_a", "license": "MIT", "compliant": true}],
  "warranty": {"acceptance": "2026-06-01", "start": "2026-06-01", "end": "2027-05-31"}
}
```

## 输入约定

UTF-8 JSON 对象，可带 BOM。各层禁止重复键和未知字段。除标明可选外均必填。数量及百分数可用有限 JSON 数字或普通十进制字符串（可带负号，小数点两侧须有数字），禁止布尔值，负零归零。数量为 0 至 999999999999999 的整数。

|字段|类型与含义|
|---|---|
|artifacts|已交付 ID 字符串数组，区分大小写，不可重复。固定全集为 repo 源码仓库、tag 发布标签、build 构建脚本、deployment 部署手册、ops 运维手册、schema 数据库结构、dictionary 数据字典、api 接口规范、test_report 测试报告、training 用户培训记录、ip_transfer 知识产权移交清单|
|sha256|可选对象，键为上述 ID，值为摘要字符串。省略视为缺清单|
|defects|对象。total 总数，closed 已关闭，p0_open 未关闭阻断级，p1_open 未关闭严重级。后三项互斥，和不得超过总数，差额为其他未关闭缺陷|
|tests|对象。total 用例总数，passed 通过数，不得超过总数|
|thresholds|可选对象。closure_pct 和 pass_pct 分别可选，百分数 0 至 100，最多六位小数（忽略末尾零）|
|licenses|可选数组。省略或 null 为缺清单，空数组明确声明无第三方组件。每项含 id（ASCII 字母开头，其余为 ASCII 字母、数字、下划线或短横线，忽略大小写唯一）、license（ASCII 字母或数字开头，其余还可含点、加号、下划线和短横线），均为 1 至 64 字符的字符串，另含布尔值 compliant|
|warranty|对象。acceptance 终验日、start 质保首日、end 质保末日，均为真实日历日期字符串 YYYY-MM-DD|

## 判定边界（拟议 / PENDING_POLICY_PARAM）

|项目|规则与告警代码|
|---|---|
|齐全度|已交付项数除以 11，缺任何一项均报 ITEM_MISSING|
|摘要|空清单报 MANIFEST_MISSING。非空清单缺已交付项报 HASH_MISSING，非 64 位十六进制报 HASH_INVALID，有摘要却未交付报 HASH_CONFLICT|
|许可|缺表报 LICENSE_MISSING，compliant 为 false 报 LICENSE_RISK|
|严重缺陷|各为 0 通过，大于 0 分别报 P0_OPEN、P1_OPEN|
|关闭率|closed / total 默认至少 95%，低于报 CLOSURE_PCT_LOW。总数为零报 NO_DEFECTS（WARNING）|
|通过率|passed / total 默认至少 98%，低于报 PASS_PCT_LOW。总数为零报 NO_TESTS|
|质保|首日早于或晚于终验日报 START_CONFLICT，末日早于首日报 END_CONFLICT，同日有效|

除 NO_DEFECTS 外表内告警均为 CRITICAL。比例用 Decimal 交叉相乘判断，等于或高于门槛通过，显示百分数用 ROUND_HALF_UP 保留两位。仅查结构化申报，不解析自由文本，不读取仓库、验证实际文件内容、重算摘要、确认授权效力或推断质保时长。

## JSON 输出

|字段|内容|
|---|---|
|title、policy、disclaimer|标题、拟议标记、辅助工具声明，均为字符串|
|status|最高等级字符串 CRITICAL、WARNING 或无告警时 OK|
|thresholds|实际使用的 closure_pct、pass_pct 十进制字符串|
|completeness_pct|齐全度百分数字符串|
|checklist|固定顺序数组，每项含字符串 id、label（中文名）、布尔 present、摘要格式状态 sha256（valid、missing、invalid）|
|defects、tests|同输入计数字段，输出为整数字符串，分别增加 closure_pct、pass_pct 百分数字符串，分母为零时为 null|
|licenses、warranty|沿用输入结构，缺许可表输出 null|
|alerts|数组，每项含字符串 level（CRITICAL 或 WARNING）、code（见上表）、message（中文提示），无告警时为空数组|

Markdown 展示相同核验结果，按风险、交付、质量、许可与质保分组。
