---
displayName: 原理图识别器
name: schematic-reader
version: 1.1.7
allowed-tools: Read, Write, Bash, Glob, Grep
description: "Parses native EDA project files and netlists (Cadence .dat, Eagle, LCEDA, JSON netlists): components, nets and BOM extraction, connectivity checks, design comparison, optional MCP tool bridge and PDF probing. Does not turn screenshots directly into a BOM."
license: MIT-0
examples_en:
  - Which pins does this net connect to
  - Which parts are marked DNP on the schematic
  - Does the BOM match the schematic designators
---



# 原理图识别器（schematic-reader）

> 实测基线：Altium PCA10056（344 器件/236 网络，复跑 SHA-256 一致）、KiCad CM5 载卡（U1 引脚级正确）、Cadence MULTIO（含器件 notes）、立创 EDA 官方样例；矢量 PDF 12 页解析出 381 个 refdes；MCP 工具面 11 个全部逐项实测。
> ERC 三分法校准：CM5 载卡 126 个 single_pin → 63 unconnected + 63 模块对侧 + 0 需人工；PCA10056 的 2 个为 DNS 去耦脚。③桶为 0 时直接报“无实质问题”。

把用户给的原理图文件按档位识别成结构化数据，供大模型做后续判断。核心纪律：**只出事实，不出结论；确定性优先，不确定就降级明说，不硬猜**。

## 第一步：识别档位（拿到文件先做这个）

| 档位 | 输入 | 能做到 | 置信度标注 |
|---|---|---|---|
| **L1 全量** | .PrjPCB / .DSN / .kicad_pro（或根 .kicad_sch） | 引脚级网表：器件、网络、连通性、ERC | 确定（解析器直读，非推理） |
| **L1-J 通用** | .netlist.json（universal-netlist 导出或任何工具产出） | 与 L1 同款查询，纯 Python 本地跑（无 MCP/Node） | 确定（schema 硬校验；哈希软校验） |
| **L1-D OrCAD 网表** | .dat 三件套（pstxnet/pstxprt/pstchip，同目录） | 引脚级网表+PART_VALUE+引脚功能名，纯 Python | 确定（文本直读；无 variant/DNS——那在 .DSN 里） |
| **L1-E Eagle** | .sch（EAGLE 6+ XML） | 引脚级网表（signal/pinref 显式连通性），纯 Python | 确定（XML 直读；≤5 二进制拒识引导重存） |
| **L2 预读** | EDA 导出的矢量 PDF（有文本层） | refdes 清单、net label、页结构、分页定位 | 部分确定（无连通性，须声明） |
| **L3 拒识** | 扫描版 PDF / 图片 / 无文本层 PDF / EAGLE≤5 二进制 .sch / LTspice .asc | 不硬猜 | 标注"不可靠"，要求补 L1/L2 文件 |

判断方法：
- 看扩展名 → L1 直接进第二步；`.netlist.json` → 走 scripts/netlist_json.py（本地，见下）；**给的是目录 → 预检会自动扫出里面的工程清单**（或主动 `python scripts/un_mcp.py designs <目录>`）
- **KiCad 单独给 .net 文件不行**（实测：上游只认工程入口）——改给 .kicad_pro，解析器自动用旁边的 .net
- PDF 用 `python scripts/pdf_probe.py <file.pdf>` 探测文本层：有 refdes/net label 结构 → L2；纯图片 → L3（pymupdf 装在专用 venv 时脚本自动切换，无需手动换解释器）
- L3 输出固定话术："这个文件无法做引脚级识别（扫描版/图片）。请在 EDA 里导出：Altium→Smart PDF 或原理图工程打包 .PrjPCB+SchDoc；KiCad→导出 PDF（File>Export>Schematic PDF）或给 .kicad_pro 工程。"

## 第二步：L1 全量解析（命令面在分册）

先用 `overview` 拿工程速览（器件数、网络数、主控候选），再按问题选命令：

