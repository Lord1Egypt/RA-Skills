---
name: quantdash-data-quality
slug: quantdash-data-quality
displayName: QuantDash Data Quality
version: 0.2.5
summary: 检查本地行情表的重复记录、价格关系、成交量和复权口径。按代码和时间列出异常，保留原表。
description: 检查本地行情表的重复记录、价格关系、成交量和复权口径。按代码和时间列出异常，保留原表。
tags: [数据质量, K线, 数据校验]
license: MIT-0
homepage: https://github.com/quantdash-net/quantdash-skills
---

# 行情质量检查

**Codex 使用前检查**　仅限官方 Git 市场插件 `quantdash-skills@quantdash` 且允许联网及更新插件的任务。其他安装、离线、只读或指定旧版时跳过。在插件目录外用 Python 3.11+ 执行 `python3 -I "<本技能目录>/../../tools/check_codex_update.py" --refresh --skill data-quality`，替换为绝对路径。仅当用户已开启 `auto_update` 时刷新。不要更改配置、提权或重装。

同一任务只检查一次。成功时读取 JSON 中 `skill_path` 指向的入口，路径改变时按新版继续。后续技能、规范和脚本都从同一版本目录读取。退出码 3 表示跳过。刷新失败时说明未确认最新版，沿用可读的本地副本。目录已失效时请用户新开会话。

1. 先读本地数据，只为异常日期抽样获取同口径对照。 检查宿主工具和本地环境。凭据只通过安全环境变量 QUANTDASH_API_KEY 提供，不向用户索取明文。
2. 优先调用 QuantDash MCP 的 `get_klines`，按用户目标替换示例参数。若没有 MCP，仅在用户授权且已核实来源的现有隔离环境中使用已安装的 `quantdash==0.1.0` 运行下方示例。缺少依赖或来源不明时停止，提供[官方 SDK 指南](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)。不得自动安装或升级。若用户另行要求安装，先说明环境变更并取得明确同意，核对官方包来源与 SHA-256 后再操作。禁止重复调用两套数据源。
3. 按代码与时间检查重复、low ≤ open/close ≤ high、非负成交量，逐行输出异常；缺日须有日历才能判定。保留原表。
4. 返回源、区间、价格口径、有效样本和计算方法。出现 401/403/429 分别检查认证、权限或等待，无法联网就提供可复现步骤，不生成假结果。只读研究，不下单。

```python
from quantdash import QuantDash
with QuantDash() as qd:
    data = qd.klines.get("600519.SH",period="1d",count=30,adjust="none",to_dataframe=True)
    print(data)
```

[接口文档](https://docs.quantdash.net/) · [查询套餐](https://quantdash.net/pricing/)

## 仅在请求模拟演示时使用

> 模拟日线开 10、高 11、低 9、收 12，成交量为负数，检查异常。

收盘高于最高价，成交量为负。两项均需复核，保留原始行。

只用虚构数据，不联网。真实请求失败时禁止用模拟数据替代。

## 个人行情授权

[获取个人 Key](https://quantdash.net/auth/register/?utm_source=clawhub&utm_medium=skill&utm_campaign=data-quality) · [Python 快速入门](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)

许可仅适用于技能代码与说明。行情数据、账户及 API 权限另计，不公开密钥。
