# 积分统计与使用明细接口

两个接口均为 POST JSON，认证头沿用 `qianlimaApiKey`。免费、余额为 0 仍可查询；需要有效账号 Key。余额仍用 [entitlement](api-entitlement.md) 的 `availablePoints`。业务成功使用 `code=200`，失败保留原错误且 `data=null`，不返回部分结果。

## 统计 `/api/user/points/consumption`

| 入参 | 类型 | 约定 |
| --- | --- | --- |
| beginTime、endTime | string/null，可选 | 仅 `yyyy-MM-dd`，北京时间自然日，包含起止日；null 为未传，空字符串、无效日期、时分秒输入错误 |
| capabilityCodes | string[]/null，可选 | [积分消耗类型](enums.md#积分消耗类型)，最多 20 项，区分大小写，去重；不传/null/[] 为全部。未知编码或空白/null/非字符串元素整次失败，不接受权益查询或公开页面内部拆分编码 |
| apiKeys | string[]/null，可选 | 同账号一个或多个完整 Key，最多 100 项，每项去首尾空白后最长 64 字符、去重。不传/null/[] 为账号全部 Key；任何无效或跨账号 Key 整次失败 |
| allKeys | boolean/null，可选 | 默认 false。无非空 apiKeys 时，true 展开全部 Key，false 仅账号汇总；非空 apiKeys 始终展开所选 Key。字符串或数字错误 |

两端都不传为近 7 天含今天；仅开始日则结束日加 6 天，仅结束日则开始日减 6 天。查今天必须同时传今天的两个日期。开始不能晚于今天，结束不能早于开始；结束为今天或未来时截至查询时。

单次最多 1 个日历年：开始日零点到结束日次日零点，不超过开始日期加 1 年；闰日取目标月末。先校验原始请求跨度，再截到当前时间。不拆分绕过，不设消费记录数量限制、不分页。

| 返回字段 | 类型 | 含义 |
| --- | --- | --- |
| consumedPoints | integer | 本次全部条件下的实际消费总额，非负 |
| capabilityDetails | object[] | 全部非零能力小计，消费降序，同分编码升序 |
| keyDetails | object[] | 仅展开 Key 时返回；包含已知零消费 Key，指定时按入参去重顺序 |

能力项字段：`capabilityCode`、`capabilityName`、`consumedPoints`、`monthDetails`；展开 Key 时另有 `keyDetails`。
Key 项（顶层与能力内同结构）：`apiKey`（string/null）、`consumedPoints`、`monthDetails`。
月份项：`month`（yyyy-MM）、`consumedPoints`，升序、只含有消费月份。三处月份分别为能力月份、顶层 Key 月份、能力下 Key 月份。没有顶层账号月份字段，也没有 `statistics`。

各月份和等于所属项合计；能力项下各 Key 和等于该能力合计；顶层 Key 和、能力和各自等于总额。月份金额只覆盖请求日期与该月的交集，不能将不足整月当整月。总额及所有子项由后端计算；账号月份可用完整能力月份确定性相加，不从明细或单价估算。

无消费返回总额 0、能力列表 []；展开时仍有已知零消费 Key 及空月份列表。只统计已确认扣分，按结算时间归属，排除待结算、暂占、释放、零消费及充值赠送调账。标讯可视化页面按 `PUBLIC_BID_DETAIL` 合并，不拆正文/附件/时间线。未结算消费可能以后出现。

停用/软删除 Key 可指定历史查询。重新生成或物理删除后不能再用旧 Key 指定；账号合计仍包含历史。再生 Key 沿用同一记录的历史，不代表历史调用原文；`apiKey=null` 表示历史密钥无法还原，不伪造身份。

## 明细 `/api/user/points/consumption/details`

| 入参 | 类型 | 约定 |
| --- | --- | --- |
| beginTime、endTime | string/null，可选 | 日期或 `yyyy-MM-dd HH:mm`，拒绝秒级。开始分钟从第 0 秒，结束包含完整分钟；日期包含全天，当前时间截至查询时 |
| apiKeys、capabilityCodes | 数组/null，可选 | 与统计相同，默认账号全部 Key、全部能力；不支持 allKeys 或状态筛选 |
| pageToken | string，可选 | 首次不传，下一页传上次 nextToken；不能传页码/页大小 |

两端省略默认今天；仅开始则补同日结束，仅结束则补同日零点。单次实际覆盖最多 24 小时，可跨日。历史 12:00 至次日 11:59 恰好 24 小时。反向时间、未来开始无效。

只带 `pageToken` 即沿用原条件；同时带条件必须一致。首轮截止时刻固定，新增调用留待刷新。重复 token 返回同页，不直接跳页。改变条件/刷新不带 token；无效/条件不符/数据变化提示重新查询，不解释为末页。不使用搜索前 20,000 条限制。

| 返回字段 | 类型 | 含义 |
| --- | --- | --- |
| consumedPoints | integer | 全部匹配调用的消耗合计，非负，不是当前页金额 |
| rowCount、pageCount、currentPage | integer | 全部调用条数、按 30 条计算的总页数、后端当前页码（从 1 起） |
| list | object[] | 当前页最多 30 条，调用时间倒序；一调用一行，不按交易拆分 |
| nextToken | string/null | 下一页凭据；null 即结束，不再请求空页 |

每行五字段：`callTime`（yyyy-MM-dd HH:mm:ss）、`capabilityName`、`apiKey`（完整值或 null）、`callStatus`（SUCCESS/FAILED）、`changePoints`（负数为扣分、0 未扣分）。成功可能未扣费，失败可能已部分扣费，保持原值。公开标讯页面合并一行；采购意向/临期公开页面归对应详情。重复访问未扣分为 0，附件预览下载不额外增行；免费/认证/余额/积分查询本身及充值赠送调账不包含。

总额及明细按调用时间，可能与结算时间统计不同。空结果 list=[]、总额/条数/页数为0、currentPage=1、nextToken=null。历史缺失或未结算不能解释为0。一分钟可能超过30条，同秒行仍独立；无任务标识，不能凭时间或唯一记录认定任务消费。

## 错误与脚本输出

10004：时间/能力/Key/类型/跨度/分页条件等错误，按提示调整，不删除条件扩大范围。401/10001/10032/429 等沿用通用错误。500：超时、异常或明细尚未就绪；保留具体原因，不称零消费、无记录或已到末页。

脚本命令 `points-consumption` / `points-details` 使用 `--query-json`，默认 `{}`；`--query-json -` 从 stdin 读 JSON（完整 Key 不拼入可见命令）。`--current-key` 从进程认证配置填入 apiKeys，不是接口参数，不与指定 Key 或分页 token 混用。

输出 `request_query` 为实际请求、`coverage` 为按默认规则计算的北京时间范围（endExclusive 为右开边界，翻页时 null，沿用上轮范围）、`data` 和 `api_responses` 保留接口值；`view` 为可展示的确定性整理。统计 view 的 byKey/byCapability/byMonth 及四种组合对应上述小计；未展开 Key 时 keyBreakdownAvailable=false。明细 view.rows 已翻译状态并遮盖 Key。

`presentation_available=false` 表示已收到成功响应但金额/分页等数据不足以完整展示，不改判 API 成败、不补零、不盲目重试。凭据及完整 Key 可存在机器结果中，只用于后续调用，不展示、落盘或写验收报告；用户看到的 Key 始终脱敏。原公告文档中“空值为未公示”的规则不用于积分金额、分页及历史 Key。