| 你要什么 | 命令 | 细节 |
|---|---|---|
| 这工程有多少件、主控是哪个 | `scripts/un_mcp.py overview <design>` | [分册 A](references/netlist-commands.md) |
| 某个网络连了谁 | `scripts/un_mcp.py xnet <design> --net <网名>` | 同上 |
| 某个器件每个脚接哪 | `scripts/un_mcp.py comp <design> U1` | 同上 |
| 哪些器件没接（NC / 单脚悬空） | `scripts/un_mcp.py erc <design> --triage` | 同上，含三分法降噪 |
| 两个版本图纸差在哪 | `scripts/un_mcp.py vdiff <design> <A> <B>` | 同上 |
| 按型号/网名模糊找 | `scripts/un_mcp.py search <design> --nets/--by mpn --pattern` | 同上 |

**判据**（比命令更重要）：

- **xnet 输出按 MPN 聚合**：`components_by_mpn` 里同型号同连接的器件合成一条，`refdes` 是数组。
  只看第一个就断言「漏器件」是错的——这一条踩过。
- **报数字必须带来源**：报器件数/网络数时同时说文件来源与「本结果来自确定性解析，不是目测」。
- **解析器只负责取数，判断留给模型**：ERC 的 `--triage` 只是降噪三分法，不等于结论。

## 第三步：L2 PDF 预读

```bash
python scripts/pdf_probe.py board.pdf            # 探测：文本层有无、refdes/net label 命中数、页数
python scripts/pdf_probe.py board.pdf --dump out.md   # 导出逐页文本摘要（按 refdes 聚合）
```

输出规范：结论中要明确声明 PDF 结果仅含文本标签、不含连通性，需引脚级连接请提供原格式工程（中文环境用上述中文提示，其他语言用等价表述）。逐页 refdes 统计用来回答"这板子大概什么结构、第几页是电源"，为后续深查定位页码。

## 定位：大模型的手和眼

**本 skill 只做"识别"——把设计文件变成大模型能查的结构化数据。不做"判断"**：
- ❌ 不做审查结论（"这个设计有问题/没问题"）——判断是大模型拿着本 skill 喂的数据自己下的
- ❌ 不内置审查规则库 / CRC 检查单 / 评审 checklist
- ❌ 不做"评分 / Go-No-Go / 合规结论"类输出
- ✅ 只做：解析（网表）、查询（器件/网络/连通性）、枚举（ERC/variant/DNS 原始事实）

**给大模型（Agent 使用者）的分工说明**：本 skill 输出的所有数据都是**确定性解析结果**（解析器直读，非推理）——这就是你的"眼睛"；`scripts/un_mcp.py`/MCP 工具就是你的"手"，查什么都行。拿到数据后怎么审、下什么结论、按什么标准判，是你（大模型）的职责，与本 skill 无关。ERC 结果只是**解析器视角的机器事实**（如"这根网只挂了一个脚"），不是审查结论；对事实的工程解读由你完成。

### 审查功能去留：定案不做（2026-10-21 评估结论，终态）

- **判断依据**：PCA10056 实测 6/6 审查场景均可由本 skill 供给事实（5/6 一步到位），两个缺口（符号不画 NC 脚 / 不能按功能猜网名）均有确定性替代路径（datasheet 引脚总数 − 网表脚数、引脚反查优先）——**事实供给已覆盖审查需求，不需要规则库**。
- **结论**：审查判断永远归大模型；本 skill 不做、也不再扩展任何审查类能力（规则库/checklist/评分/Go-No-Go 一律不做）。已建的 `erc --triage` 属于**确定性事实降噪**（把显然无意义的 single_pin 分流），不算审查，保留。
- **后续迭代范围**：只做"手和眼"的深化——格式覆盖、解析健壮性、查询命令丰富度。谁再提"给 skill 加审查规则"，把这段甩过去。

## 第四步：数据输出（识别完交给大模型判断）

按用户问题组合上面工具，输出固定结构：
- **结论先行**：先答用户问的（"这信号连到哪"/"这页有什么"）
- **证据表**：引脚级数据直接引用网表字段（器件 refdes、pin、net）
- **下一步建议**：给出可直接执行的后续查询命令

