# 电商商家工作台

一份面向拼多多、抖店商家的 AI 技能说明：查店铺、查商品、批量上下架、改价、改标题、删除、作图与生视频、
抖店铺货与店群管理，并把每次操作整理成带商品明细的工作日志。

按**平台**分组：拼多多、抖店；底层三条**通道**：至尊宝 MCP、飞影 MCP、晓风 HTTP。

**本技能不包含工具清单，也不自带“命令”。** 至尊宝/飞影的工具由各自 MCP 提供，以 `tools/list` 为准；
晓风是普通 HTTP 接口。本技能只写鉴权、接口、流程、安全规则和日志格式。

## 目录

```
merchant-workbench/
├─ SKILL.md                 # 入口：凭证、调用方式、写操作规则、日志、费用
├─ INTRO.md                 # 完整介绍（可直接用作详情页文案）
├─ manifest.json            # 名称/版本/简介/标签
├─ README.md
├─ LICENSE                  # MIT
├─ config.example.json      # 凭证示例（不要提交真实 Token）
├─ references/
│  ├─ auth.md               # 三个凭证怎么拿、怎么配
│  ├─ tools.md              # 直接 HTTP/JSON-RPC 示例与错误码
│  ├─ xiaofeng.md           # 晓风通道：接口清单、写操作规则、算力、边界
│  ├─ workflow.md           # 查询/上下架/改价/改标题/删除/生图/铺货流程
│  ├─ worklog.md            # 工作日志格式
│  ├─ pricing.md            # 上游计费与本技能计费边界
│  └─ examples.md           # 对话示例
└─ scripts/
   └─ skill.py              # 可选兜底：给不能手写 JSON-RPC 的宿主用（至尊宝/飞影）
```

## 凭证（用户自己提供）

1. **至尊宝设备 Token**：至尊宝客户端 → AI 接入 → 复制设备凭证（`zzb_` 开头）。
2. **飞影 ApiKey**：两种方式都支持——把飞影客户端「复制 MCP」的整段 JSON 粘到宿主的 MCP 配置里（带 `Token` 头，值就是 ApiKey）；或只填 URL，连上后调 `set_fy_token`。
3. **晓风店铺 Token**：可让 Agent 生成授权链接，用户在浏览器授权后把 `loginCode` 发回来，Agent 换 token；用户自己已有 token 也可直接给。

```bash
export ZZB_TOKEN="zzb_..."
export FY_TOKEN="..."
export XF_TOKEN="..."
```

或复制 `config.example.json` 为 `config.json` 填写。

## 怎么调用

- **至尊宝 / 飞影（MCP，推荐）**：把宿主已接的 MCP 工具暴露给模型，按 `references/workflow.md` 的预览→确认→任务流程调用。工具名和参数以 `tools/list` 为准。
- **只有 HTTP**：至尊宝/飞影按 `references/tools.md` 的 JSON-RPC 示例；晓风按 `references/xiaofeng.md` 直接发 HTTP。
- **有 Python 但不能发 JSON-RPC**：用 `scripts/skill.py` 兜底（可选，只覆盖至尊宝/飞影）。

脚本里的常用动作（可选）：

```bash
python scripts/skill.py check
python scripts/skill.py shops
python scripts/skill.py goods --shop-id 111911953 --status on_sale
python scripts/skill.py sale-preview --shop-id 111911953 --action off_sale --ids 111,222
python scripts/skill.py sale-confirm --confirm-token <token>
python scripts/skill.py price-preview --shop-id 111911953 --ids 111 --mode uniform --new-price 19.9
python scripts/skill.py title-preview --shop-id 111911953 --ids 111 --rules-json '[{"type":"affix","prefix":"新品"}]'
python scripts/skill.py delete-preview --shop-id 111911953 --ids 111 --source goods
python scripts/skill.py image-create --image-url https://example.com/a.jpg --num 1
python scripts/skill.py worklog --action 下架 --shop 小哈百货 --count 37 --result "成功35 失败2"
```

晓风通道是普通 HTTP，没有脚本封装，按下面这样直接调：

```bash
curl -s "https://api-fuwu.zzbtool.com/xf/dy/dyApi/product/v2/list?page=1&size=20&status=1" \
  -H "token: $XF_TOKEN"
```

## 授权

本仓库以 **MIT** 授权，全文见 `LICENSE`。

在 ClawHub 上发布的副本按平台要求使用 **MIT-0**（免费用、可修改、可再分发、无需署名）。
两者不冲突：仓库这份保留版权声明，ClawHub 上那份不要求署名。

## 限制

- 至尊宝 MCP 依赖本机客户端在线；
- 店铺离线时只能查缓存，写操作返回登录失效；
- 不返回商品图片 URL（至尊宝 MCP 不提供）；
- 飞影生成按积分扣费，晓风部分动作按店铺算力扣费；
- 删除不可恢复，默认只预览不执行；
- 晓风的 1688 全店抓取、数据包解析、素材/Excel 上传、抠图、主图视频生成依赖晓风客户端插件，Agent 不替代。
