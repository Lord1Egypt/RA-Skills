---
name: sso-oidc-saml-fed-auditor
display_name: "OAuth2 / OIDC / SAML 2.0 单点登录联邦元数据、时钟偏移与断言/令牌生命周期安全审计器"
version: "1.0.0"
description: "Offline checks for normalized SAML and OIDC federation settings."
description_zh: "离线复核签名、证书、断言时间窗、授权码回调与刷新令牌控制。"
---
# 联邦接入安全复核

适用于接入验收、密钥轮换和配置变更复核。本辅助工具仅核对输入声明，不构成最终审计结论。

## 使用示例

在本技能目录运行。必选 `--demo` 或 `--input 路径` 之一。可选 `--format json|md` 默认 json。
`--strict-exit` 使 CRITICAL 返回 2。有效输入其余情况返回 0，参数或输入错误返回 1 并写入标准错误。
`-h` 或 `--help` 显示帮助。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input config.json --format json --strict-exit
```

以下 config.json 示例返回 OK 和退出码 0。演示数据含正常客户端、断言预警和严重风险。

```json
{
  "as_of": "2030-01-01",
  "saml": [{
    "id": "sp-a",
    "entity_id": "https://example.com/sp",
    "acs_url": "https://example.com/acs",
    "response_signed": true,
    "assertion_signed": true,
    "WantAssertionsSigned": true,
    "InResponseTo": true,
    "nameid_encrypted": true,
    "pii_encrypted": true,
    "signature_algorithm": "rsa-sha256",
    "rsa_bits": 2048,
    "assertion_seconds": 180,
    "clock_skew_seconds": 60,
    "cert_starts": "2029-12-01",
    "cert_expires": "2030-02-01"
  }],
  "oidc": [{
    "id": "client-a",
    "grant_types": ["authorization_code"],
    "pkce_method": "S256",
    "code_challenge_methods_supported": ["S256"],
    "redirect_uri": "https://example.com/cb",
    "redirect_uris": ["https://example.com/cb"],
    "scopes": ["openid"],
    "state": true,
    "nonce": true,
    "refresh_rotation": true,
    "reuse_detection": true
  }]
}
```

## 输入约定

使用 UTF-8 JSON，可带 BOM。输入为人工或上游归一化的配置摘要。仅提交脱敏标识和配置，勿提交凭据。
根对象必填审计日 as_of，saml 和 oidc 至少提供一个，每个已提供列表必须非空。
条目字段及类型见示例，仅 cert_starts 可省。拒绝重复键、额外字段、全局重复 id 和数组重复值。字符串和键均不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码得到的控制字符。

- 日期均按 YYYY-MM-DD 日历日。证书生效日必须早于到期日。
- 标识符使用 ASCII 字母、数字、下划线开头，后续还允许点、冒号、短横线，总长 1 至 64。id、授权类型、范围、算法和挑战方式均为标识符，字符串列表非空。
- 两种协议的 id 还须排除特殊数值及科学计数形式。仅此检查忽略下划线和大小写，按整个字符串匹配。禁用 `Inf`、`Infinity`、`NaN`、`sNaN`（后两者可带数字后缀）以及带指数的十进制数，包括小数点后无数字的写法。去掉下划线后，数值和指数均可带负号。例如 `1.E-2`、`1.e2`、`1_e2`、`sNaN`、`NaN42` 无效，`1.0`、`client-1.e2`、`_a_` 有效。查重和输出均保留原文，区分大小写。
- 数量可用普通 JSON 十进制数或匹配 `-?[0-9]{1,12}(?:\.[0-9]{1,6})?` 的字符串。两者均限制整数部分最多 12 位、小数最多 6 位，拒绝指数和非有限值。RSA 位数为正整数，断言秒数为正，时钟秒数非负，负零按零处理。直接比较原值。
- 地址必须为 1 至 2048 个可见 ASCII 字符，无空白，否则输入无效。策略仅支持 HTTPS（忽略大小写）、多标签 DNS 主机名、可选无前导零端口 1 至 65535 以及简单路径和查询。主机名最长 253 字符，各标签长 1 至 63，仅含字母、数字和内部短横线，末段仅含字母。路径以 `/` 开始，可含字母、数字及 `._~!$&'()+,;=:@/-`，查询以 `?` 开始且还允许 `?`。片段、通配符、用户信息、百分号编码、IP、URN 均不在支持范围，按严重风险提示复核。
- SAML 使用 SP 的 EntityID 与 ACS，证书日期取 IdP 签名证书。InResponseTo 表示强制关联校验。OIDC 使用授权码客户端及其发现文档，state 和 nonce 表示强制校验。控制项均须传 JSON 布尔值，禁用或缺少防护填 false。

## 确定性规则与边界

以下均为拟议 / PENDING_POLICY_PARAM，固定策略。未列为 WARN 的风险均为 CRITICAL。

|检查|判定|
|---|---|
|SAML 六个布尔项|每项 false 独立报告，含响应、断言、强制签名、请求关联、NameID 与个人属性加密|
|签名算法|忽略大小写，sha1、sha-1、rsa-sha1、rsa-sha-1 严重，rsa-sha256、rsa-sha384、rsa-sha512 通过，其他输入无效|
|RSA 位数|小于 2048 严重，等于或高于通过|
|断言、时钟分别比较|≤180 秒通过，>180 且 ≤300 秒 WARN，>300 秒严重|
|证书|提供 cert_starts 且晚于审计日则报告未生效。独立检查剩余天数，小于 0 报过期，0 至 30 天报临期，超过 30 天无到期风险|
|地址|SP 与 ACS 任一不符合地址策略则报告一次，两者均符合时比较主机名，忽略大小写及端口，不同则报告|
|授权与 PKCE|必须含 authorization_code，仅可额外允许 refresh_token。客户端与发现列表都只允许 S256|
|OIDC 四个布尔项|任一 false 报告，含刷新轮换及复用检测|
|回调|请求与每个注册值均检查地址，请求还须逐字符等于其中一项|
|范围|缺少 openid 严重，精确包含 offline_access 为 WARN|

## 输出与限制

JSON 根字段为 as_of、policy（拟议阈值）、disclaimer（辅助工具声明）、status（CRITICAL 优先，其次 WARN，无命中 OK）、alerts（数组）。
每条风险含 id、protocol（saml 或 oidc）、level（CRITICAL 或 WARN）、code（规则标识）、message（中文说明），均为字符串。先 SAML 后 OIDC，协议内按输入顺序。Markdown 显示同一审计日、声明、策略、等级及风险清单，id 用行内代码显示，保留下划线等原始字符。

仅检查声明，不获取发现文档、不解析 XML 或证书原文、不执行验签或在线重放测试。令牌生命周期检查限于刷新轮换、复用和离线授权。特殊部署应人工复核。

## 资源索引

- `engine.py` 提供 CLI、规则与演示。
- `test_engine.py` 提供标准库 unittest 回归测试。
