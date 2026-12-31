# 抖音商户配置

[汇付接口文档](https://paas.huifu.com/partners/api/doc/shgl/shjj/api_shjj_dyshpz.md) · 官网更新 2026-10-30 · 快照 2026-12-24

`POST /v2/merchant/busi/dyconfig`，JSON。完整 31 条路径及来源摘要见[渠道与子账户字段目录](merchant-account-complete-field-catalog.md)中同名章节。代码任务联读[渠道 SDK 矩阵](merchant-channel-sdk-matrix.md)。

## 新增前核对

用于抖音间连支付的网页应用和小程序 APPID。仅支持新增，成功后不能修改或删除。每种参数最多 5 组，商户进件与 APPID 的营业执照全称须完全一致。先[查已有配置](merchant-douyin-config-query.md)，核对渠道、重复项和剩余额度。超时或部分成功先查再处理，不整批重发。

- `sys_id` 取渠道商或总部商户汇付 ID。`data.huifu_id` 填渠道或一级代理商的直属商户 ID。三项必填还包括北京时间 `req_date`（yyyyMMdd）和同一商户当天唯一的 `req_seq_id`。
- `dy_web_app_id` 与 `dy_applet_app_id` 至少传一个，允许同时传，分别为 String(20)。同类密钥 `dy_web_secret`、`dy_applet_secret` 均为 N、String(64)，仅从服务端安全配置读取，不写日志、前端或示例常量。
- `bank_channel_no` 指定配置记录。`async_return_url` 为空不推送。使用配置接口完成 APPID 绑定，业务补开另走[业务开通修改](merchant-onboarding-business-open-modify.md)。

## 同步与异步分别处理

同步验签后检查 `data.resp_code`、`resp_desc`、`huifu_id`。同步示例有 `apply_no`，正式同步表未列，不能要求同步一定返回。异步业务表则明确要求 `apply_no`。

异步外层是网关 `resp_code`（6）、`resp_desc`、`sign` 和可选 JSON 字符串 `data`。文档说明对报文整体签名，保留原报文。具体验签原文构造、ACK、超时与重试 [需要官方确认]，不能套用支付通知协议。

验签后解析业务层 `sub_resp_code`（8）、`sub_resp_desc`，以 `req_seq_id`、`req_date`、`huifu_id`、`apply_no` 核对原申请。可选 `result_list` 定义为 Object，说明为 jsonArray，按列表逐项核对，缺失时查配置。按申请和配置类型幂等更新。异步 `huifu_id` 说明为固定 18 位，示例长度不符，[需要官方确认]，不能自行补零。

| 异步字段 | 含义 |
| --- | --- |
| `config_type` | `01` 网页应用，`02` 小程序。保留前导零，与查询编码分开 |
| `config_stat` | `S` 成功，`F` 失败，`B` 部分成功。部分成功需核对每种 APPID 的实际配置 |
