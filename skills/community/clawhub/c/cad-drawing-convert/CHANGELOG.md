# Changelog

## 1.0.1 (2026-12-02)

SKILL.md 15.9KB → 9.5KB：全部命令示例移入 `references/commands.md`，主文档改为「命令索引 + 三条使用纪律」；测试改为守整包并断言主文档必须指向分册。能力与命令未改。

## 1.0.0 (2026-11-04)

独立技能包首发（此前从未在任何平台发布，1.2.x 为发布前的本地迭代，内容已全部并入本版）。

- DXF 图纸转 PDF（白底黑线、可黑白、可调 DPI）+ PDF/Office 日常互转，全部本地执行
- DWG 真链路验证完成（ODA File Converter 实装后全链 8 项实测 PASS）
- DWG→DXF 已存在目标崩溃修复（目标 DXF 比 DWG 新则复用，旧则删除重转）
- ODA 安装路径非默认位置时自动检测生效（ezdxf win_exec_path 配置）
- frontmatter 平台必填字段 + SkillHub 字段齐备

### 发布前迭代记录（未发布，历史存档）

## 1.2.1 (2026-10-31)


深挖验证轮修复（刁钻输入轰炸 17 项，修 2 个真 bug）。

- **pdfencrypt owner-only 密码崩溃**：只给 `--owner-pw` 时 pypdf 的 `encrypt()` 因 `user_password` 是必填位置参数而 TypeError；且被外层兜底话术伪装成"不是有效的 PDF"。修复：owner-only 时显式传 `user_password=""`（语义正确：任何人可打开、权限受限）
- **pdfmerge 遇 0 页空 PDF 崩溃**：pypdf `append()` 对 0 页文档抛 StopIteration（`next(iter(srcpages.values()))`）。修复：append 前预读页数，0 页文件具名 `[WARN]` 跳过；坏文件预读页数强制完整解析，暴露惰性解析陷阱
- 深挖通过项：中文文件名+空格路径、特殊实体（SPLINE/ELLIPSE/HATCH/INSERT）、UTM 级超大坐标、owner 产物免密可读、txt2pdf 特殊字符/300 字超长行、img2pdf 透明 PNG+8000px 超大图、dxfdiff 全差异、batch 同 stem、空/半截 DXF 人话报错、A0+dpi600、merge 目录混坏件、layout all 空布局、中文输出名覆盖、only-layer 全不匹配拦截、dxfinfo --html、pack、impose

## 1.2.0 (2026-10-30)

扩展功能第二批（扩展空间收尾）。

- **impose 多图拼版**（新命令）：目录 DXF/DWG/PDF → 按货架排样拼到 A0-A4（默认 A1），每格小字图名、单图即书签；输出多页矢量 PDF（pymupdf show_pdf_page，不失真）；DXF/DWG 复用 pack 转换链自动先转。横竖混排不旋转（留缝不重叠，已在 SKILL 声明）
- **dxfdiff 升级**：DIMENSION 计入对比（锚点坐标+实测值签名，改位置/改尺寸检出；叠加渲染时炸开基元同色绘制）——之前整类跳过；文字变更单独对账：同位置改内容/纯新增/纯删除分列统计与展示，`--csv` 导出设计变更通知单素材
- **dxfinfo `--html`**：体检结果转一页自包含 HTML（图层色块/实体 Top10/中文字体风险），发群可点开
- pack 提取公共转换 helper（`_convert_dir_sheets`），pack 与 impose 共用
- 转换产物中心区渲染校验在 harness 扩至 E 节
- **深化完善（同日第二轮，检测出即修）**：
  - `dxf2pdf --batch` 补齐 watermark/only-layer/hide-layer 参数透传（旧版批量模式下被丢弃，与 SKILL「批量+水印」承诺矛盾，像素差用例实证修复后生效）
  - `pdfmerge` 遇损坏文件改为具名 [WARN] 跳过并继续合并，不再一个坏件拖死整单
  - `txt2pdf` 长行按字面宽度自动折行（旧版 120 字符静默截断丢字），harness 用 pdf2txt 回环断言全文不丢
  - `img2pdf` 坏图具名跳过 + EXIF 方向标记转正（手机竖拍不再横躺）
  - `pdfencrypt` 显式 AES-256（兑现 SKILL 文案；cryptography 缺席时回退默认算法并如实提示）
  - `office2pdf` 源文件校验前置；LibreOffice 子进程补 UTF-8 解码（防 GBK 管道相撞）
  - pack/impose 临时目录改 try/finally 强清，impose pymupdf 句柄全数关闭（Windows 句柄占用防删）
