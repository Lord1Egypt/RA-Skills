---
name: li-jobs
slug: li-jobs
displayName: LinkedIn职位搜索
version: 1.0.0
description: 在用户要求搜索 LinkedIn 职位或采集某公司在招职位列表时使用。注意 applicant_count_min 是页面「点击申请人数」下限文案解析值，LinkedIn 不公开具体申请人名单。需插件 ≥1.45.0 与境外专属节点。
---

# LinkedIn职位搜索 Skill（li-jobs）

能力名 `li_jobs`，走 `/api/v1/platform/tasks` 整单任务，网关事件 `li_jobs_task`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户明确给出目标链接/关键词或明确要求采集时使用，不自行拼凑批量抓取。
2. **不绕过权限**：只读取当前登录账号在 LinkedIn 正常可见的内容；遇到登录墙、验证码或风控立即停止重试并告知用户。
3. **尊重平台条款与隐私**：数据仅供用户本人业务分析，不要公开扩散个人资料。
4. **标识用字符串**：`aweme_id`、`job_id`、`sec_uid` 等按字符串处理。

## 调用示例

```bash
node cli.js submit --keyword "software engineer" --target 30 --wait --skill-name li-jobs --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name li-jobs --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out li_jobs.csv --skill-name li-jobs --ai-entry <ai-entry>
```

## 参数与结果说明

- `--company-url <公司链接>` 采该公司 `/jobs/` 列表；直接传 `/company/<slug>/` 链接也会自动切公司模式。
- LinkedIn 会丢弃 location 参数；不公开具体申请人名单。


## 计费与前置条件

- 每 20 条职位 = 1 点数（按 target_count 预扣，默认 30 条 = 2 点），按实采退差。需插件 ≥1.45.0。
- 节点 features 含 li_jobs（插件 ≥1.45.0），浏览器已登录 LinkedIn 且节点设为「境外专属」。
- 所有 API 命令必须携带 `--skill-name li-jobs --ai-entry <AI工具标识>`。stdout 仅输出 JSON（`{"ok":true,"data":...}` / `{"ok":false,...}`）。
