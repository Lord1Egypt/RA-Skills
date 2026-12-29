# 口语 → 命令

按顺序命中即停。没说的枚举用默认，不要自己加大 `--limit`。

| 用户说法 | 命令 |
| --- | --- |
| 热搜、热榜、今天什么火、实时热搜 | `hot-cli.js` |
| 文娱 / 娱乐热搜 | `hot-cli.js --category fun` |
| 社会热搜 | `--category social` |
| 体育热搜 | `--category sportnav` |
| 生活热搜 | `--category lifenav` |
| ACG / 动漫 / 游戏热搜 | `--category gamenav` |
| 科技热搜 | `--category technologynav` |
| 搜微博、综合、随便看看 | `search-cli.js --search-type 1` |
| 最新、实时、刚刚发的 | `--search-type 2` |
| 搜用户、搜账号、找博主 | `--search-type 3` |
| 搜视频 | `--search-type 4` |
| 热门微博 | `--search-type 5` |
| 搜话题 | `--search-type 6` |
| 搜超话 | `--search-type 7` |
| 这个博主发了什么、主页微博、博主资料、粉丝数 | `post-cli.js` |
| 只要博主资料不要列表 | `post-cli.js --limit 0` |
| 这条微博的评论、留言、按热度 | `comment-cli.js --sort 0` |
| 评论按时间、最新评论 | `--sort 1` |

没给关键词就追问，不要替用户填词。要拉博主微博但没有 UID/主页就追问。没给正文链接就追问评论，不要拿搜索结果里的第一条自动去拉评论，除非用户明确说「用刚才那条」。

意图顺序：

```
1. 热榜/热搜/今天什么火 → hot-cli
2. 评论/留言 + 有正文链接 → comment-cli
3. 评论但没有链接 → 先追问链接
4. 博主主页 / TA 发了什么 / 粉丝数 + 有 UID 或主页 → post-cli
5. 要拉博主微博但没有 UID/主页 → 先追问
6. 有关键词且无以上信号 → search-cli（没说类型就用综合 1）
7. 都不明确 → 先追问（ask.md）
```

消歧：正文 `detail` / `status` / `uid/mid` → comment。数字 UID、`/u/{uid}`、`weibo.com/{uid}` → post。花名主页不支持。按关键词找人仍是 search `--search-type 3`。

## English

Hot → `hot-cli`; comment + status URL → `comment-cli`; UID/profile → `post-cli`; keyword → `search-cli` (default type 1). Do not invent keywords or URLs.