- 回归 harness 扩至 **49 用例**（新增 F 节：batch 透传整页像素差 / merge 坏件容错 / 长行回环 / 临时目录无残留），全绿

## 1.1.0 (2026-10-30)

扩展功能（扩展空间评估第一层落地 + 交付包）。

- **加密源解密**：pdf2word / pdf2txt / pdf2img / pdf2ppt / pdf2xlsx / pdfmerge / pdfsplit / pdfextract 全线支持 `--password` 打开密码——闭合此前"pdfencrypt 加密自己产出的文件后排部命令处理不了"的回路；错密码走精确人话（密码错 ≠ 文件坏），不套"不是有效 PDF"的通用话术
- **pack 图纸交付包一键流**（新命令）：目录 DXF/DWG → 批量转 PDF（黑白/纸张/水印可选）→ 按文件名合并（自动书签）→ 每页盖「图名 · 页码」页脚 → 单张交付 PDF；`--no-footer` 可关页脚；混入的 PDF 忽略、[FAIL] 如实汇报
- **中文水印修复**：matplotlib 默认 DejaVu 无中文字形，中文水印此前渲染成豆腐块 + Glyph 告警；现注册本机中文字体（宋体/黑体/雅黑）渲染，harness 升级为像素差断言（防"只断言任务完成"漏检视觉缺字）
- `_run_quietly` 增加 ValueError 透传通道：自带的人话级错误原样输出
- 回归：docs/_audit.py 扩至 40 用例（30 原有 + 10 新功能/边界），全绿

## 1.0.0 (2026-10-30)

首发版本（16 命令）。

- DXF 四向：dxf2pdf（批量/多布局/黑白/纸张 A0-A4/零白边/DPI/中文映射/水印/图层过滤）、dxf2svg（真矢量）、dxf2png、dxfinfo（体检+JSON）
- dxfdiff 两版对比（几何签名：新增红/删除蓝/共有灰，DIMENSION 等复杂类型提示不计入）
- DWG 支持：自动调用本机 ODA File Converter（检测 + 下载直链 + 无人值守安装的实测坑位指引）
- PDF 八向：pdf2word / pdf2txt / pdf2img / pdf2ppt / pdf2xlsx、pdfmerge（自动书签）/ pdfsplit（书签平移）/ pdfextract / pdfencrypt（AES 双密码）
- office2pdf（MS Office COM 优先 + LibreOffice 兜底，不静默降级）、img2pdf、txt2pdf
- 输出纪律：非空校验 [WARN] 需人工核验再交付、[SKIP] 增量、[FAIL] 如实汇报
- 边界声明：扫描件提表 / 图纸内容识别 / PDF 后处理加水印与加解密不在范围；与 wpscli 差异化共存（本地 vs 云端）
- 质量保障：docs/_audit.py 功能回归 harness（16 命令 + 6 边界 + 3 质量抽检 = 30 项，本次全绿）；scripts 输出带 stdout/stderr UTF-8 兜底（Agent 管道捕获场景实测修过）
- 发布件含 README_安装说明.md；frontmatter 含 agent_created + examples_zh/en（WorkBuddy 平台过审包标配字段）
