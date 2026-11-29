# 土方算量 · tufang-suanliang

土方横跨土建、市政、园林、新能源、水利，但这只是项目类型的差别，不是算量口径的差别。决定怎么算的只有几何形态：**面（场平）、线（沟槽）、点（基坑）**，三套公式覆盖全部专业。

真正的难点不在专业规则，而在**原地面从哪来**。设计图纸给不出原始地貌，所以原地面只有三条路：**实测点**（GPS/RTK/全站仪，唯一可作正式量）、**地勘孔口标高**（概算）、**全场单一标高假定**（概算）。

## 状态

**v0.15.2 起三角剖分在 10 万点规模下 6.5 秒出网、占 150MB，判据用相对误差界（近重复点、紧凑簇、万米坐标都不再漏缝），扫描件也能读（本机离线 OCR，结果强制标降级），地勘报告能直接读成钻孔数据，四条算量链路都可出量，清单编码进规则库、坑与沟共用支护三态、原地面四档（含趋势面）、挖填沿零点切分、有部位台账也能读第三方软件表对量**：全场面差（TIN / 方格网 / 趋势面 / 单一标高假定）、基坑双轨（直壁 / 单级放坡 / 分级放坡，同型 `count` 批量）、线性工程断面法（同样支持直壁与分级、含井位去重、河道水上/水下/清淤分档）、回填四类（肥槽/顶板覆土/种植土/换填）。土类分账、计算书、土方平衡齐备。水利的定额子目与费率仍须按项目确认。

```bash
# 0 地勘报告 → 钻孔数据（孔口标高 / 分层 / 水位），xlsx/docx/pdf/csv/txt/图片都能读
python3 scripts/volume_calc.py geotech --report 岩土勘察报告.pdf \
  --out 地勘.json --points 孔口标高.json --contract 契约片段.json
#   扫描件/拍照件走本机离线 OCR（--ocr auto 默认）；结果带 ocr_degraded=true，须与原件核对

# 1 测绘点接入（自动识别列序、坐标带号、GBK 编码）
python3 scripts/survey_ingest.py 点文件.csv --out 点位.json --source-type rtk

# 2 生成输入契约（基准校验 + 三档判定 + 留孔验证 + 整平检测）
python3 scripts/earthwork_contract.py build \
  --out 土方契约.json --project 项目名 --zone 一区 --specialty 土建 \
  --geotech 地勘.json --survey 点位.json --area-m2 10000 \
  --crs-name "CGCS2000 3度带 39带" --crs-zone 39 \
  --height-system 1985国家高程 --design-ref "竖向设计图 JZ-03"

# 3 全场面差算量 + 土类分账
python3 scripts/volume_calc.py site --contract 土方契约.json \
  --design-flat 49.20 --with-strata --out 结果.json

# 4 基坑类构件（清单量 / 施工量双轨）
python3 scripts/volume_calc.py pit --pits 基坑.json --out 基坑结果.json

# 4b 只有地勘孔口标高、无实测地形：拟合趋势面（强制 D 档）
python3 scripts/volume_calc.py site --contract 土方契约.json --boundary 场地.json \
  --existing-trend 孔口标高.json --design-flat 23.20 --out 场平.json

# 5 线性工程：断面法（管沟、河道、路基）
python3 scripts/volume_calc.py section --sections 断面.csv \
  --k 0.33 --bottom-width 2.4 --bill-width 2.0 --bottom-flat 47.2 \
  --wells 井位.json --pipe-od 0.8 --bedding-thickness 0.15 --out 断面结果.json

# 5a 管沟两侧钢板桩 / 土钉墙（直壁）：K 不参与几何
python3 scripts/volume_calc.py section --sections 断面.csv --support vertical \
  --bottom-width 2.4 --bill-width 2.0 --bottom-flat 47.2 --out 直壁沟槽.json

# 5b 深沟分级放坡：每级高 = 最大挖深 / 级数，级间留马道
python3 scripts/volume_calc.py section --sections 断面.csv --support benched \
  --k 0.5 --levels 3 --berm-width 1.2 \
  --bottom-width 2.4 --bill-width 2.0 --bottom-flat 47.2 --out 分级沟槽.json

# 5c 河道、水库：按水位拆水上/水下，按淤厚单列清淤
python3 scripts/volume_calc.py section --sections 河道断面.csv \
  --water-level 48.20 --water-level-source "常水位 48.20，2026-05 水文站实测" \
  --muck-depth 0.6 --out 河道结果.json

# 6 回填：肥槽、顶板覆土、种植土、换填
python3 scripts/volume_calc.py backfill --items 回填清单.json --out 回填结果.json

# 7 计算书
python3 scripts/volume_calc.py report --result 结果.json \
  --contract 土方契约.json --out 计算书.md

# 8 土方平衡 / 状态换算（回填直连，自动区分场内与外购）
python3 scripts/balance_plan.py --result 结果.json --backfill 回填结果.json --out 平衡.json
python3 scripts/state_convert.py --value 1000 --from 夯实后 --to 天然密实

# 9 部位台账（多部位归集成对量表，出 Excel）
python3 scripts/volume_calc.py ledger --items 台账清单.json \
  --out 台账.json --md 台账.md --xlsx 台账.xlsx

# 10 对量（读第三方软件导出表，逐部位比差 + 复算明细公式）
python3 scripts/xlsx_compare.py --xlsx 土方工程.xlsx --ledger 台账.json \
  --out 对量.json --md 对量.md --xlsx-out 对量表.xlsx

# 11 清单规则库（按版本查编码与计量规则，别凭记忆写编码）
python3 scripts/volume_calc.py rules --std GB50854-2013
python3 scripts/volume_calc.py rules --item 整理绿化用地
```

