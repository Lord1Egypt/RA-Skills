# 教辅 docx 配色与字体表

## 5 套语义色块

| 用途 | 填充色 | 边框色 | 标题色 | 调用方式 |
|---|---|---|---|---|
| 学生任务 | `#FFF8E1` 浅琥珀 | `#E8B84B` | `#9C6A00` | `callout(..., kind='student_task')` |
| 教练验收 | `#E8F5E9` 浅绿 | `#A9D8B5` | `#1E6B33` | `callout(..., kind='coach_check')` |
| 反思追问（楷体左栏） | `#F3F6FB` 左竖栏 | `#2E5B9F` 4pt 左竖线 | — | `bar_block(doc, lines)` |
| 参考答案 | `#F2F2F2` 浅灰 | `#BFBFBF` | `#404040` | `answer_box(doc, lines)` |
| 题干 / 规则 / 原题 | `#EEF3FA` 浅蓝 | `#8FAADC` | `#1F4E79` | `problem_box(doc, lines)` |
| 知识导图 | `#F7F9FC` 浅蓝灰 | `#B4C7E7` | `#1F4E79` | `model_box(doc, lines)` |

**配色逻辑**：暖色（琥珀）= 学生动作；冷色（蓝/绿）= 教练与工具；灰色 = 答案（暗示"完成后看"）。

## 主色

| 角色 | Hex |
|---|---|
| NAVY（标题色） | `#1F4E79` |
| STEEL（H2 / 竖栏） | `#2E5B9F` |
| 表头底色 | `#1F4E79`（白字） |
| 表头边框 | `#8FAADC` |
| 隔行底色 | `#EDF2F9` |
| 文本主色 | `#262626` |
| 文本次色 | `#595959` |

## 字体

| 角色 | 字体 | 字号 |
|---|---|---|
| H1 模块标题 | 黑体 | 16pt bold |
| H1 tagline | 楷体 | 10pt |
| H2 小节标题 | 黑体 | 12.5pt bold |
| H3 真题 / 模型 / 辨析 | 黑体 | 11pt bold（真题 `#C0000`、其余 navy） |
| 正文 | 宋体 | 10.5pt（1.4 倍行距，首行 2 字符缩进） |
| 反思追问 / 引文 | 楷体 | 10.5pt |
| 表头 | 黑体 | 9.5pt bold 白字 |
| 表内文本 | 宋体 | 9.5pt |
| 页眉 | 宋体 | 8.5pt |
| 页脚 | 宋体 | 9pt |
| 拉丁字符 | Times New Roman | — |

## 关于 eastAsia 字体

python-docx 的 `run.font.name` 只控制拉丁字体；中文走的是 `w:eastAsia`。
**不通过 `jiaofu_lib.set_run_font` 直接设 `run.font.name='宋体'`，中文会落到系统默认 SimSun 字体**，英文 Times New Roman 不变，文档整体风格会破。

## 关于单元格合并的填充色

表格内做 `cell.merge(other_cell)` 时，被合并的单元格其背景色会被丢弃，只保留第一个单元格的填充。merges 参数传入后，库会自动清理被合并单元格里的空段落（merge 时 Word 会拼两份段落属性，需要二次清理才不留空白行）。