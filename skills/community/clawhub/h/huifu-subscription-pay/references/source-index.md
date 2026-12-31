# 来源索引

主要来源为用户提供《副本-订阅支付API(9.15).docx》（2026-11-15上传版）和同目录java demo.zip。文档SHA256为e23ab9847af504b9627d6bb8c632b25c0c2c36af4857b53818581c0de36e4773；ZIP为fda174e828104ebe38e7de63524dae921fc99ae45b3e6a1e7a51f0b3f60928c9。9.15是文件标签，不推定发布日期。

原子页的 T/R 表示原 Word document.xml 中从零开始的正文表节点和行号，P 表示正文段落节点。第 12 项自动代扣通知的 T100 按同一接口文档的现行行号标注，R15 新增可选字段 `trans_finish_time`，后续三行顺延。开通请求沿用 2026-12-24 修订，排除原 T44/R9。

共覆盖 9 个主动接口、5 类推送和 2 个交易异步场景，包含 294 条业务字段路径和 6 条公共信封字段。目录保存原始字段属性及业务说明，正文与流程图有冲突时见 known-differences。末尾 T193 的 21 行退款错误资料见 refund-errors，重复码原样保留。第 7、8、15、17 项排除运行时能力。

PHP核验来源：[OpenSSL签名](https://www.php.net/manual/en/function.openssl-sign.php)、[验签](https://www.php.net/manual/en/function.openssl-verify.php)、[公钥加密](https://www.php.net/manual/en/function.openssl-public-encrypt.php)、[JSON编码](https://www.php.net/manual/en/function.json-encode.php)。这些只支持PHP API行为，KAC字段与协议仍来自给定文档和Java。

用户补充的在线资料入口：

| 资料 | 用途 |
| --- | --- |
| [接口文档](https://docs.qq.com/doc/DU1JGcmRqbFpXT3FQ) | 查阅接口定义及字段说明 |
| [说明文档](https://docs.qq.com/doc/DT3hkemptUVZMQ01J) | 了解接入流程和使用说明 |
| [常见问题](https://docs.qq.com/doc/DSkx2ZHhCdFJSaEJP) | 联调与使用排障 |

2026-11-29 已逐条核对腾讯文档《订阅支付商户对接指引与常见问题》中标为「高频」的 10 个问答。另两份在线文档仍仅作导航。单期账单查询路径 `query2` 和响应 `wait_charge_amt` 的 JSON 字符串类型来自 2026-11-24 用户确认的接口修订，原始 Word 表格保留供溯源。[本地高频问答及其他接入问题](faq.md)
