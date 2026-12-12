# Agentic PC Skills 总决赛路演底稿

作品：外发密盾（Local Doc Guardian）  
一句话：文件离开电脑前，先过一道本地安全门。

## 90 秒 Demo 主线

1. **痛点（0–12 秒）**：合同、截图和日志里，手机号、邮箱、凭据经常藏在角落；把文件上传云端检查又扩大了暴露面。
2. **一句指令（12–22 秒）**：在 QwenWork / WorkBuddy / TRAE Work 中输入“检查这份文件是否适合外发，发现风险就生成脱敏副本”。Agent 调用 `scripts\\run.ps1`。
3. **端侧执行（22–40 秒）**：展示 `--devices --format json` 的本地设备信息，再展示扫描结果中的 `PP-OCRv4 via OpenVINO`、`AUTO/CPU`、页数、文本块和分阶段耗时。
4. **风险闭环（40–58 秒）**：结果给出 `high`、命中类型、掩码值和可执行建议：“不要直接外发；先生成脱敏副本并完成人工复核”。
5. **安全交付（58–76 秒）**：展示脱敏 PDF/图片，报告里的脱敏副本 SHA-256，以及“源文件未改动：是”。
6. **Agent 可组合性（76–90 秒）**：展示 `--format json` 输出可被后续归档、审批或摘要 Skill 继续消费；`--capabilities` 为宿主提供稳定能力契约。

## 现场命令

```powershell
# 能力发现，不启动 OCR 模型
scripts\\run.ps1 --capabilities --format json

# Intel 设备探测，不读取用户文件
scripts\\run.ps1 --devices --format json

# 主演示：图片/PDF 检查并生成新副本
scripts\\run.ps1 examples\\sample-sensitive.pdf --redact --format json
```

## 可展示的真实结果

| 项目 | 当前本机结果 |
| --- | --- |
| OpenVINO | 2025.4.1 |
| 可用插件 | CPU、GPU |
| 默认策略 | AUTO，插件不可用时回退 CPU |
| 合成图片热调用 | 约 590 ms（3 次平均，含 CLI 往返） |
| 合成 PDF 热调用 | 约 599 ms（3 次平均，含 CLI 往返） |
| 自动化测试 | 17 项通过 |
| 输出 | JSON + Markdown 报告、可选脱敏副本 |

完整复现记录见 [`BENCHMARK_AUTO_20260904.md`](BENCHMARK_AUTO_20260904.md)；现场以 Intel Core Ultra 机器实测值为准。

现场展示时应在参赛 Intel Core Ultra 机器上重新执行 `scripts\\benchmark.ps1`，把表格中的耗时替换为现场实测值；不要把不同机器的结果混写。

## 评委问答要点

### 为什么不用云端大模型？

安全门本身处理的就是敏感文件，所以 OCR、规则识别、报告和脱敏都在本机完成。Hybrid AI 的边界是：敏感识别与最终脱敏留在端侧，只有用户明确授权的非敏感结果才交给其它 Agent 做摘要或协同。

### OpenVINO 在哪里发挥作用？

PP-OCRv4 的检测、方向分类和识别模型通过 OpenVINO Runtime 编译，默认请求 `AUTO`，由运行时选择本机插件；服务启动时只加载一次模型，连续请求复用常驻进程。

### 如何证明“打码”不是盖黑框？

PDF 使用 PyMuPDF redaction annotation 并执行 `apply_redactions()`，再提取输出文本确认命中内容已移除；图片按 OCR 坐标覆盖命中文本块；源文件只读，报告提供输入和输出哈希。

### 会不会误报或漏报？

身份证使用日期与校验位验证，银行卡使用 Luhn 校验；OCR 置信度可按请求调整；低置信度或未命中都保留人工复核提示，不把规则结果包装成绝对安全。

### 能否被其它 Skill 调用？

宿主只需要执行固定入口并解析 JSON。`--capabilities` 给出支持格式、报告和脱敏能力；扫描结果包含稳定的风险等级、推荐动作、报告路径和哈希，后续审批、归档或摘要 Skill 可以直接消费。

## 备赛前最后核对

- [ ] 在现场 Intel Core Ultra 机器执行 `--devices` 和 `benchmark.ps1`，记录真实设备与耗时。
- [ ] 用 QwenWork、WorkBuddy、TRAE Work 或豆包办公至少完成一次真实 Demo，并保存无私人信息截图/录屏。
- [ ] 更新 ModelScope Skills 包到 v0.3.0，确认公开链接可匿名访问。
- [ ] 9 月 18 日前完成 slides；9 月 22–23 日携带离线样例、安装包和回滚副本。
