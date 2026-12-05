# 频道管理

## 概述

频道是保利威直播的核心资源。每个频道代表一个直播间，拥有独立的配置、商品和回放设置。

## 频道增删改查

### 创建频道

```bash
# 基本创建
<CLI> channel create -n "我的直播"

# 带描述
<CLI> channel create -n "产品演示" -d "新产品功能演示"

# 完整选项
<CLI> channel create \
  -n "高级网络研讨会" \
  -d "月度付费用户专属研讨会" \
  --scene topclass \
  --template ppt \
  --password web123 \
  --max-viewers 1000

# 研讨会：默认自动录制，要改成主持人手动开始录制
<CLI> channel create -n "季度复盘会" --scene seminar --template seminar --record-mode manual

# 研讨会：同时设主持密码和参会人密码
<CLI> channel create \
  -n "客户答疑会" \
  --scene seminar \
  --template seminar \
  --seminar-host-password Host2026a \
  --seminar-attendee-password Join2026b \
  -o json

# 系列直播（多场次模式）：同时设置封面、低延迟观看（H5 低延迟）、连麦人数（0=关闭，1-16=人数上限）
<CLI> channel create \
  -n "系列直播全参" \
  --scene alone \
  --template portrait_alone \
  --new-session-enabled Y \
  --splash-img "https://example.com/cover.png" \
  --h5-low-latency-flv-enabled Y \
  --link-mic-limit 6 \
  -o json

# JSON输出（便于程序化处理）
<CLI> channel create -n "API频道" -o json

# 创建并初始化（V4）：基础信息用平铺参数，其余配置用 JSON 选项
<CLI> channel create-init \
  -n "季度发布会" \
  -d "面向付费用户" \
  --scene topclass \
  --template ppt \
  --password web123 \
  --force
```

> `channel create` 创建系列直播（多场次模式）请直接传 `--new-session-enabled Y`；不要用 `channel create-init --basic-setting-json`（其接口会静默忽略 `newSessionEnabled`）。`--link-mic-limit` 取值 `0`（关闭连麦）到 `16`，不传则沿用账号默认（读回为 `-1`）。`--h5-low-latency-flv-enabled Y|N` 控制手机 H5 观看页低延迟，写入成功但 `channel get` 等公开查询接口不返回该字段（无法经 CLI 读回核验）；公开接口也不支持主动延迟（`highLatencyEnabled`）。

> 研讨会的「主持密码」「参会人密码」在创建时用 `--seminar-host-password`、`--seminar-attendee-password` 设置，和后台「新建直播」表单里的两项对应，不是 `-p/--password`（那是普通频道的讲师登录密码）。它们只对 `--scene seminar` 生效，其它场景带了会在发请求前报 `--seminar-host-password applies only to --scene seminar`（退出码 1），因为接口在其它场景会不声不响地丢掉它们。长度和取值由服务端校验：6~16 位，位数不对报 `主持人密码长度应在6~16之间` 或 `参会人密码长度应在6~16之间`；两个不能相同，相同报 `主持人密码不能与参会人密码相同`；报错时不会建出频道。后台表单和 `channel update-setting` 还要求密码同时含字母和数字（`密码格式为6~16位，且必须包含数字与字母的组合`），创建接口不查这一条，所以取值时带上字母和数字，免得以后在后台保存不了。不给这两个选项时由服务端随机生成。公开查询接口（`channel get`、`channel basic-list`）不返回这两个密码，唯一的读回是创建结果里的 `seminarHostPassword`、`seminarAttendeePassword`：`***` 表示接口存下的和传入的一致，`not stored` 表示接口没有存。创建后要改，用 `channel update-setting`。

> 后台表单里的「低延迟观看」勾选框就是 `--h5-low-latency-flv-enabled Y`。「直播延迟」下拉里的「无延迟」（`pureRtcEnabled`）和「主动延迟」（`highLatencyEnabled`）创建时设不了：`highLatencyEnabled` 不在公开接口里；`pureRtcEnabled` 在创建接口里不可靠（实测传 `Y` 不报错，读回仍是 `N`），所以 `channel create` 没有这个选项。

> `channel create-init` 用于创建并初始化 V4 频道。基础信息直接用平铺参数 `-n/--name`、`-d/--description`、`--scene`、`--template`、`-p/--password`；要一次写入观看条件、回放、角色时，再配合 `--basic-setting-json`、`--master-auth-setting-json`、`--playback-setting-json`、`--roles-json`，平铺参数优先于 JSON。名称、场景、模板缺任何一项，命令会一次报出全部缺失项，例如 `channel create-init is missing required settings: --name, --scene, --template.`。它没有 `--max-viewers` 和 `--auto-record`。只需要一个频道、不需要初始化配置时，用上面的 `channel create`。

> 后台「新建直播」「批量新建」里的「直播方式」（直播、伪直播）创建时设不了：`channel create` 和 `channel batch-create` 建出来的都是普通直播（`streamType` 为 `client`），公开的创建接口里没有这个字段。要伪直播，建完后用 `stream type-update -c <频道ID> --stream-type disk --force` 逐个切换，再用 `channel get -c <频道ID> -o json` 读 `streamType` 确认是 `disk`；批量新建也是一次建完后，对要伪直播的那几场各切一次。详见 streaming.md「直播方式」。

### 场景类型 (newScene)

| 场景 | 说明 | 备注 |
|------|------|------|
| `topclass` | 大班课（默认） | ✅ 推荐 |
| `alone` | 活动营销 | ✅ |
| `seminar` | 研讨会 | ✅ |
| `train` | 企业培训 | ✅ |
| `double` | 双师课 | ⚠️ 需开通权限 |
| `guide` | 导播 | ⚠️ 需开通权限 |
| `smallclass` | 小班课 | ⚠️ 必须带 `--small-class-size-limit 1|6|12`；接口会校验账号余额 |

### 模板类型 (template)

| 模板 | 说明 |
|------|------|
| `ppt` | 三分屏-横屏（默认） |
| `portrait_ppt` | 三分屏-竖屏 |
| `alone` | 纯视频-横屏 |
| `portrait_alone` | 纯视频-竖屏 |
| `topclass` | 纯视频极速-横屏 |
| `portrait_topclass` | 纯视频极速-竖屏 |
| `seminar` | 研讨会 |

### 查看频道列表

```bash
# 基本列表（第一页，20条；默认按频道创建时间降序，最新创建的在前）
<CLI> channel list

# 分页查询
<CLI> channel list -P 2 -l 10

# 按关键词筛选（服务端模糊查询，跨页生效）
<CLI> channel list --keyword "研讨会"

# 按分类筛选（分类 ID 为数字，用 <CLI> channel category list 查询；传非数字会被服务端拒绝）
<CLI> channel list --category-id 340019

# 按观看页状态筛选（live | playback | end | waiting | unStart）
<CLI> channel list --watch-status live

# 指定排序：startTimeDesc（开播时间降序）| startTimeAsc（开播时间升序）
#          | channelCreatedTimeDesc（频道创建时间降序，默认）
# 注意：startTime 排序的键是实际开播记录（未开播过的频道视为最小值），
#       与响应里的 startTime 字段（配置的开播时间，可能是未来的定时开播）不完全一致
<CLI> channel list --order-by startTimeDesc

# JSON输出
<CLI> channel list -o json
```

