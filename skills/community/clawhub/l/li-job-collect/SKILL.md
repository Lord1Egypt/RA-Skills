---
name: li-job-collect
slug: li-job-collect
displayName: LinkedIn职位详情
version: 1.0.0
description: 在用户明确给出 LinkedIn 职位链接（/jobs/view/<id>/ 或含 currentJobId 链接）或职位 ID 并要求查看职位详情（完整职位描述、申请外链 apply_url、是否停止申请 closed 等）时使用。1 点/条，需插件 ≥1.45.0 与境外专属节点。
---

# LinkedIn职位详情 Skill（li-job-collect）

能力名 `li_job_collect`，走 `/api/v1/platform/tasks` 整单任务，网关事件 `li_job_collect_task`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户明确给出目标链接/关键词或明确要求采集时使用，不自行拼凑批量抓取。
2. **不绕过权限**：只读取当前登录账号在 LinkedIn 正常可见的内容；遇到登录墙、验证码或风控立即停止重试并告知用户。
3. **尊重平台条款与隐私**：数据仅供用户本人业务分析，不要公开扩散个人资料。
4. **标识用字符串**：`aweme_id`、`job_id`、`sec_uid` 等按字符串处理。

## 调用示例

```bash
node cli.js submit --url "https://www.linkedin.com/jobs/view/4001234567/" --wait --skill-name li-job-collect --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name li-job-collect --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out li_job_collect.csv --skill-name li-job-collect --ai-entry <ai-entry>
```

## 参数与结果说明

- 落库 `li_job_details`；`apply_url` 已解码安全跳转外链，`closed` 表示是否停止接受申请。


## 计费与前置条件

- 1 条职位 = 1 点数；职位不存在/失效（unavailable）不返还，接口异常全额返还。需插件 ≥1.45.0。
- 节点 features 含 li_job_collect（插件 ≥1.45.0），浏览器已登录 LinkedIn 且节点设为「境外专属」。
- 所有 API 命令必须携带 `--skill-name li-job-collect --ai-entry <AI工具标识>`。stdout 仅输出 JSON（`{"ok":true,"data":...}` / `{"ok":false,...}`）。
