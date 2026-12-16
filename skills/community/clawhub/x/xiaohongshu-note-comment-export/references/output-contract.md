# 回复关系与结果字段

## 响应字段映射

以下为用户提供的 `items[]` 字段说明，尚未经本 Skill 实测；执行时对照真实响应。保留原始字段与结构，标准化表使用下列映射。

| 原始字段 | 标准化字段／处理方式 |
| --- | --- |
| `id`、`note_id` | comment_id、note_id；转为字符串，不改变其值 |
| `content` | content；原样保留 `#话题[搜索高亮]#` 标记，若另生成纯文本使用 content_plain，不覆盖原文 |
| `hash_tags` | 保留高亮词及跳转链接，不把所有高亮词自动当成笔记话题标签 |
| `show_tags`、`show_tags_v2` | 原样保留；明确出现 type=is_author 的标签时 is_author_reply=true，缺失时未知，不靠昵称猜作者 |
| `like_count` | like_count；保留有效0，缺失 null |
| `collected`、`liked`、`downvoted` | 保留原值；不是收藏数、点赞数或点踩数，语义不明时不推断 |
| `score` | score；允许负值，不截断成0，也不称为情感得分 |
| `sub_comment_count` | reply_count_reported；保留原值，数值有效时用于回复数量核对 |
| `user.nickname`、`user.userid` | author_name、author_id |
| `user.red_id`、`user.images` | author_red_id、author_images；小红书号与用户 ID 分开保存 |
| `ip_location` | ip_location；原值记录，不解释为常住地或实时精确位置 |
| `time` | published_at_unix 原值；依据秒级 Unix 时间转换 published_at，展示含时区 |
| `status` | platform_status；含0、-2等，不能据此判定请求失败或丢弃有正文的评论 |
| `sub_comments` | 遍历首屏回复，结构同评论；保存它们所属一级评论 |
| `target_comment` | 保留完整对象或原值；从实际结构可确认的 ID 建立 reply_to_comment_id 等关系，不预设其内部键名 |
| `sub_comment_cursor` | 保存在所属根评论的断点信息中；不当作一级分页游标 |
| `comment_type` | platform_comment_type；保留平台原值，与自定义 hierarchy_type 区分 |
| `show_type`、`share_strategy`、`translation_strategy`、`track_id`、`biz_label`、`at_users`、`friend_liked_msg`、`hidden` | 在原始 JSON 保留，不臆测枚举含义；hidden 不等于请求失败，不自动丢弃 |

评论接口不提供笔记正文、标题或笔记点赞收藏数；需要这些信息时从 fetch_content_detail 获取并明确来源。接口不返回情感、热词统计或地域聚合分析；如另行计算必须标为派生结果，不能伪称接口返回。

## 一条评论或回复一行

默认导出 `comments.csv`、`comments.json`、`collection-status.json`，以独立任务目录存放，避免覆盖旧任务。CSV 使用 UTF-8 BOM；按 CSV 标准转义引号、逗号与换行。ID 一律为字符串，防止丢失前导零或精度。导出 XLSX 时把 ID 和正文写为文本单元格。

| 字段 | 含义与规则 |
| --- | --- |
| source_note_url / note_id / note_title | 原笔记链接、真实笔记 ID、可用标题 |
| comment_id | 接口提供的评论 ID；缺失时为空 |
| record_key | 本地唯一行标识；必须与平台 ID 区分 |
| hierarchy_type | 本地层级标记 root / reply / unknown；不覆盖平台 comment_type |
| root_comment_id | 所属一级评论 ID；一级评论本身可填自身 ID |
| parent_comment_id | 可确认的直接父评论 ID；未知留空 |
| reply_to_comment_id / reply_to_user_id | 明确回复的评论或用户 ID；未知留空 |
| author_id / author_name | 评论者标识与昵称；不据此推断身份 |
| content / media_urls | 原始正文及接口提供的媒体链接；无正文不伪造文本 |
| like_count / published_at | 实际点赞数与评论发布时间，缺失为 null |
| reply_count_reported | 该评论返回的回复总数；仅在语义明确时使用 |
| replies_collected / replies_status | 已取得的唯一回复数，以及 exhausted / partial / unknown / excluded |
| matches_filter | true / false / unknown；筛选必要字段缺失为 unknown |
| relationship_evidence | explicit_id / nested_structure / unknown |
| collected_at | 本次采集时间，含时区 |