> 注意：无匹配结果时 CLI 输出提示文本（如 `ℹ️ No channels found`）而不是 JSON，脚本解析前需判空。

### 查看频道详情

```bash
# 表格格式
<CLI> channel get -c <频道ID>

# JSON格式
<CLI> channel get -c <频道ID> -o json
```

> `get`、`update`、`delete` 的频道 ID 参数同时接受 `-c <ID>`、`--channelId <ID>` 和 `--channel-id <ID>`。其它命令族一律用 `--channel-id`，提示词里统一写 `--channel-id` 即可。

### 更新频道

```bash
# 更新名称
<CLI> channel update -c <频道ID> -n "新名称"

# 更新描述
<CLI> channel update -c <频道ID> -d "更新后的描述"

# 更新密码
<CLI> channel update -c <频道ID> -p "newpass123"

# 修改频道所属分类（分类 ID 用 <CLI> channel category list 查询；修改多个频道时逐个调用）
<CLI> channel update -c <频道ID> --category-id <分类ID>

# 更新多个字段
<CLI> channel update \
  -c <频道ID> \
  -n "重命名频道" \
  --max-viewers 5000 \
  --publisher "主持人姓名"

# 清空直播结束时间（Y 时不能再传 --end-time）
<CLI> channel update -c <频道ID> --reset-end-time Y

# 编辑频道设置（V4，支持连麦人数、直播封面、开播/结束时间、H5 低延迟、研讨会主持/参会人密码）
<CLI> channel update-setting \
  --channel-id <频道ID> \
  --name "新直播名称" \
  --start-time 1796904000000 \
  --splash-img "https://example.com/cover.png" \
  --h5-low-latency-flv-enabled Y \
  --link-mic-limit 3 \
  --force -o json

# 研讨会频道修改主持密码与参会人密码（不要用 --channel-passwd，那是普通频道密码）
<CLI> channel update-setting \
  --channel-id <研讨会频道ID> \
  --seminar-host-password Host2026a \
  --seminar-attendee-password Join2026b \
  --force -o json

# 切换观看布局模板（横屏/竖屏：ppt | portrait_ppt | alone | portrait_alone | topclass | portrait_topclass）
<CLI> channel template-update --channel-id <频道ID> --template portrait_ppt --force -o json

# 同时设置观看条件：按 API 的 authSettings 字段名写 JSON 数组，每个 rank 一项。
# 外部授权（authType=external）可以带试看：extTrialWatchEnabled 开启时
# extTrialWatchTime（分钟）和 extTrialRedirectUrl 必填，extTrialWatchEndTime 可选。
# 试看字段只在 authType=external 的 rank 上生效，挂在其它类型上会被服务端忽略。
<CLI> channel update -c <频道ID> --auth-settings-json '[{"rank":1,"enabled":"Y","authType":"external","externalKey":"<SecretKey>","externalUri":"https://example.com/auth","extTrialWatchEnabled":"Y","extTrialWatchTime":10,"extTrialRedirectUrl":"https://example.com/over"}]'
```

> `channel update-setting` 映射 `POST /live/v4/channel/update`：
> - `--start-time` / `--end-time` 为 **13 位毫秒时间戳**；清空结束时间用 `--reset-end-time Y`（不可与 `--end-time` 同传）。
> - `--link-mic-limit` 取值 `0`（关闭连麦）到 `16`；支持随时切换并通过 `channel get` 读回核对。
> - `--splash-img` 修改直播封面；本地图片先用 `<CLI> web image-upload --type splashImage --files <本地路径> --force -o json` 上传，若返回协议相对地址 `//...` 补上 `https:` 前缀即可。
> - `--h5-low-latency-flv-enabled Y|N` 可写入手机 H5 低延迟开关，但 `channel get`/`channel basic-list` 不返回该字段（无法经 CLI 读回核验）；公开接口不支持主动延迟（`highLatencyEnabled`）及研讨会「参会者摄像头显示」（`seminarPushPhotoStreamEnabled`）。
> - 研讨会场景请使用 `--seminar-host-password`（主持密码）和 `--seminar-attendee-password`（参会人密码），不要误用 `--channel-passwd`（普通频道密码）。`channel get` 会脱敏 `channelPasswd`，如需读回明文普通密码可用 `channel basic-list --channel-ids <ID>`；研讨会密码由公开查询接口不直接返回明文。
> - 修改观看布局（横屏/竖屏）使用 `channel template-update --channel-id <ID> --template <模板> --force`（三分屏可用 `ppt`/`portrait_ppt`，纯视频可用 `alone`/`portrait_alone`）。

### 复制频道

```bash
# 复制频道，新频道沿用来源频道的配置
<CLI> channel copy --channel-id <源频道ID>

# 指定新频道名称和分类
<CLI> channel copy --channel-id <源频道ID> --name "周四场" --category-id 340019

# 指定新频道的开始和结束时间，格式 yyyy-MM-dd HH:mm:ss，结束时间要晚于开始时间
<CLI> channel copy --channel-id <源频道ID> --name "周四场" --start-time "2026-12-01 18:00:00" --end-time "2026-12-02 12:00:00"

# 非交互环境（agent、脚本）无法弹出确认，必须加 --force
<CLI> channel copy --channel-id <源频道ID> --name "周四场" --force -o json
```

`--start-time` 和 `--end-time` 不传时沿用来源频道的时间，两个都只接受 `yyyy-MM-dd HH:mm:ss`，传 13 位时间戳会报错（接口不收时间戳）。

### 删除频道

```bash
# 带确认提示
<CLI> channel delete -c <频道ID>

# 强制删除（无确认）
<CLI> channel delete -c <频道ID> -f

# JSON输出
<CLI> channel delete -c <频道ID> -o json
```

### 批量删除

```bash
# 删除多个频道
<CLI> channel batch-delete --channelIds <频道ID> <频道ID2> <频道ID3>

# 强制批量删除
<CLI> channel batch-delete --channelIds <频道ID> <频道ID2> -f
```

### 频道标签（直播标签）

标签是账号级的，先建后贴。标签 ID 来自 `viewer label list`（默认每页 10 条，可用 `--page`、`--size` 翻页或调大页大小，如 `--size 50`；清单每条包含 `id` 和 `name`，无单独详情命令）。名称最多 30 个字符（按字符数计）。

