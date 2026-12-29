# Gerber / BOM-CPL / 钢网 / 拼板 规则与口径分册

本文件给出 `scripts/dfm_check.py` 各规则的触发条件、阈值依据与容易误判的场景。
数字案例摘自《硬件技能改进_四轮挖掘总纲_20261228》归纳的工程经验值；具体板厂能力以该厂最新工艺文件为准。

## 目录

- [§1 Gerber 与钻孔检查规则](#1-gerber-与钻孔检查规则)
- [§2 BOM 与 CPL 检查规则](#2-bom-与-cpl-检查规则)
- [§3 钢网开口：面积比 vs 覆盖率](#3-钢网开口面积比-vs-覆盖率)
- [§4 拼板与工艺边约束](#4-拼板与工艺边约束)

## §1 Gerber 与钻孔检查规则

| 规则 ID | 级别 | 触发条件 | 工程依据与处理 |
|---|---|---|---|
| `D-CU-MISSING` | ERROR | 未识别到 `.gtl/.gbl/.g1` 等线路层 | 导出设置漏选线路层 |
| `D-LAYER-MISMATCH` | ERROR | 铜层文件数 ≠ `--order-layers` | 下单层数与导出内层数不符，常见于负片内层未导出 |
| `D-OUTLINE-MISSING` | ERROR | 无 `.gko` 或文件名含 `outline`/`edge_cuts` 的层 | 板厂无法确定外形尺寸 |
| `D-GM13-GKO` | WARN | 同时存在 `.gko` outline 与 `.gm1/.gm` mechanical | 两套外形并存时板厂 DFM 可能取机械层当外形，板内元件被误判超出板框相交 |
| `D-DRILL-MISSING` | ERROR | 有铜层但无任何 NC Drill（`.drl/.xln/.nc` 或 M48 头） | Gerber 不含钻孔，必须单独导出 NC Drill |
| `D-PTH-NPTH-MIX` | WARN | 只有 1 个钻孔文件且文件名与头部都无 plated/npth 提示 | 金属化孔与非金属化孔混出会导致非镀孔被镀铜 |
| `D-GERBER-FMT-MIX` | ERROR | 不同 Gerber 的 `MO` 单位或 `FS` 整数/小数位不一致 | 例如 2:4 与 2:5 混用造成 10 倍尺寸差 |
| `D-ORIGIN-SHIFT` | ERROR | 孔与铜盘直接匹配率 <60%，补偿平移后 ≥85% 且平移量 >0.15 mm | Gerber 与 Drill 导出原点不一致（绝对零点 vs 辅助原点），DRC 查不出 |
| `D-SCALE-FMT` | ERROR | 直接匹配 <60%，按 0.1/10/25.4/1÷25.4 缩放后 ≥85% | 公英制选错或坐标格式位数选错 |
| `D-HOLE-PAD-MISMATCH` | WARN | 平移与缩放候选均 <85% | 可能孔盘非同批导出，也可能是安装孔/异形焊盘模型差异，须 CAM 叠图 |
| `D-IPC-MISSING` | WARN | 包内无 IPC-D-356A 网表 | Gerber 精度舍入后焊盘与过孔相切假连；IPC 比对可抓开短路 |

### 坐标匹配算法说明

- Gerber 解析 `%FSLAXijYkl` 的小数位 `j` 与 `%MOMM*%`/`%MOIN*%` 单位，把 `D03` 闪光指令的当前坐标换算成 mm。
- 钻孔解析 `METRIC/INCH` 格式行里的小数位数（如 `00.000` 取 3 位小数），支持显式小数与整数坐标。
- 最近邻搜索使用网格哈希索引（格子边长 `max(4*tol, 1mm)`，含中心格与邻域环，最大搜索半径约 40 格），
  补偿平移候选同时取「最近邻偏移中位数」与「孔集合最小 X/Y 减焊盘集合最小 X/Y」，取匹配率最高者。
- 平移补偿有极限：规则等间距阵列本身存在周期整数倍混叠，因此必须人工看非阵列器件与板框的相对位置。

### Gerber 导出后固定人工核对项（脚本列入 unverified）

1. 槽孔是否完整输出（含 Plated SlotHoles），尤其连接器定位槽。
2. 底层丝印 Mirror：Gerber 统一按从顶层往下看，底层文字在 Gerber 里应显示为镜像反字才是正常，正读反而错。
3. 内层层序、正片/负片标注，导出前是否已重铺铜（旧铺铜+新钻孔=铜皮断连或孤岛）。
4. 过孔开窗工艺：导出默认常把过孔设为开窗，工艺单写盖油（tented）却文件全开窗会爬锡连锡；
   有 POFV（盘中孔树脂塞孔+电镀填平）要求的孔位仍须明确阻焊；测试点必须独立焊盘，不复用过孔。
5. 导出 IPC-D-356A 与 Gerber 对拍；若 IPC 报开短路而目视 Gerber 正常，先查 IPC 导出层与异形焊盘定义一致性。

## §2 BOM 与 CPL 检查规则

| 规则 ID | 级别 | 触发条件 | 后果与处理 |
|---|---|---|---|
| `B-REF-COL` | ERROR | BOM 表头找不到 Designator/位号/RefDes | 补标准位号列名 |
| `B-REF-OVER200` | ERROR | 单个单元格内位号数 >200（逗号/分号/空格分隔） | 部分贴片系统导入截断，拆成每行 ≤200 |
| `B-REF-DUP` | ERROR | 同一精确位号在 BOM 出现多次 | 漏贴或重复计数，核对合并行 |
| `B-REF-CASE` | WARN | BOM 内部或 BOM↔CPL 有仅大小写不同的位号 | 大小写敏感系统拆成漏贴+多贴 |
| `B-PKG-EMPTY` | WARN | 位号对应封装字段为空 | 补封装防错料 |
| `C-MISSING-LAYER-ROT` | ERROR | CPL 缺 Layer 或 Rotation 列 | 无法分配正反面与贴装角度，必须补齐重导 |
| `C-REF-XY-MISSING` | ERROR | CPL 缺 Designator/X/Y | 补齐坐标列 |
| `C-UNIT-NOT-MM` | ERROR | X/Y 表头含 `mil`、`inch` | 换算成 mm 再发贴片厂 |
| `C-UNIT-SUSPECT` | WARN | ≥5 个坐标点全部绝对值 <1.0 | 疑似 inch 数值当 mm 发，板子缩成 1/25.4 |
| `C-XY-NAN` / `C-ROT-NAN` | ERROR | 坐标或角度不是数值 | 清理文本/单位后缀，填纯数值 |
| `C-LAYER-VALUE` | ERROR | Layer 不在 Top/Bottom/T/B/1/2/顶层/底层 等常见集合 | 统一层别命名 |
| `C-BOM-NOT-IN-CPL` | ERROR | BOM 位号（忽略大小写）不在 CPL | 漏贴疑点，或确认为 DNP 不贴装并在 BOM 标注 |
| `C-CPL-NOT-IN-BOM` | ERROR | CPL 位号不在 BOM | BOM 与 CPL 非同一版本导出或错贴 |

### 方向三约定与叠丝印法

- **三约定必须写进交付说明**：①原点（板左下绝对零点还是其他基准）；②视角（统一从板顶往下看，底层坐标是否已按镜像处理）；
  ③旋转角基准（逆时针为正还是顺时针、0° 时 1 脚朝哪）。
- 贴片机读的是**封装原点**，不是器件外形中心；改封装库或改原点设置后，旧 CPL 坐标不能直接沿用。
- 最低成本核对法：把 CPL 叠到丝印层——顶面位号可读且方向一致，切到底视图仍应正读。
  - 整体平移 → 原点定义不一致；
  - 左右对称翻转 → 镜像/视角弄反；
  - 全部固定差 90° 或 180° → 角度基准约定差。
- 旋转精度敏感性参考：0402 平均偏角约 3.2° 时 AOI 偏位超差比例可达 78%；0.4 mm pitch QFN 偏角 >0.8° 时虚焊率显著上升（经验统计口径，须首件 AOI 实测确认）。

## §3 钢网开口：面积比 vs 覆盖率

- IPC-7525 面积比：`Area Ratio = L*W / (2*(L+W)*t)`，`t` 为钢网厚度。阈值 0.66 是脱模经验下限，
  低于 0.66 时脱模不稳定、下锡量波动大；改善手段包括开口减量外扩/长宽比调整、减薄钢网或激光电抛光。
- 面积比达标 ≠ 细间距短路可控：密脚焊盘开口尺寸偏差 >10% 时短路风险大幅上升，须核对钢网厂加工公差（常见 ±0.008~0.01 mm）。
- 焊盘开口覆盖率：`coverage = aperture_total_area / pad_copper_area`。当设计师按机械/安规要求把焊盘铜盘外扩，
  但钢网文件沿用了旧开口（或钢网开口按固定值写死），锡膏量不会随铜盘增大，覆盖率下降。
- 本技能的判定：未指定新铜盘尺寸时只报告当前覆盖率；指定新旧铜盘且跌幅 >3 个百分点时报 `S-PAD-GROW-APERTURE-STALE`（ERROR），
  并给出 `restoredApertureAreaMm2 = target_coverage * new_pad_area`（默认 target 为原覆盖率）。
- 精确算例：铜盘 3.8 mm × 3.8 mm = 14.44 mm²；开口总面积 7.6176 mm² → 覆盖率 `7.6176 / 14.44 = 0.5275348…`（显示 52.75%）。
  新铜盘 4.2 × 4.2 = 17.64 mm² → 覆盖率 `7.6176 / 17.64 = 0.4318356…`（显示 43.18%）。
  恢复原覆盖率需要开口面积 `7.6176 / 14.44 * 17.64 = 9.305115…` mm²（取整 9.3051 mm²）。
  若钢网已按新铜盘面积占比重新分窗（如九宫格），总开口面积凑够仍须核对单个窗孔面积与桥宽。
- 开口来源必须取 `paste`（锡膏层）而非 `mask`（阻焊层）：阻焊开窗通常比铜盘大，拿阻焊层做钢网开口会外溢连锡；密脚焊盘开口通常还要内缩。

## §4 拼板与工艺边约束

| 参数键（JSON） | 规则 ID | 判定阈值与说明 |
|---|---|---|
| `railWidthMm` / `needRail` | `P-RAIL-WIDTH` / `P-RAIL-MISSING` | 需工艺边且宽 0<W<5 mm 报 WARN，=0 另报；无 5 mm 工艺边时板厂常自行加边且不通知客户，可能顶到结构件 |
| `vcutEdgeDistMm` | `P-VCUT-EDGE` | V-CUT 离板边 <0.4 mm 报 ERROR（切伤板边铜/基材） |
| `cncEdgeDistMm` | `P-CNC-EDGE` | CNC 锣边距板内铜/元件 <0.3 mm 报 ERROR |
| `innerSlotTraceDistMm` | `P-SLOT-TRACE` | 内槽离走线 <0.3 mm 报 WARN |
| `minGrooveMm` / `cutterDiaMm` | `P-GROOVE-CUTTER` | 非直角凹槽宽 < `max(0.8, cutterDiaMm)` 报 ERROR：铣刀直径最小按 0.8 mm 计，小于刀径物理上铣不出来 |
| `panelGapMm` | `P-PANEL-GAP` | 0<间距<0.8 mm 报 WARN：连接强度与拼板方式不明，须明确邮票孔桥宽与连接点数量 |
| `hasCastellated` + `vcutAtCastellated` | `P-VCUT-CASTELLATED` | 半孔（邮票孔/半镀孔）处安排 V-CUT 报 ERROR：分板破坏半孔镀层结构，须改铣板 |
| `boardLengthMm` + `railWidthOfMachineMm` + `railPosition` | `P-LONG-BOARD-TRACK-DROP` | 板长（如 480 mm）> 设备轨道参考宽（如 460 mm）且工艺边加在短边两端（`short_ends`）时报 ERROR：两端加边超宽导致贴片机轨道下沉/进板异常，应改加在长边方向 |

另外三项必须人工看拼板图（已写入 `unverified`）：

- L 形板/异形板 V-CUT 是否能贯穿到板外（停在板中间的 V-CUT 分板机切不开）。
- 四周突出器件（连接器外壳、天线、锁扣）是否互相阻挡或导致拼板重心失稳；金手指倒扣与工艺边方向。
- Mark 点（对角不对称防反）与定位孔是否齐全；超出板外的 USB/HDMI 外壳是否被工艺边挡住插不进去。
