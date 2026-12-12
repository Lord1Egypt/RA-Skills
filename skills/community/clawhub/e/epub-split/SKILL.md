---
name: epub-split
description: EPUB 电子书拆分、结构重排与目录生成。当用户导入/提供一个 .epub 文件并要求「拆分 / 分册 / 拆成多本 / 重排 / 合并碎章 / 切分巨章 / 重新识别章节标题 / 生成或修复目录」时使用。核心原则：本地 CLI 解析文件（绝不把 epub 字节或整本内容读进对话、绝不 Upload 给模型），只把轻量文本摘要（章节标题+字数+层级）交给大模型做推理判断，重活全部本地完成，帮用户节约资源。本 skill 自带完整 CLI 工具（lib/epub_tool.py），安装即可用。关键词：拆分 EPUB、EPUB 分册、拆书、套装书拆册、EPUB 重排、EPUB 目录、合并章节、切分章节、按名称拆分。
description_zh: EPUB 拆分重排与目录
description_en: EPUB split & rearrange
agent_created: true
disable: false
---

# EPUB 拆分 · 重排 · 目录生成

把一本 EPUB 拆成多本、做结构重排、自动生成 EPUB3 Nav + EPUB2 NCX 双目录。
工具已随本 skill 打包在 `lib/`（标准库 zipfile/xml + beautifulsoup4），安装即用。

> 约定：下文 `$SKILL_DIR` 指本 skill 的安装根目录（加载 skill 时已知，通常是
> `~/.workbuddy/skills/epub-split`）。执行命令时替换为真实绝对路径。

## 核心原则：文件字节留在本地，只有结论流进对话

1. **禁止 Read / 打开 .epub 本身**——它是 zip 二进制，读进来会爆上下文。
2. **禁止把 epub 内容塞进对话或上传给模型**。
3. **只把轻量摘要交给模型推理**：`inspect` / `toc --format md` 输出的标题+字数+层级。
4. **模型只做判断**（选切点正则、合并阈值、册边界、卷名）；读 zip、切分、写 N 本全部本地 Python 完成。
5. 不要反复读产物“看内容”；用 `verify_epub.py` 与字数核对判断结果。

## 触发条件

满足任一即使用本 skill：

- 用户给出 .epub 的本地路径（或文件名、或说“我下载的那本书”），要求**拆分 / 分册 / 拆成多本 / 按章 / 按册 / 按字数切**。
- 套装书、合订本要**按册拆**（如“这是两本书合订的，帮我拆开”）。
- **结构重排**：合并碎章、切分巨章、重新识别章节标题、修复错乱的目录层级、调整章节顺序。
- **生成或修复目录**、导出目录结构（md/txt/html/json/yaml）。

不适用：PDF/MOBI/AZW3 等其它格式（先请用户转成 EPUB）；带 DRM 的商店书；需要改写正文内容的任务。

**用户不需要上传文件**：若用户说“epub 发不进来”，引导他把文件放在本地、告诉你路径即可；
可主动用 `find ~/Downloads ~/Desktop -iname "*.epub"` 帮他定位。

## 前置检查

每次会话首次使用时依次确认，任一不通过先处理再继续：

1. **定位文件**：确认 .epub 路径存在（路径含空格/中文时整体加引号）。不要 Read 它。
2. **环境自检**：
   ```bash
   python3 "$SKILL_DIR/lib/epub_tool.py" doctor
   ```
   - 输出“环境就绪”即可继续。
   - 缺依赖时执行 `python3 -m pip install beautifulsoup4 pyyaml lxml`；
     `lxml` 可选（未装自动回退标准库解析器，结果一致、稍慢）。
   - pip 被系统保护（externally-managed）时：`python3 -m venv ~/.venvs/epub && ~/.venvs/epub/bin/pip install beautifulsoup4 pyyaml lxml`，之后用该 venv 的 python 执行。
3. **首次安装可选自检**：`python3 "$SKILL_DIR/scripts/selftest.py"`（8/8 PASS 即工具链完好）。
4. **输出目录**：默认放在原书同级目录下的「书名-分册」，不要写到原书所在位置覆盖原文件。

## 执行步骤

以下用 `TOOL="$SKILL_DIR/lib/epub_tool.py"` 简写。

### 第 1 步：拿结构摘要

```bash
python3 "$TOOL" inspect "书.epub" --brief          # 先看统计：章数/字数/层级分布/碎章/巨章/续页
python3 "$TOOL" inspect "书.epub" --max-level 2    # 再看明细（大书用 --max-level 控制篇幅）
```

读懂摘要里的标记：**续**=原目录里没有的文件（calibre 的 index_split_xxx、封面等），
拆分时自动跟随前一章、不会单独成书；**碎/巨**=碎章/巨章；**注**=非线性页（注释）。

### 第 2 步：推理 2~4 种候选策略

| 场景 | 模式 | 命令要点 |
|---|---|---|
| 目录层级清晰（部/册在 L1） | level | `--mode level --level 1` |
| 每章独立成书 | chapter | `--mode chapter` |
| 按字数均分 | size | `--mode size --max-chars 30000` |
| 套装书/合订本按册名拆 | pattern | `--mode pattern --split-on 正则` |