```bash
# 列出账号标签（默认每页 10 条，建议带 --size 50 取全量）
<CLI> viewer label list --size 50 -o json

# 新建标签（名称最多 30 个字符）
<CLI> viewer label create --label-name "重点客" --force -o json

# 修改标签名
<CLI> viewer label update --label-id <标签ID> --label-name "新名称" --force -o json

# 给一个或多个频道贴标签，频道 ID 和标签 ID 都是逗号分隔
<CLI> channel label add -c <频道ID>,<频道ID2> -l <标签ID> --force -o json

# 等价写法
<CLI> viewer label channel-ref add -c <频道ID> -l <标签ID> --force -o json

# 按标签查频道
<CLI> account api channels --label-id <标签ID> -o json

# 删除标签
<CLI> viewer label delete --label-id <标签ID> --force -o json
```

> `platform label` 管理的是平台标签，不能贴到频道上。`channel label add` / `viewer label channel-ref add` 写入前会校验 `--label-ids` 是否存在于 `viewer label list`，不存在的标签 ID 会报错退出；贴完后可通过 `<CLI> channel get -c <频道ID> -o json` 查看 `labelData` 字段确认频道当前标签。

### 直播分类（频道分类）

分类是账号级的，用来给频道分组。`material category` 是素材库的分类，和这里无关。清单每条包含 `categoryId`、`categoryName`、`rank`（排序，数字越小越靠前），另有 `userId`、`productLine`；没有单独的详情命令。分类名最多 20 个字符，超长会在发请求前被拒绝并说明上限。

```bash
# 列出全部分类，默认表格；-o json 返回 {"categories": [...]}
<CLI> channel category list -o json

# 新建分类，只必须给名称
<CLI> channel category create --name "周末专场" --force -o json

# 改名
<CLI> channel category update-name --category-id <分类ID> --name "新课专场" --force -o json

# 调整顺序：把这个分类移到另一个分类之后。置顶就是移到清单第一条「默认分类」之后
<CLI> channel category update-rank --category-id <分类ID> --after-category-id <默认分类ID> --force -o json

# 删除分类
<CLI> channel category delete --category-id <分类ID> --force -o json
```

> 新建返回服务端给的 `categoryId`、`categoryName`、`rank`。删除成功返回 `{"success": true, "categoryId": ...}`；对同一个 ID 再删一次报 `illegal category id: categoryId`（退出码 1），可以用来区分「已经不存在」。改名和调整顺序成功时返回 `{"success": true, ...}`，接口本身只回一个空字符串，所以改后的名称和位置要用 `channel category list` 读回确认；对不存在的分类 ID 同样报 `illegal category id: categoryId`。「默认分类」不能改名（报 `can't change default category`），接口文档也约定它不能移动。移动会改到其它分类的 `rank` 数值：排在被移动分类后面的分类 `rank` 各加 1，相对顺序不变，删掉被移动的分类后也不会恢复，所以「置顶」前要先向用户说明这一点。分类 ID 用在 `channel update --category-id`、`channel list --category-id`、`channel copy --category-id`。不要删除「默认分类」。

### 角色账号（助教、嘉宾）

`channel role account-create` 在频道下新建助教或嘉宾账号，`channel role list` / `get` 读取，`channel role account-update` 修改，`channel role delete` 删除。新建时 `--actor`（头衔）和 `--nick-name`（昵称）都是必填，和后台的「新建助教」表单一致；`--role` 取 `Assistant`（助教）或 `Guest`（嘉宾）。

```bash
# 新建助教，-o json 返回 {"success": true, "result": {账号信息}}，账号 ID 在 result.account
<CLI> channel role account-create --channel-id <频道ID> --role Assistant --actor "助教" --nick-name "王老师" --force -o json

# 列出频道下的角色账号
<CLI> channel role list --channel-id <频道ID> -o json

# 读一名账号的全部设置
<CLI> channel role get --channel-id <频道ID> --account-id <账号ID> -o json

# 修改：只带要改的字段，没带的保持不变
<CLI> channel role account-update --channel-id <频道ID> --account-id <账号ID> --nick-name "李老师" --force -o json

# 删除一名角色账号，-o json 返回 {"success": true, "result": true}
<CLI> channel role delete --channel-id <频道ID> --account-id <账号ID> --force -o json
```

> 新建时缺 `--actor` 或 `--nick-name`，或者把其中一个给成空串、纯空格，都会在发请求前报错退出（`required option '...' not specified`，或 `... cannot be empty`，退出码 1）。这道校验在 CLI 一侧：接口对缺省的头衔和昵称不报错，而是按默认值「助教」「王老师」建出账号。头衔 1~10 个字、昵称 1~30 个字由服务端校验，超长报 `头衔长度应在1~10之间`、`昵称长度应在1~30之间`；`--passwd` 6~16 位，位数不对报 `密码长度应在6~16之间`；新建时不给 `--passwd`，服务端生成随机密码。`--passwd` 给成空串或纯空格时，两条命令都在发请求前报错退出，因为接口对空密码不报错：放过去的话，新建时会生成一个随机密码，修改时会丢掉空值并照样返回成功。`account-update` 里给了但为空的 `--actor`、`--nick-name` 同样被拒绝，原因相同；要让某一项保持不变，就不要带这个选项。`channel role get` / `list` 返回的 `passwd` 是明文，不是打码值。两条写入命令的 `-o json` 返回 `{"success": true, "result": {...}}`；`account-update` 的 `result` 是接口的回显，`avatar` 一律是 null，不能当作读回，改完用 `channel role get` 确认。角色账号挂在频道下，随频道一起删除。

> `channel role delete` 删除前会先读一次这名账号，因为接口对已经不存在的账号也返回成功（`result: false`）。账号已经删掉或从来不存在时退出码 1，报 `角色账号不存在: <账号ID> (Failed to getAccount: account does not exist)`，不会发出删除请求，也不会先弹确认。所以对同一个账号再删一次，看到这条报错就说明它已经不在了；删除成功后仍然用 `channel role list` 或 `channel role get` 读回确认。频道不存在时报 `Failed to getAccount: channel does not exist`。

**权限列表 `--purview-list-json`。** 后台「新建助教 / 设置助教」弹窗里的「角色权限」和「互动应用权限」，以及「新建嘉宾 / 设置嘉宾」里的「禁言时可发言」，用 `--purview-list-json` 传给 `channel role account-create` 和 `channel role account-update`。它是 JSON 数组，每个元素是一个对象，只有 `code` 和 `enabled` 两个键：`code` 是权限码，`enabled` 是字符串 `"Y"` 或 `"N"`。权限码就是 `channel role get` / `channel role list` 读回的同名字段。

```bash
# 新建助教时一次设好权限，没列出的项保持服务端默认值
<CLI> channel role account-create --channel-id <频道ID> --role Assistant --actor "助教" --nick-name "王老师" --purview-list-json '[{"code":"chatListEnabled","enabled":"N"},{"code":"chatAuditEnabled","enabled":"Y"},{"code":"monitorEnabled","enabled":"Y"}]' --force -o json

# 新建嘉宾，不允许在禁言时发言
<CLI> channel role account-create --channel-id <频道ID> --role Guest --actor "嘉宾" --nick-name "李老师" --purview-list-json '[{"code":"chatWhenBannedEnabled","enabled":"N"}]' --force -o json

# 修改已有账号的权限：只列要改的项，其它权限不变；可以和 --actor、--nick-name、--passwd、--avatar 写在同一条命令里
<CLI> channel role account-update --channel-id <频道ID> --account-id <账号ID> --purview-list-json '[{"code":"chatWhenBannedEnabled","enabled":"Y"}]' --force -o json
```

