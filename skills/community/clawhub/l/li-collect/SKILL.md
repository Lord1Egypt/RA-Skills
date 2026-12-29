---
name: li-collect
slug: li-collect
displayName: LinkedIn帖子详情
version: 1.0.0
description: 在用户明确给出具体 LinkedIn 帖子链接（/feed/update/urn:li:...、/posts/...-ugcPost-...）或 15–22 位帖子 ID 并要求查看详情时使用。返回帖子正文、近似发布时间、媒体类型、图片/视频封面、点赞/评论/转发数与作者信息，1 点/条。需境外专属采集节点（插件开启 li_collect 并登录 LinkedIn）。
---

# LinkedIn帖子详情 Skill（li-collect）

能力名 `li_collect`，走 `/api/v1/platform/tasks` 整单任务，网关事件 `li_collect_task`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户明确给出目标链接/关键词或明确要求采集时使用，不自行拼凑批量抓取。
2. **不绕过权限**：只读取当前登录账号在 LinkedIn 正常可见的内容；遇到登录墙、验证码或风控立即停止重试并告知用户。
3. **尊重平台条款与隐私**：数据仅供用户本人业务分析，不要公开扩散个人资料。
4. **标识用字符串**：`aweme_id`、`job_id`、`sec_uid` 等按字符串处理。

## 调用示例

```bash
node cli.js submit --url "https://www.linkedin.com/feed/update/urn:li:activity:7123456789012345678/" --wait --skill-name li-collect --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name li-collect --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out li_collect.csv --skill-name li-collect --ai-entry <ai-entry>
```

## 参数与结果说明

- `--url` 支持多次传入或 `--file` 批量（每行一个），单次最多 20 条。
- 支持 `/feed/update/urn:li:(activity|ugcPost|share):<id>/`、`/posts/<slug>-ugcPost-<id>-.../`、百分号编码 URN 或 15–22 位纯数字 ID（视为 activityId）。
- 落库表 `li_post_details`；业务不可见（`unavailable`）不返还，接口异常全额返还。


## 计费与前置条件

- 1 条帖子 = 1 点数；帖子不存在/删除/不可见（unavailable）不返还；接口异常/节点故障全额返还。
- 节点 features 含 li_collect（插件 ≥1.44.0），浏览器已登录 LinkedIn 且节点设为「境外专属」。
- 所有 API 命令必须携带 `--skill-name li-collect --ai-entry <AI工具标识>`。stdout 仅输出 JSON（`{"ok":true,"data":...}` / `{"ok":false,...}`）。
