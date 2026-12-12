# OpenClaw 安全最佳实践

本文档面向 OpenClaw 用户，给出可直接落地的安全配置建议。所有建议均可用本工具本地验证，无需联网。

## 1. Gateway 安全

### 1.1 绑定地址

**推荐**：`loopback`（默认）
**避免**：`0.0.0.0`（暴露到所有网络接口）

```json
{
  "gateway": {
    "bind": "loopback"
  }
}
```

### 1.2 认证

务必开启令牌认证：

```json
{
  "gateway": {
    "auth": {
      "mode": "token",
      "token": "${OPENCLAW_GATEWAY_TOKEN}"
    }
  }
}
```

**令牌要求**：
- 至少 32 个字符（本工具 `token rotate --length` 强制最小 8，默认 32）
- 混合大小写、数字与特殊字符
- 每 90 天轮换一次

### 1.3 远程访问

需要远程访问时使用 Tailscale VPN，而不是把端口直接暴露公网：

```json
{
  "gateway": {
    "tailscale": {
      "mode": "on"
    }
  }
}
```

**收益**：连接加密、不暴露公网端口、可通过 Tailscale 管理端做访问控制。

---

## 2. 密钥管理

### 2.1 不要把密钥写进配置文件

**错误做法**：
```json
{
  "models": {
    "providers": {
      "openai": {
        "apiKey": "sk-xxxxx"
      }
    }
  }
}
```

**正确做法**：使用环境变量引用
```bash
export OPENAI_API_KEY="sk-xxxxx"
```

本工具的 `CFG007` / `ACC004` 检查会扫描配置中的明文凭据字段（只报告字段名，不报告值）；配置不可读时会明确标记「未覆盖」。

### 2.2 应重点检查的文件

- `~/.openclaw/openclaw.json`
- `~/.openclaw/.env`
- `~/.openclaw/credentials/`

扫描上限为 10,000 个文件、单文件 20 MB；超出会在报告中标记 `skipped`，不会静默跳过。

### 2.3 重点识别的密钥格式

| 格式 | 风险级别 |
|---|---|
| `sk-*` / `sk-proj-*` (OpenAI) | 严重 |
| `AKIA*` / `ASIA*` (AWS) | 严重 |
| `LTAI*` (阿里云 AccessKey ID) | 严重 |
| `AKID*` (腾讯云 SecretId) | 严重 |
| 企业微信 / 钉钉机器人 Webhook | 高危 |
| `cli_*` (飞书 App ID) | 中危 |
| `-----BEGIN PRIVATE KEY-----` | 严重 |

---

## 3. 访问控制

### 3.1 设备管理

定期复核已配对设备，注意 `access devices` 读取失败会返回退出码 4，不要把它误读为「没有设备」：

```bash
python3 "$SKILL_DIR/scripts/main.py" access devices
```

移除不用的设备：

```bash
# 编辑 ~/.openclaw/devices/paired.json，删除对应条目后重启网关
openclaw gateway restart
```

### 3.2 频道权限

为每个频道配置用户白名单：

```json
// ~/.openclaw/credentials/feishu-default-allowFrom.json
{
  "version": 1,
  "allowFrom": [
    "ou_xxxxx"
  ]
}
```

用 `access users` 查看清单；读不到时会以 `errors[]` + 退出码 4 明示，而不是返回空列表。

### 3.3 执行审批

启用敏感命令的执行审批：

```json
// ~/.openclaw/exec-approvals.json
{
  "version": 1,
  "defaults": {
    "requireApproval": true
  }
}
```

---

## 4. 网络安全

### 4.1 端口暴露

**默认配置（安全）**：
- 端口：18789
- 绑定：loopback（127.0.0.1）
- 访问：仅本机

**远程访问方式对比**：

| 方式 | 安全性 | 复杂度 |
|---|---|---|
| Tailscale | 高 | 低 |
| SSH 隧道 | 高 | 中 |
| 公网 IP 直连 | 低 | 低 |

### 4.2 防火墙规则

如果确实需要暴露网关，限制来源 IP：

```bash
# 仅允许特定 IP
sudo ufw allow from 192.168.1.100 to any port 18789

# 或使用 iptables
sudo iptables -A INPUT -p tcp --dport 18789 -s 192.168.1.100 -j ACCEPT
```

---

## 5. 监控与审计

### 5.1 定期安全审计

建议每周运行：

```bash
python3 "$SKILL_DIR/scripts/main.py" audit --deep
```

退出码 `1`（发现风险）或 `4`（检查不完整）都要处理，不能直接当作通过。

### 5.2 日志复核

定期检查日志：

```bash
tail -f ~/.openclaw/logs/gateway.log
```

### 5.3 令牌轮换

每 90 天轮换一次；工具会自动备份、原子写入并只显示掩码：

```bash
python3 "$SKILL_DIR/scripts/main.py" token rotate --yes --length 32
python3 "$SKILL_DIR/scripts/main.py" token restore --latest   # 需要时回滚
openclaw gateway restart
```

---

## 6. 事件响应

### 6.1 怀疑已泄露

1. **立即轮换令牌**：
   ```bash
   python3 "$SKILL_DIR/scripts/main.py" token rotate --yes
   openclaw gateway restart
   ```
2. **复核已配对设备**：
   ```bash
   python3 "$SKILL_DIR/scripts/main.py" access devices
   ```
3. **检查频道权限**：
   ```bash
   python3 "$SKILL_DIR/scripts/main.py" access list
   ```
4. **复核日志**中的可疑活动：
   ```bash
   grep -i "error\|failed\|unauthorized" ~/.openclaw/logs/gateway.log
   ```

### 6.2 恢复清单

- [ ] 轮换所有令牌
- [ ] 复核并移除未授权设备
- [ ] 检查并更新频道白名单
- [ ] 扫描暴露的密钥
- [ ] 更新所有可能泄露的 API Key
- [ ] 记录事件经过

---

## 7. 合规

### 7.1 SOC 2 对齐

- 启用令牌认证
- 每季度轮换令牌
- 保留审计日志
- 通过白名单限制访问

### 7.2 数据保护

- 不在日志中记录敏感数据
- 密钥使用环境变量
- 对配置备份加密保存

---

## 快速参考

```bash
# 每日安全检查
python3 "$SKILL_DIR/scripts/main.py" status

# 每周深度审计
python3 "$SKILL_DIR/scripts/main.py" audit --deep

# 扫描密钥
python3 "$SKILL_DIR/scripts/main.py" scan --deep

# 生成报告
python3 "$SKILL_DIR/scripts/main.py" report --format md -o security-report.md

# 应用修复（先干跑）
python3 "$SKILL_DIR/scripts/main.py" harden --dry-run
python3 "$SKILL_DIR/scripts/main.py" harden --fix

# 重启网关
openclaw gateway restart
```

---

*最后更新：2026-12-02*
