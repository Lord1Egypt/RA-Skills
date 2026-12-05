# get_trial_eligibility · 0元试用资格查询

## 用途
PRD 6.3 步骤 1「验证试用资格」：判断商家当前订购页会不会出 0 元试用商品，不出时给出**商家能听懂的**原因。

## 调用
```bash
python3 {baseDir}/cli.py get_trial_eligibility
```
无参数。商家身份由网关注入（`__userId__` → HSF `userId`），**不得**从对话索取或自行填写。

## 链路
| 层 | 值 |
|---|---|
| 源舟工具 | `1688_free_workbench_get_trial_eligibility`（id 3221） |
| 发布 | 已发布预发并上线（`ONLINE_SUCCESS`） |
| HSF | `com.alibaba.chocolates.cart.service.OrdCartService#checkTpTrialEligibility(java.lang.Long)`，1.0.0 / HSF / app chocolates |
| 实现 | `TpTrialEligibilityComponent`（订单页与资格接口共用资格校验组件） |

## 文案口径（重要）
- `reason` 只讲**业务事实**，不讲实现机制：不出现白名单、渠道/服务资源、疲劳度、弹窗免打扰、页面版本 old/new、按续签走哪页。
- 内部机制类原因统一黑盒话术「当前账号暂不支持0元试用」；本次只是没给展示机会的说「本次未展示0元试用，可稍后再看」，**不能说成不符合条件**。
- 码可以细（诊断用），话必须粗且一致：5 个 `TRIAL_*` 子分支对外只有一句「已领取过0元试用」。

## 三层原因，31 个码

### 第一层：订购页版本（`OrderPageVersionReasonEnum`）
`OrdCartService#getOrderPageVersionDetail` 给版本决策树每个出口挂原因；`getOrderPageVersion` 行为不变。

| reasonCode | 内部情境（不对外） | 商家可见原因 |
|---|---|---|
| `MEMBER_NOT_FOUND` | 会员查不到 | 未查询到该账号的会员信息 |
| `PARAM_INVALID` | userId 缺失 | 未能识别商家身份，请稍后再试 |
| `WHITELIST_NEW` / `WHITELIST_OLD` | 白名单钉死页面 | 当前账号暂不支持0元试用（黑盒） |
| `TRIAL_RECEIVED_NOT_SELF_SERVICE` | 已领试用 + 非自助 | 已领取过0元试用 |
| `TRIAL_YEAR_CARD_ACTIVE` | 已领试用 + 年卡在用 | 已领取过0元试用 |
| `TRIAL_YEAR_CARD_RENEWAL_LOCK` | 已领试用 + 断约未满366天 | 已领取过0元试用 |
| `TRIAL_YEAR_CARD_RENEWAL_EXPIRED` | 已领试用 + 断约满366天 | 已领取过0元试用 |
| `TRIAL_NO_YEAR_CARD` | 已领试用 + 无年卡 | 已领取过0元试用 |
| `AUTO_RENEW_MONTH` / `AUTO_RENEW_QUARTER` | 月/季卡签约中 | 当前账号已订购诚信通月卡（季卡） |
| `MONTH_QUARTER_RENEWAL` | 月/季卡服务中或断约30天内 | 当前账号已订购诚信通月卡或季卡 |
| `CHANNEL_APP_NEW_PAGE` / `CHANNEL_NON_APP` | 渠道资源 | 当前账号暂不支持0元试用（黑盒） |
| `NOT_SELF_SERVICE` | 免费新签但非自助 | 当前账号暂不支持0元试用（黑盒） |
| `NO_RENEWABLE_ORDER` / `UNKNOWN_OLD` | 无单可续 / 兜底 | 当前账号暂不支持0元试用（黑盒） |
| `POPUP_SKIP` | 命中弹窗免打扰 | 本次未展示0元试用，可稍后再看 |
| `FATIGUE_NOT_REACHED` | 优供新客但疲劳度≤1 | 本次未展示0元试用，可稍后再看 |
| `NOT_EXCELLENT_SUPPLY` | 未达优供 | 当前店铺暂未达到0元试用活动的商家要求 |
| `ONLY_TRIAL_PAGE` | 试用页（会卖试用，走第二层） | 当前账号可参与0元试用活动 |

