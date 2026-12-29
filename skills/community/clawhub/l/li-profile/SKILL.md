---
name: li-profile
slug: li-profile
displayName: LinkedIn主页作品流
version: 1.0.0
description: 在用户给出 LinkedIn 个人主页（/in/<vanity>）或公司主页（/company/<slug>）链接并要求采集其动态作品流（或本人评论/点赞子流）时使用。每 20 条 1 点按实采退差。需境外专属节点并登录 LinkedIn。
---

# LinkedIn主页作品流 Skill（li-profile）

能力名 `li_profile`，走 `/api/v1/platform/tasks` 整单任务，网关事件 `li_profile_task`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户明确给出目标链接/关键词或明确要求采集时使用，不自行拼凑批量抓取。
2. **不绕过权限**：只读取当前登录账号在 LinkedIn 正常可见的内容；遇到登录墙、验证码或风控立即停止重试并告知用户。
3. **尊重平台条款与隐私**：数据仅供用户本人业务分析，不要公开扩散个人资料。
4. **标识用字符串**：`aweme_id`、`job_id`、`sec_uid` 等按字符串处理。

## 调用示例

```bash
node cli.js submit --url "https://www.linkedin.com/in/williamhgates/" --tab all --target 20 --wait --skill-name li-profile --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name li-profile --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out li_profile.csv --skill-name li-profile --ai-entry <ai-entry>
```

## 参数与结果说明

- `tab` 默认 `all`；个人支持 `comments`（含 `comment_text`）/`reactions`/`newsletters` 等，公司支持 `images/videos/articles/documents`。
- 非 `all` 子流要求插件 ≥1.45.0（以节点 features 含 `li_reactors` 标记）。落库 `li_profile_videos`。


## 计费与前置条件

- 每 20 条作品 = 1 点数（按 target_count 预扣，默认 20 条 = 1 点），按实采退差。
- tab=all 需节点 features 含 li_profile（插件 ≥1.44.0）；非默认 tab 需插件 ≥1.45.0（features 含 li_reactors 标记）。节点设为「境外专属」并登录 LinkedIn。
- 所有 API 命令必须携带 `--skill-name li-profile --ai-entry <AI工具标识>`。stdout 仅输出 JSON（`{"ok":true,"data":...}` / `{"ok":false,...}`）。