| 后台名称 | 分组 | 权限码 | 新建助教时的默认值 |
| --- | --- | --- | --- |
| 在线列表 | 角色权限 | `chatListEnabled` | Y |
| PPT翻页 | 角色权限 | `pageTurnEnabled` | N |
| 聊天审核 | 角色权限 | `chatAuditEnabled` | N |
| 气氛助手 | 角色权限 | `chatInteractionEnabled` | N |
| 监播 | 角色权限 | `monitorEnabled` | N |
| 开播情况 | 角色权限 | `streamStatusEnabled` | Y |
| 签到 | 互动应用权限 | `checkinEnabled` | Y |
| 抽奖 | 互动应用权限 | `lotteryEnabled` | Y |
| 问卷 | 互动应用权限 | `questionnaireEnabled` | Y |
| 答题卡 | 互动应用权限 | `answerEnabled` | Y |
| 计时器 | 互动应用权限 | `timerEnabled` | Y |
| 红包 | 互动应用权限 | `redpackEnabled` | Y |
| 卡片推送 | 互动应用权限 | `cardPushEnabled` | Y |
| 公告 | 互动应用权限 | `notifyEnabled` | Y |
| 商品库 | 互动应用权限 | `liveProductEnabled` | Y |
| 福袋 | 互动应用权限 | `luckyBagEnabled` | Y |
| 幸运抽奖 | 互动应用权限 | `luckyLotteryEnabled` | Y |
| 大屏互动 | 互动应用权限 | `interactiveScreenEnabled` | Y |
| 禁言时可发言（只有嘉宾表单有这一项） | 角色权限 | `chatWhenBannedEnabled` | Y |

> 写错时服务端只报一层，退出码都是 1，账号的其它设置不动：元素写成字符串（`["chatAudit"]`）报 `JSON parse error … TemplateRolePurviewBO`；键名不是 `code`（例如 `purview`、`purviewCode`）报 `权限编码不能为空`；缺 `enabled` 报 `权限开关不能为空`；`code` 去掉 `Enabled` 后缀或者服务端不认识报 `权限编码值不正确`；`enabled` 写成 JSON 的 `true`、小写的 `n` 或别的值报 `权限开关值不正确`。空数组 `[]` 被接受，什么都不改。`account-update` 的返回是接口回显，不能当读回，改完用 `channel role get` 看同名字段。一个频道只能有一名助教开监播，再给第二名开时报 `已经有其他账号设置了监播权限`，这名助教不会建出来。上表的权限码服务端都接受，公开接口文档只为 `purviewList` 列了其中一部分；读回里还有 `voteEnabled`、`assistantLinkMicEnabled` 等字段，后台的助教弹窗没有对应的项，写入没有验证过。`channel role batch-create` 的元素里不放权限字段（写了也会被服务端丢掉），要带权限新建就用 `account-create`。

**批量新建：`channel role batch-create`。** 一次建出多名助教或嘉宾。`--accounts-json` 是数组，每个元素是一名账号，字段名和 `account-create` 的选项名不一样：`role`（`Assistant` 或 `Guest`）、`nickname`（昵称，小写 n，不是 `nickName`）、`passwd`（密码，不写时服务端生成随机密码）、`actor`（头衔，不写时是默认的「助教」「嘉宾」）、`avatar`（头像 URL）。元素里写别的字段（例如 `nickName`，或任何带 `Enabled` 的权限字段）会被服务端静默丢掉，不报错：`nickName` 写错时昵称回落成系统起的「吴老师」这类名字。

```bash
# 批量生成 2 位嘉宾并指定昵称，同时把「禁言时可发言」关掉
<CLI> channel role batch-create --channel-id <频道ID> --accounts-json '[{"role":"Guest","nickname":"嘉宾一"},{"role":"Guest","nickname":"嘉宾二"}]' --chat-when-banned-enabled N --force -o json
```

公开的批量新建接口不接受任何权限，所以后台「批量生成嘉宾」表单里的「禁言时可发言」由 `--chat-when-banned-enabled <Y|N>` 补上：账号建完后，命令对每一名新建的嘉宾再发一次修改请求，人数多时比单纯批量新建慢；其中某一次失败时退出码 1，报错里列出已经建成的账号。助教不适用，命令会跳过。`-o json` 返回接口建出的账号数组，账号 ID 在每项的 `account`，密码在 `passwd`（明文）；带这个选项时，嘉宾那几项的 `chatWhenBannedEnabled` 是修改后接口返回的值，仍然用 `channel role list` 读回确认。其它权限不能批量设，建完后逐个用 `account-update --purview-list-json`。

### 主讲信息（频道级）

后台「主讲设置」里这位主讲的头衔、昵称、密码、头像，用 `chat role teacher-get` 读、`chat role teacher-update` 改，`channel role teacher-list` 按频道批量读。它们改的是频道自己的主讲，不是账号级的「主讲管理」（那是 `platform anchor`）；`channel update --publisher` 改的 publisher 是另一个字段，不是主讲昵称。

| 后台「主讲信息」 | `teacher-get` / `teacher-list` 返回的字段 | `teacher-update` 的选项 | 取值规则 |
|---|---|---|---|
| 头衔 | `actor` | `--actor <头衔>` | 1-10 个字 |
| 昵称 | `nickname` | `--nickname <昵称>` | 不能为空 |
| 密码 | `passwd` | `--passwd <密码>` | 6-16 位字母数字，就是频道密码 |
| 头像 | `avatar` | `--avatar <图片URL>` | 图片地址 |

```bash
# 读这个频道的主讲信息，-o json 返回 account、actor、avatar、channelId、nickname、passwd
<CLI> chat role teacher-get -c <频道ID> -o json

# 修改：只带要改的选项，没带的保持不变；-o json 成功时输出 true
<CLI> chat role teacher-update -c <频道ID> --actor "讲师" --nickname "王老师" --passwd "Abc12345" --force -o json

# 一次读多个频道的主讲信息，返回数组，每个频道一项
<CLI> channel role teacher-list --channel-ids <频道ID,频道ID> -o json
```

