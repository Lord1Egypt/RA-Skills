# 仿真四级验收配置规范、物理公式与判读分册

## 目录

- [§1 配置 JSON 完整字段说明](#1-配置-json-完整字段说明)
- [§2 传播延迟物理公式与数值表](#2-传播延迟物理公式与数值表)
- [§3 NaN / 被剔除信号 / 未激励端口的处理哲学](#3-nan--被剔除信号--未激励端口的处理哲学)
- [§4 规则 ID 汇总与退出码](#4-规则-id-汇总与退出码)

## §1 配置 JSON 完整字段说明

```json
{
  "time_column": "time",
  "window_s": [1e-6, 10e-6],
  "solver": {
    "exit_code": 0,
    "converged": true,
    "dropped_signals": []
  },
  "signals": {
    "sclk": {
      "expect_freq_hz": 20000000,
      "freq_tolerance_rel": 0.05,
      "threshold": 1.65,
      "min_edges": 3,
      "window_s": [2e-6, 8e-6]
    }
  },
  "propagation": [
    {"name": "clk_trace", "length_mm": 50, "measured_delay_ns": 0.32, "er_eff_range": [3.0, 4.5], "band_factor": 1.5}
  ],
  "ldos": [
    {"name": "u1", "vin_signal": "vin", "vout_signal": "vout", "min_drop_v": 0.1, "window_s": [1e-6, 10e-6]}
  ],
  "limits": [
    {"signal": "vout", "min": 3.2, "max": 3.4, "window_s": [2e-6, 10e-6]}
  ]
}
```

字段规则：

| 字段 | 必填 | 说明 |
|---|---|---|
| `time_column` | 否 | 时间列名，默认依次找 `time`、`t`、CSV 第一列；值按秒（SI 秒）解释 |
| `window_s` | 否 | 全局时间窗口 `[t_start, t_end]`（单位秒），包含边界；未填则用全部样本 |
| `solver` | 强烈建议 | `exit_code`（默认 0）、`converged`（布尔；未写为 `None` 时记入 unverified）、`dropped_signals`（被剔除/未覆盖信号名数组） |
| `signals` | 否 | 字典：`信号列名 -> {expect_freq_hz, freq_tolerance_rel(默认0.05), threshold, min_edges(默认3), window_s}` |
| `propagation` | 否 | 数组：`length_mm`（>0）、`measured_delay_ns`（>=0，必须换算成 ns 再填）、`er_eff_range`（默认 `[3.0, 4.5]`）、`band_factor`（默认 1.5） |
| `ldos` | 否 | 数组：`vin_signal`、`vout_signal`（列名）、`min_drop_v`（要求最小降压幅度，默认 0.0）、`window_s` |
| `limits` | 否 | 数组：`signal`（列名）、`min`、`max`（至少给一个才有约束意义）、`window_s` |

### 各项时间窗口优先级

每个子项（`signals[name].window_s`、`ldos[i].window_s`、`limits[i].window_s`）若显式给了自己的 `window_s`，用自己的；否则继承顶层 `window_s`；两者都没有则用全时段。
限值检查建议把启动上电瞬态排除在窗口外（例如稳态从 10 µs 起算），避免把正常上电斜坡误判为超差。

## §2 传播延迟物理公式与数值表

公式：

- 光速 `c = 299792458 m/s`（定义精确值）。
- 传输线相速度 `v_p = c / sqrt(er_eff)`（忽略色散与损耗的一阶准静态模型；微带线 `er_eff` 略小于介质本身的 `er`，带状线 `er_eff ≈ er`）。
- 延迟 `t_pd = L / v_p = L * sqrt(er_eff) / c`。
  对长度 `L (mm)`：`t_pd (ns) = (L / 1000) * sqrt(er_eff) / 299792458 * 1e9`。

以 FR-4 常见有效介电常数 `er_eff ∈ [3.0, 4.5]` 为例：

| 走线长度 (mm) | 延迟下限 t_min（er_eff=3.0，速度最快） | 延迟上限 t_max（er_eff=4.5，速度最慢） | 默认允许带宽 ±1.5 因子 [t_min/1.5, t_max×1.5] |
|---|---|---|---|
| 10 mm | 0.0578 ns | 0.0707 ns | [0.0385, 0.1061] ns |
| 50 mm | 0.2887 ns | 0.3537 ns | [0.1925, 0.5305] ns |
| 100 mm | 0.5775 ns | 0.7074 ns | [0.3850, 1.0611] ns |

对照总纲故障案例：

- 实测/计算输出 `296122.79 ns`（约 0.296 ms），物理中值约 `0.321 ns`，比值 `296122.79 / 0.321 ≈ 922,540`（接近一百万倍，与总纲「差 100 万倍」吻合）。
- 常见根因不是简单的数字手滑，而是模型层把传播速度常数单位写错（例如把 m/s 与 mm/ps 混用、或把光在真空速度 `3e8` 直接当成 `3e8 mm/s`），
  因此检查输出同时给出比值与「ps/ns/us 单位换算或模型延迟参数单位填错」提示。
- 本检查是**量级 sanity check**：真正精确的时序 SI 仿真需考虑叠层阻抗、损耗、趋肤效应、过孔 stub 与负载端接；`band_factor` 调到 2.0~3.0 也不妨碍拦截数量级错误。

## §3 NaN / 被剔除信号 / 未激励端口的处理哲学

这条链路的工程思想来自「写后回读与禁止兜底」规则在仿真领域的映射：工具最危险的假阳性，就是为了让你看到一个绿色 PASS 而悄悄把坏数据洗掉。

1. **禁止 drop-and-average**：
   未激励端口在 SPICE 中常输出浮空不定值或 NaN，或在导出矩阵运算中产生 NaN。如果把 NaN 剔除后算 `mean()`，得到的数依然可能落在限值里——于是报告说 PASS。
   本工具的规则是：**CSV 里任何列出现任何非有限值（NaN/±Inf/非数字文本/缺失列尾），立即生成 L2 `SIM-NAN-OR-INF` ERROR**。
   对 `limits` 中单独指向某信号的检查，只要该信号在窗口内有非有限样本，`limitChecks` 结果固定为 `"BLOCKED_BY_NAN"`，绝不算均值。
2. **被剔除信号（dropped_signals）必须见光**：
   有些自动化仿真脚本在捕获到某个探针报错后，会自动把这个信号从输出表删掉再跑指标汇总——这就是「27 项测了 27 项，删掉 3 项失败项后报 24/24 全过」的同型错误。
   本工具要求：只要配置（`signals`/`limits`/`ldos`）里引用了某信号，而该信号不在 CSV 列里**或者**被列进了 `solver.dropped_signals`，就报 `SIM-REQUIRED-SIGNAL-MISSING`。
   未被任何判据引用的被剔除信号也会原样展示在顶层 `excludedFromVerdict` 字段，供审阅者判断覆盖损失。
3. **恒定平线信号 = 未激励嫌疑**：
   被检查的时钟信号如果整个窗口内最大值减最小值 `< 1e-9`，脚本不编造一个频率，而是标 `CONSTANT_SIGNAL` 并写进 `unverified`：「未形成有效翻转（未激励端口嫌疑），周期未判定」。
   这能抓到「使能信号忘了拉高导致整条 SPI 时钟静止，测试脚本却只看电平幅度在 0~3.3V 范围内判 PASS」的问题。

## §4 规则 ID 汇总与退出码

| 规则 ID | 级别 | 子级 | 含义 |
|---|---|---|---|
| `SIM-SOLVER-FAIL` | ERROR | L1 | 求解器退出码非 0 或 converged=false |
| `SIM-REQUIRED-SIGNAL-MISSING` | ERROR | L1 | 被配置引用的信号缺失或已被求解器剔除 |
| `SIM-NAN-OR-INF` | ERROR | L2 | 任意列存在 NaN/Inf/非数值单元格 |
| `SIM-TIME-NOT-MONOTONIC` | ERROR | L2 | 时间列非严格递增（重复步或倒退） |
| `SIM-FREQ-MISMATCH` | ERROR | L3 | 实测中位周期/频率超出期望频率容差（抓 520 ns 固定周期） |
| `SIM-DELAY-ORDER-OF-MAG` | ERROR | L3 | 走线延迟超出物理允许带宽（抓 296122.79 ns 单位量级错） |
| `SIM-LDO-IDEAL-SOURCE` | ERROR | L3 | LDO 中位 `Vout - Vin > -min_drop_v`（抓输入 1.816V 输出 3.23V 理想源） |
| `SIM-LIMIT-FAIL` | ERROR | L4 | 稳态窗口内实测 min/max 超配置限值 |

CLI 退出码（`python scripts/sim_sanity.py check ...`）：

- 0：`summary.errors == 0`（仍应人工查看 `unverified` 与 `excludedFromVerdict`）。
- 1：`summary.errors > 0`（至少一项阻断 ERROR）。
- 2：文件不存在、JSON 语法错误、CSV 格式非法或参数越界（如 `length_mm <= 0`）。

### 工作流建议

把本工具接进仿真后处理脚本的最后一步（在解析仿真器退出码之后、发「仿真通过」汇报之前）：

1. 仿真脚本导出波形 CSV，并写出 `solver_meta.json`（记录仿真器真实返回码与日志中是否出现 `failed to converge`）。
2. 把测试脚本声称的期望频率、限值、走线长度填进验收 config，**不要直接复用激励生成器里的同一变量值**——配置独立生成正是为了防止「激励脚本自己错了，期望表也跟着错」（例如 5/10/20/40 MHz 标称字符串是手写的，PULSE 参数是另一个常量 520 ns）。
3. 本工具返回退出码 1 或 `unverified` 非空时，汇报必须如实列出失败项与未判定项，禁止改写为「基本通过」。
