# LinkedIn数据助手任务链路

按用户目标和已有输入选择对应入口，仅补取任务必要字段，不机械遍历所有命令。

## 招聘关键词 → 详情 → 岗位要求分析

1. search_linkedin_jobs，request={keyword:"用户岗位关键词"}，读取 data.result[]。
2. 搜索已有岗位描述够用就直接整理，不机械逐个查详情。
3. 需补充字段时选真实 job_uid 调用 get_linkedin_job_detail，request={jobId:"实际job_uid"}。
4. 按岗位整理职责、任职要求、地点、公司和实际公开薪资；未返回的薪资记未返回，保留货币与周期，不将样本当全行业统计。

## 公司背景调研

从真实公司页链接提取 company 标识，调用 get_linkedin_company_profile。整理公司介绍、行业、展示规模、官网及总部。employees／updates／similar 只作为接口附带样本，不自动批量展开员工个人主页。

## 个人主页

用户给 /in/ 公开链接时提取 username 调用 get_social_user_profile，platform=linkedin；读取实际履历字段。仅处理任务需要的公开职业信息，不猜联系信息，也不以头像、姓名等推断敏感属性。
