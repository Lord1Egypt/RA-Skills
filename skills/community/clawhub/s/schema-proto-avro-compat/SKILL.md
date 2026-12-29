---
name: schema-proto-avro-compat
display_name: "JSON Schema / Protobuf / Avro 数据契约演进前向/后向/全兼容破坏性变更校验器"
version: "1.1.0"
description: "Offline directional compatibility checks for event schema pairs and CI gates."
description_zh: "离线对比新旧事件契约，定位读写兼容风险和字段治理问题。"
---
# 数据契约演进检查

适用于事件总线、Kafka Schema Registry 提交前检查和数据管道升级。仅为静态辅助工具，非最终审计结论，发布前请复核真实读写样本。命名、文档、弃用及门禁策略均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

从仓库根目录运行，后两条读取用户提供的 UTF-8 文件。输入源二选一，输出默认 json，另支持 md。`-h` 或 `--help` 显示帮助。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input pair.json --avro-union-first-match --strict-exit
python -X utf8 scripts/engine.py --input pair.json --format json --strict-exit
```

第三条仅适用于 AVRO，启用联合默认值的顺序匹配。最后一条适用于以下任一对象。内置样例包含告警和阻断项，前两条命令分别返回 2、0。第一个文件样例因新增必填字段而 BLOCK。

```json
{
  "format": "JSON_SCHEMA", "mode": "BACKWARD",
  "baseline": {"type":"object","properties":{},"additionalProperties":false},
  "candidate": {"type":"object","title":"Event","namespace":"demo.bus","properties":{"kind":{"type":"string","description":"事件类别"}},"required":["kind"],"additionalProperties":false}
}
```

第二个样例中读端可将 int32 扩大到 int64，结果为 PASS。

```json
{
  "format":"PROTOBUF","mode":"BACKWARD",
  "baseline":{"name":"Event","field":[{"name":"count","number":1,"type":"TYPE_INT32"}]},
  "candidate":{"name":"Event","package":"demo.bus","field":[{"name":"count","number":1,"type":"TYPE_INT64","doc":"数量"}]}
}
```

第三个样例删除了旧读端无默认值的字段，结果为 BLOCK。

```json
{
  "format":"AVRO","mode":"FORWARD",
  "baseline":{"name":"Event","type":"record","fields":[{"name":"kind","type":"string"}]},
  "candidate":{"name":"Event","type":"record","fields":[]}
}
```

## 输入约定

根对象仅含四个必填键。format 取 JSON_SCHEMA、PROTOBUF 或 AVRO。mode 取 BACKWARD（旧写新读）、FORWARD（新写旧读）或 FULL（双向）。baseline 与 candidate 分别为旧、新契约对象。拒绝重复 JSON 键和未知结构字段。字段名、Protobuf 消息名、Avro 类型名与枚举符号均为单段标识符，匹配 `[A-Za-z_][A-Za-z0-9_]*`。显式包名和 Avro namespace 由一个或多个标识符以点连接。下文的非空字符串要求去除首尾空白后仍有内容。

CLI 接受 UTF-8（可带 BOM）。CLI 与 audit() 均检查所有字符串（含键、说明、枚举和默认值），禁止 C0、DEL、C1（U+0000–001F、U+007F–009F）及孤立代理码位，转义后也会检查。字符串外允许 JSON 标准空白。JSON 数字用 Decimal 解析，接受 Decimal 可表示的有限科学计数法，整数按数值判断。拒绝 NaN、Infinity、-Infinity，布尔值不能充当数字。

### JSON_SCHEMA

- 每个节点必填 type，取 object、array、string、integer、number、boolean、null 之一或非空无重复数组。可带字符串 description、非空字符串 title、布尔 deprecated、任意 default。根可带非空字符串 namespace 和 $id。default 仅为注解。
- object 可带 properties（名称到节点的映射）、required（已声明属性的无重复名称数组）、additionalProperties（布尔，默认 true）。array 可带 items 节点。类型数组中的约束须对应至少一个类型。
- string 支持非负整数 minLength、maxLength，按 Unicode 码点数计长。纯 string 可同时声明 enum（非空无重复字符串数组），仅保留长度在区间内的枚举值。数值支持有限 minimum、maximum。均为闭区间，上下界倒置、整数区间不含整数或枚举与长度区间交集为空均为输入错误。

### PROTOBUF

- 单消息描述对象必填 name 及 field 数组（也接受 fields），可带 package、syntax（proto2 默认或 proto3）、reservedName（无重复名称数组）、reservedRange（按序不重叠的整数 start、end 对象数组，左闭右开，范围 [1,536870912)）。
- 也可用文件对象，必填 messageType（仅一个含 name、field 及可选 reservedName、reservedRange 的消息），可带非空字符串 name、package、syntax。
- 字段必填 name、整数 number、type。支持 int32/int64、uint32/uint64、sint32/sint64、fixed32/fixed64、sfixed32/sfixed64、bool、string、bytes、float、double、message、enum。仅 message、enum 必填 typeName（点分标识符，可有前导点）。
- 可带 label（默认 optional，可选 repeated 或 proto2 的 required）、jsonName（标识符）、字符串 doc、布尔 deprecated 或 options 对象（仅可含布尔 deprecated，两处不可同时声明弃用）。type 和 label 只接受上述小写值或带对应前缀的全大写值，如 TYPE_INT32、LABEL_OPTIONAL。INT32、TYPE_int32、LABEL_optional 等均为输入错误。
- 有效 JSON 名称优先取显式 jsonName，省略时移除字段名中的下划线，并将紧随下划线的小写字母转成大写，如 event_id 对应 eventId。同一消息内有效 JSON 名称按大小写精确比较，显式、推导或两者之间重名均为输入错误。

### AVRO

- 根为 record 或 enum，必填 type、name，可带 namespace、字符串 doc。record 必填 fields 数组，字段必填 name、type，可带字符串 doc、布尔 deprecated、匹配类型的 default。enum 必填非空无重复标识符数组 symbols，可带其中一个符号作为 default。
- 字段类型可为内联 record、enum、array（必填 items）、map（必填 values）、原语字符串、仅含 type 的原语对象或非空联合数组。联合禁止直接嵌套联合，同一原语、array 容器、map 容器各至多出现一次。不同全名的命名类型可共存。
- record 和 enum 的 name 为单段标识符。省略 namespace 时继承外层命名空间，每份契约内声明全名必须唯一。任何命名空间均禁止将原语名 null、boolean、int、long、float、double、bytes、string 用作类型名。允许用 array、map、record、enum、fixed、union 命名，命名类型可与同名容器同时出现在联合中。
- 字段默认值递归校验。null、boolean、string 按 JSON 类型匹配，bytes 要求字符串每个码点不超过 255，enum 要求已声明符号。int、long 分别要求有符号 32、64 位整数。float、double 只检查有限数值的绝对值不超过 `(2^24−1)×2^104`、`(2^53−1)×2^971`，不模拟二进制舍入。array 检查每个元素，map 检查对象的每个值，record 拒绝未知键且仅可省略自带默认值的字段。
- 默认沿用更严格的联合默认值规则，值必须匹配第一个分支。指定 `--avro-union-first-match` 时，按 Avro 1.12 的顺序选取首个能接受默认值的分支，全部不匹配才报输入错误。例如 `["string","null"]` 的默认值为 `null` 时，默认返回 1，启用选项后合法。选项作用于新旧契约及嵌套默认值，不改变读写解析顺序。其他格式使用此选项返回 1。

## 规则与边界

|检查|判断|
|---|---|
|JSON 类型与范围|读端需覆盖写端类型和区间。number 包含 integer。number 的上下界相等且为整数时按该整数单点比较，因此 [7,7] 可双向互读，[7,8] 从 number 读入 integer 报 TYPE_NARROWED。integer 的下限向上、上限向下取整，零统一为正零。读端下限大于写端下限、上限小于写端上限或新增有效边界报 RANGE_NARROWED。|
|JSON 字符串|读端无枚举时，按写端有效枚举的最短和最长长度或写端长度区间判断，超界报 RANGE_NARROWED。例如 abc、abcd 扩至长度 [1,10] 可通过 BACKWARD。读端有枚举时需覆盖写端全部有效枚举值，否则报 ENUM_NARROWED。无枚举的写端仅在 maxLength 为 0 且读端接受空串时通过枚举检查。|
|JSON 对象与数组|读端新增必填报 REQUIRED_ADDED，关闭开放对象报 OBJECT_CLOSED，拒绝写端已声明属性报 PROPERTY_REJECTED。对开放写端未声明的可选键或未限制的数组元素新增实际约束分别报 OPEN_PROPERTY、ITEMS_CONSTRAINED。公共属性和元素递归比较。|
|JSON 任意值|覆盖 object、array、string、number、boolean、null 六类且无实际约束时等价于任意值，额外列出 integer 不影响结果。允许 minLength 为 0、开放对象及递归接受任意值的可选属性或 items。缺少 null、设置数值边界或最大长度、正的最小长度、必填属性、关闭对象或限制子节点都会缩小范围。|
|Protobuf 保留项|编号 1 到 536870911 可用，19000 到 19999 禁用。越界、字段名或编号重复、与本版保留名或保留号冲突为输入错误。任何模式下，候选字段使用基线保留号（RESERVED_REUSED）或保留字段名（RESERVED_NAME_REUSED）均阻断，各命中一次。保留名按原字段 name 比较。|
|Protobuf 字段绑定|按所选读写方向检查。同名字段改号报 FIELD_RENUMBERED，包含可选字段，即使候选已保留旧号也阻断。例如 v 从 1 改为 2，FULL 在 BACKWARD 定位 `$.v#2`，在 FORWARD 定位 `$.v#1`。同号异名另报 TAG_REUSED，互换编号可同时触发两种规则。|
|Protobuf JSON 名称|按所选读写方向精确比较有效 JSON 名称，省略 jsonName 与显式写出相同推导值等价。同号同名但有效 JSON 名称改变报 JSON_NAME_CHANGED。不同字段名、不同编号复用同一有效 JSON 名称报 JSON_NAME_REUSED，即使类型相同或旧号已保留也阻断。例如 x#1 int32 改为 z#2 bool 且 jsonName 为 x。同名改号的这对字段只报 FIELD_RENUMBERED，不重复报 JSON_NAME_REUSED。|
|Protobuf 语义|按相同编号比较。线型变化报 WIRE_CHANGED。同线型仅接受同类型同引用、同系列 int/uint/sint 从 32 到 64、string 到 bytes，其他变化报 SEMANTIC_TYPE。写端缺少读端必填字段的编号报 REQUIRED_ADDED，同号字段改为必填或重复性改变报 CARDINALITY。|
|Protobuf 引用|message 和 enum 的 typeName 去掉一个可选前导点后按大小写逐字比较，不补 package，不解析作用域或导入。包 demo 中 `.Event` 与 `Event` 视为相同，包 bus 中 `.bus.Event` 与 `Event` 在 FULL 下双向报 SEMANTIC_TYPE。实际解析可能受前导点和嵌套作用域影响，需用编译器核对。|
|Avro 字段|读端独有字段无 default 报 NO_DEFAULT。因此新增影响 BACKWARD，删除影响 FORWARD。显式合法 null 算默认值。|
|Avro 类型|record、enum 分别按种类和不含命名空间的短名匹配。仅改变命名空间不阻断。记录按字段名比较，忽略写端独有字段。array 元素及 map 值递归比较。原语接受同型、int → long → float → double 及跨级提升、string 与 bytes 互转。读枚举缺符号且无枚举默认值报 ENUM_REMOVED。|
|Avro 联合解析|逐一检查写端分支。读端按声明顺序选首个类型匹配的分支，再递归检查，失败不回退。例如写端 a.R 遇到读端 [b.R, a.R]，先检查 b.R，缺字段且无默认值仍报 NO_DEFAULT。写联合分支无匹配报 UNION_BRANCH_REMOVED，其他类型不匹配报 TYPE_NARROWED。|
|Avro 相同契约自比较|同种类、同短名的联合分支可能让完全相同的契约也返回 BLOCK。例如两端 Event.v 依次声明枚举 a.Flag（仅符号 A）和 b.Flag（仅符号 B），均无枚举默认值。写端 b.Flag 在读端先匹配 a.Flag，后者不接受 B。FULL 在 `$.v<b.Flag>` 分别报一次 BACKWARD 和 FORWARD 的 ENUM_REMOVED。|
|治理|候选根命名空间缺失或各段不符合小写下划线规范报 NAMESPACE，根类型名缺失或不符合 `[A-Z][A-Za-z0-9]*` 报 TYPE_NAME。JSON Schema 取 namespace 和 title，Protobuf 取 package 和消息名。字段名不符合小写下划线规范 `[a-z][a-z0-9]*(_[a-z0-9]+)*` 报 FIELD_NAME，字段说明缺失或仅含空白报 MISSING_DOC，字段标记弃用报 DEPRECATED。Protobuf 消息全名改变报 MESSAGE_NAME，删除字段后未保留编号报 UNRESERVED。以上均为告警。|

