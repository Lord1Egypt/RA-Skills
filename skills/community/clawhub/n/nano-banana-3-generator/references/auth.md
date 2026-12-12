# 认证与配置

## 获取 API 令牌

1. 打开 tokenra.io 控制台：https://tokenra.io/zh
2. 注册或登录账号
3. 进入「**API 令牌**」菜单
4. 点击「创建令牌」，复制生成的令牌

## 首次初始化

```text
python scripts/imagegen.py init
```

脚本引导用户粘贴令牌，自动验证后保存到 `~/.tokenra/config.json`，文件权限设为 0600（POSIX）。

初始化成功后，同一台机器安装其他 nb3img 实例时无需重复配置，共用同一个配置文件。

## 令牌查找优先级

脚本按以下顺序查找令牌，越靠前优先级越高：

1. `--api-key` 命令行参数（临时覆盖，不保存）
2. 环境变量 `TOKENRA_API_KEY`
3. `~/.tokenra/config.json` 中的 `api_key` 字段

## 设置环境变量

**Windows CMD（当前会话）**
```cmd
set TOKENRA_API_KEY=your_token_here
```

**PowerShell（当前会话）**
```powershell
$env:TOKENRA_API_KEY = "your_token_here"
```

**持久化（写入 PowerShell 配置文件）**
```powershell
Add-Content $PROFILE "`n`$env:TOKENRA_API_KEY = 'your_token_here'"
```

## 令牌安全

- 配置文件 `~/.tokenra/config.json` 权限设为 0600（POSIX），Windows 请确保只有当前用户可读
- 切勿将令牌写入提交到代码仓库的文件
- 切勿在命令行参数以外的地方暴露令牌（不要写进日志、环境打印、截图）
- tokenra.io 控制台支持随时撤销或重新生成令牌

## 令牌过期或失效（HTTP 401）

前往 https://tokenra.io/zh 重新创建令牌，然后再次运行：

```text
python scripts/imagegen.py init
```

新令牌会覆盖旧令牌。HTTP 429（限流/余额不足）、500、503 是暂时性错误，不要重跑 `init`。

## 配置文件格式

```json
{
  "api_key": "your_token_here"
}
```

手动编辑此文件时，确保 JSON 格式正确，保存后权限恢复为 0600。
