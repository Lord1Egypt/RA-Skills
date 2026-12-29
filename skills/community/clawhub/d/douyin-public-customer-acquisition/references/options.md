# 抖音关键词搜索 (Douyin Search & Analytics) 完整选项参数说明

## 🔎 抖音关键词搜索

| 参数         | 缩写 | 作用         | 可选值                                                 | 必填 | 默认值 |
| :----------- | :--: | :----------- | :----------------------------------------------------- | :--- | :----: |
| `--keyword`  | `-k` | 搜索关键词   | 2-50 位长度的字符或单词                                | 是   |        |
| `--sort`     | `-s` | 排序方式     | 0 = 综合排序 / 1 = 最多点赞 / 2 = 最新发布             | 否   |   0    |
| `--time`     | `-t` | 时间范围     | 0 = 全部 / 1 = 一天内 / 7 = 七天内 / 180 = 半年内      | 否   |   0    |
| `--duration` | `-d` | 视频时长     | 0 = 不限 / 1 = 1分钟以下 / 2 = 1-5分钟 / 3 = 5分钟以上 | 否   |   0    |
| `--content`  | `-c` | 内容类型     | 0 = 不限 / 1 = 视频 / 2 = 图文                         | 否   |   0    |
| `--limit`    | `-l` | 获取数量     | 1-10000 条（**包月 Token 实际最多 30**）               | 否   |   10   |
| `--id`       |      | 续查任务 uuid | 36 位 uuid；可单独出现，不可与业务参数混用             | 否   |        |
| `--help`     | `-h` | 显示帮助信息 |                                                        | 否   |        |

```bash
# **基础语法**
node scripts/douyin/search-cli.js --keyword <关键词> --sort <排序方式> --time <时间范围> --duration <视频时长> --content <内容类型> --limit <获取数量>

# **使用示例**

# 搜索"AI 教程"的抖音内容
node scripts/douyin/search-cli.js --keyword "AI 教程"

# 搜索 AI 获取最多点赞的抖音内容
node scripts/douyin/search-cli.js --keyword "AI" --sort 1

# 搜索近7天"AI 模型"的抖音内容
node scripts/douyin/search-cli.js --keyword "AI 模型" --time 7

# 搜索"AI 教程"视频时长在5分钟以上的抖音内容
node scripts/douyin/search-cli.js --keyword "AI 教程" --duration 3

# 搜索半年内最新20条"AI 教程"的抖音内容
node scripts/douyin/search-cli.js --keyword "AI 教程" --sort 2 --time 180 --limit 20
```

> **套餐双上限**：技能硬上限 10000（按量）。包月 Token 超限返回 `PLAN_LIMIT`：视频搜索/作品 ≤30，用户搜索 ≤20，评论 ≤50。详情与热榜无条数上限（热榜按次计费）。

## 👤 抖音用户搜索

按关键词搜用户/达人/账号。搜视频/图文请用上方关键词搜索；已有主页链接请用博主作品命令。可用 `--fans` / `--type` 筛选粉丝量与认证类型。

| 参数         | 缩写 | 作用         | 可选值                                   | 必填 | 默认值 |
| :----------- | :--: | :----------- | :--------------------------------------- | :--- | :----: |
| `--keyword`  | `-k` | 用户搜索关键词 | 2-50 位长度的字符或单词                | 是   |        |
| `--fans`     |      | 粉丝量筛选   | 0 不限；1=1000以下；2=1000-1w；3=1w-10w；4=10w-100w；5=100w以上 | 否   |    0   |
| `--type`     |      | 认证类型筛选 | 0 不限；1 普通用户；2 企业认证；3 个人认证 | 否   |    0   |
| `--limit`    | `-l` | 获取数量     | 1-10000 条（**包月 Token 实际最多 20**） | 否   |   10   |
| `--help`     | `-h` | 显示帮助信息 |                                          | 否   |        |

```bash
# **基础语法**
node scripts/douyin/user-search-cli.js --keyword <关键词> --limit <获取数量>

# **使用示例**

# 按关键词找 AI 相关账号
node scripts/douyin/user-search-cli.js --keyword "AI"

# 找美妆达人，取 20 条
node scripts/douyin/user-search-cli.js --keyword "美妆达人" --limit 20

# 1w-10w 粉丝 + 企业认证
node scripts/douyin/user-search-cli.js --keyword "AI" --fans 3 --type 2 --limit 10
```

成功时 `results` 为用户数组。常见字段：`sec_uid`、`uid`、`unique_id`（抖音号）、`nickname`、`avatar`、`fans`、`like`、`publish_cnt`、`gender`、`verification_type`、`enterprise_verify_reason`、`custom_verify`、`live_status`（`1`=开播中）、`room_id`；有 `sec_uid` 时含 `author_url`。空串与数字 `0` 可能省略。可用 `author_url` / `sec_uid` 衔接 `post-cli.js`。字段详表见 [user_search_cli_resp.schema.json](../assets/user_search_cli_resp.schema.json)。

## 🦸 抖音博主作品获取

| 参数      | 缩写 | 作用                     | 可选值     | 必填 | 默认值 |
| :-------- | :--: | :----------------------- | :--------- | :--- | :----: |
| `--url`   | `-u` | 抖音博主主页URL或sec_uid |            | 是   |        |
| `--limit` | `-l` | 获取作品数量             | 0-10000 条（**包月最多 30**；0 = 只要博主互动数据） | 否   |   10   |
| `--help`  | `-h` | 显示帮助信息             |            | 否   |        |

