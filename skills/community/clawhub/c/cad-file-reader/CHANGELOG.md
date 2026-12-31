# Changelog

## 0.76.0 · 2026-12-29 · cad_raster_draw 构件标注规范化 + opt-in 白名单（与 image-ocr 0.7.3 同源同步；免安装认字增强）

- **构件标注文本规范化**（`normalize_annotation_text`，ocr_lines 单点收口，全部 OCR 通道生效）：全角→半角、数字间 ×/X/ｘ 统一小写 x、构件代号段内 O→0（仅 KL/LL/JL/TL/XL/WKL/GBZ/KZ/GZ 前缀+数字段）、括号内贴紧；只动格式不改内容，零伪造。
- **字符白名单**（`CAD_OCR_CHAR_WHITELIST`，opt-in）：经 `--whitelist` 透传包装器。**实测整页混排禁用**——008 v7 整页 chi_sim 加白名单净伤害（total 55.62→54.79、text F1 0.0662→0.0457、geom F1 0.9158→0.9055：白名单把非标注墨迹强行解读成有限字符集制造垃圾行并扰动笔画滤除）；仅适合 eng 单语标注裁片。
- **tessdata_best 路线 FAIL（如实）**：tesseract.js wasm 内核缺 float SIMD 符号（`DotProductSSE`），加载 tessdata_best 即崩溃，仅支持 tessdata_fast int 量化模型；`CAD_OCR_TESSDATA=best` 保留为预留参数并带包装器能力探测，仅对原生 tesseract 有效。
- 008 v8 实测（仅规范化，fast 模型同 v6 基线）：total 55.62 持平、geom F1 0.9158 持平、text F1 0.0662→0.0671——零风险微增益。
- 结论：免安装（不装 pip/npm 程序）前提下 tesseract.js 引擎侧天花板已实证到顶；实质提升需换本地引擎（RapidOCR，需批准安装）或 VLM 裁片直读（仅限非公司图）。

## 0.75.0 · 2026-12-29 · cad_raster_draw 行级重读（认字增强，与 image-ocr 0.7.2 同源同步）

- 背景：008 深诊断（2026-12-29）——参考 SVG 文字带 scale(5.34)+rotate(270°) 竖排，此前"字号太小"的判断有误（实际字高≈23px）；真 killers=旋转文字整行乱码 + 高置信误读（36800→3820 conf0.89）+ 字形粘连丢位（24800→2480）。
- **行级重读**（`estimate_line_angle`+`ocr_line_upright`，`--reread-max` 默认 200）：每行用墨迹 PCA 判主方向角；|角|≥25° 的行裁切摆平后 psm7 重读，conf<0.7 的行放大重读，conf 更高才采纳。stats 记 reread_rotated/reread_lowconf。
- **chars 旋转行支持**：|角|≥25° 的行沿墨迹主轴一维投影切段（u/v 分解，段中心=段内墨迹二维均值），免 PIL 旋转坐标映射，纯 numpy。
- 008 v6 实测：重读改善 17 行（旋转 7/低置信 10），完全读对 24→25、参考覆盖 10→11 条、总分 55.61→55.62——**提升边际**。结论（如实）：管线内可挖空间已尽，竖排文字多数在 tesseract 检测阶段即漏（未成行候选），剩余误读为引擎层高置信错误；下一步实质提升需换本地识别引擎（RapidOCR/PaddleOCR，需验证无 cv2 安装）或字形模板匹配（0-9A-Z()X 有限字符集）。


## 0.74.0 · 2026-12-29 · cad_raster_draw 文字噪声过滤 + chars 墨迹列投影（与 image-ocr 0.7.1 同源同步）

- 背景：008 实测（2026-12-29）文字超发 702 行 vs 参考 111 条，根因是 tesseract 把填充纹/字形笔画误读成文字，去重解决不了误读；且行级均分估计的字符中心精度不足。
- **OCR 噪声过滤**（`filter_ocr_noise`，`--ocr-min-conf` 默认 0.5）：三规则与门——conf 下限（008 真匹配 conf 全 ≥0.77）、规范化长度 >80（tile 截断垃圾长行）、空格占比 >35%（拼接垃圾）。008 实测：702→107 行，规范化完全匹配 18 条零损失。
- **双框表设计**（v3 回退教训）：全部 OCR 框（含噪声）进几何笔画滤除与 `_in_text_box`；仅保留行框进 `locate_text_regions` 排除区。v3 曾把噪声框整体剔除导致字形笔画漏进 h/v 检测（h 304→1916、几何 F1 0.916→0.829），v5 修复后几何完全恢复。
- **chars 墨迹列投影实测**（`split_line_chars` 升级）：行框内墨迹列分布零间隙切段，段数=字符数时墨量加权质心为字符中心、行内墨迹行范围定 cy/h；段数不符回退类别宽度均分估计。
- 008 最终实测（v5 vs 0.73 基线 v2）：文字 F1 0.0128→0.0662（5.2×），几何 F1 0.9158 持平，总分 55.07→55.61。文字行 107+73(region) vs 参考 111。
- 已知限制：文字 F1 仍低（125/3025 参考字符），瓶颈在检出行的读字正确率（tesseract 天花板）与逐字符对齐容差；噪声过滤会丢弃低 conf 行，若下游需要全量可调 `--ocr-min-conf 0`。


## 0.73.0 · 2026-12-29 · cad_raster_draw 文字增强四件套 + 规则版构件语义（与 image-ocr 0.7.0 同源同步）

- 背景：2026-12-28 AI4E 样例包 10 题诊断（工作区 ai4e-raster-diag/）实测：几何 F1 0.865–0.980 已达标，但文字通道三种病灶——010 类密集小字漏检（tiled 仅 12 行 vs 参考数千字符）、008 类超发（tiled 重复检出 738 行 vs 参考 111 条）、行级结果无法满足"字符中心 0.5×字高"对齐口径；且按 0.70 边界"不做语义分类"留下的构件类别空白（用户 2026-12-29 解除该边界：语义是算量/碰撞/场布下游的通用需求，SVG 提交组装仍不做）。
- **自适应选参**（`adaptive_ocr_plan`）：最长边 >3000 且分块为默认 1400 → 自动收小到 1200；最长边 ≤1500 → auto 模式关闭局部放大通道；结果记入 params.adaptive_plan。
- **行级去重 v2**（`merge_ocr_lines` 升级）：原"同文本近距 / IoU>0.5"两条规则扩展为四条——①中心距<30px 且文本相似度 ≥0.8；②IoU>0.5；③相似度 ≥0.9 且 IoU>0.2；④包含框（小框 ≥85% 落在大框内且相似度 ≥0.6，收分块边界截断行）。三路结果（整图/分块/局部放大）统一去重。
- **文字块定位+局部放大 OCR**（`locate_text_regions`+`ocr_region_pass`，`--region-ocr {auto,on,off}` 默认 auto）：几何闸门收口后未被声明（consumed）且不在已检出文字框内的剩余墨迹 → 9px 膨胀连词 → 连通域 → 文字形态过滤（非细长/非实心/尺寸界限）→ 邻近聚簇成行 → 按墨量降序截断 `--region-max`（默认 400）→ 原图裁切（±10px 边距）→ `--region-upscale`（默认 3，自动回退至最长边 3500px）→ psm 7/6（auto=区域中位高 <80px 用 7）逐块识别 → 坐标缩回原图 → v2 去重并入。新增行 method=region-ocr-pixel，标注 ocr_source=region-crop-upscale。
- **逐字符定位**（`split_line_chars`）：每个文字行输出 `chars` 数组 [{ch,cx,cy,h}]——行框按字符类别宽度（CJK=1em，窄标点 0.3em，字母数字 0.55em）拆分字符中心与字高；角度恒 0（行级框无旋转信息，旋转文字不拆分），为下游"字符中心 0.5×字高"对齐口径供数。
- **规则版构件语义**（`classify_semantic`+`wall_pair_pass`，`--semantic {on,off}` 默认 on）：候选级 `semantic.category` 字段——文字前缀（KZ/GBZ→concrete_column，KL/WKL/L/JL→beam，M/C→door_window，TL/TB→stair）> 轴号关联（长直线+轴号→axis_grid，小圆+轴号→axis_bubble）> 几何形态（门弧 60–130° 小半径→door_swing_candidate，小圆→annotation_circle，长直线→long_line，同轴向平行对（间距 ≤2%短边、长度重叠 >60%）→wall_pair_candidate）。规则按精度排序，首个命中即停；全部保持 review_required，final_quantity=false 不变。image-ocr 侧不携带本能力（无 CAD 语义层）。
- 边界更新：SKILL.md 版本 0.73.0；docstring/contract boundary/report boundary 同步（"不做语义分类"改为"semantic 为规则版候选级构件类别"）。
- 已知限制（如实记录，验证待用户指令）：010 类密集小字读出率仍受 tesseract.js+tessdata_fast 引擎天花板约束，局部放大改善召回但不保证读对；语义规则版为高精度优先的候选级判定，召回有限；region 文字不回填笔画滤字闸门（闸门已先跑）；平行墙对 O(n log n) 窗口法在超长直线极多时可能有漏配。


## 0.72.2 · 2026-12-28 · cad_raster_draw 五级"残墨回收"：Hough 直线提取收闸门外短刻

- 背景：0.72.1 遗留两缺口——①参考斜线 127 条未覆盖，其中 117 条是 9px 45° 短划（bbox≈7×7，过不了 cc-dash-fit 的 bbox 长边 ≥10px 下限）；②漏检横/竖短刻的墨迹 100% 存在于掩膜（h 92 / v 117 条未命中全部有墨），像素是被各级闸门（最短长度/实心率/曲度/文字框）拒收而非图上没有。
- **新增五级残墨回收**（`cad_raster_draw.py`，`--rescue {on,off}` 默认 on）：四级闸门占用之外的残墨点云做 Hough 直线提取——逐角度（1° 步进）ρ 直方图取峰 → 峰内按线向间隙切 run（`--rescue-gap` 默认 4px）→ run 精拟合（PCA 特征分解）→ 过「长度 ≥6px（`--rescue-min-len`）/ 长宽比 ≥2.0 / 曲度偏差 ≤1.2px（弧链拦住）/ 文字框 80% 口径 / 与先前线段重复」闸门才输出 `residual-fit` 候选。已闸门笔画（含被文字框/重复闸门拦下的）的像素先行声明占用，不重复回收。
- **方案取舍记录**：连通域方案被否——抗锯齿把细斜线拆成 <8 点碎片（fit_line_pca 最少 8 点直接拒收，001 实测 874 个残墨域中 408 个 ≤3px）；1px 8-邻域膨胀预连接又把短划与交叉墨迹链成大 blob 触发曲度拒绝（001 覆盖短划的 71 个膨胀域中 20 个 curv 拒绝）。Hough 不依赖连通性，天然跨间隙、抗交叉污染。
- **密集扫描件防失控**：发射条数上限 `--rescue-max-lines` 默认 600（Hough 峰内点数贪心序先收大结构）——合成扫描件实测残墨回收 4154→602，001 仅 45 不受影响。
- **001 实测（横/竖坐标对账 + 斜线中点对账）**：横 70.6% → **76.0%**（238/313）、竖 66.8% 持平（213/319）、合并 68.7% → **71.4%**（451/632）；arc 20/34、circle 27/31、text 38/49 保持；残墨回收 45 条中 37 条（82%）中点落在参考线 8px 内、疑似误报 8 条；耗时 41s（Hough +8s）。
- **遗留（如实记录）**：斜线 1/127——68 条短划中点落在 OCR 巨型合并框内（双通 OCR 产出宽至 4006px 的行幻觉框，字符密度 <0.5 字/百 px）被文字框闸门拦住；框内字符笔画与短划无可靠判别器（框内墨迹数、局部邻域 20px 密度两个特征的真实/字形分布均区间重叠），放宽闸门实测引入 ~65 条字符笔画误报，不划算。15 条短划像素被上游组件/笔画占用，rem3 墨迹留存 102/117。
- 同步：image-ocr `raster_recognize.py` 0.6.1 同源移植（001 输出 h/v/rescued 与 cad 版一致：86/134/45），见其 CHANGELOG。
- 回归：001 与合成扫描件两份契约 `cad_validate` PASS；self_test 7/8 pass + 1 skip（real_dwg_regression，同历史口径），0 失败。

## 0.72.1 · 2026-12-28 · cad_raster_draw 四级流水线重构（位图几何召回倍增）

- 背景：用户复核 001 判不达标。对账发现 759 条参考 line 在二值图里 100% 存在，差距全在分段粒度——参考按 CAD 惯例把墙线在交叉点断成小段（中位长度 31px、353 条 <16px 虚线/短刻），旧「投影条带 + min_len≈120px」口径 line 命中率仅 34.7%。
- **四级流水线**（`cad_raster_draw.py`）：① 长线投影条带（≥min_len，矩形清涂，保弧不被笔画吸收）→ ② 组件级分类（斜线 PCA/圆 Kasa/RANSAC 弧/短段兜底，圆弧命中组件的像素声明占用）→ ③ **正交笔画分解** `decompose_strokes`（整图行/列游程按双向半宽重叠聚类 + 同轴碎片回拼 bridge≤12px + 实心闸门滤弧链 + 曲度拒绝 1.2px）→ ④ 笔画段与先前线段去重（同向类+垂距≤6px+重叠≥60% 短者）。
- **文字滤除修正**：原「中心在 OCR 框内即滤」把穿过房间名标签附近的虚线也滤掉（001 实测 90 条未命中横段中 44 条因此丢失），改为「笔画长度 80% 以上落在文字框内才滤」；OCR 前置（文字框供滤字）。
- **001 实测（横/竖段坐标对账 reference）**：h 70.6% / v 66.8%，合并 **68.7%**（0.71.0 为 34.7% 计数口径）；arc 20/34、circle 27/31、text 38/49 保持 0.71.0 水平；合成扫描件回归正常，契约 cad_validate PASS×2。
- **遗留**：参考斜线 127 条基本未覆盖（连通域斜线拟合只出 3 条长斜线，虚线短斜段靠 cc-dash/frag 兜底）；文字邻接区短段（44 条）与 <16px 短刻仍部分漏检；回拼与闸门参数按 001 调优，其他图幅未验证。
- 同步：image-ocr `raster_recognize.py` 0.6.0 同源移植（算法一致，见其 CHANGELOG）。


## 0.72.0 · 2026-12-28 · 板兜底二：梁网格单元切分（不画板轮廓的 PKPM 类结构图）

- 背景：跨图实测最大缺口——004（PKPM 大项目）slab 候选 78 条 vs reference 1495（其中楼板 1370）。根因：PKPM 类结构图**不画板轮廓**，板区域由梁网隐含划分（reference 楼板尺寸中位 9.3m²、典型 2.5×8.65m，全部是梁间格），"0"层 7681 段里 6927 段短于 3m（钢筋符号/短划线），闭合回路兜底只抓到 6 条。
- **新增 `grid_cell_slabs`（`cad_member_geometry.py`）**：梁候选中心线聚类成正交网格坐标（snap 200mm），相邻网格线围成的矩形若四边被线段覆盖 ≥60%（`edge_cover` 记录四边实值；梁线在柱处断开、端头伸入柱心靠端头延伸 400mm 公差吸收）→ 板格候选 `grid_cell_fallback`，review_required、`final_quantity=false`。边界证据只取梁中心线（不引轴网长线，防跨楼空区幻格）；与既有板候选（轮廓/回路）尺寸相当（≤4×格面积）且重叠过半则去重。
- **噪声防线=连通分组闸门**（替代图幅硬闸）：相邻（共边）合格格连通成组，组内 <4 格的孤组丢弃——真实梁网产出大片连通格（004 实测组规模 127/93/52…），梁表/图例区只有零星孤格。不用图幅硬闸的原因：大总图（004 梁网范围 283m×1126m）图名只落局部角落，图幅 bbox 会漏掉 90%+ 真实板格（实测 1128 格仅 56 格落图幅内）。
- **去重条件教训（当场修复）**：首版去重用"与既有板 bbox 重叠>50% 即跳过"，但 `slab_contour` 候选 bbox 是连通段簇外接框、可能覆盖整层平面，把 1128 格杀到 38 格；加"尺寸相当（≤4×格面积）"前提后恢复。
- **实测口径（如实记录）**：004 slab 总数 78→1113（grid 1040 + loops 6 + contour 67），vs reference 楼板 1370，召回 76%；格子面积中位 9.9m² vs reference 9.3m² 吻合，但 reference 板长边更 长（2.5×8.65 vs 我们 3.05×3.8 偏方）——次梁单方向布置的格子在图上可能以虚梁/单线表达，配对不上如实漏收。preliminary 001 结构 +368 格（10+ 个大连通组、边覆盖 ≈1.0、5–10m²，真实梁网）。回归 001–005 全量：建筑图全部 0 格（无梁特征不启用），003 结构 +47、002 结构 +17、005 结构 +0，无假阳性爆炸。
- 闸门参数全部可调：`cover_ratio`/`edge_tol_mm`/`end_ext_mm`/`snap_mm`/`area_min_m2`/`area_max_m2`/`min_group_cells`/`max_cells`。summary 新增 `slab_grid_cells`/`slab_grid_truncated`；候选 evidence 带 `group_size`（连通组规模，供下游判断孤格风险）。
- 回归：self_test 7/8 pass + 1 skip（real_dwg_regression，同历史口径），0 失败。

