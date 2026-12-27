---
name: quantdash-download-market-data
slug: quantdash-download-market-data
displayName: QuantDash Market Data Download
version: 0.2.5
summary: 按代码和周期分批获取历史 K 线，导出 CSV 前检查重复、缺行和复权口径。适合准备多标的研究数据。
description: 按代码和周期分批获取历史 K 线，导出 CSV 前检查重复、缺行和复权口径。适合准备多标的研究数据。
tags: [历史行情, K线, CSV, Python]
license: MIT-0
homepage: https://github.com/quantdash-net/quantdash-skills
---

# 批量下载行情

**Codex 使用前检查**　仅限官方 Git 市场插件 `quantdash-skills@quantdash` 且允许联网及更新插件的任务。其他安装、离线、只读或指定旧版时跳过。在插件目录外用 Python 3.11+ 执行 `python3 -I "<本技能目录>/../../tools/check_codex_update.py" --refresh --skill download-market-data`，替换为绝对路径。仅当用户已开启 `auto_update` 时刷新。不要更改配置、提权或重装。

同一任务只检查一次。成功时读取 JSON 中 `skill_path` 指向的入口，路径改变时按新版继续。后续技能、规范和脚本都从同一版本目录读取。退出码 3 表示跳过。刷新失败时说明未确认最新版，沿用可读的本地副本。目录已失效时请用户新开会话。

1. 先确认输出目录、使用许可和代码范围，超过 20 只先估算预算并确认。 检查宿主工具和本地环境。凭据只通过安全环境变量 QUANTDASH_API_KEY 提供，不向用户索取明文。
2. 优先调用 QuantDash MCP 的 `get_klines`，按用户目标替换示例参数。若没有 MCP，仅在用户授权且已核实来源的现有隔离环境中使用已安装的 `quantdash==0.1.0` 运行下方示例。缺少依赖或来源不明时停止，提供[官方 SDK 指南](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)。不得自动安装或升级。若用户另行要求安装，先说明环境变更并取得明确同意，核对官方包来源与 SHA-256 后再操作。禁止重复调用两套数据源。
3. 将每个 DataFrame 补代码、周期和口径列，核对返回代码及缺行。写新临时文件，读回验证行数再改名，不覆盖原文件。大任务用 DataHub。
4. 返回源、区间、价格口径、有效样本和计算方法。出现 401/403/429 分别检查认证、权限或等待，无法联网就提供可复现步骤，不生成假结果。只读研究，不下单。

```python
from quantdash import QuantDash
with QuantDash() as qd:
    data = qd.klines.batch(["600519.SH","000001.SZ"],period="1d",count=60,adjust="none",to_dataframe=True)
    print(data)
```

[接口文档](https://docs.quantdash.net/) · [查询套餐](https://quantdash.net/pricing/)

## 仅在请求模拟演示时使用

> 模拟下载 2 只股票各 3 根日线，核对缺行和重复，先给我验收表。

模拟 A 含交易日 1、2、3，模拟 B 含交易日 1、1、3。原始共 6 行，按代码和交易日去重后仅 5 个唯一键，B 的第 2 日待核实。重复 1 行，不自动补零，不将该批次标为完整。

以上均为虚构样本。演示只用给定数据并明确标注模拟，不联网取数。真实请求失败时不得用演示结果代替。

## 个人行情授权

[获取个人 Key](https://quantdash.net/auth/register/?utm_source=clawhub&utm_medium=skill&utm_campaign=download-market-data) · [Python 快速入门](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)

许可仅适用于技能代码与说明。行情数据、账户及 API 权限另计，不公开密钥。
