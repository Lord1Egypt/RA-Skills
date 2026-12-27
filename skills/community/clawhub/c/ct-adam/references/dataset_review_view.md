<!-- ct-adam 参考 · ADaM 数据集只读查看口径 -->
# ADaM 数据集只读查看口径（dataset_review_view）

> 单一真源：`scripts/dataset_viewer.py`（ct-base 共享注入，规范见 `ct-base/references/dataset_viewer.md`）。
> 定位：ADaM 推导结果（ADSL/ADAE/ADLB/…）在交付前的人工核对环节，统一「看数据」的语义口径。
> 2026-12-06 新增（§21 只读查看语义层吸收）。

## 一、适用场景

- 派生结果抽查：`adam_build.py` 产出后，按受试者/参数/访视筛出记录逐条核对；
- 与 SDTM 源数据对照：确认 BASE/CHG/PCHG/ADY/ADTTE 等派生值的来源链路；
- 精度核对：日期型变量（ADT/ADTFT 等）须切回**原始值**看 SAS 存储数值，不看格式化字符串。

## 二、强制口径（与 ct-sdtm 一致，不另立标准）

| # | 口径 | 说明 |
|---|---|---|
| 1 | 三行表头 | 变量名 / Label / Format 同屏；ADaM 变量缩写多，不得只看变量名 |
| 2 | 缺失码分列 | `._ < . < .A…< .Z` 分开计数；派生失败的缺失与「不适用」的缺失要能区分 |
| 3 | 双值切换 | 业务阅读用格式化值；精度/回归核对用 `--raw` 原始值 |
| 4 | WHERE fail-closed | 筛选用 SAS 方言子集（`IN`/`BETWEEN`/`MISSING()`），语法错直接报错 |
| 5 | 原始值为准 | 统计、导出、比对一律依据原始值，Format Catalog 仅显示 |

## 三、调用示例

```bash
python dataset_viewer.py preview --input out/adam/adsl.xpt \
    --where "TRT01P = 'Drug A' AND AGE >= 65" --cols USUBJID,TRT01P,AGE,AVGDD,CUMDOSE
python dataset_viewer.py export --input out/adam/adae.xpt --out ./review --where "AESER = 'Y'"
```

## 四、与既有契约的关系

- **不替代** `references/adam_rule_contracts.yaml` 的机器可检契约（那是验收层）；本文件是**人工查看层**口径。
- **不替代** `references/core_oracle_divergence.md` 的双引擎 oracle 比对（那是规则合规层）。
- 与 ct-sdtm `references/validation-scope.md` 第一层「数据查看口径」并列，语义同源。

## 五、边界

只读、不写回；不做 CORE/Pinnacle 21 校验宣称；大文件整表载入（先用 inspect 看规模）。
