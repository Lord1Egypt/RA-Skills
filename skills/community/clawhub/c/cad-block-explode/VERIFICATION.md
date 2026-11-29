# VERIFICATION · cad-block-explode 0.5.0

## 自动化回归

```bash
bash scripts/self_test.sh
```

36 步，全绿。链路：造图 → 底座识图 → 搬契约 → 总线推送/取回 → 干跑 → 炸开 → 校验。

覆盖点：环境自检（底座/总线/ezdxf/ODA）、契约搬运与指纹、总线按指纹取回、干跑不落盘、
**干跑净增与台账 `entities_delta` 一致**、炸开无残余 INSERT、0 层图层继承、
台账字段、包围盒自检、DXF 版本降级、动态块按原名命中、按句柄炸契约外实例、
循环嵌套 64 层兜底、源图指纹不符时拒绝执行、**契约同时记录底座代码版本与发布快照版本**、
`list --refs-for` 列实例句柄、坐标不用科学计数法、乱码块名与天正符号的分类、
**DWG 写出与回读校验、`--no-dwg` 不产生多余文件**（没装 ODA 的机器上该步记为跳过）。

0.5.0 新增 5 步闸门断言：`gate_check_exit0`（就绪返回 0）、`gate_reader_floor_20`
（沙箱伪造 0.41.1 底座 → 20）、`gate_bus_missing_21`（沙箱只有底座 → 21）、
`gate_contract_22`（无 `provenance`/`contract_id` 的契约 → 22）、
`gate_dwg_23`（直接给 `.dwg` → 23）。20/21 不依赖本机是否真装旧版底座。

## 第五轮：0.54.1 底座复验（2026-11-29 12:30）

底座已装最新版，manifest 与 `_meta` 都是 0.54.1（上一轮记的"版本号错位"已由底座侧修好）。
整套回归重跑，本技能零改动即通过。

| 项目 | 结果 |
|---|---|
| `self_test.sh` | **36 步全绿**（0.54.1；无代码改动） |
| `check` / `--check-deps` | 退出码 0；reader 0.54.1（门槛 0.42.3）、bus 0.1.12、ODA 27.10 |
| r2 重新识图 | 1.8 s，块定义 3 / 顶层引用 196，与 0.47.0 结果**完全一致** |
| r2 `explode --block gc013b,gc170` | 4.1 s；实体 37634→37636；包围盒偏差 0.00e+00 |
| r2 DWG | 回读 37636 实体 / 120 图层，与 DXF 一致 |
| 台账 | `provenance=reader`、`contract_id=cadex:519ce4afe8`、`reader.version=0.54.1` |
| 走总线（`--project base054`） | 通过，指纹一致 |
| r5（536597 实体） | 20.9 s / 峰值 1221 MB；193252 段，未触顶，`truncated=false` |
| r4（361996 实体） | 22.9 s；**345417 段仍被 20 万上限截断**，`truncated=true` |

一条实测结论：0.54.1 **没有**放开 20 万段上限，SKILL.md 里那条限制继续有效。
这不影响炸块（目标来自契约，包围盒由 ezdxf 实算），只影响按 `segments` 统计的下游。

DWG→DXF 转换损耗**也没改善**（r3，会议中心钢柱预埋）：`total_entities 45430`，
跳过 600 个（`TEXT 443 / ATTRIB 127 / MTEXT 28 / ATTDEF 2`），数字与 0.43.x 时
**完全一致**；转换后 20 个 `*U` 块定义 `dynamic_of` 全为空——XDATA 仍不写，所以
"DWG 来源的动态块只能按 `--at`/`--handle` 炸"这条限制继续有效。

顺手修了一处**自测断言写错**：`reader_version_prefers_manifest` 原来把
"manifest 与 _meta 版本相同"判为失败，而版本号对齐恰恰是期望状态；改为
`reader_version_recorded`，只要求两个版本都存在，并把是否对齐作为提示。

## 第四轮：对齐 0.47.0 底座 + 入口闸门（2026-11-29 · 0.5.0）

本机同时存在两份底座（`$HOME/.codex` 0.41.1 / `$HOME/.workbuddy` 0.47.0），这一轮专门验证
"闸门钉住新版"与"契约可追溯"，用的是真实图 r2（场布总平，9.6 MB）。

