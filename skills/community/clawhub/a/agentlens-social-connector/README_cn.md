# AgentLens Social Connector

> 版本：0.1.4 · 更新日期：2026-12-10

[English](README.md) | 简体中文

AgentLens Social Connector 是 AgentLens 官方技能。它通过 AgentLens API 获取公开社交媒体帖子的内容，让你的 AI 助手进行总结、分析；宿主具备相应能力时，还能理解图片和视频，并在你要求保存、且目标可用时整理成知识库笔记。

把 TikTok、Instagram、X/Twitter、Reddit、YouTube、LinkedIn、Threads、Facebook、Pinterest、Bluesky、Snapchat、Lemon8、小红书、抖音、Bilibili、微博、微信公众号文章等受支持的公开链接交给助手即可。获取、理解和保存是不同步骤；读取链接不代表同意保存。

## 为什么需要这个技能

AI 擅长分析已获取的内容，但社交平台的登录墙、网页结构变化、反自动化机制和图文视频混排，会让内容获取变得困难。AgentLens 提供统一接口：

- 覆盖下方列出的 20 多个社交平台。
- 无需用户的社交平台账号登录信息或 Cookie。
- 返回可用的正文、说明文字、元数据、图片和视频等媒体链接，以及字幕。
- 面向 AI 助手的工作流，而不只是一次接口调用。

本技能在接口之外补齐解释内容、按需理解媒体，以及在宿主支持时保存到指定知识库的流程。

## 平台范围

- **短视频与视频**：TikTok、YouTube、抖音、Bilibili、快手、西瓜视频、微信视频号。
- **社交网络与创作者帖子**：Instagram、X/Twitter、Facebook、Threads、LinkedIn、Bluesky、Snapchat、Pinterest、Lemon8、小红书、微博、微信公众号。
- **社区与讨论**：Reddit、知乎。
- **直播平台上的片段**：Twitch、Kick。

