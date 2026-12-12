# OpenClaw Security Toolkit

OpenClaw 本地安全管家：审计配置、扫描暴露密钥、检查访问权限、管理令牌、生成报告。

- 版本：**v1.2.2**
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

# 查看当前生效规则（含 ID / 名称 / 级别 / 来源）
python3 "$SKILL_DIR/scripts/main.py" scan --list-rules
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
  1) echo "发现风险（含高分+高危项）" ;;
  2) echo "用法/输入错误" ;;
  3) echo "配置错误" ;;
  4) echo "检查不完整，需人工确认" ;;
esac
```

`--format json` 的 stdout 是纯 JSON，横幅与诊断走 stderr，可直接被 `jq` 消费。

## 命令参考

| 命令 | 作用 | 常用参数 |
|---|---|---|
| `status` | 快速分数概览 | `--format json` |
| `audit` | 配置/访问/生命周期检查 | `--deep`、`--fix` |
| `scan` | 密钥扫描（17 条规则，规则文件已接通） | `--deep`、`--pattern`、`--path`、`--list-rules` |
| `access` | 设备/用户/频道权限清单 | `list`、`devices`、`users` |
| `token` | 令牌状态、轮换与回滚 | `status`、`rotate --yes`、`--length`（≥8）、`restore --latest`、`restore --from <名>`、`list-backups` |
| `report` | 汇总审计 + 扫描报告 | `--format json\|md\|table`、`-o` |
| `harden` | 加固检查与修复 | `--fix`、`--dry-run` |
| `doctor` | 环境与配置自检（写操作前建议先跑） | `--format json` |

公共参数 `--format / --lang / --quiet / --verbose / --output` 在子命令前后都可用。与 SKILL.md 的命令表保持一致。

### 逐命令输入 / 输出参数表

| 命令 | 位置参数 | 主要选项 | 输入来源 | 输出（JSON 关键字段） | 成功退出码 |
|---|---|---|---|---|---|
| `status` | 无 | `--format` | `~/.openclaw/openclaw.json` | `score/status/critical/high/medium/low/incomplete` | 0/1/4 |
| `audit` | 无 | `--deep`、`--fix`、`--format` | 配置、devices/、credentials/ | `score/findings[]/summary/incomplete` | 0/1/3/4 |
| `scan` | 无 | `--deep`、`--pattern`、`--path`、`--list-rules`、`--format` | 指定路径或 `~/.openclaw/` | `findings[]/scanned_files/skipped[]/summary` | 0/1/4 |
| `access` | `list`/`devices`/`users` | `--format`、`--verbose` | devices/、credentials/ | `devices`/`channels`、`errors[]`、`incomplete` | 0/4 |
| `token` | `status`/`rotate`/`restore`/`list-backups` | `--yes`、`--length`（≥8）、`--latest`、`--from`、`--format` | 配置 + 备份 | `exists/length/strength` 或 `new_token_masked/backup_path/rollback` | 0/1/2/3 |
| `report` | 无 | `--deep`、`--format`、`-o` | 审计 + 扫描 | `score/summary/audit_findings[]/secrets_findings[]/secrets_skipped[]` | 0/1/4 |
| `harden` | 无 | `--fix`、`--dry-run`、`--format` | `run_audit()` | `fixes_applied[]/fixes_skipped[]/manual_actions[]/errors[]` | 0/3 |
| `doctor` | 无 | `--format` | 运行环境与技能配置 | `ok/checks[]/failed[]/summary` | 0/4 |

`--lang en|zh` 影响 audit/scan/report/status/access 的标题与结论性文案（table/md）；JSON 结构键名固定为英文。扫描规则以内置 17 条为底，合并 `config/rules.json` 的 `rules.secrets`（同 ID 覆盖、缺键补齐、新 ID 追加），可用 `scan --list-rules` 查看来源。

## 输出与退出码

| 退出码 | 含义 | CI 处置 |
|---:|---|---|
| 0 | 检查完成，未发现风险（无 critical/high） | 通过 |
| 1 | 检查完成但发现风险；按最高风险级别判定，高分 + 高危项也为 1 | 告警 / 失败 |
| 2 | 用法或输入错误（argparse、`--length` 非法等） | 修正调用 |
| 3 | 配置缺失或损坏，无法继续 | 修复配置 |
| 4 | 检查不完整（含扫描触及上限、读取失败），结果不可判定为安全 | 人工确认，不得放行 |

报告中的密钥只以掩码 + SHA-256 前 12 位指纹呈现，不输出完整值。

## 安全与权限

- 只读命令不修改任何文件。
- `token rotate --yes` 与 `harden --fix` 会修改 `~/.openclaw/openclaw.json`，执行前自动备份并原子替换，失败不影响原文件。用 `token restore --latest` 一键回滚（回滚前会再次备份当前配置）。

## 开发与测试

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest scripts.test_toolkit   # 32 个隔离测试，不碰真实 ~/.openclaw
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

- `references/faq.md` — 14 条常见问题与反模式
- `references/error-handling.md` — 异常分类表、降级策略、未完成项模板
- `references/security-best-practices.md` — 配置加固建议
- `examples/sample-report.md` — 输出示例