### 审查场景的标准打法（2026-10-21 实测 6 场景校准）

大模型拿本 skill 做审查时，按场景选路径。核心经验：**引脚反查优先于网名猜测**。

| 审查场景 | 标准打法 | 供给完整度 |
|---|---|---|
| 电源域去耦配置 | `xnet --net VDD_xxx` 拉全网节点 → 逐个 `comp` 查 value | ✅ 容值+数量全出 |
| 天线/时钟匹配网络 | `xnet --net <天线/晶振网>` → 看每器件 pin→net 拓扑 + value | ✅ 含串并关系 |
| I2C/SPI 上拉配置 | **不要猜网名**：先 `comp <主控>` 找 SCL/SDA 引脚 → 拿 net → `xnet` | ✅ 电阻值+模拟开关配置位全出 |
| USB/接口防护 | 引脚反查（D+/D-）或 `xnet` → ESD 器件/测试点是否在位 | ✅ |
| 晶振/时钟源配置 | `xnet` 追 XL1/XL2 类网络 → solderbridge 配置位状态 | ✅ 含 SB 通断 |
| NC/未使用引脚 | `comp <主控>` 列全引脚 + `erc --triage` 的 single_pin + **外部 datasheet 引脚表对照** | ⚠️ 见下方 gap 说明 |

**两个已知 gap 与缓解（2026-10-21 评估实锤）**：
1. **NC 审查**：原理图符号常常不画 NC 脚（实测 PCA10056 的 U1 74 脚里 0 个带 NC 名），skill 只能回答"每个连了的脚连到哪"，回答不了"哪些脚没用"。缓解：大模型拿 datasheet 引脚总数 - 网表出现的脚 = 未用脚集合，再逐个看处理方式。
2. **网名发现**：按功能语义搜网名不可靠（搜 `I2C` 空手而归——实际网名是 `SCL/SDA`；搜 `USB` 找不到——实际是 `D_P/D_N`）。网名是设计者随手起的。缓解：审查场景一律走**引脚反查**（`comp` 主控 → 引脚名/网络 → 追查），或 `list_nets` 全量枚举后人肉识别。

### ERC 结果的降噪（解析器职责，判断留给大模型）

`scripts/un_mcp.py erc <design> --triage` 只做**数据降噪**——把 ERC 的 single_pin 原始 finding 分成三桶，输出的是"分好类的原始事实"，不是结论：

| 桶 | 分类依据（纯事实） |
|---|---|
| ① 无意义 | KiCad `unconnected-` 前缀网（解析器自己标记的未连接脚） |
| ② 模块/连接器对侧单脚 | 挂在 Module*/J/CN 连接器 refdes 上的单脚网（客观拓扑特征） |
| ③ 其余 | 不满足①②特征的，原样留给大模型判断 |

实测校准数据（供大模型参考的先验）：CM5 载卡 126 个 single_pin → ③桶 0 个；PCA10056 的 2 个③桶追踪后实为 DNS 去耦（去耦电容在 variant 里被跳过）。**③桶和大模型的工程解读是什么关系，由大模型定**——本 skill 不替它下"正常/异常"的结论。

**variant / BOM 装配对比**（多 variant 设计）：

```bash
python scripts/un_mcp.py variants <design>                     # 列全部 variant
python scripts/un_mcp.py vdns <design> <variant> [--type R]    # 该 variant 的 DNS（不贴装）清单
python scripts/un_mcp.py vdiff <design> <variantA> <variantB>  # 两个 variant 的器件/DNS diff
```

实测：LAUNCHXL-CC1310 `Standard` variant → `vdns` 报 13 个 DNS（Value 标记型，`dns:true` 来自 query/list）。**注意边界**：官方文档实锤 CIS variant-only 的未贴装器件（如 R13 的 0Ω variant-only DNI）在 `list_components` 分组里**不带 dns 标志**，但 `query_component` 单查 R13 返回 `dns:true, manufacturer:"DO NOT MOUNT"`——所以 **vdns 清单数可能少于实际 DNI 数**，关键器件一律用 `query_component` 复核，不拿 vdns 当唯一依据。