## 0.71.1 · 2026-12-28 · 跨图实测修复（14 套样图/预赛图实跑暴露）

- 背景：用 AI4E-2026 样题 002–005 与预赛 001–010 共 14 套图（30 个 DXF）实测，暴露 3 个运行时缺陷与 1 个格式兼容缺口，全部当场修复并复测。
- **run_cad.py 解释器优选顺序修正**：原逻辑把 `~/.cache/codex-runtimes` 里的 Python 排在 PATH 之前，本机切到 codex python 3.12 后，vendor 里按 3.13 ABI 编译的 numpy C 扩展不兼容 → `import ezdxf` 失败 → 块几何展开全空（text 正常，极具迷惑性）。改为当前/PATH 解释器优先、codex 运行时仅回退。实测 002 architecture：修复前 segments=0，修复后 156477 段/4602 块。
- **cad_scan.py 详情 JSON 落盘抗脏字符**：ezdxf 解码文本可能含未配对代理字符（preliminary 003 实测），`write_text` 炸 UTF-8（surrogates not allowed）且 detail JSON 写成 0 字节；写前整串 `encode("utf-8","replace")` 降级清洗。
- **cad_member_geometry.py 无轴网崩溃**：`nearest_grid_intersection` 无轴网图层时返回 `None`，墙/柱调用处直接解包 → TypeError（preliminary 001 等实测；001 样题有轴网从未暴露）。改为返回 `(None, None)`。
- **cad_member_geometry.py detail JSON 兼容读取**：`--detail-json` 产物的几何在 `block_geometry[].segments`（dict 形态 {kind, geometry, layer}），顶层 `geometry_segments` 为空数组；此前只读顶层导致候选全 0。iter_segments/mm_scale 加回退分支。
- **14 套图实测口径**（候选全量/主图幅 vs reference）：墙 002: 847/740 vs 404、003: 719/565 vs 424、005: 218/218 vs 317；梁 002: 259/173 vs 206、005: 464/464 vs 511——量级同区间但方向不一：柱与 door_window 在部分图显著偏大（复制图幅+图例/填充噪声），板兜底在大项目（004: 78 vs 1495）明显不足。候选级证据能力，不算量，如实记录。
- 回归：self_test 7/8 pass + 1 skip（同历史口径），0 失败。
- 并发说明：本条目与 0.71.0（栅格通道）来自两个并行会话，manifest 版本号曾短暂被 0.70.1 覆盖，已按 0.71.1 顺序收敛，0.71.0 的条目与 cad_raster_draw 注册未受损。

## 0.71.0 · 2026-12-28 · 栅格图纸通道：扫描 PDF 渲染链统一 + 位图几何/文字薄层 cad_raster_draw

- 背景：扫描型 PDF 通道此前依赖 pdftoppm，部分机器缺装且 pymupdf 无预编译轮子（3.13 无 wheel 构建失败），扫描件识图整链断裂；PNG/JPG 纯位图图纸只有横/竖投影 graphic 模式（降采样 ≤2400、200 条硬上限、无斜线/圆/弧）。
- **渲染后端统一（`cad_pdf_ocr.py`）**：渲染链 `pdftoppm → pypdfium2 → sips`（仅第 1 页）顺序回退，新增 `--renderer {auto,pdftoppm,pdfium,sips}`；后端选择进 OCR 缓存参数指纹（换后端自动失效旧缓存）；实际后端记入每页 runtime 与 `cache.renderers_used`；全缺时明确报「缺渲染后端」并给装法，不静默失败。dpi↔page_bbox（PDF 点）换算口径不变。修复 sips 兜底：sips 对 PDF 出 RGBA 透明底（转灰度全黑），统一合成白底后再 OCR（2026-12-28 实测修复后 OCR 67 行 vs 修复前 0 行）。
- **本机实测（2026-12-28）**：`~/.cache/codex-runtimes/.../override/pdftoppm` 实际存在且可运行（v26.05.0），auto 链首选命中——修正了「pdftoppm 全部未安装」的旧结论。三条链对真实项目 PDF（4.6m 双笼基础图）全部跑通：pdftoppm 49 候选 / pdfium 49 / sips 36（sips 72dpi 重采样画质低，候选少为如实结果）。
- **新增 `scripts/cad_raster_draw.py`**（`run_cad.py cad_raster_draw 图.png --out-dir 目录`）：PNG/JPG/渲染位图的几何+文字候选薄层，只用 numpy+PIL（禁 cv2，本机无轮子）：灰度+OTSU 二值化（自动判墨色极性，支持蓝图）→ 横/竖线行列投影条带 → 剩余像素行行程+并查集连通域 → 细长域最小二乘方向拟合 line（含斜线/投影漏收正交线）、环状域 Kasa 圆拟合+内点率+角覆盖判 circle/arc（带起止角）。取消 ≤2400 降采样与 200 条硬上限：条数/最短长度随尺寸自适应、可参数化（`--min-line-frac`/`--min-cc-len`/`--max-lines`/`--max-side` 等）。文字调本机 `ocr_image --json` 行级框，复用 `cad_pdf_annotations` 工程标注规则（`engineering_annotations` 字段），几何候选挂 `nearby_texts` 邻近文字关联。
- **语义边界**：只输出几何+邻近文字关联候选，**不做 30 类工程对象分类**；全部候选进 `review_required`、`final_quantity=false`、坐标单位=像素（`--max-side` 降采样时自动换算回原图），不参与测量。输出 cad-file-reader/v0 契约，`cad_validate` PASS（实测合成扫描件/001 两份均 PASS）。
- **PNG2SVG 样题 001 实测（4120×1998，13.1s，命中率如实记录不美化）**：line 165/759（21.7%，投影合并长线+虚线小段低于去噪面积下限是主因）、circle 27/31（87.1%，轴号圈）、arc 0/34（0%，门弧与墙线连通导致拟合域不纯）、text 15/49（30.6%，小字 OCR 召回有限；`--psm sparse` 实测召回 42 行但多为单字误读，默认仍 auto）。
- **附带修复（存量缺陷）**：vendor/numpy 为 cp313 编译，run_cad 自举到 3.12 运行时（自带 numpy 2.3.5/PIL 12.3.0）时 vendor 抢路径导致 `import numpy` 崩——graphic/table-grid 模式经 run_cad 全部受影响。`cad_common.py` 新增 `import_numpy_pil()`（vendor ABI 不匹配时剔除 vendor 路径回退解释器自带实现），`cad_pdf_ocr_aux.py` 三处 numpy/PIL 导入与 `cad_raster_draw.py` 统一走该回退；修复后 graphic 模式经 run_cad 实测 status=ok（合成扫描件 91 shapes）。
- **契约**：`cad_contract.py` `CANDIDATE_KINDS` 追加 `circle`/`arc`（纯追加，既有候选不受影响）；manifest scripts 追加 `cad_raster_draw.py`。
- **二轮增强（同日，PNG 识图命中率调优，全部 001 样题实测）**：
  - 虚线小段抢救：面积低于去噪阈值但细长（长宽比 ≥2.5、长边 ≥10px）的小连通域按 `cc-dash-fit` 线段输出（`--min-dash-len`/`--min-dash-aspect`）；
  - RANSAC 弧分离：门弧-墙段连通的污染域，三点采样找圆共识 + 紧公差(0.06r)迭代精化，按角跨度/内点率/内点数闸门出 `cc-arc-ransac` 候选（`--ransac-iters/--ransac-min-span/--ransac-min-ratio/--ransac-min-pts`；min-ratio 0.25/0.30 档实测精度 52%/57%）；
  - 大图分块 OCR：最长边 >2000 时滑窗切块（1400px、20% 重叠）逐块识别，坐标平移回原图后按中心距去重（`--ocr-tile {auto,on,off}`/`--ocr-tile-size`）；
  - `min_cc_len` 默认从跟随 min-line-frac（≈120px）改为自适应 0.025×短边（≈50px），召回短墙段；
  - 修复 `cad_raster_draw.py` 顶部 import 块引用未定义 `SCRIPT_DIR` 导致直接执行 NameError 的缺陷。
  - **001 命中率对比（round1 → round2）**：line 21.7% → **34.7%**（263/759）、circle 87.1% → **100%**（31/31）、arc 0% → **82.4%**（28/34，RANSAC 分离 14 条与参考弧坐标对上，精度 52%）、text 30.6% → **49.0%**（24/49）；耗时 33s。两份契约 `cad_validate` PASS。密集扫描件候选量会显著放大（合成件实测 dash 262/arc 209），属召回优先+全量人工复核设计的预期表现，可用上述参数收紧。
- **三轮增强（同日，全部 001 样题实测）**：
  - RANSAC 弧内点形状鉴别：新增内点角度桶占用率 `angular_occupancy` 与内点 PCA 共线度 `inlier_line_aspect` 两个指标，闸门 aspect ∈ [3.0, 5.0]（`--ransac-aspect-min/max`）过滤直线域/团块域伪圆——001 实测弧精度 52% → **70%**（14/20 对账），真弧 0 损失；RANSAC 圆同步收紧（inlier ≥ circle_inlier）后误报清零；
  - 双通 OCR 合并：分块通（小字召回好）+ 整图通（大字上下文）按中心距/IoU 去重合并（`merge_ocr_lines`），text 49.0% → **77.6%**（38/49）；
  - 虚线共线聚合：≥3 段同轴（角度差 ≤4°、垂距 ≤10px）虚线段互相标注 `dashed_line_group`（members/axis_angle_deg/span_px），下游可识别"这是一条虚线"；
  - **round2 → round3 汇总**：line 34.7%（持平）、circle 27/31（去 4 误报）、arc 20/34（精度 70%）、text **77.6%**；合成件弧 209→132。001 输出 `cad_validate` PASS。
  - **能力外放**：同日 image-ocr（图片文字识别技能）发布 `raster_recognize.py` 通用版（0.5.0），与本脚本同源（算法一致，改动需双向同步），剥离 CAD 语义层、输出通用 `image-ocr/raster-recognize/v1` 报告。
- 回归：手写最小矢量 PDF 走文本型通道分类正常（pdf_type=text_based）；self_test 见当次报告；0.70.0（member_geometry 几何迭代）与 0.69.0 既有条目只增未删改，tch_* 通道未触碰。
- 边界：位图候选无比例/单位/图层，不得用于测量；不做语义分类；公司图纸全部本机处理，不联网。

## 0.70.0 · 2026-12-28 · cad_member_geometry 图幅去重/墙接头/板兜底/弧墙/标高

- 背景：001 实跑暴露同层平面复制图幅把候选数放大数倍、T/L 接头把墙切碎、结构图"0"层板边界无词表可用、弧墙与标高缺失。本版只针对几何质量迭代，不改词表。
- 图幅注册（`cad_member_geometry.py`）：以图名实例为中心建 frame（轴网段就近归属，`--frame-radius` 默认 60000 图面单位），同 (楼层, 视图) 组合多份图幅只认轴网段最多的为主图幅，其余标 `duplicate_of`；候选挂 `frame_id`/`frame_view`/`duplicate_frame`，summary 新增 `frames[]` 与 `by_category_main_frames`（主图幅口径计数）。001 实测：建筑 wall 全量 395 / 主图幅 331，door_window 全量 1271 / 主图幅 652。
- 门窗未依附候选不再静默丢弃：无墙依附且无编号的洞口线输出 `opening_unattached` review_required 候选（001：1005+84 条留证），summary `door_window_unattached` 计数。
- 立面/剖面/大样视图过滤：非平面视图里的门窗候选标 review_reason「非平面视图」，不再与平面图窗混档。
- 墙接头二次合并 `merge_junctions`：同向、offset 差 ≤40、端部重叠或间隙 ≤900 图面单位的线对接成连续段，T/L 接头不再切碎墙（001：建筑墙 531→395）。
- 板闭合回路兜底 `closed_loop_groups`：无名/未归类图层（结构图"0"层）端点两两吸附的闭合回路，面积 9–3000m² 且落在带楼层图名的图幅内 → slab 候选 review_required（001：结构 +24 条）；仅在存在梁/柱候选（结构图特征）时启用，避免建筑图房间/家具回路混入。
- 弧墙弦段拟合 `detect_arc_chains`：全短弦（<2000）连通链 Kasa 圆拟合，残差 ≤max(50, 3%r)、半径 1.5–100m、弧度 ≥30° 才收（001 无弧墙，0 条为如实结果）；弧弦从直线配对输入中剔除。
- 梁链距修复：`merge_collinear` 梁专用 `chain_gap=350`（<柱宽），不再把逐跨梁线跨柱连成整层长链；短于 1500mm 碎线不入候选（001：82→61，去掉噪声）。多跨梁轴网拆分方案实测产生 449 条碎片，已撤销不采用。
- 标高证据：解析「标高 x.xxx / H=x.xxx」与裸值整串标高（`3.900`/`±0.000`，3 位小数限定防误抓尺寸数字，001 图面实测 311 处裸值此前全部漏抓）→ 楼层 z 取**主图幅内标高众数**（`floor_elevations[]` 带 count/total 供下游判断，summary `floor_z_m`；只是证据，不写入几何）。001 修复后：一层 0.0（x9）/ 二层 3.8（x12）/ 屋顶层 10.5（x13）。
- 主图幅两阶段重标定：图幅初选按轴网段数，候选生成后按（楼层+视图）组合内**候选数最多**重选主图幅并重写 `duplicate_frame` 标记——修复复制图幅轴网段数接近时梁等构件几乎全标 dup 的失真（001：结构梁主图幅 15→40，建筑门窗主图幅 652→1086）。
- 修复 `fit_circle` 两处代数缺陷（Kasa 法方程右端项符号、`r²=f+cx²+cy²` 项符号），此前圆心解成镜像、半径差一个量级；合成半圆弧墙用例（r=5000、24 弦段+直墙干扰）PASS（半径 5000.0、残差 0.0）。
- 边界不变：只输出候选，全部 `final_quantity=false`，不算量、不判合规、不出 BIM 模型。

## 0.69.0 · 2026-12-28 · 英文构件词表 + 构件几何落位 cad_member_geometry

- 背景：AI4E-2026 CAD2BIM 样题 001 实测 0 分的根因之一是词表以天正标准层名/中文关键词为主，脱敏层名漏判（`WINDOW` 493 段落 unknown；`0A-S-WALL` 被 architecture 的弱代号 `A-` 子串抢判）；之二是有词表无构件级几何落位。
- 词表（只增不删改）：`packs/structural-geometry/rules.json` member_rules 补 `BEAM`/`BEAM_CON`/`COLU`，新增 window/door/railing 三条规则、stair 补 `STRS`/`STAIR`；layer_rules 补 `COLU` 并新增 window/door/railing/stair；system_rules 新增 architecture、stair 补英文。`packs/doors-windows-stairs-insulation-waterproof/rules.json` 同步补 `WIND`/`D&W`/`RAIL`/`STRS`/`STAIR`/`HANDRAIL`（railing 既有条目 system 保持 stair 不动）。
- `scripts/cad_semantics.py`：LAYER_RULES structure 补 `WALL`/`COLUMN`/`COLU`/`BEAM`/`SLAB`，architecture 补 `WINDOW`/`WIND`/`DOOR`/`D&W`/`RAIL`/`STAIR`/`STRS`/`CURTAIN`；新增通用前缀归一（剥离 `REF_XXXX$0$` 与 `$0$`，正则通用，不写死项目层名）与学科代号段匹配——`A-`/`S-` 这类单字母弱代号改为按分隔符拆段后的独立段匹配，`0A-S-WALL-STONE` 拆成 `[0A,S,WALL,STONE]` 后 `S` 命中 structure、`0A` 不再误命中 `A-`；完整词仍走子串匹配且按规则表顺序先判，annotation/axis 等优先级与历史一致（`0A-A-TEXT`→annotation、`J-家具`→architecture 均保持原行为）。
- 新增 `scripts/cad_member_geometry.py`（`run_cad.py cad_member_geometry`）：构件级几何落位候选薄层。墙=平行双线配对（100–400mm、投影重叠≥30%）→中心线/厚度/起止点；柱=端点吸附闭合轮廓→轴网交点+KZ 编号；梁=200–400mm 线对配 L/KL；门窗=洞口线沿墙定位配 M/C 编号与洞口宽（高 unknown，如实标注）；楼梯/栏杆=中点近邻成组；楼层按图名文字归层（支持「基顶~二层板面墙柱结构平面图」区间式图名）。输出 `member_geometry[]` 候选，全部 `final_quantity=false`，confirmed ≥0.90 / inferred 0.50–0.89 / review_required 三档（挂 `cad_contract`，新注册 section `member_geometry`）。输入兼容 `*.blocks.json`（cad-model/v1 展开件）与 cad_scan detail JSON。
- 001 实跑（2026-12-28，块展开件）：建筑侧 wall 531 / door 16 / window 68 / stair 23 / railing 41，结构侧 wall 77 / beam 82 / column 265 / slab 11；楼层归层全落位。与 reference 数量差异主因：DXF 内同层平面多份复制图幅、立面门窗画在视图位置、板/梁部分画在无名图层。
- 评分基线（临时脚本 `proj/candidates_to_ifc_tmp.py` + scorer_cad2bim.py，仅本地评分用，非技能交付物）：不做图幅对齐 v1=0.68；评分脚本内按轴网匹配做图幅对齐过滤 v2=7.38（column F1 0.4887/R 0.7636、wall R 0.2031，门/窗/梯/栏仍≈0——洞口定位与立面几何对齐属后续任务）。基线分如实记录。
- 回归：self_test 7/8 步 pass、1 步跳过（real_dwg_regression 未提供 --manifest），与 0.68.0 历史基线口径完全一致，0 失败；19 包既有条目只增未删改，tch_* 通道不受影响。
- 边界：cad_member_geometry 只出候选、不算量、不判合规、不出 BIM 模型；跨 DXF 图幅对齐不在技能内（评分脚本临时实现，正式对齐层另行任务）。

