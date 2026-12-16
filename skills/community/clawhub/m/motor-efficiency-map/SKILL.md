---
displayName: 电机效率地图
name: motor-efficiency-map
description: Efficiency map from a nameplate physics model (estimated) or your own measured CSV. No third-party dataset required.
version: 1.1.1
license: MIT-0
examples_en:
- "Generate an efficiency map from nameplate parameters"
- "Which points on this map are unreachable at a 400V bus?"
- "I measured a few operating points, organize them into a map"
---



# 电机效率地图

**核心：不需要别人的数据集。** 公开的是公式（不受著作权保护），电机参数每台都有铭牌或可测。本技能零数据文件依赖，两条路都合法可用。

## 30 秒上手

```bash
# 路径 A：铭牌参数 → 物理模型估算（15kW 车用 SPMSM 公开算例参数）

python scripts/effmap.py --mode estimate \
  --rs 0.008 --psi-f 0.12 --L 0.00008 --pole-pairs 4 \
  --rpm-range 1000 6000 --torque-range 0 100 --points 5 --b-gap 1.0

# 可运行域：给母线/电流极限后，到不了的工作点效率置 null（400V 下 6000rpm 大转矩区到不了）
python scripts/effmap.py --mode estimate --rs 0.008 --psi-f 0.12 --L 0.00008 --pole-pairs 4 \
  --rpm-range 1000 6000 --torque-range 0 100 --points 5 --b-gap 1.0 --vbus 400

# 路径 B：用户自己的实测 CSV（rpm,torque,eta 或 rpm,torque,P_in,P_out）
python scripts/effmap.py --mode from-csv --csv-path 我的实测.csv
```

## 两条路径的本质区别

| | 路径 A 估算 | 路径 B 自有实测 |
|---|---|---|
| `nature` | `ESTIMATED` | `USER_PROVIDED_MEASURED` |
| 来源 | 铭牌参数 + 公开公式 | 你自己的数据 |
| 能不能作认证 | ❌ 不能 | 工具不判真伪，看你的测量 |
| 授权问题 | 无（公式公开） | 无（数据是你自己的） |

## 损耗模型（公开工程公式）

```
P_cu    = 1.5 × Rs × (id² + iq²)          id=0 控制下 iq = T/(1.5·ψf)
P_fe    = kh × ω_e × B^α + ke × ω_e² × B²  Steinmetz 分离模型
P_mech  = kw × ω² + kb × |ω|              风阻 + 摩擦
P_stray = stray_ratio × P_in              杂散损耗典型 1-3%
η = P_out / (P_out + ΣP_loss)
```

**公开算例参数**（15kW 车用 SPMSM）：ψf=0.12Wb、L=0.08mH、Rs=8mΩ、4极、48V、6000rpm，扫点 0-10000rpm × 0-100Nm。该参数下模型峰值效率约 96%（车用 PMSM 典型 81-95%，偏高说明示例铁损系数偏乐观——**必须标定**）。

来源（联网实取）：
- `https://blog.csdn.net/amy_mhd/article/details/154915617`（15kW 算例 + 损耗公式）
- `https://kaifayun.com/article/weixin_28725037/1030462`（Steinmetz 与实测系数 kh=2.3e-5, ke=6.8e-6）
- `https://novasolver.jp/zh/electromagnetic/motors/efficiency-map.html`（损耗分离与 iGSE）

## 可运行域（v1.1.0 补）

此前不校验电压/电流极限：15kW 算例 6000rpm/100Nm 点手算需要相电压 302.9V、母线 ≥524.6V，工具却照给效率值——那是物理到不了的点。

| 判据 | 公式（id=0 控制） | 说明 |
|---|---|---|
| 电压极限 | `vd=−ωe·L·iq`、`vq=Rs·iq+ωe·ψf`，要求 `√(vd²+vq²) ≤ Vbus/√3` | 稳态 dq 电压方程 |
| 电流极限 | `iq = T/(1.5·ψf) ≤ Imax` | id=0 转矩公式 |

不可达格 `eta_percent=null`、`reachable=false` 并给出原因；峰值效率只在可达格里选。**弱磁/MTPA 能把高速区扩出去**，那部分要用 `motor-advanced-control --mode dq-trajectory` 另算，本技能不冒充。

## 四条防坑（实测踩出来的）

1. **气隙磁密不能用 ψf/Ldq 反推**——Ldq 含漏感，ψf/L=0.12/0.00008=1500T，荒谬。必须用户给 B（典型 0.8-1.2T），默认 1.0T 只是示例。
2. **零转矩点效率是 NA 不是 0%**——空载无有效输出，效率无定义，输出 `null`。
3. **铁损系数必须空载实验标定**——示例值算出的峰值偏高，不给"标准真相"。
4. **低速大转矩铜损主导、高速低转矩铁损主导**——测试用铜损随电流平方（4 倍电流 → 16 倍铜损）钉死物理趋势。

## 与第三方数据集的关系

[效率地图来源与授权边界](../motor-control-fundamentals/references/efficiency-map-sources.md) 记录了找到但**不能打包**的数据集（CREATOR CC BY-NC-ND、国家数据中心需盖章、IEEE DataPort 需权限）。本技能**不嵌入任何数据文件**——公式自己推、参数用户给、数据用户自己的，授权问题为零。

## 复核命令

```bash
python -m pytest -q    # 12 passed
```

变异测试：铜损 `1.5Rs`→`3Rs` → 1 项 FAIL（7407W vs 3704W），md5 还原。
