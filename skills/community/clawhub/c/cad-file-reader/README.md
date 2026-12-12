# CAD 图纸识图与证据提取（cad-file-reader）

> **[English](./README.en.md) | [中文](./README.md)**


本地运行的 CAD **识图与证据提取** Skill：直接解析 DWG/DXF/DWT 与 PDF 图纸，不需要 AutoCAD，默认本机处理；未经用户明确范围、字节与同意，不把图纸字节交给云端模型、在线 OCR/转换或第三方服务。

定位：识图与证据工具，不替代设计审查、清单计价、翻样下料、结算或规范条文解释。
身份透明：这是 AI 助手调用的工具型 Skill，不伪装成任何人物或外部产品。

## 本版新增：0.62.2（相对 0.62.0）

0.62.2 是发布候选修补版，先修复“能安装但跑不起来”的入口断点：

1. **Python 3.9 兼容**：`scripts/cad_coords.py` 去掉 PEP 701 嵌套 f-string，避免系统 Python 3.9 直接语法失败。
2. **发布包启动器补齐**：SkillHub 轻量包保留算量模块实际调用的 13 个 shell 环境入口（`cad_scan`、`cad_statesync`、`cad_measure`、`cad_landscape_geometry`、`convert_dwg` 等），避免“包能装、下游全废”。
3. **打包口径修正**：`tools/build_skillhub_pack.py --zip-out` 先改写包内文档与 manifest，再打包产物目录；manifest `scripts` 逐个核对实物存在。

以下三条是 0.62.0 的主体能力，仍保留：

1. **自检不再把「没测」显示成「通过」**。`real_dwg_regression` 没给 `--manifest` 时恒跳过，旧版报告照样写 `ok: true`。现在 `ok` 要求「无失败且无跳过」，跳过即 `PARTIAL`；退出码只看失败（`--strict` 时严格），避免无 manifest 的环境里自检永远返回 1。
2. **比例尺正则有唯一出处**。此前 18 处定义、7 种写法，`\d{1,4}` 把 `1:20000` 静默截成 `1:2000`——错 10 倍而数值看着完全合法。现在统一 `packs/_common.json` 两个定义（宽松版 / 锚定版），19 个 pack 用 `extends` 声明继承，改一处全 pack 生效。
3. **补上面积与坐标越界**。`cad_scan --with-area` 输出闭合多段线面积（含 bulge 圆弧，外凸加、内凹减），纯鞋带公式会把圆形构件算成内接多边形；`cad_coords` 对「全部坐标 < 1000（图纸局部坐标）」和「> 1e7（超常用投影带）」给出显式提示，JSON 与报告同步。

测试 364 条（本轮新增 3 条发布态回归），0 回归。

## 0.59–0.60：天正(TCH)图纸的读图前闸门

拿到一张图先别急着解析，`cad_tch 图 --gate` 用几十毫秒（实测 26–49 ms / 5.1 万对象，不转格式、不改原图）回答三件事：**是不是天正图、丢了什么、下一步怎么办**。退出码 `4` = 天正图，`0` = 普通图。

关键是**分档给结论，不一律要 T3**：

| 图的样子 | 闸门结论 | 为什么 |
|---|---|---|
| 总图，99% 天正对象是标注/文字 | 转 DXF 捞标高坐标即可，**不用找对方要 T3** | 墙线本来就是普通线条，几何不缺 |
| 平面图，只有几个天正标注 | 直接读，丢的就是这几个标注 | 占比 <1%，影响有限 |
| 建筑图，73% 是墙体/门窗/柱 | **要 T3** | 构件全在天正私有参数里 |

判出要 T3 之后，`--env` 再花约 1 ms 只读探测本机装了什么，把结论翻成**这家软件的具体菜单**：天正「文件布图 → 图形导出」或 `PLZJ` 批量、浩辰「文件 → 天正转换」（`TXDC`）、CAD 快速看图「文件 → 天正转 T3」、中望需建筑版并加载 `swr_ArchCore.zrx`。**AutoCAD 与 ODA 明确标"转不了"**——它们不认天正对象，推它们等于让人白折腾。一个都没装才退回"找出图方要"。

