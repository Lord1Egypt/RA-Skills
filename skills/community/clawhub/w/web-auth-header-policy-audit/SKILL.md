---
name: web-auth-header-policy-audit
display_name: "JWT / OAuth2 令牌安全策略与 CORS / CSP / HSTS 响应头合规审计器"
version: "1.0.0"
description: "Offline static pre-check of token policies, session cookies and response headers."
description_zh: "用脱敏策略快照复核认证配置、跨域许可、会话属性与浏览器防护。"
---
# 使用示例

在技能目录运行，使用 Python 3.10+ 标准库。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

--demo 与 --input 必选其一。--format 可选 json 或 md，默认 md。
报告写入 stdout。正常或仅有 WARN 时返回 0，有 CRITICAL 时仅在启用 --strict-exit 后返回 2，否则返回 0。
参数或输入错误（含重复字段、指令或阈值顺序冲突）写入 stderr，不输出报告，返回 1。
演示含正常和严重风险服务，前两条命令分别返回 2 和 0。下面的输入无告警，第三条命令返回 0。

```json
{
  "thresholds": {"warn_seconds": 3600, "critical_seconds": 86400},
  "services": [{
    "id": "portal",
    "access_token_ttl_seconds": 3600,
    "jwt": {"alg": "HS256", "secret_bytes": 32, "validate_exp": true, "validate_iss": true, "validate_aud": true},
    "oauth2": {"response_type": "code", "public_client": true, "pkce": true, "redirect_uri": "https://example.com/callback"},
    "reflects_untrusted_origin": false,
    "session_cookies": [{"name": "sid", "http_only": true, "secure": true, "same_site": "Lax"}],
    "headers": {
      "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
      "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
      "X-Content-Type-Options": "nosniff"
    }
  }]
}
```

## 输入约定

UTF-8 JSON（可带 BOM），结构如上。除注明外均必填，拒绝未知结构字段和重复键。开关均为 JSON 布尔值。
所有键和字符串值均禁止 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码出的制表符和换行符。
仅提供脱敏 ID、属性和策略值，勿输入令牌、密钥、Cookie 值或个人信息。

- services 为非空数组。id 区分大小写且唯一，以英文字母起始，共 1 至 64 个英文字母、数字、下划线或连字符。
- thresholds 可整体省略，提供时必须有两个字段且 warn_seconds < critical_seconds。仅 JSON 数值字段 warn_seconds、critical_seconds、access_token_ttl_seconds 和 secret_bytes 适用 0 至 999999999999 的闭区间。数值须为整数值，允许 32.0 和负零，拒绝科学计数法（e 或 E）、非整数、字符串、布尔值及非有限数。
- jwt.alg 忽略大小写，支持 none、EdDSA、HS/RS/PS/ES 后接 256、384 或 512。仅 HS 必填 secret_bytes，其他算法禁止该字段。未验证声明填 false。
- oauth2.response_type 为小写 code、id_token、token 的非重复组合，项间用一个或多个空格分隔，不留首尾空格。
- redirect_uri 仅支持简化绝对地址。协议匹配 `[A-Za-z][A-Za-z0-9+.-]*`，后接 `://` 和主机 `[A-Za-z0-9*.-]+`，可附冒号及一串 ASCII 数字作为端口。可选路径或查询以 `/` 或 `?` 开始，后续字符限于 `[A-Za-z0-9._~*/?&=%+-]`。不接受片段或路径、查询中的字面冒号。例如追加 `?next=https://example.com/` 返回 1，追加 `?next=https%3A%2F%2Fexample.com%2F` 可通过格式检查。不解码或校验百分号编码。
- reflects_untrusted_origin 由配置复核者标明是否回显不可信来源。session_cookies 无会话时填 []，name 区分大小写且在服务内唯一，为非空英文字母、数字、下划线或连字符组合。缺少属性用 false 或 same_site 为 null 表示，显式值为 Strict、Lax 或字符串 None。
- headers 为响应头名到可打印 ASCII 字符串的映射，可填 {}。值去掉首尾空格后不得为空。头名与 CSP/HSTS 指令名只含英文字母、数字和连字符，均非空、忽略大小写且在各自范围内不得重复。其他头仅校验格式。
- CSP 仅支持一条策略，不含逗号。按分号分隔指令，空格分隔名称与参数。HSTS 仅在双引号外按分号分段，双引号内的反斜杠转义紧随的字符以判断引号边界，不解码参数。双引号未闭合返回 1。每段按首个等号分隔名称和值，允许等号两侧有空格。两种头均忽略空段和段首尾空格。