上述表是常用明细列；原始 JSON 同时保留上节其他字段及嵌套结构。comments.json 使用 records 保存与 CSV 对应的标准化交付记录，raw_pages 保存去除认证信息后的原始响应，避免原始列表和交付列表混淆。时间按用户提供的秒级单位处理，若实际值与说明冲突则保留原值并标记待确认；零值只有接口明确提供时才写0。

CSV 中来自评论者的文本若可能被表格软件解释为公式，做文本转义；JSON 保留原始正文，并在交付说明 CSV 的文本保护方式。不在 JSON、日志或断点中保留 Key、Cookie、认证头。

## 建立关系与去重

- 每篇按 `(note_id, comment_id)` 去重。相同评论出现在多页或多个返回位置时合并已有字段并保留来源；有冲突时保留冲突记录，不静默覆盖关系。
- 没有平台评论 ID 时，生成带前缀的本地 record_key，comment_id 保持空；不能只按“昵称+正文”合并，以免丢掉不同用户或重复发言。只在有充分来源证据表明为同一条时合并；否则保留并标记可能重复。
- 接口明确嵌套在某主评论下的回复，可以确定所属 root_comment_id；扁平的楼中楼列表不证明每条都直接回复主评论。没有直接父级证据时 parent_comment_id 留空。
- `target_comment` 表示被回复的评论，是引用对象，不自动当作一条新采集回复来计数。只有实际取到独立评论记录时才计入评论数。提取其真实 ID 关联 reply_to_comment_id；其直接回复关系明确时可同时填 parent_comment_id。对象未在本次结果中出现时标记未采得，不伪造正文。
- 嵌套数组层数不自动等于真实对话深度。接口 ID 与嵌套位置矛盾时保留来源并标记关系待确认。

## 筛选与计数

- “一级评论100条”只计唯一一级评论，返回的楼中楼另计；“含回复共100条”按唯一记录计，不足不凑数。
- 默认不筛选。用户指定“评论时间”筛评论发布时间，不能拿笔记发布时间替代。点赞门槛严格区分大于与至少。
- 筛选后的回复仍保留根评论 ID 和回复对象；如父评论不达标，可在 JSON 保留上下文但标为 context，不计入达标数量。不能仅因父评论不符合条件，就跳过其已返回回复的判断。
- 数量上限截断了已返回回复时，状态为 partial，即便上游已结束也不能对本次交付称已采全。
- 分别统计取得、去重后、筛选合格、交付的数量，一级与回复分开。无法判断类型的记录单列 unknown；总数等于三类之和。

## 逐篇状态与验收

`collection-status.json` 至少包含：来源链接、noteId、目标口径与数量、排序与筛选条件、页数、平台报告评论数、唯一一级数、回复数、未知类型数、交付数、一级分页状态、楼中楼状态、停止原因、断点、采集时间。

一级分页状态与楼中楼状态独立记录。楼中楼汇总：任何已采根评论有明确缺口为 partial；否则有完整性不明为 unknown；仅全部已采根评论有结束证据时为 exhausted。只采部分一级评论时，即便这些评论的回复均 exhausted，也不能称整篇楼中楼采全。用户排除楼中楼时为 excluded。

交付前核对：

1. 文件可读，CSV 和 JSON records 的交付记录数一致（raw_pages 不参与该比较），所有记录都能追溯到本次笔记。
2. 评论 ID 去重、回复关系和未知值按上述规则处理；不把本地标识写成平台 ID。
3. 每篇均有状态；达到数量或页数上限、接口错误、回复展开受限都有对应原因。
4. 只有一级分页结束且每条根评论的楼中楼均有结束证据时，才能说“本次接口可访问的评论已采集完成”。即便如此，也不保证包含平台隐藏或已删除评论。

完成说明示例（以下数字仅用于说明格式，不得复制成真实结果）：

> 已整理2篇笔记：一级评论160条，楼中楼回复73条，共233条。第一篇达到本次100条一级评论上限；第二篇一级分页已结束。楼中楼中有尚未展开的回复，当前工具无法单独续取，因此本次为部分采集。文件：[评论明细]、[JSON]。
