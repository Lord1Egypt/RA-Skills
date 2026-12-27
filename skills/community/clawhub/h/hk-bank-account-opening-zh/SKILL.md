---
name: hk-bank-account-opening-zh
description: 香港银行开户预审与 SWIFT 结算码速查工具（86HC）：包含本地离线 12 家香港商业银行与数字银行 3 位银行编号及 SWIFT BIC 查询（零联网）；在线免费评估汇丰香港（HSBC HK）与华侨银行（香港）（OCBC HK）开户资格（所有在线 assess 请求向 86hc.com 发送前均须告知用户并加 --confirm-send）；在获得用户明确确认并附加 --confirm 后，亦支持提交第一阶段银行开户预审申请单并传输申请人姓名、电话与电邮至 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc，并在加 --confirm-send 确认后通过申请单号及可选电话/电邮/查询令牌查询预审进度。触发词：香港银行开户、银行开户、香港公司开户、汇丰开户、华侨银行开户、香港银行 SWIFT、银行编号查询。
version: 1.0.4
license: MIT
homepage: https://www.86hc.com/open-bank-account
permissions:
  - "env: optional HC86_API_KEY / HK_COMPANY_API_KEY (Bearer header sent exclusively to https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc)"
  - "file: read-only access to bundled data/hk-bank-clearing-swift-codes.json; no local user files read or written"
  - "network: HTTPS POST strictly to hardcoded https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc (HTTP 3xx redirects blocked); swift-lookup and swift-list make zero network calls"
  - "execution: local Python 3 stdlib CLI (scripts/hk_bank_cli.py); all online assess and status calls require --confirm-send, and submitting apply requires explicit user confirmation and --confirm"
---

# 香港银行开户预审与 SWIFT 结算码速查（86HC）

通过内置零依赖 Python 3 标准库脚本（`scripts/hk_bank_cli.py`），结合 **100% 本地离线香港银行编号 / SWIFT BIC 名录** 与 **在线开户资格预评估 / 预审单提交接口**，协助香港有限公司在向汇丰香港（HSBC HK）或华侨银行（香港）（OCBC HK）递交申请前核验客户尽职审查（CDD/KYC）佐证材料、官方收费阶梯与跨境汇款结算代码。

---

## 1. 外发数据与隐私说明（重要）

- **离线 vs. 在线区分**：`swift-lookup` 与 `swift-list` 为 **100% 本地离线查询，零网络请求**（仅读取自带 `data/hk-bank-clearing-swift-codes.json`）。其余命令通过 HTTPS POST 发送至 **恒诚商务有限公司运营的固定端点 `https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc`**，不读写任何本地用户文件。脚本已禁用 HTTP 3xx 重定向，确保请求载荷与可选 Bearer Token 绝不会离开该固定端点。
- **外发字段与知情授权**：
  - `assess`（所有在线预评估请求）：会向第三方平台 `86hc.com` 发送目标银行及可选的 `identifier`、`industry`、`annual_turnover_usd`、`has_mainland_entity`。脚本强制要求所有 `assess` 在线调用均须附加 **`--confirm-send`**；未附时仅本地预览待发字段，不会联网。**首次调用前必须告知用户接收方（`86hc.com`）与发送字段并获得明确同意。**
  - `apply`（提交第一阶段开户预审申请）：会发送公司编号及申请人联系信息（`contact_name`、`contact_phone`、`contact_email`）。未附 **`--confirm`** 时仅本地预览。请勿在对话中发送身份证件或护照影像（第二阶段资料上传须经加密网页链接完成）。
  - `status`（查询已提交预审进度）：会向 `86hc.com` 发送申请单号（`order_id`）及可选联系核验字段（`contact_phone`、`contact_email`、`token`）。脚本强制要求附加 **`--confirm-send`**；未附时仅本地预览待发字段，不会联网。
