---
name: novel-humanize
description: 把 AI 味十足的小说稿子改写得像真人作者写的——去模板句、去解说腔，补具体细节、人情世故和对白潜台词；按体裁（网文/言情/悬疑/文学）调整标准，改前备份、改后保真校验，可选记录 AI 检测结果做改前改后对比。用户说「去AI味」「降AI率」「AI味太重」「太像AI写的」「加点人味」「写得像人写的」「过AI检测」「AIGC率太高」「这段小说润色得不像AI」时使用；全程本地运行、不依赖任何 API key；只处理小说、网文、短篇故事等叙事性文字，不用于论文、公文、营销文案。
slug: novel-humanize
displayName: 小说去AI味
version: 1.0.2
summary: 把 AI 味的小说改写得像真人写的：按体裁去模板句与解说腔，补人情世故与对白潜台词，避开 LLM 改写自身的通病；改前备份、改后保真校验。全程本地运行、不需要任何 API key；交付的是底稿，建议作者最后亲笔过一遍。
tags: [写作, 小说, 去AI味, 润色, AI检测, humanize, novel]
license: MIT
---

# 小说去 AI 味

目标：把稿子改得像一个具体的作者写的，而不是把 AI 句换成另一种漂亮句。
硬约束：情节、人物、设定、伏笔、专名一个字都不能变；改的只是"怎么说"。
本技能不依赖任何 AI 检测器、不需要任何 API key、不联网上传稿件；检测对照只能手工录入结果，是可选步骤。

## 流程

### 0. 弄清上下文（缺了就问，不要猜）
必问：
- **体裁**：网文 / 言情 / 悬疑 / 传统文学——决定诊断参数 `--genre` 与可保留的套路，见 [references/genre-notes.md](references/genre-notes.md)
- **视角**：第几人称、跟随谁
- **人物关系**：谁比谁辈分高、谁欠谁人情、互相怎么称呼
- **年代、地域、阶层**：决定细节与口音

有前文必须读。长篇先看稿件目录有没有 `人物表.md`（见第 6 节），有则必读。
用户给了自己写过的样本 → 先按 [references/style-profile.md](references/style-profile.md) 建风格档案；没给就不建，不假装知道作者风格。

### 1. 备份与体检
```bash
cp 稿件.txt 稿件.txt.bak                       # 原稿绝不覆盖
python3 scripts/lint_ai_tells.py 稿件.txt --genre webnovel --md 体检_改前.md
python3 scripts/ai_check.py 稿件.txt --compare  # 看该稿是否已有检测记录
```
- 本地体检只找表层套路（模板句、排比、情绪命名、段落均匀度、高频口癖），按段落列出得分，用来决定先改哪里。
- 对照 [references/ai-tells.md](references/ai-tells.md) 给体检列出的段落标病灶类型，不要全局替换。

### 2. 重写（逐段，不整篇重生成）
手法在 [references/human-craft.md](references/human-craft.md)，核心三件事：
1. **具体**：通用名词换成有来源的专名、价格、牌子、动作
2. **人情世故**：用礼数、称呼、台阶、人情债演关系
3. **潜台词**：人物不说真心话

优先级：结构节奏 > 对白 > 神态情绪 > 叙述解释 > 词汇句式。只做词汇句式是换皮。
**同时避开 LLM 改写自身的通病**（见 ai-tells.md 第 8 节）：套话删干净了，稿子仍会带着 LLM 的痕迹——一行一句的整齐对白、中文稿里用英文直引号、反转/点题式收尾、每段收得干干净净、加的细节个个"有用"。按该节逐条避开，实测有效。
改完跑体检时留意"高频短语"一栏：改写者自己引入的口癖（如"看了"×5）比原稿的套话更隐蔽。

每章/每节改完立刻做保真校验：
```bash
python3 scripts/check_fidelity.py 稿件.txt 改稿.txt --names-file 人物表.md
```
退出码非 0 就回去修：专名、数字、《》内容、字数偏差 ±20% 是硬线；「疑似新增人名」「对白行数变化」是软警告，确认是有意的再放行。

