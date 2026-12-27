---
name: bid-collusion-meta-checker
display_name: 招投标防围标串标自检、文档元数据雷同与跨篇重复率红线核验器
version: "1.0.0"
description: Offline screening of bidder fingerprints, document metadata, price patterns and paragraph overlap.
description_zh: 在投标前交叉核对脱敏设备与上传记录，检查元数据、报价规律和文本重复风险。
examples_zh:
  - "检查不同投标记录是否共用设备、上传地址或证书。"
  - "核验文档修订残留、报价规律和跨篇长段重复率。"
---

# 招投标防围标串标自检、文档元数据雷同与跨篇重复率红线核验器

仅供辅助筛查，未提供的字段未核验。结果不构成最终审计结论或串标认定，请复核原始材料。
全部规则和阈值均为 **拟议 / PENDING_POLICY_PARAM**。共享出口、通用模板和统一采购要求可能产生相同记录。

## 运行

Python 3.10+ 标准库，在仓库根目录执行。将下方示例保存为当前目录的 input.json 后可运行第三条。

```shell
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
使用 `--strict-exit` 时任一 CRITICAL 返回 2，只有 WARNING 或无告警返回 0。省略时有效输入返回 0。参数或输入错误返回 1，错误写入标准错误。用 `-h` 或 `--help` 查看帮助。
上面三条预期依次返回 2、0、0。

## 输入示例

```json
{
  "bidders": [
    {
      "id": "A",
      "price": "81000.50",
      "diskSerial": "SYN-A",
      "metadata": {"author": "编制组甲", "hiddenComments": false, "revisions": true},
      "paragraphs": ["采集前按器物表面材质划分作业批次，记录光照条件和扫描路径，并在每批结束后复核模型纹理完整性。"]
    },
    {
      "id": "B",
      "price": 82200,
      "metadata": {"lastModifiedBy": "编制组乙"},
      "paragraphs": ["建立独立的存档模型与展示模型清单，逐件登记原始点云、处理版本、质量抽检记录及交付介质编号。"]
    }
  ]
}
```

示例仅 A 触发 REVISIONS，两篇共有长段为 0，重复率为 0.00%。

## 输入约定

UTF-8 JSON（允许 BOM），根对象仅含 bidders 数组，1 至 100 条，每条代表一方的一篇文档。各层拒绝未知键、重复键和 null。只用脱敏代号，保留需要比对的一致性。未知值请省略。
除正文外的文本限单行 256 字符，文本不可空白或含空字符。

|记录字段|类型与要求|
|---|---|
|id|必填唯一字符串，完整匹配 `[A-Z][A-Z0-9_-]{0,31}`|
|price|必填元金额，JSON 数值或字符串，0 至 1000000000000000，整数部分 1 至 16 位，最多两位小数，禁止指数，负零归零|
|paragraphs|必填非空字符串数组，每项一段，全文至少含一个规范化后的字母、汉字或数字|
|mac|可选字符串，12 位十六进制，连续、每两位统一用冒号或短横分隔、或每四位用点分隔|
|uploadIp|可选 IPv4 或 IPv6 字符串，不含区域标识，映射 IPv4 地址按 IPv4 比较|
|diskSerial、motherboardId、caSerial|各为可选字符串，英文字母数字组之间可用单个点、下划线、冒号或短横连接，分隔符保留，拒绝 unknown、none、null|
|metadata|可选对象，author、lastModifiedBy、company、tool 为可选字符串，hiddenComments、revisions 为可选 JSON 布尔值|

## 核验规则与边界

文本及指纹先做 Unicode NFKC、首尾去空白和 casefold，id 和金额单独校验。MAC 去分隔符，IP 按标准地址比较。正文另仅保留 isalnum 字符，忽略规范化后为空的段落。

|条件|结果与告警代码|
|---|---|
|同一指纹字段至少两方一致|CRITICAL，COLLISION_MAC、COLLISION_DISKSERIAL、COLLISION_MOTHERBOARDID、COLLISION_UPLOADIP、COLLISION_CASERIAL|
|跨方作者或最后修改者相同（含交叉匹配）、单位相同|WARNING，SHARED_EDITOR、SHARED_COMPANY|
|任一元数据文本完整命中默认值|WARNING，DEFAULT_METADATA|
|隐藏批注或修订标志为真|WARNING，HIDDENCOMMENTS、REVISIONS|
|正文或元数据文本疑似含完整手机号、带区号固话或邮箱|WARNING，CONTACT，每篇最多一次|
|少于三方、至少三方同价|分别无报价预警、WARNING EQUAL_PRICE|
|任意三个不同价位 a < b < c，b−a = c−b 或 a > 0 且 b² = ac|分别 WARNING ARITHMETIC、FIXED_PERCENT，逐三元组列出对应各方，按精确金额判断|
|篇内任意长度的相同非空规范段|WARNING，INTRA_DUPLICATE，每段首次后每次计一，不增加跨篇权重|
|规范段长度 < 40、= 40、> 40|分别排除、纳入、纳入跨篇集合|
|每对文档共有去重长段数 ÷ 双方较小去重长段数 × 100，< 20%、= 20%、> 20%|前两者无红线，后者 CRITICAL OVERLAP。以未舍入值比较，分母为零时不可计算且不触发|

默认值集合为 admin、administrator、user、default、owner、windows user、office user、normal.dotm、normal.dot、默认用户、管理员、默认模板。
只核验已提取的结构化字段，不解析原始办公文件、脚本或附件。联系方式按单行格式启发式识别，可能漏报或误报。长段只做整段匹配，无法识别改写或拆段。

## 输出

JSON 根对象包含以下字段，Markdown 按风险、文档与跨篇结果分节。金额和百分数采用 Decimal、ROUND_HALF_UP，以两位小数字符串展示，百分数字段不含百分号。

|字段|含义|
|---|---|
|policy、disclaimer|拟议参数标识和辅助筛查声明，字符串|
|min_chars、min_bidders、limit_pct|跨篇最短字符数（整数）、报价规律最少方数（整数）、重复率上限（字符串）|
|documents|按输入顺序的对象数组，每项含 id、price 字符串及 unique_long 去重长段数、duplicate_count 篇内重复次数两个整数|
|pairs|按输入顺序两两组合的对象数组，每项含 ids 双方代号数组、shared 共有数和 base 分母两个整数、overlap_pct 字符串或 null、exceeded 布尔值|
|alerts|对象数组，每项含 level（WARNING 或 CRITICAL）、code、message 三个字符串及 ids 涉及代号数组。无告警为空数组|
