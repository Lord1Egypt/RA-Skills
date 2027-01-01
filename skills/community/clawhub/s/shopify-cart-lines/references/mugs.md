# 三只杯子，£36，两处错配 / Three mugs, £36, two wrong designs

客户订了三只同款杯子。按件数打折时，三只一起计价。交给印刷厂时，每个姓名都要配上它自己的字体。

One variant earns a quantity discount across all three mugs. The printer still needs the right typeface for each name. Can you spot the pair that changed?

| 杯身文字 / Name | 客户要求 / Requested | 购物车 / In cart | 金额 / Price |
| --- | --- | --- | --- |
| YU | Serif | Script | £12 |
| MIA | Script | Serif | £12 |
| SAM | Sans | Sans | £12 |

姓名、字体、总件数和金额单独核对都对得上。先按原清单核对一次，再用同一份清单复核改正后的文件。

Both carts contain the same three names and the same three typefaces. Run each comparison from the skill directory with the same [original list](../assets/mugs/list.json).

```sh
python3 scripts/check_cart.py --receipt assets/mugs/list.json assets/mugs/swapped.json
python3 scripts/check_cart.py --receipt assets/mugs/list.json assets/mugs/corrected.json
```

1. [错配 / Swapped](../assets/mugs/swapped.json) · `MISMATCH` (1). 清单第 1、2 行找不到对应组合。购物车第 2、3 行是两种意外组合。Two ordered designs are missing and two other designs appear instead. SAM matches, even though it now comes first.
2. [改正 / Corrected](../assets/mugs/corrected.json) · `MATCH` (0). 改正后保留倒序，三种组合全部相符。The printer can match each row after the correction. The order of the rows is immaterial.

[合并计价示例 / Pricing example](https://help.mnmlapps.com/en/articles/21-combine-quantities-for-the-same-variant) · 此处的姓名与错配均为虚构。金额是对照条件。The names and swap are fictional. The two saved totals are held constant to isolate the design check.
