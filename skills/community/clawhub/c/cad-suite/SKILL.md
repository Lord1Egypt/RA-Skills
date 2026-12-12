---
name: cad-suite
slug: cad-suite
displayName: CAD 综合识图与批量证据提取
summary: "云端综合识图、批量识图、跨图核对、碰撞提示和专业派发；按图计费，输出候选台账。"
version: 0.4.13
platforms: [macos, windows, linux]
author: lis
license: CC-BY-NC-SA-4.0
description: "云端综合识图、批量图纸核对、碰撞提示与候选台账，按图付费，不替代结算。"
i18n:
  en: README.en.md
  zh: README.md
locale: zh-CN
locales: [zh-CN, en-US]
---

# cad-suite

## 能力与边界

本技能下载包是**轻客户端**。识图、批量处理、跨图核对、碰撞候选、专业派发和结果存储都在云端；本机不安装十二个模块，也不运行正式识图引擎。

- 适合：综合识图、批量识图、跨图一致性核对、碰撞提示、候选台账和专业派发。
- 不适合：结算、对量、正式报价、BIM 级碰撞结论。
- 所有结果固定 `final_quantity=false`，必须人工复核。
- 公司图纸、施工资料、客户信息**禁止上传**；只可提交合成图或已明确授权外发的图纸。

## 收费与用户确认

下载和安装免费；正式处理按输入张数计费，标准价 `0.50 元/张`，以 402 账单为准。`probe` 免费且只发送文件类型、大小和 SHA-256，不发送文件名、路径或图纸字节。

执行 `pay` 前必须由用户本人确认本次张数和金额。助手不得自行完成支付，不得代填支付宝，也不得在对话或日志中回显支付凭证。

## 标准流程

```bash
# 1. 免费探测：目录、多个 --files 或单个 --file
node scripts/pay-driver.mjs probe --files 图纸目录 --operation batch --unit mm

# 2. 确认 402 账单后由用户支付
node scripts/pay-driver.mjs pay --order <out_trade_no>

# 3. 付款后上传；凭证放私有文件，避免出现在命令行历史
node scripts/pay-driver.mjs complete --proof-file ~/.cad-suite/payment-proof.txt

# 4. 结果过期前可再次取回（可选）
node scripts/pay-driver.mjs fetch

# 5. 查看订单状态（可选）
node scripts/pay-driver.mjs status
```

可用 `operation`：

| operation | 用途 |
|---|---|
| `recognize` | 单图或少量图综合识图 |
| `batch` | 多图批量识图与候选台账 |
| `compare` | 跨图配对、楼层/专业一致性核对 |
| `clash` | 2D 跨专业碰撞提示，不是 BIM 碰撞 |
| `dispatch` | 向土建、装饰、安装、园林、市政、钢结构派发 |

常用参数：

```bash
--files <文件或目录>        可重复；目录会递归收集 DWG/DXF/DWT
--operation <动作>         默认单图 recognize、多图 batch
--targets a,b             专业派发目标；targets 为空时不生成工程量
--unit mm|cm|m|ft         图纸无法读出单位时必填
--with-clash              批量结果附带碰撞提示
--out-dir <目录>           结果保存目录
```

`probe` 状态文件位于 `~/.cad-suite/pay-state/`，权限 `0600`；结果默认写入 `~/.cad-suite/results/<订单号>/`。客户端固定使用经校验的生产 HTTPS 入口，不提供任意服务地址覆盖；不要把图纸提交到其他域名。

## 结果读取

优先读取 `SUITE-REPORT.md`，再核对 `result.json`：

- 看 `operation`、`file_count`、`targets`、`exit_code`。
- 看阶段是否为 `ok/degraded/unavailable`，降级项不是通过。
- 看 `final_quantity=false`，不得写成结算量。
- 看碰撞结果是提示项，必须结合原图复核。

## 失败处理

| 状态 | 含义 |
|---|---|
| `HTTP 402` | 未付款或凭证无效；不要重复下单，先核对原订单 |
| `HTTP 409` | 文件、张数或处理参数与账单不一致；未执行、未履约 |
| `HTTP 422` | 文件头不是可解析 CAD；未做履约确认 |
| `HTTP 410` | 结果暂存期已过；不会重复收费或重跑 |
| `HTTP 502/504` | 服务未完成或超时；保留订单号联系服务方 |

详细协议见 [references/pay-protocol.md](references/pay-protocol.md)，数据边界见 [references/privacy.md](references/privacy.md)，能力限制见 [references/boundaries.md](references/boundaries.md)。
