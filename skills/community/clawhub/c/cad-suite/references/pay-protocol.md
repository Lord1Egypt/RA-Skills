# 云端收费协议

## 计费与订单

- 公开计价单位：人民币元/张，标准价 `0.50`；金额以 `Payment-Needed` 账单为最终依据。
- 同一内容相同类型、大小和 SHA-256 只计一张；不同文件分别计费。
- `probe` 只提交 `kind/size/sha256`，不提交文件名、路径或图纸字节。
- 付款完成前服务端不接收图纸字节。
- 订单号、金额、币种、交易号、付款时间、履约时间长期保留用于对账；图纸和派生结果不长期保留。

## HTTP 402

`POST /v1/run`：

- `probe=true` 且无 `Payment-Proof`：返回 `402`、`Payment-Needed` 头和订单号。
- `complete` 必须带 `Payment-Proof` 与 `X-Order-No`，并使用 multipart `files[]` 上传。
- 上传后服务端重新计算类型、大小、SHA-256，并核对 `operation/targets/unit` 与账单完全一致。
- 付款后处理成功才调用支付宝履约确认；失败不会写成履约完成。

## 结果令牌与 TTL

- 成功响应带 `Result-Token`，仅用于读取本单结果和订单状态。
- 结果默认暂存 30 分钟；到期后 `GET /v1/result/<订单号>` 返回 `410 RESULT_EXPIRED`。
- TTL 到期只清空派生结果，不删除财务和履约字段；同一订单不会重复收费或重跑。
- `status` 查询不会确认收货，也不会延长 TTL。

## 安全要求

- 支付凭证只放权限 `0600` 的私有文件，用 `--proof-file` 读取；不要发到聊天、日志、截图或公开工单。
- 不要把 `Payment-Needed`、`Result-Token`、订单令牌或图纸元数据提交给第三方。
- 客户端只允许 `.dwg/.dxf/.dwt`，会检查文件头和大小；限制不是 CAD 解析器的完整安全校验。
