# 组卷工作流 · 8 步详解

以 2026-11-28 某学生卷（30题/120分/90分钟）为基准案例。所有路径均为本机实际可用路径。

## 0. 环境

- Python：`C:\Users\<用户名>\.workbuddy\binaries\python\envs\default\Scripts\python.exe`（venv 已装 sympy / pymupdf / Pillow；缺则 `python -m pip install <pkg>` 装进 venv，禁止全局装）
- Edge：`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`
- 工作区：在当前 session 工作区建 `outputs/` 目录放成品，临时脚本放工作区根。

## 1. 素材获取

**来源优先级**：用户直发的题目图片/文字 → ima 知识库教辅 → 微信本地缓存。

微信 3.x 图片缓存解密（用户此前两次任务都用此路）：

```
python scripts/wx_dat_decrypt.py --src "D:\WeChat2\WeChat Files\<wxid>\FileStorage\Image\2026-11" --dst <ws>\wx_decrypted --since 20261124 --make-sheets
```

- `.dat` 为单字节 XOR 加密，脚本用图片魔数自动推导密钥；微信 4.x 不适用。
- 解密结果文件名含 `MMDD_HHMM` 时间戳，`--make-sheets` 生成 sheet_NN.jpg 缩略拼图供批量识图。
- 微信图片缓存只保留近期，跨月任务先确认目标月份目录存在。

## 2. 识题归档

1. 先读 sheet 拼图定位作业图，再逐张读原图细抄题目。
2. 建立题目台账（可写在临时 md）：每题记录【日期/来源图 | 题型 | 题干 | 答案 | 知识点 | 难度(基础/中档/综合)】。
3. 台账是后续选题和溯源的唯一依据。

## 3. 结构定版

北京中考数学实际结构：**8选择(2分)+8填空(2分)+12解答(递进梯度)=28题/120分**。用户要 N 道题时在此基准上调整，保持三段式与解答题分值递进：

- 默认 30 题：10选择×2 + 10填空×2 + 10解答 (6,6,8,8,8,8,8,9,9,10)=80 → 120 分 / 90 分钟
- 解答题梯度原则：计算题(6) → 中档综合(8) → 压轴应用/综合(9-10)
- 难易搭配：基础约 60%、中档约 30%、综合约 10%
- 卷头含：试卷名、卷面分、答题时间、考生姓名/班级填写线、得分表（按大题分段）

## 4. sympy 验算（答案零错误）

参照 `references/verify_answers_example.py` 写验证脚本：

- 每个计算结果 `chk(name, sympy结果, 期望值)`；解方程用 `sp.solve` 对回原方程；韦达定理验 `sum = -b/a, product = c/a`。
- 运行后 grep `FAIL`，有任何 FAIL 必须修正题目或答案后重跑，直到 TOTAL 全 PASS。
- 借此抓过的错：分式化简手算错（5/b vs 5/b²）、无实根方程问韦达定理（判别式<0 必须换题）、含参增根题先推整式方程再回代（2/(x-1)=1+m/(1-x) 增根 x=1 → m=-2，草稿曾误写 2，2026-12-06 实测）。

## 5. 生成 HTML

模板：`assets/template-mifu-diagnostic.html`（米赋AI诊断课版式）。

```python
# 从模板提取三样东西复用：
style = re.search(r"<style>.*?</style>", tpl, re.S).group(0)
imgs = re.findall(r'data:image/png;base64,[A-Za-z0-9+/=]+', tpl)  # imgs[0]=Logo, imgs[1]=水印
footer_block = ...  # brand-footer 区块
```

试卷专用 CSS（EXAM_CSS）要点：`.sec-title` 米赋紫 #60238a；`.q` 悬挂缩进（text-indent:-2em; padding-left:2em）；`.opts-row` 选择题选项 2×2 flex；解答题留作答空间。

**卷头日期字段（2026-12-09 更新版用户要求，取代 12-05 的"出卷日期"规则，原卷+解析卷都要）**：卷头显示**练习时间**（不是出卷日期），格式含星期，例：`练习时间：2026年12月9号 星期三`：

