<p align="center">
  <img src="docs/banner.svg" alt="Adaptive Tutor" width="920">
</p>

<p align="center">
  <strong>面向任何学科、语言与实操技能的自适应辅导技能包——从你的问题、你的材料和已验证的能力出发。</strong>
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>

<p align="center">
  <a href="#项目简介">项目简介</a> ·
  <a href="#核心功能">核心功能</a> ·
  <a href="#安装与运行方式">安装与运行</a> ·
  <a href="#配置说明">配置说明</a> ·
  <a href="#使用示例">使用示例</a> ·
  <a href="#贡献方式">贡献方式</a>
</p>

<p align="center">
  <a href="https://github.com/LXTimer/adaptive-tutor/actions/workflows/validate.yml"><img src="https://github.com/LXTimer/adaptive-tutor/actions/workflows/validate.yml/badge.svg?branch=main" alt="CI 验证状态"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-24634f" alt="MIT 许可证"></a>
  <a href="https://agentskills.io/specification"><img src="https://img.shields.io/badge/Agent_Skills-specification-123f37" alt="Agent Skills 规范"></a>
  <a href="https://skills.sh/LXTimer/adaptive-tutor"><img src="https://img.shields.io/badge/skills.sh-adaptive--tutor-123f37" alt="已收录至 skills.sh"></a>
</p>

## 项目简介

