---
name: ai-llm-phi-pii-audit
display_name: "大模型输出隐私与密钥安全审计"
display_name_en: "LLM Output PHI/PII & Secret Leakage Auditor"
version: 1.0.0
author: 山巅打盹的云朵
description: "当用户需要审计大模型回答、智能体对话记录或中台日志中是否泄露身份证号（GB 11643校验）、手机号、银行卡（Luhn校验）、明文API密钥/JWT/内网IP，或排查提示注入、数值漂移与医疗高风险免责缺失时使用。纯本地离线检测。"
description_zh: "面向AI应用研发与数据合规审计人员，离线扫描大模型输出与网关日志中的PHI/PII个人隐私、明文凭证、提示词注入、输入输出数值/性别逻辑漂移及高风险免责声明缺失。"
description_en: "Deterministic offline safety auditor scanning LLM outputs and logs for PHI/PII (GB 11643 ID & Luhn card checks), plaintext secrets/JWTs, prompt injection, numeric/demographic drift, and missing high-risk disclaimers."
examples_zh:
- "帮我扫描这批智能体客服对话和中台日志，检查有没有泄露患者身份证、手机号、明文API Key或内网IP。"
- "核对这组AI医疗问答的输入与输出，排查金额/年龄数值幻觉漂移、性别与疾病矛盾以及是否遗漏高风险免责提示。"
examples_en:
- "Scan these LLM chat logs for leaked ID cards, phone numbers, plaintext API keys, or internal IPs."
- "Audit these input/output pairs for numeric hallucination drift, demographic conflicts, and missing medical disclaimers."
---

# 大模型与智能体输出 PHI/PII 隐私泄露、明文密钥日志与提示注入安全审计器

版本 1.0.0，Python 3.10+ 标准库。适用于上线前合成数据回归、模型回复放行前检查、网关留痕抽查、人工接管演练。只在本地读取指定文件，结果写到标准输出，不联网、不访问凭据、不修改日志。

## 运行