> `teacher-update` 的取值在发请求前由 CLI 校验，不合规就报错退出（退出码 1），不会发出请求，主讲信息不变。接口自己对这些都不报错：3 位的密码、20 位的密码、11 个字的头衔它都能写进去，一个字段都不给的请求它也返回成功。后台表单是拦的，所以由 CLI 把关。
> - 一个选项都不带：报 `At least one of --nickname, --actor, --passwd or --avatar must be provided`。放过去的话四个字段都不会变，但服务端会把头像另存成一个新的上传文件。
> - `--passwd`：就是频道密码，改完 `channel basic-list` 的 `channelPasswd` 一起变，开播端和观看页用的是同一个。规则同「密码保护」：位数不对报 `Password must be 6-16 characters long`，含符号报 `Password must contain only alphanumeric characters`。
> - `--actor`：空串、纯空格、超过 10 个字都报 `Actor must be 1-10 characters long`。
> - `--nickname`：空串、纯空格报 `Nickname cannot be empty`。
> - 要保持某一项不变，就不要带那个选项，不要给空值。`teacher-get` 和 `teacher-list` 返回的 `passwd` 是明文；`teacher-update` 的输出只是接口的回显，改完用 `teacher-get` 读回确认。
> - 频道号不存在时，两条命令都报 `Unexpected error: illegal channel id: <频道号>`（退出码 1）。
> - 每一次成功的修改，服务端都会把头像另存成一个新的上传文件（`avatar` 的地址会变），CLI 没有删除上传文件的命令。只在确实要改时调用，不要拿它试探取值。

### 角色权限-功能配置（开播端功能开关）

后台「角色权限 → 功能配置」页签（主讲设置、助教设置、嘉宾设置里都有）管的是开播端的功能开关：网页开播和客户端通用的、客户端专属的、网页开播的，以及开播端展示哪些互动应用。它按角色存，用 `channel role config-get` 读、`channel role config-update --config-json` 改。`channel get` 和 `channel basic-list` 的返回里没有这些配置，`channel update-setting` 也改不到，只能用这两条命令。

```bash
# 读主讲的功能配置，-o json 直接返回配置对象
<CLI> channel role config-get --channel-id <频道ID> --role Teacher -o json

# 改：只写要改的键，没写的保持原值
<CLI> channel role config-update --channel-id <频道ID> --role Teacher --config-json '{"screenShareRetainCameraEnabled": "Y", "multiplexingDefaultLayout": "2"}' --force -o json

# 读助教、嘉宾的
<CLI> channel role config-get --channel-id <频道ID> --role Assistant -o json
<CLI> channel role config-get --channel-id <频道ID> --role Guest -o json
```

`--role` 区分大小写，只有 `Teacher`、`Assistant`、`Guest` 三个值，写成小写的 `teacher` 报 `Unexpected error: 角色值不正确`（退出码 1）。嘉宾的配置比主讲、助教少 `multiplexingDefaultLayout`、`webStartTimerDisplayEnabled`、`webStartProductDisplayEnabled` 三个键。

#### 页面文案和键名对照

| 页签分组 | 后台「功能配置」 | 键 | 取值 |
|---|---|---|---|
| 网页/客户端通用配置 | 摄像头状态跟随 | `screenShareRetainCameraEnabled` | `Y` 开启 / `N` 关闭 |
| 网页/客户端通用配置 | 混流布局默认应用 | `multiplexingDefaultLayout` | `1` 单人模式 / `2` 平铺模式 / `3` 主讲模式 |
| 客户端配置 | 摄像头单人模式 | `cameraSingleModeEnabled` | `Y` 开启 / `N` 关闭 |
| 客户端配置 | 设置AI抠像背景图 | `aiVirtualBgUrl` | 图片地址，默认图见下 |
| 客户端配置 | 纯视频-模板中心 | `showSceneTemplateEnabled` | `Y` 展示 / `N` 不展示 |
| 客户端配置 | 提词器功能 | `teleprompterEnabled` | `Y` 展示 / `N` 不展示 |
| 客户端配置 | 数据大屏功能 | `realtimeDashboardEntryEnabled` | `Y` 展示 / `N` 不展示 |
| 客户端配置 | 实时字幕 | `asrFunctionEnabled` | `Y` 开启 / `N` 关闭 |
| 客户端配置 | 画面方向切换入口 | `hideFramesDirectionEnabled` | **反向**：`N` 展示 / `Y` 不展示 |
| 网页开播配置 | 混音开关默认开启 | `remixDefaultEnabled` | `Y` 默认开启 / `N` 默认关闭 |
| 网页开播配置 | 自动上麦 | `webStartGuestAutoMicEnabled` | `Y` 开启 / `N` 关闭 |
| 网页开播配置 | 自动上屏 | `webStartAutoCanvasEnabled` | `Y` 开启 / `N` 关闭 |
| 网页开播配置 | 默认连麦方式 | `defaultOpenMicLinkEnabled` | `audio` 语音连麦 / `video` 视频连麦 |
| 网页开播配置 | 观众连麦默认开启 | `defaultAudienceLinkMicEnabled` | `Y` 开启 / `N` 关闭 |
| 功能权限（开播端展示的应用） | 签到 | `webStartCheckInDisplayEnabled` | `Y` 展示 / `N` 不展示 |
| 功能权限 | 答题卡 | `webStartAnswerDisplayEnabled` | 同上 |
| 功能权限 | 计时器 | `webStartTimerDisplayEnabled` | 同上，只有主讲、助教有 |
| 功能权限 | 红包 | `webStartRedPackDisplayEnabled` | 同上 |
| 功能权限 | 卡片推送 | `webStartCardPushDisplayEnabled` | 同上 |
| 功能权限 | 公告 | `webStartNotifyDisplayEnabled` | 同上 |
| 功能权限 | 商品库 | `webStartProductDisplayEnabled` | 同上，只有主讲、助教有 |
| 功能权限 | 抽奖 | `webStartLotteryDisplayEnabled` | 同上 |
| 功能权限 | 问卷 | `webStartQuestionnaireDisplayEnabled` | 同上 |
| 功能权限 | 福袋 | `webStartLuckyBagDisplayEnabled` | 同上 |
| 功能权限 | 幸运抽奖 | `webStartLuckyLotteryDisplayEnabled` | 同上 |
| 功能权限 | 大屏互动 | `webStartInteractiveScreenDisplayEnabled` | 同上 |
| 功能权限 | 连麦 | `webStartLinkMicDisplayEnabled` | 同上 |
| 功能权限 | 多媒体 | `webStartMultiMediaDisplayEnabled` | 同上 |
| 功能权限 | 成员列表 | `webStartMembersDisplayEnabled` | 同上 |

