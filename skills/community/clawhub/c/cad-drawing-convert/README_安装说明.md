# cad-drawing-convert（CAD 图纸转换）安装说明

## 这是什么

CAD 图纸与文档本地格式转换，全程本机执行、文件不上传：

- **DXF → PDF**：白底黑线高清渲染（黑白单色、A0–A4 纸张、多布局导出、批量、零白边、DPI 可调、中文不乱码、半透明水印、图层过滤）；DWG 自动调用本机 ODA File Converter 转换
- **DXF → SVG / PNG**：真矢量 SVG、位图 PNG
- **dxfinfo** 图纸体检（版本/布局/图层/实体统计/中文字体风险，支持 JSON）
- **dxfdiff** 两版图纸对比（新增红/删除蓝/共有灰）
- **PDF 家常**：合并（自动书签）/拆分（书签平移）/抽页/加密（user+owner 双密码）
- **PDF → Word/文本/图片/PPT/Excel**，Word/Excel/PPT → PDF，图片合并 PDF，文本生成 PDF

定位差异：断网环境、涉密图纸不出本机、零账号零付费、多布局/黑白/纸张级输出控制。
已装 wpscli 时常规办公转换优先 wpscli（排版引擎更好），本技能补它的空白区。

## 安装

把整个 `cad-drawing-convert/` 文件夹复制到 Agent 平台的技能目录（如 `~/.workbuddy/skills/`），
或按平台「上传 skill 包」流程导入 zip 包。

## 依赖（按需安装，用到哪个装哪个）

```bash
pip install ezdxf matplotlib          # dxf2pdf / dxf2svg / dxf2png / dxfinfo / dxfdiff
pip install pymupdf                   # pdf2txt / pdf2img / pdf2ppt / pdf 合并拆分
pip install pdf2docx                  # pdf2word
pip install python-pptx               # pdf2ppt
pip install reportlab                 # txt2pdf
pip install pypdf                     # pdfmerge / pdfsplit / pdfextract / pdfencrypt
pip install pdfplumber openpyxl       # pdf2xlsx
pip install Pillow                    # img2pdf
```

- 脚本是纯 Python，Python 3.10+；无任何联网行为。
- `office2pdf` 另需本机装有 MS Office（COM）或 LibreOffice（soffice），都没有会给出下载地址，不会静默降级。
- 国内镜像缺包时换阿里源：`-i https://mirrors.aliyun.com/pypi/simple/`

## DWG 支持（仅处理 DWG 时需要）

DXF 无需任何额外安装。处理 DWG 需要免费的 ODA File Converter：

- 下载：https://www.opendesign.com/guestfiles/oda_file_converter
- Windows 包真实文件名是 `ODAFileConverter_QT6_vc16_amd64dll.msi`（约 33MB；页面搜索框抓 `guestfiles/get?filename=` 拿直链，带版本号的搜索结果多为 404）
- 最省事安装方式：双击 MSI，弹 UAC 点「是」，装完即被自动检测

## 触发方式

对 Agent 说：
- 「把这份 DXF 图纸转成 PDF，黑白横版」
- 「这两个版本的图纸改了哪里」
- 「把目录下所有 DXF 批量转 PDF」

## 文件说明

| 文件 | 作用 |
|---|---|
| `SKILL.md` | 技能主文件（命令表、ODA 安装路径、输出纪律、边界声明） |
| `scripts/cad_convert.py` | 16 命令转换脚本（纯标准库风格，依赖按命令才加载） |
| `CHANGELOG.md` | 版本记录 |


## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.1.1 | 2026-12-09 | **跨平台基线校正，无功能变化**：原 1.0.1 低于线上已发版本（SkillHub 1.1.0），平台拒收倒退版本，故上调至 1.1.1 |