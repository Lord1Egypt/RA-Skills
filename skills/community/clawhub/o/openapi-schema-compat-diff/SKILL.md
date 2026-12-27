---
name: openapi-schema-compat-diff
display_name: 政务与企业 RESTful API / OpenAPI 接口变更破坏性检测（Breaking Change）与规范审计器
version: "1.0.0"
description: Offline OpenAPI 3 contract diff and candidate governance checks for release reviews.
description_zh: 离线比较两版接口契约，定位破坏性变更并检查候选版认证、限流、版本和敏感查询参数。
examples_zh:
  - 发布前检查移除的方法、响应字段和新增必填项
  - 复核接口弃用声明与查询参数脱敏风险
---

# 政务与企业 RESTful API / OpenAPI 接口变更破坏性检测（Breaking Change）与规范审计器

用于接口发布评审、联调回归和静态治理巡检。仅供静态审查辅助，不构成最终审计结论。以下治理口径、阈值与风险分级均为**拟议 / PENDING_POLICY_PARAM**，需结合实际契约复核。

## 命令行

在仓库根目录使用 Python 3.10+，无需安装依赖。将下方 JSON 保存为 case.json 即可运行第三条命令。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input <path.json>`。可选 `--format json|md` 默认 md，`--strict-exit` 默认关闭，`-h` 或 `--help` 查看帮助。成功输出至标准输出。输入、文件或参数错误向标准错误输出诊断并返回 1。启用严格模式且有 CRITICAL 返回 2，其余成功情况返回 0。第一条命令预期返回 2。

## 输入示例

```json
{
  "baseline": {
    "paths": {
      "/v1/forms": {
        "get": {"x-public": true, "x-rate-limit": 60, "responses": {"200": {}}}
      }
    }
  },
  "candidate": {
    "paths": {
      "/v1/forms": {
        "get": {
          "x-public": true,
          "x-rate-limit": 60,
          "deprecated": true,
          "parameters": [{"in": "query", "name": "category", "schema": {"type": "string"}}],
          "responses": {"200": {}}
        }
      }
    }
  }
}
```

第三条命令返回 0，产生一条 REQUEST_OPTIONAL 和一条 DEPRECATED。

## 输入契约

UTF-8 JSON 可带 BOM。顶层对象只含必填的 baseline 和 candidate。禁止重复键、非有限数字。标识符须非空、可打印且首尾无空白。布尔标记只接受 JSON 布尔值。两版均使用以下 OpenAPI 子集，也可提供相同结构的 REST 契约摘录。

- 文档必填 paths 对象，允许空映射表示无接口。可选 openapi 为 3.0.x 或 3.1.x 版本字符串，省略按 3.0.0 解析。可选 components、security、x-rate-limit。路径以 / 开头，不含空白、查询串和片段。每个路径至少一个小写 get、post、put、patch、delete、head、options 或 trace。可附 parameters、summary、description、servers 与 x- 扩展。
- 操作必填非空 responses。可选 operationId 在单版内唯一，可选 parameters、requestBody、deprecated、security、x-public、x-rate-limit。布尔标记默认 false。responses 以 100 至 599 的三位字符串、1XX 至 5XX 或 default 为键，值为响应对象，可省略 content。请求体必须有 content，可选 required。content 为非空媒体类型映射，每项是对象，schema 省略视为空模式。
- parameters 为对象数组，必填 name、in、schema，可选 required、deprecated。in 限 query、path、header、cookie。path 必填 required=true。同层按 in 和 name 去重，header 忽略大小写。操作同键参数整体覆盖路径参数。
- schema 为对象。可选 type 限 object、array、string、number、integer、boolean、null，缺省从 properties 或 items 推断，否则视为未声明。properties 为字段到子模式的映射，items 为元素模式。required 是无重复的已声明属性名数组，enum 是非空无重复 JSON 标量数组。支持 deprecated。minimum/maximum 为数值，minLength/maxLength、minItems/maxItems、minProperties/maxProperties 为非负整数，下界可等于上界。十进制精确比较，负零归零，布尔枚举与数字区分。
- 对应位置可用仅含 $ref 的对象引用本地 #/components/ 下 schemas、parameters、requestBodies、responses、securitySchemes 各组的单个成员。拒绝外部、循环、失效引用及 allOf、anyOf、oneOf、not、if、prefixItems、const。单版最多展开 50000 个模式节点，深度受 Python 递归限制。
- security 为对象数组，每个对象将认证方案名映射到字符串数组。components.securitySchemes 按名称声明 type，支持 http（需 scheme）、apiKey（需 name 和 in，限 query、header、cookie）、oauth2、openIdConnect、mutualTLS。操作 security 覆盖文档值。x-rate-limit 为正整数，操作值覆盖文档值。

## 规则与边界

按原始路径和方法配对，新增或删除操作不展开内部差异。相同操作按参数键、媒体类型和嵌套属性比较，数组递归至 items。只检查候选版治理。

|条件|级别与代码|
|---|---|
|移除或新增操作|CRITICAL OPERATION_REMOVED 或 INFO OPERATION_ADDED|
|请求参数或属性从无或可选变为必填，请求体变为必填|CRITICAL REQUEST_REQUIRED、BODY_REQUIRED|
|新增可选参数、属性或可选请求体格式|INFO REQUEST_OPTIONAL|
|类型不同（含未声明与已声明），新增枚举限制或旧枚举有值丢失|CRITICAL TYPE_CHANGED、ENUM_NARROWED|
|枚举集合相等、仅扩展或取消限制|无枚举告警|
|响应属性移除或新增|CRITICAL RESPONSE_REMOVED 或 INFO RESPONSE_ADDED|
|原有请求或响应媒体类型消失|CRITICAL REQUEST_MEDIA_REMOVED、RESPONSE_MEDIA_REMOVED|
|旧状态覆盖范围缩小，按精确码、类别、default 顺序匹配 100 至 599，按声明对去重|CRITICAL STATUS_REMOVED|
|操作、匹配操作下的参数、配对模式新标记弃用|WARN DEPRECATED|
|非 x-public 操作未声明认证、空数组、存在匿名分支或引用未定义方案|WARN AUTH_MISSING|
|缺少 x-rate-limit，值小于 1 或非整数为输入错误，等于或大于 1 的整数通过|WARN RATE_LIMIT_MISSING|
|路径未以 /vN 或 /api/vN 完整段开头，N 为无前导零正整数|WARN VERSION_MISSING|
|query 名称忽略大小写并去掉连字符、下划线、点后完整命中下列词表|WARN PII_QUERY|

词表为 phone、mobile、telephone、phonenumber、mobilephone、mobilenumber、email、emailaddress、idcard、idcardno、idcardnumber、idnumber、nationalid、ssn、passport、password、手机号、身份证号、邮箱。masked_phone 等带额外标记的名称不命中。名称只能提示风险，无法验证实际值是否脱敏。

## 输出与限制

JSON 顶层 policy 为“拟议 / PENDING_POLICY_PARAM”，disclaimer 为“仅供静态审查辅助，不构成最终审计结论。”，counts 对象含整数 CRITICAL、WARN、INFO，alerts 为按路径与方法排序后依规则生成的数组。每项均含字符串 level、code、path、method（大写）、location（操作内相对位置，空串代表整个操作，参数按位置和名称定位，路径段按 JSON Pointer 转义）、message（中文）。Markdown 展示相同分级、定位和汇总。

只读本地输入，不访问接口。请先脱敏路径与字段名。工具不执行完整 OpenAPI 合规校验，未列出的文档、操作及模式元数据通常忽略。范围仅校验合法性，不比较变化。不分析请求参数删除、响应必填性、读写方向、格式、可空性、鉴权流程、实际限流效果或业务语义。新增子树只报告入口变化。无命中仍需人工复核。
