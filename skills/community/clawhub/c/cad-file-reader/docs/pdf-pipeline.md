# PDF 图纸流水线（识图候选）

原 SKILL.md 章节，按需查阅。

## 渲染后端链（0.71.0 更新）

扫描/混合页渲染按 `pdftoppm → pypdfium2 → sips`（仅第 1 页兜底）顺序回退；`--renderer {auto,pdftoppm,pdfium,sips}` 可强制指定。后端选择进 OCR 缓存参数指纹（换后端自动失效旧缓存），实际后端记入 `pdf_meta.cache.renderers_used` 与每页 runtime；全部后端缺失时明确报「缺渲染后端」并列出装法，不静默失败。

- pdftoppm：poppler（brew install poppler）；部分机器 `~/.cache/codex-runtimes/*/dependencies/bin/override/pdftoppm` 已自带可用二进制（2026-12-28 实测 v26.05.0），auto 链优先命中。
- pypdfium2：`pip install pypdfium2`（纯轮子含 pdfium 动态库；本机 pymupdf 3.13 无预编译轮子的替代路线）。
- sips：macOS 自带；对 PDF 出 RGBA 透明底，工具已自动合成白底再交 OCR；72dpi 出图后按页面物理尺寸重采样到目标 dpi，画质低于前两级（实测候选数偏少为如实结果）。

dpi↔page_bbox（PDF 点，1in=72pt）换算口径不变。

## 位图几何/文字薄层（cad_raster_draw，0.71.0 新增 / 0.72.1 流水线重构）

PNG/JPG/渲染后的页面位图 → 几何候选 + 行级 OCR 文字（复用工程标注规则归类）+ 邻近文字关联。扫描 PDF 全通路：`cad_pdf_ocr`（渲染+文字）→ `cad_raster_draw`（几何）。

**五级流水线（0.72.2）**：① 长线投影条带（≥min_len 矩形清涂）→ ② 组件级分类（斜线 PCA/圆 Kasa/RANSAC 弧/短段兜底，圆弧命中组件像素声明占用）→ ③ 正交笔画分解（行/列游程双向半宽重叠聚类 + 同轴碎片回拼 + 实心/曲度闸门）→ ④ 与先前线段去重 → ⑤ 残墨回收（已闸门笔画占用之外的残墨点云 Hough 直线提取：1° 步进 ρ 直方图取峰 → 线向间隙切 run → 精拟合 → 长度/长宽比/曲度/文字框/重复闸门；发射上限 600 防密集扫描件失控）。OCR 前置，文字框滤字（笔画 80% 在框内才滤）。001 对账横/竖段真实召回 71.4%（h 76.0% / v 66.8%）。

```bash
# PNG/JPG/渲染位图：几何 + 文字候选
python3 scripts/run_cad.py cad_raster_draw 图.png --out-dir 目录
# 大图限工作分辨率（坐标自动换算回原图像素）；跳过文字只出几何
python3 scripts/run_cad.py cad_raster_draw 图.png --out-dir 目录 --max-side 2400 --no-text
# 连通域线段最短长度单独调低（召回短墙线/分段线，代价是虚线小段增多）
python3 scripts/run_cad.py cad_raster_draw 图.png --out-dir 目录 --min-cc-len 48
```

二轮增强（0.71.0 同日）：虚线小段抢救（`--min-dash-len`/`--min-dash-aspect`）、门弧-墙连通污染域的 RANSAC 弧分离（`--ransac-*` 参数）、大图分块 OCR（最长边 >2000 自动启用，`--ocr-tile`/`--ocr-tile-size`）。三轮增强：RANSAC 弧内点共线度双闸（`--ransac-aspect-min/max`，默认 3.0~5.0，过滤直线/团块伪圆，精度 52%→70%）、双通 OCR 合并（分块+整图去重，text 召回 49%→77.6%）、虚线共线分组（`dashed_line_group`）。001 样题命中率：line 34.7% / circle 27/31 / arc 82.4% / text 77.6%。密集扫描件候选量会放大，可用上述参数收紧；候选全部进人工复核。通用版（无 CAD 语义层）见 image-ocr 技能的 `raster_recognize.py`（0.5.0，同源算法，改动需双向同步）。

边界：只输出几何+邻近文字关联候选，**不做 30 类工程对象语义分类**；全部候选进 `review_required`、`final_quantity=false`、坐标单位=像素、不参与测量；条数/最短长度随图像尺寸自适应、可参数化（已取消旧 graphic 模式的 ≤2400 降采样与 200 条硬上限）；可用 `cad_validate` 校验输出契约。001 样题实测命中率（2026-12-28，如实记录）：line 21.7%、circle 87.1%、arc 0%（门弧与墙线连通）、text 30.6%。

