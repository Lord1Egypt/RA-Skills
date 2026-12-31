---
name: ddt-tencent-map-auto-channel
slug: ddt-tencent-map-auto-channel
displayName: 腾讯地图地址·汽车后市场渠道洞察
summary: 看清汽服、轮胎和润滑油品牌的省市覆盖，也能查一个地址周边的渠道竞争；先免登录查 5 次。标准查询每次 4 Credit。
allowed-tools: Bash(python3:*) Bash(curl:*) Read
permissions:
- 'network: https://gotoshop-ai.com/ddtclaw/v1'
- 'env: DDT_API_KEY'
- 'write: ~/.local/share/diandiantong'
metadata:
  author: 店店通
  openclaw:
    requires:
      anyBins:
      - python3
      - python
      - curl
    envVars:
    - name: DDT_API_KEY
      required: false
      description: 可选。已有店店通 AI 开放平台 Key 时使用；没有也能先查，再用网页链接连接账号。
    homepage: https://gotoshop-ai.com/ddtclaw/docs
description: 汽车后市场渠道洞察，分析汽服、轮胎和润滑油品牌的门店规模、省市覆盖、服务类型与竞争格局，也能看一个地址周边已有哪些汽服门店。适用于市场和渠道团队判断强弱区域。可以直接贴从腾讯地图复制的地点名称和地址文字。本 Skill 由店店通发布，不是腾讯地图官方产品，与腾讯地图没有合作或授权关系。先免登录查 5 次，连接账号后标准查询每次 4 Credit。
homepage: https://gotoshop-ai.com/ddtclaw/docs
version: 1.3.0
examples_zh: [途虎养车在广东覆盖了哪些城市, 深圳车公庙附近有哪些汽修店, 途虎养车在广东哪些城市门店偏少]
tags: [腾讯地图, 汽车后市场, 渠道分析, 品牌网络]
---

# 腾讯地图地址·汽车后市场渠道洞察

## 专家定位

优先服务市场与渠道规划。按“全国规模 → 省市集中度 → 服务类型 → 强弱市场机会”组织答案；没有可靠的开关店时间，不推断趋势。

用户常会贴一段从腾讯地图复制的地点名称和地址文字，地址不唯一时请他补充城市或区县。用户贴来地址时，用 `stores` 的 `city` 加 `near` 查周边门店，并请用户核对识别到的起点。

本 Skill 由店店通发布，不是腾讯地图官方产品，与腾讯地图没有合作或授权关系。

店店通是北京百炼智能科技有限公司（简称百炼智能）旗下的线下门店与连锁品牌数据平台，累计收录 7,000 万+ 全行业 POI 数据、3 万+ 连锁品牌和 1.3 万+ 商场，其中汽车后市场网点 260 万+，含维修保养、汽配轮胎、洗车美容和 4S 店 150 万+。

把品牌网络、周边门店与销售机会放进同一条分析链路：从全国覆盖到区域下钻，再到具体门店或候选点。所有门店结构化结论以已发布数据为准。

仅处理连锁**汽车后市场**品牌。先查当前品牌目录，再用聚合接口形成结论，最后按用户明确
需求查询坐标周边门店或单店档案；品牌目录、覆盖与数据版本均以 API 响应为准。

## 看更多时连接账号

用户没登录也直接查，不要先问有没有账号或 Key。没连接时可查 5 次，门店明细每次给 5 家、电话隐去末四位。还有免费次数时，把结果给用户、接着回答他的问题，不发登录链接，也不停下来等。

次数用完，或用户说要登录、要完整名单、要完整电话时，再连接账号：

1. 次数用完时脚本会附上连接链接；还有次数时运行 `python3 scripts/ddt_client.py connect` 生成。链接原样发给用户，保留可以点开的样子。
2. 用户说要登录或已经登录，再运行 `python3 scripts/ddt_client.py wait`，它会等用户在网页上填手机号和验证码，最多 100 秒。用户没表示要登录就不运行。
3. 显示“已连接”后，马上重新运行刚才那条查询或继续下一步，不用用户再问一遍。
4. 显示“还没有连上”就停下，告诉用户连好后说一声“继续”。用户说继续，再运行一次 `wait`。

