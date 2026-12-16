# MCP 工具说明


## 搜索参数

通过 `collect_domestic` 的 `search_dy_videos` 命令调用，搜索字段放入 `request`。

| 字段 | 类型与取值 |
| --- | --- |
| keyword | 必填字符串，搜索词 |
| page | 可选数字，从1开始；第2页起必须传searchId |
| searchId | 可选字符串或null；首次不传，续页用上一页真实返回值 |
| sortType | 综合、最多点赞、点赞最多、最新 |
| publishTime | 不限、最近24小时、24小时内、最近7天、一周内、最近6个月、半年内 |
| duration | 不限、1分钟以内、1分钟以下、1-5分钟、1到5分钟、5分钟以上、超过5分钟 |

首次请求：

```json
{"command": "search_dy_videos", "request": {"keyword": "家用咖啡机", "page": 1, "sortType": "最多点赞", "publishTime": "最近7天", "duration": "1分钟以内"}}
```

没有 count、pageSize、timeout、最小点赞、精确日期或评论筛选参数，不添加猜测字段。近30天等自定义日期只能在覆盖该范围的样本中本地过滤，不能假称接口直接支持。

## 返回解析

优先使用 structuredContent，否则解析文本JSON；不要同时合并这两份表示相同结果的内容，也不要推断工具自动生成了本地JSON文件。

1. 先检查 MCP `isError`，再检查业务 `success=true`、`code=200`；若存在 `data.status_code`，本次成功值为0。任何层明确失败都不能当搜索成功。
2. 本次视频对象路径是 `data.business_data[].data.aweme_info`。列表混有 `douyin.doctype_related_search` 等非视频卡片；没有有效作品对象的卡片不计入视频数。也不要把作者嵌套字段或推荐视频递归搜出来混入本页结果。
3. 视频ID是对象的 `aweme_id` 字符串，不是字段名固定为 `videoId`。`videoId` 是详情工具入参；两者需明确映射。
4. `business_config.card_count` 是卡片数量，不是全部匹配视频数；`data.consumed`（如有）是用量信息，不是互动指标。
5. 若未来返回结构发生变化，仅映射实际可辨认且语义相同的字段；不套用虚构的 videos、videoList、task_id 或样例数据。

## 分页与停止

实际返回的分页字段：

| 路径 | 用途 |
| --- | --- |
| `data.business_config.has_more` | 是否有更多，0/false表示结束；字段缺失不等于结束 |
| `data.business_config.next_page.search_id` | 下一次调用的 `request.searchId` |
| `data.business_config.next_page.cursor` | 原样留作诊断，不是当前工具支持的入参 |

仅在 has_more允许继续且未达到用户范围时续页：

```json
{"command": "search_dy_videos", "request": {"keyword": "家用咖啡机", "page": 2, "searchId": "<上一页business_config.next_page.search_id>", "sortType": "综合", "publishTime": "不限", "duration": "不限"}}
```

此示例对应上一页同样使用综合、时间与时长不限的搜索。实际续页必须沿用上一页所有搜索条件，不照搬示例改变筛选。首次不传searchId；`page`加1，不使用cursor作为page，也不自行添加cursor参数。

缺少next_page.search_id时，只有其他真实返回字段明确具有同一搜索会话标识语义才考虑兼容；不能将普通request_id、impr_id或随机字符串代替。无法确认就停止并报告。has_more缺失也先核对，不无限猜测页数。

不同页返回同一个searchId可以是正常续页，不能仅因searchId未改变就判重复。要比较视频ID集合：部分重叠时保留新视频继续；全页没有新ID时停止并标“重复结果”，不宣称已采全。

has_more=0即使仍有next_page对象也应停止。成功空页、无有效视频卡片或接口错误时保存进度、报告原因，不等同关键词不存在。达到目标时说明本次读取页数和未继续部分；跨页去重后不足目标才考虑在约定范围内继续。

临时超时／服务错误最多原参数重试一次；认证或计费错误按主文专门提醒处理。重试同一页不累计计数，也不更换筛选条件绕过失败。恢复时保存关键词、筛选、下一页及searchId、已见视频ID；会话失效须明确重新搜索并去重，不能假称从原位置无缝续采。

## 按需查询详情

工具 `get_dy_video_detail`：

```json
{"command": "get_dy_video_detail", "request": {"videoId": "<搜索结果aweme_id>"}}
```

不接受作品URL、用户ID或浮点化后的ID。实测详情对象在 `data.aweme_detail`，检查其aweme_id与请求一致。错误时保留搜索结果并标详情补查失败；不要把失败补查覆盖掉已有有效字段。

详情可补充实际返回内容，但不保证每个字段可用；同一次实测搜索与详情的play_count均为0。不要为“刷出非零播放”重复请求。
