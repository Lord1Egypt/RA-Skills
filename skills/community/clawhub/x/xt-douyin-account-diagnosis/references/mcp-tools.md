# 抖音诊断命令

调用小题 `ai-tool-center` 的 `collect_domestic`，子命令放 `command`，参数放 `request`。工具名不是 Shell 命令或 HTTP 路径。当前已实测搜索、资料、首批作品和详情成功，**分页续查未通过**，见下方说明。

| 子命令 | 必填或定位条件 | 允许的其他字段 | 实际返回位置 |
| --- | --- | --- | --- |
| search_dy_users | keyword | page、userType | data.user_list |
| get_dy_user_profile | secUid | 无其他业务字段 | data.user，可能另有 status_code |
| get_douyin_user_posts | sec_user_id 或 profile_url 至少提供一种真实定位信息 | max_cursor、count、session_id、allow_degraded | data.items 与续查状态 |
| get_dy_video_detail | videoId | 无其他业务字段 | data.aweme_detail，可能另有 status_code |

profile_url 分支由当前工具说明支持，本次未另做实测。可选 userType 枚举没有核实，不默认填写。

## 账号搜索与 ID 区分

```json
{"command":"search_dy_users","request":{"keyword":"桔桔的茶园小动物"}}
```

搜索返回 `nickname`、`douyin_id`、`sec_user_id`、`user_id`、`follower_count`、`liked_count`、`work_count`、`desc`、`avatar` 等。按昵称或抖音号实际匹配，不仅看第一条。唯一准确匹配且无身份冲突可继续；多个候选或仅模糊相似则先列出昵称、抖音号等必要信息确认。

以下标识不能混用：

- `douyin_id`：用户可读的抖音号。
- `user_id`／原始 `uid`：数字形式账号 UID，保留字符串。
- `sec_user_id`／原始 `sec_uid`：另一种账号标识。资料命令要求 **secUid**，作品命令要求 **sec_user_id**。
- `post_id`／原始 `aweme_id`：作品 ID。详情命令要求 **videoId**。

不以数字长短猜标识类型，不用抖音号替代 secUid，不从昵称拼主页或 UID。

## 资料与作品

以用户提供或搜索真实返回的 sec_user_id 为输入：

```text
command = get_dy_user_profile
request = {"secUid": 实际 sec_user_id}

command = get_douyin_user_posts
request = {"sec_user_id": 同一实际 sec_user_id, "count": 5}
```

count=5 为本次验证用小样本。用户未指定时业务目标最多 10 条，参数以宿主允许范围为准，实际可能不足。首查省略 max_cursor 与 session_id。

### 资料 data.user

| 字段 | 用途 |
| --- | --- |
| nickname | 昵称 |
| unique_id | 实际抖音号；short_id 可能为“0”，不据此填造缺失账号信息 |
| uid、sec_uid | 分别保留 UID 和 sec 标识 |
| follower_count | 当前粉丝数 |
| following_count | 关注数，不能解释为粉丝活跃数 |
| total_favorited | 账号获赞总量，不能与近期样本点赞混成同一统计范围 |
| aweme_count | 资料报告的作品总数，不等于本次已获取作品数 |
| signature | 账号简介 |
| avatar_thumb／avatar_larger.url_list | 头像地址，按任务需要使用 |
| province、city、ip_location | 分别是资料位置字段和 IP 属地，不能互相补值或视为精确住址 |

资料原始结构含很多无关字段，只整理任务所需公开信息，不全量输出登录、设备、关系权限、日志或令牌字段。

### 作品 data.items

实测包含 `post_id`、`post_url`、`title`、`description`、`published_at`、`like_count`、`comment_count`、`share_count`、`collect_count`、`play_count`、`duration`、`content_type`、媒体 URL 与单条 `unavailable_fields`。

title 可能为空；可使用实际 description 作“作品文案”，明确截取，不伪装成原始标题。未返回完整文案时标注缺失。列表 user_id 实测为 sec 形式，不因此覆盖数字 UID。

首批 5 条实测混合 2021、2023 年旧作和 2026 年当天作品，接口位置不是时间顺序，也不是近期或热度保证。列表未明确置顶时不自行认定；详情如有 is_top，可据真实值标注。duration 单位需确认，不能直接当秒数。

## 详情与指标补查

```text
command = get_dy_video_detail
request = {"videoId": 实际 post_id}
```

原始详情 `data.aweme_detail` 可含 `aweme_id`、`desc`、`create_time`、`share_url`、`is_top`、`statistics`。指标映射：

| 原始 statistics 字段 | 对应列表指标 |
| --- | --- |
| digg_count | like_count（点赞） |
| comment_count | comment_count（评论） |
| share_count | share_count（分享） |
| collect_count | collect_count（收藏） |
| play_count | play_count（播放） |

forward_count 不是已确认的 share_count 同义词，不为凑互动而相加。零播放时不计算以播放为分母的互动率。原始详情可能含 authentication_token 等无关令牌，不写入回复、报告、缓存或包内；仅提取所需字段。

详情只在列表缺少任务需要的字段、需要核对身份或置顶时补查；不机械对每条重复取数。不能把一次详情统计覆盖另一采集时刻的列表后称为统一快照。

## 分页现状

首查实际返回 has_more、next_cursor、session_id、collection_complete=false。工具允许请求字段 max_cursor，但本次将返回的 next_cursor 和 session_id 传回后，实际得到 `code=400`、`success=false`、`data.error_code=session_invalid`、`retryable=false`，因此没有宣称续查成功。

遇到该结果停止当前续查，保留首批样本，报告未完成；不能重复用失效会话，也不自动删除 session、重置游标或重新首查消耗额度。后续只有真实协议明确且会话有效时，才按用户范围续查；保持账号、count 与上下文一致，不猜游标或 page 参数。next_cursor 的数值原样保留，不自行加减或按当前时间造一个。

## 成功与状态

先检查 MCP isError，再检查 `success=true` 且 `code=200`。资料与详情为原始结构，存在内层 status_code 时也核验；列表为规范化结构，检查 partial、collection_complete、unavailable_fields、cache_hit、collected_at、used_fallback、restarted 和单条缺项。不同结构不能硬套同一个 data.items。