## 0.68.0 · 2026-12-24 · 新增 cad_model（cad-model/v1 单图结构化模型转储）

- 背景：bim-generator 的预处理（arch_doorwin 门窗实例=INSERT+ATTRIB+变换；arch_refs 做法/窗台/互校=块内文字、DIMENSION defpoint2/3+measurement、块内 LINE）此前只能 `import ezdxf` 直接读 DXF，违反「识图底座=cad-file-reader」约束且换楼栋即断；下游需要的这几类数据 cad_scan 现有输出没有（ATTRIB 不绑定 INSERT、DIMENSION 只取非 `<>` 文字且无 defpoint、文本无 source_block/块定义整树）。
- 新增 `scripts/cad_model.py`：输出 `cad-model/v1` JSON —— `modelspace[]`（TEXT/MTEXT/INSERT/DIMENSION/LINE/LWPOLYLINE）+ `blocks{name:{base_point,entities[]}}`（全部非匿名块 + 从模型空间可达的 `*U`/匿名块，INSERT 带 `matrix:[a,b,c,d,e,f]` 与 `attribs[{tag,text,layer,x,y}]`，DIMENSION 带 `p2/p3/measurement/text`）+ `stats`；DWG 输入自动 ODA 转 DXF（`read_cad.convert_dwg_to_dxf(prefer_oda=True)`，临时目录用完即删）；文字走 `cad_scan.normalize`（`\M+5XXXX` 解码）。
- 实测：1# 平面图（31MB DXF）10.3s → 719 块 / 230 模型实体 / 15 处顶层 ATTRIB / 3,002 标注；8# 立剖面 14.6s → 741 块 / 3,757 标注，`7#门窗` 617 实体、`户型大样图` 3,654、`8# 墙身大样` 1,621 齐全；8# 结构 7.6s 含 `8#层高表-195`；总说明 7.1s → `建筑做法` 4,755 实体。
- 兼容：纯新增命令，不改 cad_scan / 既有输出 schema；manifest scripts 追加 `scripts/cad_model.py`。

## 0.67.1 · 2026-12-24 · 块内/模型文字 \M+5XXXX（GBK MBCS）转义解码

- 根因：AutoCAD MBCS 转义 `\M+5XXXX`（XXXX=GBK 双字节 hex）在 10# 结构图块内大量出现（24,364 条文字中 8,723 条），0.67.0 的 `normalize()` 只处理 `%%130~%%134/%%c/%%d/%%p/%%%%/\U+XXXX`，未解码 `\M+5`，导致层高表/说明文字全部乱码、层高表提取 0 结果。
- 修复：`cad_scan.py` 新增 `_decode_mif()`（`bytes.fromhex(XXXX).decode("gbk","replace")`），注册进 `normalize()`；并在两处文字记录出口统一调用：① `--with-mtext` 的 TEXT/MTEXT/ATTRIB 记录（`normalize(txt)`）；② 流式 DXF 记录（`normalize(clean_mtext(txt))`）；③ `--block-expand-full` 块内 texts（0.67.0 已加 `tx = normalize(tx)`）。
- 实测：`normalize(r'\M+5D7A2\M+5A3BA1.')` → `注：1.`；10# 层高表解码后逐行可读（-1F 建筑 -5.600/结构 -5.650，1F ±0.000，17F 47.200，18F 50.150，机房层 53.100，屋顶层 56.050，砼 C45~C30）。
- 兼容：仅影响含 `\M+5XXXX` 的文字；无该转义的文字输出不变；不改变命令行参数与输出 schema。

## 0.67.0 · 2026-12-23 · 块展开新增 full 口径（--block-expand-full，默认口径不变）

- 新增 `--block-expand-full`（配合 `--with-block-expand` 写进 detail.json 的 `block_geometry[0]`）：`expand_block_geometry(..., full=True)` 时按出现逐次展开嵌套块（用祖先链拦环，同层多个同名嵌套块各自展开，不再被一个顶层 INSERT 的 visited 集裁掉），并输出 `CIRCLE`（12 段折线，kind=CIRCLE_POLY）/`ARC`（8 段折线，kind=ARC_POLY）与块内世界坐标文字 `texts[]`（TEXT/MTEXT/DIMENSION，继承 INSERT 图层）；entry 增 `mode:"full"` 与 `texts`。
- 折线/圆弧按块矩阵对局部点做仿射（旋转/缩放随块生效）；闭合 LWPOLYLINE 在 full 模式补闭合边。
- 修复：`Insert.matrix44()` 在 ezdxf 1.4 不再暴露 `m11/m41` 属性，旧代码 `try` 落回退时丢掉块基点（仅影响非零基点块，8# 结构图 396 条文字坐标偏移）；新增 `_m44_affine()` 用 `mm[行,列]`/`get_row()` 取值并按行向量约定转置 2×2 旋转块（`m00,m10,m01,m11,m30,m31`），顶/嵌套 INSERT 三处统一。修复后 8# 结构图 texts 15,700、住宅建筑总说明 texts 16,342 与旧 virtual_entities 展开逐条一致，bbox 回归正常量级（结构 [0,0,1008000,1158300]；总说明 [-0,-1151880,105125,0]）。
- 实测给排水 P-8# 图：texts 18586 与旧展开逐条一致；VPIPE 15849 段一致、W-PIPE 9718 vs 9716；段数 593112（多出部分为嵌套块内保温层图案的圆弧重复实例，下游按图层过滤）；耗时约 33s。
- 兼容：默认 `full=False` 保持旧口径与旧输出字段不变；DWG 的 full 模式未实现，返回说明提示先转 DXF（下游统一用 DXF 调用）。

## 0.66.2 · 2026-12-20 · 低内存转换图层保真（修复 --no-colors 图层塌缩）

- 根因：`convert_dwg.py --no-colors` 走 `include_styles=False`，实体不注入 `dxf["layer_handle"]`，所有实体被写到默认图层"0"，图层归属全部丢失。此前为规避 OOM 不得不用 `--no-colors`，代价就是图层信息全丢。
- 修复：`vendor/ezdwg/convert.py` 在 `preserve_colors=False` 时，用轻量的 `raw.decode_object_entity_layer_handles(path, handles)` 按实体句柄批量补回图层句柄，再复用已有的 `layer_name_by_handle` 写入真实图层名。绕开会构建十万级 style 全表并 OOM 的 `decode_entity_styles()`。
- 安全性：`decode_layer_names` 450 条/0.5s/117MB；12.4 万条 LINE 的图层句柄批量解码 0.8s、RSS +37MB。16.9MB 建筑 PM 图低内存转换实测 20.2 万实体、峰值 RSS 约 404MB、恢复 352 个图层（A-WALL/柱/楼梯/轴网等），无 OOM 复发。
- 兼容：不改 `--no-colors` 命令行语义、不改 `include_styles=True` 路径、不改大图前置闸门与独立进程看门狗；`--no-colors` 从"丢图层"变为"保留图层名但不解析颜色"。

## 0.66.1 · 2026-12-20 · 内存看门狗重写（修复 60GB OOM）

- 根因：`mem_guard.start()` 是进程内 daemon 线程轮询；主线程卡进 ezdwg bulk 解码（不释放 GIL）时线程拿不到调度，`--cap-mb` 完全失效。2026-12-18 处理 16.9MB 建筑 PM 图卡两天、涨到 60GB、耗尽整机内存。
- `mem_guard.py` 重写：`start_external()` 改为 **fork 独立进程**看门狗，独立 GIL，外部读目标 RSS（macOS libproc / Linux /proc / psutil 兜底），超限直接 SIGKILL 被监控进程；目标退出后看门狗按 ppid 变化自行结束，不留孤儿。无 fork/读不到内存时降级回进程内线程并明确告警。
- `convert_dwg.py`：`start_watchdog()` 优先挂独立进程看门狗并返回可诊断状态串；新增大图前置闸门——>8MB 旧版 DWG 未带低内存参数（`--no-colors --modelspace-only --types ...`）时拒绝全量解析并给出建议命令，需承担风险可加 `--force-full`（仍受内存闸约束）。
- 验证：独立看门狗在父进程忙循环（不协作）下仍能 SIGKILL（EXIT=137）；前置闸门对 16MB 图秒回 `needs-low-memory`；`cad_common.start_mem_guard()` 下游入口同步启用独立进程；四份活跃副本哈希一致、全部 py_compile 通过。
- 备份目录 `.backups/` 不改动。

## 0.66.0 · 2026-12-17 · 识图交付物补强 + PDF/OCR 能力扩展

- 修复 `doctor.py` 中 `qto_validate.sh`→`.py` 笔误，qto_linkage 自检转绿。
- manifest 补登记 4 个既有脚本（cad_pdf_annotations / cad_pdf_ocr_aux / cad_compliance_check / cad_evidence_card），修复发布漏带；隔离 `--help` 误产物与运行时报告。
- 新增规范合规四态判定（`cad_compliance_check.py` + `rules/compliance_limits.json`，无出处不判、pass / fail_candidate / needs_input / needs_source）；补消防车道净宽≥4m 带出处种子。
- 新增 PDF 矢量文字坐标证据卡（`cad_evidence_card.py`，SVG 重绘非截图）与工程标注识别层（`cad_pdf_annotations.py`：标高/比例/坐标/钢筋/尺寸/轴号等）。
- PDF OCR 增强：`cad_pdf_ocr.py` 增 dpi/deskew/binarize/auto-rotate 与缓存指纹隔离、uncertain 透传、旋转页 bbox 防伪造。
- image-ocr 辅助通道 `cad_pdf_ocr_aux.py` 扩展为 5 模式：title-block/table/crop（同页横竖混排分区旋转）/table-grid（投影法测表格线+sparse OCR+疑似合并单元格候选）/graphic（线段几何候选+邻近文字关联）；均零伪造、需人工核对。
- 新能源规则补术语依据与「直流舱/交流舱」同义词。
- 坐标系图面声明读取能力（`cad_survey.py`）补齐真图使用口径：图上写明才采信，不从坐标量级猜。
- 全部验证样本为合成或脱敏数据，不含真实工程图纸。

## 0.65.0 · 2026-12-14 · 天正四通道 + SkillHub 开箱

- `tch_semantic` 四通道原生后端：墙/洞口/尺寸标注/多类对象，macOS x86_64/arm64 随包。
- 0.65 变体兼容：房间明文 T20 布局、组合门窗 37/39 位子件头、墙头 raw=512/516、墙 flags 高位显示位。
- 新增 `tch_bootstrap` 自动引导/执行位自愈/受控下载钩子；`tch_semantic` 增加缓存、复核摘要和版本口径。
- 新增 `tch_review_pack`、`tch_overlay`、`tch_golden`、`tch_bench`、`tch_release_check`，补齐拒收审计、复核覆盖层、golden 回归、性能测量和发布校验。
- 对外版本改为纯 `0.65.0`；`wb-tch-semantic` 仅作内部构建标识，不再让技能名/版本号变长。

## 0.62.1 · 2026-12-10 · 发布包起动器与 Python 3.9 兼容修补

- `scripts/cad_coords.py` 修复 Python 3.9 不支持的 PEP 701 f-string 嵌套，`/usr/bin/python3 -m py_compile` 不再语法失败。
- SkillHub 轻量包保留 13 个下游实际调用的 shell 环境入口：`install_vendor`、`ensure_runtime`、`setup_linux`、`run_preflight`、`run_cad`、`cad_scan`、`cad_statesync`、`cad_validate`、`cad_measure`、`cad_compare`、`cad_normative`、`cad_landscape_geometry`、`convert_dwg`。
- `tools/build_skillhub_pack.py` 新增 `--zip-out`；manifest `scripts` 改为按包内实物递归收集并逐个核验；zip 打包已改写后的 `out/`，不再打包原始源目录。
- `SKILL.md` 压到 8 KB 目标内，核心入口与硬规则保留，长篇细节路由到 `references/on-demand.md` 与 `docs/`。
- 当前回归：`pytest scripts/tests` 为 364 passed / 2 skipped / 1 xfailed；统一自检为 7 pass / 1 skip / 0 fail（`verified_state=PARTIAL`，缺真实图纸 manifest）。


## 0.62.0 · 2026-12-04 · 自检不再「没测算过」、规则真继承、面积与坐标越界落地

三项收尾，都是 0.61.0 里留了口子没闭合的地方。

### 1. `self_test` 的 `ok` 不再吞掉跳过项

之前 `ok` 只表示「没有失败」，`real_dwg_regression` 没给 `--manifest` 时恒 SKIP，报告照样写
`ok: true`——等于「没测却显示全绿」。

- `summary.ok` 改为「无失败 **且** 无跳过」，并新增 `verified_state`（`PASS`/`PARTIAL`/`FAIL`）。
- 退出码与 `ok` 解绑：默认只看失败（`summary.exit_code`），避免无 manifest 的环境里自检恒返回 1、
  整个工具不可用；要严格退出码加 `--strict`，此时未验证即非 0。
- Markdown 报告的总体状态改用 `verified_state`，旧报告缺该字段时按计数推算，仍可读。

### 2. 规则继承从「代码里取值」变成「数据里声明」

0.61.0 把 `scale_pattern` 收进 `packs/_common.json`，但 pack 与公共文件之间没有正式关系，
只靠消费方调 `common_pattern()`。现在：

- `load_rules()` 支持顶层 `extends`（字符串或列表，可多级），先合并公共规则、再合并本文件、
  最后合并同目录 `rules/*.json`；`_` 开头的顶层键当注释，不参与合并。
- 19 个 pack 与 `rules/{elevation,hygiene}.json` 均声明 `"extends"`，`grep -rn '_common' packs/` 有实据。
- 继承链出现循环、或 `extends` 指向不存在的文件，直接抛错——静默跳过等于把「继承」变回「各写一份」。
- `common_pattern()` 保留为兜底，pack 内显式同名键仍优先（单专业特例可在 pack 内注明原因覆盖）。

### 3. 补上 A-2 两条要求在代码里原本不存在的能力

原任务要求「闭合多段线面积断言（含 bulge）」与「越界坐标提示」，但全库既无 `seg_area`、
也无相对/越界坐标判定——没有实现就没有契约可断言，0.61.0 没有编假测试。本版补实现：

- `cad_common.polyline_area()`：支持 LWPOLYLINE 的 bulge 圆弧，外凸加弓形、内凹减弓形。
  纯鞋带公式会把圆角、圆形构件算成内接多边形，面积系统性偏小且看不出偏了多少。
- `cad_scan --with-area`：输出 `closed_areas`（图层、顶点数、是否含圆弧、面积，图纸单位²）。
  仅 DXF；DWG 在 `notes` 里明说要先转 DXF，不静默给空表。
- `cad_coords` 新增 `warnings`：全部坐标绝对值 < 1000 提示「疑似图纸局部坐标，不能直接放样」；
  出现 > 1e7 的坐标提示「超出常用高斯投影带范围，核对是否误读」。JSON 与 Markdown 同步出现。

测试从 338 增至 361（新增 23 条，0 回归），`1:20000` 不再被截成 `1:2000` 的回归仍在守。

