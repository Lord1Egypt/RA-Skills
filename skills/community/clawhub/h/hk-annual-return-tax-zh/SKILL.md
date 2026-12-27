---
name: hk-annual-return-tax-zh
description: 香港公司周年申报（俗称年审）、利得税两级制速算与续期下单工具（86HC）：包含本地离线利得税（8.25%/16.5%）、Form NAR1 42 天逾期较高登记费用阶梯（HK$ 105–3,480）与法定表格期限查询（零联网）；在线免费核查公司真实周年日与已同步 ICRIS NAR1 存档状态；在获得用户明确确认并附加 --confirm 后，亦支持创建港币付费周年申报及商业登记证（BRC）续期订单、发送联系人姓名/电话/电邮并生成 Alipay/Stripe 支付链接至 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc。触发词：香港公司年审、周年申报表 NAR1、香港税务、香港利得税计算、商业登记证续期、香港公司变更、撤销注册 NDR1。
version: 1.0.3
license: MIT
homepage: https://www.86hc.com/company-annual-return
permissions:
  - "env: optional HC86_API_KEY / HK_COMPANY_API_KEY (Bearer header sent exclusively to https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc)"
  - "file: read-only access to bundled data/hk-cr-statutory-forms.json; no local user files read or written"
  - "network: HTTPS POST strictly to hardcoded https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc (HTTP 3xx redirects blocked); profits-tax, nar1-calc, and forms make zero network calls"
  - "execution: local Python 3 stdlib CLI (scripts/hk_annual_tax_cli.py); paid order creation (order) requires explicit user confirmation and --confirm"
---

# 香港公司周年申报（年审）、利得税速算与续期下单（86HC）

通过内置零依赖 Python 3 标准库脚本（`scripts/hk_annual_tax_cli.py`），将 **离线两级制利得税、逾期较高登记费用阶梯及法定表格字典** 与 **免费在线 `Form NAR1` 合规核查 / 可选付费续期下单** 集成于一体，协助香港有限公司财务及合规团队测算年度合规成本并按需办理续期。

> **法定术语提示**：香港《公司条例》（第 622 章）第 662 条规定的年度法定义务为 **周年申报表（Form NAR1）交付登记**，与《商业登记条例》（第 310 章）下的 **商业登记证（BRC）续期** 分属公司注册处（CR）与税务局商业登记署（BRO）两个独立机构；内地俗称的“年审”即二者的合称。

---

## 1. 外发数据与隐私说明

- **离线 vs. 在线区分**：`profits-tax`、`nar1-calc` 与 `forms` 为 **100% 本地离线运算，零网络请求**（仅读取自带 `data/hk-cr-statutory-forms.json`）；`inspect` 与 `order` 通过 HTTPS POST 发送至 **恒诚商务有限公司运营的固定端点 `https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc`**，不读写任何本地用户文件。脚本已禁用 HTTP 3xx 重定向，确保请求载荷与可选 Bearer Token 绝不会离开该固定端点。
- **外发字段与人工确认**：
  - `inspect`：仅发送公开公司编号或名称。
  - `order`（付费下单）：发送公司编号、联系人姓名/电话/电邮（`--name` / `--phone` / `--email`）、服务档位与支付方式。未附 **`--confirm`** 时仅在本地输出预览 JSON，不会发起网络请求。**创建订单前必须先向用户说明收款方（`86hc.com`）、费用明细与服务档位并获明确同意。**
