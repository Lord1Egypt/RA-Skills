# 数据与授权

公开服务地址：https://www.czrw.com.cn。账号由本站 Keycloak 提供浏览器 Authorization Code + PKCE S256 授权；此客户端是公开客户端 video-intelligence-workbuddy，不包含client secret。OIDC scopes为openid profile email，业务最小权限为analysis:submit、analysis:read、reports:read、usage:read；不申请offline_access。

本包向云端发送视频URL、选择的分析选项、业务鉴权请求及必要的任务查询。普通云端分析任务由云端下载和处理视频，通过服务端配置的百炼/LLM 提供方分析字幕和画面。用户应具有相关视频/素材的合法使用权限。服务端保留期、套餐、积分以usage与网站说明为准；普通云端分析目前在分析前扣费、每开始一分钟100积分、最多5分钟、新扣费支持服务端失败退款，按实时 policy 与任务退款字段说明；FAILED/CANCELLED/BLOCKED 和交付前 EXPIRED 全额退，PARTIAL 保留扣费。pending 尚未到账，review_required 需管理员核对历史和人工补偿；只有 refunded 与实际账本读回可说明已退款。

回调仅监听127.0.0.1随机端口；验证state、nonce、签名、issuer、audience及账号。访问/刷新Token仅存储macOS Keychain或Windows Credential Manager，不进入Skill目录、工作空间、日志、命令参数或JSON输出。主机和账号使用独立凭据键，跨进程刷新锁避免轮换冲突；系统凭据存储不隔离同一系统用户运行的其他程序。

macOS 首次保存登录凭据时，系统可能提示解锁「登录」钥匙串。请用户在系统弹窗输入该钥匙串的密码，通常与 Mac 登录密码相同。网站账号密码只在浏览器的本站授权页输入。

本机非秘密配置/幂等记录位于用户应用数据目录，与安装目录分离，macOS权限0700/0600，Windows依赖当前用户LOCALAPPDATA访问控制。提交记录含账号标识、参数摘要、幂等UUID及已接受的任务ID；不要清理未确认结果的记录。多台设备的提交记录不共享；网络不确定时从原设备恢复，或先在网站查明任务。

logout会向Keycloak请求撤销刷新Token，并核验原刷新Token失效后才报告serverRevocationVerified=true。撤权失败/未知不能宣称成功；local-only只删本机凭据。已签发accessToken仍可能有效最多300秒，实际生产上限与刷新撤销行为须上线验收；授权撤销不等于取消任务/退款/删除业务数据。

不支持Linux、无桌面环境、未知/明文凭据后端。无可用安全存储时停止登录，不做明文降级。不请求宿主取消安全限制或授予全盘权限。

## WorkBuddy 本地草稿

新链接的预处理请求包含视频链接和用户确认的分钟单价。SaaS 下载、转写和抽帧，可能将音频交给配置的转写服务。预处理单价取自 usage 返回的 preprocessingCreditsPerStartedMinute。素材就绪（MATERIALS_READY）后服务端完成交付，此后桌面写作使用 WorkBuddy 的模型与额度。历史素材领取不新增预处理费。

用户选择的工作区会保留派生拼图、时间索引、字幕、观察与报告。领取和按阶段读取模板复用本站登录，正式环境仅通过 HTTPS。宿主模型可能处理素材与模板并使用其自身额度。签名素材链接有时效，仅供脚本下载；撤销后续访问无法收回已保存的文件。本地草稿不会触发云端分析或自动写回报告。
