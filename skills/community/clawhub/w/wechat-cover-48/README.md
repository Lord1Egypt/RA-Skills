# wechat-cover

一个给 Claude Code / Agent Skills 用的技能：用 HTML/CSS + 本机 Chrome 生成**微信公众号封面**，内置 **48 种可预览、可挑选的视觉风格**，同时输出：

- 2.35:1 横封面：**1350 × 575 px**
- 1:1 方形封面：**900 × 900 px**

所有文字和数字由代码精确排版，不依赖 AI 生图模型，改字改色重跑即可。

## 48 种风格

8 个分类 × 6 种，完整目录和选型建议见 [`references/styles.md`](references/styles.md)，示例画廊见 [`demo/gallery.html`](demo/gallery.html)（预览图在 `demo/previews/`）。

| 分类 | 编号 | 代表风格 |
|---|---|---|
| 数据看板 | 01–06 | 浅色数据看板、深色仪表盘、橙色增长曲线、环形进度仪表 |
| 社论极简 | 07–12 | 极简大字报、极简瑞士、报纸头版、复古印刷、金句引号、超大数字 |
| 科技代码 | 13–18 | 终端代码、深色霓虹、代码编辑器、网格赛博、芯片电路、蓝图工程 |
| 撞色潮流 | 19–24 | 黄黑撞色、红色头条、蓝橙对撞、孟菲斯波普、斜切分栏、荧光警报 |
| 手账生活 | 25–30 | 手账贴纸、便签墙、胶带拍立得、蜡笔涂鸦、黑板粉笔、拼贴杂志 |
| 渐变玻璃 | 31–36 | 紫色渐变、玻璃拟态、极光流体、日落橙紫、薄荷清爽、深海蓝紫 |
| 自然艺术 | 37–42 | 水墨留白、宣纸印章、水彩晕染、森林纸纹、海洋波浪、星空银河 |
| 商务报告 | 43–48 | 商务深蓝、投行红金、咨询白绿、路线图、图标概览、表格清单 |

## 安装

### 方式一：npx（推荐）

使用 skills CLI 全局安装（落到 `~/.agents/skills/wechat-cover`，并自动链接到 Claude Code）：

```bash
npx skills add onyourway-cn/wechat-cover -g -y
```

或指定 skill 名安装：

```bash
npx skills add onyourway-cn/wechat-cover --skill wechat-cover -g -y
```

安装前可以先列出仓库里识别到的技能：

```bash
npx skills add onyourway-cn/wechat-cover --list
```

### 方式二：手动安装

把仓库放进 Claude Code 的 skills 目录：

```bash
git clone https://github.com/onyourway-cn/wechat-cover.git ~/.claude/skills/wechat-cover
```

或在 Claude Code 会话里让 agent 把本目录拷到 `~/.claude/skills/wechat-cover/`。新会话会出现 `wechat-cover` 技能。

安装后首次渲染前确认依赖：Node.js 18+、本机 Chrome，以及 Playwright（`playwright` 或 `playwright-core`，在 `scripts/` 下执行 `npm install` 可补装 `playwright-core`）。

## 使用

在 Claude Code 里直接说：“帮我给这篇公众号文章做封面，先看看有哪些风格” 或 “用黄黑撞色给《……》做一张公众号封面”。

命令行也可以直接用：

```bash
# 列出 48 种风格
node scripts/gallery.js --list

# 渲染 48 种风格预览 + gallery.html
node scripts/gallery.js --out ./wechat-cover-gallery

# 渲染指定风格的两版封面
node scripts/render.js --style 19 \
  --title "月合入 1.1 万个 PR" --highlight "1.1 万" \
  --subtitle "回滚率反而只有 0.47%" \
  --stat-label "回滚率" --stat-value "0.47%" \
  --note "PR 809 → 10,926 · 贡献者 15 → 227" \
  --footer "不靠人肉 review：架构约束 + 静态分析 + 验证" \
  --out ./wechat-cover-out
```

## 依赖

- Node.js 18+
- 本机 Chrome / Chromium / Edge
- Playwright（`playwright` 或 `playwright-core`）。在 `scripts/` 下执行 `npm install` 安装 `playwright-core`，或用 `PLAYWRIGHT_MODULE` 指向已安装的模块。`playwright-core` 不下载浏览器，直接驱动本机 Chrome。

## 目录结构

```
wechat-cover/
├── SKILL.md                     # 技能说明（Claude 读取）
├── README.md
├── LICENSE
├── scripts/
│   ├── render.js                # 单风格出图 CLI
│   ├── gallery.js               # 风格目录 / 画廊生成 CLI
│   ├── engine.js                # 加载 48 种风格并渲染 HTML
│   ├── kit.js                   # 文案处理、转义、基础样式
│   ├── cli-util.js              # 参数解析
│   ├── playwright-util.js       # Playwright + Chrome 截图
│   └── styles/                  # 8 个分类文件 × 6 种风格
├── references/
│   └── styles.md                # 48 种风格目录与选型建议
├── evals/evals.json             # 测试用例
└── demo/                        # 示例画廊与预览图
```

## 来源

封面风格与尺寸、渲染方式参考了历史封面设计记录（A–L 12 种初版风格扩展为 48 种）。本技能不读取凭证、不访问网络，只处理本地文本并用本机 Chrome 渲染。
