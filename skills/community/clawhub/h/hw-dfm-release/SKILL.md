---
displayName: 制板贴片投产前检查
name: hw-dfm-release
version: 1.0.0
allowed-tools: Read, Bash, Glob, Grep
description: "Pre-release DFM checks for PCB fabrication and SMT: Gerber/Excellon origin shift and scale mismatch, copper layer count, outline conflicts, BOM/CPL reconciliation, stencil area ratio vs pad aperture coverage, and panelization constraints."
examples_en:
  - Check whether this Gerber package is ready to send to the fab
  - Check this BOM and placement coordinate file for missing or extra parts
  - I changed the pad from 3.8 to 4.2 mm without updating the stencil aperture
license: MIT-0
---



# 制板贴片投产前检查

DRC 过不等于能投产。行业实测里 672 个布局 97% 过 DRC 只有 31% 满足工程标准；封装改铜盘后
钢网开口没重算、钻孔与线路导出原点不同、BOM 与 CPL 版本不一致，EDA 的 DRC 都不会报。
本技能把这些「DRC 查不出、到了板厂或贴片线才炸」的项目变成可重复跑的离线脚本。

输出纪律：**只给分项疑点、证据数值、未核项和下一步动作，绝不输出「整板合格可直接投产」的笼统结论。**

## 快速开始

先跑离线自测（无需任何输入文件，退出码 0 表示脚本工作正常）：

```bash
python scripts/dfm_check.py --selftest
```

对包内自带的干净 Gerber 样例跑检查（返回 0，含未提供 IPC 网表的提示项）：

```bash
python scripts/dfm_check.py gerber examples/gerber_clean
```

对原点平移样例、问题 BOM/CPL、钢网改盘、拼板参数跑检查（检出 ERROR 时退出码为 1）：

```bash
python scripts/dfm_check.py gerber examples/gerber_shift
python scripts/dfm_check.py bom-cpl examples/bom_problem.csv --cpl examples/cpl_problem.csv
python scripts/dfm_check.py stencil --mode coverage --copper-w 3.8 --copper-h 3.8 --aperture-area 7.6176 --new-copper-w 4.2 --new-copper-h 4.2
python scripts/dfm_check.py panel examples/panel_problem.json
```

用户文件不在当前目录时，用用户给的真实路径替换上面的示例路径（`gerber` 支持目录或 zip）。
退出码约定：`0` 无阻断 ERROR；`1` 有阻断 ERROR（加 `--strict` 时 WARN 也返回 1）；`2` 用法或文件错误。
`--strict` 放在子命令前后都可以：`python scripts/dfm_check.py --strict gerber <目录>`。

## 按场景读哪节 / 哪个分册

| 你要做什么 | 直接命令或章节 | 分册细节 |
|---|---|---|
| 发 Gerber 压缩包给板厂前 | `gerber <目录或zip> --order-layers 4` | `references/gerber-bom-stencil-panel-rules.md` §1 |
| 给贴片厂 BOM 与坐标表 | `bom-cpl bom.csv --cpl cpl.csv` | 同上 §2 |
| 核算钢网脱模与改盘开口 | `stencil --mode area-ratio ...` 或 `--mode coverage ...` | 同上 §3 |
| 拼板、加工艺边、画 V-CUT | `panel spec.json` | 同上 §4 |
| 看懂「面积比」和「覆盖率」区别 | 见下「两个最容易混的指标」 | 同上 §3 |

## 四类检查覆盖什么

1. **Gerber / 钻孔（`gerber`）**
   - 钻孔孔位 vs 铜层闪光焊盘：直接匹配率低时自动试平移补偿与常见缩放（10 倍格式差、25.4 公英制差），
     平移补偿后匹配率 ≥85% 报 `D-ORIGIN-SHIFT`（给出物理偏移 dx/dy mm）；缩放对齐报 `D-SCALE-FMT`。
   - 铜层数与 `--order-layers` 对账、缺钻孔、缺板框层、`.gko` 与机械层 `.gm1` 并存（`D-GM13-GKO`）、
     不同 Gerber 之间单位/小数位格式混用、镀孔与非镀孔未区分提示、缺 IPC-D-356A 网表提示相切假连风险。