ERC 原始 finding 的直译（事实对照，供大模型解读时用）：

| ERC finding | 直译（机器事实） |
|---|---|
| `net.single_pin` | 网络只挂了一个脚 |
| `net.unnamed` | 网络是自动命名（NetC3_2 这类局部名） |
| `skipped.dns` | Do-Not-Stuff 跳过数：当前 variant 有 N 个器件未贴装 |

## 支持与不支持

| 支持 | 不支持 |
|---|---|
| Altium .PrjPCB + .SchDoc（多页/harness/端口/总线连接） | .PcbDoc / .kicad_pcb / Gerber / ODB++（PCB 布局，另行选型） |
| Cadence OrCAD .DSN（含 CIS variant / Do Not Stuff） | LTspice .asc / TINA / Qucs（无显式网表或小众，判引导） |
| **Cadence .dat 三件套（自研 scripts/cadence_dat_parse.py，实测 BeagleBone）** | EAGLE ≤5 二进制 .sch（拒识，引导重存 XML） |
| KiCad .kicad_pro / .kicad_sch（.net 旁路免 kicad-cli，实测） | 扫描版 PDF / 图片 / 手绘（硬拒，不 OCR 硬猜） |
| **Eagle 6+ .sch XML（自研 scripts/eagle_parse.py，实测 Pi_Wedge）** | 立创EDA 原理图侧引脚级（v4 符号几何在云端系统库，本地工程不内嵌——导线级网络可给） |
| **立创EDA Pro .eprj3 / .esch2 / .epcb2 / .eprj2（自研解析器；eprj2=v4 主格式 SQLite，PCB 侧 pad→net 引脚级实测）** | .netlist.json 的 netlistHash 强校验（上游 JS canonicalization 未复现，只做软校验） |
| **.netlist.json 通用网表（L1-J 本地查询，纯 Python；export round-trip 实测）** | 加密 .DSN 无密码时（支持解密但密码须用户提供） |
| 矢量 PDF 文本层预读（L2） | EMC/SI/热分析（用 pcb-emc-guard 知识类技能） |
| ERC 电气规则检查 | BOM 成本/供货分析 |

## 补充核查：三方引脚核对 / 物理属性 / 网络标签（只读脚本）

详细 schema、判定代码与样例见 `references/pin-threeway-and-labels.md`，脚本 `scripts/pin_threeway_check.py`（纯标准库，`Read-Only / Headless`）：

```bash
python scripts/pin_threeway_check.py --selftest
python scripts/pin_threeway_check.py audit --spec examples/pin_threeway_spec_clean.json --refdes Q1
python scripts/pin_threeway_check.py physical --netlist examples/physical_labels_sample.netlist.json --format json
python scripts/pin_threeway_check.py labels --netlist examples/physical_labels_sample.netlist.json --format json
```

三条纪律：
1. **三方核对（符号引脚号 ↔ 封装焊盘号 ↔ 手册脚位）**：SOT-23 C/B/E 类脚序差异必须按**字母功能名映射**（B→B、C→C、E→E 或 G/D/S），不按数字 1→1 默认对应；**A6 强制显式目标**，必须传 `--refdes` 或显式 `--all`，否则退出码 2；未给 `datasheetPins` 一律记 `UNVERIFIED`，不判通过。
   - **退出码纪律（P0-1）**：`audit` 默认 `0` 仅表示 `errorCount=0`；只要 `unverified` 非空状态即为 `CONDITIONAL_UNVERIFIED`，有 WARN 时默认退出码也可能是 0，**禁止只凭 rc=0 宣称三方核对通过**。CI/放行门禁加 `--strict`，此时出现 ERROR、WARN 或任一 `unverified` 项即返回 `1`。
2. **物理属性检查 ≠ ERC**：封装字段为空（`PHY-FOOTPRINT-EMPTY`）、重复 JSON 键等放在独立 `physicalPropertyCheck` 区块输出，不混入 ERC 结果。
3. **网络标签是看不见的导线**：同名网络标签电气上相连，图面无可见导线不代表未连接；连通性核对必须按网络名展开成员引脚，不能只看走线。

