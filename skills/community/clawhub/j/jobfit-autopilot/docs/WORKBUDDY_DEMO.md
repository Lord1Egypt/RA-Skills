# WorkBuddy 本地 Skill 演示记录

本记录只使用匿名 Profile、匿名岗位和本机 SQLite。真实 Candidate Profile、真实简历和真实求职记录均未进入演示。

## 已验证的闭环

```text
WorkBuddy 用户请求
  -> jobfit-memory / scripts/run.ps1
  -> 127.0.0.1 常驻 OpenVINO server
  -> deterministic JobFit engine + SQLite Memory
  -> WorkBuddy 返回可读结果
```

WorkBuddy 已从 `C:\Users\34258\.workbuddy\skills\jobfit-memory` 发现本项目（本机目录联接，指向项目源目录）。已安装 Skills 列表显示 `jobfit-memory`，其描述包含本地、离线、禁止浏览器/ATS 和隐私边界。

## 五个真实调用

| 用户请求 / 动作 | WorkBuddy 实际结果 |
| --- | --- |
| `analyze_job`：分析匿名 Agent 开发工程师 JD | WorkBuddy 自动选择 `jobfit-memory`，执行 `scripts/run.ps1`。返回 Candidate Fit **91/100**、Resume Fit **50/100**、岗位等级 **A**、推荐 **Version A**；并显示 matched/no-evidence 与 6 条基于证据的优化建议。 |
| 针对该岗位如何改简历 | 与分析结果一并返回：具体化已有 Agent 工具调用、工作流、Prompt 评测与项目排序；明确“不新增事实”。预计 Resume Fit 为 **58–80**。 |
| `record_application` | 写入 `applied`、`resume_version=A`、`application_id=1`，关联 `job_id=1` 的匿名 Agent 岗位。 |
| `record_feedback` | 写入 `stage=rejected`、Python 工程/工具调用待加强、两道匿名面试问题，返回 `feedback_id=2`。重复提交会保留多次面试记录，V1 不做去重。 |
| `career_summary` | 返回 1 个已分析岗位、Agent 应用方向 Candidate Fit 均分 91、常见缺口为“大模型”；同时明确：**样本不足，不能形成稳定结论**。 |

## 本地模型运行证据

- 模型：`OpenVINO/Qwen2.5-1.5B-Instruct-int4-ov`
- 设备：Intel Core i7-13700K 的 CPU（本机无 Intel GPU/NPU）
- OpenVINO 用于 JD 语义解析和建议解释；规则引擎仍独立给出所有评分。
- 常驻服务热启动完整 `analyze_job`：13.50 秒。
- 服务进程 RSS：约 2386 MB。

## 重现

在 WorkBuddy 输入下面的意图即可触发：

```text
帮我分析这个 Agent 开发工程师岗位。
针对这个岗位，我的简历应该怎么改？
记录我已经投递。
这个岗位一面挂了，Python 被问得很深。
总结一下我最近的求职情况。
```

命令行等价入口见仓库根目录 [README.md](../README.md)。