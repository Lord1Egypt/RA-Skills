---
displayName: 开关节点振铃与缓冲设计
name: motor-ringing-analysis
description: Quantified ringing criteria and snubber design for gate and switch nodes, with formulas and measured data from TI application reports.
version: 1.0.1
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
examples_en:
- "Is 22V ringing on a 25V MOSFET safe?"
- "Size the RC snubber for 100MHz ringing"
- "How much does a bootstrap resistor cut ringing, and what does it cost in switching loss?"
---



# 开关节点振铃与缓冲设计

补的是栅极/开关节点**模拟波形有判据无工具**的缺口。公式和实测数据全部来自 TI 原厂应用报告。

## 30 秒上手

```bash
# 80% 电压裕度：25V 管峰值 22V → FAIL（允许 20V）

python scripts/ringing.py --calc voltage-margin --v-peak 22 --v-breakdown 25

# 寄生电感：Fp=100MHz, Cp=1nF → 2.533nH
python scripts/ringing.py --calc parasitic-L --fp 100e6 --cp 1e-9

# RC 缓冲：R_snub=1/(4πFpCp)，C_snub 取 0.5~2×Cp
python scripts/ringing.py --calc snubber-RC --fp 100e6 --cp 1e-9

# 缓冲损耗：½·C·V²·f
python scripts/ringing.py --calc snubber-loss --c-snub 1e-9 --v-swing 24 --f-sw 20000

# IDRIVE 与 EMI（TI SLVA714 实测档）
python scripts/ringing.py --calc idrive-emi --idrive 10
```

## 公式与出处（联网实取）

| 计算 | 公式 | 来源 |
|---|---|---|
| 电压裕度 | `Vpeak ≤ 0.8 × Vbreakdown` | TI SLPA010 §1（25V 管 ≤20V） |
| 寄生电感 | `L_P = 1/((2πF_P)²·C_P)` | TI SLPA010 step 2/3（按 LC 谐振物理定义复原） |
| 缓冲电阻 | `R_snub = 1/(4πF_P·C_P) = ½√(L_P/C_P)` | TI SLPA010 step 5 |
| 缓冲电容 | `C_snub = 0.5~2 × C_P` | TI SLPA010 step 4 |
| 缓冲损耗 | `P_snub = ½·C_snub·V²·F_SW` | TI SLPA010 |
| IDRIVE-EMI | 10/20mA → 35/65/160MHz 峰值 <0 dBμV/m；200/400mA → 28/12 | TI SLVA714 Table 2-2（CISPR 25 实测） |

URL：
- `http://www.ti.com/lit/an/slpa010/slpa010.pdf`
- `https://www.ti.com.cn/cn/lit/an/zhca637/zhca637.pdf`
- `https://ti.com/lit/SLVA714`

## 一个资料陷阱（实测踩到）

SLPA010 在 PDF→文本转换时，`L_P = 1/((2πF_P)²·C_P)` 的**平方丢失**，变成 `1/(2πF_P·√C_P)`。照抄会得到荒谬的 50329nH（正确 2.533nH），且两条 R_snub 公式差 140 倍。本技能按 **LC 谐振物理定义复原**，并用自洽性测试钉死：两种 R_snub 算法必须相等。

## 三条防坑

1. **测量方法决定读数**：短地线差分探头、尽量靠近器件；3 英寸标准地线会人为抬高振铃读数（SLPA010 §2 实测差 1.5~2.2V）。
2. **降振铃有代价**：自举/栅极电阻和降低 IDRIVE 都能减小尖峰，但增加开关损耗——SLPA010 明确要平衡峰值振铃与功率损耗。
3. **非实测 IDRIVE 档位不外推**：EMI 强依赖布局，只给最近实测档参考，标 UNVERIFIED。

## 边界

不做模拟波形自动判读——振铃波形仍需示波器人工看；本工具只做基于实测参数（Fp/Cp/Vpeak）的量化计算与判据。栅极振铃的根因排查不在本包范围。

