---
name: cad-drawing-convert
displayName: CAD图纸转换
description: "Convert DXF drawings to print-ready PDF locally: white background, monochrome, custom DPI, multi-layout, layer filtering, CJK fonts and watermark, plus everyday PDF and Office conversion."
version: 1.1.6
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
examples_en:
- "Convert this DXF drawing to a monochrome landscape A4 PDF"
- "What changed between these two drawing versions?"
- "Batch convert all DXF files in this folder into one deliverable PDF"
---



# CAD 图纸转换

DXF 图纸转 PDF（白底黑线、可黑白、可调 DPI），外加一套 PDF/Office 日常互转。全部本地执行，文件不出本机。

## 何时使用

- 拿到 `.dxf` 图纸要转 PDF 打印、存档、发人（没有装 AutoCAD 的机器也能转）
- 拿到的是 `.dwg`：也支持——脚本自动调用本机 ODA File Converter（免费）转成 DXF 后走完整流程，批量模式也吃 `*.dwg`。未安装 ODA 会拦截并给下载指引：
  https://www.opendesign.com/guestfiles/oda_file_converter
- 图纸要黑白打印（`--monochrome`）
- 图纸要转 SVG 矢量图（网页/文档内嵌，无限缩放不糊）或 PNG 图片
- 转换前想先看图纸概况（`dxfinfo` 体检：图层、实体、字体风险）
- 批量合并/拆分/抽取 PDF 页
- PDF 转 Word、提取文本、导出图片、生成 PPT
- PDF 里的原生表格转 Excel
- Word/Excel/PPT 转 PDF（本机需有 Office 或 LibreOffice）
- 多张图片合成一个 PDF、文本生成 PDF

## 何时不用

- **DWG 但 ODA 未装**：DWG 会被直接拦截并提示先装 ODA File Converter（见上"何时使用"），此时按指引进安装或先让用户手动转 DXF
- **PDF 后处理加水印**：`--watermark` 只在 CAD 渲染出图与拼版时叠加，给现成 PDF 后加文字水印不在能力范围（PDF 密码保护用 `pdfencrypt`，读取加密源用 `--password`）
- **扫描版 PDF 提表格**：没有文字层，让 AI 多模态直接读图更准
- **图纸内容识别**（抽位号、设备表、图例）：用图纸识图类技能，本技能只管转格式
- **已装 wpscli 的常规办公转换**：wpscli（金山官方）排版引擎质量更好，优先它。本技能的价值在断网环境、涉密图纸不出本机、零账号零付费、以及多布局/黑白/纸张级输出控制

## 快速开始

首次使用先跑内置自检（纯标准库，不依赖 ezdxf/pypdf 等第三方包），确认入口与参数分发正常，并列出本机可选依赖安装情况：

```bash
python scripts/cad_convert.py --selftest
```

转换前若要确认工具链是否就绪（A13），运行只读 `doctor` 子命令：输出 JSON 分 `readyItems`（已就绪项及探测证据）与 `notReady`（未就绪项 + 可直接执行的 `nextStep` 安装/配置命令），按清单逐项核对，未就绪项补齐后再跑转换：

```bash
python scripts/cad_convert.py doctor
```

确认依赖已装（见下方「依赖安装」）后，常用命令可直接照抄（脚本路径相对技能根目录）：

```bash
python scripts/cad_convert.py dxf2pdf 图纸.dxf --monochrome
python scripts/cad_convert.py pdfmerge 图纸目录 -o 合并.pdf
```

## 命令索引（细节进分册）

主文档只到「用哪条命令」这一层，参数与组合在 [分册 A](references/commands.md)。

