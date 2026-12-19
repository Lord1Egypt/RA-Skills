# 会蹬模型 · 通用 AI 编程干活节奏 Skill（小白零门槛版）

> 配套连载文章：《一个人公司的 AI 编程真话连载（1/3）》—— 作者 **赛博通天灵宝**（X: [@clarkwang258](https://x.com/clarkwang258)）

很多朋友换了一个 AI 编程工具（比如从 Claude Code 切到 Codex、DeepSeek Harness 或 Antigravity），以前折腾的私有配置一丢，瞬间感觉自己“退化了”。

这份 Skill 把最抗周期、不挑厂商的 **5 条干活节奏** 做成了一个纯文本文件 [`SKILL.md`](SKILL.md)，**编程小白也能 10 秒上手**，新开任何项目直接丢给大模型，就能按同一套稳扎稳打的节奏开干：

1. **先画图纸，再砸墙**：动手前先给 5 句大白话计划，你点头再改代码；
2. **漏水先找总阀，不贴创可贴**：遇报错先讲根因，禁止 AI 叠补丁造屎山；
3. **验收只认硬证据**：不听 AI 嘴上说“改好了”，必须给测试结果或 3 步肉眼核对清单；
4. **聊乱了就开新群**：对话一脏主动写 10 行 `HANDOFF.md` 交接条，换新窗口 1 分钟接回；
5. **规矩贴在项目墙上**：自动帮你建 1 页通用 `AGENTS.md`，以后换任何模型都不再退化。

---

## 怎么用？（3 种方式，挑最顺手的）

### 方式一：编程小白最懒用法（0 配置，10 秒搞定）
1. 点开本目录下的 **[`SKILL.md`](SKILL.md)**（或直接打开 [原始纯文本链接](https://raw.githubusercontent.com/wbw20000/gold-vm-manager/main/skills/ai-driving-rhythm/SKILL.md)），全选复制；
2. 新建一个项目文件夹，打开你正在用的任意 AI 编程工具（Claude Code / Antigravity / Codex / Cursor / DeepSeek 网页或终端都行）；
3. 粘贴进去，末尾加一句：
   > **“新开一个项目，以后全程照着这份 Skill 节奏开干，我想做的是：____”**

### 方式二：装进 Claude Code / Antigravity / Codex（一劳永逸）
打开终端，把 `SKILL.md` 下载到你的全局或项目 Skills 目录即可（以 Claude Code 为例）：

```bash
mkdir -p ~/.claude/skills/ai-driving-rhythm
curl -fsSL https://raw.githubusercontent.com/wbw20000/gold-vm-manager/main/skills/ai-driving-rhythm/SKILL.md \
  -o ~/.claude/skills/ai-driving-rhythm/SKILL.md
```

如果你用的是项目级配置，把 `~/.claude/skills/...` 换成当前项目里的 `.claude/skills/ai-driving-rhythm/SKILL.md` 即可；Antigravity 用户放到 `~/.gemini/antigravity/skills/ai-driving-rhythm/SKILL.md`（或工作区 `.agents/skills/ai-driving-rhythm/SKILL.md`）。

### 方式三：搭配本地只读隔离舱一起用（推荐）
想一边让 AI 放手按节奏干活、一边彻底防止它误删主力 Mac 上的私有文件或暴露本机环境？直接回到本仓库主页了解 **[Gold VM Manager](../../README.md)**（Apple Silicon 开源免费，5 分钟拉起带中文桌面的轻量 Debian 13 隔离舱，项目目录默认只读共享，代理断连绝不直连）。
