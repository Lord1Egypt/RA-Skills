---
name: cad-drawing-convert
slug: cad-drawing-convert
display_name: CAD图纸转换
display_name_en: CAD Drawing Convert
displayName: CAD 图纸与文档格式转换
summary: "DXF/DWG 图纸转高清 PDF：白底黑线、图层过滤、中文、水印、多布局与批量，两版对比能列出标注与文字变更；PDF 互转支持加密源解密，A1/A2 可多图拼版。全程本机处理，文件不出门。"
description: CAD 图纸与文档本地格式转换，全程本机执行不上传文件。核心能力 DXF/DWG(CAD) → PDF 白底黑线高清渲染（黑白单色、A0-A4 纸张、多布局导出、批量目录转换、零白边、DPI 可调、中文不乱码，DWG 自动调用 ODA 转换）；独有 SVG 矢量输出、dxfinfo 图纸体检、dxfdiff 两版图纸对比（新增红/删除蓝）；配套 PDF 合并（书签）/拆分/抽页/加密、PDF 转 Word/文本/图片/PPT/Excel 表格、Word/Excel/PPT 转 PDF、图片合并为 PDF、文本生成 PDF。Use when the user asks to convert DXF or DWG drawings to PDF/SVG, batch convert drawings, compare two drawing versions, merge or split PDFs, encrypt PDFs, convert PDF to Word/Excel/images, convert Office documents to PDF, or process drawing files locally offline. 关键词：DXF、DWG、CAD、图纸、转PDF、dxf2pdf、dxfdiff、对比、批量转换、布局、黑白打印、合并、拆分、抽页、加密、提取表格、pdf转word、pdf转excel、office转pdf、图片转pdf、SVG、离线、本地。只转一张图时直接给命令并跑通；要整套交付（批量转换+合并+书签+页脚）时按 pack 流程一次做完并核对页数。不用于：扫描件表格提取（用 AI 多模态读图）、CAD 图纸内容识别（用图纸识图类技能）。
description_zh: DXF/DWG 图纸转 PDF 白底黑线高清渲染，支持黑白、批量、多布局、中文、水印、图层过滤、两版对比（含标注 DIMENSION 与文字变更清单）；PDF 家常互转带加密源解密（--password）；图纸交付包一键流与 A1/A2 多图拼版打印。全程本机文件不出门。
description_en: Convert DXF/DWG drawings to print-ready PDF locally with white background, monochrome mode, batch processing, multi-layout export, CJK font mapping, watermark, layer filtering and two-version diff comparison (including DIMENSION anchors and a text-change ledger). Includes PDF merge/split/extract/encrypt, encrypted-source reading (--password), PDF to Word/Excel/images/PPT, Office to PDF, a one-command deliverable pack (batch + merge + bookmarks + page footers) and multi-sheet impose-to-A1 printing. Files never leave your machine.
version: "1.1.4"
author: fangcun
license: MIT
agent_created: true
examples_zh:
- "把这份 DXF 图纸转成黑白 PDF，A4 横向"
- "这两个版本的图纸改了哪里"
- "把目录下所有 DXF 批量转 PDF 合并成交付包"
examples_en:
- "Convert this DXF drawing to a monochrome landscape A4 PDF"
- "What changed between these two drawing versions?"
- "Batch convert all DXF files in this folder into one deliverable PDF"
compatibility: "Requires Python 3.10+. Install dependencies as needed: pip install ezdxf matplotlib pymupdf pdf2docx python-pptx reportlab pypdf pdfplumber openpyxl Pillow. office2pdf additionally requires local MS Office or LibreOffice. (China mainland users: if PyPI is slow, append -i https://mirrors.aliyun.com/pypi/simple/)"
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
- **PDF 后处理加水印/加解密**：`--watermark` 只在 CAD 渲染出图时叠加，给现成 PDF 加水印、加密解密不在能力范围
- **扫描版 PDF 提表格**：没有文字层，让 AI 多模态直接读图更准
- **图纸内容识别**（抽位号、设备表、图例）：用图纸识图类技能，本技能只管转格式
- **已装 wpscli 的常规办公转换**：wpscli（金山官方）排版引擎质量更好，优先它。本技能的价值在断网环境、涉密图纸不出本机、零账号零付费、以及多布局/黑白/纸张级输出控制

## 命令索引（细节进分册）

主文档只到「用哪条命令」这一层，参数与组合在 [分册 A](references/commands.md)。

| 你要做什么 | 子命令 | 常配参数 |
|---|---|---|
| DXF 转 PDF（最常用） | `dxf2pdf` | `--monochrome` 黑白出图、`--dpi 600` 高清、`--paper A4` 定纸、`--layout all` 全部布局、`--batch` 整个目录 |
| 转矢量图 / 位图 | `dxf2svg` / `dxf2png` | `--layout all`、`--dpi 300` |
| 图纸体检（图层/字体/单位） | `dxfinfo` | `--json` 出结构化 |
| 两版图纸对比 | `diff` | 文字变更台账 + DIMENSION 锚点 |
| PDF 合并 / 拆分 / 抽页 / 加密 | `merge` / `split` / `extract` / `encrypt` | 加密源文件读取用 `--password` |
| 一键图纸交付包 | `pack` | 批量 + 合并 + 书签 + 页脚一次做完 |
| 多图拼版到 A1 打印 | `impose` | 排布多张图纸到一张大纸 |
| PDF 转 Word / Excel / 图片 / PPT | `pdf2docx` 等 | 见分册 |
| Office 文件转 PDF | `office2pdf` | 见分册 |
| DWG 文件 | 先装 ODA File Converter | 见下面「依赖安装」 |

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

清华源缺 ezdxf 时换阿里镜像：

```bash
pip install ezdxf matplotlib -i https://mirrors.aliyun.com/pypi/simple/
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

## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.1.1 | 2026-12-09 | **跨平台基线校正，无功能变化**：原 1.0.1 低于线上已发版本（SkillHub 1.1.0），平台拒收倒退版本，故上调至 1.1.1；未改任何功能 |
| 1.0.1 | 2026-12-02 | SKILL.md 15.9KB → 9.5KB，全部命令示例移入 `references/commands.md`，主文档改为「命令索引 + 三条使用纪律」；测试改为守整包并断言主文档必须指向分册 |
| 1.0.0 | 2026-11-30 | 首发版本收口（本地 1.2.x 迭代并入） |
