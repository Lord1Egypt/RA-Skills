# epub_forge CLI 参考

入口：`python3 "$SKILL_DIR/lib/epub_tool.py" <子命令> ...`

## 子命令

| 子命令 | 作用 | 关键参数 |
|---|---|---|
| inspect | 结构摘要 | `--brief` 只看统计；`--max-level N` 只列 ≤N 层；`--small/--large` 碎章/巨章阈值 |
| split | 拆成多本 | `--mode chapter|level|size|pattern`、`-o 目录`、`--dry-run` |
| rearrange | 重排输出单本 | `-o out.epub`、`--merge-below`、`--split-above`、`--redetect`、`--fix-levels`、`--title` |
| export | 导出章节清单 YAML | `-o list.yaml` |
| reorder | 按清单重排 | `--apply list.yaml -o out.epub` |
| toc | 导出目录结构 | `--format md|txt|html|json|yaml`、`-o 文件`，可叠加重排参数预览 |
| doctor | 环境自检 | 无 |

## split 参数

| 参数 | 说明 |
|---|---|
| `--mode chapter` | 每个原目录条目一本（续页跟随、封面并入第一本） |
| `--mode level --level N` | 层级 ≤N 的条目开新卷；比 N 更浅的扉页（如“第一部”）并入其后第一卷 |
| `--mode size --max-chars N` | 累积到 N 字后在下一个章节边界开新卷 |
| `--mode pattern --split-on RE` | 标题匹配 RE 的章开新卷；首个切点前的内容并入第一卷 |
| `--name-pattern RE` | 卷名取卷内第一个匹配 RE 的标题 |
| `--volume-pattern RE` | 把落在切点前的册名页移回本卷；配合 `--fix-levels` 时提为册级 |
| `--keep-level` | pattern 模式保留原层级（默认拍平） |
| `--merge-below N` | 拆前合并 <N 字碎章（自动保护切点页、卷名页、按层级拆时的卷首页、注释页） |
| `--split-above N` | 拆前把 >N 字巨章按子标题切；无子标题时按字数切 |
| `--redetect` | 按标题正则从正文重新识别章节（续页里的标题会被提升进目录） |
| `--pattern RE` / `--pattern-file F` | 自定义 redetect / split-above 用的标题正则 |
| `--fix-levels` | 修复“章被嵌成上一章子级”的错乱层级 |

预处理顺序固定：merge-below → redetect → fix-levels → split-above → 拆分。

## 退出码

0 成功；1 未预期错误；2 参数/文件/正则/配置错误；3 缺依赖；4 DRM 加密。

## 产物保证

- 每本：mimetype 首项不压缩、EPUB3 OPF、Nav + NCX 双目录、独立 identifier、带封面（原书有封面时）。
- 只打包被引用的资源，包括 CSS 里 url() 引用的字体/背景图、@import 的样式。
- 混淆字体（IDPF/Adobe）读取时自动解混淆，分册中字体可正常显示。
- 章节间链接（脚注、交叉引用）按新文件名重定向；目标不在本册时去掉链接保留文字。
- 补齐 epub:/xlink: 命名空间、恢复 SVG 驼峰属性（viewBox），保留 head 内联样式与 body 的 class/style。
- 注释页（spine linear="no"）保留并维持非线性属性。

## 陷阱

- **命令行传含反斜杠的正则**：经过 JSON + shell 多层转义后 `\d` 可能变成字面 `\\d`，
  永远匹配不到，卷名静默退化成「第N卷」。一律走 YAML（单引号最稳）。不含反斜杠的正则
  （如 `^明朝那些事儿第`）可直接用命令行。
- **切点数量对 ≠ 边界对**：`^目录$` 切出 11 卷可能只是巧合（同一本书有多个「目录」页）。
  用卷内前言/译者序提到的书名交叉验证边界。
- **册名页多为 0 字扉页**：工具已在合并碎章时保护 split_on / name_pattern / volume_pattern 命中的页，
  前提是正则写对。
- **长书名**：卷名放在书名前（「卷名 · 书名」），文件名截断到 60 字仍能区分。
- **一个文件含多章**（网文 txt 转 epub 常见）：用 `--redetect` 或 `--split-above` 先切细。
- **书内印刷版目录页**：redetect 识别到“几乎全是一行标题”的页面时会保持不切，避免目录页被拆成几十个空章。
- **大书性能**：解析只读文本，图片字节在写出时按需读取；数百 MB 的书 inspect 通常数秒内完成。