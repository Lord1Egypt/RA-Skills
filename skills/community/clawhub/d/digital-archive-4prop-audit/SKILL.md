---
name: digital-archive-4prop-audit
display_name: 政务与高校数字档案四性检测（真实/完整/可用/安全）批次移交核验器
version: "1.0.0"
description: Screen digital archive transfer manifests for authenticity, integrity, usability and security.
description_zh: 逐件比对移交清单和文件检测数据，列出四性异常、批次通过率及接收或拒收建议。
examples_zh:
  - 核对移交前的摘要、页数和附件差异
  - 排查公开批次混入涉密材料及扫描分辨率不足
---

# 政务与高校数字档案四性检测（真实/完整/可用/安全）批次移交核验器

适用于 DA/T 92 相关移交准备、退回整改复查和批量入库前筛查。以下全部口径均为**拟议 / PENDING_POLICY_PARAM**，包括格式白名单、300 DPI、签名要求、密级隔离与整批拒收规则。仅依据输入清单辅助筛查，非最终审计或验收结论，不代表逐条标准符合性认定。

## 运行

Python 3.10+，仅使用标准库。在本技能目录运行，将下面的输入示例保存为 batch.json。

```console
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input batch.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。`-h` 或 `--help` 显示帮助。正常输出到 stdout，默认返回 0。加 `--strict-exit` 时任一 CRITICAL 返回 2，纯 WARNING 或无异常返回 0。参数、读取、解析或结构错误始终返回 1，错误写入 stderr。演示含三件，分别正常、仅警告、四性均有严重问题，通过率 66.67%，上述演示命令依次返回 2 和 0。

## JSON 输入示例

```json
{
  "batch_type": "公开",
  "records": [
    {
      "metadata": {
        "code": "样例甲",
        "title": "移交登记表",
        "creator": "归档组",
        "date": "2024-02-29",
        "retention": "永久",
        "classification": "公开"
      },
      "algorithm": "SHA-256",
      "digest": "abababababababababababababababababababababababababababababababab",
      "manifest_digest": "ABABABABABABABABABABABABABABABABABABABABABABABABABABABABABABABAB",
      "signature_present": true,
      "declared_format": "PDF-A",
      "file_format": "PDF-A",
      "declared_pages": 2,
      "actual_pages": 2,
      "attachment_refs": ["附表"],
      "attachment_files": ["附表"],
      "scanned": true,
      "dpi": "300",
      "virus_scan_passed": true
    }
  ]
}
```

文件使用 UTF-8，可带 BOM。根对象只有 batch_type（公开或受限）与 records（非空对象数组）。每件按示例提供所有字段，仅 dpi 可省略，metadata 对象内允许缺项以便报告。各层拒绝重复键、额外键、null、类型错误。文本须为单行字符串，不接受控制字符或孤立代理码。仅著录值和附件标识去首尾空白。除摘要值外，文本比较区分大小写。

|字段|类型与来源|
|---|---|
|metadata|对象。code 档号、title 题名、creator 责任者、date 日期、retention 保管期限、classification 密级，均为字符串|
|algorithm / digest / manifest_digest|字符串。双方共用算法名、上游实测摘要、清单登记摘要|
|signature_present / virus_scan_passed|布尔值。电子签名存在、查毒通过|
|declared_format / file_format|字符串。著录格式和上游鉴定格式|
|declared_pages / actual_pages|非负整数值。著录与实际页数|
|attachment_refs / attachment_files|非空标识字符串组成的数组，分别给出本件引用与实存附件，无附件填空数组|
|scanned / dpi|布尔值标明是否含扫描页。dpi 为所有扫描页及两个方向的最低分辨率，非负十进制值|

页数和 dpi 可用 JSON 数字或十进制字符串，整数部分 1 至 12 位，可带 1 至 6 位小数，页数小数部分须全零。仅接受 ASCII 数字，负零归零，拒绝其他负数、布尔值、指数、非有限数、前置加号和空白。非扫描件如提供 dpi 也校验数值。

## 拟议规则与边界

除 YEAR_ONLY 为 WARNING 外，下表异常均为 CRITICAL。逐件保留全部适用告警，按输入顺序定位。

|维度|通过条件与异常代码|
|---|---|
|真实性|算法仅 SHA-256、SM3，否则 ALGORITHM。两摘要均须恰好 64 位十六进制，否则 DIGEST_FORMAT。格式有效后忽略大小写比对，不等为 DIGEST_MISMATCH|
|真实性|签名标志为假报 SIGNATURE_MISSING。著录与实测格式不一致报 FORMAT_MISMATCH|
|完整性|六项缺失或空白分别报 MISSING_CODE、MISSING_TITLE、MISSING_CREATOR、MISSING_DATE、MISSING_RETENTION、MISSING_CLASSIFICATION。非空档号重复的所有件均报 DUPLICATE_CODE|
|完整性|有效公历 YYYY-MM-DD 通过，仅有效年份 YYYY 报 YEAR_ONLY，其他非空日期报 INVALID_DATE|
|完整性|实有页数小于或大于著录数均报 PAGE_MISMATCH，相等通过比对。实有零页另报 NO_PAGES，非扫描 WAV、XML 例外|
|完整性|同件两列表各自不得重复，否则 DUPLICATE_ATTACHMENT。引用减实存为 MISSING_ATTACHMENT，实存减引用为 ORPHAN_ATTACHMENT，两差集均为空才通过差异检查，顺序不限|
|可用性|实测格式仅 OFD、PDF-A、TIFF、XML、WAV，否则 UNSUPPORTED_FORMAT。扫描件缺 dpi 报 MISSING_DPI，低于 300 报 LOW_DPI，等于或高于 300 通过。非扫描件不比较阈值|
|安全性|查毒标志为假报 VIRUS_SCAN_FAILED。密级仅公开、内部、秘密、机密、绝密，缺失或未知报 UNKNOWN_LEVEL。公开批次中已知非公开级别报 ISOLATION，受限批次允许全部已知级别|

## JSON 输出

|字段|含义|
|---|---|
|title / policy / disclaimer|技能标题、拟议标记、辅助筛查声明，均为字符串|
|min_scan_dpi / allowed_formats|最低 DPI 字符串及允许格式字符串数组|
|batch_type / verdict|批次类型字符串及 ACCEPT（建议接收）或 REJECT（建议拒收）|
|total / passed / failed|总件数、通过件数、未通过件数，均为整数|
|pass_rate_pct|通过件数乘 100 除以总件数，Decimal 按 ROUND_HALF_UP 保留两位的字符串，不含百分号|
|results|逐件对象数组，每件含从 1 开始的整数 index、布尔值 passed、数组 alerts|
|results[].alerts[]|对象含四个字符串，property 为真实性、完整性、可用性或安全性，level 为 WARNING 或 CRITICAL，code 为上表代码，message 为中文说明|

无 CRITICAL 的件计为通过，同一件多项异常只计一次失败。任一件失败即 REJECT，直接比较件数，避免舍入掩盖失败。示例应为 ACCEPT，total 和 passed 均为 1，failed 为 0，pass_rate_pct 为 "100.00"，首件 alerts 为空。Markdown 展示相同批次结论和逐件异常。

## 局限

输入应由可信系统从原件和清单分别提取并脱敏。引擎不读取原件、不重算摘要、不验签、不鉴定格式、不执行查毒，也不验证保管期限依据、附件内容、受限环境授权或实际隔离措施。著录与文件一致性限于格式和页数。报告用序号定位，请保留输入顺序供复核。
