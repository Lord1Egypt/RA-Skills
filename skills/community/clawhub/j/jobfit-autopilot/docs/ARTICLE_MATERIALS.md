# JobFit Autopilot｜文章素材包

## 产品一句话

基于 OpenVINO 本地 AI 的求职决策、岗位匹配、简历优化、长期 Career Memory 与 ATS 投递协作 Skill。

## 用户痛点

- 不知道自己的真实能力更适合哪些岗位方向。
- JD 数量大，无法逐个做可解释的筛选。
- “人适不适合岗位”与“简历有没有表达好”常被混成一个分数。
- 每次投递重复改简历，且容易为了关键词夸大事实。
- 投递、面试和拒绝反馈没有成为长期成长数据。

## 完整工作流

`Discover → Match → Optimize → Apply → Remember → Learn`

发现官方岗位 → 解析 JD → 计算 Candidate Fit 与 Resume Fit → 给出仅基于真实事实的优化建议 → 准备申请产物 → ATS 人机协作 → SQLite 记录状态/反馈 → career summary 给出方向与缺口。

## 架构

`WorkBuddy → JobFit Skill → localhost → OpenVINO/Qwen2.5-1.5B-Instruct INT4 → deterministic JobFit engine → SQLite Memory → Apply Router → Feishu / Beisen`

## OpenVINO 信息

- 模型：`OpenVINO/Qwen2.5-1.5B-Instruct-int4-ov`
- INT4，下载约 936 MB。
- Runtime：OpenVINO / `openvino-genai`。
- 已验证设备：Intel Core i7-13700K CPU。
- 冷分析约 18.71 秒，热分析约 13.50 秒，RSS 约 2.39 GB。
- 云模型 API 不承担核心本地 AI 流程。

## Candidate Fit / Resume Fit 设计

- Candidate Fit：只读取真实 Candidate Profile。简历重写不会虚假上涨。
- Resume Fit：衡量当前 A/B 简历是否表达了已存在的相关事实。
- 规则输出 matched、partial、no-evidence、missing，避免黑箱分数。
- 本地 LLM 只做语义解析与解释；确定性引擎负责评分。

## Memory 设计

SQLite 保存 jobs、analyses、applications、feedback；分析记录 Profile/Resume version、hash 与 parent analysis，用于追踪“同一真实能力、不同简历表达”的变化。

## 商汤真实 Live Test 已达到的阶段

- 从商汤官方校招发现真实岗位。
- 恢复人工完成的登录态，进入真实申请页面。
- 仅从私有 Resume Registry 选择 Version B PDF 并校验 SHA-256。
- 进行 canonical profile 自动填充。
- 进行 Required Field Audit、Semantic Audit 与 unexpected-content protection。
- 在人工确认前安全暂停；**没有自动提交真实岗位。**

## Beisen 能力

公开岗位发现、详情解析与 dry-run 已验证；尚不填表、上传或提交。

## 测试

发布版本 **42 tests passed**，覆盖匹配、Memory、Router、Required/Semantic Audit、异常内容保护、浏览器 session 与 pause/resume。

## 当前限制

- Feishu 为 Beta / Human-in-the-loop，不承诺覆盖所有飞书站点。
- Moka 尚未实现。
- 验证码、扫码、敏感字段、声明和最终提交由用户完成。
- 不支持全平台无人值守投递。

## 后续路线

在保持事实审计与人工安全边界的前提下，扩展更多 ATS Adapter、增加更完整的定制 DOCX/PDF 产物，以及基于更长历史数据的 Career Memory 分析。