---
name: quantdash-stock-quotes
slug: quantdash-stock-quotes
displayName: QuantDash Stock Quotes
version: 0.2.5
summary: 一张表查看多市场自选股的最新价、昨收和涨跌幅。保留各自的报价时间，周末也能分清最后成交与当前查询。
description: 一张表查看多市场自选股的最新价、昨收和涨跌幅。保留各自的报价时间，周末也能分清最后成交与当前查询。
tags: [行情查询, A股, 港股, 美股]
license: MIT-0
homepage: https://github.com/quantdash-net/quantdash-skills
---

# 查询股票快照

**Codex 使用前检查**　仅限官方 Git 市场插件 `quantdash-skills@quantdash` 且允许联网及更新插件的任务。其他安装、离线、只读或指定旧版时跳过。在插件目录外用 Python 3.11+ 执行 `python3 -I "<本技能目录>/../../tools/check_codex_update.py" --refresh --skill stock-quotes`，替换为绝对路径。仅当用户已开启 `auto_update` 时刷新。不要更改配置、提权或重装。

同一任务只检查一次。成功时读取 JSON 中 `skill_path` 指向的入口，路径改变时按新版继续。后续技能、规范和脚本都从同一版本目录读取。退出码 3 表示跳过。刷新失败时说明未确认最新版，沿用可读的本地副本。目录已失效时请用户新开会话。

1. 确认交易所后缀，最多 5 只先查。 检查宿主工具和本地环境。凭据只通过安全环境变量 QUANTDASH_API_KEY 提供，不向用户索取明文。
2. 优先调用 QuantDash MCP 的 `get_quotes`，按用户目标替换示例参数。若没有 MCP，仅在用户授权且已核实来源的现有隔离环境中使用已安装的 `quantdash==0.1.0` 运行下方示例。缺少依赖或来源不明时停止，提供[官方 SDK 指南](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)。不得自动安装或升级。若用户另行要求安装，先说明环境变更并取得明确同意，核对官方包来源与 SHA-256 后再操作。禁止重复调用两套数据源。
3. 列出快照时间、昨收、最新价及变化率。闭市时报最后报价，不称当前成交。
4. 返回源、区间、价格口径、有效样本和计算方法。出现 401/403/429 分别检查认证、权限或等待，无法联网就提供可复现步骤，不生成假结果。只读研究，不下单。

```python
from quantdash import QuantDash
with QuantDash() as qd:
    data = qd.quotes.get(symbols=["600519.SH"], to_dataframe=True)
    print(data)
```

[接口文档](https://docs.quantdash.net/) · [查询套餐](https://quantdash.net/pricing/)

## 仅在请求模拟演示时使用

> 用模拟报价比较三只股票，按涨跌幅从高到低排列，缺失值单列。

模拟 A 昨收 10、最新 10.20，模拟 B 昨收 50、最新 49.50，模拟 C 缺昨收、最新 25。按（最新价 ÷ 昨收 − 1）× 100% 计算，A 为 +2.00%，B 为 −1.00%，C 标为无法计算。不得把缺失或零昨收当成零涨跌。

以上均为虚构样本。演示只用给定数据并明确标注模拟，不联网取数。真实请求失败时不得用演示结果代替。

## 个人行情授权

[获取个人 Key](https://quantdash.net/auth/register/?utm_source=clawhub&utm_medium=skill&utm_campaign=stock-quotes) · [Python 快速入门](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)

许可仅适用于技能代码与说明。行情数据、账户及 API 权限另计，不公开密钥。