## PDF 图纸（识图候选，本机分流 + 本地 OCR）

PDF 图纸先用本机 `pdf-inspector` 分类：文本型取原生文字，扫描/混合型用 `pdftoppm` 渲染后调本地 `image-ocr` 出线性文字候选。全部结果只作识图/文字候选，一律进 `review_candidates` 并标 `missing_layer/missing_unit/missing_scale`，不输出测量数量。

扫描/混合页候选的 OCR 像素框按渲染 dpi（默认 200，1in=72pt）换算成 `page_bbox`（PDF 点），并在候选上保留 `source_bbox_px` 供追溯。

矢量 PDF（`source_format=pdf_vector`）额外输出 `pdf_meta.vector_text_items`：原生文字 `x/y/width/height/font/font_size/page` 坐标候选，单位为 PDF 点，**仅作证据与分流，不参与测量**；可单独用 `python3 scripts/run_cad.py cad_pdf_vec 图纸.pdf --json vec.json` 复核。

图签栏提取为**版式优先 + 关键词兜底**：`pdf_meta.title_block` 优先扫描右下角图签栏区域（x>页面宽45%、y<页面高55%）命中字段，未命中字段再回退全量关键词；`page_bbox` 记录证据坐标，仅作元数据锚点，需人工核对。

```bash
# 分类 + 输出文字识图候选（文本型 / 扫描型 PDF 均可）
python3 scripts/run_cad.py cad_pdf_ocr 图纸.pdf --out-dir 图纸PDF识图

# 只分类不 OCR（先看是什么类型）
python3 scripts/run_cad.py cad_pdf_ocr 图纸.pdf --classify-only

# 扫描页并行数（默认3，建议≤CPU核心数）
python3 scripts/run_cad.py cad_pdf_ocr 图纸.pdf --workers 4 --out-dir 图纸PDF识图

# 自定义缓存目录；两级缓存（文件级 pdf 元数据 + 页面级 OCR 行结果）
python3 scripts/run_cad.py cad_pdf_ocr 图纸.pdf --cache-dir /tmp/pdf-cache --out-dir 图纸PDF识图

# 强制重新解析/渲染，忽略缓存
python3 scripts/run_cad.py cad_pdf_ocr 图纸.pdf --force --out-dir 图纸PDF识图
```

输出为 `*.pdf识图.json`（cad-file-reader/v0 契约）与同名 Markdown；可用 `python3 scripts/run_cad.py cad_validate 输出.json` 校验。公司图纸默认本机处理；未经用户明确范围、字节与同意，不把图纸字节交给云端模型、在线 OCR/转换或第三方服务。

## 矢量文字证据定位卡（2026-12-17 新增）

矢量 PDF 的文字坐标来自 `cad_pdf_vec`（pdf_inspector，不渲染）；本机无 PDF 位图渲染后端（pymupdf 无预编译 wheel、pdftoppm/Quartz 缺失），所以证据卡不冒充"原图截图"，而是把真实坐标**重绘成 SVG 定位图**：每个文字框按 (page,x,y,width,height) 画框，命中候选高亮描边并编号，供人工快速定位"候选在页面哪块、周围写了什么"。

```bash
# 1. 提取矢量文字坐标（需 pdf-inspector 技能 venv）
python3 scripts/run_cad.py cad_pdf_vec 图纸.pdf --json 坐标.json

# 2. 生成定位卡：candidates 支持 markers:[...] 或候选契约 candidates[*].text
python3 scripts/run_cad.py cad_evidence_card --vec-json 坐标.json \
  --candidates 候选.json --out-dir 证据卡

# 产物：证据卡/page-001.svg（每页一张）、证据卡/index.md；schema=cad-file-reader/evidence-card/v1
```

边界：`final_quantity=false`；只用矢量文字坐标，不含图形线条；DWG 图面候选无坐标渲染后端，暂不支持。坐标是 PDF 点、仅用于定位，不参与测量。合成坐标样本验证：2 页、5 文字框、2 高亮命中、SVG XML 合法、高亮框数正确。

## 工程标注语义层（2026-12-17 新增）

`cad_pdf_ocr` 只输出逐行文字候选+图签栏；标注语义层 `cad_pdf_annotations` 在此基础上从文字候选里识别工程图纸高频标注（标高/比例/坐标/钢筋/尺寸/双字母构件编号/轴号/门编号/混凝土强度），并把连续的 markdown 表格行聚合成表格候选。这是独立脚本，不改 `cad_pdf_ocr` 主流程与 v0 契约，输入即 `*.pdf识图.json`。

