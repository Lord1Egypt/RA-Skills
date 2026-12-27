---
name: local-ai-app
description: >-
  Build, migrate or verify local AI apps with Python inference and a local Web UI. Use for offline models, CPU/CUDA runtime selection, PyInstaller or conda-pack bundles, and real inference acceptance.
  本地 AI 工具开发、Gradio 迁移、模型缓存与推理、Windows 整合包首启排障和真实模型验收。
metadata:
  version: "1.0.3"
  author: rockbenben
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/local-ai-app
    files:
      - references/**
      - scripts/**
      - tests/**
      - evals/evals.json
---

# 本地 AI 应用开发与交付

先沿用户实际入口追踪一条路径，记录启动器、解释器或冻结程序、模型来源、计算设备、输入和输出。确认用户要建议、实现、排障还是验收，只执行相关步骤。纯云 API、一般网页国际化、无推理逻辑的桌面壳走各自项目流程。

## 根据问题选入口

| 任务 | 先确认 | 操作指南 |
| --- | --- | --- |
| 接入上游、拆分 UI | 最小可运行推理调用和迁移收益 | [架构与迁移](references/architecture.md) |
| 模型找不到、重复下载 | 首启和重启各自解析到的路径 | [模型管理](references/model-management.md) |
| 卡住、并发、设备错误 | 真正执行前向的设备和队列状态 | [推理与任务](references/inference.md) |
| 进度、语言与错误提示 | 请求、状态和组件语言是否一致 | [前端与多语言](references/frontend-i18n.md) |
| 开发正常、解压失败 | 实际启动器及依赖来源 | [Windows 整合包](references/windows-packaging.md) |
| CI、分卷、校验与重试 | 原始提交和预期资产清单 | [发布](references/release.md) |
| 首启、真实推理、回归 | 具体归档、模型和可验证输出 | [验收](references/acceptance.md) |

## 执行边界

- 优先读项目约定、锁文件、启动器和现有验证脚本。修改前记录复现输入，修改后从同一入口重跑。保留上游源码、用户数据和开发环境。
- 验收用自有测试素材、独立目录和端口。先估算下载与解压空间。已有模型可复制到临时缓存，标明复用；空缓存下载另测。模型下载会联网，按用户授权和项目来源执行。
- 配套脚本使用 Python 3.10+ 标准库。从技能目录解析脚本绝对路径，目标路径显式传入。先核对来源再执行应用或导入模块。脚本失败保留错误和阶段，缺少适用环境时标明未验证。
- 报告逐项写明版本或提交、变体、入口、模型来源、观测结果和未覆盖范围。给出可复查的命令与输出指标，隐去私有路径、音视频内容和密钥。建议和实际修改分开。发布、推送、删历史资产需要对应授权。
