# 对话示例

## 1. 查店铺 / 商品

用户：看看我拼多多店铺在售的商品。

助手：`shops` → `goods --shop-id <ID> --status on_sale` → 摘要 + 表格。

## 2. 批量下架

用户：把这两件下架：1028384205374、1028351551164。

助手：

1. `sale-preview --shop-id 111911953 --action off_sale --ids 1028384205374,1028351551164`
2. 展示明细，问“确认下架这 2 件吗？”
3. 用户确认 → `sale-confirm --confirm-token <token>`
4. `sale-task --task-id <taskId>` 查结果
5. `worklog` 写日志

## 3. 批量改价

用户：把这两件商品统一改成 19.9 元。

助手：

1. `price-preview --shop-id 111911953 --ids 111,222 --mode uniform --new-price 19.9`
2. 展示每个 SKU 的原价/新价
3. 确认 → `price-confirm` → `price-task`
4. `worklog` 写日志

## 4. 批量改标题

用户：给这两件商品标题前面加“新品”。

助手：

1. `title-preview --shop-id 111911953 --ids 111,222 --rules-json '[{"type":"affix","prefix":"新品"}]'`
2. 展示原标题/新标题
3. 确认 → `title-confirm` → `title-task`
4. `worklog` 写日志

## 5. 批量删除

用户：把这两件草稿删掉。

助手：

1. `delete-preview --shop-id 111911953 --ids 111,222 --source draft --draft-status draft`
2. 展示明细并明确说“删除不可恢复，确认吗？”
3. 用户确认 → `delete-confirm` → `delete-task`
4. `worklog` 写日志（标注删除不可恢复）

## 6. 生成商品图

用户：用这张图生成 3 张首图。

助手：`image-create --image-url <URL> --num 3`（**只预览**：3 张、比例按图、会扣积分）→ 用户确认 → `image-create --image-url <URL> --num 3 --confirm` → `image-task --task-no <taskNo>` → 把图片 URL 给用户 → `worklog`。

## 7. 晓风：查抖店商品

用户：看看晓风这家店在售的抖店商品。

助手：`xf-check`（校验店铺 token）→ `GET /product/v2/list?status=1` → 表格（商品、类目、状态、价格、销量、库存）→ 问要不要看下架/草稿。

## 8. 晓风：批量下架抖店商品

用户：把这两件抖店商品下架。

助手：

1. 先按商品ID查明细：`GET /product/v2/list?itemIds=111,222`
2. 展示商品ID、名称、当前状态、价格，并问“确认下架这 2 件吗？”
3. 用户确认 → `POST /productMarket/putProductLine`（`itemIds=111,222&operateType=2`）
4. 汇报成功/失败，写 `worklog`（通道写“晓风”）

注意：晓风没有服务端预览，**不要**在用户确认前调写接口。

## 9. 晓风：链接铺货预览

用户：把这三个链接铺到这家店，用默认模板。

助手：

1. `POST /productMoveV2/productPreview`（`templateId` 留空用第一个模板，`links[]` 传三个链接，`startMove=false`）
2. 说明“会消耗算力，已提交铺货预览”，把返回的预览结果给用户
3. 用户确认要执行时再提交正式铺货任务

## 10. 晓风：店群踢人

用户：把这家店从店群踢掉。

助手：

1. `GET /mall/listV2` 找到店铺，展示店铺ID/名称/授权码
2. 明确说“踢出后该店铺不能再从主店复制商品，确认吗？”
3. 用户确认 → `POST /mall/kickUpGroup`（`mall_id=...`）
4. 写 `worklog`（标注店群变更）

## 11. 错误

- 店铺登录失效：让用户到至尊宝客户端重新登录；
- 积分不足：给飞影充值链接，不代下单；
- 晓风返回 `20004`：店铺没授权或应用到期，让用户续期/重新授权；
- 预览过期：重新预览。
