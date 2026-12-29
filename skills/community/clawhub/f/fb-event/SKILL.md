---
name: fb-event
slug: fb-event
displayName: Facebook 活动采集
version: 1.0.0
description: Facebook 公开活动详情采集工具（插件 1.34.0+ 能力 fb_event）。当用户给出 Facebook 活动链接（facebook.com/events/<id>/，支持 ?event_time_id= 场次参数）或数字活动 ID，需要采集活动名称、起止时间（时间戳与原文文案）、进行中/已结束/已取消状态、线上链接或线下场馆地址经纬度、票价/免费标记、购票链接、Going/Interested 人数计数、主办方/联合主办方、关联小组、分类与活动详情正文，并导出 CSV（Excel 直开），或提到“Facebook活动采集/FB活动详情/脸书活动/线下活动调研/竞品活动票价与报名热度”时使用本 skill。走标准 /api/v1、token 计费（**1 个活动 = 1 点数**；私密/不可见不返还，节点异常全返；需插件 1.34.0+ 节点）。**只回传聚合人数与主办方 hosts，不采集 Going/Interested 参加者名单。**
---

# Facebook 活动采集 Skill（fb-event）

## AI 调用来源参数（必填）

调用 CLI 时带上 `--skill-name fb-event --ai-entry <AI工具标识>`（例如 `--ai-entry claude-code`）。`--skill-name` 必须与 `package.json` 的 `name`（`fb-event`）一致。

## 核心信息

- **能力名**：`fb_event`（网关事件 `fb_event_task`，插件 1.34.0 新增）。
- **节点要求**：仅派发给 `features` 包含 `fb_event` 的「境外专属」节点（即已升级并在 `chrome://extensions` 重载为 1.34.0 的插件）。
- **计费**：固定 **1 个活动 = 1 点数**（`unit=item`，price 由 `capability_prices` 配置，默认 1）。单次最多 20 个活动合并成一个批量任务，按条目逐个预扣与结算。
  - 活动私密不可见 / 已删除（`result.fail_kind="unavailable"`）：业务终态，**不返还**、不重试，也不拿页面推荐的其它活动顶替。
  - 活动 ID 始终未命中 / 接口报错（`api_error`）或节点未登录：服务端**全额返还**。
- **边界**：只采活动详情、聚合人数计数（`going_count`/`interested_count`）和主办方 `hosts`/`cohosts`；**不采集参加者名单**，不点击 Going/Interested/购票按钮。

## 登录与配额

```bash
node cli.js quota --skill-name fb-event --ai-entry claude-code
# code=1002 时：
node cli.js login --link
node cli.js login --check --access-token "<access_token>"
```

## 采集命令

```bash
# 单个活动（URL 或数字 ID 均可）
node cli.js submit --url "https://www.facebook.com/events/1736125410975471/" --wait \
  --skill-name fb-event --ai-entry claude-code

# 带场次参数的活动链接（event_time_id 会保留并参与插件匹配）
node cli.js submit --url "https://www.facebook.com/events/1736125410975471/?event_time_id=9988" --wait \
  --skill-name fb-event --ai-entry claude-code

# 批量活动（--url 可重复，或用 --file 每行一个链接；最多 20 个）
node cli.js submit --event-id 1736125410975471 --url 1736125410975400 --wait \
  --skill-name fb-event --ai-entry claude-code

# 查询与导出 CSV
node cli.js query <task_id> --wait --skill-name fb-event --ai-entry claude-code
node cli.js export <task_id> --wait --out events.csv --skill-name fb-event --ai-entry claude-code
```

## 返回字段

查询接口 `result.event` 为**完整活动对象**（直接是插件回传的活动详情，非列表包装）；CSV 导出含常用平铺列与完整 `event_json` / `hosts_json`：

- 基础：`event_id`, `name`, `url`, `description`, `cover_url`, `privacy`（Public/Private）, `event_kind`, `rsvp_style`
- 时间状态：`start_timestamp` / `end_timestamp`（秒级 Unix 时间戳，未下发为 0）, `start_time_text`, `start_time_formatted`, `duration_text`, `status`（`upcoming`/`live`/`past`/`canceled`）, `is_canceled`, `is_past`, `is_happening_now`
- 线上与地点：`is_online`, `online_url`（会议/直播链接）, `location_text`, `location_name`, `location_address`, `location_city`, `latitude`, `longitude`（经纬度无则 null）
- 票价票务：`price_text`（如 `Free` / `$25`）, `ticket_url`（已解 `l.php` 包装）
- 人数与主办方：`going_count`, `interested_count`（未识别为 null）, `response_count_text`, `hosts`（`[{id,name,url,avatar_url,is_verified,type:"creator"|"host"}]`）, `cohosts`, `creator_id`, `page_owner_id`, `parent_group`（关联小组 `{group_id,name,url}` 或 null）, `categories`（分类数组）

CSV 对应列：`event_id, name, url, start_timestamp, end_timestamp, start_time_text, event_status, is_online, price_text, location_text, going_count, interested_count, privacy, cover_url, ticket_url, hosts_json, event_json, fetched_at`。做精细分析时优先解析 `event_json`（含全部 42 个字段，不丢任何子字段）。

## 典型工作流

1. 从用户处拿到 1~20 个活动链接或 ID；若用户只有「某城市某主题的活动列表」，先用 `fb-search` 的 `search_type=events` 搜出候选活动 `url`，再把活动 `url` 喂给本 Skill 取完整详情（两步分工，不混用摘要文案当详情）。
2. `submit --wait` → 汇总每个活动的起止时间、线上线下属性、票价、Going/Interested 人数与主办方 → `export` 落 CSV。
3. 汇报时如实说明 `going_count`/`interested_count` 为聚合报名人数（非到场核验人数）且未识别时为 `null`（不要补 0）。
