---
displayName: 仿真结果四级验收自检
name: hw-sim-sanity
version: 1.0.0
allowed-tools: Read, Bash, Glob, Grep
description: "Four-level acceptance self-check for simulation waveform CSVs and solver metadata: convergence/dropped signals, strict NaN rejection instead of drop-and-average, measured frequency vs expected, transmission line delay magnitude check, LDO input-output differential check, and measurement-window limits."
examples_en:
  - My SPI simulation report says 20MHz works - check the exported waveform period
  - Simulation reports PASS but mentions NaN on some ports and LDO dropout - verify if it is a false pass
  - Is 296122 ns propagation delay for a 50 mm trace reasonable
license: MIT-0
---



# 仿真结果四级验收自检

仿真报告里的「PASS」可能是假的，而且**过测试套件也拦不住**。总纲里记录过一组真实教训：
SPI 标称 5/10/20/40 MHz 四档切换，仿真全都显示正常，结果网表里的 PULSE 源周期**全是 520 ns**（实际只有 1.923 MHz）——
标称值改了，激励源参数根本没跟着改；50 mm 走线传播延迟被算出 **296122.79 ns**（正常物理值约 0.3 ns，差了约一百万倍）；
未激励端口输出 NaN 被参与平均后照样判成功；LDO 输入跌到 **1.816 V** 输出却还有 **3.23 V**（模型被建成理想电压源）。

这些问题不是电路设计错，而是**仿真模型和测试脚本自己错了**。本技能不替你跑仿真，而是对你导出的波形 CSV 和求解器状态做独立四级验收。

## 快速开始

先跑离线自测（退出码 0 表示自检器工作正常）：

```bash
python scripts/sim_sanity.py --selftest
```

对包内干净波形样例跑完整四级验收（返回 0）：

```bash
python scripts/sim_sanity.py check --csv examples/wave_clean.csv --config examples/config_clean.json
```

对包含四类总纲典型故障的波形样例跑验收（预期退出码 1，JSON 中列出所有命中的 ERROR）：

```bash
python scripts/sim_sanity.py check --csv examples/wave_faults.csv --config examples/config_fault.json
```

用户文件请替换 `--csv` 与 `--config` 为实际路径。退出码纪律（P0-1）：默认 `0` = 无阻断 ERROR（**不代表全过**），`1` = 有阻断 ERROR，`2` = 文件或参数错误。

- **禁止只看退出码 0 或 `verdict` 字样就宣称验收通过**：未给 `--config` 时只做 L2 完整性检查，L1/L3/L4 处于未覆盖状态（`unverifiedItems>0`、`verdict=unverified_or_warn`）；有 WARN 时默认退出码也是 0。必须读 JSON 里的 `summary.unverifiedItems`、`summary.warnings`、`fourLevelStatus` 与 `limitations`。
- **CI / 门禁场景必须加 `--strict`**：开启后 ERROR、WARN 或 `unverifiedItems>0` 任一成立即返回退出码 `1`，INFO 与显式列明的已覆盖 PASS 不阻断。

## 四级验收链（L1 → L4）

| 级别 | 核查什么 | 关键规则与原则 |
|---|---|---|
| **L1 求解器与覆盖状态** | `solver.exit_code`、`solver.converged`、被剔除的 `dropped_signals`、配置要求判定但缺失/被剔除的信号 | 未提供 solver 元信息不默认收敛（进 `unverified`）；`exit_code!=0` 或 `converged=false` 报 `SIM-SOLVER-FAIL`；要求判定的信号缺失或被剔除报 `SIM-REQUIRED-SIGNAL-MISSING`，**被剔除项单列在 `excludedFromVerdict`，绝不在删掉坏点之后判成功** |
| **L2 数据完整性** | NaN / Inf / 空单元格、时间戳非严格递增 | 只要任何列出现非有限值就报 `SIM-NAN-OR-INF` ERROR；若该列还是限值判定对象，`limitChecks` 记 `BLOCKED_BY_NAN` 而不是剔除 NaN 求均值。`nanPolicy` 固定为 `reject_not_drop_and_average` |
| **L3 物理量与激励核对** | 上升沿实测周期 vs 期望频率；走线传播延迟 vs `c/√er_eff`；LDO 配对样本的 `Vout - Vin` | 分别报 `SIM-FREQ-MISMATCH`、`SIM-DELAY-ORDER-OF-MAG`、`SIM-LDO-IDEAL-SOURCE`（下面三节详述） |
| **L4 工程判据窗口** | `limits` 指定的 `window_s` 窗口内信号最小/最大值是否落在 `[min, max]` | 窗口内 0 个样本记 `UNVERIFIED_NO_SAMPLES_IN_WINDOW` 进 `unverified`（不判过）；超界报 `SIM-LIMIT-FAIL` |

