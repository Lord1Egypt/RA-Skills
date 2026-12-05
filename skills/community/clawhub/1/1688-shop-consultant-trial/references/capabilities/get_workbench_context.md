# get_workbench_context —— 工作台上下文查询

## 用途

查询当前登录商家的完整画像、业务状态、近期事件、生意预测摘要、已问/已解决问题、用户行为时间线与主动联系电销摘要。引导流程的入口判断和写后回读都依赖本命令。

## 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--section` | 否 | `all`（默认）/ `profile` / `business` / `events` / `forecast` / `qa` / `behavior` / `contact`，只返回指定部分 |

`userId` 由 `cli.py` 从 AK 自动解析注入，无需传。

## 读取顺序（强制）

`success` → `errorMessage` → 业务字段。**不要**用 HTTP 状态码或源舟网关信封的 `success` 代替本层的 `success`：
网关只说链路通，本体才说业务成没成。业务体不带 `data` 层，字段直接平铺在顶层。

| 协议字段 | 含义 |
|------|------|
| `success` | 业务是否成功 |
| `errorCode` | `INVALID_PARAM` / `MERCHANT_NOT_FOUND` / `UPSTREAM_TIMEOUT` / `UPSTREAM_ERROR` / `INTERNAL_ERROR` |
| `errorMessage` | 商家可读的一句中文，可原样转述；不要改写语义 |
| `hints.noAssert` | 红线清单，**逐条遵守**，不得违反 |
| `hints.nextActions` | 建议动作 `{action, reason, tool}`，按优先级 |
| `hints.missingReasons` | 空值归因：`NOT_CLAIMED`（未认领）/ `NOT_FILLED`（未填问卷）/ `NO_SOURCE`（无数据源）/ `UPSTREAM_ERROR`（取数失败）/ `NOT_RECORDED`（从未记录） |
| `hints.degraded` | 本次降级明细；非空时 `success` 仍可为 true，其余字段照常用 |

## 返回字段

```
merchantProfile
  companyName        公司名称（未认领为空，不是会员名）
  primaryCategory    一级类目（当前生效类目，可能来自系统预测）
  secondaryCategory  二级类目（可能为空）
  enterpriseType     企业类型（引导问卷填写，未填为空）
  supplyMethod       供货方式（引导问卷多选，未填为空）
  tier               经营层级；**恒为空**，无数据源
  profileComplete    画像是否完整（公司名 + 一级类目非空；二级为空也算完整）

businessStatus
  status             八态：FREE_NOT_ORDERED / ORDER_UNPAID / PENDING_AUTH /
                     PENDING_OPEN / PAYMENT_FAILED / TRIAL_ACTIVE / PAID_ACTIVE /
                     ORDER_SYSTEM_ERROR（订单域查不到，**不是未订购**）
  subscribed         权益是否生效。仅 TRIAL_ACTIVE / PAID_ACTIVE 为 true；
                     ORDER_SYSTEM_ERROR 时为 null，禁止当 false 用
  planType           当前套餐类型 year / quarter / month / trial
  aiVersion          是否诚信通 AI 版
  serviceEndTime     当前服务中订单的到期时间（含到期未推进的 service 单），无则为空
  orderPresent       是否查到订单记录（boolean）
  orderNo            关联订单号（W 开头商家可见单号，无则为空）
  orderStatus        关联订单业务态（bizStatus 原值，无则为空）
  lastExpireTime     上次 TP 过期时间（yyyy-MM-dd HH:mm:ss，老客回访用）
                     口径：gmtActualEnd 最近的 closed 或 suspend 订单；cancel 不算
  lastPlanType       上次 TP 套餐类型（与 lastExpireTime 同一张单）
  lastPlanEffective  上次 closed/suspend 套餐是否曾生效（缺少证据为 null）

recentEvents[]       eventName / timestamp / detail

forecastSummary
  planOfferCount     计划上架商品数
  profitRate         商品利润率（小数，0.25=25%）
  dataDate           预测数据日期 yyyyMMdd
  completed          true=最近一次已完成预测；false 且 hasSavedInputs=true 时
                     只是商家保存的输入，**禁止说成预测结论/承诺收益**
  hasSavedInputs     商家是否保存过预测输入

qaHistory
  pairs[]            question / answer（截断200字）/ resolved（有最终回答=true）/
                     sessionId / time（会话级最近活跃时间）；新会话在前，最多10条
  truncated          是否因条数上限截断

behaviorProfile
  events[]           time / behaviorCode / behaviorName；新行为在前，最多50条
  dataSince          窗口内最早行为时间；数据自行为中心上线起增量采集，
                     窗口不满或为空**不代表商家不活跃**
  truncated          是否因条数上限截断
  intents[]          条件意图聚合结果（intentCode / intentName / count / lastTrigger /
                     sourceBehaviors / hitConditions / ambiguous）

contactProfile
  phoneCalls[]       callTime / recordType（业务场景码）/ summary（截断200字）；
                     最近3个月有效通话，新→旧，最多10通；
                     未接通/通话助手接听已过滤，**禁止据此说商家拒接**
  latestSummary      最近一通有效通话摘要
```

## 使用要点

- **只认 `profileComplete`**：不要用公司名/类目是否有值自行推断画像完整性。
- **空字段先查 `hints.missingReasons`**：`NOT_CLAIMED` 说「还没认领企业」，`NO_SOURCE` 说「这项查不到」，
  两种空对商家说的话完全不同，禁止统一说成「你没有」。
- **`status` 来自订单域实时查询**：
  - `PENDING_AUTH`：已付款但待完成企业/实人认证，优先引导补齐缺失认证项，严禁说成「支付处理中」或建议干等/重新付款；
  - `PENDING_OPEN`：已付款且认证已通过、等待系统拉起服务，仅安抚等待开通，严禁推销新套餐、0元试用、线索回电或催促重复付款；
  - `PAYMENT_FAILED`：只表示「订单已关闭、从未生效」，禁止说成「支付失败/扣款失败」；
  - `ORDER_SYSTEM_ERROR`：是「没查成」而不是「没订购」，此时 `subscribed` 为 null，禁止当 false 用。
- `success=false` 时：按 `errorCode` 分支，用 `errorMessage` 回答；`UPSTREAM_TIMEOUT` 可重试一次，其余不重试。
- 字段命名兼容 camelCase 与 snake_case，但实际返回是 camelCase。
- **forecastSummary**：completed=false 的输入值不是预测结论，禁止当平台承诺说。
- **behaviorProfile**：空窗先查 missingReasons，NOT_RECORDED 说「还没采集到」，不说「你不活跃」。
- **contactProfile**：只含有效通话；recordType 标明业务线（如 tp_new_sign/p4p），转述时区分。
- **qaHistory**：是会话原文截断，禁止编造其中没有的问答；resolved=false 的问题可主动跟进。

## 示例

```bash
python3 cli.py get_workbench_context
python3 cli.py get_workbench_context --section profile
```
