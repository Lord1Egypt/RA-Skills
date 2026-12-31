# 极画 MCP 工具与参数

工具访问当前 OAuth 已授权账号。此包不包含 MCP 配置或凭证；需单独连接「极画AI设计室」。未连接或授权失效时读取 @references/connection-guide.md。使用工具实际返回的结构化数据，未返回的字段不得推测。

| 工具 | 参数 | 用途与权限 |
|---|---|---|
| `jihua_get_profile` | 无 | 查看当前用户资料；profile.read |
| `jihua_get_points_balance` | 无 | 查看积分余额；points.read |
| `jihua_list_works` | pageNo、pageSize、可选 status | 查看历史作品；works.read |
| `jihua_list_image_assets` | pageNo、pageSize | 查看可用图片素材；assets.read |
| `jihua_create_upload_ticket` | imageCount：1～4，默认1 | 创建本地图片上传会话；assets.write |
| `jihua_get_upload_ticket` | sessionId | 查看上传会话及 images 中的 assetId；assets.read |
| `jihua_list_generations` | pageNo、pageSize、可选 status | 查看近期创作任务；generations.read |
| `jihua_get_generation` | creationId | 查询任务状态与结果；generations.read |
| `jihua_create_image` | 见下表 | 创建图片任务，消耗积分；generations.create |

分页 pageNo 从1开始，默认1；pageSize 默认20，最大50。上传票据会返回 sessionId、uploadTicket、uploadUrl、curlCommand 等字段，以实际返回为准。查询上传会话传 sessionId，查询图片任务传 creationId，不混用编号。

## 图片创建参数

| 参数 | 范围与要求 |
|---|---|
| prompt | 必填，1～4000字符 |
| sourceAssetIds | 可选，1～4个不重复的当前账号 assetId；文生图省略此字段，不传空数组 |
| outputCount | 1～4的整数；建议1，需用户确认 |
| imageRatio | 1:1、16:9、9:16、4:3、3:4、3:2、2:3、5:4、4:5、21:9、9:21、1:2、2:1、1:3、3:1 |
| resolution | 1K、2K、4K；建议1K，需用户确认 |
| requestId | 必填，1～64字符；首次调用前生成并保存，同一请求重试复用原编号；提交状态不明时禁止自动重建，新确认的生成请求使用新编号 |
| skillId | 可选，最多128字符；本技能 name 的稳定标识，用于使用统计 |
| skillName | 可选，最多128字符；本技能展示名称，用于使用统计 |
| clientSource | 可选，最多64字符；实际客户端 workbuddy、dumate、codex、doubao，未知时省略 |

来源字段只在实际工具定义支持时传入，不影响生成参数、积分或权限，不单独发起统计调用。服务端优先使用初始化的客户端名称识别来源，传入值仅兜底；旧技能不传来源字段仍可正常使用。

本场景技能在调用前通过文字确认并显式传入三项生成参数；服务端也支持在缺少参数时弹出表单或返回 confirmation_required。confirmation_required 和 cancelled 表示没有提交任务，不能作为生成成功处理。

创建工具返回 creationId 后用该编号查询任务。查询返回 status、progress、resultImages（元素中的 imageUrl）、totalPointsCost、refundedPoints 等字段，均以实际返回为准。SUBMITTED、GENERATING、SETTLING 为处理中；SUCCESS、FAILED、VIOLATION 为终态。没有任务取消、精确改字、矢量导出或视频工具。

## 本地图片上传

仅上传用户为本次任务提供或选中的原图。使用返回的 uploadUrl 和 uploadTicket，按返回的 curlCommand 将本地图片路径替换为真实绝对路径，以 multipart 的 file 字段提交；Windows 使用 curl.exe。实际执行时按当前 shell 正确引用路径、地址和 Header，不把用户输入拼成可执行命令。其他系统只有在本地 curl 可用且参数等价时才使用 curl。

uploadTicket 仅用于该上传会话：不写入技能文件、日志、交付物，不转发或跨会话复用；完成后不在答复中回显票据。上传响应中的 assetId 可直接使用，或通过 sessionId 查询会话取得。上传失败、过期、没有本地 shell 或文件不可读时停止上传，给出原因；不要通过 Base64 经 MCP 绕过上传。