## L3 三项物理核对的判据口径

### 1. 激励频率/周期核对（`signals`）

配置例：`"signals": {"sclk": {"expect_freq_hz": 20000000, "freq_tolerance_rel": 0.05, "threshold": 1.65, "min_edges": 3}}`。
- `threshold` 不填时自动取窗口内信号最小/最大值的中间值；采用**线性插值求穿越阈值的时刻**减小采样步长带来的周期测量误差。
- 取相邻上升沿间隔的中位数 `T_med`，算 `f_meas = 1 / T_med`，相对误差 `|f_meas - f_exp| / f_exp > tol` 判 `SIM-FREQ-MISMATCH`。
- 输出 `measuredPeriodNs` 与 `expectedPeriodNs` 对照——一眼看出「标称 20 MHz（期望 50 ns）实际全是 520 ns」。
- 信号恒为一条平线（未翻转）：不判频率合格，标 `CONSTANT_SIGNAL` 并进 `unverified`（未激励端口嫌疑）；上升沿数不足 `min_edges`（默认 3）也如实报未判定。

### 2. 走线传播延迟量级核对（`propagation`）

- 配置字段统一用 **`measured_delay_ns`（纳秒）** 和 **`length_mm`（毫米）**，字段名自带单位，防止把 ps 数值填进 ns 字段。
- 物理预期：速度 `v = c / sqrt(er_eff)`（`c = 299792458 m/s`），`er_eff_range` 默认 `[3.0, 4.5]`（FR-4 常见有效介电常数区间，严格项目按叠层仿真填入更精确区间）。
  - 延迟下限 `t_min` 对应 `er_min`（速度最快），上限 `t_max` 对应 `er_max`（速度最慢）。
  - 50 mm 走线的理论延迟区间是 **[0.2887, 0.3537] ns**（约 0.29~0.35 ns，或说约 170 ps/inch 量级）。
  - 为避免带载电容与测试点差异造成误报，判定允许带宽 `allowedBandNs` 在理论区间外再放宽 `band_factor`（默认 1.5 倍，即可配置 `[t_min/1.5, t_max*1.5]`）。
- `296122.79 ns` 比物理中值（约 0.321 ns）大约 **92 万倍**，稳稳触发 `SIM-DELAY-ORDER-OF-MAG` 并提示 `ps/ns/us 单位换算错误或模型延迟参数单位填错`。
  详细公式与换算见 `references/sim-four-level-acceptance.md`。

### 3. LDO 理想源建模核对（`ldos`）

- 配置 `"ldos": [{"name": "u1", "vin_signal": "ldo_vin", "vout_signal": "ldo_vout", "min_drop_v": 0.1}]`。
- 对每个采样点计算配对差 `Vout - Vin`（同一行配对，避免时序错位误判），取窗口内**中位差 `medianDropVoutMinusVin`**。
- 正常 LDO 是降压器，`Vout - Vin` 应小于等于 `-min_drop_v`（`min_drop_v` 默认 0，通常设 0.1~0.2 V 按器件 dropout 规格给）。
- 当输入掉到 1.816 V 输出仍有 3.23 V 时，`Vout - Vin ≈ +1.4 V > -0.1 V` → 报 `SIM-LDO-IDEAL-SOURCE`。
  注意：这个规则**只用于你明确声明为 LDO（低压差线性稳压器）的器件**；升降压（buck-boost）或电荷泵控制器输出本来可以高于输入，不要乱套这条。

## 配置 JSON 完整样例与分册

包内 `examples/config_clean.json` 是完整可跑的配置模板；字段详解、时间窗口写法、NaN 边界与测试方法见 `references/sim-four-level-acceptance.md`。

不给 `--config` 直接跑 `check --csv xxx.csv` 也可以：此时只执行 L2 数据完整性检查（NaN/时间单调性），并在 `unverified` 中明确声明未配置电性能判据，不会给出「电性能已验收」的错觉。

## 常见问题

- **Q：跑完 `errors = 0` 我能直接画板投板了吗？**
  A：不能。`limitations` 第一句永远是「仿真达标不等于实测达标」。且还要看 `unverified`：没提供 solver 收敛标志、某些信号恒平未翻转、某窗口没样本都会在里面。
- **Q：为什么有点 NaN 就把整个仿真判 ERROR？现实中仿真器最后 1ps 才溢出一点要不要这么严？**
  A：验收纪律就是「禁止兜底/禁止剔除坏点后判成功」。如果你确认某个未连接测试探针列（如预留未用测试口）长期是 NaN 且与电路无关，正确做法是从导出波形清单里去掉那一列（并在 `unverified` 记录该端口未验证），而不是让工具悄悄把 NaN 当 0 或平均掉。