一条不能省的边界：**显示缓存为空时，几何真的不在文件里**。26 张真实图（建施/结施/水/暖/电/总图）抽样，带缓存的为 0，所以换格式、自研解释器、换 CAD 都不会多出构件——要按构件算量只能走 T3。第三方转出的 T3 请先量一处已知尺寸核对比例。

## 能做什么

- **流式解析** DWG/DXF/DWT：图层、文字、块、图框、几何、构件编号、关键词。
- **专业识图候选**（18 个专业包）：建筑、结构、塔吊布置、总图场地、安装、电气（含消防/弱点/智能化）、钢结构、市政、给排水暖通、精装修、幕墙、人防、预制装配、桥梁隧道道路、桩基基坑边坡、门窗楼梯保温防水、防火无障碍绿建。
- **园林景观识图**：苗木图例/乔灌地被候选、铺装闭合域轻量候选、设计院图例快速校准、DWG 块名净化与 `--dwg-dxf-fallback` 自动转 DXF 复扫；全部 `final_quantity=false`。
- **长度/面积/体积测量候选**：每条 `final_quantity=false`，不冒充工程量。
- **规范/图集元数据定位**、图层/块语义、图纸变化对比、PDF 识图（本机类型分流 + 本地 OCR）。
- **大图低内存扫描**、证据缓存、局部解析；Markdown / JSON / CSV / Excel / Word 输出。
- **统一候选契约** `cad-file-reader/v0`：证据坐标、置信度分层（confirmed/inferred/review）、复核原因。
- **契约流固化（红线）**：DWG/DXF 只由本技能 `cad_scan`/`cad_contract` 解析一次生成契约；算量/碰撞技能只消费契约 JSON，不各自重复解图。`CODEX_DIRECT`/`CAD_ALLOW_DIRECT` 默认不设；仅回归/调试可显式开启。

## 安装（三平台一条命令）

依赖：Python 3.10+；解析库随完整包自带，或由轻量包一条命令补齐到本包 `vendor/`，不污染系统环境。

macOS：

```bash
cd "$CODEX_HOME/skills/cad-file-reader"
python3 scripts/run_cad.py setup --dry-run   # 先看平台/依赖清单
python3 scripts/run_cad.py setup             # 缺 vendor 时用公共 PyPI 补齐到 vendor/
```

