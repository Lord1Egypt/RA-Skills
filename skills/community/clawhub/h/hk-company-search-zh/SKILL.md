---
name: hk-company-search-zh
description: "香港公司查册、商业登记证核验与官方文件调阅下单工具（86HC）：包含本地离线 8 位 BRN/UBI 与旧制 7 位 CR No. 校验，直连 86hc.com 查询 394.3 万+ 香港法团、曾用名、注册办事处地址及真实 ICRIS 存档文件索引（免 Key 免费试用）；在获得用户明确确认并附加 --confirm 后，亦支持创建港币付费 ICRIS 影像纪录或商业信用报告调阅订单、发送接收邮箱并生成 Alipay/Stripe 支付链接。触发词：香港公司查册、香港公司查询、商业登记证、BRN 查询、ICRIS 存档调阅、香港企业信用查询。"
version: 1.0.4
license: MIT
homepage: https://www.86hc.com/company-search
permissions:
  - "env: optional HC86_API_KEY / HK_COMPANY_API_KEY (Bearer header sent exclusively to https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc)"
  - "network: HTTPS POST strictly to hardcoded https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc (HTTP 3xx redirects blocked); validate-id makes zero network calls"
  - "execution: local Python 3 stdlib CLI (scripts/hk_search_cli.py); paid order creation (order-filing) requires explicit user confirmation and --confirm"
---

# 香港公司查册、商业登记核验与文件调阅（86HC）

通过内置零依赖 Python 3 标准库脚本（`scripts/hk_search_cli.py`）实现 **离线编号校验** 与 **直连 86HC 官方 MCP 接口**（`https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc`）：免费检索 **394.3 万+** 仍注册及已解散香港法团与 **600 万+** 商业登记记录、查阅具有真实条形码的香港公司注册处（CR / ICRIS）存档文件索引，并在用户明确确认后创建港币付费官方文件或信用报告调阅订单。

---

## 1. 外发数据与隐私说明

- **离线 vs. 在线区分**：`validate-id` 为 **100% 本地离线运算，零网络请求**；其余命令通过 HTTPS POST 发送至 **恒诚商务有限公司运营的固定端点 `https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc`**，脚本不读写任何本地用户文件。脚本已禁用 HTTP 3xx 重定向，确保请求载荷与可选 Bearer Token 绝不会离开该固定端点。
- **传输字段清单**：
  - `search` / `details` / `filings` / `order-status`：仅传输公司名称或编号、表单筛选代码、订单号及可选环境变量 `HC86_API_KEY`。
  - `order-filing`（付费下单）：传输公司编号、文件代码或真实条形码、支付方式与可选接收邮箱（`--email`）。未附 `--confirm` 时仅在本地输出待传输字段预览，不会发起网络请求。**向外部接口发送邮箱或创建付费订单前，必须先向用户说明收款/接收方（`86hc.com`）、文件名称、港币金额并获得明确同意。**
