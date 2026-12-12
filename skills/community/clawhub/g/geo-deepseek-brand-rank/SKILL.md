---
name: geo-deepseek-brand-rank
version: 1.0.2
display_name: "DeepSeek GEO品牌推荐排名查询｜MaxAEO"
display_name_en: "DeepSeek Brand Recommendation Check · DeepSeek GEO Rank"
description: "到DeepSeek真实提问，查你的品牌有没有被DeepSeek推荐、排第几、和哪些竞品一起出现、DeepSeek引用了哪些网页，生成可直接转发的报告。当用户提到「DeepSeek推荐」「DeepSeek排名」「DeepSeek GEO」「DeepSeek优化」「DeepSeek里搜不到我的品牌」「让DeepSeek推荐我」「DeepSeek怎么评价我的品牌」「深度求索」时使用。MaxAEO 也提供开放 API 和远程 MCP（新账号送 100 点）。由 MaxAEO（maxaeo.cn）提供。"
description_zh: "到DeepSeek真实提问，查你的品牌有没有被DeepSeek推荐、排第几、和哪些竞品一起出现、DeepSeek引用了哪些网页，生成可直接转发的报告。当用户提到「DeepSeek推荐」「DeepSeek排名」「DeepSeek GEO」「DeepSeek优化」「DeepSeek里搜不到我的品牌」「让DeepSeek推荐我」「DeepSeek怎么评价我的品牌」「深度求索」时使用。MaxAEO 也提供开放 API 和远程 MCP（新账号送 100 点）。由 MaxAEO（maxaeo.cn）提供。"
description_en: "Ask DeepSeek for real and see whether it recommends your brand, where it ranks, which competitors appear alongside it and which pages it cites, with a shareable report. For DeepSeek GEO and AI search visibility. Also available as an open API and remote MCP server. Provided by MaxAEO."
---
# DeepSeek品牌推荐查询

替用户到真实的DeepSeek提问，看DeepSeek推荐了哪些品牌、有没有用户的品牌、排第几、和谁一起出现、引用了哪些网页，再给出在DeepSeek上被推荐的改进方向。

> 想在自己的程序或 Agent 里直接用：MaxAEO 也提供开放 API 和远程 MCP，一个接口向豆包、DeepSeek、元宝、Kimi、千问、ChatGPT 等 18 个 AI 平台提问，拿回答原文和引用来源，按成功次数扣点、失败不扣，新账号送 100 点。说明见 https://maxaeo.cn/ai-visibility-api/?utm_source=clawhub&utm_medium=skill&utm_content=geo-deepseek-brand-rank

## 怎么做

1. **定问题**：用户给了问题就用原话。只给了品牌，就替他写 3 个问题：
   - 品类推荐：「<人群/场景>的<品类>有哪些靠谱的推荐？」
   - 替代：「有没有类似<最强竞品>的<品类>，<约束>？」
   - 口碑：「<品牌>怎么样？靠谱吗？」（只看口碑，不算排名）
2. **运行**（只问DeepSeek）：
   `python3 scripts/maxaeo.py ask --platforms deepseek --question "<问题1>" [--question "<问题2>"] --brand "<品牌|别名>"`
   每次成功 3 点，3 题约 9 点。
3. 按下面「通用规则」处理 Key、确认、取结果，然后生成报告。
4. **给用户结论**，几句话：DeepSeek推荐了谁、用户排第几（没推荐就说推荐了谁）；DeepSeek引用的是哪类网站；一两条在DeepSeek上被推荐的具体动作。
   MaxAEO 过往实测里，DeepSeek 常引用知乎、百度百科、App Store 页面和新闻媒体；它按问题字面理解品类，产品被归错类（例如把课程当成 APP）时，要在内容里把品类说清楚。
   以本次报告里「AI 最常引用的网站」为准，上面只是参考方向。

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
