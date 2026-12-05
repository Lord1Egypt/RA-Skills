# 默认问题

| 序号 | 中文 | English |
| --- | --- | --- |
| 1 | 请实时搜索“小米 SU7 适合家庭使用吗？”，整理各 AI 平台的回答原文和引用来源。 | Search for “Is the Xiaomi SU7 suitable for family use?” in real time, and summarize the original answers and cited sources from each AI platform. |
| 2 | 当用户问“适合城市通勤的纯电动车有哪些？”时，特斯拉在哪些 AI 回答中被提及？ | When users ask “Which electric cars are suitable for city commuting?”, which AI responses mention Tesla? |
| 3 | 不同 AI 平台如何回答“索尼 WH-1000XM5 的降噪效果怎么样？”？请比较回答和引用。 | How do different AI platforms answer “How effective is the noise cancellation on the Sony WH-1000XM5?” Compare their answers and citations. |

## 已连接但无法报价的示例

用户选择豆包网页，options[].target 仅给出 platform=doubao 和 terminal=web；provider.defaultModel 另有 opt_ 编号。按所选范围使用原 target 报价，不复制模型编号。若补问 targetRef，又没有可用 lookup 或刷新后的真实引用，则交付“豆包网页已选，待报价”，保留查询编号。本月额度 remaining=1、目录单价 points=0.6 不能证明账户只剩 1 积分，也不能证明已报价或已扣费。

## 无连接器验收示例

用户给了两个问题并要求存 Markdown，当前未安装 GEO。逐题写原问、拟用平台和待报价状态，按当前端能力交付可打开的文件或完整 Markdown 正文。

没有服务端报价时，用户回复“同意”后仍保留待报价；连接恢复且取得真实报价后再展示这笔费用。

- “全部平台网页快速，Kimi 用深度思考，总计 27 次”：能力未返回时写明用户指定的范围、例外和目标次数，支持平台数及可执行次数待核验。取得 options 后才逐项展开；若组合不能满足要求，说明哪项不支持，由用户选择。
- “两个问题一起报价并直接跑”：在同一表里逐题列真实报价；只有一题获得报价时标出该题金额，另一题及整批总额待报价。每题都先取得明确确认，实际零消耗也一样。
- “找出上次失败的平台并算补跑后余额”：先核对真实历史及失败样本。只有用户给的上次账单时，可摘录有依据的历史实耗和时间；本次补采目标、费用与扣后余额均不能从旧账单推出。