```python
import datetime
WEEK = "一二三四五六日"
today = datetime.date.today()
date_str = f"{today.year}年{today.month}月{today.day}号 星期{WEEK[today.weekday()]}"
# 卷头 HTML（插在 banner 之后、得分表之前）
p.append(f'<div class="meta-date">练习时间：{date_str}</div>')
# 标题（banner h1）末尾也要带日期，例：初中数学课后作业（2026年12月9号 星期三）
```

```css
.meta-date { font-size: 10pt; color: #666; text-align: right; margin: 6px 0 0; }
```

- 日期必须是脚本运行时动态生成，禁止在脚本里手写死日期（否则复用旧脚本会打错日期）。
- **文件命名也要带练习时间**，格式：`初中数学课后作业(2026年12月9号 周三)-专题名(原卷).pdf`（标题卷头用全称"星期三"，文件名可用缩写"周三"，文件名内不使用逗号）。
- **归档目录（2026-12-09 用户指定）**：所有课后练习卷 PDF 成品一律存入 `D:\米赋AI\初中数学\课后作业\`（目录已建）；HTML 源文件与 katex 资产留在工作区 outputs 即可。
- 若用户在对话中明确给了练习日期（不等于生成当天），以用户给的日期为准写入标题和文件名。
- 原卷显示"练习时间"，解析卷同样显示（两卷同一天，日期一致）。
- 核验阶段（§7）把 `练习时间` 加入解析卷文本断言的 must 列表，防止漏加。

KaTeX 头（本地资产复制到 `outputs/katex/`，相对引用）：

```html
<link rel="stylesheet" href="katex/katex.min.css">
<script defer src="katex/katex.min.js"></script>
<script defer src="katex/contrib/auto-render.min.js"></script>
<script>
  document.addEventListener("DOMContentLoaded", function() {
    renderMathInElement(document.body, { delimiters: [
      {left: "\\(", right: "\\)", display: false},
      {left: "$$", right: "$$", display: true},
      {left: "$", right: "$", display: false}   // ← 缺这条全卷公式裸奔
    ], throwOnError: false });
  });
</script>
```

坑位清单：
- **EXAM_CSS 必须拼进 `<style>...</style>`**，拼错位置会被当正文文字渲染。
- **LaTeX 闭括号必须配对**：`\dfrac{x^{2}y^{2}}{(x+y)^{2}}` 少一个 `}` 会渲染成红色原文。
- **模板 base64 图已含前缀**：`re.findall(r'data:image/png;base64,[A-Za-z0-9+/=]+', tpl)` 提取出的字符串本身就以 `data:image/png;base64,` 开头，拼接 src 时**不要再加前缀**，否则页眉 Logo 渲染成坏图（2026-12-03 分式方程卷实测）。
- **HTML 标签拼接禁止用 `'...>' * n` 写法**：`'<div ...>' * n` 会把闭合引号后的 `></div>` 变成正文文字（页面上漏出 `">`）。用 `"".join(f'<div ...></div>\n' for _ in range(n))`。
- **print_pdfs.py 必须传绝对路径**：`--print-to-pdf` 给相对路径时 Edge 会静默失败（rc=0 但 PDF 不产生），src 和 --out-dir 都要用 `os.path.abspath`（2026-12-03 实测）。
- **Edge 分页会把 float 元素整体推到下一页**：题干用 `float:right` 附图时，题干文字留在上页、图被推到下页造成图题分离（2026-12-05 二次根式复习卷实测）。题图并排要用 `display:flex` 包裹题干+SVG，外层加 `break-inside:avoid` 让整块一起换页。
- **节标题防孤悬**：`.sec-title` 加 `break-after:avoid`，否则标题可能单独留在上一页末尾、内容在下一页。
- **速查表防断行**：表格单元格内逐小问包 `<span style="white-space:nowrap">…</span>`，断行只发生在小问之间，不会把 "(3)" 与其结果分开。
- **解析卷解析块附题干**：每题【答案】前加【题干】引用（含 cases 方程组），学生看解析卷即可对照原题，不必翻原卷（2026-12-06 课后作业卷实测提升可用性）。
- **脚本结果必须落盘再读**：终端 stdout 可能不回显或乱码（GBK 控制台），验算/组卷/核验脚本一律把结果写 txt（UTF-8）后用 Read 读取；含中文引号的 Python 字符串内层引号用「」，批量 Edit 后 grep 复核是否真正写入。
- **判断题/近似值也要 sympy 验算**：不等断言直接 `==` 比较 sympy 表达式（返回 False 即 FAIL）；近似值先 `sp.N` 再 `round`。借此类抓过的错：`(5/4)√(4/5)=√5/2`（手算误作 √5，正确答案 7√5/2≈7.83 而非 3√5≈6.71）。
- 题号统一由脚本按段分配（选择 1-10、填空 11-20、解答 21-30），不要手写题号；每段题数从数据列表推导，防止两段题号冲突。
- 解析卷结构：卷头 → 答案速查表（表格）→ 逐题【答案+分步解析+考点标签+易错点】。

