# 聊天消息管理

本文档详细介绍保利威直播 CLI 的聊天消息管理命令。

## 命令概览

```bash
<CLI> chat <子命令> [选项]
```

## 子命令

### chat send - 发送管理员消息

向指定频道发送管理员消息（文本或图片）。

```bash
<CLI> chat send -c <频道ID> [选项]
```

#### 必需选项

| 选项 | 说明 |
|------|------|
| `-c, --channel-id <id>` | 频道 ID |

#### 可选选项

| 选项 | 说明 |
|------|------|
| `-m, --msg <文本>` | 文本消息内容 |
| `-i, --img-url <url>` | 图片 URL |
| `-p, --pic <url>` | 发送者头像 URL |
| `-n, --nickname <名称>` | 发送者昵称 |
| `-a, --actor <角色>` | 发送者角色 |
| `--admin-index <数字>` | 管理员索引 |
| `-o, --output <格式>` | 输出格式：table（默认）或 json |

> 注意：`-m` 和 `-i` 至少需要提供一个。

#### 示例

```bash
# 发送文本消息
<CLI> chat send -c <频道ID> -m "欢迎观看直播！"

# 发送图片消息
<CLI> chat send -c <频道ID> -i "https://example.com/image.png"

# 发送带自定义昵称的消息
<CLI> chat send -c <频道ID> -m "大家好" -n "主播" -a "主持人"

# JSON 格式输出
<CLI> chat send -c <频道ID> -m "测试消息" -o json
```

---

### chat list - 查看聊天历史

获取指定频道的聊天消息历史记录。

```bash
<CLI> chat list -c <频道ID> [选项]
```

#### 必需选项

| 选项 | 说明 |
|------|------|
| `-c, --channel-id <id>` | 频道 ID |

#### 可选选项

| 选项 | 说明 |
|------|------|
| `--start-day <日期>` | 开始日期筛选（格式：yyyy-MM-dd） |
| `--end-day <日期>` | 结束日期筛选（格式：yyyy-MM-dd） |
| `--page <数字>` | 页码（默认 1） |
| `--size <数字>` | 每页数量，1-100（默认 20） |
| `--user-type <类型>` | 用户类型筛选 |
| `--status <状态>` | 消息状态筛选 |
| `-o, --output <格式>` | 输出格式：table（默认）或 json |

#### 示例

```bash
# 查看最近聊天消息
<CLI> chat list -c <频道ID>

# 分页查看
<CLI> chat list -c <频道ID> --page 2 --size 50

# 按日期范围筛选
<CLI> chat list -c <频道ID> --start-day 2024-01-01 --end-day 2024-01-31

# JSON 格式输出
<CLI> chat list -c <频道ID> -o json
```

#### 表格输出字段

| 字段 | 说明 |
|------|------|
| Message ID | 消息唯一标识 |
| Content | 消息内容（过长会截断） |
| Time | 消息发送时间 |
| Sender | 发送者昵称 |
| User Type | 发送者类型 |

---

### chat delete - 删除消息

删除单条消息或清空频道所有聊天消息。

```bash
<CLI> chat delete -c <频道ID> [选项]
```

#### 必需选项

| 选项 | 说明 |
|------|------|
| `-c, --channel-id <id>` | 频道 ID |

#### 可选选项

| 选项 | 说明 |
|------|------|
| `-m, --message-id <id>` | 要删除的消息 ID |
| `--clear` | 清空该频道所有聊天消息 |
| `-o, --output <格式>` | 输出格式：table（默认）或 json |

> 注意：如果使用 `--clear`，则不需要指定 `--message-id`。

#### 示例

```bash
# 删除单条消息
<CLI> chat delete -c <频道ID> -m abc123

# 清空所有消息
<CLI> chat delete -c <频道ID> --clear
```

> 警告：删除操作不可恢复，执行前会有确认提示。

### chat speak-summary - 场次发言人数和条数

