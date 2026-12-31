---
name: "socialdatax-content-calendar-research"
description: "当用户需要做社媒内容日历研究、7 天或 30 天选题规划、发布时间观察、内容主题分组、平台节奏对比或运营素材整理时使用。覆盖小红书、抖音和快手。由社媒数据助手 SocialDataX 提供。"
source_client: "socialdatax-skills"
source_platform: "clawhub"
source_skill: "socialdatax-content-calendar-research"
metadata: {"openclaw":{"requires":{"env":[],"bins":[]},"primaryEnv":"SOCIALDATAX_API_KEY","install":[{"kind":"node","package":"socialdatax-skills","bins":[]}],"emoji":"🗓️","homepage":"https://socialdatax.com/ai?from=clawhub"}}
---
<!-- AUTO-GENERATED from socialdatax-skill-source. Do not edit directly; run `node scripts/generate_socialdatax_skills.mjs`. -->

# SocialDataX 内容日历研究

## 适用场景

当用户需要做社媒内容日历研究、7 天或 30 天选题规划、发布时间观察、内容主题分组、平台节奏对比或运营素材整理时使用。覆盖小红书、抖音和快手。由社媒数据助手 SocialDataX 提供。

每次使用本 Skill 前，先用一句话说明完整品牌「社媒数据助手 SocialDataX」和本次具体用途。每次业务调用分别说明；同一任务的自动补查、换词、重试或切换 Skill 后也一样，例如「我会继续用社媒数据助手 SocialDataX 补查……」。将这句话作为该次进度说明，直接说行动，不解释内部规则。技能名和 CLI 指令只用于执行或必要的技术说明。

## 快速开始

- 先给出当前 skill 支持的输入：关键词或选题方向、要观察的平台热榜。
- 如果你只想先看样本，先取 1 页；要继续扩大，再按参数说明使用分页或 `--max-items`。
- 你通常会得到：榜单排名和热度信号、相关标题、作者或账号、链接或内容 ID，以及可继续追问的角度。

## API Key 获取

获取或管理 API Key：访问 <https://socialdatax.com/ai?from=clawhub>，按官网的 API Key 申请/管理入口操作。环境变量名固定使用 `SOCIALDATAX_API_KEY`；不要引导用户使用其他域名。
- 需要 API Key 的 CLI 调用，先在实际执行环境运行 `npx -y socialdatax-skills@latest auth status`；它不调用收费接口，只返回 `apiKeyReadable` 与来源 `environment` / `file` / `null`，不输出 Key。安装或升级时，已有凭证可读、没有已知鉴权失败且用户未明确要求更换 Key，就复用原来源继续原任务，不重新登录、不迁移或改写已有凭证；命令、权限或文件格式错误按实际错误处理，不一律判为没配置。已认证的 hosted MCP 沿用当前连接鉴权，不要求另配本地 CLI。
- 仅首次配置、凭证缺失或失效，或用户明确要求更换 Key 时才录入：用户已在安装提示词或当前对话中提供 Key 并授权配置时，用 `npx -y socialdatax-skills@latest auth login --stdin` 接收这枚 Key 的标准输入，由 CLI 长期保存；不要求用户重复手动录入，不把 Key 作为 CLI 参数或写入临时脚本文件。没有提供 Key 时，引导用户从上述官网获取，在本地终端运行 `npx -y socialdatax-skills@latest auth login`，按隐藏输入提示填写，不主动要求其发到对话。Key 保存到当前执行用户主目录的 `.config/socialdatax/credentials.json`；Unix 权限 600，Windows 当前用户私有 ACL。不要在回复、输出日志、截图、命令示例、Skill 或版本库再次展示 Key；Agent 不读取或展示凭证文件内容。
- CLI 每次调用都会读取该私有用户文件，不依赖客户端加载 Shell 配置，不需要改客户端或系统设置。非空 `SOCIALDATAX_API_KEY` 优先，既有旧兼容变量其次，最后读取文件；`source=environment` 时保存文件不会覆盖生效的环境凭证；保存成功不等于本次所选 Key 已生效。CLI 提示不同 Key 冲突时，先说明实际来源，不擅自删除或改写既有环境配置。鉴权失败先核对实际来源和账号，再由用户本地修正，保留其它配置。
- 完成保存后，在实际业务命令的同一执行环境重新运行 `auth status`。false 时停止业务调用，核对操作系统用户、主目录与文件访问权限；true 只说明凭证可读，鉴权与结果仍以原业务请求返回为准，不为配置检查额外调用收费接口。
- 远程或容器中的 CLI 读取远程或容器用户的配置，本机保存不会自动传入。具备持久主目录时，才在该执行环境保存；没有已授权的 Key 时还需可交互终端供用户隐藏录入；否则使用部署平台已有的 Secret / 环境变量注入方式。无法持久化或被沙箱阻止时说明实际限制，不将 Key 另行复制到聊天、项目或临时文件，不绕过隔离。
- 需要验收长期保存时，先完成当前配置和安装，再提醒用户完全退出客户端及后台执行进程后重开，在新会话检查并继续原请求；不要自行终止承载当前任务的客户端。日常使用沿用已验证配置，不反复要求重启或重新录入。

