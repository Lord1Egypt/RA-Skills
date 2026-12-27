# ClawHub CLI 高级操作参考

## 适用场景

本参考文档仅在用户需要执行以下高级操作时使用：

- 登录 ClawHub：`clawhub login`
- 查看当前用户：`clawhub whoami`
- 发布 skill：`clawhub publish <path>`
- 强制更新 skill：`clawhub update --all --force`
- 批量 list 已安装 skills：`clawhub list`

> **日常搜索/安装 skill 不走这里**，请使用 `cm-skill-center` 主流程。

---

## 安装 CLI

```bash
npm i -g clawhub
```

## 认证（发布前必须）

```bash
clawhub login
clawhub whoami
```

## 命令速查

| 命令 | 说明 |
|------|------|
| `clawhub search "<keyword>"` | 搜索 skills（日常搜索建议用 `cm-skill-center` HTTP API） |
| `clawhub install <skill>` | 安装 skill（可选 `--version 1.2.3`） |
| `clawhub update <skill>` | 更新 skill（可选 `--version`；`--all` 全部更新；`--force` 强制） |
| `clawhub list` | 列出已安装 skills |
| `clawhub publish <path>` | 发布 skill |

## 使用示例

### 搜索

```bash
clawhub search "postgres backups"
```

### 安装

```bash
clawhub install my-skill
clawhub install my-skill --version 1.2.3
```

### 更新

```bash
clawhub update my-skill
clawhub update my-skill --version 1.2.3
clawhub update --all
clawhub update --all --no-input --force
```

### 发布

```bash
clawhub publish ./my-skill --slug my-skill --name "My Skill" \
  --version 1.2.0 --changelog "Fixes + docs"
```

## 配置说明

| 配置项 | 说明 |
|--------|------|
| Registry | 默认 `https://clawhub.com`；可通过 `CLAWHUB_REGISTRY` 或 `--registry` 覆盖 |
| 工作目录 | 默认当前目录（fallback OpenClaw workspace）；安装目录 `./skills` |
| 更新机制 | hash 匹配本地文件，解析对应版本，升级到 latest（除非指定 `--version`） |

## 常见问题

| 问题 | 解决方案 |
|------|----------|
| 安装失败 | 检查网络连接，确认 registry 可访问 |
| 发布权限不足 | 先执行 `clawhub login` 认证 |
| 版本冲突 | 使用 `--force` 强制覆盖 |
