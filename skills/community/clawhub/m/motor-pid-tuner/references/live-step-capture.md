# 分册 D：真机阶跃响应采集约定（v1.3.0）

用途：把**真机实测**的阶跃响应接进本工具。解决的是"参数算完了，但不知道板上实际怎么样"的闭环缺口。

边界先说清：本工具**不接串口、不烧录、不执行用户代码、不联网**。它只读用户提供的 CSV，按固定口径算指标给判据。数据来源是用户自称的实测——若测试点/条件不明，先补齐再判，不猜测。

## 1. 固件侧输出格式

串口每帧输出一行，首行是列名。支持两种：

**A. CSV 命名列（推荐）**
```
time_ms,target_rpm,actual_rpm,pwm_out,current_ma
0,0,0,0,120
20,0,0,0,120
...
520,1000,120,800,850
540,1000,310,800,870
...
```

必需三列：`time_ms`（毫秒）、`target_rpm`（给定转速）、`actual_rpm`（实测转速）。
可选：`current_ma`（有它才可检查电流越限）、`pwm_out`（本工具不解析，仅留档）。

**B. 键值对格式（需先转成 A）**
```
t=0, target=0, actual=0, pwm=0, cur=120
t=520, target=1000, actual=120, pwm=800, cur=850
```
本工具不自动识别键值对——转换是用户侧责任（一行 awk/Python 即可），避免猜测映射把电流列当转速列。

## 2. 采集操作要点

1. 先烧好**任意版本**的控制固件（本工具不负责烧录）。
2. 串口波特率与固件一致，先空采几帧确认格式。
3. 触发一次阶跃：例如给定从 0 → 1000 RPM。工具按 `target` 的正向跳变定位起点，**跳变前至少留 0.5 秒数据**。
4. 阶跃后**至少再采 2 秒**，否则稳态窗口不足。
5. 采样间隔 ≤ 50ms（即 ≥20Hz）。低于此值，动态指标自动判 `UNVERIFIED`。

> 已有串口工具链：`mcu-debug-installer` 管串口连接与烧录。本分册只定义数据格式，不重复造串口脚本。

## 3. 指标口径（与 `--mode simulate` 对齐）

| 指标 | 定义 | 门槛 |
|---|---|---|
| 超调量 | `(max(actual) - 阶跃目标) / 目标 × 100%` | ≤10% 为 PASS |
| 上升时间 | 首次越过 10% 到首次越过 90% 的时间差 | 仅报告（NA），不设门槛 |
| 调整时间 | 进入 ±5% 误差带**且之后不再离开**的首个时刻 | 能观测到即 PASS；未进入则 UNVERIFIED |
| 稳态误差 | 最后 `min(2s, 阶跃后时长/3)` 窗口均值与目标之差的绝对值 | ≤2% 为 PASS |
| 电流峰值 | 阶跃后 `current_ma` 最大值 | 仅在提供 `--current-max` 时检查，缺省 NA |

稳态窗口取"最后 2s，但至多阶跃后时长的 1/3"——防止采集时长不足时窗口退化成整段平均，把响应初期的低值算进稳态。

## 4. 四态判据

- `PASS`：指标满足门槛，且数据质量合格。
- `FAIL`：指标明确不满足门槛。
- `UNVERIFIED`：**数据不足以判断**（采样率不足 / 未观测到 10%-90% / 未进入误差带 / 缺电流列）。绝不把 UNVERIFIED 当成 PASS。
- `NA`：本项不适用（如未提供电流阈值，不默认阈值）。

这是 fail-closed：采样间隔中位数 >50ms 时，全部动态指标一起降级为 UNVERIFIED，不逐项放行。

## 5. 与闭环工作流衔接

本工具只完成"实测 → 判据"这一段。完整迭代闭环：

1. `--mode analyze-live` 得判据（本工具）
2. 若 FAIL，用 `--mode diagnose --symptom "<现象>"` 得调向
3. 用 `--mode current/speed` 算新参数
4. 手动改固件、烧录（`mcu-debug-installer`）
5. 回到步骤 1 再测

仓库里 `work/draft/embedded-verify-loop` 有"静态 → SVD → 真机"的三段式草稿，本模式可作为它的电机专项 stage 接入，不要另起炉灶。

## 6. 反面教训（来自对标）

阿里云同名技能要求"格式不符请修改 serial_logger.py 第 40 行正则"——把工具复杂性甩给用户。
本工具的做法：列名固定、缺列直接 error 并给出正确列名，不猜测映射；格式转换是用户侧一次性工作，不破坏工具本身。

## 7. 复核命令

```bash
# 好样本（全 PASS）
python main.py --mode analyze-live --csv tests/samples/step_response_good.csv --current-max 3000

# 超调样本（超调 FAIL）
python main.py --mode analyze-live --csv tests/samples/step_response_overshoot.csv --current-max 3000

# 稳态误差样本（稳态 FAIL）
python main.py --mode analyze-live --csv tests/samples/step_response_steady_error.csv

# 回归 + 变异测试
python -m pytest tests/test_motor_pid.py -q
```
