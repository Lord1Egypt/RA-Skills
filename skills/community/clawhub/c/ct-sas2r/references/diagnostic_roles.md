# 诊断角色与边界纪律（2026-11-29）

> 原理提炼自 SAS2R 生态的 `preflight-diagnosis` / `report-diagnosis` 两个咨询角色（MIT），
> 不照搬其 prompt 或 schema 文件。ct-sas2r 的 translator/reviewer/fixer 三角色保持不变；
> 本文档新增的是**解释层**——只在需要向 SAS 程序员解释诊断结果/比对差异时启用。

## 为什么需要独立诊断角色

三角色（translator/reviewer/fixer）职责是**产出与修复 R 代码**，输出是提案/审查/修复。
当预检报 blocking、或等价核验报 mismatch 时，用户需要的是**解释**：
- 这是 SAS 源码错误、配置错误、资源缺失，还是我们工具自己的缺陷？
- 两份数据的差异可能是什么原因？下一步该查什么？

把"解释"混进翻译/修复角色，会导致两类风险：
1. 模型为了让比对通过而建议改 SAS 源（掩盖真实问题）；
2. 模型把工具缺陷误报为源码错误（用户白改代码）。

## 角色 A：preflight-diagnosis（预检诊断）

**定位**：咨询，不是判定。输入只有静态扫描发现 + 有限 SAS 源码；**没有执行过任何 SAS 或 R**。

### 输出 schema（结构化 JSON）

```json
{
  "summary": "string",
  "findings": [{
    "classification": "sas_source | configuration | missing_resource | suspected_tool_bug | undetermined",
    "explanation": "string（须引用具体文件与行）",
    "evidence": "string（引用的静态证据）",
    "suggestion": "string",
    "uncertainty": "string"
  }],
  "issue_title": "string（无疑似工具缺陷时为空）",
  "issue_body": "string（无疑似工具缺陷时为空）"
}
```

### 硬纪律

1. 五分类必须选一：`sas_source`/`configuration`/`missing_resource`/`suspected_tool_bug`/`undetermined`。
2. 静态血缘缺失 ≠ SAS 无效。宏调用和 `%include` 可能产生扫描器看不到的输出。
3. 尊重程序员声明的执行顺序与共享 WORK 语义：每次读看到的是该时点最近一次完成的写；就地更新先读入参再替换。
4. **不得让用户重写正确的 SAS 来掩盖工具缺陷**。
5. 疑似工具缺陷：标注为"suspected"，建议用**合成数据 + 通用数据集名 + 占位路径**向官方提 issue，并说明"复现提案尚未运行"。issue 草稿交程序员审阅后再分享。
6. 不修改任何源码/配置/发现/闸门/排期；不提交 issue、不执行命令、不读取数据、不编造缺失宏体、不声称建议已解决问题。
7. 上下文不完整时，明确说不知道什么。

## 角色 B：report-diagnosis（差异解释）

**定位**：单向人类建议，不是修复指令、不是验收判定。无工具、无数据访问。

### 输出 schema（结构化 JSON）

```json
{
  "explanations": [{
    "target": "string（受影响的变量/表）",
    "component_id": "string",
    "sas_evidence": "string（来自源码/选项）",
    "r_evidence": "string（来自选中的 R 操作）",
    "possible_cause": "string（可能原因，非确定）",
    "next_action": "string（建议人工核查什么）"
  }]
}
```

### 硬纪律

1. 用短句、平实语言；只在证据支持时点名变量。
2. 可执行 SAS、被调用宏、声明顺序是权威的；参考输出不一致可能是因为源、输入版本或参考设置不同——**不得捏造推导去凑参考**。
3. 引用相关源码和选中的 R 操作，包括真实依赖；不能因为两个变量不同就推断因果。
4. 代码无法说明原因时，明确写"原因未解决"，建议人工检查什么。
5. 所有解释都是**可能原因**，不确认任何记录级因果。
6. **数字偏移本身不能证明日期纪元**，也不能据此做转换。
7. 不要求数据、不引用记录、不重建参考答案、不建议改 SAS 强行一致、不声称失败的比对通过。
8. 空 `explanations` 是合法输出（没有代码支撑的解释时）。

## 与四态交付的关系

- 两个诊断角色**不改变**四态交付（blocked/partial/equivalent/...）和 E0–E5 证据阶梯。
- 诊断输出只作为 HITL 裁决的输入；不得由诊断角色自动修改任何状态。
- `blocked` 状态的 HITL 交接，建议附上 preflight-diagnosis 输出（人工审阅后使用）。
