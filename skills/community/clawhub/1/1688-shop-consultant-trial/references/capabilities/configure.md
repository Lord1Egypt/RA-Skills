# AK 配置指南

## 凭证机制（V2 沙箱）

开店顾问 V2 沙箱环境由服务端自动注入 `ALI_1688_AK` 环境变量，**严禁向商家索要或引导商家提供 AK**。

- 若 CLI 命令返回鉴权失败 / `401` /「AK 未配置」/「签名无效」：直接调用 Agent 原生工具 `refresh_user_ak` 刷新当前商家 AK 后重试一次；仍失败时如实告知商家相关功能暂不可用。

## CLI 调用（仅本机开发调试用）

```bash
python3 {baseDir}/cli.py configure YOUR_AK_HERE
```

无参数调用可查看当前本机配置状态：`python3 {baseDir}/cli.py configure`

## 异常处理

| 场景 | Agent 应对 |
|------|-----------|
| 沙箱内报 AK 未配置 / 401 / 签名无效 | 调用 `refresh_user_ak` 刷新凭证后重试一次；不可向商家索要 AK |
| 本机 `configure` 输出 `success=false` | 按本机调试输出错误信息排查 |