```bash
# 1. 先跑 PDF 识图（文本型/扫描型均可）
python3 scripts/run_cad.py cad_pdf_ocr 图纸.pdf --out-dir 图纸PDF识图

# 2. 从识图 JSON 提取工程标注 + 表格候选
python3 scripts/run_cad.py cad_pdf_annotations \
  图纸PDF识图/图纸.pdf识图.json --out-dir 图纸PDF识图/标注
# 产物：*.标注.json（schema=cad-file-reader/pdf-annotations/v1）、*.标注.md
```

识别规则保守：每条标注必须在候选原文里找到确切子串，带 `page_index`、行级 `bbox`（`bbox_scope=row`，非子串精确定位）与原文证据；歧义项（标高/坐标/混凝土标号/单字母轴号/门编号）进 `review_required` 并写明原因。已排除坐标小数被误判为标高的假阳性。边界：`final_quantity=false`，只做语义候选、不改原候选、不输出量、不判合规。合成样本验证：11 候选 → 12 标注（9 类）+1 表格，坐标零误报；v0 契约输入与 run_cad 分发通过；扫描型国标 PDF 端到端无乱报（0 标注、1 表格）。


## OCR 增强接入（image-ocr skill 能力，2026-12-17）

`cad_pdf_ocr` 的扫描页调用本机 image-ocr（解析到 `$HOME/.codex/bin/ocr_image`）。此前只用了 `--json --lang chi_sim --no-auto-lang`。本轮把 skill 的增强能力接进来，默认关闭、显式开启，保持基线行为不变。

```bash
# 增强档：小字(dpi300)+倾斜校正+低对比二值化+竖排旋转
python3 scripts/run_cad.py cad_pdf_ocr 图纸.pdf --out-dir 输出 \
  --ocr-dpi 300 --ocr-deskew --ocr-binarize --ocr-auto-rotate
```

| 参数 | 对应 skill 能力 | 作用 | 默认 |
|---|---|---|---|
| `--ocr-dpi 300` | pdftoppm `-r`（非 skill 的 --dpi） | 小字标注；同时影响 bbox 换算 | 200 |
| `--ocr-deskew` | `--deskew` | 倾斜校正 ±5° | 关 |
| `--ocr-binarize` | `--binarize` | Otsu 二值化（低对比晒印图） | 关 |
| `--ocr-auto-rotate` | `--auto-rotate` | 竖排图名/柱表整页旋转识别 | 关 |

**缓存键参数指纹**：页面 OCR 缓存从 `{摘要}-page-{页}.ocr.json` 改为 `{摘要}-page-{页}-{指纹}.ocr.json`。指纹覆盖 dpi/deskew/binarize/auto_rotate/lang，参数一变即失效旧缓存——否则会出现"改了参数结果不变"的假象。相同参数指纹稳定。

**置信度透传**：skill `--json` 返回的 `uncertain` 标志此前被丢弃，现落地为候选 `confidence_scores.ocr_uncertain=true` 且 review_reason 增加 `ocr_uncertain`；`cad_contract.py` 白名单已同步，契约校验通过。

**旋转防伪造**：`--auto-rotate` 时 skill 返回的 bbox 属于旋转后图像，不是原图坐标。工具从 stderr 的「使用了旋转 N°」检测到此情况，将该页候选 bbox 置空、加 `ocr_rotation_applied` 并写明"文字可读但不可按坐标定位"。旋转页也可在报告 `cache.rotated_pages` 查到。未开通时不受影响。

**辅助通道**（与 `--json` 互斥，故独立脚本）：

```bash
# 图签栏专用识别（--preset title-block，自动裁图签区）与扫描表格（--table，Markdown）
python3 scripts/run_cad.py cad_pdf_ocr_aux 图纸.pdf --mode both --pages 1 --out-dir 输出
# 产物：*-p{页}-title-block.aux.json、*-p{页}-table.aux.json、pdf-ocr-aux-report.json
```

辅助产物 schema=`cad-file-reader/pdf-ocr-aux/v1`，`final_quantity=false`、`bbox_authoritative=false`：表格无坐标、不重建合并单元格语义，图签字段需人工核对。`--pages` 不指定时从同名 `*.pdf识图.json` 读 ocr_pages，读不到则只跑第 1 页并在报告 `page_policy` 标注。

**分区识图（crop，2026-12-17 新增，解决同页横排+竖排混排）**：`--auto-rotate` 是整页旋转，会把横排一起转坏；crop 模式按原图像素坐标把一页切成多个区域，**每区独立开关旋转**——横排区不转、竖排区转。坐标为 `--dpi` 下渲染 PNG 像素（左上原点），须先在 200dpi 渲染图上量取。

