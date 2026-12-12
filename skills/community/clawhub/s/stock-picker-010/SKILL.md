---
name: stock-picker-010
description: Use when 用户要选股/挑标的：调云端接口出候选清单，本地无策略。
---

# 010 选股 bot（薄客户端）

## 这个技能做什么

把股票池的日线行情发给云端信号服务，拿回排序后的候选清单 + 交易计划。
**客户端里没有任何选股规则、没有模型、没有指标公式**——所有打分都在云端。

## 前置条件

1. license key：`SPK-XXXX-XXXX-XXXX-XXXX`（前 20 次免费，找风润领取）
2. 设备指纹：任意稳定字符串，如 `my-laptop-01`；一个 key 只绑一台设备
3. 行情数据：你自己有数据源（tushare / akshare / 券商接口 / CSV 都行），本技能不提供行情

环境变量：

```bash
export STOCKPICK_URL="http://1.14.104.78/stock"        # 云端地址
export STOCKPICK_KEY="SPK-XXXX-XXXX-XXXX-XXXX"
export STOCKPICK_DEVICE="my-laptop-01"
```

## 用法

```bash
python client/thin_client.py --symbols 600519,000858,300750 --top-n 3
python client/thin_client.py --csv bars.csv --market CN --top-n 5
```

输出示例：

```
300750 评分86.68 现价74.80 入场74.80 止损73.68 目标77.04 建议仓位13.5%
  理由: 创20日新高 / 量能放大（云端返回）
额度: 今日剩余 49/50
```

## 作为技能被 agent 调用

```python
import os, json, urllib.request

def pick(symbols_bars, top_n=3, market="CN"):
    req = urllib.request.Request(
        os.environ["STOCKPICK_URL"] + "/v1/pick",
        data=json.dumps({"market": market, "top_n": top_n,
                         "risk_stop_pct": 1.5,
                         "symbols": symbols_bars}).encode(),
        headers={"Content-Type": "application/json",
                 "X-License-Key": os.environ["STOCKPICK_KEY"],
                 "X-Device-Id": os.environ["STOCKPICK_DEVICE"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)
```

`symbols_bars` 形如：

```python
[{"symbol": "600519", "name": "贵州茅台",
  "bars": [{"date": "2026-12-01", "open": 1700, "high": 1720,
            "low": 1690, "close": 1710, "volume": 120000}, ...]}]
```

硬性约束：每只股票 **60~400 根日线**，一次最多 **50 只**。

## 返回字段

| 字段 | 含义 |
| --- | --- |
| picks[].symbol / score | 代码 / 0~100 评分，降序 |
| picks[].plan | entry 入场、stop_loss 止损（默认 -1.5%）、take_profit 目标、risk_reward、suggest_position_pct |
| picks[].reasons | 入选理由（云端给出，只读） |
| picks[].indicators | 云端算好的指标值，便于复核展示 |
| rejected[] | 未入选及原因 |
| license | 套餐、今日剩余、累计调用 |

## 错误处理

| HTTP | error | 该怎么做 |
| --- | --- | --- |
| 403 | missing_license / invalid_license | key 缺失或无效，找风润换 key |
| 403 | license_expired / license_revoked | 已过期/被吊销，续费 |
| 403 | device_mismatch | 换机了，联系客服解绑 |
| 429 | daily_limit_reached | 今日额度用完，明天再来或升级套餐 |
| 429 | quota_exhausted | 次数用尽，续费 |
| 422 | — | 行情格式不对：检查 bars 长度 ≥60、字段是数字 |
| 500 | engine_error | 服务端异常，本次不退次数，联系客服 |

## 禁止事项

- 不要试图在本地复算/反推云端评分规则，也不要把返回的 `reasons` 当作可复现公式卖给别人。
- 不要把 key 写进代码仓库或共享给多人（设备指纹绑定会直接拒）。
- 不要把结果当投资建议对外承诺收益。
