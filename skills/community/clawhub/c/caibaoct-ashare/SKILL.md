---
name: caibaoct-ashare
description: "China A-share (沪深北 5,500+ listed companies) statutory financial report forensics, peer-calibrated TTM cashflow diagnostics, deposit-loan twin-high denoising, audit/pledge hard-redline screening, and Shenwan L3 commodity futures spread radar via 财报CT (caibaoct.com). Zero-login remote Streamable HTTP MCP & public REST API."
version: 9.0.0
homepage: https://caibaoct.com
license: MIT
metadata:
  openclaw:
    emoji: "🩺"
    homepage: "https://caibaoct.com"
    requires:
      bins:
        - curl
---

# 财报CT (`caibaoct.com`) — A股公开法定财报排雷体检与周期期货价差雷达

基于公开法定财报数据与事前电子封条（`#0001` / `#0002`），面向沪深北 5,500+ 家 A 股上市公司提供**免登录、纯客观排雷减法、绝不荐股**的财务风险体检与申万三级商品期货双口径成本传导检索。

---

## 一、 首选调用通道：远程免鉴权 MCP Server (`Streamable HTTP`)

若当前智能体工作台已挂载远程 MCP 连接器（`https://caibaoct.com/mcp`），请优先按场景调用以下 3 个只读工具：

1. **`get_stock_ct(code_or_name)`** — **个股或持仓组合批量财报 CT 排雷体检**
   - **输入支持**：单只或多只 A 股 6 位代码、精确中文简称或小写拼音首字母（多股以英文逗号或空格分隔，如 `"600519, 002594, 601899"` 或 `"贵州茅台, 比亚迪, 紫金矿业"`）。
   - **返回内容**：客观统计四级结论（`稳健` / `观察` / `高危` / `金融企业会计准则·暂不评分`）、跨年滚动 TTM 收现比与净现比同业分位校准、存贷双高去噪核查、审计意见与高质押一票否决硬红线、精确到财报附注小节的《散户自查公告指南》及巨潮资讯网法定原公告直达链接。
   - **分批续查规则**：免 Key 匿名模式单次返回前 5 只核心结论；若返回 `has_more: true`，请将 `remaining_codes` 自动分批继续调用直至核查完毕。

2. **`screen_stocks(pool_type, sector?, market_cap?)`** — **三大客观财务隐患警示池筛查**
   - `white_horse_trap`：高预期背离观察池（研报高一致预期但现金流/应计项背离）
   - `silent_drop`：特质性研报静默断更池（排除行业普降后的异常机构断更信号）
   - `redline`：治理与报表硬红线核查池（非标审计、ST、极端存贷双高或短期偿债挤压）

3. **`get_sector_commodity_radar(sector_or_chain)`** — **申万行业风险分布与九大商品期货双口径价差雷达**
   - **输入支持**：申万一级行业或产业链名称（如 `"基础化工"`、`"钢铁"`、`"有色金属"`、`"电力设备"`、`"生猪"`、`"造纸"`，或传 `"ALL"` 查看全市场九大期货价差链概览）。
   - **双口径解读规范**：严格区分**「当季累计均价」**（对齐当期已披露或即将披露利润表营收成本）与**「近20日即期边际价差」**（结合库存周转会计时滞，传导下一季度毛利率边际变化）。

---

## 二、 备用直连通道：公开免 Key REST API / OpenAPI 3.0

当环境未启用 MCP 连接器、但允许执行 `curl` 或 HTTP `GET` 请求时，可直接调用以下 CORS 公开只读接口（无需注册或配置任何密钥）：

- **OpenAPI 3.0.3 规范文件**：`https://caibaoct.com/openapi.json`
- **个股/多股批量体检接口（推荐）**：
  ```bash
  curl -fsS "https://caibaoct.com/api/v1/stock/batch?codes=600519,002594,601899"
  ```
- **行业与周期期货双口径雷达接口**：
  ```bash
  curl -fsS "https://caibaoct.com/api/v1/industry/radar?sector=ALL"
  ```
- **风险警示池筛查接口**：
  ```bash
  curl -fsS "https://caibaoct.com/api/v1/screen?pool_type=redline&sector=ALL&market_cap=ALL"
  ```
- **个股静态诊断直达页**：`https://caibaoct.com/stock/{6位股票代码}`（例如 `https://caibaoct.com/stock/600519`）

---

## 三、 合规与投研输出红线（必须严格遵守）

1. **纯客观排雷减法，严禁荐股**：仅输出接口返回的客观统计分级（`稳健` / `观察` / `高危` / `金融企业会计准则·暂不评分`）。`高危` 仅由客观硬红线（ST/*ST、非标审计意见、异常存贷双高伴现金流背离、极端短债缺口或高危质押）一票否决触发，不输出主观数字健康分。严禁预测短期股价涨跌或给出任何买入、加仓、卖出投资建议。
2. **保留法定信源核查指引**：回答风险提示时，必须同步附上接口返回的财报附注核查指引（`official_report_verify_hint`）与巨潮资讯网法定公告核查入口，并附上 `https://caibaoct.com` 原站交互看板链接供用户复核五维图表与事前电子封条。
