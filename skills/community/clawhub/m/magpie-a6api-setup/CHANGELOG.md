# 更新日志

## 1.2.1 — 2026-12-20

- 脚本由 PowerShell（`.ps1`）改写为跨平台 Python 3（`.py`，仅用标准库）：`check.py`、`verify.py`、`list-models.py`、`import-link.py`，新增共用工具 `net_util.py`
- `import-link.py` 默认生成**不带 Key** 的导入链接，在 Magpie 弹窗里粘贴 Key；需要带 Key 时显式加 `--with-key`
- 移除模型名快照 `models.template.json`，模型清单改为 `list-models.py` 实时拉取
- HTTP 请求统一带 User-Agent（可用环境变量 `MAGPIE_SKILL_UA` 覆盖），429 按 Retry-After 自动退避重试；空清单与网络错误给出明确排查提示
- 重写 `docs/接入流程图-小白版.html` 为通用版，删除个人机器相关的余额、Agent 名单、其他服务商与本地路径
- 统一版本号与文档口径（v1.2.1、五步流程），补充客户端配置备份提示与隐私合规提醒
- 中文展示名前加「天涯」：天涯AI大模型接入助手（英文展示名 Tianya AI Model Access Assistant）

## 1.2.0 — 2026-12-20

- 更名「AI 大模型接入助手」（英文名 AI Model Access Assistant）
- 第 4 步改写为 `magpie://import` 导入链接；新增用 `magpie` 命令行连接各 Agent 的说明

## 1.1.0 — 2026-12-19

- 初版：五步接入流程 + 环境体检 / 密钥自检 / 模型清单导出脚本
