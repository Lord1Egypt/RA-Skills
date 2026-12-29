# 引脚三方核对、物理属性与网络标签连线分册

> 风险标签：`Read-Only / Headless`（只读本地 JSON，不改原理图文件）。脚本：`scripts/pin_threeway_check.py`（纯标准库）。

## 目录

- [一、为什么需要这三项检查](#一为什么需要这三项检查)
- [二、三方核对 audit（A6 强制显式目标）](#二三方核对-audita6-强制显式目标)
- [三、物理属性检查 physical（不等于 ERC）](#三物理属性检查-physical不等于-erc)
- [四、网络标签连线告警 labels](#四网络标签连线告警-labels)
- [五、退出码与证据边界](#五退出码与证据边界)

---

## 一、为什么需要这三项检查

1. **脚序映射错位不是 ERC 能抓的**：SOT-23 封装的 C/B/E（或 SOT-23-3 三极管）不同厂家/批次排列可能是 `1=B,2=E,3=C` 或 `1=C,2=B,3=E`。符号引脚号、封装焊盘号、手册脚位三方只要有一层按「数字 1→1」默认对上，ERC 依然全绿，焊出来极性就是反的。三极管、MOS 这类**字母键控器件**必须按字母功能名（B→B、C→C、E→E 或 G/D/S）映射，禁止按数字脚号想当然。
2. **物理属性问题不属于电气规则检查（ERC）**：封装字段为空、封装名 `TBD`、位号键为空或 JSON 重复键，属于物理/数据属性完整性问题。把它塞进 ERC 结果里会污染电气规则统计口径，所以本脚本单列在 `physicalPropertyCheck` 区块，且输出明确写 `ercIncluded: false`。
3. **网络标签是看不见的导线**：原理图上标了同名网络标签（Net Label / 全局标签 / 跨页端口）的两个引脚，在电气上是连通的，哪怕图面上一根导线都没画。审图的人或 AI 如果只顺着可见线段追线，会漏掉标签连接，误判「这两个脚没连在一起」。审连通性必须按网络名展开所有成员引脚核对。

## 二、三方核对 audit（A6 强制显式目标）

### 命令

```bash
python scripts/pin_threeway_check.py --selftest
python scripts/pin_threeway_check.py audit --spec examples/pin_threeway_spec_clean.json --refdes Q1
python scripts/pin_threeway_check.py audit --spec examples/pin_threeway_spec_sot23_swap.json --all --format json
```

### 输入规格 JSON schema

`--spec` 指向一个 JSON 文件，顶层为 `{"components": {"<位号>": {...}}}`。每个器件支持字段：

| 字段 | 类型 | 必填 | 含义 |
|---|---|---|---|
| `part` 或 `mpn` | 字符串 | 否 | 器件型号，仅用于报告展示 |
| `package` | 字符串 | 建议 | 封装名（如 `SOT-23`）；用于跨器件「同封装脚序差异」对比 |
| `letterKeyed` | 布尔 | 否 | 是否字母键控器件；省略时位号 `Q` 开头或引脚功能名属于 B/C/E/G/D/S 自动判真 |
| `symbolPins` | 对象 | 是 | 符号引脚号（字符串）→ 引脚功能名，如 `{"1":"B","2":"E","3":"C"}` |
| `footprintPads` | 数组或对象 | 是 | 封装焊盘号列表（或焊盘号→网络的映射对象） |
| `datasheetPins` | 对象 | 否 | 手册脚号→功能名。**不给就记 UNVERIFIED，绝不判 PASS** |
| `footprintPinMap` | 对象 | 否 | 封装库里的焊盘号→功能映射；给了就与 `symbolPins` 同号比对 |

### A6 显式目标纪律

- **必须显式传 `--refdes <位号...>` 或显式传 `--all`**。两个都不传直接返回退出码 `2`，报 A6 提示。
- 原因：工具如果默认对「全表」或「当前选中的器件」操作，调用方（尤其是 AI）很容易把只对某一颗料做的核对结论外推到整板，或者审错目标。
- 显式传的 `--refdes` 里有任何一个位号在规格文件不存在，报 `PT-REFDES-NOT-FOUND`（ERROR，退出码 1），**不静默跳过、不拿相近位号顶替**。

### 检查项代码表

| 代码 | 级别 | 触发条件 |
|---|---|---|
| `PT-REFDES-NOT-FOUND` | ERROR | 显式指定位号在规格中不存在 |
| `PT-PAD-SET-MISMATCH` | ERROR | 符号引脚号集合 ≠ 封装焊盘号集合（报 `symbolOnly` 与 `footprintOnly`） |
| `PT-SYMBOL-DS-FUNC-MISMATCH` | ERROR | 普通器件同一脚号的符号功能与手册功能不一致 |
| `PT-LETTER-MAP-CONFLICT` | ERROR | 字母键控器件（三极管/MOS 等）符号功能与手册功能冲突 |
| `PT-FOOTPRINT-MAP-MISMATCH` | ERROR | `footprintPinMap` 与 `symbolPins` 同一脚号功能不同 |
| `PT-SAME-PKG-PINOUT-DIFF` | WARN | 同一封装名下两颗器件的脚号→功能映射存在差异（必须按字母映射人工核对） |
| `PT-DATASHEET-MISSING` | UNVERIFIED | 未给 `datasheetPins`，进入 `unverified` 列表，结果状态降为 `CONDITIONAL_UNVERIFIED` |

## 三、物理属性检查 physical（不等于 ERC）

```bash
python scripts/pin_threeway_check.py physical --netlist examples/physical_labels_sample.netlist.json --format json
```

- 输入支持标准 Universal Netlist `.netlist.json`（顶层有 `universalNetlistSchemaVersion` 与 `components`/`nets`），也兼容只含 `components`/`nets` 的对象；非对象或非法 JSON 返回退出码 `2`。
- 检查内容（全部在 `physicalPropertyCheck` 区块）：
  - `PHY-FOOTPRINT-EMPTY`（WARN）：器件 `footprint`（或 `package`）缺失、空串或为 `N.A./TBD` 等占位值（仅客观指出字段为空，提示填写真实封装）。
  - `PHY-REFDES-EMPTY` / `PHY-COMP-INVALID`（ERROR）：位号键为空或器件条目不是对象。
  - `PHY-PINS-NOT-DICT` / `PHY-PINS-EMPTY-LIST`（WARN）：引脚字段非对象，或非基准点器件在网表中无任何引脚（可能被跳过导出或符号异常，需核实）。
  - `PHY-DUP-KEY-IN-JSON`（WARN）：解析原始 JSON 文本时检出重复键（JSON 加载后会被覆盖，用重复键钩子抓原始文本）。
- 输出固定带：`"ercIncluded": false, "ercResult": null`，以及说明「物理属性检查 ≠ ERC（电气规则检查）」。需要 ERC 事实时请另跑 `scripts/netlist_json.py erc <file>` 或 `scripts/un_mcp.py erc`，两份报告分开解读。

## 四、网络标签连线告警 labels

```bash
python scripts/pin_threeway_check.py labels --netlist examples/physical_labels_sample.netlist.json --format json
python scripts/pin_threeway_check.py labels --netlist examples/physical_labels_sample.netlist.json --net I2C_SDA
```

- `labelConnectionGroups`：列出每个网络标签下所有相连的 `位号.脚号`（合并 `components.*.pins` 与顶层 `nets` 索引两侧成员）。只要成员数 ≥2，就标 `LBL-NET-LABEL-NOT-WIRE`——提醒这些引脚靠**网络标签同名**连通，图面不一定有导线相连。
- `crossSheetLabelNets`：若同一网络标签出现在多个 `sheet`/`page`（或引脚对象自带 `sheet` 字段）中，标 `LBL-CROSS-SHEET-SAME-NAME`，提示跨页同名连接。
- `labelWarnings`：引脚上有某网络标签，但顶层 `nets` 索引里没有这个键时，报 `LBL-NET-INDEX-MISSING`，防止因网名拼写差异（如不可见空格）导致两边对不上。

## 五、退出码与证据边界

| 退出码 | 含义 |
|---|---|
| 0 | 无 ERROR（`audit` 可能带 WARN 或 `UNVERIFIED` 项，须阅读 `status` 与 `unverified`） |
| 1 | `audit` 有 ERROR，或 `physical` 有物理属性 ERROR |
| 2 | 用法错误（未传 `--refdes`/`--all`）、输入文件读不到或 JSON 非法 |

边界声明：本脚本只做**结构映射与字段事实核对**，不替代原厂手册确认，不做电气负载/时序/热设计判断；结论中的 WARN 和 UNVERIFIED 必须由人回手册闭环后才能关闭。
