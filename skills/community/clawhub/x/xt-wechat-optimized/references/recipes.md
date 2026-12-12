# 微信数据助手任务链路

已连接后按目标选择最短链路。下表中的缩写是 [命令说明](mcp-tools.md) 对应完整命令，不是额外工具。用户已给 ID／链接时优先直接查询，不先搜关键词探测连接。

| 目标 | 链路 | 关键条件 |
| --- | --- | --- |
| 文章拆解 | article_detail → 用户需要时 article_stats／article_comments | 依据真实正文分析结构、观点与配图；缺正文不编内容 |
| 公众号对标 | account_profile／account_articles → 缺字段时 article_detail | 已有资料足够时不重复补查；按相同范围比较文章样本 |
| 留言需求洞察 | article_comments → 有真实父标识才 comment_replies | 区分文章级 comment_id 与评论级 content_id，不把回复数当完整回复 |
| 视频号选题 | search_channels_videos(keyword) | 只分析真实标题、来源名称和可用字段，未观看不编镜头和口播 |
| 视频号主页作品 | 真实 username → get_channels_user_videos | 缺少内部 username 则询问，不用昵称／docID／公众号标识代替 |

分析只依据实际返回内容。比较账号时对齐查询时间与样本范围；没有历史数据不计算增长。评论主题和意向标为样本判断，附匿名证据，不把用户反馈包装成真实客户身份或已完成触达。

用户未指定数量时取一个结果页，补查只覆盖所需样本。需要文件／外部表格或定时监测时先确认宿主真实能力与用户目标；本包不自带这些写入或调度功能。缺字段、部分成功和失败按 [输出与异常](output-and-errors.md) 报告，不补造结果。

## 公众号主请求与备用衔接

1. 常规目标使用 get_wechat_mp_*；先判定额度、鉴权、权限、限流等停止原因。明确额度不足时发送 [技能入口](../SKILL.md) 中含小题官网充值链接的提示，不进入备用调用。
2. 只有可恢复业务失败或任务关键字段缺失，才按 [命令说明](mcp-tools.md)「公众号备用策略」切换同功能 get_wechat_* 一次，按白名单构造参数；这是备用调用，不叠加主接口普通重试。
3. 备用成功就用真实结果继续，标明实际命令与完整性；仍失败就报告已完成与未完成部分。分页上下文不跨命令族盲目迁移，已取得样本按真实 ID 去重。
4. 用户只要极简文章内容／轻量评论时，可直接选择 get_mp_article_detail／get_mp_article_comments，参数是 articleUrl。它们不是默认第三层重试，也不承担统计、账号或回复查询。

## 视频号搜索结果提取示例

以下 Python 风格示例的输入 business 是从本次 MCP structuredContent／文本 JSON 中解析出的业务对象；不是工具结果文件。先区分 MCP isError 与业务失败，再调用示例。成功列表常见的路径为 business["data"]["data"][].subBoxes[].items[]，不能少解或多解一层。

```python
import re
from html import unescape

def as_list(value):
    return value if isinstance(value, list) else []

def plain_title(value):
    if value is None:
        return None
    # 仅去掉已观测的 em 高亮标签，按文本展示，不执行 HTML。
    return unescape(re.sub(r"</?em\b[^>]*>", "", str(value), flags=re.I))

def extract_channels(business):
    if business.get("success") is not True or business.get("code") != 200:
        raise ValueError("业务失败，交给输出与异常规则处理")
    payload = business.get("data")
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("搜索结果层级不符合预期，不能当作零条作品")

    rows, seen = [], set()
    for group in payload["data"]:
        if not isinstance(group, dict):
            continue
        for box in as_list(group.get("subBoxes")):
            if not isinstance(box, dict):
                continue
            for item in as_list(box.get("items")):
                if not isinstance(item, dict):
                    continue
                # 示例只抽取具有真实作品标识的卡片，其他卡片单独核对。
                key = item.get("exportId") or item.get("docID")
                if not key or key in seen:
                    continue
                seen.add(key)
                source = item.get("source")
                source = source if isinstance(source, dict) else {}
                rows.append({
                    "doc_id": item.get("docID"),
                    "export_id": item.get("exportId"),
                    "title": plain_title(item.get("title")),
                    "source_name": source.get("title"),
                    "cover_url": item.get("image"),
                    "video_url": item.get("videoUrl"),
                    "duration_raw": item.get("duration"),
                    "like_count_raw": item.get("likeNum"),
                    "published_at_raw": item.get("pubTime"),
                })
    return rows
```

docID／exportId 仅原样保留，不互转、不当 username。source_name 只是展示名称；video_url 是媒体地址，不是已验证的作品分享链接。时长、点赞和时间保持原始值，缺失字段保留 None，不能补 0 或编造分享 URL。根据当前实际结构调整解析器；不能把结构不匹配悄悄吞掉并报告“没有结果”。

