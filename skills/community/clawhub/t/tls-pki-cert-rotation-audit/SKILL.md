---
name: tls-pki-cert-rotation-audit
display_name: "X.509 / TLS 证书链有效性、弱签名算法、SAN 覆盖与轮换日历到期风险审计器"
version: "1.0.0"
description: "Audit certificate dates, issuer links, signature and key metadata, SAN coverage and shared wildcard exposure offline."
description_zh: "离线复核证书库存、服务绑定与轮换风险，输出中文报告或 JSON。"
---
# 证书库存与轮换审计

适用于换证排期、上线前绑定核对和存量清查。仅为辅助工具，不构成最终审计结论。
所有策略均为**拟议 / PENDING_POLICY_PARAM**，固定在引擎内，398 天仅为本模型示例阈值，不代表现行强制要求。

## 使用示例

Python 3.10+，在技能目录执行。将下方输入保存为 UTF-8 的 inventory.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input inventory.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。`--format json|md` 默认 md。
正常生成报告返回 0。加 `--strict-exit` 后存在 CRITICAL 返回 2，仅 WARN 或无告警仍返回 0。
参数、文件或输入无效返回 1，错误写入标准错误。演示严格模式返回 2，以下样例返回 0。

```json
{
  "audit_date": "2026-01-01",
  "certificates": [
    {
      "id": "R", "role": "root", "subject": "CA", "issuer": "CA",
      "issuer_id": null, "not_before": "2025-01-01", "not_after": "2030-01-01",
      "signature": "SHA256withRSA", "key_type": "RSA", "key_bits": 2048
    },
    {
      "id": "L", "role": "leaf", "subject": "gateway", "issuer": "CA",
      "issuer_id": "R", "not_before": "2025-12-01", "not_after": "2026-06-01",
      "signature": "SHA-256", "key_type": "ECDSA", "key_bits": 256,
      "ocsp": true, "san_dns": ["api.example.com"], "san_ips": ["192.0.2.1"]
    }
  ],
  "services": [
    {"id": "api", "cert_id": "L", "critical": true, "tier": "edge",
     "hosts": ["api.example.com", "192.0.2.1"]}
  ]
}
```

## 输入契约

仅接受列出的字段，禁止重复键。顶层 audit_date 为审计日，certificates、services 为非空对象数组。
日期均为 YYYY-MM-DD 日历日。标识符匹配 `[A-Za-z][A-Za-z0-9_-]{0,63}`，区分大小写，id 在各自数组内唯一。

|证书字段|说明|
|---|---|
|id, role|标识符，角色为 leaf、intermediate 或 root|
|subject, issuer|非空可打印字符串，禁止首尾空白，使用预先统一格式的名称|
|issuer_id|上级证书标识符或 null，根须为 null，断链进入报告|
|not_before, not_after|生效日严格早于到期日|
|signature|忽略 ASCII 大小写，摘要为 MD5、SHA1、SHA224、SHA256、SHA384、SHA512，字母与数字间可加短横线。可前置 RSA、ECDSA 或 RSASSA-PSS 加分隔符，之后可加 with 和分隔符（各分隔符为单个空格、短横线或下划线）。可后接 withRSA、withRSAEncryption 或 withECDSA|
|key_type, key_bits|RSA 或 ECDSA，位数为 1 至 1048576 的整数值 JSON 数字，禁止指数、布尔值和非有限值|
|ocsp, crl|可选布尔值，标记对应吊销元数据是否存在，默认 false|
|san_dns, san_ips|可选 DNS 和 IP 字符串数组，默认空，各自规范化后不可重复|

服务必填 id、cert_id（指向 leaf）、critical（布尔值）、tier（安全层标识符）、hosts（非空主机字符串数组，规范化后不重复）。
DNS 限 ASCII 字母、数字和短横线，标签首尾为字母或数字，长度 1 至 63，末标签不能纯数字。
忽略大小写和单个末尾点，规范化后最长 253 字符。仅 san_dns 可用最左整标签星号，后接至少两级。
IP 使用无区域标识的 IPv4 或 IPv6 字面量。禁止端口、路径和协议前缀。

## 规则与边界

天数为日期直接相减，不含额外首尾日。所有证书均单独检查。

|条件|级别与代码|
|---|---|
|审计日早于生效日|CRITICAL NOT_YET_VALID|
|到期日减审计日小于 0、0 至 14、15 至 30、超过 30 天|依次为 CRITICAL EXPIRED、CRITICAL EMERGENCY、WARN URGENT、无到期提示|
|至少两个不同关键服务的叶证书尚未过期且到期日相差小于 7 天|WARN MASS_EXPIRY，按服务计数，含共享证书，报告所有极大窗口，允许交叠|
|仅叶证书到期日减生效日大于 398 天|WARN LONG_VALIDITY|
|MD5 或 SHA-1，RSA 小于 2048 位或 ECDSA 小于 256 位|分别为 CRITICAL WEAK_SIGNATURE、CRITICAL SMALL_KEY|
|上级缺失、为叶证书、issuer 与上级 subject 不全等、循环或根非自颁发或根引用上级|CRITICAL BROKEN_CHAIN，逐证书追溯至根，报告首个断点|
|非根的 ocsp 和 crl 均不为真|WARN NO_REVOCATION|
|主机未命中对应类型 SAN，通配符仅匹配一层，IP 按地址比较，不回退到 CN|CRITICAL SAN_MISMATCH|
|含通配符的同一叶证书绑定多个不同 tier|WARN WILDCARD_TIERS|

## 输出与限制

JSON 顶层 title、audit_date、policy、rules、disclaimer 均为字符串，另有以下对象数组。

- calendar 按到期日、id 升序，含 id、role、not_after、days_left、validity_days，均为字符串，天数为普通十进制整数文本。
- bindings 每主机一条，含字符串 service_id、cert_id、host（规范化后）和布尔值 matched。
- alerts 含字符串 level（CRITICAL 或 WARN）、code、target（证书或服务标识符，集中到期用逗号加空格连接服务标识符）、message。

Markdown 展示轮换日历、SAN 覆盖和风险提示。仅处理已整理元数据，不读取证书原文，不联网，不核验实际签名、信任锚、吊销状态、公有后缀或国密合规性。日级结果不判断具体到期时刻。

## 资源索引

- `engine.py` 离线引擎、演示数据与命令行入口。
- `test_engine.py` 边界、异常输入及命令行回归测试。
