---
name: sparkdata-market-data
display_name: SparkData A股量化数据（只读MCP）
display_name_en: SparkData Market Data (Read-Only MCP)
version: 1.0.0
category: finance-data
platforms:
  - skillhub
  - workbuddy
  - clawhub
  - mcp
author: SparkData
description: 为 AI Agent 与个人 A 股量化研究提供 SparkData 托管式只读 HTTP MCP（https://spark-data.cn/mcp）及标准数据工程工作流。零本地安装、免 Key 即可试查证券代码消歧、公开日线与 8 大模块 197 项结构化接口契约，配置受控环境变量 Bearer 凭据后可只读查询显式复权行情、历史估值、资金流、两融、PIT 财报与指数成分；严格只读、不含本地可执行脚本、不涉足实盘下单或投资建议。
---

# SparkData 市场数据只读接入技能（托管式 HTTP MCP）

[English](SKILL.en.md)

本技能用于引导 AI Agent 与个人量化研究者以**零本地安装、严格只读**的方式接入 SparkData 结构化 A 股、指数与公募基金数据服务，消除代码猜测、单位混用、复权偏差与财报前视偏差。

---

## 1. 安全与只读铁律

- **严格只读，绝不涉及交易或投顾**：仅用于读取公开或已授权的结构化市场数据与编写本地研究脚本；不提供证券开户、实盘自动下单或投资建议。
- **零本地脚本与零明文凭据**：本技能不附带任何可执行脚本或远程管道安装命令。鉴权凭据只能通过客户端 Secret 或用户级环境变量 `SPARKDATA_API_KEY`（或只读 OAuth 令牌）在 HTTP `Authorization: Bearer` 请求头中注入；**严禁要求用户在对话中粘贴明文密钥，严禁将密钥写入源码、日志或公开仓库**。
- **人工接管边界**：注册账号、创建/轮换 API Key、网页 OAuth 授权、开通或续费订阅模块等操作一律暂停交由用户本人在浏览器亲自完成，严禁代办或绕过。
- **先查契约、拒绝编造**：严禁凭记忆猜测接口名、参数名或字段单位；必须先调用目录检索与契约描述工具核实后再取数。

---

## 2. 首推接入方式：托管式只读 HTTP MCP（零安装 · 免 Key 可试）

- **唯一规范端点**：`https://spark-data.cn/mcp`（无状态 Streamable HTTP / JSON-RPC 2.0，全工具声明 `readOnlyHint=true, destructiveHint=false`）
- **免 Key 零配置试用配置（4 个公开只读工具立即可用）**：
  ```json
  {
    "mcpServers": {
      "sparkdata": {
        "type": "http",
        "url": "https://spark-data.cn/mcp"
      }
    }
  }
  ```
- **带凭据完整只读配置（解锁全部 9 个只读工具）**：
  ```json
  {
    "mcpServers": {
      "sparkdata": {
        "type": "http",
        "url": "https://spark-data.cn/mcp",
        "headers": {
          "Authorization": "Bearer ${SPARKDATA_API_KEY}"
        }
      }
    }
  }
  ```
  - 如用户尚未领取免费版 API Key，引导其自行前往 `https://spark-data.cn/auth?mode=signup` 注册并配置客户端 Secret 或环境变量 `SPARKDATA_API_KEY`；
  - 也可选择本地开源只读 MCP 包作为备选：`uvx sparkdata-mcp login`（详见 `https://github.com/sparkdata-cn/sparkdata-mcp`）。

### 9 个只读工具与 1 份内置指南资源

| 分类 | 工具 / 资源 | 是否免 Key | 核心用途 |
| --- | --- | :---: | --- |
| 公开试查 | `resolve_symbol` | **是**（带 Key 查全市场） | 中文简称/6 位代码一步消歧为规范 ID（如 `XSHG:000001` 上证指数 vs `XSHE:000001` 平安银行，裸 `000001` 强制返双候选防幻觉） |
| 公开试查 | `preview_public_daily_bars` | **是** | 列出公开示例白名单或预览最多 120 根不复权日线 |
| 公开试查 | `search_data_catalog` | **是** | 检索 8 大模块 / 197 已上线结构化接口（`basic`/`financial`/`valuation`/`capital`/`index_sector`/`fund`/`research`/`intraday`） |
| 公开试查 | `describe_operation` | **是** | 读取单个在售接口的精确入参、返回字段、单位与单次限额 |
| 鉴权只读 | `get_latest_quotes` | 需鉴权 | 读取最新行情快照（依账号权限） |
| 鉴权只读 | `get_market_bars` | 需鉴权 | 读取规范化 `1d`/`1w`/`1M` K 线（显式 `raw`/`forward`/`backward` 复权，单次最多 200 行，跨度不超过 730 天） |
| 鉴权只读 | `get_index_constituents` | 需鉴权 | 按历史 `end_date` 还原指数当时真实成分股与权重（防幸存者偏差） |
| 鉴权只读 | `get_stock_industry` | 需鉴权 | 查询 6 套行业分类（含申万 SW2021 6 位行业代码） |
| 鉴权只读 | `query_operation` | 需鉴权 | 单页只读查询任意已上线且已开通模块的结构化接口（单次上限 200 行 / 256 KiB 安全裁剪） |
| 内置指南 | `sparkdata://guide/quickstart` | **是** | 中英双语 3 步防幻觉协议与边界速查清单 |

