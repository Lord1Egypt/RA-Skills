# 架构说明

## 调用链

```text
Qoder / WorkBuddy / TRAE Work
  -> scripts/run.ps1
  -> scripts/client.py
  -> Windows named pipe（限长 UTF-8 JSON）
  -> scripts/server.py (模型常驻)
  -> OCR -> 检测 -> 风险分级 -> 脱敏 -> 完整性校验 -> 报告
```

Agent 只调用 `scripts/run.ps1`。客户端负责参数校验、启动或连接本地服务、等待模型就绪以及格式化回复；服务端负责加载模型并处理请求。管道只收发最大 2 MiB 的 UTF-8 JSON，不使用 pickle 反序列化不可信消息。

## 为什么使用 Client/Server

OCR 模型初始化成本远高于单次参数解析。将模型保留在服务进程中可以降低连续检查多个文档时的延迟，也符合比赛推荐的 Client/Server 部署方式。

## 数据流

1. 在边界验证文件路径、大小、后缀和内容签名。
2. 图片直接 OCR；PDF 页面先根据页面尺寸做像素预算，再以受限分辨率在内存中渲染后 OCR；文本文件按行读取。
3. 检测器执行高精度模式匹配，并对身份证和银行卡进行校验；自定义正则带执行超时，命中总量设硬上限。
4. 风险报告仅保留掩码值、类型、页码、块编号和原因。
5. 用户明确传入 `--redact` 时才生成脱敏副本，源文件始终只读。
6. 报告记录校验、提取、检测、脱敏和写报告的分阶段耗时，并写入脱敏副本 SHA-256 与源文件未改动状态。

## Agent 能力发现

`scripts/run.ps1 --capabilities --format json` 输出稳定的能力契约，列出支持的
文件类型、报告格式和脱敏能力；`scripts/run.ps1 --devices --format json` 只探测
OpenVINO Runtime 的本地设备，不读取用户文件。这样 QwenWork、WorkBuddy、TRAE
Work 或其它 Agent 主机可以在调用前完成能力发现，现场也能快速展示 CPU/GPU
插件是否可用。

## 本地目录

所有运行数据均位于项目内：

```text
.runtime/
  venv/       Python 环境
  cache/      uv、pip、模型与临时缓存
  logs/       不含原文的运行日志
  pending/    首次安装恢复请求
  outputs/    报告和脱敏文件
```

`run.ps1` 会设置 `UV_CACHE_DIR`、`UV_PYTHON_INSTALL_DIR`、`PIP_CACHE_DIR`、`HF_HOME`、`MODELSCOPE_CACHE`、`TEMP` 和 `TMP`，防止运行资源写入系统盘。
