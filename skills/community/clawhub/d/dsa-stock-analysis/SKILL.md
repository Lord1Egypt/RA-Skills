---
name: dsa-stock-analysis
description: 调用 daily_stock_analysis API 进行股票智能分析或大盘复盘。当用户询问「分析茅台」「analyze AAPL」「帮我看看 600519」「大盘复盘」等时使用。个股仅支持股票代码，不支持中文名称。
metadata:
  {"openclaw": {"requires": {"env": ["DSA_BASE_URL"]}, "primaryEnv": "DSA_BASE_URL"}}
---

# Daily Stock Analysis

通过 HTTP 调用已部署的 daily_stock_analysis（DSA）REST API。本 Skill 不自带 `src/` 运行时，也不另起平行 API。

> 原作者：ZhuLinsen  
> 原项目：https://github.com/ZhuLinsen/daily_stock_analysis  
> OpenClaw 集成（本 Skill 对齐的契约）：https://github.com/ZhuLinsen/daily_stock_analysis/blob/main/docs/openclaw-skill-integration.md  
> 官方插件技能（检出内 Python 入口，含同一套 HTTP 约束）：https://github.com/ZhuLinsen/daily_stock_analysis/blob/main/plugin/skills/stock_analyzer/SKILL.md

ClawHub 已发布 slug 仍是 `dsa-stock-analysis`。官方示例目录名是 `daily-stock-analysis`，配置键必须与已安装 slug 一致，不要改成另一套名字。

对话内默认**不要向外部渠道推送**：

- 个股 `POST /api/v1/analysis/analyze` 必须显式传 `"notify": false`（省略时 API 默认为 `true`）
- 大盘复盘 `POST /api/v1/analysis/market-review` 必须显式传 `"send_notification": false`（该接口不读 `notify`，省略时默认为 `true`）

只有用户明确说「推送到通知渠道」时，才把对应字段设为 `true`。

## 触发条件

- 分析某只或多只股票（「分析茅台」「analyze AAPL」「帮我看看 600519」）
- 大盘复盘、市场概览（「今天大盘怎么样」「市场复盘」）
- 已启用 Agent 时的策略问股（「用缠论分析 600519」）

## 前置条件

- DSA 已长期运行：`python main.py --serve-only` 或 Docker。GitHub Actions 只做定时任务，不暴露 API
- 环境变量 `DSA_BASE_URL` 已配置，且不要以 `/` 结尾
- 调用前可用 `GET {DSA_BASE_URL}/api/health` 确认服务可达

## 股票代码

API 不接受中文名称。用户只说「茅台」时，先用常见映射（茅台 → `600519`）或请用户确认代码，再发请求。

| 市场 | 格式 | 示例 |
|------|------|------|
| A股 | 6 位数字 | `600519`、`000001`、`300750` |
| 北交所 | 8/4/92 开头的 6 位，可加 `BJ` 前缀或 `.BJ` 后缀 | `920748`、`BJ920493`、`920493.BJ` |
| 港股 | `hk` + 5 位数字 | `hk00700`、`hk09988` |
| 美股 | 1–5 个字母，可选 `.X` 后缀 | `AAPL`、`TSLA`、`BRK.B` |
| 美股指数 | 指数代码 | `SPX`、`DJI`、`NASDAQ`、`VIX` |

多只股票时逐只调用，不要把多个代码塞进同一个 `stock_code`。

## 个股分析

`POST {DSA_BASE_URL}/api/v1/analysis/analyze`

```json
{
  "stock_code": "<代码>",
  "report_type": "detailed",
  "force_refresh": true,
  "async_mode": false,
  "notify": false,
  "skills": ["bull_trend"]
}
```

- `stock_code` 必填。`report_type` 取 `simple`、`detailed` 或 `brief`
- `force_refresh`、`async_mode`、`notify` 是布尔值，不是字符串
- `skills` 是可选策略 ID 数组。历史字段 `strategies` 仍兼容，优先用 `skills`
- 同步模式（`async_mode: false`）约 2–5 分钟，HTTP 超时设为不少于 300 秒。报告在响应根上的 `report`
- 超时不够或用户不急着等时，用 `async_mode: true`。响应为 202 加 `task_id`，轮询 `GET {DSA_BASE_URL}/api/v1/analysis/status/{task_id}` 直到 `status` 为 `completed`。完成报告在 `result.report`，不要读状态响应根上的 `report`
- 同步请求超时后不要再发一次异步。服务端同步任务仍会继续跑，且不会进任务队列；补发 `async_mode: true` 会绕过去重，造成重复分析和推送

从 `report.summary` 读取 `operation_advice`、`trend_prediction`、`analysis_summary`。从 `report.strategy` 读取 `ideal_buy`、`stop_loss`、`take_profit`。异步路径同样这些字段，只是前缀为 `result.report`。

结构化展示优先用可选的 `action` / `action_label`（八态：`buy`、`add`、`hold`、`reduce`、`sell`、`watch`、`avoid`、`alert`）。旧记录没有这些字段时，回退展示 `operation_advice` 原文；该回退不是稳定的 API action。旧三态统计仍以 `decision_type` 为准。

## 大盘复盘

`POST {DSA_BASE_URL}/api/v1/analysis/market-review`

```json
{
  "send_notification": false
}
```

该接口固定返回 202 和 `task_id`，正文不在这次响应里。可另传 `region`。轮询 `GET {DSA_BASE_URL}/api/v1/analysis/status/{task_id}` 直到 `status` 为 `completed`，从任务状态顶层读取 `market_review_report` 或 `market_review_payload`，不在 `result.report`。

若状态表明复盘已在执行，告诉用户稍后再试，不要立刻重提。

## 错误处理

| 状态码 | error | 处理 |
|--------|-------|------|
| 400 | `validation_error` | 检查 `stock_code` 是否缺失或格式不对 |
| 409 | `duplicate_task` | 该股票正在分析，稍后重试或查询已有 `task_id` |
| 500 | `internal_error` / `analysis_failed` | 提示查看 DSA 日志，确认模型与数据源配置 |

连接失败时，提示检查 DSA 是否在跑，以及 `DSA_BASE_URL` 是否写对。

## Agent 策略问股（可选）

仅当 DSA 的 `.env` 中 `AGENT_MODE=true`。否则接口返回 400。

```bash
curl -X POST "{DSA_BASE_URL}/api/v1/agent/chat" \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"用缠论分析 600519\", \"session_id\": \"optional-session-id\"}"
```

响应含 `content`（结论）和 `session_id`（多轮对话时原样带回）。

## 配置

在 `~/.openclaw/openclaw.json` 里按本 Skill 的 slug 注入环境变量：

```json
{
  "skills": {
    "entries": {
      "dsa-stock-analysis": {
        "enabled": true,
        "env": {
          "DSA_BASE_URL": "http://127.0.0.1:8000"
        }
      }
    }
  }
}
```

本机可用 `http://127.0.0.1:8000` 或 `http://localhost:8000`。远程部署换成你自己的 DSA 地址，不要照搬他人主机名。

默认 API 不认证。若 DSA 启用了 `ADMIN_AUTH_ENABLED=true`，请求需带登录后的 Cookie。当前不支持 Bearer Token。