```bash
# 指定场次：返回发言人数（按观众去重）和发言条数
<CLI> chat speak-summary --room-id <频道ID> --session-id <场次ID> -o json

# 不指定场次：查该频道当前正在进行的场次，没有正在进行的场次时接口报错
<CLI> chat speak-summary --room-id <频道ID> -o json
```

输出是 `uv`（发言人数）和 `pv`（发言条数）。本场没有人发言或超过 24 小时，两者都是 0。这条接口不需要签名，也不走 `--baseUrl`。

### chat speak-times - 场次真实发言次数

```bash
<CLI> chat speak-times -c <频道ID> --session-id <场次ID> -o json
```

返回场次当前累计的真实发言次数 `speakTimes`。频道和场次都要给，和 `chat speak-summary` 的区别是不查“当前正在进行的场次”。场次 ID 不存在时接口同样返回 `speakTimes: 0`，不报错，先确认场次存在。

### chat online-user-count - 频道展示在线人数

```bash
<CLI> chat online-user-count --room-id <频道ID> -o json
```

返回 `displayCount`（展示在线人数，含列表外虚拟人数加成，与监控页和观看页一致）、`dummyCount`（列表内虚拟人数）和 `realCount`（真实在线人数）。与 `chat message online-count`（只返回旧接口在线总数）不同，本命令区分真实与虚拟人数。

### chat role teacher-get / teacher-update - 频道的主讲信息

读和改后台「主讲设置」里这位主讲的头衔（`actor`）、昵称（`nickname`）、密码（`passwd`，就是频道密码）、头像（`avatar`）。

```bash
# 读这个频道的主讲信息
<CLI> chat role teacher-get -c <频道ID> -o json

# 改：只带要改的选项，没带的保持不变，至少带一个
<CLI> chat role teacher-update -c <频道ID> --actor "讲师" --nickname "王老师" --passwd "Abc12345" --force -o json
```

`teacher-update` 的取值由 CLI 在发请求前校验：头衔 1-10 个字、昵称不能为空、密码 6-16 位字母数字，一个选项都不带也报错，不会发出请求。报错原文和字段对照见 channel-management.md「主讲信息」。账号级的「主讲管理」是 `platform anchor`，不是这两条命令。

---

## 禁言踢人管理 (Story 11-2)

### chat ban - 禁言用户

禁言指定用户，支持频道级别和账号级别（全局）。

```bash
<CLI> chat ban [选项]
```

#### 选项

| 选项 | 说明 |
|------|------|
| `-c, --channel-id <id>` | 频道 ID（频道级别禁言时必需） |
| `-u, --user-ids <ids>` | 用户 ID，多个用逗号分隔（必需） |
| `--global` | 全局禁言（账号级别） |
| `-o, --output <格式>` | 输出格式：table（默认）或 json |

#### 示例

```bash
# 频道级别禁言
<CLI> chat ban -c <频道ID> -u user1,user2

# 全局禁言
<CLI> chat ban -u user1,user2 --global

# JSON 格式输出
<CLI> chat ban -c <频道ID> -u user1 -o json
```

---

### chat unban - 解除禁言

解除用户的禁言状态。

```bash
<CLI> chat unban [选项]
```

#### 选项

| 选项 | 说明 |
|------|------|
| `-c, --channel-id <id>` | 频道 ID（频道级别解禁时必需） |
| `-u, --user-ids <ids>` | 用户 ID，多个用逗号分隔（必需） |
| `--global` | 全局解禁（账号级别） |
| `-o, --output <格式>` | 输出格式：table（默认）或 json |

#### 示例

```bash
# 频道级别解禁
<CLI> chat unban -c <频道ID> -u user1,user2

# 全局解禁
<CLI> chat unban -u user1,user2 --global
```

---

### chat kick - 踢人

将用户踢出直播间，支持频道级别和账号级别（全局）。

```bash
<CLI> chat kick [选项]
```