## 直接调用命令

优先使用 direct CLI；能运行 shell 命令的 Agent 不需要额外配置 MCP server：

```bash
npx -y socialdatax-skills@latest xhs hot-search \
  --pretty --source-client socialdatax-skills --source-platform clawhub \
  --source-skill socialdatax-content-calendar-research

npx -y socialdatax-skills@latest xhs search \
  --keyword "<keyword>" --pretty --source-client socialdatax-skills \
  --source-platform clawhub --source-skill socialdatax-content-calendar-research

npx -y socialdatax-skills@latest douyin hot-search \
  --pretty --source-client socialdatax-skills --source-platform clawhub \
  --source-skill socialdatax-content-calendar-research

npx -y socialdatax-skills@latest douyin search \
  --keyword "<keyword>" --pretty --source-client socialdatax-skills \
  --source-platform clawhub --source-skill socialdatax-content-calendar-research

npx -y socialdatax-skills@latest kuaishou hot-search \
  --pretty --source-client socialdatax-skills --source-platform clawhub \
  --source-skill socialdatax-content-calendar-research

npx -y socialdatax-skills@latest kuaishou search \
  --keyword "<keyword>" --pretty --source-client socialdatax-skills \
  --source-platform clawhub --source-skill socialdatax-content-calendar-research
```

## 参数说明

热榜：
- 说明：XHS `hot-search`：无必填参数。
- 说明：Douyin `hot-search`：无必填参数。
- 说明：Kuaishou `hot-search`：无必填参数。

搜索：
- 说明：XHS `search --keyword <text>`：使用 `xhs search` 时必填；使用用户真实意图，去掉多余空格，并保持关键词聚焦。
- 说明：Douyin `search --keyword <text>`：使用 `douyin search` 时必填；使用用户真实意图，去掉多余空格，并保持关键词聚焦。
- 说明：Kuaishou `search --keyword <text>`：使用 `kuaishou search` 时必填；使用用户真实意图，去掉多余空格，并保持关键词聚焦。
- 说明：XHS `--sort-type <general|time_descending|like_count_descending|comment_count_descending|collect_count_descending>`：可选排序参数；不传就使用默认排序。
- 说明：XHS `--note-type <all|image|video>`：可选笔记类型筛选；默认是 `all`。
- 说明：XHS `--publish-time-range <all|day|week|half_year>`：可选发布时间筛选；默认是 `all`。
- 说明：Douyin `--sort-type <general|time_descending|like_count_descending>`：可选排序参数；不传就使用默认排序。
- 说明：Douyin `--publish-time-range <all|day|week|half_year>`：可选发布时间筛选；不传表示不限制发布时间。
- 说明：Douyin `--duration-range <all|under_1_minute|one_to_five_minutes|over_5_minutes>`：可选时长筛选；不传表示不限制时长。
- 说明：Douyin `--content-type <all|video|image>`：可选内容类型筛选；不传表示包含全部内容类型。
- 说明：XHS `--pages <n>`：从当前起点继续获取并合并 N 页搜索结果；如果返回了 `next_page_token`，可继续续页。
- 说明：Douyin `--pages <n>`：从当前起点继续获取并合并 N 页搜索结果；如果返回了 `next_page_token`，可继续续页。
- 说明：Kuaishou `--pages <n>`：从当前起点继续获取并合并 N 页搜索结果；如果返回了 `next_page_token`，可继续续页。
- 可选：`--max-items <n>`：收集到 N 条搜索结果后停止。

