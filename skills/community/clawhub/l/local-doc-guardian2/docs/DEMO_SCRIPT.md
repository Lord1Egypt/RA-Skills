# 参赛演示脚本

## 目标

用一个自然语言请求证明 Agent 能发现外发风险、调用本地 Skill，并返回可交付的脱敏副本。

## 演示步骤

1. 在比赛工作区运行 `qoder-local.ps1 skills list`，展示 `local-doc-guardian [Enabled]`。
2. 使用 `qoder-local.ps1` 启动 Qoder，工作目录选择 `local-doc-guardian`；Qoder 的配置、缓存和 Skill 均位于当前 E 盘工作区。
3. 选择 `examples/sample-sensitive.png` 或 `examples/sample-sensitive.pdf`。
4. 输入：

   > 请检查这份文件是否适合发给客户。如果发现手机号、邮箱、凭据或内部密级标记，请生成风险报告和脱敏副本。原文件不能被修改。

5. 展示 Qoder 根据 Skill 指令调用 `scripts\\run.ps1` 的过程。
6. 展示 JSON 结果中的 `high` 风险、5 项命中、页码、掩码值、推荐动作、分阶段耗时和端侧设备。
7. 打开 Markdown 报告，证明没有完整身份证、银行卡或 Token。
8. 打开脱敏图片/PDF，展示敏感文本已被遮盖，最后一行普通文本仍保留。
9. 展示脱敏副本 SHA-256 和“源文件未改动：是”，再用第二次请求展示热启动：服务不重复加载模型。
10. 可选：先执行 `scripts\\run.ps1 --capabilities --format json` 和 `scripts\\run.ps1 --devices --format json`，展示 Agent 能力发现与 Intel 设备探测。
11. 把 JSON 结果交给 `scripts\\consume-result.ps1`，展示审批 Skill 输出 `BLOCK_EXTERNAL_SEND`，证明结果可以被下游 Skill 继续消费。

可在录屏前运行 `scripts\\benchmark.ps1 examples\\sample-sensitive.png 5 -Device AUTO -Json`，记录首次初始化、热调用平均耗时和测试设备；现场机器的真实结果优先。

## 录屏必须包含

- Agent 原始指令
- Skill 入口和返回结果
- 本地服务状态或日志中的 OpenVINO 设备
- 原图与脱敏图对比
- 报告中的人工复核提示
- 不上传云端的说明
- Qoder 的 `local-doc-guardian [Enabled]` 列表与真实回复