#### 选项

| 选项 | 说明 |
|------|------|
| `-c, --channel-id <id>` | 频道 ID（频道级别踢人时必需） |
| `--viewer-ids <ids>` | 观众 ID，多个用逗号分隔 |
| `-n, --nick-names <names>` | 观众昵称，多个用逗号分隔 |
| `--global` | 全局踢人（账号级别） |
| `-o, --output <格式>` | 输出格式：table（默认）或 json |

> 注意：`--viewer-ids` 和 `-n` 至少需要提供一个。

#### 示例

```bash
# 频道级别踢人
<CLI> chat kick -c <频道ID> --viewer-ids viewer1,viewer2 -n Nick1,Nick2

# 全局踢人
<CLI> chat kick --viewer-ids viewer1 --global

# JSON 格式输出
<CLI> chat kick -c <频道ID> --viewer-ids viewer1 -o json
```

---

### chat unkick - 解除踢人

解除用户的踢人状态，允许重新进入直播间。

```bash
<CLI> chat unkick [选项]
```

#### 选项

| 选项 | 说明 |
|------|------|
| `-c, --channel-id <id>` | 频道 ID（频道级别解踢时必需） |
| `--viewer-ids <ids>` | 观众 ID，多个用逗号分隔 |
| `-n, --nick-names <names>` | 观众昵称，多个用逗号分隔 |
| `--global` | 全局解踢（账号级别） |
| `-o, --output <格式>` | 输出格式：table（默认）或 json |

#### 示例

```bash
# 频道级别解踢
<CLI> chat unkick -c <频道ID> --viewer-ids viewer1 -n Nick1

# 全局解踢
<CLI> chat unkick --viewer-ids viewer1 --global
```

---

### chat banned list - 查看禁言列表

查看频道的禁言用户、禁言 IP 或禁言词列表。

```bash
<CLI> chat banned list -c <频道ID> [选项]
```

#### 必需选项

| 选项 | 说明 |
|------|------|
| `-c, --channel-id <id>` | 频道 ID |
| `--type <类型>` | 列表类型：userId（用户）、ip（IP地址）、badword（禁言词） |

#### 可选选项

| 选项 | 说明 |
|------|------|
| `-o, --output <格式>` | 输出格式：table（默认）或 json |

#### 示例

```bash
# 查看禁言用户列表
<CLI> chat banned list -c <频道ID> --type userId

# 查看禁言 IP 列表
<CLI> chat banned list -c <频道ID> --type ip

# 查看禁言词列表
<CLI> chat banned list -c <频道ID> --type badword

# JSON 格式输出
<CLI> chat banned list -c <频道ID> --type userId -o json
```

---

### chat kicked list - 查看踢人列表

查看频道被踢出的用户列表。

```bash
<CLI> chat kicked list -c <频道ID> [选项]
```

#### 必需选项

| 选项 | 说明 |
|------|------|
| `-c, --channel-id <id>` | 频道 ID |

#### 可选选项

| 选项 | 说明 |
|------|------|
| `-o, --output <格式>` | 输出格式：table（默认）或 json |

#### 示例

```bash
# 查看踢人列表
<CLI> chat kicked list -c <频道ID>

# JSON 格式输出
<CLI> chat kicked list -c <频道ID> -o json
```

---

## 严禁词管理

### chat badword - 添加、查看、删除严禁词

```bash
# 查看账号级严禁词
<CLI> chat badword list

# 添加账号级严禁词。--user-id 必填，是账号 ID，见 `account current`；多个词用逗号分隔
<CLI> chat badword add --user-id <账号ID> --words "词一,词二" --force

# 添加频道级严禁词
<CLI> chat badword add --user-id <账号ID> -c <频道ID> --words "词一" --force

# 删除账号级严禁词，返回删除后的列表
<CLI> chat badword delete --words "词一,词二" --force

# JSON 格式输出
<CLI> chat badword list -o json
```

