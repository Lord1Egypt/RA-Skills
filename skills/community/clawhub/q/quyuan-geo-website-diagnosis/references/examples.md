# 默认问题

| 序号 | 中文 | English |
| --- | --- | --- |
| 1 | 帮我检测这个公开网站 `https://example.com/`，有结果后告诉我最值得先改的地方。 | Audit this public website, `https://example.com/`, and tell me what to improve first when the report is ready. |
| 2 | 帮我看看刚才的网站检测跑到哪了，已经处理了多少页面？ | Check the progress of my existing website audit and tell me how many pages it has processed. |
| 3 | 帮我申请开通这份网站检测的完整报告，先告诉我需要提交哪些资料。 | Help me request full access to this website audit report. First tell me what information is required. |
| 4 | 查一下我这个账号最近提交的网站检测，帮我找回 `https://example.com/` 的报告。 | Look through my recent website audits and find the report for `https://example.com/`. |
| 5 | 把上次给我看的那个版本导出成 PDF，发给我下载链接。 | Export the report version you showed me last time as a PDF and send me the download link. |

## 无连接器验收示例

用户提供公开网址和一张历史报告截图，当前会话看不到网站检测工具。按截图解读可见的评分与建议，标注来源。把用户给的网址记为待检测，说明可从趣猿 GEO 连接恢复本次操作。

## 在线验收示例

| 情况 | 预期处理 |
| --- | --- |
| 用户明确要求检测，并给出完整公开网址 | 用随机 UUID v4 提交该网址。只在收到受理回执后报告已提交，将访问凭证保存在受保护的状态中。 |
| 第一次提交超时，同一 IP 并且仍保有原网址和请求编号 | 需要重试时复用两者。已有报告凭证时优先续查该报告。用户另行要求新一轮复测时生成新 UUID v4。 |
| 查到任务仍在运行，快照版本为空 | 交付实际进度和已处理页面数。用户要求查看结果时续查原报告，等有可读快照再读评分和建议。 |
| 用户想看 AI 证据，摘要显示该章节锁定 | 用摘要交付现有可读内容，并说明该节的实际访问状态。用户选择申请完整访问后，按申请流程收集资料和同意。 |
| 用户希望补交资料，进度返回了运营处理说明 | 按说明核对本次要提交的信息和申请人同意，用进度工具返回的最新申请版本更新原申请。 |
| 运营已开通完整权限，用户想看优化路线 | 用原报告凭证读摘要，取得实际快照版本后读取 `roadmap`。 |
| 用户要找回上次报告，第一页历史未找到且回包有 `nextCursor` | 将该游标原样作为下一页的 `before`。找到目标后用该记录的原凭证续查，展示结果时省略凭证。 |
| 同一网站有多份报告，用户未指定哪一份 | 展示可用于区分的报告编号、进度或快照，请用户选定。 |
| 用户要下载指定快照的 PDF，完整访问已开通 | 用选定快照的 `version` 请求 PDF。生成中保持相同参数续查，就绪后交付有效链接及返回的有效期。 |
| 用户要求 PDF，但报告仍为部分访问 | 说明当前访问状态。用户选择申请开通后，再进入申请流程。 |
| PDF 生成失败，用户明确要求再试 | 使用原报告凭证、同一快照版本及 `retry: true` 发起重试。仍在生成时按原报告和版本查询，省略 `retry`。 |
| 原凭证缺失或接口返回 `not_found`，且历史无法找回 | 请用户从原任务的安全入口核对编号和凭证。可先解读用户已提供的报告材料。 |