覆盖情况取决于内容是否公开、链接类型及平台限制。本技能获取单条公开帖子或内容，不提供创作者主页、私有或登录后内容、评论、完整时间线、X/Reddit 讨论串的读取。Twitch 和 Kick 在这里支持的是 clips，不是直播。参见[支持的平台](https://agentlensapi.io/supported-platforms?utm_source=clawhub&utm_content=social_connector_skill)；API 的其他能力不自动等于本技能的能力。

## 可以怎么说

```text
帮我总结这条微博，不要保存。
这条 X 推文讲了什么？
总结一下这个 YouTube 视频页面。
看看这条 Instagram 帖子的图片，总结产品细节。
把这条 Reddit 帖子的总结保存到我的知识库。
提取这条小红书的要点。
用 AgentLens 读取这条 Instagram 帖子。
```

助手应识别社交链接，加载本技能和当前任务所需的参考文档，获取经授权的 `AGENT_LENS_API_KEY`，按文档规定的接口请求，整理返回字段，再按你的要求及宿主能力进行总结、媒体理解或保存。

请求前检查要求使用文档中的准确接口，不猜测域名；未经你明确同意，不把其他来源当成原链接的替代。

## 安装

打开 [ClawHub 上的 AgentLens Social Connector](https://clawhub.ai/inkad-code/skills/agentlens-social-connector)，核对已发布版本和安全信息，再使用 **Install in OpenClaw**。页面也提供以下命令，适用于具备对应 OpenClaw 安装器的宿主：

```sh
openclaw skills install @inkad-code/agentlens-social-connector
```

其他支持本地技能包的 AI 工具，可通过自身支持的安装方式安装所提供的 ClawHub ZIP。解压后的目录应为 `agentlens-social-connector/`，`SKILL.md` 直接位于其中，不要多套一层目录。安装需要你的批准；不要假定所有宿主都支持 OpenClaw 命令。安装后核对实际版本：线上入口安装的是当前已发布版，不是尚未发布的本地候选包。

安装不代表每个宿主都能自动识别所有社交链接。宿主选中并加载本技能后才会执行这里的流程；若未自动触发，可以说：“用 AgentLens Social Connector 读取这条链接。”

## 更新

本包版本为 `0.1.4`。只有你要求检查更新时，助手才可将已安装版本与 [ClawHub 页面](https://clawhub.ai/inkad-code/skills/agentlens-social-connector)对比。不会周期检查、写入更新状态或自行修改文件。安装和升级属于独立操作，需经你批准并使用宿主支持的安装器。

## API Key

在 [AgentLens 官网](https://agentlensapi.io/?utm_source=clawhub&utm_content=social_connector_skill)创建账号并获取 API Key。

通过 AI 工具受保护的密钥设置，以 `AGENT_LENS_API_KEY` 提供。不要把 Key 粘贴到普通聊天、技能包、共享文档或代码仓库。如果没有受保护的入口，先确认宿主支持的密钥配置方式，不要通过会记录日志的命令传递。

技能也兼容以下旧配置路径：

```text
~/.agentlens/config.json
```

旧配置只能由用户批准的不回显宿主注入机制或进程内客户端消费。即使批准准确路径，也不能用通用文件读取工具把配置正文带进模型上下文。没有安全客户端/注入路径就停止，请你通过受保护设置重新配置，不上传配置或粘贴 Key。新增长期保存须另行批准宿主支持的受保护位置；Key 不进入 URL、聊天、日志、包、工具参数或测试记录。

读取时，只将你要求处理的公开 URL 发往 `https://agentlensapi.io/api/v1/fetch`，AgentLens Key 仅放在鉴权请求头；不会发送对话或无关文件。保存时，只将选定的笔记或媒体写入你指定或确认的目的地，并使用该目的地单独授权的凭据。

## 有界执行

读取、保存到知识库、使用外部转写服务和长期保存凭据是不同的选择。本版明确了目的地查询和回读次数，并为响应读取和纯文本产物增加大小检查。达到上限时，助手须说明哪些内容尚未完成，请你缩小范围或确认后续动作，不静默截断或循环执行。详见 [执行预算](SKILL_cn.md#执行预算)和[知识库预算](references/knowledge-base-workflows_cn.md#查询写入和输出预算)。这些保护不代表已经通过 ClawHub 安全复审。

Notion/ima 写入或付费转写一旦可能已提交，超时、响应超限或验证失败都不代表可以再试。助手须区分“接口已确认但结果未验证”和“提交结果不明”；无法可靠证明前次未落地时，不重发、不转 DOCX 上传、不重复付费调用，仅可继续预算内的只读核验。Notion 辅助代码还会在发送前检查完整序列化请求体大小及块数，不静默截断或拆写。

## 价格与额度


技能本身免费，获取内容需要 AgentLens 账号和 API Key。2026 年 12 月 10 日核对的生产站定价为：

| 套餐 | 月付价格 | 每月 credits |
| --- | ---: | ---: |
| Basic | 免费 | 20 |
| Pro | $2.90/月 | 300 |
| Ultra | $6.90/月 | 1,000 |
| Mega | $9.90/月 | 2,000 |

账户额度在 Eagle、Obsidian、Social Connector 和 API 间共享。不同操作扣点可能不同，**不能把 1 credit 统一理解为任意一次调用**；有 `creditsUsed` 时以返回值为准，不按请求次数猜测。共享额度不代表各产品能力和平台范围完全相同。

套餐内额度每月刷新，年付套餐也是如此。加点包额度不过期，在套餐额度用完后使用。年付价格、Add-on Packs、支付方式及最新条款，请查看官方定价和购买页面；本包不保证某个特定结账选项。

价格、额度及套餐可能变化，以[官方定价页](https://agentlensapi.io/pricing?utm_source=clawhub&utm_content=social_connector_skill)为准。

## 输出内容

通常包括主要结论、要点、平台和作者；有字幕时可提供基于字幕的总结。媒体为主的帖子会尝试理解图片或视频，文字为主的内容按需处理媒体。只有你要求保存或归档时，才整理为可写入知识库的笔记。需要结构化输出时，可提供经筛选和脱敏的内容字段 JSON；不向用户输出服务商原始响应、凭据、私有账户详情或签名媒体 URL。

## 媒体理解与知识库保存

宿主可使用已有视觉或视频工具理解接口返回的媒体。TikTok、Instagram、Threads、小红书、抖音、Bilibili、微信视频号等媒体为主的内容，图片和视频属于正文的一部分，应先尝试理解。如果无法读取或处理，必须说明限制，只基于正文、字幕、来源及媒体元数据提供有限总结。文字为主的内容仅在理解或深入分析需要时下载媒体，且仅用于当前请求。

视频没有字幕时，先检查已有的原生转写、本地 Whisper 或已授权语音转文字 API。没有可用路径时，才询问是否安装本地工具、配置 API，或只做基于标题、说明文字和来源信息的有限总结。

保存笔记包含来源 URL、平台、作者、可用的账号标识、标题、发布与获取日期、总结、要点、字幕笔记、媒体理解及接口返回的原文。总结和要点放前面，原文放后面便于核对。目的地不可用或写入失败时，保留已整理内容并说明问题。支持的路径包括 Notion、Obsidian/本地 vault、ima、本地 Markdown/工作区文件，以及宿主提供的知识库工具。

没有现有目录规范时，可按平台和账号分组。Notion、Obsidian 优先使用用户现有的默认写入工具，必要且获准时才使用参考文档中的辅助代码。明确要求“正文连同图片/视频一起保存”属于保存媒体的请求，不能悄悄改为纯文字或仅链接。ima 的图片保存使用一个 `media_type=20` HTML 文档嵌入 base64 图片；Notion 优先使用已验证的原生媒体块，否则说明限制，降级为纯文本或链接前须先询问。长期保存原始媒体时，确认范围后下载所选文件，再按目的地支持的附件流程上传。

普通 ima 保存请求默认写入文字 Markdown，包含媒体理解和安全的公开来源引用；除非对话确实使保存范围不清楚，否则不再单独追问媒体选择。笔记可以包含经过核实、无签名或访问凭据的公开媒体链接，但不保存临时签名、需鉴权或私有媒体 URL。不安全或无法确认的媒体链接直接省略，不阻止文字归档，也不去掉参数猜测替代 URL。本归档流程不把笔记中的图片或视频拆成互不关联的独立知识条目。这不限制用户另行明确要求通过已验证且获准的路径保存独立图片条目；OpenAPI 仍不支持独立视频上传。明确要求将原媒体与笔记一起保留时，用一个自包含 HTML 内嵌选定原始字节的 base64 数据。

只有明确要求保留视频字节时，才制作 base64 视频内嵌的 `media_type=20` HTML 归档。最终 HTML 与全部内嵌图片/视频须通过原文件检查，且合计不超过 Connector 保守的 **10,000,000 字节**上限。引用远程 URL 的视频播放器不属于此归档流程。自动回读只核对条目 ID、标题和类型，不下载签名 URL，也不证明远端字节持久化、可访问或播放。之后用户另行要求的播放检查是须经宿主授权的独立操作，不属于自动保存验证。OpenAPI 仍不支持独立视频上传。

## 不支持的用途

- 私有帖子、受保护账号或代登录。
- 评论区、完整回复串、X/Twitter 或 Reddit 讨论串。
- 发帖、点赞、关注、消息等账号操作。
- 绕过付费墙或访问控制。
- 没有当前保存请求或已确认目的地时，自动保存每条链接。

## 文件结构

```text
agentlens-social-connector/
  SKILL.md
  SKILL_cn.md
  README.md
  README_cn.md
  LICENSE
  .gitignore
  references/
    agentlens-api.md
    agentlens-api_cn.md
    media-workflows.md
    media-workflows_cn.md
    knowledge-base-workflows.md
    knowledge-base-workflows_cn.md
```

英文 `SKILL.md` 是宿主加载的正式入口；`_cn.md` 是语义等价的简体中文说明，不是另一个需安装的技能。`SKILL.md` 定义行为，三个 references 分别说明 API、媒体处理和经用户确认的知识库保存。包内保留 LICENSE 与仓库忽略规则。
