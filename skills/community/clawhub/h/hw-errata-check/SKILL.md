---
displayName: 芯片勘误与硅版本核对
name: hw-errata-check
version: 1.0.0
allowed-tools: Read, Bash, Glob, Grep
description: Search chip errata by part number and silicon revision, scan C/C++ code for errata trigger patterns, and import vendor errata CSV/JSON with schema validation. Never claims a chip is unaffected when revision is unknown.
examples_en:
  - What silicon errata apply to ESP32-C6 and are there LP SRAM access hazards
  - Does hardware ECDSA verify or P-384 on ESP32-P4 have known errata
  - Scan this C driver against chip errata trigger patterns
license: MIT-0
---



# 芯片勘误与硅版本核对

SVD 和寄存器手册写的是「芯片应该怎么工作」，勘误表（Errata Sheet）写的是「这颗硅版本实际哪里不照做」。
SVD 解析工具再准也查不出硬件验签假阳性、LP SRAM 指令乱序死锁或低温时钟不起振。
本技能做三件事：按型号+硅版本查勘误、扫描 C/C++ 代码里的勘误触发模式、把自整理 CSV 转成可校验的勘误库。

**核心诚实边界**：内置种子库只收录 7 条总纲点名的高危勘误（未逐条回原厂最新 PDF 复核），
**未命中绝不等于这颗芯片没勘误**。严肃项目请导入原厂完整勘误表转换的 JSON 库（见下文）。

## 快速开始

先跑离线自测（退出码 0 表示脚本正常）：

```bash
python scripts/errata_check.py --selftest
```

查型号勘误（不给 `--rev` 时全部标 `REVISION_REQUIRED`，不会替你假设版本）：

```bash
python scripts/errata_check.py query --chip ESP32-C6
python scripts/errata_check.py query --chip ESP32-P4 --rev 1
```

扫描代码里的勘误触发模式、校验外部完整库：

```bash
python scripts/errata_check.py scan --code examples/esp32p4_crypto.c --chip ESP32-P4 --rev 1
python scripts/errata_check.py validate --db examples/full_errata_db.json
python scripts/errata_check.py query --chip ACME-M3 --rev A0 --db examples/full_errata_db.json
```

## 输出分桶怎么读

`query` 返回四块，含义不能混：

| 字段 | 含义 | 给用户的说法 |
|---|---|---|
| `matched` | 型号匹配且 revision 未排除（或 `affected_revs="all"`） | 列出 ID、标题、workaround；若 `revStatus=REVISION_REQUIRED` 必须提醒补硅版本 |
| `broadScopeUnconfirmed` | 库里 `chips=["*"]` 的条目（如种子 `CLK-8588` 低温 32kHz 内部 RC 不起振） | **型号适用性本身未确认**，只说「这类问题在部分芯片存在勘误，需查本型号原厂表」 |
| `otherRevision` | 显式 `affected_revs` 列表不含当前 `--rev` | 仅作参考，提醒确认 revision 来源是否可靠（读 eFuse 还是只看丝印） |
| `limitations` | 库覆盖范围与词法扫描限制 | 必须如实保留，不能删成「该芯片无勘误」 |

`silicon revision` 怎么查：优先读芯片内部 eFuse / 版本寄存器（软件可读、反映真实硅版本）或官方 JEDEC ID 版本位；
封装顶面丝印代码须对照原厂丝印规范换算，不能只凭批次日期猜。

## 内置种子库条目速览（均摘自总纲，未逐条复核原厂最新 PDF）

| 勘误 ID | 芯片 | 问题 | 严重度 / workaround 要点 |
|---|---|---|---|
| `CPU-3.3` | ESP32 | DPORT 连续写丢写 | 高：避免背靠背写不同 DPORT 寄存器，必要时插屏障/读回 |
| `RES-3.1` | ESP32 | 上电随机看门狗复位 | 高：核电源斜率与去耦、查复位原因流程 |
| `RES-3.8` | ESP32 | Deep-sleep 唤醒随机看门狗复位 | 高：查 RTC 域保持与唤醒启动时序，做低温批次压力测试 |
| `CPU-206` | ESP32-C6 | 写 LP SRAM 指令乱序死锁 | 严重：按原厂条目加同步/屏障或改存放段 |
| `CLK-8588` | `["*"]`（型号范围未确认） | 32 kHz 内部 RC 低温不起振 | 高：低温优先外部 32.768 kHz 晶振/有源时钟，或加回退时钟策略 |
| `ECC-893` | ESP32-P4 | P-384 点乘报错仍返回成功，**总纲记录无 workaround** | 严重：不能只信返回码，须独立结果校验/验签或换不受影响方案 |
| `ECDSA_DS-836` | ESP32-P4 | 无效签名误报 valid | 严重：硬件验签不得单独作信任根，加独立软件复核 |

