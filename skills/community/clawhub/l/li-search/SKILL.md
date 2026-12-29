---
name: li-search
slug: li-search
displayName: LinkedIn关键词搜索
version: 1.0.0
description: 在用户要求按关键词搜索 LinkedIn 内容帖子（默认 content）或人员/公司/小组/活动（people/companies/groups/events，需插件 ≥1.45.0）时使用。每 20 条 1 点按实采退差。需境外专属节点并登录 LinkedIn。
---

# LinkedIn关键词搜索 Skill（li-search）

能力名 `li_search`，走 `/api/v1/platform/tasks` 整单任务，网关事件 `li_search_task`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户明确给出目标链接/关键词或明确要求采集时使用，不自行拼凑批量抓取。
2. **不绕过权限**：只读取当前登录账号在 LinkedIn 正常可见的内容；遇到登录墙、验证码或风控立即停止重试并告知用户。
3. **尊重平台条款与隐私**：数据仅供用户本人业务分析，不要公开扩散个人资料。
4. **标识用字符串**：`aweme_id`、`job_id`、`sec_uid` 等按字符串处理。

## 调用示例

```bash
node cli.js submit --keyword "AI" --search-type content --sort latest --date-posted past-week --target 40 --wait --skill-name li-search --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name li-search --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out li_search.csv --skill-name li-search --ai-entry <ai-entry>
```

## 参数与结果说明

- `--keyword`（或 `--url`）多次传入批量关键词，单次最多 20 个。
- 非 `content` 或带 `sort/date_posted/content_type` 筛选会自动要求节点 features 含 `li_reactors`（插件 ≥1.45.0）。
- content 落 `li_search_videos`；其它类型落 `li_search_items`。


## 计费与前置条件

- 每 20 条主结果 = 1 点数（按 target_count 预扣，默认 30 条 = 2 点），按实采条数退差。
- content 默认无筛选需节点 features 含 li_search（≥1.44.0）；非 content 或带 sort/date_posted/content_type 需插件 ≥1.45.0（features 含 li_reactors 标记），节点设为「境外专属」并登录 LinkedIn。
- 所有 API 命令必须携带 `--skill-name li-search --ai-entry <AI工具标识>`。stdout 仅输出 JSON（`{"ok":true,"data":...}` / `{"ok":false,...}`）。
