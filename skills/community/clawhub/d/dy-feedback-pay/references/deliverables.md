# 交付模板

原始 `results` 是 JSON。向用户交付时，按目标选一种模板整理，不要整份粘贴。数字与链接必须来自本次结果；没有的字段写「—」，不要编造。数据为接口当次快照，时效性以接口为准。

## 1. 选题清单（综合搜索）

适用：找爆款、近期内容、选题灵感。

| 选题标题 / 文案摘要 | 作者 | 点赞 | 评论 | 收藏 | 发布时间 | 链接 |
| --- | --- | --- | --- | --- | --- | --- |
| `desc` 或 `caption` 截短 | `author_nickname` | `digg_count` | `comment_count` | `collect_count` | 由 `create_time` 换算 | `share_url` 或 `url` |

交付时加 2–3 句：哪类标题互动高、可跟的角度、应避开的同质化。一次搜索最多 30 条，按点赞或最新排序后再填表。

## 2. 竞品对比表（用户搜索 + 可选作品）

适用：找对标账号、拆竞品。

**账号层（用户搜索）：**

| 昵称 | 粉丝 | 获赞 | 作品数 | 主页 |
| --- | --- | --- | --- | --- |
| `nickname` | `follower_count` | `total_favorited` | `aweme_count` | `https://www.douyin.com/user/{sec_uid}` |

**内容层（再付一次作品命令，可选）：** 对每个账号取最近若干条，补「近期代表作标题 / 点赞 / 链接」。搜 10 个账号再查 1 个账号的作品 = 0.40 元；每个额外账号的作品列表再加 0.20 元。

交付时加对比结论：谁粉丝高、谁互动密、谁更新勤，以及可对标的 1–2 个点。

## 3. 评论痛点摘要（评论）

适用：舆情、需求挖掘、获客线索。

1. 先列 5–10 条高频原话（`text`），附点赞 `digg_count` 与时间。
2. 再归类成表格：

| 痛点 / 诉求类别 | 出现次数（约） | 代表原话 | 可跟进动作 |
| --- | --- | --- | --- |
| 价格 / 效果 / 教程难度等 | 从本批评论归纳 | 摘 1 句原文 | 内容选题或私域话术方向 |

不要把评论者当成可私信名单；没有公开联系方式就不要编造。一条作品的评论最多 50 条；搜作品再拉评论 = 0.40 元。

## English notes

Three deliverable shapes over raw JSON: (1) topic shortlist from search, (2) competitor table from user search ± posts, (3) comment pain-point summary. Quote only returned fields. Say snapshot freshness follows the API. Multi-step = multiple CNY 0.20 payments; state the total first.