自测（含解析解验算）：`python3 tests/selftest.py`

## 精度四档

| 档 | 条件 | 误差 | 可用于 |
|---|---|---|---|
| A 精算 | 实测点 ≥1 点/100㎡ | ±2~3% | 报价、对量、结算 |
| B 概算 | 0.2~1 点/100㎡，或有坐标孔 ≥3 | ±5% | 报价（单独成行） |
| C 粗算 | 0.05~0.2 点/100㎡ | ±10~15% | 方案比选 |
| D 估算 | <0.05 点/100㎡，或单一标高 / 趋势面 | >±20% | 只出方向，不出量 |
| insufficient | 无地勘无测绘 | — | 只出缺数据清单 |

D 档与 C 档不是程度差别而是性质差别：C 档点虽稀但仍是实测，插值面还追得上起伏；D 档点间距已远大于地形起伏尺度，出来的是趋势面。内插点占比超过 30% 自动降档；只有 A 档且基准全通过才置 `final_quantity=true`。

原地面只有地勘孔、没有实测地形时，用 `--existing-trend` 拟合倾斜平面 `z = a·x + b·y + c`，残差 RMSE 写进结果（RMSE≈0 说明场地本来就平；>0.5m 说明起伏是局部的、单一坡向代表不了）。控制点近共线时方程奇异，直接阻断，不硬解出一个假坡向。趋势面与单一标高都强制 D 档。

断面法不看点位密度，看**断面间距**：≤20m 为 B 档（可作正式量），≤50m 为 C 档，>50m 为 D 档只作概算。与契约档位取较低者。

## 八条硬规则

1. **假定标高必须给 ±0.000 对应的绝对标高**，否则地勘绝对高程与设计面不可相减，直接阻断（退出码 22）。
2. **放坡与工作面不计入清单量**，只进施工量与差值（见 `rules/口径.json` 计量双轨）。
3. **清单量用垫层底面积，施工量用开挖坑底面积**：`base_a/base_b` 分开两者；只给 `a/b` 时清单量按坑底计，会把工作面算进结算量。
4. **支护形式决定几何**：直壁（排桩、土钉墙、钢板桩）上下口等大、K 不参与；分级放坡逐级棱台加马道，不得按单级累加。`pit` 与 `section` 共用同一套三态——管沟打钢板桩用 `--support vertical`，不拿 `--k 0` 去凑。
5. **放坡系数不得默认取 0**：断面法缺 `--k` 且无土类依据时直接阻断（退出码 22），不静默按垂直开挖算。
6. **肥槽不得给放坡系数**：肥槽沿支护面垂直回填，`k>0` 直接阻断；净宽指结构外皮到支护面的净距。
7. **水上/水下不得合并，水位必须带出处**：水上+水下恒等于总挖方，闭合差超 0.01% 判分档不可用；缺 `--water-level-source` 阻断正式量。
8. **清淤是水下子集，三项不得相加**：`清淤 + 水下非清淤 = 水下`；清淤只算水位以下的淤泥层，并受开挖深度截断。
9. **地勘表读错一列，整场差几米**：孔口标高、层底标高、水位必须从报告原表读，不手抄。表头认不出时按惯例列序取数，事后用值域反查（坐标、高程量级），对不上直接阻断 22。
10. **OCR 只做录入辅助，不当原表用**：扫描件与拍照件走本机离线 OCR，扫描 PDF 直接抽页面位图（不走 72dpi 系统渲染，那会把中文表格糊成乱码）。结果一律 `ocr_degraded=true`、`ok=false`，并强制再过一遍值域反查——OCR 最典型的错法是丢小数点（1.20 → 120），值看着仍然像样。
11. **分层缺层底分清「推得出」与「猜出来」**：下层层底+层厚可精确反推；末层用孔深兜底也精确；末段多层才均摊，标 `estimated=true` 且不进土类平均层厚；中间层缺且下方无层厚则报缺，不拿下方层底硬顶。

