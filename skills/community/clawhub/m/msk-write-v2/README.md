# 城市模拟达人写作 · 加强版（MSK v2）

一个中文写作风格技能包。特点是不只约束"怎么写"，还约束"怎么想"——内置思维画像、五条思维基因，以及输出前的强制双重复检。

## 它做什么

给 AI 助手装上后，用达人风格写文章时：

- 从具体的人和事切入，不用"随着……的发展"这类开头
- 像剥洋葱一样层层深挖，把社会议题拆到结构层
- 用数据和常识支撑观点，不煽情、不喊口号、不贩卖焦虑
- 结尾务实、留有余味，不写空洞鸡汤

相比纯风格仿写，这一版多了一层思维约束，解决"形似神不似"的问题。

## 结构

```
SKILL.md                      主技能入口（触发词、风格DNA、思维基因、双重复检）
references/
  corpus-analysis.md          语料统计原始数据（75篇样本）
  style-guide.md              开头/递进/数据/收尾技法
  thinking-profile.md         思维画像与五条基因的推导
  writing-formulas.md         14种写作公式定义与适配
  self-check.md               双重复检可打印清单
```

## 安装

### 方式一：手动安装
把整个目录放到对应助手的 skills 目录：
- WorkBuddy：`<skills目录>/MSK-write-v2/`
- Claude Code：`~/.claude/skills/MSK-write-v2/`
- Codex：`~/.codex/skills/MSK-write-v2/`

### 方式二：命令行
从 ClawHub 安装：
```bash
clawhub install <owner>/msk-write-v2
```
或从 SkillHub 安装：
```bash
skillhub install <你的skill标识> --dir <skills目录>
```

## 使用

触发词（任选其一）：
- 城市模拟达人写作 / MSK写作 / MSK风格
- 达人写作 / 达人风格
- MSK v2 / 达人加强版

示例：
> 用 MSK 风格写一篇关于年轻人存钱的文章，3000字左右

## 自定义

- 想调风格强度：改 `SKILL.md` 第四部分的口癖词密度和句长指标
- 想加新题材：在 `style-guide.md` 补充对应技法
- 想更新语料：按 `thinking-profile.md` 末尾的"增量更新方法"操作

## 许可

MIT。可自由使用、修改、分发。

## 说明

本技能通过公开文本做风格特征分析生成，属于写作方法总结。所有量化数据来自独立统计，示例均为规则演示，不含任何原文的成段摘录。使用者应遵守所在平台的AI内容标注规范与相关版权规定。