> `add` 和 `delete` 都会弹确认，非交互环境加 `--force` 或全局 `--yes`。`chat banned list --type badword` 查的是禁言词列表，和这里的严禁词增删不是同一组命令。

---

## 常见工作流程

### 1. 发送直播公告

```bash
# 发送开播公告
<CLI> chat send -c <频道ID> -m "直播即将开始，请稍候..." -n "系统公告" -a "管理员"
```

### 2. 查看并管理聊天记录

```bash
# 查看今天的聊天记录
<CLI> chat list -c <频道ID> --start-day 2024-01-15 --end-day 2024-01-15

# 如果发现不当内容，删除该消息
<CLI> chat delete -c <频道ID> -m <消息ID>
```

### 3. 直播结束后清理聊天

```bash
# 清空所有聊天消息
<CLI> chat delete -c <频道ID> --clear
```

## 虚拟预约人数设置

### chat robot virtual-booking-update - 设置频道虚拟预约人数

单独设置频道虚拟预约人数，不影响聊天室虚拟人数。

```bash
<CLI> chat robot virtual-booking-update -c <频道ID> --virtual-booking-number <人数> --add-robot-model <timely|fixed_time> [选项]
```

#### 选项

| 选项 | 说明 |
|------|------|
| `-c, --channel-id <id>` | 频道 ID（必填） |
| `--virtual-booking-number <number>` | 虚拟预约人数（必填） |
| `--add-robot-model <model>` | 生效模式：`timely`（立即生效）或 `fixed_time`（分时生效）（必填） |
| `--change-time <seconds>` | 生效时间（秒，20-18000，`fixed_time` 模式必填） |
| `-f, --force` | 跳过确认提示 |
| `-o, --output <格式>` | 输出格式：table（默认）或 json |

#### 示例

```bash
# 立即设置虚拟预约人数为 100
<CLI> chat robot virtual-booking-update -c <频道ID> --virtual-booking-number 100 --add-robot-model timely -f -o json
```

写入后用 `chat robot setting-get -c <频道ID> -o json` 读回 `virtualBookingNumber` 确认。接口返回 `success: true` 只说明请求通过了校验，保存出错时服务端只记日志，接口同样返回成功。账号未开通虚拟预约人数时，接口返回成功但不保存。

读回结果里的 `addRobotModel`、`changeTime` 和 `leftTime` 属于聊天室虚拟人数，不属于虚拟预约人数。用 `fixed_time` 写入后读到 `addRobotModel: "timely"` 是正常现象。CLI 读不回虚拟预约人数的生效模式，不要据此判断写入失败而重复写入。

`fixed_time` 让展示的人数在 `--change-time` 秒内从旧值逐渐变到新值，读回的 `virtualBookingNumber` 是目标值。`timely` 模式下服务端忽略 `--change-time`。

## 错误处理

| 错误信息 | 原因 | 解决方案 |
|---------|------|---------|
| `channelId is required` | 未指定频道 ID | 使用 `-c` 参数指定频道 |
| `msg or imgUrl is required` | 发送消息时未提供内容 | 使用 `-m` 或 `-i` 参数 |
| `messageId is required when --clear is not specified` | 删除时未指定消息 ID | 使用 `-m` 参数或 `--clear` 选项 |
| `changeTime is required for fixed_time model and must be an integer between 20 and 18000` | `fixed_time` 模式缺少 `--change-time`，或取值不在 20-18000 内 | 补上 `--change-time <seconds>` |

## API 参考

相关 API 文档：
- [发送管理员消息](https://help.polyv.net/#/live/api/chat/send_admin_msg)
- [获取聊天历史](https://help.polyv.net/#/live/api/chat/get_history)
- [删除聊天消息](https://help.polyv.net/#/live/api/chat/del_chat)
- [清空聊天记录](https://help.polyv.net/#/live/api/chat/clean_chat)
