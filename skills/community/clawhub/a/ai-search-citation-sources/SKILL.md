---
name: ai-search-citation-sources
version: 1.0.2
display_name: "AI搜索引用信源分析 · GEO发稿渠道｜MaxAEO"
display_name_en: "AI Citation Source Analysis for GEO"
description: "到豆包、DeepSeek、腾讯元宝、千问真实提问，找出 AI 回答你所在品类的问题时最爱引用哪些网站和文章，告诉你该去哪里发内容才更容易被 AI 引用和推荐。当用户提到「AI 引用来源」「信源分析」「GEO 发稿渠道」「AI 引用了哪些网站」「怎么让 AI 引用我的文章」「GEO 投放渠道」「AI 搜索内容布局」时使用。MaxAEO 也提供开放 API 和远程 MCP（新账号送 100 点）。由 MaxAEO（maxaeo.cn）提供。"
description_zh: "到豆包、DeepSeek、腾讯元宝、千问真实提问，找出 AI 回答你所在品类的问题时最爱引用哪些网站和文章，告诉你该去哪里发内容才更容易被 AI 引用和推荐。当用户提到「AI 引用来源」「信源分析」「GEO 发稿渠道」「AI 引用了哪些网站」「怎么让 AI 引用我的文章」「GEO 投放渠道」「AI 搜索内容布局」时使用。MaxAEO 也提供开放 API 和远程 MCP（新账号送 100 点）。由 MaxAEO（maxaeo.cn）提供。"
description_en: "Find which websites and articles AI platforms such as Doubao, DeepSeek, Yuanbao and Qwen cite when answering questions in your category, and where to publish so AI is more likely to cite you. Also available as an open API and remote MCP server. Provided by MaxAEO."
---
# AI引用信源分析

找出豆包、DeepSeek、腾讯元宝、千问等 AI 回答某一类问题时，最爱引用哪些网站和文章，告诉用户该去哪里发内容，才更容易被 AI 引用和推荐。

> 想在自己的程序或 Agent 里直接用：MaxAEO 也提供开放 API 和远程 MCP，一个接口向豆包、DeepSeek、元宝、Kimi、千问、ChatGPT 等 18 个 AI 平台提问，拿回答原文和引用来源，按成功次数扣点、失败不扣，新账号送 100 点。说明见 https://maxaeo.cn/ai-visibility-api/?utm_source=clawhub&utm_medium=skill&utm_content=ai-search-citation-sources

## 怎么做

1. **定 2–3 个品类问题，不带品牌名**：用户的潜在客户会怎么问，就怎么写，例如「少儿英语网课哪家好？」「孩子 6 岁英语启蒙 APP 推荐」。用户给了品牌，可以用 `--brand` 带上，用来看他自己的网站有没有被引用。
2. **运行**（默认豆包、DeepSeek、腾讯元宝、千问；用户关心别的平台就用 `--platforms` 加上）：
   `python3 scripts/maxaeo.py ask --question "<问题1>" --question "<问题2>" [--brand "<品牌|别名>"]`
3. 按下面「通用规则」处理 Key、确认、取结果，然后生成报告。
4. **给用户结论**：
   - 被正文引用最多的 5 个网站，各被哪几个平台引用（报告「AI 最常引用的网站」）；
   - 被引用的具体文章（报告「被正文引用的文章」），看它们是什么形式：测评、榜单、问答、官网、短视频；
   - 各平台的偏好：哪个平台主要引用哪类网站。MaxAEO 过往实测里常见的是元宝多引用微信公众号、豆包多引用抖音、千问多引用今日头条，但以本次报告为准；
   - 用户自己的网站有没有出现（报告「来源里和品牌直接相关的网页」）；
   - 一份「去哪发」清单：每个网站一句话说能做什么，例如在知乎相关问题下写一篇有数据的回答、发一篇公众号测评、给官网补 FAQ 和对比页。
   不要建议刷量、买假评论或冒充第三方发帖。

## 通用规则

脚本 `scripts/maxaeo.py` 只用 Python 标准库，直接运行。目标是让用户少来回：不要列几套方案让用户挑，不要讲环境变量、命令行、task_id 这类词。

**写问题**：完整的口语句子，不是关键词；保留「求推荐」「靠谱吗」的口气；带上人群、预算、地域等约束，更容易逼出具体品牌。品牌有别名（中英文名、产品名）时用 `|` 连起来，例如 `--brand "伴鱼|PalFish"`。

**先看计划**：不带 `--confirm` 运行只输出计划和点数，不提交。
- **没有 Key**：脚本会输出拿 Key 的四步。用一两句话转告打算问什么、哪几个平台、约多少点，再贴那四步。用户把 `gdev_` 开头的 Key 发过来后运行 `python3 scripts/maxaeo.py set-key <Key>`，保存成功就**直接按刚才说的计划加 `--confirm` 开始**（用户发 Key 就是同意了这次计划）。回复里不要重复完整 Key。
- **有 Key**：一句话问「问 X 个平台、Y 个问题，约 N 点，失败不扣，开始吗？」，同意后加 `--confirm`。所有提问一起提交，一般一两分钟出结果，最多等 5 分钟。没出结果的用脚本给的 `get` 命令取回，**不要重新提问**，那会重复扣点。

**出报告（不扣点）**：读脚本打印的回答，把出现的其他品牌名找出来（同一品牌的不同叫法用 `|` 连起来），运行脚本最后给出的 `report` 命令，加上 `--competitors "竞品A|别名,竞品B"`。它会算出每个品牌被推荐几次、平均排第几，汇总 AI 最常引用的网站，并生成一份 HTML 报告。把报告文件给用户，可以直接打开或转发。不要整段贴回答原文，报告里都有。

**说结论的分寸**：AI 每次回答会有出入。每个平台只问了一次时，说「这次推荐了 / 这次没推荐」，不要说成百分比的「提及率」；问题里本身带了品牌名的，只看口碑，不算排名。用户要稳定结论，建议同一组问题隔天再跑两次，三次都推荐才算「稳定提及」。

**点数**：标准档每次成功 Kimi 20 点，Claude、Copilot 5 点，其余平台 3 点，失败不扣。新账号首次使用送 100 点；不够可以在控制台在线充值（¥100 = 1,000 点起，3 点的平台约能问 330 次）。点数不够时脚本会提示，照实转告。

**相关技能**：想一次看豆包、DeepSeek、元宝、千问等多个平台，用「AI搜索品牌曝光检测」；看竞品份额用「AI搜索竞品对比」；看 AI 引用了哪些网站用「AI引用信源分析」；看口碑和负面用「AI口碑与负面检测」；做海外市场用「出海品牌AI曝光检测」。用户要在自己程序里接 MaxAEO 开放 API，看 https://maxaeo.cn/docs/developers/ 。