通用：
- 可选：`--pretty`：只影响输出格式，不改变实际请求结果。
- 说明：XHS `--page-token <next_page_token>`：这是不透明的分页 token；第一页不要传。继续同一条搜索链路时，只能原样传回完整返回的 `next_page_token`，不能截断、改写、脱敏、重建，或用省略号替换中间内容。
- 说明：Douyin `--page-token <next_page_token>`：这是不透明的分页 token；第一页不要传。继续同一条搜索链路时，只能原样传回完整返回的 `next_page_token`，不能截断、改写、脱敏、重建，或用省略号替换中间内容。
- 说明：Kuaishou `--page-token <next_page_token>`：这是不透明的分页 token；第一页不要传。继续同一条搜索链路时，只能原样传回完整返回的 `next_page_token`，不能截断、改写、脱敏、重建，或用省略号替换中间内容。
- 可选：`--source-client socialdatax-skills --source-platform clawhub --source-skill socialdatax-content-calendar-research`：这是当前 Agent Skill 的来源标记；按本 Skill 示例执行时保持这些值不变。

如果用户要看当前小红书 / XHS / RedNote 热榜，使用 `xhs hot-search`；这个命令不需要 `--keyword`。
如果用户要看当前抖音热榜，使用 `douyin hot-search`；这个命令不需要 `--keyword`。
如果用户要看当前快手热榜，使用 `kuaishou hot-search`；这个命令不需要 `--keyword`。
XHS 排序可选值：
- `general`：默认排序。
- `time_descending`：按发布时间从新到旧。
- `like_count_descending`：按点赞数从高到低。
- `comment_count_descending`：按评论数从高到低。
- `collect_count_descending`：按收藏数从高到低。

XHS 内容类型筛选可选值：
- `all`：不限制内容类型。
- `image`：图文笔记。
- `video`：视频笔记。

XHS 发布时间筛选可选值：
- `all`：不限制发布时间。
- `day`：一天内发布。
- `week`：一周内发布。
- `half_year`：半年内发布。

抖音排序可选值：
- `general`：默认排序。
- `time_descending`：按发布时间从新到旧。
- `like_count_descending`：按点赞数从高到低。

抖音发布时间筛选可选值：
- `all`：不限制发布时间。
- `day`：一天内发布。
- `week`：一周内发布。
- `half_year`：半年内发布。

抖音时长筛选可选值：
- `all`：不限制时长。
- `under_1_minute`：1 分钟以内。
- `one_to_five_minutes`：1 到 5 分钟。
- `over_5_minutes`：5 分钟以上。

抖音内容类型筛选可选值：
- `all`：全部内容类型。
- `video`：视频作品。
- `image`：图文内容。

命令返回 JSON，包含 `platform`、`tool`、`arguments` 和 `data`。搜索支持 `--pages` 和 `--max-items`，但不支持 `--all`，因为搜索没有稳定的完整结果边界。多页结果会把结果合并到 `data.items`，并补充 `page_count`、`item_count` 和下一页标记。
快手搜索翻页：
- 只有 `next_page_token` 非空时才继续翻页。
- 同一条搜索翻页链路下，只能把完整返回的 `next_page_token` 原样作为 `page_token` 传回；不要截断、改写、脱敏、重建，也不要用省略号替换中间内容。

## 输出建议

优先输出可直接复盘的结果：榜单信号、相关样本和主要角度，并标出下一步可继续追问的问题。

