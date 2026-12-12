# Claude / Anthropic 配色与字体规范

色值来源：Anthropic 官网设计系统（anthropic.com，2026-05 抓取，
shadcn.io/design/anthropic 整理）。核心思想：**纸面 + 墨色 + 极少量陶土**，
没有渐变、没有品牌紫、没有饱和蓝。

## 完整色板

### 表面（背景/卡片）
| 令牌 | Hex | 用途 |
|---|---|---|
| canvas | `#FAF9F5` | 主背景（象牙白） |
| surface-secondary / paper | `#F0EEE6` | 次级背景、卡片底 |
| surface-secondary-hover | `#E8E6DC` | 分隔带、表头底 |
| surface-warm | `#E3DACC` | 暖沙色区块 |
| surface-manilla | `#EBDBBC` | 马尼拉纸（少用） |
| surface-kraft | `#D4A27F` | 牛皮纸（少用） |

### 文字
| 令牌 | Hex | 用途 |
|---|---|---|
| ink | `#141413` | 标题与正文 |
| ink-soft | `#3D3D3A` | 深底上的卡片底 |
| text-muted | `#5E5D59` | 次要文字、注释 |
| text-secondary | `#B0AEA5` | 深底次要文字 |
| text-tertiary | `#87867F` | 页码、脚注 |

### 线与强调
| 令牌 | Hex | 用途 |
|---|---|---|
| hairline | `#D1CFC5` | 分隔线、必要边框（1pt 以内） |
| accent-clay | `#D97757` | 强调色（深底上） |
| accent-deep | `#C6613F` | 强调色（浅底上） |
| accent-coral | `#EBCECE` | 浅强调底 |
| fig / cactus / olive / sky / heather | `#C46686` `#BCD1CA` `#788C5D` `#6A9BCC` `#CBCADB` | 图表多序列时才启用，正文页禁用 |

## 使用规则

1. **60-30-10**：纸色约 60%，墨色约 30%，陶土约 10%。
2. 一页最多一个强调色；强调只给"真正重要的那一个词/数字"。
3. 对比配对（已验证可读）：
   - 浅底：`FAF9F5` 底 + `141413` 正文 + `5E5D59` 次要 + `C6613F` 强调
   - 深底：`141413` 底 + `FAF9F5` 正文 + `B0AEA5` 次要 + `D97757` 强调
4. 禁止：渐变填充、霓虹/发光、阴影、3D、饱和度 > 70% 的大面积色块。
5. 图表：序列依次用 clay → olive → sky → fig → cactus → kraft；
   网格线用 hairline 或直接删除；坐标轴文字用 muted。

## 字体体系（每页 ≤ 3 种）

| 角色 | 中文方案 cn-serif | 保底方案 cn-safe | 英文方案 en-serif |
|---|---|---|---|
| 标题（衬线） | Source Han Serif SC 思源宋体 | SimSun 宋体 | Georgia |
| 正文（无衬线） | Source Han Sans SC 思源黑体 | Microsoft YaHei 微软雅黑 | Calibri |
| 代码（等宽，可选） | Consolas | Consolas | Consolas |

- 衬线标题 + 无衬线正文 = "印刷品/人做的"质感；圆体/手写体是 AI 味重灾区。
- 字号阶梯建议：封面 40–54pt，页标题 28–32pt，正文 16–20pt，注释 12–14pt。
- 行距 1.2–1.4；段距大于行距；整段加粗禁止，强调用颜色或单句加粗。
- 拉丁与中文共用同一族（思源系覆盖拉丁），避免一页出现 4+ 字体名。

## 水墨背景使用规则

- `bg-ink-light.png`：象牙纸 + 右下角淡墨远山。用于封面、节页、结尾页。
- `bg-ink-dark.png`：墨黑纸 + 底边暗山 + 一笔陶土。用于深色封面/节页。
- 文字放画面上 2/3 与左侧留白区；**不要压在山体笔画上**。
- 内容页（正文/图表/表格）一律纯色背景，保证可读性。
- 一份 PPT 中水墨页占比建议 ≤ 30%，其余纯色，形成"呼吸节奏"。
- 需要其他尺寸/色调：`scripts/make_backgrounds.py extend|procedural`。
