---
name: simplify-ppt
description: 去除 AI 生成 PPT（Gamma、NotebookLM、ChatGPT、Kimi 等产出）的"AI 味"。背景替换为 Claude 配色纯色或水墨风图片、每页字体不超过 3 种、文字去框且禁用圆角矩形，并清理渐变、阴影、emoji、装饰形状与 AI 套话。当用户要求"去 PPT 的 AI 味""简化/人味化 PPT""Simplify PPT""让 slides 不像 AI 做的"时使用。
---

# Simplify PPT

安装：把 `simplify-ppt/` 文件夹放进 `~/.claude/skills/`（Claude Code），
或在 Claude.ai 的技能设置中上传 zip；其他支持 Agent Skills 的环境同理。

把"一眼 AI"的幻灯片改造成克制、纸感、像人做的幻灯片。
核心哲学：**AI 味 = 默认值堆叠**（渐变 + 圆角卡片 + emoji + 多彩 + 居中 + 套话）。
逐个换掉默认值，AI 味就消失了。少即是多：留白、纸色、墨色、一种强调色。

## 三条硬规则（处理后必须全部满足）

1. **背景**只允许两种：Claude 配色纯色，或水墨风图片（`assets/bg-ink-light.png`、
   `assets/bg-ink-dark.png`）。禁止渐变、霓虹、科技感光效背景。
2. **每页字体 ≤ 3 种**。默认归一为两种：衬线标题 + 无衬线正文；代码可加等宽第三字体。
3. **文字能不用框就不用框**（去填充、去描边，让文字直接落在纸面上）。
   必须用框时（如图上对比面板）**一律直角**，圆角/切角矩形一律禁止。

## 工作流程

### 0. 依赖

```bash
python3 -m pip install python-pptx Pillow lxml
```

### 1. 审计原稿

```bash
python3 scripts/audit_ppt.py input.pptx          # Markdown 报告
python3 scripts/audit_ppt.py input.pptx --json   # 结构化数据
```

报告给出每页：字体数、颜色数、圆角框、带框文字、渐变、阴影、emoji、
无文字装饰形状、AI 套话、居中比例，以及 AI 味总分。**先读报告再动手。**

### 2. 确认偏好（用户没说清就问，别猜）

- 背景模式：`mixed`（默认：封面/节页浅水墨、内容页纯色、原深色页深水墨）/
  `solid` / `ink-light` / `ink-dark` / `keep`
- 字体方案：`cn-serif`（思源宋体+思源黑体，默认）/ `cn-safe`（宋体+微软雅黑，
  目标机器没装思源时用）/ `en-serif`（Georgia+Calibri）/ `en-safe`
- 框策略：`strip`（默认，文字全部去框）/ `square`（保留框但直角+Claude 浅色底）

### 3. 一键处理（永远输出到新文件，保留原稿）

```bash
python3 scripts/simplify_ppt.py input.pptx -o output.pptx \
    --bg mixed --boxes strip --fonts normalize --font-scheme cn-serif \
    --report changes.json
```

| 参数 | 默认 | 说明 |
|---|---|---|
| `--bg` | `mixed` | 背景模式，见上 |
| `--solid-hex` | `FAF9F5` | 纯色背景色值 |
| `--boxes` | `strip` | 文字框策略；任何模式下圆角都会改直角 |
| `--fonts` | `normalize` | `cap`=仅当超过 `--max-fonts`(3) 时替换多余字体 |
| `--font-scheme` | `cn-serif` | 也可用 `--title-font/--body-font/--mono-font` 指定 |
| `--keep-decor` | 关 | 保留无文字装饰形状（默认删除圆点/色块/异形） |
| `--keep-emoji` | 关 | 保留 emoji（默认删除，符号项目符→•） |
| `--keep-colors` | 关 | 保留原文字颜色（默认映射到 Claude 配色并保证对比度） |
| `--slides` | 全部 | 页码选择，如 `1,3,5-7` |

脚本同时会：压平所有渐变、删除阴影/发光/3D 特效、把主题色与主题字体替换为
Claude 体系（图表/表格随主题自动换色）、删除全幅图片背景与背景色板。

### 4. 人工润色（脚本做不到，agent 必须逐项过一遍）

读 `references/de-ai-checklist.md`，用 python-pptx 对输出文件继续修改：

- 套话标题改写成**有观点的陈述句**（"赋能未来增长" → "三个渠道带来 40% 新增"）
- 拆掉等分卡片网格：改左对齐层级列表或不对称布局，加大留白
- 正文一律左对齐；每页一个论点；删掉"谢谢/Q&A/综上所述"空页（先问用户）
- 内容图片统一降饱和或双色调；图表去网格线、用 Claude 色
- 水墨背景页：文字放在画面上 2/3 留白区，**不要压在山体上**

### 5. 复检

```bash
python3 scripts/audit_ppt.py output.pptx
```

目标：每页 AI 味分 ≤ 2，字体 ≤ 3，圆角框 = 0。
有 LibreOffice 时渲染逐页检查对比度与文字溢出：

```bash
soffice --headless --convert-to pdf output.pptx
```

## Claude 配色速查（完整表见 references/claude-palette.md）

| 角色 | 色值 | 用途 |
|---|---|---|
| canvas 象牙白 | `#FAF9F5` | 主背景 |
| paper 米纸 | `#F0EEE6` | 次级底/卡片 |
| ink 墨黑 | `#141413` | 主文字、深色背景 |
| muted 灰墨 | `#5E5D59` | 次要文字 |
| hairline 发丝 | `#D1CFC5` | 分隔线、必要边框 |
| clay 陶土 | `#D97757` | 唯一强调色（深底上） |
| clay_deep 深陶土 | `#C6613F` | 强调色（浅底上，对比度更高） |

用量 60-30-10：纸色 60%、墨色 30%、陶土 10%。**一页最多一个强调色。**

## 边界与注意

- 只支持 `.pptx`；`.ppt`/Keynote/Google Slides 先转成 pptx。
- 图表的显式序列色不逐一改写（主题色已换）；SmartArt 内部文字不处理，
  审计发现后建议用户转为普通形状。
- 动画、切换、母版版式结构保留不动。
- 字体名写入文件后，放映机器需装有该字体；不确定就用 `--font-scheme cn-safe`。
- 素材缺失时可用 `python3 scripts/make_backgrounds.py procedural --out-dir assets`
  程序化生成替代水墨背景；`extend` 模式可把任意方图扩成 16:9 背景。
