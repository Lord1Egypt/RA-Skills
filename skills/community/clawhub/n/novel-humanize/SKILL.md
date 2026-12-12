---
name: novel-humanize
description: 把 AI 味的小说稿改得像真人写的——去模板句与解说腔，补具体细节、人情世故和对白潜台词；按体裁（网文/言情/悬疑/文学）调整，改前备份、改后保真校验，可选记录 AI 检测结果做对比。用户说「去AI味」「降AI率」「太像AI写的」「加点人味」「写得像人写的」「AIGC率太高」时使用；自然语言说法如「这段看着像机器写的」「对白太整齐，改得像人说话」也命中；只说「润色一下」时先问是否要去 AI 味。全程本地运行、不需要 API key；只处理小说、网文、短篇故事等叙事文字，不用于论文、公文、营销文案。命中与不命中的完整请求示例见正文「路由对照表」。
slug: novel-humanize
displayName: Novel Humanizer
version: 1.0.4
summary: 把 AI 味的小说改写得像真人写的：按体裁去模板句与解说腔，补人情世故与对白潜台词，避开 LLM 改写自身的通病；改前备份、改后保真校验。全程本地运行、不需要任何 API key；交付的是底稿，建议作者最后亲笔过一遍。
tags: [写作, 小说, 去AI味, 润色, AI检测, humanize, novel]
license: MIT
---

# 小说去 AI 味

目标：把稿子改得像一个具体的作者写的，而不是把 AI 句换成另一种漂亮句。
硬约束：情节、人物、设定、伏笔、专名一个字都不能变；改的只是"怎么说"。
本技能不依赖任何 AI 检测器、不需要任何 API key、不联网上传稿件；检测对照只能手工录入结果，是可选步骤。

**适用边界**：UTF-8 纯文本（`.txt` / `.md`），单次建议不超过 8000 字（约一章），超长按章处理；`.docx` / PDF 先转纯文本。只处理叙事文字，不用于论文、公文、营销文案；不做错别字、零宽字符等对抗式规避。用户只说「润色一下」时先问清是否要去 AI 味，再决定是否进入本流程。触发语的更多说法与冲突仲裁见 [references/faq.md](references/faq.md)。

- **单文件硬上限 20MB**：超出时脚本以退出码 2 停止并提示按章拆分，不会静默读入。
- **批量目录上限 100 个文件**：`--batch` 递归扫描 `.txt` / `.md`，超出即拒绝，提示分批。
- **非 UTF-8 输入**：不猜编码；脚本报出字节位置并给出 `iconv -f GB18030 -t UTF-8` 转码命令。

## 路由对照表

判断能不能用本技能，看「对象 + 诉求」：对象是小说/网文/短篇故事等叙事文字，诉求是去 AI 味、太规整、没人味——两者都满足才进入流程。

命中本技能的完整请求示例：

| 用户原话（示例） | 为什么命中 |
|---|---|
| 「帮我看看这段是不是 AI 写的，太顺了不像人话。」 | 叙事片段 + 「太顺不像人话」= 去 AI 味诉求 |
| 「这本书的对白太整齐了，改得像真人说话。」 | 对白节奏问题，正是本技能核心手法 |
| 「这段我写得太干，加点人味但别动剧情。」 | 「加点人味 + 别动剧情」= 保真前提下改写 |
| 「去去 AI 腔，AIGC 率太高，帮我压一压。」 | 高频口语触发语，直接命中 |
| 「这是我写的一章，读着像模板，按网文的口吻改改。」 | 体裁 + 模板感，走 `--genre webnovel` |

不命中、该转给别的技能：

| 用户原话（示例） | 转给谁 / 原因 |
|---|---|
| 「把这段论文润色一下。」 | 通用写作/润色技能；本技能会改节奏和对白，会把论文改坏 |
| 「把这段翻成英文。」 | 翻译技能；本技能不跨语言 |
| 「写个双十一营销文案。」 | 文案/营销写作技能；本技能只改写已有叙事文本，不生成新文案 |

**只说「润色一下」的追问话术**（不要直接开工）：
> 「你说的润色，是要去 AI 味——把太规整、太像机器的句子改得像人写的，还是改错别字、让语句通顺？如果是小说/网文/故事，我可以按去 AI 味来改，情节、人物、专名一个字不动。」

对方确认「叙事文本 + 要去 AI 味」，才进入下面「0. 弄清上下文」；否则按追问结果转给对应技能。更多说法与冲突仲裁见 [faq.md](references/faq.md) 第 1 节。

## 流程

<a id="flow0"></a>
### 0. 弄清上下文（缺了就问，不要猜）
必问：
- **体裁**：网文 / 言情 / 悬疑 / 传统文学——决定诊断参数 `--genre` 与可保留的套路，见 [references/genre-notes.md](references/genre-notes.md)
- **视角**：第几人称、跟随谁
- **人物关系**：谁比谁辈分高、谁欠谁人情、互相怎么称呼
- **年代、地域、阶层**：决定细节与口音

