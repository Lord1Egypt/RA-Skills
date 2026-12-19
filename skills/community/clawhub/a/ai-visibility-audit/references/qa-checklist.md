# Pre-delivery QA checklist / 交付前品管檢查清單 / 交付前质检清单

Run this as an independent check after generating a report, before
sending it to a client. Ideally a fresh agent/subagent (or a second
pass with only the report + source JSON in context) ticks every item;
the agent that wrote the report should not grade its own work.

## English

- [ ] Every score and count in the report matches the source audit
      JSON exactly (re-read the JSON; do not trust memory).
- [ ] No invented data: ratings, prices, traffic, rankings or
      citations appear only if present in the source data; missing
      data is marked as a placeholder, never filled in.
- [ ] Honest limits are disclosed: scores are heuristics, no ranking/
      traffic/AI-citation guarantee, JS-render and PDF-font limits
      stated when relevant.
- [ ] Client name, site URL, branding and date are correct for this
      client (no leftover name from a previous report).
- [ ] License/watermark note is present where required (Studio
      outputs may carry a license identifier; serial only).
- [ ] Fix list is prioritized and each fix traces to a finding ID.
- [ ] Language matches the client: Traditional Chinese uses Taiwan
      wording, Simplified Chinese uses mainland wording — checked
      separately, not character-converted.

## 繁體中文（台灣用詞）

- [ ] 報告裡每個分數與數字都和來源稽核 JSON 完全一致（重讀 JSON，不要憑記憶）。
- [ ] 沒有捏造數據：評分、價格、流量、排名、引用只在來源資料有時才出現；缺的資料標成待補，不自行填上。
- [ ] 誠實限制有揭露：分數是啟發式評估、不保證排名／流量／AI 引用，JS 渲染與 PDF 字型限制在相關時有寫明。
- [ ] 客戶名稱、網站網址、品牌與日期都是這位客戶的，沒有上一份報告殘留的名字。
- [ ] 授權／浮水印說明在該在的地方（Studio 產出可能含授權識別碼，只有序號）。
- [ ] 修復清單有排序，每項修復都能對回一個發現編號。
- [ ] 語言符合客戶：繁體用台灣慣用詞、簡體用大陸慣用詞，各自檢查，不是字形互轉。

## 简体中文（大陆用词）

- [ ] 报告里每个分数和数字都与来源检测 JSON 完全一致（重读 JSON，不要凭记忆）。
- [ ] 没有编造数据：评分、价格、流量、排名、引用只在来源数据有时才出现；缺的数据标成待补充，不自行填上。
- [ ] 诚实限制有披露：分数是启发式评估、不保证排名／流量／AI 引用，JS 渲染与 PDF 字体限制在相关时有写明。
- [ ] 客户名称、网站网址、品牌和日期都是这位客户的，没有上一份报告残留的名字。
- [ ] 授权／水印说明在该在的地方（Studio 产出可能含授权标识码，只有序号）。
- [ ] 修复清单有排序，每项修复都能对应到一个发现编号。
- [ ] 语言符合客户：简体用大陆常用词、繁体用台湾常用词，各自检查，不是字形互转。