## 断面法的三个实现要点

- 断面面积**解析求解**：零点由方程解出，不靠加密采样，结果不随步长漂移（线性地面 + 放坡的解析解 8.970131㎡，实测一致）。
- 相邻断面间面积按线性变化，梯形积分即精确值；棱台法同时输出作校核，两法差异大说明断面太稀。
- **井位与沟槽不得重复计量**：井位段从沟槽计量长度中扣除，井体单独按基坑棱台算，扣除长度与井量表都写进计算书。

## 依赖

- `cad-file-reader` ≥0.41.0（唯一识图底座，本技能不读图纸）
- `lis-skill-bus` ≥0.1.11（契约接线）
- 可选 `image-ocr`（扫描件/拍照件走本机离线 OCR；不装则扫描件报 21，其他格式不受影响）
- Python ≥3.10，无第三方依赖

## 文件

```
SKILL.md                      技能入口与退出码
references/data-contract.md   数据契约全文（三档、推定链、基准校验、格式要求）
schemas/                      earthwork-contract/v1 JSON Schema
scripts/survey_ingest.py      测绘点接入
scripts/geotech_parse.py      地勘报告解析：xlsx/docx/pdf/csv/图片 → 钻孔与分层
scripts/ocr_bridge.py         扫描件通道：调本机 OCR，清洗表格线、按列数对齐
scripts/earthwork_contract.py 契约生成与校验
scripts/volume_calc.py        算量内核（TIN/方格网/基坑棱台/断面法）+ 计算书
scripts/balance_plan.py       土方平衡、外弃、缺方、运输虚方
scripts/state_convert.py      体积状态换算与土类查询
scripts/volume_calc.py ledger 部位台账：归集、编号校验、假定分列、缺土阻断、闭合自检
scripts/xlsx_compare.py     对量：读第三方软件表、公式复算、汇总明细核对、逐部位比差
rules/清单/                   清单编码与计量规则，按规范版本分文件
  GB50854-2013.json           房建：9 项含回填方与余方弃置
  GB50857-2013.json           市政：管道沟槽按中心线，井的土方并入
  GB50858-2013.json           园林：050101010 整理绿化用地 / 050101009 种植土回换填
  GB50858-2024.json           园林新版：050101005 / 050101003 / 050101004
  SL328-2006.json             水利：无 GB 编码，按章节列项 + 水上水下清淤分档
rules/口径.json               计量双轨、场景映射、禁止项、水上水下分档、挖填分解、规则库选择
rules/换算.json               体积状态换算、土类分级、放坡系数（含起坡点）、工作面
references/                    按需文档（form-area / form-line-trench / form-line-channel / form-point / backfill / data-contract）
docs/example-contract.json    完整示例契约
docs/example-quantity.json    示例算量结果
docs/example-report.md        示例计算书
docs/example-section.json    断面法示例结果（300m 管沟 + 7 座井去重）
docs/example-section-report.md 断面法示例计算书
docs/example-backfill.json   回填示例结果（肥槽+顶板+种植土+换填）
docs/example-backfill-report.md 回填示例计算书
docs/example-channel.json    河道示例结果（400m，水上/水下/清淤三档）
docs/example-channel-report.md 河道示例计算书
tests/selftest.py             自测（含解析解验算）
tests/fixtures/               样例数据
```

## 边界

本技能输出为计划口径，不替代翻样下料、劳务结算与竣工计量。土石比、放坡系数、工作面缺依据时一律进缺项清单，不用默认值凑数。

`docs/` 与 `tests/` 里的项目名、坐标、孔号、合同编号均为**虚构示例**，与任何实际项目无关：项目名一律写作「示例项目-某…」，坐标取整数基准（东 500000、北 4000000）便于核对，不对应真实场地。

许可证：CC-BY-NC-SA-4.0
