---
name: branch-codeowners-merge
display_name: "代码分支保护与合并审批核验"
version: "1.0.0"
description: "Audit one offline merge snapshot for ordered ownership, independent reviews, required checks and bypasses."
description_zh: "离线核验一次合并的文件归属、有效审批、必需检查与绕过例外。"
---
# 代码分支保护与合并审批核验

适用于合并复盘、分支保护抽查、规则变更模拟。全部规则和门槛（包括输入覆盖值）均为**拟议 / PENDING_POLICY_PARAM**。
仅作离线辅助工具，须由专业人员复核，不构成最终审计结论。

## 使用示例

在仓库根目录使用 Python 3.10+，仅依赖标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input snapshot.json --format json --strict-exit
python -X utf8 scripts/engine.py --input - --format md
```

`--demo` 和 `--input` 必选其一。后者读取 UTF-8 JSON 文件（可带 BOM），`-` 表示标准输入。
`--format` 可选 json 或 md，默认 md。参数或输入无效时错误写入 stderr，退出 1。
有效输入默认退出 0。开启 `--strict-exit` 后有 CRITICAL 退出 2，仅 WARN 或无预警退出 0。演示含两种风险。

以下为 snapshot.json。预期有效审批人仅 dev_b，审批数为字符串 "1"，无预警，严格模式退出 0。

```json
{
  "branch": "main",
  "author": "dev_a",
  "head_at": 10,
  "merged_at": 20,
  "paths": ["src/module.py"],
  "rules": [
    {"pattern": "*", "owners": ["dev_c"]},
    {"pattern": "/src/", "owners": ["dev_b"]}
  ],
  "eligible": ["dev_b", "dev_c"],
  "reviews": [
    {"id": "r1", "reviewer": "dev_c", "at": 9, "state": "APPROVED"},
    {"id": "r2", "reviewer": "dev_b", "at": 12, "state": "APPROVED"}
  ],
  "min_reviews": 1,
  "require_owners": true,
  "required_checks": ["build"],
  "checks": [{"name": "build", "at": 15, "status": "SUCCESS"}]
}
```

## 输入契约

根对象及子对象仅可含下列字段，除注明可选外均必填。拒绝重复键。
所有字符串非空、无首尾空白、无 C0、DEL、C1、行段分隔符或孤立代理码。
ID 使用 `[A-Za-z0-9_][A-Za-z0-9_.-]*`，区分大小写。ID 数组内部不得重复。
数量及时序用非负整数或同形字符串，可带全零小数，整数和小数部分各最多 36 位。
拒绝布尔数值、指数、非有限值。Decimal 按 ROUND_HALF_UP 规范化，负零归零。

|字段|类型与约束|
|---|---|
|branch / author|目标分支相对路径 / 作者 ID|
|head_at / merged_at|最新提交与合并的同一时基序号，前者不得晚于后者|
|paths|非空不重复的变更文件相对路径数组。相对路径用 / 分段，禁空段、点段、双点段和反斜线|
|rules|按优先顺序输入对象数组，每项含 pattern 字符串和 owners 个人 ID 数组|
|eligible|具备审批资格的个人 ID 数组|
|reviews|按 at 严格递增的对象数组，每项含唯一 id、reviewer（均为 ID）、at、state，可选 dismissed_at（撤销序号，介于审批与合并之间，含两端）|
|reviews[].state|APPROVED、CHANGES_REQUESTED 或 COMMENTED|
|required_checks|不重复的必需检查名称字符串数组|
|checks|每个名称最多一条最终记录，对象含 name 字符串、at 和 status（SUCCESS、FAILURE 或 PENDING）|
|min_reviews|可选，独立审批人数下限，拟议默认 1|
|require_owners|可选，是否强制逐文件负责人审批，布尔，拟议默认 true|
|bypass|可选，出现即表示实际使用绕过，含 actor ID、authorized 布尔、reason 字符串|

除 paths 外数组均可为空。所有 at 不得晚于 merged_at。序号相同时视作提交已发生、合并尚未结束。

## 规则与边界

模式区分大小写，最后命中者整体覆盖，空 owners 清除归属。无斜线时匹配任意层文件名。
带斜线从根开始，可有一个前导 /。末尾 / 匹配目录下所有文件。
单星号匹配段内任意长度，问号匹配段内一个字符，独立双星号跨零或多段，末尾双星号至少覆盖文件名。
模式主体遵循相对路径约束，禁开头 ! 或 #、方括号及段内嵌双星号。输入为结构化规则，无注释语法。

每人仅取最后一条非评论决定，旧决定不因撤销恢复。有效同意同时计入总人数和该人负责的所有文件。
检查名称精确匹配，忽略非必需检查的结果。绕过不消除其他风险。

|条件|结果与告警码|
|---|---|
|审批或检查 at < head_at / = / >|过期 / 当次有效 / 当次有效，仍须核验状态与资格|
|人数 < min_reviews / = / >|INSUFFICIENT_REVIEWS / 达标 / 达标|
|仍有效的要求修改|CHANGES_REQUESTED|
|无归属|UNCOVERED，关闭强制归属时为 WARN|
|强制归属且有负责人但无人有效同意|OWNER_APPROVAL_MISSING|
|必需检查缺失、过期、失败、待定|CHECK_MISSING、CHECK_STALE、CHECK_FAILURE、CHECK_PENDING|
|已授权 / 未授权绕过|BYPASS_EXCEPTION（WARN） / UNAUTHORIZED_BYPASS|

表中告警除标注 WARN 外均为 CRITICAL。审批过期本身只记录原因。未达标时另报人数或归属缺口。

## 输出契约

JSON 根对象固定包含以下字段。Markdown 展示对应风险、文件归属、审批明细和必需检查。

- title、policy、disclaimer、branch 均为字符串，分别表示标题、拟议标记、声明和目标分支。
- min_reviews、review_count 为无小数部分的十进制字符串，require_owners 为布尔，approved 为排序后的有效审批人 ID 数组。
- reviews 为原序对象数组，含 id、reviewer、result。评论为 COMMENTED，旧决定为 SUPERSEDED。
  最新决定依次判为 DISMISSED、STALE、AUTHOR、INELIGIBLE，均不适用时保留 APPROVED 或 CHANGES_REQUESTED。
- files 为原序对象数组，含 path、pattern（未命中为 null）、owners、approved_by（后两项为 ID 数组）。
- checks 按必需名称顺序输出对象数组，含 name 和 result（MISSING、STALE 或输入状态）。
- bypass 为原绕过对象或 null。alerts 为对象数组，含 level、code 和 target 字符串，目标依次按风险类别取分支、审批 ID、路径、检查名或绕过人 ID。

## 资源索引

- `engine.py` 提供命令行、演示及报告。
- `test_engine.py` 提供 unittest 边界和进程测试。

仅核验调用方提供的分支策略与快照，须预先展开团队、统一身份并确认检查属于目标提交。
不连接仓库，不验证凭据、时间真实性或授权依据，不模拟特定平台的全部模式语法。
