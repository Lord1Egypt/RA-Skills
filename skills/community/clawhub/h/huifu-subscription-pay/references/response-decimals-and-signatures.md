# 同步响应金额与验签排障

适用于同步查询/交易响应中的裸 JSON 金额，以及 `Unsupported numeric lexeme`、`Expected string`、`Response signature invalid`。旧版可能在字段校验阶段拒绝返回；当前只在接收阶段检查解析和验签；不要把收到 `resp_code=00000000` 当成已经验签或接入完成。

## 文档与兼容范围

当前单期账单查询走 `query2`，响应字段 `wait_charge_amt` 为 JSON 字符串。验签后保留平台实际返回值（含小数位），取值方式见[账单查询](bill-query.md)。原 Word 将 `bill_amt` 和 `charge_amt` 列为 String（T57/R20、R21），对待核销金额只说明小数位（R22）。历史联调曾收到前三项均为裸数字的响应，保留原始签名样本用于验签兼容性回归。

六种语言 Demo 的同步响应专用解析器支持不超过128字节的普通十进制小数，精确保存数字，避免经过 float/double；对象键排序等规则仍见[协议](protocol-and-crypto.md)。指数形式输入、负零、超64位整数、非标准数值、重复键继续拒绝。请求仍使用严格请求解析；推送验原字符串后同样精确解析小数。

## 处理顺序

1. 原始响应按 UTF-8 解析，数字保留为精确十进制对象。Go 用 json.Number，C# 保留 JsonElement 数字原文，Node.js 用 ExactNumber。PHP用 DecimalNumberUtil、Java用封装 BigDecimal 的 DecimalNumberUtil、Python用 DecimalNumberUtil；禁止先 json_decode/json.loads 成浮点再尝试补零。
2. 对完整 data 按原 Java Fastjson1.2.62 规则规范化，再用平台公钥和 SHA256WithRSA 验证 sign。未知返回字段（例如 knock_off_amt）也保留参与规范化；对象null仍按原Java规则省略。不能验签前把金额数字加引号或删除不认识的字段。
3. 验签通过后直接返回完整解析后的data，缺字段、新增字段、null或类型变化均不触发业务字段校验；不比较请求与响应流水/日期/金额，不把数值转换为字符串，不强制两位小数或14位长度。整数仍是整数，小数保留精确表示，字符串保持字符串。
4. 请求继续严格校验。推送和交易异步字段表同样不作强校验；通知验签、消息路由及实际入账所需的身份、金额和幂等检查保留。验签失败仍中止，不提供跳过、备用算法或多种格式试探放行。


精确表示不是所有数字照抄原字面量。原Java保留0.00和1.2300的小数位，但0.00000010规范化为1.0E-7。PHP的JSON_PRESERVE_ZERO_FRACTION只能把0.00重编码成0.0，不能满足此协议。

## 验签失败所需证据

保存受控的原始响应体（含完整data与sign，未经格式化、替换或重新编码）及对应环境的平台验签公钥。核对公钥SPKI SHA256指纹、环境、签名算法和原Java生成的待验签内容摘要；不需要商户私钥。原Java同步代码是data排序后验签，不能混用推送resp_data原字符串规则。

排障时复用Demo中的JsonUtil/RsaUtil（Python为crypto_util）生成同一规范化内容并核验签名，记录公钥指纹/位数、响应及canonical data的SHA256摘要。不要输出业务原文、关闭验签或修改响应后再试。独立接口文件保留相同验签路径；没有额外的旧诊断CLI入口。

若原始data恰好等于canonical data，一份通过的签名无法区分服务端签的是哪一种形态。多种猜测格式均失败也不能单独证明公钥错误。缺少原始响应、公钥或官方确认时，明确标记“真实服务器签名未确认”；本地合成签名回归不能代替联调结论。没有跳过验签的开关，也不把跳过后的数据作为可信状态使用。

CA信任配置处理HTTPS连接，平台RSA公钥处理业务签名，两者独立。修复证书链时保留TLS证书和主机名校验，不用关闭TLS来排查业务验签。
