# OpenClaw Security Guard 安全管家

## 基本信息

- **名称**: openclaw-security-toolkit
- **版本**: v1.2.2
- **描述**: OpenClaw 用户的安全管家，审计配置、扫描敏感信息、管理权限
- **发布时间**: 2026-03-11
- **最近更新**: 2026-12-02
- **作者**: hkall（原始项目），SkillHub 社区维护
- **许可证**: MIT

## 核心功能

- 🔍 **安全审计** — 全面的安全配置检查，一键发现风险
- 🔐 **敏感信息扫描** — 17 条规则，覆盖国内外主流服务密钥
- 👥 **访问控制** — 管理设备、用户和权限
- 🔑 **令牌管理** — 轮换和验证令牌，自动备份
- 📊 **安全报告** — 生成详细的安全报告，密钥仅掩码显示
- 🛡️ **安全加固** — 应用安全最佳实践，可试运行

## 安全检查项

| 类别 | 检查内容 |
|------|----------|
| 配置安全 | Gateway 绑定地址、认证模式、Token 强度、文件权限、Tailscale、插件白名单 |
| 敏感信息 | OpenAI/飞书/阿里云/腾讯云/企业微信/钉钉/微信支付/国内模型服务密钥 |
| 访问控制 | 设备配对、频道 allowFrom、执行审批、频道凭据生命周期、模型/API Key 生命周期 |
| 运行安全 | 配置文件权限、检查完整性、失败可见性、10,000 文件 / 20 MB 扫描上限 |

## 使用示例

```bash
SKILL_DIR=/path/to/openclaw-security-toolkit

python3 "$SKILL_DIR/scripts/main.py" audit --format json
python3 "$SKILL_DIR/scripts/main.py" scan --deep --pattern 'AKIA'
python3 "$SKILL_DIR/scripts/main.py" report --format md -o security.md
python3 "$SKILL_DIR/scripts/main.py" token rotate --yes
python3 "$SKILL_DIR/scripts/main.py" access devices
python3 "$SKILL_DIR/scripts/main.py" harden --fix
```

## 输出格式

- **table** — 表格格式（默认）
- **json** — 纯 JSON（stdout，可直接 jq）
- **md** — Markdown 格式

## 退出码

0 安全 / 1 发现风险（含高分+高危项）/ 2 用法或输入错误 / 3 配置错误 / 4 检查不完整

退出码按最高风险级别判定：存在 critical/high 即返回 1。`2` 与 `4` 都不得当作通过。

## 语言支持

- 中文 (zh)
- English (en)

根据系统语言自动选择，也支持 `--lang` 指定。

## 更新记录

### v1.2.2 (2026-12-02)
- 按 SkillHub 评测逐条修复：退出码契约、规则文件加载、`scan --list-rules`、`access devices/users`、令牌长度校验、读取失败返回码、i18n 生效、扫描规模上限、生命周期检查
- 文档中文化并对齐命令表/退出码表；单元测试 18 → 32 个

### v1.2.1 (2026-11-29)
- 移除包内 Python 字节码，满足 ClawHub 安全扫描要求
- 功能与 v1.2.0 一致

### v1.2.0 (2026-11-29)
- 修复报告中密钥明文泄露
- 修复 CLI 参数与 JSON 输出污染
- 新增国内云服务密钥规则与异常可见性
- 新增 FAQ、错误处置文档与示例报告

### v1.0.0 (2026-03-11)
- 初始版本发布
- 支持中英文界面
- 完整的安全审计功能

## 许可证

MIT License
