# 分册 C：结果怎么讲给用户

算出来的数字本身没有意义，**必须配判据**。这一册规定展示什么、按什么顺序、哪些必须解释。

### 5. 展示结果

结果展示要点：
- 列出计算得到的Kp/Ki/Kd值，标注物理单位
- 显示计算所用的公式和推导过程（简要）
- 给出带宽比检查结果（内环应为外环5-10倍）
- 提供调参建议（从理论值出发的微调方向）
- 仿真模式：展示时域指标（上升时间、超调、 settling time）
- 灵敏度分析：展示参数变化对Kp/Ki的影响百分比和敏感度评级
- 如用户需要，生成C代码

### 6. 补充说明

**带宽选择经验：**
- 电流环带宽 < PWM频率/10
- 速度环带宽 = 电流环带宽 / 5~10
- 位置环带宽 = 速度环带宽 / 5~10
- 可用 `--mode suggest-bw` 自动推荐

**理论值与实际值的差距来源：**
- 温升导致Rs变化（+30-50%）→ 量化分析已迁出到 `motor-identification`（本技能 `--mode sensitivity` 返回 exit 3 + 转介）
- 磁饱和导致Ls下降
- 采样延迟和计算延迟
- 量化误差和噪声
- 建议从理论值的70%开始，逐步增大

**离散化提醒：**
- 连续域Ki需乘以采样周期Ts才是数字域Ki（`--mode all` 的 `*_digital` 块已给前向欧拉结果）
- 三种离散化方法对比已迁出到 `motor-advanced-control`（本技能 `--mode discretize` 返回 exit 3 + 转介）
- Tustin（梯形法）精度最高但计算量略大
- 位置环数字域Kd = Kd_continuous / Ts，数值较大属正常现象（如Kd=8882.64、Ts=50μs时约1.78e6）；定点化实现时建议先对Kd缩放（如按2^-n移位）或直接使用浮点运算，避免Q格式溢出

**Q格式定点化说明**（`--mode all` 的 `q_format` 块仍输出；独立 `--mode qformat` 已迁出到 `motor-codegen-suite`）：
对标ST MCSDK的定点化方案，将物理域PI参数转为int16+DIV格式：
1. 标幺化：Kp_pu = Kp × Imax / Vmax（Vmax = Vbus/√3）
2. 离散化：Ki_d = Ki_pu × Ts
3. Q编码：value = raw / DIV，DIV自动选最大2的幂使raw ∈ [-32767, 32767]
4. 输出C宏：PID_KP_DEFAULT / PID_KPDIV / PID_KPDIV_LOG（直接对标MCSDK）

**前馈补偿说明**（`--mode all` 的 `feedforward` 块仍输出；独立 `--mode feedforward` 已迁出到 `motor-codegen-suite`）：
dq轴电压方程存在交叉耦合和反电动势项，PI控制器无法直接处理：
- Vd_ff = -ωe × Ls × Iq（d轴交叉耦合）
- Vq_ff = +ωe × Ls × Id + ωe × ψf（q轴交叉耦合+反电动势）

---

### 7. 已迁出模式的结果解读（v2.0 起本技能不再产出）

以下模式的**计算与结果解读都已迁出**到兄弟技能。本技能调用它们返回 **exit 3 + 转介 JSON**，不会给出结果——**不要教用户用这些模式，也不要照下面的公式宣称本技能算过**。公式本身留作判断依据（用户拿别处算出的数来问时用得上），但结论必须指向对应技能。

| 模式 | 去哪 | 本技能行为 |
|---|---|---|
| `fieldweak` 弱磁 | `motor-advanced-control` | exit 3 转介 |
| `observer` 观测器 | `motor-advanced-control` | exit 3 转介 |
| `code` / `code --full` 代码生成 | `motor-codegen-suite` | exit 3 转介 |
| `svpwm` / `svpmw` | `motor-codegen-suite` | exit 3 转介 |
| `platform` 多平台适配 | `motor-codegen-suite` | exit 3 转介 |
| `preset` 电机参数库 | `motor-identification` | exit 3 转介 |
| `sensitivity` / `tempcomp` / `validate` | `motor-identification` | exit 3 转介 |
| `antiwindup` / `deadtime-comp` / `multirate` / `startup` / `protection` / `discretize` | `motor-advanced-control` | exit 3 转介 |
| `qformat` / `export` / `feedforward`（独立模式） | `motor-codegen-suite` | exit 3 转介；`--mode all` 内的 `q_format` / `feedforward` 块仍在 |

**弱磁控制（迁出 → `motor-advanced-control`）**
当电机转速超过基速时，反电动势接近母线电压极限，需要注入负Id来削弱有效磁通：
- 基速：n_base = Vmax / (ψf × 2π × 极对数) × 60
- 弱磁Id：Id_fw = (Vmax/ωe - ψf) / Ls（当ωe > ωbase时）
- 退磁极限：Id_fw_max = -ψf / Ls（永磁体不可逆退磁风险）

**观测器增益（迁出 → `motor-advanced-control`）**
- SMO：滑模增益K_smo需大于反电动势最大值，低通滤波引入相位延迟需补偿
- Luenberger：全阶观测器极点配置在电流环带宽2-5倍处

**完整代码生成 `code --full`（迁出 → `motor-codegen-suite`）**
生成motor_controller.h + motor_controller.c，包含：
- 电流环PI（d/q双轴）+ 前馈补偿接口
- 速度环PI
- 位置环PD（可选）
- 抗积分饱和（clamping）
- 初始化函数 + FOC中断服务函数模板

**SVPWM代码生成 `svpwm`（迁出 → `motor-codegen-suite`）**
生成完整七段式SVPWM C函数，包含扇区判断、T1/T2计算、比较值生成、死区处理

**多平台适配 `platform`（迁出 → `motor-codegen-suite`）**
- STM32：TIM1中心对齐PWM + ADC注入通道
- GD32：TIMER0 PWM + ADC规则组（寄存器映射差异）
- TI C2000：ePWM(AQ+TB模块) + ADC SOC触发

**电机参数库 `preset`（迁出 → `motor-identification`）**
预置10款常用BLDC/PMSM电机参数（2207/2804/5010/6354/8318等），选型号自动填充Rs/Ls/Kt/极对数
