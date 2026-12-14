---
displayName: PCB 布局自查
name: hw-pcb-review
version: 1.3.0
description: "A 55-item, 10-category layout-stage checklist: decoupling, return path and ground plane, crystal and clocks, high-speed impedance, EMC/ESD, thermal, connectors and assembly."
license: MIT-0
examples_en:
  - The board fails EMC, what should I check in layout
  - Run the PCB layout checklist on my board
  - What matters around the antenna on a BLE board
---



# PCB 布局自查清单（hw-pcb-review）

原理图对了、布局错了照样翻车：去耦电容离芯片 3cm 等于没放、回流路径被分割地平面切断、晶振底下走高速线。本清单管 **layout 阶段**的自查——10 大类 55 项，每项 = 检查内容 + 严重级别 + 典型事故。

与原理图审查互补：**先过原理图，再过本清单，两关都过才打板。**

## 何时使用

- layout 完成、准备打板前 → 逐类自查
- 拿到外包/layout 公司的图 → 审查验收
- 板子回来功能不稳/EMC 测不过 → 反查布局原因

## 10 大类速览

| 类 | 覆盖 | 典型事故 |
|---|---|---|
| A 电源布局 | DC-DC 环路最小化、去耦电容位置、大电流路径宽度 | 去耦电容离芯片过远=高频噪声无回路 |
| B 回流与地平面 | 地平面完整性、分割处理、跨分割信号 | 信号跨分割→回流绕行→EMI 与串扰 |
| C 晶振与时钟 | 晶振包地、时钟走线等长、远离板边 | 晶振下方走高速线→时钟抖动 |
| D 高速与阻抗 | 阻抗控制（USB/CAN/DDR）、差分等长、端接位置 | USB D+/D- 不等长→眼图闭合 |
| E EMC 与 ESD | ESD 器件位置（靠近接口）、共模电感、屏蔽地 | ESD 器件离接口远→保护形同虚设 |
| F 散热 | 功率器件铜箔面积、过孔阵列、风道 | MOS 管铜箔过小→结温超限降频 |
| G 接口与连接器 | USB/CAN/电源座固定脚、插拔方向、防呆 | 只靠焊盘承力→拔插几次焊盘剥离 |
| H LED 与指示 | 电源/状态 LED 位置可視、限流电阻 | 状态灯被外壳遮住→现场无法判状态 |
| I 装配工艺 | 元件间距（返修烙铁空间）、丝印位号、极性标注 | 芯片间距过小→返修时拆一坏二 |
| J 射频与天线 | 天线净空区、50Ω 走线、天线下方禁铺铜、金属件间距 | 天线净空被铜占→失谐、通信距离骤减 |

## 板型裁剪（不问无关项）

55 项不是每块板都要答。选错档会漏掉真问题，选对档能少答十几项无关项。

| 档名 | 适用板型 | 必查类别 | 自动不适用 |
|---|---|---|---|
| `all` | 未知板型（默认，最保险） | A–J | — |
| `mcu-low` | 2 层 MCU 低速板，无差分无天线 | A B C E F G H I | D J |
| `mcu-mixed` | 4 层混合信号，含 USB/ADC/多电源 | A B C D E F G H I | J |
| `highspeed` | DDR / 以太网 / 高速差分 | A B C D E F G H I | J |
| `rf` | 带 BLE / WiFi / LoRa / 2.4G 天线 | A B C D E F G H I J | — |
| `power` | 电源 / BMS / 大电流多轨 | A B E F G H I | C D J |

裁剪不是"少问几项"就算过：档外项在存档里记为**不适用**并带备注 `profile 裁剪`，报告与导出都会回显用了哪档，第三方验收能看出覆盖范围。已手工判过的项不会被裁剪改写（要重查先 `reset`）。

## 严重级别

- **必改**：不改大概率翻车（功能失效/量产事故/安全问题）
- **待确认**：视具体设计而定，需要计算或实测确认
- **提示**：经验建议，不做也能跑但留隐患

## 打勾工具（把清单变成可跑的检查表）

55 项手动对照容易漏，用打勾工具：逐项问过/没过/不适用，进度存档可跨会话续查，最后自动出整改清单（按严重级别排序）与有效通过率。

```bash
python scripts/pcb_check.py run --board "板子名"                      # 交互逐项检查
python scripts/pcb_check.py run --board "板子名" --profile rf         # 按板型裁剪（档外自动不适用）
python scripts/pcb_check.py run --board "板子名" --answers "y,n,na,y" # 非交互：按序给答案（AI/CI 用）
python scripts/pcb_check.py report --board "板子名"                   # 查看结果与整改清单
python scripts/pcb_check.py report --board "板子名" --export 清单.md   # 导出整改清单
python scripts/pcb_check.py list                                     # 列出全部 55 项
python scripts/pcb_check.py profiles                                 # 列出 6 个板型裁剪档
```

- **进度存在哪**：默认 `./.pcb_check/<板名>.json`（跟着当前项目走）。要换位置用 `--store <目录>`（放在子命令前）
  或环境变量 `PCB_CHECK_STORE`。2026-12-01 前版本硬写 `~/.pcb_check`，用户既不知道也没法迁移，已改。
- **非交互模式**：`--answers "y,n,na,s"` 按顺序对应未查项，答案用尽就保存退出，不会卡住等待输入；
  AI 辅助场景用这个，一次给一段答案串即可。

## DFM 与认证补充清单（v1.3.0）

主清单 55 项覆盖 layout 自查；**板厂工艺能力（DFM 11 项）与安规认证对 PCB 的硬约束（CER 10 项）**是另一维度，见 [DFM/认证清单](references/dfm-cert-checklist.md)。
硬规矩：DFM 结论必须绑定具体板厂工艺文件，无数据标 `UNVERIFIED` 不默认通过；安规间距必须查标准表格并标条款号，不给经验值。

## 工作流（升级版）

1. layout 完成 → 按类逐项自查（Gerber 打开 + EDA 3D 视图）；打板前再过一遍 DFM/认证分册
2. 每项记录：符合/不符合/不适用——不符合的截图存档
3. 输出整改清单 → 改版 → 只复查"必改"项
4. 打板前最后一遍：把本清单当 checklist 打勾过完
