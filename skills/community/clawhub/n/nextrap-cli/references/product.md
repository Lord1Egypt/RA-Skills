# 产品目录、详情和趋势
<!-- reference-type: command -->

> **范围**：按名称查产品候选，按产品 ID 查详情或公共请求量趋势。目录检索需要正式 Nextrap CLI v1.0.1 或更新版本，并已配置该环境的 API Key。各子命令以当前 CLI 的帮助为准。
<!-- slot: 范围 -->

## 执行一次目录检索

把占位符替换为用户提供的产品名称或名称片段，作为一个位置参数传入。查询词直接使用名称，保留其中的空格。匹配名称片段时无需加星号。没有日期参数，也无需先查询日志。

```bash
PRODUCT_NAME='[产品名称]'
nextrap-cli product search --size 5 -o json -- "$PRODUCT_NAME"
```

`--page` 默认 1，`--size` 默认 20，允许 1–3000。示例只取 5 条。首屏没看到某个具体产品时，说明本页看到了什么及匹配总数。只有用户要求继续查看候选时才翻页。
<!-- slot: 主题 -->

## 解释结果

- `data[].id` 是十进制字符串，原样保留。名称相同的产品也按各自 ID 列出。
- `data[].product_name` 是目录中的产品名称。
- `total` 是匹配的目录产品总数。当前页为空时，若 `total=0`，说明目录没有匹配。若 `total>0`，说明指定页没有返回条目。两种情况都直接说明结果，不换关键词或自动翻页。
- 只问产品候选时，到这里就结束。用户还要查请求时，按用户确认的产品名称进入 [URL / 产品调查流程](workflow-url-product-investigation.md)。产品 ID 用来区分候选，日志的 `product` 条件按名称写。目录名称与日志中的名称可能不一致。要查请求时，先按片段取少量日志确认实际产品名称，只有需要缩小到某个已确认的产品时才用完整匹配。目录命中不能证明有攻击记录。
<!-- slot: 主题 -->

认证或业务错误按 [主文件的退出码说明](../SKILL.md#出错时如何继续) 处理。保留返回的错误文案和查询条件。

## nextrap-cli product info

用 `product search` 返回的产品 ID 查看基础信息。需要登录，是否可见由服务器判定。同名结果分别使用各自的 ID。

```bash
nextrap-cli product info "$PRODUCT_ID" -o json
```

`data` 包含 `id`、`product_name`、`product_name_en`、`createtime` 和 `is_public`。英文名称可能为空。产品 ID 保持字符串。

## nextrap-cli product trend

使用用户指定或 `product search` 返回的产品 ID，保留十进制字符串。同名候选需要先确定要查哪个 ID。

```bash
nextrap-cli product trend "$PRODUCT_ID" --start "$START" --end "$END" -o json
```

`--start` 与 `--end` 一起提供，格式为 `YYYY-MM-DD`。两者都省略时默认请求最近一个月。仅支持公共数据。报告中把 `meta.requested_start` 和 `meta.requested_end` 写为请求范围，服务端可按权限缩小实际范围。

`data[].name` 是服务端返回的时间桶标签，`value` 是该桶的请求数，`total` 是返回的桶数。按原标签汇报。响应缺少某个时间桶时保留缺口。空列表表示本次查询没有返回趋势数据。