| 你要做什么 | 子命令 | 常配参数 |
|---|---|---|
| DXF 转 PDF（最常用） | `dxf2pdf` | `--monochrome` 黑白出图、`--dpi 600` 高清、`--paper A4` 定纸、`--layout all` 全部布局、`--batch` 整个目录 |
| 转矢量图 / 位图 | `dxf2svg` / `dxf2png` | `--layout all`、`--dpi 300` |
| 图纸体检（图层/字体/单位） | `dxfinfo` | `--json` 出结构化 |
| 两版图纸对比 | `dxfdiff` | 文字变更台账 + DIMENSION 锚点 |
| PDF 合并 / 拆分 / 抽页 / 加密 | `pdfmerge` / `pdfsplit` / `pdfextract` / `pdfencrypt` | 合并目录直接 `pdfmerge 目录路径`；读加密源用 `--password`；`--owner-pw` 写权限位（非防破解） |
| 一键图纸交付包 | `pack` | 批量 + 合并 + 书签 + 页脚一次做完 |
| 多图拼版到 A1 打印 | `impose` | 排布多张图纸到一张大纸 |
| PDF 转 Word / Excel / 图片 / PPT | `pdf2word` / `pdf2xlsx` / `pdf2img` / `pdf2ppt` | 纯文本提取用 `pdf2txt`；见分册 |
| Office 文件转 PDF | `office2pdf` | 见分册 |
| 工具链就绪体检（A13） | `doctor` | 输出 `readyItems` 与带 `nextStep` 的 `notReady` |

**三条使用纪律**（主文档必须记住的）：

1. **默认白底单色出图**：工程图纸要打印，默认就按白底处理，别让用户先看到黑底再要求改。
2. **文件不出本机**：全部本地处理，不上传。用户问「会不会传到网上」时明确回答不会。
3. **批量前先单张验证**：`--batch` 前先用一张试参数（纸型、图层过滤），批量跑错要重来。

## 依赖安装

首次使用按命令安装对应依赖（全部装齐也可以）：

```bash
pip install ezdxf matplotlib          # dxf2pdf
pip install pymupdf                   # pdf2txt / pdf2img / pdf2ppt
pip install pdf2docx                  # pdf2word
pip install python-pptx               # pdf2ppt
pip install reportlab                 # txt2pdf
pip install pypdf                     # pdfmerge / pdfsplit / pdfextract / pdfencrypt
pip install pdfplumber openpyxl       # pdf2xlsx
pip install Pillow                    # img2pdf
```

### DWG 支持：安装 ODA File Converter（仅处理 DWG 时需要）

DXF 无需此步。要让脚本自动转换 DWG，装免费的 ODA File Converter：

**给人看的路径**：到 https://www.opendesign.com/guestfiles/oda_file_converter 下载 Windows 版 MSI（约 60MB），双击默认路径安装完即可，脚本自动检测。

**给 Agent 的路径（实测踩过的坑，照做少走弯路）**：

1. 直链不在页面 `<a>` 标签里，抓页面 HTML 搜 `guestfiles/get?filename=`。Windows 包真实文件名是 **`ODAFileConverter_QT6_vc16_amd64dll.msi`（不带版本号）**——搜索结果里 25.12/26.x 等带版本号的链接全是 404：
   `https://www.opendesign.com/guestfiles/get?filename=ODAFileConverter_QT6_vc16_amd64dll.msi`
2. 下载约 33MB 才是真 MSI（OLE 文件头 `ÐÏà¡±á`；若返回 33KB 的 HTML 是被 cookie 同意页拦截，带 referer 重试）。
3. 静默安装**需要管理员权限**，无人值守时两个坑：`msiexec /i <msi> /qn` 直接跑会 Error 1925（权限不足）；msiexec 不认正斜杠路径（Error 2343），必须反斜杠。备选 per-user 模式：`msiexec /i <msi> ALLUSERS="" MSIINSTALLPERUSER=1 TARGETDIR="<用户目录下自选路径>" /qn`——但装完 ezdxf 默认检测不到（只认 `Program Files\ODA\ODAFileConverter\ODAFileConverter.exe`），需设置 ezdxf options 的 `odafc-addon/win_exec_path` 指向实际 exe。
4. **最省事：让用户自己双击 MSI**（弹 UAC 点"是"），装完重跑即可。不要替用户折腾静默安装。

检测是否已装：`python -c "from ezdxf.addons import odafc; print(odafc.is_installed())"`

