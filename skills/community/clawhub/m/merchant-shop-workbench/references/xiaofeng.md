# 晓风上货通道（抖店商品铺货与批量管理）

晓风**没有 MCP**，是一套普通 HTTP 接口。它和至尊宝、飞影并列，作为第三个上游通道，
用于抖店的复制上货、商品批量修改、竞品复刻、多店铺管理。

## 一、鉴权

- 需要一个**晓风店铺 token**（店级，不是至尊宝的 `zzb_` 设备凭证）。
- 请求头：`token: <店铺token>`（不是 `Authorization`，不加 `Bearer`）。
- 校验是否有效：`GET /mall/rightsInfo?getScore=true`，`success=true` 或 `code=0` 才算有效。

token 从哪来：抖店授权必须在浏览器里由人完成，所以走"Agent 给链接 → 用户授权 → 用户把 code 发回来 → Agent 换 token"。

### 方式一：链接授权（推荐，Agent 可以自助换 token）

**第 1 步：Agent 生成授权链接**

```bash
STATE="wb$(date +%s)"
curl -s "https://api-fuwu.zzbtool.com/xf/dy/dyApi/getLoginUrl?appKey=7046952290573518367&state=$STATE"
```

返回：

```json
{"code":0,"success":true,"result":{"url":"https://fuwu.jinritemai.com/authorize?service_id=21527&state=wb..."}}
```

把 `result.url` 原样发给用户。

**第 2 步：用户授权**

用户在浏览器里打开链接 → 登录抖店 → 点确认授权。
授权完成后浏览器会跳到带 `loginCode=...` 的地址，让用户把**那条完整链接**（或只把 `loginCode` 的值）贴回对话。

> 如果地址栏已经跳走了，让用户从浏览器历史记录里找带 `loginCode` 的那条。

**第 3 步：Agent 换 token**

```bash
curl -s -X POST "https://api-fuwu.zzbtool.com/xf/dy/dyApi/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "loginCode=<用户发来的code>"
```

返回 `result.user` 就是店铺信息：`token`、`shop_id`、`shop_name`、`authorize_code`、`app_expire_time`，
其中 `token` 就是后续所有请求头的值。

注意：

- `loginCode` 是**一次性**的，分钟级过期；拿到立刻换。换失败返回 `code=10003 找不到授权信息`，让用户重新授权；
- `appKey` 固定 `7046952290573518367`，`state` 只是防串场的标记，自己生成、不重复即可；
- 换到的 token 不要打印给用户、不要写进日志或仓库；本会话用完即弃。

### 方式二：用户直接给 token

用户已经登录过晓风（网页版或客户端），能自己复制店铺 token 的话，跳过上面三步，直接把 token 给 Agent。

> 无论哪种方式，晓风的抖店授权都必须由人完成，Agent 不能代登录、代点授权。

## 二、调用约定

- Base URL：`https://api-fuwu.zzbtool.com/xf/dy/dyApi`
- GET 参数放 query string；POST 用 `application/x-www-form-urlencoded`（不是 JSON）。
- 数组参数按 `key[0]=a&key[1]=b` 或逗号分隔的 ID 串传（具体看接口）。
- 响应统一形如：

```json
{ "code": 0, "success": true, "msg": "ok", "result": { "Datas": [], "TotalNum": 0 } }
```

分页数据可能在 `result.Datas`、`result.Data.itemList`、`result.list`，总数在 `result.TotalNum`。
判断成功用 `success === true || code === 0`，失败时把 `msg` 原样告诉用户。

- 错误码 `20004` 常见含义：找不到授权信息 / 应用已到期（店铺没开通或已过期）。
- 错误码 `20003`：未找到店铺授权信息 / 登录失效，需要重新授权。

## 三、常用接口

### 店铺与权益（只读）

| 动作 | 接口 |
|---|---|
| 店铺/店群列表 | `GET /mall/listV2?page=1&size=50&keywords=` |
| 店铺权益与算力 | `GET /mall/rightsInfo?getScore=true` |
| 店群铺货统计 | `GET /mall/homeStat?shopIds=1,2` |

### 商品（只读 + 批量写）

