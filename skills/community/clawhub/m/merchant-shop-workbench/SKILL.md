---
slug: merchant-shop-workbench
name: merchant-shop-workbench
displayName: 电商商家工作台
version: 0.5.0
summary: 电商商家工作台：按平台（拼多多 / 抖店）查店铺与商品、批量上下架、改价、改标题、删除，作图与生视频，抖店铺货与店群管理；先预览再执行，自动生成商品级工作日志。
description: 电商商家工作台，按平台分组：拼多多、抖店。上游通道三条：至尊宝 MCP 负责拼多多/抖店店铺与商品查询、批量上下架、批量改价、批量改标题、批量删除（高风险，默认只预览）；飞影 MCP 负责商品图、场景图、套图、详情页、短视频生成；晓风 HTTP 负责抖店复制上货（链接铺货、数据包、多店铺货、组合铺货、授权复制）、商品批量修改、竞品复刻和店群管理。所有写操作先预览、经用户确认后执行，并输出带商品明细的工作日志。凭证由用户自备，上游费用各扣各的。
license: MIT
tags:
  - 拼多多
  - 抖店
  - 晓风
  - 至尊宝
  - 电商
  - 电商商家工作台
  - 店铺
  - 商品
  - 批量
  - 上下架
  - 改价
  - 改标题
  - 删除
  - 商品图
  - 上货
  - 铺货
  - 店群
  - 工作日志
  - MCP
permissions:
  network:
    - jingflowapi.zzbtool.com
    - fyaimcp.feiyingai.com
    - api-fuwu.zzbtool.com
  env:
    - ZZB_TOKEN
    - FY_TOKEN
    - XF_TOKEN
  file_read:
    - config.json
    - ~/.merchant-workbench/config.json
  file_write:
    - worklogs/
allowed-tools:
  - list_pdd_shops_detail
  - list_pdd_goods
  - preview_pdd_goods_sale
  - confirm_pdd_goods_sale
  - get_pdd_goods_sale_task
  - preview_pdd_goods_price
  - confirm_pdd_goods_price
  - get_pdd_goods_price_task
  - preview_pdd_goods_title
  - confirm_pdd_goods_title
  - get_pdd_goods_title_task
  - preview_pdd_goods_delete
  - confirm_pdd_goods_delete
  - get_pdd_goods_delete_task
  - set_fy_token
  - get_auth_status
  - get_user_balance
  - upload_media
  - create_scene_image
  - get_task_result
---

# 电商商家工作台

## 这是什么

把商家的日常操作变成一句话：查店铺、查商品、批量上下架、改价、改标题、删除、生成商品图、复制上货、管理店群，并输出用户能看懂的**工作日志**（含商品级明细）。

按**平台**分组：拼多多、抖店；底层三条**通道**：至尊宝 MCP（店铺与商品操作）、飞影 MCP（作图与视频）、晓风 HTTP（抖店铺货与店群）。

**本技能不自带“命令”**。它是一份使用说明：告诉 AI 用哪个 MCP 工具或哪个晓风接口、怎么鉴权、写操作怎么确认、日志怎么写。工具由宿主直接调用。

## 使用前准备（用户必须自己提供）

- `ZZB_TOKEN`：至尊宝设备 Token（客户端 → AI 接入 → 复制设备凭证，`zzb_` 开头）
- `FY_TOKEN`：飞影 ApiKey。两种接入方式都支持：一是把飞影客户端「复制 MCP」的整段 JSON（带 `headers.Token`，值就是 ApiKey）粘进宿主的 MCP 配置；二是配置只填 URL，连上后调 `set_fy_token`。
- `XF_TOKEN`：晓风**店铺** Token。可以让 Agent 生成授权链接（`GET /getLoginUrl`），用户在浏览器授权后把 `loginCode` 发回来，Agent 调 `POST /login` 换 token；用户自己已有 token 也可以直接给。

细节见 `references/auth.md`。

## 怎么调用（按宿主能力选一种）

### 方式 A：宿主已接 MCP（推荐）

宿主把已接的 MCP（至尊宝、飞影）工具直接暴露给模型，模型按工具名调用，不需要脚本：