2. **BOM 与 CPL（`bom-cpl`）**
   - 单行位号 >200（板厂/贴片软件截断风险）、BOM 内重复位号、BOM 内部或 BOM↔CPL 仅大小写不同、封装为空。
   - CPL 缺 `Layer`/`Rotation` 列、表头含 `mil`/`inch` 非 mm 单位、坐标或角度非数值、Layer 取值非法、
     全部坐标 <1.0 疑似 inch 误标 mm；BOM 与 CPL 双向差集（BOM 有 CPL 无=漏贴疑点；CPL 有 BOM 无=多贴/版本错疑点）。
   - 支持 UTF-8（含 BOM）与 GBK 编码 CSV。
3. **钢网（`stencil`）**
   - `area-ratio`：`L*W / (2*(L+W)*t)` 对 IPC-7525 阈值 0.66；开口来源不是 `paste` 锡膏层时报 `S-FROM-MASK`。
   - `coverage`：开口总面积 ÷ 铜盘面积；铜盘扩大而开口不变导致覆盖率跌幅 >3 个百分点时报 ERROR，
     并反算恢复原覆盖率所需的开口总面积（结构化字段 `restoredApertureAreaMm2`）。
4. **拼板（`panel`）**
   - 工艺边 <5 mm（厂方常自行加边不通知）、V-CUT 离板边 <0.4 mm、CNC 锣边 <0.3 mm、内槽离走线 <0.3 mm、
     非直角凹槽 < 铣刀直径（最小 0.8 mm）、拼板间距 <0.8 mm 且连接不明、半孔处 V-CUT、
     长板（如 480 mm > 轨道宽 460 mm）把工艺边加在短边两端导致轨道下沉。

## 两个最容易混的指标

- **面积比（Area Ratio）** = 开口面积 ÷ 孔壁周长×厚度 = `L*W / (2*(L+W)*t)`，阈值 0.66，衡量**脱模**难易。
- **焊盘开口覆盖率** = 开口总面积 ÷ 铜盘面积，衡量锡膏量相对焊盘是否缩水。
- 实测案例：方形铜盘 3.8×3.8 mm，开口总面积 7.6176 mm²，覆盖率 `7.6176 / 14.44 = 52.75%`；
  铜盘改成 4.2×4.2 mm 而开口未改，覆盖率跌到 `7.6176 / 17.64 = 43.18%`（精确 43.1836%），
  要恢复原覆盖率需开口总面积约 **9.3051 mm²**（`7.6176 × (4.2/3.8)²`）。两个指标不可互相替代。

## 跑完脚本后 AI 必须继续做的人工核对提示

脚本输出里的 `unverified` 字段是**强制转述清单**，给用户汇报时逐条列出或明确归入「还需你确认」，不要静默吞掉：

- Gerber：槽孔是否完整导出；底层丝印是否误 Mirror（从顶往下看应呈反字）；内层正负片与导出前是否重铺铜；
  过孔默认开窗与工艺单盖油要求是否冲突（测试点须独立焊盘，勿复用过孔）；让板厂做 IPC 网表与 Gerber 开短路比对。
- BOM/CPL：方向三约定（原点、视角、旋转角基准）写进交付说明；贴片机读封装原点而非外形中心，改库后必须重导坐标；
  把 CPL 叠丝印核对（整体平移=原点差、左右对称=镜像差、固定 90/180°=角度基准差）；首件 AOI 核对极性。

## 常见问题

- **Q：脚本退出码 0 是不是就能直接发厂了？**
  A：不是。0 只代表没有触发脚本内建的阻断 ERROR，输出里仍有 `unverified` 未判定项；投产须设计负责人结合板厂工艺能力签核。
- **Q：为什么查不到走线宽/间距、阻抗和短路？**
  A：脚本只解析 RS-274X 的格式/单位/D03 闪光点与 Excellon 孔位，不做光栅化和网络追踪；线宽线距、阻抗与开短路用板厂 CAM 或 `hw-pcb-review` 清单配合核查。
- **Q：坐标全是负值或钻孔匹配率 0 但手动看过位置是对的？**
  A：先查两边原点定义（绝对原点 vs 封装/辅助原点）与单位格式；小批量局部焊盘模型（如异形开窗）会拉低 D03 匹配率，此时按 `unverified` 在 CAM 叠图确认。