- **Q：SPI 时钟本身有扩频抖动（SSC）或展频调制，周期会微小变化，5% 容差会不会误报？**
  A：展频幅度通常在 ±0.5% 以内，5% 容差不会误报；如果你的时钟做了大比例跳频/展频，用 `freq_tolerance_rel` 调大容差或拉长测量 `window_s` 让中位周期更稳定。
- **Q：支持直接读 SPICE 的 `.raw` 二进制文件或 `.lis` 文件吗？**
  A：不支持直接读二进制 `.raw`，请让仿真器导出 CSV 格式波形（大多数 SPICE 支持导出 CSV/txt 制表符数据，可先用文本工具把分隔符统一成英文逗号）。

## Gotchas（踩坑实录）

- **坑：推导传播延迟上下限时把 `er_min` 和 `er_max` 的下标配反了。** `er` 越大速度越慢、延迟越长；配反后算出的 `t_min > t_max` 区间倒置，连正确值也会判错。
  **绕法**：自测里用精确公式断言 50 mm 延迟下限在 `0.28~0.30 ns`、比值超 80 万，且测试验证正常 `0.32 ns` 落在带宽内不误报。
- **坑：拿整窗平均 `Vout - Vin` 或先各自平均再相减掩盖瞬态异常，或时间戳倒退导致沿间隔出现 0/负数。**
  **绕法**：脚本先卡时间戳严格递增（`SIM-TIME-NOT-MONOTONIC`），再对逐点配对差取中位数；非单调样本直接阻断 L2。
- **坑：求平均前悄悄把 `NaN` 行删掉。** 这正是总纲里「未激励端口 NaN 参与平均仍判成功」的翻版。
  **绕法**：`read_wave_csv` 把解析失败的单元格统一转成 NaN，`nanPolicy` 硬编码为 `reject_not_drop_and_average`，限值检查遇到窗口含 NaN 直接返回 `BLOCKED_BY_NAN`。

## 能力边界

- **明确不做**：不运行 SPICE 或其他仿真器求解电路，只检查仿真输出的 CSV 波形与运行元信息；不做精确 SI/PI 电磁场建模，不把仿真达标当作实物实测放行依据；直接解析 Gerber 内层铜皮多边形来自动生成内层连接事实；把所有跨内层未连接过孔一概判为开路。
- **已知限制**：只能发现配置/数据层面可观测的异常（未收敛、NaN、周期偏离、延迟量级、压差配对等），不能证明电路拓扑正确；L3 激励核对依赖配置中给出期望频率或周期参数；via_inner_check.py 消费调用方给出的 connectedInnerLayers 与 innerEvidenceSource 事实字段，若上游事实提取错误本工具无法独立识别；期望内层未给 innerEvidenceSource 时列入 unverified 而非判 ERROR。
- **证据强度**：L1–L4 判据与 FR-4 50mm 传播延迟区间 0.2887–0.3537 ns 经本地测试 [实测]；未做第三方交叉审核，不宣称已审核；过孔内层接入期望核对与非功能焊盘移除零误判回归共 5 项新增测试 [实测]；除原厂文档外未经第三方审核，不宣称已审核。

## 深化扩展（2026-12-29 源码增补，未升版本）：过孔内层接入专项核查

`scripts/via_inner_check.py` 针对总纲 E2「28/28 测试全过却漏判过孔内层接入、补规则后两版板 10/14 误判断开」两类失效共同设计：

- 输入 JSON 给 `stackup`（有序层名与 `net`）与 `vias`（每项含 `startLayer`/`endLayer`、显式声明的期望接入层 `expectedInnerLayers`、由独立几何/网表证据读出的 `connectedInnerLayers` 与证据来源 `innerEvidenceSource`）。
- **抓真问题**：期望接入层不在孔桶跨度内报 `VIA-EXPECTED-OUTSIDE-BARREL-SPAN` ERROR；在跨度内但未连接报 `VIA-INNER-INTENDED-CONNECTION-MISSING` ERROR；已连接内层 `net` 与过孔 `net` 冲突报 `VIA-INNER-NET-MISMATCH` / `VIA-UNEXPECTED-NET-CONNECTION` ERROR。
- **不误判正常跨层不连**：不在 `expectedInnerLayers` 的内层即使跨层未连（非功能内层焊盘移除 NFP 是正常设计）也**不报开路、不报 WARN**；只有「未声明期望却报告已连接」给 `VIA-EXTRA-INNER-CONNECTION` WARN 供人工确认。
- **证据纪律**：未给 `innerEvidenceSource` 的过孔列入 `unverified`（A5 无来源不宣称已验证）；`--out` 写出后 A1 回读核对。

在本技能目录执行的复核命令（返回 0）：

```bash
python scripts/via_inner_check.py --spec examples/vias_inner_clean.json
python scripts/via_inner_check.py --selftest
```