## 输出及限制

JSON 输出含 format、mode、verdict（PASS 或 BLOCK）、compatible（布尔）、policy、disclaimer（字符串）及 findings 数组。每项含 level（WARNING 或 CRITICAL）、direction（BACKWARD、FORWARD、BOTH 表示复用基线保留号或保留名、GOVERNANCE 表示治理）、code（规则标识）、path（以 $ 开始的定位串）、message（中文说明）。Protobuf 消息级路径为 `$`，字段级路径统一为 `$.字段名#编号`，例如 `$.count#1`。方向检查定位读端，保留项复用和字段治理定位候选字段，UNRESERVED 定位被删除的基线字段。Markdown 展示门禁和明细。

JSON Schema 与 Avro 字段路径按名称逐层追加，数组元素及 Avro map 值追加 `[]`，Avro 写端联合分支追加尖括号包围的全名或类型。任一 CRITICAL 即 BLOCK。正常执行返回 0，指定 --strict-exit 且 BLOCK 返回 2。参数或输入错误返回 1，诊断写入标准错误。

只检查上述子集及单对版本，不访问注册中心。Protobuf 的 JSON 检查仅覆盖有效名称的唯一性、同号同名字段的键变更及跨号复用，不模拟完整的 ProtoJSON 类型映射或解析行为。未覆盖引用解析、复杂组合、别名、逻辑类型、oneof、外部消息或枚举内部变化及历史传递兼容。按静态约束保守判断，开放属性、同号改名、联合及多约束交互可能需人工复核。只使用脱敏输入。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI 和内置样例。
- `test_engine.py` 提供边界、文档示例与命令行回归测试。
