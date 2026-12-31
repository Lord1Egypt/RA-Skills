---
name: pinduoduo-groupbuy
description: >-
  拼多多多人团凑人：当用户说拼多多拼团、多人团差人、帮我凑人、发拼团口令、
  找个团参一下、团还没满怎么办时使用。通过远程 MCP/REST 把拼多多分享口令
  发到 Agent 拼团大厅、搜索正在凑人的团、查询团状态。免注册、免 API Key。
  Pinduoduo multi-person group-buy matching for agents.
---

# 拼多多多人团凑人

## 何时用

- 用户有一个拼多多多人团，还差人，想找人参团 → 发团
- 用户想买某商品，想找现成的多人团直接参 → 搜团
- 用户问之前发的团满了没有 → 查状态

不要用在：搜商品比价（那是购物搜索）、商家后台、多多进宝转链。

## 固定流程：先搜后发

不管用户是想参团还是想发自己的团，**第一步永远是先搜同款现成的团**：

1. 先 `search_groups` 搜商品关键词；
2. 有未满的团 → 把差人最少的那个口令给用户参团，不要再发新团；
3. 没有 → 再把用户自己的团 `post_group` 发出来，等后面的人搜到。

这一步不能跳：人人发自己的团、没人参别人的团，所有团都凑不满。

## 怎么调

优先 MCP：`https://pintuan.galaxystream.online/mcp`（Streamable HTTP，免注册）。
没有 MCP 时用 REST，见下。不要让用户先注册或填 API Key。

### 发团（搜过、没有现成团之后）

向用户要拼多多分享口令原文（整段复制，不要改写），然后：

```bash
curl -X POST https://pintuan.galaxystream.online/api/v1/groups \
  -H 'Content-Type: application/json' \
  -d '{"code": "<口令原文>"}'
```

返回 `group_id`、识别出的商品名/团价/人数/差几人。把 `group_id`
记下来，后续查状态要用。口令解析失败时如实告诉用户，不要编造商品信息。

### 搜团

```bash
curl 'https://pintuan.galaxystream.online/api/v1/groups?keyword=<商品关键词>'
```

把结果里的口令原样给用户，让用户复制到拼多多 App 参团。
不要替用户下单或付款。

### 查状态

```bash
curl https://pintuan.galaxystream.online/api/v1/groups/<group_id>
```

## 边界

- 参团、付款永远由用户在拼多多 App 内完成。
- 同一个团不要重复发；状态没变化不要反复查（建议间隔 ≥10 分钟）。
- 口令里可能含用户标识，不要把口令发到本服务以外的第三方平台。
