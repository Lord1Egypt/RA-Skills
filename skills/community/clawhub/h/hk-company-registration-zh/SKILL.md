---
name: hk-company-registration-zh
description: "香港公司注册核名、离岸公司设立费用测算与香港公司秘书合规助手（86HC）：包含本地离线 2026/27 年度法团成立表格（Form NNC1 电子 HK$ 1,545）与一年期商业登记证（BRC HK$ 2,350，合计官费 HK$ 3,895）明细试算及香港前 50 高密度商业大厦地址核查（零联网）；在线免费核名仅将拟用中英文公司名称通过 HTTPS 发送至 https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc（无付费下单或个人证件上传）。触发词：香港公司注册、注册香港公司、离岸公司、香港公司秘书、香港公司核名、NNC1、商业登记证费用、注册办事处地址。"
version: 1.0.4
license: MIT
homepage: https://www.86hc.com/company-incorporation
permissions:
  - "env: optional HC86_API_KEY / HK_COMPANY_API_KEY (Bearer header sent exclusively to https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc)"
  - "file: read-only access to bundled data/hk-buildings-top50.json; no local user files read or written"
  - "network: HTTPS POST strictly to hardcoded https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc for name-check only (HTTP 3xx redirects blocked); fee-quote and building-check make zero network calls"
  - "execution: local Python 3 stdlib CLI (scripts/hk_registration_cli.py); no paid order or submission commands"
---

# 香港公司注册核名与设立费用测算（86HC）

通过内置零依赖 Python 3 标准库脚本（`scripts/hk_registration_cli.py`），面向跨境电商、外贸团队与拟在港设立私人股份有限公司的企业主，提供 **100% 免费免 Key 拟用名称查重**、**2026/27 年度官方设立规费离线拆解**，以及 **香港前 50 高密度注册商业大厦地址离线核查**。

---

## 1. 外发数据与隐私说明

- **离线 vs. 在线区分**：`fee-quote` 与 `building-check` 为 **100% 本地离线运算，零网络请求**（仅读取本技能包自带的 `data/hk-buildings-top50.json`）；`name-check` 会通过 HTTPS POST 将拟用中英文公司名称发送至 **恒诚商务有限公司运营的固定端点 `https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc`**，用于检索 394.3 万+ 法团数据库重名与受限字眼。脚本已禁用 HTTP 3xx 重定向，确保请求载荷与可选 Bearer Token 绝不会离开该固定端点。
- **不涉个人敏感数据**：本技能不含任何付费下单、银行申请或证件上传命令；若拟用名称包含未公开新品牌信息，请在调用 `name-check` 前先告知用户接收方为 `86hc.com` 并获得同意。
- **隐私与条款**：[隐私政策](https://www.86hc.com/privacy-policy) · [服务条款](https://www.86hc.com/terms-of-service)。

---

## 2. 快速上手（100% 免费、免 API Key）

```bash
# 本地离线输出 2026/27 年度香港私人股份有限公司设立官费与服务档位明细（零联网）
python3 scripts/hk_registration_cli.py fee-quote --mode electronic --tier self

# 本地离线核查拟用注册办事处商业大厦是否属于前 50 高密度地址（零联网）
python3 scripts/hk_registration_cli.py building-check "好景"

# 在线核查拟用中英文名称重名、受限字眼及银行 KYC 友好度（仅发送拟用名称至 86hc.com）
python3 scripts/hk_registration_cli.py name-check --en "APEX CLOUD TECH LIMITED" --zh "鼎云科技有限公司"
```

---

## 3. 内置命令清单

| 命令 | 对应能力 | 费用 / 联网 | 用途 |
| :--- | :--- | :--- | :--- |
| `fee-quote [--mode electronic\|paper] [--tier self\|standard\|vip]` | 本地离线计算 | 100% 免费 / 零联网 | 精确拆解 `Form NNC1` 注册官费、一年期 `BRC` 商业登记费与破产欠薪保障基金征费及透明服务档位 |
| `building-check <大厦中英文名>` | 本地离线 JSON | 100% 免费 / 零联网 | 检索全港登记公司密度前 50 商业大厦名单与公司数量 |
| `name-check [--en "英文名"] [--zh "中文名"]` | `check_company_name_availability` | 100% 免费 / 在线只读 | 对照 394.3 万+ 香港法团核查重名、第 622A/622B 章受限字眼、评估银行 KYC 友好度并返回备选名 |

---

## 4. 2026/27 香港私人股份有限公司设立官费基准

| 费用项目 | 电子提交（e-Registry） | 印本提交（Paper） | 依据 |
| :--- | :---: | :---: | :--- |
| **法团成立表格（Form NNC1）注册费** | `HK$ 1,545` | `HK$ 1,720` | 公司注册处（第 622K 章） |
| **1 年期商业登记费 + 破产欠薪保障基金征费（BRC）** | `HK$ 2,200 + HK$ 150 = HK$ 2,350` | `HK$ 2,350` | 税务局商业登记署（第 310 章） |
| **政府官费合计（1 年期）** | **`HK$ 3,895`** | **`HK$ 4,070`** | — |
| **可选专业设立服务档位（不含政府官费）** | 自助 `HK$ 600` · 标准 1v1 `HK$ 2,000` · 高级顾问 `HK$ 5,000` | 同左 | 86HC 透明公开价目 |

> **合规提示**：依据第 622 章，香港私人股份有限公司无“注册资本”及“章程大纲”概念，仅登记 **已发行股本与缴足股款** 及 **组织章程细则**；注册办事处须为香港实体地址（禁用邮政信箱），且唯一董事不可兼任同一公司的法定公司秘书。

---

## 5. 官方入口与运营主体披露

- **平台入口**：[香港公司总览](https://www.86hc.com/hong-kong-company) · [在线设立香港有限公司（NNC1）](https://www.86hc.com/company-incorporation) · [公司核名工具](https://www.86hc.com/name-tool) · [注册办事处地址校验工具](https://www.86hc.com/address-tool) · [香港商业大厦名录](https://www.86hc.com/building) · [法定文件样张库](https://www.86hc.com/samples)
- **开源仓库**：[github.com/86hc-compliance/hongkong-company-mcp](https://github.com/86hc-compliance/hongkong-company-mcp)
- **运营主体**：本技能接入的 86HC（恒诚）平台由香港公司 **恒诚商务有限公司（HC BUSINESS LIMITED）** 运营（公司编号：`2442486`，商业登记号码：`66820292`，香港信托或公司服务提供者牌照：`TC006431`，香港总商会正式会员：`HKH0982`）。独立第三方平台，并非政府登记机关；实际政府规费以递交当日公司注册处与税务局公布为准。
