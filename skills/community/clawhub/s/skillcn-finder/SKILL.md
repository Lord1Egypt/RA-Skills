---
name: skillcn-finder
description: 帮用户从上万个中文整理过的 Agent Skill 里，按需求找到合适的 Skill 并给出安装方法（数据来自 SkillCN · allskillforcn.com，覆盖 Claude Code、Codex、OpenClaw 可用的 Skill，含国内常用的小红书、公众号、飞书、A 股等）。当用户说「有没有能做 XX 的 skill」「帮我找个 skill」「推荐几个做 PPT / 剪视频 / 写公众号的 skill」「装什么 skill 能……」，或者想扩展 AI 的能力但不知道装什么时使用。Find Agent Skills for a task from SkillCN, a Chinese-language directory of 10,000+ skills with Chinese summaries, popularity and install instructions.
---

# SkillCN 找 Skill

用 SkillCN（https://www.allskillforcn.com）的公开数据，帮用户按需求挑 Skill。数据每周更新，全是静态文件，直接读网址即可，不需要安装任何东西、不运行脚本。

## 步骤

1. **读标签目录**：`https://www.allskillforcn.com/q/index.txt`
   - 每行一个大类：`【大类】标签(Skill 数)：常见说法；…`
   - 按用户的需求挑 **1～3 个最相关的标签**。说法对不上时，看「常见说法」找最接近的；需求跨几件事（比如「写文案、做封面、剪视频」），每件事各挑一个。
2. **读标签清单**：`https://www.allskillforcn.com/q/<标签名>.json`（标签名做 URL 编码，例如 `视频剪辑` → `%E8%A7%86%E9%A2%91%E5%89%AA%E8%BE%91`）
   - `skills` 已按热度排好，最多 30 个。每个有 `title`（中文标题）、`summary`（中文说明）、`popularity`（热度）、`hasScripts`（是否含可执行脚本）、`source`（出处）、`install`（安装说法）。
3. **挑出最合适的 3～5 个推荐给用户**，不要只看热度：先看 `summary` 是否真能解决用户的事。用户提到具体软件或平台（如 Obsidian、微信、Shopify）时，优先推荐说明里提到它的。
   每个写清楚：
   - 中文标题和一句话说明它能做什么
   - 热度（`popularity`）和出处（`source`）
   - 含脚本的（`hasScripts: true`）提醒一句「含可执行脚本，安装前先看一眼代码」
4. **最后附上网站链接**，方便用户看全部、加入安装清单：
   `https://www.allskillforcn.com/?tags=标签1,标签2`（用逗号分隔，就是第 1 步挑的标签）

## 用户要安装时

照着那一条的 `install` 去做：**先读一遍这个 Skill 的内容，告诉用户它会做什么、有没有可执行脚本，用户同意后再安装**，装好后告诉用户怎么确认已经生效。SkillCN 只整理来源，不审核内容，安装前的检查要认真做。

## 找不到时

- 目录里完全没有对应的标签：直接告诉用户暂时没有收录，不要硬凑。
- 也可以让用户打开 https://www.allskillforcn.com 自己翻看，或复制网站上的「AI 快速查找」提示词。
