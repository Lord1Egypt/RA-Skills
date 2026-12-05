# Changelog

## V1.3.0 - 2026-09-11

- 与主技能包 V1.6.0 全量同步：**全站品牌隔离**，本包用户只看到「小尊宝上货」
  - MCP 配置改中性标识：服务名 `xzb-ai-mcp`、请求头 `x-member-token`、环境变量 `MEMBER_API_KEY`、token 保存路径 `~/.xzb-doudian/MEMBER_API_KEY`（服务端同步支持这些别名，旧标识仍兼容）
  - MCP 服务按连接平台输出：服务器名、连接说明书、工具描述只含本平台品牌
  - help 文档与报错消息全面平台化：配置文件 `xzb_skill.config.json`、店铺上下文 `.xzb_shop.json`、商品导出 `xzb_goods_<id>.json`、铺货预览 `xzb_listing_preview.json`（旧文件名自动兼容读取）
  - LICENSE 版权标识同步为 xzb-ai-mcp
- manifest displayName 中文化：「小尊宝上货·抖店助手」

## V1.2.0 - 2026-09-09

- 与 `xf-doudian` V1.5.0 全量同步（共用同一 MCP 引擎，能力完全一致）：
  - 铺货对齐网页版：客户端 format_str 清洗 + 提交前预检（必被驳回的问题发布时拦截，不耗额度）+ fixes 手动调整（标题/短标题/属性/图片/SKU价格库存）
  - 预览新增 SKU 明细与「商品信息」块，发布前必须先给用户审核
  - `move_tasks` 合并队列+操作记录：成功品逐个列出；**抖店审核不通过归入失败**并带驳回原因，严禁误报全部上架成功
  - 本地运行环境自检指引（Excel 解析等场景需 Node ≥18，缺失时引导安装；Python 不需要）
  - 修复 `ai_title` 文案类型参数与平台标识撞名（改名 `--cw-type`，MCP 字段名不变）
  - `product_edit` 新增 `set` 局部修改：基于线上最新数据打补丁，无需传完整 JSON
  - 输出文案品牌隔离：本包用户只看到「小尊宝上货」，不再出现「晓风」
- manifest 与 skill 版本号对齐（此前只升 skill 未升 manifest）

## V1.1.0 - 2026-09-02

- 与 `xf-doudian` V1.4.0 同步：新增数据包铺货（`listing_datapack_preview` / `listing_datapack_publish`，工具数 37 → 39），支持 JSON/CSV 与 items 数组，大负载走 stdin 不落盘
- 铺货路由强约束：1688 链接禁止走数据包链路

## V1.0.0 - 2026-08-28

- Initial release：小尊宝上货专属技能包（平台由 MCP 地址路径 `/mcp/xzb` 固定，接口前缀 `/xzb/dy/dyApi`）
- 与 `xf-doudian`（晓风超级上货）共用同一 MCP 引擎（xf-ai-mcp，37 个无前缀工具名），平台按技能包固定：
  - MCP 地址必须带 `/xzb` 路径（如 `https://你的域名/mcp/xzb`）；兜底可用 `x-xf-type: xzb` 请求头或 `init` 传 `type=xzb` 写入配置
  - token 必须在「小尊宝上货」应用内获取，与晓风（xf）互不通用的说明与报错引导
- 能力全集与 xf-doudian 对齐：商品管理（六大板块详情/完整 JSON 编辑/SKU 守卫/自动备份）、图片上传、AI 鉴图、违规预测与批量检测、1688 选品、一键铺货、AI 商品编辑（文案优化/换背景/店铺诊断）、算力查询
- 全套强约束继承：店铺选择/模板防代选/确认闸口/上架顺序/图片素材库/价格单位/完整 JSON/算力每次都问/发品限额强停止
- token 生命周期独立：本地保存路径 `~/.xzb-doudian/XF_MEMBER_TOKEN`（与晓风包隔离），保存询问/撤销二次确认规则一致
