# 两份文件，一次改动 / Two files for one edit

**清单 / Intent** (`assets/tags/keep-five.json`)

```json
{
  "field": "编号",
  "expected": [
    {"variant_id": 59602734192011, "quantity": 3, "properties": {"编号": "007", "_typeface": "Serif"}},
    {"variant_id": 59602734192011, "quantity": 2, "properties": {"编号": "7", "_typeface": "Serif"}}
  ]
}
```

**购物车 / Cart** (最小示例 / minimal example)

```json
{
  "item_count": 5,
  "items": [
    {"variant_id": 59602734192011, "quantity": 4, "properties": {"编号": "007", "_typeface": "Serif"}},
    {"variant_id": 59602734192011, "quantity": 1, "properties": {"编号": "7", "_typeface": "Serif"}}
  ]
}
```

## 中文

- 每个文件最多 1 MiB，UTF-8 JSON，键不能重复。清单严格按上例填写。同一变体在 `field` 指定的属性上须有至少两个不同的非空白文本值。清单可包含其他商品，普通商品用 `{}`。删除的行从清单中省略。
- 两边都要有 `variant_id`、`quantity` 和 `properties`。前两项是小于 2⁶⁴ 的正整数，后者为属性名和文本值组成的对象。购物车里的 `null` 属性对象按 `{}` 处理。`item_count` 是整车总件数。保留 `items` 的原顺序。若有 `id`，应等于数字变体编号。若有 `key`，应为变体编号、冒号和非空标识组成的唯一字符串。不要用它们替代 `variant_id`。
- 包括下划线开头的属性，逐字核对所有名称和值。空格、大小写、前导零和不同的 Unicode 序列都有区别。仅合计变体与全部属性相同的行，忽略价格、键的变化和排序。不推断哪一行变成了另一行。
- 只检查普通单次购买商品。不要删掉销售计划、组合或父子关系来强行通过。若只能提供错误响应，先取得修改后的完整测试快照。

## English

- Each UTF-8 JSON file is limited to 1 MiB. No duplicate keys. Use exactly the intent fields above. At least one variant needs two distinct nonblank text values under `field`. Include other items too, using `{}` for plain goods. Omit removed rows.
- Both sides require `variant_id` and `quantity` as positive integers below 2⁶⁴ plus `properties` as a map of named strings. A null cart properties object means `{}`. Keep all `items` in source order and `item_count` equal to total units. If retained, numeric `id` must match the variant and each unique `key` must start with that variant and a colon followed by a nonempty identifier. Neither substitutes for `variant_id`.
- Every name and value counts, including private properties starting with an underscore. Preserve whitespace, case, leading zeros and Unicode sequences. Sum only identical variant and property combinations. Ignore prices, key changes and order. Never infer a substitution from two unmatched rows.
- Standalone one-time items only. Do not strip selling plans, bundles or parent links to force a match. If an edit failed, use the subsequent complete test cart, never the error response.

## 复测 / Replays

把同一目录下的清单和快照依次作为两个参数。以下均为虚构示例。
Pass intent then snapshot from the same folder. All examples are synthetic.

| 文件夹 / Folder | 清单 / Intent | 快照 / Cart | 结果 / Result |
| --- | --- | --- | --- |
| assets/journals | one-each.json | moss.json | 1 少一件 4108，多一件 4107 / short one 4108, extra 4107 |
| assets/journals | one-each.json | blank.json | 1 少一本刻字本，多一本空白本 / one missing engraving, one extra plain book |
| assets/journals | raise-second.json | raised-first.json | 1 加错行 / first increased instead of second |
| assets/journals | raise-second.json | split.json | 0 同样刻字分成两行，价格不同 / same text across two prices |
| assets/tags | keep-five.json | shifted.json | 1 预期 3 + 2，实际 4 + 1 / quantities shifted |
| assets/tags | keep-five.json | unchanged.json | 0 数量保持 3 + 2 / unchanged after refused increase |

```sh
python3 scripts/check_cart.py assets/tags/keep-five.json assets/tags/shifted.json
python3 scripts/check_cart.py assets/tags/keep-five.json assets/tags/unchanged.json
python3 tests/test_receipts.py
```

## 来源 / Sources

[Shopify Cart Ajax](https://shopify.dev/docs/api/ajax/reference/cart) 提供购物车格式及单行修改规则。See the cart JSON, shared variants and `change.js` property replacement examples. [Shopify line item](https://shopify.dev/docs/api/liquid/objects/line_item#line_item-key) 解释行键为何会变化。Keys can change with properties or discounts. [独立案例 / Merchant report](https://community.shopify.com/t/bug-with-product-stock-and-cart-updating-on-same-variants/279988/3) 提供了五件商品数量转移的测试思路。The five-unit example models a reported outcome and makes no claim about current platform behavior.
