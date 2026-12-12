# 现有成果复用分析（第一阶段）

来源项目 `I:\简历流程\apply-workflow` 保持只读，本项目没有修改其中任何文件。

| 旧模块 | 新位置 | 第一阶段处理 | 原因 |
| --- | --- | --- | --- |
| `config/matching_rules.yaml` | `src/jobfit_memory/rules/matching_rules.yaml` | 原样迁入 | 已验证的 7 方向、关键词、权重、P1–P4 与负向方向规则。 |
| `scripts/score_job.py` | `src/jobfit_memory/job_priority.py` | 提取为无 CLI 的库 | 保留方向评分、城市/学历/届别规则、等级和 dynamic A/B 决策；去除旧项目路径与命令行耦合。 |
| `scripts/batch_score.py` | `src/jobfit_memory/jd_analyzer.py` | 复用学历提取逻辑 | 新输入是单条 JD，而非飞书抓取批处理。 |
| `scripts/init_db.py` | `sql/schema.sql`、`src/jobfit_memory/storage.py` | 按新产品四表重设计 | 保留 SQLite 和状态机思想，新增 jobs / analyses / feedback，以满足 Memory 闭环。 |
| `scripts/build_profiles.py` | `examples/sample_profile.json`、README 隐私约束 | 复用“只用已有事实、敏感字段留空”原则 | 新 Profile schema 面向 JobFit 消费；不迁入真实履历。 |

## 明确不迁入

- `profiles/profile_A.json`、`profiles/profile_B.json`、`data/applications.db`：真实个人数据或个人求职状态。
- `chrome-job-profile/`、真实简历成品、Cookie/Token：隐私与安全红线。
- ResumeBridge、ATS 自动填写、验证码或提交自动化：不属于本 Skill 的比赛 V1 边界。

## 分数边界

旧评分引擎中的分数被命名为 `job_priority.total`：它表达岗位对既定职业路线、城市、学历和届别条件的优先级。它不读取候选人项目或简历，因此不能声称为 Candidate Job Fit。

第二阶段将以该模块为稳定的岗位侧信号，再独立实现：

1. `candidate_job_fit_score`：真实能力与岗位的匹配，不能靠改简历提高；
2. `resume_fit_score`：A/B 简历对已有能力的呈现，允许通过诚实优化提高。