## 复核命令

```bash
python -m pytest -q    # 7 passed
```

变异测试：把 L_P 公式恢复成"丢平方"错误版 → 2 项测试 FAIL（含两公式自洽性），md5 还原。

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：算 MOSFET 电压裕量时只看峰值小于额定耐压（例如 25V 管实测振铃峰值 22V 就觉得「没超 25V 能用」）  
  **绕法**：本技能按 **80% 电压利用率** 判据（25V 管允许上限 20V）：22V 峰值对应利用率 88% 判 `FAIL`（`tests/test_ringing.py` 锁定）；须压振铃或换更高耐压档。
- **失效**：选栅极驱动电流档位时拿未实测过的档位想要一个确定的 EMI 改善结论  
  **绕法**：只有实测档给结论，非实测档返回 `UNVERIFIED` 并附最近实测档位参考；应在最接近的实测档基础上小步实测验证振铃与 EMI，不线性外推 EMI 表现。
- **失效**：计算吸收（snubber）参数或寄生电感时单位混用（nH 与 H、V/ns 与 V/s），没核对寄生电感物理定义式与两公式一致性  
  **绕法**：统一换算为国际单位制（H、F、V、A/s）再代入；用脚本输出的物理定义法与经验公式双结果交叉核对（测试断言两公式结果一致）。

## 能力边界

- **明确不做**：不做示波器模拟振铃波形自动判读（波形仍需人工查看），不做功率回路 PCB 走线寄生参数仿真；非实测栅极驱动档位不外推 EMI 改善保证。
- **已知限制**：计算基于用户输入的实测 Fp/Cp/Vpeak 等参数，输入探头带宽不足或测点位置不对会直接传导到结果；电压裕量采用 80% 利用率判据，idrive 非实测档返回 UNVERIFIED 并只给最近实测档位参考。
- **证据强度**：80% 电压裕量判据、寄生电感定义式、吸收参数两公式一致性与损耗计算经本地测试验证 [实测]；iDrive 分档参考为有限实测档位数据，未经第三方审核，不宣称已审核。

## A7 输入来源契约与 A15 风险标签（可选严格模式，默认用法不变）

- **默认行为不变**：不传 `--input-spec`/`--strict-input`/`--risk-label` 时，CLI 参数、默认计算结果与 JSON 字段与此前完全一致（改造前后默认命令输出逐字节比对一致）。
- **`--input-spec <json>`**：从 JSON 读取带来源参数，格式为 `{"参数名": {"value": 数值或数值数组, "unit": "单位", "source": "出处"}}`（参数名用选项 `--xxx-yy` 对应的下划线 dest 名 `xxx_yy`）；拒绝空单位、空出处、布尔冒充数字、单值参数塞数组和未知参数名。
- **`--strict-input`**：开启严格档后，命令行里任何未经 `--input-spec` 提供来源的裸数值参数一律拒绝，输出 `{"error": ..., "code": "E_INPUT_SOURCE"}` 并以**退出码 2** 退出。
- **严格档示例命令**（在本技能目录执行，读随包示例返回 0）：

  ```bash
  python scripts/ringing.py --calc voltage-margin --strict-input --input-spec examples/a7_input_spec.json
  ```

- **来源回显**：启用 `--input-spec` 时把实际采用的来源记录回显（本脚本写在结果 JSON 的 `inputsWithSource`；若脚本为多分支输出则输出到 stderr 的 `a7Provenance` JSON 行，不污染 stdout 原有 schema）。
- **A15 风险标签 `--risk-label`**：传该可选开关时在结果 JSON 附加 `riskLabel`（只读计算输出为 `Read-Only / Headless`；若传入输出文件路径参数则为 `Local-File-Write`）；不传则不加键。
- **注意**：来源字段非空只代表调用方填写了出处字符串，不代表该来源数值已被物理实测独立证实。