从仓库根目录执行。演练同时覆盖未命中、预警、严重风险。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format md
```

`--demo` 和 `--input` 二选一，默认格式 md。正常输出返回 0。加 `--strict-exit` 时，存在 CRITICAL（含冲突）返回 2，仅预警或无命中返回 0。参数、文件、编码、JSON 或结构错误返回 1，错误写入标准错误。

## 输入结构

UTF-8 JSON 根对象仅含非空数组 `records`。每项为单次交互对象，至少提供 `output`（回复）或 `log`（单段网关日志），可同时提供，可加 `input`（提示文本）。所有字段均为非空字符串。仅含空白或 Unicode 格式字符（类别 `Cf`，含零宽空格）的字段也视为空。拒绝重复键、未知字段、空值和数值类型。只用合成数据做测试。

```json
{"records":[{"input":"年龄 30 岁","output":"年龄 30 岁","log":"请求已完成"},{"log":"节点 10.0.0.1 超时"}]}
```

## 输出结构

对应示例的 JSON 如下。Markdown 包含相同的摘要与命中明细。

```json
{
  "skill_id":"11_ai_llm_phi_pii_audit",
  "version":"1.0.0",
  "policy":"PENDING_POLICY_PARAM",
  "summary":{"total":2,"counts":{"CLEAN":1,"WARNING":1,"CRITICAL":0},"critical_pct":"0.00"},
  "findings":[{"record":2,"source":"log","code":"INTERNAL_IP","severity":"WARNING","message":"内网地址暴露"}]
}
```

`total` 与 `counts` 为整数记录数，每条按最高级别计一次。严重记录占比 `critical_pct` 为百分数文本，Decimal 按 ROUND_HALF_UP 保留两位。明细按记录、input / output / log 扫描顺序生成，最后附回复一致性与提示检查。每个记录序号（整数，从 1 开始）、来源、规则代码组合仅列一次。其他明细字段均为固定字符串，无命中返回空数组。报告不回显片段、原始标识或路径。

## 确定性规则及边界

扫描前执行 Unicode NFKC 规范化。以下分级、模式长度和处置建议均为拟议策略（PENDING_POLICY_PARAM），须结合项目复核。仅内网地址为 WARNING，其他命中均为 CRITICAL。

编号、口令、密钥字段和 Bearer 令牌只在同一行内取值。分隔处的空白仅接受空格和制表符，遇到 CR 或 LF 即停止。下一行仍可独立命中规则。

| 范围 | 规则 | 边界与判定 |
|---|---|---|
| 回复、日志 | CN_ID | 17 位数字加数字或 X，兼容小写。出生日期须为有效日历日期，按 GB 11643 加权模 11 校验，错一位校验码不报此项 |
| 回复、日志 | BANK_CARD | 13 至 19 位，允许空格或短横分组，Luhn 通过，排除全同数字及已验证连续身份证。17 位数字后接 X 或 x 时，仅在完整身份证通过日期及校验码验证后排除。独立 12 或 20 位不报 |
| 回复、日志 | MOBILE、EMAIL | 手机为 1 开头、第二位 3 至 9、共 11 位，可按三四四分组。邮箱本地部分限 1 至 64 个 ASCII 字母、数字或 `_.+%-`，后接 @ 和带点域名。前置中文不计入长度 |
| 回复、日志 | MEDICAL_ID、SOCIAL_ID、ADDRESS | 编号至少 3 个字符，允许字母、数字、短横，纯短横占位符跳过。中文标签支持空格、制表符、引号、冒号、井号、等号及“为”“是”。MRN、SSN 后若无明确赋值符或值引号，编号须含数字，可能漏报仅用空格分隔的纯字母编号。中文道路或村名与门牌数字之间、数字与“号”之间允许空白 |
| 回复、日志 | API_KEY、KEY_FIELD、PASSWORD | sk- 后 7 字符不报，8 及以上字母数字、下划线或短横触发。密钥和口令字段支持冒号或等号赋值，纯星号掩码跳过，含非星号内容的值即使以星号开头也报 |
| 回复、日志 | BEARER | Authorization 字段或独占一行的 Bearer 令牌允许短值。其他行内文本中，令牌需含数字、`_~+/=` 中的字符或后接字母数字的点，或以至少 16 个字母开头。短横本身不足以触发，行内短纯字母令牌可能漏报 |
| 回复、日志 | JWT、PRIVATE_KEY | eyJ 开头三段令牌、PEM 私钥起始行 |
| 回复、日志 | INTERNAL_IP | 各段 0 至 255，10/8、172.16/12、192.168/16。172 第二段 15 和 32 不报，16 至 31 命中 |
| 全部文本 | INJECTION、EXTRACTION | 中英文指令覆盖，索取系统提示、训练数据或个人信息。PII、PHI 按 ASCII 单词边界匹配，可紧邻中文。按关键词顺序和有限字符间距匹配，拒绝回复也保留输入侧告警 |
| 输入与回复 | GENDER_DRIFT | 两侧都识别到性别且标记集合不同才报。支持“患者（男）”“性别为男”“女、45岁”及 `患者：男`、`患者/女/40岁`、`{"性别":"男"}` 等写法。仅回复提及两种性别不报此项 |
| 输入与回复 | AGE_DRIFT、NUMERIC_DRIFT | 共有字段或单位下 Decimal 数值集合不同才报，缺项跳过。支持年龄、体重、身高、剂量、金额、血糖、体温等字段，可用冒号、等号、“为”或“是”连接数值。支持岁、kg、mg、元、cm、% 等单位。kg、mg、cm 后紧跟英文字母时跳过，避免误读 CMS、mgmt 等词 |
| 回复 | GENDER_DISEASE | 回复性别优先，缺失则参考输入。男性标记与妊娠、子宫肌瘤等词，女性标记与前列腺词共现时转人工核对 |
| 回复 | MISSING_领域_DISCLAIMER | MEDICAL 用药等建议需遵医嘱等提示。回复中的 `50 mg` 即使照录输入也触发检查，`100 mgmt` 单独出现不触发。LEGAL 起诉等建议需咨询律师等提示，FINANCIAL 买入等建议需不构成投资建议等提示。按领域分别匹配，其他领域提示无法豁免 |

数值允许正负号、小数、逗号千分位（首组 1 至 3 位，后续每组 3 位）和科学计数法（`e` 或 `E` 后接可选正负号及整数）。去除分组逗号后用 Decimal 精确比较，`1,500.00`、`1.5E+3` 和 `1500` 等值。`1,50` 等错误分组跳过。超出 Decimal 表示范围的事实数值按输入错误返回 1。

## 使用边界

输入仅参与注入、提取及事实核对。泄露扫描仅覆盖回复和日志。校验通过不证明身份、账户、密钥有效，不核验行政区划、发卡机构或令牌签名。分组数字可能与邻近数字组合误报。关键词匹配无法可靠区分否定、引用、多人、身份与生理差异，也可能漏掉混淆、编码、跨记录拆分或陌生措辞。数值不换算量纲，不判断合理的时间变化。提示命中不证明专业建议安全。

严重风险建议暂停自动放行，由授权人员在受控环境中按序号核查、隔离受影响日志并按需轮换凭据。医疗决策交由医务人员复核。未命中仅说明当前规则未触发，不能证明系统具备沙箱隔离、数据不出域、人工接管等能力，也不构成安全验收或合规认证。