- 至尊宝：`https://jingflowapi.zzbtool.com/zzbrelay/agent-relay/mcp`，Header `Authorization: zzb_...`
- 飞影：`https://fyaimcp.feiyingai.com/mcp`。两种接入方式都支持：贴「复制 MCP」里带 `Token` 头的配置，登录态随请求走，不必再调 `set_fy_token`；只给 URL 的，连上后调 `set_fy_token`。无论哪种，**都以 `get_auth_status` 的 `configured` 判定是否真的登录**（`set_fy_token` 收到无效 Key 不会报错）

工具名、参数、必填项**以 MCP 的 `tools/list` 为准**。宿主接上 MCP 后会自动出现全部工具，后续 MCP 新增工具也不需要改本技能。需要查看时，可以用可选脚本 `scripts/skill.py list-tools --platform zzb|fy`。

### 方式 B：宿主只有 HTTP/curl 能力

按 `references/tools.md` 的示例直接发 JSON-RPC：

- 至尊宝：`initialize` → `tools/call`（Header 带 token）
- 飞影：`initialize`（拿 `mcp-session-id`）→ `notifications/initialized` → `tools/call`（请求头带 `Token` 就直接调；没带就先 `set_fy_token`）
- 晓风：**没有 MCP**，直接打 HTTP 接口，见 `references/xiaofeng.md`

### 方式 C：宿主不能发 JSON-RPC，但有 Python（兜底，可选）

包内附带 `scripts/skill.py`，只是把上面的调用封了一层，方便不擅长手写 JSON-RPC 的宿主。**它不是必须的**，也不改变“工具本身就是接口”这件事。晓风通道是普通 HTTP，脚本没有封装，按 `references/xiaofeng.md` 的 curl 示例直接调用即可。

## 常用动作对应的工具

| 想做什么 | 通道 | 调用 | 说明 |
|---|---|---|---|
| 查店铺 | 至尊宝 | `list_pdd_shops_detail` | 店铺、登录状态、商品功能包 |
| 查商品 | 至尊宝 | `list_pdd_goods` | 按状态/关键词/ID，分页 ≤50 |
| 上下架 | 至尊宝 | `preview_pdd_goods_sale` → `confirm_pdd_goods_sale` → `get_pdd_goods_sale_task` | 先预览拿 confirmToken |
| 改价 | 至尊宝 | `preview_pdd_goods_price` → `confirm_pdd_goods_price` → `get_pdd_goods_price_task` | 统一价/公式/小数位 |
| 改标题 | 至尊宝 | `preview_pdd_goods_title` → `confirm_pdd_goods_title` → `get_pdd_goods_title_task` | 商品标题或 SKU |
| 删除 | 至尊宝 | `preview_pdd_goods_delete` → `confirm_pdd_goods_delete` → `get_pdd_goods_delete_task` | 不可恢复，默认只预览 |
| 生成商品图 | 飞影 | `set_fy_token` → `create_scene_image` → `get_task_result` | 积分扣费 |
| 抖店商品列表 | 晓风 | `GET /product/v2/list` | 按状态/标题/商品ID |
| 拿晓风 token | 晓风 | `GET /getLoginUrl` → 用户授权 → `POST /login` | loginCode 一次性，分钟级有效 |
| 抖店上下架 | 晓风 | `POST /productMarket/putProductLine` | 无服务端预览，先列明细再确认 |
| 链接铺货 | 晓风 | `POST /productMoveV2/productPreview` | 消耗算力，先确认模板和链接 |
| 上货记录 | 晓风 | `GET /moveLog/list` | 按商品名/来源/状态 |
| 店群管理 | 晓风 | `/mall/beInvite`、`/mall/kickUpGroup`、`/mallRelation/refreshAuthorizeCode` | 写操作要二次确认 |

其余工具直接用 MCP 工具名调用，用同样的方式；晓风接口清单见 `references/xiaofeng.md`。

## 写操作规则（必须遵守）

