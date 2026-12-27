---
name: host-manager
description: 分组管理本机 /etc/hosts 与 macOS /etc/resolver 域名 DNS，支持本地与远程订阅规则、Whistle 风格 host:// 目标域名自动解析为 IP、多分组叠加一键切换、域名冲突检测、自动备份、macOS ACL 免密写入授权与 DNS 缓存刷新，并在 Mearl 工具箱中提供图形界面。适用于开发联调、日常/预发/线上环境切换、跨境 ingress host 指向以及单域名独立 DNS 配置。不用于通配符泛域名代理或修改远端设备网络配置。
version: "3.14.1"
install:
  description: 安装 Host 管理 Skill 并注册 hosts 命令和工具箱页面
  command: npx @mearl/setup plugin install mearlhq/mearl --skill host-manager
---

# Host 管理（Host Manager）

通过 `mearl hosts` 或工具箱「Host 管理」页面分组管理本机 `/etc/hosts`。所有托管规则仅写入 `# --- MEARL HOSTS START ---` 与 `# --- MEARL HOSTS END ---` 标记段内，保留系统原有 hosts 内容不覆盖，并在每次写入前自动备份快照。

## 常用命令

```bash
# 查看所有分组、启用状态、域名冲突与当前写入权限
mearl hosts list

# 查看当前生效的系统 /etc/hosts，或查看某个分组内容
mearl hosts show
mearl hosts show "预发环境"

# 创建本地或远程订阅分组（支持 --content、--file、--url、--enabled=true|false）
mearl hosts create "预发环境" --content $'192.0.2.10 staging.example.com\n192.0.2.11 api.example.com' --enabled=true
mearl hosts create "预发环境" --file ./pre.hosts --enabled=true
mearl hosts create "团队公共" --url "https://config.example.com/hosts.txt" --enabled=true

# 启用、禁用或切换分组（自动写入 /etc/hosts 并刷新 DNS 缓存）
mearl hosts enable "预发环境"
mearl hosts disable "预发环境"
mearl hosts toggle "预发环境"

# 编辑或删除分组（支持分组名称或 ID）
mearl hosts edit "预发环境" --content "192.0.2.20 staging.example.com"
mearl hosts delete "预发环境"

# 同步指定或全部远程订阅分组
mearl hosts sync
mearl hosts sync "团队公共"

# 手动重新应用或刷新 DNS 缓存
mearl hosts apply
mearl hosts flush

# 查看或管理 macOS ACL 免密写入授权（同时覆盖 /etc/hosts 与 /etc/resolver）
mearl hosts permission status
mearl hosts permission grant
mearl hosts permission revoke
```

## 支持的规则语法

在任意分组内容中可混用以下三类规则：

```text
# 1. 标准 IP 映射
127.0.0.1 local.example.com

# 2. Whistle 风格 host:// 域名指向（应用时自动 DNS 解析为最新 IP 写入 /etc/hosts）
api.example.com host://edge-us.ingress.example.net
staging.example.com host://edge-eu.ingress.example.net

# 3. macOS 单域名独立 DNS（随分组开关自动写入或清理 /etc/resolver/<domain>）
@resolver staging.example.com 1.1.1.1 8.8.8.8 timeout=4
```

- 当 `host://` 目标域名的 ingress IP 发生变化时，重新运行 `mearl hosts apply` 即可重新解析并刷新 `/etc/hosts`。
- `@resolver` 仅写入带 `# Managed by Mearl Host Manager` 标记的 `/etc/resolver/<domain>` 文件；若检测到用户手工创建的同名 resolver 文件，会自动跳过而不覆盖或删除。

## 权限与安全说明

- **混合提权模式（macOS）**：可运行 `mearl hosts permission grant` 或在工具箱点击「免密授权」，通过系统管理员弹窗为当前用户添加 `/etc/hosts` 的 ACL 写权限（`chmod +a`），之后切换分组无需重复输密码；随时可通过 `mearl hosts permission revoke` 撤销。未开启免密授权时，每次写入自动降级弹出系统管理员密码框。
- **数据存储与备份**：分组配置保存在 `~/.mearl/hosts/profiles.json`（可通过 `MEARL_HOSTS_DIR` 覆盖）；首次写入前保存 `backups/initial.hosts`，后续保留最近 10 份快照。
- **冲突提示**：多个已启用分组将同一域名指向不同 IP 时，系统 `/etc/hosts` 按靠前规则优先生效，CLI 与工具箱均会标出冲突域名与实际生效 IP。
- 未注册时，从当前 Skill 目录执行 `npx @mearl/setup plugin "$SKILL_DIR"` 后重试。