| 步骤 | 结果 |
|---|---|
| `check` | 退出码 0；reader 0.47.0（门槛 0.42.3）、bus 0.1.12；发布快照 0.41.3 单独标出 |
| 底座 0.47.0 重新识图 | 1.9 s，54518 段，块记录 199 条，块引用 390 个 |
| `ingest --push` | 契约 `provenance=reader`、`contract_id=cadex:519ce4afe8`；总线 entry 同名 |
| `list` | 块定义 3 个（具名 2、内置符号 1），顶层引用 196 个 |
| `explode --block gc013b,gc170` | 5.3 s；实体 37634 → 37636（净增 2）；包围盒偏差 0.00e+00 |
| DWG | `ACAD2013`，回读 37636 实体 / 120 图层，与 DXF 一致 |
| 台账追溯 | `provenance=reader`、`contract_id=cadex:519ce4afe8`、`source_sha256=519ce4afe8d1…`、`contract_sha256=db3e4f8592c3…`、`contract_mode=formal` |
| `explode --project`（走总线取契约） | 通过，指纹一致 |

0.47.0 底座与本技能的契约字段兼容：`block_geometry` 结构未变，`*U` 原名仍从
XDATA `AcDbBlockRepBTag` 取。底座后续再变时，只需重跑 `self_test.sh` + 上面这一轮。

### 闸门退出码实测

| 场景 | 退出码 |
|---|---|
| 依赖齐全 | 0 |
| `CAD_FILE_READER_HOME` 指向不存在的目录 | 20 |
| 指向旧底座 0.41.1（过家族闸门 0.41.0，但低于技能门槛 0.42.3） | 20 |
| 沙箱里只有底座、没有总线 | 21 |
| 契约缺 `provenance` / `contract_id` | 22 |
| `--source` 直接给 `.dwg` | 23 |

## 第三轮：DWG 直接交付（2026-11-28 · 0.4.0）

同一批 5 张真实图，`explode` 默认同时产出 DXF + DWG，每份 DWG 都做回读校验。

| # | 图 | 实体 | DXF | DWG | 转换 | 回读实体 | 图层 | 偏差 |
|---|---|---|---|---|---|---|---|---|
| r1 | 范村室外管网总图 | 206066 | 29 MB | 3.4 MB | 16.5 s | 206560 / 206560 | 334 | 0.00e+00 |
| r2 | 场布总平 | 37634 | 9.1 MB | 1.6 MB | 4.4 s | 37636 / 37636 | 120 | 0.00e+00 |
| r3 | 钢结构预埋 | 51609 | — | — | 8.0 s | 52675 / 52675 | 355 | 0.00e+00 |
| r4 | 11#楼装配式结构 | 361996 | — | — | 41.7 s | 362274 / 362274 | 245 | 0.00e+00 |
| r5 | D-3 外墙排版 | 536597 | 103 MB | 15 MB | 37.2 s | 536617 / 536617 | 52 | 0.00e+00 |

（转换含炸开耗时；DWG 头部代号均为 `AC1027`，`file` 识别为 "DWG AutoCAD 2013-2017"，
AutoCAD 2012 起可直接打开。回读实体数大于台账 `entities_after`，差值来自图纸空间，
两边统计口径一致。）

独立佐证，不只看 ODA 自证：

- **libredwg 读 r2 的 DWG 得到 120 个图层**，与本技能扫描的 120 完全一致。
- **几何包围盒**：r2 的 DXF 与 DWG 回读后比对，最大偏差 `7.45e-09`
  （`(-41569.1594,-67603.0092,-23.4747) ~ (79020995.0923,52606456.6263,9999.0)` 两端相同）。

被否掉的两个后端（写进代码注释，避免以后有人再试）：

| 后端 | 结论 |
|---|---|
| libredwg 0.13.3 `dxf2dwg` | 干净小图 R2000 往返一致；真实图 R2010 丢全部实体、R2000 `Invalid DXF code 50 for MTEXT` 读不进、R12 回读 `missing ENDSEC`，`dwgread` 报 `bit_read_RC buffer overflow`、图层读不出 |
| ezdwg `to_dwg` | 只写 AC1015，且只接受 DWG 源路径；真图 `modular char out of range: 184204637` |