> 写入和校验：
> - `--config-json` 是一个 JSON 对象，写入是合并：只带要改的键，其余保持原值。开关类的值都写成字符串 `"Y"`、`"N"`，写成 JSON 的 `true` 报 `Unexpected error: 混音默认开关值不正确` 这类错误；`multiplexingDefaultLayout` 写数字 `2` 也能存进去。
> - 非法取值由服务端逐键校验，报 `Unexpected error: <这一项>值不正确`，整份请求都不生效，读回和原来一样。实测：混流布局给 `9` 报 `混流布局默认应用值不正确`，摄像头状态跟随给 `maybe` 报 `共享保持摄像头状态开关值不正确`，摄像头单人模式给 `maybe` 报 `摄像头单人模式开关值不正确`，提词器给 `true` 报 `提词器开关值不正确`，签到给 `1` 报 `签到开关值不正确`，默认连麦方式给 `maybe` 报 `连麦默认方式值不正确`。
> - 不存在的键名（比如 `notARealSetting`）接口照样返回成功，但什么都不会变，读回里也不会出现它。空对象 `{}` 同样返回成功、什么都不变。所以写完要用 `config-get` 读回确认。
> - 不是 JSON 的文字、JSON 数组，CLI 在本地就拒绝，退出码 1：`Unexpected error: Unexpected token 'h', "hello" is not valid JSON`、`Unexpected error: value must be a JSON object`。
> - 频道不存在时两条命令都报 `Unexpected error: 找不到频道`（退出码 1）。成功时 `-o json` 返回 `{"success": true, "result": true}`，只是接口的回显。
> - 新建频道的开关不一定都是关闭，有的初始就是开启或展示，改之前先 `config-get` 读一遍。
> - 能写、读不回的键：`defaultOpenMicLinkEnabled`、`defaultAudienceLinkMicEnabled`、`webStartLotteryDisplayEnabled`、`webStartQuestionnaireDisplayEnabled` 写入返回成功，但 `config-get` 不返回它们，没法读回确认。
>
> 几项容易弄错的：
> - 「实时字幕」是 `asrFunctionEnabled`，它是开播端能不能用实时字幕的权限，按角色存。关着时后台「字幕」页不让打开实时字幕（提示「实时字幕使用权限已关闭」）。频道「字幕」页自己的实时字幕开关是另一份配置，用 `channel subtitle config-get` 读、`channel subtitle config-update --real-time-subtitle-enabled Y|N` 改，两边不是一回事。`channel subtitle config-get` 的返回里也有一个 `asrFunctionEnabled`，它就是功能配置里这个值（一边改了两边都变），不是字幕页的开关。接口不拦权限：权限是 `N` 时，`channel subtitle config-update --real-time-subtitle-enabled Y` 照样写得进去。
> - 「画面方向切换入口」的 `hideFramesDirectionEnabled` 取值反向：`N` 是展示，`Y` 是不展示。
> - 「混流布局默认应用」：`1` 单人模式、`2` 平铺模式、`3` 主讲模式，主讲和助教的配置里有，嘉宾的没有。
> - 「AI抠像背景图」是 `aiVirtualBgUrl`，默认图是 `https://polyv-doc.oss-cn-shenzhen.aliyuncs.com/images/default/default_ai_virtual_bg.jpg`。换成自己的图：先用 `web image-upload --type cameraImage --files <图片> --force -o json` 上传（1280×720，png 或 jpg，不超过 2 MB），再把返回的图片地址写进 `aiVirtualBgUrl`；恢复默认就把 `aiVirtualBgUrl` 写回上面这个地址。值不是合法的图片地址报 `AI抠像背景图URL格式不正确`。上传后的图片没有删除命令，不要拿上传来试探。

### 观看链接与二维码

观看链接是服务端给的 `watchUrl`，`channel get` 的输出里没有这个字段，要用 `channel basic-list` 读。

```bash
# 读观看链接：-o json 返回 contents[0].watchUrl
<CLI> channel basic-list --channel-ids <频道ID> -o json

# 把观看链接的二维码存成本地 PNG，同时打印链接和文件路径
<CLI> channel watch-qr-code -c <频道ID> --output-file <图片路径> -o json
```

> `channel watch-qr-code` 先读 `watchUrl`，再在本地生成图片，不访问任何图片服务。JSON 输出包含 `channelId`、`watchUrl`、`outputFile`（绝对路径）。目标目录不存在时会一并创建，已有的同名文件会被替换。图片是 8 位灰度 PNG，每个模块 8 像素、四周留 4 个模块的白边，二维码内容就是 `watchUrl` 这一个链接。频道不存在时退出码 1（服务端报 `存在非法频道ID: <频道ID>`），不写文件。

### 开播链接（客户端、手机）

网页开播的免密链接带登录 token，由接口给出，用 `channel token login-url`。客户端开播链接和手机开播链接不带 token，后台是按固定模板拼出来的，不调接口：`channel start-url` 读一次频道，再用同样的模板在本地拼出这两条链接。

```bash
# 取频道自己的客户端开播链接和手机开播链接，-o json 返回 channelId、clientStartUrl、mobileAppStartUrl
<CLI> channel start-url --channel-id <频道ID> -o json

# 取助教、嘉宾账号的手机开播链接（后台嘉宾「登录」弹窗里那一条），-o json 多返回一个 accountId
<CLI> channel start-url --channel-id <频道ID> --account-id <角色账号> -o json
```

> `clientStartUrl` 是 `https://console.polyv.net/live/start-client.html?channelId=<频道ID>`，就是后台「开播方式」里「客户端开播」这一项打开的链接。它本身不带登录 token，也不存在带 token 的形式：后台给客户端的就是这一条，从已登录的后台页面里打开。用户要「客户端开播的免登录链接或令牌」时，给这条链接并说明这一点，不要再去 `channel token` 里找；带登录 token 的只有网页开播链接。`mobileAppStartUrl` 是 `https://m.polyv.net/download/live?appScheme=<编码后的 plvapp://live.polyv.net/streamer?param=…>`，`param` 是一段 Base64 的 JSON，内容是频道号、昵称「主讲」和频道密码；密码就是 `channel basic-list` 返回的 `channelPasswd`（频道没设密码时是服务端默认给的随机密码），所以这条链接不要外传。命令只读不写，重复执行结果一致。频道不存在时退出码 1（服务端报 `存在非法频道ID: <频道ID>`），什么也不返回。

> 不带 `--account-id` 时两条链接都是频道自己的，手机开播链接里放的是频道号和频道密码，给嘉宾或助教账号用是不对的。后台嘉宾列表行末「登录」打开的「嘉宾登录设置」弹窗里，手机开播链接用的是嘉宾账号和嘉宾密码，这时要加 `--account-id <角色账号>`（账号 ID 用 `channel role list` 或 `channel role get` 读）：`mobileAppStartUrl` 的 `param` 变成角色账号和这个账号的密码，命令自己用读角色账号的接口取密码（`channel role get` / `list` 返回的 `passwd` 是明文），`nick` 仍是「主讲」；`clientStartUrl` 还是频道的，返回里多一个 `accountId`。命令不检查角色，助教账号同样能拼。已经知道账号密码时可以再加 `--password <密码>`，命令就不读账号；`--password` 只和 `--account-id` 一起用，单独给会在读任何数据之前报错退出。角色账号不存在时退出码 1，报 `角色账号不存在: <账号ID> (Failed to getAccount: account does not exist)`；账号属于别的频道时同样退出码 1，报 `角色账号不属于这个频道: <账号ID> (属于频道 <它所属的频道ID>)`（读账号的接口本身不校验频道，这一道是 CLI 加的）。同一名嘉宾的嘉宾后台免密登录链接（网页开播，带 loginToken）是另一条命令：`channel token login-url --channel-id <频道ID> --account-id <角色账号>`。

### 预约与提醒开关