判断要点：

- **原目录条目很少而续页很多**（如“层级分布 L1×2、续页 66”）：多半是 calibre 转换的书，
  按 L1 拆即可得到正确分册；想让分册目录更细，加 `--redetect` 从正文识别章节标题。
- **套装书没有清晰的册级目录**：导出目录找册边界——
  `python3 "$TOOL" toc "书.epub" --format md -o /tmp/toc.md`，读这份纯文本，
  每册开头的标志页（目录/译者序/版权页）出现次数≈册数，据此确定切点正则。
- **层级错乱**（第2章嵌在第1章下，深达 L5）：加 `--fix-levels` 或改用 pattern 模式。

### 第 3 步：dry-run 预览并让用户选

```bash
python3 "$TOOL" split "书.epub" --mode level --level 1 --dry-run
python3 "$TOOL" split "书.epub" --mode size --max-chars 30000 --dry-run
```

- 含反斜杠的正则（如 `\d`）**不要拼进命令行**：复制 `$SKILL_DIR/templates/split.yaml`
  到 /tmp，用 Write 工具填写（`dry_run: true`），再运行 `python3 "$SKILL_DIR/scripts/split.py" /tmp/split.yaml`。
- 把各策略的“拆成几本、每本书名/章数/字数”整理成对比表，标出推荐项，
  用 AskUserQuestion 让用户选定后再执行。

### 第 4 步：执行

去掉 `--dry-run`、加上 `-o 输出目录`（YAML 方式则改 `dry_run: false` 并填 `out`）。
结构重排输出单本用 `rearrange`；人工调序/删章用 `export` → 编辑 YAML → `reorder`。
完整参数见 `references/cli-reference.md`。

### 第 5 步：校验与汇报

```bash
python3 "$SKILL_DIR/scripts/verify_epub.py" "输出目录" --quiet
```

- 拆分命令末尾的「字数核对」必须是 ✓ 一致（不一致说明丢了内容，先排查再交付）。
- verify 全部 PASS（mimetype/OPF/XML 合法、双目录一致、资源与章节间链接零断链）。
- 向用户汇报：产物路径、每本书名/章数/字数、采用的策略及原因；建议用阅读器抽查 1~2 本。

## 示例

**示例 1：calibre 转换的两本合订（真实案例）**

用户：“帮我把 ~/Downloads/李平武单词解密套装.epub 拆成两本”

1. `inspect --brief` → 68 个文件，层级分布 L1×2，续页 66。
2. 判断：原目录只有两本书名两条，其余是 index_split 续页 → 选 level 1 + redetect。
3. `split ... --mode level --level 1 --redetect --dry-run` → 2 本（44/24 个文件）。
4. 正式执行 → 2 本，字数核对 1,100,564 ✓ 一致，verify 2/2 PASS，每本目录由正文标题识别生成。

**示例 2：11 册合订本按册名拆（正则含反斜杠，走 YAML）**

```yaml
epub: ~/Downloads/金融套装.epub
out: ~/Downloads/金融套装-分册
mode: pattern
split_on: '^目录$'
name_pattern: '（原书第\d+版）'
volume_pattern: '（原书第\d+版）'
merge_below: 500
dry_run: true
```

运行 `python3 "$SKILL_DIR/scripts/split.py" /tmp/split.yaml`，预览卷名正确后改 `dry_run: false` 再跑。

**示例 3：只导出目录**

`python3 "$TOOL" toc "书.epub" --format html -o ~/Desktop/目录.html`

## 错误处理

| 现象 / 输出 | 原因 | 处理 |
|---|---|---|
| `缺少依赖: bs4/yaml`（退出码 3） | 未装依赖 | 见前置检查第 2 步 |
| `DRM: 检测到 DRM 加密`（退出码 4） | 商店加密书 | 停止，告知用户需无 DRM 版本；**不要尝试破解** |
| `不是有效的 EPUB` / `缺少 META-INF/container.xml` | 文件损坏或扩展名不对 | 请用户确认文件来源，必要时用 Calibre 重新转换 |
| `正则表达式错误` | 正则写错或 shell 转义 | 改用 YAML 配置；YAML 单引号内 `\d` 原样生效 |
| `配置错误: 未知配置项` | YAML 键名拼错 | 按提示列出的可用键名修正 |
| 预览只拆出 1 本 | 切点正则一个都没命中 | 用 `toc --format md` 核对真实标题后重写正则 |
| 卷名全是「第N卷」 | 切点标题重复且未指定 name_pattern，或正则转义错 | 补 `name_pattern`；含 `\d` 的正则走 YAML |
| 第一卷名是 part0000/titlepage | 卷名取自切点前的封面页 | 加 `--name-pattern`（通常与 split_on 相同） |
| 字数核对 ⚠ 不一致 | 内容丢失 | 停止交付，换策略或去掉 `--merge-below` 重试，并把现象告诉用户 |
| verify 报 FAIL | 产物结构问题 | 把具体条目告诉用户；不要宣称成功 |

更多已知陷阱（切点数量对≠边界对、册名页被碎章合并吃掉、长书名截断等）见
`references/cli-reference.md` 的「陷阱」一节。