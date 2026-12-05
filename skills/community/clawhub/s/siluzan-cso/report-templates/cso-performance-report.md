# 绩效报表（固定 HTML）

网页绩效报表的版式由 `cso-performance-report.html` 固定。Agent 不重写页面组件，不手写 HTML。

## 步骤

1. `list-accounts --json-out` 取 `mediaCustomerId`。
2. `report fetch --media <平台> --maids <id> --json-out <目录>`。需要的模块用 `--include`，不传则拉全部。stdout 只读一行摘要，业务 JSON 用脚本读 `writtenFiles[0]`。
3. 用脚本读落盘 JSON，写出 `cso-performance-report.json`。这个文件只放 `meta` 和 `narrative`，不要把指标数字抄进 narrative。
4. `report render --data <cso-performance-report.json> --snapshot-dir <report fetch 的目录或那份 JSON>`。
5. 打开写出的 HTML，确认标题、核心指标、视频明细已经出现。用户要 PDF 时，对这份 HTML 转换一次。

`report download` 下载的是网页里已经导出过的 PDF，不是本模板。

## 报告 JSON

```json
{
  "meta": {
    "title": "视频运营数据报表",
    "media": "TikTokBusinessAccount",
    "start": "2026-11-01",
    "end": "2026-11-29",
    "method": "Day",
    "accountLabel": "账号名称或 mediaCustomerId"
  },
  "narrative": {
    "summary": "一两句结论，数字须能在 sections 里对上。",
    "notes": [{ "title": "核心指标", "text": "说明，不重复贴整表。" }]
  }
}
```

`meta.media` 必填，取值与 `report fetch --media` 相同。`start` / `end` / `method` / `accountLabel` 可省略，渲染时用快照里的查询条件补上。

## 模板章节

整份报告在同一个页面里往下排，打印或导出 PDF 也是这一页，页宽 1168，页高等于内容高度。标题、日期和账号在页首，栏目名在对应章节前。视频明细一次列出，不按 6 条拆页。趋势用折线，时长、年龄、国家用占比条，性别用饼图，话题和评论热词用词云。不把字段名铺成表。某一模块没有数据，该节写「无数据」。全是 0 的序列仍画出坐标，并注明本期各点均为 0。YouTube 不出主页访问，TikTok 不出年龄段。

| 节 | 快照字段 | 页面上的块 |
| --- | --- | --- |
| 核心指标 | `sections.operation.coreData`，以及 `sections["total-fans"]` | 核心指标 |
| 趋势 | 核心指标里的 `trendDatas`（`date` + `value`） | 趋势表现 |
| 话题 | `sections["hot-topic"]` 的 `topic` / `count` | 话题标签云 |
| 视频明细 | `sections.works` 的 `title` / `cover` / `avatar` / `mediaCustomerName` / `playCount` / `diggCount` / `playFinishRatio` | 视频明细。封面和头像用接口已经签好的地址 |
| 时长 | `sections["video-duration"]` | 视频时长分布 |
| 发布分布 | `sections["video-distribution"]` | 视频发布时间分布 |
| 评论趋势 | `sections["comment-trend"]` | 评论趋势 |
| 粉丝趋势 | `sections["fans-trend"]`、`sections["new-fans-trend"]` | 粉丝趋势 |
| 主页访问 | `sections["homepage-visit"]` | 主页访问 |
| 粉丝画像 | `sections["fans-analysis"]` | 粉丝受众 |
| 评论词与热评 | `sections["hot-comment-word"]`、`sections["comment-top10"]` | 评论词、热评 |

YouTube 的播放称「观看次数」，粉丝称「订阅」。其余平台用「播放数」「粉丝」。

## 禁止

- 模板已经把整份报告放在一页里，导出 PDF 也是一页。不要再手写一套页面，也不要按 A4 拆页。账号头像和作品封面由这份模板读取 `sections.works` 的 `avatar`、`cover`。
- 不把 `report fetch` 的业务 JSON 读进对话。先读同目录 `*.outline.txt`，再用脚本聚合。