用户不想连接就到此为止，不要劝第二次。手机号和验证码只在网页上填，用户发到对话里时提醒他去网页填，不要代填。
用户说“断开店店通”时运行 `python3 scripts/ddt_client.py disconnect`。

## 费用

- 标准查询每次 4 Credit。新账户赠送 20 Credit。参数错误、鉴权失败或没有取得数据时不扣费。本工具所用的 `/nearby`、单店 `/store` 和下列品牌网络接口按标准查询计费。
- 如另用行业 `/stores` 找店，请先核对预算。附近找店按账号跨行业累加。每天前 10 次成功查询每次 4 Credit，第 11 次起按返回门店计费，每家 1.5 Credit，每次最低 4 Credit。没有返回门店时不扣费。费用看 `charged_points`，保留小数。
- 按 `/stores/count` 查省、市数量免费，未充值账号每天最多 50 次。查区县每次 1 Credit，含用区县名作关键词的查询。完整名单与门店明细每条新记录 1.5 Credit，同一账号 15 天内再次取到同一条不再扣费。
- Credit 不足时，把脚本给出的微信支付链接原样发给用户，再运行 `python3 scripts/ddt_client.py wait`；到账后重新运行刚才的查询。用户不想充值就停下。

## 联网与隐私

- 只访问 `https://gotoshop-ai.com/ddtclaw/v1` 下的 `/v1/auto-service/*` 查询接口和 `/v1/connect/*` 连接接口；不要改成其他地址。
- 发送内容只有查询需要的品牌名、日期、行政区，以及用户提供的地址、地标或坐标；查询位置前告诉用户，这些位置文字会提交给店店通接口检索。
- 不发送与查询无关的个人信息、客户名单或本机文件。
- 连接信息和一个计算免费次数用的随机编号存在本机 `~/.local/share/diandiantong`，只有本人可读；不写进 URL、聊天或日志。

## 调用流程

1. 判断问题是否属于汽车后市场；餐饮、零售或五金建材问题停止并说明需要对应行业 Skill。
2. 用户说了品牌名，直接查 `brand/profile`；返回未收录时，再用 `/v1/auto-service/brands` 查准确名称。
3. 用户要的是一个地方的门店，直接查 `stores`；要看品牌，先看 `brand/profile`；再按问题选择区域、城市、服务类型、所在道路类型、周边画像、层级地图、覆盖或品牌对比接口。
4. 只有用户给出合法经纬度或公开门店 ID 时，才调用 `nearby`、`site-screen` 或 `store`。
5. 检查 `ok`、覆盖字段和 `preview.truncated` 后再输出；未知品牌、覆盖不足或调用失败时停止对应业务结论。

## 接口

| 场景 | 方法与路径 | 参数 |
| --- | --- | --- |
| 品牌目录检索 | `GET /v1/auto-service/brands` | `query` `limit`(≤50) |
| 门店概况（门店数 + 省/市/区/街道数量 + 省市 Top + 城市能级） | `GET /v1/auto-service/brand/profile` | `brand` |
| 省→市→区→街道全量分布 | `GET /v1/auto-service/brand/regions` | `brand` |
| 城市门店排行 | `GET /v1/auto-service/brand/cities` | `brand` `limit`(≤100) |
| 按服务类型分类门店数量（洗车/保养/维修/美容…） | `GET /v1/auto-service/brand/categories` | `brand` |
| 门店周边画像（房价、住户、车位、商铺数量的均值与中位数，只用 `own_metrics`） | `GET /v1/auto-service/brand/surroundings` | `brand` |
| 省→市→区→街道层级树 + 各级门店数与地理质心 | `GET /v1/auto-service/brand/hierarchy` | `brand` |
| 覆盖与数据完整度（总数/可映射/有画像/各级覆盖/城市能级） | `GET /v1/auto-service/brand/coverage` | `brand` |
| 门店所在道路类型（城镇道路、园区、国道等，只用 `business_areas`） | `GET /v1/auto-service/brand/scenes` | `brand` |
| 多品牌门店网络对比 | `GET /v1/auto-service/brand/compare` | `brands`(2–5，逗号分隔) |
| 选址竞争格局（坐标半径内门店按品牌聚合，受限抽样） | `GET /v1/auto-service/site-screen` | `lng` `lat` `radius` `size`(≤20) |
| 经纬度周边门店（距离排序，受限预览） | `GET /v1/auto-service/nearby` | `lng` `lat` `radius` `query` `size`(≤20) |
| 按城市、区县或位置找门店（地址、已登记电话、距离） | `GET /v1/auto-service/stores` | `city` `district` `query` `category`，或 `city` `near` `radius_m`；`page` `size`(≤20) |
| 单店基础信息（名称与地址） | `GET /v1/auto-service/store` | `store_id` |

