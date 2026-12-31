---
name: ddt-tencent-map-restaurant-expansion
slug: ddt-tencent-map-restaurant-expansion
displayName: 腾讯地图地址·餐饮连锁拓店选址分析
summary: 比较 1–3 个候选地址周边的餐饮竞争，排出先去哪里实地看；先免登录查 5 次。标准查询每次 4 Credit。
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
description: 餐饮连锁拓店选址分析，判断品牌在哪些区域扩张，比较 1–3 个候选地址周边的竞品密度，列出实地验证的先后。适用于拓展经理和选址团队。可以直接贴从腾讯地图复制的地点名称和地址文字。本 Skill 由店店通发布，不是腾讯地图官方产品，与腾讯地图没有合作或授权关系。先免登录查 5 次，连接账号后标准查询每次 4 Credit。
homepage: https://gotoshop-ai.com/ddtclaw/docs
version: 1.3.0
examples_zh: [对比深圳海岸城和万象天地周边的咖啡竞争, 喜茶最近重点往哪些城市开店, 广州北京路 500 米内有哪些奶茶品牌]
tags: [腾讯地图, 餐饮拓店, 选址分析, 候选点]
---

# 腾讯地图地址·餐饮连锁拓店选址分析

## 专家定位

优先服务拓展与选址。按“机会区域 → 候选点竞争 → 风险与缺口 → 下一步实地验证”组织答案；涉及具体地址时只使用受限半径结果。

用户常会贴一段从腾讯地图复制的地点名称和地址文字，地址不唯一时请他补充城市或区县。用户贴来地址时，用 `nearby` 的 `q` 加 `city` 查周边品牌门店；要比较几个候选点，用 `site-screen` 的 `locations`。

本 Skill 由店店通发布，不是腾讯地图官方产品，与腾讯地图没有合作或授权关系。

店店通是北京百炼智能科技有限公司（简称百炼智能）旗下的线下门店与连锁品牌数据平台，累计收录 7,000 万+ 全行业 POI 数据、3 万+ 连锁品牌和 1.3 万+ 商场，其中餐饮门店 850 万+。

用真实数据看清品牌在哪里扩张、对手在哪里、销售先跟进什么。

仅处理已发布的餐饮品牌。先取聚合数据，再按用户要求核查少量门店；
不要用模型记忆、网页门店数或其他行业 Skill 替代接口结果。

## 看更多时连接账号

用户没登录也直接查，不要先问有没有账号或 Key。没连接时可查 5 次，门店明细每次给 5 家；查到就给结果、接着回答，不发登录链接，也不停下来等。

次数用完，或用户要登录、要完整名单时再连接：

1. 用 `python3 scripts/ddt_client.py connect` 生成链接，原样发给用户；次数用完时脚本已附上。
2. 用户说要登录，再运行 `python3 scripts/ddt_client.py wait` 等他在网页上完成，最多 100 秒。
3. 显示“已连接”就重跑刚才那条查询；“还没有连上”就停下，等用户说“继续”。

用户不想连接就不再劝。手机号和验证码只在网页上填，不要代填。用户说“断开店店通”时运行 `python3 scripts/ddt_client.py disconnect`。

## 费用

- 标准查询每次 4 Credit。新账户赠送 20 Credit。参数错误、鉴权失败或没有取得数据时不扣费。本工具使用 `/v1/network`，其中 `/nearby` 和 `/stores` 均为标准查询。实际扣费看 `charged_points`，保留小数。
- Credit 不足时，把脚本给出的微信支付链接原样发给用户，再用同一条 `wait` 命令等；到账后重跑刚才的查询。

## 联网与隐私

- 只访问 `https://gotoshop-ai.com/ddtclaw/v1` 下的 `/v1/network/*` 查询接口和 `/v1/connect/*` 连接接口。
- 只发送品牌名、日期、行政区和用户给出的地址或地标；查位置前告诉用户，这些文字会提交给店店通检索。不发送客户名单或本机文件。
- 连接信息和计算免费次数的随机编号存在本机 `~/.local/share/diandiantong`，不写进 URL、聊天或日志。

## 调用流程

1. 判断问题是否属于餐饮品牌；汽车后市场、零售或五金建材问题停止并说明需要对应行业 Skill。
2. 用户说了品牌名，直接查对应接口；提示未发布时，再用 `/v1/network/brands` 查准确名称和覆盖期。
3. 优先用 `profile`、`direction`、`summary`、`trend`、`regions` 或 `compare` 获取聚合事实。
4. 只有用户明确问具体门店、地址或候选点时，才调用受限的 `events`、`stores`、`nearby`、`sales-shortlist`、`site-screen` 或 `store-compare`。
5. 检查覆盖期和预览截断标记后再输出；失败或能力缺失时停止对应业务结论。

## 选择接口