Windows（PowerShell 或 CMD 均可，内部统一转发 Python）：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -DryRun   # 只检测
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1           # 安装+doctor 摘要
```

Windows SkillHub 轻量包（万一 `.cmd` 缺失，可直接用纯 Python 入口）：

```bat
python scripts\setup_win.py --dry-run   # 只检测
python scripts\setup_win.py             # 安装/校验 vendor + 后端指引
```

Linux (Debian/Ubuntu 优先，fedora/dnf 已备注等价包)：

```bash
cd "$CODEX_HOME/skills/cad-file-reader"
python3 scripts/run_cad.py setup_linux --dry-run   # 只打印，不安装系统包
python3 scripts/run_cad.py setup_linux             # 缺系统依赖时用 apt 安装后补齐 vendor
# 已有系统依赖时可跳过 apt：SKIP_APT=1 python3 scripts/run_cad.py setup_linux
```

完整包（已内置 vendor，macOS/Linux 通常无需执行安装器）：

```bash
cp -R cad-file-reader "$CODEX_HOME/skills/"
# 可选：普通环境缺 numpy 时
python3 -m pip install numpy
# 可选（内存看门狗平台回退，Windows 主路径）：缺少时内存闸降级为协作式超时
python3 -m pip install psutil
```

SkillHub 轻量包（纯文本合规包，不含二进制 vendor）：

```bash
cd "$CODEX_HOME/skills/cad-file-reader"
python3 scripts/run_cad.py setup   # 等价旧路径；内部转发 scripts/setup.py，缺依赖用公共 PyPI 补齐
```


### lis-skill-bus 契约联动（CAD 单用可降级，算量链必须安装）

先装 lis-skill-bus（SkillHub slug：`lis-skill-bus`；GitHub：`lisong2003-lgtm/lis-skill-bus`），
装完运行安装器 `python install_py.py --apply`；Windows SkillHub 版无 `.cmd` 时统一用
`python scripts/cad_statesync.py push/pull`。CAD 独立识图可不装 bus；bus 缺失时只保留
`$HOME/.codex/skills/.skillbus/state.json` 兜底。进入土建/安装/装饰/园林/钢结构算量链时，
bus 是必需契约桥，缺失应停止并提示安装，算量技能不得自行解图。

## Windows 使用（新增 .cmd 入口）


Windows 用户请先运行：

```bat
scripts\setup.cmd        # 依赖自举：检查/提示补齐 vendor
scripts\deps_check.cmd   # 依赖自检（复用 pyboot 检查）
scripts\doctor.cmd       # 环境体检，一条命令看能力分档
```

之后即可像 macOS/Linux 一样使用（内部统一转发到 `scripts/run_cad.py`）：

```bat
scripts\cad_scan.cmd   图纸.dwg --only 墙,柱 --format json -o 扫描结果
scripts\read_cad.cmd   图纸.dwg
scripts\convert_dwg.cmd 图纸.dwg --out 图纸.dxf
scripts\cad_validate.cmd 候选.json
scripts\cad_batch.cmd   图纸目录 --out 台账 --recursive
scripts\demo.cmd        # 简明演示（扫描内置样例）
```

全部 **63 个命令**都有 `.cmd`，与 `scripts/*.sh` 一一对应；覆盖率由 lint 强制——任一 `.sh`
没有同名 `.cmd` 即报 ERROR（`NO_WIN_LAUNCHER`），发布前不可能漏。

`.cmd` 由 `.sh` **生成**，不手写：新增命令只加 `.sh`，然后重跑生成器，

```bat
py -3 tools\gen_windows_launchers.py           :: 生成/更新全部 .cmd
py -3 tools\gen_windows_launchers.py --check   :: 只校验有没有漏（发布前跑一次）
```

生成物是纯 ASCII + CRLF、无 BOM——Windows 控制台默认 cp936，混进 UTF-8 中文注释或 BOM
会让首行被吞。

**首次运行会自动装本平台的 vendor，不用先手工准备**。轻量包不带 `vendor/`：`vendor\ezdwg\_core`
是按平台编译的原生扩展（macOS 是 `.so`，Windows 要 `.pyd`），沿用别的平台那份会报 `ImportError: DLL load failed`。
所以第一次执行任意命令会自动 `pip install --target vendor`，之后不联网。

需要手动装或要离线部署时：

```bat
scripts\install_vendor.cmd        :: 重装本平台 vendor（macOS/Linux 用 python3 scripts/run_cad.py install_vendor）
scripts\deps_check.cmd            :: 确认两个 vendor 包都能 import
set CAD_AUTO_SETUP=0              :: 关掉自动安装（想自己管控依赖时）
```

## 平台支持矩阵

支持 macOS / Windows 10 及 11 / Linux x86_64，功能一致由统一 Python 入口承接；差异仅在启动脚本后缀（macOS/Linux 用 `scripts/*.sh`，Windows 用 `scripts/*.cmd`）与可选后端安装命令。

> **SkillHub 轻量包不含 `.cmd`**：该平台按扩展名拒收批处理文件。Windows 直接用 `py -3 scripts\run_cad.py <名>`，或跑一次 `py -3 tools\gen_windows_launchers.py` 在本地生成（认 `.py` 来源，无需 `.sh`）。见 `docs/windows-quickstart.md`。

| 能力 | macOS | Windows 10/11 | Linux x86_64 |
|---|---|---|---|
| DXF / DWT 流式解析 | ✅ 直接支持 | ✅ 直接支持 | ✅ 直接支持 |
| DWG 流式解析（ezdwg） | ✅ 随包/补齐 | ✅ 随包/补齐 | ✅ 随包/补齐 |
| DWG→DXF 复扫（LibreDWG/ODA） | ⚠️ 可选后端（dwg2dxf/ODAFileConverter） | ⚠️ 可选后端（ODAFileConverter） | ⚠️ 可选后端（dwg2dxf/ODA） |
| PDF 矢量文字坐标（pdftoppm） | ⚠️ 可选 `poppler` | ⚠️ 可选 `poppler`/conda | ✅ 系统包或 `poppler-utils` |
| PDF 扫描 OCR（tesseract / ocr_image / pdf-inspector） | ⚠️ 可选 OCR 引擎 | ⚠️ 可选 OCR 引擎 | ⚠️ 可选 OCR 引擎 |
| 18+1 类专业识图候选 | ✅ | ✅ | ✅ |
| 测量候选（长度/面积/体积） | ✅ | ✅ | ✅ |
| qto-project/v1 五件套联动 | ✅ | ✅ | ✅ |
| 批量识图台账（Excel） | ✅ | ✅ | ✅ |
| 内存看门狗 | ✅ `resource`+psutil 回退 | ✅ psutil 主路径 | ✅ `resource`+psutil 回退 |
| 统一自检 `self_test` | ✅ | ✅ | ✅ |
| 环境体检 `doctor` | ✅ | ✅ | ✅ |

> `⚠️` 表示该平台需要额外安装可选后端才能完整开启对应档位；缺后端时不影响其余能力，`scripts/doctor.cmd|doctor.sh` 会给出该项最小修复命令。三平台 CI（`.github/workflows/cad-xplatform.yml`）在 GitHub Actions 上持续跑 setup→lint→pycompile→self_test→doctor。

### 安装步骤对比

1. **macOS**：`python3 scripts/run_cad.py setup`（缺 vendor 时自动补齐）；默认后端 LibreDWG/ODA 可选装。
2. **Windows 10/11**：PowerShell 执行 `powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1`，或 SkillHub 轻量包用 `python scripts/setup_win.py`；日常入口用 `.cmd`。
3. **Linux x86_64**：`python3 scripts/run_cad.py setup_linux`（apt/dnf/yum 自动适配；已有系统依赖可用 `SKIP_APT=1`）。

### 常见问题（FAQ）

- **Q：Windows 命令提示符没有 bash，能用吗？**
  A：能。Windows 全部提供 `.cmd` 入口（`scripts\cad_scan.cmd` 等），内部统一转发到 `python scripts/run_cad.py`，不需要 Git Bash 或 WSL。
- **Q：Windows 打印中文 JSON 乱码（cp1252）？**
  A：入口已切换为 Python + UTF-8；若仍遇终端编码问题，在 `cmd` 执行 `chcp 65001` 或设置 `PYTHONUNBUFFERED=1`/`PYTHONIOENCODING=utf-8`。
- **Q：三平台 `self_test` 内容一样吗？**
  A：是同一套脚本与样例，CI 在 ubuntu/windows/macos-latest 各跑一遍；平台噪声（内存峰值、路径分隔符、时间戳）有白名单，核心字段一致。
- **Q：Linux glibc 或 macOS 架构限制？**
  A：macOS 支持 Intel 与 Apple Silicon（纯 Python + 可选后端按平台探测）；Linux 面向 x86_64 主流发行版，Python 3.10+。
- **Q：装不上 psutil 会坏吗？**
  A：不会。内存看门狗自动降级为协作式超时，并在 doctor 中提示。
- **Q：完整包自带 vendor 吗？**
  A：GitHub 完整包与轻量包都**不含** vendor 二进制以规避平台差异；首次使用运行 `python3 scripts/run_cad.py setup`（macOS/Linux）或 `scripts\setup.cmd`（Windows）即可补齐到本包 `vendor/`，可离线校验 SHA-256。

## 环境体检（doctor，只读）

一条命令看当前机器能直接处理哪些、缺哪些（DXF/DWG/PDF 矢量/扫描 OCR/测量/算量联动
分别分档为 可用 / 需外部转换 / 需OCR引擎 / 不可用），并把每项缺失的最小修复命令与
DWG 转换后端说明一并给出。**只读，不自动安装、不联网。**

```bash
python3 scripts/run_cad.py doctor --out-dir .      # 写 doctor-report.json + doctor-report.md 并打印摘要
python3 scripts/run_cad.py doctor --json-only       # 机器可读 JSON 打到 stdout
python3 scripts/run_cad.py doctor --md-only         # 人类可读 Markdown 打到 stdout
```

- 档 0：当前机器可用/缺失能力分档。
- 档 1：每项缺失的最小修复命令（优先本技能自带 `python3 scripts/run_cad.py setup`、`install_vendor.sh`、`ensure_runtime.sh`）。
- 档 2：DWG 缺少 LibreDWG(dwg2dxf)/ODAFileConverter 转换后端时的下一步（可用 `cad_scan.sh --dwg-dxf-fallback` 先试）。

## 契约流固化与 ODA 兜底

**契约流红线**：DWG/DXF 只由本技能（`cad_scan`/`cad_contract`）解析**一次**形成 `cad-file-reader/v0` 契约；土建/安装/装饰/园林算量、跨专业碰撞检查默认只消费契约 JSON，不重复自行解图。`CODEX_DIRECT` 与 `CAD_ALLOW_DIRECT` 默认不设；算量入口仅回归/调试可用显式逃生口。

遇到 ezdwg/libredwg 无法直接解码的特殊 DWG 变体，固定走 **ODA 副本转 DXF → `cad_scan --dwg-dxf-fallback` 复扫**。发布文档不记录真实项目路径、图号或实测计数；真图清单与回归证据放在技能包之外管理：

```bash
# ① 只复制副本，禁止覆盖/修改原图
cp "/path/to/source/图纸A.dwg" work/oda-src/
cp "/path/to/source/图纸B.dwg" work/oda-src/

# ② ODA 只允许在副本目录上转换
"/Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter" <输入目录> <输出目录> "ACAD2018" "DXF" "0" "1" "<文件.dwg>"

# ③ 对转换出的副本 DXF 做回读复扫（副本 DXF ≠ 图纸原件证据）
python3 scripts/run_cad.py cad_scan work/oda-out/<名>.dxf \
    --dwg-dxf-fallback --with-geom \
    --format json -o work/oda-out/<名> \
    --detail-json work/oda-out/<名>_detail.json
```

- 副本安全校验：转换前后比对原件与副本 SHA-256；DXF 属副本转换产物，不能作为原图字节证据。
- `final_quantity=false` 顶层不破：以上仍为识图/测量候选，不输出最终工程量、造价或结算结论。
- 真实图纸回归只输出脱敏计数与状态，不把路径、图号、图纸内容或项目名称写进发布包。


## 统一自测/回归闭环（python3 scripts/run_cad.py self_test）

一条命令把「环境体检 + 全量自测 + schema/契约校验 + 样例与坏文件回归」跑完，
输出 doctor / self_test / 回归三合一报告（JSON + Markdown）；带 `--manifest` 时
再串起真实 DWG 回归。

```bash
python3 scripts/run_cad.py self_test                              # 三合一报告写到当前目录
python3 scripts/run_cad.py self_test --manifest 真图清单.json      # 加真实 DWG 回归
python3 scripts/run_cad.py self_test --out-dir /tmp/cad-selftest --report-json r.json
python3 scripts/run_cad.py self_test --json-only --skip-unit      # 快速跑，JSON 打到 stdout
```

- 第 1 段：`doctor.py` 环境体检（档 0/1/2 能力与最小修复命令）。
- 第 2 段：`unittest discover` 全量自测（用例数以本次 self-test 报告为准）。
- 第 3 段：`schemas/*.schema.json` 轻量 JSON Schema 校验（随包内置，不依赖
  jsonschema）对 `examples/qto-sample` 样例做正/负向不变量校验，并用
  `cad_validate.sh` 校验全部 v0 契约样例。
- 第 4 段：`scripts/generate_sample.py` 现场生成样例 DXF 后 `cad_scan` → contractize →
  `cad_validate.sh` 契约校验。
- 第 5 段：坏文件不变量（空文件 / 坏魔数快速失败 <5s）。
- 第 6 段：可选真实 DWG 回归（`run_real_dwg_regression.py`），缺清单则记
  `skipped`，不影响其它段结论。
- 任一非跳过段失败时退出码为 1，禁止发布。

## 跨平台 CI 与不可回归 lint

- GitHub Actions：`.github/workflows/cad-xplatform.yml` 在 ubuntu / windows / macos 三个平台跑
  setup（含可选 psutil）→ `scripts/pyboot.py --version` → `scripts/lint_cross_platform.py`
  （含 vendor 探测）→ py_compile → `self_test --json-only` → `doctor --json-only`。
- 本地复现：`python3 scripts/lint_cross_platform.py scripts/`（退出码 0 = 无 ERROR；
  WARN 仅提示）。`--vendor-check` 允许仓库存在 darwin `.so`，其它平台缺 darwin 二进制不报错。
- 约束：业务脚本出现 `/opt/homebrew`、`/Applications`、`.venv/bin`、`brew`、`osascript`、
  `setrlimit/RLIMIT_*`、裸 `resource.getrusage`、`SIGALRM`、`SIGKILL` 且没有平台分支保护
  会被判 ERROR；跨平台 helper（pyboot/platform_paths/safe_timeout/mem_guard）命中为 WARN。
- 改动边界：不改 `cad-file-reader/v0` / `qto-project/v1` 契约，不重写解析与算量逻辑。

## 批量识图台账（python3 scripts/run_cad.py cad_batch）

按目录批量扫图，输出候选级识图台账 Excel（黄底标出需人工复核行）+ `自检汇总.md`。
复用现有 `cad_scan` 做单图解析，不新写整套引擎；每张图独立运行，单图失败/缺输入只记入台账，不中断整批。

```bash
# 批量扫图：默认输出 outdir/识图台账.xlsx + outdir/自检汇总.md
python3 scripts/run_cad.py cad_batch 图纸目录 --out 输出目录 --glob "*.dwg;*.dxf" --recursive

# 断点续跑：按源文件 SHA-256 跳过已成功图
python3 scripts/run_cad.py cad_batch 图纸目录 --out 输出目录 --glob "*.dwg;*.dxf" --resume

# 单目录/多文件混合、配缓存
python3 scripts/run_cad.py cad_batch 图纸A.dwg 图纸目录/ --out 台账 --glob "*.dxf" --recursive --cache-dir /tmp/cad-cache
```

- Excel `识图台账` sheet：每候选一行，含 `复核原因 / 证据坐标 / 来源文件` 列；`review_required`、置信度<0.5、复核原因非空的行黄底。
- 每张图一个 `汇总·图名` sheet 与一个 `图纸汇总` sheet：列出 候选人 / 复核人（需复核数）/ 缺口。
- `自检汇总.md`：逐图列出 可交付 / 需人工复核 / 失败跳过 / 缺输入，并附 sha256 与契约文件路径。
- 每图契约写入 `outdir/_contract/<图名>.json`（`cad-file-reader/v0`，逐候选 `final_quantity=false`），可继续用 `python3 scripts/run_cad.py cad_validate` 校验。

## 可靠性策略

- **快速失败**：`cad_scan / read_cad / convert_dwg` 先跑 `scripts/cad_preflight.py` 预检。
  空文件、<1KB、魔数错误（非 AC#### / DXF-SECTION / %PDF-）<5 秒直接跳过并写明原因，不假装转换成功；
  DWG 版本不在支持列表时报“不支持的 DWG 版本”。
- **批量跳档**：`cad_batch.sh` 单图失败只写 `自检汇总.md` / `_state.json` 的缺口/失败原因，不中断整批；
  加密 DWG、不支持版本、超时、内存看门狗终止都会被明确翻译后记录。
- **PDF 复核截图**：`cad_pdf_ocr.sh --out-dir 输出` 会把可疑 PDF 页/OCR 失败页/低置信区块截图
  输出到 `输出/_review/<图名>-p<页码>.png`，并生成 `_review/index.json`。可用 `--no-review` 关闭。
- 保持 `cad-file-reader/v0` 契约不变，`python3 scripts/run_cad.py cad_validate` 校验继续通过。

## 快速开始（30 秒见结果）

```bash
python3 scripts/run_cad.py demo                       # 用内置样例 DXF 跑一次完整识图，展示首屏 JSON
python3 scripts/run_cad.py cad_scan 图纸.dwg --only 梁,板,柱,墙 --cluster 1500 --format md -o 图纸扫描
python3 scripts/run_cad.py cad_scan 图纸.dwg --with-mtext --with-geom --detail-json 详情.json --format all -o 图纸扫描
python3 scripts/run_cad.py cad_measure 详情.json --out-dir 测量候选
```

SkillHub 轻量包不含 `.dxf` 样例，`python3 scripts/run_cad.py demo` 会用 `scripts/generate_sample.py` 现场还原内置样例后继续。

## 五件套联动端到端示例（qto-project/v1）

在同一个项目目录里跑「识别 → P1 → P2 → P3 → 校验」，**不要求五件全装**；缺专业会占位，不阻断体系。

```bash
# 1) 建联动项目，--recognized 支持一次多个量算专业（已识别/要接入的）
SKILL_DIR/cad-file-reader/scripts/qto_project.py init 项目A \
  --project 示例项目 --building 1#楼 \
  --recognized tujian-suanliang anzhuang-suanliang zhuangshi-suanliang yuanlin-suanliang

# 2) 把你的识图结果包装进各专业识别层（base + 各量算专业）
SKILL_DIR/cad-file-reader/scripts/qto_project.py wrap 1#楼识图.json \
  --specialty cad-file-reader --project 示例项目 --building 1#楼 \
  --out 项目A/识别/cad-file-reader/1#楼__cad-file-reader__20261019.json
# …量算专业同理（--specialty tujian-suanliang / …）

# 缺识图但已登记的专业可补占位：
SKILL_DIR/cad-file-reader/scripts/qto_project.py placeholder 项目A \
  --specialty zhuangshi-suanliang --project 示例项目 --note "本轮未出图，待装饰识图"

# 3) P1 算量联动登记：有既有量算结果用 --quantity 附着（仅登记，final_quantity=false）
SKILL_DIR/cad-file-reader/scripts/qto_p1_link.py --project-dir 项目A \
  --specialty tujian-suanliang --quantity 土建量算.json --draft-type 物资计划
SKILL_DIR/cad-file-reader/scripts/qto_p1_link.py --project-dir 项目A --specialty anzhuang-suanliang

# 4) P2 汇总 + P3 交叉核对
SKILL_DIR/cad-file-reader/python3 scripts/run_cad.py qto_p2_summarize --project-dir 项目A
SKILL_DIR/cad-file-reader/python3 scripts/run_cad.py qto_p3_clash --project-dir 项目A

# 5) 项目级校验：qto 契约 + 识别层完整性 + regression_pass/precision_note 分开统计
SKILL_DIR/cad-file-reader/python3 scripts/run_cad.py qto_validate 项目A --report-json 项目A/validate-report.json
```

产物落在：`.qto/project.yaml`、`识别/<专业slug>/`、`算量/<专业slug>/`、`汇总/<key>__汇总__<date>.json|csv`、`汇总/<key>__交叉核对__<date>.json|csv`。全链路只登记与汇总，不计算最终工程量。

## 使用指引

- 全部命令入口与专业路由见 `pack-index.md`（默认入口表）。
- 能力边界矩阵见 `CAPABILITIES.md`。
- 版本变更见 `CHANGELOG.md`。

## 边界

- 只输出识图、证据、语义/拓扑/变化候选和测量候选（固定 `final_quantity=false`）。
- 不做设计合规审查、清单计价、结算审计或规范条文解释。
- 不输出最终工程量、材料量、造价或结算量。
- 自动提取不能替代设计单位、翻样、清单编制和正式授权规范全文。
- 算量交给专项 skill（土建 → tujian-suanliang，装饰/安装 → 对应专项）。
- 公司项目路径、内部结果和规范全文不得进入技能发布内容。

## 许可

本包文档与脚本采用 CC BY-NC-SA 4.0。第三方解析库许可见 `NOTICE.md`。