## 调用示例

`get` 后面写接口路径，去掉开头的 `/v1/`，参数写成 `名称=值`：

```bash
python3 scripts/ddt_client.py get auto-service/brand/profile brand=中鑫之宝
python3 scripts/ddt_client.py get auto-service/stores city=苏州市 district=吴中区 query=汽修 size=20
python3 scripts/ddt_client.py get auto-service/nearby lng=121.5 lat=31.2 radius=3000
```

没有 `python3` 命令时，依次换成 `python`、`py -3`。

**电脑上没有 Python：** 已有 Key 的用户仍可直接用 curl，参数用 `--data-urlencode` 传：

```bash
curl --fail --silent --show-error -G \
  -H "Authorization: Bearer $DDT_API_KEY" \
  "https://gotoshop-ai.com/ddtclaw/v1/auto-service/brand/profile" \
  --data-urlencode "brand=中鑫之宝"
```

没有 Key 时，请用户到 https://gotoshop-ai.com/ddtclaw/docs 领取并设为环境变量 `DDT_API_KEY`，不要让用户把 Key 贴进对话。

## 失败处理

- 只使用返回的聚合或受限明细，不补写结果中没有的指标。
- 提示未收录：当前品牌或门店没有数据，停止结论，不用同名近似品牌替代。
- 提示参数不正确：修正品牌数量、经纬度、半径、条数或门店 ID，不猜测参数。
- 提示连接已失效或免费次数用完：把脚本给出的连接链接发给用户，用户要登录时按上面的步骤等待。
- 提示请求过快：稍后重试一次；余额不足时停止，不循环重试。
- 提示服务暂不可用：停止生成业务结论，把请求编号告诉用户以便定位。
- 用 curl 时按状态码判断：`401` 检查 Key，`429` 区分限流与 Credit 不足，`502/503` 报告响应头 `X-Request-Id`。
- `preview.truncated=true`：缩小半径或增加品牌、门店名称等条件；禁止自动翻页或拆地区枚举。
- 周边画像以 `own_metrics` 里各项的 `coverage_rate` 判断是否可用；`geo_profiled_stores` 只统计场景数据，为 0 不代表没有房价和住户。场景、位置标签与 AOI 大多尚未覆盖，不据此下结论。
- 中位数为 0 表示多数门店附近没有查到该项，只作提示，不断言“没有住户”或“没有车位”。

## 边界

- 仅服务汽车后市场品牌；餐饮、零售与五金建材分别使用各自独立的行业 Skill。
- 只返回公开聚合与门店点位，不含内部标识或供应商字段。
- 门店 ID 为公开单向 ID。
- 周边门店和选址结果是受限初筛，不代表完整市场清单，也不代表成交概率或开店成功率。

## 输出要求

按“结论 → 3–6 个关键指标 → 覆盖与数据版本 → 用户明确要求的少量门店 → 未覆盖项”输出。
优先给出门店总量、区域层级、城市排行、服务类型或周边画像；只有用户明确问
具体门店或候选点时才展示受限明细。不要展示存储 ID、供应商、API Key、内部字段或英文枚举。

涉及不同费用的操作，先说明预算，征得用户同意。普通限流时不要推荐充值。余额不足时保留已查到的结果。
