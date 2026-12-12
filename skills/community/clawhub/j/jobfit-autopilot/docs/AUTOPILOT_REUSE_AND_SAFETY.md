# JobFit Autopilot：复用与安全边界

本阶段没有重写已有的岗位评分、职业优先级、A/B 简历选择或两类 Fit。`src/jobfit_memory/job_priority.py` 保持复用后的确定性规则；Candidate Fit 与 Resume Fit 继续由现有 Python 模块计算。

从 `apply-workflow` 复用的是经过验证的知识和最小实现：

- `scripts/find_jobs_feishu.py` 的策略：用本机 Chrome 加载官方飞书招聘页，捕获 `/api/v1/search/job/posts` 浏览器响应，而不猜测或直连受签名保护的接口。
- `data/feishu_jobs.json` 的公开岗位字段形状，收敛为 JobFit 的统一 Job schema。
- `scripts/batch_score.py` 的“发现后由既有职业规则排序”流程；实际评分仍调用当前 `job_priority.py`。
- ResumeBridge 的 ATSX 指示器、容器与标签选择器，以及“文件/提交控件、敏感字段、声明字段必须人工处理”的安全边界。

不会复用或读取：旧 Chrome Profile、真实 Profile、真实简历、SQLite 投递记录，或任何验证码/登录状态。`FeishuApplyAdapter` 使用新的本地专用浏览器档案设计；默认不登录、不上传、不填敏感字段、不提交。