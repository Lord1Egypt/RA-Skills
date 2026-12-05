# 自然语言任务路由

使用本文件把用户的业务说法映射到 `polyv-live-cli` 命令族。选中命令族后，必须继续运行 `<CLI> <command> --help` 和必要的深层 help 校验参数。

## 频道与直播

- 创建、查询、更新、删除、复制频道：`channel`（修改连麦人数、直播封面、H5 低延迟、研讨会主持/参会人密码用 `channel update-setting`；切换横竖屏观看布局用 `channel template-update`）。观看人数上限：设上限用 `channel update --max-viewers 1..100000`，取消限制用 `channel max-viewer-set --max-viewer 0`
- 用户说“新建频道”“新建直播”：用 `channel create -n <名称>`，场景和模板有平铺参数和默认值；研讨会的主持密码、参会人密码在创建时用 `--seminar-host-password`、`--seminar-attendee-password`。要连同观看条件、回放、角色一起初始化时用 `channel create-init`，基础信息同样是平铺参数，其余配置用 JSON 选项。
- 修改频道密码、读明文密码：改一个频道用 `channel update -c <频道ID> -p <新密码>` 或 `channel password-update --user-id <用户ID> --channel-id <频道ID> --passwd <新密码>`（不带 `--channel-id` 会改账号下全部频道）；密码是 6-16 位字母数字；明文用 `channel basic-list` 的 `channelPasswd` 读，`channel get` 是脱敏的。见 channel-management.md「密码保护」
- 用户说“场次统计”：`statistics channel-session-stats -c <频道ID>`，默认最近 30 天；指定场次用 `--session-ids`，场次 ID 从 `session list -c <频道ID>` 取。
- 直播标签 / 频道标签（账号级增删改查：`viewer label list|create|update|delete`）；给频道贴标签：`viewer label channel-ref add`（别名 `channel label add`），标签 ID 来自 `viewer label list`。平台标签 `platform label`、素材标签 `material`、商品标签 `product` 是另外三种标签，不能贴到频道上。
- 直播分类 / 频道分类（账号级的分类清单：新建、改名、调整顺序或置顶、删除）：`channel category list|create|update-name|update-rank|delete`；改频道所属分类用 `channel update --category-id`。`material category` 是素材库的分类，不是直播分类。
- 观看链接 / 观看二维码：链接是 `channel basic-list --channel-ids <频道ID> -o json` 返回的 `watchUrl`（`channel get` 没有这个字段）；二维码图片用 `channel watch-qr-code -c <频道ID> --output-file <图片路径>`，在本地生成 PNG。
- 开播链接：客户端开播链接、手机开播链接用 `channel start-url --channel-id <频道ID> -o json`，在本地拼出；嘉宾、助教账号的手机开播链接（后台嘉宾「登录」弹窗里那一条）要加 `--account-id <角色账号>`，不带的话拼出来的是频道自己的链接；网页开播的免密链接（带登录 token）用 `channel token login-url`。
- 助教 / 嘉宾账号（给直播加助教或嘉宾、改他们的头衔昵称密码头像、设或改助教的角色权限和互动应用权限、嘉宾的「禁言时可发言」、读列表、删除）：`channel role account-create|account-update|list|get|delete`，新建时 `--actor` 和 `--nick-name` 必填；权限用 `--purview-list-json '[{"code":"chatListEnabled","enabled":"N"}]'`，元素只有 `code` 和 `enabled` 两个键，权限码就是 `channel role get` 读回的字段名（如 `chatWhenBannedEnabled`），权限码对照表见 channel-management.md「角色账号」
- 批量生成助教或嘉宾（后台「批量生成嘉宾」）：`channel role batch-create --channel-id <频道ID> --accounts-json '[{"role":"Guest","nickname":"嘉宾一"},{"role":"Guest","nickname":"嘉宾二"}]' --force -o json`，要关掉「禁言时可发言」加 `--chat-when-banned-enabled N`；元素字段是 `role`、`nickname`、`passwd`、`actor`、`avatar`，放不了别的权限，见 channel-management.md「角色账号」
- 主讲信息（后台「主讲设置」：频道这位主讲的头衔、昵称、密码、头像，读和改）：读用 `chat role teacher-get -c <频道ID> -o json`，改用 `chat role teacher-update -c <频道ID> --actor|--nickname|--passwd|--avatar <值> --force`，批量读用 `channel role teacher-list --channel-ids <频道ID>`。主讲密码就是频道密码。账号级的「主讲管理」（主讲列表、关联频道）是 `platform anchor`，不是这个；`channel update --publisher` 改的也不是主讲昵称。见 channel-management.md「主讲信息」
- 角色权限-功能配置（后台「角色权限 → 功能配置」页签，开播端的功能开关：摄像头状态跟随、混流布局默认应用、摄像头单人模式、纯视频-模板中心、提词器功能、数据大屏功能、实时字幕、画面方向切换入口、混音开关默认开启、AI抠像背景图，以及开播端展示哪些应用）：读用 `channel role config-get --channel-id <频道ID> --role Teacher|Assistant|Guest -o json`，改用 `channel role config-update --channel-id <频道ID> --role <角色> --config-json '{"键": "值"}' --force`，只写要改的键。`channel get`、`channel basic-list` 读不到这些配置，`channel update-setting` 也改不到。键名和页面文案的对照见 channel-management.md「角色权限-功能配置」
- 频道状态、开播状态、频道广告、频道回调、PPT 设置：`channel`
- 频道装修、分发、监控配置、MR 创建、批量创建：`channel`
- 推流地址、推流密钥、直播状态、断流恢复、推流开关：`stream`
- 直播方式（后台的「直播」「伪直播」「拉流直播」「音频直播」，接口字段 `streamType`）：创建和批量创建建出来的都是普通直播，要切换用 `stream type-update -c <频道ID> --stream-type client|disk|pull|audio`，伪直播是 `disk`，见 streaming.md「直播方式」
- 转播频道、创建转播、查询转播关系：`transmit`
- 监控面板、持续看板：`monitor`
- 场景初始化、创建电商场景资源：`setup`

