---
name: li-reactors
slug: li-reactors
displayName: LinkedIn帖子互动人名单
version: 1.0.0
description: 在用户明确给出 LinkedIn 普通帖子链接并要求采集点赞/互动人名单（含反应类型筛选与各反应计数）时使用。注意这是普通帖互动人，不是职位申请人名单（LinkedIn 不公开）。需插件 ≥1.45.0 与境外专属节点。
---

# LinkedIn帖子互动人名单 Skill（li-reactors）

能力名 `li_reactors`，走 `/api/v1/platform/tasks` 整单任务，网关事件 `li_reactors_task`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户明确给出目标链接/关键词或明确要求采集时使用，不自行拼凑批量抓取。
2. **不绕过权限**：只读取当前登录账号在 LinkedIn 正常可见的内容；遇到登录墙、验证码或风控立即停止重试并告知用户。
3. **尊重平台条款与隐私**：数据仅供用户本人业务分析，不要公开扩散个人资料。
4. **标识用字符串**：`aweme_id`、`job_id`、`sec_uid` 等按字符串处理。

## 调用示例

```bash
node cli.js submit --url "https://www.linkedin.com/posts/xxx-ugcPost-7123456789012345678-abc/" --target 40 --reaction-type like --wait --skill-name li-reactors --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name li-reactors --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out li_reactors.csv --skill-name li-reactors --ai-entry <ai-entry>
```

## 参数与结果说明

- 这是普通帖子互动人名单，**不是**职位申请人名单。
- `--reaction-type` 支持 `all/like/praise/appreciation/empathy/interest/entertainment` 等。
- 默认目标 200 人（10 点），建议显式指定 `--target`；落库 `li_reactors`。


## 计费与前置条件

- 每 20 人 = 1 点数（按 target_count 预扣，默认 200 人 = 10 点，建议用 --target 改小），按实采退差。需插件 ≥1.45.0。
- 节点 features 含 li_reactors（插件 ≥1.45.0），浏览器已登录 LinkedIn 且节点设为「境外专属」。
- 所有 API 命令必须携带 `--skill-name li-reactors --ai-entry <AI工具标识>`。stdout 仅输出 JSON（`{"ok":true,"data":...}` / `{"ok":false,...}`）。
