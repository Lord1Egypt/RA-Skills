# simplify-ppt

> 去除 AI 生成 PPT 的「AI 味」——把一眼 AI 的幻灯片改造成克制、纸感、像人做的幻灯片。

**仓库地址：** https://github.com/Zenythos/simplify-ppt

这是一个 [Agent Skills](https://code.claude.com/docs/en/skills) 技能包，可用于 Claude Code、Claude.ai 以及其他支持 Agent Skills 的环境。

---

## 核心哲学

**AI 味 = 默认值堆叠**：渐变 + 圆角卡片 + emoji + 多彩 + 居中 + 套话。

逐个换掉默认值，AI 味就消失了。少即是多：留白、纸色、墨色、一种强调色。

### 三条硬规则（处理后必须全部满足）

| # | 规则 |
|---|---|
| 1 | **背景**只允许两种：Claude 配色纯色，或水墨风图片。禁止渐变、霓虹、科技感光效背景 |
| 2 | **每页字体 ≤ 3 种**，默认归一为衬线标题 + 无衬线正文（代码可加等宽第三字体） |
| 3 | **文字能不用框就不用框**；必须用框时一律直角，圆角/切角矩形一律禁止 |

---

## 安装

```bash
git clone https://github.com/Zenythos/simplify-ppt.git
```

- **Claude Code**：把 `simplify-ppt/` 文件夹放进 `~/.claude/skills/`
- **Claude.ai**：在技能设置中上传 zip
- 其他支持 Agent Skills 的环境同理

### 依赖

```bash
python3 -m pip install python-pptx Pillow lxml
```

可选：[LibreOffice](https://www.libreoffice.org/)（用于渲染逐页检查对比度与文字溢出）。

---

## 快速开始

### 1. 审计原稿

```bash
python3 scripts/audit_ppt.py input.pptx          # Markdown 报告
python3 scripts/audit_ppt.py input.pptx --json   # 结构化数据
```

报告给出每页：字体数、颜色数、圆角框、带框文字、渐变、阴影、emoji、无文字装饰形状、AI 套话、居中比例，以及 **AI 味总分**。先读报告再动手。

### 2. 一键处理（永远输出到新文件，保留原稿）

```bash
python3 scripts/simplify_ppt.py input.pptx -o output.pptx \
    --bg mixed --boxes strip --fonts normalize --font-scheme cn-serif \
    --report changes.json
```

| 参数 | 默认 | 说明 |
|---|---|---|
| `--bg` | `mixed` | 背景模式：`mixed` / `solid` / `ink-light` / `ink-dark` / `keep` |
| `--solid-hex` | `FAF9F5` | 纯色背景色值 |
| `--boxes` | `strip` | 文字框策略：`strip`（全部去框）/ `square`（保留框但直角）；任何模式下圆角都会改直角 |
| `--fonts` | `normalize` | `cap` = 仅当超过 `--max-fonts`(3) 时替换多余字体 |
| `--font-scheme` | `cn-serif` | 也可用 `--title-font/--body-font/--mono-font` 指定 |
| `--keep-decor` | 关 | 保留无文字装饰形状（默认删除圆点/色块/异形） |
| `--keep-emoji` | 关 | 保留 emoji（默认删除，符号项目符 → •） |
| `--keep-colors` | 关 | 保留原文字颜色（默认映射到 Claude 配色并保证对比度） |
| `--slides` | 全部 | 页码选择，如 `1,3,5-7` |

脚本同时会：压平所有渐变、删除阴影/发光/3D 特效、把主题色与主题字体替换为 Claude 体系（图表/表格随主题自动换色）、删除全幅图片背景与背景色板。

### 3. 人工润色（脚本做不到，需 agent 逐项过一遍）

参考 [`references/de-ai-checklist.md`](references/de-ai-checklist.md)：

- 套话标题改写成**有观点的陈述句**（"赋能未来增长" → "三个渠道带来 40% 新增"）
- 拆掉等分卡片网格，改左对齐层级列表或不对称布局，加大留白
- 正文一律左对齐；每页一个论点；删掉"谢谢 / Q&A / 综上所述"空页
- 内容图片统一降饱和或双色调；图表去网格线、用 Claude 色
- 水墨背景页：文字放在画面上 2/3 留白区，**不要压在山体上**

### 4. 复检

```bash
python3 scripts/audit_ppt.py output.pptx
```

目标：每页 AI 味分 ≤ 2，字体 ≤ 3，圆角框 = 0。

---

## Claude 配色速查

完整色板见 [`references/claude-palette.md`](references/claude-palette.md)。

| 角色 | 色值 | 用途 |
|---|---|---|
| canvas 象牙白 | `#FAF9F5` | 主背景 |
| paper 米纸 | `#F0EEE6` | 次级底 / 卡片 |
| ink 墨黑 | `#141413` | 主文字、深色背景 |
| muted 灰墨 | `#5E5D59` | 次要文字 |
| hairline 发丝 | `#D1CFC5` | 分隔线、必要边框 |
| clay 陶土 | `#D97757` | 唯一强调色（深底上） |
| clay_deep 深陶土 | `#C6613F` | 强调色（浅底上，对比度更高） |

用量 60-30-10：纸色 60%、墨色 30%、陶土 10%。**一页最多一个强调色。**

---

## 目录结构

```
simplify-ppt/
├── SKILL.md                        # 技能主文档（Agent Skills 入口）
├── README.md
├── LICENSE
├── assets/
│   ├── bg-ink-light.png            # 浅色水墨背景
│   └── bg-ink-dark.png             # 深色水墨背景
├── references/
│   ├── claude-palette.md           # Claude 配色与字体规范
│   └── de-ai-checklist.md          # 人工润色检查清单
└── scripts/
    ├── audit_ppt.py                # 审计：输出 AI 味报告
    ├── simplify_ppt.py             # 一键处理
    ├── common.py                   # 共用工具（配色/字体/形状处理）
    └── make_backgrounds.py         # 程序化生成/扩展水墨背景
```

---

## 边界与注意

- 只支持 `.pptx`；`.ppt` / Keynote / Google Slides 需先转成 pptx
- 图表的显式序列色不逐一改写（主题色已换）；SmartArt 内部文字不处理，建议转为普通形状
- 动画、切换、母版版式结构保留不动
- 字体名写入文件后，放映机器需装有该字体；不确定就用 `--font-scheme cn-safe`
- 素材缺失时可用 `python3 scripts/make_backgrounds.py procedural --out-dir assets` 程序化生成替代水墨背景；`extend` 模式可把任意方图扩成 16:9 背景

---

## 许可证

[MIT License](LICENSE) © 2026 Zhu Yao (Zenythos)