## 内容、回放和录制

- 回放列表、详情、标题、排序、开关、删除：`playback`
- 录制设置、录制文件、合并、转码、断点续录：`record`
- 研讨会要不要自动录制：`channel seminar-record get|update`（创建时是 `channel create --scene seminar --record-mode auto|manual`，见 `channel-management.md`）
- 文档、课件、多媒体资源关联：`document`
- 场次、场次外部 ID、场次回放/统计关联：`session`
- 素材库、素材分类、素材标签：`material`

## 观看页、播放器和访问控制

- 观看页菜单、分享、退出跳转、页面基础信息：`web`
- 观看页打赏入口或页面打赏设置：`web` 或 `donate`，先查 help 区分
- 播放器配置、Logo、水印、暖场、片头、暂停页：`player`
- 观看条件、鉴权、token、白名单观看模式：`watch-condition`。密码观看是 `--auth-type code` 加 `--auth-code`，不是单独的认证类型。
- 白名单成员、全局白名单、频道白名单：`whitelist`

## 聊天和互动

- 聊天消息、聊天记录、聊天开关、在线人数：`chat`
- 禁言、解禁、踢人、解踢、清空聊天：`chat`
- 严禁词的添加、查看、删除：`chat badword`
- 签到：`checkin`
- 问答卡：`qa`
- 问卷：`questionnaire`
- 抽奖、福袋、观众组、黑名单：`lottery`
- 打赏设置、打赏记录：`donate`
- 互动脚本、互动监听事件、任务奖励、点赞、奖励消息：`interaction`

## 营销和商品

