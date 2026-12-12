# novel-anti-ai-polish · 中文网文去 AI 味通用 Agent Skill

[![License: Non-Commercial](https://img.shields.io/static/v1?label=License&message=Non-Commercial&color=red)](./LICENSE)
[![Python 3.9+ Zero Deps](https://img.shields.io/static/v1?label=Python&message=3.9%2B+Zero+Deps&color=blue)](#直接在终端里试跑cli-独立可用)
[![Agent Skill](https://img.shields.io/static/v1?label=Agent+Skill&message=Open+Standard&color=orange)](#30-秒安装任意-agent-通用)
[![InkSpire](https://img.shields.io/static/v1?label=InkSpire&message=%E5%A2%A8%E7%81%B5%E5%9B%A2%E9%98%9F&color=7c3aed)](https://inkspires.cn)
[![小说去AI · 朱雀优化](https://img.shields.io/static/v1?label=%E5%B0%8F%E8%AF%B4%E5%8E%BBAI&message=%E6%9C%B1%E9%9B%80%E6%A3%80%E6%B5%8B%E4%BC%98%E5%8C%96&color=10b981)](#实测效果对比腾讯朱雀-ai-检测)

`#小说` `#网文` `#去AI` `#去AI味` `#朱雀` `#朱雀AI检测` `#降AI率` `#网文精修` `#AgentSkill` `#墨灵小说`

> 由 **[墨灵小说（InkSpire）](https://inkspires.cn)** 团队开源维护 · 装进任意 AI Agent 即可用的中文网文去 AI 味精修与量化体检技能（**v18.3.0**）。以**去 AI 味 / 过朱雀为绝对第一优先级，同时严控总耗时（3~4 步、1~2.5 分钟极速出稿，拒绝多轮空转）**，基于 **650 部前 LLM 经典中文网文** 统计语言模型（含 **`H650 <= 9.25` 滑窗硬门禁与 `TTR <= 49.5%` 高信噪比 P0 守卫**）与 **103 份真实朱雀报告增量守卫** 打造，**纯 Python 标准库、零第三方依赖、单章 ~15 ms 本地体检**，支持 **快速模式 / 深度模式 / 朱雀报告定点微调**。

---

## 实测效果对比（腾讯朱雀 AI 检测）

> 以下为同一段高 AI 浓度古风网文草稿使用 **Gemini-4-Hydrogen** 配合本 Skill 精修前后的真实检测截图对比（从 **100% AI 特征** 降至 **100% 人工特征**）：

### 精修前（原文：100% AI 特征 / 0% 人工特征）
![精修前朱雀AI检测结果：100% AI特征](docs/images/zhuque_before.png)

### 精修后（Gemini-4-Hydrogen 润色稿：100% 人工特征 / 0% AI 特征）
![精修后朱雀AI检测结果：100% 人工特征](docs/images/zhuque_after.png)

> [!IMPORTANT]
> **效果预期、模型建议与人工复核说明（请务必阅读）**
> 1. **尽量使用旗舰级模型润色**：本地脚本负责毫秒级量化体检与排版清洗，实际改写自然度与脱壳深度高度依赖宿主 Agent 的底座模型，**强烈建议优先使用 Gemini-4 系列（如上方对比图即由 `Gemini-4-Hydrogen` 润色）等高级/旗舰推理模型执行**；小参数或轻量模型往往容易流于表面同义替换。
> 2. **不承诺 100% 去除 AI 痕迹**：AI 检测结果受原文题材、叙事密度、原始 AI 浓度以及所用底座模型能力共同影响。上方截图为单章实测案例，不同文章的效果会存在波动；本 Skill 的目标是在**优先保住原意、人物性格与作者文笔**的前提下，**尽可能保障去 AI 效果**，而非盲目破坏正文去硬刷检测分。
> 3. **润色后请务必人工检查原文**：大模型改写仍有可能引入细微语义偏移、人设/称谓/设定细节偏差、轻微语病或个人文风变化。**正式连载发布或投稿前，请作者务必对照原文通读核对，并按自己的手感做最后微调。**

---

## 工作模式一览（从日常速修到定点精磨）

本 Skill 不设运行轮次硬上限，你可以按当下场景自由选择或组合以下模式：

| 模式 | 适用场景 | 执行方式与特点 |
| :--- | :--- | :--- |
| **⚡ 快速模式（默认）** | 日常连载更新、追求效率 | **3~4 步一次到位（约 30~60 秒）**：首轮整章强脱壳重写 + 一命令合一清洗/本地体检/原稿保真核对；只要通过高杠杆 P0 绿区门禁（零红窗、无丢专名/数字、无 AI 毒词）立即出稿，不陷入低效空转。 |
| **🔬 深度模式（多轮深磨）** | 关键章节、开篇黄金三章、高浓度 AI 草稿 | 首轮交付后，AI 会主动询问是否继续追修（也可一开始直接指定「用深度模式」）。深度模式会围绕 `p1_deep_tips` 进阶指标（650 本书句式骨架、对话标签与粘合词密度、均段长短错落、`的/了/地` 分布等）做多轮递进优化，直到达到满意质感。 |
| **🎯 朱雀报告定点微调** | 跑完朱雀/其他检测后仍有局部标黄、标红 | **直接把检测报告 PDF 或结果截图上传给 AI**！AI 会严格遵守**「绝不动已标绿段落」**原则，仅对标黄/标红段落做单次批量外科手术式重述并复检——既守住已通过段落的原味，又更快更准地压低局部风险。 |
| **📊 整书 / 多章批量体检** | 排查存稿风险、锁定最需要改的章节 | 多核并行几秒钟扫完整个章节目录，按安全窗口和风险峰值排序，优先对高风险章节动手。 |
| **✍️ 低 AI 味新章直写** | 按大纲/细纲从零起草低 AI 味正文 | 自动读取对应题材金样例与 650 本书真人骨架，成稿后顺手过一遍本地清洗与体检。 |

---

## 核心技术特性

1. **双引擎本地量化体检（无需 GPU / 无需联网 / 零 `pip` 依赖）**
   - **Engine 1（统计语言模型）**：内置 348 KB 压缩版 650 部前 LLM 经典网文 3-gram 语言模型（`assets/classic_lm_640.json.gz`，纯统计频次表，零版权风险），实时计算每 500 字滑窗交叉熵偏离（`H650`）。
   - **Engine 2（650 本书真人骨架 + 103 篇朱雀增量风险雷达）**：完整保留经实战验证的 650 本书真人对话标签、高频粘合词、高召回滑窗风险模型与 4-gram 深度脱壳门禁；在此之上增量拦截 **高频 `不是…而是…` 对比转折腔**、**连续单句流水账分镜（`chop_streak >= 6`）**、**连续同人名打头**、**公文大纲腔**、**高频「那」堆砌与句长扁平** 以及 **`的/地/得` 误用**，同时过滤 AI 套话防 `--orig` 专名误报、放宽比喻阈值保护原稿生动比喻。
2. **原作者级保真铁律 + `--orig` 原稿对照**
   - 坚决拒绝为了压低检测率而曲解原意、删残主谓宾与排比；自动识别**电报体抽血**（`的/了/地 < 3.6%`）、**垫字注水**（`之中/的时候`）与**生硬文言腔**；
   - `--orig` 毫秒级核对**字数留存率、关键数字留存率、高频专名留存率与 4-gram 脱壳深度**；默认保留作者单处情绪感叹号（如 `找到了！`）与 `【】` 提示框，仅拆分超过 120 字的砖墙段。
3. **极速一命令合一流水线**
   - `scripts/fast_check.py --clean-in-place --orig <原稿> --with-snippets --with-fewshot` 单条命令 ~15 ms 完成无损清洗、题材样例内联、全部报红窗口提取与原稿保真核对，砍掉 60% 以上无效工具轮次。

---

## 30 秒安装（任意 Agent 通用）

本仓库遵循开放 **Agent Skills** 目录规范，根目录即为完整 Skill，开箱即用：

### 方式一：Git 一键克隆（推荐）

```bash
# Claude Code（全局安装）
git clone https://github.com/mahaonanStart/novel-anti-ai-polish.git ~/.claude/skills/novel-anti-ai-polish

# Codex CLI（全局安装）
git clone https://github.com/mahaonanStart/novel-anti-ai-polish.git ~/.codex/skills/novel-anti-ai-polish

# Cursor（项目级安装）
git clone https://github.com/mahaonanStart/novel-anti-ai-polish.git .cursor/skills/novel-anti-ai-polish
```

### 方式二：使用 `npx skills` 或下载 ZIP

```bash
npx skills add mahaonanStart/novel-anti-ai-polish
```

也可直接前往本仓库 [Releases](https://github.com/mahaonanStart/novel-anti-ai-polish/releases) 下载最新精简版 `novel-anti-ai-polish.zip`，导入 **OpenClaw / 星枢 / 其他开放 Agent 平台**。

| 客户端 / 平台 | 放置路径 / 安装方式 |
| :--- | :--- |
| **Claude Code** | `~/.claude/skills/novel-anti-ai-polish/` 或项目内 `.claude/skills/novel-anti-ai-polish/` |
| **Codex CLI** | `~/.codex/skills/novel-anti-ai-polish/` 或项目内 `.agents/skills/novel-anti-ai-polish/` |
| **Cursor** | 项目内 `.cursor/skills/novel-anti-ai-polish/` 或 `~/.cursor/skills/novel-anti-ai-polish/` |
| **OpenClaw / 其他开放 Agent** | 直接克隆至 `skills/` 目录或上传 Release 中的 ZIP 导入 |
| **墨灵（InkSpire） / 星枢** | 墨灵站内可直接启用原生版 `inkspire-anti-ai-polish`，或直接上传本 ZIP 导入 |

---

## 对话触发示例

安装后，直接在任意 Agent 对话里自然描述即可：

- **⚡ 快速模式（日常保真精修）**：
  > `帮我用 novel-anti-ai-polish 给 chapter01.txt 做一下快速保真去 AI 味精修`
- **🔬 深度模式（多轮深磨）**：
  > `这一章是开篇重点章，请用 novel-anti-ai-polish 的深度模式多打磨几轮，尽量保住原意和人物口癖的同时压低 AI 痕迹`
- **🎯 朱雀报告定点微调（上传 PDF / 截图）**：
  > `我把刚才精修好的稿子跑了一次朱雀 AI 检测，这是检测报告 PDF / 截图，帮我只针对标黄和标红的段落继续微调，已经标绿的段落不要动`
- **📊 整书批量体检**：
  > `先别改写，用 novel-anti-ai-polish 帮我扫描 ./chapters/ 目录，看看哪几章 AI 风险最高`

---

## 直接在终端里试跑（CLI 独立可用）

无需安装任何第三方 Python 包，直接用系统自带 Python 3 即可独立体验本地清洗与体检引擎（**已针对 Windows 开箱优化**：内置终端 UTF-8 代码页自适配、自动兼容 UTF-8 / UTF-8-BOM / GBK / GB18030 / UTF-16 记事本与 cmd/PowerShell 文件，无需手动 `chcp 65001` 或设置 `PYTHONIOENCODING`，且支持不足 200 字短文本轻量体检；Windows 下若无 `python3` 命令，直接替换为 `python` 即可）：

```bash
# 1. 首轮分诊 + 内联题材样例 + 全部报红窗口（一命令搞定，~15ms）
python3 scripts/fast_check.py chapter1.txt --profile auto --with-snippets --with-fewshot

# 2. 精修后一键清洗 + 体检 + 原稿保真对照（一命令合一，~15ms）
python3 scripts/fast_check.py chapter1_polish.txt --clean-in-place --orig chapter1.txt --profile auto --with-snippets

# 3. 单章人类可读完整体检报告
python3 scripts/check_anti_ai.py chapter1_polish.txt --orig chapter1.txt

# 4. 整本书多章并行批量体检
python3 scripts/check_anti_ai.py ./chapters/ --profile auto
```

---

## 目录结构

```text
novel-anti-ai-polish/
├── SKILL.md                           # Agent Skill 主指令（快速/深度/朱雀定点微调 + 保真铁律）
├── README.md                          # 使用说明、对比图与安装指南
├── LICENSE                            # 非商业开源协议（版权所有 © 墨灵团队）
├── docs/
│   └── images/                        # 朱雀实测前后对比截图
├── assets/
│   └── classic_lm_640.json.gz         # 650 部前 LLM 经典网文压缩 3-gram 语言模型（348 KB）
├── references/
│   ├── genre_fewshots.md              # 8 大题材 100% 原创无版权金样例（--with-fewshot 自动内联）
│   └── profiles_and_fixes.md          # 8 套统计档案、过度失真与红灯处方、防误杀白名单
└── scripts/
    ├── fast_check.py                  # Agent 极速一体化入口（清洗 + 内联样例 + 红窗 + 保真 + P0/P1门禁）
    ├── check_anti_ai.py               # 双引擎完整报告与多章并行批量体检引擎
    └── clean_anti_ai.py               # 零 Token 保真排版清洗与边界去重脚本
```

---

## 关于出品方：墨灵小说（InkSpire）

- **通用开源 Skill**：零成本挂载到你手头的任意 Agent，快速与深度模式自由切换，配合朱雀等检测报告定点打磨，**推荐搭配 Gemini-4 系列等旗舰/强推理模型执行**。
- **长篇创作工作台**：如果你正在写长篇网文连载，欢迎体验本 Skill 出品方 **墨灵小说（InkSpire）**——专为长篇作者打造的 AI 创作工具：
  - **剧情画布 & 章节画布**：可视化拆解场景节拍、事件因果与伏笔回收，写长篇不卡文、不丢线；
  - **万物百科 & 作品记忆**：自动沉淀人物状态、世界观设定与当前剧情时间线，连载几十万字不吃书；
  - **拆书风格包 & 墨灵助手**：提炼参考文风，并像 AI Coding 工具一样对正文与设定做精准局部重构。
  - 官网地址：[https://inkspires.cn](https://inkspires.cn)
  - 创作方法笔记：[墨灵观察博客](https://inkspires.cn/blog/)

---

## 版权与开源协议

- **版权所有 © 2026 墨灵团队（InkSpire Team）**，保留所有权利。
- 本项目采用 **[非商业开源许可协议（InkSpire Non-Commercial License）](./LICENSE)**：
  - ✅ **个人免费使用与学习**：个人作者、开发者与研究者可免费下载、使用、学习及非商业二次分享（个人作者用本 Skill 润色自己作品的文学成果著作权 100% 归作者本人所有，可正常发表连载）；
  - ❌ **禁止未经授权的商业使用**：严禁将本 Skill、脚本、提示词规则或内置 650 部经典统计语言模型集成至商业软件 / SaaS / 付费 API / 竞品写作平台，或进行任何形式的打包售卖与付费分发；
  - 📩 如需商业合作或企业授权，请通过官网 [https://inkspires.cn](https://inkspires.cn) 联系墨灵团队。