## 0.61.0 · 2026-12-04 · 端到端断言、比例尺正则收敛、静默吞异常清零

本版未单独发布，内容已全部含于 0.62.0，保留记录以便对照补丁。

- **A 端到端测试**：为 `cad_scan` / `read_cad` / `cad_earthwork` / `cad_coords` / `cad_elevation` /
  `cad_survey` / `cad_floor_table` / `cad_construction_joint` 补断言型测试；新增 `cad_tch --gate`
  与完整模式一致性断言（含反向验证：故意改错 gate 结论必须 FAIL）。
- **B 规则抽取**：`scale_pattern` 18 处定义收敛到 `packs/_common.json` 的 2 个定义；
  `structural-geometry` 的 399 字符 `rebar_pattern` 拆为 4 条具名子模式，20 条样例新旧等价。
- **C 静默吞异常**：36 处 `except Exception: pass` 改为 `swallow()` 记账，被跳过位置与次数进
  `detail.swallowed` 与输出 warnings。

## 0.60.6 · 2026-12-04 · 补 5 个启动器、修正看图工具表述

- 补 `cad_tch` / `cad_triage` / `cad_oda_install` / `cad_preflight` / `cad_contract` 的 `.sh` 与 `.cmd`。这 5 个此前只有 `.py`，SKILL.md 承诺的「三平台三入口」缺两个，Windows 用户敲 `scripts\cad_tch.cmd` 会失败；`run_cad.py` 兜底一直可用，故属入口层不一致，非功能缺失。
- 修正「任何非天正软件（含各类看图工具）都画不出这些对象」：本机 Mac 版 CAD 快速看图 4.2.4 可正常显示（二进制含 `TCH_ChangedEPK12OdDbData`），原句会导致「这张截图不可能来自这份图」的误判。
- 修正错别字「身高主力标注」→「标高与中文标注主力」。
- 拆分 SKILL.md 第 72 行千字红线为「判定 / 引擎顺序 / 禁止 / 转换纪律」四段，内容未删。
- 去掉正文里过期的「文字 3212 / 图层 107」具体数字。
- 打包排除 `work/`（6 个本地备份目录，508 KB），新增 `.gitignore`。

## 0.60.5 · 2026-12-04 · 简介回到 0.54.7 口径，只加一句天正

上一版把简介重写成了大段功能清单，偏离了用户熟悉的样子。按「参考 0.54.7、只很少增加天正」的要求改回：

- `summary` 用 0.54.7 原句（图上有什么、在哪、可不可信；只识图不算量；覆盖土方/测绘/新能源/…），
  只补一句「支持天正(TCH)图判定，告诉你这张图要不要转 T3」，触发词加 `天正`、`T3`。
- `description` 用 0.54.7 原句，触发词末尾加 `天正`。

代价记在这里：`description` 从 45 字回到 83 字，与 agent-slim 的「单条 ≤45 字」硬指标冲突。
这一项按用户口径优先，不偷偷违规也不假装通过——三审记录里同步标为「用户指定偏差」。

## 0.60.4 · 2026-12-04 · 补上 0.60.3 漏掉的那条回归

0.60.3 上传后几分钟内发现：整改的三条判据只有代码、没有可运行的检查，下次谁把条件放宽回
「大小 + 魔数」没人会红。补到 `self_test.py` 第 8 步（`oda_cache_gate`）：

- 台账对得上且归属可信 → 复用；
- 没有台账记录 / 台账哈希与文件不符 / 文件他人可写 → 都必须重新下载；
- 缓存目录须在用户私有位置、权限 0700，且不含 `/tmp/`。

全程不联网：`urlopen` 被换成抛错，只要走进下载分支就判失败。自检从 7 步变 8 步
（7 通过 / 1 跳过 / 0 失败）。

**为什么是 0.60.4 而不是重传 0.60.3**：SkillHub 不允许同版本号覆盖（`VERSION_EXISTS`）。
0.60.3 尚未通过审核，线上没有用户拿到，这里直接升号；0.60.3 的内容已全部包含在本版。

## 0.60.3 · 2026-12-04 · 安全扫描整改（云鼎实验室 2 项可疑行为）

SkillHub 送检 0.60.2，腾讯安全云鼎实验室给出安全健康度 60、检出可疑行为 2 项、恶意 0 项。
两项都成立，不是误报——它们都源于同一个思路错误：**把全局可写的 `/tmp` 当成自家缓存用**。
本次按报告逐条整改，并把同类残留一次清干净。

### 1. 供应链风险：ODA 安装包复用 `/tmp/cad-reader-oda`

原逻辑把 `tempfile.gettempdir()` 当缓存目录（macOS 上即 `/tmp`），复用条件是「文件 > 1MB 且
魔数正确」。问题在于：DMG 的 `koly` 尾块、MSI 的 OLE 头都能随意伪造，而本模块拿到这个文件后
直接交给 `hdiutil attach` / `msiexec /i` 执行。等于**谁先往 `/tmp` 写一个同名包，谁就获得了
在本机安装任意软件的权利**。

- 缓存目录改到用户私有位置、权限 `0700`：macOS `~/Library/Caches/cad-file-reader/oda`、
  Windows `%LOCALAPPDATA%\cad-file-reader\oda`、Linux `$XDG_CACHE_HOME|~/.cache`。
  可用 `CAD_ODA_CACHE` 显式覆盖。
- 新增 SHA-256 台账 `SHA256SUMS.local.json`：下载完成即记录摘要，复用前**重新计算并比对**。
  没有台账记录 = 不复用，直接重下。伪造魔数不再有用。
- 复用再加一条归属判据：文件属主必须是当前 uid，且同组/他人无写位（`_cache_file_trusted`）。
  台账只能证明「字节没变」，证明不了「是本用户放的」，两者要一起判。
- 删除 macOS 分支的 `xattr -dr com.apple.quarantine`。那一步等于替用户关掉 Gatekeeper 对
  未签名应用的校验。现在改为装完试跑一次，跑不动就把放行命令原样打给用户，由他自己决定。

### 2. 命令执行风险：PDF 后端从 `/tmp/pdflib` 加载模块

`cad_pdf_pages.py` 曾把 `/tmp/pdflib` 放进 `sys.path` 候选，而 `sys.path` 里的目录会被
`import pymupdf` 直接当模块源码执行——/tmp 全局可写，预置一个同名 `pymupdf.py` 即可在用户
下次跑 PDF 识图时执行任意代码。

- 该候选已删除。现在只接受三类来源：用户显式指定的 `CAD_PDF_LIB`、技能自带 `vendor/`、
  用户私有缓存 `~/.cache/cad-pdf-lib`。
- 同理删除 `platform_paths.py` 的 `/tmp/libredwg_install/bin`（可执行文件搜索目录，危害更直接）。

### 3. 顺带清掉的同类残留（报告未点名，但同一个错）

- `python3 scripts/run_cad.py self_test`、`python3 scripts/run_cad.py run_preflight`：`PYTHONPYCACHEPREFIX=/tmp/cad-pycache`、
  `--out-dir /tmp/cad-preflight` 改为 `mktemp -d` 随机目录（`run_preflight.sh` 加了 `trap` 清理）。
  固定路径的 `.pyc` 缓存可被预置，是同一类问题。
- `tools/build_skillhub_pack.py`：打包产物默认路径从 `/tmp` 移到用户缓存目录。

**未改的部分**：`cad_statesync.py` 里的 `/tmp/lis-skill-bus` 只是用来识别「这是 dev 副本」的
字符串标记，不参与导入、不参与执行，保留。

## 0.60.2 · 2026-12-04 · 包完整性修正（不改行为）

交付验收前自查发现两处「文件在、但包不自洽」，都不是运行期 bug，但会让核包的人以为漏文件：

1. `manifest.json` 的 `scripts` 清单与磁盘双向不一致，已补齐到 **230 项、差异 0**：
   - `scripts/cad_triage.{py,sh,cmd}` 三件已在磁盘、也被 `SKILL.md` 引用，却没登记；
   - 另有 10 个 Windows 启动器（`cad_deep_geometry`、`drawing_relation`、`drawing_source`、
     `generate_sample`、`project_aggregate`、`qto_p1_link`、`qto_project`、`qty_prepare`、
     `rebar_grade`、`setup_win` 的 `.cmd`）是 `tools/gen_windows_launchers.py` 生成的产物，
     同目录 `.py` 都在、内容合模板，但一直没进清单——属历史遗漏，不是本次引入。
   该清单是发布与完整性核对的口径，缺一项就会让核包的人以为漏文件。
2. `SKILL.md` 原写「拿到一整个目录先分流，别逐张试」，与「默认一张一张做、由用户逐张确认」
   的实际要求相反。已改为**默认单张**，只在用户明确要求分流目录时才用 `cad_triage`。
3. **`examples/qto-sample/识别/` 在本机丢了**（文档与 `self_test.py` 都还在引用它）。后果不是报错
   而是静默降级：`_iter_qto_samples()` 返回空 → schema 那步一个样例都没验，却因为
   `all([])` 恒为真而报 pass。已从仓库 `0.54.4` 恢复该样例，恢复后实测
   `candidate-v0` 验 2 个、`qto-project-v1` 验 1 个、`cad_validate` 跑 2 个文件，全部通过。
   这类「缺文件→空循环→绿灯」的坑，凡是用 `all()` 汇总检查结果的地方都要防。

## 0.60.1 · 2026-12-04 · 把 Windows 侧补成和 macOS 一样可信

0.60.0 的探测只用 macOS 验证过——那等于只解决了一半用户。这一版把 Windows 补齐，并且
**让 Windows 分支在没有 Windows 的机器上也能被回归**。

### 1. 修掉的三个真问题

1. **Windows 目录回退是摆设**：`_scan_app_dir` 只认 `.app` 包，而 Windows 的安装目录就是
   普通文件夹（`C:\Tangent\TArch20V9`），扫了也记不下来。加 `record_dirs` 参数，Windows
   侧把子目录名也记进候选。
2. **漏了 `C:\Tangent`**：天正默认装在这里，而原清单只有 `%PROGRAMDATA%\Tangent`（通常不存在）。
   现在按 `%SystemDrive%\Tangent` 找，另外补上 `Program Files(x86)` 与 `%LOCALAPPDATA%\Programs`。
3. **厂商目录表缺 `glodon`**：快速看图装在 `Program Files\Glodon\...` 时下钻不进去。

注册表那一段也重写得更稳：`KEY_WOW64_*`/`KEY_READ` 用 `getattr` 兜底（32 位解释器上不至于炸），
并明确 64/32 两个视图都要读——国产 CAD 多数是 32 位，条目落在 `WOW6432Node` 下，只读一个视图
会漏掉一半。

### 2. 怎么在没有 Windows 的机器上验证 Windows 代码

`self_test.py` 新增第 7 步 `env_probe_matrix`：注入一个假的 `winreg` 模块（实现 `OpenKey` /
`QueryInfoKey` / `EnumKey` / `QueryValueEx`）和一棵假的 `Program Files` 目录树，让**真实解析
代码**走一遍，断言 8 条：

- 注册表 `DisplayName` 能读到（6 条去重后仍是 6 条，不因 64/32 视图重复计）
- 目录回退能钻到 `Tangent\TArch20V9`
- 四家（天正/浩辰/快速看图/中望）全部命中，且顺序为 `tarch→gstar→kuaikan→zwcad`
- 无关软件（WPS、Chrome）不误报
- Windows 上首选给天正，且**不出现** Mac 专属提醒
- 转完必须核比例这句在
- 只有 AutoCAD 时明确说「它没用」
- 一个都没有时给出两条出路

这条步骤在任何系统上都能跑，以后改探测逻辑不必等 Windows 机器。

### 3. 两端差异写进文档

`天正` 只有 Windows 版；`CAD 快速看图` 两端都有但 Mac 版功能更少。探测只回答「装没装」，
回答不了「这个版本的菜单里有没有那一项」——这条边界写进 SKILL.md，不让人误以为探测能保证
菜单一定存在。

## 0.60.0 · 2026-12-04 · 要 T3 的时候，先看用户机器上装了什么

### 1. 解决什么

判出「这张图必须转 T3」之后，旧文案只有一句「让出图方在天正里图形导出」。问题是
**每个人机器上装的东西不一样**：有的装了天正，有的只有 CAD 快速看图，有的用浩辰——
三家的菜单路径完全不同，指错一处等于让人白点半小时。而最常见的实际情况是：
用户手上那个看图工具本身就能转 T3，只是不知道菜单在哪。

### 2. 改法

`cad_tch` 新增只读环境探测 `probe_env()`：macOS 列 `/Applications` 与 `~/Applications`
（已知厂商目录下钻一层，覆盖 `Autodesk/…` 这类布局）；Windows 读注册表卸载项的
`DisplayName`（HKLM/HKCU × 64/32 位视图，去重）+ `Program Files`、`Program Files (x86)`、
`LOCALAPPDATA\Programs`、`PROGRAMDATA\Tangent`；两边都再查一遍 PATH（`t3-conv`、
`ODAFileConverter`）。**只列名字，不启动任何程序、不联网、不改系统**，约 1 ms。

命中的程序按「能不能真转 T3」分档，并给出该家的确切入口：

| 程序 | 能不能转 | 入口 |
|---|---|---|
| 天正（建筑/暖通/电气/水/结构） | 能 | 「文件布图 → 图形导出」；批量 `PLZJ` |
| 浩辰 CAD / 看图王 | 能 | 文件 →「天正转换」（`TXDC`）；批量 `IcBatchExport` |
| CAD 快速看图 | 能 | 文件 →「天正转 T3」 |
| 中望 CAD | 能（限建筑版 + `swr_ArchCore.zrx`） | 文件 →「图形导出」 |
| AutoCAD / ODA File Converter | **不能** | 只能看到代理图形或空壳 |

`--gate` 只在 `tch_shell` / `tch_confirmed` 两档（确实要转 T3）才做探测，`tch_cached`、
`tch_text`、`tch_minor`、`not_tch` 不探测也不打扰；报告末尾加一行「本机探测 N 个已装程序：
可用 X」。新增 `cad_tch --env` 单独看环境（不需要图纸）。`cad_scan` 的报告正文第一块同步带出这一行。

### 3. 实测

本机（macOS）探到 18 个程序：`CAD快速看图.app` 命中且能转 T3，`ODAFileConverter.app`
命中但明确标为「转不了」。假目录注入 `天正建筑T20V9.app` / `浩辰CAD看图王.app` 验证优先级
（天正 > 浩辰 > 快速看图 > 中望）与「也检测到…任选其一」的合并文案；空环境与「只有
AutoCAD」两种降级路径分别验证文案。

### 4. 一条必须写进结论的话

转出来的 T3 一律先量一处已知尺寸核对比例再算量——第三方工具转出的 T3 不一定带出图比例，
这一步省不得。

### 5. Mac 版另有坑

本机探到的是 Mac 版快速看图 **4.2.4**（Windows 版已到 6.5.x），两版不是一套功能：
Mac 版菜单明显更少。所以在 darwin 上命中「快速看图」时会额外加一句提醒（找不到就换浩辰
看图王，或让出图方导），不让人对着不存在的菜单空找。

## 0.59.0 · 2026-12-04 · 读图前闸门：几十毫秒说清这张图的底细

### 1. 解决什么

以前「这是天正图」是**读完才发现**的：图层 164 个、文字 7592 条，看着一切正常，
可墙一条都没有——用户不知道是图坏了还是工具不行。判定本身不要 ODA，但旧实现用
`read_graph()` 全量解码，2.7 MB / 5.1 万对象要 **3.9 s**，做不成"读图第一步"。

### 2. 改法

- `probe_dwg()` 换成只解对象头（`ezdwg._core.list_object_headers_with_type`）：
  同一张图 **3.9 s → 25 ms**，类名与数量完全一致（578 vs 578）。旧接口缺失时才退回全量解码。
- 新增 `sniff()`：DWG 走对象头，DXF 按块数字节（16 MB ≈ 20 ms），不转格式、不改原图。
- 新增 `gate()` / `render_gate()`：判定 + 三句人话 + 两条出路，给 agent 直接贴。
  分级 `not_tch / proxy_unknown / tch_minor / tch_text / tch_mixed / tch_confirmed /
  tch_shell / tch_cached`，**按图的构成说话**：
  - 总图全是标注 → `tch_text`：别找对方要 T3，转 DXF 捞数字就行；
  - 平面图 73% 是墙门窗柱 → 要 T3；
  - 只有 4 个天正标注 → `tch_minor`：直接读，别折腾。
- CLI 加 `--gate`（退出码 4 = 天正图，0 = 普通图）；`cad_scan` 解析前先过闸，
  结论排在每个文件提示的第一条，并把闸门命中接进后续 TCH 分支（不再依赖图层名撞上
  `PUB_*` 才触发）。