更多阈值与字段约束见 `references/errata-workflow.md`。

## 导入原厂完整勘误表（推荐）

内置种子不够做项目签核。把原厂勘误表整理成 CSV（列名：`id,chips,title,severity,affected_revs,code_patterns,workaround`），转换并保存：

```bash
python scripts/errata_check.py from-csv --csv examples/vendor_errata.csv --out my_vendor_errata.json
python scripts/errata_check.py query --chip ACME-M3 --rev A0 --db my_vendor_errata.json
```

- 多值字段（`chips`、`affected_revs`、`code_patterns`）只用英文分号 `;` 分隔；`code_patterns` 里的正则可以用 `|` 表示「或」，不会被拆散。
- `affected_revs` 填 `all` 表示所有硅版本，填 `A0;B1` 表示只命中列出的版本。
- 也可以直接手写 JSON（结构同 `references/seed_errata.json`），先用 `validate --db <路径>` 校验重复 ID、必填字段与正则语法。

## 常见问题

- **Q：脚本说 `matchedCount: 0`，是不是这颗芯片就没坑？**
  A：不是。只说明当前这份 JSON 库里没有匹配项；内置库只有 7 条种子，必须回原厂 Errata Sheet 核对全量。
- **Q：代码扫描报了 `ECC-893` 命中，是不是产品一定有安全漏洞？**
  A：命中只是源码里出现了 `secp384r1`/`ecdsa_verify` 等字符串。还要看实际调的是硬件加速还是纯软件实现、跑在哪颗料、硅版本几版，按 `workaround` 人工定性。
- **Q：我改进了 workaround 或找到了原厂 PDF 链接，写在哪？**
  A：写进自定义 JSON 对应条目的 `workaround` 字段并加自己的来源备注字段（如 `datasheet_rev`），用 `validate` 确认格式后通过 `--db` 使用；不要手改内置种子冒充官方复核结果。
- **Q：支持多文件目录扫描吗？**
  A：`scan --code` 针对单个源文件；扫目录时可先用 Glob 找出 `.c/.h` 文件后逐个调用，或写几行循环调 `scan_code()`。

## 勘误库导入回读与风险标签（A1 / A15）

- **风险标签（A15）**：`query`/`list`/`scan`/`validate` 及不带 `--out` 的 `from-csv` 均为 `Read-Only / Headless`；`from-csv --out` 写出 JSON 库为 `Local-File-Write`。
- **A1 转换回读闭环**：`from-csv` 带 `--out` 转换出勘误库后，必须立即回读校验再投入使用——先跑 `python scripts/errata_check.py validate --db <输出库路径>` 确认 `valid: true`，再跑 `list --db <输出库路径>` 核对 `entryCount` 与预期条数一致。若 `valid` 为 false，该库不可用于检索结论。
## Gotchas（踩坑实录）

- **坑：不问硅版本就下结论「老勘误早修了，不用管」。** 同型号不同批次可能混用 A0/B1 硅片。
  **绕法**：未给 `--rev` 时输出 `revisionRequired=true` 且所有条目 `revStatus=REVISION_REQUIRED`，提示用 eFuse 实测。
- **坑：把 `chips=["*"]` 的低温 32kHz RC 勘误当成目标芯片已确认缺陷，制造恐慌。**
  **绕法**：脚本把 `chips=["*"]` 单独放进 `broadScopeUnconfirmed` 桶，汇报时必须说「型号适用性待原厂表确认」。
- **坑：CSV 里用 `|` 分隔正则列表，把正则的「或」也切碎了。**
  **绕法**：`from-csv` 只按英文分号 `;` 切分数组和正则列表，正则内部可以安全写 `A|B`。
- **坑：不指定 `--chip` 扫代码，把别的芯片专有宏名匹配报成当前项目风险。**
  **绕法**：`chip=None` 时只扫 `broad` 条目；跑扫描务必传 `--chip`，跨型号同名外设也要结合宏定义上下文人工核对。

## 输入数值契约与严格模式（2026-12-29 增补，未升版本）