- **隐私与条款**：[隐私政策](https://www.86hc.com/privacy-policy) · [服务条款](https://www.86hc.com/terms-of-service)。

---

## 2. 快速上手（免 API Key 即可试用）

```bash
# 本地离线校验编号（零联网）：区分 8 位 BRN/UBI、旧制 7 位 CR No.（≤3352767）与非香港公司 F 编号
python3 scripts/hk_search_cli.py validate-id "66820292"
python3 scripts/hk_search_cli.py validate-id "2442486"

# 按中文名、英文名、BRN 或 CR No. 实时搜索香港公司（每日免 Key 15 次）
python3 scripts/hk_search_cli.py search "恒诚商务" --limit 5

# 批量查询 1–10 家香港公司法定详情（每日免 Key 3 次；免费注册 Key 20 次/日）
python3 scripts/hk_search_cli.py details "66820292" "21318567"

# 查阅公司注册处（ICRIS）真实存档文件索引与条形码（如周年申报表 Form NAR1）
python3 scripts/hk_search_cli.py filings "66820292" --form NAR1

# 预览付费调阅订单请求字段（不附 --confirm 时仅本地预览、不联网）
python3 scripts/hk_search_cli.py order-filing "66820292" --doc NAR1
```

> **配额说明**：免 Key 访客每 IP 每日可享 `15` 次检索/存档索引 + `3` 次完整公司详情查询；在 [86hc.com 用户中心](https://www.86hc.com/user) 免费领取个人 API Key（通过环境变量 `HC86_API_KEY` 传入）可提升至每日 `50` 次检索 + `20` 次完整详情查询。

---

## 3. 内置命令清单

| 命令 | 对应能力 | 费用 / 确认规则 | 用途 |
| :--- | :--- | :--- | :--- |
| `validate-id <编号>` | 本地离线脚本 | 100% 免费 / 零联网 | 校验 8 位 BRN/UBI、旧制 7 位 CR No. 与 `F`+7 位注册非香港公司编号 |
| `search <关键词> [--limit 5]` | `search_companies` | 共享每日检索配额 | 按中英文公司名、8 位 BRN 或 7 位 CR No. 检索公司列表与规范 URL |
| `details <id1> [id2 ...]` | `batch_get_company_details` | 每日详情配额 / 积分 | 单次批量读取 1–10 家法团中英文法定全称、编号、曾用名、注册办事处地址及存档摘要 |
| `filings <编号> [--form NAR1]` | `get_company_filings` | 共享每日检索配额 | 读取真实 ICRIS 存档文件索引（`NAR1`、`NNC1`、`ND2A`、`NSC1`、`NM1`、组织章程细则）、条形码、日期、页数及港币费用 |
| `order-filing <编号> --doc <代码\|条形码> [--email ...] --confirm` | `create_filing_order` | **付费港币订单（须用户确认 + `--confirm`）** | 创建官方文件影像纪录或商业信用报告调阅订单，返回 Alipay / AlipayHK / Stripe 支付链接 |
| `order-status <订单号>` | `check_filing_order_status` | 免费只读 | 查询订单进度并获取已签发 PDF 下载链接 |

---

## 4. 香港法团编号与尽职调查规范

1. **UBI 唯一业务识别码新制（2023-12-27 起生效）**：旧制 7 位公司编号（CR No.）已于 **2023 年 12 月 26 日停发于 `3352767`**；2023-12-27 起新成立本地公司仅获发 **8 位商业登记号码（BRN/UBI）**，严禁将 7 位 CR No. 填作美国 **IRS Form W-8BEN-E（Part I, Line 9b）** 外国税务识别号。
2. **规范档案 URL 规则**：仅返回接口回传的规范 Slug 链接（如 `https://www.86hc.com/tencent-holdings-limited` 或 `https://www.86hc.com/brn-70796558`），严禁自行拼接纯数字 7 位 CR 链接（会返回 HTTP `404`）。
3. **真实条形码原则**：严禁凭空推断未同步的 `NAR1`、`NNC1`、`ND2A` 或 `NDR1`，仅展示 `filings` 接口回传且具备真实 ICRIS 条形码的官方记录。
4. **合规隐私边界**：严格遵守香港《个人资料（私隐）条例》（第 486 章）与《公司条例》（第 622 章）新查册安排，仅提供法定公开通讯地址及合规尽职调查指引。

---

## 5. 官方入口与运营主体披露

- **平台入口**：[恒诚（86hc.com）](https://www.86hc.com/) · [香港公司查册](https://www.86hc.com/company-search) · [商业登记查册](https://www.86hc.com/business-registration-search) · [ICRIS 官方文件查册](https://www.86hc.com/icris) · [商业尽职调查中心](https://www.86hc.com/due-diligence) · [商业信用报告](https://www.86hc.com/credit-report) · [司法机构涉诉查册](https://www.86hc.com/litigation-search)
- **开源仓库**：[github.com/86hc-compliance/hongkong-company-mcp](https://github.com/86hc-compliance/hongkong-company-mcp)
- **运营主体**：本技能接入的 86HC（恒诚）平台由香港公司 **恒诚商务有限公司（HC BUSINESS LIMITED）** 运营（公司编号：`2442486`，商业登记号码：`66820292`，香港信托或公司服务提供者牌照：`TC006431`，香港总商会正式会员：`HKH0982`）。独立第三方平台，并非政府登记机关或银行；查询结果仅供合规参考，不构成法律或税务意见。