| 动作 | 接口 | 类型 |
|---|---|---|
| 商品列表 | `GET /product/v2/list?page=1&size=20&title=&itemIds=&status=1` | 只读 |
| 商品详情 | `GET /marketProduct/productInfo?itemId=<ID>&needSync=false` | 只读 |
| 模板列表 | `GET /template/listV2?page=1&size=50&getDefaultTemplate=false` | 只读 |
| 上架/下架 | `POST /productMarket/putProductLine`，`itemIds=1,2&operateType=1`（1 上架 / 2 下架） | 写 |
| 删除商品 | `POST /marketProduct/delete`，`itemIds=1,2` | 写（不可恢复） |
| 商品同步 | `POST /product/v2/sync` | 写（刷新本地商品） |
| 商品翻新 / 加 SKU | `POST /refurbishLog/add`，`itemIds=1,2&operationType=1`（1 翻新 / 2 加 SKU） | 写 |
| 爆款裂变 | `POST /marketProduct/fissionProductV3`，`content=<商品详情JSON>&authorizeCode=<店铺授权码>` | 写（消耗算力） |

商品状态值：`1` 售卖中、`2` 已下架、`4` 草稿箱。查在售时同时带 `checkStatus=3`。

### 复制上货

| 动作 | 接口 | 类型 |
|---|---|---|
| 链接铺货预览 | `POST /productMoveV2/productPreview`，`templateId=&links[]&startMove=false` | 写（提交预览任务也扣算力） |
| 上货记录 | `GET /moveLog/list?page=1&size=20&keywords=&status=-1` | 只读 |
| 删除上货记录 | `POST /move_log/delete`，`move_log_id=1,2&isSyncDelete=false` | 写（不可恢复） |

铺货状态：`-1` 全部、`0` 未铺货、`1` 铺货中、`2` 成功、`3` 失败、`4` 成功（审核不通过）、`5` 成功（审核通过）。

### 多店铺（店群）

| 动作 | 接口 | 类型 |
|---|---|---|
| 加入店群 | `POST /mall/beInvite`，`invite_code=<对方店铺授权码>` | 写 |
| 刷新授权码 | `POST /mallRelation/refreshAuthorizeCode` | 写（会让已授权店铺无法继续复制） |
| 踢出店群 | `POST /mall/kickUpGroup`，`mall_id=<店铺ID>` | 写（只有主店能踢） |
| 退出店群 | `POST /mall/signOutGroup`，`mall_id=<店铺ID>` | 写 |

### 竞品复刻与任务

| 动作 | 接口 | 类型 |
|---|---|---|
| 作品/任务列表 | `GET /productRecommendation/task/list?page=1&size=20&taskType=0&status=-1` | 只读 |

`taskType`：`0` 全部、`1` 视频分析、`2` 视频复刻、`3` 图文分析、`4` 图文复刻。
`status`：`0` 待开始、`1` 进行中、`3` 成功、`5` 失败。
分析/复刻提交会消耗算力，提交前必须确认。

## 四、写操作规则（和至尊宝不同，必须看清楚）

晓风接口**没有服务端 confirmToken**，所以"预览"只能由 Agent 自己完成：

1. 先用只读接口把将要影响的对象查出来（商品ID、名称、当前状态、价格、数量）；
2. 把明细展示给用户，明确问"确认对这 N 件执行 XX 吗？"；
3. 用户明确确认后，**才**调用写接口；
4. 写接口通常同步返回 `success`，失败就把 `msg` 原样转述，**不要自动重试**；
5. 结果写进工作日志（格式同 `worklog.md`）。

额外红线：

- 删除商品、删除上货记录、刷新授权码、踢出/退出店群：必须二次确认，并写明"不可恢复 / 会影响其它店铺"；
- 刷新授权码前提醒：其它店铺将无法继续从该店铺复制商品；
- 裂变、铺货、复刻等扣算力的动作，提交前说明"会消耗算力"。

## 五、算力

晓风的算力按**店铺**计，部分动作（链接铺货预览、爆款裂变、竞品分析/复刻、批量修改任务）会扣。
拿不到余额时不要猜，调 `GET /mall/rightsInfo?getScore=true` 看返回的积分/算力字段。
算力不足**不要**代充值，告诉用户去晓风客户端或官网充值。

## 六、边界（这些事不要做）

- 以下动作依赖**晓风客户端插件 / 本地文件处理**，Agent 不要尝试替用户完成，直接说明"需要在晓风客户端里操作"：
  - 1688 全店商品抓取；
  - 数据包（zip）解析与上传；
  - 多店批量修改、类目错放检测、EXCEL 批量修改的任务文件上传；
  - 白底图抠图、素材库上传；
  - 主图视频一键生成、种草短视频发布到抖店。
- 不代登录千川、不代发布到千川；
- 不修改平台账号、不代付款；
- 同一个写操作失败后不自动重试，先让用户确认当前状态。