- **Q：能不能把钢网生成也交给它？**
  A：不能，它只做面积算术和来源层核对，不生成 Gerber 文件；改开口图形（阶梯/九宫格）须由工艺或原厂确认。

## Gotchas（踩坑实录）

- **坑：规则焊盘阵列把原点偏移吸成半个间距。** 5 mm 间距阵列偏 7.5 mm 时，最近邻偏移中位数会算成 ±2.5 mm（半周期混叠）。
  **绕法**：脚本同时试「包围盒左下角差」候选补偿并择优，但仍建议在 CAM 里核对非阵列器件（接插件）孔位。
- **坑：201 个位号写成不带引号的逗号串。** 那不是「单元格内 201 个位号」，而是 CSV 的 201 列，第 1 列只有 `Q0`。
  **绕法**：单元格内多位号用双引号包住（或空格分隔），测试里已验证带引号写法触发 `B-REF-OVER200`。
- **坑：CPL 列名写 `X (mil)` 导致坐标列识别不到。** 早期模糊匹配漏掉单字母列名带单位后缀的写法。
  **绕法**：已补 `x(mm/mil/inch)` 表头识别；导出 CPL 统一选 mm 单位。
- **坑：把 `.gm1` 一律当机械层。** KiCad 导出的 Edge_Cuts 有时会命名成 `Edge_Cuts.gm1`。
  **绕法**：文件名含 `edge_cuts`/`outline` 优先判为板框层；若另有独立 `.gko` 同时存在仍会报 `D-GM13-GKO` 双外形提示。

### 参数化自定义工艺规则包（rulepack_engine.py，承接 12 大类模板范式）

总纲提到的德业「12 大类 600 余条、规则编辑器 5 分钟 1 条」为 `[自述]` 统计，原文未公开 12 类名称与专有阈值，**本技能不编造其专有规则数字**，而是提供可承载任意大类数（默认 12 类）的参数化规则包模板、单条规则增改、严格出处校验与实测指标离线求值：

- `template --categories 12 [--out <json>]`：生成 N 个自定义大类的参数化模板（空大类槽位待用户改类名并填入自有规则；`--out` 自动 A1 写后回读）。
- `add-rule --pack <json> --category <cat-id> --rule-json '<json或@文件>' [--replace] [--out <json>]`：单条规则增改（重复 id 未显式 `--replace` 拒绝；不静默新建未声明大类；写后回读）。
- `validate --pack <json>`：强制每条规则具备数值 `threshold`（或 `min/max`）+ `unit` + `source`（拒绝 `待填` 等未填写占位词与布尔阈值），跨大类重复规则 id 报错。
- `eval --pack <json> --measurements <json> [--strict] [--out <json>]`：按 A7 形态 `{value, unit}` 实测指标求值——单位不一致报 `RP-UNIT-MISMATCH`（不自动换算），缺指标/裸数字/空大类一律进 `unverified` 且 `passedAllRules=false`（状态 `CONDITIONAL_UNVERIFIED`），有 ERROR 违规退出码 1、有 WARN 仅 `--strict` 时退出码 1。默认无 `--out` 时 `riskLabel=Read-Only / Headless`。

```bash
python scripts/rulepack_engine.py validate --pack examples/rulepack_12cat_template.json
python scripts/rulepack_engine.py validate --pack examples/rulepack_demo_pack.json
python scripts/rulepack_engine.py eval --pack examples/rulepack_demo_pack.json --measurements examples/rulepack_demo_measurements.json
```

## 输入数值契约（2026-12-29 增补，未升版本）

四个 CLI 脚本统一拒收非有限数值，退出码 **2**、错误带 `[E_NONFINITE_INPUT]`，不吐 Traceback：

| 脚本 | 拦在哪 |
|:--|:--|
| `dfm_check.py panel` | 拼板参数 JSON 裸 `NaN`/`Infinity`/`1e999` |
| `dfm_check.py stencil` 等 | CLI 数值参数（`--pad-l=nan`、`--origin-tol-mm=inf` 等） |
| `ipc356_check.py nets` | 期望引脚网络 JSON |
| `impedance_readme.py` | 阻抗参数 JSON |
| `rulepack_engine.py` | 规则包 / 单条规则 / 实测指标 JSON（错误走 stderr） |