## 已知边界（诚实清单）

- **KiCad 已实测**（cm5-minima 载卡）：有工程旁导出的 .net 时直接解析成功（本机无 kicad-cli 也能跑）；U1=LIS3DH 引脚级正确；ERC 126 个 single_pin 经三分法全部归位（63 个 unconnected NC + 63 个 CM5 模块对侧单脚，0 个需人工确认）
- **Cadence .DSN 已实测**（MULTIO）：解析/ERC 正常；list_components 需带 `{"type":"U"}` 参数（type 必填）
- **Cadence .dat 三件套（pstxnet/pstxprt/pstchip）MCP 不支持** → 用自研 `scripts/cadence_dat_parse.py`（连通性完整）；但 CIS variant 的未贴装信息不写入 .dat——**variant 问题必须拿 .DSN**，只有 .dat 时 DNS 判据只剩 Value 标记一种
- **加密 OrCAD .DSN**：设 `UNIVERSAL_NETLIST_DSN_PASSWORD_FILE`（密码文件路径，每行一个密码）或 `UNIVERSAL_NETLIST_DSN_PASSWORD`（单密码）环境变量后重跑即可——脚本 spawn/子进程继承环境，密码只从环境读取，不进工具调用/输出/日志（上游承诺）。典型报错 `Password-protected OrCAD design: set ...` 或 `No password ... opens this OrCAD design`（给的密码全不对）
- **DesignError 防线**：设计级错误（缺 .net/文件损坏/加密没密码）会 exit 2 并透出解析器原文+处置清单——**绝不会显示"器件总数 0"**；若看到 0 器件+正常退出，是版本过旧，更新脚本
- **KiCad 网名带页路径前缀**（如 `/CM5/BT_nDis`），query_xnet 必须带全前缀，先 `search_nets` 拿精确网名再查
- 扫描版 PDF / 图片 / 手绘（硬拒，不 OCR 硬猜）
- 密码保护的 OrCAD 设计：读环境变量取密码（见 universal-netlist docs/password-protected-designs.md）
- **Cadence CIS variant 设计必须选 variant**：声明了 variant 的 .DSN 拒收 `<Default>`，要先 `list_designs` 看 `design_variants` 再传 `design_variant` 参数
- **立创EDA 原理图侧连通性（2026-10-21 二次修订，CLI 实测）**：实际创建/保存过的工程符号几何**完整内嵌**在 esch2（PART/PIN 块）——scripts/lceda_parse.py 已实现引脚级连通性推导（PART/PIN/LINE 并查集分网 + NETFLAG 网名），与官方 Protel 网表逐脚对账一致；未命名网（$1N2 类）用 WIRE 组 id 代名。仅 example 工程类（引用系统库未保存几何）退化到导线级。PCB 侧 PAD_NET 引脚级不受影响
- **.netlist.json（L1-J）**：schema v1/v2 均可读（结构相同）；netlistHash 软校验（未复现上游算法，不阻塞）；xnet 串联穿透为保守规则（0Ω 类 + L/FB/FL 前缀两端器件），关键结论回 MCP 复核；普通 JSON（无 universalNetlistSchemaVersion）直接拒
- **单独 .SchDoc/.kicad_sch**：MCP 经 .PrjPcb/.kicad_pro 发现工程，单页文件预检拒给（root .kicad_sch 例外可试）；预检失败时脚本给出同目录工程线索
- 本 skill 是**识别底座（手和眼）**：只输出解析事实，不输出审查判断——审查结论由大模型基于本 skill 提供的数据自行得出

## 排错

