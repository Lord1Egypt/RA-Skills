# 默认问题

| 序号 | 中文 | English |
| --- | --- | --- |
| 1 | 帮我诊断索尼 WH-1000XM5 在 AI 商品推荐中的表现。 | Diagnose how the Sony WH-1000XM5 performs in AI product recommendations. |
| 2 | 当用户询问“适合养宠家庭的吸尘器”时，AI 会推荐戴森 V15 Detect 吗？ | Does AI recommend the Dyson V15 Detect when users ask about vacuum cleaners for homes with pets? |
| 3 | 帮我查看 iPhone 16 Pro 的商品诊断报告，区分商品卡展示、回答正文提及和引用证据。 | Review the iPhone 16 Pro product diagnosis report, separating product card appearances, response mentions, and cited evidence. |

## 无连接器验收示例

用户首次诊断宝马 M4，未绑定品牌且工具列表为空。按该车型输出配置单，不要求补 brandId。可见度和报告未取得，本笔待报价。

没有服务端报价时，用户回复“同意”后仍保留待报价；连接恢复且取得真实报价后再展示这笔费用。

用户要求用企业 ID 为宝马 M4 直接诊断、总预算 200 积分：沿用可核验的 organizationId，略去 brandId。无连接时先交商品、待审问题与平台偏好。例如自然推荐可问“有哪些高性能双门轿跑值得关注？”，点名问题可问“宝马 M4 是否适合日常通勤？”。注明本地拟题，报价待取得。连接恢复后获取真实选项和报价，核对剩余预算，再逐笔确认。

用户只查上次报告的两项比例，但只附商品卡指标截图：直接交付图中可辨认的商品卡原值和来源；正文比例及看不到的有效分母分别注明缺项。要求附同类商品时，可另列同一报告中可见的对照证据，不据此填目标 SKU 的缺项。
