# APEXER OpenAPI 速查（整理自官方帮助中心 OpenAPI 栏目，以官方文档为准）

- 正式基础地址：`https://openapi.apexerai.com`，路径以 `/openapi/v1` 开头。
- 除 `GET /version` 外均需签名。请求头：`X-Apexer-Access-Key`、`X-Apexer-Timestamp`（秒）、`X-Apexer-Nonce`（每次新生成）、`X-Apexer-Signature-Method: HMAC-SHA256`、`X-Apexer-Signature`。申请上传、创建任务、重试任务另需 `Idempotency-Key`。
- 签名：以下五项用 `\n` 连接（末尾不加换行），用 SK 做 HMAC-SHA256，再 URL 安全 Base64 去掉 `=`：大写方法、规范化路径及查询、正文字节 SHA-256 小写十六进制、秒级时间戳、nonce。路径各段按 UTF-8 + RFC 3986 编码；查询参数编码后按名称、值排序，空值保留 `=`，空格为 `%20`，`+` 为 `%2B`。脚本 `selftest` 命令用官方公布的固定向量校验该实现。

| 方法与路径 | 用途 | 权限 |
|---|---|---|
| GET /openapi/v1/version | 接口版本，无需签名 | 无 |
| GET /openapi/v1/creation/catalog | 当前可用创作类型、参数、输出 | creation:read |
| GET /openapi/v1/creation/pricing | 目录单价 | creation:read |
| POST /openapi/v1/creation/quotes | 报价（不扣积分） | creation:write |
| POST /openapi/v1/creation/jobs | 用 quote_id 创建任务（预留积分） | creation:write |
| GET /openapi/v1/creation/jobs | 分页查询任务 | creation:read |
| GET /openapi/v1/creation/jobs/{jobId} | 任务详情；状态 queued、processing、succeeded、partially_succeeded、failed、timed_out | creation:read |
| GET /openapi/v1/creation/jobs/{jobId}/results | 用 after_seq 游标增量读结果 | creation:read |
| GET /openapi/v1/creation/jobs/{jobId}/events | 任务事件 | creation:read |
| POST /openapi/v1/creation/jobs/{jobId}/retry | 重试允许的失败/超时任务（重新预留积分） | creation:write |
| POST /openapi/v1/assets/uploads | 申请上传（purpose 固定 workflow_reference） | assets:write |
| POST /openapi/v1/assets/uploads/{uploadId}/complete | 用实际 ETag 确认上传，得到 asset_id | assets:write |
| GET /openapi/v1/assets/{assetId}/access-url | 文件访问地址，可加 download=true | assets:read |
| GET /openapi/v1/credits/balance | 积分余额 | credits:read |
| GET /openapi/v1/credits/ledger | 积分明细 | credits:read |
| GET /openapi/v1/credits/grants | 积分来源与有效期 | credits:read |
| POST /openapi/v1/credits/quote | 检查积分是否足够（不创建任务） | credits:read |

上传支持 png、jpg/jpeg、webp（图片）与 mp4、mov、webm（视频），实际可用类型与限制以所选创作类型合同为准。