输出统一 `allow_nan=False`；结果里出现非有限数值时改吐 `E_NONFINITE_RESULT`，不写非标准 JSON。
回归：`tests/test_nonfinite_guard_20261229.py`。

## 能力边界

- **明确不做**：不做 Gerber 光栅化成图、铺铜重建与完整开短路 CAM 签核，不替代板厂工艺能力审核；不做高速/射频/阻抗/热场数值仿真，不替代设计负责人投产签字；替代 CAM 软件做光栅化成图或正式开短路电测签核；做叠层阻抗场求解或输出实际阻抗线宽；不内置德业等企业未公开的 12 大类 600 余条专有规则阈值（rulepack_engine.py 只提供参数化模板与自定义规则引擎）。
- **已知限制**：解析器为轻量文本事实提取（闪光点、钻孔坐标、文件 bbox、表头与数值），输入缺失或格式非标准时相关项标 UNVERIFIED；工艺参数未随附时不使用默认工艺能力替代确认，需补板厂工艺文件复核；IPC-D-356A 默认坐标尺度在未显式传 --units 且文件无明确 P UNITS 时按 INCH 4 位小数假设并列入 unverified；异形焊盘测试点偏离 D03 中心只报 WARN 疑点；阻抗 Readme 只核四件套资料齐整与 coupon 距离，不计算叠层阻抗线宽；rulepack_engine.py 只按用户声明的数值阈值与单位精确比较，不做单位换算，空大类或缺失实测指标一律列 unverified 且 passedAllRules=false。
- **证据强度**：脚本与规则判据经本地 pytest 测试 [实测]（含钢网恢复开口 9.3051 mm² 等精确核算）；IPC-7525 等规则口径为公开标准整理 [基线]，未经第三方审核，不宣称已审核；新增 IPC-D-356A/阻抗工具共 5 项测试 [实测]；综合证据含本地实测 [实测] 与总纲/原厂文档整理 [基线]（官方核验条目已附页码与 PDF sha256），除原厂文档外未经第三方审核，不宣称已审核；rulepack_engine.py 新增 5 项 pytest 与 3 组核心判据变异红绿验证 [实测]。

## 深化扩展（2026-12-29 源码增补，未升版本）：IPC-D-356A 比对与阻抗四件套 Readme

- **`scripts/ipc356_check.py`**（纯标准库离线）：
  - `nets`：解析 IPC-D-356A 80 列测试记录（317/327 等，支持 `P NNAME` 长网名映射），与期望引脚网络 JSON 比对引脚网络归属不一致（`IPC-PIN-NET-MISMATCH` ERROR）及不同网络测试点异常近距（WARN 候选），未显式给 `--units` 时在 `unitScaleStatus`/`unverified` 明示单位尺度需确认。
  - `gerber`：复用 `gerber_probe` 提取铜层 D03 闪光点，核对每个 IPC 测试点是否落在闪光点容差邻域内（`IPC-POINT-OFF-GERBER-FLASH` WARN）——用于抓测试点越界/原点或尺度不一致，只报 IPC 与 Gerber 不一致疑点，不断言哪方错。

在本技能目录执行的复核命令（均读随包示例返回 0）：

```bash
python scripts/ipc356_check.py nets --ipc examples/ipc_sample_clean.d356 --pins examples/ipc_pins_clean.json --units MM --dec-places 4
python scripts/ipc356_check.py gerber --ipc examples/ipc_sample_clean.d356 --gerber examples/ipc_gerber_clean --units MM --dec-places 4
python scripts/impedance_readme.py --spec examples/impedance_clean.json
```

- **`scripts/impedance_readme.py`**：核对总纲 A11 阻抗四件套（Dk 实测值+TDS 编号、PP 公差下限 `nominal-tolerance`、蚀刻后目标铜厚 `etchedTargetMm`、IPC-TM-650 2.5.5.7 coupon 且距板边 ≥15 mm）并生成四行 Readme；可选 `--out` 写出并自动回读 4 行。默认不带 `--out` 时风险标签为 `Read-Only / Headless`。

