# JobFit Autopilot

一个本地运行的 AI 求职决策与申请协作 Skill。

**Discover → Match → Optimize → Apply → Remember → Learn**

它面向这样的求职流程：不知道自己适合什么岗位、JD 太多无法逐一筛选、真实能力与简历表达被混为一谈、每次投递都重复调整简历，以及面试反馈无法沉淀为长期成长记忆。

## 三个核心设计

### ① Candidate Fit ≠ Resume Fit

`Candidate Fit` 衡量候选人已经真实具备的能力与岗位的匹配度；只改简历不会改变它。

`Resume Fit` 衡量当前 A/B 简历是否有效表达了已有的相关能力；在不虚构事实的前提下可以通过重排与具体化提升它。

### ② LLM 理解语义，确定性规则做可审计决策

本地模型只负责 JD 语义解析和基于证据的建议解释。Candidate Fit、Resume Fit、岗位优先级和 A/B 选择均由确定性 Python 引擎计算，并输出 matched、partial、no-evidence、missing 的评分依据。

### ③ SQLite Career Memory 记录长期反馈

每次分析、投递状态和面试反馈均可写入本地 SQLite，支持回顾方向匹配度、常见能力缺口和求职结果。Profile、简历和 Memory 默认不上传云端。

## 架构

```text
WorkBuddy
  → JobFit Autopilot Skill
  → localhost client / server
  → OpenVINO · Qwen2.5-1.5B-Instruct INT4
  → JobFit deterministic engine
  → SQLite Career Memory
  → Apply Router
  → Feishu / Beisen
```

## 当前能力与边界

| 模块 | 状态 | 真实边界 |
| --- | --- | --- |
| Job Discovery | 可用 | 已从商汤官方校招公开站发现真实岗位；也提供匿名离线快照。 |
| Candidate Fit | 可用 | 真实能力匹配，独立于简历表达。 |
| Resume Fit / A-B 推荐 | 可用 | 衡量呈现质量，自动防止把“基础”夸大为“熟练”。 |
| Resume Optimization | 可用 | 仅重排、澄清和具体化真实事实，不生成不存在的项目、实习或技能。 |
| SQLite Career Memory | 可用 | 本地 jobs、analyses、applications、feedback 与 summary。 |
| WorkBuddy Skill 调用 | 已验证 | WorkBuddy 经 localhost 调用本地 Skill 与 Memory。 |
| OpenVINO 本地模型 | 已验证 | 用于 JD 语义解析与解释，不参与改分。 |
| Feishu Adapter | **Beta / Human-in-the-loop** | 支持登录态恢复、进入真实申请页、登记 PDF 上传、canonical profile 填充、Required/Semantic Audit，并在人工确认前暂停；不宣称已自动提交真实岗位。 |
| Beisen Adapter | Beta | 公开岗位发现、JD 解析与 dry-run；不填表、不上传、不提交。 |
| Moka | Planned | 尚未实现。 |

没有“全平台无人值守自动投递”能力，也没有成功自动提交商汤岗位的声明。验证码、扫码、敏感字段、声明与最终确认始终由用户处理。

## 本地 AI 证据

| 项目 | 已验证数据 |
| --- | --- |
| Model | `OpenVINO/Qwen2.5-1.5B-Instruct-int4-ov` |
| Quantization | INT4 |
| Runtime | OpenVINO / `openvino-genai` |
| Device | Intel Core i7-13700K CPU |
| Cloud API | 核心本地 AI 流程不依赖云模型 API |
| Model download | 约 936 MB，可恢复下载 |
| Cold analysis | 约 18.71 秒 |
| Hot analysis | 约 13.50 秒 |
| Process RSS | 约 2.39 GB |

硬件检测与模型选择见 [docs/HARDWARE_PLAN.md](docs/HARDWARE_PLAN.md)。

## 匿名 Demo

公开仓库只使用匿名 Candidate Profile、匿名 Agent JD、公开岗位快照和匿名 Career Memory 示例：

- [examples/sample_profile.json](examples/sample_profile.json)
- [examples/sample_agent_profile.json](examples/sample_agent_profile.json)
- [examples/sample_agent_job.json](examples/sample_agent_job.json)
- [examples/sample_career_memory.json](examples/sample_career_memory.json)
- [docs/ANONYMOUS_AGENT_DEMO.md](docs/ANONYMOUS_AGENT_DEMO.md)

匿名 Agent Demo 展示：Candidate Fit **91/100**、Resume Fit **50/100**；只改善表达后 Candidate Fit 保持不变，Resume Fit 才可能提升。

## 快速开始

需要 Windows、Python 3.11+ 和本机 Chrome（仅 ATS Beta 流程需要）。

```powershell
# 运行匿名 JD + Profile 分析
.\scripts\run.ps1 --action analyze_job --input examples\skill_request.json

# 发现匿名公开快照岗位并得到方向建议
.\scripts\run.ps1 --action discover_jobs --input examples\discover_snapshot_request.json
.\scripts\run.ps1 --action career_direction_recommendation --input examples\direction_recommendation_request.json

# 运行测试
.\.runtime\venv\Scripts\python.exe -m unittest discover -s tests -v
```

首次调用会创建隔离 Python 3.11 环境并下载本地 INT4 模型；下载中断后可用 `scripts\run.ps1 --continue` 恢复。

## WorkBuddy 调用示例

```text
这是我的简历，但我不知道应该投什么。
帮我找今天值得投的岗位。
分析这个 Agent 开发工程师岗位。
我应该用 A 还是 B 简历？
针对这个岗位，我的简历应该怎么改？
记录我已经投递。
这个岗位一面挂了，Python 和 Tool Calling 问得很深。
总结一下最近的求职情况。
```

调用契约与安全边界见 [SKILL.md](SKILL.md)。

## 测试

当前发布版本：**42 tests passed**。

覆盖 Candidate / Resume Fit、SQLite Memory、Apply Router、Feishu Required Audit、Semantic Audit、unexpected-content protection、浏览器 session、pause / resume 与提交安全门禁。

## 隐私与安全

- 真实 Profile 仅放在 `data/private/`，真实 PDF/DOCX 不复制到项目中。
- `applications/`、`.runtime/`、SQLite Memory、浏览器登录数据、会话与 Resume Registry 都不进入公开包。
- 公开包由白名单构建；不包含 Cookie、Token、Chrome Profile、真实简历或私有数据库。
- ATS 自动化只协作，不绕过验证码或网站安全机制。

## 发布包结构

```text
SKILL.md  info.json  meta.json  run.ps1  requirements.txt
client/   server/    src/jobfit_memory/  examples/  tests/  docs/
```

Skill 名称：`jobfit-autopilot`。推荐标签：`AIPC`、`AI PC`、`OpenVINO`、`Local AI`、`Productivity`、`Career`。