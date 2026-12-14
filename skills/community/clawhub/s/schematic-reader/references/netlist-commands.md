# 分册 A：Netlist 命令全集（universal-netlist 通道）

`un_mcp.py` 的 11 个工具、17 条常用命令、三通道选择规则、输出规范，全在这一册。

**为什么单独成册**：命令参数变化快（工具升级就变），主文档只留「按问题选命令」的索引，
具体参数在这里查。否则每次升级都要改主文档，改漏了就变成错文档。

## 先看通道怎么选

**启动通道（脚本自己选，不用人管）**：native 二进制（`%LOCALAPPDATA%\universal-netlist\bin\universal-netlist-windows-x64.exe`，无 Node 依赖）→ managed npx → PATH npx。native 安装：PowerShell 跑 `irm https://raw.githubusercontent.com/IntelligentElectron/universal-netlist/main/install.ps1 | iex`。另外 WorkBuddy 若已启用 universal-netlist 连接器，也可以直接调 MCP 工具（同等能力）。

## 命令面

**stdio 客户端脚本命令面：**


```bash
python scripts/un_mcp.py tools                              # 列 11 个工具
python scripts/un_mcp.py designs <目录>                      # 发现工程
python scripts/un_mcp.py overview <design>                  # 工程速览：器件统计+主控候选+电源网络（认识一块板子的第一步）
python scripts/un_mcp.py nets <design>                      # 列全部网络
python scripts/un_mcp.py components <design>                # 器件全量清单（省略 --type 即全量；前缀自发现，不漏件）
python scripts/un_mcp.py components <design> --type R       # 按 refdes 前缀过滤
python scripts/un_mcp.py comp <design> U1                   # 单器件全引脚+MPN+描述
python scripts/un_mcp.py xnet <design> --net VDD_nRF        # 按网名追连通链
python scripts/un_mcp.py xnet <design> --pin U1.H23         # 从引脚追连通链
python scripts/un_mcp.py search <design> --nets --pattern "^SWD"      # 网名正则
python scripts/un_mcp.py search <design> --by mpn --pattern "TPS"     # 器件字段搜（refdes/mpn/description/value）
python scripts/un_mcp.py erc <design>                       # ERC 电气检查（原始输出）
python scripts/un_mcp.py erc <design> --triage              # ERC + single_pin 三分法降噪（推荐）
python scripts/un_mcp.py variants <design>                  # 列 variant
python scripts/un_mcp.py vdns <design> <variant>            # 该 variant 的 DNS 清单
python scripts/un_mcp.py vdiff <design> <A> <B>             # 两 variant diff
python scripts/un_mcp.py export <design> [out.json]         # export-json：批量查询前先导一次 → 转本地 netlist_json.py（毫秒级）
python scripts/un_mcp.py call <tool> --design <d> --args '{"json":...}'   # 通用入口（兜底任何工具）
```

**design 预检已内建**：路径不存在 / 单独给 .SchDoc（提示同目录 .PrjPcb）/ 乱扩展名（给支持格式清单）→ 精确指引，不裸栈。

**list_components 前缀自发现**：type 必填且无通配——脚本用 `type:"*"` 触发一次报错，从 `Available prefixes: [...]` 解析该设计的真实前缀全集再遍历（实测 PCA10056 16 个前缀含 FID/BAT，KiCad CM5 含 H/M/MODULE/USB）。**静态前缀表永远补不齐，别手写死**。

**Cadence .dat 三件套（OrCAD 第三方网表包）——自研解析器，MCP 不支持：**

拿到的是 `pstxnet.dat` + `pstxprt.dat` + `pstchip.dat`（三个同目录，OrCAD "Export Netlist" 产物，没有 .DSN 时用）：