- **报告正文第一块就是这张图的底细**（`cad_scan` 的 md 里紧跟文件表）：以前这些提示
  只进 stderr 的「[提示]」列表，用户拿到 `文字 3212 / 图层 107` 会以为整张图读全了。
  转过 DXF 拿到实测缓存状态后会**重算一次闸门结论**，报告不会停在「未测」。
- 修 `_actions()` 里 0.57.0 遗留的错误归因文案（R12 展平多出的图元不含天正几何）。

### 3. 两个必须记住的坑

**① 代理对象要单独数，不能只看 `TCH_*`。** 自定义类名没注册时，类型名会退回
`ACAD_PROXY_ENTITY`：实测 `2014-06-13平面布置.dwg` 里只有 4 个 `TCH_*`，另有
64 个 `ACAD_PROXY_ENTITY` + 128 个 `ACDB_PROXY_ENTITY_DATA`。只看 `TCH_*` 会得出
"影响有限，直接读"——正好把最该提醒的那批对象漏掉。

**② DXF 的 CLASSES 注册名不等于图上真有。** 天正保存时把自己所有类都登记一遍，
一张纯标注的总图也会注册 `TCH_WALL`。所以 DXF 侧只能用注册名回答"这是天正图"，
**不能**用它判断"有构件、要 T3"——那要靠逐类计数（DWG 对象头）或完整模式。

## 0.58.0 · 2026-12-03 · 新增「有没有显示缓存」判定

### 1. 为什么这是最关键的一条判定

天正对象的代理图形长度字段（R2010+ 是组码 `160`，之前是 `92`）如果是 **8**，说明这段只有
空头 `08 00 00 00 00 00 00 00`——天正保存时没勾「保存代理图形」。**这份数据不在文件里，
不是读不出来，是根本没有。**

实测（26 张，跨建施/结施/水/暖/电/总图，来自华山与中建院两批真实图纸）：

| 图纸 | 天正对象 | 带显示缓存 |
|---|---|---|
| 科技园 总平面（定位竖向图） | 577 | 0 |
| S1S2#楼建筑初步设计 | 8273 | 0 |
| 华山C地块地下车库水施0617 | 11055 | 0 |
| 其余 23 张抽样 | 0~846 | **0** |

合计 26 张、两万余个天正对象，**没有一张带显示缓存**。结论：用户手上这批图，
天正对象的观感数据从未被保存，任何非天正内核的软件（含看图工具）都画不出它们；
转 R12、换 CAD、自研 310 解释器一律无解。

### 2. 改动

- `probe_dxf()` 新增 `graphics` 统计：`present` / `empty` / `total_bytes` / `max_bytes`。
- 报告新增「图上有没有『显示缓存』」一节，为空时直接给后果与唯一出路。
- `_actions()` 把「未存显示缓存」提到第一条建议；`scan_report()` 与 `cad_scan` 提示同步。
- 顺带确认：`ezdxf.proxygraphic.ProxyGraphic` 是现成的 AcGi 代理图形解释器
  （`virtual_entities()` 直出实体，无需自研）；但**手上没有带缓存的样本可验证**，
  等真遇到再启用。

## 0.57.1 · 2026-12-03 · 更正 0.57.0：R12 拿不到天正几何

0.57.0 说「转 R12 会让 ODA 执行代理图形、把天正对象落成真实图元」——**这个归因是错的，
本版用隔离实验证伪并回改**。原始数据（59492 条 LINE）是真的，但来源不是代理图形。

### 1. 实验与结论

| 实验 | 结果 |
|---|---|
| 原 DWG → R12（含 577 个代理对象） | 59492 LINE / 41184 SOLID |
| 原 DWG → R2018，**删掉全部代理对象** → R12 | 59493 LINE / 41185 SOLID |
| 只保留代理对象、删掉其余实体的 DXF → R12 | 与"再删掉代理"完全一致 |

结论：**ODA File Converter 不绘制代理图形**。转 R12 后多出来的 5.9 万条线来自
`HATCH`→`SOLID` 摊平与嵌套块引用展开，与天正无关。天正对象在 R12 里直接消失。

旁证（量级对不上就不该信）：577 个代理对象的**代理图形(310)总共只有 47 KB**
（中位 82 字节），不可能装下 5.9 万条线。

### 2. 顺带纠正 310/311 的分工

按 DXF 规范：**310 = 代理图形**（AcGi 指令流，位压缩，577 个对象里 CJK 命中 0 条，
扫到的 `S3333` 全是垃圾）；**311 = 实体数据**（天正私有参数序列化，字符串大致沿
UTF-16 对齐，190 条标注 `i=1.80`、标高、轴号全出自这里）。0.55~0.57 一直把两者译反了。

含义：本技能的标注恢复读的是**参数通道**；CAD 快速看图显示走的是**图形通道**。
两条路最终显示同一批文字，但来源不同——所以"文字能捞到"绝不能推论"几何能还原"。

### 3. 改动

- `recover_from_hex()` 参数与 `source` 标签按规范改正（`实体数据` / `代理图形`），
  恢复逻辑本身不变（仍先扫 311、允许中文；310 只出数字）。
- `--explode` / `--tch-explode` 改为**默认关闭**（原来 cad_tch 默认开）。它现在的定位是
  "兼容性展平"：把填充与块引用摊成基础图元，供老软件与简易解析器读，**不含天正几何**。
- 报告「几何展开」一节改名为「R12 展平」，并在正文写明上述 A/B 实测数字，避免再误导。
- `SKILL.md` / `CAPABILITIES.md` 同步更正。

### 4. 那要怎么才能拿到天正几何

只剩两条正路：① 自己写 `310` 段 AcGi 指令流解释器（CAD 快速看图做的就是这件事，
不是逆向私有格式，是重放公开的代理图形）；② 让出图方在天正里「图形导出」成 T3。

## 0.57.0 · 2026-12-03 · ~~天正几何展开（转 R12 让代理图形落成真实图元）~~（归因有误，见 0.57.1）

### 1. 为什么这样能拿到几何

一个天正对象落盘时其实存了**两份**数据：代理数据（组码 310，天正的私有参数——墙厚、
门窗编号、房间面积）和代理图形（组码 311，AcGi 显示指令，即"这个对象在屏幕上长什么样"
的录像）。前者无公开格式，后者本来就是给不懂天正的软件看的。

关键实测：**R12 格式没有「代理对象」这个概念**，ODA 无法把 `ACAD_PROXY_ENTITY` 原样
写出去，只能把 311 段执行一遍再输出成真的图元。科技园总图（578 个 TCH 对象）对照：

| 目标版本 | 代理对象 | 结果 |
|---|---|---|
| ACAD2018 / ACAD2000 | 577 个原样保留 | 几何读不到 |
| **ACAD12** | **0 个** | 多出 **59492 条 LINE + 41184 个 SOLID** |

所以这不是破解，也没有自己写渲染器——把输出格式换成 R12，ODA 替我们做了"重放"。
这正是 CAD 快速看图显示天正图的同一原理。

### 2. 改动

- `cad_tch.explode_to_r12()`：转 ACAD12；`survey_exploded()`：流式清点展开结果
  （图元数/类型/图层/文字/范围），不载入 ezdxf（展开后 DXF 是原图 3 倍大，16MB→41MB）。
- `cad_tch.decode_dxf_unicode()`：还原 `\U+5E02` 这类转义。R12 的 code page 存不下
  中文，ODA 逐字转义；实测 930 条含中文文字一条没少，换回字符即得"科创展示中心"。
- `analyze()` 默认**双轨**：R2018 那份走语义与文字恢复，R12 那份拿几何，报告新增
  「几何展开」一节把两边数字分开列。`--no-explode` 关闭。
- `cad_scan` 新增 `--tch-explode`（批量默认不开，每图多一次 ODA 转换）；`tch` 块新增
  `exploded` 与逐文件几何统计。
- **修了 cad_scan 一个旧 bug**：原来只有"直读读不出东西/图层名乱码"才 fallback 转 DXF，
  于是天正 DWG 只要能直读出普通文字就永远不转，天正代理对象根本进不了报告。现在
  `_tch_hit` 单独就能触发转换。

### 3. 边界（写进报告，不许含糊）

- 拿到的是**显示图形**，不是天正构件：按图层分得清墙/门窗/标注，可量长度、取轮廓、
  算面积；但墙厚、门窗编号、房间名这些参数仍在 310 段里，读不出。
- R12 固有限制：图层名只认 ASCII（`A-墙体0` → `A-____0`）；一部分标注文字被轮廓化成
  SOLID，看得见但取不出字符——所以文字仍以 R2018 那侧的恢复结果为准。
- 转换必须开 ODA 审计，否则在「块记录名为空」处写出无 EOF 的残缺 DXF（转 R12 同样如此）。

## 0.56.0 · 2026-12-03 · 缺 ODA 自动安装 + 恢复精度收紧

### 1. 没有 ODA 就自动装（新增 `cad_oda_install`，第 75 个命令）

ODA 官网要填表才给下载链接，普通用户基本卡在这一步，而 DWG→DXF 只有它转得干净。
实测 ODA 对 File Converter 提供**匿名 guest 直链**（`opendesign.com/guestfiles/get?filename=…`，
301 到 S3 带签名 URL），curl 可直接下：macOS arm64 包 77.8 MB、Linux AppImage 81.1 MB。

- 按平台选最无交互的装法：macOS `hdiutil attach` → 拷 `.app` → `detach`（顺带 `xattr -dr`
  去隔离属性，否则首次运行被 Gatekeeper 拦住，静默流程里没人点「好」）；Windows `msiexec /i .. /qn`；
  Linux 放 `~/.local/bin`，缺 FUSE 时 `--appimage-extract` 解包用其中 `AppRun`。
- 只从官方域名取包 + **校验文件魔数**（dmg 的 `koly` 尾块 / msi 的 OLE 头 / AppImage 的 ELF），
  对不上就删掉报错，不装来路不明的二进制。
- 断点续传（`.part` + Range）：实测国内链路拉 78 MB 只有 ~150 KB/s，断一次要重来七八分钟。
- 默认开启，`CAD_ODA_AUTO_INSTALL=0` 或 `--no-oda-install` 关闭；同进程内只尝试一次，
  不会每个文件都去拉 80 MB。已装时不触发（`find_tool` 命中即返回）。
- `platform_paths` 补 Linux 的 `~/.local/bin`、`~/.local/share/oda-file-converter` 两个落点，
  否则自动装的包自己找不到。

### 2. 标注恢复精度收紧（实测驱动，不是拍脑袋）

同一批图对比后发现：**代理数据(310) 段不可用于中文**。原生天正建筑图 8273 个代理对象里，
310 段钩出的中文 6 条**全是**错位垃圾（`变它`/`戀粉中`/`所钖中`），311 段 84 条里 82 条是真标注
（标高、比例、轴号、「普通窗」「普通门」）。所以：

- 中文只从代理图形(311) 采；310 段仅出数字，且置信度降档。
- 数字串过白名单（`_looks_like_dim_number`）：只认纯数/双行标高/坡度/比例/轴号/楼号/尺寸对/
  天正色卡这几种形态。实测挡掉 `@0@`、`4(4(4(` 这类"含数字就混进来"的二进制残渣。
- 中文两字词要求整词在本图普通文字里出现过（bigram）。单字 60% 判定太松：`变它` 的「变」「它」
  图上都有，组合却一个都没有。
- 结果：S1S2 原生天正建筑图 90 条 → 66 条，垃圾 0 条；科技园总图 106 → 103 条，
  红线类中文（`可规划建设用地范围线`/`建筑控制线`/`河道蓝线`）全部保留。

### 3. `--probe-only` 不再误报「一条都没恢复出来」

此前只判定模式也会渲染「已恢复的图上文字」章节并给出"代理图形段本身是空的"这种结论——
那是**没跑恢复**，不是图上没字。新增 `judged_only` 结论态与该章节的专用措辞。

### 4. 记录"ODA 到底是不是必须的"（实测，防后人重复踩）

| 能力 | 不用 ODA |
|---|---|
| 判定天正图 / 清点对象数 | ✅ 可以（ezdwg 对象表） |
| 坡度类标注（`i=3.64%`） | ⚠️ 部分可以（LibreDWG `unknown_bits` 位解码，23 条） |
| 标高 / 中文标注（103 条） | ❌ 不行（proxy graphics 段 LibreWPG 没读出来） |
| 墙厚 / 门窗型号 / 房间面积 | ❌ 不行（ODA 也不行，需天正图形导出） |


## 0.55.0 · 2026-12-03 · 天正(TCH)图纸：判定、对象清点、代理段标注恢复

天正把墙、门窗、房间面积、坐标、标高存成自定义对象（`TCH_*` / `TDb*`），落到 DWG 里是
`ACAD_PROXY_ENTITY`。此前 `cad_scan` 对这类图**不报错地整类丢弃**：图层 112 个、文字 2269 条
看着一切正常，图上 143 个坐标标注、109 个标高、61 个尺寸像不存在。用户只会得到一句
「图上没有面积」——而真正的原因是「没读」。

### 1. 新增 `cad_tch`：先判定，再讲清楚能读到什么

- **免转换判定**：`doc.graph().entities` 不含代理对象，但 `graph().objects` 的 `type_name`
  是真实类名。实测该总平面图一盘就出 `TCH_COORD 143 / TCH_TEXT 129 / TCH_ELEVATION 108 /
  TCH_DIMENSION2 61 / TCH_ARROW 46 / TCH_MULTILEADER 42 / TCH_MTEXT 36 …` 578 个对象、11 类，
  无需 ODA、不改原图。
- **恢复代理段文字**：从代理图形(311)与代理数据(310)里抠 UTF-16LE 串。天正二进制流开头常有
  半个字节错位，4 个偏移各解一次；**纯数字标注按 ASCII 打分定偏移**（随机字节里出现
  「164.000」的概率极低），**纯中文标注再把「与本图普通文字词表的重合度」计入**——否则
  错位解码出的「乄识/仩捁鷩」会冒充中文混进结果。
- **词表校验**（关键）：用本图 TEXT/MTEXT/ATTRIB 的字符集判别中文真假。同一张图实测：
  不过词表出 1130 条、一半是乱码；过词表出 106 条（194 次），全部有意义，包括
  「地下车库范围线 / 可规划建设用地范围线 / 河道蓝线 / 规划绿线 / 建筑控制线 / 挡土墙」。
- 输出 `.md/.json/.csv`：类清单（27 类中文名 + 可读性）、代理对象按图层分布、恢复出的文字、
  **读不到什么**、下一步三条路。

### 2. ODA 转换加审计兜底（影响所有 DWG 命令）

实测该天正图：关审计时 ODA 在**写文件阶段**中止，留下 14.4 MB 却没有 `EOF` 的 DXF
（`Empty Record name: <AcDbBlockReference> (295)`）；开审计同一份文件完整转出 16.1 MB。
`read_cad._oda_convert` 因此改为「关审计快跑 → 写不完再开审计重来」，并在 note 里标出
可能出现的 `$TD_AUDIT_GENERATED_*` 假图层。

### 3. `cad_scan` 自动接上（不新增参数也能用）

- 图层出现天正特征名（`PUB_TEXT`/`DIM_COOR`/`DIM_ELEV`/`DIM_SYMB`/`tk-*`…）或加 `--with-tch`
  → 做对象表透视；命中即**强制走 ODA 转 DXF**（LibreDWG 丢代理对象，天正图不能用）。
- 明细 JSON 多一块 `tch`：`proxy_total / proxy_by_layer / classes / labels / verdict / unreadable`。
- 提示语改成分得清两种情形：直读失败 vs 直读"成功"但丢天正对象。
- `--no-tch` 关掉全部天正探测。

### 4. 边界（写进报告，不粉饰）

代理段里**没有**房间面积、没有坐标 X=/Y= 数值、没有墙厚/门窗型号语义；中文长句也多不在
段内。要这些必须让出图方在天正里「图形导出」成 T3 或纯 AutoCAD DXF。实测同一张图：
不转换 6.4 s 出判定与类清单，转换 + 恢复 106 条标注。


## 0.54.3 · 2026-11-29 · 补 summary 字段，让平台卡片简介同步（无代码变更）

SkillHub 列表卡读的是技能档案的 `summary`，而 `publish` 只从 frontmatter 取 `summary` 上传。
此前 frontmatter 只有 `description`，`summary` 一直传空，卡片就停在技能创建时的旧文案。
本版把同一句写进 `summary`，卡片简介与 `description` 从此一致。无代码变更。

## 0.54.2 · 2026-11-29 · 简介措辞修正（无代码变更）

`description` 里「覆盖土方/测绘/新能源/楼层表/施工段/图纸卫生/炸块供数」容易被全新用户读成
「这个技能就是做土方和测绘的」。改为「**新增**覆盖……」，把这几项标成后加的能力，
主体仍读作识图与证据提取。仅改 `SKILL.md` 与 `manifest.json` 的 `description`，代码与前版一致。