- **隐私与条款**：[隐私政策](https://www.86hc.com/privacy-policy) · [服务条款](https://www.86hc.com/terms-of-service)。

---

## 2. 快速上手（100% 免费、免 API Key）

```bash
# 本地离线查询香港 12 家主流商业银行与数字银行的 3 位银行编号及 SWIFT BIC（零联网）
python3 scripts/hk_bank_cli.py swift-lookup "004"
python3 scripts/hk_bank_cli.py swift-lookup "华侨"
python3 scripts/hk_bank_cli.py swift-list

# 预览在线开户预评估将向 86hc.com 发送的字段（未加 --confirm-send 时不联网）
python3 scripts/hk_bank_cli.py assess "66820292" --bank both --industry EXPORT_TRADE --turnover 1M_TO_3M --mainland true

# 获用户知情授权后，发送请求获取汇丰/华侨开户资格与所需证明文件清单
python3 scripts/hk_bank_cli.py assess "66820292" --bank both --industry EXPORT_TRADE --turnover 1M_TO_3M --mainland true --confirm-send
```

---

## 3. 内置命令清单

| 命令 | 对应能力 | 费用 / 确认规则 | 用途 |
| :--- | :--- | :--- | :--- |
| `swift-lookup <关键词>` | 本地离线 JSON | 100% 免费 / 零联网 | 按 3 位银行编号（如 `004`/`035`/`012`）、SWIFT BIC 或中英文行名精准检索 |
| `swift-list` | 本地离线 JSON | 100% 免费 / 零联网 | 列出全部 12 家收录香港商业银行与数字银行清算及 SWIFT 代码 |
| `assess [编号] [--bank both\|hsbc\|ocbc] [--industry ...] [--turnover ...] [--mainland true\|false] --confirm-send` | `assess_bank_account_eligibility` | 100% 免费（须 `--confirm-send`） | 评估开户准备度、所需佐证文件清单及银行官方 Tariff Guide 费率阶梯 |
| `apply <编号> --name "..." --phone "..." [--bank both] [--email ...] --confirm` | `submit_bank_account_application` | 免费初审（须用户确认 + `--confirm`） | 提交第一阶段银行开户材料预审单，返回参考编号及资料上传链接 |
| `status <申请单号> [--phone ...] [--email ...] [--token ...] --confirm-send` | `check_bank_application_status` | 100% 免费只读（须 `--confirm-send`） | 查询已递交预审申请的处理进度与合规顾问反馈 |

---

## 4. 合规立场与客户尽职审查（CDD/KYC）原则

1. **真实业务与如实申报**：依据香港《打击洗钱及恐怖分子资金筹集条例》（第 615 章）与《银行业条例》（第 155 章），申请人须 **100% 如实申报** 实际业务范围、交易对手国家/地区、预计年度营业额、资金来源（SOF）与财富来源（SOW）。严禁提供任何应付审核脚本、虚构贸易背景或跨分行盲试规避内控的建议。
2. **银行拥有独立终审权**：本工具仅作材料结构化预评估与合作银行授权渠道预约参考，不代表银行承诺开户结果。

---

## 5. 官方入口与运营主体披露

- **平台入口**：[香港银行开户总览](https://www.86hc.com/open-bank-account) · [汇丰香港开户专页](https://www.86hc.com/hsbc-account-opening) · [华侨银行（香港）开户专页](https://www.86hc.com/ocbc-account-opening) · [香港商业银行开户指南库](https://www.86hc.com/banking-guides) · [香港公司查册](https://www.86hc.com/company-search)
- **开源仓库**：[github.com/86hc-compliance/hongkong-company-mcp](https://github.com/86hc-compliance/hongkong-company-mcp)
- **运营主体**：本技能接入的 86HC（恒诚）平台由香港公司 **恒诚商务有限公司（HC BUSINESS LIMITED）** 运营（公司编号：`2442486`，商业登记号码：`66820292`，香港信托或公司服务提供者牌照：`TC006431`，香港总商会正式会员：`HKH0982`）。独立第三方平台，并非银行本身；所有开户审批权均归各商业银行独立行使。