```bash
python scripts/cadence_dat_parse.py <目录或pstxnet.dat>              # overview：网/节点/器件统计
python scripts/cadence_dat_parse.py <路径> nets [--pattern VBUS]     # 网络清单
python scripts/cadence_dat_parse.py <路径> comp U5                   # 器件全引脚+PART_VALUE
python scripts/cadence_dat_parse.py <路径> xnet --net VBUS           # 网络连通成员
python scripts/cadence_dat_parse.py <路径> search --by mpn --pattern AM335
python scripts/cadence_dat_parse.py <路径> erc                       # single_pin 确定性枚举
```

- 连通性主体是 pstxnet.dat（FILE_TYPE=EXPANDEDNETLIST，NET_NAME→NODE_NAME→引脚号+功能名），**引脚级完整，L1 级置信度**
- 实测 BeagleBone Black 官方网表：312 网/1710 节点/385 器件；AM3358 的引脚功能名（AIN0-7/MDC/DDR_A13）直接可读
- **边界**：三件套不含 CIS variant/DNS 装配信息（那在 .DSN 里）——variant 相关问题必须拿 .DSN

**Eagle（EAGLE 6+ XML）——自研解析器：**

```bash
python scripts/eagle_parse.py <板.sch>                # overview
python scripts/eagle_parse.py <板.sch> nets [--pattern GP]
python scripts/eagle_parse.py <板.sch> comp JP1       # 器件引脚+deviceset
python scripts/eagle_parse.py <板.sch> xnet --net SDA
python scripts/eagle_parse.py <板.sch> search --by value --pattern LM
python scripts/eagle_parse.py <板.sch> erc            # single_pin 枚举
```

- EAGLE 6.0 (2011) 起 .sch 为 UTF-8 XML，`nets/net/segment/pinref` 显式连通性，**L1 级置信度**（实测 SparkFun Pi_Wedge v12：28 器件/20 网，SDA→JP3.11/JP8.SDA 引脚级正确）
- **.sch 扩展名多工具共用**（KiCad legacy / OrCAD / LTspice / TINA）——脚本看文件头判源，非 Eagle XML 给精确拒识话术
- EAGLE ≤5 二进制：拒识，引导用 Eagle/Fusion 重存 XML 或 KiCad 导入转 .kicad_pro
- **LTspice .asc：不做**——画布格式无显式网表，恢复连通性要几何重建，成本/受众不成比例（判"引导"：导出 SPICE netlist 或转其他格式）

**立创EDA（EasyEDA Pro）——独立解析器，不依赖 universal-netlist：**

```bash
python scripts/lceda_parse.py <工程.eprj3>     # 文件夹工程：索引+各页器件/网线/网名
python scripts/lceda_parse.py <页.esch2>       # 单页原理图
python scripts/lceda_parse.py <板.epcb2>       # PCB：PAD_NET 直接给 pad→net 表（24 pads → GND/VCC 实测通过）
```

- `.eprj3` 是官方开放格式（JSON 索引 + JSON-line 文档），本脚本直接解析，输出 L1.5 级（器件+Designator+DeviceName+网名+导线拓扑）
- `.eprj`（SQLite 单文件，老格式）**本包不解析**（上架包不含 vendor/ 源码）——需自备开源 easyeda-pro-analyzer（MIT）起 MCP 后走 MCP 通道
- 引脚级连通性：原理图符号在系统库，本机没装立创EDA时不可得——已标注，不硬猜；PCB 侧 PAD_NET 无此限制

**L1-J：.netlist.json 本地查询（纯 Python，无 MCP/Node/npx）**——universal-netlist 的开放导出格式，任何工具产出的 `.netlist.json` 都能查；也是 `export` 子命令导出后做批量查询的落地路径：

