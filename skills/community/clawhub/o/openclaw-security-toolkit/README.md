# OpenClaw Security Toolkit

OpenClaw 本地安全管家：审计配置、扫描暴露密钥、检查访问权限、管理令牌、生成报告。

- 版本：**v1.2.1**
- 依赖：Python 3.6+，仅标准库，无需联网
- 许可：MIT（原始项目作者 hkall，ClawHub）

## 目录

1. [快速开始](#快速开始)
2. [分场景指南](#分场景指南)
3. [命令参考](#命令参考)
4. [输出与退出码](#输出与退出码)
5. [安全与权限](#安全与权限)
6. [项目结构](#项目结构)
7. [文档索引](#文档索引)

## 快速开始

```bash
SKILL_DIR=/path/to/openclaw-security-toolkit

python3 "$SKILL_DIR/scripts/main.py" status
python3 "$SKILL_DIR/scripts/main.py" audit --format json
python3 "$SKILL_DIR/scripts/main.py" scan --deep
```

`{baseDir}` 是 Agent 占位符，替换为技能包绝对路径即可。

## 分场景指南

### 开发者：本地自查

```bash
# 快速状态 + 完整审计
python3 "$SKILL_DIR/scripts/main.py" status
python3 "$SKILL_DIR/scripts/main.py" audit --deep

# 扫描项目目录里的密钥（可指定任意路径，不必先装 OpenClaw）
python3 "$SKILL_DIR/scripts/main.py" scan --path ./config --format md -o scan.md

# 查看内置规则
python3 "$SKILL_DIR/scripts/main.py" --list-rules
```

### 管理员：加固与令牌管理

```bash
# 先看会改什么，不实际写入
python3 "$SKILL_DIR/scripts/main.py" harden --dry-run

# 确认后执行自动修复（自动备份配置）
python3 "$SKILL_DIR/scripts/main.py" harden --fix

# 轮换令牌（需显式确认，只显示掩码）
python3 "$SKILL_DIR/scripts/main.py" doctor --format json      # 写操作前体检
python3 "$SKILL_DIR/scripts/main.py" token rotate --yes
python3 "$SKILL_DIR/scripts/main.py" token restore --latest    # 需要时一键回滚

# 重启使改动生效
openclaw gateway restart
```

加固只自动处理「认证模式」与「令牌强度」两项；网关绑定地址、频道白名单、插件白名单等需要人工处理。

### CI / 定时任务

```bash
python3 "$SKILL_DIR/scripts/main.py" audit --format json > security.json
case $? in
  0) echo "安全" ;;
  1) echo "发现风险" ;;
  2) echo "检查不完整，需人工确认" ;;
  3) echo "配置错误" ;;
  4) echo "用法错误" ;;
esac
```

`--format json` 的 stdout 是纯 JSON，横幅与诊断走 stderr，可直接被 `jq` 消费。

## 命令参考

| 命令 | 作用 | 常用参数 |
|---|---|---|
| `status` | 快速分数概览 | `--format json` |
| `audit` | 配置与访问检查 | `--deep`、`--fix` |
| `scan` | 密钥扫描（17 条规则） | `--deep`、`--pattern`、`--path`、`--list-rules` |
| `access` | 设备/频道权限 | `list`、`devices`、`users` |
| `token` | 令牌状态/轮换 | `status`、`rotate --yes`、`--length` |
| `report` | 汇总报告 | `--format`、`-o` |
| `harden` | 加固 | `--fix`、`--dry-run` |

公共参数 `--format / --lang / --quiet / --verbose / --output` 在子命令前后都可用。

## 输出与退出码

| 退出码 | 含义 |
|---:|---|
| 0 | 检查完成，未发现风险 |
| 1 | 检查完成，发现风险 |
| 2 | 检查不完整，结果不可判定为安全 |
| 3 | 配置错误，无法继续 |
| 4 | 参数用法错误 |

报告中的密钥只以掩码 + SHA-256 前 12 位指纹呈现，不输出完整值。

## 安全与权限

- 只读命令不修改任何文件。
- `token rotate --yes` 与 `harden --fix` 会修改 `~/.openclaw/openclaw.json`，执行前自动备份并原子替换，失败不影响原文件。用 `token restore --latest` 一键回滚（回滚前会再次备份当前配置）。

## 开发与测试

```bash
cd scripts && python3 -m unittest test_toolkit -v   # 18 个隔离测试，不碰真实 ~/.openclaw
```
- 工具无任何网络请求；报告与日志请按敏感材料保管。

## 项目结构

```text
scripts/        CLI 与检查模块（main/audit/scanner/token/access/report/harden/utils）
config/         扫描配置、评分权重、中英文文案
references/     最佳实践、FAQ、异常处理
examples/       示例报告（占位数据）
SKILL.md        Agent 使用说明与触发规则
skill-card.md   发布卡片与风险声明
```

## 文档索引

- `references/faq.md` — 12 条常见问题与反模式
- `references/error-handling.md` — 异常分类表、降级策略、未完成项模板
- `references/security-best-practices.md` — 配置加固建议
- `examples/sample-report.md` — 输出示例
