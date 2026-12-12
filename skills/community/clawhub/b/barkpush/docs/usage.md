# Bark Push Skill 使用说明

发送、更新和删除仅连接配置的 HTTPS Bark 服务（禁用 HTTP 重定向，仅本地回环地址允许 HTTP 调试）。请将 `device_key` 和 `ciphertext` 作为凭据保管（推荐通过环境变量 `BARK_USERS` / `BARK_CIPHERTEXT` 提供）。本地历史 `history.json` **不保存 `device_keys`、`ciphertext`、`copy` 或完整服务响应**，且默认 `save_history_body: false` 不保存正文；可随时执行 `--clear-history` 清空历史。

## 快速开始
### 基本推送
```bash
bark-push --user alice --content "会议将在10分钟后开始"
```

### 指定标题与副标题
```bash
bark-push --user alice --title "会议提醒" --subtitle "10分钟后" --content "请准时参加"
```

## 内容类型示例
### 纯文本
```bash
bark-push --user alice --content "今天18:00例会"
```

### 纯链接
```bash
bark-push --user alice --content "https://example.com"
```

### 纯图片
```bash
bark-push --user alice --content "https://example.com/image.png"
```

### 混合内容
```bash
bark-push --user alice --content "进度说明 https://example.com/docs 这是截图 https://example.com/image.png"
```

## 多用户与全员推送
### 多用户推送
```bash
bark-push --user alice,bob --content "双人通知"
```

### 全员推送

`--user all` 会向所有已配置用户推送。运行前核对接收范围和消息内容。

```bash
bark-push --user all --title "系统通知" --content "今晚维护"
```

## 分组与参数配置
### 指定分组
```bash
bark-push --user alice --group work --content "工作提醒"
```

### 级别与音量
```bash
bark-push --user alice --level critical --volume 10 --content "紧急告警"
```

### 角标与铃声
```bash
bark-push --user alice --badge 3 --sound alarm --content "新消息"
```

### 图标与复制内容
```bash
bark-push --user alice --icon "https://example.com/icon.png" --copy "验证码:123456" --content "请查收验证码"
```

### 自动复制与呼叫（谨慎使用）

> 注意：`--autoCopy 1` 会请求接收设备将推送内容复制到剪贴板，`--call 1` 会触发持续响铃提醒，仅在用户明确需要时启用。

```bash
bark-push --user alice --autoCopy 1 --call 1 --content "请尽快处理"
```

### 归档与自定义动作
```bash
bark-push --user alice --isArchive 1 --action '{"action":"confirm","text":"确认"}' --content "是否确认?"
```

## 更新与删除
### 更新已推送消息
```bash
bark-push --update <push_id> --user alice --content "会议时间改为15分钟后"
```

### 删除已推送消息

此命令向 Bark 服务发出删除请求，远端删除可能无法撤销。运行前核对接收人和 `push_id`，并必须显式添加 `--confirm-delete`：

```bash
bark-push --delete <push_id> --confirm-delete --user alice
```

### 清空本地历史与切换语言标签
```bash
bark-push --clear-history
bark-push --locale en --user alice --content "https://example.com"
```

## 查询与帮助
### 查看用户列表
```bash
bark-push --list-users
```

### 查看分组列表
```bash
bark-push --list-groups
```

### 查看历史记录
```bash
bark-push --list-history --history-limit 20
```

### 查看帮助
```bash
bark-push --help-skill
```

## 配置说明
### 配置文件位置
优先级如下（为防止不可信工作目录重定向环境变量凭据，程序**不会**自动加载当前目录中的 `config.json`）：
1. 命令行 `--config` 显式指定路径
2. 环境变量 `BARK_PUSH_CONFIG`
3. 用户状态目录 `~/.bark-push/config.json`（可通过 `BARK_PUSH_STATE_DIR` 覆盖）

### 最小可用配置示例
```json
{
  "default_push_url": "https://api.day.app",
  "ciphertext": "",
  "users": {
    "alice": "device_key_alice_abc123"
  },
  "defaults": {
    "level": "active",
    "volume": 10,
    "badge": 1,
    "sound": "bell",
    "icon": "",
    "group": "default",
    "call": false,
    "autoCopy": false,
    "copy": "",
    "isArchive": true,
    "action": ""
  },
  "groups": ["default"],
  "history_limit": 100,
  "enable_update": true
}
```

## 说明要点
- 用户输入的参数优先于默认配置
- 未输入的参数使用 defaults 中的默认值
- 配置错误会返回明确提示信息
