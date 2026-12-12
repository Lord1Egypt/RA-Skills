---
name: ai-search-competitor-compare
version: 1.0.2
display_name: "AI搜索竞品对比 · GEO推荐份额｜MaxAEO"
display_name_en: "AI Search Competitor Comparison · GEO Share of Voice"
description: "到豆包、DeepSeek、腾讯元宝、千问真实提问，对比你和竞品在 AI 回答里各被推荐几次、平均排第几，找出 AI 推荐第一名的理由和引用的网站，生成可转发的竞品对比报告。当用户提到「竞品分析」「AI 推荐份额」「GEO 竞品」「为什么 AI 推荐竞品不推荐我」「AI 搜索里谁排第一」「品牌份额」「share of voice」时使用。MaxAEO 也提供开放 API 和远程 MCP（新账号送 100 点）。由 MaxAEO（maxaeo.cn）提供。"
description_zh: "到豆包、DeepSeek、腾讯元宝、千问真实提问，对比你和竞品在 AI 回答里各被推荐几次、平均排第几，找出 AI 推荐第一名的理由和引用的网站，生成可转发的竞品对比报告。当用户提到「竞品分析」「AI 推荐份额」「GEO 竞品」「为什么 AI 推荐竞品不推荐我」「AI 搜索里谁排第一」「品牌份额」「share of voice」时使用。MaxAEO 也提供开放 API 和远程 MCP（新账号送 100 点）。由 MaxAEO（maxaeo.cn）提供。"
description_en: "Compare how often AI platforms such as Doubao, DeepSeek, Yuanbao and Qwen recommend your brand versus competitors, where each ranks, and why the leader gets recommended. GEO share of voice with a shareable report. Also available as an open API and remote MCP server. Provided by MaxAEO."
---
# AI搜索竞品对比

看用户在豆包、DeepSeek、腾讯元宝、千问这些 AI 的回答里，和竞品比谁被推荐得多、排得靠前，以及 AI 凭什么推荐排第一的那家。

> 想在自己的程序或 Agent 里直接用：MaxAEO 也提供开放 API 和远程 MCP，一个接口向豆包、DeepSeek、元宝、Kimi、千问、ChatGPT 等 18 个 AI 平台提问，拿回答原文和引用来源，按成功次数扣点、失败不扣，新账号送 100 点。说明见 https://maxaeo.cn/ai-visibility-api/?utm_source=clawhub&utm_medium=skill&utm_content=ai-search-competitor-compare

## 怎么做

1. **问清楚，只问缺的，一次问完**：品牌；品类（用用户自己的话，例如「给 50 人电商公司用的客服系统」）；2–5 个竞品。用户不知道竞品就先不填，跑完从回答里找。
2. **写 3 个问题**，各管一件事：
   - 品类推荐：「<人群/场景>的<品类>有哪些推荐？」
   - 替代：「有没有类似<最强竞品>的，<约束>？」——用最强竞品的名字问，最容易逼出完整的竞品名单；
   - 对比：「<竞品A>和<竞品B>哪个好？」——用两个竞品问，看 AI 会不会顺带提到用户。
3. **运行**（默认豆包、DeepSeek、腾讯元宝、千问，3 题 × 4 平台约 36 点）：
   `python3 scripts/maxaeo.py ask --question "<品类题>" --question "<替代题>" --question "<对比题>" --brand "<品牌|别名>" --competitors "<竞品A|别名,竞品B>"`
4. 按下面「通用规则」处理 Key、确认、取结果。生成报告时把回答里新出现的品牌也加进 `--competitors`。
5. **给用户结论**：
   - 份额表：每个品牌被推荐几次、平均排第几（报告「谁被推荐得最多」那一块）；
   - 用户和第一名差在哪：读第一名被推荐的那几条回答，提炼 AI 给的 2–3 个理由（例如「价格透明」「有行业认证」「测评多」），再看这些回答引用了哪些网站；
   - 2–3 件用户能做的事，例如在那些网站上补一篇讲清同样卖点的内容、在官网加一页和竞品的对比。
   - 问题里点了名的竞品，在那道题里排得靠前不算数，说明时要区分开。
   不要建议贬低竞品、编造对比数据或冒充第三方发帖。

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
