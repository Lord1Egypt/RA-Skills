---
name: shopify-cart-lines
description: "Shopify 主题上线前，核对改数量后同款不同刻字的商品各剩几件。Compare a saved Shopify Online Store Ajax cart with a separate shopper list after a quantity edit. Use before shipping a theme when two lines share a variant but have different custom text."
license: MIT-0
compatibility: "Python 3.10+ standard library. Local files only. No network or account needed."
---

# 购物车里的刻字对吗？ / Did the right engraving stay in the cart?

在本目录分别运行这两条命令。第一条应退出 1，第二条应退出 0。
Run these separately from this folder. Expect exit 1 first, then 0.

```sh
python3 scripts/check_cart.py --receipt assets/journals/one-each.json assets/journals/copied.json
python3 scripts/check_cart.py --receipt assets/journals/one-each.json assets/journals/right.json
```

只读本地文件。不要连接店铺或发送文件。Read local files only. Do not contact a store or send files.

## 中文

买家把「玥」从两本减到一本，「LYN」仍要一本。两本都是 Clay 4108。第一份购物车总数正确，但清单第 1 行多一本，第 2 行少一本，实际是两本 LYN。第二份各一本，顺序变了也通过。

1. 在本机复制 `assets/journals/one-each.json`。先按买家的选择写好修改后**整车**的预期清单。把 `field` 换成店内实际的定制属性名。不要从结果倒推预期。
2. 另存同一次测试修改后、状态稳定时的 `GET /{locale}/cart.js` 完整购物车 JSON，也可用已确认是最终状态的 `change.js` 购物车响应。不要用请求体、添加结果、报错或局部商品列表。只用虚构或已脱敏的本地文件，删除令牌、备注和买家资料。不要把原始文件贴进聊天或上传。脱敏时保留不同文本之间的区别。
3. 替换下方命令中的两个文件路径。备好回执和虚构案例，供店主转给主题开发者。同款多行时，单靠变体编号无法区分。核对修改当时的行键或从 1 起算的行号。若传了 `properties`，它会覆盖原有属性，请检查有没有漏传。修复后仍用原清单复测。

## English

Reduce 玥 from two journals to one. Leave LYN at one. Both should be Clay 4108. The first cart has the right total but one extra copy of row 1 and none of row 2. The second has one each, in reverse order.

1. Copy `assets/journals/one-each.json` locally. Before looking at the result, write the shopper's intended **whole cart** after the edit. Set `field` to the store's exact customization property name.
2. Separately save the settled cart JSON from `GET /{locale}/cart.js` for that test, or the full `change.js` response if known to be final. Avoid request bodies, add responses, errors and partial lists. Use synthetic or locally redacted files only. Remove tokens, notes and buyer details. Never upload or paste raw files into chat. Keep distinct text distinct when redacting.
3. Substitute both paths below. Prepare the receipt and a synthetic example for the merchant to share with the theme developer. A shared variant ID is ambiguous. Check the line key or one-based position at edit time. Sending `properties` replaces the entire map. Retest the fix against the same list.

```sh
python3 scripts/check_cart.py --receipt intent.json cart.json
```

## 回执 / Receipt

给程序读取时，去掉 `--receipt` 即输出一行 JSON。不要用回执中的行号发起修改。
Omit `--receipt` for one JSON record. Never use receipt positions as edit targets.

| 退出码 / Exit | 处理 / Action |
| --- | --- |
| 0 MATCH | 最终明细相符。Final contents agree. |
| 1 MISMATCH | 暂缓上线，检查差异。Hold the change and inspect differences. |
| 2 INVALID | 输入不足或不支持，不能下结论。Fix the inputs before deciding. |

`expected_rows` 和 `item_rows` 分别指清单和购物车中的位置，从 1 开始。空数组表示没有完全相符的行。`delta` 是实有减应有。`missing` 和 `extra` 按件计。回执会显示变体编号、行号和数量，分享前请核对。没有有效回执就无法判断。

`expected_rows` and `item_rows` are one-based positions in their respective files. An empty list means no exact counterpart. `delta` is got minus want. `missing` and `extra` count units. Share only with care, as variant IDs, positions and counts remain visible. No valid receipt means no decision.

回执按变体、完整属性组合与数量核对这一次快照。The receipt compares each variant, its complete set of properties and the quantity in this snapshot.

[三只杯子，£36，两处错配 / Three mugs, £36, two wrong designs](references/mugs.md) · 姓名和字体都齐全，搭配却错了。Every name and font is present. Check which ones belong together.

[输入规则、其他示例与来源 / Input rules, more cases and sources](references/inputs.md)