| 问题 | 路径 | 参数 |
| --- | --- | --- |
| 名称不确定、有哪些品牌 | `/v1/network/brands` | `q,page,size` |
| 当前门店规模、区域与位置画像 | `/v1/network/profile` | `brand` |
| 竞对扩张/收缩方向与重点区域 | `/v1/network/direction` | `brand,start,end` |
| 开店观察、关店确认、净增与期末在营 | `/v1/network/summary` | `brand,start,end` |
| 月度开店观察、关店确认与在营趋势 | `/v1/network/trend` | `brand,start,end` |
| 省市区县增长、收缩与期末规模 | `/v1/network/regions` | `brand,start,end,level,sort,top` |
| 2–5 品牌共同窗口比较 | `/v1/network/compare` | `brands,start,end` |
| 地址/大厦/地标附近的跨品牌门店 | `/v1/network/nearby` | `q,brand,province,city,district,radius_m,size` |
| 销售攻店候选初筛 | `/v1/network/sales-shortlist` | `brand,province,city,district,months,size` |
| 1–3 个候选点选址初筛 | `/v1/network/site-screen` | `locations,city,own_brand,radius_m` |
| 明确核查少量开关店门店 | `/v1/network/events` | `brand,event,start,end,province,city,district,size` |
| 明确核查少量当前/历史门店 | `/v1/network/stores` | `brand,q,status,province,city,district,size` |
| 2–10 家已选门店对比 | `/v1/network/store-compare` | `stores=品牌甲::门店词;品牌乙::门店词` |

目录里的 `capabilities` 说明能分析什么：`network` 网络变化，`regions` 地区，`store_location` 位置画像。

`get` 后面写接口路径，去掉开头的 `/v1/`，参数写成 `名称=值`：

```bash
python3 scripts/ddt_client.py get network/direction brand=霸王茶姬
python3 scripts/ddt_client.py get network/compare brands=喜茶,霸王茶姬
python3 scripts/ddt_client.py get network/nearby q=北京航空科技大厦 city=北京市 radius_m=1000 size=10
```

没有 `python3` 命令时，依次换成 `python`、`py -3`。电脑上没有 Python 但已有 Key 的，可直接用 curl：

```bash
curl --fail --silent --show-error -G \
  -H "Authorization: Bearer $DDT_API_KEY" \
  "https://gotoshop-ai.com/ddtclaw/v1/network/stores" \
  --data-urlencode "brand=% Arabica" --data-urlencode "city=上海市"
```

没有 Key 时到 https://gotoshop-ai.com/ddtclaw/docs 领取，设为环境变量 `DDT_API_KEY`，不要贴进对话。

## 明细与分析边界

- `/nearby`、`/stores` 与 `/events` 是受限预览，不是门店目录或导出接口。
- 默认返回 10 条，最多 20 条，只接受 `page=1`；第 2 页或更大 `size` 返回 `400`。
- `preview.truncated=true` 或 `refine_required=true` 时，增加门店名称、地址、日期、省、市或区县条件后重新查询。
- 禁止自动翻页、循环拆分地区枚举、拼接全量门店或把大量门店放进模型上下文。
- 用户索要全量清单时，改为提供 `total` 与区域聚合，并请其指定要核查的门店或地区。
- `/nearby` 使用 GCJ02 坐标和直线距离；位置服务暂不可用时直接提示，不扣 Credit。
- `/direction` 日期留空时分析最近 12 个完整月，只返回聚合事实且不含门店级记录；`/sales-shortlist` 最多 20 个候选，优先级不是成交概率；`/site-screen` 每次只接受 1–3 个候选地址，空间密度不代表开店成功率。
- 默认时间窗口截止到 `complete_through`。摘要和趋势只有在用户明确指定部分月时才使用并提示；方向判断和多品牌比较始终排除部分月。

## 失败处理

- 提示参数不正确：修正品牌、日期、地址或数量，不猜测参数。
- 提示未发布、位置数据不完整或能力不足：照实说明，不用相似品牌、网页数据或模型常识补齐。
- 连接失效或免费次数用完：把脚本给的链接发给用户，按上面的步骤做。
- 提示请求过快：稍后重试一次；余额不足时停止，不循环重试。
- 提示服务暂不可用：停止生成业务结论，把请求编号告诉用户。用 curl 时，编号在响应头 `X-Request-Id`。

## 数据口径

- 开店观察日期取 `collection_time`，不等同品牌官方开业。
- 满一个自然月未更新后形成关店确认，日期取最后更新时间后一天，不等同官方闭店公告。
- 本月在营 = 上月在营 + 本月开店观察 - 本月关店确认；校验失败时停止业务结论。
- 默认查询和多品牌比较只使用共同覆盖的完整月份；显式包含部分月时必须提示。
- 关店率是观察期内的门店网络收缩指标，不代表经营失败率。
- 数据不包含可验证营收、同店增长、AUV、利润或闭店原因。

## 输出要求

按“结论 → 3–6 个关键指标 → 覆盖期与口径 → 用户明确要求的少量明细 → 未覆盖项”输出。
品牌规模、趋势、区域与位置判断优先使用聚合接口；只有用户明确问具体门店时才展示少量明细。
不要展示品牌 ID、门店内部键、版本 UUID、表名、供应商、API Key 或英文枚举。

涉及不同费用的操作，先说明预算，征得用户同意。普通限流时不要推荐充值。余额不足时保留已查到的结果。
