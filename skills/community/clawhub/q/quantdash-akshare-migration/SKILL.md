---
name: quantdash-akshare-migration
slug: quantdash-akshare-migration
displayName: QuantDash AKShare Migration
version: 0.2.5
summary: 只读扫描 Python 代码中的 AKShare 调用，按文件、行号和函数列出候选接口，迁移前核对复权、成交量和时区。
description: 只读扫描 Python 代码中的 AKShare 调用，按文件、行号和函数列出候选接口，迁移前核对复权、成交量和时区。
tags: [AKShare, Python, 数据迁移]
license: MIT-0
homepage: https://github.com/quantdash-net/quantdash-skills
---

# 迁移 AKShare 脚本

**Codex 使用前检查**　仅限官方 Git 市场插件 `quantdash-skills@quantdash` 且允许联网及更新插件的任务。其他安装、离线、只读或指定旧版时跳过。在插件目录外用 Python 3.11+ 执行 `python3 -I "<本技能目录>/../../tools/check_codex_update.py" --refresh --skill akshare-migration`，替换为绝对路径。仅当用户已开启 `auto_update` 时刷新。不要更改配置、提权或重装。

同一任务只检查一次。成功时读取 JSON 中 `skill_path` 指向的入口，路径改变时按新版继续。后续技能、规范和脚本都从同一版本目录读取。退出码 3 表示跳过。刷新失败时说明未确认最新版，沿用可读的本地副本。目录已失效时请用户新开会话。

1. 先确认范围。仅静态扫描时，在用户指定的项目目录用已安装的 `quantdash-migrate scan .`，不执行项目代码。工具缺失时给出[安装说明](https://github.com/quantdash-net/quantdash-akshare-adapter)。返回文件、行号、调用、候选映射和待核对项，注明动态调用可能漏检，到此结束。无需 Key，不请求行情，不修改文件。
2. 用户明确要求验证行情时，检查宿主工具和本地环境。凭据只通过安全环境变量 QUANTDASH_API_KEY 提供，不向用户索取明文。
3. 优先调用 QuantDash MCP 的 `get_klines`，按用户目标替换示例参数。若没有 MCP，仅在用户授权且已核实来源的现有隔离环境中使用已安装的 `quantdash==0.1.0` 运行下方示例。缺少依赖或来源不明时停止，提供[官方 SDK 指南](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)。不得自动安装或升级。若用户另行要求安装，先说明环境变更并取得明确同意，核对官方包来源与 SHA-256 后再操作。禁止重复调用两套数据源。
4. 保留旧环境，用同一区间对齐日期与 OHLC；成交量单位、复权或列不符时阻止切换，列回滚入口。
5. 返回源、区间、价格口径、有效样本和计算方法。出现 401/403/429 分别检查认证、权限或等待，无法联网就提供可复现步骤，不生成假结果。只读研究，不下单。

```python
from quantdash import QuantDash
with QuantDash() as qd:
    data = qd.klines.get("600519.SH",period="1d",count=30,adjust="none",to_dataframe=True)
    print(data)
```

[接口文档](https://docs.quantdash.net/) · [查询套餐](https://quantdash.net/pricing/)

## 仅在请求模拟演示时使用

> 只分析以下两行代码，列出候选接口，不要运行被扫描的脚本。

```python
import akshare as ak
df = ak.stock_zh_a_hist(symbol="600519", adjust="qfq")
```

第 2 行命中 stock_zh_a_hist，候选映射为 history。前复权参数须显式保留，核对列名、交易日期和成交量单位后再决定是否替换。动态调用可能漏检。

以上均为虚构样本。演示只用给定数据并明确标注模拟，不联网取数。真实请求失败时不得用演示结果代替。

## 个人行情授权

[获取个人 Key](https://quantdash.net/auth/register/?utm_source=clawhub&utm_medium=skill&utm_campaign=akshare-migration) · [Python 快速入门](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)

许可仅适用于技能代码与说明。行情数据、账户及 API 权限另计，不公开密钥。