- **非有限值一律拒收**：外部/自定义勘误库 JSON 里的裸 `NaN` / `Infinity` 与 `1e999` 指数溢出，在 `load_db` / `validate` 读入层拦下，退出码 **2**、错误消息带 `[E_NONFINITE_INPUT]`；内置种子库与官方核验库同样走这道校验。
- **`--strict`（M1 同标准）**：结果仍含未判定项时退出码由 0 变 1。判据：`revisionRequired`（未给硅版本）、`broadScopeUnconfirmed`（宽泛型号未确认条目）、`matched[].revStatus=REVISION_REQUIRED`，或 `scan` 有待人工复核命中。默认行为不变；子命令前后都可放。
- 回归：`tests/test_nonfinite_guard_20261229.py`、`tests/test_strict_exit_code.py`。

## 能力边界

- **明确不做**：不替代芯片原厂最新 Errata Sheet 的逐条全量核对，不保证代码无 bug；不做 SVD 字段合法性核验（归 embedded-register-verify）；把 pdf-candidates 关键词抽取行未经人工复核直接并入勘误规则库；保证种子与核验库覆盖某芯片全部勘误。
- **已知限制**：内置种子勘误库仅 7 条示例种子且尚未回原厂 PDF 逐条复核，覆盖范围有限；未提供硅版本（revision）信息时相关条目标 REVISION_REQUIRED 而不能确认触发与否；代码扫描只识别配置的触发模式，静态匹配可能漏报或误报；verified_errata.json 的 28 条来自 ES0340 Rev17、ES0182 与 ESP32-S3 v1.4 三份固定版本文档，厂商后续可能发布新版勘误表；旧 7 条总纲遗留种子仍未逐条回 PDF 复核，查询结果须按 source_tag 区分两档证据。
- **证据强度**：检索、revision 过滤、扫描与 CSV 导入逻辑经本地测试 [实测]；种子条目为示例数据未经原厂文档逐条回核，未经第三方审核，不宣称已审核；官方核验库 28 条经页码/原文回验与 schema validate 0 问题，勘误全测试 11 项 [实测]；综合证据含本地实测 [实测] 与总纲/原厂文档整理 [基线]（官方核验条目已附页码与 PDF sha256），除原厂文档外未经第三方审核，不宣称已审核。

## 深化扩展（2026-12-29 源码增补，未升版本）：官方核验勘误库与 PDF 候选预检抽取

- **双档勘误库分离（不污染旧 `load_db()` 语义）**：`references/seed_errata.json` 仍为原 7 条总纲遗留种子（`source_tag=seed_from_outline_unverified_pdf`）；新增 `references/verified_errata.json` **28 条**经官方 PDF/详情页逐页核验条目（`source_tag=official_pdf_verified`）：
  - ST `ES0340 Rev 17`（10 条，`STM32F103xC/D/E` 等 9 个精确订货号）：带官方 PDF URL、PDF sha256、正文页码与逐 revision `A/P/N/-` 状态表；
  - ST `ES0182`（10 条，`STM32F405/407` 精确订货号）：含仅 `Rev.A` 受影响（`affected_revs=["A"]`）等真实逐版本分叉；
  - 乐鑫 `ESP32-S3` 官方 `v1.4` PDF/详情页（8 条：`CACHE-126`/`RTC-126`/`ANALOG-160`/`LCD-239`/`USBOTG-4289`/`RMT-176`/`TOUCH-100`/`ADC-183`）：带官方 `Y` 版本列与详情页影响版本徽章核对。
  - `code_patterns` 只取该小节正文真实出现的寄存器/外设字面词作保守线索，命中仍不等于触发勘误。默认 `query`/`scan` 不传 `--db` 时合并两库并逐行带 `source_tag`，可用 `--legacy-only` / `--verified-only` 切换；传 `--db` 时仍只查指定文件。

在本技能目录执行的复核命令（纯离线返回 0）：

```bash
python scripts/errata_check.py verified --chip STM32F103RE --rev Z
python scripts/errata_check.py validate --db references/verified_errata.json
python scripts/errata_check.py pdf-candidates --text examples/errata_pdf_sample.txt
```

- **`pdf-candidates`（PDF/文本候选抽取辅助，A13 预检 + A1 回读）**：`--text` 用纯标准库离线抽取疑似勘误段落（含寄存器候选 token）为 `reviewed=0` / `UNREVIEWED_CANDIDATE` CSV；`--pdf` 先经 `pdf_extractor_preflight()` 检查 `pdftotext` 或 `pymupdf` 是否可用，预检不过直接返回退出码 **2** 与 `status=NOTRUN_TOOL_MISSING` + `nextStep`，绝不假装抽取；指定 `--out` 写 CSV 后自动重读核对行数。所有候选在人工核对原文、revision 与规避条件并改写后，仍须 `from-csv` + `validate` 才可入库。

