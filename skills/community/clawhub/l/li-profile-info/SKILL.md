---
name: li-profile-info
slug: li-profile-info
displayName: LinkedIn个人资料聚合
version: 1.0.0
description: 在用户明确给出 LinkedIn 个人主页链接并要求采集其详细资料（基本资料、About 简介、工作经历、教育经历、技能）时使用。SW 在同一标签页顺序打开子页（约 15–60s/人），1 点/人。需插件 ≥1.45.0 与境外专属节点。
---

# LinkedIn个人资料聚合 Skill（li-profile-info）

能力名 `li_profile_info`，走 `/api/v1/platform/tasks` 整单任务，网关事件 `li_profile_info_task`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户明确给出目标链接/关键词或明确要求采集时使用，不自行拼凑批量抓取。
2. **不绕过权限**：只读取当前登录账号在 LinkedIn 正常可见的内容；遇到登录墙、验证码或风控立即停止重试并告知用户。
3. **尊重平台条款与隐私**：数据仅供用户本人业务分析，不要公开扩散个人资料。
4. **标识用字符串**：`aweme_id`、`job_id`、`sec_uid` 等按字符串处理。

## 调用示例

```bash
node cli.js submit --url "https://www.linkedin.com/in/williamhgates/" --sections about,experience --wait --skill-name li-profile-info --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name li-profile-info --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out li_profile_info.csv --skill-name li-profile-info --ai-entry <ai-entry>
```

## 参数与结果说明

- `--sections` 默认 `about,experience,education,skills`；主表 `li_profile_infos`，经历明细落 `li_profile_experience` / `li_profile_education`。


## 计费与前置条件

- 1 人 = 1 点数（部分子页失败记 partial_errors 照常交付；整体不可见按 unavailable 处理）。需插件 ≥1.45.0。
- 节点 features 含 li_profile_info（插件 ≥1.45.0），浏览器已登录 LinkedIn 且节点设为「境外专属」。
- 所有 API 命令必须携带 `--skill-name li-profile-info --ai-entry <AI工具标识>`。stdout 仅输出 JSON（`{"ok":true,"data":...}` / `{"ok":false,...}`）。