office2pdf 环境探测：脚本先试 MS Office COM（docx2pdf），失败再试 LibreOffice（soffice）。两者都没有时报错并给出下载地址——不要替用户静默降级成别的方案。

## 输出纪律

- 转换产物一律落在源文件同目录（或用户指定路径），不要写到临时目录让用户找不到
- 批量操作先列清单再执行；目录合并会按文件名排序，结果文件名要告诉用户
- 每次转换完成报告：输出路径 + 实体数/页数/表格数 + 文件大小
- dxf2pdf 出现 `[WARN]` 时不视为成功，必须人工核验后再交付
- `[SKIP]` 是增量跳过属正常；`[FAIL]` 的文件清单要如实报告，不要静默吞掉

## 常见问题

| 现象 | 处置 |
|---|---|
| 中文渲染成方块或提示字体缺失 | 脚本会按本机系统字体目录与常见中文字体自动查找；极简环境未装中文字体时，设环境变量 `CAD_CJK_FONT` 指向一个 `.ttf`/`.ttc`/`.otf` 中文字体文件后重跑；`txt2pdf` 还内置 CID 字体兜底 |
| `pdfmerge -d 目录` 报错或行为不符预期 | `-d` 本是 `--dpi` 的短选项；按目录合并请直接写 `pdfmerge 目录路径`（或 `--directory`）。旧写法 `-d` 后接非整数目录时脚本会提示并按目录处理 |
| 目录合并重跑一次后页数变多 | 1.1.6 起会自动排除当前输出文件及默认产物名 `合并_<目录名>.pdf`，重跑或换 `-o` 输出路径都不会把历史合并产物当源文件混入 |
| 处理 `.dwg` 被拦截提示未装 ODA | 按「依赖安装」双击 MSI 安装免费 ODA File Converter（或设好 ezdxf 的 `odafc-addon/win_exec_path`），不要伪造改后缀 |

## 写入回读与工具风险纪律（A1 / A15）

- **风险标签（A15）**：`doctor` 与只读探测子命令为 `Read-Only / Headless`；带 `-o` 的转换子命令为 `Local-File-Write`（只写指定输出路径，不修改原始输入文件）。
- **A1 写后回读步骤**：转换命令返回退出码 0 后必须独立回读产物，不能只信日志——① 确认 `-o` 目标文件存在且字节数非 0；② 按格式回读（PDF 用 pypdf 或 PyMuPDF 读取页数，DXF 用 ezdxf 打开并 audit，图片用 PIL 打开 verify）；③ 页数/实体数与源文件预期不符时标未通过，不交付。
- **批量前置（A13）**：批量转换前先跑 `python scripts/cad_convert.py doctor` 确认 `notReady` 为空或对应外部转换器（如 LibreOffice/ODA）已就绪，缺项按 `nextStep` 处理。
## Gotchas（踩坑实录）

> 以下条目均来自本技能真实测试断言与既有规则行为，非推测；复现依据见对应测试文件。

- **失效**：没装可选依赖就直接跑转换子命令，到半路报 ImportError 或找不到 LibreOffice/ODA 转换器  
  **绕法**：先跑 `python scripts/cad_convert.py doctor`（无需输入文件），按 `readyItems` / `notReady[].nextStep` 补齐缺失依赖；未就绪项不会伪装成通过。
- **失效**：把 `doctor` 当作文件存在性检查去附带转换文件参数，或指望 `doctor` 顺带完成格式转换  
  **绕法**：`doctor` 是只读环境就绪自检（`Read-Only / Headless`），不接收待转换文件也不做转换；转换另跑对应子命令。

## 能力边界

- **明确不做**：不替代专业 CAD 软件的参数化建模能力与原图设计审核；doctor 子命令只读检查环境，不执行任何文件转换。
- **已知限制**：部分格式转换依赖外部可选组件（ODA File Converter、LibreOffice 或第三方 Python 库），缺失时对应项不可用；复杂字体或特殊图层样式的跨格式还原可能存在差异。
- **证据强度**：doctor 子命令输出结构经本地测试 [实测]；各转换格式的视觉还原效果未做第三方比对审核，不宣称已审核。