```bash
# --crops 格式 name:x,y,w,h[,r1]，分号分隔；r1=该区开 auto-rotate
python3 scripts/run_cad.py cad_pdf_ocr_aux 图纸.pdf --mode crop --dpi 200 \
  --crops '横排:0,0,1200,700;竖排:1260,75,230,580,r1' --out-dir 输出
# 产物：*-p{页}-crop-{区名}.aux.json + pdf-ocr-aux-report.json（顶层 crop_regions 记录分区与坐标基准）
```

**坐标防伪造（与主链路同口径）**：裁剪后 skill 返回的 `box` 是裁剪区局部坐标。未旋转的分区加区域偏移换算回原图像素，标 `bbox_scope=crop_local_to_page`；一旦该区发生旋转（stderr「使用了旋转 N°」），旋转图坐标不能当原图定位，`bbox` 置 `null`、标 `bbox_scope=rotated_not_mappable` + `review_reasons=ocr_rotation_applied`。所有分区 `bbox_authoritative=false`、`final_quantity=false`。低置信行（conf<40）标 `ocr_uncertain`。

**表格网格重建（table-grid，2026-12-17 新增，本项目自研，非 image-ocr 能力）**：image-ocr 的 `--table` 只按坐标聚列输出 Markdown，不重建合并单元格。本项目用"投影法测表格线 + `--psm sparse` 逐行召回 + bbox 落格"补足：

```bash
python3 scripts/run_cad.py cad_pdf_ocr_aux 图纸.pdf --mode table-grid --pages 1 --dpi 100 --out-dir 输出
# 产物：*-p{页}-table-grid.aux.json（grid.xs/ys 网格边界、cells 落格文字、merge_candidates 疑似合并）
```

- 投影法在 PIL 灰度图上做行/列深色像素投影，>50% 的连续位置聚成表格线；检测不到 ≥2列×≥2行时诚实报 `grid_detection_failed`，不臆造网格。
- 密集表格默认 `--psm auto` 只回 1 行（整表当一块）；`--psm sparse` 在脱敏表格样本上召回显著提升——这是表格识别的关键增益。
- **疑似合并单元格**：bbox 跨越 ≥2 个网格列/行的行标 `review_reasons=merge_candidate`，附 `span_cols`/`span_rows` 证据。它是**候选**，可能来自真合并格，也可能来自 OCR 把相邻文字连成一行，恒需人工核对，绝不声称确定性。低置信行（conf<40）独立统计在 `low_confidence_lines`，不混入合并候选。

**纯图形标注关联（graphic，2026-12-17 新增）**：OCR 只认文字、不认图形。本项目补一层几何候选：行/列投影检测长直线段（hline/vline，降采样到最长边 ≤2400 控性能），再与 `--psm sparse` OCR 文字做邻近关联（线段中心/端点 120px 内）。

```bash
python3 scripts/run_cad.py cad_pdf_ocr_aux 图纸.pdf --mode graphic --pages 1 --dpi 100 --out-dir 输出
# 产物：*-p{页}-graphic.aux.json（shapes[]：几何框 + nearby_texts[]）
```

- **诚实边界**：`graphic_semantics=unresolved`——只输出"这里有一条线/轮廓 + 附近有什么文字"，**不识别图形含义**（不判别是引出线、图例符号还是指北针）。密集网格页会同时检出表格线，属正常，需人工筛选。邻近文字为空只表示 OCR 未召回，不代表图上无文字。`bbox_authoritative=false`、`final_quantity=false`。

**边界与验证（2026-12-17 更新）**：增强只提升文字召回，不改 `final_quantity=false`，不判合规、不出量。验证分三层：①合成横排+旋转竖排混排页端到端——横排 bbox 正确换算回原图、竖排触发 180° 旋转且 bbox 置空、文字由乱码纠正为可读。②脱敏表格样本（扫描渲染）——投影法测出规则网格，sparse OCR 召回显著提升、检出少量疑似合并表头行。③脱敏扫描样本（大尺寸密集表）——整页默认档 OCR 会超时（密集数字表 tesseract 过慢），这是真实边界：超密集表须降 dpi 或分区，不宜整页 OCR。地方坐标系另由 `cad_survey.py` 从 CAD 图纸图面声明读取，不从坐标量级猜。所有新增模式产物 schema=`cad-file-reader/pdf-ocr-aux/v1`、契约自检通过。验证样本均为合成或脱敏数据，不含真实工程图纸。