## 规则与边界

全部阈值及分级均为拟议 / PENDING_POLICY_PARAM。表中未标严重的命中项均为 WARN。

|检查|命中条件|
|---|---|
|JWT|none（JWT_NONE）或 HS 密钥 < 32 字节（JWT_SHORT_KEY）为 CRITICAL，等于或大于 32 不触发长度告警。exp、iss、aud 未验证时分别提示 JWT_EXP、JWT_ISS、JWT_AUD|
|访问令牌|默认 ≤ 3600 秒正常，> 3600 且 ≤ 86400 秒 WARN，> 86400 秒 CRITICAL（TOKEN_TTL）。自定义阈值沿用同样开闭区间|
|OAuth2|独立 token 项（OAUTH_IMPLICIT）、公共客户端未启用 PKCE（OAUTH_PKCE）分别提示。回调含字面星号为 CRITICAL（OAUTH_REDIRECT）|
|CORS|Access-Control-Allow-Origin 为星号且 Access-Control-Allow-Credentials 为 true 时为 CRITICAL（CORS_CREDENTIALS）。回显标记为真或来源为 $http_origin、$origin、{origin} 时提示 CORS_REFLECTION。上述头值忽略大小写|
|会话|每个 Cookie 的 http_only、secure 为 false 或 same_site 为 null 时分别提示 COOKIE_HTTP_ONLY、COOKIE_SECURE、COOKIE_SAME_SITE|
|CSP|检查 script-src，缺失时回退 default-src，两者都缺则提示 CSP_MISSING。另查 script-src-elem 与 script-src-attr。忽略大小写匹配带单引号的 'unsafe-inline'（CSP_INLINE）、'unsafe-eval'（CSP_EVAL）和通配主机、子域或端口（CSP_WILDCARD），路径内星号本身不触发|
|嵌入|frame-ancestors 接受单独的 'none'，或由 'self' 和主机来源任意组成的非空列表，忽略大小写。主机匹配 `[A-Za-z0-9.-]+`，可带 HTTP 或 HTTPS 协议、数字端口和单个尾斜杠。仅缺该指令时接受 X-Frame-Options 为 DENY 或 SAMEORIGIN（忽略大小写）。其余提示 FRAME|
|HSTS 时长|Strict-Transport-Security 的 max-age 仅接受一串 ASCII 数字，可整体包一对双引号。指令缺失、裸 max-age、空值、参数格式错误或 < 31536000 秒均提示 HSTS_AGE。等于或大于该值通过，头中数字串不设 JSON 数值上限，含 5000 位的纯数字也按数值比较|
|HSTS 子域|仅独立且不带等号的 includeSubDomains 有效，否则提示 HSTS_SUBDOMAINS。引号内的分号和指令文本不参与独立指令判定或查重|
|内容类型|X-Content-Type-Options 缺失或不为 nosniff（忽略大小写）提示 NOSNIFF|

## 输出与局限

JSON 根字段 title、disclaimer、policy 为字符串。thresholds 含 warn_seconds、critical_seconds、min_secret_bytes、min_hsts_seconds 四个十进制整数字符串。
results 按输入顺序排列，每项含 id 与 alerts 数组，空数组表示未命中。每条含 level（WARN 或 CRITICAL）、code（规则标识）、message（中文说明），均为字符串。Markdown 按服务列出相同发现和全局阈值。

仅供离线静态辅助预检，不执行渗透测试，不构成最终审计结论。不会验证签名、实际流量、回调可达性或完整协议语法。
输入应为已提取的策略值，不支持配置文件注释或复杂引号嵌套。CSP 提示按声明扫描，不模拟 nonce、哈希或浏览器最终执行效果。

## 资源索引

- engine.py 提供命令行与演示数据。
- test_engine.py 在进程内验证边界、异常输入、文档示例、两种报告与退出码，不启动子进程。
