# 📱 微博数据助手


返回为接口当次快照，时效性以接口为准。不采集私信、手机号、微信号等非公开联系方式。安全与隐私见 [SECURITY.md](SECURITY.md)。
微博公开数据只读技能。热搜、关键词搜索、博主主页微博与资料、单条微博评论。零第三方依赖，Node.js >= 16.14。当前版本 `2.0.0`。

Agent 入口是 [SKILL.md](SKILL.md)。本文件给直接跑命令的人。

## 🔑 环境

```bat
set GUAIKEI_API_TOKEN=你的TOKEN
```

TOKEN 为 16-256 位字母、数字、下划线或连字符。请求发往 `https://www.guaikei.com`，请求头 `TOKEN`。

## ⚡ 命令

| 脚本 | 作用 | 必填 |
| --- | --- | --- |
| `scripts/weibo/hot-cli.js` | 热搜榜 | 无，默认 `realtimehot`；续查 `--id` |
| `scripts/weibo/search-cli.js` | 关键词搜索 | `--keyword`；续查 `--id` |
| `scripts/weibo/post-cli.js` | 博主主页资料 / 已发微博 | `--url`（UID 或主页）；续查 `--id` |
| `scripts/weibo/comment-cli.js` | 一条微博的评论 | `--url`（正文链接、`t.cn` 或数字 mid）；续查 `--id` |

```bat
node scripts\weibo\hot-cli.js --category social
node scripts\weibo\search-cli.js --keyword "AI 教程" --search-type 1 --limit 10
node scripts\weibo\post-cli.js --url 6105713761 --limit 20
node scripts\weibo\comment-cli.js --url "https://weibo.com/detail/123" --sort 0 --limit 20
node scripts\weibo\comment-cli.js --url 5369045752217697
node scripts\weibo\search-cli.js --id 123e4567-e89b-42d3-a456-426614174000
```

也可 `npm run hot` / `npm run search` / `npm run post` / `npm run comment`，参数接在 `--` 后面。

stdout 是 JSON 信封，日志在 stderr。加 `--save` 或 `GUAIKEI_ENABLE_LOG=1` 才把成功或空结果（`status=empty`）的完整信封写到系统临时目录 `weibo-guaikei/logs/`。

## 📋 参数

热搜 `--category`：`realtimehot` 实时、`fun` 文娱、`social` 社会、`sportnav` 体育、`lifenav` 生活、`gamenav` ACG、`technologynav` 科技。

搜索 `--search-type`：`1` 综合、`2` 实时、`3` 用户、`4` 视频、`5` 热门、`6` 话题、`7` 超话。关键词 1-50 字，不能是链接。以 `-` 开头时写成 `--keyword=-AI`，或 `node scripts/weibo/search-cli.js --dry-run -- -AI`。`--` 表示后面全是位置参数，不能再跟 `--dry-run` / `--save` 等选项。

博主微博 `--url`：纯数字 UID（≥5 位），或 `weibo.com/u/{uid}` / `m.weibo.cn/u/{uid}` / `weibo.com/{uid}`。`--limit` 默认 10，范围 0-10000；`0` 只要博主资料。

评论 `--sort`：`0` 按热度、`1` 按时间。入参可以是数字 mid、`https://t.cn/*`，或用户端文档列出的正文链接。

`--limit` 默认 10；搜索/评论 1-10000，博主微博 0-10000。包月搜索与博主微博最多 30、评论最多 50。非法枚举直接失败，不会改成默认值再请求。

`--id`：36 位任务 uuid，可单独出现，不可与业务参数混用。Create 成功后信封带回 `request.id`。查询只带这个 id。续查返回的 `request` 只有 `command` 和 `id`。

`--max-wait`：本次命令最长等待秒数，10–900，默认 120。四条命令都支持，可与 `--id` 同用。创建请求最多占 20 秒，设为 10–19 秒时总耗时仍可能到约 20 秒。

## 💰 计费路径

热搜 `weibo/hot`（按次）。搜索 `weibo/search`（每 10 条一页）。博主微博 `weibo/post`（每 10 条一页）。评论 `weibo/comment`（每 20 条一页）。成功或空结果的信封里可能有 `cost`。

一次只跑一条命令，跑完等进程自己退出。单次命令默认最多等 120 秒，可用 `--max-wait` 调整，到时返回 `TIMEOUT` 与任务 id。默认条数任务的后端开放窗约 4 分钟。`TIMEOUT` / `NETWORK_ERROR` 或 `TASK_FAILED` 时用信封 `request.id` 执行 `--id` 续查。**进程未退出前不要重复发起同一条命令**。

发布前跑 `npm run check`；无 TOKEN 时可先 `--dry-run`；样例见 `examples/`。
