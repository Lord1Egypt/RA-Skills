# KAC协议与加密

请求使用JSON POST，公共信封sys_id(String32/Y)、product_id(String32/N)、sign(String512/Y)、data(JSON/Y)。同步返回sign和data；data发送为对象，不二次编码为字符串。只对业务data签名，不把sys_id/product_id拼入签名原文。7个主动方法有Java直接证据，其他2个沿用同产品规则并待联调核实。

本项目所有主动请求默认附加`jpt-x-skill-source: hfss/1.0.0`，配置优先级和必带检查见[请求头策略](shared-request-header-policy.md)。同时必带`jpt-x-skill-huifu_id`，值等于本次外层公共`sys_id`。两个头名不添加到请求信封或业务字段表，不改变data签名原文；原sys_id仍保留在信封。

Java实际算法SHA256WithRSA，私钥PKCS8、公钥SPKI，UTF-8，签名Base64；方法注释写SHA1是错误。PHP显式调用openssl_sign(...,OPENSSL_ALGO_SHA256)，openssl_verify结果严格为1才成功。不要使用默认SHA1。

data先按Java Fastjson1.2.62的规则规范化：对象键递归排序，数组顺序保留，对象null省略、列表null保留，空对象{}与空数组[]区分，中文和斜杠原样，U+2028/U+2029转义。控制字符的Unicode转义用大写十六进制，DEL/C1（U+007F–U+009F）也转义；字符串内字面量`\\u000b`不能改写成实际转义。JSON格式的字符串保持原字符序列。Java字符串键按UTF-16顺序；不用PHP默认数值键排序或Python默认Unicode码点排序。禁止把金额/流水字符串自动转数值。请求可选字段缺失用省略，null不作为通用清空；原文明示“为空”的选填字段按各自语义处理。

Java/PHP/Python Demo在同步响应专用解析器中接受精确普通十进制小数（最多128字节），按原Java BigDecimal规则参与签验，保留0.00的小数位；不经过float/double。验签成功后保留返回的字段及数值类型，不做金额转换或业务字段强校验。请求仍严格使用金额字符串，推送验原字符串后使用相同精确数字解析；指数输入、负零、超64位整数及重复键继续拒绝。边界及排障见[响应金额与验签](response-decimals-and-signatures.md)，已有[固定向量](canonical-json-vectors.md)及原Java签名的小数向量支持独立验证。单期查询 query2 的待核销金额 `wait_charge_amt` 使用 JSON 字符串；验签时保留报文中的引号和小数位。

敏感cert_no_rsa、mobile_no_rsa、card_no_rsa及短信user_mobile_rsa用平台公钥RSA PKCS1 v1.5加密再Base64。Java当前SunJCE离线探针已核对此padding，真实环境以联调确认。加密失败抛异常，中止网络请求；不返回明文、不自动分段。明文满足文档64字符及RSA keyBytes-11字节限制。支持PEM及规范化后的Base64 DER，不把商户私钥用于敏感字段加密。

同步返回完整data排序后验证sign；验签后返回解析后的原字段，不执行业务字段或请求一致性强校验。业务状态由应用按实际返回处理。后台推送使用表单resp_data/sign，对已经完成一次表单解码的resp_data原字符串验签，禁止重排、重复urldecode或把+错误变空格。两类custom_notify_url交易异步尚缺完整传输，见notify-transport。

HTTP启用TLS证书和主机校验、连接/总超时，禁止重定向和自动资金重试。网络未知结果使用原单查询补偿。业务失败、HTTP失败、JSON失败、验签失败、处理中应区分。通知实际入账所需的金额、用户、项目及原单关联检查发生在可信签验之后；不按通知字段表作通用强校验。