> **💡"抖音博主主页URL"说明**
>
> - PC端 ( 格式：<https://www.douyin.com/user/MS4wLjABxxx> )
> - 移动端 ( 格式：<https://v.douyin.com/xxx> )
> - 技能关键词搜索返回的 `author_sec_uid`，或用户搜索返回的 `sec_uid` / `author_url`

```bash
# **基础语法**
node scripts/douyin/post-cli.js --url "https://www.douyin.com/user/MS4wLjABxxx"

# **使用示例**

# 获取抖音博主 MS4wLjABxxx 已发布的20条作品
node scripts/douyin/post-cli.js --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 20

# 获取抖音博主 MS4wLjABxxx 的互动数据（关注数、粉丝数、总获赞数）等信息。
node scripts/douyin/post-cli.js -u "https://www.douyin.com/user/MS4wLjABxxx" -l 0
```

## 💬 抖音作品评论数据

| 参数      | 缩写 | 作用                          | 可选值     | 必填 | 默认值 |
| :-------- | :--: | :---------------------------- | :--------- | :--- | :----: |
| `--url`   | `-u` | 抖音视频(或图文)URL或aweme_id |            | 是   |        |
| `--limit` | `-l` | 获取评论数量                  | 1-10000 条（**包月最多 50**） | 否   |   10   |
| `--help`  | `-h` | 显示帮助信息                  |            | 否   |        |

> **💡 评论链接说明**
>
> - 视频 ( 格式：<https://www.douyin.com/video/xxx> )
> - 图文 ( 格式：<https://www.douyin.com/note/xxx> )
> - 短链 ( 格式：<https://v.douyin.com/xxx> )
> - 纯数字 aweme_id

```bash
# **基础语法**
node scripts/douyin/comment-cli.js --url "https://www.douyin.com/video/xxx"

# **使用示例**

# 获取视频 xxx 的40条评论
node scripts/douyin/comment-cli.js --url "https://www.douyin.com/video/xxx" --limit 40
```

## 📄 抖音作品详情

一条视频或图文的文案、互动、作者和播放地址。不取评论，也不取博主作品列表。

| 参数     | 缩写 | 作用                          | 可选值 | 必填 | 默认值 |
| :------- | :--: | :---------------------------- | :----- | :--- | :----: |
| `--url`  | `-u` | 抖音视频(或图文)URL或aweme_id |        | 是   |        |
| `--help` | `-h` | 显示帮助信息                  |        | 否   |        |

> **💡 详情链接说明**
>
> - 视频 ( 格式：<https://www.douyin.com/video/xxx> )
> - 图文 ( 格式：<https://www.douyin.com/note/xxx> )
> - 短链 ( 格式：<https://v.douyin.com/xxx> )
> - iesdouyin 分享链（`/share/video/`、`/share/note/`）
> - 纯数字 aweme_id

```bash
# **基础语法**
node scripts/douyin/detail-cli.js --url "https://www.douyin.com/video/xxx"

# **使用示例**

# 获取视频 xxx 的详情
node scripts/douyin/detail-cli.js --url "https://www.douyin.com/video/xxx"
```

## 📡 抖音热榜

按类目取实时热榜。省略 `--category` 为 `default`（热点榜）。显式非法类目直接失败。

| 参数 | 缩写 | 作用 | 可选值 | 必填 | 默认值 |
| :-------- | :--: | :------- | :----------------------------------------------- | :--- | :----: |
| `--category` | `-c` | 热榜类目 | `default` 热点；`seeding` 种草；`fun` 娱乐；`social` 社会；`challenge` 挑战 | 否 | default |
| `--help` | `-h` | 显示帮助 | | 否 | |

```bash
# 默认热点榜
node scripts/douyin/hot-cli.js

# 娱乐榜
node scripts/douyin/hot-cli.js --category fun

# 种草榜
node scripts/douyin/hot-cli.js --category seeding
```

成功时 `results` 为数组；字段见 [hot_cli_resp.schema.json](../assets/hot_cli_resp.schema.json)。入参见 [hot_cli_req.schema.json](../assets/hot_cli_req.schema.json)。

## 六个命令共用

| 参数 | 作用 | 说明 |
| --- | --- | --- |
| `--id` | 续查已创建任务 | 36 位 uuid。可单独出现；与 keyword/url/category 等业务参数混用 → `INVALID_ARGS` |
| `--max-wait` | 本次命令最长等待 | 10–900 秒，默认 120。从命令开始计时，到时仍未完成返回 `TIMEOUT` 与 `request.id`。首次创建请求最多占 20 秒；设为 10–19 秒且网络卡住时，总耗时可能到约 20 秒。轮询间隔 2、4、8 秒，之后每 10 秒一次。可与 `--id` 同用 |
| `--save` | 落盘完整结果 | 成功和空结果都会写入。也可设 `GUAIKEI_ENABLE_LOG=1`。环境变量为 `1` 时，`--save=false` 仍会落盘 |
| `--dry-run` | 只校验格式 | 不创建任务、不耗额度。`--id` 时只校验 uuid |
| `--json-args` | 一次传入 JSON | 与其它 flag 互斥；续查用 `{"id":"<uuid>"}` |
| `--version` / `--doctor` / `--help` | 版本 / 自检 / 帮助 | 不创建任务。`--version` 与 `--doctor` 只能单独使用，与其它参数混用 → `INVALID_ARGS`。`--doctor` 的 HTTPS 项探测对应查询接口，HTTP 2xx/3xx 才通过；TOKEN 项只校验格式 |
| `--` | 结束选项 | 其后只接受位置参数。负号关键词写成 `--keyword=-AI`，或把选项放在 `--` 之前，例如 `--dry-run -- -AI` |