```bash
python scripts/netlist_json.py overview <file>              # 工程速览（含 NC/single_pin 统计）
python scripts/netlist_json.py nets <file> [--pattern I2C]  # 列全部网络（可正则过滤）
python scripts/netlist_json.py components <file> [--type R] # 器件清单
python scripts/netlist_json.py comp <file> U1               # 单器件全引脚（NC 脚直接列出=回答"哪些脚没用"）
python scripts/netlist_json.py xnet <file> --net VDD        # 追连通链（穿透 0Ω/电感/磁珠，保守规则见下）
python scripts/netlist_json.py xnet <file> --pin U1.H23     # 从引脚追
python scripts/netlist_json.py search <file> --nets --pattern "SCL|SDA"
python scripts/netlist_json.py search <file> --by mpn --pattern "TPS"
python scripts/netlist_json.py erc <file>                   # single_pin/NC/未命名网 事实枚举
python scripts/netlist_json.py nc <file> [refdes]           # NC 引脚枚举（配 datasheet 总脚数=未用脚集合）
```

口径说明（与 MCP 的差异，用的时候要声明）：
- **--format json**：`erc`/`nc` 支持（--format json 给结构化 JSON，适合程序化消费）；overview/xnet/search 恒为 text——机器可读优先走 `un_mcp.py export` 导出后直接读 .netlist.json 原文件
- **xnet 穿透是本地保守实现**：只穿透 value 为 0Ω 类（0/0R/0Ω/0ohm）或 refdes 前缀 L/FB/FL 的两端器件；MCP 规则可能更宽，关键结论回 MCP 复核
- **netlistHash 软校验**：上游 canonicalization（JS 侧）未复现，哈希不符只 warning 不阻塞；完整性以 universal-netlist 加载为准
- schema 结构硬校验：缺 `universalNetlistSchemaVersion`/nets/components 直接拒（防拿普通 JSON 冒充）

MCP 工具面（11 个，2026-10-20 全部实测通过）：

| 工具 | 用途 |
|---|---|
| `list_designs` | 目录下发现工程（含 design_variants） |
| `list_components` / `list_nets` | 器件/网络总览 |
| `search_nets` / `search_components_by_refdes|mpn|description` | 正则搜索（大小写不敏感） |
| `query_component` | 单器件全引脚连接 + MPN/厂商/描述 |
| `query_xnet_by_net_name` / `query_xnet_by_pin_name` | **信号追踪主力**：穿透串联元件的完整连通链（参数名是 `net_name` / `pin_name`，格式 `REFDES.PIN`） |
| `run_erc` | 电气规则检查：single_pin/未命名网络/名字空格冲突等，按 errors/warnings 分组，Do-Not-Stuff 自动跳过 |

CLI 降级（没有 Python 或脚本不可用时）：`npx -y @intelligentelectron/universal-netlist export-json <design> [out.netlist.json]` → .netlist.json（schema v2），之后用 netlist_json.py 查；`un_mcp.py export <design>` 已封装此路径（native/npx 自动选）。

**批量查询标准打法**：MCP 每次查询都重启会话（实测单次约 5.4s，含全工程解析）——一次 `export` 导出 `.netlist.json`，之后全部走 `netlist_json.py` 本地查询（毫秒级），结果与 MCP 同源同数（实测 PCA10056：344 器件/236 网络双边一致）。

**⚠ 多 variant 设计的 export 边界（2026-10-21 NanoESP32 实锤）**：export-json CLI 导出的 .netlist.json **不含 DNS/variant 标记**（指定 --design-variant 与默认导出逐字段相同）——**谁不贴装（DNS/DNI）的结论只能走 MCP 查询通道**（`vdns`/`comp --variant`）；export 只用于连通性/器件清单批量查。单 variant 设计无此问题。

**xnet 输出按 MPN 聚合**：`components_by_mpn` 里同型号同连接的器件会合并成一条，`refdes` 是数组、`total_count` 是数量（如 `["C7","C8","C12"] count:3`）——**不要只看第一个 refdes 就下结论说"漏器件"**，取数要遍历整个 refdes 数组。

输出规范：报器件数/网络数 + 文件来源 + "本结果来自确定性解析器，引脚级数据可信"。
