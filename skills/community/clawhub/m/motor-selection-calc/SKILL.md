---
displayName: 电机本体选型计算
name: motor-selection-calc
description: Six-step motor sizing calculator from load torque, speed and inertia to rated power and model range, with authoritative formula sources.
version: 1.0.2
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
examples_en:
- "Electrical frequency for 7 pole pairs at 3000rpm"
- "Convert 1500KV to Kt"
- "Is this inertia ratio acceptable?"
---



# 电机本体选型计算

补的是选型六步**只有知识清单、无计算工具**的缺口。公式全部联网实取权威出处，不用拍脑袋值。

## 30 秒上手

```bash
# 电气频率：7 对极 3000rpm → 350Hz（TI SLLU335 Eq.1）

python scripts/selection.py --calc elec-freq --rpm 3000 --pole-pairs 7

# KV→Kt：1500KV → 0.0063662 Nm/A
python scripts/selection.py --calc kt-ke --kv 1500

# 手测反电动势：峰峰值 E_PH=1000mV、周期 1ms → Ke=0.577350 mV/Hz
python scripts/selection.py --calc bemf-measure --e-ph-mv 1000 --t-e 0.001

# 惯量反射：J_L=0.01, 减速比 5, J_M=0.001 → J_ref=0.0004, ratio=0.4
python scripts/selection.py --calc inertia --j-load 0.01 --j-motor 0.001 --gear-ratio 5

# 堵转口径：有刷 2A → 10~20A；无刷 → 由控制器限流决定
python scripts/selection.py --calc stall-current --rated-current 2 --motor-type brushed

# 机械功率：0.1Nm @ 3000rpm → 31.4159W
python scripts/selection.py --calc power --torque 0.1 --rpm 3000
```

## 公式与出处（联网实取）

| 计算 | 公式 | 来源 |
|---|---|---|
| 电气频率 | `f_e = 极对数 × rpm / 60` | TI SLLU335 Eq.1 |
| BEMF 单位换算 | `mV/Hz = mV/rpm × 60/极对数`；`= Kt(mNm/A) × 2π/极对数` | TI SLLU335 Eq.3/4 |
| 手测 Ke | `Ke = E_PH × T_E / √3` | TI SLLU335 Eq.5 + Fig.3-4 |
| KV↔Kt | `Kt = 60/(2π·KV)`，SI 制 `Kt(Nm/A)=Ke(Vs/rad)` | SI 恒等式 + TI Eq.3/4 |
| 惯量反射 | `J_L/N²`，惯量比 1-5 优秀 / 5-10 可接受 / **>10 物理无解** | awesome-FOC 调试经验第6条 |
| 堵转口径 | 有刷 5-10 倍额定；无刷由控制器限流 | awesome-FOC 选型六步第2步 |
| 机械功率 | `P = T × 2πn/60` | SI 力学定义 |

TI SLLU335 URL：`https://ti.com/lit/pdf/sllu335`

## A7 输入来源契约（可选严格模式）

默认命令行裸数字用法不变；正式选型核算可用 `--input-spec`（JSON：参数名 → `{value, unit, source}`）传入带来源参数，`--strict-input` 开启后命令行任何裸数字参数直接拒绝（退出码 2，错误码 `E_INPUT_SOURCE`），结果 JSON 带 `inputsWithSource` 回显。另支持可选 `--risk-label` 开关：开启时在 JSON 输出附加 `riskLabel`（`Read-Only / Headless`），不带时输出 schema 完全不变。

```bash
python scripts/selection.py --calc elec-freq --strict-input --input-spec examples/selection_inputs_rpm.json
```

## 三条防坑

1. **Kt=Ke 只在 SI 制成立**：`mV/Hz` 口径要除以极对数——TI SLLU335 Eq.4 明确写了 `2π/极对数`。
2. **惯量比 <1 标 UNVERIFIED**：不在 1-10 经验区间，先确认减速比和惯量输入是否正确，别硬套"优秀"。
3. **两种电机堵转口径不同**：有刷可达额定 5-10 倍（ULN2003 推电机是经典惨案）；无刷/FOC 由控制器限流决定，**套不上这个倍数**。

## 边界

- 不做磁路、轴承、选型采购结论——只做需求→指标的换算与校核。
- 不推荐具体型号；驱动 MOS/采样电阻过流阈值按峰值电流+占空比倒推，用 `motor-powerstage-design`。
- 不生成效率地图（需真实台架数据）；不算 FOC 控制参数，用 `motor-pid-tuner`。

## 复核命令

```bash
python -m pytest -q    # 9 passed
```

变异测试：电气频率 `÷60` 改成 `×60` → 1 项 FAIL（1260000 vs 350），md5 还原。

## Gotchas（踩坑实录）

> 以下条目均来自本技能真实测试断言与既有规则行为，非推测；复现依据见对应测试文件。

- **失效**：给 `--rpm` 传负数或 0 等非法物理量，指望脚本给个估算值继续算  
  **绕法**：非法输入一律失败关闭：输出 JSON 带 `error` 且退出码 1（tests/test_selection.py 锁定），先核对铭牌实测转速再重算。
- **失效**：算出惯量比大于 10（如 20）后为了让结论「能用」去手动改小负载惯量  
  **绕法**：惯量比 >10 判据明确返回 `status: FAIL`，脚本不和稀泥；应增大减速比（惯量反射按 J_L/N² 下降）或换大惯量电机。
- **失效**：加 `--strict-input` 后在命令行裸写 `--kv 1500` 补充参数，报 `E_INPUT_SOURCE`  
  **绕法**：严格档要求所有数值以 `{value, unit, source}` 写进 `--input-spec` 指向的 JSON；裸 CLI 数值只允许在非严格模式使用。

## 能力边界

- **明确不做**：不推荐具体可采购的电机品牌与订货型号，不做完整电机电磁结构设计与热设计；不覆盖步进/有刷/感应电机专项参数计算（归 motor-type-calc）与 PI 整定（归 motor-pid-tuner）。
- **已知限制**：KV/Kt/Ke 换算与惯量反射按理想线性关系计算，未计入减速器效率与齿隙；惯量比 >10 判 FAIL；--input-spec/--strict-input 严格来源档仅在显式开启时拒绝裸数字，默认模式仍允许无来源参数。
- **证据强度**：KV/Kt/Ke、电气频率、惯量反射与机械功率公式及严格输入档经本地测试验证 [实测]；电机选型工程经验阈值（如惯量比判据）为 [基线]，未经第三方审核，不宣称已审核。
