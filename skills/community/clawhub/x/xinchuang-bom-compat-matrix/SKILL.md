---
name: xinchuang-bom-compat-matrix
display_name: 信创一云多芯（鲲鹏/飞腾/海光/兆芯/龙芯）CPU-OS-数据库-中间件全栈兼容矩阵核验器
version: "1.0.0"
description: Check declared native builds, mutual certification references and domestic BOM shares across CPU architectures.
description_zh: 按部署栈核验原生架构、互认证据与非国产依赖，计算数量及成本国产替代率。
examples_zh:
  - 核查多芯迁移清单中的非原生驱动及隐含依赖
  - 按组件对列出待补互认证书，复核国产化比例
---

# 信创全栈兼容矩阵核验

适用于投标 BOM 复核、迁移前适配排查、证据补齐。仅依申报信息辅助核验，不构成最终审计结论或认证证明。全部判定规则和比例下限均为**拟议 / PENDING_POLICY_PARAM**。

## 运行

Python 3.10+，仅标准库。在技能目录执行，示例输入保存为 bom.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input bom.json --format json --strict-exit
```

必选且互斥的来源为 `--demo`（模拟两栈，含严重风险及警告，索引均为虚构示例代号）或 `--input <path.json>`（UTF-8，可带 BOM）。可选 `--format json|md` 默认 json，`-h` 或 `--help` 查看帮助。有效报告通常返回 0，启用 `--strict-exit` 后存在 CRITICAL 返回 2，仅 WARNING 或无风险仍返回 0。参数错误、文件不可读或输入无效返回 1，错误写入标准错误。

## 输入示例

下列申报仅演示字段，索引为模拟代号。预计退出 0，数量 6、总成本 150.00 元，双项 100.00%，六行 PASS。

```json
{
  "min_pct": "80.00",
  "stacks": [{
    "id": "S",
    "components": [
      {"id":"C","role":"cpu","product":"龙芯","domestic":true,"qty":1,"unit_cost":100},
      {"id":"O","role":"os","product":"UOS","native":["LoongArch"],"domestic":true,"qty":1,"unit_cost":20,"proofs":{"C":"Demo-OC"}},
      {"id":"D","role":"db","product":"openGauss","native":["LoongArch"],"domestic":true,"qty":1,"unit_cost":20,"proofs":{"O":"Demo-DO"}},
      {"id":"M","role":"middleware","product":"BES","native":["LoongArch"],"domestic":true,"qty":1,"unit_cost":10,"proofs":{"O":"Demo-MO","D":"Demo-MD"}},
      {"id":"J","role":"jdk","product":"Runtime-A","native":["LoongArch"],"domestic":true,"qty":1,"unit_cost":0,"proofs":{"O":"Demo-JO","M":"Demo-JM"}},
      {"id":"B","role":"browser","product":"Browser-A","native":["LoongArch"],"domestic":true,"qty":1,"unit_cost":0,"proofs":{"O":"Demo-BO"}}
    ]
  }]
}
```

## JSON 输入约束

拒绝重复键及未列字段。字段除注明可选外均必填。标识区分大小写，限 ASCII 字母开头，后接字母、数字、下划线、点或短横线，总长 1–64，排除 nan、inf、infinity、none、null、unknown（忽略大小写）。数值用普通十进制 JSON 数或字符串，最多 32 字符，字符串形式为可选负号、整数部分及可选小数部分，限 ASCII 数字。拒绝布尔型数值、指数、非有限数。允许范围内的负零归零。

- 根对象含 stacks 数组（1–100 栈），可选 min_pct 为两项共同下限，单位 %，0–100，最多两位小数，默认 80（拟议 / PENDING_POLICY_PARAM）。
- 栈对象含 id（栈间唯一标识）和 components 数组（6–1000 条）。核心角色各一条，dependency 可多条。不同部署或不同版本组合分栈，各栈填写实际分摊数量和成本。
- 组件对象含 id（所有栈内全局唯一标识，与栈 ID 独立）、role、product（见表）、domestic（JSON 布尔值，按申报国产属性）、qty（1–1000000000，无小数位）、unit_cost（元，0–1000000000000，最多两位小数）。
- 除 cpu 禁填 native 外，其余组件必须给出 native 数组，列出本次可用原生构建，限 ARM64、x86_64、LoongArch，不重复，空数组表示无原生构建。仅 dependency 必填且允许 parent，值为同栈核心软件 ID。
- proofs 可选，默认 {}，键为下表所需对端的组件 ID，值为互认证书索引标识。仅接受表中指定方向和对象，缺证时省略对应键。cpu 仅可省略或给空对象。

|role|product|互认证据对端|
|---|---|---|
|cpu|鲲鹏、飞腾映射 ARM64，海光、兆芯映射 x86_64，龙芯映射 LoongArch|无|
|os|Kylin、UOS、openEuler|cpu|
|db|DM8、KingbaseES、OceanBase、openGauss|os|
|middleware|TongWeb、BES|os、db|
|jdk|产品标识|os、middleware|
|browser|产品标识|os|
|dependency|依赖标识，如驱动或本地库|parent|

## 规则和边界

按所有组件含依赖的 qty 求和，成本按 qty × unit_cost 累加。两项均以对应国产小计 × 100 除以总计。Decimal 按未舍入值交叉相乘判断，展示时 ROUND_HALF_UP 保留两位。国产属性与适配结果独立统计。

|条件|结果|
|---|---|
|数量率或成本率 < min_pct|分别 CRITICAL LOW_QTY、LOW_COST|
|比例 = 或 > min_pct|该项通过|
|总成本 = 0|WARNING ZERO_COST，跳过成本下限|
|目标架构不在 native 内|CRITICAL ISA_MISMATCH|
|dependency 的 domestic 为 false|CRITICAL FOREIGN_DEPENDENCY，其他非国产项仅影响比例|
|缺任一对端索引|每组件一条 WARNING MISSING_PROOF，列出缺证对象|

## 输出

JSON 根对象含 title、policy、disclaimer（三个文本）、min_pct、summary、matrix、alerts。数量为整数字符串，金额和百分数为两位小数字符串，百分数不含百分号。

- summary 对象含 total_qty、domestic_qty、total_cost、domestic_cost、qty_pct、cost_pct，零成本时 cost_pct 为 null。
- matrix 按栈和组件输入顺序逐行列出 stack_id、component_id、role、product、target（目标 ISA）、native（cpu 为单项目标数组）、domestic、qty、cost（行金额）、proofs、missing_peers（缺证 ID 数组）、risk（组件最高等级 CRITICAL、WARNING 或 PASS，不含整体比例风险）。
- alerts 为数组，每项含 level（CRITICAL 或 WARNING）、code（见表）、message（中文）、stack_id、component_id（整体提示两个 ID 均为 null）。无提示为空数组。md 展示同一报告的国产替代率、风险提示和迁移风险矩阵。

本工具仅适用于表中架构约定。不会扫描二进制、发现未填报依赖、验证证书真伪与有效期，或推断版本、ABI、性能和实机兼容性。请按实际构建及证据填报并另行复测。