## 6. 打印 PDF

```
python scripts/print_pdfs.py "outputs\xxx(原卷).html" "outputs\xxx(解析卷).html"
```

禁止 PowerShell 循环 `& edge ... ` 连续调用（竞态：PDF 缺失或旧文件残留）。脚本已内置：独立 user-data-dir、输出轮询（>50KB 算成功）、3 次重试、`--virtual-time-budget=30000` 等公式渲染。

## 7. 核验

pymupdf 逐页导出 PNG（dpi=100）逐页目检 + 文本断言：

```python
import pymupdf
doc = pymupdf.open(pdf)
t = "".join(p.get_text() for p in doc)
assert t.count("$") == 0 and "dfrac" not in t   # 无裸LaTeX
assert "score-table td" not in t                 # 无CSS泄漏
```

目检每页：公式渲染质量、题号连续、分值合计=卷面分、原卷无答案泄漏。

## 8. 三查交付

1. `pre-delivery-fact-check` skill：题目逐题溯源到台账/原图；学生信息与原始材料一致。
2. `de-ai-flavor` skill：`ai_scan.py` 扫两份 HTML，AI味指数>30 改写；"赋能"属米赋官方宣传语豁免。
3. 教研日志：条目追加 `C:\Users\<用户名>\.workbuddy\teaching-log\YYYY-MM.md`（做了什么/量化/产出路径），工作区 `memory/YYYY-MM-DD.md` 记一笔。

最后 present_files 交付 4 个文件（两 PDF + 两 HTML），回复含：素材来源说明、试卷结构、质量核验结果、交付自查声明。

- **HTML 数学串禁用裸 `<` + 字母（2026-12-09 抓到的渲染 bug）**：KaTeX 渲染前浏览器先解析 HTML，`$-1<x\le 2$` 里的 `<x`、`$x+2<y+2$` 里的 `<y` 会被当成 HTML 标签吞掉，导致选项渲染成裸 LaTeX（`<数字` 如 `<3`、`<5` 反而安全）。写不等式时数学串内一律用 KaTeX 的 `\lt` 代替 `<`（`\gt` 可不用，`>` 不触发此问题）。组卷后用 pymupdf 断言 `"$" not in extracted_text` 兜底。
- **raw 字符串里 LaTeX 命令禁写双反斜杠（2026-12-10 抓到的渲染 bug）**：`r"...3x-2\\le x+2..."` 输出字面 `\\le`，KaTeX 把 `\\` 解析为换行命令、命令名 `le` 落单渲染成文字（如 cases 里显示 `lex+2`）。规则：**raw 字符串（r"..."）里数学命令一律单反斜杠**（`\le`、`\ge`、`\neq`、`\times`、`\cdot`、`\pm`）；**非 raw 字符串（"..."）里才写双反斜杠**（`"m\\neq 2"`）。特例：cases 环境的换行符 `\\`（后跟空格/内容）在任何字符串里都要保留两个反斜杠。批量修复脚本：逐行判断含 `r"` 且含 `\\\\`，正则 `\\\\(?=[A-Za-z])` → `\\`（不动 `\\空格` 的换行）。核验时目检解答题页（cases/分式密集区最容易暴露）。
- **print_pdfs 的 `_v时间戳.pdf` 临时名**：目标 PDF 被占用（预览/杀软扫描）时脚本自动改打 `_v<时间戳>.pdf` 并保留，收尾归档前要 glob 检查 `_v*.pdf` 并改名（改不掉就归档 _v 名）。
- **会话 safe-delete 钩子**：部分会话 os.remove 被 safe-delete 接管，删预览过的文件会抛 `[safe-delete][SAFE_DELETE_FAIL_CLOSED]`。收尾清理用「os.rename 挪进工作区 `_trash/`」代替删除。