---

## 3. 标准 3 步防幻觉取数流程

1. **第一步 · 标的消歧**：只要用户给出中文名称或不带交易所后缀的 6 位数字代码，先调用 `resolve_symbol` 确认唯一规范代码，绝不猜测交易所后缀。
2. **第二步 · 查清契约与单位**：调用 `query_operation` 前，先用 `search_data_catalog` 定位接口并用 `describe_operation` 核对大小写入参、必填字段（如 `intraday` 需传 `endTime`）与金额/成交量单位（规范化行情为人民币元与股，部分专题接口为万元与万股）。
3. **第三步 · 核验 `contract_meta`**：每次解读结果必须检查返回体中的 `contract_meta`（`currency`、`units`、`adjustment`、`pit_note`、`date_range`、`truncated`）：
   - **显式复权口径**：长期收益率回测优先 `backward` 后复权，核对历史委托价用 `raw` 不复权，近期看图用 `forward` 前复权；指数与 ETF 日线仅支持 `raw`；
   - **缺失值绝不填 0**：严格保留 `null` / `NaN`，停牌日与缺测值绝不静默替换为 `0`；
   - **财报按公告日对齐（PIT）**：回测中以实际披露日而非报告期末作为信号可见日，区分首报与会计重述。

---

## 4. 批量回测与本地工作台衔接（超出对话单页规模时）

托管式 HTTP MCP 专注对话查数、契约核验与小批量校验（单次 `<= 200` 行 / `256 KiB`）。当用户需要**多年全市场批量历史回测或本地持久化存储**时，按场景引导切换：

1. **Python 批量同步与 DuckDB/Parquet 管道**：使用官方零依赖 Python SDK（`pip install "sparkdata[pandas]"`），内置自动分页、超长日期分段、`Retry-After` 退避以及 `/v2/*` 规范化语义层（资金流、每日估值、PIT 财务摘要），参考示例仓 `https://github.com/sparkdata-cn/sparkdata-examples`。
2. **本地开源个人量化工作台（SparkData Studio）**：单二进制本地桌面应用，支持交易宪法约束、A 股 T+1/涨跌停精确撮合与防过拟合验证，详见 `https://github.com/sparkdata-cn/sparkdata-studio`。

---

## 5. 错误处理与退避规范

- **`401` / `missing_api_key`**：停止重试；免 Key 仅可调用 4 个公开工具，完整取数请引导用户自行前往 `https://spark-data.cn/auth?mode=signup` 获取免费 Key 并配置在客户端请求头中（切勿带浏览器 Cookie 访问 `/mcp`）。
- **`403` / `module_not_subscribed`**：严禁循环重试；向用户明确展示返回体中的缺口模块名与 `upgrade_url`（`https://spark-data.cn/plans?product=module:<code>`），由用户自行决定是否按需开通。
- **`429` / `rate_limited`**：严格按 `Retry-After` 等待后再重试，绝不并发猛刷。
- **`413` / `response_too_large` 或 `truncated: true`**：缩小查询日期跨度或标的数量，批量历史拉取改用 Python SDK 落盘。

---

## 6. 实时权威参考入口

- 托管式只读 HTTP MCP：`https://spark-data.cn/mcp`
- AI 接入手册（动态实时目录与配额）：`https://spark-data.cn/llms.txt` · `https://spark-data.cn/llms-full.txt`
- OpenAPI 3.1 规范：`https://spark-data.cn/openapi.yaml`
- 实时定价与配额视图（免鉴权 JSON）：`https://spark-data.cn/v1/billing/pricing?view=current`
- 在线接口参考、契约体检器与服务状态：`https://spark-data.cn/api-reference` · `https://spark-data.cn/tools/contract-inspector` · `https://spark-data.cn/status`

> 说明：本技能仅讨论标准市场数据只读接入与开发工程实践，示例代码与标的仅作技术演示，不构成投资建议。
