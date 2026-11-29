# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.1] - 2026-11-29

### Fixed
- 从发布包中移除 `.pyc` / `.pyo` / `.pyd` 字节码；ClawHub 安全扫描无法安全解析打包的 Python 字节码，v1.2.0 因此未通过检查。功能与 v1.2.0 一致。

## [1.2.0] - 2026-11-29

### Added
- `token restore --latest` / `token restore --from <名>` / `token list-backups`：写操作的一等回滚命令，先备份现状再恢复，拒绝路径穿越。
- `doctor`：运行环境自检，输出 8 项结构化检查结果与 `failed` 列表。
- `scripts/test_toolkit.py`：18 个隔离单元测试，覆盖配置失败可见性、原子写入、密钥不泄露、令牌回滚、退出码与 JSON 纯净度。
- SKILL.md 新增按角色分层指南（Level 1–4）、回滚与 CI 契约说明。

### Fixed
- `scripts/token.py` 改名为 `token_manager.py`，消除与 Python 标准库 `token` 同名导致的 import 冲突（该冲突会让 `python3 -m unittest` 在 scripts 目录下直接失败）。
- argparse 用法错误退出码从 2（保留给"检查不完整"）统一为 4。
- `--format json` 下配置缺失错误也输出 JSON 到 stdout，保证机器可解析。
- 回滚参数校验先于文件状态检查，避免非法参数被环境噪音掩盖。

## [1.1.0] - 2026-11-29

### Fixed
- 移除 `full_match` 字段，报告中不再出现完整密钥，仅保留掩码、长度与 SHA-256 指纹。
- 公共 CLI 参数同时支持子命令前后写法，修复文档中所有 `--format` 示例无法运行的问题。
- `--format json` 的 stdout 改为纯 JSON，横幅与诊断信息移至 stderr。
- `--pattern`、`--deep`、`--fix`、`--quiet` 空开关全部接通。
- 消除裸 `except` 造成的 fail-open：读取失败产出 `incomplete` 条目并以退出码 2 结束。
- 令牌轮换与加固改为备份 + 原子写入 + 0600 权限；轮换默认不输出完整令牌。
- 统一 name/version/license 元数据，补齐 SkillHub frontmatter 必填字段。
- 评分按规则 ID 去重，摘要与分数保持一致。

### Added
- 17 条密钥检测规则，新增阿里云、腾讯云、企业微信、钉钉、微信支付、DeepSeek/通义/豆包等国内服务，以及 OpenAI `sk-proj-` 新格式与 AWS `ASIA` 临时凭证。
- 退出码体系（0/1/2/3/4）与 `--list-rules`。
- `references/faq.md`（12 条 FAQ 与反模式）、`references/error-handling.md`（异常分类表与未完成项模板）、`examples/sample-report.md`（占位示例）。
- 深度模式新增配置文件权限检查。

## [1.0.0] - 2026-03-11

### Added
- Initial release
- Security audit module with comprehensive checks
- Secret scanner with pattern detection (API keys, tokens, passwords)
- Access control management (devices, users, channels)
- Token management (status, rotation, validation)
- Security report generation (JSON, Markdown, Table formats)
- Auto-fix capabilities for supported issues
- Internationalization support (English, Chinese)
- Deep scan mode for thorough analysis
- Security scoring system

### Security
- Detection for OpenAI API keys (`sk-*`)
- Detection for Feishu app secrets
- Detection for generic API keys and tokens
- Detection for private keys
- Gateway bind address check
- Token strength validation
- Public IP exposure check

## [0.1.0] - 2026-03-10

### Added
- Project initialization
- Basic design documentation
