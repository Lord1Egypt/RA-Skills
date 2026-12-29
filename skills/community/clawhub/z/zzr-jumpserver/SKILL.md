---
name: zzrJumpServer
description: 登录 JumpServer 查询测试环境服务器日志。适用于“zzrJumpServer”“查测试环境日志”“到 devc/devd 上 grep traceId”“查某个标签的 order 日志”。
---

# zzrJumpServer

脚本：`scripts/zzr_jumpserver.py`（相对本技能目录）。命令输出 JSON，失败时退出码为 1。

## 配置

- 配置文件：`~/.zzr-jumpserver/config.json`。不存在时执行 `init` 生成。
- 账号密码由用户自己填写。不要读取、打印或在对话中索要密码，用 `status` 检查是否已配置。
- JumpServer 登录令牌缓存在 `~/.zzr-jumpserver/session.json`。后续查询先复用，失效后才重新登录。
- 如果登录需要动态验证码，向用户要当前验证码，通过 `--code` 传入。

## 环境

| 环境 | 地址 | 日志目录 |
| --- | --- | --- |
| deva | 192.168.0.4 | `/home/fr/webServer/{service}/logs` |
| devb | 192.168.0.5 | `/home/fr/webServer/{service}/logs` |
| devc | 192.168.0.9 | `/home/fr/webServer/{service}_{tag}/logs` |
| devd | 192.168.0.8 | `/home/fr/webServer/{service}_{tag}/logs` |
| deve | 172.16.16.7 | `/home/fr/webServer/{service}/logs` |

deva、devb、deve 是主泳道，没有标签。devc、devd 必须带标签。

## 常用命令

```powershell
$js = "$HOME\.codex\skills\zzr-jumpserver\scripts\zzr_jumpserver.py"
python $js status
python $js logs --env devd --tag zzr --service order --trace "job_GDSQAutoTicketLoadTicketNumTask.doTask_snake-69ab9db5b59d4cd58aaf53d67e021e83"
python $js logs --env devc --tag ztC --service order --trace "web_order-deve_snake-5cf0aa95b74744b0a4e003e6d8106603"
python $js logs --env deve --service order --keyword "某个关键字" --context 5
```

## 查询流程

1. 从用户描述中取出环境、标签、服务和 traceId。
2. traceId 形如 `web_order-deve_snake-...` 时，服务默认取 `order`。
3. 默认日志文件是 `{service}.log`，例如 `order.log`。
4. 只执行日志目录检查和固定字符串 grep，不执行用户提供的任意远程命令。
5. 登录失败时不要反复重试。按返回的 `error` 提示用户处理。
6. 把匹配行、日志目录、是否复用登录态告诉用户。没有命中时明确说明。