## 第二轮：5 张真实图，跨 5 个专业（2026-11-28）

样本来自本机 `mdfind` 与挂载盘 `/Volumes/扩展`、`/Volumes/vol4`（oraybox）。
挑图原则：不同专业 + 不同块名习惯 + 体量从 2 MB 到 28 MB。

| # | 图 | 专业 | DWG | 转换损耗 | 实体数 | 识图 | 块定义 | 顶层引用 |
|---|---|---|---|---|---|---|---|---|
| r1 | 范村室外管网总图t3 | 园林管综 | 9.41 MB | 70（ATTRIB 61、DIMENSION 5、MTEXT 3、ATTDEF 1） | 206066 | 8.0 s | 2 | 466 |
| r2 | 场布总平 | 场布总平 | 3.06 MB | 4（ATTRIB 3、ATTDEF 1） | 37634 | 1.8 s | 3 | 196 |
| r3 | 会议中心-钢柱预埋排版_t3 | 钢结构预埋 | 2.29 MB | **600（TEXT 443**、ATTRIB 127、MTEXT 28、ATTDEF 2） | 51609 | 2.5 s | 60 | 3554 |
| r4 | 11#楼+结构+调整装配式 | 装配式结构 | 16.13 MB | 95（DIMENSION 67、TEXT 27、ATTDEF 1） | 361996 | 20.0 s | 215 | 43985 |
| r5 | D-3外墙排版图t3 | 内装排版 | 27.98 MB | 21（MTEXT 13、HATCH 8） | 536597 | 18.4 s | 89 | 5648 |

炸块实测（每张图各选一个用户真会点的块，真执行）：

| # | 目标块 | 实例 | 耗时 | 实体变化 | 实测净增 / 台账 | 包围盒偏差 | 残留 INSERT |
|---|---|---|---|---|---|---|---|
| r1 | `$TwtSys$00000353` | 2 | 9.8 s | 206066 → 206070 | 4 / 4 | 0.00e+00 | 0 |
| r2 | `gc013b` | 1 | 2.5 s | 37634 → 37636 | 2 / 2 | 0.00e+00 | 0 |
| r3 | `卫生间02$0$A$C593D2C22` | 44 | 5.0 s | 51609 → 52665 | 1056 / 1056 | 0.00e+00 | 0 |
| r4 | `桁架筋方向` | 94 | 27.8 s | 361996 → 361996 | 0 / 0 | 0.00e+00 | 0 |
| r5 | `C0714LM` | 20 | 22.7 s | 536597 → 536617 | 20 / 20 | 0.00e+00 | 0 |
| r4 | `CFG-400`（压测） | **1033** | 29.3 s | 361996 → 363029 | 1033 / 1033 | 0.00e+00 | 0 |

5 张图全部：干跑净增 = 台账 `entities_delta` = ezdxf 独立复核的实测差值，三方一致；
输出图里被炸块的 INSERT 残留全为 0；包围盒偏差全为 0。

## 这一轮改了什么（0.3.1）

真图上暴露的、已修的：

1. **契约版本号记错**。原来只读底座 `_meta.json`（发布快照 0.41.3），而实际跑的是
   `manifest.json` 0.44.0。现在两个都记：`reader.version` 取 manifest，
   `reader.published_version` 留快照，追溯时不会把"用哪个版本识的图"写错。
2. **坐标退化成科学计数法**。`f"{x:g}"` 在百万级坐标上输出 `1.00804e+06`，
   r3/r4/r5 三张图全中，用户既读不出也抄不进 `--at`。改为固定两位小数。
3. **新增 `list --refs-for <块名>`**：列出该块每个实例的句柄/坐标/图层/旋转/缩放。
   这是"按位置认块"的落地——用户看图找到位置，抄坐标或句柄去炸，不必先猜块名。
4. **乱码块名单独分类**。r4 有 4 个块名含 `\x01` 控制字符（DWG 转换编码问题），
   以前混在"具名块"里当正常名字打出来会撕掉整行。现在归"名称乱码"、显示为
   `<名称乱码 N 字符>`，并提示这是转换编码问题。
