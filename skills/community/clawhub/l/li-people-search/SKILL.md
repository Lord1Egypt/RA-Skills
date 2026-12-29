---
name: li-people-search
slug: li-people-search
displayName: LinkedIn人员搜索
version: 1.0.0
description: 在用户要求按关键词搜索 LinkedIn 人员（昵称、职位 headline、地点、名片度、主页链接）时使用。等价 li_search 的 search_type=people 独立入口，需插件 ≥1.45.0 与境外专属节点。
---

# LinkedIn人员搜索 Skill（li-people-search）

能力名 `li_people_search`，走 `/api/v1/platform/tasks` 整单任务，网关事件 `li_people_search_task`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户明确给出目标链接/关键词或明确要求采集时使用，不自行拼凑批量抓取。
2. **不绕过权限**：只读取当前登录账号在 LinkedIn 正常可见的内容；遇到登录墙、验证码或风控立即停止重试并告知用户。
3. **尊重平台条款与隐私**：数据仅供用户本人业务分析，不要公开扩散个人资料。
4. **标识用字符串**：`aweme_id`、`job_id`、`sec_uid` 等按字符串处理。

## 调用示例

```bash
node cli.js submit --keyword "AI engineer" --target 40 --wait --skill-name li-people-search --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name li-people-search --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out li_people_search.csv --skill-name li-people-search --ai-entry <ai-entry>
```

## 参数与结果说明

- 落库 `li_people_search_users`；等价 `li_search` 的 `people` 类型。


## 计费与前置条件

- 每 20 人 = 1 点数（按 target_count 预扣，默认 30 人 = 2 点），按实采人数退差。需插件 ≥1.45.0。
- 节点 features 含 li_people_search（插件 ≥1.45.0），浏览器已登录 LinkedIn 且节点设为「境外专属」。
- 所有 API 命令必须携带 `--skill-name li-people-search --ai-entry <AI工具标识>`。stdout 仅输出 JSON（`{"ok":true,"data":...}` / `{"ok":false,...}`）。
