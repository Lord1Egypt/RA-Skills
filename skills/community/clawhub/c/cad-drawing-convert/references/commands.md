# 分册 A：命令全集与参数

`cad_convert.py` 全部子命令的可用参数与示例，按任务分组。

**主文档只给「哪件事用哪条命令」，具体参数在这里查**——参数会随版本增，主文档不重复维护。

脚本路径相对技能根目录：`scripts/cad_convert.py`

脚本路径相对于本 SKILL.md 所在目录：`scripts/cad_convert.py`

### DXF → PDF（核心）

```bash
python scripts/cad_convert.py dxf2pdf 图纸.dxf
python scripts/cad_convert.py dxf2pdf 图纸.dxf -o 输出.pdf
python scripts/cad_convert.py dxf2pdf 图纸.dxf --monochrome          # 黑白出图
python scripts/cad_convert.py dxf2pdf 图纸.dxf --dpi 600             # 高清
python scripts/cad_convert.py dxf2pdf 图纸.dxf --paper A4            # A0-A4 指定纸张
python scripts/cad_convert.py dxf2pdf 图纸.dxf --pad 0               # 贴图框零白边（打印用）
python scripts/cad_convert.py dxf2pdf 图纸.dxf --layout Layout1      # 指定布局(paperspace)
python scripts/cad_convert.py dxf2pdf 图纸.dxf --layout all          # 全部布局各出一份
python scripts/cad_convert.py dxf2pdf 图纸目录 --batch               # 批量: 目录下全部 DXF/DWG
python scripts/cad_convert.py dxf2pdf 图纸.dxf --watermark "仅供XX项目使用"   # 半透明斜角水印
python scripts/cad_convert.py dxf2pdf 图纸.dxf --only-layer 标注      # 只保留指定图层
python scripts/cad_convert.py dxf2pdf 图纸.dxf --hide-layer 家具 轴线 # 隐藏指定图层（可多个）
```

### DXF → SVG / PNG / 体检 / 两版对比

```bash
python scripts/cad_convert.py dxf2svg 图纸.dxf                        # 矢量 SVG，无限缩放
python scripts/cad_convert.py dxf2svg 图纸.dxf --layout all           # 全部布局
python scripts/cad_convert.py dxf2png 图纸.dxf --dpi 300              # PNG 图片
python scripts/cad_convert.py dxfinfo 图纸.dxf                        # 体检：版本/布局/图层/实体统计
python scripts/cad_convert.py dxfinfo 图纸.dxf --json                 # JSON 输出（供脚本/AI 消费）
python scripts/cad_convert.py dxfdiff 旧版.dxf 新版.dxf               # 两版对比：旧蓝/新红/共有灰
python scripts/cad_convert.py dxfdiff 旧版.dxf 新版.dxf -o 对比.pdf   # 指定输出
python scripts/cad_convert.py dxfdiff 旧版.dxf 新版.dxf --csv 变更.csv  # 导出变更清单（含文字变更对账）
python scripts/cad_convert.py dxfinfo 图纸.dxf --html 体检.html       # 可视化体检报告（图层色块+统计表）
```

