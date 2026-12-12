# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.2] - 2026-12-02

### Fixed
- 退出码契约：`_exit_for` 改为按最高风险级别判定，存在 critical/high 即返回 1，不再只看总分；明确 `2=用法/输入错误`、`4=检查不完整`（v1.2.0 曾把用法错误改为 4，本版按评测要求对调），并统一 SKILL.md / README.md / FAQ / error-handling.md / skill-card.md / CHANNELLOG.md 的说明。
- `config/rules.json` 真正接通：扫描以内置 17 条为底加载并合并该文件，同 ID 覆盖、缺键补齐、新 ID 追加；文件已同步为当前 17 条规则。
- `scan --list-rules` 已在 scan 子命令注册，输出 ID/名称/级别/来源。
- `access devices` / `access users` 子命令真正生效；读取 paired/pending/allowFrom 失败时写入 `errors[]` 并返回退出码 4，不再静默成功。
- `token rotate --length` 增加最小值校验（≥8），非法值由 argparse 以退出码 2 拒绝且不写配置；`rotate_token()` 增加防御性校验。
- i18n 真正生效：`--lang` 影响 audit/scan/report/status/access 的标题与结论性文案（table/md），补齐 en/zh 缺失键；JSON 结构键名保持英文。
- 深度扫描实施 10,000 文件 / 20 MB 单文件上限；跳过项写入 `skipped[]` 并产出 `SCAN006` 检查未完成项。
- 访问审计补充频道与模型/API Key 生命周期检查；配置不可读时明确标记 `coverage: not_covered`。

### Changed
- `references/security-best-practices.md` 全文中文化；README 与 SKILL.md 命令表、退出码表对齐；补逐命令输入输出参数表与更多自然语言触发同义词。
- 单元测试从 18 个扩充到 32 个，覆盖上述全部修复点。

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