## 0.54.1 · 2026-11-29 · 仅同步包内说明（无代码变更）

0.54.0 首次发布时，包内 `CHANGELOG.md` 写的还是早期方案（"轻量包保留 18 个 `.cmd`"），
与最终实现不符——实测 SkillHub 对 `.cmd` / `.bat` 都返回 400，轻量包实际是 0 个 `.cmd`，
Windows 入口改为 `run_cad.py` 自动补依赖 + 本地生成启动器。本版把包内说明改回事实，
代码与 0.54.0 完全一致。

## 0.54.0 · 2026-11-29 · Windows 体验：自动补依赖 + 本地生成启动器

0.53.0 把 Windows 启动器做齐了，但 **SkillHub 轻量包里一个 `.cmd` 都没有**：文档写着
"Windows 用 `.cmd`"，用户装下来只见 `.sh`。

### 1. 先撞上平台规则：SkillHub 拒收批处理文件

实测 `skillhub publish` 对 `scripts/run_cad.cmd` 返回 400「不允许的文件类型」，换成 `.bat`
同样被拒。所以上一版剥掉 `.cmd` 不是疏忽，是绕不过的限制；但**把 Windows 入口一起剥掉是错的**。
真正的解法是让 Windows 不依赖批处理文件也能跑通。

### 2. 依赖自动补齐下沉到 run_cad.py（一处生效，三平台都管）

原先只有 `run_cad.sh` 调 `ensure_runtime.sh`，但没人直接用它——大家敲的是 `cad_scan.sh`，
而薄转发 `.sh` 是 `exec python3 run_cad.py cad_scan`，**绕过了 run_cad.sh**；
`pyboot.bootstrap` 又只校验不安装。所以 macOS / Windows 都是"缺依赖就 exit 3，让人自己去找命令"。

现在 `run_cad.py` 在 bootstrap 失败时自行调 `ensure_runtime.{sh,cmd}` 补齐再重试：

- 首次运行打一行「正在自动补齐…」，之后静默；
- `CAD_AUTO_SETUP=0` 关闭；关闭或补装失败时原样打出完整指引；
- 指引文案同步改写：不再提包里没有的 `setup_windows.ps1`，改指向 `install_vendor.cmd`。

### 3. 启动器生成器支持没有 `.sh` 的包

轻量包只留纯 Python，一个 `.sh` 都没有，原生成器只能产出 4 个空壳。现在命令名从
`scripts/<名>.py` 反推，黑名单与 `run_cad.py` 共用一份，Windows 用户装完跑一次
`py -3 tools\gen_windows_launchers.py` 就得到全部 73 个 `.cmd`。

顺带补齐此前漏掉的 10 个 py-only 命令（`cad_deep_geometry`、`drawing_relation`、
`drawing_source`、`generate_sample`、`project_aggregate`、`qto_p1_link`、`qto_project`、
`qty_prepare`、`rebar_grade`、`setup_win`）——它们本来就在 `run_cad.py --list` 里，
只是没有独立启动器。完整包由 63 个 `.cmd` 变成 73 个。

### 4. vendor 就绪判据改看 `_core*.pyd`（真 bug）

`install_vendor.cmd` / `ensure_runtime.cmd` 原先只查 `vendor\ezdwg\__init__.py`。
macOS 完整包里这个文件也在，于是 Windows 用户拷包后被判"已安装"，一跑就
`ImportError: DLL load failed`。改为检测本平台原生扩展 `ezdwg\*_core*.pyd`，装完顺手清掉
从 macOS 带来的 `_core*.so`（Windows 永远加载不了它）。

### 5. 其余修正

- 新增 `docs/windows-quickstart.md`：三步走、为什么必须按本机重装 vendor、排障顺序、常见问题。
- `run_preflight.cmd`：轻量包没有 `scripts\tests`，改为目录存在跑单测、不存在走 `self_test.py`。
- 所有 `.cmd` 括号块内的 `1>&2` 转义成 `1^>^&2`。不转义时 cmd 会把 `&` 当命令分隔符。
- 文档口径统一：`SKILL.md` / `README.md` / `README.en.md` / `CAPABILITIES.md` /
  `references/on-demand.md` / `docs/bus-integration.md` / `NOTICE.md` 从
  「Windows 首次必须先跑 install_vendor」改为「首次运行自动装，失败再手动」，
  并说明 SkillHub 包不含 `.cmd` 的原因与替代路径。

## 0.53.0 · 2026-11-29 · 按三份审查（瘦身师 / 架构师 / ponytail）逐级清理

上一轮审查给了 A–E 五级建议，本轮按级执行。**没有新增识图能力**，只修坏的和搬多余的。

### A · 两个"静默空壳"（比报错更坏的那类）

`cad_doors_windows_stairs_insulation_waterproof.py` 与 `cad_fire_prevention_accessibility_green_energy.py`
各 5 行，用 `runpy.run_path(..., run_name="__cad_deep_geometry__")` 转发到 `cad_deep_geometry.py`。
两个错叠在一起：

1. `run_name` 不是 `"__main__"`，目标脚本末尾的 `if __name__ == "__main__": main()` **根本不执行**
   → 跑完什么都不做，退出码 0。**静默成功**，比直接报错难查十倍。
2. 即使执行了，也没传 `--pack`，而它是 `required=True` → 必报参数错。

上一轮审查判它"坏的死代码，删"。核实后发现**不能删**：`CAPABILITIES.md`、`pack-index.md`、
两个 `packs/*/SKILL.md`、`run_cad.py <子命令>` 都按这个名字取入口，删了要改 6 处文档、
并且 `run_cad.py --list` 会列出分发不到的幽灵命令。所以改成**修**：

```python
sys.argv = [sys.argv[0], "--pack", PACK, *sys.argv[1:]]
runpy.run_path(..., run_name="__main__")
```

三条路径独立验过：`.py` 直跑、`.sh` 直跑、`run_cad.py <子命令>` 分发，都能出 `json/md/csv` 三件套。

### A · 4 个备份残留移出发布包

`cad_earthwork.py.bak-20261128`、`cad_scan.py.bak-20261129`、`cad_scan.py.before-anon-insert`、
`read_cad.py.bak-20261129`（合计 377 KB）不删而是移到 `/tmp/cad-bak-attic`，可回退。
它们本来就不在 `manifest.scripts` 里，但打包会带上。

### B · `description` 400 → 60 字符

`manifest.json` 的 description 塞了"18+1 类专业""塔吊仿射回转中心""园林苗木图例""安装一条命令"
"契约流固化"——全是正文内容，却占着每轮注入的位置。压到：

> CAD/DWG/DXF/PDF 图纸识图：图上有什么、在哪、可不可信；只识图不算量。触发词：识图、图纸识读、施工段依据。

`SKILL.md` front-matter 同步为同一句，两处单一真源。

**没压到审查建议的 45 字**：45 字装不下 `DWG/DXF/PDF` 三个高频触发词。砍触发词换指标是自伤，取 60。

### C · `SKILL.md` 18.7 → 11.7 KB（-37%）

外移两块到 `references/on-demand.md`（只搬未删）：

- **「怎么跑（三平台）」** —— 1200 字符，是我 0.52.0 自己加进去的，把文件从 17.5 推到 18.7 KB。平台内容属按需读取，本不该进常驻。现在常驻只留 3 行（三平台入口 + Windows 必须先装 vendor + 指针）。
- **执行原则里的长尾实测坑** —— Z 通道六条子坑、测绘坐标三坑、土方四来源、图纸卫生、散度判据，合计约 2200 字符。这些都是"碰到具体场景才用"的知识，正好符合按需读取。常驻保留 8 条判据（只识图不算量、不给够算结论、交图清单、断面成果行即表、先低内存、带证据、规范只做元数据、目录与缓存）。

索引表同步补上「跨平台与安装」「识图实测坑」两个小节名，否则按需读取找不到。

### D · 两个轴网入口的分工写清（不合并）

`cad_axis_net`（498 行，只认 LINE 几何，被 `cad_structural_geometry`/`drawing_relation` 当库 import）
与 `cad_axis_networks`（334 行，轴号文字 + 线段佐证，只作 CLI 出契约字段）名字像、路线相反——
前者的 docstring 开头就论证"靠文字抓轴号做不出可用轴网"，后者恰恰走文字。

**不能合并**：合并会让 docstring 自相矛盾，还会把"库"和"CLI 契约"耦在一起。
处理是在两边 docstring 顶部互指，并在 `packs/cross-drawing-aggregation/SKILL.md` 写一条选择指引
（判一致性用 axis_net；出轴号表用 axis_networks；后者 `missing/degraded` 不代表图上没轴网）。

### D2 · 测绘/土方四个入口的执行顺序（上一轮漏掉的 ponytail 项）

ponytail 指出 `survey` / `coords` / `elevation` / `earthwork` 四个入口"分工在各自 docstring 写得很清楚，
不过度，但用户得读 4 份 docstring 才知道顺序"。上一轮我漏做，本轮补在 `pack-index.md` 新增一节。

写之前先核了源码，有两个发现修正了原来的设想：

1. **不是串行扫四遍**。四个入口吃的是同一份 detail JSON，只是各自要求不同的 scan 开关。
   开关取并集一条扫完即可：`--with-mtext --with-insert --with-points --with-geom --with-geom-layer --with-z`。
   这本来就是本技能"同一张图只解析一次"的口径，写成串行反而是错的。
2. **前两步是硬依赖，不是建议**。`cad_elevation` 自称「土方与测绘的前置判定」，
   `cad_survey` 自称「第一件事是判 X 是北还是东」；`cad_coords` 明说"前面 cad_survey 只判了…没出表，
   这一步补上"（3 依赖 2）；`cad_earthwork` 认"图上有没有带 Z 的几何"（4 依赖 1）。

顺序：`cad_elevation` → `cad_survey` → `cad_coords` → `cad_earthwork`，每步附「失败/读不到时怎么办」。
用样例图实跑四步，12 个文件全部产出。其中 `cad_coords` 自己就提示「缺高程：算土方要的是设计标高−自然地面，
本表高程列不可用」——正好印证第 3 步依赖第 1 步，不是编的。

### E · CHANGELOG 切档

单文件 112 KB / 52 个版本条目。主文件保留 0.46.0 起（31.8 KB），0.45.0 及以前移到
`CHANGELOG-archive.md`（78.5 KB），内容原样未删。

### F · 发布前预检修复（预检本身跑不通）

第一次真跑 `run_preflight.sh` 就断了，三处问题：

1. **预检第 1 步与 self_test 口径不一致**。`self_test.py` 早写明「轻量发布包（SkillHub 文件数上限 200）
   不随附 `scripts/tests`，缺失即跳过、不判失败」，但 `run_preflight.sh` 还硬跑
   `unittest discover -s scripts/tests` → 本机没有该目录，必然 `ImportError`。
   改成：有目录就跑 unittest，没有就走 `self_test.py` 六步闭环；另把 `tools/test_*.py` 两个专项回归纳入。
   `pack-index.md` 里「`scripts/tests/`：识图行为回归」也改成如实描述。

2. **脱敏扫描把真问题埋在噪声里**。`cad_release_scrub.py` 把任何两位小数都当「结果数值」，
   一次命中 41 处，其中真该处理的（项目名/绝对路径/真实图号）只有 12 处，其余是
   文件体积（18.7 KB）、建筑标高写法（±0.000）、图幅比例（1:0.707）、规则注释里的阈值来历。
   **加了分级**：`--fail-kinds` 默认只让「绝对路径 / 文件摘要 / 阶段产物名」阻断发布，
   数值类只作提示——因为孤立数值脱离图名后没有识别性，全当阻断等于自己把闸门废掉。
   同时补了非数据语境豁免（体积容量单位、±0.000、1:x、json 的 `*_comment` / `*_note` 键）。

3. **真敏感项清理**：`CHANGELOG.md` 里 12 处项目名与真实图名（结构报审版图号、板图、顶板布置图）
   泛化；一处真实项目名从 CHANGELOG 与 `tools/test_construction_joint.py` 的样例图层名里去掉；
   一处设计院简称改成「某些设计院」；一处坐标系术语改为更规范的「国家高斯-克吕格投影」。
   4 个运行产物（`cad-self-test-report.*`、`doctor-report.*`，含本机绝对路径）与 2.5 MB
   `scripts/__pycache__` 移出/删除。

4. **`CHANGELOG-archive.md` 不随发布包**：0.45.0 及以前的逐条记录含 38 处真实验收数据与
   挂载盘绝对路径，逐条打码会让历史变成一堆 `〈实测〉`，失去参考价值。
   按「不把项目结果写入发布内容」的红线移出到开发者本地。

5. **新建 `rules/release-sensitive.allow`**：`packs/landscape-geometry/rules/plants.json` 里有
   若干带国名或地名的植物品种名，它们是植物学名、与国别议题无关，
   按 `check_release.py` 的官方豁免表机制逐条声明，不做删改。

修完预检：自测通过、脱敏 0 阻断（13 处提示）、SkillHub 合规 **problems=0**、专项回归 9/9 与 8/8。

### G · 打包时才暴露的三个 bug：`--list` 少列一半命令

准备 SkillHub 轻量包时（平台上限 200 个 zip 条目，现状 296），解压验证发现
`run_cad.py --list` 返回 **0 条**。往下挖是三层叠着的问题：

1. **纯 Python 包里 `--list` 为空**：`list_subcommands()` 只扫 `.sh` / `.cmd`，
   而轻量包恰好把这两类都去掉了。
2. **完整包里也少列 26 个**。函数改为解析启动器里的 `exec` 行来提取子命令，
   但凡是「直接执行同名 `.py`」而不是「转发 `run_cad.py <子命令>`」的启动器
   （demo、doctor、self_test、cad_validate、qto_* 等）全都提取不到
   → 63 个 `.sh` 只列出 **37 条**。
   改成**直接用文件名**：`.sh`/`.cmd` 的文件名就是命令名，`run_cad.py <名字>`
   分发时找 `scripts/<名字>.py`，三者天然一致，根本不需要解析文本。
3. **7 个专业 pack 入口在轻量包里彻底失效**：`cad_bridge_tunnel_road_traffic` 等
   只有 `.sh`，内容是转发 `cad_deep_geometry --pack xxx`，没有同名 `.py`；
   纯 Python 包中 `run_cad.py <名字>` 找不到目标文件。为它们补齐 7 个 `.py` 壳
   （与已有的 doors / fire 两个壳同构）。

顺带统一 9 个 pack 入口的链条：原来 `.sh` 里写一遍 `cad_deep_geometry --pack xxx`、
`.py` 壳里再写一遍 pack 名，两处要同步。现在 `.sh` / `.cmd` 一律转发
`run_cad.py <同名>`，pack 名只写在壳里——单一真源。

结果：完整包 `--list` **72 条**、轻量包 **68 条**（差的 4 个是只有 `.sh` 的环境脚本，
轻量包里本就不存在）；轻量包 **178 个 zip 条目**（＜200），带 vendor 后实跑
`cad_scan`、pack 入口、楼层表全部通过。

### 验证

生成器 `--check` 63 个齐全；跨平台 lint ERROR 0；`self_test` 6 步 5 过 1 跳 0 失败；
`test_floor_table` 8/8；`test_construction_joint` 9/9；两个壳三条路径实跑出三件套。

## 0.52.0 · 2026-11-29 · Windows 从"清单里支持"变成"真能跑"

`manifest.json` 的 `platforms` 一直写着 `["macos","windows","linux"]`，但磁盘上的 `.cmd`
**一个都没有**——清单里那 27 个 `.cmd` 全是幽灵条目。Windows 用户照着文档敲
`scripts\cad_floor_table.cmd`，得到的只有"找不到文件"。声明和交付对不上，这比不支持更糟。

本版把 Windows 补齐，并且用"生成"而不是"手写"来保证以后不再漂移：

**1. 63 个 `.cmd` 全覆盖，由 `.sh` 生成**
新增 `tools/gen_windows_launchers.py`：真源永远是 `.sh`，`.cmd` 一律生成。新增一个命令
只加 `.sh`，跑一次生成器，两个平台同时到位。`--check` 用于 CI/发布前确认没有漏。
生成时守四条硬约束：纯 ASCII、CRLF、不带 BOM、开头 `chcp 65001`——Windows 控制台默认
cp936，混进 UTF-8 中文注释会让首行被吞；BOM 会让 `@echo off` 变成乱码命令；不切代码页
则本技能满屏中文 JSON（图层名、复核原因）全是问号。

**2. 三个真实的 Windows 硬阻塞**
- `convert_dwg.py` 顶层 `import resource`：`resource` 是 POSIX 专属，Windows 上
  `ModuleNotFoundError`，DWG 转换链路第一个入口就炸（全脚本仅第 8 行导入、从未使用，直接删）。