### 3. 复检与迭代
```bash
python3 scripts/lint_ai_tells.py 改稿.txt --genre webnovel --md 体检_改后.md
```
- 本地体检目标：机器味指数 < 6/千字，无段落 ≥ 5 分，无结构性问题
- 有风格档案时加跑 `python3 scripts/style_profile.py --compare 风格样本.txt 改稿.txt`
- 用户要求对照 AI 检测结果时（可选，见下节），目标按用户给的阈值
- 不达标再做一轮，**最多三轮**。仍不达标停下汇报：哪些段、为什么、是否允许动叙述结构。

### 4. 交付
**定位：交付的是底稿，建议作者最后亲笔过一遍**——至少改写两三成句子、加入只有本人知道的细节，这比任何改写手法都更能让稿子带上作者的痕迹。
三样缺一不可：
1. **改后全文**（文件名带版本：`第三章_去AI味_v1.txt`）
2. **体检对比**：改前/改后的体检指数与结构性问题
3. **改动说明**：按段落列改动类型（对白潜台词 / 补礼数动作 / 删情绪命名 / 拆段调节奏），一屏以内

不要用"优化了语言表达""提升了可读性"这类话写说明。

### 5. 可选：AI 检测对照
只在用户要求时做，不是流程必经步骤。**本技能不调用任何检测接口、不需要 API key、不上传稿件**；只支持把任意检测器（网页版或本地工具）的结果手工录入，做改前改后对比。
```bash
python3 scripts/ai_check.py 改稿.txt --record --ai 0.42 --suspect 0.10 --source 朱雀 --note 改后v1
python3 scripts/ai_check.py 改稿.txt --compare      # 各轮变化
```
- 用户在任何检测器测完，把百分比抄进来即可，记录文件默认在稿件同目录 `检测结果.jsonl`。
- 脚本只在本地读写这个记录文件；没有 `--record` / `--compare` 时会提示用法并退出，不会尝试联网。
- 检测器是概率模型，不同工具、不同文本长度结果会差很多。**只报实测数字，不承诺"必过"**；没有实测就写"未实测"。

### 6. 规则调整
诊断规则在 [references/lint-rules.json](references/lint-rules.json)：正则、权重、体裁系数、白名单都在里面。
某条规则对这本书误报频繁 → 加白名单上下文或调该体裁的 `genre_weight`，不要改脚本。改完跑 `python3 -m unittest test_scripts`。

### 7. 长篇工作流
- **人物表** `人物表.md`：每行一个名字；另附称呼（谁叫他什么）、辈分关系、口头禅、未回收伏笔。保真校验用 `--names-file` 读它。
- **逐章处理**：一次一章，改前读上一章改后稿保持口吻；章末钩子按 [genre-notes.md](references/genre-notes.md) 的体裁惯例。
- **每章独立留痕**：体检报告 `体检_第N章_改前.md / _改后.md`；检测记录（如有）按稿件名自动归档。
- 改动涉及新增信息（新口头禅、新称呼）→ 更新 `人物表.md`，并在交付说明里提示。

## 脚本一览（全部只依赖 Python 标准库）
| 脚本 | 用途 |
|---|---|
| `scripts/lint_ai_tells.py <txt> --genre X [--json] [--md 报告.md] [--top N] [--rules 自定义.json]` | 规则驱动的本地体检，按段打分 + 整篇统计 + 高频短语 |
| `scripts/check_fidelity.py 原稿 改稿 [--names-file 人物表.md] [--max-drift 0.2]` | 保真校验，退出码 1 表示有硬性差异 |
| `scripts/style_profile.py <txt>` / `--compare 作者样本 改稿` | 统计指纹与作者相似度偏差 |
| `scripts/ai_check.py <txt> --record --ai 0.42 --suspect 0.10 --source 名称 --note 备注` | 录入任意检测器的结果（纯本地） |
| `scripts/ai_check.py <txt> --compare` | 打印该稿各轮检测记录；记录文件默认 `检测结果.jsonl`，环境变量 `NOVEL_HUMANIZE_LOG` 可改 |
| `scripts/test_scripts.py` | 单元测试：`python3 -m unittest test_scripts` |

所有脚本均不读取 API key、不发起网络请求、不上传稿件；`ZHUQUE_API_KEY` / `ZHUQUE_API_URL` 等变量已不再使用。
