# 外发密盾 Local Doc Guardian

面向 Qoder、WorkBuddy、TRAE Work 等生产力 Agent 的本地文档外发风险检查与脱敏 Skill。

它使用 OpenVINO 在本机运行 PP-OCRv4，对图片、扫描件和 PDF 执行 OCR；随后识别身份证号、手机号、邮箱、银行卡号、凭据和密级标记，生成仅包含掩码值的审计报告，并可创建新的脱敏副本。源文件不会被覆盖，内容不会上传云端。

当前候选版本为 v0.3.1：除风险处置建议、分阶段耗时、文本块/页数、脱敏副本 SHA-256 与源文件未改动证据外，能力发现还返回输入/输出契约和下游动作，方便办公 Agent 生成稳定工具调用。

## 当前目标

- 图片与 PDF OCR
- 文本、Markdown、CSV、JSON 和日志扫描
- 敏感信息校验、去重与风险分级
- 图片、PDF 和纯文本脱敏输出
- Windows Agent 固定入口 `scripts\run.ps1`
- 常驻本地模型服务，避免重复加载
- Markdown 与 JSON 双格式报告

## 快速使用

```powershell
cd local-doc-guardian
scripts\run.ps1 "examples\sample-sensitive.txt" --redact
```

首次运行会在当前项目的 `.runtime` 目录创建 Python 环境、缓存和日志，不会把模型或依赖下载到 C、D 盘。

常用命令：

```powershell
# 只检查
scripts\run.ps1 "C:\path\to\document.pdf"

# 检查并生成脱敏副本
scripts\run.ps1 "C:\path\to\document.pdf" --redact

# JSON 输出，便于 Agent 解析
scripts\run.ps1 "C:\path\to\document.png" --redact --format json

# 服务状态与关闭
scripts\run.ps1 --health
scripts\run.ps1 --shutdown

# 能力发现与端侧设备探测
scripts\run.ps1 --capabilities --format json
scripts\run.ps1 --devices --format json
```

## 安全边界

- 默认最大文件 50 MiB、策略文件 1 MiB、PDF 最多 100 页。
- 只处理白名单文件扩展名，并校验图片/PDF 实际内容。
- 图片最大 2500 万像素；PDF 单页渲染最多 2000 万像素、单文件累计最多 2.5 亿像素。
- `--min-confidence` 会逐次传入 OCR；自定义正则带超时和命中上限。
- 本地管道只收发限长 JSON，不反序列化不可信 Python 对象。
- 日志、控制台和报告不记录完整敏感值。
- 所有输出写入独立目录，不覆盖源文件。
- PDF 使用 PyMuPDF redaction 删除命中区域，而不是仅绘制可移除的遮罩层。
- “未发现”不等于绝对安全，报告会保留人工复核提示。

## 项目文档

- [架构说明](docs/ARCHITECTURE.md)
- [安全设计](docs/SECURITY.md)
- [AUTO 基准记录](docs/BENCHMARK_AUTO_20260904.md)
- [Agent 宿主接入契约](docs/AGENT_INTEGRATION.md)
- [决赛要求验收](docs/REQUIREMENTS_AUDIT_20260905.md)
- [参赛提交清单](docs/SUBMISSION.md)

## 许可与模型

项目代码采用 Apache-2.0 许可。OCR 模型与预处理来自 RapidOCR/PP-OCRv4，对应资源采用 Apache-2.0 许可；具体来源、版本与本地修改见 `THIRD_PARTY_NOTICES.md`。