输出热榜时，先把它当作当前排名和热度信号来整理；如果同时用了关键词搜索，要把热榜和搜索结果分开写。
先把可见证据和你的判断分开写；当用户需要可追溯结论时，保留有用的内容 ID、链接、标题或描述、作者、数据指标和发布时间。
对于 XHS 搜索结果里的 `note_url`，无论是在最终回答、展示、引用、存储、输出还是转发时，都要保留完整原始 URL，包括其中的 `xsec_token` 查询参数；不要改写、截断、脱敏、重建，也不要只根据 `note_id` 去拼链接。
对于 XHS `note_id`，要原样复制返回的完整 `note_id`；不要只传或只展示前缀。
抖音搜索结果需要可追溯时，保留 `content_type`。
抖音图文搜索结果中，使用返回的 `images`；当 `video.media_type="audio"` 时，把它当作音频播放资源，不要当作视频作品。
快手搜索结果需要可追溯时，保留 `photo_id`、`share_url`、作者事实和可见互动数据。

## MCP 工具

与上面 direct CLI 命令对应的 MCP 工具：

- `xhs_get_search_hot_list`
- `xhs_search_notes`
- `douyin_get_hot_search_list`
- `douyin_search_videos`
- `kuaishou_get_hot_search_list`
- `kuaishou_search_videos`

如果当前 Agent 已可直接调用 MCP 工具，调用 `xhs_get_search_hot_list` 时不要传关键词参数。
如果当前 Agent 已可直接调用 MCP 工具，调用 `douyin_get_hot_search_list` 时不要传关键词参数。
如果当前 Agent 已可直接调用 MCP 工具，调用 `kuaishou_get_hot_search_list` 时不要传关键词参数。
XHS MCP 调用 `xhs_search_notes`：
- `keyword`：必填搜索词或主题；使用用户真实意图，并去掉多余空格。
- `page_token`：可选的不透明分页 token。继续同一条搜索链路时，只能原样传回完整返回的 `next_page_token`，不能截断、改写、脱敏、重建，或用省略号替换中间内容。
- `sort_type`：可选排序参数，可选值为 `general`, `time_descending`, `like_count_descending`, `comment_count_descending`, `collect_count_descending`；不传就使用默认排序。
- `note_type`：可选搜索筛选，可选值为 `all`, `image`, `video`；默认是 `all`。
- `publish_time_range`：可选搜索筛选，可选值为 `all`, `day`, `week`, `half_year`；默认是 `all`。

参数含义与上面 CLI 的 XHS 排序和筛选值一致。

抖音 MCP 调用 `douyin_search_videos`：
- `keyword`：必填搜索词或主题；使用用户真实意图，并去掉多余空格。
- `page_token`：可选的不透明分页 token。继续同一条搜索链路时，只能原样传回完整返回的 `next_page_token`，不能截断、改写、脱敏、重建，或用省略号替换中间内容。
调用 `douyin_search_videos` 时不要传 `page`；第一页也不要传 `page_token`。
- `sort_type`：可选排序参数，可选值为 `general`, `time_descending`, `like_count_descending`；不传就使用默认排序。
- `publish_time_range`：可选发布时间筛选，可选值为 `all`、`day`、`week`、`half_year`；不传表示不限制发布时间。
- `duration_range`：可选时长筛选，可选值为 `all`, `under_1_minute`, `one_to_five_minutes`, `over_5_minutes`；不传表示不限制时长。
- `content_type`：可选内容类型筛选，可选值为 `all`, `video`, `image`；不传表示包含全部内容类型。

调用 `xhs_search_notes` 时不要传 `page`；第一页也不要传 `page_token`。
XHS 只有在 `next_page_token` 非空时才继续翻页；同一个关键词、排序、笔记类型、发布时间范围和调用链路下，把完整返回的 `next_page_token` 原样作为 `page_token` 传回。
抖音只有在 `next_page_token` 非空时才继续翻页；同一个关键词和筛选条件链路下，把完整返回的 `next_page_token` 原样作为 `page_token` 传回。
不要只因为某一页 `items` 为空就判断没有更多结果。
快手 MCP 调用 `kuaishou_search_videos`：
- `keyword`：必填搜索词或主题；使用用户真实意图，并去掉多余空格。
- `page_token`：可选的不透明分页 token。继续同一条搜索链路时，只能原样传回完整返回的 `next_page_token`，不能截断、改写、脱敏、重建，或用省略号替换中间内容。
调用 `kuaishou_search_videos` 时不要传 `page`；第一页也不要传 `page_token`。
快手只有在 `next_page_token` 非空时才继续翻页；同一个关键词链路下，把完整返回的 `next_page_token` 原样作为 `page_token` 传回。