| 症状 | 处置 |
|---|---|
| 给的是目录 | 预检自动扫出同目录工程清单+designs 指引；或主动 `designs <目录>` |
| 查网名报 "Net 'X' not found" | 查询 miss：用 `nets` 列全部或 `search --nets --pattern <关键词>`；KiCad 网名带页路径前缀要带全 |
| 查器件报 "Component 'X' not found" | 查询 miss：`components` 列全部或 `search --by refdes --pattern <前缀>` |
| 给 .net 报预检失败 | 正确行为：.net 不能单独喂，改给同目录 .kicad_pro（实测纠偏，上游只认工程入口） |
| MCP 工具不可用 | 脚本三通道自动选（native/npx）；或走 L1-J：`scripts/un_mcp.py export` 导出后 `scripts/netlist_json.py` 本地查；或 CLI 降级 `npx -y @intelligentelectron/universal-netlist@2.0.2 export-json ...` |
| 启动报"找不到 universal-netlist 启动方式" | 三通道全失败：装 native 二进制（release 下载并核 sha256，无 Node 依赖）或装 Node 20+ 让 npx 进 PATH |
| design 预检失败（不存在/单独 .SchDoc/乱扩展名） | 脚本已给精确指引：补 .PrjPcb（会同目录线索）、`designs` 发现工程、或对照支持格式清单 |
| list_components 报 "No components with prefix '*'" | 这是**前缀自发现的探测手段**，正常；真要列器件用 `components` 子命令（省略 --type 自动全量） |
| list_components 报 "Missing required parameter: type" | type 必填且无通配——别直接 call list_components，用 components/search 子命令 |
| export 失败（exit 1） | 解析器命名第一个缺陷：通常是文件损坏或非完整工程（如只给单页 .SchDoc） |
| scripts/netlist_json.py 报"普通 JSON 不是 Universal Netlist" | 文件缺 universalNetlistSchemaVersion——不是导出格式；用 `scripts/un_mcp.py export <design>` 从原格式重新导出 |
| 解析退出码 1 | stderr 有解析器报错，通常是文件损坏或非完整工程（如只给了单个 .SchDoc 没给 .PrjPCB）→ 引导用户补工程文件 |
| xnet 报 -32602 "expected string, received undefined at net_name/pin_name" | 参数名写错了：是 `net_name` 和 `pin_name`（pin_name 格式 `REFDES.PIN`），不是 netName / refdes+pin |
| list_components 报 type undefined | `type` 参数必填：`{"type":"U"}`（按 refdes 前缀过滤） |
| query_xnet 报 "Net ... not found"（KiCad） | KiCad 网名带页路径前缀（`/CM5/BT_nDis`），必须带全；先 `search_nets` 拿精确网名 |
| Cadence 报 "<Default> refused"（声明了 variant 的设计） | 该设计必须选具体 variant：先 `list_designs` 看 `design_variants`，把名字传进 `design_variant` 参数 |
| 传 .dat 报 "Unsupported design file format" | MCP 不支持 .dat——用 `scripts/cadence_dat_parse.py`（同目录三件套一起给） |
| 报 "defines design variants [...] Pass design_variant" | 多 variant 设计（Altium Not-Fitted 分组 / CIS）：查询命令加 `--variant <名字>`；名字见报错原文或 `variants <design>` |
| 报 "Password-protected OrCAD design" | 加密 .DSN：设 `UNIVERSAL_NETLIST_DSN_PASSWORD_FILE`（每行一个密码的文件）或 `UNIVERSAL_NETLIST_DSN_PASSWORD`，重跑即解 |
| 报 "No password ... opens this OrCAD design" | 给的密码全不对：核对密码文件内容/编码（1-255 可打印 ASCII） |
| .sch 报"不是 EAGLE 6+ XML" | .sch 扩展名多工具共用：看文件头判源——二进制=EAGLE≤5（重存）；`(kicad_sch`=KiCad legacy（本 skill 不吃 legacy，转 .kicad_pro）；LTspice/TINA=不支持 |
| 大模型要审查结论 | 本 skill 只给数据不给判断——审查逻辑是大模型自己的职责 |
| KiCad 报找不到 kicad-cli | 设 KICAD_CLI_PATH 环境变量；或工程旁有导出的 .net 时可自动识别（实测 cm5-minima 无需 kicad-cli） |
| PDF 探测显示 0 命中 | 大概率扫描版 → 走 L3 话术 |
| npx 首次跑卡住 | 在拉固定版本包（@2.0.2），等；或先 `npm install -g @intelligentelectron/universal-netlist@2.0.2` |
| 命令行传 JSON 参数报解析失败 | Windows 下 JSON 参数**不能以 `^` 开头**（被 cmd 当转义符吃掉，如 `{"pattern":"^SWD"}`）；改用不含 `^` 的 pattern 或改用文件传参 |
| Python subprocess 调脚本找不到文件 | 传 **Windows 风格路径**（`盘符:\project\...`）；Git Bash 的 `/路径/...` 形式会被 Windows Python 解析成错误盘符路径而失败 |