1. **先预览**：调用 `preview_*`，拿到 `confirmToken` 和商品明细；
2. **给用户看明细**：商品ID、名称、初始状态、调整后状态、跳过原因；
3. **问用户确认**：明确问“确认执行这 N 件吗？”；
4. **再执行**：用户确认后才调 `confirm_*`；
5. **查任务**：用 `get_*_task` 轮询到结束，汇报成功/失败/原因；
6. **写工作日志**：按 `references/worklog.md` 输出，含明细。

删除额外规则：必须二次确认、写明“删除不可恢复”、默认只预览不执行。

**晓风的差別**：晓风接口没有服务端 `confirmToken`，预览由 Agent 自己完成——先查明细、展示、问确认，
用户明确同意后才调写接口。规则细节见 `references/xiaofeng.md` 第四节。

## 工作日志

每次操作结束给用户一条可读日志：时间、通道（至尊宝/飞影/晓风）、店铺、动作、数量、成功/失败/跳过、失败原因、商品明细表、费用说明。格式见 `references/worklog.md`。

## 费用

- 上游：至尊宝（功能包/算力）、飞影（积分）、晓风（店铺算力）按各自规则从用户账户扣；
- 本技能：不代收上游费用；若上架为付费技能（SkillPay），那是技能本身的费用，与上游账单分开。

## 边界

- 至尊宝依赖本机客户端在线；店铺离线只能查缓存，写操作返回登录失效；
- 不返回商品图片 URL；飞影图片需公网 HTTPS；
- 晓风有一部分能力依赖它自己的客户端插件（1688 全店抓取、数据包解析、素材/Excel 上传、白底图抠图、主图视频生成），
  Agent 不要尝试替代，直接说明要去晓风客户端操作；
- 不提供提现、付款、登录改密、邀请推广；
- 不做“自动重试写操作”。

## 数据外发说明

本技能会让模型把数据发到下面这些外部域名，它们都是用户自己的店铺/账号服务，不经过作者服务器：

| 域名 | 用途 | 发送内容 |
|---|---|---|
| `jingflowapi.zzbtool.com` | 至尊宝 MCP（JSON-RPC） | 工具名、参数（店铺 ID、商品 ID、价格/标题等）、设备 Token（`Authorization` 头） |
| `fyaimcp.feiyingai.com` | 飞影 MCP（生图/视频） | 提示词、图片 URL，或上传的图片内容（base64）、ApiKey（`Token` 头或 `set_fy_token`） |
| `api-fuwu.zzbtool.com` | 晓风 HTTP（抖店铺货/店群） | 抖店商品与店铺参数、店铺 Token（`token` 头） |

- 图片一旦上传（`upload_media` 或公网 URL）就会离开本机进入飞影云端，涉敏图片先告知用户；
- 本技能不向作者服务器发送任何数据，也不做埋点/遥测；
- 充值、提现一律由用户自己在对应官网/客户端完成，技能不代下单，也不生成带 ApiKey 的链接。

## 权限与凭证边界

- 需要的权限：网络（上表三个域名）、读取本地配置、写 `worklogs/` 日志；不读其他文件，不写其他目录；
- `allowed-tools` 是指导模型使用的工具集合；MCP 若新增工具，先用 `tools/list` 确认再更新本节，不要泛用；
- 凭证只用于用户本人的店铺，不落库、不外传、不写日志，用户可随时在对应平台重置；
- 所有写操作（上下架、改价、改标题、删除、铺货、店群、生图）都必须先预览、再要用户明确确认，技能不提供跳过确认的路径。

## 参考文件

- `references/auth.md`：三个凭证怎么拿、怎么配
- `references/tools.md`：直接 HTTP 调用示例与错误码
- `references/xiaofeng.md`：晓风通道（鉴权、接口清单、写操作规则、算力、边界）
- `references/workflow.md`：查询/上下架/改价/改标题/删除/生图/铺货流程
- `references/worklog.md`：工作日志格式
- `references/pricing.md`：计费边界
- `references/examples.md`：对话示例

工具清单不写死在本技能里：至尊宝和飞影的 MCP 各自提供 `tools/list`，晓风是普通 HTTP 接口，
技能只负责鉴权、流程、安全规则和日志格式。