- `run_cad.py` 的 `os.execv` 自动换解释器：Windows 的 `execv` 不替换进程而是起子进程后返回，
  父进程会继续往下分发一遍，同一命令跑两次；且 `.py` 在 Windows 不是可执行文件。
  已限定 `os.name == "posix"` 才走 execv。
- `list_subcommands()` 只扫 `*.sh`：纯 Windows 包里 `--list` 会是空的。改为 `.sh` / `.cmd` 并集。

**3. vendor 是平台相关的，Windows 必须自己装一份**
`vendor/ezdwg/_core.abi3.so` 是 macOS 编译的原生扩展，Windows 需要 `.pyd`。沿用包内
vendor 会报 `DLL load failed`。新增 `install_vendor.cmd`（`pip install --target vendor`），
`ensure_runtime.cmd` 缺 vendor 时自动调它。SKILL.md 顶部已写明"Windows 首次使用先跑这个"。

**4. 环境脚本不再"两平台各写一份"**
`demo` 与 `deps_check` 原来只有 bash 实现，现在本体是 `demo.py` / `deps_check.py`，
`.sh` 与 `.cmd` 都转发同一份——避免"改了 bash 忘了改 cmd"。
顺手修掉 `deps_check.sh` 的一处老 bug：`check "vendor/ezdwg"` 的判定 marker 写的是
`ezdxf/__init__.py`（复制粘贴带过来的），ezdwg 缺了也报 ok。新实现把 vendor 是否打包
与能否 import 分成两列，`ezdwg/ezdxf/fontTools/typing_extensions/numpy` 逐项对照。

**5. 防回归**
`lint_cross_platform.py` 新增 `NO_WIN_LAUNCHER`：任一 `.sh` 没有同名 `.cmd` 即 ERROR。
反向验证过——临时移走 `cad_floor_table.cmd`，lint 立刻报 `ERROR 1 处`。

**6. 清单归位**
manifest 的 `scripts` 从 153 项重建为 204 项，与磁盘实际一致（63 `.cmd` / 63 `.sh` /
77 `.py` / 1 `.ps1`），排除 `.bak-*`、`.before-*` 与运行时产物 `cad-self-test-report.*`。

另一个自己撞的坑：生成器第一版只取了 `run_cad.py` 后的**第一个词**当子命令，而 9 个
pack 脚本写的是 `run_cad.py cad_deep_geometry --pack bridge_tunnel_road_traffic "$@"`——
`--pack` 被丢掉了，生成出来的 `.cmd` 会跑错包。改成取整行参数并剥掉尾部 `"$@"`，
再逐个 `.sh` 对比 `.cmd` 验证，0 处不一致。

## 0.51.0 · 2026-11-29 · 从结构图「层高表」提取楼层表

0.50.0 的施工段盘点里，「楼层」这条依据是空的：`--elevation` 只认手写的
`{"floors":[...]}`，而 `cad_elevation` 输出的是高程通道分析、不是楼层表。等于让人
先手工整理一份再喂进来——这不该是底座该有的样子。结构图上本来就画着层高表。

本版新增 `cad_floor_table`：按表头锚定列、按标高列聚行，抄出层号/结构标高/建筑标高/层高。
`cad_construction_joint` 不再需要 `--elevation`，同一张图上自动取楼层。

**层号字体乱码是这次的真正难点。** 实测两栋 22 层结构图里各有 13 行层号读回来是
`@L`、`䱀ۀ`、`䵀ۀ` 这类符号（数字被编到符号区），而标高始终是普通数字。只按标高推序
会踩两个坑：夹层/基础顶这类行会让序号漂移；层号在 ±0 处断档（-1 之后直接是 1），
线性推算会跨过这条线。做法是**先按标高分地上/地下两侧，再用同侧可读的层号做锚点推**——
7# 图上有 4/8/10/13/14/17/18 可读，推出来的 3F/5F/6F/11F/12F 与可读行完全吻合。

每条记录带 `name_source`：`drawing_no`（图上写的）/ `drawing_label`（图上写的中文层名）/
`inferred_from_anchor` / `inferred_from_elevation`，不把推出来的当成图上写的。

另加 `height_checks`：层高列与相邻标高差不一致的行（夹层、错层、抄错都可能），只列不判。

实测 6 张真结构图、5 张提取成功（22~25 层，最高 B3→屋面 62.90 m）：层号全可读的、部分乱码靠锚点推序的、
文字重复两遍需去重的、含「夹层/屋顶层/机房层」多段的，四种形态都覆盖。含「基顶」这类文字标高行时，
层号是整数就仍算一层，不丢。表做成块或解析覆盖不足时（某结构图只读回 5 条文字）返回「未读到」并说明原因，不猜。

**两个自己撞出来的坑，记下来免得重犯：**
- 退路分支只把「表头文字」当候选集，数据行根本没进解析 → 14# 一直报「列内没有数值行」。
- 只按「列头最全」挑表头，会选中旁边暗柱表/桩基表（它们也带「层号/标高」列头）。
  改成枚举候选组 + 用「标高随行单调递增且不重复」当判据，14# 才落到真表上。

## 0.50.0 · 2026-11-29 · 新增施工段划分依据盘点

工期计划排的是流水，而流水的空间单位就是施工段。此前底座对「施工段」完全没有识别——
`rules/` 里只有桥梁市政的「伸缩缝」（且是构件，不是分段依据），建筑工程的
后浇带、施工缝、沉降缝一条都没有。工期 skill 要么按整层排（20 层串行 200 天），
要么自己猜。

本版新增 `cad_construction_joint.sh`，按用户口径落地三种划分依据：
**地下室/车库按后浇带、地上结构按楼层与伸缩缝**。

### 新增

- `scripts/cad_construction_joint.py` + `.sh`：盘点后浇带 / 伸缩缝 / 沉降缝 / 施工缝 / 加强带的
  位置、条数、带长、相邻间距；`--elevation` 可并入 `cad_elevation` 的楼层依据。
- `rules/construction_joint.json`：词表**来自本机 2279 个 DWG 实测**，不是编的——
  「后浇带」145 处 / 108 个文件，24 种写法（`S-后浇带` 51、`后浇带` 29、块内嵌套
  `S-地上墙柱$0$S-后浇带` 8、`PC-板-后浇带-轮廓线/填充` 各 8、`沉降后浇带`/`温度后浇带` 各 3、
  `结_后浇带`、`0后浇带`…）。
- `tools/test_construction_joint.py`：9 条合成数据断言（真图没有标准答案，合成数据才能精确校验）。

### 三个实测发现的坑

1. **机电冒充结构缝**：本机「伸缩缝」图层只有 3 处，全是「暖通- 采暖-伸缩缝」——
   管道补偿器，不是结构缝。词表若只按词匹配，会把风管缝当成分段依据。已加 exclude 表。
2. **同一条带画两层**：PC 板后浇带同时有「-轮廓线」和「-填充」，都会被命中，
   总长直接翻倍。填充段改为只计数、不进总长。
3. **多平面混排**：图审版 DWG 常把几个地块的平面并排画在一张图里。实测某板图
   后浇带包络 195 × 275 m，一维投影出 26 个 Y 位置 / 19 个 X 位置——那是多个平面各自的
   带子叠在一起。包络超 200 m 或位置数超 15 时**只报数量、不给位置明细**，并说明原因。

### 一个必须承认的限制

走「流式 DXF 兜底」解析的图，图层名可能大面积丢失。实测某顶板布置图：
15580 段几何里 15176 段没有图层名（97%），ODA 也拒转（`Invalid Symbol Table name`）。
这种图上报「后浇带只有 9 段 26.4 m」是**没读到**，不是图上没有。
脚本因此加了图层覆盖率检查：< 70% 时整份结果标 `reliable=false`，md 顶部红字警告，
并把所有「图上未画」改写成「未识别到（不能断定图上没有）」。

### 边界

只报位置，**不判该分几段**。同一张图，赶工期分 3 段、常规施工分 2 段，两个都对——
那是施工组织设计按进度要求决定的。脚本给的是「图上有几处、在哪、多长、间距多少」。

### 验证

- 合成数据 9/9 通过（横带被轴线打断后正确合并、机电层排除、填充去重、多平面防护、图层缺失判不可靠）
- 真图：某结构报审版 9 段 / 33.2 m，判出纵向带仅 1.6 m 属局部、不足以分段；
  某板图正确触发多平面防护；某顶板布置图正确标 unreliable

## 0.49.1 · 2026-11-29 · 按三份审查瘦身：接口文档外移，重复表合并

0.49.0 加完「定位」与「下游取数指引」后，请了三个审查 skill 各查一遍（agent-slim 瘦身、
skill-architect 结构、ponytail 过度设计）。三家独立指向同一批问题，本版按结论收拾。

### 1. 「下游取数指引」外移到 `docs/downstream-supply.md`

原来 4 行命令表 + 3 条口径全在 SKILL.md 正文，每轮随技能激活重发。但它是**对接时**才用的
接口文档——日常"这图上有什么"的识图任务一辈子查不到它。现改为：

- 新文件 `docs/downstream-supply.md`：四类下游命令、`block_geometry` 完整字段表、
  `source` 三态口径、`dynamic_of` 缺失原理、图纸空间盲区、排障四步、当前供数状态
- SKILL.md 留一张 4 行命令表 + 3 条速记，其余指向该文件，并写明触发条件
  （问字段含义 / 要给下游供数 / 下游报字段缺失）

### 2. 合并同一文件里的重复表

0.49.0 的「定位」表（四类下游 × 拿什么数据）与「取数指引」表（四类下游 × 拿什么字段）
列的是同一件事，后者多一列命令、少一列断面表。现拆成两张不重复的表：
「定位」讲**数据**，「供数口径速记」讲**命令**。

### 3. 「详细说明」升级为四路目录，消掉三级跳

原来只指向 `references/on-demand.md`，而 `pack-index.md`、`CAPABILITIES.md` 要靠
on-demand 再跳一次才找得到（SKILL → on-demand → pack-index）。现改为 4 行目录表，
每个入口一跳可达，含新增的 `docs/downstream-supply.md`。

### 4. `manifest.json` 的 `references` 补齐（这是真会丢文件的坑）

原来只列 6 项，`references/on-demand.md`、`pack-index.md`、`CAPABILITIES.md` 都不在里面。
若发布渠道按该字段取文件，外移文档会整体丢失——「知识还在但找不到」的最硬版本。
现补齐到 12 项，含本次新增的 `docs/downstream-supply.md` 与下游常引用的 `docs/base-contract.md`。

### 5. 版本号改成单一来源

`pack-index.md` 原写死「版本：0.45.0」，SKILL.md 已到 0.49.0，同一仓库三个数。现改为
「以 `manifest.json` 为准」，不再单独维护。
（`_meta.json` 的 0.41.3 保持不动——那是已发布版本记录，不是开发版本；改它等于伪造发布台账。）

### 刻意没做的两件事

- **「执行原则」的案例集没外移**。它占正文 46%（3443 字符，某土方图 7 个边缘点、505 m 错位、
  0.0136 退化等案例），两家审查都建议外移。但那是踩坑记录，外移有丢失判据的风险，
  且判据本身要常驻。留到有更稳的拆分方案再动。
- **炸块文档没改**。原计划补一句 `source` → `kind` 的转换说明，读了它的
  `docs/contract-and-workflow.md` 后发现已有映射表（`契约字段 | 底座来源`），再补是重复。
  改为在 `docs/downstream-supply.md` §三.2 从源头说清一次。

### 一处审查误判（记录备查）

ponytail 指出「公式只删一半」：`cad_earthwork.py:390/855` 仍写着 `Σ(平均断面积 × 间距)`。
核实后这两处是否定式划界（"那是算量；本工具不做"），与 `need` 里那条肯定式指导
（"算量方拿到即可按此计算"）性质相反。留前者、删后者是对的，不构成第二套口径。

---

## 0.49.0 · 2026-11-29 · 定位收口：从「识图工具」明确成「图纸数据底座」

0.46~0.48 一直在补覆盖率（等高线平面表达、新版本 DWG、图层名恢复），越补越靠近
「这图能不能算」——`cad_earthwork` 会打出「够不够交给算量方：够（有条件）」，
`need` 里直接写「断面法的量 = Σ 平均断面积 × 间距」。那已经不是识图。

本版把定位写死：**本 skill 是图纸数据底座，为四类下游供数，判断留在下游**。

| 下游 | 拿走的图纸数据 |
|---|---|
| 算量（土建/装饰/安装/钢结构/市政/园林） | 构件几何与图层语义、图框归属、坐标表、断面表、块引用清单 |
| 绘制平面布置图 | 场地红线/建筑轮廓/道路挡墙、塔吊与设备位置、坐标系与比例尺 |
| 炸块（`cad-block-explode`） | 块定义与嵌套层级、块引用（`source` 区分定义/顶层引用/嵌套）、插入点/比例/旋转、`dynamic_of` 原名 |
| 工期计划 | 楼层与标高、施工段（后浇带/伸缩缝/施工缝）、构件类型分布、图纸目录 |

不改算法、不改 JSON 字段，只改对外结论的口径，下游（`cad_digest`、`cad-suite`）不受影响。

### 按下游契约核对供数（含一处误判纠正）

初判以为「块属性 ATTRIB 没绑定到块引用」是炸块的缺口。读 `cad-block-explode` 源码后确认这是**误判**：
炸块用 ezdxf 打开 DXF 副本自行编辑，ATTRIB 由它按 BURST 语义转 TEXT，**根本不需要底座提供属性**；
它要的只有块名、实例句柄、插入点、旋转、缩放、图层。

端到端实测（`cad-block-explode` × 本底座产物）：

```
ingest --detail T2_block_geometry.json → 契约：块定义 121 个，顶层引用 863 个
list --min-instances 20 → 具名块 44 / 程序匿名块 40 / GUID 块 19 / 数字名块 12 / 内置符号 4 / 动态块 2
```

链路通。这张图 121 个块定义里 71 个块名认不出（`A$C…`/GUID/纯数字），是图本身的问题，
炸块已提供 `--refs-for` / `--handle` / `--at` 三条退路。

`SKILL.md` 新增「下游取数指引」：四类下游各自跑什么命令、拿哪些字段，并写明三条口径——
`source` 字段区分定义/顶层引用/嵌套、DWG 直读拿不到 `dynamic_of`（raw 层无 XDATA）、图纸空间不覆盖。


### 1. 「够不够算」改成「数据齐不齐」

`cad_earthwork` 的 md 标题、CSV 行名、`can_reason` 全改口径：

- 旧：`够不够交给算量方：够（有条件）` → 新：`土方数据是否齐备：齐（有条件）`
- 旧：`算量方拿到即可按 Σ 平均断面积 × 间距 算` → 新：`断面积与桩号间距在图上，本工具只盘数据、不代算`
- 旧：`自然地形齐了，配上设计标高就能交给算量方` → 新：`自然地形数据齐；与设计标高的对比交算量方`
- 旧：`没有基准，挖填量没有意义` → 新：`没有基准，这批高程无法与设计标高对齐`

`verdict.can` 字段名与取值不变（兼容下游），语义收窄为「图上找到了某类地形数据」，
并在 SKILL.md 里写明它**不表示「能算出量」**。

### 2. 剥掉 `need` 里的算量公式

- `各断面的断面积与桩号间距（断面法的量 = Σ 平均断面积 × 间距），以及挖/填分列口径`
  → `各断面的断面积与桩号间距，以及挖/填分列口径`
- `总挖方要「地面 − 设计」，土/石分列还要「地面 − 分界面」` → 只陈述「本图给的是土石分界面高程，不是自然地面」
- 保留「只抄不验算」的断面成果表：图上写着的桩号/填挖高度/填方面积/挖方面积照原样抽表，
  并在表头注明 `Σ(平均断面积 × 间距) 是算量，本工具不做`

### 3. 高程分档的判据改回「Z 能不能当地形用」

`cad_elevation` 的 docstring 与内部注释原写「按能不能算土方从高到低」，改为
「按 Z 能不能当地形用」——四档（`terrain-points`/`terrain`/`scattered`/`symbol-layered`/`flat`）
描述的是数据形态，不是算量可行性。

### 4. 文档同步

`SKILL.md` 增一条硬规则「不给『够不够算』的结论」；`CAPABILITIES.md`「土方体检」改名
「土方数据盘点」；`pack-index.md` 同步；frontmatter 版本 0.45.0（落后 manifest 三版）对齐到 0.49.0。

### 保留但归属说明

`qto_p1_link` / `qto_p2_summarize` / `qto_p3_clash` / `qto_validate` / `qty_prepare` 留用：
它们不含算量算法（`qto_p1_link` 开头即写明「不执行任何专业算量算法」），做的是把识图结果
整理成算量技能能吃的样子——图框标题、板厚标号这些只有读过这张图的人才知道。属**交付接口准备**，
不属算量。