## 写入回读与工具风险纪律（A1 / A13 / A15）

- **风险标签（A15）**：`pin_threeway_check.py` 为 `Read-Only / Headless`（只读 spec/网表并输出报告）；带 `--out` 的解析导出命令为 `Local-File-Write`；调用 `node`/`npx` 的外部接口脚本属 `Open-World`（依赖外部运行时与包下载）。
- **A1 写后回读步骤**：解析脚本带 `--out` 写出网表/报告 JSON 后，必须重新打开该 JSON 文件确认可解析且顶层对象非空（可用 `python -c "import json,sys;d=json.load(open(sys.argv[1],encoding='utf-8'));assert d" <输出文件>` 校验），再作为下游 `pin_threeway_check.py` 的输入。
- **A13 外部运行时预检**：调用依赖 `node`/`npx` 的通道前先跑 `python -c "import shutil; d={k:bool(shutil.which(k)) for k in ('node','npx')}; print(d); assert all(d.values())"`；若返回 False，列出缺失运行时项与 `nextStep`（安装 Node.js LTS 并确认 PATH），不得在未就绪时宣称通道可用。
## Gotchas（踩坑实录）

> 以下条目均来自本技能真实测试断言与既有规则行为，非推测；复现依据见对应测试文件。

- **失效**：跑 `pin_threeway_check.py audit` 不带 `--refdes` 也不带 `--all`，以为默认扫整板  
  **绕法**：A6 纪律强制显式目标，未指定目标会直接报参数错误退出码 2；批量全板核对须显式加 `--all`。
- **失效**：看到物理属性/封装检查 `PASS_CHECKED_ITEMS` 就当 ERC 通过，或 datasheet 引脚缺失也判全过  
  **绕法**：物理属性与 ERC 分离输出（`ercResult` 固定为 null，绝不代表 ERC 结果）；缺 `datasheetPins` 时状态为 `CONDITIONAL_UNVERIFIED` 并列入 `unverified`。
- **失效**：看到两个同封装位号报 `PT-SAME-PKG-PINOUT-DIFF` 就直接判设计错误  
  **绕法**：同封装不同引脚映射（如 SOT-23 三极管不同厂家脚序）先列为 WARN 差异提示，须结合数据手册与脚序表确认，只有字母键控/功能冲突才判 FAIL（`PT-LETTER-MAP-CONFLICT`）。

- **失效**：上游 `universal-netlist@2.0.2` 改了工具 schema（`design`→`schematic`、`type`→`prefix`，改名 `list_schematics`/`query_xnet_by_*`，且默认分页 50 条），调用方仍发 v1 参数时在 `path-npx` 通道报 `MCP error -32602: Missing argument "schematic"`，连缺 `.net` 根因也被掩盖成参数错（B1–B4/F1 实测）；改完源码未同步本机安装目录时 J 组同步检查全红。  
## 能力边界

- **明确不做**：三方引脚核对与物理属性检查不等于 ERC 通过（物理属性区块 ercIncluded 固定为 false）；不自动替代原理图设计签字或保证网络标签隐含连接语义无误。
- **已知限制**：缺少 datasheetPins 或封装映射输入时只能给出 CONDITIONAL_UNVERIFIED；同封装不同脚序差异仅作 WARN 提示，最终须对照原厂数据手册确认。
- **证据强度**：新增只读核对脚本经 6 项本地测试与变异测试 [实测]；上游 vendor 组件许可见 THIRD_PARTY_NOTICES.md，本技能未经第三方审核，不宣称已审核。
