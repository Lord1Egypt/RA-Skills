# CAD 综合识图与批量证据提取（cad-suite 0.4.13）

`cad-suite` 是一个**云端按图计费 Skill**。SkillHub 下载包只含轻客户端、协议说明和自检脚本；核心识图引擎、十二个专业模块、工具链和结果存储都在生产服务端，不随下载包分发。

## 能做什么

- 综合识图：把 CAD 图纸整理为结构化候选台账、复核清单和阶段报告。
- 批量识图：一次处理多张图，保留逐图状态、降级原因和候选汇总。
- 跨图核对：楼层、专业、图纸配对、轴网和规格一致性提示。
- 碰撞提示：基于 2D 几何与属性的跨专业候选，不是 BIM 碰撞。
- 专业派发：土建、装饰、安装、园林、市政、钢结构、土方；缺前置数据时明确降级。

所有结果固定 `final_quantity=false`，不能用于结算或正式报价。

## 安装与运行

需要 Node.js 18+ 和 `alipay-bot`（仅自动付款入口需要；用户也可按 402 账单手动付款）。

```bash
node scripts/pay-driver.mjs probe --files 图纸目录 --operation batch --unit mm
node scripts/pay-driver.mjs pay --order <out_trade_no>
node scripts/pay-driver.mjs complete --proof-file ~/.cad-suite/payment-proof.txt
node scripts/pay-driver.mjs fetch
node scripts/pay-driver.mjs status
```

- `probe` 免费，只发送类型、大小和 SHA-256。
- 用户确认账单并付款后，`complete` 才上传图纸。
- 结果默认保留 30 分钟，TTL 到期返回 `410`，不会重复收费或重跑。
- 公司图纸和施工资料禁止上传；详见 [privacy.md](references/privacy.md)。

## 收费真相

下载本身不会产生扣费。第一次正式处理会返回 HTTP 402 账单；只有用户本人完成支付宝付款并提交有效凭证后，云端才执行。SkillHub 是否把该技能标记为平台服务化扣费，必须以 SkillHub 后台实际配置和订单明细为准，不能仅凭下载量推断收入。

## 发布包

发布包明确排除：本机识图入口、专业模块源码、vendor 二进制、样例图纸、订单库、密钥、支付凭证和生产配置。

运行自检：

```bash
python3 scripts/check_client.py
```

通过后输出 `CLIENT_OK`。完整收费协议见 [pay-protocol.md](references/pay-protocol.md)，边界见 [boundaries.md](references/boundaries.md)。