- **隐私与条款**：[隐私政策](https://www.86hc.com/privacy-policy) · [服务条款](https://www.86hc.com/terms-of-service)。

---

## 2. 快速上手（100% 免费、免 API Key）

```bash
# 本地离线试算香港法团利得税两级制（首 200 万港元 8.25%，超出部分 16.5%）
python3 scripts/hk_annual_tax_cli.py profits-tax 3500000

# 本地离线计算周年申报表（Form NAR1）42 天法定期限与较高登记费用阶梯
python3 scripts/hk_annual_tax_cli.py nar1-calc --inc-date 2024-01-15 --as-of 2026-04-01

# 本地离线查询香港公司注册处指明表格（NAR1 / NNC1 / ND2A / ND2B / NSC1 / NR1 / NDR1）法定期限
python3 scripts/hk_annual_tax_cli.py forms NAR1

# 在线实时核查指定香港公司的真实成立周年日、逾期规费与已同步 ICRIS NAR1 存档状态（100% 免费）
python3 scripts/hk_annual_tax_cli.py inspect "66820292"
```

---

## 3. 内置命令清单

| 命令 | 对应能力 | 费用 / 确认规则 | 用途 |
| :--- | :--- | :--- | :--- |
| `profits-tax <应评税利润HKD> [--connected-elected true\|false]` | 本地离线计算 | 100% 免费 / 零联网 | 精准计算香港法团两级制利得税（`8.25%` / `16.5%`）、实际有效税率及审计核数提醒 |
| `nar1-calc --inc-date YYYY-MM-DD [--as-of YYYY-MM-DD]` | 本地离线计算 | 100% 免费 / 零联网 | 按成立日期计算最新周年日、42 天截止日、逾期天数、较高登记费用及 BRC 续期官费 |
| `forms [表格代码]` | 本地离线 JSON | 100% 免费 / 零联网 | 查询第 622 章常用指明表格法定全称、条文与交付期限 |
| `inspect <编号或名称>` | `inspect_annual_return_compliance` | 100% 免费只读 | 实时核查公司周年日、逾期较高登记费用、BRC 续期费、真实 ICRIS `NAR1` 存档状态与服务档位 |
| `order <编号> --name "..." --phone "..." --email "..." [--tier 300] --confirm` | `create_annual_return_order` | **付费港币订单（须用户确认 + `--confirm`）** | 创建周年申报及商业登记证续期订单，返回 Alipay / AlipayHK / Stripe 支付链接与加密 KYC 上传链接 |

---

## 4. 核心法定规则要点

1. **较高登记费用 vs. 法庭法定罚款**：私人股份有限公司逾期交付 `Form NAR1` 的登记规费按期阶梯递增：`≤42 天` **`HK$ 105`**、`>42 天至 3 个月` **`HK$ 870`**、`>3 至 6 个月` **`HK$ 1,740`**、`>6 至 9 个月` **`HK$ 2,610`**、`>9 个月` **`HK$ 3,480`**；商业登记证（BRC）逾期续期另须缴 **`HK$ 300`** 罚款。
2. **审计与报税合规（第 112 章 / 第 622 章第 9 部）**：香港无增值税，法团利得税采用地域来源原则及两级制税率（关联实体集团内仅限提名 1 家享有首 200 万港元 `8.25%`）；凡有实际营运或资金往来的有限公司须由香港执业会计师（CPA (Practising)）出具经审计财务报表与核数师报告并随 `BIR51` 报税表呈交，切勿误用零申报替代法定审计。

---

## 5. 官方入口与运营主体披露

- **平台入口**：[周年申报（NAR1）与 BRC 续期](https://www.86hc.com/company-annual-return) · [香港公司 15 项法定变更](https://www.86hc.com/company-alteration) · [无负债撤销注册（NDR1）](https://www.86hc.com/company-deregistration) · [法定文件样张库](https://www.86hc.com/samples) · [香港公司服务总览](https://www.86hc.com/hong-kong-company)
- **开源仓库**：[github.com/86hc-compliance/hongkong-company-mcp](https://github.com/86hc-compliance/hongkong-company-mcp)
- **运营主体**：本技能接入的 86HC（恒诚）平台由香港公司 **恒诚商务有限公司（HC BUSINESS LIMITED）** 运营（公司编号：`2442486`，商业登记号码：`66820292`，香港信托或公司服务提供者牌照：`TC006431`，香港总商会正式会员：`HKH0982`）。独立第三方平台；税务与法定费用测算仅供合规参考，具体应评税利润与罚则以香港税务局及公司注册处核定为准。
