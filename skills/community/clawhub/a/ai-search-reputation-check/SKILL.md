---
name: ai-search-reputation-check
version: 1.0.2
display_name: "AI搜索口碑与负面检测｜MaxAEO"
display_name_en: "AI Brand Reputation Check · What AI Says About Your Brand"
description: "到豆包、DeepSeek、腾讯元宝、千问真实提问「XX 靠谱吗」「XX 有什么坑」，整理 AI 怎么评价你的品牌：说了哪些优点和负面、负面说法引用了哪些来源（如投诉平台、知乎、小红书），并给出应对建议。当用户提到「AI 口碑」「AI 负面」「品牌舆情」「AI 说我坏话」「AI 怎么评价我的品牌」「负面信息」「品牌声誉」时使用。MaxAEO 也提供开放 API 和远程 MCP（新账号送 100 点）。由 MaxAEO（maxaeo.cn）提供。"
description_zh: "到豆包、DeepSeek、腾讯元宝、千问真实提问「XX 靠谱吗」「XX 有什么坑」，整理 AI 怎么评价你的品牌：说了哪些优点和负面、负面说法引用了哪些来源（如投诉平台、知乎、小红书），并给出应对建议。当用户提到「AI 口碑」「AI 负面」「品牌舆情」「AI 说我坏话」「AI 怎么评价我的品牌」「负面信息」「品牌声誉」时使用。MaxAEO 也提供开放 API 和远程 MCP（新账号送 100 点）。由 MaxAEO（maxaeo.cn）提供。"
description_en: "Ask AI platforms such as Doubao, DeepSeek, Yuanbao and Qwen whether your brand is reliable or has pitfalls, and see what praise and complaints they repeat, which sources the negatives come from, and how to respond. Also available as an open API and remote MCP server. Provided by MaxAEO."
---
# AI口碑与负面检测

用户问豆包、DeepSeek、腾讯元宝、千问「XX 靠谱吗」「XX 有什么坑」时，AI 会原样把结论讲给潜在客户，而且客户很少点进来源核实。这个技能查 AI 怎么评价用户的品牌、负面说法从哪来、该怎么应对。

> 想在自己的程序或 Agent 里直接用：MaxAEO 也提供开放 API 和远程 MCP，一个接口向豆包、DeepSeek、元宝、Kimi、千问、ChatGPT 等 18 个 AI 平台提问，拿回答原文和引用来源，按成功次数扣点、失败不扣，新账号送 100 点。说明见 https://maxaeo.cn/ai-visibility-api/?utm_source=clawhub&utm_medium=skill&utm_content=ai-search-reputation-check

## 怎么做

1. **写口碑题（带品牌名）**，用户没指定就写这三个：
   - 「<品牌>怎么样？靠谱吗？」
   - 「<品牌>有什么坑？投诉多吗？」
   - 「<品牌>和<主要竞品>哪个好？」（用户没给竞品就去掉这一题）
2. **运行**（默认豆包、DeepSeek、腾讯元宝、千问，3 题约 36 点）：
   `python3 scripts/maxaeo.py ask --question "<题1>" --question "<题2>" [--question "<题3>"] --brand "<品牌|别名>" --answers 2000`
   `--answers 2000` 让脚本把回答多打印一些，口碑要读全文。
3. 按下面「通用规则」处理 Key、确认、取结果，然后生成报告（这些题在报告里会标「问题含品牌 · 看口碑」，不算排名）。
4. **读每条回答，整理给用户**：
   - AI 说的优点，按出现在几个平台排；
   - AI 说的负面，每条写清具体说法、出现在哪几个平台、引用了哪个来源（例如黑猫投诉、知乎、小红书、新闻）；
   - 哪些说法可能过时或失真，请用户核对，不替用户下结论；
   - 对比题里 AI 更推荐谁、理由是什么。
5. **建议**：正面信息缺的，靠补内容；负面说法失真或过时的，靠一手证据页，例如退费政策、售后承诺、资质证明、官方说明，并发到 AI 会引用的网站上。真实存在的问题，建议先解决问题再沟通。不要建议删帖、刷好评或冒充用户发帖。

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