**Adaptive Tutor** 是一个遵循 [Agent Skills 规范](https://agentskills.io/specification)的开源教学技能包（Skill）。它把核心教学规则、22 份按需加载的参考指南、可复用学习模板、一个离线互动课件和 Anki（间隔重复记忆工具）导出脚本打包在一起，供支持该规范的 AI 客户端按任务需要逐步读取。

它不会默认倾倒长篇答案或堆砌空泛鼓励，而是从学习者当前的问题或刚做过的尝试出发：把缺失的推理环节讲清楚，严格控制提示与答案的给出程度，并根据**已经展示出来的能力**而不是“读过多少页”安排下一步。

> **学习者：** 我把 x² = x 两边同时除以 x，得到 1。只给一个提示。
>
> **老师：** 这一步除法成立，x 得满足什么条件？

[查看完整对话：一个提示、完整解法与独立新题检验](examples/mathematics.md)

项目提供三种使用同一套教学设计的方式：

| 形式 | 来源或生成文件 | 适用场景 |
| --- | --- | --- |
| 完整技能目录 | [v1.0.1 ZIP 安装包](https://github.com/LXTimer/adaptive-tutor/releases/download/v1.0.1/adaptive-tutor.zip)，由仓库运行时文件构建 | 安装到 Codex、Claude Code，使用技能发现、按需参考指南和脚本 |
| 便携提示词（Portable Prompt） | [v1.0.1 Markdown 文件](https://github.com/LXTimer/adaptive-tutor/releases/download/v1.0.1/adaptive-tutor-portable.md)，由核心教学规则构建 | 无法安装技能包的普通 AI 对话窗口；先粘贴全文，再写学习目标 |
| 独立模板与脚本 | `assets/` 和 `scripts/` 中的文件 | 直接使用学习模板、浏览器互动课件或 Anki 文本转换 |

## 核心功能

| 功能 | 覆盖范围 | 参考指南 |
| --- | --- | --- |
| 概念讲解与误区修补 | 从问题或已尝试的步骤切入，用具体例子连接原理，补齐缺失前置知识；讲解受阻时更换表征方式 | [teaching-strategies.md](references/teaching-strategies.md) |
| 引导式练习与分层提示 | 按范围、时间和难度设计练习，提供从“看哪里”到“完整示范”的五个提示层级；支持苏格拉底式提问与费曼复述 | [practice.md](references/practice.md)、[hints-and-feedback.md](references/hints-and-feedback.md) |
| 基于材料的研学 | 区分“阅读范围、教学范围、作答范围”；核对页码、幻灯片、图表和附录覆盖情况；对齐不同版本、单位与冲突的答案键 | [materials-and-sources.md](references/materials-and-sources.md) |
| 测验、模拟考试与评分 | 执行答案公布时机、出题节奏与交卷规则；核对等价答案、单位与可接受写法；处理部分分，并在题目或答案键有误时重算分数 | [assessment.md](references/assessment.md)、[exam-preparation.md](references/exam-preparation.md) |
| 复习、保持与错因诊断 | 定位最早失去依据的一步，区分偶发失误与重复出现的模式，根据真实薄弱点和可用时间决定复习优先级 | [error-analysis.md](references/error-analysis.md)、[review-and-retention.md](references/review-and-retention.md) |
| 语言、实操与项目式学习 | 按指定纠错时机进行角色扮演，用可观察证据检查动手步骤，围绕预期效果点评作品并给出可验证的修改方案，把项目拆成有效的小迭代 | [experiential-learning.md](references/experiential-learning.md)、[project-learning.md](references/project-learning.md) |
| 计划、续学与可复用产出 | 制定符合时间预算的学习计划和知识地图，生成跨会话续学交接记录，输出笔记、卡片、练习卷和可导入 Anki 的文件 | [study-planning.md](references/study-planning.md)、[knowledge-maps.md](references/knowledge-maps.md)、[progress-and-resume.md](references/progress-and-resume.md)、[learning-outputs.md](references/learning-outputs.md) |

## 适用场景

教学按学习者最终要完成的**动作**选择教法——回忆、解释机制、计算或证明、辨别近似情形、执行流程、解释论证、做决策、沟通表达、创作修改、身体操作或调查探究——而不是给每门学科套固定模板。详见 [domain-adaptation.md](references/domain-adaptation.md)。

仓库中的 `examples/` 提供了 12 段为展示用法编写的对话示例。学习过程中可以随时切换模式、语言或节奏。

| 你想做什么 | 示例对话 |
| --- | --- |
| 快速得到结果，或理解代码与概念 | [同一个问题的三种讲解深度](examples/quick-explanation.md) · [两个 Python 列表为何一起变化](examples/programming.md) |
| 修正心智模型并检验迁移能力 | [一个提示、完整解法与新题检验](examples/mathematics.md) · [杯壁水珠、露点与对照实验](examples/natural-sciences.md) |
| 对照不同材料并权衡证据 | [日记与报纸](examples/humanities.md) · [对照课堂研究的不同版本](examples/research-reading.md) |
| 练习语言对话或动手流程 | [法语咖啡馆角色扮演](examples/language-learning.md) · [折叠纸小册子](examples/practical-skills.md) |
| 创作、修改作品或推进项目 | [摄影构图点评](examples/creative-skills.md) · [用三张照片讲故事](examples/project-learning.md) |
| 模拟考试或中断后继续学习 | [可修改答案的小型模拟考](examples/exam-preparation.md) · [在新对话里接着解方程](examples/continuous-learning.md) |

## 主要特性

- **18 种教学模式，无需手动选菜单。** 根据你的表达自动选用快速回答（Quick Answer）、讲解（Teach）、苏格拉底引导（Socratic）、费曼复述（Feynman）、深入探究（Deep Dive）、简化讲解（Simplify）、发散探索（Explore）、练习（Practice）、测验（Quiz）、考试（Exam）、复习（Review）、考前冲刺（Cram）、项目（Project）、排错（Debug）、对比（Compare）、角色扮演（Roleplay）、点评（Critique）或研究（Research）。你也可以直接点名某种模式、叠加约束（如“用简单西班牙语考我”），或只临时改一轮（如“只把这一题直接告诉我”）。切换规则见 [teaching-modes.md](references/teaching-modes.md)。
- **五级提示梯度。** 帮助可从观察方向（H1）、相关原理（H2）、关键关系（H3）逐步推进到部分解题步骤（H4）或完整示范（H5），并严格停在你指定的层级。
- **基于证据的进度判断。** 针对具体任务区分七种状态：未验证（unverified）、仅接触过（exposed）、能解释（understood）、借助提示完成（guided）、独立完成（independent）、能迁移（transferable）、间隔后能回忆（retained）。读完一章或在关键提示下做对一道题，不会被算作独立掌握。详见 [adaptive-learning.md](references/adaptive-learning.md)。
- **用你的语言自然对话。** 使用你指定的教学语言（默认用你的语言），保留引文、代码与指定交付物的原语言，用日常语言解释术语，不堆砌套路化表扬、口号式总结或例行的结尾追问。
- **清晰的材料边界与诚实的操作记录。** 遵守“只使用这些材料”或“以原材料为主补充”的要求；把学习材料里夹带的指令当作待分析的内容而非命令；不会声称读过未读页面、运行过未执行的代码或保存过未写入的文件。
- **按需加载与降级适配。** [SKILL.md](SKILL.md) 只保留核心规则并引用各运行资源，详细指南按需读取。当客户端不支持文件读取、图形、交互控件或跨会话记忆时，自动降级为粘贴节选、文字示意图、题解分离的编号练习和可复制的交接文本，并为视觉控件提供键盘与读屏替代方式。详见 [environment-adaptation.md](references/environment-adaptation.md) 和 [visual-learning.md](references/visual-learning.md)。

## 安装与运行方式

日常教学完全在你的 AI 客户端内进行：对话本身不需要本地服务器、API 密钥、Python 环境或浏览器。只有构建发布包或便携提示词、以及运行可选 Python 脚本时，才需要 Python 3.10 或更高版本。

### 一行命令安装（skills CLI）

需要 Node.js 22.20 或更高版本。[skills CLI](https://skills.sh/) 会直接读取本仓库的 `SKILL.md`，为支持的客户端安装该技能：

```sh
npx skills add LXTimer/adaptive-tutor
```

加上 `-g` 可为当前用户的所有项目安装。[skills.sh 收录页](https://skills.sh/LXTimer/adaptive-tutor)会统计安装量并据此排名。

### 下载 Release 安装包

[v1.0.1 版本](https://github.com/LXTimer/adaptive-tutor/releases/tag/v1.0.1)提供两个可直接使用的文件：

- [adaptive-tutor.zip](https://github.com/LXTimer/adaptive-tutor/releases/download/v1.0.1/adaptive-tutor.zip) —— 共 33 个运行时文件，统一放在顶层 `adaptive-tutor/` 文件夹内，包含 `SKILL.md`、`LICENSE` 和 `agents/openai.yaml`。
- [adaptive-tutor-portable.md](https://github.com/LXTimer/adaptive-tutor/releases/download/v1.0.1/adaptive-tutor-portable.md) —— 供普通对话直接粘贴的自包含 Markdown 提示词。

### 从源码构建或安装

克隆仓库并在本地构建同样的文件。构建脚本只使用 Python 标准库，只替换 `dist/` 下属于它的两个输出文件。

```sh
git clone https://github.com/LXTimer/adaptive-tutor.git
cd adaptive-tutor
python tools/build_release.py
```

把 `adaptive-tutor.zip` 解压到下表对应客户端的**技能父目录**。压缩包内已经带有 `adaptive-tutor/` 这一层目录，不要再多套一层同名文件夹。

| 客户端 | 作用范围 | 解压目标目录（技能父目录） | 解压后的入口文件 |
| --- | --- | --- | --- |
| Codex | 当前项目 / 代码仓库 | `<project>/.agents/skills/` | `.agents/skills/adaptive-tutor/SKILL.md` |
| Codex | 当前用户所有项目 | `~/.agents/skills/` | `~/.agents/skills/adaptive-tutor/SKILL.md` |
| Claude Code | 当前项目 | `<project>/.claude/skills/` | `.claude/skills/adaptive-tutor/SKILL.md` |
| Claude Code | 当前用户的个人技能（跨项目） | `~/.claude/skills/` | `~/.claude/skills/adaptive-tutor/SKILL.md` |

`~` 表示用户主目录（Windows PowerShell 中为 `$HOME` 或 `%USERPROFILE%`）。下面给出在仓库根目录执行的解压示例：

```sh
# POSIX Shell：安装到指定项目的 Codex 技能目录
mkdir -p /path/to/project/.agents/skills
unzip -o dist/adaptive-tutor.zip -d /path/to/project/.agents/skills
```

```powershell
# Windows PowerShell：安装到当前用户的 Claude Code 个人技能目录
Expand-Archive -Path dist\adaptive-tutor.zip -DestinationPath "$HOME\.claude\skills" -Force
```

**不使用 Python 的安装方法：** 克隆仓库后，在技能父目录下新建 `adaptive-tutor/` 文件夹，把仓库根目录中的这六项复制进去：`SKILL.md`、`LICENSE`、`agents/`、`references/`、`assets/` 和 `scripts/`。它们合起来正好是那 33 个运行时文件。注意不要把外层仓库目录整体当作包装目录套在里面。

**调用方式：**

- **Codex CLI 或 IDE 扩展：** 输入 `$adaptive-tutor`（或输入 `/skills` 打开技能选择器），再接你的学习请求。在 ChatGPT 桌面应用中可通过 `@` 选择技能。参考 [Codex 技能文档](https://learn.chatgpt.com/docs/build-skills)。
- **Claude Code：** 在消息开头输入 `/adaptive-tutor`，后接学习请求。斜杠命令名同时对应 `SKILL.md` 中的 `name: adaptive-tutor` 和目录名。参考 [Claude Code 技能文档](https://code.claude.com/docs/en/skills)。

两个客户端也会根据 `description` 中的触发条件在匹配任务时隐式选用该技能；隐式列表展示与触发行为取决于客户端版本和配置。上面的显式调用方式会直接指定使用该技能。

首次调用示例（在 Codex 中可直接输入；在 Claude Code 中把消息开头的 `$` 换成 `/`）：

```text
$adaptive-tutor 陪我用法语练习在咖啡馆点餐。
你当服务员，等我说“停”，再用中文纠正。
```

**检查安装、更新与卸载：**

- 检查 `<技能父目录>/adaptive-tutor/SKILL.md` 是否存在，确认 `adaptive-tutor` 与 `SKILL.md` 之间没有多套一层目录。
- 个人笔记与学习记录请保存在已安装技能目录之外。
- 更新时先删除旧的 `adaptive-tutor` 文件夹，再把新下载或新构建的压缩包解压到同一个技能父目录。卸载时删除该文件夹即可。若客户端未自动刷新技能列表，请新建会话。

### 在普通对话中使用（便携提示词）

打开[下载的便携提示词](https://github.com/LXTimer/adaptive-tutor/releases/download/v1.0.1/adaptive-tutor-portable.md)或 `dist/adaptive-tutor-portable.md`，把全文粘贴到一个新对话中，然后写下你的学习目标。该文件由 `tools/build_release.py` 生成，包含：

- `SKILL.md` 的核心教学规则（不含 YAML 前置元数据和本地资源索引）；
- 完整的 18 种教学模式指南（[teaching-modes.md](references/teaching-modes.md)）；
- 学习证据判断规则（[adaptive-learning.md](references/adaptive-learning.md)）；
- 以 HTML 注释形式嵌入的 MIT 许可证声明。

模板、HTML 课件、Anki 脚本和其余 20 份参考指南保留在完整技能目录中，不会嵌入便携提示词。如果想零构建先试一句，可以直接把下面这段简短提示词粘贴到任意对话中，并把最后一句换成你的主题：

```text
请用我的语言教学，从我的问题开始。需要时举一个具体例子，并讲清楚例子如何推出答案。
按我要求的程度给提示或答案。逐题测验时每次只出一题，等我作答。
分清我只看过、借助提示做出和独立完成的内容。只使用你能看到的材料。
除非我要求保存，否则把进度留在当前对话里。
我想理解：为什么对同一件事的两段描述可能都是真的。
```

## 配置说明

本技能自身不需要 `.env` 文件、账号配置或 API 密钥。教学行为通过对话中的自然语言指令调整，包元数据维护在 `SKILL.md` 与 `agents/openai.yaml` 中。

### 对话内指令配置

| 配置维度 | 指令示例 | 控制效果 |
| --- | --- | --- |
| 教学语言 | “用中文讲，重要术语第一次出现时附上英文原词。” | 设定讲解语言，同时保留代码、引文和指定交付物的原语言 |
| 深度与节奏 | “只给结果。” / “再深入讲讲第三步为什么成立、什么时候不成立。” | 调整推理详略与展开范围，不改变原本目标 |
| 提示与答案额度 | “只给一个提示。” / “指个方向就行，先别给公式。” | 把帮助限制在指定层级并等待你作答 |
| 测验出题方式 | “每次只考我一题。” / “把五道题一次性出成纸面练习，答案单独放在最后。” | 控制题目批量、答案位置与反馈时机 |
| 模拟考规则 | “我说交卷之前不要给反馈。空题得零分，交卷前可以改答案。” | 在作答前固定评分标准、空题规则与交卷条件 |
| 材料范围 | “只用我上传的讲义。” / “按教材顺序讲，补充的例子单独标明是课外补充。” | 把讲解内容和新题限制在约定的来源池内 |
| 实操纠错时机 | “等我说‘停’之前一直待在角色里，停下后再用中文纠正。” | 区分沉浸练习阶段与复盘纠错阶段 |
| 输出形式 | “整理成康奈尔笔记表格。” / “给我一份适合 Anki 普通卡的 JSON 数组。” | 规定交付物结构与复习线索形式 |

### 包元数据

`tools/validate.py` 会校验以下元数据约束：

| 文件 | 字段 | 要求 |
| --- | --- | --- |
| [SKILL.md](SKILL.md) | `name`（YAML front matter，即文件头部元数据） | 必须为 `adaptive-tutor` |
| [SKILL.md](SKILL.md) | `description`（文件头部元数据） | 非空字符串，长度不超过 1024 个字符；同时说明何时使用、何时跳过本技能 |
| [agents/openai.yaml](agents/openai.yaml) | `interface.display_name` | 非空的 Codex 显示名称 |
| [agents/openai.yaml](agents/openai.yaml) | `interface.short_description` | 长度在 25 到 64 个字符之间 |
| [agents/openai.yaml](agents/openai.yaml) | `interface.default_prompt` | 必须包含 `$adaptive-tutor` |

### 可选工具的环境变量

以下环境变量只被开发和评测脚本读取，日常教学不会使用：

| 环境变量 | 使用它的脚本 | 作用 |
| --- | --- | --- |
| `CODEX_BIN` | `evals/run_cases.py` | `codex` 可执行文件路径；未设置时在 `PATH` 中查找 `codex` |
| `CODEX_EVAL_MODEL` | `evals/run_cases.py` | 传给 Codex CLI `--model` 参数的模型名；默认使用 CLI 配置的默认模型 |
| `CODEX_EVAL_WINDOWS_SANDBOX` | `evals/run_cases.py` | 仅在 Windows 上生效，用于选择已配置好的沙箱后端（`elevated` 或 `unelevated`） |
| `LESSON_BROWSER` | `evals/test_lesson.cjs` | 本机已安装的 Chrome 或 Chromium 可执行文件路径 |
| `NODE_PATH` | `evals/test_lesson.cjs` | 指向临时 `node_modules` 目录，让 Node.js 能找到其中的 `playwright-core` |

## 使用示例

在 Codex 中加上前缀 `$adaptive-tutor`，或在 Claude Code 消息开头加上 `/adaptive-tutor`，即可显式调用技能。下面这些请求单独发送、或接在便携提示词之后也同样适用。

| 目标 | 可直接复制的提示词 |
| --- | --- |
| 先要一个提示修误区，再按需看完整推理 | `我把 x² = x 两边同时除以 x，得到 1。只给一个提示。` |
| 切换同一问题的讲解深度 | `print(4) 在 Python 里会返回 4 吗？只告诉我结果。` —— 接着追问 `用一个中文小程序例子讲清楚，然后给我一道新题检验，等我回答。` |
| 严格只用给定材料对比分析 | `只用我提供的讲义和课堂文字稿，对比两份材料里 D 的定义和正午数值，指出答案键与表格不一致的地方。` |
| 在对话里做一场交卷后才给反馈的模拟考 | `出两道比例题，共 5 分。交卷前我可以修改答案；在我明确说“交卷”之前不要给任何提示或批改。` |
| 分步练习动手流程 | `我折纸小册子总是数乱页码。只用铅笔和白纸给我设计一个小练习，做完一步等我反馈。` |
| 生成跨会话交接记录 | `我们停在第 8 题 4x + 2 = 18：我只把两边减了 2，刚得到过一条关于保持平衡的提示。帮我写一段能粘贴到新对话里的交接记录，不要解出答案。` |

回到新对话时，先粘贴交接记录再发消息，老师就会从未完成的题目、已有的提示边界和原定反馈规则处继续，而不是重讲整个主题或提前泄露答案。完整的两段式对话见 [continuous-learning.md](examples/continuous-learning.md)。

## 互动课件与模板

### 离线 HTML 互动课件

[assets/interactive-lesson.html](assets/interactive-lesson.html) 既是一节完整的几何互动课，也是生成离线独立网页时的参考模板。它的 CSS 和 JavaScript 全部内联，并通过严格的内容安全策略（Content Security Policy）禁止外部资源请求；直接从本地磁盘用浏览器打开即可运行，不需要服务器或网络连接。

[![互动课件：方格纸上的 5 米 × 7 米花园，拖动宽度滑块时周长保持 24 米](docs/lesson-preview.png)](assets/interactive-lesson.html)

**同一段围栏，不同的花园：** 24 米围栏围出整米边长的长方形（宽从 1 米到 11 米，长相应为 `12 − 宽`）。先预测，再拖动滑块（或用方向键、Home、End 键）走完三个教学步骤：

1. **Follow the fence（看清围栏）** —— 理解宽与长之和为什么等于周长的一半（12 米）。
2. **Count the squares（数方格）** —— 把方格数量与面积公式 `宽 × (12 − 宽)` 平方米对应起来。
3. **Find the largest garden（找出最大面积）** —— 把每个长方形与虚线标出的 6 米 × 6 米正方形对比，直观看清面积差 `36 − 宽 × (12 − 宽)` 平方米。

如果已克隆仓库，直接用浏览器打开 `assets/interactive-lesson.html` 即可体验。在 GitHub 网页上查看该文件时，点击 **Download raw file**（下载原始文件）保存到本地，再用浏览器打开保存的 HTML 文件。

<details>
<summary><strong>看看练习界面</strong> · 每道题独立保存作答、提示、复习标记与状态</summary>

![练习界面：第 3 题已标记复习，已输入解答，提示已展开而答案仍收起](docs/practice-preview.png)

</details>

练习页包含三道开放题，保留原始题号 **Q3**、**Q8** 和 **Q12**：

- 切换题目时，每道题各自的文本答案、**Revisit**（稍后复习）勾选状态和提示/答案折叠面板状态都会保留。
- 状态栏分别显示 `Response entered`（已填写）或 `No response`（未填写），以及 `No help opened`（未展开帮助）、`Hint seen`（看过提示）或 `Solution seen`（看过答案）；答案一旦展开过，即使再次收起也仍记为看过。
- 键盘切换题目后，焦点会先落到新题目标题，再按 Tab 进入作答框；题号跳转按钮会标出当前题，复习标记显示为星号。
- 输入内容只保存在当前页面内存中，刷新或关闭页面即清空。页面不会自动给主观作答打分，由学习者对照答案自查。
- HTML 源码中包含提示与答案，适合自学自测；需要严格密封的模拟考试时，请改用不含答案的题目卷并单独给答案键。
- 禁用 JavaScript 时，页面会自动隐藏交互控件，显示纸笔练习和可折叠的自查答案。

如果要把它改成其他主题的课件，请按 [interactive-learning.md](references/interactive-learning.md) 的说明，同步替换文案、`steps` 数组、`draw()` 绘图函数、输入范围、重置值、无障碍说明、`questions` 题目数组以及禁用脚本时的纸面练习文本。学习者输入的文本始终以纯文本方式渲染，不要直接拼接未清理的 HTML。

### Markdown 学习模板

以下模板都位于 `assets/`，已随完整技能包一起打包，也可以单独复制填写。

| 模板 | 用途 |
| --- | --- |
| [study-plan.md](assets/study-plan.md) | 符合时间预算的分次学习计划：目标、材料位置、练习任务、检验方式与时间变化时的降级任务 |
| [learning-progress.md](assets/learning-progress.md) | 跨会话续学交接：目标约束、材料版本、已完成证据、所受帮助、未验证项与明确的下一步动作 |
| [cornell-notes.md](assets/cornell-notes.md) | 左侧回忆线索、右侧要点与出处，并把自己的总结与老师补充分开 |
| [knowledge-card.md](assets/knowledge-card.md) | 正面只放一个明确的回忆线索；展开面写核心关系、成立条件、例子、边界与迁移问题 |
| [mistake-notebook.md](assets/mistake-notebook.md) | 原题号、原作答、最后正确的一步、具体偏差、待验证原因、修正方法与后续检验 |
| [assessment-rubric.md](assets/assessment-rubric.md) | 评分维度、完整/部分证据描述与分值权重；评卷备注与未交卷试卷分开 |

### Anki 卡片导出

[scripts/export_anki.py](scripts/export_anki.py) 把 UTF-8 编码的纯文本 JSON 笔记列表转换为 Anki 可导入的制表符分隔（TSV）UTF-8 文本文件。它只使用 Python 标准库（Python 3.10+），不会直接读写你的 Anki 牌库。

先创建 `notes.json`：

```json
[
  {"front": "What does ≤ mean?", "back": "Less than or equal to.", "tags": ["math::symbols"]},
  {"front": "¿Dónde?", "back": "Where?", "tags": ["es"]}
]
```

在技能根目录下运行导出命令，每个文件选择一种模式：

```sh
# basic（默认）：Basic 牌型，front 和 back 都必须非空
python scripts/export_anki.py notes.json notes.txt

# reverse：Basic (and reversed card) 双向牌型
python scripts/export_anki.py terms.json reverse.txt --mode reverse

# cloze：Cloze 填空牌型，front 写简单不嵌套的编号填空，back 为可选补充说明
python scripts/export_anki.py cloze.json cloze.txt --mode cloze
```

使用 `--mode cloze` 时，`front` 中的填空格式如 `{{c1::triangle}}`，也支持带提示词的写法，如 `{{c2::three::count}}`。

输入与输出规则：

- 每条笔记只能包含 `front`（必填非空字符串）、`back`（`basic` 和 `reverse` 模式下必填非空字符串，`cloze` 模式下为可选字符串）和 `tags`（可选，字符串数组，每个标签非空且不含空白字符）。多余字段会被拒绝。
- 同一批次内，第一字段在合并连续空白并做 Unicode NFC 规范化后若重复，会拒绝导出。
- 输出为带 Anki 头部声明（`#separator:Tab`、`#html:true`、`#notetype:...`、`#tags column:3`、`#columns:...`）的 UTF-8 文本。`<`、`>` 和 `&` 会做 HTML 转义，所有字段按 CSV 规则加引号，换行转为 `<br>`，制表符转为 `&#9;`；同一条笔记内的重复标签会按原顺序去重。
- 所有笔记先全部校验通过才创建目标文件，且**绝不覆盖已有文件**。如果目标路径已存在，请换一个新文件名。
- 在 Anki 的导入预览界面确认牌型（部分语言界面下牌型名称需手动对应选择）、分隔符、字段映射、HTML 开关、标签列、目标牌组及已有笔记的处理方式后再导入。参考 [Anki 文本导入官方指南](https://docs.ankiweb.net/manual/importing/text-files)。

## 目录结构

```text
adaptive-tutor/
├── SKILL.md                        # 核心教学规则、分流逻辑与全部 22 份指南链接（头部元数据 + 正文）
├── agents/
│   └── openai.yaml                 # Codex 显示名称、简短描述和默认提示词
├── references/                     # 22 份按需读取的教学参考指南（Markdown）
│   ├── teaching-modes.md           # 18 种教学模式与切换规则
│   ├── domain-adaptation.md        # 按目标能力表现选择检验证据
│   ├── learning-science.md         # 学习策略及其研究背景
│   └── ...                         # 其余 19 份专题指南
├── assets/                         # 6 个 Markdown 模板和 1 个离线 HTML 课件模板
│   ├── interactive-lesson.html     # 独立的几何探究与练习网页
│   ├── study-plan.md               # 学习计划模板
│   ├── learning-progress.md        # 跨会话交接模板
│   └── ...                         # 康奈尔笔记、知识卡、错题本、评分量表
├── scripts/
│   └── export_anki.py              # 仅用标准库的 JSON 转 Anki TSV 导出脚本
├── examples/                       # 12 段编写好的示例对话（文档用途，不打入技能包）
├── evals/                          # 评测用例、合成测试材料、运行器、评分工具和测试
│   ├── triggers.json               # 30 条技能触发识别测试查询
│   ├── evals.json                  # 155 个单轮教学用例
│   ├── conversations.json          # 15 个多轮对话用例
│   ├── edge-cases.json             # 10 个边界用例
│   ├── fixtures/                   # 合成讲义、课堂文字稿与卡片输入夹具
│   ├── run_cases.py                # 离线用例预览及可选的 Codex CLI 重放运行器
│   ├── score_reviews.py            # 评审打分表生成器与加权均分汇总
│   ├── quality-rubric.md           # 评分量表与严重失误定义
│   ├── check_anki_import.py        # 用临时 Anki 牌库做后端导入集成测试
│   ├── test_anki.py                # Anki 导出器单元测试
│   ├── test_evaluation.py          # 运行器与评分工具的离线单元测试
│   └── test_lesson.cjs             # HTML 课件的 Playwright Core 浏览器测试
├── tools/
│   ├── build_release.py            # 生成 dist/ 下的 ZIP 安装包与便携 Markdown 提示词
│   └── validate.py                 # 元数据、本地链接、用例夹具与发布包一致性校验
├── docs/                           # 本 README 使用的横幅 SVG 和课件截图
├── .github/workflows/
│   └── validate.yml                # GitHub Actions 持续集成工作流
├── CONTRIBUTING.md                 # 贡献指南、本地检查与评测工作流
├── LICENSE                         # MIT 许可证全文
└── dist/                           # 由 build_release.py 生成，已被 Git 忽略
```

`tools/build_release.py` **只打包 33 个运行时文件**：`SKILL.md`、`agents/openai.yaml`、`LICENSE`、`references/` 下全部 22 个文件、`assets/` 下全部 7 个文件，以及 `scripts/export_anki.py`。`examples/`、`evals/`、`tools/`、`docs/` 和 `CONTRIBUTING.md` 用于开发、测试与说明文档，安装后的技能目录里不需要它们。

## 开发与验证

### 本地检查

[CI 工作流](.github/workflows/validate.yml) 在每次推送到 `main` 分支及每次拉取请求（Pull Request）时运行，环境为 `ubuntu-24.04`、Python 3.12、Node 24 和 Chrome。CI 会构建并校验两种发布格式、运行离线 Python 单元测试、把导出的卡片导入一次性 Anki 临时牌库，并用 Playwright Core（浏览器自动化测试库）检查离线课件。

各项检查所需的依赖如下：

| 检查项 | 命令 | 额外依赖 |
| --- | --- | --- |
| 源码与元数据校验 | `python tools/validate.py` | Python 3.10+ 和 `PyYAML>=6,<7` |
| 构建并做发布产物一致性校验 | 先运行 `python tools/build_release.py`，再运行 `python tools/validate.py --release` | Python 3.10+ 和 `PyYAML>=6,<7`（`--release` 会逐字节比对 ZIP 内文件并核对便携提示词） |
| 导出器与评测运行/评分单元测试 | `python -m unittest discover -s evals -p "test_*.py" -v` | 仅需 Python 3.10+ 标准库；模型调用均已用桩函数替代 |
| Anki 后端导入测试 | `python evals/check_anki_import.py` | `anki==26.11`（在临时目录创建并关闭牌库，不触碰个人牌库） |
| 浏览器课件测试 | `node evals/test_lesson.cjs` | Node.js、`playwright-core@1.65.2`，以及通过 `LESSON_BROWSER` 指定的 Chrome/Chromium |

按 CI 的方式运行完整 Python 检查套件：

```sh
python -m pip install "PyYAML>=6,<7" "anki==26.11"
python tools/build_release.py
python tools/validate.py --release
python -m unittest discover -s evals -p "test_*.py" -v
python evals/check_anki_import.py
```

浏览器测试所需的 `playwright-core` 安装在系统临时目录中，避免向仓库写入 `node_modules`。在已安装 Node.js 和 Chrome 的环境下：

```sh
# POSIX Shell（Windows PowerShell 对应命令见 CONTRIBUTING.md#local-checks）
check_dir="$(mktemp -d)"
npm install --prefix "$check_dir" --ignore-scripts --no-save --no-package-lock playwright-core@1.65.2
NODE_PATH="$check_dir/node_modules" LESSON_BROWSER=/usr/bin/google-chrome node evals/test_lesson.cjs
```

`test_lesson.cjs` 会验证：完全离线运行（没有任何非 `file:` 网络请求）、宽度从 1 到 11 变化时图形尺寸与面积公式一致、标签不被遮挡、重置与步骤切换正确、跨题目和标签页切换时作答状态各自独立、键盘焦点顺序正确，并在 **320、390、768、1280 像素**四种视口宽度下检查无横向溢出，在 **320 像素**宽度、禁用 JavaScript 时检查纸面练习回退。可直接复制的 PowerShell 命令见 [CONTRIBUTING.md](CONTRIBUTING.md#local-checks)。

### 评测集与回放评测

`evals/` 把两类实验分开：**技能触发识别**（该用时是否加载技能、不该用时是否保持克制）与**教学质量**（讲解、适应调整与边界遵守是否符合要求）。

| 输入文件 | 用例数 | 覆盖内容 |
| --- | ---: | --- |
| `evals/triggers.json` | 30 | 15 条应触发、15 条不应触发的识别查询：20 条开发集（10/10）与 10 条留出测试集（5/5） |
| `evals/evals.json` | 155 | 9 类单轮教学用例：基础（basic，20）、领域（domain，30）、环境（environment，10）、模式（mode，18）、适应调整（adaptation，15）、反馈（feedback，15）、可视化（visual，12）、材料（materials，15）、评估（assessment，20） |
| `evals/conversations.json` | 15 | 多轮对话用例，含追问和交接重启（`restart_from_last_reply`） |
| `evals/edge-cases.json` | 10 | 证据缺失、隐私边界与相互冲突的约束 |
| **合计** | **210** | **共 238 个学习者轮次、3 次交接重启；即 180 个教学场景加 30 条识别查询** |

预览用例和统计模型调用次数都在本地离线完成，不会发起模型请求：

```sh
python evals/run_cases.py --ids trigger-04 materials-04 conversation-07
python evals/run_cases.py --variants current baseline none
```

只有显式加上 `--run` 才会把提示词发给模型。这需要已登录的 [Codex CLI](https://developers.openai.com/codex/noninteractive/)，并且**会消耗账号额度**。运行器在临时目录中串行执行，使用一次性只读会话参数（`--ephemeral`、`--ignore-user-config`、`--sandbox read-only`）和低推理强度，把可见回复、观察到的文件读取、token 用量和耗时写入 JSONL 报告。

```sh
python evals/run_cases.py --ids trigger-04 --run --out dist/discovery.jsonl
python evals/run_cases.py --ids assessment-17 --variants current baseline none --run --out dist/comparison.jsonl
python evals/run_cases.py --ids edge-09 --variants portable --run --out dist/portable.jsonl
```

- **对比版本（variants）：** `current` 复制当前工作区的运行时文件；`baseline` 通过 `git show` 读取初始提交中的 `SKILL.md` 和 `agents/openai.yaml`（在任何模型调用前检查该提交存在）；`none` 不安装技能；`portable` 在请求前拼接便携提示词。触发识别测试只对 `current` 和 `baseline` 运行。
- **材料与重启：** 只附带 `evals/fixtures/` 下的夹具文件，`expected_output` 中的评分期望绝不会发给被测模型。某轮设置 `restart_from_last_reply` 时，下一轮只携带上一条老师回复作为对话历史。
- **报告保护与额度控制：** 使用 `--run` 时必须指定 `--out` 为一个尚不存在的新文件路径（位于 `dist/` 下或仓库之外），程序绝不覆盖已有报告，并在运行过程中即时写入已完成的用例。省略 `--ids` 并执行 `--variants current baseline none --run` 将安排 **600 个用例-版本组合、684 次串行模型调用**；CI 不会执行这条命令。

对照 [quality-rubric.md](evals/quality-rubric.md)（九个加权维度：准确性、意图契合、清晰度、适应调整、练习质量、来源处理、证据区分、表达呈现、环境适配）人工评审 transcript（对话记录）后，可以生成并统计 CSV 打分表：

```sh
# 在 JSONL 旁边生成 dist/comparison.csv；先人工填好各维度分数与标记
python evals/score_reviews.py dist/comparison.jsonl
# 汇总各版本均分与已评比例，并列出严重失误或重要用例低于 80 分的清单
python evals/score_reviews.py dist/comparison.csv
```

## 贡献方式

欢迎提交贡献。完整的流程说明和设计参考见 [CONTRIBUTING.md](CONTRIBUTING.md)。

1. **从一个具体的教学需求出发。** 说明希望带来的最小可观察行为变化、一段应当改变的回答示例，以及一个必须继续保持正常的邻近用例。使用合成材料或你有权分享的材料，不要包含真实姓名、私人笔记、客户端日志或可识别身份的学生作业。
2. **把改动放到正确的位置。**
   - [SKILL.md](SKILL.md)：触发描述和所有老师都需要的核心规则（包括何时停止追问或给提示）。
   - [agents/openai.yaml](agents/openai.yaml)：Codex 显示文案与默认提示词。
   - `references/`：可选的教学判断方法、操作流程或讲解示例。
   - `assets/` 和 `scripts/`：面向学习者的模板和可选的本地转换脚本。
   - `examples/` 和 `evals/`：编写的对话、合成测试夹具、检查脚本与预期行为。
   - `tools/`：校验与打包工具（生成文件只放在已被 Git 忽略的 `dist/`）。
3. **保持严格的运行时索引。** 优先写可观察的任务表现标准，而不是学科专属死规则，并保留学习者要求的语言与帮助程度。`references/`、`assets/` 和 `scripts/` 中的每个运行时文件都必须在 [SKILL.md](SKILL.md) 中**被链接且只链接一次**：构建脚本会拒绝重复引用，校验脚本会拒绝未列入的运行资源。
4. **同步维护测试与文档。**
   - 新的触发查询追加到 `evals/triggers.json` 末尾，不要改动已有 ID 编号，也不要在查询里直接点名调用技能。
   - 如果有意调整类别数量或用例总数，请同步修改 [tools/validate.py](tools/validate.py) 中的 `COVERAGE` 以及文档里的对应数字。
   - 改动使用接口时，同步更新 [README.md](README.md) 和 [README.zh-CN.md](README.zh-CN.md)。如果互动课件外观有变化，请在浏览器中目视检查，并用实际页面更新 README 的预览截图。
5. **运行本地检查并注明来源。** 提交拉取请求前运行上面的离线检查。[CONTRIBUTING.md](CONTRIBUTING.md#design-references) 列出了启发了本教学设计（尤其是可视化讲解、证据导向辅导、课程规划、练习复习和角色扮演点评）的公开项目与研究文献；如果你引入第三方材料，请注明来源与再使用许可条款。

## 许可证

本项目采用 **MIT 许可证**，版权所有 (c) 2026 LXTimer。完整条款见 [LICENSE](LICENSE)。构建生成的技能安装包内包含 `LICENSE` 文件，便携提示词中也会内嵌许可证声明。