有前文必须读。长篇先看稿件目录有没有 `人物表.md`（见[第 7 节](#flow7)），有则必读。
用户给了自己写过的样本 → 先按 [references/style-profile.md](references/style-profile.md) 建风格档案；没给就不建，不假装知道作者风格。

<a id="flow1"></a>
### 1. 备份与体检
```bash
cp 稿件.txt 稿件.txt.bak                       # 原稿绝不覆盖
python3 scripts/lint_ai_tells.py 稿件.txt --genre webnovel --md 体检_改前.md
python3 scripts/ai_check.py 稿件.txt --compare  # 看该稿是否已有检测记录
```
- 本地体检只找表层套路（模板句、排比、情绪命名、段落均匀度、高频口癖），按段落列出得分，用来决定先改哪里。
- 对照 [references/ai-tells.md](references/ai-tells.md) 给体检列出的段落标病灶类型，不要全局替换。

<a id="flow2"></a>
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
退出码非 0 就回去修：专名、数字丢失、《》内容、字数偏差 ±20% 是硬线；新增数字默认只算软警告——补价格、年份这些具体细节是允许的，但悬疑稿里数字可能是线索，要加 `--strict-numbers` 逐条复核。「疑似新增人名」「对白行数变化」同为软警告，确认是有意的再放行。

多条规则冲突时的优先级：**保真硬线 > 体裁惯例 > 人味建议 > 软警告**，详见 [faq.md](references/faq.md) 第 3 节。短稿自动识别不出人名时会提示显式传 `--names-file`，不要跳过。

<a id="flow3"></a>
### 3. 复检与迭代
```bash
python3 scripts/lint_ai_tells.py 改稿.txt --genre webnovel --md 体检_改后.md
```
- 本地体检目标：机器味指数 < 6/千字，无段落 ≥ 5 分，无结构性问题
- 短于 600 字的样本会标 `short_sample` 并给出提示：密度按千字折算会放大单条命中，只按段落命中定位，不要和整章指数横向比较
- 有风格档案时加跑 `python3 scripts/style_profile.py --compare 风格样本.txt 改稿.txt`
- 用户要求对照 AI 检测结果时（可选，见下节），目标按用户给的阈值
- 不达标再做一轮，**最多三轮**。仍不达标停下汇报：哪些段、为什么、是否允许动叙述结构。

<a id="flow4"></a>
### 4. 交付
**定位：交付的是底稿，建议作者最后亲笔过一遍**——至少改写两三成句子、加入只有本人知道的细节，这比任何改写手法都更能让稿子带上作者的痕迹。
三样缺一不可：
1. **改后全文**（文件名带版本：`第三章_去AI味_v1.txt`）
2. **体检对比**：改前/改后的体检指数与结构性问题
3. **改动说明**：按段落列改动类型（对白潜台词 / 补礼数动作 / 删情绪命名 / 拆段调节奏），一屏以内

不要用"优化了语言表达""提升了可读性"这类话写说明。

<a id="flow5"></a>
### 5. 可选：AI 检测对照
只在用户要求时做，不是流程必经步骤。**本技能不调用任何检测接口、不需要 API key、不上传稿件**；只支持把任意检测器（网页版或本地工具）的结果手工录入，做改前改后对比。
```bash
python3 scripts/ai_check.py 改稿.txt --record --ai 0.42 --suspect 0.10 --source 朱雀 --note 改后v1
python3 scripts/ai_check.py 改稿.txt --compare      # 各轮变化
```
- 用户在任何检测器测完，把百分比抄进来即可，记录文件默认在稿件同目录 `检测结果.jsonl`。
- 脚本只在本地读写这个记录文件；没有 `--record` / `--compare` 时会提示用法并退出，不会尝试联网。
- 检测器是概率模型，不同工具、不同文本长度结果会差很多。**只报实测数字，不承诺"必过"**；没有实测就写"未实测"。

<a id="flow6"></a>
### 6. 规则调整
诊断规则在 [references/lint-rules.json](references/lint-rules.json)：正则、权重、体裁系数、白名单都在里面。
某条规则对这本书误报频繁 → 加白名单上下文或调该体裁的 `genre_weight`，不要改脚本。`--rules` 自定义文件会与内置规则合并，缺键自动补齐；写正则时注意 JSON 转义（`\s` 在 JSON 里写 `\\s`）。改完从技能根目录跑 `python3 -m unittest scripts.test_scripts`。

<a id="flow7"></a>
### 7. 长篇工作流
- **人物表** `人物表.md`：每行一个名字；另附称呼（谁叫他什么）、辈分关系、口头禅、未回收伏笔。保真校验用 `--names-file` 读它。
- **逐章处理**：一次一章，改前读上一章改后稿保持口吻；章末钩子按 [genre-notes.md](references/genre-notes.md) 的体裁惯例。
- **每章独立留痕**：体检报告 `体检_第N章_改前.md / _改后.md`；检测记录（如有）按稿件名自动归档。
- 改动涉及新增信息（新口头禅、新称呼）→ 更新 `人物表.md`，并在交付说明里提示。

## 脚本一览（全部只依赖 Python 标准库）

快速跳转：[体检脚本](#lint) ｜ [保真校验](#fidelity) ｜ [风格指纹](#profile) ｜ [检测留痕](#aicheck) ｜ [工具与测试](#tools)

<a id="lint"></a>
### 体检脚本 lint_ai_tells.py

| 用法 | 说明 |
|---|---|
| `scripts/lint_ai_tells.py <稿件.txt> --genre X [--json] [--md 报告.md] [--top N] [--rules 自定义.json]` | 单文件：规则驱动的本地体检，按段打分 + 整篇统计 + 高频短语 |
| `scripts/lint_ai_tells.py --batch 目录 [--genre X] [--json] [--md 汇总.md] [--top N]` | 批量：递归扫描 `.txt` / `.md`，逐文件摘要 + 一张汇总表；最多 100 个文件、单文件 20MB |

<a id="fidelity"></a>
### 保真校验 check_fidelity.py

`scripts/check_fidelity.py 原稿 改稿 [--names-file 人物表.md] [--max-drift 0.2] [--strict-numbers]`：退出码 1 表示有硬性差异；`--strict-numbers` 把新增数字也设为硬线。数字丢失、专名/书名号变化始终是硬线。

<a id="profile"></a>
### 风格指纹 style_profile.py

`scripts/style_profile.py <稿件.txt>` 统计指纹；`--compare 作者样本 改稿` 给出与作者样本的偏差（越小越像，但只是统计逼近，不替代读者判断）。

<a id="aicheck"></a>
### 检测留痕 ai_check.py

- `scripts/ai_check.py <稿件.txt> --record --ai 0.42 --suspect 0.10 --source 名称 --note 备注`：录入任意检测器的结果（纯本地）。
- `scripts/ai_check.py <稿件.txt> --compare`：打印该稿各轮记录；记录文件默认 `检测结果.jsonl`，环境变量 `NOVEL_HUMANIZE_LOG` 可改。

<a id="tools"></a>
### 工具与测试

- `scripts/safe_io.py`：统一 UTF-8 读取、20MB 上限、JSON/JSONL 容错与可操作错误提示（供上述脚本调用）。
- `scripts/test_scripts.py`：单元测试 `python3 -m unittest scripts.test_scripts`。

所有脚本均不读取 API key、不发起网络请求、不上传稿件；`ZHUQUE_API_KEY` / `ZHUQUE_API_URL` 等变量已不再使用。诊断信息走 stderr，stdout 只留报告或 JSON；退出码契约与常见坑以 [faq.md](references/faq.md) 第 5 节为准，冲突仲裁优先级以第 3 节为准，此处不重复清单。真实输入、改稿与体检报告样例见 [examples/README.md](examples/README.md)。

## 版本

- **v1.0.4**：新增 `lint_ai_tells.py --batch` 批量体检（逐文件摘要 + 汇总表、100 文件上限）；单文件 20MB 硬上限与非 UTF-8 明确提示；四个脚本入口的错误处理/退出码统一；补路由对照表与导航锚点；示例文件统一连字符命名。
- **v1.0.3**：修复白名单正则双重转义与悬疑体裁 CV 豁免；短样本标注不可比；新增数字改为软警告并提供 `--strict-numbers`；统一文件读取错误处理与规则合并校验；补 FAQ、README 与真实样例。
- **v1.0.2**：移除 API key 与联网耦合，改为纯本地检测记录。

## 导航

- 入口：[README.md](README.md)（目录结构与快速开始）｜ 路由判断：[路由对照表](#路由对照表)、[faq.md](references/faq.md) 第 1 节
- 流程跳读：[0 弄清上下文](#flow0) ｜ [1 备份与体检](#flow1) ｜ [2 重写](#flow2) ｜ [3 复检与迭代](#flow3) ｜ [4 交付](#flow4) ｜ [5 检测对照](#flow5) ｜ [6 规则调整](#flow6) ｜ [7 长篇工作流](#flow7)
- 脚本跳读：[体检](#lint) ｜ [保真](#fidelity) ｜ [风格指纹](#profile) ｜ [检测留痕](#aicheck) ｜ [工具与测试](#tools)
- 资料索引：手法 [human-craft.md](references/human-craft.md)，病灶 [ai-tells.md](references/ai-tells.md)，体裁差异 [genre-notes.md](references/genre-notes.md)，常见问题 [faq.md](references/faq.md)，样例 [examples/README.md](examples/README.md)
