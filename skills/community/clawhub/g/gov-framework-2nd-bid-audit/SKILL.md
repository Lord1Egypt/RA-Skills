---
name: gov-framework-2nd-bid-audit
display_name: "政府采购框架协议二阶段竞价、入围淘汰率、最高限制单价与量价联动合规审计器"
version: "1.0.0"
description: "Pre-check closed framework shortlists, bidding thresholds, call-off prices, discounts and spending."
description_zh: "对封闭式框架协议单包单品进行入围、竞价门槛、成交价格、预算、拆单和供应商集中度辅助预审。"
---
# 适用范围

用于入围方案复核、订单放行前检查和累计支出复盘。仅供辅助预审，不构成最终审计或法律意见。
参照财政部令第110号第二十七条、第三十二至三十四条理解一般封闭式场景。
第二十七条的两家要求涉及提交响应和符合条件的供应商，工具另设拟议入围数下限。
所有参数均标记为 **拟议 / PENDING_POLICY_PARAM**，按征集文件复核。
不处理特殊淘汰规则、开放式框架、轮候次序、最低报价评选或跨订单累计阶梯。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 input.json 即可复现第三条命令，预期无预警、累计 952 元。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "start":"2026-01-01","end":"2026-12-31","eligible":3,
  "ceiling":100,"budget":1200,"threshold":800,
  "suppliers":[{"id":"A","price":100},{"id":"B","price":90}],
  "tiers":[{"qty":5,"discount_pct":5}],
  "orders":[
    {"id":"O1","date":"2026-02-01","supplier":"A","mode":"bid","demand":"X","qty":5,"price":95},
    {"id":"O2","date":"2026-02-02","supplier":"B","mode":"direct","demand":"Y","qty":6,"price":79.50}
  ]
}
```

--demo 与 --input PATH 必选其一。--format 支持 json 或 md，默认 md。
正常输出返回 0（含仅有 WARNING），指定 --strict-exit 且存在 CRITICAL 返回 2，输入或参数错误返回 1。
内置示例合计 1890 元，触发 AGREEMENT、TIER、BUDGET、SPLIT、CONCENTRATION，前两条命令分别返回 2 和 0。

## 输入 JSON

UTF-8 对象（允许 BOM），拒绝重复键、未知字段。键名和字符串值禁止 C0、DEL、C1 控制字符，含转义后解码出的字符。数组各至多 10000 项，可为空。
数值用普通十进制数或同格式字符串，格式为 `-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,6})?`，须完整匹配。
拒绝多余前导零（如 `"01"`、`"00.50"`）、科学计数法、布尔值及非有限值。数值范围为 0 至 999999999999，负零按零处理。
金额单位元，最多两位小数。百分数 0 至 100，最多六位小数。数量和家数为正整数，不带小数点。各字段另有下限时按下表执行。
各标识大小写敏感，符合 `[A-Z][A-Z0-9_-]{0,31}`，请只用脱敏代号。

|根字段|含义|
|---|---|
|start, end|协议起止日期 YYYY-MM-DD，含两端，起日不得晚于止日|
|eligible|资格和实质性审查均通过的有效响应家数，包含入围者|
|ceiling, budget, threshold|正金额，依次为最高限制单价、包授权预算、竞价门槛|
|suppliers|全部入围记录，每项 id 唯一、price 为协议单价，家数不得超过 eligible|
|orders|按日期非递减的包内全部订单，每项字段见下文|
|min_elimination_pct|可选，淘汰率下限，默认 20，范围 20 至 100|
|min_shortlisted|可选，入围家数下限，默认 2，整数 2 至 10000|
|concentration_pct|可选，集中度上限，默认 70|
|tiers|可选，默认空数组，每项 qty 为起量、discount_pct 为正减让百分数，两列各自严格递增|

订单必填 id（订单内全局唯一）、date（协议期内 YYYY-MM-DD）、supplier（入围 id）、
mode（direct 直接选定、bid 二次竞价、rotation 顺序轮候）、demand（同一采购需求分组代号）、
qty（数量）、price（实际成交单价）。同一需求跨供应商沿用同一代号。

## 边界与输出

单笔金额为数量乘以实际成交单价。拟议竞价门槛按单笔检查，直接选定和顺序轮候均属非竞价。
单笔达标时按订单报错，未达标的正额订单仍按需求跨供应商汇总。二次竞价和零金额订单不参与这两项检查。所有订单均计入预算和分配统计。

|代码|触发条件，末两项为 WARNING，其余为 CRITICAL|
|---|---|
|ELIGIBLE|有效响应不足 2 家|
|ELIMINATION|有效数减入围数，再除以有效数，低于淘汰率下限|
|SHORTLIST|入围数低于入围下限|
|CEILING|协议价高于最高限制单价|
|AGREEMENT|任一方式成交价高于本供应商协议价|
|TIER|单笔数量达到的最高档适用于整单，成交价高于协议价乘以（1 − 减让率）后四舍五入到分的限价|
|BUDGET|含异常订单的累计实付口径成交额首次超过预算|
|BID_REQUIRED|非竞价单笔金额大于或等于门槛，每笔触发一条 CRITICAL，ref 为订单代号|
|SPLIT|同需求至少两笔正额、各自低于门槛的非竞价订单合计达到门槛，仅提示复核|
|CONCENTRATION|单供应商金额占全包成交额比例高于上限|

例如，同需求直接选定 500 元、顺序轮候 380 元，门槛为 501 元时触发 SPLIT，降至 500 元时首笔触发 BID_REQUIRED，降至 100 元时两笔分别触发 BID_REQUIRED。

Markdown 包含审计提示、入围与分配、全部量价联动阶梯（含未命中档，空表显示“未配置阶梯。”）和订单明细。表格与提示中的代号将下划线转义为 `\_`，JSON 保留原代号。

JSON 根字段如下，所有数值输出普通十进制字符串，零统一为 "0"。淘汰率和成交额占比按未舍入值比较，展示四舍五入至两位。

- title、policy、disclaimer 分别为标题、参数标记、辅助工具声明。start、end、eligible 同输入。
- parameters 包含 ceiling、budget、threshold、min_elimination_pct、min_shortlisted、concentration_pct、tiers，含默认值。
- shortlisted、eliminated、elimination_pct、spent、remaining 为入围数、淘汰数、淘汰百分比、累计成交额、预算余额。
- suppliers 在输入项上增加 amount 和 share_pct，表示成交额与占比百分数，总额零时占比为 null。
- orders 在输入项上增加 discount_pct、cap、amount、cumulative，依次为减让百分数、联动限价（无档取协议价）、订单金额和累计额。
- alerts 数组每项包含 level、code、ref、message。ref 为 STAGE1、供应商代号、订单代号或需求代号。空数组表示未触发。

## 资源索引

- engine.py 提供离线 CLI 和内置脱敏场景。
- test_engine.py 覆盖规则、边界、示例及命令行退出码。
