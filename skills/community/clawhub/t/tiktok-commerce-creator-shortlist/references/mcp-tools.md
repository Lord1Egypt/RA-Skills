# 小题海外公开数据

先读取当前会话的小题工具声明。实际调用 `mcp__ai_tool_center__collect_overseas`，传顶层 `command` 与 `request`。部分客户端的前缀不同，按当前工具显示名称识别。表中命令是参数值。

| 平台 | 搜索作品 | 作品详情 |
| --- | --- | --- | --- |
| TikTok | `search_social_posts`，`platform:"tiktok"`、`keyword`，可用 `region:"US"`、`publishTime:"ONE_MONTH"` | `get_social_post_detail`，`platform:"tiktok"`、`postId` |
| Instagram | `search_instagram_reels` 或 `search_instagram_general`，均传 `keyword` | `get_social_post_detail`，`platform:"instagram"`、`code` |

首次请求不传游标。续页保留同平台、查询词与筛选条件，带回该查询的实际 `paginationContext` 和游标。TikTok 搜索 `cursor → offset`，Instagram 搜索 `pagination_token → paginationToken`。作者近作分页见下文。未返回下一页或游标重复时停止。保留游标原值和类型。

用平台原帖、官方主页或已核实的 permalink 对外引用。可见数字保留口径和采集时间。缺失不补零。鉴权失败转 [配置引导](auth-prompt.md)，单平台错误保留其他平台结果。超时只对有恢复依据的失败项再试一次。

## 作品找人与交叉核对

搜索只返回作品线索。TikTok 作品 ID 用原始字符串，近作按 `create_time`（Unix 秒）计算。平台的返回嵌套可能变化，读取本轮实际字段。

1. 用 TikTok 搜索取 `data.data[].aweme_info`，候选作者优先取 `author.unique_id`、`author.sec_uid`，留作品 ID、原帖链接、`create_time` 和真实互动。Instagram 可先用 `search_instagram_general`，按 `user.username` 找主页。两平台相似昵称只提供线索，明确主页互链或公开自述才视作同一账号。
2. TikTok 主页 `get_social_user_profile`，`request:{"platform":"tiktok","uniqueId":"<真实用户名>"}`。读取 `data.user.follower_count`、`unique_id`、`sec_uid`。Instagram 主页用同命令，改 `platform:"instagram"` 和 `username`。
3. TikTok 近作用 `get_social_user_posts`，`request:{"platform":"tiktok","secUid":"<实际 sec_uid>"}`，读取 `data.aweme_list`、`statistics.play_count`、`digg_count`、`comment_count`。续页 `max_cursor → cursor`，同时回传该次 `paginationContext`。Instagram 近作同命令用 `username`，续页按返回 `pagination_token → paginationToken`。
4. 用实际 TikTok `aweme_id` 调 `get_social_post_detail` 的 `postId`，核对作品地区、产品标签、合作说明、日期和互动。搜索返回作品地区可与所请求 `region` 不同。作者主页未必返回国家，作品地区与受众所在地分别表述。曾在指定 `US` 的搜索页中只得到 4/8 条 `region:US`，其余为其他地区。联用筛选得到空列表时，改同关键词 `search_tiktok_posts`、不传原游标，再按实际时间和市场证据筛。
5. 只交付公开工作账号与合作线索。当前链路没有已验证的 TikTok Shop 带货 GMV 或联系邮箱。公开合作入口可列真实链接，邮箱和 GMV 不猜填。