- `dxf2svg`：真矢量输出（path 元素），网页内嵌、文档插图、无限放大不糊；转换前自动映射中文字体
- `dxfinfo`：转换前先体检——版本、布局数、图层及配色、实体类型统计、中文样式缺字体的风险提示。用户只说"看看这图纸"或转换前要决策时用它；`--html 报告.html` 另存一页可视化体检单（图层色块+统计表，可直接发群里）
- `dxfdiff`：设计变更审查利器——几何签名对比（类型+坐标容差1e-3），差异叠加渲染一张图（旧版删除=蓝、新版新增=红、两版共有=灰），终端同步给差异摘要（按类型统计）。支持 TEXT/MTEXT/LINE/CIRCLE/ARC/LWPOLYLINE/POINT/**DIMENSION**（锚点+实测值签名：改位置/改尺寸都能检出；SOLID 同画）；文字另开账：同位置改内容/纯新增/纯删除单独计数展示，`--csv 变更清单.csv` 导出（设计变更通知单素材）
- 图层过滤 `--only-layer` / `--hide-layer` 互斥（only 优先），图层名先用 `dxfinfo` 查；图层不存在 `[WARN]`，过滤后全空报错拦截。水印 `--watermark` 半透明不遮挡图纸，批量+水印直接组合用

- 输出默认与源文件同目录同名；`--layout all` 每个布局一份 `原名_布局名.pdf`
- `--paper` 省略时按 DXF 布局自带图纸尺寸，无则 A3 横向；图形纵向更长自动切竖版
- `--batch` 输出到 `目录/pdf_out/`，已转换且比源新的自动跳过，可反复执行做增量
- 渲染带非空校验：图形范围异常或文件过小会输出 `[WARN]`，此时必须人工打开 PDF 确认，不要直接交付
- 输入 `.dwg` 直接拦截并提示用 ODA File Converter 转换
- 错误处理：损坏/假后缀文件、输出目录不存在等统一报人话不吐堆栈；排查时加 `--debug` 看完整堆栈
- 已知限制：三维实体（3DSOLID）、光栅图像嵌入的保真度有限；中文依赖字体映射（脚本已自动处理，映射时会打 `[INFO]`）

### PDF 合并 / 拆分 / 抽页 / 加密

```bash
python scripts/cad_convert.py pdfmerge 图纸目录                       # 目录内全部 PDF 按文件名合并（位置参数直接传目录）
python scripts/cad_convert.py pdfmerge --directory 图纸目录 -o 合并.pdf  # 显式 --directory 指定目录
python scripts/cad_convert.py pdfmerge -i a.pdf b.pdf c.pdf -o 合并.pdf
python scripts/cad_convert.py pdfmerge -i a.pdf b.pdf --no-bookmarks # 不要书签
python scripts/cad_convert.py pdfsplit 文件.pdf --pages-per-file 2    # 每 2 页一个文件
python scripts/cad_convert.py pdfextract 文件.pdf --pages 1 3 5 -o 抽取.pdf   # 页码从 1 开始
python scripts/cad_convert.py pdfencrypt 文件.pdf --user-pw 密码      # 打开密码
python scripts/cad_convert.py pdfencrypt 文件.pdf --owner-pw 密码     # 权限密码（可看不可改）
```

- pdfmerge 默认按源文件名生成 PDF 书签（大纲），几十份图纸合并后导航不迷路；`--no-bookmarks` 关闭
- 按目录合并默认输出到 `目录内/合并_<目录名>.pdf`，并自动排除当前输出文件与 `合并_<目录名>.pdf`（重跑或换 `-o` 都不会混入历史合并产物）；注意 `-d` 是 `--dpi` 短选项（供 `dxf2png`/`pdf2img` 等调分辨率），不是目录参数（误写 `pdfmerge -d 目录` 会自动转目录处理并打印提示）
- 中文显示依赖本机 CJK 字体，跨平台自动查找；找不到或需指定特定字体时设置环境变量 `CAD_CJK_FONT` 为字体文件完整路径
- pdfsplit / pdfextract 会把源文件书签按页码平移保留到产物
- pdfencrypt 用 AES 加密，两种密码可单用或同用
- **读加密源**：pdf2word / pdf2txt / pdf2img / pdf2ppt / pdf2xlsx / pdfmerge / pdfsplit / pdfextract 都支持 `--password 打开密码`（读已被加密的 PDF 源用；给 PDF 设密码是 pdfencrypt 的 --user-pw/--owner-pw，别混淆）

### 图纸交付包（pack，一键流）

```bash
python scripts/cad_convert.py pack 图纸目录 -o 交付包.pdf              # 目录 DXF/DWG → 单张 PDF
python scripts/cad_convert.py pack 图纸目录 --monochrome --paper A4    # 黑白 + 指定纸张
python scripts/cad_convert.py pack 图纸目录 --watermark "仅供XX项目使用" # 每页中文水印（半透明斜角）
python scripts/cad_convert.py pack 图纸目录 --no-footer               # 不盖页脚（默认每页盖"图名 · 页码"）
```

- 流程：目录内 DXF/DWG 批量转 PDF → 按文件名排序合并 → 自动书签 → 每页页脚（图名+页码，pymupdf 内置中文字体）→ 单张交付 PDF
- 输出默认 `目录名_交付包.pdf`；转不出的文件如实列 `[FAIL]` 清单不静默吞；目录里混入的 PDF 会被忽略（先自己转好不属 pack 职责）
- 水印在 CAD 渲染时逐张叠加（非后处理），中文字形走本机字体（宋体/黑体/微软雅黑），缺字自动回退西文默认

### 多图拼版打印（impose）

```bash
python scripts/cad_convert.py impose 图纸目录 -o 拼版.pdf             # 拼 A1（默认）
python scripts/cad_convert.py impose 图纸目录 --paper A2              # 目标纸张 A0-A4
python scripts/cad_convert.py impose 图纸目录 --margin 8 --gutter 4   # 边距/拼缝 mm
```

- 货架排样：按高矮排序、行内并排、装满换行换页，省纸；DXF/DWG 自动先转 PDF（复用 pack 转换链，黑白/水印参数照传），目录里现成 PDF 直接并入
- 每格下方小字标图名，单张图页面即成一个书签——发打印店直接按页打
- 不做逐页旋转：横竖混排会留缝但不重叠（横竖差别大的图建议分两次拼）

### PDF → 其他格式

```bash
python scripts/cad_convert.py pdf2word 报告.pdf
python scripts/cad_convert.py pdf2txt 报告.pdf
python scripts/cad_convert.py pdf2img 报告.pdf --dpi 200
python scripts/cad_convert.py pdf2ppt 报告.pdf
python scripts/cad_convert.py pdf2xlsx 数据表.pdf      # 仅原生矢量表格
```

### 其他 → PDF

```bash
python scripts/cad_convert.py office2pdf 方案.docx     # 也可 xlsx / pptx
python scripts/cad_convert.py img2pdf a.jpg b.png -o 合并.pdf
python scripts/cad_convert.py txt2pdf 说明.txt
```