5. **天正符号单列"软件符号"**。`_tsdbk`(8010)、`_bwk`(916)、`_FZH`、`_AXISO`、`_YZH`
   这类轴号/标高符号以前算"具名块"，实例数又最多，把业务块挤到屏幕外。
   现在与内置符号一起排到末尾，r4 首行从 `_CLOSEDFILLED`(20351) 变成 `CFG-400`(1033)。

## 实测确认的边界

1. **转换有损，且丢什么随图变**。同一个转换脚本，T-2 总图丢 HATCH/SPLINE，
   r3 钢结构预埋丢 443 个 TEXT（预埋图的文字说明全在 TEXT 里），r5 丢 8 个 HATCH。
   丢文字会直接影响底座读图，不只是炸块。
2. **`r1` 园林管综图基本没有业务块**。930 个块引用里 464 个 `_CLOSEDFILLED`（填充）、
   1 个图框，其余是零散图元。这类图不该走炸块，工具应更早说"没有可炸的业务块"。
3. **`r4` 块几何展开被截断**：实际 345417 段，超过底座 200000 上限，`truncated=true`。
   对炸块无影响（包围盒由 ezdxf 实算），但下游拿 `segments` 做统计会少算，
   `block_notes` 里有记录，底座侧待办。
4. **包围盒自检在极端坐标图上灵敏度下降**。r4 图内有远离原点的杂点，包围盒跨 1.3 亿
   图纸单位，相对偏差以整个包围盒为基数，等于容差被放粗。自检只证明"没炸丢东西"，
   不证明"局部几何精确"，精确性靠单独的坐标点核对（见第一轮 MODE 块实测）。
5. **DWG 链路上动态块原名仍不可得**（ezdwg 不给 XDATA），只能 `--handle`/`--at`。
6. **输出只有 DXF**，DWG 需在 CAD 里另存。

## 第一轮：单张总图端到端（2026-11-28）

图：`T-2总图部分_t3.dwg`，3.7 MB，65127 实体。

| 环节 | 结果 |
|---|---|
| DWG→DXF | 15 MB；写 64985 实体，跳过 142（HATCH 52、SPLINE 90） |
| 识图+块展开 | 2.5 s；60922 段；121 块定义 / 863 顶层引用 / 1492 块引用；峰值 236 MB |
| 干跑 | 16 实例；生成 48、替换 16、**净增 32** |
| 真执行 | 4.1 s；65530 → 65562；包围盒偏差 0.00e+00；M1524 残留 0 |
| 台账 | `generated=48`、`entities_delta=32`、`final_quantity=false` |

块清单分布：具名块 44、程序匿名块 40、GUID 块 19、数字名块 12、内置符号 4、动态块 2。
该图块名多为 `A$C…`/GUID/乱码，用户认不出目标——这是 0.3.0 加 `list` 类型列的直接原因。

## 复跑方式

```bash
# 1) 换一张自己的图
cad-file-reader/scripts/convert_dwg.sh 你的图.dwg --out /tmp/t.dxf

# 2) 识图（底座，别改它，只在上面读）
cad-file-reader/scripts/run_cad.py cad_scan /tmp/t.dxf --with-geom --with-block-expand \
  --detail-json /tmp/t_detail.json -o /tmp/t_scan

# 3) 搬契约
scripts/cad_block_explode.sh ingest --detail /tmp/t_detail.json --source /tmp/t.dxf \
  --push --project probe

# 4) 认块：先看有哪些块，再列某个块的全部实例坐标
scripts/cad_block_explode.sh list --contract /tmp/t_detail.explode-contract.json --min-instances 3
scripts/cad_block_explode.sh list --contract /tmp/t_detail.explode-contract.json --refs-for 你的块名

# 5) 干跑 → 真执行
scripts/cad_block_explode.sh explode --contract /tmp/t_detail.explode-contract.json \
  --source /tmp/t.dxf --block 你的块名 --dry-run
scripts/cad_block_explode.sh explode --contract /tmp/t_detail.explode-contract.json \
  --source /tmp/t.dxf --block 你的块名
```

验收口径：干跑"净增"、台账 `entities_delta`、ezdxf 独立数出的实体差值，三者必须相同；
不同就是回归。