- 商品列表、创建、更新、删除、商品开关：`product`
- 用户说“观看页展示商品”“直播间显示商品列表”“打开商品库”：先用 `product enabled` 查询，必要时用 `product update-enabled --enabled Y` 打开；不要只创建或上架商品。
- 商品标签、商品统计、商品设置：`product`
- 优惠券：`coupon`
- 用户说“观看页展示优惠券”“直播间可领券”“打开领券入口”：先用 `coupon channel add` 绑定优惠券到频道，再用 `coupon channel enabled` 查询，必要时用 `coupon channel update-enabled --enabled Y` 打开；不要只创建账号级优惠券。
- 卡片推送、推送/取消/删除卡片：`card-push`
- 推广渠道：`promotion`
- 直播预约开关、短信提醒开关、预约提示文案、显示预约人数：`channel booking`。预约记录的查询是 `statistics weixin-booking-list`。
- 邀请榜单、邀请销售、关注观众：`invite-sales`

## 观众、用户和平台账号

- 观众详情、观众列表、观众画像：`viewer`
- 用户自定义字段、观众字段值：`custom-field`
- 平台账号信息、平台开关、平台回调、平台标签（账号级的标签定义，不是给频道贴标签）、主讲管理及主讲关联频道（`platform anchor`）：`platform`
- 主讲列表（一共多少个主讲、每位主讲是启用还是禁用、关联了几个频道、按昵称找主讲）：`platform anchor list -o json`，总数看 `totalItems`，`status` 的 `0` 是禁用、`1` 是启用，关联频道数看 `channelCount`，见 platform.md「主讲列表的返回字段」
- 主讲微信绑定 / 换绑的邀请链接和二维码图片：`platform anchor wechat-bind-qr-code --anchor-id <主讲ID> --output-file <图片路径> [--rebind]`，在本地生成 PNG，不访问图片服务；是否已绑定看 `platform anchor get` 的 `wxBound`
- 用户全局设置、子账号、组织、模板、账单、观看日志：`user`
- 全局账号设置、全局页面设置、全局鉴权：`global`
- 分组账号、资源分配、分组账单：`group`
- 伙伴账号、腾讯订单、客户注册：`partner`
- WebApp 角色和权限：`webapp`
- 全局机器人：`robot`
- 财务、账单、音视频审核：`finance`
- AI 数字人、AI 视频制作任务、下载视频成品和字幕：`ai`

## 统计和报表

- 直播统计、频道统计、观看日志导出：`statistics`
- 观众统计同时可能涉及：`viewer`、`statistics`
- 商品统计同时可能涉及：`product`、`statistics`

## 歧义处理

- 用户说“观看页”时，优先考虑 `web`；如果是播放器组件视觉配置，切到 `player`；如果是访问鉴权，切到 `watch-condition`。
- 用户说“聊天人数/在线人数”时，优先考虑 `chat`；如果是长期数据报表，切到 `statistics`。
- 用户说“回放文件”时，优先考虑 `record`；如果是观众可见回放列表或回放开关，切到 `playback`。
- 用户说“展示商品/优惠券”时，区分创建资源和观看页开关：商品走 `product update-enabled`，优惠券走 `coupon channel add` 加 `coupon channel update-enabled`。
- 用户说“用户”时，区分观众用户用 `viewer`，账号/子账号/组织用 `user`，平台账号信息用 `platform`。
- 用户说“标签”时，先分清对象：给频道贴标签用 `viewer label channel-ref add`，素材标签用 `material`，商品标签用 `product`，平台标签用 `platform`。
- 用户说“密码观看”时，是 `watch-condition set --auth-type code --auth-code <密码>`，配合 `--rank 1 --enabled Y`。
- 用户说“实时字幕”时，先分清：开播端能不能用实时字幕（后台「角色权限 → 功能配置」里的「实时字幕」）是 `channel role config-update` 的 `asrFunctionEnabled`；频道「字幕」页的实时字幕开关是 `channel subtitle config-update --real-time-subtitle-enabled Y|N`。两者不是一回事，见 channel-management.md「角色权限-功能配置」。
- 用户说“删除、停止、关闭、推送、导入、合并、转码”时，先判断风险并确认，再执行。
