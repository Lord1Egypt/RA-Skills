# 比亚迪海豹06选车与订单核验

用户只说海豹06时，结合三厢、旅行车、两厢和纯电或插混的线索确定范围。无法确定时先问一个能区分车型的问题，并说明已知的用途差异。海狮06属于另一车系。

| 车型 | 每次回答时回访的比亚迪官网入口 |
|---|---|
| 2027 款海豹06EV 三厢纯电 | [车型](https://www.byd.com/cn/ocean-home/models/haibao/27-haibao-06-ev) · [订购](https://www.byd.com/cn/order-optional?goods_id=10056) |
| 2027 款海豹06 DM-i 三厢插混 | [车型](https://www.byd.com/cn/ocean-home/models/haibao/27-haibao-06-dm-i) · [订购](https://www.byd.com/cn/order-optional?goods_id=10057) |
| 2026 款海豹06 DM-i 旅行版 | [车型](https://www.byd.com/cn/ocean-home/models/haibao/26-haibao-06-dm-i-lvxing) · [订购](https://www.byd.com/cn/order-optional?goods_id=10043) |
| 2026 款海豹06 GT 两厢纯电 | [车型](https://www.byd.com/cn/ocean-home/models/haibao/26-haibao-06-GT) · [订购](https://www.byd.com/cn/order-optional?goods_id=10044) |

官网案例。2026 款 GT 车型页宣传 10%→70% 5 分钟、10%→97% 9 分钟。旅行版展示最高 300 km CLTC 纯电续航及 74 kW 直流充电、30%→80% 20 分钟，须定位对应版型。比较充电速度时列起止电量和条件，逐款查三厢纯电的参数。插混的纯电续航、综合续航分别标示。

查当期价格、充电礼、选装、分期时，从对应车型进入配置及订单，核对商品、年款、版型、城市和活动期限。超享版旧官网链接曾出现仅适用 2026 年 9 月开票的权益，当前是否可享需重新查。页面正文或订购数据不可读时，说明具体待核字段，请买家出示当期具名报价，再按现金与贷款总支出对账。

2026-12-11 回访：旧三厢 EV 和 DM-i 超享版车型 URL 返回 404，官网车型菜单已有上表 2027 款入口。用户明确询问旧年款时仍须查目标年款库存与订单，保留旧年款和新年款的区别。上述四个商城链接返回 HTTP 200，具体版型接单和权益须读到对应订单内容才能确认。

## 逐版公示价及天神之眼 B

配置页仅展示车系功能时，回访同商品的逐版订购数据与商品权益正文。逐版数据为 [EV](https://cms-api.byd.com/car/byd/cn/getFinanceGoodsAttrListByPid?goodsId=10056)、[DM-i](https://cms-api.byd.com/car/byd/cn/getFinanceGoodsAttrListByPid?goodsId=10057)、[旅行版](https://cms-api.byd.com/car/byd/cn/getFinanceGoodsAttrListByPid?goodsId=10043)、[GT](https://cms-api.byd.com/car/byd/cn/getFinanceGoodsAttrListByPid?goodsId=10044)。权益查同 ID 的 getGoodsInfoById，核对车型名称、完成订购或开票期限、适用人群和叠加条件。接口名称含 Finance，但车款条目只证明公示价，本身无法计算实际月供。

2026-12-11 读到的具名订购条目：

| 车型 | 基础版列价 | 对应选装天神之眼 B 条目 |
|---|---:|---:|
| 2027 款 EV 530 尊享 | 129,900 元起 | 141,900 元起 |
| 2027 款 DM-i 230 尊享 | 119,900 元起 | 131,900 元起 |
| 2026 款 DM-i 旅行版 200 智享 | 119,900 元 | 131,900 元 |
| 2026 款 GT 520 海浪 Plus | 139,900 元 | 151,900 元 |

以上四组报价差均为 12,000 元。本表针对所列选装组合，其他车款的功能与价格按逐版配置另核。关于 2027 款 EV 闪充，官方商品页也展示了闪充平台，应继续确认具体版型和充电桩条件。

## 金融和充电权益

2026-12-11 回访四个官方商品的权益正文。每次回答都打开所问车型的链接，重新确认日期和实际订单资格。

| 车型与官方权益 | 公示金融 | 公示充电权益 |
|---|---|---|
| [2027 EV](https://cms-api.byd.com/car/byd/cn/getGoodsInfoById?goodsId=10056) | 最低零首付、最长 5 年的方案；首付 50% 起、24 期免息方案 | 非营运车辆自交车起 12 个月免费闪充，每月 300 度，可在权益期内结转，不可透支 |
| [2027 DM-i](https://cms-api.byd.com/car/byd/cn/getGoodsInfoById?goodsId=10057) | 同样分别列低首付和 24 期免息 | 本期权益正文未列同款闪充或家充桩礼 |
| [2026 DM-i 旅行版](https://cms-api.byd.com/car/byd/cn/getGoodsInfoById?goodsId=10043) | 同样分别列低首付和 24 期免息 | 符合安装条件者自交车起两年内可领免费 7 kW 桩及安装服务 |
| [2026 GT](https://cms-api.byd.com/car/byd/cn/getGoodsInfoById?goodsId=10044) | 五成首付、24 期免息 | 非营运车辆一年免费闪充，另有延期交付补偿 |

这些常规权益列 2026 年 12 月 1 日至 12 月 31 日 24:00 前完成购车开票。GT 的闪充交付补偿另按交车日期，公示适用 2026 年 5 月 28 日至 12 月 31 日交车的非营运用户，并按锁单后超过 30 天的延期天数计算。免费闪充用量以各自商品条款为准。拿书面方案核对手续费、尾款、提前还款与优惠互斥。低首付和免息的不同条款无法组合成零首付五年免息。