### 第二层：购物车/商品（`TpTrialEligibilityReasonEnum`）
| reasonCode | 内部情境 | 商家可见原因 |
|---|---|---|
| `ELIGIBLE` | 命中 skuId 42/56 或价格 1800.00 | 已具备0元试用开通资格 |
| `CART_EMPTY` | 购物车空 / 无必选商品 | 当前暂无可订购的诚信通商品 |
| `NO_ZERO_PRICE_SKU` | 有商品但没有 0 元 SKU（且下面各项都不成立） | 当前账号暂不支持0元试用 |
| `PERSONAL_ACCOUNT` | 个人账号 | 当前登录的是个人账号，0元试用仅限企业账号 |
| `TRIAL_RECEIVED` | `pc060` 已有 `policyId=12573978` 的试用单 | 已领取过0元试用 |
| `MONTH_OR_QUARTER_PAID` | business 页：已有在用月卡(30天)/季卡(90天) | 当前账号已订购诚信通月卡或季卡 |
| `COMPANY_NOT_QUALIFIED` | 企业维度不通过（同公司名已有0元单/已有诚信通店） | 活动侧原文（已参加过类似活动 / 已有诚信通店铺） |
| `UNVERIFIED` | 归因依赖没查通（订单/优供/活动侧/门槛） | 试用资格暂未查询到，请稍后再试 |

> 后 4 个来自「购物车里没有 0 元 SKU」时的逐项归因（`explainMissingTrialSku`）：个人账号 → 已有试用单 → 已买月季卡（仅 business）→ 非优供 → 企业维度 → 注册/曝光门槛（仅 business）→ 都没有才 `NO_ZERO_PRICE_SKU`。归因只解释、不参与页面出什么，任何一跳取不到数据就跳过，不冤判。

### 第三层：生意解决方案页的注册/曝光门槛（`BusinessTrialGateEnum` → 2 个对外码）
business 版本下，页面按注册时长和曝光天数过滤 0 元 SKU，门槛判定逻辑集中于 `BusinessTrialGateEnum#judge`：

| reasonCode | 触发（老规则，按天） | 触发（新规则，按小时，需开关） | 商家可见原因 |
|---|---|---|---|
| `REGISTRATION_TOO_RECENT` | 注册 ≤23 天 | 注册 ≤48 小时 | 账号注册时间较短，暂不支持0元试用 |
| `EXPOSURE_TOO_LOW` | 注册 >30 天且曝光 ≤5 天 | 注册 >48 小时且曝光 ≤2 天 | 店铺曝光天数不足，暂不支持0元试用 |

注册 ≤30 天（老规则）、曝光 >5 天（老规则）等区间是"保留 0 元"的，不产生原因码；门槛判定异常按"没说清"处理，回落 `NO_ZERO_PRICE_SKU`，不因此判成不符合。

## 出参
| 字段 | 类型 | 说明 |
|---|---|---|
| `eligible` | boolean | 订购页是否有可开通的 0 元试用 |
| `reasonCode` | string | 31 个码之一，只用于分支，**不展示给商家** |
| `reason` | string | 商家可见文案，**可直接转述** |
| `pageVersion` | string | old/new/business/only_trial，仅排查用，**不展示** |
| `__success__` | boolean | false = 判不了（userId 缺失 / 购物车取不到 / 异常） |
| `__msgInfo__` | string | 开发者向错误文案 |

## 三种结果，话术不能混
| 结果 | 判断 | 话术 |
|---|---|---|
| 有资格 | `success=true` 且 `eligible=true` | 进入 Step 2 展示试用方案 |
| 不满足 | `success=true` 且 `eligible=false` | 转述 `reason`，结束流程；不展开内部判断 |
| 判不了 | `success=false` 或命令报错 | 「试用资格查询暂不可用，请稍后再试」，**不得**说成不符合条件 |

## 只读
只读缓存与只读构建购物车（business 版本走 `refreshUserCartBusinessSolutionCache`，避开会自动加购的 `getCartByUserIdForBusinessSolution`）；不建单、不加购、不改标签。

## 已知状态
- 源舟工具记录 14041003 已 `ONLINE_SUCCESS`，线上与预发均已生效。
- 技能自身走源舟 skill 1311 发布；content 源仓库 `1688-open-skills/1688-shop-consultant-trial.git`（动态版本由源舟管理）。
- `getOrderPageVersion` 返回值不变；`judgeHasZeroPriceSku` 仍是 boolean，内部改为 detail 的薄包装。