```bash
# 查看频道的预约、短信提醒、自定义提醒等开关
<CLI> channel booking get --channel-id <频道ID>

# 只改提示文案，其余开关保持原值
<CLI> channel booking update --channel-id <频道ID> --booking-tips "开播前十分钟入场" --force

# 开启微信预约，短信提醒在开播前 30 分钟发送
<CLI> channel booking update --channel-id <频道ID> --booking-enabled Y --sms-remind-enabled Y --sms-remind-send-time-point 30m --force

# 查询预约统计：预约总人数、真实预约人数、虚拟预约人数
<CLI> channel booking stats --channel-id <频道ID>
```

> 接口要求 `bookingEnabled` 和 `smsRemindEnabled` 同时存在，缺一个就报“开播短信提醒开关不能为空”。`update` 会先读取当前设置、再合并你给的字段，所以只传一个开关也可以。可选开关还有 `--display-booking-number-enabled`、`--custom-booking-enabled`、`--custom-booking-callback-url`。记录查询仍是 `statistics weixin-booking-list`。`stats` 返回 `total`、`realCount`、`virtualCount`（total = realCount + virtualCount），结果按频道缓存 1 分钟。

### 观众报名状态

```bash
# 按接入方观众ID查询报名及审核状态；未报名返回 hasEnroll=N，不算调用失败
<CLI> channel enroll-record get --channel-id <频道ID> --viewer-id <观众ID>
```

> `auditStatus` 为 `W` 待审核、`P` 已通过、`F` 已拒绝，未报名时为空。频道没开审核时报名成功即满足观看条件。

### 报名观看配置

```bash
# 查询频道报名观看的开关、审核开关和报名表单字段，结果与保利威后台一致（接口有约 1 分钟缓存）
<CLI> channel enroll-setting get --channel-id <频道ID>
```

> 频道没开报名观看时 `enabled` 返回 `N`，不算调用失败。`fields` 按展示顺序（`rank` 降序）排列，`type` 为 `mobile`、`name`、`text`、`radio`、`checkbox`、`email`、`area`、`upload`、`tips`、`privacy` 之一，单选/多选的 `options` 是 JSON 数组字符串。供接入方在自有页面渲染与后台一致的报名表单。

### 直播暂存

```bash
# 分页查询频道的直播暂存文件；--page 从 1 开始，--page-size 1-1000
<CLI> channel record-file list --channel-id <频道ID>
<CLI> channel record-file list --channel-id <频道ID> --page 2 --page-size 20
```

> 只返回当前账号有权限访问、且尚未到期的暂存文件。`contents` 里每项的 `origin` 表示来源（`manual` 手动录制、`complete` 自动完整回放、`part` 自动片段、`merge` 合并、`clip` 裁剪、`smart-clip` 智能裁剪、`material` 素材库视频），`startTime`/`endTime` 为 `yyyyMMddHHmmss`，`duration` 单位秒，`filesize` 单位字节。临时文件的剩余天数以 `daysLeft` 为准（按账号当前生效的暂存保留配置计算），不要按固定天数自行推算；`permanentStorage=Y` 表示永久保存。

### 暂存视频大纲

```bash
# 分页查询频道下已创建的大纲（AI 看）任务；不传 --file-id 时查整个频道
<CLI> channel record-file outline list --channel-id <频道ID>

# 只看某一个暂存文件
<CLI> channel record-file outline list --channel-id <频道ID> --file-id <暂存文件ID>
```

> 只读已有结果，不会触发大纲生成；从未发起过大纲任务的暂存文件不会出现在结果里。`status` 为 `init` 初始化、`srt_processing` 字幕生成中、`outline_processing` 大纲生成中、`audit` 待审核、`success` 完成、`fail` 生成失败（此时看 `failReason`）。大纲和答题内容不在返回值里，`outlineUrl`、`questionUrl` 是 JSON 地址，需要自己请求这两个地址取内容。

## 频道配置

### 密码保护

频道密码（接口字段 `channelPasswd`）也就是主讲登录密码；观看页的「密码观看」是 `watch-condition set --auth-type code`，是另一回事。CLI 只收 6-16 位的字母和数字，`channel create -p`、`channel update -p`、`channel password-update --passwd`、`chat role teacher-update --passwd` 四条命令是同一条规则：不合规的取值在发请求前就被拒，退出码 1，不会发出请求，原密码不变。

```bash
# 创建时设置密码
<CLI> channel create -n "私密直播" -p "secure123"

# 更新密码
<CLI> channel update -c <频道ID> -p "newpass456"

# 读明文密码：channel get 把密码显示成 ***masked***，明文在 basic-list 的 channelPasswd 里
<CLI> channel basic-list --channel-ids <频道ID> -o json
```

- 密码不能清空，CLI 也没有「移除密码」这个操作：`channel update -c <频道ID> -p ""` 报 `Channel update options validation failed: Password must be 6-16 characters long`，`channel password-update --passwd ""` 报 `Missing required option(s): passwd`，不传 `--passwd` 报 `required option '--passwd <password>' not specified`，都不会发出请求。每条频道都有密码，没设过的是服务端给的 6 位随机密码，要换就换成一个新的 6-16 位密码。
- 报错原文：位数不对是 `Password must be 6-16 characters long`，含字母数字以外的字符是 `Password must contain only alphanumeric characters`。`channel update -p` 的报错前面带 `Channel update options validation failed: `，`channel password-update` 和 `chat role teacher-update` 的没有前缀。
- `channel update-setting --channel-id <频道ID> --channel-passwd <新密码>` 不经过上面这条 CLI 校验，由服务端校验：过短或超长报 `密码长度不正确`，带符号的密码（后台表单也接受的 `@`、`!` 等）会被真的写进去。确实要设带符号的密码用它；测「非法密码会不会被拒」不要用它，它的结果和另外两条命令不一样。

#### 单独改密码：channel password-update

```bash
# 改一个频道的密码，再读回。务必带 --channel-id
<CLI> channel password-update --user-id <用户ID> --channel-id <频道ID> --passwd "newpass456" --force
<CLI> channel basic-list --channel-ids <频道ID> -o json
```

| | `channel update -p` | `channel password-update` |
|---|---|---|
| 走的接口 | 频道基础更新接口，可以和名称、描述等一起改 | 只改密码的接口，一次只改密码 |
| 范围 | 一个频道 | 带 `--channel-id` 改这一个；**不带 `--channel-id` 改这个账号下的全部频道** |
| 必填 | `-c <频道ID>`、`-p <新密码>` | `--user-id <用户ID>`、`--passwd <新密码>` |

- `--user-id` 是直播账号的用户 ID，从 `<CLI> platform get -o json` 的 `userId` 读。
- 只改一个频道时一定带上 `--channel-id`：省略它，确认提示是 `Update password for all channels?`，带 `--force` 时不提示，直接把账号下所有频道的密码改成同一个。
- `--passwd` 的规则同上（6-16 位字母数字）。服务端自己只拦超过 16 位的（`channel passwd length is incorrect.`）和带空格的（`channel passwd illegal.`），带 `<` `>` 的回 502，两位的密码它能存进去，所以这条规则由 CLI 在发请求前把关。
- 成功时 `-o json` 输出 `true`。频道不存在报 `Failed to updateChannelPassword: channel not found.`（退出码 1）。密码是否生效以 `channel basic-list` 读回为准。

