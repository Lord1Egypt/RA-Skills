---
displayName: 电机效率地图
name: motor-efficiency-map
description: Efficiency map from a nameplate physics model (estimated) or your own measured CSV. No third-party dataset required.
version: 1.1.2
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
examples_en:
- "Generate an efficiency map from nameplate parameters"
- "Which points on this map are unreachable at a 400V bus?"
- "I measured a few operating points, organize them into a map"
---



# 电机效率地图

**核心：不需要别人的数据集。** 公开的是公式（不受著作权保护），电机参数每台都有铭牌或可测。本技能零数据文件依赖，两条路都合法可用。

## 30 秒快速上手

下面示例全部单行写好、可直接照抄（估算命令零文件依赖；实测模式先跑随包样例 `examples/nominal_map.csv`）：

```bash
# 路径 A：铭牌参数 → 物理模型估算（15kW 车用 SPMSM 公开算例参数）

python scripts/effmap.py --mode estimate --rs 0.008 --psi-f 0.12 --L 0.00008 --pole-pairs 4 --rpm-range 1000 6000 --torque-range 0 100 --points 5 --b-gap 1.0

# 可运行域：给母线/电流极限后，到不了的工作点效率置 null（400V 下 6000rpm 大转矩区到不了）
python scripts/effmap.py --mode estimate --rs 0.008 --psi-f 0.12 --L 0.00008 --pole-pairs 4 --rpm-range 1000 6000 --torque-range 0 100 --points 5 --b-gap 1.0 --vbus 400

# 路径 B：实测 CSV（先跑随包样例 examples/nominal_map.csv，再换成你自己的文件路径）
python scripts/effmap.py --mode from-csv --csv-path examples/nominal_map.csv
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

[效率地图来源与授权边界](references/efficiency-map-sources.md) 记录了找到但**不能打包**的数据集（CREATOR CC BY-NC-ND、国家数据中心需盖章、IEEE DataPort 需权限）。本技能**不嵌入任何数据文件**——公式自己推、参数用户给、数据用户自己的，授权问题为零。

## 复核命令

```bash
python -m pytest -q    # 12 passed
```

变异测试：铜损 `1.5Rs`→`3Rs` → 1 项 FAIL（7407W vs 3704W），md5 还原。

## 常见问题

| 现象 | 处置 |
|---|---|
| 复制示例命令报参数错误 | 本页示例已统一改为单行命令；手工换行续行时注意别把 `\` 后带空格或漏掉反斜杠，直接复制本页单行最稳 |
| 实测 CSV 的列格式是什么 | 前两列必须是转速 rpm、转矩 Nm（数值）；第 3 列可给效率百分数（0-100），或给第 3、4 列输入功率与输出功率（脚本自动按输出功率/输入功率×100 算效率）；至少 3 个有效数据行，表头行可省 |
| 估算结果里有格子 `eta` 是 `null` | 给了 `--vbus`/`--imax` 后该转速-转矩点超出电压或电流极限、物理上到不了，属正常结果；去掉极限参数或改小网格范围即可看全图，不可达格不参与峰值效率评选 |

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：空载转矩为 0 的格子看到效率不是 0% 而是 `null`（`None`），以为脚本漏算或想手动填 0% 进报告（`test_zero_torque_is_none_not_zero` 锁定零输出无有效效率定义）  
  **绕法**：零转矩效率为 `null`（NA）是物理正确口径，统计最高效率或加权效率时跳过 `null` 点，禁止把空载点当 0% 或 100% 平均进去（`tests/test_effmap.py`）。
- **失效**：不给母线电压与电流上限参数直接拿估算效率矩阵选型，忽略高速高转矩区可能受电压圆/电流极限约束根本到不了（不给限值时 `operating_envelope.checked=false`）  
  **绕法**：必须传入母线电压与电流上限参数开启可运行域校验；只采用 `reachable=true` 的格子，`peak_efficiency` 也只统计可达点（`test_high_speed_high_torque_is_unreachable_at_400v`）。
- **失效**：把估算模式出的效率图当成实测效率 MAP 对外宣称精度（只有 CSV 实测路径标 `USER_PROVIDED_MEASURED`）  
  **绕法**：在报告里显式标注「估算模型」与模型损耗系数来源；若有台架实测数据应走 CSV 导入模式并注明实测来源，混用时分开呈现。

## 能力边界

- **明确不做**：估算模式输出的是模型估算效率 MAP 不是台架实测效率图，不作为产品能效认证数据；不给电机本体结构设计或铁芯冲片选型结论。
- **已知限制**：未给 --vbus 与 --imax 时不校验可运行电压/电流包络（operating_envelope.checked=false），高速高转矩点可能物理不可达；空载零转矩点效率定义为 null 不参与峰值统计；铜损/铁损/杂散损耗系数默认经验值对特定电机误差较大。
- **证据强度**：单点损耗手算、空载 null 语义、可达域排除与 CSV 实测路径经本地测试验证 [实测]；损耗模型系数为通用经验值 [基线]，未经第三方台架比对审核，不宣称已审核。

## A7 输入来源契约与 A15 风险标签（可选严格模式，默认用法不变）

- **默认行为不变**：不传 `--input-spec`/`--strict-input`/`--risk-label` 时，CLI 参数、默认计算结果与 JSON 字段与此前完全一致（改造前后默认命令输出逐字节比对一致）。
- **`--input-spec <json>`**：从 JSON 读取带来源参数，格式为 `{"参数名": {"value": 数值或数值数组, "unit": "单位", "source": "出处"}}`（参数名用选项 `--xxx-yy` 对应的下划线 dest 名 `xxx_yy`）；拒绝空单位、空出处、布尔冒充数字、单值参数塞数组和未知参数名。
- **`--strict-input`**：开启严格档后，命令行里任何未经 `--input-spec` 提供来源的裸数值参数一律拒绝，输出 `{"error": ..., "code": "E_INPUT_SOURCE"}` 并以**退出码 2** 退出。
- **严格档示例命令**（在本技能目录执行，读随包示例返回 0）：

  ```bash
  python scripts/effmap.py --mode estimate --strict-input --input-spec examples/a7_input_spec.json
  ```

- **来源回显**：启用 `--input-spec` 时把实际采用的来源记录回显（本脚本写在结果 JSON 的 `inputsWithSource`；若脚本为多分支输出则输出到 stderr 的 `a7Provenance` JSON 行，不污染 stdout 原有 schema）。
- **A15 风险标签 `--risk-label`**：传该可选开关时在结果 JSON 附加 `riskLabel`（只读计算输出为 `Read-Only / Headless`；若传入输出文件路径参数则为 `Local-File-Write`）；不传则不加键。
- **注意**：来源字段非空只代表调用方填写了出处字符串，不代表该来源数值已被物理实测独立证实。