---

## 0.48.0 · 2026-11-29 · 装上 ODA 之后：AC1032 能读了，顺手挖出七个坑

上一版留下两个「缺商业转换器」的尾巴：AC1032（120 个）完全读不了，另有 57 个
AC1014/1015/1021 两个引擎都解不出图层名。本机装了 ODA File Converter 27.10 之后
这两类都通了，但接入过程撞到四个坑，每一个都会让结果**看起来正常、其实是错的**。

### 1. 预检把新版本直接拦在门外，ODA 根本没机会上场

`cad_preflight` 对 AC1028 以上一律 return 不支持，主流程拿到就 `continue`。所以
装不装 ODA 毫无区别。改成：**预检问一句「本机有没有 ODA」**，有就放行并置
`needs_convert`，主流程据此跳过直读、直接转 DXF。没装 ODA 时仍按老样子快速失败，
但提示改成「安装 ODA 后本技能会自动转换」，而不是只让人去降存版本。

### 2. ODA 的 audit 开关会把假图层塞进图层表

命令行六个参数，最后一个是 audit。默认我传了 `1`，结果 ODA 会给每个有问题的图
生成一批 `$TD_AUDIT_GENERATED_(1B54)`，实测 152 层里有 6 成是这种假名，真图层反被
挤掉。改成 `0`，同一个文件 153 层，全是真名（`WALL`/`AXIS`/`STAIR`）。

### 3. `copy2` 在受限临时目录里报 EPERM，转换静默失败

`shutil.copy2` 会连时间戳一起复制（utime），沙箱里直接 `Operation not permitted`。
异常被 `except: pass` 吞掉，外面只看到「ODA 无输出」。改 `copyfile`（只复制内容）。
这个坑同时解释了为什么 7 个 10 MB 级的图「怎么都转不出来」——它们本身好好的。

### 4. 真正吃掉 13 GB 的不是 ODA，是我们自己的兜底链

`convert_dwg_to_dxf` 内部有一条 ezdwg → dwg2dxf → ODA 的链。我加 `prefer_oda`
之后以为它「直接上 ODA」，其实 ODA 失败后还会**继续回退到 ezdwg 的 to_dxf**，
而那个东西遇到 AC1032 会一路吃内存，实测 13.5 GB 后被系统杀掉（exit 137，日志只停在
「开始」，看不出任何原因）。

现在 `prefer_oda` / `prefer_libredwg` 的含义改为「**只试这一个**」，失败如实返回；
引擎序列由调用方（cad_scan）统一排。默认链（不指定引擎）也加了版本守卫：
AC1028 以上直接跳过 ezdwg。

### 5. ODA 会「写一半就失败」，而半成品能读出一两层、零文字

最阴的一个。`05酒店墙身大样.dwg` 转出 1.46 MB 的 DXF 和一个 `.err`
（`Invalid Symbol Table name`），DXF 缺 `ENDSEC`、尾部断在 BLOCK_RECORD 中间。
ezdxf 严格读会报错，但我们的流式解析不报错——读回「图层 1 个、文字 0 条」，
报告写「未识别到文字」，看起来像这张图本来就没字。

现在转完先验尾部有没有 `EOF`，没有就丢弃并**把 `.err` 的原文透传出来**。同一个
文件现在报：`自动转 DXF 复扫未取得结果（ODA 转换失败：Invalid Symbol Table name）`。
另一个 `2019.8.2-总图(1)(1).dwg` 报 `CRC does not match`——**文件本身是坏的**，
不是我们读不了，这个区别对用户很重要。

### 6. 还有一条：图层表整个读空时不会触发换路

原来判「图层名解不出」要求 `layers` 非空但全是空串/句柄占位。有一类图更彻底：
`layers=[]`，只在 notes 里留一句「图层名解码失败」，而 recs 不空——按旧判据永远
不会换路，ODA 也就永远轮不到。改成「layers 空 + 有解码失败提示」也算。

### 7. 两个入口也不认新版本

- **`convert_dwg.sh` 直接调 ezdwg 的 `to_dxf`**，对 AC1032 会吃满内存、被自己的
  内存闸 SIGKILL——退出码 137、零输出，看起来像进程莫名其妙消失。现在新版本改走
  统一转换层（ODA）。
- **`convert_dwg.sh` 把 `--dxf-version R2018` 直接传给 ODA**，而 ODA 只认
  `ACAD2018`。传错的字符串它既不报错也不退出，实测把进程拖死（同样 137、零输出）。
  加了一层版本映射：`R2018`/`AC1027`/`ACAD2013` 都归一到 `ACAD20xx`。
- **`cad_digest.sh` 现在能直接吃 DWG**。以前只吃 detail JSON，传 DWG 报
  `UnicodeDecodeError: 0xc0 in position 13`——位置正好在 DWG 文件头，但报错完全
  看不出是「给错了文件类型」。
- **脏数据体检补 900 秒超时**。它会自己再转一次 DWG，大图碰上慢转换能挂十几分钟，
  整页清单卡在这一步、界面上什么都没有。

### 实测

| 对象 | 修前 | 修后 |
|---|---|---|
| `某基础开挖图…(带强夯区域).dwg`（AC1032，12.9 MB） | 快速失败「版本不支持」 | 9.6 s，图层 266 / 文字 10572 / 块引用 12671，土方体检判**断面法（305 个断面）· 够（有条件）** |
| AC1032 随机抽 20 个 | 全部跳过 | **19 个读通**（19 个都走 ODA），1 个 `Invalid Symbol Table name` 属源文件损坏 |
| 57 个图层名解不出的 AC1014/1015/1021 | 0 个拿到真名 | **49 个拿到**（37 个靠 ODA、12 个 LibreDWG 就够）；8 个仍不行：1 个源文件 CRC 坏、5 个 ODA 也拒转（`Invalid Symbol Table name` 等）、2 个 section map 无条目 |
| `会展PM - 钢架柱深化.dwg`（10.9 MB） | 图层 0 / 文字 3776（dwg2dxf 丢名） | LibreDWG 丢名 → 自动升 ODA → **图层 366 / 文字 23408**，峰值内存 359 MB |
| 同一张图跑交图清单 | 四个域全崩（`UnicodeDecodeError`） | **坐标表 261 行·可直接交 / 比例尺 1:500 / 5795 实体分 22 簇**，并列出缺「方格网场平计算图」与「断面积+间距」 |

四张验收图回归不变（S4 仍 0.5 s 直读、33 层、20156 条文字，不触发转换）。

### 附带修的

- `doctor` 原来按「vendor 目录里有没有 `ezdxf/__init__.py`」判 DWG 可用性。本机
  vendor 是残缺副本（只有子目录），实际库来自 site-packages，功能是好的，却报
  「DWG 不可用，请跑 setup.sh」——照着修也修不好。改成按**实际能否 import** 判，
  并新增一行「新版本 DWG（AC1028+）」。
- 失败提示去重：两个引擎撞同一句原因时不再说两遍；临时路径不再进提示。

## 0.47.0 · 2026-11-29 · 图层名解不出的不止 AC1032，是 20% 的图；而且是静默的

上一版把 AC1032（120 个）列为「读不了」。这一版发现真正的问题不在「读不了」，在
**「读得出、但图层名全是空，还不报错」**——它比报错危险得多，因为报告看起来是正常的。

### 1. AC1015 全库 115/115 图层名全空

抽样 12 个 AC1015，12 个都是「图层表条数正常、名字全是空串」。全量跑完，**115/115**。
`ezdwg` 对 AC1015 的字符串通道整体失效：几何能读（3596 条线，坐标 541243/177636 都对），
但 `decode_layer_names` 返回空、`decode_object_entity_layer_handles` 返回空列表。

后果是所有按图层名匹配的判据全部静默失效：坐标点按图层补收、等高线按图层名、断面图层、
图名过滤。上一版把「02定位总平面图」判成「待核」也是这个原因，当时以为是那个文件特殊。

按版本抽样重测（每版 8 个）：

| 版本 | 全库 | 抽样结果 |
|---|---|---|
| AC1021（2007） | 346 | 40 个里 **31 全空 / 9 异常 / 0 正常** |
| AC1015（2000） | 115 | 8 个全空，全量 115/115 |
| AC1014（R14） | 46 | 8 个全空 |
| AC1018 / AC1024 / AC1027 | 971 / 243 / 399 | 全部正常 |

**AC1014 + AC1015 + AC1021 合计 507 个，占 2554 的 20%**。AC1021 是大头，不是边角。

### 2. 修法一：图层名全空时自动换路，不等用户加参数

原来的 DXF 兜底要求 `--dwg-dxf-fallback` 或「recs 全空」。而这类图 recs 非空（几何都在），
所以永远不触发。现在加判据：**layers 非空、但清一色是空串或 `#句柄` 占位 → 自动转 DXF 复扫**。

### 3. 修法二：换路时不能用 ezdwg 自己的 to_dxf

它转出来的图层名同样丢，只是换成了 `LAYER_1891` 这种占位名（实测 65 层变 4 层）。
`convert_dwg_to_dxf` 加 `prefer_libredwg` 参数，这时直接上 `dwg2dxf`——同一文件 65 层全对，
转换 0.03 s。

### 4. 修法三：DXF 的字符串不能按 utf-8 硬读

改完前面两条，图层名恢复了，但中文全变乱码。两个原因叠加：

- DXF 的字符串是「原始字节 + 代码页声明」，不是 UTF-8。用 `encoding="utf-8"` 读 ANSI_936
  的文件，中文直接丢；
- 更麻烦的是 **LibreDWG 转出的 DXF 里，header 写 `ANSI_936`、字符串却是 UTF-8 字节**。
  按声明解反而更糟：`-建筑轮廓线` 被解成 `-寤虹瓚杞�寤撶嚎`（UTF-8 字节按 GBK 读的典型形态）。

所以不能整文件按声明解。改成 `latin-1` 透明读（字节一一映射，不会失败），每个字符串值
**先试 UTF-8 严格解码，失败再落到代码页**——GBK 中文的字节序列几乎不可能恰好是合法 UTF-8，
这个判据能同时吃下两种文件。

### 5. 顺带修掉两个既有 bug

- `dxf_geometry_segments` 里 `s2, l2, n2 = dxf_geometry_stream(...)` 在 `include_layers=False`
  时该函数只回两个值，直接 `ValueError`。这条路以前很少走，现在成了主路径，一碰就崩；
- notes 里「图层名解码失败」重复 5 遍（每个读取通道各吐一条）；换路成功后旧提示还留着，
  和新提示自相矛盾。现在去重，并在最终输出前把已失效的旧提示清掉。

### 验证

- AC1015「G1#建筑_t3」：图层 0 → **54 个真名**（`3T_BAR`/`ARCH`/`WALL`），提示只剩一条；
- AC1015「02定位总平面图」：图层全空 → **61 个中文名**，能读到 `地形线`、`GCD`（高程点）；
  土方体检仍判「无地形」——但这次是**有依据的「无」**（地形线层只有 16 段、总长 64880，
  不成等高线），之前是判据失效后的空结论；
- AC1021「安置二区B-RD」：图层 0 → 30 个（`-建筑轮廓线`/`DIM-照明`/`EQUIP-安防`）；
- 四张验收图结论一字未变（S1 方格网 / S2 1582 点 / S3 48 断面 / S4 3058 点），
  等高线两个样本（f4p 平面表达、nepeña 25 m）不变；`self_test` 5 过 / 1 跳 / 0 失败。

### 实测恢复率：507 个里救回 450 个（89%）

不光看三个样例，把受影响的 507 个文件全跑了一遍：

| 版本 | 受影响 | 修后拿到真图层名 |
|---|---:|---:|
| AC1014（R14） | 46 | 27（59%） |
| AC1015（2000） | 115 | 104（90%） |
| AC1021（2007） | 346 | 319（92%） |
| 合计 | 507 | **450（89%）** |

剩下 57 个是**两个引擎都解不出**：`ezdwg` 直读空，`dwg2dxf` 转出的 DXF 里组码 8 的值也是
空串（实测「C区车库2.5-1」：248164 处组码 8，值全空）。这类只能靠 ODA 或出图方降存，
本机无解。AC1014 恢复率明显偏低（59%），R14 是 LibreDWG 支持最弱的一档。

### 遗留

- AC1032 仍需 ODA 或降存版本；改用 `dwg2dxf` 也救不了（转出的 DXF 缺 `ENDBLK`）；
- 块引用名通道对 AC1015 同样失效（35363/35385 条为空），块级语义（苗木、设备）还没换路。

## 0.46.0 · 2026-11-28 · 等高线一直只认 Z：平面表达的等高线全被漏判

起因：用户问「网络上有没有真实图」。要先弄清本机到底有没有真等高线，于是用 LibreDWG 的
`dwglayers`（单文件 0.02 s，不必转 DXF）扫了某挂载盘备份目录下 **2279 个 DWG** 的图层表。

结果是两条：**本机确实有，但图层名基本都在骗人**。

### 1. 扫出来的 28 个「等高线图层」，27 个是假的

- `PC_CONTOUR_LINE(主轮廓线)` 命中 20 个文件——那是装配式 PC 构件的主轮廓，`contour` 撞词；
- 桩位重合图的图层叫 **`DGX`**（看着就是「等高线」拼音缩写），309 段线全在，但 **Z 全是 0.075**
  （绘图抬升 7.5 cm 防遮挡），一条等高线都没有；
- 「基础开挖图（带强夯区域）」12.3 MB、366 图层，`3-竖向-等高线`、`0-场地-地形图`、
  `DTM_TRINET_PLAN` 一个不少，**三个图层实体数全是 0**——图层建了没画东西。

真正有内容的只有一张：某景观图 xref 带进来的 `base$0$景观-竖向-等高线`，7 条折线、合计 179 m。

### 2. 这张真图被判了「无等高线」——因为它 Z 全是 0

`contour_check()` 的第一行就 `abs(z) < 1e-6: continue`，Z=0 的线连门槛都进不去。
某些设计院的竖向图/景观图里，**等高线大量是平面线**：Z 全 0，高程靠旁边的数字文字表达。
同一批里另一张「定位总平面图」上明写着「**1985国家高程基准,等高距为0.5米**」，也判「无」。

- 新增 **平面表达通道**：图层名含「等高」时，用 `_chain_polylines()` 把首尾相接的线段串成折线
  （端点吸附容差取中位段长的 0.1%，不能用全图跨度——某图跨度 4.4e6，容差 440 会把百米外的
  两条线接成一条），若 ≥4 条折线与最长者同量级，判「有」，依据写明**线不带 Z、高程以标注为准**。
- 只认「图层名 + 几何成形」双条件。图层名单独不作证据——DGX 那个反例就是靠这条挡住的。
- 图上只写「等高距」、定位不到具体线的，判 **待核**（新增状态，md/CSV 都出），既不硬判「有」，
  也不再说「缺地形图」——图里明写着 0.5 m 等高距，缺的是能读出来的那几条线，不是这张图。
- 「等高距为 0.5 米」是测绘地形图的模板套话，方格网土方图常原样沿用。本图已有高程点云时
  （实测某土方图 3058 点），不再标待核，reason 里说明套话来源即可。

### 3. 第一次用真等高线图验证 Z 通道

库里没有真等高线，去匹兹堡大学比较考古学数据库取了一份公开的考古测绘成果
（`Nepeña Valley TOPOGRAPHY.DXF`，单图层 `Topo25`，25 m 等高距）：

- 判「**有**」：31 个高程上有长度 ≥场地 15% 的线；
- 反算出的高程值 250/275/300…、**32 个间距全部等于 25.0**，与数据集说明一致；
- 新增 **`contour_interval`**：相邻高程的间距中位数就是等高距，直接写进报告
  ——图说 0.5 m 而实测 0.52，说明图被缩放过或 Z 不是真高程，得先问清。

### 4. AC1032 的报错改成能照着做的

2554 个文件里 AC1032（AutoCAD 2018）占 4.7%（120 个），全是近年新图。原来只说
「不在本机 ezdwg 支持列表内」，后面还跟着一句「常见原因：section map 变体」——两条说法互相矛盾，
用户会以为文件坏了。现在报「AC1032（AutoCAD 2018 格式）读不了；另存为 2013 或更早版本，
或用 ODA File Converter 转 DXF」，并带版本号→年份对照表。

### 回归

S1 616 / S2 1582 / S3 48 断面 / S4 3058 点，四张验收图结论一字未变；自检 5 过 / 1 跳 / 0 失败。

---

更早版本（0.45.0 及以前）的逐条记录含真实验收数据与项目名，按「不把项目结果写入发布内容」的红线**不随发布包**；
归档留存在开发者本地，不进仓库。