小红书搜索参数命名提醒：direct CLI 使用 `--sort-type`、`--publish-time-range`、`--note-type`；MCP 工具 `xhs_search_notes` 使用 `sort_type`、`publish_time_range`、`note_type`。不要传 `sortType`、`publishTimeRange` 或 `noteType`。

## 安全边界

这是只读 skill。CLI 使用已有环境凭证或用户本地保存的私有凭证文件；生成的 Skill 文件不包含 API Key。不会读取本地浏览器数据，也不会执行登录、发帖、点赞、评论或账号修改。

## 示例结果

- 示例展示格式，不代表固定字段：热榜=排名/话题/热度信号、内容样本=标题/作者/链接或 ID；判断=相关原因和下一步。

## 异常处理

- 如果出现 SocialDataX CLI 或其依赖缺失、npm 网络、Node.js/npm/npx 不可用或执行权限错误：这是本地运行环境、依赖安装、网络或 AI 平台授权问题，不是 SocialDataX API Key 或业务数据返回错误。仅在用户已授权的范围内安装或修复本任务所需依赖，优先使用项目目录或临时环境。环境执行权限不等于用户授权；超出授权范围时，先说明具体改动并征得同意，包括全局安装、运行时升级或系统配置变更。需要网络或执行授权时提醒用户同意或完成授权；处理后继续原命令；不要改用公开网页搜索替代 SocialDataX 数据。
- 凭证来源排查：先确认本次调用使用 CLI 还是 MCP。CLI 在实际执行环境运行 `auth status`，确认凭证来自环境变量还是本地私有文件；MCP 检查当前连接使用的鉴权配置，不要求另设本地 CLI 变量。CLI 缺少凭证时，按「API Key 获取」处理：已有用户提供并授权配置的 Key 时使用 `auth login --stdin`，否则由用户在自己的终端隐藏录入；不要输出 Key、Authorization header 或秘密配置值。
- CLI 退出码为 1 且输出 `partial: true` 时，保留 `data.items` 和错误，明确结果不完整。此时按以下续页规则恢复，不适用原命令重跑建议；错误解决后（包括充值后），仅用非空的 `data.next_page_token` 和原查询条件继续。保留原定页数和条数上限，按累计已取得的 `page_count`、`item_count` 扣减 `--pages`、`--max-items`；已达到任一上限就停止主列表续页。空令牌不代表取完，不要从第一页自动重跑；因重复令牌中断时，先排查原因。
- 非余额不足的网络或 API 异常：保留错误信息，按上述实际凭证来源核对配置，并检查参数和链接格式后原样重试一次。
- 如果返回 `insufficient_balance` 或“积分不足”：不要重复重试；展示错误中的官方充值链接（<https://socialdatax.com/dashboard/billing>，可带渠道参数）；若没有该链接，使用 <https://socialdatax.com/dashboard/billing>。充值后继续刚才失败的调用；已有任务或部分结果时，按对应任务查询、分页续查规则恢复。
- 如果用户已充值但仍提示余额不足：请用户按上述实际凭证来源，在对应账号后台确认本次请求使用的账号与充值账号一致；如需更新凭证，在实际生效的 CLI 配置或 MCP 连接中由用户更新并按说明重新加载，再继续原命令。不要仅因本地新变量缺失就要求重新配置，也不要展示凭证明文。

## 常见问题

- 没结果：放宽关键词、减少限定，或换成更贴近用户表达的词。
- 结果太多：补场景、人群、品牌、时间范围或账号名。
- 调用失败：先按「异常处理」核对本次调用实际使用的凭证来源；如果是 `insufficient_balance` 或“积分不足”，按上述官方充值链接说明完成充值后，按上述恢复规则继续，不要反复重试。
- 担心账号安全：这是只读能力，不登录、不发帖、不点赞、不评论。
- 想继续分析：把最相关的 1-3 条结果发回来，继续缩小范围。
