# Python Tutor (`python-tutor`)

> **v1.0.0** · 一位能自动定位你现有 Python 项目作为真实教材、按天推进微课、先诊断认知卡点再讲透底层模型、并按需生成脱敏精讲资料与分级题目的私人编程导师 Skill。
>
> A personal Python & data-engineering tutor skill that dynamically discovers your real scripts, teaches one micro-lesson a day via Socratic diagnosis and execution-model explanations, and generates desensitized study notes and 3-tier exercises on demand.

---

## 核心特性

- **动态定位你的代码库（不写死路径）**：自动发现当前工作区（或你指定的项目目录）中的 `.py` 脚本、`pyproject.toml` / `requirements.txt`、数据库与数据文件，推断你的真实技术栈（`pandas` / `DuckDB` / `SQL` / `openpyxl` / `Playwright` / `FastAPI` 等）与现有 Python 解释器。
- **每日微课推进（15–25 分钟/天）**：内置优化版 **12 周每日微课路线图**（每周 4 天聚焦微单元 + 第 5 天验收复盘），把纯 Python 地基与 `pandas` / `SQL` / 文件工程化早期桥接，拒绝“只背语法不碰真代码”。
- **先诊断再讲解，直击底层盲区**：每次先用 1 个小问题或短代码片段探测直觉偏差，再按需讲透执行模型（引用绑定、可变对象、`import` 缓存、`DataFrame` vs 二维数组、`pandas groupby` vs `SQL GROUP BY`、本地能跑 vs 定时任务失败）。
- **加餐做资料 & 3 阶出题**：说一声“还要学 / 做资料 / 出题目”，即在工作区 `.python-tutor/` 下生成结构化精讲卡片和 3 阶渐进题（读码预测 → 真实模式排错 → 合成数据动手小题），**默认不剧透答案**。
- **严格只读与强制脱敏**：只读抽样你的生产脚本，绝不修改原项目文件或写入生产库；所有示例与练习自动剥离账号密码、内部 URL 与真实数据，改用 5–20 行合成小样本。
- **状态随工作区保存**：学习档案与打卡记录保存在用户工作区的 `.python-tutor/` 下，Skill 本体保持无状态，升级 Skill 版本不会丢失历史进度。

---

## 目录结构

```text
python-tutor/
├── SKILL.md                          # Skill 主入口与调度指令
├── references/
│   ├── codebase_discovery.md         # 动态代码库发现、技术栈推断与脱敏规范
│   ├── curriculum_roadmap.md         # 12 周每日微课路线图
│   ├── materials_and_exercises.md    # 精讲资料卡片与 3 阶出题模板
│   └── persona_and_pedagogy.md       # 导师人格、认知诊断与 6 层深度规范
└── templates/
    ├── daily_log.md                  # 每日微课与每周验收卡模板
    └── learner_profile.md            # 学习者能力与盲区台账模板
```

---

## 安装与使用

### 1. 在支持标准 Agent Skills 的工具中使用（Codex / Antigravity / WorkBuddy 等）
- **全局安装**：将本目录复制或软链到你的全局 skills 目录（例如 `~/.codex/skills/python-tutor` 或 `~/.gemini/config/skills/python-tutor`）。
- **项目级使用**：将本目录放到任意工作区的 `.agents/skills/python-tutor/` 下即可自动发现。

### 2. 在百度搭子 / OpenClaw / ClawHub 中使用
- 从 ClawHub 安装 `python-tutor`，或将本目录打包导入为自定义 Skill。
- 若你的日常生产脚本放在单独目录，首次对话时告诉导师该目录的只读路径即可。

---

## 常用对话指令示例

- **开始每日微课**：`今天学什么` / `开始 Week 1 Day 1` / `Start next lesson`
- **深入加餐**：`我还要学，针对今天这个点给我做一份精讲资料，再出 3 道题`
- **结合真实脚本**：`结合我项目里的脚本，讲讲 try...finally 和 LEFT JOIN`
- **提交练习验收**：`这是我写的第 3 题代码和运行结果，帮我看看`
- **切换直给模式**：`别问了，直接告诉我底层是怎么执行的`

---

## License

MIT