### 观众人数限制

```bash
# 创建时限定：频道建好后立刻设置上限并开启限制
<CLI> channel create -n "限定直播" --max-viewers 500

# 更新人数限制（同时开启限制），只收 1 到 100,000
<CLI> channel update -c <频道ID> --max-viewers 1000

# 取消人数限制（0 表示不限制），也可以直接用它改上限
<CLI> channel max-viewer-set --channel-id <频道ID> --user-id <用户ID> --max-viewer 0 --force
```

- 上限是 0 到 100,000 的整数，和后台表单一样。超过 100,000、负数、非数字都在发请求之前被拒绝，退出码 1，频道的上限不变。
- 0 的含义按命令区分：`channel create --max-viewers 0` 和 `channel max-viewer-set --max-viewer 0` 表示不限制；`channel update --max-viewers` 只负责设上限，传 0 报 `Max viewers must be a positive number`，取消限制用 `channel max-viewer-set`。
- `channel max-viewer-set` 的 `--user-id` 必填，是频道所属的保利威用户 ID，取 `<CLI> channel get --channel-id <频道ID> --output json` 返回里 `userCategory.userId` 的值。
- `channel update` 不弹确认，也没有 `--force` 选项，带上会报 `unknown option '--force'`；`channel max-viewer-set` 是写入命令，非交互环境要带 `--force`。
- `channel update` 带上 `--output json` 输出的仍是一段文字摘要，不是 JSON。改完用 `channel get` 读回 `maxViewerRestrict`（`Y` 为已开启限制）和 `maxViewer`。

### 录制

创建接口的录制设置按场景各有一个，没有通用的 `--auto-record`（带上会报错并提示下面两项）：

```bash
# 研讨会：auto 自动录制（默认），manual 由主持人手动开始
<CLI> channel create -n "季度复盘会" --scene seminar --template seminar --record-mode manual

# 创建后查看和修改研讨会的录制设置
<CLI> channel seminar-record get --channel-id <频道ID>
<CLI> channel seminar-record update --channel-id <频道ID> --enabled N --record-mode auto --force

# 小班课：Y 开启录制（默认 N）
<CLI> channel create -n "小班课" --scene smallclass --small-class-size-limit 6 --is-record Y
```

大班课、活动营销、企业培训、双师课、导播没有创建时的录制设置，录制由推流客户端发起。`--record-mode` 只对 `seminar` 生效，`--is-record` 和 `--small-class-size-limit` 只对 `smallclass` 生效，用在别的场景会报错。

小班课的班型和录制开关创建后没有公开接口可以读回：`channel get`、`channel list`、`channel basic-list` 都不返回这两个字段，班型只体现在频道的连麦人数（`linkMicLimit`）上。

### 系列直播

```bash
# 创建系列直播频道：频道下可以建多个场次，用 session 命令管理。系列直播只支持纯视频的场景和模板
<CLI> channel create -n "系列课" --scene alone --template alone --new-session-enabled Y

# 创建后读回开关
<CLI> channel get -c <频道ID> -o json
```

`--new-session-enabled` 取 `Y`（系列直播）或 `N`（普通直播），不传时为 `N`。`channel get` 返回的 `newSessionEnabled` 是它当前的值。用三分屏模板（如 `ppt`）建系列直播频道时接口会拒绝：`系列直播频道仅支持纯视频，请更换直播模板和场景`。

### 直播间图标和直播封面

```bash
# 更新直播间图标（coverImg 是直播间图标，不是直播封面；
# 非保利威域名下的图片需先调用「上传频道所有装修图片素材」接口上传后再使用）
<CLI> channel update -c <频道ID> --cover-img "https://example.com/cover.jpg"

# 更新直播封面（splashImg 就是管理后台的「直播封面」，开播前展示在引导页；
# 官方 API 文档虽标注为「引导页图片地址」，实际修改的是直播封面）
<CLI> channel update -c <频道ID> --splash-img "https://example.com/splash.jpg"
```

## 输出格式

### 表格格式（默认）

```bash
<CLI> channel list
# 显示表格，包含以下列：
# Channel ID | Name | Status | Scene | Template | Start Time
# 注意：Start Time 列显示的是开播时间（startTime），不是频道创建时间；
#       频道未配置开播时间时显示 -
```

### JSON格式

```bash
<CLI> channel list -o json

# 返回（CLI 自身结构，不是 API 原始响应）：
# {
#   "channels": [
#     {
#       "channelId": "3151318",
#       "name": "频道名称",
#       "status": "waiting",
#       "scene": "topclass",
#       "template": "ppt",
#       "startTime": "2026-09-07T10:10:48.118Z",
#       "description": ""
#     }
#   ],
#   "pagination": { "page": 1, "limit": 20, "total": 2 }
# }
# 注意：startTime 即接口的开播时间，未配置开播时间时为 null；
#       接口不返回频道创建时间，因此输出中没有 createdAt 字段；
#       total 为当前页返回的条数
```

## 常用工作流程

### 创建网络研讨会频道

```bash
<CLI> channel create \
  -n "Q4战略研讨会" \
  -d "全员季度战略回顾" \
  --scene seminar \
  --template seminar \
  --max-viewers 500 \
  -o json

# 研讨会默认自动录制；需要时在创建后关掉
<CLI> channel seminar-record update --channel-id <频道ID> --enabled N --record-mode auto --force
```

### 创建电商直播频道

```bash
<CLI> channel create \
  -n "限时特卖活动" \
  -d "24小时限时特卖直播" \
  --scene alone \
  --template portrait_alone \
  --max-viewers 10000 \
  -o json
```

### 批量清理测试频道

```bash
# 列出测试频道
<CLI> channel list --keyword "test" -o json | jq '.channels[].channelId'

# 批量删除
<CLI> channel batch-delete --channelIds 123 456 789 -f
```

## 故障排除

### "Channel not found"（频道不存在）

- 确认频道ID是否正确
- 检查频道是否属于当前账号
- 确认频道是否已被删除

### "Invalid scene type"（无效场景类型）

- 使用以下之一：`topclass`、`alone`、`seminar`、`train`、`double`、`guide`
- 场景名称区分大小写
- `double` 和 `guide` 需要开通权限

### "密码必须是6-16位字母数字"

报错原文是 `Password must be 6-16 characters long` 或 `Password must contain only alphanumeric characters`，出自 `channel create -p`、`channel update -p`、`channel password-update --passwd` 或 `chat role teacher-update --passwd`：

- 只使用字母和数字
- 长度必须在6-16个字符之间
- 密码不能留空：空字符串不能用来移除密码，见上面「密码保护」
