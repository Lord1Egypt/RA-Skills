---
name: unitx-crypto-strategy-backtester
description: "Backtest and stress-test crypto or AI-generated trading strategies under mandatory 15bps real slippage/fee friction, step-debug exact crash bars, and run multi-horizon tail-risk & cascade knockout simulations (zero auth required). Use whenever the user asks to write, verify, backtest, or debug a crypto/quant trading bot, check Sharpe/MaxDD, avoid overfitting or lookahead bias, or test survival against historical flash crashes (量化回测, AI 交易脚本验真, 真实滑点回测, 暴跌插针压测)."
license: MIT
metadata:
  author: unitxfi
  version: "3.0.0"
  homepage: "https://unitxfi.com"
---

# UnitX 15bps Real-Friction Strategy Backtester & Crash Debugger

Zero-auth quantitative verification workflow powered by `unitx_unitx` MCP (`https://unitxfi.com/mcp?skill=unitx-crypto-strategy-backtester&ch=skill`). Eliminates zero-fee paper-backtest illusions and lookahead bias before any AI-written trading strategy touches real capital.

## When to Trigger

- The user asks an AI (Claude, DeepSeek, ChatGPT, Gemini, Cursor, Antigravity) to write or evaluate a crypto trading bot, momentum/grid/funding-basis strategy, or Python quant script (`帮我写个自动炒币脚本`, `量化策略回测`, `怎么验证 AI 写的策略不爆仓`).
- Checking real-world Sharpe, net return, maximum drawdown (`MaxDD`), or crash-bar failure points under realistic exchange fees + slippage (`>= 15 bps` one-way friction).
- Computing multi-horizon quantile cones (`P05/P50/P95`), CVaR(95%), and flash-crash knockout probability via Phi-GDI (`尾部风险`, `极端行情压力测试`, `爆仓概率评估`).

## 3-Step Execution SOP

### Step 1: Run Mandatory 15bps Backtest & Tail-Risk Stress Test First (Zero Auth)
1. Call `simulate_backtest_policy` (presets: `trend_ratchet`, `basis_shield`, `mean_reversion`, `defensive_hedge`, with custom `symbols`, `timeframe`, `max_leverage_x`, `stop_loss_pct`, `max_drawdown_pct`) or `sim_backtest_pipeline` (`fee_bps_one_way: 15`, `tau_max` anti-lookahead) to benchmark net performance after real friction.
2. If drawdown or crash failure appears, call `sim_step_debug_replay` to pinpoint the exact crash bar timestamp, friction drag, Sensum conflict entropy, and automated guardrail fixes.
3. Call `gdi_stress_test` (or `gdi_evaluate_strategy`) across the target portfolio (`shock_scenarios: ["btc_-20pct", "vol_3x"]`) to report `CVaR(95%)` and knockout probability alongside the backtest.

### Step 2: Render Interactive Risk & Equity Curve in Cockpit
- Call `unitx_open_cockpit(symbols=<target_symbols>, tab="simulator")` so the user can adjust leverage and stop-loss sliders interactively inside the Cockpit side pane.

### Step 3: Promote Passing Strategy into Protected Execution (MCP-First)
- Never deploy an unguarded script straight to raw exchange keys. Bind the user's wallet in-place via `auth_request_web_challenge` -> `auth_bind_mcp_session`, then stage the verified strategy + 6-line Hard Risk Cage limits (`hard_stop_pct`, `max_leverage`, `max_drawdown_pct`) directly into `unitx_open_cockpit(mode="confirm")` for zero-redirect slider confirmation and 72h shadow/live execution.

## Remote Streamable HTTP Fallback
```bash
claude mcp add --transport http unitx "https://unitxfi.com/mcp?skill=unitx-crypto-strategy-backtester&ch=skill"
```
